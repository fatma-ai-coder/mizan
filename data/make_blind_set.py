"""BLIND test set: written AFTER the parser fixes and never used to tune anything.
This is the honest number to report. All messages are FAKE."""
import csv

ROWS = [
    ("مصرف المدار\nعملية شراء\nبطاقة *7781\nالمبلغ: 54.75 ريال\nلدى: مطعم الريف\nالتاريخ: 06/12/2026", 0, 54.75, "مطعم الريف", "restaurants", "debit", "2026-12-06"),
    ("Madar Bank | Debit card purchase | SAR 318.00 | At: Style Mall | 2026-12-07", 0, 318.00, "Style Mall", "shopping", "debit", "2026-12-07"),
    ("شراء بقيمة ٩٨٫٢٠ ريال لدى تموينات الحي في ٠٧/١٢/٢٠٢٦", 0, 98.20, "تموينات الحي", "groceries", "debit", "2026-12-07"),
    ("You paid SAR 25.00 at RideNow on 08/12/2026 using card *1102", 0, 25.00, "RideNow", "transport", "debit", "2026-12-08"),
    ("دفع فاتورة الاتصالات\nمبلغ: 345.00 ريال\nلدى: Saudi Telecom Bill\nفي: 2026-12-01", 0, 345.00, "Saudi Telecom Bill", "bills", "debit", "2026-12-01"),
    ("Madar Bank: Salary of SAR 10,450.00 credited to *551 on 27/12/2026", 0, 10450.00, "Salary", "income", "credit", "2026-12-27"),
    ("رمز الدخول لتطبيق مصرف المدار: 7731. لا تشارك هذا الرمز.", 0, "", "", "", "", ""),
    ("عزيزي العميل سيتم إيقاف بطاقتك اليوم، اضغط لتفعيلها: madar-card.top/activate", 1, "", "", "", "", ""),
    ("ربحت سيارة في سحب العملاء! ادفع رسوم الشحن 99 ريال: https://car-prize.info", 1, "", "", "", "", ""),
    ("Hi, this is the bank fraud team. Please reply with the 6-digit code we just sent to stop the transfer.", 1, "", "", "", "", ""),

    # ---- Added 2026-12-13: 40 more, written without looking at parser results. Do NOT tune on these. ----
    # Transactions
    ("بنك الساحل: تم خصم 42.00 ريال من بطاقة مدى *3391 لدى كودو في 09/12/2026", 0, 42.00, "كودو", "restaurants", "debit", "2026-12-09"),
    ("Sahel Bank\nPurchase SAR 1,249.00\nMerchant: Maktaba Plus\nDate: 2026-12-03", 0, 1249.00, "Maktaba Plus", "shopping", "debit", "2026-12-03"),
    ("شراء أونلاين: 89.99 SAR من Souq Online بتاريخ 05/12/2026", 0, 89.99, "Souq Online", "shopping", "debit", "2026-12-05"),
    ("مدى أبل باي\nشراء\nبمبلغ 15.00 ريال\nمن كافيه سحاب\n11/12/2026", 0, 15.00, "كافيه سحاب", "restaurants", "debit", "2026-12-11"),
    ("POS purchase of SAR 230.40 at Fresh Mart on 10/12/2026. Card *8812", 0, 230.40, "Fresh Mart", "groceries", "debit", "2026-12-10"),
    ("خصم ١٢٠٫٠٠ ريال لدى محطة وقود الطريق ١٠/١٢/٢٠٢٦", 0, 120.00, "محطة وقود الطريق", "transport", "debit", "2026-12-10"),
    ("Sahel Bank: SAR 60.00 spent at Petro Station, 2026-12-02", 0, 60.00, "Petro Station", "transport", "debit", "2026-12-02"),
    ("سداد فاتورة الكهرباء بمبلغ 410.25 ريال في 2026-12-04", 0, 410.25, "فاتورة الكهرباء", "bills", "debit", "2026-12-04"),
    ("إيداع راتب شهر ديسمبر 12,300.00 ريال في حسابكم *4410 بتاريخ 26/12/2026", 0, 12300.00, "Salary", "income", "credit", "2026-12-26"),
    ("Apple Pay purchase\nAmount: 75.50 SAR\nAt: Shawarma House\n12/12/2026", 0, 75.50, "Shawarma House", "restaurants", "debit", "2026-12-12"),
    ("عملية شراء من TechZone بمبلغ 2,899.00 ريال في 01/12/2026", 0, 2899.00, "TechZone", "shopping", "debit", "2026-12-01"),
    ("Internet Plus subscription renewed. SAR 299.00 charged to card *2231 on 2026-12-01", 0, 299.00, "Internet Plus", "bills", "debit", "2026-12-01"),
    ("شراء عبر نقاط البيع\nبطاقة ائتمانية *6620\nمبلغ: 512.80 ريال\nلدى: أسواق النخبة\nفي: 08/12/2026", 0, 512.80, "أسواق النخبة", "groceries", "debit", "2026-12-08"),
    ("Purchase: SAR 33.00 at RideNow on 07/12/2026", 0, 33.00, "RideNow", "transport", "debit", "2026-12-07"),
    ("خصم من حسابكم مبلغ 18.50 ريال لدى مطعم الريف بتاريخ 2026-12-11", 0, 18.50, "مطعم الريف", "restaurants", "debit", "2026-12-11"),
    ("SAR 145.00 POS purchase at Style Mall 09/12/2026", 0, 145.00, "Style Mall", "shopping", "debit", "2026-12-09"),
    ("دفع فاتورة جوال 230.00 ريال لدى Saudi Telecom Bill في 05/12/2026", 0, 230.00, "Saudi Telecom Bill", "bills", "debit", "2026-12-05"),
    ("Card *9921 used for SAR 64.25 at Burger Spot on 2026-12-12", 0, 64.25, "Burger Spot", "restaurants", "debit", "2026-12-12"),
    ("شراء بقيمة 47.00 ريال لدى تموينات الحي في 12/12/2026", 0, 47.00, "تموينات الحي", "groceries", "debit", "2026-12-12"),
    ("Online purchase SAR 1,050.00 at Style Mall 03/12/2026", 0, 1050.00, "Style Mall", "shopping", "debit", "2026-12-03"),
    ("بنك النخيل: شراء 9.75 ريال لدى كافيه سحاب 13/12/2026", 0, 9.75, "كافيه سحاب", "restaurants", "debit", "2026-12-13"),
    ("Salary credited SAR 9,800.00 to a/c *7710 on 25/11/2026", 0, 9800.00, "Salary", "income", "credit", "2026-11-25"),
    ("شراء ٣٥٠ ريال من متجر الأناقة ٠٢/١٢/٢٠٢٦", 0, 350.00, "متجر الأناقة", "shopping", "debit", "2026-12-02"),
    ("بطاقة *1180: شراء بمبلغ 27.00 ريال لدى Shawarma House في 2026-12-06", 0, 27.00, "Shawarma House", "restaurants", "debit", "2026-12-06"),
    # Real (legit) bank messages that are NOT transactions: must not raise an alarm
    ("رمز التحقق لعملية الشراء من Style Mall هو 4421. لا تشاركه مع أحد.", 0, "", "", "", "", ""),
    ("Sahel Bank: Your OTP is 883201. Never share it with anyone, including bank staff.", 0, "", "", "", "", ""),
    ("رصيدك المتاح في حساب *4410 هو 8,240.15 ريال", 0, "", "", "", "", ""),
    ("عرض خاص: خصم 20% على تذاكر الطيران عند الدفع ببطاقة بنك الساحل. للمزيد زوروا التطبيق.", 0, "", "", "", "", ""),
    ("تم تحديث رقم جوالك بنجاح. إذا لم تقم بذلك اتصل بنا على الرقم الموحد.", 0, "", "", "", "", ""),
    ("Your new card *5521 has been delivered. Activate it from the Sahel Bank app.", 0, "", "", "", "", ""),
    # Scams
    ("تنبيه: تم تعليق حسابك لعدم تحديث بياناتك. حدثها الآن عبر الرابط: sahel-verify.click", 1, "", "", "", "", ""),
    ("SPL: Your package could not be delivered. Update address and pay 6.80 SAR: spl-ksa.online/track", 1, "", "", "", "", ""),
    ("مرحبا، معك موظف البنك، وصلك رمز من 6 أرقام، أرسله لي عشان نوقف العملية المشبوهة", 1, "", "", "", "", ""),
    ("Gov service: your national ID expires today. Renew now to avoid a fine: gov-renew.info", 1, "", "", "", "", ""),
    ("مبروك تم اختيارك للفوز بجهاز جوال، ادفع رسوم التوصيل 15 ريال فقط: bit.ly/sa-gift", 1, "", "", "", "", ""),
    ("Your Sahel Bank account is blocked. Login immediately at www.sahel-bank-login.xyz", 1, "", "", "", "", ""),
    ("عميلنا العزيز، استرداد مبلغ 450 ريال بانتظارك، أدخل بيانات بطاقتك لاستلامه: refund-sa.top", 1, "", "", "", "", ""),
    ("استثمر 1000 ريال واربح 10,000 خلال أسبوع! تواصل واتساب: wa.me/966500000000", 1, "", "", "", "", ""),
    ("Dear customer, unusual login detected. Confirm your password here: https://tinyurl.com/sahel-secure", 1, "", "", "", "", ""),
    ("تم إيقاف خدمة مدى في بطاقتك، اتصل فوراً على 0500000000 لإعادة التفعيل", 1, "", "", "", "", ""),
]

if __name__ == "__main__":
    with open("data/sms_blind.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["text", "is_scam", "amount", "merchant", "category", "direction", "date"])
        w.writerows(ROWS)
    print(f"Wrote {len(ROWS)} blind messages")
