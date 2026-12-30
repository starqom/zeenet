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
