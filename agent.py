"""Turn a Telegram change request into a reviewed pull request.

The agent never writes to a protected branch. It creates a
``telegram/<update-id>-<slug>`` branch, runs the repository gates, commits,
pushes that branch, and opens a pull request against ``main``.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

PROTECTED_BRANCHES = {"main", "master"}
BRANCH_PREFIX = "telegram/"
DEFAULT_BASE_BRANCH = "main"
MAX_REQUEST_CHARS = 2000
MAX_BRANCH_SLUG = 40
GITHUB_API = "https://api.github.com"
SECRET_PATTERNS = (
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"\d{8,10}:[A-Za-z0-9_-]{30,}"),
)


class AgentError(RuntimeError):
    """A request the agent refuses to execute."""


def redact(text: str) -> str:
    for pattern in SECRET_PATTERNS:
        text = pattern.sub("[redacted]", text)
    return text


def log(message: str) -> None:
    print(redact(message), flush=True)


def run(
    cmd: list[str],
    *,
    check: bool = True,
    capture: bool = False,
) -> subprocess.CompletedProcess[str]:
    log("$ " + " ".join(cmd))
    completed = subprocess.run(cmd, check=False, text=True, capture_output=capture)
    if check and completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        raise AgentError(
            f"command failed ({completed.returncode}): {' '.join(cmd)}\n{redact(detail)}"
        )
    return completed


def git(*args: str, **kwargs: object) -> subprocess.CompletedProcess[str]:
    return run(["git", *args], **kwargs)


def current_branch() -> str:
    return git("rev-parse", "--abbrev-ref", "HEAD", capture=True).stdout.strip()


def assert_not_protected(branch: str) -> None:
    if branch.strip().lower() in PROTECTED_BRANCHES:
        raise AgentError(f"refusing to write to protected branch '{branch}'")
    if not branch.startswith(BRANCH_PREFIX):
        raise AgentError(f"branch must start with '{BRANCH_PREFIX}', got '{branch}'")


def sanitize_request(raw: str) -> str:
    text = " ".join((raw or "").split())
    if not text:
        raise AgentError("empty change request")
    return text[:MAX_REQUEST_CHARS].rstrip()


def slugify(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:MAX_BRANCH_SLUG].strip("-") or "request"


def branch_name(update_id: str, request: str) -> str:
    safe_id = re.sub(r"[^0-9A-Za-z]", "", update_id or "")[:12]
    return f"{BRANCH_PREFIX}{safe_id or int(time.time())}-{slugify(request)}"


def write_request_note(
    request: str, *, update_id: str, branch: str, source: str
) -> Path:
    safe_id = re.sub(r"[^0-9A-Za-z_-]", "", update_id or "")[:32]
    note = Path("telegram-requests") / f"{safe_id or int(time.time())}.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(
        "\n".join(
            [
                "# Telegram change request",
                "",
                f"- Update: `{safe_id or 'local'}`",
                f"- Branch: `{branch}`",
                f"- Received: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}",
                f"- Source: {source}",
                "",
                "## Request",
                "",
                redact(request),
                "",
            ]
        ),
        encoding="utf-8",
    )
    return note


def run_gates() -> None:
    gates: list[tuple[list[str], str]] = [
        ([sys.executable, "scripts/validate_repo.py"], "repository validation"),
    ]
    tests = sorted(str(path) for path in Path("tests").glob("*.test.mjs"))
    if tests:
        gates.append((["node", "--test", *tests], "ledger tests"))
    guard_tests = sorted(Path("tests").glob("test_*.py"))
    if guard_tests:
        gates.append(
            (
                [
                    sys.executable,
                    "-m",
                    "unittest",
                    "discover",
                    "-s",
                    "tests",
                    "-t",
                    ".",
                    "-p",
                    "test_*.py",
                ],
                "agent guard tests",
            )
        )

    for cmd, label in gates:
        log(f"gate: {label}")
        run(cmd)


def summarize_with_deepseek(request: str) -> str | None:
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        return None

    base_url = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
    payload = {
        "model": os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
        "messages": [
            {
                "role": "system",
                "content": (
                    "Summarize the change request as at most three short English "
                    "bullet points for a pull request description. Do not invent facts."
                ),
            },
            {"role": "user", "content": request},
        ],
        "max_tokens": 200,
        "temperature": 0.2,
    }
    http_request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "khaliha-telegram-agent",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(http_request, timeout=20) as response:
            body = json.load(response)
        return redact(str(body["choices"][0]["message"]["content"]).strip()) or None
    except (urllib.error.URLError, KeyError, ValueError, TimeoutError) as error:
        log(f"deepseek summary unavailable: {error.__class__.__name__}")
        return None


def pull_request_body(
    request: str, summary: str | None, update_id: str, branch: str
) -> str:
    safe_id = re.sub(r"[^0-9A-Za-z_-]", "", update_id or "")
    return "\n".join(
        [
            "## Summary",
            "",
            "Automated change request received from Telegram.",
            "",
            summary or f"- {request}",
            "",
            "## Verification",
            "",
            "- [x] `python scripts/validate_repo.py`",
            "- [x] `node --test tests/*.test.mjs`",
            "",
            "## Accounting impact",
            "",
            "- [ ] No financial record deleted (reversal entries only)",
            "- [ ] Debits equal credits in every affected journal entry",
            "",
            "## Request metadata",
            "",
            f"- Telegram update: `{safe_id or 'local'}`",
            f"- Branch: `{branch}`",
            "",
        ]
    )


def configure_git_auth(token: str) -> None:
    basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    # Run silently: the command line carries the encoded credential.
    completed = subprocess.run(
        [
            "git",
            "config",
            "--local",
            "http.https://github.com/.extraheader",
            f"AUTHORIZATION: basic {basic}",
        ],
        check=False,
        text=True,
        capture_output=True,
    )
    if completed.returncode != 0:
        raise AgentError(f"could not configure git credentials: {completed.stderr.strip()}")


def clear_git_auth() -> None:
    run(
        ["git", "config", "--local", "--unset-all", "http.https://github.com/.extraheader"],
        check=False,
        capture=True,
    )


def push_branch(branch: str) -> None:
    assert_not_protected(branch)
    head = current_branch()
    if head != branch:
        raise AgentError(f"HEAD is '{head}', expected '{branch}'")
    git("push", "--set-upstream", "origin", f"{branch}:{branch}")


def github_request(
    method: str, url: str, token: str, payload: dict | None = None
) -> tuple[int, object]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "khaliha-telegram-agent",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.status, json.load(response)


def open_pull_request(
    *, repo: str, branch: str, base: str, title: str, body: str, token: str
) -> str:
    owner = repo.split("/", 1)[0]
    url = f"{GITHUB_API}/repos/{repo}/pulls"
    try:
        _, pull_request = github_request(
            "POST", url, token, {"title": title, "head": branch, "base": base, "body": body}
        )
    except urllib.error.HTTPError as error:
        if error.code != 422:
            raise AgentError(f"GitHub API error {error.code}") from error
        _, existing = github_request(
            "GET", f"{url}?state=open&head={owner}:{branch}", token
        )
        if not existing:
            raise AgentError("pull request could not be created or found") from error
        pull_request = existing[0]
    return str(pull_request["html_url"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True)
    parser.add_argument("--update-id", default=os.environ.get("TELEGRAM_UPDATE_ID", ""))
    parser.add_argument("--base", default=os.environ.get("BASE_BRANCH", DEFAULT_BASE_BRANCH))
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.base.strip().lower() not in PROTECTED_BRANCHES:
            raise AgentError(f"base branch must be main or master, got '{args.base}'")

        request = sanitize_request(args.request)
        branch = branch_name(args.update_id, request)
        assert_not_protected(branch)

        git("fetch", "--prune", "origin", args.base)
        git("checkout", "-B", branch, f"origin/{args.base}")
        if current_branch() != branch:
            raise AgentError(f"HEAD is '{current_branch()}', expected '{branch}'")

        note = write_request_note(
            request, update_id=args.update_id, branch=branch, source="telegram"
        )
        log(f"request note: {note}")

        run_gates()

        git("add", "-A")
        if git("diff", "--cached", "--quiet", check=False).returncode == 0:
            log("no repository changes produced by this request; nothing to propose")
            return 0

        git("commit", "-m", f"telegram: {request[:60]}")

        if args.dry_run:
            log("dry run: branch and commit created locally, push skipped")
            return 0

        if not args.repo:
            raise AgentError("repository is required (set GITHUB_REPOSITORY or pass --repo)")

        # A token created by a GitHub App or PAT triggers pull request workflows;
        # the default GITHUB_TOKEN does not, so PR checks would need a manual run.
        token = os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not token:
            raise AgentError("TELEGRAM_BOT_TOKEN or GITHUB_TOKEN is required to push")
        log(
            "credentials: "
            + ("TELEGRAM_BOT_TOKEN" if os.environ.get("TELEGRAM_BOT_TOKEN") else "GITHUB_TOKEN")
        )

        summary = summarize_with_deepseek(request)
        body = pull_request_body(request, summary, args.update_id, branch)

        configure_git_auth(token)
        try:
            push_branch(branch)
        finally:
            clear_git_auth()

        pr_url = open_pull_request(
            repo=args.repo,
            branch=branch,
            base=args.base,
            title=f"Telegram request: {request[:60]}",
            body=body,
            token=token,
        )
        log(f"pull request: {pr_url}")

        step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if step_summary:
            Path(step_summary).write_text(
                f"### Telegram pull request\n\n{pr_url}\n", encoding="utf-8"
            )
        return 0
    except AgentError as error:
        print(f"error: {redact(str(error))}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
