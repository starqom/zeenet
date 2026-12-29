"""S00-T03: validate tracked JSON, approved baseline, dependency DAGs, execution gates and links."""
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

BASELINE = "scripts/ci/approved_baseline.json"
REGISTER = "docs/ZeeNet-Decision-Register-v1.md"
STATE = "PROJECT_STATE.json"
CHECKLIST = "docs/slices/S00-Checklist.md"
DECISION_RE = re.compile(r"(?:(?:DEC|SCP|CR|IM|MI|BASE|TECH|OPEN|GATE)-[0-9]{3}|Q-[0-9]{2})")
TASK_RE = re.compile(r"S00-T[0-9]{2}")
SLICE_RE = re.compile(r"S\d{2}(?:-[A-Z])?")
SHA_RE = re.compile(r"[a-f0-9]{40}")
TEST_RUN_RE = re.compile(r"https://github\.com/starqom/zeenet/actions/runs/[0-9]+", re.I)
REVIEW_URL_RE = re.compile(
    r"https://github\.com/starqom/zeenet/pull/[0-9]+#(?:issuecomment-|pullrequestreview-)[0-9]+",
    re.I,
)
ROW_ID_RE = re.compile(
    r"^\s*(?:[-*+]\s+)?(?:\*\*|__|`)?"
    r"(?:(?:DEC|SCP|CR|IM|MI|BASE|TECH|OPEN|GATE)-[0-9]{3}|Q-[0-9]{2})"
    r"(?:`|\*\*|__)?(?:\b|$)"
)
STATUS = {"Todo", "Doing", "Review", "Blocked", "Accepted"}
STARTED_STATUSES = {"Doing", "Review", "Accepted"}
UI_TASKS = {"S00-T07", "S00-T08", "S00-T09", "S00-T10", "S00-T11", "S00-T17"}
GOVERNING_DECISIONS = ("DEC-069", "DEC-070", "DEC-071")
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


def inline_text(token):
    return "".join(
        child.content for child in (token.children or [])
        if child.type in ("text", "code_inline")
    ).strip()


def parse_tables(text):
    """Return Markdown tables with parsed cells and any fenced/indented code line ranges."""
    tables = []
    code_lines = set()
    current = None
    row_cells = None
    row_line = None
    for token in MD.parse(text):
        if token.type in ("fence", "code_block") and token.map:
            code_lines.update(range(token.map[0], token.map[1]))
        elif token.type == "table_open":
            current = {
                "start": token.map[0] if token.map else 0,
                "end": token.map[1] if token.map else 0,
                "rows": [],
            }
        elif token.type == "tr_open" and current is not None:
            row_cells = []
            row_line = token.map[0] if token.map else None
        elif token.type == "inline" and current is not None and row_cells is not None:
            row_cells.append(inline_text(token))
        elif token.type == "tr_close" and current is not None and row_cells is not None:
            current["rows"].append({"line": row_line, "cells": row_cells})
            row_cells = None
        elif token.type == "table_close":
            if current is not None:
                tables.append(current)
            current = None
    return tables, code_lines


def split_raw_row(line):
    stripped = line.strip()
    if not stripped or "|" not in stripped:
        return None
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|") and not stripped.endswith("\\|"):
        stripped = stripped[:-1]
    cells = []
    buffer = []
    escaped = False
    in_code = False
    for character in stripped:
        if escaped:
            buffer.append(character)
            escaped = False
        elif character == "\\":
            buffer.append(character)
            escaped = True
        elif character == "`":
            in_code = not in_code
            buffer.append(character)
        elif character == "|" and not in_code:
            cells.append("".join(buffer).strip())
            buffer = []
        else:
            buffer.append(character)
    cells.append("".join(buffer).strip())
    return cells


def check_table_structure(text, table, label, errors):
    lines = text.splitlines()
    rows = table["rows"]
    if not rows:
        errors.append(f"{label}: table has no header row")
        return
    header = rows[0]
    header_cells = header["cells"]
    expected_columns = len(header_cells)
    header_line = header["line"]
    if header_line is None or header_line >= len(lines):
        errors.append(f"{label}: table header line is missing")
    else:
        raw_header = split_raw_row(lines[header_line])
        if raw_header is None or len(raw_header) != expected_columns:
            errors.append(
                f"{label}: line {header_line + 1}: incomplete table header row"
            )
        separator_line = header_line + 1
        if separator_line >= len(lines):
            errors.append(f"{label}: line {separator_line + 1}: missing table separator")
        else:
            raw_separator = split_raw_row(lines[separator_line])
            if raw_separator is None or len(raw_separator) != expected_columns:
                errors.append(
                    f"{label}: line {separator_line + 1}: invalid table separator"
                )
            elif any(not re.fullmatch(r":?-{3,}:?", cell) for cell in raw_separator):
                errors.append(
                    f"{label}: line {separator_line + 1}: invalid table separator"
                )
    for row in rows[1:]:
        line_no = row["line"]
        raw = None
        if line_no is not None and line_no < len(lines):
            raw = split_raw_row(lines[line_no])
        if raw is None or len(raw) != expected_columns:
            got = len(raw) if raw is not None else 0
            errors.append(
                f"{label}: line {(line_no or 0) + 1}: incomplete table row "
                f"({got} columns, expected {expected_columns})"
            )
        if len(row["cells"]) != expected_columns:
            errors.append(
                f"{label}: line {(line_no or 0) + 1}: incomplete table row"
            )


def scan_untabled_lines(text, label, code_lines, tables, errors):
    table_lines = set()
    for table in tables:
        table_lines.update(range(table["start"], table["end"]))
    for index, line in enumerate(text.splitlines()):
        if index in code_lines or index in table_lines:
            continue
        stripped = line.strip()
        if not stripped:
            continue
        suspicious = False
        if "|" in stripped:
            if stripped.startswith("|") or stripped.endswith("|"):
                suspicious = True
            elif DECISION_RE.search(stripped) or TASK_RE.search(stripped):
                suspicious = True
        if not suspicious and ROW_ID_RE.match(stripped):
            suspicious = True
        if suspicious:
            errors.append(
                f"{label}: line {index + 1}: table row or separator is outside valid table structure"
            )


def is_decision_header(header):
    return (
        len(header) == 5
        and header[0] == "شناسه"
        and header[1] == "متن کوتاه"
        and header[2] == "وضعیت"
        and header[3] == "منبع"
        and header[4] in ("جایگزین/تکمیل", "جایگزین")
    )


def is_checklist_header(header):
    return (
        len(header) == 5
        and header[0] == "شناسه"
        and header[1] == "وظیفه"
        and header[2] == "وابستگی"
        and header[3].startswith("معیار")
        and header[4] == "وضعیت"
    )


def validate_register(text, baseline, errors):
    tables, code_lines = parse_tables(text)
    ids = []
    decision_tables = 0
    for table in tables:
        if not table["rows"]:
            errors.append(f"{REGISTER}: table has no header row")
            continue
        header = table["rows"][0]["cells"]
        if header == ["کد", "پوشه"]:
            check_table_structure(text, table, REGISTER, errors)
            for row in table["rows"][1:]:
                cells = row["cells"]
                if len(cells) != 2 or any(not cell.strip() for cell in cells):
                    errors.append(
                        f"{REGISTER}: line {(row['line'] or 0) + 1}: "
                        "incomplete mapping table row"
                    )
        elif is_decision_header(header):
            decision_tables += 1
            check_table_structure(text, table, REGISTER, errors)
            for row in table["rows"][1:]:
                cells = list(row["cells"])
                if len(cells) < 5:
                    cells.extend([""] * (5 - len(cells)))
                for index in range(5):
                    if not cells[index].strip():
                        errors.append(
                            f"{REGISTER}: line {(row['line'] or 0) + 1}: "
                            f"empty required column {header[index]}"
                        )
                identifier = cells[0].strip()
                if not DECISION_RE.fullmatch(identifier):
                    errors.append(
                        f"{REGISTER}: line {(row['line'] or 0) + 1}: "
                        f"invalid ID {identifier!r}"
                    )
                else:
                    ids.append(identifier)
        else:
            errors.append(
                f"{REGISTER}: missing required column or invalid table header: {header}"
            )
            check_table_structure(text, table, REGISTER, errors)
    scan_untabled_lines(text, REGISTER, code_lines, tables, errors)
    if decision_tables == 0 or not ids:
        errors.append(f"{REGISTER}: no decision IDs")
    duplicate_ids(ids, REGISTER, errors)
    if baseline:
        expected = set(baseline["decision_ids"])
        actual = set(ids)
        governing = set(
            baseline.get("owner_reference", {}).get("governing_decisions", [])
        ) | set(GOVERNING_DECISIONS)
        for missing in sorted(expected - actual):
            if missing in governing:
                errors.append(f"{REGISTER}: missing required decision {missing}")
            else:
                errors.append(f"{REGISTER}: missing approved decision ID {missing}")
        for extra in sorted(actual - expected):
            errors.append(
                f"{REGISTER}: unexpected decision ID {extra} not in approved baseline"
            )


def parse_checklist_dependencies(cell, key, errors):
    deps = {"depends_on": [], "acceptance_depends_on": []}
    if cell.strip() == "—":
        return deps
    for raw in re.split(r"[,،]", cell):
        value = raw.strip()
        if not value:
            errors.append(f"{CHECKLIST}/{key}: empty dependency entry")
            continue
        kind = (
            "acceptance_depends_on"
            if value.endswith(" برای پذیرش")
            else "depends_on"
        )
        base = value.removesuffix(" برای پذیرش").strip()
        if not re.fullmatch(r"T[0-9]{2}", base):
            errors.append(f"{CHECKLIST}/{key}: invalid dependency {value!r}")
            continue
        deps[kind].append("S00-" + base)
    return deps


def check_checklist(text, state_task_records, state_task_ids, baseline, errors):
    tables, code_lines = parse_tables(text)
    ids = []
    checklist_tables = 0
    for table in tables:
        if not table["rows"]:
            errors.append(f"{CHECKLIST}: table has no header row")
            continue
        header = table["rows"][0]["cells"]
        if not is_checklist_header(header):
            errors.append(
                f"{CHECKLIST}: missing required column or invalid table header: {header}"
            )
            check_table_structure(text, table, CHECKLIST, errors)
            continue
        checklist_tables += 1
        check_table_structure(text, table, CHECKLIST, errors)
        for row in table["rows"][1:]:
            cells = list(row["cells"])
            if len(cells) < 5:
                cells.extend([""] * (5 - len(cells)))
            for index in range(5):
                if not cells[index].strip():
                    errors.append(
                        f"{CHECKLIST}: line {(row['line'] or 0) + 1}: "
                        f"empty required column {header[index]}"
                    )
            key = cells[0].strip()
            if not TASK_RE.fullmatch(key):
                errors.append(
                    f"{CHECKLIST}: line {(row['line'] or 0) + 1}: invalid ID {key!r}"
                )
                continue
            ids.append(key)
            record = state_task_records.get(key)
            if record is None:
                continue
            task = record["item"]
            if cells[4].partition("—")[0].strip() != task.get("status"):
                errors.append(f"{CHECKLIST}/{key}: status mismatch")
            deps = parse_checklist_dependencies(cells[2], key, errors)
            for kind, values in deps.items():
                expected = task.get(
                    kind, [] if kind == "acceptance_depends_on" else None
                )
                if (
                    not isinstance(expected, list)
                    or not all(isinstance(item, str) for item in expected)
                    or sorted(values) != sorted(expected)
                ):
                    errors.append(f"{CHECKLIST}/{key}: {kind} dependency mismatch")
                if baseline:
                    approved = (
                        baseline.get("s00_tasks", {})
                        .get("dependencies", {})
                        .get(key, {})
                        .get(kind, [])
                    )
                    if sorted(values) != sorted(approved):
                        errors.append(
                            f"{CHECKLIST}/{key}: {kind} dependency differs from approved baseline"
                        )
    scan_untabled_lines(text, CHECKLIST, code_lines, tables, errors)
    if checklist_tables == 0 or not ids:
        errors.append(f"{CHECKLIST}: no task rows")
    duplicate_ids(ids, CHECKLIST, errors)
    if set(ids) != state_task_ids:
        errors.append(f"{CHECKLIST}: task IDs differ from PROJECT_STATE")
    if baseline:
        expected = set(baseline["s00_tasks"]["ids"])
        actual = set(ids)
        for missing in sorted(expected - actual):
            errors.append(f"{CHECKLIST}: missing approved task {missing}")
        for extra in sorted(actual - expected):
            errors.append(f"{CHECKLIST}: unexpected task {extra} not in approved baseline")


def valid_evidence_fields(evidence, screenshots_required=False):
    if not isinstance(evidence, dict):
        return False
    review = evidence.get("independent_review")
    sha = evidence.get("commit")
    run = evidence.get("test_run")
    screenshots = evidence.get("screenshots")
    if not (isinstance(sha, str) and SHA_RE.fullmatch(sha)):
        return False
    if not (isinstance(run, str) and TEST_RUN_RE.fullmatch(run)):
        return False
    if not isinstance(review, dict):
        return False
    url = review.get("url")
    if not (isinstance(url, str) and REVIEW_URL_RE.fullmatch(url)):
        return False
    if review.get("result") != "PASS" or review.get("sha") != sha:
        return False
    if review.get("reviewer") not in ("Codex", "OpenCode"):
        return False
    if evidence.get("owner_acceptance") is not True:
        return False
    if screenshots_required and not (
        isinstance(screenshots, list)
        and screenshots
        and all(isinstance(item, str) and item.strip() for item in screenshots)
    ):
        return False
    return True


def valid_evidence(item):
    return valid_evidence_fields(
        item.get("evidence"), item.get("id") in UI_TASKS
    )


def valid_slice_acceptance(item):
    return valid_evidence_fields(item.get("evidence"), False)


def has_execution_evidence(item):
    evidence = item.get("evidence")
    if not isinstance(evidence, dict):
        return False
    sha = evidence.get("commit")
    run = evidence.get("test_run")
    return (
        (isinstance(sha, str) and bool(SHA_RE.fullmatch(sha)))
        or (isinstance(run, str) and bool(TEST_RUN_RE.fullmatch(run)))
    )


def validate_items(items, label, pattern, errors, is_task=False):
    if not isinstance(items, list) or not items:
        errors.append(f"{label}: expected non-empty list")
        return [], {}, set()
    ids = []
    records = {}
    for item in items:
        if not isinstance(item, dict):
            errors.append(f"{label}: expected object")
            continue
        identifier = item.get("id")
        if not isinstance(identifier, str) or not pattern.fullmatch(identifier):
            errors.append(f"{label}: invalid ID")
            continue
        ids.append(identifier)
        if identifier in records:
            continue
        fields = {}
        for field in ("depends_on", "acceptance_depends_on"):
            values = item.get(field, [] if field == "acceptance_depends_on" else None)
            if not isinstance(values, list) or any(
                not isinstance(value, str) for value in values
            ):
                errors.append(f"{label}/{identifier}: invalid {field}")
                values = []
            elif len(set(values)) != len(values):
                errors.append(f"{label}/{identifier}: duplicate dependency")
            fields[field] = values
        if item.get("status") not in STATUS:
            errors.append(f"{label}/{identifier}: invalid status")
        records[identifier] = {"item": item, "fields": fields}
    duplicate_ids(ids, label, errors)
    for identifier, record in records.items():
        for field in ("depends_on", "acceptance_depends_on"):
            for dep in record["fields"][field]:
                if dep not in records:
                    errors.append(f"{label}/{identifier}: unknown dependency {dep}")
    graph = {
        identifier: record["fields"]["depends_on"] + record["fields"]["acceptance_depends_on"]
        for identifier, record in records.items()
    }
    active = set()
    done = set()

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
    accepted = {
        identifier
        for identifier, record in records.items()
        if record["item"].get("status") == "Accepted"
    }
    for identifier in sorted(accepted):
        record = records[identifier]
        deps = set(record["fields"]["depends_on"] + record["fields"]["acceptance_depends_on"])
        for dep in sorted(deps - accepted):
            errors.append(f"{label}/{identifier}: unaccepted dependency {dep}")
        if is_task and not valid_evidence(record["item"]):
            errors.append(f"{label}/{identifier}: invalid acceptance evidence")
    return ids, records, accepted


def validate_baseline(baseline, errors):
    start_errors = len(errors)
    label = BASELINE
    if not isinstance(baseline, dict):
        errors.append(f"{label}: required approved baseline JSON object missing or invalid")
        return False
    if baseline.get("schema_version") != 1:
        errors.append(f"{label}: unsupported schema_version")
    if not isinstance(baseline.get("baseline_version"), str) or not baseline["baseline_version"].strip():
        errors.append(f"{label}: missing baseline_version")
    owner = baseline.get("owner_reference")
    if not isinstance(owner, dict):
        errors.append(f"{label}: missing owner_reference")
    else:
        if owner.get("decision_register") != REGISTER:
            errors.append(f"{label}: decision_register reference mismatch")
        if not isinstance(owner.get("revision"), str) or not owner["revision"].strip():
            errors.append(f"{label}: missing owner_reference revision")
        sha = owner.get("source_commit")
        if not (isinstance(sha, str) and SHA_RE.fullmatch(sha)):
            errors.append(f"{label}: invalid owner_reference source_commit")
        governing = owner.get("governing_decisions")
        if not isinstance(governing, list) or not set(GOVERNING_DECISIONS) <= set(governing):
            errors.append(f"{label}: governing_decisions must include DEC-069, DEC-070 and DEC-071")
    decision_ids = baseline.get("decision_ids")
    if not isinstance(decision_ids, list) or not decision_ids:
        errors.append(f"{label}: missing decision_ids")
    else:
        if any(not isinstance(item, str) or not DECISION_RE.fullmatch(item) for item in decision_ids):
            errors.append(f"{label}: invalid decision ID in baseline")
        duplicate_ids(decision_ids, label, errors)
        if baseline.get("decision_count") != len(decision_ids):
            errors.append(f"{label}: decision_count does not match decision_ids")
        if not set(GOVERNING_DECISIONS) <= set(decision_ids):
            errors.append(f"{label}: decision_ids must include DEC-069, DEC-070 and DEC-071")
    slice_ids = []
    slices = baseline.get("slices")
    if not isinstance(slices, dict):
        errors.append(f"{label}: missing slices")
    else:
        slice_ids = slices.get("ids")
        if not isinstance(slice_ids, list) or not slice_ids:
            errors.append(f"{label}: missing slice ids")
            slice_ids = []
        else:
            if any(not isinstance(item, str) or not SLICE_RE.fullmatch(item) for item in slice_ids):
                errors.append(f"{label}: invalid slice ID in baseline")
            duplicate_ids(slice_ids, label, errors)
            if slices.get("count") != len(slice_ids):
                errors.append(f"{label}: slice count does not match slice ids")
        deps = slices.get("dependencies")
        if not isinstance(deps, dict) or set(deps) != set(slice_ids):
            errors.append(f"{label}: slice dependencies must match slice ids")
        else:
            for sid, values in deps.items():
                if (
                    not isinstance(values, list)
                    or any(not isinstance(item, str) for item in values)
                    or len(set(values)) != len(values)
                    or any(item not in slice_ids for item in values)
                ):
                    errors.append(f"{label}: invalid baseline slice dependencies for {sid}")
    task_ids = []
    tasks = baseline.get("s00_tasks")
    if not isinstance(tasks, dict):
        errors.append(f"{label}: missing s00_tasks")
    else:
        task_ids = tasks.get("ids")
        if not isinstance(task_ids, list) or not task_ids:
            errors.append(f"{label}: missing s00 task ids")
            task_ids = []
        else:
            if any(not isinstance(item, str) or not TASK_RE.fullmatch(item) for item in task_ids):
                errors.append(f"{label}: invalid S00 task ID in baseline")
            duplicate_ids(task_ids, label, errors)
            if tasks.get("required_count") != len(task_ids):
                errors.append(f"{label}: required_s00_task_count does not match task ids")
            if tasks.get("progress_denominator") != tasks.get("required_count"):
                errors.append(f"{label}: progress_denominator differs from required task count")
        deps = tasks.get("dependencies")
        if not isinstance(deps, dict) or set(deps) != set(task_ids):
            errors.append(f"{label}: s00 task dependencies must match task ids")
        else:
            for tid, spec in deps.items():
                if not isinstance(spec, dict):
                    errors.append(f"{label}: invalid baseline task dependency spec for {tid}")
                    continue
                for field in ("depends_on", "acceptance_depends_on"):
                    values = spec.get(field)
                    if (
                        not isinstance(values, list)
                        or any(not isinstance(item, str) for item in values)
                        or len(set(values)) != len(values)
                        or any(item not in task_ids for item in values)
                    ):
                        errors.append(f"{label}: invalid baseline {field} for {tid}")
    scope = baseline.get("execution_scope")
    if not isinstance(scope, dict):
        errors.append(f"{label}: missing execution_scope")
    else:
        if scope.get("authorized_slice") not in slice_ids:
            errors.append(f"{label}: authorized_slice is not an approved slice")
        if not isinstance(scope.get("authorized_category"), str) or not scope["authorized_category"].strip():
            errors.append(f"{label}: missing authorized_category")
        authorized_tasks = scope.get("authorized_tasks")
        if (
            not isinstance(authorized_tasks, list)
            or not authorized_tasks
            or any(not isinstance(item, str) or item not in task_ids for item in authorized_tasks)
            or len(set(authorized_tasks)) != len(authorized_tasks)
        ):
            errors.append(f"{label}: invalid authorized_tasks")
        else:
            categories = baseline.get("task_categories")
            if not isinstance(categories, dict):
                errors.append(f"{label}: missing task_categories")
            else:
                for tid in authorized_tasks:
                    if categories.get(tid) != scope.get("authorized_category"):
                        errors.append(
                            f"{label}: authorized task {tid} is not in authorized_category"
                        )
        if scope.get("other_tasks_authorized") is not False:
            errors.append(f"{label}: other_tasks_authorized must be false")
        if scope.get("merge_authorized") is not False:
            errors.append(f"{label}: merge_authorized must be false")
    # Historical acceptances are pinned records, not a way to authorize new work.
    historical = baseline.get("historical_acceptances", {})
    if not isinstance(historical, dict):
        errors.append(f"{label}: invalid historical_acceptances")
    else:
        for tid, item in historical.items():
            if (tid not in task_ids or not isinstance(item, dict)
                    or item.get("id") != tid or item.get("status") != "Accepted"
                    or not valid_evidence(item)):
                errors.append(f"{label}: invalid historical acceptance {tid}")
            if (isinstance(scope, dict) and isinstance(scope.get("authorized_tasks"), list)
                    and tid in scope["authorized_tasks"]):
                errors.append(f"{label}: historical acceptance {tid} overlaps active scope")
    if isinstance(scope, dict) and "planned_tasks" in scope:
        planned = scope["planned_tasks"]
        active_tasks = scope.get("authorized_tasks")
        if (not isinstance(planned, list) or not planned
                or any(not isinstance(tid, str) or tid not in task_ids for tid in planned)
                or len(set(planned)) != len(planned)
                or not isinstance(active_tasks, list) or len(active_tasks) != 1
                or any(not isinstance(tid, str) for tid in active_tasks)
                or not set(active_tasks) <= set(planned)):
            errors.append(f"{label}: invalid staged execution plan")
    references = baseline.get("references")
    if not isinstance(references, dict) or any(
        not isinstance(references.get(key), str) or not references[key].strip()
        for key in GOVERNING_DECISIONS
    ):
        errors.append(f"{label}: references must cite DEC-069, DEC-070 and DEC-071")
    if not isinstance(baseline.get("limitations"), str) or not baseline["limitations"].strip():
        errors.append(f"{label}: missing documented limitations")
    return len(errors) == start_errors


def compare_state_to_baseline(slice_ids, slice_records, task_ids, task_records, baseline, errors):
    expected_slice_ids = set(baseline["slices"]["ids"])
    for missing in sorted(expected_slice_ids - set(slice_ids)):
        errors.append(f"slices: missing approved slice {missing}")
    for extra in sorted(set(slice_ids) - expected_slice_ids):
        errors.append(f"slices: unexpected slice {extra} not in approved baseline")
    for sid, expected_deps in baseline["slices"]["dependencies"].items():
        record = slice_records.get(sid)
        if record is None:
            continue
        actual = record["fields"].get("depends_on", [])
        if sorted(actual) != sorted(expected_deps):
            errors.append(f"slices/{sid}: depends_on differs from approved baseline")
    expected_task_ids = set(baseline["s00_tasks"]["ids"])
    for missing in sorted(expected_task_ids - set(task_ids)):
        errors.append(f"s00_tasks: missing approved task {missing}")
    for extra in sorted(set(task_ids) - expected_task_ids):
        errors.append(f"s00_tasks: unexpected task {extra} not in approved baseline")
    for tid, spec in baseline["s00_tasks"]["dependencies"].items():
        record = task_records.get(tid)
        if record is None:
            continue
        for field in ("depends_on", "acceptance_depends_on"):
            actual = record["fields"].get(field, [])
            expected = spec.get(field, [])
            if sorted(actual) != sorted(expected):
                errors.append(
                    f"s00_tasks/{tid}: {field} differs from approved baseline"
                )


def check_state_scope(state, baseline, errors):
    scope = state.get("execution_scope")
    if not isinstance(scope, dict):
        errors.append(f"{STATE}: execution_scope missing or invalid")
        return
    approved = baseline["execution_scope"]
    if scope.get("authorized_slice") != approved["authorized_slice"]:
        errors.append(f"{STATE}: authorized_slice differs from approved baseline")
    authorized_tasks = scope.get("authorized_tasks")
    if not isinstance(authorized_tasks, list) or any(
        not isinstance(item, str) for item in authorized_tasks
    ):
        errors.append(f"{STATE}: invalid authorized_tasks")
    elif sorted(authorized_tasks) != sorted(approved["authorized_tasks"]):
        errors.append(f"{STATE}: authorized_tasks differs from approved baseline")
    if "authorized_category" in scope and scope.get("authorized_category") != approved["authorized_category"]:
        errors.append(f"{STATE}: authorized_category differs from approved baseline")
    if "planned_tasks" in approved:
        if scope.get("planned_tasks") != approved["planned_tasks"]:
            errors.append(f"{STATE}: planned_tasks differs from approved baseline")
        if scope.get("authorized_category") != approved["authorized_category"]:
            errors.append(f"{STATE}: staged scope must declare the approved category")
    for field in ("other_tasks_authorized", "merge_authorized"):
        if scope.get(field) is not approved.get(field):
            errors.append(f"{STATE}: {field} differs from approved baseline")


def check_execution_rules(slice_records, task_records, baseline, errors):
    scope = baseline["execution_scope"]
    authorized_tasks = set(scope["authorized_tasks"])
    authorized_category = scope["authorized_category"]
    categories = baseline.get("task_categories", {})
    historical = baseline.get("historical_acceptances", {})
    for tid, snapshot in historical.items():
        record = task_records.get(tid)
        if record is None or record["item"] != snapshot:
            errors.append(f"s00_tasks/{tid}: historical acceptance changed")
    for task_id, record in task_records.items():
        item = record["item"]
        status = item.get("status")
        if status not in STARTED_STATUSES:
            continue
        if task_id in historical and item == historical[task_id]:
            # Full acceptance and dependencies are still validated by validate_items.
            continue
        category = categories.get(task_id)
        if task_id not in authorized_tasks or category != authorized_category:
            errors.append(
                f"s00_tasks/{task_id}: execution is not authorized by owner "
                f"(approved scope {sorted(authorized_tasks)})"
            )
        for dep in item.get("depends_on") or []:
            dep_record = task_records.get(dep)
            if dep_record is None:
                continue
            dep_item = dep_record["item"]
            dep_status = dep_item.get("status")
            if dep_status == "Accepted" and dep in historical and dep_item == historical[dep]:
                continue
            if dep_status in ("Accepted", "Review"):
                dep_category = categories.get(dep)
                if (
                    dep not in authorized_tasks
                    or dep_category is None
                    or dep_category != category
                    or dep_category != authorized_category
                ):
                    errors.append(
                        f"s00_tasks/{task_id}: prerequisite {dep} in {dep_status} is "
                        "outside the approved category or authorized scope"
                    )
                if not has_execution_evidence(dep_item):
                    errors.append(
                        f"s00_tasks/{task_id}: prerequisite {dep} in {dep_status} "
                        "lacks execution completion evidence"
                    )
            else:
                errors.append(
                    f"s00_tasks/{task_id}: prerequisite {dep} status "
                    f"{dep_status!r} does not permit start"
                )
    authorized_slice = scope["authorized_slice"]
    for slice_id, record in slice_records.items():
        status = record["item"].get("status")
        if status in STARTED_STATUSES and slice_id != authorized_slice:
            errors.append(
                f"slices/{slice_id}: execution or acceptance is not authorized by owner "
                f"(only {authorized_slice} is in scope)"
            )


def check_slice_acceptance(slice_records, task_records, progress, baseline, errors):
    for slice_id, record in slice_records.items():
        item = record["item"]
        if item.get("status") != "Accepted":
            continue
        if not valid_slice_acceptance(item):
            errors.append(f"slices/{slice_id}: invalid slice acceptance evidence")
            evidence = item.get("evidence")
            if not isinstance(evidence, dict) or evidence.get("owner_acceptance") is not True:
                errors.append(
                    f"slices/{slice_id}: explicit owner acceptance is required"
                )
        if slice_id == "S00":
            required_ids = list(baseline["s00_tasks"]["ids"])
            required_count = baseline["s00_tasks"]["required_count"]
            if len(task_records) != required_count or set(task_records) != set(required_ids):
                errors.append(
                    f"slices/S00: acceptance requires all {required_count} approved S00 tasks"
                )
            elif any(
                record["item"].get("status") != "Accepted"
                for record in task_records.values()
            ):
                errors.append(
                    "slices/S00: acceptance requires every approved S00 task to be Accepted"
                )
            if "S00-T18" in required_ids:
                t18 = task_records.get("S00-T18")
                if t18 is None or t18["item"].get("status") != "Accepted":
                    errors.append("slices/S00: T18 must be Accepted")
            if not (
                isinstance(progress, dict)
                and progress.get("accepted") == required_count
                and progress.get("total") == required_count
                and progress.get("percent") == 100
            ):
                errors.append("slices/S00: acceptance requires 100% S00 progress")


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
    baseline = json_docs.get(BASELINE)
    if baseline is None:
        errors.append(f"{BASELINE}: required approved baseline missing")
        baseline_ok = False
    else:
        baseline_ok = validate_baseline(baseline, errors)
    if REGISTER not in markdown:
        errors.append(f"{REGISTER}: required document missing")
    else:
        validate_register(markdown[REGISTER], baseline if baseline_ok else None, errors)

    state = json_docs.get(STATE)
    if not isinstance(state, dict):
        errors.append(f"{STATE}: required JSON object missing or invalid")
    else:
        slice_ids, slice_records, _ = validate_items(
            state.get("slices"), "slices", SLICE_RE, errors
        )
        task_ids, task_records, _ = validate_items(
            state.get("s00_tasks"), "s00_tasks", TASK_RE, errors, is_task=True
        )
        if state.get("current_slice") not in slice_ids or state.get("current_task") not in task_ids:
            errors.append(f"{STATE}: unknown current slice/task")
        if baseline_ok:
            compare_state_to_baseline(
                slice_ids, slice_records, task_ids, task_records, baseline, errors
            )
            check_state_scope(state, baseline, errors)
            check_execution_rules(slice_records, task_records, baseline, errors)
            check_slice_acceptance(
                slice_records, task_records, state.get("progress"), baseline, errors
            )
        if CHECKLIST not in markdown:
            errors.append(f"{CHECKLIST}: required document missing")
        else:
            check_checklist(
                markdown[CHECKLIST],
                task_records,
                set(task_ids),
                baseline if baseline_ok else None,
                errors,
            )
        rows = state.get("s00_tasks")
        progress = state.get("progress")
        if isinstance(rows, list) and all(isinstance(row, dict) for row in rows):
            accepted = sum(row.get("status") == "Accepted" for row in rows)
            total = len(rows)
            if not isinstance(progress, dict):
                errors.append(f"{STATE}: invalid S00 progress")
            else:
                if baseline_ok:
                    expected_total = baseline["s00_tasks"]["progress_denominator"]
                    if progress.get("total") != expected_total:
                        errors.append(
                            f"{STATE}: S00 progress total differs from approved "
                            f"denominator {expected_total}"
                        )
                if progress.get("accepted") != accepted or progress.get("total") != total:
                    errors.append(f"{STATE}: incorrect S00 progress counts")
                elif total and progress.get("percent") != round(100 * accepted / total, 2):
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
