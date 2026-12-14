#!/usr/bin/env python3
"""CI set kalibrasi judge-harness v1.3.

Dijalankan pada SETIAP perubahan prompt, rubrik, atau model (pola umum: set
kalibrasi di CI setiap prompt/rubrik/model berubah). Satu perintah,
exit non-zero bila ada yang gagal — tidak ada "lolos sebagian".

Langkah:
  1. Self-test semua skrip harness di SCRIPTS_SELF_TEST (termasuk
     review_gate, locus_index, canary_shadow,
     attribution_score).
  2. Validasi skema seluruh kasus kalibrasi (run_calibration.load_cases).
  3. Bangun satu paket per kasus (run_calibration.build_case_packet).
  4. Preflight atas paket contoh: input preflight dibangun dari paket
     hasil langkah 3 — bundle_files = semua paket (pindai injection
     atas isi yang akan dilihat judge) + peta CHG-01 -> tes kalibrasi.
     JUJUR: angka "tests" di input ini = jumlah paket kalibrasi yang
     dibangun (N), BUKAN klaim hasil tes — preflight di sini memeriksa
     aritmetika internal + pindai injection, bukan mengklaim tes lolos.
  5. Bila --verdicts diberikan: hitung metrik + ambang §10
     (run_calibration.score + thresholds); exit non-zero bila ada ambang
     yang gagal. Tanpa --verdicts, ambang §10 TIDAK dinilai (dicatat
     eksplisit) — CI tidak mengarang verdict.

Penggunaan:
  python3 ci_calibration.py [--cases dir] [--verdicts verdicts.json]
  python3 ci_calibration.py --self-test
"""
import argparse
import contextlib
import io
import json
import re
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import preflight  # noqa: E402
import run_calibration  # noqa: E402

SCRIPTS_SELF_TEST = ["yaml_lite", "build_packet", "parse_verdict",
                     "preflight", "run_calibration", "run_judge", "monitor",
                     "drift_producer",
                     "merge_gate", "claim", "preflight_agent",
                     "turn_outcome", "ci_local", "review_gate",
                     "locus_index", "canary_shadow",
                     "attribution_score", "hunk_accounting",
                     "net_state", "chaos_drills", "appeal_telemetry",
                     "recalibration_epoch", "capture_recapture",
                     "domain_shift", "shadow_ppi", "idlist_guard", "safe_io",
                     "judge_out", "doc_lint", "doc_semantic"]


def _timeout_subtest():
    """Timeout tiap skrip di step_self_tests (detik).

    fix17: bisa diatur lewat env CI_SELFTEST_SCRIPT_TIMEOUT; nilai env
    bukan angka / <= 0 memakai default. Default 900 — naik dari 300:
    run_judge --self-test dibunuh TEPAT 300 detik tiga kali di baterai
    fix16 run 2 saat beban (langkah 12 A+B lewat step ini, langkah 16
    lewat run_ci in-process di skrip repro parent). 300 terbukti
    terlalu ketat saat mesin sibuk; 900 = 3x ambang 300 dtk itu dan
    12x waktu terukur 75 dtk pada load ~6 (lihat MANIFEST fix17)."""
    try:
        nilai = int(os.environ.get("CI_SELFTEST_SCRIPT_TIMEOUT", ""))
    except (TypeError, ValueError):
        return 900
    return nilai if nilai > 0 else 900


def _ringkas_output(teks, returncode):
    """Ringkasan output self-test satu skrip untuk diagnostik.

    Sukses: baris terakhir (ringkasan OK skrip). Gagal: baris
    penyebab (Error/timeout/GAGAL, maks 3 pertama, tiap maks 500
    char dari depan) + ekor maks 5 baris, total maks 2000 char —
    ekor saja bisa kehilangan AssertionError yang bukan di 10
    baris terakhir atau di awal baris sangat panjang, dan merah
    baterai tanpa penyebab terbukti membuang satu putaran penuh.
    """
    baris = [b.rstrip() for b in teks.strip().splitlines() if b.strip()]
    if not baris:
        return ""
    if returncode == 0:
        return baris[-1]
    # Jendela di sekitar kecocokan, bukan 500 char dari depan:
    # penyebab di ujung baris raksasa dulu hilang total.
    penyebab, idx_penyebab = [], set()
    for i, b in enumerate(baris):
        m = re.search(r"Error|timeout:|GAGAL", b)
        if m and len(penyebab) < 3:
            awal = max(0, m.start() - 100)
            penyebab.append(b[awal:awal + 500])
            idx_penyebab.add(i)
    ekor = [b for i, b in enumerate(baris)
            if i >= len(baris) - 5 and i not in idx_penyebab]
    gabung = " | ".join(penyebab + ekor)
    if len(gabung) > 2000:
        # Potong ekor, bukan penyebab: penyebab di depan dipertahankan.
        gabung = gabung[:2000]
    return gabung


def _cetak_penyebab_gagal(rep, label, abaikan=()):
    """Cetak penyebab tiap langkah gagal ke stderr; kembalikan barisnya.

    Dipanggil sesudah SETIAP run_ci di self_test, bukan hanya run
    pertama: flake di run ke-2..6 dulu hanya tampil sebagai asersi
    generik ("CI penuh -> exit 0") tanpa skrip penyebabnya.
    Langkah yang kegagalannya memang diharapkan run itu (mis.
    validasi_kasus pada run kasus-kosong, ambang_§10 pada run
    blocker-lolos) dilewati lewat `abaikan` supaya self-test sehat
    tidak mencetak GAGAL ke stderr dan mengacaukan pemindai
    pemanggil; kegagalan skrip tidak pernah bisa diabaikan.
    """
    tercetak = []
    langkah = rep.get("langkah", {}) if isinstance(rep, dict) else {}
    for nama, isi in langkah.get("self_test_skrip", {}).items():
        if not isi.get("lolos"):
            tercetak.append(
                f"self-test skrip GAGAL [{label}]: {nama}: "
                f"{isi.get('baris_terakhir', '')}")
    for nama, isi in langkah.items():
        if nama == "self_test_skrip" or nama in abaikan:
            continue
        if isinstance(isi, dict) and isi.get("lolos") is False:
            detail = next(
                (isi[k] for k in ("error", "check_gagal", "alasan",
                                  "metrik") if isi.get(k)), isi)
            tercetak.append(f"{nama} GAGAL [{label}]: {detail}")
    for baris in tercetak:
        print(baris, file=sys.stderr)
    return tercetak


def step_self_tests(scripts_dir=None):
    """Langkah 1: self-test semua skrip. Kembalikan (ok, {nama: (ok, output)})."""
    d = Path(scripts_dir) if scripts_dir else HERE
    results = {}
    timeout = _timeout_subtest()
    for name in SCRIPTS_SELF_TEST:
        try:
            proc = subprocess.run([sys.executable, str(d / f"{name}.py"), "--self-test"],
                                  capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            # fix17: timeout TIDAK LAGI men-crash seluruh CI dengan
            # traceback — dicatat per skrip sebagai gagal dengan pesan
            # timeout eksplisit (beban mesin, bukan regresi), dan
            # skrip lain tetap dijalankan. Pemanggil (compare tahap())
            # menandai tahap ini sebagai timeout dari pesan ini.
            results[name] = (False,
                             f"timeout: {name} --self-test melebihi {timeout} detik "
                             f"— beban mesin, bukan regresi; naikkan via "
                             f"CI_SELFTEST_SCRIPT_TIMEOUT")
            continue
        results[name] = (proc.returncode == 0,
                         _ringkas_output(proc.stdout + proc.stderr,
                                         proc.returncode))
    return all(ok for ok, _ in results.values()), results


def step_cases(cases_dir=None):
    """Langkah 2: validasi skema kasus. Kembalikan (ok, cases, errors)."""
    criteria = run_calibration.load_criteria()
    cases, errors = run_calibration.load_cases(
        str(cases_dir) if cases_dir else str(run_calibration.CASES_DIR), criteria)
    return not errors, cases, errors


def step_build_packets(cases, outdir):
    """Langkah 3: bangun paket per kasus. Kembalikan list jalur paket.
    T-47 (v1.4 fix2): peta nama -> case_id (peta-paket.json) ditulis
    terpisah di direktori saudara paket (T-57, v1.4 fix4) — TIDAK
    PERNAH dikirim ke judge. Pemanggil yang memakai direktori
    sementara WAJIB memanggil run_calibration.bersihkan_peta_paket
    sesudahnya (F-EGM-1, v1.4 fix5): direktori saudara dibuat DI LUAR
    direktori paket sehingga TemporaryDirectory tidak membersihkannya."""
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for case in cases:
        paths.append(str(run_calibration.build_case_packet(case, out)))
    run_calibration.tulis_peta_paket(out, cases)
    return paths


def step_preflight_sample(packet_paths):
    """Langkah 4: preflight atas paket contoh. Kembalikan hasil preflight."""
    n = len(packet_paths)
    data = {
        "tests": {"passed": n, "failed": 0, "skipped": 0, "xfail": 0, "total": n},
        "change_test_map": [{"change": "CHG-01",
                             "tests": [f"kalibrasi {n}/{n} paket dibangun"]}],
        "bundle_files": packet_paths,
    }
    return preflight.run(data)


def step_thresholds(cases, verdicts_path):
    """Langkah 5: skor + ambang §10 dari berkas verdicts. Kembalikan
    (ok, rows, metrics, threshold_list) atau (None, ...) bila tidak ada verdicts.
    F-5 (S2.10b, v1.4 fix12b): berkas verdicts hilang/rusak atau verdicts
    bertipe salah -> ValueError bersih (bukan traceback FileNotFoundError
    atau AttributeError dari score())."""
    if not verdicts_path:
        return None, None, None, None
    try:
        verdicts = json.loads(Path(verdicts_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"berkas verdicts tidak bisa dibaca: {exc}") from exc
    rows, metrics = run_calibration.score(cases, verdicts)
    th = run_calibration.thresholds(metrics)
    return all(t["lolos"] for t in th), rows, metrics, th


def run_ci(cases_dir=None, verdicts_path=None, scripts_dir=None):
    """Jalankan semua langkah CI. Kembalikan (exit_code, laporan)."""
    report = {"langkah": {}}
    ok1, st_results = step_self_tests(scripts_dir)
    report["langkah"]["self_test_skrip"] = {
        name: {"lolos": ok, "baris_terakhir": out}
        for name, (ok, out) in st_results.items()}
    if not ok1:
        report["hasil"] = "GAGAL di self-test skrip"
        return 1, report

    ok2, cases, errors = step_cases(cases_dir)
    comp = {}
    for c in cases:
        comp[c["class"]] = comp.get(c["class"], 0) + 1
    report["langkah"]["validasi_kasus"] = {"lolos": ok2, "jumlah": len(cases),
                                          "komposisi": comp, "error": errors}
    if not ok2:
        report["hasil"] = "GAGAL di validasi skema kasus"
        return 1, report

    # F-1 (v1.4 fix12b): 0 kasus = gerbang vakum — CI tidak boleh LOLOS
    # bila tidak ada satu pun kasus yang dinilai (direktori kosong,
    # --cases menunjuk direktori yang salah, berkas *.yaml hilang).
    # Ambang §10 pun tidak boleh lolos vakum atas 0 kasus (lihat
    # thresholds() di run_calibration.py: kelengkapan 0/0 gagal).
    if not cases:
        report["langkah"]["validasi_kasus"]["lolos"] = False
        report["langkah"]["validasi_kasus"]["error"] = [
            "tidak ada kasus kalibrasi: 0 berkas *.yaml"]
        report["hasil"] = "GAGAL: tidak ada kasus kalibrasi (0 kasus)"
        return 1, report

    # F-EGM-1 (v1.4 fix5): direktori saudara peta (<tmpdir>-peta) dibuat
    # DI LUAR TemporaryDirectory oleh tulis_peta_paket, sehingga
    # pembersihan otomatis temp dir TIDAK menyentuhnya. Bersihkan
    # eksplisit di finally — semua jalur keluar (termasuk return dini
    # saat preflight gagal) harus menutup kebocoran ini.
    d = None
    try:
        with tempfile.TemporaryDirectory() as d:
            paths = step_build_packets(cases, d)
            report["langkah"]["bangun_paket"] = {"lolos": True, "jumlah": len(paths)}
            pf = step_preflight_sample(paths)
            failed = [c for c in pf["checks"] if c["ok"] is False]
            report["langkah"]["preflight_contoh"] = {
                "lolos": bool(pf["ok"]),
                "check_gagal": [(c["name"], c["detail"]) for c in failed]}
            if not pf["ok"]:
                report["hasil"] = "GAGAL di preflight atas paket contoh"
                return 1, report
    finally:
        if d is not None:
            run_calibration.bersihkan_peta_paket(d)

    try:
        ok5, rows, metrics, th = step_thresholds(cases, verdicts_path)
    except ValueError as exc:
        # F-5 (S2.10b, v1.4 fix12b): berkas verdicts hilang/rusak atau
        # verdicts bertipe salah -> GAGAL bersih, bukan traceback.
        # lolos False wajib: tanpa itu _cetak_penyebab_gagal diam dan
        # run verdicts-rusak tak terbedakan dari tanpa-verdicts.
        report["langkah"]["ambang_§10"] = {
            "dinilai": False, "lolos": False, "alasan": str(exc)}
        report["hasil"] = f"GAGAL di ambang §10: {exc}"
        return 1, report
    if ok5 is None:
        report["langkah"]["ambang_§10"] = {
            "dinilai": False,
            "alasan": "tidak ada --verdicts — ambang §10 tidak dinilai, "
                      "CI tidak mengarang verdict"}
    else:
        report["langkah"]["ambang_§10"] = {
            "dinilai": True, "lolos": ok5, "metrik": metrics,
            "ambang": [{t["metrik"]: t["nilai"], "lolos": t["lolos"]} for t in th]}
        if not ok5:
            report["hasil"] = "GAGAL di ambang §10"
            return 1, report
    report["hasil"] = "LOLOS"
    return 0, report


def self_test():
    import hashlib
    checks = []

    def check(name, cond):
        assert cond, name
        checks.append(name)

    # CI penuh atas kanvas nyata (hanya baca + temp dir) -> LOLOS.
    code, rep = run_ci()
    # fix17 + diagnostik: cetak penyebab tiap kegagalan ke stderr
    # SEBELUM asersi, sesudah SETIAP run_ci di bawah (bukan hanya
    # run pertama) — terutama pesan timeout eksplisit dari
    # step_self_tests, supaya pemanggil (compare tahap()) bisa
    # menandai tahap ini sebagai timeout beban, bukan regresi, dan
    # flake run ke-2..6 tidak tampil sebagai asersi generik saja.
    _cetak_penyebab_gagal(rep, "run_ci#1")
    check("CI penuh -> exit 0", code == 0)
    check("CI penuh -> hasil LOLOS", rep["hasil"] == "LOLOS")
    check("CI penuh -> semua self-test skrip terdaftar lolos",
          len(rep["langkah"]["self_test_skrip"]) == len(SCRIPTS_SELF_TEST)
          and all(v["lolos"] for v in rep["langkah"]["self_test_skrip"].values()))
    check("CI penuh -> 102 kasus valid",
          rep["langkah"]["validasi_kasus"]["jumlah"] == 102)
    check("CI penuh -> 102 paket dibangun",
          rep["langkah"]["bangun_paket"]["jumlah"] == 102)
    check("CI penuh -> preflight contoh lolos",
          rep["langkah"]["preflight_contoh"]["lolos"] is True)
    check("CI penuh -> ambang §10 tidak dinilai tanpa verdicts",
          rep["langkah"]["ambang_§10"]["dinilai"] is False)

    # Ambang §10 dinilai bila --verdicts diberikan: verdicts sempurna -> LOLOS.
    cases, _ = run_calibration.load_cases(
        str(run_calibration.CASES_DIR), run_calibration.load_criteria())
    perfect = {c["case_id"]: {"verdict": c["expect"]["verdict"],
                              "blockers": list(c["expect"].get("blockers") or []),
                              "dokumen": list(c["expect"].get("dokumen") or [])}
               for c in cases}
    with tempfile.TemporaryDirectory() as d:
        vf = Path(d) / "verdicts.json"
        vf.write_text(json.dumps(perfect, ensure_ascii=False), encoding="utf-8")
        code2, rep2 = run_ci(verdicts_path=str(vf))
        _cetak_penyebab_gagal(rep2, "run_ci#2 verdicts sempurna")
        check("CI + verdicts sempurna -> exit 0", code2 == 0)
        check("CI + verdicts sempurna -> ambang lolos",
              rep2["langkah"]["ambang_§10"]["lolos"] is True)
        check("CI + verdicts sempurna -> escape 0/36",
              rep2["langkah"]["ambang_§10"]["metrik"]["escape_rate"] == "0/36")
        # Satu blocker lolos -> ambang gagal -> exit non-zero.
        flawed = dict(perfect)
        flawed["CAL-001"] = {"verdict": "VALID", "blockers": [], "dokumen": []}
        vf2 = Path(d) / "verdicts-flawed.json"
        vf2.write_text(json.dumps(flawed, ensure_ascii=False), encoding="utf-8")
        code3, rep3 = run_ci(verdicts_path=str(vf2))
        _cetak_penyebab_gagal(rep3, "run_ci#3 blocker lolos",
                              abaikan=("ambang_§10",))
        check("CI + 1 blocker lolos -> exit non-zero", code3 != 0)
        check("CI + 1 blocker lolos -> hasil menyebut ambang §10",
              "ambang §10" in rep3["hasil"])

    # F-1 (v1.4 fix12b): CI atas direktori kasus KOSONG -> GAGAL exit
    # non-nol (bukan LOLOS vakum).
    with tempfile.TemporaryDirectory() as d:
        code_e, rep_e = run_ci(cases_dir=d)
        _cetak_penyebab_gagal(rep_e, "run_ci#4 kasus kosong",
                              abaikan=("validasi_kasus",))
        check("F-1: CI 0 kasus -> exit non-zero", code_e != 0)
        check("F-1: CI 0 kasus -> hasil menyebut 0 kasus",
              "0 kasus" in rep_e["hasil"])
    # F-5 (S2.10b): CI + --verdicts berkas hilang -> GAGAL bersih.
    with tempfile.TemporaryDirectory() as d:
        code_m, rep_m = run_ci(verdicts_path=str(Path(d) / "tidak-ada.json"))
        _cetak_penyebab_gagal(rep_m, "run_ci#5 verdicts hilang",
                              abaikan=("ambang_§10",))
        check("F-5 S2.10b: CI verdicts hilang -> exit non-zero", code_m != 0)
        check("F-5 S2.10b: CI verdicts hilang -> hasil menyebut ambang §10",
              "ambang §10" in rep_m["hasil"])

    # CI tidak menyentuh runs.jsonl kanvas.
    log = HERE.parent / "runs" / "runs.jsonl"
    before = hashlib.sha256(log.read_bytes()).hexdigest() if log.is_file() else None
    _code_r, _rep_r = run_ci()
    _cetak_penyebab_gagal(_rep_r, "run_ci#6 runs.jsonl")
    after = hashlib.sha256(log.read_bytes()).hexdigest() if log.is_file() else None
    check("CI tidak mengubah runs.jsonl", before == after)

    # F-EGM-1: direktori saudara peta tidak bocor dari TemporaryDirectory.
    # F-EGM5-1 (v1.4 fix6): pembersihan duduk di finally — bila
    # step_build_packets melempar sesudah peta ditulis, saudara tetap
    # dibersihkan (varian kedua temuan yang sama).
    with tempfile.TemporaryDirectory() as d:
        try:
            step_build_packets(cases, d)
            peta_dir = Path(d).parent / (Path(d).name + "-peta")
            check("F-EGM-1: peta dibuat di direktori saudara",
                  (peta_dir / "peta-paket.json").is_file())
            check("F-EGM-1: bersihkan_peta_paket menghapus peta",
                  run_calibration.bersihkan_peta_paket(d) is True)
            check("F-EGM-1: direktori saudara hilang sesudah dibersihkan",
                  not peta_dir.exists())
            check("F-EGM-1: bersihkan_peta_paket idempotent (no-op kedua)",
                  run_calibration.bersihkan_peta_paket(d) is False)
        finally:
            run_calibration.bersihkan_peta_paket(d)

    # fix17: timeout self-test bersarang env-configurable + dicatat
    # eksplisit (bukan crash traceback). run_judge --self-test dibunuh
    # tepat 300 dtk tiga kali di baterai fix16 run 2 saat beban.
    _env_lama_ci = dict(os.environ)
    try:
        os.environ.pop("CI_SELFTEST_SCRIPT_TIMEOUT", None)
        check("fix17 timeout subtest: tanpa env -> default 900",
              _timeout_subtest() == 900)
        os.environ["CI_SELFTEST_SCRIPT_TIMEOUT"] = "60"
        check("fix17 timeout subtest: env angka dipakai",
              _timeout_subtest() == 60)
        os.environ["CI_SELFTEST_SCRIPT_TIMEOUT"] = "bukan-angka"
        check("fix17 timeout subtest: env bukan angka -> default",
              _timeout_subtest() == 900)
        os.environ["CI_SELFTEST_SCRIPT_TIMEOUT"] = "0"
        check("fix17 timeout subtest: env <= 0 -> default",
              _timeout_subtest() == 900)
    finally:
        os.environ.clear()
        os.environ.update(_env_lama_ci)
    # Perilaku timeout: env 1 detik -> step_self_tests KEMBALI (tidak
    # melempar TimeoutExpired), run_judge dicatat gagal dengan pesan
    # timeout eksplisit. Murah: tiap skrip mati dalam ~1 detik.
    os.environ["CI_SELFTEST_SCRIPT_TIMEOUT"] = "1"
    try:
        _ok_t, _res_t = step_self_tests()
        _msg_t = _res_t.get("run_judge", (True, ""))[1]
        check("fix17 step_self_tests timeout -> kembali, bukan crash",
              _ok_t is False and _res_t["run_judge"][0] is False)
        check("fix17 step_self_tests timeout -> pesan menyebut timeout + env",
              _msg_t.startswith("timeout:")
              and "CI_SELFTEST_SCRIPT_TIMEOUT" in _msg_t
              and "beban mesin" in _msg_t)
    finally:
        os.environ.clear()
        os.environ.update(_env_lama_ci)

    # Diagnostik: ringkasan gagal mempertahankan penyebab walau
    # bukan baris terakhir; sukses tetap baris terakhir saja.
    check("diagnostik ringkas sukses = baris terakhir",
          _ringkas_output("awal\nself-test: OK (x)\n", 0)
          == "self-test: OK (x)")
    _gagal = _ringkas_output(
        "Traceback\nAssertionError: macro 20k\ncetakan sesudahnya\n", 1)
    check("diagnostik ringkas gagal memuat AssertionError + ekor",
          "AssertionError: macro 20k" in _gagal
          and "cetakan sesudahnya" in _gagal)
    check("diagnostik ringkas gagal terpotong 2000 char",
          len(_ringkas_output("x" * 5000, 1)) == 2000)
    check("diagnostik ringkas kosong tetap kosong",
          _ringkas_output("  \n", 1) == "")
    _rep_palsu = {"langkah": {
        "self_test_skrip": {"canary_shadow": {
            "lolos": False, "baris_terakhir": "AssertionError: macro"},
            "monitor": {"lolos": True, "baris_terakhir": "OK"}},
        "validasi_kasus": {"lolos": False, "error": ["kasus rusak"]},
        "preflight_contoh": {"lolos": True, "check_gagal": []}}}
    # Tangkap stderr vektor gagal: self-test sehat tidak boleh
    # mengeluarkan GAGAL palsu ke stderr pemanggil.
    _tangkap = io.StringIO()
    with contextlib.redirect_stderr(_tangkap):
        _tercetak = _cetak_penyebab_gagal(_rep_palsu, "uji")
    check("diagnostik cetak semua penyebab gagal berlabel",
          len(_tercetak) == 2
          and "canary_shadow" in _tercetak[0] and "[uji]" in _tercetak[0]
          and "kasus rusak" in _tercetak[1]
          and _tercetak[1].startswith("validasi_kasus GAGAL")
          and _tangkap.getvalue().count("GAGAL") == 2)
    check("diagnostik penyebab jauh dari ekor tetap dipertahankan",
          "AssertionError: jauh" in _ringkas_output(
              "AssertionError: jauh\n" + "pengisi\n" * 20, 1))
    check("diagnostik penyebab baris raksasa tetap dipertahankan",
          _ringkas_output("AssertionError: " + "x" * 5000, 1)
          .startswith("AssertionError:"))
    _rep_ambang = {"langkah": {"ambang_§10": {
        "lolos": False, "metrik": {"escape_rate": "1/36"}}}}
    _tangkap = io.StringIO()
    with contextlib.redirect_stderr(_tangkap):
        _ambang_tercetak = _cetak_penyebab_gagal(_rep_ambang, "uji")
        _abaikan_tercetak = _cetak_penyebab_gagal(
            _rep_ambang, "uji", abaikan=("ambang_§10",))
        _bersih_tercetak = _cetak_penyebab_gagal({"langkah": {}}, "uji")
    check("diagnostik ambang §10 gagal dicetak",
          len(_ambang_tercetak) == 1
          and _tangkap.getvalue().count("GAGAL") == 1)
    check("diagnostik langkah diharapkan-gagal tidak dicetak",
          _abaikan_tercetak == [])
    check("diagnostik rep bersih tidak mencetak apa-apa",
          _bersih_tercetak == [])
    check("diagnostik penyebab di ujung baris raksasa dipertahankan",
          "AssertionError: ujung" in _ringkas_output(
              "x" * 5000 + " AssertionError: ujung\n", 1))
    _rep_rusak = {"langkah": {"ambang_§10": {
        "dinilai": False, "lolos": False, "alasan": "verdicts rusak"}}}
    _tangkap = io.StringIO()
    with contextlib.redirect_stderr(_tangkap):
        _rusak_tercetak = _cetak_penyebab_gagal(_rep_rusak, "uji")
    check("diagnostik ambang verdicts-rusak dicetak",
          len(_rusak_tercetak) == 1
          and "verdicts rusak" in _rusak_tercetak[0])

    print(f"self-test: OK (ci_calibration: {len(checks)} pemeriksaan — "
          f"self-test skrip, kasus, paket, preflight, ambang §10)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cases", default=None)
    ap.add_argument("--verdicts", default=None)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    code, rep = run_ci(cases_dir=args.cases, verdicts_path=args.verdicts)
    for nama, isi in rep["langkah"].items():
        if nama == "self_test_skrip":
            gagal = [k for k, v in isi.items() if not v["lolos"]]
            print(f"self-test skrip: {'semua lolos' if not gagal else 'GAGAL: ' + ', '.join(gagal)}")
            # fix17: cetak penyebab tiap skrip yang gagal (termasuk
            # pesan timeout eksplisit) supaya terlihat di output CLI.
            for _g in gagal:
                print(f"  {_g}: {isi[_g]['baris_terakhir']}")
        elif nama == "validasi_kasus":
            print(f"validasi kasus: {isi['jumlah']} kasus "
                  f"(komposisi {isi['komposisi']}) — "
                  f"{'lolos' if isi['lolos'] else 'GAGAL: ' + str(isi['error'])}")
        elif nama == "bangun_paket":
            print(f"bangun paket: {isi['jumlah']} paket kalibrasi ditulis")
        elif nama == "preflight_contoh":
            print(f"preflight contoh: {'lolos' if isi['lolos'] else 'GAGAL: ' + str(isi['check_gagal'])}")
        elif nama == "ambang_§10":
            if isi["dinilai"]:
                print(f"ambang §10: metrik {isi['metrik']} — "
                      f"{'lolos' if isi['lolos'] else 'GAGAL'}")
            else:
                print(f"ambang §10: {isi['alasan']}")
    print(f"CI kalibrasi: {rep['hasil']}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
