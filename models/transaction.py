"""Transaction CRUD and filtering.

All query values are parameters; sort names are selected from a whitelist so user
input can never become SQL. Model-level checks also protect data integrity when a
function is called outside a route.
"""
import re
from datetime import date
from math import isfinite

from models.db import get_db


SORTS = {
    "date_desc": "t.transaction_date DESC, t.id DESC",
    "date_asc": "t.transaction_date ASC, t.id ASC",
    "amount_desc": "t.sales_amount DESC, t.id DESC",
    "amount_asc": "t.sales_amount ASC, t.id ASC",
    "product_asc": "t.product_name ASC, t.id ASC",
}

BASE_SELECT = """
SELECT t.*, c.name AS company_name, c.category AS company_category,
       cat.name AS category, cat.color AS category_color
FROM transactions t
JOIN companies c ON c.id = t.company_id AND c.user_id = t.user_id
JOIN categories cat ON cat.id = t.category_id
"""

PAYMENT_STATUSES = {"Paid", "Pending", "Failed", "Refunded"}


def _row_dict(row):
    if row is None:
        return None
    item = dict(row)
    item["sales_amount"] = float(item["sales_amount"])
    return item


def _validate_transaction(
    user_id, company_id, transaction_ref, product_name, transaction_date,
    sales_amount, payment_status,
):
    """Return clean values or raise a useful error before a database write."""
    company = get_db().execute(
        "SELECT id FROM companies WHERE id = ? AND user_id = ?",
        (company_id, user_id),
    ).fetchone()
    if company is None:
        raise ValueError("Please select a company from your workspace.")

    transaction_ref = str(transaction_ref or "").strip()
    product_name = str(product_name or "").strip()
    if not transaction_ref:
        raise ValueError("Transaction ID is required.")
    if not product_name:
        raise ValueError("Product name is required.")
    try:
        date.fromisoformat(str(transaction_date or "")[:10])
    except (TypeError, ValueError) as exc:
        raise ValueError("Enter a valid transaction date.") from exc
    if payment_status not in PAYMENT_STATUSES:
        raise ValueError("Please select a valid payment status.")

    try:
        amount = float(sales_amount)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Enter a valid sales amount.") from exc
    if not isfinite(amount) or amount < 0:
        raise ValueError("Sales amount must be a finite, non-negative number.")
    return transaction_ref, product_name, amount


def get_transactions(user_id, filters=None, limit=None):
    filters = filters or {}
    clauses = ["t.user_id = ?"]
    values = [user_id]

    company_id = filters.get("company_id")
    if company_id:
        clauses.append("t.company_id = ?")
        values.append(company_id)
    date_from = filters.get("date_from")
    if date_from:
        clauses.append("t.transaction_date >= ?")
        values.append(date_from)
    date_to = filters.get("date_to")
    if date_to:
        clauses.append("t.transaction_date <= ?")
        values.append(date_to)
    min_amount = filters.get("min_amount")
    if min_amount not in (None, ""):
        clauses.append("t.sales_amount >= ?")
        values.append(min_amount)
    max_amount = filters.get("max_amount")
    if max_amount not in (None, ""):
        clauses.append("t.sales_amount <= ?")
        values.append(max_amount)
    search = (filters.get("search") or "").strip()
    if search:
        clauses.append(
            "(t.product_name LIKE ? OR t.transaction_ref LIKE ? OR c.name LIKE ?)"
        )
        like = f"%{search}%"
        values.extend([like, like, like])

    sort = SORTS.get(filters.get("sort"), SORTS["date_desc"])
    sql = BASE_SELECT + " WHERE " + " AND ".join(clauses) + " ORDER BY " + sort
    if limit:
        sql += " LIMIT ?"
        values.append(int(limit))
    rows = get_db().execute(sql, values).fetchall()
    return [_row_dict(row) for row in rows]


def get_transaction(user_id, transaction_id):
    row = get_db().execute(
        BASE_SELECT + " WHERE t.id = ? AND t.user_id = ?",
        (transaction_id, user_id),
    ).fetchone()
    return _row_dict(row)


def get_or_create_category(name):
    name = (name or "General").strip() or "General"
    db = get_db()
    row = db.execute(
        "SELECT * FROM categories WHERE name = ? COLLATE NOCASE", (name,)
    ).fetchone()
    if row:
        return row["id"]
    colors = ["#22d3ee", "#a3e635", "#f472b6", "#c4b5fd", "#fb923c"]
    cursor = db.execute(
        "INSERT INTO categories(name, color) VALUES (?, ?)",
        (name, colors[len(name) % len(colors)]),
    )
    db.commit()
    return cursor.lastrowid


def next_transaction_ref(user_id):
    """Generate an unused TXN reference, including after arbitrary imports.

    Looking only at the latest row is not safe: an imported reference such as
    IMPORT-001 can otherwise produce an already-existing TXN-0002. Consider all
    trailing numeric suffixes and then check the candidate against existing refs.
    """
    rows = get_db().execute(
        "SELECT transaction_ref FROM transactions WHERE user_id = ?", (user_id,)
    ).fetchall()
    existing_refs = {row["transaction_ref"] for row in rows}
    numbers = []
    for row in rows:
        match = re.search(r"(\d+)$", row["transaction_ref"] or "")
        if match:
            numbers.append(int(match.group(1)))

    number = max(numbers, default=0) + 1
    while True:
        candidate = f"TXN-{number:04d}"
        if candidate not in existing_refs:
            return candidate
        number += 1


def create_transaction(
    user_id, company_id, transaction_ref, product_name, transaction_date,
    sales_amount, category_id, payment_status
):
    transaction_ref, product_name, sales_amount = _validate_transaction(
        user_id, company_id, transaction_ref, product_name, transaction_date,
        sales_amount, payment_status,
    )
    db = get_db()
    cursor = db.execute(
        """INSERT INTO transactions(
               user_id, company_id, transaction_ref, product_name,
               transaction_date, sales_amount, category_id, payment_status
           ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            user_id, company_id, transaction_ref, product_name,
            transaction_date, sales_amount, category_id, payment_status,
        ),
    )
    db.commit()
    return get_transaction(user_id, cursor.lastrowid)


def update_transaction(
    user_id, transaction_id, company_id, transaction_ref, product_name,
    transaction_date, sales_amount, category_id, payment_status
):
    transaction_ref, product_name, sales_amount = _validate_transaction(
        user_id, company_id, transaction_ref, product_name, transaction_date,
        sales_amount, payment_status,
    )
    db = get_db()
    cursor = db.execute(
        """UPDATE transactions SET company_id = ?, transaction_ref = ?,
               product_name = ?, transaction_date = ?, sales_amount = ?,
               category_id = ?, payment_status = ?
           WHERE id = ? AND user_id = ?""",
        (
            company_id, transaction_ref, product_name, transaction_date,
            sales_amount, category_id, payment_status, transaction_id, user_id,
        ),
    )
    db.commit()
    if not cursor.rowcount:
        return None
    return get_transaction(user_id, transaction_id)


def delete_transaction(user_id, transaction_id):
    db = get_db()
    cursor = db.execute(
        "DELETE FROM transactions WHERE id = ? AND user_id = ?",
        (transaction_id, user_id),
    )
    db.commit()
    return cursor.rowcount > 0


def get_categories():
    rows = get_db().execute("SELECT * FROM categories ORDER BY name").fetchall()
    return [dict(row) for row in rows]
