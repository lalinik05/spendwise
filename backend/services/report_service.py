"""PDF and CSV report generation for API exports."""
import calendar
import csv
import io
from datetime import datetime
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.services.dashboard_service import dashboard_payload
from backend.services.date_utils import month_bounds
from backend.utils.db import get_db


def export_expenses_csv(user_id: int, year: int | None = None, month: int | None = None) -> str:
    conn = get_db()
    output = io.StringIO()
    w = csv.writer(output)
    w.writerow(["date", "type", "category", "amount", "description", "source"])
    try:
        with conn.cursor() as cur:
            q = (
                "SELECT transaction_date, transaction_type, category, amount, description, source "
                "FROM expenses WHERE user_id = %s"
            )
            params = [user_id]
            if year and month and 1 <= month <= 12 and 2000 <= year <= 2100:
                s, e = month_bounds(year, month)
                q += " AND transaction_date BETWEEN %s AND %s"
                params.extend([s, e])
            q += " ORDER BY transaction_date DESC"
            cur.execute(q, params)
            for row in cur.fetchall():
                w.writerow(
                    [
                        row["transaction_date"],
                        row["transaction_type"],
                        row["category"],
                        row["amount"],
                        row["description"] or "",
                        row["source"],
                    ]
                )
    finally:
        conn.close()
    return output.getvalue()


def export_report_pdf(user_id: int, year: int | None = None, month: int | None = None) -> bytes:
    now = datetime.now()
    y = int(year) if year is not None else now.year
    m = int(month) if month is not None else now.month
    start_m, end_m = month_bounds(y, m)
    month_name = f"{calendar.month_name[m]} {y}"

    conn = get_db()
    user = {"name": "User", "email": ""}
    cat_rows = []
    recent = []
    month_income = Decimal("0")
    month_expense = Decimal("0")
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT name, email FROM users WHERE user_id = %s", (user_id,))
            urow = cur.fetchone()
            if urow:
                user = {"name": urow["name"], "email": urow["email"]}
            cur.execute(
                "SELECT COALESCE(SUM(CASE WHEN transaction_type='income' THEN amount ELSE 0 END),0) i, "
                "COALESCE(SUM(CASE WHEN transaction_type='expense' THEN amount ELSE 0 END),0) e "
                "FROM expenses WHERE user_id = %s AND transaction_date BETWEEN %s AND %s",
                (user_id, start_m, end_m),
            )
            r = cur.fetchone()
            month_income = Decimal(str(r["i"]))
            month_expense = Decimal(str(r["e"]))
            cur.execute(
                "SELECT category, SUM(amount) s FROM expenses WHERE user_id = %s AND transaction_type='expense' "
                "AND transaction_date BETWEEN %s AND %s GROUP BY category ORDER BY s DESC",
                (user_id, start_m, end_m),
            )
            cat_rows = cur.fetchall()
            cur.execute(
                "SELECT transaction_date, transaction_type, category, amount, description "
                "FROM expenses WHERE user_id = %s AND transaction_date BETWEEN %s AND %s "
                "ORDER BY transaction_date DESC, expense_id DESC LIMIT 15",
                (user_id, start_m, end_m),
            )
            recent = cur.fetchall()
    finally:
        conn.close()

    dash = dashboard_payload(user_id, year=y, month=m)
    score = dash.get("financial_score", 50)
    insights = dash.get("ai_insights") or []

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
    styles = getSampleStyleSheet()
    story = []
    title_style = ParagraphStyle(name="Title2", parent=styles["Heading1"], fontSize=18, spaceAfter=12)
    story.append(Paragraph("SpendWise — Financial Report", title_style))
    story.append(Paragraph(f"<b>User:</b> {user['name']} ({user['email']})", styles["Normal"]))
    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph(f"<b>Monthly summary — {month_name}</b>", styles["Heading2"]))
    story.append(
        Paragraph(
            f"Income: ₹{month_income} &nbsp; Expense: ₹{month_expense} &nbsp; Net: ₹{month_income - month_expense}",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 0.1 * inch))
    story.append(Paragraph(f"<b>Financial score:</b> {score}/100", styles["Normal"]))
    if insights:
        story.append(Spacer(1, 0.1 * inch))
        story.append(Paragraph("<b>AI insights</b>", styles["Heading3"]))
        for ins in insights[:6]:
            story.append(Paragraph(f"• {ins.get('text', '')}", styles["Normal"]))
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph("<b>Category breakdown (expenses)</b>", styles["Heading3"]))
    if cat_rows:
        data = [["Category", "Amount"]]
        for row in cat_rows:
            data.append([row["category"], str(row["s"])])
        t = Table(data, hAlign="LEFT")
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6366f1")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ]
            )
        )
        story.append(t)
    else:
        story.append(Paragraph("No expenses this month.", styles["Normal"]))
    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("<b>Recent transactions</b>", styles["Heading3"]))
    rdata = [["Date", "Type", "Category", "Amount", "Note"]]
    for row in recent:
        rdata.append(
            [
                str(row["transaction_date"]),
                row["transaction_type"],
                row["category"] or "",
                str(row["amount"]),
                (row["description"] or "")[:30],
            ]
        )
    rt = Table(rdata, colWidths=[1 * inch, 0.8 * inch, 1 * inch, 0.9 * inch, 2 * inch])
    rt.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 8)]))
    story.append(rt)
    doc.build(story)
    buf.seek(0)
    return buf.getvalue()
