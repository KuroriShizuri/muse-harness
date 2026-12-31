#!/usr/bin/env python3
"""Gate review bertanda hand HMAC-SHA256 (review gate).

Manifest review JSON bound at head_sha + base_sha +
rubric_sha256 + model_snapshot_id + status + findings + aggregate
canary, ditandatangani HMAC-SHA256 with key from env / file
key (never hardcode in code). Command:

  python3 review_gate.py create --out review.json \
      --head-sha <git-sha> --base-sha <git-sha> \
      --rubric-sha256 <64-hex> --model-snapshot-id <id> \
      --status PASS|BLOCKER|SERVICE_UNAVAILABLE \
      [--findings-file findings.json | --findings-json '[...]'] \
      --canary-total N --canary-passed N --canary-failed N
  python3 review_gate.py create-break-glass --manifest review.json \
      --out break-glass.json --actor <maintainer> --reason <reason>
  python3 review_gate.py verify review.json \
      --head-sha <git-sha> --base-sha <git-sha> \
      --rubric-sha256 <64-hex> --model-snapshot-id <id> \
      [--break-glass-manifest break-glass.json] \
      [--audit-out audit.json] [--max-age-seconds N]
  python3 review_gate.py --self-test

--rubric-sha256 and --model-snapshot-id MUST at verify (without
its second ikatan rubric/model can skipped silent-silent). --self-test
must not merged sub-command any (kombinasi -> exit 2).
Umur manifest maximum default 7 day (--max-age-seconds for
its change explicitly, 1 second s.d. 10 year; no
mode "without limit umur" — manifest replay from 1970 rejected).
Abbreviation option (--head for --head-sha) and argument duplicate
rejected: that last not win silent-silent.

Key: --key-file > env REVIEW_GATE_HMAC_KEY_FILE > env
REVIEW_GATE_HMAC_KEY. Key break-glass separate (recommended):
--break-glass-key-file > env REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE >
env REVIEW_GATE_BREAK_GLASS_HMAC_KEY; without configuration break-glass
at all key main used. Configuration that given but
Empty (--key-file "", env key/file key = "",
--break-glass-key-file "", env break-glass = "") rejected exit 2 —
never fallback/downgrade silent-silent to source other or to
key main. Key minimal 16 byte; use 32 byte random or more.
Rule empty that same valid for --findings-file,
--break-glass-manifest, --audit-out, --out, and --manifest.

Code exit verify (fail-closed, without traceback):
  0  pass (PASS valid, or SERVICE_UNAVAILABLE + break-glass valid).
  1  gate fail: manifest missing / JSON broken (not ter-parse) /
     signature missing or wrong / content ditamper / head or base
     stale (mismatch with that is hoped) / rubric or model
     mismatch / status BLOCKER / finding blocker not yet done /
     canary fail or PASS without canary / SERVICE_UNAVAILABLE without
     break-glass valid / break-glass not valid.
  2  input broken in a way schema/usage: key JSON duplicate,
     type wrong, format sha wrong, field missing/not known, enum
     wrong, key HMAC not available/too short, surrogate
     lone, nesting JSON too in, integer giant, env key
     not UTF-8, input exceed cap size, --self-test merged
     sub-command, --audit-out/--out overwrite file arbitrary,
     input/output not file regular (FIFO/device/socket/
     directory/symlink output), configuration empty explicit,
     abbreviation/duplicate argument, error parse argument. JSON that
     ter-parse but its schema wrong is class 2; file missing /
     not ter-parse is class 1. Audit JSON verify always
     tercetak to stdout, including at class 2 above and at
     error argparse (argument missing/not known/type wrong);
     at error parse, audit only to stdout because --audit-out
     itself not yet tervalidasi.

Input file (manifest, break-glass, findings, key) must
file regular: in-stat first then is opened O_NONBLOCK and in-fstat
repeat — FIFO never make process menggantung waiting
author. Output (--out/--audit-out) only may in the form of path new,
file empty, or output sejenis previous (schema same);
target exists that not regular, symlink, executable, file critical
repo, script this itself, or file arbitrary other rejected without
changed. Path below /dev, /proc, /sys rejected in a way lexical
without its touch.

Break-glass Only pass SERVICE_UNAVAILABLE, and Only in
form manifest separate bertanda hand that bound head/base +
digest manifest review. No form argument actor/reason:
actor that stated itself by caller verify not evidence
authorization maintainer. Path break-glass also require
--audit-out persisten; without file audit that succeed written,
SERVICE_UNAVAILABLE not pass. Break-glass never
pass status BLOCKER, finding blocker not yet done, canary
fail, manifest tamper/stale, or schema broken. Timestamp
break-glass must not in masa depan (> tolerance hour) and not
may mendahului created_at manifest review (e.g.. 1970).
See references/review-gate.md.

HMAC bersifat simetris: anyone that hold key can make
manifest PASS. This evidence integrity + ikatan context, not evidence
independensi reviewer. Key only may dipegang layanan reviewer
/ secret CI trusted, not author PR.
"""
import argparse
import contextlib
import hashlib
import hmac
import io
import json
import os
import math
import re
import stat as stat_mod
import secrets
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA = "review-gate/1"
SCHEMA_BREAK_GLASS = "review-gate-break-glass/1"
SCHEMA_AUDIT = "review-gate-audit/1"
STATUSES = ("PASS", "BLOCKER", "SERVICE_UNAVAILABLE")
SEVERITIES = ("blocker", "major", "minor", "info")
MAX_MANIFEST_BYTES = 1_048_576
MAX_KEY_BYTES = 65_536
MAX_JSON_DEPTH = 100
MAX_INT_DIGITS = 18
MAX_CANARY_COUNT = 1_000_000_000
MAX_MAX_AGE_SECONDS = 315_576_000  # 10 year; above this usage wrong
DEFAULT_MAX_AGE_SECONDS = 7 * 24 * 3600  # 7 day; replay old rejected
MIN_KEY_BYTES = 16
FUTURE_SKEW_SECONDS = 300

_HEX_RE = re.compile(r"^[0-9a-fA-F]+$")
_REVIEW_FIELDS = {"schema", "signature_alg", "head_sha", "base_sha",
                  "rubric_sha256", "model_snapshot_id", "status",
                  "findings", "canary", "created_at", "signature"}
_BREAK_GLASS_FIELDS = {"schema", "signature_alg", "actor", "reason",
                       "timestamp", "head_sha", "base_sha",
                       "manifest_sha256", "signature"}
_FINDING_FIELDS = {"id", "severity", "resolved", "summary"}
_CANARY_FIELDS = {"total", "passed", "failed"}


class GateError(Exception):
    """Failure clean with code exit 1 (gate) or 2 (schema)."""

    def __init__(self, code, reason):
        super().__init__(reason)
        self.code = code
        self.reason = reason


class _ParseError(Exception):
    """Error argparse that is caught main() so that verify remain
    print audit JSON (argparse default exit 2 without audit)."""


class _DuplicateKey(Exception):
    pass


class _BadConstant(Exception):
    pass


class _BadNumber(Exception):
    pass


def _short(value, limit=80):
    """Repr truncated for message error: value input can 1 MB,
    message/audit must not follow membengkak (DoS output)."""
    text = repr(value)
    return text if len(text) <= limit else text[:limit] + "...<terpotong>"


def _has_surrogate(text):
    return any(0xD800 <= ord(c) <= 0xDFFF for c in text)


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def _parse_timestamp(value, field):
    if not isinstance(value, str) or not value.strip():
        raise GateError(2, f"{field} must string timestamp ISO-8601")
    if len(value) > 64 or _has_surrogate(value):
        raise GateError(2, f"{field} not timestamp ISO-8601 valid: {_short(value)}")
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        raise GateError(2, f"{field} not timestamp ISO-8601 valid: {_short(value)}")
    if parsed.tzinfo is None:
        raise GateError(2, f"{field} must load zona time: {_short(value)}")
    return parsed


def _check_sha(value, field, lengths):
    if not isinstance(value, str):
        raise GateError(2, f"{field} must string sha, not {type(value).__name__}")
    if len(value) not in lengths or not _HEX_RE.match(value):
        want = "/".join(str(n) for n in lengths)
        raise GateError(2, f"{field} format sha wrong (must {want} hex): {_short(value)}")
    return value.lower()


def _check_text(value, field, max_len):
    if not isinstance(value, str):
        raise GateError(2, f"{field} must string, not {type(value).__name__}")
    if not value.strip():
        raise GateError(2, f"{field} must not empty")
    if len(value) > max_len:
        raise GateError(2, f"{field} exceed {max_len} character")
    if _has_surrogate(value):
        raise GateError(2, f"{field} load surrogate lone (not UTF-8 valid)")
    if any(ord(c) < 0x20 and c not in "\t\n" for c in value):
        raise GateError(2, f"{field} load character control")
    return value


def _check_int(value, field):
    # bool is subkelas int in Python — reject explicit.
    if isinstance(value, bool) or not isinstance(value, int):
        raise GateError(2, f"{field} must integer, not {type(value).__name__}")
    if value < 0:
        raise GateError(2, f"{field} must not negative: {value}")
    if value > MAX_CANARY_COUNT:
        raise GateError(2, f"{field} exceed limit {MAX_CANARY_COUNT}: {value}")
    return value


def _object_no_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise _DuplicateKey(key)
        obj[key] = value
    return obj


def _reject_constant(name):
    raise _BadConstant(name)


def _parse_int_strict(text):
    # Integer giant (ribuan digit) is input broken class 2,
    # not failure gate; batasi before konversi int Python
    # (that also have limit digit itself and throw ValueError).
    digits = text[1:] if text[:1] in "+-" else text
    if len(digits) > MAX_INT_DIGITS:
        raise _BadNumber(f"integer exceed {MAX_INT_DIGITS} digit")
    return int(text)


def _parse_float_strict(text):
    if len(text) > 64:
        raise _BadNumber("float too long")
    value = float(text)
    if not math.isfinite(value):
        raise _BadNumber("float not until")
    return value


def _check_json_depth(text, what):
    """Cap nesting before json.loads: nesting puluhan thousand make
    parser rekursif throw RecursionError. Scan byte demi byte
    with kesadaran string/escape; parenthesis inside string not
    nesting. Schema valid only need depth ~3."""
    depth = 0
    in_string = False
    escaped = False
    for ch in text:
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch in "[{":
            depth += 1
            if depth > MAX_JSON_DEPTH:
                raise GateError(2, f"{what}: nesting JSON exceed "
                                   f"{MAX_JSON_DEPTH} level")
        elif ch in "]}":
            depth = max(0, depth - 1)


def _check_no_surrogates(obj, what):
    """Surrogate lone (e.g.. \\ud800) ter-parse by json Python
    but not Unicode valid: encode UTF-8 canonical will explode.
    Reject in entire structure (key + value), iteratif."""
    stack = [obj]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            if _has_surrogate(item):
                raise GateError(2, f"{what}: string load surrogate lone "
                                   "(not UTF-8 valid)")
        elif isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


def parse_json_bytes(data, what, syntax_code=1):
    """Parse JSON strict: key duplicate / surrogate / nesting /
    integer giant / constant -> exit 2, sintaks broken ->
    syntax_code (1 for manifest: class missing/broken; 2 for
    input create)."""
    if len(data) > MAX_MANIFEST_BYTES:
        raise GateError(2, f"{what} exceed limit {MAX_MANIFEST_BYTES} byte")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise GateError(syntax_code, f"{what} not UTF-8 valid")
    _check_json_depth(text, what)
    try:
        parsed = json.loads(text, object_pairs_hook=_object_no_duplicates,
                            parse_constant=_reject_constant,
                            parse_int=_parse_int_strict,
                            parse_float=_parse_float_strict)
    except _DuplicateKey as exc:
        raise GateError(2, f"{what}: key JSON duplicate: {_short(exc.args[0])}")
    except _BadConstant as exc:
        raise GateError(2, f"{what}: constant JSON not valid: {exc.args[0]}")
    except _BadNumber as exc:
        raise GateError(2, f"{what}: number not valid: {exc.args[0]}")
    except RecursionError:
        raise GateError(2, f"{what}: nesting JSON too in")
    except ValueError:
        raise GateError(syntax_code, f"{what} broken: JSON not ter-parse")
    _check_no_surrogates(parsed, what)
    return parsed


_SYSTEM_PREFIXES = ("/dev", "/proc", "/sys")


def _check_path_not_empty(path, label):
    """Path that given explicit but empty is configuration
    broken (exit 2), not "not given" — without check this value
    empty falling silent-silent to fallback (findings empty, key
    main, without audit)."""
    if path is not None and path == "":
        raise GateError(2, f"{label} empty: path explicit empty "
                           "rejected, no fallback silent-silent")
    return path


def _is_system_path(path):
    """True if path (normalized lexical, without touch
    filesystem) be located in /dev, /proc, or /sys. Checked before
    stat/open any: file spesial device never is opened,
    read, or ditimpa by gate this."""
    absolute = os.path.abspath(str(path))
    return any(absolute == prefix or absolute.startswith(prefix + "/")
               for prefix in _SYSTEM_PREFIXES)


def read_bytes(path, what, missing_code=1, max_bytes=MAX_MANIFEST_BYTES):
    """Read file REGULAR with cap size. Sequence anti-hang:
    reject path empty/system in a way lexical, stat first (FIFO /
    device / socket / directory rejected exit 2 without is opened —
    opening FIFO for read menggantung waiting author), then
    buka O_NONBLOCK and fstat repeat (closing lomba tukar file
    between stat and open), then read streaming stop in cap+1
    (file that growing after stat remain stop in cap).
    Exceed cap / not regular -> exit 2; missing/not readable
    -> missing_code."""
    _check_path_not_empty(path, what)
    if path is None or "\x00" in str(path):
        raise GateError(2, f"{what}: path not valid {_short(str(path))}")
    if _is_system_path(path):
        raise GateError(2, f"{what}: path system/spesial rejected "
                           f"{_short(str(path))}")
    try:
        info = os.stat(path)
    except ValueError:
        raise GateError(2, f"{what}: path not valid {_short(str(path))}")
    except OSError as exc:
        raise GateError(missing_code, f"{what} cannot read "
                                      f"({_short(str(path))}): "
                                      f"{exc.strerror or exc}")
    if not stat_mod.S_ISREG(info.st_mode):
        raise GateError(2, f"{what} not file regular "
                           f"({_short(str(path))}): FIFO/device/socket/"
                           "directory rejected")
    if info.st_size > max_bytes:
        raise GateError(2, f"{what} exceed limit {max_bytes} byte "
                           f"(size {info.st_size})")
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except ValueError:
        raise GateError(2, f"{what}: path not valid {_short(str(path))}")
    except OSError as exc:
        raise GateError(missing_code, f"{what} cannot read "
                                      f"({_short(str(path))}): "
                                      f"{exc.strerror or exc}")
    chunks = []
    total = 0
    try:
        opened = os.fstat(fd)
        if not stat_mod.S_ISREG(opened.st_mode):
            raise GateError(2, f"{what} not file regular "
                               f"({_short(str(path))})")
        if opened.st_size > max_bytes:
            raise GateError(2, f"{what} exceed limit {max_bytes} byte "
                               f"(size {opened.st_size})")
        while total <= max_bytes:
            chunk = os.read(fd, min(65_536, max_bytes + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
    except GateError:
        raise
    except OSError as exc:
        raise GateError(missing_code, f"{what} cannot read "
                                      f"({_short(str(path))}): "
                                      f"{exc.strerror or exc}")
    finally:
        os.close(fd)
    if total > max_bytes:
        raise GateError(2, f"{what} exceed limit {max_bytes} byte")
    return b"".join(chunks)


def _check_field_set(obj, fields, what):
    if not isinstance(obj, dict):
        raise GateError(2, f"{what} must object JSON, not {type(obj).__name__}")
    # Signature missing = class tamper/mark-hand-wrong (exit 1),
    # not sekadar schema; field other missing/not known = exit 2.
    if "signature" in fields and "signature" not in obj:
        raise GateError(1, f"{what} without signature")
    missing = sorted(fields - set(obj))
    if missing:
        raise GateError(2, f"{what}: field must missing: "
                           f"{_short(', '.join(missing))}")
    unknown = sorted(set(obj) - fields)
    if unknown:
        raise GateError(2, f"{what}: field not known: "
                           f"{_short(', '.join(unknown))}")


def _check_signature_field(obj, what):
    sig = obj["signature"]
    if not isinstance(sig, str):
        raise GateError(2, f"{what}.signature must string, "
                           f"not {type(sig).__name__}")
    if len(sig) != 64 or not _HEX_RE.match(sig):
        raise GateError(1, f"{what}: signature wrong format (not 64 hex)")
    if obj["signature_alg"] != "HMAC-SHA256":
        raise GateError(2, f"{what}.signature_alg must 'HMAC-SHA256'")


def validate_findings(findings, what="findings"):
    if not isinstance(findings, list):
        raise GateError(2, f"{what} must list, not {type(findings).__name__}")
    seen = set()
    for i, finding in enumerate(findings):
        label = f"{what}[{i}]"
        if not isinstance(finding, dict):
            raise GateError(2, f"{label} must object, not {type(finding).__name__}")
        missing = sorted(_FINDING_FIELDS - set(finding))
        unknown = sorted(set(finding) - _FINDING_FIELDS)
        if missing or unknown:
            raise GateError(2, f"{label}: field missing {_short(missing)} / "
                               f"not known {_short(unknown)}")
        _check_text(finding["id"], f"{label}.id", 200)
        if finding["id"] in seen:
            raise GateError(2, f"{what}: id finding duplicate: {_short(finding['id'])}")
        seen.add(finding["id"])
        if finding["severity"] not in SEVERITIES:
            raise GateError(2, f"{label}.severity must wrong one {SEVERITIES}")
        if not isinstance(finding["resolved"], bool):
            raise GateError(2, f"{label}.resolved must boolean")
        _check_text(finding["summary"], f"{label}.summary", 2000)
    return findings


def validate_canary(canary, what="canary"):
    if not isinstance(canary, dict):
        raise GateError(2, f"{what} must object, not {type(canary).__name__}")
    missing = sorted(_CANARY_FIELDS - set(canary))
    unknown = sorted(set(canary) - _CANARY_FIELDS)
    if missing or unknown:
        raise GateError(2, f"{what}: field missing {_short(missing)} / "
                           f"not known {_short(unknown)}")
    total = _check_int(canary["total"], f"{what}.total")
    passed = _check_int(canary["passed"], f"{what}.passed")
    failed = _check_int(canary["failed"], f"{what}.failed")
    if passed + failed != total:
        raise GateError(2, f"{what}: passed+failed ({passed}+{failed}) != total ({total})")
    return canary


def validate_review_manifest(obj):
    _check_field_set(obj, _REVIEW_FIELDS, "manifest")
    if obj["schema"] != SCHEMA:
        raise GateError(2, f"manifest.schema must {SCHEMA!r}")
    _check_sha(obj["head_sha"], "manifest.head_sha", (40, 64))
    _check_sha(obj["base_sha"], "manifest.base_sha", (40, 64))
    _check_sha(obj["rubric_sha256"], "manifest.rubric_sha256", (64,))
    _check_text(obj["model_snapshot_id"], "manifest.model_snapshot_id", 200)
    if obj["status"] not in STATUSES:
        raise GateError(2, f"manifest.status must wrong one {STATUSES}")
    validate_findings(obj["findings"], "manifest.findings")
    validate_canary(obj["canary"], "manifest.canary")
    _parse_timestamp(obj["created_at"], "manifest.created_at")
    _check_signature_field(obj, "manifest")
    return obj


def validate_break_glass_manifest(obj):
    _check_field_set(obj, _BREAK_GLASS_FIELDS, "manifest break-glass")
    if obj["schema"] != SCHEMA_BREAK_GLASS:
        raise GateError(2, f"manifest break-glass.schema must {SCHEMA_BREAK_GLASS!r}")
    _check_text(obj["actor"], "break-glass.actor", 200)
    _check_text(obj["reason"], "break-glass.reason", 1000)
    _parse_timestamp(obj["timestamp"], "break-glass.timestamp")
    _check_sha(obj["head_sha"], "break-glass.head_sha", (40, 64))
    _check_sha(obj["base_sha"], "break-glass.base_sha", (40, 64))
    _check_sha(obj["manifest_sha256"], "break-glass.manifest_sha256", (64,))
    _check_signature_field(obj, "manifest break-glass")
    return obj


def canonical_bytes(obj, include_signature=False):
    payload = obj if include_signature else {
        k: v for k, v in obj.items() if k != "signature"}
    try:
        return json.dumps(payload, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False).encode("utf-8")
    except (UnicodeEncodeError, ValueError, RecursionError):
        raise GateError(2, "content cannot dikanonisasi (surrogate / "
                           "number giant / nesting)")


def manifest_digest(obj):
    """Digest content manifest including signature, on form
    canonical — memformat repeat / sorting key file not
    change digest; change content any its change."""
    return hashlib.sha256(canonical_bytes(obj, include_signature=True)).hexdigest()


def sign(obj_without_signature, key):
    sig = hmac.new(key, canonical_bytes(obj_without_signature),
                   hashlib.sha256).hexdigest()
    signed = dict(obj_without_signature)
    signed["signature"] = sig
    return signed


def signature_ok(obj, key):
    expected = hmac.new(key, canonical_bytes(obj), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, obj["signature"].lower())


def load_key(explicit_file, env_file, env_value, label):
    """Key from file explicit > env file > env value.
    Without key / too short -> exit 2 (configuration), not
    ever fallback to key default any. Source selected that
    Empty (argument "" or env terpasang = "") also exit 2:
    configuration empty explicit not falling silent-silent to source
    next."""
    if explicit_file is not None:
        _check_path_not_empty(explicit_file, f"file key {label}")
        raw = read_bytes(explicit_file, f"file key {label}",
                         missing_code=2, max_bytes=MAX_KEY_BYTES)
        key = raw.rstrip(b"\r\n")
    elif env_file in os.environ:
        _check_path_not_empty(os.environ[env_file], f"env {env_file}")
        raw = read_bytes(os.environ[env_file], f"file key {label}",
                         missing_code=2, max_bytes=MAX_KEY_BYTES)
        key = raw.rstrip(b"\r\n")
    elif env_value in os.environ:
        if os.environ[env_value] == "":
            raise GateError(2, f"env {env_value} empty: configuration "
                               "key empty explicit rejected, not "
                               "exists fallback silent-silent")
        value = os.environ[env_value]
        # Env not UTF-8 valid arriving as surrogate (surrogateescape):
        # configuration broken class 2, not failure gate class 1.
        if _has_surrogate(value):
            raise GateError(2, f"env {env_value} not UTF-8 valid")
        if len(value) > MAX_KEY_BYTES:
            raise GateError(2, f"env {env_value} exceed limit "
                               f"{MAX_KEY_BYTES} byte")
        try:
            key = value.encode("utf-8")
        except UnicodeEncodeError:
            raise GateError(2, f"env {env_value} not UTF-8 valid")
        if len(key) > MAX_KEY_BYTES:
            raise GateError(2, f"env {env_value} exceed limit "
                               f"{MAX_KEY_BYTES} byte")
    else:
        raise GateError(2, f"key {label} not available: content --key-file / "
                           f"env {env_file} / env {env_value}")
    if len(key) < MIN_KEY_BYTES:
        raise GateError(2, f"key {label} too short "
                           f"(< {MIN_KEY_BYTES} byte)")
    return key


def main_key(args):
    return load_key(getattr(args, "key_file", None),
                    "REVIEW_GATE_HMAC_KEY_FILE", "REVIEW_GATE_HMAC_KEY",
                    "utama")


def break_glass_key(args, fallback):
    """Key break-glass separate if DIKONFIGURASI — including
    configuration empty, that rejected load_key exit 2. Only if
    no configuration break-glass at all (argument not
    given and second env not terpasang) key main used;
    env/argument empty never downgrade silent-silent to key
    main."""
    explicit = getattr(args, "break_glass_key_file", None)
    if explicit is not None \
            or "REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE" in os.environ \
            or "REVIEW_GATE_BREAK_GLASS_HMAC_KEY" in os.environ:
        return load_key(explicit, "REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE",
                        "REVIEW_GATE_BREAK_GLASS_HMAC_KEY", "break-glass")
    return fallback


def _critical_output_paths():
    """File that never may ditimpa output gate:
    script this itself and file critical repo in its around (if
    script run from tree repo). Protection this berlapis in
    on check schema output-sejenis in _check_output_target."""
    try:
        script = Path(__file__).resolve()
    except (OSError, RuntimeError, ValueError):
        return set(), None
    repo = script.parent.parent
    names = ("SKILL.md", "SKILL.id.md", "README.md", "CHANGELOG.md",
             "SECURITY.md", "CONTRIBUTING.md", "CI.md",
             "invariants.yaml", "LICENSE")
    critical = {script, repo / "references" / "review-gate.md"}
    critical.update(repo / name for name in names)
    critical.add(script.parent / "ci_calibration.py")
    return critical, script


def _check_output_target(path, label, expected_schema):
    """Target output (--out/--audit-out) must not overwrite
    file arbitrary or spesial. That is allowed only: path that
    not yet exists, file regular empty, or output sejenis
    previous (JSON with schema that same — rerun CI overwrite
    audit/manifest its old itself). Rejected exit 2 without changed:
    path empty/system (/dev, /proc, /sys — lexical, without
    touched), target exists not regular (FIFO/device/socket/
    directory), symlink (including to file regular), file
    executable / script, file critical repo, script this itself
    (including hardlink), path inside .git, and file regular
    other any that its content not output sejenis."""
    _check_path_not_empty(path, label)
    if path is None or "\x00" in str(path) or str(path).endswith("/"):
        raise GateError(2, f"{label}: path not valid {_short(str(path))}")
    if _is_system_path(path):
        raise GateError(2, f"{label}: path system/spesial rejected "
                           f"{_short(str(path))}")
    target = Path(path)
    # Directory parent ter-resolve (symlink parent to /dev dsb. remain
    # caught) without me-resolve component last.
    try:
        parent = (target.parent or Path(".")).resolve()
    except (OSError, RuntimeError, ValueError):
        parent = Path(os.path.abspath(str(target.parent or ".")))
    resolved = parent / target.name
    if any(str(resolved) == prefix
           or str(resolved).startswith(prefix + "/")
           for prefix in _SYSTEM_PREFIXES):
        raise GateError(2, f"{label}: path system/spesial rejected "
                           f"{_short(str(path))}")
    if ".git" in resolved.parts:
        raise GateError(2, f"{label} inside .git rejected "
                           f"{_short(str(path))}")
    critical, script = _critical_output_paths()
    if resolved in critical:
        raise GateError(2, f"{label} must not overwrite file "
                           f"critical {_short(str(path))}")
    # lstat after check parent system: parent symlink to path system
    # rejected without men-stat file spesial in its back.
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        info = None
    except (OSError, ValueError) as exc:
        detail = getattr(exc, "strerror", None) or type(exc).__name__
        raise GateError(2, f"{label} cannot checked "
                           f"({_short(str(path))}): {detail}")
    if target.suffix in (".py", ".sh", ".bash", ".zsh"):
        raise GateError(2, f"{label} suffix script rejected "
                           f"{_short(str(path))}")
    if info is None:
        return
    if stat_mod.S_ISLNK(info.st_mode):
        raise GateError(2, f"{label} is symlink, rejected "
                           f"{_short(str(path))}")
    if not stat_mod.S_ISREG(info.st_mode):
        raise GateError(2, f"{label} exists but not file regular "
                           f"({_short(str(path))}): FIFO/device/socket/"
                           "directory rejected")
    if script is not None:
        try:
            if os.path.samefile(path, script):
                raise GateError(2, f"{label} must not overwrite script "
                                   "review_gate.py itself")
        except GateError:
            raise
        except (OSError, ValueError):
            pass
        if parent == script.parent and target.suffix == ".py":
            raise GateError(2, f"{label} must not overwrite script "
                               f"{_short(str(path))}")
    if info.st_mode & 0o111 or target.suffix in (".py", ".sh", ".bash",
                                                 ".zsh"):
        raise GateError(2, f"{label} is file executable/script, "
                           f"rejected {_short(str(path))}")
    if info.st_size == 0:
        return
    if info.st_size > MAX_MANIFEST_BYTES:
        raise GateError(2, f"{label} exists and exceed limit "
                           f"{MAX_MANIFEST_BYTES} byte; reject overwrite "
                           f"{_short(str(path))}")
    try:
        existing = parse_json_bytes(
            read_bytes(path, label, missing_code=2), label, syntax_code=2)
    except GateError:
        raise GateError(2, f"{label} overwrite file arbitrary that exists "
                           f"rejected {_short(str(path))}: only path "
                           "new, file empty, or output sejenis "
                           f"({expected_schema}) that may ditimpa")
    if not isinstance(existing, dict) \
            or existing.get("schema") != expected_schema:
        raise GateError(2, f"{label} overwrite file arbitrary that exists "
                           f"rejected {_short(str(path))}: only path "
                           "new, file empty, or output sejenis "
                           f"({expected_schema}) that may ditimpa")


def write_json_atomic(path, obj, expected_schema, label="keluaran"):
    _check_output_target(path, label, expected_schema)
    target = Path(path)
    try:
        fd, tmp = tempfile.mkstemp(dir=str(target.parent or "."),
                                   prefix=target.name + ".", suffix=".tmp")
    except (OSError, ValueError) as exc:
        detail = getattr(exc, "strerror", None) or type(exc).__name__
        raise GateError(2, f"cannot write {_short(str(path))}: {detail}")
    try:
        # ensure_ascii: audit/manifest remain written although path or
        # reason load surrogate from argv/env (escape \udcXX).
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=True, indent=2, sort_keys=True)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        # Check repeat exact before rename: target that ditukar become
        # FIFO/symlink/file arbitrary after check early remain
        # rejected (window lomba menyempit; rename itself not
        # ever write menembus symlink/hardlink target).
        _check_output_target(path, label, expected_schema)
        os.replace(tmp, target)
    except GateError:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise
    except (OSError, UnicodeEncodeError, ValueError) as exc:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        detail = getattr(exc, "strerror", None) or type(exc).__name__
        raise GateError(2, f"cannot write {_short(str(path))}: {detail}")
    # Persistensi directory after rename: best-effort (audit
    # break-glass must persisten, not only exists in page cache).
    with contextlib.suppress(OSError, ValueError):
        dir_fd = os.open(str(target.parent or "."), os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)


def _print_json(obj):
    print(json.dumps(obj, ensure_ascii=True, sort_keys=True))


def _same_path(a, b):
    """True if two path menunjuk file that same (including through
    symlink/hardlink): output must not overwrite input."""
    if a is None or b is None or a == "" or b == "":
        return False
    if _is_system_path(a) or _is_system_path(b):
        # Do not me-resolve/touch path spesial; samakan lexical.
        return os.path.abspath(str(a)) == os.path.abspath(str(b))
    try:
        if Path(a).resolve() == Path(b).resolve():
            return True
    except (OSError, RuntimeError, ValueError):
        pass
    try:
        return os.path.samefile(a, b)
    except (OSError, ValueError):
        return False


def _reject_output_overwrite(out, protected, label):
    for path in protected:
        if path and _same_path(out, path):
            raise GateError(2, f"{label} must not overwrite file "
                               f"input {_short(str(path))}")


def _protected_key_paths(args):
    paths = [getattr(args, "key_file", None),
             getattr(args, "break_glass_key_file", None),
             os.environ.get("REVIEW_GATE_HMAC_KEY_FILE"),
             os.environ.get("REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE")]
    return [p for p in paths if p]


def cmd_create(args):
    head = _check_sha(args.head_sha, "--head-sha", (40, 64))
    base = _check_sha(args.base_sha, "--base-sha", (40, 64))
    rubric = _check_sha(args.rubric_sha256, "--rubric-sha256", (64,))
    _check_text(args.model_snapshot_id, "--model-snapshot-id", 200)
    _check_path_not_empty(args.out, "--out")
    _check_path_not_empty(args.findings_file, "--findings-file")
    if args.findings_file is not None and args.findings_json is not None:
        raise GateError(2, "--findings-file and --findings-json saling eksklusif")
    _check_output_target(args.out, "--out", SCHEMA)
    _reject_output_overwrite(
        args.out, [args.findings_file] + _protected_key_paths(args), "--out")
    if args.findings_file is not None:
        findings = parse_json_bytes(
            read_bytes(args.findings_file, "file findings", missing_code=2),
            "file findings", syntax_code=2)
    elif args.findings_json is not None:
        if len(args.findings_json) > MAX_MANIFEST_BYTES:
            raise GateError(2, f"--findings-json exceed limit "
                               f"{MAX_MANIFEST_BYTES} byte")
        try:
            raw_findings = args.findings_json.encode("utf-8")
        except UnicodeEncodeError:
            raise GateError(2, "--findings-json not UTF-8 valid")
        findings = parse_json_bytes(raw_findings, "--findings-json",
                                    syntax_code=2)
    else:
        findings = []
    validate_findings(findings)
    canary = {"total": args.canary_total, "passed": args.canary_passed,
              "failed": args.canary_failed}
    validate_canary(canary)
    created_at = args.created_at if args.created_at is not None \
        else _now_iso()
    created = _parse_timestamp(created_at, "--created-at")
    if created > datetime.now(timezone.utc) + timedelta(seconds=FUTURE_SKEW_SECONDS):
        raise GateError(2, "--created-at too far in masa depan")
    key = main_key(args)
    # create only check schema then menandatangani; consistency
    # status/findings/canary ditegakkan verify (pertahanan berlapis:
    # penandatangan trusted, verify not percaya consistency).
    manifest = sign({
        "schema": SCHEMA, "signature_alg": "HMAC-SHA256",
        "head_sha": head, "base_sha": base, "rubric_sha256": rubric,
        "model_snapshot_id": args.model_snapshot_id, "status": args.status,
        "findings": findings, "canary": canary, "created_at": created_at,
    }, key)
    validate_review_manifest(manifest)
    write_json_atomic(args.out, manifest, SCHEMA, "--out")
    _print_json({"ok": True, "out": args.out, "status": args.status,
                 "head_sha": head, "base_sha": base,
                 "manifest_sha256": manifest_digest(manifest)})
    return 0


def cmd_create_break_glass(args):
    _check_text(args.actor, "--actor", 200)
    _check_text(args.reason, "--reason", 1000)
    _check_path_not_empty(args.out, "--out")
    _check_path_not_empty(args.manifest, "--manifest")
    _check_output_target(args.out, "--out", SCHEMA_BREAK_GLASS)
    _reject_output_overwrite(
        args.out, [args.manifest] + _protected_key_paths(args), "--out")
    timestamp = args.timestamp if args.timestamp is not None \
        else _now_iso()
    bg_time = _parse_timestamp(timestamp, "--timestamp")
    if bg_time > datetime.now(timezone.utc) + timedelta(
            seconds=FUTURE_SKEW_SECONDS):
        raise GateError(2, "--timestamp break-glass too far in masa depan")
    review = validate_review_manifest(parse_json_bytes(
        read_bytes(args.manifest, "manifest review"), "manifest review"))
    if not signature_ok(review, main_key(args)):
        raise GateError(1, "manifest review: signature wrong / content ditamper; "
                           "break-glass not made")
    if review["status"] != "SERVICE_UNAVAILABLE":
        raise GateError(2, "break-glass only for status SERVICE_UNAVAILABLE, "
                           f"not {review['status']}")
    review_created = _parse_timestamp(review["created_at"],
                                      "manifest.created_at")
    if bg_time < review_created - timedelta(seconds=FUTURE_SKEW_SECONDS):
        raise GateError(2, "--timestamp break-glass mendahului manifest "
                           "review (e.g.. 1970); break-glass cannot "
                           "diterbitkan before review that diloloskan")
    key = break_glass_key(args, main_key(args))
    bg = sign({
        "schema": SCHEMA_BREAK_GLASS, "signature_alg": "HMAC-SHA256",
        "actor": args.actor, "reason": args.reason, "timestamp": timestamp,
        "head_sha": review["head_sha"].lower(),
        "base_sha": review["base_sha"].lower(),
        "manifest_sha256": manifest_digest(review),
    }, key)
    validate_break_glass_manifest(bg)
    write_json_atomic(args.out, bg, SCHEMA_BREAK_GLASS, "--out")
    _print_json({"ok": True, "out": args.out, "actor": args.actor,
                 "head_sha": bg["head_sha"], "base_sha": bg["base_sha"],
                 "manifest_sha256": bg["manifest_sha256"]})
    return 0


def _load_break_glass(args, audit, review, expected_head, expected_base,
                      key, review_created):
    """Validation manifest break-glass bertanda hand (the only
    form that exists; no argument actor/reason) and record to
    audit. Return True if exists break-glass valid. Manifest
    must bertanda hand valid, bound head/base + digest manifest
    review this, and timestamp-nya waras: not in masa depan and
    not mendahului manifest review (1970 = rejected)."""
    _check_path_not_empty(args.break_glass_manifest,
                          "--break-glass-manifest")
    if args.break_glass_manifest is None:
        return False
    bg = validate_break_glass_manifest(parse_json_bytes(
        read_bytes(args.break_glass_manifest, "manifest break-glass"),
        "manifest break-glass"))
    if not signature_ok(bg, break_glass_key(args, key)):
        raise GateError(1, "manifest break-glass: signature wrong / "
                           "content ditamper")
    if bg["head_sha"].lower() != expected_head \
            or bg["base_sha"].lower() != expected_base:
        raise GateError(1, "manifest break-glass stale: head/base not "
                           "match with that is hoped")
    if bg["manifest_sha256"].lower() != manifest_digest(review):
        raise GateError(1, "manifest break-glass not bound manifest "
                           "review this (digest different)")
    bg_time = _parse_timestamp(bg["timestamp"], "break-glass.timestamp")
    if bg_time > datetime.now(timezone.utc) + timedelta(
            seconds=FUTURE_SKEW_SECONDS):
        raise GateError(1, "manifest break-glass from masa depan "
                           "(timestamp > now + tolerance hour)")
    if bg_time < review_created - timedelta(seconds=FUTURE_SKEW_SECONDS):
        raise GateError(1, "manifest break-glass mendahului manifest "
                           "review (timestamp e.g.. 1970)")
    audit["break_glass"] = {
        "used": False, "source": "manifest", "actor": bg["actor"],
        "reason": bg["reason"], "timestamp": bg["timestamp"]}
    return True


def cmd_verify(args):
    audit = {"schema": SCHEMA_AUDIT, "ok": False, "exit_code": None,
             "decision": "BLOCKED", "reasons": [], "manifest": args.manifest,
             "manifest_file_sha256": None, "status": None,
             "head_sha": None, "base_sha": None,
             "expected_head_sha": None, "expected_base_sha": None,
             "max_age_seconds": DEFAULT_MAX_AGE_SECONDS,
             "break_glass": None}
    code = 1
    audit_out_blocked = False
    try:
        _check_path_not_empty(args.manifest, "manifest review")
        _check_path_not_empty(args.break_glass_manifest,
                              "--break-glass-manifest")
        # Audit must not overwrite input that diaudit (manifest /
        # manifest break-glass / file key) or file
        # arbitrary/spesial any: that destroying evidence that
        # currently is verified. Target exists only may audit old
        # sejenis or file empty.
        if args.audit_out is not None:
            try:
                _check_path_not_empty(args.audit_out, "--audit-out")
                _check_output_target(args.audit_out, "--audit-out",
                                     SCHEMA_AUDIT)
                _reject_output_overwrite(
                    args.audit_out,
                    [args.manifest, args.break_glass_manifest]
                    + _protected_key_paths(args), "--audit-out")
            except GateError:
                audit_out_blocked = True
                raise
        expected_head = _check_sha(args.head_sha, "--head-sha", (40, 64))
        expected_base = _check_sha(args.base_sha, "--base-sha", (40, 64))
        audit["expected_head_sha"] = expected_head
        audit["expected_base_sha"] = expected_base
        # Rubric + model must (parser required=True; check repeat in
        # here so that path programatik also cannot its pass).
        if args.rubric_sha256 is None or args.model_snapshot_id is None:
            raise GateError(2, "--rubric-sha256 and --model-snapshot-id "
                               "must at verify")
        expected_rubric = _check_sha(args.rubric_sha256,
                                     "--rubric-sha256", (64,))
        _check_text(args.model_snapshot_id, "--model-snapshot-id", 200)
        # Umur maximum always valid: default 7 day, or value
        # explicit caller. No mode without limit — replay
        # manifest very old (e.g.. created_at 1970) rejected.
        max_age = args.max_age_seconds if args.max_age_seconds is not None \
            else DEFAULT_MAX_AGE_SECONDS
        if max_age <= 0 or max_age > MAX_MAX_AGE_SECONDS:
            raise GateError(2, "--max-age-seconds must 1.."
                               f"{MAX_MAX_AGE_SECONDS}")
        audit["max_age_seconds"] = max_age
        raw = read_bytes(args.manifest, "manifest review")
        audit["manifest_file_sha256"] = hashlib.sha256(raw).hexdigest()
        review = validate_review_manifest(
            parse_json_bytes(raw, "manifest review"))
        key = main_key(args)
        if not signature_ok(review, key):
            raise GateError(1, "manifest review: signature wrong / "
                               "content ditamper")
        # Content new is believed after signature valid.
        audit["status"] = review["status"]
        audit["head_sha"] = review["head_sha"].lower()
        audit["base_sha"] = review["base_sha"].lower()
        if audit["head_sha"] != expected_head:
            raise GateError(1, "manifest stale: head_sha mismatch with "
                               "head that is hoped")
        if audit["base_sha"] != expected_base:
            raise GateError(1, "manifest stale: base_sha mismatch with "
                               "base that is hoped")
        if review["rubric_sha256"].lower() != expected_rubric:
            raise GateError(1, "manifest stale: rubric_sha256 mismatch")
        if review["model_snapshot_id"] != args.model_snapshot_id:
            raise GateError(1, "manifest stale: model_snapshot_id mismatch")
        created = _parse_timestamp(review["created_at"], "manifest.created_at")
        now = datetime.now(timezone.utc)
        if created > now + timedelta(seconds=FUTURE_SKEW_SECONDS):
            raise GateError(1, "manifest from masa depan (created_at > "
                               "now + tolerance hour)")
        if now - created > timedelta(seconds=max_age):
            raise GateError(1, "manifest stale: umur exceed limit "
                               f"{max_age} second (--max-age-seconds, "
                               f"default {DEFAULT_MAX_AGE_SECONDS})")
        # Break-glass that given always is validated, any
        # statusnya — input explicit that broken not ignored
        # silent-silent. Validation this not pass any itself.
        has_break_glass = _load_break_glass(
            args, audit, review, expected_head, expected_base, key, created)
        blockers = []
        if review["status"] == "BLOCKER":
            blockers.append("status BLOCKER")
        unresolved = [f["id"] for f in review["findings"]
                      if f["severity"] == "blocker" and not f["resolved"]]
        if unresolved:
            shown = ", ".join(unresolved[:20])
            if len(unresolved) > 20:
                shown += f", ... (+{len(unresolved) - 20} again)"
            blockers.append("finding blocker not yet done: " + shown)
        if review["canary"]["failed"] > 0:
            blockers.append(f"canary fail: {review['canary']['failed']}/"
                            f"{review['canary']['total']}")
        if review["status"] == "PASS" and review["canary"]["total"] == 0:
            blockers.append("PASS without evidence canary (total 0)")
        if blockers:
            # Break-glass never menembus list this.
            raise GateError(1, "; ".join(blockers)
                            + " (break-glass not pass this)"
                            if has_break_glass else "; ".join(blockers))
        if review["status"] == "SERVICE_UNAVAILABLE":
            if not has_break_glass:
                raise GateError(1, "SERVICE_UNAVAILABLE without manifest "
                                   "break-glass bertanda hand")
            if args.audit_out is None:
                # Override darurat without audit persisten not pass:
                # stdout only not evidence that can diaudit its after.
                raise GateError(1, "SERVICE_UNAVAILABLE + break-glass "
                                   "must --audit-out persisten")
            audit["break_glass"]["used"] = True
            audit["decision"] = "PASS_WITH_BREAK_GLASS"
        else:
            audit["decision"] = "PASS"
        audit["ok"] = True
        code = 0
    except GateError as exc:
        code = exc.code
        audit["reasons"] = [exc.reason]
    except (UnicodeEncodeError, UnicodeDecodeError, RecursionError,
            OverflowError, ValueError) as exc:
        # Jaring pengaman class input broken: audit remain tercetak,
        # code 2 (not 1 generic without audit).
        code = 2
        audit["reasons"] = [f"input not valid: {type(exc).__name__}"]
    except Exception as exc:  # fail-closed, audit remain tercetak
        code = 1
        audit["reasons"] = [f"error internal: {type(exc).__name__}"]
    audit["exit_code"] = code
    if args.audit_out is not None and not audit_out_blocked:
        try:
            write_json_atomic(args.audit_out, audit, SCHEMA_AUDIT,
                              "--audit-out")
        except GateError as exc:
            # Audit fail written: pass (0) become fail (1)
            # fail-closed, but code fail that already exists not
            # changed (2 remain 2, 1 remain 1).
            audit["ok"] = False
            audit["decision"] = "BLOCKED"
            audit["reasons"] = audit["reasons"] + [exc.reason]
            if code == 0:
                code = 1
            audit["exit_code"] = code
    _print_json(audit)
    return code


class _GateArgumentParser(argparse.ArgumentParser):
    """Parser that throw _ParseError instead-instead print usage to
    stderr + SystemExit(2): main() its change become JSON error,
    and for verify become audit JSON — audit verify always
    tercetak, including argument missing/not known/type wrong/
    abbreviation/duplicate. --help remain behavior argparse ordinary."""

    def error(self, message):
        raise _ParseError(message)


class _UniqueAction(argparse.Action):
    """Argument that same given two times rejected: value last
    not win silent-silent on value first (e.g.. --head-sha valid
    then --head-sha other, or --audit-out double)."""

    def __call__(self, parser, namespace, values, option_string=None):
        seen = getattr(namespace, "_seen_options", None)
        if seen is None:
            seen = set()
            namespace._seen_options = seen
        if self.dest in seen:
            raise argparse.ArgumentError(
                self, f"argument duplicate: {option_string or self.dest}")
        seen.add(self.dest)
        if self.nargs == 0:
            setattr(namespace, self.dest, self.const)
        else:
            setattr(namespace, self.dest, values)


def build_parser():
    # allow_abbrev=False in all level: abbreviation option
    # (--head for --head-sha) rejected, not guessed.
    ap = _GateArgumentParser(
        allow_abbrev=False,
        description="Gate review bertanda hand HMAC-SHA256 "
                    "(create / create-break-glass / verify).")

    def add(parser, *names, **kwargs):
        if kwargs.get("action") == "store_true":
            kwargs["action"] = _UniqueAction
            kwargs.setdefault("nargs", 0)
            kwargs.setdefault("const", True)
            kwargs.setdefault("default", False)
        else:
            kwargs.setdefault("action", _UniqueAction)
        return parser.add_argument(*names, **kwargs)

    add(ap, "--self-test", action="store_true",
        help="run self-test (must not merged sub-command)")
    sub = ap.add_subparsers(dest="command")

    def key_args(parser):
        add(parser, "--key-file", default=None,
                            help="file key HMAC main (besides env "
                                 "REVIEW_GATE_HMAC_KEY_FILE / "
                                 "REVIEW_GATE_HMAC_KEY)")

    def bg_key_args(parser):
        add(parser, "--break-glass-key-file", default=None,
                            help="file key HMAC break-glass separate")

    p = sub.add_parser("create", allow_abbrev=False, help="buat + tandatangani manifest review")
    key_args(p)
    add(p, "--out", required=True)
    add(p, "--head-sha", required=True)
    add(p, "--base-sha", required=True)
    add(p, "--rubric-sha256", required=True)
    add(p, "--model-snapshot-id", required=True)
    add(p, "--status", required=True, choices=STATUSES)
    add(p, "--findings-file", default=None)
    add(p, "--findings-json", default=None)
    add(p, "--canary-total", required=True, type=int)
    add(p, "--canary-passed", required=True, type=int)
    add(p, "--canary-failed", required=True, type=int)
    add(p, "--created-at", default=None)

    p = sub.add_parser("create-break-glass", allow_abbrev=False,
                       help="buat manifest break-glass bertanda hand "
                            "for manifest SERVICE_UNAVAILABLE")
    key_args(p)
    bg_key_args(p)
    add(p, "--manifest", required=True)
    add(p, "--out", required=True)
    add(p, "--actor", required=True)
    add(p, "--reason", required=True)
    add(p, "--timestamp", default=None)

    p = sub.add_parser("verify", allow_abbrev=False, help="verification manifest (fail-closed)")
    key_args(p)
    bg_key_args(p)
    add(p, "manifest")
    add(p, "--head-sha", required=True)
    add(p, "--base-sha", required=True)
    add(p, "--rubric-sha256", required=True,
                   help="sha256 rubric that is hoped (must)")
    add(p, "--model-snapshot-id", required=True,
                   help="snapshot model that is hoped (must)")
    add(p, "--break-glass-manifest", default=None,
                   help="manifest break-glass bertanda hand "
                        "(the only form break-glass)")
    add(p, "--audit-out", default=None,
                   help="file audit persisten (must if break-glass "
                        "pass SERVICE_UNAVAILABLE)")
    add(p, "--max-age-seconds", default=None, type=int,
        help=f"umur manifest maximum second (default "
             f"{DEFAULT_MAX_AGE_SECONDS} = 7 day; no mode "
             "without limit)")
    return ap


def _argv_command(argv):
    """Sub-command first in argv (pass --self-test), or
    None. Used when parse fail: error parse at verify
    remain must print audit JSON."""
    for token in argv:
        if token == "--self-test":
            continue
        if token.startswith("-"):
            return None
        return token
    return None


def _verify_audit_shell(manifest, reason):
    return {"schema": SCHEMA_AUDIT, "ok": False, "exit_code": 2,
            "decision": "BLOCKED", "reasons": [reason],
            "manifest": manifest, "manifest_file_sha256": None,
            "status": None, "head_sha": None, "base_sha": None,
            "expected_head_sha": None, "expected_base_sha": None,
            "max_age_seconds": DEFAULT_MAX_AGE_SECONDS,
            "break_glass": None}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = build_parser().parse_args(argv)
    except _ParseError as exc:
        # Error argparse (argument missing/not known/type wrong/
        # abbreviation/duplicate): exit 2 without traceback. For verify
        # audit JSON always tercetak to stdout; --audit-out not
        # written because its argument itself not yet tervalidasi.
        message = str(exc)
        if len(message) > 300:
            message = message[:300] + "...<terpotong>"
        if _argv_command(argv) == "verify":
            manifest = None
            idx = argv.index("verify")
            rest = argv[idx + 1:]
            if rest and not rest[0].startswith("-"):
                manifest = rest[0]
            elif len(rest) > 1 and rest[0] == "--":
                manifest = rest[1]
            _print_json(_verify_audit_shell(
                manifest, f"argument verify not valid: {message}"))
        else:
            _print_json({"ok": False, "exit_code": 2,
                         "error": f"argument not valid: {message}"})
        return 2
    if args.self_test and args.command is not None:
        # --self-test must not overwrite/hide command
        # sungguhan: kombinasi is usage wrong, exit 2
        # (with audit if its command verify).
        if args.command == "verify":
            _print_json(_verify_audit_shell(
                getattr(args, "manifest", None),
                "--self-test must not merged sub-command"))
        else:
            _print_json({"ok": False, "exit_code": 2,
                         "error": "--self-test must not merged "
                                  "sub-perintah"})
        return 2
    if args.self_test:
        # Outside penangkap fail-closed: failure self-test must
        # hard (assert), not disguise become error gate.
        return self_test()
    try:
        if args.command == "create":
            return cmd_create(args)
        if args.command == "create-break-glass":
            return cmd_create_break_glass(args)
        if args.command == "verify":
            return cmd_verify(args)
        _print_json({"ok": False, "exit_code": 2,
                     "error": "sub-command must: create / "
                              "create-break-glass / verify / --self-test"})
        return 2
    except GateError as exc:
        _print_json({"ok": False, "exit_code": exc.code, "error": exc.reason})
        return exc.code
    except (UnicodeEncodeError, UnicodeDecodeError, RecursionError,
            OverflowError, ValueError) as exc:
        _print_json({"ok": False, "exit_code": 2,
                     "error": f"input not valid: {type(exc).__name__}"})
        return 2
    except Exception as exc:  # fail-closed, without traceback to caller
        _print_json({"ok": False, "exit_code": 1,
                     "error": f"error internal: {type(exc).__name__}: {exc}"})
        return 1


def self_test():
    checks = []
    outputs = []

    def check(name, cond):
        assert cond, name
        checks.append(name)

    head, base = "a" * 40, "b" * 40
    rubric = "c" * 64
    model = "model-snapshot-uji-1"
    key_text = secrets.token_hex(32)
    other_key_text = secrets.token_hex(32)
    bg_key_text = secrets.token_hex(32)
    env_names = ("REVIEW_GATE_HMAC_KEY", "REVIEW_GATE_HMAC_KEY_FILE",
                 "REVIEW_GATE_BREAK_GLASS_HMAC_KEY",
                 "REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE")
    saved_env = {name: os.environ.get(name) for name in env_names}

    def run(argv, env=None):
        for name in env_names:
            os.environ.pop(name, None)
        os.environ.update({"REVIEW_GATE_HMAC_KEY": key_text} if env is None
                          else env)
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                code = main(argv)
        except SystemExit as exc:  # argparse
            code = exc.code if isinstance(exc.code, int) else 2
        outputs.append(out.getvalue() + err.getvalue())
        return code, out.getvalue(), err.getvalue()

    def audit_of(out):
        return json.loads(out)

    try:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            counter = [0]

            def fresh(name):
                counter[0] += 1
                return str(d / f"{counter[0]:03d}-{name}")

            def create(status="PASS", findings=None, canary=(3, 3, 0),
                       created_at=None, env=None, head_sha=head,
                       base_sha=base, rubric_sha=rubric, model_id=model):
                path = fresh("review.json")
                argv = ["create", "--out", path, "--head-sha", head_sha,
                        "--base-sha", base_sha, "--rubric-sha256", rubric_sha,
                        "--model-snapshot-id", model_id, "--status", status,
                        "--canary-total", str(canary[0]),
                        "--canary-passed", str(canary[1]),
                        "--canary-failed", str(canary[2])]
                if findings is not None:
                    argv += ["--findings-json", json.dumps(findings)]
                if created_at is not None:
                    argv += ["--created-at", created_at]
                code, out, _ = run(argv, env=env)
                return code, path, out

            def verify(path, extra=(), env=None, head_sha=head, base_sha=base,
                       rubric_sha=rubric, model_id=model):
                # rubric/model must: helper always memasangnya once;
                # vector not-match using parameter, not argument
                # duplicate (duplicate rejected parser).
                return run(["verify", path, "--head-sha", head_sha,
                            "--base-sha", base_sha,
                            "--rubric-sha256", rubric_sha,
                            "--model-snapshot-id", model_id, *extra],
                           env=env)

            def craft(mutator, status="PASS", findings=None, canary=(3, 3, 0),
                      created_at=None, key=None):
                """Manifest bertanda hand valid with content not consistent
                (create reject partial; verify must remain reject)."""
                obj = {"schema": SCHEMA, "signature_alg": "HMAC-SHA256",
                       "head_sha": head, "base_sha": base,
                       "rubric_sha256": rubric, "model_snapshot_id": model,
                       "status": status, "findings": findings or [],
                       "canary": {"total": canary[0], "passed": canary[1],
                                  "failed": canary[2]},
                       "created_at": created_at or _now_iso()}
                mutator(obj)
                signed = sign(obj, (key or key_text).encode())
                path = fresh("craft.json")
                Path(path).write_text(json.dumps(signed), encoding="utf-8")
                return path, signed

            blocker_open = [{"id": "F-1", "severity": "blocker",
                             "resolved": False, "summary": "cacat"}]
            blocker_done = [dict(blocker_open[0], resolved=True)]
            major_open = [{"id": "F-2", "severity": "major",
                           "resolved": False, "summary": "sedang"}]

            # --- path happy ---
            code, ok_path, out = create(findings=blocker_done)
            check("create PASS -> 0", code == 0)
            check("key not leak to output create / manifest",
                  key_text not in out
                  and key_text not in Path(ok_path).read_text(encoding="utf-8"))
            code, out, _ = verify(ok_path)
            audit = audit_of(out)
            check("verify PASS valid -> 0", code == 0 and audit["ok"] is True
                  and audit["decision"] == "PASS"
                  and audit["break_glass"] is None)
            code, out, _ = verify(ok_path, ["--audit-out", str(d / "audit.json")])
            check("audit-out written + equal to stdout",
                  code == 0 and json.loads((d / "audit.json").read_text(
                      encoding="utf-8")) == audit_of(out))
            # Format repeat / sequence key change: signature canonical remain valid.
            obj = json.loads(Path(ok_path).read_text(encoding="utf-8"))
            shuffled = fresh("shuffled.json")
            Path(shuffled).write_text(
                json.dumps(dict(reversed(list(obj.items()))), indent=4),
                encoding="utf-8")
            check("verify after format repeat -> 0", verify(shuffled)[0] == 0)
            # Sha letter large normalized when create.
            code, upper_path, _ = create(head_sha=head.upper())
            check("create head letter large -> verify 0",
                  code == 0 and verify(upper_path)[0] == 0)
            # Key from file; env wrong not used if file explicit.
            key_file = d / "key.txt"
            key_file.write_text(key_text + "\n", encoding="utf-8")
            out_kf = fresh("kf.json")
            code, out, _ = run(
                ["create", "--out", out_kf, "--key-file", str(key_file),
                 "--head-sha", head, "--base-sha", base,
                 "--rubric-sha256", rubric, "--model-snapshot-id", model,
                 "--status", "PASS", "--canary-total", "1",
                 "--canary-passed", "1", "--canary-failed", "0"],
                env={"REVIEW_GATE_HMAC_KEY": other_key_text})
            check("create --key-file defeat env", code == 0)
            code, _, _ = run(["verify", out_kf, "--head-sha", head,
                              "--base-sha", base, "--rubric-sha256", rubric,
                              "--model-snapshot-id", model,
                              "--key-file", str(key_file)], env={})
            check("verify --key-file without env -> 0", code == 0)
            code, _, _ = run(["verify", out_kf, "--head-sha", head,
                              "--base-sha", base, "--rubric-sha256", rubric,
                              "--model-snapshot-id", model],
                             env={"REVIEW_GATE_HMAC_KEY_FILE": str(key_file)})
            check("verify env file key -> 0", code == 0)

            # --- configuration key ---
            check("create without key -> 2", create(env={})[0] == 2)
            check("verify without key -> 2", verify(ok_path, env={})[0] == 2)
            check("key too short -> 2",
                  verify(ok_path, env={"REVIEW_GATE_HMAC_KEY": "pendek"})[0] == 2)
            check("file key missing -> 2",
                  run(["verify", ok_path, "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model,
                       "--key-file", str(d / "tidak-ada")], env={})[0] == 2)
            check("verify key wrong -> 1 (signature)",
                  verify(ok_path, env={"REVIEW_GATE_HMAC_KEY": other_key_text})[0] == 1)

            # --- missing / broken / tamper -> 1 ---
            check("manifest missing -> 1", verify(str(d / "tidak-ada.json"))[0] == 1)
            broken = fresh("broken.json")
            Path(broken).write_text("{not json", encoding="utf-8")
            check("manifest JSON broken -> 1", verify(broken)[0] == 1)
            not_utf8 = fresh("bin.json")
            Path(not_utf8).write_bytes(b"\xff\xfe{}")
            check("manifest not UTF-8 -> 1", verify(not_utf8)[0] == 1)
            tampered = json.loads(Path(ok_path).read_text(encoding="utf-8"))
            tampered["status"] = "BLOCKER"
            tamper_path = fresh("tamper.json")
            Path(tamper_path).write_text(json.dumps(tampered), encoding="utf-8")
            check("tamper status without signature repeat -> 1",
                  verify(tamper_path)[0] == 1)
            code, blocker_path, _ = create(status="BLOCKER", findings=blocker_open)
            forged = json.loads(Path(blocker_path).read_text(encoding="utf-8"))
            forged["status"] = "PASS"
            forged["findings"][0]["resolved"] = True
            forged_path = fresh("forged.json")
            Path(forged_path).write_text(json.dumps(forged), encoding="utf-8")
            check("BLOCKER dipalsukan become PASS -> 1", verify(forged_path)[0] == 1)
            bad_sig = json.loads(Path(ok_path).read_text(encoding="utf-8"))
            bad_sig["signature"] = "0" * 64
            bad_sig_path = fresh("badsig.json")
            Path(bad_sig_path).write_text(json.dumps(bad_sig), encoding="utf-8")
            check("signature wrong format valid -> 1", verify(bad_sig_path)[0] == 1)
            no_sig = {k: v for k, v in bad_sig.items() if k != "signature"}
            no_sig_path = fresh("nosig.json")
            Path(no_sig_path).write_text(json.dumps(no_sig), encoding="utf-8")
            check("signature missing -> 1", verify(no_sig_path)[0] == 1)
            bad_sig["signature"] = "bukan-hex"
            Path(bad_sig_path).write_text(json.dumps(bad_sig), encoding="utf-8")
            check("signature wrong format -> 1", verify(bad_sig_path)[0] == 1)

            # --- schema broken -> 2 (before check signature) ---
            dup = fresh("dup.json")
            text = Path(ok_path).read_text(encoding="utf-8")
            Path(dup).write_text('{"status": "PASS", ' + text[1:], encoding="utf-8")
            check("key JSON duplicate level on -> 2", verify(dup)[0] == 2)
            dup_nested, _ = craft(lambda o: None)
            nested_text = Path(dup_nested).read_text(encoding="utf-8").replace(
                '"total": 3', '"total": 3, "total": 3')
            Path(dup_nested).write_text(nested_text, encoding="utf-8")
            check("key JSON duplicate nested (canary) -> 2",
                  verify(dup_nested)[0] == 2)
            for name, mutate in [
                ("type status int", lambda o: o.update(status=1)),
                ("type findings dict", lambda o: o.update(findings={})),
                ("type resolved string", lambda o: o.update(findings=[
                    {"id": "F", "severity": "minor", "resolved": "ya",
                     "summary": "x"}])),
                ("type canary.total bool", lambda o: o["canary"].update(total=True)),
                ("type canary.total float", lambda o: o["canary"].update(total=3.0)),
                ("type head_sha int", lambda o: o.update(head_sha=123)),
                ("sha head short", lambda o: o.update(head_sha="abc123")),
                ("sha head not hex", lambda o: o.update(head_sha="z" * 40)),
                ("sha rubric 40 hex", lambda o: o.update(rubric_sha256="c" * 40)),
                ("sha base empty", lambda o: o.update(base_sha="")),
                ("status enum wrong", lambda o: o.update(status="LOLOS")),
                ("severity enum wrong", lambda o: o.update(findings=[
                    {"id": "F", "severity": "kritis", "resolved": False,
                     "summary": "x"}])),
                ("field not known", lambda o: o.update(extra="x")),
                ("field model missing", lambda o: o.pop("model_snapshot_id")),
                ("model empty", lambda o: o.update(model_snapshot_id="  ")),
                ("created_at without zona", lambda o: o.update(
                    created_at="2026-01-01T00:00:00")),
                ("created_at broken", lambda o: o.update(created_at="kemarin")),
                ("canary arithmetic wrong", lambda o: o["canary"].update(passed=2)),
                ("canary negative", lambda o: o["canary"].update(
                    total=2, passed=3, failed=-1)),
                ("id finding duplicate", lambda o: o.update(
                    findings=major_open + major_open)),
                ("schema wrong", lambda o: o.update(schema="lain/1")),
            ]:
                path, _ = craft(mutate)
                check(f"schema: {name} -> 2", verify(path)[0] == 2)
            sig_int = json.loads(Path(ok_path).read_text(encoding="utf-8"))
            sig_int["signature"] = 123
            sig_int_path = fresh("sig-int.json")
            Path(sig_int_path).write_text(json.dumps(sig_int), encoding="utf-8")
            check("schema: type signature int -> 2", verify(sig_int_path)[0] == 2)
            top_list = fresh("list.json")
            Path(top_list).write_text("[]", encoding="utf-8")
            check("manifest level on list -> 2", verify(top_list)[0] == 2)
            nan_path = fresh("nan.json")
            Path(nan_path).write_text('{"x": NaN}', encoding="utf-8")
            check("constant NaN -> 2", verify(nan_path)[0] == 2)
            check("create sha wrong -> 2", create(head_sha="xyz")[0] == 2)
            check("create rubric wrong -> 2", create(rubric_sha="c" * 40)[0] == 2)
            check("create status outside choices -> 2",
                  run(["create", "--out", fresh("x.json"), "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "LOLOS",
                       "--canary-total", "0", "--canary-passed", "0",
                       "--canary-failed", "0"])[0] == 2)
            check("verify without --head-sha -> 2 (argparse)",
                  run(["verify", ok_path, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model])[0] == 2)
            check("verify without --rubric-sha256 -> 2 (must)",
                  run(["verify", ok_path, "--head-sha", head,
                       "--base-sha", base,
                       "--model-snapshot-id", model])[0] == 2)
            check("verify without --model-snapshot-id -> 2 (must)",
                  run(["verify", ok_path, "--head-sha", head,
                       "--base-sha", base,
                       "--rubric-sha256", rubric])[0] == 2)
            check("verify without rubric+model -> 2 (must)",
                  run(["verify", ok_path, "--head-sha", head,
                       "--base-sha", base])[0] == 2)
            check("verify --head-sha format wrong -> 2",
                  verify(ok_path, head_sha="pendek")[0] == 2)
            dup_findings = fresh("findings-dup.json")
            Path(dup_findings).write_text(
                '[{"id": "F", "id": "G", "severity": "minor", '
                '"resolved": true, "summary": "x"}]', encoding="utf-8")
            check("create findings key duplicate -> 2",
                  run(["create", "--out", fresh("x.json"), "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--findings-file", dup_findings, "--canary-total", "1",
                       "--canary-passed", "1", "--canary-failed", "0"])[0] == 2)

            # --- stale / ikatan ---
            check("head stale -> 1", verify(ok_path, head_sha="d" * 40)[0] == 1)
            check("base stale -> 1", verify(ok_path, base_sha="d" * 40)[0] == 1)
            check("rubric mismatch -> 1",
                  verify(ok_path, rubric_sha="d" * 64)[0] == 1)
            check("model mismatch -> 1",
                  verify(ok_path, model_id="model-lain")[0] == 1)
            old = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
            code, old_path, _ = create(created_at=old)
            check("manifest 2 day without max-age explicit -> 0 "
                  "(default 7 day)",
                  code == 0 and verify(old_path)[0] == 0)
            check("manifest old + max-age -> 1",
                  verify(old_path, ["--max-age-seconds", "3600"])[0] == 1)
            check("manifest fresh + max-age -> 0",
                  verify(ok_path, ["--max-age-seconds", "3600"])[0] == 0)
            future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
            future_path, _ = craft(lambda o: None, created_at=future)
            check("manifest masa depan -> 1", verify(future_path)[0] == 1)

            # --- status / findings / canary ---
            check("status BLOCKER -> 1", verify(blocker_path)[0] == 1)
            code, p, _ = create(findings=blocker_open)
            check("PASS + blocker not yet done -> 1",
                  code == 0 and verify(p)[0] == 1)
            code, p, _ = create(findings=major_open)
            check("PASS + major not yet done -> 0 (kebijakan local)",
                  code == 0 and verify(p)[0] == 0)
            code, p, _ = create(canary=(3, 2, 1))
            check("PASS + canary fail -> 1", code == 0 and verify(p)[0] == 1)
            code, p, _ = create(canary=(0, 0, 0))
            check("PASS + canary total 0 -> 1", code == 0 and verify(p)[0] == 1)

            # --- SERVICE_UNAVAILABLE: form argument DELETED ---
            code, su_path, _ = create(status="SERVICE_UNAVAILABLE",
                                      canary=(0, 0, 0))
            check("create SERVICE_UNAVAILABLE -> 0", code == 0)
            code, out, _ = verify(su_path)
            check("SU without break-glass -> 1",
                  code == 1 and audit_of(out)["break_glass"] is None)
            bg_args = ["--break-glass-actor", "maintainer-uji",
                       "--break-glass-reason", "layanan reviewer down"]
            check("SU + break-glass argument actor/reason -> 2 (deleted)",
                  verify(su_path, bg_args)[0] == 2)
            check("SU + break-glass actor only -> 2 (deleted)",
                  verify(su_path, ["--break-glass-actor", "x"])[0] == 2)
            check("SU + break-glass reason only -> 2 (deleted)",
                  verify(su_path, ["--break-glass-reason", "x"])[0] == 2)
            check("BLOCKER + break-glass argument -> 2 (deleted)",
                  verify(blocker_path, bg_args)[0] == 2)
            check("PASS + break-glass argument -> 2 (deleted)",
                  verify(ok_path, bg_args)[0] == 2)
            su_tamper = json.loads(Path(su_path).read_text(encoding="utf-8"))
            su_tamper["model_snapshot_id"] = "model-lain"
            su_tamper_path = fresh("su-tamper.json")
            Path(su_tamper_path).write_text(json.dumps(su_tamper),
                                            encoding="utf-8")
            code, su_blocker_path, _ = create(status="SERVICE_UNAVAILABLE",
                                              findings=blocker_open,
                                              canary=(0, 0, 0))

            # --- break-glass manifest bertanda hand ---
            bg_path = fresh("break-glass.json")
            code, out, _ = run(["create-break-glass", "--manifest", su_path,
                                "--out", bg_path, "--actor", "maintainer-uji",
                                "--reason", "layanan reviewer down"])
            check("create-break-glass -> 0", code == 0)
            code, out, _ = verify(su_path, ["--break-glass-manifest", bg_path])
            audit = audit_of(out)
            check("SU + break-glass manifest without --audit-out -> 1",
                  code == 1 and audit["decision"] == "BLOCKED"
                  and audit["break_glass"]["used"] is False
                  and "audit-out" in audit["reasons"][0])
            bg_audit = fresh("bg-audit.json")
            code, out, _ = verify(su_path, ["--break-glass-manifest", bg_path,
                                            "--audit-out", bg_audit])
            audit = audit_of(out)
            check("SU + break-glass manifest + audit-out -> 0 + persisten",
                  code == 0 and audit["decision"] == "PASS_WITH_BREAK_GLASS"
                  and audit["break_glass"]["source"] == "manifest"
                  and audit["break_glass"]["used"] is True
                  and audit["break_glass"]["actor"] == "maintainer-uji"
                  and json.loads(Path(bg_audit).read_text(
                      encoding="utf-8")) == audit)
            check("SU + break-glass + audit-out not written -> 1",
                  verify(su_path, ["--break-glass-manifest", bg_path,
                                   "--audit-out",
                                   str(d / "tidak-ada" / "audit.json")])[0] == 1)
            check("SU tamper + break-glass manifest + audit-out -> 1",
                  verify(su_tamper_path,
                         ["--break-glass-manifest", bg_path,
                          "--audit-out", fresh("audit.json")])[0] == 1)
            bg_su_blocker = fresh("bg-su-blocker.json")
            code, _, _ = run(["create-break-glass",
                              "--manifest", su_blocker_path,
                              "--out", bg_su_blocker, "--actor", "maintainer-uji",
                              "--reason", "down"])
            check("SU + blocker open + break-glass manifest -> 1",
                  code == 0 and verify(
                      su_blocker_path,
                      ["--break-glass-manifest", bg_su_blocker,
                       "--audit-out", fresh("audit.json")])[0] == 1)
            # Break-glass valid bound manifest PASS (manual; create
            # reject PASS): not terpakai, audit-out not must.
            ok_obj = json.loads(Path(ok_path).read_text(encoding="utf-8"))
            bg_for_pass = sign(
                {"schema": SCHEMA_BREAK_GLASS, "signature_alg": "HMAC-SHA256",
                 "actor": "maintainer-uji", "reason": "jaga-jaga",
                 "timestamp": _now_iso(), "head_sha": head, "base_sha": base,
                 "manifest_sha256": manifest_digest(ok_obj)},
                key_text.encode())
            bg_for_pass_path = fresh("bg-for-pass.json")
            Path(bg_for_pass_path).write_text(json.dumps(bg_for_pass),
                                              encoding="utf-8")
            code, out, _ = verify(ok_path,
                                  ["--break-glass-manifest", bg_for_pass_path])
            check("PASS valid + break-glass not need -> 0, used=False, "
                  "audit-out not must",
                  code == 0 and audit_of(out)["break_glass"]["used"] is False)
            check("create-break-glass for PASS -> 2",
                  run(["create-break-glass", "--manifest", ok_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y"])[0] == 2)
            check("create-break-glass for BLOCKER -> 2",
                  run(["create-break-glass", "--manifest", blocker_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y"])[0] == 2)
            check("create-break-glass manifest tamper -> 1",
                  run(["create-break-glass", "--manifest", su_tamper_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y"])[0] == 1)
            check("break-glass manifest missing -> 1",
                  verify(su_path, ["--break-glass-manifest",
                                   str(d / "tidak-ada.json")])[0] == 1)
            bg_obj = json.loads(Path(bg_path).read_text(encoding="utf-8"))
            bg_tamper = dict(bg_obj, actor="penyerang")
            bg_tamper_path = fresh("bg-tamper.json")
            Path(bg_tamper_path).write_text(json.dumps(bg_tamper),
                                            encoding="utf-8")
            check("break-glass manifest tamper actor -> 1",
                  verify(su_path,
                         ["--break-glass-manifest", bg_tamper_path])[0] == 1)
            # Break-glass valid for manifest SU other cannot used repeat.
            code, su2_path, _ = create(status="SERVICE_UNAVAILABLE",
                                       canary=(0, 0, 0),
                                       model_id="model-snapshot-uji-2")
            check("break-glass manifest SU other (digest different) -> 1",
                  code == 0 and verify(
                      su2_path, ["--break-glass-manifest", bg_path,
                                 "--audit-out", fresh("audit.json")],
                      model_id="model-snapshot-uji-2")[0] == 1)
            # Break-glass bound head other (ditandatangani manual).
            review_obj = json.loads(Path(su_path).read_text(encoding="utf-8"))
            bg_wrong_head = sign(
                {"schema": SCHEMA_BREAK_GLASS, "signature_alg": "HMAC-SHA256",
                 "actor": "maintainer-uji", "reason": "down",
                 "timestamp": _now_iso(), "head_sha": "d" * 40,
                 "base_sha": base,
                 "manifest_sha256": manifest_digest(review_obj)},
                key_text.encode())
            bg_wrong_path = fresh("bg-wrong-head.json")
            Path(bg_wrong_path).write_text(json.dumps(bg_wrong_head),
                                           encoding="utf-8")
            check("break-glass manifest head stale -> 1",
                  verify(su_path,
                         ["--break-glass-manifest", bg_wrong_path])[0] == 1)
            # Break-glass for BLOCKER (manual) remain not pass.
            blocker_obj = json.loads(Path(blocker_path).read_text(
                encoding="utf-8"))
            bg_blocker = sign(
                {"schema": SCHEMA_BREAK_GLASS, "signature_alg": "HMAC-SHA256",
                 "actor": "maintainer-uji", "reason": "paksa",
                 "timestamp": _now_iso(), "head_sha": head, "base_sha": base,
                 "manifest_sha256": manifest_digest(blocker_obj)},
                key_text.encode())
            bg_blocker_path = fresh("bg-blocker.json")
            Path(bg_blocker_path).write_text(json.dumps(bg_blocker),
                                             encoding="utf-8")
            check("BLOCKER + break-glass manifest -> 1",
                  verify(blocker_path,
                         ["--break-glass-manifest", bg_blocker_path])[0] == 1)
            bg_dup = fresh("bg-dup.json")
            bg_text = Path(bg_path).read_text(encoding="utf-8")
            Path(bg_dup).write_text('{"actor": "x", ' + bg_text[1:],
                                    encoding="utf-8")
            check("break-glass manifest key duplicate -> 2",
                  verify(su_path, ["--break-glass-manifest", bg_dup])[0] == 2)
            bg_bad_type = {k: v for k, v in bg_obj.items() if k != "signature"}
            bg_bad_type["actor"] = 123
            bg_bad_type = sign(bg_bad_type, key_text.encode())
            bg_bad_type_path = fresh("bg-type.json")
            Path(bg_bad_type_path).write_text(json.dumps(bg_bad_type),
                                              encoding="utf-8")
            check("break-glass manifest type wrong -> 2",
                  verify(su_path,
                         ["--break-glass-manifest", bg_bad_type_path])[0] == 2)
            # Key break-glass separate.
            bg_sep_path = fresh("bg-sep.json")
            env_sep = {"REVIEW_GATE_HMAC_KEY": key_text,
                       "REVIEW_GATE_BREAK_GLASS_HMAC_KEY": bg_key_text}
            code, _, _ = run(["create-break-glass", "--manifest", su_path,
                              "--out", bg_sep_path, "--actor", "maintainer-uji",
                              "--reason", "down"], env=env_sep)
            check("create-break-glass key separate -> 0", code == 0)
            check("verify break-glass key separate + audit-out -> 0",
                  verify(su_path, ["--break-glass-manifest", bg_sep_path,
                                   "--audit-out", fresh("audit.json")],
                         env=env_sep)[0] == 0)
            check("verify break-glass key separate without audit-out -> 1",
                  verify(su_path, ["--break-glass-manifest", bg_sep_path],
                         env=env_sep)[0] == 1)
            check("verify break-glass key separate without key that -> 1",
                  verify(su_path,
                         ["--break-glass-manifest", bg_sep_path])[0] == 1)
            # Audit fail remain JSON ter-parse + audit-out at failure.
            code, out, _ = verify(blocker_path,
                                  ["--audit-out", str(d / "audit-gagal.json")])
            check("audit failure ter-parse + written",
                  code == 1 and audit_of(out)["ok"] is False
                  and json.loads((d / "audit-gagal.json").read_text(
                      encoding="utf-8"))["exit_code"] == 1)
            check("without sub-command -> 2", run([])[0] == 2)
            head64, base64 = "e" * 64, "f" * 64
            code, p64, _ = create(head_sha=head64, base_sha=base64)
            check("head/base 64 hex (repo sha256) -> verify 0",
                  code == 0 and verify(p64, head_sha=head64,
                                       base_sha=base64)[0] == 0)
            check("audit-out cannot written -> 1 fail-closed",
                  verify(ok_path, ["--audit-out",
                                   str(d / "tidak-ada" / "audit.json")])[0] == 1)
            code, _, _ = run(["create", "--out", ok_path, "--head-sha", head,
                              "--base-sha", base, "--rubric-sha256", rubric,
                              "--model-snapshot-id", model, "--status", "PASS",
                              "--canary-total", "1", "--canary-passed", "1",
                              "--canary-failed", "0"])
            check("create overwrite manifest old in a way atomik -> verify 0",
                  code == 0 and verify(ok_path)[0] == 0)
            # --- round 2: breaker EGM ---
            # --self-test not overwrite sub-command.
            code, out, _ = run(["--self-test", "verify", ok_path,
                                "--head-sha", head, "--base-sha", base,
                                "--rubric-sha256", rubric,
                                "--model-snapshot-id", model])
            check("--self-test + verify -> 2, not self-test",
                  code == 2 and "self-test: OK" not in out)
            check("--self-test + create -> 2",
                  run(["--self-test", "create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            check("verify ... --self-test -> 2",
                  verify(ok_path, ["--self-test"])[0] == 2)

            # Surrogate lone: exit 2 + audit remain tercetak ter-parse.
            surr_path = fresh("surrogate.json")
            surr_text = Path(ok_path).read_text(encoding="utf-8").replace(
                json.dumps(model), '"\\ud800model"')
            Path(surr_path).write_text(surr_text, encoding="utf-8")
            code, out, _ = verify(surr_path)
            check("manifest surrogate lone -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            surr_key_path = fresh("surrogate-key.json")
            Path(surr_key_path).write_text(
                '{"\\ud800": 1}', encoding="utf-8")
            check("key JSON surrogate lone -> 2 + audit",
                  verify(surr_key_path)[0] == 2
                  and audit_of(verify(surr_key_path)[1])["exit_code"] == 2)
            check("create --model-snapshot-id surrogate -> 2",
                  create(model_id="\ud800model")[0] == 2)
            check("create findings-json summary surrogate -> 2",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--findings-json",
                       '[{"id": "F", "severity": "minor", '
                       '"resolved": true, "summary": "\\ud800"}]',
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            bg_surr_path = fresh("bg-surrogate.json")
            Path(bg_surr_path).write_text(
                Path(bg_path).read_text(encoding="utf-8").replace(
                    '"maintainer-uji"', '"\\ud800"'), encoding="utf-8")
            check("break-glass actor surrogate -> 2 + audit",
                  verify(su_path, ["--break-glass-manifest", bg_surr_path,
                                   "--audit-out", fresh("audit.json")])[0] == 2)

            # Nesting 50k: exit 2 + audit, without RecursionError leak.
            nest_path = fresh("nest.json")
            Path(nest_path).write_text("[" * 50_000 + "]" * 50_000,
                                       encoding="utf-8")
            code, out, _ = verify(nest_path)
            check("manifest nesting 50k -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            nest_findings = fresh("nest-findings.json")
            Path(nest_findings).write_text("[" * 50_000 + "]" * 50_000,
                                           encoding="utf-8")
            check("create findings nesting 50k -> 2",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--findings-file", nest_findings,
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            check("break-glass nesting 50k -> 2 + audit",
                  verify(su_path, ["--break-glass-manifest", nest_path,
                                   "--audit-out", fresh("audit.json")])[0] == 2)
            # Parenthesis inside string not nesting.
            code, bracket_path, _ = create(findings=[
                {"id": "F-9", "severity": "minor", "resolved": True,
                 "summary": "[" * 500 + "{" * 500}])
            check("parenthesis in string summary -> create+verify 0",
                  code == 0 and verify(bracket_path)[0] == 0)

            # Integer giant: JSON, CLI, max-age.
            giant_path = fresh("giant.json")
            Path(giant_path).write_text(
                Path(ok_path).read_text(encoding="utf-8").replace(
                    '"total": 1', '"total": ' + "9" * 10_000),
                encoding="utf-8")
            code, out, _ = verify(giant_path)
            check("manifest integer 10k digit -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            giant_unknown = fresh("giant-unknown.json")
            Path(giant_unknown).write_text(
                '{"x": ' + "9" * 5_000 + "}", encoding="utf-8")
            check("integer giant field not known -> 2",
                  verify(giant_unknown)[0] == 2)
            check("canary total above limit (bertanda hand) -> 2",
                  verify(craft(lambda o: o["canary"].update(
                      total=MAX_CANARY_COUNT + 1,
                      passed=MAX_CANARY_COUNT + 1, failed=0))[0])[0] == 2)
            check("create --canary-total 5000 digit -> 2",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--canary-total", "9" * 5_000,
                       "--canary-passed", "0",
                       "--canary-failed", "0"])[0] == 2)
            check("verify --max-age-seconds giant -> 2 + audit",
                  verify(ok_path, ["--max-age-seconds", "9" * 100])[0] == 2)
            check("verify --max-age-seconds 5000 digit -> 2",
                  verify(ok_path, ["--max-age-seconds", "9" * 5_000])[0] == 2)
            float_path = fresh("float-giant.json")
            Path(float_path).write_text('{"x": 1e9999}', encoding="utf-8")
            check("float 1e9999 (not until) -> 2", verify(float_path)[0] == 2)

            # Env key not UTF-8: exit 2 + audit (not 1 without audit).
            bad_env_key = os.fsdecode(b"\xff" * 32)
            code, out, _ = verify(
                ok_path, env={"REVIEW_GATE_HMAC_KEY": bad_env_key})
            check("env key non-UTF8 -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = verify(
                su_path, ["--break-glass-manifest", bg_path,
                          "--audit-out", fresh("audit.json")],
                env={"REVIEW_GATE_HMAC_KEY": key_text,
                     "REVIEW_GATE_BREAK_GLASS_HMAC_KEY": bad_env_key})
            check("env key break-glass non-UTF8 -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("env key exceed cap -> 2",
                  verify(ok_path, env={
                      "REVIEW_GATE_HMAC_KEY": "k" * (MAX_KEY_BYTES + 1)})[0] == 2)

            # Cap size: stat/streaming, all input file.
            big_path = fresh("big.json")
            with open(big_path, "wb") as fh:
                fh.write(b" " * (MAX_MANIFEST_BYTES + 1))
            code, out, _ = verify(big_path)
            check("manifest > cap -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("break-glass > cap -> 2",
                  verify(su_path, ["--break-glass-manifest", big_path,
                                   "--audit-out", fresh("audit.json")])[0] == 2)
            check("create findings-file > cap -> 2",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--findings-file", big_path,
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            check("create findings-json > cap -> 2",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--findings-json", " " * (MAX_MANIFEST_BYTES + 1),
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            big_key = d / "big-key.txt"
            big_key.write_bytes(b"k" * (MAX_KEY_BYTES + 1))
            check("file key > cap -> 2 + audit",
                  verify(ok_path, ["--key-file", str(big_key)],
                         env={})[0] == 2)
            check("create-break-glass manifest > cap -> 2",
                  run(["create-break-glass", "--manifest", big_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y"])[0] == 2)
            # Path system/spesial rejected lexical without touched:
            # vector using string path only, not opening/probe
            # file device any.
            check("manifest path system -> 2 + audit (lexical)",
                  verify("/dev/" + "tidak-dibuka")[0] == 2)
            check("file key path system -> 2 (lexical)",
                  verify(ok_path, ["--key-file", "/proc/" + "tidak-dibuka"],
                         env={})[0] == 2)

            # Timestamp break-glass masa depan / 1970.
            future_bg = (datetime.now(timezone.utc)
                         + timedelta(days=1)).isoformat()
            check("create-break-glass --timestamp masa depan -> 2",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y", "--timestamp", future_bg])[0] == 2)
            check("create-break-glass --timestamp 1970 -> 2",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y",
                       "--timestamp", "1970-01-01T00:00:00+00:00"])[0] == 2)
            su_obj = json.loads(Path(su_path).read_text(encoding="utf-8"))
            for label, ts in [("masa depan", future_bg),
                              ("1970", "1970-01-01T00:00:00+00:00")]:
                crafted_bg = sign(
                    {"schema": SCHEMA_BREAK_GLASS,
                     "signature_alg": "HMAC-SHA256",
                     "actor": "maintainer-uji", "reason": "down",
                     "timestamp": ts, "head_sha": head, "base_sha": base,
                     "manifest_sha256": manifest_digest(su_obj)},
                    key_text.encode())
                crafted_bg_path = fresh("bg-ts.json")
                Path(crafted_bg_path).write_text(json.dumps(crafted_bg),
                                                 encoding="utf-8")
                check(f"break-glass bertanda hand timestamp {label} -> 1",
                      verify(su_path,
                             ["--break-glass-manifest", crafted_bg_path,
                              "--audit-out", fresh("audit.json")])[0] == 1)

            # Audit-out fail: code that already exists not change.
            code, out, _ = verify(dup, ["--audit-out",
                                        str(d / "tidak-ada" / "audit.json")])
            check("schema 2 + audit-out fail -> remain 2",
                  code == 2 and audit_of(out)["exit_code"] == 2
                  and len(audit_of(out)["reasons"]) == 2)
            code, out, _ = verify(blocker_path,
                                  ["--audit-out",
                                   str(d / "tidak-ada" / "audit.json")])
            check("BLOCKER 1 + audit-out fail -> remain 1",
                  code == 1 and audit_of(out)["exit_code"] == 1)
            # Audit-out not overwrite manifest / break-glass / key.
            before = Path(ok_path).read_bytes()
            code, out, _ = verify(ok_path, ["--audit-out", ok_path])
            check("audit-out == manifest -> 2 + manifest intact",
                  code == 2 and Path(ok_path).read_bytes() == before
                  and audit_of(out)["exit_code"] == 2)
            before_bg = Path(bg_path).read_bytes()
            check("audit-out == manifest break-glass -> 2 + intact",
                  verify(su_path, ["--break-glass-manifest", bg_path,
                                   "--audit-out", bg_path])[0] == 2
                  and Path(bg_path).read_bytes() == before_bg)
            link_path = d / "audit-link.json"
            try:
                os.symlink(ok_path, link_path)
            except OSError:
                link_path = None
            if link_path is not None:
                check("audit-out symlink to manifest -> 2 + intact",
                      verify(ok_path,
                             ["--audit-out", str(link_path)])[0] == 2
                      and Path(ok_path).read_bytes() == before)
            check("audit-out == file key -> 2 + key intact",
                  verify(ok_path, ["--key-file", str(key_file),
                                   "--audit-out", str(key_file)],
                         env={})[0] == 2
                  and key_file.read_text(encoding="utf-8") == key_text + "\n")
            su_before = Path(su_path).read_bytes()
            check("create-break-glass --out == manifest -> 2 + intact",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", su_path, "--actor", "x",
                       "--reason", "y"])[0] == 2
                  and Path(su_path).read_bytes() == su_before)
            # Path NUL / limit cap / unicode valid / key binary file.
            code, out, _ = verify("manifest\x00.json")
            check("manifest path NUL -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = verify(ok_path, ["--audit-out", "audit\x00.json"])
            check("audit-out path NUL -> 2 + audit stdout",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            exact_path = fresh("exact-cap.json")
            exact_raw = Path(ok_path).read_bytes()
            Path(exact_path).write_bytes(
                exact_raw + b" " * (MAX_MANIFEST_BYTES - len(exact_raw)))
            check("manifest exact cap -> verify 0", verify(exact_path)[0] == 0)
            code, uni_path, _ = create(
                model_id="model-üñïçødé-✓",
                findings=[{"id": "F-ü", "severity": "minor",
                           "resolved": True, "summary": "summary ✓ é"}])
            check("unicode valid model/findings -> create+verify 0",
                  code == 0 and verify(
                      uni_path, model_id="model-üñïçødé-✓")[0] == 0)
            bin_key = d / "bin-key.bin"
            bin_key.write_bytes(b"\xff\xfe" * 16)
            bin_out = fresh("bin-key.json")
            code, _, _ = run(
                ["create", "--out", bin_out, "--key-file", str(bin_key),
                 "--head-sha", head, "--base-sha", base,
                 "--rubric-sha256", rubric, "--model-snapshot-id", model,
                 "--status", "PASS", "--canary-total", "1",
                 "--canary-passed", "1", "--canary-failed", "0"], env={})
            check("key binary non-UTF8 from file -> create+verify 0",
                  code == 0 and verify(bin_out, ["--key-file", str(bin_key)],
                                       env={})[0] == 0)
            hard_path = d / "audit-hardlink.json"
            try:
                os.link(ok_path, hard_path)
            except OSError:
                hard_path = None
            if hard_path is not None:
                check("audit-out hardlink to manifest -> 2 + intact",
                      verify(ok_path,
                             ["--audit-out", str(hard_path)])[0] == 2
                      and Path(ok_path).read_bytes() == before)
            huge_key_field = fresh("huge-field.json")
            huge_obj = json.loads(Path(ok_path).read_text(encoding="utf-8"))
            huge_obj["x" * 100_000] = 1
            Path(huge_key_field).write_text(json.dumps(huge_obj),
                                            encoding="utf-8")
            code, out, _ = verify(huge_key_field)
            check("field not known giant -> 2, reason truncated",
                  code == 2 and len(out) < 2_000)
            many_blockers = [{"id": f"F-{i}", "severity": "blocker",
                              "resolved": False, "summary": "x"}
                             for i in range(100)]
            code, out, _ = verify(craft(
                lambda o: o.update(findings=many_blockers))[0])
            check("100 blocker -> 1, reason truncated",
                  code == 1 and len(out) < 2_000
                  and "+80 again" in audit_of(out)["reasons"][0])

            # --- round 3: output not overwrite arbitrary/spesial ---
            arbitrary = fresh("arbitrary.txt")
            Path(arbitrary).write_text("content important\n", encoding="utf-8")
            code, out, _ = verify(ok_path, ["--audit-out", arbitrary])
            check("audit-out file arbitrary -> 2 + intact + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2
                  and Path(arbitrary).read_text(encoding="utf-8")
                  == "content important\n")
            wrong_schema = fresh("wrong-schema.json")
            Path(wrong_schema).write_text('{"schema": "lain/1"}',
                                          encoding="utf-8")
            check("audit-out JSON schema other -> 2 + intact",
                  verify(ok_path, ["--audit-out", wrong_schema])[0] == 2
                  and Path(wrong_schema).read_text(encoding="utf-8")
                  == '{"schema": "lain/1"}')
            manifest_copy = fresh("manifest-copy.json")
            Path(manifest_copy).write_bytes(Path(ok_path).read_bytes())
            check("audit-out copy manifest -> 2 + intact",
                  verify(ok_path, ["--audit-out", manifest_copy])[0] == 2
                  and Path(manifest_copy).read_bytes()
                  == Path(ok_path).read_bytes())
            rerun_audit = fresh("rerun-audit.json")
            check("audit-out audit old sejenis may ditimpa -> 0",
                  verify(ok_path, ["--audit-out", rerun_audit])[0] == 0
                  and verify(ok_path, ["--audit-out", rerun_audit])[0] == 0)
            empty_out = fresh("empty-audit.json")
            Path(empty_out).write_bytes(b"")
            check("audit-out file empty -> 0",
                  verify(ok_path, ["--audit-out", empty_out])[0] == 0)
            check("audit-out directory -> 2 + audit",
                  verify(ok_path, ["--audit-out", str(d)])[0] == 2)
            fifo_out = str(d / "audit-fifo")
            os.mkfifo(fifo_out)
            code, out, _ = verify(ok_path, ["--audit-out", fifo_out])
            check("audit-out FIFO -> 2 + FIFO intact",
                  code == 2 and audit_of(out)["exit_code"] == 2
                  and stat_mod.S_ISFIFO(os.lstat(fifo_out).st_mode))
            link_arbitrary = d / "audit-link-arbitrary.json"
            os.symlink(arbitrary, link_arbitrary)
            check("audit-out symlink to file arbitrary -> 2 + intact",
                  verify(ok_path,
                         ["--audit-out", str(link_arbitrary)])[0] == 2
                  and Path(arbitrary).read_text(encoding="utf-8")
                  == "content important\n"
                  and os.path.islink(link_arbitrary))
            link_audit = d / "audit-link-audit.json"
            os.symlink(rerun_audit, link_audit)
            check("audit-out symlink to audit old -> 2",
                  verify(ok_path, ["--audit-out", str(link_audit)])[0] == 2)
            script_bytes = Path(__file__).read_bytes()
            check("audit-out script itself -> 2 + intact",
                  verify(ok_path,
                         ["--audit-out", str(Path(__file__).resolve())])[0]
                  == 2 and Path(__file__).read_bytes() == script_bytes)
            exec_file = fresh("tool.sh")
            Path(exec_file).write_text("#!/bin/sh\necho hi\n",
                                       encoding="utf-8")
            os.chmod(exec_file, 0o755)
            check("audit-out file executable -> 2 + intact",
                  verify(ok_path, ["--audit-out", exec_file])[0] == 2
                  and Path(exec_file).read_text(encoding="utf-8")
                  == "#!/bin/sh\necho hi\n")
            check("create --out file arbitrary -> 2 + intact",
                  run(["create", "--out", arbitrary, "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2
                  and Path(arbitrary).read_text(encoding="utf-8")
                  == "content important\n")
            bg_copy = fresh("bg-copy.json")
            Path(bg_copy).write_bytes(Path(bg_path).read_bytes())
            check("create --out copy break-glass -> 2 + intact",
                  run(["create", "--out", bg_copy, "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2
                  and Path(bg_copy).read_bytes()
                  == Path(bg_path).read_bytes())
            check("create-break-glass --out arbitrary -> 2 + intact",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", arbitrary, "--actor", "x",
                       "--reason", "y"])[0] == 2
                  and Path(arbitrary).read_text(encoding="utf-8")
                  == "content important\n")
            check("create-break-glass --out break-glass old -> 0",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", bg_copy, "--actor", "maintainer-uji",
                       "--reason", "down again"])[0] == 0)
            check("create --out FIFO -> 2 + FIFO intact",
                  run(["create", "--out", fifo_out, "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2
                  and stat_mod.S_ISFIFO(os.lstat(fifo_out).st_mode))
            code, out, _ = verify(
                ok_path, ["--audit-out", "/sys/" + "tidak-dibuka"])
            check("audit-out path system -> 2 + audit (lexical)",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            git_dir = d / ".git"
            git_dir.mkdir()
            check("audit-out inside .git -> 2 + not made",
                  verify(ok_path,
                         ["--audit-out", str(git_dir / "audit.json")])[0]
                  == 2 and not (git_dir / "audit.json").exists())

            # --- round 3: error argparse verify remain audit ---
            code, out, err = run(["verify", ok_path, "--head-sha", head,
                                  "--base-sha", base,
                                  "--model-snapshot-id", model])
            audit = audit_of(out)
            check("verify argument must missing -> 2 + audit, stderr empty",
                  code == 2 and audit["schema"] == SCHEMA_AUDIT
                  and audit["decision"] == "BLOCKED"
                  and audit["exit_code"] == 2 and err == "")
            code, out, _ = verify(ok_path, ["--tidak-dikenal", "x"])
            check("verify argument not known -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = verify(ok_path, ["--max-age-seconds", "abc"])
            check("verify --max-age-seconds not int -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = run(["verify", ok_path, "--head", head,
                                "--base-sha", base,
                                "--rubric-sha256", rubric,
                                "--model-snapshot-id", model])
            check("verify abbreviation --head -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = verify(ok_path, ["--audit", fresh("a.json")])
            check("verify abbreviation --audit -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = run(["create", "--out", fresh("x.json"),
                                "--hea", head, "--base-sha", base,
                                "--rubric-sha256", rubric,
                                "--model-snapshot-id", model,
                                "--status", "PASS", "--canary-total", "1",
                                "--canary-passed", "1",
                                "--canary-failed", "0"])
            check("create abbreviation --hea -> 2 + JSON error",
                  code == 2 and json.loads(out)["ok"] is False)
            code, out, _ = verify(ok_path, ["--head-sha", "d" * 40])
            check("verify --head-sha duplicate -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2
                  and "duplikat" in audit_of(out)["reasons"][0])
            dup_audit = fresh("dup-audit.json")
            code, out, _ = verify(ok_path, ["--audit-out", dup_audit,
                                            "--audit-out", dup_audit])
            check("verify --audit-out duplicate -> 2 + audit, file "
                  "not made",
                  code == 2 and audit_of(out)["exit_code"] == 2
                  and not Path(dup_audit).exists())
            check("create --status duplicate -> 2",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--status", "BLOCKER", "--canary-total", "1",
                       "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            check("--self-test duplicate -> 2",
                  run(["--self-test", "--self-test"])[0] == 2)
            code, out, _ = run(["verify", ok_path, ok_path,
                                "--head-sha", head, "--base-sha", base,
                                "--rubric-sha256", rubric,
                                "--model-snapshot-id", model])
            check("verify positional extra -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = run(["verfy", ok_path])
            check("sub-command not known -> 2 + JSON error",
                  code == 2 and json.loads(out)["exit_code"] == 2)
            code, out, _ = run([])
            check("without sub-command -> 2 + JSON error",
                  code == 2 and json.loads(out)["exit_code"] == 2)
            code, out, _ = run(["verify", "--help"])
            check("verify --help -> 0", code == 0 and "verify" in out)
            code, out, _ = run(["--self-test", "verify", ok_path,
                                "--head-sha", head, "--base-sha", base,
                                "--rubric-sha256", rubric,
                                "--model-snapshot-id", model])
            check("--self-test + verify -> audit BLOCKED exit 2",
                  code == 2 and audit_of(out)["decision"] == "BLOCKED"
                  and audit_of(out)["exit_code"] == 2)

            # --- round 3: configuration empty not fallback ---
            bg_audit3 = ["--break-glass-manifest", bg_path,
                         "--audit-out", fresh("audit.json")]
            code, out, _ = verify(
                su_path, bg_audit3,
                env={"REVIEW_GATE_HMAC_KEY": key_text,
                     "REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE": ""})
            check("env file key break-glass empty -> 2 + audit "
                  "(without downgrade to key main)",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("env key break-glass empty -> 2 (without downgrade)",
                  verify(su_path, bg_audit3,
                         env={"REVIEW_GATE_HMAC_KEY": key_text,
                              "REVIEW_GATE_BREAK_GLASS_HMAC_KEY": ""})[0]
                  == 2)
            check("env file key BG empty + env value BG valid -> 2",
                  verify(su_path, bg_audit3,
                         env={"REVIEW_GATE_HMAC_KEY": key_text,
                              "REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE": "",
                              "REVIEW_GATE_BREAK_GLASS_HMAC_KEY":
                              bg_key_text})[0] == 2)
            check("--break-glass-key-file empty -> 2",
                  verify(su_path, ["--break-glass-key-file", ""]
                         + bg_audit3)[0] == 2)
            code, out, _ = verify(ok_path, ["--key-file", ""])
            check("--key-file empty + env valid -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("env file key main empty + env value valid -> 2",
                  verify(ok_path, env={
                      "REVIEW_GATE_HMAC_KEY_FILE": "",
                      "REVIEW_GATE_HMAC_KEY": key_text})[0] == 2)
            check("env key main empty -> 2",
                  verify(ok_path,
                         env={"REVIEW_GATE_HMAC_KEY": ""})[0] == 2)
            check("create --findings-file empty -> 2 (without fallback "
                  "findings empty)",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--findings-file", "", "--canary-total", "1",
                       "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            check("create --findings-json empty -> 2",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--findings-json", "", "--canary-total", "1",
                       "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            code, out, _ = verify(su_path,
                                  ["--break-glass-manifest", ""])
            check("verify --break-glass-manifest empty -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = verify(ok_path, ["--audit-out", ""])
            check("verify --audit-out empty -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("create --out empty -> 2",
                  run(["create", "--out", "", "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            check("create-break-glass --manifest empty -> 2",
                  run(["create-break-glass", "--manifest", "",
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y"])[0] == 2)
            check("create-break-glass --out empty -> 2",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", "", "--actor", "x",
                       "--reason", "y"])[0] == 2)
            check("create --created-at empty -> 2",
                  create(created_at="")[0] == 2)
            check("create-break-glass --timestamp empty -> 2",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y", "--timestamp", ""])[0] == 2)
            code, out, _ = verify("")
            check("verify manifest empty -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)

            # --- round 3: FIFO/spesial at all bacaan ---
            fifo_in = str(d / "input-fifo")
            os.mkfifo(fifo_in)
            code, out, _ = verify(fifo_in)
            check("manifest FIFO -> 2 + audit (without hang)",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = verify(ok_path, ["--key-file", fifo_in],
                                  env={})
            check("file key FIFO -> 2 + audit (without hang)",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("create findings-file FIFO -> 2 (without hang)",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--findings-file", fifo_in, "--canary-total", "1",
                       "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            code, out, _ = verify(su_path,
                                  ["--break-glass-manifest", fifo_in,
                                   "--audit-out", fresh("audit.json")])
            check("manifest break-glass FIFO -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("create-break-glass manifest FIFO -> 2",
                  run(["create-break-glass", "--manifest", fifo_in,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y"])[0] == 2)
            code, out, _ = verify(str(d))
            check("manifest directory -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("file key directory -> 2",
                  verify(ok_path, ["--key-file", str(d)], env={})[0] == 2)
            fifo_link = d / "manifest-fifo-link.json"
            os.symlink(fifo_in, fifo_link)
            check("manifest symlink to FIFO -> 2 + audit",
                  verify(str(fifo_link))[0] == 2)
            import socket as socket_mod
            sock_path = str(d / "manifest.sock")
            sock = socket_mod.socket(socket_mod.AF_UNIX,
                                     socket_mod.SOCK_STREAM)
            try:
                sock.bind(sock_path)
                code, out, _ = verify(sock_path)
                check("manifest socket -> 2 + audit",
                      code == 2 and audit_of(out)["exit_code"] == 2)
                check("audit-out socket -> 2",
                      verify(ok_path, ["--audit-out", sock_path])[0] == 2)
            finally:
                sock.close()

            # --- round 3: replay / umur default ---
            replay_path, _ = craft(
                lambda o: None, created_at="1970-01-01T00:00:00+00:00")
            code, out, _ = verify(replay_path)
            check("manifest replay 1970 without max-age -> 1 "
                  "(default 7 day)",
                  code == 1
                  and audit_of(out)["max_age_seconds"]
                  == DEFAULT_MAX_AGE_SECONDS)
            eight_days = (datetime.now(timezone.utc)
                          - timedelta(days=8)).isoformat()
            code, eight_path, _ = create(created_at=eight_days)
            check("manifest 8 day without max-age explicit -> 1",
                  code == 0 and verify(eight_path)[0] == 1)
            check("manifest 8 day + max-age explicit 30 day -> 0",
                  verify(eight_path,
                         ["--max-age-seconds", str(30 * 24 * 3600)])[0]
                  == 0)
            code, out, _ = verify(ok_path, ["--max-age-seconds", "0"])
            check("--max-age-seconds 0 -> 2 + audit (without mode "
                  "without limit)",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("--max-age-seconds negative -> 2",
                  verify(ok_path, ["--max-age-seconds", "-5"])[0] == 2)
            code, su_old_path, _ = create(
                status="SERVICE_UNAVAILABLE", canary=(0, 0, 0),
                created_at=eight_days)
            bg_old_path = fresh("bg-old.json")
            code_bg, _, _ = run(["create-break-glass",
                                 "--manifest", su_old_path,
                                 "--out", bg_old_path,
                                 "--actor", "maintainer-uji",
                                 "--reason", "down"])
            check("SU 8 day + break-glass fresh + audit -> 1 "
                  "(replay rejected umur default)",
                  code == 0 and code_bg == 0 and verify(
                      su_old_path,
                      ["--break-glass-manifest", bg_old_path,
                       "--audit-out", fresh("audit.json")])[0] == 1)
    finally:
        for name, value in saved_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
    check("no traceback in all output vector",
          all("Traceback" not in text for text in outputs))
    print(f"self-test: OK (review_gate: {len(checks)} inspection — "
          f"create/verify HMAC, tamper/stale/BLOCKER, break-glass, "
          f"schema exit 2)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
