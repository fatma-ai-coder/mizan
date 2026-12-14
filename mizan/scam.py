"""Step 3: flag scam SMS and explain why, in simple Arabic.

Two layers:
1. RULES find red flags (fast, free, explainable).
2. The LLM only EXPLAINS the flags the rules found. It doesn't decide.
"""
import re

LINK_RE = re.compile(
    r"(https?://\S+|www\.\S+|(?:bit\.ly|tinyurl\.com|cutt\.ly)/\S+"
    r"|\bwa\.me/\S+"                                                  # WhatsApp links
    r"|\b[\w-]+(?:\.[\w-]+)*\.(?:xyz|top|info|click|online)\b\S*)",  # bare links like spl-track.xyz
    re.IGNORECASE,
)

# Each red flag: name (shown to the user) -> words that trigger it
RED_FLAGS = {
    "يستعجلك ويخوّفك": ["فوراً", "فورا", "خلال 24", "24h", "إيقاف", "تعليق", "غرامة", "suspended", "blocked", "urgent", "now and"],
    "جائزة أو ربح مفاجئ": ["مبروك", "ربحت", "جائزة", "win", "winner", "prize", "congratulations", "gift", "claim", "selected"],
    "يطلب سداد مخالفة أو يعرض استرداد": ["مخالفة", "استرداد", "refund", "سدد الآن"],
    "يطلب التواصل عبر واتساب": ["واتساب", "الواتساب", "whatsapp"],
    "يطلب دفع رسوم توصيل أو جمارك": ["customs", "رسوم", "fee", "shipment", "parcel", "شحنتك"],
    "يطلب تحديث البيانات": ["تحديث", "حدّث", "حدث العنوان", "update"],
}

SUSPICIOUS_ENDINGS = (".info", ".top", ".xyz", ".click", ".online")
SHORTENERS = ("bit.ly", "tinyurl", "cutt.ly", "wa.me")


# Real banks send OTPs too, but they WARN you not to share them.
SAFE_WARNINGS = ["لا تشارك", "لا تعطي", "لن يطلب", "never share", "do not share", "don't share",
                 "do not disclose", "don't disclose", "never give", "will never ask"]
SECRET = "يطلب بيانات سرية (رقم البطاقة / رمز التحقق)"
SECRET_NOUN = re.compile(r"رمز|رقم بطاقتك|رقم البطاقة|بيانات بطاقتك|بيانات البطاقة|كلمة المرور|الرقم السري"
                         r"|\b(?:cvv|otp|code|password|pin|card number)\b")
REQUEST = re.compile(r"(?<!\w)(?:أدخل|ادخل|أرسل|ارسل|أرسله|ارسله|أرسلها|زودنا|زوّدنا|عطنا|اعطنا|قول لنا|شاركنا)(?!\w)"
                     r"|\b(?:reply with|send (?:us|me|the)|share (?:the|your)|enter your|tell (?:me|us)|give (?:us|me)"
                     r"|confirm your (?:password|card|pin|code)|provide your)\b")
# Strong flags count double: asking for secrets or a shady link is enough on its own.
GUARANTEE = "وعود ربح مضمون (ما فيه بنك يضمن ربح)"
STRONG = {SECRET, GUARANTEE}


def find_red_flags(text):
    flags = []
    lower = text.lower()
    for flag, words in RED_FLAGS.items():
        if any(w.lower() in lower for w in words):
            flags.append(flag)
    # Asking you to SEND or ENTER a secret = danger. Just mentioning a code = a normal bank OTP.
    if SECRET_NOUN.search(lower) and REQUEST.search(lower) and not any(w in lower for w in SAFE_WARNINGS):
        flags.append(SECRET)
    # "Guaranteed profit" = classic investment scam. No real bank promises it.
    if re.search(r"مضمون|guaranteed", lower) and re.search(r"ربح|أرباح|اربح|profit|return", lower):
        flags.append(GUARANTEE)
    # Banks call from official numbers (800/920...), never ask you to call a personal mobile
    if re.search(r"(?:اتصل|call|كلمنا|تواصل)[^\n]{0,40}\b05\d{8}\b", lower):
        flags.append("يطلب تتصل على رقم جوال شخصي (البنك يستخدم رقمه الرسمي)")
    for link in LINK_RE.findall(text):
        domain = re.sub(r"^https?://", "", link.lower()).split("/")[0]
        if domain.startswith(SHORTENERS) or domain.endswith(SUSPICIOUS_ENDINGS):
            flags.append(f"رابط مشبوه: {domain}")
        else:
            flags.append("يحتوي على رابط (البنوك نادراً ترسل روابط)")
    return flags


def risk_score(flags):
    """Strong flags (asks for secrets, shady link) = 2 points, others = 1."""
    return sum(2 if (f in STRONG or f.startswith("رابط مشبوه")) else 1 for f in flags)


def is_scam(text):
    # 2+ points = scam. One weak flag alone (e.g. just a link) = not enough.
    return risk_score(find_red_flags(text)) >= 2


def explain(text, flags):
    """Ask the LLM to explain OUR flags in simple Saudi Arabic. It doesn't judge on its own."""
    from mizan.llm import ask_llm
    prompt = (
        f"الرسالة:\n{text}\n\n"
        f"العلامات المشبوهة التي وجدها النظام: {', '.join(flags)}\n\n"
        "اشرح للمستخدم بلهجة سعودية بسيطة وفي 3 أسطر كحد أقصى: ليش هذي الرسالة خطيرة، "
        "ووش يسوي. لا تضيف علامات غير المذكورة."
    )
    return ask_llm(prompt, max_tokens=200)
