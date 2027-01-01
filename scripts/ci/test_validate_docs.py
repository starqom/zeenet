"""Regression tests for the documentation quality gate. Fixtures are temporary."""
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest

from validate_docs import CHECKLIST, REGISTER, STATE, strict_json, validate

BASELINE = "scripts/ci/approved_baseline.json"
REPO_ROOT = Path(__file__).resolve().parents[2]
SHA = "a" * 40
TEST_RUN = "https://github.com/starqom/zeenet/actions/runs/123"
REVIEW_URL = "https://github.com/starqom/zeenet/pull/1#issuecomment-1"


def fixture_baseline():
    return {
        "schema_version": 1,
        "baseline_version": "test-1",
        "owner_reference": {
            "decision_register": REGISTER,
            "revision": "1.7-test",
            "source_commit": SHA,
            "governing_decisions": ["DEC-069", "DEC-070", "DEC-071"],
        },
        "decision_ids": ["DEC-001", "DEC-069", "DEC-070", "DEC-071"],
        "decision_count": 4,
        "slices": {
            "ids": ["S00", "S01"],
            "count": 2,
            "dependencies": {"S00": [], "S01": ["S00"]},
        },
        "s00_tasks": {
            "ids": ["S00-T01", "S00-T02"],
            "required_count": 2,
            "progress_denominator": 2,
            "dependencies": {
                "S00-T01": {"depends_on": [], "acceptance_depends_on": []},
                "S00-T02": {"depends_on": ["S00-T01"], "acceptance_depends_on": []},
            },
        },
        "execution_scope": {
            "authorized_slice": "S00",
            "authorized_category": "A",
            "authorized_category_label": "دسته الف",
            "authorized_tasks": ["S00-T01", "S00-T02"],
            "other_tasks_authorized": False,
            "merge_authorized": False,
        },
        "task_categories": {"S00-T01": "A", "S00-T02": "A"},
        "references": {
            "DEC-069": "test scope",
            "DEC-070": "test review",
            "DEC-071": "test dependencies",
        },
        "limitations": "Structural test fixture; does not authenticate identities or approvals.",
    }


class DocsGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.files = {
            REGISTER: (
                "| شناسه | متن کوتاه | وضعیت | منبع | جایگزین/تکمیل |\n"
                "|---|---|---|---|---|\n"
                "| DEC-001 | decision | مصوب مالک | source | — |\n"
                "| DEC-069 | scope | مصوب مالک | source | — |\n"
                "| DEC-070 | review | مصوب مالک | source | — |\n"
                "| DEC-071 | dependencies | مصوب مالک | source | — |\n"
            ),
            CHECKLIST: (
                "| شناسه | وظیفه | وابستگی | معیار | وضعیت |\n"
                "|---|---|---|---|---|\n"
                "| S00-T01 | plan | — | docs | Review |\n"
                "| S00-T02 | test | T01 | CI | Todo |\n"
            ),
            STATE: json.dumps({
                "current_slice": "S00",
                "current_task": "S00-T01",
                "execution_scope": {
                    "authorized_slice": "S00",
                    "authorized_category": "A",
                    "authorized_tasks": ["S00-T01", "S00-T02"],
                    "other_tasks_authorized": False,
                    "merge_authorized": False,
                },
                "slices": [
                    {"id": "S00", "status": "Review", "depends_on": []},
                    {"id": "S01", "status": "Todo", "depends_on": ["S00"]},
                ],
                "s00_tasks": [
                    {"id": "S00-T01", "status": "Review", "depends_on": [],
                     "acceptance_depends_on": []},
                    {"id": "S00-T02", "status": "Todo", "depends_on": ["S00-T01"],
                     "acceptance_depends_on": []},
                ],
                "progress": {"accepted": 0, "total": 2, "percent": 0},
            }),
            BASELINE: json.dumps(fixture_baseline(), ensure_ascii=False),
            "docs/a.md": "# راهنما\n[section](b.md#مرحله-اول)\n[ref][guide]\n\n[guide]: b.md\n![pic](pic.png)\n[code example](https://example.com)\n\n" + chr(96)*3 + "\n[not a link](absent.md)\n" + chr(96)*3,
            "docs/b.md": "# مرحله اول\n# مرحله اول\n",
            "docs/pic.png": "",
        }

    def check(self):
        for path, content in self.files.items():
            f = self.root / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(content, encoding="utf-8")
        return validate(self.root, set(self.files))

    def test_valid(self):
        self.assertEqual(self.check(), [])

    def test_invalid_json(self):
        self.files["bad.json"] = '{"probe": }'
        self.assertTrue(any("invalid JSON" in x for x in self.check()))

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            strict_json('{"a":1,"a":2}')

    def test_nonstandard_json(self):
        with self.assertRaises(ValueError):
            strict_json('{"a": NaN}')

    def test_duplicate_decision(self):
        self.files[REGISTER] += "| DEC-001 | duplicate |\n"
        self.assertTrue(any("duplicate ID DEC-001" in x for x in self.check()))

    def test_duplicate_task(self):
        self.files[CHECKLIST] += "| S00-T01 | duplicate | — | docs | Review |\n"
        self.assertTrue(any("duplicate ID S00-T01" in x for x in self.check()))

    def test_duplicate_slice(self):
        state = json.loads(self.files[STATE])
        state["slices"].append(state["slices"][0])
        self.files[STATE] = json.dumps(state)
        self.assertTrue(any("duplicate ID S00" in x for x in self.check()))

    def test_cycle(self):
        state = json.loads(self.files[STATE])
        state["s00_tasks"][0]["depends_on"] = ["S00-T02"]
        self.files[STATE] = json.dumps(state)
        self.assertTrue(any("dependency cycle" in x for x in self.check()))

    def test_unknown_dependency(self):
        state = json.loads(self.files[STATE])
        state["slices"][1]["depends_on"] = ["S99"]
        self.files[STATE] = json.dumps(state)
        self.assertTrue(any("unknown dependency" in x for x in self.check()))

    def test_missing_link(self):
        self.files["docs/a.md"] += "\n[missing](missing.md)"
        self.assertTrue(any("missing internal target" in x for x in self.check()))

    def test_missing_anchor(self):
        self.files["docs/a.md"] += "\n[missing](b.md#absent)"
        self.assertTrue(any("missing internal anchor" in x for x in self.check()))

    def test_escape(self):
        self.files["docs/a.md"] += "\n[escape](../../outside.md)"
        self.assertTrue(any("escapes repository" in x for x in self.check()))

    def test_indented_duplicate(self):
        self.files[REGISTER] += "  | DEC-001 | duplicate |\n"
        self.assertTrue(any("duplicate ID DEC-001" in e for e in self.check()))

    def test_formatted_duplicate(self):
        self.files[REGISTER] += "**DEC-001** | duplicate\n"
        self.assertTrue(any("duplicate ID DEC-001" in e for e in self.check()))

    def test_invalid_decision_id(self):
        self.files[REGISTER] += "| DEC-01 | invalid |\n"
        self.assertTrue(any("invalid ID" in e for e in self.check()))

    def test_dependency_mismatch(self):
        self.files[CHECKLIST] = self.files[CHECKLIST].replace("plan | —", "plan | T02")
        self.assertTrue(any("dependency mismatch" in e for e in self.check()))

    def test_status_mismatch(self):
        self.files[CHECKLIST] = self.files[CHECKLIST].replace("Todo", "Doing")
        self.assertTrue(any("status mismatch" in e for e in self.check()))

    def test_acceptance_dependency(self):
        state = json.loads(self.files[STATE])
        second = state["s00_tasks"][1]
        second["acceptance_depends_on"] = second.pop("depends_on")
        second["depends_on"] = []
        self.files[STATE] = json.dumps(state)
        self.assertTrue(any("dependency mismatch" in e for e in self.check()))
        self.files[CHECKLIST] = self.files[CHECKLIST].replace("T01 | CI", "T01 برای پذیرش | CI")
        baseline = json.loads(self.files[BASELINE])
        baseline["s00_tasks"]["dependencies"]["S00-T02"] = {
            "depends_on": [], "acceptance_depends_on": ["S00-T01"],
        }
        self.files[BASELINE] = json.dumps(baseline, ensure_ascii=False)
        self.assertEqual(self.check(), [])

    def test_mixed_cycle(self):
        state = json.loads(self.files[STATE])
        state["s00_tasks"][0]["acceptance_depends_on"] = ["S00-T02"]
        self.files[STATE] = json.dumps(state)
        self.assertTrue(any("dependency cycle" in e for e in self.check()))

    def accept(self, *indices):
        state = json.loads(self.files[STATE])
        for i in indices:
            task = state["s00_tasks"][i]
            self.files[CHECKLIST] = self.files[CHECKLIST].replace(task["status"], "Accepted")
            task["status"] = "Accepted"
            task["evidence"] = {
                "commit": SHA, "test_run": TEST_RUN,
                "independent_review": {"result": "PASS", "reviewer": "Codex",
                                       "sha": SHA, "url": REVIEW_URL},
                "owner_acceptance": True,
            }
        state["progress"].update(accepted=len(indices), percent=50 * len(indices))
        self.files[STATE] = json.dumps(state)

    def test_accepted_before_prerequisite(self):
        self.accept(1)
        self.assertTrue(any("unaccepted dependency" in e for e in self.check()))

    def test_group_acceptance(self):
        self.accept(1, 0)
        self.assertEqual(self.check(), [])

    def test_missing_evidence(self):
        self.accept(0)
        state = json.loads(self.files[STATE])
        for key in ("commit", "test_run", "independent_review", "owner_acceptance"):
            with self.subTest(key=key):
                row = json.loads(json.dumps(state))
                row["s00_tasks"][0]["evidence"][key] = None
                self.files[STATE] = json.dumps(row)
                self.assertTrue(any("evidence" in e for e in self.check()))

    def test_stale_or_failed_review(self):
        self.accept(0)
        state = json.loads(self.files[STATE])
        review = state["s00_tasks"][0]["evidence"]["independent_review"]
        for result, sha in (("FAIL", SHA), ("PASS", "b" * 40)):
            review.update(result=result, sha=sha)
            self.files[STATE] = json.dumps(state)
            self.assertTrue(any("evidence" in e for e in self.check()))

    def test_wrong_progress(self):
        state = json.loads(self.files[STATE])
        state["progress"]["accepted"] = 1
        self.files[STATE] = json.dumps(state)
        self.assertTrue(any("incorrect S00 progress" in x for x in self.check()))


class RepositoryRegressionTests(unittest.TestCase):
    """Regression tests against temporary copies of the real approved documents."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(REPO_ROOT, self.root, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
        self.paths = {p.relative_to(self.root).as_posix()
                      for p in self.root.rglob("*") if p.is_file()}

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def write(self, rel, text):
        (self.root / rel).write_text(text, encoding="utf-8", newline="\n")

    def validate(self):
        return validate(self.root, self.paths)

    def load_json(self, rel):
        return json.loads(self.read(rel))

    def save_json(self, rel, value):
        self.write(rel, json.dumps(value, ensure_ascii=False, indent=2) + "\n")

    def load_state(self):
        return self.load_json(STATE)

    def save_state(self, state):
        self.save_json(STATE, state)

    def load_baseline(self):
        return self.load_json(BASELINE)

    def save_baseline(self, baseline):
        self.save_json(BASELINE, baseline)

    def checklist_lines(self):
        return self.read(CHECKLIST).splitlines()

    def update_checklist_row(self, task_id, status=None, deps=None):
        lines = self.checklist_lines()
        for index, line in enumerate(lines):
            if line.startswith(f"| {task_id} |"):
                parts = line.split("|")
                if status is not None:
                    parts[5] = f" {status} "
                if deps is not None:
                    parts[3] = f" {deps} "
                lines[index] = "|".join(parts)
                break
        else:
            raise AssertionError(f"checklist row not found: {task_id}")
        self.write(CHECKLIST, "\n".join(lines) + "\n")

    def remove_checklist_row(self, task_id):
        lines = [line for line in self.checklist_lines()
                 if not line.startswith(f"| {task_id} |")]
        self.write(CHECKLIST, "\n".join(lines) + "\n")

    def set_task_status(self, state, task_id, status):
        task = next(t for t in state["s00_tasks"] if t["id"] == task_id)
        task["status"] = status
        self.update_checklist_row(task_id, status=status)

    def set_task_dep(self, state, task_id, field, deps):
        task = next(t for t in state["s00_tasks"] if t["id"] == task_id)
        task[field] = list(deps)
        if field == "depends_on":
            cell = "—" if not deps else ",".join(d.removeprefix("S00-") for d in deps)
        else:
            cell = ", ".join(f"{d.removeprefix('S00-')} برای پذیرش" for d in deps) if deps else "—"
        self.update_checklist_row(task_id, deps=cell)

    def evidence(self, task_id="", sha=SHA):
        evidence = {
            "commit": sha,
            "test_run": TEST_RUN,
            "independent_review": {
                "result": "PASS", "reviewer": "Codex",
                "sha": sha, "url": REVIEW_URL,
            },
            "owner_acceptance": True,
        }
        if task_id in {"S00-T07", "S00-T08", "S00-T09", "S00-T10", "S00-T11", "S00-T17"}:
            evidence["screenshots"] = [f"evidence/{task_id}.png"]
        return evidence

    def accept_group(self, state, task_ids):
        for task_id in task_ids:
            task = next(t for t in state["s00_tasks"] if t["id"] == task_id)
            task["status"] = "Accepted"
            task["evidence"] = self.evidence(task_id)
            self.update_checklist_row(task_id, status="Accepted")
        rows = state["s00_tasks"]
        accepted = sum(t["status"] == "Accepted" for t in rows)
        state["progress"].update(
            accepted=accepted, total=len(rows),
            percent=round(100 * accepted / len(rows), 2),
        )

    def use_group_a_scope(self, state):
        """Recreate the original authorized group in a temporary regression fixture."""
        baseline = self.load_baseline()
        baseline.pop("historical_acceptances", None)
        scope = {"authorized_slice": "S00", "authorized_category": "A",
                 "authorized_tasks": ["S00-T01", "S00-T02", "S00-T03"],
                 "other_tasks_authorized": False, "merge_authorized": False}
        baseline["execution_scope"] = scope
        self.save_baseline(baseline)
        state["execution_scope"] = dict(scope)
        # Reconstruct the historical scenario, regardless of later task progress.
        self.reset_fixture_tasks(state, ("S00-T04", "S00-T05", "S00-T06"))
        self.save_state(state)

    def reset_fixture_tasks(self, state, task_ids):
        """Reset only explicitly selected tasks in the temporary fixture."""
        for task in state["s00_tasks"]:
            if task["id"] in task_ids:
                self.set_task_status(state, task["id"], "Todo")
                task["evidence"] = {"commit": None, "test_run": None,
                                    "screenshots": [], "independent_review": None,
                                    "owner_acceptance": None}
        rows = state["s00_tasks"]
        accepted = sum(row["status"] == "Accepted" for row in rows)
        state["progress"].update(accepted=accepted, total=len(rows),
                                 percent=round(100 * accepted / len(rows), 2))

    def use_t04_scope(self, state):
        """Preserve the previous T04-only regression scenario in a temporary copy."""
        baseline = self.load_baseline()
        baseline["historical_acceptances"].pop("S00-T04", None)
        baseline["historical_acceptances"].pop("S00-T05", None)
        baseline["execution_scope"]["authorized_tasks"] = ["S00-T04"]
        state["execution_scope"] = dict(baseline["execution_scope"])
        self.reset_fixture_tasks(state, ("S00-T04", "S00-T05", "S00-T06"))
        self.save_baseline(baseline)
        self.save_state(state)

    def use_t05_scope(self, state):
        """Preserve the previous T05-only regression scenario in a temporary copy."""
        baseline = self.load_baseline()
        baseline["historical_acceptances"].pop("S00-T05", None)
        baseline["execution_scope"]["authorized_tasks"] = ["S00-T05"]
        state["execution_scope"] = dict(baseline["execution_scope"])
        self.reset_fixture_tasks(state, ("S00-T05", "S00-T06"))
        self.save_baseline(baseline)
        self.save_state(state)

    def reset_group_a_review(self, state):
        """Construct the pre-acceptance scenario in the temporary copy only."""
        self.use_group_a_scope(state)
        for task in state["s00_tasks"]:
            if task["id"] in {"S00-T01", "S00-T02", "S00-T03"}:
                self.set_task_status(state, task["id"], "Review")
                task["evidence"] = {"commit": SHA}
            elif task["id"] == "S00-T04":
                self.set_task_status(state, task["id"], "Todo")
                task["evidence"] = {
                    "commit": None,
                    "test_run": None,
                    "screenshots": [],
                    "independent_review": None,
                    "owner_acceptance": None,
                }
        rows = state["s00_tasks"]
        accepted = sum(t["status"] == "Accepted" for t in rows)
        state["progress"].update(accepted=accepted, total=len(rows),
                                 percent=round(100 * accepted / len(rows), 2))
        self.save_state(state)

    def replace_register_row(self, prefix, replacement):
        lines = self.read(REGISTER).splitlines()
        for index, line in enumerate(lines):
            if line.startswith(prefix):
                if replacement is None:
                    del lines[index]
                else:
                    lines[index] = replacement
                break
        else:
            raise AssertionError(f"register row not found: {prefix}")
        self.write(REGISTER, "\n".join(lines) + "\n")

    def authorize_all_s00_tasks(self):
        self.use_group_a_scope(self.load_state())
        baseline = self.load_baseline()
        task_ids = baseline["s00_tasks"]["ids"]
        baseline["execution_scope"]["authorized_tasks"] = list(task_ids)
        baseline["task_categories"] = {task_id: "A" for task_id in task_ids}
        self.save_baseline(baseline)
        state = self.load_state()
        state["execution_scope"]["authorized_tasks"] = list(task_ids)
        self.save_state(state)

    def accept_all_for_s00(self, state, skip=()):
        for task in state["s00_tasks"]:
            if task["id"] in skip:
                continue
            task["status"] = "Accepted"
            task["evidence"] = self.evidence(task["id"])
            self.update_checklist_row(task["id"], status="Accepted")
        rows = state["s00_tasks"]
        accepted = sum(t["status"] == "Accepted" for t in rows)
        state["progress"].update(
            accepted=accepted, total=len(rows),
            percent=round(100 * accepted / len(rows), 2),
        )
        s00 = next(s for s in state["slices"] if s["id"] == "S00")
        s00["status"] = "Accepted"
        s00["evidence"] = self.evidence()

    # --- Existing contract: baseline and full repository validity ---

    def test_baseline_contract_counts(self):
        baseline = self.load_baseline()
        self.assertEqual(baseline["baseline_version"], "1.3")
        self.assertEqual(baseline["owner_reference"]["revision"], "2.0")
        self.assertEqual(baseline["owner_reference"]["source_commit"],
                         "5dce72b83b7cfd3fe9b1475ca9514d18bd1fb4c1")
        self.assertIn("DEC-074", baseline["owner_reference"]["governing_decisions"])
        self.assertEqual(baseline["decision_count"], 149)
        self.assertEqual(len(baseline["decision_ids"]), 149)
        self.assertEqual(len(set(baseline["decision_ids"])), 149)
        self.assertTrue({"DEC-069", "DEC-070", "DEC-071", "DEC-072", "DEC-073", "DEC-074"}
                        <= set(baseline["decision_ids"]))
        self.assertEqual(baseline["slices"]["count"], 21)
        self.assertEqual(len(baseline["slices"]["ids"]), 21)
        self.assertEqual(baseline["s00_tasks"]["required_count"], 18)
        self.assertEqual(baseline["s00_tasks"]["progress_denominator"], 18)
        self.assertEqual(len(baseline["s00_tasks"]["ids"]), 18)
        self.assertIn("S00-T18", baseline["s00_tasks"]["ids"])
        self.assertEqual(baseline["s00_tasks"]["dependencies"]["S00-T01"]["acceptance_depends_on"],
                         ["S00-T03"])
        self.assertEqual(baseline["execution_scope"]["authorized_tasks"], ["S00-T06"])
        self.assertEqual(baseline["execution_scope"]["authorized_category"], "B")
        self.assertEqual(baseline["execution_scope"]["planned_tasks"],
                         ["S00-T04", "S00-T05", "S00-T06"])
        self.assertEqual(set(baseline["historical_acceptances"]),
                         {"S00-T01", "S00-T02", "S00-T03", "S00-T04", "S00-T05"})

    def test_repository_documents_validate(self):
        self.assertEqual(self.validate(), [])

    def test_staged_t04_start_with_historical_accepted_prerequisites(self):
        state = self.load_state()
        self.use_t04_scope(state)
        self.set_task_status(state, "S00-T04", "Doing")
        self.save_state(state)
        self.assertEqual(self.validate(), [])

    def test_staged_later_tasks_not_authorized(self):
        self.use_t04_scope(self.load_state())
        for tid in ("S00-T05", "S00-T06"):
            with self.subTest(tid=tid):
                state = self.load_state()
                self.set_task_status(state, tid, "Doing")
                self.save_state(state)
                self.assertTrue(any(tid in e and "not authorized" in e for e in self.validate()))
                self.set_task_status(state, tid, "Todo")
                self.save_state(state)

    def test_historical_acceptance_tamper(self):
        state = self.load_state()
        task = next(t for t in state["s00_tasks"] if t["id"] == "S00-T02")
        task["evidence"]["test_run"] = TEST_RUN
        self.save_state(state)
        self.assertTrue(any("S00-T02: historical acceptance changed" in e for e in self.validate()))

    def test_historical_acceptance_cannot_be_reopened(self):
        state = self.load_state()
        self.set_task_status(state, "S00-T02", "Review")
        self.save_state(state)
        self.assertTrue(any("S00-T02: historical acceptance changed" in e for e in self.validate()))

    def test_staged_scope_cannot_activate_two_tasks(self):
        self.use_t04_scope(self.load_state())
        baseline = self.load_baseline()
        baseline["execution_scope"]["authorized_tasks"].append("S00-T05")
        self.save_baseline(baseline)
        state = self.load_state()
        state["execution_scope"]["authorized_tasks"].append("S00-T05")
        self.save_state(state)
        self.assertTrue(any("invalid staged execution plan" in e for e in self.validate()))

    def test_staged_planned_scope_mismatch(self):
        state = self.load_state()
        state["execution_scope"]["planned_tasks"].append("S00-T07")
        self.save_state(state)
        self.assertTrue(any("planned_tasks differs" in e for e in self.validate()))

    def test_staged_t05_start_with_historical_accepted_prerequisites(self):
        for status in ("Doing", "Review"):
            with self.subTest(status=status):
                state = self.load_state()
                self.use_t05_scope(state)
                self.set_task_status(state, "S00-T05", status)
                self.save_state(state)
                self.assertEqual(self.validate(), [])

    def test_staged_t06_start_with_historical_accepted_prerequisites(self):
        for status in ("Doing", "Review"):
            with self.subTest(status=status):
                state = self.load_state()
                self.set_task_status(state, "S00-T06", status)
                self.save_state(state)
                self.assertEqual(self.validate(), [])

    def test_staged_t06_not_authorized_under_t05_scope(self):
        self.use_t05_scope(self.load_state())
        for status in ("Doing", "Review"):
            with self.subTest(status=status):
                state = self.load_state()
                self.set_task_status(state, "S00-T06", status)
                self.save_state(state)
                self.assertTrue(any("S00-T06" in e and "not authorized" in e
                                    for e in self.validate()))
                self.set_task_status(state, "S00-T06", "Todo")
                self.save_state(state)

    def test_staged_t07_not_authorized_after_t05_acceptance(self):
        for status in ("Doing", "Review"):
            with self.subTest(status=status):
                state = self.load_state()
                self.set_task_status(state, "S00-T07", status)
                self.save_state(state)
                self.assertTrue(any("S00-T07" in e and "not authorized" in e
                                    for e in self.validate()))
                self.set_task_status(state, "S00-T07", "Todo")
                self.save_state(state)

    def test_historical_t04_cannot_be_reopened(self):
        state = self.load_state()
        self.set_task_status(state, "S00-T04", "Review")
        self.save_state(state)
        self.assertTrue(any("S00-T04: historical acceptance changed" in e
                            for e in self.validate()))

    def test_historical_t04_evidence_cannot_be_rewritten(self):
        state = self.load_state()
        task = next(t for t in state["s00_tasks"] if t["id"] == "S00-T04")
        task["evidence"]["test_run"] = TEST_RUN
        self.save_state(state)
        self.assertTrue(any("S00-T04: historical acceptance changed" in e
                            for e in self.validate()))

    def test_historical_t05_cannot_be_reopened(self):
        state = self.load_state()
        self.set_task_status(state, "S00-T05", "Review")
        self.save_state(state)
        self.assertTrue(any("S00-T05: historical acceptance changed" in e
                            for e in self.validate()))

    def test_historical_t05_evidence_cannot_be_rewritten(self):
        state = self.load_state()
        task = next(t for t in state["s00_tasks"] if t["id"] == "S00-T05")
        task["evidence"]["test_run"] = TEST_RUN
        self.save_state(state)
        self.assertTrue(any("S00-T05: historical acceptance changed" in e
                            for e in self.validate()))

    # --- ZN-REV-009 / ZN-REV-005: decision register structure ---

    def test_register_incomplete_row(self):
        self.replace_register_row("| DEC-070 |", "| DEC-070 |\n")
        errors = self.validate()
        self.assertTrue(any("incomplete" in e or "empty required column" in e for e in errors))

    def test_register_broken_table_separator(self):
        text = self.read(REGISTER).replace("|---|---|---|---|---|", "|---|---|", 1)
        self.write(REGISTER, text)
        errors = self.validate()
        self.assertTrue(any("outside valid table" in e or "missing" in e for e in errors))

    def test_register_missing_dec070(self):
        self.replace_register_row("| DEC-070 |", None)
        errors = self.validate()
        self.assertTrue(any("DEC-070" in e and "missing" in e for e in errors))

    def test_register_missing_dec071(self):
        self.replace_register_row("| DEC-071 |", None)
        errors = self.validate()
        self.assertTrue(any("DEC-071" in e and "missing" in e for e in errors))

    def test_register_same_count_id_substitution(self):
        line = next(l for l in self.read(REGISTER).splitlines()
                    if l.startswith("| DEC-036 |"))
        self.replace_register_row("| DEC-036 |", line.replace("| DEC-036 |", "| DEC-999 |", 1))
        errors = self.validate()
        self.assertTrue(any("DEC-036" in e and "missing" in e for e in errors))
        self.assertTrue(any("DEC-999" in e and "unexpected" in e for e in errors))

    def test_register_extra_id_without_baseline_update(self):
        text = self.read(REGISTER)
        line = "| DEC-999 | extra | مصوب مالک | test | — |"
        target = next(l for l in text.splitlines() if l.startswith("| DEC-071 |"))
        self.write(REGISTER, text.replace(target, target + "\n" + line, 1))
        errors = self.validate()
        self.assertTrue(any("DEC-999" in e and "unexpected" in e for e in errors))

    def test_register_missing_essential_column(self):
        text = self.read(REGISTER)
        header = "| شناسه | متن کوتاه | وضعیت | منبع | جایگزین/تکمیل |"
        bad_header = "| شناسه | متن کوتاه | وضعیت | جایگزین/تکمیل |"
        text = text.replace(header, bad_header, 1).replace("|---|---|---|---|---|", "|---|---|---|---|", 1)
        self.write(REGISTER, text)
        errors = self.validate()
        self.assertTrue(any("required column" in e for e in errors))

    def test_register_empty_required_cell(self):
        text = self.read(REGISTER)
        line = next(l for l in text.splitlines() if l.startswith("| DEC-070 |"))
        parts = line.split("|")
        parts[2] = " "
        self.write(REGISTER, text.replace(line, "|".join(parts), 1))
        errors = self.validate()
        self.assertTrue(any("empty required column" in e for e in errors))

    def test_register_row_escaped_table_structure(self):
        text = self.read(REGISTER)
        line = next(l for l in text.splitlines() if l.startswith("| DEC-070 |"))
        self.write(REGISTER, text.replace(line, "\n" + line, 1))
        errors = self.validate()
        self.assertTrue(any("outside valid table" in e or "missing" in e for e in errors))

    def test_register_code_block_examples_ignored(self):
        fence = chr(96) * 3
        self.write(REGISTER, self.read(REGISTER) + (
            f"\n{fence}text\n| DEC-999 | sample |\n|---|---|\n"
            f"| DEC-001 | duplicate sample |\n{fence}\n"
        ))
        self.assertEqual(self.validate(), [])

    def test_register_markdown_formatting_valid(self):
        self.replace_register_row(
            "| DEC-070 |",
            next(l for l in self.read(REGISTER).splitlines()
                 if l.startswith("| DEC-070 |")).replace("| DEC-070 |", "| **DEC-070** |", 1),
        )
        self.assertEqual(self.validate(), [])

    # --- ZN-REV-010 / ZN-REV-006: execution permission and dependencies ---

    def test_start_t04_without_permission_and_todo_prerequisite(self):
        state = self.load_state()
        self.reset_group_a_review(state)
        self.set_task_status(state, "S00-T01", "Todo")
        self.set_task_status(state, "S00-T02", "Todo")
        self.set_task_status(state, "S00-T04", "Doing")
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("S00-T04" in e and "not authorized" in e for e in errors))
        self.assertTrue(any("S00-T04" in e and "S00-T01" in e and "does not permit start" in e
                            for e in errors))

    def test_start_t03_with_t02_todo(self):
        state = self.load_state()
        self.reset_group_a_review(state)
        self.set_task_status(state, "S00-T02", "Todo")
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("S00-T03" in e and "S00-T02" in e and "does not permit start" in e
                            for e in errors))

    def test_start_t03_with_t02_doing(self):
        state = self.load_state()
        self.reset_group_a_review(state)
        self.set_task_status(state, "S00-T02", "Doing")
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("S00-T03" in e and "S00-T02" in e and "does not permit start" in e
                            for e in errors))

    def test_start_t03_with_t02_review_same_category_valid_evidence(self):
        state = self.load_state()
        self.reset_group_a_review(state)
        t02 = next(t for t in state["s00_tasks"] if t["id"] == "S00-T02")
        t03 = next(t for t in state["s00_tasks"] if t["id"] == "S00-T03")
        self.assertEqual(t02["status"], "Review")
        self.assertEqual(t03["status"], "Review")
        self.assertRegex(t02["evidence"]["commit"], r"^[a-f0-9]{40}$")
        self.assertEqual(self.validate(), [])

    def test_start_with_review_prerequisite_outside_category(self):
        baseline = self.load_baseline()
        baseline["task_categories"]["S00-T04"] = "B"
        baseline["s00_tasks"]["dependencies"]["S00-T03"]["depends_on"] = ["S00-T04"]
        self.save_baseline(baseline)
        state = self.load_state()
        self.reset_group_a_review(state)
        self.set_task_dep(state, "S00-T03", "depends_on", ["S00-T04"])
        t04 = next(t for t in state["s00_tasks"] if t["id"] == "S00-T04")
        t04["status"] = "Review"
        t04["evidence"] = self.evidence("S00-T04")
        self.update_checklist_row("S00-T04", status="Review")
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("S00-T03" in e and "S00-T04" in e
                            and "outside the approved category" in e for e in errors))

    def test_start_with_review_prerequisite_without_execution_evidence(self):
        state = self.load_state()
        self.reset_group_a_review(state)
        t02 = next(t for t in state["s00_tasks"] if t["id"] == "S00-T02")
        t02.pop("evidence", None)
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("S00-T03" in e and "S00-T02" in e
                            and "lacks execution completion evidence" in e for e in errors))

    def test_start_without_permission_even_with_accepted_prerequisite(self):
        state = self.load_state()
        self.use_group_a_scope(state)
        self.accept_group(state, ["S00-T01", "S00-T02", "S00-T03"])
        self.set_task_status(state, "S00-T04", "Review")
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("S00-T04" in e and "not authorized" in e for e in errors))
        self.assertFalse(any("S00-T04" in e and "does not permit start" in e for e in errors))

    def test_group_acceptance_valid(self):
        state = self.load_state()
        self.reset_group_a_review(state)
        self.accept_group(state, ["S00-T01", "S00-T02", "S00-T03"])
        self.save_state(state)
        self.assertEqual(self.validate(), [])

    def test_group_acceptance_invalid(self):
        state = self.load_state()
        self.reset_group_a_review(state)
        self.accept_group(state, ["S00-T01", "S00-T02"])
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("S00-T01" in e and "unaccepted dependency S00-T03" in e
                            for e in errors))

    # --- ZN-REV-011 / ZN-REV-007: task and slice acceptance ---

    def test_accept_s00_with_zero_tasks(self):
        state = self.load_state()
        self.reset_group_a_review(state)
        s00 = next(s for s in state["slices"] if s["id"] == "S00")
        s00["status"] = "Accepted"
        s00["evidence"] = self.evidence()
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("S00" in e and ("acceptance" in e or "Accepted" in e or "progress" in e)
                            for e in errors))

    def test_accept_s00_with_incomplete_progress(self):
        self.authorize_all_s00_tasks()
        state = self.load_state()
        self.accept_all_for_s00(state, skip={"S00-T18"})
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("T18" in e or "100%" in e or "every approved S00 task" in e
                            for e in errors))

    def test_accept_s00_structural_valid_fixture(self):
        self.authorize_all_s00_tasks()
        state = self.load_state()
        self.accept_all_for_s00(state)
        self.save_state(state)
        self.assertEqual(self.validate(), [])

    def test_s00_acceptance_does_not_authorize_s01_start(self):
        self.authorize_all_s00_tasks()
        state = self.load_state()
        self.accept_all_for_s00(state)
        s01 = next(s for s in state["slices"] if s["id"] == "S01")
        s01["status"] = "Doing"
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("S01" in e and "not authorized" in e for e in errors))

    # --- ZN-REV-012: project structure baseline protection ---

    def test_remove_t18_and_progress_denominator(self):
        state = self.load_state()
        state["s00_tasks"] = [t for t in state["s00_tasks"] if t["id"] != "S00-T18"]
        state["progress"].update(accepted=0, total=17, percent=0)
        self.save_state(state)
        self.remove_checklist_row("S00-T18")
        errors = self.validate()
        self.assertTrue(any("S00-T18" in e and ("missing" in e or "baseline" in e)
                            for e in errors))
        self.assertTrue(any("denominator" in e or "progress" in e or "baseline" in e
                            for e in errors))

    def test_remove_t01_acceptance_condition_for_t03(self):
        state = self.load_state()
        self.set_task_dep(state, "S00-T01", "acceptance_depends_on", [])
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("S00-T01" in e and "acceptance_depends_on" in e
                            and "baseline" in e for e in errors))

    def test_remove_execution_dependency_from_both_documents(self):
        state = self.load_state()
        self.set_task_dep(state, "S00-T03", "depends_on", [])
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("S00-T03" in e and "depends_on" in e and "baseline" in e
                            for e in errors))

    def test_progress_denominator_change_rejected(self):
        state = self.load_state()
        state["progress"]["total"] = 17
        self.save_state(state)
        errors = self.validate()
        self.assertTrue(any("denominator" in e or "incorrect S00 progress" in e
                            for e in errors))


if __name__ == "__main__":
    unittest.main()
