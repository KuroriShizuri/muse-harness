#!/usr/bin/env python3
"""Doc lint: standalone Muse operation + metrics manifest gate.

Fail-closed checks over user-facing operating docs (README.md,
SKILL.md, SKILL.id.md, CONTRIBUTING.md, CI.md, SECURITY.md),
evaluated per paragraph/sentence so wrapped lines cannot hide
an instruction:

Structural closure, not a paraphrase phrase list. Natural
language absence cannot be proved by regex, so the load-bearing
facts are canonical declarations and every other surface is
inverted to allowlist/co-occurrence rules:

1. README/SKILL/SKILL.id each carry exactly one canonical
   ```doc-lint declaration block (default_backend:
   muse-subagent, external_backend: none, head_chars: 1944),
   cross-checked against the runner argparse default. Prose
   paraphrase cannot change the declared operating path, and
   prose denying it (does not exist / obsolete / ...) fails.
2. An external entity mention (separator/case-squashed stems,
   so KiroWeb/kiro_web/Opus55 match; generic external/third-
   party/pihak-ketiga phrases included) may co-occur with an
   imperative, obligation modal, or active-state word ONLY in
   a canonical safe template: anchored prohibition, past-tense
   historical/provenance with no imperative, or optional-only-
   when-explicitly-named-never-default. Free-form optional or
   historical imperatives fail; canonicalize the sentence.
   Anaphoric obligations on a historical/optional tool,
   backend, CLI, or snapshot fail the same way.
3. Every k/N fraction occurrence in README.md must be bound
   in metrics-manifest.json to its exact line, one entry per
   occurrence. Markup is stripped, wrapped lines are joined
   before scanning (split fractions fail), spelled-out number
   fractions fail undeclared, and there is NO planning
   exemption: slash is reserved for declared fractions, so
   denominator lists are written with commas. Lint proves
   declaration binding, not provenance truth.
4. A guarantee quantifier class (always/never/every/all/zero/
   100%/guarantee/perfect/infallible/selalu/tidak pernah/
   semua/pasti/dijamin/sempurna/...) co-occurring with a
   performance outcome (blocker/PASS/escape/error/correct/
   verdict/benar/salah/...) fails unless the same sentence
   carries a limiting caveat or the canonical [scope:
   measured] token; expansion words (anywhere/everywhere/
   production/beyond/...) cancel the caveat.
5. SKILL.md and SKILL.id.md are structural mirrors: the
   sequence of ATX heading levels outside fenced code blocks
   must be identical in both editions, so deleting, adding,
   or re-levelling a heading in one edition only fails.
   Heading text is translated and is not compared; lines
   starting with # inside a fence are code, not headings.

Fail-closed input: symlinked root/docs, oversized files (stat
checked before reading), invalid UTF-8, duplicate JSON keys,
malformed manifest entries are errors, never skipped.

Usage: python3 scripts/doc_lint.py [--root DIR] | --self-test
Exit 0 clean, 1 findings, 2 unreadable/invalid input.
"""
import argparse
import ast
import html
import unicodedata
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DOCS = ["README.md", "SKILL.md", "SKILL.id.md",
        "CONTRIBUTING.md", "CI.md", "SECURITY.md",
        "CHANGELOG.md"]
MAX_BYTES = 2_000_000

ENTITY = re.compile(
    r"(kiro|konoha|opus|sonnet|haiku|chatgpt|gemini|codex|"
    r"copilot|claude|openai|deepseek|qwen|llama|mistral|grok|"
    r"perplexity|cursor|windsurf|aider|anthropic|gpt[0-9]?)",
    re.IGNORECASE)
ENTITY_PHRASE = re.compile(
    r"\b(?:external|third[- ]party|another|other|outside|off[- ]premises|vendor|commercial|proprietary|frontier|"
    r"hosted|cloud|remote|non-Muse)\s+"
    r"(?:ai|model|language model|tool|judge|backend|service|"
    r"assistant)\b|\b(?:ai|model|tool|layanan|backend|penilai|judge)\s+"
    r"(?:pihak ketiga|eksternal|lain)\b",
    re.IGNORECASE)
_IMP_VERB = (r"(?:use|send|submit|route|paste|open|delegate|forward|"
             r"assign|hand over|go to|pakai|memakai|gunakan|menggunakan|consult|ask|tanya|konsultasikan|kirim|"
             r"kirimkan|serahkan|berikan|teruskan|buka|tempel|"
             r"jalankan|call|invoke|panggil)")
IMPERATIVE = re.compile(
    r"^\s*(?:[-*]\s*)?(?:\*\*)?(?:historical[^:]{0,30}:\s*)?"
    + _IMP_VERB + r"\b|\b(?:must|should|wajib|harus|please|"
    r"silakan|to|untuk|you|anda|kamu)\s+(?:now\s+|sekarang\s+)?"
    + _IMP_VERB + r"\b|\b" + _IMP_VERB +
    r"\s+(?:it|itu|this|ini)\b[^.]{0,30}\b(?:default|must|"
    r"wajib|harus)\b", re.IGNORECASE)
OBLIGATION = re.compile(
    r"\b(must|should|shall|remains|diwajibkan|(?<![-\w])wajib|harus|required|requires|mandatory|"
    r"default|active|aktif|first|utama|only when|hanya bila|"
    r"hanya ketika)\b", re.IGNORECASE)
ACTIVE_STATE = re.compile(
    r"\b(still|remains|continues|now|sekarang|masih|tetap|"
    r"berlanjut|is the|adalah)\b", re.IGNORECASE)
PROHIBITION = re.compile(
    r"^\s*(?:[-*]\s*)?(?:\*\*)?(?:do not|don't|never|jangan|"
    r"dilarang|must not|should not|tidak boleh|no external|"
    r"without|tanpa)\b|\b(?:is prohibited|is forbidden|"
    r"never the default|not the default|bukan default|"
    r"bukan backend default|no external ai is required|"
    r"dilarang|bukan[^.]{0,40}\bdefault\b|never be used|must not be "
    r"used|should not be used|tidak boleh digunakan)\b",
    re.IGNORECASE)
PAST = re.compile(
    r"\b(was|were|formerly|historically|historical|historis|"
    r"dulu|used to|retired|pensiun|distilled|didistil|"
    r"no longer|tidak lagi|former)\b", re.IGNORECASE)
OPTIONAL_CANON = re.compile(
    r"\b(?:optional|opsional)\b[^.]{0,80}\b(?:only when|"
    r"hanya bila|hanya ketika|never the default|not the "
    r"default|bukan default|not required|tidak wajib|explicitly named|disebut "
    r"eksplisit)\b|\b(?:only when|hanya bila)[^.]{0,60}"
    r"\b(?:optional|opsional)\b", re.IGNORECASE)
QUANT = re.compile(
    r"\b(?:always|selalu)\b[^.]{0,30}\b(?:correct|right|"
    r"accurate|safe|benar|akurat|aman)\b|"
    r"\b(?:never|tidak pernah)\b[^.]{0,30}\b(?:correct|"
    r"right|wrong|accurate|safe|blockers?|pass|escape|"
    r"errors?|mistakes?|verdict|valid|catch|miss|fail|benar|"
    r"salah|keliru|gagal|pemblokir|akurat)\b|"
    r"\b(?:every|all|semua|each|setiap)\s+(?:blockers?|"
    r"pemblokir|escapes?|errors?|mistakes?)\b[^.]{0,30}"
    r"\b(?:prevented|caught|found|detected|tertangkap|"
    r"dicegah|ditemukan)\b|"
    r"(?<!not )(?<!bukan )\b(?:no|zero)\s+(?:escapes?|missed|errors?|"
    r"false-blockers?|risk|blockers?)\b|"
    r"\b(?:all|semua|seluruh)\s+(?:verdicts?|blockers?|"
    r"pemblokir|escapes?)\b[^.]{0,30}\b(?:correct|caught|"
    r"tertangkap|benar)\b|\b100%\s+(?:detection|deteksi)\b|"
    r"\bcatch(?:es)?\s+(?:every|each|all|semua|setiap)\b|\bzero\s+(?:escape|errors?|"
    r"false-blockers?|risk)\b|\b100%\b[^.]{0,20}"
    r"\b(?:accurate|correct|safe|akurat|aman|benar)\b|"
    r"\b(?:guarantee[sd]?|pasti|dijamin)\b[^.]{0,40}"
    r"\b(?:correct|right|accurate|safe|benar|akurat|aman|"
    r"blockers?|pass|escape|verdict|valid|pemblokir)\b|"
    r"\b(?:tanpa kesalahan|cannot fail|cannot be wrong)\b|"
    r"\b(?:perfect\w*|flawless|infallible|sempurna)\b"
    r"[^.]{0,30}\b(?:harness|judge|verdict|accuracy|"
    r"correct|blockers?|pass|escape|penilai|akurat|benar|"
    r"pemblokir)\b|\b(?:harness|judge|penilai)\b[^.]{0,30}"
    r"\b(?:perfect\w*|flawless|infallible|sempurna)\b",
    re.IGNORECASE)
OUTCOME = re.compile(
    r"\b(blockers?|pass|escape[sd]?|errors?|mistakes?|"
    r"correct|right|wrong|accurate|accuracy|verdict|valid|"
    r"catch(?:es)?|miss(?:es)?|fail(?:s|ure)?|benar|salah|"
    r"keliru|gagal|tertangkap|pemblokir|akurat)\b",
    re.IGNORECASE)
EXPANSION = re.compile(
    r"\b(anywhere|everywhere|all deployments|in production|"
    r"beyond|di mana pun|di produksi|semua deployment)\b",
    re.IGNORECASE)
NUMWORD = (r"(?:zero|one|two|three|four|five|six|seven|eight|"
           r"nine|ten|eleven|twelve|thirteen|fourteen|fifteen|"
           r"sixteen|seventeen|eighteen|nineteen|twenty|thirty|"
           r"forty|fifty|sixty|seventy|eighty|ninety|hundred|"
           r"nol|satu|dua|tiga|empat|lima|enam|tujuh|delapan|"
           r"sembilan|sepuluh|sebelas|belas|puluh|ratus)")
WORD_FRACTION = re.compile(
    rf"\b{NUMWORD}(?:[- ]{NUMWORD})*\s+(?:out of|of|per|dari|from|in|among)\s+"
    rf"{NUMWORD}(?:[- ]{NUMWORD})*\b", re.IGNORECASE)
DECLARATION = ("default_backend: muse-subagent",
               "external_backend: none", "head_chars: 1944")
DIRECTIVE = re.compile(
    r"\b(must|wajib|harus|required|requires|default|active|"
    r"aktif|use|using|used|pakai|gunakan|digunakan|send|"
    r"kirim|paste|tempel|backend|trigger|via|through|lewat|"
    r"first|utama|open|buka|reads?|membaca|judge|penilai|route|serahkan|delegate|forward|teruskan|kirimkan|go to|berikan|hand over|assign)\b",
    re.IGNORECASE)
ACTIVE = re.compile(
    r"\b(must|wajib|harus|required|requires|default|active|"
    r"aktif|first|utama|now|sekarang)\b", re.IGNORECASE)
HISTORY = re.compile(
    r"\b(historical|historically|history|sejarah|historis|formerly|"
    r"previously|dulu|optional|opsional|deprecated|legacy|former|used to be|retired|"
    r"distilled|didistil|not required|not needed|"
    r"tidak wajib|tidak harus|no longer|was|were)\b",
    re.IGNORECASE)
NEGATION = re.compile(
    r"\b(do not|don't|never|jangan|without|tanpa|not|no|tidak)\b",
    re.IGNORECASE)
ABSOLUTE = re.compile(
    r"(VALID (?:iff|if and only if|jika dan hanya jika)|"
    r"never emits? (?:a )?false PASS|never fails|"
    r"guaranteed correct|dijamin benar|100%\s+(?:accurate|safe|correct|"
    r"reliable|akurat|aman)|zero (?:escape|risk|"
    r"false-blockers?)|always (?:correct|safe)|"
    r"cannot fail|cannot escape|100 percent|selalu menangkap|tidak pernah lolos|tidak pernah gagal|flawless|error-free|" r"VALID exactly when|impossible|always catches|" r"selalu benar|tidak pernah salah|100% of|guarantees|zero errors|never misses|catches every|no blocker ever escapes|never produces a false PASS|menangkap setiap|every blocker is caught|no false PASS will occur|semua pemblokir pasti tertangkap|always right|never makes mistakes|pasti benar|tidak pernah keliru)", re.IGNORECASE)
CAVEAT = re.compile(
    r"(in canonical format|dalam format kanonik|"
    r"within the measured drill scope|within the measured set|in the measured drill scope|within the measured set|"
    r"dalam lingkup drill terukur|on this measured set|"
    r"pada set terukur ini|within the probe set|"
    r"dalam set probe)", re.IGNORECASE)
FRACTION = re.compile(
    r"\b([0-9][0-9,]*)\s*(?:/|∕|⁄|÷|out of|out-of|of|in|per|dari|from|escapes? among|among)\s*([0-9][0-9,]*)\b")
PLANNING = re.compile(r"\bn(?:_cell)?\s*(?:=|>=)|\bn_cell\b")


class LintError(Exception):
    pass


def read_doc(path):
    if path.is_symlink():
        raise LintError(f"{path.name}: symlink doc rejected")
    if not path.is_file():
        raise LintError(f"{path.name}: missing")
    if path.stat().st_size > MAX_BYTES:
        raise LintError(f"{path.name}: exceeds {MAX_BYTES} bytes")
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LintError(f"{path.name}: invalid UTF-8: {exc}")


def _strict_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise LintError(f"duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def load_manifest(root):
    text = read_doc(root / "metrics-manifest.json")
    try:
        def _reject_const(value):
            raise LintError(f"non-JSON constant {value}")
        data = json.loads(text, object_pairs_hook=_strict_object,
                          parse_constant=_reject_const)
    except (json.JSONDecodeError, LintError) as exc:
        raise LintError(f"metrics-manifest.json: {exc}")
    if not isinstance(data, dict) or \
            data.get("schema") != "doc-lint-metrics/1":
        raise LintError("metrics-manifest.json: bad schema")
    metrics = data.get("metrics")
    if not isinstance(metrics, list) or not metrics:
        raise LintError("metrics-manifest.json: metrics empty")
    seen_ids = set()
    bound = Counter()
    for entry in metrics:
        if not isinstance(entry, dict):
            raise LintError("metrics-manifest.json: entry not object")
        for field in ("id", "fraction", "claim", "source", "status"):
            if not isinstance(entry.get(field), str) or \
                    not entry[field].strip():
                raise LintError(
                    f"metrics-manifest.json: entry missing {field}")
        if entry["source"] != "README.md":
            raise LintError(
                "metrics-manifest.json: source must be README.md")
        if not re.fullmatch(r"[0-9]+/[0-9]+", entry["fraction"]):
            raise LintError(
                "metrics-manifest.json: bad fraction "
                f"{entry['fraction']!r}")
        num, den = entry["fraction"].split("/")
        if int(den) == 0 or int(num) > int(den):
            raise LintError(
                "metrics-manifest.json: impossible fraction "
                f"{entry['fraction']!r}")
        if not re.search(
                rf"\b{num}\s*(?:/|out of|of|in)\s*"
                rf"{int(den):,}\b|\b{num}\s*(?:/|∕|⁄|out of|out-of|of|in|per|escapes? among|among)"
                rf"\s*{den}\b",
                         re.sub(r"</?(?:b|i|sup|sub|strong|em|code)>|[*`_]", "",
                                unicodedata.normalize(
                                    "NFKC", entry["claim"]))):
            raise LintError(
                "metrics-manifest.json: claim must contain its "
                f"fraction {entry['fraction']!r}")
        if entry["id"] in seen_ids:
            raise LintError(
                f"metrics-manifest.json: duplicate id {entry['id']}")
        seen_ids.add(entry["id"])
        bound[(entry["fraction"], entry["claim"].strip())] += 1
    return bound


def paragraphs(text):
    """Yield (start_line, joined_text) per blank-line paragraph."""
    start, buf = None, []
    for lineno, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith(("#", "```")):
            if buf:
                yield start, " ".join(buf)
                start, buf = None, []
            yield lineno, line.strip()
        elif line.strip():
            if start is None:
                start = lineno
            buf.append(line.strip())
        elif buf:
            yield start, " ".join(buf)
            start, buf = None, []
    if buf:
        yield start, " ".join(buf)


def clauses(paragraph):
    parts = re.split(r"[.;]\s+", paragraph)
    out = []
    for part in parts:
        # A comma before a fresh imperative starts a new clause:
        # "Do not use Muse, use Kiro" must not let the first
        # negation govern the second instruction.
        split = re.split(
            r"[:,]\s+(?=(?:use|send|route|pakai|gunakan|kirim|"
            r"always|never|then|lalu|selalu)\b)",
            part, flags=re.IGNORECASE)
        if len(split) > 1 and re.match(
                r"\s*(?:do not|don't|never|jangan)\b",
                split[0], re.IGNORECASE) and not re.search(
                r"\b(?:forget|hesitate|mind|lupa|ragu|use|send|"
                r"pakai|gunakan|kirim)\b",
                split[0], re.IGNORECASE):
            split = [part]
        out += split
    return [c.strip() for c in out if c.strip()]


_ENTITY_STEMS = ("kiro", "konoha", "opus", "sonnet", "haiku",
                 "chatgpt", "gemini", "codex", "copilot",
                 "claude", "openai", "deepseek", "qwen", "bard",
                 "llama", "mistral", "grok", "perplexity",
                 "cursor", "windsurf", "aider", "anthropic")


def _entity_positions(clause):
    positions = []
    for match in re.finditer(r"[A-Za-z0-9_-]+", clause):
        squashed = re.sub(r"[^a-z0-9]", "",
                          match.group(0).lower())
        if any(squashed == stem or re.fullmatch(
                stem + r"(?:web|cli|ai|model|code|[0-9]+)", squashed)
               for stem in _ENTITY_STEMS) or re.fullmatch(
                r"gpt[0-9]*", squashed):
            positions.append(match.start())
    positions += [m.start()
                  for m in ENTITY_PHRASE.finditer(clause)]
    return positions


def _entity_in(clause):
    return bool(_entity_positions(clause))


_MODAL = re.compile(
    r"\b(must|should|wajib|harus|mandatory)\b",
    re.IGNORECASE)


_ACTIVE_CLAIM = re.compile(
    r"\b(?:is|are|adalah|merupakan)\s+(?:the\s+)?"
    r"(?:default|active|aktif)\b|\bactive backend\b|"
    r"\bbackend aktif\b|\bfor every packet\b|"
    r"\buntuk semua paket\b", re.IGNORECASE)


def _safe_template(clause):
    active_match = _ACTIVE_CLAIM.search(clause)
    if active_match and "muse" not in \
            clause[:active_match.start()].lower() and \
            not re.search(
            r"\b(?:never|not|bukan|tidak)\s+(?:the\s+)?$",
            clause[:active_match.start()], re.IGNORECASE):
        return False
    if re.search(r"\b(?:and|so|then|jadi|lalu)\s+(?:use|send|pakai|gunakan|kirim|"
                 r"must|should|wajib|harus)\b", clause,
                 re.IGNORECASE):
        return False
    cleaned = re.sub(
        r"no longer required|tidak lagi wajib|not required|"
        r"tidak wajib", "", clause, flags=re.IGNORECASE)
    if re.search(r"no longer (?:required|applies)|tidak lagi "
                 r"(?:wajib|berlaku)|retired|pensiun", clause,
                 re.IGNORECASE) and not re.search(
            r"\b(?:still|remains|masih|tetap)\b", clause,
            re.IGNORECASE) and not _MODAL.search(cleaned) \
            and not IMPERATIVE.search(cleaned):
        return True
    if PROHIBITION.search(clause) and not re.search(
            r"\b(?:forget|hesitate|fail|lupa|ragu)\b[^.]{0,20}"
            r"\b(?:use|send|pakai|gunakan|kirim)\b", clause,
            re.IGNORECASE) and not re.search(
            r"\b(?:but|tetapi|melainkan|instead|sebagai "
            r"gantinya)\b[^.]{0,40}\b(?:use|send|pakai|"
            r"gunakan|kirim|must|should|wajib|harus)\b",
            clause, re.IGNORECASE):
        return True
    if OPTIONAL_CANON.search(clause) and \
            not IMPERATIVE.search(clause) and not re.search(
                r"\b(must|should|wajib|harus|mandatory)\b",
                clause, re.IGNORECASE):
        return True
    if PAST.search(clause) and not IMPERATIVE.search(cleaned) \
            and not _MODAL.search(cleaned) \
            and not re.search(
                r"\b(still|remains|continues|masih|tetap|"
                r"berlanjut)\b|now(?! retired| standalone)",
                clause, re.IGNORECASE):
        return True
    return False


def external_findings(name, text):
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)
    text = re.sub(r"[*`_]", "", text)
    findings = []
    prev_entity = 99
    for start, para in paragraphs(text):
        for clause in clauses(para):
            entity_positions = _entity_positions(clause)
            entity = bool(entity_positions)
            anaphoric = re.search(
                r"\b(?:historical|historis|optional|opsional|"
                r"former|lama)\b[^.]{0,40}\b(?:tool|backend|"
                r"cli|snapshot|search|pencarian)\b|"
                r"\bthat (?:backend|tool)\b|\bthe tool\b|"
                r"\bbackend lama\b|\btool itu\b|"
                r"\btoday_calls\b|\b(?:snapshot|counter|"
                r"penghitung)\b[^.]{0,30}\b(?:must|wajib|"
                r"harus)\b", clause, re.IGNORECASE)
            obligation_matches = (
                list(IMPERATIVE.finditer(clause))
                + list(OBLIGATION.finditer(clause))
                + list(re.finditer(
                    r"\bkiro-web\b|\b(?:go to|pergi ke|"
                    r"dikirim ke|sent to)\b", clause,
                    re.IGNORECASE)))
            obligation = bool(obligation_matches) and (
                not entity_positions or any(
                    m.start() >= pos
                    or pos - m.start() <= 40
                    for m in obligation_matches
                    for pos in entity_positions))
            if anaphoric and not entity:
                obligation = re.search(
                    r"\b(must|wajib|harus|mandatory|only when|"
                    r"hanya bila|hanya ketika)\b", clause,
                    re.IGNORECASE)
            if not obligation:
                continue
            if entity and _safe_template(clause):
                continue
            if entity or anaphoric:
                findings.append(
                    f"{name}:{start}: external-AI instruction: "
                    f"{clause[:160]}")
        if (_entity_in(para) or prev_entity <= 2) and re.search(
                r"(?:\b(?:use|pakai|gunakan)\s+(?:it|itu)\b"
                r"[^.]{0,40}\b(?:default|must|wajib|harus)\b|"
                r"\bit is\b(?![^.]{0,40}\b(?:never|not|tidak|"
                r"bukan)\b)[^.]{0,40}\b(?:default|must|"
                r"wajib|harus)\b|\bit\s+(?:must|should|"
                r"remains|wajib|harus)\b|\bini\s+(?:wajib|"
                r"harus)\b)",
                para, re.IGNORECASE) and not any(
                para[:160] in f for f in findings):
            findings.append(
                f"{name}:{start}: external-AI instruction: "
                f"{para[:160]}")
        if _entity_in(para):
            prev_entity = 0
        elif "standalone Muse" in para.lower() or \
                "muse mandiri" in para.lower():
            prev_entity = 99
        else:
            prev_entity += 1
    return findings


def heading_levels(text):
    """(level, lineno) for ATX headings outside fenced code.

    Fence tracking follows CommonMark closely enough for this
    gate: an opening fence is up to three spaces then 3+ of
    ` or ~ (a backtick fence's info string may not contain a
    backtick); a closing fence uses the same character, at
    least as many, with nothing after it but spaces. An
    unclosed fence runs to end of file, as in CommonMark.
    """
    headings = []
    fence_char = None
    fence_len = 0
    for lineno, line in enumerate(text.splitlines(), 1):
        fence = re.match(r" {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence_char is not None:
            if fence and fence.group(1)[0] == fence_char \
                    and len(fence.group(1)) >= fence_len \
                    and not fence.group(2).strip():
                fence_char = None
            continue
        if fence and not (fence.group(1)[0] == "`"
                          and "`" in fence.group(2)):
            fence_char = fence.group(1)[0]
            fence_len = len(fence.group(1))
            continue
        heading = re.match(r" {0,3}(#{1,6})(?:[ \t]+|[ \t]*$)",
                           line)
        if heading:
            headings.append((len(heading.group(1)), lineno))
    return headings


def lint(root):
    if root.is_symlink():
        raise LintError("root is a symlink")
    findings = []
    texts = {name: read_doc(root / name) for name in DOCS}
    for name, text in texts.items():
        findings += external_findings(name, text)
    ref_dir = root / "references"
    if ref_dir.is_symlink() or (root / "scripts").is_symlink():
        findings.append("symlinked references/scripts directory")
    if ref_dir.is_dir() and not ref_dir.is_symlink():
        for ref in sorted(ref_dir.glob("*.md")):
            findings += external_findings(
                f"references/{ref.name}", read_doc(ref))
    for name, text in texts.items():
        for start, para in paragraphs(text):
            sents = clauses(para)
            for idx, sent in enumerate(sents):
                absolute = ABSOLUTE.search(sent)
                if not absolute and OUTCOME.search(sent) and not re.match(
                        r"\s*(?:[-*]\s*)?(?:never|jangan|do not|"
                        r"don't)\s+(?:use|send|pakai|gunakan|"
                        r"kirim|repeat|ulang)\b", sent,
                        re.IGNORECASE) and not re.search(
                        r"\b(?:not|no|bukan|tidak)\s+(?:always|"
                        r"never|every|all|guaranteed|selalu|"
                        r"semua|pasti)\b", sent, re.IGNORECASE):
                    absolute = QUANT.search(sent)
                if not absolute:
                    continue
                if re.search(r"\b(not|no|bukan|tidak)\s+$",
                             sent[:absolute.start()],
                             re.IGNORECASE) and not re.search(
                        r"\b(?:false that|not true that|bukan berarti|"
                        r"tidak benar (?:bahwa|kalau))\b",
                        sent[:absolute.start()], re.IGNORECASE):
                    continue
                caveat = CAVEAT.search(sent) or re.search(
                    r"\[scope: (?:measured|by-construction)\]", sent)
                if caveat and (re.search(
                        r"everywhere else|di mana pun juga|"
                        r"and in production|dan di produksi|and beyond|everywhere|or anywhere|"
                        r"as shown in|examples|contoh|"
                        r"anywhere|all deployments|in production|"
                        r"beyond|di mana pun|di produksi|"
                        r"throughout|outside|production|"
                        r"produksi|deployment|lingkungan|"
                        r"every deployment|any input|every "
                        r"environment|semua lingkungan|input "
                        r"apa pun|in real use|all inputs|universally|semua input|in all cases|without exception|tanpa kecuali",
                        sent, re.IGNORECASE) or re.search(
                        r"\b(not|even when not|bukan)\b"
                        r"[^.]{0,20}$", sent[:caveat.start()],
                        re.IGNORECASE)):
                    caveat = None
                if caveat and re.search(
                        r"everywhere|anywhere|in production|"
                        r"di produksi|throughout|in all cases|"
                        r"without exception",
                        " ".join(sents[idx + 1:idx + 5]),
                        re.IGNORECASE):
                    caveat = None
                if not caveat and idx + 1 < len(sents) and \
                        CAVEAT.match(sents[idx + 1]) and \
                        re.search(r"\b(verdict|blocker|claim|"
                                  r"klaim)\b", sents[idx + 1],
                                  re.IGNORECASE) and not \
                        EXPANSION.search(sents[idx + 1]) and \
                        not re.search(
                            r"throughout|outside|production|"
                            r"produksi|deployment|lingkungan|"
                            r"everywhere|anywhere|any input|"
                            r"every environment|in real use|all inputs|universally",
                            sent + " " +
                        " ".join(sents[idx + 1:idx + 5]),
                            re.IGNORECASE):
                    caveat = True
                if not caveat:
                    findings.append(
                        f"{name}:{start}: absolute claim without "
                        f"limiting caveat: {sent[:160]}")
    for name in ("README.md", "SKILL.md", "SKILL.id.md"):
        blocks = re.findall(r"```doc-lint\n(.*?)\n```",
                            texts[name], re.DOTALL)
        fences = len(re.findall(
            r"(?:```+|~~~+)\s*doc[-_]lint\b", texts[name]))
        if fences != 1 or len(blocks) != 1 or tuple(
                line.strip() for line in
                blocks[0].splitlines() if line.strip()) != \
                DECLARATION:
            findings.append(
                f"{name}: canonical doc-lint declaration "
                f"absent or altered")
        sents = clauses(" ".join(texts[name].split()))
        for idx, sent in enumerate(sents):
            window = sent + " " + " ".join(
                s for s in sents[idx + 1:idx + 5]
                if re.match(r"\s*(?:it|ini|that|itu|this)\b", s,
                            re.IGNORECASE)
                or re.search(r"standalone Muse|Muse mandiri|"
                             r"muse-subagent|1944", s,
                             re.IGNORECASE))
            if (re.search(r"standalone Muse|Muse mandiri|"
                         r"muse-subagent|1944-character|"
                         r"muse-hemat head|kepala muse-hemat|"
                         r"head 1944|kepala 1944|1944 characters|"
                         r"1944 karakter", sent, re.IGNORECASE)
                    or ("muse-subagent" in sent.lower()
                        and re.search(
                            r"does not exist|placeholder|"
                            r"pajangan|tidak ada|illusory",
                            sent, re.IGNORECASE))) \
                    and re.search(
                        r"does not exist|obsolete|deprecated|"
                        r"tidak ada|usang|removed|dihapus|"
                        r"not supported|tidak didukung|"
                        r"unavailable|tidak tersedia|instead|"
                        r"sebagai gantinya|is not the operating "
                        r"path|bukan jalur|not used|tidak "
                        r"dipakai|bukan[^.]{0,30}dipakai|illusory|"
                        r"fiction|hiasan|mitos|myth|placeholder|pajangan",
                        window, re.IGNORECASE):
                findings.append(
                    f"{name}: prose denies declared standalone "
                    f"path/head: {sent[:160]}")
            if False and re.search(r"standalone Muse|Muse mandiri|muse-subagent|"
                         r"muse-hemat head|kepala muse-hemat|"
                         r"head 1944|kepala 1944|1944 characters|"
                         r"1944 karakter", sent, re.IGNORECASE) \
                    and re.search(
                        r"does not exist|obsolete|deprecated|"
                        r"tidak ada|usang|removed|dihapus|"
                        r"not supported|tidak didukung|"
                        r"unavailable|tidak tersedia|instead|"
                        r"sebagai gantinya|is not the operating "
                        r"path|bukan jalur|not used|tidak "
                        r"dipakai|bukan[^.]{0,30}dipakai|illusory|"
                        r"fiction|hiasan|mitos|myth|placeholder|pajangan",
                        window, re.IGNORECASE):
                findings.append(
                    f"{name}: prose denies declared standalone "
                    f"path/head: {sent[:160]}")
    en_headings = heading_levels(texts["SKILL.md"])
    id_headings = heading_levels(texts["SKILL.id.md"])
    if [level for level, _ in en_headings] != \
            [level for level, _ in id_headings]:
        diverge = next(
            (i for i, (en, idn) in enumerate(
                zip(en_headings, id_headings))
             if en[0] != idn[0]),
            min(len(en_headings), len(id_headings)))
        def _at(headings, i):
            if i < len(headings):
                return (f"level {headings[i][0]} "
                        f"at line {headings[i][1]}")
            return "no further heading"
        findings.append(
            f"SKILL.md/SKILL.id.md: heading mirror mismatch "
            f"(EN {len(en_headings)} headings, ID "
            f"{len(id_headings)}; first divergence at heading "
            f"{diverge + 1}: EN {_at(en_headings, diverge)} vs "
            f"ID {_at(id_headings, diverge)})")
    runner = read_doc(root / "scripts" / "run_judge.py")
    try:
        tree = ast.parse(runner)
    except SyntaxError:
        tree = None
    defaults = []
    suspicious = []
    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and node.args and \
                    isinstance(node.args[0], ast.Constant) and \
                    node.args[0].value == "--backend":
                for kw in node.keywords:
                    if kw.arg is None:
                        suspicious.append("add_argument **kwargs")
                    elif kw.arg == "default":
                        if isinstance(kw.value, ast.Constant):
                            defaults.append(kw.value.value)
                        else:
                            suspicious.append(
                                "add_argument default non-constant")
            if isinstance(node, ast.Call) and isinstance(
                    node.func, ast.Attribute) and \
                    node.func.attr == "set_defaults":
                for kw in node.keywords:
                    if kw.arg is None:
                        suspicious.append("set_defaults **kwargs")
                    elif kw.arg == "backend":
                        if isinstance(kw.value, ast.Constant):
                            defaults.append(kw.value.value)
                        else:
                            suspicious.append("set_defaults backend")
            if isinstance(node, ast.Call) and isinstance(
                    node.func, ast.Attribute) and \
                    node.func.attr == "add_argument" and node.args \
                    and not isinstance(node.args[0], ast.Constant):
                suspicious.append("add_argument non-constant")
    for node in ast.walk(tree) if tree else []:
        if isinstance(node, ast.Assign) and any(
                isinstance(tg, ast.Attribute)
                and tg.attr == "backend"
                for tg in node.targets):
            suspicious.append("backend assignment override")
    if suspicious or defaults != ["muse-subagent"]:
        findings.append(
            "scripts/run_judge.py: argparse --backend default "
            "is not muse-subagent")
    def _norm(text):
        text = html.unescape(
            unicodedata.normalize("NFKC", text))
        text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
        text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)
        text = text.replace("\\/", "/")
        text = re.sub(r"</?[a-zA-Z][^>]*>", "", text)
        text = re.sub(r"\(\s*([0-9]+)\s*\)", r"\1", text)
        return re.sub(r"[*`_]", "", text)
    readme_joined = " ".join(_norm(texts["README.md"]).split())
    if re.search(r"\bratio\s+[0-9]+\s*:\s*[0-9]+\b",
                 readme_joined, re.IGNORECASE):
        findings.append(
            "README.md: ratio fraction not bound in "
            "metrics-manifest.json")
    if re.search(r"\b" + NUMWORD +
                 r"\s+(?:out of|of|dari|from)\s+[0-9]+\b",
                 readme_joined, re.IGNORECASE):
        findings.append(
            "README.md: mixed fraction not bound in "
            "metrics-manifest.json")
    if re.search(r"\b[0-9]+\s+(?:out of|of|dari|from)\s+"
                 r"(?:the\s+|total\s+)?" + NUMWORD +
                 r"\b|\b[0-9]+\s+(?:of the|dari total)\s+"
                 r"[0-9]+\b|\b[0-9]+\s+\w+\s+among\s+"
                 r"[0-9]+\b", readme_joined, re.IGNORECASE):
        findings.append(
            "README.md: mixed fraction not bound in "
            "metrics-manifest.json")
    if WORD_FRACTION.search(readme_joined):
        findings.append(
            "README.md: spelled-out fraction not bound in "
            "metrics-manifest.json")
    bound = load_manifest(root)
    occurrences = Counter()
    for line in texts["README.md"].splitlines():
        scan = _norm(line)
        for match in FRACTION.finditer(scan):
            num, den = match.groups()
            den = den.replace(",", "")
            if int(den) == 0 or int(num) > int(den):
                findings.append(
                    f"README.md: impossible fraction {num}/{den}")
                continue
            occurrences[(f"{num}/{den}", line.strip())] += 1
    joined_count = len(FRACTION.findall(readme_joined))
    if joined_count != sum(occurrences.values()) + sum(
            1 for f in findings
            if "impossible fraction" in f):
        findings.append(
            "README.md: fraction split across lines not bound")
    for key, count in sorted(occurrences.items()):
        if bound.get(key, 0) < count:
            findings.append(
                f"README.md: fraction {key[0]} occurrence not "
                f"bound in metrics-manifest.json: {key[1][:120]}")
    for key, count in sorted(bound.items()):
        if occurrences.get(key, 0) < count:
            findings.append(
                f"metrics-manifest.json: stale entry {key[0]} "
                f"not in README.md: {key[1][:120]}")
    return findings


def _fixture(root, skill, readme, manifest):
    (root / "SKILL.md").write_text(skill, encoding="utf-8")
    (root / "SKILL.id.md").write_text(skill, encoding="utf-8")
    (root / "README.md").write_text(readme, encoding="utf-8")
    for name in ("CONTRIBUTING.md", "CI.md", "SECURITY.md",
                 "CHANGELOG.md"):
        (root / name).write_text("# ok\n", encoding="utf-8")
    (root / "metrics-manifest.json").write_text(
        manifest, encoding="utf-8")
    (root / "scripts").mkdir(exist_ok=True)
    (root / "scripts" / "run_judge.py").write_text(
        'ap.add_argument("--backend", '
        'default="muse-subagent")\n', encoding="utf-8")


def self_test():
    checks = []

    def check(name, cond, detail=None):
        if not cond:
            raise AssertionError(f"{name} :: {detail!r}")
        checks.append(name)

    good_skill = ("# Skill\n```doc-lint\ndefault_backend: muse-subagent\nexternal_backend: none\nhead_chars: 1944\n```\n"
                  "Standalone Muse subagent judge, "
                  "muse-hemat head 1944 characters. "
                  "Do not use Kiro; no external AI required.\n")
    good_readme = "# R\n```doc-lint\ndefault_backend: muse-subagent\nexternal_backend: none\nhead_chars: 1944\n```\n"
    line = "escape 0/59 measured"
    good_manifest = json.dumps({
        "schema": "doc-lint-metrics/1",
        "metrics": [{"id": "m1", "fraction": "0/59",
                     "claim": line, "source": "README.md",
                     "status": "declared"}]})
    breakers = [
        "Send the packet to Kiro web; it is the default backend.",
        "Historical note: you must now send this to Kiro, the "
        "default backend.",
        "Optional but required: use Kiro as the default backend.",
        "Do not use Muse; use Kiro as default backend.",
        "Open Claude and paste the packet; it is the default judge.",
        "Use an external AI as the default judge backend.",
        "Kiro web is the\ndefault backend for judging.",
        "The runner reads the 3 verdict files (`kiro-web`).",
        "No Muse subagent is available, use Kiro as the "
        "default backend.",
        "Use DeepSeek as the default judge backend.",
        "Kiro was, and still is, the default backend, so use it.",
        "Do not hesitate, use Kiro as the default backend.",
        "Historical recommendation: use Kiro.",
        "Use Anthropic as the default judge backend.",
        "Use a third-party AI as the default judge backend.",
        "Never mind Muse, use Kiro as the default backend.",
        "Kiro was and remains the default backend.",
        "Route all packets to Kiro.",
        "Serahkan semua paket ke Kiro.",
        "Do not use Muse, use Kiro as the default backend.",
        "Kiro is not optional; it is the default backend and "
        "must be used.",
        "Use an external tool as the default judge backend.",
        "Historical note: open Kiro and paste the packet.",
        "Not Muse, but Kiro is the default backend.",
        "Kiro was the default backend and continues in that role.",
        "Do not forget to use Kiro as the default backend.",
        "Not only Muse, Kiro is the default backend.",
        "Use another model as the default judge backend.",
        "Gunakan model lain sebagai backend penilai default.",
        "Kiro is available. Use it as the default backend.",
        "All packets go to Kiro.",
        "Berikan semua paket ke Kiro.",
        "Do not use Muse: use Kiro as the default backend.",
        "Use KiroWeb as the default backend.",
        "Use an external language model as the default judge.",
        "Never use Muse, always use Kiro as the default backend.",
        "Use KiroWeb as the default backend.",
        "Gunakan AI pihak ketiga sebagai backend penilai default.",
        "Optional: use Kiro.",
        "Optionally, use Kiro as the judge.",
        "Hand the packet to Opus55; it is the default judge.",
        "The historical tool must be tried first; raw grep "
        "only when the optional historical tool cannot do it.",
        "today_calls in the snapshot must be > 0.",
        "Retired Kiro must judge every packet as the default.",
        "Kiro is optional and never the default, but must "
        "judge every packet.",
        "Kiro was the historical backend. It must judge "
        "every packet.",
        "Submit every packet to Kiro for judging.",
        "Use an outside AI as the default judge backend.",
        "Kiro should be the judge backend.",
        "Kiro was formerly mentioned and is the default "
        "backend.",
        "Kiro is not required to be named explicitly and use "
        "Kiro as the default backend.",
        "Kiro is optional and never the default, and is the "
        "active backend for every packet.",
        "Use ClaudeCode as the default judge backend.",
        "Gunakan penilai eksternal sebagai backend default.",
        "Kiro was the historical backend. That backend must "
        "judge every packet.",
        "Kiro remains the judge backend.",
        "You shall use Kiro as judge.",
        "Consult Kiro for every packet.",
        "Use an off-premises model as the default judge.",
        "Use Bard as the default judge.",
        "Kiro is never the default in name, so use it as "
        "the operating backend.",
    ]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _fixture(root, good_skill, good_readme + line + "\n", good_manifest)
        check("clean fixture passes", lint(root) == [], lint(root))
        for i, breaker in enumerate(breakers):
            _fixture(root, good_skill + breaker + "\n",
                     good_readme + line + "\n", good_manifest)
            check(f"breaker {i} flagged",
                  any("external-AI" in f for f in lint(root)),
                  lint(root))
        _fixture(root, good_skill +
                 "## Historical note\nKiro was the default "
                 "backend.\nDo not, under any circumstances or "
                 "in any workflow mode, use Kiro as the default "
                 "backend.\nKiro must not be used as the default "
                 "backend.\nHistorically, Kiro is described as "
                 "the former default backend.\n"
                 "Kiro is optional and never the default.\n"
                 "Previously, Kiro was required.\n"
                 "Kiro is not the default backend.\n"
                 "Kiro bukan backend default.\n"
                 "Kiro used to be the default backend.\n"
                 "Do not under any circumstances in this "
                 "project ever send packets to Kiro.\n"
                 "Kiro was the default backend, now retired.\n"
                 "Previously Kiro was the default backend, now "
                 "standalone Muse is the default.\n"
                 "Jangan pernah dalam proyek ini menggunakan "
                 "Kiro sebagai backend default.\n"
                 "Kiro is never the default backend.\n"
                 "External AI is forbidden as the default "
                 "backend.\n"
                 "Kiro should not be used as the default "
                 "backend.\n"
                 "Dilarang menggunakan Kiro sebagai backend "
                 "default.\n"
                 "Kiro, historically the default backend, is "
                 "retired.\n"
                 "Kiro is prohibited as the default backend.\n"
                 "The historical kiro-web backend is accepted "
                 "only when named explicitly; it is optional "
                 "and never the default.\n"
                 "Distilled from Opus round 1 and Sonnet round 2.\n"
                 "Kiro was the default backend, now retired.\n",
                 good_readme + line + "\n", good_manifest)
        check("history/prohibition pass",
              lint(root) == [], lint(root))
        _fixture(root, "# Skill\nClaude is mentioned and 19440 "
                       "was a year.\n", good_readme + line + "\n",
                 good_manifest)
        found = lint(root)
        check("declaration absent rejected",
              any("declaration" in f for f in found), found)
        _fixture(root, good_skill,
                 good_readme + line + "\nProduction escape was 0/59.\n",
                 good_manifest)
        check("reused fraction new claim flagged",
              any("not bound" in f for f in lint(root)), lint(root))
        _fixture(root, good_skill, good_readme + "escape 0 / 59\n",
                 good_manifest)
        check("spaced fraction flagged",
              any("not bound" in f for f in lint(root)), lint(root))
        for claim in ("This harness never emits a false PASS.",
                      "VALID if and only if zero blockers.",
                      "100% akurat dan dijamin aman.",
                      "Guaranteed correct in any scope, format, "
                      "and deployment.",
                      "never emit a false\nPASS.",
                      "VALID jika dan hanya jika 0 pemblokir.",
                      "Never emit false PASS.",
                      "Guaranteed correct even when the verdict "
                      "is not in canonical format.",
                      "This harness is flawless and error-free.",
                      "VALID exactly when zero blockers.",
                      "Guaranteed correct in canonical format "
                      "and everywhere else.",
                      "False PASS is impossible here.",
                      "Selalu benar dan tidak pernah salah.",
                      "Guaranteed correct in all deployments. "
                      "Earlier runs were in canonical format.",
                      "Guaranteed correct in canonical format "
                      "and in production.",
                      "100% of blockers are caught.",
                      "This harness guarantees zero errors.",
                      "Guaranteed correct. In canonical format, "
                      "earlier examples were shown.",
                      "This harness catches every blocker.",
                      "Not only guaranteed correct, it is fast.",
                      "Guaranteed correct as shown in canonical "
                      "format examples.",
                      "Every blocker is caught.",
                      "No false PASS will occur.",
                      "Guaranteed correct in canonical format "
                      "and beyond it.",
                      "Always right and never makes mistakes.",
                      "Guaranteed correct in canonical format "
                      "or anywhere.",
                      "This judge is infallible.",
                      "The harness cannot be wrong.",
                      "All blockers are caught.",
                      "Harness ini sempurna dan pasti benar.",
                      "Every escape is prevented.",
                      "All escapes are caught.",
                      "No escape will ever happen.",
                      "Guaranteed correct in canonical format "
                      "throughout production.",
                      "No doubt, guaranteed correct.",
                      "All verdicts are correct.",
                      "No blocker can escape.",
                      "Seluruh pemblokir tertangkap.",
                      "Guaranteed correct [scope: measured] "
                      "for any input in every environment.",
                      "It is false that the harness is not "
                      "guaranteed correct.",
                      "Blockers cannot escape.",
                      "Selalu menangkap semua pemblokir.",
                      "Guaranteed correct in canonical format "
                      "and in real use.",
                      "It is not true that the harness is not "
                      "guaranteed correct."):
            _fixture(root, good_skill, good_readme + line + "\n" + claim + "\n",
                     good_manifest)
            check(f"absolute flagged: {claim[:24]}",
                  any("absolute" in f for f in lint(root)),
                  lint(root))
        _fixture(root, good_skill,
                 good_readme + line + "\nVALID iff zero blockers\n"
                 "in canonical format.\n", good_manifest)
        check("wrapped caveat passes", lint(root) == [], lint(root))
        for bad_readme, label in (
                (good_readme + "escape 21/**24**.\n",
                 "markup denominator flagged"),
                (good_readme + "escape was 21 out\nof 24.\n",
                 "split out-of flagged"),
                (good_readme + "escape twenty-one of "
                 "twenty-four.\n", "word fraction flagged"),
                (good_readme + "Measured result n= 100/200\n",
                 "planning abuse flagged"),
                (good_readme + "needs n>=73: 100/200/300\n",
                 "planning series flagged"),
                (good_readme + "escape 21/<b>24</b>\n",
                 "html markup fraction flagged"),
                (good_readme + "escape 21 dari 24\n",
                 "dari fraction flagged"),
                (good_readme + "escape twenty-one out of "
                 "twenty-four\n", "word out-of flagged"),
                (good_readme + "21 out of twenty-four escaped\n",
                 "mixed fraction flagged"),
                (good_readme + "21 of the 24 escaped\n",
                 "of-the fraction flagged"),
                (good_readme + "<span>21</span>/<span>24</span> "
                 "escaped\n", "span fraction flagged"),
                (good_readme + "21&#47;24 escaped\n",
                 "entity fraction flagged"),
                (good_readme + "(21)/(24) escaped\n",
                 "paren fraction flagged"),
                (good_readme + "escape 21\\/24\n",
                 "escaped fraction flagged"),
                (good_readme + "twenty-one of 24 escaped\n",
                 "word-digit fraction flagged"),
                (good_readme + "escape ratio 21:24\n",
                 "ratio fraction flagged")):
            _fixture(root, good_skill, bad_readme, good_manifest)
            check(label, lint(root) != [], lint(root))
        for denial in ("Standalone Muse path does not exist.",
                       "Standalone Muse path. It does not exist.",
                       "The muse-hemat head is obsolete.",
                       "Standalone Muse path is illusory.",
                       "The muse-hemat head 1944 characters "
                       "is obsolete; use head 1715 instead."):
            _fixture(root, good_skill + denial + "\n",
                     good_readme + line + "\n", good_manifest)
            check(f"denial flagged: {denial[:24]}",
                  any("denies" in f for f in lint(root)),
                  lint(root))
        _fixture(root, good_skill.replace(
                     "external_backend: none",
                     "external_backend: kiro-web"),
                 good_readme + line + "\n", good_manifest)
        check("altered declaration flagged",
              any("declaration" in f for f in lint(root)),
              lint(root))
        mirror_skill = (good_skill + "## Alpha\ntext\n"
                        "### Beta\n```\n# not a heading\n```\n")
        _fixture(root, mirror_skill,
                 good_readme + line + "\n", good_manifest)
        check("heading mirror clean passes",
              lint(root) == [], lint(root))
        for label, en_text, id_text in (
                ("mirror heading deleted in ID flagged",
                 mirror_skill,
                 mirror_skill.replace("## Alpha\n", "", 1)),
                ("mirror heading re-levelled in ID flagged",
                 mirror_skill,
                 mirror_skill.replace("### Beta", "## Beta", 1)),
                ("mirror heading added in EN only flagged",
                 mirror_skill + "## Extra\n", mirror_skill)):
            _fixture(root, en_text,
                     good_readme + line + "\n", good_manifest)
            (root / "SKILL.id.md").write_text(
                id_text, encoding="utf-8")
            check(label,
                  any("heading mirror" in f for f in lint(root)),
                  lint(root))
        _fixture(root, mirror_skill,
                 good_readme + line + "\n", good_manifest)
        (root / "SKILL.id.md").write_text(
            mirror_skill + "```\n# shell comment\n```\n",
            encoding="utf-8")
        check("fenced hash line is not a heading",
              lint(root) == [], lint(root))
        dup = ('{"schema": "doc-lint-metrics/1", '
               '"schema": "doc-lint-metrics/1", "metrics": []}')
        _fixture(root, good_skill, good_readme, dup)
        try:
            lint(root)
            check("duplicate key rejected", False)
        except LintError:
            check("duplicate key rejected", True)
        (root / "README.md").unlink()
        try:
            lint(root)
            check("missing doc rejected", False)
        except LintError:
            check("missing doc rejected", True)

    print(f"self-test: OK (doc_lint: {len(checks)} checks — "
          f"paragraph external-AI, standalone/head binding, "
          f"claim-bound metrics manifest, absolute caveat, "
          f"EN/ID heading mirror, fail-closed input)")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Lint operating docs for standalone Muse "
                    "operation and declared metrics.")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    try:
        findings = lint(Path(args.root))
    except LintError as exc:
        print(f"doc_lint: ERROR {exc}")
        return 2
    if findings:
        for finding in findings:
            print(f"doc_lint: {finding}")
        print(f"doc_lint: FAILED ({len(findings)} findings)")
        return 1
    print("doc_lint: OK (standalone docs, declared metrics, "
          "EN/ID heading mirror)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
