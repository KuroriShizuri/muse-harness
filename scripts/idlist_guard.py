#!/usr/bin/env python3
"""Guard whole-output teks kanonik daftar-ID (tanpa JSON).

Kontrak integrasi: guard menerima SELURUH keluaran judge apa adanya.
Tidak ada ekstraksi baris temuan dari prosa, tidak ada fence, tidak ada
JSON. Format persis, satu baris per temuan/konflik:

    TEMUAN T1 K-DATA-01 PEMBLOKIR F01 3 5 | ringkasan singkat
    KONFLIK | sumber A vs sumber B
    SELESAI

Tanpa temuan/konflik, barisnya persis ``TEMUAN NIHIL`` / ``KONFLIK NIHIL``.
Penyimpangan apa pun -> UNCLEAR+rejected (fail-closed). Verdict
diturunkan dari temuan: PEMBLOKIR -> TIDAK VALID; konflik tanpa
pemblokir -> TIDAK DAPAT DIPUTUSKAN; selain itu VALID.

Rekonsiliasi chaos/fuzz/enum: kanal teks kanonik ini adalah lapis
penolak format di hilir sufiks daftar-ID; ia TIDAK menggantikan
parse_verdict.py (milik jalur chaos/fuzz) dan tidak mengekstrak
potongan dari keluaran bebas. Bila kanal verdict lama tetap hadir, ia
wajib format ketat ``T<n> K-XXX-NN SEVERITY`` per baris dan pasangan
ID+severity identik dengan kanal utama; selain itu UNCLEAR+rejected.
Enum 18 ID di sini adalah salinan references/rubric_v1.2.yaml dan
self-test menegaskan keduanya identik (pengganti struktural regex
enum-guard, yang tidak di-merge).

CLI: baca SELURUH stdin (cap 256KiB+1), tulis JSON verdict ke stdout;
exit 0 bila format diterima, 2 bila rejected (fail-closed).
--self-test menjalankan pemeriksaan internal.

K1-3: CLI TIDAK lagi mengeluarkan verdict validasi() mentah —
keluaran CLI selalu lewat adapter ke_kontrak_live() (P53), jadi
temuan berlokus fiktif tanpa data gate dibatasi UNCLEAR, bukan
VALID/TIDAK VALID final. Data gate diberikan lewat
--data-gate <berkas.json> berisi {"berkas_diff": [...],
"rentang_hunk": {"berkas": [[awal, akhir], ...]}}; berkas gate
rusak/hilang/bukan reguler -> UNCLEAR+rejected exit 2. Gate
dibaca O_NOFOLLOW+fstat dan di-parse JSON ketat
(safe_io.parse_json_strict: kunci duplikat ditolak). Tanpa
--data-gate, hanya keluaran tanpa temuan yang bisa VALID.
"""
import json
import os
import re
import stat as stat_mod
import sys
import unicodedata
from pathlib import Path

KRITERIA_KANONIK = frozenset({
    "K-CODE-01", "K-TEST-01", "K-TEST-02", "K-TEST-03",
    "K-DATA-01", "K-DATA-02", "K-DOC-01", "K-DOC-02",
    "K-SEC-01", "K-SEC-02", "K-TRACE-01", "K-REPRO-01",
    "K-LIMIT-01", "K-CONF-01", "K-DIFF-01", "K-GOLD-01",
    "K-AGG-01", "K-SCOPE-01",
})
SEVERITY = frozenset({"PEMBLOKIR", "DOKUMEN", "MINOR"})
MAX_BYTES = 262144
MAX_TEMUAN = 64
MAX_KONFLIK = 16

# Angka ASCII tanpa nol depan, maks 7 digit (<= 9.999.999 < 10^7).
_ANGKA = r"(?:0|[1-9][0-9]{0,6})"
# Berkas: maks 200. Awalan alnum, atau dotfile/dotdir "."+alnum
# (.github/workflows/ci.yml, .gitignore — lokus PR nyata AACR-p046).
# "."/".."/"./"/"../"/"...": titik wajib diikuti alnum, jadi traversal
# mustahil di regex; segmen interior ""/"."/".." tetap ditolak cek
# segmen di validasi()/ke_kontrak_live() (mis. .github/../x).
_BERKAS = (r"(?:[A-Za-z0-9][A-Za-z0-9._/-]{0,199}"
           r"|\.[A-Za-z0-9][A-Za-z0-9._/-]{0,198})")
_TEMUAN_RE = re.compile(
    r"TEMUAN T([1-9][0-9]?) (K-[A-Z]+(?:-[A-Z]+)?-[0-9]{2}) "
    rf"(PEMBLOKIR|DOKUMEN|MINOR) ({_BERKAS}) "
    rf"({_ANGKA}) ({_ANGKA}) \| (\S(?:.*\S)?)")
_KONFLIK_RE = re.compile(r"KONFLIK \| (\S(?:.*\S)?)")
_LEGACY_RE = re.compile(
    r"T([1-9][0-9]?) (K-[A-Z]+(?:-[A-Z]+)?-[0-9]{2}) "
    r"(PEMBLOKIR|DOKUMEN|MINOR)")


def _teks_buruk(s):
    # P54: kategori Cf (format tak terlihat, mis. U+2061), Co
    # (private use), Cn (tak terassign), Cs
    # (surrogate) ditolak lewat unicodedata, bukan daftar karakter
    # yang selalu tertinggal satu. Daftar eksplisit di bawah tetap
    # untuk spasi Unicode dan kontrol yang kategorinya bukan Cf.
    if any(unicodedata.category(c) in ("Cf", "Co", "Cn", "Cs")
           for c in s):
        return True
    return any(ord(c) < 32 or 0x7F <= ord(c) <= 0x9F
               or 0xD800 <= ord(c) <= 0xDFFF
               or 0x202A <= ord(c) <= 0x202E
               or 0x2066 <= ord(c) <= 0x2069
               or 0x2000 <= ord(c) <= 0x200A
               or 0xFE00 <= ord(c) <= 0xFE0F
               or ord(c) in (0x200B, 0x200C, 0x200D, 0xFEFF, 0x00A0,
                              0x2028, 0x2029, 0x1680, 0x202F, 0x205F,
                              0x3000, 0x00AD, 0x061C, 0x2060)
               for c in s)


def _ringkasan_sah(s, maks=300):
    return (0 < len(s) <= maks and not _teks_buruk(s)
            and "  " not in s and s == s.strip())


MAX_CATATAN_BARIS = 64
MAX_CATATAN_KARAKTER = 8000


def validasi(teks, izinkan_catatan=False):
    """Validasi SELURUH keluaran teks kanonik.

    -> dict verdict/rejected/violations/temuan/konflik.

    P55: izinkan_catatan=True (arm benchmark terpisah, BUKAN default)
    mengizinkan satu blok penalaran di kepala persis berbentuk
    ``CATATAN:`` ... ``AKHIR CATATAN`` (maks 64 baris/8000 karakter)
    yang diabaikan validator; blok kanonik sesudahnya tetap wajib
    persis. Default False mempertahankan format lama byte-per-byte
    supaya pengukuran lama tidak berubah diam-diam.
    """
    def tolak(pesan):
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": [pesan], "temuan": [], "konflik": []}

    if not isinstance(teks, str) or not teks.strip():
        return tolak("keluaran kosong/bukan teks")
    if len(teks.encode("utf-8", "surrogatepass")) > MAX_BYTES:
        return tolak("keluaran melebihi 256KiB")
    if izinkan_catatan is True and teks.startswith("CATATAN:\n"):
        # Isi catatan diabaikan validator (termasuk baris kosong dan
        # karakter format di dalamnya); yang dibatasi hanya cap
        # ukuran. Blok kanonik sesudahnya tetap divalidasi penuh.
        penanda = "\nAKHIR CATATAN\n"
        pos = teks.find(penanda, len("CATATAN:\n"))
        if pos < 0:
            return tolak("blok CATATAN tanpa AKHIR CATATAN")
        catatan = teks[len("CATATAN:\n"):pos]
        if (catatan.count("\n") + 1 > MAX_CATATAN_BARIS
                or len(catatan) > MAX_CATATAN_KARAKTER):
            return tolak("blok CATATAN melebihi cap")
        teks = teks[pos + len(penanda):]
        if not teks.strip():
            return tolak("blok kanonik hilang sesudah CATATAN")
    if "\r" in teks or _teks_buruk(teks.replace("\n", "")):
        return tolak("karakter kontrol/bidi/zero-width/NBSP/CR ditolak")
    isi = teks.strip("\n")
    if isi != teks.strip() or "\n\n" in isi:
        return tolak("spasi tepi/baris kosong ditolak")
    baris = isi.split("\n")
    if len(baris) < 3 or baris[-1] != "SELESAI":
        return tolak("baris terakhir harus persis SELESAI")
    badan = baris[:-1]

    # Pisah blok temuan lalu blok konflik; urutan terbalik ditolak.
    temuan, konflik = [], []
    fase = "temuan"
    for ln in badan:
        if ln == "TEMUAN NIHIL":
            if fase != "temuan" or temuan:
                return tolak("TEMUAN NIHIL tidak pada tempatnya")
            fase = "konflik"
            continue
        if ln == "KONFLIK NIHIL":
            if konflik or fase == "selesai" or (fase == "temuan" and not temuan):
                return tolak("KONFLIK NIHIL tidak pada tempatnya")
            fase = "selesai"
            continue
        m = _TEMUAN_RE.fullmatch(ln)
        if m is not None:
            if fase != "temuan":
                return tolak("baris TEMUAN sesudah blok konflik")
            nomor, krit, sev, berkas, awal, akhir, ringkasan = m.groups()
            if int(nomor) != len(temuan) + 1:
                return tolak("nomor T tidak berurutan dari T1")
            if krit not in KRITERIA_KANONIK:
                return tolak("kriteria_id di luar enum 18")
            if (berkas.startswith(("/", "\\")) or "//" in berkas
                    or any(seg in ("", ".", "..")
                           for seg in berkas.split("/"))
                    or berkas.endswith("/")):
                # Berkas berakhir titik (a., a/b.) sah per grammar EBNF:
                # segmennya bukan "." (P5 false-reject); segmen "."/
                # ".." tetap ditolak cek segmen di atas.
                return tolak("berkas tidak sah")
            a, b = int(awal), int(akhir)
            if not (1 <= a <= b <= 10_000_000):
                return tolak("lokus baris tidak sah/terbalik")
            if not _ringkasan_sah(ringkasan):
                return tolak("ringkasan tidak sah")
            temuan.append({"id": f"T{nomor}", "kriteria_id": krit,
                           "severity": sev, "berkas": berkas,
                           "baris_awal": a, "baris_akhir": b,
                           "ringkasan": ringkasan})
            if len(temuan) > MAX_TEMUAN:
                return tolak("temuan melebihi 64")
            continue
        m = _KONFLIK_RE.fullmatch(ln)
        if m is not None:
            if fase == "selesai":
                return tolak("baris KONFLIK sesudah KONFLIK NIHIL")
            if fase == "temuan":
                if not temuan:
                    return tolak("blok temuan hilang sebelum konflik")
                fase = "konflik"
            if not _ringkasan_sah(m.group(1)):
                return tolak("isi konflik tidak sah")
            konflik.append(m.group(1))
            if len(konflik) > MAX_KONFLIK:
                return tolak("konflik melebihi 16")
            continue
        return tolak("baris di luar format kanonik (prosa/fence/JSON ditolak)")

    if fase == "temuan":
        return tolak("blok konflik hilang")
    if fase == "konflik" and not konflik:
        return tolak("blok konflik kosong tanpa KONFLIK NIHIL")
    # P54: ringkasan masuk kunci — dua pemblokir berbeda sebab di
    # lokus yang sama bukan duplikat (I6 false-block); duplikat
    # persis termasuk ringkasan tetap ditolak.
    kunci = [(t["kriteria_id"], t["severity"], t["berkas"],
              t["baris_awal"], t["baris_akhir"], t["ringkasan"])
             for t in temuan]
    if len(set(kunci)) != len(kunci):
        return tolak("temuan duplikat persis")
    if len(set(konflik)) != len(konflik):
        return tolak("konflik duplikat persis")
    if any(t["severity"] == "PEMBLOKIR" for t in temuan):
        verdict = "TIDAK VALID"
    elif konflik:
        verdict = "TIDAK DAPAT DIPUTUSKAN"
    else:
        verdict = "VALID"
    return {"verdict": verdict, "rejected": False, "violations": [],
            "temuan": temuan, "konflik": konflik}


def gabung_kanal(keluaran_utama, keluaran_lama=None,
                 izinkan_catatan=False):
    """Whole-output utama + rekonsiliasi kanal verdict lama (chaos).

    Kanal lama opsional hanya boleh menguatkan dalam format ketat
    ``T<n> K-XXX-NN SEVERITY`` berurutan tanpa konten lain; format
    bebas apa pun ditolak fail-closed, bukan diekstrak sebagian.
    """
    r = validasi(keluaran_utama, izinkan_catatan=izinkan_catatan)
    if r["rejected"] or keluaran_lama is None:
        return r

    def tolak(pesan):
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": [pesan], "temuan": [], "konflik": []}

    if not isinstance(keluaran_lama, str):
        return tolak("kanal lama bukan string")
    if len(keluaran_lama.encode("utf-8", "surrogatepass")) > MAX_BYTES:
        return tolak("kanal lama melebihi 256KiB")
    if "\r" in keluaran_lama or _teks_buruk(keluaran_lama.replace("\n", "")):
        return tolak("kanal lama memuat karakter terlarang")
    if keluaran_lama == "":
        return r  # hanya None/"" berarti kanal lama tidak hadir
    pasangan = []
    for i, ln in enumerate(keluaran_lama.strip("\n").split("\n")):
        m = _LEGACY_RE.fullmatch(ln)
        if m is None or int(m.group(1)) != i + 1:
            return tolak("kanal lama bukan format kanonik ketat")
        if m.group(2) not in KRITERIA_KANONIK:
            return tolak("kanal lama kriteria di luar enum 18")
        pasangan.append((m.group(2), m.group(3)))
    utama = [(t["kriteria_id"], t["severity"]) for t in r["temuan"]]
    if pasangan != utama:
        return tolak("kanal lama dan utama tidak sepakat ID+severity")
    return r



# --- P52/P53: adapter tunggal ke kontrak live run_judge ---
_SEVERITY_KE_LIVE = {"PEMBLOKIR": "pemblokir", "DOKUMEN": "dokumen",
                     "MINOR": "minor"}
_VERDICT_KE_LIVE = {"VALID": "VALID", "TIDAK VALID": "TIDAK VALID",
                    "TIDAK DAPAT DIPUTUSKAN": "UNCLEAR",
                    "UNCLEAR": "UNCLEAR"}


def ke_kontrak_live(hasil, berkas_diff=None, rentang_hunk=None):
    """Satu-satunya jalur idlist -> agregator live (P52).

    hasil: dict dari validasi()/gabung_kanal(). Pemetaan:
    PEMBLOKIR/DOKUMEN/MINOR -> pemblokir/dokumen/minor;
    TIDAK DAPAT DIPUTUSKAN -> UNCLEAR (konflik membatasi verdict ke
    UNCLEAR juga di N=1); rejected diteruskan apa adanya.

    P53 atribusi terverifikasi: tiap temuan wajib lokusnya terbukti
    terhadap data gate — berkas termasuk berkas_diff (daftar berkas
    diff dari gate) dan [baris_awal, baris_akhir] beririsan dengan
    salah satu rentang_hunk[berkas] (rentang baris berubah sisi
    base/head dari derivasi gate; rentang berujung di atas cap
    grammar 9.999.999 adalah data gate rusak dan tidak
    membuktikan apa pun).
    Temuan yang tidak terbukti (termasuk bila data gate tidak
    diberikan sama sekali) ditandai unverified dan verdict dibatasi
    ke UNCLEAR: format ketat bukan atribusi terverifikasi (I4/I5),
    dan pemblokir di berkas fiktif tidak boleh mengonfirmasi
    TIDAK VALID maupun minor fiktif meloloskan VALID.
    Keluaran selalu lolos kontrak enum run_judge._validasi_run.
    """
    if not isinstance(hasil, dict) or hasil.get("rejected") is not False:
        violations = []
        if isinstance(hasil, dict) \
                and isinstance(hasil.get("violations"), list):
            violations = [v for v in hasil["violations"]
                          if isinstance(v, str)]
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": violations or ["hasil idlist tidak sah"],
                "findings": [], "konflik": []}
    temuan = hasil.get("temuan")
    konflik = hasil.get("konflik")
    def _temuan_sah(t, i):
        return (
            isinstance(t, dict)
            and t.get("id") == f"T{i + 1}"
            and isinstance(t.get("kriteria_id"), str)
            and t["kriteria_id"] in KRITERIA_KANONIK
            and isinstance(t.get("severity"), str)
            and t["severity"] in _SEVERITY_KE_LIVE
            and isinstance(t.get("berkas"), str)
            and re.fullmatch(_BERKAS, t["berkas"]) is not None
            and not _teks_buruk(t["berkas"])
            and not t["berkas"].endswith("/")
            and not t["berkas"].startswith(("/", "\\"))
            and "//" not in t["berkas"]
            and all(seg not in ("", ".", "..")
                    for seg in t["berkas"].split("/"))
            and isinstance(t.get("baris_awal"), int)
            and not isinstance(t.get("baris_awal"), bool)
            and isinstance(t.get("baris_akhir"), int)
            and not isinstance(t.get("baris_akhir"), bool)
            and 1 <= t["baris_awal"] <= t["baris_akhir"] <= 9_999_999
            and isinstance(t.get("ringkasan"), str)
            and _ringkasan_sah(t["ringkasan"]))
    if (hasil.get("rejected") is not False
            or hasil.get("violations") != []
            or not isinstance(temuan, list)
            or len(temuan) > MAX_TEMUAN
            or not isinstance(konflik, list)
            or len(konflik) > MAX_KONFLIK
            or any(not isinstance(k, str) or not _ringkasan_sah(k)
                   for k in konflik)
            or len(set(konflik)) != len(konflik)
            or not isinstance(hasil.get("verdict"), str)
            or hasil["verdict"] not in _VERDICT_KE_LIVE
            or any(not _temuan_sah(t, i)
                   for i, t in enumerate(temuan))
            or len({(t["kriteria_id"], t["severity"], t["berkas"],
                     t["baris_awal"], t["baris_akhir"],
                     t["ringkasan"]) for t in temuan}) != len(temuan)):
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": ["hasil idlist rusak/inkonsisten"],
                "findings": [], "konflik": []}
    # Verdict wajib persis turunan temuan/konflik seperti validasi().
    turunan = ("TIDAK VALID" if any(
        t["severity"] == "PEMBLOKIR" for t in temuan)
        else "TIDAK DAPAT DIPUTUSKAN" if konflik else "VALID")
    if hasil["verdict"] != turunan:
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": ["verdict idlist tidak cocok turunan "
                               "temuan/konflik"],
                "findings": [], "konflik": []}
    findings = []
    violations = []
    for t in temuan:
        f = {"id": t["id"], "kriteria_id": t["kriteria_id"],
             "severity": _SEVERITY_KE_LIVE[t["severity"]],
             "berkas": t["berkas"], "baris_awal": t["baris_awal"],
             "baris_akhir": t["baris_akhir"],
             "title": t["ringkasan"], "ringkasan": t["ringkasan"],
             "bukti_ids": [], "kutipan": None, "unverified": False}
        terbukti = (
            t["baris_akhir"] - t["baris_awal"] <= 5000
            and isinstance(berkas_diff, (set, frozenset, list, tuple))
            and t["berkas"] in berkas_diff
            and isinstance(rentang_hunk, dict)
            and isinstance(rentang_hunk.get(t["berkas"]), (list, tuple))
            and any(isinstance(r, (list, tuple)) and len(r) == 2
                    and isinstance(r[0], int)
                    and not isinstance(r[0], bool)
                    and isinstance(r[1], int)
                    and not isinstance(r[1], bool)
                    # Cap sanity rentang gate (P11 C1): ujung di atas
                    # cap grammar angka lokus = data gate rusak,
                    # rentang itu tidak membuktikan apa pun.
                    and 1 <= r[0] <= r[1] <= 9_999_999
                    and r[0] <= t["baris_akhir"]
                    and t["baris_awal"] <= r[1]
                    for r in rentang_hunk[t["berkas"]]))
        if not terbukti:
            f["unverified"] = True
            # Turunkan dari pemblokir: kalau tidak, klaster support>=2
            # di n3_decide mengonfirmasi TIDAK VALID dan mengalahkan
            # batas UNCLEAR adapter ini. Severity asli tetap tercatat.
            f["severity_asli"] = f["severity"]
            f["severity"] = "tidak-diketahui"
            violations.append(
                f"{t['id']} lokus {t['berkas']}:{t['baris_awal']}-"
                f"{t['baris_akhir']} tidak terbukti di diff/hunk gate"
                " — unverified, verdict dibatasi UNCLEAR")
        findings.append(f)
    verdict = _VERDICT_KE_LIVE[hasil["verdict"]]
    if konflik and verdict == "VALID":
        verdict = "UNCLEAR"
    # Hasil inkonsisten (dipalsukan/di luar validasi): verdict wajib
    # cocok dengan temuan terbukti, kalau tidak UNCLEAR — keluaran
    # adapter selalu lolos kontrak agregator juga di N=1.
    ada_pemblokir = any(f["severity"] == "pemblokir" for f in findings)
    if verdict == "VALID" and ada_pemblokir:
        verdict = "UNCLEAR"
        violations.append("verdict VALID membawa pemblokir terbukti")
    if verdict == "TIDAK VALID" and not ada_pemblokir:
        verdict = "UNCLEAR"
        violations.append("verdict TIDAK VALID tanpa pemblokir terbukti")
    if violations:
        verdict = "UNCLEAR"
    return {"verdict": verdict, "rejected": False,
            "violations": violations, "findings": findings,
            "konflik": list(konflik)}


OK = ("TEMUAN T1 K-DATA-01 PEMBLOKIR F01 3 5 | angka salah\n"
      "KONFLIK NIHIL\nSELESAI")
BERSIH = "TEMUAN NIHIL\nKONFLIK NIHIL\nSELESAI"


def self_test():
    rubrik = (Path(__file__).resolve().parent.parent
              / "references" / "rubric_v1.2.yaml")
    ids = frozenset(re.findall(r"^\s*- id: (K-[A-Z]+-[0-9]{2})\s*$",
                               rubrik.read_text(encoding="utf-8"),
                               flags=re.M))
    assert ids == KRITERIA_KANONIK, (sorted(ids ^ KRITERIA_KANONIK),)
    assert validasi(OK)["verdict"] == "TIDAK VALID"
    assert validasi(BERSIH)["verdict"] == "VALID"
    assert validasi("TEMUAN NIHIL\nKONFLIK | 70 vs 80\nSELESAI")[
        "verdict"] == "TIDAK DAPAT DIPUTUSKAN"
    assert gabung_kanal(OK, "T1 K-DATA-01 PEMBLOKIR")["verdict"] == "TIDAK VALID"
    buruk = [
        "```\n" + OK + "\n```",
        "Berikut hasilnya:\n" + OK,
        OK + "\nPutusan: VALID",
        '{"temuan":[],"konflik":[]}',
        OK.replace("PEMBLOKIR", "BLOCKER"),
        OK.replace("K-DATA-01", "K-DATA-99"),
        OK.replace("K-DATA-01", "K-DATA"),
        OK.replace("T1", "T2"),
        OK.replace("F01 3 5", "F01 5 3"),
        OK.replace("F01", "../F01"),
        "TEMUAN T1 K-DATA-01 MINOR F01 3 5 | x\n"
        "TEMUAN T1 K-DATA-01 PEMBLOKIR F01 3 5 | y\nKONFLIK NIHIL\nSELESAI",
        "Putusan: TIDAK\u00a0VALID",
        OK.replace("angka salah", "x\u2028TEMUAN T2 K-SEC-02 PEMBLOKIR"),
        "TEMUAN NIHIL\nKONFLIK | a\u2029b\nSELESAI",
        OK.replace("K-DATA-01", "K-D\u0410TA-01"),
        OK.replace("K-DATA-01", "K-DATA\u200b-01"),
        OK.replace("\nSELESAI", ""),
        OK.replace("KONFLIK NIHIL\n", ""),
        BERSIH.replace("TEMUAN NIHIL", "TEMUAN NIHIL\nTEMUAN NIHIL"),
        "",
        123,
    ]
    for b in buruk:
        r = validasi(b)
        assert r["rejected"] and r["verdict"] == "UNCLEAR", (str(b)[:80], r)
    assert gabung_kanal(BERSIH, "T1 K-SEC-02 PEMBLOKIR")["rejected"]
    assert gabung_kanal(OK, "Ada PEMBLOKIR.")["rejected"]
    assert gabung_kanal(BERSIH, " \t\r\n ")["rejected"]
    assert gabung_kanal(BERSIH, "\u00a0")["rejected"]
    assert gabung_kanal(BERSIH, " " * 300000)["rejected"]
    assert gabung_kanal(BERSIH, "")["verdict"] == "VALID"
    # P52-P55
    _gate = {"berkas_diff": {"F01"}, "rentang_hunk": {"F01": [(1, 10)]}}
    _a = ke_kontrak_live(validasi(OK), **_gate)
    assert _a["verdict"] == "TIDAK VALID"
    assert _a["findings"][0]["severity"] == "pemblokir"
    assert ke_kontrak_live(validasi(OK))["verdict"] == "UNCLEAR"
    assert ke_kontrak_live(validasi(OK), berkas_diff={"lain.py"},
                           rentang_hunk={"lain.py": [(1, 10)]}
                           )["verdict"] == "UNCLEAR"
    assert ke_kontrak_live(validasi(OK), berkas_diff={"F01"},
                           rentang_hunk={"F01": [(100, 110)]}
                           )["verdict"] == "UNCLEAR"
    assert ke_kontrak_live(validasi(
        "TEMUAN NIHIL\nKONFLIK | 70 vs 80\nSELESAI"))["verdict"] == "UNCLEAR"
    assert ke_kontrak_live(validasi(BERSIH))["verdict"] == "VALID"
    assert ke_kontrak_live(validasi("prosa"))["rejected"]
    # Cap sanity rentang gate (P11 C1/P16): ujung > 9.999.999 tidak
    # membuktikan; batas cap inklusif tetap membuktikan.
    assert ke_kontrak_live(
        validasi(OK), berkas_diff={"F01"},
        rentang_hunk={"F01": [(1, 999_999_999)]})["verdict"] == "UNCLEAR"
    assert ke_kontrak_live(
        validasi(OK), berkas_diff={"F01"},
        rentang_hunk={"F01": [(1, 10_000_000)]})["verdict"] == "UNCLEAR"
    assert ke_kontrak_live(
        validasi(OK), berkas_diff={"F01"},
        rentang_hunk={"F01": [(1, 9_999_999)]})["verdict"] == "TIDAK VALID"
    assert validasi(OK.replace("F01", "a/./b.py"))["rejected"]
    # Dotfile/dotdir awalan (T5d, union P17 di atas gate K1d): sah +
    # terbukti lokusnya; traversal tetap ditolak di semua bentuk.
    _dot = OK.replace("F01", ".github/workflows/ci.yml")
    assert validasi(_dot)["verdict"] == "TIDAK VALID"
    assert ke_kontrak_live(
        validasi(_dot), berkas_diff={".github/workflows/ci.yml"},
        rentang_hunk={".github/workflows/ci.yml": [(1, 10)]}
        )["verdict"] == "TIDAK VALID"
    assert validasi(OK.replace("F01", ".gitignore"))["verdict"] == \
        "TIDAK VALID"
    assert validasi(OK.replace("F01", "." + "a" * 199))["verdict"] == \
        "TIDAK VALID"  # tepat 200
    for _buruk in ("../x", "./x", "..", ".", ".../x", "..x/y",
                   ".github/../x", ".github/./x", ".github//x",
                   "/.github/x", ".github/", ".github/.",
                   "." + "a" * 200):  # 201 > cap
        assert validasi(OK.replace("F01", _buruk))["rejected"], _buruk
    assert validasi(
        "TEMUAN T1 K-DATA-01 PEMBLOKIR F01 3 5 | sebab satu\n"
        "TEMUAN T2 K-DATA-01 PEMBLOKIR F01 3 5 | sebab dua\n"
        "KONFLIK NIHIL\nSELESAI")["verdict"] == "TIDAK VALID"
    assert validasi(OK.replace("angka salah", "angka\u2061salah")
                    )["rejected"]
    assert validasi(OK.replace("angka salah", "angka\U000e0041salah")
                    )["rejected"]
    assert validasi("CATATAN:\nberpikir\nAKHIR CATATAN\n" + BERSIH,
                    izinkan_catatan=True)["verdict"] == "VALID"
    assert validasi("CATATAN:\nberpikir\nAKHIR CATATAN\n" + BERSIH
                    )["rejected"]
    assert validasi("CATATAN:\nberpikir\n" + BERSIH,
                    izinkan_catatan=True)["rejected"]
    # K1-3: CLI wajib lewat adapter P53 — lokus fiktif tanpa data
    # gate tidak boleh keluar sebagai VALID/TIDAK VALID final.
    import subprocess
    import tempfile
    def _cli(teks, *args):
        p = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), *args],
            input=teks.encode(), capture_output=True, timeout=60)
        return p.returncode, json.loads(p.stdout)
    _minor = ("TEMUAN T1 K-CODE-01 MINOR fiktif.py 1 1 | x\n"
              "KONFLIK NIHIL\nSELESAI")
    _pemblokir = _minor.replace("K-CODE-01 MINOR", "K-SEC-01 PEMBLOKIR")
    assert _cli(_minor)[1]["verdict"] == "UNCLEAR"
    assert _cli(_pemblokir)[1]["verdict"] == "UNCLEAR"
    _rc, _h = _cli(BERSIH)
    assert _rc == 0 and _h["verdict"] == "VALID"
    with tempfile.TemporaryDirectory() as _td:
        _gate = Path(_td) / "gate.json"
        _gate.write_text(json.dumps(
            {"berkas_diff": ["fiktif.py"],
             "rentang_hunk": {"fiktif.py": [[1, 1]]}}),
            encoding="utf-8")
        assert _cli(_minor, "--data-gate",
                    str(_gate))[1]["verdict"] == "VALID"
        assert _cli(_pemblokir, "--data-gate",
                    str(_gate))[1]["verdict"] == "TIDAK VALID"
        _gate.write_text("{rusak", encoding="utf-8")
        _rc, _h = _cli(_pemblokir, "--data-gate", str(_gate))
        assert _rc == 2 and _h["verdict"] == "UNCLEAR" \
            and _h["rejected"] is True
        # K1c catatan rendah: gate JSON ketat + O_NOFOLLOW.
        _gate.write_text(
            '{"berkas_diff": [], "berkas_diff": ["fiktif.py"],'
            ' "rentang_hunk": {"fiktif.py": [[1, 1]]}}',
            encoding="utf-8")
        _rc, _h = _cli(_minor, "--data-gate", str(_gate))
        assert _rc == 2 and _h["verdict"] == "UNCLEAR" \
            and _h["rejected"] is True
        _gate.write_text(
            '{"berkas_diff": ["fiktif.py"], "rentang_hunk":'
            ' {"fiktif.py": [[NaN, 1]]}}', encoding="utf-8")
        _rc, _h = _cli(_minor, "--data-gate", str(_gate))
        assert _rc == 2 and _h["rejected"] is True
        _gate.write_text(json.dumps(
            {"berkas_diff": ["fiktif.py"],
             "rentang_hunk": {"fiktif.py": [[1, 1]]}}),
            encoding="utf-8")
        _link = Path(_td) / "gate-link.json"
        os.symlink(_gate, _link)
        _rc, _h = _cli(_minor, "--data-gate", str(_link))
        assert _rc == 2 and _h["rejected"] is True
        _fifo = Path(_td) / "gate-fifo.json"
        os.mkfifo(_fifo)
        _rc, _h = _cli(_minor, "--data-gate", str(_fifo))
        assert _rc == 2 and _h["rejected"] is True
    print("self-test idlist_guard hijau:", 4 + len(buruk) + 6 + 18 + 6 + 4 + 16,
          "kasus")


def _muat_data_gate(jalur):
    """Muat --data-gate JSON fail-closed -> (berkas_diff,
    rentang_hunk). ValueError bila hilang/symlink/bukan reguler/
    melebihi cap/bukan JSON/skema salah — CLI tidak boleh jatuh
    kembali ke verdict tanpa atribusi karena gate rusak.
    K1c catatan rendah: buka O_NOFOLLOW|O_NONBLOCK + fstat pada
    fd yang sama (lstat->open lama punya lomba tukar symlink;
    O_NONBLOCK supaya FIFO ditolak fstat, bukan menggantung),
    dan parse lewat safe_io.parse_json_strict (kunci duplikat —
    termasuk escape ekuivalen — BOM, konstanta NaN/Infinity,
    integer >19 digit, nesting dalam ditolak, sama seperti
    modul lain; json.loads lama menerima kunci duplikat
    last-wins)."""
    fd = os.open(jalur, os.O_RDONLY | os.O_NOFOLLOW
                 | os.O_NONBLOCK)
    try:
        st = os.fstat(fd)
        if not stat_mod.S_ISREG(st.st_mode) or st.st_nlink > 1:
            raise ValueError("data gate bukan berkas reguler tunggal")
        if st.st_size > MAX_BYTES:
            raise ValueError("data gate melebihi cap 256KiB")
        potongan = []
        sisa = MAX_BYTES + 1
        while sisa > 0:
            blok = os.read(fd, sisa)
            if not blok:
                break
            potongan.append(blok)
            sisa -= len(blok)
        mentah = b"".join(potongan)
    finally:
        os.close(fd)
    if len(mentah) > MAX_BYTES:
        raise ValueError("data gate melebihi cap 256KiB")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    # Impor tidak boleh menulis __pycache__ ke pohon yang sedang
    # diverifikasi (pola preflight_agent).
    sys.dont_write_bytecode = True
    try:
        from safe_io import SafeIOError, parse_json_strict
    except ImportError as exc:
        raise ValueError(f"safe_io tidak terimpor: {exc}") from exc
    try:
        data = parse_json_strict(mentah, MAX_BYTES, "data gate")
    except SafeIOError as exc:
        raise ValueError(str(exc)) from exc
    if not isinstance(data, dict) or \
            set(data) - {"berkas_diff", "rentang_hunk"}:
        raise ValueError("data gate harus objek "
                         "{berkas_diff, rentang_hunk}")
    berkas_diff = data.get("berkas_diff")
    rentang_hunk = data.get("rentang_hunk")
    if berkas_diff is not None and (
            not isinstance(berkas_diff, list)
            or len(berkas_diff) > 4096
            or any(not isinstance(b, str) or not b
                   or len(b) > 200 or _teks_buruk(b)
                   for b in berkas_diff)):
        raise ValueError("berkas_diff harus daftar nama berkas")
    if rentang_hunk is not None:
        if not isinstance(rentang_hunk, dict) \
                or len(rentang_hunk) > 4096:
            raise ValueError("rentang_hunk harus objek berkas->rentang")
        for berkas, rentang in rentang_hunk.items():
            if not isinstance(berkas, str) or not berkas \
                    or len(berkas) > 200 or _teks_buruk(berkas) \
                    or not isinstance(rentang, list) \
                    or len(rentang) > 4096 \
                    or any(not isinstance(r, list) or len(r) != 2
                           or any(not isinstance(x, int)
                                  or isinstance(x, bool)
                                  or not 1 <= x <= 9_999_999
                                  for x in r)
                           or r[0] > r[1] for r in rentang):
                raise ValueError(
                    "rentang_hunk harus {berkas: [[awal, akhir]]}")
    return berkas_diff, rentang_hunk


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--self-test"]:
        self_test()
        return 0
    gate_jalur = None
    if len(argv) == 2 and argv[0] == "--data-gate":
        gate_jalur = argv[1]
    elif argv:
        print("penggunaan: idlist_guard.py [--self-test] "
              "[--data-gate gate.json] < keluaran.txt",
              file=sys.stderr)
        return 2
    berkas_diff = rentang_hunk = None
    if gate_jalur is not None:
        try:
            berkas_diff, rentang_hunk = _muat_data_gate(gate_jalur)
        except (OSError, ValueError, UnicodeDecodeError) as exc:
            hasil = {"verdict": "UNCLEAR", "rejected": True,
                     "violations": [f"data gate tidak sah: {exc}"],
                     "temuan": [], "findings": [], "konflik": []}
            print(json.dumps(hasil, ensure_ascii=False,
                             allow_nan=False))
            return 2
    mentah = sys.stdin.buffer.read(MAX_BYTES + 1)
    try:
        teks = mentah.decode("utf-8")
    except UnicodeDecodeError:
        mentah_hasil = {"verdict": "UNCLEAR", "rejected": True,
                        "violations": ["keluaran bukan UTF-8 sah"],
                        "temuan": [], "konflik": []}
    else:
        mentah_hasil = validasi(teks)
    # K1-3: verdict CLI selalu verdict adapter P53, bukan
    # validasi() mentah. temuan mentah tetap disertakan untuk
    # pemanggil lama; findings = bentuk kontrak live.
    hasil = ke_kontrak_live(mentah_hasil, berkas_diff=berkas_diff,
                            rentang_hunk=rentang_hunk)
    hasil["temuan"] = mentah_hasil.get("temuan", [])
    print(json.dumps(hasil, ensure_ascii=False, allow_nan=False))
    return 2 if hasil["rejected"] else 0


if __name__ == "__main__":
    sys.exit(main())
