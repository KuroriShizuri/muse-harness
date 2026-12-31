#!/usr/bin/env python3
"""Parse text verdict judge become JSON structured + record run to log.

v1.2 — verdict DITURUNKAN harness from count finding blocker, BUKAN
taken from word judge. Judge must not fill verdict; if it
its write, word that recorded as judge_verdict and ignored if
different with verdict derived (warning).

Usage:
  python3 parse_verdict.py verdict.txt --backend kiro-web --model "Opus 5.5" \
      --project JLPT-Skills --version v2.0.1 --packet paket.txt --cost 1.46 \
      --rubric ../references/rubric_v1.2.yaml

Output: JSON to stdout (verdict derived, judge_verdict, findings,
conflicts, cost, warning). Run recorded to runs/runs.jsonl (beside
script this) with sha256 packet + sha256 rubric.

Rule parse (heuristic — if doubt, its result UNCLEAR, do not guessed):
- judge_verdict: word TIDAK VALID / VALID first that TIDAK negated
  in text (what that judge write) — F-2 (v1.4 fix12a): matching
  bounded word (\b) + negation ("not X" not calculated as X;
  "TIDAK VALIDASI" not TIDAK VALID; "VALID" inside "TIDAK VALID"
  not verdict VALID separate). verdict: TIDAK VALID if exists ≥1
  finding blocker; UNCLEAR if judge write TIDAK VALID without one
  also finding blocker (contradiction — rejection judge without finding
  that can ditelusur must reviewed human, not decided machine to
  direction pass); VALID if no blocker and judge write VALID;
  UNCLEAR if no word verdict and no finding.
- Finding: line "T1 — ...", "T2 - ...", or "T1. ..." (space early line
  allowed). Token structured that parsed if exists: [K-XXX-NN] (criterion
  rubric), [EV-01, EV-02] (ID evidence), quote: "..." (quote verbatim).
- Numbering finding must T1..Tn sequential without skip/duplicate.
- If --packet given: each finding must have evidence_ids that
  its all exists in packet; quote (if exists) must substring from packet.
  Finding without evidence_ids or with ID not known = warning hard.
- If --rubric given: hash SHA-256 rubric calculated; if text verdict
  quote hash rubric and mismatch -> verdict DITOLAK (rejected=true).
  F-8 (v1.4 fix12a): SEMUA hash rubric that mentioned considered —
  rejected only if no any hash that match (match
  first win wrong reject verdict that mention hash wrong first
  then hash correct).
- Verdict conflict: line shaped "Name: ...remain/retained/closed..."
  (e.g.. "〜ぬ: remain N2."). Only line patterned that that taken, as is;
  if no, conflicts = [] and not mean conflict not decided —
  judge remain must its decide in text verdict, and human that read.
  F-9 (v1.4 fix12a): line labeled note ordinary ("Note:", "Description:",
  ...) BUKAN conflict meski contain word decision — word first label
  exists in stoplist LABEL_CATATAN.
- Decision conflict TIDAK DAPAT DIPUTUSKAN (F-J13B-5, T-44 v1.4 fix2;
  T-55 v1.4 fix4; T-59 v1.4 fix7): phrase that calculated as decision
  HANYA if (a1) [nomor +] label word (Verdict/Answer/Decision/
  Conclusion/Conflict/Verdict) followed separator ':' / '—' / '–' / '-' —
  text continuation allowed; (a2) number + separator — text continuation
  allowed; (a3) number N./N)/(N) + phrase followed separator + text, or
  phrase in AKHIR line; or (b) phrase that SENDIRI form entire
  line (point final optional). Abbreviation "TDD" accepted HANYA in
  branch labeled (a1) — in (a2), (a3), and (b) only phrase complete:
  line list coded like "3. TDD - not used …" or
  "2) TDD: …" and line "TDD" only BUKAN decision. Label TANPA
  separator and prose numbered ("1. Cannot be decided that ...")
  BUKAN decision — separator WAJIB exists between phrase and text continuation;
  matching per line (space/tab only, not whitespace general)
  so that never cross line. Field
  `conflict_decision` = "TIDAK DAPAT DIPUTUSKAN", besides that None. Field this
  TIDAK change verdict derived (without finding and without word VALID/TIDAK
  VALID, verdict remain UNCLEAR); pengumpul use field this for fill
  verdicts JSON case conflict. Format other outside pattern above remain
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
# F-J12-4: hash rubric dijangkarkan to line that mention "rubric" —
# regex old take sha256 First in text verdict, so that verdict
# that quote hash packet duluan tertolak even though hash its rubric correct.
RUBRIK_HASH_RE = re.compile(r"rubrik[^\n]{0,80}?sha256\s*[:=]?\s*([0-9a-f]{64})",
                            re.IGNORECASE)
# F-J13B-5: decision conflict — phrase TIDAK DAPAT DIPUTUSKAN as
# answer. T-11 (v1.4): phrase Only is calculated as decision if
# (a) diawali label verdict (Verdict:/Answer:/Decision:/Conclusion:/
# Conflict:/Verdict: — may followed numbering "(N)") or numbering
# "(N)"/"N" — text continuation after phrase is allowed; Or (b) phrase that
# Itself form entire line (point final optional). Prose free
# that mention phrase in middle sentence ("Cannot be decided that
# source A wrong, become ...") NOT decision. Rule old (prefiks
# optional + IGNORECASE) wrong read prose that as decision.
# F-V14-2 (EGM v1.4): prefiks numbering limited \d{1,2} — year
# 4 digit ("2024 cannot be decided ...") NOT numbering and
# must not read as decision.
# T-44 (v1.4 fix2, is expanded answer send-repeat): rule DIPERKETAT.
# Label word MUST followed ':' ("Verdict. ..." NOT decision);
# number MUST shaped N. / N) / (N) and followed phrase in Final line,
# or ':' (text continuation is allowed after ':'). Critical: pattern using
# [ \t] NOT \s — \s menelan newline so that "Conflict:\nNot can
# is decided that ..." match in Python but None in Rust (per-line):
# divergence parity that not caught "34/34". Normalization
# bullet/thick like echo (T-19) — But numbering NOT discarded
# (number is label decision in here).
# T-55 (v1.4 fix4): recall T-44 fall — "(2) TIDAK DAPAT DIPUTUSKAN —
# second source…" and "Verdict — TDD" produce None. Separator
# is expanded ':' -> ':' / '—' / '–' / '-' in (a1)/(a2), and (a3) receive
# phrase + separator + text (not only phrase in Final line); phrase
# brief "TDD" accepted in all branch (with word-boundary).
# Separator Remain MUST between phrase and text continuation — "(2) TIDAK DAPAT
# DIPUTUSKAN because …" (without separator) remain None, so pula prose
# "1. Cannot be decided that …".
# T-59 (v1.4 fix7): "TDD" Only in (a1) — in (a2)/(a3)/(b) only phrase
# complete. "TDD" in line list coded ("3. TDD - …", "2) TDD: …")
# or alone ("TDD") not decision: bundle that is judged contains
# code + test, and abbreviation that match without sadar context.
CONFLICT_DECISION_RE = re.compile(
    r"(?m)^[ \t]*(?:"
    # (a1) [number +] label word + separator — text continuation after phrase is allowed.
    #     ONE-SATUNYA branch that receive abbreviation "TDD" (T-59).
    r"(?:(?:\d{1,2}[.)]|\(\d{1,2}\))[ \t]+)?"
    r"(?:PUTUSAN|JAWABAN|KEPUTUSAN|KESIMPULAN|KONFLIK|VERDICT)"
    r"(?:[ \t]*\(\d{1,2}\))?[ \t]*[:—–-][ \t]*(?:TIDAK DAPAT DIPUTUSKAN|TDD)\b"
    # (a2) number + separator + phrase complete — text continuation is allowed.
    r"|\d{1,2}[ \t]*[:—–-][ \t]*TIDAK DAPAT DIPUTUSKAN\b"
    # (a3) number N. / N) / (N) + phrase complete + (separator + text | final line).
    r"|(?:\d{1,2}[.)]|\(\d{1,2}\))[ \t]+TIDAK DAPAT DIPUTUSKAN\b"
    r"(?:[ \t]*[:—–-][ \t]*.+|[ \t]*\.?[ \t]*$)"
    # (b) phrase complete itself as entire line.
    r"|TIDAK DAPAT DIPUTUSKAN[ \t]*\.?[ \t]*$"
    r")",
    re.IGNORECASE)


def _normalisasi_baris_keputusan(ln):
    """T-44 (v1.4 fix2): normalization line for matching decision
    conflict — like echo (T-19): buang one marker bullet/quote in
    early line + delete backtick and **. Numbering NOT discarded (number
    is label decision in here)."""
    s = ln.strip()
    s = re.sub(r"^(?:[-*+>•][ \t]+)", "", s)
    s = s.replace("`", "").replace("**", "")
    return s.strip()


# M-1 (v1.4 fix29, Opus #12): TWO rule skip-mark-read, not one.
# Rule old (F-2R fix22a + M-2 fix23b) using ONE set for "not"
# And word_except ("not"/"NOT") — including point two, koma, and
# keluarga dash. Its consequence negator menyeberangi separator sentence:
# "Not — TIDAK VALID" read negated (judge VALID that wrong) and
# "Not — blocker" read not blocker (severity missing) — repro
# Opus #12. Rule new, per suggestion Opus:
#  - "not": only mark PEMBUNGKUS (quote + parenthesis) + space/tab.
#    Point two/koma/point koma/dash NOT skipped — "not: NOT
#    VALID", "not — TIDAK VALID" now NOT negated.
#  - word_except ("not"/"NOT"): space/tab Only — negator must
#    word that exact before target without separator any.
# M-1 (v1.4 fix30, EGM merge-level fix29): set skip Old fix23
# dipulihkan Only for check word_except in Site VERDICT
# (`_MARK_READ_THROUGH_VERDICT`, copy exactly `_MARK_READ_THROUGH`
# push clone e9ba550 — is verified from disk). fix29 mempersempit
# check word_except become space/tab in ALL site, even though suggestion
# Opus (1) explicit only for `_severity` — in site verdict,
# "NOT" is word first phrase verdict that itself, become
# "NOT — VALID" / "NOT: VALID" / "NOT (VALID)" must remain
# exclude VALID (→ UNCLEAR, fail-closed, like fix23).
# `_severity` Remain using space/tab (resep Opus, fail-closed).
# M-1 (v1.4 fix31, Opus #13 N-1): set skip Old fix23 dipulihkan
# Also for check "not" in Site VERDICT (`skip_not` =
# `_MARK_READ_THROUGH_VERDICT`). Direction safe depend target: target
# TIDAK VALID/blocker → set Narrow (wrapper + space/tab) safe,
# target VALID → set Width (old fix23) safe — if negation wrong
# dilewatkan, rejection is calculated VALID (fail-open). Suggestion (2) Opus #12
# dirumuskan for target TIDAK VALID; fix29 menerapkannya also to
# target VALID so that direction safe overturned. Site other remain default.
_TANDA_BACA_LEWAT_VERDICT = " \t\"'()[]{}:;,\u201c\u201d\u2018\u2019\u2014\u2013-"
_TANDA_BACA_BUKAN = " \t\"'()[]{}“”‘’"
_TANDA_BACA_KECUALI = " \t"


def _hyphen_pengikat(teks, i):
    """True if text[i-1] is hyphen-minus "-" that tie compound
    (fix29b): character exact previous (text[i-2]) is character
    word (letter/digit/underscore). "-" among two character word
    is binder compound ("not-VALID" = one word majemuk), not
    separator sentence — become pemindaian backward MAY its pass.
    "-" that diapit space ("not - TIDAK VALID") or in early text
    NOT binder and remain block. Em-dash U+2014 / en-dash
    U+2013 NOT hyphen-minus and never skipped — M-1 not
    living back (repro vc69 using em-dash)."""
    return i >= 2 and teks[i - 1] == "-" and (teks[i - 2].isalnum() or teks[i - 2] == "_")


def _kata_sebelumnya(teks, posisi, lewati):
    """Word last before position (character in `skip` in end
    discarded); None if no word. Scan backward without menyalin
    prefiks (text verdict can very long — S3.6: 100 thousand finding).
    Rule binder compound (fix29b) valid for all set skip (three):
    hyphen-minus "-" skipped only if tie compound (see
    `_hyphen_binder`); content third set NOT changed."""
    i = posisi
    while i > 0 and (teks[i - 1] in lewati or _hyphen_pengikat(teks, i)):
        i -= 1
    j = i
    while j > 0 and (teks[j - 1].isalnum() or teks[j - 1] == "_"):
        j -= 1
    return teks[j:i] or None


def _frasa_tanpa_negasi(teks, pola, kata_kecuali=(), lewati_kecuali=None, lewati_bukan=None):
    """True if `pattern` (regex) match in `text` with setidaknya one
    match that NOT negated. Two rule skip-mark-read
    (M-1, v1.4 fix29): "not" checked after mark PEMBUNGKUS
    (quote/parenthesis) + space/tab skipped; word_except checked after
    space/tab Only — EXCEPT in site verdict, that using set old
    fix23 for Second check (`skip_not=skip_except=
    _MARK_READ_THROUGH_VERDICT`, M-1 fix30 + fix31): in there "NOT"
    is word first phrase verdict that itself, become "NOT —
    VALID" / "NOT: VALID" / "NOT (VALID)" remain exclude
    VALID and "not — VALID" / "not: VALID" remain negated
    (→ UNCLEAR, fail-closed). Direction safe depend target: target
    TIDAK VALID/blocker → set narrow, target VALID → set width
    (set old fix23). Rule binder
    compound (fix29b): hyphen-minus "-" skipped if tie compound
    (character word exact previous) — "not-VALID" remain negated,
    "NOT-VALID" remain dikecualikan; "-" ber-space / em-dash /
    en-dash remain block. F-2 (v1.4 fix12a): substring plain wrong read
    "NOT Validation" as TIDAK VALID and "not blocker"/
    "not TIDAK VALID" as blocker/verdict. F-2R (v1.4 fix22a):
    "word exact previous" is calculated after mark read skipped —
    "not \"TIDAK VALID\"" also negated. M-2 (v1.4 fix23b):
    keluarga dash (`—`/`–`/`-`) Also skipped — IS CANCELLED fix29 (for target TIDAK VALID/blocker; for target VALID dipulihkan fix31):
    "not — TIDAK VALID" now NOT negated (repro Opus #12).
    Only "not" that diperlakukan as negator in a way default
    (not "not": "not" is section from phrase verdict that
    itself — "TIDAK VALID" — and memperlakukannya as negator
    need kajian more area; variant that reported stress test
    its all using "not"). T-79 (v1.4 fix16, dikoreksi fix29):
    "not" BECOME negator if dilewatkan explicit through
    `word_except` — as negator only used _severity for
    blocker/block, that only read title finding (not phrase
    verdict) — and only if "not" is word that Exact before
    target (space/tab only; "not — blocker" NOT dinegasikan).
    In site verdict, `word_except` that same ("NOT") used as
    PENGECUALI VALID, not negator: "NOT — VALID" / "NOT: VALID"
    remain exclude VALID (→ UNCLEAR)."""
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


# F-9 (v1.4 fix12a): word first label line note ordinary — line
# with label this NOT decision conflict meski pregnant word
# "remain"/"retained"/"closed".
LABEL_CATATAN = {"catatan", "note", "notes", "keterangan", "peringatan", "informasi", "tambahan"}


def _severity(title):
    low = title.lower()
    # F-2 (v1.4 fix12a): limit word + negation — "not blocker" not
    # blocker; "pemblokiran" not "blocker".
    # T-79 (v1.4 fix16): "not" also negator for blocker/block
    # Only (title finding) — "not block release" not blocker.
    # "not" in here NOT touch phrase verdict "TIDAK VALID":
    # _severity only read title finding, and "not" valid only
    # if it word Exact Before blocker/block (space/tab only,
    # M-1 fix29 — More strict from "not" that still may
    # menyeberangi quote/parenthesis; "not — blocker" NOT dinegasikan).
    if _frasa_tanpa_negasi(low, r"\bpemblokir\b", ("TIDAK",)) or _frasa_tanpa_negasi(low, r"\bmemblokir\b", ("TIDAK",)):
        return "pemblokir"
    if _frasa_tanpa_negasi(low, r"\bdokumen\b"):
        return "dokumen"
    if _frasa_tanpa_negasi(low, r"\bminor\b"):
        return "minor"
    return "tidak-diketahui"


def parse_verdict(text, packet_text=None, rubric_hash=None, criteria_ids=None):
    upper = text.upper()
    # F-2 (v1.4 fix12a): limit word + negation. "VALID" inside
    # "TIDAK VALID" not verdict VALID separate (word previous
    # "NOT" its exclude).
    if _frasa_tanpa_negasi(upper, r"\bTIDAK[ \t]+VALID\b"):
        judge_verdict = "TIDAK VALID"
    # M-1 (v1.4 fix30 + fix31, EGM merge-level fix29 + Opus #13 N-1):
    # site verdict using set skip Old fix23 for Second check
    # ("not" and word_except) — "NOT"/"not" that dipisah from
    # "VALID" by separator any remain exclude/menegasi VALID
    # (→ UNCLEAR, fail-closed, like e9ba550). Site severity remain
    # set narrow (default).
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
    # delete duplicate id (use appearance first)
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
        # O-2: judge reject without any finding blocker — contradiction.
        # Do not decided machine to direction pass (VALID); serahkan to human.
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
            warnings.append("judge write TIDAK VALID without any finding blocker — contradiction, check manual")
        else:
            warnings.append("no word VALID/TIDAK VALID that clear — check manual")
    if judge_verdict is not None and judge_verdict != verdict and verdict != "UNCLEAR":
        warnings.append(f"verdict judge ({judge_verdict}) ignored; "
                        f"verdict derived from finding: {verdict}")
    # numbering sequentially T1..Tn
    expected = [f"T{i + 1}" for i in range(len(findings))]
    if [f["id"] for f in findings] != expected:
        warnings.append("numbering finding not sequentially T1..Tn (exists skip/duplicate) — check manual")
    if criteria_ids is not None:
        for f in findings:
            if f["kriteria_id"] and f["kriteria_id"] not in criteria_ids:
                warnings.append(f"{f['id']} merujuk criterion not known: {f['kriteria_id']}")
    if packet_text is not None:
        known_ev = set(BUKTI_RE.findall(packet_text))
        for f in findings:
            if not f["bukti_ids"]:
                # F-J12-3: only warning hard (must reviewed human),
                # not "rejected" — finding remain is calculated to verdict derived
                # (reject precisely permisif: blocker without evidence will missing).
                warnings.append(f"{f['id']} without evidence_ids — warning hard, must reviewed human")
            else:
                bad = [b for b in f["bukti_ids"] if b not in known_ev]
                if bad:
                    warnings.append(f"{f['id']} merujuk evidence not known: {', '.join(bad)}")
            if f["kutipan"] and f["kutipan"] not in packet_text:
                warnings.append(f"{f['id']} quote not found verbatim in packet")
    rubric_hash_match = None
    rejected = False
    if rubric_hash is not None:
        # F-8 (v1.4 fix12a): pertimbangkan ALL hash rubric that
        # is called — match first win wrong reject verdict that
        # mention hash wrong first then hash correct. Rejected only if
        # no any hash that match.
        semua_hash = RUBRIK_HASH_RE.findall(text)
        if semua_hash:
            rubric_hash_match = any(h.lower() == rubric_hash.lower() for h in semua_hash)
            if not rubric_hash_match:
                rejected = True
                warnings.append("hash rubric mismatch — verdict DITOLAK, ulangi with rubric correct")
            else:
                # T-78 (v1.4 fix16): hash mixture — hash that match exists
                # beside hash that mismatch. Verdict NOT change
                # (already correct); only warning, because judge maybe
                # menyalin line hash from packet even though using rubric
                # other. Comparison not-match case-insensitive, same
                # like test match above.
                tak_cocok = [h for h in semua_hash if h.lower() != rubric_hash.lower()]
                if tak_cocok:
                    warnings.append("hash rubric other follow is called and mismatch: "
                                    + tak_cocok[0][:12])

    conflicts = []
    for m in re.finditer(r"(?m)^\s*(.+?):\s*(.*\b(tetap|dipertahankan|ditutup)\b.*)$", text):
        # F-9 (v1.4 fix12a): line labeled note ordinary not conflict.
        label = m.group(1).strip()
        kata_pertama = label.split()[0].lower() if label.split() else ""
        if kata_pertama in LABEL_CATATAN:
            continue
        conflicts.append({"text": m.group(0).strip()[:200]})
    # F-J13B-5: decision conflict as field structured (or None).
    # T-44 (v1.4 fix2): normalization per line first (bullet/thick), then
    # cocokkan — regex using [ \t] (not \s) so that never
    # menelan newline and mismatch cross line (parity with Rust).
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
    """Read rubric YAML (subset yaml_lite) -> (sha256, {id kriteria}).

    R-1 (v1.4 fix14): form rubric is validated IN HERE, not in caller
    — function this also used run_judge.py, become one choke point closing
    second CLI. Message reflection load_rubric Rust (parse_verdict.rs);
    error form is YamlLiteError (subclass ValueError) so that
    is caught path clean main() parse_verdict (exit 1) or
    run_judge (exit 3).
    """
    sys.path.insert(0, str(HERE))
    from yaml_lite import load_file, YamlLiteError
    data = load_file(path)
    if not isinstance(data, dict) or "criteria" not in data:
        raise YamlLiteError("rubric not have 'criteria'")
    criteria = data["criteria"]
    if not isinstance(criteria, list):
        raise YamlLiteError("'criteria' not list")
    ids = set()
    for c in criteria:
        # Parity Rust: id must string (Rust: as_str()) — id number/dict
        # rejected with message that same like entry without id.
        if not isinstance(c, dict) or not isinstance(c.get("id"), str):
            raise YamlLiteError("entry criteria without 'id'")
        ids.add(c["id"])
    h = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return h, ids


def self_test():
    pkt = "Rubric: rubric_v1.2.yaml sha256 " + "a" * 64 + "\n## EVIDENCE\n- EV-01 [test] — golden 7/7\n- EV-02 [number] — consistency 42/0\n"
    v = parse_verdict(
        "Verdict: TIDAK VALID.\nRubric: rubric_v1.2.yaml sha256 " + "a" * 64 + "\n"
        "T1 — [K-TEST-03] [EV-01] Block. X wrong. quote: \"golden 7/7\"\n"
        "T2 — [K-DOC-02] [EV-02] Document. Y less.\n(2) Conflict open\n〜ぬ: remain N2.\n"
        "に決まって: N3 retained, conflict closed.\nEst. Credits Used: 1.45",
        packet_text=pkt, rubric_hash="a" * 64, criteria_ids={"K-TEST-03", "K-DOC-02"})
    assert v["verdict"] == "TIDAK VALID" and v["judge_verdict"] == "TIDAK VALID", v
    assert [f["id"] for f in v["findings"]] == ["T1", "T2"], v
    assert v["findings"][0]["severity"] == "pemblokir", v
    assert v["findings"][0]["kriteria_id"] == "K-TEST-03", v
    assert v["findings"][0]["bukti_ids"] == ["EV-01"], v
    assert v["findings"][0]["kutipan"] == "golden 7/7", v
    assert v["cost"] == 1.45, v
    assert len(v["conflicts"]) == 2, v
    assert "remain N2" in v["conflicts"][0]["text"], v
    assert v["rubric_hash_match"] is True and v["rejected"] is False, v
    assert v["warnings"] == [], v
    assert v["conflict_decision"] is None, v  # F-J13B-5: "(2) Conflict open" not decision
    # VALID + minor only = no warning (finding without evidence remain diwarning if exists packet)
    v2 = parse_verdict("Verdict: VALID, may push.\nT1 — Minor. Typo in README.")
    assert v2["verdict"] == "VALID" and len(v2["findings"]) == 1, v2
    assert v2["warnings"] == [], v2
    # VALID written judge but exists blocker -> verdict derived TIDAK VALID + warning
    v2b = parse_verdict("Verdict: VALID, may push.\nT1 — Block. X wrong.")
    assert v2b["verdict"] == "TIDAK VALID" and v2b["judge_verdict"] == "VALID", v2b
    assert any("diabaikan" in w for w in v2b["warnings"]), v2b
    # O-2: TIDAK VALID written judge without any blocker -> UNCLEAR
    # (contradiction, reviewed human — NOT derived VALID that permisif).
    v2c = parse_verdict("Verdict: TIDAK VALID.\nT1 — Minor. Typo.")
    assert v2c["verdict"] == "UNCLEAR" and v2c["judge_verdict"] == "TIDAK VALID", v2c
    assert any("kontradiksi" in w for w in v2c["warnings"]), v2c
    v2d = parse_verdict("Verdict: TIDAK VALID.")
    assert v2d["verdict"] == "UNCLEAR" and v2d["judge_verdict"] == "TIDAK VALID", v2d
    assert any("kontradiksi" in w for w in v2d["warnings"]), v2d
    # F-J12-5: finding ter-indentasi remain caught (verdict not reverse VALID)
    v_ind = parse_verdict("Verdict: TIDAK VALID.\n  T1 — Block. X wrong.")
    assert [f["id"] for f in v_ind["findings"]] == ["T1"], v_ind
    assert v_ind["verdict"] == "TIDAK VALID", v_ind
    # F-J12-4 (vector jebakan): hash packet is called DULUAN, hash rubric
    # correct belakangan -> hash rubric remain dikenali, verdict not rejected.
    v8 = parse_verdict("Packet that is judged: sha256 " + "9" * 64 + "\n"
                       "Rubric: rubric_v1.2.yaml sha256 " + "a" * 64 + "\nVerdict: VALID.",
                       rubric_hash="a" * 64)
    assert v8["rubric_hash_match"] is True and v8["rejected"] is False, v8
    v3 = parse_verdict("I already read its all.")
    assert v3["verdict"] == "UNCLEAR" and v3["warnings"], v3
    # numbering skip
    v4 = parse_verdict("T1 — Minor. A.\nT3 — Minor. B.")
    assert any("penomoran" in w for w in v4["warnings"]), v4
    # evidence not known + without evidence + quote not found
    v5 = parse_verdict("T1 — [EV-99] Block. X.\nT2 — Document. Y. quote: \"no in packet\"\nT3 — Minor. Z.",
                       packet_text=pkt)
    assert any("EV-99" in w for w in v5["warnings"]), v5
    assert any("T2 without evidence" in w for w in v5["warnings"]), v5
    assert any("quote not found" in w for w in v5["warnings"]), v5
    # criterion not known
    v6 = parse_verdict("T1 — [K-XXX-99] Minor. A.", criteria_ids={"K-TEST-03"})
    assert any("K-XXX-99" in w for w in v6["warnings"]), v6
    # hash rubric mismatch -> rejected
    v7 = parse_verdict("Rubric: rubric_v1.2.yaml sha256 " + "b" * 64 + "\nVerdict: VALID.",
                       rubric_hash="a" * 64)
    assert v7["rubric_hash_match"] is False and v7["rejected"] is True, v7
    assert any("DITOLAK" in w for w in v7["warnings"]), v7
    # F-J13B-5: decision conflict TIDAK DAPAT DIPUTUSKAN in-emit as
    # conflict_decision (not change verdict derived).
    vc1 = parse_verdict("Verdict: TIDAK DAPAT DIPUTUSKAN.\n"
                        "〜ぬ: remain N2 (two source conflict, no evidence level 1-2).")
    assert vc1["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc1
    assert vc1["verdict"] == "UNCLEAR", vc1  # without finding + without word VALID/TIDAK VALID
    # format "(2)" + line itself + "Answer (2):"
    vc1b = parse_verdict("(2) TIDAK DAPAT DIPUTUSKAN")
    assert vc1b["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc1b
    vc1c = parse_verdict("Answer (2): TIDAK DAPAT DIPUTUSKAN")
    assert vc1c["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc1c
    # conflict decided + blocker contradictory -> conflict_decision remain
    # in-emit, verdict derived TIDAK VALID (blocker win).
    vc2 = parse_verdict("Verdict: TIDAK DAPAT DIPUTUSKAN.\n"
                        "T1 — [K-CONF-01] Block. Level wrong.")
    assert vc2["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc2
    assert vc2["verdict"] == "TIDAK VALID", vc2
    # conflict without decision -> None (pengumpul manual, like previous)
    vc3 = parse_verdict("Verdict: TIDAK VALID.\n〜ぬ: remain N2.\nT1 — [K-DOC-01] Document. X.")
    assert vc3["conflict_decision"] is None, vc3
    # no false positive: phrase in prose free not decision
    vc4 = parse_verdict("Verdict: VALID.\nCase this clear and TIDAK DAPAT DIPUTUSKAN not its answer.")
    assert vc4["conflict_decision"] is None, vc4
    # T-11 (v1.4): breaker Opus — prose "Cannot be decided that
    # source A wrong, become ..." NOT decision conflict.
    vc5 = parse_verdict("Cannot be decided that source A wrong, become I lanjutkan to finding next.")
    assert vc5["conflict_decision"] is None, vc5
    # T-11: phrase as ENTIRE line (without label) remain decision.
    vc6 = parse_verdict("Cannot be decided.")
    assert vc6["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc6
    vc6b = parse_verdict("  TIDAK DAPAT DIPUTUSKAN  ")
    assert vc6b["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc6b
    # T-11: label + reason continuation remain decision (not prose free).
    vc7 = parse_verdict("Verdict: TIDAK DAPAT DIPUTUSKAN because second source conflict and no evidence level 1-2.")
    assert vc7["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc7
    # F-V14-2 (EGM v1.4): year 4 digit NOT numbering — "2024 not
    # can is decided ..." without line Verdict any -> None.
    vc8 = parse_verdict("〜ぬ: remain N2 (two source conflict).\n"
                        "2024 cannot be decided because data change.")
    assert vc8["conflict_decision"] is None, vc8
    # F-V14-2: numbering 2 digit remain decision; numbering 3 digit
    # not (limit \d{1,2}).
    vc8b = parse_verdict("(12) TIDAK DAPAT DIPUTUSKAN")
    assert vc8b["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc8b
    vc8c = parse_verdict("123. TIDAK DAPAT DIPUTUSKAN")
    assert vc8c["conflict_decision"] is None, vc8c
    # T-44 (v1.4 fix2): prose BERNOMOR not decision — "1. Cannot
    # is decided that ..." must None (first match through prefiks number).
    vc9 = parse_verdict("1. Cannot be decided that source A wrong, become I lanjutkan to finding next.")
    assert vc9["conflict_decision"] is None, vc9
    # T-44: bullet + thick normalized like echo (T-19) — "- **Verdict:**"
    # must match (first None).
    vc10 = parse_verdict("- **Verdict:** TIDAK DAPAT DIPUTUSKAN")
    assert vc10["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc10
    # T-44: label Without ':' not decision.
    vc11 = parse_verdict("Verdict. TIDAK DAPAT DIPUTUSKAN")
    assert vc11["conflict_decision"] is None, vc11
    # T-44: number + ':' with text continuation remain decision.
    vc12 = parse_verdict("2: TIDAK DAPAT DIPUTUSKAN because second source conflict.")
    assert vc12["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc12
    # T-44 (send-repeat): CROSS BARIS not decision — label in line 1,
    # phrase in line 2. Regex [ \t] not menelan newline (parity Rust).
    vc13 = parse_verdict("Conflict:\nNot can is decided that source A wrong, become I lanjutkan.")
    assert vc13["conflict_decision"] is None, vc13
    # T-44 (send-repeat): label without separator + text continuation not decision.
    vc14 = parse_verdict("Conflict cannot be decided from packet, but change violating K-DATA-02")
    assert vc14["conflict_decision"] is None, vc14
    # T-55 (v1.4 fix4): recall T-44 fall — number + phrase + separator
    # + text, and label + separator + "TDD", must match; phrase + text
    # Without separator remain None (pengunci limit).
    vc15 = parse_verdict("(2) TIDAK DAPAT DIPUTUSKAN — second source conflict.")
    assert vc15["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc15
    vc16 = parse_verdict("(2) TIDAK DAPAT DIPUTUSKAN: because second source conflict.")
    assert vc16["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc16
    vc17 = parse_verdict("Verdict — TDD")
    assert vc17["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc17
    vc18 = parse_verdict("(2) TIDAK DAPAT DIPUTUSKAN because second source conflict.")
    assert vc18["conflict_decision"] is None, vc18
    vc19 = parse_verdict("Verdict — TIDAK DAPAT DIPUTUSKAN because second source conflict.")
    assert vc19["conflict_decision"] == "TIDAK DAPAT DIPUTUSKAN", vc19
    # T-59 (v1.4 fix7): "TDD" Only in (a1) — line "TDD" only, and
    # line list coded "3. TDD - …" / "2) TDD: …", NOT decision.
    # (vc20 change from fix4: first "TDD" only = decision.)
    vc20 = parse_verdict("TDD")
    assert vc20["conflict_decision"] is None, vc20
    vc21 = parse_verdict("3. TDD - not used in module this")
    assert vc21["conflict_decision"] is None, vc21
    vc22 = parse_verdict("2) TDD: test written after code")
    assert vc22["conflict_decision"] is None, vc22
    # F-2 (v1.4 fix12a): limit word + negation at verdict/severity.
    # S3.1: "NOT Validation" not verdict.
    vc23 = parse_verdict("Verdict: NOT Validation.")
    assert vc23["judge_verdict"] is None and vc23["verdict"] == "UNCLEAR", vc23
    # S3.2: "not blocker" -> severity document (title "Document: ..."), verdict VALID.
    vc24 = parse_verdict("Verdict: VALID.\nT1 — Document: this not blocker, only note.")
    assert vc24["verdict"] == "VALID" and vc24["findings"][0]["severity"] == "dokumen", vc24
    # S3.4: "not TIDAK VALID" not verdict.
    vc25 = parse_verdict("Verdict: not TIDAK VALID.")
    assert vc25["judge_verdict"] is None and vc25["verdict"] == "UNCLEAR", vc25
    # "not VALID" not verdict.
    vc26 = parse_verdict("Verdict: not VALID.")
    assert vc26["judge_verdict"] is None and vc26["verdict"] == "UNCLEAR", vc26
    # Negation + verdict original: verdict original remain is calculated.
    vc27 = parse_verdict("Verdict: VALID. Note: this not TIDAK VALID.")
    assert vc27["judge_verdict"] == "VALID" and vc27["verdict"] == "VALID", vc27
    # F-2R (v1.4 fix22a, regression partial F-2 — stress test #2 S3.4):
    # "not" that separate one mark read from phrase target remain
    # negator — form ber-mark-read must VALID, not TIDAK VALID.
    # vc54 = sentence that exactly the same with reproduksi S3.4.
    vc54 = parse_verdict('According to I this not "TIDAK VALID", but rather VALID. No finding.')
    assert vc54["judge_verdict"] == "VALID" and vc54["verdict"] == "VALID", vc54
    vc55 = parse_verdict("Verdict: not 'TIDAK VALID', but rather VALID.")
    assert vc55["judge_verdict"] == "VALID" and vc55["verdict"] == "VALID", vc55
    vc56 = parse_verdict("Verdict: not (TIDAK VALID), but rather VALID.")
    assert vc56["judge_verdict"] == "VALID" and vc56["verdict"] == "VALID", vc56
    # M-1 (v1.4 fix29): point two NOT wrapper — "not: NOT
    # VALID" no longer negated (first VALID/VALID, now TIDAK VALID
    # without blocker -> UNCLEAR).
    vc57 = parse_verdict("Verdict: not: TIDAK VALID, but rather VALID.")
    assert vc57["judge_verdict"] == "TIDAK VALID" and vc57["verdict"] == "UNCLEAR", vc57
    # Quote tipografis (sejenis quote ASCII) also skipped.
    vc58 = parse_verdict("Verdict: not \u201cTIDAK VALID\u201d, but rather VALID.")
    assert vc58["judge_verdict"] == "VALID" and vc58["verdict"] == "VALID", vc58
    vc59 = parse_verdict("Verdict: not \u2018NOT VALID\u2019, but rather VALID.")
    assert vc59["judge_verdict"] == "VALID" and vc59["verdict"] == "VALID", vc59
    # Control negative: quote Without "not" not negation — verdict
    # TIDAK VALID remain stand (without finding -> UNCLEAR).
    vc60 = parse_verdict('Verdict: "TIDAK VALID".')
    assert vc60["judge_verdict"] == "TIDAK VALID" and vc60["verdict"] == "UNCLEAR", vc60
    # Control negative: point NOT skipped — "not." closing sentence,
    # negator not menyeberangi limit sentence.
    vc61 = parse_verdict("Verdict: not. TIDAK VALID.")
    assert vc61["judge_verdict"] == "TIDAK VALID" and vc61["verdict"] == "UNCLEAR", vc61
    # M-2 (v1.4 fix23b, EGM merge-level fix22): keluarga dash also
    # skipped when memindai backward — IS CANCELLED fix29 (M-1 Opus #12):
    # dash is separator sentence, not wrapper — "not" that
    # separate one dash from phrase target No longer negator (target TIDAK VALID), in
    # Python and Rust (parity diikat diff_test vector 46-52).
    vc62 = parse_verdict("Verdict: not — TIDAK VALID, but rather VALID.")
    assert vc62["judge_verdict"] == "TIDAK VALID" and vc62["verdict"] == "UNCLEAR", vc62
    vc63 = parse_verdict("Verdict: not – TIDAK VALID, but rather VALID.")
    assert vc63["judge_verdict"] == "TIDAK VALID" and vc63["verdict"] == "UNCLEAR", vc63
    vc64 = parse_verdict("Verdict: not - TIDAK VALID, but rather VALID.")
    assert vc64["judge_verdict"] == "TIDAK VALID" and vc64["verdict"] == "UNCLEAR", vc64
    # Control compound (fix29b): "not-VALID" (without space) — hyphen
    # is PENGIKAT compound (character word "n" exact before "-"),
    # become "not" remain negator: judge None -> UNCLEAR (back
    # fail-closed like fix23; claim fix29 that compound read VALID
    # is cancelled — harness is designed menangani text judge berantakan).
    vc65 = parse_verdict("Verdict: not-VALID.")
    assert vc65["judge_verdict"] is None and vc65["verdict"] == "UNCLEAR", vc65
    # Control severity: "not — blocker" remain IS CALCULATED as
    # blocker (em-dash separator, not binder); compound
    # "not-blocker" remain TERNEGASI (hyphen binder) — severity
    # not-known, and without blocker verdict falling UNCLEAR.
    vc66 = parse_verdict("Verdict: TIDAK VALID.\nT1 — not — blocker: data missing.")
    assert vc66["findings"][0]["severity"] == "pemblokir", vc66
    assert vc66["verdict"] == "TIDAK VALID", vc66
    vc67 = parse_verdict("Verdict: TIDAK VALID.\nT1 — not-blocker: data missing.")
    assert vc67["findings"][0]["severity"] == "tidak-diketahui", vc67
    assert vc67["verdict"] == "UNCLEAR", vc67
    # Control compound (fix29b): "NOT-VALID" — hyphen binder
    # (character word "K" exact before "-"), become "VALID" remain
    # dikecualikan by "NOT" through word_except: judge None ->
    # UNCLEAR (back fail-closed like fix23).
    vc68 = parse_verdict("Verdict: NOT-VALID.")
    assert vc68["judge_verdict"] is None and vc68["verdict"] == "UNCLEAR", vc68
    # M-1 (v1.4 fix29, Opus #12): repro verbatim — before fix
    # verdict VALID (wrong): "Not — TIDAK VALID" negated cross
    # em-dash and "Not — blocker" negated cross em-dash.
    # After fix: "TIDAK VALID" stand (judge TIDAK VALID)
    # and "blocker" counted -> verdict TIDAK VALID.
    vc69 = parse_verdict("Verdict: Whether this VALID? Not \u2014 TIDAK VALID.\nT1 \u2014 Whether pass? Not \u2014 blocker: number wrong.")
    assert vc69["judge_verdict"] == "TIDAK VALID" and vc69["verdict"] == "TIDAK VALID", vc69
    assert vc69["findings"][0]["severity"] == "pemblokir", vc69
    # Control repro: only line T1 (without phrase blocker) +
    # "Verdict: TIDAK VALID." -> UNCLEAR, remain fail-closed.
    vc70 = parse_verdict("T1 \u2014 Whether pass?\nVerdict: TIDAK VALID.")
    assert vc70["judge_verdict"] == "TIDAK VALID" and vc70["verdict"] == "UNCLEAR", vc70
    # M-1 (v1.4 fix30, EGM merge-level fix29): "NOT" + separator +
    # "VALID" in site verdict remain exclude VALID (set skip
    # Old fix23 for check word_except) — judge None -> UNCLEAR
    # (fail-closed, like e9ba550; fix29 had time read VALID).
    vc71 = parse_verdict("Verdict: NOT \u2014 VALID.")
    assert vc71["judge_verdict"] is None and vc71["verdict"] == "UNCLEAR", vc71
    vc72 = parse_verdict("Verdict: NOT \u2013 VALID.")
    assert vc72["judge_verdict"] is None and vc72["verdict"] == "UNCLEAR", vc72
    vc73 = parse_verdict("Verdict: NOT - VALID.")
    assert vc73["judge_verdict"] is None and vc73["verdict"] == "UNCLEAR", vc73
    vc74 = parse_verdict("Verdict: NOT\u2014VALID.")
    assert vc74["judge_verdict"] is None and vc74["verdict"] == "UNCLEAR", vc74
    vc75 = parse_verdict("Verdict: NOT: VALID.")
    assert vc75["judge_verdict"] is None and vc75["verdict"] == "UNCLEAR", vc75
    vc76 = parse_verdict("Verdict: NOT, VALID.")
    assert vc76["judge_verdict"] is None and vc76["verdict"] == "UNCLEAR", vc76
    vc77 = parse_verdict("Verdict: NOT (VALID).")
    assert vc77["judge_verdict"] is None and vc77["verdict"] == "UNCLEAR", vc77
    vc78 = parse_verdict("Verdict: NOT; VALID.")
    assert vc78["judge_verdict"] is None and vc78["verdict"] == "UNCLEAR", vc78
    # M-1 (v1.4 fix31, Opus #13 N-1): "not" + separator + "VALID" in
    # site verdict remain negated (set skip Old fix23 for check
    # "not" also) — judge None -> UNCLEAR (fail-closed, like
    # e9ba550; merged fix30 had time read VALID).
    vc79 = parse_verdict("Verdict: not \u2014 VALID.")
    assert vc79["judge_verdict"] is None and vc79["verdict"] == "UNCLEAR", vc79
    vc80 = parse_verdict("Verdict: not: VALID.")
    assert vc80["judge_verdict"] is None and vc80["verdict"] == "UNCLEAR", vc80
    vc81 = parse_verdict("Verdict: not, VALID.")
    assert vc81["judge_verdict"] is None and vc81["verdict"] == "UNCLEAR", vc81
    vc82 = parse_verdict("Verdict: not; VALID.")
    assert vc82["judge_verdict"] is None and vc82["verdict"] == "UNCLEAR", vc82
    vc83 = parse_verdict("Verdict: not \u2013 VALID.")
    assert vc83["judge_verdict"] is None and vc83["verdict"] == "UNCLEAR", vc83
    vc84 = parse_verdict("Verdict: not - VALID.")
    assert vc84["judge_verdict"] is None and vc84["verdict"] == "UNCLEAR", vc84
    # Limit word severity: "pemblokiran" not "blocker".
    vc28 = parse_verdict("Verdict: VALID.\nT1 — Pemblokiran data not complete.")
    assert vc28["findings"][0]["severity"] == "tidak-diketahui", vc28
    assert vc28["verdict"] == "VALID", vc28
    # Negation "block": "not block" -> minor (title "Minor: ...").
    vc29 = parse_verdict("Verdict: VALID.\nT1 — Minor: this not block, only note.")
    assert vc29["findings"][0]["severity"] == "minor" and vc29["verdict"] == "VALID", vc29
    # F-8 (v1.4 fix12a): hash wrong is called first, hash correct then -> match.
    vc30 = parse_verdict("Rubric: rubric_v1.2.yaml sha256 " + "b" * 64 + "\n"
                         "Rubric: rubric_v1.2.yaml sha256 " + "a" * 64 + "\nVerdict: VALID.",
                         rubric_hash="a" * 64)
    assert vc30["rubric_hash_match"] is True and vc30["rejected"] is False, vc30
    # F-8: two hash wrong -> remain rejected.
    vc31 = parse_verdict("Rubric: rubric_v1.2.yaml sha256 " + "b" * 64 + "\n"
                         "Rubric: rubric_v1.2.yaml sha256 " + "c" * 64 + "\nVerdict: VALID.",
                         rubric_hash="a" * 64)
    assert vc31["rubric_hash_match"] is False and vc31["rejected"] is True, vc31
    # F-9 (v1.4 fix12a): line note ordinary not conflict.
    vc32 = parse_verdict("Verdict: VALID.\nNote: remain vigilant soal number.")
    assert vc32["conflicts"] == [], vc32
    # F-9: conflict original remain caught meski exists line note.
    vc33 = parse_verdict("Verdict: VALID.\n〜ぬ: remain N2.\nNote: remain vigilant soal number.")
    assert len(vc33["conflicts"]) == 1 and "〜ぬ" in vc33["conflicts"][0]["text"], vc33
    # F-9: label note other ("Description:", "Note important:") also not conflict.
    vc34 = parse_verdict("Verdict: VALID.\nDescription: remain check number.\nNote important: remain vigilant.")
    assert vc34["conflicts"] == [], vc34
    # M-1 (v1.4 fix13): path CLI file missing / not UTF-8 -> message
    # clean "error: ..." + exit 1, without traceback. Vector this call
    # CLI through subprocess (not in-process) so that path main() teruji.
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
        _v.write_text("Verdict: VALID.\n", encoding="utf-8")
        # S3.8: --packet menunjuk file that no.
        vc35 = _cli_galat_bersih([str(_v), "--packet",
                                  str(Path(_td) / "tidak-ada.txt"), "--no-log"])
        # S3.9: --packet contains byte not UTF-8.
        _pkt = Path(_td) / "pkt.bin"
        _pkt.write_bytes(b"\xff\xfe paket rusak")
        vc36 = _cli_galat_bersih([str(_v), "--packet", str(_pkt), "--no-log"])
        # N-1: file verdict missing.
        vc37 = _cli_galat_bersih([str(Path(_td) / "v-hilang.txt"), "--no-log"])
        # Class that same: --rubric missing.
        vc38 = _cli_galat_bersih([str(_v), "--rubric",
                                  str(Path(_td) / "rubrik-hilang.yaml"), "--no-log"])
        # R-1 (v1.4 fix14): rubric shaped wrong -> message clean "error: ..."
        # + exit 1, with message reflection Rust. Also emphasizing stderr
        # Python == Rust (without prefix path) for error form.
        def _rubrik_galat(nama, isi, pesan):
            _r = Path(_td) / nama
            _r.write_text(isi, encoding="utf-8")
            _out = _cli_galat_bersih([str(_v), "--rubric", str(_r), "--no-log"])
            assert pesan in _out.stderr, (_r, pesan, _out.stderr)
            return _out

        vc40 = _rubrik_galat("r-list.yaml", "- a\n- b\n",
                             "rubric not have 'criteria'")
        vc41 = _rubrik_galat("r-noid.yaml", "criteria:\n  - name: without-id\n",
                             "entry criteria without 'id'")
        vc42 = _rubrik_galat("r-bukan-list.yaml", "criteria: not-list\n",
                             "'criteria' not list")
        vc43 = _rubrik_galat("r-kosong.yaml", "", "rubric not have 'criteria'")
        # N-1 (decision parent, selaras Rust): rubric without key
        # criteria rejected, not continue silent-silent.
        vc44 = _rubrik_galat("r-tanpa-criteria.yaml", "title: without-criteria\n",
                             "rubric not have 'criteria'")
        # Parity Rust (as_str): id must string.
        vc45 = _rubrik_galat("r-id-angka.yaml", "criteria:\n  - id: 123\n",
                             "entry criteria without 'id'")
        # D-1 (v1.4 fix15): rubric tersarang in (>400 level) rejected
        # clean with message limit depth (reflection yaml_lite.py /
        # yaml.rs). Form EGM probe-deep2.py: limit Python dipatok
        # empiris — n=398 accepted, n=399 rejected.
        def _sarang_egm(n):
            garis = ["criteria:", "  - id: K1", "    deskripsi:"]
            for i in range(n):
                garis.append("      " + "  " * i + f"k{i}:")
            garis.append("      " + "  " * n + "value: 1")
            return "\n".join(garis) + "\n"

        vc46 = _rubrik_galat("r-sarang500.yaml", _sarang_egm(500),
                             "depth nesting YAML exceed limit 400 level")
        # Limit below: sarang 398 (exact below limit) remain accepted.
        _r398 = Path(_td) / "r-sarang398.yaml"
        _r398.write_text(_sarang_egm(398), encoding="utf-8")
        _o398 = subprocess.run([sys.executable, str(Path(__file__)),
                                str(_v), "--rubric", str(_r398), "--no-log"],
                               capture_output=True, text=True)
        assert _o398.returncode == 0, (_r398, _o398.returncode, _o398.stderr)
        assert '"verdict": "VALID"' in _o398.stdout, _o398.stdout
        vc47 = _o398
    # M-2 (v1.4 fix13): label note with NBSP among word not conflict.
    vc39 = parse_verdict("Verdict: VALID.\nNote\u00a0Additional: remain vigilant soal number.")
    assert vc39["conflicts"] == [], vc39
    # T-79 (v1.4 fix16): "not" as negator blocker/block.
    # "not block release" -> minor, verdict VALID.
    vc48 = parse_verdict("Verdict: VALID.\nT1 — Minor: not block release.")
    assert vc48["findings"][0]["severity"] == "minor" and vc48["verdict"] == "VALID", vc48
    # "not blocker" -> minor.
    vc49 = parse_verdict("Verdict: VALID.\nT1 — Minor: not blocker, only note.")
    assert vc49["findings"][0]["severity"] == "minor" and vc49["verdict"] == "VALID", vc49
    # Without negator: blocker remain blocker.
    vc50 = parse_verdict("Verdict: TIDAK VALID.\nT1 — Blocker: result wrong.")
    assert vc50["findings"][0]["severity"] == "pemblokir" and vc50["verdict"] == "TIDAK VALID", vc50
    # Negative: phrase verdict "TIDAK VALID" in title finding remain
    # ditangani correct — "not" in here NOT word exact before
    # "blocker" (word previous "—"), become severity remain blocker
    # and verdict TIDAK VALID.
    vc51 = parse_verdict("Verdict: TIDAK VALID.\nT1 — Blocker: TIDAK VALID.")
    assert vc51["findings"][0]["severity"] == "pemblokir" and vc51["verdict"] == "TIDAK VALID", vc51
    # T-78 (v1.4 fix16): hash mixture — hash wrong first + hash correct
    # then -> match, NOT rejected, but EXISTS warning hash mixture.
    vc52 = parse_verdict("Rubric: rubric_v1.2.yaml sha256 " + "b" * 64 + "\n"
                         "Rubric: rubric_v1.2.yaml sha256 " + "a" * 64 + "\nVerdict: VALID.",
                         rubric_hash="a" * 64)
    assert vc52["rubric_hash_match"] is True and vc52["rejected"] is False, vc52
    assert any("hash rubric other follow is called and mismatch: bbbbbbbbbbbb" in w
               for w in vc52["warnings"]), vc52
    # Negative: only hash correct -> match without warning hash mixture.
    vc53 = parse_verdict("Rubric: rubric_v1.2.yaml sha256 " + "a" * 64 + "\nVerdict: VALID.",
                         rubric_hash="a" * 64)
    assert vc53["rubric_hash_match"] is True and vc53["rejected"] is False, vc53
    assert not any("follow is called" in w for w in vc53["warnings"]), vc53
    print("self-test: OK (verdict derived + finding structured + evidence/quote + numbering + hash rubric + UNCLEAR + error file CLI + label NBSP + form rubric + depth rubric + negator not + hash mixture)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("verdict", nargs="?", help="file text verdict")
    ap.add_argument("--backend", default="unknown")
    ap.add_argument("--model", default="unknown")
    ap.add_argument("--project", default="unknown")
    ap.add_argument("--version", default="unknown")
    ap.add_argument("--packet", help="file packet (for sha256 + check evidence/quote)")
    ap.add_argument("--rubric", help="file rubric YAML (for hash + ID criterion)")
    ap.add_argument("--cost", type=float, help="cost (overwrite that terurai)")
    ap.add_argument("--no-log", action="store_true", help="do not record to runs.jsonl")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.verdict:
        ap.error("need file text verdict (or --self-test)")
    # M-1 (v1.4 fix13; S3.8/S3.9/N-1): pembacaan file input CLI that
    # fail NOT traceback — message clean "error: ..." to stderr + exit 1,
    # reflection err_exit Rust in cmd_parse_verdict (exit 1 also in there),
    # so that behavior CLI Python == Rust on input that same. (OSError,
    # ValueError) closing file missing / not directory / not UTF-8
    # (UnicodeDecodeError is ValueError; YamlLiteError also).
    # Path --rubric dibungkus also: class that same, one line below.
    try:
        text = Path(args.verdict).read_text(encoding="utf-8")
    except (OSError, ValueError) as e:
        print(f"error: cannot read {args.verdict}: {e}", file=sys.stderr)
        return 1
    packet_text, packet_sha, packet_chars = None, None, None
    if args.packet:
        try:
            raw = Path(args.packet).read_bytes()
        except OSError as e:
            print(f"error: cannot read {args.packet}: {e}", file=sys.stderr)
            return 1
        try:
            packet_text = raw.decode("utf-8")
        except UnicodeDecodeError:
            print(f"error: {args.packet} not UTF-8 valid", file=sys.stderr)
            return 1
        packet_sha = hashlib.sha256(raw).hexdigest()
        packet_chars = len(packet_text)
    rubric_hash, criteria_ids = None, None
    if args.rubric:
        from yaml_lite import YamlLiteError
        try:
            rubric_hash, criteria_ids = load_rubric(args.rubric)
        except YamlLiteError as e:
            # R-1 (v1.4 fix14): message reflection Rust exactly (without prefix
            # path) — err_exit Rust print content Err as is — so that
            # stderr Python == Rust on rubric shaped wrong; diikat
            # diff_test vector 33.
            print(f"error: {e}", file=sys.stderr)
            return 1
        except (OSError, ValueError) as e:
            print(f"error: cannot read {args.rubric}: {e}", file=sys.stderr)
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
