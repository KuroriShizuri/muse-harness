#!/usr/bin/env python3
"""Design + simulation shadow Dawid-Skene / PPI. Simulation, not production.

Module this is tool design and test-simulation for plan shadow
evaluation. It NOT run shadow real, NOT call
judge/human, and NOT prove any about population real:
all number simulation valid only below parameter ground-truth
that dimasukkan caller. No claim superioritas in here --
section self-test precisely showing regime in which PPI not more
narrow than human-only.

Three component:

(a) Sampling discordant with oversample + IPW. Item in which judge
    and judge second not sepakat (discordant) disampling for
    label human with chance pi_discordant that more large
    than pi_concordant. Second pi KNOWN according to design
    (recorded when sampling), so that weight inverse-probability
    1/pi mengoreksi oversample. Flat-flat naif on sample labeled
    without weight is bias according to construction and only reported
    as pembanding warning.

(b) Dawid-Skene EM two judge binary: prevalence laten + sensitivitas
    /spesifisitas each judge + posterior P(y=1 | pattern label) for
    four pattern 00/01/10/11. Assumption: label judge independent conditional
    at class laten actually. With two judge binary model
    almost jenuh (5 parameter, 3 degree free pattern) -- estimate
    very depend at assumption independensi conditional and
    inisialisasi; label-switching maybe if judge more bad
    than random. Result EM is tool diagnostik agreement,
    not pengganti label human. Tolerance konvergensi EM
    dikap tol <= 1e-6 (InputError in its on): tol large
    e.g.. 0.05/0.9 stop in iteration first/early but
    mengaku converged, its point almost inisialisasi.

(c) Estimator PPI (prediction-powered inference) rectifier for
    flat-flat label actually theta = E[y]:
        theta_hat = mean_population(f) + rectifier,
        rectifier = (1/N) * sum_labeled (y_i - f_i) / pi_i
    (Horvitz-Thompson if N population known; Hajek weighted
    if not). f is prediction/score judge in [0.1] that available
    for entire population (sensus) or sample not labeled large.
    Variance rectifier using estimator design Poisson-sampling;
    variance mean(f) zero for sensus, var/n for sample not labeled.
    CI 95% diklamp to [0.1] with critical t Satterthwaite
    (df from kontribusi variance per item, critical dikap 3.0):
    critical normal z=1.96 UNDERCOVER measured (coverage PPI
    0.92-0.95 and human-only serendah 0.54 at grid
    prevalence/pop/pi, 400-800 repetition/sel) because variance
    didominasi sedikit residual discordant (df median 6-12).
    Critical t-Satterthwaite terkap: coverage PPI 0.96-0.97 in
    regime that same except df very small (pop 200 + pi
    0.05/0.01: 0.75; df Satterthwaite PPI/human < 5 now
    statused INSUFFICIENT_DATA coded, not OK berperingatan
    only). But
    Satterthwaite NOT repairing pi_concordant small with
    pi_discordant=0.5 (prevalence 0.30, N=2000, 400 repetition x
    2 seed): coverage PPI 0.60-0.66 at pi_c=0.01 (ESS median
    ~27), 0.78-0.81 at 0.02, 0.95 at 0.05, 0.96-0.98 at
    0.10 -- residual concordant rarely not-zero so that
    estimator variance plug-in often approaching zero (df median
    precisely ~98 at pi_c=0.01). Therefore floor
    decision-grade: pi labeled minimum < 0.10 Or ESS < 30
    -> status INSUFFICIENT_DATA + code warning structured
    (PI_BELOW_DECISION_FLOOR / ESS_SMALL) and CI PPI in-union
    with Wilson on ESS as floor ketidakpastian
    (coverage regime flagged 1.00 at 600 repetition/sel grid
    pi_c 0.01-0.05, width ~0.15-0.36: konservatif disengaja,
    not decision-grade; regime healthy pi_c>=0.10 & ESS>=30
    remain decision-grade). Floor SE below valid also in
    regime healthy terdeklarasi if SE plug-in degenerate: SE PPI is given floor from limit
    on Wilson momen-second residual per stratum pi (SE=0 from
    residual all zero not evidence theta certain), SE plug-in
    exact 0 or theta/human outside [0.1] -> status
    INSUFFICIENT_DATA + union Wilson ESS, not OK ber-CI
    width-zero/terklamp [1.1]. Without deklarasi design_pi_min
    floor pi only check pi observed and stratum pi small
    zero-tersampling not visible -> status INSUFFICIENT_DATA +
    code DESIGN_PI_MIN_UNDECLARED (fail-closed; regime healthy
    that mendeklarasikan design_pi_min>=0.10 not change).
    Consistency design HT also checked if population_n and
    design_pi_min terdeklarasi: E[n_labeled] >= N*design_pi_min
    (kopling Bernoulli: tail below n not more light from
    Binomial(N, design_pi_min)) and E[sum_labeled 1/pi] = N
    (variance <= N(1-d)/d, suku <= 1/d: limit Bernstein). Limit
    tail (Chernoff KL for n, Bernstein for sum 1/pi) in
    below 1e-3 -> INSUFFICIENT_DATA coded
    N_LABELED_BELOW_DESIGN_EXPECTATION /
    SUM_INV_PI_INCONSISTENT_WITH_POPULATION_N + union Wilson
    ESS: e.g.. 30 item pi=0.10 with N=100000/design 0.10 first
    OK ber-CI width ~0,001 even though n that is hoped >= 10000
    and sum 1/pi = 300, not ~100000 -- pi/N/n wrong record,
    not estimate decision-grade. Without population_n (Hajek)
    or without deklarasi design_pi_min inspection this not
    way (that last already insufficient itself). Pass
    inspection consistency NOT evidence pi/N correct: ratio
    menengah (sum(1/pi)/N deviate moderat from 1, or n
    moderat below expectation) can pass limit tail
    >= 1e-3, terutama at N small / design_pi_min small --
    inspection this only arrest inkonsistensi extreme.
    Sample f not labeled also is given floor: var(mean f)
    plug-in zero from sample small identical (e.g.. f_unlabeled
    [0.5, 0.5]) first not enter SE/df at all so that
    CI narrow statused OK even though mean(f) almost not
    known. Now momen second f replaced limit on Wilson
    z=1.0-nya (floor variance f, component df_f = n_f-1 always
    enter Satterthwaite although var_f plug-in 0), and
    n_f < 30 or var_f exact 0 statused INSUFFICIENT_DATA
    coded F_UNLABELED_SMALL / F_UNLABELED_ZERO_VARIANCE +
    union Wilson ESS. Sensus f_population_mean not terkena
    (variance mean(f) indeed zero according to definition sensus).
    Human-only also
    in-union with Wilson on ESS: without that sample zero
    positive giving SE=0 and CI [0.0] false (coverage 0.54-0.79
    prevalence low); union only melebarkan. Pembanding
    human-only using sample labeled that same (n same)
    with IPW Hajek/HT.
    PPI more narrow Only if f berkorelasi enough with y;
    f random make rectifier adding variance.

Simulation ground-truth known (label human = correctness, without
error human -- penyederhanaan that stated) check bias,
coverage CI empiris, and width CI PPI vs human-only at n labeled
that same. Coverage simulation not jaminan coverage in population
real with pi that wrong record, label human bererror, or f
that shift.

Repetition simulation with < 2 item labeled not have estimator
(variance design not terestimasi): repetition that SKIPPED And
IS CALCULATED, not crash and not silent-silent enter denominator.
All flat-flat/coverage using denominator reps_evaluated that
counted explicit in output. If reps_evaluated = 0 metric
null; if reps_evaluated < 10 or mayoritas repetition terlewati
status INSUFFICIENT_DATA (metric remain reported on denominator
counted, conditional at repetition that terestimasi -- condition that
itself can menyeleksi, become statusnya must read). pi small
that valid therefore produce status, not crash stokastik
depend seed.

Floor pi fail-closed: pi labeled < 1e-6 (weight IPW > 1e6)
DITOLAK InputError (exit 2), not is calculated until OverflowError
in ESS/variance or theta giant (e.g.. pi=1e-100 giving
theta ~1e98 that CI terklampnya hide degenerasi that).
Layer second: magnitudo estimator (theta/human/rectifier/SE)
> 10 -- ten times range estimand [0.1] -- also rejected,
because pi exact in floor with population_n small remain can
produce theta ~1e4. Estimator moderat outside [0.1] or
ESS < 2 (one weight mendominasi) accepted but with
warning explicit, not silent-silent. In simulate() pi design
below floor remain may dieksplorasi: repetition that kebetulan
menyampling >= 2 item labeled pi that rejected estimator, skipped
and is calculated as reps_skipped_estimator_error.

Usage:
  python3 shadow_ppi.py simulate --input sim.json
  python3 shadow_ppi.py dawid-skene --input labels.json
  python3 shadow_ppi.py ppi --input ppi.json
  python3 shadow_ppi.py --self-test

Input broken = exit 2 message clean without traceback.
"""
import argparse
import json
import math
import random
import sys

SCHEMA = "shadow-ppi/1"
MAX_N = 200000
MAX_REPS = 2000
MAX_POP = 20000
MAX_SIM_WORK = 4000000
Z95 = 1.959963984540054
EPS = 1e-9
MIN_EVALUATED_REPS = 10
# Floor pi labeled: weight IPW maximum 1e6. Below this one
# item mewakili >1e6 item population and arithmetic weight kuadrat
# (ESS, variance) meluap / theta become giant -- rejected
# fail-closed, not diklamp silent-silent.
MIN_PI = 1e-6
MAX_WEIGHT = 1.0 / MIN_PI
# Magnitudo estimator maximum that still reported: estimand
# theta in [0.1], become |theta|/SE > 10 is design degenerate
# (pi too small toward population_n), not estimate.
MAX_ESTIMATE_MAGNITUDE = 10.0
# Floor decision-grade (not floor validitas arithmetic):
# pi labeled minimum < 0.10 or ESS < 30 -> status
# INSUFFICIENT_DATA. Evidence simulation in docstring module:
# pi_c=0.01 coverage PPI 0.60-0.66 (ESS ~27) although critical
# Satterthwaite used; pi_c=0.10/ESS~254 healthy 0.96-0.98.
PI_DECISION_FLOOR = 0.10
ESS_DECISION_MIN = 30.0
# z limit on Wilson momen-second residual for floor SE:
# 1.96 make coverage simulation healthy 1,000 (width +39%);
# z=1.0 (~84% one side) is calibrated in self-test simulation.
SE_FLOOR_WILSON_Z = 1.0
# Threshold limit-tail consistency design HT (see docstring):
# limit Chernoff/Bernstein chance design valid produce
# n_labeled / sum(1/pi) seekstrem observed; below this
# pi/population_n/n is considered not consistent (fail-closed).
DESIGN_CONSISTENCY_TAIL_BOUND = 1e-3
# Weight oversample: ratio max/min <= 1.01 = constant (rejected,
# not mengoreksi any); 1.01 < ratio <= 1.10 = almost
# constant (warning coded only -- weight valid design
# oversample light indeed can varying sekecil that, and
# correction its maximum also small; its reject will punish
# design valid, become status not changed by ratio this only).
CONSTANT_WEIGHT_RATIO = 1.01
NEAR_CONSTANT_WEIGHT_RATIO = 1.10
# Kap tolerance konvergensi EM Dawid-Skene: tol large (e.g..
# 0.05/0.9) make delta iteration first < tol so that EM
# stop in point almost-inisialisasi but mengaku
# converged=True (tol=0.9 first status OK 1 iteration). Tol
# is threshold stop numerik, not knob akurasi free:
# above kap this rejected InputError, not dilonggarkan.
MAX_DS_TOL = 1e-6
# Floor decision-grade sample f not labeled: n_f < 30 or
# variance f observed exact 0 (all score identical) not evidence
# mean(f) certain -- see floor variance f in ppi_estimate.
F_UNLABELED_DECISION_MIN = 30


class InputError(ValueError):
    pass


def _is(v, cls):
    return type(v) is cls


def _prob(v, name, lo=0.0, hi=1.0, lo_open=False, hi_open=False):
    if not (_is(v, int) or _is(v, float)) \
            or (_is(v, int) and abs(v) > 10 ** 12) \
            or not math.isfinite(float(v)):
        raise InputError(f"{name} must number until")
    x = float(v)
    if x < lo or x > hi or (lo_open and x == lo) or (hi_open and x == hi):
        raise InputError(f"{name} outside range that allowed: {x}")
    return x


def _labels(v, name):
    if not _is(v, list) or not v or len(v) > MAX_N:
        raise InputError(f"{name} must list 1..{MAX_N} label 0/1")
    for i, x in enumerate(v):
        if not _is(x, int) or x not in (0, 1):
            raise InputError(f"{name}[{i}] must int 0 or 1")
    return list(v)


# --- Dawid-Skene EM two judge -------------------------------------------

def _ds_em(counts, prevalence, sens, spec, max_iter, tol):
    """One run EM on count pattern (may weighted/float)."""
    patterns = sorted(counts)
    n = sum(counts.values())
    posterior = {pat: prevalence for pat in patterns}
    loglik = None
    converged = False
    iterations = 0
    for iterations in range(1, max_iter + 1):
        new_loglik = 0.0
        for pat in patterns:
            c = counts[pat]
            if c == 0:
                continue
            like1 = prevalence
            like0 = 1.0 - prevalence
            for r in range(2):
                lab = pat[r]
                like1 *= sens[r] if lab == 1 else 1.0 - sens[r]
                like0 *= (1.0 - spec[r]) if lab == 1 else spec[r]
            total = like1 + like0
            posterior[pat] = like1 / total if total > 0 else prevalence
            new_loglik += c * math.log(max(total, EPS))
        denom1 = sum(counts[pat] * posterior[pat] for pat in patterns)
        denom0 = n - denom1
        new_prevalence = denom1 / n
        new_sens = []
        new_spec = []
        for r in range(2):
            num_sens = sum(counts[pat] * posterior[pat]
                           for pat in patterns if pat[r] == 1)
            num_spec = sum(counts[pat] * (1.0 - posterior[pat])
                           for pat in patterns if pat[r] == 0)
            new_sens.append(num_sens / denom1 if denom1 > 0 else 0.5)
            new_spec.append(num_spec / denom0 if denom0 > 0 else 0.5)
        delta = max(abs(new_prevalence - prevalence),
                    *(abs(new_sens[r] - sens[r]) for r in range(2)),
                    *(abs(new_spec[r] - spec[r]) for r in range(2)))
        prevalence = min(max(new_prevalence, EPS), 1.0 - EPS)
        sens = [min(max(x, EPS), 1.0 - EPS) for x in new_sens]
        spec = [min(max(x, EPS), 1.0 - EPS) for x in new_spec]
        loglik = new_loglik
        if delta < tol:
            converged = True
            break
    for pat in patterns:
        like1 = prevalence
        like0 = 1.0 - prevalence
        for r in range(2):
            lab_ = pat[r]
            like1 *= sens[r] if lab_ == 1 else 1.0 - sens[r]
            like0 *= (1.0 - spec[r]) if lab_ == 1 else spec[r]
        total = like1 + like0
        posterior[pat] = like1 / total if total > 0 else prevalence
    return {"prevalence": prevalence, "sens": sens, "spec": spec,
            "posterior": posterior, "log_likelihood": loglik,
            "iterations": iterations, "converged": converged}


def dawid_skene(labels_a, labels_b, max_iter=500, tol=1e-10,
                weights=None, oversampled=False):
    """DS two judge + diagnostik identifikasi multi-inisialisasi.

    weights: weight IPW per item (e.g.. 1/pi design oversample
    discordant). Without weight, sample oversample discordant
    raw BIAS large measured (prevalence 0.44 vs true 0.30,
    sens judge collapsed; simulation n=20000 pi_d=0.5/pi_c=0.1) --
    caller that tahu its sample oversample MUST state
    oversampled=True; without weights statusnya
    INSUFFICIENT_DATA + code OVERSAMPLE_UNWEIGHTED, not number
    that visible valid. Module cannot mendeteksi oversample
    from label only, become deklarasi that responsibility
    caller and stated in output.

    Identifikasi: 5 parameter vs 3 df pattern -- EM run
    from 10 inisialisasi (including orientasi overturned); solusi
    with loglik in 1.0 from maximum reported as
    range prevalence equivalent-loglik. Range > 0.05 or
    solusi equivalent with sens/spec < 0.5 (label-switching
    equivalent) -> warning structured, status not OK
    (NOT_IDENTIFIED) and point marked not reliabel.
    Tolerance loglik diskalakan weight flat-flat so that
    invariant toward scale weight; weight
    constant at sample oversampled rejected structured
    (OVERSAMPLE_CONSTANT_WEIGHTS: weight constant not
    mengoreksi oversample any); ratio weight 1.01-1.10
    only diperingatkan coded
    OVERSAMPLE_WEIGHTS_NEAR_CONSTANT without change status
    (weight valid oversample light can varying sekecil that).
    Non-konvergensi primer
    coded DS_NOT_CONVERGED. tol dikap <= 1e-6: tol large
    (0.05/0.9) stop almost in inisialisasi but mengaku
    converged -- rejected InputError. Evidence: pattern exact
    prevalence 0.30 sens 0.90/0.80 spec 0.85/0.90 giving
    loglik identical at prevalence 0.23-0.51; judge true
    sens=spec=0.30 reported EM single as prevalence
    0.62 sens ~0.72 without warning (solusi overturned).
    """
    a = _labels(labels_a, "labels_a")
    b = _labels(labels_b, "labels_b")
    if len(a) != len(b):
        raise InputError("labels_a and labels_b must same long")
    if not _is(max_iter, int) or not (1 <= max_iter <= 10000):
        raise InputError("max_iter must int 1..10000")
    if not _is(oversampled, bool):
        raise InputError("oversampled must bool")
    if not (_is(tol, int) or _is(tol, float)) \
            or not math.isfinite(float(tol)) \
            or not (0.0 < float(tol) <= MAX_DS_TOL):
        raise InputError(
            f"tol must number until in (0, {MAX_DS_TOL:g}]: "
            "tol large stop almost in inisialisasi but "
            "mengaku converged")
    tol = float(tol)
    if weights is None:
        wts = [1.0] * len(a)
    else:
        if not _is(weights, list) or len(weights) != len(a):
            raise InputError("weights must list sepanjang label")
        wts = []
        for i, w in enumerate(weights):
            x = _prob(w, f"weights[{i}]", lo=0.0, hi=MAX_WEIGHT,
                      lo_open=True)
            wts.append(x)
    counts = {(0, 0): 0.0, (0, 1): 0.0, (1, 0): 0.0, (1, 1): 0.0}
    raw_counts = {(0, 0): 0, (0, 1): 0, (1, 0): 0, (1, 1): 0}
    for x, y, w in zip(a, b, wts):
        counts[(x, y)] += w
        raw_counts[(x, y)] += 1
    n = len(a)
    w_total = sum(wts)
    emp = min(max(sum(w * (x + y) / 2.0
                      for x, y, w in zip(a, b, wts)) / w_total,
                  0.01), 0.99)
    inits = [
        (emp, [0.8, 0.8], [0.8, 0.8]),
        (emp, [0.6, 0.6], [0.6, 0.6]),
        (0.5, [0.9, 0.9], [0.9, 0.9]),
        (1.0 - emp, [0.8, 0.8], [0.8, 0.8]),
        (emp, [0.6, 0.95], [0.95, 0.6]),
        (emp, [0.95, 0.6], [0.6, 0.95]),
        (0.2, [0.7, 0.7], [0.7, 0.7]),
        (0.8, [0.7, 0.7], [0.7, 0.7]),
        # Orientasi overturned: without inisialisasi sens/spec < 0.5
        # EM never achieve solusi label-switch equivalent.
        (emp, [0.3, 0.3], [0.3, 0.3]),
        (1.0 - emp, [0.35, 0.35], [0.35, 0.35]),
    ]
    solutions = [_ds_em(counts, p0, list(s0), list(c0),
                        max_iter, tol)
                 for p0, s0, c0 in inits]
    # Primer = inisialisasi first that logliknya in 1e-6
    # from maximum (orientasi sens=spec=0.8 old). Without
    # tolerance series this, noise floating at kontinum
    # equivalent-loglik choose point prevalence arbitrary; point
    # remain marked not reliabel if not teridentifikasi.
    # Tolerance loglik diskalakan weight flat-flat: loglik
    # weighted berskala linear with pengali constant weight,
    # become tolerance remain 1.0 menyempitkan/melebarkan range
    # equivalent-loglik in a way artifisial when weight diskalakan.
    _ll_scale = w_total / n
    _max_ll = max(x["log_likelihood"] for x in solutions)
    best = next(i for i, x in enumerate(solutions)
                if x["log_likelihood"]
                >= _max_ll - 1e-6 * _ll_scale)
    sol = solutions[best]
    prevalence, sens, spec = sol["prevalence"], sol["sens"], sol["spec"]
    posterior = sol["posterior"]
    max_ll = sol["log_likelihood"]
    near = [x for x in solutions
            if x["log_likelihood"] >= max_ll - 1.0 * _ll_scale]
    prev_range = [min(x["prevalence"] for x in near),
                  max(x["prevalence"] for x in near)]
    warnings = []
    codes = []
    present = [pat for pat in sorted(raw_counts)
               if raw_counts[pat] > 0]
    if len(present) < 4:
        warnings.append(
            f"only {len(present)} from 4 pattern label present; parameter "
            "judge weak teridentifikasi")
        codes.append("MISSING_LABEL_PATTERNS")
    for r in range(2):
        if sens[r] < 0.5 or spec[r] < 0.5:
            warnings.append(
                f"judge {r}: sensitivitas/spesifisitas < 0.5 "
                "(more bad from random at orientasi this / "
                "label-switching)")
            codes.append("RATER_BELOW_CHANCE")
        if sens[r] + spec[r] <= 1.0:
            warnings.append(
                f"judge {r}: sensitivitas+spesifisitas <= 1 "
                "(not more good from random / risk label-switching)")
            codes.append("RATER_SENS_SPEC_LE_1")
    if prev_range[1] - prev_range[0] > 0.05:
        warnings.append(
            "DS not teridentifikasi: inisialisasi double achieve "
            f"loglik equivalent (in 1.0) at prevalence "
            f"{prev_range[0]:.3f}-{prev_range[1]:.3f}; point that "
            "reported elected inisialisasi, not data -- do not "
            "quote prevalence/sens/spec as estimate")
        codes.append("DS_NOT_IDENTIFIED")
    if any(x["sens"][r] < 0.5 or x["spec"][r] < 0.5
           for x in near for r in range(2)):
        warnings.append(
            "solusi equivalent-loglik with sens/spec < 0.5 exists: "
            "orientasi label laten (label-switching) not "
            "is determined data two judge this")
        codes.append("DS_LABEL_SWITCH_EQUIVALENT")
    if prevalence < 0.01 or prevalence > 0.99:
        warnings.append("prevalence laten in near limit 0/1")
        codes.append("PREVALENCE_NEAR_BOUNDARY")
    status_reasons = []
    if not sol["converged"]:
        warnings.append(
            f"EM primer not konvergen in {max_iter} iteration "
            f"(tol {tol:g}): point that reported not point "
            "stasioner verified")
        codes.append("DS_NOT_CONVERGED")
        status_reasons.append("EM primer not konvergen")
    # Constant (ratio max/min <= 1.01): correction oversample-nya
    # can ignored, equivalent without weight -> rejected. Ratio
    # 1.01-1.10: almost constant, correction its maximum small,
    # but weight valid design oversample light indeed can
    # varying sekecil that -- warning coded only, status
    # not changed (its reject punish design valid).
    _weight_ratio = (max(wts) / min(wts)
                     if weights is not None else None)
    _constant_weights = (
        _weight_ratio is not None
        and _weight_ratio <= CONSTANT_WEIGHT_RATIO)
    _near_constant_weights = (
        _weight_ratio is not None
        and CONSTANT_WEIGHT_RATIO < _weight_ratio
        <= NEAR_CONSTANT_WEIGHT_RATIO)
    if oversampled and weights is not None and _constant_weights:
        warnings.append(
            "sample stated oversample but weight constant/"
            "almost constant (ratio max/min <= 1.01): weight "
            "like that not mengoreksi "
            "oversample any and equivalent without weight -- "
            "berikan weights=1/pi that varying according to stratum")
        codes.append("OVERSAMPLE_CONSTANT_WEIGHTS")
        status_reasons.append(
            "oversample with weight constant (variation zero)")
    if oversampled and _near_constant_weights:
        warnings.append(
            "sample stated oversample but weight almost "
            f"constant (ratio max/min {_weight_ratio:.3f} in "
            "(1.01, 1.10]): correction oversample maximum from "
            "weight sevariasi this small -- valid only if design "
            "oversample-nya indeed seringan that (pi stratum "
            "berasio <= 1.10); if oversample-nya material, "
            "weights=1/pi that correct must varying far "
            "more large")
        codes.append("OVERSAMPLE_WEIGHTS_NEAR_CONSTANT")
    if oversampled and weights is None:
        warnings.append(
            "sample stated oversample (e.g.. discordant) but "
            "without weight IPW: DS raw on sample that bias large "
            "measured (prevalence 0.44 vs 0.30 at design "
            "pi_d=0.5/pi_c=0.1) -- berikan weights=1/pi or do not "
            "run DS on sample this")
        codes.append("OVERSAMPLE_UNWEIGHTED")
        status_reasons.append("oversample without weight IPW")
    _not_identified = ("DS_NOT_IDENTIFIED" in codes
                       or "DS_LABEL_SWITCH_EQUIVALENT" in codes)
    if _not_identified:
        status_reasons.append(
            "DS two judge not teridentifikasi: point elected "
            "inisialisasi, not data")
    # Dedup: code per-judge (RATER_*) appear once per
    # judge; list code is set sorted, not
    # multiset -- text warning per-judge remain intact.
    codes = list(dict.fromkeys(codes))
    warnings = list(dict.fromkeys(warnings))
    # Status not OK if point must not dikutip: data
    # less/wrong weight/non-konvergen = INSUFFICIENT_DATA;
    # semata not teridentifikasi = NOT_IDENTIFIED.
    if any(c in codes for c in ("OVERSAMPLE_UNWEIGHTED",
                                "OVERSAMPLE_CONSTANT_WEIGHTS",
                                "DS_NOT_CONVERGED")):
        status = "INSUFFICIENT_DATA"
    elif _not_identified:
        status = "NOT_IDENTIFIED"
    else:
        status = "OK"
    point_flagged = status != "OK"
    return {
        "schema": SCHEMA,
        "mode": "dawid_skene_em_dual_rater",
        "status": status,
        "status_reasons": status_reasons,
        "point_estimate_flagged": point_flagged,
        "point_estimate_reliable": not point_flagged,
        "n": n,
        "weighted_n": w_total,
        "sampling": {"oversampled_declared": oversampled,
                     "weighted": weights is not None,
                     "constant_weights": bool(_constant_weights),
                     "near_constant_weights":
                         bool(_near_constant_weights),
                     "weight_ratio_max_min": _weight_ratio,
                     "mean_weight": w_total / n},
        "pattern_counts": {f"{pat[0]}{pat[1]}": raw_counts[pat]
                           for pat in sorted(raw_counts)},
        "prevalence_latent": prevalence,
        "raters": [
            {"sensitivity": sens[0], "specificity": spec[0]},
            {"sensitivity": sens[1], "specificity": spec[1]},
        ],
        "posterior_y1_by_pattern": {
            f"{pat[0]}{pat[1]}": posterior[pat]
            for pat in sorted(posterior)},
        "log_likelihood": max_ll,
        "iterations": sol["iterations"],
        "converged": sol["converged"],
        "identifiability": {
            "n_inits": len(inits),
            "loglik_tolerance": 1.0 * _ll_scale,
            "loglik_tolerance_normalized": 1.0,
            "loglik_scale": ("tolerance diskalakan weight "
                             "flat-flat; invariant scale weight"),
            "prevalence_range_near_max_loglik": prev_range,
            "solutions": [
                {"prevalence": x["prevalence"],
                 "sensitivity": x["sens"],
                 "specificity": x["spec"],
                 "log_likelihood": x["log_likelihood"]}
                for x in solutions],
        },
        "warnings": warnings,
        "warning_codes": codes,
        "caveat": ("Two judge binary: model almost jenuh (5 "
                   "parameter, 3 df pattern), result depend at "
                   "assumption independensi conditional and inisialisasi; "
                   "range equivalent-loglik reported in "
                   "identifiability. Sample oversample discordant "
                   "raw without weight IPW bias large -- nyatakan "
                   "oversampled and berikan weights=1/pi. "
                   "Diagnostik, not pengganti label human."),
    }


# --- PPI rectifier + human-only IPW ---------------------------------------

def _validate_labeled(labeled):
    if not _is(labeled, list) or not labeled or len(labeled) > MAX_N:
        raise InputError(f"labeled must list 1..{MAX_N} object")
    out = []
    for i, item in enumerate(labeled):
        if not _is(item, dict):
            raise InputError(f"labeled[{i}] must object")
        for k in item:
            if k not in ("y", "f", "pi"):
                raise InputError(f"labeled[{i}]: key not known {k!r}")
        for k in ("y", "f", "pi"):
            if k not in item:
                raise InputError(f"labeled[{i}]: key must missing {k!r}")
        if not _is(item["y"], int) or item["y"] not in (0, 1):
            raise InputError(f"labeled[{i}].y must int 0 or 1")
        f = _prob(item["f"], f"labeled[{i}].f")
        pi = _prob(item["pi"], f"labeled[{i}].pi",
                   lo=0.0, hi=1.0, lo_open=True)
        if pi < MIN_PI:
            raise InputError(
                f"labeled[{i}].pi={pi:g} below floor pi "
                f"{MIN_PI:g} (weight IPW 1/pi > {MAX_WEIGHT:g}): "
                "rejected fail-closed, not is calculated until "
                "overflow/theta giant")
        out.append({"y": item["y"], "f": f, "pi": pi})
    return out


def _t975(df):
    """Kuantil t 0,975 aproksimasi ekspansi Hill, dikap 3.0.

    Kap mencegah df->1 meledakkan width (t true 12,7) without
    change coverage measured at grid simulation; df>=4
    aproksimasinya accurate <0.01. df not until -> z normal.
    """
    if df is None or not math.isfinite(df) or df > 10000:
        return Z95
    df = max(df, 1.0)
    z = Z95
    t = (z + (z ** 3 + z) / (4 * df)
         + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df ** 2)
         + (3 * z ** 7 + 19 * z ** 5 + 17 * z ** 3 - 15 * z)
         / (384 * df ** 3))
    return min(t, 3.0)


def _satterthwaite_df(components):
    """df from component variance [(var_i, df_i), ...].

    Component per-item df_i=1; component mean(f) sample df=n_f-1.
    Total variance zero -> None (critical normal, CI degenerate
    ditangani union Wilson for human-only / warning).
    """
    total = sum(v for v, _df in components)
    if total <= 0.0:
        return None
    denom = sum(v * v / df for v, df in components if v > 0)
    if denom <= 0.0:
        return None
    return total * total / denom


def _wilson_ci(p, n_eff, z=Z95):
    if n_eff <= 0:
        return 0.0, 1.0
    p = min(1.0, max(0.0, p))
    denom = 1.0 + z * z / n_eff
    centre = (p + z * z / (2.0 * n_eff)) / denom
    half = (z * math.sqrt(p * (1.0 - p) / n_eff
                          + z * z / (4.0 * n_eff * n_eff))
            / denom)
    return max(0.0, centre - half), min(1.0, centre + half)


def ppi_estimate(labeled, f_population_mean=None, f_unlabeled=None,
                 population_n=None,
                 allow_all_pi_one_mismatch=False,
                 design_pi_min=None):
    # design_pi_min: pi stratum smallest according to Design, including
    # stratum that kebetulan zero tersampling (not visible from
    # labeled only). Without this floor pi only check pi that
    # observed; simulate() always its fill.
    lab = _validate_labeled(labeled)
    if len(lab) < 2:
        raise InputError("labeled minimal 2 item: variance design "
                         "not terestimasi from 1 item")
    if (f_population_mean is None) == (f_unlabeled is None):
        raise InputError("berikan exact one from f_population_mean "
                         "(sensus) or f_unlabeled (sample)")
    if population_n is not None:
        if not _is(population_n, int) \
                or not (len(lab) <= population_n <= 10 ** 9):
            raise InputError("population_n must int >= count labeled")
    if f_population_mean is not None:
        f_mean = _prob(f_population_mean, "f_population_mean")
        var_f = 0.0
        var_f_floor = 0.0
        n_f = None
        df_f = None
        f_source = "population_census"
    else:
        if not _is(f_unlabeled, list) or len(f_unlabeled) < 2 \
                or len(f_unlabeled) > MAX_N:
            raise InputError("f_unlabeled must list 2..cap score")
        vals = [_prob(v, "f_unlabeled[]") for v in f_unlabeled]
        n_f = len(vals)
        f_mean = sum(vals) / n_f
        # Momen second observed m2 = mean((f-mean)^2); var(mean)
        # plug-in = m2/(n_f-1). Sample small identical giving
        # m2=0 -> var_f=0 false (mean(f) is considered certain).
        # Floor: m2 replaced limit on Wilson z=1.0-nya
        # (pseudo-successful n_f*m2 from n_f, (f-mean)^2 in [0.1],
        # same like floor residual per stratum pi), then
        # var floor = u/(n_f-1). Component df_f below always
        # using variance effective this, also when var_f=0.
        _m2_f = sum((v - f_mean) ** 2 for v in vals) / n_f
        var_f = _m2_f / (n_f - 1)
        var_f_floor = (_wilson_ci(_m2_f, n_f,
                                  z=SE_FLOOR_WILSON_Z)[1]
                       / (n_f - 1))
        df_f = n_f - 1
        f_source = "unlabeled_sample"
    var_f_effective = max(var_f, var_f_floor)

    warnings = []
    codes = []
    if population_n is not None and population_n != len(lab) \
            and all(item["pi"] == 1.0 for item in lab):
        # Standalone: pi=1 for all labeled + population_n other
        # not consistent with design that stated caller
        # and giving SE 0 false -> reject. Inside simulate()
        # design full known: strata pi<1 can kebetulan zero
        # tersampling so that all labeled pi=1 even though population
        # more large; repetition that valid and must is calculated (CI
        # its narrow honest fail coverage), not crash stokastik.
        if not allow_all_pi_one_mismatch:
            raise InputError("all pi=1 but population_n != "
                             "count labeled: design not consistent")
        warnings.append(
            "all pi labeled=1 but population_n != n labeled: "
            "strata pi<1 zero tersampling; variance design can "
            "underestimate ketidakpastian strata that")
        codes.append("ALL_PI_ONE_STRATUM_UNSAMPLED")
    weights = [1.0 / item["pi"] for item in lab]
    if not all(math.isfinite(w) and w <= MAX_WEIGHT
               for w in weights):
        # Pertahanan berlapis in belakang floor pi: weight not
        # until / above cap never enter arithmetic.
        raise InputError("pi too small: weight IPW 1/pi not "
                         "until or above cap")
    # ESS diskalakan weight maximum: sum(w)**2 meluap (OverflowError)
    # for weight giant, form terskala identical in a way matematis
    # and never meluap.
    w_max = max(weights)
    scaled = [w / w_max for w in weights]
    ess = sum(scaled) ** 2 / sum(s * s for s in scaled)
    residuals = [item["y"] - item["f"] for item in lab]
    try:
        if population_n is not None:
            rectifier = sum(w * r for w, r in zip(weights, residuals)) \
                / population_n
            # (1-pi)/pi^2 written (1-pi)*w^2: pi**2 underflow to
            # 0.0 for pi very small then dividing zero.
            rect_components = [
                ((1.0 - item["pi"]) * w * w * r * r
                 / population_n ** 2, 1.0)
                for w, r, item in zip(weights, residuals, lab)]
            var_rect = sum(v for v, _df in rect_components)
            human = sum(w * item["y"]
                        for w, item in zip(weights, lab)) / population_n
            human_components = [
                ((1.0 - item["pi"]) * w * w * item["y"] * item["y"]
                 / population_n ** 2, 1.0)
                for w, item in zip(weights, lab)]
            var_human = sum(v for v, _df in human_components)
            mode = "horvitz_thompson"
        else:
            sw = sum(weights)
            rectifier = sum(w * r
                            for w, r in zip(weights, residuals)) / sw
            rect_components = [
                (w * w * (r - rectifier) ** 2 / sw ** 2, 1.0)
                for w, r in zip(weights, residuals)]
            var_rect = sum(v for v, _df in rect_components)
            human = sum(w * item["y"]
                        for w, item in zip(weights, lab)) / sw
            human_components = [
                (w * w * (item["y"] - human) ** 2 / sw ** 2, 1.0)
                for w, item in zip(weights, lab)]
            var_human = sum(v for v, _df in human_components)
            mode = "hajek"
        theta = f_mean + rectifier
        se = math.sqrt(var_f + var_rect)
        se_human = math.sqrt(var_human)
    except (OverflowError, ZeroDivisionError, ValueError) as exc:
        # Overflow arithmetic estimator = input degenerate, not
        # crash: InputError clean (exit 2 in CLI).
        raise InputError(
            f"pi too small: arithmetic estimator IPW meluap "
            f"({exc})") from None
    if not all(math.isfinite(v) for v in
               (theta, se, human, se_human, ess, rectifier)):
        raise InputError("pi too small: estimator IPW not "
                         "hingga")
    magnitude = max(abs(theta), abs(human), abs(rectifier),
                    se, se_human)
    if magnitude > MAX_ESTIMATE_MAGNITUDE:
        raise InputError(
            f"estimator IPW degenerate: magnitudo {magnitude:g} > "
            f"{MAX_ESTIMATE_MAGNITUDE:g} (estimand theta in [0,1]); "
            "pi too small toward population_n/design -- "
            "rejected fail-closed, not reported with CI "
            "terklamp that hide theta giant")
    if not (0.0 <= theta <= 1.0) or not (0.0 <= human <= 1.0):
        warnings.append(
            "theta/human-only outside [0.1]: estimate IPW "
            "bervarians large; CI diklamp to [0.1] but point "
            "estimate not -- read SE-nya")
        codes.append("THETA_OUTSIDE_UNIT_INTERVAL")
    if ess < 2.0:
        warnings.append(
            f"ESS labeled {ess:.3g} < 2: one weight IPW "
            "mendominasi sample; SE sandwich/design can "
            "underestimate ketidakpastian")
        codes.append("ESS_BELOW_2")
    ppi_components = list(rect_components)
    if df_f:
        # df f remain is calculated although var_f plug-in 0: its component
        # variance f effective (floor momen-second), not zero that
        # first missing from Satterthwaite at all.
        ppi_components.append((var_f_effective, float(df_f)))
    df_ppi = _satterthwaite_df(ppi_components)
    df_human = _satterthwaite_df(human_components)
    crit_ppi = _t975(df_ppi)
    crit_human = _t975(df_human)
    if (df_ppi is not None and df_ppi < 5.0) or \
            (df_human is not None and df_human < 5.0):
        warnings.append(
            "df Satterthwaite CI < 5: variance didominasi very "
            "sedikit item; coverage CI95 can far below "
            "nominal although critical t terkap used -- kumpulkan "
            "label more many, do not read CI as 95%")
        codes.append("SATTERTHWAITE_DF_BELOW_5")
    # Floor SE residual per stratum pi: variance plug-in zero/
    # almost zero (residual observed all zero, e.g.. y=f at 30
    # item pi=0.10 ESS=30) not evidence theta certain -- residual
    # population not observed can not-zero. Momen second residual
    # per stratum replaced limit on Wilson-nya (successful
    # pseudo = n_g * mean(r^2), trials n_g; r^2 in [0.1])
    # then var floor = sum_g (sum_i c_i) * u_g with c_i
    # koefisien variance design per item. In regime healthy floor
    # this only melebarkan seperlunya; CI width-zero impossible.
    _coef = []
    if population_n is not None:
        _coef = [(1.0 - item["pi"]) * w * w / population_n ** 2
                 for w, item in zip(weights, lab)]
        _resid_sq = [r * r for r in residuals]
    else:
        _sw = sum(weights)
        _coef = [w * w / _sw ** 2 for w in weights]
        _resid_sq = [(r - rectifier) ** 2 for r in residuals]
    _strata = {}
    for item, c_i, r2 in zip(lab, _coef, _resid_sq):
        g = _strata.setdefault(item["pi"], [0, 0.0, 0.0])
        g[0] += 1
        g[1] += c_i
        g[2] += r2
    _var_floor_rect = 0.0
    for _pi_g, (_n_g, _c_g, _r2_g) in _strata.items():
        _m2 = _r2_g / _n_g
        _u = _wilson_ci(_m2, _n_g, z=SE_FLOOR_WILSON_Z)[1]
        _var_floor_rect += _c_g * _u
    se_plugin = se
    se_floor = math.sqrt(var_f_effective + _var_floor_rect)
    # SE effective = komponenwise max (variance f effective +
    # max(variance rectifier plug-in, floor rectifier)):
    # >= SE plug-in and >= SE floor, not mencampur floor
    # f with rectifier plug-in that more small from
    # its floor or sebaliknya.
    se = math.sqrt(var_f_effective
                   + max(var_rect, _var_floor_rect))
    # Floor decision-grade: pi minimum < 0.10 or ESS < 30.
    # Coverage PPI collapsed measured in regime this (0.60-0.66 at
    # pi_c=0.01/ESS~27) and Satterthwaite not its repairing,
    # become statusnya INSUFFICIENT_DATA and CI PPI in-union
    # Wilson(ESS) as floor ketidakpastian (konservatif,
    # coverage flagged 1.00 in grid simulation). Regime healthy
    # (pi>=0.10 and ESS>=30) not changed at all.
    if design_pi_min is not None:
        design_pi_min = _prob(design_pi_min, "design_pi_min",
                              lo_open=True)
    min_pi_observed = min(item["pi"] for item in lab)
    min_pi = min_pi_observed
    if design_pi_min is not None:
        min_pi = min(min_pi, design_pi_min)
    status_reasons = []
    if design_pi_min is None:
        # Fail-closed structured: without deklarasi design,
        # floor pi only check pi observed; stratum pi
        # small that zero tersampling not visible from labeled
        # only. Regime healthy that mendeklarasikan
        # design_pi_min>=0.10 not terpengaruh.
        status_reasons.append(
            "design_pi_min not dideklarasikan: floor pi "
            "only check pi observed")
        warnings.append(
            "design_pi_min not dideklarasikan: floor "
            "decision-grade only check pi that observed in "
            "labeled; stratum pi small that kebetulan zero "
            "tersampling not visible -- status "
            "INSUFFICIENT_DATA, CI in-union Wilson ESS. "
            "Deklarasikan design_pi_min (pi stratum smallest "
            "according to design) for status decision-grade")
        codes.append("DESIGN_PI_MIN_UNDECLARED")
    if design_pi_min is not None \
            and design_pi_min > min_pi_observed:
        # Deklarasi not consistent: pi observed originate from
        # strata design, become pi design minimum cannot
        # exceed pi observed minimum.
        status_reasons.append(
            "design_pi_min exceed pi observed minimum "
            "(deklarasi design not consistent)")
        warnings.append(
            f"design_pi_min={design_pi_min:g} > pi observed "
            f"minimum {min_pi_observed:g}: deklarasi design "
            "not consistent -- status INSUFFICIENT_DATA")
        codes.append("DESIGN_PI_MIN_INCONSISTENT")
    if se_plugin == 0.0:
        status_reasons.append(
            "SE PPI plug-in exact 0 (residual observed degenerate)")
        warnings.append(
            "SE PPI plug-in exact 0: residual observed all zero/"
            "constant not evidence theta certain -- status "
            "INSUFFICIENT_DATA, CI is given floor SE residual + "
            "union Wilson ESS, not CI width-zero statused OK")
        codes.append("SE_ZERO_DEGENERATE")
    if not (0.0 <= theta <= 1.0) or not (0.0 <= human <= 1.0):
        status_reasons.append(
            "theta/human-only outside [0.1] (CI terklamp "
            "hide degenerasi)")
        if "THETA_OUTSIDE_UNIT_INTERVAL" not in codes:
            codes.append("THETA_OUTSIDE_UNIT_INTERVAL")
    if min_pi < PI_DECISION_FLOOR:
        status_reasons.append(
            f"pi labeled minimum {min_pi:g} < floor "
            f"decision-grade {PI_DECISION_FLOOR:g}")
        warnings.append(
            f"pi labeled minimum {min_pi:g} below floor "
            f"decision-grade {PI_DECISION_FLOOR:g}: coverage CI "
            "PPI collapsed measured in regime pi_concordant small "
            "(0.60-0.66 at pi_c=0.01) -- status "
            "INSUFFICIENT_DATA, CI in-union Wilson ESS, do not "
            "quote as decision-grade; naikkan pi stratum "
            "that to >= 0.10")
        codes.append("PI_BELOW_DECISION_FLOOR")
    if ess < ESS_DECISION_MIN:
        status_reasons.append(
            f"ESS labeled {ess:.3g} < {ESS_DECISION_MIN:g}")
        warnings.append(
            f"ESS labeled {ess:.3g} < {ESS_DECISION_MIN:g}: "
            "size sample effective too small for CI "
            "decision-grade -- status INSUFFICIENT_DATA, CI PPI "
            "in-union Wilson ESS")
        codes.append("ESS_SMALL")
    if f_source == "unlabeled_sample" \
            and n_f < F_UNLABELED_DECISION_MIN:
        status_reasons.append(
            f"sample f not labeled n_f={n_f} < "
            f"{F_UNLABELED_DECISION_MIN}")
        warnings.append(
            f"f_unlabeled only n_f={n_f} score (< "
            f"{F_UNLABELED_DECISION_MIN}): mean(f) from sample "
            "sekecil that not decision-grade -- status "
            "INSUFFICIENT_DATA, CI is given floor variance f "
            "momen-second + union Wilson ESS; kumpulkan score "
            "not labeled more many or berikan sensus "
            "f_population_mean")
        codes.append("F_UNLABELED_SMALL")
    if f_source == "unlabeled_sample" and var_f == 0.0:
        status_reasons.append(
            "variance f not labeled observed exact 0 (all "
            "score identical)")
        warnings.append(
            "all score f_unlabeled identical (var_f plug-in "
            "exact 0): that not evidence mean(f) population certain "
            "-- status INSUFFICIENT_DATA, variance mean(f) "
            "is given floor momen-second Wilson and df_f remain "
            "is calculated, CI in-union Wilson ESS; if f indeed "
            "constant according to sensus, berikan "
            "f_population_mean")
        codes.append("F_UNLABELED_ZERO_VARIANCE")
    # df Satterthwaite < 5: coverage CI can far below
    # nominal (docstring module) -- status not OK, not
    # warning only above status OK.
    _df_below = [name for name, _df in
                 (("PPI", df_ppi), ("human-only", df_human))
                 if _df is not None and _df < 5.0]
    if _df_below:
        status_reasons.append(
            "df Satterthwaite < 5 ("
            + ", ".join(_df_below)
            + "): variance didominasi very sedikit item, "
            "coverage CI95 not decision-grade")
    # Consistency population_n/pi/n (HT + design terdeklarasi):
    # n_labeled far below N*design_pi_min or
    # sum(1/pi) far from N mean pi/N/n wrong record --
    # CI narrow from design that not consistent not evidence.
    # d konservatif = min(design, pi observed minimum) so that
    # deklarasi design that already not consistent not is calculated
    # two times. Limit tail: Chernoff KL Binomial(N, d) for
    # n (kopling: pi_i >= d all), Bernstein for sum(1/pi)
    # (mean N, variance <= N(1-d)/d, suku <= 1/d).
    _sum_inv_pi = sum(weights)
    _design_consistency = None
    if population_n is not None and design_pi_min is not None:
        _d = min(design_pi_min, min_pi_observed)
        _n_lab = len(lab)
        _expected_min_n = population_n * design_pi_min
        _log10_n_bound = 0.0
        if _n_lab < population_n * _d:
            _a = _n_lab / population_n
            if _d >= 1.0:
                _log10_n_bound = -999.0
            else:
                _kl = (_a * math.log(_a / _d)
                       + (1.0 - _a)
                       * math.log((1.0 - _a) / (1.0 - _d)))
                _log10_n_bound = max(
                    -999.0,
                    -population_n * _kl / math.log(10.0))
        _t_w = abs(_sum_inv_pi - population_n)
        _var_w_max = population_n * (1.0 - _d) / _d
        _log10_w_bound = 0.0
        if _t_w > 0.0:
            _bern = (_t_w * _t_w
                     / (2.0 * _var_w_max
                        + 2.0 * _t_w / (3.0 * _d)))
            _log10_w_bound = max(
                -999.0,
                (math.log(2.0) - _bern) / math.log(10.0))
        _log10_thresh = math.log10(
            DESIGN_CONSISTENCY_TAIL_BOUND)
        _design_consistency = {
            "checked": True,
            "population_n": population_n,
            "design_pi_min": design_pi_min,
            "d_conservative": _d,
            "n_labeled": _n_lab,
            "expected_min_n_labeled": _expected_min_n,
            "n_lower_tail_log10_bound": _log10_n_bound,
            "sum_inv_pi_labeled": _sum_inv_pi,
            "sum_inv_pi_ratio_to_population_n":
                _sum_inv_pi / population_n,
            "sum_inv_pi_bernstein_log10_bound": _log10_w_bound,
            "tail_bound_threshold":
                DESIGN_CONSISTENCY_TAIL_BOUND,
            "consistent": (_log10_n_bound >= _log10_thresh
                           and _log10_w_bound >= _log10_thresh),
            "interpretation": (
                "pass (consistent=true) not evidence "
                "population_n/pi correct: ratio menengah "
                "sum(1/pi)/N or n moderat below "
                "expectation can pass limit tail >= 1e-3, "
                "terutama N small/design_pi_min small; "
                "inspection only arrest inkonsistensi "
                "ekstrem"),
        }
        if _log10_n_bound < _log10_thresh:
            status_reasons.append(
                f"n labeled {_n_lab} far below expectation "
                f"design N*design_pi_min={_expected_min_n:g} "
                f"(limit tail Chernoff log10 "
                f"{_log10_n_bound:.1f} < "
                f"{_log10_thresh:g}): population_n/pi/n not "
                "konsisten")
            warnings.append(
                f"n labeled {_n_lab} not consistent with "
                f"population_n={population_n} and "
                f"design_pi_min={design_pi_min:g} (expectation "
                f"n >= {_expected_min_n:g}; limit tail below "
                f"Binomial/Chernoff log10 {_log10_n_bound:.1f}) "
                "-- status INSUFFICIENT_DATA, CI in-union "
                "Wilson ESS; check population_n/pi that "
                "recorded, CI narrow design this not evidence")
            codes.append("N_LABELED_BELOW_DESIGN_EXPECTATION")
        if _log10_w_bound < _log10_thresh:
            status_reasons.append(
                f"sum(1/pi) labeled {_sum_inv_pi:g} far from "
                f"population_n={population_n} (ratio "
                f"{_sum_inv_pi / population_n:.3g}; limit "
                f"Bernstein log10 {_log10_w_bound:.1f} < "
                f"{_log10_thresh:g}): population_n/pi not "
                "konsisten")
            warnings.append(
                f"sum(1/pi) labeled {_sum_inv_pi:g} not "
                f"consistent with population_n={population_n} "
                "(expectation sum(1/pi) = N at design pi that "
                f"recorded; limit Bernstein log10 "
                f"{_log10_w_bound:.1f}) -- status "
                "INSUFFICIENT_DATA, CI in-union Wilson ESS; "
                "check population_n/pi that recorded")
            codes.append(
                "SUM_INV_PI_INCONSISTENT_WITH_POPULATION_N")
    status = "INSUFFICIENT_DATA" if status_reasons else "OK"
    ci_ppi = [min(1.0, max(0.0, theta - crit_ppi * se)),
              min(1.0, max(0.0, theta + crit_ppi * se))]
    if status == "INSUFFICIENT_DATA":
        _pwl, _pwh = _wilson_ci(theta, ess)
        ci_ppi = [min(ci_ppi[0], _pwl), max(ci_ppi[1], _pwh)]
    # Human-only: union with Wilson(ESS) -- zero positive
    # tersampling giving SE design 0 and CI [0.0] false.
    _wl, _wh = _wilson_ci(human, ess)
    ci_human = [min(_wl, max(0.0, human - crit_human * se_human)),
                max(_wh, min(1.0, human + crit_human * se_human))]
    naive = sum(item["y"] for item in lab) / len(lab)
    return {
        "schema": SCHEMA,
        "mode": mode,
        "status": status,
        "status_reasons": status_reasons,
        "f_source": f_source,
        "n_labeled": len(lab),
        "ess_labeled": ess,
        "min_pi_labeled": min_pi,
        "min_pi_observed": min_pi_observed,
        "design_pi_min": design_pi_min,
        "design_pi_min_declared": design_pi_min is not None,
        "population_n": population_n,
        "sum_inv_pi_labeled": _sum_inv_pi,
        "design_consistency": _design_consistency,
        "f_mean": f_mean,
        "f_unlabeled_n": n_f,
        "f_var_mean_plugin": var_f,
        "f_var_mean_floor": var_f_floor,
        "f_var_mean_effective": var_f_effective,
        "f_df": df_f,
        "rectifier": rectifier,
        "theta_ppi": theta,
        "se_ppi": se,
        "se_ppi_plugin": se_plugin,
        "se_ppi_floor": se_floor,
        "ci95_ppi": ci_ppi,
        "ci95_crit_ppi": crit_ppi,
        "ci95_df_ppi": df_ppi,
        "theta_human_only_ipw": human,
        "se_human_only": se_human,
        "ci95_human_only": ci_human,
        "ci95_crit_human_only": crit_human,
        "ci95_df_human_only": df_human,
        "theta_naive_unweighted_biased_by_design": naive,
        "warnings": warnings,
        "warning_codes": codes,
        "caveat": ("CI critical t Satterthwaite terkap 3.0 (df "
                   "kontribusi variance); human-only in-union Wilson "
                   "ESS; pi minimum < 0.10, ESS < 30, "
                   "design_pi_min not terdeklarasi, SE plug-in 0, "
                   "theta/human outside [0.1], df Satterthwaite "
                   "< 5, sample f_unlabeled n_f < 30 or "
                   "var_f exact 0 (all score identical; variance "
                   "mean(f) is given floor momen-second Wilson "
                   "and df_f remain is calculated), or "
                   "population_n/pi/n not consistent "
                   "(n labeled far below N*design_pi_min "
                   "or sum(1/pi) far from N, limit tail "
                   "Chernoff/Bernstein < 1e-3; field "
                   "design_consistency; pass consistency "
                   "not evidence pi/N correct -- ratio menengah "
                   "sum(1/pi)/N can pass limit tail >= 1e-3 "
                   "terutama at N small) -> status "
                   "INSUFFICIENT_DATA and CI PPI also in-union "
                   "Wilson ESS (coverage collapsed measured in regime "
                   "that); SE PPI always is given floor momen-second "
                   "residual per stratum pi. Variance rectifier "
                   "estimator design "
                   "Poisson/Hajek sandwich. pi must chance sampling "
                   "actually that recorded; pi wrong record = bias. "
                   "PPI more narrow only if f berkorelasi enough "
                   "with y. df<5: coverage can far below "
                   "nominal (status INSUFFICIENT_DATA)."),
    }


# --- Simulation ground-truth known --------------------------------------

def simulate(params=None):
    params = {} if params is None else params
    if not _is(params, dict):
        raise InputError("parameter simulation must object")
    allowed = {"prevalence", "judge_sensitivity", "judge_specificity",
               "rater2_sensitivity", "rater2_specificity",
               "population_n", "pi_discordant", "pi_concordant",
               "reps", "seed"}
    for k in params:
        if k not in allowed:
            raise InputError(f"key not known {k!r}")
    prevalence = _prob(params.get("prevalence", 0.3), "prevalence",
                       lo_open=True, hi_open=True)
    j_sens = _prob(params.get("judge_sensitivity", 0.9),
                   "judge_sensitivity")
    j_spec = _prob(params.get("judge_specificity", 0.85),
                   "judge_specificity")
    r_sens = _prob(params.get("rater2_sensitivity", 0.85),
                   "rater2_sensitivity")
    r_spec = _prob(params.get("rater2_specificity", 0.8),
                   "rater2_specificity")
    pop_n = params.get("population_n", 2000)
    if not _is(pop_n, int) or not (50 <= pop_n <= MAX_POP):
        raise InputError(f"population_n must int 50..{MAX_POP}")
    pi_d = _prob(params.get("pi_discordant", 0.5), "pi_discordant",
                 lo_open=True)
    pi_c = _prob(params.get("pi_concordant", 0.1), "pi_concordant",
                 lo_open=True)
    reps = params.get("reps", 400)
    if not _is(reps, int) or not (10 <= reps <= MAX_REPS):
        raise InputError(f"reps must int 10..{MAX_REPS}")
    if reps * pop_n > MAX_SIM_WORK:
        raise InputError("reps*population_n exceed cap work simulation")
    seed = params.get("seed", 20261212)
    if not _is(seed, int) or abs(seed) > 10 ** 18:
        raise InputError("seed must int |seed| <= 10^18")

    rng = random.Random(seed)
    sums = {"ppi": 0.0, "human": 0.0, "naive": 0.0,
            "ppi_sq": 0.0, "human_sq": 0.0,
            "width_ppi": 0.0, "width_human": 0.0,
            "cover_ppi": 0, "cover_human": 0, "n_labeled": 0.0,
            "cover_ppi_param": 0, "cover_human_param": 0}
    reps_evaluated = 0
    reps_insufficient = 0
    skipped_empty = 0
    skipped_singleton = 0
    skipped_estimator_error = 0
    n_labeled_all_reps = 0
    for _ in range(reps):
        labeled = []
        f_sum = 0
        y_sum = 0
        for _i in range(pop_n):
            y = 1 if rng.random() < prevalence else 0
            judge = 1 if rng.random() < (j_sens if y else 1 - j_spec) else 0
            rater2 = 1 if rng.random() < (r_sens if y else 1 - r_spec) else 0
            f_sum += judge
            y_sum += y
            pi = pi_d if judge != rater2 else pi_c
            if rng.random() < pi:
                labeled.append({"y": y, "f": float(judge), "pi": pi})
        n_labeled_all_reps += len(labeled)
        if len(labeled) < 2:
            # Estimator not terdefinisi (<2 labeled): skip +
            # count. pi small valid must not crash stokastik
            # only because seed kebetulan giving 0/1 labeled.
            if labeled:
                skipped_singleton += 1
            else:
                skipped_empty += 1
            continue
        try:
            est = ppi_estimate(
                labeled, f_population_mean=f_sum / pop_n,
                population_n=pop_n,
                allow_all_pi_one_mismatch=True,
                design_pi_min=min(pi_d, pi_c))
        except InputError:
            # E.g.. pi design below floor pi / magnitudo
            # estimator degenerate at repetition this. Skip +
            # count, do not crash; status insufficient below
            # that menghakimi its result.
            skipped_estimator_error += 1
            continue
        reps_evaluated += 1
        reps_insufficient += est["status"] == "INSUFFICIENT_DATA"
        sums["ppi"] += est["theta_ppi"]
        sums["human"] += est["theta_human_only_ipw"]
        sums["naive"] += est["theta_naive_unweighted_biased_by_design"]
        sums["ppi_sq"] += (est["theta_ppi"] - prevalence) ** 2
        sums["human_sq"] += (est["theta_human_only_ipw"]
                             - prevalence) ** 2
        sums["width_ppi"] += est["ci95_ppi"][1] - est["ci95_ppi"][0]
        sums["width_human"] += (est["ci95_human_only"][1]
                                - est["ci95_human_only"][0])
        # Estimand CI is flat-flat population terrealisasi
        # y_bar (finite population), not parameter prevalence:
        # variance design conditional at population that terwujud.
        # Coverage toward parameter reported separate and
        # indeed more low because y_bar itself fluctuating.
        y_bar = y_sum / pop_n
        sums["cover_ppi"] += (est["ci95_ppi"][0] <= y_bar
                              <= est["ci95_ppi"][1])
        sums["cover_human"] += (est["ci95_human_only"][0] <= y_bar
                                <= est["ci95_human_only"][1])
        sums["cover_ppi_param"] += (est["ci95_ppi"][0] <= prevalence
                                    <= est["ci95_ppi"][1])
        sums["cover_human_param"] += (
            est["ci95_human_only"][0] <= prevalence
            <= est["ci95_human_only"][1])
        sums["n_labeled"] += est["n_labeled"]
    denom = reps_evaluated
    skipped = (skipped_empty + skipped_singleton
               + skipped_estimator_error)
    if denom == 0:
        status = "INSUFFICIENT_DATA"
        status_reason = ("no repetition with >=2 item "
                         "labeled terestimasi; metric null, not "
                         "nol")
    elif denom < MIN_EVALUATED_REPS or skipped > denom:
        status = "INSUFFICIENT_DATA"
        status_reason = (
            f"only {denom} from {reps} repetition terestimasi "
            f"({skipped} terlewati); metric on denominator "
            "counted conditional at repetition terestimasi")
    elif (reps_insufficient * 2 >= denom
          or (reps_insufficient + skipped) * 2 >= reps):
        # Mayoritas-or-separuh: separuh repetition flagged, or
        # flagged+terlewati achieve separuh repetition is requested,
        # not design decision-grade although denominator
        # terestimasi visible mayoritas OK.
        status = "INSUFFICIENT_DATA"
        status_reason = (
            f"{reps_insufficient} from {denom} repetition "
            f"terestimasi statused INSUFFICIENT_DATA in "
            f"estimator ({skipped} terlewati from {reps} "
            "is requested; pi design minimum "
            f"{min(pi_d, pi_c):g} vs floor {PI_DECISION_FLOOR:g} "
            "and/or ESS < "
            f"{ESS_DECISION_MIN:g}); metric remain reported "
            "but design this not decision-grade -- naikkan "
            "pi stratum small to >= 0.10")
    else:
        status = "OK"
        status_reason = None
    return {
        "schema": SCHEMA,
        "mode": "SIMULATION_ONLY_NOT_PRODUCTION",
        "ground_truth_prevalence": prevalence,
        "params": {
            "judge_sensitivity": j_sens, "judge_specificity": j_spec,
            "rater2_sensitivity": r_sens, "rater2_specificity": r_spec,
            "population_n": pop_n, "pi_discordant": pi_d,
            "pi_concordant": pi_c, "reps": reps, "seed": seed,
        },
        "status": status,
        "status_reason": status_reason,
        "reps_evaluated": reps_evaluated,
        "reps_insufficient_data": reps_insufficient,
        "frac_reps_insufficient_data": (
            reps_insufficient / denom if denom else None),
        "denominator_reps": reps_evaluated,
        "reps_skipped_insufficient_labeled":
            skipped_empty + skipped_singleton,
        "reps_skipped_empty": skipped_empty,
        "reps_skipped_singleton": skipped_singleton,
        "reps_skipped_estimator_error": skipped_estimator_error,
        "mean_n_labeled": (sums["n_labeled"] / denom
                           if denom else None),
        "mean_n_labeled_per_requested_rep":
            n_labeled_all_reps / reps,
        "bias_ppi": (sums["ppi"] / denom - prevalence
                     if denom else None),
        "bias_human_only_ipw": (sums["human"] / denom - prevalence
                                if denom else None),
        "bias_naive_unweighted": (sums["naive"] / denom - prevalence
                                  if denom else None),
        "rmse_ppi": (math.sqrt(sums["ppi_sq"] / denom)
                     if denom else None),
        "rmse_human_only": (math.sqrt(sums["human_sq"] / denom)
                            if denom else None),
        "coverage95_ppi_finite_population_mean":
            (sums["cover_ppi"] / denom if denom else None),
        "coverage95_human_only_finite_population_mean":
            (sums["cover_human"] / denom if denom else None),
        "coverage95_ppi_vs_prevalence_parameter":
            (sums["cover_ppi_param"] / denom if denom else None),
        "coverage95_human_only_vs_prevalence_parameter":
            (sums["cover_human_param"] / denom if denom else None),
        "mean_ci_width_ppi": (sums["width_ppi"] / denom
                              if denom else None),
        "mean_ci_width_human_only": (sums["width_human"] / denom
                                     if denom else None),
        "caveat": ("Simulation: label human = correctness without error, "
                   "pi known exactly, parameter remain. Number this "
                   "not prove performance in population real and "
                   "not claim superioritas; f that weak make "
                   "PPI same width or more width from human-only."),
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


def self_test():
    checks = []

    def check(name, cond, detail=None):
        if not cond:
            raise AssertionError(f"{name} :: {detail!r}")
        checks.append(name)

    # Dawid-Skene memulihkan parameter simulation.
    rng = random.Random(42)
    labels_a, labels_b = [], []
    for _ in range(6000):
        y = 1 if rng.random() < 0.3 else 0
        labels_a.append(1 if rng.random() < (0.9 if y else 0.15) else 0)
        labels_b.append(1 if rng.random() < (0.8 if y else 0.1) else 0)
    ds = dawid_skene(labels_a, labels_b)
    check("DS prevalence recover",
          abs(ds["prevalence_latent"] - 0.3) < 0.05, ds)
    check("DS sens/spec judge A recover",
          abs(ds["raters"][0]["sensitivity"] - 0.9) < 0.06
          and abs(ds["raters"][0]["specificity"] - 0.85) < 0.06, ds)
    check("DS sens/spec judge B recover",
          abs(ds["raters"][1]["sensitivity"] - 0.8) < 0.06
          and abs(ds["raters"][1]["specificity"] - 0.9) < 0.06, ds)
    post = ds["posterior_y1_by_pattern"]
    check("DS posterior pattern reasonable",
          post["11"] > 0.9 and post["00"] < 0.1
          and post["00"] < post["01"] < post["11"]
          and post["00"] < post["10"] < post["11"], post)
    check("DS konvergen", ds["converged"] is True, ds["iterations"])
    # Identifikasi DS: although point inisialisasi 0.8 memulihkan
    # parameter, kontinum equivalent-loglik must reported --
    # range prevalence width + code DS_NOT_IDENTIFIED.
    check("DS range equivalent-loglik reported + diperingatkan",
          "DS_NOT_IDENTIFIED" in ds["warning_codes"]
          and ds["identifiability"]
          ["prevalence_range_near_max_loglik"][1]
          - ds["identifiability"]
          ["prevalence_range_near_max_loglik"][0] > 0.05, ds)
    # Point not teridentifikasi: status not OK + point marked.
    check("DS not teridentifikasi status NOT_IDENTIFIED + point marked",
          ds["status"] == "NOT_IDENTIFIED"
          and ds["point_estimate_flagged"] is True
          and ds["point_estimate_reliable"] is False, ds)
    # Invariant scale weight: loglik/range/code/status same at
    # weight x0,01/x1/x100 (point in kontinum equivalent indeed
    # arbitrary and marked; that invariant is diagnostiknya).
    _w_ds = [2.0 if _a != _b else 10.0
             for _a, _b in zip(labels_a, labels_b)]
    _scaled = [dawid_skene(labels_a, labels_b,
                           weights=[x * _s for x in _w_ds],
                           oversampled=True)
               for _s in (0.01, 1.0, 100.0)]
    check("DS tolerance loglik invariant scale weight",
          all(abs(_r["log_likelihood"] / _s
                  - _scaled[1]["log_likelihood"]) < 1e-6
              for _r, _s in zip(_scaled, (0.01, 1.0, 100.0)))
          and all(_r["status"] == _scaled[1]["status"]
              and _r["warning_codes"] == _scaled[1]["warning_codes"]
              and abs(_r["identifiability"]
                      ["prevalence_range_near_max_loglik"][0]
                      - _scaled[1]["identifiability"]
                      ["prevalence_range_near_max_loglik"][0]) < 0.01
              and abs(_r["identifiability"]
                      ["prevalence_range_near_max_loglik"][1]
                      - _scaled[1]["identifiability"]
                      ["prevalence_range_near_max_loglik"][1]) < 0.01
              for _r in _scaled), _scaled)
    # Non-konvergensi coded + status not OK.
    _nc = dawid_skene([0, 1, 1, 0] * 25, [0, 1, 0, 0] * 25,
                      max_iter=1)
    check("DS non-konvergensi coded + status not OK",
          _nc["converged"] is False
          and "DS_NOT_CONVERGED" in _nc["warning_codes"]
          and _nc["status"] != "OK", _nc)
    # B1 round3: tol large pass first (tol=0.9 status OK
    # converged 1 iteration, point almost inisialisasi). Now
    # tol > 1e-6 rejected InputError; tol exact kap accepted.
    def _tol_ditolak(_tol):
        try:
            dawid_skene(labels_a, labels_b, tol=_tol)
        except InputError:
            return True
        return False
    check("DS tol large 0.05/0.9 rejected, kap 1e-6 accepted",
          _tol_ditolak(0.05) and _tol_ditolak(0.9)
          and _tol_ditolak(2e-6)
          and not _tol_ditolak(1e-6))
    # Label-switching senyap old: judge true sens=spec=0.30
    # (pattern exact prevalence 0.30) -- EM single report
    # prevalence ~0.62 sens ~0.72 without warning. Now must
    # exists code identifikasi/label-switch.
    _A, _B = [], []
    for _a in (0, 1):
        for _b in (0, 1):
            _p = (0.3 * (0.3 if _a else 0.7) * (0.3 if _b else 0.7)
                  + 0.7 * (0.7 if _a else 0.3)
                  * (0.7 if _b else 0.3))
            _c = round(20000 * _p)
            _A += [_a] * _c
            _B += [_b] * _c
    _flip = dawid_skene(_A, _B)
    check("DS label-switching not senyap",
          "DS_NOT_IDENTIFIED" in _flip["warning_codes"]
          and "DS_LABEL_SWITCH_EQUIVALENT"
          in _flip["warning_codes"], _flip)
    # Oversample discordant: without weight = status insufficient
    # + code; with weight 1/pi prevalence back near DS
    # population full (pattern exact, pi_d=0.5/pi_c=0.1).
    _full_A, _full_B, _s_A, _s_B, _s_w = [], [], [], [], []
    for _a in (0, 1):
        for _b in (0, 1):
            _p = (0.3 * (0.9 if _a else 0.1)
                  * (0.85 if _b else 0.15)
                  + 0.7 * (0.15 if _a else 0.85)
                  * (0.2 if _b else 0.8))
            _c = round(20000 * _p)
            _full_A += [_a] * _c
            _full_B += [_b] * _c
            _pi = 0.5 if _a != _b else 0.1
            _cs = round(_c * _pi)
            _s_A += [_a] * _cs
            _s_B += [_b] * _cs
            _s_w += [1.0 / _pi] * _cs
    _raw = dawid_skene(_s_A, _s_B, oversampled=True)
    _wtd = dawid_skene(_s_A, _s_B, weights=_s_w, oversampled=True)
    _full = dawid_skene(_full_A, _full_B)
    check("DS oversample without weight insufficient + code",
          _raw["status"] == "INSUFFICIENT_DATA"
          and "OVERSAMPLE_UNWEIGHTED" in _raw["warning_codes"],
          _raw)
    check("DS weighted 1/pi recover near population full",
          abs(_wtd["prevalence_latent"]
              - _full["prevalence_latent"]) < 0.02
          and abs(_raw["prevalence_latent"]
                  - _full["prevalence_latent"]) > 0.05,
          (_wtd["prevalence_latent"], _raw["prevalence_latent"],
           _full["prevalence_latent"]))
    # B2: weight constant at oversample not mengoreksi what
    # also -- rejected structured, not pass OK.
    _const_w = dawid_skene(_s_A, _s_B,
                           weights=[2.0] * len(_s_A),
                           oversampled=True)
    check("DS oversample weight constant rejected structured",
          _const_w["status"] == "INSUFFICIENT_DATA"
          and "OVERSAMPLE_CONSTANT_WEIGHTS"
          in _const_w["warning_codes"]
          and _const_w["sampling"]["constant_weights"] is True,
          _const_w)
    # Weight almost constant ratio 1.05 at oversample:
    # warning coded only, NOT rejection constant --
    # weight valid oversample light can varying sekecil that.
    _near_w = dawid_skene(
        _s_A, _s_B,
        weights=[1.0 if i % 2 == 0 else 1.05
                 for i in range(len(_s_A))],
        oversampled=True)
    check("DS weight almost constant 1.05 diperingatkan only",
          "OVERSAMPLE_WEIGHTS_NEAR_CONSTANT"
          in _near_w["warning_codes"]
          and "OVERSAMPLE_CONSTANT_WEIGHTS"
          not in _near_w["warning_codes"]
          and _near_w["sampling"]["near_constant_weights"] is True
          and abs(_near_w["sampling"]["weight_ratio_max_min"]
                  - 1.05) < 1e-12, _near_w)
    # Degenerate: all zero not crash, exists warning; code
    # per-judge not terduplikasi in list code.
    deg = dawid_skene([0] * 50, [0] * 50)
    check("DS degenerate safe + warning",
          bool(deg["warnings"])
          and math.isfinite(deg["prevalence_latent"]), deg)
    check("DS warning_codes terdedup",
          len(deg["warning_codes"])
          == len(set(deg["warning_codes"]))
          and deg["warning_codes"].count("RATER_BELOW_CHANCE")
          == 1, deg["warning_codes"])

    # PPI hand: f_mean sensus 0.4, N=100, two labeled pi=0.5.
    # rectifier = ((1-1)/.5 + (0-1)/.5)/100 = -0.02 -> theta 0.38
    hand = ppi_estimate(
        [{"y": 1, "f": 1.0, "pi": 0.5},
         {"y": 0, "f": 1.0, "pi": 0.5}],
        f_population_mean=0.4, population_n=100)
    check("PPI rectifier hand", abs(hand["theta_ppi"] - 0.38) < 1e-12,
          hand)
    check("human-only HT hand",
          abs(hand["theta_human_only_ipw"] - 0.02) < 1e-12, hand)
    check("ESS pi uniform = n", abs(hand["ess_labeled"] - 2.0) < 1e-12)
    # Hajek without N: weight same -> rectifier flat-flat residual.
    hajek = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": 0.1},
         {"y": 0, "f": 0.0, "pi": 0.1}],
        f_population_mean=0.2)
    check("PPI Hajek hand", abs(hajek["theta_ppi"] - 0.7) < 1e-12,
          hajek)

    # Regression EGM merge blocker: pi very small first crash
    # OverflowError in ESS (1e-200, HT+Hajek) or theta giant
    # without warning (1e-100 HT theta ~1e98). Its second now
    # InputError clean in second mode.
    def _ditolak(call):
        try:
            call()
        except InputError:
            return True
        except BaseException:
            return False
        return False

    for mode_name, pop in (("HT", 100), ("Hajek", None)):
        check(f"pi 1e-200/1e-100 {mode_name} InputError not "
              "OverflowError/theta giant",
              all(_ditolak(lambda pi=pi, pop=pop: ppi_estimate(
                  [{"y": 1, "f": 0.0, "pi": pi},
                   {"y": 0, "f": 0.0, "pi": 0.5}],
                  f_population_mean=0.5, population_n=pop))
                  for pi in (1e-200, 1e-100)))
    # Floor pi inklusif: pi exact 1e-6 Hajek accepted, but
    # dominasi weight + theta outside [0.1] must diperingatkan.
    floor_hajek = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": MIN_PI},
         {"y": 0, "f": 0.0, "pi": 0.5}],
        f_population_mean=0.5)
    check("pi exact floor Hajek accepted + warning ESS/[0.1]",
          floor_hajek["ess_labeled"] < 2.0
          and len(floor_hajek["warnings"]) >= 2, floor_hajek)
    # Layer second: pi exact floor but population_n small
    # giving theta ~1e4 -- rejected magnitudo, not diloloskan
    # only because pass floor.
    check("pi floor HT magnitudo giant rejected",
          _ditolak(lambda: ppi_estimate(
              [{"y": 1, "f": 0.0, "pi": MIN_PI},
               {"y": 0, "f": 0.0, "pi": 0.5}],
              f_population_mean=0.5, population_n=100)))
    # Theta moderat outside [0.1] accepted with warning,
    # not silent-silent and not rejected berlebihan.
    outside = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": 0.01},
         {"y": 0, "f": 0.0, "pi": 0.5}],
        f_population_mean=0.5, population_n=100)
    check("theta moderat outside [0.1] + warning",
          abs(outside["theta_ppi"] - 1.5) < 1e-12
          and bool(outside["warnings"]), outside)

    # Regression coverage: zero positive tersampling -> human-only
    # SE design 0, CI old [0.0] false; union Wilson ESS must
    # upper > 0. And critical PPI Satterthwaite > z normal when
    # variance didominasi sedikit item.
    _zero = ppi_estimate(
        [{"y": 0, "f": 0.1, "pi": 0.5}] * 5
        + [{"y": 0, "f": 0.0, "pi": 0.1}] * 5,
        f_population_mean=0.05, population_n=1000)
    check("human-only zero positive: CI not [0.0] false",
          _zero["se_human_only"] == 0.0
          and _zero["ci95_human_only"][1] > 0.05, _zero)
    _dom = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": 0.5},
         {"y": 0, "f": 0.0, "pi": 0.5},
         {"y": 0, "f": 0.0, "pi": 0.5},
         {"y": 0, "f": 0.0, "pi": 0.5}],
        f_population_mean=0.1, population_n=100)
    check("critical Satterthwaite > z when df small",
          _dom["ci95_df_ppi"] is not None
          and _dom["ci95_crit_ppi"] > Z95, _dom)

    # Floor decision-grade: pi minimum 0.01 -> status
    # INSUFFICIENT_DATA + code + CI PPI minimal selebar Wilson
    # ESS; regime healthy pi>=0.10 & ESS>=30 status OK without code
    # floor (control healthy not dilemahkan/changed).
    _floor = ppi_estimate(
        [{"y": 1, "f": 0.9, "pi": 0.5}] * 20
        + [{"y": 0, "f": 0.1, "pi": 0.5}] * 20
        + [{"y": 0, "f": 0.1, "pi": 0.01}] * 2,
        f_population_mean=0.3, population_n=2000,
        design_pi_min=0.01)
    _fwl, _fwh = _wilson_ci(_floor["theta_ppi"],
                            _floor["ess_labeled"])
    check("pi<0.10 status insufficient + code + union Wilson ESS",
          _floor["status"] == "INSUFFICIENT_DATA"
          and "PI_BELOW_DECISION_FLOOR" in _floor["warning_codes"]
          and _floor["ci95_ppi"][0] <= _fwl + 1e-12
          and _floor["ci95_ppi"][1] >= _fwh - 1e-12, _floor)
    # Fixture healthy consistent design: sum(1/pi)=30*2+70*10=760
    # = population_n, n=100 >= 760*0.10.
    _healthy = ppi_estimate(
        [{"y": 1, "f": 0.9, "pi": 0.5}] * 30
        + [{"y": 0, "f": 0.1, "pi": 0.1}] * 70,
        f_population_mean=0.3, population_n=760,
        design_pi_min=0.1)
    check("regime healthy pi>=0.10 ESS>=30 terdeklarasi status OK",
          _healthy["status"] == "OK"
          and "PI_BELOW_DECISION_FLOOR"
          not in _healthy["warning_codes"]
          and "ESS_SMALL" not in _healthy["warning_codes"]
          and "DESIGN_PI_MIN_UNDECLARED"
          not in _healthy["warning_codes"]
          and _healthy["design_consistency"]["consistent"]
          is True,
          _healthy)
    # B3: construction healthy that same Without deklarasi
    # design_pi_min must not senyap OK -- floor only
    # check pi observed.
    _undeclared = ppi_estimate(
        [{"y": 1, "f": 0.9, "pi": 0.5}] * 30
        + [{"y": 0, "f": 0.1, "pi": 0.1}] * 70,
        f_population_mean=0.3, population_n=760)
    check("without design_pi_min insufficient + code (B3)",
          _undeclared["status"] == "INSUFFICIENT_DATA"
          and "DESIGN_PI_MIN_UNDECLARED"
          in _undeclared["warning_codes"]
          and _undeclared["design_pi_min_declared"] is False
          and _undeclared["ci95_ppi"][1]
          - _undeclared["ci95_ppi"][0]
          > _healthy["ci95_ppi"][1] - _healthy["ci95_ppi"][0],
          _undeclared)
    _inconsistent = ppi_estimate(
        [{"y": 1, "f": 0.9, "pi": 0.5}] * 30
        + [{"y": 0, "f": 0.1, "pi": 0.5}] * 30,
        f_population_mean=0.5, population_n=120,
        design_pi_min=0.9)
    check("design_pi_min not consistent insufficient + code",
          _inconsistent["status"] == "INSUFFICIENT_DATA"
          and "DESIGN_PI_MIN_INCONSISTENT"
          in _inconsistent["warning_codes"], _inconsistent)
    # B1 breaker 1: 30 item y=f pi=0.10 ESS=30 first CI
    # [0.5.0.5] status OK. Now SE plug-in 0 -> insufficient,
    # floor SE > 0, CI minimal selebar Wilson ESS.
    _b1 = ppi_estimate(
        [{"y": 1, "f": 1.0, "pi": 0.10}] * 15
        + [{"y": 0, "f": 0.0, "pi": 0.10}] * 15,
        f_population_mean=0.5, design_pi_min=0.10)
    _b1_wl, _b1_wh = _wilson_ci(0.5, 30.0)
    check("B1 SE=0 regime healthy not OK + union Wilson ESS",
          _b1["status"] == "INSUFFICIENT_DATA"
          and _b1["se_ppi_plugin"] == 0.0
          and _b1["se_ppi_floor"] > 0.0
          and "SE_ZERO_DEGENERATE" in _b1["warning_codes"]
          and _b1["ci95_ppi"][0] <= _b1_wl + 1e-12
          and _b1["ci95_ppi"][1] >= _b1_wh - 1e-12, _b1)
    # B1 breaker 2: 80 item y=1 f=0 pi=0.10 N=200 theta=4 first
    # CI terklamp [1.1] status OK.
    _b1b = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": 0.10}] * 80,
        f_population_mean=0.0, population_n=200,
        design_pi_min=0.10)
    check("B1 theta=4 outside [0.1] not OK + CI not [1.1]",
          _b1b["status"] == "INSUFFICIENT_DATA"
          and abs(_b1b["theta_ppi"] - 4.0) < 1e-12
          and "THETA_OUTSIDE_UNIT_INTERVAL"
          in _b1b["warning_codes"]
          and _b1b["ci95_ppi"][0] < 1.0, _b1b)
    # Floor SE also tie residual almost-zero (not only
    # exact zero): 29 residual zero + 1 residual 0,001 not
    # may CI almost width-zero.
    _near_zero = ppi_estimate(
        [{"y": 1, "f": 1.0, "pi": 0.10}] * 15
        + [{"y": 0, "f": 0.0, "pi": 0.10}] * 14
        + [{"y": 1, "f": 0.999, "pi": 0.10}],
        f_population_mean=0.5, design_pi_min=0.10)
    check("floor SE residual almost-zero melebarkan CI",
          _near_zero["se_ppi_floor"] > _near_zero["se_ppi_plugin"]
          and _near_zero["ci95_ppi"][1]
          - _near_zero["ci95_ppi"][0] > 0.05, _near_zero)
    # Stratum pi small zero tersampling: not visible from
    # labeled, design_pi_min that its arrest.
    _unsampled = ppi_estimate(
        [{"y": 1, "f": 1.0, "pi": 0.5}] * 50
        + [{"y": 0, "f": 0.0, "pi": 0.5}] * 50,
        f_population_mean=0.3, population_n=2000,
        design_pi_min=0.01)
    check("design_pi_min<0.10 insufficient although not tersampling",
          _unsampled["status"] == "INSUFFICIENT_DATA"
          and _unsampled["min_pi_labeled"] == 0.01, _unsampled)
    _ess_small = ppi_estimate(
        [{"y": 1, "f": 0.9, "pi": 0.5}] * 5
        + [{"y": 0, "f": 0.1, "pi": 0.5}] * 5,
        f_population_mean=0.3, population_n=20,
        design_pi_min=0.5)
    check("ESS<30 status insufficient + code ESS_SMALL",
          _ess_small["status"] == "INSUFFICIENT_DATA"
          and "ESS_SMALL" in _ess_small["warning_codes"],
          _ess_small)
    # B1 round2: 30 item pi=0.10, N=100000, design 0.10 first
    # OK ber-CI width ~0,001 even though expectation n >= 10000 and
    # sum(1/pi)=300 not ~100000. Now insufficient coded
    # consistency + union Wilson ESS.
    _pop_bad = ppi_estimate(
        [{"y": i % 2, "f": 0.5, "pi": 0.10} for i in range(30)],
        f_population_mean=0.5, population_n=100000,
        design_pi_min=0.10)
    check("B1 population_n not consistent pi/n insufficient",
          _pop_bad["status"] == "INSUFFICIENT_DATA"
          and "N_LABELED_BELOW_DESIGN_EXPECTATION"
          in _pop_bad["warning_codes"]
          and "SUM_INV_PI_INCONSISTENT_WITH_POPULATION_N"
          in _pop_bad["warning_codes"]
          and _pop_bad["design_consistency"]["consistent"]
          is False
          and _pop_bad["ci95_ppi"][1] - _pop_bad["ci95_ppi"][0]
          > 0.3, _pop_bad)
    # sum(1/pi) only not consistent (n exact in expectation
    # minimum): 90 item pi=1 + 10 item pi=0.10, n=100 =
    # 1000*0.10, but sum(1/pi)=190 far from N=1000.
    _w_bad = ppi_estimate(
        [{"y": i % 2, "f": 0.5, "pi": 1.0} for i in range(90)]
        + [{"y": i % 2, "f": 0.5, "pi": 0.10}
           for i in range(10)],
        f_population_mean=0.5, population_n=1000,
        design_pi_min=0.10)
    check("sum(1/pi) far from N insufficient coded",
          _w_bad["status"] == "INSUFFICIENT_DATA"
          and "SUM_INV_PI_INCONSISTENT_WITH_POPULATION_N"
          in _w_bad["warning_codes"]
          and "N_LABELED_BELOW_DESIGN_EXPECTATION"
          not in _w_bad["warning_codes"], _w_bad)
    # df Satterthwaite < 5 (one residual mendominasi, design
    # consistent sum(1/pi)=208=N, ESS~87): status not OK.
    _df_bad = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": 0.1}]
        + [{"y": 0, "f": 0.0, "pi": 0.5}] * 99,
        f_population_mean=0.0, population_n=208,
        design_pi_min=0.1)
    check("df Satterthwaite<5 status insufficient coded",
          _df_bad["status"] == "INSUFFICIENT_DATA"
          and _df_bad["ci95_df_ppi"] < 5.0
          and "SATTERTHWAITE_DF_BELOW_5"
          in _df_bad["warning_codes"]
          and _df_bad["design_consistency"]["consistent"]
          is True, _df_bad)

    # Caveat consistency: pass not evidence pi/N correct --
    # ratio menengah can pass limit tail (field + caveat).
    check("caveat consistency ratio menengah stated",
          "ratio menengah" in _healthy["design_consistency"]
          ["interpretation"]
          and "ratio menengah" in _healthy["caveat"], _healthy)
    # B2 round3: f_unlabeled small identical first var_f=0 missing
    # from SE/df -> CI narrow status OK (n_f=2/5/30 same).
    # Now floor variance f momen-second + df_f is calculated +
    # insufficient coded, CI width.
    _lab_f = [{"y": i % 2, "f": 0.5, "pi": 0.5}
              for i in range(100)]
    _f_small_id = ppi_estimate(_lab_f, f_unlabeled=[0.5, 0.5],
                               design_pi_min=0.5)
    check("B2 f_unlabeled small identical insufficient + floor/df f",
          _f_small_id["status"] == "INSUFFICIENT_DATA"
          and "F_UNLABELED_SMALL" in _f_small_id["warning_codes"]
          and "F_UNLABELED_ZERO_VARIANCE"
          in _f_small_id["warning_codes"]
          and _f_small_id["f_var_mean_plugin"] == 0.0
          and _f_small_id["f_var_mean_floor"] > 0.0
          and _f_small_id["f_df"] == 1
          and _f_small_id["ci95_df_ppi"] is not None
          and _f_small_id["ci95_df_ppi"] < 5.0
          and _f_small_id["se_ppi_floor"]
          > _f_small_id["se_ppi_plugin"]
          and _f_small_id["ci95_ppi"][1]
          - _f_small_id["ci95_ppi"][0] > 0.8, _f_small_id)
    # var_f=0 at n_f large also not evidence mean(f) certain:
    # insufficient coded zero-variance (not small), floor
    # > 0, df_f=99 remain enter df PPI.
    _f_zero_big = ppi_estimate(_lab_f, f_unlabeled=[0.5] * 100,
                               design_pi_min=0.5)
    check("f_unlabeled identical n_f=100 insufficient var_f=0",
          _f_zero_big["status"] == "INSUFFICIENT_DATA"
          and "F_UNLABELED_ZERO_VARIANCE"
          in _f_zero_big["warning_codes"]
          and "F_UNLABELED_SMALL"
          not in _f_zero_big["warning_codes"]
          and _f_zero_big["f_var_mean_floor"] > 0.0
          and _f_zero_big["f_df"] == 99
          and _f_zero_big["ci95_df_ppi"] is not None,
          _f_zero_big)
    # n_f small varying (var_f > 0) also not
    # decision-grade.
    _f_small_var = ppi_estimate(
        _lab_f, f_unlabeled=[0.2, 0.8] * 5, design_pi_min=0.5)
    check("f_unlabeled n_f=10 varying insufficient small",
          _f_small_var["status"] == "INSUFFICIENT_DATA"
          and "F_UNLABELED_SMALL" in _f_small_var["warning_codes"]
          and "F_UNLABELED_ZERO_VARIANCE"
          not in _f_small_var["warning_codes"]
          and _f_small_var["f_var_mean_floor"]
          >= _f_small_var["f_var_mean_plugin"], _f_small_var)
    # Control healthy f_unlabeled large varying: status OK
    # not dilemahkan, floor variance f >= plug-in, df f
    # counted.
    _f_healthy = ppi_estimate(
        [{"y": 1, "f": 0.9, "pi": 0.5}] * 30
        + [{"y": 0, "f": 0.1, "pi": 0.1}] * 70,
        f_unlabeled=[0.2, 0.4, 0.6, 0.8] * 50,
        population_n=760, design_pi_min=0.1)
    check("f_unlabeled healthy n_f=200 varying status OK",
          _f_healthy["status"] == "OK"
          and _f_healthy["f_unlabeled_n"] == 200
          and _f_healthy["f_var_mean_floor"]
          > _f_healthy["f_var_mean_plugin"] > 0.0
          and _f_healthy["f_df"] == 199
          and _f_healthy["ci95_df_ppi"] is not None
          and _f_healthy["se_ppi"]
          >= _f_healthy["se_ppi_plugin"], _f_healthy)

    # Simulation main: f bagus. Bias small, coverage reasonable, CI PPI
    # more narrow at n labeled same, naif bias by oversample.
    sim = simulate({"reps": 400, "seed": 20261212})
    check("sim labeled Simulation",
          sim["mode"] == "SIMULATION_ONLY_NOT_PRODUCTION")
    check("sim PPI almost not bias", abs(sim["bias_ppi"]) < 0.01, sim)
    check("sim human IPW almost not bias",
          abs(sim["bias_human_only_ipw"]) < 0.01, sim)
    check("sim naif bias by oversample discordant",
          abs(sim["bias_naive_unweighted"]) > 0.02, sim)
    check("sim coverage PPI (flat-flat population terrealisasi) reasonable",
          0.90 <= sim["coverage95_ppi_finite_population_mean"]
          <= 0.99, sim)
    check("sim coverage human (flat-flat population) reasonable",
          0.90 <= sim["coverage95_human_only_finite_population_mean"]
          <= 0.99, sim)
    check("sim coverage vs parameter more low (stated honest)",
          sim["coverage95_ppi_vs_prevalence_parameter"]
          < sim["coverage95_ppi_finite_population_mean"], sim)
    check("sim CI PPI more narrow when f bagus",
          sim["mean_ci_width_ppi"] < sim["mean_ci_width_human_only"],
          sim)
    check("sim RMSE PPI more small when f bagus",
          sim["rmse_ppi"] < sim["rmse_human_only"], sim)

    # Regime f random: PPI remain almost not bias but NOT more
    # narrow -- no claim superioritas universal.
    # Sampling uniform in regime this so that effect f random terisolasi
    # from korelasi pi-discordance with residual.
    sim_bad = simulate({"judge_sensitivity": 0.5,
                        "judge_specificity": 0.5,
                        "pi_discordant": 0.2, "pi_concordant": 0.2,
                        "reps": 200, "seed": 777})
    check("sim f random PPI remain almost not bias",
          abs(sim_bad["bias_ppi"]) < 0.015, sim_bad)
    check("sim f random PPI not more narrow",
          sim_bad["mean_ci_width_ppi"]
          >= 0.95 * sim_bad["mean_ci_width_human_only"], sim_bad)

    # Regression EGM: pi small valid not crash stokastik and
    # denominator counted. pi=1e-9: all repetition empty ->
    # INSUFFICIENT_DATA, metric null (not bias=-prevalence).
    tiny = simulate({"population_n": 50, "pi_discordant": 1e-9,
                     "pi_concordant": 1e-9, "reps": 10, "seed": 1})
    check("sim pi very small insufficient not crash/zero",
          tiny["status"] == "INSUFFICIENT_DATA"
          and tiny["denominator_reps"] == 0
          and tiny["reps_evaluated"] == 0
          and tiny["reps_skipped_empty"] == 10
          and tiny["bias_ppi"] is None
          and tiny["coverage95_ppi_finite_population_mean"] is None
          and tiny["mean_n_labeled"] is None, tiny)
    # pi=0.01 seed 0 previous crash InputError (repetition 1 item).
    sparse = simulate({"population_n": 50, "pi_discordant": 0.01,
                       "pi_concordant": 0.01, "reps": 10, "seed": 0})
    check("sim repetition 0/1 labeled skipped+is calculated",
          sparse["reps_evaluated"]
          + sparse["reps_skipped_insufficient_labeled"]
          + sparse["reps_skipped_estimator_error"] == 10
          and sparse["denominator_reps"] == sparse["reps_evaluated"]
          and sparse["status"] == "INSUFFICIENT_DATA", sparse)
    check("sim denominator not reps when exists that terlewati",
          sparse["reps_skipped_insufficient_labeled"] > 0
          and sparse["denominator_reps"] < 10, sparse)
    # Strata pi=1 + pi small: repetition all-labeled-pi=1 valid in
    # simulation (strata pi<1 zero tersampling), not crash.
    mixed = simulate({"population_n": 50, "pi_discordant": 1.0,
                      "pi_concordant": 0.001, "reps": 20, "seed": 3})
    check("sim pi discordant=1 not crash stokastik",
          mixed["reps_evaluated"] + mixed["reps_skipped_empty"]
          + mixed["reps_skipped_singleton"]
          + mixed["reps_skipped_estimator_error"] == 20, mixed)
    # Design pi_c below floor: status simulation insufficient
    # (metric remain reported), not OK that visible healthy.
    _pic = simulate({"pi_concordant": 0.01, "reps": 50,
                     "seed": 20261213})
    check("sim pi_c<0.10 status insufficient + fraction counted",
          _pic["status"] == "INSUFFICIENT_DATA"
          and _pic["frac_reps_insufficient_data"] == 1.0, _pic)
    # Separuh repetition flagged (ESS/df in limit; fixture old
    # pop50/pi0,6 now 10/10 flagged since df<5 statused
    # insufficient) not OK: mayoritas-or-separuh
    # insufficient = not decision-grade.
    _half = simulate({"population_n": 80, "pi_discordant": 0.5,
                      "pi_concordant": 0.5, "reps": 10, "seed": 11})
    check("sim separuh repetition insufficient status insufficient",
          _half["reps_evaluated"] == 10
          and _half["reps_insufficient_data"] == 5
          and _half["status"] == "INSUFFICIENT_DATA", _half)
    check("sim normal status OK denominator=reps",
          sim["status"] == "OK" and sim["denominator_reps"] == 400
          and sim["reps_skipped_insufficient_labeled"] == 0, sim)

    # Deterministic.
    sim2 = simulate({"reps": 50, "seed": 5})
    sim3 = simulate({"reps": 50, "seed": 5})
    check("sim deterministic seed same", sim2 == sim3)

    # Input broken.
    bad_calls = [
        lambda: dawid_skene([0, 1], [0]),
        lambda: dawid_skene([0, 2], [0, 1]),
        lambda: dawid_skene([], []),
        lambda: ppi_estimate([{"y": 1, "f": 0.5, "pi": 0.0}],
                             f_population_mean=0.5),
        lambda: ppi_estimate([{"y": 1, "f": 1.5, "pi": 0.5}],
                             f_population_mean=0.5),
        lambda: ppi_estimate([{"y": 1, "f": 0.5, "pi": 0.5}]),
        lambda: ppi_estimate([{"y": 1, "f": 0.5, "pi": 0.5}],
                             f_population_mean=0.5,
                             f_unlabeled=[0.1, 0.2]),
        lambda: simulate({"pi_discordant": 0.0}),
        lambda: simulate({"reps": 2000, "population_n": 20000}),
        lambda: simulate({"asing": 1}),
        lambda: simulate({"prevalence": 1.0}),
        lambda: ppi_estimate([{"y": 1, "f": 10 ** 4000, "pi": 0.5}],
                             f_population_mean=0.5),
        lambda: ppi_estimate([{"y": 1, "f": 0.0, "pi": 0.5}],
                             f_population_mean=0.2),
        lambda: ppi_estimate(
            [{"y": 1, "f": 1.0, "pi": 1.0},
             {"y": 0, "f": 0.0, "pi": 1.0}],
            f_population_mean=0.5, population_n=1000),
        lambda: ppi_estimate(
            [{"y": 1, "f": 0.0, "pi": 5e-324},
             {"y": 0, "f": 0.0, "pi": 0.5}],
            f_population_mean=0.5, population_n=100),
    ]
    for call in bad_calls:
        try:
            call()
        except InputError:
            pass
        else:
            raise AssertionError("input broken pass")
    checks.append("input broken rejected")
    try:
        load_json('{"reps":10,"reps":20}')
    except InputError:
        checks.append("JSON duplicate rejected")
    else:
        raise AssertionError("JSON duplicate pass")

    print(f"self-test: OK (shadow_ppi: {len(checks)} inspection — "
          "Dawid-Skene EM, PPI rectifier, simulation coverage/bias/"
          "width CI, regime f random, input broken)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Design + simulation shadow Dawid-Skene/PPI "
                    "(simulation, not production).")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("simulate", "dawid-skene", "ppi"):
        p = sub.add_parser(name)
        p.add_argument("--input", required=True,
                       help="file JSON or - for stdin")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.cmd is None:
        ap.print_help()
        return 2
    try:
        text = (sys.stdin.read() if args.input == "-"
                else open(args.input, encoding="utf-8").read())
        payload = load_json(text)
        if args.cmd == "simulate":
            result = simulate(payload)
        elif args.cmd == "dawid-skene":
            if not _is(payload, dict):
                raise InputError("input must object JSON")
            for k in payload:
                if k not in ("labels_a", "labels_b", "max_iter",
                             "weights", "oversampled"):
                    raise InputError(f"key not known {k!r}")
            result = dawid_skene(payload.get("labels_a"),
                                 payload.get("labels_b"),
                                 payload.get("max_iter", 500),
                                 weights=payload.get("weights"),
                                 oversampled=payload.get(
                                     "oversampled", False))
        else:
            if not _is(payload, dict):
                raise InputError("input must object JSON")
            for k in payload:
                if k not in ("labeled", "f_population_mean",
                             "f_unlabeled", "population_n",
                             "design_pi_min"):
                    raise InputError(f"key not known {k!r}")
            result = ppi_estimate(
                payload.get("labeled"),
                f_population_mean=payload.get("f_population_mean"),
                f_unlabeled=payload.get("f_unlabeled"),
                population_n=payload.get("population_n"),
                design_pi_min=payload.get("design_pi_min"))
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
