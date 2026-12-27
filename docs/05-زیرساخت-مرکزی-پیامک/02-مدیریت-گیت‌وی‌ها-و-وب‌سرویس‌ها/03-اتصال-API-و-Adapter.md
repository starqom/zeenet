# قرارداد اتصال API و Adapter
Adapter کد توسعه‌دهنده است نه اسکریپت دلخواه مدیر. هر نسخه دارای schema اطلاعات اتصال، قابلیت‌ها، محدودیت‌های مستند و مراجع قرارداد، تبدیل ورودی/خروجی، نگاشت خطا و وضعیت است. مدیر ارشد حساب را روی نسخه سازگار پیکربندی می‌کند؛ نوع REST/SOAP/SMPP فقط در صورت وجود پیاده‌سازی واقعی، نه انتخاب صوری.
## قرارداد مفهومی
| عملیات | ورودی استاندارد | خروجی استاندارد |
|---|---|---|
| validateConfig/testConnection | account, configVersion | success, error, latency |
| sendSameText | requestKey, sender, recipients, text | acceptance, references[], correlation |
| sendPersonalized | requestKey, sender, recipientTextPairs | acceptance, references[], perItemErrors |
| sendTemplate | templateRef, params, recipients | acceptance, references[] |
| queryDelivery | references or batch keys | states[], rawCode, providerTime |
| fetchInbound | cursor, page, window, limit | messages[], pagination metadata |
| getBalance | account | amount, currency/unit, observedAt |
| ingestWebhook | verified payload | normalized events |
| fetchFinancialReport | range, cursor | financial rows if supported |
هر متد قابلیت مستقل؛ نبود قابلیت با UNSUPPORTED مشخص شود نه پاسخ موفق خالی. شناسه خارجی رشته opaque و بدون تبدیل عدد اعشاری؛ اصل payload ضروری پالایش‌شده در لاگ محدود. timeout، HTTP status و business error جدا. پاسخ HTTP 200 به‌معنای موفقیت عملیات نیست.
## قرارداد ارسال
requestKey داخلی ثابت برای جلوگیری از دوباره پردازش؛ فقط اگر API پذیرش کلید idempotency را مستند کرده، آن را به پرووایدر بفرست. بدون تضمین پرووایدر، timeout بعد از ارسال داده وضعیت نامشخص است. نوع reference per-batch/per-message/hybrid و ترتیب/تعداد پاسخ، partial success، فرمت شماره، کدگذاری و محدودیت متن از تست قرارداد استخراج شود. خطاهای موقت فقط اگر عدم پذیرش قطعی است retry شوند.
## اتصال و نسخه
HTTPS، timeout اتصال/خواندن و deadline کل (پیشنهاد قابل تنظیم)، آدرس محدود به میزبان‌های تأیید شده، جلوگیری از SSRF و redirect نامطمئن، IP خروجی ثابت/allowlist در صورت نیاز. نسخه جدید config به صورت draft، تست، فعال‌سازی و audit؛ secret در vault با rotation. پیش از حذف credential قدیمی امکان استعلام شناسه‌های تاریخی تأیید شود. Sandbox در صورت وجود مستند، جدا از داده واقعی. تست سلامت بدون پیامک واقعی؛ تست ارسال جدا و هزینه زی نت. پشتیبانی webhook فقط با قرارداد امضا/احراز، کنترل replay و dedup. 

## الزام provider agnostic
پروفایل ProviderProfileVersion مستقل برای API/version/namespace (وصال REST، SOAP، 2.4.1 و دیگران)، حساب و override مجاز خط. پارامترهای cap هر عملیات، RPS/concurrency، encoding/segment، level recipient/part/batch/aggregate، callback/poll، mapping/financial evidence، inbound cursor/destructive، blacklist/free query مستقل و نسخه‌دار. سقف رسمی override نشود. توسعه‌دهنده Adapter schema/protocol، ارشد تنظیم قابلیت پشتیبانی‌شده. snapshot ارسال و mapping version رویداد حفظ؛ نه تغییر تعرفه تخت. [دلیوری](../06-موتور-مرکزی-دریافت-دلیوری/README.md).
