#!/usr/bin/env python3
"""Estimator blind-spot dua pass (capture-recapture), stdlib saja.

Dua pass peninjauan independen-secara-desain atas populasi cacat yang
sama menghasilkan tabel 2x2 teramati:

    n11 = ditemukan kedua pass    n10 = hanya pass A
    n01 = hanya pass B            n00 = ditemukan keduanya TIDAK
                                        (tidak teramati; yang diestimasi)

Modul ini menghitung, dari hitungan itu saja:

- Lincoln-Petersen  N = (n11+n10)(n11+n01)/n11  (tak terdefinisi bila
  n11 = 0; dilaporkan null, bukan angka karangan).
- Chapman (koreksi bias sampel kecil)
  N = ((n11+n10+1)(n11+n01+1)/(n11+1)) - 1.
- Chao dua-pass (bias-corrected), batas bawah EKSPETASI:
  D + f1(f1-1)/(4(f2+1)), D = n11+n10+n01, f1 = n10+n01
  (terlihat tepat sekali), f2 = n11 (terlihat dua kali). Bentuk
  tak terkoreksinya f1^2/(4 f2) adalah plug-in dari
  Cauchy-Schwarz E[n00] >= (E[f1]/2)^2/E[f2] (f1/f2 teramati
  menggantikan E[f1]/E[f2]). Faktor 4 itu HANYA sah bila tiap
  item i punya peluang tangkap p_i yang SAMA di kedua pass
  (heterogenitas antar-item boleh, beda antar-pass tidak):
  hanya di bawah asumsi itu E[n10] = E[n01] dan ketaksamaan di
  atas berlaku. Bila p_i beda antar-pass batasnya runtuh --
  mis. homogen p_A=0,9, p_B=0,1 memberi Chao ~2,76 x N sejati,
  bukan batas bawah sama sekali; singleton yang sangat
  asimetris (n10 vs n01) atau Chao yang jauh melampaui estimasi
  titik karena itu wajib tinjauan (lihat bendera di bawah).
  Faktor 2 (Chao1 Poisson/banyak-sampel) dua kali terlalu besar
  di sini dan pada rho=0 melampaui N sejati pada ~99% ulangan.
  Ini batas dalam ekspektasi, BUKAN batas keras per sampel:
  pada rho=0 noise sampling tetap menaruhnya di atas N pada
  ~47-54% ulangan.
- Koreksi dependensi dual-system dari bank canary yang n00-nya
  DIKETAHUI (canary yang ditanam dan tidak ditemukan terhitung):
  psi = odds ratio canary = (c11*c00)/(c10*c01), lalu
  n00_corr = psi * n10 * n01 / max(1, n11).
  psi = 1 berarti independensi (setara Lincoln-Petersen);
  psi > 1 berarti kedua pass cenderung menemukan/melewatkan item
  yang sama (korelasi positif), sehingga LP meremehkan N.
- SE(log psi) delta-method sqrt(1/c11+1/c10+1/c01+1/c00)
  (sel tersmoothing Haldane-Anscombe bila ada sel nol, sama
  seperti psi-nya) dan CI95 psi = exp(log psi +- 1,96 SE)
  DILAPORKAN di output, bukan gerbang tinjauan: simulasi
  kalibrasi menunjukkan flag SE>0,30 membuat review ~100% di
  hampir semua rezim tanpa mengurangi bahaya mismatch canary
  (SE median mismatch justru kecil, 0,283). Ketidakpastian psi
  yang besar tetap terlihat pembaca lewat SE/CI ini dan lewat
  lebar CI bootstrap N.
- Yule Q dari tabel canary, Q = (psi-1)/(psi+1) di [-1, 1].
  Q > 0.6 ditandai `decorrelation_insufficient`: kedua pass terlalu
  berkorelasi untuk dipercaya sebagai dua sumber independen;
  koreksi psi tetap dilaporkan tetapi wajib tinjauan manusia.
  Q < -0.6 ditandai `negative_dependence_extreme`: dependensi
  negatif ekstrem (psi << 1) mengecilkan n00_corr nyaris ke nol
  dan sama tidak masuk akalnya sebagai dasar keputusan tanpa
  manusia (mis. canary tidak mewakili populasi, atau kedua pass
  saling menghindari item yang sama secara artifisial).
- CI bootstrap deterministik (seed tetap bawaan) untuk N_corr
  (atau N Chapman bila canary tidak diberikan): resampling
  multinomial EMPAT sel populasi (n11, n10, n01, dan n00
  terestimasi dari estimator titik; total resampling =
  round(estimasi titik)) TERSMOOTHING Jeffreys (+0.5 pseudocount
  per sel dalam peluang resampling) dan, bila ada, atas tabel
  canary penuh termasuk c00. Resampling hanya 3 sel teramati
  (total tetap D) mengecilkan varians dan CI nominal 95%
  undercover sistematis (80-92% pada simulasi kalibrasi);
  sel keempat mengembalikan varians n00 yang memang tidak
  teramati. Batas bawah diklamp ke D teramati (N sejati tidak
  pernah di bawah yang sudah terlihat; klamp ini tidak bisa
  menghilangkan coverage). Smoothing wajib: tanpa itu sel
  singleton nol (n10=0 dan/atau n01=0) tidak pernah muncul di
  resample, estimator konstan, dan CI degenerat [N, N] yang
  mengklaim kepastian palsu (mis. overlap sempurna n11=100,
  n10=n01=0 dulu memberi CI [100, 100]). Smoothing TIDAK
  menjamin lebar positif pada semua kasus ekstrem (mis.
  n11=1, n10=n01=0 tetap bisa degenerat); bendera ci_degenerat
  tetap jaring pengamannya. Untuk total besar (> 5000)
  penarikan binomial memakai aproksimasi normal yang dibulatkan
  dan diklamp; itu aproksimasi bootstrap, dinyatakan di output.
- Bendera tinjauan manusia (heuristik internal, BUKAN standar):
  Q > 0.6, Q < -0.6, total canary < 30 (psi/Q dari bank sekecil
  itu terlalu berisik untuk dipercaya, betapa pun tenangnya
  estimasi titik), n11 < 10, singleton nol (n10=0 atau n01=0:
  estimasi titik n00=0 adalah batas, bukan bukti tidak ada yang
  terlewat; fraksi terlewat titik dilaporkan null di sana,
  bukan 0,0 yang menyesatkan, dan fraksi CI-upper null bila
  CI degenerat), fraksi terlewat terestimasi > 0.10, fraksi
  terlewat
  tersirat batas atas CI (upper-D)/upper > 0.10 (titik yang
  tenang tidak boleh menutupi ekor atas yang lebar -- mis.
  n11=1000, n10=n01=224, canary 1/1/1/1: titik terlewat 0,033
  tetapi CI-upper menyiratkan ~0,44), lebar CI relatif
  (upper-lower)/titik > 1.0, CI degenerat (lebar nol), psi
  tidak tersedia, singleton asimetris (rasio
  max(n10,n01)/min(n10,n01) >= 2 -- singleton nol satu sisi
  rasionya tak hingga, dilaporkan ratio=null -- dan
  |n10-n01|/sqrt(f1) >= 2; di bawah p_i sama kedua pass
  E[n10]=E[n01], jadi asimetri sebesar itu meragukan asumsi
  Chao faktor 4. Ambang lama >=3/>=3 terlalu tumpul di
  asimetri sedang -- simulasi kalibrasi (populasi N=200,
  20000 ulangan/rezim, seed per rezim
  Random(20261213 ^ crc32("probe-asym-<rezim>"))): deteksi
  p_A=0,7/p_B=0,45 naik 43,1% -> 95,6% dan p_A=0,7/p_B=0,5
  naik 14,6% -> 78,2%. Flag palsu <= 1,34% HANYA pada rezim
  yang disimulasikan itu (homogen p=0,5: 0,11%; homogen
  p=0,8: 0,97%; kopula rho=0,6, p=0,5: 1,34%; semuanya
  N=200) -- bukan batas universal: bersyarat pada f1 kecil,
  laju flag palsu eksak Binomial(f1, 0,5) jauh lebih tinggi
  dan tak monoton karena diskret (f1=36: 6,52%; f1=4: 12,5%
  dari singleton nol 4/0). Flag ini gerbang tinjauan, bukan
  vonis, jadi biaya flag palsu f1 kecil adalah tinjauan
  ekstra), atau Chao
  melampaui estimasi titik secara material (> 1,05 x titik;
  lampauan epsilon memang diharapkan dari noise karena di
  bawah homogenitas Chao ~ LP ~ titik, jadi hanya lampauan
  material yang ditandai sebagai inkonsistensi).

Kejujuran batas (detail references/capture-recapture.md): semua
estimator mengasumsikan populasi tertutup, peluang tangkap yang
cukup homogen di dalam pass, dan -- untuk koreksi psi -- bahwa odds
ratio dependensi pada canary sama dengan pada populasi nyata.
Asumsi terakhir tidak bisa diverifikasi dari data teramati; canary
yang lebih mudah/sulit atau berkorelasi beda membuat koreksi salah
arah. Chao adalah batas bawah ekspektasi dua-pass HANYA di
bawah p_i yang sama di kedua pass (lihat bullet Chao), bukan
batas keras per sampel dan bukan estimasi titik. Angka di sini
adalah alat triase blind-spot, bukan bukti jumlah cacat sebenarnya.

Penggunaan:
  python3 capture_recapture.py estimate --input counts.json
  python3 capture_recapture.py --self-test

Input JSON: {"n11": int, "n10": int, "n01": int,
             "canary": {"c11":..,"c10":..,"c01":..,"c00":..} (opsional),
             "bootstrap_reps": int (opsional, 100..20000),
             "seed": int (opsional)}
Input rusak = exit 2 pesan bersih tanpa traceback. Keputusan
tinjauan manusia BUKAN error: exit tetap 0.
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
# Asimetri singleton: di bawah p_i sama kedua pass, bersyarat
# pada f1, n10 ~ Binomial(f1, 0.5), jadi |n10-n01|/sqrt(f1)
# adalah z aproksimasi normalnya. Rasio >= 2 + z >= 2 =
# asimetri material DAN bukan noise sampel kecil (heuristik
# terkalibrasi simulasi: deteksi asimetri sedang 78-96% vs
# 15-43% pada ambang lama >=3/>=3; flag palsu <= 1,34% hanya
# rezim simulasi N=200 di docstring -- f1 kecil bisa 6,52%+).
MAX_SINGLETON_ASYMMETRY_RATIO = 2.0
MIN_SINGLETON_ASYMMETRY_Z = 2.0
Z95 = 1.959963984540054
# Chao > titik sebesar epsilon adalah noise biasa (Chao ~ LP
# di bawah homogenitas); hanya lampauan material > 5% yang
# menandai inkonsistensi asumsi p_i sama / psi (heuristik).
MAX_CHAO_TO_POINT_RATIO = 1.05
BOOTSTRAP_SMOOTHING_ALPHA = 0.5  # Jeffreys, per sel resampling
# Pelebaran log CI bootstrap: persentil BC mentah undercover
# pada grid lebar (coverage 0,87-0,997 atas 24 skenario canary
# N=50/200/1000, p/rho bervariasi, 300 ulangan, bootstrap 300;
# miss dominan sisi bawah). Jarak log dari titik ke tiap batas
# dikali 1,3: subset 8 skenario terburuk/sehat (250 ulangan,
# bootstrap 500) coverage 0,956-0,992, lebar relatif naik
# ~35-50% -- konservatif disengaja, dan lebar ekstra memicu
# bendera tinjauan lebar-relatif lebih sering (arah aman).
BOOTSTRAP_LOG_WIDEN = 1.3


class InputError(ValueError):
    pass


def _is(v, cls):
    # Cek type() persis: subclass dengan dunder meledak tidak crash
    # di titik validasi dan tidak lolos sebagai nilai polos.
    return type(v) is cls


def _count(v, name):
    if not _is(v, int):  # bool adalah subclass int: type() menolaknya
        raise InputError(f"{name} harus int, bukan {type(v).__name__}")
    if v < 0 or v > MAX_COUNT:
        raise InputError(f"{name} di luar rentang 0..{MAX_COUNT}: {v}")
    return v


def _check_keys(obj, allowed, required, where):
    if not _is(obj, dict):
        raise InputError(f"{where} harus objek JSON")
    for k in obj:
        if not _is(k, str):
            raise InputError(f"{where}: kunci non-string")
        if k not in allowed:
            raise InputError(f"{where}: kunci tak dikenal {k!r}")
    for k in required:
        if k not in obj:
            raise InputError(f"{where}: kunci wajib hilang {k!r}")


def lincoln_petersen(n11, n10, n01):
    if n11 == 0:
        return None
    return (n11 + n10) * (n11 + n01) / n11


def chapman(n11, n10, n01):
    return ((n11 + n10 + 1) * (n11 + n01 + 1) / (n11 + 1)) - 1.0


def chao_lower_bound(n11, n10, n01):
    """Batas bawah ekspektasi Chao untuk DUA pass Bernoulli.

    ASUMSI WAJIB: tiap item i punya peluang tangkap p_i yang
    SAMA di kedua pass (heterogenitas antar-item boleh; beda
    peluang antar-pass tidak). Hanya di bawah asumsi itu
    E[f1] = sum 2 p_i(1-p_i), E[f2] = sum p_i^2,
    E[n00] = sum (1-p_i)^2, dan Cauchy-Schwarz memberi
    E[n00] >= (E[f1]/2)^2/E[f2]. Bentuk tak terkoreksi
    f1^2/(4*f2) adalah plug-in f1/f2 teramati untuk
    E[f1]/E[f2]; versi bias-corrected di bawah hingga juga
    pada f2=0. Bila p_i beda antar-pass ketaksamaan runtuh:
    homogen p_A=0,9, p_B=0,1 memberi Chao ~2,76 x N sejati
    (bukan batas bawah), dan E[n10] != E[n01] -- asimetri
    singleton ekstrem / Chao jauh di atas titik karena itu
    ditandai wajib tinjauan di estimate(). Faktor penyebut 4,
    bukan 2: faktor 2 adalah Chao1 model Poisson/banyak-sampel
    dan pada rho=0 bias +25% (melampaui N pada ~99% ulangan).
    Batas dalam ekspektasi, bukan jaminan per sampel.
    """
    d = n11 + n10 + n01
    f1 = n10 + n01
    f2 = n11
    return d + f1 * (f1 - 1) / (4.0 * (f2 + 1))


def _log_cell(count, smoothed):
    """log(sel tersmoothing) tanpa float(count) yang bisa overflow.

    math.log menerima int raksasa; koreksi +0,5 ditulis
    log(c) + log1p(0,5/c) (c > 0) supaya sel 10^200 pun aman.
    """
    if not smoothed:
        return math.log(count)
    if count == 0:
        return math.log(0.5)
    return math.log(count) + math.log1p(0.5 / count) \
        if count < 10 ** 15 else math.log(count)


def _recip_cell(count, smoothed):
    """1/(sel tersmoothing), aman untuk int raksasa (hasil -> 0)."""
    if count == 0:
        return 2.0  # hanya dipanggil tersmoothing bila ada sel nol
    if count > 10 ** 15:
        return 0.0  # di bawah 1e-15, tak mengubah SE pada presisi float
    return 1.0 / (count + (0.5 if smoothed else 0.0))


def canary_psi_q(c11, c10, c01, c00):
    """(psi, yule_q, smoothed). Sel nol -> Haldane-Anscombe +0.5.

    Dihitung di skala log: perkalian langsung (a*d)/(b*c)
    overflow/underflow ke inf/0 dan Q jadi nan pada tabel canary
    ekstrem (mis. c11=c00=10^154, c10=c01=1 memberi psi ~10^308
    yang CI-nya overflow di exp; c11=c00=1, c10=c01=10^200
    memberi psi underflow 0,0 dan log(psi) crash). Q =
    tanh(log psi / 2) selalu hingga di [-1, 1]; psi sendiri
    inf/0,0 hanya bila nilai sejatinya di luar rentang float --
    pemanggil wajib meng-guard psi finite > 0 sebelum memakai
    log/exp-nya (lihat _psi_se_ci dan estimate()).
    """
    smoothed = 0 in (c11, c10, c01, c00)
    if max(c11, c10, c01, c00) <= MAX_COUNT:
        # Jalur biasa: rumus langsung persis seperti sebelumnya
        # (produk <= 1e14, tak ada overflow/underflow).
        a, b, c, d = (float(c11), float(c10), float(c01),
                      float(c00))
        if smoothed:
            a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
        return (a * d) / (b * c), (a * d - b * c) / (a * d + b * c), \
            smoothed
    log_psi = (_log_cell(c11, smoothed) + _log_cell(c00, smoothed)
               - _log_cell(c10, smoothed) - _log_cell(c01, smoothed))
    if log_psi > 709.78:  # log(float maks) ~ 709,7827
        psi = float("inf")
    elif log_psi < -745.0:
        psi = 0.0
    else:
        psi = math.exp(log_psi)
    q = math.tanh(log_psi / 2.0)
    return psi, q, smoothed


def _psi_se_ci(psi, cells, smoothed):
    """(se_log_psi, ci95|None) delta-method, tanpa crash ekstrem.

    CI None (bukan angka terklamp karangan) bila psi tidak
    finite > 0 atau salah satu batas exp(log psi +- 1,96 SE)
    di luar rentang float: batas yang tak terwakili tidak boleh
    ditampilkan sebagai angka hingga palsu. SE tetap dilaporkan
    bila hingga. `cells` = (c11, c10, c01, c00) mentah.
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
    # Aproksimasi normal untuk total besar (dinyatakan di output).
    x = rng.gauss(n * p, math.sqrt(n * p * (1.0 - p)))
    return max(0, min(n, int(round(x))))


def _multinomial(rng, counts, alpha=BOOTSTRAP_SMOOTHING_ALPHA,
                 total=None):
    """Multinomial tersmoothing: peluang sel sebanding counts+alpha.

    Total penarikan sum(counts) secara bawaan, atau `total`
    eksplisit (bootstrap 4-sel: counts memuat n00 terestimasi
    float, totalnya round(estimasi titik) int). alpha > 0
    memungkinkan sel nol muncul di resample; tanpa itu CI
    degenerat persis pada kasus batas (singleton nol) yang
    paling butuh ketidakpastian dinyatakan. Itu mengurangi,
    bukan menghapus, degenerasi: kasus ekstrem sangat kecil
    tetap bisa lebar-nol dan ditangkap bendera ci_degenerat.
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
    """CI 95% deterministik untuk N_corr / N Chapman.

    Bootstrap EMPAT sel: populasi di-resample sebagai
    (n11, n10, n01, n00_hat) dengan total round(estimasi titik),
    bukan hanya 3 sel teramati bertotal D. Versi 3-sel menahan
    D tetap sehingga varians n00 hilang dan CI nominal 95%
    undercover (80-92% pada simulasi kalibrasi rho/p bervariasi,
    N=200, C=200). Coverage versi 4-sel persentil
    bias-corrected BC mentah pada grid lebar: 0,87-0,997
    (24 skenario canary N=50/200/1000, 300 ulangan/skenario,
    bootstrap 300) -- klaim lama 92,4-94,4% hanya 4 skenario
    kalibrasi dan tidak berlaku umum. Karena itu batas
    persentil dilebarkan di skala log dari titik dengan faktor
    1,3 (BOOTSTRAP_LOG_WIDEN): subset skenario terburuk/sehat
    coverage 0,956-0,992 (250 ulangan, bootstrap 500), lebar
    naik ~35-50%. Persentil polos tetap dipakai di batas
    n00_hat=0 sebelum pelebaran. Tanpa canary n00_hat dari
    Chapman (asumsi independensi tetap: dependensi tanpa canary
    adalah bias, bukan varians, dan tidak diperbaiki bootstrap
    mana pun -- bendera psi_tidak_tersedia tetap wajib tinjauan).
    Batas bawah diklamp ke D teramati: N sejati >= D selalu,
    jadi klamp tidak menghilangkan coverage.
    """
    # Cap/validasi di API langsung, bukan hanya estimate():
    # reps raksasa dari pemanggil internal tidak boleh
    # menggantung proses, hitungan tak valid tidak boleh
    # crash aritmetika senyap.
    n11 = _count(n11, "n11")
    n10 = _count(n10, "n10")
    n01 = _count(n01, "n01")
    if n11 + n10 + n01 == 0:
        raise InputError("bootstrap_ci: semua hitungan nol")
    if not _is(reps, int) or not (MIN_REPS <= reps <= MAX_REPS):
        raise InputError(
            f"bootstrap_ci: reps harus int {MIN_REPS}..{MAX_REPS}")
    if not _is(seed, int) or abs(seed) > 10 ** 18:
        raise InputError(
            "bootstrap_ci: seed harus int |seed| <= 10^18")
    if canary is not None:
        _check_keys(canary, {"c11", "c10", "c01", "c00"},
                    {"c11", "c10", "c01", "c00"}, "canary")
        canary = {k: _count(canary[k], f"canary.{k}")
                  for k in ("c11", "c10", "c01", "c00")}
        if sum(canary.values()) == 0:
            raise InputError("bootstrap_ci: canary semua nol")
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
    # miring dan miss persentil polos dominan di sisi atas;
    # z0 menggeser level persentil sesuai fraksi resample di
    # bawah titik. Fraksi diklamp agar z0 hingga pada kasus
    # degenerat (semua resample di satu sisi titik).
    point = observed + n00_hat
    at_boundary = n00_hat <= 0.0
    if at_boundary:
        # Batas parameter (singleton nol): titik = D, distribusi
        # resample menumpuk di batas dan geseran BC dapat
        # menyempitkan interval batas sampai nyaris/sampai
        # degenerat [D, D] (teramati pada overlap sempurna).
        # Di batas ini pakai persentil polos, dan method di
        # bawah menyatakannya apa adanya (bukan BC). Kasusnya
        # sudah wajib tinjauan manusia lewat singleton_nol.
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
    # Pelebaran log dari titik (lihat BOOTSTRAP_LOG_WIDEN):
    # hanya melebarkan, tidak pernah menyempitkan; batas bawah
    # tetap diklamp ke D teramati, titik selalu di dalam CI.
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
        # Method jujur per cabang: di batas n00_hat=0 yang
        # dipakai persentil polos, jadi jangan klaim BC di sana.
        "method": ("bootstrap multinomial 4-sel (termasuk n00 "
                   "terestimasi, total=round(titik)) tersmoothing "
                   "Jeffreys +0.5/sel, "
                   + ("persentil polos di batas n00_hat=0 "
                      "(geseran BC tidak dipakai), "
                      if at_boundary else
                      "persentil bias-corrected "
                      "(BC akselerasi 0), ")
                   + ("aproksimasi normal binomial "
                      "untuk total > 5000, " if approx else
                      "eksak per item, ")
                   + "dilebarkan log x1,3 dari titik, "
                   "lower diklamp ke D teramati"),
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
        raise InputError("semua hitungan nol: tidak ada yang teramati")
    reps = payload.get("bootstrap_reps", DEFAULT_REPS)
    if not _is(reps, int) or not (MIN_REPS <= reps <= MAX_REPS):
        raise InputError(
            f"bootstrap_reps harus int {MIN_REPS}..{MAX_REPS}")
    seed = payload.get("seed", DEFAULT_SEED)
    if not _is(seed, int) or abs(seed) > 10 ** 18:
        raise InputError("seed harus int dengan |seed| <= 10^18")
    canary = payload.get("canary")
    psi = q = None
    smoothed = False
    if canary is not None:
        _check_keys(canary, {"c11", "c10", "c01", "c00"},
                    {"c11", "c10", "c01", "c00"}, "canary")
        canary = {k: _count(canary[k], f"canary.{k}")
                  for k in ("c11", "c10", "c01", "c00")}
        if sum(canary.values()) == 0:
            raise InputError("canary semua nol")
        psi, q, smoothed = canary_psi_q(
            canary["c11"], canary["c10"], canary["c01"], canary["c00"])
        if not math.isfinite(psi) or psi <= 0.0:
            # Tak terjangkau lewat cap _count saat ini (psi
            # terkurung 1e-14..4e14), tetapi guard ini yang
            # membuat log/exp di bawah dan n00_corr tidak pernah
            # crash / mengeluarkan inf-nan bila cap berubah:
            # tolak rapi, jangan keluarkan angka tak hingga.
            raise InputError(
                "psi canary di luar rentang float hingga "
                f"(psi={psi!r}); tabel canary terlalu ekstrem")
    # SE(log psi) delta-method atas sel yang sama dengan yang
    # dipakai psi (tersmoothing +0,5 bila ada sel nol).
    # Dilaporkan, TIDAK dijadikan gerbang tinjauan (lihat
    # docstring: flag SE membuat review ~100% tanpa menolong
    # mismatch canary). _psi_se_ci meng-guard psi finite > 0
    # dan batas exp: CI None bila tak terwakili float, bukan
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
    # Singleton nol: titik n00=0 adalah nilai batas parameter,
    # fraksi terlewat titik 0,0 akan terbaca "tidak ada yang
    # terlewat" -- laporkan null + catatan, bukan 0,0.
    if n10 == 0 or n01 == 0:
        missed_fraction = None
        missed_fraction_note = (
            "null: singleton nol (n10=0 atau n01=0), estimasi "
            "titik n00=0 adalah nilai batas parameter, bukan "
            "bukti fraksi terlewat 0 -- baca "
            "estimated_missed_fraction_ci_upper dan alasan "
            "singleton_nol")
    else:
        missed_fraction = max(
            0.0, (point - observed) / point) if point > 0 else None
        missed_fraction_note = None
    canary_total = sum(canary.values()) if canary is not None else None
    # Fraksi terlewat yang tersirat bila N sebesar batas atas CI:
    # ekor atas, bukan titik, yang menentukan apakah blind-spot
    # besar masih konsisten dengan data.
    ci_upper = ci["upper95"]
    # CI degenerat (upper <= lower): fraksi tersirat 0,0 sama
    # menyesatkannya -- null, bendera ci_degenerat yang bicara.
    missed_fraction_ci_upper = (
        max(0.0, (ci_upper - observed) / ci_upper)
        if ci_upper is not None and ci_upper > ci["lower95"]
        else None)

    # Asimetri singleton terstruktur (dilaporkan apa pun
    # flag-nya). Singleton nol satu sisi: rasio sejatinya tak
    # hingga (>= ambang) dan z = |n10-n01|/sqrt(f1) tetap
    # terdefinisi, jadi flagged mengikuti z -- mis. n10=100,
    # n01=0 memberi z=10 dan WAJIB terflag, bukan flagged=false
    # seperti dulu. Rasio dilaporkan None di sana (inf bukan
    # JSON sah; allow_nan=False di main). Kedua singleton nol:
    # f1=0, tidak ada bukti asimetri, flagged False (tetap
    # wajib tinjauan lewat singleton_nol).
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
        reasons.append("overlap_zero: n11=0, Lincoln-Petersen tak "
                       "terdefinisi dan koreksi memakai max(1,n11)")
    elif n11 < MIN_OVERLAP:
        reasons.append(f"overlap_kecil: n11={n11} < {MIN_OVERLAP}")
    if n10 == 0 or n01 == 0:
        # Estimasi titik n00=0 di batas parameter: nol singleton
        # teramati bukan bukti nol yang terlewat (korelasi positif
        # yang tak terukur bisa menyembunyikan n00 besar di balik
        # overlap sempurna). CI tersmoothing biasanya tidak
        # degenerat di sini (tidak dijamin: kasus sangat kecil
        # tetap bisa lebar-nol, ditangkap ci_degenerat), tetapi
        # keputusan tidak boleh lolos tanpa manusia.
        reasons.append(
            f"singleton_nol: n10={n10}, n01={n01}; estimasi titik "
            "n00=0 adalah nilai batas, bukan bukti blind-spot nol")
    # Asumsi p_i sama kedua pass (syarat Chao faktor 4) menyiratkan
    # E[n10]=E[n01]. Asimetri singleton ekstrem adalah bukti
    # teramati melawan asumsi itu (mis. p_A=0,9, p_B=0,1 memberi
    # rasio ekspektasi 81 dan Chao ~2,76 x N). Singleton nol
    # satu sisi termasuk: rasionya tak hingga dan z-nya yang
    # menentukan flag (di samping singleton_nol di atas).
    if singleton_asymmetry["flagged"]:
        asym_ratio = singleton_asymmetry["ratio"]
        asym_z = singleton_asymmetry["z"]
        _rasio_txt = (f"{asym_ratio:.2f}" if asym_ratio is not None
                      else "inf (singleton nol)")
        reasons.append(
            f"singleton_asimetris_ekstrem: n10={n10}, "
            f"n01={n01}, rasio={_rasio_txt} >= "
            f"{MAX_SINGLETON_ASYMMETRY_RATIO} dan "
            f"|n10-n01|/sqrt(f1)={asym_z:.2f} >= "
            f"{MIN_SINGLETON_ASYMMETRY_Z}; di bawah p_i sama "
            "kedua pass E[n10]=E[n01], jadi asumsi Chao "
            "faktor 4 diragukan (peluang tangkap beda "
            "antar-pass) dan Chao tidak boleh dibaca sebagai "
            "batas bawah tanpa tinjauan manusia")
    # Batas bawah ekspektasi yang jauh melampaui estimasi titik
    # adalah inkonsistensi internal: salah satu asumsi (p_i sama
    # kedua pass untuk Chao, atau psi/independensi untuk titik)
    # salah. Margin 5%: lampauan epsilon adalah noise biasa
    # karena Chao ~ LP ~ titik di bawah homogenitas.
    if point > 0 and chao > MAX_CHAO_TO_POINT_RATIO * point:
        reasons.append(
            f"chao_melebihi_estimasi_titik: Chao={chao:.2f} > "
            f"{MAX_CHAO_TO_POINT_RATIO} x estimasi titik="
            f"{point:.2f} (rasio {chao / point:.3f}); batas "
            "bawah ekspektasi Chao tidak konsisten dengan titik "
            "-- periksa p_i beda antar-pass (asumsi Chao faktor "
            "4) atau psi yang tidak mewakili populasi")
    decorrelation_insufficient = q is not None and q > Q_DECORRELATION_MAX
    if decorrelation_insufficient:
        reasons.append(
            f"decorrelation_insufficient: Yule Q={q:.3f} > "
            f"{Q_DECORRELATION_MAX} pada canary; dua pass terlalu "
            "berkorelasi untuk dipercaya independen")
    negative_dependence_extreme = (
        q is not None and q < Q_NEGATIVE_EXTREME_MIN)
    if negative_dependence_extreme:
        reasons.append(
            f"negative_dependence_extreme: Yule Q={q:.3f} < "
            f"{Q_NEGATIVE_EXTREME_MIN} pada canary; psi << 1 "
            "mengecilkan n00 terkoreksi nyaris ke nol dan tidak "
            "boleh dipercaya tanpa tinjauan manusia")
    if canary_total is not None and canary_total < MIN_CANARY_TOTAL:
        reasons.append(
            f"canary_kecil: total canary={canary_total} < "
            f"{MIN_CANARY_TOTAL}; psi/Q dari bank sekecil itu "
            "terlalu berisik untuk dipercaya")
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
            f"{MAX_MISSED_FRACTION}; batas atas CI masih konsisten "
            "dengan blind-spot besar walau estimasi titik tenang")
    rel_width = ((ci["upper95"] - ci["lower95"]) / point
                 if point > 0 else float("inf"))
    if rel_width > MAX_CI_REL_WIDTH:
        reasons.append(f"lebar_CI_relatif={rel_width:.3f} > "
                       f"{MAX_CI_REL_WIDTH}")
    if ci["upper95"] <= ci["lower95"]:
        # Jaring pengaman: CI lebar-nol tidak pernah boleh lolos
        # sebagai kepastian, apa pun penyebabnya (mis. psi sangat
        # kecil sehingga variasi resample di bawah presisi float).
        reasons.append("ci_degenerat: lebar CI bootstrap nol")
    if psi is None:
        reasons.append("psi_tidak_tersedia: tanpa bank canary, "
                       "dependensi antar-pass tidak terukur; "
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
                            "D + f1(f1-1)/(4(f2+1)), plug-in dari "
                            "E[n00] >= (E[f1]/2)^2/E[f2]; HANYA "
                            "sah bila p_i sama di kedua pass "
                            "(heterogenitas antar-item boleh, "
                            "beda antar-pass tidak -- p_A=0,9/"
                            "p_B=0,1 memberi Chao ~2,76 x N); "
                            "bukan batas keras per sampel (pada "
                            "rho=0 tetap di atas N sejati "
                            "~47-54% ulangan karena noise "
                            "sampling)"),
        "psi_canary_odds_ratio": psi,
        "psi_se_log": psi_se_log,
        "psi_ci95": psi_ci95,
        "psi_se_note": ("SE(log psi) delta-method dan CI95 psi "
                        "dilaporkan untuk membaca ketidakpastian "
                        "psi; bukan gerbang tinjauan manusia"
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
        "caveat": ("Koreksi psi mengasumsikan odds ratio dependensi "
                   "canary sama dengan populasi nyata; asumsi ini "
                   "tidak terverifikasi dari data teramati. Chao "
                   "adalah batas bawah ekspektasi dua-pass hanya "
                   "di bawah p_i yang sama di kedua pass, bukan "
                   "batas keras per sampel. CI bootstrap 4-sel "
                   "persentil BC mentah coverage 0,87-0,997 pada "
                   "grid lebar (24 skenario canary "
                   "N=50/200/1000, 300 ulangan/skenario, "
                   "bootstrap 300; klaim lama 92,4-94,4% hanya "
                   "4 skenario), karena itu batas dilebarkan "
                   "log x1,3 dari titik: subset 8 skenario "
                   "terburuk/sehat coverage 0,956-0,992 (250 "
                   "ulangan, bootstrap 500), lebar naik "
                   "~35-50%. Dependensi tanpa canary tetap "
                   "bias tak tercover. Fraksi terlewat titik "
                   "null pada singleton nol dan fraksi CI-upper "
                   "null pada CI degenerat (bukan 0,0). Ambang "
                   "tinjauan adalah heuristik internal, bukan "
                   "standar."),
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


def _simulate_counts(rng, n_true, rho, p=0.5):
    """Deteksi dua pass, korelasi laten Gaussian rho, marjinal p.

    Ambang z untuk p=0.5 adalah 0; untuk p umum dipakai aproksimasi
    invers normal Acklam agar stdlib saja.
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
    # Aproksimasi rasional Acklam, |error| < 1.15e-9 di (0,1).
    if not 0.0 < p < 1.0:
        raise InputError("p di luar (0,1)")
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

    # Rumus tangan: n11=40,n10=10,n01=10 -> LP=50*50/40=62.5
    check("LP tangan", lincoln_petersen(40, 10, 10) == 62.5)
    check("Chapman tangan",
          abs(chapman(40, 10, 10) - (51 * 51 / 41 - 1)) < 1e-12)
    # Chao dua-pass faktor 4 (bukan Chao1 faktor 2):
    # 60 + 20*19/(4*41); bentuk tak terkoreksi f1^2/(4*f2).
    check("Chao tangan faktor 4",
          abs(chao_lower_bound(40, 10, 10)
              - (60 + 20 * 19 / (4 * 41))) < 1e-12)
    check("Chao >= teramati", chao_lower_bound(3, 50, 50) >= 103)
    _chao_kind = estimate(
        {"n11": 40, "n10": 10, "n01": 10,
         "bootstrap_reps": 100})["chao_bound_kind"]
    check("Chao label batas ekspektasi + asumsi p_i sama di output",
          "batas_bawah_ekspektasi_dua_pass" in _chao_kind
          and "p_i sama di kedua pass" in _chao_kind
          and "(E[f1]/2)^2/E[f2]" in _chao_kind, _chao_kind)
    psi, q, sm = canary_psi_q(30, 10, 10, 30)
    check("psi tangan", psi == 9.0 and abs(q - 0.8) < 1e-12 and not sm,
          (psi, q, sm))
    psi0, q0, sm0 = canary_psi_q(10, 0, 5, 10)
    check("psi sel nol dismoothing", sm0 and math.isfinite(psi0)
          and -1 < q0 < 1, (psi0, q0))
    # B1 EGM: tabel canary ekstrem tidak boleh crash psi_ci95.
    # (a) c11=c00=10^154, c10=c01=1: psi ~1e308 hingga, tetapi
    # batas atas exp(log psi + 1,96 SE) overflow -> CI None,
    # Q ~ 1, SE hingga; estimate() menolak rapi lewat cap.
    _psi_a, _q_a, _ = canary_psi_q(10 ** 154, 1, 1, 10 ** 154)
    _se_a, _ci_a = _psi_se_ci(_psi_a, (10 ** 154, 1, 1, 10 ** 154),
                              False)
    check("canary ekstrem psi~1e308: CI None, bukan OverflowError",
          math.isfinite(_psi_a) and _psi_a > 1e300
          and _q_a == 1.0 and math.isfinite(_se_a)
          and _ci_a is None, (_psi_a, _q_a, _se_a, _ci_a))
    # (b) c11=c00=1, c10=c01=10^200: psi underflow 0,0 --
    # log(0) dulu crash; sekarang Q ~ -1 dan CI None.
    _psi_b, _q_b, _ = canary_psi_q(1, 10 ** 200, 10 ** 200, 1)
    _se_b, _ci_b = _psi_se_ci(_psi_b, (1, 10 ** 200, 10 ** 200, 1),
                              False)
    check("canary ekstrem psi underflow 0: CI None, bukan log(0)",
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
                f"canary ekstrem lolos estimate: {_can!r}")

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
    check("bootstrap deterministik",
          out["bootstrap_ci95"] == out2["bootstrap_ci95"])
    check("CI mengapit titik secara kasar",
          out["bootstrap_ci95"]["lower95"] <= out["point_estimate"] * 1.2
          and out["bootstrap_ci95"]["upper95"]
          >= out["point_estimate"] * 0.8, out["bootstrap_ci95"])
    # Pelebaran log x1,3: CI memuat titik dan method
    # menyatakannya (coverage BC mentah 0,87-0,997 di grid
    # lebar; terlebar 0,956-0,992 di subset kalibrasi).
    check("CI bootstrap dilebarkan log x1,3 + titik di dalam",
          out["bootstrap_ci95"]["lower95"]
          <= out["point_estimate"]
          <= out["bootstrap_ci95"]["upper95"]
          and "x1,3" in out["bootstrap_ci95"]["method"],
          out["bootstrap_ci95"])
    check("CI lebar positif",
          out["bootstrap_ci95"]["upper95"]
          > out["bootstrap_ci95"]["lower95"])

    # Edge n11=0: LP null, tidak crash, wajib tinjauan.
    edge = estimate({"n11": 0, "n10": 12, "n01": 9,
                     "canary": {"c11": 20, "c10": 10, "c01": 10,
                                "c00": 20},
                     "bootstrap_reps": 200, "seed": 3})
    check("n11=0 LP null", edge["n_lincoln_petersen"] is None)
    check("n11=0 koreksi max(1,n11)",
          abs(edge["n00_corrected"] - 4.0 * 12 * 9 / 1) < 1e-9, edge)
    check("n11=0 tinjauan manusia", edge["human_review_required"])
    check("n11=0 Chao hingga", math.isfinite(edge["n_chao_lower_bound"]))

    # Tanpa canary: psi null, alasan eksplisit, titik = Chapman.
    noc = estimate({"n11": 80, "n10": 20, "n01": 20,
                    "bootstrap_reps": 200, "seed": 1})
    check("tanpa canary psi null", noc["psi_canary_odds_ratio"] is None
          and noc["n_corrected"] is None
          and noc["point_estimate_kind"] == "chapman")
    check("tanpa canary alasan psi",
          any("psi_tidak_tersedia" in r
              for r in noc["human_review_reasons"]))

    # Regresi EGM: overlap sempurna n10=n01=0 tidak boleh memberi
    # CI degenerat [100,100] dan human_review false. Canary psi=1
    # (Q=0) supaya tidak ada alasan tinjauan lain yang menutupi.
    perfect = estimate({"n11": 100, "n10": 0, "n01": 0,
                        "canary": {"c11": 25, "c10": 25, "c01": 25,
                                   "c00": 25},
                        "bootstrap_reps": 500, "seed": 1})
    check("overlap sempurna CI tak degenerat",
          perfect["bootstrap_ci95"]["upper95"]
          > perfect["bootstrap_ci95"]["lower95"] >= 100.0, perfect)
    check("overlap sempurna wajib tinjauan singleton_nol",
          perfect["human_review_required"] is True
          and any("singleton_nol" in r
                  for r in perfect["human_review_reasons"]), perfect)
    # Satu sisi singleton nol sama degeneratnya sebelum smoothing.
    one_sided = estimate({"n11": 100, "n10": 0, "n01": 20,
                          "canary": {"c11": 25, "c10": 25, "c01": 25,
                                     "c00": 25},
                          "bootstrap_reps": 500, "seed": 1})
    check("singleton satu sisi CI tak degenerat + tinjauan",
          one_sided["bootstrap_ci95"]["upper95"]
          > one_sided["bootstrap_ci95"]["lower95"]
          and one_sided["human_review_required"] is True
          and any("singleton_nol" in r
                  for r in one_sided["human_review_reasons"]),
          one_sided)
    # Tanpa canary pun CI overlap sempurna tidak degenerat.
    perfect_nc = estimate({"n11": 100, "n10": 0, "n01": 0,
                           "bootstrap_reps": 500, "seed": 1})
    check("overlap sempurna tanpa canary CI tak degenerat",
          perfect_nc["bootstrap_ci95"]["upper95"]
          > perfect_nc["bootstrap_ci95"]["lower95"], perfect_nc)
    # Method jujur di batas: n00_hat=0 memakai persentil polos,
    # jadi method tidak boleh mengklaim bias-corrected; di luar
    # batas klaim BC memang yang dipakai.
    check("method CI jujur di batas n00_hat=0 (polos, bukan BC)",
          "persentil polos di batas n00_hat=0"
          in perfect["bootstrap_ci95"]["method"]
          and "bias-corrected"
          not in perfect["bootstrap_ci95"]["method"]
          and "persentil bias-corrected"
          in out["bootstrap_ci95"]["method"],
          (perfect["bootstrap_ci95"]["method"],
           out["bootstrap_ci95"]["method"]))
    # Klaim degenerat dilonggarkan: smoothing tidak menjamin
    # lebar positif -- n11=1 overlap sempurna tetap degenerat
    # dan wajib tertangkap bendera ci_degenerat.
    tiny = estimate({"n11": 1, "n10": 0, "n01": 0,
                     "canary": {"c11": 25, "c10": 25, "c01": 25,
                                "c00": 25},
                     "bootstrap_reps": 500, "seed": 1})
    check("kasus sangat kecil CI bisa degenerat + tertangkap flag",
          tiny["bootstrap_ci95"]["upper95"]
          <= tiny["bootstrap_ci95"]["lower95"]
          and tiny["human_review_required"] is True
          and any("ci_degenerat" in r
                  for r in tiny["human_review_reasons"]), tiny)
    # Fraksi terlewat degenerat bukan 0,0: singleton nol ->
    # titik null + catatan; CI degenerat -> CI-upper null.
    # Kontrol sehat tetap angka.
    check("fraksi terlewat degenerat null, bukan 0,0",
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
    # Caveat JSON tidak basi: grid lebar + pelebaran aktual,
    # bukan klaim 92,4-94,4% sebagai kalibrasi berlaku.
    check("caveat JSON coverage grid/pelebaran aktual",
          "0,87-0,997" in out["caveat"]
          and "0,956-0,992" in out["caveat"]
          and "log x1,3" in out["caveat"]
          and "terkalibrasi 92,4-94,4%" not in out["caveat"],
          out["caveat"])

    # Regresi B1 EGM: p_i beda antar-pass meruntuhkan Chao
    # faktor 4. Hitungan ekspektasi homogen p_A=0,9, p_B=0,1,
    # N=1000: n11=90, n10=810, n01=10, n00=90. Titik psi=1
    # tepat 1000, tetapi Chao=2755 (~2,76 x N) -- bukan batas
    # bawah. Kedua bendera baru wajib menyala.
    asym = estimate({"n11": 90, "n10": 810, "n01": 10,
                     "canary": {"c11": 25, "c10": 25, "c01": 25,
                                "c00": 25},
                     "bootstrap_reps": 200, "seed": 1})
    check("regresi p_A=0,9/p_B=0,1 Chao runtuh + kedua flag",
          asym["point_estimate"] == 1000.0
          and asym["n_chao_lower_bound"] == 2755.0
          and asym["human_review_required"] is True
          and any("singleton_asimetris_ekstrem" in r
                  for r in asym["human_review_reasons"])
          and any("chao_melebihi_estimasi_titik" in r
                  for r in asym["human_review_reasons"]), asym)
    # Chao > titik material tanpa asimetri: psi=0,25 (Q=-0,6,
    # tidak ekstrem) mengecilkan titik jauh di bawah Chao
    # simetris; hanya flag Chao yang menyala dari pasangan baru.
    chao_only = estimate(
        {"n11": 100, "n10": 100, "n01": 100,
         "canary": {"c11": 10, "c10": 20, "c01": 20, "c00": 10},
         "bootstrap_reps": 500, "seed": 1})
    check("Chao >> titik simetris flag chao_melebihi saja",
          chao_only["n_chao_lower_bound"]
          > 1.05 * chao_only["point_estimate"]
          and any("chao_melebihi_estimasi_titik" in r
                  for r in chao_only["human_review_reasons"])
          and not any("singleton_asimetris_ekstrem" in r
                      for r in chao_only["human_review_reasons"]),
          chao_only)
    # Kontrol negatif margin: Chao melampaui titik sebesar
    # epsilon (rasio 1,000005, noise biasa Chao ~ titik) dan
    # singleton simetris tidak boleh terflag / wajib tinjauan.
    eps = estimate({"n11": 1000, "n10": 10, "n01": 10,
                    "canary": {"c11": 9, "c10": 10, "c01": 10,
                               "c00": 10},
                    "bootstrap_reps": 500, "seed": 1})
    check("Chao > titik epsilon tidak terflag (margin 5%)",
          eps["point_estimate"] < eps["n_chao_lower_bound"]
          < 1.05 * eps["point_estimate"]
          and eps["human_review_required"] is False
          and eps["human_review_reasons"] == [], eps)

    # Regresi: titik tenang menutupi ekor atas + canary mungil.
    # n11=1000, n10=n01=224, canary 1/1/1/1 -> psi=1, Q=0, titik
    # terlewat 0,033 dan lebar CI relatif < 1, jadi dulu lolos
    # tanpa tinjauan padahal CI-upper menyiratkan ~0,44 terlewat
    # dan psi diestimasi dari total canary 4.
    reg = estimate({"n11": 1000, "n10": 224, "n01": 224,
                    "canary": {"c11": 1, "c10": 1, "c01": 1, "c00": 1},
                    "bootstrap_reps": 500})
    check("regresi canary 1/1/1/1 wajib tinjauan (canary_kecil + "
          "CI-upper)",
          reg["human_review_required"] is True
          and reg["canary_total"] == 4
          and reg["estimated_missed_fraction"] < 0.10
          and reg["estimated_missed_fraction_ci_upper"] > 0.10
          and any("canary_kecil" in r
                  for r in reg["human_review_reasons"])
          and any("fraksi_terlewat_tersirat_CI_upper" in r
                  for r in reg["human_review_reasons"]), reg)
    # Isolasi canary_kecil: total 29, semua sinyal lain tenang.
    small_canary = estimate(
        {"n11": 1000, "n10": 10, "n01": 10,
         "canary": {"c11": 7, "c10": 7, "c01": 7, "c00": 8},
         "bootstrap_reps": 500, "seed": 1})
    check("canary total 29 flag canary_kecil saja",
          small_canary["human_review_required"] is True
          and len(small_canary["human_review_reasons"]) == 1
          and "canary_kecil" in small_canary["human_review_reasons"][0],
          small_canary)
    # Batas: total canary tepat 30 dan sinyal lain tenang -> lolos
    # (flag baru tidak boleh over-flag kasus sehat).
    canary30 = estimate(
        {"n11": 1000, "n10": 10, "n01": 10,
         "canary": {"c11": 8, "c10": 7, "c01": 7, "c00": 8},
         "bootstrap_reps": 500, "seed": 1})
    check("canary total 30 tenang tidak terflag",
          canary30["human_review_required"] is False
          and canary30["human_review_reasons"] == [], canary30)
    # Isolasi CI-upper: canary total 40 (>= 30), titik terlewat
    # 0,033, lebar CI relatif jauh < 1, tetapi CI-upper
    # menyiratkan > 0,10 terlewat.
    ci_upper_case = estimate(
        {"n11": 1000, "n10": 224, "n01": 224,
         "canary": {"c11": 10, "c10": 10, "c01": 10, "c00": 10},
         "bootstrap_reps": 500, "seed": 1})
    check("CI-upper terlewat >0,10 flag walau titik tenang",
          ci_upper_case["human_review_required"] is True
          and ci_upper_case["canary_total"] == 40
          and ci_upper_case["estimated_missed_fraction"] < 0.10
          and ci_upper_case["estimated_missed_fraction_ci_upper"]
          > 0.10
          and len(ci_upper_case["human_review_reasons"]) == 1
          and "fraksi_terlewat_tersirat_CI_upper"
          in ci_upper_case["human_review_reasons"][0],
          ci_upper_case)
    # Q negatif ekstrem: psi=1/900, Q~-0,998, canary total 62,
    # titik/CI terlewat nyaris nol -- dulu lolos tanpa tinjauan.
    q_neg = estimate(
        {"n11": 1000, "n10": 224, "n01": 224,
         "canary": {"c11": 1, "c10": 30, "c01": 30, "c00": 1},
         "bootstrap_reps": 500, "seed": 1})
    check("Q negatif ekstrem flag negative_dependence_extreme",
          q_neg["human_review_required"] is True
          and q_neg["negative_dependence_extreme"] is True
          and q_neg["decorrelation_insufficient"] is False
          and q_neg["yule_q_canary"] < -0.6
          and len(q_neg["human_review_reasons"]) == 1
          and "negative_dependence_extreme"
          in q_neg["human_review_reasons"][0], q_neg)

    # Flag asimetri ditajamkan rasio>=2 & z>=2 (lama >=3/>=3):
    # n10=40,n01=18 (rasio 2,22, z 2,89) dulu lolos flag,
    # sekarang wajib terflag. Kontrol negatif: rasio>=2 tetapi
    # z<2 (10 vs 4) dan z>=2 tetapi rasio<2 (90 vs 50) tidak
    # terflag -- kedua syarat wajib bersama.
    asym_mod = estimate({"n11": 1000, "n10": 40, "n01": 18,
                         "canary": {"c11": 25, "c10": 25, "c01": 25,
                                    "c00": 25},
                         "bootstrap_reps": 200, "seed": 1})
    check("asimetri sedang rasio>=2 z>=2 terflag (ambang baru)",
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
    checks.append("asimetri satu syarat saja tidak terflag")
    # M2 EGM: singleton nol satu sisi rasio tak hingga, z yang
    # menentukan: n10=100, n01=0 -> z=10 wajib flagged (dulu
    # flagged=false, z/ratio null); ratio null agar JSON sah.
    # Kontrol: 3/0 z<2 tidak terflag; 0/0 tidak terflag.
    _nol = estimate({"n11": 100, "n10": 100, "n01": 0,
                     "canary": {"c11": 25, "c10": 25, "c01": 25,
                                "c00": 25},
                     "bootstrap_reps": 100, "seed": 1})
    _nol_kecil = estimate({"n11": 100, "n10": 3, "n01": 0,
                           "canary": {"c11": 25, "c10": 25,
                                      "c01": 25, "c00": 25},
                           "bootstrap_reps": 100, "seed": 1})
    check("singleton nol z=10 flagged, rasio null (inf)",
          _nol["singleton_asymmetry"]["flagged"] is True
          and _nol["singleton_asymmetry"]["z"] == 10.0
          and _nol["singleton_asymmetry"]["ratio"] is None
          and any("singleton_asimetris_ekstrem" in r
                  and "inf (singleton nol)" in r
                  for r in _nol["human_review_reasons"])
          and _nol_kecil["singleton_asymmetry"]["flagged"] is False
          and perfect["singleton_asymmetry"]["flagged"] is False,
          (_nol["singleton_asymmetry"],
           _nol_kecil["singleton_asymmetry"]))
    # SE(log psi) dilaporkan + CI psi, bukan gerbang: canary
    # 8/7/7/8 SE~0,73 (>0,30) tetapi sinyal lain tenang ->
    # tetap tanpa tinjauan; tanpa canary SE/CI null.
    check("SE(log psi) + CI psi dilaporkan, bukan gerbang",
          canary30["psi_se_log"] is not None
          and canary30["psi_se_log"] > 0.30
          and canary30["psi_ci95"][0]
          < canary30["psi_canary_odds_ratio"]
          < canary30["psi_ci95"][1]
          and canary30["human_review_required"] is False,
          canary30)
    check("tanpa canary SE(log psi)/CI psi null",
          noc["psi_se_log"] is None and noc["psi_ci95"] is None
          and noc["singleton_asymmetry"]["ratio"] == 1.0, noc)
    # SE tangan: canary 30/10/10/30 -> sqrt(1/30+1/10+1/10+1/30).
    check("SE(log psi) rumus tangan",
          abs(out["psi_se_log"]
              - math.sqrt(1/30 + 1/10 + 1/10 + 1/30)) < 1e-12,
          out["psi_se_log"])

    # Simulasi korelasi bervariasi: LP makin meremehkan saat rho
    # positif; koreksi psi (canary rho sama, n00 diketahui) lebih
    # dekat kebenaran daripada LP pada rho tinggi.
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
    check("sim rho=0 LP nyaris tak bias",
          abs(results[0.0][0]) < 0.06 * n_true, results)
    check("sim rho=0.6 LP meremehkan",
          results[0.6][0] < -0.10 * n_true, results)
    check("sim rho=0.9 LP meremehkan lebih dalam",
          results[0.9][0] < results[0.6][0] < results[0.3][0], results)
    check("sim koreksi psi lebih dekat pada rho=0.6",
          results[0.6][2] < results[0.6][1], results)
    check("sim koreksi psi lebih dekat pada rho=0.9",
          results[0.9][2] < results[0.9][1], results)
    check("sim Q naik dengan rho",
          results[0.0][3] < results[0.3][3] < results[0.6][3]
          < results[0.9][3], results)
    check("sim Q rho=0.9 > 0.6", results[0.9][3] > 0.6, results)
    check("sim Chao rata-rata di bawah kebenaran rho=0.6 (batas bawah)",
          results[0.6][4] < n_true, results)
    # Regresi lubang Chao faktor 2: pada rho=0 versi lama bias
    # +25% dan melampaui N pada ~99% ulangan. Faktor 4 harus
    # nyaris tak bias dalam rata-rata dan hanya melampaui N
    # sekitar separuh ulangan (batas ekspektasi, bukan keras).
    check("sim Chao rho=0 nyaris tak bias (regresi faktor 2)",
          abs(results[0.0][4] - n_true) < 0.05 * n_true, results)
    check("sim Chao rho=0 P(>N) sekitar separuh, bukan ~99%",
          0.25 < results[0.0][5] < 0.75, results)

    # CI 4-sel: struktural + asap coverage deterministik kecil.
    # Coverage penuh terukur di probe kalibrasi grid lebar:
    # BC mentah 0,87-0,997 (24 skenario canary N=50/200/1000,
    # 300 ulangan, bootstrap 300; klaim lama 92,4-94,4% hanya
    # 4 skenario), pelebaran log x1,3 subset 0,956-0,992;
    # di sini cukup pastikan mekanismenya
    # 4-sel, lower tidak di bawah D, dan coverage asap tidak
    # runtuh seperti versi 3-sel (80-90% pada skenario ini).
    check("CI bootstrap 4-sel dinyatakan",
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
    check("CI 4-sel asap coverage rho=0 p=0.8 tidak runtuh",
          cov_hits / cov_reps >= 0.80, (cov_hits, cov_reps))

    # Input rusak -> InputError bersih.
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
            raise AssertionError(f"input rusak lolos: {bad!r}")
    checks.append("input rusak ditolak")
    for bad_json in ('{"n11":1,"n11":2,"n10":1,"n01":1}',
                     '{"n11":NaN,"n10":1,"n01":1}', '{'):
        try:
            load_json(bad_json)
        except InputError:
            pass
        else:
            raise AssertionError(f"JSON rusak lolos: {bad_json!r}")
    checks.append("JSON duplikat/NaN/rusak ditolak")
    # Cap bootstrap di API langsung: reps raksasa/tak valid dan
    # hitungan/canary tak valid = InputError, bukan hang/crash.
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
            raise AssertionError("bootstrap_ci tak valid lolos")
    checks.append("bootstrap_ci cap/validasi API langsung")

    print(f"self-test: OK (capture_recapture: {len(checks)} "
          "pemeriksaan — rumus, edge n11=0, simulasi rho, bootstrap "
          "deterministik, input rusak)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Estimator blind-spot dua pass (capture-recapture).")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    est = sub.add_parser("estimate")
    est.add_argument("--input", required=True,
                     help="file JSON atau - untuk stdin")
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
        print(f"error: tidak bisa membaca input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2,
                     allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
