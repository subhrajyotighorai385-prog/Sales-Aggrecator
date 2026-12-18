"""Payload builder for the analytics page.

Combines the shared list-comprehension engine with grouped series so the
analytics route stays thin and every chart reads from the same filtered list.
"""
from services import sales_processor as sp


def build_analytics(transactions, threshold=5000):
    transactions = list(transactions or [])
    summary = sp.summarize(transactions, threshold)
    companies = sp.company_revenue(transactions)
    months = sp.monthly_series(transactions, threshold)

    top_company = companies[0] if companies else None
    best = sp.best_month(transactions)

    return {
        "stats": {
            "top_company": top_company,
            "month_over_month": sp.month_over_month(transactions),
            "best_month": best,
            "filtered_records": summary["count"],
            "premium_records": summary["premium_count"],
            "threshold": float(threshold),
        },
        "summary": summary,
        "monthly": months,
        "weekly": sp.weekly_series(transactions, threshold),
        "daily": sp.daily_series(transactions),
        "companies": companies,
        "categories": sp.category_revenue(transactions),
        "premium_vs_normal": {
            "premium": round(summary["premium_revenue"], 2),
            "normal": round(summary["normal_revenue"], 2),
        },
        "top10": sp.top_n_transactions(transactions, 10),
    }
