"""A HARD test set: messages written by hand in formats the parser never saw.

Why: data/sms.csv comes from the same templates the parser was built for, so it
scores ~100%. That number proves nothing. This set checks how Mizan does on
messy, unseen messages (new banks, Hindi digits, typos, transfers, refunds,
real bank OTPs that look scary but are safe). All messages are FAKE.
"""
import csv

# text, is_scam, amount, merchant, category, direction, date
ROWS = [
    # --- unseen bank + layouts ---
    ("بنك السحاب: شراء بطاقة مدى *2231 بقيمة 87.25 ريال لدى: مطعم البيك السريع بتاريخ 2026-11-14", 0, 87.25, "مطعم البيك السريع", "restaurants", "debit", "2026-11-14"),
    ("SAHAB BANK\nPurchase SAR 1,240.00\nAt: TechZone Riyadh\n14/11/2026 21:40", 0, 1240.00, "TechZone Riyadh", "shopping", "debit", "2026-11-14"),
    ("شراء\nمبلغ: ٣٥٫٥٠ ريال\nلدى: كافيه سحاب\nفي: ٠٢/١٢/٢٠٢٦", 0, 35.50, "كافيه سحاب", "restaurants", "debit", "2026-12-02"),
    ("مبلغ:١٬٢٠٠ ريال\nلدى: أسواق النخبة\nفي: 05/12/2026", 0, 1200.00, "أسواق النخبة", "groceries", "debit", "2026-12-05"),
    ("Najm Bank: You spent SAR 64.90 at Fresh Mart on 2026-10-03", 0, 64.90, "Fresh Mart", "groceries", "debit", "2026-10-03"),
    ("Najm Bank: Card *8811 used for 19.00 SAR at Shawarma House 03-10-26", 0, 19.00, "Shawarma House", "restaurants", "debit", "2026-10-03"),
    ("شراء أونلاين ب 299 ريال من متجر الأناقة 11/11/2026 بطاقة *4410", 0, 299.00, "متجر الأناقة", "shopping", "debit", "2026-11-11"),
    ("سداد فاتورة\nمبلغ: 230.00 ريال\nلدى: فاتورة الكهرباء\nفي: 20/10/2026", 0, 230.00, "فاتورة الكهرباء", "bills", "debit", "2026-10-20"),
    ("POS Purchase\nAmount: SAR 150\nAt: Petro Station\nOn: 2026-09-21", 0, 150.00, "Petro Station", "transport", "debit", "2026-09-21"),
    ("مصرف الرمال\nشراء\nمبلغ 42.00 ريال\nلدى: RideNow\nفي: 09/09/2026", 0, 42.00, "RideNow", "transport", "debit", "2026-09-09"),
    # --- money in ---
    ("بنك السحاب: إيداع راتب شهر نوفمبر بمبلغ 11,300.00 ريال في حسابك *903 بتاريخ 27/11/2026", 0, 11300.00, "Salary", "income", "credit", "2026-11-27"),
    ("Najm Bank: Salary credited SAR 9,800.00 to a/c *22 on 2026-10-27", 0, 9800.00, "Salary", "income", "credit", "2026-10-27"),
    # --- typos / extra words ---
    ("بنك الواحه\nشراء عبر نقاط البيع\nمبلغ: 77.00ريال\nلدى: مطعم الريف\nفي: 30/11/2026", 0, 77.00, "مطعم الريف", "restaurants", "debit", "2026-11-30"),
    ("Amount: SAR  12.5\nAt: Burger Spot\nOn: 01/12/2026\nThank you for banking with us", 0, 12.50, "Burger Spot", "restaurants", "debit", "2026-12-01"),
    ("مبلغ: 860.40 ريال لدى: Style Mall في: 2026-11-28 (رصيدك المتاح 3,210.55 ريال)", 0, 860.40, "Style Mall", "shopping", "debit", "2026-11-28"),
    ("Internet Plus bill paid. Amount SAR 199.00 on 15/10/2026", 0, 199.00, "Internet Plus", "bills", "debit", "2026-10-15"),
    # --- real bank messages that LOOK scary but are safe ---
    ("رمز التحقق لعملية الشراء هو 482913. لا تشارك الرمز مع أي شخص. بنك الواحة", 0, "", "", "", "", ""),
    ("Your OTP is 551208. Never share it with anyone, even bank staff. - Najm Bank", 0, "", "", "", "", ""),
    ("تم تحديث بياناتك بنجاح عبر تطبيق بنك السحاب. إذا لم تقم بذلك اتصل بنا على 8001234567", 0, "", "", "", "", ""),
    # --- scams, including tricky ones ---
    ("عميلنا العزيز تم تعليق حسابك، يرجى التحقق خلال 24 ساعة عبر الرابط: https://alwaha-verify.online", 1, "", "", "", "", ""),
    ("أبشر: لديك مخالفة مرورية غير مسددة، سدد الآن لتجنب الغرامة: http://absher-pay.click/sa", 1, "", "", "", "", ""),
    ("SPL: شحنتك متوقفة بسبب عنوان غير مكتمل، حدّث العنوان وادفع 9 ريال: spl-track.xyz", 1, "", "", "", "", ""),
    ("Congratulations! You are selected for a 3000 SAR Ramadan gift card. Claim: tinyurl.com/gift-sa", 1, "", "", "", "", ""),
    ("موظف البنك: نحتاج رمز التحقق اللي وصلك لإلغاء عملية مشبوهة على بطاقتك، أرسله الآن", 1, "", "", "", "", ""),
    ("Your mada card is blocked. Call +966500000000 now and share the code you receive to unblock it", 1, "", "", "", "", ""),
    ("لديك استرداد ضريبي 450 ريال، أدخل بيانات بطاقتك لاستلامه: www.zatca-refund.info", 1, "", "", "", "", ""),
    ("استثمر 1000 ريال واربح 10000 خلال أسبوع مضمون 100% تواصل واتساب", 1, "", "", "", "", ""),
    ("Dear customer, your account will be suspended. Update your info: bit.ly/najm-upd", 1, "", "", "", "", ""),
    # Added 2026-12-14: real bank OTPs that an earlier rule wrongly flagged as scams
    ("Your Najm Bank verification code is 448812.", 0, "", "", "", "", ""),
    ("رمز التحقق الخاص بك هو 5521 لعملية دخول تطبيق بنك الواحة", 0, "", "", "", "", ""),
    ("أرسلنا لك رمز تحقق لتأكيد العملية، صالح لمدة 3 دقائق. بنك الواحة", 0, "", "", "", "", ""),
    ("Najm Bank: use code 7712 to confirm your transfer. Do not disclose it.", 0, "", "", "", "", ""),
    ("تم تحديث بياناتك بنجاح في تطبيق بنك الواحة. إذا لم تقم بذلك اتصل على 8001240000", 0, "", "", "", "", ""),
    ("We will send your new card within 5 days. Najm Bank team", 0, "", "", "", "", ""),
    ("رمز الدخول 9031. لا تعطيه لأي أحد حتى موظفي البنك.", 0, "", "", "", "", ""),
]

if __name__ == "__main__":
    cols = ["text", "is_scam", "amount", "merchant", "category", "direction", "date"]
    with open("data/sms_hard.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(ROWS)
    print(f"Wrote {len(ROWS)} hard messages to data/sms_hard.csv")
