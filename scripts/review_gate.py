#!/usr/bin/env python3
"""Gerbang review bertanda tangan HMAC-SHA256 (review gate).

Manifest review JSON terikat pada head_sha + base_sha +
rubric_sha256 + model_snapshot_id + status + findings + agregat
canary, ditandatangani HMAC-SHA256 dengan kunci dari env / berkas
kunci (tidak pernah hardcode di kode). Perintah:

  python3 review_gate.py create --out review.json \
      --head-sha <git-sha> --base-sha <git-sha> \
      --rubric-sha256 <64-hex> --model-snapshot-id <id> \
      --status PASS|BLOCKER|SERVICE_UNAVAILABLE \
      [--findings-file findings.json | --findings-json '[...]'] \
      --canary-total N --canary-passed N --canary-failed N
  python3 review_gate.py create-break-glass --manifest review.json \
      --out break-glass.json --actor <maintainer> --reason <alasan>
  python3 review_gate.py verify review.json \
      --head-sha <git-sha> --base-sha <git-sha> \
      --rubric-sha256 <64-hex> --model-snapshot-id <id> \
      [--break-glass-manifest break-glass.json] \
      [--audit-out audit.json] [--max-age-seconds N]
  python3 review_gate.py --self-test

--rubric-sha256 dan --model-snapshot-id WAJIB pada verify (tanpa
keduanya ikatan rubrik/model bisa dilewati diam-diam). --self-test
tidak boleh digabung sub-perintah apa pun (kombinasi -> exit 2).
Umur manifest maksimum default 7 hari (--max-age-seconds untuk
mengubahnya secara eksplisit, 1 detik s.d. 10 tahun; tidak ada
mode "tanpa batas umur" — manifest replay dari 1970 ditolak).
Singkatan opsi (--head untuk --head-sha) dan argumen duplikat
ditolak: yang terakhir tidak menang diam-diam.

Kunci: --key-file > env REVIEW_GATE_HMAC_KEY_FILE > env
REVIEW_GATE_HMAC_KEY. Kunci break-glass terpisah (dianjurkan):
--break-glass-key-file > env REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE >
env REVIEW_GATE_BREAK_GLASS_HMAC_KEY; tanpa konfigurasi break-glass
sama sekali kunci utama dipakai. Konfigurasi yang diberikan tetapi
KOSONG (--key-file "", env kunci/berkas kunci = "",
--break-glass-key-file "", env break-glass = "") ditolak exit 2 —
tidak pernah fallback/downgrade diam-diam ke sumber lain atau ke
kunci utama. Kunci minimal 16 byte; pakai 32 byte acak atau lebih.
Aturan kosong yang sama berlaku untuk --findings-file,
--break-glass-manifest, --audit-out, --out, dan --manifest.

Kode keluar verify (fail-closed, tanpa traceback):
  0  lolos (PASS sah, atau SERVICE_UNAVAILABLE + break-glass sah).
  1  gerbang gagal: manifest hilang / JSON rusak (tidak ter-parse) /
     tanda tangan hilang atau salah / isi ditamper / head atau base
     basi (tidak cocok dengan yang diharapkan) / rubric atau model
     tidak cocok / status BLOCKER / finding blocker belum selesai /
     canary gagal atau PASS tanpa canary / SERVICE_UNAVAILABLE tanpa
     break-glass sah / break-glass tidak sah.
  2  masukan rusak secara skema/pemakaian: kunci JSON duplikat,
     tipe salah, format sha salah, field hilang/tak dikenal, enum
     salah, kunci HMAC tidak tersedia/terlalu pendek, surrogate
     lone, nesting JSON terlalu dalam, integer raksasa, env kunci
     bukan UTF-8, masukan melebihi cap ukuran, --self-test digabung
     sub-perintah, --audit-out/--out menimpa berkas arbitrer,
     masukan/keluaran bukan berkas reguler (FIFO/device/socket/
     direktori/symlink keluaran), konfigurasi kosong eksplisit,
     singkatan/duplikat argumen, kesalahan parse argumen. JSON yang
     ter-parse tetapi skemanya salah adalah kelas 2; berkas hilang /
     tidak ter-parse adalah kelas 1. Audit JSON verify selalu
     tercetak ke stdout, termasuk pada kelas 2 di atas dan pada
     kesalahan argparse (argumen hilang/tak dikenal/tipe salah);
     pada kesalahan parse, audit hanya ke stdout karena --audit-out
     sendiri belum tervalidasi.

Masukan berkas (manifest, break-glass, findings, kunci) wajib
berkas reguler: di-stat dulu lalu dibuka O_NONBLOCK dan di-fstat
ulang — FIFO tidak pernah membuat proses menggantung menunggu
penulis. Keluaran (--out/--audit-out) hanya boleh berupa path baru,
berkas kosong, atau keluaran sejenis sebelumnya (skema sama);
target ada yang bukan reguler, symlink, executable, berkas kritis
repo, skrip ini sendiri, atau berkas arbitrer lain ditolak tanpa
diubah. Path di bawah /dev, /proc, /sys ditolak secara leksikal
tanpa menyentuhnya.

Break-glass HANYA meloloskan SERVICE_UNAVAILABLE, dan HANYA dalam
bentuk manifest terpisah bertanda tangan yang terikat head/base +
digest manifest review. Tidak ada bentuk argumen actor/reason:
actor yang dinyatakan sendiri oleh pemanggil verify bukan bukti
otorisasi maintainer. Jalur break-glass juga mewajibkan
--audit-out persisten; tanpa berkas audit yang berhasil ditulis,
SERVICE_UNAVAILABLE tidak lolos. Break-glass tidak pernah
meloloskan status BLOCKER, finding blocker belum selesai, canary
gagal, manifest tamper/basi, atau skema rusak. Timestamp
break-glass tidak boleh di masa depan (> toleransi jam) dan tidak
boleh mendahului created_at manifest review (mis. 1970).
Lihat references/review-gate.md.

HMAC bersifat simetris: siapa pun yang memegang kunci bisa membuat
manifest PASS. Ini bukti integritas + ikatan konteks, bukan bukti
independensi reviewer. Kunci hanya boleh dipegang layanan reviewer
/ secret CI tepercaya, bukan penulis PR.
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
MAX_MAX_AGE_SECONDS = 315_576_000  # 10 tahun; di atas ini pemakaian salah
DEFAULT_MAX_AGE_SECONDS = 7 * 24 * 3600  # 7 hari; replay lama ditolak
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
    """Kegagalan bersih dengan kode keluar 1 (gerbang) atau 2 (skema)."""

    def __init__(self, code, reason):
        super().__init__(reason)
        self.code = code
        self.reason = reason


class _ParseError(Exception):
    """Kesalahan argparse yang ditangkap main() supaya verify tetap
    mencetak audit JSON (argparse bawaan exit 2 tanpa audit)."""


class _DuplicateKey(Exception):
    pass


class _BadConstant(Exception):
    pass


class _BadNumber(Exception):
    pass


def _short(value, limit=80):
    """Repr terpotong untuk pesan error: nilai masukan bisa 1 MB,
    pesan/audit tidak boleh ikut membengkak (DoS output)."""
    text = repr(value)
    return text if len(text) <= limit else text[:limit] + "...<terpotong>"


def _has_surrogate(text):
    return any(0xD800 <= ord(c) <= 0xDFFF for c in text)


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def _parse_timestamp(value, field):
    if not isinstance(value, str) or not value.strip():
        raise GateError(2, f"{field} harus string timestamp ISO-8601")
    if len(value) > 64 or _has_surrogate(value):
        raise GateError(2, f"{field} bukan timestamp ISO-8601 sah: {_short(value)}")
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        raise GateError(2, f"{field} bukan timestamp ISO-8601 sah: {_short(value)}")
    if parsed.tzinfo is None:
        raise GateError(2, f"{field} wajib memuat zona waktu: {_short(value)}")
    return parsed


def _check_sha(value, field, lengths):
    if not isinstance(value, str):
        raise GateError(2, f"{field} harus string sha, bukan {type(value).__name__}")
    if len(value) not in lengths or not _HEX_RE.match(value):
        want = "/".join(str(n) for n in lengths)
        raise GateError(2, f"{field} format sha salah (wajib {want} hex): {_short(value)}")
    return value.lower()


def _check_text(value, field, max_len):
    if not isinstance(value, str):
        raise GateError(2, f"{field} harus string, bukan {type(value).__name__}")
    if not value.strip():
        raise GateError(2, f"{field} tidak boleh kosong")
    if len(value) > max_len:
        raise GateError(2, f"{field} melebihi {max_len} karakter")
    if _has_surrogate(value):
        raise GateError(2, f"{field} memuat surrogate lone (bukan UTF-8 sah)")
    if any(ord(c) < 0x20 and c not in "\t\n" for c in value):
        raise GateError(2, f"{field} memuat karakter kontrol")
    return value


def _check_int(value, field):
    # bool adalah subkelas int di Python — tolak eksplisit.
    if isinstance(value, bool) or not isinstance(value, int):
        raise GateError(2, f"{field} harus integer, bukan {type(value).__name__}")
    if value < 0:
        raise GateError(2, f"{field} tidak boleh negatif: {value}")
    if value > MAX_CANARY_COUNT:
        raise GateError(2, f"{field} melebihi batas {MAX_CANARY_COUNT}: {value}")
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
    # Integer raksasa (ribuan digit) adalah masukan rusak kelas 2,
    # bukan kegagalan gerbang; batasi sebelum konversi int Python
    # (yang juga punya batas digit sendiri dan melempar ValueError).
    digits = text[1:] if text[:1] in "+-" else text
    if len(digits) > MAX_INT_DIGITS:
        raise _BadNumber(f"integer melebihi {MAX_INT_DIGITS} digit")
    return int(text)


def _parse_float_strict(text):
    if len(text) > 64:
        raise _BadNumber("float terlalu panjang")
    value = float(text)
    if not math.isfinite(value):
        raise _BadNumber("float tidak hingga")
    return value


def _check_json_depth(text, what):
    """Cap nesting sebelum json.loads: nesting puluhan ribu membuat
    parser rekursif melempar RecursionError. Pindai byte demi byte
    dengan kesadaran string/escape; kurung di dalam string bukan
    nesting. Skema sah hanya butuh kedalaman ~3."""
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
                raise GateError(2, f"{what}: nesting JSON melebihi "
                                   f"{MAX_JSON_DEPTH} tingkat")
        elif ch in "]}":
            depth = max(0, depth - 1)


def _check_no_surrogates(obj, what):
    """Surrogate lone (mis. \\ud800) ter-parse oleh json Python
    tetapi bukan Unicode sah: encode UTF-8 kanonis akan meledak.
    Tolak di seluruh struktur (kunci + nilai), iteratif."""
    stack = [obj]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            if _has_surrogate(item):
                raise GateError(2, f"{what}: string memuat surrogate lone "
                                   "(bukan UTF-8 sah)")
        elif isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


def parse_json_bytes(data, what, syntax_code=1):
    """Parse JSON ketat: kunci duplikat / surrogate / nesting /
    integer raksasa / konstanta -> exit 2, sintaks rusak ->
    syntax_code (1 untuk manifest: kelas hilang/rusak; 2 untuk
    masukan create)."""
    if len(data) > MAX_MANIFEST_BYTES:
        raise GateError(2, f"{what} melebihi batas {MAX_MANIFEST_BYTES} byte")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise GateError(syntax_code, f"{what} bukan UTF-8 sah")
    _check_json_depth(text, what)
    try:
        parsed = json.loads(text, object_pairs_hook=_object_no_duplicates,
                            parse_constant=_reject_constant,
                            parse_int=_parse_int_strict,
                            parse_float=_parse_float_strict)
    except _DuplicateKey as exc:
        raise GateError(2, f"{what}: kunci JSON duplikat: {_short(exc.args[0])}")
    except _BadConstant as exc:
        raise GateError(2, f"{what}: konstanta JSON tidak sah: {exc.args[0]}")
    except _BadNumber as exc:
        raise GateError(2, f"{what}: angka tidak sah: {exc.args[0]}")
    except RecursionError:
        raise GateError(2, f"{what}: nesting JSON terlalu dalam")
    except ValueError:
        raise GateError(syntax_code, f"{what} rusak: JSON tidak ter-parse")
    _check_no_surrogates(parsed, what)
    return parsed


_SYSTEM_PREFIXES = ("/dev", "/proc", "/sys")


def _check_path_not_empty(path, label):
    """Path yang diberikan eksplisit tetapi kosong adalah konfigurasi
    rusak (exit 2), bukan "tidak diberikan" — tanpa cek ini nilai
    kosong jatuh diam-diam ke fallback (findings kosong, kunci
    utama, tanpa audit)."""
    if path is not None and path == "":
        raise GateError(2, f"{label} kosong: path eksplisit kosong "
                           "ditolak, tidak ada fallback diam-diam")
    return path


def _is_system_path(path):
    """True bila path (dinormalisasi leksikal, tanpa menyentuh
    filesystem) berada di /dev, /proc, atau /sys. Dicek sebelum
    stat/open apa pun: berkas spesial device tidak pernah dibuka,
    dibaca, atau ditimpa oleh gerbang ini."""
    absolute = os.path.abspath(str(path))
    return any(absolute == prefix or absolute.startswith(prefix + "/")
               for prefix in _SYSTEM_PREFIXES)


def read_bytes(path, what, missing_code=1, max_bytes=MAX_MANIFEST_BYTES):
    """Baca berkas REGULER dengan cap ukuran. Urutan anti-hang:
    tolak path kosong/sistem secara leksikal, stat dulu (FIFO /
    device / socket / direktori ditolak exit 2 tanpa dibuka —
    membuka FIFO untuk dibaca menggantung menunggu penulis), lalu
    buka O_NONBLOCK dan fstat ulang (menutup lomba tukar berkas
    antara stat dan open), lalu baca streaming berhenti di cap+1
    (berkas yang tumbuh sesudah stat tetap berhenti di cap).
    Melebihi cap / bukan reguler -> exit 2; hilang/tidak terbaca
    -> missing_code."""
    _check_path_not_empty(path, what)
    if path is None or "\x00" in str(path):
        raise GateError(2, f"{what}: path tidak sah {_short(str(path))}")
    if _is_system_path(path):
        raise GateError(2, f"{what}: path sistem/spesial ditolak "
                           f"{_short(str(path))}")
    try:
        info = os.stat(path)
    except ValueError:
        raise GateError(2, f"{what}: path tidak sah {_short(str(path))}")
    except OSError as exc:
        raise GateError(missing_code, f"{what} tidak bisa dibaca "
                                      f"({_short(str(path))}): "
                                      f"{exc.strerror or exc}")
    if not stat_mod.S_ISREG(info.st_mode):
        raise GateError(2, f"{what} bukan berkas reguler "
                           f"({_short(str(path))}): FIFO/device/socket/"
                           "direktori ditolak")
    if info.st_size > max_bytes:
        raise GateError(2, f"{what} melebihi batas {max_bytes} byte "
                           f"(ukuran {info.st_size})")
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except ValueError:
        raise GateError(2, f"{what}: path tidak sah {_short(str(path))}")
    except OSError as exc:
        raise GateError(missing_code, f"{what} tidak bisa dibaca "
                                      f"({_short(str(path))}): "
                                      f"{exc.strerror or exc}")
    chunks = []
    total = 0
    try:
        opened = os.fstat(fd)
        if not stat_mod.S_ISREG(opened.st_mode):
            raise GateError(2, f"{what} bukan berkas reguler "
                               f"({_short(str(path))})")
        if opened.st_size > max_bytes:
            raise GateError(2, f"{what} melebihi batas {max_bytes} byte "
                               f"(ukuran {opened.st_size})")
        while total <= max_bytes:
            chunk = os.read(fd, min(65_536, max_bytes + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
    except GateError:
        raise
    except OSError as exc:
        raise GateError(missing_code, f"{what} tidak bisa dibaca "
                                      f"({_short(str(path))}): "
                                      f"{exc.strerror or exc}")
    finally:
        os.close(fd)
    if total > max_bytes:
        raise GateError(2, f"{what} melebihi batas {max_bytes} byte")
    return b"".join(chunks)


def _check_field_set(obj, fields, what):
    if not isinstance(obj, dict):
        raise GateError(2, f"{what} harus objek JSON, bukan {type(obj).__name__}")
    # Tanda tangan hilang = kelas tamper/tanda-tangan-salah (exit 1),
    # bukan sekadar skema; field lain hilang/tak dikenal = exit 2.
    if "signature" in fields and "signature" not in obj:
        raise GateError(1, f"{what} tanpa tanda tangan")
    missing = sorted(fields - set(obj))
    if missing:
        raise GateError(2, f"{what}: field wajib hilang: "
                           f"{_short(', '.join(missing))}")
    unknown = sorted(set(obj) - fields)
    if unknown:
        raise GateError(2, f"{what}: field tak dikenal: "
                           f"{_short(', '.join(unknown))}")


def _check_signature_field(obj, what):
    sig = obj["signature"]
    if not isinstance(sig, str):
        raise GateError(2, f"{what}.signature harus string, "
                           f"bukan {type(sig).__name__}")
    if len(sig) != 64 or not _HEX_RE.match(sig):
        raise GateError(1, f"{what}: tanda tangan salah format (bukan 64 hex)")
    if obj["signature_alg"] != "HMAC-SHA256":
        raise GateError(2, f"{what}.signature_alg harus 'HMAC-SHA256'")


def validate_findings(findings, what="findings"):
    if not isinstance(findings, list):
        raise GateError(2, f"{what} harus list, bukan {type(findings).__name__}")
    seen = set()
    for i, finding in enumerate(findings):
        label = f"{what}[{i}]"
        if not isinstance(finding, dict):
            raise GateError(2, f"{label} harus objek, bukan {type(finding).__name__}")
        missing = sorted(_FINDING_FIELDS - set(finding))
        unknown = sorted(set(finding) - _FINDING_FIELDS)
        if missing or unknown:
            raise GateError(2, f"{label}: field hilang {_short(missing)} / "
                               f"tak dikenal {_short(unknown)}")
        _check_text(finding["id"], f"{label}.id", 200)
        if finding["id"] in seen:
            raise GateError(2, f"{what}: id finding duplikat: {_short(finding['id'])}")
        seen.add(finding["id"])
        if finding["severity"] not in SEVERITIES:
            raise GateError(2, f"{label}.severity harus salah satu {SEVERITIES}")
        if not isinstance(finding["resolved"], bool):
            raise GateError(2, f"{label}.resolved harus boolean")
        _check_text(finding["summary"], f"{label}.summary", 2000)
    return findings


def validate_canary(canary, what="canary"):
    if not isinstance(canary, dict):
        raise GateError(2, f"{what} harus objek, bukan {type(canary).__name__}")
    missing = sorted(_CANARY_FIELDS - set(canary))
    unknown = sorted(set(canary) - _CANARY_FIELDS)
    if missing or unknown:
        raise GateError(2, f"{what}: field hilang {_short(missing)} / "
                           f"tak dikenal {_short(unknown)}")
    total = _check_int(canary["total"], f"{what}.total")
    passed = _check_int(canary["passed"], f"{what}.passed")
    failed = _check_int(canary["failed"], f"{what}.failed")
    if passed + failed != total:
        raise GateError(2, f"{what}: passed+failed ({passed}+{failed}) != total ({total})")
    return canary


def validate_review_manifest(obj):
    _check_field_set(obj, _REVIEW_FIELDS, "manifest")
    if obj["schema"] != SCHEMA:
        raise GateError(2, f"manifest.schema harus {SCHEMA!r}")
    _check_sha(obj["head_sha"], "manifest.head_sha", (40, 64))
    _check_sha(obj["base_sha"], "manifest.base_sha", (40, 64))
    _check_sha(obj["rubric_sha256"], "manifest.rubric_sha256", (64,))
    _check_text(obj["model_snapshot_id"], "manifest.model_snapshot_id", 200)
    if obj["status"] not in STATUSES:
        raise GateError(2, f"manifest.status harus salah satu {STATUSES}")
    validate_findings(obj["findings"], "manifest.findings")
    validate_canary(obj["canary"], "manifest.canary")
    _parse_timestamp(obj["created_at"], "manifest.created_at")
    _check_signature_field(obj, "manifest")
    return obj


def validate_break_glass_manifest(obj):
    _check_field_set(obj, _BREAK_GLASS_FIELDS, "manifest break-glass")
    if obj["schema"] != SCHEMA_BREAK_GLASS:
        raise GateError(2, f"manifest break-glass.schema harus {SCHEMA_BREAK_GLASS!r}")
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
        raise GateError(2, "isi tidak bisa dikanonisasi (surrogate / "
                           "angka raksasa / nesting)")


def manifest_digest(obj):
    """Digest isi manifest termasuk tanda tangan, atas bentuk
    kanonis — memformat ulang / mengurutkan kunci berkas tidak
    mengubah digest; mengubah isi apa pun mengubahnya."""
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
    """Kunci dari berkas eksplisit > env berkas > env nilai.
    Tanpa kunci / terlalu pendek -> exit 2 (konfigurasi), tidak
    pernah fallback ke kunci bawaan apa pun. Sumber terpilih yang
    KOSONG (argumen "" atau env terpasang = "") juga exit 2:
    konfigurasi kosong eksplisit tidak jatuh diam-diam ke sumber
    berikutnya."""
    if explicit_file is not None:
        _check_path_not_empty(explicit_file, f"berkas kunci {label}")
        raw = read_bytes(explicit_file, f"berkas kunci {label}",
                         missing_code=2, max_bytes=MAX_KEY_BYTES)
        key = raw.rstrip(b"\r\n")
    elif env_file in os.environ:
        _check_path_not_empty(os.environ[env_file], f"env {env_file}")
        raw = read_bytes(os.environ[env_file], f"berkas kunci {label}",
                         missing_code=2, max_bytes=MAX_KEY_BYTES)
        key = raw.rstrip(b"\r\n")
    elif env_value in os.environ:
        if os.environ[env_value] == "":
            raise GateError(2, f"env {env_value} kosong: konfigurasi "
                               "kunci kosong eksplisit ditolak, tidak "
                               "ada fallback diam-diam")
        value = os.environ[env_value]
        # Env bukan UTF-8 sah tiba sebagai surrogate (surrogateescape):
        # konfigurasi rusak kelas 2, bukan kegagalan gerbang kelas 1.
        if _has_surrogate(value):
            raise GateError(2, f"env {env_value} bukan UTF-8 sah")
        if len(value) > MAX_KEY_BYTES:
            raise GateError(2, f"env {env_value} melebihi batas "
                               f"{MAX_KEY_BYTES} byte")
        try:
            key = value.encode("utf-8")
        except UnicodeEncodeError:
            raise GateError(2, f"env {env_value} bukan UTF-8 sah")
        if len(key) > MAX_KEY_BYTES:
            raise GateError(2, f"env {env_value} melebihi batas "
                               f"{MAX_KEY_BYTES} byte")
    else:
        raise GateError(2, f"kunci {label} tidak tersedia: isi --key-file / "
                           f"env {env_file} / env {env_value}")
    if len(key) < MIN_KEY_BYTES:
        raise GateError(2, f"kunci {label} terlalu pendek "
                           f"(< {MIN_KEY_BYTES} byte)")
    return key


def main_key(args):
    return load_key(getattr(args, "key_file", None),
                    "REVIEW_GATE_HMAC_KEY_FILE", "REVIEW_GATE_HMAC_KEY",
                    "utama")


def break_glass_key(args, fallback):
    """Kunci break-glass terpisah bila DIKONFIGURASI — termasuk
    konfigurasi kosong, yang ditolak load_key exit 2. Hanya bila
    tidak ada konfigurasi break-glass sama sekali (argumen tidak
    diberikan dan kedua env tidak terpasang) kunci utama dipakai;
    env/argumen kosong tidak pernah downgrade diam-diam ke kunci
    utama."""
    explicit = getattr(args, "break_glass_key_file", None)
    if explicit is not None \
            or "REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE" in os.environ \
            or "REVIEW_GATE_BREAK_GLASS_HMAC_KEY" in os.environ:
        return load_key(explicit, "REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE",
                        "REVIEW_GATE_BREAK_GLASS_HMAC_KEY", "break-glass")
    return fallback


def _critical_output_paths():
    """Berkas yang tidak pernah boleh ditimpa keluaran gerbang:
    skrip ini sendiri dan berkas kritis repo di sekitarnya (bila
    skrip dijalankan dari pohon repo). Perlindungan ini berlapis di
    atas cek skema keluaran-sejenis di _check_output_target."""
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
    """Target keluaran (--out/--audit-out) tidak boleh menimpa
    berkas arbitrer atau spesial. Yang diizinkan hanya: path yang
    belum ada, berkas reguler kosong, atau keluaran sejenis
    sebelumnya (JSON dengan schema yang sama — rerun CI menimpa
    audit/manifest lamanya sendiri). Ditolak exit 2 tanpa diubah:
    path kosong/sistem (/dev, /proc, /sys — leksikal, tanpa
    disentuh), target ada bukan reguler (FIFO/device/socket/
    direktori), symlink (termasuk ke berkas reguler), berkas
    executable / skrip, berkas kritis repo, skrip ini sendiri
    (termasuk hardlink), path di dalam .git, dan berkas reguler
    lain apa pun yang isinya bukan keluaran sejenis."""
    _check_path_not_empty(path, label)
    if path is None or "\x00" in str(path) or str(path).endswith("/"):
        raise GateError(2, f"{label}: path tidak sah {_short(str(path))}")
    if _is_system_path(path):
        raise GateError(2, f"{label}: path sistem/spesial ditolak "
                           f"{_short(str(path))}")
    target = Path(path)
    # Direktori induk ter-resolve (symlink induk ke /dev dsb. tetap
    # tertangkap) tanpa me-resolve komponen terakhir.
    try:
        parent = (target.parent or Path(".")).resolve()
    except (OSError, RuntimeError, ValueError):
        parent = Path(os.path.abspath(str(target.parent or ".")))
    resolved = parent / target.name
    if any(str(resolved) == prefix
           or str(resolved).startswith(prefix + "/")
           for prefix in _SYSTEM_PREFIXES):
        raise GateError(2, f"{label}: path sistem/spesial ditolak "
                           f"{_short(str(path))}")
    if ".git" in resolved.parts:
        raise GateError(2, f"{label} di dalam .git ditolak "
                           f"{_short(str(path))}")
    critical, script = _critical_output_paths()
    if resolved in critical:
        raise GateError(2, f"{label} tidak boleh menimpa berkas "
                           f"kritis {_short(str(path))}")
    # lstat sesudah cek induk sistem: induk symlink ke path sistem
    # ditolak tanpa men-stat berkas spesial di baliknya.
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        info = None
    except (OSError, ValueError) as exc:
        detail = getattr(exc, "strerror", None) or type(exc).__name__
        raise GateError(2, f"{label} tidak bisa diperiksa "
                           f"({_short(str(path))}): {detail}")
    if target.suffix in (".py", ".sh", ".bash", ".zsh"):
        raise GateError(2, f"{label} suffix skrip ditolak "
                           f"{_short(str(path))}")
    if info is None:
        return
    if stat_mod.S_ISLNK(info.st_mode):
        raise GateError(2, f"{label} adalah symlink, ditolak "
                           f"{_short(str(path))}")
    if not stat_mod.S_ISREG(info.st_mode):
        raise GateError(2, f"{label} ada tetapi bukan berkas reguler "
                           f"({_short(str(path))}): FIFO/device/socket/"
                           "direktori ditolak")
    if script is not None:
        try:
            if os.path.samefile(path, script):
                raise GateError(2, f"{label} tidak boleh menimpa skrip "
                                   "review_gate.py sendiri")
        except GateError:
            raise
        except (OSError, ValueError):
            pass
        if parent == script.parent and target.suffix == ".py":
            raise GateError(2, f"{label} tidak boleh menimpa skrip "
                               f"{_short(str(path))}")
    if info.st_mode & 0o111 or target.suffix in (".py", ".sh", ".bash",
                                                 ".zsh"):
        raise GateError(2, f"{label} adalah berkas executable/skrip, "
                           f"ditolak {_short(str(path))}")
    if info.st_size == 0:
        return
    if info.st_size > MAX_MANIFEST_BYTES:
        raise GateError(2, f"{label} ada dan melebihi batas "
                           f"{MAX_MANIFEST_BYTES} byte; menolak menimpa "
                           f"{_short(str(path))}")
    try:
        existing = parse_json_bytes(
            read_bytes(path, label, missing_code=2), label, syntax_code=2)
    except GateError:
        raise GateError(2, f"{label} menimpa berkas arbitrer yang ada "
                           f"ditolak {_short(str(path))}: hanya path "
                           "baru, berkas kosong, atau keluaran sejenis "
                           f"({expected_schema}) yang boleh ditimpa")
    if not isinstance(existing, dict) \
            or existing.get("schema") != expected_schema:
        raise GateError(2, f"{label} menimpa berkas arbitrer yang ada "
                           f"ditolak {_short(str(path))}: hanya path "
                           "baru, berkas kosong, atau keluaran sejenis "
                           f"({expected_schema}) yang boleh ditimpa")


def write_json_atomic(path, obj, expected_schema, label="keluaran"):
    _check_output_target(path, label, expected_schema)
    target = Path(path)
    try:
        fd, tmp = tempfile.mkstemp(dir=str(target.parent or "."),
                                   prefix=target.name + ".", suffix=".tmp")
    except (OSError, ValueError) as exc:
        detail = getattr(exc, "strerror", None) or type(exc).__name__
        raise GateError(2, f"tidak bisa menulis {_short(str(path))}: {detail}")
    try:
        # ensure_ascii: audit/manifest tetap tertulis walau path atau
        # alasan memuat surrogate dari argv/env (escape \udcXX).
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=True, indent=2, sort_keys=True)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        # Cek ulang tepat sebelum rename: target yang ditukar jadi
        # FIFO/symlink/berkas arbitrer sesudah cek awal tetap
        # ditolak (jendela lomba menyempit; rename sendiri tidak
        # pernah menulis menembus symlink/hardlink target).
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
        raise GateError(2, f"tidak bisa menulis {_short(str(path))}: {detail}")
    # Persistensi direktori sesudah rename: best-effort (audit
    # break-glass wajib persisten, bukan hanya ada di page cache).
    with contextlib.suppress(OSError, ValueError):
        dir_fd = os.open(str(target.parent or "."), os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)


def _print_json(obj):
    print(json.dumps(obj, ensure_ascii=True, sort_keys=True))


def _same_path(a, b):
    """True bila dua path menunjuk berkas yang sama (termasuk lewat
    symlink/hardlink): keluaran tidak boleh menimpa masukan."""
    if a is None or b is None or a == "" or b == "":
        return False
    if _is_system_path(a) or _is_system_path(b):
        # Jangan me-resolve/menyentuh path spesial; samakan leksikal.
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
            raise GateError(2, f"{label} tidak boleh menimpa berkas "
                               f"masukan {_short(str(path))}")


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
        raise GateError(2, "--findings-file dan --findings-json saling eksklusif")
    _check_output_target(args.out, "--out", SCHEMA)
    _reject_output_overwrite(
        args.out, [args.findings_file] + _protected_key_paths(args), "--out")
    if args.findings_file is not None:
        findings = parse_json_bytes(
            read_bytes(args.findings_file, "berkas findings", missing_code=2),
            "berkas findings", syntax_code=2)
    elif args.findings_json is not None:
        if len(args.findings_json) > MAX_MANIFEST_BYTES:
            raise GateError(2, f"--findings-json melebihi batas "
                               f"{MAX_MANIFEST_BYTES} byte")
        try:
            raw_findings = args.findings_json.encode("utf-8")
        except UnicodeEncodeError:
            raise GateError(2, "--findings-json bukan UTF-8 sah")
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
        raise GateError(2, "--created-at terlalu jauh di masa depan")
    key = main_key(args)
    # create hanya memeriksa skema lalu menandatangani; konsistensi
    # status/findings/canary ditegakkan verify (pertahanan berlapis:
    # penandatangan tepercaya, verify tidak percaya konsistensi).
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
        raise GateError(2, "--timestamp break-glass terlalu jauh di masa depan")
    review = validate_review_manifest(parse_json_bytes(
        read_bytes(args.manifest, "manifest review"), "manifest review"))
    if not signature_ok(review, main_key(args)):
        raise GateError(1, "manifest review: tanda tangan salah / isi ditamper; "
                           "break-glass tidak dibuat")
    if review["status"] != "SERVICE_UNAVAILABLE":
        raise GateError(2, "break-glass hanya untuk status SERVICE_UNAVAILABLE, "
                           f"bukan {review['status']}")
    review_created = _parse_timestamp(review["created_at"],
                                      "manifest.created_at")
    if bg_time < review_created - timedelta(seconds=FUTURE_SKEW_SECONDS):
        raise GateError(2, "--timestamp break-glass mendahului manifest "
                           "review (mis. 1970); break-glass tidak bisa "
                           "diterbitkan sebelum review yang diloloskan")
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
    """Validasi manifest break-glass bertanda tangan (satu-satunya
    bentuk yang ada; tidak ada argumen actor/reason) dan catat ke
    audit. Mengembalikan True bila ada break-glass sah. Manifest
    wajib bertanda tangan sah, terikat head/base + digest manifest
    review ini, dan timestamp-nya waras: tidak di masa depan dan
    tidak mendahului manifest review (1970 = ditolak)."""
    _check_path_not_empty(args.break_glass_manifest,
                          "--break-glass-manifest")
    if args.break_glass_manifest is None:
        return False
    bg = validate_break_glass_manifest(parse_json_bytes(
        read_bytes(args.break_glass_manifest, "manifest break-glass"),
        "manifest break-glass"))
    if not signature_ok(bg, break_glass_key(args, key)):
        raise GateError(1, "manifest break-glass: tanda tangan salah / "
                           "isi ditamper")
    if bg["head_sha"].lower() != expected_head \
            or bg["base_sha"].lower() != expected_base:
        raise GateError(1, "manifest break-glass basi: head/base tidak "
                           "cocok dengan yang diharapkan")
    if bg["manifest_sha256"].lower() != manifest_digest(review):
        raise GateError(1, "manifest break-glass tidak terikat manifest "
                           "review ini (digest berbeda)")
    bg_time = _parse_timestamp(bg["timestamp"], "break-glass.timestamp")
    if bg_time > datetime.now(timezone.utc) + timedelta(
            seconds=FUTURE_SKEW_SECONDS):
        raise GateError(1, "manifest break-glass dari masa depan "
                           "(timestamp > sekarang + toleransi jam)")
    if bg_time < review_created - timedelta(seconds=FUTURE_SKEW_SECONDS):
        raise GateError(1, "manifest break-glass mendahului manifest "
                           "review (timestamp mis. 1970)")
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
        # Audit tidak boleh menimpa masukan yang diaudit (manifest /
        # manifest break-glass / berkas kunci) maupun berkas
        # arbitrer/spesial apa pun: itu menghancurkan bukti yang
        # sedang diverifikasi. Target ada hanya boleh audit lama
        # sejenis atau berkas kosong.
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
        # Rubric + model wajib (parser required=True; cek ulang di
        # sini supaya jalur programatik juga tidak bisa melewatinya).
        if args.rubric_sha256 is None or args.model_snapshot_id is None:
            raise GateError(2, "--rubric-sha256 dan --model-snapshot-id "
                               "wajib pada verify")
        expected_rubric = _check_sha(args.rubric_sha256,
                                     "--rubric-sha256", (64,))
        _check_text(args.model_snapshot_id, "--model-snapshot-id", 200)
        # Umur maksimum selalu berlaku: default 7 hari, atau nilai
        # eksplisit pemanggil. Tidak ada mode tanpa batas — replay
        # manifest sangat lama (mis. created_at 1970) ditolak.
        max_age = args.max_age_seconds if args.max_age_seconds is not None \
            else DEFAULT_MAX_AGE_SECONDS
        if max_age <= 0 or max_age > MAX_MAX_AGE_SECONDS:
            raise GateError(2, "--max-age-seconds harus 1.."
                               f"{MAX_MAX_AGE_SECONDS}")
        audit["max_age_seconds"] = max_age
        raw = read_bytes(args.manifest, "manifest review")
        audit["manifest_file_sha256"] = hashlib.sha256(raw).hexdigest()
        review = validate_review_manifest(
            parse_json_bytes(raw, "manifest review"))
        key = main_key(args)
        if not signature_ok(review, key):
            raise GateError(1, "manifest review: tanda tangan salah / "
                               "isi ditamper")
        # Isi baru dipercaya sesudah tanda tangan sah.
        audit["status"] = review["status"]
        audit["head_sha"] = review["head_sha"].lower()
        audit["base_sha"] = review["base_sha"].lower()
        if audit["head_sha"] != expected_head:
            raise GateError(1, "manifest basi: head_sha tidak cocok dengan "
                               "head yang diharapkan")
        if audit["base_sha"] != expected_base:
            raise GateError(1, "manifest basi: base_sha tidak cocok dengan "
                               "base yang diharapkan")
        if review["rubric_sha256"].lower() != expected_rubric:
            raise GateError(1, "manifest basi: rubric_sha256 tidak cocok")
        if review["model_snapshot_id"] != args.model_snapshot_id:
            raise GateError(1, "manifest basi: model_snapshot_id tidak cocok")
        created = _parse_timestamp(review["created_at"], "manifest.created_at")
        now = datetime.now(timezone.utc)
        if created > now + timedelta(seconds=FUTURE_SKEW_SECONDS):
            raise GateError(1, "manifest dari masa depan (created_at > "
                               "sekarang + toleransi jam)")
        if now - created > timedelta(seconds=max_age):
            raise GateError(1, "manifest basi: umur melebihi batas "
                               f"{max_age} detik (--max-age-seconds, "
                               f"default {DEFAULT_MAX_AGE_SECONDS})")
        # Break-glass yang diberikan selalu divalidasi, apa pun
        # statusnya — masukan eksplisit yang rusak tidak diabaikan
        # diam-diam. Validasi ini tidak meloloskan apa pun sendiri.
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
                shown += f", ... (+{len(unresolved) - 20} lagi)"
            blockers.append("finding blocker belum selesai: " + shown)
        if review["canary"]["failed"] > 0:
            blockers.append(f"canary gagal: {review['canary']['failed']}/"
                            f"{review['canary']['total']}")
        if review["status"] == "PASS" and review["canary"]["total"] == 0:
            blockers.append("PASS tanpa bukti canary (total 0)")
        if blockers:
            # Break-glass tidak pernah menembus daftar ini.
            raise GateError(1, "; ".join(blockers)
                            + " (break-glass tidak meloloskan ini)"
                            if has_break_glass else "; ".join(blockers))
        if review["status"] == "SERVICE_UNAVAILABLE":
            if not has_break_glass:
                raise GateError(1, "SERVICE_UNAVAILABLE tanpa manifest "
                                   "break-glass bertanda tangan")
            if args.audit_out is None:
                # Override darurat tanpa audit persisten tidak lolos:
                # stdout saja bukan bukti yang bisa diaudit sesudahnya.
                raise GateError(1, "SERVICE_UNAVAILABLE + break-glass "
                                   "wajib --audit-out persisten")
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
        # Jaring pengaman kelas masukan rusak: audit tetap tercetak,
        # kode 2 (bukan 1 generik tanpa audit).
        code = 2
        audit["reasons"] = [f"masukan tidak sah: {type(exc).__name__}"]
    except Exception as exc:  # fail-closed, audit tetap tercetak
        code = 1
        audit["reasons"] = [f"kesalahan internal: {type(exc).__name__}"]
    audit["exit_code"] = code
    if args.audit_out is not None and not audit_out_blocked:
        try:
            write_json_atomic(args.audit_out, audit, SCHEMA_AUDIT,
                              "--audit-out")
        except GateError as exc:
            # Audit gagal ditulis: lolos (0) menjadi gagal (1)
            # fail-closed, tetapi kode gagal yang sudah ada tidak
            # diubah (2 tetap 2, 1 tetap 1).
            audit["ok"] = False
            audit["decision"] = "BLOCKED"
            audit["reasons"] = audit["reasons"] + [exc.reason]
            if code == 0:
                code = 1
            audit["exit_code"] = code
    _print_json(audit)
    return code


class _GateArgumentParser(argparse.ArgumentParser):
    """Parser yang melempar _ParseError alih-alih mencetak usage ke
    stderr + SystemExit(2): main() mengubahnya jadi JSON error,
    dan untuk verify jadi audit JSON — audit verify selalu
    tercetak, termasuk argumen hilang/tak dikenal/tipe salah/
    singkatan/duplikat. --help tetap perilaku argparse biasa."""

    def error(self, message):
        raise _ParseError(message)


class _UniqueAction(argparse.Action):
    """Argumen yang sama diberikan dua kali ditolak: nilai terakhir
    tidak menang diam-diam atas nilai pertama (mis. --head-sha sah
    lalu --head-sha lain, atau --audit-out ganda)."""

    def __call__(self, parser, namespace, values, option_string=None):
        seen = getattr(namespace, "_seen_options", None)
        if seen is None:
            seen = set()
            namespace._seen_options = seen
        if self.dest in seen:
            raise argparse.ArgumentError(
                self, f"argumen duplikat: {option_string or self.dest}")
        seen.add(self.dest)
        if self.nargs == 0:
            setattr(namespace, self.dest, self.const)
        else:
            setattr(namespace, self.dest, values)


def build_parser():
    # allow_abbrev=False di semua tingkat: singkatan opsi
    # (--head untuk --head-sha) ditolak, bukan ditebak.
    ap = _GateArgumentParser(
        allow_abbrev=False,
        description="Gerbang review bertanda tangan HMAC-SHA256 "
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
        help="jalankan self-test (tidak boleh digabung sub-perintah)")
    sub = ap.add_subparsers(dest="command")

    def key_args(parser):
        add(parser, "--key-file", default=None,
                            help="berkas kunci HMAC utama (selain env "
                                 "REVIEW_GATE_HMAC_KEY_FILE / "
                                 "REVIEW_GATE_HMAC_KEY)")

    def bg_key_args(parser):
        add(parser, "--break-glass-key-file", default=None,
                            help="berkas kunci HMAC break-glass terpisah")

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
                       help="buat manifest break-glass bertanda tangan "
                            "untuk manifest SERVICE_UNAVAILABLE")
    key_args(p)
    bg_key_args(p)
    add(p, "--manifest", required=True)
    add(p, "--out", required=True)
    add(p, "--actor", required=True)
    add(p, "--reason", required=True)
    add(p, "--timestamp", default=None)

    p = sub.add_parser("verify", allow_abbrev=False, help="verifikasi manifest (fail-closed)")
    key_args(p)
    bg_key_args(p)
    add(p, "manifest")
    add(p, "--head-sha", required=True)
    add(p, "--base-sha", required=True)
    add(p, "--rubric-sha256", required=True,
                   help="sha256 rubrik yang diharapkan (wajib)")
    add(p, "--model-snapshot-id", required=True,
                   help="snapshot model yang diharapkan (wajib)")
    add(p, "--break-glass-manifest", default=None,
                   help="manifest break-glass bertanda tangan "
                        "(satu-satunya bentuk break-glass)")
    add(p, "--audit-out", default=None,
                   help="berkas audit persisten (wajib bila break-glass "
                        "meloloskan SERVICE_UNAVAILABLE)")
    add(p, "--max-age-seconds", default=None, type=int,
        help=f"umur manifest maksimum detik (default "
             f"{DEFAULT_MAX_AGE_SECONDS} = 7 hari; tidak ada mode "
             "tanpa batas)")
    return ap


def _argv_command(argv):
    """Sub-perintah pertama di argv (melewati --self-test), atau
    None. Dipakai saat parse gagal: kesalahan parse pada verify
    tetap wajib mencetak audit JSON."""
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
        # Kesalahan argparse (argumen hilang/tak dikenal/tipe salah/
        # singkatan/duplikat): exit 2 tanpa traceback. Untuk verify
        # audit JSON selalu tercetak ke stdout; --audit-out tidak
        # ditulis karena argumennya sendiri belum tervalidasi.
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
                manifest, f"argumen verify tidak sah: {message}"))
        else:
            _print_json({"ok": False, "exit_code": 2,
                         "error": f"argumen tidak sah: {message}"})
        return 2
    if args.self_test and args.command is not None:
        # --self-test tidak boleh menimpa/menyembunyikan perintah
        # sungguhan: kombinasi adalah pemakaian salah, exit 2
        # (dengan audit bila perintahnya verify).
        if args.command == "verify":
            _print_json(_verify_audit_shell(
                getattr(args, "manifest", None),
                "--self-test tidak boleh digabung sub-perintah"))
        else:
            _print_json({"ok": False, "exit_code": 2,
                         "error": "--self-test tidak boleh digabung "
                                  "sub-perintah"})
        return 2
    if args.self_test:
        # Di luar penangkap fail-closed: kegagalan self-test harus
        # keras (assert), bukan menyamar jadi error gerbang.
        return self_test()
    try:
        if args.command == "create":
            return cmd_create(args)
        if args.command == "create-break-glass":
            return cmd_create_break_glass(args)
        if args.command == "verify":
            return cmd_verify(args)
        _print_json({"ok": False, "exit_code": 2,
                     "error": "sub-perintah wajib: create / "
                              "create-break-glass / verify / --self-test"})
        return 2
    except GateError as exc:
        _print_json({"ok": False, "exit_code": exc.code, "error": exc.reason})
        return exc.code
    except (UnicodeEncodeError, UnicodeDecodeError, RecursionError,
            OverflowError, ValueError) as exc:
        _print_json({"ok": False, "exit_code": 2,
                     "error": f"masukan tidak sah: {type(exc).__name__}"})
        return 2
    except Exception as exc:  # fail-closed, tanpa traceback ke pemanggil
        _print_json({"ok": False, "exit_code": 1,
                     "error": f"kesalahan internal: {type(exc).__name__}: {exc}"})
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
                # rubric/model wajib: helper selalu memasangnya sekali;
                # vektor tidak-cocok memakai parameter, bukan argumen
                # duplikat (duplikat ditolak parser).
                return run(["verify", path, "--head-sha", head_sha,
                            "--base-sha", base_sha,
                            "--rubric-sha256", rubric_sha,
                            "--model-snapshot-id", model_id, *extra],
                           env=env)

            def craft(mutator, status="PASS", findings=None, canary=(3, 3, 0),
                      created_at=None, key=None):
                """Manifest bertanda tangan sah dengan isi tak konsisten
                (create menolak sebagian; verify wajib tetap menolak)."""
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

            # --- jalur bahagia ---
            code, ok_path, out = create(findings=blocker_done)
            check("create PASS -> 0", code == 0)
            check("kunci tidak bocor ke output create / manifest",
                  key_text not in out
                  and key_text not in Path(ok_path).read_text(encoding="utf-8"))
            code, out, _ = verify(ok_path)
            audit = audit_of(out)
            check("verify PASS sah -> 0", code == 0 and audit["ok"] is True
                  and audit["decision"] == "PASS"
                  and audit["break_glass"] is None)
            code, out, _ = verify(ok_path, ["--audit-out", str(d / "audit.json")])
            check("audit-out ditulis + sama dengan stdout",
                  code == 0 and json.loads((d / "audit.json").read_text(
                      encoding="utf-8")) == audit_of(out))
            # Format ulang / urutan kunci berubah: tanda tangan kanonis tetap sah.
            obj = json.loads(Path(ok_path).read_text(encoding="utf-8"))
            shuffled = fresh("shuffled.json")
            Path(shuffled).write_text(
                json.dumps(dict(reversed(list(obj.items()))), indent=4),
                encoding="utf-8")
            check("verify sesudah format ulang -> 0", verify(shuffled)[0] == 0)
            # Sha huruf besar dinormalisasi saat create.
            code, upper_path, _ = create(head_sha=head.upper())
            check("create head huruf besar -> verify 0",
                  code == 0 and verify(upper_path)[0] == 0)
            # Kunci dari berkas; env salah tidak dipakai bila berkas eksplisit.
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
            check("create --key-file mengalahkan env", code == 0)
            code, _, _ = run(["verify", out_kf, "--head-sha", head,
                              "--base-sha", base, "--rubric-sha256", rubric,
                              "--model-snapshot-id", model,
                              "--key-file", str(key_file)], env={})
            check("verify --key-file tanpa env -> 0", code == 0)
            code, _, _ = run(["verify", out_kf, "--head-sha", head,
                              "--base-sha", base, "--rubric-sha256", rubric,
                              "--model-snapshot-id", model],
                             env={"REVIEW_GATE_HMAC_KEY_FILE": str(key_file)})
            check("verify env berkas kunci -> 0", code == 0)

            # --- konfigurasi kunci ---
            check("create tanpa kunci -> 2", create(env={})[0] == 2)
            check("verify tanpa kunci -> 2", verify(ok_path, env={})[0] == 2)
            check("kunci terlalu pendek -> 2",
                  verify(ok_path, env={"REVIEW_GATE_HMAC_KEY": "pendek"})[0] == 2)
            check("berkas kunci hilang -> 2",
                  run(["verify", ok_path, "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model,
                       "--key-file", str(d / "tidak-ada")], env={})[0] == 2)
            check("verify kunci salah -> 1 (tanda tangan)",
                  verify(ok_path, env={"REVIEW_GATE_HMAC_KEY": other_key_text})[0] == 1)

            # --- hilang / rusak / tamper -> 1 ---
            check("manifest hilang -> 1", verify(str(d / "tidak-ada.json"))[0] == 1)
            broken = fresh("broken.json")
            Path(broken).write_text("{bukan json", encoding="utf-8")
            check("manifest JSON rusak -> 1", verify(broken)[0] == 1)
            not_utf8 = fresh("bin.json")
            Path(not_utf8).write_bytes(b"\xff\xfe{}")
            check("manifest bukan UTF-8 -> 1", verify(not_utf8)[0] == 1)
            tampered = json.loads(Path(ok_path).read_text(encoding="utf-8"))
            tampered["status"] = "BLOCKER"
            tamper_path = fresh("tamper.json")
            Path(tamper_path).write_text(json.dumps(tampered), encoding="utf-8")
            check("tamper status tanpa tanda tangan ulang -> 1",
                  verify(tamper_path)[0] == 1)
            code, blocker_path, _ = create(status="BLOCKER", findings=blocker_open)
            forged = json.loads(Path(blocker_path).read_text(encoding="utf-8"))
            forged["status"] = "PASS"
            forged["findings"][0]["resolved"] = True
            forged_path = fresh("forged.json")
            Path(forged_path).write_text(json.dumps(forged), encoding="utf-8")
            check("BLOCKER dipalsukan jadi PASS -> 1", verify(forged_path)[0] == 1)
            bad_sig = json.loads(Path(ok_path).read_text(encoding="utf-8"))
            bad_sig["signature"] = "0" * 64
            bad_sig_path = fresh("badsig.json")
            Path(bad_sig_path).write_text(json.dumps(bad_sig), encoding="utf-8")
            check("tanda tangan salah format sah -> 1", verify(bad_sig_path)[0] == 1)
            no_sig = {k: v for k, v in bad_sig.items() if k != "signature"}
            no_sig_path = fresh("nosig.json")
            Path(no_sig_path).write_text(json.dumps(no_sig), encoding="utf-8")
            check("tanda tangan hilang -> 1", verify(no_sig_path)[0] == 1)
            bad_sig["signature"] = "bukan-hex"
            Path(bad_sig_path).write_text(json.dumps(bad_sig), encoding="utf-8")
            check("tanda tangan salah format -> 1", verify(bad_sig_path)[0] == 1)

            # --- skema rusak -> 2 (sebelum cek tanda tangan) ---
            dup = fresh("dup.json")
            text = Path(ok_path).read_text(encoding="utf-8")
            Path(dup).write_text('{"status": "PASS", ' + text[1:], encoding="utf-8")
            check("kunci JSON duplikat tingkat atas -> 2", verify(dup)[0] == 2)
            dup_nested, _ = craft(lambda o: None)
            nested_text = Path(dup_nested).read_text(encoding="utf-8").replace(
                '"total": 3', '"total": 3, "total": 3')
            Path(dup_nested).write_text(nested_text, encoding="utf-8")
            check("kunci JSON duplikat bersarang (canary) -> 2",
                  verify(dup_nested)[0] == 2)
            for name, mutate in [
                ("tipe status int", lambda o: o.update(status=1)),
                ("tipe findings dict", lambda o: o.update(findings={})),
                ("tipe resolved string", lambda o: o.update(findings=[
                    {"id": "F", "severity": "minor", "resolved": "ya",
                     "summary": "x"}])),
                ("tipe canary.total bool", lambda o: o["canary"].update(total=True)),
                ("tipe canary.total float", lambda o: o["canary"].update(total=3.0)),
                ("tipe head_sha int", lambda o: o.update(head_sha=123)),
                ("sha head pendek", lambda o: o.update(head_sha="abc123")),
                ("sha head bukan hex", lambda o: o.update(head_sha="z" * 40)),
                ("sha rubric 40 hex", lambda o: o.update(rubric_sha256="c" * 40)),
                ("sha base kosong", lambda o: o.update(base_sha="")),
                ("status enum salah", lambda o: o.update(status="LOLOS")),
                ("severity enum salah", lambda o: o.update(findings=[
                    {"id": "F", "severity": "kritis", "resolved": False,
                     "summary": "x"}])),
                ("field tak dikenal", lambda o: o.update(extra="x")),
                ("field model hilang", lambda o: o.pop("model_snapshot_id")),
                ("model kosong", lambda o: o.update(model_snapshot_id="  ")),
                ("created_at tanpa zona", lambda o: o.update(
                    created_at="2026-01-01T00:00:00")),
                ("created_at rusak", lambda o: o.update(created_at="kemarin")),
                ("canary aritmetika salah", lambda o: o["canary"].update(passed=2)),
                ("canary negatif", lambda o: o["canary"].update(
                    total=2, passed=3, failed=-1)),
                ("id finding duplikat", lambda o: o.update(
                    findings=major_open + major_open)),
                ("schema salah", lambda o: o.update(schema="lain/1")),
            ]:
                path, _ = craft(mutate)
                check(f"skema: {name} -> 2", verify(path)[0] == 2)
            sig_int = json.loads(Path(ok_path).read_text(encoding="utf-8"))
            sig_int["signature"] = 123
            sig_int_path = fresh("sig-int.json")
            Path(sig_int_path).write_text(json.dumps(sig_int), encoding="utf-8")
            check("skema: tipe signature int -> 2", verify(sig_int_path)[0] == 2)
            top_list = fresh("list.json")
            Path(top_list).write_text("[]", encoding="utf-8")
            check("manifest tingkat atas list -> 2", verify(top_list)[0] == 2)
            nan_path = fresh("nan.json")
            Path(nan_path).write_text('{"x": NaN}', encoding="utf-8")
            check("konstanta NaN -> 2", verify(nan_path)[0] == 2)
            check("create sha salah -> 2", create(head_sha="xyz")[0] == 2)
            check("create rubric salah -> 2", create(rubric_sha="c" * 40)[0] == 2)
            check("create status di luar choices -> 2",
                  run(["create", "--out", fresh("x.json"), "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "LOLOS",
                       "--canary-total", "0", "--canary-passed", "0",
                       "--canary-failed", "0"])[0] == 2)
            check("verify tanpa --head-sha -> 2 (argparse)",
                  run(["verify", ok_path, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model])[0] == 2)
            check("verify tanpa --rubric-sha256 -> 2 (wajib)",
                  run(["verify", ok_path, "--head-sha", head,
                       "--base-sha", base,
                       "--model-snapshot-id", model])[0] == 2)
            check("verify tanpa --model-snapshot-id -> 2 (wajib)",
                  run(["verify", ok_path, "--head-sha", head,
                       "--base-sha", base,
                       "--rubric-sha256", rubric])[0] == 2)
            check("verify tanpa rubric+model -> 2 (wajib)",
                  run(["verify", ok_path, "--head-sha", head,
                       "--base-sha", base])[0] == 2)
            check("verify --head-sha format salah -> 2",
                  verify(ok_path, head_sha="pendek")[0] == 2)
            dup_findings = fresh("findings-dup.json")
            Path(dup_findings).write_text(
                '[{"id": "F", "id": "G", "severity": "minor", '
                '"resolved": true, "summary": "x"}]', encoding="utf-8")
            check("create findings kunci duplikat -> 2",
                  run(["create", "--out", fresh("x.json"), "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--findings-file", dup_findings, "--canary-total", "1",
                       "--canary-passed", "1", "--canary-failed", "0"])[0] == 2)

            # --- basi / ikatan ---
            check("head basi -> 1", verify(ok_path, head_sha="d" * 40)[0] == 1)
            check("base basi -> 1", verify(ok_path, base_sha="d" * 40)[0] == 1)
            check("rubric tidak cocok -> 1",
                  verify(ok_path, rubric_sha="d" * 64)[0] == 1)
            check("model tidak cocok -> 1",
                  verify(ok_path, model_id="model-lain")[0] == 1)
            old = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
            code, old_path, _ = create(created_at=old)
            check("manifest 2 hari tanpa max-age eksplisit -> 0 "
                  "(default 7 hari)",
                  code == 0 and verify(old_path)[0] == 0)
            check("manifest lama + max-age -> 1",
                  verify(old_path, ["--max-age-seconds", "3600"])[0] == 1)
            check("manifest segar + max-age -> 0",
                  verify(ok_path, ["--max-age-seconds", "3600"])[0] == 0)
            future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
            future_path, _ = craft(lambda o: None, created_at=future)
            check("manifest masa depan -> 1", verify(future_path)[0] == 1)

            # --- status / findings / canary ---
            check("status BLOCKER -> 1", verify(blocker_path)[0] == 1)
            code, p, _ = create(findings=blocker_open)
            check("PASS + blocker belum selesai -> 1",
                  code == 0 and verify(p)[0] == 1)
            code, p, _ = create(findings=major_open)
            check("PASS + major belum selesai -> 0 (kebijakan lokal)",
                  code == 0 and verify(p)[0] == 0)
            code, p, _ = create(canary=(3, 2, 1))
            check("PASS + canary gagal -> 1", code == 0 and verify(p)[0] == 1)
            code, p, _ = create(canary=(0, 0, 0))
            check("PASS + canary total 0 -> 1", code == 0 and verify(p)[0] == 1)

            # --- SERVICE_UNAVAILABLE: bentuk argumen DIHAPUS ---
            code, su_path, _ = create(status="SERVICE_UNAVAILABLE",
                                      canary=(0, 0, 0))
            check("create SERVICE_UNAVAILABLE -> 0", code == 0)
            code, out, _ = verify(su_path)
            check("SU tanpa break-glass -> 1",
                  code == 1 and audit_of(out)["break_glass"] is None)
            bg_args = ["--break-glass-actor", "maintainer-uji",
                       "--break-glass-reason", "layanan reviewer down"]
            check("SU + break-glass argumen actor/reason -> 2 (dihapus)",
                  verify(su_path, bg_args)[0] == 2)
            check("SU + break-glass actor saja -> 2 (dihapus)",
                  verify(su_path, ["--break-glass-actor", "x"])[0] == 2)
            check("SU + break-glass reason saja -> 2 (dihapus)",
                  verify(su_path, ["--break-glass-reason", "x"])[0] == 2)
            check("BLOCKER + break-glass argumen -> 2 (dihapus)",
                  verify(blocker_path, bg_args)[0] == 2)
            check("PASS + break-glass argumen -> 2 (dihapus)",
                  verify(ok_path, bg_args)[0] == 2)
            su_tamper = json.loads(Path(su_path).read_text(encoding="utf-8"))
            su_tamper["model_snapshot_id"] = "model-lain"
            su_tamper_path = fresh("su-tamper.json")
            Path(su_tamper_path).write_text(json.dumps(su_tamper),
                                            encoding="utf-8")
            code, su_blocker_path, _ = create(status="SERVICE_UNAVAILABLE",
                                              findings=blocker_open,
                                              canary=(0, 0, 0))

            # --- break-glass manifest bertanda tangan ---
            bg_path = fresh("break-glass.json")
            code, out, _ = run(["create-break-glass", "--manifest", su_path,
                                "--out", bg_path, "--actor", "maintainer-uji",
                                "--reason", "layanan reviewer down"])
            check("create-break-glass -> 0", code == 0)
            code, out, _ = verify(su_path, ["--break-glass-manifest", bg_path])
            audit = audit_of(out)
            check("SU + break-glass manifest tanpa --audit-out -> 1",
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
            check("SU + break-glass + audit-out tak tertulis -> 1",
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
            check("SU + blocker terbuka + break-glass manifest -> 1",
                  code == 0 and verify(
                      su_blocker_path,
                      ["--break-glass-manifest", bg_su_blocker,
                       "--audit-out", fresh("audit.json")])[0] == 1)
            # Break-glass sah terikat manifest PASS (manual; create
            # menolak PASS): tidak terpakai, audit-out tidak wajib.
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
            check("PASS sah + break-glass tak perlu -> 0, used=False, "
                  "audit-out tidak wajib",
                  code == 0 and audit_of(out)["break_glass"]["used"] is False)
            check("create-break-glass untuk PASS -> 2",
                  run(["create-break-glass", "--manifest", ok_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y"])[0] == 2)
            check("create-break-glass untuk BLOCKER -> 2",
                  run(["create-break-glass", "--manifest", blocker_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y"])[0] == 2)
            check("create-break-glass manifest tamper -> 1",
                  run(["create-break-glass", "--manifest", su_tamper_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y"])[0] == 1)
            check("break-glass manifest hilang -> 1",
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
            # Break-glass sah untuk manifest SU lain tidak bisa dipakai ulang.
            code, su2_path, _ = create(status="SERVICE_UNAVAILABLE",
                                       canary=(0, 0, 0),
                                       model_id="model-snapshot-uji-2")
            check("break-glass manifest SU lain (digest beda) -> 1",
                  code == 0 and verify(
                      su2_path, ["--break-glass-manifest", bg_path,
                                 "--audit-out", fresh("audit.json")],
                      model_id="model-snapshot-uji-2")[0] == 1)
            # Break-glass terikat head lain (ditandatangani manual).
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
            check("break-glass manifest head basi -> 1",
                  verify(su_path,
                         ["--break-glass-manifest", bg_wrong_path])[0] == 1)
            # Break-glass untuk BLOCKER (manual) tetap tidak meloloskan.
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
            check("break-glass manifest kunci duplikat -> 2",
                  verify(su_path, ["--break-glass-manifest", bg_dup])[0] == 2)
            bg_bad_type = {k: v for k, v in bg_obj.items() if k != "signature"}
            bg_bad_type["actor"] = 123
            bg_bad_type = sign(bg_bad_type, key_text.encode())
            bg_bad_type_path = fresh("bg-type.json")
            Path(bg_bad_type_path).write_text(json.dumps(bg_bad_type),
                                              encoding="utf-8")
            check("break-glass manifest tipe salah -> 2",
                  verify(su_path,
                         ["--break-glass-manifest", bg_bad_type_path])[0] == 2)
            # Kunci break-glass terpisah.
            bg_sep_path = fresh("bg-sep.json")
            env_sep = {"REVIEW_GATE_HMAC_KEY": key_text,
                       "REVIEW_GATE_BREAK_GLASS_HMAC_KEY": bg_key_text}
            code, _, _ = run(["create-break-glass", "--manifest", su_path,
                              "--out", bg_sep_path, "--actor", "maintainer-uji",
                              "--reason", "down"], env=env_sep)
            check("create-break-glass kunci terpisah -> 0", code == 0)
            check("verify break-glass kunci terpisah + audit-out -> 0",
                  verify(su_path, ["--break-glass-manifest", bg_sep_path,
                                   "--audit-out", fresh("audit.json")],
                         env=env_sep)[0] == 0)
            check("verify break-glass kunci terpisah tanpa audit-out -> 1",
                  verify(su_path, ["--break-glass-manifest", bg_sep_path],
                         env=env_sep)[0] == 1)
            check("verify break-glass kunci terpisah tanpa kunci itu -> 1",
                  verify(su_path,
                         ["--break-glass-manifest", bg_sep_path])[0] == 1)
            # Audit gagal tetap JSON ter-parse + audit-out pada kegagalan.
            code, out, _ = verify(blocker_path,
                                  ["--audit-out", str(d / "audit-gagal.json")])
            check("audit kegagalan ter-parse + tertulis",
                  code == 1 and audit_of(out)["ok"] is False
                  and json.loads((d / "audit-gagal.json").read_text(
                      encoding="utf-8"))["exit_code"] == 1)
            check("tanpa sub-perintah -> 2", run([])[0] == 2)
            head64, base64 = "e" * 64, "f" * 64
            code, p64, _ = create(head_sha=head64, base_sha=base64)
            check("head/base 64 hex (repo sha256) -> verify 0",
                  code == 0 and verify(p64, head_sha=head64,
                                       base_sha=base64)[0] == 0)
            check("audit-out tidak bisa ditulis -> 1 fail-closed",
                  verify(ok_path, ["--audit-out",
                                   str(d / "tidak-ada" / "audit.json")])[0] == 1)
            code, _, _ = run(["create", "--out", ok_path, "--head-sha", head,
                              "--base-sha", base, "--rubric-sha256", rubric,
                              "--model-snapshot-id", model, "--status", "PASS",
                              "--canary-total", "1", "--canary-passed", "1",
                              "--canary-failed", "0"])
            check("create menimpa manifest lama secara atomik -> verify 0",
                  code == 0 and verify(ok_path)[0] == 0)
            # --- ronde 2: pemecah EGM ---
            # --self-test tidak menimpa sub-perintah.
            code, out, _ = run(["--self-test", "verify", ok_path,
                                "--head-sha", head, "--base-sha", base,
                                "--rubric-sha256", rubric,
                                "--model-snapshot-id", model])
            check("--self-test + verify -> 2, bukan self-test",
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

            # Surrogate lone: exit 2 + audit tetap tercetak ter-parse.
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
            check("kunci JSON surrogate lone -> 2 + audit",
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

            # Nesting 50k: exit 2 + audit, tanpa RecursionError bocor.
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
            # Kurung di dalam string bukan nesting.
            code, bracket_path, _ = create(findings=[
                {"id": "F-9", "severity": "minor", "resolved": True,
                 "summary": "[" * 500 + "{" * 500}])
            check("kurung dalam string summary -> create+verify 0",
                  code == 0 and verify(bracket_path)[0] == 0)

            # Integer raksasa: JSON, CLI, max-age.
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
            check("integer raksasa field tak dikenal -> 2",
                  verify(giant_unknown)[0] == 2)
            check("canary total di atas batas (bertanda tangan) -> 2",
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
            check("verify --max-age-seconds raksasa -> 2 + audit",
                  verify(ok_path, ["--max-age-seconds", "9" * 100])[0] == 2)
            check("verify --max-age-seconds 5000 digit -> 2",
                  verify(ok_path, ["--max-age-seconds", "9" * 5_000])[0] == 2)
            float_path = fresh("float-giant.json")
            Path(float_path).write_text('{"x": 1e9999}', encoding="utf-8")
            check("float 1e9999 (tak hingga) -> 2", verify(float_path)[0] == 2)

            # Env kunci bukan UTF-8: exit 2 + audit (bukan 1 tanpa audit).
            bad_env_key = os.fsdecode(b"\xff" * 32)
            code, out, _ = verify(
                ok_path, env={"REVIEW_GATE_HMAC_KEY": bad_env_key})
            check("env kunci non-UTF8 -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = verify(
                su_path, ["--break-glass-manifest", bg_path,
                          "--audit-out", fresh("audit.json")],
                env={"REVIEW_GATE_HMAC_KEY": key_text,
                     "REVIEW_GATE_BREAK_GLASS_HMAC_KEY": bad_env_key})
            check("env kunci break-glass non-UTF8 -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("env kunci melebihi cap -> 2",
                  verify(ok_path, env={
                      "REVIEW_GATE_HMAC_KEY": "k" * (MAX_KEY_BYTES + 1)})[0] == 2)

            # Cap ukuran: stat/streaming, semua masukan berkas.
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
            check("berkas kunci > cap -> 2 + audit",
                  verify(ok_path, ["--key-file", str(big_key)],
                         env={})[0] == 2)
            check("create-break-glass manifest > cap -> 2",
                  run(["create-break-glass", "--manifest", big_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y"])[0] == 2)
            # Path sistem/spesial ditolak leksikal tanpa disentuh:
            # vektor memakai string path saja, tidak membuka/probe
            # berkas device apa pun.
            check("manifest path sistem -> 2 + audit (leksikal)",
                  verify("/dev/" + "tidak-dibuka")[0] == 2)
            check("berkas kunci path sistem -> 2 (leksikal)",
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
                check(f"break-glass bertanda tangan timestamp {label} -> 1",
                      verify(su_path,
                             ["--break-glass-manifest", crafted_bg_path,
                              "--audit-out", fresh("audit.json")])[0] == 1)

            # Audit-out gagal: kode yang sudah ada tidak berubah.
            code, out, _ = verify(dup, ["--audit-out",
                                        str(d / "tidak-ada" / "audit.json")])
            check("skema 2 + audit-out gagal -> tetap 2",
                  code == 2 and audit_of(out)["exit_code"] == 2
                  and len(audit_of(out)["reasons"]) == 2)
            code, out, _ = verify(blocker_path,
                                  ["--audit-out",
                                   str(d / "tidak-ada" / "audit.json")])
            check("BLOCKER 1 + audit-out gagal -> tetap 1",
                  code == 1 and audit_of(out)["exit_code"] == 1)
            # Audit-out tidak menimpa manifest / break-glass / kunci.
            before = Path(ok_path).read_bytes()
            code, out, _ = verify(ok_path, ["--audit-out", ok_path])
            check("audit-out == manifest -> 2 + manifest utuh",
                  code == 2 and Path(ok_path).read_bytes() == before
                  and audit_of(out)["exit_code"] == 2)
            before_bg = Path(bg_path).read_bytes()
            check("audit-out == manifest break-glass -> 2 + utuh",
                  verify(su_path, ["--break-glass-manifest", bg_path,
                                   "--audit-out", bg_path])[0] == 2
                  and Path(bg_path).read_bytes() == before_bg)
            link_path = d / "audit-link.json"
            try:
                os.symlink(ok_path, link_path)
            except OSError:
                link_path = None
            if link_path is not None:
                check("audit-out symlink ke manifest -> 2 + utuh",
                      verify(ok_path,
                             ["--audit-out", str(link_path)])[0] == 2
                      and Path(ok_path).read_bytes() == before)
            check("audit-out == berkas kunci -> 2 + kunci utuh",
                  verify(ok_path, ["--key-file", str(key_file),
                                   "--audit-out", str(key_file)],
                         env={})[0] == 2
                  and key_file.read_text(encoding="utf-8") == key_text + "\n")
            su_before = Path(su_path).read_bytes()
            check("create-break-glass --out == manifest -> 2 + utuh",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", su_path, "--actor", "x",
                       "--reason", "y"])[0] == 2
                  and Path(su_path).read_bytes() == su_before)
            # Path NUL / batas cap / unicode sah / kunci biner berkas.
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
            check("manifest tepat cap -> verify 0", verify(exact_path)[0] == 0)
            code, uni_path, _ = create(
                model_id="model-üñïçødé-✓",
                findings=[{"id": "F-ü", "severity": "minor",
                           "resolved": True, "summary": "ringkasan ✓ é"}])
            check("unicode sah model/findings -> create+verify 0",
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
            check("kunci biner non-UTF8 dari berkas -> create+verify 0",
                  code == 0 and verify(bin_out, ["--key-file", str(bin_key)],
                                       env={})[0] == 0)
            hard_path = d / "audit-hardlink.json"
            try:
                os.link(ok_path, hard_path)
            except OSError:
                hard_path = None
            if hard_path is not None:
                check("audit-out hardlink ke manifest -> 2 + utuh",
                      verify(ok_path,
                             ["--audit-out", str(hard_path)])[0] == 2
                      and Path(ok_path).read_bytes() == before)
            huge_key_field = fresh("huge-field.json")
            huge_obj = json.loads(Path(ok_path).read_text(encoding="utf-8"))
            huge_obj["x" * 100_000] = 1
            Path(huge_key_field).write_text(json.dumps(huge_obj),
                                            encoding="utf-8")
            code, out, _ = verify(huge_key_field)
            check("field tak dikenal raksasa -> 2, alasan terpotong",
                  code == 2 and len(out) < 2_000)
            many_blockers = [{"id": f"F-{i}", "severity": "blocker",
                              "resolved": False, "summary": "x"}
                             for i in range(100)]
            code, out, _ = verify(craft(
                lambda o: o.update(findings=many_blockers))[0])
            check("100 blocker -> 1, alasan terpotong",
                  code == 1 and len(out) < 2_000
                  and "+80 lagi" in audit_of(out)["reasons"][0])

            # --- ronde 3: keluaran tidak menimpa arbitrer/spesial ---
            arbitrary = fresh("arbitrary.txt")
            Path(arbitrary).write_text("isi penting\n", encoding="utf-8")
            code, out, _ = verify(ok_path, ["--audit-out", arbitrary])
            check("audit-out berkas arbitrer -> 2 + utuh + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2
                  and Path(arbitrary).read_text(encoding="utf-8")
                  == "isi penting\n")
            wrong_schema = fresh("wrong-schema.json")
            Path(wrong_schema).write_text('{"schema": "lain/1"}',
                                          encoding="utf-8")
            check("audit-out JSON skema lain -> 2 + utuh",
                  verify(ok_path, ["--audit-out", wrong_schema])[0] == 2
                  and Path(wrong_schema).read_text(encoding="utf-8")
                  == '{"schema": "lain/1"}')
            manifest_copy = fresh("manifest-copy.json")
            Path(manifest_copy).write_bytes(Path(ok_path).read_bytes())
            check("audit-out salinan manifest -> 2 + utuh",
                  verify(ok_path, ["--audit-out", manifest_copy])[0] == 2
                  and Path(manifest_copy).read_bytes()
                  == Path(ok_path).read_bytes())
            rerun_audit = fresh("rerun-audit.json")
            check("audit-out audit lama sejenis boleh ditimpa -> 0",
                  verify(ok_path, ["--audit-out", rerun_audit])[0] == 0
                  and verify(ok_path, ["--audit-out", rerun_audit])[0] == 0)
            empty_out = fresh("empty-audit.json")
            Path(empty_out).write_bytes(b"")
            check("audit-out berkas kosong -> 0",
                  verify(ok_path, ["--audit-out", empty_out])[0] == 0)
            check("audit-out direktori -> 2 + audit",
                  verify(ok_path, ["--audit-out", str(d)])[0] == 2)
            fifo_out = str(d / "audit-fifo")
            os.mkfifo(fifo_out)
            code, out, _ = verify(ok_path, ["--audit-out", fifo_out])
            check("audit-out FIFO -> 2 + FIFO utuh",
                  code == 2 and audit_of(out)["exit_code"] == 2
                  and stat_mod.S_ISFIFO(os.lstat(fifo_out).st_mode))
            link_arbitrary = d / "audit-link-arbitrary.json"
            os.symlink(arbitrary, link_arbitrary)
            check("audit-out symlink ke berkas arbitrer -> 2 + utuh",
                  verify(ok_path,
                         ["--audit-out", str(link_arbitrary)])[0] == 2
                  and Path(arbitrary).read_text(encoding="utf-8")
                  == "isi penting\n"
                  and os.path.islink(link_arbitrary))
            link_audit = d / "audit-link-audit.json"
            os.symlink(rerun_audit, link_audit)
            check("audit-out symlink ke audit lama -> 2",
                  verify(ok_path, ["--audit-out", str(link_audit)])[0] == 2)
            script_bytes = Path(__file__).read_bytes()
            check("audit-out skrip sendiri -> 2 + utuh",
                  verify(ok_path,
                         ["--audit-out", str(Path(__file__).resolve())])[0]
                  == 2 and Path(__file__).read_bytes() == script_bytes)
            exec_file = fresh("tool.sh")
            Path(exec_file).write_text("#!/bin/sh\necho hi\n",
                                       encoding="utf-8")
            os.chmod(exec_file, 0o755)
            check("audit-out berkas executable -> 2 + utuh",
                  verify(ok_path, ["--audit-out", exec_file])[0] == 2
                  and Path(exec_file).read_text(encoding="utf-8")
                  == "#!/bin/sh\necho hi\n")
            check("create --out berkas arbitrer -> 2 + utuh",
                  run(["create", "--out", arbitrary, "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2
                  and Path(arbitrary).read_text(encoding="utf-8")
                  == "isi penting\n")
            bg_copy = fresh("bg-copy.json")
            Path(bg_copy).write_bytes(Path(bg_path).read_bytes())
            check("create --out salinan break-glass -> 2 + utuh",
                  run(["create", "--out", bg_copy, "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2
                  and Path(bg_copy).read_bytes()
                  == Path(bg_path).read_bytes())
            check("create-break-glass --out arbitrer -> 2 + utuh",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", arbitrary, "--actor", "x",
                       "--reason", "y"])[0] == 2
                  and Path(arbitrary).read_text(encoding="utf-8")
                  == "isi penting\n")
            check("create-break-glass --out break-glass lama -> 0",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", bg_copy, "--actor", "maintainer-uji",
                       "--reason", "down lagi"])[0] == 0)
            check("create --out FIFO -> 2 + FIFO utuh",
                  run(["create", "--out", fifo_out, "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2
                  and stat_mod.S_ISFIFO(os.lstat(fifo_out).st_mode))
            code, out, _ = verify(
                ok_path, ["--audit-out", "/sys/" + "tidak-dibuka"])
            check("audit-out path sistem -> 2 + audit (leksikal)",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            git_dir = d / ".git"
            git_dir.mkdir()
            check("audit-out di dalam .git -> 2 + tidak dibuat",
                  verify(ok_path,
                         ["--audit-out", str(git_dir / "audit.json")])[0]
                  == 2 and not (git_dir / "audit.json").exists())

            # --- ronde 3: kesalahan argparse verify tetap audit ---
            code, out, err = run(["verify", ok_path, "--head-sha", head,
                                  "--base-sha", base,
                                  "--model-snapshot-id", model])
            audit = audit_of(out)
            check("verify argumen wajib hilang -> 2 + audit, stderr kosong",
                  code == 2 and audit["schema"] == SCHEMA_AUDIT
                  and audit["decision"] == "BLOCKED"
                  and audit["exit_code"] == 2 and err == "")
            code, out, _ = verify(ok_path, ["--tidak-dikenal", "x"])
            check("verify argumen tak dikenal -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = verify(ok_path, ["--max-age-seconds", "abc"])
            check("verify --max-age-seconds bukan int -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = run(["verify", ok_path, "--head", head,
                                "--base-sha", base,
                                "--rubric-sha256", rubric,
                                "--model-snapshot-id", model])
            check("verify singkatan --head -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = verify(ok_path, ["--audit", fresh("a.json")])
            check("verify singkatan --audit -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = run(["create", "--out", fresh("x.json"),
                                "--hea", head, "--base-sha", base,
                                "--rubric-sha256", rubric,
                                "--model-snapshot-id", model,
                                "--status", "PASS", "--canary-total", "1",
                                "--canary-passed", "1",
                                "--canary-failed", "0"])
            check("create singkatan --hea -> 2 + JSON error",
                  code == 2 and json.loads(out)["ok"] is False)
            code, out, _ = verify(ok_path, ["--head-sha", "d" * 40])
            check("verify --head-sha duplikat -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2
                  and "duplikat" in audit_of(out)["reasons"][0])
            dup_audit = fresh("dup-audit.json")
            code, out, _ = verify(ok_path, ["--audit-out", dup_audit,
                                            "--audit-out", dup_audit])
            check("verify --audit-out duplikat -> 2 + audit, berkas "
                  "tidak dibuat",
                  code == 2 and audit_of(out)["exit_code"] == 2
                  and not Path(dup_audit).exists())
            check("create --status duplikat -> 2",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--status", "BLOCKER", "--canary-total", "1",
                       "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            check("--self-test duplikat -> 2",
                  run(["--self-test", "--self-test"])[0] == 2)
            code, out, _ = run(["verify", ok_path, ok_path,
                                "--head-sha", head, "--base-sha", base,
                                "--rubric-sha256", rubric,
                                "--model-snapshot-id", model])
            check("verify positional ekstra -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = run(["verfy", ok_path])
            check("sub-perintah tak dikenal -> 2 + JSON error",
                  code == 2 and json.loads(out)["exit_code"] == 2)
            code, out, _ = run([])
            check("tanpa sub-perintah -> 2 + JSON error",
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

            # --- ronde 3: konfigurasi kosong tidak fallback ---
            bg_audit3 = ["--break-glass-manifest", bg_path,
                         "--audit-out", fresh("audit.json")]
            code, out, _ = verify(
                su_path, bg_audit3,
                env={"REVIEW_GATE_HMAC_KEY": key_text,
                     "REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE": ""})
            check("env berkas kunci break-glass kosong -> 2 + audit "
                  "(tanpa downgrade ke kunci utama)",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("env kunci break-glass kosong -> 2 (tanpa downgrade)",
                  verify(su_path, bg_audit3,
                         env={"REVIEW_GATE_HMAC_KEY": key_text,
                              "REVIEW_GATE_BREAK_GLASS_HMAC_KEY": ""})[0]
                  == 2)
            check("env berkas kunci BG kosong + env nilai BG sah -> 2",
                  verify(su_path, bg_audit3,
                         env={"REVIEW_GATE_HMAC_KEY": key_text,
                              "REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE": "",
                              "REVIEW_GATE_BREAK_GLASS_HMAC_KEY":
                              bg_key_text})[0] == 2)
            check("--break-glass-key-file kosong -> 2",
                  verify(su_path, ["--break-glass-key-file", ""]
                         + bg_audit3)[0] == 2)
            code, out, _ = verify(ok_path, ["--key-file", ""])
            check("--key-file kosong + env sah -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("env berkas kunci utama kosong + env nilai sah -> 2",
                  verify(ok_path, env={
                      "REVIEW_GATE_HMAC_KEY_FILE": "",
                      "REVIEW_GATE_HMAC_KEY": key_text})[0] == 2)
            check("env kunci utama kosong -> 2",
                  verify(ok_path,
                         env={"REVIEW_GATE_HMAC_KEY": ""})[0] == 2)
            check("create --findings-file kosong -> 2 (tanpa fallback "
                  "findings kosong)",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--findings-file", "", "--canary-total", "1",
                       "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            check("create --findings-json kosong -> 2",
                  run(["create", "--out", fresh("x.json"),
                       "--head-sha", head, "--base-sha", base,
                       "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--findings-json", "", "--canary-total", "1",
                       "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            code, out, _ = verify(su_path,
                                  ["--break-glass-manifest", ""])
            check("verify --break-glass-manifest kosong -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = verify(ok_path, ["--audit-out", ""])
            check("verify --audit-out kosong -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("create --out kosong -> 2",
                  run(["create", "--out", "", "--head-sha", head,
                       "--base-sha", base, "--rubric-sha256", rubric,
                       "--model-snapshot-id", model, "--status", "PASS",
                       "--canary-total", "1", "--canary-passed", "1",
                       "--canary-failed", "0"])[0] == 2)
            check("create-break-glass --manifest kosong -> 2",
                  run(["create-break-glass", "--manifest", "",
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y"])[0] == 2)
            check("create-break-glass --out kosong -> 2",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", "", "--actor", "x",
                       "--reason", "y"])[0] == 2)
            check("create --created-at kosong -> 2",
                  create(created_at="")[0] == 2)
            check("create-break-glass --timestamp kosong -> 2",
                  run(["create-break-glass", "--manifest", su_path,
                       "--out", fresh("bg.json"), "--actor", "x",
                       "--reason", "y", "--timestamp", ""])[0] == 2)
            code, out, _ = verify("")
            check("verify manifest kosong -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)

            # --- ronde 3: FIFO/spesial pada semua bacaan ---
            fifo_in = str(d / "input-fifo")
            os.mkfifo(fifo_in)
            code, out, _ = verify(fifo_in)
            check("manifest FIFO -> 2 + audit (tanpa hang)",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            code, out, _ = verify(ok_path, ["--key-file", fifo_in],
                                  env={})
            check("berkas kunci FIFO -> 2 + audit (tanpa hang)",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("create findings-file FIFO -> 2 (tanpa hang)",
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
            check("manifest direktori -> 2 + audit",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("berkas kunci direktori -> 2",
                  verify(ok_path, ["--key-file", str(d)], env={})[0] == 2)
            fifo_link = d / "manifest-fifo-link.json"
            os.symlink(fifo_in, fifo_link)
            check("manifest symlink ke FIFO -> 2 + audit",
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

            # --- ronde 3: replay / umur default ---
            replay_path, _ = craft(
                lambda o: None, created_at="1970-01-01T00:00:00+00:00")
            code, out, _ = verify(replay_path)
            check("manifest replay 1970 tanpa max-age -> 1 "
                  "(default 7 hari)",
                  code == 1
                  and audit_of(out)["max_age_seconds"]
                  == DEFAULT_MAX_AGE_SECONDS)
            eight_days = (datetime.now(timezone.utc)
                          - timedelta(days=8)).isoformat()
            code, eight_path, _ = create(created_at=eight_days)
            check("manifest 8 hari tanpa max-age eksplisit -> 1",
                  code == 0 and verify(eight_path)[0] == 1)
            check("manifest 8 hari + max-age eksplisit 30 hari -> 0",
                  verify(eight_path,
                         ["--max-age-seconds", str(30 * 24 * 3600)])[0]
                  == 0)
            code, out, _ = verify(ok_path, ["--max-age-seconds", "0"])
            check("--max-age-seconds 0 -> 2 + audit (tanpa mode "
                  "tanpa batas)",
                  code == 2 and audit_of(out)["exit_code"] == 2)
            check("--max-age-seconds negatif -> 2",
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
            check("SU 8 hari + break-glass segar + audit -> 1 "
                  "(replay ditolak umur default)",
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
    check("tidak ada traceback di semua output vektor",
          all("Traceback" not in text for text in outputs))
    print(f"self-test: OK (review_gate: {len(checks)} pemeriksaan — "
          f"create/verify HMAC, tamper/basi/BLOCKER, break-glass, "
          f"skema exit 2)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
