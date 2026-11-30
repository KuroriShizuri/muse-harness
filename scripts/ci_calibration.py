#!/usr/bin/env python3
"""CI set kalibrasi judge-harness v1.3.

Dijalankan pada SETIAP perubahan prompt, rubrik, atau model (promptfoo rec:
set kalibrasi di CI setiap prompt/rubrik/model berubah). Satu perintah,
exit non-zero bila ada yang gagal — tidak ada "lolos sebagian".

Langkah:
  1. Self-test semua skrip harness (yaml_lite, build_packet,
     parse_verdict, preflight, run_calibration, run_judge, monitor).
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
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import preflight  # noqa: E402
import run_calibration  # noqa: E402

SCRIPTS_SELF_TEST = ["yaml_lite", "build_packet", "parse_verdict",
                     "preflight", "run_calibration", "run_judge", "monitor"]


def step_self_tests(scripts_dir=None):
    """Langkah 1: self-test semua skrip. Kembalikan (ok, {nama: (ok, output)})."""
    d = Path(scripts_dir) if scripts_dir else HERE
    results = {}
    for name in SCRIPTS_SELF_TEST:
        proc = subprocess.run([sys.executable, str(d / f"{name}.py"), "--self-test"],
                              capture_output=True, text=True, timeout=300)
        results[name] = (proc.returncode == 0,
                         (proc.stdout + proc.stderr).strip().splitlines()[-1]
                         if (proc.stdout + proc.stderr).strip() else "")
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
    (ok, rows, metrics, threshold_list) atau (None, ...) bila tidak ada verdicts."""
    if not verdicts_path:
        return None, None, None, None
    verdicts = json.loads(Path(verdicts_path).read_text(encoding="utf-8"))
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

    ok5, rows, metrics, th = step_thresholds(cases, verdicts_path)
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
    check("CI penuh -> exit 0", code == 0)
    check("CI penuh -> hasil LOLOS", rep["hasil"] == "LOLOS")
    check("CI penuh -> 7 self-test skrip lolos",
          all(v["lolos"] for v in rep["langkah"]["self_test_skrip"].values()))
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
        check("CI + 1 blocker lolos -> exit non-zero", code3 != 0)
        check("CI + 1 blocker lolos -> hasil menyebut ambang §10",
              "ambang §10" in rep3["hasil"])

    # CI tidak menyentuh runs.jsonl kanvas.
    log = HERE.parent / "runs" / "runs.jsonl"
    before = hashlib.sha256(log.read_bytes()).hexdigest() if log.is_file() else None
    run_ci()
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
