# ADR-0001 — پشته و معماری مونولیت ماژولار

- وضعیت: تأیید مالک برای معماری پایه در 2026-12-29؛ جزئیات اجرایی S00/S01 تابع تست و بازبینی است.
- دامنه: S00 و S01؛ جایگزین مستندات دامنه V1 نیست.

## تصمیم
- بک‌اند Laravel REST API به‌شکل مونولیت ماژولار؛ هر ماژول مالک منطق و نوشتن داده خود است. ارتباط بین‌ماژولی از قراردادهای داخلی و رویدادهای پایدار انجام می‌شود.
- فرانت React، TypeScript، Vite و TanStack Router بر پایه سورس اصلی satnaing/shadcn-admin، نسخه مشاهده‌شده 2.2.1 و commit 6cef976363b88a997c375f40c2a029d8a8006bba؛ MIT حفظ می‌شود. نصب و build باید در S00 اثبات شود.
- TanStack Query/Table، React Hook Form و Zod؛ Laravel Sanctum؛ PostgreSQL؛ Redis و Horizon؛ Outbox؛ workerهای process/container مستقل.
- Nginx، Linux و Docker Compose؛ فایل خصوصی با interface سازگار S3؛ Pest، Vitest، Playwright؛ GitHub Actions؛ Sentry خودمیزبان، Prometheus و Grafana.
- میزبانی ایران ترجیح دارد؛ region/IP فقط پس از تأیید کتبی provider، Shahkar و درگاه.

## گزینه‌های ردشده یا تعویقی
- Microservices: رد برای V1؛ جداسازی سرویس فقط با شواهد بار و ADR جدید.
- Kubernetes، Kafka و Elasticsearch: خارج دامنه فعلی؛ فقط با شواهد و تأیید مالک بازنگری.
- MinIO انتخاب نمی‌شود. SeaweedFS یا Garage فقط اگر storage مستقل بعداً لازم شد بررسی می‌شوند؛ فعلاً انتخاب نشده‌اند.

## پیامدها
- یک سامانه اصلی با processهای جدا برای API، dispatcher/scheduler و worker poolها؛ مرز داده و قراردادها اجباری است.
- تست هم‌زمانی روی PostgreSQL واقعی؛ نسخه‌ها، lockfile و Docker Compose تکرارپذیر باشند.
- قالب pin می‌شود؛ به‌روزرسانی upstream فقط با diff و حفظ RTL مجاز است.