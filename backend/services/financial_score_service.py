"""Enhanced financial health score (0–100) with breakdown."""
from decimal import Decimal


def calculate_financial_score_enhanced(
    month_income: Decimal,
    month_expense: Decimal,
    budget_usage_pct: float,
    savings_progress_avg: float,
    other_category_pct: float = 0.0,
    recurring_count: int = 0,
) -> dict:
    """
    Returns score 0–100 plus breakdown factors for UI.
    """
    breakdown = {}
    score = 40.0

    # Savings ratio (0–30)
    savings_pts = 0.0
    if month_income > 0:
        ratio = float(month_expense / month_income)
        savings_pts = max(0, min(30, (1 - min(ratio, 2.0)) * 30))
        breakdown["income_vs_expense"] = {
            "label": "Income vs expense",
            "points": round(savings_pts, 1),
            "max": 30,
        }
    else:
        savings_pts = 15 if month_expense == 0 else 0
        breakdown["income_vs_expense"] = {"label": "Income vs expense", "points": savings_pts, "max": 30}
    score += savings_pts

    # Budget discipline (0–25)
    budget_pts = max(0, min(25, (100 - min(budget_usage_pct, 130)) * 0.22))
    breakdown["budget_discipline"] = {
        "label": "Budget discipline",
        "points": round(budget_pts, 1),
        "max": 25,
    }
    score += budget_pts

    # Savings goals progress (0–20)
    goal_pts = max(0, min(20, savings_progress_avg * 20))
    breakdown["savings_goals"] = {
        "label": "Savings goals",
        "points": round(goal_pts, 1),
        "max": 20,
    }
    score += goal_pts

    # Spending clarity — penalize high "Other" (0–15)
    clarity_pts = max(0, 15 - other_category_pct * 0.2)
    breakdown["spending_clarity"] = {
        "label": "Category clarity",
        "points": round(clarity_pts, 1),
        "max": 15,
    }
    score += clarity_pts

    # Subscription load (0–10, fewer recurring = better)
    sub_penalty = min(10, recurring_count * 2)
    sub_pts = max(0, 10 - sub_penalty)
    breakdown["subscription_load"] = {
        "label": "Recurring load",
        "points": round(sub_pts, 1),
        "max": 10,
    }
    score += sub_pts

    final = int(max(0, min(100, round(score))))
    suggestions = []
    if month_income > 0 and month_expense > month_income:
        suggestions.append("Reduce discretionary expenses to restore positive cash flow.")
    if budget_usage_pct > 90:
        suggestions.append("Review category budgets — several are near or over limit.")
    if other_category_pct > 30:
        suggestions.append("Categorize 'Other' transactions for sharper insights.")
    if savings_progress_avg < 0.3:
        suggestions.append("Increase contributions to savings goals this month.")
    if final >= 75:
        suggestions.append("Strong financial health — maintain current habits.")
    elif final < 50:
        suggestions.append("Focus on essentials and pause non-urgent subscriptions.")

    return {
        "score": final,
        "breakdown": breakdown,
        "suggestions": suggestions[:4],
    }
