# ADR-0002 — Outbox پایدار و Workerهای مجزا

- وضعیت: تأیید مالک برای الگوی معماری در 2026-12-29.
- دامنه: S00؛ state machineهای کسب‌وکار در مستندات ماژول باقی می‌مانند.

## تصمیم
1. Outbox در همان تراکنش PostgreSQL با تغییر دامنه ثبت می‌شود.
2. Dispatcher فقط رکوردهای آماده یا منقضیِ مجاز به اجرای مجدد را به Redis می‌فرستد؛ Redis/Horizon transport و مدیریت صف‌اند، نه منبع حقیقت. UNKNOWN_ACCEPTANCE و وضعیت‌های قطعی از صف ارسال مجدد خارج‌اند.
3. Event تا ثبت نتیجه نهایی در PostgreSQL قابل بازیابی است؛ پس از از دست رفتن Redis، dispatcher فقط eventهای دارای اجرای مجدد مجاز را بازپخش می‌کند. نتیجه مبهم برای تطبیق حفظ می‌شود، نه ارسال دوباره.
4. هر event شناسه پایدار و idempotency key یکتا دارد؛ Worker وضعیت/lease را در PostgreSQL claim می‌کند؛ دریافت تکراری اثر داخلی دوم ندارد.
5. Workerهای OTP از عمومی جدا هستند: queue و process/container مستقل، ظرفیت رزروشده و اولویت بالاتر. concurrency عددی با تست بار تعیین می‌شود.
6. retry بیرونی فقط برای عدم پذیرش قطعی و خطای موقت طبق قرارداد provider مجاز است. timeout پس از ارسال یا crash بعد I/O = UNKNOWN_ACCEPTANCE؛ retry/refund خودکار ممنوع. پیشنهاد اجرایی برای بازبینی: مرز آغاز I/O با attempt پایدار پیش از فراخوانی ثبت شود؛ lease منقضی بعد از این مرز بدون پاسخ قطعی، فقط به تطبیق/استعلام منجر شود. آزمون crash قبل/بعد مرز و worker هم‌زمان در S00 الزامی است؛ جزئیات پیاده‌سازی هنوز تأیید مستقل نشده است.
7. attempt، correlation، lease، کد خطا و provider reference پالایش‌شده ثبت شود؛ اسرار و OTP در log/metric ممنوع.

## چرخه فنی
READY → LEASED → PROCESSING → SUCCEEDED؛ خطای موقت با عدم پذیرش قطعی: RETRY_WAIT → READY؛ نتیجه مبهم: UNKNOWN_ACCEPTANCE؛ خطای دائمی: DEAD_LETTER.
این وضعیت‌ها فنی‌اند و جایگزین state machine کمپین، OTP یا مالی نیستند. ENQUEUED به‌تنهایی تکمیل نیست.

## گزینه‌های ردشده
- Redis به‌عنوان تنها منبع صف؛ retry بی‌قید بعد timeout؛ یک worker pool مشترک OTP و بار عمومی؛ Kafka در V1.

## موارد باز
- OPEN-018: semantics انتقال رخداد به audit DB و رفتار قطعی DB دوم.
- concurrency/RPS با تست بار و قرارداد provider.
- محتوای OTP در مسیر تحویل نباید plaintext در Outbox عمومی، Redis قابل مشاهده، log یا metrics باشد؛ روش رمزنگاری/کلید پیش از ارسال واقعی با بازبینی امنیت نهایی شود.