# قرارداد معماری اجرایی — محدوده S00 و S01

وضعیت: قرارداد بر پایه فناوری مصوب مالک، تأیید مشروط به بازبینی مستقل (DEC-069). کد محصول شروع نشده است. این سند فقط S00/S01 را پوشش می‌دهد و جایگزین مستندات قابلیت‌های V1 نیست.

## ۱. مرز ماژول‌ها
- Identity & Access: حساب، ورود، OTP، نشست، MFA مدیر، نقش و مجوز.
- Finance: Wallet، ledger، reservation، payment و refund؛ مالک یگانه داده مالی.
- Messaging/Integrations: Gateway، provider adapter، attempt و نتیجه پذیرش/دلیوری.
- Platform: Outbox، dispatcher، worker orchestration، audit و file storage.
- Admin UI و Customer UI: دو فضای مسیر و مجوز مستقل روی سورس واحد قالب؛ API سمت سرور مرجع دسترسی است.
- گزارش فقط projection/خواندن مجاز دارد و ledger یا balance مستقل نمی‌سازد (DEC-041). موجودیت‌ها مفهومی‌اند و الزاماً جدول جدا ندارند (DEC-042).

## ۲. مدل داده مفهومی S00/S01
| مفهوم | داده/قید اصلی | مالک |
|---|---|---|
| Account | شناسه، نوع حساب، موبایل canonical، وضعیت | Identity |
| AuthSession | account/admin، شناسه نشست، device metadata حداقلی، created/last_seen/expires/revoked | Identity |
| OtpChallenge | موبایل، purpose، code hash، expires_at، attempts، locked_until، consumed_at، provider status | Identity |
| Wallet | customer_id یکتا، balance_rial BIGINT، reserved_rial BIGINT، debt_limit_rial BIGINT، version | Finance |
| WalletLedgerEntry | wallet، signed delta_rial BIGINT، balance_after، type/reference، idempotency_key در محدوده هویت عملیات، محتوای نرمال‌شده و نتیجه، actor/reason، posted_at | Finance |
| WalletReservation | مرجع عملیات، مبلغ ریالی، status، created/consumed/released timestamps | Finance |
| PaymentOrder/Attempt | مبلغ BIGINT ریال، مرجع داخلی، وضعیت، attempt و provider reference؛ callback تا verify معتبر نیست | Finance |
| OutboxEvent | event_id، aggregate، type، payload حداقلی، idempotency_key یکتا، priority، status، available_at، lease، attempts | Platform |
| WorkerAttempt | event_id، شماره تلاش، زمان شروع/پایان، نتیجه، کد خطا و provider reference پالایش‌شده | Platform/Integration |
| AuditEvent | event_id، زمان UTC، actor، tenant، action، resource، outcome، correlation id و metadata پالایش‌شده | Audit DB مستقل |
| PrivateFile | owner/tenant، storage key، MIME، bytes، checksum، scan status؛ بدون URL عمومی دائمی | Files |
نام جدول‌ها و جزئیات فیزیکی در migration تعیین می‌شوند؛ این جدول مجوز ساخت جدول زائد نیست. مبالغ ریالی فقط BIGINT و overflow-safe.

## ۳. ماشین حالت‌ها
### OTP
MOBILE_ENTRY → OTP_SENDING → OTP_ACTIVE → AUTHENTICATED. خطاها: OTP_WRONG؛ پس از سه تلاش OTP_LOCKED به مدت ۳۰ دقیقه؛ OTP_EXPIRED پس از ۱۲۰ ثانیه؛ OTP_SEND_FAILED برای خطای ارسال قطعی؛ UNKNOWN_ACCEPTANCE برای نتیجه مبهم. resend طبق محدودیت مستند و بدون دور زدن lock.

### نشست
CREATED → ACTIVE → REVOKED | EXPIRED. مشتری حداکثر دو نشست؛ مدیر حداکثر یک نشست و TOTP. طبق CR-014، ورود موفق دوم مدیر پس از تکمیل احراز، نشست قبلی را باطل می‌کند.
- پس از موفقیت همه عوامل لازم، ثبت و ابطال نشست‌ها در یک تراکنش با سری‌سازی به ازای حساب انجام شود. ورود ناموفق یا TOTP ناموفق هیچ نشست معتبر قبلی را باطل نمی‌کند. رفتار نشست سوم مشتری تابع سیاست مصوب موجود است. سرور در هر درخواست احرازشده اعتبار، مالکیت، انقضا و ابطال نشست را بررسی و نشست نامعتبر را رد می‌کند.
- معیار پذیرش S01: ورودهای موازی روی یک حساب مدیر و مشتری هرگز سقف یک و دو نشست معتبر را نقض نکنند. ورود ناموفق و TOTP ناموفق نشست قبلی را حفظ کنند؛ پس از ورود موفق دوم مدیر، درخواست با نشست قبلی رد شود. رفتار مصوب نشست سوم مشتری نیز آزمون شود.

### Outbox/Job
READY → LEASED → PROCESSING → SUCCEEDED. خطای موقت با عدم پذیرش قطعی: RETRY_WAIT → READY؛ پذیرش مبهم: UNKNOWN_ACCEPTANCE؛ خطای دائمی: DEAD_LETTER. از دست رفتن Redis با بازپخش فقط کارهای مجاز به اجرای مجدد از PostgreSQL جبران می‌شود؛ UNKNOWN_ACCEPTANCE و وضعیت‌های قطعی مجدداً برای ارسال enqueue نشوند.
ثبت و commit پایدار آغاز تلاش پیش از تماس خارجی، کنترل مالک و نسل و اعتبار lease در آغاز و ثبت نتیجه الزامی است. پس از این مرز، فقدان پاسخ قطعی در قطع ارتباط، توقف یا انقضا فقط به استعلام و سپس بررسی دستی طبق CR-011 منجر شود. ارسال و عودت خودکار در ابهام ممنوع است. [قیود و آزمون‌های الزامی ADR-0002](../adr/ADR-0002-outbox-workers.md) شامل توقف دو سوی مرز، رقابت، قطع ارتباط، حذف Redis و lease منقضی است؛ OPEN-001 باز است.

### Wallet و کمپین
Ledger قطعی append-only است؛ reservation از debit قطعی جداست. state machine کمپین از مستندات رسمی 05/04/14 استفاده کند؛ approval، SLA، execution، acceptance، delivery و finance محورهای مستقل‌اند.

## ۴. تراکنش مالی و Outbox
در تراکنش PostgreSQL پس از احراز مجوز، یکتایی کلید در محدوده tenant، آغازگر مجاز و نوع عملیات کنترل شود. محتوای نرمال‌شده یکسان نتیجه قبلی را می‌گیرد؛ اختلاف محتوا رد شود. برای عملیات تازه: قفل ردیف کیف پول → اعتبارسنجی → درج ledger → تغییر projection/reservation → درج OutboxEvent و ذخیره نتیجه کلید → commit. هر شکست کل تراکنش را rollback می‌کند. پرداخت تأییدشده حتی با چند کلید حداکثر یک اثر قطعی دارد. [قرارداد و آزمون‌های رقابت ADR-0003](../adr/ADR-0003-finance-audit-storage.md) الزامی است؛ OPEN-012 باز است.
ارسال بیرونی پس از commit و توسط worker است. timeout مبهم به معنی عدم پذیرش نیست و نباید retry کور ایجاد کند. تست رقابت با PostgreSQL واقعی و چند connection الزامی است.

## ۵. امنیت S01
- Sanctum به‌صورت stateful SPA session؛ Cookie امن، HttpOnly و Secure در HTTPS، CSRF برای درخواست‌های تغییردهنده، SameSite متناسب با topology نهایی.
- هیچ access token/session id در URL یا localStorage نیست. URL filterها فقط داده غیرحساس را حمل می‌کنند.
- مسیر Admin و Customer جدا؛ مجوز و tenant scope در Laravel Policy/Middleware و query scope enforce شود، نه فقط UI.
- مدیر password + TOTP و حداکثر یک نشست؛ ورود موفق جدید، نشست قبلی را ابطال می‌کند (CR-014). مشتری حداکثر دو نشست؛ revoke سمت سرور اعمال شود.
- Rate limit ورود/OTP، پیام خطای غیرنشت‌دهنده، جلوگیری enumeration، ممیزی تغییرات حساس؛ OTP/password/API key/کد ملی/تصویر مدرک در log ثبت نشود.
- فایل خصوصی، authorization در هر دانلود؛ هیچ bucket/public disk.
- allowlist IP مدیریت طبق CR-014 و BASE-008: فعال‌سازی پس از تأیید IP/CIDR شرکت و VPN؛ هیچ مدیر مستثنا نیست. مقادیر واقعی OPEN-014 باز است.

## ۶. زیرساخت و تست
Docker Compose روی Linux، Nginx، Laravel API، PostgreSQL، Redis، Horizon، dispatcher، OTP worker و general worker به‌صورت process/service جدا؛ topology در build S00 اثبات شود. Audit PostgreSQL روی سرور جدا و runtime فقط INSERT؛ قطعی audit در OPEN-018 و بازیابی در OPEN-019 باز است.
Private disk با S3-compatible interface؛ MinIO کنار گذاشته شده؛ SeaweedFS/Garage فقط بررسی آتی. Pest/Vitest/Playwright؛ تست تکرار، هم‌زمانی، timeout و Redis loss. Self-hosted Sentry، Prometheus و Grafana؛ لاگ/metric بدون PII/OTP.
میزبانی ایران ترجیحی است؛ IP و دسترسی قم SMS، Shahkar و درگاه باید از سرویس‌دهنده تأیید شود.

## ۷. موارد باز
OPEN-012 تخصیص گردکردن؛ OPEN-018 semantics و fail behavior audit DB؛ OPEN-019 RPO/RTO و restore؛ key management و نگهداری امن OTP؛ OPEN-014 قرارداد IP و محدودیت سرویس‌دهنده‌ها. سیاست ورود دوم مدیر در CR-014 تصویب شده است. این سند موارد باز را خودسرانه نمی‌بندد.
