# محیط توسعه محلی تکرارپذیر (S00-T04)

این سند فقط نحوه استفاده و بازتولید محیط توسعه محلی S00-T04 را توضیح می‌دهد. دامنه مجاز فقط `S00-T04` است؛ هیچ کد محصول، Sanctum، Horizon/worker/Outbox، shadcn-admin، CI تازه، Graphify/unslop یا استقرار Production در این مرحله ایجاد نمی‌شود. مرجع رسمی وضعیت و پذیرش [PROJECT_STATE.json](../../PROJECT_STATE.json) و [چک‌لیست S00](../slices/S00-Checklist.md) است.

## فایل‌های این محیط

- [compose.yaml](../../compose.yaml): دقیقاً پنج سرویس `php`، `nginx`، `postgres`، `redis` و `node`.
- [.env.example](../../.env.example): فقط مقدارهای جایگزین محلی؛ `.env` واقعی ردیابی نمی‌شود.
- [.gitignore](../../.gitignore): نادیده‌گرفتن `.env` و نگه‌داشتن `.env.example`.
- [infra/dev/versions.lock.json](../../infra/dev/versions.lock.json): قفل نسخه‌ها، digestها، پلتفرم مشاهده‌شده و منشأ.
- [infra/dev/php/Dockerfile](../../infra/dev/php/Dockerfile): ساخت PHP با مرحله منبع Composer و افزونه `pdo_pgsql`.
- [infra/dev/nginx/default.conf](../../infra/dev/nginx/default.conf): پیکربندی Nginx فقط برای `GET /healthz`؛ هیچ مسیر برنامه‌ای وجود ندارد.

## نسخه‌های قفل‌شده و منشأ

همه ارجاع‌ها از Docker Hub رسمی (`library/*`) گرفته شده‌اند و digest هر tag از پاسخ registry با هدر `Docker-Content-Digest` تأیید شده است. مشاهده متادیتا برای پلتفرم `linux/amd64` انجام شد؛ indexهای چندمعماری هر شش تصویر `linux/amd64` و `linux/arm64` را فهرست می‌کنند. جزئیات کامل در [versions.lock.json](../../infra/dev/versions.lock.json) است.

| سرویس | ارجاع قفل‌شده | نسخه مشاهده‌شده | منشأ |
|---|---|---|---|
| php | `php:8.4.29-fpm-alpine3.25@sha256:d17ceb771c11fd5d5afa8c5a520224a0dc21fa9ed86800e5d7d0b5dd53305a8f` | PHP 8.4.29، Alpine 3.25.1 | Docker Hub رسمی `library/php`؛ `PHP_VERSION` در config و `/etc/alpine-release` در لایه |
| composer | `composer:2.11.4@sha256:e9b7acaf51666397cca0df2e570b7e1bf01a3bb8154737244025b6e215baaa0e` | Composer 2.11.4 | Docker Hub رسمی `library/composer`؛ `COMPOSER_VERSION` در config و `/usr/bin/composer` در لایه |
| nginx | `nginx:1.30.9-alpine3.24@sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce` | Nginx 1.30.9 | Docker Hub رسمی `library/nginx`؛ `NGINX_VERSION` در config |
| postgres | `postgres:17.12-alpine3.25@sha256:84962f84a57fd2e6333de040999ad81cb6497e10bbf428579955fec06c5db325` | PostgreSQL 17.12 | Docker Hub رسمی `library/postgres`؛ `PG_VERSION` در config |
| redis | `redis:8.8.6-alpine3.23@sha256:4b830f6ad71812b89ad3b7763b41db50258020b466deed3be33cfd60b40a0180` | Redis 8.8.6 | Docker Hub رسمی `library/redis`؛ `REDIS_VERSION` در config |
| node | `node:26.15.1-alpine3.25@sha256:5f34ae846dc28d3666d2929d94301a3cf79ca946c36f467525ee869dfb171e33` | Node.js 26.15.1، npm 11.21.3، Alpine 3.25.1 | Docker Hub رسمی `library/node`؛ `NODE_VERSION` در config، `npm` از `package.json` لایه و `/etc/alpine-release` |

بسته‌های Alpine مورد استفاده در ساخت PHP نیز در [Dockerfile](../../infra/dev/php/Dockerfile) صریحاً قفل شده‌اند: `libpq=19.0-r1` و `libpq-dev=19.0-r1` طبق index مخزن `v3.25/main` در زمان مشاهده. تصویر PHP و Composer هر دو بر پایه Alpine 3.25.1 هستند؛ فقط فایل `/usr/bin/composer` از مرحله Composer به تصویر PHP کپی می‌شود.

### محدودیت‌های بازتولیدپذیری

- digestهای تصاویر پایه و tagها ثابت‌اند، اما مخازن بسته Alpine قابل تغییرند. نسخه‌های دقیق `libpq` و `libpq-dev` ممکن است بعداً از مخزن حذف شوند و وابستگی‌های گذرای `apk` نیز قفل جداگانه ندارند؛ بنابراین ساخت مجدد PHP در آینده می‌تواند نیازمند به‌روزرسانی آگاهانه قفل باشد.
- فرایند ساخت افزونه `pdo_pgsql` از کد همین تصویر PHP پایه استفاده می‌کند، اما خروجی بیتی ساخت (زمان‌ها، ترتیب لایه‌ها و ابزار ساخت) تضمین hermetic ندارد.
- این محیط توسعه محلی است، نه build تولیدی؛ هیچ lock مربوط به وابستگی‌های Composer/npm یا تصویر Production در این مرحله وجود ندارد و نباید ایجاد شود.
- مقدارهای `.env.example` فقط جایگزین محلی‌اند؛ هیچ secret، token یا اطلاعات واقعی ارائه‌دهنده در مخزن یا فایل نمونه نیست.
- سازنده فقط بررسی‌های ایستا انجام داده است. اجرای واقعی سرویس‌ها و آزمون دود Linux Docker توسط کنترلر در پروژه‌های موقت و جداگانه انجام می‌شود؛ این سند ادعای موفقیت آزمون اجرایی یا آمادگی Production ندارد.

## پیش‌نیازها

- Docker Desktop با Linux containers یا WSL2 و دسترسی به Docker daemon محلی Linux؛ استفاده از Docker context راه‌دور ممنوع است.
- افزونه Docker Compose سازگار با Compose v2 (برای `--wait` و `docker compose port`).
- بدون نیاز به هیچ سرویس بیرونی، ارائه‌دهنده واقعی، حساب ابری، کلید SSH یا Docker socket در کانتینرها. هیچ پورت ثابتی برای Postgres یا Redis منتشر نمی‌شود.

## راه‌اندازی محلی

در ریشه مخزن:

```bash
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
```

در PowerShell می‌توان `Copy-Item .env.example .env` را جای `cp` استفاده کرد. `.env` در `.gitignore` است و هرگز نباید commit شود. مقادیر پیش‌فرض جایگزین برای توسعه محلی کافی‌اند و نباید با اعتبارنامه واقعی جایگزین شوند.

`docker compose up` فقط چهار سرویس اصلی را اجرا می‌کند؛ `node` روی profile `tools` است و در بالا آمدن معمولی اجرا نمی‌شود. با `--wait` تا healthy شدن سرویس‌های دارای healthcheck صبر می‌شود. اگر نسخه Compose شما `--wait` ندارد، آن را حذف کنید و با `docker compose ps` وضعیت healthy را ببینید.

### پورت و سلامت Nginx

پورت میزبان به‌صورت پیش‌فرض پویا و فقط روی `127.0.0.1` است؛ یعنی در `.env.example` مقدار `ZEE_NET_HTTP_PORT` خالی است و Docker یک پورت آزاد روی loopback انتخاب می‌کند. برای پورت ثابت می‌توانید مثلاً `ZEE_NET_HTTP_PORT=8080` را در `.env` بگذارید. پورت واقعی را این‌گونه بخوانید:

```bash
PORT="$(docker compose port nginx 80 | sed 's/.*://')"
curl --fail --silent "http://127.0.0.1:${PORT}/healthz"
curl --fail --silent "http://127.0.0.1:${PORT}/healthz" | wc -c
```

در PowerShell:

```powershell
$port = (docker compose port nginx 80).Split(':')[-1]
curl.exe --fail --silent "http://127.0.0.1:$port/healthz"
```

خروجی مورد انتظار بدنه دقیقاً `zeenet-dev-ok` است: متن ساده، بدون newline انتهایی و در مجموع ۱۳ بایت (`wc -c` مقدار `13`). مسیرهای دیگر باید `404` باشند. بررسی نحو پیکربندی Nginx:

```bash
docker compose exec -T nginx nginx -t
```

خروجی مورد انتظار شامل `syntax is ok` و `test is successful` و کد خروج صفر است.

### PHP، Composer و اتصال PDO به PostgreSQL

```bash
docker compose exec -T php php -v
docker compose exec -T php composer --version
docker compose exec -T php php -r 'var_dump(extension_loaded("pdo_pgsql"));'
docker compose exec -T php php -r '$pdo = new PDO("pgsql:host=" . getenv("DB_HOST") . ";port=" . getenv("DB_PORT") . ";dbname=" . getenv("DB_DATABASE"), getenv("DB_USERNAME"), getenv("DB_PASSWORD"), [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]); echo $pdo->query("SELECT 1")->fetchColumn(), PHP_EOL;'
```

خروجی مورد انتظار:

- خط اول `php -v` شامل `PHP 8.4.29` است.
- خروجی `composer --version` شامل `Composer version 2.11.4` است.
- بررسی افزونه `bool(true)` برمی‌گرداند.
- پرس‌وجوی واقعی `SELECT 1` روی PostgreSQL مقدار `1` چاپ می‌کند. متغیرهای `DB_DATABASE`، `DB_USERNAME` و `DB_PASSWORD` از `.env`/محیط محلی و `DB_HOST=postgres` از سرویس PHP می‌آیند.

### سلامت PostgreSQL و Redis

```bash
docker compose exec -T postgres sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
docker compose exec -T redis redis-cli ping
```

خروجی مورد انتظار `pg_isready` شامل `accepting connections` و کد خروج صفر است؛ خروجی `redis-cli ping` مقدار `PONG` است. این دو سرویس healthcheck آمادگی دارند و هیچ پورتی روی میزبان منتشر نمی‌کنند. Redis فقط transport/کش محلی است و حجم داده پایدار ندارد؛ PostgreSQL از حجم نام‌دار وابسته به پروژه `postgres-data` استفاده می‌کند.

### ابزار Node و npm

سرویس `node` روی profile `tools` است و با دستورهای دقیق زیر بدون اجرای سرویس‌های وابسته قابل استفاده است:

```bash
docker compose run --rm --no-deps node node --version
docker compose run --rm --no-deps node npm --version
```

خروجی مورد انتظار `v26.15.1` و `11.21.3` است. این سرویس پورت یا volume ندارد و در `docker compose up` معمولی اجرا نمی‌شود.

## توقف، پاک‌سازی و بازگشت

توقف معمولی بدون حذف داده محلی:

```bash
docker compose down
```

حذف کامل منابع همین پروژه Compose (کانتینرها، شبکه و حجم‌های نام‌دار پروژه، از جمله `postgres-data`) برای بازگشت محلی:

```bash
docker compose down --volumes --remove-orphans
```

این دستور فقط منابع پروژه Compose جاری را حذف می‌کند و به مسیرهای بیرون از checkout، کانتینرهای پروژه‌های دیگر یا فایل‌های مخزن کاری ندارد. فایل `.env` (در صورت نیاز) دستی حذف می‌شود و ردیابی نمی‌شود. بازگشت تغییرات مخزن فقط توسط کنترلر/مالک و طبق چرخه Git انجام می‌شود؛ سازنده commit، push، merge یا حذف فایل انجام نمی‌دهد.

## کنترل‌های امنیتی این محیط

- تنها پورت منتشرشده، پورت ۸۰ کانتینر Nginx روی `127.0.0.1` است؛ پیش‌فرض پویاست و هیچ پورتی برای PostgreSQL، Redis، PHP یا Node منتشر نمی‌شود.
- هیچ کانتینر privileged، network_mode میزبان، device، افزودن capability، Docker socket، bind داده میزبان، volume/network خارجی، `env_file`، secret/config یا `extra_hosts` وجود ندارد.
- تنها bind موجود، فایل پیکربندی Nginx داخل همین checkout و به‌صورت read-only است. منبع build نیز داخل checkout است و فقط Dockerfile و فایل‌های لازم را می‌بیند.
- هیچ اعتبارنامه واقعی، token، کلید یا سرویس بیرونی مورد نیاز نیست. مقدارهای `.env.example` صرفاً جایگزین محلی‌اند.
- این محیط برای توسعه محلی است و هیچ ادعایی درباره آمادگی Production، استقرار در ایران یا تأیید ارائه‌دهندگان ندارد؛ OPENهای بیرونی باز می‌مانند.
