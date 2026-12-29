# قرارداد معماری اجرایی — محدوده S00 و S01

وضعیت: پیش‌نویس بر پایه فناوری مصوب مالک؛ کد محصول شروع نشده است. این سند فقط S00/S01 را پوشش می‌دهد و جایگزین مستندات قابلیت‌های V1 نیست.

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
| WalletLedgerEntry | wallet، signed delta_rial BIGINT، balance_after، type/reference، idempotency_key یکتا، actor/reason، posted_at | Finance |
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
CREATED → ACTIVE → REVOKED | EXPIRED. مشتری حداکثر دو نشست؛ مدیر حداکثر یک نشست و 2FA. سیاست ورود مدیر دوم (ابطال نشست قبلی یا رد نشست جدید) در سند مالک باز است و بدون رفع ابهام پیاده‌سازی نشود.

### Outbox/Job
READY → LEASED → PROCESSING → SUCCEEDED. خطای موقت با عدم پذیرش قطعی: RETRY_WAIT → READY؛ پذیرش مبهم: UNKNOWN_ACCEPTANCE؛ خطای دائمی: DEAD_LETTER. از دست رفتن Redis با بازپخش eventهای تکمیل‌نشده از PostgreSQL جبران می‌شود؛ duplicate delivery با claim/idempotency بی‌اثر است.

### Wallet و کمپین
Ledger قطعی append-only است؛ reservation از debit قطعی جداست. state machine کمپین از مستندات رسمی 05/04/14 استفاده کند؛ approval، SLA، execution، acceptance، delivery و finance محورهای مستقل‌اند.

## ۴. تراکنش مالی و Outbox
در عملیات مالی: DB transaction → lock wallet row → validate/idempotency → insert ledger → update balance projection/reservation → insert OutboxEvent در همان transaction → commit. هر شکست، کل transaction را rollback می‌کند. درخواست تکراری با همان idempotency key اثر مالی دوم ندارد.
ارسال بیرونی پس از commit و توسط worker است. timeout مبهم به معنی عدم پذیرش نیست و نباید retry کور ایجاد کند. تست رقابت با PostgreSQL واقعی و چند connection الزامی است.

## ۵. امنیت S01
- Sanctum به‌صورت stateful SPA session؛ Cookie امن، HttpOnly و Secure در HTTPS، CSRF برای درخواست‌های تغییردهنده، SameSite متناسب با topology نهایی.
- هیچ access token/session id در URL یا localStorage نیست. URL filterها فقط داده غیرحساس را حمل می‌کنند.
- مسیر Admin و Customer جدا؛ مجوز و tenant scope در Laravel Policy/Middleware و query scope enforce شود، نه فقط UI.
- مدیر password + 2FA و حداکثر یک نشست؛ مشتری حداکثر دو نشست؛ revoke سمت سرور اعمال شود.
- Rate limit ورود/OTP، پیام خطای غیرنشت‌دهنده، جلوگیری enumeration، ممیزی تغییرات حساس؛ OTP/password/API key/کد ملی/تصویر مدرک در log ثبت نشود.
- فایل خصوصی، authorization در هر دانلود؛ هیچ bucket/public disk.
- allowlist IP مدیریت مطابق سند امنیت مدیران؛ وضعیت اولیه و IPهای شرکت داده نشده و حدس زده نشود.

## ۶. زیرساخت و تست
Docker Compose روی Linux، Nginx، Laravel API، PostgreSQL، Redis، Horizon، dispatcher، OTP worker و general worker به‌صورت process/service جدا؛ topology در build S00 اثبات شود. Audit PostgreSQL روی سرور جدا و runtime فقط INSERT؛ قطعی audit در OPEN-018 و بازیابی در OPEN-019 باز است.
Private disk با S3-compatible interface؛ MinIO کنار گذاشته شده؛ SeaweedFS/Garage فقط بررسی آتی. Pest/Vitest/Playwright؛ تست تکرار، هم‌زمانی، timeout و Redis loss. Self-hosted Sentry، Prometheus و Grafana؛ لاگ/metric بدون PII/OTP.
میزبانی ایران ترجیحی است؛ IP و دسترسی قم SMS، Shahkar و درگاه باید از سرویس‌دهنده تأیید شود.

## ۷. موارد باز
OPEN-012 تخصیص گردکردن؛ OPEN-018 semantics و fail behavior audit DB؛ OPEN-019 RPO/RTO و restore؛ سیاست ورود مدیر دوم؛ key management و نگهداری امن OTP؛ قرارداد IP و محدودیت سرویس‌دهنده‌ها. این سند هیچ‌یک را خودسرانه نمی‌بندد.