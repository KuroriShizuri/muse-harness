#!/usr/bin/env python3
"""Veto when file terlindung changed during verify berjalan.

Insiden asal: probe forbidden write toward kanvas — hash runs.jsonl
before plus after probe must same. verify.sh memotret hash at
start (--snapshot) then membandingkan at end (--compare).
File that new appear whereas tadinya no present also failed,
except didaftarkan like --allow-create.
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
        print(f"snapshot {len(data)} file terlindung -> {args.snapshot}")
        return 0

    if args.compare:
        with open(args.compare, encoding="utf-8") as fh:
            before = json.load(fh)
        failed = 0
        for path, old in sorted(before.items()):
            new = digest(path)
            if old is None and new is not None and path not in args.allow_create:
                print(f"FAIL file terlindung tercipta during verify: {path}")
                failed += 1
            elif old is not None and new is None:
                print(f"FAIL file terlindung missing during verify: {path}")
                failed += 1
            elif old != new:
                print(f"FAIL file terlindung changed during verify: {path} "
                      f"({str(old)[:12]} -> {str(new)[:12]})")
                failed += 1
            else:
                print(f"OK no changed: {path}")
        return 1 if failed else 0

    print("FAIL need --snapshot alternatively --compare")
    return 2


if __name__ == "__main__":
    sys.exit(main())
