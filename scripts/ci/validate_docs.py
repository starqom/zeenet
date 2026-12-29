"""S00-T03: validate tracked JSON, canonical IDs, dependency DAGs and local Markdown links."""
import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt

REGISTER = "docs/ZeeNet-Decision-Register-v1.md"
STATE = "PROJECT_STATE.json"
CHECKLIST = "docs/slices/S00-Checklist.md"
DECISION_RE = re.compile(r"(?:(?:DEC|SCP|CR|IM|MI|BASE|TECH|OPEN|GATE)-[0-9]{3}|Q-[0-9]{2})")
TASK_RE = re.compile(r"S00-T[0-9]{2}")
STATUS = {"Todo", "Doing", "Review", "Blocked", "Accepted"}
MD = MarkdownIt("commonmark", {"html": True}).enable("table")


class DuplicateKey(ValueError):
    pass


def strict_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise DuplicateKey("duplicate JSON object key")
            result[key] = value
        return result

    def reject_constant(_value):
        raise ValueError("non-standard JSON constant")

    return json.loads(text, object_pairs_hook=pairs, parse_constant=reject_constant)


def duplicate_ids(ids, label, errors):
    for identifier, count in sorted(Counter(ids).items()):
        if count > 1:
            errors.append(f"{label}: duplicate ID {identifier}")


def table_rows(text, label, pattern, errors):
    """Read displayed cells of ID tables, ignoring code fences and the source directory."""
    header = []
    cells = []
    for token in MD.parse(text):
        if token.type == "table_open":
            header = []
        elif token.type == "tr_open":
            cells = []
        elif token.type == "inline":
            cells.append("".join(c.content for c in token.children
                                 if c.type in ("text", "code_inline")).strip())
        elif token.type == "tr_close":
            if not header:
                header = cells
            elif header != ["کد", "پوشه"] or label != REGISTER:
                if not pattern.fullmatch(cells[0]):
                    errors.append(f"{label}: invalid ID at row {cells[0]!r}")
                else:
                    yield cells


def check_checklist(text, rows, tasks, errors):
    items = {r["id"]: r for r in rows if isinstance(r, dict) and isinstance(r.get("id"), str)}
    ids = []
    for cells in table_rows(text, CHECKLIST, TASK_RE, errors):
        key = cells[0]
        ids.append(key)
        if key not in items:
            continue
        if len(cells) != 5:
            errors.append(f"{CHECKLIST}/{key}: expected five columns")
            continue
        task = items[key]
        if cells[4].partition("—")[0].strip() != task.get("status"):
            errors.append(f"{CHECKLIST}/{key}: status mismatch")
        deps = {"depends_on": [], "acceptance_depends_on": []}
        if cells[2] != "—":
            for value in cells[2].split(","):
                dep = value.strip()
                kind = "acceptance_depends_on" if dep.endswith(" برای پذیرش") else "depends_on"
                deps[kind].append("S00-" + dep.removesuffix(" برای پذیرش"))
        for kind, values in deps.items():
            expected = task.get(kind, [])
            if (not isinstance(expected, list) or not all(isinstance(x, str) for x in expected)
                    or sorted(values) != sorted(expected)):
                errors.append(f"{CHECKLIST}/{key}: {kind} dependency mismatch")
    duplicate_ids(ids, CHECKLIST, errors)
    if set(ids) != tasks:
        errors.append(f"{CHECKLIST}: task IDs differ from PROJECT_STATE")


def valid_evidence(item):
    evidence = item.get("evidence")
    if not isinstance(evidence, dict):
        return False
    review = evidence.get("independent_review")
    sha = evidence.get("commit")
    run = evidence.get("test_run")
    url = review.get("url") if isinstance(review, dict) else None
    screenshots = evidence.get("screenshots")
    ui = item["id"] in {"S00-T07", "S00-T08", "S00-T09", "S00-T10", "S00-T11", "S00-T17"}
    return (isinstance(sha, str) and re.fullmatch(r"[a-f0-9]{40}", sha)
            and isinstance(run, str) and re.fullmatch(r"https://github\.com/starqom/zeenet/actions/runs/[0-9]+", run, re.I)
            and isinstance(url, str) and re.fullmatch(r"https://github\.com/starqom/zeenet/pull/[0-9]+#(?:issuecomment-|pullrequestreview-)[0-9]+", url, re.I)
            and review.get("result") == "PASS" and review.get("sha") == sha
            and review.get("reviewer") in ("Codex", "OpenCode")
            and evidence.get("owner_acceptance") is True
            and (not ui or (isinstance(screenshots, list) and screenshots
                            and all(isinstance(x, str) and x.strip() for x in screenshots))))


def graph_check(items, label, pattern, errors):
    if not isinstance(items, list) or not items:
        errors.append(f"{label}: expected non-empty list")
        return set()
    ids = []
    graph = {}
    accepted = {item["id"] for item in items if isinstance(item, dict)
                and isinstance(item.get("id"), str) and item.get("status") == "Accepted"}
    for item in items:
        if not isinstance(item, dict):
            errors.append(f"{label}: expected object")
            continue
        identifier = item.get("id")
        if not isinstance(identifier, str) or not re.fullmatch(pattern, identifier):
            errors.append(f"{label}: invalid ID")
            continue
        ids.append(identifier)
        deps = []
        for field in ("depends_on", "acceptance_depends_on"):
            values = item.get(field, [] if field == "acceptance_depends_on" else None)
            if not isinstance(values, list) or any(not isinstance(x, str) for x in values):
                errors.append(f"{label}/{identifier}: invalid {field}")
            else:
                deps.extend(values)
        if identifier in accepted:
            for dep in set(deps) - accepted:
                errors.append(f"{label}/{identifier}: unaccepted dependency {dep}")
            if label == "s00_tasks" and not valid_evidence(item):
                errors.append(f"{label}/{identifier}: invalid acceptance evidence")
        if len(set(deps)) != len(deps):
            errors.append(f"{label}/{identifier}: duplicate dependency")
        if item.get("status") not in STATUS:
            errors.append(f"{label}/{identifier}: invalid status")
        graph[identifier] = deps
    duplicate_ids(ids, label, errors)
    for identifier, deps in graph.items():
        for dep in deps:
            if dep not in graph:
                errors.append(f"{label}/{identifier}: unknown dependency {dep}")
    active, done = set(), set()

    def visit(identifier, path):
        if identifier in active:
            errors.append(f"{label}: dependency cycle {' -> '.join(path + [identifier])}")
            return
        if identifier in done or identifier not in graph:
            return
        active.add(identifier)
        for dep in graph[identifier]:
            visit(dep, path + [identifier])
        active.remove(identifier)
        done.add(identifier)

    for identifier in graph:
        visit(identifier, [])
    return set(ids)


def slug(text):
    text = text.lower()
    return "".join("-" if c.isspace() else c for c in text
                   if c.isspace() or c in "_-" or unicodedata.category(c)[0] in "LNM")


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.anchors = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        for attr in ("id", "name"):
            if attr in values and values[attr]:
                self.anchors.add(values[attr])
        if tag in ("a", "img"):
            target = values.get("href" if tag == "a" else "src")
            if target:
                self.links.append(target)


def markdown_info(text):
    parser = Links()
    parser.feed(MD.render(text))
    used = set()
    tokens = MD.parse(text)
    for i, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        inline = tokens[i + 1]
        heading = "".join(c.content for c in (inline.children or [])
                          if c.type in ("text", "code_inline", "image"))
        base = slug(heading)
        anchor = base
        suffix = 1
        while anchor in used:
            anchor = f"{base}-{suffix}"
            suffix += 1
        used.add(anchor)
    return parser.links, parser.anchors | used


def check_links(markdown, paths, errors):
    infos = {path: markdown_info(text) for path, text in markdown.items()}
    for source, (links, _) in infos.items():
        for href in links:
            try:
                url = urlsplit(href)
            except ValueError:
                errors.append(f"{source}: malformed link")
                continue
            if url.scheme or url.netloc or href.startswith("//"):
                continue
            raw_path = unquote(url.path)
            if raw_path:
                joined = raw_path.lstrip("/") if raw_path.startswith("/") else posixpath.join(posixpath.dirname(source), raw_path)
                target = posixpath.normpath(joined)
            else:
                target = source
            if target == ".." or target.startswith("../"):
                errors.append(f"{source}: link escapes repository")
                continue
            if target not in paths:
                if target == "." or any(p.startswith(target.rstrip("/") + "/") for p in paths):
                    continue
                errors.append(f"{source}: missing internal target {target}")
                continue
            if url.fragment and target in infos:
                fragment = unquote(url.fragment)
                if fragment not in infos[target][1]:
                    errors.append(f"{source}: missing internal anchor {target}#{fragment}")


def validate(root, paths):
    errors = []
    json_docs = {}
    markdown = {}
    for path in sorted(paths):
        suffix = PurePosixPath(path).suffix.lower()
        if suffix not in (".json", ".md"):
            continue
        try:
            file = root / path
            if file.is_symlink() or not file.resolve().is_relative_to(root.resolve()):
                errors.append(f"{path}: unsafe file path")
                continue
            content = file.read_text(encoding="utf-8")
            if suffix == ".json":
                json_docs[path] = strict_json(content)
            else:
                markdown[path] = content
        except json.JSONDecodeError as exc:
            errors.append(f"{path}: invalid JSON at line {exc.lineno}, column {exc.colno}")
        except (OSError, UnicodeError, ValueError) as exc:
            errors.append(f"{path}: invalid input ({type(exc).__name__})")
    if REGISTER not in markdown:
        errors.append(f"{REGISTER}: required document missing")
    else:
        ids = [row[0] for row in table_rows(markdown[REGISTER], REGISTER, DECISION_RE, errors)]
        if not ids:
            errors.append(f"{REGISTER}: no decision IDs")
        duplicate_ids(ids, REGISTER, errors)

    state = json_docs.get(STATE)
    if not isinstance(state, dict):
        errors.append(f"{STATE}: required JSON object missing or invalid")
    else:
        slices = graph_check(state.get("slices"), "slices", r"S\d{2}(?:-[A-Z])?", errors)
        tasks = graph_check(state.get("s00_tasks"), "s00_tasks", TASK_RE, errors)
        if state.get("current_slice") not in slices or state.get("current_task") not in tasks:
            errors.append(f"{STATE}: unknown current slice/task")
        if CHECKLIST not in markdown:
            errors.append(f"{CHECKLIST}: required document missing")
        elif isinstance(state.get("s00_tasks"), list):
            check_checklist(markdown[CHECKLIST], state["s00_tasks"], tasks, errors)
        rows = state.get("s00_tasks")
        progress = state.get("progress")
        if isinstance(rows, list) and all(isinstance(row, dict) for row in rows):
            accepted = sum(row.get("status") == "Accepted" for row in rows)
            if not isinstance(progress, dict) or progress.get("accepted") != accepted or progress.get("total") != len(rows):
                errors.append(f"{STATE}: incorrect S00 progress counts")
            elif rows and progress.get("percent") != round(100 * accepted / len(rows), 2):
                errors.append(f"{STATE}: incorrect S00 progress percentage")

    check_links(markdown, paths, errors)
    print(f"Checked {len(paths)} tracked files, {len(json_docs)} valid JSON files, {len(markdown)} Markdown files.")
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path.cwd())
    args = ap.parse_args()
    root = args.root.resolve()
    output = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
    paths = {p.decode("utf-8") for p in output.split(b"\0") if p}
    errors = validate(root, paths)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    print(f"{len(errors)} validation error(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
