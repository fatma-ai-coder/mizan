"""The Mizan agent: the LLM picks the right TOOL, Python runs it.

Think of a hospital receptionist (the LLM): you describe your problem in your
own words, and they send you to the right department (a tool). The receptionist
never treats you. The departments (Python functions) do the real work.

Tools:
  spending  -> how much did I spend? (pandas)
  check_sms -> is this message suspicious? (rules)
  zakat     -> how much Zakat? (formula)
  help      -> what can Mizan do?
"""
import json
import re

from mizan.copilot import CATEGORY_AR, CATEGORIES, PERIODS, check, compute, understand_offline
from mizan.llm import ask_llm
from mizan.scam import find_red_flags, is_scam
from mizan.zakat import estimate_savings, zakat_due

TOOLS = ["spending", "check_sms", "zakat", "help"]

ROUTER = f"""أنت موجّه طلبات في تطبيق ميزان. اختر أداة واحدة فقط وأرجع JSON فقط بدون شرح.
الأدوات:
- "spending": سؤال عن المصاريف. args: {{"category": واحد من {CATEGORIES}, "period": واحد من {PERIODS}}}
- "check_sms": المستخدم لصق رسالة ويسأل هل هي احتيال. args: {{"text": نص الرسالة كما هو}}
- "zakat": سؤال عن الزكاة. args: {{"gold_price": رقم إذا ذكره المستخدم وإلا null}}
- "help": أي شيء آخر. args: {{}}
إذا ما ذكر المستخدم فترة زمنية، period = "all".
الشكل: {{"tool": ..., "args": {{...}}}}
أمثلة:
"كم صرفت على المطاعم هالشهر؟" -> {{"tool": "spending", "args": {{"category": "restaurants", "period": "this_month"}}}}
"كم صرفت على التسوق؟" -> {{"tool": "spending", "args": {{"category": "shopping", "period": "all"}}}}
"وين أكثر شي صرفت عليه هالشهر؟" -> {{"tool": "spending", "args": {{"category": "all", "period": "this_month"}}}}
"كم زكاتي؟" -> {{"tool": "zakat", "args": {{"gold_price": null}}}}
"وصلتني: مبروك ربحت جائزة bit.ly/x هل هي نصب؟" -> {{"tool": "check_sms", "args": {{"text": "مبروك ربحت جائزة bit.ly/x"}}}}"""

def count_ar(n):
    """Arabic counting: 1 عملية, 2 عمليتين, 3-10 عمليات, 11+ عملية."""
    if n == 1: return "عملية وحدة"
    if n == 2: return "عمليتين"
    return f"{n} عمليات" if 3 <= n <= 10 else f"{n} عملية"


PERIOD_AR = {"this_month": "هالشهر", "last_month": "الشهر اللي فات", "all": "من البداية"}


def route(question):
    """The LLM chooses the tool. Returns (tool, args)."""
    raw = ask_llm(question, system=ROUTER, max_tokens=200)
    raw = raw.strip().strip("`").removeprefix("json").strip()
    plan = json.loads(raw[raw.find("{"): raw.rfind("}") + 1])
    return plan.get("tool"), plan.get("args") or {}


def route_offline(question):
    """Backup receptionist: simple keywords, used when the LLM is down."""
    q = question.lower()
    if "زكا" in q or "zakat" in q:
        return "zakat", {}
    if re.search(r"https?://|bit\.ly|www\.|\.\w{2,6}/", q) or any(w in q for w in ["احتيال", "نصب", "scam", "رسالة"]):
        return "check_sms", {"text": question}
    if any(w in q for w in ["صرفت", "مصاريف", "spent", "spend"]):
        return "spending", understand_offline(question)
    return "help", {}


def run(question, df, today=None, gold_price=485.0, use_llm=True):
    """Returns dict: tool, args, reply, source ('llm' or 'offline').
    use_llm=False skips the LLM (visitor reached the limit) and uses the backup."""
    try:
        if not use_llm:
            raise RuntimeError("AI limit reached")
        tool, args = route(question)
        source = "llm"
    except Exception:
        tool, args = route_offline(question)
        source = "offline"

    # Guardrail: only known tools, only allowed values
    if tool not in TOOLS:
        tool, args = "help", {}
    if tool == "help" and ("أكثر" in question or "most" in question.lower()):
        tool, args = "spending", understand_offline(question)  # "where did I spend the most?"

    if tool == "spending":
        order = check({"category": args.get("category"), "period": args.get("period")})
        if "أكثر" in question or "most" in question.lower():
            # "where did I spend the most?" -> compare every category, Python picks the top one
            totals = {c: compute(df, {"category": c, "period": order["period"]}, today)[0] for c in CATEGORIES if c != "all"}
            top = max(totals, key=totals.get)
            all_total = sum(totals.values())
            order = {"category": top, "period": order["period"]}
            reply = (f"أكثر شي صرفت عليه {PERIOD_AR[order['period']]}: {CATEGORY_AR[top]}، "
                     f"{totals[top]:,.2f} ريال ({totals[top] / all_total * 100:.0f}% من مصاريفك).") if all_total else "ما لقيت مصاريف في هالفترة."
        else:
            total, count = compute(df, order, today)
            reply = f"صرفت {total:,.2f} ريال على {CATEGORY_AR[order['category']]} {PERIOD_AR[order['period']]} ({count_ar(count)})."
        args = order

    elif tool == "check_sms":
        text = args.get("text") or question
        flags = find_red_flags(text)
        if is_scam(text):
            reply = "🚨 انتبه! فيها علامات احتيال: " + "، ".join(flags) + ". لا تضغط الرابط ولا تشارك أي رمز."
        elif flags:
            reply = "فيها علامة وحدة تستاهل الانتباه: " + "، ".join(flags) + ". تأكد من تطبيق بنكك الرسمي."
        else:
            reply = "ما لقيت علامات احتيال واضحة، بس دايماً تأكد من تطبيق بنكك الرسمي."
        args = {"flags": len(flags)}

    elif tool == "zakat":
        price = args.get("gold_price")
        price = float(price) if isinstance(price, (int, float)) and 50 < price < 5000 else gold_price
        savings = estimate_savings(df)
        due, nisab, _ = zakat_due(savings, price, full_year_held=True)
        if due:
            reply = (f"مدخراتك التقديرية {savings:,.2f} ريال، فوق النصاب ({nisab:,.0f}). "
                     f"إذا مرّ عليها حول هجري كامل، زكاتك التقديرية {due:,.2f} ريال.")
        else:
            reply = f"مدخراتك التقديرية {savings:,.2f} ريال، أقل من النصاب ({nisab:,.0f})، فما عليك زكاة."
        args = {"gold_price": price}

    else:
        reply = "أقدر أساعدك في ٣ أشياء: أحسب مصاريفك، أفحص رسالة مشبوهة، أو أقدّر زكاتك. جرّب: كم صرفت على المطاعم هالشهر؟"

    return {"tool": tool, "args": args, "reply": reply, "source": source}
