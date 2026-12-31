#!/usr/bin/env python3
"""Telemetri banding (appeal) metadata-only, fail-closed.

Every finding judge that dibanding produce one event that
Only contains metadata structured — no code raw, path,
identifier, literal, or text free that may enter:

  {
    "schema": "appeal-telemetry/1",
    "manifest_id_hash": "<sha256 64 hex>",
    "criterion_id": "K-CODE-01",
    "severity": "blocker|major|minor|info",
    "confidence": 0.0..1.0,
    "locus_verified": true|false,
    "overturned": true|false,
    "override_reason": "FALSE_LOCUS|INTENTIONAL_PATTERN|"
                       "AMBIGUOUS_SPEC|STALE_RULE|null",
    "ast_summary": {
      "language": "<enum>", "node_type": "<enum>",
      "span_len": int, "file_role": "<enum>"
    }
  }

``criterion_id`` must ``K-XXX-NN``/``K-XXX-YYY-NN`` with
segment from allowlist domain criterion and tail exactly two digit
(pattern free is channel PII name/date/telepon).
Validation reject (fail-closed, not cleaning silent-silent):
field not known/missing, string outside enum/pattern, string that
shaped path/code/identifier/literal/PII, number bool/NaN/outside
range, and override_reason that not consistent with
overturned. Aggregation v1: rate overturn Among APPEAL per criterion_id +
interval Wilson 95% — not rate false-blocker (no
denominator all finding in v1; see schema v2 below).

Schema v2 (``appeal-telemetry/2``): one event per FINDING (not
per appeal) so that denominator all finding recorded, including
that not dibanding. Field additional: ``appealed``,
``adjudicator_independent``, ``appeal_friction_bucket``, audit
random on finding non-appeal (``audit_selected`` +
``audit_probability`` recorded + ``audit_false_blocker``),
``post_override_outcome`` separate from decision overturn, and
anti-fingerprint: ``confidence_bucket``/``span_bucket`` (not
value precision), ``finding_id_hmac`` must schema
``HMAC_SHA256_SALTED`` + ``salt_epoch`` (rotation salt; no
id manifest together for linkage cross finding). Aggregation v2:
propensity appeal per strata criterion from denominator, IPW
Hajek ter-cap with ESS and check positivity, estimator combined
berbasis audit non-appeal, sensitivitas MNAR (grid odds-ratio +
limit worst-case), outcome pasca-override, and suppression sel
small (criterion n<10 and count <5 not diterbitkan; total
follow disupresi if exists sel tersupresi so that cannot
in-differencing).

Konsumsi canonical (ortogonal, advisory): event v2 must
``canonical_status`` enum closed OK|PARSE_FAIL|INCONSISTENT|
NOT_RUN, copied produsen from ``canonical.status`` run log
(NOT_RUN = run without mode canonical). Status non-OK = abstain:
finding not stand as blocker, become appeal/audit on
finding that rejected and event dikeluarkan from denominator
estimator false-blocker (reported separate as count
non-OK ter-suppression, never in-pool per criterion).
Mixture OK+NOT_RUN in one aggregation rejected (two parser,
estimand different; aggregation per mode), so pula NOT_RUN+non-OK:
non-OK prove canonical way, NOT_RUN state not. Module this not mengimpor
path decision and not mengeluarkan verdict any:
overturned is label telemetri, not mutation verdict, and
cannot raise verdict that is lowered konjungsi
canonical/refute in run_judge.

Usage:
  python3 appeal_telemetry.py validate events.jsonl
  python3 appeal_telemetry.py aggregate events.jsonl
  python3 appeal_telemetry.py --self-test

Code exit: 0 valid; 1 file cannot read; 2 event broken
(no aggregation partial that diterbitkan).
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

SCHEMA = "appeal-telemetry/1"
SEVERITIES = ("blocker", "major", "minor", "info")
OVERRIDE_REASONS = ("FALSE_LOCUS", "INTENTIONAL_PATTERN",
                    "AMBIGUOUS_SPEC", "STALE_RULE")
LANGUAGES = ("python", "javascript", "typescript", "go", "rust",
             "java", "c", "cpp", "shell", "yaml", "json",
             "markdown", "other")
NODE_TYPES = ("function", "call", "assignment", "branch", "loop",
              "return", "import", "class", "expression",
              "statement", "declaration", "other")
FILE_ROLES = ("source", "test", "config", "docs", "build",
              "fixture", "other")
FLAG_RATE = 0.05
WILSON_Z = 1.959963984540054  # z 97,5% normal baku
MAX_SPAN_LEN = 100_000
MAX_LINE_BYTES = 4096
MAX_EVENTS = 1_000_000
MAX_INPUT_BYTES = 256 * 1024 * 1024
MAX_BLANK_LINES = 10_000
_FIELDS = {"schema", "manifest_id_hash", "criterion_id",
           "severity", "confidence", "locus_verified",
           "overturned", "override_reason", "ast_summary"}
_AST_FIELDS = {"language", "node_type", "span_len", "file_role"}
# criterion_id is channel PII if pattern loose (name+date
# born "JOHN-DOE-19800101" / number telepon pass pattern letter
# large free). Therefore segment middle MUST from allowlist
# domain criterion that known (rubric + profile), maksimal two
# segment, and tail exactly two digit: K-XXX-NN / K-XXX-YYY-NN.
# Criterion domain new = change schema explicit (add
# segment in here), same like enum closed other in file this.
CRITERION_SEGMENTS = frozenset({
    "AGG", "API", "CODE", "COMPAT", "CONF", "DATA", "DEP",
    "DIFF", "DOC", "ERR", "EXC", "FMT", "GEN", "GOLD", "LIMIT",
    "MCP", "MID", "NAT", "PY", "REPRO", "ROUTE", "SCOPE", "SEC",
    "SRC", "STYLE", "TEST", "TRACE", "TYPE",
})
_CRITERION_RE = re.compile(r"^K-([A-Z]{2,6})(?:-([A-Z]{2,6}))?"
                           r"-([0-9]{2})$")
_HASH_RE = re.compile(r"^[0-9a-f]{64}$")

# --- Schema v2 ---
SCHEMA_V2 = "appeal-telemetry/2"
HASH_SCHEME_V2 = "HMAC_SHA256_SALTED"
CONFIDENCE_BUCKETS = ("LT_0_50", "0_50_0_70", "0_70_0_85",
                      "0_85_0_95", "GE_0_95")
SPAN_BUCKETS = ("1_9", "10_49", "50_199", "200_999", "GE_1000")
FRICTION_BUCKETS = ("LOW", "MEDIUM", "HIGH")
POST_OVERRIDE_OUTCOMES = ("NONE_OBSERVED", "DEFECT_ESCAPED",
                          "REVERTED", "INCIDENT", "UNKNOWN")
# Status parser canonical JUDGE-OUT/1 per run (canonical.status in
# run log); NOT_RUN = run without mode canonical (parser old only).
KANONIS_STATUSES = ("OK", "PARSE_FAIL", "INCONSISTENT", "NOT_RUN")
KANONIS_NON_OK = ("PARSE_FAIL", "INCONSISTENT")
SMALL_CELL_N = 10        # criterion below this disupresi
SMALL_COUNT = 5          # count category below this null
WEIGHT_CAP = 20.0        # cap weight IPW/audit
POSITIVITY_MIN = 0.05    # = 1/WEIGHT_CAP, selaras cap weight
AUDIT_PROB_MIN = 0.05    # = 1/WEIGHT_CAP: weight audit not ter-cap
ESS_MIN = 10.0           # below this estimator disupresi
MNAR_GAMMAS = (0.25, 0.5, 1.0, 2.0, 4.0)
_FIELDS_V2 = {"schema", "finding_id_hmac", "hash_scheme",
              "salt_epoch", "criterion_id", "severity",
              "confidence_bucket", "locus_verified", "appealed",
              "overturned", "override_reason",
              "adjudicator_independent", "appeal_friction_bucket",
              "audit_selected", "audit_probability",
              "audit_false_blocker", "post_override_outcome",
              "kanonis_status", "ast_summary"}
_AST_FIELDS_V2 = {"language", "node_type", "span_bucket",
                  "file_role"}
# Form that never may appear in string which also:
# path, code, literal berkutip, email/PII, whitespace text free.
_FORBIDDEN_SUBSTRINGS = ("/", "\\", " ", "\t", "\n", "\r", "(",
                         ")", "{", "}", "[", "]", ";", "=", "<",
                         ">", "'", '"', "`", "@", ":", ".", ",",
                         "#", "$", "%", "^", "&", "*", "+", "|",
                         "~", "!", "?")


class TelemetryError(Exception):
    """Event/file broken: reject its entire, do not terbitkan
    aggregation partial that visible valid."""


def _check_string_clean(value, field):
    if not isinstance(value, str) or not value:
        raise TelemetryError(f"{field} must string not-empty")
    if len(value) > 64:
        raise TelemetryError(f"{field} exceed 64 character")
    for bad in _FORBIDDEN_SUBSTRINGS:
        if bad in value:
            raise TelemetryError(
                f"{field} contain character terlarang {bad!r} "
                "(path/code/literal/text free must not enter)")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise TelemetryError(f"{field} contain character control")
    return value


def validate_event(obj):
    """Validation one event; return obj normalized (copy
    field exactly schema) or angkat TelemetryError."""
    if not isinstance(obj, dict):
        raise TelemetryError("event must object JSON")
    if set(obj) != _FIELDS:
        raise TelemetryError(
            "field event must exactly schema "
            f"({len(obj)} field accepted; name field not "
            "known not in-echo so that PII that rejected "
            "not enter log)")
    if obj["schema"] != SCHEMA:
        raise TelemetryError(f"schema must {SCHEMA!r}")
    manifest_hash = _check_string_clean(obj["manifest_id_hash"],
                                        "manifest_id_hash")
    if not _HASH_RE.match(manifest_hash):
        raise TelemetryError(
            "manifest_id_hash must sha256 64 hex small "
            "(id raw must not enter)")
    criterion = _check_string_clean(obj["criterion_id"],
                                    "criterion_id")
    match = _CRITERION_RE.match(criterion)
    if not match or any(
            seg is not None and seg not in CRITERION_SEGMENTS
            for seg in match.groups()[:2]):
        raise TelemetryError(
            "criterion_id must K-XXX-NN with segment from "
            "allowlist domain criterion and tail two digit "
            "(name/date/telepon/identifier free rejected)")
    severity = _check_string_clean(obj["severity"], "severity")
    if severity not in SEVERITIES:
        raise TelemetryError(f"severity must wrong one {SEVERITIES}")
    confidence = obj["confidence"]
    if not isinstance(confidence, (int, float)) \
            or isinstance(confidence, bool):
        raise TelemetryError("confidence must number finite 0..1")
    try:
        confidence = float(confidence)
    except OverflowError:  # integer giant, not traceback
        raise TelemetryError("confidence must number finite 0..1")
    if not math.isfinite(confidence) \
            or not 0.0 <= confidence <= 1.0:
        raise TelemetryError("confidence must number finite 0..1")
    if round(confidence, 3) != confidence:
        raise TelemetryError(
            "confidence must maksimal 3 desimal "
            "(precision berlebih is channel steganografi)")
    for field in ("locus_verified", "overturned"):
        if not isinstance(obj[field], bool):
            raise TelemetryError(f"{field} must bool exactly")
    reason = obj["override_reason"]
    if obj["overturned"]:
        if reason not in OVERRIDE_REASONS:
            raise TelemetryError(
                "overturned=true must override_reason wrong one "
                f"{OVERRIDE_REASONS}")
    elif reason is not None:
        raise TelemetryError(
            "overturned=false must override_reason null "
            "(reason without overturn is data inkonsisten)")
    ast = obj["ast_summary"]
    if not isinstance(ast, dict) or set(ast) != _AST_FIELDS:
        raise TelemetryError(
            f"ast_summary must object berfield exactly "
            f"{sorted(_AST_FIELDS)}")
    language = _check_string_clean(ast["language"],
                                   "ast_summary.language")
    if language not in LANGUAGES:
        raise TelemetryError(
            f"ast_summary.language must wrong one {LANGUAGES}")
    node_type = _check_string_clean(ast["node_type"],
                                    "ast_summary.node_type")
    if node_type not in NODE_TYPES:
        raise TelemetryError(
            f"ast_summary.node_type must wrong one {NODE_TYPES}")
    span_len = ast["span_len"]
    if not isinstance(span_len, int) or isinstance(span_len, bool) \
            or not 1 <= span_len <= MAX_SPAN_LEN:
        raise TelemetryError(
            f"ast_summary.span_len must int 1..{MAX_SPAN_LEN}")
    file_role = _check_string_clean(ast["file_role"],
                                    "ast_summary.file_role")
    if file_role not in FILE_ROLES:
        raise TelemetryError(
            f"ast_summary.file_role must wrong one {FILE_ROLES}")
    return {
        "schema": SCHEMA,
        "manifest_id_hash": manifest_hash,
        "criterion_id": criterion,
        "severity": severity,
        "confidence": confidence,
        "locus_verified": obj["locus_verified"],
        "overturned": obj["overturned"],
        "override_reason": reason,
        "ast_summary": {"language": language,
                        "node_type": node_type,
                        "span_len": span_len,
                        "file_role": file_role},
    }


def parse_events_text(text):
    """Parse JSONL strict: line empty skipped; line broken,
    key duplicate, constant NaN, or line kegedean reject
    ENTIRE file with number line (without aggregation partial)."""
    if not isinstance(text, str):
        raise TelemetryError("input must text")
    events = []
    seen_pairs = set()
    blanks = 0
    # Only \n separator line: splitlines() also memisah at
    # vertical-tab/form-feed/U+2028 and mengamplifikasi segment
    # pass cap line empty/memory.
    def iter_lines():
        start = 0
        while start < len(text):
            idx = text.find("\n", start)
            if idx < 0:
                yield text[start:]
                return
            yield text[start:idx]
            start = idx + 1

    for lineno, line in enumerate(iter_lines(), start=1):
        if len(line) > MAX_LINE_BYTES + 1:
            raise TelemetryError(
                f"line {lineno}: exceed cap {MAX_LINE_BYTES} byte")
        if line.endswith("\r"):
            line = line[:-1]
        try:
            line_bytes = len(line.encode("utf-8"))
        except UnicodeEncodeError:
            raise TelemetryError(
                f"line {lineno}: text not UTF-8 valid "
                "(lone surrogate rejected)")
        if line_bytes > MAX_LINE_BYTES:
            raise TelemetryError(
                f"line {lineno}: exceed cap {MAX_LINE_BYTES} byte")
        if not line.strip():
            blanks += 1
            if blanks > MAX_BLANK_LINES:
                raise TelemetryError(
                    "line empty exceed cap "
                    f"{MAX_BLANK_LINES}")
            continue
        if len(events) >= MAX_EVENTS:
            raise TelemetryError(
                f"exceed cap {MAX_EVENTS} event")

        def no_duplicates(pairs, _lineno=lineno):
            obj = {}
            for k, v in pairs:
                if k in obj:
                    raise TelemetryError(
                        f"line {_lineno}: key JSON duplicate "
                        "(name key not in-echo)")
                obj[k] = v
            return obj

        def no_constant(name, _lineno=lineno):
            raise TelemetryError(
                f"line {_lineno}: constant JSON terlarang {name}")

        try:
            raw = json.loads(line, object_pairs_hook=no_duplicates,
                             parse_constant=no_constant)
        except TelemetryError:
            raise
        except (ValueError, RecursionError):
            raise TelemetryError(f"line {lineno}: not JSON valid")
        schema = raw.get("schema") if isinstance(raw, dict) else None
        try:
            if schema == SCHEMA_V2:
                event = validate_event_v2(raw)
            else:
                event = validate_event(raw)
        except TelemetryError as exc:
            raise TelemetryError(f"line {lineno}: {exc}")
        if events and event["schema"] != events[0]["schema"]:
            raise TelemetryError(
                f"line {lineno}: schema mixture v1/v2 in "
                "one file rejected (estimand different)")
        if event["schema"] == SCHEMA_V2:
            pair = (event["finding_id_hmac"],)
        else:
            pair = (event["manifest_id_hash"],
                    event["criterion_id"])
        if pair in seen_pairs:
            raise TelemetryError(
                f"line {lineno}: event duplicate "
                "(hash not in-echo)")
        seen_pairs.add(pair)
        events.append(event)
    return events


def wilson_interval(k, n, z=WILSON_Z):
    """Interval Wilson for k from n. n=0 -> (None, None).
    k,n in-cap MAX_EVENTS (cap event that equal to aggregation):
    integer giant rejected TelemetryError tidy, not
    OverflowError when k/n dikonversi to float."""
    if not isinstance(k, int) or isinstance(k, bool) \
            or not isinstance(n, int) or isinstance(n, bool) \
            or k < 0 or n < 0 or k > n or n > MAX_EVENTS:
        raise TelemetryError(
            f"wilson must int 0 <= k <= n <= {MAX_EVENTS}")
    if not isinstance(z, (int, float)) or isinstance(z, bool):
        raise TelemetryError("wilson z must number finite > 0")
    try:
        z = float(z)
    except OverflowError:
        raise TelemetryError("wilson z must number finite > 0")
    if not math.isfinite(z) or z <= 0:
        raise TelemetryError("wilson z must number finite > 0")
    if n == 0:
        return (None, None)
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n
                         + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def aggregate(events):
    """Aggregation overturn per criterion. Event is validated repeat in
    here so that caller API cannot pass validation file.
    Sequence output deterministic (criterion_id sorted)."""
    if not isinstance(events, (list, tuple)):
        raise TelemetryError("events must list/tuple event")
    if len(events) > MAX_EVENTS:
        raise TelemetryError(
            f"exceed cap {MAX_EVENTS} event")
    validated = [validate_event(e) for e in events]
    seen_pairs = set()
    for e in validated:
        pair = (e["manifest_id_hash"], e["criterion_id"])
        if pair in seen_pairs:
            raise TelemetryError(
                "event duplicate (manifest_id_hash, criterion_id) "
                f"{pair[1]}: replay event that same must not "
                "mengencerkan rate overturn")
        seen_pairs.add(pair)
    per = {}
    reasons = {r: 0 for r in OVERRIDE_REASONS}
    for e in validated:
        slot = per.setdefault(e["criterion_id"],
                              {"n": 0, "overturned": 0})
        slot["n"] += 1
        if e["overturned"]:
            slot["overturned"] += 1
            reasons[e["override_reason"]] += 1
    criteria = []
    suppressed = 0
    for criterion in sorted(per):
        n = per[criterion]["n"]
        k = per[criterion]["overturned"]
        if n < SMALL_CELL_N or 0 < k < SMALL_COUNT \
                or 0 < n - k < SMALL_COUNT:
            suppressed += 1
            criteria.append({"criterion_id": criterion,
                             "suppressed_small_cell": True})
            continue
        rate = k / n
        low, high = wilson_interval(k, n)
        criteria.append({
            "criterion_id": criterion,
            "suppressed_small_cell": False,
            "n": n,
            "overturned": k,
            "overturn_rate": round(rate, 6),
            "wilson95_low": round(low, 6),
            "wilson95_high": round(high, 6),
            "flagged": rate > FLAG_RATE,
            "flag_strong": low > FLAG_RATE,
            "low_n": n < 20,
        })
    total_n = len(validated)
    total_k = sum(v["overturned"] for v in per.values())
    guard = suppressed > 0
    return {
        "schema": "appeal-telemetry-aggregate/1.1",
        "estimand": ("overturn Among APPEAL that enter; "
                     "not rate false-blocker all finding "
                     "(v1 not have denominator)"),
        "total_events": None if guard else total_n,
        "total_overturned": None if guard else total_k,
        "overall_overturn_rate": (
            None if guard or not total_n
            else round(total_k / total_n, 6)),
        "suppressed_differencing_guard": guard,
        "n_suppressed_criteria": suppressed,
        "small_cell_threshold": SMALL_CELL_N,
        "flag_threshold": FLAG_RATE,
        "criteria": criteria,
        "flagged_criteria": [c["criterion_id"] for c in criteria
                             if c.get("flagged")],
        "n_suppressed_flag_unknown": suppressed,
        "override_reasons": (
            {k: None for k in reasons}
            if guard or any(0 < v < SMALL_COUNT
                            for v in reasons.values())
            else dict(reasons)),
    }


def _check_criterion(value):
    criterion = _check_string_clean(value, "criterion_id")
    match = _CRITERION_RE.match(criterion)
    if not match or any(
            seg is not None and seg not in CRITERION_SEGMENTS
            for seg in match.groups()[:2]):
        raise TelemetryError(
            "criterion_id must K-XXX-NN with segment from "
            "allowlist domain criterion and tail two digit")
    return criterion


def validate_event_v2(obj):
    """Validation event v2 (one per finding, denominator full).

    Consistency fail-closed: non-appeal must not have
    overturn/reason/adjudikator/outcome; appeal must its third;
    audit only on non-appeal with probabilitas recorded
    >= AUDIT_PROB_MIN (positivity) and label bool; outcome
    pasca-override must for overturn (UNKNOWN if not yet
    observed) and terlarang besides that."""
    if not isinstance(obj, dict):
        raise TelemetryError("event must object JSON")
    if set(obj) != _FIELDS_V2:
        raise TelemetryError(
            "field event v2 must exactly schema "
            f"({len(obj)} field accepted; name field not "
            "known not in-echo)")
    if obj["schema"] != SCHEMA_V2:
        raise TelemetryError(f"schema must {SCHEMA_V2!r}")
    finding = _check_string_clean(obj["finding_id_hmac"],
                                  "finding_id_hmac")
    if not _HASH_RE.match(finding):
        raise TelemetryError(
            "finding_id_hmac must 64 hex small (id raw "
            "must not enter)")
    if obj["hash_scheme"] != HASH_SCHEME_V2:
        raise TelemetryError(
            f"hash_scheme must {HASH_SCHEME_V2!r} (hash without "
            "salt on id tertebak can dibalik kamus)")
    epoch = obj["salt_epoch"]
    if not isinstance(epoch, int) or isinstance(epoch, bool) \
            or not 1 <= epoch <= 9999:
        raise TelemetryError("salt_epoch must int 1..9999")
    criterion = _check_criterion(obj["criterion_id"])
    severity = _check_string_clean(obj["severity"], "severity")
    if severity not in SEVERITIES:
        raise TelemetryError(f"severity must wrong one {SEVERITIES}")
    bucket = obj["confidence_bucket"]
    if bucket not in CONFIDENCE_BUCKETS:
        raise TelemetryError(
            "confidence_bucket must wrong one "
            f"{CONFIDENCE_BUCKETS} (value precision is channel "
            "fingerprint)")
    for field in ("locus_verified", "appealed", "audit_selected"):
        if not isinstance(obj[field], bool):
            raise TelemetryError(f"{field} must bool exactly")
    appealed = obj["appealed"]
    overturned = obj["overturned"]
    reason = obj["override_reason"]
    adjudicator = obj["adjudicator_independent"]
    friction = obj["appeal_friction_bucket"]
    outcome = obj["post_override_outcome"]
    if not appealed:
        if overturned is not None or reason is not None \
                or adjudicator is not None or friction is not None \
                or outcome is not None:
            raise TelemetryError(
                "non-appeal must overturned/override_reason/"
                "adjudicator_independent/appeal_friction_bucket/"
                "post_override_outcome null")
    else:
        if not isinstance(overturned, bool):
            raise TelemetryError("appeal must overturned bool")
        if not isinstance(adjudicator, bool):
            raise TelemetryError(
                "appeal must adjudicator_independent bool")
        if friction not in FRICTION_BUCKETS:
            raise TelemetryError(
                f"appeal_friction_bucket must {FRICTION_BUCKETS}")
        if overturned:
            if reason not in OVERRIDE_REASONS:
                raise TelemetryError(
                    "overturned=true must override_reason "
                    f"wrong one {OVERRIDE_REASONS}")
            if outcome not in POST_OVERRIDE_OUTCOMES:
                raise TelemetryError(
                    "overturn must post_override_outcome wrong "
                    f"one {POST_OVERRIDE_OUTCOMES} (UNKNOWN if "
                    "not yet observed; outcome separate from "
                    "decision overturn)")
        else:
            if reason is not None or outcome is not None:
                raise TelemetryError(
                    "overturned=false must override_reason and "
                    "post_override_outcome null")
    kanonis_status = obj["kanonis_status"]
    if kanonis_status not in KANONIS_STATUSES:
        raise TelemetryError(
            "canonical_status must wrong one "
            f"{KANONIS_STATUSES} (enum closed from "
            "canonical.status; text free rejected)")
    if kanonis_status in KANONIS_NON_OK and (
            appealed or obj["audit_selected"]):
        raise TelemetryError(
            "canonical_status non-OK (abstain) must not "
            "in-appeal/diaudit: no blocker stand "
            "that can in-overturn, and label overturn on "
            "run abstain must not wash verdict UNCLEAR "
            "become evidence false-blocker")
    audit_prob = obj["audit_probability"]
    audit_label = obj["audit_false_blocker"]
    if appealed:
        if obj["audit_selected"] or audit_prob is not None \
                or audit_label is not None:
            raise TelemetryError(
                "audit random only on finding non-appeal "
                "(appeal already terlabel through adjudication)")
    else:
        # Probabilitas design must recorded for ALL
        # non-appeal (not only selected) so that fraction
        # selected can diaudit toward its design.
        if not isinstance(audit_prob, (int, float)) \
                or isinstance(audit_prob, bool):
            raise TelemetryError(
                "audit_probability must number recorded for "
                "all non-appeal")
        try:
            audit_prob = float(audit_prob)
        except OverflowError:
            raise TelemetryError(
                "audit_probability must number recorded")
        if not math.isfinite(audit_prob) \
                or not AUDIT_PROB_MIN <= audit_prob <= 1.0:
            raise TelemetryError(
                f"audit_probability must {AUDIT_PROB_MIN}..1 "
                "(positivity selaras cap weight)")
        if round(audit_prob, 4) != audit_prob:
            raise TelemetryError(
                "audit_probability maksimal 4 desimal")
        if obj["audit_selected"]:
            if not isinstance(audit_label, bool):
                raise TelemetryError(
                    "audit selected must audit_false_blocker bool")
        elif audit_label is not None:
            raise TelemetryError(
                "not selected audit must audit_false_blocker "
                "null")
    ast = obj["ast_summary"]
    if not isinstance(ast, dict) or set(ast) != _AST_FIELDS_V2:
        raise TelemetryError(
            f"ast_summary v2 must field exactly "
            f"{sorted(_AST_FIELDS_V2)}")
    language = _check_string_clean(ast["language"],
                                   "ast_summary.language")
    if language not in LANGUAGES:
        raise TelemetryError(
            f"ast_summary.language must wrong one {LANGUAGES}")
    node_type = _check_string_clean(ast["node_type"],
                                    "ast_summary.node_type")
    if node_type not in NODE_TYPES:
        raise TelemetryError(
            f"ast_summary.node_type must wrong one {NODE_TYPES}")
    if ast["span_bucket"] not in SPAN_BUCKETS:
        raise TelemetryError(
            f"span_bucket must wrong one {SPAN_BUCKETS} "
            "(span_len precision is channel fingerprint)")
    file_role = _check_string_clean(ast["file_role"],
                                    "ast_summary.file_role")
    if file_role not in FILE_ROLES:
        raise TelemetryError(
            f"ast_summary.file_role must wrong one {FILE_ROLES}")
    return {
        "schema": SCHEMA_V2, "finding_id_hmac": finding,
        "hash_scheme": HASH_SCHEME_V2, "salt_epoch": epoch,
        "criterion_id": criterion, "severity": severity,
        "confidence_bucket": bucket,
        "locus_verified": obj["locus_verified"],
        "appealed": appealed, "overturned": overturned,
        "override_reason": reason,
        "adjudicator_independent": adjudicator,
        "appeal_friction_bucket": friction,
        "audit_selected": obj["audit_selected"],
        "audit_probability": audit_prob,
        "audit_false_blocker": audit_label,
        "post_override_outcome": outcome,
        "kanonis_status": kanonis_status,
        "ast_summary": {"language": language,
                        "node_type": node_type,
                        "span_bucket": ast["span_bucket"],
                        "file_role": file_role},
    }


def _ess(weights):
    total = sum(weights)
    squares = sum(w * w for w in weights)
    return (total * total / squares) if squares > 0 else 0.0


def _suppress_count(k):
    return k if k >= SMALL_COUNT else None


def _group_stats_v2(events):
    """Statistik one group finding v2 (denominator full)."""
    n = len(events)
    appealed = [e for e in events if e["appealed"]]
    non = [e for e in events if not e["appealed"]]
    overturned = [e for e in appealed if e["overturned"]]
    audited = [e for e in non if e["audit_selected"]]
    propensity = len(appealed) / n if n else None
    positivity_ok = bool(
        propensity is not None
        and POSITIVITY_MIN <= propensity <= 1.0 - POSITIVITY_MIN)
    # IPW in one strata criterion is identity (weight
    # constant = rate overturn appeal); only IPW overall
    # terstratifikasi between-criterion that diterbitkan.
    ipw = None
    ipw_ess = None
    capped = 0
    # Estimator audit non-appeal (Horvitz-Thompson ter-cap).
    audit_fp_est = None
    audit_ess = None
    audit_capped = 0
    audit_clipped = False
    if audited:
        weights = []
        per_prob_total = {}
        for e in audited:
            raw_w = 1.0 / e["audit_probability"]
            w = min(raw_w, WEIGHT_CAP)
            if raw_w > WEIGHT_CAP:
                audit_capped += 1
            weights.append(w)
            if e["audit_false_blocker"]:
                prob = e["audit_probability"]
                per_prob_total[prob] = (
                    per_prob_total.get(prob, 0.0) + w)
        non_by_prob_clip = {}
        for e in non:
            prob = e["audit_probability"]
            non_by_prob_clip[prob] = (
                non_by_prob_clip.get(prob, 0) + 1)
        total = 0.0
        for prob, subtotal in per_prob_total.items():
            cap_g = float(non_by_prob_clip.get(prob, 0))
            if subtotal > cap_g:
                audit_clipped = True
            total += min(subtotal, cap_g)
        audit_fp_est = min(total, float(len(non)))
        audit_ess = _ess(weights)
    # Consistency design audit: fraction selected vs probabilitas
    # design all non-appeal. Penyimpangan rough mark
    # seleksi not random; estimator combined disupresi.
    expected_audit = sum(e["audit_probability"] for e in non)
    audit_sd = math.sqrt(sum(
        e["audit_probability"] * (1.0 - e["audit_probability"])
        for e in non))
    audit_design_ok = (
        abs(len(audited) - expected_audit)
        <= 3.0 * max(audit_sd, 1.0) + 1.0
        and (expected_audit < 5
             or 0.5 <= len(audited) / expected_audit <= 2.0))
    # Consistency must per strata probabilitas: kekurangan
    # extreme one strata must not ditutupi kelebihan
    # strata other.
    if audit_design_ok:
        non_by_prob_design = {}
        for e in non:
            prob = e["audit_probability"]
            non_by_prob_design[prob] = (
                non_by_prob_design.get(prob, 0) + 1)
        aud_by_prob_design = {}
        for e in audited:
            prob = e["audit_probability"]
            aud_by_prob_design[prob] = (
                aud_by_prob_design.get(prob, 0) + 1)
        for prob, non_count in non_by_prob_design.items():
            expected_g = prob * non_count
            observed_g = aud_by_prob_design.get(prob, 0)
            sd_g = math.sqrt(non_count * prob * (1.0 - prob))
            if abs(observed_g - expected_g) \
                    > 3.0 * max(sd_g, 1.0) + 1.0 or (
                    expected_g >= 5 and not (
                        0.5 <= observed_g / expected_g <= 2.0)):
                audit_design_ok = False
                break
    audit_fp_count = sum(1 for e in audited
                         if e["audit_false_blocker"])
    fp_by_prob_gate = {}
    aud_by_prob_gate = {}
    for e in audited:
        prob = e["audit_probability"]
        aud_by_prob_gate[prob] = aud_by_prob_gate.get(prob, 0) + 1
        if e["audit_false_blocker"]:
            fp_by_prob_gate[prob] = (
                fp_by_prob_gate.get(prob, 0) + 1)
    audit_stratum_small = any(
        0 < fp_by_prob_gate.get(prob, 0) < SMALL_COUNT
        or 0 < count - fp_by_prob_gate.get(prob, 0) < SMALL_COUNT
        for prob, count in aud_by_prob_gate.items())
    combined = None
    combined_ci = None
    audited_probs = {e["audit_probability"] for e in audited}
    prob_strata_covered = all(
        prob in audited_probs
        for prob in {e["audit_probability"] for e in non})
    if audited and n and audit_design_ok \
            and prob_strata_covered and not audit_stratum_small \
            and audit_ess is not None and audit_ess >= ESS_MIN \
            and not (0 < len(appealed) < SMALL_COUNT) \
            and not (0 < len(non) < SMALL_COUNT) \
            and not (0 < len(overturned) < SMALL_COUNT) \
            and not (0 < len(appealed) - len(overturned)
                     < SMALL_COUNT) \
            and not (0 < audit_fp_count < SMALL_COUNT) \
            and not (0 < len(audited) - audit_fp_count
                     < SMALL_COUNT) \
            and not (0 < len(non) - len(audited) < SMALL_COUNT):
        # Assumption stated: overturn appeal = false-blocker
        # terlabel; non-appeal diestimasi from audit random.
        combined = min(1.0, (len(overturned) + audit_fp_est) / n)
        var = sum(((1.0 - e["audit_probability"])
                   / e["audit_probability"] ** 2)
                  for e in audited if e["audit_false_blocker"])
        half = WILSON_Z * math.sqrt(var) / n
        upper = combined + half
        # Strata probabilitas without false-blocker observed:
        # variance plug-in zero not kepastian; add limit
        # rule-of-three on that not-teraudit in strata that.
        extra = 0.0
        non_by_prob = {}
        for e in non:
            non_by_prob[e["audit_probability"]] = (
                non_by_prob.get(e["audit_probability"], 0) + 1)
        aud_by_prob = {}
        fp_by_prob = {}
        for e in audited:
            prob = e["audit_probability"]
            aud_by_prob[prob] = aud_by_prob.get(prob, 0) + 1
            if e["audit_false_blocker"]:
                fp_by_prob[prob] = fp_by_prob.get(prob, 0) + 1
        for prob, non_count in non_by_prob.items():
            aud_count = aud_by_prob.get(prob, 0)
            if aud_count and not fp_by_prob.get(prob):
                extra += (3.0 / aud_count) * (
                    non_count - aud_count) / n
        upper = max(upper, combined + extra)
        combined_ci = [round(max(0.0, combined - half), 6),
                       round(min(1.0, upper), 6)]
    # Sensitivitas MNAR: odds false-blocker non-appeal =
    # gamma x odds overturn among appeal.
    mnar = {}
    mnar_identified = False
    if appealed and n:
        p_a = len(overturned) / len(appealed)
        if 0.0 < p_a < 1.0 and len(appealed) >= SMALL_CELL_N \
                and len(overturned) >= SMALL_COUNT \
                and len(appealed) - len(overturned) >= SMALL_COUNT \
                and len(non) >= SMALL_COUNT:
            mnar_identified = True
            for gamma in MNAR_GAMMAS:
                odds = gamma * p_a / (1.0 - p_a)
                p_non = odds / (1.0 + odds)
                mnar[str(gamma)] = round(
                    (len(overturned) + len(non) * p_non) / n, 6)
        # p_a in limit: odds-ratio not terdefinisi; grid
        # constant is precision false, become dikosongkan.
    outcomes = {o: 0 for o in POST_OVERRIDE_OUTCOMES}
    for e in overturned:
        outcomes[e["post_override_outcome"]] += 1
    known = sum(v for k, v in outcomes.items() if k != "UNKNOWN")
    bad = (outcomes["DEFECT_ESCAPED"] + outcomes["REVERTED"]
           + outcomes["INCIDENT"])
    # Sub-count 1..4 and derived that memulihkannya
    # disupresi (appeal_rate x n = n_appealed, etc.).
    small_appeal = (0 < len(appealed) < SMALL_COUNT
                    or 0 < len(non) < SMALL_COUNT)
    small_over = (0 < len(overturned) < SMALL_COUNT
                  or 0 < len(appealed) - len(overturned)
                  < SMALL_COUNT)
    small_audit = (0 < len(audited) < SMALL_COUNT
                   or 0 < len(non) - len(audited) < SMALL_COUNT)
    outcome_small = any(0 < v < SMALL_COUNT
                        for v in outcomes.values())
    return {
        "n_findings": n,
        "n_appealed": None if small_appeal else len(appealed),
        "appeal_rate": (None if small_appeal or not n
                        else round(propensity, 6)),
        "propensity_stratum": (None if small_appeal or not n
                               else round(propensity, 6)),
        "positivity_ok": (None if small_appeal
                          else positivity_ok),
        "n_overturned": (None if small_over or small_appeal
                        else len(overturned)),
        "overturn_rate_among_appeals": (
            round(len(overturned) / len(appealed), 6)
            if len(appealed) >= SMALL_CELL_N and not small_over
            and not small_appeal else None),
        "ipw_overturn_proxy": (round(ipw, 6)
                               if ipw is not None else None),
        "ipw_ess": (round(ipw_ess, 1)
                    if ipw_ess is not None else None),
        "ipw_weights_capped": (None if small_appeal else capped),
        "ipw_note": ("per-criterion IPW is identity rate "
                     "appeal; only overall terstratifikasi "
                     "that diterbitkan"),
        "weight_cap": WEIGHT_CAP,
        "n_non_appealed": None if small_appeal else len(non),
        "n_audited_non_appeal": (None if small_audit or small_appeal
                                 else len(audited)),
        "audit_design_consistent": (None if small_audit or small_appeal
                                    else audit_design_ok),
        "audit_fp_estimate_non_appeal": (
            round(audit_fp_est, 3)
            if audit_fp_est is not None and not small_audit
            and not small_appeal and audit_design_ok
            and prob_strata_covered and not audit_stratum_small
            and audit_ess is not None and audit_ess >= ESS_MIN
            and not (0 < audit_fp_count < SMALL_COUNT)
            and not (0 < len(audited) - audit_fp_count
                     < SMALL_COUNT)
            else None),
        "audit_estimate_clipped": (
            audit_clipped
            if audit_fp_est is not None and not small_audit
            and not small_appeal and audit_design_ok
            and prob_strata_covered and not audit_stratum_small
            and audit_ess is not None and audit_ess >= ESS_MIN
            and not (0 < audit_fp_count < SMALL_COUNT)
            and not (0 < len(audited) - audit_fp_count
                     < SMALL_COUNT)
            else None),
        "audit_ess": (round(audit_ess, 1)
                      if audit_ess is not None and not small_audit
                      and not small_appeal
                      and not audit_stratum_small
                      and audit_ess >= ESS_MIN else None),
        "audit_weights_capped": (None if small_audit or small_appeal
                                 else audit_capped),
        "combined_false_blocker_estimate": (
            round(combined, 6) if combined is not None else None),
        "combined_ci95_approx": combined_ci,
        "combined_assumption": (
            "overturn appeal = false-blocker terlabel; "
            "non-appeal from audit random Horvitz-Thompson "
            "ter-cap" if combined is not None else None),
        "mnar_sensitivity_gamma_odds_ratio": mnar,
        "mnar_identified": mnar_identified,
        "worst_case_bounds": (
            [round(len(overturned) / n, 6),
             round((len(overturned) + len(non)) / n, 6)]
            if n and not small_over and not small_appeal
            else None),
        "worst_case_assumption": (
            "overturn certain false-blocker and appeal that "
            "ditegakkan certain not; not limit without assumption"),
        "adjudicator_independent_rate": (
            round(sum(1 for e in appealed
                      if e["adjudicator_independent"])
                  / len(appealed), 6)
            if len(appealed) >= SMALL_CELL_N and not small_appeal
            and not (0 < sum(1 for e in appealed
                             if e["adjudicator_independent"])
                     < SMALL_COUNT)
            and not (0 < sum(1 for e in appealed
                             if not e["adjudicator_independent"])
                     < SMALL_COUNT) else None),
        "post_override_outcomes": (
            {k: None for k in outcomes}
            if outcome_small or small_over or small_appeal
            else dict(outcomes)),
        "post_override_unknown_share": (
            round(outcomes["UNKNOWN"] / len(overturned), 6)
            if len(overturned) >= SMALL_CELL_N and not small_over
            and not small_appeal
            and outcomes["UNKNOWN"] >= SMALL_COUNT
            and len(overturned) - outcomes["UNKNOWN"]
            >= SMALL_COUNT else None),
        "post_override_bad_outcome_rate_known": (
            round(bad / known, 6)
            if known >= SMALL_CELL_N and bad >= SMALL_COUNT
            and known - bad >= SMALL_COUNT and not small_over
            and not small_appeal
            and not (0 < outcomes["UNKNOWN"] < SMALL_COUNT)
            else None),
    }


def aggregate_v2(events):
    """Aggregation v2 denominator eligible (abstain outside)
    with suppression sel small.

    Criterion n < SMALL_CELL_N only diterbitkan as
    tersupresi; if exists criterion tersupresi, total numerik follow
    disupresi so that sel small cannot dipulihkan through
    pengurangan total is reduced criterion that diterbitkan."""
    if not isinstance(events, (list, tuple)):
        raise TelemetryError("events must list/tuple event")
    if len(events) > MAX_EVENTS:
        raise TelemetryError(f"exceed cap {MAX_EVENTS} event")
    validated = [validate_event_v2(e) for e in events]
    epochs = {e["salt_epoch"] for e in validated}
    if len(epochs) > 1:
        raise TelemetryError(
            "salt_epoch mixture rejected: finding same cross "
            "epoch ber-HMAC different and counted double; aggregation "
            "per epoch")
    seen = set()
    for e in validated:
        if e["finding_id_hmac"] in seen:
            raise TelemetryError(
                "finding_id_hmac duplicate: replay finding that "
                "same must not mengencerkan denominator")
        seen.add(e["finding_id_hmac"])
    modes = {e["kanonis_status"] for e in validated
             if e["kanonis_status"] not in KANONIS_NON_OK}
    if len(modes) > 1:
        raise TelemetryError(
            "canonical_status OK+NOT_RUN mixture rejected: "
            "finding parser canonical and parser old is "
            "estimand different; aggregation per mode")
    kanonis_mode = modes.pop() if modes else None
    # Non-OK = abstain: outside denominator estimator (banjir
    # PARSE_FAIL must not mengencerkan rate false-blocker),
    # only count global ter-suppression that diterbitkan.
    eligible = [e for e in validated
                if e["kanonis_status"] not in KANONIS_NON_OK]
    n_non_ok = len(validated) - len(eligible)
    if kanonis_mode == "NOT_RUN" and n_non_ok:
        raise TelemetryError(
            "canonical_status NOT_RUN + non-OK mixture rejected: "
            "non-OK prove canonical way, NOT_RUN state "
            "not; aggregation per regime")
    per = {}
    for e in eligible:
        per.setdefault(e["criterion_id"], []).append(e)
    criteria = []
    suppressed = 0
    for criterion in sorted(per):
        group = per[criterion]
        if len(group) < SMALL_CELL_N:
            suppressed += 1
            criteria.append({"criterion_id": criterion,
                             "suppressed_small_cell": True})
        else:
            entry = {"criterion_id": criterion,
                     "suppressed_small_cell": False}
            entry.update(_group_stats_v2(group))
            criteria.append(entry)
    reasons = {r: 0 for r in OVERRIDE_REASONS}
    for e in eligible:
        if e["overturned"]:
            reasons[e["override_reason"]] += 1
    # Guard cross level: sub-count/outcome/adjudikator
    # small or estimator strata tersupresi in criterion which
    # also menyupresi overall and reason global.
    subcount_small = False
    for group in per.values():
        appealed_g = sum(1 for e in group if e["appealed"])
        over_g = sum(1 for e in group if e["overturned"])
        audit_g = sum(1 for e in group if e["audit_selected"])
        indep_g = sum(1 for e in group
                      if e["adjudicator_independent"])
        for k, denom in ((appealed_g, len(group)),
                         (over_g, appealed_g),
                         (audit_g, len(group) - appealed_g),
                         (indep_g, appealed_g)):
            if 0 < k < SMALL_COUNT or 0 < denom - k < SMALL_COUNT:
                subcount_small = True
        outcomes_g = {o: 0 for o in POST_OVERRIDE_OUTCOMES}
        for e in group:
            if e["overturned"]:
                outcomes_g[e["post_override_outcome"]] += 1
        if any(0 < v < SMALL_COUNT for v in outcomes_g.values()):
            subcount_small = True
        audited_g = [e for e in group if e["audit_selected"]]
        non_g = [e for e in group if not e["appealed"]]
        fp_g = sum(1 for e in audited_g
                   if e["audit_false_blocker"])
        if 0 < fp_g < SMALL_COUNT \
                or 0 < len(audited_g) - fp_g < SMALL_COUNT:
            subcount_small = True
        if non_g and not audited_g:
            subcount_small = True
        fp_prob_g = {}
        aud_prob_g = {}
        for e in audited_g:
            prob = e["audit_probability"]
            aud_prob_g[prob] = aud_prob_g.get(prob, 0) + 1
            if e["audit_false_blocker"]:
                fp_prob_g[prob] = fp_prob_g.get(prob, 0) + 1
        if any(0 < fp_prob_g.get(prob, 0) < SMALL_COUNT
               or 0 < count - fp_prob_g.get(prob, 0)
               < SMALL_COUNT
               for prob, count in aud_prob_g.items()):
            subcount_small = True
        if audited_g:
            weights_g = [min(1.0 / e["audit_probability"],
                             WEIGHT_CAP) for e in audited_g]
            if _ess(weights_g) < ESS_MIN:
                subcount_small = True
            expected_g = sum(e["audit_probability"]
                             for e in non_g)
            sd_g = math.sqrt(sum(
                e["audit_probability"]
                * (1.0 - e["audit_probability"]) for e in non_g))
            if abs(len(audited_g) - expected_g) \
                    > 3.0 * max(sd_g, 1.0) + 1.0 or (
                    expected_g >= 5 and not (
                        0.5 <= len(audited_g) / expected_g
                        <= 2.0)):
                subcount_small = True
            non_by_prob_g = {}
            for e in non_g:
                prob = e["audit_probability"]
                non_by_prob_g[prob] = (
                    non_by_prob_g.get(prob, 0) + 1)
            aud_by_prob_g = {}
            for e in audited_g:
                prob = e["audit_probability"]
                aud_by_prob_g[prob] = (
                    aud_by_prob_g.get(prob, 0) + 1)
            for prob, non_count in non_by_prob_g.items():
                exp_p = prob * non_count
                obs_p = aud_by_prob_g.get(prob, 0)
                sd_p = math.sqrt(
                    non_count * prob * (1.0 - prob))
                if abs(obs_p - exp_p) \
                        > 3.0 * max(sd_p, 1.0) + 1.0 or (
                        exp_p >= 5 and not (
                            0.5 <= obs_p / exp_p <= 2.0)):
                    subcount_small = True
                    break
            probs_g = {e["audit_probability"] for e in non_g}
            audited_probs_g = {e["audit_probability"]
                               for e in audited_g}
            if not probs_g <= audited_probs_g:
                subcount_small = True
    result = {
        "schema": "appeal-telemetry-aggregate/2",
        "estimand": ("false-blocker among finding run "
                     "canonical OK (or NOT_RUN parser old, "
                     "not dicampur); finding non-OK abstain "
                     "outside denominator; overturn among "
                     "appeal only not estimand this"),
        "kanonis_mode": kanonis_mode,
        "n_criteria": len(per),
        "n_suppressed_criteria": suppressed,
        "small_cell_threshold": SMALL_CELL_N,
        "criteria": criteria,
        # Reason global follow disupresi if exists criterion
        # tersupresi: global is reduced criterion terbit
        # memulihkan count sel small exactly. Suppression
        # komplementer: one category small menyupresi all.
        "override_reasons": (
            {k: None for k in reasons}
            if suppressed or subcount_small
            or any(0 < v < SMALL_COUNT
                   for v in reasons.values())
            else dict(reasons)),
        "denominator_completeness": (
            "diatestasi produsen; completeness denominator "
            "cannot is verified from event that present"),
    }
    if suppressed or subcount_small:
        result["overall"] = {"suppressed_differencing_guard": True}
    elif eligible:
        overall = {"suppressed_differencing_guard": False}
        overall.update(_group_stats_v2(eligible))
        # IPW overall must terstratifikasi per criterion
        # (propensity combined menghidupkan Simpson); ganti
        # field IPW result pooling with version strata.
        num = den = 0.0
        weights = []
        capped = 0
        positivity_all = True
        for group in per.values():
            appealed_g = [e for e in group if e["appealed"]]
            prop_g = len(appealed_g) / len(group)
            if not POSITIVITY_MIN <= prop_g <= 1.0 - POSITIVITY_MIN:
                positivity_all = False
                break
            raw_w = 1.0 / prop_g
            w = min(raw_w, WEIGHT_CAP)
            if raw_w > WEIGHT_CAP:
                capped += len(appealed_g)
            for e in appealed_g:
                weights.append(w)
                den += w
                if e["overturned"]:
                    num += w
        ess_all = _ess(weights) if weights else 0.0
        if positivity_all and den and ess_all >= ESS_MIN:
            ipw_all = num / den
            overall["ipw_overturn_proxy"] = round(ipw_all, 6)
            overall["ipw_ess"] = round(ess_all, 1)
            overall["ipw_weights_capped"] = capped
            overall["positivity_ok"] = True
            k_eff = round(ipw_all * ess_all)
            lo, hi = wilson_interval(k_eff, round(ess_all))
            overall["ipw_ci95_approx"] = [round(lo, 6),
                                          round(hi, 6)]
        elif positivity_all and den:
            overall["ipw_overturn_proxy"] = None
            overall["ipw_ess"] = None
            overall["positivity_ok"] = True
        else:
            overall["ipw_overturn_proxy"] = None
            overall["ipw_ess"] = None
            overall["positivity_ok"] = False
        overall["ipw_assumption"] = (
            "MAR inside criterion: appeal not related "
            "correctness finding after mengondisikan criterion")
        # MNAR overall must count sensitivitas per strata,
        # not pooling (Simpson material).
        total_n = len(eligible)
        mnar_all = {}
        mnar_ok = True
        for gamma in MNAR_GAMMAS:
            acc = 0.0
            for group in per.values():
                appealed_g = [e for e in group if e["appealed"]]
                over_g = sum(1 for e in appealed_g
                             if e["overturned"])
                non_g = len(group) - len(appealed_g)
                if not appealed_g or over_g == 0 \
                        or over_g == len(appealed_g) \
                        or len(appealed_g) < SMALL_CELL_N \
                        or over_g < SMALL_COUNT \
                        or len(appealed_g) - over_g < SMALL_COUNT \
                        or non_g < SMALL_COUNT:
                    mnar_ok = False
                    break
                p_a = over_g / len(appealed_g)
                odds = gamma * p_a / (1.0 - p_a)
                acc += over_g + non_g * odds / (1.0 + odds)
            if not mnar_ok:
                break
            mnar_all[str(gamma)] = round(acc / total_n, 6)
        overall["mnar_sensitivity_gamma_odds_ratio"] = (
            mnar_all if mnar_ok else {})
        overall["mnar_identified"] = mnar_ok
        # Audit/combined overall = count terstratifikasi
        # per criterion (clipping/design/ESS per strata),
        # not pooling; strata not terbit menggugurkannya.
        group_stats = [_group_stats_v2(g) for g in per.values()]
        overall["audit_estimate_clipped"] = (
            any(g["audit_estimate_clipped"] for g in group_stats)
            if all(g["audit_estimate_clipped"] is not None
                   for g in group_stats) else None)
        overall["audit_design_consistent"] = (
            all(g["audit_design_consistent"] for g in group_stats)
            if all(g["audit_design_consistent"] is not None
                   for g in group_stats) else None)
        if all(g["combined_false_blocker_estimate"] is not None
               and g["audit_fp_estimate_non_appeal"] is not None
               for g in group_stats):
            audit_total = sum(
                g["audit_fp_estimate_non_appeal"]
                for g in group_stats)
            over_total = sum(
                1 for e in eligible if e["overturned"])
            overall["audit_fp_estimate_non_appeal"] = round(
                audit_total, 3)
            overall["combined_false_blocker_estimate"] = round(
                min(1.0, (over_total + audit_total) / total_n), 6)
            lows = [g["combined_ci95_approx"][0] * g["n_findings"]
                    for g in group_stats
                    if g["combined_ci95_approx"]]
            highs = [g["combined_ci95_approx"][1]
                     * g["n_findings"] for g in group_stats
                     if g["combined_ci95_approx"]]
            overall["combined_ci95_approx"] = (
                [round(sum(lows) / total_n, 6),
                 round(min(1.0, sum(highs) / total_n), 6)]
                if len(lows) == len(group_stats) else None)
        else:
            overall["audit_fp_estimate_non_appeal"] = None
            overall["combined_false_blocker_estimate"] = None
            overall["combined_ci95_approx"] = None
        overall["combined_assumption"] = (
            "overturn appeal = false-blocker terlabel; "
            "non-appeal from audit random per strata criterion"
            if overall["combined_false_blocker_estimate"]
            is not None else None)
        # Field pooled overall must not defeat gate
        # per-criterion appealed/overturned < 10.
        if any(0 < sum(1 for e in g if e["appealed"])
               < SMALL_CELL_N for g in per.values()):
            overall["adjudicator_independent_rate"] = None
        if any(0 < sum(1 for e in g if e["overturned"])
               < SMALL_CELL_N for g in per.values()):
            overall["post_override_outcomes"] = {
                k: None for k in POST_OVERRIDE_OUTCOMES}
            overall["post_override_unknown_share"] = None
            overall["post_override_bad_outcome_rate_known"] = None
        result["overall"] = overall
    else:
        result["overall"] = {"suppressed_differencing_guard": False,
                             "n_findings": 0}
    # Count non-OK global only (without rincian per criterion:
    # rincian that channel differencing sel small). Follow guard
    # suppression that equal to total.
    result["kanonis_non_ok"] = {
        "n": (None if suppressed or subcount_small
              or 0 < n_non_ok < SMALL_COUNT else n_non_ok),
        "excluded_from_estimand": True,
    }
    return result



def _event(**over):
    base = {
        "schema": SCHEMA,
        "manifest_id_hash": "a" * 64,
        "criterion_id": "K-CODE-01",
        "severity": "blocker",
        "confidence": 0.9,
        "locus_verified": True,
        "overturned": False,
        "override_reason": None,
        "ast_summary": {"language": "python",
                        "node_type": "function",
                        "span_len": 12,
                        "file_role": "source"},
    }
    base.update(over)
    return base


def self_test():
    checks = []

    def check(name, cond, detail=None):
        if not cond:
            raise AssertionError(f"{name} :: {detail!r}")
        checks.append(name)

    def rejects(name, obj):
        try:
            validate_event(obj)
        except TelemetryError:
            check(name, True)
            return
        check(name, False, "accepted even though must rejected")

    check("event valid accepted",
          validate_event(_event())["criterion_id"] == "K-CODE-01")
    check("event overturn valid accepted",
          validate_event(_event(overturned=True,
                                override_reason="FALSE_LOCUS"))
          ["override_reason"] == "FALSE_LOCUS")

    # Penyelundupan code/path/identifier/literal/PII: all rejected.
    rejects("field code raw rejected",
            dict(_event(), code="x = 1"))
    rejects("field path rejected",
            dict(_event(), path="src/main.py"))
    rejects("field note text free rejected",
            dict(_event(), note="hubungi I in a@b.example"))
    rejects("criterion shaped path rejected",
            _event(criterion_id="src/main.py"))
    rejects("criterion identifier camelCase rejected",
            _event(criterion_id="myVariableName"))
    rejects("criterion pregnant call rejected",
            _event(criterion_id="K-CODE-01()"))
    rejects("manifest id raw not hash rejected",
            _event(manifest_id_hash="manifest-123"))
    rejects("manifest hash letter large rejected",
            _event(manifest_id_hash="A" * 64))
    rejects("language literal berkutip rejected",
            _event(ast_summary={"language": "'python'",
                                "node_type": "function",
                                "span_len": 3, "file_role": "source"}))
    rejects("node_type identifier rejected",
            _event(ast_summary={"language": "python",
                                "node_type": "myFunc",
                                "span_len": 3, "file_role": "source"}))
    rejects("file_role path rejected",
            _event(ast_summary={"language": "python",
                                "node_type": "function",
                                "span_len": 3,
                                "file_role": "tests/test_x.py"}))
    rejects("ast field extra identifier rejected",
            _event(ast_summary={"language": "python",
                                "node_type": "function",
                                "span_len": 3, "file_role": "source",
                                "name": "hitung_total"}))
    rejects("severity text free rejected",
            _event(severity="very severe once"))
    rejects("confidence string rejected", _event(confidence="0.9"))
    rejects("confidence bool rejected", _event(confidence=True))
    rejects("confidence NaN rejected",
            _event(confidence=float("nan")))
    rejects("confidence >1 rejected", _event(confidence=1.5))
    rejects("locus_verified int rejected",
            _event(locus_verified=1))
    rejects("span_len bool rejected",
            _event(ast_summary={"language": "python",
                                "node_type": "function",
                                "span_len": True,
                                "file_role": "source"}))
    rejects("span_len zero rejected",
            _event(ast_summary={"language": "python",
                                "node_type": "function",
                                "span_len": 0, "file_role": "source"}))
    rejects("overturn without reason rejected",
            _event(overturned=True, override_reason=None))
    rejects("reason without overturn rejected",
            _event(overturned=False,
                   override_reason="STALE_RULE"))
    rejects("reason outside enum rejected",
            _event(overturned=True,
                   override_reason="KARENA_SAYA_BILANG"))
    rejects("schema foreign rejected", _event(schema="lain/9"))
    rejects("field missing rejected",
            {k: v for k, v in _event().items() if k != "severity"})

    # Wilson toward value acuan that known.
    low, high = wilson_interval(0, 10)
    check("wilson 0/10", abs(low) < 1e-12
          and abs(high - 0.277533) < 1e-5, (low, high))
    low, high = wilson_interval(5, 10)
    check("wilson 5/10", abs(low - 0.236593) < 1e-5
          and abs(high - 0.763407) < 1e-5, (low, high))
    check("wilson n=0", wilson_interval(0, 0) == (None, None))
    # Cap k,n: edge MAX_EVENTS valid; above cap / giant
    # TelemetryError tidy, not OverflowError.
    low, high = wilson_interval(MAX_EVENTS, MAX_EVENTS)
    check("wilson exact cap accepted",
          0.0 < low <= high <= 1.0, (low, high))
    for name, args in (
            ("wilson n above cap", (0, MAX_EVENTS + 1)),
            ("wilson k above cap",
             (MAX_EVENTS + 1, MAX_EVENTS + 1)),
            ("wilson giant", (10 ** 400, 10 ** 400)),
            ("wilson k>n", (11, 10))):
        try:
            wilson_interval(*args)
            check(name + " rejected tidy", False)
        except TelemetryError:
            check(name + " rejected tidy", True)
    # aggregate(None) and not list/tuple: TelemetryError tidy,
    # not TypeError / aggregation empty silent-silent from dict.
    for bad_events in (None, {}, "event", 123):
        try:
            aggregate(bad_events)
            check(f"aggregate({bad_events!r}) rejected tidy", False)
        except TelemetryError:
            check(f"aggregate({bad_events!r}) rejected tidy", True)
    check("aggregate tuple empty valid",
          aggregate(())["total_events"] == 0)

    # Aggregation: K-CODE-01 6/40 = 15% flagged; K-TEST-01 0/40
    # not; edge exact 5% (5/100) not flagged (>5%).
    events = []
    for i in range(40):
        events.append(_event(
            manifest_id_hash=f"{i:064x}",
            overturned=i < 6,
            override_reason="FALSE_LOCUS" if i < 6 else None))
    for i in range(40):
        events.append(_event(
            manifest_id_hash=f"{1000 + i:064x}",
            criterion_id="K-TEST-01",
            overturned=False,
            override_reason=None))
    for i in range(100):
        events.append(_event(
            manifest_id_hash=f"{2000 + i:064x}",
            criterion_id="K-DOC-01",
            overturned=i < 5,
            override_reason="STALE_RULE" if i < 5 else None))
    agg = aggregate(events)
    by_id = {c["criterion_id"]: c for c in agg["criteria"]}
    check("aggregation total", agg["total_events"] == 180
          and agg["total_overturned"] == 11, agg)
    check("15% flagged", by_id["K-CODE-01"]["flagged"] is True
          and by_id["K-CODE-01"]["overturn_rate"] == 0.15)
    check("0% not flagged",
          by_id["K-TEST-01"]["flagged"] is False)
    check("exact 5% not flagged",
          by_id["K-DOC-01"]["flagged"] is False
          and by_id["K-DOC-01"]["overturn_rate"] == 0.05)
    check("flagged_criteria exactly",
          agg["flagged_criteria"] == ["K-CODE-01"], agg)
    check("reason counted",
          agg["override_reasons"]["FALSE_LOCUS"] == 6
          and agg["override_reasons"]["INTENTIONAL_PATTERN"]
          == 0)
    check("estimand v1 honest",
          "Among APPEAL" in agg["estimand"])
    check("sequence criterion deterministic",
          [c["criterion_id"] for c in agg["criteria"]]
          == sorted(by_id))
    # Flag strong: 30/100 -> limit below Wilson > 5%.
    strong = aggregate([_event(manifest_id_hash=f"{i:064x}",
                                overturned=i < 30,
                                override_reason="FALSE_LOCUS"
                                if i < 30 else None)
                        for i in range(100)])
    check("flag strong limit below Wilson",
          strong["criteria"][0]["flag_strong"] is True, strong)
    check("aggregation empty honest",
          aggregate([])["overall_overturn_rate"] is None)

    # Parse JSONL: one line broken reject entire file.
    good_line = json.dumps(_event())
    parsed = parse_events_text(good_line + "\n\n" + json.dumps(_event(manifest_id_hash="b" * 64)))
    check("parse JSONL valid", len(parsed) == 2)
    for name, text in (
            ("line broken reject all",
             good_line + "\n{bukan json}"),
            ("key duplicate rejected",
             '{"schema": "x", "schema": "y"}'),
            ("constant NaN rejected",
             good_line.replace("0.9", "NaN")),
            ("line kegedean rejected", "x" * (MAX_LINE_BYTES + 1))):
        try:
            parse_events_text(text)
            check(name, False, "diterima")
        except TelemetryError:
            check(name, True)
    # Replay event same for mengencerkan rate: rejected.
    try:
        aggregate([_event(), _event()])
        check("event duplicate rejected aggregation", False)
    except TelemetryError:
        check("event duplicate rejected aggregation", True)
    # Channel PII through criterion_id: name+date born, telepon,
    # segment outside allowlist, tail not two digit — rejected.
    for pii in ("JOHN-DOE-19800101", "K-JOHN-DOE-01",
                "K-DOE-19800101", "081234567890",
                "K-081234567890-01", "K-PHONE-0812",
                "K-CODE-19800101", "K-CODE-1", "K-CODE-001",
                "K-CODE-01-02", "K-UNKNOWN-01", "K-XXX-99",
                "K-CODE-SEC-DATA-01"):
        rejects(f"criterion PII/foreign {pii} rejected",
                _event(criterion_id=pii))
    check("criterion two segment allowlist accepted",
          validate_event(_event(criterion_id="K-PY-API-01"))
          ["criterion_id"] == "K-PY-API-01")
    rejects("confidence integer giant rejected tidy",
            _event(confidence=10 ** 400))
    rejects("confidence integer giant negative rejected tidy",
            _event(confidence=-(10 ** 400)))
    rejects("confidence precision steganografi rejected",
            _event(confidence=0.123456789))

    # --- Schema v2: denominator full + audit + privacy ---
    def event_v2(i, **over):
        base = {
            "schema": SCHEMA_V2,
            "finding_id_hmac": f"{i:064x}",
            "hash_scheme": HASH_SCHEME_V2, "salt_epoch": 3,
            "criterion_id": "K-CODE-01", "severity": "blocker",
            "confidence_bucket": "0_85_0_95",
            "locus_verified": True, "appealed": False,
            "overturned": None, "override_reason": None,
            "adjudicator_independent": None,
            "appeal_friction_bucket": None,
            "audit_selected": False, "audit_probability": 0.1,
            "audit_false_blocker": None,
            "post_override_outcome": None,
            "kanonis_status": "OK",
            "ast_summary": {"language": "python",
                            "node_type": "function",
                            "span_bucket": "10_49",
                            "file_role": "source"},
        }
        base.update(over)
        if base["appealed"] and "audit_probability" not in over:
            base["audit_probability"] = None
        return base

    def rejects_v2(name, obj):
        try:
            validate_event_v2(obj)
        except TelemetryError:
            check(name, True)
            return
        check(name, False, "accepted even though must rejected")

    check("v2 non-appeal valid (denominator)",
          validate_event_v2(event_v2(1))["appealed"] is False)
    check("v2 appeal overturn+outcome valid",
          validate_event_v2(event_v2(
              2, appealed=True, overturned=True,
              override_reason="FALSE_LOCUS",
              adjudicator_independent=True,
              appeal_friction_bucket="LOW",
              post_override_outcome="NONE_OBSERVED"))
          ["post_override_outcome"] == "NONE_OBSERVED")
    rejects_v2("v2 hash without salt rejected",
               event_v2(3, hash_scheme="SHA256"))
    rejects_v2("v2 confidence precision rejected",
               event_v2(4, confidence_bucket="0.123"))
    rejects_v2("v2 span precision rejected",
               event_v2(5, ast_summary={
                   "language": "python", "node_type": "function",
                   "span_bucket": "12345", "file_role": "source"}))
    rejects_v2("v2 non-appeal ber-overturn rejected",
               event_v2(6, overturned=True))
    rejects_v2("v2 overturn without outcome rejected",
               event_v2(7, appealed=True, overturned=True,
                        override_reason="FALSE_LOCUS",
                        adjudicator_independent=True,
                        appeal_friction_bucket="LOW"))
    rejects_v2("v2 audit on appeal rejected",
               event_v2(8, appealed=True, overturned=False,
                        adjudicator_independent=True,
                        appeal_friction_bucket="HIGH",
                        audit_selected=True, audit_probability=0.1,
                        audit_false_blocker=True))
    rejects_v2("v2 audit prob below positivity rejected",
               event_v2(9, audit_selected=True,
                        audit_probability=0.001,
                        audit_false_blocker=False))
    rejects_v2("v2 audit without label rejected",
               event_v2(10, audit_selected=True,
                        audit_probability=0.1))
    rejects_v2("v2 label audit without seleksi rejected",
               event_v2(11, audit_false_blocker=True))
    rejects_v2("v2 salt_epoch zero rejected",
               event_v2(12, salt_epoch=0))
    rejects_v2("v2 canonical_status free rejected",
               event_v2(13, kanonis_status="VALID"))
    rejects_v2("v2 appeal on PARSE_FAIL rejected",
               event_v2(14, kanonis_status="PARSE_FAIL",
                        appealed=True, overturned=True,
                        override_reason="FALSE_LOCUS",
                        adjudicator_independent=True,
                        appeal_friction_bucket="LOW",
                        post_override_outcome="NONE_OBSERVED"))
    rejects_v2("v2 audit on INCONSISTENT rejected",
               event_v2(15, kanonis_status="INCONSISTENT",
                        audit_selected=True,
                        audit_false_blocker=True))
    check("v2 non-OK non-appeal valid (abstain recorded)",
          validate_event_v2(event_v2(
              16, kanonis_status="PARSE_FAIL"))
          ["kanonis_status"] == "PARSE_FAIL")

    # Population: 100 finding, 20 appeal (10 overturn), 80
    # non-appeal diaudit 10 @p=0.1 with 5 false-blocker.
    pop = []
    for i in range(100):
        if i < 20:
            pop.append(event_v2(
                i, appealed=True, overturned=i < 10,
                override_reason="FALSE_LOCUS" if i < 10 else None,
                adjudicator_independent=True,
                appeal_friction_bucket="MEDIUM",
                post_override_outcome=(
                    "NONE_OBSERVED" if i < 10 else None)))
        elif i < 30:
            pop.append(event_v2(
                i, audit_selected=True, audit_probability=0.1,
                audit_false_blocker=(i < 25)))
        else:
            pop.append(event_v2(i))
    agg2 = aggregate_v2(pop)
    crit = agg2["criteria"][0]
    check("v2 denominator full", crit["n_findings"] == 100
          and crit["n_appealed"] == 20
          and crit["n_non_appealed"] == 80, crit)
    check("v2 propensity from denominator",
          crit["propensity_stratum"] == 0.2
          and crit["positivity_ok"] is True)
    check("v2 IPW per-criterion identity disupresi",
          crit["ipw_overturn_proxy"] is None, crit)
    check("v2 audit HT", crit["audit_fp_estimate_non_appeal"]
          == 50.0 and crit["audit_ess"] == 10.0, crit)
    check("v2 combined estimate",
          crit["combined_false_blocker_estimate"] == 0.6, crit)
    check("v2 MNAR monoton gamma",
          crit["mnar_sensitivity_gamma_odds_ratio"]["0.25"]
          < crit["mnar_sensitivity_gamma_odds_ratio"]["1.0"]
          < crit["mnar_sensitivity_gamma_odds_ratio"]["4.0"])
    check("v2 worst-case bounds",
          crit["worst_case_bounds"] == [0.1, 0.9], crit)
    check("v2 outcome diterbitkan without sel small",
          crit["post_override_outcomes"]["NONE_OBSERVED"] == 10
          and crit["post_override_unknown_share"] is None)
    check("v2 overall diterbitkan without sel tersupresi",
          agg2["overall"]["n_findings"] == 100)
    # Canonical: banjir abstain not mengencerkan estimator;
    # count non-OK global diterbitkan (>=5), mode OK.
    flooded = pop + [event_v2(5000 + i,
                              kanonis_status="PARSE_FAIL")
                     for i in range(900)]
    agg_f = aggregate_v2(flooded)
    check("v2 banjir non-OK not mengencerkan",
          agg_f["overall"]["n_findings"] == 100
          and agg_f["criteria"][0][
              "combined_false_blocker_estimate"] == 0.6
          and agg_f["kanonis_non_ok"] == {
              "n": 900, "excluded_from_estimand": True}
          and agg_f["kanonis_mode"] == "OK", agg_f["overall"])
    agg_small_nonok = aggregate_v2(
        pop + [event_v2(6000 + i, kanonis_status="INCONSISTENT")
               for i in range(3)])
    check("v2 non-OK small disupresi",
          agg_small_nonok["kanonis_non_ok"]["n"] is None)
    try:
        aggregate_v2(pop + [event_v2(7000,
                                     kanonis_status="NOT_RUN")])
        check("v2 mixture OK+NOT_RUN rejected", False)
    except TelemetryError:
        check("v2 mixture OK+NOT_RUN rejected", True)
    not_run_pop = [event_v2(8000 + i, kanonis_status="NOT_RUN")
                   for i in range(20)]
    for j, status in enumerate(("PARSE_FAIL", "INCONSISTENT")):
        try:
            aggregate_v2(not_run_pop + [event_v2(
                8100 + j, kanonis_status=status)])
            check(f"v2 mixture NOT_RUN+{status} rejected", False)
        except TelemetryError:
            check(f"v2 mixture NOT_RUN+{status} rejected", True)
    # Sel small: criterion n=3 disupresi + total follow disupresi.
    small = pop + [event_v2(1000 + i, criterion_id="K-SEC-01")
                   for i in range(3)]
    agg3 = aggregate_v2(small)
    by_id2 = {c["criterion_id"]: c for c in agg3["criteria"]}
    check("v2 sel small disupresi",
          by_id2["K-SEC-01"] == {
              "criterion_id": "K-SEC-01",
              "suppressed_small_cell": True})
    check("v2 total anti-differencing",
          agg3["overall"] == {
              "suppressed_differencing_guard": True})
    # Positivity fail: all appeal -> IPW disupresi.
    all_appeal = [event_v2(i, appealed=True, overturned=False,
                           adjudicator_independent=False,
                           appeal_friction_bucket="LOW")
                  for i in range(20)]
    crit_aa = aggregate_v2(all_appeal)["criteria"][0]
    check("v2 positivity fail IPW null",
          crit_aa["positivity_ok"] is False
          and crit_aa["ipw_overturn_proxy"] is None)
    # Weight audit max selaras cap: p=0.05 -> weight 20 exactly.
    capped_pop = [event_v2(i, audit_probability=0.05)
                  for i in range(190)] + [
        event_v2(1000 + i, audit_selected=True,
                 audit_probability=0.05,
                 audit_false_blocker=(i < 5))
        for i in range(10)]
    crit_cap = aggregate_v2(capped_pop)["criteria"][0]
    check("v2 weight audit selaras cap + ESS",
          crit_cap["audit_weights_capped"] == 0
          and crit_cap["audit_fp_estimate_non_appeal"] == 100.0
          and crit_cap["audit_ess"] == 10.0, crit_cap)
    # Epoch mixture rejected; reason global tersupresi together
    # criterion small; MNAR limit not teridentifikasi.
    try:
        aggregate_v2([event_v2(1), event_v2(2, salt_epoch=4)])
        check("v2 epoch mixture rejected", False)
    except TelemetryError:
        check("v2 epoch mixture rejected", True)
    check("v2 reason global anti-differencing",
          all(v is None
              for v in agg3["override_reasons"].values()))
    mnar_edge = aggregate_v2([
        event_v2(i, appealed=i < 20,
                 overturned=False if i < 20 else None,
                 adjudicator_independent=True if i < 20 else None,
                 appeal_friction_bucket="LOW" if i < 20 else None)
        for i in range(100)])["criteria"][0]
    check("v2 MNAR limit not teridentifikasi",
          mnar_edge["mnar_identified"] is False
          and mnar_edge["mnar_sensitivity_gamma_odds_ratio"]
          == {})
    # Duplicate finding rejected; mixture v1/v2 rejected parse.
    try:
        aggregate_v2([event_v2(1), event_v2(1)])
        check("v2 duplicate rejected", False)
    except TelemetryError:
        check("v2 duplicate rejected", True)
    mixed = (json.dumps(_event()) + "\n"
             + json.dumps(event_v2(5)))
    try:
        parse_events_text(mixed)
        check("mixture v1/v2 rejected", False)
    except TelemetryError:
        check("mixture v1/v2 rejected", True)
    parsed_v2 = parse_events_text(json.dumps(event_v2(7)))
    check("parse v2 valid", parsed_v2[0]["schema"] == SCHEMA_V2)
    # IPW overall terstratifikasi: K-CODE propensity 0.2
    # overturn 10/20; K-TEST 100 finding propensity 0.8
    # overturn 8/80. IPW strata = (5*10+1.25*8)/(5*20+1.25*80)
    # = 60/200 = 0.3, not pooling naif 18/100=0.18.
    strat = pop + [
        event_v2(5000 + i, criterion_id="K-TEST-01",
                 appealed=i < 80, overturned=(i < 8) if i < 80
                 else None,
                 override_reason="FALSE_LOCUS" if i < 8 else None,
                 adjudicator_independent=True if i < 80 else None,
                 appeal_friction_bucket="LOW" if i < 80 else None,
                 audit_selected=i >= 90,
                 audit_probability=0.5 if i >= 80 else None,
                 audit_false_blocker=(i < 95) if i >= 90
                 else None,
                 post_override_outcome=(
                     "NONE_OBSERVED" if i < 8 else None))
        for i in range(100)]
    overall_strat = aggregate_v2(strat)["overall"]
    check("v2 IPW overall terstratifikasi anti-Simpson",
          overall_strat["ipw_overturn_proxy"] == 0.3,
          overall_strat)
    # v1 sel small also disupresi now.
    agg_v1_small = aggregate([_event()])
    check("v1 sel n=1 disupresi",
          agg_v1_small["criteria"][0]["suppressed_small_cell"]
          is True
          and agg_v1_small["total_events"] is None)
    # Audit not may memulihkan appealed small: 1 appeal +
    # 99 non-appeal teraudit all -> field audit disupresi.
    small_app = aggregate_v2(
        [event_v2(9000, appealed=True, overturned=False,
                  adjudicator_independent=True,
                  appeal_friction_bucket="LOW")]
        + [event_v2(9001 + i, audit_selected=True,
                    audit_probability=1.0,
                    audit_false_blocker=i < 49)
           for i in range(99)])["criteria"][0]
    check("v2 audit not pulihkan appealed small",
          small_app["n_audited_non_appeal"] is None
          and small_app["audit_ess"] is None
          and small_app["audit_design_consistent"] is None,
          small_app)
    # Reader: cap byte blank exact + blank final counted.
    import tempfile as _tf
    with _tf.NamedTemporaryFile(
            "wb", suffix=".jsonl", delete=False) as _fh:
        _fh.write(b" " * (MAX_LINE_BYTES + 1) + b"\n")
        _path = _fh.name
    try:
        read_events_file(_path)
        check("reader blank kegedean rejected", False)
    except TelemetryError:
        check("reader blank kegedean rejected", True)
    finally:
        Path(_path).unlink(missing_ok=True)
    with _tf.NamedTemporaryFile(
            "wb", suffix=".jsonl", delete=False) as _fh:
        _fh.write(b"\n" * MAX_BLANK_LINES + b" ")
        _path = _fh.name
    try:
        read_events_file(_path)
        check("reader blank final cap rejected", False)
    except TelemetryError:
        check("reader blank final cap rejected", True)
    finally:
        Path(_path).unlink(missing_ok=True)
    # ESS not may memulihkan sub-count strata audit:
    # strata p=0.1 teraudit 2 (fp 0) -> ESS disupresi.
    ess_events = [
        event_v2(10000 + i, appealed=True, overturned=i < 10,
                 override_reason="FALSE_LOCUS" if i < 10 else None,
                 adjudicator_independent=True,
                 appeal_friction_bucket="LOW",
                 post_override_outcome=(
                     "NONE_OBSERVED" if i < 10 else None))
        for i in range(20)]
    ess_events += [
        event_v2(10020 + i, audit_probability=0.1,
                 audit_selected=i < 2,
                 audit_false_blocker=False if i < 2 else None)
        for i in range(20)]
    ess_events += [
        event_v2(10040 + i, audit_probability=0.5,
                 audit_selected=i < 80,
                 audit_false_blocker=(i < 40) if i < 80 else None)
        for i in range(160)]
    ess_agg = aggregate_v2(ess_events)
    check("v2 ESS strata small disupresi",
          ess_agg["criteria"][0]["audit_ess"] is None
          and ess_agg["overall"].get(
              "suppressed_differencing_guard") is True,
          ess_agg["criteria"][0])
    # n_overturned/outcome not may memulihkan non-appeal=1.
    comp = aggregate_v2(
        [event_v2(11000 + i, appealed=True, overturned=True,
                  override_reason="FALSE_LOCUS",
                  adjudicator_independent=True,
                  appeal_friction_bucket="LOW",
                  post_override_outcome="NONE_OBSERVED")
         for i in range(99)]
        + [event_v2(11099)])["criteria"][0]
    check("v2 overturn not pulihkan non-appeal small",
          comp["n_overturned"] is None
          and all(v is None
                  for v in comp["post_override_outcomes"].values())
          and comp["post_override_unknown_share"] is None
          and comp["post_override_bad_outcome_rate_known"]
          is None, comp)
    print(f"self-test: OK (appeal_telemetry: {len(checks)} "
          "inspection — metadata-only fail-closed, Wilson, "
          "flag >5%, v2 denominator/audit/MNAR/suppression)")
    return 0


def read_events_file(path):
    """Read JSONL streaming with cap byte total, byte per
    line, and line empty — cap event only not membatasi
    memory input giant."""
    lines = []
    total = 0
    blanks = 0
    events = 0
    buffer = bytearray()
    offset = 0

    def accept(raw_line):
        nonlocal blanks, events
        content = raw_line[:-1] if raw_line.endswith(b"\n") \
            else raw_line
        if content.endswith(b"\r"):
            content = content[:-1]
        if len(content) > MAX_LINE_BYTES:
            raise TelemetryError(
                f"line exceed cap {MAX_LINE_BYTES} byte")
        text_line = raw_line.decode("utf-8").rstrip("\r\n")
        if not text_line.strip():
            blanks += 1
            if blanks > MAX_BLANK_LINES:
                raise TelemetryError(
                    "line empty exceed cap "
                    f"{MAX_BLANK_LINES}")
            lines.append("")
            return
        if events >= MAX_EVENTS:
            raise TelemetryError(
                f"exceed cap {MAX_EVENTS} event")
        events += 1
        lines.append(text_line)

    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_INPUT_BYTES:
                raise TelemetryError(
                    f"input exceed cap {MAX_INPUT_BYTES} byte")
            buffer.extend(chunk)
            while True:
                idx = buffer.find(b"\n", offset)
                if idx < 0:
                    if len(buffer) - offset > MAX_LINE_BYTES + 2:
                        raise TelemetryError(
                            "line exceed cap "
                            f"{MAX_LINE_BYTES} byte")
                    break
                accept(bytes(buffer[offset:idx + 1]))
                offset = idx + 1
            if offset:
                del buffer[:offset]
                offset = 0
    if buffer:
        accept(bytes(buffer))
    return parse_events_text("\n".join(lines))


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Telemetri banding metadata-only "
                    "(validation fail-closed + aggregation Wilson).")
    parser.add_argument("--self-test", action="store_true",
                        help="run self-test")
    sub = parser.add_subparsers(dest="command")
    for name in ("validate", "aggregate"):
        p = sub.add_parser(name)
        p.add_argument("path", help="file event JSONL")
    args = parser.parse_args(argv)
    if args.self_test and args.command is not None:
        print("error: --self-test must not merged sub-command",
              file=sys.stderr)
        return 2
    if args.self_test:
        return self_test()
    if args.command in ("validate", "aggregate"):
        try:
            events = read_events_file(args.path)
        except (OSError, UnicodeDecodeError) as exc:
            print(f"error: cannot read {args.path}: {exc}",
                  file=sys.stderr)
            return 1
        except TelemetryError as exc:
            print(json.dumps({"ok": False, "error": str(exc)},
                             sort_keys=True))
            return 2
        if args.command == "validate":
            print(json.dumps({"ok": True, "events": len(events)},
                             sort_keys=True))
        else:
            try:
                agg = (aggregate_v2(events)
                       if events
                       and events[0]["schema"] == SCHEMA_V2
                       else aggregate(events))
            except TelemetryError as exc:
                print(json.dumps({"ok": False,
                                  "error": str(exc)},
                                 sort_keys=True))
                return 2
            print(json.dumps(agg, indent=2, sort_keys=True))
        return 0
    parser.print_usage(sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
