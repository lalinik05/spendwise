"""REST API v1 — JWT auth for Android & integrations."""
from datetime import date, datetime
from decimal import Decimal

from flask import Blueprint, Response, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from backend.utils.db import get_db
from backend.utils.jwt_tokens import issue_token, jwt_required
from backend.services.auto_expense_service import auto_detect_expenses
from backend.services.sms_parser import normalize_category
from backend.services.dashboard_service import dashboard_json, dashboard_payload
from backend.services.date_utils import month_bounds
from backend.services.group_service import (
    _apply_expense_splits,
    compute_group_settlements,
    compute_member_balances,
)
from backend.services.report_service import export_expenses_csv, export_report_pdf

api_bp = Blueprint("api_v1", __name__)


def _row_expense(e):
    return {
        "expense_id": e["expense_id"],
        "amount": float(e["amount"]),
        "transaction_type": e["transaction_type"],
        "category": e["category"],
        "description": e["description"],
        "transaction_date": str(e["transaction_date"]),
        "source": e["source"],
        "created_at": str(e["created_at"]) if e.get("created_at") else None,
    }


@api_bp.route("/auth/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not name or not email or len(password) < 6:
        return jsonify({"ok": False, "error": "invalid_input"}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT user_id FROM users WHERE email = %s", (email,))
            if cur.fetchone():
                return jsonify({"ok": False, "error": "email_exists"}), 409
            h = generate_password_hash(password)
            cur.execute(
                "INSERT INTO users (name, email, password, oauth_provider) VALUES (%s, %s, %s, %s)",
                (name, email, h, "local"),
            )
            conn.commit()
            uid = cur.lastrowid
    finally:
        conn.close()
    token = issue_token(uid, email, name)
    return jsonify({"ok": True, "token": token, "user": {"user_id": uid, "name": name, "email": email}})


@api_bp.route("/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        return jsonify({"ok": False, "error": "missing_credentials"}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cur.fetchone()
    finally:
        conn.close()
    if not user or not user.get("password") or not check_password_hash(user["password"], password):
        return jsonify({"ok": False, "error": "invalid_credentials"}), 401
    token = issue_token(user["user_id"], user["email"], user["name"])
    return jsonify(
        {
            "ok": True,
            "token": token,
            "user": {"user_id": user["user_id"], "name": user["name"], "email": user["email"]},
        }
    )


@api_bp.route("/auth/me", methods=["GET"])
@jwt_required
def api_me():
    uid = request.jwt_user_id
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT user_id, name, email FROM users WHERE user_id = %s", (uid,))
            u = cur.fetchone()
    finally:
        conn.close()
    if not u:
        return jsonify({"ok": False, "error": "not_found"}), 404
    return jsonify({"ok": True, "user": u})


@api_bp.route("/dashboard", methods=["GET"])
@jwt_required
def api_dashboard():
    uid = request.jwt_user_id
    auto_detect_expenses(uid)
    y = request.args.get("year", type=int)
    m = request.args.get("month", type=int)
    return jsonify({"ok": True, "dashboard": dashboard_json(uid, year=y, month=m)})


@api_bp.route("/transactions", methods=["GET"])
@jwt_required
def api_transactions_list():
    uid = request.jwt_user_id
    category = request.args.get("category", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()
    y = request.args.get("year", type=int)
    mm = request.args.get("month", type=int)
    conn = get_db()
    try:
        with conn.cursor() as cur:
            q = "SELECT * FROM expenses WHERE user_id = %s"
            params = [uid]
            if category:
                q += " AND category = %s"
                params.append(category)
            if y and mm and 1 <= mm <= 12 and 2000 <= y <= 2100:
                s, e = month_bounds(y, mm)
                q += " AND transaction_date BETWEEN %s AND %s"
                params.extend([s, e])
            else:
                if date_from:
                    q += " AND transaction_date >= %s"
                    params.append(date_from)
                if date_to:
                    q += " AND transaction_date <= %s"
                    params.append(date_to)
            q += " ORDER BY transaction_date DESC, expense_id DESC LIMIT 500"
            cur.execute(q, params)
            rows = cur.fetchall()
    finally:
        conn.close()
    return jsonify({"ok": True, "transactions": [_row_expense(r) for r in rows]})


@api_bp.route("/transactions", methods=["POST"])
@jwt_required
def api_transactions_create():
    uid = request.jwt_user_id
    data = request.get_json(silent=True) or {}
    try:
        amount = Decimal(str(data.get("amount", "0")))
    except Exception:
        return jsonify({"ok": False, "error": "invalid_amount"}), 400
    ttype = data.get("transaction_type", "expense")
    if ttype not in ("income", "expense"):
        ttype = "expense"
    category = normalize_category((data.get("category") or "Other").strip() or "Other")
    desc = (data.get("description") or "").strip()
    tdate = (data.get("transaction_date") or str(date.today())).strip()
    if amount <= 0:
        return jsonify({"ok": False, "error": "amount_positive"}), 400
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
            eid = cur.lastrowid
            cur.execute("SELECT * FROM expenses WHERE expense_id = %s", (eid,))
            row = cur.fetchone()
    finally:
        conn.close()
    return jsonify({"ok": True, "transaction": _row_expense(row)}), 201


@api_bp.route("/transactions/<int:eid>", methods=["DELETE"])
@jwt_required
def api_transactions_delete(eid):
    uid = request.jwt_user_id
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM expenses WHERE expense_id = %s AND user_id = %s", (eid, uid))
            conn.commit()
            deleted = cur.rowcount
    finally:
        conn.close()
    if not deleted:
        return jsonify({"ok": False, "error": "not_found"}), 404
    return jsonify({"ok": True})


@api_bp.route("/sms/sync", methods=["POST"])
@jwt_required
def api_sms_sync():
    """Batch SMS messages from device; dedupe via auto pipeline + duplicate expense check."""
    uid = request.jwt_user_id
    data = request.get_json(silent=True) or {}
    messages = data.get("messages")
    if messages is None and data.get("message"):
        messages = [data["message"]]
    if not messages or not isinstance(messages, list):
        return jsonify({"ok": False, "error": "messages_array_required"}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            for msg in messages:
                if not (msg or "").strip():
                    continue
                cur.execute(
                    "INSERT INTO sms_transactions (user_id, raw_message, is_processed) VALUES (%s, %s, 0)",
                    (uid, str(msg).strip()[:4000]),
                )
            conn.commit()
    finally:
        conn.close()
    detected = auto_detect_expenses(uid)
    return jsonify({"ok": True, "detected": detected, "count": len(messages)})


@api_bp.route("/analytics/summary", methods=["GET"])
@jwt_required
def api_analytics_summary():
    uid = request.jwt_user_id
    y = request.args.get("year", type=int)
    m = request.args.get("month", type=int)
    return jsonify({"ok": True, "dashboard": dashboard_json(uid, year=y, month=m)})


@api_bp.route("/groups", methods=["GET"])
@jwt_required
def api_groups_list():
    uid = request.jwt_user_id
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT g.*,
                  (SELECT COUNT(*) FROM group_members gm WHERE gm.group_id = g.group_id) AS member_count,
                  (SELECT COALESCE(SUM(amount),0) FROM group_expenses ge WHERE ge.group_id = g.group_id) AS total_spent
                FROM expense_groups g
                INNER JOIN group_members m ON m.group_id = g.group_id AND m.user_id = %s
                ORDER BY g.created_at DESC
                """,
                (uid,),
            )
            rows = cur.fetchall()
    finally:
        conn.close()
    out = []
    for r in rows:
        settlements = compute_group_settlements(r["group_id"])
        owed = sum(float(s["amount"]) for s in settlements if s["debtor_id"] == uid)
        out.append(
            {
                "group_id": r["group_id"],
                "name": r["name"],
                "created_at": str(r["created_at"]),
                "member_count": r["member_count"],
                "total_spent": float(r["total_spent"] or 0),
                "you_owe": round(owed, 2),
            }
        )
    return jsonify({"ok": True, "groups": out})


@api_bp.route("/groups", methods=["POST"])
@jwt_required
def api_groups_create():
    uid = request.jwt_user_id
    name = (request.get_json(silent=True) or {}).get("name", "").strip()
    if not name:
        return jsonify({"ok": False, "error": "name_required"}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO expense_groups (name, created_by) VALUES (%s, %s)",
                (name, uid),
            )
            gid = cur.lastrowid
            cur.execute("INSERT INTO group_members (group_id, user_id) VALUES (%s, %s)", (gid, uid))
            conn.commit()
    finally:
        conn.close()
    return jsonify({"ok": True, "group_id": gid}), 201


@api_bp.route("/groups/<int:group_id>", methods=["GET"])
@jwt_required
def api_group_detail(group_id):
    uid = request.jwt_user_id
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
                return jsonify({"ok": False, "error": "not_found"}), 404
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
    finally:
        conn.close()
    settlements = compute_group_settlements(group_id)
    balances = compute_member_balances(group_id)
    total_spent = sum(float(e["amount"]) for e in expenses)
    g = dict(grp)
    if g.get("created_at"):
        g["created_at"] = str(g["created_at"])
    return jsonify(
        {
            "ok": True,
            "group": g,
            "members": members,
            "expenses": [
                {
                    **dict(e),
                    "amount": float(e["amount"]),
                    "expense_date": str(e["expense_date"]),
                    "group_expense_id": e["group_expense_id"],
                }
                for e in expenses
            ],
            "settlements": [
                {
                    "debtor_id": s["debtor_id"],
                    "creditor_id": s["creditor_id"],
                    "amount": float(s["amount"]),
                    "debtor_name": s["debtor_name"],
                    "creditor_name": s["creditor_name"],
                }
                for s in settlements
            ],
            "balances": balances,
            "total_spent": total_spent,
        }
    )


@api_bp.route("/groups/<int:group_id>", methods=["PATCH"])
@jwt_required
def api_group_update(group_id):
    uid = request.jwt_user_id
    name = (request.get_json(silent=True) or {}).get("name", "").strip()
    if not name:
        return jsonify({"ok": False, "error": "name_required"}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s",
                (group_id, uid),
            )
            if not cur.fetchone():
                return jsonify({"ok": False, "error": "forbidden"}), 403
            cur.execute(
                "UPDATE expense_groups SET name = %s WHERE group_id = %s",
                (name, group_id),
            )
            conn.commit()
    finally:
        conn.close()
    return jsonify({"ok": True, "name": name})


@api_bp.route("/groups/<int:group_id>", methods=["DELETE"])
@jwt_required
def api_group_delete(group_id):
    uid = request.jwt_user_id
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT created_by FROM expense_groups WHERE group_id = %s", (group_id,))
            grp = cur.fetchone()
            if not grp:
                return jsonify({"ok": False, "error": "not_found"}), 404
            if grp["created_by"] != uid:
                return jsonify({"ok": False, "error": "forbidden"}), 403
            cur.execute("DELETE FROM expense_groups WHERE group_id = %s", (group_id,))
            conn.commit()
    finally:
        conn.close()
    return jsonify({"ok": True})


@api_bp.route("/groups/<int:group_id>/members", methods=["POST"])
@jwt_required
def api_group_add_member(group_id):
    uid = request.jwt_user_id
    email = (request.get_json(silent=True) or {}).get("email", "").strip().lower()
    if not email:
        return jsonify({"ok": False, "error": "email_required"}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s",
                (group_id, uid),
            )
            if not cur.fetchone():
                return jsonify({"ok": False, "error": "forbidden"}), 403
            cur.execute("SELECT user_id FROM users WHERE email = %s", (email,))
            row = cur.fetchone()
            if not row:
                return jsonify({"ok": False, "error": "user_not_found"}), 404
            mid = row["user_id"]
            cur.execute(
                "INSERT IGNORE INTO group_members (group_id, user_id) VALUES (%s, %s)",
                (group_id, mid),
            )
            conn.commit()
    finally:
        conn.close()
    return jsonify({"ok": True, "user_id": mid})


@api_bp.route("/groups/<int:group_id>/expenses", methods=["POST"])
@jwt_required
def api_group_add_expense(group_id):
    uid = request.jwt_user_id
    data = request.get_json(silent=True) or {}
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s",
                (group_id, uid),
            )
            if not cur.fetchone():
                return jsonify({"ok": False, "error": "forbidden"}), 403
            cur.execute(
                "SELECT u.user_id, u.name FROM group_members gm JOIN users u ON u.user_id = gm.user_id WHERE gm.group_id = %s",
                (group_id,),
            )
            members = cur.fetchall()
        try:
            amount = Decimal(str(data.get("amount", "0")))
        except Exception:
            return jsonify({"ok": False, "error": "invalid_amount"}), 400
        paid_by = int(data.get("paid_by", uid))
        desc = (data.get("description") or "").strip()
        ed = (data.get("expense_date") or str(date.today())).strip()
        if amount <= 0 or not members:
            return jsonify({"ok": False, "error": "invalid_expense"}), 400
        splits = data.get("splits")
        if splits and isinstance(splits, list):
            try:
                split_sum = sum(Decimal(str(s.get("share_amount", 0))) for s in splits)
            except Exception:
                return jsonify({"ok": False, "error": "invalid_splits"}), 400
            if abs(split_sum - amount) > Decimal("0.05"):
                return jsonify({"ok": False, "error": "split_total_mismatch"}), 400
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO group_expenses (group_id, paid_by, amount, description, expense_date)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (group_id, paid_by, amount, desc, ed),
            )
            geid = cur.lastrowid
            _apply_expense_splits(cur, geid, amount, members, splits if splits else None)
            conn.commit()
    finally:
        conn.close()
    return jsonify({"ok": True, "group_expense_id": geid}), 201


@api_bp.route("/groups/<int:group_id>/expenses/<int:expense_id>", methods=["DELETE"])
@jwt_required
def api_group_delete_expense(group_id, expense_id):
    uid = request.jwt_user_id
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s",
                (group_id, uid),
            )
            if not cur.fetchone():
                return jsonify({"ok": False, "error": "forbidden"}), 403
            cur.execute(
                "DELETE FROM group_expenses WHERE group_expense_id = %s AND group_id = %s",
                (expense_id, group_id),
            )
            deleted = cur.rowcount
            conn.commit()
            if not deleted:
                return jsonify({"ok": False, "error": "not_found"}), 404
    finally:
        conn.close()
    return jsonify({"ok": True})


@api_bp.route("/groups/<int:group_id>/expenses/<int:expense_id>", methods=["PUT"])
@jwt_required
def api_group_update_expense(group_id, expense_id):
    uid = request.jwt_user_id
    data = request.get_json(silent=True) or {}
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s",
                (group_id, uid),
            )
            if not cur.fetchone():
                return jsonify({"ok": False, "error": "forbidden"}), 403
            cur.execute(
                "SELECT group_expense_id FROM group_expenses WHERE group_expense_id = %s AND group_id = %s",
                (expense_id, group_id),
            )
            if not cur.fetchone():
                return jsonify({"ok": False, "error": "not_found"}), 404
            cur.execute(
                "SELECT u.user_id, u.name FROM group_members gm JOIN users u ON u.user_id = gm.user_id WHERE gm.group_id = %s",
                (group_id,),
            )
            members = cur.fetchall()
        try:
            amount = Decimal(str(data.get("amount", "0")))
        except Exception:
            return jsonify({"ok": False, "error": "invalid_amount"}), 400
        paid_by = int(data.get("paid_by", uid))
        desc = (data.get("description") or "").strip()
        ed = (data.get("expense_date") or str(date.today())).strip()
        splits = data.get("splits")
        if amount <= 0:
            return jsonify({"ok": False, "error": "invalid_expense"}), 400
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE group_expenses SET paid_by = %s, amount = %s, description = %s, expense_date = %s
                WHERE group_expense_id = %s AND group_id = %s
                """,
                (paid_by, amount, desc, ed, expense_id, group_id),
            )
            cur.execute("DELETE FROM split_details WHERE group_expense_id = %s", (expense_id,))
            _apply_expense_splits(cur, expense_id, amount, members, splits if splits else None)
            conn.commit()
    finally:
        conn.close()
    return jsonify({"ok": True})


@api_bp.route("/groups/<int:group_id>/members/<int:member_id>", methods=["DELETE"])
@jwt_required
def api_group_remove_member(group_id, member_id):
    uid = request.jwt_user_id
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s",
                (group_id, uid),
            )
            if not cur.fetchone():
                return jsonify({"ok": False, "error": "forbidden"}), 403
            cur.execute(
                "SELECT COUNT(*) AS c FROM group_members WHERE group_id = %s",
                (group_id,),
            )
            if cur.fetchone()["c"] <= 1:
                return jsonify({"ok": False, "error": "last_member"}), 400
            cur.execute(
                "DELETE FROM group_members WHERE group_id = %s AND user_id = %s",
                (group_id, member_id),
            )
            conn.commit()
    finally:
        conn.close()
    return jsonify({"ok": True})


@api_bp.route("/savings-goals", methods=["GET"])
@jwt_required
def api_savings_list():
    uid = request.jwt_user_id
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM savings_goals WHERE user_id = %s ORDER BY goal_id DESC",
                (uid,),
            )
            rows = cur.fetchall()
    finally:
        conn.close()
    for g in rows:
        g["target_amount"] = float(g["target_amount"])
        g["saved_amount"] = float(g["saved_amount"])
        if g.get("deadline"):
            g["deadline"] = str(g["deadline"])
    return jsonify({"ok": True, "goals": rows})


@api_bp.route("/savings-goals", methods=["POST"])
@jwt_required
def api_savings_create():
    uid = request.jwt_user_id
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    try:
        target = Decimal(str(data.get("target_amount", "0")))
    except Exception:
        return jsonify({"ok": False, "error": "invalid_target"}), 400
    deadline = data.get("deadline") or None
    if not name or target <= 0:
        return jsonify({"ok": False, "error": "invalid_input"}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO savings_goals (user_id, name, target_amount, saved_amount, deadline)
                VALUES (%s, %s, %s, 0, %s)
                """,
                (uid, name, target, deadline),
            )
            conn.commit()
            gid = cur.lastrowid
    finally:
        conn.close()
    return jsonify({"ok": True, "goal_id": gid}), 201


@api_bp.route("/savings-goals/<int:goal_id>/contribute", methods=["POST"])
@jwt_required
def api_savings_contribute(goal_id):
    uid = request.jwt_user_id
    try:
        add = Decimal(str((request.get_json(silent=True) or {}).get("amount", "0")))
    except Exception:
        return jsonify({"ok": False, "error": "invalid_amount"}), 400
    if add <= 0:
        return jsonify({"ok": False, "error": "invalid_amount"}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE savings_goals SET saved_amount = saved_amount + %s WHERE goal_id = %s AND user_id = %s",
                (add, goal_id, uid),
            )
            conn.commit()
    finally:
        conn.close()
    return jsonify({"ok": True})


@api_bp.route("/reminders", methods=["GET"])
@jwt_required
def api_reminders_list():
    uid = request.jwt_user_id
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM reminders WHERE user_id = %s ORDER BY reminder_date ASC LIMIT 100",
                (uid,),
            )
            rows = cur.fetchall()
    finally:
        conn.close()
    return jsonify({"ok": True, "reminders": rows})


@api_bp.route("/reminders", methods=["POST"])
@jwt_required
def api_reminders_create():
    uid = request.jwt_user_id
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    when = (data.get("reminder_date") or "").strip()
    notes = (data.get("notes") or "").strip()
    if not title or not when:
        return jsonify({"ok": False, "error": "invalid_input"}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO reminders (user_id, title, notes, reminder_date, is_completed)
                VALUES (%s, %s, %s, %s, 0)
                """,
                (uid, title, notes, when),
            )
            conn.commit()
            rid = cur.lastrowid
    finally:
        conn.close()
    return jsonify({"ok": True, "reminder_id": rid}), 201


@api_bp.route("/reminders/<int:rid>/complete", methods=["POST"])
@jwt_required
def api_reminders_complete(rid):
    uid = request.jwt_user_id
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
    return jsonify({"ok": True})


@api_bp.route("/budgets", methods=["GET"])
@jwt_required
def api_budgets_list():
    uid = request.jwt_user_id
    y = request.args.get("year", type=int)
    m = request.args.get("month", type=int)
    d = dashboard_json(uid, year=y, month=m)
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM budgets WHERE user_id = %s ORDER BY category", (uid,))
            rows = cur.fetchall()
    finally:
        conn.close()
    spent_map = {b["category"]: b["spent"] for b in d.get("budget_rows", [])}
    out = []
    for b in rows:
        cat = b["category"]
        lim = float(b["amount"])
        spent = spent_map.get(cat, 0.0)
        pct = round((spent / lim * 100) if lim > 0 else 0, 1)
        out.append(
            {
                "budget_id": b["budget_id"],
                "category": cat,
                "amount": lim,
                "spent": spent,
                "pct": pct,
                "period": b.get("period", "monthly"),
            }
        )
    return jsonify({"ok": True, "budgets": out})


@api_bp.route("/budgets", methods=["POST"])
@jwt_required
def api_budgets_create():
    uid = request.jwt_user_id
    data = request.get_json(silent=True) or {}
    cat = (data.get("category") or "").strip()
    try:
        amount = Decimal(str(data.get("amount", "0")))
    except Exception:
        return jsonify({"ok": False, "error": "invalid_amount"}), 400
    if not cat or amount <= 0:
        return jsonify({"ok": False, "error": "invalid_input"}), 400
    conn = get_db()
    try:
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
            bid = cur.lastrowid
    finally:
        conn.close()
    return jsonify({"ok": True, "budget_id": bid}), 201


@api_bp.route("/budgets/<int:bid>", methods=["DELETE"])
@jwt_required
def api_budgets_delete(bid):
    uid = request.jwt_user_id
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM budgets WHERE budget_id = %s AND user_id = %s", (bid, uid))
            conn.commit()
            deleted = cur.rowcount
    finally:
        conn.close()
    if not deleted:
        return jsonify({"ok": False, "error": "not_found"}), 404
    return jsonify({"ok": True})


@api_bp.route("/export/expenses.csv", methods=["GET"])
@jwt_required
def api_export_csv():
    uid = request.jwt_user_id
    y = request.args.get("year", type=int)
    m = request.args.get("month", type=int)
    content = export_expenses_csv(uid, year=y, month=m)
    return Response(
        content,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=spendwise_expenses.csv"},
    )


@api_bp.route("/export/report.pdf", methods=["GET"])
@jwt_required
def api_export_pdf():
    uid = request.jwt_user_id
    y = request.args.get("year", type=int)
    m = request.args.get("month", type=int)
    pdf_bytes = export_report_pdf(uid, year=y, month=m)
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": "attachment; filename=spendwise_report.pdf"},
    )


@api_bp.route("/notifications", methods=["GET"])
@jwt_required
def api_notifications():
    uid = request.jwt_user_id
    y = request.args.get("year", type=int)
    m = request.args.get("month", type=int)
    d = dashboard_payload(uid, year=y, month=m)
    items = []
    for n in d.get("notifications", []):
        items.append({"type": n.get("type", "info"), "message": n.get("text", "")})
    return jsonify({"ok": True, "items": items, "financial_score": d["financial_score"]})
