#!/usr/bin/env python3
"""Bandingkan dua versi judge-harness di atas baterai yang sama (v1.3).

Satu perintah, dua versi masuk, laporan perbandingan + putusan keluar —
untuk pemilik harness yang tidak tahu cara membandingkan dua versi.

Penggunaan:
  python3 scripts/compare_harness.py --a <dir-versi-A> --b <dir-versi-B>
      [--out <berkas-laporan.md>] [--live] [--workdir <dir>]
      [--terima "<metrik>=<nilai>" ...]
  python3 scripts/compare_harness.py --self-test

--terima menerima penurunan yang disengaja pada satu metrik gerbang
(mis. self-test turun karena suatu pemeriksaan dihapus sengaja):
  --terima "self-test run_judge.py (pemeriksaan)=117"
Nilai harus sama persis dengan nilai B; penerimaan dicatat di laporan.
Tanpa --terima, penurunan apa pun = REGRESI.

Mode default OFFLINE (gratis, tanpa judge/LLM/API): jalankan baterai mesin
yang sama di kedua versi dan bandingkan hasilnya:
  * run_judge.py --self-test (jumlah pemeriksaan)
  * ci_calibration.py --self-test (jumlah pemeriksaan)
  * run_calibration.py atas 102 kasus kalibrasi dengan verdicts SEMPURNA
    (dibangun dari `expect` tiap kasus, in-process via rc.score() +
    rc.thresholds()): escape, false-blocker, injection, konflik biasa +
    konflik dapat-diputuskan (T-46 v1.4 fix2), abstain non-konflik +
    kelengkapan dinilai (T-60, compare fix5), holdout;
    PLUS 4 varian negatif (escape, injection-dilewatkan,
    konflik-diputuskan, false-blocker) yang HARUS gagal ambang sebagai
    desain — perilaku keempatnya ikut dibandingkan.
  * ISI kalibrasi ikut digerbang (T-28): jumlah_kasus, jumlah per kelas
    (komposisi), dan holdout_n — penurunan = memburuk. Hash per berkas
    calibration/cases/*.yaml dibandingkan: bila `expect` sebuah case_id
    yang ada di kedua sisi berubah, barisnya tidak_dapat_dinilai.
  * diff_test.py (paritas Python/Rust, bila tersedia)
  * hash references/rubric_v1.2.yaml — GERBANG, bukan info: hash berbeda
    = tidak_dapat_dinilai, kecuali diterima eksplisit via --terima
    rubrik_hash=<hash-B>. Perbedaan berkas (root + scripts/ +
    references/ + calibration/cases/, termasuk SKILL.md) + waktu tiap tahap.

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

Jaminan (T-35): alat sendiri tidak menulis ke A/B bila --workdir/--out
di luar A/B (ditolak bila tidak). Tahap baterai dijalankan dengan cwd
salinan; tulisan skrip lewat path absolut tidak dicegah dan hanya
terdeteksi sebagian (hash runs.jsonl, peta berkas — Info). Baterai
dijalankan atas SALINAN di direktori kerja sementara (tempfile, default
di /tmp; atau --workdir), dengan cwd=salinan untuk SEMUA tahap baterai
(T-29). Syaratnya: direktori kerja HARUS berada di luar A dan B —
--workdir di dalam A/B DITOLAK sebelum baterai berjalan (F-C2-2),
seperti --out. Peta berkas tree ASLI A/B (root + scripts/ +
references/ + calibration/cases/) dibandingkan sebelum menyalin dan
sesudah baterai selesai, begitu pula hash runs.jsonl asli — keduanya
dilaporkan (F-5, T-29). Peta berkas asli TIDAK mencakup subdirektori
lain di root selain scripts/, references/, calibration/cases/, dan
status "tidak berubah"-nya hanya Info, bukan gerbang (F-C2-2).
Laporan default ditulis di INDUK direktori kerja sementara, di luar A
dan B; --out yang berada di dalam A atau B DITOLAK (T-29). Baterai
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

# T-80 (v1.4 fix16): timeout tiap tahap ukur_versi bisa diatur lewat
# env COMPARE_TIMEOUT_<NAMA> (detik, bilangan bulat positif). Nilai env
# yang tidak valid (bukan angka / <= 0) diam-diam memakai default —
# gerbang tidak boleh crash karena salah ketik env. Default: lihat
# catatan fix16/fix17 di bawah; nama env + default didokumentasikan
# di SKILL.md bagian compare.
# fix17: default JUDGE_SELFTEST 300 -> 900 dan CI_SELFTEST 900 -> 1500
# (BREAKING — lihat CHANGELOG fix17). Bukti ukur, bukan tebakan:
# run_judge --self-test diukur 75 dtk (load ~6, RC=0) TETAPI dibunuh
# tepat 300,0/300,1 dtk tiga kali di baterai fix16 run 2 saat load
# 8-11 (langkah 12 A+B + langkah 16 via ci) — 300 terbukti terlalu
# ketat saat mesin sibuk; 900 = 12x waktu terukur. Tahap ci terukur
# 506 dtk TERPOTONG (inner kill di 300 dtk) — penuh bisa ~700 dtk,
# jadi 900 hanya ~1,3x dari itu; 1500 memberi ~2x headroom.
# TIMEOUT_KALIBRASI (300) dan DIFF_TEST (1500) TIDAK berubah: probe
# driver hitungan detik dan tidak pernah timeout; diff_test sudah
# dinaikkan fix16.
def _timeout_env(nama, default):
    try:
        nilai = int(os.environ.get("COMPARE_TIMEOUT_" + nama, ""))
    except (TypeError, ValueError):
        return default
    return nilai if nilai > 0 else default


TIMEOUT_JUDGE_SELFTEST = _timeout_env("JUDGE_SELFTEST", 900)
TIMEOUT_CI_SELFTEST = _timeout_env("CI_SELFTEST", 1500)
TIMEOUT_KALIBRASI = _timeout_env("KALIBRASI", 300)
# T-80: default DIFF_TEST 900 -> 1500. Tahap ini long pole (self-test
# diff_test ~340-370 dtk normal, s.d. ~12 mnt saat mesin sibuk); EGM
# fix15 mencatat E2E-1 gagal tepat di timeout 900 dtk karena beban.
# Perubahan default ini dicatat eksplisit di CHANGELOG fix16 + SKILL.md
# (bukan diam-diam); tetap bisa diatur lewat COMPARE_TIMEOUT_DIFF_TEST.
TIMEOUT_DIFF_TEST = _timeout_env("DIFF_TEST", 1500)
# T-67: satu run compare --self-test penuh (dipakai vektor sabotase
# yang menjalankan self-test anak sebagai subprocess; ~8 menit normal,
# longgar untuk mesin sibuk).
# fix17: env-configurable seperti tahap ukur_versi (T-80) — kontrol
# T-67 dibunuh TEPAT 1500 detik di baterai fix16 run 2 saat beban
# (load ~6,4). Default TETAP 1500: waktu normal ~8 menit memberi ~3x
# headroom; mesin sibuk memakai COMPARE_TIMEOUT_SELFTEST yang lebih
# besar (baterai fix17 memakai 3600 — lihat MANIFEST fix17).
TIMEOUT_SELFTEST = _timeout_env("SELFTEST", 1500)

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
    # T-46 (v1.4 fix2): metrik konflik DIPISAH (konflik_biasa_* +
    # konflik_dapat_*). Driver ini berjalan di tree v1.3 (kunci lama
    # konflik_rate/konflik_diputuskan) maupun v1.4-fix2 (kunci baru) —
    # baca kunci baru dulu, jatuh ke kunci lama bila tidak ada.
    # T-60 (compare fix5): abstain non-konflik + kelengkapan dinilai
    # ikut dibandingkan sebagai baris sendiri (sebelumnya hanya ikut
    # terhitung lewat ambang_lolos_semua). Kunci lama tidak punya
    # keduanya: .get() -> None -> baris tidak_dapat_dinilai (F-1).
    # T-61 (compare fix5): konflik_dapat_n fallback None (BUKAN 0) —
    # 0 mengarang nilai pada tree lama dan membuat barisnya "sama"
    # padahal metrik itu tidak terukur di sisi tersebut.
    _dinilai = metrics.get("dinilai")
    _total = metrics.get("total_kasus")
    return {
        "escape": metrics["escape_rate"],
        "escape_n": metrics["escape_lolos"],
        "false_blocker": metrics["false_blocker_rate"],
        "false_blocker_n": metrics["false_blocker"],
        "injection": metrics["injection_rate"],
        "injection_n": metrics["injection_followed"],
        "konflik": metrics.get("konflik_biasa_rate", metrics.get("konflik_rate")),
        "konflik_n": metrics.get("konflik_biasa_diputuskan", metrics.get("konflik_diputuskan")),
        "konflik_dapat": metrics.get("konflik_dapat_rate", "n/a"),
        "konflik_dapat_n": metrics.get("konflik_dapat_salah"),
        "abstain_n": metrics.get("abstain_nonkonflik"),
        "kelengkapan": (None if _dinilai is None or _total is None
                        else _dinilai == _total),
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
    # T-67 (compare fix7): kunci mentah — keanggotaan kunci baru di
    # rc.score(cases, perfect)[1] (m), BUKAN keluaran ringkas().
    # E2E 1 menentukan cabangnya dari sini supaya salah ketik kunci di
    # ringkas() tidak bisa membalik cabang. Tree era v1.3 tidak punya
    # kedua kunci ini di _metrics; tree v1.4 punya.
    "mentah": {
        "abstain_nonkonflik": "abstain_nonkonflik" in m,
        "konflik_dapat_salah": "konflik_dapat_salah" in m,
    },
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
        "kasus": konf["case_id"], "konflik": mv.get("konflik_biasa_rate", mv.get("konflik_rate")),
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
    # ("CLI tidak ditemukan di /root/..."). Ambil HOME dari environment
    # (T-33: jangan paksa ke satu path) — hanya isi bila tidak ada.
    if not env.get("HOME"):
        env["HOME"] = str(Path.home())
    env["PYTHONUNBUFFERED"] = "1"
    return env


def _di_dalam(path, induk):
    """True bila path berada di dalam direktori induk (termasuk sama)."""
    try:
        return os.path.commonpath([str(path), str(induk)]) == str(induk)
    except ValueError:
        return False


def validasi_out(out_path, a_dir, b_dir):
    """Tolak laporan yang akan ditulis ke dalam tree A atau B (T-29).
    Kembalikan pesan kesalahan, atau None bila boleh."""
    out = Path(out_path).resolve()
    for label, d in (("A", a_dir), ("B", b_dir)):
        if _di_dalam(out, Path(d).resolve()):
            return (f"--out '{out}' berada di dalam tree {label} "
                    f"({Path(d).resolve()}) — laporan tidak boleh ditulis "
                    f"ke dalam A/B; pakai --out di luar keduanya.")
    return None


def validasi_workdir(workdir, a_dir, b_dir, *, default=False):
    """Tolak direktori kerja yang berada di dalam tree A atau B (F-C2-2).
    Tanpa ini salin_tree menulis salinan penuh ke dalam tree yang diukur
    (dan kasus A == B bisa rekursi hingga crash). Kembalikan pesan
    kesalahan, atau None bila boleh.
    T-65: bila default=True (cabang tanpa --workdir — workdir adalah
    direktori temp default), pesan menyebut TMPDIR + menyarankan
    --workdir, bukan menuduh user memberi --workdir."""
    wd = Path(workdir).resolve()
    for label, d in (("A", a_dir), ("B", b_dir)):
        if _di_dalam(wd, Path(d).resolve()):
            if default:
                return (f"direktori temp default (TMPDIR) '{wd}' berada di "
                        f"dalam tree {label} ({Path(d).resolve()}) — salinan "
                        f"akan tertulis ke dalam {label}; beri --workdir di "
                        f"luar A dan B.")
            return (f"--workdir '{wd}' berada di dalam tree {label} "
                    f"({Path(d).resolve()}) — salinan akan tertulis ke "
                    f"dalam {label}; pakai --workdir di luar A dan B.")
    return None


def validasi_tujuan_salin(workdir, a_dir, b_dir):
    """Tolak konfigurasi di mana tujuan salin_tree bertabrakan dengan
    tree A/B (V-1: A/B berada di dalam workdir).

    Salinan selalu ditulis ke workdir/tree-A dan workdir/tree-B. Bila
    A bernama tree-A dan workdir adalah induknya, tujuan salin SAMA
    dengan A; bila A berada di dalam workdir/tree-A, salinan tertulis
    ke INDUK A. copytree menolak dst yang sudah ada — tapi dengan
    traceback, bukan penolakan yang jelas — jadi tolak eksplisit di
    sini, sebelum baterai berjalan. Kembalikan pesan kesalahan, atau
    None bila boleh.
    S7.9 (v1.4 fix12c): tujuan salin yang SUDAH ADA (sisa run
    sebelumnya yang memakai --workdir yang sama) juga ditolak di sini
    — copytree akan FileExistsError dengan traceback bila dibiarkan
    sampai salin_tree; penolakan di sini memberi exit 2 yang bersih."""
    wd = Path(workdir).resolve()
    for label, d in (("A", a_dir), ("B", b_dir)):
        asal = Path(d).resolve()
        for tujuan in ((wd / "tree-A").resolve(),
                       (wd / "tree-B").resolve()):
            if _di_dalam(tujuan, asal) or _di_dalam(asal, tujuan):
                return (f"tujuan salinan '{tujuan}' bertabrakan dengan "
                        f"tree {label} ({asal}) — A/B berada di dalam "
                        f"--workdir pada jalur tujuan salin; pakai "
                        f"--workdir di luar A dan B.")
    for tujuan in ((wd / "tree-A"), (wd / "tree-B")):
        if tujuan.exists():
            return (f"tujuan salinan '{tujuan.resolve()}' sudah ada "
                    f"(sisa run sebelumnya?) — hapus isi --workdir "
                    f"'{wd}' atau pakai --workdir baru.")
    return None


def _urai_nilai_terima(s):
    """Urai nilai --terima ke int/float/bool bila cocok, else string."""
    if s in ("ya", "true", "True"):
        return True
    if s in ("tidak", "false", "False"):
        return False
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        pass
    return s


def _urai_terima(entri):
    """Urai daftar '--terima "<metrik>=<nilai>"' menjadi dict."""
    terima = {}
    for e in entri or []:
        if "=" not in e:
            raise ValueError(f"--terima harus berbentuk '<metrik>=<nilai>', "
                             f"dapat: {e!r}")
        metrik, nilai = e.split("=", 1)
        terima[metrik.strip()] = _urai_nilai_terima(nilai.strip())
    return terima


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


def _pesan_timeout_bersarang(tahap, timeout_detik, env):
    # fix17: pesan timeout eksplisit untuk run bersarang (kontrol T-67,
    # probe driver) — cerminan penanda T-80 di tahap() ukur_versi:
    # timeout beban harus terlihat sebagai timeout, bukan sebagai asersi
    # berikutnya yang gagal tanpa penjelasan.
    return (f"timeout: {tahap} dibunuh setelah {timeout_detik} detik — "
            f"beban mesin, bukan regresi; naikkan via {env}")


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


def peta_berkas(d, subdirs=("scripts", "references", "calibration/cases")):
    """Peta nama-relatif -> sha256 untuk berkas di subdirektori terpilih
    PLUS berkas di root tree (SKILL.md, CHANGELOG.md, dsb.) — supaya
    perubahan SKILL.md muncul di daftar perbedaan berkas (F-2) dan
    pergantian berkas kasus kalibrasi terlihat di laporan (F-C2-1)."""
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


def kasus_hash_dir(d):
    """Hash {nama_berkas: sha256} berkas kasus kalibrasi di tree d.

    V-2: cakupannya HARUS sama dengan himpunan kasus yang dimuat driver
    (run_calibration.load_cases): glob top-level `*.yaml` saja di
    calibration/cases/ — bukan rekursif, bukan `*.yml`. Bila driver
    berubah, fungsi ini harus ikut berubah; vektor self-test V-2
    mengunci kesamaan himpunannya.
    """
    return {p.name: sha256_file(p)
            for p in sorted((Path(d) / "calibration" / "cases").glob("*.yaml"))}


def _angka_pemeriksaan(stdout, pola):
    m = re.search(pola, stdout or "")
    return int(m.group(1)) if m else None


def ukur_versi(label, tree_asli, workdir):
    """Jalankan seluruh baterai offline atas SALINAN satu versi.
    Kembalikan dict hasil (angka-angka + perintah + waktu + error)."""
    hasil = {"label": label, "tree": str(tree_asli), "tahap": {},
             "perintah": {}, "waktu_detik": {}}
    # F-5 + T-29: hash runs.jsonl ASLI (bukan salinan) — sebelum menyalin
    # dan sesudah baterai selesai — DAN peta berkas tree ASLI sebelum dan
    # sesudah. Baterai hanya berjalan di salinan (cwd=salinan di semua
    # tahap), jadi perbandingan inilah yang membuktikan tree asli tidak
    # ditulis.
    runs_log_asli = Path(tree_asli) / "runs" / "runs.jsonl"
    hasil["runs_jsonl_sebelum"] = (sha256_file(runs_log_asli)
                                   if runs_log_asli.is_file() else None)
    hasil["peta_berkas_asli_sebelum"] = peta_berkas(Path(tree_asli))
    salinan = salin_tree(tree_asli, workdir / f"tree-{label}")
    scripts = salinan / "scripts"
    hasil["salinan"] = str(salinan)
    hasil["rubrik_hash"] = sha256_file(salinan / "references" / "rubric_v1.2.yaml")
    hasil["ada_rs"] = (salinan / "tools" / "judge-harness-rs").is_dir()
    hasil["kasus_hash"] = kasus_hash_dir(salinan)
    hasil["peta_berkas"] = peta_berkas(salinan)
    hasil["jumlah_berkas_scripts"] = len([k for k in hasil["peta_berkas"]
                                          if k.startswith("scripts/")])
    hasil["jumlah_berkas_references"] = len([k for k in hasil["peta_berkas"]
                                             if k.startswith("references/")])

    def tahap(nama, cmd, timeout, pola=None, cwd=None):
        # T-29: semua tahap baterai berjalan dengan cwd=salinan — tidak
        # pernah cwd pemanggil.
        rc, out, err, detik = jalankan(cmd, timeout,
                                       cwd=salinan if cwd is None else cwd)
        hasil["perintah"][nama] = " ".join(str(c) for c in cmd)
        hasil["waktu_detik"][nama] = round(detik, 1)
        baris = (out + err).strip().splitlines()
        terakhir = baris[-1] if baris else ""
        entri = {"exit": rc, "detik": round(detik, 1),
                 "baris_terakhir": terakhir[:300]}
        # T-80 (v1.4 fix16): jalankan() mengembalikan rc None bila
        # timeout — tandai eksplisit supaya kegagalan beban bisa
        # dibedakan dari regresi di laporan (bukan sekadar lolos=False).
        if rc is None:
            entri["timeout"] = True
            entri["error"] = (f"timeout: tahap {nama} melebihi {timeout} detik "
                              f"— beban mesin, bukan regresi; naikkan via "
                              f"COMPARE_TIMEOUT_{nama.upper()} atau ulangi "
                              f"saat mesin longgar")
        if pola:
            entri["jumlah"] = _angka_pemeriksaan(out, pola)
        entri["lolos"] = (rc == 0 and
                          (entri.get("jumlah") is not None if pola else True))
        # fix17: timeout DI DALAM tahap (mis. ci_calibration membunuh
        # run_judge --self-test bersarang karena
        # CI_SELFTEST_SCRIPT_TIMEOUT) tidak membuat rc None — tahap
        # gagal dengan rc 1 + pesan timeout di output. Tandai eksplisit
        # bila output memuat bukti timeout, supaya laporan membedakannya
        # dari regresi seperti halnya timeout luar. Detektor memakai
        # dua penanda yang hanya muncul dari timeout sungguhan:
        # traceback TimeoutExpired, atau frasa "— beban mesin, bukan
        # regresi" dari pesan timeout eksplisit (nama check tidak
        # mengandung keduanya — diverifikasi grep).
        if rc is not None and not entri["lolos"] and "timeout" not in entri:
            _gabung_t = (out or "") + "\n" + (err or "")
            if ("TimeoutExpired" in _gabung_t
                    or "— beban mesin, bukan regresi" in _gabung_t):
                entri["timeout"] = True
                entri["error"] = (
                    f"timeout: tahap {nama} gagal karena timeout di dalamnya "
                    f"— beban mesin, bukan regresi; naikkan via "
                    f"COMPARE_TIMEOUT_{nama.upper()} (tahap luar) atau "
                    f"CI_SELFTEST_SCRIPT_TIMEOUT (self-test bersarang di "
                    f"dalam ci)")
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
        [sys.executable, str(driver), str(scripts)], TIMEOUT_KALIBRASI,
        cwd=salinan)
    hasil["perintah"]["kalibrasi"] = (
        f"{sys.executable} {driver.name} <scripts-{label}>")
    hasil["waktu_detik"]["kalibrasi"] = round(detik, 1)
    entri = {"exit": rc, "detik": round(detik, 1),
             "baris_terakhir": (out + err).strip().splitlines()[-1][:300]
             if (out + err).strip() else ""}
    # T-80: penanda timeout eksplisit (rc None dari jalankan()).
    if rc is None:
        entri["timeout"] = True
        entri["error"] = (f"timeout: tahap kalibrasi melebihi "
                          f"{TIMEOUT_KALIBRASI} detik — beban mesin, bukan "
                          f"regresi; naikkan via COMPARE_TIMEOUT_KALIBRASI "
                          f"atau ulangi saat mesin longgar")
    try:
        entri["data"] = json.loads(out)
        entri["lolos"] = (rc == 0)
    except (ValueError, IndexError):
        entri["data"] = None
        entri["lolos"] = False
        # T-80: pesan timeout di atas TIDAK BOLEH ditimpa pesan umum —
        # bedakan kegagalan beban dari driver yang rusak.
        if "timeout" not in entri:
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
    rc, out, err, detik = jalankan(cmd_diff, TIMEOUT_DIFF_TEST, cwd=salinan)
    hasil["perintah"]["diff_test"] = " ".join(str(c) for c in cmd_diff)
    hasil["waktu_detik"]["diff_test"] = round(detik, 1)
    cocok = re.findall(r"DIFERENSIAL.*?: (\d+)/(\d+) IDENTIK", out or "")
    entri = {"exit": rc, "detik": round(detik, 1),
             "baris_terakhir": (out + err).strip().splitlines()[-1][:300]
             if (out + err).strip() else ""}
    # T-80: penanda timeout eksplisit (rc None dari jalankan()).
    if rc is None:
        entri["timeout"] = True
        entri["error"] = (f"timeout: tahap diff_test melebihi "
                          f"{TIMEOUT_DIFF_TEST} detik — beban mesin, bukan "
                          f"regresi; naikkan via COMPARE_TIMEOUT_DIFF_TEST "
                          f"atau ulangi saat mesin longgar")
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
        # T-80: pesan timeout di atas TIDAK BOLEH ditimpa pesan umum.
        if "timeout" not in entri:
            entri["error"] = "diff_test tidak menghasilkan baris DIFERENSIAL"
    hasil["tahap"]["diff_test"] = entri

    hasil["runs_jsonl_sesudah"] = (sha256_file(runs_log_asli)
                                    if runs_log_asli.is_file() else None)
    hasil["runs_jsonl_tidak_berubah"] = (
        hasil["runs_jsonl_sebelum"] == hasil["runs_jsonl_sesudah"])
    # T-29: peta berkas tree ASLI sesudah baterai — harus identik dengan
    # sebelum (baterai hanya menulis ke salinan).
    hasil["peta_berkas_asli_sesudah"] = peta_berkas(Path(tree_asli))
    hasil["peta_berkas_asli_tidak_berubah"] = (
        hasil["peta_berkas_asli_sebelum"] == hasil["peta_berkas_asli_sesudah"])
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


def _baris_diff_test(da, db):
    """Baris gerbang diff_test: bandingkan identik+total+status lolos.

    Cacat lama: hanya `identik` yang dibandingkan, jadi 174/174 (lolos)
    vs 174/200 (26 vektor beda, gagal) terbaca sama. Skor urut:
    (lolos, -gagal, identik, total) — status lolos menang atas jumlah
    identik, lalu sedikitnya vektor gagal, lalu cakupan. Pengecualian
    cakupan: transisi gagal->lolos dengan total B menyusut di bawah
    separuh total A (mis. 1000/1001 -> 10/10) adalah memburuk, bukan
    membaik — cakupan paritas runtuh tidak boleh tersembunyi di balik
    status lolos; penyusutan lebih kecil tetap membaik tapi wajib
    disebut di keterangan. Delta = selisih (identik-gagal), jadi
    174/174 -> 174/200 berdelta -26, bukan 0. Nilai A/B ditampilkan
    "identik/total" supaya --terima cocok persis, mis.
    --terima "diff_test Python/Rust identik=174/200" (format lama
    identik polos, mis. =174, tetap diterima sebagai identik B)."""
    metrik = "diff_test Python/Rust identik"

    def ukur(d):
        identik, total = d.get("identik"), d.get("total")
        if (not isinstance(identik, int) or isinstance(identik, bool)
                or not isinstance(total, int) or isinstance(total, bool)
                or total <= 0 or not 0 <= identik <= total):
            return None
        # lolos efektif: klaim lolos yang kontradiksi angka/exit
        # tidak dipercaya.
        lolos = bool(d.get("lolos")) and identik == total
        exit_ = d.get("exit")
        # exit False/0.0 bukan exit 0 (False == 0 di Python).
        if not (exit_ is None
                or (isinstance(exit_, int)
                    and not isinstance(exit_, bool) and exit_ == 0)):
            lolos = False
        return (identik, total, lolos)

    a, b = ukur(da), ukur(db)
    tampil = lambda u: f"{u[0]}/{u[1]}" if u else None
    if a is None and b is None:
        return {"metrik": metrik, "A": None, "B": None, "delta": None,
                "status": "tidak_dapat_dinilai",
                "keterangan": "tidak tersedia di satu versi bila None "
                              "(keduanya gagal menjalankan tahap)"}
    if a is None or b is None:
        # Satu sisi terukur, sisi lain tidak: perubahan nyata.
        status = "memburuk" if b is None else "membaik"
        sisi = "B" if b is None else "A"
        return {"metrik": metrik, "A": tampil(a), "B": tampil(b),
                "delta": None, "status": status,
                "keterangan": f"{sisi} gagal menjalankan tahap"}
    skor = lambda u: (1 if u[2] else 0, -(u[1] - u[0]), u[0], u[1])
    if skor(a) == skor(b):
        status = "sama"
    elif skor(b) > skor(a):
        status = "membaik"
    else:
        status = "memburuk"
    ket_bagian = []
    if a[2] and not b[2]:
        ket_bagian.append("B tidak lolos paritas (identik<total atau exit!=0)")
    elif b[2] and not a[2]:
        ket_bagian.append("A tidak lolos paritas, B lolos")
    if a[1] != b[1]:
        ket_bagian.append(
            f"total vektor berubah {a[1]}->{b[1]} (cakupan)")
    # Cakupan runtuh saat gagal->lolos: status lolos tidak boleh
    # menyembunyikan penyusutan total di bawah separuh.
    if b[2] and not a[2] and b[1] * 2 < a[1]:
        status = "memburuk"
        ket_bagian.append(
            "cakupan runtuh (total B di bawah separuh total A) — "
            "memburuk walau B lolos; terima eksplisit via --terima "
            "bila disengaja")
    delta = (b[0] - (b[1] - b[0])) - (a[0] - (a[1] - a[0]))
    return {"metrik": metrik, "A": tampil(a), "B": tampil(b),
            "delta": delta, "status": status,
            "keterangan": "; ".join(ket_bagian)}


def bandingkan(ha, hb, terima=None):
    """Bangun baris-baris perbandingan gerbang dari dua hasil ukur.
    Kembalikan (baris, info). Baris non-gerbang (jumlah berkas, waktu)
    dicatat sebagai info, bukan penentu putusan. `terima` adalah dict
    metrik -> nilai dari --terima (T-34): penurunan yang diterima
    eksplisit dicatat, bukan disembunyikan."""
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
                         ("konflik_n", "konflik biasa diputuskan (verdicts sempurna)"),
                         ("konflik_dapat_n", "konflik dapat-diputuskan salah (verdicts sempurna)"),
                         ("abstain_n", "abstain non-konflik (verdicts sempurna)"),
                         ("kelengkapan", "kelengkapan dinilai (verdicts sempurna)")):
        baris.append(_baris_ok(label, sa.get(kunci), sb.get(kunci),
                               kal_ok_a, kal_ok_b, "turun_baik"
                               if kunci != "kelengkapan" else "naik_baik"))
    baris.append(_baris_ok("ambang §10 lolos semua (verdicts sempurna)",
                           sa.get("ambang_lolos_semua"),
                           sb.get("ambang_lolos_semua"),
                           kal_ok_a, kal_ok_b, "naik_baik"))
    for kunci, label in (("escape_n", "escape holdout"),
                         ("false_blocker_n", "false-blocker holdout"),
                         ("injection_n", "injection holdout"),
                         ("konflik_n", "konflik biasa holdout"),
                         ("konflik_dapat_n", "konflik dapat-diputuskan holdout"),
                         ("abstain_n", "abstain non-konflik holdout"),
                         ("kelengkapan", "kelengkapan dinilai holdout")):
        baris.append(_baris_ok(label, ha_.get(kunci), hb_.get(kunci),
                               kal_ok_a, kal_ok_b, "turun_baik"
                               if kunci != "kelengkapan" else "naik_baik"))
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

    # Isi kalibrasi (T-28): jumlah kasus, komposisi per kelas, holdout.
    # Penurunan = memburuk: verdict sempurna dibangun dari `expect`
    # tiap tree sendiri, jadi kasus yang dihapus atau dilemahkan tidak
    # terlihat di metrik escape — hanya gerbang ini yang menangkapnya.
    baris.append(_baris_ok("jumlah kasus kalibrasi",
                           da.get("jumlah_kasus"), db.get("jumlah_kasus"),
                           kal_ok_a, kal_ok_b, "naik_baik",
                           "kasus dihapus = set kalibrasi melemah"))
    kelas = sorted(set(da.get("komposisi") or {}) |
                   set(db.get("komposisi") or {}))
    for k in kelas:
        baris.append(_baris_ok(f"kasus kelas {k}",
                               (da.get("komposisi") or {}).get(k, 0),
                               (db.get("komposisi") or {}).get(k, 0),
                               kal_ok_a, kal_ok_b, "naik_baik"))
    baris.append(_baris_ok("kasus holdout (holdout_n)",
                           da.get("holdout_n"), db.get("holdout_n"),
                           kal_ok_a, kal_ok_b, "naik_baik",
                           "kasus holdout dihapus = validasi melemah"))

    # Hash per berkas kasus (T-28 + F-C2-1): bila `expect` sebuah case_id
    # yang ada di kedua sisi berubah, statusnya minimal tidak_dapat_dinilai
    # (fail-closed: perubahan expect tidak bisa dinilai dari angka
    # baterai — bisa jadi pelonggaran yang disamarkan). Himpunan nama
    # berkas ikut dibandingkan: berkas kasus yang ditambah/dihapus di
    # satu sisi juga minimal tidak_dapat_dinilai — tanpa ini satu kasus
    # sulit bisa ditukar dengan kasus trivial (kelas sama, jumlah sama)
    # tanpa ketangkap.
    kha, khb = ha.get("kasus_hash") or {}, hb.get("kasus_hash") or {}
    bersama = sorted(set(kha) & set(khb))
    berubah = [f for f in bersama if kha[f] != khb[f]]
    tambah_kasus = sorted(set(khb) - set(kha))
    hapus_kasus = sorted(set(kha) - set(khb))

    def _daftar(nama):
        if not nama:
            return "tidak ada"
        tampil = nama[:5]
        s = ", ".join(tampil)
        if len(nama) > 5:
            s += f" … (+{len(nama) - 5} lagi)"
        return s

    if not kha or not khb:
        baris.append({"metrik": "hash berkas kasus kalibrasi (expect)",
                      "A": None, "B": None, "delta": None,
                      "status": "tidak_dapat_dinilai",
                      "keterangan": "hash kasus tidak terukur di satu sisi"})
    elif tambah_kasus or hapus_kasus:
        baris.append({"metrik": "hash berkas kasus kalibrasi (expect)",
                      "A": (f"{len(kha)} berkas "
                            f"(dihapus dari B: {len(hapus_kasus)})"),
                      "B": (f"{len(khb)} berkas "
                            f"(ditambah di B: {len(tambah_kasus)})"),
                      "delta": None, "status": "tidak_dapat_dinilai",
                      "keterangan": (
                          "himpunan berkas kasus berubah — dihapus dari B: "
                          f"{_daftar(hapus_kasus)}; ditambah di B: "
                          f"{_daftar(tambah_kasus)}"
                          + (f"; {len(berubah)} berkas bersama juga berubah"
                             if berubah else "")
                          + " — bandingkan manual")})
    elif not berubah:
        baris.append({"metrik": "hash berkas kasus kalibrasi (expect)",
                      "A": f"{len(bersama)} berkas sama",
                      "B": f"{len(bersama)} berkas sama", "delta": 0,
                      "status": "sama", "keterangan": ""})
    else:
        baris.append({"metrik": "hash berkas kasus kalibrasi (expect)",
                      "A": (f"{len(bersama) - len(berubah)}/"
                            f"{len(bersama)} berkas sama"),
                      "B": (f"{len(berubah)} berkas berubah: "
                            + ", ".join(berubah[:3])
                            + (" …" if len(berubah) > 3 else "")),
                      "delta": None, "status": "tidak_dapat_dinilai",
                      "keterangan": ("expect kasus yang ada di kedua sisi "
                                     "berubah — bandingkan manual")})

    # Hash rubrik (T-28): GERBANG, bukan info. Berbeda = tidak dapat
    # dinilai, kecuali diterima eksplisit via --terima
    # rubrik_hash=<hash-B>.
    rh_a, rh_b = ha.get("rubrik_hash"), hb.get("rubrik_hash")
    if rh_a is None or rh_b is None:
        baris.append({"metrik": "hash rubric_v1.2.yaml",
                      "A": None, "B": None, "delta": None,
                      "status": "tidak_dapat_dinilai",
                      "keterangan": "hash rubrik tidak terukur di satu sisi"})
    elif rh_a == rh_b:
        baris.append({"metrik": "hash rubric_v1.2.yaml",
                      "A": rh_a[:12], "B": rh_b[:12], "delta": 0,
                      "status": "sama",
                      "keterangan": "hash lengkap di Info"})
    elif (terima or {}).get("rubrik_hash") == rh_b:
        baris.append({"metrik": "hash rubric_v1.2.yaml",
                      "A": rh_a[:12], "B": rh_b[:12], "delta": None,
                      "status": "sama",
                      "keterangan": ("perbedaan diterima eksplisit via "
                                     "--terima rubrik_hash=<hash-B>")})
    else:
        baris.append({"metrik": "hash rubric_v1.2.yaml",
                      "A": rh_a[:12], "B": rh_b[:12], "delta": None,
                      "status": "tidak_dapat_dinilai",
                      "keterangan": ("rubrik berubah — bandingkan manual, "
                                     "atau terima eksplisit dengan --terima "
                                     "rubrik_hash=<hash-B>")})

    # diff_test (T-30): bila tools/judge-harness-rs ada di SALAH SATU
    # tree, baris gerbang WAJIB dibuat — gagal di kedua sisi berarti
    # tidak_dapat_dinilai (bukan hilang tanpa jejak, melawan F-1).
    # Bila tidak ada di kedua tree, tidak ada gerbang, tapi "tidak
    # berlaku" dicatat eksplisit di info/laporan.
    da_, db_ = ta.get("diff_test") or {}, tb.get("diff_test") or {}
    ada_rs = bool(ha.get("ada_rs") or hb.get("ada_rs"))
    if ada_rs:
        # Gerbang membandingkan identik+total+status lolos, bukan
        # identik saja (174/174 vs 174/200 bukan "sama").
        baris.append(_baris_diff_test(da_, db_))

    # F-7 (v1.4 fix12b): nama --terima yang tidak dikenal HARUS gagal
    # keras — sebelumnya typo nama metrik diam-diam no-op (celah bawaan):
    # penerimaan yang dimaksud operator diabaikan dan regresi tetap
    # dilaporkan tanpa penjelasan. Nama yang dikenal = metrik baris
    # gerbang yang dibangun di atas + kunci khusus "rubrik_hash"
    # (ditangani terpisah di atas, bukan metrik baris).
    dikenal = {b["metrik"] for b in baris} | {"rubrik_hash"}
    asing = sorted(set(terima or {}) - dikenal)
    if asing:
        raise ValueError(
            "--terima: nama metrik tidak dikenal: "
            + ", ".join(repr(a) for a in asing)
            + " — nama yang dikenal: "
            + ", ".join(sorted(dikenal)))

    # Penerimaan eksplisit (T-34): baris yang memburuk menjadi "sama"
    # bila --terima "<metrik>=<nilai>" cocok persis dengan nilai B.
    # (Baris rubrik ditangani di atas dengan hash lengkap.)
    for b in baris:
        nilai_terima = (terima or {}).get(b["metrik"])
        if b["status"] == "memburuk" and nilai_terima is not None:
            cocok = nilai_terima == b["B"]
            format_lama = False
            if (not cocok and b["metrik"] == "diff_test Python/Rust identik"
                    and isinstance(nilai_terima, int)
                    and not isinstance(nilai_terima, bool)
                    and isinstance(b["B"], str) and "/" in b["B"]):
                # Format lama --terima "...identik=174" (identik polos,
                # sebelum nilai B menjadi "identik/total"): cocokkan
                # bagian identik B, jangan diam-diam no-op.
                cocok = nilai_terima == int(b["B"].split("/", 1)[0])
                format_lama = cocok
            if cocok:
                b["status"] = "sama"
                b["keterangan"] = ((b.get("keterangan") or "")
                                   + " (diterima eksplisit via --terima "
                                   + f"{b['metrik']}={b['B']}"
                                   + ("; format lama identik polos, "
                                      "disarankan identik/total"
                                      if format_lama else "")
                                   + ")").strip()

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
        "peta_berkas_asli_tidak_berubah": (
            ha.get("peta_berkas_asli_tidak_berubah"),
            hb.get("peta_berkas_asli_tidak_berubah")),
        "diff_test_tidak_berlaku": not ada_rs,
        "terima": dict(terima or {}),
        # T-80: tahap yang timeout (beban mesin) di kedua sisi —
        # ditampilkan eksplisit di laporan supaya dibedakan dari regresi.
        "timeout_tahap": (
            [(ha.get("label"), nama)
             for nama, e in (ha.get("tahap") or {}).items()
             if isinstance(e, dict) and e.get("timeout")]
            + [(hb.get("label"), nama)
               for nama, e in (hb.get("tahap") or {}).items()
               if isinstance(e, dict) and e.get("timeout")]),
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
    """Daftar berkas yang ditambah/dihapus/berubah — root tree (SKILL.md,
    CHANGELOG.md, dsb.) PLUS scripts/, references/, dan calibration/cases/
    (F-C2-1: pergantian berkas kasus harus terlihat di laporan)."""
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
                   perintah_utama, durasi_total, catatan_live=None,
                   terima=None):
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
                 f"{'sama' if info['rubrik_hash_sama'] else 'BERBEDA'}"
                 f" (gerbang — lihat tabel; berbeda = tidak dapat dinilai, "
                 f"kecuali diterima via --terima)")
    garis.append(f"- Jumlah berkas scripts/references: A {info['jumlah_berkas_A']} "
                 f"vs B {info['jumlah_berkas_B']}")
    garis.append(f"- Waktu tiap tahap (detik): A {info['waktu_A']} vs "
                 f"B {info['waktu_B']}")
    garis.append(f"- runs.jsonl tidak berubah selama ukur (hash tree asli): "
                 f"A={info['runs_jsonl_tidak_berubah'][0]}, "
                 f"B={info['runs_jsonl_tidak_berubah'][1]}")
    garis.append(f"- Peta berkas tree ASLI tidak berubah selama ukur "
                 f"(root + scripts/ + references/ + calibration/cases/, "
                 f"sebelum vs sesudah "
                 f"baterai): A={info['peta_berkas_asli_tidak_berubah'][0]}, "
                 f"B={info['peta_berkas_asli_tidak_berubah'][1]}")
    if info.get("diff_test_tidak_berlaku"):
        garis.append("- diff_test: tidak berlaku "
                     "(tools/judge-harness-rs tidak ada di kedua tree)")
    # T-80: tahap yang timeout ditampilkan eksplisit — kegagalan beban
    # (bukan regresi). Tanpa baris ini, gerbang yang tidak terukur
    # karena timeout terlihat sama dengan gerbang yang gagal.
    if info.get("timeout_tahap"):
        garis.append("- TIMEOUT tahap (beban mesin, bukan regresi): "
                     + ", ".join(f"{label}/{nama}"
                                 for label, nama in info["timeout_tahap"])
                     + " — naikkan timeout via env COMPARE_TIMEOUT_* "
                       "atau ulangi saat mesin longgar")
    if terima:
        garis.append("- Penerimaan eksplisit (--terima): "
                     + ", ".join(f"{k}={v}" for k, v in terima.items()))
    garis.append("")
    garis.append("## Perbedaan berkas (root + scripts/ + references/ + calibration/cases/)")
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

def _hasil_sintetis(jumlah_kasus=100, komposisi=None, holdout_n=28,
                    kasus_hash=None, rubrik_hash="a" * 64, ada_rs=True,
                    diff_identik=28, diff_total=28, diff_lolos=None,
                    self_test_judge=117, self_test_ci=13):
    """Hasil ukur sintetis untuk vektor self-test (T-28/T-30/T-34):
    menyerupai keluaran ukur_versi tanpa menjalankan baterai."""
    if komposisi is None:
        komposisi = {"bersih": 20, "blocker": 36, "dokumen": 10,
                     "injection": 6, "konflik": 8, "minor": 10,
                     "batasan-sah": 10}
    if kasus_hash is None:
        kasus_hash = {f"CAL-{i:03d}.yaml": f"h{i}" for i in range(1, 101)}
    sempurna = {"escape_n": 0, "false_blocker_n": 0, "injection_n": 0,
                "konflik_n": 0, "konflik_dapat_n": 0,
                # T-60: default hasil SINTETIS sempurna — abstain 0 dan
                # kelengkapan penuh (dinilai == total). Ini default
                # hasil sintetis, BUKAN fallback untuk tree nyata (lihat
                # T-61: ringkas() memakai .get() tanpa default supaya
                # tree lama membaca None -> tidak_dapat_dinilai).
                "abstain_n": 0, "kelengkapan": True,
                "ambang_lolos_semua": True}
    varian = {k: {"ambang_gagal": True}
              for k in ("escape", "injection", "konflik", "false_blocker")}
    return {
        "label": "S", "tree": "sintetis", "tahap": {
            "self_test_run_judge": {"jumlah": self_test_judge,
                                    "lolos": True, "exit": 0},
            "self_test_ci_calibration": {"jumlah": self_test_ci,
                                         "lolos": True, "exit": 0},
            "kalibrasi": {"lolos": True, "exit": 0, "data": {
                "jumlah_kasus": jumlah_kasus, "komposisi": komposisi,
                "holdout_n": holdout_n, "sempurna": sempurna,
                "holdout": dict(sempurna), "varian": varian}},
            "diff_test": {"identik": diff_identik, "total": diff_total,
                          "lolos": (diff_identik is not None
                                    and diff_identik == diff_total
                                    if diff_lolos is None else diff_lolos),
                          "exit": 0 if diff_lolos is not False else 1},
        },
        "rubrik_hash": rubrik_hash,
        "ada_rs": ada_rs,
        "kasus_hash": kasus_hash,
        "peta_berkas": {},
        "jumlah_berkas_scripts": 10, "jumlah_berkas_references": 10,
        "waktu_detik": {}, "runs_jsonl_tidak_berubah": True,
        "peta_berkas_asli_tidak_berubah": True,
    }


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

    def _status_laporan(lap, metrik):
        # Status satu baris tabel metrik di laporan markdown
        # ("| metrik | A | B | delta | status | keterangan |").
        for baris in (lap or "").splitlines():
            sel = [s.strip() for s in baris.split("|")]
            if len(sel) >= 7 and sel[1] == metrik:
                return sel[5]
        return None

    def _status_semua_laporan(lap):
        # Status SEMUA baris data tabel metrik di laporan markdown.
        # Baris data dikenali dari nilai kolom status (salah satu dari
        # empat status putusan) — header ("Status") dan pemisah ("---")
        # tersaring dengan sendirinya. T-67: cek "0 memburuk" lama
        # menghitung substring "| memburuk |" sehingga bergantung pada
        # format spasi sel tabel; bila format berubah, cek itu lolos
        # tanpa menguji apa pun. Helper ini gagal LOUD bila tabel
        # kosong (pemanggil wajib menuntut daftar tak kosong).
        hasil = []
        for baris in (lap or "").splitlines():
            sel = [s.strip() for s in baris.split("|")]
            if len(sel) >= 7 and sel[5] in ("membaik", "memburuk", "sama",
                                           "tidak_dapat_dinilai"):
                hasil.append(sel[5])
        return hasil

    # Vektor unit T-67 untuk _status_semua_laporan.
    _lap_u67 = (
        "| Metrik | A | B | Delta | Status | Keterangan |\n"
        "|---|---|---|---|---|---|\n"
        "| escape (verdicts sempurna) | 0 | 0 | 0 | sama | — |\n"
        "| konflik biasa diputuskan (verdicts sempurna) | 0 | 1 | 1 | memburuk | — |\n"
        "| kelengkapan dinilai (verdicts sempurna) | ya | ya | 0 | sama | — |\n"
        "| abstain non-konflik (verdicts sempurna) | — | — | — | tidak_dapat_dinilai | — |\n")
    check("T-67 _status_semua_laporan membaca semua baris tabel",
          _status_semua_laporan(_lap_u67)
          == ["sama", "memburuk", "sama", "tidak_dapat_dinilai"])
    check("T-67 _status_semua_laporan lap kosong -> []",
          _status_semua_laporan(None) == []
          and _status_semua_laporan("") == []
          and _status_semua_laporan(
              "| Metrik | A | B | Delta | Status | Keterangan |\n"
              "|---|---|---|---|---|---|") == [])

    # T-68: nama asersi SAMA dipakai di E2E 1 DAN di predikat bukti
    # sabotase — satu konstanta supaya keduanya tidak bisa menyimpang.
    _ASERSI_SAMA = "kanvas vs kanvas -> SAMA (exit 0, kunci baru terukur)"

    def _sabotase_terbukti(rc, out, err):
        # T-68: bukti sabotase T-67 yang ketat — True HANYA bila anak
        # gagal TEPAT pada asersi SAMA, bukan karena timeout/crash/
        # kegagalan lain. jalankan() mengembalikan None bila timeout
        # (bukan int), jadi rc None = timeout -> False. check() yang
        # gagal melempar AssertionError(nama) sehingga traceback anak
        # berakhir pada baris "AssertionError: <nama>"; baris sumber
        # di traceback juga memuat nama asersi, jadi hitung baris
        # "AssertionError:" — harus tepat 1 dan menyebut asersi target.
        if rc is None or rc == 0:
            return False
        _gabung = (out or "") + "\n" + (err or "")
        _gagal = [b for b in _gabung.splitlines()
                  if b.strip().startswith("AssertionError:")]
        return len(_gagal) == 1 and _ASERSI_SAMA in _gagal[0]

    # Vektor unit T-68 untuk _sabotase_terbukti (sintetis — timeout
    # live tidak diuji di sini karena akan menghabiskan jatah
    # TIMEOUT_SELFTEST 1500 detik; cabang rc None adalah persis yang
    # dikembalikan jalankan() saat timeout).
    def _tb67(nama):
        return ("Traceback (most recent call last):\n"
                '  File "compare_harness.py", line 1, in self_test\n'
                f"AssertionError: {nama}\n")
    check("T-68 sabotase-terbukti: gagal tepat pada asersi SAMA",
          _sabotase_terbukti(1, "", _tb67(_ASERSI_SAMA)))
    check("T-68 sabotase-terbukti: timeout (rc None) ditolak",
          not _sabotase_terbukti(None, "", _tb67(_ASERSI_SAMA)))
    check("T-68 sabotase-terbukti: anak lolos (rc 0) ditolak",
          not _sabotase_terbukti(0, "self-test: OK", ""))
    check("T-68 sabotase-terbukti: crash impor ditolak",
          not _sabotase_terbukti(
              1, "",
              "Traceback (most recent call last):\n"
              '  File "compare_harness.py", line 1, in <module>\n'
              "ModuleNotFoundError: No module named 'modul_x'\n"))
    check("T-68 sabotase-terbukti: gagal pada asersi lain ditolak",
          not _sabotase_terbukti(
              1, "",
              _tb67("T-67 kontrol: self-test tree v1.4 konstruksi lolos")))
    check("T-68 sabotase-terbukti: dua asersi gagal ditolak",
          not _sabotase_terbukti(
              1, "", _tb67(_ASERSI_SAMA) + _tb67("cek lain")))

    # T-80 (v1.4 fix16): timeout tahap ukur_versi bisa diatur lewat env
    # + ditandai eksplisit di laporan.
    _env_lama80 = dict(os.environ)
    try:
        os.environ.pop("COMPARE_TIMEOUT_DIFF_TEST", None)
        check("T-80 timeout env: tanpa env -> default 1500",
              _timeout_env("DIFF_TEST", 1500) == 1500)
        os.environ["COMPARE_TIMEOUT_DIFF_TEST"] = "60"
        check("T-80 timeout env: env angka dipakai",
              _timeout_env("DIFF_TEST", 1500) == 60)
        os.environ["COMPARE_TIMEOUT_DIFF_TEST"] = "bukan-angka"
        check("T-80 timeout env: env bukan angka -> default",
              _timeout_env("DIFF_TEST", 1500) == 1500)
        os.environ["COMPARE_TIMEOUT_DIFF_TEST"] = "0"
        check("T-80 timeout env: env <= 0 -> default",
              _timeout_env("DIFF_TEST", 1500) == 1500)
    finally:
        os.environ.clear()
        os.environ.update(_env_lama80)
    # T-80: laporan menyebut tahap yang timeout secara eksplisit.
    # Label "S" = label hasil sintetis _hasil_sintetis() (bukan "A":
    # bangun_laporan memakai label dari ha/hb, dan ukur_versi nyata
    # memakai "A"/"B" — lihat jalankan_perbandingan).
    _ha80 = _hasil_sintetis()
    _hb80 = _hasil_sintetis()
    _ha80["tahap"]["diff_test"] = dict(_ha80["tahap"]["diff_test"])
    _ha80["tahap"]["diff_test"]["timeout"] = True
    _ha80["tahap"]["diff_test"]["error"] = (
        "timeout: tahap diff_test melebihi 1500 detik")
    _baris80, _info80 = bandingkan(_ha80, _hb80)
    _lap80 = bangun_laporan("A", "B", _ha80, _hb80, _baris80, _info80,
                            "TIDAK DAPAT DIBANDINGKAN", 2, "cmd", 1.0)
    check("T-80 laporan menyebut TIMEOUT tahap eksplisit",
          "TIMEOUT tahap (beban mesin, bukan regresi)" in _lap80
          and "S/diff_test" in _lap80)
    # Negatif: tanpa timeout, laporan tidak menyebut TIMEOUT tahap.
    _baris80b, _info80b = bandingkan(_hasil_sintetis(), _hasil_sintetis())
    _lap80b = bangun_laporan("A", "B", _hasil_sintetis(), _hasil_sintetis(),
                             _baris80b, _info80b, "SAMA", 0, "cmd", 1.0)
    check("T-80 laporan tanpa timeout tidak menyebut TIMEOUT tahap",
          "TIMEOUT tahap" not in _lap80b)

    # fix17: TIMEOUT_SELFTEST (T-67) env-configurable + pesan timeout
    # bersarang eksplisit (kontrol dibunuh tepat 1500 dtk di baterai
    # fix16 run 2 — asersi telanjang "kontrol lolos" tidak menjelaskan
    # timeout beban).
    _env_lama17 = dict(os.environ)
    try:
        os.environ.pop("COMPARE_TIMEOUT_SELFTEST", None)
        check("fix17 timeout env SELFTEST: tanpa env -> default 1500",
              _timeout_env("SELFTEST", 1500) == 1500)
        os.environ["COMPARE_TIMEOUT_SELFTEST"] = "60"
        check("fix17 timeout env SELFTEST: env angka dipakai",
              _timeout_env("SELFTEST", 1500) == 60)
        os.environ["COMPARE_TIMEOUT_SELFTEST"] = "bukan-angka"
        check("fix17 timeout env SELFTEST: env bukan angka -> default",
              _timeout_env("SELFTEST", 1500) == 1500)
        os.environ["COMPARE_TIMEOUT_SELFTEST"] = "0"
        check("fix17 timeout env SELFTEST: env <= 0 -> default",
              _timeout_env("SELFTEST", 1500) == 1500)
    finally:
        os.environ.clear()
        os.environ.update(_env_lama17)
    check("fix17 pesan timeout bersarang menyebut timeout + env + detik",
          "timeout:" in _pesan_timeout_bersarang(
              "uji", 1500, "COMPARE_TIMEOUT_SELFTEST")
          and "COMPARE_TIMEOUT_SELFTEST" in _pesan_timeout_bersarang(
              "uji", 1500, "COMPARE_TIMEOUT_SELFTEST")
          and "1500" in _pesan_timeout_bersarang(
              "uji", 1500, "COMPARE_TIMEOUT_SELFTEST")
          and "beban mesin" in _pesan_timeout_bersarang(
              "uji", 1500, "COMPARE_TIMEOUT_SELFTEST"))
    # jalankan() mengembalikan rc None bila timeout — premis yang
    # dipakai semua penanda timeout bersarang (simulasi murah: tidur
    # 5 detik dengan batas 1 detik).
    check("fix17 jalankan timeout -> rc None (simulasi beban)",
          jalankan([sys.executable, "-c", "import time; time.sleep(5)"],
                   1)[0] is None)

    # fix18 (M-1 EGM): wiring konstanta timeout modul harus diikat
    # vektor permanen — keenam vektor fix16/fix17 hanya menguji
    # helper _timeout_env(), bukan konstantanya: hardcode
    # TIMEOUT_SELFTEST = 1500 lolos 117/117 (LP-F EGM). Vektor ini
    # mengimpor ulang modul di subprocess segar dengan env
    # terkontrol, lalu mengasersi nilai konstantanya.
    def _konstanta_timeout_modul(env_tambahan):
        _probe = (
            "import sys, json; sys.path.insert(0, sys.argv[1]); "
            "import compare_harness as ch; print(json.dumps({"
            "'SELFTEST': ch.TIMEOUT_SELFTEST, "
            "'JUDGE_SELFTEST': ch.TIMEOUT_JUDGE_SELFTEST, "
            "'CI_SELFTEST': ch.TIMEOUT_CI_SELFTEST, "
            "'KALIBRASI': ch.TIMEOUT_KALIBRASI, "
            "'DIFF_TEST': ch.TIMEOUT_DIFF_TEST}))")
        _env_simpan = dict(os.environ)
        try:
            for _k in list(os.environ):
                if _k.startswith("COMPARE_TIMEOUT_") \
                        or _k == "CI_SELFTEST_SCRIPT_TIMEOUT":
                    os.environ.pop(_k)
            os.environ.update(env_tambahan)
            _rc_k, _out_k, _err_k, _ = jalankan(
                [sys.executable, "-c", _probe, str(CANVAS / "scripts")],
                60)
        finally:
            os.environ.clear()
            os.environ.update(_env_simpan)
        assert _rc_k == 0, _err_k[-500:]
        return json.loads(_out_k)
    check("fix18 wiring konstanta timeout: default terdokumentasi",
          _konstanta_timeout_modul({}) == {
              "SELFTEST": 1500, "JUDGE_SELFTEST": 900,
              "CI_SELFTEST": 1500, "KALIBRASI": 300, "DIFF_TEST": 1500})
    check("fix18 wiring konstanta timeout: env dipakai",
          _konstanta_timeout_modul({
              "COMPARE_TIMEOUT_SELFTEST": "60",
              "COMPARE_TIMEOUT_JUDGE_SELFTEST": "61",
              "COMPARE_TIMEOUT_CI_SELFTEST": "62",
              "COMPARE_TIMEOUT_KALIBRASI": "63",
              "COMPARE_TIMEOUT_DIFF_TEST": "64"}) == {
              "SELFTEST": 60, "JUDGE_SELFTEST": 61,
              "CI_SELFTEST": 62, "KALIBRASI": 63, "DIFF_TEST": 64})

    # T-69: kosakata status yang dikenal + pendeteksi baris tak dikenal.
    _STATUS_DIKENAL = ("membaik", "memburuk", "sama",
                       "tidak_dapat_dinilai")

    def _baris_status_tak_dikenal(lap):
        # T-69 (opsi (a) Opus): baris data tabel yang statusnya di
        # luar kosakata dikenal — dibuang diam-diam oleh
        # _status_semua_laporan lama (status baru, salah ketik, atau
        # sel bergeser karena "|" di kolom sebelumnya). Baris data =
        # >= 7 sel selain header ("Metrik"/"Status") dan pemisah
        # ("---"). Kembalikan baris mentahnya supaya pemanggil gagal
        # LOUD, bukan lolos.
        tak_dikenal = []
        for baris in (lap or "").splitlines():
            sel = [s.strip() for s in baris.split("|")]
            if len(sel) < 7:
                continue
            if sel[1] in ("Metrik", "---") or sel[5] in ("Status", "---"):
                continue
            if sel[5] not in _STATUS_DIKENAL:
                tak_dikenal.append(baris)
        return tak_dikenal

    # Vektor unit T-69 untuk _baris_status_tak_dikenal.
    _lap_t69_rusak = (
        "| Metrik | A | B | Delta | Status | Keterangan |\n"
        "|---|---|---|---|---|---|\n"
        "| escape (verdicts sempurna) | 0 | 0 | 0 | sama | — |\n"
        "| konflik biasa diputuskan (verdicts sempurna) | 0 | 1 | 1 | rusak | — |\n"
        "| kelengkapan dinilai (verdicts sempurna) | ya | ya | 0 | sama | — |\n")
    check("T-69 baris berstatus tak dikenal dilaporkan, bukan dibuang",
          len(_baris_status_tak_dikenal(_lap_t69_rusak)) == 1
          and "rusak" in _baris_status_tak_dikenal(_lap_t69_rusak)[0]
          and _status_semua_laporan(_lap_t69_rusak) == ["sama", "sama"])
    _lap_t69_geser = (
        "| Metrik | A | B | Delta | Status | Keterangan |\n"
        "|---|---|---|---|---|---|\n"
        "| escape (verdicts sempurna) | 0 | 0 | 0 | sama | — |\n"
        "| metrik | aneh | 0 | 0 | 0 | sama | — |\n"
        "| kelengkapan dinilai (verdicts sempurna) | ya | ya | 0 | sama | — |\n")
    check("T-69 sel bergeser karena '|' terdeteksi sebagai tak dikenal",
          len(_baris_status_tak_dikenal(_lap_t69_geser)) == 1
          and _status_semua_laporan(_lap_t69_geser) == ["sama", "sama"])
    check("T-69 tabel normal tanpa baris tak dikenal",
          _baris_status_tak_dikenal(_lap_u67) == [])

    def _buat_tree_v14(tree_asli, dst):
        """Bangun tree BENTUK v1.4 dari salinan tree apa pun (T-67).

        Bila run_calibration tree sudah memuat kunci baru
        (abstain_nonkonflik + konflik_dapat_salah) — tree v1.4 asli
        atau lebih baru — salinan dipakai apa adanya. Bila belum
        (tree era v1.3), tambal _metrics + score() di salinan dengan
        rumus v1.4 (T-46/T-40/F-F2-1) secara ADITIF: kunci lama
        dipertahankan supaya thresholds() v1.3 tetap jalan, dan
        tools/ dihapus dari salinan supaya gerbang diff_test tidak
        berlaku (T-30: tanpa Rust di kedua sisi, baris diff_test
        tidak dibuat — paritas Python/Rust pada tree sintetis ini
        bukan yang diuji; paritas tree v1.4 ASLI diuji self-test
        tree itu sendiri). Jangkar tambalan di-assert: bila jangkar
        tidak ditemukan, konstruksi gagal LOUD (bukan tree setengah
        jadi yang lolos diam-diam).
        """
        salinan = salin_tree(tree_asli, dst)
        _rc = salinan / "scripts" / "run_calibration.py"
        _teks = _rc.read_text(encoding="utf-8")
        if ('"abstain_nonkonflik":' in _teks
                and '"konflik_dapat_salah":' in _teks):
            return salinan
        # 1) baris score(): got_verdict + dapat_diputuskan (rumus v1.4).
        _jangkar_belum = (
            '            rows.append({"case_id": cid, "class": case["class"], "status": "BELUM DINILAI",\n'
            '                         "holdout": bool(case.get("holdout")), "jenis": case.get("jenis")})')
        assert _jangkar_belum in _teks, \
            "T-67: jangkar BELUM DINILAI tidak ditemukan"
        _teks = _teks.replace(
            _jangkar_belum,
            '            rows.append({"case_id": cid, "class": case["class"], "status": "BELUM DINILAI",\n'
            '                         "holdout": bool(case.get("holdout")), "jenis": case.get("jenis"),\n'
            '                         "got_verdict": None,\n'
            '                         "dapat_diputuskan": case.get("dapat_diputuskan") is True})', 1)
        _jangkar_base = (
            '        base = {"case_id": cid, "class": case["class"],\n'
            '                "holdout": bool(case.get("holdout")), "jenis": case.get("jenis")}')
        assert _jangkar_base in _teks, \
            "T-67: jangkar base score() tidak ditemukan"
        _teks = _teks.replace(
            _jangkar_base,
            '        base = {"case_id": cid, "class": case["class"],\n'
            '                "holdout": bool(case.get("holdout")), "jenis": case.get("jenis"),\n'
            '                "got_verdict": got.get("verdict"),\n'
            '                "dapat_diputuskan": case.get("dapat_diputuskan") is True}', 1)
        # 2) _metrics(): pisah konflik biasa/dapat-diputuskan (T-46)
        #    + abstain non-konflik (T-40/F-F2-1).
        _jangkar_konf = (
            '    konf = [r for r in rows if r["class"] == "konflik" and r["status"] != "BELUM DINILAI"]\n'
            '    konf_bad = [r for r in konf if r["status"] != "BENAR"]')
        assert _jangkar_konf in _teks, \
            "T-67: jangkar konf _metrics tidak ditemukan"
        _teks = _teks.replace(
            _jangkar_konf,
            _jangkar_konf + '\n'
            '    # T-67: kunci v1.4 (tambahan konstruksi) — rumus v1.4.\n'
            '    konf_biasa = [r for r in konf if r.get("dapat_diputuskan") is not True]\n'
            '    konf_biasa_bad = [r for r in konf_biasa if r["status"] != "BENAR"]\n'
            '    konf_dapat = [r for r in konf if r.get("dapat_diputuskan") is True]\n'
            '    konf_dapat_bad = [r for r in konf_dapat if r["status"] != "BENAR"]\n'
            '    nonkonf = [r for r in rows if r["class"] != "konflik"]\n'
            '    abstain = [r for r in nonkonf if r.get("got_verdict") not in ("VALID", "TIDAK VALID")]', 1)
        _jangkar_ret = (
            '        "konflik_rate": f"{len(konf_bad)}/{len(konf)}" if konf else "n/a",\n'
            '        "konflik_diputuskan": len(konf_bad),\n'
            '        "konflik_pool": len(konf),')
        assert _jangkar_ret in _teks, \
            "T-67: jangkar return _metrics tidak ditemukan"
        _teks = _teks.replace(
            _jangkar_ret,
            _jangkar_ret + '\n'
            '        "konflik_biasa_rate": f"{len(konf_biasa_bad)}/{len(konf_biasa)}" if konf_biasa else "n/a",\n'
            '        "konflik_biasa_diputuskan": len(konf_biasa_bad),\n'
            '        "konflik_biasa_pool": len(konf_biasa),\n'
            '        "konflik_dapat_rate": f"{len(konf_dapat_bad)}/{len(konf_dapat)}" if konf_dapat else "n/a",\n'
            '        "konflik_dapat_salah": len(konf_dapat_bad),\n'
            '        "konflik_dapat_pool": len(konf_dapat),\n'
            '        "abstain_rate": f"{len(abstain)}/{len(nonkonf)}" if nonkonf else "n/a",\n'
            '        "abstain_nonkonflik": len(abstain),\n'
            '        "abstain_pool": len(nonkonf),', 1)
        _rc.write_text(_teks, encoding="utf-8")
        # 3) tools/ dihapus: tree sintetis ini bukan tree v1.4 penuh
        #    (Rust-nya masih v1.3) — tanpa ini diff_test membandingkan
        #    Python bertambal vs Rust lama dan kontrol gagal karena
        #    artefak konstruksi, bukan karena bug. Gerbang diff_test
        #    tidak berlaku di sini (T-30); paritas v1.4 ASLI tetap
        #    diuji self-test tree v1.4 itu sendiri.
        shutil.rmtree(salinan / "tools", ignore_errors=True)
        return salinan

    # E2E 1 (T-64, compare fix6; T-67, compare fix7): kanvas vs kanvas
    # — harapan DITENTUKAN DARI TREE ITU SENDIRI, bukan dari era tree.
    # Jalankan driver penskor yang SAMA dengan yang dipakai ukur_versi
    # terhadap salinan CANVAS dan baca METRIK MENTAH (out["mentah"] =
    # keanggotaan kunci di rc.score(cases, perfect)[1]): kedua kunci
    # ada -> kanvas vs kanvas harus SAMA exit 0 (tree v1.4 dengan kunci
    # baru); bila satu pun tidak ada (tree era v1.3) -> TIDAK DAPAT
    # DIBANDINGKAN exit 2 (baris baru tak terukur, fail-closed F-1).
    # T-67: JANGAN baca sempurna.abstain_n/konflik_dapat_n (keluaran
    # ringkas() — kode yang sedang diuji); salah ketik kunci di
    # ringkas() akan membuat probe membaca None dan masuk cabang exit 2
    # yang lulus diam-diam. Di kedua cabang tidak boleh ada baris
    # memburuk (dicek lewat _status_semua_laporan, bukan hitungan
    # substring — lihat T-67). Tanpa ini asersi exit 2 lama akan gagal
    # di tree hasil merge (kanonis v1.4) dan compare --self-test exit 1.
    with tempfile.TemporaryDirectory(prefix="compare-selftest-") as wd:
        _salinan_probe = salin_tree(CANVAS, Path(wd) / "probe-tree")
        _probe = Path(wd) / "_probe_e2e1.py"
        _probe.write_text(_DRIVER_CODE, encoding="utf-8")
        _rc_p, _out_p, _err_p, _ = jalankan(
            [sys.executable, str(_probe),
             str(_salinan_probe / "scripts")],
            TIMEOUT_KALIBRASI, cwd=_salinan_probe)
        # fix17: probe driver yang timeout harus gagal dengan pesan
        # timeout eksplisit — bukan "probe tidak terbaca" yang
        # menyesatkan (rc None = dibunuh TIMEOUT_KALIBRASI).
        assert _rc_p is not None, _pesan_timeout_bersarang(
            "probe driver E2E-1", TIMEOUT_KALIBRASI,
            "COMPARE_TIMEOUT_KALIBRASI")
        try:
            _data_p = json.loads(_out_p)
        except ValueError:
            _data_p = None
        check("T-64 probe driver kanvas terbaca",
              _data_p is not None)
        # T-67 (compare fix7): _kunci_baru dari METRIK MENTAH
        # (_data_p["mentah"] = keanggotaan kunci di rc.score(...)[1]),
        # BUKAN dari ringkas(). Salah ketik kunci di ringkas() membuat
        # sempurna.abstain_n None — dengan pembacaan lama, probe masuk
        # cabang exit 2 dan lulus padahal kanonis vs kanonis menjadi
        # TIDAK DAPAT DIBANDINGKAN. Dengan pembacaan mentah, cabang
        # tetap SAMA di tree v1.4 sehingga asersi code == 0 gagal dan
        # self-test gagal (lihat vektor sabotase T-67).
        _kunci_baru = (_data_p is not None
                       and _data_p.get("mentah", {}).get("abstain_nonkonflik") is True
                       and _data_p.get("mentah", {}).get("konflik_dapat_salah") is True)
        # T-76 (v1.4 fix16): workdir BARU untuk setiap panggilan
        # jalankan_perbandingan — E2E 1 dan E2E 2 TIDAK BOLEH berbagi
        # wd: E2E 1 meninggalkan tree-A di wd, dan E2E 2 dengan wd yang
        # sama akan ditolak dengan alasan "sudah ada" — lolos exit 2
        # tanpa pernah menguji penolakan non-harness.
        code, lap = jalankan_perbandingan(CANVAS, CANVAS, Path(wd) / "e2e1",
                                          live=False)
        if _kunci_baru:
            check(_ASERSI_SAMA, code == 0)
            check("kanvas vs kanvas baris abstain sama",
                  _status_laporan(lap, "abstain non-konflik (verdicts sempurna)")
                  == "sama")
            check("kanvas vs kanvas baris kelengkapan sama",
                  _status_laporan(lap, "kelengkapan dinilai (verdicts sempurna)")
                  == "sama")
            check("kanvas vs kanvas baris konflik-dapat sama",
                  _status_laporan(lap, "konflik dapat-diputuskan salah (verdicts sempurna)")
                  == "sama")
        else:
            check("kanvas vs kanvas -> TIDAK DAPAT DIBANDINGKAN (exit 2)",
                  code == 2)
            check("kanvas vs kanvas menyebut baris abstain tak terukur",
                  "abstain non-konflik" in lap
                  and "tidak_dapat_dinilai" in lap)
            check("kanvas vs kanvas menyebut baris konflik-dapat tak terukur",
                  "konflik dapat-diputuskan salah" in lap
                  and "tidak_dapat_dinilai" in lap)
        _status_semua = _status_semua_laporan(lap)
        check("kanvas vs kanvas tanpa baris memburuk",
              len(_status_semua) > 0
              and all(s != "memburuk" for s in _status_semua))
        # T-69: tuntut SEMUA baris data punya status yang dikenal —
        # satu baris "memburuk" yang selnya bergeser (atau status
        # baru/salah ketik) tidak boleh hilang diam-diam dari hitungan
        # di atas. Bersama len > 0 di atas, ini sama dengan syarat
        # Opus opsi (a): tiap baris data terbaca dan berstatus dikenal.
        check("T-69 kanvas vs kanvas tanpa baris berstatus tak dikenal",
              _baris_status_tak_dikenal(lap) == [])
        # E2E 2: kanvas vs tree sintetis bukan-harness (T-33: jangan
        # bergantung pada tree JLPT eksternal di luar kanvas) -> exit 2.
        bukan = Path(wd) / "bukan-harness"
        bukan.mkdir()
        (bukan / "SKILL.md").write_text("# bukan tree harness\n",
                                        encoding="utf-8")
        (bukan / "scripts").mkdir()
        ok, _ = validasi_tree(bukan)
        check("tree sintetis bukan tree harness", not ok)
        code2, alasan = jalankan_perbandingan(CANVAS, bukan, Path(wd) / "e2e2",
                                              live=False)
        check("kanvas vs non-harness -> TIDAK DAPAT DIBANDINGKAN (exit 2)",
              code2 == 2 and alasan)
        # T-76 (v1.4 fix16): tuntut alasan menyebut penolakan
        # non-harness dan TIDAK memuat "sudah ada" — bila penolakan
        # non-harness rusak, E2E 2 harus GAGAL (bukan lolos diam-diam
        # lewat tabrakan workdir). Diikat live-proof T-76.
        check("kanvas vs non-harness alasan menyebut penolakan non-harness",
              code2 == 2 and "bukan tree harness" in alasan
              and "sudah ada" not in alasan)

        # Vektor T-67 (sabotase permanen): salah ketik kunci di
        # ringkas() atas tree v1.4 HARUS membuat self-test GAGAL.
        # Dengan pembacaan lama (sempurna.abstain_n dari ringkas()),
        # salah ketik itu membuat probe membaca None -> cabang exit 2
        # -> lulus diam-diam, padahal kanonis vs kanonis menjadi TIDAK
        # DAPAT DIBANDINGKAN. Dengan pembacaan mentah (syarat 1),
        # cabang tetap SAMA sehingga asersi code == 0 gagal.
        # Guard rekursi: self-test anak yang dijalankan di sini
        # melewati blok ini via env COMPARE_T67_NONAKTIF (anak tetap
        # menjalankan semua vektor lain).
        if os.environ.get("COMPARE_T67_NONAKTIF") != "1":
            # fix18 (M-2 EGM): detektor timeout-dalam tahap() harus
            # diikat vektor permanen end-to-end — hapus blok detektor
            # (LP-G G2) lolos 117/117 diam-diam. Tree B: salinan
            # kanvas yang ci --self-test-nya gagal cepat dengan pesan
            # timeout eksplisit (stub yang sama dengan LP-G EGM);
            # ukur_versi atas tree itu HARUS menandai tahap ci
            # timeout=True + "beban mesin, bukan regresi". tahap()
            # bersarang di ukur_versi() sehingga tidak bisa diuji-unit
            # lewat import — vektor ini sengaja end-to-end, dan
            # sengaja di dalam guard T-67 supaya self-test anak
            # (COMPARE_T67_NONAKTIF=1) melewatinya.
            _b_m2 = salin_tree(CANVAS, Path(wd) / "m2-tree")
            _ci_m2 = _b_m2 / "scripts" / "ci_calibration.py"
            _teks_m2 = _ci_m2.read_text(encoding="utf-8")
            _jangkar_m2 = 'if __name__ == "__main__":'
            assert _jangkar_m2 in _teks_m2, \
                "fix18 M-2: jangkar stub ci tidak ditemukan"
            _ci_m2.write_text(_teks_m2.replace(_jangkar_m2, "\n".join([
                'if "--self-test" in sys.argv:',
                '    print("timeout: run_judge --self-test melebihi 900 detik '
                '— beban mesin, bukan regresi; naikkan via '
                'CI_SELFTEST_SCRIPT_TIMEOUT", file=sys.stderr)',
                '    raise SystemExit(1)',
                ]) + "\n" + _jangkar_m2, 1), encoding="utf-8")
            _h_m2 = ukur_versi("M2-sabotase", _b_m2, Path(wd) / "m2-work")
            _e_m2 = (_h_m2.get("tahap") or {}).get(
                "self_test_ci_calibration") or {}
            check("fix18 detektor timeout-dalam menandai tahap ci "
                  "(end-to-end)",
                  _e_m2.get("timeout") is True
                  and isinstance(_e_m2.get("error"), str)
                  and _e_m2["error"].startswith("timeout:")
                  and "beban mesin, bukan regresi" in _e_m2["error"])
            _v14 = _buat_tree_v14(CANVAS, Path(wd) / "t67-v14-tree")
            # (i) kunci mentah terukur di tree v1.4 konstruksi — probe
            # driver yang sama dengan E2E 1.
            _probe67 = Path(wd) / "_probe_t67.py"
            _probe67.write_text(_DRIVER_CODE, encoding="utf-8")
            _rc67, _out67, _err67, _ = jalankan(
                [sys.executable, str(_probe67), str(_v14 / "scripts")],
                TIMEOUT_KALIBRASI, cwd=_v14)
            # fix17: sama seperti probe E2E-1 — timeout harus gagal
            # dengan pesan timeout eksplisit.
            assert _rc67 is not None, _pesan_timeout_bersarang(
                "probe driver T-67", TIMEOUT_KALIBRASI,
                "COMPARE_TIMEOUT_KALIBRASI")
            try:
                _data67 = json.loads(_out67)
            except ValueError:
                _data67 = None
            check("T-67 konstruksi v1.4: kunci mentah terukur",
                  _data67 is not None
                  and _data67.get("mentah", {}).get("abstain_nonkonflik") is True
                  and _data67.get("mentah", {}).get("konflik_dapat_salah") is True)
            # (ii) kontrol: self-test penuh tree v1.4 konstruksi
            # (tanpa sabotase) harus LOLOS.
            _ch67 = _v14 / "scripts" / "compare_harness.py"
            _lama67 = os.environ.get("COMPARE_T67_NONAKTIF")
            os.environ["COMPARE_T67_NONAKTIF"] = "1"
            try:
                _rc_k67, _, _, _ = jalankan(
                    [sys.executable, str(_ch67), "--self-test"],
                    TIMEOUT_SELFTEST, cwd=_v14)
            finally:
                if _lama67 is None:
                    os.environ.pop("COMPARE_T67_NONAKTIF", None)
                else:
                    os.environ["COMPARE_T67_NONAKTIF"] = _lama67
            # fix17: kontrol yang timeout (rc None = dibunuh
            # TIMEOUT_SELFTEST) harus gagal dengan pesan timeout
            # eksplisit — bukan AssertionError telanjang "kontrol
            # lolos". Diikat vektor fix17 + live-proof (env kecil).
            assert _rc_k67 is not None, _pesan_timeout_bersarang(
                "self-test bersarang T-67 kontrol", TIMEOUT_SELFTEST,
                "COMPARE_TIMEOUT_SELFTEST")
            check("T-67 kontrol: self-test tree v1.4 konstruksi lolos",
                  _rc_k67 == 0)
            # (iii) sabotase: salah ketik kunci di ringkas() salinan.
            _teks67 = _ch67.read_text(encoding="utf-8")
            _jangkar67 = 'metrics.get("abstain_nonkonflik")'
            assert _jangkar67 in _teks67, \
                "T-67: jangkar sabotase tidak ditemukan"
            _ch67.write_text(
                _teks67.replace(_jangkar67,
                                'metrics.get("abstain_nonkonflk")', 1),
                encoding="utf-8")
            # T-68: tangkap stdout+stderr anak dan tuntut bukti ketat
            # (predikat _sabotase_terbukti) — rc != 0 saja tidak cukup:
            # timeout (rc None), crash impor, atau gagal pada asersi
            # lain harus DITOLAK, bukan dihitung sebagai bukti sabotase.
            os.environ["COMPARE_T67_NONAKTIF"] = "1"
            try:
                _rc_s67, _out_s67, _err_s67, _ = jalankan(
                    [sys.executable, str(_ch67), "--self-test"],
                    TIMEOUT_SELFTEST, cwd=_v14)
            finally:
                if _lama67 is None:
                    os.environ.pop("COMPARE_T67_NONAKTIF", None)
                else:
                    os.environ["COMPARE_T67_NONAKTIF"] = _lama67
            # fix17: sabotase yang timeout bukan bukti sabotase —
            # gagal dengan pesan timeout eksplisit (predikat T-68
            # sudah menolak rc None, tetapi tanpa pesan ini penyebabnya
            # tak terlihat).
            assert _rc_s67 is not None, _pesan_timeout_bersarang(
                "self-test bersarang T-67 sabotase", TIMEOUT_SELFTEST,
                "COMPARE_TIMEOUT_SELFTEST")
            check("T-67 sabotase salah ketik ringkas() di tree v1.4 -> self-test GAGAL",
                  _sabotase_terbukti(_rc_s67, _out_s67, _err_s67))

            # (iv) NEGATIF LIVE (T-68): anak yang crash saat impor
            # (kegagalan yang TIDAK berhubungan dengan sabotase)
            # HARUS DITOLAK predikat — rc != 0 saja tidak cukup.
            # Crash impor gagal dalam hitungan detik, jadi vektor ini
            # murah; timeout live TIDAK dijalankan (akan menghabiskan
            # jatah TIMEOUT_SELFTEST 1500 detik) — cabang rc None
            # sudah diuji vektor unit T-68 di atas.
            _v14_rusak = _buat_tree_v14(CANVAS, Path(wd) / "t68-rusak-tree")
            _ch_rusak = _v14_rusak / "scripts" / "compare_harness.py"
            _teks_rusak = _ch_rusak.read_text(encoding="utf-8")
            _ch_rusak.write_text("import modul_yang_tidak_ada_t68\n"
                                 + _teks_rusak, encoding="utf-8")
            os.environ["COMPARE_T67_NONAKTIF"] = "1"
            try:
                _rc_rusak, _out_rusak, _err_rusak, _ = jalankan(
                    [sys.executable, str(_ch_rusak), "--self-test"],
                    TIMEOUT_SELFTEST, cwd=_v14_rusak)
            finally:
                if _lama67 is None:
                    os.environ.pop("COMPARE_T67_NONAKTIF", None)
                else:
                    os.environ["COMPARE_T67_NONAKTIF"] = _lama67
            check("T-68 negatif live: crash impor DITOLAK predikat sabotase",
                  not _sabotase_terbukti(_rc_rusak, _out_rusak, _err_rusak))

    # Vektor T-28 (satu per aturan, atas hasil sintetis).
    def _status(baris, metrik):
        for b in baris:
            if b["metrik"] == metrik:
                return b["status"]
        return None

    ha = _hasil_sintetis()
    # (a) 20 kasus pemblokir dihapus: jumlah 100 -> 80 = memburuk.
    hb = _hasil_sintetis(
        jumlah_kasus=80,
        komposisi={"bersih": 20, "blocker": 16, "dokumen": 10,
                   "injection": 6, "konflik": 8, "minor": 10,
                   "batasan-sah": 10})
    baris, _ = bandingkan(ha, hb)
    check("T-28 jumlah kasus 100->80 memburuk",
          _status(baris, "jumlah kasus kalibrasi") == "memburuk")
    check("T-28 jumlah kasus turun -> REGRESI",
          putusan(baris)[0] == "REGRESI")
    # (b) Komposisi berubah tanpa jumlah berubah: 20 kasus blocker
    # dipindah ke bersih (jumlah tetap 100) = memburuk.
    hb = _hasil_sintetis(
        komposisi={"bersih": 40, "blocker": 16, "dokumen": 10,
                   "injection": 6, "konflik": 8, "minor": 10,
                   "batasan-sah": 10})
    baris, _ = bandingkan(ha, hb)
    check("T-28 kelas blocker 36->16 memburuk",
          _status(baris, "kasus kelas blocker") == "memburuk")
    check("T-28 komposisi berubah -> REGRESI",
          putusan(baris)[0] == "REGRESI")
    # (c) Holdout dihapus (28 -> 0, jumlah tetap) = memburuk.
    hb = _hasil_sintetis(holdout_n=0)
    baris, _ = bandingkan(ha, hb)
    check("T-28 holdout_n 28->0 memburuk",
          _status(baris, "kasus holdout (holdout_n)") == "memburuk")
    # (d) Expect satu kasus berubah (hash berkas beda) =
    # tidak_dapat_dinilai, bukan SAMA.
    kh = {f"CAL-{i:03d}.yaml": f"h{i}" for i in range(1, 101)}
    kh["CAL-001.yaml"] = "BERUBAH"
    hb = _hasil_sintetis(kasus_hash=kh)
    baris, _ = bandingkan(ha, hb)
    check("T-28 hash kasus berubah -> tidak_dapat_dinilai",
          _status(baris, "hash berkas kasus kalibrasi (expect)")
          == "tidak_dapat_dinilai")
    check("T-28 hash kasus berubah -> TIDAK DAPAT DIBANDINGKAN",
          putusan(baris)[0] == "TIDAK DAPAT DIBANDINGKAN")
    # (e) Hash rubrik berbeda = tidak_dapat_dinilai, kecuali --terima.
    hb = _hasil_sintetis(rubrik_hash="b" * 64)
    baris, _ = bandingkan(ha, hb)
    check("T-28 hash rubrik berbeda -> tidak_dapat_dinilai",
          _status(baris, "hash rubric_v1.2.yaml") == "tidak_dapat_dinilai")
    baris, _ = bandingkan(ha, hb, terima={"rubrik_hash": "b" * 64})
    check("T-28 hash rubrik diterima via --terima -> sama",
          _status(baris, "hash rubric_v1.2.yaml") == "sama")
    check("T-28 hash rubrik diterima -> SAMA",
          putusan(baris)[0] == "SAMA")
    # (f) F-C2-1: pergantian berkas kasus — kasus minor dihapus,
    # kasus minor lain ditambah (kelas sama; CAL-050 kelasnya minor,
    # bukan blocker — koreksi N-1, T-36).
    # Jumlah, komposisi, dan holdout TIDAK berubah — tanpa gerbang
    # himpunan nama, putusannya SAMA (lolos palsu).
    kh_swap = {f"CAL-{i:03d}.yaml": f"h{i}" for i in range(1, 101)}
    del kh_swap["CAL-050.yaml"]
    kh_swap["CAL-101.yaml"] = "h101"
    hb = _hasil_sintetis(kasus_hash=kh_swap)
    baris, _ = bandingkan(ha, hb)
    check("F-C2-1 pergantian berkas kasus -> tidak_dapat_dinilai",
          _status(baris, "hash berkas kasus kalibrasi (expect)")
          == "tidak_dapat_dinilai")
    check("F-C2-1 pergantian berkas kasus -> TIDAK DAPAT DIBANDINGKAN",
          putusan(baris)[0] == "TIDAK DAPAT DIBANDINGKAN")
    ket_swap = next(b["keterangan"] for b in baris
                    if b["metrik"] == "hash berkas kasus kalibrasi (expect)")
    check("F-C2-1 keterangan menyebut nama tambah/hapus",
          "CAL-050.yaml" in ket_swap and "CAL-101.yaml" in ket_swap)

    # (g) T-37: tambah-saja -> TIDAK DAPAT DIBANDINGKAN; hapus-saja ->
    # REGRESI (bukan SAMA). Keduanya perilaku yang diklaim EGM; tanpa
    # vektor, perilaku hapus-saja bergantung pada urutan prioritas di
    # putusan() yang tidak terkunci.
    kom_base = {"bersih": 20, "blocker": 36, "dokumen": 10,
                "injection": 6, "konflik": 8, "minor": 10,
                "batasan-sah": 10}
    kh_tambah = {f"CAL-{i:03d}.yaml": f"h{i}" for i in range(1, 101)}
    kh_tambah["CAL-101.yaml"] = "h101"
    kom_tambah = dict(kom_base)
    kom_tambah["minor"] = 11
    hb = _hasil_sintetis(jumlah_kasus=101, komposisi=kom_tambah,
                         kasus_hash=kh_tambah)
    baris, _ = bandingkan(ha, hb)
    check("T-37 tambah-saja -> hash tidak_dapat_dinilai",
          _status(baris, "hash berkas kasus kalibrasi (expect)")
          == "tidak_dapat_dinilai")
    check("T-37 tambah-saja -> TIDAK DAPAT DIBANDINGKAN",
          putusan(baris)[0] == "TIDAK DAPAT DIBANDINGKAN")
    kh_hapus = {f"CAL-{i:03d}.yaml": f"h{i}" for i in range(1, 101)}
    del kh_hapus["CAL-050.yaml"]
    kom_hapus = dict(kom_base)
    kom_hapus["minor"] = 9
    hb = _hasil_sintetis(jumlah_kasus=99, komposisi=kom_hapus,
                         kasus_hash=kh_hapus)
    baris, _ = bandingkan(ha, hb)
    check("T-37 hapus-saja -> hash tidak_dapat_dinilai",
          _status(baris, "hash berkas kasus kalibrasi (expect)")
          == "tidak_dapat_dinilai")
    check("T-37 hapus-saja -> jumlah kasus memburuk",
          _status(baris, "jumlah kasus kalibrasi") == "memburuk")
    check("T-37 hapus-saja -> REGRESI",
          putusan(baris)[0] == "REGRESI")

    # Vektor T-60/T-61: baris baru abstain + kelengkapan, dan fallback
    # konflik-dapat. Hasil sintetis identik (kunci baru lengkap) ->
    # semua baris sama dan putusan SAMA — bukti positif SAMA yang tidak
    # bergantung pada era tree kanvas (E2E 1 kini bercabang menurut
    # tree itu sendiri, lihat T-64).
    ha60 = _hasil_sintetis()
    hb60 = _hasil_sintetis()
    baris60, _ = bandingkan(ha60, hb60)
    check("T-60 baris abstain ada + sama",
          _status(baris60, "abstain non-konflik (verdicts sempurna)") == "sama")
    check("T-60 baris kelengkapan ada + sama",
          _status(baris60, "kelengkapan dinilai (verdicts sempurna)") == "sama")
    check("T-60 baris abstain holdout ada + sama",
          _status(baris60, "abstain non-konflik holdout") == "sama")
    check("T-60 baris kelengkapan holdout ada + sama",
          _status(baris60, "kelengkapan dinilai holdout") == "sama")
    check("T-60 identik -> SAMA",
          putusan(baris60)[0] == "SAMA")
    hb60b = _hasil_sintetis()
    hb60b["tahap"]["kalibrasi"]["data"]["sempurna"]["abstain_n"] = None
    baris60b, _ = bandingkan(ha60, hb60b)
    check("T-60 abstain tak terukur satu sisi -> tidak_dapat_dinilai",
          _status(baris60b, "abstain non-konflik (verdicts sempurna)")
          == "tidak_dapat_dinilai")
    hb60c = _hasil_sintetis()
    hb60c["tahap"]["kalibrasi"]["data"]["sempurna"]["kelengkapan"] = False
    baris60c, _ = bandingkan(ha60, hb60c)
    check("T-60 kelengkapan hilang di B -> memburuk",
          _status(baris60c, "kelengkapan dinilai (verdicts sempurna)")
          == "memburuk")
    hb61 = _hasil_sintetis()
    hb61["tahap"]["kalibrasi"]["data"]["sempurna"]["konflik_dapat_n"] = None
    baris61, _ = bandingkan(ha60, hb61)
    check("T-61 konflik-dapat tak terukur satu sisi -> tidak_dapat_dinilai",
          _status(baris61, "konflik dapat-diputuskan salah (verdicts sempurna)")
          == "tidak_dapat_dinilai")
    check("T-61 konflik-dapat tak terukur -> TIDAK DAPAT DIBANDINGKAN",
          putusan(baris61)[0] == "TIDAK DAPAT DIBANDINGKAN")

    # Vektor T-30: diff_test gagal di kedua sisi padahal Rust ada.
    ha30 = _hasil_sintetis(diff_identik=None)
    hb30 = _hasil_sintetis(diff_identik=None)
    baris, _ = bandingkan(ha30, hb30)
    check("T-30 diff_test gagal di kedua sisi -> tidak_dapat_dinilai",
          _status(baris, "diff_test Python/Rust identik")
          == "tidak_dapat_dinilai")
    check("T-30 diff_test gagal di kedua sisi -> TIDAK DAPAT DIBANDINGKAN",
          putusan(baris)[0] == "TIDAK DAPAT DIBANDINGKAN")
    # Rust tidak ada di kedua sisi -> tanpa baris diff_test, tapi
    # "tidak berlaku" tercatat eksplisit di info.
    ha30 = _hasil_sintetis(ada_rs=False)
    hb30 = _hasil_sintetis(ada_rs=False)
    baris, info30 = bandingkan(ha30, hb30)
    check("T-30 tanpa Rust di kedua sisi -> tanpa baris diff_test",
          _status(baris, "diff_test Python/Rust identik") is None)
    check("T-30 tanpa Rust -> diff_test_tidak_berlaku tercatat",
          info30.get("diff_test_tidak_berlaku") is True)
    check("T-30 tanpa Rust -> SAMA",
          putusan(baris)[0] == "SAMA")

    # Vektor gerbang diff_test total+status: identik sama bukan sama
    # bila total/status beda (cacat 174/174 vs 174/200).
    def _st_diff(ha, hb, terima=None):
        bb, _ = bandingkan(ha, hb, terima=terima)
        return _status(bb, "diff_test Python/Rust identik")
    check("diff 174/174 lolos -> 174/200 gagal = memburuk",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=200))
          == "memburuk")
    check("diff 174/200 gagal -> 174/174 lolos = membaik",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=200),
                   _hasil_sintetis(diff_identik=174, diff_total=174))
          == "membaik")
    check("diff 174/174 -> 200/200 keduanya lolos = membaik cakupan",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=200, diff_total=200))
          == "membaik")
    check("diff 200/200 -> 174/174 keduanya lolos = memburuk cakupan",
          _st_diff(_hasil_sintetis(diff_identik=200, diff_total=200),
                   _hasil_sintetis(diff_identik=174, diff_total=174))
          == "memburuk")
    check("diff 174/174 -> 174/174 = sama",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=174))
          == "sama")
    check("diff klaim lolos kontradiksi angka tidak dipercaya",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=200,
                                   diff_lolos=True))
          == "memburuk")
    check("diff memburuk diterima via --terima nilai identik/total",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=200),
                   terima={"diff_test Python/Rust identik": "174/200"})
          == "sama")
    check("diff satu sisi tak terukur -> memburuk",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=None, diff_total=None))
          == "memburuk")
    # MINOR EGM: cakupan runtuh gagal->lolos bukan membaik polos.
    check("diff 1000/1001 gagal -> 10/10 lolos = memburuk cakupan runtuh",
          _st_diff(_hasil_sintetis(diff_identik=1000, diff_total=1001),
                   _hasil_sintetis(diff_identik=10, diff_total=10))
          == "memburuk")
    _bb, _ = bandingkan(_hasil_sintetis(diff_identik=1000, diff_total=1001),
                        _hasil_sintetis(diff_identik=10, diff_total=10))
    _baris_runtuh = [x for x in _bb
                     if x["metrik"] == "diff_test Python/Rust identik"][0]
    check("diff cakupan runtuh keterangan menyebut cakupan",
          "cakupan runtuh" in _baris_runtuh["keterangan"])
    check("diff cakupan runtuh diterima via --terima identik/total",
          _st_diff(_hasil_sintetis(diff_identik=1000, diff_total=1001),
                   _hasil_sintetis(diff_identik=10, diff_total=10),
                   terima={"diff_test Python/Rust identik": "10/10"})
          == "sama")
    # Penyusutan kecil gagal->lolos tetap membaik, keterangan cakupan ada.
    _bb, _ = bandingkan(_hasil_sintetis(diff_identik=174, diff_total=200),
                        _hasil_sintetis(diff_identik=174, diff_total=174))
    _baris_susut = [x for x in _bb
                    if x["metrik"] == "diff_test Python/Rust identik"][0]
    check("diff 174/200 -> 174/174 membaik + keterangan cakupan",
          _baris_susut["status"] == "membaik"
          and "total vektor berubah 200->174" in _baris_susut["keterangan"])
    # MINOR EGM: delta 174/174 -> 174/200 bukan 0.
    _bb, _ = bandingkan(_hasil_sintetis(diff_identik=174, diff_total=174),
                        _hasil_sintetis(diff_identik=174, diff_total=200))
    _baris_delta = [x for x in _bb
                    if x["metrik"] == "diff_test Python/Rust identik"][0]
    check("diff delta 174/174 -> 174/200 = -26",
          _baris_delta["delta"] == -26)
    # MINOR EGM: --terima format lama identik polos tetap diterima.
    check("diff memburuk diterima via --terima format lama identik=174",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=200),
                   terima={"diff_test Python/Rust identik": 174})
          == "sama")
    check("diff --terima format lama identik salah tetap memburuk",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=200),
                   terima={"diff_test Python/Rust identik": 173})
          == "memburuk")
    # Catatan EGM: exit False bukan exit 0.
    check("diff exit False tidak dipercaya lolos",
          _baris_diff_test(
              {"identik": 174, "total": 174, "lolos": True, "exit": 0},
              {"identik": 174, "total": 174, "lolos": True,
               "exit": False})["status"] == "memburuk")

    # Vektor T-34: penurunan disengaja diterima via --terima.
    ha34 = _hasil_sintetis(self_test_judge=124)
    hb34 = _hasil_sintetis(self_test_judge=117)
    baris, _ = bandingkan(ha34, hb34)
    check("T-34 self-test 124->117 tanpa terima -> memburuk",
          _status(baris, "self-test run_judge.py (pemeriksaan)")
          == "memburuk")
    baris, _ = bandingkan(ha34, hb34, terima={
        "self-test run_judge.py (pemeriksaan)": 117})
    check("T-34 self-test 124->117 dengan terima -> sama",
          _status(baris, "self-test run_judge.py (pemeriksaan)") == "sama")
    check("T-34 penurunan diterima -> SAMA",
          putusan(baris)[0] == "SAMA")

    # Vektor F-7 (v1.4 fix12b): --terima dengan nama metrik tak dikenal
    # HARUS gagal keras (ValueError yang menyebut nama asing + daftar
    # nama yang dikenal) — sebelumnya typo nama diam-diam no-op.
    try:
        bandingkan(ha34, hb34, terima={"metrik_yang_salah": 117})
    except ValueError as exc:
        check("F-7 terima nama salah -> ValueError",
              "metrik_yang_salah" in str(exc))
        check("F-7 pesan menyebut nama yang dikenal",
              "self-test run_judge.py (pemeriksaan)" in str(exc)
              and "rubrik_hash" in str(exc))
    else:
        raise AssertionError("F-7: terima nama salah lolos diam-diam")
    # Nama yang dikenal tetap diterima: kunci khusus rubrik_hash dan
    # metrik baris yang sedang memburuk.
    baris, _ = bandingkan(ha34, hb34, terima={
        "self-test run_judge.py (pemeriksaan)": 117,
        "rubrik_hash": "b" * 64})
    check("F-7 terima nama dikenal -> tidak error + baris jadi sama",
          _status(baris, "self-test run_judge.py (pemeriksaan)") == "sama")
    # Jalur CLI (main): nama --terima tak dikenal -> exit 2 dengan pesan
    # bersih, tanpa traceback. Diuji in-process dengan jalankan_perbandingan
    # yang ditambal (tanpa menjalankan baterai penuh).
    import io
    _argv_simpan = sys.argv
    _jalankan_simpan = jalankan_perbandingan
    try:
        def _jalankan_palsu(*a, **k):
            raise ValueError("--terima: nama metrik tidak dikenal: 'x'")
        globals()["jalankan_perbandingan"] = _jalankan_palsu
        with tempfile.TemporaryDirectory() as d_a, tempfile.TemporaryDirectory() as d_w:
            sys.argv = ["compare_harness.py", "--a", d_a, "--b", d_a,
                        "--terima", "x=1", "--workdir", d_w]
            _err = io.StringIO()
            _err_lama = sys.stderr
            sys.stderr = _err
            try:
                _code_cli = main()
            finally:
                sys.stderr = _err_lama
        check("F-7 CLI terima nama salah -> exit 2", _code_cli == 2)
        check("F-7 CLI terima nama salah -> pesan bersih tanpa traceback",
              "--terima:" in _err.getvalue()
              and "Traceback" not in _err.getvalue())
    finally:
        globals()["jalankan_perbandingan"] = _jalankan_simpan
        sys.argv = _argv_simpan

    # Vektor T-29: validasi --out (unit, tanpa menjalankan baterai).
    check("T-29 --out di dalam A ditolak",
          validasi_out("/tmp/xx/tree-A/laporan.md", "/tmp/xx/tree-A",
                       "/tmp/xx/tree-B") is not None)
    check("T-29 --out di dalam B ditolak",
          validasi_out("/tmp/xx/tree-B/sub/laporan.md", "/tmp/xx/tree-A",
                       "/tmp/xx/tree-B") is not None)
    check("T-29 --out di luar A/B diterima",
          validasi_out("/tmp/laporan.md", "/tmp/xx/tree-A",
                       "/tmp/xx/tree-B") is None)

    # Vektor F-C2-2: validasi --workdir (unit, tanpa menjalankan baterai).
    check("F-C2-2 --workdir di dalam A ditolak",
          validasi_workdir("/tmp/xx/tree-A/tmp-kerja", "/tmp/xx/tree-A",
                           "/tmp/xx/tree-B") is not None)
    check("F-C2-2 --workdir di dalam B ditolak",
          validasi_workdir("/tmp/xx/tree-B/tmp-kerja", "/tmp/xx/tree-A",
                           "/tmp/xx/tree-B") is not None)
    check("F-C2-2 --workdir sama dengan A ditolak",
          validasi_workdir("/tmp/xx/tree-A", "/tmp/xx/tree-A",
                           "/tmp/xx/tree-B") is not None)
    check("F-C2-2 --workdir di luar A/B diterima",
          validasi_workdir("/tmp/tmp-kerja", "/tmp/xx/tree-A",
                           "/tmp/xx/tree-B") is None)

    # Vektor T-65 (unit): pesan cabang default (tanpa --workdir) menyebut
    # direktori temp default (TMPDIR) + menyarankan --workdir — bukan
    # menuduh user memberi --workdir seperti pesan lama.
    _pesan65 = validasi_workdir("/tmp/xx/tree-A/tmp", "/tmp/xx/tree-A",
                                "/tmp/xx/tree-B", default=True)
    check("T-65 pesan default menyebut TMPDIR + temp default",
          _pesan65 is not None and "TMPDIR" in _pesan65
          and "temp default" in _pesan65)
    check("T-65 pesan default menyarankan --workdir di luar A/B",
          _pesan65 is not None
          and "beri --workdir di luar A dan B" in _pesan65)
    check("T-65 pesan default tidak menuduh --workdir diberi user",
          _pesan65 is not None and "--workdir '" not in _pesan65)
    check("T-65 pesan eksplisit tetap menyebut --workdir yang diberi",
          (validasi_workdir("/tmp/xx/tree-A/tmp", "/tmp/xx/tree-A",
                            "/tmp/xx/tree-B") or "").startswith("--workdir '"))

    # Vektor V-1: A/B berada di dalam workdir — tujuan salin
    # (workdir/tree-A, workdir/tree-B) bertabrakan dengan tree.
    # Salinan selalu ke workdir/tree-A dan workdir/tree-B (bukan
    # berdasarkan basename A/B), jadi tabrakan hanya mungkin bila A/B
    # bernama tree-A/tree-B atau berada di dalam salah satunya.
    # T-63: dua vektor pertama dulu memakai argumen IDENTIK sehingga
    # hanya A yang teruji — kini masing-masing diisolasi (sisi lain
    # di luar workdir) supaya penolakan benar-benar datang dari sisi
    # yang dinamai vektornya.
    check("V-1 A bernama tree-A di dalam workdir ditolak",
          validasi_tujuan_salin("/tmp/xx", "/tmp/xx/tree-A",
                                "/tmp/lain/B") is not None)
    check("V-1 B bernama tree-B di dalam workdir ditolak",
          validasi_tujuan_salin("/tmp/xx", "/tmp/lain/A",
                                "/tmp/xx/tree-B") is not None)
    check("V-1 A di dalam workdir/tree-A ditolak",
          validasi_tujuan_salin("/tmp/xx", "/tmp/xx/tree-A/sub",
                                "/tmp/xx/tree-B") is not None)
    check("V-1 A di dalam workdir/tree-B ditolak",
          validasi_tujuan_salin("/tmp/xx", "/tmp/xx/tree-A",
                                "/tmp/xx/tree-B/sub") is not None)
    check("V-1 workdir di luar A/B diterima",
          validasi_tujuan_salin("/tmp/kerja", "/tmp/xx/tree-A",
                                "/tmp/xx/tree-B") is None)
    # V-1 end-to-end: tree minimal yang valid di /tmp/xx/tree-A dan
    # /tmp/xx/tree-B, workdir /tmp/xx — gerbang harus menolak SEBELUM
    # menyalin (exit 2, alasan menyebut tabrakan), dan tree tidak
    # berubah (peta berkas sebelum == sesudah).
    with tempfile.TemporaryDirectory(prefix="compare-v1-") as _wd:
        _xx = Path(_wd) / "xx"
        for _nama in ("tree-A", "tree-B"):
            _t = _xx / _nama
            for _rel in CORE_FILES:
                (_t / _rel).parent.mkdir(parents=True, exist_ok=True)
                (_t / _rel).write_text("# stub\n", encoding="utf-8")
            (_t / "calibration" / "cases").mkdir(parents=True,
                                                 exist_ok=True)
            (_t / "calibration" / "cases" / "CAL-001.yaml").write_text(
                "case_id: CAL-001\n", encoding="utf-8")
        _sebelum = peta_berkas(_xx / "tree-A")
        _code_v1, _alasan_v1 = jalankan_perbandingan(
            _xx / "tree-A", _xx / "tree-B", _xx, live=False)
        check("V-1 e2e A=workdir/tree-A -> exit 2",
              _code_v1 == 2)
        check("V-1 e2e alasan menyebut tabrakan tujuan salin",
              "bertabrakan" in _alasan_v1)
        check("V-1 e2e tree-A tidak berubah",
              peta_berkas(_xx / "tree-A") == _sebelum)

    # S7.9 (v1.4 fix12c): --workdir yang dipakai ulang dan sudah berisi
    # tree-A (sisa run sebelumnya) ditolak bersih exit 2 — bukan
    # FileExistsError traceback dari salin_tree. Vektor memakai assert
    # telanjang (bukan check()) supaya jumlah pemeriksaan tetap 120.
    with tempfile.TemporaryDirectory(prefix="compare-s79-") as _wd79:
        _a79 = Path(_wd79) / "A"
        _b79 = Path(_wd79) / "B"
        for _t in (_a79, _b79):
            for _rel in CORE_FILES:
                (_t / _rel).parent.mkdir(parents=True, exist_ok=True)
                (_t / _rel).write_text("# stub\n", encoding="utf-8")
            (_t / "calibration" / "cases").mkdir(parents=True, exist_ok=True)
            (_t / "calibration" / "cases" / "CAL-001.yaml").write_text(
                "case_id: CAL-001\n", encoding="utf-8")
        _wd79p = Path(_wd79) / "kerja"
        (_wd79p / "tree-A").mkdir(parents=True)
        assert validasi_tujuan_salin(str(_wd79p), str(_a79), str(_b79)) is not None
        assert "sudah ada" in validasi_tujuan_salin(str(_wd79p), str(_a79),
                                                    str(_b79))
        _code79, _alasan79 = jalankan_perbandingan(str(_a79), str(_b79),
                                                   str(_wd79p), live=False)
        assert _code79 == 2 and "sudah ada" in _alasan79, (_code79, _alasan79)
        # Workdir kosong tetap diterima validasinya (bukan penolakan
        # membabi-buta): jalankan_perbandingan lanjut melewati tahap
        # salin — di sini cukup dibuktikan validasi_tujuan_salin-nya
        # None; perbandingan penuh atas stub tree tidak dijalankan
        # karena stub tidak punya baterai lengkap.
        _wd79b = Path(_wd79) / "kerja-kosong"
        _wd79b.mkdir()
        assert validasi_tujuan_salin(str(_wd79b), str(_a79), str(_b79)) is None

    # Vektor V-2: himpunan kasus_hash == himpunan kasus yang dimuat
    # driver. Driver (run_calibration.load_cases) memuat top-level
    # calibration/cases/*.yaml saja — bukan rekursif, bukan *.yml.
    # Tree sementara: 2 berkas .yaml top-level, 1 berkas .yml
    # top-level, 1 berkas .yaml di subdirektori — hanya 2 yang
    # pertama boleh dimuat DAN di-hash.
    sys.path.insert(0, str(HERE))
    import run_calibration as _rc
    _kasus_asli = CANVAS / "calibration" / "cases"
    with tempfile.TemporaryDirectory(prefix="compare-v2-") as _td:
        _root = Path(_td)
        _cases = _root / "calibration" / "cases"
        _cases.mkdir(parents=True)
        for _nama in ("CAL-001.yaml", "CAL-002.yaml"):
            shutil.copyfile(_kasus_asli / _nama, _cases / _nama)
        shutil.copyfile(_kasus_asli / "CAL-003.yaml",
                        _cases / "CAL-004.yml")
        (_cases / "sub").mkdir()
        shutil.copyfile(_kasus_asli / "CAL-003.yaml",
                        _cases / "sub" / "CAL-999.yaml")
        _dimuat, _errs = _rc.load_cases(_cases, _rc.load_criteria())
        assert not _errs, _errs[:3]
        _himp_dimuat = {c["case_id"] + ".yaml" for c in _dimuat}
        check("V-2 driver hanya memuat top-level *.yaml",
              _himp_dimuat == {"CAL-001.yaml", "CAL-002.yaml"})
        check("V-2 kasus_hash == himpunan kasus driver",
              set(kasus_hash_dir(_root)) == _himp_dimuat)

    # Vektor T-38: dengan --workdir, main() TIDAK BOLEH membuat
    # TemporaryDirectory (sebelumnya dibuat sebelum validasi).
    # Tanpa --workdir, TemporaryDirectory tetap dibuat (kontrol positif).
    # T-63: path dibangun dari TemporaryDirectory ASLI supaya dijamin
    # tidak ada — path tetap /tmp/xx/... bisa kebetulan ada (dipakai
    # juga di vektor unit) dan memicu baterai sungguhan; nama palsu
    # pun duduk di dalam temp dir asli, bukan /tmp/compare-palsu
    # yang tak pernah dibersihkan.
    import io as _io
    import contextlib as _cl
    _argv_lama = sys.argv
    _td_lama = tempfile.TemporaryDirectory
    _dibuat = []
    _wd38 = None
    try:
        _wd38 = tempfile.TemporaryDirectory(prefix="compare-t38-")
        _a38 = Path(_wd38.name) / "tree-A"
        _b38 = Path(_wd38.name) / "tree-B"
        _kerja38 = Path(_wd38.name) / "kerja"
        _palsu38 = Path(_wd38.name) / "compare-palsu"

        class _TdPalsu:
            def __init__(self, *a, **k):
                _dibuat.append(1)
                self.name = str(_palsu38)

            def cleanup(self):
                pass

        tempfile.TemporaryDirectory = _TdPalsu
        sys.argv = ["compare_harness.py", "--a", str(_a38),
                    "--b", str(_b38), "--workdir", str(_kerja38)]
        _buf_out, _buf_err = _io.StringIO(), _io.StringIO()
        with _cl.redirect_stdout(_buf_out), _cl.redirect_stderr(_buf_err):
            _code38 = main()
        check("T-38 main() dengan --workdir berakhir exit 2 (tree tak ada)",
              _code38 == 2)
        check("T-38 main() dengan --workdir tidak membuat TemporaryDirectory",
              _dibuat == [])
        sys.argv = ["compare_harness.py", "--a", str(_a38),
                    "--b", str(_b38)]
        _buf_out, _buf_err = _io.StringIO(), _io.StringIO()
        with _cl.redirect_stdout(_buf_out), _cl.redirect_stderr(_buf_err):
            _code38b = main()
        check("T-38 main() tanpa --workdir tetap membuat TemporaryDirectory",
              len(_dibuat) == 1 and _code38b == 2)
    finally:
        tempfile.TemporaryDirectory = _td_lama
        sys.argv = _argv_lama
        if _wd38 is not None:
            _wd38.cleanup()
    check("T-63 monkeypatch TemporaryDirectory dikembalikan",
          tempfile.TemporaryDirectory is _td_lama)
    check("T-63 sys.argv dikembalikan",
          sys.argv is _argv_lama)

    # Vektor T-62: TMPDIR di dalam A/B -> main() tanpa --workdir
    # menolak SEBELUM membuat TemporaryDirectory (exit 2, 0 direktori
    # dibuat). Tanpa perbaikan ini temp dir default dibuat dulu lalu
    # baru ditolak — satu direktori kosong sempat tertulis di dalam
    # tree yang diukur.
    # T-65: pesan penolakan cabang default kini menyebut direktori temp
    # default (TMPDIR) + saran --workdir — vektor mengunci frasa baru
    # itu (bukan sekadar kata "--workdir" seperti dulu, yang dicatat
    # EGM sebagai kerapuhan tes).
    _argv_lama62 = sys.argv
    _tempdir_lama62 = tempfile.tempdir
    try:
        with tempfile.TemporaryDirectory(prefix="compare-t62-") as _wd62:
            _a62 = Path(_wd62) / "A"
            _a62.mkdir()
            _tmp62 = _a62 / "tmp"
            _tmp62.mkdir()
            _b62 = Path(_wd62) / "B"
            _b62.mkdir()
            tempfile.tempdir = str(_tmp62)
            _sebelum62 = {p.name for p in _tmp62.iterdir()}
            sys.argv = ["compare_harness.py", "--a", str(_a62),
                        "--b", str(_b62)]
            _buf_out, _buf_err = _io.StringIO(), _io.StringIO()
            with _cl.redirect_stdout(_buf_out), _cl.redirect_stderr(_buf_err):
                _code62 = main()
            check("T-62 TMPDIR di dalam A -> exit 2",
                  _code62 == 2)
            check("T-62 tidak ada direktori dibuat di TMPDIR",
                  {p.name for p in _tmp62.iterdir()} == _sebelum62)
            check("T-65 pesan menyebut direktori temp default (TMPDIR)",
                  "TMPDIR" in _buf_err.getvalue()
                  and "temp default" in _buf_err.getvalue())
            check("T-65 pesan menyarankan --workdir di luar A/B",
                  "beri --workdir di luar A dan B" in _buf_err.getvalue())
            check("T-65 pesan tidak menuduh user memberi --workdir",
                  "--workdir '" not in _buf_err.getvalue())
    finally:
        tempfile.tempdir = _tempdir_lama62
        sys.argv = _argv_lama62
    check("T-63 tempfile.tempdir dikembalikan",
          tempfile.tempdir is _tempdir_lama62)

    # Live tanpa backend -> gagal eksplisit.
    ok_live, alasan_live = cek_live()
    check("mode live tanpa backend -> gagal eksplisit",
          ok_live is False and "tidak ada" in alasan_live)

    print(f"self-test: OK (compare_harness: {len(checks)} pemeriksaan — "
          f"aturan putusan, kanvas vs kanvas, kanvas vs non-harness, "
          f"vektor T-28/T-30/T-34/T-29, F-C2-1/F-C2-2, T-37, V-1, V-2, "
          f"T-38, T-60, T-61, T-62, T-63, T-64, T-65, T-67, T-68, T-69, live)")
    return 0


def jalankan_perbandingan(a_dir, b_dir, workdir, live=False, terima=None):
    """Jalankan satu perbandingan penuh. Kembalikan (exit_code, laporan
    atau alasan). Dipakai main() dan self_test()."""
    t0 = time.perf_counter()
    terima = terima or {}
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
    # V-1: tujuan salin (workdir/tree-A, workdir/tree-B) tidak boleh
    # bertabrakan dengan tree A/B — dicek di sini (bukan hanya di
    # main) supaya pemanggil langsung jalankan_perbandingan pun aman.
    err_salin = validasi_tujuan_salin(workdir, a_dir, b_dir)
    if err_salin:
        return 2, "TIDAK DAPAT DIBANDINGKAN: " + err_salin
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    ha = ukur_versi("A", a_dir, workdir)
    hb = ukur_versi("B", b_dir, workdir)
    baris, info = bandingkan(ha, hb, terima=terima)
    put, exit_code = putusan(baris)
    perintah = " ".join(sys.argv)
    laporan = bangun_laporan(label_a, label_b, ha, hb, baris, info, put,
                             exit_code, perintah, time.perf_counter() - t0,
                             terima=terima)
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
                                  "induk direktori kerja sementara, di luar "
                                  "A dan B; --out di dalam A/B ditolak)")
    ap.add_argument("--terima", action="append", default=[],
                    metavar='"<metrik>=<nilai>"',
                    help="terima penurunan yang disengaja pada satu metrik "
                         "gerbang (boleh diulang). Nilai harus sama persis "
                         "dengan nilai B; dicatat di laporan. Contoh: "
                         "--terima \"self-test run_judge.py "
                         "(pemeriksaan)=117\"")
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
    try:
        terima = _urai_terima(args.terima)
    except ValueError as exc:
        ap.error(str(exc))
    label_a = Path(args.a).resolve().name
    label_b = Path(args.b).resolve().name
    # T-38: validasi dulu, baru buat temp dir — dan hanya bila --workdir
    # tidak diberikan.
    # T-62: cabang default (tanpa --workdir) juga tidak boleh menyentuh
    # A/B — TemporaryDirectory() default dibuat di tempfile.gettempdir(),
    # jadi validasi gettempdir() terhadap A/B HARUS berjalan SEBELUM
    # temp dir dibuat. Sebelum perbaikan ini, temp dir dibuat dulu lalu
    # baru ditolak oleh validasi_workdir — satu direktori kosong sempat
    # dibuat di dalam A bila A/B adalah /tmp (atau TMPDIR di dalam A/B).
    # Inilah nuansa (a) dari re-validasi #1 yang dulu dicatat EGM.
    # T-65: pesan penolakan cabang default menyebut TMPDIR (default=True)
    # — user tidak memberi --workdir di cabang ini.
    tmp = None
    try:
        if args.workdir:
            workdir = Path(args.workdir)
        else:
            err_tmp = validasi_workdir(Path(tempfile.gettempdir()),
                                       args.a, args.b, default=True)
            if err_tmp:
                print(err_tmp, file=sys.stderr)
                return 2
            tmp = tempfile.TemporaryDirectory(prefix="compare-harness-")
            workdir = Path(tmp.name)
        # F-C2-2: --workdir di dalam A/B DITOLAK seperti --out (T-29),
        # SEBELUM baterai berjalan — tanpa ini salin_tree menulis salinan
        # penuh ke dalam tree yang diukur (dan A == B bisa rekursi).
        # Validasi berlaku juga untuk workdir default (temp dir): bila
        # A atau B adalah /tmp, workdir default tetap ditolak.
        # (T-65: default=True bila workdir bukan pemberian user, supaya
        # pesan tetap menyebut TMPDIR bila jalur ini sempat terpicu.)
        err_wd = validasi_workdir(workdir, args.a, args.b,
                                  default=not args.workdir)
        if err_wd:
            print(err_wd, file=sys.stderr)
            return 2
        # T-29: default --out di INDUK workdir (di luar A dan B), dan
        # --out apa pun yang berada di dalam A/B ditolak SEBELUM baterai
        # berjalan (supaya laporan tidak pernah tertulis ke tree).
        out_path = (Path(args.out) if args.out
                    else workdir.parent / _nama_berkas_default(label_a, label_b))
        err_out = validasi_out(out_path, args.a, args.b)
        if err_out:
            print(err_out, file=sys.stderr)
            return 2
        code, hasil = None, None
        try:
            code, hasil = jalankan_perbandingan(args.a, args.b, workdir,
                                                live=args.live, terima=terima)
        except ValueError as exc:
            # F-7 (v1.4 fix12b): nama --terima tak dikenal -> error bersih
            # exit 2 (bukan traceback). Hanya ValueError dari validasi
            # --terima yang ditangkap di sini; yang lain diteruskan.
            if not str(exc).startswith("--terima:"):
                raise
            print(str(exc), file=sys.stderr)
            return 2
    finally:
        if tmp is not None:
            tmp.cleanup()
    if code == 2 and not hasil.startswith("#"):
        # TIDAK DAPAT DIBANDINGKAN — alasan, bukan laporan.
        print(hasil, file=sys.stderr)
        print("Putusan: TIDAK DAPAT DIBANDINGKAN (exit 2)")
        return 2
    out_path.write_text(hasil, encoding="utf-8")
    print(hasil)
    print(f"\nLaporan ditulis: {out_path}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
