#!/usr/bin/env python3
"""Telemetri banding (appeal) metadata-saja, fail-closed.

Setiap temuan judge yang dibanding menghasilkan satu event yang
HANYA berisi metadata terstruktur — tidak ada kode mentah, path,
identifier, literal, atau teks bebas yang boleh masuk:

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

``criterion_id`` wajib ``K-XXX-NN``/``K-XXX-YYY-NN`` dengan
segmen dari allowlist domain kriteria dan ekor persis dua digit
(pola bebas adalah kanal PII nama/tanggal/telepon).
Validasi menolak (fail-closed, bukan membersihkan diam-diam):
field tak dikenal/hilang, string di luar enum/pola, string yang
berbentuk path/kode/identifier/literal/PII, angka bool/NaN/di luar
rentang, dan override_reason yang tidak konsisten dengan
overturned. Agregasi v1: laju overturn DI ANTARA APPEAL per criterion_id +
interval Wilson 95% — bukan laju false-blocker (tidak ada
denominator semua temuan di v1; lihat skema v2 di bawah).

Skema v2 (``appeal-telemetry/2``): satu event per TEMUAN (bukan
per appeal) sehingga denominator semua temuan tercatat, termasuk
yang tidak dibanding. Field tambahan: ``appealed``,
``adjudicator_independent``, ``appeal_friction_bucket``, audit
acak atas temuan non-appeal (``audit_selected`` +
``audit_probability`` tercatat + ``audit_false_blocker``),
``post_override_outcome`` terpisah dari keputusan overturn, dan
anti-fingerprint: ``confidence_bucket``/``span_bucket`` (bukan
nilai presisi), ``finding_id_hmac`` wajib skema
``HMAC_SHA256_SALTED`` + ``salt_epoch`` (rotasi garam; tidak ada
id manifest bersama untuk linkage lintas temuan). Agregasi v2:
propensity appeal per strata kriteria dari denominator, IPW
Hajek ter-cap dengan ESS dan cek positivity, estimator gabungan
berbasis audit non-appeal, sensitivitas MNAR (grid odds-ratio +
batas worst-case), outcome pasca-override, dan supresi sel
kecil (kriteria n<10 dan hitungan <5 tidak diterbitkan; total
ikut disupresi bila ada sel tersupresi agar tidak bisa
di-differencing).

Konsumsi kanonis (ortogonal, advisory): event v2 wajib
``kanonis_status`` enum tertutup OK|PARSE_FAIL|INCONSISTENT|
NOT_RUN, disalin produsen dari ``kanonis.status`` run log
(NOT_RUN = run tanpa mode kanonis). Status non-OK = abstain:
temuan tidak berdiri sebagai pemblokir, jadi appeal/audit atas
temuan itu ditolak dan event dikeluarkan dari denominator
estimator false-blocker (dilaporkan terpisah sebagai hitungan
non-OK ter-supresi, tidak pernah di-pool per kriteria).
Campuran OK+NOT_RUN dalam satu agregasi ditolak (dua parser,
estimand beda; agregasi per mode), begitu pula NOT_RUN+non-OK:
non-OK membuktikan kanonis jalan, NOT_RUN menyatakan tidak. Modul ini tidak mengimpor
jalur keputusan dan tidak mengeluarkan verdict apa pun:
overturned adalah label telemetri, bukan mutasi verdict, dan
tidak dapat menaikkan verdict yang diturunkan konjungsi
kanonis/sanggah di run_judge.

Pemakaian:
  python3 appeal_telemetry.py validate events.jsonl
  python3 appeal_telemetry.py aggregate events.jsonl
  python3 appeal_telemetry.py --self-test

Kode keluar: 0 sah; 1 berkas tidak bisa dibaca; 2 event rusak
(tidak ada agregasi parsial yang diterbitkan).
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
# criterion_id adalah kanal PII bila pola longgar (nama+tanggal
# lahir "JOHN-DOE-19800101" / nomor telepon lolos pola huruf
# besar bebas). Karena itu segmen tengah WAJIB dari allowlist
# domain kriteria yang dikenal (rubrik + profil), maksimal dua
# segmen, dan ekor persis dua digit: K-XXX-NN / K-XXX-YYY-NN.
# Kriteria domain baru = perubahan skema eksplisit (tambah
# segmen di sini), sama seperti enum tertutup lain di berkas ini.
CRITERION_SEGMENTS = frozenset({
    "AGG", "API", "CODE", "COMPAT", "CONF", "DATA", "DEP",
    "DIFF", "DOC", "ERR", "EXC", "FMT", "GEN", "GOLD", "LIMIT",
    "MCP", "MID", "NAT", "PY", "REPRO", "ROUTE", "SCOPE", "SEC",
    "SRC", "STYLE", "TEST", "TRACE", "TYPE",
})
_CRITERION_RE = re.compile(r"^K-([A-Z]{2,6})(?:-([A-Z]{2,6}))?"
                           r"-([0-9]{2})$")
_HASH_RE = re.compile(r"^[0-9a-f]{64}$")

# --- Skema v2 ---
SCHEMA_V2 = "appeal-telemetry/2"
HASH_SCHEME_V2 = "HMAC_SHA256_SALTED"
CONFIDENCE_BUCKETS = ("LT_0_50", "0_50_0_70", "0_70_0_85",
                      "0_85_0_95", "GE_0_95")
SPAN_BUCKETS = ("1_9", "10_49", "50_199", "200_999", "GE_1000")
FRICTION_BUCKETS = ("LOW", "MEDIUM", "HIGH")
POST_OVERRIDE_OUTCOMES = ("NONE_OBSERVED", "DEFECT_ESCAPED",
                          "REVERTED", "INCIDENT", "UNKNOWN")
# Status parser kanonis JUDGE-OUT/1 per run (kanonis.status di
# run log); NOT_RUN = run tanpa mode kanonis (parser lama saja).
KANONIS_STATUSES = ("OK", "PARSE_FAIL", "INCONSISTENT", "NOT_RUN")
KANONIS_NON_OK = ("PARSE_FAIL", "INCONSISTENT")
SMALL_CELL_N = 10        # kriteria di bawah ini disupresi
SMALL_COUNT = 5          # hitungan kategori di bawah ini null
WEIGHT_CAP = 20.0        # cap bobot IPW/audit
POSITIVITY_MIN = 0.05    # = 1/WEIGHT_CAP, selaras cap bobot
AUDIT_PROB_MIN = 0.05    # = 1/WEIGHT_CAP: bobot audit tak ter-cap
ESS_MIN = 10.0           # di bawah ini estimator disupresi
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
# Bentuk yang tidak pernah boleh muncul di string mana pun:
# path, kode, literal berkutip, email/PII, whitespace teks bebas.
_FORBIDDEN_SUBSTRINGS = ("/", "\\", " ", "\t", "\n", "\r", "(",
                         ")", "{", "}", "[", "]", ";", "=", "<",
                         ">", "'", '"', "`", "@", ":", ".", ",",
                         "#", "$", "%", "^", "&", "*", "+", "|",
                         "~", "!", "?")


class TelemetryError(Exception):
    """Event/berkas rusak: tolak seluruhnya, jangan terbitkan
    agregasi parsial yang tampak sah."""


def _check_string_clean(value, field):
    if not isinstance(value, str) or not value:
        raise TelemetryError(f"{field} wajib string tak-kosong")
    if len(value) > 64:
        raise TelemetryError(f"{field} melebihi 64 karakter")
    for bad in _FORBIDDEN_SUBSTRINGS:
        if bad in value:
            raise TelemetryError(
                f"{field} mengandung karakter terlarang {bad!r} "
                "(path/kode/literal/teks bebas tidak boleh masuk)")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise TelemetryError(f"{field} mengandung karakter kontrol")
    return value


def validate_event(obj):
    """Validasi satu event; kembalikan obj ternormalisasi (salinan
    field persis skema) atau angkat TelemetryError."""
    if not isinstance(obj, dict):
        raise TelemetryError("event wajib objek JSON")
    if set(obj) != _FIELDS:
        raise TelemetryError(
            "field event harus persis skema "
            f"({len(obj)} field diterima; nama field tak "
            "dikenal tidak di-echo agar PII yang ditolak "
            "tidak masuk log)")
    if obj["schema"] != SCHEMA:
        raise TelemetryError(f"schema harus {SCHEMA!r}")
    manifest_hash = _check_string_clean(obj["manifest_id_hash"],
                                        "manifest_id_hash")
    if not _HASH_RE.match(manifest_hash):
        raise TelemetryError(
            "manifest_id_hash wajib sha256 64 hex kecil "
            "(id mentah tidak boleh masuk)")
    criterion = _check_string_clean(obj["criterion_id"],
                                    "criterion_id")
    match = _CRITERION_RE.match(criterion)
    if not match or any(
            seg is not None and seg not in CRITERION_SEGMENTS
            for seg in match.groups()[:2]):
        raise TelemetryError(
            "criterion_id wajib K-XXX-NN dengan segmen dari "
            "allowlist domain kriteria dan ekor dua digit "
            "(nama/tanggal/telepon/identifier bebas ditolak)")
    severity = _check_string_clean(obj["severity"], "severity")
    if severity not in SEVERITIES:
        raise TelemetryError(f"severity harus salah satu {SEVERITIES}")
    confidence = obj["confidence"]
    if not isinstance(confidence, (int, float)) \
            or isinstance(confidence, bool):
        raise TelemetryError("confidence wajib angka finite 0..1")
    try:
        confidence = float(confidence)
    except OverflowError:  # integer raksasa, bukan traceback
        raise TelemetryError("confidence wajib angka finite 0..1")
    if not math.isfinite(confidence) \
            or not 0.0 <= confidence <= 1.0:
        raise TelemetryError("confidence wajib angka finite 0..1")
    if round(confidence, 3) != confidence:
        raise TelemetryError(
            "confidence wajib maksimal 3 desimal "
            "(presisi berlebih adalah kanal steganografi)")
    for field in ("locus_verified", "overturned"):
        if not isinstance(obj[field], bool):
            raise TelemetryError(f"{field} wajib bool persis")
    reason = obj["override_reason"]
    if obj["overturned"]:
        if reason not in OVERRIDE_REASONS:
            raise TelemetryError(
                "overturned=true wajib override_reason salah satu "
                f"{OVERRIDE_REASONS}")
    elif reason is not None:
        raise TelemetryError(
            "overturned=false wajib override_reason null "
            "(alasan tanpa overturn adalah data inkonsisten)")
    ast = obj["ast_summary"]
    if not isinstance(ast, dict) or set(ast) != _AST_FIELDS:
        raise TelemetryError(
            f"ast_summary wajib objek berfield persis "
            f"{sorted(_AST_FIELDS)}")
    language = _check_string_clean(ast["language"],
                                   "ast_summary.language")
    if language not in LANGUAGES:
        raise TelemetryError(
            f"ast_summary.language harus salah satu {LANGUAGES}")
    node_type = _check_string_clean(ast["node_type"],
                                    "ast_summary.node_type")
    if node_type not in NODE_TYPES:
        raise TelemetryError(
            f"ast_summary.node_type harus salah satu {NODE_TYPES}")
    span_len = ast["span_len"]
    if not isinstance(span_len, int) or isinstance(span_len, bool) \
            or not 1 <= span_len <= MAX_SPAN_LEN:
        raise TelemetryError(
            f"ast_summary.span_len wajib int 1..{MAX_SPAN_LEN}")
    file_role = _check_string_clean(ast["file_role"],
                                    "ast_summary.file_role")
    if file_role not in FILE_ROLES:
        raise TelemetryError(
            f"ast_summary.file_role harus salah satu {FILE_ROLES}")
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
    """Parse JSONL ketat: baris kosong dilewati; baris rusak,
    kunci duplikat, konstanta NaN, atau baris kegedean menolak
    SELURUH berkas dengan nomor baris (tanpa agregasi parsial)."""
    if not isinstance(text, str):
        raise TelemetryError("masukan wajib teks")
    events = []
    seen_pairs = set()
    blanks = 0
    # Hanya \n pemisah baris: splitlines() juga memisah pada
    # vertical-tab/form-feed/U+2028 dan mengamplifikasi segmen
    # melewati cap baris kosong/memori.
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
                f"baris {lineno}: melebihi cap {MAX_LINE_BYTES} byte")
        if line.endswith("\r"):
            line = line[:-1]
        try:
            line_bytes = len(line.encode("utf-8"))
        except UnicodeEncodeError:
            raise TelemetryError(
                f"baris {lineno}: teks bukan UTF-8 sah "
                "(lone surrogate ditolak)")
        if line_bytes > MAX_LINE_BYTES:
            raise TelemetryError(
                f"baris {lineno}: melebihi cap {MAX_LINE_BYTES} byte")
        if not line.strip():
            blanks += 1
            if blanks > MAX_BLANK_LINES:
                raise TelemetryError(
                    "baris kosong melebihi cap "
                    f"{MAX_BLANK_LINES}")
            continue
        if len(events) >= MAX_EVENTS:
            raise TelemetryError(
                f"melebihi cap {MAX_EVENTS} event")

        def no_duplicates(pairs, _lineno=lineno):
            obj = {}
            for k, v in pairs:
                if k in obj:
                    raise TelemetryError(
                        f"baris {_lineno}: kunci JSON duplikat "
                        "(nama kunci tidak di-echo)")
                obj[k] = v
            return obj

        def no_constant(name, _lineno=lineno):
            raise TelemetryError(
                f"baris {_lineno}: konstanta JSON terlarang {name}")

        try:
            raw = json.loads(line, object_pairs_hook=no_duplicates,
                             parse_constant=no_constant)
        except TelemetryError:
            raise
        except (ValueError, RecursionError):
            raise TelemetryError(f"baris {lineno}: bukan JSON sah")
        schema = raw.get("schema") if isinstance(raw, dict) else None
        try:
            if schema == SCHEMA_V2:
                event = validate_event_v2(raw)
            else:
                event = validate_event(raw)
        except TelemetryError as exc:
            raise TelemetryError(f"baris {lineno}: {exc}")
        if events and event["schema"] != events[0]["schema"]:
            raise TelemetryError(
                f"baris {lineno}: skema campuran v1/v2 dalam "
                "satu berkas ditolak (estimand berbeda)")
        if event["schema"] == SCHEMA_V2:
            pair = (event["finding_id_hmac"],)
        else:
            pair = (event["manifest_id_hash"],
                    event["criterion_id"])
        if pair in seen_pairs:
            raise TelemetryError(
                f"baris {lineno}: event duplikat "
                "(hash tidak di-echo)")
        seen_pairs.add(pair)
        events.append(event)
    return events


def wilson_interval(k, n, z=WILSON_Z):
    """Interval Wilson untuk k dari n. n=0 -> (None, None).
    k,n di-cap MAX_EVENTS (cap event yang sama dengan agregasi):
    integer raksasa ditolak TelemetryError rapi, bukan
    OverflowError saat k/n dikonversi ke float."""
    if not isinstance(k, int) or isinstance(k, bool) \
            or not isinstance(n, int) or isinstance(n, bool) \
            or k < 0 or n < 0 or k > n or n > MAX_EVENTS:
        raise TelemetryError(
            f"wilson wajib int 0 <= k <= n <= {MAX_EVENTS}")
    if not isinstance(z, (int, float)) or isinstance(z, bool):
        raise TelemetryError("wilson z wajib angka finite > 0")
    try:
        z = float(z)
    except OverflowError:
        raise TelemetryError("wilson z wajib angka finite > 0")
    if not math.isfinite(z) or z <= 0:
        raise TelemetryError("wilson z wajib angka finite > 0")
    if n == 0:
        return (None, None)
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n
                         + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def aggregate(events):
    """Agregasi overturn per criterion. Event divalidasi ulang di
    sini supaya pemanggil API tidak bisa melewati validasi berkas.
    Urutan keluaran deterministik (criterion_id terurut)."""
    if not isinstance(events, (list, tuple)):
        raise TelemetryError("events wajib list/tuple event")
    if len(events) > MAX_EVENTS:
        raise TelemetryError(
            f"melebihi cap {MAX_EVENTS} event")
    validated = [validate_event(e) for e in events]
    seen_pairs = set()
    for e in validated:
        pair = (e["manifest_id_hash"], e["criterion_id"])
        if pair in seen_pairs:
            raise TelemetryError(
                "event duplikat (manifest_id_hash, criterion_id) "
                f"{pair[1]}: replay event yang sama tidak boleh "
                "mengencerkan laju overturn")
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
        "estimand": ("overturn DI ANTARA APPEAL yang masuk; "
                     "bukan laju false-blocker semua temuan "
                     "(v1 tidak punya denominator)"),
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
            "criterion_id wajib K-XXX-NN dengan segmen dari "
            "allowlist domain kriteria dan ekor dua digit")
    return criterion


def validate_event_v2(obj):
    """Validasi event v2 (satu per temuan, denominator penuh).

    Konsistensi fail-closed: non-appeal tidak boleh punya
    overturn/alasan/adjudikator/outcome; appeal wajib ketiganya;
    audit hanya atas non-appeal dengan probabilitas tercatat
    >= AUDIT_PROB_MIN (positivity) dan label bool; outcome
    pasca-override wajib untuk overturn (UNKNOWN bila belum
    teramati) dan terlarang selain itu."""
    if not isinstance(obj, dict):
        raise TelemetryError("event wajib objek JSON")
    if set(obj) != _FIELDS_V2:
        raise TelemetryError(
            "field event v2 harus persis skema "
            f"({len(obj)} field diterima; nama field tak "
            "dikenal tidak di-echo)")
    if obj["schema"] != SCHEMA_V2:
        raise TelemetryError(f"schema harus {SCHEMA_V2!r}")
    finding = _check_string_clean(obj["finding_id_hmac"],
                                  "finding_id_hmac")
    if not _HASH_RE.match(finding):
        raise TelemetryError(
            "finding_id_hmac wajib 64 hex kecil (id mentah "
            "tidak boleh masuk)")
    if obj["hash_scheme"] != HASH_SCHEME_V2:
        raise TelemetryError(
            f"hash_scheme wajib {HASH_SCHEME_V2!r} (hash tanpa "
            "garam atas id tertebak dapat dibalik kamus)")
    epoch = obj["salt_epoch"]
    if not isinstance(epoch, int) or isinstance(epoch, bool) \
            or not 1 <= epoch <= 9999:
        raise TelemetryError("salt_epoch wajib int 1..9999")
    criterion = _check_criterion(obj["criterion_id"])
    severity = _check_string_clean(obj["severity"], "severity")
    if severity not in SEVERITIES:
        raise TelemetryError(f"severity harus salah satu {SEVERITIES}")
    bucket = obj["confidence_bucket"]
    if bucket not in CONFIDENCE_BUCKETS:
        raise TelemetryError(
            "confidence_bucket wajib salah satu "
            f"{CONFIDENCE_BUCKETS} (nilai presisi adalah kanal "
            "fingerprint)")
    for field in ("locus_verified", "appealed", "audit_selected"):
        if not isinstance(obj[field], bool):
            raise TelemetryError(f"{field} wajib bool persis")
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
                "non-appeal wajib overturned/override_reason/"
                "adjudicator_independent/appeal_friction_bucket/"
                "post_override_outcome null")
    else:
        if not isinstance(overturned, bool):
            raise TelemetryError("appeal wajib overturned bool")
        if not isinstance(adjudicator, bool):
            raise TelemetryError(
                "appeal wajib adjudicator_independent bool")
        if friction not in FRICTION_BUCKETS:
            raise TelemetryError(
                f"appeal_friction_bucket wajib {FRICTION_BUCKETS}")
        if overturned:
            if reason not in OVERRIDE_REASONS:
                raise TelemetryError(
                    "overturned=true wajib override_reason "
                    f"salah satu {OVERRIDE_REASONS}")
            if outcome not in POST_OVERRIDE_OUTCOMES:
                raise TelemetryError(
                    "overturn wajib post_override_outcome salah "
                    f"satu {POST_OVERRIDE_OUTCOMES} (UNKNOWN bila "
                    "belum teramati; outcome terpisah dari "
                    "keputusan overturn)")
        else:
            if reason is not None or outcome is not None:
                raise TelemetryError(
                    "overturned=false wajib override_reason dan "
                    "post_override_outcome null")
    kanonis_status = obj["kanonis_status"]
    if kanonis_status not in KANONIS_STATUSES:
        raise TelemetryError(
            "kanonis_status wajib salah satu "
            f"{KANONIS_STATUSES} (enum tertutup dari "
            "kanonis.status; teks bebas ditolak)")
    if kanonis_status in KANONIS_NON_OK and (
            appealed or obj["audit_selected"]):
        raise TelemetryError(
            "kanonis_status non-OK (abstain) tidak boleh "
            "di-appeal/diaudit: tidak ada pemblokir berdiri "
            "yang bisa di-overturn, dan label overturn atas "
            "run abstain tidak boleh mencuci verdict UNCLEAR "
            "menjadi bukti false-blocker")
    audit_prob = obj["audit_probability"]
    audit_label = obj["audit_false_blocker"]
    if appealed:
        if obj["audit_selected"] or audit_prob is not None \
                or audit_label is not None:
            raise TelemetryError(
                "audit acak hanya atas temuan non-appeal "
                "(appeal sudah terlabel lewat adjudikasi)")
    else:
        # Probabilitas desain wajib tercatat untuk SEMUA
        # non-appeal (bukan hanya terpilih) agar fraksi
        # terpilih dapat diaudit terhadap desainnya.
        if not isinstance(audit_prob, (int, float)) \
                or isinstance(audit_prob, bool):
            raise TelemetryError(
                "audit_probability wajib angka tercatat untuk "
                "semua non-appeal")
        try:
            audit_prob = float(audit_prob)
        except OverflowError:
            raise TelemetryError(
                "audit_probability wajib angka tercatat")
        if not math.isfinite(audit_prob) \
                or not AUDIT_PROB_MIN <= audit_prob <= 1.0:
            raise TelemetryError(
                f"audit_probability wajib {AUDIT_PROB_MIN}..1 "
                "(positivity selaras cap bobot)")
        if round(audit_prob, 4) != audit_prob:
            raise TelemetryError(
                "audit_probability maksimal 4 desimal")
        if obj["audit_selected"]:
            if not isinstance(audit_label, bool):
                raise TelemetryError(
                    "audit terpilih wajib audit_false_blocker bool")
        elif audit_label is not None:
            raise TelemetryError(
                "tidak terpilih audit wajib audit_false_blocker "
                "null")
    ast = obj["ast_summary"]
    if not isinstance(ast, dict) or set(ast) != _AST_FIELDS_V2:
        raise TelemetryError(
            f"ast_summary v2 wajib field persis "
            f"{sorted(_AST_FIELDS_V2)}")
    language = _check_string_clean(ast["language"],
                                   "ast_summary.language")
    if language not in LANGUAGES:
        raise TelemetryError(
            f"ast_summary.language harus salah satu {LANGUAGES}")
    node_type = _check_string_clean(ast["node_type"],
                                    "ast_summary.node_type")
    if node_type not in NODE_TYPES:
        raise TelemetryError(
            f"ast_summary.node_type harus salah satu {NODE_TYPES}")
    if ast["span_bucket"] not in SPAN_BUCKETS:
        raise TelemetryError(
            f"span_bucket wajib salah satu {SPAN_BUCKETS} "
            "(span_len presisi adalah kanal fingerprint)")
    file_role = _check_string_clean(ast["file_role"],
                                    "ast_summary.file_role")
    if file_role not in FILE_ROLES:
        raise TelemetryError(
            f"ast_summary.file_role harus salah satu {FILE_ROLES}")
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
    """Statistik satu kelompok temuan v2 (denominator penuh)."""
    n = len(events)
    appealed = [e for e in events if e["appealed"]]
    non = [e for e in events if not e["appealed"]]
    overturned = [e for e in appealed if e["overturned"]]
    audited = [e for e in non if e["audit_selected"]]
    propensity = len(appealed) / n if n else None
    positivity_ok = bool(
        propensity is not None
        and POSITIVITY_MIN <= propensity <= 1.0 - POSITIVITY_MIN)
    # IPW dalam satu strata kriteria adalah identitas (bobot
    # konstan = laju overturn appeal); hanya IPW overall
    # terstratifikasi antar-kriteria yang diterbitkan.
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
    # Konsistensi desain audit: fraksi terpilih vs probabilitas
    # desain semua non-appeal. Penyimpangan kasar menandai
    # seleksi tidak acak; estimator gabungan disupresi.
    expected_audit = sum(e["audit_probability"] for e in non)
    audit_sd = math.sqrt(sum(
        e["audit_probability"] * (1.0 - e["audit_probability"])
        for e in non))
    audit_design_ok = (
        abs(len(audited) - expected_audit)
        <= 3.0 * max(audit_sd, 1.0) + 1.0
        and (expected_audit < 5
             or 0.5 <= len(audited) / expected_audit <= 2.0))
    # Konsistensi wajib per strata probabilitas: kekurangan
    # ekstrem satu strata tidak boleh ditutupi kelebihan
    # strata lain.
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
        # Asumsi dinyatakan: overturn appeal = false-blocker
        # terlabel; non-appeal diestimasi dari audit acak.
        combined = min(1.0, (len(overturned) + audit_fp_est) / n)
        var = sum(((1.0 - e["audit_probability"])
                   / e["audit_probability"] ** 2)
                  for e in audited if e["audit_false_blocker"])
        half = WILSON_Z * math.sqrt(var) / n
        upper = combined + half
        # Strata probabilitas tanpa false-blocker teramati:
        # varians plug-in nol bukan kepastian; tambah batas
        # rule-of-three atas yang tak-teraudit di strata itu.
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
    # gamma x odds overturn di antara appeal.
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
        # p_a di batas: odds-ratio tak terdefinisi; grid
        # konstan adalah presisi palsu, jadi dikosongkan.
    outcomes = {o: 0 for o in POST_OVERRIDE_OUTCOMES}
    for e in overturned:
        outcomes[e["post_override_outcome"]] += 1
    known = sum(v for k, v in outcomes.items() if k != "UNKNOWN")
    bad = (outcomes["DEFECT_ESCAPED"] + outcomes["REVERTED"]
           + outcomes["INCIDENT"])
    # Sub-hitungan 1..4 dan turunan yang memulihkannya
    # disupresi (appeal_rate x n = n_appealed, dst).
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
        "ipw_note": ("per-kriteria IPW adalah identitas laju "
                     "appeal; hanya overall terstratifikasi "
                     "yang diterbitkan"),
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
            "non-appeal dari audit acak Horvitz-Thompson "
            "ter-cap" if combined is not None else None),
        "mnar_sensitivity_gamma_odds_ratio": mnar,
        "mnar_identified": mnar_identified,
        "worst_case_bounds": (
            [round(len(overturned) / n, 6),
             round((len(overturned) + len(non)) / n, 6)]
            if n and not small_over and not small_appeal
            else None),
        "worst_case_assumption": (
            "overturn pasti false-blocker dan appeal yang "
            "ditegakkan pasti bukan; bukan batas tanpa asumsi"),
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
    """Agregasi v2 denominator eligible (abstain di luar)
    dengan supresi sel kecil.

    Kriteria n < SMALL_CELL_N hanya diterbitkan sebagai
    tersupresi; bila ada kriteria tersupresi, total numerik ikut
    disupresi agar sel kecil tidak bisa dipulihkan lewat
    pengurangan total dikurangi kriteria yang diterbitkan."""
    if not isinstance(events, (list, tuple)):
        raise TelemetryError("events wajib list/tuple event")
    if len(events) > MAX_EVENTS:
        raise TelemetryError(f"melebihi cap {MAX_EVENTS} event")
    validated = [validate_event_v2(e) for e in events]
    epochs = {e["salt_epoch"] for e in validated}
    if len(epochs) > 1:
        raise TelemetryError(
            "salt_epoch campuran ditolak: temuan sama lintas "
            "epoch ber-HMAC beda dan terhitung ganda; agregasi "
            "per epoch")
    seen = set()
    for e in validated:
        if e["finding_id_hmac"] in seen:
            raise TelemetryError(
                "finding_id_hmac duplikat: replay temuan yang "
                "sama tidak boleh mengencerkan denominator")
        seen.add(e["finding_id_hmac"])
    modes = {e["kanonis_status"] for e in validated
             if e["kanonis_status"] not in KANONIS_NON_OK}
    if len(modes) > 1:
        raise TelemetryError(
            "kanonis_status OK+NOT_RUN campuran ditolak: "
            "temuan parser kanonis dan parser lama adalah "
            "estimand berbeda; agregasi per mode")
    kanonis_mode = modes.pop() if modes else None
    # Non-OK = abstain: di luar denominator estimator (banjir
    # PARSE_FAIL tidak boleh mengencerkan laju false-blocker),
    # hanya hitungan global ter-supresi yang diterbitkan.
    eligible = [e for e in validated
                if e["kanonis_status"] not in KANONIS_NON_OK]
    n_non_ok = len(validated) - len(eligible)
    if kanonis_mode == "NOT_RUN" and n_non_ok:
        raise TelemetryError(
            "kanonis_status NOT_RUN + non-OK campuran ditolak: "
            "non-OK membuktikan kanonis jalan, NOT_RUN menyatakan "
            "tidak; agregasi per rezim")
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
    # Guard lintas level: sub-hitungan/outcome/adjudikator
    # kecil atau estimator strata tersupresi di kriteria mana
    # pun menyupresi overall dan alasan global.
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
        "estimand": ("false-blocker di antara temuan run "
                     "kanonis OK (atau NOT_RUN parser lama, "
                     "tidak dicampur); temuan non-OK abstain "
                     "di luar denominator; overturn di antara "
                     "appeal saja bukan estimand ini"),
        "kanonis_mode": kanonis_mode,
        "n_criteria": len(per),
        "n_suppressed_criteria": suppressed,
        "small_cell_threshold": SMALL_CELL_N,
        "criteria": criteria,
        # Alasan global ikut disupresi bila ada kriteria
        # tersupresi: global dikurangi kriteria terbit
        # memulihkan hitungan sel kecil persis. Supresi
        # komplementer: satu kategori kecil menyupresi semua.
        "override_reasons": (
            {k: None for k in reasons}
            if suppressed or subcount_small
            or any(0 < v < SMALL_COUNT
                   for v in reasons.values())
            else dict(reasons)),
        "denominator_completeness": (
            "diatestasi produsen; kelengkapan denominator "
            "tidak dapat diverifikasi dari event yang hadir"),
    }
    if suppressed or subcount_small:
        result["overall"] = {"suppressed_differencing_guard": True}
    elif eligible:
        overall = {"suppressed_differencing_guard": False}
        overall.update(_group_stats_v2(eligible))
        # IPW overall wajib terstratifikasi per kriteria
        # (propensity gabungan menghidupkan Simpson); ganti
        # field IPW hasil pooling dengan versi strata.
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
            "MAR di dalam kriteria: appeal tak berhubungan "
            "kebenaran temuan setelah mengondisikan kriteria")
        # MNAR overall wajib jumlah sensitivitas per strata,
        # bukan pooling (Simpson material).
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
        # Audit/combined overall = jumlah terstratifikasi
        # per kriteria (clipping/desain/ESS per strata),
        # bukan pooling; strata tak terbit menggugurkannya.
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
            "non-appeal dari audit acak per strata kriteria"
            if overall["combined_false_blocker_estimate"]
            is not None else None)
        # Field pooled overall tidak boleh mengalahkan gerbang
        # per-kriteria appealed/overturned < 10.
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
    # Hitungan non-OK global saja (tanpa rincian per kriteria:
    # rincian itu kanal differencing sel kecil). Ikut guard
    # supresi yang sama dengan total.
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
        check(name, False, "diterima padahal harus ditolak")

    check("event sah diterima",
          validate_event(_event())["criterion_id"] == "K-CODE-01")
    check("event overturn sah diterima",
          validate_event(_event(overturned=True,
                                override_reason="FALSE_LOCUS"))
          ["override_reason"] == "FALSE_LOCUS")

    # Penyelundupan kode/path/identifier/literal/PII: semua ditolak.
    rejects("field code mentah ditolak",
            dict(_event(), code="x = 1"))
    rejects("field path ditolak",
            dict(_event(), path="src/main.py"))
    rejects("field note teks bebas ditolak",
            dict(_event(), note="hubungi saya di a@b.example"))
    rejects("criterion berbentuk path ditolak",
            _event(criterion_id="src/main.py"))
    rejects("criterion identifier camelCase ditolak",
            _event(criterion_id="myVariableName"))
    rejects("criterion mengandung panggilan ditolak",
            _event(criterion_id="K-CODE-01()"))
    rejects("manifest id mentah bukan hash ditolak",
            _event(manifest_id_hash="manifest-123"))
    rejects("manifest hash huruf besar ditolak",
            _event(manifest_id_hash="A" * 64))
    rejects("language literal berkutip ditolak",
            _event(ast_summary={"language": "'python'",
                                "node_type": "function",
                                "span_len": 3, "file_role": "source"}))
    rejects("node_type identifier ditolak",
            _event(ast_summary={"language": "python",
                                "node_type": "myFunc",
                                "span_len": 3, "file_role": "source"}))
    rejects("file_role path ditolak",
            _event(ast_summary={"language": "python",
                                "node_type": "function",
                                "span_len": 3,
                                "file_role": "tests/test_x.py"}))
    rejects("ast field ekstra identifier ditolak",
            _event(ast_summary={"language": "python",
                                "node_type": "function",
                                "span_len": 3, "file_role": "source",
                                "name": "hitung_total"}))
    rejects("severity teks bebas ditolak",
            _event(severity="sangat parah sekali"))
    rejects("confidence string ditolak", _event(confidence="0.9"))
    rejects("confidence bool ditolak", _event(confidence=True))
    rejects("confidence NaN ditolak",
            _event(confidence=float("nan")))
    rejects("confidence >1 ditolak", _event(confidence=1.5))
    rejects("locus_verified int ditolak",
            _event(locus_verified=1))
    rejects("span_len bool ditolak",
            _event(ast_summary={"language": "python",
                                "node_type": "function",
                                "span_len": True,
                                "file_role": "source"}))
    rejects("span_len nol ditolak",
            _event(ast_summary={"language": "python",
                                "node_type": "function",
                                "span_len": 0, "file_role": "source"}))
    rejects("overturn tanpa alasan ditolak",
            _event(overturned=True, override_reason=None))
    rejects("alasan tanpa overturn ditolak",
            _event(overturned=False,
                   override_reason="STALE_RULE"))
    rejects("alasan di luar enum ditolak",
            _event(overturned=True,
                   override_reason="KARENA_SAYA_BILANG"))
    rejects("schema asing ditolak", _event(schema="lain/9"))
    rejects("field hilang ditolak",
            {k: v for k, v in _event().items() if k != "severity"})

    # Wilson terhadap nilai acuan yang diketahui.
    low, high = wilson_interval(0, 10)
    check("wilson 0/10", abs(low) < 1e-12
          and abs(high - 0.277533) < 1e-5, (low, high))
    low, high = wilson_interval(5, 10)
    check("wilson 5/10", abs(low - 0.236593) < 1e-5
          and abs(high - 0.763407) < 1e-5, (low, high))
    check("wilson n=0", wilson_interval(0, 0) == (None, None))
    # Cap k,n: tepi MAX_EVENTS sah; di atas cap / raksasa
    # TelemetryError rapi, bukan OverflowError.
    low, high = wilson_interval(MAX_EVENTS, MAX_EVENTS)
    check("wilson tepat cap diterima",
          0.0 < low <= high <= 1.0, (low, high))
    for name, args in (
            ("wilson n di atas cap", (0, MAX_EVENTS + 1)),
            ("wilson k di atas cap",
             (MAX_EVENTS + 1, MAX_EVENTS + 1)),
            ("wilson raksasa", (10 ** 400, 10 ** 400)),
            ("wilson k>n", (11, 10))):
        try:
            wilson_interval(*args)
            check(name + " ditolak rapi", False)
        except TelemetryError:
            check(name + " ditolak rapi", True)
    # aggregate(None) dan bukan list/tuple: TelemetryError rapi,
    # bukan TypeError / agregasi kosong diam-diam dari dict.
    for bad_events in (None, {}, "event", 123):
        try:
            aggregate(bad_events)
            check(f"aggregate({bad_events!r}) ditolak rapi", False)
        except TelemetryError:
            check(f"aggregate({bad_events!r}) ditolak rapi", True)
    check("aggregate tuple kosong sah",
          aggregate(())["total_events"] == 0)

    # Agregasi: K-CODE-01 6/40 = 15% terflag; K-TEST-01 0/40
    # tidak; tepi tepat 5% (5/100) tidak terflag (>5%).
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
    check("agregasi total", agg["total_events"] == 180
          and agg["total_overturned"] == 11, agg)
    check("15% terflag", by_id["K-CODE-01"]["flagged"] is True
          and by_id["K-CODE-01"]["overturn_rate"] == 0.15)
    check("0% tidak terflag",
          by_id["K-TEST-01"]["flagged"] is False)
    check("tepat 5% tidak terflag",
          by_id["K-DOC-01"]["flagged"] is False
          and by_id["K-DOC-01"]["overturn_rate"] == 0.05)
    check("flagged_criteria persis",
          agg["flagged_criteria"] == ["K-CODE-01"], agg)
    check("alasan terhitung",
          agg["override_reasons"]["FALSE_LOCUS"] == 6
          and agg["override_reasons"]["INTENTIONAL_PATTERN"]
          == 0)
    check("estimand v1 jujur",
          "DI ANTARA APPEAL" in agg["estimand"])
    check("urutan criterion deterministik",
          [c["criterion_id"] for c in agg["criteria"]]
          == sorted(by_id))
    # Flag kuat: 30/100 -> batas bawah Wilson > 5%.
    strong = aggregate([_event(manifest_id_hash=f"{i:064x}",
                                overturned=i < 30,
                                override_reason="FALSE_LOCUS"
                                if i < 30 else None)
                        for i in range(100)])
    check("flag kuat batas bawah Wilson",
          strong["criteria"][0]["flag_strong"] is True, strong)
    check("agregasi kosong jujur",
          aggregate([])["overall_overturn_rate"] is None)

    # Parse JSONL: satu baris rusak menolak seluruh berkas.
    good_line = json.dumps(_event())
    parsed = parse_events_text(good_line + "\n\n" + json.dumps(_event(manifest_id_hash="b" * 64)))
    check("parse JSONL sah", len(parsed) == 2)
    for name, text in (
            ("baris rusak menolak semua",
             good_line + "\n{bukan json}"),
            ("kunci duplikat ditolak",
             '{"schema": "x", "schema": "y"}'),
            ("konstanta NaN ditolak",
             good_line.replace("0.9", "NaN")),
            ("baris kegedean ditolak", "x" * (MAX_LINE_BYTES + 1))):
        try:
            parse_events_text(text)
            check(name, False, "diterima")
        except TelemetryError:
            check(name, True)
    # Replay event sama untuk mengencerkan laju: ditolak.
    try:
        aggregate([_event(), _event()])
        check("event duplikat ditolak agregasi", False)
    except TelemetryError:
        check("event duplikat ditolak agregasi", True)
    # Kanal PII lewat criterion_id: nama+tanggal lahir, telepon,
    # segmen di luar allowlist, ekor bukan dua digit — ditolak.
    for pii in ("JOHN-DOE-19800101", "K-JOHN-DOE-01",
                "K-DOE-19800101", "081234567890",
                "K-081234567890-01", "K-PHONE-0812",
                "K-CODE-19800101", "K-CODE-1", "K-CODE-001",
                "K-CODE-01-02", "K-UNKNOWN-01", "K-XXX-99",
                "K-CODE-SEC-DATA-01"):
        rejects(f"criterion PII/asing {pii} ditolak",
                _event(criterion_id=pii))
    check("criterion dua segmen allowlist diterima",
          validate_event(_event(criterion_id="K-PY-API-01"))
          ["criterion_id"] == "K-PY-API-01")
    rejects("confidence integer raksasa ditolak rapi",
            _event(confidence=10 ** 400))
    rejects("confidence integer raksasa negatif ditolak rapi",
            _event(confidence=-(10 ** 400)))
    rejects("confidence presisi steganografi ditolak",
            _event(confidence=0.123456789))

    # --- Skema v2: denominator penuh + audit + privacy ---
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
        check(name, False, "diterima padahal harus ditolak")

    check("v2 non-appeal sah (denominator)",
          validate_event_v2(event_v2(1))["appealed"] is False)
    check("v2 appeal overturn+outcome sah",
          validate_event_v2(event_v2(
              2, appealed=True, overturned=True,
              override_reason="FALSE_LOCUS",
              adjudicator_independent=True,
              appeal_friction_bucket="LOW",
              post_override_outcome="NONE_OBSERVED"))
          ["post_override_outcome"] == "NONE_OBSERVED")
    rejects_v2("v2 hash tanpa garam ditolak",
               event_v2(3, hash_scheme="SHA256"))
    rejects_v2("v2 confidence presisi ditolak",
               event_v2(4, confidence_bucket="0.123"))
    rejects_v2("v2 span presisi ditolak",
               event_v2(5, ast_summary={
                   "language": "python", "node_type": "function",
                   "span_bucket": "12345", "file_role": "source"}))
    rejects_v2("v2 non-appeal ber-overturn ditolak",
               event_v2(6, overturned=True))
    rejects_v2("v2 overturn tanpa outcome ditolak",
               event_v2(7, appealed=True, overturned=True,
                        override_reason="FALSE_LOCUS",
                        adjudicator_independent=True,
                        appeal_friction_bucket="LOW"))
    rejects_v2("v2 audit atas appeal ditolak",
               event_v2(8, appealed=True, overturned=False,
                        adjudicator_independent=True,
                        appeal_friction_bucket="HIGH",
                        audit_selected=True, audit_probability=0.1,
                        audit_false_blocker=True))
    rejects_v2("v2 audit prob di bawah positivity ditolak",
               event_v2(9, audit_selected=True,
                        audit_probability=0.001,
                        audit_false_blocker=False))
    rejects_v2("v2 audit tanpa label ditolak",
               event_v2(10, audit_selected=True,
                        audit_probability=0.1))
    rejects_v2("v2 label audit tanpa seleksi ditolak",
               event_v2(11, audit_false_blocker=True))
    rejects_v2("v2 salt_epoch nol ditolak",
               event_v2(12, salt_epoch=0))
    rejects_v2("v2 kanonis_status bebas ditolak",
               event_v2(13, kanonis_status="VALID"))
    rejects_v2("v2 appeal atas PARSE_FAIL ditolak",
               event_v2(14, kanonis_status="PARSE_FAIL",
                        appealed=True, overturned=True,
                        override_reason="FALSE_LOCUS",
                        adjudicator_independent=True,
                        appeal_friction_bucket="LOW",
                        post_override_outcome="NONE_OBSERVED"))
    rejects_v2("v2 audit atas INCONSISTENT ditolak",
               event_v2(15, kanonis_status="INCONSISTENT",
                        audit_selected=True,
                        audit_false_blocker=True))
    check("v2 non-OK non-appeal sah (abstain tercatat)",
          validate_event_v2(event_v2(
              16, kanonis_status="PARSE_FAIL"))
          ["kanonis_status"] == "PARSE_FAIL")

    # Populasi: 100 temuan, 20 appeal (10 overturn), 80
    # non-appeal diaudit 10 @p=0,1 dengan 5 false-blocker.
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
    check("v2 denominator penuh", crit["n_findings"] == 100
          and crit["n_appealed"] == 20
          and crit["n_non_appealed"] == 80, crit)
    check("v2 propensity dari denominator",
          crit["propensity_stratum"] == 0.2
          and crit["positivity_ok"] is True)
    check("v2 IPW per-kriteria identitas disupresi",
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
    check("v2 outcome diterbitkan tanpa sel kecil",
          crit["post_override_outcomes"]["NONE_OBSERVED"] == 10
          and crit["post_override_unknown_share"] is None)
    check("v2 overall diterbitkan tanpa sel tersupresi",
          agg2["overall"]["n_findings"] == 100)
    # Kanonis: banjir abstain tidak mengencerkan estimator;
    # hitungan non-OK global diterbitkan (>=5), mode OK.
    flooded = pop + [event_v2(5000 + i,
                              kanonis_status="PARSE_FAIL")
                     for i in range(900)]
    agg_f = aggregate_v2(flooded)
    check("v2 banjir non-OK tak mengencerkan",
          agg_f["overall"]["n_findings"] == 100
          and agg_f["criteria"][0][
              "combined_false_blocker_estimate"] == 0.6
          and agg_f["kanonis_non_ok"] == {
              "n": 900, "excluded_from_estimand": True}
          and agg_f["kanonis_mode"] == "OK", agg_f["overall"])
    agg_small_nonok = aggregate_v2(
        pop + [event_v2(6000 + i, kanonis_status="INCONSISTENT")
               for i in range(3)])
    check("v2 non-OK kecil disupresi",
          agg_small_nonok["kanonis_non_ok"]["n"] is None)
    try:
        aggregate_v2(pop + [event_v2(7000,
                                     kanonis_status="NOT_RUN")])
        check("v2 campuran OK+NOT_RUN ditolak", False)
    except TelemetryError:
        check("v2 campuran OK+NOT_RUN ditolak", True)
    not_run_pop = [event_v2(8000 + i, kanonis_status="NOT_RUN")
                   for i in range(20)]
    for j, status in enumerate(("PARSE_FAIL", "INCONSISTENT")):
        try:
            aggregate_v2(not_run_pop + [event_v2(
                8100 + j, kanonis_status=status)])
            check(f"v2 campuran NOT_RUN+{status} ditolak", False)
        except TelemetryError:
            check(f"v2 campuran NOT_RUN+{status} ditolak", True)
    # Sel kecil: kriteria n=3 disupresi + total ikut disupresi.
    small = pop + [event_v2(1000 + i, criterion_id="K-SEC-01")
                   for i in range(3)]
    agg3 = aggregate_v2(small)
    by_id2 = {c["criterion_id"]: c for c in agg3["criteria"]}
    check("v2 sel kecil disupresi",
          by_id2["K-SEC-01"] == {
              "criterion_id": "K-SEC-01",
              "suppressed_small_cell": True})
    check("v2 total anti-differencing",
          agg3["overall"] == {
              "suppressed_differencing_guard": True})
    # Positivity gagal: semua appeal -> IPW disupresi.
    all_appeal = [event_v2(i, appealed=True, overturned=False,
                           adjudicator_independent=False,
                           appeal_friction_bucket="LOW")
                  for i in range(20)]
    crit_aa = aggregate_v2(all_appeal)["criteria"][0]
    check("v2 positivity gagal IPW null",
          crit_aa["positivity_ok"] is False
          and crit_aa["ipw_overturn_proxy"] is None)
    # Bobot audit maks selaras cap: p=0,05 -> bobot 20 persis.
    capped_pop = [event_v2(i, audit_probability=0.05)
                  for i in range(190)] + [
        event_v2(1000 + i, audit_selected=True,
                 audit_probability=0.05,
                 audit_false_blocker=(i < 5))
        for i in range(10)]
    crit_cap = aggregate_v2(capped_pop)["criteria"][0]
    check("v2 bobot audit selaras cap + ESS",
          crit_cap["audit_weights_capped"] == 0
          and crit_cap["audit_fp_estimate_non_appeal"] == 100.0
          and crit_cap["audit_ess"] == 10.0, crit_cap)
    # Epoch campuran ditolak; alasan global tersupresi bersama
    # kriteria kecil; MNAR batas tak teridentifikasi.
    try:
        aggregate_v2([event_v2(1), event_v2(2, salt_epoch=4)])
        check("v2 epoch campuran ditolak", False)
    except TelemetryError:
        check("v2 epoch campuran ditolak", True)
    check("v2 alasan global anti-differencing",
          all(v is None
              for v in agg3["override_reasons"].values()))
    mnar_edge = aggregate_v2([
        event_v2(i, appealed=i < 20,
                 overturned=False if i < 20 else None,
                 adjudicator_independent=True if i < 20 else None,
                 appeal_friction_bucket="LOW" if i < 20 else None)
        for i in range(100)])["criteria"][0]
    check("v2 MNAR batas tak teridentifikasi",
          mnar_edge["mnar_identified"] is False
          and mnar_edge["mnar_sensitivity_gamma_odds_ratio"]
          == {})
    # Duplikat finding ditolak; campuran v1/v2 ditolak parse.
    try:
        aggregate_v2([event_v2(1), event_v2(1)])
        check("v2 duplikat ditolak", False)
    except TelemetryError:
        check("v2 duplikat ditolak", True)
    mixed = (json.dumps(_event()) + "\n"
             + json.dumps(event_v2(5)))
    try:
        parse_events_text(mixed)
        check("campuran v1/v2 ditolak", False)
    except TelemetryError:
        check("campuran v1/v2 ditolak", True)
    parsed_v2 = parse_events_text(json.dumps(event_v2(7)))
    check("parse v2 sah", parsed_v2[0]["schema"] == SCHEMA_V2)
    # IPW overall terstratifikasi: K-CODE propensity 0,2
    # overturn 10/20; K-TEST 100 temuan propensity 0,8
    # overturn 8/80. IPW strata = (5*10+1,25*8)/(5*20+1,25*80)
    # = 60/200 = 0,3, bukan pooling naif 18/100=0,18.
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
    # v1 sel kecil juga disupresi sekarang.
    agg_v1_small = aggregate([_event()])
    check("v1 sel n=1 disupresi",
          agg_v1_small["criteria"][0]["suppressed_small_cell"]
          is True
          and agg_v1_small["total_events"] is None)
    # Audit tak boleh memulihkan appealed kecil: 1 appeal +
    # 99 non-appeal teraudit semua -> field audit disupresi.
    small_app = aggregate_v2(
        [event_v2(9000, appealed=True, overturned=False,
                  adjudicator_independent=True,
                  appeal_friction_bucket="LOW")]
        + [event_v2(9001 + i, audit_selected=True,
                    audit_probability=1.0,
                    audit_false_blocker=i < 49)
           for i in range(99)])["criteria"][0]
    check("v2 audit tak pulihkan appealed kecil",
          small_app["n_audited_non_appeal"] is None
          and small_app["audit_ess"] is None
          and small_app["audit_design_consistent"] is None,
          small_app)
    # Reader: cap byte blank eksak + blank final terhitung.
    import tempfile as _tf
    with _tf.NamedTemporaryFile(
            "wb", suffix=".jsonl", delete=False) as _fh:
        _fh.write(b" " * (MAX_LINE_BYTES + 1) + b"\n")
        _path = _fh.name
    try:
        read_events_file(_path)
        check("reader blank kegedean ditolak", False)
    except TelemetryError:
        check("reader blank kegedean ditolak", True)
    finally:
        Path(_path).unlink(missing_ok=True)
    with _tf.NamedTemporaryFile(
            "wb", suffix=".jsonl", delete=False) as _fh:
        _fh.write(b"\n" * MAX_BLANK_LINES + b" ")
        _path = _fh.name
    try:
        read_events_file(_path)
        check("reader blank final cap ditolak", False)
    except TelemetryError:
        check("reader blank final cap ditolak", True)
    finally:
        Path(_path).unlink(missing_ok=True)
    # ESS tak boleh memulihkan sub-hitungan strata audit:
    # strata p=0,1 teraudit 2 (fp 0) -> ESS disupresi.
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
    check("v2 ESS strata kecil disupresi",
          ess_agg["criteria"][0]["audit_ess"] is None
          and ess_agg["overall"].get(
              "suppressed_differencing_guard") is True,
          ess_agg["criteria"][0])
    # n_overturned/outcome tak boleh memulihkan non-appeal=1.
    comp = aggregate_v2(
        [event_v2(11000 + i, appealed=True, overturned=True,
                  override_reason="FALSE_LOCUS",
                  adjudicator_independent=True,
                  appeal_friction_bucket="LOW",
                  post_override_outcome="NONE_OBSERVED")
         for i in range(99)]
        + [event_v2(11099)])["criteria"][0]
    check("v2 overturn tak pulihkan non-appeal kecil",
          comp["n_overturned"] is None
          and all(v is None
                  for v in comp["post_override_outcomes"].values())
          and comp["post_override_unknown_share"] is None
          and comp["post_override_bad_outcome_rate_known"]
          is None, comp)
    print(f"self-test: OK (appeal_telemetry: {len(checks)} "
          "pemeriksaan — metadata-saja fail-closed, Wilson, "
          "flag >5%, v2 denominator/audit/MNAR/supresi)")
    return 0


def read_events_file(path):
    """Baca JSONL streaming dengan cap byte total, byte per
    baris, dan baris kosong — cap event saja tidak membatasi
    memori masukan raksasa."""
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
                f"baris melebihi cap {MAX_LINE_BYTES} byte")
        text_line = raw_line.decode("utf-8").rstrip("\r\n")
        if not text_line.strip():
            blanks += 1
            if blanks > MAX_BLANK_LINES:
                raise TelemetryError(
                    "baris kosong melebihi cap "
                    f"{MAX_BLANK_LINES}")
            lines.append("")
            return
        if events >= MAX_EVENTS:
            raise TelemetryError(
                f"melebihi cap {MAX_EVENTS} event")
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
                    f"masukan melebihi cap {MAX_INPUT_BYTES} byte")
            buffer.extend(chunk)
            while True:
                idx = buffer.find(b"\n", offset)
                if idx < 0:
                    if len(buffer) - offset > MAX_LINE_BYTES + 2:
                        raise TelemetryError(
                            "baris melebihi cap "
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
        description="Telemetri banding metadata-saja "
                    "(validasi fail-closed + agregasi Wilson).")
    parser.add_argument("--self-test", action="store_true",
                        help="jalankan self-test")
    sub = parser.add_subparsers(dest="command")
    for name in ("validate", "aggregate"):
        p = sub.add_parser(name)
        p.add_argument("path", help="berkas event JSONL")
    args = parser.parse_args(argv)
    if args.self_test and args.command is not None:
        print("galat: --self-test tidak boleh digabung sub-perintah",
              file=sys.stderr)
        return 2
    if args.self_test:
        return self_test()
    if args.command in ("validate", "aggregate"):
        try:
            events = read_events_file(args.path)
        except (OSError, UnicodeDecodeError) as exc:
            print(f"galat: tidak bisa membaca {args.path}: {exc}",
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
