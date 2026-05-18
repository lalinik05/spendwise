"""SpendWise web routes (session + HTML dashboard)."""
import calendar
import csv
import io
from datetime import date, datetime
from decimal import Decimal
from functools import wraps

from flask import (
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
    Response,
)
from flask_mail import Message
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from werkzeug.security import check_password_hash, generate_password_hash

from backend.utils.db import get_db
from backend.services.auto_expense_service import auto_detect_expenses
from backend.services.dashboard_service import dashboard_payload
from backend.services.date_utils import month_bounds
from backend.services.group_service import compute_group_settlements


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated


def register_web_routes(app, mail, google, google_bp):
    @app.route("/")
    def index():
        if "user_id" in session:
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))


    @app.route("/register", methods=["GET", "POST"])
    def register():
        if "user_id" in session:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            if not name or not email or len(password) < 6:
                flash("Please fill all fields; password at least 6 characters.", "danger")
                return render_template("register.html")
            conn = get_db()
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT user_id FROM users WHERE email = %s", (email,))
                    if cur.fetchone():
                        flash("Email already registered.", "warning")
                        return render_template("register.html")
                    h = generate_password_hash(password)
                    cur.execute(
                        "INSERT INTO users (name, email, password, oauth_provider) VALUES (%s, %s, %s, %s)",
                        (name, email, h, "local"),
                    )
                    conn.commit()
                    uid = cur.lastrowid
                session["user_id"] = uid
                session["user_name"] = name
                session["user_email"] = email
                flash("Welcome to SpendWise!", "success")
                return redirect(url_for("dashboard"))
            finally:
                conn.close()
        return render_template("register.html")


    @app.route("/login", methods=["GET", "POST"])
    def login():
        if "user_id" in session:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            conn = get_db()
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM users WHERE email = %s", (email,))
                    user = cur.fetchone()
                if not user or not user.get("password") or not check_password_hash(user["password"], password):
                    flash("Invalid email or password.", "danger")
                    return render_template("login.html", google_enabled=bool(google_bp))
                session["user_id"] = user["user_id"]
                session["user_name"] = user["name"]
                session["user_email"] = user["email"]
                return redirect(url_for("dashboard"))
            finally:
                conn.close()
        return render_template("login.html", google_enabled=bool(google_bp))


    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out.", "info")
        return redirect(url_for("login"))


    # ---------------------------------------------------------------------------
    # Dashboard
    # ---------------------------------------------------------------------------
    @app.route("/dashboard")
    @login_required
    def dashboard():
        uid = session["user_id"]
        auto_detect_expenses(uid)
        y = request.args.get("year", type=int)
        m = request.args.get("month", type=int)
        d = dashboard_payload(uid, year=y, month=m)
        sy, sm = d["selected_year"], d["selected_month"]
        if sm == 1:
            prev_y, prev_m = sy - 1, 12
        else:
            prev_y, prev_m = sy, sm - 1
        if sm == 12:
            next_y, next_m = sy + 1, 1
        else:
            next_y, next_m = sy, sm + 1
        # Optional: flash last auto from session flag set by API
        last_auto = session.pop("last_auto_notify", None)
        return render_template(
            "dashboard.html",
            d=d,
            user_name=session.get("user_name"),
            last_auto_notify=last_auto,
            period_prev=(prev_y, prev_m),
            period_next=(next_y, next_m),
        )


    # ---------------------------------------------------------------------------
    # Expenses
    # ---------------------------------------------------------------------------
    @app.route("/expense/add", methods=["GET", "POST"])
    @login_required
    def add_expense():
        uid = session["user_id"]
        if request.method == "POST":
            try:
                amount = Decimal(request.form.get("amount", "0"))
                ttype = request.form.get("transaction_type", "expense")
                category = request.form.get("category", "Other").strip() or "Other"
                desc = request.form.get("description", "").strip()
                tdate = request.form.get("transaction_date") or date.today().isoformat()
            except Exception:
                flash("Invalid amount.", "danger")
                return render_template("add_expense.html")
            if amount <= 0:
                flash("Amount must be positive.", "danger")
                return render_template("add_expense.html")
            conn = get_db()
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO expenses (user_id, amount, transaction_type, category, description, transaction_date, source)
                        VALUES (%s, %s, %s, %s, %s, %s, 'manual')
                        """,
                        (uid, amount, ttype, category, desc, tdate),
                    )
                    conn.commit()
                flash("Transaction saved.", "success")
                return redirect(url_for("view_expenses"))
            finally:
                conn.close()
        return render_template("add_expense.html")


    @app.route("/expense/view")
    @login_required
    def view_expenses():
        uid = session["user_id"]
        category = request.args.get("category", "").strip()
        date_from = request.args.get("date_from", "").strip()
        date_to = request.args.get("date_to", "").strip()
        y = request.args.get("year", type=int)
        mo = request.args.get("month", type=int)
        conn = get_db()
        try:
            with conn.cursor() as cur:
                q = "SELECT * FROM expenses WHERE user_id = %s"
                params = [uid]
                if category:
                    q += " AND category = %s"
                    params.append(category)
                if y and mo and 1 <= mo <= 12 and 2000 <= y <= 2100:
                    s, e = month_bounds(y, mo)
                    q += " AND transaction_date BETWEEN %s AND %s"
                    params.extend([s, e])
                else:
                    if date_from:
                        q += " AND transaction_date >= %s"
                        params.append(date_from)
                    if date_to:
                        q += " AND transaction_date <= %s"
                        params.append(date_to)
                q += " ORDER BY transaction_date DESC, expense_id DESC"
                cur.execute(q, params)
                rows = cur.fetchall()
                cur.execute(
                    "SELECT DISTINCT category FROM expenses WHERE user_id = %s ORDER BY category",
                    (uid,),
                )
                cats = [r["category"] for r in cur.fetchall()]
        finally:
            conn.close()
        return render_template(
            "view_expenses.html",
            expenses=rows,
            categories=cats,
            filters={
                "category": category,
                "date_from": date_from,
                "date_to": date_to,
                "year": y,
                "month": mo,
            },
        )


    @app.route("/expense/delete/<int:eid>", methods=["POST"])
    @login_required
    def delete_expense(eid):
        uid = session["user_id"]
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM expenses WHERE expense_id = %s AND user_id = %s", (eid, uid))
                conn.commit()
            flash("Transaction deleted.", "info")
        finally:
            conn.close()
        return redirect(url_for("view_expenses"))


    @app.route("/export/expenses.csv")
    @login_required
    def export_expenses_csv():
        uid = session["user_id"]
        y = request.args.get("year", type=int)
        mo = request.args.get("month", type=int)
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
                params = [uid]
                if y and mo and 1 <= mo <= 12 and 2000 <= y <= 2100:
                    s, e = month_bounds(y, mo)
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
        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=spendwise_expenses.csv"},
        )


    # ---------------------------------------------------------------------------
    # Budgets, savings, reminders
    # ---------------------------------------------------------------------------
    @app.route("/budgets", methods=["GET", "POST"])
    @login_required
    def budgets():
        uid = session["user_id"]
        conn = get_db()
        try:
            if request.method == "POST":
                cat = request.form.get("category", "").strip()
                amt = request.form.get("amount", "0")
                try:
                    amount = Decimal(amt)
                except Exception:
                    flash("Invalid budget amount.", "danger")
                    return redirect(url_for("budgets"))
                if not cat or amount <= 0:
                    flash("Category and positive amount required.", "danger")
                    return redirect(url_for("budgets"))
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO budgets (user_id, category, amount, period)
                        VALUES (%s, %s, %s, 'monthly')
                        ON DUPLICATE KEY UPDATE amount = VALUES(amount)
                        """,
                        (uid, cat, amount),
                    )
                    conn.commit()
                flash("Budget saved.", "success")
                return redirect(url_for("budgets"))
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM budgets WHERE user_id = %s ORDER BY category", (uid,))
                rows = cur.fetchall()
        finally:
            conn.close()
        return render_template("budgets.html", budgets=rows)


    @app.route("/budgets/delete/<int:bid>", methods=["POST"])
    @login_required
    def delete_budget(bid):
        uid = session["user_id"]
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM budgets WHERE budget_id = %s AND user_id = %s", (bid, uid))
                conn.commit()
        finally:
            conn.close()
        return redirect(url_for("budgets"))


    @app.route("/savings", methods=["GET", "POST"])
    @login_required
    def savings():
        uid = session["user_id"]
        conn = get_db()
        try:
            if request.method == "POST":
                action = request.form.get("action", "add")
                if action == "add":
                    name = request.form.get("name", "").strip()
                    target = request.form.get("target_amount", "0")
                    deadline = request.form.get("deadline") or None
                    try:
                        t_amt = Decimal(target)
                    except Exception:
                        flash("Invalid target.", "danger")
                        return redirect(url_for("savings"))
                    if not name or t_amt <= 0:
                        flash("Name and target required.", "danger")
                        return redirect(url_for("savings"))
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO savings_goals (user_id, name, target_amount, saved_amount, deadline)
                            VALUES (%s, %s, %s, 0, %s)
                            """,
                            (uid, name, t_amt, deadline),
                        )
                        conn.commit()
                    flash("Goal created.", "success")
                else:
                    gid = int(request.form.get("goal_id", 0))
                    add_amt = request.form.get("add_amount", "0")
                    try:
                        add = Decimal(add_amt)
                    except Exception:
                        add = Decimal("0")
                    if gid and add > 0:
                        with conn.cursor() as cur:
                            cur.execute(
                                "UPDATE savings_goals SET saved_amount = saved_amount + %s WHERE goal_id = %s AND user_id = %s",
                                (add, gid, uid),
                            )
                            conn.commit()
                        flash("Progress updated.", "success")
                return redirect(url_for("savings"))
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM savings_goals WHERE user_id = %s ORDER BY goal_id DESC", (uid,))
                goals = cur.fetchall()
        finally:
            conn.close()
        return render_template("savings.html", goals=goals)


    @app.route("/reminders", methods=["GET", "POST"])
    @login_required
    def reminders():
        uid = session["user_id"]
        conn = get_db()
        try:
            if request.method == "POST":
                title = request.form.get("title", "").strip()
                when = request.form.get("reminder_date", "").strip()
                notes = request.form.get("notes", "").strip()
                if not title or not when:
                    flash("Title and date required.", "danger")
                    return redirect(url_for("reminders"))
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO reminders (user_id, title, notes, reminder_date, is_completed)
                        VALUES (%s, %s, %s, %s, 0)
                        """,
                        (uid, title, notes, when),
                    )
                    conn.commit()
                flash("Reminder added.", "success")
                return redirect(url_for("reminders"))
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM reminders WHERE user_id = %s ORDER BY reminder_date ASC LIMIT 50",
                    (uid,),
                )
                rows = cur.fetchall()
        finally:
            conn.close()
        return render_template("reminders.html", reminders=rows)


    @app.route("/reminders/complete/<int:rid>", methods=["POST"])
    @login_required
    def complete_reminder(rid):
        uid = session["user_id"]
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE reminders SET is_completed = 1 WHERE reminder_id = %s AND user_id = %s",
                    (rid, uid),
                )
                conn.commit()
        finally:
            conn.close()
        return redirect(url_for("reminders"))


    # ---------------------------------------------------------------------------
    # Groups
    # ---------------------------------------------------------------------------
    @app.route("/groups")
    @login_required
    def groups():
        uid = session["user_id"]
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT g.* FROM expense_groups g
                    INNER JOIN group_members gm ON gm.group_id = g.group_id
                    WHERE gm.user_id = %s
                    ORDER BY g.created_at DESC
                    """,
                    (uid,),
                )
                rows = cur.fetchall()
        finally:
            conn.close()
        return render_template("groups.html", groups=rows)


    @app.route("/groups/create", methods=["GET", "POST"])
    @login_required
    def create_group():
        uid = session["user_id"]
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if not name:
                flash("Group name required.", "danger")
                return render_template("create_group.html")
            conn = get_db()
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO expense_groups (name, created_by) VALUES (%s, %s)",
                        (name, uid),
                    )
                    gid = cur.lastrowid
                    cur.execute(
                        "INSERT INTO group_members (group_id, user_id) VALUES (%s, %s)",
                        (gid, uid),
                    )
                    conn.commit()
                flash("Group created.", "success")
                return redirect(url_for("group_detail", group_id=gid))
            finally:
                conn.close()
        return render_template("create_group.html")


    @app.route("/groups/<int:group_id>")
    @login_required
    def group_detail(group_id):
        uid = session["user_id"]
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT g.* FROM expense_groups g
                    JOIN group_members gm ON gm.group_id = g.group_id
                    WHERE g.group_id = %s AND gm.user_id = %s
                    """,
                    (group_id, uid),
                )
                grp = cur.fetchone()
                if not grp:
                    flash("Group not found.", "danger")
                    return redirect(url_for("groups"))
                cur.execute(
                    """
                    SELECT u.user_id, u.name, u.email FROM group_members gm
                    JOIN users u ON u.user_id = gm.user_id WHERE gm.group_id = %s
                    """,
                    (group_id,),
                )
                members = cur.fetchall()
                cur.execute(
                    """
                    SELECT ge.*, u.name AS payer_name FROM group_expenses ge
                    JOIN users u ON u.user_id = ge.paid_by
                    WHERE ge.group_id = %s ORDER BY ge.expense_date DESC, ge.group_expense_id DESC
                    """,
                    (group_id,),
                )
                expenses = cur.fetchall()
                cur.execute("SELECT user_id, name, email FROM users ORDER BY name")
                all_users = cur.fetchall()
        finally:
            conn.close()
        return render_template(
            "group_detail.html",
            group=grp,
            members=members,
            expenses=expenses,
            all_users=all_users,
        )


    @app.route("/groups/<int:group_id>/add_member", methods=["POST"])
    @login_required
    def add_group_member(group_id):
        uid = session["user_id"]
        member_id = int(request.form.get("user_id", 0))
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s",
                    (group_id, uid),
                )
                if not cur.fetchone():
                    flash("Not allowed.", "danger")
                    return redirect(url_for("groups"))
                cur.execute(
                    "INSERT IGNORE INTO group_members (group_id, user_id) VALUES (%s, %s)",
                    (group_id, member_id),
                )
                conn.commit()
            flash("Member added.", "success")
        finally:
            conn.close()
        return redirect(url_for("group_detail", group_id=group_id))


    @app.route("/groups/<int:group_id>/expense/add", methods=["GET", "POST"])
    @login_required
    def add_group_expense(group_id):
        uid = session["user_id"]
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s",
                    (group_id, uid),
                )
                if not cur.fetchone():
                    flash("Not a member.", "danger")
                    return redirect(url_for("groups"))
                cur.execute(
                    "SELECT u.user_id, u.name FROM group_members gm JOIN users u ON u.user_id = gm.user_id WHERE gm.group_id = %s",
                    (group_id,),
                )
                members = cur.fetchall()
            if request.method == "POST":
                try:
                    amount = Decimal(request.form.get("amount", "0"))
                except Exception:
                    flash("Invalid amount.", "danger")
                    return redirect(url_for("add_group_expense", group_id=group_id))
                paid_by = int(request.form.get("paid_by", uid))
                desc = request.form.get("description", "").strip()
                ed = request.form.get("expense_date") or date.today().isoformat()
                if amount <= 0 or not members:
                    flash("Invalid expense.", "danger")
                    return redirect(url_for("add_group_expense", group_id=group_id))
                n = len(members)
                base = (amount / n).quantize(Decimal("0.01"))
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO group_expenses (group_id, paid_by, amount, description, expense_date)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (group_id, paid_by, amount, desc, ed),
                    )
                    geid = cur.lastrowid
                    # Equal split: first n-1 get base share; last gets remainder so sums match amount
                    total_assigned = Decimal("0")
                    for i, mem in enumerate(members):
                        if i == n - 1:
                            part = (amount - total_assigned).quantize(Decimal("0.01"))
                        else:
                            part = base
                            total_assigned += part
                        cur.execute(
                            "INSERT INTO split_details (group_expense_id, user_id, share_amount) VALUES (%s, %s, %s)",
                            (geid, mem["user_id"], part),
                        )
                    conn.commit()
                flash("Group expense added (split equally).", "success")
                return redirect(url_for("group_detail", group_id=group_id))
        finally:
            conn.close()
        return render_template("add_group_expense.html", group_id=group_id, members=members)


    @app.route("/groups/<int:group_id>/balance")
    @login_required
    def group_balance(group_id):
        uid = session["user_id"]
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s",
                    (group_id, uid),
                )
                if not cur.fetchone():
                    flash("Not a member.", "danger")
                    return redirect(url_for("groups"))
                cur.execute("SELECT * FROM expense_groups WHERE group_id = %s", (group_id,))
                grp = cur.fetchone()
        finally:
            conn.close()
        settlements = compute_group_settlements(group_id)
        return render_template("group_balance.html", group=grp, settlements=settlements, group_id=group_id)


    @app.route("/groups/<int:group_id>/export-settlement.csv")
    @login_required
    def export_settlement_csv(group_id):
        uid = session["user_id"]
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s",
                    (group_id, uid),
                )
                if not cur.fetchone():
                    return redirect(url_for("groups"))
        finally:
            conn.close()
        settlements = compute_group_settlements(group_id)
        output = io.StringIO()
        w = csv.writer(output)
        w.writerow(["Debtor", "Creditor", "Amount"])
        for s in settlements:
            w.writerow([s["debtor_name"], s["creditor_name"], float(s["amount"])])
        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename=group_{group_id}_settlements.csv"},
        )


    # ---------------------------------------------------------------------------
    # PDF report & email
    # ---------------------------------------------------------------------------
    @app.route("/download-report")
    @login_required
    def download_report():
        uid = session["user_id"]
        conn = get_db()
        user = {"name": session.get("user_name"), "email": session.get("user_email")}
        now = datetime.now()
        y = request.args.get("year", type=int) or now.year
        m = request.args.get("month", type=int) or now.month
        start_m, end_m = month_bounds(y, m)
        month_name = f"{calendar.month_name[m]} {y}"
        cat_rows = []
        recent = []
        month_income = Decimal("0")
        month_expense = Decimal("0")
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT name, email FROM users WHERE user_id = %s", (uid,))
                urow = cur.fetchone()
                if urow:
                    user["name"] = urow["name"]
                    user["email"] = urow["email"]
                cur.execute(
                    "SELECT COALESCE(SUM(CASE WHEN transaction_type='income' THEN amount ELSE 0 END),0) i, "
                    "COALESCE(SUM(CASE WHEN transaction_type='expense' THEN amount ELSE 0 END),0) e "
                    "FROM expenses WHERE user_id = %s AND transaction_date BETWEEN %s AND %s",
                    (uid, start_m, end_m),
                )
                r = cur.fetchone()
                month_income = Decimal(str(r["i"]))
                month_expense = Decimal(str(r["e"]))
                cur.execute(
                    "SELECT category, SUM(amount) s FROM expenses WHERE user_id = %s AND transaction_type='expense' "
                    "AND transaction_date BETWEEN %s AND %s GROUP BY category ORDER BY s DESC",
                    (uid, start_m, end_m),
                )
                cat_rows = cur.fetchall()
                cur.execute(
                    "SELECT transaction_date, transaction_type, category, amount, description "
                    "FROM expenses WHERE user_id = %s AND transaction_date BETWEEN %s AND %s "
                    "ORDER BY transaction_date DESC, expense_id DESC LIMIT 15",
                    (uid, start_m, end_m),
                )
                recent = cur.fetchall()
        finally:
            conn.close()

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
        styles = getSampleStyleSheet()
        story = []
        title_style = ParagraphStyle(name="Title2", parent=styles["Heading1"], fontSize=18, spaceAfter=12)
        story.append(Paragraph("SpendWise — Financial Report", title_style))
        story.append(Paragraph(f"<b>User:</b> {user['name']} ({user['email']})", styles["Normal"]))
        story.append(Spacer(1, 0.2 * inch))
        story.append(Paragraph(f"<b>Monthly summary — {month_name}</b>", styles["Heading2"]))
        story.append(Paragraph(f"Income: ₹{month_income} &nbsp; Expense: ₹{month_expense} &nbsp; Net: ₹{month_income - month_expense}", styles["Normal"]))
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
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d6efd")),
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
        return Response(
            buf.getvalue(),
            mimetype="application/pdf",
            headers={"Content-Disposition": "attachment; filename=spendwise_report.pdf"},
        )


    @app.route("/send-email-summary")
    @login_required
    def send_email_summary():
        uid = session["user_id"]
        if not app.config.get("MAIL_USERNAME") or not app.config.get("MAIL_PASSWORD"):
            flash("Mail is not configured (set MAIL_USERNAME / MAIL_PASSWORD).", "warning")
            return redirect(url_for("dashboard"))
        d = dashboard_payload(uid, year=request.args.get("year", type=int), month=request.args.get("month", type=int))
        balance = d["balance"]
        suggestion = "Try moving 10% of income to savings this month."
        if d["month_expense"] > d["month_income"] and d["month_income"] > 0:
            suggestion = "Expenses exceeded income this month — trim discretionary spend."
        topm = d.get("top_merchants") or []
        topm_txt = ", ".join(f"{x['name']}: ₹{x['amount']:.0f}" for x in topm[:5]) if topm else "—"
        body = f"""
SpendWise Summary ({d['selected_month']}/{d['selected_year']})
-----------------
Month income: ₹{d['month_income']}
Month expense: ₹{d['month_expense']}
Month balance: ₹{balance}
Top category: {d['top_category']}
Top merchants: {topm_txt}
Saving suggestion: {suggestion}
"""
        msg = Message(subject="SpendWise — Your summary", recipients=[session.get("user_email")], body=body)
        try:
            mail.send(msg)
            flash("Summary email sent.", "success")
        except Exception as e:
            flash(f"Could not send email: {e}", "danger")
        return redirect(url_for("dashboard", year=d["selected_year"], month=d["selected_month"]))

    @app.route("/analytics")
    @login_required
    def analytics_portal():
        uid = session["user_id"]
        auto_detect_expenses(uid)
        d = dashboard_payload(uid, year=request.args.get("year", type=int), month=request.args.get("month", type=int))
        sy, sm = d["selected_year"], d["selected_month"]
        if sm == 1:
            prev_y, prev_m = sy - 1, 12
        else:
            prev_y, prev_m = sy, sm - 1
        if sm == 12:
            next_y, next_m = sy + 1, 1
        else:
            next_y, next_m = sy, sm + 1
        return render_template(
            "analytics.html",
            d=d,
            user_name=session.get("user_name"),
            period_prev=(prev_y, prev_m),
            period_next=(next_y, next_m),
        )

    @app.route("/test-sms")
    @login_required
    def test_sms_page():
        return render_template("test_sms.html")
