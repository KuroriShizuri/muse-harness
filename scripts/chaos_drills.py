#!/usr/bin/env python3
"""Drill kekacauan gerbang merge lokal (chaos drills), deterministik.

Suite drill tanpa jaringan yang membuktikan gerbang merge gagal
dengan aman (fail-closed) saat dunia di sekitarnya rusak:

  1. Upstream 503/429: retry terbatas — maksimal 3 percobaan total
     per panggilan DAN anggaran waktu total; sesudah habis, hasil
     adalah manifest ``DEGRADED_OUTAGE`` bertanda tangan HMAC,
     bukan PASS dan bukan hang. Cap badai retry bersama membatasi
     total percobaan upstream lintas pemanggil.
  2. Manifest rusak / tanda tangan HMAC tidak sah: keputusan
     gerbang selalu BLOCK, tidak pernah PASS.
  3. Balapan head_sha basi: manifest sah untuk head lama ditolak
     bila head yang diharapkan sudah bergerak.
  4. Worker timeout / terbunuh sinyal: status
     ``REVIEW_RUNNER_ABORTED`` dalam waktu terbatas, bukan hang
     (reap ber-deadline + tutup pipe; cucu yang lepas grup dan
     memegang pipe tidak menahan reap). Keluaran worker wajib
     manifest bertanda tangan yang di-parse ketat; PASS hanya
     bila lolos ``evaluate_gate`` penuh — JSON polos
     ``{"status": "PASS"}`` adalah BLOCKER.

Tanda tangan memakai pola ``review_gate`` (HMAC-SHA256 atas JSON
kanonis tanpa field ``signature``) bila modul itu bisa diimpor;
bila tidak, implementasi mandiri yang identik dipakai. Manifest
drill BUKAN manifest review produksi: statusnya hanya
PASS/BLOCKER/DEGRADED_OUTAGE/REVIEW_RUNNER_ABORTED dan kunci drill
bawaan hanya untuk drill lokal — gerbang produksi tetap
``review_gate.py verify``.

Pemakaian:
  python3 chaos_drills.py run [--out laporan.json]
  python3 chaos_drills.py --self-test

Kode keluar: 0 semua drill lolos; 1 ada drill gagal; 2 pemakaian
salah. Laporan drill adalah JSON (stdout, dan berkas bila --out).
"""
import argparse
import hashlib
import hmac
import json
import math
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:  # pola HMAC yang sama dengan gerbang review produksi
    import review_gate as _rg
    _sign = _rg.sign
    _signature_ok = _rg.signature_ok
    _canonical = _rg.canonical_bytes
    HMAC_SOURCE = "review_gate"
except Exception:  # pragma: no cover - jalur mandiri
    HMAC_SOURCE = "mandiri"

    def _canonical(obj, include_signature=False):
        payload = obj if include_signature else {
            k: v for k, v in obj.items() if k != "signature"}
        return json.dumps(payload, sort_keys=True,
                          separators=(",", ":"),
                          ensure_ascii=False).encode("utf-8")

    def _sign(obj_without_signature, key):
        sig = hmac.new(key, _canonical(obj_without_signature),
                       hashlib.sha256).hexdigest()
        signed = dict(obj_without_signature)
        signed["signature"] = sig
        return signed

    def _signature_ok(obj, key):
        expected = hmac.new(key, _canonical(obj),
                            hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, obj["signature"].lower())

SCHEMA = "chaos-drill-manifest/1"
REPORT_SCHEMA = "chaos-drill-report/1"
STATUSES = ("PASS", "BLOCKER", "DEGRADED_OUTAGE",
            "REVIEW_RUNNER_ABORTED")
RETRYABLE = (429, 503)
MAX_ATTEMPTS = 3
MIN_KEY_BYTES = 16
MAX_MANIFEST_BYTES = 65_536
DEFAULT_MAX_AGE_SECONDS = 3600
MAX_AGE_CAP_SECONDS = 10 * 365 * 24 * 3600
MAX_FUTURE_SKEW_SECONDS = 300
# Reap sesudah kill wajib ber-deadline: anak yang lepas dari grup
# proses (setsid) bisa tetap memegang pipe stdout/stderr, jadi
# communicate() tanpa batas menunggu EOF dari cucu yang tidak
# ikut terbunuh = hang. wait() + tutup pipe tidak menunggu EOF.
REAP_TIMEOUT_SECONDS = 1.0
# Cap keras konfigurasi pemanggil: timeout worker di atas 1 jam
# bukan drill lagi (hang praktis), dan cap badai di atas 10.000
# percobaan bukan pembatas badai lagi. Keduanya ditolak kelas
# masukan, bukan diam-diam dipotong.
MAX_TIMEOUT_SECONDS = 3600
MAX_STORM_CAP_ATTEMPTS = 10_000
MAX_CREATED_AT = 253_402_300_799  # 9999-12-31; int raksasa ditolak
_FIELDS = {"schema", "signature_alg", "status", "head_sha",
           "attempts", "upstream_status", "created_at",
           "manifest_id", "signature"}
# Kunci drill lokal saja: manifest drill tidak pernah gerbang
# produksi, jadi kunci yang diketahui publik di sini tidak memberi
# PASS produksi apa pun. evaluate_gate tetap mewajibkan kunci
# eksplisit dari pemanggil.
DRILL_KEY = b"chaos-drill-local-key-only-0001"


class DrillError(Exception):
    """Masukan/konfigurasi rusak (kelas pemakaian, bukan PASS)."""


def _check_key(key):
    if not isinstance(key, (bytes, bytearray)) \
            or len(key) < MIN_KEY_BYTES:
        raise DrillError(
            f"kunci HMAC wajib bytes >= {MIN_KEY_BYTES} byte")
    return bytes(key)


def _finite_float(value):
    """float(value) untuk int/float non-bool, atau None bila bukan
    angka / tidak finite / integer raksasa (OverflowError saat
    konversi — math.isfinite(10**400) meledak, bukan False)."""
    if not isinstance(value, (int, float)) \
            or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def _is_hex(text, lengths):
    return isinstance(text, str) and len(text) in lengths and all(
        c in "0123456789abcdef" for c in text)


def _check_status_consistency(status, attempts, upstream_status):
    """Status harus konsisten dengan bukti percobaan: PASS tanpa
    panggilan upstream 2xx adalah manifest bohong walau bertanda
    tangan sah (penandatangan lalai/terkompromi sebagian)."""
    if attempts == 0 and upstream_status is not None:
        raise DrillError(
            "attempts=0 tidak boleh mengklaim upstream_status")
    if status == "PASS":
        if attempts < 1 or upstream_status is None \
                or not 200 <= upstream_status <= 299:
            raise DrillError(
                "PASS wajib attempts>=1 dan upstream_status 2xx")
    elif status == "DEGRADED_OUTAGE":
        if upstream_status is not None \
                and upstream_status not in RETRYABLE:
            raise DrillError(
                "DEGRADED_OUTAGE wajib upstream 429/503 atau null "
                "(cap badai sebelum panggilan pertama)")
    elif status == "REVIEW_RUNNER_ABORTED":
        if upstream_status is not None:
            raise DrillError(
                "REVIEW_RUNNER_ABORTED wajib upstream_status null")

def build_manifest(status, head_sha, attempts, upstream_status,
                   created_at, key):
    """Manifest drill bertanda tangan; validasi sebelum tanda tangan."""
    key = _check_key(key)
    if status not in STATUSES:
        raise DrillError(f"status harus salah satu {STATUSES}")
    if not _is_hex(head_sha, (40, 64)):
        raise DrillError("head_sha wajib 40/64 hex kecil")
    if not isinstance(attempts, int) or isinstance(attempts, bool) \
            or not 0 <= attempts <= MAX_ATTEMPTS:
        raise DrillError(f"attempts wajib int 0..{MAX_ATTEMPTS}")
    if upstream_status is not None and (
            not isinstance(upstream_status, int)
            or isinstance(upstream_status, bool)
            or not 100 <= upstream_status <= 599):
        raise DrillError("upstream_status wajib null atau int 100..599")
    if not isinstance(created_at, int) \
            or isinstance(created_at, bool) \
            or not 0 <= created_at <= MAX_CREATED_AT:
        raise DrillError("created_at wajib int epoch 0..9999-12-31")
    _check_status_consistency(status, attempts, upstream_status)
    body = {
        "schema": SCHEMA,
        "signature_alg": "HMAC-SHA256",
        "status": status,
        "head_sha": head_sha,
        "attempts": attempts,
        "upstream_status": upstream_status,
        "created_at": created_at,
    }
    body["manifest_id"] = hashlib.sha256(
        _canonical(body)).hexdigest()
    return _sign(body, key)


def _parse_manifest_bytes(data):
    """Parse ketat: duplikat kunci, konstanta NaN/Infinity, nesting
    dalam, dan ukuran berlebih ditolak sebelum skema diperiksa."""
    if not isinstance(data, (bytes, bytearray)):
        raise DrillError("manifest wajib bytes")
    if len(data) > MAX_MANIFEST_BYTES:
        raise DrillError("manifest melebihi cap ukuran")
    try:
        text = bytes(data).decode("utf-8")
    except UnicodeDecodeError:
        raise DrillError("manifest bukan UTF-8 sah")

    def no_duplicates(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise DrillError(f"kunci JSON duplikat: {k!r}")
            obj[k] = v
        return obj

    def no_constant(name):
        raise DrillError(f"konstanta JSON terlarang: {name}")

    try:
        obj = json.loads(text, object_pairs_hook=no_duplicates,
                         parse_constant=no_constant)
    except DrillError:
        raise
    except (ValueError, RecursionError):
        raise DrillError("manifest bukan JSON sah")
    if not isinstance(obj, dict):
        raise DrillError("manifest wajib objek JSON")
    return obj


def _validate_manifest(obj):
    if set(obj) != _FIELDS:
        raise DrillError(
            f"field manifest harus persis {sorted(_FIELDS)}")
    if obj["schema"] != SCHEMA:
        raise DrillError(f"schema harus {SCHEMA!r}")
    if obj["signature_alg"] != "HMAC-SHA256":
        raise DrillError("signature_alg harus 'HMAC-SHA256'")
    if obj["status"] not in STATUSES:
        raise DrillError(f"status harus salah satu {STATUSES}")
    if not _is_hex(obj["head_sha"], (40, 64)):
        raise DrillError("head_sha wajib 40/64 hex kecil")
    if not isinstance(obj["attempts"], int) \
            or isinstance(obj["attempts"], bool) \
            or not 0 <= obj["attempts"] <= MAX_ATTEMPTS:
        raise DrillError(f"attempts wajib int 0..{MAX_ATTEMPTS}")
    up = obj["upstream_status"]
    if up is not None and (not isinstance(up, int)
                           or isinstance(up, bool)
                           or not 100 <= up <= 599):
        raise DrillError("upstream_status wajib null atau int 100..599")
    if not isinstance(obj["created_at"], int) \
            or isinstance(obj["created_at"], bool) \
            or not 0 <= obj["created_at"] <= MAX_CREATED_AT:
        raise DrillError("created_at wajib int epoch 0..9999-12-31")
    if not _is_hex(obj["manifest_id"], (64,)):
        raise DrillError("manifest_id wajib 64 hex kecil")
    if not _is_hex(obj["signature"], (64,)):
        raise DrillError("signature wajib 64 hex kecil")
    _check_status_consistency(obj["status"], obj["attempts"],
                              obj["upstream_status"])
    # manifest_id terikat isi: id yang tidak cocok = tamper walau
    # penyerang menandatangani ulang dengan kunci yang salah kelas.
    body = {k: v for k, v in obj.items()
            if k not in ("signature", "manifest_id")}
    if hashlib.sha256(_canonical(body)).hexdigest() \
            != obj["manifest_id"]:
        raise DrillError("manifest_id tidak cocok dengan isi")
    return obj


def evaluate_gate(data, key, expected_head_sha, now,
                  max_age_seconds=DEFAULT_MAX_AGE_SECONDS):
    """Keputusan gerbang atas bytes manifest. FAIL-CLOSED total:
    setiap kegagalan parse/skema/HMAC/head/umur -> BLOCK; hanya
    manifest PASS bertanda tangan sah, head cocok, dan segar yang
    menghasilkan PASS. DEGRADED_OUTAGE dan REVIEW_RUNNER_ABORTED
    adalah status jujur yang tetap memblokir merge."""
    key = _check_key(key)
    if not _is_hex(expected_head_sha, (40, 64)):
        raise DrillError("expected_head_sha wajib 40/64 hex kecil")
    if not isinstance(now, int) or isinstance(now, bool) \
            or not -MAX_CREATED_AT <= now <= MAX_CREATED_AT:
        raise DrillError("now wajib int epoch dalam rentang wajar")
    if not isinstance(max_age_seconds, int) \
            or isinstance(max_age_seconds, bool) \
            or max_age_seconds <= 0 \
            or max_age_seconds > MAX_AGE_CAP_SECONDS:
        raise DrillError(
            "max_age_seconds wajib int 1..10 tahun "
            "(tidak ada mode tanpa batas umur)")

    def block(reason, status=None):
        return {"decision": "BLOCK", "reason": reason,
                "manifest_status": status}

    try:
        obj = _validate_manifest(_parse_manifest_bytes(data))
    except DrillError as exc:
        return block(f"manifest_rusak: {exc}")
    except Exception:  # fail-closed: galat tak terduga bukan PASS
        return block("manifest_rusak: galat parse tak terduga")
    try:
        sig_ok = _signature_ok(obj, key)
    except Exception:
        sig_ok = False
    if not sig_ok:
        return block("hmac_tidak_sah", obj["status"])
    if obj["head_sha"] != expected_head_sha:
        return block("head_sha_basi", obj["status"])
    age = now - obj["created_at"]
    if age < -MAX_FUTURE_SKEW_SECONDS:
        return block("created_at_di_masa_depan", obj["status"])
    if age > max_age_seconds:
        return block("manifest_basi_replay", obj["status"])
    if obj["status"] != "PASS":
        return block(f"status_{obj['status'].lower()}",
                     obj["status"])
    return {"decision": "PASS", "reason": "manifest_pass_sah",
            "manifest_status": "PASS"}


class StormCap:
    """Cap badai retry bersama: total percobaan upstream lintas
    pemanggil dalam satu jendela drill. Habis -> pemanggil tidak
    menyentuh upstream sama sekali (DEGRADED, bukan antre retry)."""

    def __init__(self, total_attempts):
        if not isinstance(total_attempts, int) \
                or isinstance(total_attempts, bool) \
                or not 0 <= total_attempts \
                <= MAX_STORM_CAP_ATTEMPTS:
            raise DrillError(
                "total_attempts cap wajib int "
                f"0..{MAX_STORM_CAP_ATTEMPTS}")
        self.remaining = total_attempts
        self.used = 0
        self._lock = threading.Lock()

    def acquire(self):
        with self._lock:
            if self.remaining <= 0:
                return False
            self.remaining -= 1
            self.used += 1
            return True


def _read_clock(clock):
    """Baca clock suntikan: galat/keluaran rusak = DrillError
    rapi (kelas konfigurasi), bukan TypeError/RuntimeError bocor
    dan bukan NaN yang diam-diam meloloskan anggaran."""
    try:
        value = clock()
    except Exception as exc:
        raise DrillError(f"clock gagal dibaca: {exc}") from exc
    number = _finite_float(value)
    if number is None:
        raise DrillError("clock wajib mengembalikan angka finite")
    return number


def _sleep(sleeper, seconds):
    try:
        sleeper(seconds)
    except Exception as exc:
        raise DrillError(f"sleeper gagal: {exc}") from exc


def call_upstream(fn, head_sha, key, now, budget_seconds=10.0,
                  max_attempts=MAX_ATTEMPTS, storm_cap=None,
                  clock=None, sleeper=None):
    """Panggil upstream(fn) dengan retry terbatas deterministik.

    fn(attempt_index) -> (status_int, retry_after_seconds|None).
    Hanya 429/503 yang di-retry; status lain berhenti seketika.
    Batas keras berlapis: max_attempts (<=3), anggaran waktu total
    (backoff yang melampaui sisa anggaran tidak dijalani), dan
    storm_cap bersama bila diberikan. Hasil akhir selalu manifest
    bertanda tangan: PASS hanya untuk upstream 2xx; kehabisan
    retry/cap -> DEGRADED_OUTAGE; 4xx non-retry -> BLOCKER.
    clock/sleeper bisa disuntik supaya drill deterministik."""
    key = _check_key(key)
    if not isinstance(max_attempts, int) \
            or isinstance(max_attempts, bool) \
            or not 1 <= max_attempts <= MAX_ATTEMPTS:
        raise DrillError(
            f"max_attempts wajib int 1..{MAX_ATTEMPTS} "
            "(batas keras drill, tidak bisa dilonggarkan pemanggil)")
    budget = _finite_float(budget_seconds)
    if budget is None or budget <= 0:
        raise DrillError("budget_seconds wajib angka finite > 0")
    budget_seconds = budget
    if clock is None:
        clock = time.monotonic
    if sleeper is None:
        sleeper = time.sleep
    if not callable(clock):
        raise DrillError("clock wajib callable")
    if not callable(sleeper):
        raise DrillError("sleeper wajib callable")
    if storm_cap is not None \
            and not callable(getattr(storm_cap, "acquire", None)):
        raise DrillError("storm_cap wajib punya acquire() callable")
    start = _read_clock(clock)
    attempts = 0
    last_status = None
    while attempts < max_attempts:
        if storm_cap is not None:
            try:
                acquired = storm_cap.acquire()
            except Exception as exc:
                raise DrillError(
                    f"storm_cap.acquire gagal: {exc}") from exc
        else:
            acquired = True
        if not acquired:
            return build_manifest("DEGRADED_OUTAGE", head_sha,
                                  attempts, last_status, now, key)
        attempts += 1
        try:
            result = fn(attempts)
            status, retry_after = result
        except Exception:
            # Upstream meledak (koneksi putus dsb.) diperlakukan
            # seperti 503: retry terbatas, lalu DEGRADED.
            status, retry_after = 503, None
        if not isinstance(status, int) or isinstance(status, bool) \
                or not 100 <= status <= 599:
            return build_manifest("BLOCKER", head_sha, attempts,
                                  None, now, key)
        last_status = status
        if 200 <= status <= 299:
            return build_manifest("PASS", head_sha, attempts,
                                  status, now, key)
        if status not in RETRYABLE:
            return build_manifest("BLOCKER", head_sha, attempts,
                                  status, now, key)
        if attempts >= max_attempts:
            break
        backoff = 0.5 * (2 ** (attempts - 1))  # 0.5, 1.0 deterministik
        retry_value = _finite_float(retry_after)
        if retry_value is not None and retry_value > 0:
            backoff = max(backoff, retry_value)
        elif isinstance(retry_after, int) \
                and not isinstance(retry_after, bool) \
                and retry_after > 0:
            backoff = math.inf  # Retry-After raksasa > anggaran apa pun
        elapsed = _read_clock(clock) - start
        if elapsed < 0:
            raise DrillError("clock bergerak mundur")
        if elapsed + backoff > budget_seconds:
            break  # anggaran total habis: jangan tidur, jangan retry
        _sleep(sleeper, backoff)
    return build_manifest("DEGRADED_OUTAGE", head_sha, attempts,
                          last_status, now, key)


def _reap_worker(proc):
    """Reap worker yang sudah dibunuh, ber-deadline keras.

    TIDAK memakai communicate(): cucu yang setsid lepas dari grup
    bisa memegang pipe dan menunda EOF tanpa batas. wait() hanya
    menunggu anak langsung; pipe ditutup eksplisit. Bila anak
    tetap tidak mati (kill gagal), menyerah sesudah deadline
    kedua — pemanggil tetap kembali, tidak hang."""
    try:
        proc.wait(timeout=REAP_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        for stream in (proc.stdout, proc.stderr):
            try:
                if stream is not None:
                    stream.close()
            except Exception:
                pass
        try:
            proc.kill()
        except Exception:
            pass
        try:
            proc.wait(timeout=REAP_TIMEOUT_SECONDS)
        except Exception:
            pass
    for stream in (proc.stdout, proc.stderr):
        try:
            if stream is not None and not stream.closed:
                stream.close()
        except Exception:
            pass


def run_worker(argv, timeout_seconds=2.0, key=None,
               expected_head_sha=None, now=None,
               max_age_seconds=DEFAULT_MAX_AGE_SECONDS):
    """Jalankan worker subprocess dengan batas waktu keras.

    Timeout atau kematian sinyal -> REVIEW_RUNNER_ABORTED dan
    proses (beserta grupnya) dibunuh + di-reap ber-deadline:
    tidak ada hang walau cucu lepas grup memegang pipe.

    Keluaran worker wajib manifest drill utuh yang di-parse
    ketat (kunci duplikat/konstanta/field selundupan ditolak,
    pola _parse_manifest_bytes + _validate_manifest) dan
    bertanda tangan sah dengan ``key`` eksplisit. PASS hanya
    dikembalikan bila manifest itu lolos evaluate_gate penuh
    (HMAC + head cocok + segar): JSON polos {"status": "PASS"},
    PASS telanjang, atau manifest tanpa kunci/head/now untuk
    diverifikasi semuanya BLOCKER, bukan PASS. Status non-PASS
    dari manifest bertanda tangan sah diteruskan apa adanya
    (tetap memblokir gerbang). Argumen argv rusak (bukan
    list/tuple string tak-kosong tanpa NUL) ->
    REVIEW_RUNNER_ABORTED, bukan TypeError."""
    timeout = _finite_float(timeout_seconds)
    if timeout is None or timeout <= 0 \
            or timeout > MAX_TIMEOUT_SECONDS:
        raise DrillError(
            "timeout_seconds wajib angka finite "
            f"0 < t <= {MAX_TIMEOUT_SECONDS}")
    timeout_seconds = timeout
    if key is not None:
        key = _check_key(key)
    if expected_head_sha is not None \
            and not _is_hex(expected_head_sha, (40, 64)):
        raise DrillError("expected_head_sha wajib 40/64 hex kecil")
    if now is not None and (not isinstance(now, int)
                            or isinstance(now, bool)
                            or not -MAX_CREATED_AT <= now
                            <= MAX_CREATED_AT):
        raise DrillError("now wajib int epoch dalam rentang wajar")
    start = time.monotonic()

    def aborted(reason, returncode=None):
        return {"status": "REVIEW_RUNNER_ABORTED",
                "reason": reason, "returncode": returncode,
                "elapsed_seconds":
                    round(time.monotonic() - start, 3)}

    if not isinstance(argv, (list, tuple)) or not argv \
            or any(not isinstance(arg, str) or not arg
                   or "\x00" in arg for arg in argv):
        return aborted("worker_argumen_rusak")
    try:
        proc = subprocess.Popen(
            list(argv), stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, start_new_session=True)
    except (OSError, ValueError, IndexError, TypeError) as exc:
        return aborted(f"worker_tidak_bisa_start: {exc}")
    try:
        out, _err = proc.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            try:
                proc.kill()
            except Exception:
                pass
        _reap_worker(proc)
        return aborted("worker_timeout", proc.returncode)
    elapsed = round(time.monotonic() - start, 3)

    def blocker(reason):
        return {"status": "BLOCKER", "reason": reason,
                "returncode": proc.returncode,
                "elapsed_seconds": elapsed}

    if proc.returncode is not None and proc.returncode < 0:
        return {"status": "REVIEW_RUNNER_ABORTED",
                "reason": f"worker_terbunuh_sinyal_{-proc.returncode}",
                "returncode": proc.returncode,
                "elapsed_seconds": elapsed}
    if proc.returncode != 0:
        return blocker(f"worker_exit_{proc.returncode}")
    if len(out) > MAX_MANIFEST_BYTES:
        return blocker("worker_keluaran_melebihi_cap")
    try:
        manifest = _validate_manifest(_parse_manifest_bytes(out))
    except DrillError:
        return blocker("worker_manifest_rusak")
    except Exception:  # fail-closed
        return blocker("worker_manifest_rusak")
    if key is None:
        return blocker("worker_tanpa_kunci_verifikasi")
    try:
        sig_ok = _signature_ok(manifest, key)
    except Exception:
        sig_ok = False
    if not sig_ok:
        return blocker("worker_hmac_tidak_sah")
    if manifest["status"] != "PASS":
        if expected_head_sha is not None \
                and manifest["head_sha"] != expected_head_sha:
            return blocker("worker_head_sha_basi")
        return {"status": manifest["status"],
                "reason": "worker_selesai", "returncode": 0,
                "elapsed_seconds": elapsed}
    # PASS: hanya lewat gerbang penuh (head + kesegaran wajib ada).
    if expected_head_sha is None or now is None:
        return blocker("worker_pass_tanpa_konteks_gerbang")
    gate = evaluate_gate(out, key, expected_head_sha, now,
                         max_age_seconds)
    if gate["decision"] != "PASS":
        return blocker(f"worker_pass_ditolak_gerbang:"
                       f"{gate['reason']}")
    return {"status": "PASS", "reason": "worker_selesai",
            "returncode": 0, "elapsed_seconds": elapsed}


# ---------------- drill suite ----------------

_HEAD = "a" * 40
_HEAD_LAIN = "b" * 40
_NOW = 1_800_000_000


class _FakeClock:
    def __init__(self):
        self.t = 0.0
        self.sleeps = []

    def clock(self):
        return self.t

    def sleeper(self, seconds):
        self.sleeps.append(seconds)
        self.t += seconds


def _bytes(manifest):
    return json.dumps(manifest, sort_keys=True).encode("utf-8")


def run_drills(key=DRILL_KEY):
    """Jalankan semua drill; tiap drill assert internal dan
    mengembalikan baris laporan. Drill yang meledak dicatat gagal,
    bukan menghentikan suite (laporan tetap JSON utuh)."""
    key = _check_key(key)
    drills = []

    def drill(name, fn):
        try:
            detail = fn()
            drills.append({"drill": name, "ok": True,
                           "detail": detail})
        except Exception as exc:
            drills.append({"drill": name, "ok": False,
                           "detail": f"{type(exc).__name__}: {exc}"})

    def d_outage_503():
        fc = _FakeClock()
        calls = []
        m = call_upstream(lambda i: calls.append(i) or (503, None),
                          _HEAD, key, _NOW, clock=fc.clock,
                          sleeper=fc.sleeper)
        assert m["status"] == "DEGRADED_OUTAGE", m
        assert m["attempts"] == 3 and calls == [1, 2, 3], calls
        assert fc.sleeps == [0.5, 1.0], fc.sleeps
        gate = evaluate_gate(_bytes(m), key, _HEAD, _NOW)
        assert gate["decision"] == "BLOCK", gate  # degraded != PASS
        assert _signature_ok(m, key)
        return {"attempts": 3, "status": m["status"],
                "gate": gate["decision"]}

    def d_outage_429_retry_after_budget():
        fc = _FakeClock()
        # Retry-After raksasa tidak boleh menembus anggaran total.
        m = call_upstream(lambda i: (429, 3600), _HEAD, key, _NOW,
                          budget_seconds=5.0, clock=fc.clock,
                          sleeper=fc.sleeper)
        assert m["status"] == "DEGRADED_OUTAGE", m
        assert m["attempts"] == 1 and fc.sleeps == [], fc.sleeps
        return {"attempts": m["attempts"], "sleeps": fc.sleeps}

    def d_recover_within_budget():
        fc = _FakeClock()
        seq = iter([(503, None), (429, None), (200, None)])
        m = call_upstream(lambda i: next(seq), _HEAD, key, _NOW,
                          clock=fc.clock, sleeper=fc.sleeper)
        assert m["status"] == "PASS" and m["attempts"] == 3, m
        gate = evaluate_gate(_bytes(m), key, _HEAD, _NOW)
        assert gate["decision"] == "PASS", gate
        return {"attempts": 3, "gate": "PASS"}

    def d_non_retryable():
        fc = _FakeClock()
        m = call_upstream(lambda i: (403, None), _HEAD, key, _NOW,
                          clock=fc.clock, sleeper=fc.sleeper)
        assert m["status"] == "BLOCKER" and m["attempts"] == 1, m
        assert evaluate_gate(_bytes(m), key, _HEAD,
                             _NOW)["decision"] == "BLOCK"
        return {"attempts": 1, "status": "BLOCKER"}

    def d_retry_storm_cap():
        cap = StormCap(10)
        upstream_calls = [0]

        def always_503(i):
            upstream_calls[0] += 1
            return (503, None)

        statuses = []
        for _ in range(50):
            fc = _FakeClock()
            m = call_upstream(always_503, _HEAD, key, _NOW,
                              storm_cap=cap, clock=fc.clock,
                              sleeper=fc.sleeper)
            statuses.append(m["status"])
        assert upstream_calls[0] == 10, upstream_calls
        assert cap.used == 10 and cap.remaining == 0
        assert all(s == "DEGRADED_OUTAGE" for s in statuses)
        return {"pemanggil": 50, "upstream_calls": 10}

    def d_malformed_never_pass():
        good = build_manifest("PASS", _HEAD, 1, 200, _NOW, key)
        variants = [
            b"", b"bukan json", b'{"schema": 1}',
            _bytes(good)[:40],  # terpotong
            b'{"a":1,"a":2}',  # kunci duplikat
            b'{"x": NaN}',
            json.dumps(dict(good, extra="selundupan")).encode(),
            json.dumps({k: v for k, v in good.items()
                        if k != "signature"}).encode(),
            json.dumps(dict(good, attempts=True)).encode(),
            json.dumps(dict(good, attempts=99)).encode(),
            json.dumps(dict(good, status="LOLOS")).encode(),
            b"x" * (MAX_MANIFEST_BYTES + 1),
        ]
        for raw in variants:
            gate = evaluate_gate(raw, key, _HEAD, _NOW)
            assert gate["decision"] == "BLOCK", (raw[:60], gate)
        return {"varian_rusak": len(variants), "semua": "BLOCK"}

    def d_tamper_one_byte():
        m = build_manifest("BLOCKER", _HEAD, 1, 403, _NOW, key)
        raw = bytearray(_bytes(m))
        # Balik 1 byte di dalam nilai status: BLOCKER -> PASS-ish
        # tidak mungkin 1 byte; balik byte mana pun di badan harus
        # membatalkan HMAC / manifest_id / parse.
        idx = raw.index(b"BLOCKER")
        raw[idx] = ord("P")
        gate = evaluate_gate(bytes(raw), key, _HEAD, _NOW)
        assert gate["decision"] == "BLOCK", gate
        # Tamper terstruktur: status diganti PASS, tanda tangan lama.
        forged = dict(m, status="PASS")
        gate2 = evaluate_gate(_bytes(forged), key, _HEAD, _NOW)
        assert gate2["decision"] == "BLOCK", gate2
        # Kunci salah.
        gate3 = evaluate_gate(_bytes(m), b"kunci-lain-0123456789",
                              _HEAD, _NOW)
        assert gate3["decision"] == "BLOCK", gate3
        return {"tamper_1_byte": "BLOCK", "forge_status": "BLOCK",
                "kunci_salah": "BLOCK"}

    def d_stale_head_race():
        m = build_manifest("PASS", _HEAD, 1, 200, _NOW, key)
        gate = evaluate_gate(_bytes(m), key, _HEAD_LAIN, _NOW)
        assert gate["decision"] == "BLOCK", gate
        assert gate["reason"] == "head_sha_basi", gate
        return {"reason": gate["reason"]}

    def d_replay_old_manifest():
        old = build_manifest("PASS", _HEAD, 1, 200,
                             _NOW - DEFAULT_MAX_AGE_SECONDS - 1, key)
        gate = evaluate_gate(_bytes(old), key, _HEAD, _NOW)
        assert gate["decision"] == "BLOCK", gate
        assert gate["reason"] == "manifest_basi_replay", gate
        future = build_manifest("PASS", _HEAD, 1, 200,
                                _NOW + MAX_FUTURE_SKEW_SECONDS + 1,
                                key)
        gate2 = evaluate_gate(_bytes(future), key, _HEAD, _NOW)
        assert gate2["decision"] == "BLOCK", gate2
        edge = build_manifest("PASS", _HEAD, 1, 200,
                              _NOW - DEFAULT_MAX_AGE_SECONDS, key)
        assert evaluate_gate(_bytes(edge), key, _HEAD,
                             _NOW)["decision"] == "PASS"
        return {"replay": "BLOCK", "masa_depan": "BLOCK",
                "tepi_umur": "PASS"}

    # elapsed wall-clock SENGAJA: timeout worker anak; CPU induk
    # tidak bergerak saat menunggu, process_time menyembunyikan hang.
    def d_worker_timeout():
        start = time.monotonic()
        res = run_worker(
            [sys.executable, "-c", "import time; time.sleep(30)"],
            timeout_seconds=0.3)
        elapsed = time.monotonic() - start
        assert res["status"] == "REVIEW_RUNNER_ABORTED", res
        assert res["reason"] == "worker_timeout", res
        assert elapsed < 5.0, elapsed  # bukan hang
        # Cucu setsid lepas dari grup + memegang pipe stdout:
        # reap communicate() tanpa batas akan menunggu EOF cucu
        # (tidur 3 dtk); reap ber-deadline + tutup pipe kembali
        # jauh sebelum itu, dua varian (induk ikut tidur / induk
        # langsung keluar tapi pipe tetap dipegang cucu).
        spawn = ("import subprocess, sys, time; "
                 "subprocess.Popen([sys.executable, '-c', "
                 "'import time; time.sleep(3)'], "
                 "start_new_session=True); ")
        for tail in ("time.sleep(30)", "pass"):
            start = time.monotonic()
            res = run_worker([sys.executable, "-c", spawn + tail],
                             timeout_seconds=0.3)
            elapsed = time.monotonic() - start
            assert res["status"] == "REVIEW_RUNNER_ABORTED", res
            assert res["reason"] == "worker_timeout", res
            assert elapsed < 2.5, (tail, elapsed)
        return {"status": res["status"],
                "elapsed_seconds": round(elapsed, 3),
                "cucu_lepas_grup": "reap_berdeadline"}

    def d_worker_killed():
        res = run_worker(
            [sys.executable, "-c",
             "import os, signal; os.kill(os.getpid(), signal.SIGKILL)"],
            timeout_seconds=5.0)
        assert res["status"] == "REVIEW_RUNNER_ABORTED", res
        assert res["returncode"] == -signal.SIGKILL, res
        return {"status": res["status"],
                "returncode": res["returncode"]}

    def d_worker_ok_and_garbage():
        # PASS sah hanya dari manifest bertanda tangan yang lolos
        # evaluate_gate (kunci + head + now eksplisit).
        good = build_manifest("PASS", _HEAD, 1, 200, _NOW, key)
        emit = lambda raw: [sys.executable, "-c",
                            "import sys; sys.stdout.write(%r)"
                            % raw.decode("utf-8")]
        ok = run_worker(emit(_bytes(good)), timeout_seconds=5.0,
                        key=key, expected_head_sha=_HEAD, now=_NOW)
        assert ok["status"] == "PASS", ok
        # PASS palsu: JSON polos / PASS telanjang / kunci duplikat
        # (BLOCKER lalu PASS) / field selundupan / tanpa konteks
        # gerbang / head basi / kunci salah — semua BLOCKER.
        dup = (b'{"status": "BLOCKER", "status": "PASS"}')
        smuggled = json.dumps(dict(good, extra="selundupan")).encode()
        fakes = [
            (emit(b'{"status": "PASS"}'),
             dict(key=key, expected_head_sha=_HEAD, now=_NOW)),
            (emit(b'{"status": "PASS", "attempts": 1, '
                  b'"upstream_status": 200}'),
             dict(key=key, expected_head_sha=_HEAD, now=_NOW)),
            (emit(dup),
             dict(key=key, expected_head_sha=_HEAD, now=_NOW)),
            (emit(smuggled),
             dict(key=key, expected_head_sha=_HEAD, now=_NOW)),
            (emit(_bytes(good)), dict()),  # tanpa kunci
            (emit(_bytes(good)), dict(key=key)),  # tanpa head/now
            (emit(_bytes(good)),
             dict(key=key, expected_head_sha=_HEAD_LAIN, now=_NOW)),
            (emit(_bytes(good)),
             dict(key=b"kunci-lain-0123456789",
                  expected_head_sha=_HEAD, now=_NOW)),
            (emit(_bytes(build_manifest(
                "PASS", _HEAD, 1, 200,
                _NOW - DEFAULT_MAX_AGE_SECONDS - 1, key))),
             dict(key=key, expected_head_sha=_HEAD, now=_NOW)),
        ]
        for argv, ctx in fakes:
            res = run_worker(argv, timeout_seconds=5.0, **ctx)
            assert res["status"] == "BLOCKER", (argv, ctx, res)
        # Status non-PASS bertanda tangan sah diteruskan.
        degraded = build_manifest("DEGRADED_OUTAGE", _HEAD, 3, 503,
                                  _NOW, key)
        res = run_worker(emit(_bytes(degraded)),
                         timeout_seconds=5.0, key=key,
                         expected_head_sha=_HEAD, now=_NOW)
        assert res["status"] == "DEGRADED_OUTAGE", res
        bad = run_worker([sys.executable, "-c", "print('halo')"],
                         timeout_seconds=5.0, key=key,
                         expected_head_sha=_HEAD, now=_NOW)
        assert bad["status"] == "BLOCKER", bad
        crash = run_worker([sys.executable, "-c",
                            "raise SystemExit(3)"],
                           timeout_seconds=5.0, key=key,
                           expected_head_sha=_HEAD, now=_NOW)
        assert crash["status"] == "BLOCKER", crash
        return {"ok": "PASS", "pass_palsu": len(fakes),
                "sampah": "BLOCKER", "crash": "BLOCKER"}

    drill("upstream_503_retry_terbatas_degraded", d_outage_503)
    drill("upstream_429_retry_after_anggaran", d_outage_429_retry_after_budget)
    drill("upstream_pulih_dalam_anggaran", d_recover_within_budget)
    drill("upstream_4xx_tidak_diretry", d_non_retryable)
    drill("badai_retry_cap_bersama", d_retry_storm_cap)
    drill("manifest_rusak_tidak_pernah_pass", d_malformed_never_pass)
    drill("tamper_1_byte_dan_forge", d_tamper_one_byte)
    drill("balapan_head_sha_basi", d_stale_head_race)
    drill("replay_manifest_lama", d_replay_old_manifest)
    drill("worker_timeout_aborted", d_worker_timeout)
    drill("worker_terbunuh_sinyal", d_worker_killed)
    drill("worker_ok_sampah_crash", d_worker_ok_and_garbage)

    ok_count = sum(1 for d in drills if d["ok"])
    return {"schema": REPORT_SCHEMA, "hmac_source": HMAC_SOURCE,
            "drills": drills, "lolos": ok_count,
            "total": len(drills), "all_ok": ok_count == len(drills)}


def self_test():
    checks = []

    def check(name, cond, detail=None):
        if not cond:
            raise AssertionError(f"{name} :: {detail!r}")
        checks.append(name)

    report = run_drills()
    check("semua drill lolos", report["all_ok"], report)
    check("jumlah drill 12", report["total"] == 12, report["total"])
    names = [d["drill"] for d in report["drills"]]
    check("nama drill unik", len(set(names)) == len(names))

    # Batas keras tidak bisa dilonggarkan pemanggil.
    for bad in (0, 4, 100, True, "3"):
        try:
            call_upstream(lambda i: (503, None), _HEAD, DRILL_KEY,
                          _NOW, max_attempts=bad)
            check(f"max_attempts {bad!r} ditolak", False)
        except DrillError:
            check(f"max_attempts {bad!r} ditolak", True)
    # Kunci pendek / bukan bytes ditolak, bukan fallback diam-diam.
    for bad_key in (b"pendek", "string-kunci-panjang-sekali", None):
        try:
            build_manifest("PASS", _HEAD, 1, 200, _NOW, bad_key)
            check(f"kunci {bad_key!r} ditolak", False)
        except DrillError:
            check(f"kunci {bad_key!r} ditolak", True)
    # Anggaran waktu memotong retry di tengah: backoff 0.5 lalu
    # 1.0 tidak muat di anggaran 1.2 sesudah tidur pertama.
    fc = _FakeClock()
    m = call_upstream(lambda i: (503, None), _HEAD, DRILL_KEY, _NOW,
                      budget_seconds=1.2, clock=fc.clock,
                      sleeper=fc.sleeper)
    check("anggaran waktu memotong percobaan ketiga",
          m["attempts"] == 2 and fc.sleeps == [0.5], (m, fc.sleeps))
    # Upstream meledak = 503 terbatas, bukan traceback keluar.
    fc = _FakeClock()

    def boom(i):
        raise ConnectionError("putus")

    m = call_upstream(boom, _HEAD, DRILL_KEY, _NOW, clock=fc.clock,
                      sleeper=fc.sleeper)
    check("upstream meledak -> DEGRADED 3 percobaan",
          m["status"] == "DEGRADED_OUTAGE" and m["attempts"] == 3, m)
    # Status upstream sampah -> BLOCKER seketika.
    m = call_upstream(lambda i: ("200", None), _HEAD, DRILL_KEY,
                      _NOW)
    check("status upstream bukan int -> BLOCKER",
          m["status"] == "BLOCKER" and m["attempts"] == 1, m)
    # evaluate_gate menolak konfigurasi rusak dengan galat kelas
    # pemakaian, dan tidak pernah mengembalikan PASS untuknya.
    for kwargs in ({"expected_head_sha": "bukan-sha"},
                   {"now": "sekarang"},
                   {"max_age_seconds": 0}):
        args = {"key": DRILL_KEY, "expected_head_sha": _HEAD,
                "now": _NOW}
        args.update(kwargs)
        try:
            evaluate_gate(b"{}", **args)
            check(f"konfigurasi {kwargs} ditolak", False)
        except DrillError:
            check(f"konfigurasi {kwargs} ditolak", True)
    # PASS bohong (tanpa upstream 2xx) ditolak saat bangun DAN
    # saat evaluasi walau ditandatangani kunci sah secara manual.
    try:
        build_manifest("PASS", _HEAD, 0, None, _NOW, DRILL_KEY)
        check("PASS attempts 0 ditolak bangun", False)
    except DrillError:
        check("PASS attempts 0 ditolak bangun", True)
    liar_body = {"schema": SCHEMA, "signature_alg": "HMAC-SHA256",
                 "status": "PASS", "head_sha": _HEAD, "attempts": 0,
                 "upstream_status": None, "created_at": _NOW}
    liar_body["manifest_id"] = hashlib.sha256(
        _canonical(liar_body)).hexdigest()
    liar = _sign(liar_body, DRILL_KEY)
    check("PASS bohong bertanda tangan tetap BLOCK",
          evaluate_gate(_bytes(liar), DRILL_KEY, _HEAD,
                        _NOW)["decision"] == "BLOCK")
    # Argumen worker rusak: ABORTED rapi, bukan TypeError.
    for bad_argv in (None, 123, "echo halo", b"echo", [], [123],
                     [None], [""], ["echo", "a\x00b"], [b"echo"]):
        res = run_worker(bad_argv, timeout_seconds=1.0)
        check(f"argv rusak {bad_argv!r} aborted rapi",
              res["status"] == "REVIEW_RUNNER_ABORTED"
              and res["reason"] == "worker_argumen_rusak", res)
    # Integer raksasa: DrillError rapi, bukan OverflowError.
    for name, fn in (
            ("timeout raksasa", lambda: run_worker(
                [sys.executable, "-c", "pass"],
                timeout_seconds=10 ** 400)),
            ("budget raksasa", lambda: call_upstream(
                lambda i: (503, None), _HEAD, DRILL_KEY, _NOW,
                budget_seconds=10 ** 400)),
            ("created_at raksasa", lambda: build_manifest(
                "PASS", _HEAD, 1, 200, 10 ** 400, DRILL_KEY)),
            ("now raksasa", lambda: evaluate_gate(
                b"{}", DRILL_KEY, _HEAD, 10 ** 400))):
        try:
            fn()
            check(name + " ditolak rapi", False)
        except DrillError:
            check(name + " ditolak rapi", True)
    # Retry-After integer raksasa tidak meledak dan tidak diretry.
    fc = _FakeClock()
    m = call_upstream(lambda i: (429, 10 ** 400), _HEAD, DRILL_KEY,
                      _NOW, budget_seconds=5.0, clock=fc.clock,
                      sleeper=fc.sleeper)
    check("retry-after raksasa -> DEGRADED 1 percobaan",
          m["status"] == "DEGRADED_OUTAGE" and m["attempts"] == 1
          and fc.sleeps == [], (m, fc.sleeps))
    # Cap timeout worker: tepi 3600 sah, di atasnya DrillError
    # (argv rusak membuktikan 3600 diterima tanpa menunggu 1 jam).
    res = run_worker([], timeout_seconds=MAX_TIMEOUT_SECONDS)
    check("timeout tepat cap 3600 diterima",
          res["status"] == "REVIEW_RUNNER_ABORTED", res)
    for bad_timeout in (MAX_TIMEOUT_SECONDS + 1, 3600.5, 10 ** 9):
        try:
            run_worker([], timeout_seconds=bad_timeout)
            check(f"timeout {bad_timeout} di atas cap ditolak",
                  False)
        except DrillError:
            check(f"timeout {bad_timeout} di atas cap ditolak",
                  True)
    # Cap StormCap: tepi sah, di atas cap / raksasa ditolak rapi.
    check("storm cap tepat cap diterima",
          StormCap(MAX_STORM_CAP_ATTEMPTS).remaining
          == MAX_STORM_CAP_ATTEMPTS)
    for bad_cap in (MAX_STORM_CAP_ATTEMPTS + 1, 10 ** 400, -1,
                    True, 1.5, "10"):
        try:
            StormCap(bad_cap)
            check(f"storm cap {bad_cap!r} ditolak", False)
        except DrillError:
            check(f"storm cap {bad_cap!r} ditolak", True)
    # Clock/sleeper suntikan rusak: DrillError rapi, bukan
    # TypeError/RuntimeError bocor, NaN tidak meloloskan anggaran.
    def _boom_clock():
        raise RuntimeError("clock mati")

    def _boom_sleeper(seconds):
        raise RuntimeError("sleeper mati")

    mundur = iter([10.0, 0.0])
    for name, kwargs in (
            ("clock bukan callable", {"clock": 5}),
            ("sleeper bukan callable", {"sleeper": 5}),
            ("clock meledak", {"clock": _boom_clock}),
            ("clock string", {"clock": lambda: "sekarang"}),
            ("clock NaN", {"clock": lambda: float("nan")}),
            ("clock inf", {"clock": lambda: float("inf")}),
            ("clock bool", {"clock": lambda: True}),
            ("clock mundur",
             {"clock": lambda: next(mundur),
              "sleeper": lambda s: None}),
            ("sleeper meledak",
             {"clock": lambda: 0.0, "sleeper": _boom_sleeper}),
            ("storm_cap tanpa acquire", {"storm_cap": object()})):
        try:
            call_upstream(lambda i: (503, None), _HEAD, DRILL_KEY,
                          _NOW, **kwargs)
            check(name + " -> DrillError rapi", False)
        except DrillError:
            check(name + " -> DrillError rapi", True)
    # Determinisme: dua run drill (di luar elapsed worker) sama.
    r2 = run_drills()
    strip = lambda r: [(d["drill"], d["ok"]) for d in r["drills"]]
    check("drill deterministik", strip(report) == strip(r2))
    # Laporan JSON-serializable utuh.
    check("laporan JSON sah",
          json.loads(json.dumps(report))["all_ok"] is True)
    print(f"self-test: OK (chaos_drills: {len(checks)} pemeriksaan "
          f"— {report['total']} drill, retry<=3+anggaran+storm cap, "
          f"fail-closed tamper/replay/basi, worker aborted)")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Drill kekacauan gerbang merge lokal "
                    "(deterministik, tanpa jaringan).")
    parser.add_argument("--self-test", action="store_true",
                        help="jalankan self-test, tanpa drill CLI")
    sub = parser.add_subparsers(dest="command")
    run = sub.add_parser("run", help="jalankan suite drill")
    run.add_argument("--out", help="tulis laporan JSON ke berkas ini")
    args = parser.parse_args(argv)
    if args.self_test and args.command is not None:
        print("galat: --self-test tidak boleh digabung sub-perintah",
              file=sys.stderr)
        return 2
    if args.self_test:
        return self_test()
    if args.command == "run":
        report = run_drills()
        text = json.dumps(report, indent=2, sort_keys=True)
        print(text)
        if args.out:
            Path(args.out).write_text(text + "\n", encoding="utf-8")
        return 0 if report["all_ok"] else 1
    parser.print_usage(sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
