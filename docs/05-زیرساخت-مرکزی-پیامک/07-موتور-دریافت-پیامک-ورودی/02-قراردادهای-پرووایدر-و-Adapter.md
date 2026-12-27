# قراردادهای مستقل دریافت
بر مبنای تحلیل ثبت‌شده [ارمغان](../02-مدیریت-گیت‌وی‌ها-و-وب‌سرویس‌ها/04-تحلیل-وب‌سرویس-ارمغان.md)، نه آزمون واقعی.
| قرارداد | قابلیت و محدودیت | رفتار |
|---|---|---|
| REST 2.4.1 getReceivedMessages | page صفرمبنا، size پیش‌فرض100 نه سقف، afterId، from/to، فیلتر خط/فرستنده/متن/serviceTag، id/insertDate | cursor یا pagination طبق تست؛ V2 شناسه رشته |
| SOAP وصال | حداکثر1000 ورودی در pull؛ پیام در فراخوانی متوالی یک بار | destructive pull و durable ingress، خطر شکاف |
| REST وصال pullReceivedMessages | نمونه originator,destination,content فاقد id/time | هویت و زمان نامطمئن؛ قبل فعال‌سازی مشتری قرارداد تایید |
| Callback SOAP وصال | گزارش مستقیم ورودی؛ در خطای HTTP200 طبق تحلیل قبلی ارسال مجدد تضمین نشده و بازیابی از سرویس | persist پیش ACK، fallback و gap review |
API/version و نوع عملیات مستقل؛ حد SOAP به REST یا سایر پرووایدرها منتقل نشود. قابلیت‌های پروفایل: read mode CURSOR/PAGE/TIME_WINDOW/DESTRUCTIVE/CALLBACK و ترکیبی، cap، sorting، cursor semantics، replay/ack، id scope، timestamp semantics/timezone، filters، received count، retention، callback auth، RPS/concurrency، timeout. مقدار نامعلوم experimental و تایید عملیاتی پیش تولید. developer Adapter schema/protocol، ارشد تنظیم مجاز و نسخه‌دار؛ سقف مستند قابل نقض نیست. 
شماره فرستنده ورودی لزوماً موبایل ایرانی نیست؛ raw string و normalized در صورت امکان، short code/الفبایی/بین‌المللی حفظ، برای پاسخ جداگانه validate. شماره مقصد خط کامل و binding واقعی. شناسه خارجی opaque string و parser lossless. زمان provider، زمان ingress و زمان persist جدا؛ بدون زمان واقعی، fetched_at به عنوان provider_received_at جعل نشود.
