#!/usr/bin/env python3
"""Manifest turn-outcome eksplisit untuk eksperimen judge.

Pola termurah yang diadopsi dari harness agen populer: setiap turn/run
eksperimen WAJIB berakhir dengan manifest mesin, bukan narasi bebas.
Manifest menyatakan secara eksplisit:

- ``success`` (bool): turn berhasil atau tidak. Tidak boleh ditebak
  dari teks laporan.
- ``stop_reason`` (enum tertutup): kenapa turn berhenti.
- ``files``: berkas hasil dengan sha256 + ukuran, dihitung mekanis.
- ``coverage``: cakupan yang dijanjikan vs terkirim (expected /
  delivered / missing / extra) — selisih tidak boleh diam.
- ``delivery_verification``: bukti hasil benar-benar sampai/terbaca
  di tujuan (metode + ok), bukan sekadar "terkirim".

Pemakaian:
  python3 turn_outcome.py tulis --out manifest.json --success \
      --stop-reason selesai --expected a.md,b.md --files a.md,b.md \
      --delivery-method baca-ulang --delivery-ok
  python3 turn_outcome.py verifikasi manifest.json [--root DIR]
  python3 turn_outcome.py --self-test

Verifikasi gagal (exit 1) bila: field wajib hilang/tipe salah,
stop_reason di luar enum, success=true tetapi stop_reason bukan
"selesai", coverage.missing tidak kosong saat success, hash/ukuran
berkas tidak cocok dengan disk, atau delivery_verification.ok
bukan true saat success. Kegagalan yang jujur (success=false)
tetap manifest sah selama strukturnya benar.
"""
import argparse
import contextvars
import hashlib
import os
import stat as stat_mod
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

STOP_REASONS = ("selesai", "gagal-uji", "gagal-egm", "gagal-baterai",
                "timeout", "dibatalkan", "terblokir")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def bangun(success, stop_reason, expected, files, root,
           delivery_method, delivery_ok):
    token = _MEMO.set({})
    token2 = _LANGKAH.set([0])
    try:
        return _bangun_kerja(success, stop_reason, expected, files, root,
                             delivery_method, delivery_ok)
    finally:
        _MEMO.reset(token)
        _LANGKAH.reset(token2)


def _bangun_kerja(success, stop_reason, expected, files, root,
                  delivery_method, delivery_ok):
    root = Path(root)
    if len(files) > 10000:
        raise ValueError("files melebihi cap 10000")
    if len(files) != len(set(files)):
        raise ValueError("files duplikat")
    entri = []
    cache = {}
    for rel in files:
        p = root / rel
        if not _is_file_aman(p):
            raise FileNotFoundError(rel)
        p_res = _resolve_aman(p)
        root_res = _resolve_aman(root)
        if (p_res is None or root_res is None
                or root_res not in p_res.parents):
            raise ValueError(f"path di luar root/terlalu dalam: {rel}")
        kunci = (p.stat().st_dev, p.stat().st_ino)
        if kunci in cache:
            raise ValueError("files duplikat inode")
        cache[kunci] = sha256_file(p)
        entri.append({"path": rel, "sha256": cache[kunci],
                      "bytes": p.stat().st_size})
    delivered = sorted(files)
    exp = sorted(expected)
    return {
        "schema": "turn-outcome/1",
        "success": bool(success),
        "stop_reason": stop_reason,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "files": entri,
        "coverage": {
            "expected": exp,
            "delivered": delivered,
            "missing": sorted(set(exp) - set(delivered)),
            "extra": sorted(set(delivered) - set(exp)),
        },
        "delivery_verification": {
            "method": delivery_method,
            "ok": bool(delivery_ok),
            "checked_at": datetime.now(timezone.utc).isoformat(),
        },
    }


def _timestamp_valid(v):
    if not isinstance(v, str):
        return False
    try:
        datetime.fromisoformat(v)
        return True
    except ValueError:
        return False


def _str_bersih(x):
    return (isinstance(x, str) and "\x00" not in x
            and not any(0xD800 <= ord(c) <= 0xDFFF for c in x))


def _list_str(v):
    return isinstance(v, list) and all(_str_bersih(x) for x in v)


def _is_file_aman(path):
    try:
        return Path(path).is_file()
    except (OSError, RuntimeError, ValueError):
        return False


def _exists_aman(path):
    try:
        return Path(path).exists()
    except (OSError, RuntimeError, ValueError):
        return False


_MEMO = contextvars.ContextVar("resolve_memo", default=None)


_LANGKAH = contextvars.ContextVar("resolve_langkah", default=None)


def _resolve_aman_str(path_str, cap=128):
    memo = _MEMO.get()
    if memo is not None:
        if path_str in memo:
            return memo[path_str]
        langkah = _LANGKAH.get()
        if langkah is not None:
            langkah[0] += 1
            if langkah[0] > 20000:
                return None
        memo[path_str] = None  # sentinel in-progress: siklus -> None
    hasil = _resolve_aman_kerja(path_str, cap)
    if memo is not None:
        memo[path_str] = hasil
    return hasil


def _resolve_aman_kerja(path_str, cap=128):
    """Resolve terbatas + memo per induk: kedalaman ter-resolve > cap
    -> None. Induk bersama di-cache, daun distinct murah."""
    try:
        path = Path(path_str)
        if not path.is_absolute():
            path = Path.cwd() / path
        if len(path.parts) > cap:
            return None
        if str(path.parent) == str(path):
            return path
        induk = _resolve_aman_str(str(path.parent), cap)
        if induk is None:
            return None
        if path.name in ("", "."):
            return induk
        if path.name == "..":
            return induk.parent
        kandidat = induk / path.name
        try:
            st = os.lstat(kandidat)
        except OSError:
            hasil = kandidat
        else:
            if stat_mod.S_ISLNK(st.st_mode):
                target = Path(os.readlink(kandidat))
                if len(target.parts) > cap:
                    return None
                hasil = _resolve_aman_str(
                    str(target if target.is_absolute() else induk / target),
                    cap)
                if hasil is None:
                    return None
            else:
                hasil = kandidat
        return hasil if len(hasil.parts) <= cap else None
    except (OSError, RuntimeError, ValueError, RecursionError):
        return None


def _resolve_aman(path, cap=128):
    return _resolve_aman_str(str(path), cap)


def verifikasi(manifest, root):
    """Kembalikan daftar kesalahan; kosong = sah."""
    token = _MEMO.set({})
    token2 = _LANGKAH.set([0])
    try:
        return _verifikasi_kerja(manifest, root)
    finally:
        _MEMO.reset(token)
        _LANGKAH.reset(token2)


def _verifikasi_kerja(manifest, root):
    err = []
    root = Path(root)
    if not isinstance(manifest, dict):
        return ["manifest bukan objek JSON"]
    if manifest.get("schema") != "turn-outcome/1":
        err.append("schema harus turn-outcome/1")
    success = manifest.get("success")
    if not isinstance(success, bool):
        err.append("success wajib bool eksplisit")
        success = False
    stop = manifest.get("stop_reason")
    if stop not in STOP_REASONS:
        err.append(f"stop_reason {str(stop)[:80]!r} di luar enum")
    if success and stop != "selesai":
        err.append("success=true tetapi stop_reason bukan selesai")
    if not success and stop == "selesai":
        err.append("success=false tetapi stop_reason selesai")
    files = manifest.get("files")
    if not isinstance(files, list):
        err.append("files wajib list")
        files = []
    total_char = sum(len(e.get("path", "")) for e in files
                     if isinstance(e, dict)
                     and isinstance(e.get("path"), str))
    cov_awal = manifest.get("coverage")
    if isinstance(cov_awal, dict):
        for k in ("expected", "delivered", "missing", "extra"):
            if isinstance(cov_awal.get(k), list):
                total_char += sum(len(x) for x in cov_awal[k]
                                  if isinstance(x, str))
    if total_char > 500_000:
        return ["total karakter path melebihi budget 500000"]
    if len(files) > 10000:
        err.append("files melebihi cap 10000 entri")
        files = files[:10000]
    paths = []
    cache_hash = {}
    root_res = _resolve_aman(root)
    for e in files:
        if not isinstance(e, dict) or not all(
                k in e for k in ("path", "sha256", "bytes")):
            err.append(f"entri files tidak lengkap: {e!r}")
            continue
        if not _str_bersih(e["path"]) or not e["path"] or len(e["path"]) > 4096 or e["path"].count("/") > 64:
            err.append(f"path wajib string non-kosong: {e['path']!r}")
            continue
        if not isinstance(e["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", e["sha256"]):
            err.append(f"sha256 wajib string: {e['path']}")
            continue
        if not isinstance(e["bytes"], int) or isinstance(e["bytes"], bool):
            err.append(f"bytes wajib int: {e['path']}")
            continue
        paths.append(e["path"])
        p = _resolve_aman(root / e["path"])
        if p is None or root_res is None:
            err.append(f"path tidak ter-resolve: {e['path']}")
            continue
        if Path(e["path"]).is_absolute() or root_res not in p.parents and p != root_res:
            err.append(f"path di luar root: {e['path']}")
            continue
        if not _is_file_aman(p):
            err.append(f"berkas hilang di disk: {e['path']}")
            continue
        try:
            if p.stat().st_size != e["bytes"]:
                err.append(f"ukuran tidak cocok: {e['path']}")
                continue
            kunci = (p.stat().st_dev, p.stat().st_ino)
            if kunci not in cache_hash:
                cache_hash[kunci] = sha256_file(p)
            if cache_hash[kunci] != e["sha256"]:
                err.append(f"sha256 tidak cocok: {e['path']}")
        except OSError:
            err.append(f"berkas tidak terbaca: {e['path']}")
    cov = manifest.get("coverage")
    if not isinstance(cov, dict) or not all(
            k in cov for k in ("expected", "delivered", "missing", "extra")):
        err.append("coverage wajib expected/delivered/missing/extra")
    elif not all(_list_str(cov[k]) and len(cov[k]) <= 10000
                 and all(len(x) <= 4096 and x.count("/") <= 64 for x in cov[k]) for k in cov):
        err.append("coverage wajib list string")
    else:
        for k in ("expected", "delivered", "missing", "extra"):
            if len(cov[k]) != len(set(cov[k])):
                err.append(f"coverage.{k} mengandung duplikat")
        if len(paths) != len(set(paths)):
            err.append("files mengandung duplikat")
        kanon = [_resolve_aman(root / x) for x in paths]
        if len(kanon) != len(set(kanon)):
            err.append("files mengandung duplikat alias path")
        inode = []
        for x in paths:
            q = _resolve_aman(root / x)
            if q is not None and _is_file_aman(q):
                try:
                    inode.append((q.stat().st_dev, q.stat().st_ino))
                except OSError:
                    pass
        if len(inode) != len(set(inode)):
            err.append("files mengandung duplikat inode (hardlink)")
        kanon_exp = [_resolve_aman(root / x) for x in cov["expected"]]
        if len(kanon_exp) != len(set(kanon_exp)):
            err.append("coverage.expected mengandung duplikat alias path")
        if success and (not cov["expected"] or not paths):
            err.append("success=true wajib expected dan files non-kosong")
        if sorted(cov["delivered"]) != sorted(paths):
            err.append("coverage.delivered != daftar files")
        if sorted(cov["missing"]) != sorted(
                set(cov["expected"]) - set(cov["delivered"])):
            err.append("coverage.missing tidak konsisten")
        if sorted(cov["extra"]) != sorted(
                set(cov["delivered"]) - set(cov["expected"])):
            err.append("coverage.extra tidak konsisten")
        if success and cov["missing"]:
            err.append("success=true tetapi coverage.missing tidak kosong")
    dv = manifest.get("delivery_verification")
    if not isinstance(dv, dict) or not all(
            k in dv for k in ("method", "ok", "checked_at")):
        err.append("delivery_verification wajib method/ok/checked_at")
    else:
        if (not _str_bersih(dv["method"]) or not dv["method"].strip()
                or len(dv["method"]) > 200
                or any(ord(c) < 32 for c in dv["method"])):
            err.append("delivery_verification.method wajib string non-kosong")
        if not isinstance(dv["ok"], bool):
            err.append("delivery_verification.ok wajib bool")
        elif success and dv["ok"] is not True:
            err.append("success=true tetapi delivery_verification.ok bukan true")
        if not _timestamp_valid(dv["checked_at"]):
            err.append("delivery_verification.checked_at wajib ISO valid")
    if not _timestamp_valid(manifest.get("created_at")):
        err.append("created_at wajib ISO valid")
    return err


def self_test():
    checks = []

    def check(nama, kondisi):
        checks.append((nama, bool(kondisi)))
        if not kondisi:
            print(f"self-test GAGAL: {nama}")

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "a.md").write_text("isi a\n")
        (root / "b.md").write_text("isi b lebih panjang\n")
        m = bangun(True, "selesai", ["a.md", "b.md"], ["a.md", "b.md"],
                   root, "baca-ulang", True)
        check("manifest sukses sah", verifikasi(m, root) == [])
        check("hash tercatat", len(m["files"][0]["sha256"]) == 64)
        (root / "a.md").write_text("isi X\n")
        check("hash berubah tertangkap",
              any("sha256" in e for e in verifikasi(m, root)))
        (root / "a.md").write_text("isi a\n")
        m2 = bangun(True, "selesai", ["a.md", "c.md"], ["a.md"],
                    root, "baca-ulang", True)
        check("missing saat sukses ditolak",
              any("missing" in e for e in verifikasi(m2, root)))
        m3 = bangun(False, "gagal-baterai", ["a.md"], ["a.md"],
                    root, "baca-ulang", False)
        check("kegagalan jujur sah", verifikasi(m3, root) == [])
        m4 = dict(m, stop_reason="ngawur")
        check("stop_reason enum", verifikasi(m4, root) != [])
        m5 = dict(m, success="ya")
        check("success wajib bool", verifikasi(m5, root) != [])
        m6 = bangun(True, "selesai", ["a.md"], ["a.md"],
                    root, "baca-ulang", False)
        check("delivery belum ok ditolak saat sukses",
              verifikasi(m6, root) != [])
        m7 = dict(m)
        m7["coverage"] = dict(m["coverage"], missing=[])
        m7["coverage"]["expected"] = ["a.md", "b.md", "z.md"]
        check("coverage tidak konsisten tertangkap",
              verifikasi(m7, root) != [])
        m8 = dict(m, delivery_verification={"method": "", "ok": True,
                                            "checked_at": None})
        check("delivery kosong ditolak", verifikasi(m8, root) != [])
        m9 = bangun(True, "selesai", [], [], root, "baca-ulang", True)
        check("sukses tanpa cakupan ditolak", verifikasi(m9, root) != [])
        m10 = dict(m, files=[{"path": "/etc/hostname", "sha256": "x",
                              "bytes": 1}])
        check("path absolut ditolak", verifikasi(m10, root) != [])
        m11 = dict(m, coverage=dict(m["coverage"], expected=123))
        check("tipe cacat ditolak tanpa crash", verifikasi(m11, root) != [])
        m12 = dict(m, files=m["files"] + m["files"][:1])
        check("duplikat ditolak", verifikasi(m12, root) != [])
        m13 = dict(m, files=[m["files"][0],
                             dict(m["files"][0], path="./a.md")],
                   coverage={"expected": ["a.md", "./a.md"],
                             "delivered": ["a.md", "./a.md"],
                             "missing": [], "extra": []})
        check("duplikat alias ditolak", verifikasi(m13, root) != [])
        sub = root / "sub"; sub.mkdir()
        (sub / "a.md").write_text("isi sub\n")
        rc = main(["tulis", "--out", str(root / "m.json"), "--root", str(sub),
                   "--success", "--stop-reason", "selesai",
                   "--expected", "a.md", "--files", "a.md",
                   "--delivery-ok"])
        check("CLI tulis root!=cwd", rc == 0)
        rc = main(["verifikasi", str(root / "m.json"), "--root", str(sub)])
        check("CLI verifikasi jalan", rc == 0)
        rc = main(["tulis", "--out", str(sub / "a.md"), "--root", str(sub),
                   "--success", "--stop-reason", "selesai",
                   "--expected", "a.md", "--files", "a.md",
                   "--delivery-ok"])
        check("CLI out menimpa deliverable ditolak",
              rc == 1 and (sub / "a.md").read_text() == "isi sub\n")
        m14 = dict(m, files=[{"path": "a\x00.md", "sha256": "x", "bytes": 1}])
        check("null byte ditolak tanpa crash", verifikasi(m14, root) != [])
        rusak = root / "rusak.json"; rusak.write_bytes(b"\xff\xfe{")
        check("manifest non-utf8 ditolak tanpa crash",
              main(["verifikasi", str(rusak), "--root", str(root)]) == 1)
        raksasa = root / "raksasa.json"
        raksasa.write_text('{"bytes": ' + "9" * 5000 + "}")
        check("int raksasa ditolak tanpa crash",
              main(["verifikasi", str(raksasa), "--root", str(root)]) == 1)
        try:
            bangun(True, "selesai", ["tidak-ada.md"], ["tidak-ada.md"],
                   root, "baca-ulang", True)
            check("berkas hilang di bangun gagal keras", False)
        except FileNotFoundError:
            check("berkas hilang di bangun gagal keras", True)
        dalam = root / "dalam.json"
        dalam.write_text("[" * 100000 + "]" * 100000)
        check("JSON bersarang ditolak tanpa crash",
              main(["verifikasi", str(dalam), "--root", str(root)]) == 1)
        m15 = dict(m, files=[{"path": "\ud800.md", "sha256": "x", "bytes": 1}])
        check("surrogate ditolak tanpa crash", verifikasi(m15, root) != [])
        m16 = dict(m, files=[{"path": "a" * 5000, "sha256": "x", "bytes": 1}])
        check("path raksasa ditolak tanpa crash", verifikasi(m16, root) != [])
        m17 = dict(m, delivery_verification={
            "method": "\ud800", "ok": True,
            "checked_at": m["delivery_verification"]["checked_at"]})
        check("method surrogate ditolak", verifikasi(m17, root) != [])
        rc = main(["tulis", "--out", str(root / ("x" * 5000)),
                   "--root", str(root), "--success",
                   "--stop-reason", "selesai", "--expected", "a.md",
                   "--files", "a.md", "--delivery-ok"])
        check("out path raksasa ditolak tanpa crash", rc == 1)
        m18 = dict(m, coverage=dict(m["coverage"],
                                    expected=["a.md"] * 20000))
        check("coverage raksasa ditolak", verifikasi(m18, root) != [])
        m19 = dict(m, files=[{"path": "a/" * 100 + "f.md",
                              "sha256": "0" * 64, "bytes": 1}])
        check("path terlalu dalam ditolak", verifikasi(m19, root) != [])
        dalam_dir = root
        for _ in range(200):
            dalam_dir = dalam_dir / "d"
        dalam_dir.mkdir(parents=True)
        (dalam_dir / "f.md").write_text("dalam\n")
        os.symlink(dalam_dir, root / "link")
        m20 = dict(m, files=[{"path": "link/f.md",
                              "sha256": sha256_file(dalam_dir / "f.md"),
                              "bytes": 6}],
                   coverage={"expected": ["link/f.md"],
                             "delivered": ["link/f.md"],
                             "missing": [], "extra": []})
        check("symlink pohon dalam ditolak", verifikasi(m20, root) != [])
    gagal = [n for n, ok in checks if not ok]
    if gagal:
        print(f"self-test: GAGAL {len(gagal)}/{len(checks)}")
        return 1
    print(f"self-test: OK ({len(checks)} pemeriksaan manifest turn-outcome)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    t = sub.add_parser("tulis")
    t.add_argument("--out", required=True)
    t.add_argument("--root", default=".")
    t.add_argument("--success", action="store_true")
    t.add_argument("--stop-reason", required=True, choices=STOP_REASONS)
    t.add_argument("--expected", default="")
    t.add_argument("--files", default="")
    t.add_argument("--delivery-method", default="baca-ulang")
    t.add_argument("--delivery-ok", action="store_true")
    v = sub.add_parser("verifikasi")
    v.add_argument("manifest")
    v.add_argument("--root", default=".")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.cmd == "tulis":
        token = _MEMO.set({})
        token2 = _LANGKAH.set([0])
        try:
            return _tulis(args)
        finally:
            _MEMO.reset(token)
            _LANGKAH.reset(token2)

    if args.cmd == "verifikasi":
        mp = Path(args.manifest)
        if not _is_file_aman(mp) or mp.stat().st_size > 10_000_000:
            print("TIDAK SAH: manifest bukan berkas reguler <=10MB")
            return 1
        try:
            m = json.loads(mp.read_text())
        except (OSError, ValueError, RecursionError, MemoryError) as e:
            print(f"TIDAK SAH: manifest tidak terbaca: {e}")
            return 1
        err = verifikasi(m, args.root)
        if err:
            for e in err:
                print(f"TIDAK SAH: {e}")
            return 1
        print(f"manifest sah: success={m['success']} "
              f"stop_reason={m['stop_reason']}")
        return 0
    ap.error("butuh --self-test, tulis, atau verifikasi")



def _tulis(args):
    pisah = lambda s: [x for x in s.split(",") if x]
    try:
        m = bangun(args.success, args.stop_reason, pisah(args.expected),
                   pisah(args.files), args.root, args.delivery_method,
                   args.delivery_ok)
    except (OSError, ValueError) as e:
        print(f"berkas tidak terbaca: {e}")
        return 1
    out_res = _resolve_aman(args.out)
    if out_res is None:
        print("manifest TIDAK SAH, --out tidak ter-resolve")
        return 1
    if _exists_aman(out_res) and not _is_file_aman(out_res):
        print("manifest TIDAK SAH, --out bukan berkas reguler")
        return 1
    terkirim = {_resolve_aman(Path(args.root) / x)
                for x in set(pisah(args.files) + pisah(args.expected))}
    terkirim.discard(None)
    inode_terkirim = set()
    for q in terkirim:
        if _is_file_aman(q):
            try:
                inode_terkirim.add((q.stat().st_dev, q.stat().st_ino))
            except OSError:
                pass
    try:
        out_inode = ((out_res.stat().st_dev, out_res.stat().st_ino)
                     if _exists_aman(out_res) else None)
    except OSError:
        out_inode = None
    if out_res in terkirim or out_inode in inode_terkirim:
        print("manifest TIDAK SAH, --out menimpa berkas terkirim")
        return 1
    err = verifikasi(m, args.root)
    if err:
        print("manifest TIDAK SAH, tidak ditulis:")
        for e in err:
            print(f"  - {e}")
        return 1
    try:
        out_res.write_text(json.dumps(m, indent=2) + "\n")
    except OSError as e:
        print(f"manifest tidak tertulis: {e}")
        return 1
    print(f"manifest sah: {args.out} success={m['success']} "
          f"stop_reason={m['stop_reason']} files={len(m['files'])}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
