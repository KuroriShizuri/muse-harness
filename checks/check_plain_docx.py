#!/usr/bin/env python3
"""Profil opt-in org-plain: docx organisasi sederhana tanpa hiasan.

Aturan pemilik (2026-12-30, review proker workshop survey):
tanpa bold, tanpa garis, tanpa tabel, tanpa warna. Profil ini
HANYA jalan bila diminta eksplisit (--profile org-plain di
verify.sh atau DOCX_FILES di verify.conf.sh) — proposal bertabel
yang sah tidak boleh kena veto profil ini.

Pakai: check_plain_docx.py FILE.docx [...]
"""
import re
import sys
import zipfile

CHECKS = [
    ("tabel", re.compile(r"<w:tbl[ >]")),
    ("bold", re.compile(r"<w:b(?:\s[^>]*)?/>")),
    ("warna", re.compile(r"<w:color\s[^>]*w:val=\"(?!auto\")[^\"]+\"")),
    ("shading", re.compile(r"<w:shd\s")),
    ("garis-paragraf", re.compile(r"<w:pBdr[ >]")),
    ("garis-tabel", re.compile(r"<w:tblBorders[ >]")),
]
# bold yang dimatikan eksplisit bukan pelanggaran
BOLD_OFF = re.compile(r"<w:b\s[^>]*w:val=\"(?:0|false|off)\"[^>]*/>")


def check(path: str) -> int:
    try:
        with zipfile.ZipFile(path) as zf:
            names = [n for n in zf.namelist()
                     if n.startswith("word/") and n.endswith(".xml")]
            if "word/document.xml" not in names:
                print(f"FAIL bukan docx valid (tanpa word/document.xml): {path}")
                return 1
            xml = "\n".join(zf.read(n).decode("utf-8", "replace")
                            for n in names)
    except (OSError, zipfile.BadZipFile) as exc:
        print(f"FAIL docx tidak terbaca: {path}: {exc}")
        return 1
    xml = BOLD_OFF.sub("", xml)
    gagal = 0
    for label, rx in CHECKS:
        n = len(rx.findall(xml))
        if n:
            print(f"FAIL profil org-plain: {path} mengandung {label} x{n}")
            gagal += 1
    if not gagal:
        print(f"OK profil org-plain: {path} polos")
    return 1 if gagal else 0


def main() -> int:
    if len(sys.argv) < 2:
        print("SKIP tidak ada berkas docx diberikan")
        return 0
    return 1 if any(check(p) for p in sys.argv[1:]) else 0


if __name__ == "__main__":
    sys.exit(main())
