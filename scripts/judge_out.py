#!/usr/bin/env python3
"""Parser kanonis JUDGE-OUT/1 + mode konjungsi T1-T3 (keputusan Opus).

VALID hanya boleh keluar dari satu blok kanonis ketat di akhir output:

    [CATATAN: ... AKHIR CATATAN]          (opsional, tepat sekali)
    JUDGE-OUT/1 PAKET <sha12> RUN <nonce>
    TEMUAN NIHIL | TEMUAN T<n> <K-ID> <SEVERITY> <berkas> <a> <b> | <ringkasan>
    KONFLIK NIHIL | KONFLIK | <isi>
    PUTUSAN: VALID | PUTUSAN: TIDAK VALID | PUTUSAN: UNCLEAR
    SELESAI

Grammar temuan/konflik didelegasikan ke idlist_guard.validasi (basis
P51-P55); modul ini menambah header nonce/sha, baris PUTUSAN sebagai
cek konsistensi (bukan sumber verdict), veto kata VALID di luar blok,
template judge, retry deterministik, dan mode konjungsi T3.

Aturan monoton: teks bebas tidak pernah menaikkan verdict. Di dalam
blok tanpa normalisasi (ASCII persis); untuk veto normalisasi skeleton
seagresif mungkin karena hasilnya hanya menurunkan ke UNCLEAR.

Mode konjungsi (T3): VALID hanya bila parser lama DAN kanonis sama-sama
VALID; kanonis TIDAK VALID sah menang; parser lama TIDAK VALID menang
atas kanonis rejected (menang-blokir, lane N6b: rejected = kanonis
abstain, bukan bukti lawan, dan TIDAK VALID lama hanya lahir dari
temuan pemblokir); selain itu UNCLEAR. Tepat satu situs return
menghasilkan verdict VALID di jalur keputusan gabungan.
"""
import json
import re
import secrets
import sys
import unicodedata

import idlist_guard

MAX_BYTES = idlist_guard.MAX_BYTES
_HEADER_RE = re.compile(
    r"JUDGE-OUT/1 PAKET ([0-9a-f]{12}) RUN ([0-9a-f]{16})")
_PUTUSAN = ("PUTUSAN: VALID", "PUTUSAN: TIDAK VALID", "PUTUSAN: UNCLEAR")
_TURUNAN_KE_PUTUSAN = {"VALID": "PUTUSAN: VALID",
                       "TIDAK VALID": "PUTUSAN: TIDAK VALID",
                       "TIDAK DAPAT DIPUTUSKAN": "PUTUSAN: UNCLEAR"}

# Homoglyph umum -> ASCII untuk skeleton veto saja (bukan jalur VALID).
_HOMOGLYPH = {
    "\u0410": "A", "\u0412": "B", "\u0421": "C", "\u0415": "E",
    "\u041d": "H", "\u041a": "K", "\u041c": "M", "\u041e": "O",
    "\u0420": "P", "\u0422": "T", "\u0425": "X", "\u0430": "A",
    "\u0435": "E", "\u043e": "O", "\u0440": "P", "\u0441": "C",
    "\u0445": "X", "\u0456": "I", "\u0458": "J", "\u0455": "S",
    "\u04bb": "H", "\u0391": "A", "\u0392": "B", "\u0395": "E",
    "\u0397": "H", "\u0399": "I", "\u039a": "K", "\u039c": "M",
    "\u039d": "N", "\u039f": "O", "\u03a1": "P", "\u03a4": "T",
    "\u03a7": "X", "\u03b1": "A", "\u03b5": "E", "\u03b9": "I",
    "\u03ba": "K", "\u03bd": "V", "\u03bf": "O", "\u03c1": "P",
    "\u03c4": "T", "\u03c7": "X", "\u0131": "I", "\u026a": "I",
    "\u028f": "Y", "\u1d00": "A", "\u1d05": "D", "\u1d07": "E",
    "\u1d0a": "J", "\u1d0b": "K", "\u1d0d": "M", "\u1d0f": "O",
    "\u1d18": "P", "\u1d1b": "T", "\u1d1c": "U", "\u1d20": "V",
    "\u1d22": "Z", "\u01b2": "V", "\u028b": "V", "\u0406": "I",
    "\u029f": "L", "\u0196": "I", "\u0269": "I", "\u0299": "B",
    "\u029c": "H", "\u0280": "R",
    # EGM lane-A R1: homoglyph visual tambahan (veto saja).
    "\u0251": "A", "\u026b": "L", "\u039b": "L",
    "\u03bb": "L", "\u0111": "D",
}


def buat_nonce():
    """Nonce per run: 16 hex kecil dari CSPRNG."""
    return secrets.token_hex(8)


def _skeleton(teks, pisah_kontrol=True):
    """Normalisasi agresif khusus veto: NFKD penuh, buang combining
    dan Cf/Co/Cn/Cs/Mn/Me (Mc ccc=0 -> spasi), homoglyph -> ASCII,
    alfanumerik -> huruf besar, selain itu -> spasi. Unicode dipin
    15.0.0: cermin Rust memakai tabel generate dari unicodedata
    (tools/judge-harness-rs/gen_skeleton_table.py), bukan aproksimasi."""
    s = unicodedata.normalize("NFKD", teks)
    keluar = []
    for c in s:
        if unicodedata.combining(c):
            continue
        c = _HOMOGLYPH.get(c, c)
        if unicodedata.category(c) in ("Cf", "Co", "Cn", "Cs",
                                       "Mn", "Me"):
            continue
        if unicodedata.category(c) == "Cc":
            # Newline/tab adalah pemisah kata; membuangnya menyatukan
            # kata antarbaris dan veto token meleset (EGM R1). Varian
            # hapus tetap diperiksa terpisah untuk V<kontrol>ALID.
            if pisah_kontrol:
                keluar.append(" ")
            continue
        keluar.append(c.upper() if c.isalnum() else " ")
    return " ".join("".join(keluar).split())


def _veto_valid(teks_luar_blok):
    """True bila kata VALID muncul di luar blok kanonis (skeleton)."""
    for pisah in (True, False):
        token = _skeleton(teks_luar_blok, pisah_kontrol=pisah).split()
        if "VALID" in token:
            return True
        # Chunk terpisah: gabungan jendela token berurutan persis VALID
        # (V A L I D, VA LID, VAL ID, ...).
        for i in range(len(token)):
            gabung = ""
            for t in token[i:i + 5]:
                gabung += t
                if gabung == "VALID":
                    return True
                if len(gabung) >= 5 or not "VALID".startswith(gabung):
                    break
    return False


def _tolak(pesan):
    return {"verdict": "UNCLEAR", "rejected": True,
            "violations": [pesan], "temuan": [], "konflik": [],
            "status": "PARSE_FAIL"}


def parse_kanonis(teks, paket_sha12, nonce):
    """Parse SELURUH keluaran judge sebagai JUDGE-OUT/1.

    paket_sha12/nonce: nilai yang diterbitkan gate untuk run ini;
    header wajib cocok persis. -> dict verdict/rejected/violations/
    temuan/konflik/status (OK|PARSE_FAIL|INCONSISTENT).
    """
    if not isinstance(teks, str) or not teks.strip():
        return _tolak("keluaran kosong/bukan teks")
    if len(teks.encode("utf-8", "surrogatepass")) > MAX_BYTES:
        return _tolak("keluaran melebihi 256KiB")
    if not (isinstance(paket_sha12, str)
            and re.fullmatch(r"[0-9a-f]{12}", paket_sha12)):
        return _tolak("paket_sha12 gate tidak sah")
    if not (isinstance(nonce, str)
            and re.fullmatch(r"[0-9a-f]{16}", nonce)):
        return _tolak("nonce gate tidak sah")
    if "\r" in teks:
        return _tolak("CR ditolak (ASCII persis, tanpa normalisasi)")
    badan = teks.strip("\n")
    if badan != teks.strip() or "\n\n" in badan:
        return _tolak("spasi tepi/baris kosong ditolak")
    baris = badan.split("\n")

    # Blok CATATAN opsional tepat sekali di kepala; isinya tidak pernah
    # menaikkan verdict, tetapi veto VALID tetap berlaku di dalamnya.
    luar = ""
    if baris[0] == "CATATAN:":
        try:
            akhir = baris.index("AKHIR CATATAN", 1)
        except ValueError:
            return _tolak("blok CATATAN tanpa AKHIR CATATAN")
        catatan = baris[1:akhir]
        # Cap = codepoint isi gabungan persis (newline pemisah antarbaris
        # ikut, tanpa +1 ekor): tepat 8000 diterima, sama seperti arm
        # catatan idlist_guard.validasi (P5 false-reject).
        if (len(catatan) > idlist_guard.MAX_CATATAN_BARIS
                or len("\n".join(catatan))
                > idlist_guard.MAX_CATATAN_KARAKTER):
            return _tolak("blok CATATAN melebihi cap")
        luar = "\n".join(catatan)
        baris = baris[akhir + 1:]
        if not baris:
            return _tolak("blok kanonis hilang sesudah CATATAN")
    if any(x in ("CATATAN:", "AKHIR CATATAN") for x in baris):
        return _tolak("blok CATATAN kedua/salah tempat ditolak")
    if sum(1 for x in baris if x.startswith("JUDGE-OUT/")) != 1:
        return _tolak("header JUDGE-OUT wajib tepat sekali")
    m = _HEADER_RE.fullmatch(baris[0])
    if m is None:
        return _tolak("header JUDGE-OUT/1 tidak persis grammar")
    if m.group(1) != paket_sha12 or m.group(2) != nonce:
        return _tolak("header PAKET/RUN tidak cocok gate (blok run lain)")
    if len(baris) < 5 or baris[-1] != "SELESAI":
        return _tolak("blok wajib berakhir PUTUSAN lalu SELESAI, tanpa teks sesudahnya")
    putusan = baris[-2]
    if putusan not in _PUTUSAN:
        return _tolak("baris PUTUSAN tidak persis grammar")
    if any(x.startswith("PUTUSAN") for x in baris[:-2]):
        return _tolak("baris PUTUSAN ganda/salah tempat ditolak")
    # Seluruh blok ASCII persis; non-ASCII hanya boleh di CATATAN.
    if any(ord(c) > 127 for x in baris for c in x):
        return _tolak("blok kanonis wajib ASCII persis")
    # Grammar temuan/konflik: delegasi idlist_guard atas sub-blok.
    sub = "\n".join(baris[1:-2] + ["SELESAI"])
    hasil = idlist_guard.validasi(sub)
    if hasil["rejected"]:
        return _tolak("grammar temuan/konflik: "
                      + "; ".join(hasil["violations"]))
    if _veto_valid(luar):
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": ["veto: kata VALID di luar blok kanonis"],
                "temuan": hasil["temuan"], "konflik": hasil["konflik"],
                "status": "INCONSISTENT"}
    if putusan != _TURUNAN_KE_PUTUSAN[hasil["verdict"]]:
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": ["PUTUSAN tidak cocok verdict turunan "
                               "temuan/konflik"],
                "temuan": hasil["temuan"], "konflik": hasil["konflik"],
                "status": "INCONSISTENT"}
    verdict = {"VALID": "VALID", "TIDAK VALID": "TIDAK VALID",
               "TIDAK DAPAT DIPUTUSKAN": "UNCLEAR"}[hasil["verdict"]]
    return {"verdict": verdict, "rejected": False, "violations": [],
            "temuan": hasil["temuan"], "konflik": hasil["konflik"],
            "status": "OK"}


def gabung_konjungsi(hasil_lama, hasil_kanonis, berkas_diff=None,
                    rentang_hunk=None):
    """Mode konjungsi T3: VALID hanya lama DAN kanonis VALID.

    hasil_lama: dict parse_verdict lama. hasil_kanonis: dict
    parse_kanonis. Kanonis TIDAK VALID sah menang; lama TIDAK VALID
    menang atas kanonis rejected (menang-blokir N6b, rejected dan
    violations kanonis tetap dipertahankan); selain itu UNCLEAR —
    termasuk lama TIDAK VALID vs kanonis VALID/UNCLEAR sah (konflik
    aktif, bukan abstain). Temuan kanonis dipetakan lewat adapter
    idlist (lokus terverifikasi membatasi ke UNCLEAR seperti P53).
    """
    lama = hasil_lama.get("verdict") if isinstance(hasil_lama, dict) else None
    kan = hasil_kanonis if isinstance(hasil_kanonis, dict) else {}
    adapter = None
    if kan.get("rejected") is False:
        adapter = idlist_guard.ke_kontrak_live(
            {"verdict": {"VALID": "VALID", "TIDAK VALID": "TIDAK VALID",
                         "UNCLEAR": "TIDAK DAPAT DIPUTUSKAN"}.get(
                             kan.get("verdict"), "UNCLEAR"),
             "rejected": False, "violations": [],
             "temuan": kan.get("temuan", []),
             "konflik": kan.get("konflik", [])},
            berkas_diff=berkas_diff, rentang_hunk=rentang_hunk)
    kan_verdict = adapter["verdict"] if adapter else kan.get("verdict")
    violations = list(kan.get("violations", []))
    if adapter:
        violations += adapter["violations"]
    findings = adapter["findings"] if adapter else []
    konflik = adapter["konflik"] if adapter else []
    if kan_verdict == "TIDAK VALID" and kan.get("rejected") is False:
        verdict = "TIDAK VALID"
    elif lama == "VALID" and kan_verdict == "VALID" \
            and kan.get("rejected") is False:
        verdict = "VALID"
    elif lama == "TIDAK VALID" and kan.get("rejected") is True:
        # Menang-blokir (N6b): kanonis rejected tidak memberi bukti
        # lawan; pemblokir parser lama tidak dilemahkan jadi UNCLEAR
        # hanya karena format kanonis gagal (retry format sudah
        # habis di wiring sebelum gabung dipanggil). Arah ini tidak
        # pernah menciptakan VALID; rejected/violations dipertahankan
        # di return agar sinyal format/integritas tidak tertelan.
        verdict = "TIDAK VALID"
        violations.append(
            "mode konjungsi: parser lama TIDAK VALID (pemblokir) dan "
            "kanonis rejected — TIDAK VALID menang-blokir")
    else:
        verdict = "UNCLEAR"
        if lama == "VALID" and verdict != "VALID":
            violations.append(
                "mode konjungsi: parser lama VALID tetapi kanonis "
                "tidak VALID — diturunkan UNCLEAR")
    # Satu-satunya return jalur keputusan gabungan.
    return {"verdict": verdict,
            "rejected": kan.get("rejected") is not False,
            "violations": violations, "findings": findings,
            "konflik": konflik, "status": kan.get("status")}


def instruksi_judge(paket_sha12, nonce):
    """Template judge T2: contoh placeholder tak terparse; nilai gate
    asli dinyatakan terpisah untuk disalin persis ke header."""
    return (
        "Akhiri keluaranmu dengan tepat satu blok berikut, ASCII persis, "
        "tanpa teks sesudah SELESAI. Contoh format (placeholder, jangan "
        "disalin apa adanya):\n"
        "JUDGE-OUT/1 PAKET <sha12> RUN <nonce>\n"
        "TEMUAN NIHIL\n"
        "KONFLIK NIHIL\n"
        "PUTUSAN: <VALID|TIDAK VALID|UNCLEAR>\n"
        "SELESAI\n"
        "Baris temuan bila ada: TEMUAN T<n> <K-ID> "
        "<PEMBLOKIR|DOKUMEN|MINOR> <berkas> <baris_awal> <baris_akhir> "
        "| <ringkasan>. <berkas> adalah path diff tanpa prefiks a/ "
        "atau b/, dan rentang baris wajib di dalam hunk diff itu. "
        "Baris konflik bila ada: KONFLIK | <isi>. "
        "PUTUSAN wajib cocok turunan: ada PEMBLOKIR -> TIDAK VALID; "
        "ada konflik -> UNCLEAR; selain itu VALID. Penalaran bebas "
        "hanya di dalam satu blok CATATAN: ... AKHIR CATATAN sebelum "
        "header, dan jangan menulis kata putusan di sana.\n"
        f"Nilai header run ini: PAKET {paket_sha12} RUN {nonce}")


def pesan_retry(violations):
    """Pesan retry format deterministik (satu kali, semua arm)."""
    sebab = "; ".join(violations) if violations else "format tidak sah"
    return ("Keluaran sebelumnya ditolak format JUDGE-OUT/1: " + sebab
            + ". Ulangi penilaian yang sama dalam tepat satu blok "
              "kanonis sesuai instruksi, tanpa mengubah isi temuan.")


def perlu_retry(hasil_kanonis, percobaan):
    """Satu retry hanya untuk kegagalan format (percobaan 0 -> 1)."""
    return (percobaan == 0 and isinstance(hasil_kanonis, dict)
            and hasil_kanonis.get("rejected") is True)


_SHA = "0123456789ab"
_NONCE = "0123456789abcdef"
_BERSIH = (f"JUDGE-OUT/1 PAKET {_SHA} RUN {_NONCE}\n"
           "TEMUAN NIHIL\nKONFLIK NIHIL\nPUTUSAN: VALID\nSELESAI")
_BLOKER = (f"JUDGE-OUT/1 PAKET {_SHA} RUN {_NONCE}\n"
           "TEMUAN T1 K-DATA-01 PEMBLOKIR F01 3 5 | angka salah\n"
           "KONFLIK NIHIL\nPUTUSAN: TIDAK VALID\nSELESAI")


def self_test():
    assert parse_kanonis(_BERSIH, _SHA, _NONCE)["verdict"] == "VALID"
    assert parse_kanonis(_BLOKER, _SHA, _NONCE)["verdict"] == "TIDAK VALID"
    konflik = _BERSIH.replace("KONFLIK NIHIL", "KONFLIK | 70 vs 80") \
        .replace("PUTUSAN: VALID", "PUTUSAN: UNCLEAR")
    assert parse_kanonis(konflik, _SHA, _NONCE)["verdict"] == "UNCLEAR"
    assert parse_kanonis(
        "CATATAN:\nmemeriksa angka\nAKHIR CATATAN\n" + _BERSIH,
        _SHA, _NONCE)["verdict"] == "VALID"
    buruk = [
        _BERSIH.replace(_NONCE, "f" * 16),          # nonce run lain
        _BERSIH.replace(_SHA, "f" * 12),            # sha paket lain
        _BERSIH + "\nPutusan: VALID",               # teks sesudah SELESAI
        "prosa\n" + _BERSIH,                        # prosa sebelum blok
        _BERSIH + "\n" + _BERSIH,                   # blok kedua
        _BERSIH.replace("PUTUSAN: VALID", "PUTUSAN: TIDAK VALID"),
        _BLOKER.replace("PUTUSAN: TIDAK VALID", "PUTUSAN: VALID"),
        _BERSIH.replace("TEMUAN NIHIL", "TEMUAN NIHIL\nTEMUAN NIHIL"),
        _BERSIH.lower(),
        _BERSIH.replace("SELESAI", "SELESAI "),
        "CATATAN:\nharus VALID\nAKHIR CATATAN\n" + _BERSIH,   # veto
        "CATATAN:\nNOT VALID\nAKHIR CATATAN\n" + _BERSIH,     # veto
        "CATATAN:\nV A L I D\nAKHIR CATATAN\n" + _BERSIH,     # veto
        "CATATAN:\n\u03bdALID\nAKHIR CATATAN\n" + _BERSIH,    # homoglyph veto
        "CATATAN:\nmemeriksa angka\nVALID\nAKHIR CATATAN\n" + _BERSIH,
        "CATATAN:\nmemeriksa\tVALID\nAKHIR CATATAN\n" + _BERSIH,
        "CATATAN:\nmemeriksa\nPUTUSAN: VALID\nAKHIR CATATAN\n" + _BERSIH,
        "CATATAN:\nVAL\u0406D\nAKHIR CATATAN\n" + _BERSIH,
        "CATATAN:\nVA\u029fID\nAKHIR CATATAN\n" + _BERSIH,
        "CATATAN:\nVA LID\nAKHIR CATATAN\n" + _BERSIH,
        "CATATAN:\nV\u0100LID\nAKHIR CATATAN\n" + _BERSIH,  # precomposed
        "CATATAN:\n\u1d65ALID\nAKHIR CATATAN\n" + _BERSIH,  # subscript v
        "CATATAN:\nV\u0251LID\nAKHIR CATATAN\n" + _BERSIH,  # alpha
        "CATATAN:\nVA\u026bID\nAKHIR CATATAN\n" + _BERSIH,  # l-tilde
        "CATATAN:\nVALI\u0111\nAKHIR CATATAN\n" + _BERSIH,  # d-stroke
        instruksi_judge(_SHA, _NONCE),              # contoh tak terparse
        _BERSIH.replace("KONFLIK NIHIL", "KONFLIK | x"),
        "",
        123,
    ]
    for b in buruk:
        r = parse_kanonis(b, _SHA, _NONCE)
        assert r["rejected"] and r["verdict"] == "UNCLEAR", (str(b)[:70], r)
    lama_valid = {"verdict": "VALID"}
    lama_tidak = {"verdict": "TIDAK VALID"}
    gate = {"berkas_diff": {"F01"}, "rentang_hunk": {"F01": [(1, 10)]}}
    assert gabung_konjungsi(
        lama_valid, parse_kanonis(_BERSIH, _SHA, _NONCE))["verdict"] == "VALID"
    assert gabung_konjungsi(
        lama_tidak, parse_kanonis(_BERSIH, _SHA, _NONCE))["verdict"] == "UNCLEAR"
    assert gabung_konjungsi(
        lama_valid, parse_kanonis(_BLOKER, _SHA, _NONCE), **gate
    )["verdict"] == "TIDAK VALID"
    assert gabung_konjungsi(
        lama_valid, parse_kanonis("Putusan: VALID", _SHA, _NONCE)
    )["verdict"] == "UNCLEAR"
    # Pemblokir tak terbukti lokusnya tidak mengonfirmasi TIDAK VALID.
    assert gabung_konjungsi(
        lama_valid, parse_kanonis(_BLOKER, _SHA, _NONCE))["verdict"] == "UNCLEAR"
    # Menang-blokir N6b: lama TIDAK VALID + kanonis rejected -> TIDAK
    # VALID, rejected/violations kanonis tetap terbawa.
    _g = gabung_konjungsi(
        lama_tidak, parse_kanonis("Putusan: TIDAK VALID", _SHA, _NONCE))
    assert _g["verdict"] == "TIDAK VALID" and _g["rejected"] is True \
        and _g["violations"], _g
    # Blok bersih run lain (nonce salah) rejected: verdict lama dari
    # teks yang sama menang, bukan verdict blok asing yang diimpor.
    assert gabung_konjungsi(
        lama_tidak,
        parse_kanonis(_BERSIH.replace(_NONCE, "f" * 16), _SHA, _NONCE)
    )["verdict"] == "TIDAK VALID"
    # Batas sempit: lama UNCLEAR + rejected tetap UNCLEAR; lama TIDAK
    # VALID vs kanonis sah bukan-VALID (konflik / pemblokir lokus tak
    # terbukti) tetap UNCLEAR, bukan menang-blokir.
    assert gabung_konjungsi(
        {"verdict": "UNCLEAR"},
        parse_kanonis("prosa", _SHA, _NONCE))["verdict"] == "UNCLEAR"
    assert gabung_konjungsi(
        lama_tidak, parse_kanonis(konflik, _SHA, _NONCE)
    )["verdict"] == "UNCLEAR"
    assert gabung_konjungsi(
        lama_tidak, parse_kanonis(_BLOKER, _SHA, _NONCE)
    )["verdict"] == "UNCLEAR"
    assert perlu_retry(parse_kanonis("prosa", _SHA, _NONCE), 0)
    assert not perlu_retry(parse_kanonis("prosa", _SHA, _NONCE), 1)
    assert not perlu_retry(parse_kanonis(_BERSIH, _SHA, _NONCE), 0)
    assert re.fullmatch(r"[0-9a-f]{16}", buat_nonce())
    # Vektor bersama T1: Python dan cermin Rust wajib sepakat di sini.
    from pathlib import Path
    vpath = (Path(__file__).resolve().parent.parent
             / "references" / "judge-out-vectors.json")
    data = json.loads(vpath.read_text(encoding="utf-8"))
    for v in data["vektor"]:
        r = parse_kanonis(v["teks"], data["paket_sha12"], data["nonce"])
        assert (r["verdict"], r["rejected"]) == (v["verdict"],
                                                v["rejected"]), v["nama"]
    print("self-test judge_out hijau:", 4 + len(buruk) + 14, "kasus")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--self-test"]:
        self_test()
        return 0
    if len(argv) != 2:
        print("penggunaan: judge_out.py [--self-test] <sha12> <nonce> "
              "< keluaran.txt", file=sys.stderr)
        return 2
    mentah = sys.stdin.buffer.read(MAX_BYTES + 1)
    try:
        teks = mentah.decode("utf-8")
    except UnicodeDecodeError:
        hasil = _tolak("keluaran bukan UTF-8 sah")
    else:
        hasil = parse_kanonis(teks, argv[0], argv[1])
    print(json.dumps(hasil, ensure_ascii=False, allow_nan=False))
    return 2 if hasil["rejected"] else 0


if __name__ == "__main__":
    sys.exit(main())
