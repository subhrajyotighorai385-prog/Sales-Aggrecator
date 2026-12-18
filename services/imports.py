"""CSV / Excel transaction imports with row-level validation.

Recognised headers:
    transaction_ref, company_name, product_name, transaction_date,
    sales_amount, category, payment_status

Dates accept ISO (2026-12-18) plus DD-MM-YYYY / DD/MM/YYYY.  Amounts may
contain currency symbols or thousand separators.  Missing category defaults to
General and missing payment status to Paid.  Duplicate (user_id, transaction_ref)
rows are skipped rather than overwritten.
"""
import csv
import io
from datetime import date, datetime

from models.company import get_or_create_company
from models.transaction import create_transaction, get_or_create_category

REQUIRED = ("company_name", "product_name", "transaction_date", "sales_amount")
OPTIONAL = ("transaction_ref", "category", "payment_status")
HEADERS = REQUIRED + OPTIONAL


def _clean_header(name):
    return (
        str(name or "")
        .strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
    )


def _parse_date(raw):
    text = str(raw or "").strip()
    if not text:
        raise ValueError("date is missing")
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d-%m-%y", "%d/%m/%y"):
        try:
            return datetime.strptime(text[:10], fmt).date().strftime("%Y-%m-%d")
        except ValueError:
            continue
    try:
        return date.fromisoformat(text[:10]).strftime("%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"invalid date '{text}'") from exc


def _parse_amount(raw):
    text = str(raw or "").strip().replace(",", "")
    for symbol in ("₹", "Rs.", "Rs", "$", "EUR", "€"):
        text = text.replace(symbol, "")
    text = text.strip()
    try:
        value = float(text)
    except ValueError as exc:
        raise ValueError(f"invalid amount '{raw}'") from exc
    if value < 0:
        raise ValueError("amount must not be negative")
    return round(value, 2)


def _normalise_row(row, index, next_ref):
    clean = {_clean_header(k): (v if v is not None else "") for k, v in row.items()}
    problems = []
    for field in REQUIRED:
        if not str(clean.get(field, "")).strip():
            problems.append(f"row {index}: {field} is required")
    if problems:
        return None, problems

    try:
        transaction_date = _parse_date(clean.get("transaction_date"))
    except ValueError as exc:
        return None, [f"row {index}: {exc}"]
    try:
        amount = _parse_amount(clean.get("sales_amount"))
    except ValueError as exc:
        return None, [f"row {index}: {exc}"]

    ref = str(clean.get("transaction_ref") or "").strip() or next_ref
    status = str(clean.get("payment_status") or "").strip() or "Paid"
    if status not in {"Paid", "Pending", "Failed", "Refunded"}:
        status = "Paid"
    category = str(clean.get("category") or "").strip() or "General"

    return {
        "transaction_ref": ref,
        "company_name": str(clean.get("company_name")).strip(),
        "product_name": str(clean.get("product_name")).strip(),
        "transaction_date": transaction_date,
        "sales_amount": amount,
        "category": category,
        "payment_status": status,
    }, []


def read_csv(file_storage):
    """Decode an uploaded CSV into a list of row dicts."""
    raw = file_storage.read()
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(raw))
    if not reader.fieldnames:
        raise ValueError("The CSV file is empty or has no header row.")
    return [dict(row) for row in reader]


def read_xlsx(file_storage):
    """Decode an uploaded .xlsx sheet into a list of row dicts."""
    from openpyxl import load_workbook

    workbook = load_workbook(file_storage, read_only=True, data_only=True)
    sheet = workbook.active
    rows = sheet.iter_rows(values_only=True)
    try:
        header = next(rows)
    except StopIteration:
        raise ValueError("The Excel file is empty.") from None
    fieldnames = [str(cell or "").strip() for cell in header]
    return [
        {fieldnames[i]: ("" if cell is None else cell) for i, cell in enumerate(row)}
        for row in rows
    ]


def import_transactions(user_id, rows, next_ref_factory):
    """Validate and insert rows.  Returns a result dictionary."""
    imported = []
    skipped = []
    errors = []
    seen_refs = set()

    for index, row in enumerate(rows, start=2):
        candidate, problems = _normalise_row(row, index, next_ref_factory())
        if problems:
            errors.extend(problems)
            continue

        ref = candidate["transaction_ref"]
        if ref in seen_refs:
            skipped.append(f"row {index}: duplicate reference {ref} in this file")
            continue
        seen_refs.add(ref)

        try:
            company = get_or_create_company(
                user_id, candidate["company_name"], category="Imported"
            )
            category_id = get_or_create_category(candidate["category"])
            record = create_transaction(
                user_id=user_id,
                company_id=company["id"],
                transaction_ref=ref,
                product_name=candidate["product_name"],
                transaction_date=candidate["transaction_date"],
                sales_amount=candidate["sales_amount"],
                category_id=category_id,
                payment_status=candidate["payment_status"],
            )
            imported.append(record)
        except ValueError as exc:
            # Unique constraint or model validation: report and continue.
            message = str(exc)
            if "UNIQUE" in message.upper() or "duplicate" in message.lower():
                skipped.append(f"row {index}: duplicate reference {ref}")
            else:
                errors.append(f"row {index}: {message}")

    return {
        "imported": len(imported),
        "skipped": skipped,
        "errors": errors,
        "total_rows": len(rows),
    }


CSV_TEMPLATE = ",".join(HEADERS) + "\n" + ",".join(
    [
        "TXN-1001",
        "Acme Corp",
        "Annual License",
        "2026-12-01",
        "12500",
        "Software",
        "Paid",
    ]
) + "\n"
