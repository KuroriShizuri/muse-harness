#!/usr/bin/env python3
"""Profil opt-in org-plain: docx organisasi sederhana without decoration.

Rule pemilik (2026-12-30, review proker workshop survey):
without bold, without garis, without table, without warna. Profil this
ONLY run when requested explicit (--profile org-plain at
verify.sh alternatively DOCX_FILES at verify.conf.sh) — proposal bertabel
that valid no may kena veto profil this.

Pakai: check_plain_docx.py FILE.docx [...]
"""
import re
import sys
import zipfile

CHECKS = [
    ("table", re.compile(r"<w:tbl[ >]")),
    ("bold", re.compile(r"<w:b(?:\s[^>]*)?/>")),
    ("warna", re.compile(r"<w:color\s[^>]*w:val=\"(?!auto\")[^\"]+\"")),
    ("shading", re.compile(r"<w:shd\s")),
    ("garis-paragraf", re.compile(r"<w:pBdr[ >]")),
    ("garis-table", re.compile(r"<w:tblBorders[ >]")),
]
# bold that dimatikan explicit non violation
BOLD_OFF = re.compile(r"<w:b\s[^>]*w:val=\"(?:0|false|off)\"[^>]*/>")


def check(path: str) -> int:
    try:
        with zipfile.ZipFile(path) as zf:
            names = [n for n in zf.namelist()
                     if n.startswith("word/") and n.endswith(".xml")]
            if "word/document.xml" not in names:
                print(f"FAIL non docx valid (without word/document.xml): {path}")
                return 1
            xml = "\n".join(zf.read(n).decode("utf-8", "replace")
                            for n in names)
    except (OSError, zipfile.BadZipFile) as exc:
        print(f"FAIL docx no read: {path}: {exc}")
        return 1
    xml = BOLD_OFF.sub("", xml)
    failed = 0
    for label, rx in CHECKS:
        n = len(rx.findall(xml))
        if n:
            print(f"FAIL profil org-plain: {path} contains {label} x{n}")
            failed += 1
    if not failed:
        print(f"OK profil org-plain: {path} plain")
    return 1 if failed else 0


def main() -> int:
    if len(sys.argv) < 2:
        print("SKIP no present file docx given")
        return 0
    return 1 if any(check(p) for p in sys.argv[1:]) else 0


if __name__ == "__main__":
    sys.exit(main())
