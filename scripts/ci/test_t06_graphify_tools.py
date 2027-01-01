"""S00-T06 tests: tool provenance, Graphify workflow, exclusions and enforcer skill.

Standard library only. All generated test graphs and secret-shaped probes live
inside TemporaryDirectory; no test reads or writes credentials and no test
requires the external Graphify executable to be installed.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "development"))

import graphify_workflow as workflow  # noqa: E402

STATE_PATH = ROOT / "PROJECT_STATE.json"
EVIDENCE_PATH = ROOT / "docs" / "development" / "t06-graph-evidence.json"
TOOLS_DOC = ROOT / "docs" / "development" / "graphify-and-tools.md"
RELATIONSHIPS_DOC = ROOT / "docs" / "development" / "t06-code-relationships.md"
SKILL_PATH = (
    ROOT / ".agents" / "skills" / "zn-shadcn-admin-enforcer" / "SKILL.md"
)


def read_text(path: Path) -> str:
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def load_json(path: Path):
    return json.loads(read_text(path))


class ToolProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = load_json(EVIDENCE_PATH)
        cls.doc = read_text(TOOLS_DOC)

    def test_graphify_version_source_and_license_are_recorded(self):
        graphify = self.evidence["tools"]["graphify"]
        self.assertEqual(graphify["package"], "graphifyy")
        self.assertEqual(graphify["version"], "0.9.112")
        self.assertEqual(graphify["cli_version"], "0.9.112")
        self.assertEqual(
            graphify["source"], "https://github.com/Graphify-Labs/graphify"
        )
        self.assertEqual(graphify["license_expression"], "Apache-2.0")
        self.assertEqual(
            graphify["license_files"], ["LICENSE", "LICENSE-MIT", "NOTICE"]
        )
        self.assertTrue(graphify["available"])
        self.assertIs(graphify["executed"], True)
        for marker in (
            "graphifyy",
            "0.9.112",
            "https://github.com/Graphify-Labs/graphify",
            "Apache-2.0",
            "LICENSE-MIT",
            "NOTICE",
        ):
            self.assertIn(marker, self.doc, marker)

    def test_absent_tools_are_explicit_and_not_claimed_as_executed(self):
        unslop = self.evidence["tools"]["unslop"]
        self.assertIs(unslop["available"], False)
        self.assertIs(unslop["executed"], False)
        self.assertIsNone(unslop["version"])
        self.assertIsNone(unslop["license"])
        enforcer = self.evidence["tools"]["zn-shadcn-admin-enforcer"]
        self.assertIs(enforcer["available"], False)
        self.assertIs(enforcer["executed"], False)
        self.assertEqual(
            enforcer["dedicated_skill"],
            ".agents/skills/zn-shadcn-admin-enforcer/SKILL.md",
        )
        for marker in ("unslop", "zn-shadcn-admin-enforcer", "اجرا نشد", "در دسترس نیست"):
            self.assertIn(marker, self.doc, marker)
        self.assertIsNone(unslop["version"])
        self.assertIsNone(unslop["license"])

    def test_token_cost_and_unmeasured_money_cost_are_honest(self):
        self.assertEqual(self.evidence["cost"]["status"], "در دسترس نیست")
        self.assertEqual(
            self.evidence["cost"]["token_usage"],
            {
                "graphify_input_tokens": 0,
                "graphify_output_tokens": 0,
                "note": "code-only AST extraction and local no-label clustering; no LLM call",
            },
        )
        for run_name in ("initial", "update"):
            self.assertEqual(
                self.evidence["graphify_runs"][run_name]["token_cost"],
                {"input_tokens": 0, "output_tokens": 0},
            )


class IgnoreConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patterns = workflow.load_ignore_patterns(ROOT)

    def test_required_ignore_rules_exist_and_match(self):
        self.assertEqual(workflow.validate_ignore_file(ROOT), self.patterns)
        self.assertEqual(workflow.secret_exclusion_errors(ROOT), [])
        self.assertIn("graphify-out/", read_text(ROOT / ".gitignore"))

    def test_secret_and_generated_paths_are_ignored_but_code_is_not(self):
        ignored = (
            ".env",
            ".env.local",
            ".env.production",
            "config/.env",
            "deploy/server.key",
            "certs/public.pem",
            "certs/client.p12",
            "home/.ssh/id_rsa",
            "home/.gnupg/private-keys-v1.d/x",
            "cloud/.aws/credentials",
            "home/.config/gcloud/credentials.json",
            "config/.npmrc",
            "graphify-out/graph.json",
            ".opencode/skills/shadcn-ui/SKILL.md",
            "ui/zeenet-v3/assets/app.js",
            "docs/status-report.html",
        )
        for path in ignored:
            self.assertTrue(workflow.is_ignored(path, self.patterns), path)
        for path in (
            "scripts/ci/validate_docs.py",
            "scripts/development/graphify_workflow.py",
            "scripts/reports/generate_project_report.py",
            "PROJECT_STATE.json",
            "compose.yaml",
            ".github/workflows/docs-ci.yml",
        ):
            self.assertFalse(workflow.is_ignored(path, self.patterns), path)

    def test_generated_output_is_ignored_by_git(self):
        proc = subprocess.run(
            ["git", "-C", str(ROOT), "check-ignore", "-q", "graphify-out/graph.json"]
        )
        self.assertEqual(proc.returncode, 0)
        tracked = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files"], text=True, encoding="utf-8"
        ).splitlines()
        self.assertFalse(
            [path for path in tracked if path.startswith("graphify-out/")]
        )


class WorkflowCommandTests(unittest.TestCase):
    def test_commands_are_code_only_and_never_call_llm_labeling(self):
        extract = workflow.extract_command("graphify")
        update = workflow.update_command("graphify")
        cluster = workflow.cluster_command("graphify")
        self.assertIn("--code-only", extract)
        self.assertIn("--no-cluster", extract)
        self.assertIn("--force", extract)
        self.assertIn("--no-cluster", update)
        self.assertIn("--force", update)
        self.assertIn("--no-label", cluster)
        self.assertIn("--no-viz", cluster)
        for command in (extract, update, cluster):
            self.assertNotIn("--backend", command)
            self.assertNotIn("--model", command)
            self.assertNotIn("label", command)

    def test_verify_accepts_valid_synthetic_graph(self):
        with tempfile.TemporaryDirectory(prefix="t06-graph-ok-") as tmp:
            root = Path(tmp)
            shutil.copy2(ROOT / ".graphifyignore", root / ".graphifyignore")
            graph_dir = root / "graphify-out"
            graph_dir.mkdir()
            graph = {
                "nodes": [
                    {
                        "id": "validate",
                        "source_file": "scripts/ci/validate_docs.py",
                        "community": 1,
                    }
                ],
                "links": [
                    {
                        "source": "a",
                        "target": "b",
                        "source_file": "scripts/ci/validate_docs.py",
                    }
                ],
            }
            (graph_dir / "graph.json").write_text(
                json.dumps(graph), encoding="utf-8", newline="\n"
            )
            (graph_dir / "manifest.json").write_text(
                json.dumps({"scripts/ci/validate_docs.py": {}}),
                encoding="utf-8",
                newline="\n",
            )
            (graph_dir / "GRAPH_REPORT.md").write_text(
                "# Report\n\n- Token cost: 0 input · 0 output\n",
                encoding="utf-8",
                newline="\n",
            )
            summary = workflow.verify_graph_artifacts(root)
            self.assertEqual(summary["nodes"], 1)
            self.assertEqual(summary["links"], 1)
            self.assertEqual(summary["manifest_files"], 1)
            self.assertEqual(summary["communities"], 1)
            self.assertEqual(
                summary["token_cost"], {"input_tokens": 0, "output_tokens": 0}
            )
            self.assertEqual(summary["forbidden_paths"], [])

    def test_verify_rejects_excluded_paths_and_synthetic_marker(self):
        with tempfile.TemporaryDirectory(prefix="t06-graph-leak-") as tmp:
            root = Path(tmp)
            shutil.copy2(ROOT / ".graphifyignore", root / ".graphifyignore")
            graph_dir = root / "graphify-out"
            graph_dir.mkdir()
            graph = {
                "nodes": [{"id": "x", "source_file": "scripts/ci/validate_docs.py"}],
                "links": [],
            }
            (graph_dir / "graph.json").write_text(
                json.dumps(graph), encoding="utf-8", newline="\n"
            )
            (graph_dir / "manifest.json").write_text(
                json.dumps({".env": {}}), encoding="utf-8", newline="\n"
            )
            (graph_dir / "GRAPH_REPORT.md").write_text(
                "- Token cost: 0 input · 0 output\n", encoding="utf-8", newline="\n"
            )
            with self.assertRaises(workflow.WorkflowError) as ctx:
                workflow.verify_graph_artifacts(root)
            self.assertIn(".env", str(ctx.exception))

            (graph_dir / "manifest.json").write_text(
                json.dumps({"scripts/ci/validate_docs.py": {}}),
                encoding="utf-8",
                newline="\n",
            )
            graph["nodes"].append(
                {"id": "leak", "source_file": ".opencode/skills/shadcn-ui/SKILL.md"}
            )
            (graph_dir / "graph.json").write_text(
                json.dumps(graph), encoding="utf-8", newline="\n"
            )
            with self.assertRaises(workflow.WorkflowError):
                workflow.verify_graph_artifacts(root)

            graph["nodes"].pop()
            (graph_dir / "graph.json").write_text(
                json.dumps(graph), encoding="utf-8", newline="\n"
            )
            summary = workflow.verify_graph_artifacts(
                root, forbid_text=["T06_SYNTHETIC_SECRET_MARKER"]
            )
            self.assertEqual(summary["nodes"], 1)
            graph["nodes"][0]["note"] = "T06_SYNTHETIC_SECRET_MARKER"
            (graph_dir / "graph.json").write_text(
                json.dumps(graph), encoding="utf-8", newline="\n"
            )
            with self.assertRaises(workflow.WorkflowError) as ctx:
                workflow.verify_graph_artifacts(
                    root, forbid_text=["T06_SYNTHETIC_SECRET_MARKER"]
                )
            self.assertIn("forbidden text", str(ctx.exception))
            graph["nodes"][0].pop("note")
            (graph_dir / "graph.json").write_text(
                json.dumps(graph), encoding="utf-8", newline="\n"
            )
            (graph_dir / "manifest.json").write_text(
                json.dumps(
                    {"scripts/ci/validate_docs.py": {"note": "T06_SYNTHETIC_SECRET_MARKER"}}
                ),
                encoding="utf-8",
                newline="\n",
            )
            with self.assertRaises(workflow.WorkflowError) as ctx:
                workflow.verify_graph_artifacts(
                    root, forbid_text=["T06_SYNTHETIC_SECRET_MARKER"]
                )
            self.assertIn("forbidden text", str(ctx.exception))

    def test_verify_rejects_private_key_marker(self):
        with tempfile.TemporaryDirectory(prefix="t06-graph-key-") as tmp:
            root = Path(tmp)
            shutil.copy2(ROOT / ".graphifyignore", root / ".graphifyignore")
            graph_dir = root / "graphify-out"
            graph_dir.mkdir()
            graph = {
                "nodes": [
                    {
                        "id": "x",
                        "source_file": "scripts/ci/validate_docs.py",
                        "note": "-----BEGIN PRIVATE KEY-----",
                    }
                ],
                "links": [],
            }
            (graph_dir / "graph.json").write_text(
                json.dumps(graph), encoding="utf-8", newline="\n"
            )
            (graph_dir / "manifest.json").write_text(
                json.dumps({"scripts/ci/validate_docs.py": {}}),
                encoding="utf-8",
                newline="\n",
            )
            (graph_dir / "GRAPH_REPORT.md").write_text(
                "- Token cost: 0 input · 0 output\n", encoding="utf-8", newline="\n"
            )
            with self.assertRaises(workflow.WorkflowError) as ctx:
                workflow.verify_graph_artifacts(root)
            self.assertIn("private-key", str(ctx.exception))


class EvidenceAndReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = load_json(EVIDENCE_PATH)
        cls.docs = read_text(TOOLS_DOC)
        cls.relationships = read_text(RELATIONSHIPS_DOC)

    def test_initial_and_update_runs_are_real_and_bounded(self):
        initial = self.evidence["graphify_runs"]["initial"]
        update = self.evidence["graphify_runs"]["update"]
        for run in (initial, update):
            self.assertGreater(run["nodes"], 0)
            self.assertGreater(run["links"], 0)
            self.assertGreater(run["manifest_files"], 0)
            self.assertEqual(run["forbidden_paths"], [])
            self.assertEqual(
                run["token_cost"], {"input_tokens": 0, "output_tokens": 0}
            )
        self.assertEqual(initial["source_files"], sorted(initial["source_files"]))
        self.assertEqual(update["source_files"], sorted(update["source_files"]))
        self.assertIn(
            "scripts/ci/test_t06_graphify_tools.py", update["source_files"]
        )
        self.assertNotIn(
            "scripts/ci/test_t06_graphify_tools.py", initial["source_files"]
        )
        self.assertGreaterEqual(update["nodes"], initial["nodes"])
        self.assertEqual(update["forbidden_paths"], [])

    def test_graph_sources_exclude_secrets_skills_and_legacy_ui(self):
        update = self.evidence["graphify_runs"]["update"]
        for source in update["source_files"]:
            self.assertFalse(source.startswith(".opencode/skills/"), source)
            self.assertFalse(source.startswith("ui/zeenet-v3/"), source)
            self.assertFalse(source.startswith("graphify-out/"), source)
            self.assertNotIn(".env", Path(source).name, source)
        for excluded in (".env.example", ".opencode/skills", "ui/zeenet-v3"):
            self.assertIn(excluded, self.docs)

    def test_relationship_review_records_queries_and_inferred_edges(self):
        review = self.evidence["relationship_review"]
        self.assertGreaterEqual(len(review["queries"]), 3)
        commands = " ".join(item["command"] for item in review["queries"])
        for verb in ("query", "explain", "path"):
            self.assertIn(verb, commands)
        for item in review["queries"]:
            self.assertTrue(item["command"].strip())
            self.assertTrue(item["finding"].strip())
        self.assertGreaterEqual(len(review["inferred_links_reviewed"]), 1)
        for link in review["inferred_links_reviewed"]:
            self.assertEqual(link["confidence"], "INFERRED")
            self.assertTrue(link["assessment"].strip())
        for verb in ("query", "explain", "path", "INFERRED"):
            self.assertIn(verb, self.relationships)
        for path in (
            review["evidence"],
            review["workflow"],
            review["dedicated_skill"],
        ):
            self.assertTrue((ROOT / path).is_file(), path)

    def test_evidence_is_clean_text_and_references_existing_files(self):
        for path in (EVIDENCE_PATH, TOOLS_DOC, RELATIONSHIPS_DOC, SKILL_PATH):
            text = read_text(path)
            self.assertNotIn("\r", text, str(path))
            for index, line in enumerate(text.split("\n"), start=1):
                self.assertEqual(
                    line,
                    line.rstrip(" \t"),
                    f"{path.relative_to(ROOT)}:{index} trailing whitespace",
                )
        for rel in self.evidence["documents"]:
            self.assertTrue((ROOT / rel).is_file(), rel)


class DedicatedSkillAndStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.state = load_json(STATE_PATH)
        cls.skill = read_text(SKILL_PATH)
        cls.docs = read_text(TOOLS_DOC)

    def test_dedicated_enforcer_skill_is_a_real_local_skill(self):
        self.assertTrue(self.skill.startswith("---\n"))
        head = self.skill.split("---\n", 2)[1]
        self.assertIn("name: zn-shadcn-admin-enforcer\n", head)
        self.assertIn("description:", head)
        for marker in (
            "6cef976363b88a997c375f40c2a029d8a8006bba",
            "shadcn-admin",
            "RTL",
            "Vazirmatn",
            "OPEN-012",
            "DEC-070",
            "grants no permission",
            "Stitch",
        ):
            self.assertIn(marker, self.skill, marker)
        self.assertIn(
            ".agents/skills/zn-shadcn-admin-enforcer/SKILL.md", self.docs
        )
        self.assertIn("اسکیل اختصاصی محلی", self.docs)
        self.assertFalse(
            (ROOT / ".opencode" / "skills" / "zn-shadcn-admin-enforcer").exists()
        )

    def test_t06_is_review_candidate_without_acceptance_claims(self):
        task = next(
            row for row in self.state["s00_tasks"] if row["id"] == "S00-T06"
        )
        self.assertEqual(task["status"], "Review")
        for field in ("commit", "test_run", "independent_review", "owner_acceptance"):
            self.assertIsNone(task["evidence"][field], field)
        self.assertEqual(task["evidence"]["screenshots"], [])
        scope = self.state["execution_scope"]
        self.assertEqual(scope["authorized_tasks"], ["S00-T06"])
        self.assertIs(scope["merge_authorized"], False)
        self.assertEqual(self.state["working_branch"], "slice/S00-T06-graphify-tooling")

    def test_tools_and_cost_evidence_match_state(self):
        self.assertEqual(self.state["tools"]["graphify"]["version"], "0.9.112")
        self.assertEqual(
            self.state["tools"]["graphify"]["license"], "Apache-2.0"
        )
        self.assertIs(self.state["tools"]["unslop"]["available"], False)
        self.assertIs(
            self.state["tools"]["zn_shadcn_admin_enforcer"]["available"], False
        )
        self.assertEqual(
            self.state["tools"]["zn_shadcn_admin_enforcer"]["dedicated_skill"],
            ".agents/skills/zn-shadcn-admin-enforcer/SKILL.md",
        )
        self.assertEqual(
            self.state["evidence"]["t06"]["cost"], "در دسترس نیست"
        )
        self.assertEqual(
            self.state["evidence"]["t06"]["token_usage"]["graphify_input_tokens"],
            0,
        )
        self.assertIs(self.state["tools"]["stitch_skills"]["mcp_verified"], False)
        self.assertIs(self.state["tools"]["stitch_skills"]["live_use_verified"], False)

    def test_pr9_merge_and_register_revision_2_are_recorded(self):
        pr9 = next(
            entry for entry in self.state["merge_history"] if entry["number"] == 9
        )
        self.assertEqual(
            pr9["merge_commit"], "4857cc7f48830afed37cefd9aacce54d456d3508"
        )
        self.assertEqual(
            pr9["head_sha"], "24b36c15f9ded9074c03631f5c90657521079811"
        )
        self.assertEqual(pr9["final_review"]["reviewer"], "OpenCode")
        self.assertEqual(pr9["final_review"]["result"], "PASS")
        self.assertEqual(pr9["pre_merge_ci"]["run_id"], 53144800002)
        self.assertEqual(pr9["post_merge_ci"]["run_id"], 53145762608)
        register = self.state["decision_register"]
        self.assertEqual(register["main_revision"], "2.0")
        self.assertEqual(register["revision_2_0"]["decisions"], "DEC-074")
        self.assertEqual(register["revision_2_0"]["merged_in_pr"], 9)
        self.assertNotIn("pending_pr_revision", register)


if __name__ == "__main__":
    unittest.main()
