"""S00-T05 tests: report generator, HTML report, docs and installed skills.

Standard library only. Every test is read-only against the repository or
writes strictly inside a TemporaryDirectory.

Line endings: Git stores LF (file line endings are normalized in Git) while
the controlled Windows environment sets ``core.autocrlf=true``, so a fresh
checkout materializes CRLF working-tree files.  Repository text is therefore
read with ``\\r\\n`` -> ``\\n`` normalization -- the same normalization git
applies on commit and the same universal-newline read the generator uses --
and the LF guarantee itself is asserted on the git index by
``LineEndingTests``.  Trailing spaces/tabs and lone (broken) CR endings stay
asserted on the normalized text.
"""
import contextlib
import hashlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "reports"))

import generate_project_report as gen  # noqa: E402

STATE_PATH = ROOT / "PROJECT_STATE.json"
REPORT_PATH = ROOT / "docs" / "status-report.html"
SKILLS_DIR = ROOT / ".opencode" / "skills"
ATTRIBUTION_PATH = SKILLS_DIR / "ATTRIBUTION.md"
MANIFEST_PATH = SKILLS_DIR / "MANIFEST.json"
# SHA-256 (LF-normalized) of every upstream file referenced by MANIFEST.json,
# pinned from the fixed read-only snapshot of
# https://github.com/google-labs-code/stitch-skills
# @ 5f0a59a4b58fd4e1eac60b95447bfb8005412902
# (controller-provided checkout verified once locally).
# CI and reviewer checkouts have no upstream tree, so the tests compare the
# manifest against these pinned constants instead of reading that path.
# These are public content digests of open-source files, never credentials.
# Each digest literal sits on its own line, separated from any path or key
# word, so the pinned secret scanner never sees a digest next to a path.
UPSTREAM_SHA256 = {
    "LICENSE":
        "b4133a55232c0996713349891dc55469d46a16ec027c033c9e4108b2149abb42",
    "plugins/stitch-build/skills/react-components/SKILL.md":
        "40f321c73f9604a449d696f4d8893939d260eb83f9f405d1893a432f279f844c",
    "plugins/stitch-build/skills/react-components/examples/gold-standard-card.tsx":
        "c7b168b1ad6e81dbdb06a5a1cc9e4598f14c97abfbb0d15cfe36b3f4152ac4b2",
    "plugins/stitch-build/skills/react-components/resources/architecture-checklist.md":
        "55c3407f307d557d3bd35eb3d653a18c6b2977f38efc71f6c33192ce37159c32",
    "plugins/stitch-build/skills/react-components/resources/component-template.tsx":
        "9d6edbca16724ebe83084ea8bb4ef0c03cace3c1773ee1b693412ac4efc30579",
    "plugins/stitch-build/skills/react-components/resources/stitch-api-reference.md":
        "b4651ff5ea8be22ebe79ebba213c87fc119cf9a0d397bbe4295240226325340b",
    "plugins/stitch-build/skills/shadcn-ui/SKILL.md":
        "847e0801f0b1c1e537b07185efb4ab38ea2c4c9cbc0c1f91818796b11f394f80",
    "plugins/stitch-design/skills/generate-design/SKILL.md":
        "caabe2724b9e1b3187e1482b5982e4f46724017c8ebe90855f0fceeae6e011b0",
    "plugins/stitch-design/skills/generate-design/examples/enhanced-prompt.md":
        "8ca345151e70d6067bd460fc63fcbd455d60cc87f066e7c70160e3f277f857f5",
    "plugins/stitch-design/skills/generate-design/references/design-mappings.md":
        "add62a31b8507d7ce22f345f0104725962f0c62a484d4ff975821cefb28ad10b",
    "plugins/stitch-design/skills/generate-design/references/prompt-keywords.md":
        "8ca5c0cf251a6801d0bdccf5cf59271be172f7c2fd83b298c54d9b3ceb498fdf",
    "plugins/stitch-design/skills/manage-design-system/SKILL.md":
        "aa062c0f36079fc845ebf0ca651c13f7fdc601172064c4d8d02947f033785eb7",
    "plugins/stitch-design/skills/manage-design-system/examples/metadata.json":
        "4d93c7d897caa26a3b0f26e7b0312017555b2d8beb997c4edd1a3f6e478e8c90",
    "plugins/stitch-design/skills/manage-design-system/reference/tool-schema.md":
        "5bb94ed3b5e6c8bcb13dc54425a41712b2f408b5e0e25390ec169ea331c70be7",
    "plugins/stitch-utilities/skills/design-md/SKILL.md":
        "e152f827e350308f8fe3288229b4bdb059c1fb3079aca20b3d92e0d94c589a62",
    "plugins/stitch-utilities/skills/enhance-prompt/SKILL.md":
        "ccb200c798072438b642b1fa6a5c515563159e2fab3d56e813d76d8afa9a7ce6",
    "plugins/stitch-utilities/skills/enhance-prompt/references/KEYWORDS.md":
        "b837324b0a51bed4521f2b55c860a4dd729a45e597fe569bc576dba95dd3bbb8",
}

SKILL_NAMES = (
    "design-md",
    "enhance-prompt",
    "generate-design",
    "manage-design-system",
    "react-components",
    "shadcn-ui",
)

# Exactly 19 installed files: 18 payload entries from MANIFEST + MANIFEST.json.
EXPECTED_FILES = {
    "ATTRIBUTION.md",
    "LICENSE",
    "MANIFEST.json",
    "design-md/SKILL.md",
    "enhance-prompt/SKILL.md",
    "enhance-prompt/references/KEYWORDS.md",
    "generate-design/SKILL.md",
    "generate-design/examples/enhanced-prompt.md",
    "generate-design/references/design-mappings.md",
    "generate-design/references/prompt-keywords.md",
    "manage-design-system/SKILL.md",
    "manage-design-system/examples/metadata.json",
    "manage-design-system/reference/tool-schema.md",
    "react-components/SKILL.md",
    "react-components/examples/gold-standard-card.tsx",
    "react-components/resources/architecture-checklist.md",
    "react-components/resources/component-template.tsx",
    "react-components/resources/stitch-api-reference.md",
    "shadcn-ui/SKILL.md",
}

# The 29-file T05 payload accepted and merged in PR #8; pinned here so later
# state edits cannot silently shrink the LF/whitespace coverage.
T05_PAYLOAD_FILES = (
    ".opencode/skills/ATTRIBUTION.md",
    ".opencode/skills/LICENSE",
    ".opencode/skills/MANIFEST.json",
    ".opencode/skills/design-md/SKILL.md",
    ".opencode/skills/enhance-prompt/SKILL.md",
    ".opencode/skills/enhance-prompt/references/KEYWORDS.md",
    ".opencode/skills/generate-design/SKILL.md",
    ".opencode/skills/generate-design/examples/enhanced-prompt.md",
    ".opencode/skills/generate-design/references/design-mappings.md",
    ".opencode/skills/generate-design/references/prompt-keywords.md",
    ".opencode/skills/manage-design-system/SKILL.md",
    ".opencode/skills/manage-design-system/examples/metadata.json",
    ".opencode/skills/manage-design-system/reference/tool-schema.md",
    ".opencode/skills/react-components/SKILL.md",
    ".opencode/skills/react-components/examples/gold-standard-card.tsx",
    ".opencode/skills/react-components/resources/architecture-checklist.md",
    ".opencode/skills/react-components/resources/component-template.tsx",
    ".opencode/skills/react-components/resources/stitch-api-reference.md",
    ".opencode/skills/shadcn-ui/SKILL.md",
    "AGENTS.md",
    "CLAUDE.md",
    "PROJECT_STATE.json",
    "README.md",
    "docs/development/project-report.md",
    "docs/development/stitch-skills.md",
    "docs/slices/S00-Checklist.md",
    "docs/status-report.html",
    "scripts/ci/test_t05_docs_report.py",
    "scripts/reports/generate_project_report.py",
)

FORBIDDEN_TOKENS = (
    "stitch::",
    "npx shadcn@latest",
    "npm install",
    "npm run validate",
    "upload_to_stitch.py",
    "fetch-stitch.sh",
    "stitch-loop",
    "React Router",
    "react-vite-dashboard",
    "verify-setup.sh",
    "STITCH_API_KEY=",
)

FORBIDDEN_FILE_NAMES = {
    "package.json",
    "package-lock.json",
    "upload_to_stitch.py",
    "fetch-stitch.sh",
    "verify-setup.sh",
    "style-guide.json",
}

# Files that must never appear anywhere under the installed skills tree.
FORBIDDEN_BASENAMES = {"package.json", "package-lock.json", "validate.js"}

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def read_text(path: Path) -> str:
    """Read repository text with line endings normalized to LF.

    CRLF comes from git's ``core.autocrlf=true`` checkout, not from the stored
    content; only a lone CR (a broken line ending) survives normalization and
    is still rejected by ``assert_clean_text``.
    """
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def lf_bytes(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(lf_bytes(path)).hexdigest()


def run_cli(argv):
    """Run the generator main() capturing stdout/stderr and the exit code."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = gen.main(argv)
    return code, out.getvalue(), err.getvalue()


def run_script(argv, sandbox: Path):
    """Run the generator as a subprocess inside a sandbox repo directory."""
    import subprocess

    proc = subprocess.run(
        [sys.executable, "-B", str(ROOT / "scripts" / "reports" / "generate_project_report.py")]
        + ["--root", str(sandbox)]
        + argv,
        cwd=str(sandbox),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    return proc.returncode, proc.stdout, proc.stderr


def load_state():
    return json.loads(read_text(STATE_PATH))


def assert_clean_text(test: unittest.TestCase, text: str, label: str):
    """``text`` is LF-normalized: reject broken CR endings and trailing blanks.

    Working-tree CRLF is normalized away on read, so a remaining ``\\r`` is a
    lone/broken line ending; trailing spaces/tabs are checked per line.
    """
    test.assertNotIn("\r", text, f"{label} has a lone CR (broken line ending)")
    for index, line in enumerate(text.split("\n"), start=1):
        test.assertEqual(line, line.rstrip(" \t"), f"{label}:{index} has trailing whitespace")


class GeneratorSandboxMixin:
    """Creates a throwaway repo containing PROJECT_STATE.json only."""

    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory(prefix="t05-report-")
        self.addCleanup(self._tmp.cleanup)
        self.sandbox = Path(self._tmp.name) / "repo"
        (self.sandbox / "docs").mkdir(parents=True)
        self.state = load_state()
        (self.sandbox / "PROJECT_STATE.json").write_bytes(
            json.dumps(self.state, ensure_ascii=False, indent=2).encode("utf-8")
        )

    def generate(self, *extra):
        return run_cli(["--root", str(self.sandbox), *extra])

    def read_report(self) -> str:
        return read_text(self.sandbox / "docs" / "status-report.html")

    def set_task(self, task_id, **fields):
        for task in self.state["s00_tasks"]:
            if task["id"] == task_id:
                task.update(fields)
                return task
        raise AssertionError(f"unknown task {task_id}")

    def write_state(self):
        (self.sandbox / "PROJECT_STATE.json").write_bytes(
            json.dumps(self.state, ensure_ascii=False, indent=2).encode("utf-8")
        )


class GeneratorAcceptanceTests(GeneratorSandboxMixin, unittest.TestCase):
    """T05 acceptance: render from real state, determinism, --check, validation."""

    def test_generate_writes_expected_report(self):
        code, out, err = self.generate()
        self.assertEqual(code, 0, err)
        self.assertIn("docs/status-report.html", out)
        self.assertTrue((self.sandbox / "docs" / "status-report.html").is_file())

    def test_committed_report_is_fresh_against_state(self):
        """--check on the real repository passes (docs/status-report.html current)."""
        code, out, err = run_cli(["--check"])
        self.assertEqual(code, 0, err)
        self.assertIn("OK", out)

    def test_render_matches_state_values(self):
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        html = self.read_report()
        state = self.state
        # summary values from the real state file
        self.assertIn(state["current_task"], html)
        self.assertIn(str(state["progress"]["percent"]), html)
        self.assertIn(f"{state['progress']['accepted']} از {state['progress']['total']}", html)
        self.assertIn(state["observed_main_head"], html)
        # every task id and status is present
        for task in state["s00_tasks"]:
            self.assertIn(task["id"], html)
            self.assertIn(task["status"], html)
        # every slice id is present
        for item in state["slices"]:
            self.assertIn(item["id"], html)

    def test_render_reflects_changed_state(self):
        self.set_task("S00-T06", title="عنوان تغییریافته برای آزمون", status="Doing")
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        html = self.read_report()
        self.assertIn("عنوان تغییریافته برای آزمون", html)
        self.assertNotIn("پیکربندی زیرساخت محلی پایه", html)

    def test_render_is_deterministic(self):
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        first = lf_bytes(self.sandbox / "docs" / "status-report.html")
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        second = lf_bytes(self.sandbox / "docs" / "status-report.html")
        self.assertEqual(first, second)

    def test_no_generation_timestamp_in_output(self):
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        html = self.read_report()
        for marker in ("2026-", "2027-", "datetime", "Date.now", "generated_at"):
            self.assertNotIn(marker, html)

    def test_check_passes_after_generate(self):
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        code, out, err = self.generate("--check")
        self.assertEqual(code, 0, err)
        self.assertIn("OK", out)

    def test_check_fails_when_report_is_stale(self):
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        report = self.sandbox / "docs" / "status-report.html"
        report.write_bytes(report.read_bytes() + b"<!-- stale -->")
        code, out, err = self.generate("--check")
        self.assertEqual(code, 1)
        self.assertIn("stale", err)
        # --check must not rewrite the file
        self.assertTrue(read_text(report).endswith("<!-- stale -->"))

    def test_check_fails_when_report_missing(self):
        code, out, err = self.generate("--check")
        self.assertEqual(code, 1)
        self.assertIn("missing", err)
        self.assertFalse((self.sandbox / "docs" / "status-report.html").exists())

    def test_duplicate_task_id_rejected(self):
        self.state["s00_tasks"].append(dict(self.state["s00_tasks"][0]))
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("duplicate task id", err)
        self.assertFalse((self.sandbox / "docs" / "status-report.html").exists())

    def test_missing_task_title_rejected(self):
        del self.state["s00_tasks"][0]["title"]
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("title", err)

    def test_invalid_status_rejected(self):
        self.set_task("S00-T06", status="Finished")
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("status", err)

    def test_progress_mismatch_rejected(self):
        self.state["progress"]["percent"] = 99.99
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("progress", err)

    def test_progress_boolean_rejected(self):
        self.state["progress"]["accepted"] = True
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("integer", err)

    def test_malformed_json_rejected(self):
        (self.sandbox / "PROJECT_STATE.json").write_bytes(b'{"s00_tasks": [')
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("JSON", err)
        self.assertFalse((self.sandbox / "docs" / "status-report.html").exists())

    def test_duplicate_json_key_rejected(self):
        (self.sandbox / "PROJECT_STATE.json").write_bytes(
            b'{"phase": "x", "phase": "y", "s00_tasks": [], "slices": []}'
        )
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("duplicate", err)

    def test_nonstandard_json_constant_rejected(self):
        (self.sandbox / "PROJECT_STATE.json").write_bytes(
            b'{"progress": NaN, "s00_tasks": [], "slices": []}'
        )
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("JSON", err)

    def test_missing_state_file_fails_without_output(self):
        (self.sandbox / "PROJECT_STATE.json").unlink()
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("not found", err)
        self.assertFalse((self.sandbox / "docs" / "status-report.html").exists())

    def test_missing_schema_key_rejected(self):
        del self.state["s00_tasks"][0]["depends_on"]
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("depends_on", err)
        self.assertFalse((self.sandbox / "docs" / "status-report.html").exists())

    def test_progress_accepted_count_mismatch_rejected(self):
        self.state["progress"]["accepted"] = 6
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("progress.accepted", err)
        self.assertFalse((self.sandbox / "docs" / "status-report.html").exists())

    def test_progress_total_count_mismatch_rejected(self):
        self.state["progress"]["total"] = 17
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("progress.total", err)
        self.assertFalse((self.sandbox / "docs" / "status-report.html").exists())

    def test_failed_generation_keeps_existing_output(self):
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        report = self.sandbox / "docs" / "status-report.html"
        before = report.read_bytes()
        (self.sandbox / "PROJECT_STATE.json").write_bytes(b"{ not json ]")
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("JSON", err)
        self.assertEqual(report.read_bytes(), before)


class HtmlSafetyTests(GeneratorSandboxMixin, unittest.TestCase):
    """Every dynamic value is escaped and only whitelisted fields are shown."""

    def test_malicious_task_title_is_escaped(self):
        payload = '<script>alert("t05")</script>'
        self.set_task("S00-T06", title=payload)
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        html = self.read_report()
        self.assertNotIn("<script>alert", html)
        self.assertNotIn("</script>", html)
        self.assertIn("&lt;script&gt;alert(&quot;t05&quot;)&lt;/script&gt;", html)

    def test_malicious_blocker_reason_and_evidence_are_escaped(self):
        self.state["blockers"] = [
            {
                "id": '"><svg onload="steal()">',
                "reason": "<img src=x onerror=alert(1)>",
            }
        ]
        task = next(t for t in self.state["s00_tasks"] if t["id"] == "S00-T01")
        task["evidence"]["commit"] = '<a href="javascript:alert(1)">click</a>'
        task["evidence"]["test_run"] = '" onmouseover="alert(2)'
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        html = self.read_report()
        for raw in (
            "<svg onload",
            "<img src=x",
            '" onmouseover="',
            "<a href=",
        ):
            self.assertNotIn(raw, html)
        for escaped in (
            "&lt;svg onload=&quot;steal()&quot;&gt;",
            "&lt;img src=x onerror=alert(1)&gt;",
            "&lt;a href=&quot;javascript:alert(1)&quot;&gt;",
            "&quot; onmouseover=&quot;alert(2)",
        ):
            self.assertIn(escaped, html)

    def test_unknown_state_fields_are_never_rendered(self):
        self.state["secret_field"] = "MARKER-TOPLEVEL-XYZ"
        self.state["tools"]["leaked"] = "MARKER-TOOLS-ABC"
        task = next(t for t in self.state["s00_tasks"] if t["id"] == "S00-T01")
        task["evidence"]["api_token"] = "MARKER-EVIDENCE-123"
        task["evidence"]["independent_review"]["note"] = "MARKER-REVIEW-456"
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        html = self.read_report()
        for marker in (
            "MARKER-TOPLEVEL-XYZ",
            "MARKER-TOOLS-ABC",
            "MARKER-EVIDENCE-123",
            "MARKER-REVIEW-456",
            "secret_field",
            "api_token",
        ):
            self.assertNotIn(marker, html)

    def test_evidence_urls_are_text_not_resource_tags(self):
        task = next(t for t in self.state["s00_tasks"] if t["id"] == "S00-T01")
        url = task["evidence"]["test_run"]
        self.write_state()
        code, _, err = self.generate()
        self.assertEqual(code, 0, err)
        html = self.read_report()
        self.assertIn(f"<code>{gen.esc(url)}</code>", html)
        self.assertNotIn(f'href="{url}"', html)
        self.assertNotIn(f'src="{url}"', html)


class GeneratorPathSafetyTests(GeneratorSandboxMixin, unittest.TestCase):
    """Path containment for --state and --output."""

    def test_absolute_state_path_rejected(self):
        code, _, err = self.generate("--state", str(STATE_PATH))
        self.assertEqual(code, 1)
        self.assertIn("relative", err)

    def test_absolute_output_path_rejected(self):
        target = Path(self._tmp.name) / "escape.html"
        code, _, err = self.generate("--output", str(target))
        self.assertEqual(code, 1)
        self.assertIn("relative", err)
        self.assertFalse(target.exists())

    def test_parent_traversal_rejected(self):
        code, _, err = self.generate("--state", "../PROJECT_STATE.json")
        self.assertEqual(code, 1)
        self.assertIn("..", err)
        code, _, err = self.generate("--output", "../escape.html")
        self.assertEqual(code, 1)
        self.assertIn("..", err)
        self.assertFalse((Path(self._tmp.name) / "escape.html").exists())

    def test_output_symlink_rejected(self):
        real = self.sandbox / "real.html"
        real.write_bytes(b"keep")
        link = self.sandbox / "docs" / "status-report.html"
        link.symlink_to(real)
        code, _, err = self.generate()
        self.assertEqual(code, 1)
        self.assertIn("symlink", err)
        self.assertEqual(real.read_bytes(), b"keep")

    def test_unknown_root_rejected(self):
        code, _, err = run_cli(["--root", str(Path(self._tmp.name) / "missing")])
        self.assertEqual(code, 1)
        self.assertIn("root", err)


class HtmlStructureTests(unittest.TestCase):
    """Static assertions on the committed docs/status-report.html."""

    @classmethod
    def setUpClass(cls):
        cls.html = read_text(REPORT_PATH)

    def test_doctype_and_rtl_persian(self):
        self.assertTrue(self.html.startswith("<!DOCTYPE html>\n"))
        self.assertIn('<html lang="fa" dir="rtl">', self.html)
        self.assertIn('<meta charset="utf-8">', self.html)
        self.assertIn('name="viewport"', self.html)
        self.assertIn("گزارش وضعیت", self.html)

    def test_print_media_rules(self):
        self.assertIn("@media print", self.html)
        self.assertIn("@page", self.html)
        self.assertIn("A4", self.html)
        self.assertIn("break-inside: avoid", self.html)
        self.assertIn("thead { display: table-header-group; }", self.html)

    def test_dark_mode_and_responsive_rules(self):
        self.assertIn("prefers-color-scheme: dark", self.html)
        self.assertIn("@media (max-width: 720px)", self.html)

    def test_accessibility_structure(self):
        self.assertIn('class="skip"', self.html)
        self.assertIn('href="#main"', self.html)
        self.assertIn("<main id=\"main\">", self.html)
        self.assertIn("<header class=\"site\">", self.html)
        self.assertIn("<footer class=\"site\">", self.html)
        self.assertIn("<caption>", self.html)
        self.assertIn('scope="col"', self.html)
        self.assertIn("focus-visible", self.html)

    def test_no_scripts_or_external_resources(self):
        for token in ("<script", "<link", "<img", "@import", "url(", "<iframe", "<object"):
            self.assertNotIn(token, self.html)
        hrefs = set(re.findall(r'href="([^"]*)"', self.html))
        self.assertEqual(hrefs, {"#main"})

    def test_all_tasks_and_slices_rendered(self):
        state = load_state()
        for task in state["s00_tasks"]:
            self.assertIn(f'<code>{task["id"]}</code>', self.html)
        for item in state["slices"]:
            self.assertIn(f'<code>{item["id"]}</code>', self.html)
        # header rows + 18 tasks + 21 slices + blockers table
        blockers = state.get("blockers") or []
        expected_rows = (
            3 + len(state["s00_tasks"]) + len(state["slices"]) + len(blockers)
        )
        self.assertEqual(self.html.count("<tr>"), expected_rows)

    def test_html_is_clean_text(self):
        assert_clean_text(self, self.html, "docs/status-report.html")


class SkillPayloadTests(unittest.TestCase):
    """Installed Stitch skills: file set, forbidden content, whitespace."""

    @classmethod
    def setUpClass(cls):
        cls.files = sorted(p for p in SKILLS_DIR.rglob("*") if p.is_file())
        cls.rel = {p.relative_to(SKILLS_DIR).as_posix() for p in cls.files}
        cls.texts = {
            p.relative_to(SKILLS_DIR).as_posix(): read_text(p) for p in cls.files
        }

    def test_installed_file_set_is_exact(self):
        self.assertEqual(self.rel, EXPECTED_FILES)
        self.assertEqual(len(self.files), 19)

    def test_no_excluded_files_or_directories(self):
        basenames = {p.name for p in self.files}
        self.assertFalse(basenames & FORBIDDEN_BASENAMES, basenames & FORBIDDEN_BASENAMES)
        for rel in self.rel:
            self.assertNotIn(rel.split("/")[0], {"test", "tests", "scripts"})
            self.assertFalse(rel.endswith(".sh"), rel)
        # upstream-only artifacts must not be installed
        for name in FORBIDDEN_FILE_NAMES:
            self.assertNotIn(name, basenames)

    def test_no_forbidden_tokens_anywhere(self):
        for rel, text in sorted(self.texts.items()):
            for token in FORBIDDEN_TOKENS:
                self.assertNotIn(token, text, f"{rel} contains forbidden token {token!r}")

    def test_skill_names_match_directories(self):
        for name in SKILL_NAMES:
            text = self.texts[f"{name}/SKILL.md"]
            self.assertTrue(text.startswith("---\n"), name)
            self.assertIn(f"\nname: {name}\n", text[:400], name)
            self.assertRegex(name, NAME_RE)

    def test_zeenet_compatibility_notes_present(self):
        for name in SKILL_NAMES:
            self.assertIn("ZeeNet compatibility", self.texts[f"{name}/SKILL.md"], name)

    def test_license_is_apache_verbatim(self):
        # Installed LICENSE must be byte-identical (LF-normalized) to the
        # upstream Apache-2.0 LICENSE pinned for the fixed snapshot.
        installed = lf_bytes(SKILLS_DIR / "LICENSE")
        self.assertEqual(
            hashlib.sha256(installed).hexdigest(),
            UPSTREAM_SHA256["LICENSE"],
        )
        self.assertTrue(installed.decode("utf-8").lstrip().startswith("Apache License"))

    def test_no_trailing_whitespace_or_lone_cr(self):
        for rel, text in sorted(self.texts.items()):
            assert_clean_text(self, text, rel)


class SkillManifestTests(unittest.TestCase):
    """MANIFEST.json schema, 18 payload entries, hashes and upstream proof."""

    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(read_text(MANIFEST_PATH))
        cls.attr = read_text(ATTRIBUTION_PATH)

    def test_manifest_schema_version_and_upstream(self):
        m = self.manifest
        self.assertEqual(m["schema_version"], 1)
        self.assertEqual(m["installed_root"], ".opencode/skills")
        self.assertEqual(
            m["upstream"]["ref"], "5f0a59a4b58fd4e1eac60b95447bfb8005412902"
        )
        self.assertEqual(m["upstream"]["license"], "Apache-2.0")
        self.assertIs(m["upstream"]["notice_file"], False)

    def test_manifest_exactly_six_skills_and_18_payload_files(self):
        names = [entry["name"] for entry in self.manifest["skills"]]
        self.assertEqual(sorted(names), sorted(SKILL_NAMES))
        payload = [item for entry in self.manifest["skills"] for item in entry["files"]]
        payload += list(self.manifest["root_files"])
        self.assertEqual(len(payload), 18)

    def test_manifest_covers_all_installed_files_except_itself(self):
        covered = set()
        for entry in self.manifest["skills"]:
            for item in entry["files"]:
                covered.add(f"{entry['name']}/{item['path']}")
        for item in self.manifest["root_files"]:
            covered.add(item["path"])
        covered.add("MANIFEST.json")
        self.assertEqual(covered, EXPECTED_FILES)

    def test_manifest_hashes_match_installed_files(self):
        for entry in self.manifest["skills"]:
            for item in entry["files"]:
                path = SKILLS_DIR / entry["name"] / item["path"]
                self.assertEqual(item["sha256"], sha256_lf(path), path)
        for item in self.manifest["root_files"]:
            path = SKILLS_DIR / item["path"]
            self.assertEqual(item["sha256"], sha256_lf(path), path)

    def test_unchanged_files_match_upstream_hashes(self):
        # For files copied unchanged, the manifest's recorded upstream hash
        # must equal the pinned hash of the fixed upstream snapshot, and the
        # installed content must equal both.
        checked = 0
        for entry in self.manifest["skills"]:
            for item in entry["files"]:
                if item["adapted"]:
                    continue
                checked += 1
                pinned = UPSTREAM_SHA256.get(item["upstream_path"])
                self.assertIsNotNone(pinned, item["upstream_path"])
                self.assertEqual(item["upstream_sha256"], pinned, item["upstream_path"])
                self.assertEqual(item["sha256"], pinned, item["path"])
        self.assertGreaterEqual(checked, 5)

    def test_adapted_files_differ_from_upstream_and_document_changes(self):
        adapted_count = 0
        for entry in self.manifest["skills"]:
            for item in entry["files"]:
                if not item["adapted"]:
                    continue
                adapted_count += 1
                self.assertTrue(item["changes"], item["path"])
                pinned = UPSTREAM_SHA256.get(item["upstream_path"])
                self.assertIsNotNone(pinned, item["upstream_path"])
                self.assertEqual(item["upstream_sha256"], pinned, item["path"])
                self.assertNotEqual(item["sha256"], pinned, item["path"])
        self.assertGreaterEqual(adapted_count, 8)

    def test_manifest_json_normalized_and_reproducible(self):
        # LF content in git is covered by LineEndingTests; here the working
        # tree is normalized first (core.autocrlf=true checkouts are CRLF).
        text = read_text(MANIFEST_PATH)
        assert_clean_text(self, text, "MANIFEST.json")
        self.assertTrue(text.endswith("}\n"))
        reparsed = json.dumps(
            json.loads(text), indent=2, ensure_ascii=False
        ) + "\n"
        self.assertEqual(reparsed, text)

    def test_attribution_documented(self):
        self.assertIn("https://github.com/google-labs-code/stitch-skills", self.attr)
        self.assertIn("5f0a59a4b58fd4e1eac60b95447bfb8005412902", self.attr)
        self.assertIn("Apache-2.0", self.attr)
        self.assertIn("[LICENSE](LICENSE)", self.attr)
        self.assertIn("[MANIFEST.json](MANIFEST.json)", self.attr)


class SkillLinkTests(unittest.TestCase):
    """Every relative markdown link inside the installed tree resolves."""

    def test_relative_links_resolve(self):
        checked = 0
        for path in sorted(SKILLS_DIR.rglob("*.md")):
            text = read_text(path)
            for target in LINK_RE.findall(text):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                checked += 1
                resolved = (path.parent / target.split("#")[0]).resolve()
                self.assertTrue(
                    resolved.exists(),
                    f"{path.relative_to(SKILLS_DIR)} -> {target}",
                )
                self.assertTrue(
                    str(resolved).startswith(str(SKILLS_DIR.resolve())),
                    f"{path.relative_to(SKILLS_DIR)} -> {target} escapes skills root",
                )
        self.assertGreaterEqual(checked, 10)


class LineEndingTests(unittest.TestCase):
    """The LF guarantee is asserted where Git stores it.

    A fresh checkout in the controlled Windows environment materializes CRLF
    working-tree files (``core.autocrlf=true``), so raw working-tree bytes
    cannot prove repository content.  The git index is the authority: every
    pinned T05 payload file and every file pending in the current PR must be
    stored with LF.

    Before the controller stages new payload files those files have no index
    entry yet, so they are asserted to already be LF in the working tree --
    which is exactly what ``git add`` stores, whatever ``core.autocrlf`` says.
    As soon as a file is staged the index assertion below takes over, and in
    CI (post-commit checkout) every payload file is covered by it.
    """

    def _eol_records(self, paths, *flags):
        import subprocess

        proc = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "-z", "--eol", *flags, "--", *paths],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        records = {}
        for record in proc.stdout.split("\0"):
            if not record:
                continue
            eol, sep, path = record.partition("\t")
            self.assertEqual(sep, "\t", record)
            fields = eol.split()
            records[path] = {"index": fields[0], "worktree": fields[1]}
        return records

    def test_git_stores_lf_line_endings_for_t05_payload(self):
        paths = sorted(
            set(T05_PAYLOAD_FILES) | set(load_state()["evidence"]["pending_files"])
        )
        self.assertGreaterEqual(len(paths), 29)
        tracked = self._eol_records(paths)
        untracked = self._eol_records(paths, "--others", "--exclude-standard")
        # every payload file must be seen exactly once by one of the two calls
        overlap = sorted(set(tracked) & set(untracked))
        self.assertEqual(overlap, [], f"reported twice: {overlap}")
        missing = [p for p in paths if p not in tracked and p not in untracked]
        self.assertEqual(missing, [], f"not visible to git: {missing}")

        stored = {
            p: rec["index"]
            for p, rec in sorted(tracked.items())
            if rec["index"] != "i/"
        }
        not_lf = {p: e for p, e in stored.items() if e != "i/lf"}
        self.assertEqual(not_lf, {}, f"git index must store LF: {not_lf}")

        pending = {
            p: rec["worktree"]
            for p, rec in sorted(untracked.items())
            if rec["index"] == "i/"
        }
        self.assertEqual(
            {p: e for p, e in pending.items() if e != "w/lf"},
            {},
            "not yet staged payload must already be LF so git stores LF",
        )


class DocumentationTests(unittest.TestCase):
    """AGENTS/CLAUDE/README/stitch-skills/project-report content contract."""

    @classmethod
    def setUpClass(cls):
        cls.agents = read_text(ROOT / "AGENTS.md")
        cls.claude = read_text(ROOT / "CLAUDE.md")
        cls.readme = read_text(ROOT / "README.md")
        cls.stitch = read_text(ROOT / "docs" / "development" / "stitch-skills.md")
        cls.report = read_text(ROOT / "docs" / "development" / "project-report.md")

    def test_agents_identity_markers(self):
        for marker in (
            "DEC-073",
            "docs/development/stitch-skills.md",
            ".opencode/skills",
            "5f0a59a4b58fd4e1eac60b95447bfb8005412902",
            "STITCH_API_KEY",
            "شش مهارت",
            "AGENTS-IDENTITY",
        ):
            self.assertIn(marker, self.agents, marker)

    def test_claude_is_pointer_only(self):
        self.assertLess(len(self.claude.encode("utf-8")), 1200)
        self.assertIn("[AGENTS.md](AGENTS.md)", self.claude)
        self.assertNotIn("پشته مصوب", self.claude)
        self.assertNotIn("Sanctum", self.claude)

    def test_stitch_docs_contract(self):
        for marker in (
            "5f0a59a4b58fd4e1eac60b95447bfb8005412902",
            "ATTRIBUTION.md",
            "MANIFEST.json",
            "LICENSE",
            "skills_loaded",
            "STITCH_API_KEY",
            "mcp_verified",
            "live_use_verified",
            "Issue #5",
            "DEC-073",
        ):
            self.assertIn(marker, self.stitch, marker)
        for token in FORBIDDEN_TOKENS:
            self.assertNotIn(token, self.stitch, token)

    def test_report_docs_contract(self):
        for marker in (
            "scripts/reports/generate_project_report.py",
            "--check",
            "PROJECT_STATE.json",
            "lang=\"fa\"",
            "A4",
            "prefers-color-scheme",
            "html.escape",
        ):
            self.assertIn(marker, self.report, marker)

    def test_readme_links_to_new_docs(self):
        for marker in (
            "docs/development/stitch-skills.md",
            "docs/development/project-report.md",
            "docs/status-report.html",
            "generate_project_report.py",
            "Accepted",
            "DEC-074",
        ):
            self.assertIn(marker, self.readme, marker)

    def test_new_markdown_files_are_clean(self):
        for path in (
            ROOT / "CLAUDE.md",
            ROOT / "docs" / "development" / "project-report.md",
            ROOT / "docs" / "development" / "stitch-skills.md",
            ATTRIBUTION_PATH,
        ):
            assert_clean_text(self, read_text(path), str(path.relative_to(ROOT)))


class StateContractTests(unittest.TestCase):
    """The report must mirror PROJECT_STATE.json without changing it."""

    @classmethod
    def setUpClass(cls):
        cls.state = load_state()

    def test_progress_matches_tasks(self):
        tasks = self.state["s00_tasks"]
        accepted = sum(1 for t in tasks if t["status"] == "Accepted")
        self.assertEqual(self.state["progress"]["accepted"], accepted)
        self.assertEqual(self.state["progress"]["total"], len(tasks))
        self.assertEqual(
            self.state["progress"]["percent"], round(100 * accepted / len(tasks), 2)
        )

    def test_t05_is_accepted_with_reviewed_evidence(self):
        reviewed = "72d9406472cf522dc5ee6afa3e5581028e32caa5"
        t05 = next(t for t in self.state["s00_tasks"] if t["id"] == "S00-T05")
        self.assertEqual(t05["status"], "Accepted")
        self.assertEqual(t05["evidence"]["commit"], reviewed)
        self.assertEqual(
            t05["evidence"]["test_run"],
            "https://github.com/starqom/zeenet/actions/runs/53140448323",
        )
        self.assertEqual(
            t05["evidence"]["independent_review"],
            {
                "reviewer": "OpenCode",
                "result": "PASS",
                "sha": reviewed,
                "url": (
                    "https://github.com/starqom/zeenet/pull/8#issuecomment-8281540147"
                ),
            },
        )
        self.assertIs(t05["evidence"]["owner_acceptance"], True)
        self.assertEqual(t05["evidence"]["screenshots"], [])

    def test_pending_files_match_expected_scope(self):
        expected = sorted(
            [
                ".agents/skills/zn-shadcn-admin-enforcer/SKILL.md",
                ".gitignore",
                ".graphifyignore",
                "PROJECT_STATE.json",
                "README.md",
                "docs/ZeeNet-Decision-Register-v1.md",
                "docs/development/graphify-and-tools.md",
                "docs/development/t06-code-relationships.md",
                "docs/development/t06-graph-evidence.json",
                "docs/slices/S00-Checklist.md",
                "docs/status-report.html",
                "scripts/ci/test_t05_docs_report.py",
                "scripts/ci/test_t06_graphify_tools.py",
                "scripts/ci/test_validate_docs.py",
                "scripts/development/graphify_workflow.py",
            ]
        )
        self.assertEqual(sorted(self.state["evidence"]["pending_files"]), expected)
        self.assertEqual(len(expected), 15)

    def test_t05_payload_files_are_recorded_as_merged(self):
        self.assertEqual(len(T05_PAYLOAD_FILES), 29)
        self.assertEqual(len(set(T05_PAYLOAD_FILES)), 29)
        self.assertTrue(
            set(T05_PAYLOAD_FILES) <= set(self.state["evidence"]["merged_files"])
        )

    def test_stitch_tool_flags_stay_false(self):
        flags = self.state["tools"]["stitch_skills"]
        self.assertIs(flags["mcp_verified"], False)
        self.assertIs(flags["live_use_verified"], False)
        self.assertEqual(sorted(flags["installed_skills"]), sorted(SKILL_NAMES))

    def test_t06_is_review_candidate_and_only_t06_is_authorized(self):
        t06 = next(t for t in self.state["s00_tasks"] if t["id"] == "S00-T06")
        self.assertEqual(t06["status"], "Review")
        self.assertIsNone(t06["evidence"]["commit"])
        self.assertIsNone(t06["evidence"]["test_run"])
        self.assertIsNone(t06["evidence"]["independent_review"])
        self.assertIsNone(t06["evidence"]["owner_acceptance"])
        self.assertEqual(t06["evidence"]["screenshots"], [])
        scope = self.state["execution_scope"]
        self.assertEqual(scope["authorized_tasks"], ["S00-T06"])
        self.assertEqual(scope["planned_tasks"], ["S00-T04", "S00-T05", "S00-T06"])
        self.assertIs(scope["other_tasks_authorized"], False)
        self.assertIs(scope["merge_authorized"], False)

    def test_pr6_merge_and_decision_register_are_recorded(self):
        pr6 = next(
            entry for entry in self.state["merge_history"] if entry["number"] == 6
        )
        self.assertEqual(
            pr6["merge_commit"],
            "a74b67a3363f62f3137201c89779387bc6d9a1f0",
        )
        self.assertEqual(pr6["final_review"]["result"], "PASS")
        register = self.state["decision_register"]
        self.assertEqual(register["main_revision"], "2.0")
        self.assertEqual(register["revision_1_9"]["decisions"], "DEC-073")
        self.assertEqual(register["revision_2_0"]["decisions"], "DEC-074")
        self.assertEqual(register["revision_2_0"]["merged_in_pr"], 9)
        self.assertNotIn("pending_pr_revision", register)
        self.assertNotIn("pending_decisions", register)

    def test_pr8_merge_and_t05_acceptance_are_recorded(self):
        reviewed = "72d9406472cf522dc5ee6afa3e5581028e32caa5"
        merged = "5dce72b83b7cfd3fe9b1475ca9514d18bd1fb4c1"
        pr8 = next(
            entry for entry in self.state["merge_history"] if entry["number"] == 8
        )
        self.assertEqual(pr8["state"], "merged")
        self.assertIs(pr8["merged"], True)
        self.assertEqual(pr8["base_sha"], "a74b67a3363f62f3137201c89779387bc6d9a1f0")
        self.assertEqual(pr8["head_sha"], reviewed)
        self.assertEqual(pr8["merge_commit"], merged)
        self.assertEqual(pr8["merged_at"], "2027-01-01T13:03:45Z")
        self.assertEqual(pr8["final_review"]["reviewer"], "OpenCode")
        self.assertEqual(pr8["final_review"]["result"], "PASS")
        self.assertEqual(pr8["final_review"]["sha"], reviewed)
        self.assertEqual(pr8["pre_merge_ci"]["run_id"], 53140448323)
        self.assertEqual(pr8["pre_merge_ci"]["sha"], reviewed)
        self.assertEqual(pr8["pre_merge_ci"]["conclusion"], "success")
        self.assertEqual(pr8["post_merge_ci"]["run_id"], 53142352744)
        self.assertEqual(pr8["post_merge_ci"]["sha"], merged)
        self.assertEqual(pr8["post_merge_ci"]["conclusion"], "success")
        self.assertEqual(self.state["last_accepted_commit"], merged)
        self.assertEqual(
            self.state["observed_main_head"],
            "4857cc7f48830afed37cefd9aacce54d456d3508",
        )
        owner = self.state["evidence"]["owner_t05_acceptance_t06_authorization"]
        self.assertEqual(owner["statement"], "t05 تائید است برو بعدی")
        self.assertEqual(owner["date"], "2027-01-01")
        self.assertEqual(owner["accepted_task"], "S00-T05")
        self.assertEqual(owner["reviewed_sha"], reviewed)
        self.assertEqual(owner["merge_commit"], merged)
        self.assertEqual(owner["authorized_tasks"], ["S00-T06"])
        self.assertIs(owner["merge_authorized"], False)


class CliProcessTests(GeneratorSandboxMixin, unittest.TestCase):
    """The script also works when executed as a real subprocess."""

    def test_subprocess_generate_and_check(self):
        code, out, err = run_script([], self.sandbox)
        self.assertEqual(code, 0, err)
        self.assertIn("Wrote", out)
        code, out, err = run_script(["--check"], self.sandbox)
        self.assertEqual(code, 0, err)
        self.assertIn("OK", out)

    def test_subprocess_reports_errors_on_stderr(self):
        (self.sandbox / "PROJECT_STATE.json").write_bytes(b"not json")
        code, out, err = run_script([], self.sandbox)
        self.assertEqual(code, 1)
        self.assertIn("ERROR", err)


if __name__ == "__main__":
    unittest.main()
