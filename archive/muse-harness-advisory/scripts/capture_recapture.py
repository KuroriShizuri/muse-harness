#!/usr/bin/env python3
"""Estimator blind-spot two pass (capture-recapture), stdlib only.

Two pass review independent-in a way-design on population defect that
same produce table 2x2 observed:

    n11 = found second pass    n10 = only pass A
    n01 = only pass B            n00 = found its second NOT
                                        (not observed; that diestimasi)

Module this calculating, from count that only:

- Lincoln-Petersen  N = (n11+n10)(n11+n01)/n11  (not terdefinisi if
  n11 = 0; reported null, not number karangan).
- Chapman (correction bias sample small)
  N = ((n11+n10+1)(n11+n01+1)/(n11+1)) - 1.
- Chao two-pass (bias-corrected), limit below EKSPETASI:
  D + f1(f1-1)/(4(f2+1)), D = n11+n10+n01, f1 = n10+n01
  (visible exact once), f2 = n11 (visible two times). Form
  not terkoreksinya f1^2/(4 f2) is plug-in from
  Cauchy-Schwarz E[n00] >= (E[f1]/2)^2/E[f2] (f1/f2 observed
  replace E[f1]/E[f2]). Factor 4 that Only valid if each
  item i have chance tangkap p_i that Same in second pass
  (heterogenitas between-item may, different between-pass not):
  only below assumption that E[n10] = E[n01] and ketaksamaan in
  on valid. If p_i different between-pass its limit collapsed --
  e.g.. homogen p_A=0.9, p_B=0.1 giving Chao ~2.76 x N true,
  not limit below at all; singleton that very
  asimetris (n10 vs n01) or Chao that far melampaui estimate
  point therefore must review (see bendera below).
  Factor 2 (Chao1 Poisson/many-sample) two times too large
  in here and at rho=0 melampaui N true at ~99% repetition.
  This limit in expectation, NOT limit hard per sample:
  at rho=0 noise sampling remain menaruhnya above N at
  ~47-54% repetition.
- Correction dependensi dual-system from bank canary that n00-nya
  KNOWN (canary that ditanam and not found counted):
  psi = odds ratio canary = (c11*c00)/(c10*c01), then
  n00_corr = psi * n10 * n01 / max(1, n11).
  psi = 1 mean independensi (equivalent Lincoln-Petersen);
  psi > 1 mean second pass cenderung finding/melewatkan item
  that same (korelasi positive), so that LP underestimate N.
- SE(log psi) delta-method sqrt(1/c11+1/c10+1/c01+1/c00)
  (sel tersmoothing Haldane-Anscombe if exists sel zero, same
  like psi-nya) and CI95 psi = exp(log psi +- 1.96 SE)
  REPORTED in output, not gate review: simulation
  calibration showing flag SE>0.30 make review ~100% in
  almost all regime without subtracting danger mismatch canary
  (SE median mismatch precisely small, 0,283). Ketidakpastian psi
  that large remain visible reader through SE/CI this and through
  width CI bootstrap N.
- Yule Q from table canary, Q = (psi-1)/(psi+1) in [-1, 1].
  Q > 0.6 marked `decorrelation_insufficient`: second pass too
  berkorelasi for is believed as two source independent;
  correction psi remain reported but must review human.
  Q < -0.6 marked `negative_dependence_extreme`: dependensi
  negative extreme (psi << 1) mengecilkan n00_corr almost to zero
  and same not enter akalnya as base decision without
  human (e.g.. canary not mewakili population, or second pass
  saling evade item that same in a way artifisial).
- CI bootstrap deterministic (seed remain default) for N_corr
  (or N Chapman if canary not given): resampling
  multinomial FOUR sel population (n11, n10, n01, and n00
  terestimasi from estimator point; total resampling =
  round(estimate point)) TERSMOOTHING Jeffreys (+0.5 pseudocount
  per sel in chance resampling) and, if exists, on table
  canary full including c00. Resampling only 3 sel observed
  (total remain D) mengecilkan variance and CI nominal 95%
  undercover sistematis (80-92% at simulation calibration);
  sel fourth return variance n00 that indeed not
  observed. Limit below diklamp to D observed (N true not
  ever below that already visible; klamp this cannot
  menghilangkan coverage). Smoothing must: without that sel
  singleton zero (n10=0 and/or n01=0) never appear in
  resample, estimator constant, and CI degenerate [N, N] that
  mengklaim kepastian false (e.g.. overlap perfect n11=100,
  n10=n01=0 first giving CI [100, 100]). Smoothing NOT
  menjamin width positive at all case extreme (e.g..
  n11=1, n10=n01=0 remain can degenerate); bendera ci_degenerate
  remain jaring pengamannya. For total large (> 5000)
  penarikan binomial using aproksimasi normal that dibulatkan
  and diklamp; that aproksimasi bootstrap, stated in output.
- Bendera review human (heuristic internal, NOT standar):
  Q > 0.6, Q < -0.6, total canary < 30 (psi/Q from bank sekecil
  that too berisik for is believed, betapa also its calm
  estimate point), n11 < 10, singleton zero (n10=0 or n01=0:
  estimate point n00=0 is limit, not evidence no that
  missed; fraction missed point reported null in there,
  not 0.0 that menyesatkan, and fraction CI-upper null if
  CI degenerate), fraction missed terestimasi > 0.10, fraction
  missed
  tersirat limit on CI (upper-D)/upper > 0.10 (point that
  calm must not menutupi tail on that width -- e.g..
  n11=1000, n10=n01=224, canary 1/1/1/1: point missed 0,033
  but CI-upper menyiratkan ~0.44), width CI relative
  (upper-lower)/point > 1.0, CI degenerate (width zero), psi
  not available, singleton asimetris (ratio
  max(n10,n01)/min(n10,n01) >= 2 -- singleton zero one side
  rasionya not until, reported ratio=null -- and
  |n10-n01|/sqrt(f1) >= 2; below p_i same second pass
  E[n10]=E[n01], become asimetri sebesar that doubting assumption
  Chao factor 4. Threshold old >=3/>=3 too blunt in
  asimetri currently -- simulation calibration (population N=200,
  20000 repetition/regime, seed per regime
  Random(20261213 ^ crc32("probe-asym-<regime>"))): detection
  p_A=0.7/p_B=0.45 rise 43,1% -> 95,6% and p_A=0.7/p_B=0.5
  rise 14,6% -> 78,2%. Flag false <= 1.34% Only at regime
  that disimulasikan that (homogen p=0.5: 0.11%; homogen
  p=0.8: 0.97%; kopula rho=0.6, p=0.5: 1.34%; its all
  N=200) -- not limit universal: conditional at f1 small,
  rate flag false exact Binomial(f1, 0.5) far more high
  and not monoton because diskret (f1=36: 6.52%; f1=4: 12,5%
  from singleton zero 4/0). Flag this gate review, not
  verdict, become cost flag false f1 small is review
  extra), or Chao
  melampaui estimate point in a way material (> 1.05 x point;
  lampauan epsilon indeed is hoped from noise because in
  below homogenitas Chao ~ LP ~ point, become only lampauan
  material that marked as inkonsistensi).

Kejujuran limit (detail references/capture-recapture.md): all
estimator mengasumsikan population closed, chance tangkap that
enough homogen inside pass, and -- for correction psi -- that odds
ratio dependensi at canary equal to at population real.
Assumption last cannot is verified from data observed; canary
that more easy/difficult or berkorelasi different make correction wrong
direction. Chao is limit below expectation two-pass Only in
below p_i that same in second pass (see bullet Chao), not
limit hard per sample and not estimate point. Number in here
is tool triase blind-spot, not evidence count defect actually.

Usage:
  python3 capture_recapture.py estimate --input counts.json
  python3 capture_recapture.py --self-test

Input JSON: {"n11": int, "n10": int, "n01": int,
             "canary": {"c11":..,"c10":..,"c01":..,"c00":..} (optional),
             "bootstrap_reps": int (optional, 100..20000),
             "seed": int (optional)}
Input broken = exit 2 message clean without traceback. Decision
review human NOT error: exit remain 0.
"""
import argparse
import json
import math
import random
import sys

SCHEMA = "capture-recapture/1"
MAX_COUNT = 10 ** 7
MAX_REPS = 20000
MIN_REPS = 100
DEFAULT_REPS = 2000
DEFAULT_SEED = 20261212
Q_DECORRELATION_MAX = 0.6
Q_NEGATIVE_EXTREME_MIN = -0.6
MIN_CANARY_TOTAL = 30
MIN_OVERLAP = 10
MAX_MISSED_FRACTION = 0.10
MAX_CI_REL_WIDTH = 1.0
# Asimetri singleton: below p_i same second pass, conditional
# at f1, n10 ~ Binomial(f1, 0.5), become |n10-n01|/sqrt(f1)
# is z aproksimasi its normal. Ratio >= 2 + z >= 2 =
# asimetri material And not noise sample small (heuristic
# terkalibrasi simulation: detection asimetri currently 78-96% vs
# 15-43% at threshold old >=3/>=3; flag false <= 1.34% only
# regime simulation N=200 in docstring -- f1 small can 6.52%+).
MAX_SINGLETON_ASYMMETRY_RATIO = 2.0
MIN_SINGLETON_ASYMMETRY_Z = 2.0
Z95 = 1.959963984540054
# Chao > point sebesar epsilon is noise ordinary (Chao ~ LP
# below homogenitas); only lampauan material > 5% that
# mark inkonsistensi assumption p_i same / psi (heuristic).
MAX_CHAO_TO_POINT_RATIO = 1.05
BOOTSTRAP_SMOOTHING_ALPHA = 0.5  # Jeffreys, per sel resampling
# Pelebaran log CI bootstrap: persentil BC raw undercover
# at grid width (coverage 0.87-0,997 on 24 scenario canary
# N=50/200/1000, p/rho varying, 300 repetition, bootstrap 300;
# miss dominan side below). Distance log from point to each limit
# dikali 1.3: subset 8 scenario terburuk/healthy (250 repetition,
# bootstrap 500) coverage 0,956-0,992, width relative rise
# ~35-50% -- konservatif disengaja, and width extra triggering
# bendera review width-relative more often (direction safe).
BOOTSTRAP_LOG_WIDEN = 1.3


class InputError(ValueError):
    pass


def _is(v, cls):
    # Check type() exactly: subclass with dunder explode not crash
    # in point validation and not pass as value plain.
    return type(v) is cls


def _count(v, name):
    if not _is(v, int):  # bool is subclass int: type() its reject
        raise InputError(f"{name} must int, not {type(v).__name__}")
    if v < 0 or v > MAX_COUNT:
        raise InputError(f"{name} outside range 0..{MAX_COUNT}: {v}")
    return v


def _check_keys(obj, allowed, required, where):
    if not _is(obj, dict):
        raise InputError(f"{where} must object JSON")
    for k in obj:
        if not _is(k, str):
            raise InputError(f"{where}: key non-string")
        if k not in allowed:
            raise InputError(f"{where}: key not known {k!r}")
    for k in required:
        if k not in obj:
            raise InputError(f"{where}: key must missing {k!r}")


def lincoln_petersen(n11, n10, n01):
    if n11 == 0:
        return None
    return (n11 + n10) * (n11 + n01) / n11


def chapman(n11, n10, n01):
    return ((n11 + n10 + 1) * (n11 + n01 + 1) / (n11 + 1)) - 1.0


def chao_lower_bound(n11, n10, n01):
    """Limit below expectation Chao for TWO pass Bernoulli.

    ASUMSI MUST: each item i have chance tangkap p_i that
    Same in second pass (heterogenitas between-item may; different
    chance between-pass not). Only below assumption that
    E[f1] = sum 2 p_i(1-p_i), E[f2] = sum p_i^2,
    E[n00] = sum (1-p_i)^2, and Cauchy-Schwarz giving
    E[n00] >= (E[f1]/2)^2/E[f2]. Form not terkoreksi
    f1^2/(4*f2) is plug-in f1/f2 observed for
    E[f1]/E[f2]; version bias-corrected below until also
    at f2=0. If p_i different between-pass ketaksamaan collapsed:
    homogen p_A=0.9, p_B=0.1 giving Chao ~2.76 x N true
    (not limit below), and E[n10] != E[n01] -- asimetri
    singleton extreme / Chao far above point therefore
    marked must review in estimate(). Factor denominator 4,
    not 2: factor 2 is Chao1 model Poisson/many-sample
    and at rho=0 bias +25% (melampaui N at ~99% repetition).
    Limit in expectation, not jaminan per sample.
    """
    d = n11 + n10 + n01
    f1 = n10 + n01
    f2 = n11
    return d + f1 * (f1 - 1) / (4.0 * (f2 + 1))


def _log_cell(count, smoothed):
    """log(sel tersmoothing) without float(count) that can overflow.

    math.log receive int giant; correction +0.5 written
    log(c) + log1p(0.5/c) (c > 0) so that sel 10^200 also safe.
    """
    if not smoothed:
        return math.log(count)
    if count == 0:
        return math.log(0.5)
    return math.log(count) + math.log1p(0.5 / count) \
        if count < 10 ** 15 else math.log(count)


def _recip_cell(count, smoothed):
    """1/(sel tersmoothing), safe for int giant (result -> 0)."""
    if count == 0:
        return 2.0  # only called tersmoothing if exists sel zero
    if count > 10 ** 15:
        return 0.0  # below 1e-15, not change SE at precision float
    return 1.0 / (count + (0.5 if smoothed else 0.0))


def canary_psi_q(c11, c10, c01, c00):
    """(psi, yule_q, smoothed). Sel zero -> Haldane-Anscombe +0.5.

    Is calculated in scale log: perkalian directly (a*d)/(b*c)
    overflow/underflow to inf/0 and Q become nan at table canary
    extreme (e.g.. c11=c00=10^154, c10=c01=1 giving psi ~10^308
    that CI-nya overflow in exp; c11=c00=1, c10=c01=10^200
    giving psi underflow 0.0 and log(psi) crash). Q =
    tanh(log psi / 2) always until in [-1, 1]; psi itself
    inf/0.0 only if value in essence outside range float --
    caller must meng-guard psi finite > 0 before using
    log/exp-nya (see _psi_se_ci and estimate()).
    """
    smoothed = 0 in (c11, c10, c01, c00)
    if max(c11, c10, c01, c00) <= MAX_COUNT:
        # Path ordinary: rumus directly exactly like previous
        # (produk <= 1e14, not exists overflow/underflow).
        a, b, c, d = (float(c11), float(c10), float(c01),
                      float(c00))
        if smoothed:
            a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
        return (a * d) / (b * c), (a * d - b * c) / (a * d + b * c), \
            smoothed
    log_psi = (_log_cell(c11, smoothed) + _log_cell(c00, smoothed)
               - _log_cell(c10, smoothed) - _log_cell(c01, smoothed))
    if log_psi > 709.78:  # log(float max) ~ 709,7827
        psi = float("inf")
    elif log_psi < -745.0:
        psi = 0.0
    else:
        psi = math.exp(log_psi)
    q = math.tanh(log_psi / 2.0)
    return psi, q, smoothed


def _psi_se_ci(psi, cells, smoothed):
    """(se_log_psi, ci95|None) delta-method, without crash extreme.

    CI None (not number terklamp karangan) if psi not
    finite > 0 or wrong one limit exp(log psi +- 1.96 SE)
    outside range float: limit that not terwakili must not
    is displayed as number until false. SE remain reported
    if until. `cells` = (c11, c10, c01, c00) raw.
    """
    se = math.sqrt(sum(_recip_cell(c, smoothed) for c in cells))
    if not math.isfinite(se):
        return None, None
    if psi is None or not math.isfinite(psi) or psi <= 0.0:
        return se, None
    log_psi = math.log(psi)
    lo = log_psi - Z95 * se
    hi = log_psi + Z95 * se
    if lo < -745.0 or hi > 709.78:
        return se, None
    return se, [math.exp(lo), math.exp(hi)]


def _binom(rng, n, p):
    if n <= 0 or p <= 0.0:
        return 0
    if p >= 1.0:
        return n
    if n <= 5000:
        return sum(1 for _ in range(n) if rng.random() < p)
    # Aproksimasi normal for total large (stated in output).
    x = rng.gauss(n * p, math.sqrt(n * p * (1.0 - p)))
    return max(0, min(n, int(round(x))))


def _multinomial(rng, counts, alpha=BOOTSTRAP_SMOOTHING_ALPHA,
                 total=None):
    """Multinomial tersmoothing: chance sel comparable counts+alpha.

    Total penarikan sum(counts) in a way default, or `total`
    explicit (bootstrap 4-sel: counts load n00 terestimasi
    float, totalnya round(estimate point) int). alpha > 0
    memungkinkan sel zero appear in resample; without that CI
    degenerate exactly at case limit (singleton zero) that
    most need ketidakpastian stated. That subtracting,
    not delete, degenerasi: case extreme very small
    remain can width-zero and is caught bendera ci_degenerate.
    """
    if total is None:
        total = sum(counts)
    weights = [c + alpha for c in counts]
    out = []
    remaining = total
    remaining_w = sum(weights)
    for w in weights[:-1]:
        p = w / remaining_w if remaining_w > 0 else 0.0
        p = max(0.0, min(1.0, p))
        x = _binom(rng, remaining, p)
        out.append(x)
        remaining -= x
        remaining_w -= w
    out.append(remaining)
    return out


def _percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    idx = q * (len(sorted_vals) - 1)
    lo = int(math.floor(idx))
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def bootstrap_ci(n11, n10, n01, canary, reps, seed):
    """CI 95% deterministic for N_corr / N Chapman.

    Bootstrap FOUR sel: population in-resample as
    (n11, n10, n01, n00_hat) with total round(estimate point),
    not only 3 sel observed bertotal D. Version 3-sel detain
    D remain so that variance n00 missing and CI nominal 95%
    undercover (80-92% at simulation calibration rho/p varying,
    N=200, C=200). Coverage version 4-sel persentil
    bias-corrected BC raw at grid width: 0.87-0,997
    (24 scenario canary N=50/200/1000, 300 repetition/scenario,
    bootstrap 300) -- claim old 92,4-94,4% only 4 scenario
    calibration and not valid general. Therefore limit
    persentil dilebarkan in scale log from point with factor
    1.3 (BOOTSTRAP_LOG_WIDEN): subset scenario terburuk/healthy
    coverage 0,956-0,992 (250 repetition, bootstrap 500), width
    rise ~35-50%. Persentil plain remain used in limit
    n00_hat=0 before pelebaran. Without canary n00_hat from
    Chapman (assumption independensi remain: dependensi without canary
    is bias, not variance, and not fixed bootstrap
    which also -- bendera psi_not_available remain must review).
    Limit below diklamp to D observed: N true >= D always,
    become klamp not menghilangkan coverage.
    """
    # Cap/validation in API directly, not only estimate():
    # reps giant from caller internal must not
    # menggantung process, count not valid must not
    # crash arithmetic senyap.
    n11 = _count(n11, "n11")
    n10 = _count(n10, "n10")
    n01 = _count(n01, "n01")
    if n11 + n10 + n01 == 0:
        raise InputError("bootstrap_ci: all count zero")
    if not _is(reps, int) or not (MIN_REPS <= reps <= MAX_REPS):
        raise InputError(
            f"bootstrap_ci: reps must int {MIN_REPS}..{MAX_REPS}")
    if not _is(seed, int) or abs(seed) > 10 ** 18:
        raise InputError(
            "bootstrap_ci: seed must int |seed| <= 10^18")
    if canary is not None:
        _check_keys(canary, {"c11", "c10", "c01", "c00"},
                    {"c11", "c10", "c01", "c00"}, "canary")
        canary = {k: _count(canary[k], f"canary.{k}")
                  for k in ("c11", "c10", "c01", "c00")}
        if sum(canary.values()) == 0:
            raise InputError("bootstrap_ci: canary all zero")
    rng = random.Random(seed)
    observed = n11 + n10 + n01
    canary_counts = None
    if canary is not None:
        canary_counts = [canary["c11"], canary["c10"],
                         canary["c01"], canary["c00"]]
        psi_hat, _q, _s = canary_psi_q(*canary_counts)
        n00_hat = psi_hat * n10 * n01 / max(1, n11)
    else:
        n00_hat = max(0.0, chapman(n11, n10, n01) - observed)
    cells = [n11, n10, n01, n00_hat]
    total = int(round(observed + n00_hat))
    approx = (total > 5000
              or (canary_counts is not None and sum(canary_counts) > 5000))
    vals = []
    for _ in range(reps):
        b11, b10, b01, _b00 = _multinomial(rng, cells, total=total)
        d = b11 + b10 + b01
        if canary_counts is not None:
            c11, c10, c01, c00 = _multinomial(rng, canary_counts)
            psi, _q, _s = canary_psi_q(c11, c10, c01, c00)
            vals.append(d + psi * b10 * b01 / max(1, b11))
        else:
            vals.append(chapman(b11, b10, b01))
    vals.sort()
    # Persentil bias-corrected (BC, akselerasi 0): estimator
    # tilted and miss persentil plain dominan in side on;
    # z0 shift level persentil matching fraction resample in
    # below point. Fraction diklamp so that z0 until at case
    # degenerate (all resample in one side point).
    point = observed + n00_hat
    at_boundary = n00_hat <= 0.0
    if at_boundary:
        # Limit parameter (singleton zero): point = D, distribusi
        # resample menumpuk in limit and geseran BC can
        # menyempitkan interval limit until almost/until
        # degenerate [D, D] (observed at overlap perfect).
        # In limit this use persentil plain, and method in
        # below its state as is (not BC). Its case
        # already must review human through singleton_zero.
        alpha_lo, alpha_hi = 0.025, 0.975
    else:
        frac_below = sum(1 for v in vals if v < point) / len(vals)
        frac_below = min(max(frac_below, 0.5 / len(vals)),
                         1.0 - 0.5 / len(vals))
        z0 = _norm_ppf(frac_below)
        z95 = 1.959963984540054
        alpha_lo = 0.5 * (1.0 + math.erf((2.0 * z0 - z95)
                                         / math.sqrt(2.0)))
        alpha_hi = 0.5 * (1.0 + math.erf((2.0 * z0 + z95)
                                         / math.sqrt(2.0)))
    raw_lo = _percentile(vals, alpha_lo)
    raw_hi = _percentile(vals, alpha_hi)
    # Pelebaran log from point (see BOOTSTRAP_LOG_WIDEN):
    # only melebarkan, never menyempitkan; limit below
    # remain diklamp to D observed, point always inside CI.
    if point > 0 and 0 < raw_lo < point:
        wide_lo = point * math.exp(
            -BOOTSTRAP_LOG_WIDEN * math.log(point / raw_lo))
    else:
        wide_lo = raw_lo
    if point > 0 and raw_hi > point:
        wide_hi = point * math.exp(
            BOOTSTRAP_LOG_WIDEN * math.log(raw_hi / point))
    else:
        wide_hi = raw_hi
    return {
        "lower95": min(point, max(float(observed), wide_lo)),
        "upper95": max(point, float(observed), wide_hi),
        "reps": reps,
        "seed": seed,
        # Method honest per branch: in limit n00_hat=0 that
        # used persentil plain, become do not claim BC in there.
        "method": ("bootstrap multinomial 4-sel (including n00 "
                   "terestimasi, total=round(point)) tersmoothing "
                   "Jeffreys +0.5/sel, "
                   + ("persentil plain in limit n00_hat=0 "
                      "(geseran BC not used), "
                      if at_boundary else
                      "persentil bias-corrected "
                      "(BC akselerasi 0), ")
                   + ("aproksimasi normal binomial "
                      "for total > 5000, " if approx else
                      "exact per item, ")
                   + "dilebarkan log x1,3 from point, "
                   "lower diklamp to D observed"),
        "smoothing_alpha_per_cell": BOOTSTRAP_SMOOTHING_ALPHA,
        "target": "N_corr" if canary is not None else "N_chapman",
        "cells_resampled": 4,
        "n00_hat_resampled": n00_hat,
    }


def estimate(payload):
    _check_keys(payload,
                {"n11", "n10", "n01", "canary", "bootstrap_reps", "seed"},
                {"n11", "n10", "n01"}, "input")
    n11 = _count(payload["n11"], "n11")
    n10 = _count(payload["n10"], "n10")
    n01 = _count(payload["n01"], "n01")
    if n11 + n10 + n01 == 0:
        raise InputError("all count zero: no that observed")
    reps = payload.get("bootstrap_reps", DEFAULT_REPS)
    if not _is(reps, int) or not (MIN_REPS <= reps <= MAX_REPS):
        raise InputError(
            f"bootstrap_reps must int {MIN_REPS}..{MAX_REPS}")
    seed = payload.get("seed", DEFAULT_SEED)
    if not _is(seed, int) or abs(seed) > 10 ** 18:
        raise InputError("seed must int with |seed| <= 10^18")
    canary = payload.get("canary")
    psi = q = None
    smoothed = False
    if canary is not None:
        _check_keys(canary, {"c11", "c10", "c01", "c00"},
                    {"c11", "c10", "c01", "c00"}, "canary")
        canary = {k: _count(canary[k], f"canary.{k}")
                  for k in ("c11", "c10", "c01", "c00")}
        if sum(canary.values()) == 0:
            raise InputError("canary all zero")
        psi, q, smoothed = canary_psi_q(
            canary["c11"], canary["c10"], canary["c01"], canary["c00"])
        if not math.isfinite(psi) or psi <= 0.0:
            # Not terjangkau through cap _count currently (psi
            # terkurung 1e-14..4e14), but guard this that
            # make log/exp below and n00_corr never
            # crash / mengeluarkan inf-nan if cap change:
            # reject tidy, do not keluarkan number not until.
            raise InputError(
                "psi canary outside range float until "
                f"(psi={psi!r}); table canary too extreme")
    # SE(log psi) delta-method on sel that equal to that
    # used psi (tersmoothing +0.5 if exists sel zero).
    # Reported, NOT dijadikan gate review (see
    # docstring: flag SE make review ~100% without menolong
    # mismatch canary). _psi_se_ci meng-guard psi finite > 0
    # and limit exp: CI None if not terwakili float, not
    # OverflowError / log(0).
    psi_se_log = psi_ci95 = None
    if canary is not None:
        psi_se_log, psi_ci95 = _psi_se_ci(
            psi,
            tuple(canary[k] for k in ("c11", "c10", "c01", "c00")),
            smoothed)

    observed = n11 + n10 + n01
    lp = lincoln_petersen(n11, n10, n01)
    chap = chapman(n11, n10, n01)
    chao = chao_lower_bound(n11, n10, n01)
    n00_corr = n_corr = None
    if psi is not None:
        n00_corr = psi * n10 * n01 / max(1, n11)
        n_corr = observed + n00_corr
    ci = bootstrap_ci(n11, n10, n01, canary, reps, seed)
    point = n_corr if n_corr is not None else chap
    # Singleton zero: point n00=0 is value limit parameter,
    # fraction missed point 0.0 will readable "no that
    # missed" -- report null + note, not 0.0.
    if n10 == 0 or n01 == 0:
        missed_fraction = None
        missed_fraction_note = (
            "null: singleton zero (n10=0 or n01=0), estimate "
            "point n00=0 is value limit parameter, not "
            "evidence fraction missed 0 -- read "
            "estimated_missed_fraction_ci_upper and reason "
            "singleton_nol")
    else:
        missed_fraction = max(
            0.0, (point - observed) / point) if point > 0 else None
        missed_fraction_note = None
    canary_total = sum(canary.values()) if canary is not None else None
    # Fraction missed that tersirat if N sebesar limit on CI:
    # tail on, not point, that determine whether blind-spot
    # large still consistent with data.
    ci_upper = ci["upper95"]
    # CI degenerate (upper <= lower): fraction tersirat 0.0 same
    # menyesatkannya -- null, bendera ci_degenerate that bicara.
    missed_fraction_ci_upper = (
        max(0.0, (ci_upper - observed) / ci_upper)
        if ci_upper is not None and ci_upper > ci["lower95"]
        else None)

    # Asimetri singleton structured (reported any
    # flag-nya). Singleton zero one side: ratio in essence not
    # until (>= threshold) and z = |n10-n01|/sqrt(f1) remain
    # terdefinisi, become flagged follow z -- e.g.. n10=100,
    # n01=0 giving z=10 and MUST flagged, not flagged=false
    # like first. Ratio reported None in there (inf not
    # JSON valid; allow_nan=False in main). Second singleton zero:
    # f1=0, no evidence asimetri, flagged False (remain
    # must review through singleton_zero).
    if n10 > 0 and n01 > 0:
        singleton_asymmetry = {
            "ratio": max(n10, n01) / min(n10, n01),
            "z": abs(n10 - n01) / math.sqrt(n10 + n01),
        }
        singleton_asymmetry["flagged"] = (
            singleton_asymmetry["ratio"]
            >= MAX_SINGLETON_ASYMMETRY_RATIO
            and singleton_asymmetry["z"]
            >= MIN_SINGLETON_ASYMMETRY_Z)
    elif n10 + n01 > 0:
        _z_nol = abs(n10 - n01) / math.sqrt(n10 + n01)
        singleton_asymmetry = {
            "ratio": None, "z": _z_nol,
            "flagged": _z_nol >= MIN_SINGLETON_ASYMMETRY_Z}
    else:
        singleton_asymmetry = {"ratio": None, "z": None,
                               "flagged": False}

    reasons = []
    if n11 == 0:
        reasons.append("overlap_zero: n11=0, Lincoln-Petersen not "
                       "terdefinisi and correction using max(1,n11)")
    elif n11 < MIN_OVERLAP:
        reasons.append(f"overlap_small: n11={n11} < {MIN_OVERLAP}")
    if n10 == 0 or n01 == 0:
        # Estimate point n00=0 in limit parameter: zero singleton
        # observed not evidence zero that missed (korelasi positive
        # that not measured can hide n00 large in back
        # overlap perfect). CI tersmoothing its ordinary not
        # degenerate in here (not dijamin: case very small
        # remain can width-zero, is caught ci_degenerate), but
        # decision must not pass without human.
        reasons.append(
            f"singleton_zero: n10={n10}, n01={n01}; estimate point "
            "n00=0 is value limit, not evidence blind-spot zero")
    # Assumption p_i same second pass (requirement Chao factor 4) menyiratkan
    # E[n10]=E[n01]. Asimetri singleton extreme is evidence
    # observed melawan assumption that (e.g.. p_A=0.9, p_B=0.1 giving
    # ratio expectation 81 and Chao ~2.76 x N). Singleton zero
    # one side including: rasionya not until and z-nya that
    # determine flag (beside singleton_zero above).
    if singleton_asymmetry["flagged"]:
        asym_ratio = singleton_asymmetry["ratio"]
        asym_z = singleton_asymmetry["z"]
        _rasio_txt = (f"{asym_ratio:.2f}" if asym_ratio is not None
                      else "inf (singleton zero)")
        reasons.append(
            f"singleton_asimetris_extreme: n10={n10}, "
            f"n01={n01}, ratio={_rasio_txt} >= "
            f"{MAX_SINGLETON_ASYMMETRY_RATIO} and "
            f"|n10-n01|/sqrt(f1)={asym_z:.2f} >= "
            f"{MIN_SINGLETON_ASYMMETRY_Z}; below p_i same "
            "second pass E[n10]=E[n01], become assumption Chao "
            "factor 4 is doubted (chance tangkap different "
            "between-pass) and Chao must not read as "
            "limit below without review human")
    # Limit below expectation that far melampaui estimate point
    # is inkonsistensi internal: wrong one assumption (p_i same
    # second pass for Chao, or psi/independensi for point)
    # wrong. Margin 5%: lampauan epsilon is noise ordinary
    # because Chao ~ LP ~ point below homogenitas.
    if point > 0 and chao > MAX_CHAO_TO_POINT_RATIO * point:
        reasons.append(
            f"chao_exceed_estimate_point: Chao={chao:.2f} > "
            f"{MAX_CHAO_TO_POINT_RATIO} x estimate point="
            f"{point:.2f} (ratio {chao / point:.3f}); limit "
            "below expectation Chao not consistent with point "
            "-- check p_i different between-pass (assumption Chao factor "
            "4) or psi that not mewakili population")
    decorrelation_insufficient = q is not None and q > Q_DECORRELATION_MAX
    if decorrelation_insufficient:
        reasons.append(
            f"decorrelation_insufficient: Yule Q={q:.3f} > "
            f"{Q_DECORRELATION_MAX} at canary; two pass too "
            "berkorelasi for is believed independent")
    negative_dependence_extreme = (
        q is not None and q < Q_NEGATIVE_EXTREME_MIN)
    if negative_dependence_extreme:
        reasons.append(
            f"negative_dependence_extreme: Yule Q={q:.3f} < "
            f"{Q_NEGATIVE_EXTREME_MIN} at canary; psi << 1 "
            "mengecilkan n00 terkoreksi almost to zero and not "
            "may is believed without review human")
    if canary_total is not None and canary_total < MIN_CANARY_TOTAL:
        reasons.append(
            f"canary_small: total canary={canary_total} < "
            f"{MIN_CANARY_TOTAL}; psi/Q from bank sekecil that "
            "too berisik for is believed")
    if (missed_fraction is not None
            and missed_fraction > MAX_MISSED_FRACTION):
        reasons.append(
            f"fraksi_terlewat_terestimasi={missed_fraction:.3f} > "
            f"{MAX_MISSED_FRACTION}")
    if (missed_fraction_ci_upper is not None
            and missed_fraction_ci_upper > MAX_MISSED_FRACTION):
        reasons.append(
            "fraksi_terlewat_tersirat_CI_upper="
            f"{missed_fraction_ci_upper:.3f} > "
            f"{MAX_MISSED_FRACTION}; limit on CI still consistent "
            "with blind-spot large although estimate point calm")
    rel_width = ((ci["upper95"] - ci["lower95"]) / point
                 if point > 0 else float("inf"))
    if rel_width > MAX_CI_REL_WIDTH:
        reasons.append(f"lebar_CI_relatif={rel_width:.3f} > "
                       f"{MAX_CI_REL_WIDTH}")
    if ci["upper95"] <= ci["lower95"]:
        # Jaring pengaman: CI width-zero never may pass
        # as kepastian, any its cause (e.g.. psi very
        # small so that variation resample below precision float).
        reasons.append("ci_degenerate: width CI bootstrap zero")
    if psi is None:
        reasons.append("psi_not_available: without bank canary, "
                       "dependensi between-pass not measured; "
                       "LP/Chapman mengasumsikan independensi")
    return {
        "schema": SCHEMA,
        "counts": {"n11": n11, "n10": n10, "n01": n01,
                   "observed": observed},
        "canary": canary,
        "canary_total": canary_total,
        "n_lincoln_petersen": lp,
        "n_chapman": chap,
        "n_chao_lower_bound": chao,
        "n00_chao_lower_bound": chao - observed,
        "n_chao_expectation_lower_bound": chao,
        "chao_bound_kind": ("batas_bawah_ekspektasi_dua_pass: "
                            "D + f1(f1-1)/(4(f2+1)), plug-in from "
                            "E[n00] >= (E[f1]/2)^2/E[f2]; Only "
                            "valid if p_i same in second pass "
                            "(heterogenitas between-item may, "
                            "different between-pass not -- p_A=0.9/"
                            "p_B=0.1 giving Chao ~2.76 x N); "
                            "not limit hard per sample (at "
                            "rho=0 remain above N true "
                            "~47-54% repetition because noise "
                            "sampling)"),
        "psi_canary_odds_ratio": psi,
        "psi_se_log": psi_se_log,
        "psi_ci95": psi_ci95,
        "psi_se_note": ("SE(log psi) delta-method and CI95 psi "
                        "reported for read ketidakpastian "
                        "psi; not gate review human"
                        if psi is not None else None),
        "singleton_asymmetry": singleton_asymmetry,
        "psi_smoothed_haldane_anscombe": smoothed if psi is not None else None,
        "yule_q_canary": q,
        "decorrelation_insufficient": decorrelation_insufficient,
        "negative_dependence_extreme": negative_dependence_extreme,
        "n00_corrected": n00_corr,
        "n_corrected": n_corr,
        "point_estimate": point,
        "point_estimate_kind": ("psi_corrected" if n_corr is not None
                                else "chapman"),
        "estimated_missed_fraction": missed_fraction,
        "estimated_missed_fraction_note": missed_fraction_note,
        "estimated_missed_fraction_ci_upper":
            missed_fraction_ci_upper,
        "bootstrap_ci95": ci,
        "human_review_required": bool(reasons),
        "human_review_reasons": reasons,
        "thresholds_heuristic_internal": {
            "yule_q_max": Q_DECORRELATION_MAX,
            "yule_q_min": Q_NEGATIVE_EXTREME_MIN,
            "min_canary_total": MIN_CANARY_TOTAL,
            "min_overlap": MIN_OVERLAP,
            "max_missed_fraction": MAX_MISSED_FRACTION,
            "max_missed_fraction_ci_upper": MAX_MISSED_FRACTION,
            "max_ci_relative_width": MAX_CI_REL_WIDTH,
            "max_singleton_asymmetry_ratio":
                MAX_SINGLETON_ASYMMETRY_RATIO,
            "min_singleton_asymmetry_z": MIN_SINGLETON_ASYMMETRY_Z,
            "max_chao_to_point_ratio": MAX_CHAO_TO_POINT_RATIO,
        },
        "caveat": ("Correction psi mengasumsikan odds ratio dependensi "
                   "canary equal to population real; assumption this "
                   "not verified from data observed. Chao "
                   "is limit below expectation two-pass only "
                   "below p_i that same in second pass, not "
                   "limit hard per sample. CI bootstrap 4-sel "
                   "persentil BC raw coverage 0.87-0,997 at "
                   "grid width (24 scenario canary "
                   "N=50/200/1000, 300 repetition/scenario, "
                   "bootstrap 300; claim old 92,4-94,4% only "
                   "4 scenario), therefore limit dilebarkan "
                   "log x1,3 from point: subset 8 scenario "
                   "terburuk/healthy coverage 0,956-0,992 (250 "
                   "repetition, bootstrap 500), width rise "
                   "~35-50%. Dependensi without canary remain "
                   "bias not tercover. Fraction missed point "
                   "null at singleton zero and fraction CI-upper "
                   "null at CI degenerate (not 0.0). Threshold "
                   "review is heuristic internal, not "
                   "standar."),
    }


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


def _simulate_counts(rng, n_true, rho, p=0.5):
    """Detection two pass, korelasi laten Gaussian rho, marjinal p.

    Threshold z for p=0.5 is 0; for p general used aproksimasi
    invers normal Acklam so that stdlib only.
    """
    thr = _norm_ppf(1.0 - p)
    s = math.sqrt(max(0.0, 1.0 - rho * rho))
    c = [0, 0, 0, 0]  # 11, 10, 01, 00
    for _ in range(n_true):
        z1 = rng.gauss(0.0, 1.0)
        z2 = rho * z1 + s * rng.gauss(0.0, 1.0)
        a = z1 > thr
        b = z2 > thr
        c[0 if a and b else 1 if a else 2 if b else 3] += 1
    return c


def _norm_ppf(p):
    # Aproksimasi rasional Acklam, |error| < 1.15e-9 in (0.1).
    if not 0.0 < p < 1.0:
        raise InputError("p outside (0.1)")
    a = [-3.969683028665376e+01, 2.209460984245205e+02,
         -2.759285984469534e+02, 1.383577518672690e+02,
         -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02,
         -1.556989798598866e+02, 6.680131188771972e+01,
         -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01,
         -2.400758277161838e+00, -2.549732539343734e+00,
         4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01,
         2.445134137142996e+00, 3.754408661907416e+00]
    plow, phigh = 0.02425, 1 - 0.02425
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4])
                * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q
                                 + d[3]) * q + 1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q
                  + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q
                                            + d[2]) * q + d[3]) * q + 1)
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4])
            * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r
                                  + b[3]) * r + b[4]) * r + 1)


def self_test():
    checks = []

    def check(name, cond, detail=None):
        if not cond:
            raise AssertionError(f"{name} :: {detail!r}")
        checks.append(name)

    # Rumus hand: n11=40,n10=10,n01=10 -> LP=50*50/40=62.5
    check("LP hand", lincoln_petersen(40, 10, 10) == 62.5)
    check("Chapman hand",
          abs(chapman(40, 10, 10) - (51 * 51 / 41 - 1)) < 1e-12)
    # Chao two-pass factor 4 (not Chao1 factor 2):
    # 60 + 20*19/(4*41); form not terkoreksi f1^2/(4*f2).
    check("Chao hand factor 4",
          abs(chao_lower_bound(40, 10, 10)
              - (60 + 20 * 19 / (4 * 41))) < 1e-12)
    check("Chao >= observed", chao_lower_bound(3, 50, 50) >= 103)
    _chao_kind = estimate(
        {"n11": 40, "n10": 10, "n01": 10,
         "bootstrap_reps": 100})["chao_bound_kind"]
    check("Chao label limit expectation + assumption p_i same in output",
          "batas_bawah_ekspektasi_dua_pass" in _chao_kind
          and "p_i same in second pass" in _chao_kind
          and "(E[f1]/2)^2/E[f2]" in _chao_kind, _chao_kind)
    psi, q, sm = canary_psi_q(30, 10, 10, 30)
    check("psi hand", psi == 9.0 and abs(q - 0.8) < 1e-12 and not sm,
          (psi, q, sm))
    psi0, q0, sm0 = canary_psi_q(10, 0, 5, 10)
    check("psi sel zero dismoothing", sm0 and math.isfinite(psi0)
          and -1 < q0 < 1, (psi0, q0))
    # B1 EGM: table canary extreme must not crash psi_ci95.
    # (a) c11=c00=10^154, c10=c01=1: psi ~1e308 until, but
    # limit on exp(log psi + 1.96 SE) overflow -> CI None,
    # Q ~ 1, SE until; estimate() reject tidy through cap.
    _psi_a, _q_a, _ = canary_psi_q(10 ** 154, 1, 1, 10 ** 154)
    _se_a, _ci_a = _psi_se_ci(_psi_a, (10 ** 154, 1, 1, 10 ** 154),
                              False)
    check("canary extreme psi~1e308: CI None, not OverflowError",
          math.isfinite(_psi_a) and _psi_a > 1e300
          and _q_a == 1.0 and math.isfinite(_se_a)
          and _ci_a is None, (_psi_a, _q_a, _se_a, _ci_a))
    # (b) c11=c00=1, c10=c01=10^200: psi underflow 0.0 --
    # log(0) first crash; now Q ~ -1 and CI None.
    _psi_b, _q_b, _ = canary_psi_q(1, 10 ** 200, 10 ** 200, 1)
    _se_b, _ci_b = _psi_se_ci(_psi_b, (1, 10 ** 200, 10 ** 200, 1),
                              False)
    check("canary extreme psi underflow 0: CI None, not log(0)",
          _psi_b == 0.0 and _q_b == -1.0
          and math.isfinite(_se_b) and _ci_b is None,
          (_psi_b, _q_b, _se_b, _ci_b))
    for _can in ({"c11": 10 ** 154, "c10": 1, "c01": 1,
                  "c00": 10 ** 154},
                 {"c11": 1, "c10": 10 ** 200, "c01": 10 ** 200,
                  "c00": 1}):
        try:
            estimate({"n11": 50, "n10": 10, "n01": 10,
                      "canary": _can, "bootstrap_reps": 100})
        except InputError:
            pass
        else:
            raise AssertionError(
                f"canary extreme pass estimate: {_can!r}")

    out = estimate({"n11": 40, "n10": 10, "n01": 10,
                    "canary": {"c11": 30, "c10": 10, "c01": 10,
                               "c00": 30},
                    "bootstrap_reps": 500, "seed": 7})
    check("n00_corr rumus", abs(out["n00_corrected"]
                                - 9.0 * 10 * 10 / 40) < 1e-12, out)
    check("Q>0.6 flag decorrelation",
          out["decorrelation_insufficient"] is True
          and out["human_review_required"] is True)
    out2 = estimate({"n11": 40, "n10": 10, "n01": 10,
                     "canary": {"c11": 30, "c10": 10, "c01": 10,
                                "c00": 30},
                     "bootstrap_reps": 500, "seed": 7})
    check("bootstrap deterministic",
          out["bootstrap_ci95"] == out2["bootstrap_ci95"])
    check("CI mengapit point in a way rough",
          out["bootstrap_ci95"]["lower95"] <= out["point_estimate"] * 1.2
          and out["bootstrap_ci95"]["upper95"]
          >= out["point_estimate"] * 0.8, out["bootstrap_ci95"])
    # Pelebaran log x1,3: CI load point and method
    # its state (coverage BC raw 0.87-0,997 in grid
    # width; terlebar 0,956-0,992 in subset calibration).
    check("CI bootstrap dilebarkan log x1,3 + point inside",
          out["bootstrap_ci95"]["lower95"]
          <= out["point_estimate"]
          <= out["bootstrap_ci95"]["upper95"]
          and "x1,3" in out["bootstrap_ci95"]["method"],
          out["bootstrap_ci95"])
    check("CI width positive",
          out["bootstrap_ci95"]["upper95"]
          > out["bootstrap_ci95"]["lower95"])

    # Edge n11=0: LP null, not crash, must review.
    edge = estimate({"n11": 0, "n10": 12, "n01": 9,
                     "canary": {"c11": 20, "c10": 10, "c01": 10,
                                "c00": 20},
                     "bootstrap_reps": 200, "seed": 3})
    check("n11=0 LP null", edge["n_lincoln_petersen"] is None)
    check("n11=0 correction max(1,n11)",
          abs(edge["n00_corrected"] - 4.0 * 12 * 9 / 1) < 1e-9, edge)
    check("n11=0 review human", edge["human_review_required"])
    check("n11=0 Chao until", math.isfinite(edge["n_chao_lower_bound"]))

    # Without canary: psi null, reason explicit, point = Chapman.
    noc = estimate({"n11": 80, "n10": 20, "n01": 20,
                    "bootstrap_reps": 200, "seed": 1})
    check("without canary psi null", noc["psi_canary_odds_ratio"] is None
          and noc["n_corrected"] is None
          and noc["point_estimate_kind"] == "chapman")
    check("without canary reason psi",
          any("psi_tidak_tersedia" in r
              for r in noc["human_review_reasons"]))

    # Regression EGM: overlap perfect n10=n01=0 must not giving
    # CI degenerate [100,100] and human_review false. Canary psi=1
    # (Q=0) so that no reason review other that menutupi.
    perfect = estimate({"n11": 100, "n10": 0, "n01": 0,
                        "canary": {"c11": 25, "c10": 25, "c01": 25,
                                   "c00": 25},
                        "bootstrap_reps": 500, "seed": 1})
    check("overlap perfect CI not degenerate",
          perfect["bootstrap_ci95"]["upper95"]
          > perfect["bootstrap_ci95"]["lower95"] >= 100.0, perfect)
    check("overlap perfect must review singleton_zero",
          perfect["human_review_required"] is True
          and any("singleton_nol" in r
                  for r in perfect["human_review_reasons"]), perfect)
    # One side singleton zero same its degenerate before smoothing.
    one_sided = estimate({"n11": 100, "n10": 0, "n01": 20,
                          "canary": {"c11": 25, "c10": 25, "c01": 25,
                                     "c00": 25},
                          "bootstrap_reps": 500, "seed": 1})
    check("singleton one side CI not degenerate + review",
          one_sided["bootstrap_ci95"]["upper95"]
          > one_sided["bootstrap_ci95"]["lower95"]
          and one_sided["human_review_required"] is True
          and any("singleton_nol" in r
                  for r in one_sided["human_review_reasons"]),
          one_sided)
    # Without canary also CI overlap perfect not degenerate.
    perfect_nc = estimate({"n11": 100, "n10": 0, "n01": 0,
                           "bootstrap_reps": 500, "seed": 1})
    check("overlap perfect without canary CI not degenerate",
          perfect_nc["bootstrap_ci95"]["upper95"]
          > perfect_nc["bootstrap_ci95"]["lower95"], perfect_nc)
    # Method honest in limit: n00_hat=0 using persentil plain,
    # become method must not mengklaim bias-corrected; outside
    # limit claim BC indeed that used.
    check("method CI honest in limit n00_hat=0 (plain, not BC)",
          "persentil plain in limit n00_hat=0"
          in perfect["bootstrap_ci95"]["method"]
          and "bias-corrected"
          not in perfect["bootstrap_ci95"]["method"]
          and "persentil bias-corrected"
          in out["bootstrap_ci95"]["method"],
          (perfect["bootstrap_ci95"]["method"],
           out["bootstrap_ci95"]["method"]))
    # Claim degenerate dilonggarkan: smoothing not menjamin
    # width positive -- n11=1 overlap perfect remain degenerate
    # and must caught bendera ci_degenerate.
    tiny = estimate({"n11": 1, "n10": 0, "n01": 0,
                     "canary": {"c11": 25, "c10": 25, "c01": 25,
                                "c00": 25},
                     "bootstrap_reps": 500, "seed": 1})
    check("case very small CI can degenerate + caught flag",
          tiny["bootstrap_ci95"]["upper95"]
          <= tiny["bootstrap_ci95"]["lower95"]
          and tiny["human_review_required"] is True
          and any("ci_degenerat" in r
                  for r in tiny["human_review_reasons"]), tiny)
    # Fraction missed degenerate not 0.0: singleton zero ->
    # point null + note; CI degenerate -> CI-upper null.
    # Control healthy remain number.
    check("fraction missed degenerate null, not 0.0",
          perfect["estimated_missed_fraction"] is None
          and perfect["estimated_missed_fraction_note"]
          and perfect["estimated_missed_fraction_ci_upper"]
          is not None
          and tiny["estimated_missed_fraction"] is None
          and tiny["estimated_missed_fraction_ci_upper"] is None
          and out["estimated_missed_fraction"] is not None
          and out["estimated_missed_fraction_note"] is None,
          (perfect["estimated_missed_fraction"],
           tiny["estimated_missed_fraction_ci_upper"]))
    # Caveat JSON not stale: grid width + pelebaran aktual,
    # not claim 92,4-94,4% as calibration valid.
    check("caveat JSON coverage grid/pelebaran aktual",
          "0,87-0,997" in out["caveat"]
          and "0,956-0,992" in out["caveat"]
          and "log x1,3" in out["caveat"]
          and "terkalibrasi 92,4-94,4%" not in out["caveat"],
          out["caveat"])

    # Regression B1 EGM: p_i different between-pass meruntuhkan Chao
    # factor 4. Count expectation homogen p_A=0.9, p_B=0.1,
    # N=1000: n11=90, n10=810, n01=10, n00=90. Point psi=1
    # exact 1000, but Chao=2755 (~2.76 x N) -- not limit
    # below. Second bendera new must lit.
    asym = estimate({"n11": 90, "n10": 810, "n01": 10,
                     "canary": {"c11": 25, "c10": 25, "c01": 25,
                                "c00": 25},
                     "bootstrap_reps": 200, "seed": 1})
    check("regression p_A=0.9/p_B=0.1 Chao collapsed + second flag",
          asym["point_estimate"] == 1000.0
          and asym["n_chao_lower_bound"] == 2755.0
          and asym["human_review_required"] is True
          and any("singleton_asimetris_ekstrem" in r
                  for r in asym["human_review_reasons"])
          and any("chao_melebihi_estimasi_titik" in r
                  for r in asym["human_review_reasons"]), asym)
    # Chao > point material without asimetri: psi=0.25 (Q=-0.6,
    # not extreme) mengecilkan point far below Chao
    # simetris; only flag Chao that lit from pair new.
    chao_only = estimate(
        {"n11": 100, "n10": 100, "n01": 100,
         "canary": {"c11": 10, "c10": 20, "c01": 20, "c00": 10},
         "bootstrap_reps": 500, "seed": 1})
    check("Chao >> point simetris flag chao_exceed only",
          chao_only["n_chao_lower_bound"]
          > 1.05 * chao_only["point_estimate"]
          and any("chao_melebihi_estimasi_titik" in r
                  for r in chao_only["human_review_reasons"])
          and not any("singleton_asimetris_ekstrem" in r
                      for r in chao_only["human_review_reasons"]),
          chao_only)
    # Control negative margin: Chao melampaui point sebesar
    # epsilon (ratio 1,000005, noise ordinary Chao ~ point) and
    # singleton simetris must not flagged / must review.
    eps = estimate({"n11": 1000, "n10": 10, "n01": 10,
                    "canary": {"c11": 9, "c10": 10, "c01": 10,
                               "c00": 10},
                    "bootstrap_reps": 500, "seed": 1})
    check("Chao > point epsilon not flagged (margin 5%)",
          eps["point_estimate"] < eps["n_chao_lower_bound"]
          < 1.05 * eps["point_estimate"]
          and eps["human_review_required"] is False
          and eps["human_review_reasons"] == [], eps)

    # Regression: point calm menutupi tail on + canary mungil.
    # n11=1000, n10=n01=224, canary 1/1/1/1 -> psi=1, Q=0, point
    # missed 0,033 and width CI relative < 1, become first pass
    # without review even though CI-upper menyiratkan ~0.44 missed
    # and psi diestimasi from total canary 4.
    reg = estimate({"n11": 1000, "n10": 224, "n01": 224,
                    "canary": {"c11": 1, "c10": 1, "c01": 1, "c00": 1},
                    "bootstrap_reps": 500})
    check("regression canary 1/1/1/1 must review (canary_small + "
          "CI-upper)",
          reg["human_review_required"] is True
          and reg["canary_total"] == 4
          and reg["estimated_missed_fraction"] < 0.10
          and reg["estimated_missed_fraction_ci_upper"] > 0.10
          and any("canary_kecil" in r
                  for r in reg["human_review_reasons"])
          and any("fraksi_terlewat_tersirat_CI_upper" in r
                  for r in reg["human_review_reasons"]), reg)
    # Isolation canary_small: total 29, all signal other calm.
    small_canary = estimate(
        {"n11": 1000, "n10": 10, "n01": 10,
         "canary": {"c11": 7, "c10": 7, "c01": 7, "c00": 8},
         "bootstrap_reps": 500, "seed": 1})
    check("canary total 29 flag canary_small only",
          small_canary["human_review_required"] is True
          and len(small_canary["human_review_reasons"]) == 1
          and "canary_kecil" in small_canary["human_review_reasons"][0],
          small_canary)
    # Limit: total canary exact 30 and signal other calm -> pass
    # (flag new must not over-flag case healthy).
    canary30 = estimate(
        {"n11": 1000, "n10": 10, "n01": 10,
         "canary": {"c11": 8, "c10": 7, "c01": 7, "c00": 8},
         "bootstrap_reps": 500, "seed": 1})
    check("canary total 30 calm not flagged",
          canary30["human_review_required"] is False
          and canary30["human_review_reasons"] == [], canary30)
    # Isolation CI-upper: canary total 40 (>= 30), point missed
    # 0,033, width CI relative far < 1, but CI-upper
    # menyiratkan > 0.10 missed.
    ci_upper_case = estimate(
        {"n11": 1000, "n10": 224, "n01": 224,
         "canary": {"c11": 10, "c10": 10, "c01": 10, "c00": 10},
         "bootstrap_reps": 500, "seed": 1})
    check("CI-upper missed >0.10 flag although point calm",
          ci_upper_case["human_review_required"] is True
          and ci_upper_case["canary_total"] == 40
          and ci_upper_case["estimated_missed_fraction"] < 0.10
          and ci_upper_case["estimated_missed_fraction_ci_upper"]
          > 0.10
          and len(ci_upper_case["human_review_reasons"]) == 1
          and "fraksi_terlewat_tersirat_CI_upper"
          in ci_upper_case["human_review_reasons"][0],
          ci_upper_case)
    # Q negative extreme: psi=1/900, Q~-0,998, canary total 62,
    # point/CI missed almost zero -- first pass without review.
    q_neg = estimate(
        {"n11": 1000, "n10": 224, "n01": 224,
         "canary": {"c11": 1, "c10": 30, "c01": 30, "c00": 1},
         "bootstrap_reps": 500, "seed": 1})
    check("Q negative extreme flag negative_dependence_extreme",
          q_neg["human_review_required"] is True
          and q_neg["negative_dependence_extreme"] is True
          and q_neg["decorrelation_insufficient"] is False
          and q_neg["yule_q_canary"] < -0.6
          and len(q_neg["human_review_reasons"]) == 1
          and "negative_dependence_extreme"
          in q_neg["human_review_reasons"][0], q_neg)

    # Flag asimetri ditajamkan ratio>=2 & z>=2 (old >=3/>=3):
    # n10=40,n01=18 (ratio 2.22, z 2.89) first pass flag,
    # now must flagged. Control negative: ratio>=2 but
    # z<2 (10 vs 4) and z>=2 but ratio<2 (90 vs 50) not
    # flagged -- second requirement must together.
    asym_mod = estimate({"n11": 1000, "n10": 40, "n01": 18,
                         "canary": {"c11": 25, "c10": 25, "c01": 25,
                                    "c00": 25},
                         "bootstrap_reps": 200, "seed": 1})
    check("asimetri currently ratio>=2 z>=2 flagged (threshold new)",
          asym_mod["singleton_asymmetry"]["flagged"] is True
          and 2.0 <= asym_mod["singleton_asymmetry"]["ratio"] < 3.0
          and 2.0 <= asym_mod["singleton_asymmetry"]["z"] < 3.0
          and any("singleton_asimetris_ekstrem" in r
                  for r in asym_mod["human_review_reasons"]),
          asym_mod)
    for _n10, _n01 in ((10, 4), (90, 50)):
        _ctl = estimate({"n11": 1000, "n10": _n10, "n01": _n01,
                         "canary": {"c11": 25, "c10": 25, "c01": 25,
                                    "c00": 25},
                         "bootstrap_reps": 200, "seed": 1})
        assert not _ctl["singleton_asymmetry"]["flagged"], _ctl
        assert not any("singleton_asimetris_ekstrem" in r
                       for r in _ctl["human_review_reasons"]), _ctl
    checks.append("asimetri one requirement only not flagged")
    # M2 EGM: singleton zero one side ratio not until, z that
    # determine: n10=100, n01=0 -> z=10 must flagged (first
    # flagged=false, z/ratio null); ratio null so that JSON valid.
    # Control: 3/0 z<2 not flagged; 0/0 not flagged.
    _nol = estimate({"n11": 100, "n10": 100, "n01": 0,
                     "canary": {"c11": 25, "c10": 25, "c01": 25,
                                "c00": 25},
                     "bootstrap_reps": 100, "seed": 1})
    _nol_kecil = estimate({"n11": 100, "n10": 3, "n01": 0,
                           "canary": {"c11": 25, "c10": 25,
                                      "c01": 25, "c00": 25},
                           "bootstrap_reps": 100, "seed": 1})
    check("singleton zero z=10 flagged, ratio null (inf)",
          _nol["singleton_asymmetry"]["flagged"] is True
          and _nol["singleton_asymmetry"]["z"] == 10.0
          and _nol["singleton_asymmetry"]["ratio"] is None
          and any("singleton_asimetris_ekstrem" in r
                  and "inf (singleton zero)" in r
                  for r in _nol["human_review_reasons"])
          and _nol_kecil["singleton_asymmetry"]["flagged"] is False
          and perfect["singleton_asymmetry"]["flagged"] is False,
          (_nol["singleton_asymmetry"],
           _nol_kecil["singleton_asymmetry"]))
    # SE(log psi) reported + CI psi, not gate: canary
    # 8/7/7/8 SE~0.73 (>0.30) but signal other calm ->
    # remain without review; without canary SE/CI null.
    check("SE(log psi) + CI psi reported, not gate",
          canary30["psi_se_log"] is not None
          and canary30["psi_se_log"] > 0.30
          and canary30["psi_ci95"][0]
          < canary30["psi_canary_odds_ratio"]
          < canary30["psi_ci95"][1]
          and canary30["human_review_required"] is False,
          canary30)
    check("without canary SE(log psi)/CI psi null",
          noc["psi_se_log"] is None and noc["psi_ci95"] is None
          and noc["singleton_asymmetry"]["ratio"] == 1.0, noc)
    # SE hand: canary 30/10/10/30 -> sqrt(1/30+1/10+1/10+1/30).
    check("SE(log psi) rumus hand",
          abs(out["psi_se_log"]
              - math.sqrt(1/30 + 1/10 + 1/10 + 1/30)) < 1e-12,
          out["psi_se_log"])

    # Simulation korelasi varying: LP makin underestimate when rho
    # positive; correction psi (canary rho same, n00 known) more
    # near correctness than LP at rho high.
    n_true = 400
    reps = 60
    results = {}
    for rho in (0.0, 0.3, 0.6, 0.9):
        rng = random.Random(1000 + int(rho * 100))
        lp_err = corr_err = lp_bias = 0.0
        q_sum = 0.0
        chao_sum = 0.0
        chao_over = 0
        for _ in range(reps):
            n11, n10, n01, _n00 = _simulate_counts(rng, n_true, rho)
            c11, c10, c01, c00 = _simulate_counts(rng, 2000, rho)
            lp = lincoln_petersen(n11, n10, n01)
            psi_r, q_r, _ = canary_psi_q(c11, c10, c01, c00)
            n_corr = (n11 + n10 + n01
                      + psi_r * n10 * n01 / max(1, n11))
            lp_err += abs(lp - n_true)
            corr_err += abs(n_corr - n_true)
            lp_bias += lp - n_true
            q_sum += q_r
            chao_r = chao_lower_bound(n11, n10, n01)
            chao_sum += chao_r
            chao_over += chao_r > n_true
        results[rho] = (lp_bias / reps, lp_err / reps,
                        corr_err / reps, q_sum / reps, chao_sum / reps,
                        chao_over / reps)
    check("sim rho=0 LP almost not bias",
          abs(results[0.0][0]) < 0.06 * n_true, results)
    check("sim rho=0.6 LP underestimate",
          results[0.6][0] < -0.10 * n_true, results)
    check("sim rho=0.9 LP underestimate more in",
          results[0.9][0] < results[0.6][0] < results[0.3][0], results)
    check("sim correction psi more near at rho=0.6",
          results[0.6][2] < results[0.6][1], results)
    check("sim correction psi more near at rho=0.9",
          results[0.9][2] < results[0.9][1], results)
    check("sim Q rise with rho",
          results[0.0][3] < results[0.3][3] < results[0.6][3]
          < results[0.9][3], results)
    check("sim Q rho=0.9 > 0.6", results[0.9][3] > 0.6, results)
    check("sim Chao flat-flat below correctness rho=0.6 (limit below)",
          results[0.6][4] < n_true, results)
    # Regression hole Chao factor 2: at rho=0 version old bias
    # +25% and melampaui N at ~99% repetition. Factor 4 must
    # almost not bias in flat-flat and only melampaui N
    # around separuh repetition (limit expectation, not hard).
    check("sim Chao rho=0 almost not bias (regression factor 2)",
          abs(results[0.0][4] - n_true) < 0.05 * n_true, results)
    check("sim Chao rho=0 P(>N) around separuh, not ~99%",
          0.25 < results[0.0][5] < 0.75, results)

    # CI 4-sel: structural + smoke coverage deterministic small.
    # Coverage full measured in probe calibration grid width:
    # BC raw 0.87-0,997 (24 scenario canary N=50/200/1000,
    # 300 repetition, bootstrap 300; claim old 92,4-94,4% only
    # 4 scenario), pelebaran log x1,3 subset 0,956-0,992;
    # in here enough pastikan its mechanism
    # 4-sel, lower not below D, and coverage smoke not
    # collapsed like version 3-sel (80-90% at scenario this).
    check("CI bootstrap 4-sel stated",
          out["bootstrap_ci95"]["cells_resampled"] == 4
          and "4-sel" in out["bootstrap_ci95"]["method"]
          and out["bootstrap_ci95"]["lower95"]
          >= out["counts"]["observed"], out["bootstrap_ci95"])
    cov_rng = random.Random(20261212)
    cov_hits = 0
    cov_reps = 40
    for i in range(cov_reps):
        n11, n10, n01, _n00 = _simulate_counts(cov_rng, 200, 0.0, p=0.8)
        c11, c10, c01, c00 = _simulate_counts(cov_rng, 200, 0.0, p=0.8)
        cov_out = estimate(
            {"n11": n11, "n10": n10, "n01": n01,
             "canary": {"c11": c11, "c10": c10, "c01": c01,
                        "c00": c00},
             "bootstrap_reps": 200, "seed": 7000 + i})
        cov_ci = cov_out["bootstrap_ci95"]
        cov_hits += cov_ci["lower95"] <= 200 <= cov_ci["upper95"]
    check("CI 4-sel smoke coverage rho=0 p=0.8 not collapsed",
          cov_hits / cov_reps >= 0.80, (cov_hits, cov_reps))

    # Input broken -> InputError clean.
    for bad in ({"n11": -1, "n10": 1, "n01": 1},
                {"n11": True, "n10": 1, "n01": 1},
                {"n11": 1.5, "n10": 1, "n01": 1},
                {"n11": 0, "n10": 0, "n01": 0},
                {"n11": 1, "n10": 1, "n01": 1, "asing": 1},
                {"n11": 1, "n10": 1},
                {"n11": 1, "n10": 1, "n01": 1, "bootstrap_reps": 10},
                {"n11": 1, "n10": 1, "n01": 1,
                 "canary": {"c11": 0, "c10": 0, "c01": 0, "c00": 0}},
                {"n11": 10 ** 8, "n10": 1, "n01": 1},
                [1, 2, 3]):
        try:
            estimate(bad)
        except InputError:
            pass
        else:
            raise AssertionError(f"input broken pass: {bad!r}")
    checks.append("input broken rejected")
    for bad_json in ('{"n11":1,"n11":2,"n10":1,"n01":1}',
                     '{"n11":NaN,"n10":1,"n01":1}', '{'):
        try:
            load_json(bad_json)
        except InputError:
            pass
        else:
            raise AssertionError(f"JSON broken pass: {bad_json!r}")
    checks.append("JSON duplicate/NaN/broken rejected")
    # Cap bootstrap in API directly: reps giant/not valid and
    # count/canary not valid = InputError, not hang/crash.
    for _bad_boot in (
            lambda: bootstrap_ci(10, 5, 5, None, 10 ** 9, 1),
            lambda: bootstrap_ci(10, 5, 5, None, MAX_REPS + 1, 1),
            lambda: bootstrap_ci(10, 5, 5, None, MIN_REPS - 1, 1),
            lambda: bootstrap_ci(10, 5, 5, None, 100.5, 1),
            lambda: bootstrap_ci(10, 5, 5, None, True, 1),
            lambda: bootstrap_ci(-1, 5, 5, None, 100, 1),
            lambda: bootstrap_ci(0, 0, 0, None, 100, 1),
            lambda: bootstrap_ci(10, 5, 5, {"c11": 1}, 100, 1),
            lambda: bootstrap_ci(10, 5, 5, None, 100, "x")):
        try:
            _bad_boot()
        except InputError:
            pass
        else:
            raise AssertionError("bootstrap_ci not valid pass")
    checks.append("bootstrap_ci cap/validation API directly")

    print(f"self-test: OK (capture_recapture: {len(checks)} "
          "inspection — rumus, edge n11=0, simulation rho, bootstrap "
          "deterministic, input broken)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Estimator blind-spot two pass (capture-recapture).")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    est = sub.add_parser("estimate")
    est.add_argument("--input", required=True,
                     help="file JSON or - for stdin")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.cmd != "estimate":
        ap.print_help()
        return 2
    try:
        text = (sys.stdin.read() if args.input == "-"
                else open(args.input, encoding="utf-8").read())
        result = estimate(load_json(text))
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
