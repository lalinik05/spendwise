"""Auto expense pipeline from sms_transactions rows."""
from datetime import date

from backend.utils.db import get_db

from .sms_parser import detect_category, normalize_category, parse_sms


def _expense_duplicate(cur, user_id, amount, tdate, description):
    cur.execute(
        """
        SELECT expense_id FROM expenses
        WHERE user_id = %s AND amount = %s AND transaction_date = %s
          AND description = %s AND source = 'auto'
        LIMIT 1
        """,
        (user_id, amount, tdate, description),
    )
    return cur.fetchone() is not None


def auto_detect_expenses(user_id: int) -> list:
    """
    Process unprocessed sms_transactions: parse, insert expenses, mark processed.
    """
    conn = get_db()
    detected = []
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM sms_transactions WHERE user_id = %s AND is_processed = 0 ORDER BY sms_id",
                (user_id,),
            )
            rows = cur.fetchall()
            today = date.today()
            for row in rows:
                raw = row["raw_message"] or ""
                parsed = parse_sms(raw)
                if not parsed:
                    cur.execute(
                        "UPDATE sms_transactions SET is_processed = 1 WHERE sms_id = %s",
                        (row["sms_id"],),
                    )
                    continue
                amt = parsed["amount"]
                merch = parsed["merchant"] or "Unknown"
                ttype = parsed["transaction_type"]
                cat = normalize_category(
                    parsed.get("category") or detect_category(merch, ttype, raw)
                )
                desc = f"Auto: {merch}"

                if _expense_duplicate(cur, user_id, amt, today, desc):
                    cur.execute(
                        "UPDATE sms_transactions SET is_processed = 1, amount = %s, merchant = %s, "
                        "transaction_type = %s, category = %s WHERE sms_id = %s",
                        (amt, merch, ttype, cat, row["sms_id"]),
                    )
                    continue

                cur.execute(
                    """
                    INSERT INTO expenses (user_id, amount, transaction_type, category, description, transaction_date, source)
                    VALUES (%s, %s, %s, %s, %s, %s, 'auto')
                    """,
                    (user_id, amt, ttype, cat, desc, today),
                )
                cur.execute(
                    """
                    UPDATE sms_transactions SET is_processed = 1, amount = %s, merchant = %s,
                    transaction_type = %s, category = %s WHERE sms_id = %s
                    """,
                    (amt, merch, ttype, cat, row["sms_id"]),
                )
                detected.append({"amount": float(amt), "merchant": merch, "category": cat, "type": ttype})
            conn.commit()
    finally:
        conn.close()
    return detected
