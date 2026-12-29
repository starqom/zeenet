"""Regression tests for the documentation quality gate. Fixtures are temporary."""
import json
from pathlib import Path
import tempfile
import unittest

from validate_docs import CHECKLIST, REGISTER, STATE, strict_json, validate


class DocsGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.files = {
            REGISTER: "| DEC-001 | decision |\n",
            CHECKLIST: "| S00-T01 | plan |\n| S00-T02 | test |\n",
            STATE: json.dumps({
                "current_slice": "S00",
                "current_task": "S00-T01",
                "slices": [
                    {"id": "S00", "status": "Review", "depends_on": []},
                    {"id": "S01", "status": "Todo", "depends_on": ["S00"]},
                ],
                "s00_tasks": [
                    {"id": "S00-T01", "status": "Review", "depends_on": []},
                    {"id": "S00-T02", "status": "Todo", "depends_on": ["S00-T01"]},
                ],
                "progress": {"accepted": 0, "total": 2, "percent": 0},
            }),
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
        self.files[CHECKLIST] += "| S00-T01 | duplicate |\n"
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

    def test_wrong_progress(self):
        state = json.loads(self.files[STATE])
        state["progress"]["accepted"] = 1
        self.files[STATE] = json.dumps(state)
        self.assertTrue(any("incorrect S00 progress" in x for x in self.check()))


if __name__ == "__main__":
    unittest.main()
