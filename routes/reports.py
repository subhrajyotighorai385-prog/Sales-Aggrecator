"""Report preview and Excel / PDF / premium-CSV downloads."""
from flask import Blueprint, abort, render_template, request, send_file
from flask_login import current_user, login_required
import io

from models.company import get_companies
from models.transaction import get_transactions
from services import exports, sales_processor as sp

bp = Blueprint("reports", __name__)

DEFAULT_THRESHOLD = 5000.0


def _float_arg(name, default=None):
    raw = request.args.get(name) or ""
    try:
        value = float(raw)
        return value if value >= 0 else default
    except ValueError:
        return default


def _context():
    filters = {
        "company_id": request.args.get("company_id") or None,
        "date_from": request.args.get("date_from") or None,
        "date_to": request.args.get("date_to") or None,
    }
    threshold = _float_arg("threshold", DEFAULT_THRESHOLD) or DEFAULT_THRESHOLD
    rows = get_transactions(current_user.id, filters)
    return filters, threshold, rows


@bp.route("/reports")
@login_required
def index():
    filters, threshold, rows = _context()
    summary = sp.summarize(rows, threshold)
    premium = sorted(
        summary["premium"],
        key=lambda t: str(t["transaction_date"]),
        reverse=True,
    )
    return render_template(
        "reports.html",
        rows=rows,
        premium=premium,
        summary=summary,
        filters=filters,
        threshold=threshold,
        companies=get_companies(current_user.id),
    )


def _send(payload, mimetype, filename):
    return send_file(
        io.BytesIO(payload),
        mimetype=mimetype,
        as_attachment=True,
        download_name=filename,
    )


@bp.route("/reports/export/excel")
@login_required
def export_excel():
    _filters, threshold, rows = _context()
    if not rows:
        abort(400)
    return _send(
        exports.excel_report(rows, threshold),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "sales_report.xlsx",
    )


@bp.route("/reports/export/pdf")
@login_required
def export_pdf():
    _filters, threshold, rows = _context()
    if not rows:
        abort(400)
    return _send(
        exports.pdf_report(rows, threshold),
        "application/pdf",
        "sales_report.pdf",
    )


@bp.route("/reports/export/premium-csv")
@login_required
def export_premium_csv():
    _filters, threshold, rows = _context()
    if not rows:
        abort(400)
    return _send(
        exports.premium_csv(rows, threshold),
        "text/csv",
        "premium_sales.csv",
    )
