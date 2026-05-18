"""
Advanced SMS financial transaction parser.
Filters noise (OTP, promos, alerts) and extracts structured transaction data.
Every parsed transaction receives category='Other' when uncertain.
"""
import re
from decimal import Decimal, InvalidOperation
from typing import Any

DEFAULT_CATEGORY = "Other"

# ── Ignore: never treat as transactions ─────────────────────────────────────
IGNORE_KEYWORDS = (
    "otp",
    "one time password",
    "one-time password",
    "verification code",
    "verify your",
    "login code",
    "secure access code",
    "do not share",
    "customer grievance",
    "grievance",
    "service ticket",
    "ticket id",
    "support team",
    "customer support",
    "blocked account",
    "account blocked",
    "emi due",
    "emi reminder",
    "recharge reminder",
    "statement generated",
    "e-statement",
    "estatement",
    "cashback offer",
    "reward points",
    "won rs",
    "win rs",
    "pre approved",
    "pre-approved",
    "loan approved",
    "click here",
    "limited period offer",
    "bit.ly",
    "failed transaction",
    "transaction failed",
    "could not be processed",
    "unsuccessful",
    "declined",
    "insufficient balance",
    "low balance alert",
    "minimum balance",
    "service notification",
    "app notification",
)

IGNORE_PATTERNS = [
    re.compile(r"\b\d{4,8}\s+is\s+(?:your\s+)?otp\b", re.I),
    re.compile(r"\botp\s+(?:for|is|to|to\s+approve)\b", re.I),
    re.compile(r"\bone[\s-]?time\s+password\b", re.I),
    re.compile(r"\bverification\s+code\b", re.I),
    re.compile(r"\b(?:txn|transaction)\s+failed\b", re.I),
    re.compile(r"\bpayment\s+failed\b", re.I),
]

# ── Must contain at least one financial action keyword ───────────────────────
FINANCIAL_KEYWORDS = (
    "credited",
    "debited",
    "spent",
    "paid",
    "received",
    "withdrawn",
    "withdrawal",
    "transaction",
    "purchase",
    "upi",
    "imps",
    "neft",
    "rtgs",
    "payment",
    "sent",
    "transferred",
    "transfer to",
    "transfer from",
    "deposited",
    "deposit",
)

# ── Merchant → category (longest match wins via scan) ───────────────────────
MERCHANT_CATEGORY_MAP: dict[str, str] = {
    # Food
    "swiggy": "Food",
    "zomato": "Food",
    "dominos": "Food",
    "domino": "Food",
    "mcdonalds": "Food",
    "mcdonald": "Food",
    "kfc": "Food",
    "pizza hut": "Food",
    "eatfit": "Food",
    # Shopping
    "flipkart": "Shopping",
    "amazon": "Shopping",
    "myntra": "Shopping",
    "ajio": "Shopping",
    "meesho": "Shopping",
    "nykaa": "Shopping",
    # Travel
    "uber": "Travel",
    "ola": "Travel",
    "irctc": "Travel",
    "rapido": "Travel",
    "makemytrip": "Travel",
    "redbus": "Travel",
    # Entertainment
    "netflix": "Entertainment",
    "spotify": "Entertainment",
    "youtube": "Entertainment",
    "prime video": "Entertainment",
    "hotstar": "Entertainment",
    "bookmyshow": "Entertainment",
    # Groceries
    "blinkit": "Groceries",
    "zepto": "Groceries",
    "bigbasket": "Groceries",
    "dunzo": "Groceries",
    "instamart": "Groceries",
    # Utilities
    "jio": "Utilities",
    "airtel": "Utilities",
    "vi ": "Utilities",
    "bsnl": "Utilities",
    "electricity": "Utilities",
    "broadband": "Utilities",
    "water bill": "Utilities",
    # Healthcare
    "apollo": "Healthcare",
    "pharmeasy": "Healthcare",
    "1mg": "Healthcare",
    "hospital": "Healthcare",
    "pharmacy": "Healthcare",
    # Government / salary handled separately
    "government": "Government",
    "govt": "Government",
    "dbt": "Government",
}

CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Food": ("food", "restaurant", "cafe", "dining"),
    "Travel": ("travel", "cab", "metro", "flight", "hotel"),
    "Shopping": ("shopping", "mall", "store"),
    "Entertainment": ("entertainment", "movie", "subscription"),
    "Groceries": ("grocery", "groceries"),
    "Utilities": ("recharge", "bill payment", "utility", "broadband"),
    "Healthcare": ("medical", "medicine", "health"),
    "Education": ("college", "university", "fee", "tuition", "iiit"),
    "Government": ("dbt", "govt", "government", "subsidy", "scholarship"),
    "Salary": ("salary", "payroll", "stipend", "wages"),
    "Refund": ("refund", "reversal", "reversed", "cashback credited"),
    "Income": ("salary", "payroll", "stipend", "interest credited"),
}

BANK_PATTERNS = [
    (re.compile(r"\b(sbi|state bank)\b", re.I), "SBI"),
    (re.compile(r"\bhdfc\b", re.I), "HDFC"),
    (re.compile(r"\bicici\b", re.I), "ICICI"),
    (re.compile(r"\baxis\b", re.I), "Axis"),
    (re.compile(r"\bkotak\b", re.I), "Kotak"),
    (re.compile(r"\bpnb\b", re.I), "PNB"),
    (re.compile(r"\bbob\b", re.I), "BOB"),
    (re.compile(r"\byes bank\b", re.I), "Yes Bank"),
    (re.compile(r"\bindusind\b", re.I), "IndusInd"),
]

PAYMENT_METHOD_PATTERNS = [
    (re.compile(r"\bupi\b", re.I), "UPI"),
    (re.compile(r"\bimps\b", re.I), "IMPS"),
    (re.compile(r"\bneft\b", re.I), "NEFT"),
    (re.compile(r"\brtgs\b", re.I), "RTGS"),
    (re.compile(r"\bdebitcard\b|\bdebit card\b", re.I), "Debit Card"),
    (re.compile(r"\bcreditcard\b|\bcredit card\b", re.I), "Credit Card"),
    (re.compile(r"\bwallet\b|\bpaytm\b|\bphonepe\b|\bgpay\b", re.I), "Wallet"),
]

AMOUNT_PATTERNS = [
    re.compile(r"(?:₹|Rs\.?|INR)\s*([\d,]+(?:\.\d{1,2})?)", re.I),
    re.compile(r"(?:credited|debited|paid|spent|sent|received|withdrawn)\s+(?:by|of|for)?\s*(?:Rs\.?|INR|₹)?\s*([\d,]+(?:\.\d{1,2})?)", re.I),
    re.compile(r"(?:Rs\.?|INR)\s*([\d,]+(?:\.\d{1,2})?)\s+(?:has been|is|was)", re.I),
]

MERCHANT_PATTERNS = [
    re.compile(r"linked to mobile.*?-([A-Za-z][A-Za-z0-9\s\-\.&]{1,40})", re.I),
    re.compile(r"(?:paid|payment|sent|debited|spent).*?\bto\s+([A-Za-z0-9][A-Za-z0-9\s\-\.&]{1,40})", re.I),
    re.compile(r"\bat\s+([A-Za-z0-9][A-Za-z0-9\s\-\.&]{1,40})", re.I),
    re.compile(r"(?:credited|received).*?\bfrom\s+([A-Za-z0-9][A-Za-z0-9\s\-\.&]{1,40})", re.I),
    re.compile(r"(?:credited|received).*?\bby\s+([A-Za-z0-9][A-Za-z0-9\s\-\.&]{1,40})", re.I),
    re.compile(r"upi[-/]([A-Za-z0-9.\-_@]{3,40})", re.I),
    re.compile(r"VPA[:\s]+([A-Za-z0-9.\-_@]+)", re.I),
]

RECURRING_HINTS = ("subscription", "netflix", "spotify", "prime", "emi", "autopay", "auto debit", "standing instruction")


def should_ignore_sms(message: str) -> bool:
    if not message or not message.strip():
        return True
    low = message.lower().strip()
    for pat in IGNORE_PATTERNS:
        if pat.search(message):
            return True
    for kw in IGNORE_KEYWORDS:
        if kw in low:
            return True
    return False


def has_financial_signal(message: str) -> bool:
    low = message.lower()
    return any(kw in low for kw in FINANCIAL_KEYWORDS)


def _normalize_amount(value: str) -> Decimal | None:
    try:
        amt = Decimal(value.replace(",", "").strip())
        if amt > 0:
            return amt
    except (InvalidOperation, ValueError):
        pass
    return None


def _extract_amount(text: str) -> Decimal | None:
    for pat in AMOUNT_PATTERNS:
        m = pat.search(text)
        if m:
            amt = _normalize_amount(m.group(1))
            if amt:
                return amt
    return None


def _detect_bank(text: str) -> str | None:
    for pat, name in BANK_PATTERNS:
        if pat.search(text):
            return name
    return None


def _detect_payment_method(text: str) -> str | None:
    for pat, name in PAYMENT_METHOD_PATTERNS:
        if pat.search(text):
            return name
    return None


def _clean_merchant(raw: str) -> str:
    if not raw:
        return "Unknown"
    n = raw.lower()
    n = re.sub(r"\(.*?\)", "", n)
    for noise in (
        "imps", "ref", "refno", "credited", "debited", "payment", "received",
        "sent", " on ", " by ", "-sbi", "-hdfc", "-icici", "upi",
    ):
        n = n.replace(noise, " ")
    n = re.sub(r"[^a-z0-9\s]", " ", n)
    n = re.sub(r"\s+", " ", n).strip()
    if not n or len(n) < 2:
        return "Unknown"
    # Map known substrings to canonical merchant names
    for key, _cat in MERCHANT_CATEGORY_MAP.items():
        if key in n:
            return key.title() if key != "vi " else "Vi"
    if len(n) <= 3 or re.fullmatch(r"[a-z0-9]{6,}@", n):
        return "Unknown"
    return n.title()[:48]


def _merchant_from_text(text: str, low: str) -> str:
    for key in MERCHANT_CATEGORY_MAP:
        if key.strip() in low:
            return _clean_merchant(key)
    for pat in MERCHANT_PATTERNS:
        m = pat.search(text)
        if m:
            cleaned = _clean_merchant(m.group(1))
            if cleaned != "Unknown":
                return cleaned
    return "Unknown"


def _is_refund(low: str) -> bool:
    return any(k in low for k in ("refund", "reversal", "reversed", "cashback credited"))


def _is_salary(low: str) -> bool:
    return any(k in low for k in ("salary", "payroll", "stipend", "wages"))


def _detect_transaction_type(low: str, is_refund: bool) -> str:
    if is_refund:
        return "income"
    income_kw = (
        "credited", "received", "deposited", "deposit", "salary",
        "payroll", "stipend", "refund", "reversal", "cashback credited",
    )
    expense_kw = (
        "debited", "paid", "spent", "purchase", "withdrawn", "withdrawal",
        "sent to", "payment of", "transferred to",
    )
    if any(k in low for k in income_kw):
        return "income"
    if any(k in low for k in expense_kw):
        return "expense"
    return "expense"


def detect_category(merchant: str, transaction_type: str = "expense", message: str = "") -> str:
    """Always returns a non-empty category; defaults to Other."""
    low_msg = (message or "").lower()
    merch_low = (merchant or "Unknown").lower()

    if _is_refund(low_msg):
        return "Refund"

    if transaction_type == "income":
        if _is_salary(low_msg) or any(k in merch_low for k in ("salary", "payroll", "employer")):
            return "Salary"
        if any(k in low_msg or k in merch_low for k in ("dbt", "govt", "government", "subsidy", "scholarship")):
            return "Government"
        return "Income"

    # Merchant map (longest key first)
    for key in sorted(MERCHANT_CATEGORY_MAP.keys(), key=len, reverse=True):
        if key.strip() in merch_low or key.strip() in low_msg:
            return MERCHANT_CATEGORY_MAP[key]

    # Keyword fallback on combined text
    combined = f"{merch_low} {low_msg}"
    for category, keywords in CATEGORY_KEYWORDS.items():
        if category in ("Income", "Salary", "Refund"):
            continue
        if any(kw in combined for kw in keywords):
            return category

    return DEFAULT_CATEGORY


def normalize_category(category: str | None) -> str:
    if not category or not str(category).strip():
        return DEFAULT_CATEGORY
    return str(category).strip()


def parse_sms(message: str) -> dict[str, Any] | None:
    if should_ignore_sms(message):
        return None
    if not has_financial_signal(message):
        return None

    text = message.strip()
    low = text.lower()

    amount = _extract_amount(text)
    if not amount:
        return None

    is_refund = _is_refund(low)
    transaction_type = _detect_transaction_type(low, is_refund)

    merchant = _merchant_from_text(text, low)
    if merchant == "Unknown" and any(k in low for k in ("dbt", "govt", "government")):
        merchant = "Government"

    category = detect_category(merchant, transaction_type, text)
    category = normalize_category(category)

    bank = _detect_bank(text)
    payment_method = _detect_payment_method(text)
    is_recurring = any(h in low for h in RECURRING_HINTS)

    if merchant == "Government" or category == "Government":
        description = "Govt / DBT credit" if transaction_type == "income" else "Government payment"
    elif is_refund:
        description = f"Refund: {merchant}"
    elif transaction_type == "income":
        description = f"{merchant} credit"
    else:
        description = f"{merchant} expense"

    return {
        "amount": amount,
        "merchant": merchant,
        "transaction_type": transaction_type,
        "category": category,
        "description": description,
        "bank": bank,
        "payment_method": payment_method,
        "is_recurring": is_recurring,
        "is_refund": is_refund,
    }
