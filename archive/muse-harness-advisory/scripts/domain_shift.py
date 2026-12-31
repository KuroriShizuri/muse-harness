#!/usr/bin/env python3
"""Gate pergeseran domain per-slice + OOD, stdlib only.

Three section, its all komputasi local on input that given;
module this not call judge and not store state:

(a) Strata: record labeled diiris according to three dimension --
    `language`, size bundle (`bundle_tokens` -> bucket
    small < 4000, medium 4000..15999, large >= 16000; threshold
    heuristic internal), and `root` (root packet/module origin).
    Per slice: n, TP/FP/FN/TN (class positive = defect/blocker),
    precision, recall, F1, rate false-blocker FP/(FP+TN), and
    interval Wilson 95% for F1 with trials effective
    delta-method: variance F1 from gradien multinomial on
    (TP,FP,FN,TN), then m_eff = F1(1-F1)/Var and Wilson on
    (F1*m_eff, m_eff). Pseudo-count old (successful 2TP, experiment
    2TP+FP+FN) UNDERCOVER measured: coverage two side 0,918-0,946
    and P(lower<=F1) serendah 0,965 (nominal 0,975) at grid
    simulation prevalence/sens/spec/n (20.000 repetition/sel, seed
    Random(20261213 ^ n ^ ...)) -- become claim "limit below
    konservatif" for pseudo-count Wrong in regime that. Version
    delta-effective: coverage 0,944-0,964 and P(lower<=F1)
    0,976-1,000 at grid that same except sel extreme
    prevalence 0.02/sens 0.99/spec 0,999 n<=100 (coverage
    0,908-0,924, miss only side on; lower remain 1,000).
    In limit F1=0/1 (variance delta zero) fallback pseudo-count
    Wilson so that slice perfect remain is punished n small.
    Regime sel extreme prevalence low / expected-TP small
    (measured prev 0.02/sens 0.99/spec 0,999 n<=100, expected
    TP<=2: coverage 0,908-0,924) NOT decision-grade: slice/
    sel with denominator positive observed TP+FN < 20 dilabeli
    f1_ci_regime=small_positive_count and gate-nya
    INSUFFICIENT_DATA (not yet_enough_data) although limit below
    nominal pass 0.80 -- number CI remain reported with
    label its regime, not as CI 95% terkalibrasi.
    Denominator coverage grid conditional at n slice/sel remain
    (positive ~ Binomial(n, prevalence), expected TP =
    n*prevalence*sensitivitas; denominator F1 2TP+FP+FN random,
    denominator false-blocker FP+TN conditional at negative
    observed).
    Shrinkage EB below remain pseudo-count (not interval).
    Limit false-blocker (proportion binomial sungguhan FP/(FP+TN))
    using Clopper-Pearson exact two side 95%, not Wilson:
    Wilson undercover measured exact in near threshold gate --
    P(lower > 0.05 | p=0.05) = 0,061 at n=30 and ~0.03 at
    n>=74 (nominal one side 0,025), become verdict proven-bad
    Wilson too often in limit; coverage two side Wilson
    z=1.96 terburuk 0.85 at grid p (n=30, p~0,005). CP
    menjamin error one side <= 0,025 for all p/n according to
    construction; field Wilson old remain reported for
    pembanding, gate using CP.

(b) Shrinkage hierarchical beta-binomial empirical-Bayes for
    slice sparse: inside each dimension, prior Beta(alpha, beta)
    diestimasi method-of-moments from slice-slice dimension that
    (flat-flat combined mu; variance between-slice is reduced variance
    sampling flat-flat; kappa = alpha+beta diklamp 2..200).
    Estimate shrinking slice = (successful + alpha)/(experiment + kappa)
    with successful/experiment pseudo-count F1 that same. Slice small
    ditarik to flat-flat dimension; slice large almost not change.
    Shrinkage NOT used for pass gate -- gate using
    limit below F1 delta-effective raw, so that slice sparse
    that bad
    not is hidden prior. Value shrinking only for read
    slice sparse without over-reaksi at 0/2 or 2/2.

(c) Gate slice terburuk + OOD:
    - Worst-slice: slice n >= 30 is judged full; pass if ALL
      slice that is judged have F1 delta-lower >= 0.80, denominator
      positive TP+FN >= 20, And limit
      On Clopper-Pearson exact false-blocker <= 0.05 (not rate point: rate
      point 0.023 from 5/215 still consistent with rate true
      > 0.05, limit its on 0.053). Status not-pass is distinguished:
      FAIL only if exists slice PROVEN bad (limit side
      sebaliknya also pass threshold: F1 delta-upper < 0.80 or
      false-blocker CP-lower > 0.05); slice that its point
      pass but its limit not yet prove (or metric not
      measured: without case positive/clean) is
      INSUFFICIENT_DATA "not yet enough data", not verdict judge
      bad. Threshold kebijakan 0.80/0.05 not change. Gate old
      memvonis FAIL judge homogen bagus at almost all n
      realistis (limit on CP false-blocker <= 0.05 impossible
      is proven at n small), become label non-PASS is distinguished.
      Besides slice marginal, sel interaksi language x root
      is judged with threshold that same: one sel bad can
      terdilusi in second marginalnya (simulation calibration:
      8 sel, one sel bad sens 0.70/spec 0.94 and 7 sel
      sens 0.95/spec 0.99, prevalence 0.5, 200 repetition, seed
      Random(20261213 ^ crc32("probe-cellsize-sel "
      "bad_fine-1200")): PASS false marginal 70,5% at
      n_sel=1200, candidate gate sel 0/200), and n that more
      large locking dilusi that, not its repairing.
      Trade-off multiplisitasnya stated as is: PASS
      mensyaratkan ALL sel pass limit delta/CP, become makin
      many sel, makin large chance one sel homogen bagus
      fail prove threshold because noise -- PASS-rate
      stokastik homogen fall without exists sel that sungguh
      bad (simulation that same, 8 sel homogen sens
      0.85/spec 0.98/prevalence 0.5: PASS 0.5% / 33% / 88,5%
      at n_sel 400 / 800 / 1200, 200 repetition, seed
      "probe-cellsize-homogen bagus-<n_sel>", F1
      delta-effective + CP exact; homogen sens 0.95/spec 0.99:
      42,5% / 99,5% / 100%). That cost that
      disengaja from gate sel terburuk without correction
      multiplisitas: failure homogennya berwujud
      INSUFFICIENT_DATA (kumpulkan data sel more many),
      not FAIL proven bad, and raise n_sel -- not
      melonggarkan threshold -- that memulihkan PASS-rate.
      Completeness coverage fail-closed: slice
      marginal or sel language x root that HADIR (present)
      in record with n < 30 block
      PASS become INSUFFICIENT_DATA -- including language n=29
      all TN that F1-nya not measured (zero evidence positive not
      evidence pass; 20 language like that also first remain PASS)
      and slice small observed good. Exception verdict:
      slice/sel n < 30 that its limit PROVEN bad (F1
      delta/pseudo-upper < 0.80 With denominator positive
      TP+FN >= 20, or false-blocker CP-lower > 0.05 exact
      at n how many also; e.g.. sel n=29 all FN upper ~0.12)
      is FAIL and registered in failing/proven_bad, not
      sekadar INSUFFICIENT_DATA not registered in list
      fail -- n small detain verdict pass, not detain
      verdict bad that already is proven its limit. Requirement
      denominator positive at component F1 must: in regime
      small_positive_count upper CI F1 undercover side on
      (verdict proven-bad false measured 8.2-14,4% at
      grid prevalence low, nominal 2.5%), become upper
      < 0.80 in there is not yet-enough-data, not evidence. Slice small observed
      bad remain also registered in small_bad_slices. Slice
      that not present at all cannot is judged module this
      and stated in coverage_scope, not is considered safe.
      If no slice n >= 30, its result INSUFFICIENT_DATA
      (not pass). Metric mikro keseluruhan reported but
      cannot menutupi slice/sel fail, bad, or not yet
      complete.
    - OOD: vector feature numerik reference and candidate given
      caller (without embedding external; feature any that
      caller pilih, its scale responsibility caller). Two
      requirement pass, its second after standardisasi per dimension
      by simpangan baku reference (std 0 -> scale 1):
      (i) distance Euclidean to centroid reference <= persentil-95
      distance reference (nearest-rank); (ii) DUKUNGAN TETANGGA
      TERDEKAT: distance candidate to vector reference terdekat
      <= persentil-95 distance leave-one-out neighbor-terdekat
      reference. Requirement (ii) closing kekosongan between-cluster:
      candidate in point middle two cluster far pass centroid
      (distance ~0) even though no reference in its near.
      Reference for neighbor limited subsample deterministic
      stride max 2000 vector (stated in output); pencarian
      neighbor exact via kd-tree on subsample that. Candidate
      fail requirement which also -> ABSTAIN_HUMAN_TRIAGE. Reference
      < 20 vector -> HUMAN_TRIAGE (fail-closed).
      Note honest: threshold p95 mark ~5% reference that itself
      as OOD according to construction, and requirement neighbor
      adding abstain candidate valid from distribusi same;
      this gate triase, not detektor OOD terkalibrasi.

Threshold 0.80 / 0.05 / n>=30 / bucket size / p95 is heuristic
internal, not standar literatur (detail references/domain-shift.md).

Usage:
  python3 domain_shift.py evaluate --input eval.json
  python3 domain_shift.py --self-test

Input JSON:
  {"records": [{"language": str, "bundle_tokens": int, "root": str,
                "y_true": 0|1, "y_pred": 0|1}, ...],
   "reference_vectors": [[float, ...], ...],   (optional)
   "candidate_vectors": [[float, ...], ...]}   (optional, berpasangan
                                                with reference)
Input broken = exit 2 message clean. Gate fail NOT error: exit 0.
"""
import argparse
import json
import math
import sys

SCHEMA = "domain-shift/1"
MAX_RECORDS = 200000
MAX_VECTORS = 50000
MAX_DIM = 128
MAX_STR = 200
WORST_SLICE_MIN_N = 30
# Denominator positive minimum decision-grade for CI F1:
# below this regime expected-TP small undercover measured
# (see docstring module) -- label regime + gate insufficient.
F1_MIN_POSITIVE_COUNT = 20
F1_LOWER_MIN = 0.80
FALSE_BLOCKER_MAX = 0.05
OOD_MIN_REFERENCE = 20
OOD_PERCENTILE = 0.95
KAPPA_MIN = 2.0
KAPPA_MAX = 200.0
OOD_NN_MAX_REFERENCE = 2000
Z95 = 1.959963984540054


class InputError(ValueError):
    pass


def _is(v, cls):
    return type(v) is cls


def bundle_bucket(tokens):
    if tokens < 4000:
        return "small"
    if tokens < 16000:
        return "medium"
    return "large"


def _count_pair(successes, trials, where):
    for v, name in ((successes, "successes"), (trials, "trials")):
        if not (_is(v, int) or _is(v, float)) \
                or not math.isfinite(float(v)) or float(v) < 0.0:
            raise InputError(
                f"{where}: {name} must number until >= 0, "
                f"not {v!r}")
    if float(successes) > float(trials):
        raise InputError(
            f"{where}: successes ({successes!r}) > trials "
            f"({trials!r})")
    return float(successes), float(trials)


def _z_value(z, where):
    if not (_is(z, int) or _is(z, float)) \
            or not math.isfinite(float(z)) or float(z) <= 0.0:
        raise InputError(f"{where}: z must number until > 0")
    return float(z)


def wilson_lower(successes, trials, z=Z95):
    successes, trials = _count_pair(successes, trials,
                                    "wilson_lower")
    z = _z_value(z, "wilson_lower")
    if trials <= 0 or successes <= 0:
        return 0.0
    p = successes / trials
    denom = 1.0 + z * z / trials
    centre = (p + z * z / (2.0 * trials)) / denom
    half = (z * math.sqrt(p * (1.0 - p) / trials
                          + z * z / (4.0 * trials * trials)) / denom)
    return max(0.0, centre - half)


def wilson_upper(successes, trials, z=Z95):
    successes, trials = _count_pair(successes, trials,
                                    "wilson_upper")
    z = _z_value(z, "wilson_upper")
    if trials <= 0 or successes >= trials:
        # Limit exact: rumus float giving 0,9999999999999999
        # for successes==trials at many trials, that
        # readable CI not load F1 true 1.0.
        return 1.0
    p = successes / trials
    denom = 1.0 + z * z / trials
    centre = (p + z * z / (2.0 * trials)) / denom
    half = (z * math.sqrt(p * (1.0 - p) / trials
                          + z * z / (4.0 * trials * trials)) / denom)
    return min(1.0, centre + half)


def _betacf(a, b, x):
    """Fraction continue incomplete beta (Lentz), stdlib only."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, 301):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-14:
            break
    return h


def _betainc(a, b, x):
    """Regularized incomplete beta I_x(a,b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a)
                  - math.lgamma(b) + a * math.log(x)
                  + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _beta_ppf(q, a, b):
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if _betainc(a, b, mid) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def _alpha_value(alpha, where):
    if not (_is(alpha, int) or _is(alpha, float)) \
            or not math.isfinite(float(alpha)) \
            or not (0.0 < float(alpha) < 1.0):
        raise InputError(f"{where}: alpha must in (0.1)")
    return float(alpha)


def cp_lower(successes, trials, alpha=0.025):
    """Limit below Clopper-Pearson (one side level 1-alpha)."""
    successes, trials = _count_pair(successes, trials, "cp_lower")
    alpha = _alpha_value(alpha, "cp_lower")
    if trials <= 0 or successes <= 0:
        return 0.0
    return _beta_ppf(alpha, successes, trials - successes + 1)


def cp_upper(successes, trials, alpha=0.025):
    """Limit on Clopper-Pearson (one side level 1-alpha)."""
    successes, trials = _count_pair(successes, trials, "cp_upper")
    alpha = _alpha_value(alpha, "cp_upper")
    if trials <= 0 or successes >= trials:
        return 1.0
    return _beta_ppf(1.0 - alpha, successes + 1,
                     trials - successes)


def f1_ci95(tp, fp, fn, tn):
    """(lower, upper) Wilson trials-effective delta-method for F1.

    F1 = 2a/(2a+b+c) on proportion multinomial a=TP/n etc..
    Gradien: dF/da = 2(b+c)/D^2, dF/db = dF/dc = -2a/D^2,
    dF/d(TN) = 0, D = 2a+b+c. Var delta = (sum p_i g_i^2 -
    (sum p_i g_i)^2)/n. m_eff = F1(1-F1)/Var menyamakan variance
    binomial Wilson with variance delta that. F1 in limit 0/1
    or Var<=0: fallback pseudo-count (2TP, 2TP+FP+FN).
    Return (None, None) if F1 not terdefinisi. Input
    not valid (negative/NaN/inf/not number) = InputError
    (ValueError), not crash arithmetic senyap.
    """
    for v, name in ((tp, "tp"), (fp, "fp"), (fn, "fn"),
                    (tn, "tn")):
        if not (_is(v, int) or _is(v, float)) \
                or not math.isfinite(float(v)) \
                or float(v) < 0.0:
            raise InputError(
                f"f1_ci95: {name} must number until >= 0, "
                f"not {v!r}")
    tp, fp, fn, tn = float(tp), float(fp), float(fn), float(tn)
    pseudo_s = 2 * tp
    pseudo_m = 2 * tp + fp + fn
    if pseudo_m == 0:
        return None, None
    f1 = pseudo_s / pseudo_m
    n = tp + fp + fn + tn
    if f1 <= 0.0 or f1 >= 1.0 or n <= 0:
        return (wilson_lower(pseudo_s, pseudo_m),
                wilson_upper(pseudo_s, pseudo_m))
    a, b, c = tp / n, fp / n, fn / n
    d = 2.0 * a + b + c
    ga = 2.0 * (b + c) / (d * d)
    gb = -2.0 * a / (d * d)
    var = (a * ga * ga + (b + c) * gb * gb
           - (a * ga + (b + c) * gb) ** 2) / n
    if var <= 0.0:
        return (wilson_lower(pseudo_s, pseudo_m),
                wilson_upper(pseudo_s, pseudo_m))
    m_eff = f1 * (1.0 - f1) / var
    return (wilson_lower(f1 * m_eff, m_eff),
            wilson_upper(f1 * m_eff, m_eff))


def _slice_stats(records):
    tp = sum(1 for r in records if r["y_true"] == 1 and r["y_pred"] == 1)
    fp = sum(1 for r in records if r["y_true"] == 0 and r["y_pred"] == 1)
    fn = sum(1 for r in records if r["y_true"] == 1 and r["y_pred"] == 0)
    tn = sum(1 for r in records if r["y_true"] == 0 and r["y_pred"] == 0)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    pseudo_s = 2 * tp
    pseudo_m = 2 * tp + fp + fn
    f1 = pseudo_s / pseudo_m if pseudo_m else None
    f1_lo, f1_hi = f1_ci95(tp, fp, fn, tn)
    fb_denom = fp + tn
    positive_count = tp + fn
    small_positive = positive_count < F1_MIN_POSITIVE_COUNT
    return {
        "n": len(records), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "positive_count": positive_count,
        "negative_count": fp + tn,
        "f1_denominator": pseudo_m,
        "false_blocker_denominator": fb_denom,
        "f1_ci_regime": ("small_positive_count"
                         if small_positive else "standard"),
        "f1_ci_decision_grade": not small_positive,
        "f1_min_positive_count": F1_MIN_POSITIVE_COUNT,
        "precision": precision, "recall": recall, "f1": f1,
        "f1_wilson_lower95": f1_lo,
        "f1_wilson_upper95": f1_hi,
        "false_blocker_rate": (fp / fb_denom if fb_denom else None),
        "false_blocker_wilson_upper95": (
            wilson_upper(fp, fb_denom) if fb_denom else None),
        "false_blocker_wilson_lower95": (
            wilson_lower(fp, fb_denom) if fb_denom else None),
        "false_blocker_cp_upper95": (
            cp_upper(fp, fb_denom) if fb_denom else None),
        "false_blocker_cp_lower95": (
            cp_lower(fp, fb_denom) if fb_denom else None),
        "_pseudo_s": pseudo_s, "_pseudo_m": pseudo_m,
    }


def _eb_prior(slices):
    """Prior Beta(alpha,beta) method-of-moments from list slice.

    Slice without pseudo-trial (all TN: F1 not terdefinisi) not
    follow mengestimasi prior. Return (alpha, beta, mu, kappa)
    or None if no slice that can used.
    """
    usable = [s for s in slices if s["_pseudo_m"] > 0]
    if not usable:
        return None
    total_s = sum(s["_pseudo_s"] for s in usable)
    total_m = sum(s["_pseudo_m"] for s in usable)
    mu = total_s / total_m
    mu = min(max(mu, 1e-6), 1.0 - 1e-6)
    if len(usable) == 1:
        kappa = KAPPA_MIN
    else:
        # Variance between-slice terbobot experiment, is reduced variance
        # sampling binomial flat-flat at mu.
        wvar = (sum(s["_pseudo_m"]
                    * (s["_pseudo_s"] / s["_pseudo_m"] - mu) ** 2
                    for s in usable) / total_m)
        sampling = mu * (1.0 - mu) * len(usable) / total_m
        between = wvar - sampling
        if between <= 1e-12:
            kappa = KAPPA_MAX
        else:
            kappa = mu * (1.0 - mu) / between - 1.0
            kappa = min(max(kappa, KAPPA_MIN), KAPPA_MAX)
    return mu * kappa, (1.0 - mu) * kappa, mu, kappa


def _validate_records(records):
    if not _is(records, list) or not records:
        raise InputError("records must list not empty")
    if len(records) > MAX_RECORDS:
        raise InputError(f"records exceed cap {MAX_RECORDS}")
    out = []
    for i, r in enumerate(records):
        if not _is(r, dict):
            raise InputError(f"records[{i}] must object")
        for k in r:
            if k not in ("language", "bundle_tokens", "root",
                         "y_true", "y_pred"):
                raise InputError(f"records[{i}]: key not known {k!r}")
        for k in ("language", "bundle_tokens", "root", "y_true", "y_pred"):
            if k not in r:
                raise InputError(f"records[{i}]: key must missing {k!r}")
        for k in ("language", "root"):
            if not _is(r[k], str) or not r[k] or len(r[k]) > MAX_STR:
                raise InputError(
                    f"records[{i}].{k} must string 1..{MAX_STR} char")
            try:
                r[k].encode("utf-8")
            except UnicodeEncodeError:
                raise InputError(
                    f"records[{i}].{k} contains surrogate Unicode") \
                    from None
        if not _is(r["bundle_tokens"], int) \
                or not (0 <= r["bundle_tokens"] <= 10 ** 9):
            raise InputError(f"records[{i}].bundle_tokens must int "
                             "0..10^9")
        for k in ("y_true", "y_pred"):
            if not _is(r[k], int) or r[k] not in (0, 1):
                raise InputError(f"records[{i}].{k} must int 0 or 1")
        out.append({"language": r["language"], "root": r["root"],
                    "bundle_tokens": r["bundle_tokens"],
                    "y_true": r["y_true"], "y_pred": r["y_pred"]})
    return out


def _validate_vectors(vectors, name):
    if not _is(vectors, list) or len(vectors) > MAX_VECTORS:
        raise InputError(f"{name} must list <= {MAX_VECTORS} vector")
    out = []
    dim = None
    for i, v in enumerate(vectors):
        if not _is(v, list) or not v or len(v) > MAX_DIM:
            raise InputError(f"{name}[{i}] must list 1..{MAX_DIM} number")
        if dim is None:
            dim = len(v)
        elif len(v) != dim:
            raise InputError(f"{name}[{i}] dimension different from vector first")
        row = []
        for x in v:
            if not (_is(x, int) or _is(x, float)) \
                    or (_is(x, int) and abs(x) > 10 ** 12) \
                    or not math.isfinite(float(x)) or abs(float(x)) > 1e12:
                raise InputError(f"{name}[{i}] contains number not until/"
                                 "too large/not number")
            row.append(float(x))
        out.append(row)
    return out


def _kd_build(points):
    """Kd-tree seimbang (median split, sumbu bergilir per depth).

    points: list (vector_terstandardisasi tuple, index). Node:
    (vector, index, sumbu, kiri, kanan). Pencarian neighbor
    terdekat exact; sumbu bergilir enough for correctness pruning,
    choice sumbu only soal speed.
    """
    def build(items, depth):
        if not items:
            return None
        axis = depth % len(items[0][0])
        items = sorted(items, key=lambda it: it[0][axis])
        mid = len(items) // 2
        vec, idx = items[mid]
        return (vec, idx, axis,
                build(items[:mid], depth + 1),
                build(items[mid + 1:], depth + 1))
    return build(list(points), 0)


def _kd_nearest_sq(node, query, exclude_idx=None):
    """Distance kuadrat to neighbor terdekat (exact), inf if empty."""
    best = [float("inf")]

    def visit(nd):
        if nd is None:
            return
        vec, idx, axis, left, right = nd
        if idx != exclude_idx:
            d2 = sum((a - b) ** 2 for a, b in zip(vec, query))
            if d2 < best[0]:
                best[0] = d2
        diff = query[axis] - vec[axis]
        near, far = (left, right) if diff <= 0 else (right, left)
        visit(near)
        if diff * diff < best[0]:
            visit(far)
    visit(node)
    return best[0]


def ood_gate(reference, candidates):
    """Gate OOD centroid p95 + dukungan neighbor terdekat p95."""
    if not reference:
        return {"status": "HUMAN_TRIAGE", "reason": "reference empty",
                "threshold_p95": None, "nn_threshold_p95": None,
                "candidates": []}
    if not candidates:
        return {"status": "HUMAN_TRIAGE",
                "reason": "no candidate that is judged",
                "threshold_p95": None, "nn_threshold_p95": None,
                "candidates": []}
    dim = len(reference[0])
    for v in candidates:
        if len(v) != dim:
            raise InputError("dimension candidate different from reference")
    n = len(reference)
    centroid = [sum(v[j] for v in reference) / n for j in range(dim)]
    scale = []
    for j in range(dim):
        var = sum((v[j] - centroid[j]) ** 2 for v in reference) / n
        std = math.sqrt(var)
        scale.append(std if std > 0 else 1.0)

    def standardize(v):
        return tuple((v[j] - centroid[j]) / scale[j]
                     for j in range(dim))

    ref_z = [standardize(v) for v in reference]

    def dist_z(z):
        return math.sqrt(sum(x * x for x in z))

    ref_d = sorted(dist_z(z) for z in ref_z)
    rank = max(1, math.ceil(OOD_PERCENTILE * n))
    threshold = ref_d[rank - 1]

    # Dukungan neighbor terdekat: subsample stride deterministic
    # if reference large (work kd-tree limited, stated).
    if n > OOD_NN_MAX_REFERENCE:
        nn_idx = [i * n // OOD_NN_MAX_REFERENCE
                  for i in range(OOD_NN_MAX_REFERENCE)]
    else:
        nn_idx = list(range(n))
    nn_points = [(ref_z[i], i) for i in nn_idx]
    tree = _kd_build(nn_points)
    nn_threshold = None
    if len(nn_points) >= 2:
        loo = sorted(
            math.sqrt(_kd_nearest_sq(tree, ref_z[i], exclude_idx=i))
            for i in nn_idx)
        nn_rank = max(1, math.ceil(OOD_PERCENTILE * len(loo)))
        nn_threshold = loo[nn_rank - 1]

    cand = []
    for v in candidates:
        z = standardize(v)
        d = dist_z(z)
        nn_d = math.sqrt(_kd_nearest_sq(tree, z))
        reasons = []
        if d > threshold:
            reasons.append("centroid_p95")
        if nn_threshold is None or nn_d > nn_threshold:
            # Without threshold neighbor that counted, dukungan not
            # proven: fail-closed, not pass.
            reasons.append("nearest_neighbor_support")
        cand.append({
            "distance": d,
            "nearest_neighbor_distance": nn_d,
            "decision": ("ABSTAIN_HUMAN_TRIAGE" if reasons
                         else "IN_DISTRIBUTION"),
            "abstain_reasons": reasons,
        })
    if n < OOD_MIN_REFERENCE:
        status = "HUMAN_TRIAGE"
        reason = (f"reference n={n} < {OOD_MIN_REFERENCE}: threshold p95 "
                  "not stable, fail-closed")
        for c in cand:
            c["decision"] = "ABSTAIN_HUMAN_TRIAGE"
            if "reference_too_small" not in c["abstain_reasons"]:
                c["abstain_reasons"].append("reference_too_small")
    elif any(c["decision"] == "ABSTAIN_HUMAN_TRIAGE" for c in cand):
        status = "ABSTAIN_HUMAN_TRIAGE"
        reason = ("minimal one candidate pass threshold centroid "
                  "p95 or without dukungan neighbor terdekat "
                  "(kekosongan between-cluster including)")
    else:
        status = "IN_DISTRIBUTION"
        reason = ("all candidate inside threshold centroid p95 and "
                  "have dukungan neighbor terdekat")
    return {"status": status, "reason": reason,
            "reference_n": n, "dim": dim,
            "threshold_p95": threshold,
            "nn_threshold_p95": nn_threshold,
            "nn_reference_used": len(nn_points),
            "nn_reference_subsampled": len(nn_points) < n,
            "centroid": centroid, "scale_std": scale,
            "candidates": cand,
            "caveat": ("Threshold p95 mark ~5% reference that itself "
                       "as OOD according to construction; requirement "
                       "neighbor terdekat adding abstain at "
                       "candidate valid that rarely. Feature and its scale "
                       "responsibility caller.")}

def _proven_bad(s):
    """Limit side sebaliknya also pass threshold: proven bad.

    Component F1 only if denominator positive TP+FN >= 20
    (regime decision-grade that equal to requirement PASS):
    in regime small_positive_count CI F1 undercover measured
    side on also, so that F1-upper < 0.80 in there NOT
    evidence bad -- grid width 960 sel (prevalence 0.01-0.05,
    sens 0.8-1.0, spec 0.99-0,999, n 30-100, F1 true
    0.80-0.89) giving verdict proven-bad false
    8.2-14,4% (nominal one side 2.5%); with requirement
    denominator this 0.0% at sel that same (20.000
    repetition/sel confirmation). Slice like that
    INSUFFICIENT_DATA (remain block PASS), not FAIL.
    Component false-blocker CP exact valid at n how many
    also (error one side <= 0,025 according to construction),
    including slice/sel n < min.
    """
    return (
        (s["f1_wilson_upper95"] is not None
         and s["f1_wilson_upper95"] < F1_LOWER_MIN
         and s.get("positive_count", 0)
         >= F1_MIN_POSITIVE_COUNT)
        or (s["false_blocker_cp_lower95"] is not None
            and s["false_blocker_cp_lower95"]
            > FALSE_BLOCKER_MAX))


def _gate_assess(s):
    """(f1_ok, fb_ok, failure_kind) for one slice/sel.

    failure_kind None if pass, "proven_bad" if limit
    side sebaliknya also pass threshold (F1 delta-upper /
    false-blocker CP-lower exact; valid also n < min),
    besides that "not yet_enough_data" (including metric not
    measured). PASS remain mensyaratkan n >= min in caller.
    """
    # Denominator positive small: CI F1 undercover measured in
    # regime expected-TP small, become limit below nominal not
    # decision-grade -- not yet enough data, not PASS (and not
    # FAIL except proven bad below).
    f1_ok = (s["f1_wilson_lower95"] is not None
             and s["f1_wilson_lower95"] >= F1_LOWER_MIN
             and s.get("positive_count", 0)
             >= F1_MIN_POSITIVE_COUNT)
    fb_ok = (s["false_blocker_cp_upper95"] is not None
             and s["false_blocker_cp_upper95"]
             <= FALSE_BLOCKER_MAX)
    if f1_ok and fb_ok:
        return f1_ok, fb_ok, None
    return (f1_ok, fb_ok,
            "terbukti_buruk" if _proven_bad(s)
            else "belum_cukup_data")


def evaluate(payload):
    if not _is(payload, dict):
        raise InputError("input must object JSON")
    for k in payload:
        if k not in ("records", "reference_vectors",
                     "candidate_vectors"):
            raise InputError(f"key not known {k!r}")
    if "records" not in payload:
        raise InputError("key must missing 'records'")
    records = _validate_records(payload["records"])
    has_ref = "reference_vectors" in payload
    has_cand = "candidate_vectors" in payload
    if has_ref != has_cand:
        raise InputError("reference_vectors and candidate_vectors "
                         "must given berpasangan")

    dimensions = {
        "language": lambda r: r["language"],
        "bundle_size": lambda r: bundle_bucket(r["bundle_tokens"]),
        "root": lambda r: r["root"],
    }
    slices_out = {}
    failing = []
    small_bad = []
    incomplete_slices = []
    evaluated = 0
    for dim_name, key_fn in dimensions.items():
        groups = {}
        for r in records:
            groups.setdefault(key_fn(r), []).append(r)
        # Key sort string explicit: language/root already
        # is validated string in _validate_records (type mixture
        # int/str rejected tidy in there), and key=str(...) make
        # sort this never TypeError andaikan validation
        # dilonggarkan later.
        stats = {k: _slice_stats(v) for k, v in
                 sorted(groups.items(), key=lambda kv: str(kv[0]))}
        prior = _eb_prior(list(stats.values()))
        dim_out = {}
        for k, s in stats.items():
            shrunk = None
            if prior is not None and s["_pseudo_m"] > 0:
                alpha, beta, _mu, _kappa = prior
                shrunk = ((s["_pseudo_s"] + alpha)
                          / (s["_pseudo_m"] + alpha + beta))
            entry = {kk: vv for kk, vv in s.items()
                     if not kk.startswith("_")}
            entry["f1_shrunk_eb"] = shrunk
            entry["gate_evaluated"] = s["n"] >= WORST_SLICE_MIN_N
            entry["proven_bad"] = _proven_bad(s)
            entry["gate_pass"] = None
            entry["gate_failure_kind"] = None
            entry["incomplete"] = not entry["gate_evaluated"]
            entry["unmeasured"] = (
                s["f1"] is None
                or s["false_blocker_rate"] is None)
            if entry["incomplete"]:
                incomplete_slices.append({
                    "dimension": dim_name, "slice": k, "n": s["n"],
                    "f1": s["f1"],
                    "false_blocker_rate": s["false_blocker_rate"],
                    "unmeasured": entry["unmeasured"],
                    "reason": (f"n={s['n']} < {WORST_SLICE_MIN_N}: "
                               "slice registered not yet enough data"
                               + (" and metric not measured"
                                  if entry["unmeasured"] else "")),
                })
            # Slice small observed bad (point, not limit Wilson:
            # that punish is pengamatan its bad, not
            # sekadar ketidakpastian n small).
            bad_reasons = []
            if s["f1"] is not None and s["f1"] < F1_LOWER_MIN:
                bad_reasons.append(
                    f"f1_teramati={s['f1']:.3f} < {F1_LOWER_MIN}")
            if (s["false_blocker_rate"] is not None
                    and s["false_blocker_rate"] > FALSE_BLOCKER_MAX):
                bad_reasons.append(
                    "false_blocker_teramati="
                    f"{s['false_blocker_rate']:.3f} > "
                    f"{FALSE_BLOCKER_MAX}")
            entry["small_slice_observed_bad"] = bool(
                bad_reasons and not entry["gate_evaluated"])
            entry["small_slice_bad_reasons"] = (
                bad_reasons if entry["small_slice_observed_bad"]
                else [])
            if entry["small_slice_observed_bad"]:
                small_bad.append({
                    "dimension": dim_name, "slice": k, "n": s["n"],
                    "f1": s["f1"],
                    "false_blocker_rate": s["false_blocker_rate"],
                    "reasons": bad_reasons,
                })
            if entry["proven_bad"] and not entry["gate_evaluated"]:
                # n<min but limit prove bad: FAIL
                # registered, not insufficient senyap.
                f1_ok, fb_ok, failure_kind = _gate_assess(s)
                entry["gate_pass"] = False
                entry["gate_failure_kind"] = failure_kind
                failing.append({
                    "dimension": dim_name, "slice": k, "n": s["n"],
                    "f1": s["f1"],
                    "f1_wilson_lower95": s["f1_wilson_lower95"],
                    "f1_wilson_upper95": s["f1_wilson_upper95"],
                    "false_blocker_rate": s["false_blocker_rate"],
                    "false_blocker_wilson_upper95":
                        s["false_blocker_wilson_upper95"],
                    "false_blocker_wilson_lower95":
                        s["false_blocker_wilson_lower95"],
                    "false_blocker_cp_upper95":
                        s["false_blocker_cp_upper95"],
                    "false_blocker_cp_lower95":
                        s["false_blocker_cp_lower95"],
                    "positive_count": s["positive_count"],
                    "f1_ci_regime": s["f1_ci_regime"],
                    "f1_ok": f1_ok, "false_blocker_ok": fb_ok,
                    "failure_kind": failure_kind,
                })
            if entry["gate_evaluated"]:
                evaluated += 1
                # False-blocker is judged from limit On CP exact,
                # not rate point; not measured (without case
                # clean) not evidence <= threshold: gate not pass.
                f1_ok, fb_ok, failure_kind = _gate_assess(s)
                entry["gate_pass"] = failure_kind is None
                entry["gate_failure_kind"] = failure_kind
                if not entry["gate_pass"]:
                    failing.append({
                        "dimension": dim_name, "slice": k, "n": s["n"],
                        "f1": s["f1"],
                        "f1_wilson_lower95": s["f1_wilson_lower95"],
                        "f1_wilson_upper95": s["f1_wilson_upper95"],
                        "false_blocker_rate": s["false_blocker_rate"],
                        "false_blocker_wilson_upper95":
                            s["false_blocker_wilson_upper95"],
                        "false_blocker_wilson_lower95":
                            s["false_blocker_wilson_lower95"],
                        "false_blocker_cp_upper95":
                            s["false_blocker_cp_upper95"],
                        "false_blocker_cp_lower95":
                            s["false_blocker_cp_lower95"],
                        "positive_count": s["positive_count"],
                        "f1_ci_regime": s["f1_ci_regime"],
                        "f1_ok": f1_ok, "false_blocker_ok": fb_ok,
                        "failure_kind": entry["gate_failure_kind"],
                    })
            dim_out[k] = entry
        slices_out[dim_name] = {
            "eb_prior": ({"alpha": prior[0], "beta": prior[1],
                          "mu": prior[2], "kappa": prior[3]}
                         if prior else None),
            "slices": dim_out,
        }

    # Sel interaksi language x root: marginal that pass can
    # hide one sel bad that terdilusi in second
    # marginalnya. Threshold and tripartisi exactly the same with
    # slice marginal; sel present n<min = coverage not yet complete.
    cell_groups = {}
    for r in records:
        cell_groups.setdefault((r["language"], r["root"]),
                               []).append(r)
    interaction_cells = []
    failing_cells = []
    incomplete_cells = []
    cells_evaluated = 0
    for (lang, root), recs in sorted(
            cell_groups.items(),
            key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
        s = _slice_stats(recs)
        cell = {kk: vv for kk, vv in s.items()
                if not kk.startswith("_")}
        cell["language"] = lang
        cell["root"] = root
        cell["gate_evaluated"] = s["n"] >= WORST_SLICE_MIN_N
        cell["proven_bad"] = _proven_bad(s)
        cell["incomplete"] = not cell["gate_evaluated"]
        cell["unmeasured"] = (s["f1"] is None
                              or s["false_blocker_rate"] is None)
        cell["gate_pass"] = None
        cell["gate_failure_kind"] = None
        if cell["incomplete"]:
            incomplete_cells.append({
                "language": lang, "root": root, "n": s["n"],
                "f1": s["f1"],
                "false_blocker_rate": s["false_blocker_rate"],
                "unmeasured": cell["unmeasured"],
                "reason": (f"n={s['n']} < {WORST_SLICE_MIN_N}: "
                           "sel language x root registered not yet "
                           "enough data"
                           + (" and metric not measured"
                              if cell["unmeasured"] else "")),
            })
        if cell["incomplete"] and cell["proven_bad"]:
            # n<min but limit prove bad (e.g.. sel
            # n=29 all FN, F1 upper ~0.12): FAIL registered
            # in failing/proven_bad, not insufficient senyap.
            f1_ok, fb_ok, failure_kind = _gate_assess(s)
            cell["gate_pass"] = False
            cell["gate_failure_kind"] = failure_kind
            failing_cells.append({
                "language": lang, "root": root, "n": s["n"],
                "f1": s["f1"],
                "f1_wilson_lower95": s["f1_wilson_lower95"],
                "f1_wilson_upper95": s["f1_wilson_upper95"],
                "false_blocker_rate": s["false_blocker_rate"],
                "false_blocker_wilson_upper95":
                    s["false_blocker_wilson_upper95"],
                "false_blocker_wilson_lower95":
                    s["false_blocker_wilson_lower95"],
                "false_blocker_cp_upper95":
                    s["false_blocker_cp_upper95"],
                "false_blocker_cp_lower95":
                    s["false_blocker_cp_lower95"],
                "positive_count": s["positive_count"],
                "f1_ci_regime": s["f1_ci_regime"],
                "f1_ok": f1_ok, "false_blocker_ok": fb_ok,
                "failure_kind": failure_kind,
            })
        elif not cell["incomplete"]:
            cells_evaluated += 1
            f1_ok, fb_ok, failure_kind = _gate_assess(s)
            cell["gate_pass"] = failure_kind is None
            cell["gate_failure_kind"] = failure_kind
            if failure_kind is not None:
                failing_cells.append({
                    "language": lang, "root": root, "n": s["n"],
                    "f1": s["f1"],
                    "f1_wilson_lower95": s["f1_wilson_lower95"],
                    "f1_wilson_upper95": s["f1_wilson_upper95"],
                    "false_blocker_rate": s["false_blocker_rate"],
                    "false_blocker_wilson_upper95":
                        s["false_blocker_wilson_upper95"],
                    "false_blocker_wilson_lower95":
                        s["false_blocker_wilson_lower95"],
                    "false_blocker_cp_upper95":
                        s["false_blocker_cp_upper95"],
                    "false_blocker_cp_lower95":
                        s["false_blocker_cp_lower95"],
                    "positive_count": s["positive_count"],
                    "f1_ci_regime": s["f1_ci_regime"],
                    "f1_ok": f1_ok, "false_blocker_ok": fb_ok,
                    "failure_kind": failure_kind,
                })
        interaction_cells.append(cell)

    micro = _slice_stats(records)
    micro_out = {k: v for k, v in micro.items()
                 if not k.startswith("_")}
    proven_bad_slices = [f for f in failing
                         if f["failure_kind"] == "terbukti_buruk"]
    insufficient_slices = [f for f in failing
                           if f["failure_kind"] == "belum_cukup_data"]
    proven_bad_cells = [f for f in failing_cells
                        if f["failure_kind"] == "terbukti_buruk"]
    insufficient_cells = [f for f in failing_cells
                          if f["failure_kind"] == "belum_cukup_data"]
    coverage_complete = not incomplete_slices and not incomplete_cells
    if proven_bad_slices or proven_bad_cells:
        gate_status = "FAIL"
    elif (failing or failing_cells or evaluated == 0 or small_bad
          or not coverage_complete):
        # Not yet proven pass (limit Wilson not yet enough, metric
        # not measured, sel interaksi fail, slice/sel registered
        # n<min, or no slice ternilai): fail-closed
        # INSUFFICIENT_DATA, not PASS and not verdict FAIL
        # judge bad. Threshold 0.80/0.05 intact; set PASS
        # menyempit exactly at hole interaksi/completeness.
        gate_status = "INSUFFICIENT_DATA"
    else:
        gate_status = "PASS"

    result = {
        "schema": SCHEMA,
        "n_records": len(records),
        "micro": micro_out,
        "dimensions": slices_out,
        "worst_slice_gate": {
            "status": gate_status,
            "min_n": WORST_SLICE_MIN_N,
            "f1_wilson_lower_min": F1_LOWER_MIN,
            "false_blocker_max": FALSE_BLOCKER_MAX,
            "slices_evaluated": evaluated,
            "failing_slices": failing,
            "proven_bad_slices": proven_bad_slices,
            "insufficient_evidence_slices": insufficient_slices,
            "small_bad_slices": small_bad,
            "interaction_cells": interaction_cells,
            "cells_evaluated": cells_evaluated,
            "failing_cells": failing_cells,
            "proven_bad_cells": proven_bad_cells,
            "insufficient_evidence_cells": insufficient_cells,
            "incomplete_slices": incomplete_slices,
            "incomplete_cells": incomplete_cells,
            "coverage_complete": coverage_complete,
            "coverage_scope": (
                "Slice marginal and sel language x root that "
                "present in records diperlakukan as registered: "
                "n<min block PASS (INSUFFICIENT_DATA), "
                "except its limit proven bad -- that FAIL "
                "registered proven_bad although n<min. "
                "Slice/sel that not present at all not "
                "is judged and not evidence safe; PASS only "
                "state coverage that present this."),
            "note": ("Gate using F1 delta-effective-lower "
                     "(field f1_wilson_*95: Wilson on trials "
                     "effective delta-method) and false-blocker "
                     "Clopper-Pearson-upper exact raw, not "
                     "value shrinking EB or rate point; PASS "
                     "mensyaratkan its second proven at all "
                     "slice marginal And all sel language x "
                     "root (threshold 0.80/0.05 intact), denominator "
                     "positive TP+FN >= 20 per slice/sel (regime "
                     "expected-TP small undercover measured), "
                     "plus coverage complete (no slice/sel "
                     "registered n<min). FAIL if exists "
                     "slice/sel proven bad (F1 delta-upper "
                     "< 0.80 with TP+FN >= 20, or "
                     "false-blocker CP-lower > 0.05 exact), "
                     "including slice/sel n<min that its limit "
                     "prove bad; F1-upper < 0.80 at "
                     "TP+FN < 20 not evidence (CI undercover "
                     "regime that) and fail other = "
                     "INSUFFICIENT_DATA not yet "
                     "enough data; metric mikro and marginal that "
                     "pass not menutupi sel that fail/bad/"
                     "not yet complete. Denominator conditional: "
                     "coverage grid at n slice/sel remain, "
                     "positive ~ Binomial(n, prevalence), "
                     "expected TP = n*prevalence*sensitivitas; "
                     "denominator F1 2TP+FP+FN random, denominator "
                     "false-blocker FP+TN conditional negative "
                     "teramati."),
        },
        "ood_gate": None,
        "caveat": ("CI F1 is Wilson trials-effective "
                   "delta-method (fallback pseudo-count in limit "
                   "F1=0/1), not interval exact; slice/sel "
                   "labeled f1_ci_regime=small_positive_count "
                   "(TP+FN<20) undercover measured in regime "
                   "expected-TP small and not decision-grade. "
                   "False-blocker gate using Clopper-Pearson "
                   "exact; field Wilson false-blocker only "
                   "pembanding. Threshold gate/bucket heuristic "
                   "internal."),
    }
    if has_ref:
        reference = _validate_vectors(payload["reference_vectors"],
                                      "reference_vectors")
        candidates = _validate_vectors(payload["candidate_vectors"],
                                       "candidate_vectors")
        result["ood_gate"] = ood_gate(reference, candidates)
    return result


def _reject_constant(x):
    raise InputError(f"constant JSON not allowed: {x}")


def _no_dup(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise InputError(f"key JSON duplicate: {k!r}")
        obj[k] = v
    return obj


def load_json(text):
    try:
        return json.loads(text, object_pairs_hook=_no_dup,
                          parse_constant=_reject_constant)
    except InputError:
        raise
    except (ValueError, RecursionError) as exc:
        raise InputError(f"JSON not valid: {exc}") from None


def _rec(lang, tokens, root, yt, yp):
    return {"language": lang, "bundle_tokens": tokens, "root": root,
            "y_true": yt, "y_pred": yp}


def _bulk(lang, tokens, root, tp, fp, fn, tn):
    return ([_rec(lang, tokens, root, 1, 1)] * tp
            + [_rec(lang, tokens, root, 0, 1)] * fp
            + [_rec(lang, tokens, root, 1, 0)] * fn
            + [_rec(lang, tokens, root, 0, 0)] * tn)


def self_test():
    checks = []

    def check(name, cond, detail=None):
        if not cond:
            raise AssertionError(f"{name} :: {detail!r}")
        checks.append(name)

    check("bucket limit", bundle_bucket(0) == "small"
          and bundle_bucket(3999) == "small"
          and bundle_bucket(4000) == "medium"
          and bundle_bucket(15999) == "medium"
          and bundle_bucket(16000) == "large")
    # Wilson hand: 90/100 lower ~0.8256
    check("Wilson lower hand",
          abs(wilson_lower(90, 100) - 0.8256) < 0.001,
          wilson_lower(90, 100))
    check("Wilson monoton n",
          wilson_lower(9, 10) < wilson_lower(90, 100)
          < wilson_lower(900, 1000) < 0.9)
    check("Wilson trials 0", wilson_lower(0, 0) == 0.0
          and wilson_upper(0, 0) == 1.0)
    # CP exact: value match biseksi CDF binomial exact
    # (0/59 upper 0,060609; 0/189 upper 0,019329 < 0.02) and
    # error one side in threshold gate terjamin <= 0,025 --
    # Wilson in n=30 giving P(lower>0.05|p=0.05)=0,061.
    check("CP upper exact 0/59 and 0/189",
          abs(cp_upper(0, 59) - 0.060609) < 1e-6
          and abs(cp_upper(0, 189) - 0.019329) < 1e-6
          and cp_lower(0, 100) == 0.0 and cp_upper(100, 100) == 1.0
          and cp_lower(10, 100) < 0.1 < cp_upper(10, 100))
    # Regression coverage F1: pseudo-count undercover (0,918-0,946
    # two side at grid simulation); delta-effective must More
    # Width from pseudo in regime interior (TP counted two times
    # in pseudo menggelembungkan trials) and remain load F1.
    _lo, _hi = f1_ci95(350, 30, 150, 470)
    _plo = wilson_lower(700, 880)
    _phi = wilson_upper(700, 880)
    check("F1 delta-effective more width from pseudo-count",
          _lo < _plo and _hi > _phi and _lo < 700 / 880 < _hi,
          (_lo, _hi, _plo, _phi))
    # Limit F1=1/0: fallback pseudo, slice perfect n small
    # remain lower < 1 (is punished ketidakpastian), F1=0 upper > 0.
    check("F1 limit fallback pseudo",
          f1_ci95(10, 0, 0, 20)[0] == wilson_lower(20, 20)
          and f1_ci95(10, 0, 0, 20)[0] < 1.0
          and f1_ci95(0, 5, 5, 20)[1] == wilson_upper(0, 10)
          and f1_ci95(0, 0, 0, 30) == (None, None))

    # Slice sparse shrinking to flat-flat dimension: many slice
    # homogen F1~0.9 + one slice sparse 0 correct from pseudo 2.
    records = []
    for i in range(8):
        records += _bulk(f"lang{i}", 1000, "rootA",
                         tp=45, fp=5, fn=5, tn=45)
    records += _bulk("sparse", 1000, "rootA", tp=0, fp=1, fn=1, tn=0)
    out = evaluate({"records": records})
    sparse = out["dimensions"]["language"]["slices"]["sparse"]
    big = out["dimensions"]["language"]["slices"]["lang0"]
    check("sparse F1 raw 0", sparse["f1"] == 0.0, sparse)
    check("sparse shrinking rise to direction mu",
          sparse["f1_shrunk_eb"] is not None
          and 0.3 < sparse["f1_shrunk_eb"] < 0.9, sparse)
    check("slice large almost not change by shrinkage",
          abs(big["f1_shrunk_eb"] - big["f1"]) < 0.02, big)
    # Sparse n=2 F1=0 upper pseudo ~0.66 < 0.80 But
    # denominator positive TP+FN=1 < 20: CI regime that
    # undercover side on (verdict proven-bad false
    # 8.2-14,4% grid prevalence low), become not evidence
    # bad -- not yet enough data, remain not gate pass.
    check("sparse n<30 pos<20 not yet enough data, not proven",
          sparse["gate_evaluated"] is False
          and sparse["proven_bad"] is False
          and sparse["gate_pass"] is None
          and sparse["incomplete"] is True
          and sparse["gate_failure_kind"] is None)

    # Worst-slice fail although mikro bagus: slice large almost
    # perfect + slice medium n=40 bad.
    records = (_bulk("good", 1000, "rootA", tp=450, fp=5, fn=5, tn=540)
               + _bulk("bad", 1000, "rootA", tp=10, fp=10, fn=10, tn=10))
    out = evaluate({"records": records})
    check("mikro bagus", out["micro"]["f1"] > 0.95, out["micro"])
    check("worst-slice FAIL although mikro bagus",
          out["worst_slice_gate"]["status"] == "FAIL", out)
    check("slice fail teridentifikasi",
          any(f["slice"] == "bad"
              for f in out["worst_slice_gate"]["failing_slices"]))

    # False-blocker only thwart: F1 high but FP many
    # relative TN sedikit.
    records = _bulk("x", 1000, "r", tp=200, fp=20, fn=0, tn=80)
    out = evaluate({"records": records})
    lang_x = out["dimensions"]["language"]["slices"]["x"]
    check("fb rate count", abs(lang_x["false_blocker_rate"] - 0.2) < 1e-12)
    check("gate fail because false-blocker",
          out["worst_slice_gate"]["status"] == "FAIL"
          and any(not f["false_blocker_ok"]
                  for f in out["worst_slice_gate"]["failing_slices"]))

    # All slice small -> INSUFFICIENT_DATA, not PASS.
    out = evaluate({"records": _bulk("x", 1000, "r", 5, 0, 0, 5)})
    check("insufficient data not pass",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA")

    # Regression EGM: false-blocker is judged limit on CP exact, not
    # rate point. 5/215 = 0.023 point pass 0.05, but limit
    # on 0.053 > 0.05 -> not PASS although F1 pass. Regression
    # calibration: that not yet enough data (limit below CP far
    # below 0.05), NOT FAIL proven bad.
    records = _bulk("a", 1000, "r1", tp=180, fp=5, fn=5, tn=210)
    out = evaluate({"records": records})
    check("false-blocker CP upper: not yet enough data, not FAIL",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and out["worst_slice_gate"]["proven_bad_slices"] == []
          and any(f["f1_ok"] and not f["false_blocker_ok"]
                  and f["failure_kind"] == "belum_cukup_data"
                  and f["false_blocker_rate"] <= 0.05
                  < f["false_blocker_wilson_upper95"]
                  and f["false_blocker_wilson_lower95"] <= 0.05
                  for f in out["worst_slice_gate"]["failing_slices"]),
          out["worst_slice_gate"])

    # Slice healthy large -> PASS (fp enough sedikit so that limit
    # on CP also <= 0.05).
    records = (_bulk("a", 1000, "r1", tp=180, fp=2, fn=5, tn=213)
               + _bulk("b", 20000, "r2", tp=180, fp=2, fn=5, tn=213))
    out = evaluate({"records": records})
    check("gate PASS slice healthy",
          out["worst_slice_gate"]["status"] == "PASS",
          out["worst_slice_gate"])

    # Regression EGM round2: slice n=29 all wrong its limit
    # proven bad (F1 upper ~0.12) -- FAIL registered
    # proven_bad, not sekadar INSUFFICIENT_DATA.
    records = (_bulk("good", 1000, "rootA", tp=450, fp=2, fn=5,
                     tn=543)
               + _bulk("bad29", 1000, "rootA", tp=0, fp=15, fn=14,
                       tn=0))
    out = evaluate({"records": records})
    check("slice n=29 all wrong FAIL proven_bad registered",
          out["worst_slice_gate"]["status"] == "FAIL"
          and any(b["slice"] == "bad29" and b["n"] == 29
                  for b in out["worst_slice_gate"]
                  ["small_bad_slices"])
          and any(f["slice"] == "bad29" and f["n"] == 29
                  and f["failure_kind"] == "terbukti_buruk"
                  for f in out["worst_slice_gate"]
                  ["proven_bad_slices"]),
          out["worst_slice_gate"])
    bad29 = out["dimensions"]["language"]["slices"]["bad29"]
    check("slice small bad marked per-slice",
          bad29["gate_evaluated"] is False
          and bad29["proven_bad"] is True
          and bad29["gate_pass"] is False
          and bad29["small_slice_observed_bad"] is True
          and bool(bad29["small_slice_bad_reasons"]), bad29)
    # B3 round2 breaker sel: sel a/r2 n=29 all FN (F1 upper
    # ~0.12) beside sel healthy large -- first INSUFFICIENT
    # and not in list fail; now FAIL + proven_bad_cells.
    records = (_bulk("a", 1000, "r1", tp=450, fp=2, fn=5,
                     tn=543)
               + _bulk("a", 1000, "r2", tp=0, fp=0, fn=29, tn=0)
               + _bulk("b", 1000, "r1", tp=450, fp=2, fn=5,
                       tn=543)
               + _bulk("b", 1000, "r2", tp=450, fp=2, fn=5,
                       tn=543))
    out = evaluate({"records": records})
    _gate = out["worst_slice_gate"]
    check("sel n=29 all FN FAIL proven_bad_cells registered",
          _gate["status"] == "FAIL"
          and any(c["language"] == "a" and c["root"] == "r2"
                  and c["n"] == 29
                  and c["failure_kind"] == "terbukti_buruk"
                  and c["f1_wilson_upper95"] < F1_LOWER_MIN
                  for c in _gate["proven_bad_cells"])
          and any(c["language"] == "a" and c["root"] == "r2"
                  for c in _gate["failing_cells"])
          and any(c["language"] == "a" and c["root"] == "r2"
                  and c["proven_bad"] is True
                  and c["gate_pass"] is False
                  for c in _gate["interaction_cells"]),
          _gate)
    # Completeness: slice small observed good remain not yet enough
    # data for PASS (n<30 registered), not pass silent-silent.
    records = (_bulk("good", 1000, "rootA", tp=450, fp=2, fn=5,
                     tn=543)
               + _bulk("smallgood", 1000, "rootA", tp=14, fp=0,
                       fn=0, tn=15))
    out = evaluate({"records": records})
    check("slice small observed good: INSUFFICIENT_DATA completeness",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and out["worst_slice_gate"]["coverage_complete"] is False
          and any(b["dimension"] == "language"
                  and b["slice"] == "smallgood" and b["n"] == 29
                  for b in out["worst_slice_gate"]
                  ["incomplete_slices"]),
          out["worst_slice_gate"])
    # Hole completeness measured: 20 language n=29 all TN (F1 not
    # measured, zero evidence positive) beside basis healthy first
    # remain PASS; now INSUFFICIENT_DATA and registered.
    records = _bulk("good", 1000, "rootA", tp=450, fp=2, fn=5,
                    tn=543)
    for i in range(20):
        records += _bulk(f"tn{i}", 1000, "rootA", tp=0, fp=0,
                         fn=0, tn=29)
    out = evaluate({"records": records})
    _inc_lang = [b for b in out["worst_slice_gate"]
                 ["incomplete_slices"]
                 if b["dimension"] == "language"]
    check("20 language n=29 all TN block PASS (not measured)",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and len(_inc_lang) == 20
          and all(b["unmeasured"] and b["f1"] is None
                  for b in _inc_lang),
          out["worst_slice_gate"])
    # Sel interaksi bad terdilusi marginal: 8 sel n=1200, one
    # sel (L0,r0) F1 point 0,795/fb 0.06, its remainder very bagus.
    # Second marginal sel that pass, gate sel must not PASS.
    records = []
    for li in range(4):
        for root, tok in (("r0", 1000), ("r1", 20000)):
            if li == 0 and root == "r0":
                records += _bulk("L0", tok, root, tp=420, fp=36,
                                 fn=180, tn=564)
            else:
                records += _bulk(f"L{li}", tok, root, tp=570, fp=6,
                                 fn=30, tn=594)
    out = evaluate({"records": records})
    _gate = out["worst_slice_gate"]
    check("sel bad terdilusi marginal: not PASS, sel registered",
          _gate["status"] == "INSUFFICIENT_DATA"
          and out["dimensions"]["language"]["slices"]["L0"]
          ["gate_pass"] is True
          and out["dimensions"]["root"]["slices"]["r0"]
          ["gate_pass"] is True
          and any(c["language"] == "L0" and c["root"] == "r0"
                  for c in _gate["failing_cells"]),
          _gate)
    # Control homogen bagus: 8 sel n=1200 (sens 0.85/spec 0.98
    # deterministic) remain PASS, coverage complete.
    records = []
    for li in range(4):
        for root, tok in (("r0", 1000), ("r1", 20000)):
            records += _bulk(f"L{li}", tok, root, tp=510, fp=12,
                             fn=90, tn=588)
    out = evaluate({"records": records})
    check("control homogen bagus sel large remain PASS",
          out["worst_slice_gate"]["status"] == "PASS"
          and out["worst_slice_gate"]["cells_evaluated"] == 8
          and out["worst_slice_gate"]["coverage_complete"] is True,
          out["worst_slice_gate"])
    # Sel n<30 although all marginal n>=30: a/r2 small, marginal
    # language a and root r2 large through sel other.
    records = (_bulk("a", 1000, "r1", tp=450, fp=2, fn=5, tn=543)
               + _bulk("a", 1000, "r2", tp=14, fp=0, fn=0, tn=15)
               + _bulk("b", 1000, "r2", tp=450, fp=2, fn=5,
                       tn=543))
    out = evaluate({"records": records})
    check("sel n=29 although marginal large: INSUFFICIENT_DATA",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and out["worst_slice_gate"]["incomplete_slices"] == []
          and any(c["language"] == "a" and c["root"] == "r2"
                  and c["n"] == 29
                  for c in out["worst_slice_gate"]
                  ["incomplete_cells"]),
          out["worst_slice_gate"])
    # Proven bad didahulukan on completeness not yet complete.
    records = (_bulk("bad", 1000, "r1", tp=10, fp=10, fn=10, tn=70)
               + _bulk("tn29", 1000, "r1", tp=0, fp=0, fn=0, tn=29))
    out = evaluate({"records": records})
    check("proven bad + not yet complete: FAIL win",
          out["worst_slice_gate"]["status"] == "FAIL"
          and out["worst_slice_gate"]["coverage_complete"] is False,
          out["worst_slice_gate"])

    # All TN: F1 not terdefinisi, fb=0, not crash.
    out = evaluate({"records": _bulk("x", 1000, "r", 0, 0, 0, 50)})
    sx = out["dimensions"]["language"]["slices"]["x"]
    check("all TN F1 null fb 0", sx["f1"] is None
          and sx["false_blocker_rate"] == 0.0
          and sx["f1_shrunk_eb"] is None, sx)

    # OOD: reference gugus dense, candidate near vs far.
    reference = [[float(i % 5), float(i % 3)] for i in range(100)]
    out = evaluate({
        "records": _bulk("a", 1000, "r", 40, 1, 1, 58),
        "reference_vectors": reference,
        "candidate_vectors": [[2.0, 1.0], [100.0, 100.0]]})
    cand = out["ood_gate"]["candidates"]
    check("OOD near pass", cand[0]["decision"] == "IN_DISTRIBUTION",
          out["ood_gate"])
    check("OOD far abstain",
          cand[1]["decision"] == "ABSTAIN_HUMAN_TRIAGE")
    check("OOD status abstain",
          out["ood_gate"]["status"] == "ABSTAIN_HUMAN_TRIAGE")
    # Reference too small -> fail-closed although candidate near.
    small = ood_gate([[0.0], [1.0], [2.0]], [[1.0]])
    check("OOD reference small fail-closed",
          small["status"] == "HUMAN_TRIAGE"
          and small["candidates"][0]["decision"]
          == "ABSTAIN_HUMAN_TRIAGE", small)
    # Dimension constant (std 0) not dividing zero.
    const = ood_gate([[1.0, float(i)] for i in range(50)],
                     [[1.0, 25.0], [5.0, 25.0]])
    check("OOD std zero safe",
          const["candidates"][0]["decision"] == "IN_DISTRIBUTION"
          and const["candidates"][1]["decision"]
          == "ABSTAIN_HUMAN_TRIAGE", const)

    # False-blocker not measured (all TP) not pass gate,
    # but also not proven bad: not yet enough data.
    out = evaluate({"records": _bulk("a", 1000, "r", 100, 0, 0, 0)})
    check("fb not measured: INSUFFICIENT_DATA, not PASS/FAIL",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and any(not f["false_blocker_ok"]
                  and f["failure_kind"] == "belum_cukup_data"
                  for f in out["worst_slice_gate"]["failing_slices"]))

    # Tripartisi calibration: judge point-bagus n small (F1 0.938,
    # fb point 0.02, limit CP not yet prove fb <= 0.05)
    # -> INSUFFICIENT_DATA; slice proven bad (F1 delta-upper
    # < 0.80) -> FAIL; mixture its second -> FAIL didahulukan.
    out = evaluate({"records": _bulk("a", 1000, "r", tp=45, fp=1,
                                     fn=5, tn=49)})
    check("point bagus n small: not yet enough data, not FAIL",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and out["worst_slice_gate"]["proven_bad_slices"] == []
          and bool(out["worst_slice_gate"]
                   ["insufficient_evidence_slices"]),
          out["worst_slice_gate"])
    out = evaluate({"records": _bulk("a", 1000, "r", tp=10, fp=10,
                                     fn=10, tn=70)})
    check("proven bad: FAIL with failure_kind",
          out["worst_slice_gate"]["status"] == "FAIL"
          and any(f["failure_kind"] == "terbukti_buruk"
                  and f["f1_wilson_upper95"] < F1_LOWER_MIN
                  for f in out["worst_slice_gate"]
                  ["proven_bad_slices"]),
          out["worst_slice_gate"])
    records = (_bulk("good", 1000, "r1", tp=45, fp=1, fn=5, tn=49)
               + _bulk("bad", 1000, "r1", tp=10, fp=10, fn=10, tn=70))
    out = evaluate({"records": records})
    check("mixture proven bad + not yet enough: FAIL win",
          out["worst_slice_gate"]["status"] == "FAIL"
          and bool(out["worst_slice_gate"]["proven_bad_slices"]),
          out["worst_slice_gate"])
    # Candidate OOD empty not IN_DISTRIBUTION.
    check("OOD candidate empty triase",
          ood_gate([[float(i)] for i in range(30)], [])["status"]
          == "HUMAN_TRIAGE")
    # Regression EGM: candidate in kekosongan between-cluster pass
    # centroid (distance ~0) but without neighbor near -> abstain.
    ref_clusters = ([[-10.0 + i * 0.02] for i in range(50)]
                    + [[10.0 + i * 0.02] for i in range(50)])
    void = ood_gate(ref_clusters, [[0.0], [-9.51]])
    check("OOD kekosongan between-cluster abstain via neighbor",
          void["candidates"][0]["decision"]
          == "ABSTAIN_HUMAN_TRIAGE"
          and "nearest_neighbor_support"
          in void["candidates"][0]["abstain_reasons"]
          and void["candidates"][0]["distance"]
          <= void["threshold_p95"], void)
    check("OOD candidate inside cluster pass",
          void["candidates"][1]["decision"] == "IN_DISTRIBUTION",
          void)
    check("OOD threshold neighbor counted",
          void["nn_threshold_p95"] is not None
          and void["nn_reference_used"] == 100
          and void["nn_reference_subsampled"] is False, void)
    # Reference large: subsample neighbor deterministic stated.
    big_ref = [[float(i % 97), float(i % 89)] for i in range(3000)]
    big = ood_gate(big_ref, [[10.0, 10.0]])
    check("OOD subsample neighbor stated",
          big["nn_reference_used"] == OOD_NN_MAX_REFERENCE
          and big["nn_reference_subsampled"] is True, big)

    # B4: prevalence low denominator positive small -- slice
    # perfect TP=12/TN=988 limit below nominal 0,862 and CP
    # false-blocker pass, first PASS; now label regime
    # small_positive_count + INSUFFICIENT_DATA (CI F1
    # undercover measured in regime expected-TP small).
    # Regression grid width: slice prevalence low TP+FN<20
    # with F1-upper < 0.80 not FAIL proven bad
    # (upper undercover regime small_positive_count);
    # INSUFFICIENT_DATA that block PASS. Control:
    # denominator positive >= 20 all FN remain FAIL.
    out = evaluate({"records": _bulk("a", 1000, "r", tp=0, fp=1,
                                     fn=9, tn=90)})
    check("pos<20 F1-upper<0.80 insufficient not FAIL",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and out["worst_slice_gate"]["proven_bad_slices"] == [],
          out["worst_slice_gate"])
    out = evaluate({"records": _bulk("a", 1000, "r", tp=0, fp=0,
                                     fn=25, tn=75)})
    check("pos>=20 all FN remain FAIL proven bad",
          out["worst_slice_gate"]["status"] == "FAIL"
          and bool(out["worst_slice_gate"]["proven_bad_slices"]),
          out["worst_slice_gate"])
    # Wilson limit exact (not 0,9999999999999999).
    check("wilson limit 0/1 exact",
          wilson_upper(44, 44) == 1.0
          and wilson_lower(0, 44) == 0.0
          and f1_ci95(44, 0, 0, 56)[1] == 1.0)
    out = evaluate({"records": _bulk("a", 1000, "r", tp=12, fp=0,
                                     fn=0, tn=988)})
    _micro = out["micro"]
    check("B4 denominator positive small insufficient + label regime",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and _micro["f1_ci_regime"] == "small_positive_count"
          and _micro["positive_count"] == 12
          and _micro["f1_ci_decision_grade"] is False
          and _micro["f1_wilson_lower95"] >= F1_LOWER_MIN
          and any(f["f1_ci_regime"] == "small_positive_count"
                  and f["failure_kind"] == "belum_cukup_data"
                  for f in out["worst_slice_gate"]
                  ["failing_slices"]), out["worst_slice_gate"])
    # Text JSON not stale: gate CP/delta, not Wilson-upper /
    # pseudo-count; denominator conditional stated.
    _note = out["worst_slice_gate"]["note"]
    check("text JSON gate CP/delta + denominator conditional",
          "Clopper-Pearson" in _note
          and "delta-efektif" in _note
          and "expected TP" in _note
          and "false-blocker Wilson-upper" not in _note
          and "delta-method" in out["caveat"]
          and "pseudo-count (successful=2TP" not in out["caveat"],
          (_note, out["caveat"]))
    # API internal input not valid = InputError (ValueError)
    # clear, not crash arithmetic / number senyap.
    for _bad_call in (
            lambda: f1_ci95(-1, 0, 0, 10),
            lambda: f1_ci95(float("nan"), 0, 0, 10),
            lambda: f1_ci95(float("inf"), 0, 0, 10),
            lambda: f1_ci95("1", 0, 0, 10),
            lambda: f1_ci95(True, 0, 0, 10),
            lambda: cp_lower(10, 5),
            lambda: cp_lower(-1, 10),
            lambda: cp_lower(1, 10, alpha=2.0),
            lambda: cp_upper(1, 10, alpha=0.0),
            lambda: cp_lower(float("nan"), 10),
            lambda: wilson_lower(5, 3),
            lambda: wilson_upper(0, -1)):
        try:
            _bad_call()
        except InputError:
            pass
        else:
            raise AssertionError("API internal not valid pass")
    checks.append("f1_ci95/cp/wilson input not valid InputError")

    # Input broken.
    bad_payloads = [
        {"records": []},
        {"records": [_rec("a", 1, "r", 2, 1)]},
        {"records": [_rec("a", 1, "r", True, 1)]},
        {"records": [_rec("", 1, "r", 1, 1)]},
        {"records": [_rec("a", -1, "r", 1, 1)]},
        {"records": [{"language": "a"}]},
        {"records": _bulk("a", 1, "r", 1, 0, 0, 1), "asing": 1},
        {"records": _bulk("a", 1, "r", 1, 0, 0, 1),
         "reference_vectors": [[1.0]]},
        {"records": _bulk("a", 1, "r", 1, 0, 0, 1),
         "reference_vectors": [[1.0, 2.0]] * 30,
         "candidate_vectors": [[1.0]]},
        {"records": _bulk("a", 1, "r", 1, 0, 0, 1),
         "reference_vectors": [[float("inf")]] * 30,
         "candidate_vectors": [[1.0]]},
        {"records": _bulk("a", 1, "r", 1, 0, 0, 1),
         "reference_vectors": [[10 ** 4000]] * 30,
         "candidate_vectors": [[1.0]]},
        {"records": [{"language": "\ud800", "bundle_tokens": 1,
                      "root": "r", "y_true": 1, "y_pred": 1}]},
        [1, 2],
    ]
    for bad in bad_payloads:
        try:
            evaluate(bad)
        except InputError:
            pass
        else:
            raise AssertionError(f"input broken pass: {bad!r}")
    checks.append("input broken rejected")
    # M3 EGM: language/root type mixture int/str must not
    # crash sort slice/sel (TypeError) -- rejected tidy as
    # InputError by validation string, for second field and
    # second sequence mixture.
    for _bad_mix in (
            [_rec(1, 1, "r", 1, 1), _rec("a", 1, "r", 1, 1)],
            [_rec("a", 1, "r", 1, 1), _rec(2, 1, "r", 1, 1)],
            [_rec("a", 1, 1, 1, 1), _rec("a", 1, "r", 1, 1)],
            [_rec("a", 1, "r", 1, 1), _rec("b", 1, 2, 1, 1)]):
        try:
            evaluate({"records": _bad_mix})
        except InputError:
            pass
        else:
            raise AssertionError(
                f"type mixture pass: {_bad_mix!r}")
    checks.append("language/root int-str mixture rejected tidy")
    try:
        load_json('{"records":[],"records":[]}')
    except InputError:
        checks.append("JSON duplicate rejected")
    else:
        raise AssertionError("JSON duplicate pass")

    print(f"self-test: OK (domain_shift: {len(checks)} inspection — "
          "strata, Wilson, shrinkage EB, worst-slice, OOD, input broken)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Gate pergeseran domain per-slice + OOD.")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    ev = sub.add_parser("evaluate")
    ev.add_argument("--input", required=True)
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.cmd != "evaluate":
        ap.print_help()
        return 2
    try:
        text = (sys.stdin.read() if args.input == "-"
                else open(args.input, encoding="utf-8").read())
        result = evaluate(load_json(text))
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: cannot read input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2,
                     allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
