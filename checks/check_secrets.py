#!/usr/bin/env python3
"""Veto bila ada pola secret di berkas teks pohon kerja.

Melaporkan berkas:baris + nama pola saja, TIDAK PERNAH mencetak
nilai secret-nya. Pengecualian sempit di
checks/secrets-allowlist.txt, format utama:
path-relatif-persis:nomor-baris:nama-pola
Format lama path-substring:nama-pola masih diterima untuk
kompatibilitas, tetapi entri baru wajib memakai baris persis
beserta bukti fixture-nya sebagai komentar. Allowlist tidak
pernah mengecualikan satu direktori utuh.
"""
import os
import re
import subprocess
import sys

PATTERNS = [
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")),
    ("github-pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("openai-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("bearer-token", re.compile(r"\bBearer\s+[A-Za-z0-9._-]{24,}\b")),
    ("password-assign", re.compile(
        r"(?i)\b(?:password|passwd|secret|api[_-]?key|token)\s*[:=]\s*"
        r"[\"'][^\"'\s]{8,}[\"']")),
]
PLACEHOLDER = re.compile(
    r"(?i)example|placeholder|changeme|your[-_]|xxxx|dummy|fake|sample|"
    r"<[^>]+>|\$\{|os\.environ|getenv")
SKIP_DIRS = {".git", "__pycache__", "target", "evidence", "node_modules",
             ".venv", "venv", "dist", "build"}
SKIP_EXT = {".pyc", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".docx",
            ".zip", ".gz", ".bin", ".ico", ".woff", ".woff2"}


def load_allowlist():
    allow = []
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "secrets-allowlist.txt")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#") and ":" in line:
                    sub, pat = line.rsplit(":", 1)
                    line_no = None
                    head, sep, tail = sub.rpartition(":")
                    if sep and tail.isdigit():
                        sub, line_no = head, int(tail)
                    allow.append((sub, line_no, pat))
    return allow


def allowlisted(allow, path, line_no, name):
    for sub, allowed_line, pat in allow:
        if pat != name:
            continue
        if allowed_line is not None and allowed_line != line_no:
            continue
        # Entri berpath lengkap harus cocok persis (atau sebagai
        # suffix path relatif), bukan sekadar substring longgar.
        if "/" in sub:
            if path == sub or path.endswith("/" + sub):
                return True
        elif sub in path:
            return True
    return False


def candidate_files():
    try:
        out = subprocess.run(
            ["git", "ls-files", "--cached", "--others",
             "--exclude-standard"],
            capture_output=True, text=True, timeout=60)
        if out.returncode == 0 and out.stdout.strip():
            return [p for p in out.stdout.splitlines() if p]
    except (OSError, subprocess.TimeoutExpired):
        pass
    files = []
    for root, dirs, names in os.walk("."):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in names:
            files.append(os.path.relpath(os.path.join(root, n)))
    return files


def main() -> int:
    allow = load_allowlist()
    gagal = 0
    for path in candidate_files():
        parts = set(path.split(os.sep))
        if parts & SKIP_DIRS:
            continue
        if os.path.splitext(path)[1].lower() in SKIP_EXT:
            continue
        base = os.path.basename(path)
        if base == ".env" or (base.startswith(".env.") and
                              not base.endswith(".example")):
            print(f"FAIL secret: berkas env ikut pohon kerja: {path}")
            gagal += 1
            continue
        try:
            with open(path, encoding="utf-8", errors="strict") as fh:
                lines = fh.readlines()
        except (OSError, UnicodeDecodeError):
            continue
        for i, line in enumerate(lines, 1):
            for name, rx in PATTERNS:
                if not rx.search(line):
                    continue
                if PLACEHOLDER.search(line):
                    continue
                if allowlisted(allow, path, i, name):
                    continue
                print(f"FAIL secret pola {name} di {path}:{i} "
                      f"(nilai tidak dicetak)")
                gagal += 1
    if not gagal:
        print("OK tidak ada pola secret")
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
