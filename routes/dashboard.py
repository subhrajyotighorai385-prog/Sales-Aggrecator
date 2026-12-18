"""Authenticated dashboard, the premium JSON API and the project guide."""
from flask import Blueprint, jsonify, render_template, request, url_for
from flask_login import current_user, login_required

from models.company import get_companies
from models.transaction import get_transactions
from services import sales_processor as sp

bp = Blueprint("dashboard", __name__)

DEFAULT_THRESHOLD = 5000.0


def _threshold():
    raw = request.args.get("threshold", request.values.get("threshold"))
    try:
        value = float(raw)
        if value < 0:
            raise ValueError
        return value
    except (TypeError, ValueError):
        return DEFAULT_THRESHOLD


def _workspace_transactions():
    return get_transactions(current_user.id)


@bp.route("/dashboard")
@login_required
def index():
    transactions = _workspace_transactions()
    threshold = _threshold()
    summary = sp.summarize(transactions, threshold)
    months = sp.monthly_series(transactions, threshold)
    recent = sorted(
        transactions, key=lambda t: (str(t["transaction_date"]), t["id"]),
        reverse=True,
    )[:6]
    pulse = sp.company_revenue(transactions)[:5]

    first_name = (current_user.full_name or current_user.username).split()[0]

    return render_template(
        "dashboard.html",
        first_name=first_name,
        summary=summary,
        months=months,
        recent=recent,
        pulse=pulse,
        threshold=threshold,
        premium_top=sp.top_transactions(transactions, threshold, 5),
        user_company_count=len(get_companies(current_user.id)),
    )


@bp.route("/api/premium")
@login_required
def api_premium():
    """Live results for the premium finder panel (list comprehension)."""
    transactions = _workspace_transactions()
    threshold = _threshold()
    premium, normal = sp.split_by_threshold(transactions, threshold)
    premium_sorted = sorted(
        premium, key=lambda t: float(t["sales_amount"]), reverse=True
    )
    total = sum(float(t["sales_amount"]) for t in transactions)
    premium_revenue = sum(float(t["sales_amount"]) for t in premium)

    return jsonify(
        {
            "threshold": threshold,
            "premium_count": len(premium),
            "premium_revenue": round(premium_revenue, 2),
            "normal_revenue": round(
                sum(float(t["sales_amount"]) for t in normal), 2
            ),
            "premium_percent": (
                round(len(premium) / len(transactions) * 100, 1)
                if transactions else 0.0
            ),
            "revenue_share": (
                round(premium_revenue / total * 100, 1) if total else 0.0
            ),
            "transactions": [
                {
                    "ref": t["transaction_ref"],
                    "product": t["product_name"],
                    "company": t["company_name"],
                    "date": str(t["transaction_date"])[:10],
                    "amount": float(t["sales_amount"]),
                }
                for t in premium_sorted[:8]
            ],
        }
    )


@bp.route("/documentation")
@login_required
def documentation():
    """Academic project guide rendered inside the workspace shell."""
    return render_template(
        "documentation.html",
        threshold=DEFAULT_THRESHOLD,
        user_company_count=len(get_companies(current_user.id)),
    )
