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
- judge_verdict: kata TIDAK VALID / VALID pertama di teks (apa yang judge
  tulis). verdict: TIDAK VALID bila ada ≥1 temuan pemblokir; UNCLEAR bila
  judge menulis TIDAK VALID tanpa satu pun temuan pemblokir (kontradiksi —
  penolakan judge tanpa temuan yang bisa ditelusur harus ditinjau manusia,
  bukan diputus mesin ke arah lolos); VALID bila tidak ada pemblokir dan
  judge menulis VALID; UNCLEAR bila tidak ada kata verdict dan tidak ada
  temuan.
- Temuan: baris "T1 — ...", "T2 - ...", atau "T1. ..." (spasi awal baris
  diizinkan). Token terstruktur yang diurai bila ada: [K-XXX-NN] (kriteria
  rubrik), [EV-01, EV-02] (ID bukti), kutipan: "..." (kutipan verbatim).
- Penomoran temuan harus T1..Tn berurutan tanpa lompat/duplikat.
- Bila --packet diberikan: tiap temuan wajib punya bukti_ids yang
  semuanya ada di paket; kutipan (bila ada) wajib substring dari paket.
  Temuan tanpa bukti_ids atau dengan ID tak dikenal = peringatan keras.
- Bila --rubric diberikan: hash SHA-256 rubrik dihitung; bila teks verdict
  mengutip hash rubrik dan tidak cocok -> verdict DITOLAK (rejected=true).
- Putusan konflik: baris berbentuk "Nama: ...tetap/dipertahankan/ditutup..."
  (mis. "〜ぬ: tetap N2."). Hanya baris berpola itu yang diambil, apa adanya;
  bila tidak ada, conflicts = [] dan bukan berarti konflik tidak diputus —
  judge tetap harus memutuskannya di teks verdict, dan manusia yang membaca.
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


def _severity(title):
    low = title.lower()
    if "pemblokir" in low or "memblokir" in low:
        return "pemblokir"
    if "dokumen" in low:
        return "dokumen"
    if "minor" in low:
        return "minor"
    return "tidak-diketahui"


def parse_verdict(text, packet_text=None, rubric_hash=None, criteria_ids=None):
    upper = text.upper()
    if "TIDAK VALID" in upper:
        judge_verdict = "TIDAK VALID"
    elif re.search(r"\bVALID\b", upper):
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
        m = RUBRIK_HASH_RE.search(text)
        if m:
            rubric_hash_match = (m.group(1).lower() == rubric_hash.lower())
            if not rubric_hash_match:
                rejected = True
                warnings.append("hash rubrik tidak cocok — verdict DITOLAK, ulangi dengan rubrik benar")

    conflicts = []
    for m in re.finditer(r"(?m)^\s*(.+?):\s*(.*\b(tetap|dipertahankan|ditutup)\b.*)$", text):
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
    """Baca rubric YAML (subset yaml_lite) -> (sha256, {id kriteria})."""
    sys.path.insert(0, str(HERE))
    from yaml_lite import load_file
    data = load_file(path)
    ids = {c["id"] for c in data.get("criteria", [])}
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
    print("self-test: OK (verdict turunan + temuan terstruktur + bukti/kutipan + penomoran + hash rubrik + UNCLEAR)")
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
    text = Path(args.verdict).read_text(encoding="utf-8")
    packet_text, packet_sha, packet_chars = None, None, None
    if args.packet:
        raw = Path(args.packet).read_bytes()
        packet_text = raw.decode("utf-8")
        packet_sha = hashlib.sha256(raw).hexdigest()
        packet_chars = len(packet_text)
    rubric_hash, criteria_ids = None, None
    if args.rubric:
        rubric_hash, criteria_ids = load_rubric(args.rubric)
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
