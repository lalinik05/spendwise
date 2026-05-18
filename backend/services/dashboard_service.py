"""Dashboard aggregates scoped by calendar month + charts/notifications."""
import calendar
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal

DEFAULT_CATEGORY = "Other"

from backend.utils.db import get_db
from backend.services.date_utils import _add_months, _prev_month, month_bounds
from backend.services.insights_service import compute_advanced_metrics, generate_insights
from backend.services.financial_score_service import calculate_financial_score_enhanced


def calculate_financial_score(
    month_income: Decimal,
    month_expense: Decimal,
    budget_usage_pct: float,
    savings_progress_avg: float,
):
    """Score 0–100 for the selected month context."""
    score = 50.0
    if month_income > 0:
        ratio = float(month_expense / month_income)
        score += max(0, min(35, (1 - min(ratio, 2.5)) * 35))
    else:
        score += 12 if month_expense == 0 else -15

    score += max(0, min(25, (100 - min(budget_usage_pct, 120)) * 0.22))
    score += max(0, min(25, savings_progress_avg * 25))
    return int(max(0, min(100, round(score))))


def _category_totals(cur, user_id: int, start_d: date, end_d: date):
    cur.execute(
        """
        SELECT category, SUM(amount) s FROM expenses WHERE user_id = %s AND transaction_type='expense'
        AND transaction_date BETWEEN %s AND %s GROUP BY category
        """,
        (user_id, start_d, end_d),
    )
    out = defaultdict(lambda: Decimal("0"))
    for row in cur.fetchall():
        out[row["category"] or "Other"] += Decimal(str(row["s"]))
    return out


def _top_merchants(cur, user_id: int, start_d: date, end_d: date, limit: int = 8):
    cur.execute(
        """
        SELECT description, category, amount FROM expenses
        WHERE user_id = %s AND transaction_type = 'expense'
        AND transaction_date BETWEEN %s AND %s
        """,
        (user_id, start_d, end_d),
    )
    agg = defaultdict(lambda: Decimal("0"))
    for row in cur.fetchall():
        desc = (row.get("description") or "").strip()
        cat = row.get("category") or "Other"
        if desc.startswith("Auto:"):
            name = desc[5:].strip() or "Unknown"
        else:
            name = (desc[:48] if desc else cat) or "Other"
        name = name.split("\n")[0].strip()
        agg[name] += Decimal(str(row["amount"]))
    items = sorted(agg.items(), key=lambda x: -x[1])[:limit]
    return [{"name": k, "amount": float(v)} for k, v in items]


def dashboard_payload(user_id: int, year: int | None = None, month: int | None = None):
    """
    Primary metrics (cards) = selected calendar month only.
    Charts: 6-month bar ending selected month; 12-month line for selected year.
    """
    conn = get_db()
    now = datetime.now()
    y = int(year) if year is not None else now.year
    m = int(month) if month is not None else now.month
    if m < 1 or m > 12:
        m = now.month
    if y < 2000 or y > 2100:
        y = now.year

    start_m, end_m = month_bounds(y, m)
    py, pm = _prev_month(y, m)
    ps, pe = month_bounds(py, pm)

    data = {
        "selected_year": y,
        "selected_month": m,
        "month_income": Decimal("0"),
        "month_expense": Decimal("0"),
        "month_balance": Decimal("0"),
        "last_month_income": Decimal("0"),
        "last_month_expense": Decimal("0"),
        "category_month": defaultdict(lambda: Decimal("0")),
        "prev_category_month": defaultdict(lambda: Decimal("0")),
        "monthly_bar": {"labels": [], "income": [], "expense": []},
        "yearly_line": {"labels": [], "amounts": []},
        "budget_rows": [],
        "budget_usage_pct": 0.0,
        "reminders_upcoming": [],
        "auto_expenses": [],
        "savings_goals": [],
        "notifications": [],
        "top_category": "—",
        "top_merchants": [],
        "financial_score": 50,
        "comparison_pct": None,
        "projected_month_expense": 0.0,
        "spending_heatmap": [],
        "avg_daily_spend": 0.0,
        "peak_spending_day": None,
        "peak_spending_amount": 0.0,
        "recurring_merchants": [],
        "savings_rate_pct": 0.0,
        "financial_score_breakdown": {},
        "score_suggestions": [],
        "ai_insights": [],
    }

    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COALESCE(SUM(CASE WHEN transaction_type='income' THEN amount ELSE 0 END),0) i, "
                "COALESCE(SUM(CASE WHEN transaction_type='expense' THEN amount ELSE 0 END),0) e "
                "FROM expenses WHERE user_id = %s AND transaction_date BETWEEN %s AND %s",
                (user_id, start_m, end_m),
            )
            r = cur.fetchone()
            data["month_income"] = Decimal(str(r["i"]))
            data["month_expense"] = Decimal(str(r["e"]))
            data["month_balance"] = data["month_income"] - data["month_expense"]

            cur.execute(
                "SELECT COALESCE(SUM(CASE WHEN transaction_type='income' THEN amount ELSE 0 END),0) i, "
                "COALESCE(SUM(CASE WHEN transaction_type='expense' THEN amount ELSE 0 END),0) e "
                "FROM expenses WHERE user_id = %s AND transaction_date BETWEEN %s AND %s",
                (user_id, ps, pe),
            )
            r = cur.fetchone()
            data["last_month_income"] = Decimal(str(r["i"]))
            data["last_month_expense"] = Decimal(str(r["e"]))

            for row in _category_totals(cur, user_id, start_m, end_m).items():
                data["category_month"][row[0]] = row[1]
            prev_cats = _category_totals(cur, user_id, ps, pe)
            for k, v in prev_cats.items():
                data["prev_category_month"][k] = v

            data["top_merchants"] = _top_merchants(cur, user_id, start_m, end_m)

            for i in range(5, -1, -1):
                yy, mm = _add_months(y, m, -i)
                s, e = month_bounds(yy, mm)
                label = f"{calendar.month_abbr[mm]} {yy}"
                cur.execute(
                    "SELECT COALESCE(SUM(CASE WHEN transaction_type='income' THEN amount ELSE 0 END),0) i, "
                    "COALESCE(SUM(CASE WHEN transaction_type='expense' THEN amount ELSE 0 END),0) ex "
                    "FROM expenses WHERE user_id = %s AND transaction_date BETWEEN %s AND %s",
                    (user_id, s, e),
                )
                rr = cur.fetchone()
                data["monthly_bar"]["labels"].append(label)
                data["monthly_bar"]["income"].append(float(rr["i"]))
                data["monthly_bar"]["expense"].append(float(rr["ex"]))

            data["yearly_line"]["labels"] = [calendar.month_abbr[mm] for mm in range(1, 13)]
            amounts = []
            for mm in range(1, 13):
                s, e = month_bounds(y, mm)
                cur.execute(
                    "SELECT COALESCE(SUM(amount),0) e FROM expenses WHERE user_id = %s AND transaction_type='expense' "
                    "AND transaction_date BETWEEN %s AND %s",
                    (user_id, s, e),
                )
                amounts.append(float(cur.fetchone()["e"]))
            data["yearly_line"]["amounts"] = amounts

            cur.execute("SELECT * FROM budgets WHERE user_id = %s", (user_id,))
            budgets = cur.fetchall()
            total_budget = Decimal("0")
            for b in budgets:
                cat = b["category"]
                spent = data["category_month"].get(cat, Decimal("0"))
                lim = Decimal(str(b["amount"]))
                total_budget += lim
                pct = float((spent / lim * 100) if lim > 0 else 0)
                data["budget_rows"].append(
                    {"category": cat, "limit": float(lim), "spent": float(spent), "pct": round(pct, 1)}
                )
                if pct >= 90:
                    data["notifications"].append(
                        {"type": "budget", "text": f"Budget alert: {cat} is at {pct:.0f}% of limit."}
                    )

            if total_budget > 0:
                spent_on_budgeted = sum(
                    data["category_month"].get(b["category"], Decimal("0")) for b in budgets
                )
                data["budget_usage_pct"] = float(spent_on_budgeted / total_budget * 100)

            cur.execute(
                "SELECT * FROM reminders WHERE user_id = %s AND is_completed = 0 AND reminder_date >= %s "
                "ORDER BY reminder_date ASC LIMIT 8",
                (user_id, now.strftime("%Y-%m-%d %H:%M:%S")),
            )
            data["reminders_upcoming"] = cur.fetchall()

            for rem in data["reminders_upcoming"][:3]:
                data["notifications"].append(
                    {
                        "type": "reminder",
                        "text": f"Reminder: {rem['title']} on {rem['reminder_date']}",
                    }
                )

            cur.execute(
                """
                SELECT * FROM expenses WHERE user_id = %s AND source = 'auto'
                AND transaction_date BETWEEN %s AND %s
                ORDER BY created_at DESC LIMIT 8
                """,
                (user_id, start_m, end_m),
            )
            data["auto_expenses"] = cur.fetchall()

            cur.execute("SELECT * FROM savings_goals WHERE user_id = %s", (user_id,))
            data["savings_goals"] = cur.fetchall()

            cur.execute(
                """
                SELECT * FROM expenses WHERE user_id = %s
                ORDER BY transaction_date DESC, expense_id DESC LIMIT 10
                """,
                (user_id,),
            )
            data["recent_transactions"] = cur.fetchall()

            adv = compute_advanced_metrics(cur, user_id, start_m, end_m)
            data.update(adv)

        if data["category_month"]:
            top = max(data["category_month"].items(), key=lambda x: x[1])
            data["top_category"] = top[0]

        lm_e = data["last_month_expense"]
        cm_e = data["month_expense"]
        if lm_e > 0:
            data["comparison_pct"] = round(float((cm_e - lm_e) / lm_e * 100), 1)
        elif cm_e > 0:
            data["comparison_pct"] = 100.0
        else:
            data["comparison_pct"] = 0.0

        if data["month_income"] > 0:
            data["savings_rate_pct"] = round(
                float((data["month_income"] - data["month_expense"]) / data["month_income"] * 100), 1
            )

        data["ai_insights"] = generate_insights(data)
        for ins in data["ai_insights"]:
            data["notifications"].append(
                {"type": ins.get("type", "insight"), "text": ins.get("text", "")}
            )

        prog = []
        for g in data["savings_goals"]:
            t = Decimal(str(g["target_amount"]))
            s = Decimal(str(g["saved_amount"]))
            if t > 0:
                prog.append(float(min(1.0, s / t)))
        sav_avg = sum(prog) / len(prog) if prog else 0.0

        total_exp_f = float(data["month_expense"]) if data["month_expense"] else 0
        other_pct = (
            float(data["category_month"].get("Other", 0)) / total_exp_f * 100
            if total_exp_f > 0
            else 0
        )
        score_result = calculate_financial_score_enhanced(
            data["month_income"],
            data["month_expense"],
            data["budget_usage_pct"],
            sav_avg,
            other_category_pct=other_pct,
            recurring_count=len(data.get("recurring_merchants") or []),
        )
        data["financial_score"] = score_result["score"]
        data["financial_score_breakdown"] = score_result["breakdown"]
        data["score_suggestions"] = score_result["suggestions"]

        dim = calendar.monthrange(y, m)[1]
        if (y, m) == (now.year, now.month) and now.day > 0:
            data["projected_month_expense"] = float(data["month_expense"] / Decimal(now.day) * Decimal(dim))
        else:
            data["projected_month_expense"] = float(data["month_expense"])

    finally:
        conn.close()

    if data["category_month"]:
        data["pie_labels"] = list(data["category_month"].keys())
        data["pie_values"] = [float(v) for v in data["category_month"].values()]
    else:
        data["pie_labels"] = ["No expenses"]
        data["pie_values"] = [0]

    # Back-compat keys for older templates / PDF: same as month scope
    data["balance"] = data["month_balance"]
    data["total_income"] = data["month_income"]
    data["total_expense"] = data["month_expense"]
    return data


def dashboard_json(user_id: int, year: int | None = None, month: int | None = None) -> dict:
    d = dashboard_payload(user_id, year=year, month=month)

    def dec(x):
        if isinstance(x, Decimal):
            return float(x)
        return x

    return {
        "year": d["selected_year"],
        "month": d["selected_month"],
        "balance": dec(d["month_balance"]),
        "month_income": dec(d["month_income"]),
        "month_expense": dec(d["month_expense"]),
        "month_balance": dec(d["month_balance"]),
        "last_month_income": dec(d["last_month_income"]),
        "last_month_expense": dec(d["last_month_expense"]),
        "financial_score": d["financial_score"],
        "budget_usage_pct": d["budget_usage_pct"],
        "comparison_pct": d["comparison_pct"],
        "projected_month_expense": d["projected_month_expense"],
        "top_category": d["top_category"],
        "top_merchants": d["top_merchants"],
        "monthly_bar": d["monthly_bar"],
        "yearly_line": d["yearly_line"],
        "pie_labels": d["pie_labels"],
        "pie_values": d["pie_values"],
        "budget_rows": d["budget_rows"],
        "notifications": d["notifications"],
        "reminders_upcoming": d["reminders_upcoming"],
        "savings_goals": [
            {
                **dict(g),
                "target_amount": dec(g.get("target_amount")),
                "saved_amount": dec(g.get("saved_amount")),
            }
            for g in d["savings_goals"]
        ],
        "auto_expenses": _serialize_expenses(d["auto_expenses"], dec),
        "recent_transactions": _serialize_expenses(d.get("recent_transactions", []), dec),
        "spending_heatmap": d.get("spending_heatmap", []),
        "avg_daily_spend": d.get("avg_daily_spend", 0),
        "peak_spending_day": d.get("peak_spending_day"),
        "peak_spending_amount": d.get("peak_spending_amount", 0),
        "recurring_merchants": d.get("recurring_merchants", []),
        "savings_rate_pct": d.get("savings_rate_pct", 0),
        "financial_score_breakdown": d.get("financial_score_breakdown", {}),
        "score_suggestions": d.get("score_suggestions", []),
        "ai_insights": d.get("ai_insights", []),
    }


def _serialize_expenses(rows, dec):
    out = []
    for e in rows:
        row = dict(e)
        row["amount"] = dec(row.get("amount"))
        if row.get("transaction_date"):
            row["transaction_date"] = str(row["transaction_date"])
        if row.get("created_at"):
            row["created_at"] = str(row["created_at"])
        out.append(row)
    return out

