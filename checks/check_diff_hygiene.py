#!/usr/bin/env python3
"""Veto bila pohon kerja/diff kotor oleh artefak yang tidak boleh ikut.

Insiden asal: diff paket validasi harus selalu meng-exclude .git,
__pycache__, target, dan artefak build; berkas seperti itu yang
muncul di `git status` (tidak ter-gitignore) berarti akan ikut
terkirim/tercommit. README dikecualikan dari paket diff oleh
pembuat paket, bukan di sini — README yang berubah itu sah.
"""
import re
import subprocess
import sys

FORBIDDEN = [
    (re.compile(r"(^|/)__pycache__(/|$)"), "__pycache__"),
    (re.compile(r"\.py[co]$"), "bytecode .pyc/.pyo"),
    (re.compile(r"(^|/)target(/|$)"), "target/ (artefak Rust)"),
    (re.compile(r"(^|/)\.git(/|$)"), ".git"),
    (re.compile(r"(^|/)(dist|build|htmlcov)(/|$)"), "dist/build/htmlcov"),
    (re.compile(r"\.egg-info(/|$)"), "*.egg-info"),
    (re.compile(r"(^|/)\.coverage$"), ".coverage"),
    (re.compile(r"(^|/)\.(mypy|ruff|pytest)_cache(/|$)"), "cache tool"),
    (re.compile(r"(^|/)evidence(/|$)"), "evidence/ (ledger lokal, jangan commit)"),
]


def main() -> int:
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"],
            capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"FAIL git status tidak jalan: {exc}")
        return 1
    if out.returncode != 0:
        print("SKIP bukan repo git; diff hygiene tidak berlaku")
        return 0
    gagal = 0
    for line in out.stdout.splitlines():
        path = line[3:].strip().strip('"')
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        for rx, label in FORBIDDEN:
            if rx.search(path):
                print(f"FAIL diff hygiene: {path} ({label}) muncul di git "
                      f"status — gitignore atau bersihkan")
                gagal += 1
                break
    if not gagal:
        print("OK diff hygiene bersih")
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
