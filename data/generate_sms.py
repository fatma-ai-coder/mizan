"""Generate a synthetic Saudi bank SMS dataset for Mizan.

Every message is FAKE. Bank names are fictional. Because we generate each SMS
from known values, we also know the correct answer (the "label") for each one.
That is what lets us measure accuracy later.
"""
import csv
import random
from datetime import date, timedelta

random.seed(42)  # same "random" data every run, so results are reproducible

BANKS = ["بنك الواحة", "Najm Bank", "مصرف الرمال"]

# category -> merchants (generic, fictional names)
# Persona: a young employee in Jeddah (normal salary, everyday spending)
MERCHANTS = {
    "restaurants": ["مطعم الريف", "كافيه المجلس", "Burger Spot", "Shawarma House", "The Grand Cafe"],
    "groceries": ["أسواق النخبة", "تموينات الحي", "Fresh Mart", "Gourmet Market"],
    "transport": ["Petro Station", "RideNow", "محطة وقود الطريق"],
    "shopping": ["Style Mall", "TechZone", "متجر العطور"],
    "bills": ["فاتورة الجوال", "فاتورة الكهرباء", "Internet Plus"],
}
# category -> (share of purchases, min SAR, max SAR)
SPEND = {"restaurants": (0.32, 25, 220), "groceries": (0.22, 60, 650), "transport": (0.20, 50, 220),
         "shopping": (0.14, 120, 1400), "bills": (0.12, 120, 550)}
MONTHLY_SALARY = 18000
TODAY = date(2026, 12, 13)

# ---- Legit transaction templates -------------------------------------------
# Placeholders: {bank} {card} {amount} {merchant} {date}
PURCHASE_TEMPLATES = [
    ("ar", "{bank}\nشراء عبر نقاط البيع\nبطاقة: مدى *{card}\nمبلغ: {amount} ريال\nلدى: {merchant}\nفي: {date}"),
    ("en", "{bank}\nPOS Purchase\nCard: mada *{card}\nAmount: SAR {amount}\nAt: {merchant}\nOn: {date}"),
    ("ar", "شراء إنترنت\nبمبلغ {amount} SAR\nمن {merchant}\nبطاقة ائتمانية *{card}\n{date}\n{bank}"),
    # TODO(Fatma): add 2 templates of your own, one Arabic, one English.
    # Write them the way real bank SMS look on your phone (mixed AR/EN, odd line order).
]

SALARY_TEMPLATES = [
    ("ar", "{bank}\nإيداع راتب\nمبلغ: {amount} ريال\nإلى حساب: *{card}\nفي: {date}"),
    ("en", "{bank}: Salary deposit of SAR {amount} to account *{card} on {date}"),
]

# ---- Scam templates (no amount/merchant labels) ----------------------------
SCAM_TEMPLATES = [
    ("ar", "عميلنا العزيز، تم إيقاف بطاقتك مؤقتاً. لتحديث بياناتك فوراً: http://{bank_slug}-update.info"),
    ("en", "Your parcel is on hold. Pay 12.50 SAR customs fee within 24h: https://sa-post-delivery.top/pay"),
    ("ar", "مبروك! ربحت 5000 ريال من {bank}. أدخل رقم بطاقتك ورمز التحقق لاستلام الجائزة: bit.ly/win-sa"),
    # TODO(Fatma): add 2 scam messages you have seen (or heard of) in Saudi Arabia.
]


def random_date(start=date(2026, 9, 1)):
    return start + timedelta(days=random.randint(0, (TODAY - start).days))


def make_transaction(salary_date=None):
    bank = random.choice(BANKS)
    if salary_date:
        d = salary_date
        lang, tpl = random.choice(SALARY_TEMPLATES)
        amount = MONTHLY_SALARY
        merchant, category, direction = "Salary", "income", "credit"
    else:
        d = random_date()
        lang, tpl = random.choice(PURCHASE_TEMPLATES)
        category = random.choices(list(SPEND), weights=[v[0] for v in SPEND.values()])[0]
        merchant = random.choice(MERCHANTS[category])
        amount = round(random.uniform(*SPEND[category][1:]), 2)
        direction = "debit"
    # banks write dates differently, so we vary the format too
    date_str = d.strftime(random.choice(["%d/%m/%Y", "%Y-%m-%d", "%d-%m-%y"]))
    text = tpl.format(bank=bank, card=random.randint(1000, 9999),
                      amount=f"{amount:,.2f}", merchant=merchant, date=date_str)
    return dict(text=text, lang=lang, bank=bank, is_scam=0, amount=amount,
                merchant=merchant, category=category, direction=direction,
                date=d.isoformat())


def make_scam():
    lang, tpl = random.choice(SCAM_TEMPLATES)
    bank = random.choice(BANKS)
    text = tpl.format(bank=bank, bank_slug="alwaha")
    return dict(text=text, lang=lang, bank=bank, is_scam=1, amount="",
                merchant="", category="", direction="", date="")


if __name__ == "__main__":
    salaries = [date(2026, m, 27) for m in (9, 10, 11)]  # Dec 27 is still in the future
    rows = ([make_transaction(d) for d in salaries] + [make_transaction() for _ in range(150)]
            + [make_scam() for _ in range(20)])
    random.shuffle(rows)
    with open("data/sms.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} messages to data/sms.csv")
