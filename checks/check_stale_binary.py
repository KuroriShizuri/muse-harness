#!/usr/bin/env python3
"""Veto bila binari/artefak lebih tua dari source-nya.

Insiden asal: binari Rust lama berperilaku seperti versi sebelumnya
padahal source sudah baru (stale-binary trap, 2026-12-05). Aturan:
artefak tidak pernah dipakai tanpa rebuild; cek ini jalan SESUDAH
langkah build di verify.sh, jadi build yang tidak benar-benar
membangun ulang akan tertangkap di sini.

Pakai: check_stale_binary.py --pair BINARI:SOURCE [--pair ...]
       check_stale_binary.py --binary PATH --source PATH [...]
Keluar 0 bila semua binari ada dan mtime-nya >= semua source.
Binari yang tidak ada = gagal (build tidak menghasilkan artefak),
kecuali --allow-missing.
"""
import argparse
import glob
import os
import sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", action="append", default=[],
                    help="BINARI:SOURCE, boleh diulang")
    ap.add_argument("--binary", action="append", default=[])
    ap.add_argument("--source", action="append", default=[])
    ap.add_argument("--allow-missing", action="store_true")
    args = ap.parse_args()

    pairs = []
    for p in args.pair:
        if ":" not in p:
            print(f"FAIL format --pair harus BINARI:SOURCE: {p}")
            return 1
        b, s = p.split(":", 1)
        pairs.append((b, s))
    for b in args.binary:
        for s in args.source:
            pairs.append((b, s))

    if not pairs:
        print("SKIP tidak ada pasangan binari:source dikonfigurasi")
        return 0

    gagal = 0
    for binary, source in pairs:
        if any(c in binary for c in "*?["):
            # mis. __pycache__/judge.cpython-*.pyc — nama tergantung
            # versi Python; ambil yang termuda.
            hits = glob.glob(binary)
            if hits:
                binary = max(hits, key=os.path.getmtime)
        if not os.path.exists(binary):
            if args.allow_missing:
                print(f"SKIP binari tidak ada (diizinkan): {binary}")
                continue
            print(f"FAIL binari tidak ada sesudah build: {binary}")
            gagal += 1
            continue
        if not os.path.exists(source):
            print(f"FAIL source tidak ada: {source}")
            gagal += 1
            continue
        b_mtime = os.path.getmtime(binary)
        # source boleh direktori: ambil mtime berkas termuda di dalamnya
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
            print(f"FAIL stale binary: {binary} lebih tua dari {s_name} "
                  f"({b_mtime:.0f} < {s_mtime:.0f}) — rebuild dari source")
            gagal += 1
        else:
            print(f"OK {binary} >= {s_name}")
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
