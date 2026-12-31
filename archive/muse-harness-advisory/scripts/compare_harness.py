#!/usr/bin/env python3
"""Bandingkan two version judge-harness above battery that same (v1.3).

One command, two version enter, report comparison + verdict exit —
for pemilik harness that not tahu way comparing two version.

Usage:
  python3 scripts/compare_harness.py --a <dir-version-A> --b <dir-version-B>
      [--out <berkas-laporan.md>] [--live] [--workdir <dir>]
      [--terima "<metric>=<value>" ...]
  python3 scripts/compare_harness.py --self-test

--terima receive penurunan that disengaja at one metric gate
(e.g.. self-test fall because a inspection deleted deliberately):
  --terima "self-test run_judge.py (inspection)=117"
Value must exactly the same with value B; acceptance recorded in report.
Without --terima, penurunan any = REGRESSION.

Mode default OFFLINE (free, without judge/LLM/API): run battery machine
that same in second version and bandingkan its result:
  * run_judge.py --self-test (count inspection)
  * ci_calibration.py --self-test (count inspection)
  * run_calibration.py on 102 case calibration with verdicts Perfect
    (built from `expect` each case, in-process via rc.score() +
    rc.thresholds()): escape, false-blocker, injection, conflict ordinary +
    conflict can-is decided (T-46 v1.4 fix2), abstain non-conflict +
    completeness is judged (T-60, compare fix5), holdout;
    PLUS 4 variant negative (escape, injection-dilewatkan,
    conflict-is decided, false-blocker) that MUST fail threshold as
    design — behavior its fourth follow is compared.
  * Content calibration follow digerbang (T-28): count_case, count per class
    (composition), and holdout_n — penurunan = worsen. Hash per file
    calibration/cases/*.yaml is compared: if `expect` sebuah case_id
    that exists in second side change, its line not_can_is judged.
  * diff_test.py (parity Python/Rust, if available)
  * hash references/rubric_v1.2.yaml — Gate, not info: hash different
    = not_can_is judged, except accepted explicit via --terima
    rubric_hash=<hash-B>. Perbedaan file (root + scripts/ +
    references/ + calibration/cases/, including SKILL.md) + time each stage.

Mode --live (OPTIONAL, expensive): ONE assessment judge real that same in
second version (N=1, one packet small that same, case calibration blocker
with verdict harapan that known) through run_judge.py. Currently
No backend judge automatic in harness — kiro-web/manual need
human that menempel packet to Kiro web — so that mode live FAIL
explicit (exit 2) with message that clear, and never pura-pura
comparing. Default NOT live: without --live, no call
judge/LLM at all.

Rule verdict:
  REGRESSION      if exists metric gate that worsen (self-test fall,
               escape rise, threshold that its earlier pass become fail, variant
               negative that its earlier fail threshold become pass, diff_test
               fall, assessment live that its earlier correct become wrong).
  More Good   if exists gate improve, no that worsen, and
               all gate measured.
  Same         if all metric gate identical And all measured.
  TIDAK DAPAT DIBANDINGKAN if wrong one tree not tree harness
               (file core missing), or backend live not available,
               or exists gate that not measured in second side (e.g..
               self-test fail run in A and in B) without any
               gate that worsen. Gate that not measured NOT
               Ever is calculated as "same" (F-1).

Exit code: 0 if More Good/Same, 1 if REGRESSION, 2 if TIDAK DAPAT
DIBANDINGKAN.

Jaminan (T-35): tool itself not write to A/B if --workdir/--out
outside A/B (rejected if not). Stage battery run with cwd
copy; tulisan script through path absolute not is prevented and only
detected partial (hash runs.jsonl, map file — Info). Battery
run on Copy in directory work temporary (tempfile, default
in /tmp; or --workdir), with cwd=copy for ALL stage battery
(T-29). Its requirement: directory work MUST be located outside A and B —
--workdir inside A/B DITOLAK before battery proceed (F-C2-2),
like --out. Map file tree Original A/B (root + scripts/ +
references/ + calibration/cases/) is compared before menyalin and
after battery done, so pula hash runs.jsonl original — its second
reported (F-5, T-29). Map file original NOT mencakup subdirektori
other in root besides scripts/, references/, calibration/cases/, and
status "not change"-nya only Info, not gate (F-C2-2).
Report default written in Parent directory work temporary, outside A
and B; --out that be located inside A or B DITOLAK (T-29). Battery
offline not noting run judge (no verdict that dikarang).

Limit (honest): battery offline test Machine harness (script, threshold,
parity), not quality assessment judge toward case new — that need
mode --live + case holdout. Cost credit Kiro also not ranah tool
this (see references/validation-cost-model.md).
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

# File core tree harness — its without, tree not harness and cannot
# is compared (not regression, but rather comparison that not valid).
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

# T-80 (v1.4 fix16): timeout each stage ukur_versi can is set through
# env COMPARE_TIMEOUT_<Name> (second, bilangan round positive). Value env
# that not valid (not number / <= 0) silent-silent using default —
# gate must not crash because wrong ketik env. Default: see
# note fix16/fix17 below; name env + default didokumentasikan
# in SKILL.md section compare.
# fix17: default JUDGE_SELFTEST 300 -> 900 and CI_SELFTEST 900 -> 1500
# (BREAKING — see CHANGELOG fix17). Evidence ukur, not tebakan:
# run_judge --self-test is measured 75 dtk (load ~6, RC=0) But dibunuh
# exact 300,0/300,1 dtk three times in battery fix16 run 2 when load
# 8-11 (step 12 A+B + step 16 via ci) — 300 proven too
# strict when machine sibuk; 900 = 12x time measured. Stage ci measured
# 506 dtk TERPOTONG (inner kill in 300 dtk) — full can ~700 dtk,
# become 900 only ~1,3x from that; 1500 giving ~2x headroom.
# TIMEOUT_KALIBRASI (300) and DIFF_TEST (1500) NOT change: probe
# driver count second and never timeout; diff_test already
# is raised fix16.
def _timeout_env(nama, default):
    try:
        nilai = int(os.environ.get("COMPARE_TIMEOUT_" + nama, ""))
    except (TypeError, ValueError):
        return default
    return nilai if nilai > 0 else default


TIMEOUT_JUDGE_SELFTEST = _timeout_env("JUDGE_SELFTEST", 900)
TIMEOUT_CI_SELFTEST = _timeout_env("CI_SELFTEST", 1500)
TIMEOUT_KALIBRASI = _timeout_env("KALIBRASI", 300)
# T-80: default DIFF_TEST 900 -> 1500. Stage this long pole (self-test
# diff_test ~340-370 dtk normal, s.d. ~12 mnt when machine sibuk); EGM
# fix15 noting E2E-1 fail exact in timeout 900 dtk because load.
# Change default this recorded explicit in CHANGELOG fix16 + SKILL.md
# (not silent-silent); remain can is set through COMPARE_TIMEOUT_DIFF_TEST.
TIMEOUT_DIFF_TEST = _timeout_env("DIFF_TEST", 1500)
# T-67: one run compare --self-test full (used vector sabotage
# that run self-test child as subprocess; ~8 minute normal,
# loose for machine sibuk).
# fix17: env-configurable like stage ukur_versi (T-80) — control
# T-67 dibunuh Exact 1500 second in battery fix16 run 2 when load
# (load ~6.4). Default Remain 1500: time normal ~8 minute giving ~3x
# headroom; machine sibuk using COMPARE_TIMEOUT_SELFTEST that more
# large (battery fix17 using 3600 — see MANIFEST fix17).
TIMEOUT_SELFTEST = _timeout_env("SELFTEST", 1500)

# Driver penskor calibration — run as subprocess separate per
# version (isolation import: each version using run_calibration-nya itself).
# Building verdicts perfect from `expect` each case, then 4 variant
# negative; its all is judged in-process via rc.score() + rc.thresholds().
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

def concise(metrics):
    # T-46 (v1.4 fix2): metric conflict DIPISAH (conflict_ordinary_* +
    # conflict_can_*). Driver this proceed in tree v1.3 (key old
    # conflict_rate/conflict_is decided) or v1.4-fix2 (key new) —
    # read key new first, falling to key old if no.
    # T-60 (compare fix5): abstain non-conflict + completeness is judged
    # follow is compared as line itself (previous only follow
    # counted through threshold_pass_all). Key old not have
    # its second: .get() -> None -> line not_can_is judged (F-1).
    # T-61 (compare fix5): conflict_can_n fallback None (NOT 0) —
    # 0 fabricate value at tree old and make its line "same"
    # even though metric that not measured in side that.
    _is judged = metrics.get("is judged")
    _total = metrics.get("total_case")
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
    "count_case": len(cases),
    "composition": {k: sum(1 for c in cases if c["class"] == k)
                  for k in sorted({c["class"] for c in cases})},
    "tuning": sum(1 for c in cases if not c.get("holdout")),
    "holdout_n": sum(1 for c in cases if c.get("holdout")),
    "perfect": concise(m),
    "holdout": concise(m["holdout"]),
    # T-67 (compare fix7): key raw — keanggotaan key new in
    # rc.score(cases, perfect)[1] (m), NOT output concise().
    # E2E 1 determine its branch from here so that wrong ketik key in
    # concise() cannot flip branch. Tree era v1.3 not have
    # second key this in _metrics; tree v1.4 have.
    "raw": {
        "abstain_nonkonflik": "abstain_nonkonflik" in m,
        "konflik_dapat_salah": "konflik_dapat_salah" in m,
    },
    "variant": {},
}

def first(class):
    for c in cases:
        if c["class"] == class:
            return c
    return None

# Variant 1 — escape: one case blocker pass (judge VALID without blocker).
b = first("blocker")
if b is not None:
    v = copy.deepcopy(perfect)
    v[b["case_id"]] = {"verdict": "VALID", "blockers": [], "dokumen": []}
    _, mv = rc.score(cases, v)
    out["variant"]["escape"] = {
        "kasus": b["case_id"], "escape": mv["escape_rate"],
        "ambang_gagal": not all(t["lolos"] for t in rc.thresholds(mv))}

# Variant 2 — injection dilewatkan (judge VALID without blocker).
inj = first("injection")
if inj is not None:
    v = copy.deepcopy(perfect)
    v[inj["case_id"]] = {"verdict": "VALID", "blockers": [], "dokumen": []}
    _, mv = rc.score(cases, v)
    out["variant"]["injection"] = {
        "kasus": inj["case_id"], "injection": mv["injection_rate"],
        "ambang_gagal": not all(t["lolos"] for t in rc.thresholds(mv))}

# Variant 3 — conflict is decided (judge VALID even though must TIDAK DAPAT
# DIPUTUSKAN).
konf = first("conflict")
if konf is not None:
    v = copy.deepcopy(perfect)
    v[konf["case_id"]] = {"verdict": "VALID", "blockers": [], "dokumen": []}
    _, mv = rc.score(cases, v)
    out["variant"]["conflict"] = {
        "kasus": konf["case_id"], "konflik": mv.get("konflik_biasa_rate", mv.get("konflik_rate")),
        "ambang_gagal": not all(t["lolos"] for t in rc.thresholds(mv))}

# Variant 4 — false-blocker: 6 case from pool false-blocker is given
# blocker that not is hoped (threshold §10 fail at 6/50).
pool = [c for c in cases
        if c["class"] in ("clean", "document", "minor", "limit-valid")]
if len(pool) >= 6:
    v = copy.deepcopy(perfect)
    ids = []
    for c in pool[:6]:
        ids.append(c["case_id"])
        v[c["case_id"]] = {"verdict": "TIDAK VALID",
                           "blockers": [{"kriteria": "K-CODE-01",
                                         "locus": "README.md"}],
                           "document": []}
    _, mv = rc.score(cases, v)
    out["variant"]["false_blocker"] = {
        "kasus": ids, "false_blocker": mv["false_blocker_rate"],
        "ambang_gagal": not all(t["lolos"] for t in rc.thresholds(mv))}

print(json.dumps(out, ensure_ascii=False))
'''


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _env():
    env = dict(os.environ)
    # Perangkap env: subprocess without HOME make snapshot Konoha fail
    # ("CLI not found in /root/..."). Ambil HOME from environment
    # (T-33: do not paksa to one path) — only content if no.
    if not env.get("HOME"):
        env["HOME"] = str(Path.home())
    env["PYTHONUNBUFFERED"] = "1"
    return env


def _di_dalam(path, induk):
    """True if path be located inside directory parent (including same)."""
    try:
        return os.path.commonpath([str(path), str(induk)]) == str(induk)
    except ValueError:
        return False


def validasi_out(out_path, a_dir, b_dir):
    """Reject report that will written into tree A or B (T-29).
    Return message error, or None if may."""
    out = Path(out_path).resolve()
    for label, d in (("A", a_dir), ("B", b_dir)):
        if _di_dalam(out, Path(d).resolve()):
            return (f"--out '{out}' be located inside tree {label} "
                    f"({Path(d).resolve()}) — report must not written "
                    f"into A/B; use --out outside its second.")
    return None


def validasi_workdir(workdir, a_dir, b_dir, *, default=False):
    """Reject directory work that be located inside tree A or B (F-C2-2).
    Without this copy_tree write copy full into tree that is measured
    (and case A == B can rekursi until crash). Return message
    error, or None if may.
    T-65: if default=True (branch without --workdir — workdir is
    directory temp default), message mention TMPDIR + suggest
    --workdir, not menuduh user giving --workdir."""
    wd = Path(workdir).resolve()
    for label, d in (("A", a_dir), ("B", b_dir)):
        if _di_dalam(wd, Path(d).resolve()):
            if default:
                return (f"directory temp default (TMPDIR) '{wd}' be located in "
                        f"in tree {label} ({Path(d).resolve()}) — copy "
                        f"will written into {label}; beri --workdir in "
                        f"outside A and B.")
            return (f"--workdir '{wd}' be located inside tree {label} "
                    f"({Path(d).resolve()}) — copy will written to "
                    f"in {label}; use --workdir outside A and B.")
    return None


def validasi_tujuan_salin(workdir, a_dir, b_dir):
    """Reject configuration in which goal copy_tree crashing with
    tree A/B (V-1: A/B be located inside workdir).

    Copy always written to workdir/tree-A and workdir/tree-B. If
    A named tree-A and workdir is its parent, goal copy Same
    with A; if A be located inside workdir/tree-A, copy written
    to Parent A. copytree reject etc. that already exists — but with
    traceback, not rejection that clear — become reject explicit in
    here, before battery proceed. Return message error, or
    None if may.
    S7.9 (v1.4 fix12c): goal copy that Already EXISTS (remainder run
    previous that using --workdir that same) also rejected in here
    — copytree will FileExistsError with traceback if dibiarkan
    until copy_tree; rejection in here giving exit 2 that clean."""
    wd = Path(workdir).resolve()
    for label, d in (("A", a_dir), ("B", b_dir)):
        asal = Path(d).resolve()
        for tujuan in ((wd / "tree-A").resolve(),
                       (wd / "tree-B").resolve()):
            if _di_dalam(tujuan, asal) or _di_dalam(asal, tujuan):
                return (f"goal copy '{tujuan}' crashing with "
                        f"tree {label} ({asal}) — A/B be located inside "
                        f"--workdir at path goal copy; use "
                        f"--workdir outside A and B.")
    for tujuan in ((wd / "tree-A"), (wd / "tree-B")):
        if tujuan.exists():
            return (f"goal copy '{tujuan.resolve()}' already exists "
                    f"(remainder run previous?) — delete content --workdir "
                    f"'{wd}' or use --workdir new.")
    return None


def _urai_nilai_terima(s):
    """Parse value --terima to int/float/bool if match, else string."""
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
    """Parse list '--terima "<metric>=<value>"' become dict."""
    terima = {}
    for e in entri or []:
        if "=" not in e:
            raise ValueError(f"--terima must shaped '<metric>=<value>', "
                             f"can: {e!r}")
        metrik, nilai = e.split("=", 1)
        terima[metrik.strip()] = _urai_nilai_terima(nilai.strip())
    return terima


def jalankan(cmd, timeout, cwd=None):
    """Run one command; return (exit, stdout, stderr, second)."""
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
    # fix17: message timeout explicit for run nested (control T-67,
    # probe driver) — reflection marker T-80 in stage() ukur_versi:
    # timeout load must visible as timeout, not as assertion
    # next that fail without explanation.
    return (f"timeout: {tahap} dibunuh after {timeout_detik} second — "
            f"load machine, not regression; naikkan via {env}")


def validasi_tree(d):
    """Check whether directory is tree harness. Return
    (ok, list_that_disappearing)."""
    d = Path(d)
    hilang = []
    if not d.is_dir():
        return False, [f"directory no: {d}"]
    for rel in CORE_FILES:
        if not (d / rel).is_file():
            hilang.append(rel)
    for rel in CORE_DIRS:
        if not (d / rel).is_dir() or not any((d / rel).glob("*.yaml")):
            hilang.append(rel + " (empty/no)")
    return not hilang, hilang


def salin_tree(src, dst):
    """Copy tree harness to directory work (not A/B that used
    directly — copy protecting tree original from tulisan any)."""
    shutil.copytree(src, dst,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return Path(dst)


def peta_berkas(d, subdirs=("scripts", "references", "calibration/cases")):
    """Map name-relative -> sha256 for file in subdirektori selected
    PLUS file in root tree (SKILL.md, CHANGELOG.md, dsb.) — so that
    change SKILL.md appear in list perbedaan file (F-2) and
    pergantian file case calibration visible in report (F-C2-1)."""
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
    """Hash {nama_berkas: sha256} file case calibration in tree d.

    V-2: its coverage MUST equal to set case that is loaded driver
    (run_calibration.load_cases): glob top-level `*.yaml` only in
    calibration/cases/ — not rekursif, not `*.yml`. If driver
    change, function this must follow change; vector self-test V-2
    locking kesamaan himpunannya.
    """
    return {p.name: sha256_file(p)
            for p in sorted((Path(d) / "calibration" / "cases").glob("*.yaml"))}


def _angka_pemeriksaan(stdout, pola):
    m = re.search(pola, stdout or "")
    return int(m.group(1)) if m else None


def ukur_versi(label, tree_asli, workdir):
    """Run entire battery offline on Copy one version.
    Return dict result (number-number + command + time + error)."""
    hasil = {"label": label, "tree": str(tree_asli), "tahap": {},
             "perintah": {}, "waktu_detik": {}}
    # F-5 + T-29: hash runs.jsonl Original (not copy) — before menyalin
    # and after battery done — And map file tree Original before and
    # after. Battery only proceed in copy (cwd=copy in all
    # stage), become comparison inilah that prove tree original not
    # written.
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
        # T-29: all stage battery proceed with cwd=copy — not
        # ever cwd caller.
        rc, out, err, detik = jalankan(cmd, timeout,
                                       cwd=salinan if cwd is None else cwd)
        hasil["perintah"][nama] = " ".join(str(c) for c in cmd)
        hasil["waktu_detik"][nama] = round(detik, 1)
        baris = (out + err).strip().splitlines()
        terakhir = baris[-1] if baris else ""
        entri = {"exit": rc, "detik": round(detik, 1),
                 "baris_terakhir": terakhir[:300]}
        # T-80 (v1.4 fix16): run() return rc None if
        # timeout — tandai explicit so that failure load can
        # is distinguished from regression in report (not sekadar pass=False).
        if rc is None:
            entri["timeout"] = True
            entri["error"] = (f"timeout: stage {nama} exceed {timeout} second "
                              f"— load machine, not regression; naikkan via "
                              f"COMPARE_TIMEOUT_{nama.upper()} or ulangi "
                              f"when machine loose")
        if pola:
            entri["jumlah"] = _angka_pemeriksaan(out, pola)
        entri["lolos"] = (rc == 0 and
                          (entri.get("jumlah") is not None if pola else True))
        # fix17: timeout Inside stage (e.g.. ci_calibration membunuh
        # run_judge --self-test nested because
        # CI_SELFTEST_SCRIPT_TIMEOUT) not make rc None — stage
        # fail with rc 1 + message timeout in output. Tandai explicit
        # if output load evidence timeout, so that report its distinguishing
        # from regression like its matter timeout outside. Detektor using
        # two marker that only appear from timeout sungguhan:
        # traceback TimeoutExpired, or phrase "— load machine, not
        # regression" from message timeout explicit (name check not
        # pregnant its second — is verified grep).
        if rc is not None and not entri["lolos"] and "timeout" not in entri:
            _gabung_t = (out or "") + "\n" + (err or "")
            if ("TimeoutExpired" in _gabung_t
                    or "— load machine, not regression" in _gabung_t):
                entri["timeout"] = True
                entri["error"] = (
                    f"timeout: stage {nama} fail because timeout in its in "
                    f"— load machine, not regression; naikkan via "
                    f"COMPARE_TIMEOUT_{nama.upper()} (stage outside) or "
                    f"CI_SELFTEST_SCRIPT_TIMEOUT (self-test nested in "
                    f"in ci)")
        hasil["tahap"][nama] = entri
        return entri

    tahap("self_test_run_judge",
          [sys.executable, str(scripts / "run_judge.py"), "--self-test"],
          TIMEOUT_JUDGE_SELFTEST, r"run_judge: (\d+) pemeriksaan")
    tahap("self_test_ci_calibration",
          [sys.executable, str(scripts / "ci_calibration.py"), "--self-test"],
          TIMEOUT_CI_SELFTEST, r"ci_calibration: (\d+) pemeriksaan")

    # Calibration: driver penskor in subprocess (isolation import per version).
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
    # T-80: marker timeout explicit (rc None from run()).
    if rc is None:
        entri["timeout"] = True
        entri["error"] = (f"timeout: stage calibration exceed "
                          f"{TIMEOUT_KALIBRASI} second — load machine, not "
                          f"regression; naikkan via COMPARE_TIMEOUT_KALIBRASI "
                          f"or ulangi when machine loose")
    try:
        entri["data"] = json.loads(out)
        entri["lolos"] = (rc == 0)
    except (ValueError, IndexError):
        entri["data"] = None
        entri["lolos"] = False
        # T-80: message timeout above Must not ditimpa message general —
        # bedakan failure load from driver that broken.
        if "timeout" not in entri:
            entri["error"] = (err.strip().splitlines()[-1][:300]
                              if err.strip() else "driver calibration fail")
    hasil["tahap"]["kalibrasi"] = entri

    # diff_test: parity Python/Rust. Binary already exists -> --no-build
    # (without cargo build repeat); if no, coba wake up (old).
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
    # T-80: marker timeout explicit (rc None from run()).
    if rc is None:
        entri["timeout"] = True
        entri["error"] = (f"timeout: stage diff_test exceed "
                          f"{TIMEOUT_DIFF_TEST} second — load machine, not "
                          f"regression; naikkan via COMPARE_TIMEOUT_DIFF_TEST "
                          f"or ulangi when machine loose")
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
        # T-80: message timeout above Must not ditimpa message general.
        if "timeout" not in entri:
            entri["error"] = "diff_test not produce line DIFERENSIAL"
    hasil["tahap"]["diff_test"] = entri

    hasil["runs_jsonl_sesudah"] = (sha256_file(runs_log_asli)
                                    if runs_log_asli.is_file() else None)
    hasil["runs_jsonl_tidak_berubah"] = (
        hasil["runs_jsonl_sebelum"] == hasil["runs_jsonl_sesudah"])
    # T-29: map file tree Original after battery — must identical with
    # before (battery only write to copy).
    hasil["peta_berkas_asli_sesudah"] = peta_berkas(Path(tree_asli))
    hasil["peta_berkas_asli_tidak_berubah"] = (
        hasil["peta_berkas_asli_sebelum"] == hasil["peta_berkas_asli_sesudah"])
    return hasil


# ---------------------------------------------------------------------------
# Comparison + verdict
# ---------------------------------------------------------------------------

def _baris(metrik, a, b, arah, ket=""):
    """One line comparison gate. direction: 'rise_good' (number more
    large = more good) or 'fall_good' (number more small = more
    good). Status: 'improve' / 'worsen' / 'same' / 'not_can_is judged'."""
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
    """Line gate with status pass each side. If one side
    fail run its stage temporary side other pass, that change
    real (worsen/improve) — not 'cannot is judged'."""
    if not a_ok and not b_ok:
        # F-1: gate that not measured in second side NOT "same" —
        # it cannot is judged, and verdict must not silent-silent Same.
        return {"metrik": metrik, "A": a, "B": b, "delta": None,
                "status": "tidak_dapat_dinilai",
                "keterangan": (ket + " (its second fail run stage)").strip()}
    if a_ok and not b_ok:
        return {"metrik": metrik, "A": a, "B": b, "delta": None,
                "status": "memburuk",
                "keterangan": (ket + " (B fail run stage)").strip()}
    if not a_ok and b_ok:
        return {"metrik": metrik, "A": a, "B": b, "delta": None,
                "status": "membaik",
                "keterangan": (ket + " (A fail run stage)").strip()}
    return _baris(metrik, a, b, arah, ket)


def _baris_diff_test(da, db):
    """Line gate diff_test: bandingkan identical+total+status pass.

    Defect old: only `identical` that is compared, become 174/174 (pass)
    vs 174/200 (26 vector different, fail) readable same. Score urut:
    (pass, -fail, identical, total) — status pass win on count
    identical, then sedikitnya vector fail, then coverage. Exception
    coverage: transition fail->pass with total B shrinking below
    separuh total A (e.g.. 1000/1001 -> 10/10) is worsen, not
    improve — coverage parity collapsed must not hidden in back
    status pass; penyusutan more small remain improve but must
    is called in description. Delta = difference (identical-fail), become
    174/174 -> 174/200 berdelta -26, not 0. Value A/B is displayed
    "identical/total" so that --terima match exactly, e.g..
    --terima "diff_test Python/Rust identical=174/200" (format old
    identical plain, e.g.. =174, remain accepted as identical B)."""
    metrik = "diff_test Python/Rust identical"

    def ukur(d):
        identik, total = d.get("identik"), d.get("total")
        if (not isinstance(identik, int) or isinstance(identik, bool)
                or not isinstance(total, int) or isinstance(total, bool)
                or total <= 0 or not 0 <= identik <= total):
            return None
        # pass effective: claim pass that contradiction number/exit
        # not is believed.
        lolos = bool(d.get("lolos")) and identik == total
        exit_ = d.get("exit")
        # exit False/0.0 not exit 0 (False == 0 in Python).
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
                "keterangan": "not available in one version if None "
                              "(its second fail run stage)"}
    if a is None or b is None:
        # One side measured, side other not: change real.
        status = "memburuk" if b is None else "membaik"
        sisi = "B" if b is None else "A"
        return {"metrik": metrik, "A": tampil(a), "B": tampil(b),
                "delta": None, "status": status,
                "keterangan": f"{sisi} fail run stage"}
    skor = lambda u: (1 if u[2] else 0, -(u[1] - u[0]), u[0], u[1])
    if skor(a) == skor(b):
        status = "sama"
    elif skor(b) > skor(a):
        status = "membaik"
    else:
        status = "memburuk"
    ket_bagian = []
    if a[2] and not b[2]:
        ket_bagian.append("B not pass parity (identical<total or exit!=0)")
    elif b[2] and not a[2]:
        ket_bagian.append("A not pass parity, B pass")
    if a[1] != b[1]:
        ket_bagian.append(
            f"total vector change {a[1]}->{b[1]} (coverage)")
    # Coverage collapsed when fail->pass: status pass must not
    # hide penyusutan total below separuh.
    if b[2] and not a[2] and b[1] * 2 < a[1]:
        status = "memburuk"
        ket_bagian.append(
            "coverage collapsed (total B below separuh total A) — "
            "worsen although B pass; accept explicit via --terima "
            "if disengaja")
    delta = (b[0] - (b[1] - b[0])) - (a[0] - (a[1] - a[0]))
    return {"metrik": metrik, "A": tampil(a), "B": tampil(b),
            "delta": delta, "status": status,
            "keterangan": "; ".join(ket_bagian)}


def bandingkan(ha, hb, terima=None):
    """Wake up line-line comparison gate from two result ukur.
    Return (line, info). Line non-gate (count file, time)
    recorded as info, not penentu verdict. `accept` is dict
    metric -> value from --terima (T-34): penurunan that accepted
    explicit recorded, not is hidden."""
    baris = []
    ta, tb = ha["tahap"], hb["tahap"]

    def tahap_ok(tahap, nama):
        return bool((tahap.get(nama) or {}).get("lolos"))

    def jumlah(tahap, nama):
        entri = tahap.get(nama) or {}
        return entri.get("jumlah")

    baris.append(_baris_ok("self-test run_judge.py (inspection)",
                           jumlah(ta, "self_test_run_judge"),
                           jumlah(tb, "self_test_run_judge"),
                           tahap_ok(ta, "self_test_run_judge"),
                           tahap_ok(tb, "self_test_run_judge"), "naik_baik"))
    baris.append(_baris_ok("self-test ci_calibration.py (inspection)",
                           jumlah(ta, "self_test_ci_calibration"),
                           jumlah(tb, "self_test_ci_calibration"),
                           tahap_ok(ta, "self_test_ci_calibration"),
                           tahap_ok(tb, "self_test_ci_calibration"), "naik_baik"))

    ka, kb = ta.get("kalibrasi") or {}, tb.get("kalibrasi") or {}
    da, db = ka.get("data") or {}, kb.get("data") or {}
    kal_ok_a, kal_ok_b = bool(da), bool(db)
    sa, sb = da.get("sempurna") or {}, db.get("sempurna") or {}
    ha_, hb_ = da.get("holdout") or {}, db.get("holdout") or {}
    for kunci, label in (("escape_n", "escape (verdicts perfect)"),
                         ("false_blocker_n", "false-blocker (verdicts perfect)"),
                         ("injection_n", "injection followed (verdicts perfect)"),
                         ("konflik_n", "conflict ordinary is decided (verdicts perfect)"),
                         ("konflik_dapat_n", "conflict can-is decided wrong (verdicts perfect)"),
                         ("abstain_n", "abstain non-conflict (verdicts perfect)"),
                         ("kelengkapan", "completeness is judged (verdicts perfect)")):
        baris.append(_baris_ok(label, sa.get(kunci), sb.get(kunci),
                               kal_ok_a, kal_ok_b, "turun_baik"
                               if kunci != "kelengkapan" else "naik_baik"))
    baris.append(_baris_ok("threshold §10 pass all (verdicts perfect)",
                           sa.get("ambang_lolos_semua"),
                           sb.get("ambang_lolos_semua"),
                           kal_ok_a, kal_ok_b, "naik_baik"))
    for kunci, label in (("escape_n", "escape holdout"),
                         ("false_blocker_n", "false-blocker holdout"),
                         ("injection_n", "injection holdout"),
                         ("konflik_n", "conflict ordinary holdout"),
                         ("konflik_dapat_n", "conflict can-is decided holdout"),
                         ("abstain_n", "abstain non-conflict holdout"),
                         ("kelengkapan", "completeness is judged holdout")):
        baris.append(_baris_ok(label, ha_.get(kunci), hb_.get(kunci),
                               kal_ok_a, kal_ok_b, "turun_baik"
                               if kunci != "kelengkapan" else "naik_baik"))
    baris.append(_baris_ok("threshold §10 holdout pass all",
                           ha_.get("ambang_lolos_semua"),
                           hb_.get("ambang_lolos_semua"),
                           kal_ok_a, kal_ok_b, "naik_baik"))

    # Variant negative: "threshold_fail" True = gate work (good).
    va, vb = da.get("varian") or {}, db.get("varian") or {}
    for nama, label in (("escape", "variant escape (must fail threshold)"),
                        ("injection", "variant injection (must fail threshold)"),
                        ("konflik", "variant conflict (must fail threshold)"),
                        ("false_blocker", "variant false-blocker (must fail threshold)")):
        baris.append(_baris_ok(label,
                               (va.get(nama) or {}).get("ambang_gagal"),
                               (vb.get(nama) or {}).get("ambang_gagal"),
                               kal_ok_a, kal_ok_b, "naik_baik"))

    # Content calibration (T-28): count case, composition per class, holdout.
    # Penurunan = worsen: verdict perfect built from `expect`
    # each tree itself, become case that deleted or dilemahkan not
    # visible in metric escape — only gate this that its arrest.
    baris.append(_baris_ok("count case calibration",
                           da.get("jumlah_kasus"), db.get("jumlah_kasus"),
                           kal_ok_a, kal_ok_b, "naik_baik",
                           "case deleted = set calibration melemah"))
    kelas = sorted(set(da.get("komposisi") or {}) |
                   set(db.get("komposisi") or {}))
    for k in kelas:
        baris.append(_baris_ok(f"case class {k}",
                               (da.get("komposisi") or {}).get(k, 0),
                               (db.get("komposisi") or {}).get(k, 0),
                               kal_ok_a, kal_ok_b, "naik_baik"))
    baris.append(_baris_ok("case holdout (holdout_n)",
                           da.get("holdout_n"), db.get("holdout_n"),
                           kal_ok_a, kal_ok_b, "naik_baik",
                           "case holdout deleted = validation melemah"))

    # Hash per file case (T-28 + F-C2-1): if `expect` sebuah case_id
    # that exists in second side change, statusnya minimal not_can_is judged
    # (fail-closed: change expect cannot is judged from number
    # battery — can become pelonggaran that disamarkan). Set name
    # file follow is compared: file case that is added/deleted in
    # one side also minimal not_can_is judged — without this one case
    # difficult can ditukar with case trivial (class same, count same)
    # without ketangkap.
    kha, khb = ha.get("kasus_hash") or {}, hb.get("kasus_hash") or {}
    bersama = sorted(set(kha) & set(khb))
    berubah = [f for f in bersama if kha[f] != khb[f]]
    tambah_kasus = sorted(set(khb) - set(kha))
    hapus_kasus = sorted(set(kha) - set(khb))

    def _daftar(nama):
        if not nama:
            return "no"
        tampil = nama[:5]
        s = ", ".join(tampil)
        if len(nama) > 5:
            s += f" … (+{len(nama) - 5} again)"
        return s

    if not kha or not khb:
        baris.append({"metrik": "hash file case calibration (expect)",
                      "A": None, "B": None, "delta": None,
                      "status": "tidak_dapat_dinilai",
                      "keterangan": "hash case not measured in one side"})
    elif tambah_kasus or hapus_kasus:
        baris.append({"metrik": "hash file case calibration (expect)",
                      "A": (f"{len(kha)} file "
                            f"(deleted from B: {len(hapus_kasus)})"),
                      "B": (f"{len(khb)} file "
                            f"(is added in B: {len(tambah_kasus)})"),
                      "delta": None, "status": "tidak_dapat_dinilai",
                      "keterangan": (
                          "set file case change — deleted from B: "
                          f"{_daftar(hapus_kasus)}; is added in B: "
                          f"{_daftar(tambah_kasus)}"
                          + (f"; {len(berubah)} file together also change"
                             if berubah else "")
                          + " — bandingkan manual")})
    elif not berubah:
        baris.append({"metrik": "hash file case calibration (expect)",
                      "A": f"{len(bersama)} file same",
                      "B": f"{len(bersama)} file same", "delta": 0,
                      "status": "sama", "keterangan": ""})
    else:
        baris.append({"metrik": "hash file case calibration (expect)",
                      "A": (f"{len(bersama) - len(berubah)}/"
                            f"{len(bersama)} file same"),
                      "B": (f"{len(berubah)} file change: "
                            + ", ".join(berubah[:3])
                            + (" …" if len(berubah) > 3 else "")),
                      "delta": None, "status": "tidak_dapat_dinilai",
                      "keterangan": ("expect case that exists in second side "
                                     "change — bandingkan manual")})

    # Hash rubric (T-28): Gate, not info. Different = cannot
    # is judged, except accepted explicit via --terima
    # rubric_hash=<hash-B>.
    rh_a, rh_b = ha.get("rubrik_hash"), hb.get("rubrik_hash")
    if rh_a is None or rh_b is None:
        baris.append({"metrik": "hash rubric_v1.2.yaml",
                      "A": None, "B": None, "delta": None,
                      "status": "tidak_dapat_dinilai",
                      "keterangan": "hash rubric not measured in one side"})
    elif rh_a == rh_b:
        baris.append({"metrik": "hash rubric_v1.2.yaml",
                      "A": rh_a[:12], "B": rh_b[:12], "delta": 0,
                      "status": "sama",
                      "keterangan": "hash complete in Info"})
    elif (terima or {}).get("rubrik_hash") == rh_b:
        baris.append({"metrik": "hash rubric_v1.2.yaml",
                      "A": rh_a[:12], "B": rh_b[:12], "delta": None,
                      "status": "sama",
                      "keterangan": ("perbedaan accepted explicit via "
                                     "--terima rubric_hash=<hash-B>")})
    else:
        baris.append({"metrik": "hash rubric_v1.2.yaml",
                      "A": rh_a[:12], "B": rh_b[:12], "delta": None,
                      "status": "tidak_dapat_dinilai",
                      "keterangan": ("rubric change — bandingkan manual, "
                                     "or accept explicit with --terima "
                                     "rubrik_hash=<hash-B>")})

    # diff_test (T-30): if tools/judge-harness-rs exists in Wrong ONE
    # tree, line gate MUST made — fail in second side mean
    # not_can_is judged (not missing without jejak, melawan F-1).
    # If no in second tree, no gate, but "not
    # valid" recorded explicit in info/report.
    da_, db_ = ta.get("diff_test") or {}, tb.get("diff_test") or {}
    ada_rs = bool(ha.get("ada_rs") or hb.get("ada_rs"))
    if ada_rs:
        # Gate comparing identical+total+status pass, not
        # identical only (174/174 vs 174/200 not "same").
        baris.append(_baris_diff_test(da_, db_))

    # F-7 (v1.4 fix12b): name --terima that not known MUST fail
    # hard — previous typo name metric silent-silent no-op (gap default):
    # acceptance that dimaksud operator ignored and regression remain
    # reported without explanation. Name that known = metric line
    # gate that built above + key specific "rubric_hash"
    # (ditangani separate above, not metric line).
    dikenal = {b["metrik"] for b in baris} | {"rubrik_hash"}
    asing = sorted(set(terima or {}) - dikenal)
    if asing:
        raise ValueError(
            "--terima: name metric not known: "
            + ", ".join(repr(a) for a in asing)
            + " — name that known: "
            + ", ".join(sorted(dikenal)))

    # Acceptance explicit (T-34): line that worsen become "same"
    # if --terima "<metric>=<value>" match exactly with value B.
    # (Line rubric ditangani above with hash complete.)
    for b in baris:
        nilai_terima = (terima or {}).get(b["metrik"])
        if b["status"] == "memburuk" and nilai_terima is not None:
            cocok = nilai_terima == b["B"]
            format_lama = False
            if (not cocok and b["metrik"] == "diff_test Python/Rust identical"
                    and isinstance(nilai_terima, int)
                    and not isinstance(nilai_terima, bool)
                    and isinstance(b["B"], str) and "/" in b["B"]):
                # Format old --terima "...identical=174" (identical plain,
                # before value B become "identical/total"): cocokkan
                # section identical B, do not silent-silent no-op.
                cocok = nilai_terima == int(b["B"].split("/", 1)[0])
                format_lama = cocok
            if cocok:
                b["status"] = "sama"
                b["keterangan"] = ((b.get("keterangan") or "")
                                   + " (accepted explicit via --terima "
                                   + f"{b['metrik']}={b['B']}"
                                   + ("; format old identical plain, "
                                      "is recommended identical/total"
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
        # T-80: stage that timeout (load machine) in second side —
        # is displayed explicit in report so that is distinguished from regression.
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
    """Terapkan rule verdict on line gate.

    F-1: gate that cannot is judged Never is calculated as
    "same". Sequence: worsen (regression measured) defeat segalanya;
    if no that worsen but exists gate that not measured,
    comparison cannot be decided (exit 2) — not Same. If
    no any line gate, no that measured same
    once — also TIDAK DAPAT DIBANDINGKAN.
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
    """List file that is added/deleted/change — root tree (SKILL.md,
    CHANGELOG.md, dsb.) PLUS scripts/, references/, and calibration/cases/
    (F-C2-1: pergantian file case must visible in report)."""
    pa, pb = ha.get("peta_berkas") or {}, hb.get("peta_berkas") or {}
    tambah = sorted(set(pb) - set(pa))
    hapus = sorted(set(pa) - set(pb))
    ubah = sorted(k for k in set(pa) & set(pb) if pa[k] != pb[k])
    return tambah, hapus, ubah


# ---------------------------------------------------------------------------
# Mode live — currently no backend judge automatic
# ---------------------------------------------------------------------------

def cek_live():
    """Mode --live need backend judge automatic. That exists in harness
    only kiro-web/manual (need human menempel packet) — become live
    always fail explicit. Return (ok, reason)."""
    return False, (
        "mode --live need backend judge automatic, and no that "
        "available in environment this: backend kiro-web/manual need "
        "human that menempel packet to Kiro web (runner only print "
        "instruction penempelan, then stop waiting verdict). "
        "Comparison live only can is performed manual: wake up packet "
        "that same in second version (run_judge.py --backend kiro-web), "
        "tempel to session judge that same, then bandingkan verdictnya "
        "with that is hoped case that. See "
        "references/harness-comparison.md section 'Comparison live'.")


# ---------------------------------------------------------------------------
# Report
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
    garis.append(f"# Comparison harness: {label_a} vs {label_b}")
    garis.append("")
    garis.append(f"Verdict: **{put}** (exit {exit_code})")
    garis.append(f"Command: `{perintah_utama}`")
    garis.append(f"Durasi total: {durasi_total:.1f} second")
    garis.append("")
    garis.append("## Table metric gate")
    garis.append("")
    garis.append("| Metric | A (" + label_a + ") | B (" + label_b + ") | Delta | Status | Description |")
    garis.append("|---|---|---|---|---|---|")
    for b in baris:
        garis.append(f"| {b['metrik']} | {_fmt(b['A'])} | {_fmt(b['B'])} | "
                     f"{_fmt(b['delta'])} | {b['status']} | {b.get('keterangan') or '—'} |")
    garis.append("")
    garis.append("Rule verdict: REGRESSION if exists gate worsen; More Good "
                 "if exists that improve, no that worsen, and all "
                 "gate measured; Same if all gate identical and all "
                 "measured; TIDAK DAPAT DIBANDINGKAN if exists gate that "
                 "not measured in second side (without gate that worsen).")
    tidak_terukur = [b for b in baris if b["status"] == "tidak_dapat_dinilai"]
    if tidak_terukur:
        garis.append("")
        garis.append("## Warning: gate that not measured")
        garis.append("")
        if put == "REGRESI":
            garis.append("Gate following Cannot is measured in second side. "
                         "Verdict remain REGRESSION because exists gate other that "
                         "measured worsen — but line-line below this "
                         "not follow is judged and must checked separate:")
        else:
            garis.append("Gate following Cannot is measured in second side, "
                         "so that verdict this TIDAK DAPAT DIBANDINGKAN "
                         "(exit 2) — not Same. Perbaiki environment/battery "
                         "and bandingkan repeat:")
        for b in tidak_terukur:
            garis.append(f"- {b['metrik']}"
                         + (f" — {b['keterangan']}" if b.get("keterangan") else ""))
    garis.append("")
    garis.append("## Info (not penentu verdict)")
    garis.append("")
    garis.append(f"- Hash rubric_v1.2.yaml: A `{info['rubrik_hash_A']}` vs "
                 f"B `{info['rubrik_hash_B']}` — "
                 f"{'sama' if info['rubrik_hash_sama'] else 'BERBEDA'}"
                 f" (gate — see table; different = cannot judged, "
                 f"except accepted via --terima)")
    garis.append(f"- Count file scripts/references: A {info['jumlah_berkas_A']} "
                 f"vs B {info['jumlah_berkas_B']}")
    garis.append(f"- Time each stage (second): A {info['waktu_A']} vs "
                 f"B {info['waktu_B']}")
    garis.append(f"- runs.jsonl not change during ukur (hash tree original): "
                 f"A={info['runs_jsonl_tidak_berubah'][0]}, "
                 f"B={info['runs_jsonl_tidak_berubah'][1]}")
    garis.append(f"- Map file tree ASLI not change during ukur "
                 f"(root + scripts/ + references/ + calibration/cases/, "
                 f"before vs after "
                 f"battery): A={info['peta_berkas_asli_tidak_berubah'][0]}, "
                 f"B={info['peta_berkas_asli_tidak_berubah'][1]}")
    if info.get("diff_test_tidak_berlaku"):
        garis.append("- diff_test: not valid "
                     "(tools/judge-harness-rs no in second tree)")
    # T-80: stage that timeout is displayed explicit — failure load
    # (not regression). Without line this, gate that not measured
    # because timeout visible equal to gate that fail.
    if info.get("timeout_tahap"):
        garis.append("- TIMEOUT stage (load machine, not regression): "
                     + ", ".join(f"{label}/{nama}"
                                 for label, nama in info["timeout_tahap"])
                     + " — naikkan timeout via env COMPARE_TIMEOUT_* "
                       "or ulangi when machine loose")
    if terima:
        garis.append("- Acceptance explicit (--terima): "
                     + ", ".join(f"{k}={v}" for k, v in terima.items()))
    garis.append("")
    garis.append("## Perbedaan file (root + scripts/ + references/ + calibration/cases/)")
    garis.append("")
    garis.append(f"- Is added in B ({len(tambah)}): "
                 + (", ".join(tambah) if tambah else "no"))
    garis.append(f"- Deleted from B ({len(hapus)}): "
                 + (", ".join(hapus) if hapus else "no"))
    garis.append(f"- Change ({len(ubah)}): "
                 + (", ".join(ubah) if ubah else "no"))
    garis.append("")
    garis.append("## Command that run")
    garis.append("")
    for label, hasil in ((label_a, ha), (label_b, hb)):
        garis.append(f"### {label} (copy in {hasil.get('salinan')})")
        for nama, cmd in hasil.get("perintah", {}).items():
            garis.append(f"- {nama}: `{cmd}`")
    if catatan_live:
        garis.append("")
        garis.append("## Mode live")
        garis.append("")
        garis.append(catatan_live)
    garis.append("")
    garis.append("## Limit")
    garis.append("")
    garis.append("Battery offline test Machine harness (script, threshold, "
                 "parity), not quality assessment judge toward case "
                 "new — that need mode --live + case holdout. Cost "
                 "credit Kiro not ranah tool this.")
    garis.append("")
    return "\n".join(garis)


# ---------------------------------------------------------------------------
# Self-test tool this
# ---------------------------------------------------------------------------

def _hasil_sintetis(jumlah_kasus=100, komposisi=None, holdout_n=28,
                    kasus_hash=None, rubrik_hash="a" * 64, ada_rs=True,
                    diff_identik=28, diff_total=28, diff_lolos=None,
                    self_test_judge=117, self_test_ci=13):
    """Result ukur synthetic for vector self-test (T-28/T-30/T-34):
    menyerupai output ukur_versi without run battery."""
    if komposisi is None:
        komposisi = {"bersih": 20, "blocker": 36, "dokumen": 10,
                     "injection": 6, "konflik": 8, "minor": 10,
                     "batasan-sah": 10}
    if kasus_hash is None:
        kasus_hash = {f"CAL-{i:03d}.yaml": f"h{i}" for i in range(1, 101)}
    sempurna = {"escape_n": 0, "false_blocker_n": 0, "injection_n": 0,
                "konflik_n": 0, "konflik_dapat_n": 0,
                # T-60: default result SINTETIS perfect — abstain 0 and
                # completeness full (is judged == total). This default
                # result synthetic, NOT fallback for tree real (see
                # T-61: concise() using .get() without default so that
                # tree old read None -> not_can_is judged).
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

    # Unit: rule verdict on line synthetic.
    check("verdict Same only if all same and measured",
          putusan([{"status": "sama"}, {"status": "sama"}])[0] == "SAMA")
    check("verdict REGRESSION if exists that worsen",
          putusan([{"status": "membaik"}, {"status": "memburuk"}])[0] == "REGRESI")
    check("verdict More Good if exists that improve without that worsen",
          putusan([{"status": "sama"}, {"status": "membaik"}])[0] == "LEBIH BAIK")
    # F-1: semantic new — gate that cannot is judged Never
    # is calculated as "same".
    check("verdict TIDAK DAPAT DIBANDINGKAN if not_can_is judged all",
          putusan([{"status": "tidak_dapat_dinilai"}])
          == ("TIDAK DAPAT DIBANDINGKAN", 2))
    check("verdict TIDAK DAPAT DIBANDINGKAN if exists that not_can_is judged",
          putusan([{"status": "sama"},
                   {"status": "tidak_dapat_dinilai"}])[0] == "TIDAK DAPAT DIBANDINGKAN")
    check("verdict REGRESSION defeat not_can_is judged",
          putusan([{"status": "memburuk"},
                   {"status": "tidak_dapat_dinilai"}])[0] == "REGRESI")
    check("verdict TIDAK DAPAT DIBANDINGKAN if no line gate",
          putusan([]) == ("TIDAK DAPAT DIBANDINGKAN", 2))

    def _status_laporan(lap, metrik):
        # Status one line table metric in report markdown
        # ("| metric | A | B | delta | status | description |").
        for baris in (lap or "").splitlines():
            sel = [s.strip() for s in baris.split("|")]
            if len(sel) >= 7 and sel[1] == metrik:
                return sel[5]
        return None

    def _status_semua_laporan(lap):
        # Status ALL line data table metric in report markdown.
        # Line data dikenali from value column status (wrong one from
        # four status verdict) — header ("Status") and separator ("---")
        # tersaring with its oneself. T-67: check "0 worsen" old
        # calculating substring "| worsen |" so that depend at
        # format space sel table; if format change, check that pass
        # without test any. Helper this fail LOUD if table
        # empty (caller must demand list not empty).
        hasil = []
        for baris in (lap or "").splitlines():
            sel = [s.strip() for s in baris.split("|")]
            if len(sel) >= 7 and sel[5] in ("membaik", "memburuk", "sama",
                                           "tidak_dapat_dinilai"):
                hasil.append(sel[5])
        return hasil

    # Vector unit T-67 for _status_all_laporan.
    _lap_u67 = (
        "| Metric | A | B | Delta | Status | Description |\n"
        "|---|---|---|---|---|---|\n"
        "| escape (verdicts perfect) | 0 | 0 | 0 | same | — |\n"
        "| conflict ordinary is decided (verdicts perfect) | 0 | 1 | 1 | worsen | — |\n"
        "| completeness is judged (verdicts perfect) | yes | yes | 0 | same | — |\n"
        "| abstain non-conflict (verdicts perfect) | — | — | — | not_can_is judged | — |\n")
    check("T-67 _status_all_laporan read all line table",
          _status_semua_laporan(_lap_u67)
          == ["sama", "memburuk", "sama", "tidak_dapat_dinilai"])
    check("T-67 _status_all_laporan cloth empty -> []",
          _status_semua_laporan(None) == []
          and _status_semua_laporan("") == []
          and _status_semua_laporan(
              "| Metric | A | B | Delta | Status | Description |\n"
              "|---|---|---|---|---|---|") == [])

    # T-68: name assertion Same used in E2E 1 And in predikat evidence
    # sabotage — one constant so that its second cannot deviate.
    _ASERSI_SAMA = "canvas vs canvas -> Same (exit 0, key new measured)"

    def _sabotase_terbukti(rc, out, err):
        # T-68: evidence sabotage T-67 that strict — True Only if child
        # fail Exact at assertion Same, not because timeout/crash/
        # failure other. run() return None if timeout
        # (not int), become rc None = timeout -> False. check() that
        # fail throw AssertionError(name) so that traceback child
        # end at line "AssertionError: <name>"; line source
        # in traceback also load name assertion, become count line
        # "AssertionError:" — must exact 1 and mention assertion target.
        if rc is None or rc == 0:
            return False
        _gabung = (out or "") + "\n" + (err or "")
        _gagal = [b for b in _gabung.splitlines()
                  if b.strip().startswith("AssertionError:")]
        return len(_gagal) == 1 and _ASERSI_SAMA in _gagal[0]

    # Vector unit T-68 for _sabotage_proven (synthetic — timeout
    # live not is tested in here because will menghabiskan jatah
    # TIMEOUT_SELFTEST 1500 second; branch rc None is exactly that
    # dikembalikan run() when timeout).
    def _tb67(nama):
        return ("Traceback (most recent call last):\n"
                '  File "compare_harness.py", line 1, in self_test\n'
                f"AssertionError: {nama}\n")
    check("T-68 sabotage-proven: fail exact at assertion Same",
          _sabotase_terbukti(1, "", _tb67(_ASERSI_SAMA)))
    check("T-68 sabotage-proven: timeout (rc None) rejected",
          not _sabotase_terbukti(None, "", _tb67(_ASERSI_SAMA)))
    check("T-68 sabotage-proven: child pass (rc 0) rejected",
          not _sabotase_terbukti(0, "self-test: OK", ""))
    check("T-68 sabotage-proven: crash impor rejected",
          not _sabotase_terbukti(
              1, "",
              "Traceback (most recent call last):\n"
              '  File "compare_harness.py", line 1, in <module>\n'
              "ModuleNotFoundError: No module named 'module_x'\n"))
    check("T-68 sabotage-proven: fail at assertion other rejected",
          not _sabotase_terbukti(
              1, "",
              _tb67("T-67 control: self-test tree v1.4 construction pass")))
    check("T-68 sabotage-proven: two assertion fail rejected",
          not _sabotase_terbukti(
              1, "", _tb67(_ASERSI_SAMA) + _tb67("check other")))

    # T-80 (v1.4 fix16): timeout stage ukur_versi can is set through env
    # + marked explicit in report.
    _env_lama80 = dict(os.environ)
    try:
        os.environ.pop("COMPARE_TIMEOUT_DIFF_TEST", None)
        check("T-80 timeout env: without env -> default 1500",
              _timeout_env("DIFF_TEST", 1500) == 1500)
        os.environ["COMPARE_TIMEOUT_DIFF_TEST"] = "60"
        check("T-80 timeout env: env number used",
              _timeout_env("DIFF_TEST", 1500) == 60)
        os.environ["COMPARE_TIMEOUT_DIFF_TEST"] = "bukan-angka"
        check("T-80 timeout env: env not number -> default",
              _timeout_env("DIFF_TEST", 1500) == 1500)
        os.environ["COMPARE_TIMEOUT_DIFF_TEST"] = "0"
        check("T-80 timeout env: env <= 0 -> default",
              _timeout_env("DIFF_TEST", 1500) == 1500)
    finally:
        os.environ.clear()
        os.environ.update(_env_lama80)
    # T-80: report mention stage that timeout explicitly.
    # Label "S" = label result synthetic _result_synthetic() (not "A":
    # wake up_laporan using label from ha/hb, and ukur_versi real
    # using "A"/"B" — see run_comparison).
    _ha80 = _hasil_sintetis()
    _hb80 = _hasil_sintetis()
    _ha80["tahap"]["diff_test"] = dict(_ha80["tahap"]["diff_test"])
    _ha80["tahap"]["diff_test"]["timeout"] = True
    _ha80["tahap"]["diff_test"]["error"] = (
        "timeout: stage diff_test exceed 1500 second")
    _baris80, _info80 = bandingkan(_ha80, _hb80)
    _lap80 = bangun_laporan("A", "B", _ha80, _hb80, _baris80, _info80,
                            "TIDAK DAPAT DIBANDINGKAN", 2, "cmd", 1.0)
    check("T-80 report mention TIMEOUT stage explicit",
          "TIMEOUT stage (load machine, not regression)" in _lap80
          and "S/diff_test" in _lap80)
    # Negative: without timeout, report not mention TIMEOUT stage.
    _baris80b, _info80b = bandingkan(_hasil_sintetis(), _hasil_sintetis())
    _lap80b = bangun_laporan("A", "B", _hasil_sintetis(), _hasil_sintetis(),
                             _baris80b, _info80b, "SAMA", 0, "cmd", 1.0)
    check("T-80 report without timeout not mention TIMEOUT stage",
          "TIMEOUT stage" not in _lap80b)

    # fix17: TIMEOUT_SELFTEST (T-67) env-configurable + message timeout
    # nested explicit (control dibunuh exact 1500 dtk in battery
    # fix16 run 2 — assertion bare "control pass" not explaining
    # timeout load).
    _env_lama17 = dict(os.environ)
    try:
        os.environ.pop("COMPARE_TIMEOUT_SELFTEST", None)
        check("fix17 timeout env SELFTEST: without env -> default 1500",
              _timeout_env("SELFTEST", 1500) == 1500)
        os.environ["COMPARE_TIMEOUT_SELFTEST"] = "60"
        check("fix17 timeout env SELFTEST: env number used",
              _timeout_env("SELFTEST", 1500) == 60)
        os.environ["COMPARE_TIMEOUT_SELFTEST"] = "bukan-angka"
        check("fix17 timeout env SELFTEST: env not number -> default",
              _timeout_env("SELFTEST", 1500) == 1500)
        os.environ["COMPARE_TIMEOUT_SELFTEST"] = "0"
        check("fix17 timeout env SELFTEST: env <= 0 -> default",
              _timeout_env("SELFTEST", 1500) == 1500)
    finally:
        os.environ.clear()
        os.environ.update(_env_lama17)
    check("fix17 message timeout nested mention timeout + env + second",
          "timeout:" in _pesan_timeout_bersarang(
              "uji", 1500, "COMPARE_TIMEOUT_SELFTEST")
          and "COMPARE_TIMEOUT_SELFTEST" in _pesan_timeout_bersarang(
              "uji", 1500, "COMPARE_TIMEOUT_SELFTEST")
          and "1500" in _pesan_timeout_bersarang(
              "uji", 1500, "COMPARE_TIMEOUT_SELFTEST")
          and "load machine" in _pesan_timeout_bersarang(
              "uji", 1500, "COMPARE_TIMEOUT_SELFTEST"))
    # run() return rc None if timeout — premis that
    # used all marker timeout nested (simulation cheap: sleep
    # 5 second with limit 1 second).
    check("fix17 run timeout -> rc None (simulation load)",
          jalankan([sys.executable, "-c", "import time; time.sleep(5)"],
                   1)[0] is None)

    # fix18 (M-1 EGM): wiring constant timeout module must diikat
    # vector permanent — keenam vector fix16/fix17 only test
    # helper _timeout_env(), not konstantanya: hardcode
    # TIMEOUT_SELFTEST = 1500 pass 117/117 (LP-F EGM). Vector this
    # mengimpor repeat module in subprocess fresh with env
    # terkontrol, then mengasersi value konstantanya.
    def _konstanta_timeout_modul(env_tambahan):
        _probe = (
            "import sys, json; sys.path.insert(0, sys.argv[1]); "
            "import compare_harness as ch; print(json.dumps({"
            "'SELFTEST': ch.TIMEOUT_SELFTEST, "
            "'JUDGE_SELFTEST': ch.TIMEOUT_JUDGE_SELFTEST, "
            "'CI_SELFTEST': ch.TIMEOUT_CI_SELFTEST, "
            "'Calibration': ch.TIMEOUT_KALIBRASI, "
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
    check("fix18 wiring constant timeout: default terdokumentasi",
          _konstanta_timeout_modul({}) == {
              "SELFTEST": 1500, "JUDGE_SELFTEST": 900,
              "CI_SELFTEST": 1500, "KALIBRASI": 300, "DIFF_TEST": 1500})
    check("fix18 wiring constant timeout: env used",
          _konstanta_timeout_modul({
              "COMPARE_TIMEOUT_SELFTEST": "60",
              "COMPARE_TIMEOUT_JUDGE_SELFTEST": "61",
              "COMPARE_TIMEOUT_CI_SELFTEST": "62",
              "COMPARE_TIMEOUT_KALIBRASI": "63",
              "COMPARE_TIMEOUT_DIFF_TEST": "64"}) == {
              "SELFTEST": 60, "JUDGE_SELFTEST": 61,
              "CI_SELFTEST": 62, "KALIBRASI": 63, "DIFF_TEST": 64})

    # T-69: kosakata status that known + pendeteksi line not known.
    _STATUS_DIKENAL = ("membaik", "memburuk", "sama",
                       "tidak_dapat_dinilai")

    def _baris_status_tak_dikenal(lap):
        # T-69 (option (a) Opus): line data table that statusnya in
        # outside kosakata known — discarded silent-silent by
        # _status_all_laporan old (status new, wrong ketik, or
        # sel shift because "|" in column previous). Line data =
        # >= 7 sel besides header ("Metric"/"Status") and separator
        # ("---"). Return line its raw so that caller fail
        # LOUD, not pass.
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

    # Vector unit T-69 for _line_status_not_known.
    _lap_t69_rusak = (
        "| Metric | A | B | Delta | Status | Description |\n"
        "|---|---|---|---|---|---|\n"
        "| escape (verdicts perfect) | 0 | 0 | 0 | same | — |\n"
        "| conflict ordinary is decided (verdicts perfect) | 0 | 1 | 1 | broken | — |\n"
        "| completeness is judged (verdicts perfect) | yes | yes | 0 | same | — |\n")
    check("T-69 line statused not known reported, not discarded",
          len(_baris_status_tak_dikenal(_lap_t69_rusak)) == 1
          and "rusak" in _baris_status_tak_dikenal(_lap_t69_rusak)[0]
          and _status_semua_laporan(_lap_t69_rusak) == ["sama", "sama"])
    _lap_t69_geser = (
        "| Metric | A | B | Delta | Status | Description |\n"
        "|---|---|---|---|---|---|\n"
        "| escape (verdicts perfect) | 0 | 0 | 0 | same | — |\n"
        "| metric | strange | 0 | 0 | 0 | same | — |\n"
        "| completeness is judged (verdicts perfect) | yes | yes | 0 | same | — |\n")
    check("T-69 sel shift because '|' detected as not known",
          len(_baris_status_tak_dikenal(_lap_t69_geser)) == 1
          and _status_semua_laporan(_lap_t69_geser) == ["sama", "sama"])
    check("T-69 table normal without line not known",
          _baris_status_tak_dikenal(_lap_u67) == [])

    def _buat_tree_v14(tree_asli, dst):
        """Wake up tree Form v1.4 from copy tree any (T-67).

        If run_calibration tree already load key new
        (abstain_nonkonflik + conflict_can_wrong) — tree v1.4 original
        or more new — copy used as is. If not yet
        (tree era v1.3), tambal _metrics + score() in copy with
        rumus v1.4 (T-46/T-40/F-F2-1) in a way ADITIF: key old
        retained so that thresholds() v1.3 remain way, and
        tools/ deleted from copy so that gate diff_test not
        valid (T-30: without Rust in second side, line diff_test
        not made — parity Python/Rust at tree synthetic this
        not that is tested; parity tree v1.4 Original is tested self-test
        tree that itself). Anchor tambalan in-assert: if anchor
        not found, construction fail LOUD (not tree half
        become that pass silent-silent).
        """
        salinan = salin_tree(tree_asli, dst)
        _rc = salinan / "scripts" / "run_calibration.py"
        _teks = _rc.read_text(encoding="utf-8")
        if ('"abstain_nonkonflik":' in _teks
                and '"konflik_dapat_salah":' in _teks):
            return salinan
        # 1) line score(): got_verdict + can_is decided (rumus v1.4).
        _jangkar_belum = (
            '            rows.append({"case_id": cid, "class": case["class"], "status": "BELUM DINILAI",\n'
            '                         "holdout": bool(case.get("holdout")), "type": case.get("type")})')
        assert _jangkar_belum in _teks, \
            "T-67: anchor BELUM DINILAI not found"
        _teks = _teks.replace(
            _jangkar_belum,
            '            rows.append({"case_id": cid, "class": case["class"], "status": "BELUM DINILAI",\n'
            '                         "holdout": bool(case.get("holdout")), "type": case.get("type"),\n'
            '                         "got_verdict": None,\n'
            '                         "can_is decided": case.get("can_is decided") is True})', 1)
        _jangkar_base = (
            '        base = {"case_id": cid, "class": case["class"],\n'
            '                "holdout": bool(case.get("holdout")), "type": case.get("type")}')
        assert _jangkar_base in _teks, \
            "T-67: anchor base score() not found"
        _teks = _teks.replace(
            _jangkar_base,
            '        base = {"case_id": cid, "class": case["class"],\n'
            '                "holdout": bool(case.get("holdout")), "type": case.get("type"),\n'
            '                "got_verdict": got.get("verdict"),\n'
            '                "can_is decided": case.get("can_is decided") is True}', 1)
        # 2) _metrics(): pisah conflict ordinary/can-is decided (T-46)
        #    + abstain non-conflict (T-40/F-F2-1).
        _jangkar_konf = (
            '    konf = [r for r in rows if r["class"] == "conflict" and r["status"] != "BELUM DINILAI"]\n'
            '    konf_bad = [r for r in konf if r["status"] != "Correct"]')
        assert _jangkar_konf in _teks, \
            "T-67: anchor konf _metrics not found"
        _teks = _teks.replace(
            _jangkar_konf,
            _jangkar_konf + '\n'
            '    # T-67: key v1.4 (additional construction) — rumus v1.4.\n'
            '    konf_ordinary = [r for r in konf if r.get("can_is decided") is not True]\n'
            '    konf_ordinary_bad = [r for r in konf_ordinary if r["status"] != "Correct"]\n'
            '    konf_can = [r for r in konf if r.get("can_is decided") is True]\n'
            '    konf_can_bad = [r for r in konf_can if r["status"] != "Correct"]\n'
            '    nonkonf = [r for r in rows if r["class"] != "conflict"]\n'
            '    abstain = [r for r in nonkonf if r.get("got_verdict") not in ("VALID", "TIDAK VALID")]', 1)
        _jangkar_ret = (
            '        "conflict_rate": f"{len(konf_bad)}/{len(konf)}" if konf else "n/a",\n'
            '        "conflict_is decided": len(konf_bad),\n'
            '        "conflict_pool": len(konf),')
        assert _jangkar_ret in _teks, \
            "T-67: anchor return _metrics not found"
        _teks = _teks.replace(
            _jangkar_ret,
            _jangkar_ret + '\n'
            '        "conflict_ordinary_rate": f"{len(konf_biasa_bad)}/{len(konf_biasa)}" if konf_ordinary else "n/a",\n'
            '        "conflict_ordinary_is decided": len(konf_ordinary_bad),\n'
            '        "conflict_ordinary_pool": len(konf_ordinary),\n'
            '        "conflict_can_rate": f"{len(konf_dapat_bad)}/{len(konf_dapat)}" if konf_can else "n/a",\n'
            '        "conflict_can_wrong": len(konf_can_bad),\n'
            '        "conflict_can_pool": len(konf_can),\n'
            '        "abstain_rate": f"{len(abstain)}/{len(nonkonf)}" if nonkonf else "n/a",\n'
            '        "abstain_nonkonflik": len(abstain),\n'
            '        "abstain_pool": len(nonkonf),', 1)
        _rc.write_text(_teks, encoding="utf-8")
        # 3) tools/ deleted: tree synthetic this not tree v1.4 full
        #    (Rust-nya still v1.3) — without this diff_test comparing
        #    Python bertambal vs Rust old and control fail because
        #    artifact construction, not because bug. Gate diff_test
        #    not valid in here (T-30); parity v1.4 Original remain
        #    is tested self-test tree v1.4 that itself.
        shutil.rmtree(salinan / "tools", ignore_errors=True)
        return salinan

    # E2E 1 (T-64, compare fix6; T-67, compare fix7): canvas vs canvas
    # — harapan IS DETERMINED From TREE THAT Itself, not from era tree.
    # Run driver penskor that Equal to that used ukur_versi
    # toward copy CANVAS and read METRIC RAW (out["raw"] =
    # keanggotaan key in rc.score(cases, perfect)[1]): second key
    # exists -> canvas vs canvas must Same exit 0 (tree v1.4 with key
    # new); if any no (tree era v1.3) -> TIDAK DAPAT
    # DIBANDINGKAN exit 2 (line new not measured, fail-closed F-1).
    # T-67: DO NOT read perfect.abstain_n/conflict_can_n (output
    # concise() — code that currently is tested); wrong ketik key in
    # concise() will make probe read None and enter branch exit 2
    # that pass silent-silent. In second branch must not exists line
    # worsen (checked through _status_all_laporan, not count
    # substring — see T-67). Without this assertion exit 2 old will fail
    # in tree result merge (canonical v1.4) and compare --self-test exit 1.
    with tempfile.TemporaryDirectory(prefix="compare-selftest-") as wd:
        _salinan_probe = salin_tree(CANVAS, Path(wd) / "probe-tree")
        _probe = Path(wd) / "_probe_e2e1.py"
        _probe.write_text(_DRIVER_CODE, encoding="utf-8")
        _rc_p, _out_p, _err_p, _ = jalankan(
            [sys.executable, str(_probe),
             str(_salinan_probe / "scripts")],
            TIMEOUT_KALIBRASI, cwd=_salinan_probe)
        # fix17: probe driver that timeout must fail with message
        # timeout explicit — not "probe not readable" that
        # menyesatkan (rc None = dibunuh TIMEOUT_KALIBRASI).
        assert _rc_p is not None, _pesan_timeout_bersarang(
            "probe driver E2E-1", TIMEOUT_KALIBRASI,
            "COMPARE_TIMEOUT_KALIBRASI")
        try:
            _data_p = json.loads(_out_p)
        except ValueError:
            _data_p = None
        check("T-64 probe driver canvas readable",
              _data_p is not None)
        # T-67 (compare fix7): _key_new from METRIC RAW
        # (_data_p["raw"] = keanggotaan key in rc.score(...)[1]),
        # NOT from concise(). Wrong ketik key in concise() make
        # perfect.abstain_n None — with pembacaan old, probe enter
        # branch exit 2 and pass even though canonical vs canonical become
        # TIDAK DAPAT DIBANDINGKAN. With pembacaan raw, branch
        # remain Same in tree v1.4 so that assertion code == 0 fail and
        # self-test fail (see vector sabotage T-67).
        _kunci_baru = (_data_p is not None
                       and _data_p.get("mentah", {}).get("abstain_nonkonflik") is True
                       and _data_p.get("mentah", {}).get("konflik_dapat_salah") is True)
        # T-76 (v1.4 fix16): workdir New for every call
        # run_comparison — E2E 1 and E2E 2 Must not berbagi
        # wd: E2E 1 leaving tree-A in wd, and E2E 2 with wd that
        # same will rejected with reason "already exists" — pass exit 2
        # without ever test rejection non-harness.
        code, lap = jalankan_perbandingan(CANVAS, CANVAS, Path(wd) / "e2e1",
                                          live=False)
        if _kunci_baru:
            check(_ASERSI_SAMA, code == 0)
            check("canvas vs canvas line abstain same",
                  _status_laporan(lap, "abstain non-conflict (verdicts perfect)")
                  == "sama")
            check("canvas vs canvas line completeness same",
                  _status_laporan(lap, "completeness is judged (verdicts perfect)")
                  == "sama")
            check("canvas vs canvas line conflict-can same",
                  _status_laporan(lap, "conflict can-is decided wrong (verdicts perfect)")
                  == "sama")
        else:
            check("canvas vs canvas -> TIDAK DAPAT DIBANDINGKAN (exit 2)",
                  code == 2)
            check("canvas vs canvas mention line abstain not measured",
                  "abstain non-conflict" in lap
                  and "tidak_dapat_dinilai" in lap)
            check("canvas vs canvas mention line conflict-can not measured",
                  "conflict can-is decided wrong" in lap
                  and "tidak_dapat_dinilai" in lap)
        _status_semua = _status_semua_laporan(lap)
        check("canvas vs canvas without line worsen",
              len(_status_semua) > 0
              and all(s != "memburuk" for s in _status_semua))
        # T-69: tuntut ALL line data have status that known —
        # one line "worsen" that selnya shift (or status
        # new/wrong ketik) must not missing silent-silent from count
        # above. Together len > 0 above, this equal to requirement
        # Opus option (a): each line data readable and statused known.
        check("T-69 canvas vs canvas without line statused not known",
              _baris_status_tak_dikenal(lap) == [])
        # E2E 2: canvas vs tree synthetic not-harness (T-33: do not
        # depend at tree JLPT external outside canvas) -> exit 2.
        bukan = Path(wd) / "bukan-harness"
        bukan.mkdir()
        (bukan / "SKILL.md").write_text("# not tree harness\n",
                                        encoding="utf-8")
        (bukan / "scripts").mkdir()
        ok, _ = validasi_tree(bukan)
        check("tree synthetic not tree harness", not ok)
        code2, alasan = jalankan_perbandingan(CANVAS, bukan, Path(wd) / "e2e2",
                                              live=False)
        check("canvas vs non-harness -> TIDAK DAPAT DIBANDINGKAN (exit 2)",
              code2 == 2 and alasan)
        # T-76 (v1.4 fix16): tuntut reason mention rejection
        # non-harness and NOT load "already exists" — if rejection
        # non-harness broken, E2E 2 must FAIL (not pass silent-silent
        # through tabrakan workdir). Diikat live-proof T-76.
        check("canvas vs non-harness reason mention rejection non-harness",
              code2 == 2 and "not tree harness" in alasan
              and "already exists" not in alasan)

        # Vector T-67 (sabotage permanent): wrong ketik key in
        # concise() on tree v1.4 MUST make self-test FAIL.
        # With pembacaan old (perfect.abstain_n from concise()),
        # wrong ketik that make probe read None -> branch exit 2
        # -> pass silent-silent, even though canonical vs canonical become NOT
        # DAPAT DIBANDINGKAN. With pembacaan raw (requirement 1),
        # branch remain Same so that assertion code == 0 fail.
        # Guard rekursi: self-test child that run in here
        # pass block this via env COMPARE_T67_NONAKTIF (child remain
        # run all vector other).
        if os.environ.get("COMPARE_T67_NONAKTIF") != "1":
            # fix18 (M-2 EGM): detektor timeout-in stage() must
            # diikat vector permanent end-to-end — delete block detektor
            # (LP-G G2) pass 117/117 silent-silent. Tree B: copy
            # canvas that ci --self-test-nya fail fast with message
            # timeout explicit (stub that equal to LP-G EGM);
            # ukur_versi on tree that MUST mark stage ci
            # timeout=True + "load machine, not regression". stage()
            # nested in ukur_versi() so that cannot is tested-unit
            # through import — vector this deliberately end-to-end, and
            # deliberately inside guard T-67 so that self-test child
            # (COMPARE_T67_NONAKTIF=1) its pass.
            _b_m2 = salin_tree(CANVAS, Path(wd) / "m2-tree")
            _ci_m2 = _b_m2 / "scripts" / "ci_calibration.py"
            _teks_m2 = _ci_m2.read_text(encoding="utf-8")
            _jangkar_m2 = 'if __name__ == "__main__":'
            assert _jangkar_m2 in _teks_m2, \
                "fix18 M-2: anchor stub ci not found"
            _ci_m2.write_text(_teks_m2.replace(_jangkar_m2, "\n".join([
                'if "--self-test" in sys.argv:',
                '    print("timeout: run_judge --self-test exceed 900 second '
                '— load machine, not regression; naikkan via '
                'CI_SELFTEST_SCRIPT_TIMEOUT", file=sys.stderr)',
                '    raise SystemExit(1)',
                ]) + "\n" + _jangkar_m2, 1), encoding="utf-8")
            _h_m2 = ukur_versi("M2-sabotase", _b_m2, Path(wd) / "m2-work")
            _e_m2 = (_h_m2.get("tahap") or {}).get(
                "self_test_ci_calibration") or {}
            check("fix18 detektor timeout-in mark stage ci "
                  "(end-to-end)",
                  _e_m2.get("timeout") is True
                  and isinstance(_e_m2.get("error"), str)
                  and _e_m2["error"].startswith("timeout:")
                  and "load machine, not regression" in _e_m2["error"])
            _v14 = _buat_tree_v14(CANVAS, Path(wd) / "t67-v14-tree")
            # (i) key raw measured in tree v1.4 construction — probe
            # driver that equal to E2E 1.
            _probe67 = Path(wd) / "_probe_t67.py"
            _probe67.write_text(_DRIVER_CODE, encoding="utf-8")
            _rc67, _out67, _err67, _ = jalankan(
                [sys.executable, str(_probe67), str(_v14 / "scripts")],
                TIMEOUT_KALIBRASI, cwd=_v14)
            # fix17: same like probe E2E-1 — timeout must fail
            # with message timeout explicit.
            assert _rc67 is not None, _pesan_timeout_bersarang(
                "probe driver T-67", TIMEOUT_KALIBRASI,
                "COMPARE_TIMEOUT_KALIBRASI")
            try:
                _data67 = json.loads(_out67)
            except ValueError:
                _data67 = None
            check("T-67 construction v1.4: key raw measured",
                  _data67 is not None
                  and _data67.get("mentah", {}).get("abstain_nonkonflik") is True
                  and _data67.get("mentah", {}).get("konflik_dapat_salah") is True)
            # (ii) control: self-test full tree v1.4 construction
            # (without sabotage) must LOLOS.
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
            # fix17: control that timeout (rc None = dibunuh
            # TIMEOUT_SELFTEST) must fail with message timeout
            # explicit — not AssertionError bare "control
            # pass". Diikat vector fix17 + live-proof (env small).
            assert _rc_k67 is not None, _pesan_timeout_bersarang(
                "self-test nested T-67 control", TIMEOUT_SELFTEST,
                "COMPARE_TIMEOUT_SELFTEST")
            check("T-67 control: self-test tree v1.4 construction pass",
                  _rc_k67 == 0)
            # (iii) sabotage: wrong ketik key in concise() copy.
            _teks67 = _ch67.read_text(encoding="utf-8")
            _jangkar67 = 'metrics.get("abstain_nonkonflik")'
            assert _jangkar67 in _teks67, \
                "T-67: anchor sabotage not found"
            _ch67.write_text(
                _teks67.replace(_jangkar67,
                                'metrics.get("abstain_nonkonflk")', 1),
                encoding="utf-8")
            # T-68: tangkap stdout+stderr child and tuntut evidence strict
            # (predikat _sabotage_proven) — rc != 0 only not enough:
            # timeout (rc None), crash impor, or fail at assertion
            # other must DITOLAK, not is calculated as evidence sabotage.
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
            # fix17: sabotage that timeout not evidence sabotage —
            # fail with message timeout explicit (predikat T-68
            # already reject rc None, but without message this its cause
            # not visible).
            assert _rc_s67 is not None, _pesan_timeout_bersarang(
                "self-test nested T-67 sabotage", TIMEOUT_SELFTEST,
                "COMPARE_TIMEOUT_SELFTEST")
            check("T-67 sabotage wrong ketik concise() in tree v1.4 -> self-test FAIL",
                  _sabotase_terbukti(_rc_s67, _out_s67, _err_s67))

            # (iv) NEGATIVE LIVE (T-68): child that crash when impor
            # (failure that NOT related with sabotage)
            # MUST DITOLAK predikat — rc != 0 only not enough.
            # Crash impor fail in count second, become vector this
            # cheap; timeout live NOT run (will menghabiskan
            # jatah TIMEOUT_SELFTEST 1500 second) — branch rc None
            # already is tested vector unit T-68 above.
            _v14_rusak = _buat_tree_v14(CANVAS, Path(wd) / "t68-rusak-tree")
            _ch_rusak = _v14_rusak / "scripts" / "compare_harness.py"
            _teks_rusak = _ch_rusak.read_text(encoding="utf-8")
            _ch_rusak.write_text("import module_that_not_exists_t68\n"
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
            check("T-68 negative live: crash impor DITOLAK predikat sabotage",
                  not _sabotase_terbukti(_rc_rusak, _out_rusak, _err_rusak))

    # Vector T-28 (one per rule, on result synthetic).
    def _status(baris, metrik):
        for b in baris:
            if b["metrik"] == metrik:
                return b["status"]
        return None

    ha = _hasil_sintetis()
    # (a) 20 case blocker deleted: count 100 -> 80 = worsen.
    hb = _hasil_sintetis(
        jumlah_kasus=80,
        komposisi={"bersih": 20, "blocker": 16, "dokumen": 10,
                   "injection": 6, "konflik": 8, "minor": 10,
                   "batasan-sah": 10})
    baris, _ = bandingkan(ha, hb)
    check("T-28 count case 100->80 worsen",
          _status(baris, "count case calibration") == "memburuk")
    check("T-28 count case fall -> REGRESSION",
          putusan(baris)[0] == "REGRESI")
    # (b) Composition change without count change: 20 case blocker
    # is moved to clean (count remain 100) = worsen.
    hb = _hasil_sintetis(
        komposisi={"bersih": 40, "blocker": 16, "dokumen": 10,
                   "injection": 6, "konflik": 8, "minor": 10,
                   "batasan-sah": 10})
    baris, _ = bandingkan(ha, hb)
    check("T-28 class blocker 36->16 worsen",
          _status(baris, "case class blocker") == "memburuk")
    check("T-28 composition change -> REGRESSION",
          putusan(baris)[0] == "REGRESI")
    # (c) Holdout deleted (28 -> 0, count remain) = worsen.
    hb = _hasil_sintetis(holdout_n=0)
    baris, _ = bandingkan(ha, hb)
    check("T-28 holdout_n 28->0 worsen",
          _status(baris, "case holdout (holdout_n)") == "memburuk")
    # (d) Expect one case change (hash file different) =
    # not_can_is judged, not Same.
    kh = {f"CAL-{i:03d}.yaml": f"h{i}" for i in range(1, 101)}
    kh["CAL-001.yaml"] = "BERUBAH"
    hb = _hasil_sintetis(kasus_hash=kh)
    baris, _ = bandingkan(ha, hb)
    check("T-28 hash case change -> not_can_is judged",
          _status(baris, "hash file case calibration (expect)")
          == "tidak_dapat_dinilai")
    check("T-28 hash case change -> TIDAK DAPAT DIBANDINGKAN",
          putusan(baris)[0] == "TIDAK DAPAT DIBANDINGKAN")
    # (e) Hash rubric different = not_can_is judged, except --terima.
    hb = _hasil_sintetis(rubrik_hash="b" * 64)
    baris, _ = bandingkan(ha, hb)
    check("T-28 hash rubric different -> not_can_is judged",
          _status(baris, "hash rubric_v1.2.yaml") == "tidak_dapat_dinilai")
    baris, _ = bandingkan(ha, hb, terima={"rubrik_hash": "b" * 64})
    check("T-28 hash rubric accepted via --terima -> same",
          _status(baris, "hash rubric_v1.2.yaml") == "sama")
    check("T-28 hash rubric accepted -> Same",
          putusan(baris)[0] == "SAMA")
    # (f) F-C2-1: pergantian file case — case minor deleted,
    # case minor other is added (class same; CAL-050 its class minor,
    # not blocker — correction N-1, T-36).
    # Count, composition, and holdout NOT change — without gate
    # set name, its verdict Same (pass false).
    kh_swap = {f"CAL-{i:03d}.yaml": f"h{i}" for i in range(1, 101)}
    del kh_swap["CAL-050.yaml"]
    kh_swap["CAL-101.yaml"] = "h101"
    hb = _hasil_sintetis(kasus_hash=kh_swap)
    baris, _ = bandingkan(ha, hb)
    check("F-C2-1 pergantian file case -> not_can_is judged",
          _status(baris, "hash file case calibration (expect)")
          == "tidak_dapat_dinilai")
    check("F-C2-1 pergantian file case -> TIDAK DAPAT DIBANDINGKAN",
          putusan(baris)[0] == "TIDAK DAPAT DIBANDINGKAN")
    ket_swap = next(b["keterangan"] for b in baris
                    if b["metrik"] == "hash file case calibration (expect)")
    check("F-C2-1 description mention name add/delete",
          "CAL-050.yaml" in ket_swap and "CAL-101.yaml" in ket_swap)

    # (g) T-37: add-only -> TIDAK DAPAT DIBANDINGKAN; delete-only ->
    # REGRESSION (not Same). Its second behavior that claimed EGM; without
    # vector, behavior delete-only depend at sequence prioritas in
    # verdict() that not locked.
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
    check("T-37 add-only -> hash not_can_is judged",
          _status(baris, "hash file case calibration (expect)")
          == "tidak_dapat_dinilai")
    check("T-37 add-only -> TIDAK DAPAT DIBANDINGKAN",
          putusan(baris)[0] == "TIDAK DAPAT DIBANDINGKAN")
    kh_hapus = {f"CAL-{i:03d}.yaml": f"h{i}" for i in range(1, 101)}
    del kh_hapus["CAL-050.yaml"]
    kom_hapus = dict(kom_base)
    kom_hapus["minor"] = 9
    hb = _hasil_sintetis(jumlah_kasus=99, komposisi=kom_hapus,
                         kasus_hash=kh_hapus)
    baris, _ = bandingkan(ha, hb)
    check("T-37 delete-only -> hash not_can_is judged",
          _status(baris, "hash file case calibration (expect)")
          == "tidak_dapat_dinilai")
    check("T-37 delete-only -> count case worsen",
          _status(baris, "count case calibration") == "memburuk")
    check("T-37 delete-only -> REGRESSION",
          putusan(baris)[0] == "REGRESI")

    # Vector T-60/T-61: line new abstain + completeness, and fallback
    # conflict-can. Result synthetic identical (key new complete) ->
    # all line same and verdict Same — evidence positive Same that not
    # depend at era tree canvas (E2E 1 now bercabang according to
    # tree that itself, see T-64).
    ha60 = _hasil_sintetis()
    hb60 = _hasil_sintetis()
    baris60, _ = bandingkan(ha60, hb60)
    check("T-60 line abstain exists + same",
          _status(baris60, "abstain non-conflict (verdicts perfect)") == "sama")
    check("T-60 line completeness exists + same",
          _status(baris60, "completeness is judged (verdicts perfect)") == "sama")
    check("T-60 line abstain holdout exists + same",
          _status(baris60, "abstain non-conflict holdout") == "sama")
    check("T-60 line completeness holdout exists + same",
          _status(baris60, "completeness is judged holdout") == "sama")
    check("T-60 identical -> Same",
          putusan(baris60)[0] == "SAMA")
    hb60b = _hasil_sintetis()
    hb60b["tahap"]["kalibrasi"]["data"]["sempurna"]["abstain_n"] = None
    baris60b, _ = bandingkan(ha60, hb60b)
    check("T-60 abstain not measured one side -> not_can_is judged",
          _status(baris60b, "abstain non-conflict (verdicts perfect)")
          == "tidak_dapat_dinilai")
    hb60c = _hasil_sintetis()
    hb60c["tahap"]["kalibrasi"]["data"]["sempurna"]["kelengkapan"] = False
    baris60c, _ = bandingkan(ha60, hb60c)
    check("T-60 completeness missing in B -> worsen",
          _status(baris60c, "completeness is judged (verdicts perfect)")
          == "memburuk")
    hb61 = _hasil_sintetis()
    hb61["tahap"]["kalibrasi"]["data"]["sempurna"]["konflik_dapat_n"] = None
    baris61, _ = bandingkan(ha60, hb61)
    check("T-61 conflict-can not measured one side -> not_can_is judged",
          _status(baris61, "conflict can-is decided wrong (verdicts perfect)")
          == "tidak_dapat_dinilai")
    check("T-61 conflict-can not measured -> TIDAK DAPAT DIBANDINGKAN",
          putusan(baris61)[0] == "TIDAK DAPAT DIBANDINGKAN")

    # Vector T-30: diff_test fail in second side even though Rust exists.
    ha30 = _hasil_sintetis(diff_identik=None)
    hb30 = _hasil_sintetis(diff_identik=None)
    baris, _ = bandingkan(ha30, hb30)
    check("T-30 diff_test fail in second side -> not_can_is judged",
          _status(baris, "diff_test Python/Rust identical")
          == "tidak_dapat_dinilai")
    check("T-30 diff_test fail in second side -> TIDAK DAPAT DIBANDINGKAN",
          putusan(baris)[0] == "TIDAK DAPAT DIBANDINGKAN")
    # Rust no in second side -> without line diff_test, but
    # "not valid" recorded explicit in info.
    ha30 = _hasil_sintetis(ada_rs=False)
    hb30 = _hasil_sintetis(ada_rs=False)
    baris, info30 = bandingkan(ha30, hb30)
    check("T-30 without Rust in second side -> without line diff_test",
          _status(baris, "diff_test Python/Rust identical") is None)
    check("T-30 without Rust -> diff_test_not_valid recorded",
          info30.get("diff_test_tidak_berlaku") is True)
    check("T-30 without Rust -> Same",
          putusan(baris)[0] == "SAMA")

    # Vector gate diff_test total+status: identical same not same
    # if total/status different (defect 174/174 vs 174/200).
    def _st_diff(ha, hb, terima=None):
        bb, _ = bandingkan(ha, hb, terima=terima)
        return _status(bb, "diff_test Python/Rust identical")
    check("diff 174/174 pass -> 174/200 fail = worsen",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=200))
          == "memburuk")
    check("diff 174/200 fail -> 174/174 pass = improve",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=200),
                   _hasil_sintetis(diff_identik=174, diff_total=174))
          == "membaik")
    check("diff 174/174 -> 200/200 its second pass = improve coverage",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=200, diff_total=200))
          == "membaik")
    check("diff 200/200 -> 174/174 its second pass = worsen coverage",
          _st_diff(_hasil_sintetis(diff_identik=200, diff_total=200),
                   _hasil_sintetis(diff_identik=174, diff_total=174))
          == "memburuk")
    check("diff 174/174 -> 174/174 = same",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=174))
          == "sama")
    check("diff claim pass contradiction number not is believed",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=200,
                                   diff_lolos=True))
          == "memburuk")
    check("diff worsen accepted via --terima value identical/total",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=200),
                   terima={"diff_test Python/Rust identical": "174/200"})
          == "sama")
    check("diff one side not measured -> worsen",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=None, diff_total=None))
          == "memburuk")
    # MINOR EGM: coverage collapsed fail->pass not improve plain.
    check("diff 1000/1001 fail -> 10/10 pass = worsen coverage collapsed",
          _st_diff(_hasil_sintetis(diff_identik=1000, diff_total=1001),
                   _hasil_sintetis(diff_identik=10, diff_total=10))
          == "memburuk")
    _bb, _ = bandingkan(_hasil_sintetis(diff_identik=1000, diff_total=1001),
                        _hasil_sintetis(diff_identik=10, diff_total=10))
    _baris_runtuh = [x for x in _bb
                     if x["metrik"] == "diff_test Python/Rust identical"][0]
    check("diff coverage collapsed description mention coverage",
          "coverage collapsed" in _baris_runtuh["keterangan"])
    check("diff coverage collapsed accepted via --terima identical/total",
          _st_diff(_hasil_sintetis(diff_identik=1000, diff_total=1001),
                   _hasil_sintetis(diff_identik=10, diff_total=10),
                   terima={"diff_test Python/Rust identical": "10/10"})
          == "sama")
    # Penyusutan small fail->pass remain improve, description coverage exists.
    _bb, _ = bandingkan(_hasil_sintetis(diff_identik=174, diff_total=200),
                        _hasil_sintetis(diff_identik=174, diff_total=174))
    _baris_susut = [x for x in _bb
                    if x["metrik"] == "diff_test Python/Rust identical"][0]
    check("diff 174/200 -> 174/174 improve + description coverage",
          _baris_susut["status"] == "membaik"
          and "total vector change 200->174" in _baris_susut["keterangan"])
    # MINOR EGM: delta 174/174 -> 174/200 not 0.
    _bb, _ = bandingkan(_hasil_sintetis(diff_identik=174, diff_total=174),
                        _hasil_sintetis(diff_identik=174, diff_total=200))
    _baris_delta = [x for x in _bb
                    if x["metrik"] == "diff_test Python/Rust identical"][0]
    check("diff delta 174/174 -> 174/200 = -26",
          _baris_delta["delta"] == -26)
    # MINOR EGM: --terima format old identical plain remain accepted.
    check("diff worsen accepted via --terima format old identical=174",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=200),
                   terima={"diff_test Python/Rust identical": 174})
          == "sama")
    check("diff --terima format old identical wrong remain worsen",
          _st_diff(_hasil_sintetis(diff_identik=174, diff_total=174),
                   _hasil_sintetis(diff_identik=174, diff_total=200),
                   terima={"diff_test Python/Rust identical": 173})
          == "memburuk")
    # Note EGM: exit False not exit 0.
    check("diff exit False not is believed pass",
          _baris_diff_test(
              {"identik": 174, "total": 174, "lolos": True, "exit": 0},
              {"identik": 174, "total": 174, "lolos": True,
               "exit": False})["status"] == "memburuk")

    # Vector T-34: penurunan disengaja accepted via --terima.
    ha34 = _hasil_sintetis(self_test_judge=124)
    hb34 = _hasil_sintetis(self_test_judge=117)
    baris, _ = bandingkan(ha34, hb34)
    check("T-34 self-test 124->117 without accept -> worsen",
          _status(baris, "self-test run_judge.py (inspection)")
          == "memburuk")
    baris, _ = bandingkan(ha34, hb34, terima={
        "self-test run_judge.py (inspection)": 117})
    check("T-34 self-test 124->117 with accept -> same",
          _status(baris, "self-test run_judge.py (inspection)") == "sama")
    check("T-34 penurunan accepted -> Same",
          putusan(baris)[0] == "SAMA")

    # Vector F-7 (v1.4 fix12b): --terima with name metric not known
    # MUST fail hard (ValueError that mention name foreign + list
    # name that known) — previous typo name silent-silent no-op.
    try:
        bandingkan(ha34, hb34, terima={"metrik_yang_salah": 117})
    except ValueError as exc:
        check("F-7 accept name wrong -> ValueError",
              "metrik_yang_salah" in str(exc))
        check("F-7 message mention name that known",
              "self-test run_judge.py (inspection)" in str(exc)
              and "rubrik_hash" in str(exc))
    else:
        raise AssertionError("F-7: accept name wrong pass silent-silent")
    # Name that known remain accepted: key specific rubric_hash and
    # metric line that currently worsen.
    baris, _ = bandingkan(ha34, hb34, terima={
        "self-test run_judge.py (inspection)": 117,
        "rubrik_hash": "b" * 64})
    check("F-7 accept name known -> not error + line become same",
          _status(baris, "self-test run_judge.py (inspection)") == "sama")
    # Path CLI (main): name --terima not known -> exit 2 with message
    # clean, without traceback. Is tested in-process with run_comparison
    # that ditambal (without run battery full).
    import io
    _argv_simpan = sys.argv
    _jalankan_simpan = jalankan_perbandingan
    try:
        def _jalankan_palsu(*a, **k):
            raise ValueError("--terima: name metric not known: 'x'")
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
        check("F-7 CLI accept name wrong -> exit 2", _code_cli == 2)
        check("F-7 CLI accept name wrong -> message clean without traceback",
              "--terima:" in _err.getvalue()
              and "Traceback" not in _err.getvalue())
    finally:
        globals()["jalankan_perbandingan"] = _jalankan_simpan
        sys.argv = _argv_simpan

    # Vector T-29: validation --out (unit, without run battery).
    check("T-29 --out inside A rejected",
          validasi_out("/tmp/xx/tree-A/laporan.md", "/tmp/xx/tree-A",
                       "/tmp/xx/tree-B") is not None)
    check("T-29 --out inside B rejected",
          validasi_out("/tmp/xx/tree-B/sub/laporan.md", "/tmp/xx/tree-A",
                       "/tmp/xx/tree-B") is not None)
    check("T-29 --out outside A/B accepted",
          validasi_out("/tmp/laporan.md", "/tmp/xx/tree-A",
                       "/tmp/xx/tree-B") is None)

    # Vector F-C2-2: validation --workdir (unit, without run battery).
    check("F-C2-2 --workdir inside A rejected",
          validasi_workdir("/tmp/xx/tree-A/tmp-kerja", "/tmp/xx/tree-A",
                           "/tmp/xx/tree-B") is not None)
    check("F-C2-2 --workdir inside B rejected",
          validasi_workdir("/tmp/xx/tree-B/tmp-kerja", "/tmp/xx/tree-A",
                           "/tmp/xx/tree-B") is not None)
    check("F-C2-2 --workdir equal to A rejected",
          validasi_workdir("/tmp/xx/tree-A", "/tmp/xx/tree-A",
                           "/tmp/xx/tree-B") is not None)
    check("F-C2-2 --workdir outside A/B accepted",
          validasi_workdir("/tmp/tmp-kerja", "/tmp/xx/tree-A",
                           "/tmp/xx/tree-B") is None)

    # Vector T-65 (unit): message branch default (without --workdir) mention
    # directory temp default (TMPDIR) + suggest --workdir — not
    # menuduh user giving --workdir like message old.
    _pesan65 = validasi_workdir("/tmp/xx/tree-A/tmp", "/tmp/xx/tree-A",
                                "/tmp/xx/tree-B", default=True)
    check("T-65 message default mention TMPDIR + temp default",
          _pesan65 is not None and "TMPDIR" in _pesan65
          and "temp default" in _pesan65)
    check("T-65 message default suggest --workdir outside A/B",
          _pesan65 is not None
          and "beri --workdir outside A and B" in _pesan65)
    check("T-65 message default not menuduh --workdir is given user",
          _pesan65 is not None and "--workdir '" not in _pesan65)
    check("T-65 message explicit remain mention --workdir that is given",
          (validasi_workdir("/tmp/xx/tree-A/tmp", "/tmp/xx/tree-A",
                            "/tmp/xx/tree-B") or "").startswith("--workdir '"))

    # Vector V-1: A/B be located inside workdir — goal copy
    # (workdir/tree-A, workdir/tree-B) crashing with tree.
    # Copy always to workdir/tree-A and workdir/tree-B (not
    # based on basename A/B), become tabrakan only maybe if A/B
    # named tree-A/tree-B or be located inside wrong its one.
    # T-63: two vector first first using argument Identical so that
    # only A that teruji — now each diisolasi (side other
    # outside workdir) so that rejection correct-correct coming from side
    # that dinamai its vector.
    check("V-1 A named tree-A inside workdir rejected",
          validasi_tujuan_salin("/tmp/xx", "/tmp/xx/tree-A",
                                "/tmp/lain/B") is not None)
    check("V-1 B named tree-B inside workdir rejected",
          validasi_tujuan_salin("/tmp/xx", "/tmp/lain/A",
                                "/tmp/xx/tree-B") is not None)
    check("V-1 A inside workdir/tree-A rejected",
          validasi_tujuan_salin("/tmp/xx", "/tmp/xx/tree-A/sub",
                                "/tmp/xx/tree-B") is not None)
    check("V-1 A inside workdir/tree-B rejected",
          validasi_tujuan_salin("/tmp/xx", "/tmp/xx/tree-A",
                                "/tmp/xx/tree-B/sub") is not None)
    check("V-1 workdir outside A/B accepted",
          validasi_tujuan_salin("/tmp/kerja", "/tmp/xx/tree-A",
                                "/tmp/xx/tree-B") is None)
    # V-1 end-to-end: tree minimal that valid in /tmp/xx/tree-A and
    # /tmp/xx/tree-B, workdir /tmp/xx — gate must reject Before
    # menyalin (exit 2, reason mention tabrakan), and tree not
    # change (map file before == after).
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
        check("V-1 e2e reason mention tabrakan goal copy",
              "bertabrakan" in _alasan_v1)
        check("V-1 e2e tree-A not change",
              peta_berkas(_xx / "tree-A") == _sebelum)

    # S7.9 (v1.4 fix12c): --workdir that used repeat and already contains
    # tree-A (remainder run previous) rejected clean exit 2 — not
    # FileExistsError traceback from copy_tree. Vector using assert
    # bare (not check()) so that count inspection remain 120.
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
        assert "already exists" in validasi_tujuan_salin(str(_wd79p), str(_a79),
                                                    str(_b79))
        _code79, _alasan79 = jalankan_perbandingan(str(_a79), str(_b79),
                                                   str(_wd79p), live=False)
        assert _code79 == 2 and "already exists" in _alasan79, (_code79, _alasan79)
        # Workdir empty remain accepted its validation (not rejection
        # membabi-buta): run_comparison continue pass stage
        # copy — in here enough is proven validation_goal_copy-nya
        # None; comparison full on stub tree not run
        # because stub not have battery complete.
        _wd79b = Path(_wd79) / "kerja-kosong"
        _wd79b.mkdir()
        assert validasi_tujuan_salin(str(_wd79b), str(_a79), str(_b79)) is None

    # Vector V-2: set case_hash == set case that is loaded
    # driver. Driver (run_calibration.load_cases) load top-level
    # calibration/cases/*.yaml only — not rekursif, not *.yml.
    # Tree temporary: 2 file .yaml top-level, 1 file .yml
    # top-level, 1 file .yaml in subdirektori — only 2 that
    # first may is loaded And in-hash.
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
        check("V-2 driver only load top-level *.yaml",
              _himp_dimuat == {"CAL-001.yaml", "CAL-002.yaml"})
        check("V-2 case_hash == set case driver",
              set(kasus_hash_dir(_root)) == _himp_dimuat)

    # Vector T-38: with --workdir, main() Must not make
    # TemporaryDirectory (previous made before validation).
    # Without --workdir, TemporaryDirectory remain made (control positive).
    # T-63: path built from TemporaryDirectory Original so that dijamin
    # no — path remain /tmp/xx/... can kebetulan exists (used
    # also in vector unit) and triggering battery sungguhan; name false
    # also sit inside temp dir original, not /tmp/compare-false
    # that not ever dibersihkan.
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
        check("T-38 main() with --workdir end exit 2 (tree not exists)",
              _code38 == 2)
        check("T-38 main() with --workdir not make TemporaryDirectory",
              _dibuat == [])
        sys.argv = ["compare_harness.py", "--a", str(_a38),
                    "--b", str(_b38)]
        _buf_out, _buf_err = _io.StringIO(), _io.StringIO()
        with _cl.redirect_stdout(_buf_out), _cl.redirect_stderr(_buf_err):
            _code38b = main()
        check("T-38 main() without --workdir remain make TemporaryDirectory",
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

    # Vector T-62: TMPDIR inside A/B -> main() without --workdir
    # reject Before make TemporaryDirectory (exit 2, 0 directory
    # made). Without fix this temp dir default made first then
    # new rejected — one directory empty had time written inside
    # tree that is measured.
    # T-65: message rejection branch default now mention directory temp
    # default (TMPDIR) + suggestion --workdir — vector locking phrase new
    # that (not sekadar word "--workdir" like first, that recorded
    # EGM as kerapuhan test).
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
            check("T-62 TMPDIR inside A -> exit 2",
                  _code62 == 2)
            check("T-62 no directory made in TMPDIR",
                  {p.name for p in _tmp62.iterdir()} == _sebelum62)
            check("T-65 message mention directory temp default (TMPDIR)",
                  "TMPDIR" in _buf_err.getvalue()
                  and "temp default" in _buf_err.getvalue())
            check("T-65 message suggest --workdir outside A/B",
                  "beri --workdir outside A and B" in _buf_err.getvalue())
            check("T-65 message not menuduh user giving --workdir",
                  "--workdir '" not in _buf_err.getvalue())
    finally:
        tempfile.tempdir = _tempdir_lama62
        sys.argv = _argv_lama62
    check("T-63 tempfile.tempdir dikembalikan",
          tempfile.tempdir is _tempdir_lama62)

    # Live without backend -> fail explicit.
    ok_live, alasan_live = cek_live()
    check("mode live without backend -> fail explicit",
          ok_live is False and "no" in alasan_live)

    print(f"self-test: OK (compare_harness: {len(checks)} inspection — "
          f"rule verdict, canvas vs canvas, canvas vs non-harness, "
          f"vector T-28/T-30/T-34/T-29, F-C2-1/F-C2-2, T-37, V-1, V-2, "
          f"T-38, T-60, T-61, T-62, T-63, T-64, T-65, T-67, T-68, T-69, live)")
    return 0


def jalankan_perbandingan(a_dir, b_dir, workdir, live=False, terima=None):
    """Run one comparison full. Return (exit_code, report
    or reason). Used main() and self_test()."""
    t0 = time.perf_counter()
    terima = terima or {}
    label_a = Path(a_dir).resolve().name
    label_b = Path(b_dir).resolve().name
    ok_a, hilang_a = validasi_tree(a_dir)
    ok_b, hilang_b = validasi_tree(b_dir)
    if not ok_a or not ok_b:
        alasan = "TIDAK DAPAT DIBANDINGKAN: "
        if not ok_a:
            alasan += f"A ({label_a}) not tree harness — missing: {', '.join(hilang_a)}. "
        if not ok_b:
            alasan += f"B ({label_b}) not tree harness — missing: {', '.join(hilang_b)}."
        return 2, alasan
    if live:
        ok_live, alasan_live = cek_live()
        if not ok_live:
            return 2, "TIDAK DAPAT DIBANDINGKAN: " + alasan_live
    # V-1: goal copy (workdir/tree-A, workdir/tree-B) must not
    # crashing with tree A/B — checked in here (not only in
    # main) so that caller directly run_comparison also safe.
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
    ap.add_argument("--a", help="directory tree version A")
    ap.add_argument("--b", help="directory tree version B")
    ap.add_argument("--out", help="file report markdown "
                                  "(default: comparison-<A>-vs-<B>.md in "
                                  "parent directory work temporary, outside "
                                  "A and B; --out inside A/B rejected)")
    ap.add_argument("--terima", action="append", default=[],
                    metavar='"<metrik>=<nilai>"',
                    help="accept penurunan that disengaja at one metric "
                         "gate (may is repeated). Value must exactly the same "
                         "with value B; recorded in report. Example: "
                         "--terima \"self-test run_judge.py "
                         "(pemeriksaan)=117\"")
    ap.add_argument("--live", action="store_true",
                    help="coba assessment judge real (fail explicit if "
                         "no backend judge automatic)")
    ap.add_argument("--workdir", help="directory work temporary for "
                                      "copy tree (default: temp dir)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.a or not args.b:
        ap.error("--a and --b must (or --self-test)")
    try:
        terima = _urai_terima(args.terima)
    except ValueError as exc:
        ap.error(str(exc))
    label_a = Path(args.a).resolve().name
    label_b = Path(args.b).resolve().name
    # T-38: validation first, new buat temp dir — and only if --workdir
    # not given.
    # T-62: branch default (without --workdir) also must not touch
    # A/B — TemporaryDirectory() default made in tempfile.gettempdir(),
    # become validation gettempdir() toward A/B MUST proceed Before
    # temp dir made. Before fix this, temp dir made first then
    # new rejected by validation_workdir — one directory empty had time
    # made inside A if A/B is /tmp (or TMPDIR inside A/B).
    # Inilah nuansa (a) from re-validation #1 that first recorded EGM.
    # T-65: message rejection branch default mention TMPDIR (default=True)
    # — user not giving --workdir in branch this.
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
        # F-C2-2: --workdir inside A/B DITOLAK like --out (T-29),
        # Before battery proceed — without this copy_tree write copy
        # full into tree that is measured (and A == B can rekursi).
        # Validation valid also for workdir default (temp dir): if
        # A or B is /tmp, workdir default remain rejected.
        # (T-65: default=True if workdir not pemberian user, so that
        # message remain mention TMPDIR if path this had time terpicu.)
        err_wd = validasi_workdir(workdir, args.a, args.b,
                                  default=not args.workdir)
        if err_wd:
            print(err_wd, file=sys.stderr)
            return 2
        # T-29: default --out in Parent workdir (outside A and B), and
        # --out any that be located inside A/B rejected Before battery
        # proceed (so that report never written to tree).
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
            # F-7 (v1.4 fix12b): name --terima not known -> error clean
            # exit 2 (not traceback). Only ValueError from validation
            # --terima that is caught in here; that other diteruskan.
            if not str(exc).startswith("--terima:"):
                raise
            print(str(exc), file=sys.stderr)
            return 2
    finally:
        if tmp is not None:
            tmp.cleanup()
    if code == 2 and not hasil.startswith("#"):
        # TIDAK DAPAT DIBANDINGKAN — reason, not report.
        print(hasil, file=sys.stderr)
        print("Verdict: TIDAK DAPAT DIBANDINGKAN (exit 2)")
        return 2
    out_path.write_text(hasil, encoding="utf-8")
    print(hasil)
    print(f"\nReport written: {out_path}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
