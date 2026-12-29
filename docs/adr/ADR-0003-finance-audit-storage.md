# ADR-0003 — دفترکل ریالی، ممیزی مستقل و ذخیره‌سازی خصوصی

- وضعیت: تأیید مالک برای جهت معماری در 2026-12-29؛ تست واقعی PostgreSQL در S00 الزامی است.
- دامنه: زیرساخت مشترک S00؛ قواعد قیمت‌گذاری/تخصیص/عودت در اسناد دامنه باقی می‌مانند.

## تصمیم مالی
- همه مبالغ با ریال و BIGINT؛ بدون Float.
- دفترکل append-only و مرجع حقیقت است؛ balance/reservation قابل نمایش projection است و در همان تراکنش به‌روز می‌شود.
- عملیات مالی: DB transaction، قفل Wallet row با SELECT ... FOR UPDATE یا کنترل هم‌ارز اثبات‌شده، اعتبارسنجی، idempotency key یکتا، درج ledger و به‌روزرسانی projection؛ rollback اتمیک.
- ثبت قطعی حذف/ویرایش نمی‌شود؛ اصلاح با ثبت جبرانی مرتبط. overflow کنترل شود.
- گردکردن تعرفه/مالیات طبق IM-021 در سطح مجموع؛ OPEN-012 باز است و این ADR تخصیص گیرنده را تعیین نمی‌کند.

## ممیزی مستقل
- سابقه مستقل در PostgreSQL جدا روی سرور دیگر؛ runtime فقط INSERT/append و حق UPDATE/DELETE ندارد.
- رویداد حداقل event_id، زمان UTC، actor، tenant/scope، action، resource، outcome و correlation id دارد؛ metadata حساس پالایش شود.
- OPEN-018 برای semantics انتقال/قطعی و OPEN-019 برای RPO/RTO، backup/restore و آزمون عدم تکرار باز می‌مانند؛ sync/async یا تضمین اتمیک بین دو DB در این ADR جعل نمی‌شود.

## فایل
- فایل‌ها فعلاً private disk با interface سازگار S3؛ MinIO انتخاب نمی‌شود.
- اگر storage مستقل لازم شد SeaweedFS یا Garage بررسی می‌شوند؛ هیچ‌کدام اکنون انتخاب نشده‌اند.
- metadata شامل owner/tenant، storage key، MIME، size، checksum و scan status؛ فایل از مسیر عمومی قابل دسترسی نیست.

## گزینه‌های ردشده
- مانده قابل‌ویرایش به‌عنوان منبع حقیقت؛ Float؛ audit فقط در DB اصلی؛ MinIO؛ انتخاب فوری SeaweedFS/Garage.

## موارد باز
- OPEN-012، OPEN-018، OPEN-019.
- retention، backup immutability، سیاست fail-closed هنگام قطعی audit DB و key management پیش از Production تعیین و تست شوند.