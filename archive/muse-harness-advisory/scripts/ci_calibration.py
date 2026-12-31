#!/usr/bin/env python3
"""CI set calibration judge-harness v1.3.

Run at EVERY change prompt, rubric, or model (pattern general: set
calibration in CI every prompt/rubric/model change). One command,
exit non-zero if exists that fail — no "pass partial".

Step:
  1. Self-test all script harness in SCRIPTS_SELF_TEST (including
     review_gate, locus_index, canary_shadow,
     attribution_score).
  2. Validation schema entire case calibration (run_calibration.load_cases).
  3. Wake up one packet per case (run_calibration.build_case_packet).
  4. Preflight on packet example: input preflight built from packet
     result step 3 — bundle_files = all packet (scan injection
     on content that will is seen judge) + map CHG-01 -> test calibration.
     HONEST: number "tests" in input this = count packet calibration that
     built (N), NOT claim result test — preflight in here check
     arithmetic internal + scan injection, not mengklaim test pass.
  5. If --verdicts given: count metric + threshold §10
     (run_calibration.score + thresholds); exit non-zero if exists threshold
     that fail. Without --verdicts, threshold §10 NOT is judged (recorded
     explicit) — CI not fabricate verdict.

Usage:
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
    """Timeout each script in step_self_tests (second).

    fix17: can is set through env CI_SELFTEST_SCRIPT_TIMEOUT; value env
    not number / <= 0 using default. Default 900 — rise from 300:
    run_judge --self-test dibunuh Exact 300 second three times in battery
    fix16 run 2 when load (step 12 A+B through step this, step 16
    through run_ci in-process in script repro parent). 300 proven
    too strict when machine sibuk; 900 = 3x threshold 300 dtk that and
    12x time measured 75 dtk at load ~6 (see MANIFEST fix17)."""
    try:
        nilai = int(os.environ.get("CI_SELFTEST_SCRIPT_TIMEOUT", ""))
    except (TypeError, ValueError):
        return 900
    return nilai if nilai > 0 else 900


def _ringkas_output(teks, returncode):
    """Summary output self-test one script for diagnostik.

    Successful: line last (summary OK script). Fail: line
    cause (Error/timeout/FAIL, max 3 first, each max 500
    char from depan) + tail max 5 line, total max 2000 char —
    tail only can lose AssertionError that not in 10
    line last or in early line very long, and red
    battery without cause proven throw away one putaran full.
    """
    baris = [b.rstrip() for b in teks.strip().splitlines() if b.strip()]
    if not baris:
        return ""
    if returncode == 0:
        return baris[-1]
    # Window in around match, not 500 char from depan:
    # cause in end line giant first missing total.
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
        # Piece tail, not cause: cause in depan retained.
        gabung = gabung[:2000]
    return gabung


def _cetak_penyebab_gagal(rep, label, abaikan=()):
    """Cetak cause each step fail to stderr; return its line.

    Called after EVERY run_ci in self_test, not only run
    first: flake in run to-2..6 first only appear as assertion
    generic ("CI full -> exit 0") without script its cause.
    Step that its failure indeed is hoped run that (e.g..
    validation_case at run case-empty, threshold_§10 at run
    blocker-pass) skipped through `abaikan` so that self-test healthy
    not print FAIL to stderr and mengacaukan pemindai
    caller; failure script never can ignored.
    """
    tercetak = []
    langkah = rep.get("langkah", {}) if isinstance(rep, dict) else {}
    for nama, isi in langkah.get("self_test_skrip", {}).items():
        if not isi.get("lolos"):
            tercetak.append(
                f"self-test script GAGAL [{label}]: {nama}: "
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
    """Step 1: self-test all script. Return (ok, {nama: (ok, output)})."""
    d = Path(scripts_dir) if scripts_dir else HERE
    results = {}
    timeout = _timeout_subtest()
    for name in SCRIPTS_SELF_TEST:
        try:
            proc = subprocess.run([sys.executable, str(d / f"{name}.py"), "--self-test"],
                                  capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            # fix17: timeout No longer men-crash entire CI with
            # traceback — recorded per script as fail with message
            # timeout explicit (load machine, not regression), and
            # script other remain run. Caller (compare stage())
            # mark stage this as timeout from message this.
            results[name] = (False,
                             f"timeout: {name} --self-test exceed {timeout} second "
                             f"— load machine, not regression; naikkan via "
                             f"CI_SELFTEST_SCRIPT_TIMEOUT")
            continue
        results[name] = (proc.returncode == 0,
                         _ringkas_output(proc.stdout + proc.stderr,
                                         proc.returncode))
    return all(ok for ok, _ in results.values()), results


def step_cases(cases_dir=None):
    """Step 2: validation schema case. Return (ok, cases, errors)."""
    criteria = run_calibration.load_criteria()
    cases, errors = run_calibration.load_cases(
        str(cases_dir) if cases_dir else str(run_calibration.CASES_DIR), criteria)
    return not errors, cases, errors


def step_build_packets(cases, outdir):
    """Step 3: wake up packet per case. Return list path packet.
    T-47 (v1.4 fix2): map name -> case_id (peta-paket.json) written
    separate in directory sibling packet (T-57, v1.4 fix4) — NOT
    Ever is sent to judge. Caller that using directory
    temporary MUST call run_calibration.bersihkan_map_package
    its after (F-EGM-1, v1.4 fix5): directory sibling made Outside
    directory packet so that TemporaryDirectory not its cleaning."""
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for case in cases:
        paths.append(str(run_calibration.build_case_packet(case, out)))
    run_calibration.tulis_peta_paket(out, cases)
    return paths


def step_preflight_sample(packet_paths):
    """Step 4: preflight on packet example. Return result preflight."""
    n = len(packet_paths)
    data = {
        "tests": {"passed": n, "failed": 0, "skipped": 0, "xfail": 0, "total": n},
        "change_test_map": [{"change": "CHG-01",
                             "tests": [f"calibration {n}/{n} packet built"]}],
        "bundle_files": packet_paths,
    }
    return preflight.run(data)


def step_thresholds(cases, verdicts_path):
    """Step 5: score + threshold §10 from file verdicts. Return
    (ok, rows, metrics, threshold_list) or (None, ...) if no verdicts.
    F-5 (S2.10b, v1.4 fix12b): file verdicts missing/broken or verdicts
    bertipe wrong -> ValueError clean (not traceback FileNotFoundError
    or AttributeError from score())."""
    if not verdicts_path:
        return None, None, None, None
    try:
        verdicts = json.loads(Path(verdicts_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"file verdicts cannot read: {exc}") from exc
    rows, metrics = run_calibration.score(cases, verdicts)
    th = run_calibration.thresholds(metrics)
    return all(t["lolos"] for t in th), rows, metrics, th


def run_ci(cases_dir=None, verdicts_path=None, scripts_dir=None):
    """Run all step CI. Return (exit_code, report)."""
    report = {"langkah": {}}
    ok1, st_results = step_self_tests(scripts_dir)
    report["langkah"]["self_test_skrip"] = {
        name: {"lolos": ok, "baris_terakhir": out}
        for name, (ok, out) in st_results.items()}
    if not ok1:
        report["hasil"] = "FAIL in self-test script"
        return 1, report

    ok2, cases, errors = step_cases(cases_dir)
    comp = {}
    for c in cases:
        comp[c["class"]] = comp.get(c["class"], 0) + 1
    report["langkah"]["validasi_kasus"] = {"lolos": ok2, "jumlah": len(cases),
                                          "komposisi": comp, "error": errors}
    if not ok2:
        report["hasil"] = "FAIL in validation schema case"
        return 1, report

    # F-1 (v1.4 fix12b): 0 case = gate vakum — CI must not LOLOS
    # if no any case that is judged (directory empty,
    # --cases menunjuk directory that wrong, file *.yaml missing).
    # Threshold §10 also must not pass vakum on 0 case (see
    # thresholds() in run_calibration.py: completeness 0/0 fail).
    if not cases:
        report["langkah"]["validasi_kasus"]["lolos"] = False
        report["langkah"]["validasi_kasus"]["error"] = [
            "no case calibration: 0 file *.yaml"]
        report["hasil"] = "FAIL: no case calibration (0 case)"
        return 1, report

    # F-EGM-1 (v1.4 fix5): directory sibling map (<tmpdir>-map) made
    # Outside TemporaryDirectory by write_map_package, so that
    # pembersihan automatic temp dir NOT its touch. Bersihkan
    # explicit in finally — all path exit (including return dini
    # when preflight fail) must closing leak this.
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
                report["hasil"] = "FAIL in preflight on packet example"
                return 1, report
    finally:
        if d is not None:
            run_calibration.bersihkan_peta_paket(d)

    try:
        ok5, rows, metrics, th = step_thresholds(cases, verdicts_path)
    except ValueError as exc:
        # F-5 (S2.10b, v1.4 fix12b): file verdicts missing/broken or
        # verdicts bertipe wrong -> FAIL clean, not traceback.
        # pass False must: without that _cetak_cause_fail silent and
        # run verdicts-broken not terbedakan from without-verdicts.
        report["langkah"]["ambang_§10"] = {
            "dinilai": False, "lolos": False, "alasan": str(exc)}
        report["hasil"] = f"GAGAL in threshold §10: {exc}"
        return 1, report
    if ok5 is None:
        report["langkah"]["ambang_§10"] = {
            "dinilai": False,
            "alasan": "no --verdicts — threshold §10 not is judged, "
                      "CI not fabricate verdict"}
    else:
        report["langkah"]["ambang_§10"] = {
            "dinilai": True, "lolos": ok5, "metrik": metrics,
            "ambang": [{t["metrik"]: t["nilai"], "lolos": t["lolos"]} for t in th]}
        if not ok5:
            report["hasil"] = "FAIL in threshold §10"
            return 1, report
    report["hasil"] = "LOLOS"
    return 0, report


def self_test():
    import hashlib
    checks = []

    def check(name, cond):
        assert cond, name
        checks.append(name)

    # CI full on canvas real (only read + temp dir) -> LOLOS.
    code, rep = run_ci()
    # fix17 + diagnostik: cetak cause each failure to stderr
    # Before assertion, after EVERY run_ci below (not only
    # run first) — terutama message timeout explicit from
    # step_self_tests, so that caller (compare stage()) can
    # mark stage this as timeout load, not regression, and
    # flake run to-2..6 not appear as assertion generic only.
    _cetak_penyebab_gagal(rep, "run_ci#1")
    check("CI full -> exit 0", code == 0)
    check("CI full -> result LOLOS", rep["hasil"] == "LOLOS")
    check("CI full -> all self-test script registered pass",
          len(rep["langkah"]["self_test_skrip"]) == len(SCRIPTS_SELF_TEST)
          and all(v["lolos"] for v in rep["langkah"]["self_test_skrip"].values()))
    check("CI full -> 102 case valid",
          rep["langkah"]["validasi_kasus"]["jumlah"] == 102)
    check("CI full -> 102 packet built",
          rep["langkah"]["bangun_paket"]["jumlah"] == 102)
    check("CI full -> preflight example pass",
          rep["langkah"]["preflight_contoh"]["lolos"] is True)
    check("CI full -> threshold §10 not is judged without verdicts",
          rep["langkah"]["ambang_§10"]["dinilai"] is False)

    # Threshold §10 is judged if --verdicts given: verdicts perfect -> LOLOS.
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
        _cetak_penyebab_gagal(rep2, "run_ci#2 verdicts perfect")
        check("CI + verdicts perfect -> exit 0", code2 == 0)
        check("CI + verdicts perfect -> threshold pass",
              rep2["langkah"]["ambang_§10"]["lolos"] is True)
        check("CI + verdicts perfect -> escape 0/36",
              rep2["langkah"]["ambang_§10"]["metrik"]["escape_rate"] == "0/36")
        # One blocker pass -> threshold fail -> exit non-zero.
        flawed = dict(perfect)
        flawed["CAL-001"] = {"verdict": "VALID", "blockers": [], "dokumen": []}
        vf2 = Path(d) / "verdicts-flawed.json"
        vf2.write_text(json.dumps(flawed, ensure_ascii=False), encoding="utf-8")
        code3, rep3 = run_ci(verdicts_path=str(vf2))
        _cetak_penyebab_gagal(rep3, "run_ci#3 blocker pass",
                              abaikan=("ambang_§10",))
        check("CI + 1 blocker pass -> exit non-zero", code3 != 0)
        check("CI + 1 blocker pass -> result mention threshold §10",
              "threshold §10" in rep3["hasil"])

    # F-1 (v1.4 fix12b): CI on directory case Empty -> FAIL exit
    # non-zero (not LOLOS vakum).
    with tempfile.TemporaryDirectory() as d:
        code_e, rep_e = run_ci(cases_dir=d)
        _cetak_penyebab_gagal(rep_e, "run_ci#4 case empty",
                              abaikan=("validasi_kasus",))
        check("F-1: CI 0 case -> exit non-zero", code_e != 0)
        check("F-1: CI 0 case -> result mention 0 case",
              "0 case" in rep_e["hasil"])
    # F-5 (S2.10b): CI + --verdicts file missing -> FAIL clean.
    with tempfile.TemporaryDirectory() as d:
        code_m, rep_m = run_ci(verdicts_path=str(Path(d) / "tidak-ada.json"))
        _cetak_penyebab_gagal(rep_m, "run_ci#5 verdicts missing",
                              abaikan=("ambang_§10",))
        check("F-5 S2.10b: CI verdicts missing -> exit non-zero", code_m != 0)
        check("F-5 S2.10b: CI verdicts missing -> result mention threshold §10",
              "threshold §10" in rep_m["hasil"])

    # CI not touch runs.jsonl canvas.
    log = HERE.parent / "runs" / "runs.jsonl"
    before = hashlib.sha256(log.read_bytes()).hexdigest() if log.is_file() else None
    _code_r, _rep_r = run_ci()
    _cetak_penyebab_gagal(_rep_r, "run_ci#6 runs.jsonl")
    after = hashlib.sha256(log.read_bytes()).hexdigest() if log.is_file() else None
    check("CI not change runs.jsonl", before == after)

    # F-EGM-1: directory sibling map not leak from TemporaryDirectory.
    # F-EGM5-1 (v1.4 fix6): pembersihan sit in finally — if
    # step_build_packets throw after map written, sibling remain
    # dibersihkan (variant second finding that same).
    with tempfile.TemporaryDirectory() as d:
        try:
            step_build_packets(cases, d)
            peta_dir = Path(d).parent / (Path(d).name + "-peta")
            check("F-EGM-1: map made in directory sibling",
                  (peta_dir / "peta-paket.json").is_file())
            check("F-EGM-1: bersihkan_map_package delete map",
                  run_calibration.bersihkan_peta_paket(d) is True)
            check("F-EGM-1: directory sibling missing after dibersihkan",
                  not peta_dir.exists())
            check("F-EGM-1: bersihkan_map_package idempotent (no-op second)",
                  run_calibration.bersihkan_peta_paket(d) is False)
        finally:
            run_calibration.bersihkan_peta_paket(d)

    # fix17: timeout self-test nested env-configurable + recorded
    # explicit (not crash traceback). run_judge --self-test dibunuh
    # exact 300 dtk three times in battery fix16 run 2 when load.
    _env_lama_ci = dict(os.environ)
    try:
        os.environ.pop("CI_SELFTEST_SCRIPT_TIMEOUT", None)
        check("fix17 timeout subtest: without env -> default 900",
              _timeout_subtest() == 900)
        os.environ["CI_SELFTEST_SCRIPT_TIMEOUT"] = "60"
        check("fix17 timeout subtest: env number used",
              _timeout_subtest() == 60)
        os.environ["CI_SELFTEST_SCRIPT_TIMEOUT"] = "bukan-angka"
        check("fix17 timeout subtest: env not number -> default",
              _timeout_subtest() == 900)
        os.environ["CI_SELFTEST_SCRIPT_TIMEOUT"] = "0"
        check("fix17 timeout subtest: env <= 0 -> default",
              _timeout_subtest() == 900)
    finally:
        os.environ.clear()
        os.environ.update(_env_lama_ci)
    # Behavior timeout: env 1 second -> step_self_tests Back (not
    # throw TimeoutExpired), run_judge recorded fail with message
    # timeout explicit. Cheap: each script dead in ~1 second.
    os.environ["CI_SELFTEST_SCRIPT_TIMEOUT"] = "1"
    try:
        _ok_t, _res_t = step_self_tests()
        _msg_t = _res_t.get("run_judge", (True, ""))[1]
        check("fix17 step_self_tests timeout -> back, not crash",
              _ok_t is False and _res_t["run_judge"][0] is False)
        check("fix17 step_self_tests timeout -> message mention timeout + env",
              _msg_t.startswith("timeout:")
              and "CI_SELFTEST_SCRIPT_TIMEOUT" in _msg_t
              and "load machine" in _msg_t)
    finally:
        os.environ.clear()
        os.environ.update(_env_lama_ci)

    # Diagnostik: summary fail mempertahankan cause although
    # not line last; successful remain line last only.
    check("diagnostik concise successful = line last",
          _ringkas_output("early\nself-test: OK (x)\n", 0)
          == "self-test: OK (x)")
    _gagal = _ringkas_output(
        "Traceback\nAssertionError: macro 20k\ncetakan its after\n", 1)
    check("diagnostik concise fail load AssertionError + tail",
          "AssertionError: macro 20k" in _gagal
          and "cetakan its after" in _gagal)
    check("diagnostik concise fail truncated 2000 char",
          len(_ringkas_output("x" * 5000, 1)) == 2000)
    check("diagnostik concise empty remain empty",
          _ringkas_output("  \n", 1) == "")
    _rep_palsu = {"langkah": {
        "self_test_skrip": {"canary_shadow": {
            "lolos": False, "baris_terakhir": "AssertionError: macro"},
            "monitor": {"lolos": True, "baris_terakhir": "OK"}},
        "validasi_kasus": {"lolos": False, "error": ["case broken"]},
        "preflight_contoh": {"lolos": True, "check_gagal": []}}}
    # Tangkap stderr vector fail: self-test healthy must not
    # mengeluarkan FAIL false to stderr caller.
    _tangkap = io.StringIO()
    with contextlib.redirect_stderr(_tangkap):
        _tercetak = _cetak_penyebab_gagal(_rep_palsu, "uji")
    check("diagnostik cetak all cause fail labeled",
          len(_tercetak) == 2
          and "canary_shadow" in _tercetak[0] and "[uji]" in _tercetak[0]
          and "case broken" in _tercetak[1]
          and _tercetak[1].startswith("validation_case FAIL")
          and _tangkap.getvalue().count("GAGAL") == 2)
    check("diagnostik cause far from tail remain retained",
          "AssertionError: far" in _ringkas_output(
              "AssertionError: far\n" + "pengisi\n" * 20, 1))
    check("diagnostik cause line giant remain retained",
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
    check("diagnostik threshold §10 fail printed",
          len(_ambang_tercetak) == 1
          and _tangkap.getvalue().count("GAGAL") == 1)
    check("diagnostik step is hoped-fail not printed",
          _abaikan_tercetak == [])
    check("diagnostik rep clean not print what-what",
          _bersih_tercetak == [])
    check("diagnostik cause in end line giant retained",
          "AssertionError: end" in _ringkas_output(
              "x" * 5000 + " AssertionError: end\n", 1))
    _rep_rusak = {"langkah": {"ambang_§10": {
        "dinilai": False, "lolos": False, "alasan": "verdicts broken"}}}
    _tangkap = io.StringIO()
    with contextlib.redirect_stderr(_tangkap):
        _rusak_tercetak = _cetak_penyebab_gagal(_rep_rusak, "uji")
    check("diagnostik threshold verdicts-broken printed",
          len(_rusak_tercetak) == 1
          and "verdicts broken" in _rusak_tercetak[0])

    print(f"self-test: OK (ci_calibration: {len(checks)} inspection — "
          f"self-test script, case, packet, preflight, threshold §10)")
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
            print(f"self-test script: {'all pass' if not gagal else 'GAGAL: ' + ', '.join(gagal)}")
            # fix17: cetak cause each script that fail (including
            # message timeout explicit) so that visible in output CLI.
            for _g in gagal:
                print(f"  {_g}: {isi[_g]['baris_terakhir']}")
        elif nama == "validasi_kasus":
            print(f"validation case: {isi['jumlah']} case "
                  f"(composition {isi['komposisi']}) — "
                  f"{'lolos' if isi['lolos'] else 'GAGAL: ' + str(isi['error'])}")
        elif nama == "bangun_paket":
            print(f"build packet: {isi['jumlah']} packet calibration written")
        elif nama == "preflight_contoh":
            print(f"preflight example: {'lolos' if isi['lolos'] else 'GAGAL: ' + str(isi['check_gagal'])}")
        elif nama == "ambang_§10":
            if isi["dinilai"]:
                print(f"threshold §10: metric {isi['metrik']} — "
                      f"{'lolos' if isi['lolos'] else 'GAGAL'}")
            else:
                print(f"threshold §10: {isi['alasan']}")
    print(f"CI calibration: {rep['hasil']}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
