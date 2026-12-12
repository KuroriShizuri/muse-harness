#!/usr/bin/env python3
"""Desain + simulasi shadow Dawid-Skene / PPI. SIMULASI, bukan produksi.

Modul ini adalah alat desain dan uji-simulasi untuk rencana shadow
evaluation. Ia TIDAK menjalankan shadow nyata, TIDAK memanggil
judge/manusia, dan TIDAK membuktikan apa pun tentang populasi nyata:
semua angka simulasi berlaku hanya di bawah parameter ground-truth
yang dimasukkan pemanggil. Tidak ada klaim superioritas di sini --
bagian self-test justru menunjukkan rezim di mana PPI tidak lebih
sempit daripada human-only.

Tiga komponen:

(a) Sampling discordant dengan oversample + IPW. Item di mana judge
    dan penilai kedua tidak sepakat (discordant) disampling untuk
    label manusia dengan peluang pi_discordant yang lebih besar
    daripada pi_concordant. Kedua pi DIKETAHUI menurut desain
    (dicatat saat sampling), sehingga bobot inverse-probability
    1/pi mengoreksi oversample. Rata-rata naif atas sampel berlabel
    tanpa bobot adalah bias menurut konstruksi dan hanya dilaporkan
    sebagai pembanding peringatan.

(b) Dawid-Skene EM dua penilai biner: prevalensi laten + sensitivitas
    /spesifisitas tiap penilai + posterior P(y=1 | pola label) untuk
    empat pola 00/01/10/11. Asumsi: label penilai independen bersyarat
    pada kelas laten sebenarnya. Dengan dua penilai biner model
    nyaris jenuh (5 parameter, 3 derajat bebas pola) -- estimasi
    sangat bergantung pada asumsi independensi bersyarat dan
    inisialisasi; label-switching mungkin bila penilai lebih buruk
    daripada acak. Hasil EM adalah alat diagnostik kesepakatan,
    bukan pengganti label manusia.

(c) Estimator PPI (prediction-powered inference) rectifier untuk
    rata-rata label sebenarnya theta = E[y]:
        theta_hat = mean_populasi(f) + rectifier,
        rectifier = (1/N) * sum_berlabel (y_i - f_i) / pi_i
    (Horvitz-Thompson bila N populasi diketahui; Hajek berbobot
    bila tidak). f adalah prediksi/skor judge di [0,1] yang tersedia
    untuk seluruh populasi (sensus) atau sampel tak berlabel besar.
    Varians rectifier memakai estimator desain Poisson-sampling;
    varians mean(f) nol untuk sensus, var/n untuk sampel tak berlabel.
    CI normal 95% diklamp ke [0,1]. Pembanding human-only memakai
    sampel berlabel yang sama (n sama) dengan IPW Hajek/HT.
    PPI lebih sempit HANYA bila f berkorelasi cukup dengan y;
    f acak membuat rectifier menambah varians.

Simulasi ground-truth diketahui (label manusia = kebenaran, tanpa
error manusia -- penyederhanaan yang dinyatakan) memeriksa bias,
coverage CI empiris, dan lebar CI PPI vs human-only pada n berlabel
yang sama. Coverage simulasi bukan jaminan coverage di populasi
nyata dengan pi yang salah catat, label manusia bererror, atau f
yang bergeser.

Repetisi simulasi dengan < 2 item berlabel tidak punya estimator
(varians desain tak terestimasi): repetisi itu DILEWATI DAN
DIHITUNG, bukan crash dan bukan diam-diam masuk denominator.
Semua rata-rata/coverage memakai denominator reps_evaluated yang
terhitung eksplisit di output. Bila reps_evaluated = 0 metrik
null; bila reps_evaluated < 10 atau mayoritas repetisi terlewati
status INSUFFICIENT_DATA (metrik tetap dilaporkan atas denominator
terhitung, bersyarat pada repetisi yang terestimasi -- kondisi itu
sendiri bisa menyeleksi, jadi statusnya wajib dibaca). pi kecil
yang sah karena itu menghasilkan status, bukan crash stokastik
bergantung seed.

Lantai pi fail-closed: pi berlabel < 1e-6 (bobot IPW > 1e6)
DITOLAK InputError (exit 2), bukan dihitung sampai OverflowError
di ESS/varians atau theta raksasa (mis. pi=1e-100 memberi
theta ~1e98 yang CI terklampnya menyembunyikan degenerasi itu).
Lapisan kedua: magnitudo estimator (theta/human/rectifier/SE)
> 10 -- sepuluh kali rentang estimand [0,1] -- juga ditolak,
karena pi tepat di lantai dengan population_n kecil tetap bisa
menghasilkan theta ~1e4. Estimator moderat di luar [0,1] atau
ESS < 2 (satu bobot mendominasi) diterima tetapi dengan
peringatan eksplisit, tidak diam-diam. Di simulate() pi desain
di bawah lantai tetap boleh dieksplorasi: repetisi yang kebetulan
menyampling >= 2 item berlabel pi itu ditolak estimator, dilewati
dan dihitung sebagai reps_skipped_estimator_error.

Penggunaan:
  python3 shadow_ppi.py simulate --input sim.json
  python3 shadow_ppi.py dawid-skene --input labels.json
  python3 shadow_ppi.py ppi --input ppi.json
  python3 shadow_ppi.py --self-test

Input rusak = exit 2 pesan bersih tanpa traceback.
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
# Lantai pi berlabel: bobot IPW maksimum 1e6. Di bawah ini satu
# item mewakili >1e6 item populasi dan aritmetika bobot kuadrat
# (ESS, varians) meluap / theta menjadi raksasa -- ditolak
# fail-closed, bukan diklamp diam-diam.
MIN_PI = 1e-6
MAX_WEIGHT = 1.0 / MIN_PI
# Magnitudo estimator maksimum yang masih dilaporkan: estimand
# theta di [0,1], jadi |theta|/SE > 10 adalah desain degenerat
# (pi terlalu kecil terhadap population_n), bukan estimasi.
MAX_ESTIMATE_MAGNITUDE = 10.0


class InputError(ValueError):
    pass


def _is(v, cls):
    return type(v) is cls


def _prob(v, name, lo=0.0, hi=1.0, lo_open=False, hi_open=False):
    if not (_is(v, int) or _is(v, float)) \
            or (_is(v, int) and abs(v) > 10 ** 12) \
            or not math.isfinite(float(v)):
        raise InputError(f"{name} harus angka hingga")
    x = float(v)
    if x < lo or x > hi or (lo_open and x == lo) or (hi_open and x == hi):
        raise InputError(f"{name} di luar rentang yang diizinkan: {x}")
    return x


def _labels(v, name):
    if not _is(v, list) or not v or len(v) > MAX_N:
        raise InputError(f"{name} harus list 1..{MAX_N} label 0/1")
    for i, x in enumerate(v):
        if not _is(x, int) or x not in (0, 1):
            raise InputError(f"{name}[{i}] harus int 0 atau 1")
    return list(v)


# --- Dawid-Skene EM dua penilai -------------------------------------------

def dawid_skene(labels_a, labels_b, max_iter=500, tol=1e-10):
    a = _labels(labels_a, "labels_a")
    b = _labels(labels_b, "labels_b")
    if len(a) != len(b):
        raise InputError("labels_a dan labels_b harus sama panjang")
    if not _is(max_iter, int) or not (1 <= max_iter <= 10000):
        raise InputError("max_iter harus int 1..10000")
    counts = {(0, 0): 0, (0, 1): 0, (1, 0): 0, (1, 1): 0}
    for x, y in zip(a, b):
        counts[(x, y)] += 1
    n = len(a)
    prevalence = min(max((sum(a) + sum(b)) / (2.0 * n), 0.01), 0.99)
    # Inisialisasi penilai lebih baik dari acak: ini yang memilih
    # orientasi label laten (anti label-switching), bukan data.
    sens = [0.8, 0.8]
    spec = [0.8, 0.8]
    patterns = sorted(counts)
    posterior = {p: prevalence for p in patterns}
    loglik = None
    converged = False
    iterations = 0
    for iterations in range(1, max_iter + 1):
        # E-step per pola (statistik cukup).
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
        # M-step.
        denom1 = sum(counts[p] * posterior[p] for p in patterns)
        denom0 = n - denom1
        new_prevalence = denom1 / n
        new_sens = []
        new_spec = []
        for r in range(2):
            num_sens = sum(counts[p] * posterior[p]
                           for p in patterns if p[r] == 1)
            num_spec = sum(counts[p] * (1.0 - posterior[p])
                           for p in patterns if p[r] == 0)
            new_sens.append(num_sens / denom1 if denom1 > 0 else 0.5)
            new_spec.append(num_spec / denom0 if denom0 > 0 else 0.5)
        delta = max(abs(new_prevalence - prevalence),
                    *(abs(new_sens[r] - sens[r]) for r in range(2)),
                    *(abs(new_spec[r] - spec[r]) for r in range(2)))
        prevalence = min(max(new_prevalence, EPS), 1.0 - EPS)
        sens = [min(max(s, EPS), 1.0 - EPS) for s in new_sens]
        spec = [min(max(s, EPS), 1.0 - EPS) for s in new_spec]
        loglik = new_loglik
        if delta < tol:
            converged = True
            break
    # Posterior akhir dihitung ulang dengan parameter final, bukan
    # parameter sebelum M-step terakhir.
    for pat in patterns:
        like1 = prevalence
        like0 = 1.0 - prevalence
        for r in range(2):
            lab_ = pat[r]
            like1 *= sens[r] if lab_ == 1 else 1.0 - sens[r]
            like0 *= (1.0 - spec[r]) if lab_ == 1 else spec[r]
        total = like1 + like0
        posterior[pat] = like1 / total if total > 0 else prevalence
    warnings = []
    present = [p for p in patterns if counts[p] > 0]
    if len(present) < 4:
        warnings.append(
            f"hanya {len(present)} dari 4 pola label hadir; parameter "
            "penilai lemah teridentifikasi")
    for r in range(2):
        if sens[r] + spec[r] <= 1.0:
            warnings.append(
                f"penilai {r}: sensitivitas+spesifisitas <= 1 "
                "(tidak lebih baik dari acak / risiko label-switching)")
    if prevalence < 0.01 or prevalence > 0.99:
        warnings.append("prevalensi laten di dekat batas 0/1")
    return {
        "schema": SCHEMA,
        "mode": "dawid_skene_em_dual_rater",
        "n": n,
        "pattern_counts": {f"{p[0]}{p[1]}": counts[p] for p in patterns},
        "prevalence_latent": prevalence,
        "raters": [
            {"sensitivity": sens[0], "specificity": spec[0]},
            {"sensitivity": sens[1], "specificity": spec[1]},
        ],
        "posterior_y1_by_pattern": {
            f"{p[0]}{p[1]}": posterior[p] for p in patterns},
        "log_likelihood": loglik,
        "iterations": iterations,
        "converged": converged,
        "warnings": warnings,
        "caveat": ("Dua penilai biner: model nyaris jenuh, hasil "
                   "bergantung pada asumsi independensi bersyarat "
                   "dan inisialisasi sens=spec=0.8. Diagnostik, "
                   "bukan pengganti label manusia."),
    }


# --- PPI rectifier + human-only IPW ---------------------------------------

def _validate_labeled(labeled):
    if not _is(labeled, list) or not labeled or len(labeled) > MAX_N:
        raise InputError(f"labeled harus list 1..{MAX_N} objek")
    out = []
    for i, item in enumerate(labeled):
        if not _is(item, dict):
            raise InputError(f"labeled[{i}] harus objek")
        for k in item:
            if k not in ("y", "f", "pi"):
                raise InputError(f"labeled[{i}]: kunci tak dikenal {k!r}")
        for k in ("y", "f", "pi"):
            if k not in item:
                raise InputError(f"labeled[{i}]: kunci wajib hilang {k!r}")
        if not _is(item["y"], int) or item["y"] not in (0, 1):
            raise InputError(f"labeled[{i}].y harus int 0 atau 1")
        f = _prob(item["f"], f"labeled[{i}].f")
        pi = _prob(item["pi"], f"labeled[{i}].pi",
                   lo=0.0, hi=1.0, lo_open=True)
        if pi < MIN_PI:
            raise InputError(
                f"labeled[{i}].pi={pi:g} di bawah lantai pi "
                f"{MIN_PI:g} (bobot IPW 1/pi > {MAX_WEIGHT:g}): "
                "ditolak fail-closed, bukan dihitung sampai "
                "overflow/theta raksasa")
        out.append({"y": item["y"], "f": f, "pi": pi})
    return out


def ppi_estimate(labeled, f_population_mean=None, f_unlabeled=None,
                 population_n=None,
                 allow_all_pi_one_mismatch=False):
    lab = _validate_labeled(labeled)
    if len(lab) < 2:
        raise InputError("labeled minimal 2 item: varians desain "
                         "tidak terestimasi dari 1 item")
    if (f_population_mean is None) == (f_unlabeled is None):
        raise InputError("berikan tepat satu dari f_population_mean "
                         "(sensus) atau f_unlabeled (sampel)")
    if population_n is not None:
        if not _is(population_n, int) \
                or not (len(lab) <= population_n <= 10 ** 9):
            raise InputError("population_n harus int >= jumlah berlabel")
    if f_population_mean is not None:
        f_mean = _prob(f_population_mean, "f_population_mean")
        var_f = 0.0
        f_source = "population_census"
    else:
        if not _is(f_unlabeled, list) or len(f_unlabeled) < 2 \
                or len(f_unlabeled) > MAX_N:
            raise InputError("f_unlabeled harus list 2..cap skor")
        vals = [_prob(v, "f_unlabeled[]") for v in f_unlabeled]
        f_mean = sum(vals) / len(vals)
        var_f = (sum((v - f_mean) ** 2 for v in vals)
                 / (len(vals) - 1) / len(vals))
        f_source = "unlabeled_sample"

    warnings = []
    if population_n is not None and population_n != len(lab) \
            and all(item["pi"] == 1.0 for item in lab):
        # Standalone: pi=1 untuk semua berlabel + population_n lain
        # tidak konsisten dengan desain yang dinyatakan pemanggil
        # dan memberi SE 0 palsu -> tolak. Di dalam simulate()
        # desain penuh diketahui: strata pi<1 bisa kebetulan nol
        # tersampling sehingga semua berlabel pi=1 padahal populasi
        # lebih besar; repetisi itu sah dan harus dihitung (CI
        # sempitnya jujur gagal coverage), bukan crash stokastik.
        if not allow_all_pi_one_mismatch:
            raise InputError("semua pi=1 tetapi population_n != "
                             "jumlah berlabel: desain tidak konsisten")
        warnings.append(
            "semua pi berlabel=1 tetapi population_n != n berlabel: "
            "strata pi<1 nol tersampling; varians desain dapat "
            "meremehkan ketidakpastian strata itu")
    weights = [1.0 / item["pi"] for item in lab]
    if not all(math.isfinite(w) and w <= MAX_WEIGHT
               for w in weights):
        # Pertahanan berlapis di belakang lantai pi: bobot tak
        # hingga / di atas cap tidak pernah masuk aritmetika.
        raise InputError("pi terlalu kecil: bobot IPW 1/pi tidak "
                         "hingga atau di atas cap")
    # ESS diskalakan bobot maksimum: sum(w)**2 meluap (OverflowError)
    # untuk bobot raksasa, bentuk terskala identik secara matematis
    # dan tidak pernah meluap.
    w_max = max(weights)
    scaled = [w / w_max for w in weights]
    ess = sum(scaled) ** 2 / sum(s * s for s in scaled)
    residuals = [item["y"] - item["f"] for item in lab]
    try:
        if population_n is not None:
            rectifier = sum(w * r for w, r in zip(weights, residuals)) \
                / population_n
            # (1-pi)/pi^2 ditulis (1-pi)*w^2: pi**2 underflow ke
            # 0.0 untuk pi sangat kecil lalu membagi nol.
            var_rect = sum((1.0 - item["pi"]) * w * w * r * r
                           for w, r, item
                           in zip(weights, residuals, lab)) \
                / population_n ** 2
            human = sum(w * item["y"]
                        for w, item in zip(weights, lab)) / population_n
            var_human = sum((1.0 - item["pi"]) * w * w
                            * item["y"] * item["y"]
                            for w, item in zip(weights, lab)) \
                / population_n ** 2
            mode = "horvitz_thompson"
        else:
            sw = sum(weights)
            rectifier = sum(w * r
                            for w, r in zip(weights, residuals)) / sw
            var_rect = sum(w * w * (r - rectifier) ** 2
                           for w, r in zip(weights, residuals)) \
                / sw ** 2
            human = sum(w * item["y"]
                        for w, item in zip(weights, lab)) / sw
            var_human = sum(w * w * (item["y"] - human) ** 2
                            for w, item in zip(weights, lab)) / sw ** 2
            mode = "hajek"
        theta = f_mean + rectifier
        se = math.sqrt(var_f + var_rect)
        se_human = math.sqrt(var_human)
    except (OverflowError, ZeroDivisionError, ValueError) as exc:
        # Overflow aritmetika estimator = input degenerat, bukan
        # crash: InputError bersih (exit 2 di CLI).
        raise InputError(
            f"pi terlalu kecil: aritmetika estimator IPW meluap "
            f"({exc})") from None
    if not all(math.isfinite(v) for v in
               (theta, se, human, se_human, ess, rectifier)):
        raise InputError("pi terlalu kecil: estimator IPW tidak "
                         "hingga")
    magnitude = max(abs(theta), abs(human), abs(rectifier),
                    se, se_human)
    if magnitude > MAX_ESTIMATE_MAGNITUDE:
        raise InputError(
            f"estimator IPW degenerat: magnitudo {magnitude:g} > "
            f"{MAX_ESTIMATE_MAGNITUDE:g} (estimand theta di [0,1]); "
            "pi terlalu kecil terhadap population_n/desain -- "
            "ditolak fail-closed, bukan dilaporkan dengan CI "
            "terklamp yang menyembunyikan theta raksasa")
    if not (0.0 <= theta <= 1.0) or not (0.0 <= human <= 1.0):
        warnings.append(
            "theta/human-only di luar [0,1]: estimasi IPW "
            "bervarians besar; CI diklamp ke [0,1] tetapi titik "
            "estimasi tidak -- baca SE-nya")
    if ess < 2.0:
        warnings.append(
            f"ESS berlabel {ess:.3g} < 2: satu bobot IPW "
            "mendominasi sampel; SE sandwich/desain dapat "
            "meremehkan ketidakpastian")
    naive = sum(item["y"] for item in lab) / len(lab)
    return {
        "schema": SCHEMA,
        "mode": mode,
        "f_source": f_source,
        "n_labeled": len(lab),
        "ess_labeled": ess,
        "f_mean": f_mean,
        "rectifier": rectifier,
        "theta_ppi": theta,
        "se_ppi": se,
        "ci95_ppi": [min(1.0, max(0.0, theta - Z95 * se)),
                     min(1.0, max(0.0, theta + Z95 * se))],
        "theta_human_only_ipw": human,
        "se_human_only": se_human,
        "ci95_human_only": [min(1.0, max(0.0, human - Z95 * se_human)),
                            min(1.0, max(0.0, human + Z95 * se_human))],
        "theta_naive_unweighted_biased_by_design": naive,
        "warnings": warnings,
        "caveat": ("CI normal; varians rectifier estimator desain "
                   "Poisson/Hajek sandwich. pi harus peluang sampling "
                   "sebenarnya yang tercatat; pi salah catat = bias. "
                   "PPI lebih sempit hanya bila f berkorelasi cukup "
                   "dengan y."),
    }


# --- Simulasi ground-truth diketahui --------------------------------------

def simulate(params=None):
    params = {} if params is None else params
    if not _is(params, dict):
        raise InputError("parameter simulasi harus objek")
    allowed = {"prevalence", "judge_sensitivity", "judge_specificity",
               "rater2_sensitivity", "rater2_specificity",
               "population_n", "pi_discordant", "pi_concordant",
               "reps", "seed"}
    for k in params:
        if k not in allowed:
            raise InputError(f"kunci tak dikenal {k!r}")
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
        raise InputError(f"population_n harus int 50..{MAX_POP}")
    pi_d = _prob(params.get("pi_discordant", 0.5), "pi_discordant",
                 lo_open=True)
    pi_c = _prob(params.get("pi_concordant", 0.1), "pi_concordant",
                 lo_open=True)
    reps = params.get("reps", 400)
    if not _is(reps, int) or not (10 <= reps <= MAX_REPS):
        raise InputError(f"reps harus int 10..{MAX_REPS}")
    if reps * pop_n > MAX_SIM_WORK:
        raise InputError("reps*population_n melebihi cap kerja simulasi")
    seed = params.get("seed", 20261212)
    if not _is(seed, int) or abs(seed) > 10 ** 18:
        raise InputError("seed harus int |seed| <= 10^18")

    rng = random.Random(seed)
    sums = {"ppi": 0.0, "human": 0.0, "naive": 0.0,
            "ppi_sq": 0.0, "human_sq": 0.0,
            "width_ppi": 0.0, "width_human": 0.0,
            "cover_ppi": 0, "cover_human": 0, "n_labeled": 0.0,
            "cover_ppi_param": 0, "cover_human_param": 0}
    reps_evaluated = 0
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
            # Estimator tidak terdefinisi (<2 berlabel): lewati +
            # hitung. pi kecil sah tidak boleh crash stokastik
            # hanya karena seed kebetulan memberi 0/1 berlabel.
            if labeled:
                skipped_singleton += 1
            else:
                skipped_empty += 1
            continue
        try:
            est = ppi_estimate(
                labeled, f_population_mean=f_sum / pop_n,
                population_n=pop_n,
                allow_all_pi_one_mismatch=True)
        except InputError:
            # Mis. pi desain di bawah lantai pi / magnitudo
            # estimator degenerat pada repetisi ini. Lewati +
            # hitung, jangan crash; status insufficient di bawah
            # yang menghakimi hasilnya.
            skipped_estimator_error += 1
            continue
        reps_evaluated += 1
        sums["ppi"] += est["theta_ppi"]
        sums["human"] += est["theta_human_only_ipw"]
        sums["naive"] += est["theta_naive_unweighted_biased_by_design"]
        sums["ppi_sq"] += (est["theta_ppi"] - prevalence) ** 2
        sums["human_sq"] += (est["theta_human_only_ipw"]
                             - prevalence) ** 2
        sums["width_ppi"] += est["ci95_ppi"][1] - est["ci95_ppi"][0]
        sums["width_human"] += (est["ci95_human_only"][1]
                                - est["ci95_human_only"][0])
        # Estimand CI adalah rata-rata populasi terrealisasi
        # y_bar (finite population), bukan parameter prevalensi:
        # varians desain bersyarat pada populasi yang terwujud.
        # Coverage terhadap parameter dilaporkan terpisah dan
        # memang lebih rendah karena y_bar sendiri berfluktuasi.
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
        status_reason = ("tidak ada repetisi dengan >=2 item "
                         "berlabel terestimasi; metrik null, bukan "
                         "nol")
    elif denom < MIN_EVALUATED_REPS or skipped > denom:
        status = "INSUFFICIENT_DATA"
        status_reason = (
            f"hanya {denom} dari {reps} repetisi terestimasi "
            f"({skipped} terlewati); metrik atas denominator "
            "terhitung bersyarat pada repetisi terestimasi")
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
        "caveat": ("SIMULASI: label manusia = kebenaran tanpa error, "
                   "pi diketahui persis, parameter tetap. Angka ini "
                   "tidak membuktikan kinerja di populasi nyata dan "
                   "bukan klaim superioritas; f yang lemah membuat "
                   "PPI sama lebar atau lebih lebar dari human-only."),
    }


def _reject_constant(x):
    raise InputError(f"konstanta JSON tidak diizinkan: {x}")


def _no_dup(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise InputError(f"kunci JSON duplikat: {k!r}")
        obj[k] = v
    return obj


def load_json(text):
    try:
        return json.loads(text, object_pairs_hook=_no_dup,
                          parse_constant=_reject_constant)
    except InputError:
        raise
    except (ValueError, RecursionError) as exc:
        raise InputError(f"JSON tidak valid: {exc}") from None


def self_test():
    checks = []

    def check(name, cond, detail=None):
        if not cond:
            raise AssertionError(f"{name} :: {detail!r}")
        checks.append(name)

    # Dawid-Skene memulihkan parameter simulasi.
    rng = random.Random(42)
    labels_a, labels_b = [], []
    for _ in range(6000):
        y = 1 if rng.random() < 0.3 else 0
        labels_a.append(1 if rng.random() < (0.9 if y else 0.15) else 0)
        labels_b.append(1 if rng.random() < (0.8 if y else 0.1) else 0)
    ds = dawid_skene(labels_a, labels_b)
    check("DS prevalensi pulih",
          abs(ds["prevalence_latent"] - 0.3) < 0.05, ds)
    check("DS sens/spec penilai A pulih",
          abs(ds["raters"][0]["sensitivity"] - 0.9) < 0.06
          and abs(ds["raters"][0]["specificity"] - 0.85) < 0.06, ds)
    check("DS sens/spec penilai B pulih",
          abs(ds["raters"][1]["sensitivity"] - 0.8) < 0.06
          and abs(ds["raters"][1]["specificity"] - 0.9) < 0.06, ds)
    post = ds["posterior_y1_by_pattern"]
    check("DS posterior pola masuk akal",
          post["11"] > 0.9 and post["00"] < 0.1
          and post["00"] < post["01"] < post["11"]
          and post["00"] < post["10"] < post["11"], post)
    check("DS konvergen", ds["converged"] is True, ds["iterations"])
    # Degenerat: semua nol tidak crash, ada peringatan.
    deg = dawid_skene([0] * 50, [0] * 50)
    check("DS degenerat aman + peringatan",
          bool(deg["warnings"])
          and math.isfinite(deg["prevalence_latent"]), deg)

    # PPI tangan: f_mean sensus 0.4, N=100, dua berlabel pi=0.5.
    # rectifier = ((1-1)/.5 + (0-1)/.5)/100 = -0.02 -> theta 0.38
    hand = ppi_estimate(
        [{"y": 1, "f": 1.0, "pi": 0.5},
         {"y": 0, "f": 1.0, "pi": 0.5}],
        f_population_mean=0.4, population_n=100)
    check("PPI rectifier tangan", abs(hand["theta_ppi"] - 0.38) < 1e-12,
          hand)
    check("human-only HT tangan",
          abs(hand["theta_human_only_ipw"] - 0.02) < 1e-12, hand)
    check("ESS pi seragam = n", abs(hand["ess_labeled"] - 2.0) < 1e-12)
    # Hajek tanpa N: bobot sama -> rectifier rata-rata residual.
    hajek = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": 0.1},
         {"y": 0, "f": 0.0, "pi": 0.1}],
        f_population_mean=0.2)
    check("PPI Hajek tangan", abs(hajek["theta_ppi"] - 0.7) < 1e-12,
          hajek)

    # Regresi EGM merge blocker: pi sangat kecil dulu crash
    # OverflowError di ESS (1e-200, HT+Hajek) atau theta raksasa
    # tanpa peringatan (1e-100 HT theta ~1e98). Keduanya kini
    # InputError bersih di kedua mode.
    def _ditolak(call):
        try:
            call()
        except InputError:
            return True
        except BaseException:
            return False
        return False

    for mode_name, pop in (("HT", 100), ("Hajek", None)):
        check(f"pi 1e-200/1e-100 {mode_name} InputError bukan "
              "OverflowError/theta raksasa",
              all(_ditolak(lambda pi=pi, pop=pop: ppi_estimate(
                  [{"y": 1, "f": 0.0, "pi": pi},
                   {"y": 0, "f": 0.0, "pi": 0.5}],
                  f_population_mean=0.5, population_n=pop))
                  for pi in (1e-200, 1e-100)))
    # Lantai pi inklusif: pi tepat 1e-6 Hajek diterima, tetapi
    # dominasi bobot + theta di luar [0,1] wajib diperingatkan.
    floor_hajek = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": MIN_PI},
         {"y": 0, "f": 0.0, "pi": 0.5}],
        f_population_mean=0.5)
    check("pi tepat lantai Hajek diterima + peringatan ESS/[0,1]",
          floor_hajek["ess_labeled"] < 2.0
          and len(floor_hajek["warnings"]) >= 2, floor_hajek)
    # Lapisan kedua: pi tepat lantai tetapi population_n kecil
    # memberi theta ~1e4 -- ditolak magnitudo, bukan diloloskan
    # hanya karena lolos lantai.
    check("pi lantai HT magnitudo raksasa ditolak",
          _ditolak(lambda: ppi_estimate(
              [{"y": 1, "f": 0.0, "pi": MIN_PI},
               {"y": 0, "f": 0.0, "pi": 0.5}],
              f_population_mean=0.5, population_n=100)))
    # Theta moderat di luar [0,1] diterima dengan peringatan,
    # bukan diam-diam dan bukan ditolak berlebihan.
    outside = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": 0.01},
         {"y": 0, "f": 0.0, "pi": 0.5}],
        f_population_mean=0.5, population_n=100)
    check("theta moderat di luar [0,1] + peringatan",
          abs(outside["theta_ppi"] - 1.5) < 1e-12
          and bool(outside["warnings"]), outside)

    # Simulasi utama: f bagus. Bias kecil, coverage wajar, CI PPI
    # lebih sempit pada n berlabel sama, naif bias oleh oversample.
    sim = simulate({"reps": 400, "seed": 20261212})
    check("sim berlabel SIMULASI",
          sim["mode"] == "SIMULATION_ONLY_NOT_PRODUCTION")
    check("sim PPI nyaris tak bias", abs(sim["bias_ppi"]) < 0.01, sim)
    check("sim human IPW nyaris tak bias",
          abs(sim["bias_human_only_ipw"]) < 0.01, sim)
    check("sim naif bias oleh oversample discordant",
          abs(sim["bias_naive_unweighted"]) > 0.02, sim)
    check("sim coverage PPI (rata-rata populasi terrealisasi) wajar",
          0.90 <= sim["coverage95_ppi_finite_population_mean"]
          <= 0.99, sim)
    check("sim coverage human (rata-rata populasi) wajar",
          0.90 <= sim["coverage95_human_only_finite_population_mean"]
          <= 0.99, sim)
    check("sim coverage vs parameter lebih rendah (dinyatakan jujur)",
          sim["coverage95_ppi_vs_prevalence_parameter"]
          < sim["coverage95_ppi_finite_population_mean"], sim)
    check("sim CI PPI lebih sempit saat f bagus",
          sim["mean_ci_width_ppi"] < sim["mean_ci_width_human_only"],
          sim)
    check("sim RMSE PPI lebih kecil saat f bagus",
          sim["rmse_ppi"] < sim["rmse_human_only"], sim)

    # Rezim f acak: PPI tetap nyaris tak bias tetapi TIDAK lebih
    # sempit -- tidak ada klaim superioritas universal.
    # Sampling seragam di rezim ini supaya efek f acak terisolasi
    # dari korelasi pi-discordance dengan residual.
    sim_bad = simulate({"judge_sensitivity": 0.5,
                        "judge_specificity": 0.5,
                        "pi_discordant": 0.2, "pi_concordant": 0.2,
                        "reps": 200, "seed": 777})
    check("sim f acak PPI tetap nyaris tak bias",
          abs(sim_bad["bias_ppi"]) < 0.015, sim_bad)
    check("sim f acak PPI tidak lebih sempit",
          sim_bad["mean_ci_width_ppi"]
          >= 0.95 * sim_bad["mean_ci_width_human_only"], sim_bad)

    # Regresi EGM: pi kecil sah tidak crash stokastik dan
    # denominator terhitung. pi=1e-9: semua repetisi kosong ->
    # INSUFFICIENT_DATA, metrik null (bukan bias=-prevalensi).
    tiny = simulate({"population_n": 50, "pi_discordant": 1e-9,
                     "pi_concordant": 1e-9, "reps": 10, "seed": 1})
    check("sim pi sangat kecil insufficient bukan crash/nol",
          tiny["status"] == "INSUFFICIENT_DATA"
          and tiny["denominator_reps"] == 0
          and tiny["reps_evaluated"] == 0
          and tiny["reps_skipped_empty"] == 10
          and tiny["bias_ppi"] is None
          and tiny["coverage95_ppi_finite_population_mean"] is None
          and tiny["mean_n_labeled"] is None, tiny)
    # pi=0.01 seed 0 sebelumnya crash InputError (repetisi 1 item).
    sparse = simulate({"population_n": 50, "pi_discordant": 0.01,
                       "pi_concordant": 0.01, "reps": 10, "seed": 0})
    check("sim repetisi 0/1 berlabel dilewati+dihitung",
          sparse["reps_evaluated"]
          + sparse["reps_skipped_insufficient_labeled"]
          + sparse["reps_skipped_estimator_error"] == 10
          and sparse["denominator_reps"] == sparse["reps_evaluated"]
          and sparse["status"] == "INSUFFICIENT_DATA", sparse)
    check("sim denominator bukan reps saat ada yang terlewati",
          sparse["reps_skipped_insufficient_labeled"] > 0
          and sparse["denominator_reps"] < 10, sparse)
    # Strata pi=1 + pi kecil: repetisi semua-berlabel-pi=1 sah di
    # simulasi (strata pi<1 nol tersampling), bukan crash.
    mixed = simulate({"population_n": 50, "pi_discordant": 1.0,
                      "pi_concordant": 0.001, "reps": 20, "seed": 3})
    check("sim pi discordant=1 tidak crash stokastik",
          mixed["reps_evaluated"] + mixed["reps_skipped_empty"]
          + mixed["reps_skipped_singleton"]
          + mixed["reps_skipped_estimator_error"] == 20, mixed)
    check("sim normal status OK denominator=reps",
          sim["status"] == "OK" and sim["denominator_reps"] == 400
          and sim["reps_skipped_insufficient_labeled"] == 0, sim)

    # Deterministik.
    sim2 = simulate({"reps": 50, "seed": 5})
    sim3 = simulate({"reps": 50, "seed": 5})
    check("sim deterministik seed sama", sim2 == sim3)

    # Input rusak.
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
            raise AssertionError("input rusak lolos")
    checks.append("input rusak ditolak")
    try:
        load_json('{"reps":10,"reps":20}')
    except InputError:
        checks.append("JSON duplikat ditolak")
    else:
        raise AssertionError("JSON duplikat lolos")

    print(f"self-test: OK (shadow_ppi: {len(checks)} pemeriksaan — "
          "Dawid-Skene EM, PPI rectifier, simulasi coverage/bias/"
          "lebar CI, rezim f acak, input rusak)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Desain + simulasi shadow Dawid-Skene/PPI "
                    "(simulasi, bukan produksi).")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("simulate", "dawid-skene", "ppi"):
        p = sub.add_parser(name)
        p.add_argument("--input", required=True,
                       help="file JSON atau - untuk stdin")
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
                raise InputError("input harus objek JSON")
            for k in payload:
                if k not in ("labels_a", "labels_b", "max_iter"):
                    raise InputError(f"kunci tak dikenal {k!r}")
            result = dawid_skene(payload.get("labels_a"),
                                 payload.get("labels_b"),
                                 payload.get("max_iter", 500))
        else:
            if not _is(payload, dict):
                raise InputError("input harus objek JSON")
            for k in payload:
                if k not in ("labeled", "f_population_mean",
                             "f_unlabeled", "population_n"):
                    raise InputError(f"kunci tak dikenal {k!r}")
            result = ppi_estimate(
                payload.get("labeled"),
                f_population_mean=payload.get("f_population_mean"),
                f_unlabeled=payload.get("f_unlabeled"),
                population_n=payload.get("population_n"))
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: tidak bisa membaca input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2,
                     allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
