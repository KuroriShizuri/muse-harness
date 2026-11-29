#!/usr/bin/env python3
"""Pemantauan laju verdict + skor tren + log override (judge-harness v1.3).

Tiga hal, semuanya membaca runs/runs.jsonl (tidak pernah mengubahnya):

1. Laju verdict (rubrik §7): % VALID / TIDAK VALID / UNCLEAR dari run
   judge dalam 30 hari terakhir (jendela berakhir di timestamp run
   terbaru di log — deterministik, bisa diuji). Bila n >= 5 dan laju
   TIDAK VALID <5% atau >95% -> peringatan "mencurigakan, kalibrasi
   mungkin bergeser" (mendekati 0% atau 100% patut dicurigai). Bila
   n < 5 -> "sampel terlalu kecil, laju tidak bisa dinilai".
   Baris kind "preflight-fail" (TIDAK VALID otomatis, bukan verdict
   judge) dan "n3-summary" (ringkasan, bukan run) TIDAK masuk hitungan
   laju judge — keduanya dilaporkan terpisah.
2. Skor tren (bukan verdict): tiap run bernilai
   skor = 100 - 25*pemblokir - 10*dokumen - 3*minor, dibatasi 0..100.
   Skor rata-rata per bulan (YYYY-MM) + delta vs bulan sebelumnya
   (naik/turun). Rumus ini TIDAK PERNAH menentukan verdict — aturan
   "0 pemblokir = VALID" tetap menjadi gerbang (ResearchRubrics rec b:
   skor rata-rata menyembunyikan satu pemblokir). Run log lama tanpa
   severity_counts (sebelum v1.3) tidak punya skor — dicatat "tanpa
   rincian keparahan" dan tidak masuk tren (bukan ditebak).
3. Log override manusia: `monitor.py --override` mencatat override ke
   runs/overrides.jsonl — TIDAK PERNAH mengubah baris runs.jsonl yang
   sudah ada. Override yang dicatat: run_id, verdict lama, verdict
   baru, alasan, siapa. Validasi: run_id harus ada di log (cocok dengan
   field run_id ATAU ts — log lama tidak punya run_id), verdict baru
   harus VALID/TIDAK VALID/UNCLEAR, bila --old-verdict diberi harus
   cocok dengan verdict tercatat (mencegah override pada run yang salah).

Penggunaan:
  python3 monitor.py [--log runs/runs.jsonl] [--json]
  python3 monitor.py --override --run-id <id-atau-ts> --new-verdict VALID \\
      --reason "terlalu keras: ..." --who "nama" [--old-verdict "TIDAK VALID"]
  python3 monitor.py --self-test
"""
import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_LOG = HERE.parent / "runs" / "runs.jsonl"
DEFAULT_OVERRIDES = HERE.parent / "runs" / "overrides.jsonl"

VERDICTS = ("VALID", "TIDAK VALID", "UNCLEAR")
WINDOW_DAYS = 30
MIN_SAMPLE = 5
SUSPICIOUS_LOW = 0.05
SUSPICIOUS_HIGH = 0.95


def _parse_ts(ts):
    try:
        dt = datetime.fromisoformat(str(ts))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def load_runs(log_path):
    """Baca runs.jsonl. Kembalikan (records, baris_rusak)."""
    p = Path(log_path)
    records, bad = [], 0
    if not p.is_file():
        return records, bad
    for ln in p.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        try:
            records.append(json.loads(ln))
        except json.JSONDecodeError:
            bad += 1
    return records, bad


def trend_score(severity_counts):
    """Skor tren 0..100 dari rincian keparahan; None bila tidak ada rincian."""
    if not isinstance(severity_counts, dict):
        return None
    if not any(k in severity_counts for k in ("pemblokir", "dokumen", "minor")):
        return None
    s = (100 - 25 * int(severity_counts.get("pemblokir", 0))
         - 10 * int(severity_counts.get("dokumen", 0))
         - 3 * int(severity_counts.get("minor", 0)))
    return max(0, min(100, s))


def report(log_path=None, overrides_path=None):
    log = Path(log_path) if log_path else DEFAULT_LOG
    records, bad_lines = load_runs(log)
    judge_runs = [r for r in records if r.get("kind", "run") == "run"]
    preflight_fails = [r for r in records if r.get("kind") == "preflight-fail"]
    summaries = [r for r in records if r.get("kind") == "n3-summary"]

    dated = [(r, _parse_ts(r.get("ts"))) for r in judge_runs]
    dated = [(r, dt) for r, dt in dated if dt is not None]
    out = {"total_baris": len(records), "baris_rusak": bad_lines,
           "run_judge": len(judge_runs),
           "preflight_gagal_otomatis": len(preflight_fails),
           "ringkasan_n3": len(summaries)}
    if not dated:
        out.update({"jendela": None, "laju": None,
                    "peringatan": ["belum ada run judge di log"],
                    "tren_bulanan": [], "tanpa_skor": 0})
        return out

    end = max(dt for _, dt in dated)
    start = end - timedelta(days=WINDOW_DAYS)
    window = [(r, dt) for r, dt in dated if dt >= start]
    counts = {v: 0 for v in VERDICTS}
    for r, _ in window:
        if r.get("verdict") in counts:
            counts[r["verdict"]] += 1
    n = len(window)
    rates = {v: (counts[v] / n if n else 0.0) for v in VERDICTS}
    warnings = []
    if n < MIN_SAMPLE:
        warnings.append(f"sampel terlalu kecil (n={n} dalam 30 hari) — "
                        "laju tidak bisa dinilai")
    else:
        tv = rates["TIDAK VALID"]
        if tv < SUSPICIOUS_LOW or tv > SUSPICIOUS_HIGH:
            arah = "mendekati 0%" if tv < SUSPICIOUS_LOW else "mendekati 100%"
            warnings.append(f"mencurigakan, kalibrasi mungkin bergeser: laju "
                            f"TIDAK VALID {tv:.0%} dari {n} run ({arah}) — "
                            "periksa set kalibrasi / prompt / model")
    out["jendela"] = {"dari": start.date().isoformat(),
                      "sampai": end.date().isoformat(), "n": n}
    out["laju"] = {"jumlah": counts,
                   "persen": {v: round(rates[v] * 100, 1) for v in VERDICTS}}
    out["peringatan"] = warnings

    # Tren bulanan dari skor tren.
    by_month = {}
    no_score = 0
    for r, dt in dated:
        s = trend_score(r.get("severity_counts"))
        if s is None:
            no_score += 1
            continue
        by_month.setdefault(dt.strftime("%Y-%m"), []).append(s)
    trend = []
    prev = None
    for month in sorted(by_month):
        scores = by_month[month]
        mean = round(sum(scores) / len(scores), 1)
        delta = None if prev is None else round(mean - prev, 1)
        trend.append({"bulan": month, "n": len(scores),
                      "skor_rata2": mean, "delta_vs_bulan_lalu": delta})
        prev = mean
    out["tren_bulanan"] = trend
    out["tanpa_skor"] = no_score

    ov = Path(overrides_path) if overrides_path else DEFAULT_OVERRIDES
    out["override_tercatat"] = 0
    if ov.is_file():
        out["override_tercatat"] = sum(
            1 for ln in ov.read_text(encoding="utf-8").splitlines() if ln.strip())
    return out


def do_override(log_path, overrides_path, run_ref, new_verdict, reason, who,
                old_verdict=None):
    """Catat override. Kembalikan (ok, pesan). TIDAK PERNAH menyentuh runs.jsonl."""
    if new_verdict not in VERDICTS:
        return False, f"verdict baru harus salah satu dari {VERDICTS}"
    if not reason or not reason.strip():
        return False, "alasan override wajib diisi"
    if not who or not who.strip():
        return False, "--who wajib diisi (siapa yang meng-override)"
    records, _ = load_runs(log_path)
    target = None
    for r in records:
        if r.get("run_id") == run_ref or r.get("ts") == run_ref:
            target = r
            break
    if target is None:
        return False, f"run tidak ditemukan di log: {run_ref!r}"
    if target.get("kind") == "n3-summary":
        return False, "yang di-override adalah run judge, bukan baris ringkasan N=3"
    if old_verdict is not None and target.get("verdict") != old_verdict:
        return False, (f"verdict tercatat run ini adalah "
                       f"{target.get('verdict')!r}, bukan {old_verdict!r} — "
                       "override dibatalkan (mencegah override pada run yang salah)")
    rec = {"ts": datetime.now(timezone.utc).astimezone().isoformat(),
           "run_id": target.get("run_id") or target.get("ts"),
           "run_ts": target.get("ts"),
           "old_verdict": target.get("verdict"),
           "new_verdict": new_verdict,
           "reason": reason.strip(), "who": who.strip()}
    ov = Path(overrides_path) if overrides_path else DEFAULT_OVERRIDES
    ov.parent.mkdir(parents=True, exist_ok=True)
    with ov.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return True, (f"override tercatat ke {ov}: {rec['old_verdict']} -> "
                  f"{new_verdict} (run {rec['run_id']})")


def _print_report(rep):
    print(f"total baris log: {rep['total_baris']} "
          f"(run judge: {rep['run_judge']}, preflight gagal otomatis: "
          f"{rep['preflight_gagal_otomatis']}, ringkasan N=3: {rep['ringkasan_n3']}, "
          f"baris rusak: {rep['baris_rusak']})")
    if rep["jendela"]:
        j = rep["jendela"]
        print(f"jendela 30 hari: {j['dari']} s.d. {j['sampai']} (n={j['n']})")
        print(f"laju verdict: {rep['laju']['jumlah']} "
              f"({rep['laju']['persen']})")
    for w in rep["peringatan"]:
        print(f"  ! {w}")
    if rep["tren_bulanan"]:
        print("tren skor bulanan (100 - 25*pemblokir - 10*dokumen - 3*minor):")
        for t in rep["tren_bulanan"]:
            d = (f" delta {t['delta_vs_bulan_lalu']:+.1f}"
                 if t["delta_vs_bulan_lalu"] is not None else " (bulan pertama)")
            print(f"  {t['bulan']}: n={t['n']}, rata-rata {t['skor_rata2']}{d}")
    else:
        print("tren bulanan: belum bisa dihitung (tidak ada skor)")
    if rep["tanpa_skor"]:
        print(f"  ({rep['tanpa_skor']} run tanpa rincian keparahan — tidak masuk tren)")
    print(f"override tercatat: {rep['override_tercatat']}")


def self_test():
    import tempfile
    checks = []

    def check(name, cond):
        assert cond, name
        checks.append(name)

    def mk_run(ts, verdict, sev=None, kind="run", rid=None):
        r = {"ts": ts, "project": "UJI", "version": "vX", "backend": "manual",
             "model": "manual", "verdict": verdict, "judge_verdict": verdict,
             "findings": [], "warnings": [], "warnings_count": 0,
             "cost": None, "cost_unit": None}
        if sev is not None:
            r["severity_counts"] = sev
        if kind != "run":
            r["kind"] = kind
        if rid:
            r["run_id"] = rid
        return r

    def write_log(d, records, name="runs.jsonl"):
        p = Path(d) / name
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records),
                     encoding="utf-8")
        return str(p)

    with tempfile.TemporaryDirectory() as d:
        # --- laju: 10 run dalam jendela (7 VALID, 2 TIDAK VALID, 1 UNCLEAR) ---
        recs = []
        base = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)
        for i in range(7):
            recs.append(mk_run((base + timedelta(days=i)).isoformat(), "VALID",
                               {"pemblokir": 0, "dokumen": 0, "minor": 1, "tidak-diketahui": 0},
                               rid=f"r-valid-{i}"))
        for i in range(2):
            recs.append(mk_run((base + timedelta(days=7 + i)).isoformat(), "TIDAK VALID",
                               {"pemblokir": 1, "dokumen": 1, "minor": 0, "tidak-diketahui": 0},
                               rid=f"r-tv-{i}"))
        recs.append(mk_run((base + timedelta(days=9)).isoformat(), "UNCLEAR",
                           {"pemblokir": 0, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                           rid="r-unc"))
        # 1 run lama (>30 hari dari run terbaru) — harus di luar jendela.
        recs.append(mk_run((base - timedelta(days=60)).isoformat(), "TIDAK VALID",
                           {"pemblokir": 2, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                           rid="r-lama"))
        # 1 run log lama tanpa severity_counts + 1 preflight-fail + 1 n3-summary.
        old = mk_run((base + timedelta(days=1)).isoformat(), "VALID", None, rid="r-lama-format")
        recs.append(old)
        recs.append(mk_run((base + timedelta(days=2)).isoformat(), "TIDAK VALID",
                           None, kind="preflight-fail", rid="r-pf"))
        recs.append(mk_run((base + timedelta(days=3)).isoformat(), "VALID",
                           None, kind="n3-summary", rid="r-sum"))
        log = write_log(d, recs)
        rep = report(log, str(Path(d) / "overrides.jsonl"))
        check("laju: run judge dihitung (tanpa preflight-fail/summary)",
              rep["run_judge"] == 12)
        check("laju: jendela n=11 (run 60 hari lalu di luar)",
              rep["jendela"]["n"] == 11)
        check("laju: jumlah 7/2/1 + 1 run lama-format VALID",
              rep["laju"]["jumlah"] == {"VALID": 8, "TIDAK VALID": 2, "UNCLEAR": 1})
        check("laju: TIDAK VALID 18,2% -> tidak ada peringatan mencurigakan",
              rep["laju"]["persen"]["TIDAK VALID"] == 18.2 and not rep["peringatan"])
        check("tren: run tanpa skor tidak masuk tren (hanya r-lama-format)",
              rep["tanpa_skor"] == 1)
        # tren memakai semua run ber-tanggal (bukan hanya jendela): bulan
        # 2026-09 (r-lama, skor 50) + 2026-11 (10 run berskor).
        months = {t["bulan"]: t for t in rep["tren_bulanan"]}
        check("tren: dua bulan tercatat", set(months) == {"2026-09", "2026-11"})
        check("tren: skor bulan 09 = 50 (100-25*2)",
              months["2026-09"]["skor_rata2"] == 50.0)
        # skor bulan 11: 7x97 (minor 1) + 2x65 (1 pemblokir + 1 dokumen) + 1x100 = (679+130+100)/10 = 90,9
        check("tren: skor bulan 11 = 90,9",
              months["2026-11"]["skor_rata2"] == 90.9)
        check("tren: delta bulan 11 = +40,9",
              months["2026-11"]["delta_vs_bulan_lalu"] == 40.9)

        # --- laju mencurigakan: 20 run semua VALID -> 0% TIDAK VALID ---
        recs2 = [mk_run((base + timedelta(days=i)).isoformat(), "VALID",
                        {"pemblokir": 0, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                        rid=f"s{i}") for i in range(20)]
        log2 = write_log(d, recs2, "runs2.jsonl")
        rep2 = report(log2, str(Path(d) / "overrides.jsonl"))
        check("laju 0% TIDAK VALID -> peringatan mencurigakan",
              any("mencurigakan" in w for w in rep2["peringatan"]))

        # --- laju 100% TIDAK VALID ---
        recs3 = [mk_run((base + timedelta(days=i)).isoformat(), "TIDAK VALID",
                        {"pemblokir": 1, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                        rid=f"t{i}") for i in range(20)]
        log3 = write_log(d, recs3, "runs3.jsonl")
        rep3 = report(log3, str(Path(d) / "overrides.jsonl"))
        check("laju 100% TIDAK VALID -> peringatan mencurigakan",
              any("mencurigakan" in w for w in rep3["peringatan"]))

        # --- sampel kecil: 3 run ---
        log4 = write_log(d, recs2[:3], "runs4.jsonl")
        rep4 = report(log4, str(Path(d) / "overrides.jsonl"))
        check("sampel n=3 -> peringatan sampel terlalu kecil",
              any("sampel terlalu kecil" in w for w in rep4["peringatan"]))

        # --- skor tren: clamp 0..100 ---
        check("skor: 5 pemblokir -> clamp 0",
              trend_score({"pemblokir": 5, "dokumen": 0, "minor": 0}) == 0)
        check("skor: tanpa temuan -> 100",
              trend_score({"pemblokir": 0, "dokumen": 0, "minor": 0}) == 100)
        check("skor: tanpa rincian -> None", trend_score(None) is None)
        check("skor: 1 pemblokir + 2 dokumen + 3 minor = 46",
              trend_score({"pemblokir": 1, "dokumen": 2, "minor": 3}) == 46)

        # --- override ---
        ov_path = str(Path(d) / "overrides.jsonl")
        before = Path(log).read_bytes()
        ok, msg = do_override(log, ov_path, "r-tv-0", "VALID",
                              "terlalu keras: temuan sebenarnya dokumen", "penguji",
                              old_verdict="TIDAK VALID")
        check("override valid -> ok", ok)
        check("override -> runs.jsonl TIDAK berubah",
              Path(log).read_bytes() == before)
        ov_recs = [json.loads(ln) for ln in Path(ov_path).read_text(encoding="utf-8").splitlines()]
        check("override -> 1 baris overrides.jsonl, isi lengkap",
              len(ov_recs) == 1 and ov_recs[0]["old_verdict"] == "TIDAK VALID"
              and ov_recs[0]["new_verdict"] == "VALID"
              and ov_recs[0]["who"] == "penguji"
              and ov_recs[0]["run_id"] == "r-tv-0")
        ok2, msg2 = do_override(log, ov_path, "tidak-ada", "VALID", "x", "y")
        check("override run tak dikenal -> gagal", not ok2)
        ok3, _ = do_override(log, ov_path, "r-tv-1", "VALID", "x", "y",
                             old_verdict="VALID")
        check("override old-verdict tidak cocok -> gagal", not ok3)
        ok4, _ = do_override(log, ov_path, "r-tv-1", "SETENGAH VALID", "x", "y")
        check("override verdict baru tidak dikenal -> gagal", not ok4)
        ok5, _ = do_override(log, ov_path, "r-tv-1", "VALID", "", "y")
        check("override tanpa alasan -> gagal", not ok5)
        # override lewat ts (log lama tanpa run_id).
        old_ts = old["ts"]
        ok6, _ = do_override(log, ov_path, old_ts, "TIDAK VALID",
                             "tinjau ulang: ternyata ada pemblokir", "penguji")
        check("override lewat ts (log lama) -> ok", ok6)

    print(f"self-test: OK (monitor: {len(checks)} pemeriksaan — laju, tren, override)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log", default=str(DEFAULT_LOG))
    ap.add_argument("--json", action="store_true", help="keluaran JSON mentah")
    ap.add_argument("--override", action="store_true")
    ap.add_argument("--run-id", help="run_id atau ts run yang di-override")
    ap.add_argument("--old-verdict", help="verdict tercatat yang diharapkan")
    ap.add_argument("--new-verdict", help="verdict baru")
    ap.add_argument("--reason", help="alasan override")
    ap.add_argument("--who", help="siapa yang meng-override")
    ap.add_argument("--overrides", default=str(DEFAULT_OVERRIDES))
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if args.override:
        if not args.run_id or not args.new_verdict or not args.reason or not args.who:
            ap.error("--override butuh --run-id, --new-verdict, --reason, --who")
        ok, msg = do_override(args.log, args.overrides, args.run_id,
                              args.new_verdict, args.reason, args.who,
                              old_verdict=args.old_verdict)
        print(msg)
        return 0 if ok else 1
    rep = report(args.log, args.overrides)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        _print_report(rep)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
