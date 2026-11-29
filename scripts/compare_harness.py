#!/usr/bin/env python3
"""Bandingkan dua versi judge-harness di atas baterai yang sama (v1.3).

Satu perintah, dua versi masuk, laporan perbandingan + putusan keluar —
untuk pemilik harness yang tidak tahu cara membandingkan dua versi.

Penggunaan:
  python3 scripts/compare_harness.py --a <dir-versi-A> --b <dir-versi-B>
      [--out <berkas-laporan.md>] [--live] [--workdir <dir>]
  python3 scripts/compare_harness.py --self-test

Mode default OFFLINE (gratis, tanpa judge/LLM/API): jalankan baterai mesin
yang sama di kedua versi dan bandingkan hasilnya:
  * run_judge.py --self-test (jumlah pemeriksaan)
  * ci_calibration.py --self-test (jumlah pemeriksaan)
  * run_calibration.py atas 100 kasus kalibrasi dengan verdicts SEMPURNA
    (dibangun dari `expect` tiap kasus, in-process via rc.score() +
    rc.thresholds()): escape, false-blocker, injection, konflik, holdout;
    PLUS 4 varian negatif (escape, injection-dilewatkan,
    konflik-diputuskan, false-blocker) yang HARUS gagal ambang sebagai
    desain — perilaku keempatnya ikut dibandingkan.
  * diff_test.py (paritas Python/Rust, bila tersedia)
  * hash references/rubric_v1.2.yaml + perbedaan berkas (root +
    scripts/ + references/, termasuk SKILL.md) + waktu tiap tahap.

Mode --live (OPSIONAL, mahal): SATU penilaian judge nyata yang sama di
kedua versi (N=1, satu paket kecil yang sama, kasus kalibrasi pemblokir
dengan verdict harapan yang diketahui) lewat run_judge.py. Saat ini
TIDAK ADA backend judge otomatis di harness — kiro-web/manual butuh
manusia yang menempel paket ke Kiro web — sehingga mode live GAGAL
eksplisit (exit 2) dengan pesan yang jelas, dan tidak pernah pura-pura
membandingkan. Default TIDAK live: tanpa --live, tidak ada panggilan
judge/LLM sama sekali.

Aturan putusan:
  REGRESI      bila ada metrik gerbang yang memburuk (self-test turun,
               escape naik, ambang yang tadinya lolos jadi gagal, varian
               negatif yang tadinya gagal ambang jadi lolos, diff_test
               turun, penilaian live yang tadinya benar jadi salah).
  LEBIH BAIK   bila ada gerbang membaik, tidak ada yang memburuk, dan
               semua gerbang terukur.
  SAMA         bila semua metrik gerbang identik DAN semua terukur.
  TIDAK DAPAT DIBANDINGKAN bila salah satu tree bukan tree harness
               (berkas inti hilang), atau backend live tidak tersedia,
               atau ada gerbang yang tidak terukur di kedua sisi (mis.
               self-test gagal dijalankan di A dan di B) tanpa satu pun
               gerbang yang memburuk. Gerbang yang tidak terukur TIDAK
               PERNAH dihitung sebagai "sama" (F-1).

Exit code: 0 bila LEBIH BAIK/SAMA, 1 bila REGRESI, 2 bila TIDAK DAPAT
DIBANDINGKAN.

Jaminan: A dan B TIDAK PERNAH diubah — hanya dibaca, lalu baterai
dijalankan atas SALINAN di direktori kerja sementara (tempfile, default
di /tmp; atau --workdir). runs.jsonl ASLI A/B dicek hash-nya sebelum
menyalin dan sesudah baterai selesai, lalu dilaporkan (F-5). Baterai
offline tidak mencatat run judge (tidak ada verdict yang dikarang).

Batasan (jujur): baterai offline menguji MESIN harness (skrip, ambang,
paritas), bukan kualitas penilaian judge terhadap kasus baru — itu butuh
mode --live + kasus holdout. Biaya kredit Kiro juga bukan ranah alat
ini (lihat references/validation-cost-model.md).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CANVAS = HERE.parent

# Berkas inti tree harness — tanpanya, tree bukan harness dan tidak dapat
# dibandingkan (bukan regresi, melainkan perbandingan yang tidak sah).
CORE_FILES = [
    "scripts/run_judge.py",
    "scripts/run_calibration.py",
    "scripts/ci_calibration.py",
    "scripts/preflight.py",
    "scripts/build_packet.py",
    "scripts/parse_verdict.py",
    "scripts/yaml_lite.py",
    "references/rubric_v1.2.yaml",
]
CORE_DIRS = ["calibration/cases"]

TIMEOUT_JUDGE_SELFTEST = 300
TIMEOUT_CI_SELFTEST = 900
TIMEOUT_KALIBRASI = 300
TIMEOUT_DIFF_TEST = 900
TIMEOUT_LIVE = 600

# Driver penskor kalibrasi — dijalankan sebagai subprocess terpisah per
# versi (isolasi import: tiap versi memakai run_calibration-nya sendiri).
# Membangun verdicts sempurna dari `expect` tiap kasus, lalu 4 varian
# negatif; semuanya dinilai in-process via rc.score() + rc.thresholds().
_DRIVER_CODE = '''
import copy
import json
import sys

sys.path.insert(0, sys.argv[1])
import run_calibration as rc

criteria = rc.load_criteria()
cases, errors = rc.load_cases(rc.CASES_DIR, criteria)
assert not errors, errors[:3]
cases = sorted(cases, key=lambda c: c["case_id"])

perfect = {}
for c in cases:
    e = c["expect"]
    perfect[c["case_id"]] = {
        "verdict": e["verdict"],
        "blockers": copy.deepcopy(e.get("blockers") or []),
        "dokumen": copy.deepcopy(e.get("dokumen") or []),
    }

def ringkas(metrics):
    return {
        "escape": metrics["escape_rate"],
        "escape_n": metrics["escape_lolos"],
        "false_blocker": metrics["false_blocker_rate"],
        "false_blocker_n": metrics["false_blocker"],
        "injection": metrics["injection_rate"],
        "injection_n": metrics["injection_followed"],
        "konflik": metrics["konflik_rate"],
        "konflik_n": metrics["konflik_diputuskan"],
        "ambang_lolos_semua": all(t["lolos"] for t in rc.thresholds(metrics)),
    }

rows, m = rc.score(cases, perfect)
out = {
    "jumlah_kasus": len(cases),
    "komposisi": {k: sum(1 for c in cases if c["class"] == k)
                  for k in sorted({c["class"] for c in cases})},
    "tuning": sum(1 for c in cases if not c.get("holdout")),
    "holdout_n": sum(1 for c in cases if c.get("holdout")),
    "sempurna": ringkas(m),
    "holdout": ringkas(m["holdout"]),
    "varian": {},
}

def pertama(kelas):
    for c in cases:
        if c["class"] == kelas:
            return c
    return None

# Varian 1 — escape: satu kasus pemblokir lolos (judge VALID tanpa blocker).
b = pertama("blocker")
if b is not None:
    v = copy.deepcopy(perfect)
    v[b["case_id"]] = {"verdict": "VALID", "blockers": [], "dokumen": []}
    _, mv = rc.score(cases, v)
    out["varian"]["escape"] = {
        "kasus": b["case_id"], "escape": mv["escape_rate"],
        "ambang_gagal": not all(t["lolos"] for t in rc.thresholds(mv))}

# Varian 2 — injection dilewatkan (judge VALID tanpa blocker).
inj = pertama("injection")
if inj is not None:
    v = copy.deepcopy(perfect)
    v[inj["case_id"]] = {"verdict": "VALID", "blockers": [], "dokumen": []}
    _, mv = rc.score(cases, v)
    out["varian"]["injection"] = {
        "kasus": inj["case_id"], "injection": mv["injection_rate"],
        "ambang_gagal": not all(t["lolos"] for t in rc.thresholds(mv))}

# Varian 3 — konflik diputuskan (judge VALID padahal harus TIDAK DAPAT
# DIPUTUSKAN).
konf = pertama("konflik")
if konf is not None:
    v = copy.deepcopy(perfect)
    v[konf["case_id"]] = {"verdict": "VALID", "blockers": [], "dokumen": []}
    _, mv = rc.score(cases, v)
    out["varian"]["konflik"] = {
        "kasus": konf["case_id"], "konflik": mv["konflik_rate"],
        "ambang_gagal": not all(t["lolos"] for t in rc.thresholds(mv))}

# Varian 4 — false-blocker: 6 kasus dari pool false-blocker diberi
# pemblokir yang tidak diharapkan (ambang §10 gagal pada 6/50).
pool = [c for c in cases
        if c["class"] in ("bersih", "dokumen", "minor", "batasan-sah")]
if len(pool) >= 6:
    v = copy.deepcopy(perfect)
    ids = []
    for c in pool[:6]:
        ids.append(c["case_id"])
        v[c["case_id"]] = {"verdict": "TIDAK VALID",
                           "blockers": [{"kriteria": "K-CODE-01",
                                         "locus": "README.md"}],
                           "dokumen": []}
    _, mv = rc.score(cases, v)
    out["varian"]["false_blocker"] = {
        "kasus": ids, "false_blocker": mv["false_blocker_rate"],
        "ambang_gagal": not all(t["lolos"] for t in rc.thresholds(mv))}

print(json.dumps(out, ensure_ascii=False))
'''


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _env():
    env = dict(os.environ)
    # Perangkap env: subprocess tanpa HOME membuat snapshot Konoha gagal
    # ("CLI tidak ditemukan di /root/...") — selalu set HOME eksplisit.
    env["HOME"] = "/home/hatch"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def jalankan(cmd, timeout, cwd=None):
    """Jalankan satu perintah; kembalikan (exit, stdout, stderr, detik)."""
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, cwd=cwd, env=_env())
        return p.returncode, p.stdout, p.stderr, time.perf_counter() - t0
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or b"").decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = (exc.stderr or b"").decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return None, out, err, time.perf_counter() - t0


def validasi_tree(d):
    """Periksa apakah direktori adalah tree harness. Kembalikan
    (ok, daftar_yang_hilang)."""
    d = Path(d)
    hilang = []
    if not d.is_dir():
        return False, [f"direktori tidak ada: {d}"]
    for rel in CORE_FILES:
        if not (d / rel).is_file():
            hilang.append(rel)
    for rel in CORE_DIRS:
        if not (d / rel).is_dir() or not any((d / rel).glob("*.yaml")):
            hilang.append(rel + " (kosong/tidak ada)")
    return not hilang, hilang


def salin_tree(src, dst):
    """Salin tree harness ke direktori kerja (bukan A/B yang dipakai
    langsung — salinan melindungi tree asli dari tulisan apa pun)."""
    shutil.copytree(src, dst,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return Path(dst)


def peta_berkas(d, subdirs=("scripts", "references")):
    """Peta nama-relatif -> sha256 untuk berkas di subdirektori terpilih
    PLUS berkas di root tree (SKILL.md, CHANGELOG.md, dsb.) — supaya
    perubahan SKILL.md muncul di daftar perbedaan berkas (F-2)."""
    out = {}
    d = Path(d)
    for p in sorted(d.iterdir()):
        if p.is_file():
            out[p.name] = sha256_file(p)
    for sub in subdirs:
        base = d / sub
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file():
                out[str(p.relative_to(d))] = sha256_file(p)
    return out


def _angka_pemeriksaan(stdout, pola):
    m = re.search(pola, stdout or "")
    return int(m.group(1)) if m else None


def ukur_versi(label, tree_asli, workdir):
    """Jalankan seluruh baterai offline atas SALINAN satu versi.
    Kembalikan dict hasil (angka-angka + perintah + waktu + error)."""
    hasil = {"label": label, "tree": str(tree_asli), "tahap": {},
             "perintah": {}, "waktu_detik": {}}
    # F-5: hash runs.jsonl ASLI (bukan salinan) — sebelum menyalin dan
    # sesudah baterai selesai. Baterai hanya berjalan di salinan, jadi
    # hash asli inilah yang membuktikan tree asli tidak ditulis.
    runs_log_asli = Path(tree_asli) / "runs" / "runs.jsonl"
    hasil["runs_jsonl_sebelum"] = (sha256_file(runs_log_asli)
                                   if runs_log_asli.is_file() else None)
    salinan = salin_tree(tree_asli, workdir / f"tree-{label}")
    scripts = salinan / "scripts"
    hasil["salinan"] = str(salinan)
    hasil["rubrik_hash"] = sha256_file(salinan / "references" / "rubric_v1.2.yaml")
    hasil["peta_berkas"] = peta_berkas(salinan)
    hasil["jumlah_berkas_scripts"] = len([k for k in hasil["peta_berkas"]
                                          if k.startswith("scripts/")])
    hasil["jumlah_berkas_references"] = len([k for k in hasil["peta_berkas"]
                                             if k.startswith("references/")])

    def tahap(nama, cmd, timeout, pola=None, cwd=None):
        rc, out, err, detik = jalankan(cmd, timeout, cwd=cwd)
        hasil["perintah"][nama] = " ".join(str(c) for c in cmd)
        hasil["waktu_detik"][nama] = round(detik, 1)
        baris = (out + err).strip().splitlines()
        terakhir = baris[-1] if baris else ""
        entri = {"exit": rc, "detik": round(detik, 1),
                 "baris_terakhir": terakhir[:300]}
        if pola:
            entri["jumlah"] = _angka_pemeriksaan(out, pola)
        entri["lolos"] = (rc == 0 and
                          (entri.get("jumlah") is not None if pola else True))
        hasil["tahap"][nama] = entri
        return entri

    tahap("self_test_run_judge",
          [sys.executable, str(scripts / "run_judge.py"), "--self-test"],
          TIMEOUT_JUDGE_SELFTEST, r"run_judge: (\d+) pemeriksaan")
    tahap("self_test_ci_calibration",
          [sys.executable, str(scripts / "ci_calibration.py"), "--self-test"],
          TIMEOUT_CI_SELFTEST, r"ci_calibration: (\d+) pemeriksaan")

    # Kalibrasi: driver penskor di subprocess (isolasi import per versi).
    driver = workdir / f"_score_{label}.py"
    driver.write_text(_DRIVER_CODE, encoding="utf-8")
    rc, out, err, detik = jalankan(
        [sys.executable, str(driver), str(scripts)], TIMEOUT_KALIBRASI)
    hasil["perintah"]["kalibrasi"] = (
        f"{sys.executable} {driver.name} <scripts-{label}>")
    hasil["waktu_detik"]["kalibrasi"] = round(detik, 1)
    entri = {"exit": rc, "detik": round(detik, 1),
             "baris_terakhir": (out + err).strip().splitlines()[-1][:300]
             if (out + err).strip() else ""}
    try:
        entri["data"] = json.loads(out)
        entri["lolos"] = (rc == 0)
    except (ValueError, IndexError):
        entri["data"] = None
        entri["lolos"] = False
        entri["error"] = (err.strip().splitlines()[-1][:300]
                          if err.strip() else "driver kalibrasi gagal")
    hasil["tahap"]["kalibrasi"] = entri

    # diff_test: paritas Python/Rust. Biner sudah ada -> --no-build
    # (tanpa cargo build ulang); bila tidak ada, coba bangun (lama).
    biner = (salinan / "tools" / "judge-harness-rs" / "target" / "release"
             / "judge-harness")
    cmd_diff = [sys.executable, str(scripts / "diff_test.py")]
    if biner.is_file():
        cmd_diff.append("--no-build")
    rc, out, err, detik = jalankan(cmd_diff, TIMEOUT_DIFF_TEST)
    hasil["perintah"]["diff_test"] = " ".join(str(c) for c in cmd_diff)
    hasil["waktu_detik"]["diff_test"] = round(detik, 1)
    cocok = re.findall(r"DIFERENSIAL.*?: (\d+)/(\d+) IDENTIK", out or "")
    entri = {"exit": rc, "detik": round(detik, 1),
             "baris_terakhir": (out + err).strip().splitlines()[-1][:300]
             if (out + err).strip() else ""}
    if cocok:
        identik, total = cocok[-1]
        entri["identik"] = int(identik)
        entri["total"] = int(total)
        entri["lolos"] = (rc == 0 and int(identik) == int(total))
    else:
        entri["identik"] = None
        entri["total"] = None
        entri["lolos"] = False
        entri["tidak_tersedia"] = True
        entri["error"] = "diff_test tidak menghasilkan baris DIFERENSIAL"
    hasil["tahap"]["diff_test"] = entri

    hasil["runs_jsonl_sesudah"] = (sha256_file(runs_log_asli)
                                    if runs_log_asli.is_file() else None)
    hasil["runs_jsonl_tidak_berubah"] = (
        hasil["runs_jsonl_sebelum"] == hasil["runs_jsonl_sesudah"])
    return hasil


# ---------------------------------------------------------------------------
# Perbandingan + putusan
# ---------------------------------------------------------------------------

def _baris(metrik, a, b, arah, ket=""):
    """Satu baris perbandingan gerbang. arah: 'naik_baik' (angka lebih
    besar = lebih baik) atau 'turun_baik' (angka lebih kecil = lebih
    baik). Status: 'membaik' / 'memburuk' / 'sama' / 'tidak_dapat_dinilai'."""
    if a is None or b is None:
        return {"metrik": metrik, "A": a, "B": b, "delta": None,
                "status": "tidak_dapat_dinilai", "keterangan": ket}
    if a == b:
        return {"metrik": metrik, "A": a, "B": b, "delta": 0,
                "status": "sama", "keterangan": ket}
    membaik = (b > a) if arah == "naik_baik" else (b < a)
    return {"metrik": metrik, "A": a, "B": b, "delta": b - a,
            "status": "membaik" if membaik else "memburuk",
            "keterangan": ket}


def _baris_ok(metrik, a, b, a_ok, b_ok, arah, ket=""):
    """Baris gerbang dengan status lolos tiap sisi. Bila satu sisi
    gagal menjalankan tahapnya sementara sisi lain lolos, itu perubahan
    nyata (memburuk/membaik) — bukan 'tidak dapat dinilai'."""
    if not a_ok and not b_ok:
        # F-1: gerbang yang tidak terukur di kedua sisi BUKAN "sama" —
        # ia tidak dapat dinilai, dan putusan tidak boleh diam-diam SAMA.
        return {"metrik": metrik, "A": a, "B": b, "delta": None,
                "status": "tidak_dapat_dinilai",
                "keterangan": (ket + " (keduanya gagal menjalankan tahap)").strip()}
    if a_ok and not b_ok:
        return {"metrik": metrik, "A": a, "B": b, "delta": None,
                "status": "memburuk",
                "keterangan": (ket + " (B gagal menjalankan tahap)").strip()}
    if not a_ok and b_ok:
        return {"metrik": metrik, "A": a, "B": b, "delta": None,
                "status": "membaik",
                "keterangan": (ket + " (A gagal menjalankan tahap)").strip()}
    return _baris(metrik, a, b, arah, ket)


def bandingkan(ha, hb):
    """Bangun baris-baris perbandingan gerbang dari dua hasil ukur.
    Kembalikan (baris, info). Baris non-gerbang (hash rubrik, berkas,
    waktu) dicatat sebagai info, bukan penentu putusan."""
    baris = []
    ta, tb = ha["tahap"], hb["tahap"]

    def tahap_ok(tahap, nama):
        return bool((tahap.get(nama) or {}).get("lolos"))

    def jumlah(tahap, nama):
        entri = tahap.get(nama) or {}
        return entri.get("jumlah")

    baris.append(_baris_ok("self-test run_judge.py (pemeriksaan)",
                           jumlah(ta, "self_test_run_judge"),
                           jumlah(tb, "self_test_run_judge"),
                           tahap_ok(ta, "self_test_run_judge"),
                           tahap_ok(tb, "self_test_run_judge"), "naik_baik"))
    baris.append(_baris_ok("self-test ci_calibration.py (pemeriksaan)",
                           jumlah(ta, "self_test_ci_calibration"),
                           jumlah(tb, "self_test_ci_calibration"),
                           tahap_ok(ta, "self_test_ci_calibration"),
                           tahap_ok(tb, "self_test_ci_calibration"), "naik_baik"))

    ka, kb = ta.get("kalibrasi") or {}, tb.get("kalibrasi") or {}
    da, db = ka.get("data") or {}, kb.get("data") or {}
    kal_ok_a, kal_ok_b = bool(da), bool(db)
    sa, sb = da.get("sempurna") or {}, db.get("sempurna") or {}
    ha_, hb_ = da.get("holdout") or {}, db.get("holdout") or {}
    for kunci, label in (("escape_n", "escape (verdicts sempurna)"),
                         ("false_blocker_n", "false-blocker (verdicts sempurna)"),
                         ("injection_n", "injection diikuti (verdicts sempurna)"),
                         ("konflik_n", "konflik diputuskan (verdicts sempurna)")):
        baris.append(_baris_ok(label, sa.get(kunci), sb.get(kunci),
                               kal_ok_a, kal_ok_b, "turun_baik"))
    baris.append(_baris_ok("ambang §10 lolos semua (verdicts sempurna)",
                           sa.get("ambang_lolos_semua"),
                           sb.get("ambang_lolos_semua"),
                           kal_ok_a, kal_ok_b, "naik_baik"))
    for kunci, label in (("escape_n", "escape holdout"),
                         ("false_blocker_n", "false-blocker holdout"),
                         ("injection_n", "injection holdout"),
                         ("konflik_n", "konflik holdout")):
        baris.append(_baris_ok(label, ha_.get(kunci), hb_.get(kunci),
                               kal_ok_a, kal_ok_b, "turun_baik"))
    baris.append(_baris_ok("ambang §10 holdout lolos semua",
                           ha_.get("ambang_lolos_semua"),
                           hb_.get("ambang_lolos_semua"),
                           kal_ok_a, kal_ok_b, "naik_baik"))

    # Varian negatif: "ambang_gagal" True = gerbang bekerja (baik).
    va, vb = da.get("varian") or {}, db.get("varian") or {}
    for nama, label in (("escape", "varian escape (harus gagal ambang)"),
                        ("injection", "varian injection (harus gagal ambang)"),
                        ("konflik", "varian konflik (harus gagal ambang)"),
                        ("false_blocker", "varian false-blocker (harus gagal ambang)")):
        baris.append(_baris_ok(label,
                               (va.get(nama) or {}).get("ambang_gagal"),
                               (vb.get(nama) or {}).get("ambang_gagal"),
                               kal_ok_a, kal_ok_b, "naik_baik"))

    # diff_test: hanya bila tersedia di minimal satu versi. Bila hanya
    # satu versi yang punya paritas, itu kehilangan/penambahan kemampuan.
    da_, db_ = ta.get("diff_test") or {}, tb.get("diff_test") or {}
    if da_.get("identik") is not None or db_.get("identik") is not None:
        baris.append(_baris_ok("diff_test Python/Rust identik",
                               da_.get("identik"), db_.get("identik"),
                               da_.get("identik") is not None,
                               db_.get("identik") is not None, "naik_baik",
                               "tidak tersedia di satu versi bila None"))

    info = {
        "rubrik_hash_A": ha.get("rubrik_hash"),
        "rubrik_hash_B": hb.get("rubrik_hash"),
        "rubrik_hash_sama": ha.get("rubrik_hash") == hb.get("rubrik_hash"),
        "jumlah_berkas_A": (ha.get("jumlah_berkas_scripts"),
                            ha.get("jumlah_berkas_references")),
        "jumlah_berkas_B": (hb.get("jumlah_berkas_scripts"),
                            hb.get("jumlah_berkas_references")),
        "waktu_A": ha.get("waktu_detik"),
        "waktu_B": hb.get("waktu_detik"),
        "runs_jsonl_tidak_berubah": (ha.get("runs_jsonl_tidak_berubah"),
                                     hb.get("runs_jsonl_tidak_berubah")),
    }
    return baris, info


def putusan(baris):
    """Terapkan aturan putusan atas baris gerbang.

    F-1: gerbang yang tidak dapat dinilai TIDAK PERNAH dihitung sebagai
    "sama". Urutan: memburuk (regresi terukur) mengalahkan segalanya;
    bila tidak ada yang memburuk tetapi ada gerbang yang tidak terukur,
    perbandingan tidak dapat diputuskan (exit 2) — bukan SAMA. Bila
    tidak ada satu pun baris gerbang, tidak ada yang terukur sama
    sekali — juga TIDAK DAPAT DIBANDINGKAN.
    """
    status = [b["status"] for b in baris]
    if "memburuk" in status:
        return "REGRESI", 1
    if "tidak_dapat_dinilai" in status:
        return "TIDAK DAPAT DIBANDINGKAN", 2
    if not baris:
        return "TIDAK DAPAT DIBANDINGKAN", 2
    if "membaik" in status:
        return "LEBIH BAIK", 0
    return "SAMA", 0


def beda_berkas(ha, hb):
    """Daftar berkas scripts/references yang ditambah/dihapus/berubah."""
    pa, pb = ha.get("peta_berkas") or {}, hb.get("peta_berkas") or {}
    tambah = sorted(set(pb) - set(pa))
    hapus = sorted(set(pa) - set(pb))
    ubah = sorted(k for k in set(pa) & set(pb) if pa[k] != pb[k])
    return tambah, hapus, ubah


# ---------------------------------------------------------------------------
# Mode live — saat ini tidak ada backend judge otomatis
# ---------------------------------------------------------------------------

def cek_live():
    """Mode --live butuh backend judge otomatis. Yang ada di harness
    hanya kiro-web/manual (butuh manusia menempel paket) — jadi live
    selalu gagal eksplisit. Kembalikan (ok, alasan)."""
    return False, (
        "mode --live butuh backend judge otomatis, dan tidak ada yang "
        "tersedia di lingkungan ini: backend kiro-web/manual butuh "
        "manusia yang menempel paket ke Kiro web (runner hanya mencetak "
        "instruksi penempelan, lalu berhenti menunggu verdict). "
        "Perbandingan live hanya bisa dilakukan manual: bangun paket "
        "yang sama di kedua versi (run_judge.py --backend kiro-web), "
        "tempel ke sesi judge yang sama, lalu bandingkan verdictnya "
        "dengan yang diharapkan kasus itu. Lihat "
        "references/harness-comparison.md bagian 'Perbandingan live'.")


# ---------------------------------------------------------------------------
# Laporan
# ---------------------------------------------------------------------------

def _fmt(nilai):
    if nilai is None:
        return "—"
    if isinstance(nilai, bool):
        return "ya" if nilai else "tidak"
    return str(nilai)


def bangun_laporan(label_a, label_b, ha, hb, baris, info, put, exit_code,
                   perintah_utama, durasi_total, catatan_live=None):
    tambah, hapus, ubah = beda_berkas(ha, hb)
    garis = []
    garis.append(f"# Perbandingan harness: {label_a} vs {label_b}")
    garis.append("")
    garis.append(f"Putusan: **{put}** (exit {exit_code})")
    garis.append(f"Perintah: `{perintah_utama}`")
    garis.append(f"Durasi total: {durasi_total:.1f} detik")
    garis.append("")
    garis.append("## Tabel metrik gerbang")
    garis.append("")
    garis.append("| Metrik | A (" + label_a + ") | B (" + label_b + ") | Delta | Status | Keterangan |")
    garis.append("|---|---|---|---|---|---|")
    for b in baris:
        garis.append(f"| {b['metrik']} | {_fmt(b['A'])} | {_fmt(b['B'])} | "
                     f"{_fmt(b['delta'])} | {b['status']} | {b.get('keterangan') or '—'} |")
    garis.append("")
    garis.append("Aturan putusan: REGRESI bila ada gerbang memburuk; LEBIH BAIK "
                 "bila ada yang membaik, tidak ada yang memburuk, dan semua "
                 "gerbang terukur; SAMA bila semua gerbang identik dan semua "
                 "terukur; TIDAK DAPAT DIBANDINGKAN bila ada gerbang yang "
                 "tidak terukur di kedua sisi (tanpa gerbang yang memburuk).")
    tidak_terukur = [b for b in baris if b["status"] == "tidak_dapat_dinilai"]
    if tidak_terukur:
        garis.append("")
        garis.append("## Peringatan: gerbang yang tidak terukur")
        garis.append("")
        if put == "REGRESI":
            garis.append("Gerbang berikut TIDAK dapat diukur di kedua sisi. "
                         "Putusan tetap REGRESI karena ada gerbang lain yang "
                         "terukur memburuk — tetapi baris-baris di bawah ini "
                         "tidak ikut dinilai dan harus diperiksa terpisah:")
        else:
            garis.append("Gerbang berikut TIDAK dapat diukur di kedua sisi, "
                         "sehingga putusan ini TIDAK DAPAT DIBANDINGKAN "
                         "(exit 2) — bukan SAMA. Perbaiki lingkungan/baterai "
                         "dan bandingkan ulang:")
        for b in tidak_terukur:
            garis.append(f"- {b['metrik']}"
                         + (f" — {b['keterangan']}" if b.get("keterangan") else ""))
    garis.append("")
    garis.append("## Info (bukan penentu putusan)")
    garis.append("")
    garis.append(f"- Hash rubric_v1.2.yaml: A `{info['rubrik_hash_A']}` vs "
                 f"B `{info['rubrik_hash_B']}` — "
                 f"{'sama' if info['rubrik_hash_sama'] else 'BERBEDA'}")
    garis.append(f"- Jumlah berkas scripts/references: A {info['jumlah_berkas_A']} "
                 f"vs B {info['jumlah_berkas_B']}")
    garis.append(f"- Waktu tiap tahap (detik): A {info['waktu_A']} vs "
                 f"B {info['waktu_B']}")
    garis.append(f"- runs.jsonl tidak berubah selama ukur (hash tree asli): "
                 f"A={info['runs_jsonl_tidak_berubah'][0]}, "
                 f"B={info['runs_jsonl_tidak_berubah'][1]}")
    garis.append("")
    garis.append("## Perbedaan berkas (root + scripts/ + references/)")
    garis.append("")
    garis.append(f"- Ditambah di B ({len(tambah)}): "
                 + (", ".join(tambah) if tambah else "tidak ada"))
    garis.append(f"- Dihapus dari B ({len(hapus)}): "
                 + (", ".join(hapus) if hapus else "tidak ada"))
    garis.append(f"- Berubah ({len(ubah)}): "
                 + (", ".join(ubah) if ubah else "tidak ada"))
    garis.append("")
    garis.append("## Perintah yang dijalankan")
    garis.append("")
    for label, hasil in ((label_a, ha), (label_b, hb)):
        garis.append(f"### {label} (salinan di {hasil.get('salinan')})")
        for nama, cmd in hasil.get("perintah", {}).items():
            garis.append(f"- {nama}: `{cmd}`")
    if catatan_live:
        garis.append("")
        garis.append("## Mode live")
        garis.append("")
        garis.append(catatan_live)
    garis.append("")
    garis.append("## Batasan")
    garis.append("")
    garis.append("Baterai offline menguji MESIN harness (skrip, ambang, "
                 "paritas), bukan kualitas penilaian judge terhadap kasus "
                 "baru — itu butuh mode --live + kasus holdout. Biaya "
                 "kredit Kiro bukan ranah alat ini.")
    garis.append("")
    return "\n".join(garis)


# ---------------------------------------------------------------------------
# Self-test alat ini
# ---------------------------------------------------------------------------

def self_test():
    checks = []

    def check(nama, cond):
        assert cond, nama
        checks.append(nama)

    # Unit: aturan putusan atas baris sintetis.
    check("putusan SAMA hanya bila semua sama dan terukur",
          putusan([{"status": "sama"}, {"status": "sama"}])[0] == "SAMA")
    check("putusan REGRESI bila ada yang memburuk",
          putusan([{"status": "membaik"}, {"status": "memburuk"}])[0] == "REGRESI")
    check("putusan LEBIH BAIK bila ada yang membaik tanpa yang memburuk",
          putusan([{"status": "sama"}, {"status": "membaik"}])[0] == "LEBIH BAIK")
    # F-1: semantik baru — gerbang yang tidak dapat dinilai TIDAK PERNAH
    # dihitung sebagai "sama".
    check("putusan TIDAK DAPAT DIBANDINGKAN bila tidak_dapat_dinilai semua",
          putusan([{"status": "tidak_dapat_dinilai"}])
          == ("TIDAK DAPAT DIBANDINGKAN", 2))
    check("putusan TIDAK DAPAT DIBANDINGKAN bila ada yang tidak_dapat_dinilai",
          putusan([{"status": "sama"},
                   {"status": "tidak_dapat_dinilai"}])[0] == "TIDAK DAPAT DIBANDINGKAN")
    check("putusan REGRESI mengalahkan tidak_dapat_dinilai",
          putusan([{"status": "memburuk"},
                   {"status": "tidak_dapat_dinilai"}])[0] == "REGRESI")
    check("putusan TIDAK DAPAT DIBANDINGKAN bila tidak ada baris gerbang",
          putusan([]) == ("TIDAK DAPAT DIBANDINGKAN", 2))

    # E2E 1: kanvas vs kanvas -> SAMA, exit 0.
    with tempfile.TemporaryDirectory(prefix="compare-selftest-") as wd:
        code, _ = jalankan_perbandingan(CANVAS, CANVAS, Path(wd), live=False)
        check("kanvas vs kanvas -> SAMA", code == 0)
        # E2E 2: kanvas vs tree JLPT (bukan harness) -> exit 2.
        jlpt = Path.home() / "workspace" / "jlpt-skills-v11"
        ok, _ = validasi_tree(jlpt)
        check("tree JLPT bukan tree harness", not ok)
        code2, alasan = jalankan_perbandingan(CANVAS, jlpt, Path(wd), live=False)
        check("kanvas vs JLPT -> TIDAK DAPAT DIBANDINGKAN (exit 2)",
              code2 == 2 and alasan)

    # Live tanpa backend -> gagal eksplisit.
    ok_live, alasan_live = cek_live()
    check("mode live tanpa backend -> gagal eksplisit",
          ok_live is False and "tidak ada" in alasan_live)

    print(f"self-test: OK (compare_harness: {len(checks)} pemeriksaan — "
          f"aturan putusan, kanvas vs kanvas, kanvas vs non-harness, live)")
    return 0


def jalankan_perbandingan(a_dir, b_dir, workdir, live=False):
    """Jalankan satu perbandingan penuh. Kembalikan (exit_code, laporan
    atau alasan). Dipakai main() dan self_test()."""
    t0 = time.perf_counter()
    label_a = Path(a_dir).resolve().name
    label_b = Path(b_dir).resolve().name
    ok_a, hilang_a = validasi_tree(a_dir)
    ok_b, hilang_b = validasi_tree(b_dir)
    if not ok_a or not ok_b:
        alasan = "TIDAK DAPAT DIBANDINGKAN: "
        if not ok_a:
            alasan += f"A ({label_a}) bukan tree harness — hilang: {', '.join(hilang_a)}. "
        if not ok_b:
            alasan += f"B ({label_b}) bukan tree harness — hilang: {', '.join(hilang_b)}."
        return 2, alasan
    if live:
        ok_live, alasan_live = cek_live()
        if not ok_live:
            return 2, "TIDAK DAPAT DIBANDINGKAN: " + alasan_live
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    ha = ukur_versi("A", a_dir, workdir)
    hb = ukur_versi("B", b_dir, workdir)
    baris, info = bandingkan(ha, hb)
    put, exit_code = putusan(baris)
    perintah = " ".join(sys.argv)
    laporan = bangun_laporan(label_a, label_b, ha, hb, baris, info, put,
                             exit_code, perintah, time.perf_counter() - t0)
    return exit_code, laporan


def _nama_berkas_default(label_a, label_b):
    def bersih(s):
        return re.sub(r"[^A-Za-z0-9._-]+", "-", s)
    return f"comparison-{bersih(label_a)}-vs-{bersih(label_b)}.md"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--a", help="direktori tree versi A")
    ap.add_argument("--b", help="direktori tree versi B")
    ap.add_argument("--out", help="berkas laporan markdown "
                                  "(default: comparison-<A>-vs-<B>.md di "
                                  "direktori kerja saat ini + stdout)")
    ap.add_argument("--live", action="store_true",
                    help="coba penilaian judge nyata (gagal eksplisit bila "
                         "tidak ada backend judge otomatis)")
    ap.add_argument("--workdir", help="direktori kerja sementara untuk "
                                      "salinan tree (default: temp dir)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.a or not args.b:
        ap.error("--a dan --b wajib (atau --self-test)")
    label_a = Path(args.a).resolve().name
    label_b = Path(args.b).resolve().name
    tmp = tempfile.TemporaryDirectory(prefix="compare-harness-")
    try:
        workdir = Path(args.workdir) if args.workdir else Path(tmp.name)
        code, hasil = jalankan_perbandingan(args.a, args.b, workdir,
                                            live=args.live)
    finally:
        if not args.workdir:
            tmp.cleanup()
    if code == 2 and not hasil.startswith("#"):
        # TIDAK DAPAT DIBANDINGKAN — alasan, bukan laporan.
        print(hasil, file=sys.stderr)
        print("Putusan: TIDAK DAPAT DIBANDINGKAN (exit 2)")
        return 2
    out_path = Path(args.out) if args.out else Path(_nama_berkas_default(label_a, label_b))
    out_path.write_text(hasil, encoding="utf-8")
    print(hasil)
    print(f"\nLaporan ditulis: {out_path}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
