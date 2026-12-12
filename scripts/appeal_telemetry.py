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
overturned. Agregasi: laju overturn per criterion_id + interval
Wilson 95%, flag bila laju titik > 5% (flag kuat bila batas bawah
Wilson juga > 5%).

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
            f"field event harus persis {sorted(_FIELDS)}; "
            f"dapat {sorted(obj)}")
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
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        if len(line.encode("utf-8")) > MAX_LINE_BYTES:
            raise TelemetryError(
                f"baris {lineno}: melebihi cap {MAX_LINE_BYTES} byte")
        if len(events) >= MAX_EVENTS:
            raise TelemetryError(
                f"melebihi cap {MAX_EVENTS} event")

        def no_duplicates(pairs, _lineno=lineno):
            obj = {}
            for k, v in pairs:
                if k in obj:
                    raise TelemetryError(
                        f"baris {_lineno}: kunci JSON duplikat {k!r}")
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
        try:
            event = validate_event(raw)
        except TelemetryError as exc:
            raise TelemetryError(f"baris {lineno}: {exc}")
        pair = (event["manifest_id_hash"], event["criterion_id"])
        if pair in seen_pairs:
            raise TelemetryError(
                f"baris {lineno}: event duplikat "
                "(manifest_id_hash, criterion_id)")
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
    for criterion in sorted(per):
        n = per[criterion]["n"]
        k = per[criterion]["overturned"]
        rate = k / n
        low, high = wilson_interval(k, n)
        criteria.append({
            "criterion_id": criterion,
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
    total_k = sum(c["overturned"] for c in criteria)
    return {
        "schema": "appeal-telemetry-aggregate/1",
        "total_events": total_n,
        "total_overturned": total_k,
        "overall_overturn_rate": (round(total_k / total_n, 6)
                                  if total_n else None),
        "flag_threshold": FLAG_RATE,
        "criteria": criteria,
        "flagged_criteria": [c["criterion_id"] for c in criteria
                             if c["flagged"]],
        "override_reasons": reasons,
    }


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

    # Agregasi: K-CODE-01 3/40 = 7,5% terflag; K-TEST-01 1/40
    # = 2,5% tidak; tepi tepat 5% (2/40) tidak terflag (>5%).
    events = []
    for i in range(40):
        events.append(_event(
            manifest_id_hash=f"{i:064x}",
            overturned=i < 3,
            override_reason="FALSE_LOCUS" if i < 3 else None))
    for i in range(40):
        events.append(_event(
            manifest_id_hash=f"{1000 + i:064x}",
            criterion_id="K-TEST-01",
            overturned=i < 1,
            override_reason="AMBIGUOUS_SPEC" if i < 1 else None))
    for i in range(40):
        events.append(_event(
            manifest_id_hash=f"{2000 + i:064x}",
            criterion_id="K-DOC-01",
            overturned=i < 2,
            override_reason="STALE_RULE" if i < 2 else None))
    agg = aggregate(events)
    by_id = {c["criterion_id"]: c for c in agg["criteria"]}
    check("agregasi total", agg["total_events"] == 120
          and agg["total_overturned"] == 6, agg)
    check("7,5% terflag", by_id["K-CODE-01"]["flagged"] is True
          and by_id["K-CODE-01"]["overturn_rate"] == 0.075)
    check("2,5% tidak terflag",
          by_id["K-TEST-01"]["flagged"] is False)
    check("tepat 5% tidak terflag",
          by_id["K-DOC-01"]["flagged"] is False
          and by_id["K-DOC-01"]["overturn_rate"] == 0.05)
    check("flagged_criteria persis",
          agg["flagged_criteria"] == ["K-CODE-01"], agg)
    check("alasan terhitung",
          agg["override_reasons"]["FALSE_LOCUS"] == 3
          and agg["override_reasons"]["INTENTIONAL_PATTERN"] == 0)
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
    print(f"self-test: OK (appeal_telemetry: {len(checks)} "
          "pemeriksaan — metadata-saja fail-closed, Wilson, "
          "flag >5%)")
    return 0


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
            text = Path(args.path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"galat: tidak bisa membaca {args.path}: {exc}",
                  file=sys.stderr)
            return 1
        try:
            events = parse_events_text(text)
        except TelemetryError as exc:
            print(json.dumps({"ok": False, "error": str(exc)},
                             sort_keys=True))
            return 2
        if args.command == "validate":
            print(json.dumps({"ok": True, "events": len(events)},
                             sort_keys=True))
        else:
            print(json.dumps(aggregate(events), indent=2,
                             sort_keys=True))
        return 0
    parser.print_usage(sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
