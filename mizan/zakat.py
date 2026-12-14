"""Step 5: estimate Zakat on cash savings. Pure math, no AI.

The rule (simplified):
- Nisab = the value of 85 grams of gold. Below it, no Zakat.
- If savings stayed above the nisab for a full Hijri year (hawl), Zakat = 2.5%.
This is an ESTIMATE, not a fatwa.
"""
NISAB_GOLD_GRAMS = 85
ZAKAT_RATE = 0.025
DEFAULT_START = 60_000.0  # demo persona: balance before the SMS period (one value for the whole app)


def estimate_savings(df, starting_balance=DEFAULT_START):
    """Money in (credit) minus money out (debit), from the parsed SMS."""
    income = df.loc[df["direction"] == "credit", "amount"].sum()
    spent = df.loc[df["direction"] == "debit", "amount"].sum()
    return round(starting_balance + income - spent, 2)


def zakat_due(savings, gold_price_per_gram, full_year_held=True):
    nisab = NISAB_GOLD_GRAMS * gold_price_per_gram
    if savings < nisab:
        return 0.0, nisab, "مدخراتك أقل من النصاب، ما عليك زكاة."
    if not full_year_held:
        return 0.0, nisab, "وصلت النصاب، لكن الزكاة تجب بعد مرور سنة هجرية كاملة (الحول)."
    due = round(savings * ZAKAT_RATE, 2)
    return due, nisab, f"زكاتك التقديرية: {due:,.2f} ريال (2.5% من {savings:,.2f})."
