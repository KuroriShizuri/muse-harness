#!/usr/bin/env python3
"""Guard whole-output text canonical list-ID (without JSON).

Contract integrasi: guard receive ENTIRE output judge as is.
No ekstraksi line finding from prose, no fence, no
JSON. Format exactly, one line per finding/conflict:

    FINDING T1 K-DATA-01 PEMBLOKIR F01 3 5 | summary brief
    CONFLICT | source A vs source B
    Done

Without finding/conflict, its line exactly ``TEMUAN NIHIL`` / ``KONFLIK NIHIL``.
Penyimpangan any -> UNCLEAR+rejected (fail-closed). Verdict
is lowered from finding: PEMBLOKIR -> TIDAK VALID; conflict without
blocker -> TIDAK DAPAT DIPUTUSKAN; besides that VALID.

Rekonsiliasi chaos/fuzz/enum: channel text canonical this is lapis
penolak format in hilir sufiks list-ID; it NOT replace
parse_verdict.py (belonging path chaos/fuzz) and not mengekstrak
potongan from output free. If channel verdict old remain present, it
must format strict ``T<n> K-XXX-NN SEVERITY`` per line and pair
ID+severity identical with channel main; besides that UNCLEAR+rejected.
Enum 18 ID in here is copy references/rubric_v1.2.yaml and
self-test emphasizing its second identical (pengganti structural regex
enum-guard, that not in-merge).

CLI: read ENTIRE stdin (cap 256KiB+1), write JSON verdict to stdout;
exit 0 if format accepted, 2 if rejected (fail-closed).
--self-test run inspection internal.

K1-3: CLI No longer mengeluarkan verdict validation() raw —
output CLI always through adapter to_contract_live() (P53), become
finding berlokus fictitious without data gate limited UNCLEAR, not
VALID/TIDAK VALID final. Data gate given through
--data-gate <berkas.json> contains {"file_diff": [...],
"range_hunk": {"berkas": [[awal, akhir], ...]}}; file gate
broken/missing/not regular -> UNCLEAR+rejected exit 2. Gate
read O_NOFOLLOW+fstat and in-parse JSON strict
(safe_io.parse_json_strict: key duplicate rejected). Without
--data-gate, only output without finding that can VALID.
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

# Number ASCII without zero depan, max 7 digit (<= 9.999.999 < 10^7).
_ANGKA = r"(?:0|[1-9][0-9]{0,6})"
# File: max 200. Prefix alnum, or dotfile/dotdir "."+alnum
# (.github/workflows/ci.yml, .gitignore — locus PR real AACR-p046).
# "."/".."/"./"/"../"/"...": point must followed alnum, become traversal
# impossible in regex; segment interior ""/"."/".." remain rejected check
# segment in validation()/to_contract_live() (e.g.. .github/../x).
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
    # P54: category Cf (format not visible, e.g.. U+2061), Co
    # (private use), Cn (not terassign), Cs
    # (surrogate) rejected through unicodedata, not list character
    # that always lagging one. List explicit below remain
    # for space Unicode and control that its category not Cf.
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
    """Validation ENTIRE output text canonical.

    -> dict verdict/rejected/violations/finding/conflict.

    P55: izinkan_note=True (arm benchmark separate, NOT default)
    allow one block reasoning in head exactly shaped
    ``CATATAN:`` ... ``Final CATATAN`` (max 64 line/8000 character)
    that ignored validator; block canonical its after remain must
    exactly. Default False mempertahankan format old byte-per-byte
    so that measurement old not change silent-silent.
    """
    def tolak(pesan):
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": [pesan], "temuan": [], "konflik": []}

    if not isinstance(teks, str) or not teks.strip():
        return tolak("output empty/not text")
    if len(teks.encode("utf-8", "surrogatepass")) > MAX_BYTES:
        return tolak("output exceed 256KiB")
    if izinkan_catatan is True and teks.startswith("CATATAN:\n"):
        # Content note ignored validator (including line empty and
        # character format in its in); that limited only cap
        # size. Block canonical its after remain is validated full.
        penanda = "\nFinal CATATAN\n"
        pos = teks.find(penanda, len("CATATAN:\n"))
        if pos < 0:
            return tolak("block CATATAN without Final CATATAN")
        catatan = teks[len("CATATAN:\n"):pos]
        if (catatan.count("\n") + 1 > MAX_CATATAN_BARIS
                or len(catatan) > MAX_CATATAN_KARAKTER):
            return tolak("block CATATAN exceed cap")
        teks = teks[pos + len(penanda):]
        if not teks.strip():
            return tolak("block canonical missing after CATATAN")
    if "\r" in teks or _teks_buruk(teks.replace("\n", "")):
        return tolak("character control/bidi/zero-width/NBSP/CR rejected")
    isi = teks.strip("\n")
    if isi != teks.strip() or "\n\n" in isi:
        return tolak("space edge/line empty rejected")
    baris = isi.split("\n")
    if len(baris) < 3 or baris[-1] != "SELESAI":
        return tolak("line last must exactly Done")
    badan = baris[:-1]

    # Pisah block finding then block conflict; sequence overturned rejected.
    temuan, konflik = [], []
    fase = "temuan"
    for ln in badan:
        if ln == "TEMUAN NIHIL":
            if fase != "temuan" or temuan:
                return tolak("TEMUAN NIHIL not at tempatnya")
            fase = "konflik"
            continue
        if ln == "KONFLIK NIHIL":
            if konflik or fase == "selesai" or (fase == "temuan" and not temuan):
                return tolak("KONFLIK NIHIL not at tempatnya")
            fase = "selesai"
            continue
        m = _TEMUAN_RE.fullmatch(ln)
        if m is not None:
            if fase != "temuan":
                return tolak("line FINDING after block conflict")
            nomor, krit, sev, berkas, awal, akhir, ringkasan = m.groups()
            if int(nomor) != len(temuan) + 1:
                return tolak("number T not sequentially from T1")
            if krit not in KRITERIA_KANONIK:
                return tolak("criterion_id outside enum 18")
            if (berkas.startswith(("/", "\\")) or "//" in berkas
                    or any(seg in ("", ".", "..")
                           for seg in berkas.split("/"))
                    or berkas.endswith("/")):
                # File end point (a., a/b.) valid per grammar EBNF:
                # its segment not "." (P5 false-reject); segment "."/
                # ".." remain rejected check segment above.
                return tolak("file not valid")
            a, b = int(awal), int(akhir)
            if not (1 <= a <= b <= 10_000_000):
                return tolak("locus line not valid/overturned")
            if not _ringkasan_sah(ringkasan):
                return tolak("summary not valid")
            temuan.append({"id": f"T{nomor}", "kriteria_id": krit,
                           "severity": sev, "berkas": berkas,
                           "baris_awal": a, "baris_akhir": b,
                           "ringkasan": ringkasan})
            if len(temuan) > MAX_TEMUAN:
                return tolak("finding exceed 64")
            continue
        m = _KONFLIK_RE.fullmatch(ln)
        if m is not None:
            if fase == "selesai":
                return tolak("line CONFLICT after KONFLIK NIHIL")
            if fase == "temuan":
                if not temuan:
                    return tolak("block finding missing before conflict")
                fase = "konflik"
            if not _ringkasan_sah(m.group(1)):
                return tolak("content conflict not valid")
            konflik.append(m.group(1))
            if len(konflik) > MAX_KONFLIK:
                return tolak("conflict exceed 16")
            continue
        return tolak("line outside format canonical (prose/fence/JSON rejected)")

    if fase == "temuan":
        return tolak("block conflict missing")
    if fase == "konflik" and not konflik:
        return tolak("block conflict empty without KONFLIK NIHIL")
    # P54: summary enter key — two blocker different because in
    # locus that same not duplicate (I6 false-block); duplicate
    # exactly including summary remain rejected.
    kunci = [(t["kriteria_id"], t["severity"], t["berkas"],
              t["baris_awal"], t["baris_akhir"], t["ringkasan"])
             for t in temuan]
    if len(set(kunci)) != len(kunci):
        return tolak("finding duplicate exactly")
    if len(set(konflik)) != len(konflik):
        return tolak("conflict duplicate exactly")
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
    """Whole-output main + rekonsiliasi channel verdict old (chaos).

    Channel old optional only may menguatkan in format strict
    ``T<n> K-XXX-NN SEVERITY`` sequentially without content other; format
    free any rejected fail-closed, not diekstrak partial.
    """
    r = validasi(keluaran_utama, izinkan_catatan=izinkan_catatan)
    if r["rejected"] or keluaran_lama is None:
        return r

    def tolak(pesan):
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": [pesan], "temuan": [], "konflik": []}

    if not isinstance(keluaran_lama, str):
        return tolak("channel old not string")
    if len(keluaran_lama.encode("utf-8", "surrogatepass")) > MAX_BYTES:
        return tolak("channel old exceed 256KiB")
    if "\r" in keluaran_lama or _teks_buruk(keluaran_lama.replace("\n", "")):
        return tolak("channel old load character terlarang")
    if keluaran_lama == "":
        return r  # only None/"" mean channel old not present
    pasangan = []
    for i, ln in enumerate(keluaran_lama.strip("\n").split("\n")):
        m = _LEGACY_RE.fullmatch(ln)
        if m is None or int(m.group(1)) != i + 1:
            return tolak("channel old not format canonical strict")
        if m.group(2) not in KRITERIA_KANONIK:
            return tolak("channel old criterion outside enum 18")
        pasangan.append((m.group(2), m.group(3)))
    utama = [(t["kriteria_id"], t["severity"]) for t in r["temuan"]]
    if pasangan != utama:
        return tolak("channel old and main not sepakat ID+severity")
    return r



# --- P52/P53: adapter single to contract live run_judge ---
_SEVERITY_KE_LIVE = {"PEMBLOKIR": "pemblokir", "DOKUMEN": "dokumen",
                     "MINOR": "minor"}
_VERDICT_KE_LIVE = {"VALID": "VALID", "TIDAK VALID": "TIDAK VALID",
                    "TIDAK DAPAT DIPUTUSKAN": "UNCLEAR",
                    "UNCLEAR": "UNCLEAR"}


def ke_kontrak_live(hasil, berkas_diff=None, rentang_hunk=None):
    """The only path idlist -> agregator live (P52).

    result: dict from validation()/merge_channel(). Mapping:
    PEMBLOKIR/DOKUMEN/MINOR -> blocker/document/minor;
    TIDAK DAPAT DIPUTUSKAN -> UNCLEAR (conflict membatasi verdict to
    UNCLEAR also in N=1); rejected diteruskan as is.

    P53 atribusi verified: each finding must its locus proven
    toward data gate — file including file_diff (list file
    diff from gate) and [line_initial, line_end] beririsan with
    wrong one range_hunk[file] (range line change side
    base/head from derivasi gate; range berujung above cap
    grammar 9.999.999 is data gate broken and not
    prove any).
    Finding that not proven (including if data gate not
    given at all) marked unverified and verdict limited
    to UNCLEAR: format strict not atribusi verified (I4/I5),
    and blocker in file fictitious must not mengonfirmasi
    TIDAK VALID or minor fictitious pass VALID.
    Output always pass contract enum run_judge._validation_run.
    """
    if not isinstance(hasil, dict) or hasil.get("rejected") is not False:
        violations = []
        if isinstance(hasil, dict) \
                and isinstance(hasil.get("violations"), list):
            violations = [v for v in hasil["violations"]
                          if isinstance(v, str)]
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": violations or ["result idlist not valid"],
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
                "violations": ["result idlist broken/inkonsisten"],
                "findings": [], "konflik": []}
    # Verdict must exactly derived finding/conflict like validation().
    turunan = ("TIDAK VALID" if any(
        t["severity"] == "PEMBLOKIR" for t in temuan)
        else "TIDAK DAPAT DIPUTUSKAN" if konflik else "VALID")
    if hasil["verdict"] != turunan:
        return {"verdict": "UNCLEAR", "rejected": True,
                "violations": ["verdict idlist mismatch derived "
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
                    # Cap sanity range gate (P11 C1): end above
                    # cap grammar number locus = data gate broken,
                    # range that not prove any.
                    and 1 <= r[0] <= r[1] <= 9_999_999
                    and r[0] <= t["baris_akhir"]
                    and t["baris_awal"] <= r[1]
                    for r in rentang_hunk[t["berkas"]]))
        if not terbukti:
            f["unverified"] = True
            # Turunkan from blocker: if not, cluster support>=2
            # in n3_decide mengonfirmasi TIDAK VALID and defeat
            # limit UNCLEAR adapter this. Severity original remain recorded.
            f["severity_asli"] = f["severity"]
            f["severity"] = "tidak-diketahui"
            violations.append(
                f"{t['id']} locus {t['berkas']}:{t['baris_awal']}-"
                f"{t['baris_akhir']} not proven in diff/hunk gate"
                " — unverified, verdict limited UNCLEAR")
        findings.append(f)
    verdict = _VERDICT_KE_LIVE[hasil["verdict"]]
    if konflik and verdict == "VALID":
        verdict = "UNCLEAR"
    # Result inkonsisten (dipalsukan/outside validation): verdict must
    # match with finding proven, if not UNCLEAR — output
    # adapter always pass contract agregator also in N=1.
    ada_pemblokir = any(f["severity"] == "pemblokir" for f in findings)
    if verdict == "VALID" and ada_pemblokir:
        verdict = "UNCLEAR"
        violations.append("verdict VALID carry blocker proven")
    if verdict == "TIDAK VALID" and not ada_pemblokir:
        verdict = "UNCLEAR"
        violations.append("verdict TIDAK VALID without blocker proven")
    if violations:
        verdict = "UNCLEAR"
    return {"verdict": verdict, "rejected": False,
            "violations": violations, "findings": findings,
            "konflik": list(konflik)}


OK = ("FINDING T1 K-DATA-01 PEMBLOKIR F01 3 5 | number wrong\n"
      "KONFLIK NIHIL\nDone")
BERSIH = "TEMUAN NIHIL\nCONFLICT NIHIL\nDone"


def self_test():
    rubrik = (Path(__file__).resolve().parent.parent
              / "references" / "rubric_v1.2.yaml")
    ids = frozenset(re.findall(r"^\s*- id: (K-[A-Z]+-[0-9]{2})\s*$",
                               rubrik.read_text(encoding="utf-8"),
                               flags=re.M))
    assert ids == KRITERIA_KANONIK, (sorted(ids ^ KRITERIA_KANONIK),)
    assert validasi(OK)["verdict"] == "TIDAK VALID"
    assert validasi(BERSIH)["verdict"] == "VALID"
    assert validasi("TEMUAN NIHIL\nCONFLICT | 70 vs 80\nDone")[
        "verdict"] == "TIDAK DAPAT DIPUTUSKAN"
    assert gabung_kanal(OK, "T1 K-DATA-01 PEMBLOKIR")["verdict"] == "TIDAK VALID"
    buruk = [
        "```\n" + OK + "\n```",
        "Following its result:\n" + OK,
        OK + "\nVerdict: VALID",
        '{"temuan":[],"konflik":[]}',
        OK.replace("PEMBLOKIR", "BLOCKER"),
        OK.replace("K-DATA-01", "K-DATA-99"),
        OK.replace("K-DATA-01", "K-DATA"),
        OK.replace("T1", "T2"),
        OK.replace("F01 3 5", "F01 5 3"),
        OK.replace("F01", "../F01"),
        "FINDING T1 K-DATA-01 MINOR F01 3 5 | x\n"
        "FINDING T1 K-DATA-01 PEMBLOKIR F01 3 5 | y\nCONFLICT NIHIL\nDone",
        "Verdict: NOT\u00a0VALID",
        OK.replace("number wrong", "x\u2028FINDING T2 K-SEC-02 PEMBLOKIR"),
        "TEMUAN NIHIL\nCONFLICT | a\u2029b\nDone",
        OK.replace("K-DATA-01", "K-D\u0410TA-01"),
        OK.replace("K-DATA-01", "K-DATA\u200b-01"),
        OK.replace("\nSELESAI", ""),
        OK.replace("KONFLIK NIHIL\n", ""),
        BERSIH.replace("TEMUAN NIHIL", "TEMUAN NIHIL\nFINDING NIHIL"),
        "",
        123,
    ]
    for b in buruk:
        r = validasi(b)
        assert r["rejected"] and r["verdict"] == "UNCLEAR", (str(b)[:80], r)
    assert gabung_kanal(BERSIH, "T1 K-SEC-02 PEMBLOKIR")["rejected"]
    assert gabung_kanal(OK, "Exists PEMBLOKIR.")["rejected"]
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
        "TEMUAN NIHIL\nCONFLICT | 70 vs 80\nDone"))["verdict"] == "UNCLEAR"
    assert ke_kontrak_live(validasi(BERSIH))["verdict"] == "VALID"
    assert ke_kontrak_live(validasi("prosa"))["rejected"]
    # Cap sanity range gate (P11 C1/P16): end > 9.999.999 not
    # prove; limit cap inklusif remain prove.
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
    # Dotfile/dotdir prefix (T5d, union P17 above gate K1d): valid +
    # proven its locus; traversal remain rejected in all form.
    _dot = OK.replace("F01", ".github/workflows/ci.yml")
    assert validasi(_dot)["verdict"] == "TIDAK VALID"
    assert ke_kontrak_live(
        validasi(_dot), berkas_diff={".github/workflows/ci.yml"},
        rentang_hunk={".github/workflows/ci.yml": [(1, 10)]}
        )["verdict"] == "TIDAK VALID"
    assert validasi(OK.replace("F01", ".gitignore"))["verdict"] == \
        "TIDAK VALID"
    assert validasi(OK.replace("F01", "." + "a" * 199))["verdict"] == \
        "TIDAK VALID"  # exact 200
    for _buruk in ("../x", "./x", "..", ".", ".../x", "..x/y",
                   ".github/../x", ".github/./x", ".github//x",
                   "/.github/x", ".github/", ".github/.",
                   "." + "a" * 200):  # 201 > cap
        assert validasi(OK.replace("F01", _buruk))["rejected"], _buruk
    assert validasi(
        "FINDING T1 K-DATA-01 PEMBLOKIR F01 3 5 | because one\n"
        "FINDING T2 K-DATA-01 PEMBLOKIR F01 3 5 | because two\n"
        "KONFLIK NIHIL\nDone")["verdict"] == "TIDAK VALID"
    assert validasi(OK.replace("number wrong", "angka\u2061salah")
                    )["rejected"]
    assert validasi(OK.replace("number wrong", "angka\U000e0041salah")
                    )["rejected"]
    assert validasi("CATATAN:\nthink\nFinal CATATAN\n" + BERSIH,
                    izinkan_catatan=True)["verdict"] == "VALID"
    assert validasi("CATATAN:\nthink\nFinal CATATAN\n" + BERSIH
                    )["rejected"]
    assert validasi("CATATAN:\nberpikir\n" + BERSIH,
                    izinkan_catatan=True)["rejected"]
    # K1-3: CLI must through adapter P53 — locus fictitious without data
    # gate must not exit as VALID/TIDAK VALID final.
    import subprocess
    import tempfile
    def _cli(teks, *args):
        p = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), *args],
            input=teks.encode(), capture_output=True, timeout=60)
        return p.returncode, json.loads(p.stdout)
    _minor = ("FINDING T1 K-CODE-01 MINOR fiktif.py 1 1 | x\n"
              "KONFLIK NIHIL\nDone")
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
        # K1c note low: gate JSON strict + O_NOFOLLOW.
        _gate.write_text(
            '{"file_diff": [], "file_diff": ["fiktif.py"],'
            ' "range_hunk": {"fiktif.py": [[1, 1]]}}',
            encoding="utf-8")
        _rc, _h = _cli(_minor, "--data-gate", str(_gate))
        assert _rc == 2 and _h["verdict"] == "UNCLEAR" \
            and _h["rejected"] is True
        _gate.write_text(
            '{"file_diff": ["fiktif.py"], "range_hunk":'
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
    print("self-test idlist_guard green:", 4 + len(buruk) + 6 + 18 + 6 + 4 + 16,
          "kasus")


def _muat_data_gate(jalur):
    """Load --data-gate JSON fail-closed -> (file_diff,
    range_hunk). ValueError if missing/symlink/not regular/
    exceed cap/not JSON/schema wrong — CLI must not falling
    back to verdict without atribusi because gate broken.
    K1c note low: buka O_NOFOLLOW|O_NONBLOCK + fstat at
    fd that same (lstat->open old have lomba tukar symlink;
    O_NONBLOCK so that FIFO rejected fstat, not menggantung),
    and parse through safe_io.parse_json_strict (key duplicate —
    including escape equivalent — BOM, constant NaN/Infinity,
    integer >19 digit, nesting in rejected, same like
    module other; json.loads old receive key duplicate
    last-wins)."""
    fd = os.open(jalur, os.O_RDONLY | os.O_NOFOLLOW
                 | os.O_NONBLOCK)
    try:
        st = os.fstat(fd)
        if not stat_mod.S_ISREG(st.st_mode) or st.st_nlink > 1:
            raise ValueError("data gate not file regular single")
        if st.st_size > MAX_BYTES:
            raise ValueError("data gate exceed cap 256KiB")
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
        raise ValueError("data gate exceed cap 256KiB")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    # Impor must not write __pycache__ to tree that currently
    # is verified (pattern preflight_agent).
    sys.dont_write_bytecode = True
    try:
        from safe_io import SafeIOError, parse_json_strict
    except ImportError as exc:
        raise ValueError(f"safe_io not terimpor: {exc}") from exc
    try:
        data = parse_json_strict(mentah, MAX_BYTES, "data gate")
    except SafeIOError as exc:
        raise ValueError(str(exc)) from exc
    if not isinstance(data, dict) or \
            set(data) - {"berkas_diff", "rentang_hunk"}:
        raise ValueError("data gate must object "
                         "{berkas_diff, rentang_hunk}")
    berkas_diff = data.get("berkas_diff")
    rentang_hunk = data.get("rentang_hunk")
    if berkas_diff is not None and (
            not isinstance(berkas_diff, list)
            or len(berkas_diff) > 4096
            or any(not isinstance(b, str) or not b
                   or len(b) > 200 or _teks_buruk(b)
                   for b in berkas_diff)):
        raise ValueError("file_diff must list name file")
    if rentang_hunk is not None:
        if not isinstance(rentang_hunk, dict) \
                or len(rentang_hunk) > 4096:
            raise ValueError("range_hunk must object file->range")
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
                    "range_hunk must {berkas: [[awal, akhir]]}")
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
        print("usage: idlist_guard.py [--self-test] "
              "[--data-gate gate.json] < keluaran.txt",
              file=sys.stderr)
        return 2
    berkas_diff = rentang_hunk = None
    if gate_jalur is not None:
        try:
            berkas_diff, rentang_hunk = _muat_data_gate(gate_jalur)
        except (OSError, ValueError, UnicodeDecodeError) as exc:
            hasil = {"verdict": "UNCLEAR", "rejected": True,
                     "violations": [f"data gate not valid: {exc}"],
                     "temuan": [], "findings": [], "konflik": []}
            print(json.dumps(hasil, ensure_ascii=False,
                             allow_nan=False))
            return 2
    mentah = sys.stdin.buffer.read(MAX_BYTES + 1)
    try:
        teks = mentah.decode("utf-8")
    except UnicodeDecodeError:
        mentah_hasil = {"verdict": "UNCLEAR", "rejected": True,
                        "violations": ["output not UTF-8 valid"],
                        "temuan": [], "konflik": []}
    else:
        mentah_hasil = validasi(teks)
    # K1-3: verdict CLI always verdict adapter P53, not
    # validation() raw. finding raw remain disertakan for
    # caller old; findings = form contract live.
    hasil = ke_kontrak_live(mentah_hasil, berkas_diff=berkas_diff,
                            rentang_hunk=rentang_hunk)
    hasil["temuan"] = mentah_hasil.get("temuan", [])
    print(json.dumps(hasil, ensure_ascii=False, allow_nan=False))
    return 2 if hasil["rejected"] else 0


if __name__ == "__main__":
    sys.exit(main())
