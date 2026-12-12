#!/usr/bin/env python3
"""Gate pergeseran domain per-slice + OOD, stdlib saja.

Tiga bagian, semuanya komputasi lokal atas input yang diberikan;
modul ini tidak memanggil judge dan tidak menyimpan state:

(a) Strata: record berlabel diiris menurut tiga dimensi --
    `language`, ukuran bundle (`bundle_tokens` -> bucket
    small < 4000, medium 4000..15999, large >= 16000; ambang
    heuristik internal), dan `root` (akar paket/modul asal).
    Per slice: n, TP/FP/FN/TN (kelas positif = cacat/blocker),
    presisi, recall, F1, laju false-blocker FP/(FP+TN), dan
    interval Wilson 95% untuk F1 dengan trials efektif
    delta-method: varians F1 dari gradien multinomial atas
    (TP,FP,FN,TN), lalu m_eff = F1(1-F1)/Var dan Wilson atas
    (F1*m_eff, m_eff). Pseudo-count lama (sukses 2TP, percobaan
    2TP+FP+FN) UNDERCOVER terukur: coverage dua sisi 0,918-0,946
    dan P(lower<=F1) serendah 0,965 (nominal 0,975) pada grid
    simulasi prevalensi/sens/spec/n (20.000 ulangan/sel, seed
    Random(20261213 ^ n ^ ...)) -- jadi klaim "batas bawah
    konservatif" untuk pseudo-count SALAH di rezim itu. Versi
    delta-efektif: coverage 0,944-0,964 dan P(lower<=F1)
    0,976-1,000 pada grid yang sama kecuali sel ekstrem
    prevalensi 0,02/sens 0,99/spec 0,999 n<=100 (coverage
    0,908-0,924, miss hanya sisi atas; lower tetap 1,000).
    Di batas F1=0/1 (varians delta nol) fallback pseudo-count
    Wilson supaya slice sempurna tetap dihukum n kecil.
    Rezim sel ekstrem prevalensi rendah / expected-TP kecil
    (terukur prev 0,02/sens 0,99/spec 0,999 n<=100, expected
    TP<=2: coverage 0,908-0,924) TIDAK decision-grade: slice/
    sel dengan denominator positif teramati TP+FN < 20 dilabeli
    f1_ci_regime=small_positive_count dan gate-nya
    INSUFFICIENT_DATA (belum_cukup_data) walau batas bawah
    nominal melewati 0,80 -- angka CI tetap dilaporkan dengan
    label rezimnya, bukan sebagai CI 95% terkalibrasi.
    Denominator coverage grid bersyarat pada n slice/sel tetap
    (positif ~ Binomial(n, prevalensi), expected TP =
    n*prevalensi*sensitivitas; denominator F1 2TP+FP+FN acak,
    denominator false-blocker FP+TN bersyarat pada negatif
    teramati).
    Shrinkage EB di bawah tetap pseudo-count (bukan interval).
    Batas false-blocker (proporsi binomial sungguhan FP/(FP+TN))
    memakai Clopper-Pearson eksak dua sisi 95%, bukan Wilson:
    Wilson undercover terukur eksak di dekat ambang gate --
    P(lower > 0,05 | p=0,05) = 0,061 pada n=30 dan ~0,03 pada
    n>=74 (nominal satu sisi 0,025), jadi vonis terbukti-buruk
    Wilson terlalu sering di batas; coverage dua sisi Wilson
    z=1,96 terburuk 0,85 pada grid p (n=30, p~0,005). CP
    menjamin error satu sisi <= 0,025 untuk semua p/n menurut
    konstruksi; field Wilson lama tetap dilaporkan untuk
    pembanding, gate memakai CP.

(b) Shrinkage hierarchical beta-binomial empirical-Bayes untuk
    slice sparse: di dalam tiap dimensi, prior Beta(alpha, beta)
    diestimasi method-of-moments dari slice-slice dimensi itu
    (rata-rata gabungan mu; varians antar-slice dikurangi varians
    sampling rata-rata; kappa = alpha+beta diklamp 2..200).
    Estimasi menyusut slice = (sukses + alpha)/(percobaan + kappa)
    dengan sukses/percobaan pseudo-count F1 yang sama. Slice kecil
    ditarik ke rata-rata dimensi; slice besar nyaris tidak berubah.
    Shrinkage TIDAK dipakai untuk meloloskan gate -- gate memakai
    batas bawah F1 delta-efektif mentah, supaya slice sparse
    yang buruk
    tidak disembunyikan prior. Nilai menyusut hanya untuk membaca
    slice sparse tanpa over-reaksi pada 0/2 atau 2/2.

(c) Gate slice terburuk + OOD:
    - Worst-slice: slice n >= 30 dinilai penuh; lolos bila SEMUA
      slice yang dinilai punya F1 delta-lower >= 0.80, denominator
      positif TP+FN >= 20, DAN batas
      ATAS Clopper-Pearson eksak false-blocker <= 0.05 (bukan laju titik: laju
      titik 0.023 dari 5/215 masih konsisten dengan laju sejati
      > 0.05, batas atasnya 0.053). Status tidak-lolos dibedakan:
      FAIL hanya bila ada slice TERBUKTI buruk (batas sisi
      sebaliknya pun melewati ambang: F1 delta-upper < 0.80 atau
      false-blocker CP-lower > 0.05); slice yang titiknya
      lolos tetapi batasnya belum membuktikan (atau metrik tak
      terukur: tanpa kasus positif/bersih) adalah
      INSUFFICIENT_DATA "belum cukup data", bukan vonis judge
      buruk. Ambang kebijakan 0.80/0.05 tidak berubah. Gate lama
      memvonis FAIL judge homogen bagus pada hampir semua n
      realistis (batas atas CP false-blocker <= 0.05 mustahil
      dibuktikan pada n kecil), jadi label non-PASS dibedakan.
      Selain slice marginal, sel interaksi language x root
      dinilai dengan ambang yang sama: satu sel buruk dapat
      terdilusi di kedua marginalnya (simulasi kalibrasi:
      8 sel, satu sel buruk sens 0,70/spec 0,94 dan 7 sel
      sens 0,95/spec 0,99, prevalensi 0,5, 200 ulangan, seed
      Random(20261213 ^ crc32("probe-cellsize-sel "
      "buruk_halus-1200")): PASS palsu marginal 70,5% pada
      n_sel=1200, kandidat gate sel 0/200), dan n yang lebih
      besar mengunci dilusi itu, bukan memperbaikinya.
      Trade-off multiplisitasnya dinyatakan apa adanya: PASS
      mensyaratkan SEMUA sel lolos batas delta/CP, jadi makin
      banyak sel, makin besar peluang satu sel homogen bagus
      gagal membuktikan ambang karena noise -- PASS-rate
      stokastik homogen turun tanpa ada sel yang sungguh
      buruk (simulasi yang sama, 8 sel homogen sens
      0,85/spec 0,98/prevalensi 0,5: PASS 0,5% / 33% / 88,5%
      pada n_sel 400 / 800 / 1200, 200 ulangan, seed
      "probe-cellsize-homogen bagus-<n_sel>", F1
      delta-efektif + CP eksak; homogen sens 0,95/spec 0,99:
      42,5% / 99,5% / 100%). Itu biaya yang
      disengaja dari gate sel terburuk tanpa koreksi
      multiplisitas: kegagalan homogennya berwujud
      INSUFFICIENT_DATA (kumpulkan data sel lebih banyak),
      bukan FAIL terbukti buruk, dan menaikkan n_sel -- bukan
      melonggarkan ambang -- yang memulihkan PASS-rate.
      Kelengkapan cakupan fail-closed: slice
      marginal atau sel language x root yang HADIR (present)
      di record dengan n < 30 memblokir
      PASS menjadi INSUFFICIENT_DATA -- termasuk bahasa n=29
      semua TN yang F1-nya tak terukur (nol bukti positif bukan
      bukti lolos; 20 bahasa seperti itu pun dulu tetap PASS)
      dan slice kecil teramati baik. Pengecualian vonis:
      slice/sel n < 30 yang batasnya TERBUKTI buruk (F1
      delta/pseudo-upper < 0,80 DENGAN denominator positif
      TP+FN >= 20, atau false-blocker CP-lower > 0,05 eksak
      pada n berapa pun; mis. sel n=29 semua FN upper ~0,12)
      adalah FAIL dan terdaftar di failing/proven_bad, bukan
      sekadar INSUFFICIENT_DATA tak terdaftar di daftar
      gagal -- n kecil menahan vonis lolos, bukan menahan
      vonis buruk yang sudah dibuktikan batasnya. Syarat
      denominator positif pada komponen F1 wajib: di rezim
      small_positive_count upper CI F1 undercover sisi atas
      (vonis terbukti-buruk palsu terukur 8,2-14,4% pada
      grid prevalensi rendah, nominal 2,5%), jadi upper
      < 0,80 di sana adalah belum-cukup-data, bukan bukti. Slice kecil teramati
      buruk tetap juga terdaftar di small_bad_slices. Slice
      yang tidak hadir sama sekali tidak bisa dinilai modul ini
      dan dinyatakan di coverage_scope, bukan dianggap aman.
      Bila tidak ada slice n >= 30, hasilnya INSUFFICIENT_DATA
      (bukan lolos). Metrik mikro keseluruhan dilaporkan tetapi
      tidak bisa menutupi slice/sel gagal, buruk, atau belum
      lengkap.
    - OOD: vektor fitur numerik referensi dan kandidat diberikan
      pemanggil (tanpa embedding eksternal; fitur apa pun yang
      pemanggil pilih, skalanya tanggung jawab pemanggil). Dua
      syarat lolos, keduanya sesudah standardisasi per dimensi
      oleh simpangan baku referensi (std 0 -> skala 1):
      (i) jarak Euclidean ke centroid referensi <= persentil-95
      jarak referensi (nearest-rank); (ii) DUKUNGAN TETANGGA
      TERDEKAT: jarak kandidat ke vektor referensi terdekat
      <= persentil-95 jarak leave-one-out tetangga-terdekat
      referensi. Syarat (ii) menutup kekosongan antar-klaster:
      kandidat di titik tengah dua klaster jauh lolos centroid
      (jarak ~0) padahal tidak ada referensi di dekatnya.
      Referensi untuk tetangga dibatasi subsample deterministik
      stride maks 2000 vektor (dinyatakan di output); pencarian
      tetangga eksak via kd-tree atas subsample itu. Kandidat
      gagal syarat mana pun -> ABSTAIN_HUMAN_TRIAGE. Referensi
      < 20 vektor -> HUMAN_TRIAGE (fail-closed).
      Catatan jujur: ambang p95 menandai ~5% referensi itu sendiri
      sebagai OOD menurut konstruksi, dan syarat tetangga
      menambah abstain kandidat sah dari distribusi sama;
      ini gate triase, bukan detektor OOD terkalibrasi.

Ambang 0.80 / 0.05 / n>=30 / bucket ukuran / p95 adalah heuristik
internal, bukan standar literatur (detail references/domain-shift.md).

Penggunaan:
  python3 domain_shift.py evaluate --input eval.json
  python3 domain_shift.py --self-test

Input JSON:
  {"records": [{"language": str, "bundle_tokens": int, "root": str,
                "y_true": 0|1, "y_pred": 0|1}, ...],
   "reference_vectors": [[float, ...], ...],   (opsional)
   "candidate_vectors": [[float, ...], ...]}   (opsional, berpasangan
                                                dengan reference)
Input rusak = exit 2 pesan bersih. Gate gagal BUKAN error: exit 0.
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
# Denominator positif minimum decision-grade untuk CI F1:
# di bawah ini rezim expected-TP kecil undercover terukur
# (lihat docstring modul) -- label rezim + gate insufficient.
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
                f"{where}: {name} harus angka hingga >= 0, "
                f"bukan {v!r}")
    if float(successes) > float(trials):
        raise InputError(
            f"{where}: successes ({successes!r}) > trials "
            f"({trials!r})")
    return float(successes), float(trials)


def _z_value(z, where):
    if not (_is(z, int) or _is(z, float)) \
            or not math.isfinite(float(z)) or float(z) <= 0.0:
        raise InputError(f"{where}: z harus angka hingga > 0")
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
        # Batas eksak: rumus float memberi 0,9999999999999999
        # untuk successes==trials pada banyak trials, yang
        # terbaca CI tidak memuat F1 sejati 1,0.
        return 1.0
    p = successes / trials
    denom = 1.0 + z * z / trials
    centre = (p + z * z / (2.0 * trials)) / denom
    half = (z * math.sqrt(p * (1.0 - p) / trials
                          + z * z / (4.0 * trials * trials)) / denom)
    return min(1.0, centre + half)


def _betacf(a, b, x):
    """Fraksi berlanjut incomplete beta (Lentz), stdlib saja."""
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
        raise InputError(f"{where}: alpha harus di (0,1)")
    return float(alpha)


def cp_lower(successes, trials, alpha=0.025):
    """Batas bawah Clopper-Pearson (satu sisi level 1-alpha)."""
    successes, trials = _count_pair(successes, trials, "cp_lower")
    alpha = _alpha_value(alpha, "cp_lower")
    if trials <= 0 or successes <= 0:
        return 0.0
    return _beta_ppf(alpha, successes, trials - successes + 1)


def cp_upper(successes, trials, alpha=0.025):
    """Batas atas Clopper-Pearson (satu sisi level 1-alpha)."""
    successes, trials = _count_pair(successes, trials, "cp_upper")
    alpha = _alpha_value(alpha, "cp_upper")
    if trials <= 0 or successes >= trials:
        return 1.0
    return _beta_ppf(1.0 - alpha, successes + 1,
                     trials - successes)


def f1_ci95(tp, fp, fn, tn):
    """(lower, upper) Wilson trials-efektif delta-method untuk F1.

    F1 = 2a/(2a+b+c) atas proporsi multinomial a=TP/n dst.
    Gradien: dF/da = 2(b+c)/D^2, dF/db = dF/dc = -2a/D^2,
    dF/d(TN) = 0, D = 2a+b+c. Var delta = (sum p_i g_i^2 -
    (sum p_i g_i)^2)/n. m_eff = F1(1-F1)/Var menyamakan varians
    binomial Wilson dengan varians delta itu. F1 di batas 0/1
    atau Var<=0: fallback pseudo-count (2TP, 2TP+FP+FN).
    Kembalikan (None, None) bila F1 tak terdefinisi. Input
    tak valid (negatif/NaN/inf/bukan angka) = InputError
    (ValueError), bukan crash aritmetika senyap.
    """
    for v, name in ((tp, "tp"), (fp, "fp"), (fn, "fn"),
                    (tn, "tn")):
        if not (_is(v, int) or _is(v, float)) \
                or not math.isfinite(float(v)) \
                or float(v) < 0.0:
            raise InputError(
                f"f1_ci95: {name} harus angka hingga >= 0, "
                f"bukan {v!r}")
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
    """Prior Beta(alpha,beta) method-of-moments dari daftar slice.

    Slice tanpa pseudo-trial (semua TN: F1 tak terdefinisi) tidak
    ikut mengestimasi prior. Kembalikan (alpha, beta, mu, kappa)
    atau None bila tidak ada slice yang bisa dipakai.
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
        # Varians antar-slice terbobot percobaan, dikurangi varians
        # sampling binomial rata-rata pada mu.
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
        raise InputError("records harus list tidak kosong")
    if len(records) > MAX_RECORDS:
        raise InputError(f"records melebihi cap {MAX_RECORDS}")
    out = []
    for i, r in enumerate(records):
        if not _is(r, dict):
            raise InputError(f"records[{i}] harus objek")
        for k in r:
            if k not in ("language", "bundle_tokens", "root",
                         "y_true", "y_pred"):
                raise InputError(f"records[{i}]: kunci tak dikenal {k!r}")
        for k in ("language", "bundle_tokens", "root", "y_true", "y_pred"):
            if k not in r:
                raise InputError(f"records[{i}]: kunci wajib hilang {k!r}")
        for k in ("language", "root"):
            if not _is(r[k], str) or not r[k] or len(r[k]) > MAX_STR:
                raise InputError(
                    f"records[{i}].{k} harus string 1..{MAX_STR} char")
            try:
                r[k].encode("utf-8")
            except UnicodeEncodeError:
                raise InputError(
                    f"records[{i}].{k} berisi surrogate Unicode") \
                    from None
        if not _is(r["bundle_tokens"], int) \
                or not (0 <= r["bundle_tokens"] <= 10 ** 9):
            raise InputError(f"records[{i}].bundle_tokens harus int "
                             "0..10^9")
        for k in ("y_true", "y_pred"):
            if not _is(r[k], int) or r[k] not in (0, 1):
                raise InputError(f"records[{i}].{k} harus int 0 atau 1")
        out.append({"language": r["language"], "root": r["root"],
                    "bundle_tokens": r["bundle_tokens"],
                    "y_true": r["y_true"], "y_pred": r["y_pred"]})
    return out


def _validate_vectors(vectors, name):
    if not _is(vectors, list) or len(vectors) > MAX_VECTORS:
        raise InputError(f"{name} harus list <= {MAX_VECTORS} vektor")
    out = []
    dim = None
    for i, v in enumerate(vectors):
        if not _is(v, list) or not v or len(v) > MAX_DIM:
            raise InputError(f"{name}[{i}] harus list 1..{MAX_DIM} angka")
        if dim is None:
            dim = len(v)
        elif len(v) != dim:
            raise InputError(f"{name}[{i}] dimensi beda dari vektor pertama")
        row = []
        for x in v:
            if not (_is(x, int) or _is(x, float)) \
                    or (_is(x, int) and abs(x) > 10 ** 12) \
                    or not math.isfinite(float(x)) or abs(float(x)) > 1e12:
                raise InputError(f"{name}[{i}] berisi angka tak hingga/"
                                 "terlalu besar/bukan angka")
            row.append(float(x))
        out.append(row)
    return out


def _kd_build(points):
    """Kd-tree seimbang (median split, sumbu bergilir per kedalaman).

    points: list (vektor_terstandardisasi tuple, indeks). Node:
    (vektor, indeks, sumbu, kiri, kanan). Pencarian tetangga
    terdekat eksak; sumbu bergilir cukup untuk kebenaran pruning,
    pilihan sumbu hanya soal kecepatan.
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
    """Jarak kuadrat ke tetangga terdekat (eksak), inf bila kosong."""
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
    """Gate OOD centroid p95 + dukungan tetangga terdekat p95."""
    if not reference:
        return {"status": "HUMAN_TRIAGE", "reason": "referensi kosong",
                "threshold_p95": None, "nn_threshold_p95": None,
                "candidates": []}
    if not candidates:
        return {"status": "HUMAN_TRIAGE",
                "reason": "tidak ada kandidat yang dinilai",
                "threshold_p95": None, "nn_threshold_p95": None,
                "candidates": []}
    dim = len(reference[0])
    for v in candidates:
        if len(v) != dim:
            raise InputError("dimensi kandidat beda dari referensi")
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

    # Dukungan tetangga terdekat: subsample stride deterministik
    # bila referensi besar (kerja kd-tree terbatas, dinyatakan).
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
            # Tanpa ambang tetangga yang terhitung, dukungan tidak
            # terbukti: fail-closed, bukan lolos.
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
        reason = (f"referensi n={n} < {OOD_MIN_REFERENCE}: ambang p95 "
                  "tidak stabil, fail-closed")
        for c in cand:
            c["decision"] = "ABSTAIN_HUMAN_TRIAGE"
            if "reference_too_small" not in c["abstain_reasons"]:
                c["abstain_reasons"].append("reference_too_small")
    elif any(c["decision"] == "ABSTAIN_HUMAN_TRIAGE" for c in cand):
        status = "ABSTAIN_HUMAN_TRIAGE"
        reason = ("minimal satu kandidat melewati ambang centroid "
                  "p95 atau tanpa dukungan tetangga terdekat "
                  "(kekosongan antar-klaster termasuk)")
    else:
        status = "IN_DISTRIBUTION"
        reason = ("semua kandidat di dalam ambang centroid p95 dan "
                  "punya dukungan tetangga terdekat")
    return {"status": status, "reason": reason,
            "reference_n": n, "dim": dim,
            "threshold_p95": threshold,
            "nn_threshold_p95": nn_threshold,
            "nn_reference_used": len(nn_points),
            "nn_reference_subsampled": len(nn_points) < n,
            "centroid": centroid, "scale_std": scale,
            "candidates": cand,
            "caveat": ("Ambang p95 menandai ~5% referensi itu sendiri "
                       "sebagai OOD menurut konstruksi; syarat "
                       "tetangga terdekat menambah abstain pada "
                       "kandidat sah yang jarang. Fitur dan skalanya "
                       "tanggung jawab pemanggil.")}

def _proven_bad(s):
    """Batas sisi sebaliknya pun melewati ambang: terbukti buruk.

    Komponen F1 hanya bila denominator positif TP+FN >= 20
    (rezim decision-grade yang sama dengan syarat PASS):
    di rezim small_positive_count CI F1 undercover terukur
    sisi atas juga, sehingga F1-upper < 0,80 di sana BUKAN
    bukti buruk -- grid lebar 960 sel (prevalensi 0,01-0,05,
    sens 0,8-1,0, spec 0,99-0,999, n 30-100, F1 sejati
    0,80-0,89) memberi vonis terbukti-buruk palsu
    8,2-14,4% (nominal satu sisi 2,5%); dengan syarat
    denominator ini 0,0% pada sel yang sama (20.000
    ulangan/sel konfirmasi). Slice seperti itu
    INSUFFICIENT_DATA (tetap memblokir PASS), bukan FAIL.
    Komponen false-blocker CP eksak berlaku pada n berapa
    pun (error satu sisi <= 0,025 menurut konstruksi),
    termasuk slice/sel n < min.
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
    """(f1_ok, fb_ok, failure_kind) untuk satu slice/sel.

    failure_kind None bila lolos, "terbukti_buruk" bila batas
    sisi sebaliknya pun melewati ambang (F1 delta-upper /
    false-blocker CP-lower eksak; berlaku juga n < min),
    selain itu "belum_cukup_data" (termasuk metrik tak
    terukur). PASS tetap mensyaratkan n >= min di pemanggil.
    """
    # Denominator positif kecil: CI F1 undercover terukur di
    # rezim expected-TP kecil, jadi batas bawah nominal tidak
    # decision-grade -- belum cukup data, bukan PASS (dan bukan
    # FAIL kecuali terbukti buruk di bawah).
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
        raise InputError("input harus objek JSON")
    for k in payload:
        if k not in ("records", "reference_vectors",
                     "candidate_vectors"):
            raise InputError(f"kunci tak dikenal {k!r}")
    if "records" not in payload:
        raise InputError("kunci wajib hilang 'records'")
    records = _validate_records(payload["records"])
    has_ref = "reference_vectors" in payload
    has_cand = "candidate_vectors" in payload
    if has_ref != has_cand:
        raise InputError("reference_vectors dan candidate_vectors "
                         "harus diberikan berpasangan")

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
        # Kunci sort string eksplisit: language/root sudah
        # divalidasi string di _validate_records (tipe campuran
        # int/str ditolak rapi di sana), dan key=str(...) membuat
        # sort ini tidak pernah TypeError andaikan validasi
        # dilonggarkan kelak.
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
                               "slice terdaftar belum cukup data"
                               + (" dan metrik tak terukur"
                                  if entry["unmeasured"] else "")),
                })
            # Slice kecil teramati buruk (titik, bukan batas Wilson:
            # yang menghukum adalah pengamatan buruknya, bukan
            # sekadar ketidakpastian n kecil).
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
                # n<min tetapi batas membuktikan buruk: FAIL
                # terdaftar, bukan insufficient senyap.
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
                # False-blocker dinilai dari batas ATAS CP eksak,
                # bukan laju titik; tak terukur (tanpa kasus
                # bersih) bukan bukti <= ambang: gate tidak lolos.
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

    # Sel interaksi language x root: marginal yang lolos dapat
    # menyembunyikan satu sel buruk yang terdilusi di kedua
    # marginalnya. Ambang dan tripartisi sama persis dengan
    # slice marginal; sel hadir n<min = cakupan belum lengkap.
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
                           "sel language x root terdaftar belum "
                           "cukup data"
                           + (" dan metrik tak terukur"
                              if cell["unmeasured"] else "")),
            })
        if cell["incomplete"] and cell["proven_bad"]:
            # n<min tetapi batas membuktikan buruk (mis. sel
            # n=29 semua FN, F1 upper ~0,12): FAIL terdaftar
            # di failing/proven_bad, bukan insufficient senyap.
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
        # Belum terbukti lolos (batas Wilson belum cukup, metrik
        # tak terukur, sel interaksi gagal, slice/sel terdaftar
        # n<min, atau tidak ada slice ternilai): fail-closed
        # INSUFFICIENT_DATA, bukan PASS dan bukan vonis FAIL
        # judge buruk. Ambang 0.80/0.05 utuh; himpunan PASS
        # menyempit persis pada lubang interaksi/kelengkapan.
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
                "Slice marginal dan sel language x root yang "
                "hadir di records diperlakukan sebagai terdaftar: "
                "n<min memblokir PASS (INSUFFICIENT_DATA), "
                "kecuali batasnya terbukti buruk -- itu FAIL "
                "terdaftar proven_bad walau n<min. "
                "Slice/sel yang tidak hadir sama sekali tidak "
                "dinilai dan bukan bukti aman; PASS hanya "
                "menyatakan cakupan yang hadir ini."),
            "note": ("Gate memakai F1 delta-efektif-lower "
                     "(field f1_wilson_*95: Wilson atas trials "
                     "efektif delta-method) dan false-blocker "
                     "Clopper-Pearson-upper eksak mentah, bukan "
                     "nilai menyusut EB atau laju titik; PASS "
                     "mensyaratkan keduanya terbukti pada semua "
                     "slice marginal DAN semua sel language x "
                     "root (ambang 0.80/0.05 utuh), denominator "
                     "positif TP+FN >= 20 per slice/sel (rezim "
                     "expected-TP kecil undercover terukur), "
                     "plus cakupan lengkap (tidak ada slice/sel "
                     "terdaftar n<min). FAIL bila ada "
                     "slice/sel terbukti buruk (F1 delta-upper "
                     "< 0.80 dengan TP+FN >= 20, atau "
                     "false-blocker CP-lower > 0.05 eksak), "
                     "termasuk slice/sel n<min yang batasnya "
                     "membuktikan buruk; F1-upper < 0.80 pada "
                     "TP+FN < 20 bukan bukti (CI undercover "
                     "rezim itu) dan gagal lain = "
                     "INSUFFICIENT_DATA belum "
                     "cukup data; metrik mikro dan marginal yang "
                     "lolos tidak menutupi sel yang gagal/buruk/"
                     "belum lengkap. Denominator bersyarat: "
                     "coverage grid pada n slice/sel tetap, "
                     "positif ~ Binomial(n, prevalensi), "
                     "expected TP = n*prevalensi*sensitivitas; "
                     "denominator F1 2TP+FP+FN acak, denominator "
                     "false-blocker FP+TN bersyarat negatif "
                     "teramati."),
        },
        "ood_gate": None,
        "caveat": ("CI F1 adalah Wilson trials-efektif "
                   "delta-method (fallback pseudo-count di batas "
                   "F1=0/1), bukan interval eksak; slice/sel "
                   "berlabel f1_ci_regime=small_positive_count "
                   "(TP+FN<20) undercover terukur di rezim "
                   "expected-TP kecil dan tidak decision-grade. "
                   "False-blocker gate memakai Clopper-Pearson "
                   "eksak; field Wilson false-blocker hanya "
                   "pembanding. Ambang gate/bucket heuristik "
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

    check("bucket batas", bundle_bucket(0) == "small"
          and bundle_bucket(3999) == "small"
          and bundle_bucket(4000) == "medium"
          and bundle_bucket(15999) == "medium"
          and bundle_bucket(16000) == "large")
    # Wilson tangan: 90/100 lower ~0.8256
    check("Wilson lower tangan",
          abs(wilson_lower(90, 100) - 0.8256) < 0.001,
          wilson_lower(90, 100))
    check("Wilson monoton n",
          wilson_lower(9, 10) < wilson_lower(90, 100)
          < wilson_lower(900, 1000) < 0.9)
    check("Wilson trials 0", wilson_lower(0, 0) == 0.0
          and wilson_upper(0, 0) == 1.0)
    # CP eksak: nilai cocok biseksi CDF binomial eksak
    # (0/59 upper 0,060609; 0/189 upper 0,019329 < 0,02) dan
    # error satu sisi di ambang gate terjamin <= 0,025 --
    # Wilson di n=30 memberi P(lower>0,05|p=0,05)=0,061.
    check("CP upper eksak 0/59 dan 0/189",
          abs(cp_upper(0, 59) - 0.060609) < 1e-6
          and abs(cp_upper(0, 189) - 0.019329) < 1e-6
          and cp_lower(0, 100) == 0.0 and cp_upper(100, 100) == 1.0
          and cp_lower(10, 100) < 0.1 < cp_upper(10, 100))
    # Regresi coverage F1: pseudo-count undercover (0,918-0,946
    # dua sisi pada grid simulasi); delta-efektif harus LEBIH
    # LEBAR dari pseudo di rezim interior (TP terhitung dua kali
    # di pseudo menggelembungkan trials) dan tetap memuat F1.
    _lo, _hi = f1_ci95(350, 30, 150, 470)
    _plo = wilson_lower(700, 880)
    _phi = wilson_upper(700, 880)
    check("F1 delta-efektif lebih lebar dari pseudo-count",
          _lo < _plo and _hi > _phi and _lo < 700 / 880 < _hi,
          (_lo, _hi, _plo, _phi))
    # Batas F1=1/0: fallback pseudo, slice sempurna n kecil
    # tetap lower < 1 (dihukum ketidakpastian), F1=0 upper > 0.
    check("F1 batas fallback pseudo",
          f1_ci95(10, 0, 0, 20)[0] == wilson_lower(20, 20)
          and f1_ci95(10, 0, 0, 20)[0] < 1.0
          and f1_ci95(0, 5, 5, 20)[1] == wilson_upper(0, 10)
          and f1_ci95(0, 0, 0, 30) == (None, None))

    # Slice sparse menyusut ke rata-rata dimensi: banyak slice
    # homogen F1~0.9 + satu slice sparse 0 benar dari pseudo 2.
    records = []
    for i in range(8):
        records += _bulk(f"lang{i}", 1000, "rootA",
                         tp=45, fp=5, fn=5, tn=45)
    records += _bulk("sparse", 1000, "rootA", tp=0, fp=1, fn=1, tn=0)
    out = evaluate({"records": records})
    sparse = out["dimensions"]["language"]["slices"]["sparse"]
    big = out["dimensions"]["language"]["slices"]["lang0"]
    check("sparse F1 mentah 0", sparse["f1"] == 0.0, sparse)
    check("sparse menyusut naik ke arah mu",
          sparse["f1_shrunk_eb"] is not None
          and 0.3 < sparse["f1_shrunk_eb"] < 0.9, sparse)
    check("slice besar nyaris tak berubah oleh shrinkage",
          abs(big["f1_shrunk_eb"] - big["f1"]) < 0.02, big)
    # Sparse n=2 F1=0 upper pseudo ~0,66 < 0,80 TETAPI
    # denominator positif TP+FN=1 < 20: CI rezim itu
    # undercover sisi atas (vonis terbukti-buruk palsu
    # 8,2-14,4% grid prevalensi rendah), jadi bukan bukti
    # buruk -- belum cukup data, tetap bukan gate lolos.
    check("sparse n<30 pos<20 belum cukup data, bukan terbukti",
          sparse["gate_evaluated"] is False
          and sparse["proven_bad"] is False
          and sparse["gate_pass"] is None
          and sparse["incomplete"] is True
          and sparse["gate_failure_kind"] is None)

    # Worst-slice gagal walau mikro bagus: slice besar nyaris
    # sempurna + slice medium n=40 buruk.
    records = (_bulk("good", 1000, "rootA", tp=450, fp=5, fn=5, tn=540)
               + _bulk("bad", 1000, "rootA", tp=10, fp=10, fn=10, tn=10))
    out = evaluate({"records": records})
    check("mikro bagus", out["micro"]["f1"] > 0.95, out["micro"])
    check("worst-slice FAIL walau mikro bagus",
          out["worst_slice_gate"]["status"] == "FAIL", out)
    check("slice gagal teridentifikasi",
          any(f["slice"] == "bad"
              for f in out["worst_slice_gate"]["failing_slices"]))

    # False-blocker saja menggagalkan: F1 tinggi tapi FP banyak
    # relatif TN sedikit.
    records = _bulk("x", 1000, "r", tp=200, fp=20, fn=0, tn=80)
    out = evaluate({"records": records})
    lang_x = out["dimensions"]["language"]["slices"]["x"]
    check("fb rate hitung", abs(lang_x["false_blocker_rate"] - 0.2) < 1e-12)
    check("gate gagal karena false-blocker",
          out["worst_slice_gate"]["status"] == "FAIL"
          and any(not f["false_blocker_ok"]
                  for f in out["worst_slice_gate"]["failing_slices"]))

    # Semua slice kecil -> INSUFFICIENT_DATA, bukan PASS.
    out = evaluate({"records": _bulk("x", 1000, "r", 5, 0, 0, 5)})
    check("insufficient data bukan pass",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA")

    # Regresi EGM: false-blocker dinilai batas atas CP eksak, bukan
    # laju titik. 5/215 = 0.023 titik lolos 0.05, tetapi batas
    # atas 0.053 > 0.05 -> tidak PASS walau F1 lolos. Regresi
    # kalibrasi: itu belum cukup data (batas bawah CP jauh
    # di bawah 0.05), BUKAN FAIL terbukti buruk.
    records = _bulk("a", 1000, "r1", tp=180, fp=5, fn=5, tn=210)
    out = evaluate({"records": records})
    check("false-blocker CP upper: belum cukup data, bukan FAIL",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and out["worst_slice_gate"]["proven_bad_slices"] == []
          and any(f["f1_ok"] and not f["false_blocker_ok"]
                  and f["failure_kind"] == "belum_cukup_data"
                  and f["false_blocker_rate"] <= 0.05
                  < f["false_blocker_wilson_upper95"]
                  and f["false_blocker_wilson_lower95"] <= 0.05
                  for f in out["worst_slice_gate"]["failing_slices"]),
          out["worst_slice_gate"])

    # Slice sehat besar -> PASS (fp cukup sedikit sehingga batas
    # atas CP pun <= 0.05).
    records = (_bulk("a", 1000, "r1", tp=180, fp=2, fn=5, tn=213)
               + _bulk("b", 20000, "r2", tp=180, fp=2, fn=5, tn=213))
    out = evaluate({"records": records})
    check("gate PASS slice sehat",
          out["worst_slice_gate"]["status"] == "PASS",
          out["worst_slice_gate"])

    # Regresi EGM ronde2: slice n=29 semua salah batasnya
    # terbukti buruk (F1 upper ~0,12) -- FAIL terdaftar
    # proven_bad, bukan sekadar INSUFFICIENT_DATA.
    records = (_bulk("good", 1000, "rootA", tp=450, fp=2, fn=5,
                     tn=543)
               + _bulk("bad29", 1000, "rootA", tp=0, fp=15, fn=14,
                       tn=0))
    out = evaluate({"records": records})
    check("slice n=29 semua salah FAIL proven_bad terdaftar",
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
    check("slice kecil buruk ditandai per-slice",
          bad29["gate_evaluated"] is False
          and bad29["proven_bad"] is True
          and bad29["gate_pass"] is False
          and bad29["small_slice_observed_bad"] is True
          and bool(bad29["small_slice_bad_reasons"]), bad29)
    # B3 ronde2 pemecah sel: sel a/r2 n=29 semua FN (F1 upper
    # ~0,12) di samping sel sehat besar -- dulu INSUFFICIENT
    # dan tidak di daftar gagal; kini FAIL + proven_bad_cells.
    records = (_bulk("a", 1000, "r1", tp=450, fp=2, fn=5,
                     tn=543)
               + _bulk("a", 1000, "r2", tp=0, fp=0, fn=29, tn=0)
               + _bulk("b", 1000, "r1", tp=450, fp=2, fn=5,
                       tn=543)
               + _bulk("b", 1000, "r2", tp=450, fp=2, fn=5,
                       tn=543))
    out = evaluate({"records": records})
    _gate = out["worst_slice_gate"]
    check("sel n=29 semua FN FAIL proven_bad_cells terdaftar",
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
    # Kelengkapan: slice kecil teramati baik tetap belum cukup
    # data untuk PASS (n<30 terdaftar), bukan lolos diam-diam.
    records = (_bulk("good", 1000, "rootA", tp=450, fp=2, fn=5,
                     tn=543)
               + _bulk("smallgood", 1000, "rootA", tp=14, fp=0,
                       fn=0, tn=15))
    out = evaluate({"records": records})
    check("slice kecil teramati baik: INSUFFICIENT_DATA kelengkapan",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and out["worst_slice_gate"]["coverage_complete"] is False
          and any(b["dimension"] == "language"
                  and b["slice"] == "smallgood" and b["n"] == 29
                  for b in out["worst_slice_gate"]
                  ["incomplete_slices"]),
          out["worst_slice_gate"])
    # Lubang kelengkapan terukur: 20 bahasa n=29 semua TN (F1 tak
    # terukur, nol bukti positif) di samping basis sehat dulu
    # tetap PASS; sekarang INSUFFICIENT_DATA dan terdaftar.
    records = _bulk("good", 1000, "rootA", tp=450, fp=2, fn=5,
                    tn=543)
    for i in range(20):
        records += _bulk(f"tn{i}", 1000, "rootA", tp=0, fp=0,
                         fn=0, tn=29)
    out = evaluate({"records": records})
    _inc_lang = [b for b in out["worst_slice_gate"]
                 ["incomplete_slices"]
                 if b["dimension"] == "language"]
    check("20 bahasa n=29 semua TN memblokir PASS (tak terukur)",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and len(_inc_lang) == 20
          and all(b["unmeasured"] and b["f1"] is None
                  for b in _inc_lang),
          out["worst_slice_gate"])
    # Sel interaksi buruk terdilusi marginal: 8 sel n=1200, satu
    # sel (L0,r0) F1 titik 0,795/fb 0,06, sisanya sangat bagus.
    # Kedua marginal sel itu lolos, gate sel tidak boleh PASS.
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
    check("sel buruk terdilusi marginal: tidak PASS, sel terdaftar",
          _gate["status"] == "INSUFFICIENT_DATA"
          and out["dimensions"]["language"]["slices"]["L0"]
          ["gate_pass"] is True
          and out["dimensions"]["root"]["slices"]["r0"]
          ["gate_pass"] is True
          and any(c["language"] == "L0" and c["root"] == "r0"
                  for c in _gate["failing_cells"]),
          _gate)
    # Kontrol homogen bagus: 8 sel n=1200 (sens 0,85/spec 0,98
    # deterministik) tetap PASS, cakupan lengkap.
    records = []
    for li in range(4):
        for root, tok in (("r0", 1000), ("r1", 20000)):
            records += _bulk(f"L{li}", tok, root, tp=510, fp=12,
                             fn=90, tn=588)
    out = evaluate({"records": records})
    check("kontrol homogen bagus sel besar tetap PASS",
          out["worst_slice_gate"]["status"] == "PASS"
          and out["worst_slice_gate"]["cells_evaluated"] == 8
          and out["worst_slice_gate"]["coverage_complete"] is True,
          out["worst_slice_gate"])
    # Sel n<30 walau semua marginal n>=30: a/r2 kecil, marginal
    # bahasa a dan root r2 besar lewat sel lain.
    records = (_bulk("a", 1000, "r1", tp=450, fp=2, fn=5, tn=543)
               + _bulk("a", 1000, "r2", tp=14, fp=0, fn=0, tn=15)
               + _bulk("b", 1000, "r2", tp=450, fp=2, fn=5,
                       tn=543))
    out = evaluate({"records": records})
    check("sel n=29 walau marginal besar: INSUFFICIENT_DATA",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and out["worst_slice_gate"]["incomplete_slices"] == []
          and any(c["language"] == "a" and c["root"] == "r2"
                  and c["n"] == 29
                  for c in out["worst_slice_gate"]
                  ["incomplete_cells"]),
          out["worst_slice_gate"])
    # Terbukti buruk didahulukan atas kelengkapan belum lengkap.
    records = (_bulk("bad", 1000, "r1", tp=10, fp=10, fn=10, tn=70)
               + _bulk("tn29", 1000, "r1", tp=0, fp=0, fn=0, tn=29))
    out = evaluate({"records": records})
    check("terbukti buruk + belum lengkap: FAIL menang",
          out["worst_slice_gate"]["status"] == "FAIL"
          and out["worst_slice_gate"]["coverage_complete"] is False,
          out["worst_slice_gate"])

    # Semua TN: F1 tak terdefinisi, fb=0, tidak crash.
    out = evaluate({"records": _bulk("x", 1000, "r", 0, 0, 0, 50)})
    sx = out["dimensions"]["language"]["slices"]["x"]
    check("semua TN F1 null fb 0", sx["f1"] is None
          and sx["false_blocker_rate"] == 0.0
          and sx["f1_shrunk_eb"] is None, sx)

    # OOD: referensi gugus rapat, kandidat dekat vs jauh.
    reference = [[float(i % 5), float(i % 3)] for i in range(100)]
    out = evaluate({
        "records": _bulk("a", 1000, "r", 40, 1, 1, 58),
        "reference_vectors": reference,
        "candidate_vectors": [[2.0, 1.0], [100.0, 100.0]]})
    cand = out["ood_gate"]["candidates"]
    check("OOD dekat lolos", cand[0]["decision"] == "IN_DISTRIBUTION",
          out["ood_gate"])
    check("OOD jauh abstain",
          cand[1]["decision"] == "ABSTAIN_HUMAN_TRIAGE")
    check("OOD status abstain",
          out["ood_gate"]["status"] == "ABSTAIN_HUMAN_TRIAGE")
    # Referensi terlalu kecil -> fail-closed walau kandidat dekat.
    small = ood_gate([[0.0], [1.0], [2.0]], [[1.0]])
    check("OOD referensi kecil fail-closed",
          small["status"] == "HUMAN_TRIAGE"
          and small["candidates"][0]["decision"]
          == "ABSTAIN_HUMAN_TRIAGE", small)
    # Dimensi konstan (std 0) tidak membagi nol.
    const = ood_gate([[1.0, float(i)] for i in range(50)],
                     [[1.0, 25.0], [5.0, 25.0]])
    check("OOD std nol aman",
          const["candidates"][0]["decision"] == "IN_DISTRIBUTION"
          and const["candidates"][1]["decision"]
          == "ABSTAIN_HUMAN_TRIAGE", const)

    # False-blocker tak terukur (semua TP) tidak meloloskan gate,
    # tetapi juga bukan terbukti buruk: belum cukup data.
    out = evaluate({"records": _bulk("a", 1000, "r", 100, 0, 0, 0)})
    check("fb tak terukur: INSUFFICIENT_DATA, bukan PASS/FAIL",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and any(not f["false_blocker_ok"]
                  and f["failure_kind"] == "belum_cukup_data"
                  for f in out["worst_slice_gate"]["failing_slices"]))

    # Tripartisi kalibrasi: judge titik-bagus n kecil (F1 0.938,
    # fb titik 0.02, batas CP belum membuktikan fb <= 0.05)
    # -> INSUFFICIENT_DATA; slice terbukti buruk (F1 delta-upper
    # < 0.80) -> FAIL; campuran keduanya -> FAIL didahulukan.
    out = evaluate({"records": _bulk("a", 1000, "r", tp=45, fp=1,
                                     fn=5, tn=49)})
    check("titik bagus n kecil: belum cukup data, bukan FAIL",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and out["worst_slice_gate"]["proven_bad_slices"] == []
          and bool(out["worst_slice_gate"]
                   ["insufficient_evidence_slices"]),
          out["worst_slice_gate"])
    out = evaluate({"records": _bulk("a", 1000, "r", tp=10, fp=10,
                                     fn=10, tn=70)})
    check("terbukti buruk: FAIL dengan failure_kind",
          out["worst_slice_gate"]["status"] == "FAIL"
          and any(f["failure_kind"] == "terbukti_buruk"
                  and f["f1_wilson_upper95"] < F1_LOWER_MIN
                  for f in out["worst_slice_gate"]
                  ["proven_bad_slices"]),
          out["worst_slice_gate"])
    records = (_bulk("good", 1000, "r1", tp=45, fp=1, fn=5, tn=49)
               + _bulk("bad", 1000, "r1", tp=10, fp=10, fn=10, tn=70))
    out = evaluate({"records": records})
    check("campuran terbukti buruk + belum cukup: FAIL menang",
          out["worst_slice_gate"]["status"] == "FAIL"
          and bool(out["worst_slice_gate"]["proven_bad_slices"]),
          out["worst_slice_gate"])
    # Kandidat OOD kosong bukan IN_DISTRIBUTION.
    check("OOD kandidat kosong triase",
          ood_gate([[float(i)] for i in range(30)], [])["status"]
          == "HUMAN_TRIAGE")
    # Regresi EGM: kandidat di kekosongan antar-klaster lolos
    # centroid (jarak ~0) tetapi tanpa tetangga dekat -> abstain.
    ref_clusters = ([[-10.0 + i * 0.02] for i in range(50)]
                    + [[10.0 + i * 0.02] for i in range(50)])
    void = ood_gate(ref_clusters, [[0.0], [-9.51]])
    check("OOD kekosongan antar-klaster abstain via tetangga",
          void["candidates"][0]["decision"]
          == "ABSTAIN_HUMAN_TRIAGE"
          and "nearest_neighbor_support"
          in void["candidates"][0]["abstain_reasons"]
          and void["candidates"][0]["distance"]
          <= void["threshold_p95"], void)
    check("OOD kandidat di dalam klaster lolos",
          void["candidates"][1]["decision"] == "IN_DISTRIBUTION",
          void)
    check("OOD ambang tetangga terhitung",
          void["nn_threshold_p95"] is not None
          and void["nn_reference_used"] == 100
          and void["nn_reference_subsampled"] is False, void)
    # Referensi besar: subsample tetangga deterministik dinyatakan.
    big_ref = [[float(i % 97), float(i % 89)] for i in range(3000)]
    big = ood_gate(big_ref, [[10.0, 10.0]])
    check("OOD subsample tetangga dinyatakan",
          big["nn_reference_used"] == OOD_NN_MAX_REFERENCE
          and big["nn_reference_subsampled"] is True, big)

    # B4: prevalensi rendah denominator positif kecil -- slice
    # sempurna TP=12/TN=988 batas bawah nominal 0,862 dan CP
    # false-blocker lolos, dulu PASS; kini label rezim
    # small_positive_count + INSUFFICIENT_DATA (CI F1
    # undercover terukur di rezim expected-TP kecil).
    # Regresi grid lebar: slice prevalensi rendah TP+FN<20
    # dengan F1-upper < 0,80 bukan FAIL terbukti buruk
    # (upper undercover rezim small_positive_count);
    # INSUFFICIENT_DATA yang memblokir PASS. Kontrol:
    # denominator positif >= 20 semua FN tetap FAIL.
    out = evaluate({"records": _bulk("a", 1000, "r", tp=0, fp=1,
                                     fn=9, tn=90)})
    check("pos<20 F1-upper<0,80 insufficient bukan FAIL",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and out["worst_slice_gate"]["proven_bad_slices"] == [],
          out["worst_slice_gate"])
    out = evaluate({"records": _bulk("a", 1000, "r", tp=0, fp=0,
                                     fn=25, tn=75)})
    check("pos>=20 semua FN tetap FAIL terbukti buruk",
          out["worst_slice_gate"]["status"] == "FAIL"
          and bool(out["worst_slice_gate"]["proven_bad_slices"]),
          out["worst_slice_gate"])
    # Wilson batas eksak (bukan 0,9999999999999999).
    check("wilson batas 0/1 eksak",
          wilson_upper(44, 44) == 1.0
          and wilson_lower(0, 44) == 0.0
          and f1_ci95(44, 0, 0, 56)[1] == 1.0)
    out = evaluate({"records": _bulk("a", 1000, "r", tp=12, fp=0,
                                     fn=0, tn=988)})
    _micro = out["micro"]
    check("B4 denominator positif kecil insufficient + label rezim",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and _micro["f1_ci_regime"] == "small_positive_count"
          and _micro["positive_count"] == 12
          and _micro["f1_ci_decision_grade"] is False
          and _micro["f1_wilson_lower95"] >= F1_LOWER_MIN
          and any(f["f1_ci_regime"] == "small_positive_count"
                  and f["failure_kind"] == "belum_cukup_data"
                  for f in out["worst_slice_gate"]
                  ["failing_slices"]), out["worst_slice_gate"])
    # Teks JSON tidak basi: gate CP/delta, bukan Wilson-upper /
    # pseudo-count; denominator bersyarat dinyatakan.
    _note = out["worst_slice_gate"]["note"]
    check("teks JSON gate CP/delta + denominator bersyarat",
          "Clopper-Pearson" in _note
          and "delta-efektif" in _note
          and "expected TP" in _note
          and "false-blocker Wilson-upper" not in _note
          and "delta-method" in out["caveat"]
          and "pseudo-count (sukses=2TP" not in out["caveat"],
          (_note, out["caveat"]))
    # API internal input tak valid = InputError (ValueError)
    # jelas, bukan crash aritmetika / angka senyap.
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
            raise AssertionError("API internal tak valid lolos")
    checks.append("f1_ci95/cp/wilson input tak valid InputError")

    # Input rusak.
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
            raise AssertionError(f"input rusak lolos: {bad!r}")
    checks.append("input rusak ditolak")
    # M3 EGM: language/root tipe campuran int/str tidak boleh
    # crash sort slice/sel (TypeError) -- ditolak rapi sebagai
    # InputError oleh validasi string, untuk kedua field dan
    # kedua urutan campuran.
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
                f"tipe campuran lolos: {_bad_mix!r}")
    checks.append("language/root int-str campuran ditolak rapi")
    try:
        load_json('{"records":[],"records":[]}')
    except InputError:
        checks.append("JSON duplikat ditolak")
    else:
        raise AssertionError("JSON duplikat lolos")

    print(f"self-test: OK (domain_shift: {len(checks)} pemeriksaan — "
          "strata, Wilson, shrinkage EB, worst-slice, OOD, input rusak)")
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
        print(f"error: tidak bisa membaca input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2,
                     allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
