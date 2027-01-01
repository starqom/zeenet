# چک‌لیست S00 — آماده‌سازی معماری مصوب

مرجع: نقشه ۲۱ برش و DEC-043 تا DEC-074 به‌همراه اسناد رسمی ورود، صف ارسال، دفترکل مالی و امنیت مدیریت. فناوری پایه در 2026-12-29 توسط مالک تأیید شده است؛ این فایل برنامه است، نه مدرک اجرای تست یا پذیرش. کد محصول هنوز ساخته نشده است. مخرج پیشرفت فقط ۱۸ وظیفه S00 است.

| شناسه | وظیفه | وابستگی | معیار پذیرش و شواهد | وضعیت |
|---|---|---|---|---|
| S00-T01 | ثبت مصوبات | T03 برای پذیرش | DEC-043..071 و شناسه یکتا؛ PR، CI، بازبینی مستقل، تأیید مالک و merge | Accepted — پذیرش مالک؛ PR #1 ادغام شد |
| S00-T02 | قرارداد معماری و ADRهای S00/S01 | — | مرز ماژول، مدل داده مفهومی، state machineهای OTP/Job/Session، تراکنش مالی، Outbox، امنیت S01 و گزینه‌های ردشده؛ بازبینی مستقل و تأیید مالک | Accepted — PASS مستقل و تأیید مالک |
| S00-T03 | حفاظت main و CI اولیه مستندات | T02 | الزام PR و docs-ci، منع force/direct push و bypass؛ کنترل شناسه، وابستگی، وضعیت، پذیرش و شواهد؛ بازبینی مستقل طبق DEC-070 | Accepted — PASS مستقل و CI موفق |
| S00-T04 | محیط تکرارپذیر | T01,T02 | Linux + Docker Compose، Nginx، نسخه‌های دقیق، lockfile، README/.env.example؛ محل ایران فقط پس از تأیید کتبی provider | Accepted — پذیرش مالک و ادغام PR #4 |
| S00-T05 | AGENTS، CLAUDE، state و گزارش HTML | T01,T02 | AGENTS کوتاه، CLAUDE فقط ارجاع، PROJECT_STATE معتبر، محاسبه Accepted/total و گزارش HTML چاپ‌پذیر؛ state بدون داده محرمانه | Accepted — پذیرش مالک، PASS مستقل و ادغام PR #8 |
| S00-T06 | Graphify، unslop و enforcer | T02,T04 | نسخه/منبع/مجوز، گراف اولیه و به‌روزرسانی، exclude اسرار، بررسی روابط در کد، اسکیل اختصاصی در صورت نبود | Review — نامزد بدون پذیرش؛ منتظر CI دقیق، بازبینی مستقل و تأیید مالک |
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
| S00-T17 | Preview و بازبینی مستقل | T06,T08,T09,T10,T11,T13,T14,T15,T16 | داده مصنوعی، تصاویر desktop/mobile روشن/تیره، بازبینی کد/ظاهر مستقل، unslop در صورت نصب، گزارش ناظر و هزینه/توکن واقعی | Blocked — وابستگی‌های اجرایی T06 و T08 تا T16 تکمیل نشده و شواهد بازبینی مستقل T17 هنوز موجود نیست؛ ثبت OpenCode به‌عنوان بازبین مستقل به‌معنای تکمیل بازبینی T17 نیست |
| S00-T18 | پذیرش S00 و تداوم کار | T17 | CI موفق، بازبینی مستقل، تأیید مالک، merge از PR، state و گراف به‌روز، راه‌اندازی README؛ سپس S01 | Todo |

## موانع و قیود فعلی
- طبق DEC-068 مخزن عمومی می‌ماند. بررسی API حفاظت main در ۲۰۲۶-۱۲-۲۹: PR الزامی، docs-ci برای everyone با strict فعال، enforce_admins و حل گفتگوها فعال، force push و حذف غیرفعال، صفر Approval الزامی و بدون ruleset مکمل. منع bypass و تأیید صریح مالک برقرار است. تنظیمات تغییر نکرد.
- طبق DEC-070 گزارش Codex یا OpenCode در نشست مستقل از سازنده روی PR با SHA کامل Head لازم است. Approval حساب دوم و Copilot الزامی نیستند. گزارش‌های FAIL تاریخی محفوظ‌اند؛ PASS مستقل روی `f23d7e86800b9f1e54d61bd0a0b44e8f6b93bd4e` و [PASS نهایی پیش از ادغام](https://github.com/starqom/zeenet/pull/1#issuecomment-8198974808) روی `373da8fa170c6dfbce78725e0225f22ac3e7a5e4` ثبت شد.
- [قرمز اولیه](https://github.com/starqom/zeenet/actions/runs/52530214217) و [سبز اولیه](https://github.com/starqom/zeenet/actions/runs/52530720705) مربوط به ۱۳ آزمون پایه‌اند. در اصلاحات ZN-REV-005 تا 007، اجرای محلی ۲۴ تست در `269769c` قرمز و در `e0c795d` سبز شد. در اصلاحات نهایی ZN-REV-005/006/007/009/010/011/012، ۵۴ آزمون در `5adf97b` با ۲۱ شکست قرمز و در `56e6d0d` سبز شد. [CI نهایی PR #1](https://github.com/starqom/zeenet/actions/runs/52606917898) روی `373da8fa170c6dfbce78725e0225f22ac3e7a5e4` و [CI پس از ادغام](https://github.com/starqom/zeenet/actions/runs/52608427088) روی `6bfd72119816d1350365bbce81f91fb5f4b8a8a1` موفق بودند.
- وابستگی بدون پسوند برای اجرا و پذیرش است؛ پسوند «برای پذیرش» فقط شرط پذیرش است. هر دو در گراف بررسی می‌شوند. پذیرش گروهی در یک نسخه از state با شواهد هر وظیفه ممکن است. طبق DEC-071 شروع وظیفه فقط با مجوز مالک و پیش‌نیاز اجرایی Accepted یا Review در همان دسته مصوب با شواهد تکمیل اجرا مجاز است؛ Todo و Doing پیش‌نیاز مجاز نیستند و وابستگی پذیرش مانع شروع نیست.
- طبق DEC-071 مبنای سبک نسخه‌دار `scripts/ci/approved_baseline.json` (نسخه ۱٫۰، دفتر ۱٫۷) شامل ۱۴۶ شناسه مصوبه، ۲۱ برش، ۱۸ وظیفه S00، تفکیک وابستگی اجرا/پذیرش و مجوز فعلی فقط T01 تا T03 در دسته الف است. CI این مبنا را هرگز بازنویسی نمی‌کند؛ تغییر مبنا نیازمند تأیید صریح مالک و بازبینی مستقل است. اعتبارسنج فقط سازگاری ساختاری را می‌سنجد و اصالت تأیید مالک، بازبین، commit یا test_run را اثبات نمی‌کند.
- برای Accepted، در evidence هر وظیفه commit کامل نسخه بررسی‌شده، پیوند test_run موفق، owner_acceptance برابر true پس از تأیید صریح و independent_review با reviewer، result برابر PASS، sha همان commit و url گزارش PR ثبت شود. برای UI تصاویر نیز لازم‌اند. اعتبار واقعی شواهد در بازبینی بررسی شود.
- AGENTS.md و PROJECT_STATE.json پیش‌نویس‌های کمکی‌اند. در Head مبنا `02183667` فایل CLAUDE.md ثبت نشده و T05 شروع نشده است.
- Outbox durable بودن intent داخلی را تضمین می‌کند، نه exactly-once برای اثر خارجی. timeout مبهم = UNKNOWN_ACCEPTANCE و تطبیق؛ retry کور ممنوع.
- روش sync/async و رفتار قطعی audit DB در OPEN-018 و RPO/RTO/restore در OPEN-019 باز می‌ماند. OPEN-012 نیز حل نشده است.
- SeaweedFS/Garage انتخاب نشده‌اند؛ فقط در صورت نیاز storage مستقل بررسی شوند. MinIO انتخاب نیست.
- میزبانی ایران ترجیحی است؛ IP، Shahkar، درگاه و provider باید از خود سرویس‌دهنده تأیید شوند؛ region/IP را حدس نزن.

## پذیرش دسته الف — 2026-12-29
- مالک صریحاً T01 تا T03 را پذیرفت؛ پیشرفت ۳ از ۱۸ (۱۶٫۷٪).
- [گزارش PASS مستقل](https://github.com/starqom/zeenet/pull/1#issuecomment-8198001565) و [CI موفق](https://github.com/starqom/zeenet/actions/runs/52597533253) روی `f23d7e86800b9f1e54d61bd0a0b44e8f6b93bd4e`.
- [PASS نهایی پیش از ادغام](https://github.com/starqom/zeenet/pull/1#issuecomment-8198974808) روی Head نهایی `373da8fa170c6dfbce78725e0225f22ac3e7a5e4` و [CI نهایی PR #1](https://github.com/starqom/zeenet/actions/runs/52606917898) موفق بودند.
- PR #1 در `2026-12-29T20:35:12Z` (به وقت ایران `2026-12-30 00:05:12 +03:30`) با merge commit `6bfd72119816d1350365bbce81f91fb5f4b8a8a1` ادغام شد؛ [CI پس از ادغام](https://github.com/starqom/zeenet/actions/runs/52608427088) موفق بود.
- ادغام PR #1 مجوز شروع T04 تا T06 یا وظایف بعدی نیست؛ در زمان ادغام PR #1 شروع مرحله بعد در انتظار مجوز صریح مالک بود. مجوز جدید در بخش بعد ثبت شده است. پیشرفت همان ۳ از ۱۸ است.

## مجوز مرحله‌ای دسته ب — ۳۰ دسامبر ۲۰۲۶
- PR #2 با PASS مستقل [OpenCode](https://github.com/starqom/zeenet/pull/2#issuecomment-8200890468) و [CI موفق](https://github.com/starqom/zeenet/actions/runs/52619751125) به `86c198d2f6614c7c0f9d7e1abb17955e7ce7da29` ادغام شد؛ [CI بعد از ادغام](https://github.com/starqom/zeenet/actions/runs/52623619647) موفق است.
- طبق DEC-072 برنامه دسته ب T04 تا T06 است؛ فقط T04 پس از بازبینی و ادغام مبنای ۱٫۱ با تأیید مالک مجاز به اجراست. T05/T06 تا مجوز جداگانه Todo هستند. همه ۱۸ وظیفه و پذیرش‌های قبلی بدون تغییر باقی‌اند.
- مبنای ۱٫۰ و شمار ۱۴۶ شناسه در بخش پیشین تاریخی است؛ مبنای پیشنهادی ۱٫۱ شامل ۱۴۷ شناسه و همان ۲۱ برش و ۱۸ وظیفه است. پذیرش‌های تاریخی به‌طور کامل پین شده‌اند.

## اجرای T04 پس از ادغام مجوز دسته ب
- PR #3 در `ee1bd86cfc12b2c0c590e9a27f0706af31910380` ادغام شد؛ گزارش بازبینی مستقل: https://github.com/starqom/zeenet/pull/3#issuecomment-8202494754؛ CI پیش و پس از ادغام: https://github.com/starqom/zeenet/actions/runs/52626165023/job/162852712235 و https://github.com/starqom/zeenet/actions/runs/52641383002/job/162903782006.
- در زمان اجرای T04، فقط T04 در وضعیت Review نامزد پذیرش بود؛ شواهد و تأیید مالک در بخش بعد ثبت شده‌اند. T05/T06 در آن زمان فاقد مجوز اجرا بودند.

## پذیرش T04 و مجوز مرحله‌ای T05 — ۳۰ دسامبر ۲۰۲۶
- مالک T04 و ادغام PR #4 را صریحاً تأیید کرد؛ [PASS مستقل](https://github.com/starqom/zeenet/pull/4#issuecomment-8218748905) و [CI موفق](https://github.com/starqom/zeenet/actions/runs/52735159547) روی `90c57d00d0b4d1852500072b8d997dbe617fad86`، ادغام `eb3b4d20296ec87803be095a3cda2211fd733deb` و [CI بعد از ادغام](https://github.com/starqom/zeenet/actions/runs/52740135343) موفق. پیشرفت پس از ثبت پذیرش ۴ از ۱۸ (۲۲٫۲۲٪) است.
- طبق مصوبه DEC-073، مبنای پیشنهادی ۱٫۲: ۱۴۸ شناسه، ۲۱ برش، ۱۸ وظیفه؛ T01 تا T04 Accepted پین‌شده؛ فقط T05 پس از CI و PASS مستقل و ادغام PR مجوز با تأیید مالک فعال می‌شود. T05 و T06 هنوز Todo؛ T06 بدون مجوز جداگانه شروع نمی‌شود.
- Stitch Skills طبق [Issue #5](https://github.com/starqom/zeenet/issues/5) و [قواعد پروژه](../development/stitch-skills.md) ابزار مکمل UI است؛ نصب و کنترل واقعی در محدوده T05 پس از مجوز فعال، تولید صفحه فقط در مراحل UI مجاز. بخش‌های تاریخی بالا مجوز جاری نیستند.

## اجرای T05 پس از ادغام مجوز و Stitch
- PR #6 در `a74b67a3363f62f3137201c89779387bc6d9a1f0` ادغام شد؛ بازبینی مستقل OpenCode با SHA کامل Head در https://github.com/starqom/zeenet/pull/6#issuecomment-8220400102 و CI پیش/پس از ادغام موفق بودند.
- فقط T05 در وضعیت Review نامزد پذیرش است؛ Stitch Skills نسخه‌ثابت محلی نصب و مستند شده‌اند؛ MCP، سهمیه/هزینه و استفاده زنده تأیید نشده است. T06 همچنان Todo و فاقد مجوز است.

## پذیرش T05 و مجوز مرحله‌ای T06 — ۱ ژانویه ۲۰۲۷
- مالک T05 و ادغام PR #8 را صریحاً تأیید کرد («t05 تائید است برو بعدی»)؛ [PASS مستقل OpenCode](https://github.com/starqom/zeenet/pull/8#issuecomment-8281540147) و [CI موفق پیش از ادغام](https://github.com/starqom/zeenet/actions/runs/53140448323) روی `72d9406472cf522dc5ee6afa3e5581028e32caa5`، ادغام `5dce72b83b7cfd3fe9b1475ca9514d18bd1fb4c1` و [CI موفق پس از ادغام](https://github.com/starqom/zeenet/actions/runs/53142352744) ثبت شد. پیشرفت پس از ثبت پذیرش ۵ از ۱۸ (۲۷٫۷۸٪) است.
- طبق DEC-074، مبنای پیشنهادی ۱٫۳: ۱۴۹ شناسه، ۲۱ برش، ۱۸ وظیفه؛ T01 تا T05 Accepted پین‌شده؛ فقط T06 پس از CI و PASS مستقل و ادغام PR مجوز با تأیید مالک فعال می‌شود. T06 تا ادغام این PR در وضعیت Todo است و T07 و وظایف بعدی بدون مجوز جداگانه شروع نمی‌شوند.
- دامنه پذیرش T06 فقط معیار ثبت‌شده آن است: نسخه/منبع/مجوز ابزارها، گراف اولیه و به‌روزرسانی، exclude اسرار، بررسی روابط در کد و اسکیل اختصاصی در صورت نبود ابزار. نبود ابزار یا اجرای انجام‌نشده باید صریح ثبت شود و هیچ Merge آینده یا شروع خودکار T07 مجاز نیست. بخش‌های تاریخی بالا مجوز جاری نیستند.

## اجرای T06 پس از ادغام مجوز
- PR #9 در `2027-01-01T13:34:16Z` با merge commit `4857cc7f48830afed37cefd9aacce54d456d3508` ادغام شد؛ [PASS مستقل OpenCode](https://github.com/starqom/zeenet/pull/9#issuecomment-8282131131) روی Head `24b36c15f9ded9074c03631f5c90657521079811` و [CI موفق پیش از ادغام](https://github.com/starqom/zeenet/actions/runs/53144800002) و [CI موفق پس از ادغام](https://github.com/starqom/zeenet/actions/runs/53145762608) ثبت شدند.
- فقط T06 در وضعیت Review نامزد پذیرش است و هیچ شاهد پذیرش، commit پذیرفته‌شده یا مجوز Merge برای آن ادعا نمی‌شود؛ T07 و وظایف بعدی همچنان Todo و بدون مجوزند. بخش‌های تاریخی بالا مجوز جاری نیستند.
- شواهد نامزد T06: نسخه/منبع/مجوز Graphify و نبود ابزارهای `unslop` و `zn-shadcn-admin-enforcer` در [docs/development/graphify-and-tools.md](../development/graphify-and-tools.md)؛ گراف اولیه و به‌روزرسانی، حذف اسرار و آزمون نشانگر مصنوعی در [docs/development/t06-graph-evidence.json](../development/t06-graph-evidence.json)؛ بررسی روابط کد در [docs/development/t06-code-relationships.md](../development/t06-code-relationships.md)؛ و اسکیل اختصاصی محلی در [.agents/skills/zn-shadcn-admin-enforcer/SKILL.md](../../.agents/skills/zn-shadcn-admin-enforcer/SKILL.md) بدون تغییر درخت پین‌شدهٔ `.opencode/skills`.
- هزینهٔ پولی ابزارها `در دسترس نیست`؛ Graphify در حالت code-only هزینهٔ توکن `0 input / 0 output` گزارش کرده و هیچ LLM خارجی فراخوانی نشده است. پذیرش T06 فقط پس از CI دقیق Head، بازبینی مستقل و تأیید صریح جداگانهٔ مالک بررسی می‌شود.
