# زی‌نت (ZeeNet)

مخزن رسمی ZeeNet. مرجع رسمی وضعیت، دامنه مجاز و پذیرش فقط [PROJECT_STATE.json](PROJECT_STATE.json) و [چک‌لیست S00](docs/slices/S00-Checklist.md) است؛ این README جایگزین آن‌ها نیست و هیچ پذیرش یا مجوز تازه‌ای ایجاد نمی‌کند.

## محیط توسعه محلی (S00-T04)

این بخش فقط پایه یک محیط توسعه محلی و تکرارپذیر با Linux، Docker Compose و Nginx را تعریف می‌کند. در این مرحله هیچ کد محصول Laravel یا UI، Sanctum، Horizon/worker/Outbox، سرویس واقعی ارائه‌دهنده یا استقرار Production وجود ندارد و هیچ‌کدام مجاز نیستند.

- سرویس‌های [compose.yaml](compose.yaml): دقیقاً `php`، `nginx`، `postgres`، `redis` و `node` (سرویس `node` روی profile ابزار `tools`).
- نسخه‌ها، digestهای رسمی، پلتفرم مشاهده‌شده و منشأ آن‌ها: [infra/dev/versions.lock.json](infra/dev/versions.lock.json).
- Dockerfile پی‌اچ‌پی با مرحله Composer و افزونه `pdo_pgsql`: [infra/dev/php/Dockerfile](infra/dev/php/Dockerfile).
- پیکربندی فقط‌سلامت Nginx: [infra/dev/nginx/default.conf](infra/dev/nginx/default.conf).
- متغیرهای نمونه محلی (فقط مقدارهای جایگزین): [.env.example](.env.example). فایل `.env` نباید در Git ثبت شود.
- راهنمای گام‌به‌گام اجرا، بررسی سلامت، توقف، بازگشت و محدودیت‌های بازتولیدپذیری: [docs/development/local-environment.md](docs/development/local-environment.md).
- قرارداد معماری مرجع: [docs/architecture/S00-S01-Architecture-Contract.md](docs/architecture/S00-S01-Architecture-Contract.md).

### نمای سریع

```bash
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose port nginx 80
docker compose down
```

نتیجه واقعی آزمون‌های Docker تنها توسط کنترلر در پروژه‌های موقت و جداگانه ثبت می‌شود؛ سازنده این محیط را اجرا نکرده و ادعای موفقیت آزمون دود یا آمادگی Production ندارد.

## قواعد و گزارش وضعیت (S00-T05)

این بخش فقط به مستندات T05 اشاره می‌کند و ادعای UI محصول، استقرار Production یا
تولید صفحه ندارد. T05 در تاریخ ۲۰۲۷-۰۱-۰۱ با PASS مستقل و CI موفق پذیرفته شد
(`Accepted`)؛ T06 فقط پس از CI، بازبینی مستقل و ادغام PR مجوز مرحله‌ای (DEC-074)
فعال می‌شود و اکنون `Todo` است. T07 و وظایف بعدی مجوز ندارند.

- قواعد دائمی و مرجع نقش‌ها: [AGENTS.md](AGENTS.md) و [CLAUDE.md](CLAUDE.md).
- قواعد Stitch Skills نسخه‌ثابت و مهارت‌های نصب‌شده:
  [docs/development/stitch-skills.md](docs/development/stitch-skills.md).
- مستندات گزارش وضعیت، فرمان‌های بازتولید/بررسی و محدودیت‌ها:
  [docs/development/project-report.md](docs/development/project-report.md).
- خروجی چاپ‌پذیر راست‌چین تولیدشده از فایل وضعیت:
  [docs/status-report.html](docs/status-report.html).

بازتولید و بررسی تازگی گزارش از ریشهٔ مخزن:

```bash
python scripts/reports/generate_project_report.py
python scripts/reports/generate_project_report.py --check
```
