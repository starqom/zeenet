# چک‌لیست S00 — آماده‌سازی معماری مصوب

مرجع: نقشه ۲۱ برش و DEC-043 تا DEC-067 به‌همراه اسناد رسمی ورود، صف ارسال، دفترکل مالی و امنیت مدیریت. فناوری پایه در 2026-12-29 توسط مالک تأیید شده است؛ این فایل برنامه است، نه مدرک اجرای تست یا پذیرش. کد محصول هنوز ساخته نشده است. مخرج پیشرفت فقط ۱۸ وظیفه S00 است.

| شناسه | وظیفه | وابستگی | معیار پذیرش و شواهد | وضعیت |
|---|---|---|---|---|
| S00-T01 | ثبت مصوبات | T03 برای پذیرش | DEC-043..069 و شناسه یکتا؛ PR، CI، بازبینی مستقل، تأیید مالک و merge | Review — PR #1 |
| S00-T02 | قرارداد معماری و ADRهای S00/S01 | — | مرز ماژول، مدل داده مفهومی، state machineهای OTP/Job/Session، تراکنش مالی، Outbox، امنیت S01 و گزینه‌های ردشده؛ بازبینی مستقل و تأیید مالک | Review — تأیید مشروط مالک؛ بازبینی مستقل باقی است |
| S00-T03 | حفاظت main و CI اولیه مستندات | T02 | حساب Free و مخزن Public طبق DEC-068؛ تنظیم حفاظت main، الزام PR و بازبینی مستقل، منع force/direct push و bypass؛ CI اولیه اجرا و سپس check واقعی الزامی شود | Review — CI قرمز و سبز و check اجباری تأیید؛ بازبینی مستقل باقی است |
| S00-T04 | محیط تکرارپذیر | T01,T02 | Linux + Docker Compose، Nginx، نسخه‌های دقیق، lockfile، README/.env.example؛ محل ایران فقط پس از تأیید کتبی provider | Todo |
| S00-T05 | AGENTS، CLAUDE، state و گزارش HTML | T01,T02 | AGENTS کوتاه، CLAUDE فقط ارجاع، PROJECT_STATE معتبر، محاسبه Accepted/total و گزارش HTML چاپ‌پذیر؛ state بدون داده محرمانه | Review — سه پیش‌نویس در PR؛ generator باقی است |
| S00-T06 | Graphify، unslop و enforcer | T02,T04 | نسخه/منبع/مجوز، گراف اولیه و به‌روزرسانی، exclude اسرار، بررسی روابط در کد، اسکیل اختصاصی در صورت نبود | Todo |
| S00-T07 | ورود سورس ثابت shadcn-admin | T02,T04 | commit 6cef976363b88a997c375f40c2a029d8a8006bba، حفظ MIT و upstream metadata؛ build/lint/test واقعی | Todo |
| S00-T08 | فارسی‌سازی و تفکیک پنل‌ها | T07 | RTL، وزیرمتن داخلی، روشن/تیره، موبایل، دسترس‌پذیری، حذف صفحات نمونه جایگزین‌شده، مجوز سروری؛ تصویر واقعی | Todo |
| S00-T09 | MoneyInput مشترک | T07,T08 | ارقام فارسی/عربی/انگلیسی، جداکننده و cursor، رد اعشار، BIGINT ریال و overflow؛ تست UI/API | Todo |
| S00-T10 | JalaliDatePicker مشترک | T07,T08 | @daypicker/persian سازگار با DayPicker 10؛ build، نوروز/کبیسه، DATE مدنی، UTC/ایران، RTL و تست | Todo |
| S00-T11 | ServerDataTable مشترک | T07,T08 | سروری، debounce ۳۰۰ms، AbortController، پاسخ خارج ترتیب، URL بدون داده حساس، pagination، empty/error/loading و تست | Todo |
| S00-T12 | اسکلت Laravel API و مرز ماژول‌ها | T02,T04 | Laravel REST + Sanctum، PostgreSQL، health/خطای استاندارد، مالکیت داده، Docker Compose؛ بدون مسیر نمایشی Production | Todo |
| S00-T13 | Outbox، Workerها و Adapter آزمایشی | T12 | Outbox هم‌تراکنش PostgreSQL، Redis/Horizon transport، dispatcher قابل replay، workerهای جدا، OTP queue/worker با اولویت بالاتر، dedupe و UNKNOWN؛ test adapter در Production fail-closed | Todo |
| S00-T14 | دفترکل مالی BIGINT | T12 | BIGINT ریال، ledger append-only، قفل ردیف، idempotency، projection اتمیک و rollback؛ تست همزمانی واقعی PostgreSQL؛ OPEN-012 حل نشود | Todo |
| S00-T15 | PostgreSQL مستقل ممیزی | T12,T14 | سرور جدا، runtime فقط INSERT، شواهد عدم UPDATE/DELETE، correlation و redaction؛ OPEN-018/019 باز | Todo |
| S00-T16 | CI، امنیت و پایش | T03,T04,T07,T12 | GitHub Actions lint/type/test/build/secret/dependency scan؛ Pest/Vitest/Playwright؛ Sentry، Prometheus/Grafana؛ gate واقعی | Todo |
| S00-T17 | Preview و بازبینی مستقل | T06,T08,T09,T10,T11,T13,T14,T15,T16 | داده مصنوعی، تصاویر desktop/mobile روشن/تیره، بازبینی کد/ظاهر مستقل، unslop در صورت نصب، گزارش ناظر و هزینه/توکن واقعی | Blocked — بازبین مستقل مشخص نیست |
| S00-T18 | پذیرش S00 و تداوم کار | T17 | CI موفق، بازبینی مستقل، تأیید مالک، merge از PR، state و گراف به‌روز، راه‌اندازی README؛ سپس S01 | Todo |

## موانع و قیود فعلی
- مخزن starqom/zeenet عمومی است؛ در ۲۹ دسامبر ۲۰۲۶ API شاخه main مقدار protected=true را تأیید کرد. خواندن جزئیات rule با 403 رد شد؛ تک‌تک گزینه‌ها مستقلاً تأیید نشده‌اند. در ۲۹ دسامبر ۲۰۲۶ API شاخه اجباری بودن docs-ci برای everyone را نیز تأیید کرد؛ تصاویر مالک تنظیمات الزام PR، یک تأیید، منع force push و عدم bypass را نشان می‌دهند.
- مالک در ۲۹ دسامبر ۲۰۲۶ پلن Free و مخزن عمومی را اعلام کرد (DEC-068). حفاظت شاخه در Public/Free پشتیبانی می‌شود. در وضعیت فعلی مخزن عمومی می‌ماند؛ خصوصی‌سازی بدون پلن مناسب و تصمیم مالک ممنوع. مالک حفاظت شاخه را فعال کرد و وضعیت کلی آن تأیید شد. اتصال GitHub امکان اعمال تنظیمات مدیریتی ندارد؛ مالک پس از اجرای واقعی CI، docs-ci را اجباری کرد و API آن را تأیید کرد.
- ابزار اجرای ایجنت مستقل/بازبین دیگر در نشست فعلی موجود نیست؛ خودسنجی را بازبینی مستقل ثبت نکن. بازبین واقعی/username مجاز لازم است.
- PR #1 هنوز merge نشده؛ [اجرای قرمز CI](https://github.com/starqom/zeenet/actions/runs/52530214217) دقیقاً یک خطای JSON عمدی داشت. فایل آزمایشی حذف و [اجرای سبز CI](https://github.com/starqom/zeenet/actions/runs/52530720705) با ۱۳ تست موفق، ۳۳۳ فایل بررسی‌شده، صفر خطای اعتبارسنجی و بدون یافته اسکن اسرار تأیید شد. check اجباری تأیید شد؛ بازبینی مستقل و تأیید ادغام باقی است. main هنوز commit قبلی است.
- Outbox durable بودن intent داخلی را تضمین می‌کند، نه exactly-once برای اثر خارجی. timeout مبهم = UNKNOWN_ACCEPTANCE و تطبیق؛ retry کور ممنوع.
- روش sync/async و رفتار قطعی audit DB در OPEN-018 و RPO/RTO/restore در OPEN-019 باز می‌ماند. OPEN-012 نیز حل نشده است.
- SeaweedFS/Garage انتخاب نشده‌اند؛ فقط در صورت نیاز storage مستقل بررسی شوند. MinIO انتخاب نیست.
- میزبانی ایران ترجیحی است؛ IP، Shahkar، درگاه و provider باید از خود سرویس‌دهنده تأیید شوند؛ region/IP را حدس نزن.