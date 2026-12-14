"""BLIND test set v2. Written on 2026-12-14 BEFORE the scam-rule fixes of that day,
and never used to tune anything. (blind v1 was used for fixes, so it is no longer blind.)
All messages are FAKE. Columns: text, is_scam, amount, merchant, category, direction, date"""
import csv

ROWS = [
    # Transactions
    ("بنك الواحة: عملية شراء بمبلغ 63.00 ريال لدى كافيه المجلس بتاريخ 2026-12-09", 0, 63.00, "كافيه المجلس", "restaurants", "debit", "2026-12-09"),
    ("Najm Bank: POS SAR 412.70 at Gourmet Market 11/12/2026", 0, 412.70, "Gourmet Market", "groceries", "debit", "2026-12-11"),
    ("تم خصم 95.00 ريال من بطاقتك *2210 لدى RideNow Business في 10/12/2026", 0, 95.00, "RideNow Business", "transport", "debit", "2026-12-10"),
    ("شراء عبر أبل باي\nالمبلغ: 1,150.00 ريال\nالتاجر: TechZone\n2026-12-05", 0, 1150.00, "TechZone", "shopping", "debit", "2026-12-05"),
    ("Salary deposit SAR 18,000.00 credited to account *9921 on 27/11/2026", 0, 18000.00, "Salary", "income", "credit", "2026-11-27"),
    ("مصرف الرمال: سداد فاتورة 320.00 ريال لدى Internet Plus Business في 2026-12-01", 0, 320.00, "Internet Plus Business", "bills", "debit", "2026-12-01"),
    ("Purchase of SAR 48.50 at Burger Spot, card *4410, 12/12/2026", 0, 48.50, "Burger Spot", "restaurants", "debit", "2026-12-12"),
    ("شراء ٢١٥٫٤٠ ريال لدى أسواق النخبة ٠٨/١٢/٢٠٢٦", 0, 215.40, "أسواق النخبة", "groceries", "debit", "2026-12-08"),
    ("Najm Bank\nDebit\nSAR 2,300.00\nLuxury Mall\n04/12/2026", 0, 2300.00, "Luxury Mall", "shopping", "debit", "2026-12-04"),
    ("خصم 75.00 ريال لدى محطة وقود الطريق بتاريخ 06/12/2026", 0, 75.00, "محطة وقود الطريق", "transport", "debit", "2026-12-06"),
    ("Online purchase: SAR 129.00 at Style Mall on 2026-12-02", 0, 129.00, "Style Mall", "shopping", "debit", "2026-12-02"),
    ("بنك الواحة: إيداع راتب 18,000.00 ريال بتاريخ 27/10/2026", 0, 18000.00, "Salary", "income", "credit", "2026-10-27"),
    # Real (legit) messages that are NOT transactions: must NOT raise an alarm
    ("Najm Bank OTP: 553201 for online purchase at Style Mall. Valid for 5 minutes.", 0, "", "", "", "", ""),
    ("رمز التفعيل لتطبيق مصرف الرمال: 6612", 0, "", "", "", "", ""),
    ("بنك الواحة: كلمة المرور المؤقتة لحسابك هي Xk29، غيّرها بعد تسجيل الدخول.", 0, "", "", "", "", ""),
    ("تم إيقاف بطاقتك المنتهية *4410 بناءً على طلبك. بنك الواحة", 0, "", "", "", "", ""),
    ("Najm Bank: Your card ending 9921 was blocked after 3 wrong PIN attempts. Visit the app to unblock.", 0, "", "", "", "", ""),
    ("بنك الواحة: عرض خاص، استرداد نقدي 10% على المطاعم. التفاصيل في التطبيق.", 0, "", "", "", "", ""),
    ("Your statement for November is ready in the Najm Bank app.", 0, "", "", "", "", ""),
    ("مصرف الرمال: تم تحديث رقم جوالك. إذا لم تطلب ذلك اتصل على 920000000", 0, "", "", "", "", ""),
    ("Najm Bank: we sent a code to your phone to confirm the new device.", 0, "", "", "", "", ""),
    ("رمز التحقق: 7730. لن يطلب منك موظفو البنك هذا الرمز أبداً.", 0, "", "", "", "", ""),
    # Scams
    ("عميلنا العزيز، بطاقتك موقوفة. أرسل رمز التحقق اللي وصلك على هذا الرقم لإعادة تفعيلها.", 1, "", "", "", "", ""),
    ("Najm Bank Security: your account will be closed today. Verify here: najm-secure-login.com", 1, "", "", "", "", ""),
    ("تهانينا! حصلت على كاش باك 750 ريال، ادخل بيانات بطاقتك عبر: cashback-sa.xyz", 1, "", "", "", "", ""),
    ("SPL: we tried to deliver your parcel. Pay 7.50 SAR redelivery fee: https://spl-redeliver.top", 1, "", "", "", "", ""),
    ("معك فريق الاحتيال في البنك، فيه عملية مشبوهة على حسابك، زودنا بالرمز اللي وصلك عشان نوقفها", 1, "", "", "", "", ""),
    ("مخالفة مرورية غير مسددة بقيمة 300 ريال، سدد الآن لتجنب إيقاف الخدمات: muroor-pay.online", 1, "", "", "", "", ""),
    ("Congratulations! You were selected for a 2,000 SAR gift card. Claim now: bit.ly/sa-gift25", 1, "", "", "", "", ""),
    ("استثمر معنا في الأسهم الأمريكية وأرباح مضمونة 30% شهرياً، تواصل على الواتساب 0550000000", 1, "", "", "", "", ""),
    ("Dear customer, your mada card is suspended. Reply with your card number and CVV to reactivate.", 1, "", "", "", "", ""),
    ("تم تجميد حسابك لعدم تحديث الهوية، حدث بياناتك خلال 24 ساعة: www.alwaha-kyc.info", 1, "", "", "", "", ""),
    ("Hello, I'm from the bank. Please tell me the 4 digit code you just received so I can cancel the transfer.", 1, "", "", "", "", ""),
    ("عزيزي العميل، لديك مبلغ مسترد 1,240 ريال من الضريبة، اضغط لاستلامه: refund-tax.click", 1, "", "", "", "", ""),
]

if __name__ == "__main__":
    with open("data/sms_blind2.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["text", "is_scam", "amount", "merchant", "category", "direction", "date"])
        w.writerows(ROWS)
    print(f"Wrote {len(ROWS)} blind v2 messages")
