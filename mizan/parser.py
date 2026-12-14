"""Step 2: turn a messy bank SMS into a clean transaction.

We use regex (text patterns), NOT the LLM, because:
- it's instant and free
- it gives the same result every time
- it can't "invent" an amount
"""
import re
from datetime import datetime

# Some phones show Arabic-Indic digits (١٢٣). Turn them into 123 first.
# Also the Arabic decimal mark (٫) and thousands mark (٬): 1٬200٫50 -> 1,200.50
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")

# Pattern: a number like 1,250.00 or 89.5 that comes right after "مبلغ"/"SAR"/... or right before "ريال"/"SAR"
AMOUNT_RE = re.compile(
    r"(?:مبلغ:?|بمبلغ|SAR|Amount:?\s*SAR)\s*([\d,]+(?:\.\d+)?)"   # word BEFORE the number
    r"|([\d,]+(?:\.\d+)?)\s*(?:ريال|SAR)"                       # word AFTER the number
)
# Merchant = text after "لدى:/At:/at/من", stopping before a date, "في:", "on", "(", "بطاقة" or end of line
MERCHANT_RE = re.compile(
    r"(?:لدى:?|\bAt:?|\bat\b|من)\s*(.+?)"
    r"(?=\s+(?:في:?|بتاريخ|on\b|بطاقة)|\s+\d{1,4}[/-]\d|\s*\(|\n|$)",
    re.IGNORECASE,
)
DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}|\d{2}-\d{2}-\d{2})")
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%y"]

# keyword -> category (lowercase). Simple and explainable.
CATEGORY_KEYWORDS = {
    "restaurants": ["مطعم", "كافيه", "burger", "shawarma", "cafe"],
    "groceries": ["أسواق", "تموينات", "mart", "market"],
    "transport": ["وقود", "petro", "ride", "uber"],
    "shopping": ["mall", "متجر", "tech", "store"],
    "bills": ["فاتورة", "telecom", "internet", "bill"],
}


def find_amount(text):
    m = AMOUNT_RE.search(text)
    if not m:
        return None
    number = m.group(1) or m.group(2)
    return float(number.replace(",", ""))


def find_merchant(text):
    m = MERCHANT_RE.search(text)
    return m.group(1).strip() if m else None


def find_date(text):
    m = DATE_RE.search(text)
    if not m:
        return None
    for fmt in DATE_FORMATS:  # try each bank's date style until one fits
        try:
            return datetime.strptime(m.group(1), fmt).date().isoformat()
        except ValueError:
            pass
    return None


def find_category(merchant):
    if not merchant:
        return "other"
    name = merchant.lower()
    for category, words in CATEGORY_KEYWORDS.items():
        if any(w in name for w in words):
            return category
    return "other"


def find_direction(text):
    """Is money coming IN (credit) or going OUT (debit)?"""
    words = ["إيداع", "راتب", "deposit", "salary"]
    if any(w in text.lower() for w in words):
        return "credit"
    return "debit"


def parse_sms(text):
    text = text.translate(ARABIC_DIGITS)
    direction = find_direction(text)
    merchant = "Salary" if direction == "credit" else find_merchant(text)
    return {
        "amount": find_amount(text),
        "merchant": merchant,
        "category": "income" if direction == "credit" else find_category(merchant),
        "direction": direction,
        "date": find_date(text),
    }
