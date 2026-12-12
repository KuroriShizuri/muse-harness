#!/usr/bin/env python3
"""Runbook terprogram transisi epoch model (recalibration epoch).

Saat model/rubrik berganti epoch, ambang lama tidak boleh diwarisi
diam-diam. Runbook ini menjalankan, atas bank jangkar (anchor bank)
berpasangan lama-vs-baru yang sama persis:

  1. Kuantil conformal q baru dari skor nonconformity model baru:
     q = nilai ke-ceil((n+1)(1-alpha)) terkecil; bank terlalu
     kecil untuk alpha itu -> transisi DIBLOKIR (q tak hingga
     bukan ambang).
  2. Laju abstain model baru vs target SLA, toleransi +-3 poin
     persen; di luar itu transisi diblokir.
  3. Jembatan Pareto per slice: tiap slice wajib non-inferior
     (bootstrap berpasangan deterministik ber-seed atas selisih
     kualitas baru-lama; batas bawah CI >= -margin, margin
     di-cap keras <= 0,05). Kenaikan agregat tidak boleh
     membeli kemunduran satu slice.
  4. Reset CUSUM: baseline/slack/state baru, hanya sah dengan
     penanggung jawab + alasan (cermin aturan drift-reset monitor;
     reset telanjang ditolak).
  5. Event MODEL_EPOCH_TRANSITION + ramp cutover 10/50/100 dengan
     gerbang rollback per tahap: tahap gagal -> kembali ke persen
     sebelumnya (10 -> 0) dan ramp berhenti.

Simulasi (``simulate``) memakai data SINTETIS berlabel jelas di
setiap keluaran (``data_kind: synthetic_simulation``) — bukan data
produksi dan bukan bukti kualitas model mana pun; anchor
sintetis berpenanda prefiks khusus. Jalur ``run`` menerima
berkas JSON rekaman jangkar nyata dari pemanggil dan menolak
data sintetis yang dicuci lewat ``provided_records`` (penanda
anchor / label epoch / oleh-alasan simulasi).

Pemakaian:
  python3 recalibration_epoch.py simulate [--seed 42]
  python3 recalibration_epoch.py run --input epoch.json
  python3 recalibration_epoch.py --self-test

Kode keluar: 0 transisi/ramp sah; 1 transisi diblokir atau ramp
rollback (keputusan jujur, laporan JSON tetap tercetak);
2 masukan rusak.
"""
import argparse
import hashlib
import json
import math
import random
import re
import sys
from pathlib import Path

SCHEMA_EVENT = "model-epoch-transition/1"
SLICES = ("kode", "tes", "data", "dokumen", "keamanan", "lain")
REQUIRED_SLICES = ("kode", "tes", "data", "dokumen", "keamanan")
MIN_ANCHOR = 30
MIN_SLICE_N = 10
DEFAULT_ALPHA = 0.10
ABSTAIN_SLA_TOLERANCE = 0.03  # +-3 poin persen
DEFAULT_MARGIN = 0.02
# Cap keras margin non-inferiority: margin payload 0,5 akan
# meloloskan slice yang mundur -0,15. Di atas 5 poin persen
# bukan lagi "non-inferior", jadi ditolak kelas masukan.
MAX_MARGIN = 0.05
MAX_BOOTSTRAP_B = 20_000
MAX_SEED_ABS = 2 ** 63 - 1
# Penanda anchor sintetis: hash rekaman simulate() diawali
# prefiks ini, jadi rekaman sintetis yang dicuci lewat jalur
# provided_records tetap terdeteksi walau label epoch/cusum
# diganti. (Penyerang yang meng-hash ulang semua id membuat
# data tak terbedakan dari data nyata — di luar jangkauan
# runbook, dinyatakan di referensi.)
SYNTHETIC_ANCHOR_PREFIX = "51e7e71c0000"
_SYNTHETIC_WORDS = ("sintetis", "synthetic", "simulasi",
                    "simulation")
BOOTSTRAP_B = 2000
MAX_ANCHOR = 20_000
_EPS = 1e-9  # toleransi float di tepi gerbang persis
RAMP_STAGES = (10, 50, 100)
# Parameter CUSUM cermin monitor.py (h=4; LLR dari p0/p1).
CUSUM_H = 4.0
_EPOCH_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
_HASH_RE = re.compile(r"^[0-9a-f]{64}$")
_RECORD_FIELDS = {"anchor_id_hash", "slice", "nonconformity",
                  "abstain_old", "abstain_new",
                  "quality_old", "quality_new"}
_INPUT_FIELDS = {"old_epoch", "new_epoch", "alpha",
                 "abstain_sla_target", "margin", "seed",
                 "cusum", "records", "stage_metrics"}
_CUSUM_FIELDS = {"p0", "p1", "oleh", "alasan"}
_STAGE_FIELDS = {"pct", "escape_rate", "abstain_rate",
                 "cusum_alarm"}


class EpochError(Exception):
    """Masukan rusak (kelas 2): tidak ada transisi parsial."""


def _finite_number(value, field, low=None, high=None):
    if not isinstance(value, (int, float)) \
            or isinstance(value, bool):
        raise EpochError(f"{field} wajib angka finite")
    try:
        value = float(value)
    except OverflowError:  # integer raksasa -> galat rapi
        raise EpochError(f"{field} wajib angka finite")
    if not math.isfinite(value):
        raise EpochError(f"{field} wajib angka finite")
    if low is not None and value < low:
        raise EpochError(f"{field} wajib >= {low}")
    if high is not None and value > high:
        raise EpochError(f"{field} wajib <= {high}")
    return value


def validate_records(records):
    """Validasi bank jangkar: field persis, id hash unik, slice
    enum, angka finite dalam rentang, bool persis."""
    if not isinstance(records, list) or not records:
        raise EpochError("records wajib list tak-kosong")
    if len(records) > MAX_ANCHOR:
        raise EpochError(
            f"records melebihi cap {MAX_ANCHOR} "
            "(kerja bootstrap wajib terbatas)")
    seen = set()
    out = []
    for i, rec in enumerate(records):
        ctx = f"records[{i}]"
        if not isinstance(rec, dict) or set(rec) != _RECORD_FIELDS:
            raise EpochError(
                f"{ctx} field harus persis {sorted(_RECORD_FIELDS)}")
        anchor = rec["anchor_id_hash"]
        if not isinstance(anchor, str) or not _HASH_RE.match(anchor):
            raise EpochError(
                f"{ctx}.anchor_id_hash wajib sha256 64 hex kecil")
        if anchor in seen:
            raise EpochError(f"{ctx} anchor_id_hash duplikat "
                             "(bank berpasangan tidak boleh "
                             "menghitung kasus yang sama dua kali)")
        seen.add(anchor)
        if rec["slice"] not in SLICES:
            raise EpochError(f"{ctx}.slice harus salah satu {SLICES}")
        for field in ("abstain_old", "abstain_new"):
            if not isinstance(rec[field], bool):
                raise EpochError(f"{ctx}.{field} wajib bool persis")
        out.append({
            "anchor_id_hash": anchor,
            "slice": rec["slice"],
            "nonconformity": _finite_number(
                rec["nonconformity"], f"{ctx}.nonconformity",
                low=0.0, high=1e6),
            "abstain_old": rec["abstain_old"],
            "abstain_new": rec["abstain_new"],
            "quality_old": _finite_number(
                rec["quality_old"], f"{ctx}.quality_old",
                low=0.0, high=1.0),
            "quality_new": _finite_number(
                rec["quality_new"], f"{ctx}.quality_new",
                low=0.0, high=1.0),
        })
    return out


def conformal_quantile(scores, alpha=DEFAULT_ALPHA):
    """Kuantil conformal split: peringkat ceil((n+1)(1-alpha)).

    Kembalikan (q, rank, n); q=None bila rank > n (bank terlalu
    kecil untuk alpha ini — pemanggil wajib memblokir, bukan
    memakai max(scores) diam-diam)."""
    alpha = _finite_number(alpha, "alpha", low=0.0, high=0.5)
    if alpha <= 0.0:
        raise EpochError("alpha wajib angka finite di (0, 0.5]")
    if not isinstance(scores, (list, tuple)):
        raise EpochError("skor nonconformity wajib list")
    vals = sorted(_finite_number(s, "nonconformity", low=0.0)
                  for s in scores)
    n = len(vals)
    if n == 0:
        raise EpochError("skor nonconformity kosong")
    rank = math.ceil((n + 1) * (1.0 - alpha))
    if rank > n:
        return (None, rank, n)
    return (vals[rank - 1], rank, n)


def paired_bootstrap_ci(diffs, seed, b=BOOTSTRAP_B):
    """CI persentil 95% rerata selisih berpasangan, deterministik:
    seed sama -> hasil bit-sama. Resample indeks berpasangan
    (kasus yang sama lama/baru), bukan dua sampel bebas."""
    if not isinstance(diffs, (list, tuple)) or not diffs:
        raise EpochError("diffs wajib list tak-kosong")
    if len(diffs) > MAX_ANCHOR:
        raise EpochError(f"diffs melebihi cap {MAX_ANCHOR}")
    if not isinstance(seed, int) or isinstance(seed, bool) \
            or abs(seed) > MAX_SEED_ABS:
        raise EpochError("seed wajib int dalam rentang wajar")
    if not isinstance(b, int) or isinstance(b, bool) \
            or not 100 <= b <= MAX_BOOTSTRAP_B:
        raise EpochError(
            f"bootstrap B wajib int 100..{MAX_BOOTSTRAP_B}")
    vals = [_finite_number(d, "diff", low=-1.0, high=1.0)
            for d in diffs]
    n = len(vals)
    rng = random.Random(seed)
    means = []
    for _ in range(b):
        total = 0.0
        for _ in range(n):
            total += vals[rng.randrange(n)]
        means.append(total / n)
    means.sort()
    low = means[int(0.025 * b)]
    high = means[min(b - 1, int(0.975 * b))]
    return (low, high)


def slice_bridge(records, margin=DEFAULT_MARGIN, seed=42):
    """Jembatan Pareto: verdict non-inferiority per slice.

    Slice dengan n < MIN_SLICE_N berverdict TIDAK_CUKUP_DATA dan
    memblokir (bukan lolos diam-diam). Seed per slice diturunkan
    deterministik dari seed induk + nama slice."""
    margin = _finite_number(margin, "margin", low=0.0,
                            high=MAX_MARGIN)
    if not isinstance(seed, int) or isinstance(seed, bool) \
            or abs(seed) > MAX_SEED_ABS:
        raise EpochError("seed wajib int dalam rentang wajar")
    records = validate_records(records)
    by_slice = {}
    for rec in records:
        by_slice.setdefault(rec["slice"], []).append(
            rec["quality_new"] - rec["quality_old"])
    verdicts = []
    for name in sorted(by_slice):
        diffs = by_slice[name]
        mean_diff = sum(diffs) / len(diffs)
        if len(diffs) < MIN_SLICE_N:
            verdicts.append({
                "slice": name, "n": len(diffs),
                "mean_diff": round(mean_diff, 6),
                "ci95_low": None, "ci95_high": None,
                "verdict": "TIDAK_CUKUP_DATA"})
            continue
        # Seed tepi: seed induk sah di MAX_SEED_ABS tidak boleh
        # gagal hanya karena turunan per-slice melewati cap.
        # Wrap deterministik ke rentang sah (seed biasa tidak
        # berubah; hanya seed dalam jarak offset slice dari cap
        # yang berputar ke ujung negatif).
        slice_seed = seed + sum(name.encode("utf-8"))
        if slice_seed > MAX_SEED_ABS:
            slice_seed -= 2 * MAX_SEED_ABS + 1
        low, high = paired_bootstrap_ci(diffs, slice_seed)
        verdicts.append({
            "slice": name, "n": len(diffs),
            "mean_diff": round(mean_diff, 6),
            "ci95_low": round(low, 6),
            "ci95_high": round(high, 6),
            "verdict": ("NON_INFERIOR" if low >= -margin - _EPS
                        else "INFERIOR")})
    return verdicts


def cusum_reset(p0, p1, oleh, alasan):
    """Reset CUSUM epoch baru: baseline p0, slack dari LLR
    p0-vs-p1 (cermin monitor), state S=0, latch alarm lepas.
    Tanpa oleh+alasan tak-kosong reset ditolak (reset telanjang
    tidak pernah sah)."""
    p0 = _finite_number(p0, "cusum.p0", low=1e-9, high=0.5)
    p1 = _finite_number(p1, "cusum.p1", low=1e-9, high=0.9)
    if p1 <= p0:
        raise EpochError("cusum.p1 wajib > cusum.p0")
    if not isinstance(oleh, str) or not oleh.strip() \
            or len(oleh) > 200:
        raise EpochError("reset CUSUM wajib 'oleh' tak-kosong")
    if not isinstance(alasan, str) or not alasan.strip() \
            or len(alasan) > 1000:
        raise EpochError("reset CUSUM wajib 'alasan' tak-kosong")
    return {
        "baseline_p0": p0,
        "p1": p1,
        "slack_llr_kejadian": round(math.log(p1 / p0), 6),
        "slack_llr_bersih": round(
            math.log((1 - p1) / (1 - p0)), 6),
        "h": CUSUM_H,
        "state_s": 0.0,
        "alarm_latched": False,
        "oleh": oleh.strip(),
        "alasan": alasan.strip(),
    }


def ramp_bucket(manifest_id_hash):
    """Bucket ramp stabil 0..99 dari hash id: kasus yang sama
    selalu di sisi yang sama pada persen yang sama, dan himpunan
    10% subset 50% subset 100% (monoton)."""
    if not isinstance(manifest_id_hash, str) \
            or not _HASH_RE.match(manifest_id_hash):
        raise EpochError("manifest_id_hash wajib sha256 64 hex")
    return int(manifest_id_hash[:8], 16) % 100


def in_ramp(manifest_id_hash, pct):
    if not isinstance(pct, int) or isinstance(pct, bool) \
            or pct not in (0,) + RAMP_STAGES:
        raise EpochError(f"pct ramp harus salah satu "
                         f"{(0,) + RAMP_STAGES}")
    return ramp_bucket(manifest_id_hash) < pct


def run_ramp(stage_metrics, abstain_sla_target,
             max_escape_rate=0.02):
    """Jalankan ramp 10/50/100 atas metrik tahap terukur.

    Tiap tahap wajib metrik persis untuk persennya, berurutan;
    gerbang tahap: escape_rate <= max, abstain dalam SLA +-3pp,
    tanpa alarm CUSUM. Tahap gagal -> rollback ke persen
    sebelumnya dan ramp berhenti (tahap berikutnya tidak dinilai
    seolah-olah aman)."""
    target = _finite_number(abstain_sla_target, "abstain_sla_target",
                            low=0.0, high=1.0)
    max_escape = _finite_number(max_escape_rate, "max_escape_rate",
                                low=0.0, high=1.0)
    if not isinstance(stage_metrics, list) \
            or len(stage_metrics) != len(RAMP_STAGES):
        raise EpochError(
            f"stage_metrics wajib {len(RAMP_STAGES)} tahap "
            f"{RAMP_STAGES}")
    stages = []
    current = 0
    for expected_pct, raw in zip(RAMP_STAGES, stage_metrics):
        if not isinstance(raw, dict) or set(raw) != _STAGE_FIELDS:
            raise EpochError(
                f"tahap {expected_pct} field harus persis "
                f"{sorted(_STAGE_FIELDS)}")
        if not isinstance(raw["pct"], int) \
                or isinstance(raw["pct"], bool) \
                or raw["pct"] != expected_pct:
            raise EpochError(
                f"tahap wajib berurutan {RAMP_STAGES}; dapat "
                f"pct={raw['pct']!r} saat mengharap {expected_pct}")
        escape = _finite_number(raw["escape_rate"], "escape_rate",
                                low=0.0, high=1.0)
        abstain = _finite_number(raw["abstain_rate"],
                                 "abstain_rate", low=0.0, high=1.0)
        if not isinstance(raw["cusum_alarm"], bool):
            raise EpochError("cusum_alarm wajib bool persis")
        reasons = []
        if escape > max_escape + _EPS:
            reasons.append("escape_rate_melebihi_batas")
        if abs(abstain - target) > ABSTAIN_SLA_TOLERANCE + _EPS:
            reasons.append("abstain_di_luar_sla")
        if raw["cusum_alarm"]:
            reasons.append("alarm_cusum")
        if reasons:
            stages.append({"pct": expected_pct, "verdict": "GAGAL",
                           "reasons": reasons,
                           "rollback_ke": current})
            return {"stages": stages, "final_pct": current,
                    "decision": "ROLLED_BACK"}
        stages.append({"pct": expected_pct, "verdict": "LOLOS",
                       "reasons": [], "rollback_ke": None})
        current = expected_pct
    return {"stages": stages, "final_pct": 100,
            "decision": "CUTOVER_SELESAI"}


def plan_transition(payload, data_kind):
    """Runbook penuh atas satu payload tervalidasi.

    Kembalikan laporan event MODEL_EPOCH_TRANSITION; field
    ``decision`` TRANSISI_DIIZINKAN hanya bila SEMUA gerbang
    lolos (anchor cukup, q finite, abstain SLA, semua slice
    non-inferior, reset CUSUM sah, ramp selesai). Kegagalan
    gerbang mana pun = TRANSISI_DIBLOKIR/ROLLED_BACK dengan
    alasan terdaftar — tidak ada lolos parsial diam-diam."""
    if data_kind not in ("synthetic_simulation", "provided_records"):
        raise EpochError("data_kind tidak dikenal")
    if not isinstance(payload, dict) \
            or set(payload) != _INPUT_FIELDS:
        raise EpochError(
            f"payload field harus persis {sorted(_INPUT_FIELDS)}")
    for field in ("old_epoch", "new_epoch"):
        value = payload[field]
        if not isinstance(value, str) or not _EPOCH_RE.match(value):
            raise EpochError(
                f"{field} wajib label epoch [a-z0-9._-] <=64")
    if payload["old_epoch"] == payload["new_epoch"]:
        raise EpochError("epoch baru wajib berbeda dari epoch lama")
    alpha = _finite_number(payload["alpha"], "alpha", low=0.0,
                           high=0.5)
    if alpha <= 0.0:
        raise EpochError("alpha wajib angka finite di (0, 0.5]")
    target = _finite_number(payload["abstain_sla_target"],
                            "abstain_sla_target", low=0.0, high=1.0)
    margin = _finite_number(payload["margin"], "margin", low=0.0,
                            high=MAX_MARGIN)
    seed = payload["seed"]
    if not isinstance(seed, int) or isinstance(seed, bool) \
            or abs(seed) > MAX_SEED_ABS:
        raise EpochError("seed wajib int dalam rentang wajar")
    cusum_in = payload["cusum"]
    if not isinstance(cusum_in, dict) \
            or set(cusum_in) != _CUSUM_FIELDS:
        raise EpochError(
            f"cusum field harus persis {sorted(_CUSUM_FIELDS)}")
    records = validate_records(payload["records"])
    if data_kind == "provided_records":
        # Label sintetis tidak boleh dicuci lewat jalur data
        # nyata: penanda anchor simulate(), label epoch, atau
        # oleh/alasan reset yang menyebut sintetis/simulasi
        # menolak payload ini kelas masukan.
        markers = []
        if any(r["anchor_id_hash"].startswith(
                SYNTHETIC_ANCHOR_PREFIX) for r in records):
            markers.append("anchor_sintetis")
        label_text = " ".join(
            [payload["old_epoch"], payload["new_epoch"],
             str(cusum_in.get("oleh", "")),
             str(cusum_in.get("alasan", ""))]).lower()
        if any(word in label_text for word in _SYNTHETIC_WORDS):
            markers.append("label_sintetis")
        if markers:
            raise EpochError(
                "data sintetis/simulasi tidak boleh masuk jalur "
                f"provided_records ({', '.join(markers)}); pakai "
                "simulate agar label sintetis tetap melekat")
    n = len(records)

    blockers = []
    if n < MIN_ANCHOR:
        blockers.append(f"anchor_bank_terlalu_kecil_n{n}")
    q, rank, _ = conformal_quantile(
        [r["nonconformity"] for r in records], alpha)
    if q is None:
        blockers.append("kuantil_conformal_tak_hingga_bank_kecil")
    abstain_old = sum(r["abstain_old"] for r in records) / n
    abstain_new = sum(r["abstain_new"] for r in records) / n
    abstain_ok = abs(abstain_new - target) \
        <= ABSTAIN_SLA_TOLERANCE + _EPS
    if not abstain_ok:
        blockers.append("abstain_di_luar_sla_3pp")
    present = {r["slice"] for r in records}
    for name in REQUIRED_SLICES:
        if name not in present:
            blockers.append(f"slice_wajib_hilang_{name}")
    slices = slice_bridge(records, margin, seed)
    for s in slices:
        if s["verdict"] != "NON_INFERIOR":
            blockers.append(f"slice_{s['slice']}_{s['verdict'].lower()}")
    reset = cusum_reset(cusum_in["p0"], cusum_in["p1"],
                        cusum_in["oleh"], cusum_in["alasan"])
    ramp = run_ramp(payload["stage_metrics"], target)
    if ramp["decision"] != "CUTOVER_SELESAI":
        blockers.append("ramp_rollback")

    decision = ("TRANSISI_DIIZINKAN" if not blockers
                else "TRANSISI_DIBLOKIR")
    return {
        "schema": SCHEMA_EVENT,
        "event": "MODEL_EPOCH_TRANSITION",
        "data_kind": data_kind,
        "synthetic": data_kind == "synthetic_simulation",
        "old_epoch": payload["old_epoch"],
        "new_epoch": payload["new_epoch"],
        "anchor_n": n,
        "alpha": alpha,
        "conformal_q": (round(q, 6) if q is not None else None),
        "conformal_rank": rank,
        "abstain_rate_old": round(abstain_old, 6),
        "abstain_rate_new": round(abstain_new, 6),
        "abstain_sla_target": target,
        "abstain_sla_tolerance_pp": ABSTAIN_SLA_TOLERANCE,
        "abstain_sla_ok": abstain_ok,
        "margin": margin,
        "slices": slices,
        "cusum_reset": reset,
        "ramp": ramp,
        "blockers": blockers,
        "decision": decision,
    }


def simulate(seed=42, degrade_slice=None, abstain_shift=0.0):
    """Simulasi SINTETIS berlabel: bank jangkar dibangkitkan
    deterministik dari seed; bukan data produksi. Parameter
    degrade_slice/abstain_shift hanya untuk menguji gerbang.
    degrade_slice wajib None atau salah satu slice wajib yang
    benar-benar dibangkitkan: typo (mis. "keamanann") atau
    slice di luar bank sintetis ("lain") ditolak, bukan
    diam-diam menghasilkan simulasi sehat."""
    if not isinstance(seed, int) or isinstance(seed, bool) \
            or abs(seed) > MAX_SEED_ABS:
        raise EpochError("seed wajib int dalam rentang wajar")
    if degrade_slice is not None \
            and degrade_slice not in REQUIRED_SLICES:
        raise EpochError(
            f"degrade_slice harus None atau salah satu "
            f"{REQUIRED_SLICES}; dapat {degrade_slice!r}")
    abstain_shift = _finite_number(abstain_shift, "abstain_shift",
                                   low=-1.0, high=1.0)
    rng = random.Random(seed)
    records = []
    for i in range(240):
        slice_name = REQUIRED_SLICES[i % 5]  # 5 slice x 48
        quality_old = min(1.0, max(0.0, rng.gauss(0.82, 0.08)))
        delta = rng.gauss(0.01, 0.03)
        if degrade_slice == slice_name:
            delta = rng.gauss(-0.12, 0.03)
        quality_new = min(1.0, max(0.0, quality_old + delta))
        records.append({
            "anchor_id_hash": SYNTHETIC_ANCHOR_PREFIX
            + hashlib.sha256(
                f"sintetis-{seed}-{i}".encode()).hexdigest()
            [len(SYNTHETIC_ANCHOR_PREFIX):],
            "slice": slice_name,
            "nonconformity": round(abs(rng.gauss(0.18, 0.07)), 6),
            "abstain_old": rng.random() < 0.10,
            "abstain_new": rng.random() < 0.10 + abstain_shift,
            "quality_old": round(quality_old, 6),
            "quality_new": round(quality_new, 6),
        })
    abstain_new_rate = sum(r["abstain_new"] for r in records) \
        / len(records)
    payload = {
        "old_epoch": "epoch-sintetis-lama",
        "new_epoch": "epoch-sintetis-baru",
        "alpha": DEFAULT_ALPHA,
        "abstain_sla_target": 0.10,  # SLA tetap, bukan dari data
        "margin": DEFAULT_MARGIN,
        "seed": seed,
        "cusum": {"p0": 0.02, "p1": 0.10,
                  "oleh": "simulasi",
                  "alasan": "simulasi sintetis runbook epoch"},
        "records": records,
        "stage_metrics": [
            {"pct": pct, "escape_rate": 0.01,
             "abstain_rate": round(abstain_new_rate, 6),
             "cusum_alarm": False}
            for pct in RAMP_STAGES],
    }
    report = plan_transition(payload, "synthetic_simulation")
    report["label"] = ("SIMULASI SINTETIS — data dibangkitkan "
                       "dari seed, bukan data produksi dan bukan "
                       "bukti kualitas model")
    return report


def _payload(records, **over):
    payload = {
        "old_epoch": "epoch-lama", "new_epoch": "epoch-baru",
        "alpha": 0.10, "abstain_sla_target": 0.10,
        "margin": DEFAULT_MARGIN, "seed": 7,
        "cusum": {"p0": 0.02, "p1": 0.10, "oleh": "penguji",
                  "alasan": "transisi epoch terencana"},
        "records": records,
        "stage_metrics": [
            {"pct": pct, "escape_rate": 0.01,
             "abstain_rate": 0.10, "cusum_alarm": False}
            for pct in RAMP_STAGES],
    }
    payload.update(over)
    return payload


def _records(n=120, delta=0.01, abstain_new_rate=0.10,
             degrade=None):
    rng = random.Random(99)
    records = []
    for i in range(n):
        slice_name = REQUIRED_SLICES[i % 5]
        d = -0.15 if degrade == slice_name else delta
        records.append({
            "anchor_id_hash": f"{i:064x}",
            "slice": slice_name,
            "nonconformity": 0.05 + (i % 20) * 0.01,
            "abstain_old": (i % 10) == 0,
            "abstain_new": rng.random() < abstain_new_rate,
            "quality_old": 0.80,
            "quality_new": min(1.0, max(0.0, 0.80 + d)),
        })
    return records


def self_test():
    checks = []

    def check(name, cond, detail=None):
        if not cond:
            raise AssertionError(f"{name} :: {detail!r}")
        checks.append(name)

    def rejects(name, fn):
        try:
            fn()
        except EpochError:
            check(name, True)
            return
        check(name, False, "diterima padahal harus ditolak")

    # Kuantil conformal eksak: n=9, alpha=0.1 -> rank ceil(10*0.9)=9
    q, rank, n = conformal_quantile(
        [0.9, 0.1, 0.5, 0.3, 0.7, 0.2, 0.8, 0.4, 0.6], 0.10)
    check("kuantil conformal rank 9/9", (q, rank, n) == (0.9, 9, 9),
          (q, rank, n))
    # n=8, alpha=0.1 -> rank ceil(9*0.9)=9 > 8 -> q tak hingga.
    q, rank, n = conformal_quantile([0.1] * 8, 0.10)
    check("bank kecil q None", q is None and rank == 9, (q, rank))
    rejects("alpha 0 ditolak", lambda: conformal_quantile([0.1], 0))
    rejects("nonconformity negatif ditolak",
            lambda: conformal_quantile([-0.1] * 20, 0.1))

    # Bootstrap deterministik + CI memuat rerata konstan.
    ci1 = paired_bootstrap_ci([0.05] * 30, seed=3)
    ci2 = paired_bootstrap_ci([0.05] * 30, seed=3)
    check("bootstrap deterministik", ci1 == ci2)
    check("bootstrap konstan eksak",
          abs(ci1[0] - 0.05) < 1e-12 and abs(ci1[1] - 0.05) < 1e-12,
          ci1)
    ci_neg = paired_bootstrap_ci([-0.10] * 30, seed=3)
    check("bootstrap negatif di bawah -margin",
          ci_neg[1] < -DEFAULT_MARGIN, ci_neg)

    # Transisi sehat diizinkan; semua gerbang tercatat.
    healthy = plan_transition(_payload(_records()),
                              "provided_records")
    check("transisi sehat diizinkan",
          healthy["decision"] == "TRANSISI_DIIZINKAN"
          and healthy["blockers"] == [], healthy["blockers"])
    check("event berlabel benar",
          healthy["event"] == "MODEL_EPOCH_TRANSITION"
          and healthy["synthetic"] is False)
    check("q finite tercatat", healthy["conformal_q"] is not None)
    check("reset CUSUM state nol",
          healthy["cusum_reset"]["state_s"] == 0.0
          and healthy["cusum_reset"]["alarm_latched"] is False)
    check("slack LLR cermin monitor",
          abs(healthy["cusum_reset"]["slack_llr_kejadian"]
              - round(math.log(5.0), 6)) < 1e-9)
    check("ramp selesai 100",
          healthy["ramp"]["final_pct"] == 100)

    # Satu slice dikorbankan: agregat naik, transisi tetap blokir.
    sacrificed = plan_transition(
        _payload(_records(delta=0.05, degrade="keamanan")),
        "provided_records")
    check("slice inferior memblokir walau agregat naik",
          sacrificed["decision"] == "TRANSISI_DIBLOKIR"
          and any("keamanan" in b for b in sacrificed["blockers"]),
          sacrificed["blockers"])
    # Abstain di luar SLA +-3pp memblokir; tepi tepat 3pp lolos
    # gerbang abstain (target 0.10, laju dipaksa tepat 0.13).
    edge_records = _records(n=100)
    for i, rec in enumerate(edge_records):
        rec["abstain_new"] = i < 13
    edge = plan_transition(_payload(edge_records),
                           "provided_records")
    check("abstain tepat +3pp lolos SLA",
          edge["abstain_sla_ok"] is True, edge["abstain_rate_new"])
    over_records = _records(n=100)
    for i, rec in enumerate(over_records):
        rec["abstain_new"] = i < 14
    over = plan_transition(_payload(over_records),
                           "provided_records")
    check("abstain +4pp memblokir",
          over["abstain_sla_ok"] is False
          and over["decision"] == "TRANSISI_DIBLOKIR")
    # Bank terlalu kecil memblokir.
    small = plan_transition(_payload(_records(n=20)),
                            "provided_records")
    check("anchor kecil memblokir",
          small["decision"] == "TRANSISI_DIBLOKIR"
          and any("anchor_bank" in b for b in small["blockers"]),
          small["blockers"])
    # Slice tipis = tidak cukup data, bukan lolos.
    thin = _records(n=120)
    for rec in thin:
        if rec["slice"] == "dokumen":
            rec["slice"] = "kode"
    thin[0]["slice"] = "dokumen"
    thin_report = plan_transition(_payload(thin), "provided_records")
    check("slice tipis memblokir",
          thin_report["decision"] == "TRANSISI_DIBLOKIR"
          and any("tidak_cukup_data" in b
                  for b in thin_report["blockers"]),
          thin_report["blockers"])

    # Tepi persis -margin non-inferior (epsilon float 1e-9).
    edge_margin = _records(n=100)
    for rec in edge_margin:
        rec["quality_new"] = 0.78  # diff -0.02 persis
    rep_edge = plan_transition(_payload(edge_margin),
                               "provided_records")
    check("diff tepat -margin non-inferior",
          all(s["verdict"] == "NON_INFERIOR"
              for s in rep_edge["slices"]), rep_edge["slices"])
    # Reset telanjang / p1<=p0 ditolak kelas masukan.
    rejects("reset tanpa oleh ditolak",
            lambda: cusum_reset(0.02, 0.10, "", "alasan"))
    rejects("reset tanpa alasan ditolak",
            lambda: cusum_reset(0.02, 0.10, "saya", "  "))
    rejects("p1<=p0 ditolak",
            lambda: cusum_reset(0.10, 0.02, "saya", "alasan"))

    # Ramp: gagal di 50 -> rollback ke 10, tahap 100 tak dinilai.
    ramp = run_ramp([
        {"pct": 10, "escape_rate": 0.01, "abstain_rate": 0.10,
         "cusum_alarm": False},
        {"pct": 50, "escape_rate": 0.05, "abstain_rate": 0.10,
         "cusum_alarm": False},
        {"pct": 100, "escape_rate": 0.0, "abstain_rate": 0.10,
         "cusum_alarm": False}], 0.10)
    check("ramp rollback ke 10",
          ramp["decision"] == "ROLLED_BACK"
          and ramp["final_pct"] == 10
          and len(ramp["stages"]) == 2, ramp)
    ramp0 = run_ramp([
        {"pct": 10, "escape_rate": 0.01, "abstain_rate": 0.10,
         "cusum_alarm": True},
        {"pct": 50, "escape_rate": 0.0, "abstain_rate": 0.10,
         "cusum_alarm": False},
        {"pct": 100, "escape_rate": 0.0, "abstain_rate": 0.10,
         "cusum_alarm": False}], 0.10)
    check("alarm CUSUM tahap 10 rollback ke 0",
          ramp0["final_pct"] == 0, ramp0)
    rejects("ramp lompat tahap ditolak", lambda: run_ramp([
        {"pct": 50, "escape_rate": 0.0, "abstain_rate": 0.10,
         "cusum_alarm": False}] * 3, 0.10))
    # Bucket ramp monoton: 10 subset 50 subset 100.
    ids = [hashlib.sha256(str(i).encode()).hexdigest()
           for i in range(500)]
    check("bucket ramp monoton",
          all(not in_ramp(h, 10) or in_ramp(h, 50) for h in ids)
          and all(in_ramp(h, 100) for h in ids)
          and not any(in_ramp(h, 0) for h in ids))

    # Validasi rekaman: duplikat, NaN, bool sebagai angka, slice
    # asing, field ekstra — semua ditolak.
    dup = _records(n=40)
    dup[1]["anchor_id_hash"] = dup[0]["anchor_id_hash"]
    rejects("anchor duplikat ditolak",
            lambda: validate_records(dup))
    nan_rec = _records(n=40)
    nan_rec[0]["quality_new"] = float("nan")
    rejects("kualitas NaN ditolak",
            lambda: validate_records(nan_rec))
    bool_rec = _records(n=40)
    bool_rec[0]["nonconformity"] = True
    rejects("nonconformity bool ditolak",
            lambda: validate_records(bool_rec))
    rejects("epoch sama ditolak",
            lambda: plan_transition(
                _payload(_records(), new_epoch="epoch-lama"),
                "provided_records"))
    rejects("payload field ekstra ditolak",
            lambda: plan_transition(
                dict(_payload(_records()), catatan="bebas"),
                "provided_records"))

    # Simulasi berlabel sintetis + deterministik + gerbang hidup.
    sim1 = simulate(seed=42)
    sim2 = simulate(seed=42)
    check("simulasi berlabel sintetis",
          sim1["synthetic"] is True
          and sim1["data_kind"] == "synthetic_simulation"
          and "SINTETIS" in sim1["label"])
    check("simulasi deterministik", sim1 == sim2)
    sim_bad = simulate(seed=42, degrade_slice="keamanan")
    check("simulasi slice rusak terblokir",
          sim_bad["decision"] == "TRANSISI_DIBLOKIR",
          sim_bad["blockers"])
    # Cap margin: 0,5 tidak boleh meloloskan slice -0,15;
    # tepi 0,05 sah sebagai masukan (slice tetap inferior).
    rejects("margin 0,5 ditolak cap",
            lambda: plan_transition(
                _payload(_records(delta=0.05, degrade="keamanan"),
                         margin=0.5), "provided_records"))
    rejects("margin di atas cap ditolak slice_bridge",
            lambda: slice_bridge(_records(), margin=0.050001))
    rep_cap = plan_transition(
        _payload(_records(delta=0.05, degrade="keamanan"),
                 margin=MAX_MARGIN), "provided_records")
    check("margin tepat cap: slice -0,15 tetap memblokir",
          rep_cap["decision"] == "TRANSISI_DIBLOKIR"
          and rep_cap["margin"] == MAX_MARGIN, rep_cap["blockers"])
    # Label sintetis tidak bisa dicuci lewat provided_records:
    # penanda anchor, label epoch, dan oleh/alasan simulasi.
    washed = _records()
    for rec in washed:
        rec["anchor_id_hash"] = (SYNTHETIC_ANCHOR_PREFIX
                                 + rec["anchor_id_hash"]
                                 [len(SYNTHETIC_ANCHOR_PREFIX):])
    rejects("anchor sintetis dicuci ditolak",
            lambda: plan_transition(_payload(washed),
                                    "provided_records"))
    rejects("epoch sintetis dicuci ditolak",
            lambda: plan_transition(
                _payload(_records(),
                         old_epoch="epoch-sintetis-lama",
                         new_epoch="epoch-sintetis-baru"),
                "provided_records"))
    rejects("cusum simulasi dicuci ditolak",
            lambda: plan_transition(
                _payload(_records(), cusum={
                    "p0": 0.02, "p1": 0.10, "oleh": "simulasi",
                    "alasan": "simulasi sintetis runbook epoch"}),
                "provided_records"))
    # End-to-end: payload asli simulate() yang dicuci ke
    # provided_records ditolak, juga sesudah label epoch/cusum
    # diganti (penanda anchor yang menangkap).
    captured = {}
    real_plan = globals()["plan_transition"]

    def capture(payload, data_kind):
        captured["payload"] = payload
        return real_plan(payload, data_kind)

    globals()["plan_transition"] = capture
    try:
        simulate(seed=42)
    finally:
        globals()["plan_transition"] = real_plan
    sim_payload = captured["payload"]
    check("anchor simulate berpenanda sintetis",
          all(r["anchor_id_hash"].startswith(
              SYNTHETIC_ANCHOR_PREFIX)
              for r in sim_payload["records"]))
    rejects("payload simulate dicuci utuh ditolak",
            lambda: plan_transition(sim_payload,
                                    "provided_records"))
    relabeled = dict(sim_payload, old_epoch="epoch-lama",
                     new_epoch="epoch-baru",
                     cusum={"p0": 0.02, "p1": 0.10,
                            "oleh": "penguji",
                            "alasan": "transisi terencana"})
    rejects("payload simulate diganti label tetap ditolak",
            lambda: plan_transition(relabeled,
                                    "provided_records"))
    # degrade_slice typo / di luar bank sintetis: ditolak enum.
    for bad_slice in ("keamanann", "lain", "KEAMANAN", 123, ""):
        rejects(f"degrade_slice {bad_slice!r} ditolak",
                lambda b=bad_slice: simulate(degrade_slice=b))
    # Integer raksasa di semua field angka: EpochError rapi.
    huge = 10 ** 400
    huge_rec = _records()
    huge_rec[0]["quality_new"] = huge
    for name, fn in (
            ("margin raksasa", lambda: plan_transition(
                _payload(_records(), margin=huge),
                "provided_records")),
            ("alpha raksasa", lambda: plan_transition(
                _payload(_records(), alpha=huge),
                "provided_records")),
            ("kualitas raksasa", lambda: validate_records(huge_rec)),
            ("seed raksasa", lambda: plan_transition(
                _payload(_records(), seed=huge),
                "provided_records")),
            ("bootstrap B raksasa",
             lambda: paired_bootstrap_ci([0.01] * 20, 1, b=huge)),
            ("abstain_shift raksasa",
             lambda: simulate(abstain_shift=huge)),
            ("cusum p0 raksasa",
             lambda: cusum_reset(huge, 0.1, "saya", "alasan"))):
        rejects(name + " ditolak rapi", fn)
    # Seed tepi: MAX_SEED_ABS sah di semua pintu (simulate,
    # slice_bridge, plan) — turunan per-slice tidak boleh
    # melewati cap; satu di atas cap ditolak di semua pintu.
    check("simulate seed tepat cap tidak meledak",
          simulate(seed=MAX_SEED_ABS)["synthetic"] is True)
    check("simulate seed tepat -cap tidak meledak",
          simulate(seed=-MAX_SEED_ABS)["synthetic"] is True)
    check("slice_bridge seed tepat cap sah",
          all(v["verdict"] == "NON_INFERIOR" for v in
              slice_bridge(_records(), seed=MAX_SEED_ABS)))
    check("plan seed tepat cap sah",
          plan_transition(_payload(_records(), seed=MAX_SEED_ABS),
                          "provided_records")["decision"]
          == "TRANSISI_DIIZINKAN")
    rejects("seed cap+1 ditolak simulate",
            lambda: simulate(seed=MAX_SEED_ABS + 1))
    rejects("seed -cap-1 ditolak simulate",
            lambda: simulate(seed=-MAX_SEED_ABS - 1))
    rejects("seed cap+1 ditolak slice_bridge",
            lambda: slice_bridge(_records(),
                                 seed=MAX_SEED_ABS + 1))
    # pct ramp wajib int persis: 10.0/"10"/True bukan tahap sah
    # walau == 10 (JSON 10.0 adalah tipe rusak, bukan tahap 10).
    def _stages(pct10):
        return [{"pct": pct10, "escape_rate": 0.0,
                 "abstain_rate": 0.10, "cusum_alarm": False},
                {"pct": 50, "escape_rate": 0.0,
                 "abstain_rate": 0.10, "cusum_alarm": False},
                {"pct": 100, "escape_rate": 0.0,
                 "abstain_rate": 0.10, "cusum_alarm": False}]

    for bad_pct in (10.0, "10", True, None):
        rejects(f"run_ramp pct {bad_pct!r} ditolak",
                lambda b=bad_pct: run_ramp(_stages(b), 0.10))
    for bad_pct in (10.0, "10", True):
        rejects(f"in_ramp pct {bad_pct!r} ditolak",
                lambda b=bad_pct: in_ramp("a" * 64, b))
    # CLI: payload margin raksasa / sintetis -> exit 2, bukan
    # traceback OverflowError.
    import tempfile
    for name, payload in (
            ("CLI margin raksasa exit 2",
             _payload(_records(), margin=huge)),
            ("CLI sintetis dicuci exit 2", _payload(washed))):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".json", delete=False) as fh:
            json.dump(payload, fh)
            tmp_name = fh.name
        try:
            check(name, main(["run", "--input", tmp_name]) == 2)
        finally:
            Path(tmp_name).unlink(missing_ok=True)
    print(f"self-test: OK (recalibration_epoch: {len(checks)} "
          "pemeriksaan — conformal, SLA abstain +-3pp, Pareto "
          "slice bootstrap, reset CUSUM, ramp rollback, "
          "simulasi sintetis berlabel)")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Runbook transisi epoch: conformal + abstain "
                    "SLA + jembatan Pareto + reset CUSUM + ramp.")
    parser.add_argument("--self-test", action="store_true",
                        help="jalankan self-test")
    sub = parser.add_subparsers(dest="command")
    sim = sub.add_parser("simulate",
                         help="simulasi data sintetis berlabel")
    sim.add_argument("--seed", type=int, default=42)
    run = sub.add_parser("run", help="runbook atas berkas JSON")
    run.add_argument("--input", required=True)
    args = parser.parse_args(argv)
    if args.self_test and args.command is not None:
        print("galat: --self-test tidak boleh digabung sub-perintah",
              file=sys.stderr)
        return 2
    if args.self_test:
        return self_test()
    try:
        if args.command == "simulate":
            report = simulate(seed=args.seed)
        elif args.command == "run":
            try:
                text = Path(args.input).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                print(f"galat: tidak bisa membaca {args.input}: "
                      f"{exc}", file=sys.stderr)
                return 1

            def no_duplicates(pairs):
                obj = {}
                for k, v in pairs:
                    if k in obj:
                        raise EpochError(
                            f"kunci JSON duplikat {k!r}")
                    obj[k] = v
                return obj

            def no_constant(name):
                raise EpochError(
                    f"konstanta JSON terlarang {name}")

            try:
                payload = json.loads(
                    text, object_pairs_hook=no_duplicates,
                    parse_constant=no_constant)
            except EpochError:
                raise
            except (ValueError, RecursionError):
                raise EpochError("berkas masukan bukan JSON sah")
            report = plan_transition(payload, "provided_records")
        else:
            parser.print_usage(sys.stderr)
            return 2
    except EpochError as exc:
        print(json.dumps({"ok": False, "error": str(exc)},
                         sort_keys=True))
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["decision"] == "TRANSISI_DIIZINKAN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
