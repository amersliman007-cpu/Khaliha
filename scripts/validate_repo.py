#!/usr/bin/env python3
"""Static repository checks: syntax, JSON/YAML, paths, skills and PR policy."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "node_modules", ".wrangler", "__pycache__", ".venv", "telegram-requests"}
EXPECTED_SKILLS = {
    "accounting-rules",
    "ai-integrations",
    "cloudflare-workers",
    "d1-database",
    "n8n-workflows",
    "neon-postgres",
    "telegram-bot",
}
MARKDOWN_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
FORBIDDEN_WORKFLOW_PATTERNS = (
    (re.compile(r"git\s+push[^\n]*(?:^|[\s:])main(?:[\s\"']|$)"), "direct push to main"),
    (re.compile(r"git\s+push[^\n]*--force"), "force push"),
    (re.compile(r"refs/heads/(?:main|master)"), "explicit push to a protected ref"),
)
SECRET_PATTERN = re.compile(
    r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{16,}|\d{8,10}:[A-Za-z0-9_-]{30,})"
)
FAILURES: list[str] = []


def fail(message: str) -> None:
    FAILURES.append(message)


def iter_files(pattern: str = "*") -> list[Path]:
    return [
        path
        for path in ROOT.rglob(pattern)
        if path.is_file() and not SKIP_DIRS.intersection(path.relative_to(ROOT).parts)
    ]


def relative(path: Path) -> str:
    return str(path.relative_to(ROOT))


def check_python() -> None:
    for path in iter_files("*.py"):
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except SyntaxError as error:
            fail(f"{relative(path)}: Python syntax error: {error}")


def check_node() -> None:
    for pattern in ("*.js", "*.mjs"):
        for path in iter_files(pattern):
            try:
                result = subprocess.run(
                    ["node", "--check", str(path)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
            except FileNotFoundError:
                fail("node is not installed; cannot check JavaScript syntax")
                return
            if result.returncode != 0:
                fail(f"{relative(path)}: JavaScript syntax error: {result.stderr.strip()}")


def check_json() -> None:
    for path in iter_files("*.json"):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            fail(f"{relative(path)}: invalid JSON: {error}")


def check_yaml() -> None:
    try:
        import yaml
    except ImportError:
        fail("PyYAML is missing; run: pip install -r requirements-dev.txt")
        return

    for pattern in ("*.yml", "*.yaml"):
        for path in iter_files(pattern):
            try:
                yaml.safe_load(path.read_text(encoding="utf-8"))
            except yaml.YAMLError as error:
                fail(f"{relative(path)}: invalid YAML: {error}")


def check_markdown_links() -> None:
    for path in iter_files("*.md"):
        for target in MARKDOWN_LINK.findall(path.read_text(encoding="utf-8")):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            local = target.split("#", 1)[0]
            if local and not (path.parent / local).resolve().exists():
                fail(f"{relative(path)}: broken link -> {target}")


def check_filenames() -> None:
    for path in iter_files():
        name = path.name
        if name != name.strip():
            fail(f"{relative(path)}: filename has leading or trailing whitespace")
        if any(char in name for char in ("\n", "\t")):
            fail(f"{relative(path)}: filename contains control whitespace")


def check_skills() -> None:
    skill_dir = ROOT / "docs" / "skills"
    found = {path.stem for path in skill_dir.glob("*.md")}
    for name in sorted(EXPECTED_SKILLS - found):
        fail(f"docs/skills/{name}.md is missing")
    for name in sorted(found - EXPECTED_SKILLS):
        fail(f"docs/skills/{name}.md is not registered in EXPECTED_SKILLS")

    instructions = ROOT / ".github" / "copilot-instructions.md"
    if not instructions.exists():
        fail(".github/copilot-instructions.md is missing")
        return
    text = instructions.read_text(encoding="utf-8")
    for name in sorted(EXPECTED_SKILLS):
        if f"docs/skills/{name}.md" not in text:
            fail(f".github/copilot-instructions.md does not reference docs/skills/{name}.md")


def check_workflows() -> None:
    workflow_dir = ROOT / ".github" / "workflows"
    workflows = sorted(workflow_dir.glob("*.yml"))
    if not workflows:
        fail(".github/workflows has no workflow files")
        return

    for path in workflows:
        text = path.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), start=1):
            if line.lstrip().startswith("#"):
                continue
            for pattern, reason in FORBIDDEN_WORKFLOW_PATTERNS:
                if pattern.search(line):
                    fail(f"{relative(path)}:{number}: {reason}")

    telegram = workflow_dir / "telegram-agent.yml"
    if not telegram.exists():
        fail(".github/workflows/telegram-agent.yml is missing")
        return
    text = telegram.read_text(encoding="utf-8")
    if "pull_request" not in text:
        fail("telegram-agent.yml must define pull request validation gates")
    if "permissions:" not in text or "pull-requests: write" not in text:
        fail("telegram-agent.yml must request contents and pull-requests permissions")


def check_no_secrets() -> None:
    for pattern in ("*.py", "*.js", "*.mjs", "*.yml", "*.yaml", "*.json", "*.toml"):
        for path in iter_files(pattern):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if SECRET_PATTERN.search(line):
                    fail(f"{relative(path)}:{number}: possible credential committed")


def main() -> int:
    checks = (
        check_python,
        check_node,
        check_json,
        check_yaml,
        check_markdown_links,
        check_filenames,
        check_skills,
        check_workflows,
        check_no_secrets,
    )
    for check in checks:
        check()

    if FAILURES:
        print(f"FAILED: {len(FAILURES)} problem(s)")
        for message in FAILURES:
            print(f"  - {message}")
        return 1

    print("OK: repository validation passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
