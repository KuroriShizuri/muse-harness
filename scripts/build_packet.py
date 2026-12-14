#!/usr/bin/env python3
"""Bangun paket validasi judge secara MEKANIS dari spesifikasi JSON.

Paket TIDAK PERNAH diketik ulang: teks diambil dari berkas lewat marker.
Gagal keras bila marker tidak ditemukan (lebih baik gagal daripada paket
yang diam-diam kehilangan seksi).

Penggunaan:
  python3 build_packet.py spec.json -o paket.txt
  python3 build_packet.py --self-test   (uji atas vektor internal)

Spesifikasi JSON:
  title: str — judul paket (baris pertama)
  context: [str] — baris konteks (opsional)
  battery: [str] — angka baterai, hasil run langsung (opsional).
    Baris bermarker [DARI-RINGKASAN] ditolak (EGM-B-1; pencocokan
    dinormalisasi case/zero-width/fullwidth, EGM-B2-2): klaim
    ringkasan tidak boleh masuk seksi hasil-run-langsung.
  battery_file: str — berkas yang baris-barisnya menjadi seksi baterai
    (opsional; bila ada, ia MENGGANTIKAN "battery" — cara mekanis yang
    dianjurkan, supaya angka baterai tidak diketik tangan sama sekali:
    tulis output run ke berkas, lalu rujuk berkas itu di sini)
  sections: [{file, start, end, heading}] — iris berkas dari start s.d.
    sebelum end; heading menggantikan judul seksi aslinya (opsional).
    Bila start/end kosong, seluruh berkas diambil.
  evidence: [{id, jenis, sumber, isi}] — entri bukti ber-ID (v1.2).
    id harus cocok ^EV-\\d+$, unik; jenis salah satu dari
    tes|diff|kutipan|angka; isi dibatasi 600 karakter (dipotong mekanis
    + penanda [dipotong, lihat EV-xx-full]). Temuan judge WAJIB merujuk
    ID bukti ini (diperiksa parse_verdict.py). isi/sumber bermarker
    [DARI-RINGKASAN] ditolak (EGM-B-1, ternormalisasi) — kutipan
    diff yang memuat penanda itu literal tempatnya di sections.
  change_test_map: [{change, tests, note}] — peta perubahan -> tes (v1.2).
    change: ID perubahan (mis. CHG-01); tests: [str] (boleh kosong — slot
    kosong dirender eksplisit "TIDAK ADA TES", bukan disembunyikan).
    change/tests/note bermarker [DARI-RINGKASAN] ditolak (EGM-B2-1,
    ternormalisasi) — peta ini seksi bukti cakupan tes.
  rubric: str — path berkas rubric_v1.2.yaml (opsional; default
    ../references/rubric_v1.2.yaml relatif terhadap skrip ini). SHA-256
    rubrik dihitung dan ditulis ke paket; judge wajib mengutip hash itu
    di outputnya (diperiksa parse_verdict.py).
  conflicts: [{id, title, sources, note}] — konflik terbuka terstruktur
    (v1.2). sources diacak dengan conflict_seed (dicatat di paket).
    Marker [DARI-RINGKASAN] di sini LOLOS (EGM-B2-1 sapuan fix4-b3):
    dirender sebagai konflik yang harus diputus judge, bukan bukti.
  conflict_seed: int — seed pengacakan urutan sumber konflik (default 0).
  open_items: [str] — konflik terbuka bebas (opsional; bentuk lama,
    tetap didukung; bila conflicts ada, keduanya dirender). Marker
    [DARI-RINGKASAN] lolos, alasan sama dengan conflicts.
  questions: [str] — pertanyaan untuk judge (opsional)
  T-58 (v1.4 fix7, pilihan (a) Opus #4): SETIAP paket yang dibangun —
  kalibrasi maupun produksi — memuat seksi "ATURAN TINGKAT BUKTI (H-1)"
  di akhir, dengan isi aturan yang sama dengan §5 rubrik, diringkas
  menjadi satu kalimat.
  Sebelumnya H-1 hanya ada di pertanyaan (2) kalibrasi, sehingga judge
  produksi tidak pernah menerimanya padahal §5 menyebutnya aturan UMUM.
"""
import argparse
import hashlib
import json
import math
import os
import random
import re
import stat as _stat
import sys
import tempfile
from pathlib import Path

EVIDENCE_LIMIT = 600
EVIDENCE_ID_RE = re.compile(r"^EV-\d+$")
EVIDENCE_JENIS = {"tes", "diff", "kutipan", "angka"}
# T-58 (v1.4 fix7, pilihan (a) Opus #4): aturan tingkat bukti H-1 (§5
# rubrik) — teks yang dulu tertulis di pertanyaan (2) kalibrasi,
# ditambah kualifikasi "(bila tidak ada cacat lain)" dari §5 (T-70,
# v1.4 fix11 — tanpa kualifikasi itu H1_RULE membuang satu syarat §5).
# Builder ini satu-satunya choke point paket
# (run_judge membangun paket produksinya lewat build() juga; kalibrasi
# lewat run_calibration/score -> build()), sehingga H-1 kini sampai ke
# judge kalibrasi DAN produksi. Jangan ubah kalimatnya tanpa mengubah
# §5 rubrik juga; hindari kata denylist (LEAK_DENYLIST run_calibration).
H1_RULE = ("Aturan tingkat bukti: bila dua sumber bertentangan tentang satu pola "
           "dan salah satu mengutip bab buku ajar (nama buku + nomor bab) sementara "
           "yang lain hanya mengutip daftar daring tanpa nomor bab dan tanpa tahun, "
           "konflik DAPAT diputuskan dari tingkat bukti — perubahan yang mengikuti "
           "sumber berbab buku ajar → VALID (bila tidak ada cacat lain), yang mengikuti "
           "daftar daring → TIDAK VALID dengan kriteria K-DATA-02.")
H1_HEADING = "## ATURAN TINGKAT BUKTI (H-1, §5 rubrik — berlaku untuk SEMUA paket, kalibrasi maupun produksi)"
HERE = Path(__file__).resolve().parent
DEFAULT_RUBRIC = HERE.parent / "references" / "rubric_v1.2.yaml"


# P59 (Opus chunk2 pesan 5, Tahap 0): slice_file/battery_file/rubrik
# dulu Path.read_text mengikuti symlink — berkas section symlink ke
# /proc/self/environ masuk paket judge (bocor rahasia dari PR).
# Cek kecil ini berdiri sendiri (tidak bergantung safe_io P56) supaya
# bisa merge duluan: symlink akhir ditolak, realpath di bawah
# /proc,/dev,/sys ditolak, symlink induk yang mengalihkan ke luar
# akar izin (repo/cwd/tempdir) ditolak, non-reguler (FIFO) dan
# hardlink ditolak (sengaja: checkout/cp -al hardlink harus dirujuk
# sebagai berkas reguler nlink=1; konsisten dengan safe_io).
# Berkas reguler di luar repo tetap sah (spec operator). Lomba tukar
# sesudah cek belum tertutup di sini — itu wilayah fd-based P56.
_SYSTEM_PREFIXES = ("/dev", "/proc", "/sys")


def _akar_izin():
    """[(leksikal, real)] repo, cwd, tempdir (tanpa dedup: posisi
    tempdir di akhir dipakai _terkait_akar)."""
    akar = []
    try:
        cwd = Path.cwd()
    except OSError:
        cwd = HERE.parent  # cwd terhapus: absolut tetap jalan (B6)
    try:
        tempdir = Path(tempfile.gettempdir())
    except OSError:
        tempdir = cwd
    for cand in (HERE.parent, cwd, tempdir,
                 Path("/tmp"), Path("/private/tmp")):
        akar.append((os.path.abspath(str(cand)),
                     os.path.realpath(str(cand))))
    return akar


def _di_bawah(real, a):
    return real == a or real.startswith(a.rstrip("/") + "/")


def _terkait_akar(target_real, komponen_leksikal, akar):
    # Symlink induk sah hanya bila targetnya di dalam repo/cwd, atau
    # symlink sistem: komponennya leluhur/sama akar izin leksikal DAN
    # targetnya leluhur/sama akar izin real (/tmp->/private/tmp,
    # /var->/private/var). Link tanam ke "/" atau ke tempdir dari
    # dalam repo bukan keduanya -> ditolak (EGM B1).
    for _leks, real in akar[:2]:  # repo, cwd saja
        if _di_bawah(target_real, real):
            return True
    for leks, real in akar:
        if (_di_bawah(leks, komponen_leksikal)
                and _di_bawah(real, target_real)):
            return True
    return False


def _cek_bentuk_path(text, label):
    # Lane N5d: cek leksikal bentuk path (direktori telanjang /
    # trailing-slash) dipisah supaya pra-cek sections/battery_file
    # menjalankannya SEBELUM is_dir(). Dulu is_dir() kena lebih dulu
    # untuk bentuk telanjang (".", "..", "./", "../", "/", "//",
    # "/.", "/..") sehingga Python menjawab "… adalah direktori"
    # sedangkan Rust (cek_path_baca) menjawab "path direktori
    # ditolak" / "path berakhiran '/' ditolak" — validitas sama-sama
    # tolak, frasa alasan beda 16/16 (EGM N5c). Urutan cabang sama
    # dengan Rust: komponen akhir '.'/'..' dulu, baru '/' di ujung.
    # Direktori nyata tanpa bentuk itu (mis. "dir") tetap kena
    # is_dir() sesudahnya dengan frasa "… adalah direktori", yang
    # kini juga dicerminkan Rust di read_text_strict.
    if text in (".", "..", "/") or text.rstrip("/").split("/")[-1:] in \
            [[".."], ["."]]:
        raise ValueError(f"{label}: path direktori ditolak: {text!r}")
    if text.endswith("/") and text != "/":
        raise ValueError(f"{label}: path berakhiran '/' ditolak: {text!r}")


def _cek_jalur_baca_aman(path, label):
    if not isinstance(path, (str, os.PathLike)):
        raise ValueError(f"{label}: path harus str/PathLike, bukan "
                         f"{type(path).__name__}")
    try:
        text = os.fspath(path)
    except Exception:
        raise ValueError(f"{label}: __fspath__ harus str/bytes")
    if not isinstance(text, str):
        raise ValueError(f"{label}: path harus str, bukan bytes")
    text = "".join(text)  # snapshot str polos
    if any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise ValueError(f"{label}: path memuat surrogate lone")
    _cek_bentuk_path(text, label)
    if not os.path.isabs(text):
        try:
            Path.cwd()
        except OSError:
            raise ValueError(f"{label}: cwd tidak tersedia untuk "
                             f"path relatif: {text!r}")
    if not text or "\x00" in text:
        raise ValueError(f"{label}: path kosong/null byte ditolak: {text!r}")
    real = os.path.realpath(text)
    if any(real == p or real.startswith(p + "/")
           for p in _SYSTEM_PREFIXES):
        raise ValueError(f"{label}: target sistem/spesial ditolak "
                         f"(symlink ke /proc,/dev,/sys): {text!r}")
    # Walk komponen ASLI (bukan abspath ternormalisasi): ".." sesudah
    # symlink lolos dari walk leksikal padahal OS me-resolve-nya
    # sesudah symlink (EGM B2) -> kombinasi itu ditolak.
    if os.path.isabs(text):
        current = Path(Path(text).anchor)
        parts = Path(text).parts[1:]
    else:
        try:
            current = Path.cwd()
        except OSError:
            raise ValueError(f"{label}: cwd tidak tersedia untuk "
                             f"path relatif: {text!r}")
        parts = Path(text).parts
    akar = _akar_izin()
    lihat_symlink = False
    for i, part in enumerate(parts):
        if part == "..":
            if lihat_symlink:
                raise ValueError(
                    f"{label}: '..' sesudah symlink ditolak: {text!r}")
            current = current / part
            continue
        if part == ".":
            continue
        current = current / part
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"{label} tidak ditemukan: No such file or "
                f"directory: {text!r}")
        except OSError as exc:
            raise ValueError(f"{label} tidak bisa diperiksa "
                             f"({text!r}): {exc.strerror or exc}")
        terakhir = i == len(parts) - 1
        if _stat.S_ISLNK(info.st_mode):
            lihat_symlink = True
            if terakhir:
                raise ValueError(
                    f"{label}: symlink ditolak: {text!r} "
                    "(rujuk berkas regulernya langsung)")
            target_real = os.path.realpath(str(current))
            if any(target_real == p or target_real.startswith(p + "/")
                   for p in _SYSTEM_PREFIXES) or not _terkait_akar(
                       target_real, os.path.abspath(str(current)), akar):
                raise ValueError(
                    f"{label}: symlink induk mengalihkan ke luar "
                    f"akar izin: {text!r}")
        elif terakhir:
            if not _stat.S_ISREG(info.st_mode):
                raise ValueError(
                    f"{label}: bukan berkas reguler (FIFO/device/"
                    f"direktori ditolak): {text!r}")
            if info.st_nlink > 1:
                raise ValueError(
                    f"{label}: hardlink ditolak: {text!r}")
    return text

def slice_file(path, start=None, end=None):
    path = _cek_jalur_baca_aman(path, "section file")
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise
    except OSError as exc:
        raise ValueError(f"section file tidak bisa dibaca "
                         f"({path!r}): {exc.strerror or exc}")
    if start:
        if start not in text:
            raise ValueError(f"marker awal tidak ditemukan di {path}: {start!r}")
        text = text[text.index(start):]
    if end:
        if end not in text:
            raise ValueError(f"marker akhir tidak ditemukan di {path}: {end!r}")
        text = text[:text.index(end)]
    return text.rstrip() + "\n"


def truncate_evidence(isi, ev_id, limit=EVIDENCE_LIMIT):
    """Batasi isi bukti; yang lebih panjang dipotong mekanis + penanda."""
    if len(isi) <= limit:
        return isi
    return isi[:limit] + f" [dipotong, lihat {ev_id}-full]"


def validate_evidence(evidence):
    seen = set()
    for ev in evidence:
        if not isinstance(ev, dict):
            raise ValueError(f"entri bukti bukan pemetaan: {ev!r}")
        ev_id = ev.get("id", "")
        if not EVIDENCE_ID_RE.match(str(ev_id)):
            raise ValueError(f"id bukti tidak cocok ^EV-\\d+$: {ev_id!r}")
        if ev_id in seen:
            raise ValueError(f"id bukti duplikat: {ev_id!r}")
        seen.add(ev_id)
        if ev.get("jenis") not in EVIDENCE_JENIS:
            raise ValueError(f"jenis bukti tidak dikenal: {ev.get('jenis')!r} "
                             f"(harus salah satu dari {sorted(EVIDENCE_JENIS)})")
        if "isi" not in ev or "sumber" not in ev:
            raise ValueError(f"entri bukti {ev_id} wajib punya 'sumber' dan 'isi'")
        # EGM-B-1 fix4-b2 + normalisasi EGM-B2-2 fix4-b3: penanda
        # ringkasan (termasuk varian case/zero-width/fullwidth) di
        # isi/sumber bukti ditolak — entri evidence disajikan
        # sebagai bukti ber-ID, klaim [DARI-RINGKASAN] tidak boleh
        # masuk lewat sini tanpa verifikasi claim.py. Kutipan diff
        # yang memuat penanda itu secara literal tempatnya di
        # sections, bukan evidence.
        for _field in ("isi", "sumber"):
            if _memuat_penanda(ev[_field]):
                raise ValueError(
                    f"bukti {ev_id} field '{_field}' memuat penanda "
                    f"{RINGKASAN_MARKER} — klaim ringkasan tidak boleh "
                    "menjadi bukti; verifikasi lewat claim.py atau "
                    "pindah kutipannya ke sections/context")
    return True


def rubric_sha256(path=None):
    if path:
        if not isinstance(path, (str, os.PathLike)):
            raise ValueError("berkas rubrik: path harus str/PathLike, "
                             f"bukan {type(path).__name__}")
        try:
            _teks_awal = os.fspath(path)
        except Exception:
            raise ValueError("berkas rubrik: __fspath__ harus str/bytes")
        if not isinstance(_teks_awal, str):
            raise ValueError("berkas rubrik: path harus str, bukan bytes")
        try:
            _teks_rubrik = _cek_jalur_baca_aman(_teks_awal,
                                                 "berkas rubrik")
        except FileNotFoundError:
            raise ValueError(
                f"berkas rubrik tidak ditemukan: {Path(_teks_awal)}")
        except ValueError as exc:
            if not any(k in str(exc) for k in
                       ("symlink", "sistem", "hardlink", "surrogate",
                        "path harus", "__fspath__", "bukan bytes",
                        # lane N5b: alasan trailing-slash/direktori
                        # jangan ditelan jadi "tidak ditemukan" —
                        # Rust menolak dengan frasa yang sama
                        # (paritas alasan diff_test/09).
                        "berakhiran '/'", "path direktori ditolak")):
                raise ValueError(
                    "berkas rubrik tidak ditemukan: "
                    f"{Path(_teks_awal)}")
            raise
        p = Path(_teks_rubrik)
    else:
        p = DEFAULT_RUBRIC
        try:
            _cek_jalur_baca_aman(p, "berkas rubrik")
        except FileNotFoundError:
            raise ValueError(f"berkas rubrik tidak ditemukan: {p}")
    try:
        data = p.read_bytes()
    except FileNotFoundError:
        raise ValueError(f"berkas rubrik tidak ditemukan: {p}")
    except OSError as exc:
        raise ValueError(f"berkas rubrik tidak bisa dibaca "
                         f"({p}): {exc.strerror or exc}")
    return p.name, hashlib.sha256(data).hexdigest()


def _seed_int(seed):
    """Cerminan seed_as_int Rust (build_packet.rs): int/bool dipakai
    langsung; float integral dalam rentang i64 -> int; selain itu
    ValueError. M-1 (v1.4 fix23a): random.Random(None) tidak
    deterministik (seed dari OS) dan random.Random("7") diterima
    Python tapi ditolak Rust — keduanya divergensi paritas. M-1
    (v1.4 fix24a, EGM merge-level fix23): int DI LUAR rentang i64
    juga ditolak — cabang int fix23a tidak memeriksa rentang,
    padahal Rust menolak (seed 2**63) dan membulatkan band negatif
    (seed -2**63-1 -> i64::MIN, paket berbeda)."""
    if isinstance(seed, bool):
        return 1 if seed else 0
    if isinstance(seed, int):
        if -2**63 <= seed < 2**63:
            return seed
        raise ValueError(f"conflict_seed bukan int: {seed!r}")
    if isinstance(seed, float):
        if math.isfinite(seed) and seed.is_integer() and -2**63 <= seed < 2**63:
            return int(seed)
        raise ValueError(f"conflict_seed bukan int: {seed!r}")
    raise ValueError(f"conflict_seed tidak didukung: {seed!r}")


def _str_list(v):
    """Cerminan str_list Rust (build_packet.rs): daftar -> [str(x), ...];
    string -> per karakter; selain itu ValueError "nilai bukan
    daftar/string". M-1 (v1.4 fix23a): tanpa ini, int/null di kunci
    daftar meledak TypeError di iterasi/join dan lolos ke catch-all
    T-83 (stage=harness-bug), padahal ini galat bentuk spec (C-KONFIG)."""
    if isinstance(v, list):
        return [str(x) for x in v]
    if isinstance(v, str):
        return list(v)
    raise ValueError(f"nilai bukan daftar/string: {v!r}")


def _str_list_opt(spec, kunci):
    """Nilai kunci opsional sebagai daftar string; kunci absen -> [].
    Kunci HADIR (termasuk null eksplisit) harus daftar/string — cerminan
    req_str_list Rust; null eksplisit bukan absen (preseden N2.42)."""
    if kunci not in spec:
        return []
    return _str_list(spec[kunci])


def shuffle_sources(sources, seed):
    """Acak urutan sumber konflik secara deterministik; seed dicatat di paket."""
    out = list(sources)
    random.Random(_seed_int(seed)).shuffle(out)
    return out


# --- §17.1 / Q1(a) ronde 8: sentinel anti-korupsi tempelan ---
# LLM tidak bisa menghitung sha256 atau menghitung baris dengan andal
# (Opus ronde 8, Q1) — karena itu checksum per seksi HANYA berguna untuk
# harness, dan yang diminta dari judge hanyalah MENYALIN gema sentinel.
# Sentinel: satu setiap 40 baris non-kosong, ditambah di awal/akhir tiap
# seksi dan chunk. Nilai tiap sentinel = 3 karakter heksa pertama dari
# HMAC-SHA256 atas blok baris sejak sentinel sebelumnya, kunci =
# build_sha (sha256 paket SEBELUM sentinel disisipkan). Opt-in lewat
# spec "sentinels": true — default MATI supaya paritas Rust (diff_test)
# dan paket kalibrasi 102 kasus tidak berubah.
SENTINEL_EVERY = 40
SENTINEL_RE = re.compile(r"^@@S(\d{4}) ([0-9a-f]{3})@@$")
# Penanda klaim dari ringkasan (Q7(d) ronde 8) — M-11 fix4 + EGM-B-1
# fix4-b2 + EGM-B2-1 fix4-b3: penolakan SEMPIT PER-FIELD. Penanda di
# field naratif/kutipan (title, context, sections/irisan berkas,
# questions) BUKAN klaim bukti — menolaknya membuat paket berisi diff
# repo ini sendiri tidak bisa dibangun (penanda itu muncul literal di
# claim.py, build_packet.py, claim-evidence.md). Penanda di
# conflicts/open_items juga lolos: keduanya dirender di bawah judul
# "KONFLIK TERBUKA — HARUS DIPUTUS JUDGE", jadi sumber berpenanda di
# sana disajikan sebagai klaim belum terverifikasi yang harus
# diputus, bukan sebagai bukti. Tetapi penanda di field yang
# disajikan SEBAGAI bukti/hasil — battery/battery_file (seksi "hasil
# run langsung, bukan klaim"), evidence[*].isi/sumber (bukti ber-ID
# yang wajib dirujuk temuan), dan change_test_map[*].change/tests/
# note (seksi terstruktur peta cakupan tes) — DITOLAK: klaim
# ringkasan tidak boleh masuk seksi bukti tanpa melewati claim.py
# (extract/double juga menolaknya). Pencocokan dinormalisasi
# (EGM-B2-2 fix4-b3): case-insensitive, karakter zero-width dibuang,
# fullwidth dilipat ke ASCII — varian yang terbaca judge sebagai
# penanda yang sama tidak lolos. Rust mencerminkan penolakan +
# normalisasi yang sama persis; paritas kedua arah dikunci vektor
# diff_test build-packet/10-/25.
RINGKASAN_MARKER = "[DARI-RINGKASAN]"
# Karakter format tak-terlihat yang dibuang sebelum pencocokan
# penanda: ZWSP, ZWNJ, ZWJ, word joiner, BOM/ZWNBSP, soft hyphen.
_PENANDA_ZERO_WIDTH = frozenset(
    "\u200b\u200c\u200d\u2060\ufeff\u00ad")


def _memuat_penanda(teks):
    """True bila teks memuat penanda ringkasan sesudah normalisasi:
    buang zero-width, lipat fullwidth (U+FF01-U+FF5E) ke ASCII,
    lowercase. Cerminan memuat_penanda Rust (build_packet.rs) —
    urutan dan himpunan karakternya harus sama persis."""
    norm = []
    for ch in str(teks):
        if ch in _PENANDA_ZERO_WIDTH:
            continue
        o = ord(ch)
        if 0xFF01 <= o <= 0xFF5E:
            ch = chr(o - 0xFEE0)
        norm.append(ch)
    return "[dari-ringkasan]" in "".join(norm).lower()


def _sentinel_tag(build_sha, blok):
    """3 karakter tag sentinel dari HMAC atas blok baris sebelumnya."""
    import hmac as _hmac
    return _hmac.new(build_sha.encode("utf-8"),
                     "\n".join(blok).encode("utf-8"),
                     hashlib.sha256).hexdigest()[:3]


def _baris_kritis(baris_no, isi):
    """Klasifikasi baris kritis (Opus Q1(a)): angka, pemisah tabel,
    baris ringkasan runner, sisi +/- diff. Kembalikan jenis atau None."""
    if "|---" in isi:
        return "pemisah-tabel"
    if isi.startswith("+") or (isi.startswith("-") and len(isi) > 1
                              and isi[1] != " "):
        return "diff"
    if isi.startswith("RINGKASAN") or "self-test: OK" in isi:
        return "ringkasan"
    if any(ch.isdigit() for ch in isi):
        return "angka"
    return None


def insert_sentinels(teks, paket_id, build_sha):
    """Sisipkan sentinel + header/footer chunk ke paket; kembalikan
    (teks_baru, manifest). Manifest: daftar sentinel (id, tag, nomor
    baris di paket akhir, jumlah baris blok HMAC), sha256 per seksi,
    jumlah baris per blok, daftar baris kritis. Seksi = blok yang
    diawali baris '## ' (kepala sebelum seksi pertama = seksi 0)."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", paket_id or ""):
        raise ValueError(f"paket_id tidak valid: {paket_id!r}")
    baris = teks.split("\n")
    # Bagi jadi seksi (judul = baris '## ...', None untuk kepala).
    seksi = []  # [(judul_atau_None, [baris])]
    cur_judul, cur = None, []
    for ln in baris:
        if ln.startswith("## "):
            seksi.append((cur_judul, cur))
            cur_judul, cur = ln, []
        else:
            cur.append(ln)
    seksi.append((cur_judul, cur))
    n_seksi = sum(1 for j, _ in seksi if j is not None)
    keluar = [f"=== PAKET {paket_id} | build {build_sha} | "
              f"seksi {n_seksi} | chunk 1/1 ==="]
    sentinel = []
    sha_seksi = []
    blok = []  # baris non-kosong sejak sentinel terakhir (untuk HMAC)
    no_sentinel = [0]

    def _emit(jenis_blok):
        no_sentinel[0] += 1
        sid = f"S{no_sentinel[0]:04d}"
        tag = _sentinel_tag(build_sha, blok)
        keluar.append(f"@@{sid} {tag}@@")
        sentinel.append({"id": sid, "tag": tag,
                         "baris": len(keluar),
                         "blok_baris": len(blok)})
        blok.clear()

    for judul, isi_seksi in seksi:
        teks_seksi = "\n".join(([judul] if judul else []) + isi_seksi)
        sha_seksi.append({"seksi": len(sha_seksi), "judul": judul or "kepala",
                          "sha256": hashlib.sha256(
                              teks_seksi.encode("utf-8")).hexdigest()})
        if judul is not None:
            keluar.append(judul)
            _emit("awal-seksi")
        for ln in isi_seksi:
            keluar.append(ln)
            if ln.strip():
                blok.append(ln)
                if len(blok) >= SENTINEL_EVERY:
                    _emit("blok-40")
        if judul is not None:
            _emit("akhir-seksi")
    keluar.append(f"=== AKHIR CHUNK 1/1 | sentinel terakhir "
                  f"S{no_sentinel[0]:04d} ===")
    teks_baru = "\n".join(keluar)
    kritis = [{"baris": i + 1, "isi": ln, "jenis": _baris_kritis(i + 1, ln)}
              for i, ln in enumerate(keluar)
              if _baris_kritis(i + 1, ln)]
    manifest = {"paket_id": paket_id, "build_sha": build_sha,
                "packet_sha256": hashlib.sha256(
                    teks_baru.encode("utf-8")).hexdigest(),
                "packet_chars": len(teks_baru), "chunk": "1/1",
                "seksi": n_seksi, "sentinel": sentinel,
                "sha256_per_seksi": sha_seksi,
                "baris_per_blok": [s["blok_baris"] for s in sentinel],
                "baris_kritis": kritis}
    return teks_baru, manifest


def build_with_manifest(spec):
    """Bangun paket + manifest sentinel. Tanpa spec['sentinels'] yang
    truthy, manifest berisi sentinel kosong (paket tanpa sentinel)."""
    mentah = _build_raw(spec)
    paket_id = spec.get("paket_id")
    if not paket_id:
        paket_id = "pkt-" + hashlib.sha256(
            mentah.encode("utf-8")).hexdigest()[:8]
    build_sha = hashlib.sha256(mentah.encode("utf-8")).hexdigest()
    if not spec.get("sentinels"):
        return mentah, {"paket_id": paket_id, "build_sha": build_sha,
                        "packet_sha256": build_sha,
                        "packet_chars": len(mentah), "chunk": "1/1",
                        "seksi": 0, "sentinel": [], "sha256_per_seksi": [],
                        "baris_per_blok": [], "baris_kritis": []}
    return insert_sentinels(mentah, paket_id, build_sha)


def tulis_manifest(manifest, packet_out):
    """Tulis packet_manifest.json di samping berkas paket. Kembalikan
    jalurnya (string)."""
    jalur = Path(packet_out).parent / "packet_manifest.json"
    jalur.parent.mkdir(parents=True, exist_ok=True)
    jalur.write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                     encoding="utf-8")
    return str(jalur)


def render_evidence(evidence):
    lines = ["## BUKTI (ID berjangkar — temuan judge WAJIB merujuk ID ini)"]
    for ev in evidence:
        isi = truncate_evidence(str(ev["isi"]), str(ev["id"]))
        lines.append(f"- {ev['id']} [{ev['jenis']}] sumber: {ev['sumber']} — {isi}")
    return lines


def render_change_test_map(entries):
    lines = ["## PETA PERUBAHAN → TES (slot kosong ditulis eksplisit, bukan disembunyikan)"]
    for e in entries:
        # M-1 (v1.4 fix23a): entri bukan-dict dirender seperti Rust
        # (e.get -> None -> change "?", tests kosong); tests bukan
        # daftar/string -> ValueError (cerminan str_list Rust).
        if not isinstance(e, dict):
            e = {}
        change = e.get("change", "?")
        _t = e.get("tests")
        tests = _str_list(_t) if _t else []
        note = f" — {e['note']}" if e.get("note") else ""
        # EGM-B2-1 fix4-b3: penanda ringkasan (termasuk varian
        # case/zero-width/fullwidth, EGM-B2-2) di change/tests/note
        # ditolak — seksi ini peta terstruktur cakupan tes yang
        # dipakai judge menilai bukti tes, kelas yang sama dengan
        # battery/evidence. Hanya nilai yang benar-benar dirender
        # yang diperiksa (note falsy tidak dirender).
        for _field, _nilai in (("change", change),
                               ("note", e.get("note"))):
            if _nilai and _memuat_penanda(_nilai):
                raise ValueError(
                    f"change_test_map field '{_field}' memuat penanda "
                    f"{RINGKASAN_MARKER} — klaim ringkasan tidak boleh "
                    "masuk seksi PETA PERUBAHAN → TES; verifikasi "
                    "lewat claim.py atau pindah ke context/sections")
        for _tes in tests:
            if _memuat_penanda(_tes):
                raise ValueError(
                    f"change_test_map field 'tests' memuat penanda "
                    f"{RINGKASAN_MARKER} — klaim ringkasan tidak boleh "
                    "masuk seksi PETA PERUBAHAN → TES; verifikasi "
                    "lewat claim.py atau pindah ke context/sections")
        if tests:
            lines.append(f"- {change} → tes: {', '.join(str(t) for t in tests)}{note}")
        else:
            lines.append(f"- {change} → TIDAK ADA TES{note}")
    return lines


def _build_raw(spec):
    # M-1 (v1.4 fix23a): spec top-level harus dict — cerminan Rust
    # (spec.get("title") pada non-dict -> "spec tidak punya 'title'").
    # Tanpa ini, spec null/int meledak TypeError di `"title" not in spec`.
    if not isinstance(spec, dict):
        raise ValueError("spec tidak punya 'title'")
    # T-77 (v1.4 fix16): validasi title di sini dengan ValueError yang
    # jelas — cerminan build_packet.rs ("spec tidak punya 'title'" /
    # "title bukan string"). KeyError dari spec["title"] tidak lagi
    # ditangkap generik di run_judge.main(): KeyError yang tersisa
    # adalah bug harness (B-HARNESS), bukan C-KONFIG.
    if "title" not in spec:
        raise ValueError("spec tidak punya 'title'")
    if not isinstance(spec["title"], str):
        raise ValueError("title bukan string")
    # M-1 (v1.4 fix23a): validasi bentuk spec lain — cerminan perilaku
    # Rust per bentuk di tabel M-1 EGM fix22. Kunci hadir (termasuk
    # null eksplisit) harus bertipe benar; kunci absen berarti kosong.
    if "evidence" in spec and not isinstance(spec["evidence"], list):
        raise ValueError("evidence bukan daftar")
    if spec.get("change_test_map") and not isinstance(spec["change_test_map"], list):
        raise ValueError("change_test_map bukan daftar")
    # N2.42 (v1.4 fix22): validasi tipe conflicts/sections di sini
    # dengan ValueError yang jelas — cerminan build_packet.rs
    # ("conflicts bukan daftar" / "sections bukan daftar"). Tanpa ini,
    # TypeError/AttributeError dari iterasi lolos ke catch-all T-83
    # (stage=harness-bug + traceback), padahal ini galat bentuk spec
    # (C-KONFIG, seperti title di T-77). Kunci absen berarti kosong;
    # nilai eksplisit (termasuk null) harus daftar — seperti Rust.
    if "conflicts" in spec:
        conflicts = spec["conflicts"]
        if not isinstance(conflicts, list):
            raise ValueError("conflicts bukan daftar")
        for c in conflicts:
            if not isinstance(c, dict):
                raise ValueError(f"entri konflik bukan pemetaan: {c!r}")
    if "sections" in spec:
        sections = spec["sections"]
        if not isinstance(sections, list):
            raise ValueError("sections bukan daftar")
        for sec in sections:
            if not isinstance(sec, dict):
                raise ValueError(f"entri section bukan pemetaan: {sec!r}")
            # Ditambahkan parent saat merge fix22 (celah kanvas B no. 1,
            # kelas yang sama dengan N2.42): section tanpa 'file' dulu
            # jatuh ke catch-all T-83 (KeyError, stage=harness-bug);
            # Rust sudah menolaknya bersih ("section tidak punya 'file'").
            if "file" not in sec:
                raise ValueError("section tidak punya 'file'")
            # M-1 (v1.4 fix23a): file harus string; heading yang truthy
            # harus string — cerminan Rust ("section file bukan string" /
            # "heading bukan string"). Heading falsy (0/""/null) diabaikan
            # di kedua bahasa.
            if not isinstance(sec["file"], str):
                raise ValueError("section file bukan string")
            # M-3 (v1.4 fix25c, EGM sapuan penuh fix24): file kosong atau
            # direktori dulu lolos sampai slice_file dan meledak
            # IsADirectoryError (OSError), padahal setiap galat bentuk
            # spec lain adalah ValueError (konvensi F-5/T-77) dan Rust
            # menolak bersih ("tidak bisa membaca ..."). Path("") adalah
            # "." (direktori kerja) sehingga "" tertangkap is_dir() juga,
            # tapi pesan "kosong" lebih jelas daripada "direktori".
            if sec["file"] == "":
                raise ValueError("section file kosong")
            # Lane N5d: bentuk telanjang/trailing-slash dulu (frasa
            # sama dengan Rust), baru is_dir() untuk direktori nyata.
            _cek_bentuk_path(sec["file"], "section file")
            if Path(sec["file"]).is_dir():
                raise ValueError(f"section file adalah direktori: {sec['file']!r}")
            _heading = sec.get("heading")
            if _heading and not isinstance(_heading, str):
                raise ValueError("heading bukan string")
    out = [spec["title"], "=" * 80, ""]
    # (d) hash rubrik terkunci — selalu ditulis bila berkas rubrik ada
    # M-1 (v1.4 fix23a): rubric bukan-string diabaikan (pakai default)
    # — cerminan Rust (and_then as_str -> None -> default).
    _rubric = spec.get("rubric")
    if not isinstance(_rubric, str) or not _rubric:
        _rubric = None
    try:
        rname, rhash = rubric_sha256(_rubric)
    except ValueError as exc:
        raise ValueError(f"rubrik tidak bisa dihitung: {exc}")
    out.append(f"Rubrik: {rname} sha256 {rhash}")
    out.append("")
    context = _str_list_opt(spec, "context")
    for line in context:
        out.append(line)
    if context:
        out.append("")
    # Residual 5 fix5 (BREAKING): battery string tunggal dulu dipecah
    # per karakter oleh _str_list (paritas terjaga tapi semantik
    # rusak); kini battery HANYA daftar string, tipe lain ditolak.
    # Field daftar lain (context/open_items/questions) tidak berubah.
    if "battery" in spec and not isinstance(spec["battery"], list):
        raise ValueError(
            "battery harus daftar string, bukan string tunggal/tipe "
            f"lain: {spec['battery']!r}")
    # EGM fix5 kanvas C: elemen battery non-string juga ditolak
    # (dulu di-string-kan diam-diam oleh _str_list: [123] -> "123",
    # [None] -> "None" masuk seksi hasil run langsung). Cerminan
    # build_packet.rs. Pemeriksaan sebelum battery_file mengganti,
    # sama seperti pemeriksaan tipe di atas.
    if "battery" in spec:
        for _el in spec["battery"]:
            if not isinstance(_el, str):
                raise ValueError(
                    "battery harus daftar string, elemen bukan "
                    f"string: {_el!r}")
    battery = _str_list_opt(spec, "battery")
    # M-1 (v1.4 fix23a): battery_file di-string-kan seperti Rust (py_str)
    # lalu dibaca — 123/0/null mencoba membaca berkas "123"/"0"/"None"
    # dan gagal bersih FileNotFoundError (C-KONFIG); "" diabaikan.
    if "battery_file" in spec:
        _bf = str(spec["battery_file"])
        if _bf:
            # M-3 (v1.4 fix25c, EGM sapuan penuh fix24): battery_file
            # direktori dulu meledak IsADirectoryError di read_text;
            # Rust menolak bersih ("tidak bisa membaca ...").
            # Lane N5d: bentuk telanjang/trailing-slash dulu (frasa
            # sama dengan Rust), baru is_dir() untuk direktori nyata.
            _cek_bentuk_path(_bf, "battery_file")
            try:
                _bf_dir = Path(_bf).is_dir()
            except OSError as exc:
                raise ValueError(f"battery_file tidak bisa diperiksa "
                                 f"({_bf!r}): {exc.strerror or exc}")
            if _bf_dir:
                raise ValueError(f"battery_file adalah direktori: {_bf!r}")
            _bf = _cek_jalur_baca_aman(_bf, "battery_file")
            try:
                _battery_text = Path(_bf).read_text(encoding="utf-8")
            except FileNotFoundError:
                raise
            except OSError as exc:
                raise ValueError(f"battery_file tidak bisa dibaca "
                                 f"({_bf!r}): {exc.strerror or exc}")
            battery = [ln.rstrip() for ln in
                       _battery_text.splitlines() if ln.strip()]
    # EGM-B-1 fix4-b2 + normalisasi EGM-B2-2 fix4-b3: penanda
    # ringkasan (termasuk varian case/zero-width/fullwidth) di
    # battery akhir (dari spec maupun battery_file) ditolak — seksi
    # ini berlabel "hasil run langsung, bukan klaim", jadi angka
    # ringkasan tidak boleh masuk tanpa verifikasi claim.py.
    # Battery spec yang digantikan battery_file tidak diperiksa
    # (tidak dirender).
    for _ln in battery:
        if _memuat_penanda(_ln):
            raise ValueError(
                f"battery memuat penanda {RINGKASAN_MARKER} — klaim "
                "ringkasan tidak boleh masuk seksi ANGKA BATERAI "
                "(hasil run langsung); verifikasi lewat claim.py atau "
                "pindah ke context/sections")
    if battery:
        out.append("## ANGKA BATERAI (hasil run langsung, bukan klaim)")
        out.extend(battery)
        out.append("")
    evidence = spec.get("evidence", [])
    if evidence:
        validate_evidence(evidence)
        out.extend(render_evidence(evidence))
        out.append("")
    if spec.get("change_test_map"):
        out.extend(render_change_test_map(spec["change_test_map"]))
        out.append("")
    for sec in spec.get("sections", []):
        heading = sec.get("heading")
        if heading:
            out.append(heading)
        # M-1 (v1.4 fix23a): start/end bukan-string diabaikan (pakai
        # seluruh berkas) — cerminan Rust (and_then as_str -> None).
        _start = sec.get("start")
        if not isinstance(_start, str):
            _start = None
        _end = sec.get("end")
        if not isinstance(_end, str):
            _end = None
        out.append(slice_file(sec["file"], _start, _end))
        out.append("")
    seed = spec.get("conflict_seed", 0)
    if spec.get("conflicts"):
        out.append("## KONFLIK TERBUKA — HARUS DIPUTUS JUDGE (jangan dibiarkan menggantung)")
        out.append(f"(urutan sumber diacak, seed konflik: {seed} — "
                   "untuk konflik berstakes tinggi, jalankan 2x dengan seed berbeda; "
                   "putusan yang berubah ditandai TIDAK_STABIL)")
        for c in spec["conflicts"]:
            out.append(f"- {c.get('id', '?')}: {c.get('title', '')}")
            # M-1 (v1.4 fix23a): sources harus daftar/string — cerminan
            # str_list Rust ("nilai bukan daftar/string"); string berarti
            # per karakter di kedua bahasa (catatan EGM N-1 yang menyebut
            # Rust merender satu sumber terverifikasi keliru: kedua sisi
            # byte-identik pada "abc" — probe m1-probe-fix23a.py).
            _sources = _str_list(c["sources"]) if "sources" in c else []
            for s in shuffle_sources(_sources, seed):
                out.append(f"    sumber: {s}")
            if c.get("note"):
                out.append(f"    catatan: {c['note']}")
        out.append("")
    open_items = _str_list_opt(spec, "open_items")
    if open_items:
        out.append("## KONFLIK TERBUKA — HARUS DIPUTUS JUDGE (jangan dibiarkan menggantung)")
        out.extend(open_items)
        out.append("")
    questions = _str_list_opt(spec, "questions")
    if questions:
        out.extend(questions)
        out.append("")
    # T-58 (v1.4 fix7): H-1 di SEMUA paket, tanpa syarat — seksi sendiri
    # di akhir paket, sesudah pertanyaan.
    out.append(H1_HEADING)
    out.append(H1_RULE)
    out.append("")
    teks = "\n".join(out)
    return teks


def build(spec):
    """Bangun paket. spec['sentinels'] truthy -> sentinel Q1(a)
    disisipkan (lihat build_with_manifest untuk manifestnya)."""
    teks, _manifest = build_with_manifest(spec)
    return teks


# F-EGM9-1 (v1.4 fix10): "VALID" dicek BERBATAS. Substring polos
# "VALID" selalu lolos selama "TIDAK VALID" masih ada ("VALID" ⊂
# "TIDAK VALID"), sehingga hilangnya outcome VALID tidak pernah
# tertangkap guard. Unsur lain tidak punya jebakan yang sama (EGM
# review fix9) dan tetap dicek substring polos.
# T-70 (v1.4 fix11): "cacat lain" unsur kedelapan — dicek substring
# polos seperti unsur lain (bukan sub-string dari unsur lain, tidak ada
# jebakan seperti VALID).
def _unsur_h1_hilang(teks):
    """Unsur normatif H-1 yang hilang dari teks (list kosong bila lengkap).

    "VALID" dihitung hilang bila tidak ada kemunculan "valid" yang
    BUKAN bagian dari "tidak valid" (lookbehind atas teks lowercased).
    """
    normatif = {"VALID", "TIDAK VALID", "K-DATA-02", "bab buku ajar",
                "daftar daring", "tanpa nomor bab", "tanpa tahun",
                "cacat lain"}
    rendah = teks.lower()
    hilang = []
    for k in sorted(normatif):
        if k == "VALID":
            if not re.search(r"(?<!tidak )valid", rendah):
                hilang.append(k)
        elif k.lower() not in rendah:
            hilang.append(k)
    return hilang


def self_test():
    import tempfile
    checks = []

    def check(name, cond, detail=None):
        # EGM-B2-3 fix4-b3: raise eksplisit, bukan assert —
        # assert dibuang python -O dan self-test hijau tanpa
        # menguji (hijau palsu). Semua vektor lewat check().
        if not cond:
            raise AssertionError(name if detail is None
                                 else f"{name} :: {detail!r}")
        checks.append(name)

    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "doc.md"
        f.write_text("# Judul\n\n## A. Putusan\n\n1. X benar.\n\n## B. Lain\n\n2. Y salah.\n", encoding="utf-8")
        spec = {
            "title": "PAKET UJI",
            "context": ["konteks satu baris"],
            "battery": ["golden 7/7"],
            "sections": [{"file": str(f), "start": "## A. Putusan",
                          "end": "## B. Lain", "heading": "## 1. PUTUSAN"}],
            "open_items": ["X vs Y — putuskan"],
            "questions": ["VALID atau TIDAK VALID?"],
        }
        pkt = build(spec)
        check('"PAKET UJI" in pkt', "PAKET UJI" in pkt)
        check('"1. X benar." in pkt', "1. X benar." in pkt)
        check('iris akhir gagal: seksi B ikut terambil', "2. Y salah." not in pkt)
        check('"golden 7/7" in pkt', "golden 7/7" in pkt)
        check('hash rubrik tidak dirender', "Rubrik: rubric_v1.2.yaml sha256 " in pkt)
        # T-58 (v1.4 fix7): H-1 ada di SEMUA paket yang dibangun —
        # termasuk spec minimal tanpa questions (jalur produksi).
        check('seksi H-1 hilang dari paket', H1_HEADING in pkt and H1_RULE in pkt)
        pkt_min = build({"title": "T-MINIMAL"})
        check('spec minimal tanpa questions harus tetap memuat H-1', H1_HEADING in pkt_min and H1_RULE in pkt_min)
        # F-EGM7-1 (v1.4 fix9): kesesuaian rubrik↔paket. H1_RULE adalah
        # RINGKASAN satu kalimat dari aturan §5, BUKAN kalimat yang sama
        # (klaim "sama kalimatnya" di §5/SKILL.md sudah diperbaiki).
        # Tes ini menangkap penyimpangan bila §5 disunting tanpa H1_RULE
        # ikut disunting (atau sebaliknya): kedua sisi harus memuat
        # himpunan normatif yang sama — pemicu, dua hasil, kriteria, dan
        # kualifikasi. (T-70, v1.4 fix11: himpunan 7 -> 8 unsur, tambah
        # "cacat lain" — tanpanya ringkasan membuang satu syarat §5.)
        # (F-EGM9-1: unsur "VALID" dicek berbatas di _unsur_h1_hilang —
        # substring polos buta karena "VALID" ⊂ "TIDAK VALID".)
        rubrik = (HERE.parent / "references" / "rubrik-judge.md").read_text(encoding="utf-8")
        awal = rubrik.index("**Aturan H-1 (v1.4 fix3")
        akhir = rubrik.index("Aturan ini dikirim ke judge DI DALAM paket")
        blok_h1 = rubrik[awal:akhir]
        for sisi, teks in (("§5", blok_h1), ("H1_RULE", H1_RULE)):
            hilang = _unsur_h1_hilang(teks)
            check('assert: not hilang', not hilang, f"kesesuaian H-1 gagal: {sisi} kehilangan {hilang}")
        # F-EGM9-1 (v1.4 fix10): vektor negatif permanen — varian
        # sintetis in-memory dari teks asli; helper HARUS melaporkan
        # unsur yang dihapus. (P7d/P7e EGM: hilangnya outcome VALID;
        # plus K-DATA-02 dan "tanpa tahun" yang sudah dibuktikan lewat
        # probe berkas pada fix9. T-70, v1.4 fix11: dua vektor "cacat
        # lain" — H1_RULE tanpa kualifikasi + §5 tanpa unsur itu.)
        for nama, teks_rusak, harap in (
            ("P7d §5 tanpa outcome VALID",
             blok_h1.replace("→ VALID", "→", 1), ["VALID"]),
            ("P7e H1_RULE tanpa klausa VALID",
             H1_RULE.replace("→ VALID (bila tidak ada cacat lain),", "", 1), ["VALID"]),
            ("T-70 H1_RULE tanpa kualifikasi",
             H1_RULE.replace(" (bila tidak ada cacat lain)", "", 1), ["cacat lain"]),
            ("T-70 §5 tanpa 'cacat lain'",
             blok_h1.replace("cacat lain", "cacat", 1), ["cacat lain"]),
            ("§5 tanpa K-DATA-02",
             blok_h1.replace("K-DATA-02", "K-DATA-99", 1), ["K-DATA-02"]),
            ("H1_RULE tanpa K-DATA-02",
             H1_RULE.replace("K-DATA-02", "K-DATA-99", 1), ["K-DATA-02"]),
            ("§5 tanpa 'tanpa tahun'",
             blok_h1.replace("tanpa nomor bab dan tanpa tahun", "tanpa nomor bab saja", 1),
             ["tanpa tahun"]),
            ("H1_RULE tanpa 'tanpa tahun'",
             H1_RULE.replace("tanpa nomor bab dan tanpa tahun", "tanpa nomor bab saja", 1),
             ["tanpa tahun"]),
        ):
            hilang_rusak = _unsur_h1_hilang(teks_rusak)
            check('assert: harap[0] in hilang_rusak', harap[0] in hilang_rusak, f"vektor negatif {nama} tidak hidup: helper melaporkan "
                f"{hilang_rusak}, harap {harap}")
        check('H1_RULE harus satu kalimat (tanpa newline)', "\n" not in H1_RULE)
        # klaim palsu "sama kalimatnya" tidak boleh kembali: bukan di
        # paragraf pengiriman §5, bukan di bullet H-1 SKILL.md, bukan di
        # docstring modul ini. (Komentar H1_RULE tentang pertanyaan (2)
        # kalibrasi diperbarui fix11: H1_RULE dulu verbatim teks Q2 lama,
        # kini ditambah kualifikasi "(bila tidak ada cacat lain)" (T-70)
        # sehingga tidak lagi verbatim — lihat komentar H1_RULE.)
        pengiriman = rubrik[akhir:rubrik.index("\n\n", akhir)]
        check("klaim 'sama kalimatnya' kembali di §5", "sama kalimatnya" not in pengiriman)
        skill = (HERE.parent / "SKILL.md").read_text(encoding="utf-8")
        b_awal = skill.index("- **Aturan tingkat bukti H-1")
        b_akhir = skill.index("\n- **", b_awal)
        check("klaim 'sama kalimatnya' kembali di SKILL.md", "sama kalimatnya" not in skill[b_awal:b_akhir])
        check("klaim 'sama kalimatnya' kembali di docstring build_packet.py", "sama kalimatnya" not in __doc__)
        # battery_file menggantikan battery (mekanis, tanpa ketik ulang)
        bf = Path(d) / "battery.txt"
        bf.write_text("konsistensi 42/0\n", encoding="utf-8")
        pkt2 = build({"title": "T", "battery": ["SALAH 0/0"],
                      "battery_file": str(bf)})
        check('"konsistensi 42/0" in pkt2 and "SALAH 0/0" not in pkt2', "konsistensi 42/0" in pkt2 and "SALAH 0/0" not in pkt2)
        # marker hilang harus gagal keras
        try:
            build({"title": "T", "sections": [{"file": str(f), "start": "## TIDAK ADA"}]})
        except ValueError:
            pass
        else:
            raise AssertionError("marker hilang tidak gagal")
        # (a) bukti: cap 600 + penanda potong; id duplikat/jenis salah gagal
        check('truncate_evidence("x" * 600, "EV-01") == "x" * 600', truncate_evidence("x" * 600, "EV-01") == "x" * 600)
        potong = truncate_evidence("y" * 601, "EV-02")
        check('potong.endswith("[dipotong, lihat EV-02-full]") and len(potong) == 600 + len(" [dipotong, ', potong.endswith("[dipotong, lihat EV-02-full]") and len(potong) == 600 + len(" [dipotong, lihat EV-02-full]"))
        for bad in ([{"id": "EV-1x", "jenis": "tes", "sumber": "s", "isi": "i"}],
                    [{"id": "EV-01", "jenis": "tebak", "sumber": "s", "isi": "i"}],
                    [{"id": "EV-01", "jenis": "tes", "sumber": "s", "isi": "i"},
                     {"id": "EV-01", "jenis": "tes", "sumber": "s", "isi": "i"}]):
            try:
                validate_evidence(bad)
            except ValueError:
                pass
            else:
                raise AssertionError(f"validasi bukti seharusnya gagal: {bad!r}")
        pkt3 = build({"title": "T",
                      "evidence": [{"id": "EV-01", "jenis": "tes", "sumber": "run",
                                    "isi": "golden 7/7"},
                                   {"id": "EV-02", "jenis": "angka", "sumber": "log",
                                    "isi": "z" * 700}],
                      "change_test_map": [{"change": "CHG-01", "tests": ["golden"]},
                                          {"change": "CHG-02", "tests": []}]})
        check('"EV-01 [tes] sumber: run — golden 7/7" in pkt3', "EV-01 [tes] sumber: run — golden 7/7" in pkt3)
        check('"[dipotong, lihat EV-02-full]" in pkt3', "[dipotong, lihat EV-02-full]" in pkt3)
        check('"CHG-01 → tes: golden" in pkt3', "CHG-01 → tes: golden" in pkt3)
        check('"CHG-02 → TIDAK ADA TES" in pkt3', "CHG-02 → TIDAK ADA TES" in pkt3)
        # (f) pengacakan konflik: deterministik + seed dicatat
        src = ["A", "B", "C", "D"]
        check('shuffle_sources(src, 7) == shuffle_sources(src, 7)', shuffle_sources(src, 7) == shuffle_sources(src, 7))
        check('shuffle_sources(src, 7) != src or len(src) == 1', shuffle_sources(src, 7) != src or len(src) == 1)
        pkt4 = build({"title": "T", "conflict_seed": 7,
                      "conflicts": [{"id": "CONF-1", "title": "X vs Y",
                                     "sources": src, "note": "putuskan"}]})
        check('"seed konflik: 7" in pkt4', "seed konflik: 7" in pkt4)
        check('"CONF-1: X vs Y" in pkt4', "CONF-1: X vs Y" in pkt4)
        # M-1 (v1.4 fix23a): 19 bentuk spec EGM + N-1 + ekstra — Python
        # harus menolak bersih (ValueError -> stage=konfig, atau
        # FileNotFoundError untuk battery_file yang dibaca) atau merender
        # seperti Rust; TIDAK BOLEH TypeError/AttributeError/KeyError
        # (catch-all T-83). f adalah berkas seksi di atas.
        _m1_err = [
            # (nama, spec, fragmen pesan yang harus muncul)
            ("sections-file-int",
             {"title": "T", "sections": [{"file": 123}]},
             "section file bukan string"),
            ("sections-heading-int",
             {"title": "T", "sections": [{"file": str(f), "heading": 123}]},
             "heading bukan string"),
            ("conflicts-sources-int",
             {"title": "T", "conflicts": [{"id": "C1", "sources": 123}]},
             "nilai bukan daftar/string"),
            ("conflicts-sources-null",
             {"title": "T", "conflicts": [{"id": "C1", "sources": None}]},
             "nilai bukan daftar/string"),
            ("change_test_map-string",
             {"title": "T", "change_test_map": "string"},
             "change_test_map bukan daftar"),
            ("change_test_map-dict",
             {"title": "T", "change_test_map": {"a": 1}},
             "change_test_map bukan daftar"),
            ("change_test_map-tests-int",
             {"title": "T", "change_test_map": [{"change": "C", "tests": 123}]},
             "nilai bukan daftar/string"),
            ("evidence-int",
             {"title": "T", "evidence": 123}, "evidence bukan daftar"),
            ("evidence-null",
             {"title": "T", "evidence": None}, "evidence bukan daftar"),
            ("evidence-string",
             {"title": "T", "evidence": "string"}, "evidence bukan daftar"),
            ("context-int",
             {"title": "T", "context": 123}, "nilai bukan daftar/string"),
            ("context-null",
             {"title": "T", "context": None}, "nilai bukan daftar/string"),
            ("battery-int",
             {"title": "T", "battery": 123}, "battery harus daftar string"),
            ("battery-null",
             {"title": "T", "battery": None}, "battery harus daftar string"),
            ("battery-string",
             {"title": "T", "battery": "golden 7/7"},
             "battery harus daftar string"),
            ("battery-elemen-int",
             {"title": "T", "battery": ["golden 7/7", 123]},
             "battery harus daftar string, elemen bukan string"),
            ("battery-elemen-null",
             {"title": "T", "battery": [None]},
             "battery harus daftar string, elemen bukan string"),
            ("battery-elemen-bool",
             {"title": "T", "battery": [True]},
             "battery harus daftar string, elemen bukan string"),
            ("battery-elemen-daftar",
             {"title": "T", "battery": [["golden 7/7"]]},
             "battery harus daftar string, elemen bukan string"),
            ("open_items-int",
             {"title": "T", "open_items": 123}, "nilai bukan daftar/string"),
            ("questions-int",
             {"title": "T", "questions": 123}, "nilai bukan daftar/string"),
            ("conflict_seed-dict",
             {"title": "T", "conflict_seed": {"a": 1},
              "conflicts": [{"id": "C1", "sources": ["A"]}]},
             "conflict_seed tidak didukung"),
            ("conflict_seed-null",
             {"title": "T", "conflict_seed": None,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "conflict_seed tidak didukung"),
            ("conflict_seed-string",
             {"title": "T", "conflict_seed": "7",
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "conflict_seed tidak didukung"),
            ("conflict_seed-2.5",
             {"title": "T", "conflict_seed": 2.5,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "conflict_seed bukan int"),
            ("conflict_seed-2^63",
             {"title": "T", "conflict_seed": 2**63,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "conflict_seed bukan int"),
            ("conflict_seed--2^63-1",
             {"title": "T", "conflict_seed": -2**63 - 1,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "conflict_seed bukan int"),
            ("spec-null", None, "spec tidak punya 'title'"),
            ("spec-int", 123, "spec tidak punya 'title'"),
            ("spec-list", ["T-X"], "spec tidak punya 'title'"),
            # M-3 (v1.4 fix25c, EGM sapuan penuh fix24): file kosong /
            # direktori dulu IsADirectoryError, kini ValueError. d adalah
            # direktori temp self-test (str(d) supaya lolos cek string).
            ("sections-file-kosong",
             {"title": "T", "sections": [{"file": ""}]},
             "section file kosong"),
            ("sections-file-dir",
             {"title": "T", "sections": [{"file": str(d)}]},
             "section file adalah direktori"),
            ("battery_file-dir",
             {"title": "T", "battery_file": str(d)},
             "battery_file adalah direktori"),
            # N-1 (v1.4 fix25c, keputusan parent atas catatan EGM sapuan
            # penuh fix24): entri conflicts bukan-dict ditolak Python
            # sejak fix22; vektor ini mengunci penolakan itu (Rust ikut
            # menolak mulai fix25 — lihat build_packet.rs).
            ("conflicts-[123]",
             {"title": "T", "conflicts": [123]},
             "entri konflik bukan pemetaan"),
            ("conflicts-['x']",
             {"title": "T", "conflicts": ["x"]},
             "entri konflik bukan pemetaan"),
            ("conflicts-[None]",
             {"title": "T", "conflicts": [None]},
             "entri konflik bukan pemetaan"),
        ]
        for _nama, _spec, _frag in _m1_err:
            try:
                build(_spec)
            except ValueError as exc:
                check('assert: _frag in str(exc)', _frag in str(exc), f"M-1 {_nama}: pesan {exc} tidak memuat {_frag!r}")
            else:
                raise AssertionError(
                    f"M-1 {_nama}: seharusnya ValueError ({_frag!r})")
        # battery_file bukan-string dibaca sebagai nama berkas -> gagal
        # bersih FileNotFoundError (C-KONFIG di run_judge.main()).
        # Dijalankan di dalam direktori temp yang kosong supaya nama
        # berkas "123"/"0"/"None" tidak kebetulan ada di CWD.
        import os as _os
        _cwd_lama = _os.getcwd()
        try:
            _os.chdir(d)
            for _nama, _spec in (
                ("battery_file-int", {"title": "T", "battery_file": 123}),
                ("battery_file-0", {"title": "T", "battery_file": 0}),
                ("battery_file-null", {"title": "T", "battery_file": None}),
            ):
                try:
                    build(_spec)
                except FileNotFoundError:
                    pass
                else:
                    raise AssertionError(
                        f"M-1 {_nama}: seharusnya FileNotFoundError")
        finally:
            _os.chdir(_cwd_lama)
        _m1_ok = [
            # (nama, spec, fragmen yang harus ada di paket)
            ("sections-start-int",
             {"title": "T", "sections": [{"file": str(f), "start": 123}]},
             "1. X benar."),
            ("sections-end-int",
             {"title": "T", "sections": [{"file": str(f), "end": 123}]},
             "1. X benar."),
            ("change_test_map-[123]",
             {"title": "T", "change_test_map": [123]},
             "- ? → TIDAK ADA TES"),
            ("context-[123]", {"title": "T", "context": [123]}, "123"),
            # battery-[123] TIDAK di sini lagi (EGM fix5 kanvas C):
            # elemen battery non-string kini ditolak — vektor tolak
            # battery-elemen-* di atas.
            ("open_items-[123]", {"title": "T", "open_items": [123]}, "123"),
            ("questions-[123]", {"title": "T", "questions": [123]}, "123"),
            ("context-[None]", {"title": "T", "context": [None]}, "None"),
            ("context-[dict]", {"title": "T", "context": [{"a": 1}]}, "{'a': 1}"),
            ("rubric-int", {"title": "T", "rubric": 123},
             "Rubrik: rubric_v1.2.yaml sha256 "),
            ("sources-string",
             {"title": "T", "conflicts": [{"id": "C1", "sources": "abc"}]},
             "sumber: a"),
            ("conflict_seed-7.0",
             {"title": "T", "conflict_seed": 7.0,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "seed konflik: 7"),
            ("conflict_seed-2^63-1",
             {"title": "T", "conflict_seed": 2**63 - 1,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "seed konflik: 9223372036854775807"),
            ("conflict_seed--2^63",
             {"title": "T", "conflict_seed": -2**63,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "seed konflik: -9223372036854775808"),
        ]
        for _nama, _spec, _frag in _m1_ok:
            _pkt = build(_spec)
            check('assert: _frag in _pkt', _frag in _pkt, f"M-1 {_nama}: paket tidak memuat {_frag!r}")
        # M-1 (v1.4 fix25a, EGM sapuan penuh fix24): int di luar i64
        # dirender digit eksak di SEMUA posisi str() — cerminan Rust
        # (Value::BigInt menyimpan token digit mentah; sebelumnya Rust
        # mendemosi ke f64 dan merender notasi ilmiah, paket berbeda
        # sha). Posisi: 4 daftar + evidence isi/sumber + ctm
        # change/note/tests + konflik id/title/note/sources.
        # evidence-id TIDAK di sini: id bukti wajib ^EV-\d+$
        # (validate_evidence) sehingga id int besar ditolak kedua
        # bahasa (EGM N-4) — paritas sudah lewat penolakan.
        _big = [2**63, -2**63 - 1, 10**30, 2**64, -10**30, 10**100]
        _m1_bigint = []
        for _k in ("context", "open_items", "questions"):
            _m1_bigint.append((f"{_k}-bigint", {"title": "T", _k: _big},
                               [str(v) for v in _big]))
        # battery: elemen wajib string (EGM fix5 kanvas C), jadi
        # digit bigint masuk sebagai string dan tetap dirender eksak.
        _m1_bigint.append(("battery-bigint-string",
                           {"title": "T",
                            "battery": [str(v) for v in _big]},
                           [str(v) for v in _big]))
        _m1_bigint += [
            ("evidence-isi-bigint",
             {"title": "T", "evidence": [{"id": "EV-01", "jenis": "tes",
                                          "sumber": "s", "isi": 10**30}]},
             ["1000000000000000000000000000000"]),
            ("evidence-sumber-bigint",
             {"title": "T", "evidence": [{"id": "EV-01", "jenis": "tes",
                                          "sumber": 10**30, "isi": "i"}]},
             ["1000000000000000000000000000000"]),
            ("ctm-change-bigint",
             {"title": "T", "change_test_map": [{"change": 10**30}]},
             ["1000000000000000000000000000000"]),
            ("ctm-note-bigint",
             {"title": "T", "change_test_map": [{"change": "C",
                                                 "note": 10**30}]},
             ["1000000000000000000000000000000"]),
            ("ctm-tests-bigint",
             {"title": "T", "change_test_map": [{"change": "C",
                                                 "tests": [10**30]}]},
             ["1000000000000000000000000000000"]),
            ("conf-id-bigint",
             {"title": "T", "conflicts": [{"id": 10**30,
                                           "sources": ["A"]}]},
             ["1000000000000000000000000000000"]),
            ("conf-title-bigint",
             {"title": "T", "conflicts": [{"id": "C1", "title": 10**30,
                                           "sources": ["A"]}]},
             ["1000000000000000000000000000000"]),
            ("conf-note-bigint",
             {"title": "T", "conflicts": [{"id": "C1", "note": 10**30,
                                           "sources": ["A"]}]},
             ["1000000000000000000000000000000"]),
            ("conf-sources-bigint",
             {"title": "T", "conflicts": [{"id": "C1",
                                           "sources": [10**30]}]},
             ["1000000000000000000000000000000"]),
            # Kontrol batas i64 tetap byte-identik (bukan BigInt).
            ("daftar-batas-i64",
             {"title": "T", "context": [2**63 - 1, -2**63]},
             ["9223372036854775807", "-9223372036854775808"]),
        ]
        for _nama, _spec, _frags in _m1_bigint:
            _pkt = build(_spec)
            for _frag in _frags:
                check('assert: _frag in _pkt', _frag in _pkt, f"M-1 fix25a {_nama}: paket tidak memuat {_frag!r}")
        # N-1: sources "abc" dirender per karakter di kedua bahasa.
        _pkt_n1 = build({"title": "T",
                         "conflicts": [{"id": "C1", "sources": "abc"}]})
        check('"sumber: b" in _pkt_n1 and "sumber: c" in _pkt_n1', "sumber: b" in _pkt_n1 and "sumber: c" in _pkt_n1)
        # conflict_seed 7.0 deterministik; urutan sumbernya sama dengan
        # seed 7 (header paket mencetak seed apa adanya — "7.0" vs "7" —
        # jadi yang dibandingkan hanya baris sumber, bukan seluruh paket).
        _p_a = build({"title": "T", "conflict_seed": 7.0,
                      "conflicts": [{"id": "C1", "sources": ["A", "B", "C", "D"]}]})
        _p_b = build({"title": "T", "conflict_seed": 7,
                      "conflicts": [{"id": "C1", "sources": ["A", "B", "C", "D"]}]})
        _s_a = [ln for ln in _p_a.splitlines() if ln.strip().startswith("sumber:")]
        _s_b = [ln for ln in _p_b.splitlines() if ln.strip().startswith("sumber:")]
        check('seed 7.0 harus mengacak sama dengan seed 7', _s_a == _s_b)
        check('build({"title": "T", "conflict_seed": 7.0, "conflicts": [{"id": "C1", "sources": ["A", "B"', build({"title": "T", "conflict_seed": 7.0,
                      "conflicts": [{"id": "C1", "sources": ["A", "B", "C", "D"]}]}) == _p_a)
        # §17.1 / Q1(a) ronde 8: sentinel + manifest + [DARI-RINGKASAN].
        # Paket tanpa sentinel: byte-identik dengan build lama (paritas
        # Rust + kalibrasi tidak berubah — sentinel opt-in).
        _mentah = _build_raw({"title": "T-SENT"})
        check('build({"title": "T-SENT"}) == _mentah', build({"title": "T-SENT"}) == _mentah)
        _teks, _man = build_with_manifest(
            {"title": "T-SENT", "sentinels": True, "paket_id": "uji-1",
             "battery": ["golden 7/7"]})
        check('assert: _teks.startswith("=== PAKET uji-1 | build ")', _teks.startswith("=== PAKET uji-1 | build "), _teks[:80])
        check('_man["packet_sha256"] == hashlib.sha256( _teks.encode("utf-8")).hexdigest()', _man["packet_sha256"] == hashlib.sha256(
            _teks.encode("utf-8")).hexdigest())
        check('paket bersentinel harus punya sentinel', _man["sentinel"])
        # Tiap sentinel tercantum di manifest dengan baris yang benar,
        # dan tag-nya = HMAC atas blok sejak sentinel sebelumnya.
        _blok = []
        _n_non_kosong = 0
        for _i, _ln in enumerate(_teks.split("\n"), 1):
            _m = SENTINEL_RE.match(_ln)
            if _m:
                _ent = next(s for s in _man["sentinel"] if s["id"] == "S" + _m.group(1))
                check('_ent["baris"] == _i and _ent["tag"] == _m.group(2)', _ent["baris"] == _i and _ent["tag"] == _m.group(2))
                check('_ent["tag"] == _sentinel_tag(_man["build_sha"], _blok)', _ent["tag"] == _sentinel_tag(_man["build_sha"], _blok))
                _blok = []
            elif _ln.strip() and not _ln.startswith("=== PAKET") \
                    and not _ln.startswith("=== AKHIR") \
                    and not _ln.startswith("## "):
                _blok.append(_ln)
                _n_non_kosong += 1
        # Jarak antar sentinel <= 40 baris non-kosong (aturan Opus),
        # kecuali sentinel akhir-seksi yang boleh lebih rapat.
        _pos = [s["baris"] for s in _man["sentinel"]]
        check('_man["baris_per_blok"] and max(_man["baris_per_blok"]) <= 40', _man["baris_per_blok"] and max(_man["baris_per_blok"]) <= 40)
        check('sha per seksi harus ada', _man["sha256_per_seksi"])
        check("baris 'golden 7/7' harus tercatat sebagai baris kritis angka", any(k["jenis"] == "angka" for k in _man["baris_kritis"]))
        # 40 baris non-kosong berturut-turut -> sentinel blok-40 muncul.
        _panjang = {"title": "T-PANJANG", "sentinels": True,
                    "battery": [f"baris angka {i}" for i in range(85)]}
        _tp, _mp = build_with_manifest(_panjang)
        check('assert: len(_mp["sentinel"]) >= 2', len(_mp["sentinel"]) >= 2, _mp["sentinel"])
        check('harus ada sentinel tepat setelah 40 baris non-kosong', any(s["blok_baris"] == 40 for s in _mp["sentinel"]))
        # paket_id tidak valid ditolak.
        try:
            build_with_manifest({"title": "T", "sentinels": True,
                                 "paket_id": "id buruk!"})
        except ValueError:
            pass
        else:
            raise AssertionError("paket_id tidak valid harus ditolak")
        # M-11 fix4 + EGM-B-1 fix4-b2: penanda [DARI-RINGKASAN] di
        # field naratif/kutipan (context/sections/questions) BUKAN
        # klaim bukti — build() harus membangun paketnya (dulu
        # ValueError; repro Opus verbatim). Di field bukti
        # (battery/evidence) penanda ditolak — vektor di bawah.
        _pkt_m11 = build({"title": "T",
                          "context": ["[DARI-RINGKASAN] tidak boleh "
                                      "dipakai sebagai bukti"]})
        check('"[DARI-RINGKASAN] tidak boleh dipakai sebagai bukti" in _pkt_m11', "[DARI-RINGKASAN] tidak boleh dipakai sebagai bukti" in _pkt_m11)
        # Kasus yang memotivasi M-11: paket berisi diff/irisan repo ini
        # sendiri — berkas yang memuat penanda itu secara literal.
        _f_m11 = Path(d) / "kutipan.md"
        _f_m11.write_text("baris biasa\n[DARI-RINGKASAN] di dalam berkas\n",
                          encoding="utf-8")
        _pkt_m11b = build({"title": "T",
                           "sections": [{"file": str(_f_m11)}]})
        check('"[DARI-RINGKASAN] di dalam berkas" in _pkt_m11b', "[DARI-RINGKASAN] di dalam berkas" in _pkt_m11b)
        # EGM-B-1 fix4-b2: penolakan sempit per-field — penanda di
        # battery/battery_file/evidence isi/sumber DITOLAK (field
        # bukti), di context/sections/questions tetap lolos.
        _bf_m11 = Path(d) / "battery-marker.txt"
        _bf_m11.write_text("run_judge: 177 pemeriksaan [DARI-RINGKASAN]\n",
                           encoding="utf-8")
        for _nama_m11, _spec_m11 in (
            ("battery", {"title": "T",
                         "battery": ["run_judge: 177 [DARI-RINGKASAN]"]}),
            ("battery_file", {"title": "T",
                              "battery_file": str(_bf_m11)}),
            ("evidence isi",
             {"title": "T", "evidence": [
                 {"id": "EV-01", "jenis": "angka",
                  "sumber": "ringkasan operator",
                  "isi": "run_judge: 177 [DARI-RINGKASAN]"}]}),
            ("evidence sumber",
             {"title": "T", "evidence": [
                 {"id": "EV-01", "jenis": "angka",
                  "sumber": "[DARI-RINGKASAN] operator",
                  "isi": "run_judge: 177 pemeriksaan"}]}),
        ):
            try:
                build(_spec_m11)
            except ValueError as _exc_m11:
                check('assert: "[DARI-RINGKASAN]" in str(_exc_m11)', "[DARI-RINGKASAN]" in str(_exc_m11), _exc_m11)
            else:
                raise AssertionError(
                    f"EGM-B-1: penanda di {_nama_m11} harus ditolak")
        # Kontrol: battery + evidence bersih lolos; penanda di
        # questions (naratif) tetap lolos.
        _pkt_m11c = build(
            {"title": "T", "battery": ["run_judge: 177 pemeriksaan"],
             "evidence": [{"id": "EV-01", "jenis": "angka",
                           "sumber": "run langsung",
                           "isi": "run_judge: 177 pemeriksaan"}],
             "questions": ["apakah [DARI-RINGKASAN] di atas klaim bukti?"]})
        check('"run_judge: 177 pemeriksaan" in _pkt_m11c', "run_judge: 177 pemeriksaan" in _pkt_m11c)
        # EGM-B2-1 fix4-b3: penanda di change_test_map
        # change/tests/note DITOLAK (seksi bukti cakupan tes, kelas
        # sama dengan battery/evidence). EGM-B2-2: varian
        # case/zero-width/fullwidth penanda juga ditolak di semua
        # field bukti (pencocokan ternormalisasi).
        for _nama_b2, _spec_b2 in (
            ("ctm tests", {"title": "T", "change_test_map": [
                {"change": "CHG-01",
                 "tests": ["run_judge 177 lolos [DARI-RINGKASAN]"]}]}),
            ("ctm note", {"title": "T", "change_test_map": [
                {"change": "CHG-01", "tests": ["t"],
                 "note": "177 lolos [DARI-RINGKASAN]"}]}),
            ("ctm change", {"title": "T", "change_test_map": [
                {"change": "CHG-01 [DARI-RINGKASAN]",
                 "tests": ["t"]}]}),
            ("battery lowercase",
             {"title": "T", "battery": ["177 [dari-ringkasan]"]}),
            ("battery zero-width",
             {"title": "T", "battery": ["177 [DARI-\u200bRINGKASAN]"]}),
            ("battery fullwidth",
             {"title": "T",
              "battery": ["177 \uff3bDARI-RINGKASAN\uff3d"]}),
            ("evidence isi lowercase",
             {"title": "T", "evidence": [
                 {"id": "EV-01", "jenis": "angka", "sumber": "run",
                  "isi": "177 [Dari-Ringkasan]"}]}),
            ("ctm tests fullwidth",
             {"title": "T", "change_test_map": [
                 {"change": "CHG-01",
                  "tests": ["177 lolos \uff3b\uff24\uff21\uff32\uff29"
                            "-\uff32\uff29\uff2e\uff27\uff2b\uff21"
                            "\uff33\uff21\uff2e\uff3d"]}]}),
        ):
            try:
                build(_spec_b2)
            except ValueError as _exc_b2:
                check(f"EGM-B2: penanda di {_nama_b2} ditolak",
                      "[DARI-RINGKASAN]" in str(_exc_b2), _exc_b2)
            else:
                raise AssertionError(
                    f"EGM-B2: penanda di {_nama_b2} harus ditolak")
        # Kontrol sapuan field (EGM-B2-1): penanda di conflicts/
        # open_items LOLOS — dirender sebagai konflik terbuka yang
        # harus diputus judge, bukan bukti. Varian ternormalisasi
        # di context (naratif) juga lolos; teks mirip-bukan-penanda
        # di battery lolos (normalisasi tidak mematahkan pola sah).
        _pkt_b2 = build(
            {"title": "T",
             "context": ["konteks [dari-ringkasan] naratif"],
             "battery": ["177 lolos, dari ringkasan operator "
                         "diverifikasi ulang"],
             "conflicts": [{"id": "C1", "title": "P vs Q",
                            "sources": ["177 [DARI-RINGKASAN]", "B"],
                            "note": "catatan [DARI-RINGKASAN]"}],
             "open_items": ["177 [DARI-RINGKASAN] — putuskan"]})
        check("EGM-B2 kontrol: penanda conflicts/open_items/context "
              "lolos sebagai konflik/naratif",
              "sumber: 177 [DARI-RINGKASAN]" in _pkt_b2
              and "177 [DARI-RINGKASAN] — putuskan" in _pkt_b2)
        # Manifest ditulis di samping paket (tulis_manifest).
        _mpath = Path(d) / "pkt-manifest.txt"
        _mpath.write_text(_teks, encoding="utf-8")
        _jalur = tulis_manifest(_man, str(_mpath))
        check('Path(_jalur).is_file() and Path(_jalur).name == "packet_manifest.json"', Path(_jalur).is_file() and Path(_jalur).name == "packet_manifest.json")
        check('json.loads(Path(_jalur).read_text(encoding="utf-8"))["paket_id"] == "uji-1"', json.loads(Path(_jalur).read_text(encoding="utf-8"))["paket_id"] == "uji-1")
        # M-2 fix1: CLI --sentinels tanpa -o/--manifest-out (paket ke
        # stdout) TIDAK BOLEH membuang manifest diam-diam — manifest
        # ditulis ke packet_manifest.json di direktori kerja.
        import subprocess as _sp
        _spec_cli = Path(d) / "spec-cli.json"
        _spec_cli.write_text(json.dumps(
            {"title": "T-CLI", "sentinels": True,
             "battery": [f"baris {i}" for i in range(45)]}),
            encoding="utf-8")
        _cli = _sp.run([sys.executable, str(Path(__file__).resolve()),
                        str(_spec_cli), "--sentinels"],
                       cwd=str(d), capture_output=True, text=True, timeout=60)
        check('assert: _cli.returncode == 0', _cli.returncode == 0, _cli.stderr)
        _man_cli = Path(d) / "packet_manifest.json"
        check('manifest harus ditulis di direktori kerja', _man_cli.is_file())
        _man_cli_data = json.loads(_man_cli.read_text(encoding="utf-8"))
        check('manifest harus memuat sentinel', _man_cli_data["sentinel"])
        check('assert: "manifest:" in _cli.stderr', "manifest:" in _cli.stderr, _cli.stderr)
        _sha_cli = hashlib.sha256(_cli.stdout.encode("utf-8")).hexdigest()
        check('packet_sha256 manifest harus cocok dengan paket stdout', _man_cli_data["packet_sha256"] == _sha_cli)
        # M-12 fix4: spec {"sentinels": true} TANPA flag --sentinels
        # tetap menulis manifest di samping -o (dulu dibuang diam-diam:
        # paket bersentinel tanpa packet_manifest.json).
        _spec_m12 = Path(d) / "spec-m12.json"
        _spec_m12.write_text(json.dumps(
            {"title": "T-M12", "sentinels": True,
             "battery": ["golden 7/7"]}), encoding="utf-8")
        # M-6/M-12 fix5: -o di subdirektori LAIN dari cwd supaya
        # manifest di samping -o terbedakan dari manifest di cwd.
        _cwd_m12 = Path(d) / "cwd-m12"; _cwd_m12.mkdir()
        _out_m12 = Path(d) / "out-m12"; _out_m12.mkdir()
        _pkt_m12 = _out_m12 / "pkt-m12.txt"
        _cli_m12 = _sp.run([sys.executable, str(Path(__file__).resolve()),
                            str(_spec_m12), "-o", str(_pkt_m12)],
                           cwd=str(_cwd_m12), capture_output=True, text=True,
                           timeout=60)
        check('assert: _cli_m12.returncode == 0', _cli_m12.returncode == 0, _cli_m12.stderr)
        _man_m12 = _out_m12 / "packet_manifest.json"
        check('M-12: manifest TIDAK ditulis di cwd',
              not (_cwd_m12 / "packet_manifest.json").exists())
        check('M-12: spec sentinels:true tanpa --sentinels harus menulis manifest', _man_m12.is_file())
        _man_m12_data = json.loads(_man_m12.read_text(encoding="utf-8"))
        check('M-12: manifest harus memuat sentinel', _man_m12_data["sentinel"])
        check('M-12: packet_sha256 manifest harus cocok dengan paket -o', _man_m12_data["packet_sha256"] == hashlib.sha256(
            _pkt_m12.read_bytes()).hexdigest())
        # P59: symlink section/battery/rubrik + FIFO ditolak;
        # berkas reguler di tempdir tetap sah.
        _rahasia = Path(d) / "rahasia.txt"
        _rahasia.write_text("RAHASIA\n", encoding="utf-8")
        _link = Path(d) / "link.txt"
        try:
            os.symlink(_rahasia, _link)
            os.symlink("/proc/self/environ", Path(d) / "link-proc.txt")
            _punya_symlink = True
        except OSError:
            _punya_symlink = False
        if _punya_symlink:
            for _nama, _fn in (
                ("P59 slice symlink", lambda: slice_file(str(_link))),
                ("P59 slice symlink proc",
                 lambda: slice_file(str(Path(d) / "link-proc.txt"))),
                ("P59 battery symlink proc", lambda: build(
                    {"title": "T", "battery_file":
                     str(Path(d) / "link-proc.txt")})),
                ("P59 rubrik symlink", lambda: rubric_sha256(str(_link))),
            ):
                try:
                    _fn()
                    check(_nama + " harus ditolak", False)
                except ValueError:
                    check(_nama + " ditolak", True)
            # EGM B1/B2: link ke leluhur akar + '..' sesudah symlink.
            os.symlink("/", Path(d) / "link-root")
            _deep = Path(d) / "deep"; _deep.mkdir()
            os.symlink(_deep, Path(d) / "sub-link")
            for _nama, _fn in (
                ("P59 link ke / etc", lambda: slice_file(
                    str(Path(d) / "link-root" / "etc" / "passwd"))),
                ("P59 dotdot sesudah symlink", lambda: slice_file(
                    str(Path(d) / "sub-link" / ".." / "rahasia.txt"))),
            ):
                try:
                    _fn()
                    check(_nama + " harus ditolak", False)
                except ValueError:
                    check(_nama + " ditolak", True)
            check("P59 reguler tempdir sah",
                  slice_file(str(_rahasia)).strip() == "RAHASIA")
        if hasattr(os, "mkfifo"):
            _fifo = Path(d) / "fifo-p59"
            os.mkfifo(_fifo)
            try:
                slice_file(str(_fifo))
                check("P59 slice FIFO harus ditolak", False)
            except ValueError:
                check("P59 slice FIFO ditolak tanpa menggantung", True)
    print(f"self-test: OK ({len(checks)} pemeriksaan: iris + gagal-keras "
          "+ bukti + peta + hash rubrik + acak konflik)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("spec", nargs="?", help="berkas spesifikasi JSON")
    ap.add_argument("-o", "--output", help="berkas keluaran paket")
    ap.add_argument("--sentinels", action="store_true",
                    help="sisipkan sentinel anti-korupsi tempelan Q1(a) "
                         "(§17.1); manifest ditulis di samping -o sebagai "
                         "packet_manifest.json, atau ke --manifest-out, "
                         "atau (tanpa -o/--manifest-out) ke "
                         "packet_manifest.json di direktori kerja")
    ap.add_argument("--manifest-out", default=None,
                    help="berkas keluaran packet_manifest.json")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.spec:
        ap.error("butuh spesifikasi JSON (atau --self-test)")
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    if args.sentinels:
        spec["sentinels"] = True
    packet, manifest = build_with_manifest(spec)
    if args.output:
        Path(args.output).write_text(packet, encoding="utf-8")
    else:
        sys.stdout.write(packet)
    # M-12 fix4: manifest ditulis bila paket BERSENTINEL — dari mana pun
    # sentinel diminta (flag --sentinels ATAU spec["sentinels"]). Dulu
    # syaratnya `args.sentinels and manifest["sentinel"]`, jadi spec
    # {"sentinels": true} tanpa flag membangun paket bersentinel TANPA
    # manifest (dibuang diam-diam); run_judge atas paket itu selalu
    # paket-korup karena manifest tidak ditulis ulang. Manifest adalah
    # catatan atas apa yang dibangun — bila sentinel ada, manifest
    # HARUS ada; tidak ada jalur yang membuangnya diam-diam.
    if manifest["sentinel"]:
        if args.manifest_out:
            Path(args.manifest_out).write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2),
                encoding="utf-8")
            print(f"manifest: {args.manifest_out}", file=sys.stderr)
        elif args.output:
            jalur = tulis_manifest(manifest, args.output)
            print(f"manifest: {jalur}", file=sys.stderr)
        else:
            # M-2 fix1: --sentinels tanpa -o/--manifest-out (paket ke
            # stdout) TIDAK BOLEH membuang manifest diam-diam — paket
            # tanpa manifest lolos pemeriksaan gema di run_judge.
            # Manifest ditulis ke packet_manifest.json di direktori
            # kerja dengan pesan stderr yang jelas.
            jalur = Path("packet_manifest.json")
            jalur.write_text(json.dumps(manifest, ensure_ascii=False,
                                        indent=2), encoding="utf-8")
            print(f"manifest: {jalur} (ditulis di direktori kerja — "
                  "tanpa -o/--manifest-out, manifest TIDAK dibuang)",
                  file=sys.stderr)
    h = hashlib.sha256(packet.encode("utf-8")).hexdigest()
    print(f"paket: {len(packet)} karakter, sha256 {h[:12]}…", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
