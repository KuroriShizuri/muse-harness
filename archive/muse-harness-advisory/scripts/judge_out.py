#!/usr/bin/env python3
"""Parser canonical JUDGE-OUT/1 + mode konjungsi T1-T3 (decision Opus).

VALID only may exit from one block canonical strict in final output:

    [CATATAN: ... Final CATATAN]          (optional, exact once)
    JUDGE-OUT/1 Packet <sha12> RUN <nonce>
    TEMUAN NIHIL | FINDING T<n> <K-ID> <SEVERITY> <file> <a> <b> | <summary>
    KONFLIK NIHIL | CONFLICT | <content>
    PUTUSAN: VALID | PUTUSAN: TIDAK VALID | PUTUSAN: UNCLEAR
    Done

Grammar finding/conflict didelegasikan to idlist_guard.validation (basis
P51-P55); module this adding header nonce/sha, line PUTUSAN as
check consistency (not source verdict), veto word VALID outside block,
template judge, retry deterministic, and mode konjungsi T3.

Rule monoton: text free never raise verdict. Inside
block without normalization (ASCII exactly); for veto normalization skeleton
seagresif maybe because its result only lower to UNCLEAR.

Mode konjungsi (T3): VALID only if parser old And canonical same-same
VALID; canonical TIDAK VALID valid win; parser old TIDAK VALID win
on canonical rejected (win-block, lane N6b: rejected = canonical
abstain, not evidence lawan, and TIDAK VALID old only born from
finding blocker); besides that UNCLEAR. Exact one site return
produce verdict VALID in path decision combined.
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

# Homoglyph general -> ASCII for skeleton veto only (not path VALID).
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
    # EGM lane-A R1: homoglyph visual additional (veto only).
    "\u0251": "A", "\u026b": "L", "\u039b": "L",
    "\u03bb": "L", "\u0111": "D",
}


def buat_nonce():
    """Nonce per run: 16 hex small from CSPRNG."""
    return secrets.token_hex(8)


def _skeleton(teks, pisah_kontrol=True):
    """Normalization agresif specific veto: NFKD full, buang combining
    and Cf/Co/Cn/Cs/Mn/Me (Mc ccc=0 -> space), homoglyph -> ASCII,
    alfanumerik -> letter large, besides that -> space. Unicode dipin
    15.0.0: mirror Rust using table generate from unicodedata
    (tools/judge-harness-rs/gen_skeleton_table.py), not aproksimasi."""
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
            # Newline/tab is separator word; its throw away uniting
            # word antarbaris and veto token meleset (EGM R1). Variant
            # delete remain checked separate for V<control>ALID.
            if pisah_kontrol:
                keluar.append(" ")
            continue
        keluar.append(c.upper() if c.isalnum() else " ")
    return " ".join("".join(keluar).split())


def _veto_valid(teks_luar_blok):
    """True if word VALID appear outside block canonical (skeleton)."""
    for pisah in (True, False):
        token = _skeleton(teks_luar_blok, pisah_kontrol=pisah).split()
        if "VALID" in token:
            return True
        # Chunk separate: combined window token sequentially exactly VALID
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
    """Parse ENTIRE output judge as JUDGE-OUT/1.

    package_sha12/nonce: value that diterbitkan gate for run this;
    header must match exactly. -> dict verdict/rejected/violations/
    finding/conflict/status (OK|PARSE_FAIL|INCONSISTENT).
    """
    if not isinstance(teks, str) or not teks.strip():
        return _tolak("output empty/not text")
    if len(teks.encode("utf-8", "surrogatepass")) > MAX_BYTES:
        return _tolak("output exceed 256KiB")
    if not (isinstance(paket_sha12, str)
            and re.fullmatch(r"[0-9a-f]{12}", paket_sha12)):
        return _tolak("package_sha12 gate not valid")
    if not (isinstance(nonce, str)
            and re.fullmatch(r"[0-9a-f]{16}", nonce)):
        return _tolak("nonce gate not valid")
    if "\r" in teks:
        return _tolak("CR rejected (ASCII exactly, without normalization)")
    badan = teks.strip("\n")
    if badan != teks.strip() or "\n\n" in badan:
        return _tolak("space edge/line empty rejected")
    baris = badan.split("\n")

    # Block CATATAN optional exact once in head; its content never
    # raise verdict, but veto VALID remain valid in its in.
    luar = ""
    if baris[0] == "CATATAN:":
        try:
            akhir = baris.index("Final CATATAN", 1)
        except ValueError:
            return _tolak("block CATATAN without Final CATATAN")
        catatan = baris[1:akhir]
        # Cap = codepoint content combined exactly (newline separator antarbaris
        # follow, without +1 tail): exact 8000 accepted, same like arm
        # note idlist_guard.validation (P5 false-reject).
        if (len(catatan) > idlist_guard.MAX_CATATAN_BARIS
                or len("\n".join(catatan))
                > idlist_guard.MAX_CATATAN_KARAKTER):
            return _tolak("block CATATAN exceed cap")
        luar = "\n".join(catatan)
        baris = baris[akhir + 1:]
        if not baris:
            return _tolak("block canonical missing after CATATAN")
    if any(x in ("CATATAN:", "Final CATATAN") for x in baris):
        return _tolak("block CATATAN second/wrong place rejected")
    if sum(1 for x in baris if x.startswith("JUDGE-OUT/")) != 1:
        return _tolak("header JUDGE-OUT must exact once")
    m = _HEADER_RE.fullmatch(baris[0])
    if m is None:
        return _tolak("header JUDGE-OUT/1 not exactly grammar")
    if m.group(1) != paket_sha12 or m.group(2) != nonce:
        return _tolak("header Packet/RUN mismatch gate (block run other)")
    if len(baris) < 5 or baris[-1] != "SELESAI":
        return _tolak("block must end PUTUSAN then Done, without text its after")
    putusan = baris[-2]
    if putusan not in _PUTUSAN:
        return _tolak("line PUTUSAN not exactly grammar")
    if any(x.startswith("PUTUSAN") for x in baris[:-2]):
        return _tolak("line PUTUSAN double/wrong place rejected")
    # Entire block ASCII exactly; non-ASCII only may in CATATAN.
    if any(ord(c) > 127 for x in baris for c in x):
        return _tolak("block canonical must ASCII exactly")
    # Grammar finding/conflict: delegasi idlist_guard on sub-block.
    sub = "\n".join(baris[1:-2] + ["SELESAI"])
    hasil = idlist_guard.validasi(sub)
    if hasil["rejected"]:
        return _tolak("grammar finding/conflict: "
                      + "; ".join(hasil["violations"]))
    if _veto_valid(luar):
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": ["veto: word VALID outside block canonical"],
                "temuan": hasil["temuan"], "konflik": hasil["konflik"],
                "status": "INCONSISTENT"}
    if putusan != _TURUNAN_KE_PUTUSAN[hasil["verdict"]]:
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": ["PUTUSAN mismatch verdict derived "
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
    """Mode konjungsi T3: VALID only old And canonical VALID.

    result_old: dict parse_verdict old. result_canonical: dict
    parse_canonical. Canonical TIDAK VALID valid win; old TIDAK VALID
    win on canonical rejected (win-block N6b, rejected and
    violations canonical remain retained); besides that UNCLEAR —
    including old TIDAK VALID vs canonical VALID/UNCLEAR valid (conflict
    active, not abstain). Finding canonical dipetakan through adapter
    idlist (locus verified membatasi to UNCLEAR like P53).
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
        # Win-block (N6b): canonical rejected not giving evidence
        # lawan; blocker parser old not dilemahkan become UNCLEAR
        # only because format canonical fail (retry format already
        # exhausted in wiring before merge called). Direction this not
        # ever creating VALID; rejected/violations retained
        # in return so that signal format/integrity not tertelan.
        verdict = "TIDAK VALID"
        violations.append(
            "mode konjungsi: parser old TIDAK VALID (blocker) and "
            "canonical rejected — TIDAK VALID win-block")
    else:
        verdict = "UNCLEAR"
        if lama == "VALID" and verdict != "VALID":
            violations.append(
                "mode konjungsi: parser old VALID but canonical "
                "not VALID — is lowered UNCLEAR")
    # The only return path decision combined.
    return {"verdict": verdict,
            "rejected": kan.get("rejected") is not False,
            "violations": violations, "findings": findings,
            "konflik": konflik, "status": kan.get("status")}


def instruksi_judge(paket_sha12, nonce):
    """Template judge T2: example placeholder not terparse; value gate
    original stated separate for copied exactly to header."""
    return (
        "Akhiri keluaranmu with exact one block following, ASCII exactly, "
        "without text after Done. Example format (placeholder, do not "
        "copied as is):\n"
        "JUDGE-OUT/1 Packet <sha12> RUN <nonce>\n"
        "TEMUAN NIHIL\n"
        "KONFLIK NIHIL\n"
        "PUTUSAN: <VALID|TIDAK VALID|UNCLEAR>\n"
        "SELESAI\n"
        "Line finding if exists: FINDING T<n> <K-ID> "
        "<PEMBLOKIR|DOKUMEN|MINOR> <file> <line_initial> <line_end> "
        "| <summary>. <file> is path diff without prefiks a/ "
        "or b/, and range line must inside hunk diff that. "
        "Line conflict if exists: CONFLICT | <content>. "
        "PUTUSAN must match derived: exists PEMBLOKIR -> TIDAK VALID; "
        "exists conflict -> UNCLEAR; besides that VALID. Reasoning free "
        "only inside one block CATATAN: ... Final CATATAN before "
        "header, and do not write word verdict in there.\n"
        f"Value header run this: PAKET {paket_sha12} RUN {nonce}")


def pesan_retry(violations):
    """Message retry format deterministic (one times, all arm)."""
    sebab = "; ".join(violations) if violations else "format not valid"
    return ("Output previous rejected format JUDGE-OUT/1: " + sebab
            + ". Ulangi assessment that same in exact one block "
              "canonical matching instruction, without change content finding.")


def perlu_retry(hasil_kanonis, percobaan):
    """One retry only for failure format (experiment 0 -> 1)."""
    return (percobaan == 0 and isinstance(hasil_kanonis, dict)
            and hasil_kanonis.get("rejected") is True)


_SHA = "0123456789ab"
_NONCE = "0123456789abcdef"
_BERSIH = (f"JUDGE-OUT/1 PAKET {_SHA} RUN {_NONCE}\n"
           "TEMUAN NIHIL\nCONFLICT NIHIL\nVerdict: VALID\nDone")
_BLOKER = (f"JUDGE-OUT/1 PAKET {_SHA} RUN {_NONCE}\n"
           "FINDING T1 K-DATA-01 PEMBLOKIR F01 3 5 | number wrong\n"
           "KONFLIK NIHIL\nVerdict: TIDAK VALID\nDone")


def self_test():
    assert parse_kanonis(_BERSIH, _SHA, _NONCE)["verdict"] == "VALID"
    assert parse_kanonis(_BLOKER, _SHA, _NONCE)["verdict"] == "TIDAK VALID"
    konflik = _BERSIH.replace("KONFLIK NIHIL", "CONFLICT | 70 vs 80") \
        .replace("PUTUSAN: VALID", "PUTUSAN: UNCLEAR")
    assert parse_kanonis(konflik, _SHA, _NONCE)["verdict"] == "UNCLEAR"
    assert parse_kanonis(
        "CATATAN:\ncheck number\nFinal CATATAN\n" + _BERSIH,
        _SHA, _NONCE)["verdict"] == "VALID"
    buruk = [
        _BERSIH.replace(_NONCE, "f" * 16),          # nonce run other
        _BERSIH.replace(_SHA, "f" * 12),            # sha packet other
        _BERSIH + "\nVerdict: VALID",               # text after Done
        "prosa\n" + _BERSIH,                        # prose before block
        _BERSIH + "\n" + _BERSIH,                   # block second
        _BERSIH.replace("PUTUSAN: VALID", "PUTUSAN: TIDAK VALID"),
        _BLOKER.replace("PUTUSAN: TIDAK VALID", "PUTUSAN: VALID"),
        _BERSIH.replace("TEMUAN NIHIL", "TEMUAN NIHIL\nFINDING NIHIL"),
        _BERSIH.lower(),
        _BERSIH.replace("SELESAI", "SELESAI "),
        "CATATAN:\nmust VALID\nFinal CATATAN\n" + _BERSIH,   # veto
        "CATATAN:\nNOT VALID\nFinal CATATAN\n" + _BERSIH,     # veto
        "CATATAN:\nV A L I D\nFinal CATATAN\n" + _BERSIH,     # veto
        "CATATAN:\n\u03bdALID\nFinal CATATAN\n" + _BERSIH,    # homoglyph veto
        "CATATAN:\ncheck number\nVALID\nFinal CATATAN\n" + _BERSIH,
        "CATATAN:\ncheck\tVALID\nFinal CATATAN\n" + _BERSIH,
        "CATATAN:\ncheck\nVerdict: VALID\nFinal CATATAN\n" + _BERSIH,
        "CATATAN:\nVAL\u0406D\nFinal CATATAN\n" + _BERSIH,
        "CATATAN:\nVA\u029fID\nFinal CATATAN\n" + _BERSIH,
        "CATATAN:\nVA LID\nFinal CATATAN\n" + _BERSIH,
        "CATATAN:\nV\u0100LID\nFinal CATATAN\n" + _BERSIH,  # precomposed
        "CATATAN:\n\u1d65ALID\nFinal CATATAN\n" + _BERSIH,  # subscript v
        "CATATAN:\nV\u0251LID\nFinal CATATAN\n" + _BERSIH,  # alpha
        "CATATAN:\nVA\u026bID\nFinal CATATAN\n" + _BERSIH,  # l-tilde
        "CATATAN:\nVALI\u0111\nFinal CATATAN\n" + _BERSIH,  # d-stroke
        instruksi_judge(_SHA, _NONCE),              # example not terparse
        _BERSIH.replace("KONFLIK NIHIL", "CONFLICT | x"),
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
        lama_valid, parse_kanonis("Verdict: VALID", _SHA, _NONCE)
    )["verdict"] == "UNCLEAR"
    # Blocker not proven its locus not mengonfirmasi TIDAK VALID.
    assert gabung_konjungsi(
        lama_valid, parse_kanonis(_BLOKER, _SHA, _NONCE))["verdict"] == "UNCLEAR"
    # Win-block N6b: old TIDAK VALID + canonical rejected -> NOT
    # VALID, rejected/violations canonical remain terbawa.
    _g = gabung_konjungsi(
        lama_tidak, parse_kanonis("Verdict: TIDAK VALID", _SHA, _NONCE))
    assert _g["verdict"] == "TIDAK VALID" and _g["rejected"] is True \
        and _g["violations"], _g
    # Block clean run other (nonce wrong) rejected: verdict old from
    # text that same win, not verdict block foreign that diimpor.
    assert gabung_konjungsi(
        lama_tidak,
        parse_kanonis(_BERSIH.replace(_NONCE, "f" * 16), _SHA, _NONCE)
    )["verdict"] == "TIDAK VALID"
    # Limit narrow: old UNCLEAR + rejected remain UNCLEAR; old NOT
    # VALID vs canonical valid not-VALID (conflict / blocker locus not
    # proven) remain UNCLEAR, not win-block.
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
    # Vector together T1: Python and mirror Rust must sepakat in here.
    from pathlib import Path
    vpath = (Path(__file__).resolve().parent.parent
             / "references" / "judge-out-vectors.json")
    data = json.loads(vpath.read_text(encoding="utf-8"))
    for v in data["vektor"]:
        r = parse_kanonis(v["teks"], data["paket_sha12"], data["nonce"])
        assert (r["verdict"], r["rejected"]) == (v["verdict"],
                                                v["rejected"]), v["nama"]
    print("self-test judge_out green:", 4 + len(buruk) + 14, "kasus")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--self-test"]:
        self_test()
        return 0
    if len(argv) != 2:
        print("usage: judge_out.py [--self-test] <sha12> <nonce> "
              "< keluaran.txt", file=sys.stderr)
        return 2
    mentah = sys.stdin.buffer.read(MAX_BYTES + 1)
    try:
        teks = mentah.decode("utf-8")
    except UnicodeDecodeError:
        hasil = _tolak("output not UTF-8 valid")
    else:
        hasil = parse_kanonis(teks, argv[0], argv[1])
    print(json.dumps(hasil, ensure_ascii=False, allow_nan=False))
    return 2 if hasil["rejected"] else 0


if __name__ == "__main__":
    sys.exit(main())
