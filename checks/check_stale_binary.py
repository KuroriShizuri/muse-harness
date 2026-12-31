#!/usr/bin/env python3
"""Veto when binari/artifact more tua origin source-its.

Insiden asal: binari Rust old berperilaku like version previous
whereas source already new (stale-binary trap, 2026-12-05). Rule:
artifact no ever used without rebuild; check this run AFTER
step build at verify.sh, becomes build that no correct-correct
membangun ulang will tertangkap at here.

Pakai: check_stale_binary.py --pair BINARI:SOURCE [--pair ...]
       check_stale_binary.py --binary PATH --source PATH [...]
Exit 0 when all binari present plus mtime-its >= all source.
Binari that no present = failed (build no menghasilkan artifact),
except --allow-missing.
"""
import argparse
import glob
import os
import sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", action="append", default=[],
                    help="BINARI:SOURCE, may repeated")
    ap.add_argument("--binary", action="append", default=[])
    ap.add_argument("--source", action="append", default=[])
    ap.add_argument("--allow-missing", action="store_true")
    args = ap.parse_args()

    pairs = []
    for p in args.pair:
        if ":" not in p:
            print(f"FAIL format --pair must BINARI:SOURCE: {p}")
            return 1
        b, s = p.split(":", 1)
        pairs.append((b, s))
    for b in args.binary:
        for s in args.source:
            pairs.append((b, s))

    if not pairs:
        print("SKIP no present pasangan binari:source dikonfigurasi")
        return 0

    failed = 0
    for binary, source in pairs:
        if any(c in binary for c in "*?["):
            # eg. __pycache__/judge.cpython-*.pyc — name tergantung
            # version Python; take that termuda.
            hits = glob.glob(binary)
            if hits:
                binary = max(hits, key=os.path.getmtime)
        if not os.path.exists(binary):
            if args.allow_missing:
                print(f"SKIP binari no present (diizinkan): {binary}")
                continue
            print(f"FAIL binari no present after build: {binary}")
            failed += 1
            continue
        if not os.path.exists(source):
            print(f"FAIL source no present: {source}")
            failed += 1
            continue
        b_mtime = os.path.getmtime(binary)
        # source may directory: take mtime file termuda at inside
        if os.path.isdir(source):
            s_mtime = 0.0
            s_name = source
            for root, dirs, files in os.walk(source):
                dirs[:] = [d for d in dirs if d not in
                           ("__pycache__", ".git", "target")]
                for f in files:
                    p = os.path.join(root, f)
                    m = os.path.getmtime(p)
                    if m > s_mtime:
                        s_mtime, s_name = m, p
        else:
            s_mtime, s_name = os.path.getmtime(source), source
        if b_mtime < s_mtime:
            print(f"FAIL stale binary: {binary} more tua origin {s_name} "
                  f"({b_mtime:.0f} < {s_mtime:.0f}) — rebuild origin source")
            failed += 1
        else:
            print(f"OK {binary} >= {s_name}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
