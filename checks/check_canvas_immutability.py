#!/usr/bin/env python3
"""Veto bila berkas terlindung berubah selama verify berjalan.

Insiden asal: probe dilarang menulis ke kanvas — hash runs.jsonl
sebelum dan sesudah probe harus sama. verify.sh memotret hash di
awal (--snapshot) lalu membandingkan di akhir (--compare).
Berkas yang baru muncul padahal tadinya tidak ada juga gagal,
kecuali didaftarkan sebagai --allow-create.
"""
import argparse
import hashlib
import json
import os
import sys


def digest(path):
    if not os.path.exists(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", metavar="FILE")
    ap.add_argument("--compare", metavar="FILE")
    ap.add_argument("--allow-create", action="append", default=[])
    ap.add_argument("paths", nargs="*")
    args = ap.parse_args()

    if args.snapshot:
        data = {p: digest(p) for p in args.paths}
        with open(args.snapshot, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
        print(f"snapshot {len(data)} berkas terlindung -> {args.snapshot}")
        return 0

    if args.compare:
        with open(args.compare, encoding="utf-8") as fh:
            before = json.load(fh)
        gagal = 0
        for path, old in sorted(before.items()):
            new = digest(path)
            if old is None and new is not None and path not in args.allow_create:
                print(f"FAIL berkas terlindung tercipta selama verify: {path}")
                gagal += 1
            elif old is not None and new is None:
                print(f"FAIL berkas terlindung hilang selama verify: {path}")
                gagal += 1
            elif old != new:
                print(f"FAIL berkas terlindung berubah selama verify: {path} "
                      f"({str(old)[:12]} -> {str(new)[:12]})")
                gagal += 1
            else:
                print(f"OK tidak berubah: {path}")
        return 1 if gagal else 0

    print("FAIL perlu --snapshot atau --compare")
    return 2


if __name__ == "__main__":
    sys.exit(main())
