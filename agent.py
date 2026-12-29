"""Apply a change request received from Telegram to this repository."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", required=True)
    args = parser.parse_args()

    branch = os.environ.get("TELEGRAM_BRANCH", "main")
    note = Path("telegram-requests") / f"{int(time.time())}.md"
    note.parent.mkdir(exist_ok=True)
    note.write_text(f"# Request\n\n{args.request}\n", encoding="utf-8")

    run(["git", "checkout", branch])
    run(["git", "add", "-A"])
    run(["git", "commit", "-m", f"telegram: {args.request[:60]}"])
    run(["git", "push", "origin", branch])
    return 0


if __name__ == "__main__":
    sys.exit(main())
