#!/usr/bin/env python3
"""Pemantauan laju verdict + skor tren + log override (judge-harness v1.3).

Tiga hal, semuanya membaca runs/runs.jsonl (tidak pernah mengubahnya):

1. Laju verdict (rubrik §7): % VALID / TIDAK VALID / UNCLEAR dari
   VALIDASI judge dalam 30 hari terakhir (jendela berakhir di timestamp
   validasi terbaru di log — deterministik, bisa diuji). Satu validasi =
   satu entri laju: run N=1 (baris kind "run" tanpa n3_group) dihitung
   per baris; grup N=3 dihitung SATU kali lewat baris ringkasan
   n3-summary (verdict final) — tiga sub-run-nya bukan tiga validasi
   (T-13: menghitung ketiganya condong ke validasi berisiko tinggi).
   Grup N=3 tanpa ringkasan dikeluarkan dari laju dan dihitung terpisah
   (n3_tanpa_ringkasan); ringkasan tanpa sub-run di log ini juga
   dikeluarkan. Bila n >= 5 dan laju TIDAK VALID <5% atau >95% ->
   peringatan "mencurigakan, kalibrasi mungkin bergeser" (mendekati 0%
   atau 100% patut dicurigai). Bila n < 5 -> "sampel terlalu kecil,
   laju tidak bisa dinilai". Baris kind "preflight-fail" (TIDAK VALID
   otomatis, bukan verdict judge), "n3-summary" tanpa grup, dan
   "backend-gagal" (kegagalan infrastruktur, bukan verdict — T-13)
   TIDAK masuk hitungan laju judge — semuanya dilaporkan terpisah.
   Tren skor tetap per-run (bukan per-validasi) — didokumentasikan.
2. Skor tren (bukan verdict): tiap run bernilai
   skor = 100 - 25*pemblokir - 10*dokumen - 3*minor, dibatasi 0..100.
   Skor rata-rata per bulan (YYYY-MM) + delta vs bulan sebelumnya
   (naik/turun). Rumus ini TIDAK PERNAH menentukan verdict — aturan
   "0 pemblokir = VALID" tetap menjadi gerbang (pola kriteria biner rec b:
   skor rata-rata menyembunyikan satu pemblokir). Run log lama tanpa
   severity_counts (sebelum v1.3) tidak punya skor — dicatat "tanpa
   rincian keparahan" dan tidak masuk tren (bukan ditebak).
3. Log override manusia: `monitor.py --override` mencatat override ke
   runs/overrides.jsonl — TIDAK PERNAH mengubah baris runs.jsonl yang
   sudah ada. Override yang dicatat: run_id, verdict lama, verdict
   baru, alasan, siapa. Validasi: run_id harus ada di log (cocok dengan
   field run_id ATAU ts — log lama tidak punya run_id), verdict baru
   harus VALID/TIDAK VALID/UNCLEAR, bila --old-verdict diberi harus
   cocok dengan verdict tercatat (mencegah override pada run yang salah).
   F-4 (v1.4 fix12c): bila --overrides TIDAK diberikan, berkas
   overrides mengikuti direktori --log (bukan default di samping
   skrip) — override untuk log scratch TIDAK BOLEH mendarat di
   runs/overrides.jsonl kanonis. Bila --log juga tidak diberikan
   (log kanonis), dipakai default lama runs/overrides.jsonl. --overrides
   yang diberikan eksplisit selalu menang.
4. Skor kepercayaan agen (§17.6, KERANGKA Q6 ronde 8 — ambang DITUNDA):
   `monitor.py --agent` membaca runs/agent_claims.jsonl (jejak TERPISAH
   dari laju verdict judge): presisi = BERTAHAN / (BERTAHAN + DIBANTAH)
   atas 20 klaim yang paling akhir DITUTUP (urut ditutup_ts — D-8 fix4:
   urutan berkas adalah urutan tambah, bukan urutan penutupan) +
   batas bawah Wilson 95%, celah = CELAH_CAKUPAN dalam 20 klaim yang
   paling akhir ditutup itu / jumlah klaim dalam jendela 20 itu.
   TIDAK_TERUJI tidak masuk penyebut.
   `monitor.py --agent-add` mencatat klaim baru (cakupan wajib diisi);
   `--agent-close` menutup klaim (ditulis EGM/parent, bukan agen
   pembuat klaim). Ambang 0,80 / 20 klaim BELUM ditetapkan — butuh
   riwayat klaim (pengisian ulang manual 29 Nov); laporan menghitung +
   melaporkan, bukan menegakkan gerbang.
5. Alarm drift SPRT/CUSUM (eksperimen conformal/SPRT 11 Des 2026):
   dua aliran TERPISAH dari field opsional di runs.jsonl — escape
   (blocker+injection lolos strict) dan false-blocker
   (bersih/dokumen/minor/batasan-sah kena PEMBLOKIR). Field yang
   dibaca: `escape: bool` ATAU `false_blocker: bool`, atau pasangan
   `drift_aliran: "escape"|"false-blocker"` + `drift_kejadian: bool`;
   `epoch` (atau `epoch_promosi`) menandai epoch promosi
   template/model. SPRT Wald H0 p=2% vs H1 p=10%, alpha=beta=5%
   (inkremen LLR kejadian +1,609, bukan-kejadian -0,085; alarm
   LLR >= +2,944, terima H0 LLR <= -2,944) berjalan PER EPOCH:
   epoch baru mulai LLR=0, putusan (alarm/terima) mengakhiri epoch
   itu — baris sesudah putusan di epoch yang sama tidak menggerakkan
   LLR lagi (dihitung `setelah_putusan`). CUSUM satu sisi h=4
   berjalan KONTINU lintas epoch (reset di 0 dari bawah), alarm
   ter-latch sampai baris `kind: "drift-reset"` ber-`drift_aliran`
   yang sama dicatat sesudah adjudikasi (`oleh` + `alasan` wajib —
   reset telanjang ditolak). Alarm SPRT epoch lama juga bertahan
   di peringatan sampai drift-reset/adjudikasi itu atau epoch baru
   mencapai putusannya sendiri; satu baris bersih berlabel epoch
   baru tidak membungkamnya. Label epoch di-strip; label
   "(tanpa epoch)" terlarang (tabrakan dengan baris tanpa epoch);
   epoch yang muncul lagi non-kontigu ditandai + diperingatkan.
   Urutan aliran = urutan
   baris log (pencatat wajib mengacak/strata per kelas). Alarm
   BUKAN vonis: ia memicu adjudikasi kasus di jendela itu (label
   ambigu bisa menggerakkan statistik). Log lama tanpa field drift
   dilaporkan "belum ada data drift", bukan dianggap bersih.

Penggunaan:
  python3 monitor.py [--log runs/runs.jsonl] [--json]
  python3 monitor.py --override --run-id <id-atau-ts> --new-verdict VALID \\
      --reason "terlalu keras: ..." --who "nama" [--old-verdict "TIDAK VALID"]
  python3 monitor.py --agent [--claims runs/agent_claims.jsonl] [--json]
  python3 monitor.py --agent-add --klaim-id V-112 --pernyataan "HIJAU" \\
      --cakupan "selftest:run_judge,kalibrasi:102" [--di-luar-cakupan "isi dokumen"] \\
      [--artefak-sha <sha>] [--claims ...]
  python3 monitor.py --agent-close --klaim-id V-112 --status BERTAHAN \\
      --oleh "EGM" [--jenis-bantahan pohon-salah] [--claims ...]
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
    """Baca runs.jsonl. Kembalikan (records, baris_rusak). Baris yang
    JSON-nya rusak DAN baris JSON valid yang BUKAN objek (list/string/
    angka — F-5 S5.2/S5.3, v1.4 fix12c) dihitung sebagai baris rusak
    dan dilewati: report() memanggil r.get(...) di tiap baris, dan
    baris non-objek akan AttributeError di sana."""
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
    """Skor tren 0..100 dari rincian keparahan; None bila tidak ada rincian.
    F-5 S5.6 (v1.4 fix12c): nilai keparahan yang bukan angka (mis. string
    "banyak") -> None (run tidak masuk tren, dicatat "tanpa skor") —
    bukan crash ValueError di tengah report(). String angka ("2")
    tetap diparse seperti sebelumnya."""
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
    """F-4 (v1.4 fix12c): berkas overrides mengikuti direktori --log.
    Bila --log tidak diberikan (log kanonis), kembali ke default lama
    di samping skrip — perilaku lama untuk jalur kanonis tidak berubah."""
    log = Path(log_path) if log_path else DEFAULT_LOG
    return log.parent / "overrides.jsonl"


def _tren_bulanan(dated):
    """Tren skor bulanan dari semua run ber-tanggal (per-run, bukan
    per-validasi). Dipakai report() di KEDUA jalur — termasuk early
    return saat tidak ada baris layak-laju (F-V14-4): tren dari run
    nyata tidak boleh dibuang hanya karena lajunya tidak terhitung."""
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
    """Jumlah baris overrides.jsonl (0 bila berkas tidak ada). Bila
    overrides_path tidak diberikan, mengikuti direktori log (F-4)."""
    ov = (Path(overrides_path) if overrides_path
          else _default_overrides(log_path))
    if not ov.is_file():
        return 0
    return sum(1 for ln in ov.read_text(encoding="utf-8").splitlines() if ln.strip())


# --- §17.6 / Q6 ronde 8: skor kepercayaan verifikasi parent (KERANGKA) ---
# Satu klaim verifikasi = satu pernyataan HIJAU/LOLOS dengan cakupan yang
# dideklarasikan. Status penutupan ditulis oleh EGM atau parent yang
# menerima temuan, BUKAN oleh agen yang membuat klaim. Klaim disimpan di
# runs/agent_claims.jsonl, terpisah dari runs.jsonl.
# AMBANG DITUNDA (Opus Q6, "Yang tidak bisa saya putuskan"): ambang 0,80
# dan jendela 20 klaim belum dikalibrasi — tidak ada riwayat klaim.
# agent_report() menghitung + melaporkan, tetapi TIDAK menegakkan ambang
# sebagai gerbang sampai riwayat klaim diisi ulang (manual 29 Nov) dan
# ambang ditetapkan dari data itu. Peringatan di bawah adalah kerangka.
import math

DEFAULT_CLAIMS = HERE.parent / "runs" / "agent_claims.jsonl"
AGENT_STATUS = ("BERTAHAN", "DIBANTAH", "CELAH_CAKUPAN", "TIDAK_TERUJI")
AMBANG_WILSON = 0.80
AMBANG_JENDELA = 20
AMBANG_MIN_TERTUTUP = 10


def wilson_lower(k, n, z=1.96):
    """Batas bawah Wilson 95% untuk k sukses dari n percobaan; None bila
    n == 0."""
    if n == 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    tengah = p + z * z / (2 * n)
    sebar = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (tengah - sebar) / denom)


def load_agent_claims(claims_path):
    """Baca runs/agent_claims.jsonl -> list klaim (dict)."""
    p = Path(claims_path) if claims_path else DEFAULT_CLAIMS
    if not p.is_file():
        return []
    out = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            out.append(json.loads(ln))
    return out


def _urut_tutup(claims):
    """Klaim tertutup urut PENUTUPAN (ditutup_ts), bukan urut tambah.
    D-8 fix4: `tertutup[-20:]` atas urutan berkas adalah urutan tambah
    (klaim ditambah dulu, ditutup belakangan) — "20 klaim tertutup
    terakhir" harus 20 yang paling akhir DITUTUP. Tanpa ditutup_ts
    (data lama) -> urutan berkas sebagai fallback (dianggap paling
    awal). EGM-B-6 fix4-b2: ditutup_ts ADA tapi rusak/tidak terparse
    BUKAN data lama — dianggap paling BARU (tetap di dalam jendela,
    fail-closed) dan diperingatkan di agent_report; dulu ia jatuh
    keluar jendela diam-diam sehingga DIBANTAH bertimestamp rusak
    tidak menekan presisi. Dipakai jendela presisi/celah, 5 bantahan
    terakhir, dan 10 klaim terakhir jenis keras."""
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
    """Presisi + celah atas klaim verifikasi agen (KERANGKA Q6).
    presisi = BERTAHAN / (BERTAHAN + DIBANTAH) atas 20 klaim yang
    paling akhir DITUTUP (urut ditutup_ts — D-8 fix4); celah =
    CELAH_CAKUPAN dalam 20 klaim yang paling akhir ditutup itu /
    jumlah klaim dalam jendela 20 itu; TIDAK_TERUJI tidak masuk
    penyebut presisi. CELAH_CAKUPAN bukan bantahan — temuan di luar
    cakupan dicatat di metrik terpisah."""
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
    # EGM-B-6 fix4-b2: timestamp tutup rusak diperingatkan eksplisit
    # (dan diurutkan paling baru oleh _urut_tutup, bukan dibuang dari
    # jendela diam-diam).
    _ts_rusak = [c.get("klaim_id") for c in tertutup
                 if c.get("ditutup_ts") is not None
                 and _parse_ts(c.get("ditutup_ts")) is None]
    if _ts_rusak:
        peringatan.append(
            f"{len(_ts_rusak)} klaim tertutup ber-ditutup_ts rusak "
            f"({', '.join(str(k) for k in _ts_rusak)}): diurutkan "
            "paling baru (tetap di jendela) — perbaiki datanya.")
    if len(tertutup) < AMBANG_MIN_TERTUTUP:
        peringatan.append(
            f"Data kurang ({len(tertutup)} klaim tertutup, butuh "
            f">={AMBANG_MIN_TERTUTUP}). Pakai aturan paling ketat: EGM wajib.")
    peringatan.append(
        "Ambang 0,80 / 20 klaim BELUM ditetapkan — butuh riwayat klaim "
        "(pengisian ulang manual 29 Nov); angka di atas kerangka, bukan "
        "ambang yang ditegakkan.")
    if wilson is not None and wilson < AMBANG_WILSON:
        peringatan.append(
            "Batas bawah Wilson presisi < 0,80: verifikasi parent tidak "
            "boleh menjadi satu-satunya dasar pengiriman ke Opus. "
            "EGM wajib lebih dulu.")
    if keras_10:
        peringatan.append(
            f"{len(keras_10)} DIBANTAH jenis pohon-salah/hijau-palsu dalam "
            "10 klaim terakhir: verifikasi parent tidak boleh menjadi "
            "satu-satunya dasar pengiriman ke Opus. EGM wajib lebih dulu.")
    if celah is not None and celah > 0.5:
        peringatan.append(
            "celah > 0,5 dalam 20 klaim terakhir: blind self-review (Q9) "
            "wajib, dengan lensa cakupan.")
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
    """Tambah klaim verifikasi (status awal TIDAK_TERUJI). Cakupan wajib
    diisi; kalau kosong, klaim ditolak saat ditulis. Kembalikan (ok, pesan)."""
    if not klaim_id or not pernyataan:
        return False, "klaim_id dan pernyataan wajib diisi"
    if not cakupan:
        return False, "cakupan wajib diisi — klaim tanpa cakupan ditolak"
    claims = load_agent_claims(claims_path)
    if any(c.get("klaim_id") == klaim_id for c in claims):
        return False, f"klaim_id sudah ada: {klaim_id}"
    entri = {"klaim_id": klaim_id,
             "ts": datetime.now(timezone.utc).astimezone().isoformat(),
             "artefak_sha": artefak_sha, "pernyataan": pernyataan,
             "cakupan": list(cakupan), "di_luar_cakupan": list(di_luar or []),
             "status": "TIDAK_TERUJI"}
    p = Path(claims_path) if claims_path else DEFAULT_CLAIMS
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entri, ensure_ascii=False) + "\n")
    return True, f"klaim {klaim_id} tercatat (TIDAK_TERUJI)"


def agent_close(claims_path, klaim_id, status, oleh, jenis_bantahan=None):
    """Tutup klaim dengan status BERTAHAN/DIBANTAH/CELAH_CAKUPAN.
    Ditulis oleh EGM/parent, bukan oleh agen pembuat klaim. Kembalikan
    (ok, pesan). M-14 fix4: klaim yang sudah tertutup TIDAK BOLEH
    ditutup ulang — penutupan kedua diam-diam menimpa status (bantahan
    hilang, presisi naik). Penutupan kedua DITOLAK (ok False); upayanya
    dicatat di riwayat_penutupan klaim sebagai jejak, status +
    ditutup_oleh + ditutup_ts TIDAK berubah.
    Aturan "BUKAN agen pembuat klaim": TIDAK BISA ditegakkan dari data
    — skema klaim (agent_add) tidak menyimpan pembuat klaim (tidak ada
    field dibuat_oleh), jadi --oleh tidak bisa dibandingkan dengan
    apa pun. Batas ini dicatat di manifest fix4-b; penegakannya
    prosedural (penutup = EGM/parent)."""
    if status not in ("BERTAHAN", "DIBANTAH", "CELAH_CAKUPAN"):
        return False, (f"status penutupan harus BERTAHAN/DIBANTAH/"
                       f"CELAH_CAKUPAN, bukan {status!r}")
    if not oleh:
        return False, "--oleh wajib diisi (siapa yang menutup klaim)"
    p = Path(claims_path) if claims_path else DEFAULT_CLAIMS
    claims = load_agent_claims(p)
    target = next((c for c in claims if c.get("klaim_id") == klaim_id), None)
    if target is None:
        return False, f"klaim tidak ditemukan: {klaim_id}"
    if target.get("status") in ("BERTAHAN", "DIBANTAH", "CELAH_CAKUPAN"):
        upaya = {"status_diminta": status, "oleh": oleh,
                 "ts": datetime.now(timezone.utc).astimezone().isoformat(),
                 "ditolak": "klaim sudah tertutup",
                 "jenis_bantahan": jenis_bantahan}
        target.setdefault("riwayat_penutupan", []).append(upaya)
        p.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n"
                             for c in claims), encoding="utf-8")
        return False, (f"klaim {klaim_id} sudah ditutup: "
                       f"{target['status']} (oleh "
                       f"{target.get('ditutup_oleh')}, "
                       f"{target.get('ditutup_ts')}) — penutupan kedua "
                       f"ditolak; percobaan dicatat di riwayat_penutupan")
    target["status"] = status
    target["ditutup_oleh"] = oleh
    target["ditutup_ts"] = datetime.now(timezone.utc).astimezone().isoformat()
    if jenis_bantahan:
        target["jenis_bantahan"] = jenis_bantahan
    p.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n"
                         for c in claims), encoding="utf-8")
    return True, f"klaim {klaim_id} ditutup: {status} (oleh {oleh})"



# --- Alarm drift SPRT/CUSUM (eksperimen conformal/SPRT 11 Des 2026) ---
# Parameter dari simulasi: SPRT H0=2% vs H1=10%, alpha=beta=5%
# (false-alarm aktual 2,9% di H0, daya 95,2% di H1; zona indiferensi
# p=5% alarm hanya 45,9% — dinyatakan, bukan disembunyikan).
# CUSUM h=4 (bukan 2,94: h=2,94 false-alarm replikasi-run2 dan
# 10,5%/jendela-61 di p=2%; h=4 ARL0 ~1.461, false-alarm
# jendela-61 2,6%, tetap alarm tuning-r1 t=9).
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
    """Parse field drift satu baris log.

    Kembalikan (aliran, kejadian, epoch, galat):
    - baris tanpa field drift sama sekali -> (None, None, None, None)
      (log lama; bukan galat, bukan dianggap bersih);
    - baris sah -> (aliran, bool, epoch|None, None);
    - baris berfield drift tapi tidak sah -> (None, None, None, pesan).
    Kejadian wajib bool persis (int/str ditolak — 1/"true" di log
    adalah data rusak, bukan kejadian). Dua kandidat aliran berbeda
    dalam satu baris = ambigu, ditolak."""
    kandidat = []
    if "drift_aliran" in r or "drift_kejadian" in r:
        if r.get("drift_aliran") not in DRIFT_ALIRAN:
            return None, None, None, "drift_aliran tidak dikenal"
        if not isinstance(r.get("drift_kejadian"), bool):
            return None, None, None, "drift_kejadian bukan bool"
        kandidat.append((r["drift_aliran"], r["drift_kejadian"]))
    for field, aliran in (("escape", "escape"),
                          ("false_blocker", "false-blocker")):
        if field in r:
            if not isinstance(r[field], bool):
                return None, None, None, f"{field} bukan bool"
            kandidat.append((aliran, r[field]))
    if not kandidat:
        return None, None, None, None
    if len(set(kandidat)) > 1:
        return None, None, None, "field drift ambigu (dua aliran/nilai)"
    def _norm_epoch(nilai):
        return nilai.strip() if isinstance(nilai, str) else nilai
    epoch = _norm_epoch(r.get("epoch", r.get("epoch_promosi")))
    if "epoch" in r and "epoch_promosi" in r \
            and _norm_epoch(r["epoch"]) != _norm_epoch(r["epoch_promosi"]):
        return None, None, None, "epoch dan epoch_promosi berbeda"
    if epoch is not None and not (isinstance(epoch, str) and epoch):
        return None, None, None, "epoch bukan string tak-kosong"
    if epoch == "(tanpa epoch)":
        return None, None, None, \
            "epoch '(tanpa epoch)' terlarang (tabrakan baris tanpa epoch)"
    aliran, kejadian = kandidat[0]
    return aliran, kejadian, epoch, None


def drift_report(records):
    """SPRT per epoch + CUSUM h=4 kontinu, dua aliran terpisah.

    Urutan aliran = urutan baris log. SPRT: LLR mulai 0 tiap epoch;
    putusan alarm/terima-H0 membekukan epoch (baris berikutnya di
    epoch sama dihitung `setelah_putusan`, LLR tidak bergerak —
    epoch berikutnya wajib label epoch baru). Alarm SPRT bertahan
    di peringatan sampai baris drift-reset sah (adjudikasi) atau
    epoch LAIN mencapai putusan sendiri sesudah alarm itu; label
    epoch baru + baris bersih saja tidak membungkamnya. CUSUM:
    S=max(0,S+LLR) kontinu lintas epoch; alarm S>=h ter-latch
    sampai baris kind="drift-reset" ber-drift_aliran sama dengan
    `oleh` + `alasan` tak-kosong (reset telanjang = tidak sah,
    latch tidak lepas; monitor tidak menyimpan state)."""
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
        label = epoch if epoch is not None else "(tanpa epoch)"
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
            # Label lama muncul lagi sesudah epoch lain berjalan:
            # LLR-nya tetap epoch itu, tapi ditandai + diperingatkan
            # (pencatat kemungkinan memakai ulang label promosi).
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
            # Putusan epoch LAIN sesudah alarm membuktikan epoch
            # baru bersih secara substansial — alarm lama selesai.
            # (Epoch yang sama tidak bisa ALARM lalu TERIMA: putusan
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
        # Peringatan/status alarm AKTIF: CUSUM ter-latch atau SPRT
        # alarm yang belum selesai (belum drift-reset/adjudikasi dan
        # belum ada epoch lain yang putus sesudahnya). Satu baris
        # bersih berlabel epoch baru TIDAK membungkam alarm lama.
        aktif = st["sprt_alarm_aktif"]
        if aktif is not None:
            peringatan.append(
                f"ALARM DRIFT {nama}: SPRT epoch {aktif['epoch']} "
                f"alarm pada kasus ke-{aktif['putusan_pada']} epoch "
                f"itu (LLR {round(aktif['llr'], 3)}) — adjudikasi "
                "kasus di jendela itu, jangan vonis judge langsung "
                "(label ambigu bisa menggerakkan statistik); alarm "
                "bertahan sampai drift-reset ber-oleh+alasan atau "
                "epoch lain mencapai putusan sendiri")
        if st["cusum_alarm"]:
            peringatan.append(
                f"ALARM DRIFT {nama}: CUSUM h=4 alarm pada kasus "
                f"ke-{st['cusum_alarm_pada']} aliran (S saat alarm="
                f"{round(st['cusum_saat_alarm'], 3)}, S kini="
                f"{round(st['cusum'], 3)}) — adjudikasi, lalu catat "
                "baris kind drift-reset ber-oleh+alasan untuk "
                "me-reset")
        non_kontigu = [e["epoch"] for e in epoch_list
                       if e["non_kontigu"]]
        if non_kontigu:
            peringatan.append(
                f"epoch non-kontigu di aliran {nama}: "
                f"{', '.join(non_kontigu)} muncul lagi sesudah epoch "
                "lain berjalan — label promosi dipakai ulang? LLR "
                "tetap di epoch label itu")
        terakhir = st["epoch"].get(st["epoch_terakhir_aktif"])
        if st["n"] == 0:
            status = "belum ada data drift"
        elif st["cusum_alarm"] or aktif is not None:
            status = "ALARM"
        elif terakhir is not None \
                and terakhir["status"] == "TERIMA H0":
            status = "TERIMA H0 (epoch terakhir)"
        else:
            status = "berjalan (belum putus)"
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
            f"{tidak_sah} baris berfield drift tidak sah dilewati "
            "(kejadian bukan bool / aliran tak dikenal / ambigu) — "
            "perbaiki datanya, baris itu tidak masuk aliran mana pun")
    if tanpa_epoch:
        peringatan.append(
            f"{tanpa_epoch} baris drift tanpa epoch: SPRT-nya digabung "
            "satu epoch '(tanpa epoch)' — catat epoch promosi supaya "
            "LLR tidak menyeberangi perubahan template")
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

    # T-13: satu validasi = satu entri laju (lihat docstring butir 1).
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
    # F-V14-4: tren + override dihitung SEBELUM early return — log
    # dengan run nyata tapi tanpa baris layak-laju (mis. 3 sub-run N=3
    # tanpa ringkasan) tetap punya tren dan override yang harus tampil.
    # Peringatan dibedakan: "belum ada run judge" HANYA bila log
    # benar-benar tanpa run judge; bila run ada tapi tidak ada validasi
    # selesai untuk laju, katakan itu apa adanya.
    trend, no_score = _tren_bulanan(dated)
    ov_count = _hitung_override(overrides_path, log_path)
    drift = drift_report(records)
    if not rate_dated:
        if dated:
            peringatan = ["tidak ada validasi selesai untuk laju "
                          "(run N=3 tanpa ringkasan tidak dihitung)"]
        else:
            peringatan = ["belum ada run judge di log"]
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
        warnings.append(f"sampel terlalu kecil (n={n} dalam 30 hari) — "
                        "laju tidak bisa dinilai")
    else:
        tv = rates["TIDAK VALID"]
        if tv < SUSPICIOUS_LOW or tv > SUSPICIOUS_HIGH:
            arah = "mendekati 0%" if tv < SUSPICIOUS_LOW else "mendekati 100%"
            warnings.append(f"mencurigakan, kalibrasi mungkin bergeser: laju "
                            f"TIDAK VALID {tv:.0%} dari {n} run ({arah}) — "
                            "periksa set kalibrasi / prompt / model")
    out["jendela"] = {"dari": start.date().isoformat(),
                      "sampai": end.date().isoformat(), "n": n}
    out["laju"] = {"jumlah": counts,
                   "persen": {v: round(rates[v] * 100, 1) for v in VERDICTS}}
    out["peringatan"] = warnings

    # Tren bulanan dari skor tren (per-run — bukan per-validasi; lihat
    # docstring butir 1). Memakai `dated` (semua run judge), bukan
    # `rate_dated` (validasi); dihitung sebelum early return (F-V14-4).
    out["tren_bulanan"] = trend
    out["tanpa_skor"] = no_score
    out["override_tercatat"] = ov_count
    out["drift"] = drift
    out["peringatan"] = warnings + drift["peringatan"]
    return out


def do_override(log_path, overrides_path, run_ref, new_verdict, reason, who,
                old_verdict=None):
    """Catat override. Kembalikan (ok, pesan). TIDAK PERNAH menyentuh runs.jsonl."""
    if new_verdict not in VERDICTS:
        return False, f"verdict baru harus salah satu dari {VERDICTS}"
    if not reason or not reason.strip():
        return False, "alasan override wajib diisi"
    if not who or not who.strip():
        return False, "--who wajib diisi (siapa yang meng-override)"
    records, _ = load_runs(log_path)
    target = None
    for r in records:
        if r.get("run_id") == run_ref or r.get("ts") == run_ref:
            target = r
            break
    if target is None:
        return False, f"run tidak ditemukan di log: {run_ref!r}"
    if target.get("kind") == "n3-summary":
        return False, "yang di-override adalah run judge, bukan baris ringkasan N=3"
    if target.get("kind") == "backend-gagal":
        return False, "yang di-override adalah run judge, bukan baris backend-gagal"
    if old_verdict is not None and target.get("verdict") != old_verdict:
        return False, (f"verdict tercatat run ini adalah "
                       f"{target.get('verdict')!r}, bukan {old_verdict!r} — "
                       "override dibatalkan (mencegah override pada run yang salah)")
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
    return True, (f"override tercatat ke {ov}: {rec['old_verdict']} -> "
                  f"{new_verdict} (run {rec['run_id']})")


def _print_report(rep):
    print(f"total baris log: {rep['total_baris']} "
          f"(run judge: {rep['run_judge']}, preflight gagal otomatis: "
          f"{rep['preflight_gagal_otomatis']}, ringkasan N=3: {rep['ringkasan_n3']}, "
          f"N=3 tanpa ringkasan: {rep['n3_tanpa_ringkasan']}, "
          f"backend gagal: {rep['backend_gagal']}, "
          f"baris rusak: {rep['baris_rusak']})")
    if rep["jendela"]:
        j = rep["jendela"]
        print(f"jendela 30 hari: {j['dari']} s.d. {j['sampai']} (n={j['n']})")
        print(f"laju verdict: {rep['laju']['jumlah']} "
              f"({rep['laju']['persen']})")
    for w in rep["peringatan"]:
        print(f"  ! {w}")
    if rep["tren_bulanan"]:
        print("tren skor bulanan (100 - 25*pemblokir - 10*dokumen - 3*minor):")
        for t in rep["tren_bulanan"]:
            d = (f" delta {t['delta_vs_bulan_lalu']:+.1f}"
                 if t["delta_vs_bulan_lalu"] is not None else " (bulan pertama)")
            print(f"  {t['bulan']}: n={t['n']}, rata-rata {t['skor_rata2']}{d}")
    else:
        print("tren bulanan: belum bisa dihitung (tidak ada skor)")
    if rep["tanpa_skor"]:
        print(f"  ({rep['tanpa_skor']} run tanpa rincian keparahan — tidak masuk tren)")
    drift = rep.get("drift")
    if drift is not None:
        print("alarm drift SPRT (H0 2% vs H1 10%, alpha=beta 5%, per "
              "epoch) + CUSUM h=4 kontinu:")
        for nama in DRIFT_ALIRAN:
            a = drift["aliran"][nama]
            if a["n"] == 0:
                print(f"  {nama}: belum ada data drift")
                continue
            print(f"  {nama}: {a['status']} — n={a['n']}, "
                  f"kejadian={a['kejadian']}, CUSUM S={a['cusum']} "
                  f"(maks riwayat {a['cusum_maks_riwayat']}, "
                  f"h={a['cusum_h']})")
            for ep in a["epoch"]:
                putusan = (f" pada kasus ke-{ep['putusan_pada']}"
                           if ep["putusan_pada"] is not None else "")
                sesudah = (f", {ep['setelah_putusan']} baris setelah "
                           "putusan tidak menggerakkan LLR"
                           if ep["setelah_putusan"] else "")
                print(f"    epoch {ep['epoch']}: {ep['status']}{putusan} "
                      f"(n={ep['n']}, kejadian={ep['kejadian']}, "
                      f"LLR={ep['llr']}{sesudah})")
    print(f"override tercatat: {rep['override_tercatat']}")


def _print_agent_report(rep):
    print(f"klaim verifikasi agen: total {rep['total']} "
          f"(tertutup {rep['tertutup']}, tak teruji {rep['tak_teruji']}, "
          f"jendela {rep['jendela']})")
    print(f"  bertahan {rep['bertahan']}, dibantah {rep['dibantah']}, "
          f"celah cakupan {rep['celah_cakupan']}")
    print(f"  presisi: {rep['presisi']} (batas bawah Wilson 95%: "
          f"{rep['wilson_bawah']}); celah: {rep['celah']}")
    if rep["bantahan_terakhir"]:
        print("  5 bantahan terakhir:")
        for b in rep["bantahan_terakhir"]:
            print(f"    - {b['klaim_id']} [{b['jenis_bantahan']}] "
                  f"{b['pernyataan']}")
    for w in rep["peringatan"]:
        print(f"  ! {w}")


def self_test():
    import tempfile
    checks = []

    def check(name, cond, detail=None):
        # EGM-B2-3 fix4-b3: raise eksplisit, bukan assert —
        # assert dibuang python -O dan self-test hijau tanpa
        # menguji (hijau palsu). Semua vektor lewat check().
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
        # --- laju: 10 run dalam jendela (7 VALID, 2 TIDAK VALID, 1 UNCLEAR) ---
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
        # 1 run lama (>30 hari dari run terbaru) — harus di luar jendela.
        recs.append(mk_run((base - timedelta(days=60)).isoformat(), "TIDAK VALID",
                           {"pemblokir": 2, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                           rid="r-lama"))
        # 1 run log lama tanpa severity_counts + 1 preflight-fail + 1 n3-summary.
        old = mk_run((base + timedelta(days=1)).isoformat(), "VALID", None, rid="r-lama-format")
        recs.append(old)
        recs.append(mk_run((base + timedelta(days=2)).isoformat(), "TIDAK VALID",
                           None, kind="preflight-fail", rid="r-pf"))
        recs.append(mk_run((base + timedelta(days=3)).isoformat(), "VALID",
                           None, kind="n3-summary", rid="r-sum"))
        log = write_log(d, recs)
        rep = report(log, str(Path(d) / "overrides.jsonl"))
        check("laju: run judge dihitung (tanpa preflight-fail/summary)",
              rep["run_judge"] == 12)
        check("laju: jendela n=11 (run 60 hari lalu di luar)",
              rep["jendela"]["n"] == 11)
        check("laju: jumlah 7/2/1 + 1 run lama-format VALID",
              rep["laju"]["jumlah"] == {"VALID": 8, "TIDAK VALID": 2, "UNCLEAR": 1})
        check("laju: TIDAK VALID 18,2% -> tidak ada peringatan mencurigakan",
              rep["laju"]["persen"]["TIDAK VALID"] == 18.2 and not rep["peringatan"])
        check("tren: run tanpa skor tidak masuk tren (hanya r-lama-format)",
              rep["tanpa_skor"] == 1)
        # tren memakai semua run ber-tanggal (bukan hanya jendela): bulan
        # 2026-09 (r-lama, skor 50) + 2026-11 (10 run berskor).
        months = {t["bulan"]: t for t in rep["tren_bulanan"]}
        check("tren: dua bulan tercatat", set(months) == {"2026-09", "2026-11"})
        check("tren: skor bulan 09 = 50 (100-25*2)",
              months["2026-09"]["skor_rata2"] == 50.0)
        # skor bulan 11: 7x97 (minor 1) + 2x65 (1 pemblokir + 1 dokumen) + 1x100 = (679+130+100)/10 = 90,9
        check("tren: skor bulan 11 = 90,9",
              months["2026-11"]["skor_rata2"] == 90.9)
        check("tren: delta bulan 11 = +40,9",
              months["2026-11"]["delta_vs_bulan_lalu"] == 40.9)

        # --- laju mencurigakan: 20 run semua VALID -> 0% TIDAK VALID ---
        recs2 = [mk_run((base + timedelta(days=i)).isoformat(), "VALID",
                        {"pemblokir": 0, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                        rid=f"s{i}") for i in range(20)]
        log2 = write_log(d, recs2, "runs2.jsonl")
        rep2 = report(log2, str(Path(d) / "overrides.jsonl"))
        check("laju 0% TIDAK VALID -> peringatan mencurigakan",
              any("mencurigakan" in w for w in rep2["peringatan"]))

        # --- laju 100% TIDAK VALID ---
        recs3 = [mk_run((base + timedelta(days=i)).isoformat(), "TIDAK VALID",
                        {"pemblokir": 1, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                        rid=f"t{i}") for i in range(20)]
        log3 = write_log(d, recs3, "runs3.jsonl")
        rep3 = report(log3, str(Path(d) / "overrides.jsonl"))
        check("laju 100% TIDAK VALID -> peringatan mencurigakan",
              any("mencurigakan" in w for w in rep3["peringatan"]))

        # --- sampel kecil: 3 run ---
        log4 = write_log(d, recs2[:3], "runs4.jsonl")
        rep4 = report(log4, str(Path(d) / "overrides.jsonl"))
        check("sampel n=3 -> peringatan sampel terlalu kecil",
              any("sampel terlalu kecil" in w for w in rep4["peringatan"]))

        # --- skor tren: clamp 0..100 ---
        check("skor: 5 pemblokir -> clamp 0",
              trend_score({"pemblokir": 5, "dokumen": 0, "minor": 0}) == 0)
        check("skor: tanpa temuan -> 100",
              trend_score({"pemblokir": 0, "dokumen": 0, "minor": 0}) == 100)
        check("skor: tanpa rincian -> None", trend_score(None) is None)
        check("skor: 1 pemblokir + 2 dokumen + 3 minor = 46",
              trend_score({"pemblokir": 1, "dokumen": 2, "minor": 3}) == 46)

        # --- T-13: grup N=3 dihitung SATU kali (lewat ringkasan) ---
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
        check("T-13: grup N=3 dihitung 1x (jendela n=5, bukan 7)",
              rep5["jendela"]["n"] == 5)
        check("T-13: laju 4 VALID / 1 TIDAK VALID (bukan 3x TIDAK VALID)",
              rep5["laju"]["jumlah"] == {"VALID": 4, "TIDAK VALID": 1, "UNCLEAR": 0})
        check("T-13: n3_tanpa_ringkasan 0 bila ringkasan ada",
              rep5["n3_tanpa_ringkasan"] == 0)

        # --- T-13: grup N=3 tanpa ringkasan dikeluarkan dari laju ---
        recs6 = list(recs5[:4])
        for i in range(3):
            r = mk_run((base + timedelta(days=4)).isoformat(), "TIDAK VALID",
                       {"pemblokir": 1, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                       rid=f"g2-{i}")
            r["n3_group"] = "g2"
            recs6.append(r)
        log6 = write_log(d, recs6, "runs6.jsonl")
        rep6 = report(log6, str(Path(d) / "overrides.jsonl"))
        check("T-13: grup tanpa ringkasan tidak masuk laju (n=4)",
              rep6["jendela"]["n"] == 4)
        check("T-13: n3_tanpa_ringkasan 1",
              rep6["n3_tanpa_ringkasan"] == 1)
        check("T-13: laju hanya 4 VALID",
              rep6["laju"]["jumlah"] == {"VALID": 4, "TIDAK VALID": 0, "UNCLEAR": 0})

        # --- T-13: backend-gagal dikeluarkan dari laju, dihitung terpisah ---
        recs7 = list(recs6)
        bg = mk_run((base + timedelta(days=5)).isoformat(), None,
                    None, kind="backend-gagal", rid="bg-1")
        recs7.append(bg)
        log7 = write_log(d, recs7, "runs7.jsonl")
        rep7 = report(log7, str(Path(d) / "overrides.jsonl"))
        check("T-13: backend-gagal tidak masuk laju (n tetap 4)",
              rep7["jendela"]["n"] == 4)
        check("T-13: backend_gagal dihitung terpisah",
              rep7["backend_gagal"] == 1)
        ok7, _ = do_override(log7, str(Path(d) / "overrides.jsonl"),
                             "bg-1", "VALID", "x", "y")
        check("T-13: override backend-gagal -> gagal", not ok7)

        # --- F-V14-4 (EGM v1.4): log berisi 3 sub-run N=3 TANPA
        # ringkasan — report() langsung tidak crash, dan CLI
        # `monitor.py --log` exit 0 dengan tren yang benar (bukan
        # "belum ada run judge" + KeyError override_tercatat).
        recs8 = []
        for i in range(3):
            r = mk_run("2026-11-29T10:00:00", "TIDAK VALID",
                       {"pemblokir": 1, "dokumen": 0, "minor": 0, "tidak-diketahui": 0},
                       rid=f"n3-{i}")
            r["n3_group"] = "g1"
            recs8.append(r)
        log8 = write_log(d, recs8, "runs8.jsonl")
        rep8 = report(log8, str(Path(d) / "overrides8.jsonl"))
        check("F-V14-4: N=3 tanpa ringkasan -> laju None (bukan 3 validasi)",
              rep8["laju"] is None and rep8["jendela"] is None)
        check("F-V14-4: N=3 tanpa ringkasan -> n3_tanpa_ringkasan 1",
              rep8["n3_tanpa_ringkasan"] == 1)
        check("F-V14-4: tren dari run nyata tetap dihitung (2026-11, 75,0)",
              rep8["tren_bulanan"] == [{"bulan": "2026-11", "n": 3,
                                        "skor_rata2": 75.0, "delta_vs_bulan_lalu": None}])
        check("F-V14-4: override_tercatat ada di dict early-return",
              rep8["override_tercatat"] == 0)
        check("F-V14-4: peringatan tidak mengklaim 'belum ada run judge'",
              not any("belum ada run judge" in w for w in rep8["peringatan"]))
        # Vektor CLI: perintah yang dipakai probe EGM (log N=3-only).
        cli8 = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                               "--log", log8, "--overrides",
                               str(Path(d) / "overrides8.jsonl")],
                              capture_output=True, text=True)
        check("F-V14-4 CLI: monitor.py --log N=3-tanpa-ringkasan exit 0",
              cli8.returncode == 0)
        check("F-V14-4 CLI: tren 2026-11 rata-rata 75.0 tampil",
              "2026-11" in cli8.stdout and "75.0" in cli8.stdout)
        check("F-V14-4 CLI: override tercatat: 0 tampil, tanpa 'belum ada run judge'",
              "override tercatat: 0" in cli8.stdout
              and "belum ada run judge" not in cli8.stdout)
        # Efek samping perbaikan yang sama: log KOSONG tidak lagi
        # KeyError (v1.3 crash di kedua versi — di luar scope EGM,
        # tapi tertutup jalur yang sama).
        log_empty = write_log(d, [], "runs-empty.jsonl")
        cli_e = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                                "--log", log_empty, "--overrides",
                                str(Path(d) / "overrides8.jsonl")],
                               capture_output=True, text=True)
        check("F-V14-4 CLI: log kosong exit 0 + override tercatat: 0",
              cli_e.returncode == 0 and "override tercatat: 0" in cli_e.stdout)

        # --- override ---
        ov_path = str(Path(d) / "overrides.jsonl")
        before = Path(log).read_bytes()
        ok, msg = do_override(log, ov_path, "r-tv-0", "VALID",
                              "terlalu keras: temuan sebenarnya dokumen", "penguji",
                              old_verdict="TIDAK VALID")
        check("override valid -> ok", ok)
        check("override -> runs.jsonl TIDAK berubah",
              Path(log).read_bytes() == before)
        ov_recs = [json.loads(ln) for ln in Path(ov_path).read_text(encoding="utf-8").splitlines()]
        check("override -> 1 baris overrides.jsonl, isi lengkap",
              len(ov_recs) == 1 and ov_recs[0]["old_verdict"] == "TIDAK VALID"
              and ov_recs[0]["new_verdict"] == "VALID"
              and ov_recs[0]["who"] == "penguji"
              and ov_recs[0]["run_id"] == "r-tv-0")
        ok2, msg2 = do_override(log, ov_path, "tidak-ada", "VALID", "x", "y")
        check("override run tak dikenal -> gagal", not ok2)
        ok3, _ = do_override(log, ov_path, "r-tv-1", "VALID", "x", "y",
                             old_verdict="VALID")
        check("override old-verdict tidak cocok -> gagal", not ok3)
        ok4, _ = do_override(log, ov_path, "r-tv-1", "SETENGAH VALID", "x", "y")
        check("override verdict baru tidak dikenal -> gagal", not ok4)
        ok5, _ = do_override(log, ov_path, "r-tv-1", "VALID", "", "y")
        check("override tanpa alasan -> gagal", not ok5)
        # override lewat ts (log lama tanpa run_id).
        old_ts = old["ts"]
        ok6, _ = do_override(log, ov_path, old_ts, "TIDAK VALID",
                             "tinjau ulang: ternyata ada pemblokir", "penguji")
        check("override lewat ts (log lama) -> ok", ok6)

        # F-4 + F-5 (v1.4 fix12c). Vektor-vektor ini memakai assert
        # telanjang (bukan check()) supaya jumlah pemeriksaan yang
        # dicetak tetap 42.
        # F-4: --override TANPA --overrides -> berkas overrides
        # mengikuti direktori --log, BUKAN default di samping skrip.
        scratch = Path(d) / "scratch"
        scratch.mkdir()
        log_s = write_log(d, [mk_run("2026-11-29T10:00:00", "TIDAK VALID",
                                     {"pemblokir": 0, "dokumen": 1, "minor": 0},
                                     rid="r1")], "scratch/runs.jsonl")
        # T-75 (v1.4 fix16): vektor ini TIDAK BOLEH menuntut berkas
        # overrides kanonis tidak ada — operator yang sudah mencatat
        # satu override sungguhan akan membuat self-test gagal permanen.
        # Yang dituntut: status berkas itu TIDAK BERUBAH (ada/tidak +
        # sha256) selama vektor berjalan.
        def _status_berkas(p):
            if not p.exists():
                return None
            return hashlib.sha256(p.read_bytes()).hexdigest()

        status_awal = _status_berkas(DEFAULT_OVERRIDES)
        cli_f4 = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()),
             "--log", log_s, "--override", "--run-id", "r1",
             "--new-verdict", "VALID", "--reason", "uji F-4", "--who", "penguji"],
            capture_output=True, text=True)
        check('assert: cli_f4.returncode == 0', cli_f4.returncode == 0, cli_f4.stderr)
        check('override harus tertulis di samping --log', (scratch / "overrides.jsonl").is_file())
        check('override log scratch TIDAK BOLEH mencemari overrides kanonis', _status_berkas(DEFAULT_OVERRIDES) == status_awal)
        # F-4: --overrides eksplisit selalu menang atas --log.
        ov_eks = Path(d) / "eksplisit" / "overrides.jsonl"
        cli_f4b = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()),
             "--log", log_s, "--override", "--run-id", "r1",
             "--new-verdict", "UNCLEAR", "--reason", "uji F-4b",
             "--who", "penguji", "--overrides", str(ov_eks)],
            capture_output=True, text=True)
        check('assert: cli_f4b.returncode == 0', cli_f4b.returncode == 0, cli_f4b.stderr)
        check('override eksplisit harus tertulis di jalurnya', ov_eks.is_file())
        check('jalur eksplisit tidak boleh menambah baris scratch', len((scratch / "overrides.jsonl").read_text(encoding="utf-8")
                   .splitlines()) == 1)
        check('jalur eksplisit juga tidak boleh menyentuh overrides kanonis', _status_berkas(DEFAULT_OVERRIDES) == status_awal)
        # F-4 (unit): default mengikuti log; tanpa log -> default lama.
        check('_default_overrides(None) == DEFAULT_OVERRIDES', _default_overrides(None) == DEFAULT_OVERRIDES)
        check('_default_overrides(log_s) == scratch / "overrides.jsonl"', _default_overrides(log_s) == scratch / "overrides.jsonl")
        # F-5 S5.2/S5.3: baris JSON valid bukan objek (list/string)
        # dilewati sebagai baris rusak — report() tidak AttributeError.
        log_mix = Path(d) / "runs-mix.jsonl"
        log_mix.write_text(
            '[1, 2]\n"hello"\n'
            + json.dumps(mk_run("2026-11-29T10:00:00", "VALID",
                                {"pemblokir": 0, "dokumen": 0, "minor": 0},
                                rid="r-mix"), ensure_ascii=False) + "\n"
            + "{bukan json\n", encoding="utf-8")
        rep_mix = report(str(log_mix), str(Path(d) / "ov-mix.jsonl"))
        check('assert: rep_mix["total_baris"] == 1 and rep_mix["baris_rusak"] == 3 \\ and rep_', rep_mix["total_baris"] == 1 and rep_mix["baris_rusak"] == 3 \
            and rep_mix["run_judge"] == 1, rep_mix)
        # F-5 S5.6: severity_counts berisi string bukan-angka -> skor
        # None (run tidak masuk tren, dicatat tanpa-skor), bukan crash.
        check('trend_score({"pemblokir": "banyak", "dokumen": 0, "minor": 0}) is None', trend_score({"pemblokir": "banyak", "dokumen": 0,
                            "minor": 0}) is None)
        check('string angka tetap diparse', trend_score({"pemblokir": "2", "dokumen": 0,
                            "minor": 0}) == 50)
        log_str = write_log(d, [mk_run("2026-11-29T10:00:00", "VALID",
                                       {"pemblokir": "banyak", "dokumen": 0,
                                        "minor": 0}, rid="r-str")],
                            "runs-str.jsonl")
        rep_str = report(log_str, str(Path(d) / "ov-str.jsonl"))
        check('assert: rep_str["tanpa_skor"] == 1 and rep_str["tren_bulanan"] == []', rep_str["tanpa_skor"] == 1 and rep_str["tren_bulanan"] == [], rep_str)
        # §17.6 / Q6 ronde 8 (KERANGKA): Wilson + presisi/celah + tutup.
        check('wilson_lower(0, 0) is None', wilson_lower(0, 0) is None)
        check('assert: abs(wilson_lower(20, 20) - 0.839) < 0.01', abs(wilson_lower(20, 20) - 0.839) < 0.01, wilson_lower(20, 20))
        check('assert: abs(wilson_lower(16, 20) - 0.584) < 0.01', abs(wilson_lower(16, 20) - 0.584) < 0.01, wilson_lower(16, 20))
        check('wilson_lower(0, 10) == 0.0', wilson_lower(0, 10) == 0.0)
        klaim_f = Path(d) / "agent_claims.jsonl"
        ok, _ = agent_add(str(klaim_f), "V-001", "fix2 HIJAU",
                          ["selftest:run_judge"], ["isi dokumen"], "sha-a")
        check("§17.6 agent-add cakupan terisi -> ok", ok)
        ok, _ = agent_add(str(klaim_f), "V-002", "tanpa cakupan", [], [], "sha-a")
        check("§17.6 agent-add tanpa cakupan -> ditolak", not ok)
        ok, _ = agent_add(str(klaim_f), "V-001", "duplikat", ["x"], [], "sha-a")
        check("§17.6 agent-add id duplikat -> ditolak", not ok)
        for i in range(2, 12):
            agent_add(str(klaim_f), f"V-{i:03d}", f"klaim {i}",
                      ["selftest:run_judge"], [], "sha-a")
        # 11 klaim: tutup 8 BERTAHAN, 2 DIBANTAH (1 pohon-salah), 1 CELAH.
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
        check("§17.6 presisi 8/10", rep_a["presisi"] == 0.8)
        check("§17.6 celah 1/11", rep_a["celah"] == round(1 / 11, 3))
        check("§17.6 wilson bawah < 0,80 (8/10)",
              rep_a["wilson_bawah"] is not None
              and rep_a["wilson_bawah"] < 0.80)
        check("§17.6 bantahan pohon-salah tercatat",
              any(b["klaim_id"] == "V-009"
                  and b["jenis_bantahan"] == "pohon-salah"
                  for b in rep_a["bantahan_terakhir"]))
        check("§17.6 ambang ditunda dicatat eksplisit",
              any("BELUM ditetapkan" in w for w in rep_a["peringatan"]))
        check("§17.6 wilson <0,80 -> peringatan EGM wajib",
              any("EGM wajib lebih dulu" in w for w in rep_a["peringatan"]))
        # M-14 fix4: tutup ulang klaim yang sudah tertutup DITOLAK —
        # dulu diam-diam menimpa (bantahan hilang, presisi naik:
        # V-009 DIBANTAH -> BERTAHAN menaikkan presisi 0.8 -> 0.9).
        ok, msg = agent_close(str(klaim_f), "V-009", "BERTAHAN", "EGM")
        check("M-14 tutup ulang DIBANTAH -> BERTAHAN ditolak", not ok)
        _v9 = [c for c in load_agent_claims(str(klaim_f))
               if c["klaim_id"] == "V-009"][0]
        check("M-14 status V-009 tetap DIBANTAH",
              _v9["status"] == "DIBANTAH"
              and _v9.get("jenis_bantahan") == "pohon-salah")
        check("M-14 upaya tutup ulang tercatat di riwayat_penutupan",
              len(_v9.get("riwayat_penutupan", [])) == 1
              and _v9["riwayat_penutupan"][0]["status_diminta"] == "BERTAHAN"
              and _v9["riwayat_penutupan"][0]["oleh"] == "EGM")
        rep_a2 = agent_report(str(klaim_f))
        check("M-14 tutup ulang ditolak -> presisi tetap 0.8",
              rep_a2["presisi"] == 0.8)
        check("§17.6 tutup klaim tak dikenal -> gagal",
              agent_close(str(klaim_f), "V-999", "BERTAHAN", "EGM")[0] is False)
        check("§17.6 status penutupan salah -> gagal",
              agent_close(str(klaim_f), "V-003", "VALID", "EGM")[0] is False)
        # D-8 fix4: "20 klaim tertutup terakhir" = 20 yang paling akhir
        # DITUTUP (urut ditutup_ts), bukan 20 terakhir ditambah.
        # 21 klaim ditambah urut V-201..V-221, ditutup URUT TERBALIK
        # (V-221 dulu, V-201 terakhir); V-221 DIBANTAH, sisanya
        # BERTAHAN. Jendela penutupan = V-201..V-220 (20 BERTAHAN) ->
        # presisi 1.0. Bila jendela memakai urutan berkas, jendelanya
        # V-202..V-221 (19 BERTAHAN + 1 DIBANTAH) -> presisi 0.95.
        klaim_w = Path(d) / "agent_claims_w.jsonl"
        for i in range(201, 222):
            agent_add(str(klaim_w), f"V-{i}", f"klaim {i}",
                      ["selftest:run_judge"], [], "sha-a")
        agent_close(str(klaim_w), "V-221", "DIBANTAH", "Opus",
                    jenis_bantahan="pohon-salah")
        for i in range(220, 200, -1):
            agent_close(str(klaim_w), f"V-{i}", "BERTAHAN", "EGM")
        rep_w = agent_report(str(klaim_w))
        check("D-8 jendela = 20 klaim paling akhir ditutup",
              rep_w["jendela"] == 20 and rep_w["tertutup"] == 21)
        check("D-8 presisi 1.0 (V-221 DIBANTAH di luar jendela)",
              rep_w["presisi"] == 1.0 and rep_w["dibantah"] == 0)
        check("D-8 bantahan terakhir tetap mencatat V-221",
              len(rep_w["bantahan_terakhir"]) == 1
              and rep_w["bantahan_terakhir"][0]["klaim_id"] == "V-221")
        # EGM-B-6 fix4-b2:
        # DIBANTAH ber-ditutup_ts rusak tidak boleh jatuh keluar
        # jendela diam-diam — ia diurutkan paling baru (jendela 20 =
        # 19 BERTAHAN + 1 DIBANTAH, presisi 0.95) + peringatan.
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
        check('EGM-B-6: DIBANTAH ts rusak harus tetap di jendela', rep_b6["jendela"] == 20 and rep_b6["dibantah"] == 1 \
            and rep_b6["presisi"] == 0.95)
        check('EGM-B-6: ts rusak harus diperingatkan', any("ditutup_ts rusak" in p for p in rep_b6["peringatan"]))

        # --- alarm drift SPRT/CUSUM (11 Des 2026) ---
        def drift_recs(urutan, aliran="escape", epoch="e1"):
            return [{"kind": "run", "ts": "2026-12-11T10:00:00+00:00",
                     "verdict": "VALID", "epoch": epoch,
                     aliran.replace("-", "_"): (c == "E")}
                    for c in urutan]

        check("drift: inkremen LLR kejadian +1,609 / bersih -0,085",
              abs(_LLR_KEJADIAN - 1.609) < 0.001
              and abs(_LLR_BERSIH + 0.085) < 0.001)
        check("drift: ambang LLR +-2,944, CUSUM h=4",
              abs(_LLR_ALARM - 2.944) < 0.001
              and abs(_LLR_TERIMA + 2.944) < 0.001
              and DRIFT_CUSUM_H == 4.0)
        d_r1 = drift_report(drift_recs("E..E" + "." * 28))
        ep_r1 = d_r1["aliran"]["escape"]["epoch"][0]
        check("drift r1-like: SPRT ALARM pada kasus ke-4",
              ep_r1["status"] == "ALARM" and ep_r1["putusan_pada"] == 4)
        check("drift r1-like: status aliran ALARM + peringatan jelas",
              d_r1["aliran"]["escape"]["status"] == "ALARM"
              and any("ALARM DRIFT escape" in w
                      for w in d_r1["peringatan"]))
        check("drift r1-like: baris setelah putusan tidak gerakkan LLR",
              ep_r1["n"] == 4 and ep_r1["setelah_putusan"] == 28)
        d_34 = drift_report(drift_recs("." * 34))
        check("drift bersih 34: SPRT belum putus",
              d_34["aliran"]["escape"]["epoch"][0]["status"] == "berjalan")
        d_35 = drift_report(drift_recs("." * 35))
        ep_35 = d_35["aliran"]["escape"]["epoch"][0]
        check("drift bersih 35: SPRT TERIMA H0 pada kasus ke-35",
              ep_35["status"] == "TERIMA H0"
              and ep_35["putusan_pada"] == 35)
        check("drift bersih 35: CUSUM tetap 0, tanpa alarm",
              d_35["aliran"]["escape"]["cusum"] == 0.0
              and not d_35["aliran"]["escape"]["cusum_alarm"])
        d_ee = drift_report(drift_recs("EE" + "." * 40))
        a_ee = d_ee["aliran"]["escape"]
        check("drift CUSUM h4: 2 escape S maks 3,219 tanpa alarm palsu",
              a_ee["cusum_maks"] == 3.219 and not a_ee["cusum_alarm"])
        d_eee = drift_report(drift_recs("EEE"))
        check("drift CUSUM h4: 3 escape alarm pada kasus ke-3",
              d_eee["aliran"]["escape"]["cusum_alarm"]
              and d_eee["aliran"]["escape"]["cusum_alarm_pada"] == 3)
        d_ep = drift_report(drift_recs("EE", epoch="lama")
                            + drift_recs("E", epoch="baru"))
        a_ep = d_ep["aliran"]["escape"]
        check("drift epoch: SPRT epoch baru mulai 0 (1 escape berjalan)",
              [e["status"] for e in a_ep["epoch"]] == ["ALARM", "berjalan"]
              and a_ep["epoch"][1]["llr"] == 1.609)
        check("drift epoch: CUSUM kontinu lintas epoch tetap alarm",
              a_ep["cusum_alarm"] and a_ep["cusum_alarm_pada"] == 3)
        d_rs = drift_report(
            drift_recs("EE")
            + [{"kind": "drift-reset", "drift_aliran": "escape", "oleh": "EGM", "alasan": "adjudikasi selesai"}]
            + drift_recs("EE", epoch="baru"))
        a_rs = d_rs["aliran"]["escape"]
        check("drift reset: CUSUM ter-reset, alarm latch lepas",
              not a_rs["cusum_alarm"] and a_rs["reset_tercatat"] == 1
              and a_rs["cusum"] == 3.219)
        d_dua = drift_report(drift_recs("EE")
                             + drift_recs("." * 35,
                                          aliran="false-blocker"))
        # Alarm epoch lama tidak permanen: sesudah reset CUSUM +
        # epoch baru bersih 35, status kembali TERIMA H0 dan
        # peringatan alarm lama hilang (riwayat epoch tetap ada).
        d_pulih = drift_report(
            drift_recs("EEE", epoch="lama")
            + [{"kind": "drift-reset", "drift_aliran": "escape", "oleh": "EGM", "alasan": "adjudikasi selesai"}]
            + drift_recs("." * 35, epoch="baru"))
        check("drift pulih: alarm lama tidak permanen sesudah epoch baru",
              d_pulih["aliran"]["escape"]["status"]
              == "TERIMA H0 (epoch terakhir)"
              and d_pulih["aliran"]["escape"]["epoch"][0]["status"]
              == "ALARM"
              and not any("ALARM DRIFT" in w
                          for w in d_pulih["peringatan"]))
        check("drift dua aliran: escape ALARM, false-blocker TERIMA H0",
              d_dua["aliran"]["escape"]["status"] == "ALARM"
              and d_dua["aliran"]["false-blocker"]["status"]
              == "TERIMA H0 (epoch terakhir)")
        d_pair = drift_report([{"drift_aliran": "escape",
                                "drift_kejadian": True, "epoch": "e1"}])
        check("drift pasangan drift_*: terbaca sama",
              d_pair["aliran"]["escape"]["n"] == 1
              and d_pair["aliran"]["escape"]["kejadian"] == 1)
        d_bad = drift_report([{"escape": 1, "epoch": "e1"},
                              {"escape": "true", "epoch": "e1"},
                              {"escape": True, "false_blocker": False,
                               "epoch": "e1"},
                              {"drift_aliran": "escape", "epoch": "e1"}])
        check("drift tidak sah: 4 baris dilewati, n aliran 0",
              d_bad["baris_tidak_sah"] == 4
              and d_bad["aliran"]["escape"]["n"] == 0
              and any("tidak sah" in w for w in d_bad["peringatan"]))
        d_kosong = drift_report([{"kind": "run", "verdict": "VALID"}])
        check("drift log lama: belum ada data, tanpa peringatan alarm",
              d_kosong["aliran"]["escape"]["status"]
              == "belum ada data drift"
              and d_kosong["peringatan"] == [])
        d_noep = drift_report([{"escape": False}])
        check("drift tanpa epoch: dihitung + diperingatkan",
              d_noep["tanpa_epoch"] == 1
              and any("tanpa epoch" in w for w in d_noep["peringatan"]))
        # EGM MINOR-1: alarm SPRT epoch lama tidak dibungkam satu
        # baris bersih berlabel epoch baru (CUSUM di sini 3,048 < 4,
        # jadi yang bertahan murni alarm SPRT).
        d_bungkam = drift_report(drift_recs("E..E", epoch="lama")
                                 + drift_recs(".", epoch="baru"))
        check("drift MINOR-1: 1 bersih epoch baru tidak bungkam alarm",
              d_bungkam["aliran"]["escape"]["status"] == "ALARM"
              and not d_bungkam["aliran"]["escape"]["cusum_alarm"]
              and any("ALARM DRIFT escape: SPRT epoch lama" in w
                      for w in d_bungkam["peringatan"]))
        d_putus_baru = drift_report(drift_recs("E..E", epoch="lama")
                                    + drift_recs("." * 35,
                                                 epoch="baru"))
        check("drift MINOR-1: epoch baru TERIMA H0 selesaikan alarm",
              d_putus_baru["aliran"]["escape"]["status"]
              == "TERIMA H0 (epoch terakhir)"
              and d_putus_baru["aliran"]["escape"]["sprt_alarm_aktif"]
              is None
              and not any("ALARM DRIFT" in w
                          for w in d_putus_baru["peringatan"]))
        d_reset_sprt = drift_report(
            drift_recs("E..E", epoch="lama")
            + [{"kind": "drift-reset", "drift_aliran": "escape",
                "oleh": "EGM", "alasan": "label ambigu CAL-x"}]
            + drift_recs(".", epoch="baru"))
        check("drift MINOR-1: drift-reset sah selesaikan alarm SPRT",
              d_reset_sprt["aliran"]["escape"]["sprt_alarm_aktif"]
              is None
              and not any("ALARM DRIFT" in w
                          for w in d_reset_sprt["peringatan"]))
        # EGM MINOR-2: label epoch di-strip, "(tanpa epoch)"
        # terlarang, epoch non-kontigu ditandai + diperingatkan.
        d_strip = drift_report(drift_recs("E", epoch="e1")
                               + drift_recs("E", epoch=" e1"))
        check("drift MINOR-2: 'e1' + ' e1' satu epoch, SPRT ALARM",
              len(d_strip["aliran"]["escape"]["epoch"]) == 1
              and d_strip["aliran"]["escape"]["epoch"][0]["status"]
              == "ALARM")
        d_tabrak = drift_report(drift_recs("E", epoch="(tanpa epoch)"))
        check("drift MINOR-2: epoch '(tanpa epoch)' ditolak tidak sah",
              d_tabrak["baris_tidak_sah"] == 1
              and d_tabrak["aliran"]["escape"]["n"] == 0)
        d_nonkon = drift_report(drift_recs(".", epoch="e1")
                                + drift_recs(".", epoch="e2")
                                + drift_recs(".", epoch="e1"))
        check("drift MINOR-2: epoch non-kontigu ditandai+diperingatkan",
              d_nonkon["aliran"]["escape"]["epoch"][0]["non_kontigu"]
              and any("non-kontigu" in w
                      for w in d_nonkon["peringatan"]))
        # EGM MINOR-3: peringatan CUSUM menampilkan S saat alarm,
        # bukan S kini yang sudah turun ke 0.
        d_saat = drift_report(drift_recs("EEE" + "." * 100))
        check("drift MINOR-3: S saat alarm 4,828 walau S kini 0",
              d_saat["aliran"]["escape"]["cusum"] == 0.0
              and d_saat["aliran"]["escape"]["cusum_saat_alarm"]
              == 4.828
              and any("S saat alarm=4.828" in w
                      for w in d_saat["peringatan"]))
        # Catatan EGM: drift-reset telanjang (tanpa oleh/alasan)
        # ditolak, latch CUSUM + alarm SPRT tidak lepas.
        d_telanjang = drift_report(
            drift_recs("EEE")
            + [{"kind": "drift-reset", "drift_aliran": "escape"}])
        check("drift catatan: reset telanjang ditolak, latch bertahan",
              d_telanjang["baris_tidak_sah"] == 1
              and d_telanjang["aliran"]["escape"]["cusum_alarm"]
              and d_telanjang["aliran"]["escape"]["reset_tercatat"]
              == 0)
        log_drift = write_log(d, drift_recs("E..E"), "runs-drift.jsonl")
        rep_drift = report(log_drift, str(Path(d) / "ov-drift.jsonl"))
        check("drift report(): ALARM di dict dan peringatan",
              rep_drift["drift"]["aliran"]["escape"]["status"] == "ALARM"
              and any("ALARM DRIFT escape" in w
                      for w in rep_drift["peringatan"]))
        cli_d = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()),
             "--log", log_drift, "--overrides",
             str(Path(d) / "ov-drift.jsonl")],
            capture_output=True, text=True)
        check("drift CLI: ALARM DRIFT tampil, exit 0",
              cli_d.returncode == 0
              and "ALARM DRIFT escape" in cli_d.stdout
              and "alarm drift SPRT" in cli_d.stdout)

    print(f"self-test: OK (monitor: {len(checks)} pemeriksaan — laju, tren, override, skor agen, drift SPRT/CUSUM)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log", default=str(DEFAULT_LOG))
    ap.add_argument("--json", action="store_true", help="keluaran JSON mentah")
    ap.add_argument("--override", action="store_true")
    ap.add_argument("--run-id", help="run_id atau ts run yang di-override")
    ap.add_argument("--old-verdict", help="verdict tercatat yang diharapkan")
    ap.add_argument("--new-verdict", help="verdict baru")
    ap.add_argument("--reason", help="alasan override")
    ap.add_argument("--who", help="siapa yang meng-override")
    ap.add_argument("--overrides", default=None,
                    help="berkas overrides (default: mengikuti direktori "
                         "--log — F-4 fix12c; eksplisit selalu menang)")
    ap.add_argument("--agent", action="store_true",
                    help="laporan skor kepercayaan agen (§17.6, KERANGKA Q6)")
    ap.add_argument("--claims", default=None,
                    help="berkas agent_claims.jsonl (default: "
                         "runs/agent_claims.jsonl)")
    ap.add_argument("--agent-add", action="store_true")
    ap.add_argument("--agent-close", action="store_true")
    ap.add_argument("--klaim-id", help="id klaim verifikasi (V-112)")
    ap.add_argument("--status", help="status penutupan klaim "
                    "(BERTAHAN/DIBANTAH/CELAH_CAKUPAN)")
    ap.add_argument("--oleh", help="siapa yang menutup klaim (EGM/parent)")
    ap.add_argument("--jenis-bantahan",
                    help="jenis bantahan (pohon-salah/hijau-palsu/lain)")
    ap.add_argument("--pernyataan", help="pernyataan klaim (HIJAU/LOLOS)")
    ap.add_argument("--cakupan",
                    help="cakupan klaim, dipisah koma (wajib diisi)")
    ap.add_argument("--di-luar-cakupan",
                    help="di luar cakupan, dipisah koma")
    ap.add_argument("--artefak-sha", help="sha artefak yang diklaim")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if args.agent_add:
        if not args.klaim_id or not args.pernyataan or not args.cakupan:
            ap.error("--agent-add butuh --klaim-id, --pernyataan, --cakupan")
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
            ap.error("--agent-close butuh --klaim-id, --status, --oleh")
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
    # F-4 (v1.4 fix12c): default --overrides mengikuti --log; bila
    # --log tidak diberikan, _default_overrides mengembalikan default
    # lama (runs/overrides.jsonl di samping skrip).
    overrides = args.overrides or str(_default_overrides(args.log))
    if args.override:
        if not args.run_id or not args.new_verdict or not args.reason or not args.who:
            ap.error("--override butuh --run-id, --new-verdict, --reason, --who")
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
