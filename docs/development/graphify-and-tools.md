# Graphify، unslop و enforcer — S00-T06

این سند شواهد محدود S00-T06 را ثبت می‌کند: نسخه، منبع و مجوز ابزارها؛ گراف
کد اولیه و به‌روزرسانی؛ قواعد حذف اسرار؛ بررسی روابط کد؛ و اسکیل اختصاصی برای
ابزار غایب. مرجع رسمی وضعیت و مجوز همچنان
[PROJECT_STATE.json](../../PROJECT_STATE.json) و
[چک‌لیست S00](../slices/S00-Checklist.md) است. این سند هیچ پذیرش، مجوز UI یا
شروع T07 را ایجاد نمی‌کند.

## وضعیت ابزارها

بررسی در ۱ ژانویه ۲۰۲۷ در محیط محلی کنترل‌کننده انجام شد:

- **Graphify**: بستهٔ `graphifyy` نسخهٔ `0.9.112`، فرمان `graphify 0.9.112`،
  منبع `https://github.com/Graphify-Labs/graphify`، عبارت مجوز
  `License-Expression: Apache-2.0` در METADATA و فایل‌های مجوز همراه
  `LICENSE`، `LICENSE-MIT` و `NOTICE`. نصب محلی با `uv tool` انجام شده و
  `uv tool list` نیز `graphifyy v0.9.112` را نشان می‌دهد. Graphify در T06
  واقعاً برای استخراج کد و به‌روزرسانی گراف اجرا شد.
- **unslop**: در محیط فعلی یافت نشد و در PATH یا مخزن نصب نیست. نسخه، منبع،
  مجوز و اجرای آن در دسترس نیست و هیچ اجرا یا مجوزی برای آن ادعا نمی‌شود؛
  unslop همچنان مکمل اختیاری بازبینی در آینده است.
- **zn-shadcn-admin-enforcer**: ابزار یا مهارت بیرونی در محیط موجود نبود؛
  بنابراین نسخه/منبع/مجوزی برای آن ثبت نشده و اجرای آن ادعا نمی‌شود. طبق
  DEC-055 و معیار T06، یک اسکیل اختصاصی محلی در
  [`.agents/skills/zn-shadcn-admin-enforcer/SKILL.md`](../../.agents/skills/zn-shadcn-admin-enforcer/SKILL.md)
  ساخته شد. این مسیر از مسیرهای سازگاری پروژه‌ای OpenCode است و عمداً بیرون از
  درخت پین‌شدهٔ `.opencode/skills` قرار دارد تا مجموعهٔ دقیق ۱۹ فایل Stitch در
  T05 دست‌نخورده بماند. این اسکیل فقط راهنمای محافظ برای وظایف UI آیندهٔ مجاز
  است و مجوز شروع T07 یا هیچ وظیفهٔ UI دیگری نیست.

جزئیات ماشین‌خوان و شواهد اجرا در
[`t06-graph-evidence.json`](t06-graph-evidence.json) ثبت شده است. مسیر
نصب/متادیتای Graphify در محیط کنترل‌کننده بررسی شد؛ CI این ابزار بیرونی را
نصب نمی‌کند و آزمون‌های T06 فقط با کتابخانهٔ استاندارد پایتون اجرا می‌شوند.

## قواعد حذف اسرار

فایل [`.graphifyignore`](../../.graphifyignore) دامنهٔ گراف را مشخص می‌کند و
`graphify-out/` نیز در [`.gitignore`](../../.gitignore) قرار گرفته تا خروجی
تولیدشده هرگز وارد Git نشود. قواعد اجباری شامل این موارد است:

- فایل‌های محیطی و اعتبارنامه: `.env`، `.env.*`، `.npmrc`، `.pypirc`،
  `.netrc`؛ کلیدها و گواهی‌ها با پسوندهای `pem`، `key`، `p12`، `pfx`،
  `crt`، `cer`، `p8`، `der`، `jks`، `keystore` و `ppk`؛ کلیدهای SSH با
  پیشوندهای `id_rsa`، `id_ed25519`، `id_ecdsa` و `id_dsa`؛ پوشه‌های
  `.ssh/`، `.gnupg/`، `.aws/`، `.azure/` و `.config/gcloud/`.
- محتوای pinned خارج از بررسی کد: `.opencode/skills/` و
  `ui/zeenet-v3/`؛ همچنین `graphify-out/`، `docs/status-report.html` و
  فایل محلی `zeenet-comprehensive-wbs.html`.
- حتی `.env.example` که فقط مقدار جایگزین دارد به‌دلیل الگوی `.env.*` وارد
  گراف نمی‌شود. هیچ مقدار واقعی یا آزمایشیِ حساس در مخزن یا شواهد ثبت نشده
  است.

یک آزمون واقعی روی کپی موقت با فایل‌های مصنوعیِ حاوی یک نشانگر آزمایشی در
`.env`، `.env.production`، `deploy/server.key`، `certs/public.pem`،
`.ssh/id_rsa`، یک اسکیل زیر `.opencode/skills` و یک فایل زیر `ui/zeenet-v3`
اجرا شد. هیچ‌کدام در `manifest.json`، `graph.json` یا گزارش Graphify ظاهر
نشدند و نشانگر مصنوعی در هیچ خروجی یافت نشد. این آزمون فقط در پوشهٔ موقت بود
و پاک شد.

## جریان گراف اولیه و به‌روزرسانی

اسکریپت بازتولیدپذیر
[`scripts/development/graphify_workflow.py`](../../scripts/development/graphify_workflow.py)
فقط از کتابخانهٔ استاندارد استفاده می‌کند و هیچ فراخوانی LLM یا برچسب‌گذاری
خارجی انجام نمی‌دهد. فرمان‌ها از ریشهٔ مخزن:

```bash
python scripts/development/graphify_workflow.py initial
python scripts/development/graphify_workflow.py update
python scripts/development/graphify_workflow.py verify
```

فرمان‌های Graphify زیر پوشش اسکریپت عبارت‌اند از:

```bash
graphify extract . --code-only --force --no-cluster
graphify cluster-only . --no-viz --no-label
graphify update . --force --no-cluster
```

`--code-only` فقط AST محلی کد را می‌خواند و اسناد، مقاله و تصویر را رد می‌کند؛
`--no-label` و `--no-cluster` در استخراج/به‌روزرسانی مانع فراخوانی مدل زبانی
می‌شوند. مرحلهٔ خوشه‌بندی فقط محلی و با برچسب‌های عمومی انجام می‌شود. اسکریپت
پس از هر اجرا وجود `graph.json`، `manifest.json` و `GRAPH_REPORT.md` را
بررسی و هر مسیر حذف‌شده یا نشانگر ممنوع را رد می‌کند.

شواهد واقعی اجرا:

- گراف اولیه پیش از افزودن آزمون T06: ۴۴۳ گره، ۹۴۷ پیوند، ۱۹ خوشه؛
  منابع کد ۸ فایل؛ هزینهٔ توکن گزارش‌شده ۰ ورودی و ۰ خروجی.
- به‌روزرسانی پس از افزودن آزمون T06 و مستندات: ۴۷۵ گره، ۹۹۷ پیوند، ۲۱
  خوشه؛ منابع کد ۹ فایل شامل
  `scripts/ci/test_t06_graphify_tools.py`؛ هزینهٔ توکن ۰ ورودی و ۰ خروجی.
- در هر دو اجرا `forbidden_paths` خالی بود و مسیرهای حذف‌شده وارد
  `manifest.json` یا `graph.json` نشدند. خروجی `graphify-out/` محلی و نادیده
  در Git است و در مخزن ثبت نمی‌شود.

## توکن، هزینه و محدودیت‌ها

- Graphify در حالت code-only برای استخراج AST و خوشه‌بندی محلی، هزینهٔ توکن
  گزارش‌شدهٔ `0 input / 0 output` دارد؛ هیچ LLM خارجی فراخوانی نشد.
- هزینهٔ پولی واقعی ابزارها اندازه‌گیری نشد و صریحاً `در دسترس نیست` ثبت شده
  است؛ هیچ عدد ساختگی ثبت نشده است.
- unslop و `zn-shadcn-admin-enforcer` اجرا نشدند؛ نبودشان صریح ثبت شده است.
  آزمون‌های CI فقط پیکربندی، اسکریپت، شواهد و اسکیل محلی را می‌سنجند و به
  نصب Graphify نیاز ندارند.
- گراف code-only اسناد Markdown و پیکربندی‌های غیرکد را به‌عنوان گره کد
  استخراج نمی‌کند و برای بررسی روابط اسناد یا CI باید متن رسمی را خواند.
  خروجی گراف باید پس از تغییرات کد با `update` تازه شود و نتیجهٔ آن پیش از
  استناد بازبینی انسانی شود.

## بررسی روابط کد

بررسی روابط با پرس‌وجوهای واقعی Graphify و بازبینی دستی چهار پیوند `INFERRED`
در [`t06-code-relationships.md`](t06-code-relationships.md) ثبت شده است.
خلاصه: آزمون‌های اعتبارسنجی و گزارش‌ساز مستقیماً ماژول‌های متناظر را import
می‌کنند؛ آزمون T06 به `graphify_workflow.py` متصل است؛ و پیوندهای استنباطی
`strict_json` فقط callbackهای داخلی `pairs` و `reject_constant` هستند، نه
وابستگی بیرونی تازه. پرس‌وجوی متنی ممکن است گره‌های هم‌نام مانند `test` در
`compose.yaml` را نیز برگرداند؛ چنین نویزی وابستگی کد محسوب نشد.

## اسکیل اختصاصی و پیوندها

اسکیل محلی [zn-shadcn-admin-enforcer](../../.agents/skills/zn-shadcn-admin-enforcer/SKILL.md)
در frontmatter نام معتبر دارد و قواعد سورس ثابت shadcn-admin با commit
`6cef976363b88a997c375f40c2a029d8a8006bba`، RTL فارسی، وزیرمتن محلی،
دسترس‌پذیری، منع کتابخانهٔ UI رقیب، پول BIGINT ریال، OPEN-012 و الزام بازبینی
مستقل DEC-070 را یادآوری می‌کند. این اسکیل در `.agents/skills` قرار دارد تا
شش مهارت Stitch و مانیفست پین‌شدهٔ آن‌ها در `.opencode/skills` دست‌نخورده و
دقیقاً همان ۱۹ فایل T05 باقی بمانند.

پیوندهای مرتبط:

- [شواهد ماشین‌خوان T06](t06-graph-evidence.json)
- [بررسی روابط کد T06](t06-code-relationships.md)
- [اسکریپت جریان Graphify](../../scripts/development/graphify_workflow.py)
- [آزمون‌های T06](../../scripts/ci/test_t06_graphify_tools.py)
- [README](../../README.md)
- [قواعد دائمی AGENTS](../../AGENTS.md)
