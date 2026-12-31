#!/usr/bin/env python3
"""Pemantauan rate verdict + score trend + log override (judge-harness v1.3).

Three matter, its all read runs/runs.jsonl (never its change):

1. Rate verdict (rubric §7): % VALID / TIDAK VALID / UNCLEAR from
   Validation judge in 30 day last (window end in timestamp
   validation latest in log — deterministic, can is tested). One validation =
   one entry rate: run N=1 (line kind "run" without n3_group) is calculated
   per line; group N=3 is calculated ONE times through line summary
   n3-summary (verdict final) — three sub-run-nya not three validation
   (T-13: calculating its third condong to validation berisiko high).
   Group N=3 without summary dikeluarkan from rate and is calculated separate
   (n3_without_summary); summary without sub-run in log this also
   dikeluarkan. If n >= 5 and rate TIDAK VALID <5% or >95% ->
   warning "suspicious, calibration maybe shift" (approaching 0%
   or 100% patut is suspected). If n < 5 -> "sample too small,
   rate cannot is judged". Line kind "preflight-fail" (TIDAK VALID
   automatic, not verdict judge), "n3-summary" without group, and
   "backend-fail" (failure infrastruktur, not verdict — T-13)
   NOT enter count rate judge — its all reported separate.
   Trend score remain per-run (not per-validation) — didokumentasikan.
2. Score trend (not verdict): each run bernilai
   score = 100 - 25*blocker - 10*document - 3*minor, limited 0..100.
   Score flat-flat per month (YYYY-MM) + delta vs month previous
   (rise/fall). Rumus this Never determine verdict — rule
   "0 blocker = VALID" remain become gate (pattern criterion binary rec b:
   score flat-flat hide one blocker). Run log old without
   severity_counts (before v1.3) not have score — recorded "without
   rincian keparahan" and not enter trend (not guessed).
3. Log override human: `monitor.py --override` noting override to
   runs/overrides.jsonl — Never change line runs.jsonl that
   already exists. Override that recorded: run_id, verdict old, verdict
   new, reason, who. Validation: run_id must exists in log (match with
   field run_id Or ts — log old not have run_id), verdict new
   must VALID/TIDAK VALID/UNCLEAR, if --old-verdict is given must
   match with verdict recorded (mencegah override at run that wrong).
   F-4 (v1.4 fix12c): if --overrides NOT given, file
   overrides follow directory --log (not default beside
   script) — override for log scratch Must not mendarat in
   runs/overrides.jsonl canonical. If --log also not given
   (log canonical), used default old runs/overrides.jsonl. --overrides
   that given explicit always win.
4. Score kepercayaan agent (§17.6, KERANGKA Q6 round 8 — threshold IS POSTPONED):
   `monitor.py --agent` read runs/agent_claims.jsonl (jejak Separate
   from rate verdict judge): precision = ENDURE / (ENDURE + IS REFUTED)
   on 20 claim that most final CLOSED (urut closed_ts — D-8 fix4:
   sequence file is sequence add, not sequence closure) +
   limit below Wilson 95%, gap = CELAH_CAKUPAN in 20 claim that
   most final closed that / count claim in window 20 that.
   TIDAK_TERUJI not enter denominator.
   `monitor.py --agent-add` noting claim new (coverage must diisi);
   `--agent-close` closing claim (written EGM/parent, not agent
   pembuat claim). Threshold 0.80 / 20 claim Not yet is set — need
   history claim (pengisian repeat manual 29 Nov); report calculating +
   report, not menegakkan gate.
5. Alarm drift SPRT/CUSUM (eksperimen conformal/SPRT 11 Dec 2026):
   two stream Separate from field optional in runs.jsonl — escape
   (blocker+injection pass strict) and false-blocker
   (clean/document/minor/limit-valid hit PEMBLOKIR). Field that
   read: `escape: bool` Or `false_blocker: bool`, or pair
   `drift_stream: "escape"|"false-blocker"` + `drift_event: bool`;
   `epoch` (or `epoch_promotion`) mark epoch promotion
   template/model. SPRT Wald H0 p=2% vs H1 p=10%, alpha=beta=5%
   (inkremen LLR event +1,609, not-event -0,085; alarm
   LLR >= +2,944, accept H0 LLR <= -2,944) proceed PER EPOCH:
   epoch new start LLR=0, verdict (alarm/accept) ending epoch
   that — line after verdict in epoch that same not menggerakkan
   LLR again (is calculated `after_verdict`). CUSUM one side h=4
   proceed KONTINU cross epoch (reset in 0 from below), alarm
   ter-latch until line `kind: "drift-reset"` ber-`drift_stream`
   that same recorded after adjudication (`by` + `reason` must —
   reset bare rejected). Alarm SPRT epoch old also endure
   in warning until drift-reset/adjudication that or epoch new
   achieve its verdict itself; one line clean labeled epoch
   new not membungkamnya. Label epoch in-strip; label
   "(without epoch)" terlarang (tabrakan with line without epoch);
   epoch that appear again non-kontigu marked + diperingatkan.
   Sequence stream = sequence
   line log (pencatat must mengacak/strata per class). Alarm
   NOT verdict: it triggering adjudication case in window that (label
   ambiguous can menggerakkan statistik). Log old without field drift
   reported "not yet exists data drift", not is considered clean.

Usage:
  python3 monitor.py [--log runs/runs.jsonl] [--json]
  python3 monitor.py --override --run-id <id-or-ts> --new-verdict VALID \\
      --reason "too hard: ..." --who "name" [--old-verdict "TIDAK VALID"]
  python3 monitor.py --agent [--claims runs/agent_claims.jsonl] [--json]
  python3 monitor.py --agent-add --klaim-id V-112 --pernyataan "GREEN" \\
      --cakupan "selftest:run_judge,calibration:102" [--di-luar-cakupan "content document"] \\
      [--artefak-sha <sha>] [--claims ...]
  python3 monitor.py --agent-close --klaim-id V-112 --status ENDURE \\
      --oleh "EGM" [--jenis-bantahan tree-wrong] [--claims ...]
  python3 monitor.py --self-test
"""
import argparse
import hashlib
import json
import subprocess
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
    """Read runs.jsonl. Return (records, line_broken). Line that
    JSON-nya broken And line JSON valid that NOT object (list/string/
    number — F-5 S5.2/S5.3, v1.4 fix12c) is calculated as line broken
    and skipped: report() call r.get(...) in each line, and
    line non-object will AttributeError in there."""
    p = Path(log_path)
    records, bad = [], 0
    if not p.is_file():
        return records, bad
    for ln in p.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        try:
            row = json.loads(ln)
        except json.JSONDecodeError:
            bad += 1
            continue
        if not isinstance(row, dict):
            bad += 1
            continue
        records.append(row)
    return records, bad


def trend_score(severity_counts):
    """Score trend 0..100 from rincian keparahan; None if no rincian.
    F-5 S5.6 (v1.4 fix12c): value keparahan that not number (e.g.. string
    "many") -> None (run not enter trend, recorded "without score") —
    not crash ValueError in middle report(). String number ("2")
    remain diparse like previous."""
    if not isinstance(severity_counts, dict):
        return None
    if not any(k in severity_counts for k in ("pemblokir", "dokumen", "minor")):
        return None
    try:
        p = int(severity_counts.get("pemblokir", 0))
        d = int(severity_counts.get("dokumen", 0))
        m = int(severity_counts.get("minor", 0))
    except (TypeError, ValueError):
        return None
    s = 100 - 25 * p - 10 * d - 3 * m
    return max(0, min(100, s))


def _default_overrides(log_path):
    """F-4 (v1.4 fix12c): file overrides follow directory --log.
    If --log not given (log canonical), back to default old
    beside script — behavior old for path canonical not change."""
    log = Path(log_path) if log_path else DEFAULT_LOG
    return log.parent / "overrides.jsonl"


def _tren_bulanan(dated):
    """Trend score bulanan from all run ber-date (per-run, not
    per-validation). Used report() in Second path — including early
    return when no line eligible-rate (F-V14-4): trend from run
    real must not discarded only because its rate not counted."""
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
    return trend, no_score


def _hitung_override(overrides_path, log_path=None):
    """Count line overrides.jsonl (0 if file no). If
    overrides_path not given, follow directory log (F-4)."""
    ov = (Path(overrides_path) if overrides_path
          else _default_overrides(log_path))
    if not ov.is_file():
        return 0
    return sum(1 for ln in ov.read_text(encoding="utf-8").splitlines() if ln.strip())


# --- §17.6 / Q6 round 8: score kepercayaan verification parent (KERANGKA) ---
# One claim verification = one statement GREEN/LOLOS with coverage that
# dideklarasikan. Status closure written by EGM or parent that
# receive finding, NOT by agent that make claim. Claim is stored in
# runs/agent_claims.jsonl, separate from runs.jsonl.
# Threshold IS POSTPONED (Opus Q6, "That cannot I putuskan"): threshold 0.80
# and window 20 claim not yet is calibrated — no history claim.
# agent_report() calculating + report, but NOT menegakkan threshold
# as gate until history claim diisi repeat (manual 29 Nov) and
# threshold is set from data that. Warning below is kerangka.
import math

DEFAULT_CLAIMS = HERE.parent / "runs" / "agent_claims.jsonl"
AGENT_STATUS = ("BERTAHAN", "DIBANTAH", "CELAH_CAKUPAN", "TIDAK_TERUJI")
AMBANG_WILSON = 0.80
AMBANG_JENDELA = 20
AMBANG_MIN_TERTUTUP = 10


def wilson_lower(k, n, z=1.96):
    """Limit below Wilson 95% for k successful from n experiment; None if
    n == 0."""
    if n == 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    tengah = p + z * z / (2 * n)
    sebar = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (tengah - sebar) / denom)


def load_agent_claims(claims_path):
    """Read runs/agent_claims.jsonl -> list claim (dict)."""
    p = Path(claims_path) if claims_path else DEFAULT_CLAIMS
    if not p.is_file():
        return []
    out = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            out.append(json.loads(ln))
    return out


def _urut_tutup(claims):
    """Claim closed urut PENUTUPAN (closed_ts), not urut add.
    D-8 fix4: `closed[-20:]` on sequence file is sequence add
    (claim is added first, closed belakangan) — "20 claim closed
    last" must 20 that most final CLOSED. Without closed_ts
    (data old) -> sequence file as fallback (is considered most
    early). EGM-B-6 fix4-b2: closed_ts EXISTS but broken/not terparse
    NOT data old — is considered most New (remain inside window,
    fail-closed) and diperingatkan in agent_report; first it falling
    exit window silent-silent so that IS REFUTED bertimestamp broken
    not menekan precision. Used window precision/gap, 5 refutation
    last, and 10 claim last type hard."""
    def kunci(item):
        idx, c = item
        dt = _parse_ts(c.get("ditutup_ts"))
        if dt is None:
            if c.get("ditutup_ts") is None:
                dt = datetime.min.replace(tzinfo=timezone.utc)
            else:
                dt = datetime.max.replace(tzinfo=timezone.utc)
        return (dt, idx)
    return [c for _, c in sorted(enumerate(claims), key=kunci)]


def agent_report(claims_path=None):
    """Precision + gap on claim verification agent (KERANGKA Q6).
    precision = ENDURE / (ENDURE + IS REFUTED) on 20 claim that
    most final CLOSED (urut closed_ts — D-8 fix4); gap =
    CELAH_CAKUPAN in 20 claim that most final closed that /
    count claim in window 20 that; TIDAK_TERUJI not enter
    denominator precision. CELAH_CAKUPAN not refutation — finding outside
    coverage recorded in metric separate."""
    claims = load_agent_claims(claims_path)
    tertutup = [c for c in claims
                if c.get("status") in ("BERTAHAN", "DIBANTAH", "CELAH_CAKUPAN")]
    tertutup = _urut_tutup(tertutup)
    jendela = tertutup[-AMBANG_JENDELA:]
    b = sum(1 for c in jendela if c["status"] == "BERTAHAN")
    d = sum(1 for c in jendela if c["status"] == "DIBANTAH")
    celah_n = sum(1 for c in jendela if c["status"] == "CELAH_CAKUPAN")
    presisi = (b / (b + d)) if (b + d) else None
    wilson = wilson_lower(b, b + d)
    celah = (celah_n / len(jendela)) if jendela else None
    bantahan = [c for c in reversed(tertutup)
                if c["status"] == "DIBANTAH"][:5]
    keras_10 = [c for c in tertutup[-10:]
                if c["status"] == "DIBANTAH"
                and c.get("jenis_bantahan") in ("pohon-salah", "hijau-palsu")]
    peringatan = []
    # EGM-B-6 fix4-b2: timestamp close broken diperingatkan explicit
    # (and is sorted most new by _urut_close, not discarded from
    # window silent-silent).
    _ts_rusak = [c.get("klaim_id") for c in tertutup
                 if c.get("ditutup_ts") is not None
                 and _parse_ts(c.get("ditutup_ts")) is None]
    if _ts_rusak:
        peringatan.append(
            f"{len(_ts_rusak)} claim closed ber-closed_ts broken "
            f"({', '.join(str(k) for k in _ts_rusak)}): is sorted "
            "most new (remain in window) — perbaiki datanya.")
    if len(tertutup) < AMBANG_MIN_TERTUTUP:
        peringatan.append(
            f"Data less ({len(tertutup)} claim closed, need "
            f">={AMBANG_MIN_TERTUTUP}). Use rule most strict: EGM must.")
    peringatan.append(
        "Threshold 0.80 / 20 claim Not yet is set — need history claim "
        "(pengisian repeat manual 29 Nov); number above kerangka, not "
        "threshold that ditegakkan.")
    if wilson is not None and wilson < AMBANG_WILSON:
        peringatan.append(
            "Limit below Wilson precision < 0.80: verification parent not "
            "may become the only base pengiriman to Opus. "
            "EGM must more first.")
    if keras_10:
        peringatan.append(
            f"{len(keras_10)} DIBANTAH type tree-wrong/green-false in "
            "10 claim last: verification parent must not become "
            "the only base pengiriman to Opus. EGM must more first.")
    if celah is not None and celah > 0.5:
        peringatan.append(
            "gap > 0.5 in 20 claim last: blind self-review (Q9) "
            "must, with lens coverage.")
    return {"total": len(claims), "tertutup": len(tertutup),
            "tak_teruji": sum(1 for c in claims
                              if c.get("status") == "TIDAK_TERUJI"),
            "jendela": len(jendela), "bertahan": b, "dibantah": d,
            "celah_cakupan": celah_n,
            "presisi": (round(presisi, 3) if presisi is not None else None),
            "wilson_bawah": (round(wilson, 3) if wilson is not None else None),
            "celah": (round(celah, 3) if celah is not None else None),
            "bantahan_terakhir": [
                {"klaim_id": c.get("klaim_id"),
                 "jenis_bantahan": c.get("jenis_bantahan"),
                 "pernyataan": (c.get("pernyataan") or "")[:120]}
                for c in bantahan],
            "peringatan": peringatan}


def agent_add(claims_path, klaim_id, pernyataan, cakupan, di_luar, artefak_sha):
    """Add claim verification (status early TIDAK_TERUJI). Coverage must
    diisi; if empty, claim rejected when written. Return (ok, message)."""
    if not klaim_id or not pernyataan:
        return False, "claim_id and statement must diisi"
    if not cakupan:
        return False, "coverage must diisi — claim without coverage rejected"
    claims = load_agent_claims(claims_path)
    if any(c.get("klaim_id") == klaim_id for c in claims):
        return False, f"claim_id already exists: {klaim_id}"
    entri = {"klaim_id": klaim_id,
             "ts": datetime.now(timezone.utc).astimezone().isoformat(),
             "artefak_sha": artefak_sha, "pernyataan": pernyataan,
             "cakupan": list(cakupan), "di_luar_cakupan": list(di_luar or []),
             "status": "TIDAK_TERUJI"}
    p = Path(claims_path) if claims_path else DEFAULT_CLAIMS
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entri, ensure_ascii=False) + "\n")
    return True, f"claim {klaim_id} recorded (TIDAK_TERUJI)"


def agent_close(claims_path, klaim_id, status, oleh, jenis_bantahan=None):
    """Close claim with status ENDURE/IS REFUTED/CELAH_CAKUPAN.
    Written by EGM/parent, not by agent pembuat claim. Return
    (ok, message). M-14 fix4: claim that already closed Must not
    closed repeat — closure second silent-silent overwrite status (refutation
    missing, precision rise). Closure second DITOLAK (ok False); upayanya
    recorded in history_closure claim as jejak, status +
    closed_by + closed_ts NOT change.
    Rule "NOT agent pembuat claim": Cannot ditegakkan from data
    — schema claim (agent_add) not store pembuat claim (no
    field made_by), become --oleh cannot is compared with
    any. Limit this recorded in manifest fix4-b; penegakannya
    prosedural (penutup = EGM/parent)."""
    if status not in ("BERTAHAN", "DIBANTAH", "CELAH_CAKUPAN"):
        return False, (f"status closure must BERTAHAN/DIBANTAH/"
                       f"CELAH_CAKUPAN, not {status!r}")
    if not oleh:
        return False, "--oleh must diisi (who that closing claim)"
    p = Path(claims_path) if claims_path else DEFAULT_CLAIMS
    claims = load_agent_claims(p)
    target = next((c for c in claims if c.get("klaim_id") == klaim_id), None)
    if target is None:
        return False, f"claim not found: {klaim_id}"
    if target.get("status") in ("BERTAHAN", "DIBANTAH", "CELAH_CAKUPAN"):
        upaya = {"status_diminta": status, "oleh": oleh,
                 "ts": datetime.now(timezone.utc).astimezone().isoformat(),
                 "ditolak": "claim already closed",
                 "jenis_bantahan": jenis_bantahan}
        target.setdefault("riwayat_penutupan", []).append(upaya)
        p.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n"
                             for c in claims), encoding="utf-8")
        return False, (f"claim {klaim_id} already closed: "
                       f"{target['status']} (by "
                       f"{target.get('ditutup_oleh')}, "
                       f"{target.get('ditutup_ts')}) — closure second "
                       f"rejected; experiment recorded in history_closure")
    target["status"] = status
    target["ditutup_oleh"] = oleh
    target["ditutup_ts"] = datetime.now(timezone.utc).astimezone().isoformat()
    if jenis_bantahan:
        target["jenis_bantahan"] = jenis_bantahan
    p.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n"
                         for c in claims), encoding="utf-8")
    return True, f"claim {klaim_id} closed: {status} (by {oleh})"



# --- Alarm drift SPRT/CUSUM (eksperimen conformal/SPRT 11 Dec 2026) ---
# Parameter from simulation: SPRT H0=2% vs H1=10%, alpha=beta=5%
# (false-alarm aktual 2.9% in H0, power 95,2% in H1; zona indiferensi
# p=5% alarm only 45,9% — stated, not is hidden).
# CUSUM h=4 (not 2.94: h=2.94 false-alarm replikasi-run2 and
# 10,5%/window-61 in p=2%; h=4 ARL0 ~1.461, false-alarm
# window-61 2.6%, remain alarm tuning-r1 t=9).
DRIFT_P0 = 0.02
DRIFT_P1 = 0.10
DRIFT_ALPHA = 0.05
DRIFT_BETA = 0.05
DRIFT_CUSUM_H = 4.0
DRIFT_ALIRAN = ("escape", "false-blocker")
_LLR_KEJADIAN = math.log(DRIFT_P1 / DRIFT_P0)            # +1,609
_LLR_BERSIH = math.log((1 - DRIFT_P1) / (1 - DRIFT_P0))  # -0,085
_LLR_ALARM = math.log((1 - DRIFT_BETA) / DRIFT_ALPHA)    # +2,944
_LLR_TERIMA = math.log(DRIFT_BETA / (1 - DRIFT_ALPHA))   # -2,944


def _drift_baris(r):
    """Parse field drift one line log.

    Return (stream, event, epoch, error):
    - line without field drift at all -> (None, None, None, None)
      (log old; not error, not is considered clean);
    - line valid -> (stream, bool, epoch|None, None);
    - line berfield drift but not valid -> (None, None, None, message).
    Event must bool exactly (int/str rejected — 1/"true" in log
    is data broken, not event). Two candidate stream different
    in one line = ambiguous, rejected."""
    kandidat = []
    if "drift_aliran" in r or "drift_kejadian" in r:
        if r.get("drift_aliran") not in DRIFT_ALIRAN:
            return None, None, None, "drift_stream not known"
        if not isinstance(r.get("drift_kejadian"), bool):
            return None, None, None, "drift_event not bool"
        kandidat.append((r["drift_aliran"], r["drift_kejadian"]))
    for field, aliran in (("escape", "escape"),
                          ("false_blocker", "false-blocker")):
        if field in r:
            if not isinstance(r[field], bool):
                return None, None, None, f"{field} not bool"
            kandidat.append((aliran, r[field]))
    if not kandidat:
        return None, None, None, None
    if len(set(kandidat)) > 1:
        return None, None, None, "field drift ambiguous (two stream/value)"
    def _norm_epoch(nilai):
        return nilai.strip() if isinstance(nilai, str) else nilai
    epoch = _norm_epoch(r.get("epoch", r.get("epoch_promosi")))
    if "epoch" in r and "epoch_promosi" in r \
            and _norm_epoch(r["epoch"]) != _norm_epoch(r["epoch_promosi"]):
        return None, None, None, "epoch and epoch_promotion different"
    if epoch is not None and not (isinstance(epoch, str) and epoch):
        return None, None, None, "epoch not string not-empty"
    if epoch == "(without epoch)":
        return None, None, None, \
            "epoch '(without epoch)' terlarang (tabrakan line without epoch)"
    aliran, kejadian = kandidat[0]
    return aliran, kejadian, epoch, None


def drift_report(records):
    """SPRT per epoch + CUSUM h=4 kontinu, two stream separate.

    Sequence stream = sequence line log. SPRT: LLR start 0 each epoch;
    verdict alarm/accept-H0 membekukan epoch (line next in
    epoch same is calculated `after_verdict`, LLR not move —
    epoch next must label epoch new). Alarm SPRT endure
    in warning until line drift-reset valid (adjudication) or
    epoch Other achieve verdict itself after alarm that; label
    epoch new + line clean only not membungkamnya. CUSUM:
    S=max(0,S+LLR) kontinu cross epoch; alarm S>=h ter-latch
    until line kind="drift-reset" ber-drift_stream equal to
    `by` + `reason` not-empty (reset bare = not valid,
    latch not lepas; monitor not store state)."""
    aliran_state = {}
    for nama in DRIFT_ALIRAN:
        aliran_state[nama] = {
            "n": 0, "kejadian": 0, "cusum": 0.0, "cusum_maks": 0.0,
            "cusum_alarm": False, "cusum_alarm_pada": None,
            "cusum_saat_alarm": None,
            "cusum_alarm_riwayat": 0, "reset_tercatat": 0,
            "sprt_alarm_aktif": None, "epoch_terakhir_aktif": None,
            "epoch": {}, "urutan_epoch": []}
    tidak_sah = 0
    tanpa_epoch = 0
    for r in records:
        if r.get("kind") == "drift-reset":
            nama = r.get("drift_aliran", r.get("aliran"))
            oleh = r.get("oleh")
            alasan = r.get("alasan")
            if nama not in DRIFT_ALIRAN \
                    or not (isinstance(oleh, str) and oleh.strip()) \
                    or not (isinstance(alasan, str) and alasan.strip()):
                tidak_sah += 1
                continue
            st = aliran_state[nama]
            st["cusum"] = 0.0
            st["cusum_alarm"] = False
            st["cusum_alarm_pada"] = None
            st["cusum_saat_alarm"] = None
            st["sprt_alarm_aktif"] = None
            st["reset_tercatat"] += 1
            continue
        nama, kejadian, epoch, galat = _drift_baris(r)
        if galat is not None:
            tidak_sah += 1
            continue
        if nama is None:
            continue
        st = aliran_state[nama]
        st["n"] += 1
        if kejadian:
            st["kejadian"] += 1
        inkremen = _LLR_KEJADIAN if kejadian else _LLR_BERSIH
        st["cusum"] = max(0.0, st["cusum"] + inkremen)
        st["cusum_maks"] = max(st["cusum_maks"], st["cusum"])
        if st["cusum"] >= DRIFT_CUSUM_H and not st["cusum_alarm"]:
            st["cusum_alarm"] = True
            st["cusum_alarm_pada"] = st["n"]
            st["cusum_saat_alarm"] = st["cusum"]
            st["cusum_alarm_riwayat"] += 1
        label = epoch if epoch is not None else "(without epoch)"
        if epoch is None:
            tanpa_epoch += 1
        if label not in st["epoch"]:
            st["epoch"][label] = {"epoch": label, "n": 0, "kejadian": 0,
                                  "llr": 0.0, "status": "berjalan",
                                  "putusan_pada": None,
                                  "setelah_putusan": 0,
                                  "non_kontigu": False}
            st["urutan_epoch"].append(label)
        elif st["epoch_terakhir_aktif"] is not None \
                and label != st["epoch_terakhir_aktif"]:
            # Label old appear again after epoch other proceed:
            # LLR-nya remain epoch that, but marked + diperingatkan
            # (pencatat possibility using repeat label promotion).
            st["epoch"][label]["non_kontigu"] = True
        st["epoch_terakhir_aktif"] = label
        ep = st["epoch"][label]
        if ep["status"] != "berjalan":
            ep["setelah_putusan"] += 1
            continue
        ep["n"] += 1
        if kejadian:
            ep["kejadian"] += 1
        ep["llr"] += inkremen
        if ep["llr"] >= _LLR_ALARM:
            ep["status"] = "ALARM"
            ep["putusan_pada"] = ep["n"]
            st["sprt_alarm_aktif"] = {"epoch": label,
                                      "putusan_pada": ep["n"],
                                      "llr": ep["llr"]}
        elif ep["llr"] <= _LLR_TERIMA:
            ep["status"] = "TERIMA H0"
            ep["putusan_pada"] = ep["n"]
            # Verdict epoch Other after alarm prove epoch
            # new clean in a way substansial — alarm old done.
            # (Epoch that same cannot ALARM then TERIMA: verdict
            # membekukannya.)
            if st["sprt_alarm_aktif"] is not None \
                    and st["sprt_alarm_aktif"]["epoch"] != label:
                st["sprt_alarm_aktif"] = None

    peringatan = []
    aliran_out = {}
    for nama in DRIFT_ALIRAN:
        st = aliran_state[nama]
        epoch_list = []
        for label in st["urutan_epoch"]:
            ep = dict(st["epoch"][label])
            ep["llr"] = round(ep["llr"], 3)
            epoch_list.append(ep)
        # Warning/status alarm Active: CUSUM ter-latch or SPRT
        # alarm that not yet done (not yet drift-reset/adjudication and
        # not yet exists epoch other that putus its after). One line
        # clean labeled epoch new NOT membungkam alarm old.
        aktif = st["sprt_alarm_aktif"]
        if aktif is not None:
            peringatan.append(
                f"ALARM DRIFT {nama}: SPRT epoch {aktif['epoch']} "
                f"alarm at case to-{aktif['putusan_pada']} epoch "
                f"that (LLR {round(aktif['llr'], 3)}) — adjudication "
                "case in window that, do not verdict judge directly "
                "(label ambiguous can menggerakkan statistik); alarm "
                "endure until drift-reset ber-by+reason or "
                "epoch other achieve verdict itself")
        if st["cusum_alarm"]:
            peringatan.append(
                f"ALARM DRIFT {nama}: CUSUM h=4 alarm at case "
                f"ke-{st['cusum_alarm_pada']} stream (S when alarm="
                f"{round(st['cusum_saat_alarm'], 3)}, S now="
                f"{round(st['cusum'], 3)}) — adjudication, then record "
                "line kind drift-reset ber-by+reason for "
                "me-reset")
        non_kontigu = [e["epoch"] for e in epoch_list
                       if e["non_kontigu"]]
        if non_kontigu:
            peringatan.append(
                f"epoch non-kontigu in stream {nama}: "
                f"{', '.join(non_kontigu)} appear again after epoch "
                "other proceed — label promotion used repeat? LLR "
                "remain in epoch label that")
        terakhir = st["epoch"].get(st["epoch_terakhir_aktif"])
        if st["n"] == 0:
            status = "not yet exists data drift"
        elif st["cusum_alarm"] or aktif is not None:
            status = "ALARM"
        elif terakhir is not None \
                and terakhir["status"] == "TERIMA H0":
            status = "TERIMA H0 (epoch last)"
        else:
            status = "proceed (not yet putus)"
        aliran_out[nama] = {
            "n": st["n"], "kejadian": st["kejadian"], "status": status,
            "cusum": round(st["cusum"], 3),
            "cusum_maks_riwayat": round(st["cusum_maks"], 3),
            "cusum_maks": round(st["cusum_maks"], 3),
            "cusum_h": DRIFT_CUSUM_H,
            "cusum_alarm": st["cusum_alarm"],
            "cusum_alarm_pada": st["cusum_alarm_pada"],
            "cusum_saat_alarm": (round(st["cusum_saat_alarm"], 3)
                                 if st["cusum_saat_alarm"] is not None
                                 else None),
            "cusum_alarm_riwayat": st["cusum_alarm_riwayat"],
            "sprt_alarm_aktif": (dict(aktif, llr=round(aktif["llr"], 3))
                                 if aktif is not None else None),
            "reset_tercatat": st["reset_tercatat"],
            "epoch": epoch_list}
    if tidak_sah:
        peringatan.append(
            f"{tidak_sah} line berfield drift not valid skipped "
            "(event not bool / stream not known / ambiguous) — "
            "perbaiki datanya, line that not enter stream which also")
    if tanpa_epoch:
        peringatan.append(
            f"{tanpa_epoch} line drift without epoch: SPRT-nya merged "
            "one epoch '(without epoch)' — record epoch promotion so that "
            "LLR not menyeberangi change template")
    return {"parameter": {"p0": DRIFT_P0, "p1": DRIFT_P1,
                          "alpha": DRIFT_ALPHA, "beta": DRIFT_BETA,
                          "llr_kejadian": round(_LLR_KEJADIAN, 3),
                          "llr_bersih": round(_LLR_BERSIH, 3),
                          "llr_alarm": round(_LLR_ALARM, 3),
                          "llr_terima": round(_LLR_TERIMA, 3),
                          "cusum_h": DRIFT_CUSUM_H},
            "aliran": aliran_out,
            "baris_tidak_sah": tidak_sah,
            "tanpa_epoch": tanpa_epoch,
            "peringatan": peringatan}


def report(log_path=None, overrides_path=None):
    log = Path(log_path) if log_path else DEFAULT_LOG
    records, bad_lines = load_runs(log)
    judge_runs = [r for r in records if r.get("kind", "run") == "run"]
    preflight_fails = [r for r in records if r.get("kind") == "preflight-fail"]
    summaries = [r for r in records if r.get("kind") == "n3-summary"]
    backend_gagal = [r for r in records if r.get("kind") == "backend-gagal"]

    # T-13: one validation = one entry rate (see docstring item 1).
    sub_groups = {r.get("n3_group") for r in judge_runs if r.get("n3_group")}
    n3_tanpa = len(sub_groups - {r.get("n3_group") for r in summaries if r.get("n3_group")})
    rate_rows = [r for r in judge_runs if not r.get("n3_group")]
    rate_rows += [r for r in summaries
                  if r.get("n3_group") and r.get("n3_group") in sub_groups]

    dated = [(r, _parse_ts(r.get("ts"))) for r in judge_runs]
    dated = [(r, dt) for r, dt in dated if dt is not None]
    rate_dated = [(r, _parse_ts(r.get("ts"))) for r in rate_rows]
    rate_dated = [(r, dt) for r, dt in rate_dated if dt is not None]
    out = {"total_baris": len(records), "baris_rusak": bad_lines,
           "run_judge": len(judge_runs),
           "preflight_gagal_otomatis": len(preflight_fails),
           "ringkasan_n3": len(summaries),
           "n3_tanpa_ringkasan": n3_tanpa,
           "backend_gagal": len(backend_gagal)}
    # F-V14-4: trend + override is calculated Before early return — log
    # with run real but without line eligible-rate (e.g.. 3 sub-run N=3
    # without summary) remain have trend and override that must appear.
    # Warning is distinguished: "not yet exists run judge" Only if log
    # correct-correct without run judge; if run exists but no validation
    # done for rate, katakan that as is.
    trend, no_score = _tren_bulanan(dated)
    ov_count = _hitung_override(overrides_path, log_path)
    drift = drift_report(records)
    if not rate_dated:
        if dated:
            peringatan = ["no validation done for rate "
                          "(run N=3 without summary not is calculated)"]
        else:
            peringatan = ["not yet exists run judge in log"]
        out.update({"jendela": None, "laju": None,
                    "peringatan": peringatan + drift["peringatan"],
                    "tren_bulanan": trend, "tanpa_skor": no_score,
                    "override_tercatat": ov_count, "drift": drift})
        return out

    end = max(dt for _, dt in rate_dated)
    start = end - timedelta(days=WINDOW_DAYS)
    window = [(r, dt) for r, dt in rate_dated if dt >= start]
    counts = {v: 0 for v in VERDICTS}
    for r, _ in window:
        if r.get("verdict") in counts:
            counts[r["verdict"]] += 1
    n = len(window)
    rates = {v: (counts[v] / n if n else 0.0) for v in VERDICTS}
    warnings = []
    if n < MIN_SAMPLE:
        warnings.append(f"sample too small (n={n} in 30 day) — "
                        "rate cannot is judged")
    else:
        tv = rates["TIDAK VALID"]
        if tv < SUSPICIOUS_LOW or tv > SUSPICIOUS_HIGH:
            arah = "approaching 0%" if tv < SUSPICIOUS_LOW else "approaching 100%"
            warnings.append(f"suspicious, calibration maybe shift: rate "
                            f"TIDAK VALID {tv:.0%} from {n} run ({arah}) — "
                            "check set calibration / prompt / model")
    out["jendela"] = {"dari": start.date().isoformat(),
                      "sampai": end.date().isoformat(), "n": n}
    out["laju"] = {"jumlah": counts,
                   "persen": {v: round(rates[v] * 100, 1) for v in VERDICTS}}
    out["peringatan"] = warnings

    # Trend bulanan from score trend (per-run — not per-validation; see
    # docstring item 1). Using `dated` (all run judge), not
    # `rate_dated` (validation); is calculated before early return (F-V14-4).
    out["tren_bulanan"] = trend
    out["tanpa_skor"] = no_score
    out["override_tercatat"] = ov_count
    out["drift"] = drift
    out["peringatan"] = warnings + drift["peringatan"]
    return out


def do_override(log_path, overrides_path, run_ref, new_verdict, reason, who,
                old_verdict=None):
    """Record override. Return (ok, message). Never touch runs.jsonl."""
    if new_verdict not in VERDICTS:
        return False, f"verdict new must wrong one from {VERDICTS}"
    if not reason or not reason.strip():
        return False, "reason override must diisi"
    if not who or not who.strip():
        return False, "--who must diisi (who that meng-override)"
    records, _ = load_runs(log_path)
    target = None
    for r in records:
        if r.get("run_id") == run_ref or r.get("ts") == run_ref:
            target = r
            break
    if target is None:
        return False, f"run not found in log: {run_ref!r}"
    if target.get("kind") == "n3-summary":
        return False, "that in-override is run judge, not line summary N=3"
    if target.get("kind") == "backend-gagal":
        return False, "that in-override is run judge, not line backend-fail"
    if old_verdict is not None and target.get("verdict") != old_verdict:
        return False, (f"verdict recorded run this is "
                       f"{target.get('verdict')!r}, not {old_verdict!r} — "
                       "override is cancelled (mencegah override at run that wrong)")
    rec = {"ts": datetime.now(timezone.utc).astimezone().isoformat(),
           "run_id": target.get("run_id") or target.get("ts"),
           "run_ts": target.get("ts"),
           "old_verdict": target.get("verdict"),
           "new_verdict": new_verdict,
           "reason": reason.strip(), "who": who.strip()}
    ov = (Path(overrides_path) if overrides_path
          else _default_overrides(log_path))
    ov.parent.mkdir(parents=True, exist_ok=True)
    with ov.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return True, (f"override recorded to {ov}: {rec['old_verdict']} -> "
                  f"{new_verdict} (run {rec['run_id']})")


def _print_report(rep):
    print(f"total line log: {rep['total_baris']} "
          f"(run judge: {rep['run_judge']}, preflight fail automatic: "
          f"{rep['preflight_gagal_otomatis']}, summary N=3: {rep['ringkasan_n3']}, "
          f"N=3 without summary: {rep['n3_tanpa_ringkasan']}, "
          f"backend fail: {rep['backend_gagal']}, "
          f"line broken: {rep['baris_rusak']})")
    if rep["jendela"]:
        j = rep["jendela"]
        print(f"window 30 day: {j['dari']} s.d. {j['sampai']} (n={j['n']})")
        print(f"rate verdict: {rep['laju']['jumlah']} "
              f"({rep['laju']['persen']})")
    for w in rep["peringatan"]:
        print(f"  ! {w}")
    if rep["tren_bulanan"]:
        print("trend score bulanan (100 - 25*blocker - 10*document - 3*minor):")
        for t in rep["tren_bulanan"]:
            d = (f" delta {t['delta_vs_bulan_lalu']:+.1f}"
                 if t["delta_vs_bulan_lalu"] is not None else " (month first)")
            print(f"  {t['bulan']}: n={t['n']}, flat-flat {t['skor_rata2']}{d}")
    else:
        print("trend bulanan: not yet can is calculated (no score)")
    if rep["tanpa_skor"]:
        print(f"  ({rep['tanpa_skor']} run without rincian keparahan — not enter trend)")
    drift = rep.get("drift")
    if drift is not None:
        print("alarm drift SPRT (H0 2% vs H1 10%, alpha=beta 5%, per "
              "epoch) + CUSUM h=4 kontinu:")
        for nama in DRIFT_ALIRAN:
            a = drift["aliran"][nama]
            if a["n"] == 0:
                print(f"  {nama}: not yet exists data drift")
                continue
            print(f"  {nama}: {a['status']} — n={a['n']}, "
                  f"kejadian={a['kejadian']}, CUSUM S={a['cusum']} "
                  f"(max history {a['cusum_maks_riwayat']}, "
                  f"h={a['cusum_h']})")
            for ep in a["epoch"]:
                putusan = (f" at case to-{ep['putusan_pada']}"
                           if ep["putusan_pada"] is not None else "")
                sesudah = (f", {ep['setelah_putusan']} line after "
                           "verdict not menggerakkan LLR"
                           if ep["setelah_putusan"] else "")
                print(f"    epoch {ep['epoch']}: {ep['status']}{putusan} "
                      f"(n={ep['n']}, event={ep['kejadian']}, "
                      f"LLR={ep['llr']}{sesudah})")
    print(f"override recorded: {rep['override_tercatat']}")


def _print_agent_report(rep):
    print(f"claim verification agent: total {rep['total']} "
          f"(closed {rep['tertutup']}, not teruji {rep['tak_teruji']}, "
          f"window {rep['jendela']})")
    print(f"  endure {rep['bertahan']}, is refuted {rep['dibantah']}, "
          f"gap coverage {rep['celah_cakupan']}")
    print(f"  precision: {rep['presisi']} (limit below Wilson 95%: "
          f"{rep['wilson_bawah']}); gap: {rep['celah']}")
    if rep["bantahan_terakhir"]:
        print("  5 refutation last:")
        for b in rep["bantahan_terakhir"]:
            print(f"    - {b['klaim_id']} [{b['jenis_bantahan']}] "
                  f"{b['pernyataan']}")
    for w in rep["peringatan"]:
        print(f"  ! {w}")


def self_test():
    import tempfile
    checks = []

    def check(name, cond, detail=None):
        # EGM-B2-3 fix4-b3: raise explicit, not assert —
        # assert discarded python -O and self-test green without
        # test (green false). All vector through check().
        if not cond:
            raise AssertionError(name if detail is None
                                 else f"{name} :: {detail!r}")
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
        # --- rate: 10 run in window (7 VALID, 2 TIDAK VALID, 1 UNCLEAR) ---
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
        # 1 run old (>30 day from run latest) — must outside window.
        recs.append(mk_run((base - timedelta(days=60)).isoformat(), "TIDAK VALID",
                           {"pemblokir": 2, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                           rid="r-lama"))
        # 1 run log old without severity_counts + 1 preflight-fail + 1 n3-summary.
        old = mk_run((base + timedelta(days=1)).isoformat(), "VALID", None, rid="r-lama-format")
        recs.append(old)
        recs.append(mk_run((base + timedelta(days=2)).isoformat(), "TIDAK VALID",
                           None, kind="preflight-fail", rid="r-pf"))
        recs.append(mk_run((base + timedelta(days=3)).isoformat(), "VALID",
                           None, kind="n3-summary", rid="r-sum"))
        log = write_log(d, recs)
        rep = report(log, str(Path(d) / "overrides.jsonl"))
        check("rate: run judge is calculated (without preflight-fail/summary)",
              rep["run_judge"] == 12)
        check("rate: window n=11 (run 60 day then outside)",
              rep["jendela"]["n"] == 11)
        check("rate: count 7/2/1 + 1 run old-format VALID",
              rep["laju"]["jumlah"] == {"VALID": 8, "TIDAK VALID": 2, "UNCLEAR": 1})
        check("rate: TIDAK VALID 18,2% -> no warning suspicious",
              rep["laju"]["persen"]["TIDAK VALID"] == 18.2 and not rep["peringatan"])
        check("trend: run without score not enter trend (only r-old-format)",
              rep["tanpa_skor"] == 1)
        # trend using all run ber-date (not only window): month
        # 2026-09 (r-old, score 50) + 2026-11 (10 run berskor).
        months = {t["bulan"]: t for t in rep["tren_bulanan"]}
        check("trend: two month recorded", set(months) == {"2026-09", "2026-11"})
        check("trend: score month 09 = 50 (100-25*2)",
              months["2026-09"]["skor_rata2"] == 50.0)
        # score month 11: 7x97 (minor 1) + 2x65 (1 blocker + 1 document) + 1x100 = (679+130+100)/10 = 90,9
        check("trend: score month 11 = 90,9",
              months["2026-11"]["skor_rata2"] == 90.9)
        check("trend: delta month 11 = +40,9",
              months["2026-11"]["delta_vs_bulan_lalu"] == 40.9)

        # --- rate suspicious: 20 run all VALID -> 0% TIDAK VALID ---
        recs2 = [mk_run((base + timedelta(days=i)).isoformat(), "VALID",
                        {"pemblokir": 0, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                        rid=f"s{i}") for i in range(20)]
        log2 = write_log(d, recs2, "runs2.jsonl")
        rep2 = report(log2, str(Path(d) / "overrides.jsonl"))
        check("rate 0% TIDAK VALID -> warning suspicious",
              any("mencurigakan" in w for w in rep2["peringatan"]))

        # --- rate 100% TIDAK VALID ---
        recs3 = [mk_run((base + timedelta(days=i)).isoformat(), "TIDAK VALID",
                        {"pemblokir": 1, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                        rid=f"t{i}") for i in range(20)]
        log3 = write_log(d, recs3, "runs3.jsonl")
        rep3 = report(log3, str(Path(d) / "overrides.jsonl"))
        check("rate 100% TIDAK VALID -> warning suspicious",
              any("mencurigakan" in w for w in rep3["peringatan"]))

        # --- sample small: 3 run ---
        log4 = write_log(d, recs2[:3], "runs4.jsonl")
        rep4 = report(log4, str(Path(d) / "overrides.jsonl"))
        check("sample n=3 -> warning sample too small",
              any("sample too small" in w for w in rep4["peringatan"]))

        # --- score trend: clamp 0..100 ---
        check("score: 5 blocker -> clamp 0",
              trend_score({"pemblokir": 5, "dokumen": 0, "minor": 0}) == 0)
        check("score: without finding -> 100",
              trend_score({"pemblokir": 0, "dokumen": 0, "minor": 0}) == 100)
        check("score: without rincian -> None", trend_score(None) is None)
        check("score: 1 blocker + 2 document + 3 minor = 46",
              trend_score({"pemblokir": 1, "dokumen": 2, "minor": 3}) == 46)

        # --- T-13: group N=3 is calculated ONE times (through summary) ---
        recs5 = []
        for i in range(4):
            recs5.append(mk_run((base + timedelta(days=i)).isoformat(), "VALID",
                                {"pemblokir": 0, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                                rid=f"n1-{i}"))
        for i in range(3):
            r = mk_run((base + timedelta(days=4)).isoformat(), "TIDAK VALID",
                       {"pemblokir": 1, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                       rid=f"g1-{i}")
            r["n3_group"] = "g1"
            recs5.append(r)
        summary = mk_run((base + timedelta(days=4)).isoformat(), "TIDAK VALID",
                         {"pemblokir": 0, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                         kind="n3-summary", rid="g1")
        summary["n3_group"] = "g1"
        recs5.append(summary)
        log5 = write_log(d, recs5, "runs5.jsonl")
        rep5 = report(log5, str(Path(d) / "overrides.jsonl"))
        check("T-13: group N=3 is calculated 1x (window n=5, not 7)",
              rep5["jendela"]["n"] == 5)
        check("T-13: rate 4 VALID / 1 TIDAK VALID (not 3x TIDAK VALID)",
              rep5["laju"]["jumlah"] == {"VALID": 4, "TIDAK VALID": 1, "UNCLEAR": 0})
        check("T-13: n3_without_summary 0 if summary exists",
              rep5["n3_tanpa_ringkasan"] == 0)

        # --- T-13: group N=3 without summary dikeluarkan from rate ---
        recs6 = list(recs5[:4])
        for i in range(3):
            r = mk_run((base + timedelta(days=4)).isoformat(), "TIDAK VALID",
                       {"pemblokir": 1, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                       rid=f"g2-{i}")
            r["n3_group"] = "g2"
            recs6.append(r)
        log6 = write_log(d, recs6, "runs6.jsonl")
        rep6 = report(log6, str(Path(d) / "overrides.jsonl"))
        check("T-13: group without summary not enter rate (n=4)",
              rep6["jendela"]["n"] == 4)
        check("T-13: n3_without_summary 1",
              rep6["n3_tanpa_ringkasan"] == 1)
        check("T-13: rate only 4 VALID",
              rep6["laju"]["jumlah"] == {"VALID": 4, "TIDAK VALID": 0, "UNCLEAR": 0})

        # --- T-13: backend-fail dikeluarkan from rate, is calculated separate ---
        recs7 = list(recs6)
        bg = mk_run((base + timedelta(days=5)).isoformat(), None,
                    None, kind="backend-gagal", rid="bg-1")
        recs7.append(bg)
        log7 = write_log(d, recs7, "runs7.jsonl")
        rep7 = report(log7, str(Path(d) / "overrides.jsonl"))
        check("T-13: backend-fail not enter rate (n remain 4)",
              rep7["jendela"]["n"] == 4)
        check("T-13: backend_fail is calculated separate",
              rep7["backend_gagal"] == 1)
        ok7, _ = do_override(log7, str(Path(d) / "overrides.jsonl"),
                             "bg-1", "VALID", "x", "y")
        check("T-13: override backend-fail -> fail", not ok7)

        # --- F-V14-4 (EGM v1.4): log contains 3 sub-run N=3 Without
        # summary — report() directly not crash, and CLI
        # `monitor.py --log` exit 0 with trend that correct (not
        # "not yet exists run judge" + KeyError override_recorded).
        recs8 = []
        for i in range(3):
            r = mk_run("2026-11-29T10:00:00", "TIDAK VALID",
                       {"pemblokir": 1, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                       rid=f"n3-{i}")
            r["n3_group"] = "g1"
            recs8.append(r)
        log8 = write_log(d, recs8, "runs8.jsonl")
        rep8 = report(log8, str(Path(d) / "overrides8.jsonl"))
        check("F-V14-4: N=3 without summary -> rate None (not 3 validation)",
              rep8["laju"] is None and rep8["jendela"] is None)
        check("F-V14-4: N=3 without summary -> n3_without_summary 1",
              rep8["n3_tanpa_ringkasan"] == 1)
        check("F-V14-4: trend from run real remain is calculated (2026-11, 75,0)",
              rep8["tren_bulanan"] == [{"bulan": "2026-11", "n": 3,
                                        "skor_rata2": 75.0, "delta_vs_bulan_lalu": None}])
        check("F-V14-4: override_recorded exists in dict early-return",
              rep8["override_tercatat"] == 0)
        check("F-V14-4: warning not mengklaim 'not yet exists run judge'",
              not any("not yet exists run judge" in w for w in rep8["peringatan"]))
        # Vector CLI: command that used probe EGM (log N=3-only).
        cli8 = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                               "--log", log8, "--overrides",
                               str(Path(d) / "overrides8.jsonl")],
                              capture_output=True, text=True)
        check("F-V14-4 CLI: monitor.py --log N=3-without-summary exit 0",
              cli8.returncode == 0)
        check("F-V14-4 CLI: trend 2026-11 flat-flat 75.0 appear",
              "2026-11" in cli8.stdout and "75.0" in cli8.stdout)
        check("F-V14-4 CLI: override recorded: 0 appear, without 'not yet exists run judge'",
              "override recorded: 0" in cli8.stdout
              and "not yet exists run judge" not in cli8.stdout)
        # Effect samping fix that same: log Empty no longer
        # KeyError (v1.3 crash in second version — outside scope EGM,
        # but closed path that same).
        log_empty = write_log(d, [], "runs-empty.jsonl")
        cli_e = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                                "--log", log_empty, "--overrides",
                                str(Path(d) / "overrides8.jsonl")],
                               capture_output=True, text=True)
        check("F-V14-4 CLI: log empty exit 0 + override recorded: 0",
              cli_e.returncode == 0 and "override recorded: 0" in cli_e.stdout)

        # --- override ---
        ov_path = str(Path(d) / "overrides.jsonl")
        before = Path(log).read_bytes()
        ok, msg = do_override(log, ov_path, "r-tv-0", "VALID",
                              "too hard: finding actually document", "penguji",
                              old_verdict="TIDAK VALID")
        check("override valid -> ok", ok)
        check("override -> runs.jsonl NOT change",
              Path(log).read_bytes() == before)
        ov_recs = [json.loads(ln) for ln in Path(ov_path).read_text(encoding="utf-8").splitlines()]
        check("override -> 1 line overrides.jsonl, content complete",
              len(ov_recs) == 1 and ov_recs[0]["old_verdict"] == "TIDAK VALID"
              and ov_recs[0]["new_verdict"] == "VALID"
              and ov_recs[0]["who"] == "penguji"
              and ov_recs[0]["run_id"] == "r-tv-0")
        ok2, msg2 = do_override(log, ov_path, "tidak-ada", "VALID", "x", "y")
        check("override run not known -> fail", not ok2)
        ok3, _ = do_override(log, ov_path, "r-tv-1", "VALID", "x", "y",
                             old_verdict="VALID")
        check("override old-verdict mismatch -> fail", not ok3)
        ok4, _ = do_override(log, ov_path, "r-tv-1", "HALF VALID", "x", "y")
        check("override verdict new not known -> fail", not ok4)
        ok5, _ = do_override(log, ov_path, "r-tv-1", "VALID", "", "y")
        check("override without reason -> fail", not ok5)
        # override through ts (log old without run_id).
        old_ts = old["ts"]
        ok6, _ = do_override(log, ov_path, old_ts, "TIDAK VALID",
                             "tinjau repeat: ternyata exists blocker", "penguji")
        check("override through ts (log old) -> ok", ok6)

        # F-4 + F-5 (v1.4 fix12c). Vector-vector this using assert
        # bare (not check()) so that count inspection that
        # printed remain 42.
        # F-4: --override Without --overrides -> file overrides
        # follow directory --log, NOT default beside script.
        scratch = Path(d) / "scratch"
        scratch.mkdir()
        log_s = write_log(d, [mk_run("2026-11-29T10:00:00", "TIDAK VALID",
                                     {"pemblokir": 0, "dokumen": 1, "minor": 0},
                                     rid="r1")], "scratch/runs.jsonl")
        # T-75 (v1.4 fix16): vector this Must not demand file
        # overrides canonical no — operator that already noting
        # one override sungguhan will make self-test fail permanent.
        # That dituntut: status file that NOT Change (exists/not +
        # sha256) during vector proceed.
        def _status_berkas(p):
            if not p.exists():
                return None
            return hashlib.sha256(p.read_bytes()).hexdigest()

        status_awal = _status_berkas(DEFAULT_OVERRIDES)
        cli_f4 = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()),
             "--log", log_s, "--override", "--run-id", "r1",
             "--new-verdict", "VALID", "--reason", "test F-4", "--who", "penguji"],
            capture_output=True, text=True)
        check('assert: cli_f4.returncode == 0', cli_f4.returncode == 0, cli_f4.stderr)
        check('override must written beside --log', (scratch / "overrides.jsonl").is_file())
        check('override log scratch Must not mencemari overrides canonical', _status_berkas(DEFAULT_OVERRIDES) == status_awal)
        # F-4: --overrides explicit always win on --log.
        ov_eks = Path(d) / "eksplisit" / "overrides.jsonl"
        cli_f4b = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()),
             "--log", log_s, "--override", "--run-id", "r1",
             "--new-verdict", "UNCLEAR", "--reason", "test F-4b",
             "--who", "penguji", "--overrides", str(ov_eks)],
            capture_output=True, text=True)
        check('assert: cli_f4b.returncode == 0', cli_f4b.returncode == 0, cli_f4b.stderr)
        check('override explicit must written in jalurnya', ov_eks.is_file())
        check('path explicit must not adding line scratch', len((scratch / "overrides.jsonl").read_text(encoding="utf-8")
                   .splitlines()) == 1)
        check('path explicit also must not touch overrides canonical', _status_berkas(DEFAULT_OVERRIDES) == status_awal)
        # F-4 (unit): default follow log; without log -> default old.
        check('_default_overrides(None) == DEFAULT_OVERRIDES', _default_overrides(None) == DEFAULT_OVERRIDES)
        check('_default_overrides(log_s) == scratch / "overrides.jsonl"', _default_overrides(log_s) == scratch / "overrides.jsonl")
        # F-5 S5.2/S5.3: line JSON valid not object (list/string)
        # skipped as line broken — report() not AttributeError.
        log_mix = Path(d) / "runs-mix.jsonl"
        log_mix.write_text(
            '[1, 2]\n"hello"\n'
            + json.dumps(mk_run("2026-11-29T10:00:00", "VALID",
                                {"pemblokir": 0, "dokumen": 0, "minor": 0},
                                rid="r-mix"), ensure_ascii=False) + "\n"
            + "{not json\n", encoding="utf-8")
        rep_mix = report(str(log_mix), str(Path(d) / "ov-mix.jsonl"))
        check('assert: rep_mix["total_line"] == 1 and rep_mix["line_broken"] == 3 \\ and rep_', rep_mix["total_baris"] == 1 and rep_mix["baris_rusak"] == 3 \
            and rep_mix["run_judge"] == 1, rep_mix)
        # F-5 S5.6: severity_counts contains string not-number -> score
        # None (run not enter trend, recorded without-score), not crash.
        check('trend_score({"pemblokir": "banyak", "dokumen": 0, "minor": 0}) is None', trend_score({"pemblokir": "banyak", "dokumen": 0,
                            "minor": 0}) is None)
        check('string number remain diparse', trend_score({"pemblokir": "2", "dokumen": 0,
                            "minor": 0}) == 50)
        log_str = write_log(d, [mk_run("2026-11-29T10:00:00", "VALID",
                                       {"pemblokir": "banyak", "dokumen": 0,
                                        "minor": 0}, rid="r-str")],
                            "runs-str.jsonl")
        rep_str = report(log_str, str(Path(d) / "ov-str.jsonl"))
        check('assert: rep_str["without_skor"] == 1 and rep_str["trend_bulanan"] == []', rep_str["tanpa_skor"] == 1 and rep_str["tren_bulanan"] == [], rep_str)
        # §17.6 / Q6 round 8 (KERANGKA): Wilson + precision/gap + close.
        check('wilson_lower(0, 0) is None', wilson_lower(0, 0) is None)
        check('assert: abs(wilson_lower(20, 20) - 0.839) < 0.01', abs(wilson_lower(20, 20) - 0.839) < 0.01, wilson_lower(20, 20))
        check('assert: abs(wilson_lower(16, 20) - 0.584) < 0.01', abs(wilson_lower(16, 20) - 0.584) < 0.01, wilson_lower(16, 20))
        check('wilson_lower(0, 10) == 0.0', wilson_lower(0, 10) == 0.0)
        klaim_f = Path(d) / "agent_claims.jsonl"
        ok, _ = agent_add(str(klaim_f), "V-001", "fix2 GREEN",
                          ["selftest:run_judge"], ["content document"], "sha-a")
        check("§17.6 agent-add coverage terisi -> ok", ok)
        ok, _ = agent_add(str(klaim_f), "V-002", "without coverage", [], [], "sha-a")
        check("§17.6 agent-add without coverage -> rejected", not ok)
        ok, _ = agent_add(str(klaim_f), "V-001", "duplikat", ["x"], [], "sha-a")
        check("§17.6 agent-add id duplicate -> rejected", not ok)
        for i in range(2, 12):
            agent_add(str(klaim_f), f"V-{i:03d}", f"claim {i}",
                      ["selftest:run_judge"], [], "sha-a")
        # 11 claim: close 8 ENDURE, 2 IS REFUTED (1 tree-wrong), 1 Gap.
        for kid in ["V-001", "V-002", "V-003", "V-004", "V-005", "V-006",
                    "V-007", "V-008"]:
            ok, _ = agent_close(str(klaim_f), kid, "BERTAHAN", "EGM")
            check('assert: ok', ok, kid)
        ok, _ = agent_close(str(klaim_f), "V-009", "DIBANTAH", "Opus",
                            jenis_bantahan="pohon-salah")
        check('ok', ok)
        ok, _ = agent_close(str(klaim_f), "V-010", "DIBANTAH", "EGM")
        check('ok', ok)
        ok, _ = agent_close(str(klaim_f), "V-011", "CELAH_CAKUPAN", "EGM")
        check('ok', ok)
        rep_a = agent_report(str(klaim_f))
        check("§17.6 precision 8/10", rep_a["presisi"] == 0.8)
        check("§17.6 gap 1/11", rep_a["celah"] == round(1 / 11, 3))
        check("§17.6 wilson below < 0.80 (8/10)",
              rep_a["wilson_bawah"] is not None
              and rep_a["wilson_bawah"] < 0.80)
        check("§17.6 refutation tree-wrong recorded",
              any(b["klaim_id"] == "V-009"
                  and b["jenis_bantahan"] == "pohon-salah"
                  for b in rep_a["bantahan_terakhir"]))
        check("§17.6 threshold is postponed recorded explicit",
              any("Not yet is set" in w for w in rep_a["peringatan"]))
        check("§17.6 wilson <0.80 -> warning EGM must",
              any("EGM must more first" in w for w in rep_a["peringatan"]))
        # M-14 fix4: close repeat claim that already closed DITOLAK —
        # first silent-silent overwrite (refutation missing, precision rise:
        # V-009 IS REFUTED -> ENDURE raise precision 0.8 -> 0.9).
        ok, msg = agent_close(str(klaim_f), "V-009", "BERTAHAN", "EGM")
        check("M-14 close repeat IS REFUTED -> ENDURE rejected", not ok)
        _v9 = [c for c in load_agent_claims(str(klaim_f))
               if c["klaim_id"] == "V-009"][0]
        check("M-14 status V-009 remain IS REFUTED",
              _v9["status"] == "DIBANTAH"
              and _v9.get("jenis_bantahan") == "pohon-salah")
        check("M-14 effort close repeat recorded in history_closure",
              len(_v9.get("riwayat_penutupan", [])) == 1
              and _v9["riwayat_penutupan"][0]["status_diminta"] == "BERTAHAN"
              and _v9["riwayat_penutupan"][0]["oleh"] == "EGM")
        rep_a2 = agent_report(str(klaim_f))
        check("M-14 close repeat rejected -> precision remain 0.8",
              rep_a2["presisi"] == 0.8)
        check("§17.6 close claim not known -> fail",
              agent_close(str(klaim_f), "V-999", "BERTAHAN", "EGM")[0] is False)
        check("§17.6 status closure wrong -> fail",
              agent_close(str(klaim_f), "V-003", "VALID", "EGM")[0] is False)
        # D-8 fix4: "20 claim closed last" = 20 that most final
        # CLOSED (urut closed_ts), not 20 last is added.
        # 21 claim is added urut V-201..V-221, closed URUT OVERTURNED
        # (V-221 first, V-201 last); V-221 IS REFUTED, its remainder
        # ENDURE. Window closure = V-201..V-220 (20 ENDURE) ->
        # precision 1.0. If window using sequence file, its window
        # V-202..V-221 (19 ENDURE + 1 IS REFUTED) -> precision 0.95.
        klaim_w = Path(d) / "agent_claims_w.jsonl"
        for i in range(201, 222):
            agent_add(str(klaim_w), f"V-{i}", f"claim {i}",
                      ["selftest:run_judge"], [], "sha-a")
        agent_close(str(klaim_w), "V-221", "DIBANTAH", "Opus",
                    jenis_bantahan="pohon-salah")
        for i in range(220, 200, -1):
            agent_close(str(klaim_w), f"V-{i}", "BERTAHAN", "EGM")
        rep_w = agent_report(str(klaim_w))
        check("D-8 window = 20 claim most final closed",
              rep_w["jendela"] == 20 and rep_w["tertutup"] == 21)
        check("D-8 precision 1.0 (V-221 IS REFUTED outside window)",
              rep_w["presisi"] == 1.0 and rep_w["dibantah"] == 0)
        check("D-8 refutation last remain noting V-221",
              len(rep_w["bantahan_terakhir"]) == 1
              and rep_w["bantahan_terakhir"][0]["klaim_id"] == "V-221")
        # EGM-B-6 fix4-b2:
        # IS REFUTED ber-closed_ts broken must not falling exit
        # window silent-silent — it is sorted most new (window 20 =
        # 19 ENDURE + 1 IS REFUTED, precision 0.95) + warning.
        klaim_b6 = Path(d) / "agent_claims_b6.jsonl"
        with klaim_b6.open("w", encoding="utf-8") as _fh:
            for i in range(20):
                _fh.write(json.dumps(
                    {"klaim_id": f"V-3{i:02d}", "status": "BERTAHAN",
                     "ditutup_ts": f"2026-12-01T00:{i:02d}:00+00:00"},
                    ensure_ascii=False) + "\n")
            _fh.write(json.dumps(
                {"klaim_id": "V-399", "status": "DIBANTAH",
                 "jenis_bantahan": "pohon-salah",
                 "ditutup_ts": "bukan-ts"}, ensure_ascii=False) + "\n")
        rep_b6 = agent_report(str(klaim_b6))
        check('EGM-B-6: IS REFUTED ts broken must remain in window', rep_b6["jendela"] == 20 and rep_b6["dibantah"] == 1 \
            and rep_b6["presisi"] == 0.95)
        check('EGM-B-6: ts broken must diperingatkan', any("closed_ts broken" in p for p in rep_b6["peringatan"]))

        # --- alarm drift SPRT/CUSUM (11 Dec 2026) ---
        def drift_recs(urutan, aliran="escape", epoch="e1"):
            return [{"kind": "run", "ts": "2026-12-11T10:00:00+00:00",
                     "verdict": "VALID", "epoch": epoch,
                     aliran.replace("-", "_"): (c == "E")}
                    for c in urutan]

        check("drift: inkremen LLR event +1,609 / clean -0,085",
              abs(_LLR_KEJADIAN - 1.609) < 0.001
              and abs(_LLR_BERSIH + 0.085) < 0.001)
        check("drift: threshold LLR +-2,944, CUSUM h=4",
              abs(_LLR_ALARM - 2.944) < 0.001
              and abs(_LLR_TERIMA + 2.944) < 0.001
              and DRIFT_CUSUM_H == 4.0)
        d_r1 = drift_report(drift_recs("E..E" + "." * 28))
        ep_r1 = d_r1["aliran"]["escape"]["epoch"][0]
        check("drift r1-like: SPRT ALARM at case to-4",
              ep_r1["status"] == "ALARM" and ep_r1["putusan_pada"] == 4)
        check("drift r1-like: status stream ALARM + warning clear",
              d_r1["aliran"]["escape"]["status"] == "ALARM"
              and any("ALARM DRIFT escape" in w
                      for w in d_r1["peringatan"]))
        check("drift r1-like: line after verdict not gerakkan LLR",
              ep_r1["n"] == 4 and ep_r1["setelah_putusan"] == 28)
        d_34 = drift_report(drift_recs("." * 34))
        check("drift clean 34: SPRT not yet putus",
              d_34["aliran"]["escape"]["epoch"][0]["status"] == "berjalan")
        d_35 = drift_report(drift_recs("." * 35))
        ep_35 = d_35["aliran"]["escape"]["epoch"][0]
        check("drift clean 35: SPRT TERIMA H0 at case to-35",
              ep_35["status"] == "TERIMA H0"
              and ep_35["putusan_pada"] == 35)
        check("drift clean 35: CUSUM remain 0, without alarm",
              d_35["aliran"]["escape"]["cusum"] == 0.0
              and not d_35["aliran"]["escape"]["cusum_alarm"])
        d_ee = drift_report(drift_recs("EE" + "." * 40))
        a_ee = d_ee["aliran"]["escape"]
        check("drift CUSUM h4: 2 escape S max 3,219 without alarm false",
              a_ee["cusum_maks"] == 3.219 and not a_ee["cusum_alarm"])
        d_eee = drift_report(drift_recs("EEE"))
        check("drift CUSUM h4: 3 escape alarm at case to-3",
              d_eee["aliran"]["escape"]["cusum_alarm"]
              and d_eee["aliran"]["escape"]["cusum_alarm_pada"] == 3)
        d_ep = drift_report(drift_recs("EE", epoch="lama")
                            + drift_recs("E", epoch="baru"))
        a_ep = d_ep["aliran"]["escape"]
        check("drift epoch: SPRT epoch new start 0 (1 escape proceed)",
              [e["status"] for e in a_ep["epoch"]] == ["ALARM", "berjalan"]
              and a_ep["epoch"][1]["llr"] == 1.609)
        check("drift epoch: CUSUM kontinu cross epoch remain alarm",
              a_ep["cusum_alarm"] and a_ep["cusum_alarm_pada"] == 3)
        d_rs = drift_report(
            drift_recs("EE")
            + [{"kind": "drift-reset", "drift_aliran": "escape", "oleh": "EGM", "alasan": "adjudication done"}]
            + drift_recs("EE", epoch="baru"))
        a_rs = d_rs["aliran"]["escape"]
        check("drift reset: CUSUM ter-reset, alarm latch lepas",
              not a_rs["cusum_alarm"] and a_rs["reset_tercatat"] == 1
              and a_rs["cusum"] == 3.219)
        d_dua = drift_report(drift_recs("EE")
                             + drift_recs("." * 35,
                                          aliran="false-blocker"))
        # Alarm epoch old not permanent: after reset CUSUM +
        # epoch new clean 35, status back TERIMA H0 and
        # warning alarm old missing (history epoch remain exists).
        d_pulih = drift_report(
            drift_recs("EEE", epoch="lama")
            + [{"kind": "drift-reset", "drift_aliran": "escape", "oleh": "EGM", "alasan": "adjudication done"}]
            + drift_recs("." * 35, epoch="baru"))
        check("drift recover: alarm old not permanent after epoch new",
              d_pulih["aliran"]["escape"]["status"]
              == "TERIMA H0 (epoch last)"
              and d_pulih["aliran"]["escape"]["epoch"][0]["status"]
              == "ALARM"
              and not any("ALARM DRIFT" in w
                          for w in d_pulih["peringatan"]))
        check("drift two stream: escape ALARM, false-blocker TERIMA H0",
              d_dua["aliran"]["escape"]["status"] == "ALARM"
              and d_dua["aliran"]["false-blocker"]["status"]
              == "TERIMA H0 (epoch last)")
        d_pair = drift_report([{"drift_aliran": "escape",
                                "drift_kejadian": True, "epoch": "e1"}])
        check("drift pair drift_*: readable same",
              d_pair["aliran"]["escape"]["n"] == 1
              and d_pair["aliran"]["escape"]["kejadian"] == 1)
        d_bad = drift_report([{"escape": 1, "epoch": "e1"},
                              {"escape": "true", "epoch": "e1"},
                              {"escape": True, "false_blocker": False,
                               "epoch": "e1"},
                              {"drift_aliran": "escape", "epoch": "e1"}])
        check("drift not valid: 4 line skipped, n stream 0",
              d_bad["baris_tidak_sah"] == 4
              and d_bad["aliran"]["escape"]["n"] == 0
              and any("not valid" in w for w in d_bad["peringatan"]))
        d_kosong = drift_report([{"kind": "run", "verdict": "VALID"}])
        check("drift log old: not yet exists data, without warning alarm",
              d_kosong["aliran"]["escape"]["status"]
              == "not yet exists data drift"
              and d_kosong["peringatan"] == [])
        d_noep = drift_report([{"escape": False}])
        check("drift without epoch: is calculated + diperingatkan",
              d_noep["tanpa_epoch"] == 1
              and any("without epoch" in w for w in d_noep["peringatan"]))
        # EGM MINOR-1: alarm SPRT epoch old not dibungkam one
        # line clean labeled epoch new (CUSUM in here 3,048 < 4,
        # become that endure pure alarm SPRT).
        d_bungkam = drift_report(drift_recs("E..E", epoch="lama")
                                 + drift_recs(".", epoch="baru"))
        check("drift MINOR-1: 1 clean epoch new not bungkam alarm",
              d_bungkam["aliran"]["escape"]["status"] == "ALARM"
              and not d_bungkam["aliran"]["escape"]["cusum_alarm"]
              and any("ALARM DRIFT escape: SPRT epoch old" in w
                      for w in d_bungkam["peringatan"]))
        d_putus_baru = drift_report(drift_recs("E..E", epoch="lama")
                                    + drift_recs("." * 35,
                                                 epoch="baru"))
        check("drift MINOR-1: epoch new TERIMA H0 selesaikan alarm",
              d_putus_baru["aliran"]["escape"]["status"]
              == "TERIMA H0 (epoch last)"
              and d_putus_baru["aliran"]["escape"]["sprt_alarm_aktif"]
              is None
              and not any("ALARM DRIFT" in w
                          for w in d_putus_baru["peringatan"]))
        d_reset_sprt = drift_report(
            drift_recs("E..E", epoch="lama")
            + [{"kind": "drift-reset", "drift_aliran": "escape",
                "oleh": "EGM", "alasan": "label ambiguous CAL-x"}]
            + drift_recs(".", epoch="baru"))
        check("drift MINOR-1: drift-reset valid selesaikan alarm SPRT",
              d_reset_sprt["aliran"]["escape"]["sprt_alarm_aktif"]
              is None
              and not any("ALARM DRIFT" in w
                          for w in d_reset_sprt["peringatan"]))
        # EGM MINOR-2: label epoch in-strip, "(without epoch)"
        # terlarang, epoch non-kontigu marked + diperingatkan.
        d_strip = drift_report(drift_recs("E", epoch="e1")
                               + drift_recs("E", epoch=" e1"))
        check("drift MINOR-2: 'e1' + ' e1' one epoch, SPRT ALARM",
              len(d_strip["aliran"]["escape"]["epoch"]) == 1
              and d_strip["aliran"]["escape"]["epoch"][0]["status"]
              == "ALARM")
        d_tabrak = drift_report(drift_recs("E", epoch="(without epoch)"))
        check("drift MINOR-2: epoch '(without epoch)' rejected not valid",
              d_tabrak["baris_tidak_sah"] == 1
              and d_tabrak["aliran"]["escape"]["n"] == 0)
        d_nonkon = drift_report(drift_recs(".", epoch="e1")
                                + drift_recs(".", epoch="e2")
                                + drift_recs(".", epoch="e1"))
        check("drift MINOR-2: epoch non-kontigu marked+diperingatkan",
              d_nonkon["aliran"]["escape"]["epoch"][0]["non_kontigu"]
              and any("non-kontigu" in w
                      for w in d_nonkon["peringatan"]))
        # EGM MINOR-3: warning CUSUM displaying S when alarm,
        # not S now that already fall to 0.
        d_saat = drift_report(drift_recs("EEE" + "." * 100))
        check("drift MINOR-3: S when alarm 4,828 although S now 0",
              d_saat["aliran"]["escape"]["cusum"] == 0.0
              and d_saat["aliran"]["escape"]["cusum_saat_alarm"]
              == 4.828
              and any("S when alarm=4.828" in w
                      for w in d_saat["peringatan"]))
        # Note EGM: drift-reset bare (without by/reason)
        # rejected, latch CUSUM + alarm SPRT not lepas.
        d_telanjang = drift_report(
            drift_recs("EEE")
            + [{"kind": "drift-reset", "drift_aliran": "escape"}])
        check("drift note: reset bare rejected, latch endure",
              d_telanjang["baris_tidak_sah"] == 1
              and d_telanjang["aliran"]["escape"]["cusum_alarm"]
              and d_telanjang["aliran"]["escape"]["reset_tercatat"]
              == 0)
        log_drift = write_log(d, drift_recs("E..E"), "runs-drift.jsonl")
        rep_drift = report(log_drift, str(Path(d) / "ov-drift.jsonl"))
        check("drift report(): ALARM in dict and warning",
              rep_drift["drift"]["aliran"]["escape"]["status"] == "ALARM"
              and any("ALARM DRIFT escape" in w
                      for w in rep_drift["peringatan"]))
        cli_d = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()),
             "--log", log_drift, "--overrides",
             str(Path(d) / "ov-drift.jsonl")],
            capture_output=True, text=True)
        check("drift CLI: ALARM DRIFT appear, exit 0",
              cli_d.returncode == 0
              and "ALARM DRIFT escape" in cli_d.stdout
              and "alarm drift SPRT" in cli_d.stdout)

    print(f"self-test: OK (monitor: {len(checks)} inspection — rate, trend, override, score agent, drift SPRT/CUSUM)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log", default=str(DEFAULT_LOG))
    ap.add_argument("--json", action="store_true", help="output JSON raw")
    ap.add_argument("--override", action="store_true")
    ap.add_argument("--run-id", help="run_id or ts run that in-override")
    ap.add_argument("--old-verdict", help="verdict recorded that is hoped")
    ap.add_argument("--new-verdict", help="verdict new")
    ap.add_argument("--reason", help="reason override")
    ap.add_argument("--who", help="who that meng-override")
    ap.add_argument("--overrides", default=None,
                    help="file overrides (default: follow directory "
                         "--log — F-4 fix12c; explicit always win)")
    ap.add_argument("--agent", action="store_true",
                    help="report score kepercayaan agent (§17.6, KERANGKA Q6)")
    ap.add_argument("--claims", default=None,
                    help="file agent_claims.jsonl (default: "
                         "runs/agent_claims.jsonl)")
    ap.add_argument("--agent-add", action="store_true")
    ap.add_argument("--agent-close", action="store_true")
    ap.add_argument("--klaim-id", help="id claim verification (V-112)")
    ap.add_argument("--status", help="status closure claim "
                    "(BERTAHAN/DIBANTAH/CELAH_CAKUPAN)")
    ap.add_argument("--oleh", help="who that closing claim (EGM/parent)")
    ap.add_argument("--jenis-bantahan",
                    help="type refutation (tree-wrong/green-false/other)")
    ap.add_argument("--pernyataan", help="statement claim (GREEN/LOLOS)")
    ap.add_argument("--cakupan",
                    help="coverage claim, dipisah koma (must diisi)")
    ap.add_argument("--di-luar-cakupan",
                    help="outside coverage, dipisah koma")
    ap.add_argument("--artefak-sha", help="sha artifact that claimed")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if args.agent_add:
        if not args.klaim_id or not args.pernyataan or not args.cakupan:
            ap.error("--agent-add need --klaim-id, --pernyataan, --cakupan")
        ok, msg = agent_add(
            args.claims, args.klaim_id, args.pernyataan,
            [c.strip() for c in args.cakupan.split(",") if c.strip()],
            [c.strip() for c in (args.di_luar_cakupan or "").split(",")
             if c.strip()],
            args.artefak_sha)
        print(msg)
        return 0 if ok else 1
    if args.agent_close:
        if not args.klaim_id or not args.status or not args.oleh:
            ap.error("--agent-close need --klaim-id, --status, --oleh")
        ok, msg = agent_close(args.claims, args.klaim_id, args.status,
                              args.oleh,
                              jenis_bantahan=args.jenis_bantahan)
        print(msg)
        return 0 if ok else 1
    if args.agent:
        rep_a = agent_report(args.claims)
        if args.json:
            print(json.dumps(rep_a, ensure_ascii=False, indent=2))
        else:
            _print_agent_report(rep_a)
        return 0
    # F-4 (v1.4 fix12c): default --overrides follow --log; if
    # --log not given, _default_overrides return default
    # old (runs/overrides.jsonl beside script).
    overrides = args.overrides or str(_default_overrides(args.log))
    if args.override:
        if not args.run_id or not args.new_verdict or not args.reason or not args.who:
            ap.error("--override need --run-id, --new-verdict, --reason, --who")
        ok, msg = do_override(args.log, overrides, args.run_id,
                              args.new_verdict, args.reason, args.who,
                              old_verdict=args.old_verdict)
        print(msg)
        return 0 if ok else 1
    rep = report(args.log, overrides)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        _print_report(rep)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
