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
  battery: [str] — angka baterai, hasil run langsung (opsional)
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
    ID bukti ini (diperiksa parse_verdict.py).
  change_test_map: [{change, tests, note}] — peta perubahan -> tes (v1.2).
    change: ID perubahan (mis. CHG-01); tests: [str] (boleh kosong — slot
    kosong dirender eksplisit "TIDAK ADA TES", bukan disembunyikan).
  rubric: str — path berkas rubric_v1.2.yaml (opsional; default
    ../references/rubric_v1.2.yaml relatif terhadap skrip ini). SHA-256
    rubrik dihitung dan ditulis ke paket; judge wajib mengutip hash itu
    di outputnya (diperiksa parse_verdict.py).
  conflicts: [{id, title, sources, note}] — konflik terbuka terstruktur
    (v1.2). sources diacak dengan conflict_seed (dicatat di paket).
  conflict_seed: int — seed pengacakan urutan sumber konflik (default 0).
  open_items: [str] — konflik terbuka bebas (opsional; bentuk lama,
    tetap didukung; bila conflicts ada, keduanya dirender).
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
import random
import re
import sys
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


def slice_file(path, start=None, end=None):
    text = Path(path).read_text(encoding="utf-8")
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
    return True


def rubric_sha256(path=None):
    p = Path(path) if path else DEFAULT_RUBRIC
    if not p.is_file():
        raise ValueError(f"berkas rubrik tidak ditemukan: {p}")
    return p.name, hashlib.sha256(p.read_bytes()).hexdigest()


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
        if tests:
            lines.append(f"- {change} → tes: {', '.join(str(t) for t in tests)}{note}")
        else:
            lines.append(f"- {change} → TIDAK ADA TES{note}")
    return lines


def build(spec):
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
            if Path(_bf).is_dir():
                raise ValueError(f"battery_file adalah direktori: {_bf!r}")
            battery = [ln.rstrip() for ln in
                       Path(_bf).read_text(encoding="utf-8").splitlines()
                       if ln.strip()]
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
    return "\n".join(out)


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
        assert "PAKET UJI" in pkt
        assert "1. X benar." in pkt
        assert "2. Y salah." not in pkt, "iris akhir gagal: seksi B ikut terambil"
        assert "golden 7/7" in pkt
        assert "Rubrik: rubric_v1.2.yaml sha256 " in pkt, "hash rubrik tidak dirender"
        # T-58 (v1.4 fix7): H-1 ada di SEMUA paket yang dibangun —
        # termasuk spec minimal tanpa questions (jalur produksi).
        assert H1_HEADING in pkt and H1_RULE in pkt, "seksi H-1 hilang dari paket"
        pkt_min = build({"title": "T-MINIMAL"})
        assert H1_HEADING in pkt_min and H1_RULE in pkt_min, "spec minimal tanpa questions harus tetap memuat H-1"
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
            assert not hilang, f"kesesuaian H-1 gagal: {sisi} kehilangan {hilang}"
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
            assert harap[0] in hilang_rusak, (
                f"vektor negatif {nama} tidak hidup: helper melaporkan "
                f"{hilang_rusak}, harap {harap}")
        assert "\n" not in H1_RULE, "H1_RULE harus satu kalimat (tanpa newline)"
        # klaim palsu "sama kalimatnya" tidak boleh kembali: bukan di
        # paragraf pengiriman §5, bukan di bullet H-1 SKILL.md, bukan di
        # docstring modul ini. (Komentar H1_RULE tentang pertanyaan (2)
        # kalibrasi diperbarui fix11: H1_RULE dulu verbatim teks Q2 lama,
        # kini ditambah kualifikasi "(bila tidak ada cacat lain)" (T-70)
        # sehingga tidak lagi verbatim — lihat komentar H1_RULE.)
        pengiriman = rubrik[akhir:rubrik.index("\n\n", akhir)]
        assert "sama kalimatnya" not in pengiriman, "klaim 'sama kalimatnya' kembali di §5"
        skill = (HERE.parent / "SKILL.md").read_text(encoding="utf-8")
        b_awal = skill.index("- **Aturan tingkat bukti H-1")
        b_akhir = skill.index("\n- **", b_awal)
        assert "sama kalimatnya" not in skill[b_awal:b_akhir], "klaim 'sama kalimatnya' kembali di SKILL.md"
        assert "sama kalimatnya" not in __doc__, "klaim 'sama kalimatnya' kembali di docstring build_packet.py"
        # battery_file menggantikan battery (mekanis, tanpa ketik ulang)
        bf = Path(d) / "battery.txt"
        bf.write_text("konsistensi 42/0\n", encoding="utf-8")
        pkt2 = build({"title": "T", "battery": ["SALAH 0/0"],
                      "battery_file": str(bf)})
        assert "konsistensi 42/0" in pkt2 and "SALAH 0/0" not in pkt2
        # marker hilang harus gagal keras
        try:
            build({"title": "T", "sections": [{"file": str(f), "start": "## TIDAK ADA"}]})
        except ValueError:
            pass
        else:
            raise AssertionError("marker hilang tidak gagal")
        # (a) bukti: cap 600 + penanda potong; id duplikat/jenis salah gagal
        assert truncate_evidence("x" * 600, "EV-01") == "x" * 600
        potong = truncate_evidence("y" * 601, "EV-02")
        assert potong.endswith("[dipotong, lihat EV-02-full]") and len(potong) == 600 + len(" [dipotong, lihat EV-02-full]")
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
        assert "EV-01 [tes] sumber: run — golden 7/7" in pkt3
        assert "[dipotong, lihat EV-02-full]" in pkt3
        assert "CHG-01 → tes: golden" in pkt3
        assert "CHG-02 → TIDAK ADA TES" in pkt3
        # (f) pengacakan konflik: deterministik + seed dicatat
        src = ["A", "B", "C", "D"]
        assert shuffle_sources(src, 7) == shuffle_sources(src, 7)
        assert shuffle_sources(src, 7) != src or len(src) == 1
        pkt4 = build({"title": "T", "conflict_seed": 7,
                      "conflicts": [{"id": "CONF-1", "title": "X vs Y",
                                     "sources": src, "note": "putuskan"}]})
        assert "seed konflik: 7" in pkt4
        assert "CONF-1: X vs Y" in pkt4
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
             {"title": "T", "battery": 123}, "nilai bukan daftar/string"),
            ("battery-null",
             {"title": "T", "battery": None}, "nilai bukan daftar/string"),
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
                assert _frag in str(exc), (
                    f"M-1 {_nama}: pesan {exc} tidak memuat {_frag!r}")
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
            ("battery-[123]", {"title": "T", "battery": [123]}, "123"),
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
            assert _frag in _pkt, f"M-1 {_nama}: paket tidak memuat {_frag!r}"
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
        for _k in ("context", "battery", "open_items", "questions"):
            _m1_bigint.append((f"{_k}-bigint", {"title": "T", _k: _big},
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
                assert _frag in _pkt, (
                    f"M-1 fix25a {_nama}: paket tidak memuat {_frag!r}")
        # N-1: sources "abc" dirender per karakter di kedua bahasa.
        _pkt_n1 = build({"title": "T",
                         "conflicts": [{"id": "C1", "sources": "abc"}]})
        assert "sumber: b" in _pkt_n1 and "sumber: c" in _pkt_n1
        # conflict_seed 7.0 deterministik; urutan sumbernya sama dengan
        # seed 7 (header paket mencetak seed apa adanya — "7.0" vs "7" —
        # jadi yang dibandingkan hanya baris sumber, bukan seluruh paket).
        _p_a = build({"title": "T", "conflict_seed": 7.0,
                      "conflicts": [{"id": "C1", "sources": ["A", "B", "C", "D"]}]})
        _p_b = build({"title": "T", "conflict_seed": 7,
                      "conflicts": [{"id": "C1", "sources": ["A", "B", "C", "D"]}]})
        _s_a = [ln for ln in _p_a.splitlines() if ln.strip().startswith("sumber:")]
        _s_b = [ln for ln in _p_b.splitlines() if ln.strip().startswith("sumber:")]
        assert _s_a == _s_b, "seed 7.0 harus mengacak sama dengan seed 7"
        assert build({"title": "T", "conflict_seed": 7.0,
                      "conflicts": [{"id": "C1", "sources": ["A", "B", "C", "D"]}]}) == _p_a
    print("self-test: OK (iris + gagal-keras + bukti + peta + hash rubrik + acak konflik)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("spec", nargs="?", help="berkas spesifikasi JSON")
    ap.add_argument("-o", "--output", help="berkas keluaran paket")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.spec:
        ap.error("butuh spesifikasi JSON (atau --self-test)")
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    packet = build(spec)
    if args.output:
        Path(args.output).write_text(packet, encoding="utf-8")
    else:
        sys.stdout.write(packet)
    h = hashlib.sha256(packet.encode("utf-8")).hexdigest()
    print(f"paket: {len(packet)} karakter, sha256 {h[:12]}…", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
