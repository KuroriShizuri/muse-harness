#!/usr/bin/env python3
"""Veto when tree work/diff dirty by artifact that no may included.

Insiden asal: diff package validation must always meng-exclude .git,
__pycache__, target, plus artifact build; file like that that
appear at `git status` (no ter-gitignore) means will included
terkirim/tercommit. README dikecualikan origin package diff by
pembuat package, non at here — README that changed that valid.
"""
import re
import subprocess
import sys

FORBIDDEN = [
    (re.compile(r"(^|/)__pycache__(/|$)"), "__pycache__"),
    (re.compile(r"\.py[co]$"), "bytecode .pyc/.pyo"),
    (re.compile(r"(^|/)target(/|$)"), "target/ (artifact Rust)"),
    (re.compile(r"(^|/)\.git(/|$)"), ".git"),
    (re.compile(r"(^|/)(dist|build|htmlcov)(/|$)"), "dist/build/htmlcov"),
    (re.compile(r"\.egg-info(/|$)"), "*.egg-info"),
    (re.compile(r"(^|/)\.coverage$"), ".coverage"),
    (re.compile(r"(^|/)\.(mypy|ruff|pytest)_cache(/|$)"), "cache tool"),
    (re.compile(r"(^|/)evidence(/|$)"), "evidence/ (ledger lokal, dont commit)"),
]


def main() -> int:
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"],
            capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"FAIL git status no run: {exc}")
        return 1
    if out.returncode != 0:
        print("SKIP non repo git; diff hygiene no applies")
        return 0
    failed = 0
    for line in out.stdout.splitlines():
        path = line[3:].strip().strip('"')
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        for rx, label in FORBIDDEN:
            if rx.search(path):
                print(f"FAIL diff hygiene: {path} ({label}) appear at git "
                      f"status — gitignore alternatively clean")
                failed += 1
                break
    if not failed:
        print("OK diff hygiene clean")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
