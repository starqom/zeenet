# بررسی روابط کد با Graphify — S00-T06

این بررسی روی گراف code-only نهایی T06 با ۴۷۵ گره، ۹۹۷ پیوند و ۲۱ خوشه انجام
شد. گراف محلی `graphify-out/graph.json` است و در Git ثبت نمی‌شود؛ شواهد
ماشین‌خوان در [`t06-graph-evidence.json`](t06-graph-evidence.json) و روش اجرا
در [`graphify-and-tools.md`](graphify-and-tools.md) آمده است. هدف، بازبینی
روابط واقعی کد پیش از بازبینی گسترده و نه جایگزینی بازبینی مستقل است.

## منابع کد موجود در گراف

گراف نهایی ۹ فایل کد را پوشش می‌دهد:

- `.github/workflows/docs-ci.yml`
- `compose.yaml`
- `scripts/ci/scan_secrets.sh`
- `scripts/ci/test_t05_docs_report.py`
- `scripts/ci/test_t06_graphify_tools.py`
- `scripts/ci/test_validate_docs.py`
- `scripts/ci/validate_docs.py`
- `scripts/development/graphify_workflow.py`
- `scripts/reports/generate_project_report.py`

`.opencode/skills/`، `ui/zeenet-v3/`، `graphify-out/` و اسناد Markdown طبق
`.graphifyignore` و حالت `--code-only` در گراف کد نیستند.

## پرس‌وجوهای اجراشده و یافته‌ها

1. مسیر مستقیم آزمون اعتبارسنجی به ماژول اعتبارسنجی:

   ```bash
   graphify path "test_validate_docs.py" "validate_docs.py" --graph graphify-out/graph.json
   ```

   خروجی واقعی: یک hop با رابطهٔ `imports_from` و اطمینان `EXTRACTED`:
   `test_validate_docs.py --imports_from [EXTRACTED]--> validate_docs.py`.
   این با import واقعی در `scripts/ci/test_validate_docs.py` خط ۹ هم‌خوان است.

2. مسیر مستقیم آزمون گزارش به گزارش‌ساز:

   ```bash
   graphify path "test_t05_docs_report.py" "generate_project_report.py" --graph graphify-out/graph.json
   ```

   خروجی واقعی: یک hop با رابطهٔ `imports` و اطمینان `EXTRACTED`:
   `test_t05_docs_report.py --imports [EXTRACTED]--> generate_project_report.py`.
   این با import واقعی در خط ۲۸ آزمون گزارش هم‌خوان است.

3. توضیح گره اعتبارسنج و وابستگی‌های آن:

   ```bash
   graphify explain "validate_docs.py" --graph graphify-out/graph.json
   ```

   درجهٔ گره ۴۳ است؛ `validate()`، `validate_baseline()`، `validate_register()`،
   `validate_items()`، `compare_state_to_baseline()`، `check_execution_rules()`،
   `check_slice_acceptance()`، `check_state_scope()` و `check_links()` را در
   خود دارد و آزمون `test_validate_docs.py` از طریق `imports_from` به آن وصل
   است. این ساختار با نقش اعتبارسنجی اسناد و آزمون‌های رگرسیون آن هم‌خوان است.

4. توضیح گره آزمون T06:

   ```bash
   graphify explain "test_t06_graphify_tools.py" --graph graphify-out/graph.json
   ```

   این فایل با رابطهٔ `imports` به `scripts/development/graphify_workflow.py`
   وصل است و کلاس‌های `ToolProvenanceTests`، `IgnoreConfigTests`،
   `WorkflowCommandTests`، `EvidenceAndReviewTests` و
   `DedicatedSkillAndStateTests` را در بر می‌گیرد. این اتصال، آزمون‌های
   استاندارد کتابخانه‌ای T06 را به اسکریپت جریان گراف متصل می‌کند.

5. پرس‌وجوی متنی اعتبارسنجی و آزمون‌ها:

   ```bash
   graphify query "test_validate_docs validate_docs approved_baseline" --graph graphify-out/graph.json --depth 1 --budget 700
   ```

   نتیجه ۶۱ گره در عمق ۱ شامل گره‌های واقعی `validate_docs.py`،
   `validate_baseline()`، `DocsGateTests` و `RepositoryRegressionTests` بود،
   اما گره `test` از `compose.yaml` (کلید healthcheck) نیز به‌علت تطابق کلیدواژه
   برگشت. این مورد به‌عنوان نویز جست‌وجو ثبت شد و وابستگی کد محسوب نشد.

6. توضیح گره CI:

   ```bash
   graphify explain "docs-ci.yml" --graph graphify-out/graph.json
   ```

   Graphify برای YAML فقط چهار رابطهٔ `contains` برای `name`، `on`،
   `permissions` و `jobs` ساخت و دستورهای `run` در stepها را به فایل‌های
   اسکریپت متصل نکرد. بنابراین اتصال CI به آزمون‌ها، اعتبارسنج و اسکن اسرار از
   روی خود فایل `.github/workflows/docs-ci.yml` بازبینی شد، نه از گراف.

## بازبینی پیوندهای استنباطی

Graphify چهار پیوند با اطمینان `INFERRED` و امتیاز ۰٫۸۵ گزارش کرد؛ همه از
نوع `indirect_call` با زمینهٔ `argument` هستند:

- `scripts_ci_validate_docs_strict_json` به
  `scripts_ci_validate_docs_strict_json_pairs` در
  `scripts/ci/validate_docs.py` خط ۵۷.
- `scripts_ci_validate_docs_strict_json` به
  `scripts_ci_validate_docs_strict_json_reject_constant` در همان خط.
- `scripts_reports_generate_project_report_strict_json` به
  `scripts_reports_generate_project_report_strict_json_pairs` در
  `scripts/reports/generate_project_report.py` خط ۱۸۸.
- `scripts_reports_generate_project_report_strict_json` به
  `scripts_reports_generate_project_report_strict_json_reject_constant` در همان
  خط.

بازبینی دستی کد نشان داد این دو تابع داخلی (`pairs` و `reject_constant`) واقعاً
به‌عنوان `object_pairs_hook` و `parse_constant` به `json.loads` پاس داده
می‌شوند. بنابراین این چهار استنباط از نظر معنایی درست‌اند، اما وابستگی به
کتابخانه یا ماژول بیرونی تازه نیستند و نباید به‌عنوان افزودن وابستگی تفسیر
شوند. هیچ پیوند استنباطی دیگری در گراف وجود نداشت.

## نتیجه و محدودیت

- روابط مستقیم آزمون‌ها با ماژول‌های تحت آزمون `EXTRACTED` و با import واقعی
  هم‌خوان‌اند؛ هیچ چرخهٔ import در گزارش Graphify دیده نشد.
- پرس‌وجوی کلیدواژه‌ای می‌تواند نویز هم‌نام برگرداند و YAML CI در این نسخه
  فقط ساختار سطح بالا را استخراج می‌کند؛ نتیجه‌ها با کد منبع بازبینی شدند.
- این بررسی جای بازبینی مستقل کد، CI و تأیید مالک را نمی‌گیرد و هیچ ادعای
  پذیرش T06 یا مجوز T07 ایجاد نمی‌کند.
