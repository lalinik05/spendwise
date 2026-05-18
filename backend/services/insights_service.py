"""AI-style financial insights from spending patterns."""
from collections import defaultdict
from datetime import date
from decimal import Decimal


def _pct_change(current: Decimal, previous: Decimal) -> float | None:
    if previous <= 0:
        return 100.0 if current > 0 else 0.0
    return round(float((current - previous) / previous * 100), 1)


def generate_insights(data: dict) -> list[dict]:
    """
    Build insight cards from dashboard_payload-style dict.
    Returns list of {type, text, severity?}.
    """
    insights: list[dict] = []
    cat = data.get("category_month") or {}
    prev_cat = data.get("prev_category_month") or {}
    budget_rows = data.get("budget_rows") or []

    cm_e = data.get("month_expense") or Decimal("0")
    lm_e = data.get("last_month_expense") or Decimal("0")
    cm_i = data.get("month_income") or Decimal("0")
    lm_i = data.get("last_month_income") or Decimal("0")
    comparison = data.get("comparison_pct")

    # Category month-over-month
    for category in set(list(cat.keys()) + list(prev_cat.keys())):
        cur = Decimal(str(cat.get(category, 0)))
        prev = Decimal(str(prev_cat.get(category, 0)))
        if prev <= 0 or cur <= 0:
            continue
        pct = _pct_change(cur, prev)
        if pct is not None and pct >= 15:
            insights.append({
                "type": "insight",
                "severity": "warning" if pct > 25 else "info",
                "text": f"You spent {pct:.0f}% more on {category} this month.",
            })
        elif pct is not None and pct <= -15:
            insights.append({
                "type": "insight",
                "severity": "positive",
                "text": f"{category} spending decreased {abs(pct):.0f}% compared to last month.",
            })

    if comparison is not None and comparison > 10:
        insights.append({
            "type": "insight",
            "severity": "warning",
            "text": f"Total spending is up {comparison}% vs last month.",
        })
    elif comparison is not None and comparison < -10:
        insights.append({
            "type": "insight",
            "severity": "positive",
            "text": f"You spent {abs(comparison)}% less than last month — strong financial control.",
        })

    if lm_i > 0 and cm_i > lm_i * Decimal("1.05") and cm_e <= lm_e * Decimal("1.05"):
        insights.append({
            "type": "insight",
            "severity": "positive",
            "text": "Shopping expenses stayed in check after your salary credit — good discipline.",
        })

    if cm_i > 0 and cm_e > 0:
        savings_rate = float((cm_i - cm_e) / cm_i * 100)
        if savings_rate >= 20:
            insights.append({
                "type": "insight",
                "severity": "positive",
                "text": f"Your savings rate is {savings_rate:.0f}% this month — excellent.",
            })
        elif savings_rate < 0:
            insights.append({
                "type": "insight",
                "severity": "warning",
                "text": "Expenses exceeded income this month. Consider trimming discretionary spend.",
            })

    for b in budget_rows:
        pct = b.get("pct", 0)
        cat_name = b.get("category", "category")
        limit = b.get("limit", 0)
        spent = b.get("spent", 0)
        if pct >= 100:
            over = spent - limit
            insights.append({
                "type": "budget",
                "severity": "warning",
                "text": f"{cat_name} budget exceeded by ₹{over:,.0f}.",
            })
        elif pct >= 85:
            remaining = max(0, limit - spent)
            insights.append({
                "type": "budget",
                "severity": "info",
                "text": f"₹{remaining:,.0f} remaining in your {cat_name} budget ({pct:.0f}% used).",
            })

    subs = data.get("recurring_merchants") or []
    if subs:
        names = ", ".join(s["name"] for s in subs[:3])
        insights.append({
            "type": "subscription",
            "severity": "info",
            "text": f"Recurring payments detected: {names}.",
        })

    other_amt = float(cat.get("Other", 0))
    total_exp = float(cm_e) if cm_e else 0
    if total_exp > 0 and other_amt / total_exp > 0.35:
        insights.append({
            "type": "insight",
            "severity": "info",
            "text": "A large share of spending is in 'Other' — add manual categories for clearer insights.",
        })

    # Dedupe by text
    seen = set()
    unique = []
    for item in insights:
        t = item.get("text", "")
        if t not in seen:
            seen.add(t)
            unique.append(item)
    return unique[:12]


def compute_advanced_metrics(cur, user_id: int, start_d: date, end_d: date) -> dict:
    """Weekly heatmap, daily avg, peak day, recurring merchants, savings rate."""
    cur.execute(
        """
        SELECT transaction_date, amount, description, category
        FROM expenses
        WHERE user_id = %s AND transaction_type = 'expense'
          AND transaction_date BETWEEN %s AND %s
        """,
        (user_id, start_d, end_d),
    )
    rows = cur.fetchall()

    by_weekday = defaultdict(lambda: Decimal("0"))
    by_merchant_count = defaultdict(int)
    daily_totals = defaultdict(lambda: Decimal("0"))

    for r in rows:
        td = r["transaction_date"]
        if isinstance(td, str):
            td = date.fromisoformat(td[:10])
        amt = Decimal(str(r["amount"]))
        daily_totals[td] += amt
        by_weekday[td.weekday()] += amt
        desc = (r.get("description") or "").strip()
        if desc.startswith("Auto:"):
            merch = desc[5:].strip() or "Unknown"
        else:
            merch = desc[:32] or r.get("category") or "Other"
        by_merchant_count[merch.lower()] += 1

    weekday_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    spending_heatmap = [
        {"day": weekday_labels[i], "amount": float(by_weekday.get(i, 0))}
        for i in range(7)
    ]

    days_count = max(1, (end_d - start_d).days + 1)
    total_exp = sum(daily_totals.values(), Decimal("0"))
    avg_daily = float(total_exp / Decimal(days_count))

    peak_day = None
    peak_amount = Decimal("0")
    for d, amt in daily_totals.items():
        if amt > peak_amount:
            peak_amount = amt
            peak_day = str(d)

    recurring = [
        {"name": k.title(), "count": v}
        for k, v in sorted(by_merchant_count.items(), key=lambda x: -x[1])
        if v >= 2
    ][:6]

    return {
        "spending_heatmap": spending_heatmap,
        "avg_daily_spend": round(avg_daily, 2),
        "peak_spending_day": peak_day,
        "peak_spending_amount": float(peak_amount),
        "recurring_merchants": recurring,
    }
