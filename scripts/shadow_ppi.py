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
    bukan pengganti label manusia. Toleransi konvergensi EM
    dikap tol <= 1e-6 (InputError di atasnya): tol besar
    mis. 0,05/0,9 berhenti di iterasi pertama/awal tetapi
    mengaku converged, titiknya nyaris inisialisasi.

(c) Estimator PPI (prediction-powered inference) rectifier untuk
    rata-rata label sebenarnya theta = E[y]:
        theta_hat = mean_populasi(f) + rectifier,
        rectifier = (1/N) * sum_berlabel (y_i - f_i) / pi_i
    (Horvitz-Thompson bila N populasi diketahui; Hajek berbobot
    bila tidak). f adalah prediksi/skor judge di [0,1] yang tersedia
    untuk seluruh populasi (sensus) atau sampel tak berlabel besar.
    Varians rectifier memakai estimator desain Poisson-sampling;
    varians mean(f) nol untuk sensus, var/n untuk sampel tak berlabel.
    CI 95% diklamp ke [0,1] dengan kritis t Satterthwaite
    (df dari kontribusi varians per item, kritis dikap 3,0):
    kritis normal z=1,96 UNDERCOVER terukur (coverage PPI
    0,92-0,95 dan human-only serendah 0,54 pada grid
    prevalensi/pop/pi, 400-800 ulangan/sel) karena varians
    didominasi sedikit residual discordant (df median 6-12).
    Kritis t-Satterthwaite terkap: coverage PPI 0,96-0,97 di
    rezim yang sama kecuali df sangat kecil (pop 200 + pi
    0,05/0,01: 0,75; df Satterthwaite PPI/human < 5 kini
    berstatus INSUFFICIENT_DATA berkode, bukan OK berperingatan
    saja). TAPI
    Satterthwaite TIDAK memperbaiki pi_concordant kecil dengan
    pi_discordant=0,5 (prevalensi 0,30, N=2000, 400 ulangan x
    2 seed): coverage PPI 0,60-0,66 pada pi_c=0,01 (ESS median
    ~27), 0,78-0,81 pada 0,02, 0,95 pada 0,05, 0,96-0,98 pada
    0,10 -- residual concordant jarang tak-nol sehingga
    estimator varians plug-in sering mendekati nol (df median
    justru ~98 pada pi_c=0,01). Karena itu lantai
    decision-grade: pi berlabel minimum < 0,10 ATAU ESS < 30
    -> status INSUFFICIENT_DATA + kode peringatan terstruktur
    (PI_BELOW_DECISION_FLOOR / ESS_SMALL) dan CI PPI di-union
    dengan Wilson atas ESS sebagai lantai ketidakpastian
    (coverage rezim terflag 1,00 pada 600 ulangan/sel grid
    pi_c 0,01-0,05, lebar ~0,15-0,36: konservatif disengaja,
    bukan decision-grade; rezim sehat pi_c>=0,10 & ESS>=30
    tetap decision-grade). Lantai SE di bawah berlaku juga di
    rezim sehat terdeklarasi bila SE plug-in degenerat: SE PPI diberi lantai dari batas
    atas Wilson momen-kedua residual per stratum pi (SE=0 dari
    residual semua nol bukan bukti theta pasti), SE plug-in
    tepat 0 atau theta/human di luar [0,1] -> status
    INSUFFICIENT_DATA + union Wilson ESS, bukan OK ber-CI
    lebar-nol/terklamp [1,1]. Tanpa deklarasi design_pi_min
    lantai pi hanya memeriksa pi teramati dan stratum pi kecil
    nol-tersampling tak terlihat -> status INSUFFICIENT_DATA +
    kode DESIGN_PI_MIN_UNDECLARED (fail-closed; rezim sehat
    yang mendeklarasikan design_pi_min>=0,10 tidak berubah).
    Konsistensi desain HT juga diperiksa bila population_n dan
    design_pi_min terdeklarasi: E[n_berlabel] >= N*design_pi_min
    (kopling Bernoulli: ekor bawah n tidak lebih ringan dari
    Binomial(N, design_pi_min)) dan E[sum_berlabel 1/pi] = N
    (varians <= N(1-d)/d, suku <= 1/d: batas Bernstein). Batas
    ekor (Chernoff KL untuk n, Bernstein untuk sum 1/pi) di
    bawah 1e-3 -> INSUFFICIENT_DATA berkode
    N_LABELED_BELOW_DESIGN_EXPECTATION /
    SUM_INV_PI_INCONSISTENT_WITH_POPULATION_N + union Wilson
    ESS: mis. 30 item pi=0,10 dengan N=100000/design 0,10 dulu
    OK ber-CI lebar ~0,001 padahal n yang diharapkan >= 10000
    dan sum 1/pi = 300, bukan ~100000 -- pi/N/n salah catat,
    bukan estimasi decision-grade. Tanpa population_n (Hajek)
    atau tanpa deklarasi design_pi_min pemeriksaan ini tidak
    jalan (yang terakhir sudah insufficient sendiri). Lolos
    pemeriksaan konsistensi BUKAN bukti pi/N benar: rasio
    menengah (sum(1/pi)/N menyimpang moderat dari 1, atau n
    moderat di bawah ekspektasi) dapat lolos batas ekor
    >= 1e-3, terutama pada N kecil / design_pi_min kecil --
    pemeriksaan ini hanya menangkap inkonsistensi ekstrem.
    Sampel f tak berlabel juga diberi lantai: var(mean f)
    plug-in nol dari sampel kecil identik (mis. f_unlabeled
    [0,5, 0,5]) dulu tidak masuk SE/df sama sekali sehingga
    CI sempit berstatus OK padahal mean(f) nyaris tak
    diketahui. Kini momen kedua f diganti batas atas Wilson
    z=1,0-nya (lantai varians f, komponen df_f = n_f-1 selalu
    masuk Satterthwaite walau var_f plug-in 0), dan
    n_f < 30 atau var_f tepat 0 berstatus INSUFFICIENT_DATA
    berkode F_UNLABELED_SMALL / F_UNLABELED_ZERO_VARIANCE +
    union Wilson ESS. Sensus f_population_mean tidak terkena
    (varians mean(f) memang nol menurut definisi sensus).
    Human-only juga
    di-union dengan Wilson atas ESS: tanpa itu sampel nol
    positif memberi SE=0 dan CI [0,0] palsu (coverage 0,54-0,79
    prevalensi rendah); union hanya melebarkan. Pembanding
    human-only memakai sampel berlabel yang sama (n sama)
    dengan IPW Hajek/HT.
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
# Lantai decision-grade (bukan lantai validitas aritmetika):
# pi berlabel minimum < 0,10 atau ESS < 30 -> status
# INSUFFICIENT_DATA. Bukti simulasi di docstring modul:
# pi_c=0,01 coverage PPI 0,60-0,66 (ESS ~27) walau kritis
# Satterthwaite dipakai; pi_c=0,10/ESS~254 sehat 0,96-0,98.
PI_DECISION_FLOOR = 0.10
ESS_DECISION_MIN = 30.0
# z batas atas Wilson momen-kedua residual untuk lantai SE:
# 1,96 membuat coverage simulasi sehat 1,000 (lebar +39%);
# z=1,0 (~84% satu sisi) dikalibrasi di self-test simulasi.
SE_FLOOR_WILSON_Z = 1.0
# Ambang batas-ekor konsistensi desain HT (lihat docstring):
# batas Chernoff/Bernstein peluang desain sah menghasilkan
# n_berlabel / sum(1/pi) seekstrem teramati; di bawah ini
# pi/population_n/n dianggap tak konsisten (fail-closed).
DESIGN_CONSISTENCY_TAIL_BOUND = 1e-3
# Bobot oversample: rasio maks/min <= 1,01 = konstan (ditolak,
# tidak mengoreksi apa pun); 1,01 < rasio <= 1,10 = nyaris
# konstan (peringatan berkode saja -- bobot sah desain
# oversample ringan memang bisa bervariasi sekecil itu, dan
# koreksi maksimumnya pun kecil; menolaknya akan menghukum
# desain sah, jadi status tidak diubah oleh rasio ini saja).
CONSTANT_WEIGHT_RATIO = 1.01
NEAR_CONSTANT_WEIGHT_RATIO = 1.10
# Kap toleransi konvergensi EM Dawid-Skene: tol besar (mis.
# 0,05/0,9) membuat delta iterasi pertama < tol sehingga EM
# berhenti di titik nyaris-inisialisasi tetapi mengaku
# converged=True (tol=0,9 dulu status OK 1 iterasi). Tol
# adalah ambang berhenti numerik, bukan knob akurasi bebas:
# di atas kap ini ditolak InputError, bukan dilonggarkan.
MAX_DS_TOL = 1e-6
# Lantai decision-grade sampel f tak berlabel: n_f < 30 atau
# varians f teramati tepat 0 (semua skor identik) bukan bukti
# mean(f) pasti -- lihat lantai varians f di ppi_estimate.
F_UNLABELED_DECISION_MIN = 30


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

def _ds_em(counts, prevalence, sens, spec, max_iter, tol):
    """Satu run EM atas hitungan pola (boleh berbobot/float)."""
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
    """DS dua penilai + diagnostik identifikasi multi-inisialisasi.

    weights: bobot IPW per item (mis. 1/pi desain oversample
    discordant). Tanpa bobot, sampel oversample discordant
    mentah BIAS besar terukur (prevalensi 0,44 vs sejati 0,30,
    sens penilai runtuh; simulasi n=20000 pi_d=0,5/pi_c=0,1) --
    pemanggil yang tahu sampelnya oversample WAJIB menyatakan
    oversampled=True; tanpa weights statusnya
    INSUFFICIENT_DATA + kode OVERSAMPLE_UNWEIGHTED, bukan angka
    yang tampak sah. Modul tidak bisa mendeteksi oversample
    dari label saja, jadi deklarasi itu tanggung jawab
    pemanggil dan dinyatakan di output.

    Identifikasi: 5 parameter vs 3 df pola -- EM dijalankan
    dari 10 inisialisasi (termasuk orientasi terbalik); solusi
    dengan loglik dalam 1,0 dari maksimum dilaporkan sebagai
    rentang prevalensi setara-loglik. Rentang > 0,05 atau
    solusi setara dengan sens/spec < 0,5 (label-switching
    setara) -> peringatan terstruktur, status bukan OK
    (NOT_IDENTIFIED) dan titik ditandai tidak reliabel.
    Toleransi loglik diskalakan bobot rata-rata supaya
    invarian terhadap skala bobot; bobot
    konstan pada sampel oversampled ditolak terstruktur
    (OVERSAMPLE_CONSTANT_WEIGHTS: bobot konstan tidak
    mengoreksi oversample apa pun); rasio bobot 1,01-1,10
    hanya diperingatkan berkode
    OVERSAMPLE_WEIGHTS_NEAR_CONSTANT tanpa mengubah status
    (bobot sah oversample ringan bisa bervariasi sekecil itu).
    Non-konvergensi primer
    berkode DS_NOT_CONVERGED. tol dikap <= 1e-6: tol besar
    (0,05/0,9) berhenti nyaris di inisialisasi tetapi mengaku
    converged -- ditolak InputError. Bukti: pola eksak
    prevalensi 0,30 sens 0,90/0,80 spec 0,85/0,90 memberi
    loglik identik pada prevalensi 0,23-0,51; penilai sejati
    sens=spec=0,30 dilaporkan EM tunggal sebagai prevalensi
    0,62 sens ~0,72 tanpa peringatan (solusi terbalik).
    """
    a = _labels(labels_a, "labels_a")
    b = _labels(labels_b, "labels_b")
    if len(a) != len(b):
        raise InputError("labels_a dan labels_b harus sama panjang")
    if not _is(max_iter, int) or not (1 <= max_iter <= 10000):
        raise InputError("max_iter harus int 1..10000")
    if not _is(oversampled, bool):
        raise InputError("oversampled harus bool")
    if not (_is(tol, int) or _is(tol, float)) \
            or not math.isfinite(float(tol)) \
            or not (0.0 < float(tol) <= MAX_DS_TOL):
        raise InputError(
            f"tol harus angka hingga di (0, {MAX_DS_TOL:g}]: "
            "tol besar berhenti nyaris di inisialisasi tetapi "
            "mengaku converged")
    tol = float(tol)
    if weights is None:
        wts = [1.0] * len(a)
    else:
        if not _is(weights, list) or len(weights) != len(a):
            raise InputError("weights harus list sepanjang label")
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
        # Orientasi terbalik: tanpa inisialisasi sens/spec < 0,5
        # EM tidak pernah mencapai solusi label-switch setara.
        (emp, [0.3, 0.3], [0.3, 0.3]),
        (1.0 - emp, [0.35, 0.35], [0.35, 0.35]),
    ]
    solutions = [_ds_em(counts, p0, list(s0), list(c0),
                        max_iter, tol)
                 for p0, s0, c0 in inits]
    # Primer = inisialisasi pertama yang logliknya dalam 1e-6
    # dari maksimum (orientasi sens=spec=0,8 lama). Tanpa
    # toleransi seri ini, noise floating pada kontinum
    # setara-loglik memilih titik prevalensi arbitrer; titik
    # tetap ditandai tidak reliabel bila tidak teridentifikasi.
    # Toleransi loglik diskalakan bobot rata-rata: loglik
    # berbobot berskala linear dengan pengali konstan bobot,
    # jadi toleransi tetap 1,0 menyempitkan/melebarkan rentang
    # setara-loglik secara artifisial saat bobot diskalakan.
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
            f"hanya {len(present)} dari 4 pola label hadir; parameter "
            "penilai lemah teridentifikasi")
        codes.append("MISSING_LABEL_PATTERNS")
    for r in range(2):
        if sens[r] < 0.5 or spec[r] < 0.5:
            warnings.append(
                f"penilai {r}: sensitivitas/spesifisitas < 0,5 "
                "(lebih buruk dari acak pada orientasi ini / "
                "label-switching)")
            codes.append("RATER_BELOW_CHANCE")
        if sens[r] + spec[r] <= 1.0:
            warnings.append(
                f"penilai {r}: sensitivitas+spesifisitas <= 1 "
                "(tidak lebih baik dari acak / risiko label-switching)")
            codes.append("RATER_SENS_SPEC_LE_1")
    if prev_range[1] - prev_range[0] > 0.05:
        warnings.append(
            "DS tidak teridentifikasi: inisialisasi ganda mencapai "
            f"loglik setara (dalam 1,0) pada prevalensi "
            f"{prev_range[0]:.3f}-{prev_range[1]:.3f}; titik yang "
            "dilaporkan dipilih inisialisasi, bukan data -- jangan "
            "kutip prevalensi/sens/spec sebagai estimasi")
        codes.append("DS_NOT_IDENTIFIED")
    if any(x["sens"][r] < 0.5 or x["spec"][r] < 0.5
           for x in near for r in range(2)):
        warnings.append(
            "solusi setara-loglik dengan sens/spec < 0,5 ada: "
            "orientasi label laten (label-switching) tidak "
            "ditentukan data dua penilai ini")
        codes.append("DS_LABEL_SWITCH_EQUIVALENT")
    if prevalence < 0.01 or prevalence > 0.99:
        warnings.append("prevalensi laten di dekat batas 0/1")
        codes.append("PREVALENCE_NEAR_BOUNDARY")
    status_reasons = []
    if not sol["converged"]:
        warnings.append(
            f"EM primer tidak konvergen dalam {max_iter} iterasi "
            f"(tol {tol:g}): titik yang dilaporkan bukan titik "
            "stasioner terverifikasi")
        codes.append("DS_NOT_CONVERGED")
        status_reasons.append("EM primer tidak konvergen")
    # Konstan (rasio maks/min <= 1,01): koreksi oversample-nya
    # dapat diabaikan, setara tanpa bobot -> ditolak. Rasio
    # 1,01-1,10: nyaris konstan, koreksi maksimumnya kecil,
    # tetapi bobot sah desain oversample ringan memang bisa
    # bervariasi sekecil itu -- peringatan berkode saja, status
    # tidak diubah (menolaknya menghukum desain sah).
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
            "sampel dinyatakan oversample tetapi bobot konstan/"
            "nyaris konstan (rasio maks/min <= 1,01): bobot "
            "seperti itu tidak mengoreksi "
            "oversample apa pun dan setara tanpa bobot -- "
            "berikan weights=1/pi yang bervariasi menurut stratum")
        codes.append("OVERSAMPLE_CONSTANT_WEIGHTS")
        status_reasons.append(
            "oversample dengan bobot konstan (variasi nol)")
    if oversampled and _near_constant_weights:
        warnings.append(
            "sampel dinyatakan oversample tetapi bobot nyaris "
            f"konstan (rasio maks/min {_weight_ratio:.3f} di "
            "(1,01, 1,10]): koreksi oversample maksimum dari "
            "bobot sevariasi ini kecil -- sah hanya bila desain "
            "oversample-nya memang seringan itu (pi stratum "
            "berasio <= 1,10); bila oversample-nya material, "
            "weights=1/pi yang benar harus bervariasi jauh "
            "lebih besar")
        codes.append("OVERSAMPLE_WEIGHTS_NEAR_CONSTANT")
    if oversampled and weights is None:
        warnings.append(
            "sampel dinyatakan oversample (mis. discordant) tetapi "
            "tanpa bobot IPW: DS mentah atas sampel itu bias besar "
            "terukur (prevalensi 0,44 vs 0,30 pada desain "
            "pi_d=0,5/pi_c=0,1) -- berikan weights=1/pi atau jangan "
            "jalankan DS atas sampel ini")
        codes.append("OVERSAMPLE_UNWEIGHTED")
        status_reasons.append("oversample tanpa bobot IPW")
    _not_identified = ("DS_NOT_IDENTIFIED" in codes
                       or "DS_LABEL_SWITCH_EQUIVALENT" in codes)
    if _not_identified:
        status_reasons.append(
            "DS dua penilai tidak teridentifikasi: titik dipilih "
            "inisialisasi, bukan data")
    # Dedup: kode per-penilai (RATER_*) muncul sekali per
    # penilai; daftar kode adalah himpunan terurut, bukan
    # multiset -- teks peringatan per-penilai tetap utuh.
    codes = list(dict.fromkeys(codes))
    warnings = list(dict.fromkeys(warnings))
    # Status bukan OK bila titik tidak boleh dikutip: data
    # kurang/salah bobot/non-konvergen = INSUFFICIENT_DATA;
    # semata tidak teridentifikasi = NOT_IDENTIFIED.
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
            "loglik_scale": ("toleransi diskalakan bobot "
                             "rata-rata; invarian skala bobot"),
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
        "caveat": ("Dua penilai biner: model nyaris jenuh (5 "
                   "parameter, 3 df pola), hasil bergantung pada "
                   "asumsi independensi bersyarat dan inisialisasi; "
                   "rentang setara-loglik dilaporkan di "
                   "identifiability. Sampel oversample discordant "
                   "mentah tanpa bobot IPW bias besar -- nyatakan "
                   "oversampled dan berikan weights=1/pi. "
                   "Diagnostik, bukan pengganti label manusia."),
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


def _t975(df):
    """Kuantil t 0,975 aproksimasi ekspansi Hill, dikap 3,0.

    Kap mencegah df->1 meledakkan lebar (t sejati 12,7) tanpa
    mengubah coverage terukur pada grid simulasi; df>=4
    aproksimasinya akurat <0,01. df tak hingga -> z normal.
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
    """df dari komponen varians [(var_i, df_i), ...].

    Komponen per-item df_i=1; komponen mean(f) sampel df=n_f-1.
    Total varians nol -> None (kritis normal, CI degenerat
    ditangani union Wilson untuk human-only / peringatan).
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
    # design_pi_min: pi stratum terkecil menurut DESAIN, termasuk
    # stratum yang kebetulan nol tersampling (tidak terlihat dari
    # labeled saja). Tanpa ini lantai pi hanya memeriksa pi yang
    # teramati; simulate() selalu mengisinya.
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
        var_f_floor = 0.0
        n_f = None
        df_f = None
        f_source = "population_census"
    else:
        if not _is(f_unlabeled, list) or len(f_unlabeled) < 2 \
                or len(f_unlabeled) > MAX_N:
            raise InputError("f_unlabeled harus list 2..cap skor")
        vals = [_prob(v, "f_unlabeled[]") for v in f_unlabeled]
        n_f = len(vals)
        f_mean = sum(vals) / n_f
        # Momen kedua teramati m2 = mean((f-mean)^2); var(mean)
        # plug-in = m2/(n_f-1). Sampel kecil identik memberi
        # m2=0 -> var_f=0 palsu (mean(f) dianggap pasti).
        # Lantai: m2 diganti batas atas Wilson z=1,0-nya
        # (pseudo-sukses n_f*m2 dari n_f, (f-mean)^2 di [0,1],
        # sama seperti lantai residual per stratum pi), lalu
        # var lantai = u/(n_f-1). Komponen df_f di bawah selalu
        # memakai varians efektif ini, juga saat var_f=0.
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
        codes.append("ALL_PI_ONE_STRATUM_UNSAMPLED")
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
        codes.append("THETA_OUTSIDE_UNIT_INTERVAL")
    if ess < 2.0:
        warnings.append(
            f"ESS berlabel {ess:.3g} < 2: satu bobot IPW "
            "mendominasi sampel; SE sandwich/desain dapat "
            "meremehkan ketidakpastian")
        codes.append("ESS_BELOW_2")
    ppi_components = list(rect_components)
    if df_f:
        # df f tetap dihitung walau var_f plug-in 0: komponennya
        # varians f efektif (lantai momen-kedua), bukan nol yang
        # dulu hilang dari Satterthwaite sama sekali.
        ppi_components.append((var_f_effective, float(df_f)))
    df_ppi = _satterthwaite_df(ppi_components)
    df_human = _satterthwaite_df(human_components)
    crit_ppi = _t975(df_ppi)
    crit_human = _t975(df_human)
    if (df_ppi is not None and df_ppi < 5.0) or \
            (df_human is not None and df_human < 5.0):
        warnings.append(
            "df Satterthwaite CI < 5: varians didominasi sangat "
            "sedikit item; coverage CI95 dapat jauh di bawah "
            "nominal walau kritis t terkap dipakai -- kumpulkan "
            "label lebih banyak, jangan baca CI sebagai 95%")
        codes.append("SATTERTHWAITE_DF_BELOW_5")
    # Lantai SE residual per stratum pi: varians plug-in nol/
    # nyaris nol (residual teramati semua nol, mis. y=f pada 30
    # item pi=0,10 ESS=30) bukan bukti theta pasti -- residual
    # populasi tak teramati bisa tak-nol. Momen kedua residual
    # per stratum diganti batas atas Wilson-nya (sukses
    # pseudo = n_g * mean(r^2), trials n_g; r^2 di [0,1])
    # lalu var lantai = sum_g (sum_i c_i) * u_g dengan c_i
    # koefisien varians desain per item. Di rezim sehat lantai
    # ini hanya melebarkan seperlunya; CI lebar-nol mustahil.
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
    # SE efektif = komponenwise max (varians f efektif +
    # maks(varians rectifier plug-in, lantai rectifier)):
    # >= SE plug-in dan >= SE lantai, tidak mencampur lantai
    # f dengan rectifier plug-in yang lebih kecil dari
    # lantainya atau sebaliknya.
    se = math.sqrt(var_f_effective
                   + max(var_rect, _var_floor_rect))
    # Lantai decision-grade: pi minimum < 0,10 atau ESS < 30.
    # Coverage PPI runtuh terukur di rezim ini (0,60-0,66 pada
    # pi_c=0,01/ESS~27) dan Satterthwaite tidak memperbaikinya,
    # jadi statusnya INSUFFICIENT_DATA dan CI PPI di-union
    # Wilson(ESS) sebagai lantai ketidakpastian (konservatif,
    # coverage terflag 1,00 di grid simulasi). Rezim sehat
    # (pi>=0,10 dan ESS>=30) tidak diubah sama sekali.
    if design_pi_min is not None:
        design_pi_min = _prob(design_pi_min, "design_pi_min",
                              lo_open=True)
    min_pi_observed = min(item["pi"] for item in lab)
    min_pi = min_pi_observed
    if design_pi_min is not None:
        min_pi = min(min_pi, design_pi_min)
    status_reasons = []
    if design_pi_min is None:
        # Fail-closed terstruktur: tanpa deklarasi desain,
        # lantai pi hanya memeriksa pi teramati; stratum pi
        # kecil yang nol tersampling tidak terlihat dari labeled
        # saja. Rezim sehat yang mendeklarasikan
        # design_pi_min>=0,10 tidak terpengaruh.
        status_reasons.append(
            "design_pi_min tidak dideklarasikan: lantai pi "
            "hanya memeriksa pi teramati")
        warnings.append(
            "design_pi_min tidak dideklarasikan: lantai "
            "decision-grade hanya memeriksa pi yang teramati di "
            "labeled; stratum pi kecil yang kebetulan nol "
            "tersampling tidak terlihat -- status "
            "INSUFFICIENT_DATA, CI di-union Wilson ESS. "
            "Deklarasikan design_pi_min (pi stratum terkecil "
            "menurut desain) untuk status decision-grade")
        codes.append("DESIGN_PI_MIN_UNDECLARED")
    if design_pi_min is not None \
            and design_pi_min > min_pi_observed:
        # Deklarasi tak konsisten: pi teramati berasal dari
        # strata desain, jadi pi desain minimum tidak bisa
        # melebihi pi teramati minimum.
        status_reasons.append(
            "design_pi_min melebihi pi teramati minimum "
            "(deklarasi desain tak konsisten)")
        warnings.append(
            f"design_pi_min={design_pi_min:g} > pi teramati "
            f"minimum {min_pi_observed:g}: deklarasi desain "
            "tak konsisten -- status INSUFFICIENT_DATA")
        codes.append("DESIGN_PI_MIN_INCONSISTENT")
    if se_plugin == 0.0:
        status_reasons.append(
            "SE PPI plug-in tepat 0 (residual teramati degenerat)")
        warnings.append(
            "SE PPI plug-in tepat 0: residual teramati semua nol/"
            "konstan bukan bukti theta pasti -- status "
            "INSUFFICIENT_DATA, CI diberi lantai SE residual + "
            "union Wilson ESS, bukan CI lebar-nol berstatus OK")
        codes.append("SE_ZERO_DEGENERATE")
    if not (0.0 <= theta <= 1.0) or not (0.0 <= human <= 1.0):
        status_reasons.append(
            "theta/human-only di luar [0,1] (CI terklamp "
            "menyembunyikan degenerasi)")
        if "THETA_OUTSIDE_UNIT_INTERVAL" not in codes:
            codes.append("THETA_OUTSIDE_UNIT_INTERVAL")
    if min_pi < PI_DECISION_FLOOR:
        status_reasons.append(
            f"pi berlabel minimum {min_pi:g} < lantai "
            f"decision-grade {PI_DECISION_FLOOR:g}")
        warnings.append(
            f"pi berlabel minimum {min_pi:g} di bawah lantai "
            f"decision-grade {PI_DECISION_FLOOR:g}: coverage CI "
            "PPI runtuh terukur di rezim pi_concordant kecil "
            "(0,60-0,66 pada pi_c=0,01) -- status "
            "INSUFFICIENT_DATA, CI di-union Wilson ESS, jangan "
            "kutip sebagai decision-grade; naikkan pi stratum "
            "itu ke >= 0,10")
        codes.append("PI_BELOW_DECISION_FLOOR")
    if ess < ESS_DECISION_MIN:
        status_reasons.append(
            f"ESS berlabel {ess:.3g} < {ESS_DECISION_MIN:g}")
        warnings.append(
            f"ESS berlabel {ess:.3g} < {ESS_DECISION_MIN:g}: "
            "ukuran sampel efektif terlalu kecil untuk CI "
            "decision-grade -- status INSUFFICIENT_DATA, CI PPI "
            "di-union Wilson ESS")
        codes.append("ESS_SMALL")
    if f_source == "unlabeled_sample" \
            and n_f < F_UNLABELED_DECISION_MIN:
        status_reasons.append(
            f"sampel f tak berlabel n_f={n_f} < "
            f"{F_UNLABELED_DECISION_MIN}")
        warnings.append(
            f"f_unlabeled hanya n_f={n_f} skor (< "
            f"{F_UNLABELED_DECISION_MIN}): mean(f) dari sampel "
            "sekecil itu bukan decision-grade -- status "
            "INSUFFICIENT_DATA, CI diberi lantai varians f "
            "momen-kedua + union Wilson ESS; kumpulkan skor "
            "tak berlabel lebih banyak atau berikan sensus "
            "f_population_mean")
        codes.append("F_UNLABELED_SMALL")
    if f_source == "unlabeled_sample" and var_f == 0.0:
        status_reasons.append(
            "varians f tak berlabel teramati tepat 0 (semua "
            "skor identik)")
        warnings.append(
            "semua skor f_unlabeled identik (var_f plug-in "
            "tepat 0): itu bukan bukti mean(f) populasi pasti "
            "-- status INSUFFICIENT_DATA, varians mean(f) "
            "diberi lantai momen-kedua Wilson dan df_f tetap "
            "dihitung, CI di-union Wilson ESS; bila f memang "
            "konstan menurut sensus, berikan "
            "f_population_mean")
        codes.append("F_UNLABELED_ZERO_VARIANCE")
    # df Satterthwaite < 5: coverage CI dapat jauh di bawah
    # nominal (docstring modul) -- status bukan OK, bukan
    # peringatan saja di atas status OK.
    _df_below = [name for name, _df in
                 (("PPI", df_ppi), ("human-only", df_human))
                 if _df is not None and _df < 5.0]
    if _df_below:
        status_reasons.append(
            "df Satterthwaite < 5 ("
            + ", ".join(_df_below)
            + "): varians didominasi sangat sedikit item, "
            "coverage CI95 tidak decision-grade")
    # Konsistensi population_n/pi/n (HT + design terdeklarasi):
    # n_berlabel jauh di bawah N*design_pi_min atau
    # sum(1/pi) jauh dari N berarti pi/N/n salah catat --
    # CI sempit dari desain yang tak konsisten bukan bukti.
    # d konservatif = min(design, pi teramati minimum) supaya
    # deklarasi design yang sudah tak konsisten tidak dihitung
    # dua kali. Batas ekor: Chernoff KL Binomial(N, d) untuk
    # n (kopling: pi_i >= d semua), Bernstein untuk sum(1/pi)
    # (mean N, varians <= N(1-d)/d, suku <= 1/d).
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
                "lolos (consistent=true) bukan bukti "
                "population_n/pi benar: rasio menengah "
                "sum(1/pi)/N atau n moderat di bawah "
                "ekspektasi dapat lolos batas ekor >= 1e-3, "
                "terutama N kecil/design_pi_min kecil; "
                "pemeriksaan hanya menangkap inkonsistensi "
                "ekstrem"),
        }
        if _log10_n_bound < _log10_thresh:
            status_reasons.append(
                f"n berlabel {_n_lab} jauh di bawah ekspektasi "
                f"desain N*design_pi_min={_expected_min_n:g} "
                f"(batas ekor Chernoff log10 "
                f"{_log10_n_bound:.1f} < "
                f"{_log10_thresh:g}): population_n/pi/n tak "
                "konsisten")
            warnings.append(
                f"n berlabel {_n_lab} tidak konsisten dengan "
                f"population_n={population_n} dan "
                f"design_pi_min={design_pi_min:g} (ekspektasi "
                f"n >= {_expected_min_n:g}; batas ekor bawah "
                f"Binomial/Chernoff log10 {_log10_n_bound:.1f}) "
                "-- status INSUFFICIENT_DATA, CI di-union "
                "Wilson ESS; periksa population_n/pi yang "
                "tercatat, CI sempit desain ini bukan bukti")
            codes.append("N_LABELED_BELOW_DESIGN_EXPECTATION")
        if _log10_w_bound < _log10_thresh:
            status_reasons.append(
                f"sum(1/pi) berlabel {_sum_inv_pi:g} jauh dari "
                f"population_n={population_n} (rasio "
                f"{_sum_inv_pi / population_n:.3g}; batas "
                f"Bernstein log10 {_log10_w_bound:.1f} < "
                f"{_log10_thresh:g}): population_n/pi tak "
                "konsisten")
            warnings.append(
                f"sum(1/pi) berlabel {_sum_inv_pi:g} tidak "
                f"konsisten dengan population_n={population_n} "
                "(ekspektasi sum(1/pi) = N pada desain pi yang "
                f"tercatat; batas Bernstein log10 "
                f"{_log10_w_bound:.1f}) -- status "
                "INSUFFICIENT_DATA, CI di-union Wilson ESS; "
                "periksa population_n/pi yang tercatat")
            codes.append(
                "SUM_INV_PI_INCONSISTENT_WITH_POPULATION_N")
    status = "INSUFFICIENT_DATA" if status_reasons else "OK"
    ci_ppi = [min(1.0, max(0.0, theta - crit_ppi * se)),
              min(1.0, max(0.0, theta + crit_ppi * se))]
    if status == "INSUFFICIENT_DATA":
        _pwl, _pwh = _wilson_ci(theta, ess)
        ci_ppi = [min(ci_ppi[0], _pwl), max(ci_ppi[1], _pwh)]
    # Human-only: union dengan Wilson(ESS) -- nol positif
    # tersampling memberi SE desain 0 dan CI [0,0] palsu.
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
        "caveat": ("CI kritis t Satterthwaite terkap 3,0 (df "
                   "kontribusi varians); human-only di-union Wilson "
                   "ESS; pi minimum < 0,10, ESS < 30, "
                   "design_pi_min tak terdeklarasi, SE plug-in 0, "
                   "theta/human di luar [0,1], df Satterthwaite "
                   "< 5, sampel f_unlabeled n_f < 30 atau "
                   "var_f tepat 0 (semua skor identik; varians "
                   "mean(f) diberi lantai momen-kedua Wilson "
                   "dan df_f tetap dihitung), atau "
                   "population_n/pi/n tak konsisten "
                   "(n berlabel jauh di bawah N*design_pi_min "
                   "atau sum(1/pi) jauh dari N, batas ekor "
                   "Chernoff/Bernstein < 1e-3; field "
                   "design_consistency; lolos konsistensi "
                   "bukan bukti pi/N benar -- rasio menengah "
                   "sum(1/pi)/N dapat lolos batas ekor >= 1e-3 "
                   "terutama pada N kecil) -> status "
                   "INSUFFICIENT_DATA dan CI PPI juga di-union "
                   "Wilson ESS (coverage runtuh terukur di rezim "
                   "itu); SE PPI selalu diberi lantai momen-kedua "
                   "residual per stratum pi. Varians rectifier "
                   "estimator desain "
                   "Poisson/Hajek sandwich. pi harus peluang sampling "
                   "sebenarnya yang tercatat; pi salah catat = bias. "
                   "PPI lebih sempit hanya bila f berkorelasi cukup "
                   "dengan y. df<5: coverage dapat jauh di bawah "
                   "nominal (status INSUFFICIENT_DATA)."),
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
                allow_all_pi_one_mismatch=True,
                design_pi_min=min(pi_d, pi_c))
        except InputError:
            # Mis. pi desain di bawah lantai pi / magnitudo
            # estimator degenerat pada repetisi ini. Lewati +
            # hitung, jangan crash; status insufficient di bawah
            # yang menghakimi hasilnya.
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
    elif (reps_insufficient * 2 >= denom
          or (reps_insufficient + skipped) * 2 >= reps):
        # Mayoritas-atau-separuh: separuh repetisi terflag, atau
        # terflag+terlewati mencapai separuh repetisi diminta,
        # bukan desain decision-grade walau denominator
        # terestimasi tampak mayoritas OK.
        status = "INSUFFICIENT_DATA"
        status_reason = (
            f"{reps_insufficient} dari {denom} repetisi "
            f"terestimasi berstatus INSUFFICIENT_DATA di "
            f"estimator ({skipped} terlewati dari {reps} "
            "diminta; pi desain minimum "
            f"{min(pi_d, pi_c):g} vs lantai {PI_DECISION_FLOOR:g} "
            "dan/atau ESS < "
            f"{ESS_DECISION_MIN:g}); metrik tetap dilaporkan "
            "tetapi desain ini bukan decision-grade -- naikkan "
            "pi stratum kecil ke >= 0,10")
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
    # Identifikasi DS: walau titik inisialisasi 0,8 memulihkan
    # parameter, kontinum setara-loglik wajib dilaporkan --
    # rentang prevalensi lebar + kode DS_NOT_IDENTIFIED.
    check("DS rentang setara-loglik dilaporkan + diperingatkan",
          "DS_NOT_IDENTIFIED" in ds["warning_codes"]
          and ds["identifiability"]
          ["prevalence_range_near_max_loglik"][1]
          - ds["identifiability"]
          ["prevalence_range_near_max_loglik"][0] > 0.05, ds)
    # Titik tak teridentifikasi: status bukan OK + titik ditandai.
    check("DS tak teridentifikasi status NOT_IDENTIFIED + titik ditandai",
          ds["status"] == "NOT_IDENTIFIED"
          and ds["point_estimate_flagged"] is True
          and ds["point_estimate_reliable"] is False, ds)
    # Invarian skala bobot: loglik/rentang/kode/status sama pada
    # bobot x0,01/x1/x100 (titik di kontinum setara memang
    # arbitrer dan ditandai; yang invarian adalah diagnostiknya).
    _w_ds = [2.0 if _a != _b else 10.0
             for _a, _b in zip(labels_a, labels_b)]
    _scaled = [dawid_skene(labels_a, labels_b,
                           weights=[x * _s for x in _w_ds],
                           oversampled=True)
               for _s in (0.01, 1.0, 100.0)]
    check("DS toleransi loglik invarian skala bobot",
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
    # Non-konvergensi berkode + status bukan OK.
    _nc = dawid_skene([0, 1, 1, 0] * 25, [0, 1, 0, 0] * 25,
                      max_iter=1)
    check("DS non-konvergensi berkode + status bukan OK",
          _nc["converged"] is False
          and "DS_NOT_CONVERGED" in _nc["warning_codes"]
          and _nc["status"] != "OK", _nc)
    # B1 ronde3: tol besar lolos dulu (tol=0,9 status OK
    # converged 1 iterasi, titik nyaris inisialisasi). Kini
    # tol > 1e-6 ditolak InputError; tol tepat kap diterima.
    def _tol_ditolak(_tol):
        try:
            dawid_skene(labels_a, labels_b, tol=_tol)
        except InputError:
            return True
        return False
    check("DS tol besar 0,05/0,9 ditolak, kap 1e-6 diterima",
          _tol_ditolak(0.05) and _tol_ditolak(0.9)
          and _tol_ditolak(2e-6)
          and not _tol_ditolak(1e-6))
    # Label-switching senyap lama: penilai sejati sens=spec=0,30
    # (pola eksak prevalensi 0,30) -- EM tunggal melaporkan
    # prevalensi ~0,62 sens ~0,72 tanpa peringatan. Kini wajib
    # ada kode identifikasi/label-switch.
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
    check("DS label-switching tidak senyap",
          "DS_NOT_IDENTIFIED" in _flip["warning_codes"]
          and "DS_LABEL_SWITCH_EQUIVALENT"
          in _flip["warning_codes"], _flip)
    # Oversample discordant: tanpa bobot = status insufficient
    # + kode; dengan bobot 1/pi prevalensi kembali dekat DS
    # populasi penuh (pola eksak, pi_d=0,5/pi_c=0,1).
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
    check("DS oversample tanpa bobot insufficient + kode",
          _raw["status"] == "INSUFFICIENT_DATA"
          and "OVERSAMPLE_UNWEIGHTED" in _raw["warning_codes"],
          _raw)
    check("DS berbobot 1/pi pulih dekat populasi penuh",
          abs(_wtd["prevalence_latent"]
              - _full["prevalence_latent"]) < 0.02
          and abs(_raw["prevalence_latent"]
                  - _full["prevalence_latent"]) > 0.05,
          (_wtd["prevalence_latent"], _raw["prevalence_latent"],
           _full["prevalence_latent"]))
    # B2: bobot konstan pada oversample tidak mengoreksi apa
    # pun -- ditolak terstruktur, bukan lolos OK.
    _const_w = dawid_skene(_s_A, _s_B,
                           weights=[2.0] * len(_s_A),
                           oversampled=True)
    check("DS oversample bobot konstan ditolak terstruktur",
          _const_w["status"] == "INSUFFICIENT_DATA"
          and "OVERSAMPLE_CONSTANT_WEIGHTS"
          in _const_w["warning_codes"]
          and _const_w["sampling"]["constant_weights"] is True,
          _const_w)
    # Bobot nyaris konstan rasio 1,05 pada oversample:
    # peringatan berkode saja, BUKAN penolakan konstan --
    # bobot sah oversample ringan bisa bervariasi sekecil itu.
    _near_w = dawid_skene(
        _s_A, _s_B,
        weights=[1.0 if i % 2 == 0 else 1.05
                 for i in range(len(_s_A))],
        oversampled=True)
    check("DS bobot nyaris konstan 1,05 diperingatkan saja",
          "OVERSAMPLE_WEIGHTS_NEAR_CONSTANT"
          in _near_w["warning_codes"]
          and "OVERSAMPLE_CONSTANT_WEIGHTS"
          not in _near_w["warning_codes"]
          and _near_w["sampling"]["near_constant_weights"] is True
          and abs(_near_w["sampling"]["weight_ratio_max_min"]
                  - 1.05) < 1e-12, _near_w)
    # Degenerat: semua nol tidak crash, ada peringatan; kode
    # per-penilai tidak terduplikasi di daftar kode.
    deg = dawid_skene([0] * 50, [0] * 50)
    check("DS degenerat aman + peringatan",
          bool(deg["warnings"])
          and math.isfinite(deg["prevalence_latent"]), deg)
    check("DS warning_codes terdedup",
          len(deg["warning_codes"])
          == len(set(deg["warning_codes"]))
          and deg["warning_codes"].count("RATER_BELOW_CHANCE")
          == 1, deg["warning_codes"])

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

    # Regresi coverage: nol positif tersampling -> human-only
    # SE desain 0, CI lama [0,0] palsu; union Wilson ESS wajib
    # upper > 0. Dan kritis PPI Satterthwaite > z normal saat
    # varians didominasi sedikit item.
    _zero = ppi_estimate(
        [{"y": 0, "f": 0.1, "pi": 0.5}] * 5
        + [{"y": 0, "f": 0.0, "pi": 0.1}] * 5,
        f_population_mean=0.05, population_n=1000)
    check("human-only nol positif: CI bukan [0,0] palsu",
          _zero["se_human_only"] == 0.0
          and _zero["ci95_human_only"][1] > 0.05, _zero)
    _dom = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": 0.5},
         {"y": 0, "f": 0.0, "pi": 0.5},
         {"y": 0, "f": 0.0, "pi": 0.5},
         {"y": 0, "f": 0.0, "pi": 0.5}],
        f_population_mean=0.1, population_n=100)
    check("kritis Satterthwaite > z saat df kecil",
          _dom["ci95_df_ppi"] is not None
          and _dom["ci95_crit_ppi"] > Z95, _dom)

    # Lantai decision-grade: pi minimum 0,01 -> status
    # INSUFFICIENT_DATA + kode + CI PPI minimal selebar Wilson
    # ESS; rezim sehat pi>=0,10 & ESS>=30 status OK tanpa kode
    # lantai (kontrol sehat tidak dilemahkan/diubah).
    _floor = ppi_estimate(
        [{"y": 1, "f": 0.9, "pi": 0.5}] * 20
        + [{"y": 0, "f": 0.1, "pi": 0.5}] * 20
        + [{"y": 0, "f": 0.1, "pi": 0.01}] * 2,
        f_population_mean=0.3, population_n=2000,
        design_pi_min=0.01)
    _fwl, _fwh = _wilson_ci(_floor["theta_ppi"],
                            _floor["ess_labeled"])
    check("pi<0,10 status insufficient + kode + union Wilson ESS",
          _floor["status"] == "INSUFFICIENT_DATA"
          and "PI_BELOW_DECISION_FLOOR" in _floor["warning_codes"]
          and _floor["ci95_ppi"][0] <= _fwl + 1e-12
          and _floor["ci95_ppi"][1] >= _fwh - 1e-12, _floor)
    # Fixture sehat konsisten desain: sum(1/pi)=30*2+70*10=760
    # = population_n, n=100 >= 760*0,10.
    _healthy = ppi_estimate(
        [{"y": 1, "f": 0.9, "pi": 0.5}] * 30
        + [{"y": 0, "f": 0.1, "pi": 0.1}] * 70,
        f_population_mean=0.3, population_n=760,
        design_pi_min=0.1)
    check("rezim sehat pi>=0,10 ESS>=30 terdeklarasi status OK",
          _healthy["status"] == "OK"
          and "PI_BELOW_DECISION_FLOOR"
          not in _healthy["warning_codes"]
          and "ESS_SMALL" not in _healthy["warning_codes"]
          and "DESIGN_PI_MIN_UNDECLARED"
          not in _healthy["warning_codes"]
          and _healthy["design_consistency"]["consistent"]
          is True,
          _healthy)
    # B3: konstruksi sehat yang sama TANPA deklarasi
    # design_pi_min tidak boleh senyap OK -- lantai hanya
    # memeriksa pi teramati.
    _undeclared = ppi_estimate(
        [{"y": 1, "f": 0.9, "pi": 0.5}] * 30
        + [{"y": 0, "f": 0.1, "pi": 0.1}] * 70,
        f_population_mean=0.3, population_n=760)
    check("tanpa design_pi_min insufficient + kode (B3)",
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
    check("design_pi_min tak konsisten insufficient + kode",
          _inconsistent["status"] == "INSUFFICIENT_DATA"
          and "DESIGN_PI_MIN_INCONSISTENT"
          in _inconsistent["warning_codes"], _inconsistent)
    # B1 pemecah 1: 30 item y=f pi=0,10 ESS=30 dulu CI
    # [0,5,0,5] status OK. Kini SE plug-in 0 -> insufficient,
    # lantai SE > 0, CI minimal selebar Wilson ESS.
    _b1 = ppi_estimate(
        [{"y": 1, "f": 1.0, "pi": 0.10}] * 15
        + [{"y": 0, "f": 0.0, "pi": 0.10}] * 15,
        f_population_mean=0.5, design_pi_min=0.10)
    _b1_wl, _b1_wh = _wilson_ci(0.5, 30.0)
    check("B1 SE=0 rezim sehat bukan OK + union Wilson ESS",
          _b1["status"] == "INSUFFICIENT_DATA"
          and _b1["se_ppi_plugin"] == 0.0
          and _b1["se_ppi_floor"] > 0.0
          and "SE_ZERO_DEGENERATE" in _b1["warning_codes"]
          and _b1["ci95_ppi"][0] <= _b1_wl + 1e-12
          and _b1["ci95_ppi"][1] >= _b1_wh - 1e-12, _b1)
    # B1 pemecah 2: 80 item y=1 f=0 pi=0,10 N=200 theta=4 dulu
    # CI terklamp [1,1] status OK.
    _b1b = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": 0.10}] * 80,
        f_population_mean=0.0, population_n=200,
        design_pi_min=0.10)
    check("B1 theta=4 di luar [0,1] bukan OK + CI bukan [1,1]",
          _b1b["status"] == "INSUFFICIENT_DATA"
          and abs(_b1b["theta_ppi"] - 4.0) < 1e-12
          and "THETA_OUTSIDE_UNIT_INTERVAL"
          in _b1b["warning_codes"]
          and _b1b["ci95_ppi"][0] < 1.0, _b1b)
    # Lantai SE juga mengikat residual nyaris-nol (bukan hanya
    # tepat nol): 29 residual nol + 1 residual 0,001 tidak
    # boleh CI nyaris lebar-nol.
    _near_zero = ppi_estimate(
        [{"y": 1, "f": 1.0, "pi": 0.10}] * 15
        + [{"y": 0, "f": 0.0, "pi": 0.10}] * 14
        + [{"y": 1, "f": 0.999, "pi": 0.10}],
        f_population_mean=0.5, design_pi_min=0.10)
    check("lantai SE residual nyaris-nol melebarkan CI",
          _near_zero["se_ppi_floor"] > _near_zero["se_ppi_plugin"]
          and _near_zero["ci95_ppi"][1]
          - _near_zero["ci95_ppi"][0] > 0.05, _near_zero)
    # Stratum pi kecil nol tersampling: tidak terlihat dari
    # labeled, design_pi_min yang menangkapnya.
    _unsampled = ppi_estimate(
        [{"y": 1, "f": 1.0, "pi": 0.5}] * 50
        + [{"y": 0, "f": 0.0, "pi": 0.5}] * 50,
        f_population_mean=0.3, population_n=2000,
        design_pi_min=0.01)
    check("design_pi_min<0,10 insufficient walau tak tersampling",
          _unsampled["status"] == "INSUFFICIENT_DATA"
          and _unsampled["min_pi_labeled"] == 0.01, _unsampled)
    _ess_small = ppi_estimate(
        [{"y": 1, "f": 0.9, "pi": 0.5}] * 5
        + [{"y": 0, "f": 0.1, "pi": 0.5}] * 5,
        f_population_mean=0.3, population_n=20,
        design_pi_min=0.5)
    check("ESS<30 status insufficient + kode ESS_SMALL",
          _ess_small["status"] == "INSUFFICIENT_DATA"
          and "ESS_SMALL" in _ess_small["warning_codes"],
          _ess_small)
    # B1 ronde2: 30 item pi=0,10, N=100000, design 0,10 dulu
    # OK ber-CI lebar ~0,001 padahal ekspektasi n >= 10000 dan
    # sum(1/pi)=300 bukan ~100000. Kini insufficient berkode
    # konsistensi + union Wilson ESS.
    _pop_bad = ppi_estimate(
        [{"y": i % 2, "f": 0.5, "pi": 0.10} for i in range(30)],
        f_population_mean=0.5, population_n=100000,
        design_pi_min=0.10)
    check("B1 population_n tak konsisten pi/n insufficient",
          _pop_bad["status"] == "INSUFFICIENT_DATA"
          and "N_LABELED_BELOW_DESIGN_EXPECTATION"
          in _pop_bad["warning_codes"]
          and "SUM_INV_PI_INCONSISTENT_WITH_POPULATION_N"
          in _pop_bad["warning_codes"]
          and _pop_bad["design_consistency"]["consistent"]
          is False
          and _pop_bad["ci95_ppi"][1] - _pop_bad["ci95_ppi"][0]
          > 0.3, _pop_bad)
    # sum(1/pi) saja tak konsisten (n tepat di ekspektasi
    # minimum): 90 item pi=1 + 10 item pi=0,10, n=100 =
    # 1000*0,10, tetapi sum(1/pi)=190 jauh dari N=1000.
    _w_bad = ppi_estimate(
        [{"y": i % 2, "f": 0.5, "pi": 1.0} for i in range(90)]
        + [{"y": i % 2, "f": 0.5, "pi": 0.10}
           for i in range(10)],
        f_population_mean=0.5, population_n=1000,
        design_pi_min=0.10)
    check("sum(1/pi) jauh dari N insufficient berkode",
          _w_bad["status"] == "INSUFFICIENT_DATA"
          and "SUM_INV_PI_INCONSISTENT_WITH_POPULATION_N"
          in _w_bad["warning_codes"]
          and "N_LABELED_BELOW_DESIGN_EXPECTATION"
          not in _w_bad["warning_codes"], _w_bad)
    # df Satterthwaite < 5 (satu residual mendominasi, desain
    # konsisten sum(1/pi)=208=N, ESS~87): status bukan OK.
    _df_bad = ppi_estimate(
        [{"y": 1, "f": 0.0, "pi": 0.1}]
        + [{"y": 0, "f": 0.0, "pi": 0.5}] * 99,
        f_population_mean=0.0, population_n=208,
        design_pi_min=0.1)
    check("df Satterthwaite<5 status insufficient berkode",
          _df_bad["status"] == "INSUFFICIENT_DATA"
          and _df_bad["ci95_df_ppi"] < 5.0
          and "SATTERTHWAITE_DF_BELOW_5"
          in _df_bad["warning_codes"]
          and _df_bad["design_consistency"]["consistent"]
          is True, _df_bad)

    # Caveat konsistensi: lolos bukan bukti pi/N benar --
    # rasio menengah dapat lolos batas ekor (field + caveat).
    check("caveat konsistensi rasio menengah dinyatakan",
          "rasio menengah" in _healthy["design_consistency"]
          ["interpretation"]
          and "rasio menengah" in _healthy["caveat"], _healthy)
    # B2 ronde3: f_unlabeled kecil identik dulu var_f=0 hilang
    # dari SE/df -> CI sempit status OK (n_f=2/5/30 sama).
    # Kini lantai varians f momen-kedua + df_f dihitung +
    # insufficient berkode, CI lebar.
    _lab_f = [{"y": i % 2, "f": 0.5, "pi": 0.5}
              for i in range(100)]
    _f_small_id = ppi_estimate(_lab_f, f_unlabeled=[0.5, 0.5],
                               design_pi_min=0.5)
    check("B2 f_unlabeled kecil identik insufficient + lantai/df f",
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
    # var_f=0 pada n_f besar pun bukan bukti mean(f) pasti:
    # insufficient berkode zero-variance (bukan small), lantai
    # > 0, df_f=99 tetap masuk df PPI.
    _f_zero_big = ppi_estimate(_lab_f, f_unlabeled=[0.5] * 100,
                               design_pi_min=0.5)
    check("f_unlabeled identik n_f=100 insufficient var_f=0",
          _f_zero_big["status"] == "INSUFFICIENT_DATA"
          and "F_UNLABELED_ZERO_VARIANCE"
          in _f_zero_big["warning_codes"]
          and "F_UNLABELED_SMALL"
          not in _f_zero_big["warning_codes"]
          and _f_zero_big["f_var_mean_floor"] > 0.0
          and _f_zero_big["f_df"] == 99
          and _f_zero_big["ci95_df_ppi"] is not None,
          _f_zero_big)
    # n_f kecil bervariasi (var_f > 0) juga bukan
    # decision-grade.
    _f_small_var = ppi_estimate(
        _lab_f, f_unlabeled=[0.2, 0.8] * 5, design_pi_min=0.5)
    check("f_unlabeled n_f=10 bervariasi insufficient small",
          _f_small_var["status"] == "INSUFFICIENT_DATA"
          and "F_UNLABELED_SMALL" in _f_small_var["warning_codes"]
          and "F_UNLABELED_ZERO_VARIANCE"
          not in _f_small_var["warning_codes"]
          and _f_small_var["f_var_mean_floor"]
          >= _f_small_var["f_var_mean_plugin"], _f_small_var)
    # Kontrol sehat f_unlabeled besar bervariasi: status OK
    # tidak dilemahkan, lantai varians f >= plug-in, df f
    # terhitung.
    _f_healthy = ppi_estimate(
        [{"y": 1, "f": 0.9, "pi": 0.5}] * 30
        + [{"y": 0, "f": 0.1, "pi": 0.1}] * 70,
        f_unlabeled=[0.2, 0.4, 0.6, 0.8] * 50,
        population_n=760, design_pi_min=0.1)
    check("f_unlabeled sehat n_f=200 bervariasi status OK",
          _f_healthy["status"] == "OK"
          and _f_healthy["f_unlabeled_n"] == 200
          and _f_healthy["f_var_mean_floor"]
          > _f_healthy["f_var_mean_plugin"] > 0.0
          and _f_healthy["f_df"] == 199
          and _f_healthy["ci95_df_ppi"] is not None
          and _f_healthy["se_ppi"]
          >= _f_healthy["se_ppi_plugin"], _f_healthy)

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
    # Desain pi_c di bawah lantai: status simulasi insufficient
    # (metrik tetap dilaporkan), bukan OK yang tampak sehat.
    _pic = simulate({"pi_concordant": 0.01, "reps": 50,
                     "seed": 20261213})
    check("sim pi_c<0,10 status insufficient + fraksi terhitung",
          _pic["status"] == "INSUFFICIENT_DATA"
          and _pic["frac_reps_insufficient_data"] == 1.0, _pic)
    # Separuh repetisi terflag (ESS/df di batas; fixture lama
    # pop50/pi0,6 kini 10/10 terflag sejak df<5 berstatus
    # insufficient) bukan OK: mayoritas-atau-separuh
    # insufficient = bukan decision-grade.
    _half = simulate({"population_n": 80, "pi_discordant": 0.5,
                      "pi_concordant": 0.5, "reps": 10, "seed": 11})
    check("sim separuh repetisi insufficient status insufficient",
          _half["reps_evaluated"] == 10
          and _half["reps_insufficient_data"] == 5
          and _half["status"] == "INSUFFICIENT_DATA", _half)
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
                if k not in ("labels_a", "labels_b", "max_iter",
                             "weights", "oversampled"):
                    raise InputError(f"kunci tak dikenal {k!r}")
            result = dawid_skene(payload.get("labels_a"),
                                 payload.get("labels_b"),
                                 payload.get("max_iter", 500),
                                 weights=payload.get("weights"),
                                 oversampled=payload.get(
                                     "oversampled", False))
        else:
            if not _is(payload, dict):
                raise InputError("input harus objek JSON")
            for k in payload:
                if k not in ("labeled", "f_population_mean",
                             "f_unlabeled", "population_n",
                             "design_pi_min"):
                    raise InputError(f"kunci tak dikenal {k!r}")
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
        print(f"error: tidak bisa membaca input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2,
                     allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
