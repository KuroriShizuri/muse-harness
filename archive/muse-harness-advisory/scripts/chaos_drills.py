#!/usr/bin/env python3
"""Drill chaos gate merge local (chaos drills), deterministic.

Suite drill without network that prove gate merge fail
with safe (fail-closed) when world in its around broken:

  1. Upstream 503/429: retry limited — maksimal 3 experiment total
     per call And budget time total; after exhausted, result
     is manifest ``DEGRADED_OUTAGE`` bertanda hand HMAC,
     not PASS and not hang. Cap badai retry together membatasi
     total experiment upstream cross caller.
  2. Manifest broken / signature HMAC not valid: decision
     gate always BLOCK, never PASS.
  3. Balapan head_sha stale: manifest valid for head old rejected
     if head that is hoped already move.
  4. Worker timeout / terbunuh signal: status
     ``REVIEW_RUNNER_ABORTED`` in time limited, not hang
     (reap ber-deadline + close pipe; cucu that lepas group and
     hold pipe not detain reap). Output worker must
     manifest bertanda hand that in-parse strict; PASS only
     if pass ``evaluate_gate`` full — JSON plain
     ``{"status": "PASS"}`` is BLOCKER.

Signature using pattern ``review_gate`` (HMAC-SHA256 on JSON
canonical without field ``signature``) if module that can diimpor;
if not, implementation independent that identical used. Manifest
drill NOT manifest review production: statusnya only
PASS/BLOCKER/DEGRADED_OUTAGE/REVIEW_RUNNER_ABORTED and key drill
default only for drill local — gate production remain
``review_gate.py verify``.

Usage:
  python3 chaos_drills.py run [--out laporan.json]
  python3 chaos_drills.py --self-test

Code exit: 0 all drill pass; 1 exists drill fail; 2 usage
wrong. Report drill is JSON (stdout, and file if --out).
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
try:  # pattern HMAC that equal to gate review production
    import review_gate as _rg
    _sign = _rg.sign
    _signature_ok = _rg.signature_ok
    _canonical = _rg.canonical_bytes
    HMAC_SOURCE = "review_gate"
except Exception:  # pragma: no cover - path independent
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
# Reap after kill must ber-deadline: child that lepas from group
# process (setsid) can remain hold pipe stdout/stderr, become
# communicate() without limit waiting EOF from cucu that not
# follow terbunuh = hang. wait() + close pipe not waiting EOF.
REAP_TIMEOUT_SECONDS = 1.0
# Cap hard configuration caller: timeout worker above 1 hour
# not drill again (hang praktis), and cap badai above 10.000
# experiment not pembatas badai again. Its second rejected class
# input, not silent-silent cut.
MAX_TIMEOUT_SECONDS = 3600
MAX_STORM_CAP_ATTEMPTS = 10_000
MAX_CREATED_AT = 253_402_300_799  # 9999-12-31; int giant rejected
_FIELDS = {"schema", "signature_alg", "status", "head_sha",
           "attempts", "upstream_status", "created_at",
           "manifest_id", "signature"}
# Key drill local only: manifest drill never gate
# production, become key that known public in here not giving
# PASS production any. evaluate_gate remain require key
# explicit from caller.
DRILL_KEY = b"chaos-drill-local-key-only-0001"


class DrillError(Exception):
    """Input/configuration broken (class usage, not PASS)."""


def _check_key(key):
    if not isinstance(key, (bytes, bytearray)) \
            or len(key) < MIN_KEY_BYTES:
        raise DrillError(
            f"key HMAC must bytes >= {MIN_KEY_BYTES} byte")
    return bytes(key)


def _finite_float(value):
    """float(value) for int/float non-bool, or None if not
    number / not finite / integer giant (OverflowError when
    konversi — math.isfinite(10**400) explode, not False)."""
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
    """Status must consistent with evidence experiment: PASS without
    call upstream 2xx is manifest lying although bertanda
    hand valid (penandatangan lalai/terkompromi partial)."""
    if attempts == 0 and upstream_status is not None:
        raise DrillError(
            "attempts=0 must not mengklaim upstream_status")
    if status == "PASS":
        if attempts < 1 or upstream_status is None \
                or not 200 <= upstream_status <= 299:
            raise DrillError(
                "PASS must attempts>=1 and upstream_status 2xx")
    elif status == "DEGRADED_OUTAGE":
        if upstream_status is not None \
                and upstream_status not in RETRYABLE:
            raise DrillError(
                "DEGRADED_OUTAGE must upstream 429/503 or null "
                "(cap badai before call first)")
    elif status == "REVIEW_RUNNER_ABORTED":
        if upstream_status is not None:
            raise DrillError(
                "REVIEW_RUNNER_ABORTED must upstream_status null")

def build_manifest(status, head_sha, attempts, upstream_status,
                   created_at, key):
    """Manifest drill bertanda hand; validation before signature."""
    key = _check_key(key)
    if status not in STATUSES:
        raise DrillError(f"status must wrong one {STATUSES}")
    if not _is_hex(head_sha, (40, 64)):
        raise DrillError("head_sha must 40/64 hex small")
    if not isinstance(attempts, int) or isinstance(attempts, bool) \
            or not 0 <= attempts <= MAX_ATTEMPTS:
        raise DrillError(f"attempts must int 0..{MAX_ATTEMPTS}")
    if upstream_status is not None and (
            not isinstance(upstream_status, int)
            or isinstance(upstream_status, bool)
            or not 100 <= upstream_status <= 599):
        raise DrillError("upstream_status must null or int 100..599")
    if not isinstance(created_at, int) \
            or isinstance(created_at, bool) \
            or not 0 <= created_at <= MAX_CREATED_AT:
        raise DrillError("created_at must int epoch 0..9999-12-31")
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
    """Parse strict: duplicate key, constant NaN/Infinity, nesting
    in, and size berlebih rejected before schema checked."""
    if not isinstance(data, (bytes, bytearray)):
        raise DrillError("manifest must bytes")
    if len(data) > MAX_MANIFEST_BYTES:
        raise DrillError("manifest exceed cap size")
    try:
        text = bytes(data).decode("utf-8")
    except UnicodeDecodeError:
        raise DrillError("manifest not UTF-8 valid")

    def no_duplicates(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise DrillError(f"key JSON duplicate: {k!r}")
            obj[k] = v
        return obj

    def no_constant(name):
        raise DrillError(f"constant JSON terlarang: {name}")

    try:
        obj = json.loads(text, object_pairs_hook=no_duplicates,
                         parse_constant=no_constant)
    except DrillError:
        raise
    except (ValueError, RecursionError):
        raise DrillError("manifest not JSON valid")
    if not isinstance(obj, dict):
        raise DrillError("manifest must object JSON")
    return obj


def _validate_manifest(obj):
    if set(obj) != _FIELDS:
        raise DrillError(
            f"field manifest must exactly {sorted(_FIELDS)}")
    if obj["schema"] != SCHEMA:
        raise DrillError(f"schema must {SCHEMA!r}")
    if obj["signature_alg"] != "HMAC-SHA256":
        raise DrillError("signature_alg must 'HMAC-SHA256'")
    if obj["status"] not in STATUSES:
        raise DrillError(f"status must wrong one {STATUSES}")
    if not _is_hex(obj["head_sha"], (40, 64)):
        raise DrillError("head_sha must 40/64 hex small")
    if not isinstance(obj["attempts"], int) \
            or isinstance(obj["attempts"], bool) \
            or not 0 <= obj["attempts"] <= MAX_ATTEMPTS:
        raise DrillError(f"attempts must int 0..{MAX_ATTEMPTS}")
    up = obj["upstream_status"]
    if up is not None and (not isinstance(up, int)
                           or isinstance(up, bool)
                           or not 100 <= up <= 599):
        raise DrillError("upstream_status must null or int 100..599")
    if not isinstance(obj["created_at"], int) \
            or isinstance(obj["created_at"], bool) \
            or not 0 <= obj["created_at"] <= MAX_CREATED_AT:
        raise DrillError("created_at must int epoch 0..9999-12-31")
    if not _is_hex(obj["manifest_id"], (64,)):
        raise DrillError("manifest_id must 64 hex small")
    if not _is_hex(obj["signature"], (64,)):
        raise DrillError("signature must 64 hex small")
    _check_status_consistency(obj["status"], obj["attempts"],
                              obj["upstream_status"])
    # manifest_id bound content: id that mismatch = tamper although
    # penyerang menandatangani repeat with key that wrong class.
    body = {k: v for k, v in obj.items()
            if k not in ("signature", "manifest_id")}
    if hashlib.sha256(_canonical(body)).hexdigest() \
            != obj["manifest_id"]:
        raise DrillError("manifest_id mismatch with content")
    return obj


def evaluate_gate(data, key, expected_head_sha, now,
                  max_age_seconds=DEFAULT_MAX_AGE_SECONDS):
    """Decision gate on bytes manifest. FAIL-CLOSED total:
    every failure parse/schema/HMAC/head/umur -> BLOCK; only
    manifest PASS bertanda hand valid, head match, and fresh that
    produce PASS. DEGRADED_OUTAGE and REVIEW_RUNNER_ABORTED
    is status honest that remain block merge."""
    key = _check_key(key)
    if not _is_hex(expected_head_sha, (40, 64)):
        raise DrillError("expected_head_sha must 40/64 hex small")
    if not isinstance(now, int) or isinstance(now, bool) \
            or not -MAX_CREATED_AT <= now <= MAX_CREATED_AT:
        raise DrillError("now must int epoch in range reasonable")
    if not isinstance(max_age_seconds, int) \
            or isinstance(max_age_seconds, bool) \
            or max_age_seconds <= 0 \
            or max_age_seconds > MAX_AGE_CAP_SECONDS:
        raise DrillError(
            "max_age_seconds must int 1..10 year "
            "(no mode without limit umur)")

    def block(reason, status=None):
        return {"decision": "BLOCK", "reason": reason,
                "manifest_status": status}

    try:
        obj = _validate_manifest(_parse_manifest_bytes(data))
    except DrillError as exc:
        return block(f"manifest_broken: {exc}")
    except Exception:  # fail-closed: error not terduga not PASS
        return block("manifest_broken: error parse not terduga")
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
    """Cap badai retry together: total experiment upstream cross
    caller in one window drill. Exhausted -> caller not
    touch upstream at all (DEGRADED, not antre retry)."""

    def __init__(self, total_attempts):
        if not isinstance(total_attempts, int) \
                or isinstance(total_attempts, bool) \
                or not 0 <= total_attempts \
                <= MAX_STORM_CAP_ATTEMPTS:
            raise DrillError(
                "total_attempts cap must int "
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
    """Read clock suntikan: error/output broken = DrillError
    tidy (class configuration), not TypeError/RuntimeError leak
    and not NaN that silent-silent pass budget."""
    try:
        value = clock()
    except Exception as exc:
        raise DrillError(f"clock fail read: {exc}") from exc
    number = _finite_float(value)
    if number is None:
        raise DrillError("clock must return number finite")
    return number


def _sleep(sleeper, seconds):
    try:
        sleeper(seconds)
    except Exception as exc:
        raise DrillError(f"sleeper fail: {exc}") from exc


def call_upstream(fn, head_sha, key, now, budget_seconds=10.0,
                  max_attempts=MAX_ATTEMPTS, storm_cap=None,
                  clock=None, sleeper=None):
    """Panggil upstream(fn) with retry limited deterministic.

    fn(attempt_index) -> (status_int, retry_after_seconds|None).
    Only 429/503 that in-retry; status other stop instantly.
    Limit hard berlapis: max_attempts (<=3), budget time total
    (backoff that melampaui remainder budget not dijalani), and
    storm_cap together if given. Result final always manifest
    bertanda hand: PASS only for upstream 2xx; kehabisan
    retry/cap -> DEGRADED_OUTAGE; 4xx non-retry -> BLOCKER.
    clock/sleeper can disuntik so that drill deterministic."""
    key = _check_key(key)
    if not isinstance(max_attempts, int) \
            or isinstance(max_attempts, bool) \
            or not 1 <= max_attempts <= MAX_ATTEMPTS:
        raise DrillError(
            f"max_attempts must int 1..{MAX_ATTEMPTS} "
            "(limit hard drill, cannot dilonggarkan caller)")
    budget = _finite_float(budget_seconds)
    if budget is None or budget <= 0:
        raise DrillError("budget_seconds must number finite > 0")
    budget_seconds = budget
    if clock is None:
        clock = time.monotonic
    if sleeper is None:
        sleeper = time.sleep
    if not callable(clock):
        raise DrillError("clock must callable")
    if not callable(sleeper):
        raise DrillError("sleeper must callable")
    if storm_cap is not None \
            and not callable(getattr(storm_cap, "acquire", None)):
        raise DrillError("storm_cap must have acquire() callable")
    start = _read_clock(clock)
    attempts = 0
    last_status = None
    while attempts < max_attempts:
        if storm_cap is not None:
            try:
                acquired = storm_cap.acquire()
            except Exception as exc:
                raise DrillError(
                    f"storm_cap.acquire fail: {exc}") from exc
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
            # Upstream explode (connection putus dsb.) diperlakukan
            # like 503: retry limited, then DEGRADED.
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
        backoff = 0.5 * (2 ** (attempts - 1))  # 0.5, 1.0 deterministic
        retry_value = _finite_float(retry_after)
        if retry_value is not None and retry_value > 0:
            backoff = max(backoff, retry_value)
        elif isinstance(retry_after, int) \
                and not isinstance(retry_after, bool) \
                and retry_after > 0:
            backoff = math.inf  # Retry-After giant > budget any
        elapsed = _read_clock(clock) - start
        if elapsed < 0:
            raise DrillError("clock move backward")
        if elapsed + backoff > budget_seconds:
            break  # budget total exhausted: do not sleep, do not retry
        _sleep(sleeper, backoff)
    return build_manifest("DEGRADED_OUTAGE", head_sha, attempts,
                          last_status, now, key)


def _reap_worker(proc):
    """Reap worker that already dibunuh, ber-deadline hard.

    NOT using communicate(): cucu that setsid lepas from group
    can hold pipe and delaying EOF without limit. wait() only
    waiting child directly; pipe closed explicit. If child
    remain not dead (kill fail), surrender after deadline
    second — caller remain back, not hang."""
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
    """Run worker subprocess with limit time hard.

    Timeout or kematian signal -> REVIEW_RUNNER_ABORTED and
    process (along with its group) dibunuh + in-reap ber-deadline:
    no hang although cucu lepas group hold pipe.

    Output worker must manifest drill intact that in-parse
    strict (key duplicate/constant/field selundupan rejected,
    pattern _parse_manifest_bytes + _validate_manifest) and
    bertanda hand valid with ``key`` explicit. PASS only
    dikembalikan if manifest that pass evaluate_gate full
    (HMAC + head match + fresh): JSON plain {"status": "PASS"},
    PASS bare, or manifest without key/head/now for
    is verified its all BLOCKER, not PASS. Status non-PASS
    from manifest bertanda hand valid diteruskan as is
    (remain block gate). Argument argv broken (not
    list/tuple string not-empty without NUL) ->
    REVIEW_RUNNER_ABORTED, not TypeError."""
    timeout = _finite_float(timeout_seconds)
    if timeout is None or timeout <= 0 \
            or timeout > MAX_TIMEOUT_SECONDS:
        raise DrillError(
            "timeout_seconds must number finite "
            f"0 < t <= {MAX_TIMEOUT_SECONDS}")
    timeout_seconds = timeout
    if key is not None:
        key = _check_key(key)
    if expected_head_sha is not None \
            and not _is_hex(expected_head_sha, (40, 64)):
        raise DrillError("expected_head_sha must 40/64 hex small")
    if now is not None and (not isinstance(now, int)
                            or isinstance(now, bool)
                            or not -MAX_CREATED_AT <= now
                            <= MAX_CREATED_AT):
        raise DrillError("now must int epoch in range reasonable")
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
        return aborted(f"worker_not_can_start: {exc}")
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
    # PASS: only through gate full (head + kesegaran must exists).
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
    """Run all drill; each drill assert internal and
    return line report. Drill that explode recorded fail,
    not stopping suite (report remain JSON intact)."""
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
        # Retry-After giant must not menembus budget total.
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
            _bytes(good)[:40],  # truncated
            b'{"a":1,"a":2}',  # key duplicate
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
        # Back 1 byte inside value status: BLOCKER -> PASS-ish
        # not maybe 1 byte; back byte which also in badan must
        # cancelling HMAC / manifest_id / parse.
        idx = raw.index(b"BLOCKER")
        raw[idx] = ord("P")
        gate = evaluate_gate(bytes(raw), key, _HEAD, _NOW)
        assert gate["decision"] == "BLOCK", gate
        # Tamper structured: status replaced PASS, signature old.
        forged = dict(m, status="PASS")
        gate2 = evaluate_gate(_bytes(forged), key, _HEAD, _NOW)
        assert gate2["decision"] == "BLOCK", gate2
        # Key wrong.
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

    # elapsed wall-clock SENGAJA: timeout worker child; CPU parent
    # not move when waiting, process_time hide hang.
    def d_worker_timeout():
        start = time.monotonic()
        res = run_worker(
            [sys.executable, "-c", "import time; time.sleep(30)"],
            timeout_seconds=0.3)
        elapsed = time.monotonic() - start
        assert res["status"] == "REVIEW_RUNNER_ABORTED", res
        assert res["reason"] == "worker_timeout", res
        assert elapsed < 5.0, elapsed  # not hang
        # Cucu setsid lepas from group + hold pipe stdout:
        # reap communicate() without limit will waiting EOF cucu
        # (sleep 3 dtk); reap ber-deadline + close pipe back
        # far before that, two variant (parent follow sleep / parent
        # directly exit but pipe remain dipegang cucu).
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
        # PASS valid only from manifest bertanda hand that pass
        # evaluate_gate (key + head + now explicit).
        good = build_manifest("PASS", _HEAD, 1, 200, _NOW, key)
        emit = lambda raw: [sys.executable, "-c",
                            "import sys; sys.stdout.write(%r)"
                            % raw.decode("utf-8")]
        ok = run_worker(emit(_bytes(good)), timeout_seconds=5.0,
                        key=key, expected_head_sha=_HEAD, now=_NOW)
        assert ok["status"] == "PASS", ok
        # PASS false: JSON plain / PASS bare / key duplicate
        # (BLOCKER then PASS) / field selundupan / without context
        # gate / head stale / key wrong — all BLOCKER.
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
            (emit(_bytes(good)), dict()),  # without key
            (emit(_bytes(good)), dict(key=key)),  # without head/now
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
        # Status non-PASS bertanda hand valid diteruskan.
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
    check("all drill pass", report["all_ok"], report)
    check("count drill 12", report["total"] == 12, report["total"])
    names = [d["drill"] for d in report["drills"]]
    check("name drill unique", len(set(names)) == len(names))

    # Limit hard cannot dilonggarkan caller.
    for bad in (0, 4, 100, True, "3"):
        try:
            call_upstream(lambda i: (503, None), _HEAD, DRILL_KEY,
                          _NOW, max_attempts=bad)
            check(f"max_attempts {bad!r} rejected", False)
        except DrillError:
            check(f"max_attempts {bad!r} rejected", True)
    # Key short / not bytes rejected, not fallback silent-silent.
    for bad_key in (b"pendek", "string-kunci-panjang-sekali", None):
        try:
            build_manifest("PASS", _HEAD, 1, 200, _NOW, bad_key)
            check(f"key {bad_key!r} rejected", False)
        except DrillError:
            check(f"key {bad_key!r} rejected", True)
    # Budget time cut retry in middle: backoff 0.5 then
    # 1.0 not load in budget 1.2 after sleep first.
    fc = _FakeClock()
    m = call_upstream(lambda i: (503, None), _HEAD, DRILL_KEY, _NOW,
                      budget_seconds=1.2, clock=fc.clock,
                      sleeper=fc.sleeper)
    check("budget time cut experiment third",
          m["attempts"] == 2 and fc.sleeps == [0.5], (m, fc.sleeps))
    # Upstream explode = 503 limited, not traceback exit.
    fc = _FakeClock()

    def boom(i):
        raise ConnectionError("putus")

    m = call_upstream(boom, _HEAD, DRILL_KEY, _NOW, clock=fc.clock,
                      sleeper=fc.sleeper)
    check("upstream explode -> DEGRADED 3 experiment",
          m["status"] == "DEGRADED_OUTAGE" and m["attempts"] == 3, m)
    # Status upstream garbage -> BLOCKER instantly.
    m = call_upstream(lambda i: ("200", None), _HEAD, DRILL_KEY,
                      _NOW)
    check("status upstream not int -> BLOCKER",
          m["status"] == "BLOCKER" and m["attempts"] == 1, m)
    # evaluate_gate reject configuration broken with error class
    # usage, and never return PASS its for.
    for kwargs in ({"expected_head_sha": "bukan-sha"},
                   {"now": "sekarang"},
                   {"max_age_seconds": 0}):
        args = {"key": DRILL_KEY, "expected_head_sha": _HEAD,
                "now": _NOW}
        args.update(kwargs)
        try:
            evaluate_gate(b"{}", **args)
            check(f"configuration {kwargs} rejected", False)
        except DrillError:
            check(f"configuration {kwargs} rejected", True)
    # PASS lying (without upstream 2xx) rejected when wake up And
    # when evaluation although ditandatangani key valid in a way manual.
    try:
        build_manifest("PASS", _HEAD, 0, None, _NOW, DRILL_KEY)
        check("PASS attempts 0 rejected wake up", False)
    except DrillError:
        check("PASS attempts 0 rejected wake up", True)
    liar_body = {"schema": SCHEMA, "signature_alg": "HMAC-SHA256",
                 "status": "PASS", "head_sha": _HEAD, "attempts": 0,
                 "upstream_status": None, "created_at": _NOW}
    liar_body["manifest_id"] = hashlib.sha256(
        _canonical(liar_body)).hexdigest()
    liar = _sign(liar_body, DRILL_KEY)
    check("PASS lying bertanda hand remain BLOCK",
          evaluate_gate(_bytes(liar), DRILL_KEY, _HEAD,
                        _NOW)["decision"] == "BLOCK")
    # Argument worker broken: ABORTED tidy, not TypeError.
    for bad_argv in (None, 123, "echo halo", b"echo", [], [123],
                     [None], [""], ["echo", "a\x00b"], [b"echo"]):
        res = run_worker(bad_argv, timeout_seconds=1.0)
        check(f"argv broken {bad_argv!r} aborted tidy",
              res["status"] == "REVIEW_RUNNER_ABORTED"
              and res["reason"] == "worker_argumen_rusak", res)
    # Integer giant: DrillError tidy, not OverflowError.
    for name, fn in (
            ("timeout giant", lambda: run_worker(
                [sys.executable, "-c", "pass"],
                timeout_seconds=10 ** 400)),
            ("budget giant", lambda: call_upstream(
                lambda i: (503, None), _HEAD, DRILL_KEY, _NOW,
                budget_seconds=10 ** 400)),
            ("created_at giant", lambda: build_manifest(
                "PASS", _HEAD, 1, 200, 10 ** 400, DRILL_KEY)),
            ("now giant", lambda: evaluate_gate(
                b"{}", DRILL_KEY, _HEAD, 10 ** 400))):
        try:
            fn()
            check(name + " rejected tidy", False)
        except DrillError:
            check(name + " rejected tidy", True)
    # Retry-After integer giant not explode and not diretry.
    fc = _FakeClock()
    m = call_upstream(lambda i: (429, 10 ** 400), _HEAD, DRILL_KEY,
                      _NOW, budget_seconds=5.0, clock=fc.clock,
                      sleeper=fc.sleeper)
    check("retry-after giant -> DEGRADED 1 experiment",
          m["status"] == "DEGRADED_OUTAGE" and m["attempts"] == 1
          and fc.sleeps == [], (m, fc.sleeps))
    # Cap timeout worker: edge 3600 valid, in its on DrillError
    # (argv broken prove 3600 accepted without waiting 1 hour).
    res = run_worker([], timeout_seconds=MAX_TIMEOUT_SECONDS)
    check("timeout exact cap 3600 accepted",
          res["status"] == "REVIEW_RUNNER_ABORTED", res)
    for bad_timeout in (MAX_TIMEOUT_SECONDS + 1, 3600.5, 10 ** 9):
        try:
            run_worker([], timeout_seconds=bad_timeout)
            check(f"timeout {bad_timeout} above cap rejected",
                  False)
        except DrillError:
            check(f"timeout {bad_timeout} above cap rejected",
                  True)
    # Cap StormCap: edge valid, above cap / giant rejected tidy.
    check("storm cap exact cap accepted",
          StormCap(MAX_STORM_CAP_ATTEMPTS).remaining
          == MAX_STORM_CAP_ATTEMPTS)
    for bad_cap in (MAX_STORM_CAP_ATTEMPTS + 1, 10 ** 400, -1,
                    True, 1.5, "10"):
        try:
            StormCap(bad_cap)
            check(f"storm cap {bad_cap!r} rejected", False)
        except DrillError:
            check(f"storm cap {bad_cap!r} rejected", True)
    # Clock/sleeper suntikan broken: DrillError tidy, not
    # TypeError/RuntimeError leak, NaN not pass budget.
    def _boom_clock():
        raise RuntimeError("clock dead")

    def _boom_sleeper(seconds):
        raise RuntimeError("sleeper dead")

    mundur = iter([10.0, 0.0])
    for name, kwargs in (
            ("clock not callable", {"clock": 5}),
            ("sleeper not callable", {"sleeper": 5}),
            ("clock explode", {"clock": _boom_clock}),
            ("clock string", {"clock": lambda: "sekarang"}),
            ("clock NaN", {"clock": lambda: float("nan")}),
            ("clock inf", {"clock": lambda: float("inf")}),
            ("clock bool", {"clock": lambda: True}),
            ("clock backward",
             {"clock": lambda: next(mundur),
              "sleeper": lambda s: None}),
            ("sleeper explode",
             {"clock": lambda: 0.0, "sleeper": _boom_sleeper}),
            ("storm_cap without acquire", {"storm_cap": object()})):
        try:
            call_upstream(lambda i: (503, None), _HEAD, DRILL_KEY,
                          _NOW, **kwargs)
            check(name + " -> DrillError tidy", False)
        except DrillError:
            check(name + " -> DrillError tidy", True)
    # Determinism: two run drill (outside elapsed worker) same.
    r2 = run_drills()
    strip = lambda r: [(d["drill"], d["ok"]) for d in r["drills"]]
    check("drill deterministic", strip(report) == strip(r2))
    # Report JSON-serializable intact.
    check("report JSON valid",
          json.loads(json.dumps(report))["all_ok"] is True)
    print(f"self-test: OK (chaos_drills: {len(checks)} inspection "
          f"— {report['total']} drill, retry<=3+budget+storm cap, "
          f"fail-closed tamper/replay/stale, worker aborted)")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Drill chaos gate merge local "
                    "(deterministic, without network).")
    parser.add_argument("--self-test", action="store_true",
                        help="run self-test, without drill CLI")
    sub = parser.add_subparsers(dest="command")
    run = sub.add_parser("run", help="run suite drill")
    run.add_argument("--out", help="write report JSON to file this")
    args = parser.parse_args(argv)
    if args.self_test and args.command is not None:
        print("error: --self-test must not merged sub-command",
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
