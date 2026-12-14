"""Step 4: answer spending questions in Saudi dialect, from YOUR data.

The 3-step recipe:
1. UNDERSTAND: the LLM turns the question into a small JSON "order form".
2. CHECK:      Python makes sure the form only has allowed values (guardrail).
3. COMPUTE:    pandas does the math. The LLM never touches the numbers.
"""
import json
from datetime import date

import pandas as pd

from mizan.llm import ask_llm

CATEGORIES = ["restaurants", "groceries", "transport", "shopping", "bills", "all"]
PERIODS = ["this_month", "last_month", "all"]
CATEGORY_AR = {"restaurants": "المطاعم", "groceries": "البقالة", "transport": "المواصلات",
               "shopping": "التسوق", "bills": "الفواتير", "all": "كل شي"}

SYSTEM = f"""حوّل سؤال المستخدم عن مصاريفه إلى JSON فقط، بدون أي شرح.
الشكل: {{"category": ..., "period": ...}}
category واحد من: {CATEGORIES}
period واحد من: {PERIODS}
أمثلة:
"كم صرفت على المطاعم هالشهر؟" -> {{"category": "restaurants", "period": "this_month"}}
"How much on fuel last month?" -> {{"category": "transport", "period": "last_month"}}"""


def understand(question):
    """Step 1: question -> order form (JSON)."""
    raw = ask_llm(question, system=SYSTEM, max_tokens=60)
    raw = raw.strip().strip("`").removeprefix("json").strip()  # remove ``` if the model adds them
    return json.loads(raw)


def check(order):
    """Step 2: guardrail. Never trust the LLM's output blindly."""
    if order.get("category") not in CATEGORIES:
        order["category"] = "all"
    if order.get("period") not in PERIODS:
        order["period"] = "all"
    return order


def compute(df, order, today=None):
    """Step 3: pandas does the math."""
    today = today or date.today()
    df = df[df["direction"] == "debit"].copy()
    df["date"] = pd.to_datetime(df["date"])

    if order["period"] == "this_month":
        df = df[(df["date"].dt.year == today.year) & (df["date"].dt.month == today.month)]
    elif order["period"] == "last_month":
        last = (pd.Timestamp(today).replace(day=1) - pd.Timedelta(days=1))
        df = df[(df["date"].dt.year == last.year) & (df["date"].dt.month == last.month)]

    if order["category"] != "all":
        df = df[df["category"] == order["category"]]

    return round(df["amount"].sum(), 2), len(df)


# Backup brain: if the LLM is down, simple keywords still understand common questions.
OFFLINE_WORDS = {
    "restaurants": ["مطعم", "مطاعم", "أكل", "اكل", "كافيه", "قهوة", "restaurant", "food", "coffee"],
    "groceries": ["بقالة", "سوبرماركت", "تموينات", "مقاضي", "grocer"],
    "transport": ["بنزين", "وقود", "مواصلات", "أوبر", "uber", "fuel", "transport"],
    "shopping": ["تسوق", "ملابس", "مول", "shopping", "clothes"],
    "bills": ["فاتورة", "فواتير", "كهرباء", "جوال", "انترنت", "bill"],
}


def understand_offline(question):
    q = question.lower()
    cat = next((c for c, ws in OFFLINE_WORDS.items() if any(w in q for w in ws)), "all")
    if any(w in q for w in ["اللي فات", "الماضي", "last month"]):
        period = "last_month"
    elif any(w in q for w in ["هالشهر", "هذا الشهر", "الشهر هذا", "this month"]):
        period = "this_month"
    else:
        period = "all"
    return {"category": cat, "period": period}


def answer(question, df, today=None):
    """Returns (order, reply, source). source tells you which brain understood the question."""
    try:
        order, source = check(understand(question)), "llm"
    except Exception:
        order, source = check(understand_offline(question)), "offline"
    total, count = compute(df, order, today)
    period_ar = {"this_month": "هالشهر", "last_month": "الشهر اللي فات", "all": "من البداية"}[order["period"]]
    return order, f"صرفت {total:,.2f} ريال على {CATEGORY_AR[order['category']]} {period_ar} ({count} عملية).", source


def _old_answer(question, df):
    order = check(understand(question))
    total, count = compute(df, order)
    period_ar = {"this_month": "هالشهر", "last_month": "الشهر اللي فات", "all": "من البداية"}[order["period"]]
    # The sentence is a Python template: the number comes from pandas, not from the LLM.
    return order, f"صرفت {total:,.2f} ريال على {CATEGORY_AR[order['category']]} {period_ar} ({count} عملية)."
