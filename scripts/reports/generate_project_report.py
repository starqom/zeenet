"""S00-T05: deterministic RTL Persian HTML report generated from PROJECT_STATE.json.

The official source of truth stays PROJECT_STATE.json; this script only renders
a static, self-contained snapshot of it. Standard library only, no network.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import sys
import tempfile
from pathlib import Path

DEFAULT_STATE = "PROJECT_STATE.json"
DEFAULT_OUTPUT = "docs/status-report.html"
STATUSES = ("Todo", "Doing", "Review", "Blocked", "Accepted")
EVIDENCE_REVIEW_FIELDS = ("reviewer", "result", "sha", "url")
EVIDENCE_FIELDS = ("commit", "test_run", "screenshots", "owner_acceptance")

CSS = """
:root {
  --bg: #ffffff;
  --fg: #16181d;
  --muted: #5b6472;
  --border: #d7dce3;
  --card: #f5f7fa;
  --accent: #0b4fd6;
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  padding: 0 1rem 4rem;
  background: var(--bg);
  color: var(--fg);
  font-family: Vazirmatn, "Segoe UI", Tahoma, Arial, sans-serif;
  line-height: 1.75;
}
a { color: var(--accent); }
.skip {
  position: absolute;
  right: -9999px;
  top: 0;
  background: var(--accent);
  color: #ffffff;
  padding: 0.5rem 1rem;
  z-index: 10;
}
.skip:focus { right: 1rem; top: 1rem; }
a:focus-visible,
button:focus-visible,
[tabindex]:focus-visible {
  outline: 3px solid var(--accent);
  outline-offset: 2px;
}
header.site {
  border-bottom: 1px solid var(--border);
  padding: 1.5rem 0 1rem;
  margin-bottom: 1.5rem;
}
h1 { font-size: 1.6rem; margin: 0 0 0.4rem; }
h2 { font-size: 1.2rem; margin: 2rem 0 0.75rem; }
.lede, .muted { color: var(--muted); }
.notice {
  background: var(--card);
  border: 1px solid var(--border);
  border-inline-start: 4px solid var(--accent);
  padding: 0.75rem 1rem;
  border-radius: 6px;
  margin: 1rem 0;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.75rem;
  margin: 1rem 0;
}
.card {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 0.75rem 1rem;
}
.card dt { color: var(--muted); font-size: 0.85rem; margin: 0; }
.card dd { margin: 0.25rem 0 0; font-weight: 600; word-break: break-all; }
.table-wrap { overflow-x: auto; }
table {
  width: 100%;
  border-collapse: collapse;
  margin: 0.75rem 0 1.5rem;
  font-size: 0.95rem;
}
caption {
  text-align: start;
  color: var(--muted);
  font-size: 0.9rem;
  margin-bottom: 0.4rem;
}
th, td {
  border: 1px solid var(--border);
  padding: 0.5rem 0.6rem;
  text-align: start;
  vertical-align: top;
}
th { background: var(--card); }
td.id, td.status { white-space: nowrap; }
code {
  font-family: Consolas, "Courier New", monospace;
  font-size: 0.85em;
  word-break: break-all;
}
ul.ev { margin: 0; padding-inline-start: 1.1rem; }
ul.ev li { margin: 0 0 0.2rem; }
ul.deps { margin: 0; padding-inline-start: 1.1rem; }
.pill {
  display: inline-block;
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 0 0.6rem;
  font-size: 0.85rem;
  background: var(--bg);
}
footer.site {
  border-top: 1px solid var(--border);
  margin-top: 2rem;
  padding-top: 1rem;
  color: var(--muted);
  font-size: 0.9rem;
}
@media (max-width: 720px) {
  body { padding: 0 0.5rem 3rem; }
  table { font-size: 0.85rem; }
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #101318;
    --fg: #e8eaee;
    --muted: #a2abb8;
    --border: #2b313b;
    --card: #191d24;
    --accent: #7aa2ff;
  }
}
@media print {
  @page { size: A4; margin: 16mm; }
  :root {
    --bg: #ffffff;
    --fg: #000000;
    --muted: #333333;
    --border: #666666;
    --card: #f2f2f2;
    --accent: #000000;
  }
  body { background: #ffffff; color: #000000; padding: 0; font-size: 11pt; }
  a { color: #000000; text-decoration: none; }
  h2 { break-after: avoid; }
  table, tr, .card { break-inside: avoid; }
  thead { display: table-header-group; }
  .skip { display: none; }
}
"""


class ReportError(Exception):
    """Fail-safe error: reported to stderr, never overwrites the output."""


def esc(value) -> str:
    """Escape every dynamic value for text and attribute contexts."""
    return html.escape(str(value), quote=True)


def strict_json(text: str):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ReportError(f"duplicate JSON object key {key!r}")
            result[key] = value
        return result

    def reject_constant(_value):
        raise ReportError("non-standard JSON constant (NaN/Infinity)")

    try:
        return json.loads(text, object_pairs_hook=pairs, parse_constant=reject_constant)
    except json.JSONDecodeError as exc:
        raise ReportError(f"invalid JSON at line {exc.lineno}, column {exc.colno}") from exc


def _require_str(value, label) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ReportError(f"{label} must be a non-empty string")
    return value


def _require_str_list(value, label) -> list:
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        raise ReportError(f"{label} must be a list of non-empty strings")
    if len(set(value)) != len(value):
        raise ReportError(f"{label} must not contain duplicates")
    return value


def _validate_tasks(items) -> list:
    if not isinstance(items, list) or not items:
        raise ReportError("s00_tasks must be a non-empty list")
    seen = set()
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise ReportError(f"s00_tasks[{index}] must be an object")
        identifier = _require_str(item.get("id"), f"s00_tasks[{index}].id")
        if identifier in seen:
            raise ReportError(f"duplicate task id {identifier!r}")
        seen.add(identifier)
        _require_str(item.get("title"), f"task {identifier}.title")
        if item.get("status") not in STATUSES:
            raise ReportError(f"task {identifier}: invalid status {item.get('status')!r}")
        if "depends_on" not in item:
            raise ReportError(f"task {identifier}: missing depends_on")
        _require_str_list(item["depends_on"], f"task {identifier}.depends_on")
        if "acceptance_depends_on" in item:
            _require_str_list(
                item["acceptance_depends_on"], f"task {identifier}.acceptance_depends_on"
            )
        if not isinstance(item.get("evidence"), dict):
            raise ReportError(f"task {identifier}: evidence must be an object")
    return items


def _validate_slices(items) -> list:
    if not isinstance(items, list) or not items:
        raise ReportError("slices must be a non-empty list")
    seen = set()
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise ReportError(f"slices[{index}] must be an object")
        identifier = _require_str(item.get("id"), f"slices[{index}].id")
        if identifier in seen:
            raise ReportError(f"duplicate slice id {identifier!r}")
        seen.add(identifier)
        _require_str(item.get("title"), f"slice {identifier}.title")
        if item.get("status") not in STATUSES:
            raise ReportError(f"slice {identifier}: invalid status {item.get('status')!r}")
    return items


def _validate_blockers(items) -> list:
    if items is None:
        return []
    if not isinstance(items, list):
        raise ReportError("blockers must be a list")
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise ReportError(f"blockers[{index}] must be an object")
        _require_str(item.get("id"), f"blockers[{index}].id")
        _require_str(item.get("reason"), f"blockers[{index}].reason")
    return items


def _validate_progress(progress, tasks) -> dict:
    if not isinstance(progress, dict):
        raise ReportError("progress must be an object")
    accepted = progress.get("accepted")
    total = progress.get("total")
    percent = progress.get("percent")
    if isinstance(accepted, bool) or not isinstance(accepted, int):
        raise ReportError("progress.accepted must be an integer")
    if isinstance(total, bool) or not isinstance(total, int):
        raise ReportError("progress.total must be an integer")
    computed_accepted = sum(1 for task in tasks if task["status"] == "Accepted")
    computed_total = len(tasks)
    if accepted != computed_accepted:
        raise ReportError(
            f"progress.accepted {accepted} does not match {computed_accepted} Accepted tasks"
        )
    if total != computed_total:
        raise ReportError(f"progress.total {total} does not match {computed_total} tasks")
    expected_percent = round(100 * computed_accepted / computed_total, 2)
    if isinstance(percent, bool) or not isinstance(percent, (int, float)):
        raise ReportError("progress.percent must be a number")
    if percent != expected_percent:
        raise ReportError(
            f"progress.percent {percent} does not match {expected_percent}"
        )
    return progress


def validate_state(state) -> dict:
    if not isinstance(state, dict):
        raise ReportError("state must be a JSON object")
    tasks = _validate_tasks(state.get("s00_tasks"))
    _validate_slices(state.get("slices"))
    _validate_blockers(state.get("blockers"))
    _validate_progress(state.get("progress"), tasks)
    return state


def load_state(path: Path) -> dict:
    if not path.is_file():
        raise ReportError(f"state file not found: {path}")
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ReportError(f"cannot read state file: {exc}") from exc
    if b"\x00" in raw:
        raise ReportError("state file must be UTF-8 text")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ReportError("state file must be UTF-8") from exc
    return validate_state(strict_json(text))


def resolve_inside(root: Path, relative: str, label: str) -> Path:
    if not isinstance(relative, str) or not relative.strip():
        raise ReportError(f"{label} must be a non-empty relative path")
    pure = Path(relative)
    if pure.is_absolute() or pure.anchor:
        raise ReportError(f"{label} must be a relative path inside the repository root")
    if ".." in pure.parts:
        raise ReportError(f"{label} must not contain '..' traversal")
    if not pure.parts:
        raise ReportError(f"{label} must be a relative path inside the repository root")
    root_resolved = root.resolve()
    target = (root / pure).resolve()
    if not target.is_relative_to(root_resolved) or target == root_resolved:
        raise ReportError(f"{label} resolves outside the repository root")
    return root / pure


def evidence_items(evidence: dict) -> list:
    """Whitelist-only view of a task's evidence; unknown keys are dropped."""
    items = []
    commit = evidence.get("commit")
    if commit is not None:
        items.append(("commit", commit))
    test_run = evidence.get("test_run")
    if test_run is not None:
        items.append(("test_run", test_run))
    review = evidence.get("independent_review")
    if isinstance(review, dict):
        for field in EVIDENCE_REVIEW_FIELDS:
            value = review.get(field)
            if value is not None:
                items.append((f"independent_review.{field}", value))
    screenshots = evidence.get("screenshots")
    if isinstance(screenshots, list) and screenshots:
        items.append(("screenshots", ", ".join(str(s) for s in screenshots)))
    owner = evidence.get("owner_acceptance")
    if owner is not None:
        items.append(("owner_acceptance", "true" if owner is True else str(owner)))
    return items


def render_evidence(evidence: dict) -> str:
    entries = evidence_items(evidence)
    if not entries:
        return '<span class="muted">بدون شواهد</span>'
    parts = ['<ul class="ev">']
    for key, value in entries:
        parts.append(f'<li><span class="muted">{esc(key)}:</span> <code>{esc(value)}</code></li>')
    parts.append("</ul>")
    return "".join(parts)


def render_dependencies(task: dict) -> str:
    execution = task.get("depends_on") or []
    acceptance = task.get("acceptance_depends_on") or []
    if not execution and not acceptance:
        return '<span class="muted">—</span>'
    parts = ['<ul class="deps">']
    for dep in execution:
        parts.append(f"<li>{esc(dep)}</li>")
    for dep in acceptance:
        parts.append(f'<li>{esc(dep)} <span class="muted">(برای پذیرش)</span></li>')
    parts.append("</ul>")
    return "".join(parts)


def _optional_text(state: dict, key: str) -> str:
    value = state.get(key)
    if value is None or value == "":
        return "نامشخص"
    return str(value)


def render(state: dict, state_label: str = DEFAULT_STATE) -> str:
    progress = state["progress"]
    parts = []
    parts.append("<!DOCTYPE html>\n")
    parts.append('<html lang="fa" dir="rtl">\n<head>\n')
    parts.append('<meta charset="utf-8">\n')
    parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">\n')
    title = f"گزارش وضعیت {_optional_text(state, 'project')} — {_optional_text(state, 'current_task')}"
    parts.append(f"<title>{esc(title)}</title>\n")
    parts.append(f"<style>{CSS}</style>\n")
    parts.append("</head>\n<body>\n")
    parts.append('<a class="skip" href="#main">پرش به محتوای اصلی</a>\n')
    parts.append('<header class="site">\n')
    parts.append(f"<h1>{esc(title)}</h1>\n")
    parts.append(
        '<p class="lede">گزارش ایستای چاپ‌پذیر از وضعیت مصوب پروژه؛ '
        "مرجع رسمی و منبع حقیقت همچنان فایل وضعیت است.</p>\n"
    )
    parts.append("</header>\n")
    parts.append('<main id="main">\n')

    parts.append('<section aria-labelledby="notice-heading">\n')
    parts.append(f'<h2 id="notice-heading">منبع این گزارش</h2>\n')
    parts.append(
        '<p class="notice">این سند به‌صورت خودکار و قطعی از فایل '
        f"<code>{esc(state_label)}</code> با اسکریپت "
        "<code>scripts/reports/generate_project_report.py</code> تولید شده است؛ "
        "زمان تولید ثبت نمی‌شود و هیچ داده‌ای از سرویس بیرونی خوانده نمی‌شود. "
        "در صورت اختلاف، فایل وضعیت مقدم است.</p>\n"
    )
    parts.append("</section>\n")

    parts.append('<section aria-labelledby="summary-heading">\n')
    parts.append(f'<h2 id="summary-heading">خلاصه وضعیت</h2>\n')
    parts.append('<dl class="grid">\n')
    summary = (
        ("فاز جاری", state.get("phase")),
        ("برش جاری", state.get("current_slice")),
        ("وظیفه جاری", state.get("current_task")),
        ("Head مشاهده‌شدهٔ main", state.get("observed_main_head")),
        ("آخرین commit پذیرفته‌شده", state.get("last_accepted_commit")),
        ("پیشرفت", f"{progress['accepted']} از {progress['total']}"),
        ("درصد پیشرفت", f"{progress['percent']}٪"),
    )
    for label, value in summary:
        display = "نامشخص" if value is None or value == "" else value
        parts.append(
            f'<div class="card"><dt>{esc(label)}</dt><dd>{esc(display)}</dd></div>\n'
        )
    parts.append("</dl>\n")
    parts.append("</section>\n")

    tasks = state["s00_tasks"]
    parts.append('<section aria-labelledby="tasks-heading">\n')
    parts.append(f'<h2 id="tasks-heading">وظایف S00 ({esc(len(tasks))} مورد)</h2>\n')
    parts.append('<div class="table-wrap"><table>\n')
    parts.append("<caption>همهٔ وظایف S00 با وابستگی‌ها، وضعیت و خلاصهٔ شواهد مجاز</caption>\n")
    parts.append("<thead><tr>")
    for heading in ("شناسه", "عنوان", "وابستگی‌ها", "وضعیت", "شواهد"):
        parts.append(f'<th scope="col">{esc(heading)}</th>')
    parts.append("</tr></thead>\n<tbody>\n")
    for task in tasks:
        parts.append("<tr>")
        parts.append(f'<td class="id"><code>{esc(task["id"])}</code></td>')
        parts.append(f"<td>{esc(task['title'])}</td>")
        parts.append(f"<td>{render_dependencies(task)}</td>")
        parts.append(f'<td class="status"><span class="pill">{esc(task["status"])}</span></td>')
        parts.append(f"<td>{render_evidence(task['evidence'])}</td>")
        parts.append("</tr>\n")
    parts.append("</tbody>\n</table></div>\n")
    parts.append("</section>\n")

    slices = state["slices"]
    parts.append('<section aria-labelledby="slices-heading">\n')
    parts.append(f'<h2 id="slices-heading">خلاصهٔ برش‌ها ({esc(len(slices))} مورد)</h2>\n')
    parts.append('<div class="table-wrap"><table>\n')
    parts.append("<caption>وضعیت ۲۱ برش نقشهٔ راه</caption>\n")
    parts.append("<thead><tr>")
    for heading in ("شناسه", "عنوان", "وضعیت"):
        parts.append(f'<th scope="col">{esc(heading)}</th>')
    parts.append("</tr></thead>\n<tbody>\n")
    for item in slices:
        parts.append("<tr>")
        parts.append(f'<td class="id"><code>{esc(item["id"])}</code></td>')
        parts.append(f"<td>{esc(item['title'])}</td>")
        parts.append(f'<td class="status"><span class="pill">{esc(item["status"])}</span></td>')
        parts.append("</tr>\n")
    parts.append("</tbody>\n</table></div>\n")
    parts.append("</section>\n")

    blockers = state.get("blockers") or []
    parts.append('<section aria-labelledby="blockers-heading">\n')
    parts.append(f'<h2 id="blockers-heading">موانع باز ({esc(len(blockers))} مورد)</h2>\n')
    if blockers:
        parts.append('<div class="table-wrap"><table>\n')
        parts.append("<caption>موانع و موضوعات باز طبق فایل وضعیت</caption>\n")
        parts.append("<thead><tr>")
        for heading in ("شناسه", "دلیل"):
            parts.append(f'<th scope="col">{esc(heading)}</th>')
        parts.append("</tr></thead>\n<tbody>\n")
        for item in blockers:
            parts.append("<tr>")
            parts.append(f'<td class="id"><code>{esc(item["id"])}</code></td>')
            parts.append(f"<td>{esc(item['reason'])}</td>")
            parts.append("</tr>\n")
        parts.append("</tbody>\n</table></div>\n")
    else:
        parts.append('<p class="muted">موانع بازی ثبت نشده است.</p>\n')
    parts.append("</section>\n")

    parts.append("</main>\n")
    parts.append('<footer class="site">\n')
    parts.append(
        f"<p>منبع: <code>{esc(state_label)}</code> — تولیدشده با "
        "<code>scripts/reports/generate_project_report.py</code>. "
        "این گزارش اسناد تاریخی، اسرار و دادهٔ مشتری را در بر نمی‌گیرد "
        "و جایگزین پذیرش مالک نیست.</p>\n"
    )
    parts.append("</footer>\n")
    parts.append("</body>\n</html>\n")
    return "".join(parts)


def read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline=None) as handle:
        return handle.read()


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        mode="wb", dir=str(path.parent), prefix=".status-report.", suffix=".tmp",
        delete=False,
    )
    tmp = Path(handle.name)
    try:
        with handle:
            handle.write(text.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        if tmp.exists():
            tmp.unlink()
        raise


def default_root() -> Path:
    return Path(__file__).resolve().parents[2]


def parse_args(argv) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render PROJECT_STATE.json as a self-contained RTL Persian HTML report."
    )
    parser.add_argument("--root", type=Path, default=default_root(), help="repository root")
    parser.add_argument("--state", default=DEFAULT_STATE, help="state path relative to root")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="output path relative to root")
    parser.add_argument(
        "--check", action="store_true",
        help="verify the existing output is fresh; write nothing",
    )
    return parser.parse_args(argv)


def run(argv) -> int:
    args = parse_args(argv)
    root = args.root
    if not isinstance(root, Path) or not root.is_dir():
        raise ReportError(f"--root must be an existing directory: {root}")
    state_path = resolve_inside(root, args.state, "--state")
    output_path = resolve_inside(root, args.output, "--output")
    if output_path.is_symlink():
        raise ReportError("--output must not be a symlink")
    state = load_state(state_path)
    document = render(state, args.state)
    if args.check:
        if not output_path.is_file():
            raise ReportError(f"missing report: {output_path}")
        if read_text(output_path) != document:
            raise ReportError(f"stale report: {output_path} does not match the state file")
        print(f"OK: {args.output} is up to date.")
        return 0
    write_atomic(output_path, document)
    print(f"Wrote {args.output} ({len(document.encode('utf-8'))} bytes).")
    return 0


def main(argv=None) -> int:
    try:
        return run(sys.argv[1:] if argv is None else argv)
    except ReportError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
