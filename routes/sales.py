"""Transactions ledger, companies directory and data import/export."""
from flask import (
    Blueprint, abort, flash, redirect, render_template, request,
    Response, send_file, url_for,
)
from flask_login import current_user, login_required
import io

from models.company import (
    create_company, delete_company, get_companies, get_company,
    update_company,
)
from models.transaction import (
    create_transaction, delete_transaction, get_categories,
    get_transaction, get_transactions, next_transaction_ref,
    update_transaction,
)
from services import exports
from services.imports import CSV_TEMPLATE, import_transactions, read_csv, read_xlsx

bp = Blueprint("sales", __name__)

SORT_LABELS = {
    "date_desc": "Newest first",
    "date_asc": "Oldest first",
    "amount_desc": "Highest amount",
    "amount_asc": "Lowest amount",
    "product_asc": "Product A-Z",
}


def _filters_from_request():
    args = request.args
    return {
        "search": (args.get("q") or "").strip(),
        "company_id": args.get("company_id") or None,
        "date_from": args.get("date_from") or None,
        "date_to": args.get("date_to") or None,
        "min_amount": args.get("min_amount") or None,
        "max_amount": args.get("max_amount") or None,
        "sort": args.get("sort") or "date_desc",
    }


def _clean_form_filters(form):
    def number(name):
        raw = (form.get(name) or "").strip().replace(",", "")
        if not raw:
            return None
        try:
            value = float(raw)
            return value if value >= 0 else None
        except ValueError:
            return None

    def day(name):
        raw = (form.get(name) or "").strip()
        if not raw:
            return None
        # <input type="date"> already yields ISO, but be forgiving.
        return raw[:10]

    return {
        "search": (form.get("search") or "").strip(),
        "company_id": form.get("company_id") or None,
        "date_from": day("date_from"),
        "date_to": day("date_to"),
        "min_amount": number("min_amount"),
        "max_amount": number("max_amount"),
        "sort": form.get("sort") if form.get("sort") in SORT_LABELS else "date_desc",
    }


@bp.route("/transactions")
@login_required
def transactions():
    filters = _filters_from_request()
    rows = get_transactions(current_user.id, filters)
    total_sales = sum(float(r["sales_amount"]) for r in rows)
    return render_template(
        "transactions.html",
        rows=rows,
        filters=filters,
        total_sales=total_sales,
        companies=get_companies(current_user.id),
        categories=get_categories(),
        sort_labels=SORT_LABELS,
        threshold=float(request.args.get("threshold") or 5000),
    )


@bp.route("/transactions/new")
@login_required
def transaction_new():
    return render_template(
        "transaction_form.html",
        mode="new",
        row=None,
        companies=get_companies(current_user.id),
        categories=get_categories(),
        suggested_ref=next_transaction_ref(current_user.id),
        back_url=url_for("sales.transactions"),
    )


@bp.route("/transactions/add", methods=["POST"])
@login_required
def transaction_add():
    form = request.form
    try:
        category_id = int(form.get("category_id") or 0)
    except ValueError:
        category_id = 0
    try:
        create_transaction(
            user_id=current_user.id,
            company_id=int(form.get("company_id") or 0),
            transaction_ref=form.get("transaction_ref", ""),
            product_name=form.get("product_name", ""),
            transaction_date=form.get("transaction_date", ""),
            sales_amount=form.get("sales_amount", ""),
            category_id=category_id,
            payment_status=form.get("payment_status", "Paid"),
        )
        flash("Transaction created.", "success")
        return redirect(url_for("sales.transactions"))
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("sales.transaction_new"))


@bp.route("/transactions/<int:transaction_id>")
@login_required
def transaction_detail(transaction_id):
    row = get_transaction(current_user.id, transaction_id)
    if row is None:
        abort(404)
    return render_template(
        "transaction_detail.html",
        row=row,
        threshold=float(request.args.get("threshold") or 5000),
        back_url=url_for("sales.transactions"),
    )


@bp.route("/transactions/<int:transaction_id>/edit")
@login_required
def transaction_edit(transaction_id):
    row = get_transaction(current_user.id, transaction_id)
    if row is None:
        abort(404)
    return render_template(
        "transaction_form.html",
        mode="edit",
        row=row,
        companies=get_companies(current_user.id),
        categories=get_categories(),
        suggested_ref=row["transaction_ref"],
        back_url=url_for("sales.transaction_detail", transaction_id=transaction_id),
    )


@bp.route("/transactions/<int:transaction_id>/edit", methods=["POST"])
@login_required
def transaction_update(transaction_id):
    row = get_transaction(current_user.id, transaction_id)
    if row is None:
        abort(404)
    form = request.form
    try:
        category_id = int(form.get("category_id") or row["category_id"])
    except ValueError:
        category_id = row["category_id"]
    try:
        updated = update_transaction(
            user_id=current_user.id,
            transaction_id=transaction_id,
            company_id=int(form.get("company_id") or row["company_id"]),
            transaction_ref=form.get("transaction_ref", ""),
            product_name=form.get("product_name", ""),
            transaction_date=form.get("transaction_date", ""),
            sales_amount=form.get("sales_amount", ""),
            category_id=category_id,
            payment_status=form.get("payment_status", "Paid"),
        )
        if updated is None:
            abort(404)
        flash("Transaction updated.", "success")
        return redirect(
            url_for("sales.transaction_detail", transaction_id=transaction_id)
        )
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(
            url_for("sales.transaction_edit", transaction_id=transaction_id)
        )


@bp.route("/transactions/<int:transaction_id>/delete", methods=["POST"])
@login_required
def transaction_delete(transaction_id):
    if delete_transaction(current_user.id, transaction_id):
        flash("Transaction deleted.", "success")
    else:
        flash("That transaction no longer exists.", "error")
    return redirect(url_for("sales.transactions"))


@bp.route("/transactions/export")
@login_required
def transactions_export():
    filters = _filters_from_request()
    rows = get_transactions(current_user.id, filters)
    payload = exports.transactions_csv(rows)
    return Response(
        payload,
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=transactions.csv"
        },
    )


# ---------------------------------------------------------------- companies

@bp.route("/companies")
@login_required
def companies():
    rows = get_companies(current_user.id)
    total = sum(float(r["total_sales"]) for r in rows)
    return render_template(
        "companies.html",
        rows=rows,
        total_sales=total,
        categories=get_categories(),
    )


@bp.route("/companies/add", methods=["POST"])
@login_required
def company_add():
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip() or "Custom Company"
    contact = request.form.get("contact", "").strip()
    try:
        create_company(current_user.id, name, category, contact)
        flash(f"Company “{name}” added.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("sales.companies"))


@bp.route("/companies/<int:company_id>/edit", methods=["POST"])
@login_required
def company_edit(company_id):
    if get_company(current_user.id, company_id) is None:
        abort(404)
    try:
        update_company(
            current_user.id,
            company_id,
            request.form.get("name", ""),
            request.form.get("category", ""),
            request.form.get("contact", ""),
        )
        flash("Company updated.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("sales.companies"))


@bp.route("/companies/<int:company_id>/delete", methods=["POST"])
@login_required
def company_delete(company_id):
    if delete_company(current_user.id, company_id):
        flash("Company and its transactions deleted.", "success")
    else:
        flash("That company no longer exists.", "error")
    return redirect(url_for("sales.companies"))


# ------------------------------------------------------------------- import

@bp.route("/import")
@login_required
def import_page():
    return render_template(
        "import.html",
        result=request.args.get("result"),
        imported=request.args.get("imported", 0),
        skipped=request.args.getlist("skipped"),
        errors=request.args.getlist("errors"),
    )


@bp.route("/import/template")
@login_required
def import_template():
    return Response(
        CSV_TEMPLATE,
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=transactions_template.csv"
        },
    )


@bp.route("/import", methods=["POST"])
@login_required
def import_upload():
    file = request.files.get("file")
    if file is None or not file.filename:
        flash("Choose a CSV or Excel file first.", "error")
        return redirect(url_for("sales.import_page"))

    filename = file.filename.lower()
    try:
        if filename.endswith(".csv"):
            rows = read_csv(file)
        elif filename.endswith((".xlsx", ".xlsm")):
            rows = read_xlsx(file)
        else:
            flash("Unsupported file type. Use .csv or .xlsx.", "error")
            return redirect(url_for("sales.import_page"))
        if not rows:
            raise ValueError("The file contains no data rows.")
        result = import_transactions(
            current_user.id, rows, lambda: next_transaction_ref(current_user.id)
        )
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("sales.import_page"))

    flash(
        f"Imported {result['imported']} of {result['total_rows']} rows.",
        "success" if result["imported"] else "info",
    )
    for message in result["skipped"][:8]:
        flash(message, "info")
    for message in result["errors"][:8]:
        flash(message, "error")
    return redirect(url_for("sales.transactions"))
