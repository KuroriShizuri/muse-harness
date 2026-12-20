#!/usr/bin/env python3
"""Urai teks verdict judge jadi JSON terstruktur + catat run ke log.

v1.2 — verdict DITURUNKAN harness dari jumlah temuan pemblokir, BUKAN
diambil dari kata judge. Judge tidak boleh mengisi verdict; bila ia
menulisnya, kata itu dicatat sebagai judge_verdict dan diabaikan bila
berbeda dengan verdict turunan (peringatan).

Penggunaan:
  python3 parse_verdict.py verdict.txt --backend kiro-web --model "Opus 5.5" \
      --project JLPT-Skills --version v2.0.1 --packet paket.txt --cost 1.46 \
      --rubric ../references/rubric_v1.2.yaml

Keluaran: JSON ke stdout (verdict turunan, judge_verdict, findings,
conflicts, cost, peringatan). Run tercatat ke runs/runs.jsonl (di samping
skrip ini) dengan sha256 paket + sha256 rubrik.

Aturan urai (heuristik — bila ragu, hasilnya UNCLEAR, jangan ditebak):
- judge_verdict: kata TIDAK VALID / VALID pertama yang TIDAK ternegasi
  di teks (apa yang judge tulis) — F-2 (v1.4 fix12a): pencocokan
  berbatas kata (\b) + negasi ("bukan X" tidak dihitung sebagai X;
  "TIDAK VALIDASI" bukan TIDAK VALID; "VALID" di dalam "TIDAK VALID"
  bukan verdict VALID tersendiri). verdict: TIDAK VALID bila ada ≥1
  temuan pemblokir; UNCLEAR bila judge menulis TIDAK VALID tanpa satu
  pun temuan pemblokir (kontradiksi — penolakan judge tanpa temuan
  yang bisa ditelusur harus ditinjau manusia, bukan diputus mesin ke
  arah lolos); VALID bila tidak ada pemblokir dan judge menulis VALID;
  UNCLEAR bila tidak ada kata verdict dan tidak ada temuan.
- Temuan: baris "T1 — ...", "T2 - ...", atau "T1. ..." (spasi awal baris
  diizinkan). Token terstruktur yang diurai bila ada: [K-XXX-NN] (kriteria
  rubrik), [EV-01, EV-02] (ID bukti), kutipan: "..." (kutipan verbatim).
- Penomoran temuan harus T1..Tn berurutan tanpa lompat/duplikat.
- Bila --packet diberikan: tiap temuan wajib punya bukti_ids yang
  semuanya ada di paket; kutipan (bila ada) wajib substring dari paket.
  Temuan tanpa bukti_ids atau dengan ID tak dikenal = peringatan keras.
- Bila --rubric diberikan: hash SHA-256 rubrik dihitung; bila teks verdict
  mengutip hash rubrik dan tidak cocok -> verdict DITOLAK (rejected=true).
  F-8 (v1.4 fix12a): SEMUA hash rubrik yang disebut dipertimbangkan —
  ditolak hanya bila tidak ada satu pun hash yang cocok (kecocokan
  pertama menang salah menolak verdict yang menyebut hash salah dulu
  lalu hash benar).
- Putusan konflik: baris berbentuk "Nama: ...tetap/dipertahankan/ditutup..."
  (mis. "〜ぬ: tetap N2."). Hanya baris berpola itu yang diambil, apa adanya;
  bila tidak ada, conflicts = [] dan bukan berarti konflik tidak diputus —
  judge tetap harus memutuskannya di teks verdict, dan manusia yang membaca.
  F-9 (v1.4 fix12a): baris berlabel catatan biasa ("Catatan:", "Keterangan:",
  ...) BUKAN konflik meski mengandung kata keputusan — kata pertama label
  ada di stoplist LABEL_CATATAN.
- Keputusan konflik TIDAK DAPAT DIPUTUSKAN (F-J13B-5, T-44 v1.4 fix2;
  T-55 v1.4 fix4; T-59 v1.4 fix7): frasa itu dihitung sebagai keputusan
  HANYA bila (a1) [nomor +] label kata (Putusan/Jawaban/Keputusan/
  Kesimpulan/Konflik/Verdict) diikuti pemisah ':' / '—' / '–' / '-' —
  teks lanjutan diizinkan; (a2) nomor + pemisah — teks lanjutan
  diizinkan; (a3) nomor N./N)/(N) + frasa diikuti pemisah + teks, atau
  frasa di AKHIR baris; atau (b) frasa itu SENDIRI membentuk seluruh
  baris (titik akhir opsional). Singkatan "TDD" diterima HANYA di
  cabang berlabel (a1) — di (a2), (a3), dan (b) hanya frasa lengkap:
  baris daftar berkode seperti "3. TDD - tidak dipakai …" atau
  "2) TDD: …" dan baris "TDD" saja BUKAN keputusan. Label TANPA
  pemisah dan prosa bernomor ("1. Tidak dapat diputuskan bahwa ...")
  BUKAN keputusan — pemisah WAJIB ada antara frasa dan teks lanjutan;
  pencocokan per baris (spasi/tab saja, bukan whitespace umum)
  sehingga tidak pernah lintas baris. Field
  `conflict_decision` = "TIDAK DAPAT DIPUTUSKAN", selain itu None. Field ini
  TIDAK mengubah verdict turunan (tanpa temuan dan tanpa kata VALID/TIDAK
  VALID, verdict tetap UNCLEAR); pengumpul memakai field ini untuk mengisi
  verdicts JSON kasus konflik. Format lain di luar pola di atas tetap
  dikumpulkan manual.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG = HERE.parent / "runs" / "runs.jsonl"

FINDING_RE = re.compile(r"(?m)^\s*(T\d+)\s*[—–\-.:]\s*(.+)$")
KRITERIA_RE = re.compile(r"\b(K-[A-Z]+-\d+)\b")
BUKTI_RE = re.compile(r"\b(EV-\d+)\b")
KUTIPAN_RE = re.compile(r'kutipan:\s*"([^"]+)"', re.IGNORECASE)
# F-J12-4: hash rubrik dijangkarkan ke baris yang menyebut "rubrik" —
# regex lama mengambil sha256 PERTAMA di teks verdict, sehingga verdict
# yang mengutip hash paket duluan tertolak padahal hash rubriknya benar.
RUBRIK_HASH_RE = re.compile(r"rubrik[^\n]{0,80}?sha256\s*[:=]?\s*([0-9a-f]{64})",
                            re.IGNORECASE)
# F-J13B-5: keputusan konflik — frasa TIDAK DAPAT DIPUTUSKAN sebagai
# jawaban. T-11 (v1.4): frasa HANYA dihitung sebagai keputusan bila
# (a) diawali label verdict (Putusan:/Jawaban:/Keputusan:/Kesimpulan:/
# Konflik:/Verdict: — boleh diikuti penomoran "(N)") atau penomoran
# "(N)"/"N" — teks lanjutan sesudah frasa diizinkan; ATAU (b) frasa itu
# SENDIRI membentuk seluruh baris (titik akhir opsional). Prosa bebas
# yang menyebut frasa di tengah kalimat ("Tidak dapat diputuskan bahwa
# sumber A salah, jadi ...") BUKAN keputusan. Aturan lama (prefiks
# opsional + IGNORECASE) salah membaca prosa itu sebagai keputusan.
# F-V14-2 (EGM v1.4): prefiks penomoran dibatasi \d{1,2} — tahun
# 4 digit ("2024 tidak dapat diputuskan ...") BUKAN penomoran dan
# tidak boleh dibaca sebagai keputusan.
# T-44 (v1.4 fix2, diperluas jawaban kirim-ulang): aturan DIPERKETAT.
# Label kata WAJIB diikuti ':' ("Putusan. ..." BUKAN keputusan);
# nomor WAJIB berbentuk N. / N) / (N) dan diikuti frasa di AKHIR baris,
# atau ':' (teks lanjutan diizinkan sesudah ':'). KRITIS: pola memakai
# [ \t] BUKAN \s — \s menelan newline sehingga "Konflik:\nTidak dapat
# diputuskan bahwa ..." cocok di Python tetapi None di Rust (per-baris):
# divergensi paritas yang tidak tertangkap "34/34". Normalisasi
# bullet/tebal seperti gema (T-19) — TAPI penomoran TIDAK dibuang
# (nomor adalah label keputusan di sini).
# T-55 (v1.4 fix4): recall T-44 turun — "(2) TIDAK DAPAT DIPUTUSKAN —
# kedua sumber…" dan "Putusan — TDD" menghasilkan None. Pemisah
# diperluas ':' -> ':' / '—' / '–' / '-' di (a1)/(a2), dan (a3) menerima
# frasa + pemisah + teks (bukan hanya frasa di AKHIR baris); frasa
# singkat "TDD" diterima di semua cabang (dengan word-boundary).
# Pemisah TETAP WAJIB antara frasa dan teks lanjutan — "(2) TIDAK DAPAT
# DIPUTUSKAN karena …" (tanpa pemisah) tetap None, begitu pula prosa
# "1. Tidak dapat diputuskan bahwa …".
# T-59 (v1.4 fix7): "TDD" HANYA di (a1) — di (a2)/(a3)/(b) hanya frasa
# lengkap. "TDD" di baris daftar berkode ("3. TDD - …", "2) TDD: …")
# atau sendirian ("TDD") bukan keputusan: bundle yang dinilai berisi
# kode + tes, dan singkatan itu cocok tanpa sadar konteks.
CONFLICT_DECISION_RE = re.compile(
    r"(?m)^[ \t]*(?:"
    # (a1) [nomor +] label kata + pemisah — teks lanjutan sesudah frasa diizinkan.
    #     SATU-SATUNYA cabang yang menerima singkatan "TDD" (T-59).
    r"(?:(?:\d{1,2}[.)]|\(\d{1,2}\))[ \t]+)?"
    r"(?:PUTUSAN|JAWABAN|KEPUTUSAN|KESIMPULAN|KONFLIK|VERDICT)"
    r"(?:[ \t]*\(\d{1,2}\))?[ \t]*[:—–-][ \t]*(?:TIDAK DAPAT DIPUTUSKAN|TDD)\b"
    # (a2) nomor + pemisah + frasa lengkap — teks lanjutan diizinkan.
    r"|\d{1,2}[ \t]*[:—–-][ \t]*TIDAK DAPAT DIPUTUSKAN\b"
    # (a3) nomor N. / N) / (N) + frasa lengkap + (pemisah + teks | akhir baris).
    r"|(?:\d{1,2}[.)]|\(\d{1,2}\))[ \t]+TIDAK DAPAT DIPUTUSKAN\b"
    r"(?:[ \t]*[:—–-][ \t]*.+|[ \t]*\.?[ \t]*$)"
    # (b) frasa lengkap sendiri sebagai seluruh baris.
    r"|TIDAK DAPAT DIPUTUSKAN[ \t]*\.?[ \t]*$"
    r")",
    re.IGNORECASE)


def _normalisasi_baris_keputusan(ln):
    """T-44 (v1.4 fix2): normalisasi baris untuk pencocokan keputusan
    konflik — seperti gema (T-19): buang satu penanda bullet/kutip di
    awal baris + hapus backtick dan **. Penomoran TIDAK dibuang (nomor
    adalah label keputusan di sini)."""
    s = ln.strip()
    s = re.sub(r"^(?:[-*+>•][ \t]+)", "", s)
    s = s.replace("`", "").replace("**", "")
    return s.strip()


# M-1 (v1.4 fix29, Opus #12): DUA aturan lewati-tanda-baca, bukan satu.
# Aturan lama (F-2R fix22a + M-2 fix23b) memakai SATU set untuk "bukan"
# DAN kata_kecuali ("tidak"/"TIDAK") — termasuk titik dua, koma, dan
# keluarga dash. Akibatnya negator menyeberangi pemisah kalimat:
# "Bukan — TIDAK VALID" dibaca ternegasi (judge VALID yang salah) dan
# "Tidak — pemblokir" dibaca bukan pemblokir (severity hilang) — repro
# Opus #12. Aturan baru, per saran Opus:
#  - "bukan": hanya tanda PEMBUNGKUS (kutip + kurung) + spasi/tab.
#    Titik dua/koma/titik koma/dash TIDAK dilewati — "bukan: TIDAK
#    VALID", "bukan — TIDAK VALID" kini TIDAK ternegasi.
#  - kata_kecuali ("tidak"/"TIDAK"): spasi/tab SAJA — negator harus
#    kata yang tepat sebelum target tanpa pemisah apa pun.
# M-1 (v1.4 fix30, EGM merge-level fix29): set lewati LAMA fix23
# dipulihkan HANYA untuk cek kata_kecuali di SITUS VERDICT
# (`_TANDA_BACA_LEWAT_VERDICT`, salinan persis `_TANDA_BACA_LEWAT`
# push clone e9ba550 — diverifikasi dari disk). fix29 mempersempit
# cek kata_kecuali menjadi spasi/tab di SEMUA situs, padahal saran
# Opus (1) eksplisit hanya untuk `_severity` — di situs verdict,
# "TIDAK" adalah kata pertama frasa verdict itu sendiri, jadi
# "TIDAK — VALID" / "TIDAK: VALID" / "TIDAK (VALID)" harus tetap
# mengecualikan VALID (→ UNCLEAR, fail-closed, seperti fix23).
# `_severity` TETAP memakai spasi/tab (resep Opus, fail-closed).
# M-1 (v1.4 fix31, Opus #13 N-1): set lewati LAMA fix23 dipulihkan
# JUGA untuk cek "bukan" di SITUS VERDICT (`lewati_bukan` =
# `_TANDA_BACA_LEWAT_VERDICT`). Arah aman bergantung target: target
# TIDAK VALID/pemblokir → set SEMPIT (pembungkus + spasi/tab) aman,
# target VALID → set LEBAR (lama fix23) aman — kalau negasi salah
# dilewatkan, penolakan dihitung VALID (fail-open). Saran (2) Opus #12
# dirumuskan untuk target TIDAK VALID; fix29 menerapkannya juga ke
# target VALID sehingga arah aman terbalik. Situs lain tetap default.
_TANDA_BACA_LEWAT_VERDICT = " \t\"'()[]{}:;,\u201c\u201d\u2018\u2019\u2014\u2013-"
_TANDA_BACA_BUKAN = " \t\"'()[]{}“”‘’"
_TANDA_BACA_KECUALI = " \t"


def _hyphen_pengikat(teks, i):
    """True bila teks[i-1] adalah hyphen-minus "-" yang mengikat kompon
    (fix29b): karakter tepat sebelumnya (teks[i-2]) adalah karakter
    kata (huruf/digit/underscore). "-" di antara dua karakter kata
    adalah pengikat kompon ("bukan-VALID" = satu kata majemuk), bukan
    pemisah kalimat — jadi pemindaian mundur BOLEH melewatinya.
    "-" yang diapit spasi ("bukan - TIDAK VALID") atau di awal teks
    BUKAN pengikat dan tetap memblokir. Em-dash U+2014 / en-dash
    U+2013 BUKAN hyphen-minus dan tidak pernah dilewati — M-1 tidak
    hidup kembali (repro vc69 memakai em-dash)."""
    return i >= 2 and teks[i - 1] == "-" and (teks[i - 2].isalnum() or teks[i - 2] == "_")


def _kata_sebelumnya(teks, posisi, lewati):
    """Kata terakhir sebelum posisi (karakter di `lewati` di ujung
    dibuang); None bila tidak ada kata. Pindai mundur tanpa menyalin
    prefiks (teks verdict bisa sangat panjang — S3.6: 100 ribu temuan).
    Aturan pengikat kompon (fix29b) berlaku untuk semua set lewati (tiga):
    hyphen-minus "-" dilewati hanya bila mengikat kompon (lihat
    `_hyphen_pengikat`); isi ketiga set TIDAK diubah."""
    i = posisi
    while i > 0 and (teks[i - 1] in lewati or _hyphen_pengikat(teks, i)):
        i -= 1
    j = i
    while j > 0 and (teks[j - 1].isalnum() or teks[j - 1] == "_"):
        j -= 1
    return teks[j:i] or None


def _frasa_tanpa_negasi(teks, pola, kata_kecuali=(), lewati_kecuali=None, lewati_bukan=None):
    """True bila `pola` (regex) cocok di `teks` dengan setidaknya satu
    kecocokan yang TIDAK ternegasi. Dua aturan lewati-tanda-baca
    (M-1, v1.4 fix29): "bukan" dicek sesudah tanda PEMBUNGKUS
    (kutip/kurung) + spasi/tab dilewati; kata_kecuali dicek sesudah
    spasi/tab SAJA — KECUALI di situs verdict, yang memakai set lama
    fix23 untuk KEDUA cek (`lewati_bukan=lewati_kecuali=
    _TANDA_BACA_LEWAT_VERDICT`, M-1 fix30 + fix31): di sana "TIDAK"
    adalah kata pertama frasa verdict itu sendiri, jadi "TIDAK —
    VALID" / "TIDAK: VALID" / "TIDAK (VALID)" tetap mengecualikan
    VALID dan "bukan — VALID" / "bukan: VALID" tetap ternegasi
    (→ UNCLEAR, fail-closed). Arah aman bergantung target: target
    TIDAK VALID/pemblokir → set sempit, target VALID → set lebar
    (set lama fix23). Aturan pengikat
    kompon (fix29b): hyphen-minus "-" dilewati bila mengikat kompon
    (karakter kata tepat sebelumnya) — "bukan-VALID" tetap ternegasi,
    "TIDAK-VALID" tetap dikecualikan; "-" ber-spasi / em-dash /
    en-dash tetap memblokir. F-2 (v1.4 fix12a): substring polos salah membaca
    "TIDAK VALIDASI" sebagai TIDAK VALID dan "bukan pemblokir"/
    "bukan TIDAK VALID" sebagai pemblokir/verdict. F-2R (v1.4 fix22a):
    "kata tepat sebelumnya" dihitung sesudah tanda baca dilewati —
    "bukan \"TIDAK VALID\"" juga ternegasi. M-2 (v1.4 fix23b):
    keluarga dash (`—`/`–`/`-`) JUGA dilewati — DIBATALKAN fix29 (untuk target TIDAK VALID/pemblokir; untuk target VALID dipulihkan fix31):
    "bukan — TIDAK VALID" kini TIDAK ternegasi (repro Opus #12).
    Hanya "bukan" yang diperlakukan sebagai negator secara default
    (bukan "tidak": "tidak" adalah bagian dari frasa verdict itu
    sendiri — "TIDAK VALID" — dan memperlakukannya sebagai negator
    butuh kajian lebih luas; varian yang dilaporkan stress test
    semuanya memakai "bukan"). T-79 (v1.4 fix16, dikoreksi fix29):
    "tidak" MENJADI negator bila dilewatkan eksplisit lewat
    `kata_kecuali` — sebagai negator hanya dipakai _severity untuk
    pemblokir/memblokir, yang hanya membaca judul temuan (bukan frasa
    verdict) — dan hanya bila "tidak" adalah kata yang TEPAT sebelum
    target (spasi/tab saja; "tidak — pemblokir" TIDAK dinegasikan).
    Di situs verdict, `kata_kecuali` yang sama ("TIDAK") dipakai sebagai
    PENGECUALI VALID, bukan negator: "TIDAK — VALID" / "TIDAK: VALID"
    tetap mengecualikan VALID (→ UNCLEAR)."""
    if lewati_kecuali is None:
        lewati_kecuali = _TANDA_BACA_KECUALI
    if lewati_bukan is None:
        lewati_bukan = _TANDA_BACA_BUKAN
    for m in re.finditer(pola, teks):
        kata = _kata_sebelumnya(teks, m.start(), lewati_bukan)
        if kata is not None and kata.upper() == "BUKAN":
            continue
        if kata_kecuali:
            kata_k = _kata_sebelumnya(teks, m.start(), lewati_kecuali)
            if kata_k is not None and kata_k.upper() in tuple(kata_kecuali):
                continue
        return True
    return False


# F-9 (v1.4 fix12a): kata pertama label baris catatan biasa — baris
# dengan label ini BUKAN keputusan konflik meski mengandung kata
# "tetap"/"dipertahankan"/"ditutup".
LABEL_CATATAN = {"catatan", "note", "notes", "keterangan", "peringatan", "informasi", "tambahan"}


def _severity(title):
    low = title.lower()
    # F-2 (v1.4 fix12a): batas kata + negasi — "bukan pemblokir" bukan
    # pemblokir; "pemblokiran" bukan "pemblokir".
    # T-79 (v1.4 fix16): "tidak" juga negator untuk pemblokir/memblokir
    # SAJA (judul temuan) — "tidak memblokir rilis" bukan pemblokir.
    # "tidak" di sini TIDAK menyentuh frasa verdict "TIDAK VALID":
    # _severity hanya membaca judul temuan, dan "tidak" berlaku hanya
    # bila ia kata TEPAT SEBELUM pemblokir/memblokir (spasi/tab saja,
    # M-1 fix29 — LEBIH ketat dari "bukan" yang masih boleh
    # menyeberangi kutip/kurung; "tidak — pemblokir" TIDAK dinegasikan).
    if _frasa_tanpa_negasi(low, r"\bpemblokir\b", ("TIDAK",)) or _frasa_tanpa_negasi(low, r"\bmemblokir\b", ("TIDAK",)):
        return "pemblokir"
    if _frasa_tanpa_negasi(low, r"\bdokumen\b"):
        return "dokumen"
    if _frasa_tanpa_negasi(low, r"\bminor\b"):
        return "minor"
    return "tidak-diketahui"


def parse_verdict(text, packet_text=None, rubric_hash=None, criteria_ids=None):
    upper = text.upper()
    # F-2 (v1.4 fix12a): batas kata + negasi. "VALID" di dalam
    # "TIDAK VALID" bukan verdict VALID tersendiri (kata sebelumnya
    # "TIDAK" mengecualikannya).
    if _frasa_tanpa_negasi(upper, r"\bTIDAK[ \t]+VALID\b"):
        judge_verdict = "TIDAK VALID"
    # M-1 (v1.4 fix30 + fix31, EGM merge-level fix29 + Opus #13 N-1):
    # situs verdict memakai set lewati LAMA fix23 untuk KEDUA cek
    # ("bukan" dan kata_kecuali) — "TIDAK"/"bukan" yang dipisah dari
    # "VALID" oleh pemisah apa pun tetap mengecualikan/menegasi VALID
    # (→ UNCLEAR, fail-closed, seperti e9ba550). Situs severity tetap
    # set sempit (default).
    elif _frasa_tanpa_negasi(upper, r"\bVALID\b", kata_kecuali=("TIDAK",), lewati_kecuali=_TANDA_BACA_LEWAT_VERDICT, lewati_bukan=_TANDA_BACA_LEWAT_VERDICT):
        judge_verdict = "VALID"
    else:
        judge_verdict = None

    findings = []
    for m in FINDING_RE.finditer(text):
        fid, rest = m.group(1), m.group(2).strip()
        krit = KRITERIA_RE.findall(rest)
        bukti = BUKTI_RE.findall(rest)
        kut = KUTIPAN_RE.search(rest)
        findings.append({
            "id": fid,
            "severity": _severity(rest),
            "title": rest[:200],
            "kriteria_id": krit[0] if krit else None,
            "bukti_ids": sorted(set(bukti), key=bukti.index),
            "kutipan": kut.group(1) if kut else None,
        })
    # hapus duplikat id (pakai kemunculan pertama)
    seen, uniq = set(), []
    for f in findings:
        if f["id"] not in seen:
            seen.add(f["id"])
            uniq.append(f)
    findings = uniq

    blockers = [f for f in findings if f["severity"] == "pemblokir"]
    if blockers:
        verdict = "TIDAK VALID"
    elif judge_verdict == "TIDAK VALID":
        # O-2: judge menolak tanpa satu pun temuan pemblokir — kontradiksi.
        # Jangan diputus mesin ke arah lolos (VALID); serahkan ke manusia.
        verdict = "UNCLEAR"
    elif judge_verdict == "VALID":
        verdict = "VALID"
    elif not findings:
        verdict = "UNCLEAR"
    else:
        verdict = "VALID"

    warnings = []
    if verdict == "UNCLEAR":
        if judge_verdict == "TIDAK VALID":
            warnings.append("judge menulis TIDAK VALID tanpa satu pun temuan pemblokir — kontradiksi, periksa manual")
        else:
            warnings.append("tidak ada kata VALID/TIDAK VALID yang jelas — periksa manual")
    if judge_verdict is not None and judge_verdict != verdict and verdict != "UNCLEAR":
        warnings.append(f"verdict judge ({judge_verdict}) diabaikan; "
                        f"verdict diturunkan dari temuan: {verdict}")
    # penomoran berurutan T1..Tn
    expected = [f"T{i + 1}" for i in range(len(findings))]
    if [f["id"] for f in findings] != expected:
        warnings.append("penomoran temuan tidak berurutan T1..Tn (ada lompat/duplikat) — periksa manual")
    if criteria_ids is not None:
        for f in findings:
            if f["kriteria_id"] and f["kriteria_id"] not in criteria_ids:
                warnings.append(f"{f['id']} merujuk kriteria tidak dikenal: {f['kriteria_id']}")
    if packet_text is not None:
        known_ev = set(BUKTI_RE.findall(packet_text))
        for f in findings:
            if not f["bukti_ids"]:
                # F-J12-3: hanya peringatan keras (wajib ditinjau manusia),
                # bukan "ditolak" — temuan tetap dihitung ke verdict turunan
                # (menolak justru permisif: pemblokir tanpa bukti akan hilang).
                warnings.append(f"{f['id']} tanpa bukti_ids — peringatan keras, wajib ditinjau manusia")
            else:
                bad = [b for b in f["bukti_ids"] if b not in known_ev]
                if bad:
                    warnings.append(f"{f['id']} merujuk bukti tidak dikenal: {', '.join(bad)}")
            if f["kutipan"] and f["kutipan"] not in packet_text:
                warnings.append(f"{f['id']} kutipan tidak ditemukan verbatim di paket")
    rubric_hash_match = None
    rejected = False
    if rubric_hash is not None:
        # F-8 (v1.4 fix12a): pertimbangkan SEMUA hash rubrik yang
        # disebut — kecocokan pertama menang salah menolak verdict yang
        # menyebut hash salah dulu lalu hash benar. Ditolak hanya bila
        # tidak ada satu pun hash yang cocok.
        semua_hash = RUBRIK_HASH_RE.findall(text)
        if semua_hash:
            rubric_hash_match = any(h.lower() == rubric_hash.lower() for h in semua_hash)
            if not rubric_hash_match:
                rejected = True
                warnings.append("hash rubrik tidak cocok — verdict DITOLAK, ulangi dengan rubrik benar")
            else:
                # T-78 (v1.4 fix16): hash campuran — hash yang cocok ada
                # di samping hash yang tidak cocok. Verdict TIDAK berubah
                # (sudah benar); hanya peringatan, karena judge mungkin
                # menyalin baris hash dari paket padahal memakai rubrik
                # lain. Perbandingan tak-cocok case-insensitive, sama
                # seperti uji kecocokan di atas.
                tak_cocok = [h for h in semua_hash if h.lower() != rubric_hash.lower()]
                if tak_cocok:
                    warnings.append("hash rubrik lain ikut disebut dan tidak cocok: "
                                    + tak_cocok[0][:12])

    conflicts = []
    for m in re.finditer(r"(?m)^\s*(.+?):\s*(.*\b(tetap|dipertahankan|ditutup)\b.*)$", text):
        # F-9 (v1.4 fix12a): baris berlabel catatan biasa bukan konflik.
        label = m.group(1).strip()
        kata_pertama = label.split()[0].lower() if label.split() else ""
        if kata_pertama in LABEL_CATATAN:
            continue
        conflicts.append({"text": m.group(0).strip()[:200]})
    # F-J13B-5: keputusan konflik sebagai field terstruktur (atau None).
    # T-44 (v1.4 fix2): normalisasi per baris dulu (bullet/tebal), lalu
    # cocokkan — regex memakai [ \t] (bukan \s) sehingga tidak pernah
    # menelan newline dan tidak cocok lintas baris (paritas dengan Rust).
    teks_keputusan = "\n".join(_normalisasi_baris_keputusan(ln) for ln in text.splitlines())
    m_conf = CONFLICT_DECISION_RE.search(teks_keputusan)
    conflict_decision = "TIDAK DAPAT DIPUTUSKAN" if m_conf else None
    cost = None
    m = re.search(r"Est\.?\s*Credits\s*Used:\s*([0-9]+(?:[.,][0-9]+)?)", text)
    if not m:
        m = re.search(r"([0-9]+(?:[.,][0-9]+)?)\s*kredit", text, re.IGNORECASE)
    if m:
        cost = float(m.group(1).replace(",", "."))
    return {"verdict": verdict, "judge_verdict": judge_verdict,
            "findings": findings, "conflicts": conflicts,
            "conflict_decision": conflict_decision,
            "cost": cost, "warnings": warnings,
            "rubric_hash_match": rubric_hash_match, "rejected": rejected}


def load_rubric(path):
    """Baca rubric YAML (subset yaml_lite) -> (sha256, {id kriteria}).

    R-1 (v1.4 fix14): bentuk rubrik divalidasi DI SINI, bukan di pemanggil
    — fungsi ini juga dipakai run_judge.py, jadi satu choke point menutup
    kedua CLI. Pesan cerminan load_rubric Rust (parse_verdict.rs);
    galat bentuk adalah YamlLiteError (subclass ValueError) sehingga
    ditangkap jalur bersih main() parse_verdict (exit 1) maupun
    run_judge (exit 3).
    """
    sys.path.insert(0, str(HERE))
    from yaml_lite import load_file, YamlLiteError
    data = load_file(path)
    if not isinstance(data, dict) or "criteria" not in data:
        raise YamlLiteError("rubrik tidak punya 'criteria'")
    criteria = data["criteria"]
    if not isinstance(criteria, list):
        raise YamlLiteError("'criteria' bukan daftar")
    ids = set()
    for c in criteria:
        # Paritas Rust: id harus string (Rust: as_str()) — id angka/dict
        # ditolak dengan pesan yang sama seperti entri tanpa id.
        if not isinstance(c, dict) or not isinstance(c.get("id"), str):
            raise YamlLiteError("entri criteria tanpa 'id'")
        ids.add(c["id"])
    h = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return h, ids


def self_test():
    pkt = "Rubrik: rubric_v1.2.yaml sha256 " + "a" * 64 + "\n## BUKTI\n- EV-01 [tes] — golden 7/7\n- EV-02 [angka] — konsistensi 42/0\n"
    v = parse_verdict(
        "Putusan: TIDAK VALID.\nRubrik: rubric_v1.2.yaml sha256 " + "a" * 64 + "\n"
        "T1 — [K-TEST-03] [EV-01] Memblokir. X salah. kutipan: \"golden 7/7\"\n"
        "T2 — [K-DOC-02] [EV-02] Dokumen. Y kurang.\n(2) Konflik terbuka\n〜ぬ: tetap N2.\n"
        "に決まって: N3 dipertahankan, konflik ditutup.\nEst. Credits Used: 1.45",
        packet_text=pkt, rubric_hash="a" * 64, criteria_ids={"K-TEST-03", "K-DOC-02"})
    assert v["verdict"] == "TIDAK VALID" and v["judge_verdict"] == "TIDAK VALID", v
    assert [f["id"] for f in v["findings"]] == ["T1", "T2"], v
    assert v["findings"][0]["severity"] == "pemblokir", v
    assert v["findings"][0]["kriteria_id"] == "K-TEST-03", v
    assert v["findings"][0]["bukti_ids"] == ["EV-01"], v
    assert v["findings"][0]["kutipan"] == "golden 7/7", v
    assert v["cost"] == 1.45, v
    assert len(v["conflicts"]) == 2, v
    assert "tetap N2" in v["conflicts"][0]["text"], v
    assert v["rubric_hash_match"] is True and v["rejected"] is False, v
    assert v["warnings"] == [], v
    assert v["conflict_decision"] is None, v  # F-J13B-5: "(2) Konflik terbuka" bukan keputusan
    # VALID + minor saja = tidak ada warning (temuan tanpa bukti tetap diwarning bila ada paket)
    v2 = parse_verdict("Putusan: VALID, boleh push.\nT1 — Minor. Typo di README.")
    assert v2["verdict"] == "VALID" and len(v2["findings"]) == 1, v2
    assert v2["warnings"] == [], v2
    # VALID ditulis judge tapi ada pemblokir -> verdict turunan TIDAK VALID + warning
    v2b = parse_verdict("Putusan: VALID, boleh push.\nT1 — Memblokir. X salah.")
    assert v2b["verdict"] == "TIDAK VALID" and v2b["judge_verdict"] == "VALID", v2b
    assert any("diabaikan" in w for w in v2b["warnings"]), v2b
    # O-2: TIDAK VALID ditulis judge tanpa satu pun pemblokir -> UNCLEAR
    # (kontradiksi, ditinjau manusia — BUKAN turunan VALID yang permisif).
    v2c = parse_verdict("Putusan: TIDAK VALID.\nT1 — Minor. Typo.")
    assert v2c["verdict"] == "UNCLEAR" and v2c["judge_verdict"] == "TIDAK VALID", v2c
    assert any("kontradiksi" in w for w in v2c["warnings"]), v2c
    v2d = parse_verdict("Putusan: TIDAK VALID.")
    assert v2d["verdict"] == "UNCLEAR" and v2d["judge_verdict"] == "TIDAK VALID", v2d
    assert any("kontradiksi" in w for w in v2d["warnings"]), v2d
    # F-J12-5: temuan ter-indentasi tetap tertangkap (verdict tidak berbalik VALID)
    v_ind = parse_verdict("Putusan: TIDAK VALID.\n  T1 — Memblokir. X salah.")
    assert [f["id"] for f in v_ind["findings"]] == ["T1"], v_ind
    assert v_ind["verdict"] == "TIDAK VALID", v_ind
    # F-J12-4 (vektor jebakan): hash paket disebut DULUAN, hash rubrik
    # benar belakangan -> hash rubrik tetap dikenali, verdict tidak ditolak.
    v8 = parse_verdict("Paket yang dinilai: sha256 " + "9" * 64 + "\n"
                       "Rubrik: rubric_v1.2.yaml sha256 " + "a" * 64 + "\nPutusan: VALID.",
                       rubric_hash="a" * 64)
    assert v8["rubric_hash_match"] is True and v8["rejected"] is False, v8
    v3 = parse_verdict("Saya sudah membaca semuanya.")
    assert v3["verdict"] == "UNCLEAR" and v3["warnings"], v3
    # penomoran lompat
    v4 = parse_verdict("T1 — Minor. A.\nT3 — Minor. B.")
    assert any("penomoran" in w for w in v4["warnings"]), v4
    # bukti tidak dikenal + tanpa bukti + kutipan tak ditemukan
    v5 = parse_verdict("T1 — [EV-99] Memblokir. X.\nT2 — Dokumen. Y. kutipan: \"tidak ada di paket\"\nT3 — Minor. Z.",
                       packet_text=pkt)
    assert any("EV-99" in w for w in v5["warnings"]), v5
    assert any("T2 tanpa bukti" in w for w in v5["warnings"]), v5
    assert any("kutipan tidak ditemukan" in w for w in v5["warnings"]), v5
    # kriteria tidak dikenal
    v6 = parse_verdict("T1 — [K-XXX-99] Minor. A.", criteria_ids={"K-TEST-03"})
    assert any("K-XXX-99" in w for w in v6["warnings"]), v6
    # hash rubrik tidak cocok -> ditolak
    v7 = parse_verdict("Rubrik: rubric_v1.2.yaml sha256 " + "b" * 64 + "\nPutusan: VALID.",
                       rubric_hash="a" * 64)
    assert v7["rubric_hash_match"] is False and v7["rejected"] is True, v7
    assert any("DITOLAK" in w for w in v7["warnings"]), v7
    # F-J13B-5: keputusan konflik TIDAK DAPAT DIPUTUSKAN di-emit sebagai
    # conflict_decision (tidak mengubah verdict turunan).
    vc1 = parse_verdict("Putusan: TIDAK DAPAT DIPUTUSKAN.\n"
                        "〜ぬ: tetap N2 (dua sumber bertentangan, tidak ada bukti tingkat 1-2).")
    assert vc1["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc1
    assert vc1["verdict"] == "UNCLEAR", vc1  # tanpa temuan + tanpa kata VALID/TIDAK VALID
    # format "(2)" + baris sendiri + "Jawaban (2):"
    vc1b = parse_verdict("(2) TIDAK DAPAT DIPUTUSKAN")
    assert vc1b["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc1b
    vc1c = parse_verdict("Jawaban (2): TIDAK DAPAT DIPUTUSKAN")
    assert vc1c["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc1c
    # konflik diputus + blocker kontradiktif -> conflict_decision tetap
    # di-emit, verdict turunan TIDAK VALID (pemblokir menang).
    vc2 = parse_verdict("Putusan: TIDAK DAPAT DIPUTUSKAN.\n"
                        "T1 — [K-CONF-01] Memblokir. Level salah.")
    assert vc2["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc2
    assert vc2["verdict"] == "TIDAK VALID", vc2
    # konflik tanpa keputusan -> None (pengumpul manual, seperti sebelumnya)
    vc3 = parse_verdict("Putusan: TIDAK VALID.\n〜ぬ: tetap N2.\nT1 — [K-DOC-01] Dokumen. X.")
    assert vc3["conflict_decision"] is None, vc3
    # tidak ada false positive: frasa di prosa bebas bukan keputusan
    vc4 = parse_verdict("Putusan: VALID.\nKasus ini jelas dan TIDAK DAPAT DIPUTUSKAN bukan jawabannya.")
    assert vc4["conflict_decision"] is None, vc4
    # T-11 (v1.4): breaker Opus — prosa "Tidak dapat diputuskan bahwa
    # sumber A salah, jadi ..." BUKAN keputusan konflik.
    vc5 = parse_verdict("Tidak dapat diputuskan bahwa sumber A salah, jadi saya lanjutkan ke temuan berikutnya.")
    assert vc5["conflict_decision"] is None, vc5
    # T-11: frasa sebagai SELURUH baris (tanpa label) tetap keputusan.
    vc6 = parse_verdict("Tidak dapat diputuskan.")
    assert vc6["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc6
    vc6b = parse_verdict("  TIDAK DAPAT DIPUTUSKAN  ")
    assert vc6b["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc6b
    # T-11: label + alasan lanjutan tetap keputusan (bukan prosa bebas).
    vc7 = parse_verdict("Putusan: TIDAK DAPAT DIPUTUSKAN karena kedua sumber bertentangan dan tidak ada bukti tingkat 1-2.")
    assert vc7["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc7
    # F-V14-2 (EGM v1.4): tahun 4 digit BUKAN penomoran — "2024 tidak
    # dapat diputuskan ..." tanpa baris Putusan apa pun -> None.
    vc8 = parse_verdict("〜ぬ: tetap N2 (dua sumber bertentangan).\n"
                        "2024 tidak dapat diputuskan karena data berubah.")
    assert vc8["conflict_decision"] is None, vc8
    # F-V14-2: penomoran 2 digit tetap keputusan; penomoran 3 digit
    # bukan (batas \d{1,2}).
    vc8b = parse_verdict("(12) TIDAK DAPAT DIPUTUSKAN")
    assert vc8b["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc8b
    vc8c = parse_verdict("123. TIDAK DAPAT DIPUTUSKAN")
    assert vc8c["conflict_decision"] is None, vc8c
    # T-44 (v1.4 fix2): prosa BERNOMOR bukan keputusan — "1. Tidak dapat
    # diputuskan bahwa ..." harus None (dulu cocok lewat prefiks nomor).
    vc9 = parse_verdict("1. Tidak dapat diputuskan bahwa sumber A salah, jadi saya lanjutkan ke temuan berikutnya.")
    assert vc9["conflict_decision"] is None, vc9
    # T-44: bullet + tebal dinormalisasi seperti gema (T-19) — "- **Putusan:**"
    # harus cocok (dulu None).
    vc10 = parse_verdict("- **Putusan:** TIDAK DAPAT DIPUTUSKAN")
    assert vc10["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc10
    # T-44: label TANPA ':' bukan keputusan.
    vc11 = parse_verdict("Putusan. TIDAK DAPAT DIPUTUSKAN")
    assert vc11["conflict_decision"] is None, vc11
    # T-44: nomor + ':' dengan teks lanjutan tetap keputusan.
    vc12 = parse_verdict("2: TIDAK DAPAT DIPUTUSKAN karena kedua sumber bertentangan.")
    assert vc12["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc12
    # T-44 (kirim-ulang): LINTAS BARIS bukan keputusan — label di baris 1,
    # frasa di baris 2. Regex [ \t] tidak menelan newline (paritas Rust).
    vc13 = parse_verdict("Konflik:\nTidak dapat diputuskan bahwa sumber A salah, jadi saya lanjutkan.")
    assert vc13["conflict_decision"] is None, vc13
    # T-44 (kirim-ulang): label tanpa pemisah + teks lanjutan bukan keputusan.
    vc14 = parse_verdict("Konflik tidak dapat diputuskan dari paket, tetapi perubahan melanggar K-DATA-02")
    assert vc14["conflict_decision"] is None, vc14
    # T-55 (v1.4 fix4): recall T-44 turun — nomor + frasa + pemisah
    # + teks, dan label + pemisah + "TDD", harus cocok; frasa + teks
    # TANPA pemisah tetap None (pengunci batas).
    vc15 = parse_verdict("(2) TIDAK DAPAT DIPUTUSKAN — kedua sumber bertentangan.")
    assert vc15["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc15
    vc16 = parse_verdict("(2) TIDAK DAPAT DIPUTUSKAN: karena kedua sumber bertentangan.")
    assert vc16["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc16
    vc17 = parse_verdict("Putusan — TDD")
    assert vc17["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc17
    vc18 = parse_verdict("(2) TIDAK DAPAT DIPUTUSKAN karena kedua sumber bertentangan.")
    assert vc18["conflict_decision"] is None, vc18
    vc19 = parse_verdict("Putusan — TIDAK DAPAT DIPUTUSKAN karena kedua sumber bertentangan.")
    assert vc19["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc19
    # T-59 (v1.4 fix7): "TDD" HANYA di (a1) — baris "TDD" saja, dan
    # baris daftar berkode "3. TDD - …" / "2) TDD: …", BUKAN keputusan.
    # (vc20 berubah dari fix4: dulu "TDD" saja = keputusan.)
    vc20 = parse_verdict("TDD")
    assert vc20["conflict_decision"] is None, vc20
    vc21 = parse_verdict("3. TDD - tidak dipakai di modul ini")
    assert vc21["conflict_decision"] is None, vc21
    vc22 = parse_verdict("2) TDD: tes ditulis sesudah kode")
    assert vc22["conflict_decision"] is None, vc22
    # F-2 (v1.4 fix12a): batas kata + negasi pada verdict/severity.
    # S3.1: "TIDAK VALIDASI" bukan verdict.
    vc23 = parse_verdict("Putusan: TIDAK VALIDASI.")
    assert vc23["judge_verdict"] is None and vc23["verdict"] == "UNCLEAR", vc23
    # S3.2: "bukan pemblokir" -> severity dokumen (judul "Dokumen: ..."), verdict VALID.
    vc24 = parse_verdict("Putusan: VALID.\nT1 — Dokumen: ini bukan pemblokir, hanya catatan.")
    assert vc24["verdict"] == "VALID" and vc24["findings"][0]["severity"] == "dokumen", vc24
    # S3.4: "bukan TIDAK VALID" bukan verdict.
    vc25 = parse_verdict("Putusan: bukan TIDAK VALID.")
    assert vc25["judge_verdict"] is None and vc25["verdict"] == "UNCLEAR", vc25
    # "bukan VALID" bukan verdict.
    vc26 = parse_verdict("Putusan: bukan VALID.")
    assert vc26["judge_verdict"] is None and vc26["verdict"] == "UNCLEAR", vc26
    # Negasi + verdict asli: verdict asli tetap dihitung.
    vc27 = parse_verdict("Putusan: VALID. Catatan: ini bukan TIDAK VALID.")
    assert vc27["judge_verdict"] == "VALID" and vc27["verdict"] == "VALID", vc27
    # F-2R (v1.4 fix22a, regresi parsial F-2 — stress test #2 S3.4):
    # "bukan" yang terpisah satu tanda baca dari frasa target tetap
    # negator — bentuk ber-tanda-baca harus VALID, bukan TIDAK VALID.
    # vc54 = kalimat yang sama persis dengan reproduksi S3.4.
    vc54 = parse_verdict('Menurut saya ini bukan "TIDAK VALID", melainkan VALID. Tidak ada temuan.')
    assert vc54["judge_verdict"] == "VALID" and vc54["verdict"] == "VALID", vc54
    vc55 = parse_verdict("Putusan: bukan 'TIDAK VALID', melainkan VALID.")
    assert vc55["judge_verdict"] == "VALID" and vc55["verdict"] == "VALID", vc55
    vc56 = parse_verdict("Putusan: bukan (TIDAK VALID), melainkan VALID.")
    assert vc56["judge_verdict"] == "VALID" and vc56["verdict"] == "VALID", vc56
    # M-1 (v1.4 fix29): titik dua BUKAN pembungkus — "bukan: TIDAK
    # VALID" tidak lagi ternegasi (dulu VALID/VALID, kini TIDAK VALID
    # tanpa pemblokir -> UNCLEAR).
    vc57 = parse_verdict("Putusan: bukan: TIDAK VALID, melainkan VALID.")
    assert vc57["judge_verdict"] == "TIDAK VALID" and vc57["verdict"] == "UNCLEAR", vc57
    # Kutip tipografis (sejenis kutip ASCII) juga dilewati.
    vc58 = parse_verdict("Putusan: bukan \u201cTIDAK VALID\u201d, melainkan VALID.")
    assert vc58["judge_verdict"] == "VALID" and vc58["verdict"] == "VALID", vc58
    vc59 = parse_verdict("Putusan: bukan \u2018TIDAK VALID\u2019, melainkan VALID.")
    assert vc59["judge_verdict"] == "VALID" and vc59["verdict"] == "VALID", vc59
    # Kontrol negatif: kutip TANPA "bukan" bukan negasi — verdict
    # TIDAK VALID tetap berdiri (tanpa temuan -> UNCLEAR).
    vc60 = parse_verdict('Putusan: "TIDAK VALID".')
    assert vc60["judge_verdict"] == "TIDAK VALID" and vc60["verdict"] == "UNCLEAR", vc60
    # Kontrol negatif: titik TIDAK dilewati — "bukan." menutup kalimat,
    # negator tidak menyeberangi batas kalimat.
    vc61 = parse_verdict("Putusan: bukan. TIDAK VALID.")
    assert vc61["judge_verdict"] == "TIDAK VALID" and vc61["verdict"] == "UNCLEAR", vc61
    # M-2 (v1.4 fix23b, EGM merge-level fix22): keluarga dash juga
    # dilewati saat memindai mundur — DIBATALKAN fix29 (M-1 Opus #12):
    # dash adalah pemisah kalimat, bukan pembungkus — "bukan" yang
    # terpisah satu dash dari frasa target TIDAK lagi negator (target TIDAK VALID), di
    # Python dan Rust (paritas diikat diff_test vektor 46-52).
    vc62 = parse_verdict("Putusan: bukan — TIDAK VALID, melainkan VALID.")
    assert vc62["judge_verdict"] == "TIDAK VALID" and vc62["verdict"] == "UNCLEAR", vc62
    vc63 = parse_verdict("Putusan: bukan – TIDAK VALID, melainkan VALID.")
    assert vc63["judge_verdict"] == "TIDAK VALID" and vc63["verdict"] == "UNCLEAR", vc63
    vc64 = parse_verdict("Putusan: bukan - TIDAK VALID, melainkan VALID.")
    assert vc64["judge_verdict"] == "TIDAK VALID" and vc64["verdict"] == "UNCLEAR", vc64
    # Kontrol kompon (fix29b): "bukan-VALID" (tanpa spasi) — hyphen
    # adalah PENGIKAT kompon (karakter kata "n" tepat sebelum "-"),
    # jadi "bukan" tetap negator: judge None -> UNCLEAR (kembali
    # fail-closed seperti fix23; klaim fix29 bahwa kompon dibaca VALID
    # dibatalkan — harness dirancang menangani teks judge berantakan).
    vc65 = parse_verdict("Putusan: bukan-VALID.")
    assert vc65["judge_verdict"] is None and vc65["verdict"] == "UNCLEAR", vc65
    # Kontrol severity: "bukan — pemblokir" tetap DIHITUNG sebagai
    # pemblokir (em-dash pemisah, bukan pengikat); kompon
    # "bukan-pemblokir" tetap TERNEGASI (hyphen pengikat) — severity
    # tidak-diketahui, dan tanpa pemblokir verdict jatuh UNCLEAR.
    vc66 = parse_verdict("Putusan: TIDAK VALID.\nT1 — bukan — pemblokir: data hilang.")
    assert vc66["findings"][0]["severity"] == "pemblokir", vc66
    assert vc66["verdict"] == "TIDAK VALID", vc66
    vc67 = parse_verdict("Putusan: TIDAK VALID.\nT1 — bukan-pemblokir: data hilang.")
    assert vc67["findings"][0]["severity"] == "tidak-diketahui", vc67
    assert vc67["verdict"] == "UNCLEAR", vc67
    # Kontrol kompon (fix29b): "TIDAK-VALID" — hyphen pengikat
    # (karakter kata "K" tepat sebelum "-"), jadi "VALID" tetap
    # dikecualikan oleh "TIDAK" lewat kata_kecuali: judge None ->
    # UNCLEAR (kembali fail-closed seperti fix23).
    vc68 = parse_verdict("Putusan: TIDAK-VALID.")
    assert vc68["judge_verdict"] is None and vc68["verdict"] == "UNCLEAR", vc68
    # M-1 (v1.4 fix29, Opus #12): repro verbatim — sebelum perbaikan
    # verdict VALID (salah): "Bukan — TIDAK VALID" ternegasi lintas
    # em-dash dan "Tidak — pemblokir" ternegasi lintas em-dash.
    # Sesudah perbaikan: "TIDAK VALID" berdiri (judge TIDAK VALID)
    # dan "pemblokir" terhitung -> verdict TIDAK VALID.
    vc69 = parse_verdict("Putusan: Apakah ini VALID? Bukan \u2014 TIDAK VALID.\nT1 \u2014 Apakah lolos? Tidak \u2014 pemblokir: angka salah.")
    assert vc69["judge_verdict"] == "TIDAK VALID" and vc69["verdict"] == "TIDAK VALID", vc69
    assert vc69["findings"][0]["severity"] == "pemblokir", vc69
    # Kontrol repro: hanya baris T1 (tanpa frasa pemblokir) +
    # "Putusan: TIDAK VALID." -> UNCLEAR, tetap fail-closed.
    vc70 = parse_verdict("T1 \u2014 Apakah lolos?\nPutusan: TIDAK VALID.")
    assert vc70["judge_verdict"] == "TIDAK VALID" and vc70["verdict"] == "UNCLEAR", vc70
    # M-1 (v1.4 fix30, EGM merge-level fix29): "TIDAK" + pemisah +
    # "VALID" di situs verdict tetap mengecualikan VALID (set lewati
    # LAMA fix23 untuk cek kata_kecuali) — judge None -> UNCLEAR
    # (fail-closed, seperti e9ba550; fix29 sempat membaca VALID).
    vc71 = parse_verdict("Putusan: TIDAK \u2014 VALID.")
    assert vc71["judge_verdict"] is None and vc71["verdict"] == "UNCLEAR", vc71
    vc72 = parse_verdict("Putusan: TIDAK \u2013 VALID.")
    assert vc72["judge_verdict"] is None and vc72["verdict"] == "UNCLEAR", vc72
    vc73 = parse_verdict("Putusan: TIDAK - VALID.")
    assert vc73["judge_verdict"] is None and vc73["verdict"] == "UNCLEAR", vc73
    vc74 = parse_verdict("Putusan: TIDAK\u2014VALID.")
    assert vc74["judge_verdict"] is None and vc74["verdict"] == "UNCLEAR", vc74
    vc75 = parse_verdict("Putusan: TIDAK: VALID.")
    assert vc75["judge_verdict"] is None and vc75["verdict"] == "UNCLEAR", vc75
    vc76 = parse_verdict("Putusan: TIDAK, VALID.")
    assert vc76["judge_verdict"] is None and vc76["verdict"] == "UNCLEAR", vc76
    vc77 = parse_verdict("Putusan: TIDAK (VALID).")
    assert vc77["judge_verdict"] is None and vc77["verdict"] == "UNCLEAR", vc77
    vc78 = parse_verdict("Putusan: TIDAK; VALID.")
    assert vc78["judge_verdict"] is None and vc78["verdict"] == "UNCLEAR", vc78
    # M-1 (v1.4 fix31, Opus #13 N-1): "bukan" + pemisah + "VALID" di
    # situs verdict tetap ternegasi (set lewati LAMA fix23 untuk cek
    # "bukan" juga) — judge None -> UNCLEAR (fail-closed, seperti
    # e9ba550; merged fix30 sempat membaca VALID).
    vc79 = parse_verdict("Putusan: bukan \u2014 VALID.")
    assert vc79["judge_verdict"] is None and vc79["verdict"] == "UNCLEAR", vc79
    vc80 = parse_verdict("Putusan: bukan: VALID.")
    assert vc80["judge_verdict"] is None and vc80["verdict"] == "UNCLEAR", vc80
    vc81 = parse_verdict("Putusan: bukan, VALID.")
    assert vc81["judge_verdict"] is None and vc81["verdict"] == "UNCLEAR", vc81
    vc82 = parse_verdict("Putusan: bukan; VALID.")
    assert vc82["judge_verdict"] is None and vc82["verdict"] == "UNCLEAR", vc82
    vc83 = parse_verdict("Putusan: bukan \u2013 VALID.")
    assert vc83["judge_verdict"] is None and vc83["verdict"] == "UNCLEAR", vc83
    vc84 = parse_verdict("Putusan: bukan - VALID.")
    assert vc84["judge_verdict"] is None and vc84["verdict"] == "UNCLEAR", vc84
    # Batas kata severity: "pemblokiran" bukan "pemblokir".
    vc28 = parse_verdict("Putusan: VALID.\nT1 — Pemblokiran data tidak lengkap.")
    assert vc28["findings"][0]["severity"] == "tidak-diketahui", vc28
    assert vc28["verdict"] == "VALID", vc28
    # Negasi "memblokir": "bukan memblokir" -> minor (judul "Minor: ...").
    vc29 = parse_verdict("Putusan: VALID.\nT1 — Minor: ini bukan memblokir, hanya catatan.")
    assert vc29["findings"][0]["severity"] == "minor" and vc29["verdict"] == "VALID", vc29
    # F-8 (v1.4 fix12a): hash salah disebut dulu, hash benar kemudian -> cocok.
    vc30 = parse_verdict("Rubrik: rubric_v1.2.yaml sha256 " + "b" * 64 + "\n"
                         "Rubrik: rubric_v1.2.yaml sha256 " + "a" * 64 + "\nPutusan: VALID.",
                         rubric_hash="a" * 64)
    assert vc30["rubric_hash_match"] is True and vc30["rejected"] is False, vc30
    # F-8: dua hash salah -> tetap ditolak.
    vc31 = parse_verdict("Rubrik: rubric_v1.2.yaml sha256 " + "b" * 64 + "\n"
                         "Rubrik: rubric_v1.2.yaml sha256 " + "c" * 64 + "\nPutusan: VALID.",
                         rubric_hash="a" * 64)
    assert vc31["rubric_hash_match"] is False and vc31["rejected"] is True, vc31
    # F-9 (v1.4 fix12a): baris catatan biasa bukan konflik.
    vc32 = parse_verdict("Putusan: VALID.\nCatatan: tetap waspada soal angka.")
    assert vc32["conflicts"] == [], vc32
    # F-9: konflik asli tetap tertangkap meski ada baris catatan.
    vc33 = parse_verdict("Putusan: VALID.\n〜ぬ: tetap N2.\nCatatan: tetap waspada soal angka.")
    assert len(vc33["conflicts"]) == 1 and "〜ぬ" in vc33["conflicts"][0]["text"], vc33
    # F-9: label catatan lain ("Keterangan:", "Catatan penting:") juga bukan konflik.
    vc34 = parse_verdict("Putusan: VALID.\nKeterangan: tetap periksa angka.\nCatatan penting: tetap waspada.")
    assert vc34["conflicts"] == [], vc34
    # M-1 (v1.4 fix13): jalur CLI berkas hilang / bukan UTF-8 -> pesan
    # bersih "galat: ..." + exit 1, tanpa traceback. Vektor ini memanggil
    # CLI lewat subprocess (bukan in-process) agar jalur main() teruji.
    import subprocess
    import tempfile

    def _cli_galat_bersih(argv):
        r = subprocess.run([sys.executable, str(Path(__file__))] + argv,
                           capture_output=True, text=True)
        assert r.returncode == 1, (argv, r.returncode, r.stderr)
        assert "Traceback" not in r.stderr, (argv, r.stderr)
        assert "galat:" in r.stderr, (argv, r.stderr)
        return r

    with tempfile.TemporaryDirectory() as _td:
        _v = Path(_td) / "v.txt"
        _v.write_text("Putusan: VALID.\n", encoding="utf-8")
        # S3.8: --packet menunjuk berkas yang tidak ada.
        vc35 = _cli_galat_bersih([str(_v), "--packet",
                                  str(Path(_td) / "tidak-ada.txt"), "--no-log"])
        # S3.9: --packet berisi byte bukan UTF-8.
        _pkt = Path(_td) / "pkt.bin"
        _pkt.write_bytes(b"\xff\xfe paket rusak")
        vc36 = _cli_galat_bersih([str(_v), "--packet", str(_pkt), "--no-log"])
        # N-1: berkas verdict hilang.
        vc37 = _cli_galat_bersih([str(Path(_td) / "v-hilang.txt"), "--no-log"])
        # Kelas yang sama: --rubric hilang.
        vc38 = _cli_galat_bersih([str(_v), "--rubric",
                                  str(Path(_td) / "rubrik-hilang.yaml"), "--no-log"])
        # R-1 (v1.4 fix14): rubrik berbentuk salah -> pesan bersih "galat: ..."
        # + exit 1, dengan pesan cerminan Rust. Juga menegaskan stderr
        # Python == Rust (tanpa awalan path) untuk galat bentuk.
        def _rubrik_galat(nama, isi, pesan):
            _r = Path(_td) / nama
            _r.write_text(isi, encoding="utf-8")
            _out = _cli_galat_bersih([str(_v), "--rubric", str(_r), "--no-log"])
            assert pesan in _out.stderr, (_r, pesan, _out.stderr)
            return _out

        vc40 = _rubrik_galat("r-list.yaml", "- a\n- b\n",
                             "rubrik tidak punya 'criteria'")
        vc41 = _rubrik_galat("r-noid.yaml", "criteria:\n  - nama: tanpa-id\n",
                             "entri criteria tanpa 'id'")
        vc42 = _rubrik_galat("r-bukan-list.yaml", "criteria: bukan-list\n",
                             "'criteria' bukan daftar")
        vc43 = _rubrik_galat("r-kosong.yaml", "", "rubrik tidak punya 'criteria'")
        # N-1 (keputusan parent, selaras Rust): rubrik tanpa kunci
        # criteria ditolak, bukan lanjut diam-diam.
        vc44 = _rubrik_galat("r-tanpa-criteria.yaml", "judul: tanpa-criteria\n",
                             "rubrik tidak punya 'criteria'")
        # Paritas Rust (as_str): id harus string.
        vc45 = _rubrik_galat("r-id-angka.yaml", "criteria:\n  - id: 123\n",
                             "entri criteria tanpa 'id'")
        # D-1 (v1.4 fix15): rubrik tersarang dalam (>400 level) ditolak
        # bersih dengan pesan batas kedalaman (cerminan yaml_lite.py /
        # yaml.rs). Bentuk EGM probe-deep2.py: batas Python dipatok
        # empiris — n=398 diterima, n=399 ditolak.
        def _sarang_egm(n):
            garis = ["criteria:", "  - id: K1", "    deskripsi:"]
            for i in range(n):
                garis.append("      " + "  " * i + f"k{i}:")
            garis.append("      " + "  " * n + "nilai: 1")
            return "\n".join(garis) + "\n"

        vc46 = _rubrik_galat("r-sarang500.yaml", _sarang_egm(500),
                             "kedalaman nesting YAML melebihi batas 400 level")
        # Batas bawah: sarang 398 (tepat di bawah batas) tetap diterima.
        _r398 = Path(_td) / "r-sarang398.yaml"
        _r398.write_text(_sarang_egm(398), encoding="utf-8")
        _o398 = subprocess.run([sys.executable, str(Path(__file__)),
                                str(_v), "--rubric", str(_r398), "--no-log"],
                               capture_output=True, text=True)
        assert _o398.returncode == 0, (_r398, _o398.returncode, _o398.stderr)
        assert '"verdict": "VALID"' in _o398.stdout, _o398.stdout
        vc47 = _o398
    # M-2 (v1.4 fix13): label catatan dengan NBSP di antara kata bukan konflik.
    vc39 = parse_verdict("Putusan: VALID.\nCatatan\u00a0Tambahan: tetap waspada soal angka.")
    assert vc39["conflicts"] == [], vc39
    # T-79 (v1.4 fix16): "tidak" sebagai negator pemblokir/memblokir.
    # "tidak memblokir rilis" -> minor, verdict VALID.
    vc48 = parse_verdict("Putusan: VALID.\nT1 — Minor: tidak memblokir rilis.")
    assert vc48["findings"][0]["severity"] == "minor" and vc48["verdict"] == "VALID", vc48
    # "tidak pemblokir" -> minor.
    vc49 = parse_verdict("Putusan: VALID.\nT1 — Minor: tidak pemblokir, hanya catatan.")
    assert vc49["findings"][0]["severity"] == "minor" and vc49["verdict"] == "VALID", vc49
    # Tanpa negator: pemblokir tetap pemblokir.
    vc50 = parse_verdict("Putusan: TIDAK VALID.\nT1 — Pemblokir: hasil salah.")
    assert vc50["findings"][0]["severity"] == "pemblokir" and vc50["verdict"] == "TIDAK VALID", vc50
    # Negatif: frasa verdict "TIDAK VALID" di judul temuan tetap
    # ditangani benar — "tidak" di sini BUKAN kata tepat sebelum
    # "pemblokir" (kata sebelumnya "—"), jadi severity tetap pemblokir
    # dan verdict TIDAK VALID.
    vc51 = parse_verdict("Putusan: TIDAK VALID.\nT1 — Pemblokir: TIDAK VALID.")
    assert vc51["findings"][0]["severity"] == "pemblokir" and vc51["verdict"] == "TIDAK VALID", vc51
    # T-78 (v1.4 fix16): hash campuran — hash salah dulu + hash benar
    # kemudian -> cocok, TIDAK ditolak, tapi ADA peringatan hash campuran.
    vc52 = parse_verdict("Rubrik: rubric_v1.2.yaml sha256 " + "b" * 64 + "\n"
                         "Rubrik: rubric_v1.2.yaml sha256 " + "a" * 64 + "\nPutusan: VALID.",
                         rubric_hash="a" * 64)
    assert vc52["rubric_hash_match"] is True and vc52["rejected"] is False, vc52
    assert any("hash rubrik lain ikut disebut dan tidak cocok: bbbbbbbbbbbb" in w
               for w in vc52["warnings"]), vc52
    # Negatif: hanya hash benar -> cocok tanpa peringatan hash campuran.
    vc53 = parse_verdict("Rubrik: rubric_v1.2.yaml sha256 " + "a" * 64 + "\nPutusan: VALID.",
                         rubric_hash="a" * 64)
    assert vc53["rubric_hash_match"] is True and vc53["rejected"] is False, vc53
    assert not any("ikut disebut" in w for w in vc53["warnings"]), vc53
    print("self-test: OK (verdict turunan + temuan terstruktur + bukti/kutipan + penomoran + hash rubrik + UNCLEAR + galat berkas CLI + label NBSP + bentuk rubrik + kedalaman rubrik + negator tidak + hash campuran)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("verdict", nargs="?", help="berkas teks verdict")
    ap.add_argument("--backend", default="unknown")
    ap.add_argument("--model", default="unknown")
    ap.add_argument("--project", default="unknown")
    ap.add_argument("--version", default="unknown")
    ap.add_argument("--packet", help="berkas paket (untuk sha256 + cek bukti/kutipan)")
    ap.add_argument("--rubric", help="berkas rubric YAML (untuk hash + ID kriteria)")
    ap.add_argument("--cost", type=float, help="biaya (menimpa yang terurai)")
    ap.add_argument("--no-log", action="store_true", help="jangan catat ke runs.jsonl")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.verdict:
        ap.error("butuh berkas teks verdict (atau --self-test)")
    # M-1 (v1.4 fix13; S3.8/S3.9/N-1): pembacaan berkas input CLI yang
    # gagal BUKAN traceback — pesan bersih "galat: ..." ke stderr + exit 1,
    # cerminan err_exit Rust di cmd_parse_verdict (exit 1 juga di sana),
    # agar perilaku CLI Python == Rust atas masukan yang sama. (OSError,
    # ValueError) menutup berkas hilang / bukan direktori / bukan UTF-8
    # (UnicodeDecodeError adalah ValueError; YamlLiteError juga).
    # Jalur --rubric dibungkus juga: kelas yang sama, satu baris di bawah.
    try:
        text = Path(args.verdict).read_text(encoding="utf-8")
    except (OSError, ValueError) as e:
        print(f"galat: tidak bisa membaca {args.verdict}: {e}", file=sys.stderr)
        return 1
    packet_text, packet_sha, packet_chars = None, None, None
    if args.packet:
        try:
            raw = Path(args.packet).read_bytes()
        except OSError as e:
            print(f"galat: tidak bisa membaca {args.packet}: {e}", file=sys.stderr)
            return 1
        try:
            packet_text = raw.decode("utf-8")
        except UnicodeDecodeError:
            print(f"galat: {args.packet} bukan UTF-8 valid", file=sys.stderr)
            return 1
        packet_sha = hashlib.sha256(raw).hexdigest()
        packet_chars = len(packet_text)
    rubric_hash, criteria_ids = None, None
    if args.rubric:
        from yaml_lite import YamlLiteError
        try:
            rubric_hash, criteria_ids = load_rubric(args.rubric)
        except YamlLiteError as e:
            # R-1 (v1.4 fix14): pesan cerminan Rust persis (tanpa awalan
            # path) — err_exit Rust mencetak isi Err apa adanya — agar
            # stderr Python == Rust atas rubrik berbentuk salah; diikat
            # diff_test vektor 33.
            print(f"galat: {e}", file=sys.stderr)
            return 1
        except (OSError, ValueError) as e:
            print(f"galat: tidak bisa membaca {args.rubric}: {e}", file=sys.stderr)
            return 1
    out = parse_verdict(text, packet_text=packet_text,
                        rubric_hash=rubric_hash, criteria_ids=criteria_ids)
    if args.cost is not None:
        out["cost"] = args.cost
    if not args.no_log:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        rec = {
            "ts": datetime.now(timezone.utc).astimezone().isoformat(),
            "project": args.project, "version": args.version,
            "backend": args.backend, "model": args.model,
            "packet_sha256": packet_sha, "packet_chars": packet_chars,
            "rubric_sha256": rubric_hash,
            "verdict": out["verdict"], "judge_verdict": out["judge_verdict"],
            "conflict_decision": out["conflict_decision"],
            "findings": [f["id"] for f in out["findings"]],
            "warnings": out["warnings"], "warnings_count": len(out["warnings"]),
            "cost": out["cost"], "cost_unit": "kiro-credit" if args.backend == "kiro-web" else None,
        }
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        out["logged_to"] = str(LOG)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
