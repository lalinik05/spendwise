"""Group settlement graph (Splitwise-style)."""
from collections import defaultdict
from decimal import Decimal

from backend.utils.db import get_db


def compute_group_settlements(group_id: int):
    """Return list of {debtor_id, creditor_id, amount, debtor_name, creditor_name}."""
    conn = get_db()
    nets = defaultdict(lambda: Decimal("0"))
    names = {}
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT ge.group_expense_id, ge.paid_by, ge.amount, sd.user_id, sd.share_amount
                FROM group_expenses ge
                JOIN split_details sd ON sd.group_expense_id = ge.group_expense_id
                WHERE ge.group_id = %s
                """,
                (group_id,),
            )
            seen_expense_ids = set()
            for row in cur.fetchall():
                geid = row["group_expense_id"]
                if geid not in seen_expense_ids:
                    seen_expense_ids.add(geid)
                    nets[row["paid_by"]] += Decimal(str(row["amount"]))
                nets[row["user_id"]] -= Decimal(str(row["share_amount"]))

            cur.execute(
                """
                SELECT u.user_id, u.name FROM group_members gm JOIN users u ON u.user_id = gm.user_id
                WHERE gm.group_id = %s
                """,
                (group_id,),
            )
            for row in cur.fetchall():
                names[row["user_id"]] = row["name"]
    finally:
        conn.close()

    debtors = sorted([(uid, -net) for uid, net in nets.items() if net < -Decimal("0.01")], key=lambda x: -x[1])
    creditors = sorted([(uid, net) for uid, net in nets.items() if net > Decimal("0.01")], key=lambda x: -x[1])

    settlements = []
    di, ci = 0, 0
    while di < len(debtors) and ci < len(creditors):
        du, d_amt = debtors[di]
        cu, c_amt = creditors[ci]
        pay = min(d_amt, c_amt)
        if pay > Decimal("0.005"):
            settlements.append(
                {
                    "debtor_id": du,
                    "creditor_id": cu,
                    "amount": pay,
                    "debtor_name": names.get(du, str(du)),
                    "creditor_name": names.get(cu, str(cu)),
                }
            )
        d_amt -= pay
        c_amt -= pay
        if d_amt <= Decimal("0.01"):
            di += 1
        else:
            debtors[di] = (du, d_amt)
        if c_amt <= Decimal("0.01"):
            ci += 1
        else:
            creditors[ci] = (cu, c_amt)

    return settlements


def compute_member_balances(group_id: int) -> list[dict]:
    """Per-member net balance: positive = others owe them, negative = they owe others."""
    conn = get_db()
    nets = defaultdict(lambda: Decimal("0"))
    paid_totals = defaultdict(lambda: Decimal("0"))
    share_totals = defaultdict(lambda: Decimal("0"))
    names = {}
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT ge.paid_by, sd.user_id, sd.share_amount
                FROM group_expenses ge
                JOIN split_details sd ON sd.group_expense_id = ge.group_expense_id
                WHERE ge.group_id = %s
                """,
                (group_id,),
            )
            for row in cur.fetchall():
                paid_by = row["paid_by"]
                uid = row["user_id"]
                share = Decimal(str(row["share_amount"]))
                paid_totals[paid_by] += Decimal("0")  # set on paid event below
                share_totals[uid] += share

            cur.execute(
                """
                SELECT ge.paid_by, ge.amount FROM group_expenses ge WHERE ge.group_id = %s
                """,
                (group_id,),
            )
            for row in cur.fetchall():
                paid_totals[row["paid_by"]] += Decimal(str(row["amount"]))

            cur.execute(
                """
                SELECT u.user_id, u.name FROM group_members gm
                JOIN users u ON u.user_id = gm.user_id WHERE gm.group_id = %s
                """,
                (group_id,),
            )
            for row in cur.fetchall():
                names[row["user_id"]] = row["name"]
                if row["user_id"] not in nets:
                    nets[row["user_id"]] = Decimal("0")
    finally:
        conn.close()

    for uid in names:
        nets[uid] = paid_totals.get(uid, Decimal("0")) - share_totals.get(uid, Decimal("0"))

    out = []
    for uid, name in names.items():
        net = nets[uid]
        out.append(
            {
                "user_id": uid,
                "name": name,
                "net": float(net),
                "paid_total": float(paid_totals.get(uid, Decimal("0"))),
                "share_total": float(share_totals.get(uid, Decimal("0"))),
                "status": "settled" if abs(net) < 0.01 else ("gets" if net > 0 else "owes"),
            }
        )
    out.sort(key=lambda x: -x["net"])
    return out


def _apply_expense_splits(cur, geid: int, amount: Decimal, members: list, splits: list | None):
    """Insert split_details for equal or custom splits."""
    if splits:
        total_assigned = Decimal("0")
        n = len(splits)
        for i, sp in enumerate(splits):
            uid = int(sp["user_id"])
            if i == n - 1:
                part = (amount - total_assigned).quantize(Decimal("0.01"))
            else:
                part = Decimal(str(sp["share_amount"])).quantize(Decimal("0.01"))
                total_assigned += part
            cur.execute(
                "INSERT INTO split_details (group_expense_id, user_id, share_amount) VALUES (%s, %s, %s)",
                (geid, uid, part),
            )
        return
    n = len(members)
    base = (amount / n).quantize(Decimal("0.01"))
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
