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
exit 0 bila diterima, 2 bila rejected (fail-closed). --self-test
menjalankan pemeriksaan internal.
"""
import json
import re
import sys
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
_TEMUAN_RE = re.compile(
    r"TEMUAN T([1-9][0-9]?) (K-[A-Z]+(?:-[A-Z]+)?-[0-9]{2}) "
    r"(PEMBLOKIR|DOKUMEN|MINOR) ([A-Za-z0-9][A-Za-z0-9._/-]{0,199}) "
    rf"({_ANGKA}) ({_ANGKA}) \| (\S(?:.*\S)?)")
_KONFLIK_RE = re.compile(r"KONFLIK \| (\S(?:.*\S)?)")
_LEGACY_RE = re.compile(
    r"T([1-9][0-9]?) (K-[A-Z]+(?:-[A-Z]+)?-[0-9]{2}) "
    r"(PEMBLOKIR|DOKUMEN|MINOR)")


def _teks_buruk(s):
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
    return 0 < len(s) <= maks and not _teks_buruk(s) and "  " not in s


def validasi(teks):
    """Validasi SELURUH keluaran teks kanonik.

    -> dict verdict/rejected/violations/temuan/konflik.
    """
    def tolak(pesan):
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": [pesan], "temuan": [], "konflik": []}

    if not isinstance(teks, str) or not teks.strip():
        return tolak("keluaran kosong/bukan teks")
    if len(teks.encode("utf-8", "surrogatepass")) > MAX_BYTES:
        return tolak("keluaran melebihi 256KiB")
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
                    or ".." in berkas.split("/")
                    or berkas.endswith(("/", "."))):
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
    kunci = [(t["kriteria_id"], t["severity"], t["berkas"],
              t["baris_awal"], t["baris_akhir"]) for t in temuan]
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


def gabung_kanal(keluaran_utama, keluaran_lama=None):
    """Whole-output utama + rekonsiliasi kanal verdict lama (chaos).

    Kanal lama opsional hanya boleh menguatkan dalam format ketat
    ``T<n> K-XXX-NN SEVERITY`` berurutan tanpa konten lain; format
    bebas apa pun ditolak fail-closed, bukan diekstrak sebagian.
    """
    r = validasi(keluaran_utama)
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
    print("self-test idlist_guard hijau:", 4 + len(buruk) + 6, "kasus")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--self-test"]:
        self_test()
        return 0
    if argv:
        print("penggunaan: idlist_guard.py [--self-test] < keluaran.txt",
              file=sys.stderr)
        return 2
    mentah = sys.stdin.buffer.read(MAX_BYTES + 1)
    try:
        teks = mentah.decode("utf-8")
    except UnicodeDecodeError:
        hasil = {"verdict": "UNCLEAR", "rejected": True,
                 "violations": ["keluaran bukan UTF-8 sah"],
                 "temuan": [], "konflik": []}
    else:
        hasil = validasi(teks)
    print(json.dumps(hasil, ensure_ascii=False, allow_nan=False))
    return 2 if hasil["rejected"] else 0


if __name__ == "__main__":
    sys.exit(main())
