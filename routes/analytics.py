"""Analytics page: filterable charts built from the shared engine."""
from flask import Blueprint, render_template, request
from flask_login import current_user, login_required

from models.company import get_companies
from models.transaction import get_transactions
from services.analytics import build_analytics

bp = Blueprint("analytics", __name__)

DEFAULT_THRESHOLD = 5000.0


def _float_arg(name, default=None):
    raw = request.args.get(name) or ""
    try:
        value = float(raw)
        return value if value >= 0 else default
    except ValueError:
        return default


@bp.route("/analytics")
@login_required
def index():
    filters = {
        "company_id": request.args.get("company_id") or None,
        "date_from": request.args.get("date_from") or None,
        "date_to": request.args.get("date_to") or None,
    }
    threshold = _float_arg("threshold", DEFAULT_THRESHOLD) or DEFAULT_THRESHOLD

    rows = get_transactions(current_user.id, filters)
    payload = build_analytics(rows, threshold)

    return render_template(
        "analytics.html",
        payload=payload,
        filters=filters,
        threshold=threshold,
        companies=get_companies(current_user.id),
        active_filters=any(filters.values()),
    )
