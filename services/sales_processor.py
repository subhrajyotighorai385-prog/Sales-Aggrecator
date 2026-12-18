"""Premium sales engine — the academic core of the project.

Every premium/normal split in the application flows through the Python list
comprehensions defined here.  Dashboard, analytics and reports all call the
same functions so their numbers always agree.

The comparison is strictly greater-than: a transaction whose amount equals the
threshold is *normal*, not premium.  Empty datasets return safe zero-value
statistics instead of raising.
"""
from collections import defaultdict
from datetime import date, timedelta


def split_by_threshold(transactions, threshold):
    """Split records into premium and normal lists using list comprehensions.

    premium = [t for t in transactions if amount > threshold]
    normal  = [t for t in transactions if amount <= threshold]
    """
    try:
        threshold = float(threshold)
    except (TypeError, ValueError):
        threshold = 0.0

    transactions = list(transactions or [])
    premium = [
        transaction for transaction in transactions
        if float(transaction["sales_amount"]) > threshold
    ]
    normal = [
        transaction for transaction in transactions
        if float(transaction["sales_amount"]) <= threshold
    ]
    return premium, normal


def summarize(transactions, threshold=5000):
    """Return the KPI dictionary used by dashboards and reports."""
    transactions = list(transactions or [])
    premium, normal = split_by_threshold(transactions, threshold)

    amounts = [float(t["sales_amount"]) for t in transactions]
    total_sales = sum(amounts)
    premium_revenue = sum(float(t["sales_amount"]) for t in premium)
    normal_revenue = sum(float(t["sales_amount"]) for t in normal)
    count = len(transactions)
    premium_count = len(premium)

    return {
        "threshold": float(threshold),
        "total_sales": total_sales,
        "count": count,
        "premium_count": premium_count,
        "normal_count": count - premium_count,
        "premium_revenue": premium_revenue,
        "normal_revenue": normal_revenue,
        "average": (total_sales / count) if count else 0.0,
        "highest": max(amounts) if amounts else 0.0,
        "lowest": min(amounts) if amounts else 0.0,
        "premium_percent": (premium_count / count * 100) if count else 0.0,
        "premium_share": (premium_revenue / total_sales * 100) if total_sales else 0.0,
        "premium": premium,
        "normal": normal,
    }


def top_transactions(transactions, threshold=5000, limit=5):
    """Highest-value premium transactions, largest first."""
    premium, _ = split_by_threshold(transactions, threshold)
    ranked = sorted(
        premium, key=lambda t: float(t["sales_amount"]), reverse=True
    )
    return ranked[:limit]


def top_n_transactions(transactions, limit=10):
    """Top N transactions of any kind, largest first."""
    ranked = sorted(
        list(transactions or []),
        key=lambda t: float(t["sales_amount"]),
        reverse=True,
    )
    return ranked[:limit]


def _month_key(value):
    """'YYYY-MM' for an ISO date string or date object."""
    if isinstance(value, date):
        return value.strftime("%Y-%m")
    return str(value)[:7]


def _month_label(key):
    year, month = key.split("-")
    names = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    ]
    return f"{names[int(month) - 1]} {year}"


def monthly_series(transactions, threshold=5000):
    """Grouped monthly totals: total revenue and premium revenue per month."""
    transactions = list(transactions or [])
    totals = defaultdict(float)
    premiums = defaultdict(float)
    premium_set = {
        id(t) for t in split_by_threshold(transactions, threshold)[0]
    }
    for t in transactions:
        key = _month_key(t["transaction_date"])
        totals[key] += float(t["sales_amount"])
        if id(t) in premium_set:
            premiums[key] += float(t["sales_amount"])

    keys = sorted(totals)
    return [
        {
            "key": key,
            "label": _month_label(key),
            "total": round(totals[key], 2),
            "premium": round(premiums[key], 2),
        }
        for key in keys
    ]


def weekly_series(transactions, threshold=5000, bucket_days=7):
    """Seven-day buckets of total revenue across the dataset."""
    transactions = list(transactions or [])
    if not transactions:
        return []

    dates = sorted(str(t["transaction_date"])[:10] for t in transactions)
    start = date.fromisoformat(dates[0])
    end = date.fromisoformat(dates[-1])

    totals = defaultdict(float)
    for t in transactions:
        day = date.fromisoformat(str(t["transaction_date"])[:10])
        totals[day] += float(t["sales_amount"])

    series = []
    cursor = start
    while cursor <= end:
        bucket_total = 0.0
        for offset in range(bucket_days):
            bucket_total += totals.get(cursor + timedelta(days=offset), 0.0)
        label = cursor.strftime("%d %b")
        series.append({"label": label, "total": round(bucket_total, 2)})
        cursor += timedelta(days=bucket_days)
    return series


def daily_series(transactions, limit_days=30):
    """Daily totals for the most recent days present in the data."""
    transactions = list(transactions or [])
    if not transactions:
        return []

    totals = defaultdict(float)
    for t in transactions:
        day = str(t["transaction_date"])[:10]
        totals[day] += float(t["sales_amount"])

    days = sorted(totals)[-limit_days:]
    return [
        {
            "label": date.fromisoformat(day).strftime("%d %b"),
            "total": round(totals[day], 2),
        }
        for day in days
    ]


def company_revenue(transactions):
    """Total revenue per company, largest first."""
    totals = defaultdict(float)
    counts = defaultdict(int)
    for t in list(transactions or []):
        name = t.get("company_name") or "Unknown"
        totals[name] += float(t["sales_amount"])
        counts[name] += 1
    ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)
    return [
        {"company": name, "total": round(total, 2), "count": counts[name]}
        for name, total in ranked
    ]


def category_revenue(transactions):
    """Total revenue per category name, largest first."""
    totals = defaultdict(float)
    for t in list(transactions or []):
        name = t.get("category") or "General"
        totals[name] += float(t["sales_amount"])
    ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)
    return [
        {"category": name, "total": round(total, 2)}
        for name, total in ranked
    ]


def month_over_month(transactions):
    """Growth of the latest month compared with the previous month."""
    series = monthly_series(transactions)
    if len(series) < 2:
        return 0.0
    previous = series[-2]["total"]
    latest = series[-1]["total"]
    if not previous:
        return 0.0
    return (latest - previous) / previous * 100.0


def best_month(transactions):
    """The month with the highest total revenue."""
    series = monthly_series(transactions)
    if not series:
        return None
    return max(series, key=lambda item: item["total"])
