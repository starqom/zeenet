"""S00-T06: reproducible Graphify code-only graph workflow and safety checks.

Standard library only. The workflow never invokes semantic LLM extraction or
LLM community labeling: it uses ``--code-only`` AST extraction and local
``--no-label`` clustering. Generated files stay in ``graphify-out/`` (ignored
by Git); only the resulting summary and review notes belong in tracked docs.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GRAPH_DIR = "graphify-out"
REQUIRED_IGNORE_PATTERNS = (
    ".git/",
    "graphify-out/",
    ".env",
    ".env.*",
    ".npmrc",
    ".pypirc",
    ".netrc",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.crt",
    "*.cer",
    "*.p8",
    "*.der",
    "*.jks",
    "*.keystore",
    "*.ppk",
    "id_rsa*",
    "id_ed25519*",
    "id_ecdsa*",
    "id_dsa*",
    ".ssh/",
    ".gnupg/",
    ".aws/",
    ".azure/",
    ".config/gcloud/",
    ".opencode/skills/",
    "ui/zeenet-v3/",
    "docs/status-report.html",
    "zeenet-comprehensive-wbs.html",
)


class WorkflowError(RuntimeError):
    """Raised when a graph command or verification gate fails."""


def normalize_rel(value: str) -> str:
    """Normalize a repository-relative path to POSIX separators."""
    value = str(value).replace("\\", "/")
    while value.startswith("./"):
        value = value[2:]
    return value.rstrip("/")


def load_ignore_patterns(root: Path) -> list[str]:
    path = root / ".graphifyignore"
    if not path.is_file() or path.is_symlink():
        raise WorkflowError(".graphifyignore is missing or is a symlink")
    patterns = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        patterns.append(line)
    if not patterns:
        raise WorkflowError(".graphifyignore contains no patterns")
    return patterns


def validate_ignore_file(root: Path) -> list[str]:
    patterns = load_ignore_patterns(root)
    missing = [
        item for item in REQUIRED_IGNORE_PATTERNS if item not in patterns
    ]
    if missing:
        raise WorkflowError(
            "missing required .graphifyignore patterns: " + ", ".join(missing)
        )
    return patterns


def is_ignored(rel_path: str, patterns: list[str]) -> bool:
    """Match the subset of ignore syntax used by this repository's file."""
    rel = normalize_rel(rel_path)
    if not rel or rel == ".":
        return False
    parts = rel.split("/")
    basename = parts[-1]
    for raw in patterns:
        pattern = normalize_rel(raw)
        if not pattern:
            continue
        directory = raw.endswith("/") or pattern.endswith("/")
        if directory:
            core = pattern.rstrip("/")
            core_parts = core.split("/")
            if len(core_parts) == 1:
                if core in parts:
                    return True
            else:
                width = len(core_parts)
                for start in range(len(parts) - width + 1):
                    if parts[start:start + width] == core_parts:
                        return True
            continue
        if "/" in pattern:
            if fnmatch.fnmatchcase(rel, pattern):
                return True
        elif fnmatch.fnmatchcase(basename, pattern):
            return True
    return False


def secret_exclusion_errors(root: Path | None = None) -> list[str]:
    patterns = load_ignore_patterns(root) if root is not None else list(
        REQUIRED_IGNORE_PATTERNS
    )
    probes = {
        ".env": True,
        ".env.local": True,
        ".env.production": True,
        "deploy/server.key": True,
        "certs/public.pem": True,
        "home/.ssh/id_rsa": True,
        ".opencode/skills/shadcn-ui/SKILL.md": True,
        "ui/zeenet-v3/assets/app.js": True,
        "graphify-out/graph.json": True,
        "scripts/ci/validate_docs.py": False,
        "scripts/development/graphify_workflow.py": False,
        "PROJECT_STATE.json": False,
    }
    errors = []
    for probe, expected in probes.items():
        actual = is_ignored(probe, patterns)
        if actual != expected:
            errors.append(
                f"ignore rule mismatch for {probe}: expected {expected}, got {actual}"
            )
    return errors


def _version_command(graphify: str) -> list[str]:
    return [graphify, "--version"]


def extract_command(graphify: str) -> list[str]:
    """Full local AST extraction without clustering or LLM calls."""
    return [graphify, "extract", ".", "--code-only", "--force", "--no-cluster"]


def update_command(graphify: str) -> list[str]:
    """Incremental code refresh without clustering or LLM calls."""
    return [graphify, "update", ".", "--force", "--no-cluster"]


def cluster_command(graphify: str) -> list[str]:
    """Local deterministic clustering/reporting without external labels."""
    return [graphify, "cluster-only", ".", "--no-viz", "--no-label"]


def _run(command: list[str], root: Path, timeout: int = 600) -> str:
    try:
        proc = subprocess.run(
            command,
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise WorkflowError(f"executable not found: {command[0]}") from exc
    except OSError as exc:
        raise WorkflowError(f"cannot execute {command[0]}: {exc}") from exc
    except subprocess.TimeoutExpired as exc:
        raise WorkflowError(f"command timed out: {' '.join(command)}") from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise WorkflowError(
            f"command failed (exit {proc.returncode}): {' '.join(command)}"
            + (f"\n{detail}" if detail else "")
        )
    return proc.stdout + proc.stderr


def _manifest_paths(manifest) -> list[str]:
    if isinstance(manifest, dict):
        return [normalize_rel(str(key)) for key in manifest]
    paths = []
    if isinstance(manifest, list):
        for item in manifest:
            if isinstance(item, str):
                paths.append(normalize_rel(item))
            elif isinstance(item, dict):
                value = item.get("path") or item.get("file") or item.get("source_file")
                if isinstance(value, str):
                    paths.append(normalize_rel(value))
    return paths


def _graph_paths(graph: dict) -> set[str]:
    paths: set[str] = set()
    for node in graph.get("nodes", []):
        if not isinstance(node, dict):
            continue
        for key in ("source_file", "source_path", "file"):
            value = node.get(key)
            if isinstance(value, str) and value:
                paths.add(normalize_rel(value))
    for link in graph.get("links", []) or graph.get("edges", []):
        if not isinstance(link, dict):
            continue
        value = link.get("source_file")
        if isinstance(value, str) and value:
            paths.add(normalize_rel(value))
        for seen in link.get("also_seen", []) or []:
            if isinstance(seen, dict):
                value = seen.get("source_file")
                if isinstance(value, str) and value:
                    paths.add(normalize_rel(value))
    return paths


def _token_cost_from_report(report: str) -> dict:
    for line in report.splitlines():
        if "Token cost:" not in line:
            continue
        digits = []
        for token in line.replace("·", " ").split():
            if token.isdigit():
                digits.append(int(token))
        if len(digits) >= 2:
            return {"input_tokens": digits[0], "output_tokens": digits[1]}
    return {"input_tokens": None, "output_tokens": None}


def verify_graph_artifacts(
    root: Path,
    graph_dir: Path | None = None,
    forbid_text: list[str] | None = None,
) -> dict:
    """Verify a generated graph exists and respects all exclusions."""
    root = root.resolve()
    patterns = validate_ignore_file(root)
    directory = graph_dir or (root / DEFAULT_GRAPH_DIR)
    if directory.is_absolute():
        directory = directory.resolve()
    errors: list[str] = []
    graph_path = directory / "graph.json"
    manifest_path = directory / "manifest.json"
    report_path = directory / "GRAPH_REPORT.md"
    for path in (graph_path, manifest_path, report_path):
        if not path.is_file() or path.is_symlink():
            errors.append(f"missing graph artifact: {path.name}")
    if errors:
        raise WorkflowError("; ".join(errors))

    try:
        graph = json.loads(graph_path.read_text(encoding="utf-8"))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise WorkflowError(f"invalid graph artifact JSON: {exc}") from exc

    candidates = set(_manifest_paths(manifest)) | _graph_paths(graph)
    forbidden_hits = sorted(
        path for path in candidates if is_ignored(path, patterns)
    )
    if forbidden_hits:
        errors.append(
            "graph contains excluded paths: " + ", ".join(forbidden_hits[:10])
        )

    raw_graph = graph_path.read_text(encoding="utf-8")
    raw_manifest = manifest_path.read_text(encoding="utf-8")
    report = report_path.read_text(encoding="utf-8")
    artifact_text = "\n".join((raw_graph, raw_manifest, report))
    for marker in forbid_text or []:
        if marker and marker in artifact_text:
            errors.append("forbidden text marker found in graph artifacts")
    if "-----BEGIN " in artifact_text and "PRIVATE KEY-----" in artifact_text:
        errors.append("private-key marker found in graph artifacts")
    if errors:
        raise WorkflowError("; ".join(errors))

    nodes = graph.get("nodes", [])
    links = graph.get("links", graph.get("edges", []))
    communities = sorted({
        node.get("community")
        for node in nodes
        if isinstance(node, dict) and node.get("community") is not None
    })
    return {
        "graph_dir": str(
            directory.relative_to(root) if directory.is_relative_to(root) else directory
        ).replace("\\", "/"),
        "nodes": len(nodes),
        "links": len(links),
        "manifest_files": len(manifest) if hasattr(manifest, "__len__") else 0,
        "communities": len(communities),
        "token_cost": _token_cost_from_report(report),
        "checked_paths": len(candidates),
        "ignored_pattern_count": len(patterns),
        "forbidden_paths": forbidden_hits,
    }


def run_initial(root: Path, graphify: str) -> dict:
    validate_ignore_file(root)
    run = lambda command: _run(command, root)  # noqa: E731
    run(_version_command(graphify))
    run(extract_command(graphify))
    run(cluster_command(graphify))
    return verify_graph_artifacts(root)


def run_update(root: Path, graphify: str) -> dict:
    validate_ignore_file(root)
    run = lambda command: _run(command, root)  # noqa: E731
    run(_version_command(graphify))
    run(update_command(graphify))
    run(cluster_command(graphify))
    return verify_graph_artifacts(root)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the ZeeNet S00-T06 Graphify code-only workflow."
    )
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--graphify", default="graphify")
    parser.add_argument(
        "action", choices=("initial", "update", "verify"), nargs="?", default="verify"
    )
    parser.add_argument(
        "--forbid-text",
        action="append",
        default=[],
        help="Fail if a synthetic marker appears in generated artifacts (tests).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        print(f"ERROR: root not found: {root}", file=sys.stderr)
        return 1
    try:
        if args.action == "initial":
            summary = run_initial(root, args.graphify)
        elif args.action == "update":
            summary = run_update(root, args.graphify)
        else:
            summary = verify_graph_artifacts(
                root, forbid_text=args.forbid_text
            )
    except WorkflowError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
