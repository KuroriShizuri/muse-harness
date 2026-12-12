#!/usr/bin/env python3
"""Gate pergeseran domain per-slice + OOD, stdlib saja.

Tiga bagian, semuanya komputasi lokal atas input yang diberikan;
modul ini tidak memanggil judge dan tidak menyimpan state:

(a) Strata: record berlabel diiris menurut tiga dimensi --
    `language`, ukuran bundle (`bundle_tokens` -> bucket
    small < 4000, medium 4000..15999, large >= 16000; ambang
    heuristik internal), dan `root` (akar paket/modul asal).
    Per slice: n, TP/FP/FN/TN (kelas positif = cacat/blocker),
    presisi, recall, F1, laju false-blocker FP/(FP+TN), dan batas
    bawah Wilson 95% untuk F1. Wilson di sini pseudo-count:
    sukses = 2TP, percobaan = 2TP+FP+FN, sehingga p = F1 persis.
    Itu BUKAN interval eksak untuk F1 (TP terhitung dua kali dan
    FP/FN tidak independen); ia dipakai sebagai batas bawah
    konservatif yang monoton terhadap n, dan dinyatakan apa adanya.

(b) Shrinkage hierarchical beta-binomial empirical-Bayes untuk
    slice sparse: di dalam tiap dimensi, prior Beta(alpha, beta)
    diestimasi method-of-moments dari slice-slice dimensi itu
    (rata-rata gabungan mu; varians antar-slice dikurangi varians
    sampling rata-rata; kappa = alpha+beta diklamp 2..200).
    Estimasi menyusut slice = (sukses + alpha)/(percobaan + kappa)
    dengan sukses/percobaan pseudo-count F1 yang sama. Slice kecil
    ditarik ke rata-rata dimensi; slice besar nyaris tidak berubah.
    Shrinkage TIDAK dipakai untuk meloloskan gate -- gate memakai
    batas bawah Wilson mentah, supaya slice sparse yang buruk
    tidak disembunyikan prior. Nilai menyusut hanya untuk membaca
    slice sparse tanpa over-reaksi pada 0/2 atau 2/2.

(c) Gate slice terburuk + OOD:
    - Worst-slice: slice n >= 30 dinilai penuh; lolos bila SEMUA
      slice yang dinilai punya F1 Wilson-lower >= 0.80 DAN batas
      ATAS Wilson false-blocker <= 0.05 (bukan laju titik: laju
      titik 0.023 dari 5/215 masih konsisten dengan laju sejati
      > 0.05, batas atasnya 0.053). Status tidak-lolos dibedakan:
      FAIL hanya bila ada slice TERBUKTI buruk (batas Wilson sisi
      sebaliknya pun melewati ambang: F1 Wilson-upper < 0.80 atau
      false-blocker Wilson-lower > 0.05); slice yang titiknya
      lolos tetapi batasnya belum membuktikan (atau metrik tak
      terukur: tanpa kasus positif/bersih) adalah
      INSUFFICIENT_DATA "belum cukup data", bukan vonis judge
      buruk. Ambang kebijakan 0.80/0.05 tidak berubah dan himpunan
      PASS identik persis -- yang berubah hanya label non-PASS,
      karena gate lama memvonis FAIL judge homogen bagus pada
      hampir semua n realistis (batas atas Wilson false-blocker
      <= 0.05 mustahil dibuktikan pada n kecil). Slice n < 30 tidak dinilai
      penuh, TETAPI slice kecil yang TERAMATI buruk (F1 titik
      < 0.80 atau false-blocker titik > 0.05, mis. n=29 semua
      salah) memblokir PASS menjadi INSUFFICIENT_DATA fail-closed:
      n=29 semua salah bukan "belum cukup data untuk peduli",
      itu bukti buruk yang belum cukup untuk vonis FAIL formal.
      Slice kecil teramati baik tidak memblokir. Bila tidak ada
      slice n >= 30, hasilnya INSUFFICIENT_DATA (bukan lolos).
      Metrik mikro keseluruhan dilaporkan tetapi tidak bisa
      menutupi slice gagal/buruk.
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


def wilson_lower(successes, trials, z=Z95):
    if trials <= 0:
        return 0.0
    p = successes / trials
    denom = 1.0 + z * z / trials
    centre = (p + z * z / (2.0 * trials)) / denom
    half = (z * math.sqrt(p * (1.0 - p) / trials
                          + z * z / (4.0 * trials * trials)) / denom)
    return max(0.0, centre - half)


def wilson_upper(successes, trials, z=Z95):
    if trials <= 0:
        return 1.0
    p = successes / trials
    denom = 1.0 + z * z / trials
    centre = (p + z * z / (2.0 * trials)) / denom
    half = (z * math.sqrt(p * (1.0 - p) / trials
                          + z * z / (4.0 * trials * trials)) / denom)
    return min(1.0, centre + half)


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
    fb_denom = fp + tn
    return {
        "n": len(records), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": precision, "recall": recall, "f1": f1,
        "f1_wilson_lower95": (wilson_lower(pseudo_s, pseudo_m)
                              if pseudo_m else None),
        "f1_wilson_upper95": (wilson_upper(pseudo_s, pseudo_m)
                              if pseudo_m else None),
        "false_blocker_rate": (fp / fb_denom if fb_denom else None),
        "false_blocker_wilson_upper95": (
            wilson_upper(fp, fb_denom) if fb_denom else None),
        "false_blocker_wilson_lower95": (
            wilson_lower(fp, fb_denom) if fb_denom else None),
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
    evaluated = 0
    for dim_name, key_fn in dimensions.items():
        groups = {}
        for r in records:
            groups.setdefault(key_fn(r), []).append(r)
        stats = {k: _slice_stats(v) for k, v in sorted(groups.items())}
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
            entry["gate_pass"] = None
            entry["gate_failure_kind"] = None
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
            if entry["gate_evaluated"]:
                evaluated += 1
                f1_ok = (s["f1_wilson_lower95"] is not None
                         and s["f1_wilson_lower95"] >= F1_LOWER_MIN)
                # False-blocker dinilai dari batas ATAS Wilson,
                # bukan laju titik; tak terukur (tanpa kasus
                # bersih) bukan bukti <= ambang: gate tidak lolos.
                fb_ok = (s["false_blocker_wilson_upper95"] is not None
                         and s["false_blocker_wilson_upper95"]
                         <= FALSE_BLOCKER_MAX)
                entry["gate_pass"] = bool(f1_ok and fb_ok)
                # Terbukti buruk = batas Wilson sisi sebaliknya
                # pun melewati ambang (bahkan batas optimistisnya
                # buruk). Gagal tanpa itu = belum cukup data untuk
                # membuktikan lolos, bukan vonis buruk. Metrik tak
                # terukur (None) tidak pernah terbukti buruk.
                proven_bad = (
                    (s["f1_wilson_upper95"] is not None
                     and s["f1_wilson_upper95"] < F1_LOWER_MIN)
                    or (s["false_blocker_wilson_lower95"] is not None
                        and s["false_blocker_wilson_lower95"]
                        > FALSE_BLOCKER_MAX))
                entry["gate_failure_kind"] = (
                    None if entry["gate_pass"] else
                    "terbukti_buruk" if proven_bad
                    else "belum_cukup_data")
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

    micro = _slice_stats(records)
    micro_out = {k: v for k, v in micro.items()
                 if not k.startswith("_")}
    proven_bad_slices = [f for f in failing
                         if f["failure_kind"] == "terbukti_buruk"]
    insufficient_slices = [f for f in failing
                           if f["failure_kind"] == "belum_cukup_data"]
    if proven_bad_slices:
        gate_status = "FAIL"
    elif failing or evaluated == 0 or small_bad:
        # Belum terbukti lolos (batas Wilson belum cukup, metrik
        # tak terukur, slice kecil teramati buruk, atau tidak ada
        # slice ternilai): fail-closed INSUFFICIENT_DATA, bukan
        # PASS dan bukan vonis FAIL judge buruk. Himpunan PASS
        # identik dengan gate lama; ambang 0.80/0.05 utuh.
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
            "note": ("Gate memakai F1 Wilson-lower dan false-blocker "
                     "Wilson-upper mentah, bukan nilai menyusut EB "
                     "atau laju titik; PASS mensyaratkan keduanya "
                     "terbukti (ambang 0.80/0.05 utuh). FAIL hanya "
                     "bila ada slice terbukti buruk (F1 Wilson-upper "
                     "< 0.80 atau false-blocker Wilson-lower > "
                     "0.05); gagal lain = INSUFFICIENT_DATA belum "
                     "cukup data, termasuk slice n<min teramati "
                     "buruk yang memblokir PASS fail-closed; "
                     "metrik mikro tidak menutupi slice yang "
                     "gagal/buruk."),
        },
        "ood_gate": None,
        "caveat": ("Wilson F1 adalah pseudo-count (sukses=2TP, "
                   "percobaan=2TP+FP+FN), bukan interval eksak. "
                   "Ambang gate/bucket heuristik internal."),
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
    check("sparse n<30 tidak dinilai gate",
          sparse["gate_evaluated"] is False
          and sparse["gate_pass"] is None)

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

    # Regresi EGM: false-blocker dinilai batas atas Wilson, bukan
    # laju titik. 5/215 = 0.023 titik lolos 0.05, tetapi batas
    # atas 0.053 > 0.05 -> tidak PASS walau F1 lolos. Regresi
    # kalibrasi: itu belum cukup data (batas bawah Wilson jauh
    # di bawah 0.05), BUKAN FAIL terbukti buruk.
    records = _bulk("a", 1000, "r1", tp=180, fp=5, fn=5, tn=210)
    out = evaluate({"records": records})
    check("false-blocker Wilson upper: belum cukup data, bukan FAIL",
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
    # atas Wilson pun <= 0.05).
    records = (_bulk("a", 1000, "r1", tp=180, fp=2, fn=5, tn=213)
               + _bulk("b", 20000, "r2", tp=180, fp=2, fn=5, tn=213))
    out = evaluate({"records": records})
    check("gate PASS slice sehat",
          out["worst_slice_gate"]["status"] == "PASS",
          out["worst_slice_gate"])

    # Regresi EGM: slice n=29 semua salah di samping slice sehat
    # besar tidak boleh PASS; fail-closed INSUFFICIENT_DATA.
    records = (_bulk("good", 1000, "rootA", tp=450, fp=2, fn=5,
                     tn=543)
               + _bulk("bad29", 1000, "rootA", tp=0, fp=15, fn=14,
                       tn=0))
    out = evaluate({"records": records})
    check("slice n=29 semua salah memblokir PASS",
          out["worst_slice_gate"]["status"] == "INSUFFICIENT_DATA"
          and any(b["slice"] == "bad29" and b["n"] == 29
                  for b in out["worst_slice_gate"]
                  ["small_bad_slices"]),
          out["worst_slice_gate"])
    bad29 = out["dimensions"]["language"]["slices"]["bad29"]
    check("slice kecil buruk ditandai per-slice",
          bad29["gate_evaluated"] is False
          and bad29["small_slice_observed_bad"] is True
          and bool(bad29["small_slice_bad_reasons"]), bad29)
    # Slice kecil teramati baik tidak memblokir PASS.
    records = (_bulk("good", 1000, "rootA", tp=450, fp=2, fn=5,
                     tn=543)
               + _bulk("smallgood", 1000, "rootA", tp=14, fp=0,
                       fn=0, tn=15))
    out = evaluate({"records": records})
    check("slice kecil teramati baik tidak memblokir PASS",
          out["worst_slice_gate"]["status"] == "PASS",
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
    # fb titik 0.02, batas Wilson belum membuktikan fb <= 0.05)
    # -> INSUFFICIENT_DATA; slice terbukti buruk (F1 Wilson-upper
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
