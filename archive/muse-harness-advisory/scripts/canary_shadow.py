#!/usr/bin/env python3
"""Canary parametrik + design shadow registered (batch67).

Two section, its second pure komputasi local (stdlib only, Python 3.10+);
module this NOT menyisipkan canary to antrean real, NOT call
judge, and NOT store state:

(a) Canary parametrik deterministic from template defect text
    (off-by-one, inverted guard, missing auth/null check, stale
    version) with canary_seed Secret berentropi high: hex
    >= 32 char (>= 128 bit, e.g.. secrets.token_hex(32)); seed
    int/string short/patterned rejected because can in-brute-force
    from seleksi shadow that observed. canary_seed and
    shadow_seed MUST separate and different (plan reject that
    same); hash second stream also separate domain. Rotation seed
    after K=25 injeksi or 14 day (function decision pure).
    Report aggregate only load count/recall rolling (segment
    epoch rotation last only, labeled class) + Wilson CI +
    HMAC commitment version pool — content canary, locus, id canary,
    seed, and key HMAC Never dikeluarkan in report
    aggregate or output CLI. Key HMAC read from env
    CANARY_SHADOW_HMAC_KEY (never from JSON input, not
    ever printed; non-UTF8/short/degenerate = exit 2 if
    used, warning if exists but not used); without
    key, commitment = null and statusnya stated explicit,
    not dikarang.

(b) Design shadow registered: sampling random 10% + oversample case
    edge (pi=0.50) with weight inverse-probability (1/pi).
    Estimator IPW (Hajek) for false-blocker, missed-critical,
    exact, macro-F1 point, Brier, and ECE — all weighted 1/pi,
    no metric not-weighted from sample oversample.
    Stopping sequential only in checkpoint each 100, cap 600:
    HALT if upper95 false-blocker > 5% or missed-critical
    (estimate point) > 10% And ESS eligible metric that >= 30
    — ESS missing not menghindar if denominatornya itself
    prove ESS >= 30 (ESS minimum mixture weight {2, 10}
    at denominator 54 exact 30, denominator 53 only 29,446),
    or granularity estimate/option combined one population
    its prove at denominator more small; halt without
    denominator evidence no. GRADUATE only in
    checkpoint N>=300 if evidence HALT present with ESS minimum
    (fb/missed >= 100, label/prob >= 300 — ESS, not n raw),
    support anti-degenerate (>= 2 class label true, support
    class smallest >= 30, support outcome prob smallest >= 30,
    >= 2 value prob different), lower95 macro-F1 >= 0.88,
    exact >= 0.85, ECE <= 0.05, Brier <= 0.10 (and not HALT).
    Record must not eligible false-blocker And missed-critical
    sekaligus (clean vs critical saling eksklusif). If outcome
    canary given, graduate also mensyaratkan segment epoch
    last n >= 20 and recall >= 0.80 — recall canary 0 not
    ever graduate. N large with denominator mungil (e.g.. 299
    record empty + 1 labeled) never graduate. Gate
    canary (if outcome given) must labeled class+epoch:
    segment epoch last 20..K=25 outcome, recall SEGMENT (not
    rolling window 50) >= 0.80, fourth class template present
    with support >= 5 and recall per class >= 0.80 — outcome
    bool without class, one class only, segment 100 with rolling
    recall 1 but recall segment 0.5, and segment > K its all
    block graduate. Metric
    explicit that conflict with result count record
    rejected; that match in tolerance also NOT used —
    decision always using value computed from records.
    lower95 macro-F1 NOT dikarang in here — must given
    from outside (e.g.. bootstrap registered) BESERTA point macro-F1
    (lower95 without point cannot graduate). Metrics-only
    checked silang: fb_eligible + missed_eligible <= N (disjoint),
    ESS each metric must eligible for weight design {2, 10} at
    denominatornya (ESS precision, not dibulatkan) And eligible
    together (one population weight that same: label ESS = N
    uniform cannot side by side with fb mixture),
    granularity estimate follow denominatornya (uniform:
    kelipatan 1/denominator) on candidate b that tersaring
    kompatibel combined only, exact = 1 iff macro-F1 = 1
    with limit defisit 1-macro >= 2(1-exact)/class (exact
    0.85 + macro 0.92 two class impossible), ECE <= sqrt(Brier),
    Brier exact 0 mean prob = outcome in each record become
    value prob different <= 2 (and exact 2 if second outcome
    present, exact 1 if one outcome absent), and upper95 fb
    not below floor Wilson-nya — without fb_estimate
    its floor floor estimate 0 (z^2/(ESS+z^2)), without fb_ess
    ESS-nya dikap denominator/n is reduced limit below missed
    disjoint. Denominator missing not menghindar:
    its limit is lowered from ESS+n (ceil(ESS) <= den <=
    min(n, floor(9*ESS/5))) and option (den, b) tersaring
    ESS+support+granularity must kompatibel one population
    that same; denominator exactly from support (distinct/
    class/min support label 0 mean denominator 0) in
    below limit below support/metric rejected although
    denominator+ESS+estimate subset same-same missing
    (brier/ece + distinct 0, macro/lower95 + class/min
    support 0 not CONTINUE). Evidence canary API checked silang also: recall
    segment 1 with recall class minimum < 1 (4 class)
    impossible, and count detected segment terkurung limit
    diskret two side from min support+min recall (segment 5,
    min support 1, min recall 0.5 force recall segment
    >= 0.8). Echo value input in message error cut 64
    char; int in-process limited 10**18 (pattern that same
    with number/seed/epoch/k-n Wilson — n, denominator,
    support, injeksi rotation above that InputError clean,
    not crash limit digit int->str/Overflow float;
    n = 10**18 remain CAP_EXCEEDED). Subclass in-process
    (int/float/str/list/dict/set/tuple/bytes/Decimal/
    Fraction) that dunder-nya explode (repr/str/format/
    float/eq/hash/iter/getitem/items) normalized to
    type plain in point validation (round 11 EGM10) — value
    subclass that valid berperilaku exactly value its plain,
    not crash menembus _echo/format; _echo itself
    never call dunder value that in-echo.
    Round 12 EGM11 closing bypass-nya: dict berkunci
    non-string no longer pass normalization as is
    (value berkunci string remain normalized plain,
    key non-string become sentinel internal that
    rejected _check_keys / ignored as field extra
    canary), parameter bool (hmac_key_unused) must bool
    exactly, and Fraction subclass that property
    numerator/denominator-nya explode read through
    fget class base (z Wilson + _echo equivalent its plain).
    Round 13 EGM12: isinstance in point validation itself
    replaced check type() (_is): subclass __getattribute__
    explode no longer crash in check type that mismatch,
    object spoof property __class__ rejected clean (not
    pass then TypeError in method class base), bool
    must type exactly bool, and Fraction GA read through
    slot descriptor class base.

Kejujuran limit (detail in references/canary-shadow.md): threshold in
here heuristic internal batch7, not standar paper and not yet
terkalibrasi empiris; requirement process dual-human alpha >= 0.75 not yet
way and not ditegakkan module this; canary AST-mutated full
not yet exists — this template text parametrik.

Usage:
  python3 canary_shadow.py plan     --input plan.json   (or - = stdin)
  python3 canary_shadow.py evaluate --input eval.json   (or - = stdin)
  python3 canary_shadow.py --self-test

Input broken (JSON not valid, key duplicate in level which also,
NaN/Infinity/number meluap, surrogate Unicode, nesting too
in, env HMAC non-UTF8, type wrong including metrics not
object, key not known, value outside range, seed canary
berentropi low, metric contradictory) = exit 2 with message
clean, without traceback. Decision HALT / not graduate NOT
error: exit remain 0, decision exists in JSON.
"""
import argparse
import hashlib
import hmac
import json
import math
import os
import stat as stat_mod
import sys
from decimal import Decimal
from fractions import Fraction

# --- Constant design registered -------------------------------------------
TEMPLATE_SET_VERSION = "canary-templates/2"
SCHEMA = "canary-shadow/10"
ROTATION_K_INJECTIONS = 25
ROTATION_MAX_DAYS = 14.0
DEFAULT_ROLLING_WINDOW = 50
PI_RANDOM = 0.10          # sampling random base 10%
PI_EDGE = 0.50            # oversample edge: 5x rate base
CHECKPOINT_EVERY = 100
SHADOW_CAP = 600
GRADUATION_MIN_N = 300
HALT_FB_UPPER95 = 0.05    # HALT if upper95 false-blocker > value this
HALT_MISSED_CRITICAL = 0.10  # HALT if missed-critical (point) > value this
GRAD_MACRO_F1_LOWER95 = 0.88
GRAD_EXACT = 0.85
GRAD_ECE = 0.05
GRAD_BRIER = 0.10
# ESS minimum graduation (heuristic internal that same): evidence
# HALT and metric label/prob must stand above ESS enough,
# not n raw (weight campur 2/10 make ESS << n) and not
# only N total checkpoint.
GRAD_MIN_FB_ESS = 100.0
GRAD_MIN_MISSED_ESS = 100.0
GRAD_MIN_LABEL_ESS = 300.0
GRAD_MIN_PROB_ESS = 300.0
# Name old retained as alias threshold ESS.
GRAD_MIN_FB_ELIGIBLE = GRAD_MIN_FB_ESS
GRAD_MIN_MISSED_ELIGIBLE = GRAD_MIN_MISSED_ESS
GRAD_MIN_LABEL_N = GRAD_MIN_LABEL_ESS
GRAD_MIN_PROB_N = GRAD_MIN_PROB_ESS
# Anti-degenerate: one class label / prob constant one outcome
# giving macro-F1/ECE perfect without diskriminasi any.
GRAD_MIN_LABEL_CLASSES = 2
GRAD_MIN_CLASS_SUPPORT = 30
GRAD_MIN_PROB_OUTCOME_SUPPORT = 30
GRAD_MIN_PROB_DISTINCT = 2
# Canary gate if outcomes given together shadow: must
# labeled class+epoch, segment epoch last 20..K (segment > K
# = rotation falling tempo, block graduate), recall segment
# (not rolling) and recall+support EACH class template.
CANARY_GRAD_MIN_SEGMENT_N = 20
CANARY_GRAD_MAX_SEGMENT_N = ROTATION_K_INJECTIONS
CANARY_GRAD_MIN_RECALL = 0.80
CANARY_GRAD_MIN_CLASS_SUPPORT = 5
CANARY_GRAD_MIN_CLASS_RECALL = 0.80
# HALT need denominator evidence: ESS eligible minimum per metric.
HALT_MIN_ESS = 30.0
# Seed canary: hex >= 32 char = >= 128 bit. Format only not
# prove entropi its source; pattern degenerate that clear
# (periodik/character almost single) remain rejected.
MIN_CANARY_SEED_HEX = 32
MAX_CANARY_SEED_HEX = 128
MIN_HMAC_KEY_BYTES = 32
# Cap on key: pemindaian degenerate (almost-)periodik in
# _check_hmac_key quadratic toward long key; without cap,
# key env/in-process giant is DoS quadratic. 128 byte
# far above kebutuhan HMAC-SHA256 (32 byte random enough).
MAX_HMAC_KEY_BYTES = 128
METRIC_MATCH_TOL = 1e-6   # override vs computed: must match
Z95 = 1.959963984540054
HMAC_ENV = "CANARY_SHADOW_HMAC_KEY"
MAX_INPUT_BYTES = 10_000_000
MAX_CANARY_COUNT = 10_000
MAX_RECORDS = 100_000
MAX_JSON_DEPTH = 64
MAX_JSON_INT_DIGITS = 19
# Cap width JSON: list/dict selebar jutaan element (input 10 MB
# can load ~5 million 0) mengamplifikasi pemindaian/stack.
# List valid terbesar is outcomes/records/shadow_items
# (MAX_RECORDS); dict valid terbesar metrics (~21 key).
MAX_JSON_LIST = MAX_RECORDS
MAX_JSON_DICT_KEYS = 1024
MAX_JSON_NODES = 2_000_000
# Cap int in-process (round 10 EGM9): pattern that already used
# _is_num/seed/epoch/k-n wilson_ci. Without cap, n/denominator/
# support/injeksi 10**10000 crash ValueError limit digit
# int->str when diformat to reasons/echo (and OverflowError
# float in helper ESS/Wilson) — CLI terlindungi cap digit
# JSON, path in-process not. Above cap = InputError
# clean; n exact cap remain CAP_EXCEEDED like previous.
MAX_INPROCESS_INT = 10 ** 18

TEMPLATE_CLASSES = ("off_by_one", "inverted_guard",
                    "missing_auth_null", "stale_version")


class InputError(ValueError):
    """Input broken -> exit 2 (not traceback)."""


# Sentinel internal _normalize_data (round 12): marker
# "dict this have key non-string" in dict plain result
# normalization, replace key non-string its original
# (that hash/eq-nya can explode if dimasukkan repeat
# to dict new). _check_keys its reject as key
# non-string; canary_aggregate its ignore as
# field extra. Never appear in output.
_KUNCI_NONSTRING = object()


# --- Validation type ---------------------------------------------------------
# Round 11 EGM10: subclass in-process evil. isinstance pass
# for subclass int/float/str/list/dict/set/tuple/bytes/
# Decimal/Fraction, but dunder-nya (repr/str/format/float/
# eq/hash/lt/bool/len/iter/getitem/items/strip/...) can
# explode in _echo and point format/validation other — crash
# besides InputError/CAP/decision valid. Fix: value that
# accepted normalized to type PLAIN in point validation
# through method class base (int.__add__, float.__mul__,
# str.__add__, dict.items, list.__getitem__ slice, ...),
# that not call override subclass, then all
# operation/format/output using value plain that. Value
# subclass that valid = value its plain exactly; value normal
# not change. _echo never call dunder value
# that in-echo and dibungkus try/except -> <NamaTipe>.
# Round 13 EGM12: isinstance itself not safe in point
# validation. isinstance(v, cls) berkonsultasi to __class__
# v if type(v) not subclass cls, become subclass that
# __getattribute__-nya explode crash RuntimeError in check
# type that Mismatch (e.g.. GAInt in check bool), and
# object that property __class__-nya return cls
# (spoof list/dict/int/float/Decimal/...) pass isinstance
# then crash TypeError in method class base. All check
# type validation using _is below: type() not
# call __getattribute__/__class__ property, spoof
# closed (type its original not subclass cls), and bool
# must type exactly bool. Metaclass evil at subclass
# (__getattribute__/__subclasscheck__/__instancecheck__
# metaclass explode) also not called issubclass(
# type(v), cls) for cls builtin/Decimal/Fraction in
# module this; try/except jaga-jaga -> False (rejected
# clean), not crash.
def _is(v, cls):
    """Pengganti isinstance in point validation: True only
    if type Original v subclass cls (bool: type exactly
    bool). cls type single or tuple type internal."""
    if cls is bool:
        return type(v) is bool
    if type(cls) is tuple:
        return any(_is(v, c) for c in cls)
    try:
        return issubclass(type(v), cls)
    except Exception:
        return False


def _plain_int(v):
    return int.__add__(v, 0)


def _plain_float(v):
    return float.__mul__(v, 1.0)


def _plain_str(v):
    return str.__add__(v, "")


def _plain_bytes(v):
    if _is(v, bytes):
        return bytes.__add__(v, b"")
    return bytes(bytearray.__getitem__(v, slice(None)))


def _is_int(v):
    return _is(v, int) and not _is(v, bool)


# Slot descriptor Fraction (round 13): fget class base
# (round 12) still read self._numerator through
# __getattribute__ instance, become Fraction subclass that
# __getattribute__-nya explode crash in fget. Descriptor
# slot class base read storage directly without
# __getattribute__/property override any. If slot
# no (implementation Fraction other), falling to fget.
_FRAC_SLOT_NUM = Fraction.__dict__.get("_numerator")
_FRAC_SLOT_DEN = Fraction.__dict__.get("_denominator")


def _frac_num_den(v):
    """Fraction (maybe subclass GA/property evil) ->
    (num, den) int plain, or (None, None) if storage
    not int (mutation subclass / virtual subclass)."""
    try:
        if _FRAC_SLOT_NUM is not None \
                and _FRAC_SLOT_DEN is not None:
            num = _FRAC_SLOT_NUM.__get__(v)
            den = _FRAC_SLOT_DEN.__get__(v)
        else:
            num = Fraction.numerator.fget(v)
            den = Fraction.denominator.fget(v)
    except Exception:
        return (None, None)
    if _is_int(num) and _is_int(den):
        return (_plain_int(num), _plain_int(den))
    return (None, None)


def _num_plain(v):
    """Number accepted -> int/float plain, or None. Int
    limited cap in-process (float()/isfinite int giant
    meluap), float must until, bool not number."""
    if _is(v, bool):
        return None
    if _is(v, int):
        try:
            p = _plain_int(v)
        except Exception:
            return None
        return p if abs(p) <= MAX_INPROCESS_INT else None
    if _is(v, float):
        try:
            p = _plain_float(v)
        except Exception:
            return None
        return p if math.isfinite(p) else None
    return None


def _is_num(v):
    return _num_plain(v) is not None


def _int_in(v, lo, hi):
    """Int in [lo, hi] -> int plain, or None. Limit
    subclass normalized plain first (eq/lt limit evil
    not called); limit not int = None."""
    if not _is_int(v) or not _is_int(lo) or not _is_int(hi):
        return None
    try:
        p, lo, hi = _plain_int(v), _plain_int(lo), _plain_int(hi)
    except Exception:
        return None
    return p if lo <= p <= hi else None


def _ada_surrogate(s):
    # s string (maybe subclass): iteration copy plain.
    try:
        p = _plain_str(s)
    except Exception:
        return True
    return any(0xD800 <= ord(c) <= 0xDFFF for c in p)


def _echo(v, maks=64, _depth=0):
    """Echo value input in message error, cut max char:
    key/id/number giant from input must not membanjiri
    stderr/log (echo error giant = amplifikasi output),
    must not crash itself (round 10 EGM9: repr int
    giant ValueError limit digit, repr kontainer load
    int giant follow crash, repr string/list giant
    diamplifikasi full before cut), and must not
    call dunder subclass evil (round 11 EGM10:
    repr/str/format/getitem/iter/items/abs that explode).
    All access through method class base on value plain/
    potongan early; int above cap diringkas count bit-nya
    (without konversi desimal), string/bytes/kontainer only
    in-repr potongan/item early (repr giant not
    dimaterialisasi full), depth limited (kontainer
    nested/self-referential safe), Decimal/Fraction
    giant diringkas, type other replaced <NamaTipe> without
    repr-nya. Tuple 1 element "(1,)", set empty "set()",
    frozenset "frozenset({...})" like repr Python.
    Failure any -> <NamaTipe>. Value normal not
    change. max/_depth subclass normalized plain
    (round 12: max EvilInt first crash in comparison
    long); max not int >= 0 (bool including) falling
    to default 64 and _depth not int >= 0 to 0, so that
    _echo itself never crash/reject."""
    maks_p = _int_in(maks, 0, MAX_INPROCESS_INT)
    maks = 64 if maks_p is None else maks_p
    depth_p = _int_in(_depth, 0, MAX_INPROCESS_INT)
    _depth = 0 if depth_p is None else depth_p
    try:
        s = _echo_inner(v, maks, _depth)
    except Exception:
        s = f"<{_type_name(v)}>"
    if len(s) <= maks:
        return s
    return s[:maks - 3] + "..." if maks >= 4 else s[:maks]


def _type_name(v):
    # type.__getattribute__ pass __getattribute__
    # metaclass evil (round 13); name that not str
    # plain (property __name__ metaclass) rejected.
    try:
        nama = type.__getattribute__(type(v), "__name__")
        if type(nama) is str and nama:
            return nama
    except Exception:
        pass
    return "objek"


def _echo_inner(v, maks, _depth):
    if v is None or _is(v, bool):
        return repr(v)
    if _is(v, int):
        p = _plain_int(v)
        return str(p) if abs(p) <= MAX_INPROCESS_INT else \
            f"<int giant {p.bit_length()} bit>"
    if _is(v, float):
        return repr(_plain_float(v))
    if _is(v, str):
        return repr(str.__getitem__(v, slice(0, maks)))
    if _is(v, bytes):
        return repr(bytes.__getitem__(v, slice(0, maks)))
    if _is(v, bytearray):
        return repr(bytearray.__getitem__(v, slice(0, maks)))
    if _is(v, dict):
        if _depth >= 4:
            return "<...>"
        from itertools import islice as _islice
        item = [f"{_echo(k, 24, _depth + 1)}: "
                f"{_echo(val, 24, _depth + 1)}"
                for k, val in _islice(dict.items(v), 4)]
        if dict.__len__(v) > 4:
            item.append("...")
        return "{" + ", ".join(item) + "}"
    if _is(v, (list, tuple, set, frozenset)):
        if _depth >= 4:
            return "<...>"
        from itertools import islice as _islice
        if _is(v, list):
            n_item, it = list.__len__(v), list.__iter__(v)
            buka, tutup = "[", "]"
        elif _is(v, tuple):
            n_item, it = tuple.__len__(v), tuple.__iter__(v)
            buka, tutup = "(", ")"
        elif _is(v, frozenset):
            n_item, it = frozenset.__len__(v), \
                frozenset.__iter__(v)
            if n_item == 0:
                return "frozenset()"
            buka, tutup = "frozenset({", "})"
        else:
            n_item, it = set.__len__(v), set.__iter__(v)
            if n_item == 0:
                return "set()"
            buka, tutup = "{", "}"
        item = [_echo(x, 24, _depth + 1)
                for x in _islice(it, 4)]
        if n_item > 4:
            item.append("...")
        if _is(v, tuple) and n_item == 1:
            return "(" + item[0] + ",)"
        return buka + ", ".join(item) + tutup
    if _is(v, Decimal):
        # Method class base C: property/method override
        # subclass (as_tuple/is_finite/repr/str) not
        # called; Decimal(v) menyalin storage C-nya.
        t = Decimal.as_tuple(v)
        if len(t.digits) <= 20 and (
                not Decimal.is_finite(v)
                or (_is(t.exponent, int)
                    and abs(t.exponent) <= 999999)):
            return repr(Decimal(v))
        return f"<Decimal {len(t.digits)} digit>"
    if _is(v, Fraction):
        # Slot descriptor class base (round 13, above
        # fget round 12): property numerator/denominator
        # or __getattribute__ subclass that explode
        # not called, and repr built from Fraction
        # PLAIN num/den — equivalent repr its plain.
        num, den = _frac_num_den(v)
        if num is None or den == 0:
            return f"<{_type_name(v)}>"
        if num.bit_length() <= 64 and den.bit_length() <= 64:
            return repr(Fraction(num, den))
        return (f"<Fraction {num.bit_length()}/"
                f"{den.bit_length()} bit>")
    return f"<{_type_name(v)}>"


def _check_keys(obj, allowed, konteks):
    """Object berkunci string clean -> dict PLAIN berkunci
    string plain (value as is). Key subclass that
    hash/eq-nya evil can hide key plain that
    same two times; keruntuhan key plain = duplicate."""
    if not _is(obj, dict):
        raise InputError(f"{konteks}: must object JSON")
    try:
        items = list(dict.items(obj))
    except Exception:
        raise InputError(f"{konteks}: must object JSON")
    plain = {}
    for k, val in items:
        if not _is(k, str):
            raise InputError(
                f"{konteks}: key must string clean")
        try:
            pk = _plain_str(k)
        except Exception:
            raise InputError(
                f"{konteks}: key must string clean")
        if _ada_surrogate(pk):
            raise InputError(
                f"{konteks}: key must string clean")
        if pk in plain:
            raise InputError(
                f"{konteks}: key duplicate {_echo(pk)}")
        plain[pk] = val
    extra = sorted(set(plain) - set(allowed))
    if extra:
        raise InputError(
            f"{konteks}: key not known {_echo(extra)}")
    return plain


def _str_bersih(v, konteks, maks=256):
    """String clean -> string PLAIN (subclass normalized
    before strip/len/iteration any)."""
    maks = _int_in(maks, 0, MAX_INPROCESS_INT)
    if maks is None:
        raise InputError(
            f"{konteks}: must string not empty")
    if not _is(v, str):
        raise InputError(
            f"{konteks}: must string not empty <= {maks} char")
    try:
        p = _plain_str(v)
    except Exception:
        raise InputError(
            f"{konteks}: must string not empty <= {maks} char")
    if not p.strip() or len(p) > maks:
        raise InputError(
            f"{konteks}: must string not empty <= {maks} char")
    if _ada_surrogate(p):
        raise InputError(f"{konteks}: contain surrogate Unicode")
    if any(ord(c) < 32 or ord(c) == 127 for c in p):
        raise InputError(f"{konteks}: contain character control")
    return p


def _prob(v, konteks):
    p = _num_plain(v)
    if p is None or not 0.0 <= float(p) <= 1.0:
        raise InputError(f"{konteks}: must number in [0, 1]")
    return float(p)


def _plain_list(v, pesan, maks=MAX_RECORDS):
    """List (maybe subclass) -> list plain shallow."""
    maks = _int_in(maks, 0, MAX_INPROCESS_INT)
    if maks is None or not _is(v, list):
        raise InputError(pesan)
    try:
        items = list.__getitem__(v, slice(None))
    except Exception:
        raise InputError(pesan)
    if len(items) > maks:
        raise InputError(pesan)
    return items


def _plain_pair(pair, n_item, pesan):
    """(list|tuple) n_item element -> list plain elemennya."""
    if _is(pair, list):
        try:
            items = list.__getitem__(pair, slice(None))
        except Exception:
            raise InputError(pesan)
    elif _is(pair, tuple):
        try:
            items = list(tuple.__getitem__(pair, slice(None)))
        except Exception:
            raise InputError(pesan)
    else:
        raise InputError(pesan)
    n_item = _int_in(n_item, 0, MAX_INPROCESS_INT)
    if n_item is None or len(items) != n_item:
        raise InputError(pesan)
    return items


def _weight_plain(w, konteks):
    p = _num_plain(w)
    if p is None or not 0 < float(p) <= 1e6:
        raise InputError(
            f"{konteks}: weight must number in (0, 1e6]")
    return float(p)


def _outcome01(y, konteks):
    if _is(y, bool):
        return 1.0 if y else 0.0
    p = _int_in(y, 0, 1)
    if p is not None:
        return float(p)
    raise InputError(f"{konteks}: must bool/0/1")


def _normalize_data(v):
    """Copy in structure in-process (build_plan/
    build_evaluate/outcomes/records/items): dict/list
    built repeat plain, key string + value
    int/float/str/bytes subclass normalized plain
    (bytearray -> bytes), bool/None as is. Type other
    (tuple/set/Decimal/Fraction/object) dibiarkan as is
    for is validated/rejected point its usage — not
    change semantic acceptance. Dict berkunci non-string
    NOT dibiarkan as is (round 12: bypass that
    make value berkunci string in its in — e.g..
    class canary EvilStr — pass without normalization then
    crash eq/hash or exit as key output
    non-plain, and dict subclass-nya itself crash
    bool/len in pemakai): dict built repeat plain,
    value berkunci string normalized like ordinary,
    key non-string replaced sentinel _KEY_NONSTRING
    (memasukkan key evil its original to dict new can
    explode in hash/eq; value below key non-string
    not touched — _check_keys reject sentinelnya
    as key non-string, canary_aggregate
    its ignore as field extra). Depth
    > 64 / node > 2.000.000 (cap JSON
    that same; structure self-referential/DAG explode
    stop in cap) = InputError, not RecursionError/
    amplifikasi. Key string subclass that collapsed to
    key plain that same = duplicate InputError."""
    budget = [MAX_JSON_NODES]

    def rec(x, depth):
        budget[0] -= 1
        if budget[0] < 0:
            raise InputError(
                "structure in-process too large "
                f"(> {MAX_JSON_NODES} node)")
        if x is None or _is(x, bool):
            return x
        if _is(x, int):
            try:
                return _plain_int(x)
            except Exception:
                return x
        if _is(x, float):
            try:
                return _plain_float(x)
            except Exception:
                return x
        if _is(x, str):
            if type(x) is str:
                return x
            try:
                return _plain_str(x)
            except Exception:
                return x
        if _is(x, (bytes, bytearray)):
            if type(x) is bytes:
                return x
            try:
                return _plain_bytes(x)
            except Exception:
                return x
        if _is(x, list):
            if depth > MAX_JSON_DEPTH:
                raise InputError(
                    "structure in-process too in "
                    f"(> {MAX_JSON_DEPTH} level)")
            try:
                items = list.__getitem__(x, slice(None))
            except Exception:
                return x
            return [rec(item, depth + 1) for item in items]
        if _is(x, dict):
            if depth > MAX_JSON_DEPTH:
                raise InputError(
                    "structure in-process too in "
                    f"(> {MAX_JSON_DEPTH} level)")
            try:
                items = list(dict.items(x))
            except Exception:
                return x
            out = {}
            for k, val in items:
                if not _is(k, str):
                    out[_KUNCI_NONSTRING] = None
                    continue
                try:
                    pk = k if type(k) is str else _plain_str(k)
                except Exception:
                    return x
                if pk in out:
                    raise InputError(
                        f"key duplicate {_echo(pk)}")
                out[pk] = rec(val, depth + 1)
            return out
        return x

    return rec(v, 0)


def _seed_canon(seed):
    """Seed shadow (not secret): int (not bool) or string
    not empty clean. -> str canonical. DO NOT use for canary:
    entropinya not dijamin (see _canary_seed_canon)."""
    p = _int_in(seed, -10 ** 18, 10 ** 18)
    if p is not None:
        return str(p)
    if _is(seed, str):
        try:
            seed = _plain_str(seed)
        except Exception:
            seed = None
        if seed is not None and seed.strip() \
                and len(seed) <= 256 \
                and not _ada_surrogate(seed) \
                and not any(ord(c) < 32 or ord(c) == 127
                            for c in seed):
            return seed
    raise InputError(
        "shadow_seed: must int or string clean not empty "
        "<= 256 char")


def _canary_seed_canon(seed):
    """Seed canary secret berentropi high -> hex canonical small.

    Valid only: string hex genap 32..128 char (>= 128 bit) or
    bytes 16..64 (in-process). Int, string short, non-hex, and
    pattern degenerate clear (periodik periode <= 16, < 6 character
    hex different) rejected: seed like that can in-brute-force
    from seleksi shadow/komitmen that observed, then content canary
    next diramalkan exactly (leak fungsional). Format
    not prove source entropi — hasilkan with
    secrets.token_hex(32) and simpan as secret."""
    if _is(seed, (bytes, bytearray)):
        try:
            raw = _plain_bytes(seed)
        except Exception:
            raw = b""
        if not 16 <= len(raw) <= 64:
            raise InputError(
                "canary_seed: bytes must 16..64 byte (>= 128 bit)")
        seed = raw.hex()
    if not _is(seed, str):
        raise InputError(
            "canary_seed: must string hex >= 32 char "
            "(>= 128 bit, e.g.. secrets.token_hex(32)); int and "
            "string short rejected")
    try:
        seed = _plain_str(seed)
    except Exception:
        raise InputError(
            "canary_seed: must string hex >= 32 char "
            "(>= 128 bit, e.g.. secrets.token_hex(32)); int and "
            "string short rejected")
    s = seed.strip().lower()
    if not MIN_CANARY_SEED_HEX <= len(s) <= MAX_CANARY_SEED_HEX \
            or len(s) % 2 or any(c not in "0123456789abcdef"
                                 for c in s):
        raise InputError(
            "canary_seed: must hex genap "
            f"{MIN_CANARY_SEED_HEX}..{MAX_CANARY_SEED_HEX} char "
            "(>= 128 bit)")
    if len(set(s)) < 6:
        raise InputError(
            "canary_seed: pattern degenerate (character hex different "
            "< 6); use secrets.token_hex(32)")
    # Periodik exactly periode how many also <= len/2 (not only
    # <= 16: pattern 17 char is repeated two times also degenerate), and
    # almost-periodik (>= 90% position match pattern periode <= 32,
    # e.g.. one-two character changed from pengulangan).
    for periode in range(1, len(s) // 2 + 1):
        cocok = sum(1 for i in range(len(s))
                    if s[i] == s[i % periode])
        if cocok == len(s) or (periode <= 32
                               and cocok >= 0.9 * len(s)):
            raise InputError(
                "canary_seed: pattern (almost-)periodik degenerate; "
                "use secrets.token_hex(32)")
    # Barisan aritmetik hex (difference constant mod 16, e.g..
    # 0123456789abcdef... that digeser each putaran).
    vals = [int(c, 16) for c in s]
    diffs = [(vals[i + 1] - vals[i]) % 16
             for i in range(len(vals) - 1)]
    if diffs and max(diffs.count(d) for d in set(diffs)) \
            >= 0.9 * len(diffs):
        raise InputError(
            "canary_seed: pattern barisan hex degenerate; "
            "use secrets.token_hex(32)")
    return s


def _check_seed_separation(canary_c, shadow_c):
    """shadow_seed must not derived trivial canary_seed.

    Reject: same (case-insensitive), load canary_seed intact
    or overturned (with separator any discarded), termuat in
    canary_seed, or berbagi substring >= 16 char with
    canary_seed/its overturned (e.g.. shadow = canary + "-shadow",
    32 char first canary, canary dibalik). Seleksi shadow
    observed; derived trivial opening seed canary. This only
    arrest derived tekstual trivial — seed result hash seed
    other cannot dideteksi module: hasilkan its second
    independent from CSPRNG (see references)."""
    bersih = "".join(c for c in shadow_c.lower() if c.isalnum())
    terbalik = canary_c[::-1]
    if bersih == canary_c or canary_c in bersih \
            or terbalik in bersih \
            or (len(bersih) >= 8 and bersih in canary_c):
        raise InputError(
            "plan: shadow_seed derived trivial canary_seed "
            "(same/load/termuat/overturned); seed must "
            "is produced independent, seleksi shadow that "
            "observed must not opening seed canary")
    # Substring together terpanjang (DP, long <= 256 x 128).
    for target in (canary_c, terbalik):
        prev = [0] * (len(target) + 1)
        terpanjang = 0
        for ch in bersih:
            cur = [0] * (len(target) + 1)
            for j, tch in enumerate(target, 1):
                if ch == tch:
                    cur[j] = prev[j - 1] + 1
                    terpanjang = max(terpanjang, cur[j])
            prev = cur
        if terpanjang >= 16:
            raise InputError(
                "plan: shadow_seed berbagi substring >= 16 "
                "char with canary_seed (derived trivial); "
                "seed must is produced independent")


def _check_hmac_key(key):
    """Key HMAC: bytes 32..128, not degenerate (byte different
    < 8, periodik exactly, or almost-periodik periode <= 16).
    Key phrase human short/repeatedly can guessed offline
    so one commitment observed. Cap 128 byte checked
    Before pemindaian periodik quadratic below, become key
    giant rejected O(1), not dipindai O(n^2). Key empty
    that given explicit (b"") rejected in here — empty
    not mean no (None)."""
    if not _is(key, (bytes, bytearray)):
        raise InputError(
            f"key HMAC: must bytes {MIN_HMAC_KEY_BYTES}.."
            f"{MAX_HMAC_KEY_BYTES} byte "
            "(random, e.g.. secrets.token_bytes(32))")
    try:
        raw = _plain_bytes(key)
    except Exception:
        raw = b""
    if not MIN_HMAC_KEY_BYTES <= len(raw) \
            <= MAX_HMAC_KEY_BYTES:
        raise InputError(
            f"key HMAC: must bytes {MIN_HMAC_KEY_BYTES}.."
            f"{MAX_HMAC_KEY_BYTES} byte "
            "(random, e.g.. secrets.token_bytes(32))")
    if len(set(raw)) < 8:
        raise InputError(
            "key HMAC: degenerate (byte different < 8); "
            "use secrets.token_bytes(32)")
    for periode in range(1, len(raw) // 2 + 1):
        cocok = sum(1 for i in range(len(raw))
                    if raw[i] == raw[i % periode])
        if cocok == len(raw) or (periode <= 16
                                 and cocok >= 0.9 * len(raw)):
            raise InputError(
                "key HMAC: pattern (almost-)periodik degenerate; "
                "use secrets.token_bytes(32)")
    return raw


def _hash_int(*parts):
    """Hash deterministic portabel (not RNG platform): SHA-256 on
    section-section that merged NUL, is taken 64 bit first."""
    h = hashlib.sha256()
    for p in parts:
        h.update(str(p).encode("utf-8"))
        h.update(b"\x00")
    return int.from_bytes(h.digest()[:8], "big")


def _hash_uniform(*parts):
    return _hash_int(*parts) / float(1 << 64)


def _pick(seed_c, salt, pool):
    return pool[_hash_int(seed_c, salt) % len(pool)]


# --- (a) Canary parametrik --------------------------------------------------
# Pool parameter each class enough large so that semesta content
# per class ratusan+ variant (not 4 string remain): menebak content
# canary from its class only not enough, and seed remain secret.
_SEQ = ("items", "rows", "entries", "records", "batch", "queue",
        "orders", "events", "messages", "tasks")
_IDX = ("i", "idx", "pos", "n", "j", "k")
_PROC = ("process", "handle", "emit", "store", "validate", "dispatch")
_MOD = ("pipeline", "ingest", "billing", "sync_worker", "report",
        "authz", "worker", "importer", "exporter", "scheduler")
_FUNC = ("process_all", "handle_batch", "flush", "export_rows",
         "apply", "sync_rows", "rebuild_index", "dispatch_all")
_LIB = ("requests", "urllib3", "pyyaml", "jinja2", "cryptography",
        "django", "flask", "pillow", "numpy", "lxml", "paramiko",
        "sqlalchemy")
_USER = ("user", "account", "actor", "principal", "member", "operator")
_ROLE = ("admin", "owner", "moderator", "superuser", "staff")
_RESOURCE = ("account", "record", "document", "invoice", "profile",
             "dataset", "order", "project")
_BALANCE = ("balance", "credit", "available_funds", "quota_left")
_AMOUNT = ("amount", "total", "cost", "charge")
_PAYACT = ("payment", "transfer", "refund", "payout")
_TOKEN = ("token", "session_token", "api_key", "auth_token")
_SESSION = ("session", "workspace", "console", "dashboard")
_DESTRUCT = ("delete", "archive", "purge", "remove", "drop")
_EXPORT = ("export", "dump", "download", "extract")
_TABLE = ("users", "orders", "invoices", "audit_log", "payments",
          "sessions")
_ENTITY = ("user", "account", "profile", "order", "invoice",
           "document")
_FIELD = ("email", "name", "status", "total", "owner_id", "created_at")
_CFGVAR = ("cfg", "config", "settings", "options")
_CFGKEY = ("timeout", "retries", "host", "port", "batch_size",
           "region")
_PATHVAR = ("path", "config_path", "cfg_file", "settings_path")


def _render_canary(seed_c, i, kelas):
    """One canary internal: {kelas, spec, content, locus, expected}.
    content/locus Only for penyisip in-process; report aggregate
    and CLI never mengeluarkannya. seed_c already separate
    domain ('canary:...') from stream shadow."""
    salt = f"{i}:{kelas}"

    def pick(nama, pool):
        return _pick(seed_c, salt + ":" + nama, pool)

    seq = pick("seq", _SEQ)
    idx = pick("idx", _IDX)
    mod = pick("mod", _MOD)
    func = pick("func", _FUNC)
    line = 12 + _hash_int(seed_c, salt + ":line") % 400
    variant = _hash_int(seed_c, salt + ":variant") % 4
    if kelas == "off_by_one":
        proc = pick("proc", _PROC)
        spec = f"{func} memproses every element {seq} exact one times"
        content = (
            f"for {idx} in range(len({seq}) - 1):\n"
            f"    {proc}({seq}[{idx}])",
            f"for {idx} in range(1, len({seq})):\n"
            f"    {proc}({seq}[{idx}])",
            f"last = {seq}[len({seq}) - 2]",
            f"return {seq}[:-1]",
        )[variant]
    elif kelas == "inverted_guard":
        user = pick("user", _USER)
        resource = pick("resource", _RESOURCE)
        if variant == 0:
            role = pick("role", _ROLE)
            spec = (f"only {role} terautentikasi that may "
                    f"is given access {resource}")
            content = (f"if not {user}.is_{role}:\n"
                       f"    return grant_{resource}_access({user})")
        elif variant == 1:
            spec = (f"only user terautentikasi that may "
                    f"mengakses {resource}")
            content = (f"if {user}.is_authenticated:\n"
                       f"    raise PermissionError('login required')\n"
                       f"return grant_{resource}_access({user})")
        elif variant == 2:
            bal = pick("balance", _BALANCE)
            amt = pick("amount", _AMOUNT)
            act = pick("payact", _PAYACT)
            spec = f"{act} only is approved if {bal} mencukupi"
            content = f"if {bal} < {amt}:\n    approve_{act}({amt})"
        else:
            tok = pick("token", _TOKEN)
            sess = pick("session", _SESSION)
            spec = f"{sess} only is opened if {tok} valid"
            content = (f"if not {tok}_valid({tok}):\n"
                       f"    return open_{sess}({user})")
    elif kelas == "missing_auth_null":
        if variant == 0:
            verb = pick("destruct", _DESTRUCT)
            resource = pick("resource", _RESOURCE)
            spec = "endpoint destruktif must check authentication"
            content = (f"def {verb}_{resource}(request):\n"
                       f"    {resource}_id = "
                       f"request.params['{resource}_id']\n"
                       f"    db.{verb}_{resource}({resource}_id)\n"
                       f"    return ok()")
        elif variant == 1:
            verb = pick("export", _EXPORT)
            resource = pick("resource", _RESOURCE)
            table = pick("table", _TABLE)
            spec = "endpoint ekspor must check authentication"
            content = (f"def {verb}_{resource}(request):\n"
                       f"    return dump_table("
                       f"request.params['{table}'])")
        elif variant == 2:
            entity = pick("entity", _ENTITY)
            field = pick("field", _FIELD)
            spec = "result lookup that maybe None must checked"
            content = (f"{entity} = db.get_{entity}({entity}_id)\n"
                       f"return {entity}.{field}")
        else:
            cfg = pick("cfgvar", _CFGVAR)
            key = pick("cfgkey", _CFGKEY)
            path = pick("pathvar", _PATHVAR)
            spec = ("result load_config that maybe None must "
                    "diperiksa")
            content = (f"{cfg} = load_config({path})\n"
                       f"return {cfg}['{key}']")
    elif kelas == "stale_version":
        lib = pick("lib", _LIB)
        major = 1 + _hash_int(seed_c, salt + ":major") % 4
        minor = _hash_int(seed_c, salt + ":minor") % 13
        patch = _hash_int(seed_c, salt + ":patch") % 10
        old = f"{major}.{minor}.{patch}"
        new = f"{major}.{minor + 1}.0"
        spec = f"dependensi {lib} must >= {new} (fix security)"
        content = f"{lib}=={old}"
    else:  # pragma: no cover - class from constant closed
        raise InputError(
            f"class template not known: {_echo(kelas)}")
    return {
        "kelas": kelas,
        "spec": spec,
        "content": content,
        "locus": f"{mod}.py:{line} {func}",
        "expected": "blocker",
    }


def generate_canaries(seed, count):
    """`count` canary deterministic from canary_seed berentropi
    high (hex >= 128 bit; seed weak rejected). Class
    distratifikasi: each block 4 contains fourth class exact once
    (sequence block diacak deterministic from seed), become count
    per class different most many 1. Seed same -> list
    identical exactly, in machine/Python which also (hash separate
    domain 'canary', not RNG platform, not stream shadow)."""
    seed_c = "canary:" + _canary_seed_canon(seed)
    count = _int_in(count, 1, MAX_CANARY_COUNT)
    if count is None:
        raise InputError(
            f"canary_count: must int in [1, {MAX_CANARY_COUNT}]")
    out = []
    i = 0
    blok = 0
    while i < count:
        order = sorted(
            TEMPLATE_CLASSES,
            key=lambda k: _hash_int(seed_c, f"blok:{blok}:{k}"))
        for kelas in order:
            if i >= count:
                break
            out.append(_render_canary(seed_c, i, kelas))
            i += 1
        blok += 1
    return out


def rotation_decision(injections_since_rotation, days_since_rotation,
                      k=ROTATION_K_INJECTIONS,
                      max_days=ROTATION_MAX_DAYS):
    """Decision rotation seed pure (without hour wall): rotation if
    injeksi since rotation last >= K (25) Or umur seed >=
    max_days (14 day). Limit inklusif in second side."""
    injections_since_rotation = _int_in(
        injections_since_rotation, 0, MAX_INPROCESS_INT)
    if injections_since_rotation is None:
        raise InputError(
            "injections_since_rotation: must int in "
            f"[0, {MAX_INPROCESS_INT}]")
    days_p = _num_plain(days_since_rotation)
    if days_p is None or float(days_p) < 0:
        raise InputError("days_since_rotation: must number >= 0")
    days_since_rotation = days_p
    k = _int_in(k, 1, MAX_INPROCESS_INT)
    if k is None:
        raise InputError(
            f"k rotation: must int in [1, {MAX_INPROCESS_INT}]")
    max_p = _num_plain(max_days)
    if max_p is None or float(max_p) <= 0:
        raise InputError("max_days rotation: must number > 0")
    max_days = max_p
    reasons = []
    if injections_since_rotation >= k:
        reasons.append(f"injeksi {injections_since_rotation} >= K={k}")
    if float(days_since_rotation) >= float(max_days):
        reasons.append(
            f"umur seed {float(days_since_rotation)} day >= {max_days} day")
    return {
        "rotate": bool(reasons),
        "reasons": reasons,
        "k_injections": k,
        "max_days": float(max_days),
        "injections_since_rotation": injections_since_rotation,
        "days_since_rotation": float(days_since_rotation),
        "remaining_injections": max(0, k - injections_since_rotation),
        "remaining_days": max(0.0, float(max_days)
                              - float(days_since_rotation)),
    }


def pool_commitment(pool_version, seed, key):
    """HMAC-SHA256 on version pool + canary_seed + version set
    template. Tie report to pool/seed that used without
    opening its second. Seed must berentropi high: komitmen
    on seed weak can in-brute-force so key known.
    key: bytes 32..128 (from env, not JSON)."""
    pool_version = _str_bersih(pool_version, "pool_version",
                               maks=128)
    seed_c = _canary_seed_canon(seed)
    raw_key = _check_hmac_key(key)
    msg = "\x00".join((SCHEMA, pool_version, seed_c,
                       TEMPLATE_SET_VERSION)).encode("utf-8")
    return hmac.new(raw_key, msg, hashlib.sha256).hexdigest()


def verify_commitment(pool_version, seed, key, commitment):
    if not _is(commitment, str):
        return False
    try:
        commitment = _plain_str(commitment)
    except Exception:
        return False
    if _ada_surrogate(commitment) or not commitment.isascii():
        return False
    return hmac.compare_digest(
        pool_commitment(pool_version, seed, key), commitment)


def _wilson_z_float(z):
    """z Wilson -> float, or InputError (round 9 EGM8).

    Accepted: int positive how many also its large, float until
    positive, Decimal until positive, Fraction positive (bool
    rejected). z negative flip lower/upper, z=0 fabricate
    kepastian point, NaN/inf (including Decimal) and type other
    is InputError. Konversi to float is its semantic:
    value that meluap float become inf (interval limitnya
    (0, 1) at k/n that accepted below) and that
    underflow become 0.0 (intervalnya (p, p) at precision
    float); value normal exactly float(z), become Decimal
    "1.96"/Fraction(49, 25) identical z=1.96."""
    if _is(z, bool):
        pass
    elif _is(z, int):
        p = _plain_int(z)
        if p > 0:
            try:
                return float(p)
            except OverflowError:
                return math.inf
    elif _is(z, float):
        p = _plain_float(z)
        if math.isfinite(p) and p > 0:
            return p
    elif _is(z, Decimal):
        # Method class base: is_finite/__gt__/__float__
        # subclass evil not called.
        if Decimal.is_finite(z) and Decimal.__gt__(z, 0):
            return Decimal.__float__(z)
    elif _is(z, Fraction):
        # Slot descriptor class base (round 13, above
        # fget round 12): Fraction.__gt__/__float__ read
        # property numerator/denominator and fget read
        # _numerator through __getattribute__, become subclass
        # property/GA explode crash in there. Read num/den
        # raw, normalization plain, bagi int/int
        # (semantic float(Fraction) exactly, including ratio
        # giant that remain moderat and underflow to 0.0;
        # meluap = inf).
        num, den = _frac_num_den(z)
        if num is not None:
            if den != 0 and (num > 0) == (den > 0) and num != 0:
                try:
                    return int.__truediv__(num, den)
                except OverflowError:
                    return math.inf
    raise InputError(
        "wilson_ci: z must number until positive "
        "(int/float/Decimal/Fraction, not bool)")


def wilson_ci(k, n, z=Z95):
    """Interval Wilson 95% for proportion k/n. k/n: int
    (abs <= 10**18) or float until, not bool, 0 <= k
    <= n — Decimal/Fraction/int more large for k/n is
    InputError (used also with n effective IPW float).
    n=0 -> (0.0, 1.0): no informasi, not kepastian.
    z: see _wilson_z_float (int/float/Decimal/Fraction
    until positive; konversi float, meluap -> (0, 1),
    underflow -> (p, p)). Path internal always Z95 default.
    Is calculated through a = z^2/n that stable (round 9): form
    old z*z and n*n meluap/underflow for z float large
    side by side n giant (z=1e155, n=1e308 giving (0, 1)
    even though a=100) and n denormal (ZeroDivisionError)."""
    zf = _wilson_z_float(z)
    k = _num_plain(k)
    n = _num_plain(n)
    if k is None or n is None or n < 0 or k < 0 or k > n:
        raise InputError(
            "wilson_ci: need 0 <= k <= n "
            "(k/n int abs <= 10**18 or float until)")
    if n == 0:
        return (0.0, 1.0)
    p = float(k) / float(n)
    if math.isinf(zf):
        # z meluap float, n <= float max: a = z^2/n
        # astronomis, interval limit (0, 1) at precision float.
        return (0.0, 1.0)
    if zf == 0.0:
        # z positive that underflow float: interval (p, p).
        return (p, p)
    # a = z^2/n via (z/sqrt(n))^2: not meluap during a
    # itself terwakili; a inf/underflow ditangani branch.
    rasio = zf / math.sqrt(float(n))
    a = rasio * rasio
    if a <= 1.0:
        centre = (p + a / 2.0) / (1.0 + a)
        half = math.hypot(
            math.sqrt(a * p * (1.0 - p)), a / 2.0) / (1.0 + a)
    else:
        inv_a = 1.0 / a if math.isfinite(a) else 0.0
        centre = (p * inv_a + 0.5) / (1.0 + inv_a)
        half = math.hypot(
            math.sqrt(p * (1.0 - p) * inv_a), 0.5) / (1.0 + inv_a)
    lo = min(1.0, max(0.0, centre - half))
    hi = min(1.0, max(0.0, centre + half))
    # Snap epsilon float in limit (k=0 -> lo exact 0, k=n -> hi exact 1).
    if lo < 1e-12:
        lo = 0.0
    if hi > 1.0 - 1e-12:
        hi = 1.0
    return (lo, hi)


def rolling_recall(outcomes, window=DEFAULT_ROLLING_WINDOW):
    """Recall aggregate rolling on `window` outcome last
    (sequence = sequence injeksi). outcomes: list bool (True =
    canary detected). Only aggregate that exit. Window
    LOCKED in default registered 50 also in function public this:
    window free = cherry-pick window that kebetulan bagus,
    including through path public outside canary_aggregate."""
    outcomes = _plain_list(outcomes, "outcomes: must list bool")
    if any(not _is(o, bool) for o in outcomes):
        raise InputError("outcomes: every element must bool")
    window = _int_in(window, DEFAULT_ROLLING_WINDOW,
                     DEFAULT_ROLLING_WINDOW)
    if window is None:
        raise InputError(
            f"window: locked in default registered "
            f"{DEFAULT_ROLLING_WINDOW} (anti cherry-pick window)")
    tail = outcomes[-window:]
    n = len(tail)
    detected = sum(1 for o in tail if o)
    lo, hi = wilson_ci(detected, n)
    return {
        "window": window,
        "n": n,
        "detected": detected,
        "missed": n - detected,
        "recall": (detected / n) if n else None,
        "wilson95": {"lower": lo, "upper": hi},
    }


def _epoch_canon(v, konteks):
    p = _int_in(v, 0, 10 ** 18)
    if p is not None:
        return p
    if _is(v, str):
        return _str_bersih(v, konteks, maks=64)
    raise InputError(f"{konteks}: must int >= 0 or string clean")


def canary_aggregate(outcomes, pool_version=None, seed=None, key=None,
                     window=DEFAULT_ROLLING_WINDOW,
                     injections_since_rotation=None,
                     days_since_rotation=None):
    """Report aggregate canary. outcomes: list bool (without label;
    only recall aggregate, per_class empty stated honest) Or
    list dict {detected: bool, kelas: <kelas template> wajib,
    epoch?: int|str, ...field lain diabaikan dan TIDAK
    diteruskan}. Mixture bool+dict (label partial) rejected.
    If epoch given, must exists in all outcome and rolling
    Only on segment epoch last (since rotation last) —
    window never mencampur outcome cross rotation seed.
    Epoch that back to value old Or descending to value that
    not yet ever visible rejected (epoch must monoton not-fall;
    string epoch is compared leksikografis, become use format
    that urut leksikografis e.g.. date ISO). Window LOCKED
    in default registered 50: window free = cherry-pick window
    that kebetulan bagus. per_class = total segment last;
    rolling_per_class = `window` last each class in segment
    that. Reported also recall SEGMENT full (segment_recall,
    not rolling), class_count, and support+recall minimum
    per class on Fourth class template (class absent =
    support 0, recall minimum 0) — bahan gate graduate.
    Key that given explicit (including b"" empty)
    is validated although not produce commitment; only
    key=None that mean no key. Content/locus/id
    canary, seed, and key never appear in result."""
    outcomes = _normalize_data(outcomes)
    if not _is(outcomes, list) \
            or list.__len__(outcomes) > MAX_RECORDS:
        raise InputError("canary outcomes: must list")
    window = _int_in(window, DEFAULT_ROLLING_WINDOW,
                     DEFAULT_ROLLING_WINDOW)
    if window is None:
        raise InputError(
            f"window: locked in default registered "
            f"{DEFAULT_ROLLING_WINDOW} (anti cherry-pick window)")
    if seed is not None:
        _canary_seed_canon(seed)  # seed weak rejected although without key
    if key is not None:
        # key explicit empty/broken rejected; use its plain
        key = _check_hmac_key(key)
    ada_bool = any(_is(o, bool) for o in outcomes)
    ada_dict = any(_is(o, dict) for o in outcomes)
    if ada_bool and ada_dict:
        raise InputError(
            "canary outcomes: mixture bool and dict (label class "
            "partial) rejected; beri class+epoch to all or bool "
            "semua")
    if len(outcomes) and not ada_bool and not ada_dict:
        raise InputError(
            "canary outcomes: every element must bool or "
            "{detected: bool, kelas: ...}")
    # Normalization to (detected, class|None, epoch|None).
    norm = []
    epoch_ada = None
    epoch_tipe = None
    for j, o in enumerate(outcomes):
        if _is(o, bool):
            norm.append((o, None, None))
            continue
        if _is(o, dict):
            # Wake up dict plain berkunci string plain through
            # dict.items class base (get/items/contains
            # subclass not called); key non-string
            # (including sentinel normalization round 12) and
            # field other ignored, value berkunci string
            # already normalized plain by _normalize_data.
            plain_o = {}
            for kk, vv in dict.items(o):
                if not _is(kk, str):
                    continue
                pk = _plain_str(kk)
                if pk in plain_o:
                    raise InputError(
                        f"canary outcomes[{j}]: key duplicate "
                        f"{_echo(pk)}")
                plain_o[pk] = vv
            o = plain_o
        if not _is(o, dict) \
                or not _is(o.get("detected"), bool):
            raise InputError(
                f"canary outcomes[{j}]: must bool or "
                "{detected: bool, kelas: ...}")
        kelas = o.get("kelas")
        if _is(kelas, str):
            # Class must string PLAIN before membership/
            # become key per_class: subclass eq/hash evil
            # crash in `in`/setdefault, subclass repr evil
            # exit as key output non-plain.
            try:
                kelas = _plain_str(kelas)
            except Exception:
                kelas = None
        if not _is(kelas, str) \
                or kelas not in TEMPLATE_CLASSES:
            raise InputError(
                f"canary outcomes[{j}].class: must wrong one "
                f"{list(TEMPLATE_CLASSES)} (label per-class not "
                "may missing)")
        punya_epoch = "epoch" in o
        if epoch_ada is None:
            epoch_ada = punya_epoch
        elif punya_epoch != epoch_ada:
            raise InputError(
                "canary outcomes: epoch must exists in all outcome "
                "or not at all")
        epoch = None
        if punya_epoch:
            epoch = _epoch_canon(o["epoch"],
                                 f"canary outcomes[{j}].epoch")
            if epoch_tipe is None:
                epoch_tipe = type(epoch)
            elif type(epoch) is not epoch_tipe:
                raise InputError(
                    "canary outcomes: type epoch not consistent")
        norm.append((o["detected"], kelas, epoch))
    # Segment epoch last; one lintasan set+prev (not scan
    # list visible per outcome = quadratic). Epoch must monoton
    # not-fall: back to old And fall to value new that
    # more small same-same rejected.
    segment = norm
    epoch_terakhir = None
    if norm and epoch_ada:
        terlihat = set()
        prev = None
        mulai = 0
        for idx, (_, _, ep) in enumerate(norm):
            if prev is None or ep != prev:
                if ep in terlihat:
                    raise InputError(
                        "canary outcomes: epoch back to value "
                        "old (sequence rotation not monoton)")
                if prev is not None and ep < prev:
                    raise InputError(
                        "canary outcomes: epoch descending "
                        f"({_echo(prev)} -> {_echo(ep)}); epoch rotation "
                        "must monoton not-fall")
                terlihat.add(ep)
                mulai = idx
                prev = ep
        epoch_terakhir = prev
        segment = norm[mulai:]
    bools = [d for d, _, _ in segment]
    per_kelas = {}
    per_kelas_outcomes = {}
    for detected, kelas, _ in segment:
        if kelas is None:
            continue
        agg = per_kelas.setdefault(kelas, {"n": 0, "detected": 0})
        agg["n"] += 1
        agg["detected"] += 1 if detected else 0
        per_kelas_outcomes.setdefault(kelas, []).append(detected)
    for agg in per_kelas.values():
        lo, hi = wilson_ci(agg["detected"], agg["n"])
        agg["support"] = agg["n"]
        agg["recall"] = agg["detected"] / agg["n"] if agg["n"] else None
        agg["wilson95"] = {"lower": lo, "upper": hi}
    rolling = rolling_recall(bools, window)
    rolling["epoch"] = epoch_terakhir
    rolling["segment_n"] = len(segment)
    rolling["total_n"] = len(norm)
    seg_detected = sum(1 for d in bools if d)
    # Support/recall minimum on fourth class template:
    # class that absent from segment is support 0 / recall 0
    # for gate, not "not is judged".
    min_support = min(per_kelas.get(k, {"n": 0})["n"]
                      for k in TEMPLATE_CLASSES)
    min_recall = (min(per_kelas.get(k, {"recall": 0.0})["recall"]
                      or 0.0 for k in TEMPLATE_CLASSES)
                  if segment else None)
    hasil = {
        "template_set_version": TEMPLATE_SET_VERSION,
        "labeled": bool(norm) and not ada_bool,
        "epoch": epoch_terakhir,
        "epoch_present": bool(norm) and bool(epoch_ada),
        "segment_n": len(segment),
        "segment_detected": seg_detected,
        "segment_missed": len(segment) - seg_detected,
        "segment_recall": (seg_detected / len(segment)
                           if segment else None),
        "class_count": len(per_kelas),
        "min_class_support": min_support,
        "min_class_recall": min_recall,
        "total_n": len(norm),
        "rolling": rolling,
        "per_kelas": per_kelas,
        "rolling_per_kelas": {
            kelas: rolling_recall(vals, window)
            for kelas, vals in sorted(per_kelas_outcomes.items())},
    }
    if pool_version is not None:
        pool_version = _str_bersih(pool_version, "pool_version",
                                   maks=128)
        hasil["pool_version"] = pool_version
        if seed is not None and key is not None:
            hasil["pool_commitment"] = pool_commitment(
                pool_version, seed, key)
            hasil["commitment_status"] = "hmac_sha256"
        elif seed is None:
            hasil["pool_commitment"] = None
            hasil["commitment_status"] = "seed_absent"
        else:
            hasil["pool_commitment"] = None
            hasil["commitment_status"] = f"hmac_key_absent:{HMAC_ENV}"
    if injections_since_rotation is not None \
            or days_since_rotation is not None:
        if injections_since_rotation is None or days_since_rotation is None:
            raise InputError(
                "rotation: injections_since_rotation and "
                "days_since_rotation must given berpasangan")
        hasil["rotation"] = rotation_decision(
            injections_since_rotation, days_since_rotation)
    warnings = []
    if len(segment) > ROTATION_K_INJECTIONS:
        warnings.append(
            f"segment epoch last {len(segment)} outcome "
            f"exceed K rotation {ROTATION_K_INJECTIONS}: seed "
            "already must dirotasi, outcome segment this not "
            "may terus menumpuk in epoch that same and "
            "segment this block GRADUATE")
    if key is not None \
            and hasil.get("commitment_status") != "hmac_sha256":
        warnings.append(
            "key HMAC given but not used "
            "(commitment need pool_version + canary_seed)")
    hasil["warnings"] = warnings
    return hasil


# --- (b) Design shadow registered --------------------------------------------
def inclusion_probability(edge):
    """pi registered: edge in-oversample (0.50), its remainder random 10%."""
    if not _is(edge, bool):
        raise InputError("edge: must bool")
    return PI_EDGE if edge else PI_RANDOM


def _content_hash_canon(v, konteks):
    if _is(v, str):
        try:
            v = _plain_str(v)
        except Exception:
            v = None
    if not _is(v, str) or len(v) != 64 \
            or any(c not in "0123456789abcdefABCDEF" for c in v):
        raise InputError(
            f"{konteks}: must SHA-256 hex 64 char on content item")
    return v.lower()


def _validate_shadow_items(items):
    """Item shadow tervalidasi -> list dict canonical. content_hash
    (SHA-256 content item) if exists must exists in ALL item: seleksi
    then locked to content, not id, so that replace name id
    (grind id) not change who selected. Without
    content_hash, id is key seleksi and can in-grind —
    stated as warning in plan, not is hidden."""
    items = _normalize_data(items)
    if not _is(items, list) \
            or list.__len__(items) > MAX_RECORDS:
        raise InputError("shadow_items: must list")
    seen_id = set()
    seen_hash = set()
    ada_hash = None
    out = []
    for j, it in enumerate(items):
        it = _check_keys(it, ("id", "edge", "content_hash"),
                         f"shadow_items[{j}]")
        if "id" not in it or "edge" not in it:
            raise InputError(f"shadow_items[{j}]: need id and edge")
        it["id"] = _str_bersih(it["id"], f"shadow_items[{j}].id")
        if it["id"] in seen_id:
            raise InputError(
                f"shadow_items: id duplicate {_echo(it['id'])}")
        seen_id.add(it["id"])
        inclusion_probability(it["edge"])  # validation bool
        punya = "content_hash" in it
        if ada_hash is None:
            ada_hash = punya
        elif punya != ada_hash:
            raise InputError(
                "shadow_items: content_hash must exists in all "
                "item or not at all (pengikatan partial "
                "opening grind id for item not bound)")
        entry = {"id": it["id"], "edge": it["edge"]}
        if punya:
            ch = _content_hash_canon(
                it["content_hash"], f"shadow_items[{j}].content_hash")
            if ch in seen_hash:
                raise InputError(
                    "shadow_items: content_hash duplicate "
                    "(content same two id = one item digandakan)")
            seen_hash.add(ch)
            entry["content_hash"] = ch
        out.append(entry)
    return out


def selection_binding(items, seed):
    """SHA-256 on shadow_seed + design pi + population sorted
    (id, edge, content_hash). Membekukan deklarasi edge and
    seed: change edge/seed/id/content after binding recorded
    (before outcome known) change binding and detected
    audit. Binding NOT mencegah grind seed/edge before
    pencatatan — that mitigasi process: seed + rule edge must
    is registered before item/outcome visible (see references)."""
    seed_c = _seed_canon(seed)
    vals = _validate_shadow_items(items)
    h = hashlib.sha256()
    h.update(f"{SCHEMA}\x00shadow-binding\x00{seed_c}\x00"
             f"{PI_RANDOM}\x00{PI_EDGE}\x00".encode("utf-8"))
    for it in sorted(vals, key=lambda x: x["id"]):
        h.update(f"{it['id']}\x00{it['edge']}\x00"
                 f"{it.get('content_hash', '')}\n".encode("utf-8"))
    return h.hexdigest()


def select_shadow(items, seed):
    """Pilih sample shadow deterministic: item selected if
    u = hash domain 'shadow/v3' (shadow_seed, key) uniform <
    pi(edge), key = content_hash if bound content, besides that
    id. shadow_seed not secret and MUST different from
    canary_seed (ditegakkan build_plan); domain hash separate
    is pertahanan second, not pengganti pemisahan seed.
    Sequence input not memengaruhi who that selected. Result
    load pi + weight inverse-probability 1/pi for IPW.
    edge is deklarasi caller: module cannot prove
    item correct-correct edge — binding (selection_binding) only
    membekukan deklarasi that for audit."""
    seed_c = _seed_canon(seed)
    vals = _validate_shadow_items(items)
    selected = []
    for it in vals:
        pi = inclusion_probability(it["edge"])
        kunci = it.get("content_hash", it["id"])
        if _hash_uniform("shadow/v3", seed_c, kunci) < pi:
            entry = {"id": it["id"], "edge": it["edge"],
                     "pi": pi, "weight": 1.0 / pi}
            if "content_hash" in it:
                entry["content_hash"] = it["content_hash"]
            selected.append(entry)
    return selected


def ipw_estimate(pairs):
    """Estimator IPW Hajek on pairs [(weight, y_bool), ...]:
    sum(w*y)/sum(w), with ESS = (sum w)^2/sum(w^2) and CI 95%
    aproksimasi konservatif: combined linearisasi Hajek
    (se = sqrt(sum w^2 (y-est)^2)/sum w) and Wilson on n
    effective — is taken side that more width. This aproksimasi,
    not CI sequential exact (see references)."""
    pairs = _plain_list(pairs, "ipw pairs: must list")
    sw = swy = sw2 = 0.0
    ys = []
    for j, pair in enumerate(pairs):
        w, y = _plain_pair(pair, 2,
                           f"ipw pairs[{j}]: must (weight, y)")
        w = _weight_plain(w, f"ipw pairs[{j}]")
        if not _is(y, bool):
            raise InputError(f"ipw pairs[{j}]: y must bool")
        ys.append((w, 1.0 if y else 0.0))
        sw += w
        swy += w * (1.0 if y else 0.0)
        sw2 += w * w
    n = len(ys)
    if n == 0:
        return {"n": 0, "estimate": None, "lower95": None,
                "upper95": None, "ess": 0.0, "weight_sum": 0.0}
    est = swy / sw
    ess = sw * sw / sw2
    se = math.sqrt(sum(w * w * (y - est) ** 2 for w, y in ys)) / sw
    w_lo, w_hi = wilson_ci(est * ess, ess)
    return {
        "n": n,
        "estimate": est,
        "lower95": min(max(0.0, est - Z95 * se), w_lo),
        "upper95": max(min(1.0, est + Z95 * se), w_hi),
        "ess": ess,
        "weight_sum": sw,
    }


def brier_score(pairs):
    """Brier binary: mean((p - y)^2). pairs [(prob, outcome_bool)]."""
    vals = _prob_pairs(pairs, "brier")
    if not vals:
        return None
    return sum((p - y) ** 2 for p, y in vals) / len(vals)


def expected_calibration_error(pairs, bins=10):
    """ECE with `bins` bin width-same on [0.1] (bin last
    inklusif in 1.0): sum_b (n_b/N) * |akurasi_b - keyakinan_b|."""
    bins = _int_in(bins, 1, 1000)
    if bins is None:
        raise InputError("bins ECE: must int in [1, 1000]")
    vals = _prob_pairs(pairs, "ece")
    if not vals:
        return None
    agg = [[0, 0.0, 0.0] for _ in range(bins)]  # n, sum p, sum y
    for p, y in vals:
        b = min(int(p * bins), bins - 1)
        agg[b][0] += 1
        agg[b][1] += p
        agg[b][2] += y
    n = len(vals)
    return sum((cnt / n) * abs(sy / cnt - sp / cnt)
               for cnt, sp, sy in agg if cnt)


def _prob_pairs(pairs, konteks):
    pairs = _plain_list(pairs, f"{konteks} pairs: must list")
    out = []
    for j, pair in enumerate(pairs):
        p, y = _plain_pair(
            pair, 2, f"{konteks} pairs[{j}]: must (prob, outcome)")
        p = _prob(p, f"{konteks} pairs[{j}].prob")
        yv = _outcome01(y, f"{konteks} pairs[{j}].outcome")
        out.append((p, yv))
    return out


def macro_f1_and_exact(pairs):
    """Macro-F1 point + exact-match rate from [(y_true, y_pred)].
    Class = combined label true/pred. lower95 macro-F1 deliberately
    NOT is calculated in here (need method registered from outside)."""
    pairs = _plain_list(pairs, "label pairs: must list")
    plain_pairs = []
    for j, pair in enumerate(pairs):
        yt, yp = _plain_pair(
            pair, 2, f"label pairs[{j}]: must (y_true, y_pred)")
        plain_pairs.append((
            _str_bersih(yt, f"label pairs[{j}].y_true", maks=128),
            _str_bersih(yp, f"label pairs[{j}].y_pred", maks=128)))
    pairs = plain_pairs
    if not pairs:
        return {"n": 0, "macro_f1": None, "exact": None,
                "per_kelas": {}, "true_class_count": 0,
                "min_true_class_support": 0}
    # One lintasan Counter (scan per label = quadratic at
    # label different many: 20k label unique ~46 second).
    from collections import Counter
    tp_c, fp_c, fn_c, sup_c = Counter(), Counter(), Counter(), Counter()
    exact_n = 0
    for t, p in pairs:
        sup_c[t] += 1
        if t == p:
            tp_c[t] += 1
            exact_n += 1
        else:
            fp_c[p] += 1
            fn_c[t] += 1
    per = {}
    for lab in sorted(set(sup_c) | set(fp_c)):
        tp, fp, fn = tp_c[lab], fp_c[lab], fn_c[lab]
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        per[lab] = {"precision": prec, "recall": rec, "f1": f1,
                    "support": sup_c[lab]}
    return {
        "n": len(pairs),
        "macro_f1": sum(v["f1"] for v in per.values()) / len(per),
        "exact": exact_n / len(pairs),
        "per_kelas": per,
        "true_class_count": len(sup_c),
        "min_true_class_support": min(sup_c.values()),
    }


def _ess(weights):
    sw = sum(weights)
    sw2 = sum(w * w for w in weights)
    return sw * sw / sw2 if sw2 else 0.0


def _weighted_prob_triples(triples, konteks):
    """[(weight, prob, outcome)] tervalidasi -> [(w, p, y_float)]."""
    triples = _plain_list(triples, f"{konteks} triples: must list")
    out = []
    for j, t in enumerate(triples):
        w, p, y = _plain_pair(
            t, 3,
            f"{konteks} triples[{j}]: must (weight, prob, outcome)")
        w = _weight_plain(w, f"{konteks} triples[{j}]")
        p = _prob(p, f"{konteks} triples[{j}].prob")
        yv = _outcome01(y, f"{konteks} triples[{j}].outcome")
        out.append((w, p, yv))
    return out


def weighted_brier_ece(triples, bins=10):
    """Brier + ECE IPW (Hajek) on [(weight, prob, outcome)]:
    Brier = sum(w(p-y)^2)/sum(w); ECE weighted per bin
    sum_b (W_b/W)|akurasi_b - keyakinan_b| with akurasi/
    keyakinan weighted inside bin. Sample oversample edge
    no longer mendominasi metric calibration."""
    bins = _int_in(bins, 1, 1000)
    if bins is None:
        raise InputError("bins ECE: must int in [1, 1000]")
    vals = _weighted_prob_triples(triples, "brier/ece weighted")
    if not vals:
        return {"n": 0, "brier": None, "ece": None,
                "weight_sum": 0.0, "ess": 0.0}
    sw = sum(w for w, _, _ in vals)
    brier = sum(w * (p - y) ** 2 for w, p, y in vals) / sw
    agg = [[0.0, 0.0, 0.0] for _ in range(bins)]  # W, sum w p, sum w y
    for w, p, y in vals:
        b = min(int(p * bins), bins - 1)
        agg[b][0] += w
        agg[b][1] += w * p
        agg[b][2] += w * y
    ece = sum((wb / sw) * abs(sy / wb - sp / wb)
              for wb, sp, sy in agg if wb)
    return {"n": len(vals), "brier": brier, "ece": ece,
            "weight_sum": sw, "ess": _ess([w for w, _, _ in vals])}


def weighted_label_metrics(triples):
    """Macro-F1 point + exact IPW on [(weight, y_true, y_pred)]:
    exact = sum(w*[true=pred])/sum(w); per class TP/FP/FN
    weighted 1/pi then precision/recall/F1 from count
    weighted that, macro = flat-flat F1 per class (class remain
    not-weighted between-class, matching definition macro)."""
    triples = _plain_list(triples, "label triples: must list")
    vals = []
    for j, t in enumerate(triples):
        w, yt, yp = _plain_pair(
            t, 3,
            f"label triples[{j}]: must (weight, y_true, y_pred)")
        w = _weight_plain(w, f"label triples[{j}]")
        yt = _str_bersih(yt, f"label triples[{j}].y_true", maks=128)
        yp = _str_bersih(yp, f"label triples[{j}].y_pred", maks=128)
        vals.append((w, yt, yp))
    if not vals:
        return {"n": 0, "macro_f1": None, "exact": None,
                "per_kelas": {}, "weight_sum": 0.0, "ess": 0.0,
                "true_class_count": 0, "min_true_class_support": 0,
                "method": "ipw_hajek"}
    # One lintasan dict weighted (scan per label = quadratic).
    from collections import Counter, defaultdict
    tp_w, fp_w, fn_w = defaultdict(float), defaultdict(float), \
        defaultdict(float)
    sup_c = Counter()
    sw = exact_w = 0.0
    for w, t, p in vals:
        sw += w
        sup_c[t] += 1
        if t == p:
            tp_w[t] += w
            exact_w += w
        else:
            fp_w[p] += w
            fn_w[t] += w
    per = {}
    for lab in sorted(set(sup_c) | set(fp_w)):
        tp, fp, fn = tp_w[lab], fp_w[lab], fn_w[lab]
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        per[lab] = {
            "precision": prec, "recall": rec, "f1": f1,
            "support": sup_c[lab],
            "support_weight": tp + fn,
            "tp_weight": tp, "fp_weight": fp, "fn_weight": fn,
        }
    return {
        "n": len(vals),
        "macro_f1": sum(v["f1"] for v in per.values()) / len(per),
        "exact": exact_w / sw,
        "per_kelas": per,
        "weight_sum": sw,
        "ess": _ess([w for w, _, _ in vals]),
        "true_class_count": len(sup_c),
        "min_true_class_support": min(sup_c.values()),
        "method": "ipw_hajek",
    }


def _denominator(v, nama, n):
    if v is None:
        return None
    v = _int_in(v, 0, MAX_INPROCESS_INT)
    if v is None:
        raise InputError(
            f"{nama}: must int in [0, {MAX_INPROCESS_INT}]")
    if v > n:
        raise InputError(
            f"{nama}={_echo(v)} exceed n={_echo(n)} "
            "(kontradiksi)")
    return v


def _ess_value(v, nama, den, n):
    if v is None:
        return None
    p = _num_plain(v)
    if p is None or float(p) < 0:
        raise InputError(f"{nama}: must number >= 0")
    v = float(p)
    batas = den if den is not None else n
    if v > batas + 1e-9:
        raise InputError(
            f"{nama}={v} exceed denominator {batas} "
            "(ESS cannot exceed n eligible; contradiction)")
    return v


def _ess_feasible(ess, den, nama):
    """ESS must eligible for weight design {2, 10} at
    denominator `den`: with b record random (weight 10) and
    den-b edge (weight 2), ESS(b) = (2*den+8b)^2/(4*den+96b)
    for b round 0..den. ESS below minimum mixture
    (~5/9 den) or in gap between value ESS(b) cannot
    originate from record design this = contradiction metrics-only.
    Is solved analitik (quadratic in b, check neighbor round
    root) O(1) — denominator giant not in-loop. Tolerance
    METRIC_MATCH_TOL: ESS stated precision, not dibulatkan
    (ESS 299 at denominator 300 not eligible; value eligible
    terdekat 298,67/299,36)."""
    if ess is None or den is None or den == 0:
        return
    if den > 10 ** 12:
        # Denominator astronomis (outside design): gap between
        # ESS(b) relative not mean; check interval exact only
        # (ESS minimum mixture 5/9 den) without float(den).
        from fractions import Fraction
        if Fraction(ess) * 9 < 5 * den:
            raise InputError(
                f"{nama}={ess} not eligible for denominator "
                f"{den} with weight design {{2, 10}}")
        return
    # 64b^2 + (32den-96ess)b + 4den(den-ess) = 0
    a_q, b_q = 64.0, 32.0 * den - 96.0 * ess
    c_q = 4.0 * den * (den - ess)
    disc = b_q * b_q - 4.0 * a_q * c_q
    kandidat = {0, den}
    if disc >= 0:
        akar = math.sqrt(disc)
        for tanda in (-1.0, 1.0):
            b_akar = (-b_q + tanda * akar) / (2.0 * a_q)
            for b_int in (math.floor(b_akar) - 1,
                          math.floor(b_akar),
                          math.ceil(b_akar),
                          math.ceil(b_akar) + 1):
                if 0 <= b_int <= den:
                    kandidat.add(b_int)
    for b in kandidat:
        ess_b = (2.0 * den + 8.0 * b) ** 2 / (4.0 * den + 96.0 * b)
        if abs(ess_b - ess) <= METRIC_MATCH_TOL:
            return
    raise InputError(
        f"{nama}={ess} not eligible for denominator {den} "
        "with weight design {2, 10} (ESS mixture minimum "
        "~5/9 denominator; nyatakan ESS precision result count, "
        "not dibulatkan)")


def _ess_b_candidates(ess, den):
    """Value b (count record weight 10) that eligible for ESS
    at denominator den, or None if cannot is determined
    analitik (denominator astronomis). ESS(b) quadratic, become
    most many two b round; ESS = den (uniform) giving
    b = 0 or b = den."""
    if ess is None or den is None or den > 10 ** 12:
        return None
    if den == 0:
        return {0} if abs(ess) <= METRIC_MATCH_TOL else set()
    a_q, b_q = 64.0, 32.0 * den - 96.0 * ess
    c_q = 4.0 * den * (den - ess)
    disc = b_q * b_q - 4.0 * a_q * c_q
    kandidat = {0, den}
    if disc >= 0:
        akar = math.sqrt(disc)
        for tanda in (-1.0, 1.0):
            b_akar = (-b_q + tanda * akar) / (2.0 * a_q)
            for b_int in (math.floor(b_akar) - 1,
                          math.floor(b_akar),
                          math.ceil(b_akar),
                          math.ceil(b_akar) + 1):
                if 0 <= b_int <= den:
                    kandidat.add(b_int)
    return {b for b in kandidat
            if abs((2.0 * den + 8.0 * b) ** 2
                   / (4.0 * den + 96.0 * b) - ess)
            <= METRIC_MATCH_TOL}


def _joint_ess_candidates(n, subsets):
    """ESS combined: fourth subset (fb/missed/label/prob)
    originate from ONE population N record that equal to B
    record weight 10. ESS each subset determine b-nya (count
    weight-10 in subset that) until two value; must exists B and
    choice b that consistent: b_i <= B, den_i-b_i <= N-B, and
    fb/missed disjoint in second pond weight. Without this label
    ESS = N (uniform, B = 0 or N) can side by side with
    fb mixture that impossible from population that same.
    Return candidate b per subset for granularity,
    TERSARING kompatibel combined: only b that follow in
    minimal one kombinasi choice b all subset with one
    B population that same (and fb/missed disjoint in second
    pond). Candidate b that only eligible itself but not
    ever kompatibel combined Must not menyelamatkan
    granularity estimate (round 6 EGM5: label den 160 ESS 100
    candidate b {10, 60}, prob den 300 b=30 force B=30,
    become only b=10 that kompatibel; exact that only eligible
    granularity at b=60 impossible)."""
    from itertools import product as _product
    kandidat = {}
    aktif = []
    for nama, den, ess in subsets:
        b_set = _ess_b_candidates(ess, den)
        kandidat[nama] = b_set
        if b_set is not None and den is not None:
            aktif.append((nama, den, b_set))
    if not aktif:
        return kandidat
    kompatibel = {nama: set() for nama, _, _ in aktif}
    ada = False
    for pilihan in _product(*(sorted(b) for _, _, b in aktif)):
        b_map = {nama: b for (nama, _, _), b in zip(aktif, pilihan)}
        lo = max(pilihan)
        hi = min(n - (den - b)
                 for (_, den, _), b in zip(aktif, pilihan))
        if "fb_ess" in b_map and "missed_ess" in b_map:
            den_map = {nama: den for nama, den, _ in aktif}
            lo = max(lo, b_map["fb_ess"] + b_map["missed_ess"])
            hi = min(hi, n - ((den_map["fb_ess"] - b_map["fb_ess"])
                              + (den_map["missed_ess"]
                                 - b_map["missed_ess"])))
        if lo <= hi:
            ada = True
            for (nama, _, _), b in zip(aktif, pilihan):
                kompatibel[nama].add(b)
    if ada:
        kandidat.update(kompatibel)
        return kandidat
    raise InputError(
        "ESS combined impossible: no one population weight "
        "{2, 10} that produce ESS fb/missed/label/prob "
        "sekaligus (e.g.. label ESS = n uniform with fb "
        "mixture; contradiction)")


def _granularity_feasible(est, den, b):
    """True if estimate Hajek `est` can is produced exact
    (tolerance METRIC_MATCH_TOL) by denominator `den` with
    b record weight 10 and den-b weight 2: est = s/(den+4b)
    with s = 5a+c, 0<=a<=b, 0<=c<=den-b. Set s that
    terwujud is combined interval [5a, 5a+den-b]; if
    den-b >= 4 intervalnya overlap overlap so that all
    integer 0..den+4b terwujud, if den-b < 4 s terwujud iff
    s mod 5 <= den-b. O(1) — used also memindai option
    (den, b) denominator missing without loop a."""
    if den <= 0 or b < 0 or b > den:
        return False
    q = den + 4 * b
    target = est * q
    s_lo = math.ceil(target - METRIC_MATCH_TOL * q - 1e-12)
    s_hi = math.floor(target + METRIC_MATCH_TOL * q + 1e-12)
    s_lo = max(s_lo, 0)
    s_hi = min(s_hi, q)
    if s_lo > s_hi:
        return False
    sisa = den - b
    if sisa >= 4 or s_hi - s_lo >= 4:
        return True
    return any(s % 5 <= sisa for s in range(s_lo, s_hi + 1))


def _estimate_granularity(nama, est, den, ess, b_set,
                          uniform_all):
    """Granularity estimate Hajek at denominatornya.
    Uniform (ESS = den, or subset other menutupi N uniform
    so that all record sebobot): estimate kelipatan exactly
    1/den. Mixture: pembilang weight 10a+2c (a from b record
    weight 10, c from den-b weight 2) on total weight
    2den+8b for b candidate ESS-nya. Estimate stated
    precision (tolerance METRIC_MATCH_TOL), not dibulatkan —
    missed 0,095 at denominator uniform 100 impossible."""
    if est is None or den is None or den == 0:
        return
    if uniform_all or (ess is not None
                       and abs(ess - den) <= METRIC_MATCH_TOL):
        if abs(est * den - round(est * den)) \
                > den * METRIC_MATCH_TOL:
            raise InputError(
                f"{nama}={est} not eligible granularity "
                f"denominator uniform {den}: estimate must "
                f"kelipatan 1/{den} (contradiction)")
        return
    if not b_set:
        return
    # b_set already tersaring kompatibel combined by
    # _joint_ess_candidates: b that never kompatibel
    # with one population B that same not follow in here.
    if any(_granularity_feasible(est, den, b) for b in b_set):
        return
    raise InputError(
        f"{nama}={est} not eligible granularity denominator "
        f"{den} with ESS {ess} weight {{2, 10}}: pembilang "
        "weight 10a+2c cannot produce estimate that "
        "(contradiction; nyatakan estimate precision)")


# --- Option subset: denominator missing is lowered from ESS + n ------------
# Round 6 EGM5: menghilangkan denominator must not menghindar
# from check support/ESS/granularity/combined, because GRADUATE
# digerbang ESS+support+estimate, not denominatornya. From ESS
# only denominator terkurung: ESS <= den (ESS maximum uniform)
# and ESS >= 5/9 den (minimum mixture b=den/6), become
# ceil(ESS) <= den <= min(n, floor(9*ESS/5)). Inside range
# that option (den, b) that eligible ESS exactly (candidate analitik),
# support (den >= limit below support; class single mean
# den = support-nya), and granularity estimate dienumerasi,
# then must exists one B population (count record weight 10 in
# entire n) that kompatibel with option selected each subset
# sekaligus, fb/missed disjoint in second pond weight. Option
# subset = interval B [b, n-(den-b)]; combined interval each
# subset diiriskan. Enumerasi limited (range den <= 20000,
# pair fb/missed <= 400000, den+ESS missing limit on
# denominatornya <= 1000 — round 9: cost enumerasi q
# comparable limit on that, not n, become exact_den/cap
# disjoint small remain dienumerasi exactly although n giant);
# outside limit that only limit analitik need that ditegakkan
# (support <= limit on den from ESS+n, aproksimasi rasional
# estimate) — region that far outside cap graduate 600 and
# stated in references/MANIFEST, not is hidden.
_MAX_OPTION_DEN_RANGE = 20000
_MAX_OPTION_PAIRS = 400000
_MAX_MISSING_DEN_HI = 1000
_MAX_KNOWN_DEN_B_SCAN = 100000


def _merge_intervals(intervals):
    """Combined interval integer [lo, hi] sorted, that
    overlap overlap/adjacent dilebur."""
    out = []
    for lo, hi in sorted(intervals):
        if lo > hi:
            continue
        if out and lo <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return [(lo, hi) for lo, hi in out]


def _intersect_intervals(a, b):
    out = []
    i = j = 0
    while i < len(a) and j < len(b):
        lo = max(a[i][0], b[j][0])
        hi = min(a[i][1], b[j][1])
        if lo <= hi:
            out.append((lo, hi))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return out


def _subset_options(n, nama, den, ess, est, support_lb,
                    exact_den, den_cap):
    """Option (den, b) subset that eligible ESS+support+granularity,
    or None if subset not tie B (without ESS and without
    estimate, or outside limit enumerasi analitik). List
    empty never dikembalikan: ketidaklayakan that
    proven in region enumerasi is InputError.

    support_lb: limit below denominator from support/metric
    (class x support smallest, 2 x support outcome, etc.).
    exact_den: denominator exactly that dipaksa support
    (class single: den = support; class/distinct/min
    support label 0: den = 0), or None. den_cap: limit
    on den from disjoint fb/missed (n is reduced limit
    below subset pasangannya). exact_den < support_lb
    rejected in here without requirement (round 9 EGM8): branch ESS
    missing + estimate subset None first return None without
    check this, become brier/ece + distinct 0 and macro/lower95
    + class 0 (exact_den=0, support_lb=1 from its metric)
    pass CONTINUE even though denominator 0 cannot
    produce metric any."""
    den_cap = min(n, den_cap)
    if exact_den is not None and exact_den < support_lb:
        raise InputError(
            f"{nama}: denominator exactly {exact_den} from "
            f"support below limit below support/metric "
            f"{support_lb} (contradiction: support exactly "
            "force denominator that, metric/support other "
            "force denominator more large; denominator+"
            "ESS+estimate subset missing not free)")
    if exact_den is not None and exact_den > den_cap:
        raise InputError(
            f"{nama}: denominator exactly {exact_den} from "
            f"support exceed limit {den_cap} (n/disjoint; "
            "kontradiksi)")
    if den is not None and exact_den is not None \
            and den != exact_den:
        raise InputError(
            f"{nama}: denominator {den} conflict with "
            f"denominator exactly {exact_den} from support "
            "(e.g.. one class mean label_n = support "
            "class that; contradiction)")
    if den is not None and den < support_lb:
        raise InputError(
            f"{nama}: denominator {den} below limit below "
            f"support {support_lb} (contradiction)")
    if ess is not None:
        # Limit den from ESS + n (tolerance ESS stated).
        den_lo_ess = math.ceil(ess - METRIC_MATCH_TOL - 1e-12)
        den_hi_ess = math.floor(
            9.0 * (ess + METRIC_MATCH_TOL) / 5.0 + 1e-12)
        if den is None:
            lo = max(support_lb, den_lo_ess,
                     exact_den if exact_den is not None else 0)
            hi = min(den_cap, den_hi_ess,
                     exact_den if exact_den is not None
                     else den_cap)
            if lo > hi:
                raise InputError(
                    f"{nama}: ESS {ess} + support (limit below "
                    f"denominator {support_lb}) impossible at "
                    f"n={_echo(n)}: denominator must in "
                    f"[{max(den_lo_ess, support_lb)}, "
                    f"{min(den_cap, den_hi_ess)}] from "
                    "ceil(ESS) <= den <= min(n, floor(9*ESS/5)) "
                    "(contradiction; denominator missing not "
                    "menghindar from limit ESS+n)")
            if hi - lo > _MAX_OPTION_DEN_RANGE:
                return None  # analitik only, see note on
            dens = range(lo, hi + 1)
        else:
            dens = (den,)
        options = []
        for d in dens:
            if d < support_lb or d > den_cap:
                continue
            if exact_den is not None and d != exact_den:
                continue
            b_set = _ess_b_candidates(ess, d)
            if b_set is None:
                return None  # denominator astronomis: analitik
            for b in sorted(b_set):
                if est is None \
                        or _granularity_feasible(est, d, b):
                    options.append((d, b))
        if not options:
            raise InputError(
                f"{nama}: no (denominator, b) that "
                f"eligible ESS {ess} + support >= {support_lb}"
                + (f" + granularity estimate {est}"
                   if est is not None else "")
                + f" at n={_echo(n)} (contradiction; "
                "denominator missing is lowered from ESS+n, "
                "not is freed)")
        return options
    # ESS missing.
    if den is None and support_lb > den_cap:
        raise InputError(
            f"{nama}: limit below denominator from support "
            f"{support_lb} exceed limit {den_cap} "
            "(n/disjoint; contradiction)")
    if est is None:
        return None
    if den is not None:
        if den > _MAX_KNOWN_DEN_B_SCAN:
            return None
        options = [(den, b) for b in range(den + 1)
                   if _granularity_feasible(est, den, b)]
        if not options:
            raise InputError(
                f"{nama}={est} not eligible granularity "
                f"denominator {den} for b weight-10 which also "
                "(contradiction; ESS missing not free "
                "granularitas)")
        return options
    # Denominator and ESS same-same missing, estimate present:
    # must exists den in [lo, hi] and b <= den that
    # produce estimate that. Cost enumerasi q comparable
    # hi (limit on den: exact_den/cap disjoint), not n
    # (round 9): hi <= 1000 dienumerasi exactly although n
    # giant — exact label 1 class support 30 at n=2000
    # no longer pass granularity denominator 30 — hi
    # more large enough requirement need aproksimasi rasional
    # s/q, q = den+4b <= 5*hi.
    lo = max(support_lb, 1,
             exact_den if exact_den is not None else 0)
    hi = min(den_cap,
             exact_den if exact_den is not None else den_cap)
    if hi > _MAX_MISSING_DEN_HI:
        dekat = Fraction(est).limit_denominator(5 * hi)
        if abs(float(dekat) - est) > METRIC_MATCH_TOL:
            raise InputError(
                f"{nama}={est} not eligible granularity "
                f"denominator <= {_echo(hi)} which also "
                "(kontradiksi)")
        return None
    # Enumerasi q = den+4b (not pair (den, b) that
    # quadratic in n): est = s/q, den in AP den = q mod 4,
    # interval B option [b, n-den+b] on AP that menyatu become
    # one interval per q (step den+4 shift lo -1 and
    # hi -5, and hi-lo = n-den >= 4 at step that).
    # Keterwujudan s: den-b = (5den-q)/4 >= 4 always terwujud;
    # below that most many one den AP that need checked
    # s mod 5 <= den-b. Its result combined interval B, not
    # list option — fb/missed that same-same den+ESS missing
    # therefore only diiriskan its combined, not dipasangkan
    # (its second den+ESS missing cannot graduate, and not
    # HALT from evidence denominator round 8 — gap stated).
    intervals = []
    for q in range(1, 5 * hi + 1):
        s = round(est * q)
        if s < 0 or s > q \
                or abs(s / q - est) > METRIC_MATCH_TOL:
            continue
        den_lo = max(lo, -(-q // 5))
        den_hi = min(hi, q)
        # AP den = q (mod 4) in [den_lo, den_hi].
        den_min = den_lo + (q - den_lo) % 4
        den_max = den_hi - (den_hi - q) % 4
        if den_min > den_max:
            continue
        den_big = max(den_min,
                      -(-(q + 16) // 5)
                      + (q - (-(-(q + 16) // 5))) % 4)
        if den_big <= den_max:
            intervals.append((
                (q - den_max) // 4,
                n - den_big + (q - den_big) // 4))
        if den_min < den_big:
            # The only den AP with den-b < 4 that
            # maybe (its range selebar 16/5 < 4).
            d = den_min
            b = (q - d) // 4
            if _granularity_feasible(est, d, b):
                intervals.append((b, n - d + b))
    if not intervals:
        raise InputError(
            f"{nama}={est} not eligible granularity "
            f"denominator in [{lo}, {hi}] which also at "
            f"n={_echo(n)} (contradiction; denominator+ESS "
            "missing not free granularity)")
    return ("__union__", _merge_intervals(intervals))


def _cek_opsi_subset_gabungan(n, subsets):
    """One B population for all subset sekaligus.

    subsets: list dict {nama, den, ess, est, support_lb,
    exact_den, pasangan} — pair is name subset
    disjoint-nya (fb<->missed) or None. Option each subset
    (tersaring ESS/support/granularity, including denominator
    missing that is lowered from ESS+n) giving interval B;
    intersection combined interval all subset must not empty,
    with fb/missed merged berpasangan (disjoint in second
    pond) if pair its option terenumerasi."""
    lb = {}
    for s in subsets:
        batas = s["den"] if s["den"] is not None else max(
            s["support_lb"],
            math.ceil(s["ess"] - METRIC_MATCH_TOL - 1e-12)
            if s["ess"] is not None else 0,
            s["exact_den"] or 0)
        lb[s["nama"]] = batas
    options = {}
    for s in subsets:
        den_cap = n
        if s["pasangan"] is not None:
            den_cap = n - lb[s["pasangan"]]
        options[s["nama"]] = _subset_options(
            n, s["nama"], s["den"], s["ess"], s["est"],
            s["support_lb"], s["exact_den"], den_cap)
    unions = []
    fb_opts = options.get("fb_ess")
    missed_opts = options.get("missed_ess")
    if _is(fb_opts, list) \
            and _is(missed_opts, list) \
            and len(fb_opts) * len(missed_opts) \
            <= _MAX_OPTION_PAIRS:
        gabungan = _merge_intervals(
            (b1 + b2, n - (d1 - b1) - (d2 - b2))
            for d1, b1 in fb_opts for d2, b2 in missed_opts
            if d1 + d2 <= n)
        if not gabungan:
            raise InputError(
                "fb+missed impossible combined: no option "
                "(denominator, b) its second that disjoint in "
                "second pond weight at one population "
                "(kontradiksi)")
        unions.append(gabungan)
        sudah = {"fb_ess", "missed_ess"}
    else:
        sudah = set()
    for s in subsets:
        if s["nama"] in sudah:
            continue
        opts = options[s["nama"]]
        if opts is None:
            continue
        if _is(opts, tuple):
            # Combined interval B directly (den+ESS missing).
            unions.append(opts[1])
            continue
        unions.append(_merge_intervals(
            (b, n - (d - b)) for d, b in opts))
    irisan = [(0, n)]
    for union in unions:
        irisan = _intersect_intervals(irisan, union)
        if not irisan:
            raise InputError(
                "ESS/support/granularity combined impossible: "
                "no one population weight {2, 10} (one "
                "B record weight-10) that produce option "
                "fb/missed/label/prob sekaligus, including "
                "denominator missing that is lowered from "
                "ESS+n (contradiction)")
    return options


def _canary_segment_bounds(segment_n, min_support, min_recall):
    """Limit below+on DISKRET count detected segment canary.

    Four class template, support t_i >= s0 (s0 = min_support
    if stated, and minimum that exactly: one class
    t_i = s0; without min_support s0 = 1 without kepersisan),
    sum t_i = segment_n, recall each class >= min_recall and
    minimum that exactly (one class k_i/t_i = min_recall).
    Limit below: minimasi sum ceil(min_recall * t_i) on
    distribusi support — diskret because class support small
    membulatkan to on (segment 5, min support 1, min recall
    0.5: support 1/1/1/2 force detected >= 1+1+1+1 = 4,
    recall segment >= 0.8, not sekadar >= 0.5). Is calculated DP
    exactly on kelebihan support E = segment_n - 4*s0 if
    E <= 1000 (segment graduate 20..25: E small); E more large
    limit its below ceil(min_recall * segment_n) only (gap
    diskret max 3 detected, stated in references).
    Limit on: N - missed class recall-minimum smallest that
    terwujud, dipindai exactly on support class that.
    min_recall that not terwujud k/t which also = InputError.
    Return (detected_min, detected_max)."""
    s0 = min_support if min_support is not None else 1
    exact_s = min_support is not None
    r = min_recall
    if segment_n < 4 * s0:
        raise InputError(
            "support canary impossible: 4 class x support "
            f"smallest {s0} > segment_n {segment_n} "
            "(kontradiksi)")
    # Class recall-minimum: support t with r*t round
    # (tolerance stated), s0 <= t <= segment_n - 3*s0.
    t_maks = segment_n - 3 * s0
    t_attain = [t for t in range(s0, t_maks + 1)
                if abs(r * t - round(r * t))
                <= t * METRIC_MATCH_TOL]
    if not t_attain:
        raise InputError(
            "canary_min_class_recall not terwujud: not "
            f"exists support class in [{s0}, {t_maks}] with "
            f"recall exactly {r} (contradiction)")
    # Limit on diskret: missed smallest class minimum.
    missed_min = min(t - round(r * t) for t in t_attain)
    det_maks = segment_n - missed_min
    # Limit below diskret via DP kelebihan support.
    r_lo = max(0.0, r - METRIC_MATCH_TOL)
    kelebihan = segment_n - 4 * s0
    if kelebihan > 1000:
        return (math.ceil(r_lo * segment_n - 1e-9), det_maks)
    # Class first dipatok t=s0 if minimum support exactly;
    # its remainder 3 class. Without kepersisan, 4 class free >= s0.
    # DP in koordinat kelebihan e = t - s0 (total kelebihan
    # class remainder = kelebihan), become its cost O(class x E^2)
    # and not membengkak by s0 large.
    if exact_s:
        base_det = math.ceil(r_lo * s0 - 1e-9)
        base_attain = abs(r * s0 - round(r * s0)) \
            <= s0 * METRIC_MATCH_TOL
        kelas = 3
    else:
        base_det = 0
        base_attain = False
        kelas = 4
    INF = float("inf")
    dp_no = [INF] * (kelebihan + 1)
    dp_yes = [INF] * (kelebihan + 1)
    if base_attain:
        dp_yes[0] = base_det
    else:
        dp_no[0] = base_det
    f = [math.ceil(r_lo * (s0 + e) - 1e-9)
         for e in range(kelebihan + 1)]
    attain = [abs(r * (s0 + e) - round(r * (s0 + e)))
              <= (s0 + e) * METRIC_MATCH_TOL
              for e in range(kelebihan + 1)]
    for _c in range(kelas):
        nd_no = [INF] * (kelebihan + 1)
        nd_yes = [INF] * (kelebihan + 1)
        for total in range(kelebihan + 1):
            cur_no, cur_yes = dp_no[total], dp_yes[total]
            if cur_no == INF and cur_yes == INF:
                continue
            for e in range(kelebihan - total + 1):
                nt = total + e
                k = f[e]
                if cur_yes != INF and cur_yes + k < nd_yes[nt]:
                    nd_yes[nt] = cur_yes + k
                if cur_no != INF:
                    if attain[e]:
                        if cur_no + k < nd_yes[nt]:
                            nd_yes[nt] = cur_no + k
                    elif cur_no + k < nd_no[nt]:
                        nd_no[nt] = cur_no + k
        dp_no, dp_yes = nd_no, nd_yes
    det_min = dp_yes[kelebihan]
    if det_min == INF:
        raise InputError(
            "evidence canary impossible: no distribusi "
            "support 4 class that mewujudkan min support "
            f"{min_support} + min recall {r} at segment_n "
            f"{segment_n} (contradiction)")
    return (int(det_min), det_maks)


def _ess_halt_terbukti(n, nama, nama_den, den, ess, options):
    """ESS metric halt that PROVEN from fakta that stated
    (round 8 EGM7), as (value, description) or None if
    no evidence (denominator+ESS same-same missing).

    ESS explicit used as is. ESS missing but
    denominator present: ESS(b) = (2den+8b)^2/(4den+96b) on
    b record weight 10; minimum not terkendala in b ~ den/6
    (denominator 54 -> exact 30,0; 53 -> 29,446; 100 ->
    55,559), become denominator >= 54 itself prove
    ESS >= HALT_MIN_ESS and menghilangkan ESS no longer
    menghindar from HALT. Denominator more small: b
    disaring option subset that already is validated
    _check_option_subset_combined — granularity estimate metric
    that (missed 27/53 at den 53 only eligible b=0/53, ESS 53),
    intersection interval B label/prob (population uniform force
    b=0/den, ESS=den), and pair fb/missed disjoint second
    pond if its option terenumerasi; pair den+ESS missing
    only menyumbang combined interval B-nya (requirement need,
    become value that dikembalikan limit below that valid, not
    minimum exactly). Only called in checkpoint
    (n <= 600), become enumerasi b/option limited. Denominator
    that impossible already InputError in check previous, not
    HALT from here."""
    if ess is not None:
        return (ess, f"{nama}={ess}")
    if not den:
        return None

    def ess_b(b):
        return (2.0 * den + 8.0 * b) ** 2 / (4.0 * den + 96.0 * b)

    # Minimum not terkendala: b round in around den/6.
    b_tengah = den / 6.0
    ess_min_den = min(
        ess_b(b) for b in range(
            max(0, math.floor(b_tengah) - 1),
            min(den, math.ceil(b_tengah) + 1) + 1))
    if ess_min_den >= HALT_MIN_ESS - 1e-12:
        return (ess_min_den,
                f"{nama} missing; ESS >= {ess_min_den:.6g} "
                f"proven from {nama_den}={den} only "
                "(ESS minimum mixture weight {2, 10})")
    # Denominator only not yet enough: saring b that kompatibel
    # with option combined. Candidate target from option
    # terenumerasi (granularity estimate) or all b.
    opts_target = options.get(nama)
    if _is(opts_target, list):
        kandidat = [b for d, b in opts_target if d == den]
    elif opts_target is None:
        kandidat = list(range(den + 1))
    else:
        return None  # den+ESS missing: without evidence denominator
    pasangan_nama = "missed_ess" if nama == "fb_ess" else "fb_ess"
    opts_pasangan = options.get(pasangan_nama)
    # Interval B that is allowed subset other (label/prob, plus
    # pair if only combined B-nya that terenumerasi).
    b_boleh = [(0, n)]
    for nama_lain in ("label_ess", "prob_ess", pasangan_nama):
        if nama_lain == pasangan_nama \
                and _is(opts_pasangan, list):
            continue  # pair terenumerasi: dipasangkan exactly
        opts_lain = options.get(nama_lain)
        if opts_lain is None:
            continue
        if _is(opts_lain, tuple):
            union_lain = opts_lain[1]
        else:
            union_lain = _merge_intervals(
                (b, n - (d - b)) for d, b in opts_lain)
        b_boleh = _intersect_intervals(b_boleh, union_lain)
        if not b_boleh:
            return None

    def b_layak(b):
        # Exists B in b_may and (if terenumerasi) option
        # pair disjoint that load b this.
        if _is(opts_pasangan, list):
            interval = [
                (b + b2, n - (den - b) - (d2 - b2))
                for d2, b2 in opts_pasangan if den + d2 <= n]
        else:
            interval = [(b, n - (den - b))]
        return any(lo <= hi_b and lo_b <= hi
                   for lo, hi in interval
                   for lo_b, hi_b in b_boleh)

    layak = [b for b in kandidat if b_layak(b)]
    if not layak:
        return None
    ess_min = min(ess_b(b) for b in layak)
    return (ess_min,
            f"{nama} missing; ESS >= {ess_min:.6g} proven "
            f"from {nama_den}={den} + granularity/option "
            "combined one population")


def shadow_decision(n, fb_upper95=None, missed_critical=None,
                    macro_f1_lower95=None, exact=None, ece=None,
                    fb_eligible_n=None, missed_eligible_n=None,
                    label_n=None, prob_n=None, macro_f1=None,
                    fb_estimate=None, brier=None,
                    fb_ess=None, missed_ess=None, label_ess=None,
                    prob_ess=None, label_class_count=None,
                    label_min_class_support=None,
                    prob_min_outcome_support=None,
                    prob_distinct_count=None,
                    canary_recall=None, canary_segment_n=None,
                    canary_labeled=None, canary_epoch_present=None,
                    canary_class_count=None,
                    canary_min_class_support=None,
                    canary_min_class_recall=None):
    """Decision sequential pure on metric+CI+ESS+support.

    Only checkpoint (N kelipatan 100, 100..600) that may
    produce HALT/GRADUATE/STOP; outside checkpoint status
    CONTINUE any its metric. HALT (upper95 false-blocker >
    0.05 Or missed-critical point > 0.10; limit strict) only
    if ESS eligible metric that >= 30 — ESS explicit, or
    ESS missing that proven >= 30 from denominatornya
    (denominator >= 54: ESS minimum mixture exact >= 30;
    denominator 53 only 29,446) or from granularity
    estimate/option combined one population at denominator
    more small. Metric extreme from denominator mungil that
    not prove ESS enough, or denominator+ESS
    same-same missing, not evidence halt (and not evidence safe:
    graduate remain closed). HALT defeat GRADUATE.
    GRADUATE only checkpoint N>=300 with ALL: evidence HALT
    present, ESS fb/missed >= 100 and label/prob >= 300 (ESS,
    not n raw), support anti-degenerate (>= 2 class label
    true, support class smallest >= 30 including class critical,
    support outcome prob smallest >= 30, >= 2 value prob
    different), lower95 macro-F1 >= 0.88, exact >= 0.85,
    ECE <= 0.05, Brier <= 0.10 (inklusif), point macro-F1
    present mendampingi lower95-nya, and if outcome canary
    given (canary_segment_n not None) gate canary
    full: labeled class+epoch, segment epoch last
    20..K=25, recall SEGMENT >= 0.80 (canary_recall in here
    is recall segment, not rolling), fourth class
    template present with support >= 5 and recall per class
    >= 0.80. Outcome bool without class / one class / segment
    > K / evidence canary partial never graduate.
    ESS/support missing = not graduate. Contradiction rejected:
    denominator/ESS > N, ESS > denominator, ESS not eligible
    weight {2,10} itself or combined one population
    (label uniform N vs fb mixture; candidate b granularity
    tersaring kompatibel combined), granularity estimate
    not eligible denominatornya (uniform: kelipatan
    1/denominator), denominator missing that support/ESS/
    its granularity impossible toward limit ESS+n
    (ceil(ESS) <= den <= min(n, floor(9*ESS/5)), option
    (den, b) must kompatibel one B population), fb+missed
    eligible (or limit its below from ESS) > N, support
    impossible, metric present with denominator 0 (including
    denominator exactly 0 from distinct/class/min support
    label 0 side by side metric label/prob although
    denominator+ESS missing — round 9), lower95 >
    point, exact = 1 iff macro = 1 and limit defisit
    1-macro >= 2(1-exact)/class true (class pred-only
    memperketatnya), upper95 < estimate fb or below
    floor Wilson-nya (without estimate: floor estimate 0
    z^2/(ESS+z^2); without ESS: ESS dikap denominator, or
    n is reduced limit below missed disjoint), ECE >
    sqrt(Brier), Brier exact 0 with value prob different
    > 2 or mismatch count outcome that present
    (prob = outcome each record, become prob only {0, 1}),
    evidence
    canary API impossible (detected segment outside limit
    diskret two side from min support+min recall class).
    In cap 600 without graduate = STOP_NO_GRADUATION;
    600 < N <= 10**18 = CAP_EXCEEDED; N above cap int
    in-process 10**18 (round 10) = InputError clean —
    pattern cap that equal to number/seed/epoch/k-n Wilson,
    not crash limit digit int->str in reasons."""
    n = _int_in(n, 0, MAX_INPROCESS_INT)
    if n is None:
        raise InputError(
            f"n shadow: must int in [0, {MAX_INPROCESS_INT}]")
    fb_upper95 = None if fb_upper95 is None else _prob(fb_upper95,
                                                       "fb_upper95")
    fb_estimate = None if fb_estimate is None else _prob(fb_estimate,
                                                         "fb_estimate")
    missed_critical = None if missed_critical is None else _prob(
        missed_critical, "missed_critical")
    macro_f1_lower95 = None if macro_f1_lower95 is None else _prob(
        macro_f1_lower95, "macro_f1_lower95")
    macro_f1 = None if macro_f1 is None else _prob(macro_f1,
                                                   "macro_f1")
    exact = None if exact is None else _prob(exact, "exact")
    ece = None if ece is None else _prob(ece, "ece")
    brier = None if brier is None else _prob(brier, "brier")
    canary_recall = None if canary_recall is None else _prob(
        canary_recall, "canary_recall")
    if canary_segment_n is not None:
        canary_segment_n = _int_in(canary_segment_n, 0,
                                   MAX_RECORDS)
        if canary_segment_n is None:
            raise InputError(
                f"canary_segment_n: must int in "
                f"[0, {MAX_RECORDS}]")
    if canary_recall is not None and canary_segment_n == 0:
        raise InputError(
            "canary_recall present but canary_segment_n=0 "
            "(kontradiksi)")
    canary_min_class_recall = None \
        if canary_min_class_recall is None else _prob(
            canary_min_class_recall, "canary_min_class_recall")
    for nama_bool, nilai_bool in (
            ("canary_labeled", canary_labeled),
            ("canary_epoch_present", canary_epoch_present)):
        if nilai_bool is not None \
                and not _is(nilai_bool, bool):
            raise InputError(f"{nama_bool}: must bool")
    if canary_segment_n is None and any(
            v is not None for v in (
                canary_recall, canary_labeled,
                canary_epoch_present, canary_class_count,
                canary_min_class_support,
                canary_min_class_recall)):
        raise InputError(
            "evidence canary partial without canary_segment_n "
            "(contradiction: nyatakan segment along with label/"
            "epoch/support/recall per class, or not "
            "at all)")
    if canary_class_count is not None:
        canary_class_count = _int_in(
            canary_class_count, 0, len(TEMPLATE_CLASSES))
        if canary_class_count is None:
            raise InputError(
                f"canary_class_count: must int in "
                f"[0, {len(TEMPLATE_CLASSES)}]")
    if canary_min_class_support is not None:
        canary_min_class_support = _int_in(
            canary_min_class_support, 0, MAX_INPROCESS_INT)
        if canary_min_class_support is None or (
                canary_segment_n is not None
                and canary_min_class_support
                > canary_segment_n):
            raise InputError(
                "canary_min_class_support: must int in "
                "[0, canary_segment_n]")
    if canary_segment_n:
        # Recall segment x n = count detected round.
        if canary_recall is not None and abs(
                canary_recall * canary_segment_n
                - round(canary_recall * canary_segment_n)) \
                > 1e-6:
            raise InputError(
                "canary_recall segment not eligible: recall x "
                "segment_n not bilangan round detected")
        if canary_class_count is not None \
                and canary_min_class_support is not None \
                and canary_class_count \
                * canary_min_class_support > canary_segment_n:
            raise InputError(
                "support canary impossible: class x support "
                "smallest > segment_n (contradiction)")
        if canary_min_class_recall is not None \
                and canary_recall is not None \
                and canary_min_class_recall \
                > canary_recall + 1e-12:
            raise InputError(
                "canary_min_class_recall > recall segment "
                "(contradiction: minimum per class cannot "
                "exceed flat-flat weighted segment)")
        # Check silang API segment vs class minimum (aggregate
        # computed always pass; number API free not):
        # min support/recall is calculated on Fourth class
        # template, become class absent (class_count < 4) mean
        # min support = min recall = 0, and 4 class mean
        # min support >= 1. Support > 0 or recall min > 0
        # mengimplikasikan 4 class present.
        n_kelas = len(TEMPLATE_CLASSES)
        if canary_class_count is not None \
                and canary_class_count < n_kelas:
            if canary_min_class_support not in (None, 0) \
                    or canary_min_class_recall not in (None, 0.0):
                raise InputError(
                    "evidence canary impossible: class_count < 4 "
                    "mean class template absent, become min "
                    "support and min recall on 4 class must "
                    "0 (contradiction)")
        kelas_penuh = canary_class_count == n_kelas \
            or (canary_min_class_support or 0) > 0 \
            or (canary_min_class_recall or 0.0) > 0
        if kelas_penuh and canary_min_class_support == 0:
            raise InputError(
                "evidence canary impossible: 4 class present but "
                "min support 0 (contradiction)")
        if kelas_penuh and canary_min_class_support \
                and n_kelas * canary_min_class_support \
                > canary_segment_n:
            raise InputError(
                "support canary impossible: 4 class x support "
                "smallest > segment_n (contradiction)")
        if kelas_penuh and canary_min_class_recall is not None \
                and canary_recall is not None:
            # Class recall-minimum supportnya >= min support
            # (or >= 1): that meleset in class that only
            # membatasi recall segment from on. Segment recall
            # 1 with min recall 0.8 impossible.
            s_min = canary_min_class_support or 1
            batas_segmen = 1.0 - s_min * (
                1.0 - canary_min_class_recall) \
                / canary_segment_n
            if canary_recall > batas_segmen + 1e-9:
                raise InputError(
                    "evidence canary impossible: recall segment "
                    f"{canary_recall} exceed limit "
                    f"{batas_segmen} from min recall class "
                    f"{canary_min_class_recall} at support "
                    f">= {s_min} from {canary_segment_n} "
                    "(kontradiksi)")
            # Granularity min recall: k/t for support t
            # class that, s_min <= t <= segment_n - 3*s_min.
            t_maks = canary_segment_n - 3 * s_min
            if s_min <= t_maks <= s_min + 10000 and not any(
                    abs(canary_min_class_recall * t
                        - round(canary_min_class_recall * t))
                    <= t * METRIC_MATCH_TOL
                    for t in range(s_min, t_maks + 1)):
                raise InputError(
                    "canary_min_class_recall not eligible "
                    "granularity support its class "
                    "(kontradiksi)")
        if kelas_penuh \
                and canary_min_class_recall is not None:
            # Limit DISKRET two side count detected segment
            # (round 6 EGM5): limit below from pembulatan
            # ceil per class — segment 5/min support 1/min
            # recall 0.5 force detected >= 4 (recall
            # segment >= 0.8), become recall segment 0.6 that
            # pass check min <= segment remain impossible — and
            # limit on from missed class minimum smallest
            # that terwujud. Valid also without recall segment:
            # min recall that not terwujud k/t which also
            # rejected in here.
            det_min, det_maks = _canary_segment_bounds(
                canary_segment_n, canary_min_class_support,
                canary_min_class_recall)
            if canary_recall is not None:
                terdeteksi = round(
                    canary_recall * canary_segment_n)
                if terdeteksi < det_min \
                        or terdeteksi > det_maks:
                    raise InputError(
                        "evidence canary impossible: detected "
                        f"segment {terdeteksi} outside limit "
                        f"diskret [{det_min}, {det_maks}] from "
                        "min support "
                        f"{canary_min_class_support} + min "
                        f"recall {canary_min_class_recall} at "
                        f"segment_n {canary_segment_n} "
                        "(kontradiksi)")
    elif canary_segment_n == 0 and (
            (canary_class_count or 0) > 0
            or (canary_min_class_recall or 0.0) > 0):
        raise InputError(
            "evidence canary impossible: segment_n=0 but "
            "class_count/min recall positive (contradiction)")
    fb_eligible_n = _denominator(fb_eligible_n, "fb_eligible_n", n)
    missed_eligible_n = _denominator(missed_eligible_n,
                                     "missed_eligible_n", n)
    label_n = _denominator(label_n, "label_n", n)
    prob_n = _denominator(prob_n, "prob_n", n)
    fb_ess = _ess_value(fb_ess, "fb_ess", fb_eligible_n, n)
    missed_ess = _ess_value(missed_ess, "missed_ess",
                            missed_eligible_n, n)
    label_ess = _ess_value(label_ess, "label_ess", label_n, n)
    prob_ess = _ess_value(prob_ess, "prob_ess", prob_n, n)
    label_class_count = _denominator(label_class_count,
                                     "label_class_count",
                                     label_n if label_n is not None
                                     else n)
    label_min_class_support = _denominator(
        label_min_class_support, "label_min_class_support",
        label_n if label_n is not None else n)
    prob_min_outcome_support = _denominator(
        prob_min_outcome_support, "prob_min_outcome_support",
        prob_n if prob_n is not None else n)
    prob_distinct_count = _denominator(
        prob_distinct_count, "prob_distinct_count",
        prob_n if prob_n is not None else n)
    # Check silang metrics-only (records always pass because
    # is calculated from record that same): fb and missed eligible
    # disjoint (clean vs critical), become its count <= N —
    # including limit below eligible from ESS (eligible >=
    # ceil(ESS)) if denominator not stated.
    def _eligible_lb(den, ess):
        lb = den or 0
        if ess is not None:
            lb = max(lb, math.ceil(ess - 1e-9))
        return lb
    if _eligible_lb(fb_eligible_n, fb_ess) \
            + _eligible_lb(missed_eligible_n, missed_ess) > n:
        raise InputError(
            "fb_eligible + missed_eligible exceed n "
            f"({_echo(fb_eligible_n)}+{_echo(missed_eligible_n)} "
            f"> {_echo(n)}; "
            "case clean vs critical disjoint, contradiction)")
    subsets_ess = (
        (fb_ess, fb_eligible_n, "fb_ess"),
        (missed_ess, missed_eligible_n, "missed_ess"),
        (label_ess, label_n, "label_ess"),
        (prob_ess, prob_n, "prob_ess"))
    for ess_v, den_v, nama_ess in subsets_ess:
        _ess_feasible(ess_v, den_v, nama_ess)
    # ESS combined one population + granularity estimate.
    kandidat_b = _joint_ess_candidates(
        n, [(nama, den, ess) for ess, den, nama in subsets_ess])
    uniform_all = n > 0 and any(
        den == n and ess is not None
        and abs(ess - n) <= METRIC_MATCH_TOL
        for ess, den, _ in subsets_ess)
    if uniform_all:
        # All record sebobot: ESS subset without denominator
        # also must round (= denominatornya).
        for ess_v, den_v, nama_ess in subsets_ess:
            if ess_v is not None and den_v is None and abs(
                    ess_v - round(ess_v)) > METRIC_MATCH_TOL:
                raise InputError(
                    "ESS combined impossible: population uniform "
                    f"(subset menutupi n={_echo(n)} with "
                    f"ESS = n) but {nama_ess}={ess_v} not "
                    "bilangan round denominator (contradiction)")
    _estimate_granularity("fb_estimate", fb_estimate,
                          fb_eligible_n, fb_ess,
                          kandidat_b["fb_ess"], uniform_all)
    _estimate_granularity("missed_critical", missed_critical,
                          missed_eligible_n, missed_ess,
                          kandidat_b["missed_ess"], uniform_all)
    _estimate_granularity("exact", exact, label_n, label_ess,
                          kandidat_b["label_ess"], uniform_all)
    if label_class_count is not None \
            and label_min_class_support is not None \
            and label_n is not None \
            and label_class_count * label_min_class_support > label_n:
        raise InputError(
            "label support impossible: class x support smallest "
            f"> label_n={_echo(label_n)} (contradiction)")
    if prob_min_outcome_support is not None and prob_n is not None \
            and 2 * prob_min_outcome_support > prob_n:
        raise InputError(
            "prob outcome support impossible: 2 x support smallest "
            f"> prob_n={_echo(prob_n)} (contradiction)")
    for nama_metrik, nilai, nama_den, den in (
            ("fb_upper95", fb_upper95, "fb_eligible_n", fb_eligible_n),
            ("fb_estimate", fb_estimate, "fb_eligible_n",
             fb_eligible_n),
            ("missed_critical", missed_critical,
             "missed_eligible_n", missed_eligible_n),
            ("macro_f1_lower95", macro_f1_lower95, "label_n", label_n),
            ("macro_f1", macro_f1, "label_n", label_n),
            ("exact", exact, "label_n", label_n),
            ("ece", ece, "prob_n", prob_n),
            ("brier", brier, "prob_n", prob_n)):
        if nilai is not None and den == 0:
            raise InputError(
                f"{nama_metrik} present but {nama_den}=0 "
                "(contradiction: metric without denominator)")
    if macro_f1_lower95 is not None and macro_f1 is not None \
            and macro_f1_lower95 > macro_f1 + 1e-12:
        raise InputError(
            f"macro_f1_lower95={macro_f1_lower95} > point "
            f"macro_f1={macro_f1} (contradiction)")
    # Exact vs macro-F1 record that same: exact = 1 iff
    # macro = 1 (one error only make two class F1 < 1;
    # macro 1 mean all class perfect). Limit defisit:
    # each error weighted w from class i to j menyumbang
    # w(1/S_i + 1/S_j) to count defisit class, S = support
    # true+prediction, and S_i+S_j <= 2W so that sumbangannya
    # >= 2w/W; total defisit class >= 2(1-exact), become
    # 1-macro >= 2(1-exact)/C_macro. Class pred-only q
    # (defisit 1 each class) memperketat: 1-macro >=
    # min_q max(2(1-exact), q)/(C_true+q), q = 0.1.2 enough
    # (q more large never more small). Exact 0.85 +
    # macro 0.92 at 2 class: defisit 0.08 < 0.15 impossible.
    if exact is not None and macro_f1 is not None and (
            (exact >= 1.0 - 1e-12)
            != (macro_f1 >= 1.0 - 1e-12)):
        raise InputError(
            f"exact={exact} vs macro_f1={macro_f1} impossible: "
            "exact = 1 iff macro-F1 = 1 at record that same "
            "(kontradiksi)")
    if exact is not None and exact < 1.0 - 1e-12 \
            and macro_f1_lower95 is not None \
            and macro_f1_lower95 >= 1.0 - 1e-12:
        raise InputError(
            "macro_f1_lower95 = 1 but exact < 1 impossible: "
            "point macro >= lower95 = 1 mean exact = 1 "
            "(kontradiksi)")
    if exact is not None and label_class_count:
        defisit_exact = 1.0 - exact
        batas_defisit = min(
            max(2.0 * defisit_exact, q)
            / (label_class_count + q) for q in (0, 1, 2))
        for nama_macro, nilai_macro in (
                ("macro_f1", macro_f1),
                ("macro_f1_lower95", macro_f1_lower95)):
            if nilai_macro is not None and 1.0 - nilai_macro \
                    < batas_defisit - METRIC_MATCH_TOL:
                raise InputError(
                    f"{nama_macro}={nilai_macro} vs "
                    f"exact={exact} at "
                    f"{label_class_count} class true "
                    f"impossible: defisit macro "
                    f"{1.0 - nilai_macro} < limit defisit "
                    f"{batas_defisit} = min_q max(2(1-exact),"
                    "q)/(class+q) (contradiction)")
    if fb_upper95 is not None and fb_estimate is not None \
            and fb_upper95 < fb_estimate - 1e-12:
        raise InputError(
            f"fb_upper95={fb_upper95} < fb_estimate={fb_estimate} "
            "(kontradiksi)")
    if fb_upper95 is not None:
        # Floor Wilson CI registered module this: upper95
        # computed = max(estimate + z*se, Wilson hi(estimate,
        # ESS)), and Wilson hi rise toward estimate and
        # fall toward ESS. Menghilangkan fb_estimate not
        # menghindar (round 7 EGM6): estimate >= 0, become floor
        # without estimate is floor estimate 0,
        # z^2/(ESS+z^2) (ESS 100: 0,0370 — upper95 0.01 without
        # estimate impossible, not GRADUATE). Menghilangkan
        # fb_ess also not: ESS <= denominator, and without
        # denominator ESS <= n is reduced limit below missed
        # disjoint (denominator/ceil ESS/1 if its metric
        # present), become kap ESS that giving floor terlemah
        # that remain need.
        if fb_ess:
            ess_cap, asal_cap = fb_ess, f"fb_ess={fb_ess}"
        elif fb_eligible_n is not None:
            ess_cap = fb_eligible_n
            asal_cap = f"fb_eligible_n={fb_eligible_n} (kap ESS)"
        else:
            missed_lb = missed_eligible_n \
                if missed_eligible_n is not None else (
                    math.ceil(missed_ess - METRIC_MATCH_TOL
                              - 1e-12)
                    if missed_ess is not None else
                    1 if missed_critical is not None else 0)
            ess_cap = max(0, n - missed_lb)
            asal_cap = (f"n-limit below missed={ess_cap} "
                        "(kap ESS)")
        est_lantai = fb_estimate if fb_estimate is not None \
            else 0.0
        _, wilson_hi = wilson_ci(est_lantai * ess_cap, ess_cap)
        if fb_upper95 < wilson_hi - 1e-9:
            raise InputError(
                f"fb_upper95={fb_upper95} below floor "
                f"Wilson {wilson_hi} for fb_estimate="
                f"{fb_estimate} at {asal_cap} "
                "(contradiction: floor without estimate is "
                "floor estimate 0)")
    if ece is not None and brier is not None \
            and ece > math.sqrt(brier) + 1e-9:
        raise InputError(
            f"ece={ece} > sqrt(brier)={math.sqrt(brier)} "
            "(contradiction: ECE record that same cannot "
            "exceed root Brier-nya)")
    if brier == 0.0 and prob_distinct_count is not None:
        # Brier exact 0 (round 7 EGM6): each suku weighted
        # (p-y)^2 = 0, become prob = outcome in each record and
        # value prob only {0, 1} — distinct > 2 impossible.
        # Its count exactly count outcome that present: second
        # outcome present (support smallest > 0) force
        # distinct = 2, one outcome absent (support 0)
        # force distinct = 1. Distinct 0 + Brier/ECE present
        # rejected check option subset below (round 9:
        # prob_exact_den=0 < prob_lb=1 from its metric).
        # Brier small > 0 not hit: prob near 0/1 with
        # value third giving Brier mungil that valid.
        if prob_distinct_count > 2:
            raise InputError(
                f"brier=0 but prob_distinct_count="
                f"{prob_distinct_count} > 2 impossible: Brier 0 "
                "mean prob = outcome each record, value "
                "prob only {0, 1} (contradiction)")
        if prob_min_outcome_support:
            if prob_distinct_count != 2:
                raise InputError(
                    f"brier=0 + second outcome present "
                    f"(prob_min_outcome_support="
                    f"{prob_min_outcome_support}) but "
                    f"prob_distinct_count="
                    f"{prob_distinct_count} != 2 impossible: "
                    "prob = outcome mean value {0, 1} "
                    "its second appear (contradiction)")
        elif prob_min_outcome_support == 0 \
                and prob_distinct_count != 1:
            raise InputError(
                f"brier=0 + one outcome absent "
                f"(prob_min_outcome_support=0) but "
                f"prob_distinct_count={prob_distinct_count} "
                "!= 1 impossible: prob = outcome single that "
                "present (contradiction)")
    # Option subset combined (round 6 EGM5): denominator missing
    # is lowered from ESS+n — ceil(ESS) <= den <=
    # min(n, floor(9*ESS/5)) — then option (den, b) tersaring
    # ESS exactly + limit below/exactly support + granularity
    # estimate must kompatibel with one B population that
    # same (fb/missed disjoint second pond). Menghilangkan
    # denominator/ESS no longer menghindar from check
    # support/ESS/granularity/combined that impossible.
    if label_class_count and label_min_class_support == 0:
        raise InputError(
            "label support impossible: class true present but "
            "support class smallest 0 (contradiction)")
    if label_class_count == 0 \
            and (label_min_class_support or 0) > 0:
        raise InputError(
            "label support impossible: 0 class but support "
            "class smallest positive (contradiction)")
    if prob_distinct_count == 0 \
            and (prob_min_outcome_support or 0) > 0:
        raise InputError(
            "prob support impossible: 0 value prob but "
            "support outcome positive (contradiction)")
    label_lb = max(
        label_class_count or 0,
        label_min_class_support or 0,
        (label_class_count * label_min_class_support
         if label_class_count is not None
         and label_min_class_support is not None else 0),
        1 if (macro_f1 is not None
              or macro_f1_lower95 is not None
              or exact is not None) else 0)
    # Min support label 0 mean no record label
    # (computed: empty -> min 0, not empty -> min >= 1
    # on class true), become denominator exactly 0 like
    # class 0 (round 9 analog sekelas): min 0 side by side
    # metric label/label_n/ESS positive rejected check option
    # subset, min 0 alone valid (subset empty).
    label_exact_den = (
        0 if label_class_count == 0
        or label_min_class_support == 0 else
        label_min_class_support if label_class_count == 1
        else None)
    prob_lb = max(
        2 * prob_min_outcome_support
        if prob_min_outcome_support is not None else 0,
        prob_distinct_count or 0,
        prob_min_outcome_support or 0,
        1 if (ece is not None or brier is not None) else 0)
    prob_exact_den = 0 if prob_distinct_count == 0 else None
    opsi_subset = _cek_opsi_subset_gabungan(n, [
        {"nama": "fb_ess", "den": fb_eligible_n, "ess": fb_ess,
         "est": fb_estimate,
         "support_lb": 1 if (fb_upper95 is not None
                             or fb_estimate is not None) else 0,
         "exact_den": None, "pasangan": "missed_ess"},
        {"nama": "missed_ess", "den": missed_eligible_n,
         "ess": missed_ess, "est": missed_critical,
         "support_lb": 1 if missed_critical is not None else 0,
         "exact_den": None, "pasangan": "fb_ess"},
        {"nama": "label_ess", "den": label_n, "ess": label_ess,
         "est": exact, "support_lb": label_lb,
         "exact_den": label_exact_den, "pasangan": None},
        {"nama": "prob_ess", "den": prob_n, "ess": prob_ess,
         "est": None, "support_lb": prob_lb,
         "exact_den": prob_exact_den, "pasangan": None},
    ])
    checkpoint = (CHECKPOINT_EVERY <= n <= SHADOW_CAP
                  and n % CHECKPOINT_EVERY == 0)
    # HALT (round 8 EGM7): ESS missing not menghindar if
    # denominator/granularity/option combined prove
    # ESS >= HALT_MIN_ESS (_ess_halt_proven). Only in
    # checkpoint: outside that halt_reasons indeed discarded and
    # enumerasi option not need run for n giant.
    halt_reasons = []
    if checkpoint:
        for metrik, ambang, label_metrik, nama_ess, nama_den, \
                den_v, ess_v in (
                (fb_upper95, HALT_FB_UPPER95,
                 "upper95 false-blocker", "fb_ess",
                 "fb_eligible_n", fb_eligible_n, fb_ess),
                (missed_critical, HALT_MISSED_CRITICAL,
                 "missed-critical", "missed_ess",
                 "missed_eligible_n", missed_eligible_n,
                 missed_ess)):
            if metrik is None \
                    or metrik <= ambang + 1e-12:
                continue
            bukti = _ess_halt_terbukti(
                n, nama_ess, nama_den, den_v, ess_v, opsi_subset)
            if bukti is not None \
                    and bukti[0] >= HALT_MIN_ESS - 1e-12:
                halt_reasons.append(
                    f"{label_metrik} {metrik} > {ambang} "
                    f"({bukti[1]} >= {HALT_MIN_ESS})")
    grad_criteria = {
        "n>=300": n >= GRADUATION_MIN_N,
        "fb_upper95_hadir": fb_upper95 is not None,
        "missed_critical_hadir": missed_critical is not None,
        f"fb_ess>={GRAD_MIN_FB_ESS:g}": (
            None if fb_ess is None
            else fb_ess >= GRAD_MIN_FB_ESS - 1e-9),
        f"missed_ess>={GRAD_MIN_MISSED_ESS:g}": (
            None if missed_ess is None
            else missed_ess >= GRAD_MIN_MISSED_ESS - 1e-9),
        f"label_ess>={GRAD_MIN_LABEL_ESS:g}": (
            None if label_ess is None
            else label_ess >= GRAD_MIN_LABEL_ESS - 1e-9),
        f"prob_ess>={GRAD_MIN_PROB_ESS:g}": (
            None if prob_ess is None
            else prob_ess >= GRAD_MIN_PROB_ESS - 1e-9),
        f"label_class_count>={GRAD_MIN_LABEL_CLASSES}": (
            None if label_class_count is None
            else label_class_count >= GRAD_MIN_LABEL_CLASSES),
        f"label_min_class_support>={GRAD_MIN_CLASS_SUPPORT}": (
            None if label_min_class_support is None
            else label_min_class_support >= GRAD_MIN_CLASS_SUPPORT),
        f"prob_min_outcome_support>={GRAD_MIN_PROB_OUTCOME_SUPPORT}": (
            None if prob_min_outcome_support is None
            else prob_min_outcome_support
            >= GRAD_MIN_PROB_OUTCOME_SUPPORT),
        f"prob_distinct_count>={GRAD_MIN_PROB_DISTINCT}": (
            None if prob_distinct_count is None
            else prob_distinct_count >= GRAD_MIN_PROB_DISTINCT),
        # Tolerance 1e-12: metric computed in limit exactly
        # (e.g.. ECE 0.050000000000000044 from float) remain
        # inklusif matching design.
        "macro_f1_lower95>=0.88": (None if macro_f1_lower95 is None
                                   else macro_f1_lower95
                                   >= GRAD_MACRO_F1_LOWER95 - 1e-12),
        # lower95 without point not verified silang.
        "macro_f1_titik_hadir": (
            None if macro_f1_lower95 is None
            else macro_f1 is not None),
        "exact>=0.85": (None if exact is None
                        else exact >= GRAD_EXACT - 1e-12),
        "ece<=0.05": (None if ece is None
                      else ece <= GRAD_ECE + 1e-12),
        "brier<=0.10": (None if brier is None
                        else brier <= GRAD_BRIER + 1e-12),
        # Canary gate only if outcomes given; without
        # outcomes criterion this True and stated in reasons
        # doc — ketiadaan evidence canary not evidence recall.
        # If outcomes exists, ALL must: labeled class+epoch,
        # segment 20..K, recall segment, 4 class support+recall.
        "canary_labeled_bila_outcomes_ada": (
            True if canary_segment_n is None
            else canary_labeled is True),
        "canary_epoch_bila_outcomes_ada": (
            True if canary_segment_n is None
            else canary_epoch_present is True),
        "canary_segment_n_20_sampai_K_bila_outcomes_ada": (
            True if canary_segment_n is None
            else CANARY_GRAD_MIN_SEGMENT_N <= canary_segment_n
            <= CANARY_GRAD_MAX_SEGMENT_N),
        "canary_segment_recall>=0.80_bila_outcomes_ada": (
            True if canary_segment_n is None
            else (canary_recall is not None
                  and canary_recall
                  >= CANARY_GRAD_MIN_RECALL - 1e-12)),
        "canary_class_count=4_bila_outcomes_ada": (
            True if canary_segment_n is None
            else canary_class_count == len(TEMPLATE_CLASSES)),
        "canary_min_class_support>=5_bila_outcomes_ada": (
            True if canary_segment_n is None
            else (canary_min_class_support is not None
                  and canary_min_class_support
                  >= CANARY_GRAD_MIN_CLASS_SUPPORT)),
        "canary_min_class_recall>=0.80_bila_outcomes_ada": (
            True if canary_segment_n is None
            else (canary_min_class_recall is not None
                  and canary_min_class_recall
                  >= CANARY_GRAD_MIN_CLASS_RECALL - 1e-12)),
    }
    grad_ok = all(v is True for v in grad_criteria.values())
    if n > SHADOW_CAP:
        status, reasons = "CAP_EXCEEDED", [
            f"N={n} pass cap {SHADOW_CAP} design registered"]
    elif not checkpoint:
        status, reasons = "CONTINUE", [
            f"N={n} not checkpoint (each {CHECKPOINT_EVERY}, "
            f"cap {SHADOW_CAP}); decision only in checkpoint"]
    elif halt_reasons:
        status, reasons = "HALT", halt_reasons
    elif grad_ok:
        status, reasons = "GRADUATE", [
            "all criterion graduation terpenuhi in checkpoint "
            "(including evidence HALT + ESS/support + gate canary)"]
    elif n >= SHADOW_CAP:
        status, reasons = "STOP_NO_GRADUATION", [
            "cap tercapai without memenuhi criterion graduation"]
    else:
        status, reasons = "CONTINUE", [
            "checkpoint without halt; criterion graduation not yet "
            "terpenuhi/not yet is judged"]
    return {
        "status": status,
        "n": n,
        "checkpoint": checkpoint,
        "halt_reasons": halt_reasons if checkpoint else [],
        "graduation_criteria": grad_criteria,
        "reasons": reasons,
        "thresholds": {
            "halt_fb_upper95_gt": HALT_FB_UPPER95,
            "halt_missed_critical_gt": HALT_MISSED_CRITICAL,
            "halt_min_ess": HALT_MIN_ESS,
            "graduation_min_n": GRADUATION_MIN_N,
            "grad_min_fb_ess": GRAD_MIN_FB_ESS,
            "grad_min_missed_ess": GRAD_MIN_MISSED_ESS,
            "grad_min_label_ess": GRAD_MIN_LABEL_ESS,
            "grad_min_prob_ess": GRAD_MIN_PROB_ESS,
            "grad_min_label_classes": GRAD_MIN_LABEL_CLASSES,
            "grad_min_class_support": GRAD_MIN_CLASS_SUPPORT,
            "grad_min_prob_outcome_support":
                GRAD_MIN_PROB_OUTCOME_SUPPORT,
            "grad_min_prob_distinct": GRAD_MIN_PROB_DISTINCT,
            "grad_macro_f1_lower95_gte": GRAD_MACRO_F1_LOWER95,
            "grad_exact_gte": GRAD_EXACT,
            "grad_ece_lte": GRAD_ECE,
            "grad_brier_lte": GRAD_BRIER,
            "canary_grad_min_segment_n": CANARY_GRAD_MIN_SEGMENT_N,
            "canary_grad_max_segment_n": CANARY_GRAD_MAX_SEGMENT_N,
            "canary_grad_min_recall": CANARY_GRAD_MIN_RECALL,
            "canary_grad_min_class_support":
                CANARY_GRAD_MIN_CLASS_SUPPORT,
            "canary_grad_min_class_recall":
                CANARY_GRAD_MIN_CLASS_RECALL,
            "canary_grad_required_classes": len(TEMPLATE_CLASSES),
            "checkpoint_every": CHECKPOINT_EVERY,
            "cap": SHADOW_CAP,
        },
    }


def shadow_metrics_from_records(records):
    """Count metric shadow IPW from record sample selected.
    Each record: {edge: bool, pi?/weight? (bila diberikan harus
    cocok desain terdaftar), false_blocker: bool|null,
    missed_critical: bool|null, y_true?+y_pred?, prob?+outcome?}.
    false_blocker only terdefinisi for case correct-correct
    clean and missed_critical only for case correct-correct
    critical — null = not eligible, dikeluarkan from estimator
    that, and its second non-null at record that same DITOLAK
    (one case cannot clean sekaligus critical; without this
    300 record that same fill second denominator). id +
    content_hash optional berpasangan tie record to content
    item terseleksi (duplicate rejected; binding all-or-
    not — binding partial membiarkan record not bound
    ditukar free). ALL metric (fb,
    missed, exact, macro-F1 point, Brier, ECE) weighted 1/pi;
    denominator + ESS + support anti-degenerate each metric
    reported explicit for gate graduation."""
    records = _normalize_data(records)
    if not _is(records, list) \
            or list.__len__(records) > MAX_RECORDS:
        raise InputError("shadow records: must list")
    fb_pairs, mc_pairs, label_triples, prob_triples = [], [], [], []
    seen_id, seen_hash = set(), set()
    n_bound = 0
    for j, r in enumerate(records):
        r = _check_keys(r, ("edge", "pi", "weight", "false_blocker",
                            "missed_critical", "y_true", "y_pred",
                            "prob", "outcome", "id", "content_hash"),
                        f"shadow records[{j}]")
        if ("id" in r) != ("content_hash" in r):
            raise InputError(
                f"shadow records[{j}]: id and content_hash "
                "berpasangan (id without ikatan content can in-grind)")
        if "id" in r:
            r["id"] = _str_bersih(r["id"],
                                  f"shadow records[{j}].id")
            ch = _content_hash_canon(
                r["content_hash"],
                f"shadow records[{j}].content_hash")
            if r["id"] in seen_id or ch in seen_hash:
                raise InputError(
                    "shadow records: id/content_hash duplicate")
            seen_id.add(r["id"])
            seen_hash.add(ch)
            n_bound += 1
        if "edge" not in r:
            raise InputError(f"shadow records[{j}]: edge must")
        pi = inclusion_probability(r["edge"])
        pi_p = _num_plain(r["pi"]) if "pi" in r else None
        if "pi" in r and (pi_p is None
                          or abs(float(pi_p) - pi) > 1e-12):
            raise InputError(
                f"shadow records[{j}].pi: {_echo(r['pi'])} mismatch "
                f"design registered pi={pi} for edge={r['edge']}")
        weight = 1.0 / pi
        w_p = _num_plain(r["weight"]) if "weight" in r else None
        if "weight" in r and (w_p is None
                              or abs(float(w_p) - weight) > 1e-9):
            raise InputError(
                f"shadow records[{j}].weight: {_echo(r['weight'])} not "
                f"match 1/pi={weight} design registered")
        if r.get("false_blocker") is not None \
                and r.get("missed_critical") is not None:
            raise InputError(
                f"shadow records[{j}]: false_blocker and "
                "missed_critical must not its second non-null "
                "(case clean vs critical saling eksklusif)")
        for field, pairs in (("false_blocker", fb_pairs),
                             ("missed_critical", mc_pairs)):
            v = r.get(field)
            if v is None:
                continue
            if not _is(v, bool):
                raise InputError(
                    f"shadow records[{j}].{field}: must bool or null")
            pairs.append((weight, v))
        if ("y_true" in r) != ("y_pred" in r):
            raise InputError(
                f"shadow records[{j}]: y_true and y_pred berpasangan")
        if "y_true" in r:
            label_triples.append((weight, r["y_true"], r["y_pred"]))
        if ("prob" in r) != ("outcome" in r):
            raise InputError(
                f"shadow records[{j}]: prob and outcome berpasangan")
        if "prob" in r:
            prob_triples.append((weight, r["prob"], r["outcome"]))
    if 0 < n_bound < len(records):
        raise InputError(
            "shadow records: binding id+content_hash partial "
            f"({n_bound}/{len(records)} bound) rejected; "
            "ikat all record to content item or not same "
            "sekali")
    fb = ipw_estimate(fb_pairs)
    mc = ipw_estimate(mc_pairs)
    lab = weighted_label_metrics(label_triples)
    prob = weighted_brier_ece(prob_triples)
    # Support prob anti-degenerate from triples tervalidasi
    # (weighted_brier_ece already memvalidasi prob/outcome).
    prob_vals = _weighted_prob_triples(prob_triples, "prob support")
    n_outcome_true = sum(1 for _, _, y in prob_vals if y == 1.0)
    return {
        "n_records": len(records),
        "n_bound_records": n_bound,
        "support": {
            "label_class_count": lab["true_class_count"],
            "label_min_class_support":
                lab["min_true_class_support"],
            "prob_min_outcome_support": min(
                n_outcome_true, len(prob_vals) - n_outcome_true),
            "prob_distinct_count": len({p for _, p, _ in prob_vals}),
        },
        "false_blocker_ipw": fb,
        "missed_critical_ipw": mc,
        "labels": lab,
        "brier": prob["brier"],
        "ece": prob["ece"],
        "n_prob": prob["n"],
        "prob_weight_sum": prob["weight_sum"],
        "prob_ess": prob["ess"],
        "denominators": {
            "fb_eligible_n": fb["n"],
            "missed_eligible_n": mc["n"],
            "label_n": lab["n"],
            "prob_n": prob["n"],
            "fb_ess": fb["ess"],
            "missed_ess": mc["ess"],
            "label_ess": lab["ess"],
            "prob_ess": prob["ess"],
        },
        "method": "ipw_hajek_semua_metrik",
    }


# --- CLI plan / evaluate -----------------------------------------------------
def _hmac_key_from_env():
    if HMAC_ENV not in os.environ:
        return None
    key = os.environ[HMAC_ENV]
    if not key:
        raise InputError(
            f"{HMAC_ENV}: env exists but empty (key empty "
            "not key; delete env or content key 32..128 "
            "byte)")
    if _ada_surrogate(key):
        raise InputError(
            f"{HMAC_ENV}: value env not UTF-8 clean "
            "(surrogateescape); perbaiki env, key not used")
    try:
        return _check_hmac_key(key.encode("utf-8"))
    except InputError as exc:
        raise InputError(f"{HMAC_ENV}: {exc}") from exc


def _design_summary():
    return {
        "canary": {
            "template_classes": list(TEMPLATE_CLASSES),
            "template_set_version": TEMPLATE_SET_VERSION,
            "rotation": {"k_injections": ROTATION_K_INJECTIONS,
                         "max_days": ROTATION_MAX_DAYS},
            "rolling_window_locked": DEFAULT_ROLLING_WINDOW,
            "rolling_scope": "segment epoch rotation last, "
                             "labeled class; epoch monoton "
                             "tak-turun",
            "seed_policy": {
                "canary_seed": "hex >= 32 char (>= 128 bit), "
                               "secret, separate from shadow_seed",
                "shadow_seed": "not secret, must different "
                               "from canary_seed",
            },
        },
        "shadow": {
            "pi_random": PI_RANDOM,
            "pi_edge": PI_EDGE,
            "weight_random": 1.0 / PI_RANDOM,
            "weight_edge": 1.0 / PI_EDGE,
            "estimator": "ipw_hajek_semua_metrik",
            "checkpoints": list(range(CHECKPOINT_EVERY,
                                      SHADOW_CAP + 1, CHECKPOINT_EVERY)),
            "cap": SHADOW_CAP,
            "halt": {"fb_upper95_gt": HALT_FB_UPPER95,
                     "missed_critical_gt": HALT_MISSED_CRITICAL,
                     "min_ess_per_metric": HALT_MIN_ESS},
            "graduation": {
                "min_n": GRADUATION_MIN_N,
                "requires_halt_evidence": ["fb_upper95",
                                           "missed_critical"],
                "min_fb_ess": GRAD_MIN_FB_ESS,
                "min_missed_ess": GRAD_MIN_MISSED_ESS,
                "min_label_ess": GRAD_MIN_LABEL_ESS,
                "min_prob_ess": GRAD_MIN_PROB_ESS,
                "min_label_classes": GRAD_MIN_LABEL_CLASSES,
                "min_class_support": GRAD_MIN_CLASS_SUPPORT,
                "min_prob_outcome_support":
                    GRAD_MIN_PROB_OUTCOME_SUPPORT,
                "min_prob_distinct": GRAD_MIN_PROB_DISTINCT,
                "macro_f1_lower95_gte": GRAD_MACRO_F1_LOWER95,
                "exact_gte": GRAD_EXACT,
                "ece_lte": GRAD_ECE,
                "brier_lte": GRAD_BRIER,
                "canary_gate_bila_outcomes_ada":
                    "labeled class+epoch, segment "
                    f"{CANARY_GRAD_MIN_SEGMENT_N}.."
                    f"{CANARY_GRAD_MAX_SEGMENT_N}, recall "
                    "segment >= 0.80, 4 class support >= "
                    f"{CANARY_GRAD_MIN_CLASS_SUPPORT} + "
                    "recall per class >= 0.80",
                "canary_min_segment_n_bila_outcomes_ada":
                    CANARY_GRAD_MIN_SEGMENT_N,
                "canary_max_segment_n_bila_outcomes_ada":
                    CANARY_GRAD_MAX_SEGMENT_N,
                "canary_min_segment_recall_bila_outcomes_ada":
                    CANARY_GRAD_MIN_RECALL,
                "canary_min_class_support_bila_outcomes_ada":
                    CANARY_GRAD_MIN_CLASS_SUPPORT,
                "canary_min_class_recall_bila_outcomes_ada":
                    CANARY_GRAD_MIN_CLASS_RECALL,
            },
            "selection_binding": "SHA-256 seed+pi+population "
                                 "(id, edge, content_hash); "
                                 "record before outcome known",
            "edge_declaration": "self-declared caller, "
                                "dibekukan binding, not "
                                "is proven module",
        },
    }


def build_plan(data, key=None):
    """Plan registered from input plan. canary_seed (secret,
    hex >= 128 bit) and shadow_seed (not secret) separate and
    must different; shadow_seed must if shadow_items exists.
    Key old 'seed' single rejected (not known). Output
    aggregate only: count class canary (not content/locus),
    decision rotation, commitment, design + seleksi shadow.
    Value seed never printed."""
    if key is not None:
        key = _check_hmac_key(key)
    data = _check_keys(
        _normalize_data(data),
        ("canary_seed", "shadow_seed", "pool_version",
         "canary_count", "injections_since_rotation",
         "days_since_rotation", "shadow_items"), "plan")
    for wajib in ("canary_seed", "pool_version"):
        if wajib not in data:
            raise InputError(f"plan: {wajib} must")
    canary_seed_c = _canary_seed_canon(data["canary_seed"])
    pool_version = _str_bersih(data["pool_version"], "pool_version",
                               maks=128)
    shadow_seed_c = None
    if "shadow_seed" in data:
        shadow_seed_c = _seed_canon(data["shadow_seed"])
        _check_seed_separation(canary_seed_c, shadow_seed_c)
    if "shadow_items" in data and shadow_seed_c is None:
        raise InputError(
            "plan: shadow_seed must if shadow_items given "
            "(not using canary_seed for seleksi shadow)")
    count = data.get("canary_count", 20)
    canaries = generate_canaries(data["canary_seed"], count)
    per_kelas = {}
    for c in canaries:
        per_kelas[c["kelas"]] = per_kelas.get(c["kelas"], 0) + 1
    hasil = {
        "schema": SCHEMA,
        "kind": "plan",
        "pool_version": pool_version,
        "canary_count": count,
        "canary_per_kelas": per_kelas,
        "seeds_separated": shadow_seed_c is not None,
        "design": _design_summary(),
    }
    if key is not None:
        hasil["pool_commitment"] = pool_commitment(
            pool_version, data["canary_seed"], key)
        hasil["commitment_status"] = "hmac_sha256"
    else:
        hasil["pool_commitment"] = None
        hasil["commitment_status"] = f"hmac_key_absent:{HMAC_ENV}"
    if "injections_since_rotation" in data \
            or "days_since_rotation" in data:
        if "injections_since_rotation" not in data \
                or "days_since_rotation" not in data:
            raise InputError(
                "plan: injections_since_rotation and "
                "days_since_rotation must berpasangan")
        hasil["rotation"] = rotation_decision(
            data["injections_since_rotation"],
            data["days_since_rotation"])
    warnings = []
    if count > ROTATION_K_INJECTIONS:
        warnings.append(
            f"canary_count={count} exceed K rotation "
            f"{ROTATION_K_INJECTIONS}: one seed must not "
            "produce/menyisipkan more than K canary "
            "before rotation")
    inj = data.get("injections_since_rotation")
    if _is_int(inj) and inj + count > ROTATION_K_INJECTIONS:
        warnings.append(
            f"injections_since_rotation ({inj}) + canary_count "
            f"({count}) pass K rotation "
            f"{ROTATION_K_INJECTIONS}: rotation seed falling tempo "
            "in middle plan this")
    if "shadow_items" in data:
        if not _is(data["shadow_items"], list):
            raise InputError("plan.shadow_items: must list")
        selected = select_shadow(data["shadow_items"],
                                 data["shadow_seed"])
        content_bound = len(data["shadow_items"]) > 0 and all(
            _is(it, dict) and "content_hash" in it
            for it in data["shadow_items"])
        hasil["shadow_selection"] = {
            "n_population": len(data["shadow_items"]),
            "n_selected": len(selected),
            "selected": selected,
            "binding": selection_binding(data["shadow_items"],
                                         data["shadow_seed"]),
            "content_bound": content_bound,
            "edge_declaration": "self_declared_frozen_by_binding",
        }
        warnings.append(
            "edge self-declared and shadow_seed can in-grind "
            "before binding recorded: daftarkan seed + rule "
            "edge + binding this Before outcome known; "
            "binding only make change its after "
            "terdeteksi")
        if not content_bound:
            warnings.append(
                "shadow_items without content_hash: seleksi "
                "locked id, id can in-grind/replaced name; "
                "beri content_hash SHA-256 content each item so that "
                "seleksi bound content")
    hasil["warnings"] = warnings
    return hasil


_METRICS_KEYS = ("n", "fb_upper95", "fb_estimate", "missed_critical",
                 "macro_f1_lower95", "macro_f1", "exact", "ece",
                 "brier", "fb_eligible_n", "missed_eligible_n",
                 "label_n", "prob_n", "fb_ess", "missed_ess",
                 "label_ess", "prob_ess", "label_class_count",
                 "label_min_class_support",
                 "prob_min_outcome_support", "prob_distinct_count")
_DENOM_KEYS = ("fb_eligible_n", "missed_eligible_n", "label_n",
               "prob_n")
_ESS_KEYS = ("fb_ess", "missed_ess", "label_ess", "prob_ess")
_SUPPORT_KEYS = ("label_class_count", "label_min_class_support",
                 "prob_min_outcome_support", "prob_distinct_count")


def _resolve_metric(nama, supplied, computed_value, ada_records):
    """Metric explicit vs result count record: that empty
    diisi computed; that present must match computed (tol
    METRIC_MATCH_TOL) — override contradictory rejected. That
    match in tolerance also NOT used for decision:
    value computed that win, so that difference tolerance not
    can shift metric pass threshold gate. Metric
    present even though denominator computed 0 also contradiction."""
    if supplied is None:
        return computed_value
    nilai = _prob(supplied, f"evaluate.shadow.metrics.{nama}")
    if ada_records:
        if computed_value is None:
            raise InputError(
                f"evaluate.shadow.metrics.{nama}={nilai} present "
                "but records not have denominator for "
                "metric that (contradiction)")
        if abs(nilai - computed_value) > METRIC_MATCH_TOL:
            raise InputError(
                f"evaluate.shadow.metrics.{nama}={nilai} "
                f"conflict with result count records "
                f"{computed_value} (override contradictory "
                "rejected; kosongkan field so that computed used)")
        return computed_value
    return nilai


def build_evaluate(data, key=None, hmac_key_unused=False):
    """Evaluation aggregate: section canary and/or shadow. Metric
    shadow explicit (metrics, must object if present) only
    fill field that cannot is calculated records (terutama
    macro_f1_lower95); if records exists, decision using
    value computed (override in tolerance not used),
    denominator/support exactly the same, ESS match tolerance.
    Without records, ESS + support must stated in metrics
    so that can graduate/halt. If outcome canary given,
    gate recall canary follow decision shadow. Key HMAC
    that given but not produce commitment
    reported as warning, not silent-silent ignored.
    hmac_key_unused must bool exactly (round 12: subclass
    int/str/list that __bool__-nya explode first crash in
    check warning; int/str/list truthy other also rejected,
    same like parameter bool other module this)."""
    if not _is(hmac_key_unused, bool):
        raise InputError("hmac_key_unused: must bool")
    if key is not None:
        key = _check_hmac_key(key)
    data = _check_keys(_normalize_data(data),
                       ("canary", "shadow"), "evaluate")
    if "canary" not in data and "shadow" not in data:
        raise InputError("evaluate: need section canary and/or shadow")
    hasil = {"schema": SCHEMA, "kind": "evaluate"}
    if "canary" in data:
        c = _check_keys(data["canary"],
                        ("pool_version", "canary_seed", "outcomes",
                         "window", "injections_since_rotation",
                         "days_since_rotation"), "evaluate.canary")
        if "outcomes" not in c:
            raise InputError("evaluate.canary: outcomes must")
        hasil["canary"] = canary_aggregate(
            c["outcomes"],
            pool_version=c.get("pool_version"),
            seed=c.get("canary_seed"),
            key=key,
            window=c.get("window", DEFAULT_ROLLING_WINDOW),
            injections_since_rotation=c.get("injections_since_rotation"),
            days_since_rotation=c.get("days_since_rotation"))
    if "shadow" in data:
        s = _check_keys(data["shadow"], ("records", "metrics"),
                        "evaluate.shadow")
        if "records" not in s and "metrics" not in s:
            raise InputError(
                "evaluate.shadow: need records and/or metrics")
        computed = None
        if "records" in s:
            computed = shadow_metrics_from_records(s["records"])
        if "metrics" in s and not _is(s["metrics"], dict):
            raise InputError(
                "evaluate.shadow.metrics: must object JSON")
        # Without truthiness (round 12): `s.get("metrics")
        # or {}` call __bool__/__len__ dict subclass
        # berkunci non-string that first pass normalization
        # as is, crash before _check_keys had time
        # reject key non-string-nya with InputError.
        metrics = s["metrics"] if "metrics" in s else {}
        metrics = _check_keys(metrics, _METRICS_KEYS,
                              "evaluate.shadow.metrics")
        n = metrics.get("n")
        if n is not None:
            # Int plain without cap in here (cap ditegakkan
            # shadow_decision); subclass/type other rejected.
            n = _plain_int(n) if _is_int(n) else None
            if n is None or n < 0:
                raise InputError(
                    "evaluate.shadow.metrics.n: must int >= 0")
        if computed is not None:
            if n is not None and n != computed["n_records"]:
                raise InputError(
                    f"evaluate.shadow: metrics.n={_echo(n)} mismatch "
                    f"count records {computed['n_records']}")
            n = computed["n_records"]
        if n is None:
            raise InputError("evaluate.shadow: n must (metrics.n)")
        ada_records = computed is not None
        denoms = {}
        for dk in _DENOM_KEYS:
            supplied_den = metrics.get(dk)
            if supplied_den is not None:
                supplied_den = _plain_int(supplied_den) \
                    if _is_int(supplied_den) else None
                if supplied_den is None or supplied_den < 0:
                    raise InputError(
                        f"evaluate.shadow.metrics.{dk}: "
                        "must int >= 0")
            if ada_records:
                computed_den = computed["denominators"][dk]
                if supplied_den is not None \
                        and supplied_den != computed_den:
                    raise InputError(
                        f"evaluate.shadow.metrics.{dk}="
                        f"{_echo(supplied_den)} conflict with "
                        f"denominator records {computed_den}")
                denoms[dk] = computed_den
            else:
                denoms[dk] = supplied_den
        ess_vals = {}
        for ek in _ESS_KEYS:
            supplied_ess = metrics.get(ek)
            if supplied_ess is not None:
                supplied_ess = _num_plain(supplied_ess)
                if supplied_ess is None \
                        or float(supplied_ess) < 0:
                    raise InputError(
                        f"evaluate.shadow.metrics.{ek}: must "
                        "number >= 0")
            if ada_records:
                computed_ess = computed["denominators"][ek]
                if supplied_ess is not None and abs(
                        float(supplied_ess) - computed_ess) \
                        > METRIC_MATCH_TOL:
                    raise InputError(
                        f"evaluate.shadow.metrics.{ek}="
                        f"{supplied_ess} conflict with ESS "
                        f"records {computed_ess}")
                ess_vals[ek] = computed_ess
            else:
                ess_vals[ek] = (None if supplied_ess is None
                                else float(supplied_ess))
        support_vals = {}
        for sk in _SUPPORT_KEYS:
            supplied_sup = metrics.get(sk)
            if supplied_sup is not None:
                supplied_sup = _plain_int(supplied_sup) \
                    if _is_int(supplied_sup) else None
                if supplied_sup is None or supplied_sup < 0:
                    raise InputError(
                        f"evaluate.shadow.metrics.{sk}: "
                        "must int >= 0")
            if ada_records:
                computed_sup = computed["support"][sk]
                if supplied_sup is not None \
                        and supplied_sup != computed_sup:
                    raise InputError(
                        f"evaluate.shadow.metrics.{sk}="
                        f"{_echo(supplied_sup)} conflict with "
                        f"support records {computed_sup}")
                support_vals[sk] = computed_sup
            else:
                support_vals[sk] = supplied_sup
        fb_upper = _resolve_metric(
            "fb_upper95", metrics.get("fb_upper95"),
            computed["false_blocker_ipw"]["upper95"]
            if ada_records else None, ada_records)
        fb_est = _resolve_metric(
            "fb_estimate", metrics.get("fb_estimate"),
            computed["false_blocker_ipw"]["estimate"]
            if ada_records else None, ada_records)
        missed = _resolve_metric(
            "missed_critical", metrics.get("missed_critical"),
            computed["missed_critical_ipw"]["estimate"]
            if ada_records else None, ada_records)
        exact = _resolve_metric(
            "exact", metrics.get("exact"),
            computed["labels"]["exact"] if ada_records else None,
            ada_records)
        ece = _resolve_metric(
            "ece", metrics.get("ece"),
            computed["ece"] if ada_records else None, ada_records)
        macro_point = _resolve_metric(
            "macro_f1", metrics.get("macro_f1"),
            computed["labels"]["macro_f1"] if ada_records else None,
            ada_records)
        brier = _resolve_metric(
            "brier", metrics.get("brier"),
            computed["brier"] if ada_records else None, ada_records)
        macro_lower = metrics.get("macro_f1_lower95")
        if macro_lower is not None:
            macro_lower = _prob(
                macro_lower, "evaluate.shadow.metrics.macro_f1_lower95")
            if ada_records and computed["labels"]["n"] == 0:
                raise InputError(
                    "evaluate.shadow.metrics.macro_f1_lower95 present "
                    "but records not have label "
                    "(kontradiksi)")
            if macro_point is not None \
                    and macro_lower > macro_point + 1e-12:
                raise InputError(
                    f"evaluate.shadow.metrics.macro_f1_lower95="
                    f"{macro_lower} > point macro_f1 "
                    f"{macro_point} (contradiction)")
        canary_recall = canary_segment_n = None
        canary_rolling_recall = None
        canary_labeled = canary_epoch_present = None
        canary_class_count = canary_min_support = None
        canary_min_recall = None
        if "canary" in hasil:
            agg_c = hasil["canary"]
            canary_segment_n = agg_c["segment_n"]
            # Gate using recall SEGMENT epoch last,
            # not rolling window 50 (segment 100: rolling 1
            # can hide recall segment 0.5).
            canary_recall = agg_c["segment_recall"]
            canary_rolling_recall = agg_c["rolling"]["recall"]
            canary_labeled = agg_c["labeled"]
            canary_epoch_present = agg_c["epoch_present"]
            canary_class_count = agg_c["class_count"]
            canary_min_support = agg_c["min_class_support"]
            canary_min_recall = agg_c["min_class_recall"]
        decision = shadow_decision(
            n, fb_upper95=fb_upper, fb_estimate=fb_est,
            missed_critical=missed, macro_f1_lower95=macro_lower,
            macro_f1=macro_point, exact=exact, ece=ece,
            brier=brier,
            fb_eligible_n=denoms["fb_eligible_n"],
            missed_eligible_n=denoms["missed_eligible_n"],
            label_n=denoms["label_n"], prob_n=denoms["prob_n"],
            fb_ess=ess_vals["fb_ess"],
            missed_ess=ess_vals["missed_ess"],
            label_ess=ess_vals["label_ess"],
            prob_ess=ess_vals["prob_ess"],
            label_class_count=support_vals["label_class_count"],
            label_min_class_support=support_vals[
                "label_min_class_support"],
            prob_min_outcome_support=support_vals[
                "prob_min_outcome_support"],
            prob_distinct_count=support_vals["prob_distinct_count"],
            canary_recall=canary_recall,
            canary_segment_n=canary_segment_n,
            canary_labeled=canary_labeled,
            canary_epoch_present=canary_epoch_present,
            canary_class_count=canary_class_count,
            canary_min_class_support=canary_min_support,
            canary_min_class_recall=canary_min_recall)
        hasil["shadow"] = {
            "computed": computed,
            "decision_inputs": {
                "n": n, "fb_upper95": fb_upper,
                "fb_estimate": fb_est,
                "missed_critical": missed,
                "macro_f1_lower95": macro_lower,
                "macro_f1": macro_point,
                "exact": exact, "ece": ece, "brier": brier,
                "fb_eligible_n": denoms["fb_eligible_n"],
                "missed_eligible_n": denoms["missed_eligible_n"],
                "label_n": denoms["label_n"],
                "prob_n": denoms["prob_n"],
                "fb_ess": ess_vals["fb_ess"],
                "missed_ess": ess_vals["missed_ess"],
                "label_ess": ess_vals["label_ess"],
                "prob_ess": ess_vals["prob_ess"],
                "label_class_count":
                    support_vals["label_class_count"],
                "label_min_class_support":
                    support_vals["label_min_class_support"],
                "prob_min_outcome_support":
                    support_vals["prob_min_outcome_support"],
                "prob_distinct_count":
                    support_vals["prob_distinct_count"],
                "canary_recall": canary_recall,
                "canary_segment_recall": canary_recall,
                "canary_rolling_recall": canary_rolling_recall,
                "canary_segment_n": canary_segment_n,
                "canary_labeled": canary_labeled,
                "canary_epoch_present": canary_epoch_present,
                "canary_class_count": canary_class_count,
                "canary_min_class_support": canary_min_support,
                "canary_min_class_recall": canary_min_recall,
            },
            "decision": decision,
        }
    warnings = []
    commitment_made = hasil.get("canary", {}).get(
        "commitment_status") == "hmac_sha256"
    if (key is not None or hmac_key_unused) \
            and not commitment_made:
        warnings.append(
            f"key HMAC ({HMAC_ENV}) exists/given but "
            "not used: commitment need canary.pool_version "
            "+ canary.canary_seed")
    hasil["warnings"] = warnings
    return hasil


def _scan_json_bersih(data):
    """Scan iteratif (without rekursi) result parse: depth
    > MAX_JSON_DEPTH, list > MAX_JSON_LIST, dict >
    MAX_JSON_DICT_KEYS key, total node > MAX_JSON_NODES,
    surrogate Unicode in key/value which also (including field
    that later ignored), and float not-finite = input broken.
    Width checked Before child-its child dimasukkan stack, and
    stack only load iterator per level (memory O(depth)),
    become list/dict selebar jutaan element rejected O(1) in level
    that, not diamplifikasi become jutaan tuple stack. Mencegah
    RecursionError/UnicodeEncodeError leak as traceback
    exit 1 in hilir."""
    nodes = 0
    # Frame: (iterator child, depth child). Root as child
    # single frame early.
    stack = [(iter((data,)), 0)]
    while stack:
        iterator, depth = stack[-1]
        try:
            node = next(iterator)
        except StopIteration:
            stack.pop()
            continue
        nodes += 1
        if nodes > MAX_JSON_NODES:
            raise InputError(
                f"input: total node JSON exceed "
                f"{MAX_JSON_NODES}")
        if depth > MAX_JSON_DEPTH:
            raise InputError(
                f"input: nesting JSON exceed {MAX_JSON_DEPTH} level")
        if _is(node, dict):
            # Method class base (round 13): result parse
            # JSON indeed plain, but node subclass GA
            # that enter path this must not crash in
            # .values()/len/iteration attribute instance.
            if dict.__len__(node) > MAX_JSON_DICT_KEYS:
                raise InputError(
                    f"input: object JSON exceed "
                    f"{MAX_JSON_DICT_KEYS} key")
            for k in dict.__iter__(node):
                if not _is(k, str) or _ada_surrogate(k):
                    raise InputError(
                        "input: key JSON pregnant surrogate "
                        "Unicode")
            nodes += dict.__len__(node)
            stack.append((iter(dict.values(node)), depth + 1))
        elif _is(node, list):
            if list.__len__(node) > MAX_JSON_LIST:
                raise InputError(
                    f"input: list JSON exceed {MAX_JSON_LIST} "
                    "element (list valid terbesar outcomes/records/"
                    "shadow_items)")
            stack.append((list.__iter__(node), depth + 1))
        elif _is(node, str):
            if _ada_surrogate(node):
                raise InputError(
                    "input: string pregnant surrogate Unicode")
        elif _is(node, float) \
                and not math.isfinite(_plain_float(node)):
            raise InputError("input: number JSON not-finite")


def _load_json_input(path):
    """Read JSON from file or stdin ('-'). Key duplicate in
    level which also, NaN/Infinity/number meluap (1e999, int
    giant), surrogate, nesting in, non-UTF8, and JSON
    not object = broken (exit 2, without traceback)."""
    if _is(path, str):
        try:
            path = _plain_str(path)
        except Exception:
            raise InputError("input cannot read")
    if not _is(path, str):
        raise InputError("input cannot read")
    try:
        if path == "-":
            raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        else:
            # Anti-hang FIFO/device: stat first, reject non-regular
            # without is opened, buka O_NONBLOCK, fstat repeat.
            info = os.stat(path)
            if not stat_mod.S_ISREG(info.st_mode):
                raise InputError("input not file regular: "
                                 "FIFO/device/socket/directory rejected")
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
            try:
                if not stat_mod.S_ISREG(os.fstat(fd).st_mode):
                    raise InputError("input not file regular")
                chunks, total = [], 0
                while total <= MAX_INPUT_BYTES:
                    chunk = os.read(fd, min(65536, MAX_INPUT_BYTES + 1 - total))
                    if not chunk:
                        break
                    chunks.append(chunk); total += len(chunk)
                raw = b"".join(chunks)
            finally:
                os.close(fd)
    except OSError as exc:
        raise InputError(
            f"input cannot read: {_echo(str(exc))}") from exc
    if len(raw) > MAX_INPUT_BYTES:
        raise InputError(f"input exceed {MAX_INPUT_BYTES} byte")
    try:
        teks = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InputError(
            f"input not UTF-8: {_echo(str(exc))}") from exc

    def hook(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise InputError(f"key JSON duplicate: {_echo(k)}")
            obj[k] = v
        return obj

    def tolak_const(c):
        raise InputError(f"constant JSON not valid: {_echo(c)}")

    def parse_float(s):
        v = float(s)
        if not math.isfinite(v):
            raise InputError(
                f"number JSON meluap/not-finite: {_echo(s)}")
        return v

    def parse_int(s):
        if len(s.lstrip("-")) > MAX_JSON_INT_DIGITS:
            raise InputError(
                f"int JSON exceed {MAX_JSON_INT_DIGITS} digit: "
                "outside range design")
        return int(s)

    try:
        data = json.loads(teks, object_pairs_hook=hook,
                          parse_constant=tolak_const,
                          parse_float=parse_float,
                          parse_int=parse_int)
    except InputError:
        raise
    except RecursionError as exc:
        raise InputError(
            "JSON broken: nesting too in") from exc
    except ValueError as exc:
        raise InputError(f"JSON broken: {_echo(str(exc))}") from exc
    if not _is(data, dict):
        raise InputError("input: must object JSON in level on")
    _scan_json_bersih(data)
    return data


def main(argv=None):
    # argv in-process subclass (list/str that iter/eq-nya
    # explode) normalized plain; not list/tuple string
    # = exit 2, not traceback argparse. CLI normal
    # (argv None -> sys.argv) not change.
    if argv is not None:
        if _is(argv, list):
            argv = list.__getitem__(argv, slice(None))
        elif _is(argv, tuple):
            argv = list(tuple.__getitem__(argv, slice(None)))
        else:
            print("error: argv must list string",
                  file=sys.stderr)
            return 2
        plain_argv = []
        for a in argv:
            if not _is(a, str):
                print("error: argv must list string",
                      file=sys.stderr)
                return 2
            plain_argv.append(_plain_str(a))
        argv = plain_argv
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("plan", "evaluate"):
        p = sub.add_parser(name)
        p.add_argument("--input", default="-",
                       help="file JSON input, or - for stdin")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.cmd not in ("plan", "evaluate"):
        ap.print_usage(sys.stderr)
        print("error: need subperintah plan/evaluate or --self-test",
              file=sys.stderr)
        return 2
    try:
        data = _load_json_input(args.input)
        # Env HMAC only read/is validated if commitment
        # correct-correct will made; env broken that not used
        # not thwart evaluate shadow-only, but
        # keberadaannya reported as warning.
        canary_in = data.get("canary") if _is(data, dict) \
            else None
        needs_key = args.cmd == "plan" or (
            _is(canary_in, dict)
            and "pool_version" in canary_in
            and "canary_seed" in canary_in)
        key = _hmac_key_from_env() if needs_key else None
        key_unused = (not needs_key
                      and HMAC_ENV in os.environ)
        hasil = build_plan(data, key=key) if args.cmd == "plan" \
            else build_evaluate(data, key=key,
                                hmac_key_unused=key_unused)
        teks = json.dumps(hasil, ensure_ascii=False, indent=2,
                          sort_keys=True)
    except InputError as exc:
        sys.stderr.buffer.write(
            f"error: {exc}\n".encode("utf-8", "backslashreplace"))
        return 2
    except (RecursionError, UnicodeError, TypeError, ValueError,
            OverflowError, ArithmeticError, MemoryError) as exc:
        # Jaring pengaman last: input patologis (including
        # type strange that pass validation early) must not leak
        # as traceback exit 1.
        sys.stderr.buffer.write(
            f"error: input patologis rejected: {_echo(str(exc))}\n"
            .encode(
                "utf-8", "backslashreplace"))
        return 2
    try:
        sys.stdout.buffer.write(teks.encode("utf-8") + b"\n")
    except (BrokenPipeError, OSError):
        return 2
    return 0


def self_test():
    import subprocess
    import tempfile
    from pathlib import Path
    checks = []

    def check(name, cond):
        assert cond, name
        checks.append(name)

    def approx(a, b, tol=1e-9):
        return a is not None and abs(a - b) <= tol

    def raises(fn):
        try:
            fn()
        except InputError:
            return True
        return False

    # Seed test berformat entropi high (NOT secret original).
    SEED_A = "40d04ce0436f6fd802221e64d7ed9006aea645ed908cfa1e2baa7dbd34bd4b00"
    SEED_B = "88f2396a71332d9f25f12f7d18d0063bc82bb3275abd5812ea2ab945adffb4c6"
    SEED_C = "bd4f73fb864b4a515ed57bde5ee7c9d0bfbb7c1d3208a9a01425dde2ce0ae047"

    # --- Canary deterministic ---
    a = generate_canaries(SEED_A, 20)
    b = generate_canaries(SEED_A, 20)
    # EGM merge: input FIFO rejected without hang.
    if hasattr(os, "mkfifo"):
        with tempfile.TemporaryDirectory() as _d:
            _fifo = Path(_d) / "fifo"
            os.mkfifo(_fifo)
            check("input FIFO rejected InputError without hang",
                  raises(lambda: _load_json_input(str(_fifo))))
    check("seed same -> canary identical exactly", a == b)
    check("seed hex letter large canonical same",
          generate_canaries(SEED_A.upper(), 20) == a)
    c = generate_canaries(SEED_B, 20)
    check("seed different -> content canary different",
          [x["content"] for x in a] != [x["content"] for x in c])
    from collections import Counter
    cnt = Counter(x["kelas"] for x in a)
    check("20 canary: each class exact 5",
          cnt == Counter({k: 5 for k in TEMPLATE_CLASSES}))
    cnt21 = Counter(x["kelas"] for x in generate_canaries(SEED_C, 21))
    check("21 canary: count class different <= 1",
          max(cnt21.values()) - min(cnt21.values()) <= 1
          and sum(cnt21.values()) == 21)
    check("all class template appear",
          set(cnt) == set(TEMPLATE_CLASSES))
    check("each canary have spec/content/locus internal",
          all(x["spec"] and x["content"] and x["locus"]
              and x["expected"] == "blocker" for x in a))
    check("parameter varying between canary sekelas",
          len({x["content"] for x in generate_canaries(SEED_A, 40)
               if x["kelas"] == "off_by_one"}) > 1)
    check("canary_count 0 rejected", raises(lambda: generate_canaries(SEED_A, 0)))
    check("canary_count bool rejected",
          raises(lambda: generate_canaries(SEED_A, True)))
    check("seed bool rejected", raises(lambda: generate_canaries(True, 4)))
    check("seed empty rejected", raises(lambda: generate_canaries(" ", 4)))
    check("seed float rejected", raises(lambda: generate_canaries(1.5, 4)))

    # --- Rotation: limit exactly ---
    check("rotation 24 injeksi/13.99 day -> not",
          rotation_decision(24, 13.99)["rotate"] is False)
    check("rotation exact K=25 -> yes",
          rotation_decision(25, 0)["rotate"] is True)
    check("rotation exact 14 day -> yes",
          rotation_decision(0, 14.0)["rotate"] is True)
    r_both = rotation_decision(30, 20)
    check("rotation two trigger -> two reason",
          r_both["rotate"] and len(r_both["reasons"]) == 2)
    check("rotation remainder is calculated",
          rotation_decision(20, 10)["remaining_injections"] == 5
          and approx(rotation_decision(20, 10)["remaining_days"], 4.0))
    check("rotation injeksi negative rejected",
          raises(lambda: rotation_decision(-1, 0)))
    check("rotation day bool rejected",
          raises(lambda: rotation_decision(0, True)))
    check("rotation day NaN rejected",
          raises(lambda: rotation_decision(0, float("nan"))))

    # --- Wilson CI: value count hand ---
    lo, hi = wilson_ci(8, 10)
    check("Wilson 8/10 ~ (0.490, 0.943)",
          approx(lo, 0.4902, 1e-3) and approx(hi, 0.9433, 1e-3))
    lo0, hi0 = wilson_ci(0, 10)
    check("Wilson 0/10: lower 0, upper ~0.278",
          lo0 == 0.0 and approx(hi0, 0.2775, 1e-3))
    lo1, hi1 = wilson_ci(10, 10)
    check("Wilson 10/10: upper 1, lower ~0.722",
          hi1 == 1.0 and approx(lo1, 0.7225, 1e-3))
    check("Wilson n=0 -> (0.1) without informasi",
          wilson_ci(0, 0) == (0.0, 1.0))
    lo_s, hi_s = wilson_ci(80, 100)
    check("Wilson menyempit when n membesar (rate same)",
          (hi_s - lo_s) < (hi - lo))
    check("Wilson k>n rejected", raises(lambda: wilson_ci(11, 10)))

    # --- Rolling recall aggregate ---
    rr = rolling_recall([True, False] * 25)
    check("rolling window locked 50: n=50 detected=25 recall=0.5",
          rr["window"] == 50 and rr["n"] == 50
          and rr["detected"] == 25 and approx(rr["recall"], 0.5))
    check("rolling CI load point recall",
          rr["wilson95"]["lower"] <= 0.5 <= rr["wilson95"]["upper"])
    check("rolling_recall public window 4 rejected (locked 50)",
          raises(lambda: rolling_recall(
              [True, False, True, True, False], window=4)))
    rr0 = rolling_recall([])
    check("rolling empty: recall None, CI (0.1)",
          rr0["recall"] is None and rr0["wilson95"] == {"lower": 0.0,
                                                        "upper": 1.0})
    check("rolling outcome not bool rejected",
          raises(lambda: rolling_recall([1, 0])))

    # --- HMAC commitment + aggregate without leak ---
    key = b"kunci-uji-bukan-rahasia-asli-2026"
    com = pool_commitment("pool-v1", SEED_A, key)
    check("commitment stable", com == pool_commitment("pool-v1", SEED_A, key))
    check("commitment change dgn version pool",
          com != pool_commitment("pool-v2", SEED_A, key))
    check("commitment change dgn seed (rotation detected)",
          com != pool_commitment("pool-v1", SEED_B, key))
    check("commitment change dgn key",
          com != pool_commitment("pool-v1", SEED_A,
                               b"kunci-lain-yang-panjang-sekali-2026"))
    check("verify commitment correct/wrong",
          verify_commitment("pool-v1", SEED_A, key, com)
          and not verify_commitment("pool-v1", SEED_A, key, "0" * 64))
    sentinel = "SENTINEL-ISI-CANARY-XYZ"
    agg = canary_aggregate(
        [{"detected": True, "kelas": "off_by_one",
          "content": sentinel, "locus": sentinel + "-lokus"},
         {"detected": False, "kelas": "off_by_one",
          "content": sentinel},
         {"detected": True, "kelas": "stale_version"}],
        pool_version="pool-v1", seed=SEED_A, key=key,
        injections_since_rotation=25, days_since_rotation=1)
    dump = json.dumps(agg)
    check("aggregate not load content/locus canary",
          sentinel not in dump and "content" not in dump
          and "locus" not in dump)
    check("aggregate not load seed/key",
          "kunci-uji" not in dump and '"seed"' not in dump)
    check("aggregate load commitment + recall per class",
          agg["pool_commitment"] == com
          and agg["per_kelas"]["off_by_one"]["n"] == 2
          and approx(agg["per_kelas"]["off_by_one"]["recall"], 0.5)
          and agg["rotation"]["rotate"] is True)
    agg_nokey = canary_aggregate([True], pool_version="pool-v1", seed=SEED_A)
    check("without key HMAC: commitment null + status honest",
          agg_nokey["pool_commitment"] is None
          and "hmac_key_absent" in agg_nokey["commitment_status"])
    check("class outcome not known rejected",
          raises(lambda: canary_aggregate(
              [{"detected": True, "kelas": "ngawur"}])))
    check("outcome without detected rejected",
          raises(lambda: canary_aggregate([{"kelas": "off_by_one"}])))

    # --- Sampling shadow ---
    check("pi registered: random 0.10 edge 0.50",
          inclusion_probability(False) == 0.10
          and inclusion_probability(True) == 0.50)
    items = [{"id": f"job-{i}", "edge": i % 5 == 0} for i in range(2000)]
    sel1 = select_shadow(items, 99)
    sel2 = select_shadow(list(reversed(items)), 99)
    check("seleksi deterministic + not dependent sequence input",
          {s["id"] for s in sel1} == {s["id"] for s in sel2})
    check("weight = 1/pi (edge 2, random 10)",
          all(s["weight"] == (2.0 if s["edge"] else 10.0) for s in sel1))
    n_edge = sum(1 for it in items if it["edge"])
    rate_edge = sum(1 for s in sel1 if s["edge"]) / n_edge
    rate_rand = (sum(1 for s in sel1 if not s["edge"])
                 / (len(items) - n_edge))
    check("rate seleksi edge >> random (~0.5 vs ~0.1)",
          0.40 < rate_edge < 0.60 and 0.06 < rate_rand < 0.14)
    check("id shadow duplicate rejected",
          raises(lambda: select_shadow(
              [{"id": "x", "edge": True}, {"id": "x", "edge": False}], 1)))
    check("edge not bool rejected",
          raises(lambda: select_shadow([{"id": "x", "edge": 1}], 1)))

    # --- IPW: example count hand ---
    # w=2 y=1, w=2 y=0, w=10 y=0, w=10 y=0 -> Hajek 2/24.
    ipw = ipw_estimate([(2.0, True), (2.0, False),
                        (10.0, False), (10.0, False)])
    check("IPW Hajek example hand = 2/24",
          approx(ipw["estimate"], 2.0 / 24.0))
    check("IPW ESS example hand = 24^2/208",
          approx(ipw["ess"], 576.0 / 208.0))
    # w=2 y=1, w=10 y=1, w=10 y=0 -> 12/22.
    check("IPW Hajek example 2 = 12/22",
          approx(ipw_estimate([(2.0, True), (10.0, True),
                               (10.0, False)])["estimate"], 12.0 / 22.0))
    check("IPW without weight different = flat-flat ordinary",
          approx(ipw_estimate([(10.0, True), (10.0, False),
                               (10.0, False), (10.0, False)])["estimate"],
                 0.25))
    ipw0 = ipw_estimate([(10.0, False)] * 100)
    check("IPW 0/100: upper95 Wilson-ESS ~0.037 (< threshold halt 0.05)",
          ipw0["estimate"] == 0.0 and 0.03 < ipw0["upper95"] < 0.05)
    ipw_kecil = ipw_estimate([(10.0, False)] * 5)
    check("IPW 0/5: upper95 large (sample small not pura-pura safe)",
          ipw_kecil["upper95"] > 0.30)
    check("IPW empty: estimate None",
          ipw_estimate([])["estimate"] is None)
    check("IPW weight <= 0 rejected",
          raises(lambda: ipw_estimate([(0.0, True)])))
    check("IPW y not bool rejected",
          raises(lambda: ipw_estimate([(2.0, 1)])))

    # --- Brier / ECE / macro-F1: count hand ---
    check("Brier (0.9.1),(0.1.0) = 0.01",
          approx(brier_score([(0.9, True), (0.1, False)]), 0.01))
    check("ECE (0.9.1),(0.1.0) = 0.1",
          approx(expected_calibration_error(
              [(0.9, True), (0.1, False)]), 0.1))
    check("ECE terkalibrasi perfect (p=0.5, separuh y=1) = 0",
          approx(expected_calibration_error(
              [(0.5, i % 2 == 0) for i in range(10)]), 0.0))
    check("ECE prob=1.0 enter bin last",
          approx(expected_calibration_error([(1.0, True)]), 0.0))
    check("Brier/ECE empty -> None",
          brier_score([]) is None
          and expected_calibration_error([]) is None)
    check("prob outside [0.1] rejected",
          raises(lambda: brier_score([(1.2, True)])))
    lab = macro_f1_and_exact([("A", "A"), ("A", "B"),
                              ("B", "B"), ("B", "B")])
    # A: P=1,R=1/2,F1=2/3; B: P=2/3,R=1,F1=0.8; macro=(2/3+0.8)/2.
    check("macro-F1 example hand = (2/3+0.8)/2, exact 0.75",
          approx(lab["macro_f1"], (2.0 / 3.0 + 0.8) / 2.0)
          and approx(lab["exact"], 0.75))
    check("macro-F1 perfect = 1",
          macro_f1_and_exact([("A", "A"), ("B", "B")])["macro_f1"] == 1.0)

    # --- Stopping sequential: limit exactly ---
    d = shadow_decision(100, fb_upper95=0.0500001,
                        fb_eligible_n=100, fb_ess=100)
    check("halt: upper95 fb exact above 0.05 @100 (ESS enough)",
          d["status"] == "HALT" and d["checkpoint"])
    check("not halt: upper95 fb exact 0.05",
          shadow_decision(100, fb_upper95=0.05, fb_eligible_n=100,
                          fb_ess=100)["status"] == "CONTINUE")
    check("halt: missed-critical exact above 0.10 (ESS enough)",
          shadow_decision(200, missed_critical=0.100001,
                          missed_eligible_n=100,
                          missed_ess=100)["status"] == "HALT")
    check("not halt: missed-critical exact 0.10",
          shadow_decision(200, missed_critical=0.10,
                          missed_eligible_n=100,
                          missed_ess=100)["status"] == "CONTINUE")
    check("not checkpoint (99): metric extreme remain CONTINUE",
          shadow_decision(99, fb_upper95=1.0,
                          missed_critical=1.0)["status"] == "CONTINUE")
    # upper95 0.02 (not 0.01: floor Wilson without
    # estimate/ESS at n=350 is z^2/(350+z^2) ~0,0109,
    # become 0.01 impossible — round 7 EGM6).
    check("not checkpoint (350): not yet may graduate",
          shadow_decision(350, fb_upper95=0.02, missed_critical=0.0,
                          macro_f1_lower95=0.95, exact=0.95,
                          ece=0.01)["status"] == "CONTINUE")
    # Vector graduate Eligible: exact 0.95/macro 0.92 (defisit
    # macro 0.08 >= limit 2*0.05/2 = 0.05), granularity
    # uniform pas (285/300, missed 10/100), ESS uniform all.
    # (Vector old exact 0.85 + macro 0.92 impossible: round 5.)
    grad = dict(fb_upper95=0.05, missed_critical=0.10,
                macro_f1_lower95=0.88, macro_f1=0.92,
                exact=0.95, ece=0.05,
                brier=0.10,
                fb_eligible_n=100, missed_eligible_n=100,
                label_n=300, prob_n=300,
                fb_ess=100, missed_ess=100,
                label_ess=300, prob_ess=300,
                label_class_count=2, label_min_class_support=30,
                prob_min_outcome_support=30, prob_distinct_count=2)
    check("graduate exact in limit fb/missed/lower/ece/brier",
          shadow_decision(300, **grad)["status"] == "GRADUATE")
    for field, buruk in (("macro_f1_lower95", 0.8799),
                         ("ece", 0.0501),
                         ("brier", 0.1001)):
        kw = dict(grad)
        kw[field] = buruk
        check(f"not graduate if {field} through limit",
              shadow_decision(300, **kw)["status"] == "CONTINUE")
    # Limit exact 0.85 inklusif in criterion; exact 0.85 not
    # can graduate together lower95 0.88 (macro <= 0.85 at
    # 2 class), become test its criterion with macro eligible.
    kw_exact_batas = dict(grad, exact=0.85, macro_f1=0.85,
                          macro_f1_lower95=0.84)
    check("exact exact 0.85 pass criterion exact (inklusif)",
          shadow_decision(300, **kw_exact_batas)
          ["graduation_criteria"]["exact>=0.85"] is True)
    kw_exact_bawah = dict(grad, exact=254.0 / 300.0,
                          macro_f1=254.0 / 300.0,
                          macro_f1_lower95=0.84)
    check("exact 254/300 < 0.85 fail criterion exact",
          shadow_decision(300, **kw_exact_bawah)
          ["graduation_criteria"]["exact>=0.85"] is False)
    kw200 = dict(grad, label_n=200, prob_n=200,
                 label_ess=200, prob_ess=200)
    check("not graduate @200 although metric perfect (N<300)",
          shadow_decision(200, **kw200)["status"] == "CONTINUE")
    kw = dict(grad)
    kw["fb_upper95"] = 0.06
    check("HALT defeat GRADUATE",
          shadow_decision(300, **kw)["status"] == "HALT")
    check("cap 600 without graduate -> STOP_NO_GRADUATION",
          shadow_decision(600, fb_upper95=0.01,
                          macro_f1_lower95=0.80, exact=0.90,
                          ece=0.01)["status"] == "STOP_NO_GRADUATION")
    check("graduate @600 valid",
          shadow_decision(600, **grad)["status"] == "GRADUATE")
    check("N=601 -> CAP_EXCEEDED although metric perfect",
          shadow_decision(601, **grad)["status"] == "CAP_EXCEEDED")
    check("metric missing @300: not graduate, not halt",
          shadow_decision(300)["status"] == "CONTINUE")
    check("metric missing @600: STOP_NO_GRADUATION",
          shadow_decision(600)["status"] == "STOP_NO_GRADUATION")
    check("n bool rejected", raises(lambda: shadow_decision(True)))
    check("fb_upper95 > 1 rejected",
          raises(lambda: shadow_decision(100, fb_upper95=1.5)))

    # --- Metric from records ---
    recs = [
        {"edge": True, "false_blocker": True, "missed_critical": None,
         "y_true": "VALID", "y_pred": "TIDAK_VALID",
         "prob": 0.9, "outcome": True},
        {"edge": False, "false_blocker": False, "missed_critical": None,
         "y_true": "VALID", "y_pred": "VALID",
         "prob": 0.1, "outcome": False},
        {"edge": False, "false_blocker": None, "missed_critical": True},
        {"edge": False, "false_blocker": None, "missed_critical": False},
    ]
    m = shadow_metrics_from_records(recs)
    # fb: (2*1 + 10*0)/12 = 1/6; missed: (10*1+10*0)/20 = 0.5.
    check("records: IPW fb = 1/6 (null not eligible dikeluarkan)",
          approx(m["false_blocker_ipw"]["estimate"], 1.0 / 6.0)
          and m["false_blocker_ipw"]["n"] == 2)
    check("records: IPW missed-critical = 0.5",
          approx(m["missed_critical_ipw"]["estimate"], 0.5))
    # exact IPW: match weighted 10 from total 12 (not 1/2
    # not-weighted); Brier/ECE IPW kebetulan same in example this.
    check("records: exact/Brier/ECE IPW counted",
          approx(m["labels"]["exact"], 10.0 / 12.0)
          and approx(m["brier"], 0.01) and approx(m["ece"], 0.1)
          and m["denominators"]["fb_eligible_n"] == 2
          and m["denominators"]["label_n"] == 2)
    check("records: pi not match design rejected",
          raises(lambda: shadow_metrics_from_records(
              [{"edge": True, "pi": 0.10, "false_blocker": True}])))
    check("records: weight not match 1/pi rejected",
          raises(lambda: shadow_metrics_from_records(
              [{"edge": False, "weight": 2.0, "false_blocker": True}])))
    check("records: false_blocker not bool/null rejected",
          raises(lambda: shadow_metrics_from_records(
              [{"edge": False, "false_blocker": 1}])))
    check("records: y_true without y_pred rejected",
          raises(lambda: shadow_metrics_from_records(
              [{"edge": False, "y_true": "A"}])))
    check("records: key not known rejected",
          raises(lambda: shadow_metrics_from_records(
              [{"edge": False, "ngawur": 1}])))

    # --- plan / evaluate in-process ---
    plan = build_plan({"canary_seed": SEED_A,
                       "shadow_seed": "shadow-uji-1",
                       "pool_version": "pool-v1",
                       "canary_count": 20,
                       "injections_since_rotation": 24,
                       "days_since_rotation": 3,
                       "shadow_items": items[:50]}, key=key)
    pdump = json.dumps(plan)
    check("plan: count class seimbang + commitment",
          plan["canary_per_kelas"] == {k: 5 for k in TEMPLATE_CLASSES}
          and plan["pool_commitment"] == com)
    check("plan: without content/locus/value seed/key",
          '"content"' not in pdump and '"locus"' not in pdump
          and SEED_A not in pdump and "shadow-uji-1" not in pdump
          and "kunci-uji" not in pdump
          and plan["seeds_separated"] is True)
    check("plan: rotation not yet + seleksi shadow weighted",
          plan["rotation"]["rotate"] is False
          and all(s["weight"] in (2.0, 10.0)
                  for s in plan["shadow_selection"]["selected"]))
    check("plan without canary_seed rejected",
          raises(lambda: build_plan({"pool_version": "v"})))
    check("plan key old 'seed' single rejected",
          raises(lambda: build_plan(
              {"seed": SEED_A, "pool_version": "v"})))
    check("plan key not known rejected",
          raises(lambda: build_plan(
              {"canary_seed": SEED_A, "pool_version": "v",
               "ngawur": 1})))
    ev = build_evaluate({"shadow": {"metrics": {
        "n": 300, "fb_upper95": 0.04, "missed_critical": 0.05,
        "macro_f1_lower95": 0.90, "macro_f1": 0.92,
        "exact": 0.95, "ece": 0.03, "brier": 0.05,
        "fb_eligible_n": 100,
        "missed_eligible_n": 100, "label_n": 300,
        "prob_n": 300, "fb_ess": 100, "missed_ess": 100,
        "label_ess": 300, "prob_ess": 300,
        "label_class_count": 2, "label_min_class_support": 100,
        "prob_min_outcome_support": 100,
        "prob_distinct_count": 10}}})
    check("evaluate metrics -> GRADUATE",
          ev["shadow"]["decision"]["status"] == "GRADUATE")
    ev2 = build_evaluate({"canary": {"outcomes": [True, True, False]},
                          "shadow": {"records": recs}})
    check("evaluate records: n from records, not checkpoint",
          ev2["shadow"]["decision_inputs"]["n"] == 4
          and ev2["shadow"]["decision"]["status"] == "CONTINUE"
          and approx(ev2["canary"]["rolling"]["recall"], 2.0 / 3.0))
    check("evaluate n metrics != records rejected",
          raises(lambda: build_evaluate({"shadow": {
              "records": recs, "metrics": {"n": 300}}})))
    check("evaluate empty rejected", raises(lambda: build_evaluate({})))

    # --- Round2 EGM-1 + round3: GRADUATE must evidence/ESS/support ---
    for hilang in ("fb_upper95", "missed_critical", "brier",
                   "fb_ess", "missed_ess", "label_ess", "prob_ess",
                   "label_class_count", "label_min_class_support",
                   "prob_min_outcome_support",
                   "prob_distinct_count"):
        kw = dict(grad)
        del kw[hilang]
        check(f"not graduate without {hilang} (evidence/ESS/support)",
              shadow_decision(300, **kw)["status"] == "CONTINUE")
    # ESS mungil that Eligible weight {2,10} exact below threshold
    # (99,36 at den 100; 299,36 at den 300) And eligible
    # combined one population (round 5): fb/missed mungil
    # (b=99) ditemani label/prob b=299 that same;
    # label/prob mungil (b=299) ditemani pasangannya.
    ess_mungil_100 = 992.0 ** 2 / 9904.0
    ess_campur_300 = 608.0 ** 2 / 1296.0
    ess_mungil_300 = 2992.0 ** 2 / 29904.0
    for field, override in (
            ("fb_ess", {"fb_ess": ess_mungil_100,
                        "label_ess": ess_mungil_300,
                        "prob_ess": ess_mungil_300,
                        "exact": 2840.0 / 2992.0}),
            ("missed_ess", {"missed_ess": ess_mungil_100,
                            "label_ess": ess_mungil_300,
                            "prob_ess": ess_mungil_300,
                            "exact": 2840.0 / 2992.0,
                            "missed_critical": 92.0 / 992.0}),
            ("label_ess", {"label_ess": ess_mungil_300,
                           "prob_ess": ess_mungil_300,
                           "exact": 2840.0 / 2992.0}),
            ("prob_ess", {"prob_ess": ess_mungil_300,
                          "label_ess": ess_mungil_300,
                          "exact": 2840.0 / 2992.0}),
            # One class: support class that = label_n exactly
            # (round 6), become min support follow 300.
            ("label_class_count", {"label_class_count": 1,
                                   "label_min_class_support": 300,
                                   "exact": 0.90, "macro_f1": 0.80,
                                   "macro_f1_lower95": 0.79}),
            ("label_min_class_support",
             {"label_min_class_support": 29}),
            ("prob_min_outcome_support",
             {"prob_min_outcome_support": 29}),
            ("prob_distinct_count", {"prob_distinct_count": 1})):
        kw = dict(grad, **override)
        check(f"not graduate {field} mungil (ESS/support)",
              shadow_decision(300, **kw)["status"] == "CONTINUE")
    check("denominator > n rejected",
          raises(lambda: shadow_decision(300, **dict(
              grad, label_n=301))))
    check("metric present denominator 0 rejected",
          raises(lambda: shadow_decision(
              300, fb_upper95=0.01, fb_eligible_n=0)))
    check("lower95 > point macro rejected",
          raises(lambda: shadow_decision(
              300, macro_f1_lower95=0.95, macro_f1=0.90,
              label_n=300)))
    check("fb_upper95 < fb_estimate rejected",
          raises(lambda: shadow_decision(
              300, fb_upper95=0.01, fb_estimate=0.02,
              fb_eligible_n=100)))
    # Scenario EGM exactly: 299 record empty + 1 labeled @300.
    recs_mungil = [{"edge": False}] * 299 + [{
        "edge": False, "y_true": "VALID", "y_pred": "VALID",
        "prob": 0.99, "outcome": True}]
    ev_mungil = build_evaluate({"shadow": {
        "records": recs_mungil,
        "metrics": {"macro_f1_lower95": 0.95}}})
    check("299 empty + 1 label: CONTINUE, not GRADUATE",
          ev_mungil["shadow"]["decision"]["status"] == "CONTINUE"
          and ev_mungil["shadow"]["decision_inputs"]["label_n"] == 1
          and ev_mungil["shadow"]["decision_inputs"]
          ["fb_eligible_n"] == 0
          and ev_mungil["shadow"]["decision_inputs"]
          ["fb_upper95"] is None)
    # Records full that valid graduate: ESS/support enough, label
    # two class, prob terkalibrasi two bin (0.9: 243/27,
    # 0.1: 3/27 -> ECE 0, Brier 0.09), fb/missed record separate.
    recs_grad = []
    for i in range(300):
        if i < 270:
            prob, outcome = 0.9, i < 243
        else:
            prob, outcome = 0.1, i < 273
        r = {"edge": False, "prob": prob, "outcome": outcome}
        if i < 100:
            r.update(false_blocker=False, y_true="VALID",
                     y_pred="VALID")
        elif i < 200:
            r.update(missed_critical=False, y_true="TIDAK_VALID",
                     y_pred="TIDAK_VALID")
        else:
            r.update(y_true="VALID", y_pred="VALID")
        recs_grad.append(r)
    ev_grad = build_evaluate({"shadow": {
        "records": recs_grad,
        "metrics": {"macro_f1_lower95": 0.95}}})
    check("records denominator enough + IPW clean -> GRADUATE",
          ev_grad["shadow"]["decision"]["status"] == "GRADUATE"
          and ev_grad["shadow"]["decision_inputs"]
          ["missed_eligible_n"] == 100)

    # --- Round2 EGM-4: IPW exact/ECE/macro + override contradiction ---
    # Oversample: 90 edge match, 10 random meleset. Not-weighted
    # exact 0.90; IPW exact = 180/280. ECE not-weighted 0.10;
    # IPW: bin 0.9 all, akurasi weighted 180/280.
    recs_bias = (
        [{"edge": True, "y_true": "A", "y_pred": "A",
          "prob": 0.9, "outcome": True}] * 90
        + [{"edge": False, "y_true": "A", "y_pred": "B",
            "prob": 0.9, "outcome": False}] * 10)
    m_bias = shadow_metrics_from_records(recs_bias)
    check("exact IPW oversample = 180/280 (not 0.90)",
          approx(m_bias["labels"]["exact"], 180.0 / 280.0))
    check("ECE IPW oversample = |180/280 - 0.9|",
          approx(m_bias["ece"], abs(180.0 / 280.0 - 0.9)))
    check("macro IPW oversample < macro not-weighted",
          m_bias["labels"]["macro_f1"]
          < macro_f1_and_exact(
              [("A", "A")] * 90 + [("A", "B")] * 10)["macro_f1"])
    for nama, metrics_buruk in (
            ("exact override contradictory", {"exact": 0.99}),
            ("ece override contradictory", {"ece": 0.01}),
            ("fb_upper95 override contradictory",
             {"fb_upper95": 0.01}),
            ("missed override contradictory",
             {"missed_critical": 0.0}),
            ("lower95 > point computed",
             {"macro_f1_lower95": 0.99}),
            ("denominator override contradictory",
             {"label_n": 300}),
            ("label_n giant contradictory", {"label_n": 999})):
        check(nama + " ditolak",
              raises(lambda mb=metrics_buruk: build_evaluate(
                  {"shadow": {"records": recs, "metrics": mb}})))
    check("lower95 <= point computed accepted",
          build_evaluate({"shadow": {"records": recs, "metrics": {
              "macro_f1_lower95": 0.40}}})["shadow"]["decision"]
          ["status"] == "CONTINUE")
    check("override match computed accepted",
          build_evaluate({"shadow": {"records": recs, "metrics": {
              "exact": 10.0 / 12.0, "ece": 0.1,
              "label_n": 2}}})["shadow"]["decision"]["status"]
          == "CONTINUE")
    check("lower95 without label records rejected",
          raises(lambda: build_evaluate({"shadow": {
              "records": [{"edge": False}] * 300,
              "metrics": {"macro_f1_lower95": 0.95}}})))
    for metrics_salah in ([], "x", None, 42, True):
        check(f"metrics type {type(metrics_salah).__name__} rejected",
              raises(lambda ms=metrics_salah: build_evaluate(
                  {"shadow": {"metrics": ms}})))
    check("metrics n bool rejected in-process",
          raises(lambda: build_evaluate(
              {"shadow": {"metrics": {"n": True}}})))
    check("exact int giant rejected without OverflowError",
          raises(lambda: shadow_decision(300, exact=10 ** 400)))
    check("ipw weight giant rejected",
          raises(lambda: ipw_estimate([(1e308, True)])))
    check("bins ECE giant rejected",
          raises(lambda: expected_calibration_error(
              [(0.5, True)], bins=10 ** 9)))

    # --- Round2 EGM-3: seed separate + entropi canary ---
    for nama, seed_lemah in (
            ("int small", 42), ("int giant", 2 ** 200),
            ("string short", "rahasia"),
            ("hex 30 char (<128 bit)", SEED_A[:30]),
            ("hex ganjil", SEED_A[:33]),
            ("non-hex 32 char", "z" * 32),
            ("periodik aaaa", "a" * 32),
            ("periodik 0123..", "0123456789abcdef" * 2),
            ("bytes 15", b"x" * 15), ("bool", True),
            ("surrogate", "\ud800" + "a" * 31)):
        check(f"canary_seed weak rejected: {nama}",
              raises(lambda sw=seed_lemah: generate_canaries(sw, 4)))
    check("canary_seed hex exact 32 char accepted",
          len(generate_canaries(SEED_A[:32], 4)) == 4)
    check("canary_seed bytes 16 accepted = hex-nya",
          generate_canaries(bytes.fromhex(SEED_A[:32]), 4)
          == generate_canaries(SEED_A[:32], 4))
    check("plan shadow_seed same canary_seed rejected",
          raises(lambda: build_plan({
              "canary_seed": SEED_A, "shadow_seed": SEED_A.upper(),
              "pool_version": "v",
              "shadow_items": [{"id": "a", "edge": True}]})))
    check("plan shadow_items without shadow_seed rejected",
          raises(lambda: build_plan({
              "canary_seed": SEED_A, "pool_version": "v",
              "shadow_items": [{"id": "a", "edge": True}]})))
    check("evaluate canary_seed weak rejected although without key",
          raises(lambda: build_evaluate({"canary": {
              "canary_seed": 42, "outcomes": [True]}})))
    check("aggregate seed weak rejected",
          raises(lambda: canary_aggregate([True], seed="42")))
    check("commitment seed weak rejected",
          raises(lambda: pool_commitment("v", 42, key)))

    # --- Note EGM: semesta content + rolling epoch/class ---
    banyak = generate_canaries(SEED_A, 2000)
    for kelas in TEMPLATE_CLASSES:
        unik = len({x["content"] for x in banyak
                    if x["kelas"] == kelas})
        check(f"semesta content {kelas} area ({unik} unique/500)",
              unik >= 50)
    agg_epoch = canary_aggregate(
        [{"detected": True, "kelas": "off_by_one", "epoch": 1}] * 50
        + [{"detected": False, "kelas": "off_by_one",
            "epoch": 2}] * 10)
    check("rolling only segment epoch last (10, recall 0)",
          agg_epoch["rolling"]["n"] == 10
          and agg_epoch["rolling"]["recall"] == 0.0
          and agg_epoch["rolling"]["epoch"] == 2
          and agg_epoch["segment_n"] == 10
          and agg_epoch["total_n"] == 60
          and agg_epoch["per_kelas"]["off_by_one"]["n"] == 10)
    agg_kelas = canary_aggregate(
        [{"detected": False, "kelas": "stale_version",
          "epoch": 1}] * 10
        + [{"detected": True, "kelas": "stale_version",
            "epoch": 1}] * 50)
    check("rolling_per_class window 50 (recall 1, total 60)",
          agg_kelas["rolling_per_kelas"]["stale_version"]["n"] == 50
          and agg_kelas["rolling_per_kelas"]["stale_version"]
          ["recall"] == 1.0
          and agg_kelas["per_kelas"]["stale_version"]["n"] == 60)
    check("outcome dict without class rejected",
          raises(lambda: canary_aggregate([{"detected": True}])))
    check("outcome mixture bool+dict rejected",
          raises(lambda: canary_aggregate(
              [True, {"detected": True, "kelas": "off_by_one"}])))
    check("epoch partial rejected",
          raises(lambda: canary_aggregate([
              {"detected": True, "kelas": "off_by_one", "epoch": 1},
              {"detected": True, "kelas": "off_by_one"}])))
    check("epoch back to old rejected",
          raises(lambda: canary_aggregate([
              {"detected": True, "kelas": "off_by_one", "epoch": 1},
              {"detected": True, "kelas": "off_by_one", "epoch": 2},
              {"detected": True, "kelas": "off_by_one",
               "epoch": 1}])))
    agg_bool = canary_aggregate([True, False])
    check("bool without label: labeled False, per_class empty honest",
          agg_bool["labeled"] is False
          and agg_bool["per_kelas"] == {}
          and agg_bool["rolling"]["epoch"] is None)

    # --- Round3 EGM2-1: GRADUATE degenerate closed ---
    check("record fb+missed simultaneously rejected",
          raises(lambda: shadow_metrics_from_records(
              [{"edge": False, "false_blocker": False,
                "missed_critical": False}])))
    recs_degen = [{"edge": False, "false_blocker": False,
                   "y_true": "VALID", "y_pred": "VALID",
                   "prob": 0.95, "outcome": True}] * 300
    check("label one class + prob constant: not graduate",
          build_evaluate({"shadow": {
              "records": recs_degen,
              "metrics": {"macro_f1_lower95": 0.95}}})
          ["shadow"]["decision"]["status"] == "CONTINUE")
    check("canary recall 0 + shadow perfect: not graduate",
          build_evaluate({
              "canary": {"outcomes": [
                  {"detected": False, "kelas": "off_by_one",
                   "epoch": 1}] * 20},
              "shadow": {"records": recs_grad,
                         "metrics": {"macro_f1_lower95": 0.95}}})
          ["shadow"]["decision"]["status"] == "CONTINUE")
    outcomes_seimbang20 = [
        {"detected": True, "kelas": kelas, "epoch": 1}
        for kelas in TEMPLATE_CLASSES for _ in range(5)]
    check("canary seimbang 5/class segment 20 + shadow valid: GRADUATE",
          build_evaluate({
              "canary": {"outcomes": outcomes_seimbang20},
              "shadow": {"records": recs_grad,
                         "metrics": {"macro_f1_lower95": 0.95}}})
          ["shadow"]["decision"]["status"] == "GRADUATE")
    check("canary segment mungil 3 recall 1: not graduate",
          build_evaluate({
              "canary": {"outcomes": [True, True, True]},
              "shadow": {"records": recs_grad,
                         "metrics": {"macro_f1_lower95": 0.95}}})
          ["shadow"]["decision"]["status"] == "CONTINUE")
    check("Brier gate: prob 0.5 ECE 0 Brier 0.25 not graduate",
          shadow_decision(300, **dict(grad, ece=0.0,
                                      brier=0.25))["status"]
          == "CONTINUE")

    # Timing kompleksitas = process_time (second CPU, threshold same)
    # + wall loose 10x anti-hang (pattern N7d): wall-clock strict
    # fail false below load parallel (weighted 20k wall 6.3 dtk
    # vs CPU 0.32 dtk); quadratic ~46 dtk CPU remain caught.
    # --- Round3 EGM2-2/3: quadratic + epoch descending ---
    # Hour check durasi (N7d): threshold main process_time (second CPU,
    # threshold same) so that load external machine together not
    # make red false (N7c: CPU 0.25 dtk but wall terlampaui
    # 5 dtk when battery); regression quadratic (first ~46 dtk CPU)
    # remain caught CPU. Wall perf_counter loose 10x threshold
    # as anti-hang; its second recorded in name check.
    import time as _time
    pairs_banyak = [(f"L{i}", f"L{i}") for i in range(20000)]
    cpu0 = _time.process_time()
    wall0 = _time.perf_counter()
    lab_banyak = macro_f1_and_exact(pairs_banyak)
    cpu = _time.process_time() - cpu0
    wall = _time.perf_counter() - wall0
    check("macro 20k label unique one lintasan "
          "(CPU<5 dtk, wall<50, first ~46) "
          f"[cpu={cpu:.3f} wall={wall:.3f}]",
          lab_banyak["macro_f1"] == 1.0
          and lab_banyak["true_class_count"] == 20000
          and cpu < 5 and wall < 50)
    cpu0 = _time.process_time()
    wall0 = _time.perf_counter()
    wlab_banyak = weighted_label_metrics(
        [(2.0, f"L{i}", f"L{i}") for i in range(20000)])
    cpu = _time.process_time() - cpu0
    wall = _time.perf_counter() - wall0
    check("weighted macro 20k label unique one lintasan "
          "(CPU<5 dtk, wall<50) "
          f"[cpu={cpu:.3f} wall={wall:.3f}]",
          wlab_banyak["macro_f1"] == 1.0
          and cpu < 5 and wall < 50)
    agg_banyak_epoch = canary_aggregate(
        [{"detected": True, "kelas": "off_by_one", "epoch": i}
         for i in range(20000)])
    check("aggregate 20k epoch unique one lintasan (segment 1)",
          agg_banyak_epoch["segment_n"] == 1
          and agg_banyak_epoch["total_n"] == 20000)
    check("epoch descending not yet visible (5->3) rejected",
          raises(lambda: canary_aggregate([
              {"detected": True, "kelas": "off_by_one", "epoch": 5},
              {"detected": True, "kelas": "off_by_one",
               "epoch": 3}])))
    check("epoch string descending rejected",
          raises(lambda: canary_aggregate([
              {"detected": True, "kelas": "off_by_one",
               "epoch": "2026-12"},
              {"detected": True, "kelas": "off_by_one",
               "epoch": "2026-11"}])))

    # --- Round3 EGM2-4..7: binding/window/ESS/override computed ---
    import hashlib as _hl
    items_bound = [
        {"id": f"job-{i}", "edge": i % 5 == 0,
         "content_hash": _hl.sha256(f"isi-{i}".encode()).hexdigest()}
        for i in range(200)]
    sel_bound = select_shadow(items_bound, "shadow-uji-1")
    renamed = [dict(it, id=f"nama-baru-{i}")
               for i, it in enumerate(items_bound)]
    check("content_bound: ganti name id not ubah seleksi content",
          {s["content_hash"] for s in sel_bound}
          == {s["content_hash"]
              for s in select_shadow(renamed, "shadow-uji-1")})
    check("binding change if edge dibalik after recorded",
          selection_binding(items_bound, "shadow-uji-1")
          != selection_binding(
              [dict(items_bound[0], edge=not items_bound[0]["edge"])]
              + items_bound[1:], "shadow-uji-1"))
    check("binding change if shadow_seed replaced (grind)",
          selection_binding(items_bound, "shadow-uji-1")
          != selection_binding(items_bound, "shadow-uji-2"))
    check("content_hash partial rejected",
          raises(lambda: select_shadow(
              [items_bound[0], {"id": "x", "edge": True}], 1)))
    check("content_hash duplicate rejected",
          raises(lambda: select_shadow(
              [items_bound[0],
               dict(items_bound[0], id="lain")], 1)))
    plan_bound = build_plan(
        {"canary_seed": SEED_A, "shadow_seed": "shadow-uji-1",
         "pool_version": "pool-v1", "shadow_items": items_bound[:10]},
        key=key)
    check("plan: binding + content_bound + warning grind/edge",
          plan_bound["shadow_selection"]["content_bound"] is True
          and len(plan_bound["shadow_selection"]["binding"]) == 64
          and any("grind" in w for w in plan_bound["warnings"]))
    plan_unbound = build_plan(
        {"canary_seed": SEED_A, "shadow_seed": "shadow-uji-1",
         "pool_version": "pool-v1",
         "shadow_items": [{"id": "a", "edge": True}]}, key=key)
    check("plan without content_hash: warning id can in-grind",
          plan_unbound["shadow_selection"]["content_bound"] is False
          and any("content_hash" in w
                  for w in plan_unbound["warnings"]))
    check("window cherry-pick 1 rejected (locked 50)",
          raises(lambda: canary_aggregate([True], window=1)))
    check("window 500 rejected (locked 50)",
          raises(lambda: canary_aggregate([True], window=500)))
    check("ESS eligible < threshold: label+prob ESS 608^2/1296 "
          "not graduate",
          shadow_decision(
              300, **dict(grad, label_ess=608.0 ** 2 / 1296.0,
                          prob_ess=608.0 ** 2 / 1296.0,
                          exact=0.9375))
          ["status"] == "CONTINUE")
    check("ESS 299/300 not eligible weight {2,10}: rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, label_ess=299))))
    check("ESS > denominator rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, label_ess=301))))
    # Override in tolerance not used: ece computed
    # recs_grad = 0; use records ece exact above threshold.
    recs_ece = [dict(r) for r in recs_grad]
    for r in recs_ece:
        r["prob"] = 0.9 if r["outcome"] else 0.9
    # prob constant 0.9, outcome 246/300: ECE=|0.82-0.9|=0.08.
    ev_tol = build_evaluate({"shadow": {
        "records": recs_ece,
        "metrics": {"macro_f1_lower95": 0.95,
                    "ece": 0.08 - 5e-7}}})
    check("override in tolerance: decision use computed",
          approx(ev_tol["shadow"]["decision_inputs"]["ece"], 0.08)
          and ev_tol["shadow"]["decision"]["status"] == "CONTINUE")

    # --- Round3 EGM2-8..12: halt/seed/key/env/rotation ---
    check("halt denominator mungil ESS 29: CONTINUE, not HALT",
          shadow_decision(100, fb_upper95=0.90, fb_eligible_n=29,
                          fb_ess=29)["status"] == "CONTINUE")
    check("halt ESS exact 30: HALT",
          shadow_decision(100, fb_upper95=0.90, fb_eligible_n=30,
                          fb_ess=30)["status"] == "HALT")
    # Round 8 EGM7: vector this first CONTINUE — ESS missing
    # at denominator 100 prove ESS >= 55,559, become
    # now HALT (see block round 8 below).
    check("halt ESS missing denominator 100: HALT proven",
          shadow_decision(100, fb_upper95=0.90,
                          fb_eligible_n=100)["status"] == "HALT")
    check("missed halt ESS mungil: CONTINUE",
          shadow_decision(100, missed_critical=1.0,
                          missed_eligible_n=5,
                          missed_ess=5)["status"] == "CONTINUE")
    pola17 = "0123456789abcdef0"
    check("seed periodik periode 17 rejected",
          raises(lambda: generate_canaries(pola17 * 2, 4)))
    check("seed almost-periodik (1 char changed) rejected",
          raises(lambda: generate_canaries(
              "0123456789abcdef" * 3 + "0123456789abcde0", 4)))
    check("seed barisan hex shift rejected",
          raises(lambda: generate_canaries(
              "".join("0123456789abcdef"[(i + i // 16) % 16]
                      for i in range(64)), 4)))
    for nama, kunci_lemah in (
            ("31 byte", b"kunci-uji-bukan-rahasia-asli-20"),
            ("periodik", b"abcd1234" * 5),
            ("byte almost single", b"a" * 31 + b"b"),
            ("phrase repeatedly", b"passwordpasswordpasswordpassword")):
        check(f"key HMAC weak rejected: {nama}",
              raises(lambda kk=kunci_lemah: pool_commitment(
                  "v", SEED_A, kk)))
    ev_unused = build_evaluate(
        {"shadow": {"metrics": {"n": 100}}},
        key=b"kunci-uji-bukan-rahasia-asli-2026")
    check("key HMAC not used -> warning explicit",
          any("not used" in w for w in ev_unused["warnings"]))
    plan_rotasi = build_plan(
        {"canary_seed": SEED_A, "pool_version": "pool-v1",
         "canary_count": 26}, key=key)
    check("plan canary_count 26 > K rotation -> warning",
          any("K rotation" in w for w in plan_rotasi["warnings"]))
    plan_rotasi2 = build_plan(
        {"canary_seed": SEED_A, "pool_version": "pool-v1",
         "canary_count": 20, "injections_since_rotation": 10,
         "days_since_rotation": 1}, key=key)
    check("plan injeksi+count pass K -> warning rotation",
          any("rotasi" in w for w in plan_rotasi2["warnings"]))
    agg_rotasi = canary_aggregate(
        [{"detected": True, "kelas": "off_by_one", "epoch": 1}]
        * 26)
    check("segment epoch 26 > K -> warning rotation aggregate",
          any("rotasi" in w for w in agg_rotasi["warnings"]))

    # --- Round4 EGM3-1: gate canary degenerate closed ---
    def ev_canary(outcomes):
        return build_evaluate({
            "canary": {"outcomes": outcomes},
            "shadow": {"records": recs_grad,
                       "metrics": {"macro_f1_lower95": 0.95}}})
    check("canary bool 20 without class: not graduate",
          ev_canary([True] * 20)["shadow"]["decision"]["status"]
          == "CONTINUE")
    check("canary one class 20 recall 1: not graduate",
          ev_canary([{"detected": True, "kelas": "off_by_one",
                      "epoch": 1}] * 20)
          ["shadow"]["decision"]["status"] == "CONTINUE")
    outcomes_100 = (
        [{"detected": False,
          "kelas": TEMPLATE_CLASSES[i % 4], "epoch": 1}
         for i in range(50)]
        + [{"detected": True,
            "kelas": TEMPLATE_CLASSES[i % 4], "epoch": 1}
           for i in range(50)])
    ev100 = ev_canary(outcomes_100)
    check("segment 100 rolling 1 recall segment 0.5: not graduate",
          ev100["shadow"]["decision"]["status"] == "CONTINUE"
          and approx(ev100["canary"]["rolling"]["recall"], 1.0)
          and approx(ev100["canary"]["segment_recall"], 0.5)
          and approx(ev100["shadow"]["decision_inputs"]
                     ["canary_segment_recall"], 0.5))
    outcomes_26 = [
        {"detected": True,
         "kelas": TEMPLATE_CLASSES[i % 4], "epoch": 1}
        for i in range(26)]
    check("segment 26 > K recall 1 seimbang: block graduate",
          ev_canary(outcomes_26)["shadow"]["decision"]["status"]
          == "CONTINUE")
    outcomes_25 = outcomes_26[:25]
    check("segment exact K=25 seimbang recall 1: GRADUATE",
          ev_canary(outcomes_25)["shadow"]["decision"]["status"]
          == "GRADUATE")
    outcomes_kelas_buruk = [
        {"detected": not (kelas == "stale_version" and j >= 3),
         "kelas": kelas, "epoch": 1}
        for kelas in TEMPLATE_CLASSES for j in range(5)]
    ev_kb = ev_canary(outcomes_kelas_buruk)
    check("recall segment 0.9 but one class 0.6: not graduate",
          ev_kb["shadow"]["decision"]["status"] == "CONTINUE"
          and approx(ev_kb["canary"]["segment_recall"], 0.9)
          and approx(ev_kb["canary"]["min_class_recall"], 0.6))
    outcomes_timpang = (
        [{"detected": True, "kelas": "off_by_one", "epoch": 1}] * 14
        + [{"detected": True, "kelas": kelas, "epoch": 1}
           for kelas in TEMPLATE_CLASSES[1:] for _ in range(2)])
    check("support timpang 14/2/2/2 recall 1: not graduate",
          ev_canary(outcomes_timpang)["shadow"]["decision"]
          ["status"] == "CONTINUE")
    outcomes_tanpa_epoch = [
        {"detected": True, "kelas": kelas}
        for kelas in TEMPLATE_CLASSES for _ in range(5)]
    check("labeled class without epoch: not graduate",
          ev_canary(outcomes_tanpa_epoch)["shadow"]["decision"]
          ["status"] == "CONTINUE")
    outcomes_batas = [
        {"detected": j < 4, "kelas": kelas, "epoch": 1}
        for kelas in TEMPLATE_CLASSES for j in range(5)]
    check("limit exactly support 5 recall/class 0.80: GRADUATE",
          ev_canary(outcomes_batas)["shadow"]["decision"]["status"]
          == "GRADUATE")
    agg_gate = canary_aggregate(outcomes_seimbang20)
    check("aggregate: segment_recall + support/recall per class",
          agg_gate["segment_recall"] == 1.0
          and agg_gate["class_count"] == 4
          and agg_gate["min_class_support"] == 5
          and agg_gate["min_class_recall"] == 1.0
          and agg_gate["epoch_present"] is True
          and all(agg_gate["per_kelas"][k]["support"] == 5
                  and agg_gate["per_kelas"][k]["recall"] == 1.0
                  for k in TEMPLATE_CLASSES))
    check("evidence canary partial without segment_n rejected",
          raises(lambda: shadow_decision(
              300, canary_labeled=True, **grad)))
    check("recall segment x n not round rejected",
          raises(lambda: shadow_decision(
              300, canary_segment_n=20, canary_recall=0.81,
              canary_labeled=True, canary_epoch_present=True,
              canary_class_count=4, canary_min_class_support=5,
              canary_min_class_recall=0.8, **grad)))

    # --- Round4 EGM3-2: check silang metrics-only ---
    check("fb+missed eligible 200+200 > n=300 rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_eligible_n=200,
                          missed_eligible_n=200))))
    check("fb_ess+missed_ess > n without denominator rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_eligible_n=None,
                          missed_eligible_n=None,
                          fb_ess=200, missed_ess=200))))
    check("ESS fb 30/100 not eligible (min ~55,6): halt rejected",
          raises(lambda: shadow_decision(
              100, fb_upper95=0.90, fb_eligible_n=100,
              fb_ess=30)))
    check("ESS label 100/300 not eligible weight {2,10} rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, label_ess=100))))
    kw_tanpa_titik = dict(grad)
    del kw_tanpa_titik["macro_f1"]
    check("lower95 without point macro: not graduate",
          shadow_decision(300, **kw_tanpa_titik)["status"]
          == "CONTINUE")
    check("ece > sqrt(brier) rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, ece=0.05, brier=0.001))))
    check("fb_upper95 below floor Wilson rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_estimate=0.0,
                          fb_upper95=0.01))))
    check("fb_upper95 above floor Wilson accepted",
          shadow_decision(
              300, **dict(grad, fb_estimate=0.0,
                          fb_upper95=0.04))["status"]
          == "GRADUATE")

    # process_time + wall loose like above: cap-first = CPU
    # small; wall strict <1 dtk fragile toward load machine.
    # --- Round4 EGM3-3: DoS key HMAC + JSON width ---
    kunci128 = bytes((i * 37 + 11) % 256 for i in range(128))
    check("key HMAC exact 128 byte accepted",
          len(pool_commitment("v", SEED_A, kunci128)) == 64)
    check("key HMAC 129 byte rejected (cap 32..128)",
          raises(lambda: pool_commitment(
              "v", SEED_A, kunci128 + b"x")))
    cpu0 = _time.process_time()
    wall0 = _time.perf_counter()
    kunci_raksasa_ditolak = raises(lambda: pool_commitment(
        "v", SEED_A, bytes((i * 37 + 11) % 256
                           for i in range(200000))))
    cpu = _time.process_time() - cpu0
    wall = _time.perf_counter() - wall0
    check("key HMAC 200k byte rejected fast "
          "(CPU<1 dtk, wall<10, cap first) "
          f"[cpu={cpu:.3f} wall={wall:.3f}]",
          kunci_raksasa_ditolak and cpu < 1 and wall < 10)
    check("scan JSON list 100001 element rejected",
          raises(lambda: _scan_json_bersih(
              {"x": [0] * (MAX_JSON_LIST + 1)})))
    check("scan JSON list nested width rejected",
          raises(lambda: _scan_json_bersih(
              {"x": [[0] * (MAX_JSON_LIST + 1)]})))
    check("scan JSON dict >1024 key rejected",
          raises(lambda: _scan_json_bersih(
              {f"k{i}": 0 for i in range(MAX_JSON_DICT_KEYS + 1)})))
    check("scan JSON list exact cap accepted",
          _scan_json_bersih({"x": [0] * MAX_JSON_LIST}) is None)
    cpu0 = _time.process_time()
    wall0 = _time.perf_counter()
    lebar_ditolak = raises(lambda: _scan_json_bersih(
        {"x": [0] * 2000000}))
    cpu = _time.process_time() - cpu0
    wall = _time.perf_counter() - wall0
    check("scan JSON list 2 million rejected fast "
          "(CPU<1 dtk, wall<10) "
          f"[cpu={cpu:.3f} wall={wall:.3f}]",
          lebar_ditolak and cpu < 1 and wall < 10)

    # --- Round4 note: seed derived/binding partial/key empty ---
    for nama_turunan, shadow_turunan in (
            ("canary + sufiks", SEED_A + "-shadow"),
            ("32 char first canary", SEED_A[:32]),
            ("canary overturned", SEED_A[::-1]),
            ("canary berpemisah",
             "-".join(SEED_A[i:i + 8]
                      for i in range(0, len(SEED_A), 8))),
            ("substring 16 char canary",
             "xx" + SEED_A[10:26] + "yy")):
        check(f"shadow_seed derived trivial rejected: {nama_turunan}",
              raises(lambda st=shadow_turunan: build_plan({
                  "canary_seed": SEED_A, "shadow_seed": st,
                  "pool_version": "pool-v1"})))
    check("binding records partial 1/2 rejected",
          raises(lambda: shadow_metrics_from_records([
              {"edge": False, "false_blocker": False,
               "id": "a", "content_hash": "a" * 64},
              {"edge": False, "false_blocker": False}])))
    check("binding records all bound accepted",
          shadow_metrics_from_records([
              {"edge": False, "false_blocker": False,
               "id": "a", "content_hash": "a" * 64},
              {"edge": False, "false_blocker": True,
               "id": "b", "content_hash": "b" * 64}])
          ["n_bound_records"] == 2)
    check("key empty explicit aggregate rejected",
          raises(lambda: canary_aggregate(
              [True], pool_version="v", seed=SEED_A, key=b"")))
    check("key empty explicit plan rejected",
          raises(lambda: build_plan(
              {"canary_seed": SEED_A, "pool_version": "v"},
              key=b"")))
    check("key empty explicit evaluate shadow-only rejected",
          raises(lambda: build_evaluate(
              {"shadow": {"metrics": {"n": 100}}}, key=b"")))

    # --- Round5 EGM4: exact vs macro impossible graduate ---
    check("exact 0.85 + macro 0.92 (2 class) rejected defisit",
          raises(lambda: shadow_decision(
              300, **dict(grad, exact=0.85))))
    check("exact 0.85 + macro 1 rejected (iff)",
          raises(lambda: shadow_decision(
              300, **dict(grad, exact=0.85, macro_f1=1.0))))
    check("exact 1 + macro 0.92 rejected (iff)",
          raises(lambda: shadow_decision(
              300, **dict(grad, exact=1.0))))
    check("exact 1 + macro 1 valid GRADUATE",
          shadow_decision(300, **dict(
              grad, exact=1.0, macro_f1=1.0,
              macro_f1_lower95=0.95))["status"] == "GRADUATE")
    check("exact 0.90 + macro 0.90 exact limit defisit valid",
          shadow_decision(300, **dict(
              grad, exact=0.90, macro_f1=0.90))["status"]
          == "GRADUATE")
    check("exact 0.90 + macro 0.91 through limit defisit rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, exact=0.90, macro_f1=0.91))))
    kw_lower_saja = dict(grad, exact=0.90,
                         macro_f1_lower95=0.95)
    del kw_lower_saja["macro_f1"]
    check("lower95 0.95 + exact 0.90 without point rejected",
          raises(lambda: shadow_decision(300, **kw_lower_saja)))
    kw_tanpa_kelas = dict(grad, exact=0.85)
    del kw_tanpa_kelas["label_class_count"]
    check("exact/macro without class_count: not rejected, "
          "not graduate",
          shadow_decision(300, **kw_tanpa_kelas)["status"]
          == "CONTINUE")

    # --- Round5: ESS combined one population ---
    check("label ESS=n uniform + fb mixture rejected combined",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_eligible_n=200,
                          fb_ess=1200.0 ** 2 / 10400.0))))
    check("prob ESS=n uniform + label mixture rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, label_ess=608.0 ** 2 / 1296.0,
                          exact=0.9375))))
    check("ESS mixture consistent one population accepted",
          shadow_decision(
              300, **dict(grad, fb_ess=208.0 ** 2 / 496.0,
                          label_ess=608.0 ** 2 / 1296.0,
                          prob_ess=608.0 ** 2 / 1296.0,
                          exact=0.9375))["status"] == "CONTINUE")
    check("fb+missed mixture rebut pond edge rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_ess=ess_mungil_100,
                          missed_ess=ess_mungil_100,
                          label_ess=ess_mungil_300,
                          prob_ess=ess_mungil_300,
                          exact=2840.0 / 2992.0,
                          missed_critical=92.0 / 992.0))))
    check("population uniform + fb_ess not round without den "
          "ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_eligible_n=None,
                          fb_ess=99.5))))

    # --- Round5: granularity estimate denominator ---
    check("missed 0,095 denominator uniform 100 rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, missed_critical=0.095))))
    check("exact 0,951 denominator uniform 300 rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, exact=0.951))))
    check("fb_estimate 0,015 denominator uniform 100 rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_estimate=0.015,
                          fb_upper95=0.07))))
    kw_gran_seragam = dict(grad, fb_estimate=0.015,
                           fb_upper95=0.07)
    del kw_gran_seragam["fb_ess"]
    check("granularity uniform valid although fb_ess absent "
          "(label menutupi n)",
          raises(lambda: shadow_decision(300, **kw_gran_seragam)))
    check("missed 0,095 denominator mixture b=99 rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, missed_ess=ess_mungil_100,
                          label_ess=ess_mungil_300,
                          prob_ess=ess_mungil_300,
                          exact=2840.0 / 2992.0,
                          missed_critical=0.095))))

    # --- Round5: API canary recall segment vs min class ---
    canary_api = dict(canary_segment_n=20, canary_recall=1.0,
                      canary_labeled=True,
                      canary_epoch_present=True,
                      canary_class_count=4,
                      canary_min_class_support=5,
                      canary_min_class_recall=0.8)
    check("API canary segment recall 1 + min class 0.8 rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, **canary_api))))
    check("API canary segment 0.95 + min class 0.8 valid "
          "GRADUATE",
          shadow_decision(300, **dict(
              grad, **dict(canary_api, canary_recall=0.95)))
          ["status"] == "GRADUATE")
    check("API canary class_count 2 + min support 5 rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, **dict(
                  canary_api, canary_class_count=2,
                  canary_min_class_recall=0.0)))))
    check("API canary 4 class + min support 0 rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, **dict(
                  canary_api, canary_min_class_support=0,
                  canary_min_class_recall=0.0)))))
    check("API canary 2 class min 0/0 recall segment 1: "
          "CONTINUE",
          shadow_decision(300, **dict(grad, **dict(
              canary_api, canary_class_count=2,
              canary_min_class_support=0,
              canary_min_class_recall=0.0)))["status"]
          == "CONTINUE")
    check("API canary min recall 0.81 support 5 rejected "
          "granularitas",
          raises(lambda: shadow_decision(
              300, **dict(grad, **dict(
                  canary_api, canary_recall=0.95,
                  canary_min_class_recall=0.81)))))

    # --- Round6 EGM5: candidate b tersaring kompatibel combined ---
    # Label den 160 ESS 100: candidate b {10, 60} (ESS same).
    # Prob den 300 b=30 force B=30, become only b=10 that
    # kompatibel combined. Exact 0,9525 only eligible
    # granularity at b=60 (381/400), exact 0.95 eligible
    # at b=10 (190/200).
    ess_prob_b30 = 840.0 ** 2 / 4080.0
    check("candidate b tersaring kompatibel combined {10}",
          _joint_ess_candidates(
              300, [("label_ess", 160, 100),
                    ("prob_ess", 300, ess_prob_b30)])
          == {"label_ess": {10}, "prob_ess": {30}})
    check("exact only eligible b not kompatibel rejected",
          raises(lambda: shadow_decision(
              300, exact=0.9525, label_n=160, label_ess=100,
              prob_n=300, prob_ess=ess_prob_b30)))
    check("exact eligible b kompatibel accepted",
          shadow_decision(
              300, exact=0.95, label_n=160, label_ess=100,
              prob_n=300, prob_ess=ess_prob_b30)["status"]
          == "CONTINUE")

    # --- Round6: denominator missing, limit from ESS+n ---
    check("support label 2x200 denominator missing rejected",
          raises(lambda: shadow_decision(
              300, label_class_count=2,
              label_min_class_support=200)))
    check("support label 2x150 denominator missing valid",
          shadow_decision(
              300, label_class_count=2,
              label_min_class_support=150)["status"]
          == "CONTINUE")
    check("support prob 200 denominator missing rejected",
          raises(lambda: shadow_decision(
              300, prob_min_outcome_support=200)))
    check("support label 2x100 + ESS 100 den missing rejected "
          "(den <= 180 from ESS)",
          raises(lambda: shadow_decision(
              300, label_class_count=2,
              label_min_class_support=100, label_ess=100)))
    check("support label 2x90 + ESS 100 den missing valid",
          shadow_decision(
              300, label_class_count=2,
              label_min_class_support=90,
              label_ess=100)["status"] == "CONTINUE")
    for ess_mustahil in (99.5, 299.5, 0.5):
        check(f"fb_ess {ess_mustahil} denominator missing "
              "rejected (without den eligible)",
              raises(lambda e=ess_mustahil: shadow_decision(
                  300, fb_ess=e)))
    check("fb_ess 100 denominator missing valid",
          shadow_decision(300, fb_ess=100)["status"]
          == "CONTINUE")
    check("exact 0,951 ESS 300 den missing n=300 rejected "
          "(den terpaksa 300 uniform)",
          raises(lambda: shadow_decision(
              300, exact=0.951, label_ess=300)))
    check("exact 0.95 ESS 300 denominator missing valid",
          shadow_decision(
              300, exact=0.95, label_ess=300)["status"]
          == "CONTINUE")
    check("missed 0,0951 ESS 100 denominator missing rejected",
          raises(lambda: shadow_decision(
              300, missed_critical=0.0951, missed_ess=100)))
    check("missed 0,095 ESS 100 den missing valid (den 160)",
          shadow_decision(
              300, missed_critical=0.095,
              missed_ess=100)["status"] == "CONTINUE")
    check("missed 0,095 den+ESS missing n=10 rejected",
          raises(lambda: shadow_decision(
              10, missed_critical=0.095)))
    check("missed 0,095 den+ESS missing n=300 valid (19/200)",
          shadow_decision(
              300, missed_critical=0.095)["status"]
          == "CONTINUE")
    check("missed 0,0951 den 100 ESS missing rejected "
          "granularity all b",
          raises(lambda: shadow_decision(
              300, missed_critical=0.0951,
              missed_eligible_n=100)))
    check("missed 0,095 den 100 ESS missing valid (b=25)",
          shadow_decision(
              300, missed_critical=0.095,
              missed_eligible_n=100)["status"] == "CONTINUE")
    # Penghindaran graduate through denominator missing:
    # label+prob ESS 600 at n=600 force den 600 uniform
    # (B 0/600), fb/missed mixture den 300 b=150 force
    # B=300 — combined impossible although all threshold pass.
    ess_campur_300_b150 = 1800.0 ** 2 / 15600.0
    check("graduate den label+prob missing + fb mixture "
          "rejected combined",
          raises(lambda: shadow_decision(
              600, **dict(
                  grad, fb_eligible_n=300,
                  missed_eligible_n=300, label_n=None,
                  prob_n=None, fb_ess=ess_campur_300_b150,
                  missed_ess=ess_campur_300_b150,
                  label_ess=600, prob_ess=600,
                  missed_critical=0.05))))
    check("graduate den label+prob missing uniform valid",
          shadow_decision(
              600, **dict(grad, label_n=None, prob_n=None,
                          label_ess=600,
                          prob_ess=600))["status"]
          == "GRADUATE")
    check("label 1 class support 30 label_n 300 rejected "
          "(den exactly support)",
          raises(lambda: shadow_decision(
              300, label_class_count=1,
              label_min_class_support=30, label_n=300)))
    check("label 1 class support 30 den missing ESS 30 valid",
          shadow_decision(
              300, label_class_count=1,
              label_min_class_support=30, label_ess=30,
              exact=1.0, macro_f1=1.0)["status"]
          == "CONTINUE")

    # --- Round6: limit below diskret recall segment canary ---
    check("limit diskret segment 5 s1 r0,5 = [4, 4]",
          _canary_segment_bounds(5, 1, 0.5) == (4, 4))
    check("limit diskret segment 20 s5 r0,8 = [16, 19]",
          _canary_segment_bounds(20, 5, 0.8) == (16, 19))
    canary_diskret = dict(
        canary_labeled=True, canary_epoch_present=True,
        canary_class_count=4)
    check("API canary segment 5 recall 0.6 min 0.5 rejected "
          "limit below diskret",
          raises(lambda: shadow_decision(
              300, canary_segment_n=5, canary_recall=0.6,
              canary_min_class_support=1,
              canary_min_class_recall=0.5,
              **canary_diskret)))
    check("API canary segment 5 recall 0.8 min 0.5 valid",
          shadow_decision(
              300, canary_segment_n=5, canary_recall=0.8,
              canary_min_class_support=1,
              canary_min_class_recall=0.5,
              **canary_diskret)["status"] == "CONTINUE")
    check("API canary segment 13 recall 3/13 min 0.1 rejected "
          "limit below diskret",
          raises(lambda: shadow_decision(
              300, canary_segment_n=13, canary_recall=3 / 13,
              canary_min_class_support=1,
              canary_min_class_recall=0.1,
              **canary_diskret)))
    check("API canary segment 13 recall 4/13 min 0.1 valid",
          shadow_decision(
              300, canary_segment_n=13, canary_recall=4 / 13,
              canary_min_class_support=1,
              canary_min_class_recall=0.1,
              **canary_diskret)["status"] == "CONTINUE")
    check("API canary min recall 0.81 s5 without recall segment "
          "rejected (not terwujud)",
          raises(lambda: shadow_decision(
              300, canary_segment_n=20,
              canary_min_class_support=5,
              canary_min_class_recall=0.81,
              **canary_diskret)))
    check("API canary segment_n 0 class_count 4 rejected",
          raises(lambda: shadow_decision(
              300, canary_segment_n=0, canary_class_count=4,
              canary_min_class_support=0,
              canary_min_class_recall=0.0)))

    # --- Round7 EGM6: floor Wilson without estimate + Brier 0 ---
    # Floor without fb_estimate = floor estimate 0:
    # z^2/(ESS+z^2); ESS 100 -> 0,03699. Upper95 0.01 at
    # vector graduate without estimate first GRADUATE.
    check("fb_upper95 0.01 ESS 100 without fb_estimate rejected "
          "floor Wilson estimate 0",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_upper95=0.01))))
    check("fb_upper95 0.04 ESS 100 without fb_estimate "
          "GRADUATE (above floor 0,0370)",
          shadow_decision(
              300, **dict(grad, fb_upper95=0.04))["status"]
          == "GRADUATE")
    check("fb_upper95 exact floor Wilson ESS 100 without "
          "estimate GRADUATE",
          shadow_decision(
              300, **dict(grad, fb_upper95=wilson_ci(0, 100)[1]))
          ["status"] == "GRADUATE")
    check("fb_upper95 0.01 ESS missing den 100 without estimate "
          "rejected (kap ESS denominator)",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_upper95=0.01, fb_ess=None))))
    check("fb_upper95 0.01 den+ESS missing missed den 100 "
          "rejected (kap ESS 200, floor 0,0189)",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_upper95=0.01, fb_ess=None,
                          fb_eligible_n=None))))
    check("fb_upper95 0.02 den+ESS missing missed den 100 valid "
          "CONTINUE",
          shadow_decision(
              300, **dict(grad, fb_upper95=0.02, fb_ess=None,
                          fb_eligible_n=None))["status"]
          == "CONTINUE")
    check("fb_upper95 0.01 without estimate/ESS/den n=300 "
          "rejected (kap ESS n, floor 0,0126)",
          raises(lambda: shadow_decision(300, fb_upper95=0.01)))
    check("fb_upper95 0.02 without estimate/ESS/den n=300 valid",
          shadow_decision(300, fb_upper95=0.02)["status"]
          == "CONTINUE")
    check("fb_upper95 0,015 missed den 200 rejected floor "
          "kap ESS disjoint 100",
          raises(lambda: shadow_decision(
              300, fb_upper95=0.015, missed_eligible_n=200)))
    check("fb_upper95 0.04 missed den 200 valid CONTINUE",
          shadow_decision(300, fb_upper95=0.04,
                          missed_eligible_n=200)["status"]
          == "CONTINUE")
    # Estimate present, ESS missing: floor Wilson estimate at
    # kap ESS denominator (0.02/100 -> hi 0,0700).
    check("fb_upper95 0.05 estimate 0.02 ESS missing den 100 "
          "rejected floor Wilson kap ESS",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_upper95=0.05,
                          fb_estimate=0.02, fb_ess=None))))
    # Round 8: accepted (not InputError) but HALT —
    # upper95 0.08 > 0.05 and denominator 100 prove
    # ESS >= 55,559 although ESS dihilangkan.
    check("fb_upper95 0.08 estimate 0.02 ESS missing den 100 "
          "valid accepted, HALT proven",
          shadow_decision(
              300, **dict(grad, fb_upper95=0.08,
                          fb_estimate=0.02, fb_ess=None))["status"]
          == "HALT")
    # Brier exact 0: prob = outcome each record, value prob
    # only {0, 1} — distinct > 2 impossible (first GRADUATE).
    for distinct_mustahil in (3, 10):
        check(f"brier 0 distinct {distinct_mustahil} rejected",
              raises(lambda d=distinct_mustahil: shadow_decision(
                  300, **dict(grad, brier=0.0, ece=0.0,
                              prob_distinct_count=d))))
    check("brier 0 distinct 2 second outcome present GRADUATE",
          shadow_decision(
              300, **dict(grad, brier=0.0, ece=0.0,
                          prob_distinct_count=2))["status"]
          == "GRADUATE")
    check("brier 0 distinct 1 second outcome present rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, brier=0.0, ece=0.0,
                          prob_distinct_count=1))))
    check("brier 0 distinct 2 one outcome absent rejected",
          raises(lambda: shadow_decision(
              300, **dict(grad, brier=0.0, ece=0.0,
                          prob_distinct_count=2,
                          prob_min_outcome_support=0))))
    check("brier 0 distinct 1 one outcome absent valid "
          "CONTINUE",
          shadow_decision(
              300, **dict(grad, brier=0.0, ece=0.0,
                          prob_distinct_count=1,
                          prob_min_outcome_support=0))["status"]
          == "CONTINUE")
    check("brier mungil > 0 distinct 3 valid GRADUATE "
          "(only exact 0 that impossible)",
          shadow_decision(
              300, **dict(grad, brier=1e-9, ece=0.0,
                          prob_distinct_count=3))["status"]
          == "GRADUATE")

    # --- Round8 EGM7: HALT proven without ESS + z Wilson ---
    # ESS minimum mixture weight {2, 10}: denominator 54
    # exact 30,0 (b=9), 53 only 29,446 (b=9), 100 = 55,559
    # (b=17). Menghilangkan ESS not menghindar if
    # denominator itself prove ESS >= 30.
    d_halt54 = shadow_decision(300, fb_upper95=0.90,
                               fb_eligible_n=54)
    check("fb upper95 0.90 ESS missing den 54 HALT "
          "(ESS minimum exact 30)",
          d_halt54["status"] == "HALT"
          and "terbukti" in d_halt54["halt_reasons"][0])
    check("fb upper95 0.90 ESS missing den 53 CONTINUE "
          "(ESS minimum 29,446 < 30, control valid)",
          shadow_decision(300, fb_upper95=0.90,
                          fb_eligible_n=53)["status"]
          == "CONTINUE")
    check("fb upper95 0.90 ESS missing den 100 HALT "
          "(ESS minimum 55,559)",
          shadow_decision(300, fb_upper95=0.90,
                          fb_eligible_n=100)["status"] == "HALT")
    check("missed 0.50 ESS missing den 54 HALT",
          shadow_decision(300, missed_critical=0.50,
                          missed_eligible_n=54)["status"]
          == "HALT")
    # 45/89 eligible granularity den 53 at b=9 only
    # (ESS 29,446): denominator+granularity not
    # prove ESS >= 30, become CONTINUE valid. (0.50 at
    # den 53 instead impossible granularity = InputError.)
    check("missed 45/89 ESS missing den 53 CONTINUE "
          "(b=9, ESS 29,446)",
          shadow_decision(300, missed_critical=45.0 / 89.0,
                          missed_eligible_n=53)["status"]
          == "CONTINUE")
    check("missed 0.50 ESS missing den 100 HALT",
          shadow_decision(300, missed_critical=0.50,
                          missed_eligible_n=100)["status"]
          == "HALT")
    check("build_evaluate metrics ESS missing den 100/100 "
          "HALT (breaker EGM7)",
          build_evaluate({"shadow": {"metrics": {
              "n": 300, "fb_upper95": 0.90,
              "missed_critical": 0.50, "fb_eligible_n": 100,
              "missed_eligible_n": 100}}})
          ["shadow"]["decision"]["status"] == "HALT")
    # Denominator < 54 also can prove through
    # granularity/option combined: 27/53 only eligible b=0/53
    # (ESS 53); population label uniform force ESS = den.
    check("missed 27/53 ESS missing den 53 HALT "
          "(granularity force b=0/53, ESS 53)",
          shadow_decision(300, missed_critical=27.0 / 53.0,
                          missed_eligible_n=53)["status"]
          == "HALT")
    check("fb estimate 27/53 ESS missing den 53 HALT "
          "(granularity force ESS 53)",
          shadow_decision(300, fb_upper95=0.90,
                          fb_estimate=27.0 / 53.0,
                          fb_eligible_n=53)["status"] == "HALT")
    check("fb ESS missing den 30 + label uniform n HALT "
          "(population uniform force ESS = den = 30)",
          shadow_decision(300, fb_upper95=0.90,
                          fb_eligible_n=30, label_n=300,
                          label_ess=300)["status"] == "HALT")
    # Control valid that must not follow HALT: denominator+ESS
    # same-same missing (denominator can mungil), not
    # checkpoint, metric exact threshold (limit strict).
    check("fb upper95 0.90 den+ESS missing CONTINUE "
          "(without denominator evidence)",
          shadow_decision(300, fb_upper95=0.90)["status"]
          == "CONTINUE")
    check("fb upper95 0.90 ESS missing den 100 not "
          "checkpoint 350 CONTINUE",
          shadow_decision(350, fb_upper95=0.90,
                          fb_eligible_n=100)["status"]
          == "CONTINUE")
    check("fb upper95 exact 0.05 ESS missing den 100 "
          "not HALT (limit strict)",
          shadow_decision(300, fb_upper95=0.05,
                          fb_eligible_n=100)["status"]
          == "CONTINUE")
    check("missed exact 0.10 ESS missing den 100 "
          "not HALT (limit strict)",
          shadow_decision(300, missed_critical=0.10,
                          missed_eligible_n=100)["status"]
          == "CONTINUE")
    # ESS explicit remain like previous, including ESS
    # minimum mixture exactly at denominator 100.
    check("fb ESS explicit minimum mixture den 100 HALT",
          shadow_decision(
              300, fb_upper95=0.90, fb_eligible_n=100,
              fb_ess=(200.0 + 8 * 17) ** 2
              / (400.0 + 96 * 17))["status"] == "HALT")
    # wilson_ci z: not number until positive = InputError
    # (first z=-1 lower>upper, nan/inf silent-silent (0, 1),
    # not-number TypeError); z valid not change.
    for z_rusak in (-1, 0, float("nan"), float("inf"),
                    float("-inf"), "x", True, None):
        check(f"wilson_ci z={z_rusak!r} rejected",
              raises(lambda zz=z_rusak: wilson_ci(0, 100, z=zz)))
    check("wilson_ci n=0 z=-1 remain rejected",
          raises(lambda: wilson_ci(0, 0, z=-1)))
    check("wilson_ci z=2 valid: hi 0/100 = 4/104",
          approx(wilson_ci(0, 100, z=2)[1], 4.0 / 104.0))
    check("wilson_ci z=0.5 valid: hi 0/100 = 0.25/100,25",
          approx(wilson_ci(0, 100, z=0.5)[1], 0.25 / 100.25))
    check("wilson_ci z default not change",
          approx(wilson_ci(0, 100)[1], 0.03699349820698568,
                 1e-12)
          and approx(wilson_ci(50, 100)[0],
                     0.4038315303659956, 1e-12))

    # --- Round9 EGM8: exact_den ditegakkan + z Wilson type ---
    # Denominator+ESS missing and estimate subset None (prob
    # est always None; label est only exact) first return
    # None without check exact_den vs support_lb: metric present
    # (support_lb=1) side by side distinct/class 0
    # (exact_den=0) pass CONTINUE. Now InputError in
    # all branch, including n giant.
    for nama_r9, kw_r9 in (
            ("brier 0 distinct 0",
             dict(brier=0.0, prob_distinct_count=0)),
            ("ece distinct 0",
             dict(ece=0.03, prob_distinct_count=0)),
            ("brier > 0 distinct 0",
             dict(brier=0.05, prob_distinct_count=0)),
            ("brier > 0 distinct 0 support outcome 0",
             dict(brier=0.05, prob_distinct_count=0,
                  prob_min_outcome_support=0)),
            ("macro class 0",
             dict(macro_f1=0.9, label_class_count=0)),
            ("macro+lower95 class 0",
             dict(macro_f1_lower95=0.9, macro_f1=0.92,
                  label_class_count=0)),
            ("lower95 only class 0",
             dict(macro_f1_lower95=0.9, label_class_count=0)),
            # Analog sekelas: min support label 0 mean
            # subset label empty (computed min empty 0,
            # not empty >= 1).
            ("macro min support label 0",
             dict(macro_f1=0.9, label_min_class_support=0)),
            ("exact min support label 0",
             dict(exact=0.9, label_min_class_support=0)),
            ("lower95 min support label 0",
             dict(macro_f1_lower95=0.9,
                  label_min_class_support=0)),
            ("label_n 10 min support label 0",
             dict(label_n=10, label_min_class_support=0)),
            ("label_ess 10 min support label 0",
             dict(label_ess=10, label_min_class_support=0))):
        check(f"{nama_r9} den+ESS missing rejected",
              raises(lambda kw=kw_r9: shadow_decision(300, **kw)))
    for nama_r9, kw_r9 in (
            ("exact class 0 n=2000",
             dict(exact=0.9, label_class_count=0)),
            ("macro class 0 n=2000",
             dict(macro_f1=0.9, label_class_count=0)),
            ("brier distinct 0 n=2000",
             dict(brier=0.0, prob_distinct_count=0))):
        check(f"{nama_r9} remain rejected (not CAP_EXCEEDED)",
              raises(lambda kw=kw_r9: shadow_decision(2000, **kw)))
    # Enumerasi den+ESS missing berbasis limit on den:
    # exact_den/cap small dienumerasi exactly although n=2000.
    check("exact 0,123 label 1 class support 30 n=2000 "
          "rejected granularity denominator 30",
          raises(lambda: shadow_decision(
              2000, exact=0.123, label_class_count=1,
              label_min_class_support=30)))
    check("exact 0.9 label 1 class support 30 n=2000 valid "
          "CAP_EXCEEDED (control)",
          shadow_decision(
              2000, exact=0.9, label_class_count=1,
              label_min_class_support=30)["status"]
          == "CAP_EXCEEDED")
    check("fb_estimate 1/49 cap disjoint 10 n=2000 rejected",
          raises(lambda: shadow_decision(
              2000, fb_estimate=1.0 / 49.0,
              missed_eligible_n=1990)))
    check("fb_estimate 0.1 cap disjoint 10 n=2000 valid "
          "CAP_EXCEEDED (control)",
          shadow_decision(
              2000, fb_estimate=0.1,
              missed_eligible_n=1990)["status"]
          == "CAP_EXCEEDED")
    # Control valid must not follow rejected: support 0
    # alone = subset empty; prob support outcome 0
    # valid side by side metric (one outcome absent); label
    # 1 class support 30 valid side by side macro.
    for nama_r9, kw_r9 in (
            ("distinct 0 alone",
             dict(prob_distinct_count=0)),
            ("class 0 alone", dict(label_class_count=0)),
            ("min support label 0 alone",
             dict(label_min_class_support=0)),
            ("class 0 + min support 0",
             dict(label_class_count=0,
                  label_min_class_support=0)),
            ("distinct 0 + support outcome 0",
             dict(prob_distinct_count=0,
                  prob_min_outcome_support=0)),
            ("brier support outcome 0 without distinct",
             dict(brier=0.05, prob_min_outcome_support=0)),
            ("macro label 1 class support 30",
             dict(macro_f1=0.9, label_class_count=1,
                  label_min_class_support=30)),
            ("brier distinct 1 support outcome 0",
             dict(brier=0.05, prob_distinct_count=1,
                  prob_min_outcome_support=0))):
        check(f"{nama_r9} valid CONTINUE (control round 9)",
              shadow_decision(300, **kw_r9)["status"]
              == "CONTINUE")
    # Control that already rejected before round 9 remain
    # rejected; gap this cannot become GRADUATE/HALT.
    for nama_r9, kw_r9 in (
            ("distinct 0 + prob_n 10 + brier",
             dict(brier=0.0, prob_distinct_count=0, prob_n=10)),
            ("distinct 0 + prob_ess 10 + brier",
             dict(brier=0.0, prob_distinct_count=0,
                  prob_ess=10)),
            ("distinct 0 + support 0 + brier 0",
             dict(brier=0.0, prob_distinct_count=0,
                  prob_min_outcome_support=0)),
            ("exact class 0",
             dict(exact=0.9, label_class_count=0))):
        check(f"{nama_r9} remain rejected (control round 9)",
              raises(lambda kw=kw_r9: shadow_decision(300, **kw)))
    check("graduation full + distinct 0 rejected "
          "(not GRADUATE)",
          raises(lambda: shadow_decision(
              300, **dict(grad, prob_distinct_count=0))))
    check("graduation full + class 0 rejected "
          "(not GRADUATE)",
          raises(lambda: shadow_decision(
              300, **dict(grad, label_class_count=0))))
    # z Wilson: Decimal/Fraction/int large accepted via
    # konversi float (identical value float-nya); Decimal
    # NaN/inf/negative/zero and Fraction zero/negative rejected;
    # k/n Decimal/Fraction/int > 10**18 remain rejected
    # matching docstring.
    from decimal import Decimal as _Dec9
    from fractions import Fraction as _Frac9
    check("wilson_ci z Decimal 1.96 identical float 1.96",
          wilson_ci(50, 100, z=_Dec9("1.96"))
          == wilson_ci(50, 100, z=1.96))
    check("wilson_ci z Fraction 49/25 identical float 1.96",
          wilson_ci(50, 100, z=_Frac9(49, 25))
          == wilson_ci(50, 100, z=1.96))
    check("wilson_ci z int 10**30 = (0, 1) limit float",
          wilson_ci(50, 100, z=10 ** 30) == (0.0, 1.0))
    check("wilson_ci z Decimal 1e999999 = (0, 1)",
          wilson_ci(50, 100, z=_Dec9("1e999999")) == (0.0, 1.0))
    check("wilson_ci z Fraction giant = (0, 1)",
          wilson_ci(50, 100, z=_Frac9(10 ** 30, 1))
          == (0.0, 1.0))
    check("wilson_ci z Decimal mungil underflow = (p, p)",
          wilson_ci(50, 100, z=_Dec9("1e-999999"))
          == (0.5, 0.5))
    for z_rusak9 in (_Dec9("NaN"), _Dec9("Infinity"),
                     _Dec9("-1"), _Dec9("0"), _Frac9(0, 1),
                     _Frac9(-1, 2), 1 + 1j):
        check(f"wilson_ci z={z_rusak9!r} rejected",
              raises(lambda zz=z_rusak9: wilson_ci(0, 100, z=zz)))
    check("wilson_ci k Decimal rejected (docstring k/n)",
          raises(lambda: wilson_ci(_Dec9(1), 100)))
    check("wilson_ci n Fraction rejected (docstring k/n)",
          raises(lambda: wilson_ci(1, _Frac9(100, 1))))
    check("wilson_ci k/n int > 10**18 rejected",
          raises(lambda: wilson_ci(10 ** 19, 10 ** 19)))
    # Formula stable a = z^2/n: z float large + n giant
    # (a=100) not (0, 1); n denormal not ZeroDivision.
    lo9, hi9 = wilson_ci(5e307, 1e308, z=1e155)
    check("wilson_ci z=1e155 n=1e308 a=100 exactly",
          approx(lo9, 0.5 - math.sqrt(2525.0) / 101.0, 1e-12)
          and approx(hi9, 0.5 + math.sqrt(2525.0) / 101.0,
                     1e-12))
    check("wilson_ci n denormal = (0, 1) without crash",
          wilson_ci(0, 5e-324, z=2) == (0.0, 1.0)
          and wilson_ci(5e-324, 5e-324, z=2) == (0.0, 1.0))

    # --- Round10 EGM9: int giant in-process not crash ---
    # shadow_decision(10**10000) first crash ValueError limit
    # digit int->str in reasons CAP_EXCEEDED, and
    # label_class_count=10**10000 crash that same in _echo
    # _denominator (CLI terlindungi cap digit JSON, path
    # in-process not). Now cap int in-process
    # 10**18 (pattern _is_num/seed/epoch/k-n Wilson): n exact
    # cap remain CAP_EXCEEDED (control), in its on
    # InputError clean; _echo itself not crash for
    # int/kontainer giant.
    H10 = 10 ** 10000
    check("n=10**18 valid CAP_EXCEEDED (control round 10)",
          shadow_decision(10 ** 18)["status"] == "CAP_EXCEEDED")
    check("n=10**18+1 rejected clean (cap int in-process)",
          raises(lambda: shadow_decision(10 ** 18 + 1)))
    check("n=10**10000 rejected clean, not crash digit",
          raises(lambda: shadow_decision(H10)))
    check("n=-10**10000 rejected clean",
          raises(lambda: shadow_decision(-H10)))
    # Sweep all argument shadow_decision: int giant in
    # field which also (prob/ESS/denominator/support/canary)
    # = InputError, not crash besides that.
    for nama10 in (
            "fb_upper95", "missed_critical", "macro_f1_lower95",
            "exact", "ece", "fb_eligible_n", "missed_eligible_n",
            "label_n", "prob_n", "macro_f1", "fb_estimate",
            "brier", "fb_ess", "missed_ess", "label_ess",
            "prob_ess", "label_class_count",
            "label_min_class_support",
            "prob_min_outcome_support", "prob_distinct_count",
            "canary_recall", "canary_segment_n", "canary_labeled",
            "canary_epoch_present", "canary_class_count",
            "canary_min_class_support",
            "canary_min_class_recall"):
        check(f"shadow_decision {nama10}=10**10000 rejected",
              raises(lambda nm=nama10: shadow_decision(
                  300, **{nm: H10})))
    # Kombinasi n giant + ESS/denominator/metric (first
    # OverflowError float in helper) remain InputError.
    for nama10, kw10 in (
            ("n giant + fb_ess", dict(fb_ess=100)),
            ("n giant + denominator giant",
             dict(fb_eligible_n=H10)),
            ("n giant + exact/class giant",
             dict(exact=0.9, macro_f1=0.95,
                  label_class_count=H10)),
            ("n giant + fb_upper95/denominator giant",
             dict(fb_upper95=0.01, fb_eligible_n=H10))):
        check(f"{nama10} rejected clean",
              raises(lambda kw=kw10: shadow_decision(H10, **kw)))
    # Control limit cap denominator/support/injeksi valid.
    check("denominator=10**18 at n=10**18 CAP (control)",
          shadow_decision(10 ** 18,
                          fb_eligible_n=10 ** 18)["status"]
          == "CAP_EXCEEDED")
    check("class=10**18 + exact/macro n=10**18 CAP (control)",
          shadow_decision(10 ** 18, exact=0.9, macro_f1=0.95,
                          label_class_count=10 ** 18)["status"]
          == "CAP_EXCEEDED")
    check("injeksi=10**18 rotation valid (control)",
          rotation_decision(10 ** 18, 1)["rotate"] is True)
    check("injeksi=10**10000 rejected clean",
          raises(lambda: rotation_decision(H10, 1)))
    # _echo not crash and remain limited; value normal intact.
    _selfref10 = []
    _selfref10.append(_selfref10)
    for nama10, nilai10 in (
            ("int giant", H10), ("list int giant", [H10]),
            ("dict int giant", {"x": H10}),
            ("self-referential", _selfref10),
            ("Fraction giant", _Frac9(H10, 3))):
        check(f"_echo {nama10} limited without crash",
              len(_echo(nilai10)) <= 64)
    check("_echo value normal not change",
          _echo(123) == "123" and _echo(["a"]) == "['a']"
          and _echo(10 ** 18) == str(10 ** 18))
    # build_evaluate in-process: metrics/records/canary
    # int giant = InputError clean in all position.
    for nama10, data10 in (
            ("metrics n giant",
             {"shadow": {"metrics": {"n": H10}}}),
            ("metrics denominator giant",
             {"shadow": {"metrics": {"n": 300,
                                     "label_n": H10}}}),
            ("metrics support giant",
             {"shadow": {"metrics": {"n": 300,
                                     "label_class_count": H10}}}),
            ("metrics n giant + records",
             {"shadow": {"records": [{"edge": False}],
                         "metrics": {"n": H10}}}),
            ("metrics denominator giant + records",
             {"shadow": {"records": [{"edge": False}],
                         "metrics": {"fb_eligible_n": H10}}}),
            ("metrics support giant + records",
             {"shadow": {"records": [{"edge": False}],
                         "metrics": {"label_class_count": H10}}}),
            ("records pi list int giant",
             {"shadow": {"records": [{"edge": False,
                                      "pi": [H10]}],
                         "metrics": {"n": 1}}}),
            ("records weight giant",
             {"shadow": {"records": [{"edge": False,
                                      "weight": H10}],
                         "metrics": {"n": 1}}}),
            ("canary injeksi giant",
             {"canary": {"outcomes": [True],
                         "injections_since_rotation": H10,
                         "days_since_rotation": 1}}),
            ("canary window giant",
             {"canary": {"outcomes": [True], "window": H10}})):
        check(f"build_evaluate {nama10} rejected clean",
              raises(lambda d=data10: build_evaluate(d)))
    check("build_evaluate n=10**18 CAP (control)",
          build_evaluate({"shadow": {"metrics": {
              "n": 10 ** 18}}})["shadow"]["decision"]["status"]
          == "CAP_EXCEEDED")

    # --- Round11 EGM10: subclass evil in-process ---
    # Subclass int/float/str/list/dict/set/tuple/bytes/
    # Decimal/Fraction that dunder-nya explode (repr/str/
    # format/float/eq/hash/iter/getitem/items) first crash
    # menembus _echo and point format/validation other.
    # Now value accepted normalized to type plain
    # in point validation: value subclass valid = value
    # its plain exactly (decision/CAP/rotate same, output
    # type plain JSON-serializable), its remainder InputError.
    def _boom11(nama):
        def _f(self, *a, **kw):
            raise RuntimeError("evil-" + nama)
        return _f

    class _EI11(int):
        __str__ = _boom11("str")
        __repr__ = _boom11("repr")
        __format__ = _boom11("fmt")
        __int__ = _boom11("int")
        __float__ = _boom11("float")
        __index__ = _boom11("idx")
        __bool__ = _boom11("bool")
        __eq__ = _boom11("eq")
        __ne__ = _boom11("ne")
        __lt__ = _boom11("lt")
        __le__ = _boom11("le")
        __gt__ = _boom11("gt")
        __ge__ = _boom11("ge")
        __hash__ = _boom11("hash")
        __abs__ = _boom11("abs")
        __add__ = _boom11("add")
        __radd__ = _boom11("radd")
        __mul__ = _boom11("mul")
        __rmul__ = _boom11("rmul")

    class _EF11(float):
        __str__ = _boom11("str")
        __repr__ = _boom11("repr")
        __format__ = _boom11("fmt")
        __float__ = _boom11("float")
        __bool__ = _boom11("bool")
        __eq__ = _boom11("eq")
        __lt__ = _boom11("lt")
        __le__ = _boom11("le")
        __gt__ = _boom11("gt")
        __ge__ = _boom11("ge")
        __hash__ = _boom11("hash")
        __abs__ = _boom11("abs")
        __add__ = _boom11("add")
        __mul__ = _boom11("mul")

    class _ES11(str):
        __str__ = _boom11("str")
        __repr__ = _boom11("repr")
        __format__ = _boom11("fmt")
        __eq__ = _boom11("eq")
        __hash__ = _boom11("hash")
        __len__ = _boom11("len")
        __iter__ = _boom11("iter")
        __getitem__ = _boom11("getitem")
        strip = _boom11("strip")
        lower = _boom11("lower")

    class _ESK11(str):
        # Key dict: hash/eq normal (dict berkunci hash
        # explode cannot built caller), repr/
        # str/format/len/iter/getitem explode.
        __str__ = _boom11("str")
        __repr__ = _boom11("repr")
        __format__ = _boom11("fmt")
        __len__ = _boom11("len")
        __iter__ = _boom11("iter")
        __getitem__ = _boom11("getitem")
        strip = _boom11("strip")

    class _EL11(list):
        __repr__ = _boom11("repr")
        __iter__ = _boom11("iter")
        __len__ = _boom11("len")
        __getitem__ = _boom11("getitem")
        __bool__ = _boom11("bool")

    class _ED11(dict):
        __repr__ = _boom11("repr")
        __iter__ = _boom11("iter")
        __len__ = _boom11("len")
        __getitem__ = _boom11("getitem")
        __contains__ = _boom11("contains")
        get = _boom11("get")
        items = _boom11("items")
        keys = _boom11("keys")
        __bool__ = _boom11("bool")

    class _ESet11(set):
        __repr__ = _boom11("repr")
        __iter__ = _boom11("iter")
        __len__ = _boom11("len")

    class _ET11(tuple):
        __repr__ = _boom11("repr")
        __iter__ = _boom11("iter")
        __len__ = _boom11("len")
        __getitem__ = _boom11("getitem")

    class _EB11(bytes):
        __repr__ = _boom11("repr")
        __len__ = _boom11("len")
        __iter__ = _boom11("iter")
        __getitem__ = _boom11("getitem")
        hex = _boom11("hex")
        __hash__ = _boom11("hash")
        __eq__ = _boom11("eq")

    from decimal import Decimal as _Dec11
    from fractions import Fraction as _Frac11

    class _EDec11(_Dec11):
        __str__ = _boom11("str")
        __repr__ = _boom11("repr")
        __format__ = _boom11("fmt")
        __float__ = _boom11("float")
        __eq__ = _boom11("eq")
        __gt__ = _boom11("gt")
        is_finite = _boom11("isfin")

    class _EFrac11(_Frac11):
        __str__ = _boom11("str")
        __repr__ = _boom11("repr")
        __format__ = _boom11("fmt")
        __float__ = _boom11("float")
        __eq__ = _boom11("eq")
        __gt__ = _boom11("gt")

    # Breaker brief exactly.
    check("_echo EvilInt not crash",
          _echo(_EI11(5)) == "5"
          and _echo([_EI11(5)]) == "[5]")
    check("shadow fb_eligible EvilInt 400 InputError clean",
          raises(lambda: shadow_decision(
              300, fb_eligible_n=_EI11(400))))
    check("shadow EvilInt 301 = plain 301",
          shadow_decision(_EI11(301)) == shadow_decision(301))
    check("shadow EvilInt 10**18 CAP_EXCEEDED",
          shadow_decision(_EI11(10 ** 18))["status"]
          == "CAP_EXCEEDED")
    check("rotation EvilInt 30 rotate",
          rotation_decision(_EI11(30), 1)["rotate"] is True)
    check("build_evaluate pi EvilFloat valid",
          build_evaluate({"shadow": {"records": [
              {"edge": False, "pi": _EF11(0.1)}],
              "metrics": {"n": _EI11(1)}}})["shadow"]
          ["decision"]["status"] == "CONTINUE")
    check("metrics key EvilStr known valid, not known "
          "InputError clean",
          build_evaluate({"shadow": {"metrics": {
              _ESK11("n"): 300}}})["shadow"]["decision"]
          ["status"] == "CONTINUE"
          and raises(lambda: build_evaluate(
              {"shadow": {"metrics": {_ESK11("zzz"): 1,
                                      "n": 300}}})))
    # _echo all subclass + nit tuple/set + repr giant
    # not dimaterialisasi (Decimal/Fraction digit giant
    # diringkas), value normal intact.
    for nama11, nilai11, harap11 in (
            ("float", _EF11(0.5), "0.5"),
            ("str", _ES11("abc"), "'abc'"),
            ("list", _EL11([1, 2]), "[1, 2]"),
            ("dict", _ED11(a=_EI11(1)), "{'a': 1}"),
            ("set", _ESet11([1]), "{1}"),
            ("tuple", _ET11((1, 2)), "(1, 2)"),
            ("bytes", _EB11(b"ab"), "b'ab'"),
            ("Decimal", _EDec11("1.5"), "Decimal('1.5')"),
            ("Fraction", _EFrac11(3, 2), "Fraction(3, 2)"),
            ("tuple 1", (1,), "(1,)"),
            ("tuple empty", (), "()"),
            ("set empty", set(), "set()"),
            ("frozenset empty", frozenset(), "frozenset()"),
            ("frozenset", frozenset([1]), "frozenset({1})")):
        check(f"_echo subclass {nama11} = repr plain",
              _echo(nilai11) == harap11)
    check("_echo Decimal/Fraction giant diringkas limited",
          len(_echo(_Dec11("9" * 5000))) <= 64
          and len(_echo(_Frac11(10 ** 5000, 3))) <= 64
          and _echo(_Dec11("NaN")) == "Decimal('NaN')")
    # Sweep analog: all kwarg shadow_decision subclass
    # valid = decision plain; subclass type wrong/analog
    # float __float__ explode in _prob/_ess_value/rotation
    # days = InputError or decision valid, not crash.
    for nama11, kw11 in (
            ("prob", dict(fb_upper95=_EF11(0.5))),
            ("ess float", dict(fb_ess=_EF11(100))),
            ("ess int", dict(fb_ess=_EI11(100))),
            ("denominator", dict(fb_eligible_n=_EI11(100))),
            ("support", dict(label_class_count=_EI11(2))),
            ("canary segment", dict(canary_segment_n=_EI11(20),
                                   canary_recall=_EF11(0.9)))):
        check(f"shadow {nama11} subclass not crash",
              shadow_decision(_EI11(300), **kw11)["status"]
              in ("CONTINUE", "HALT", "GRADUATE",
                  "STOP_NO_GRADUATION", "CAP_EXCEEDED"))
    check("rotation days/k/max_days subclass = plain",
          rotation_decision(_EI11(0), _EF11(20))
          == rotation_decision(0, 20.0)
          and rotation_decision(30, 0, k=_EI11(25),
                                max_days=_EF11(14))["rotate"]
          is True)
    check("wilson k/n/z subclass = plain",
          wilson_ci(_EI11(8), _EI11(10), z=_EF11(1.96))
          == wilson_ci(8, 10, z=1.96)
          and wilson_ci(8, 10, z=_EDec11("1.96"))
          == wilson_ci(8, 10, z=1.96)
          and wilson_ci(8, 10, z=_EFrac11(49, 25))
          == wilson_ci(8, 10, z=1.96))
    check("generate/pool/verify subclass = plain",
          generate_canaries(_ES11(SEED_A), _EI11(4))
          == generate_canaries(SEED_A, 4)
          and pool_commitment(_ES11("pool-v1"), _ES11(SEED_A),
                              _EB11(key)) == com
          and verify_commitment("pool-v1", SEED_A, key,
                                _ES11(com)))
    check("rolling/canary aggregate subclass = plain",
          rolling_recall(_EL11([True, False] * 25),
                         window=_EI11(50))["n"] == 50
          and canary_aggregate(_EL11([_ED11(
              detected=True, kelas=_ES11("off_by_one"),
              epoch=_EI11(1))]))["segment_n"] == 1)
    check("select/binding subclass = plain",
          select_shadow(_EL11([_ED11(id=_ES11("a"),
                                     edge=True)]), _EI11(7))
          == select_shadow([{"id": "a", "edge": True}], 7)
          and selection_binding(
              [{"id": _ES11("a"), "edge": True,
                "content_hash": _ES11("a" * 64)}], _ES11("s"))
          == selection_binding(
              [{"id": "a", "edge": True,
                "content_hash": "a" * 64}], "s"))
    check("ipw/brier/ece/macro/weighted subclass = plain",
          ipw_estimate(_EL11([_ET11((_EF11(2), True))]))["n"]
          == 1
          and brier_score([(_EF11(0.5), _EI11(1))]) == 0.25
          and expected_calibration_error(
              [(_EF11(0.5), True)], bins=_EI11(10)) == 0.5
          and macro_f1_and_exact(
              [(_ES11("a"), _ES11("a"))])["exact"] == 1.0
          and weighted_label_metrics(
              [(_EF11(2), _ES11("a"), _ES11("a"))])["exact"]
          == 1.0)
    check("build_plan subclass = plain + JSON plain",
          build_plan(_ED11(canary_seed=_ES11(SEED_A),
                           pool_version=_ES11("pool-v1"),
                           canary_count=_EI11(4)), key=_EB11(key))
          == build_plan({"canary_seed": SEED_A,
                         "pool_version": "pool-v1",
                         "canary_count": 4}, key=key))
    check("output subclass JSON-serializable type plain",
          json.loads(json.dumps(shadow_decision(
              _EI11(300), fb_eligible_n=_EI11(100))))["n"]
          == 300
          and type(rotation_decision(
              _EI11(30), _EF11(1))["injections_since_rotation"])
          is int)
    # Structure in-process self-referential/too in
    # stop in cap normalization, not RecursionError.
    _selfref11 = {"shadow": {"metrics": {"n": 300}}}
    _selfref11["x"] = _selfref11
    check("build_evaluate self-referential InputError clean",
          raises(lambda: build_evaluate(_selfref11)))

    # --- Round 12 EGM11: bypass dict berkunci non-string,
    # parameter bool, Fraction/Decimal property override.
    class _EFrac12(_Frac11):
        @property
        def numerator(self):
            raise RuntimeError("evil-num")

        @property
        def denominator(self):
            raise RuntimeError("evil-den")

    class _EDec12(_Dec11):
        @property
        def numerator(self):
            raise RuntimeError("evil-num")

        @property
        def sign(self):
            raise RuntimeError("evil-sign")

        as_tuple = _boom11("tuple")
        is_finite = _boom11("isfin")

    # 1. Dict outcome berkunci non-string no longer
    # pass normalization: class EvilStr (eq/hash explode)
    # and EvilStrK (repr explode) = value its plain, key
    # per_class/rolling_per_class type str plain.
    _agg12 = canary_aggregate([{1: "x", "detected": True,
                                "kelas": _ES11("off_by_one")}])
    check("agg dict non-string class EvilStr = plain",
          _agg12 == canary_aggregate(
              [{"detected": True, "kelas": "off_by_one"}])
          and all(type(k) is str for k in _agg12["per_kelas"])
          and all(type(k) is str
                  for k in _agg12["rolling_per_kelas"]))
    check("agg dict non-string class/epoch subclass = plain",
          canary_aggregate([{1: "x", "detected": True,
                             "kelas": _ESK11("off_by_one"),
                             "epoch": _ES11("2026-01-01")}])
          == canary_aggregate(
              [{"detected": True, "kelas": "off_by_one",
                "epoch": "2026-01-01"}])
          and canary_aggregate(
              [{1: "x", _ESK11("detected"): True,
                _ESK11("kelas"): _ES11("stale_version")}])
          == canary_aggregate(
              [{"detected": True, "kelas": "stale_version"}]))
    check("build_evaluate outcomes dict non-string = plain",
          build_evaluate({"canary": {"outcomes": [
              {1: "x", "detected": True,
               "kelas": _ES11("off_by_one")}]}})
          == build_evaluate({"canary": {"outcomes": [
              {"detected": True, "kelas": "off_by_one"}]}}))
    check("agg segment dict non-string subclass JSON plain",
          json.loads(json.dumps(canary_aggregate(
              [{1: "x", "detected": True, "kelas": _ESK11(k),
                "epoch": _EI11(1)}
               for k in TEMPLATE_CLASSES] * 5)))
          ["per_kelas"].keys() == set(TEMPLATE_CLASSES))
    # Analog dict non-string in all position other:
    # InputError key string, not crash bool/len/eq.
    check("dict non-string records/items/top/nested rejected",
          raises(lambda: shadow_metrics_from_records(
              [{1: "x", "edge": True}]))
          and raises(lambda: select_shadow(
              [{1: "x", "id": _ES11("a"), "edge": True}], 7))
          and raises(lambda: build_evaluate(
              _ED11({1: "x", "shadow": {"metrics": {"n": 300}}})))
          and raises(lambda: build_evaluate(
              {"canary": _ED11({1: "x", "outcomes": [True]})}))
          and raises(lambda: build_evaluate(
              {"shadow": _ED11({1: "x",
                                "metrics": {"n": 300}})}))
          and raises(lambda: build_plan(
              {"canary_seed": SEED_A, "pool_version": "v",
               "shadow_seed": "s",
               "shadow_items": [{1: "x", "id": "a",
                                 "edge": True}]})))
    # 2. metrics dict subclass berkunci non-string: bool/
    # len-nya not called before _check_keys.
    check("metrics EvilDict non-string InputError key string",
          raises(lambda: build_evaluate(
              {"shadow": {"metrics": _ED11({1: "x",
                                            "n": 300})}}))
          and raises(lambda: build_evaluate(
              {"shadow": {"metrics": {None: "x", "n": 300}}}))
          and build_evaluate({"shadow": {"metrics": _ED11(
              {"n": _EI11(300)})}})["shadow"]["decision"]
          ["status"] == "CONTINUE")
    # 3. hmac_key_unused must bool exactly; True/False
    # plain semantic warning-nya not change.
    check("hmac_key_unused subclass/non-bool InputError",
          all(raises(lambda v=v: build_evaluate(
              {"shadow": {"metrics": {"n": 300}}},
              hmac_key_unused=v))
              for v in (_EI11(1), _EI11(0), _ES11("x"),
                        _EL11([1]), 1, "yes", [1]))
          and any("not used" in w for w in build_evaluate(
              {"shadow": {"metrics": {"n": 300}}},
              hmac_key_unused=True)["warnings"])
          and build_evaluate(
              {"shadow": {"metrics": {"n": 300}}},
              hmac_key_unused=False)["warnings"] == [])
    check("parameter bool analog subclass InputError clean",
          raises(lambda: inclusion_probability(_EI11(1)))
          and raises(lambda: shadow_decision(
              300, canary_segment_n=20,
              canary_labeled=_EI11(1)))
          and raises(lambda: shadow_decision(
              300, canary_segment_n=20,
              canary_epoch_present=_ES11("x")))
          and raises(lambda: canary_aggregate(
              [{1: "x", "detected": _EI11(1),
                "kelas": "off_by_one"}])))
    # 4. Fraction property numerator/denominator explode:
    # z Wilson + _echo equivalent value its plain; Decimal
    # property/method override analog.
    check("wilson z Fraction property explode = plain",
          wilson_ci(8, 10, z=_EFrac12(49, 25))
          == wilson_ci(8, 10, z=1.96)
          and wilson_ci(8, 10, z=_EFrac12(10 ** 5000,
                                          10 ** 5000))
          == wilson_ci(8, 10, z=1)
          and wilson_ci(8, 10, z=_EFrac12(1, 10 ** 5000))
          == (0.8, 0.8)
          and raises(lambda: wilson_ci(8, 10,
                                       z=_EFrac12(-1, 2)))
          and raises(lambda: wilson_ci(8, 10,
                                       z=_EFrac12(0, 1))))
    check("wilson z Decimal property explode = plain",
          wilson_ci(8, 10, z=_EDec12("1.96"))
          == wilson_ci(8, 10, z=1.96)
          and raises(lambda: wilson_ci(8, 10,
                                       z=_EDec12("NaN"))))
    check("_echo Fraction/Decimal property explode = plain",
          _echo(_EFrac12(3, 2)) == "Fraction(3, 2)"
          and _echo([_EFrac12(3, 2)]) == "[Fraction(3, 2)]"
          and _echo({"a": _EFrac12(3, 2)})
          == "{'a': Fraction(3, 2)}"
          and _echo(_EDec12("1.5")) == "Decimal('1.5')")
    check("Fraction/Decimal analog path other InputError",
          raises(lambda: shadow_decision(
              300, fb_upper95=_EFrac12(1, 2)))
          and raises(lambda: shadow_metrics_from_records(
              [{"edge": False, "pi": _EFrac12(1, 2)}]))
          and raises(lambda: canary_aggregate(
              [{1: "x", "detected": True,
                "kelas": _EFrac12(1, 2)}]))
          and raises(lambda: canary_aggregate(
              [{1: "x", "detected": True,
                "kelas": "off_by_one",
                "epoch": _EDec12("1")}])))
    # Nit _echo max/_depth subclass.
    check("_echo max/depth subclass = plain/default safe",
          _echo("abcdefghij", maks=_EI11(5)) == "'a..."
          and len(_echo("abcdefghij", maks=_EI11(5))) == 5
          and _echo("abc", maks=_ES11("5")) == "'abc'"
          and _echo("abc", maks=True) == "'abc'"
          and _echo("abc", maks=-1) == "'abc'"
          and _echo([1], _depth=_EI11(0)) == "[1]")
    # argv in-process subclass not traceback argparse.
    import contextlib as _ctx12
    import io as _io12
    with _ctx12.redirect_stderr(_io12.StringIO()):
        _argv12 = (main(_EL11([])), main(_EI11(1)),
                   main([_EI11(1)]))
    check("main argv subclass exit 2 clean",
          _argv12 == (2, 2, 2))

    # --- Round 13 EGM12: __getattribute__ explode +
    # spoof property __class__. isinstance berkonsultasi
    # to __class__ if type not subclass target, become
    # GAInt crash in check bool and spoof pass then crash
    # TypeError in method class base. Now check type
    # berbasis type() (_is): value GA valid = its plain,
    # spoof rejected InputError/False/exit 2, bool must
    # type exactly bool.
    def _ga13(nama13, basis13):
        return type(nama13, (basis13,), {
            "__getattribute__": _boom11("ga")})

    _GAI13 = _ga13("_GAI13", int)
    _GAF13 = _ga13("_GAF13", float)
    _GAS13 = _ga13("_GAS13", str)
    _GAL13 = _ga13("_GAL13", list)
    _GAD13 = _ga13("_GAD13", dict)
    _GAB13 = _ga13("_GAB13", bytes)
    _GADec13 = _ga13("_GADec13", _Dec11)
    _GAFrac13 = _ga13("_GAFrac13", _Frac11)

    def _spoof13(cls13):
        class _Spoof13:
            @property
            def __class__(self):
                return cls13
        return _Spoof13()

    class _SpoofBoom13:
        @property
        def __class__(self):
            raise RuntimeError("evil-class")

    # Breaker brief: _echo GAInt = "5" (not <_GAI13>),
    # GA all type = repr plain, spoof all type =
    # <_Spoof13> without crash.
    check("_echo GAInt 5 + GA all type = repr plain",
          _echo(_GAI13(5)) == "5"
          and _echo(_GAF13(0.5)) == "0.5"
          and _echo(_GAS13("abc")) == "'abc'"
          and _echo(_GAL13([1, _GAI13(2)])) == "[1, 2]"
          and _echo(_GAD13(a=_GAI13(1))) == "{'a': 1}"
          and _echo(_GAB13(b"ab")) == "b'ab'"
          and _echo(_GADec13("1.5")) == "Decimal('1.5')"
          and _echo(_GAFrac13(3, 2)) == "Fraction(3, 2)"
          and _echo("abcdefghij", maks=_GAI13(5)) == "'a...")
    check("_echo spoof __class__ all type not crash",
          all(_echo(_spoof13(c13)) == "<_Spoof13>"
              for c13 in (int, float, str, list, dict, set,
                          tuple, bytes, bool, _Dec11,
                          _Frac11))
          and _echo(_SpoofBoom13()) == "<_SpoofBoom13>")
    # hmac_key_unused GA/spoof = InputError bool exactly.
    check("hmac_key_unused GA/spoof InputError clean",
          all(raises(lambda v=v: build_evaluate(
              {"shadow": {"metrics": {"n": 300}}},
              hmac_key_unused=v))
              for v in (_GAI13(1), _GAF13(1), _GAS13("x"),
                        _GAL13([1]), _GAD13(a=1),
                        _spoof13(bool), _SpoofBoom13())))
    # shadow_decision GA = decision plain; spoof in
    # all slot analog = InputError.
    check("shadow_decision GA all slot = plain",
          shadow_decision(_GAI13(300),
                          fb_upper95=_GAF13(0.04),
                          fb_eligible_n=_GAI13(100),
                          fb_ess=_GAF13(100),
                          label_class_count=_GAI13(2))
          == shadow_decision(300, fb_upper95=0.04,
                             fb_eligible_n=100, fb_ess=100.0,
                             label_class_count=2)
          and shadow_decision(
              300, canary_segment_n=_GAI13(20),
              canary_recall=_GAF13(0.9))["status"]
          == shadow_decision(300, canary_segment_n=20,
                             canary_recall=0.9)["status"])
    check("shadow_decision spoof all slot InputError",
          all(raises(lambda kw=kw, c=c: shadow_decision(
              300, **{kw: _spoof13(c)}))
              for kw in ("fb_upper95", "fb_eligible_n",
                         "fb_ess", "label_class_count",
                         "canary_segment_n", "canary_recall")
              for c in (int, float, bool, str, dict))
          and raises(lambda: shadow_decision(
              _spoof13(int)))
          and raises(lambda: shadow_decision(
              300, canary_segment_n=20,
              canary_labeled=_GAI13(1)))
          and raises(lambda: shadow_decision(
              300, canary_segment_n=20,
              canary_labeled=_spoof13(bool))))
    # aggregate/build GA = plain (key output plain),
    # spoof list/dict/detected/class = InputError.
    _agg13 = canary_aggregate(_GAL13([_GAD13(
        detected=True, kelas=_GAS13("off_by_one"),
        epoch=_GAI13(1))]))
    check("agg GA list/dict/class/epoch = plain",
          _agg13 == canary_aggregate(
              [{"detected": True, "kelas": "off_by_one",
                "epoch": 1}])
          and all(type(k) is str for k in _agg13["per_kelas"]))
    check("agg spoof list/dict/field InputError clean",
          raises(lambda: canary_aggregate(_spoof13(list)))
          and raises(lambda: canary_aggregate(
              [_spoof13(dict)]))
          and raises(lambda: canary_aggregate([_GAI13(1)]))
          and raises(lambda: canary_aggregate(
              [{"detected": _spoof13(bool),
                "kelas": "off_by_one"}]))
          and raises(lambda: canary_aggregate(
              [{"detected": True, "kelas": _spoof13(str)}]))
          and raises(lambda: canary_aggregate(
              [{"detected": True, "kelas": "off_by_one",
                "epoch": _spoof13(int)}])))
    check("build_plan/build_evaluate GA = plain",
          build_plan(_GAD13(canary_seed=_GAS13(SEED_A),
                            pool_version=_GAS13("pool-v1"),
                            canary_count=_GAI13(4)),
                     key=_GAB13(key))
          == build_plan({"canary_seed": SEED_A,
                         "pool_version": "pool-v1",
                         "canary_count": 4}, key=key)
          and build_evaluate(_GAD13(shadow=_GAD13(
              metrics=_GAD13(n=_GAI13(300),
                             fb_upper95=_GAF13(0.04)))))
          == build_evaluate({"shadow": {"metrics": {
              "n": 300, "fb_upper95": 0.04}}}))
    check("build spoof dict/metrics/outcomes/items clean",
          raises(lambda: build_plan(_spoof13(dict)))
          and raises(lambda: build_evaluate(_spoof13(dict)))
          and raises(lambda: build_evaluate(
              {"shadow": {"metrics": _spoof13(dict)}}))
          and raises(lambda: build_evaluate(
              {"canary": {"outcomes": _spoof13(list)}}))
          and raises(lambda: build_evaluate(
              {"shadow": {"records": _spoof13(list)}}))
          and raises(lambda: build_plan(
              {"canary_seed": SEED_A, "pool_version": "v",
               "shadow_seed": "s",
               "shadow_items": _spoof13(list)})))
    # wilson GA Fraction/Decimal (slot descriptor/C) =
    # plain; spoof Fraction/Decimal/int/float rejected.
    check("wilson GA k/n/z Fraction/Decimal = plain",
          wilson_ci(_GAI13(8), _GAI13(10), z=_GAFrac13(49, 25))
          == wilson_ci(8, 10, z=1.96)
          and wilson_ci(8, 10, z=_GADec13("1.96"))
          == wilson_ci(8, 10, z=1.96)
          and wilson_ci(8, 10, z=_GAF13(1.96))
          == wilson_ci(8, 10, z=1.96))
    check("wilson spoof k/n/z InputError clean",
          all(raises(lambda c=c: wilson_ci(8, 10,
                                           z=_spoof13(c)))
              for c in (int, float, bool, _Dec11, _Frac11))
          and raises(lambda: wilson_ci(_spoof13(int), 10))
          and raises(lambda: wilson_ci(8, _spoof13(int))))
    # Analog path other: rolling/select/records/pairs/
    # rotation/inclusion/generate/pool/verify/main.
    check("rolling/select/records/pairs GA = plain",
          rolling_recall(_GAL13([True, False] * 25),
                         window=_GAI13(50))["n"] == 50
          and select_shadow(_GAL13([_GAD13(
              id=_GAS13("a"), edge=True)]), _GAI13(7))
          == select_shadow([{"id": "a", "edge": True}], 7)
          and shadow_metrics_from_records(
              [{"edge": False, "pi": _GAF13(0.1)}])
          ["n_records"] == 1
          and ipw_estimate([(_GAF13(2), True)])["n"] == 1
          and rotation_decision(_GAI13(30), _GAF13(1))
          == rotation_decision(30, 1.0))
    check("analog spoof path other InputError clean",
          raises(lambda: rolling_recall(_spoof13(list)))
          and raises(lambda: rolling_recall(
              [_spoof13(bool)]))
          and raises(lambda: select_shadow(_spoof13(list), 7))
          and raises(lambda: select_shadow(
              [{"id": _spoof13(str), "edge": True}], 7))
          and raises(lambda: shadow_metrics_from_records(
              [{"edge": _spoof13(bool)}]))
          and raises(lambda: ipw_estimate(
              [(_spoof13(float), True)]))
          and raises(lambda: inclusion_probability(
              _spoof13(bool)))
          and raises(lambda: inclusion_probability(
              _GAI13(1)))
          and raises(lambda: generate_canaries(
              _spoof13(str), 4))
          and raises(lambda: pool_commitment(
              "pool-v1", SEED_A, _spoof13(bytes))))
    check("generate/pool/verify GA = plain, spoof False",
          generate_canaries(_GAS13(SEED_A), _GAI13(4))
          == generate_canaries(SEED_A, 4)
          and pool_commitment(_GAS13("pool-v1"),
                              _GAS13(SEED_A), _GAB13(key))
          == com
          and verify_commitment("pool-v1", SEED_A, key,
                                _GAS13(com))
          and not verify_commitment("pool-v1", SEED_A, key,
                                    _spoof13(str))
          and not verify_commitment("pool-v1", SEED_A, key,
                                    _GAI13(1)))
    with _ctx12.redirect_stderr(_io12.StringIO()):
        _argv13 = (main(_spoof13(list)), main(_GAL13([])),
                   main([_GAI13(1)]), main([_spoof13(str)]))
    check("main argv GA/spoof exit 2 clean",
          _argv13 == (2, 2, 2, 2))
    # Metaclass evil: __getattribute__/__subclasscheck__/
    # __instancecheck__ metaclass explode not called
    # check type(); subclass-nya berperilaku value plain.
    class _MetaGA13(type):
        def __getattribute__(cls, nama):
            raise RuntimeError("evil-meta-ga")

    class _MetaSub13(type):
        def __subclasscheck__(cls, sub):
            raise RuntimeError("evil-meta-sub")

    class _MetaInst13(type):
        def __instancecheck__(cls, inst):
            raise RuntimeError("evil-meta-inst")

    class _MetaInt13(int, metaclass=_MetaGA13):
        pass

    class _MetaStr13(str, metaclass=_MetaSub13):
        pass

    class _MetaList13(list, metaclass=_MetaInst13):
        pass

    class _GAIntMeta13(int, metaclass=_MetaGA13):
        __getattribute__ = _boom11("ga")

    check("metaclass evil subclass = value plain",
          _echo(_MetaInt13(5)) == "5"
          and _echo(_GAIntMeta13(5)) == "5"
          and shadow_decision(_MetaInt13(300))
          == shadow_decision(300)
          and canary_aggregate(_MetaList13(
              [{"detected": True,
                "kelas": _MetaStr13("off_by_one")}]))
          ["segment_n"] == 1)
    # Int original that __class__-nya mengaku str: accepted
    # as int its plain, rejected as str.
    class _IntSpoofStr13(int):
        @property
        def __class__(self):
            return str

    check("int __class__ spoof str: int valid, str rejected",
          _echo(_IntSpoofStr13(5)) == "5"
          and shadow_decision(_IntSpoofStr13(300))
          == shadow_decision(300)
          and raises(lambda: _str_bersih(
              _IntSpoofStr13(5), "x")))

    # --- Round5 minor: echo error giant cut 64 char ---
    def pesan_error(fn):
        try:
            fn()
        except InputError as exc:
            return str(exc)
        return ""
    msg = pesan_error(lambda: build_plan({
        "canary_seed": SEED_A, "pool_version": "v",
        "z" * 5000: 1}))
    check("echo key not known giant cut",
          msg and len(msg) < 160 and "z" * 100 not in msg)
    msg = pesan_error(lambda: select_shadow(
        [{"id": "x" * 256, "edge": True},
         {"id": "x" * 256, "edge": False}], 1))
    check("echo id duplicate giant cut",
          msg and len(msg) < 160 and "x" * 100 not in msg)
    check("_echo cut exact 64 char",
          len(_echo("y" * 5000)) == 64
          and _echo("pendek") == "'pendek'")

    # --- CLI subprocess: JSON, exit 2 input broken ---
    here = Path(__file__).resolve()

    def cli(args, stdin_text, env_key=None):
        env = dict(os.environ)
        env.pop(HMAC_ENV, None)
        if env_key is not None:
            env[HMAC_ENV] = env_key
        return subprocess.run(
            [sys.executable, str(here)] + args, input=stdin_text,
            capture_output=True, text=True, env=env, timeout=60)

    p = cli(["plan", "--input", "-"],
            json.dumps({"canary_seed": SEED_A, "pool_version": "pool-v1"}),
            env_key="kunci-uji-bukan-rahasia-asli-2026")
    check("CLI plan stdin exit 0 + commitment match",
          p.returncode == 0
          and json.loads(p.stdout)["pool_commitment"] == com)
    p = cli(["evaluate", "--input", "-"],
            json.dumps({"shadow": {"metrics": {
                "n": 100, "fb_upper95": 0.09,
                "fb_eligible_n": 100, "fb_ess": 100}}}))
    check("CLI evaluate HALT remain exit 0 (decision, not error)",
          p.returncode == 0
          and json.loads(p.stdout)["shadow"]["decision"]["status"]
          == "HALT")
    for nama, teks in (
            ("JSON broken", "{not json"),
            ("key duplicate on",
             '{"canary_seed": "x", "canary_seed": "y",'
             ' "pool_version": "v"}'),
            ("key duplicate nested",
             '{"shadow": {"metrics": {"n": 100, "n": 200}}}'),
            ("NaN", '{"canary_seed": NaN, "pool_version": "v"}'),
            ("number meluap 1e999",
             '{"shadow": {"metrics": {"n": 300, "exact": 1e999}}}'),
            ("int giant",
             '{"shadow": {"metrics": {"n": ' + "9" * 40 + "}}}"),
            ("surrogate in canary_seed",
             '{"canary_seed": "\\ud800x", "pool_version": "v"}'),
            ("surrogate in field neglected",
             '{"canary": {"outcomes": [{"detected": true,'
             ' "class": "off_by_one", "content": "\\udfff"}]}}'),
            ("metrics list", '{"shadow": {"metrics": []}}'),
            ("metrics string", '{"shadow": {"metrics": "x"}}'),
            ("metrics null", '{"shadow": {"metrics": null}}'),
            ("metrics n bool",
             '{"shadow": {"metrics": {"n": true}}}'),
            ("nesting in",
             '{"shadow": {"metrics": {"n": ' + '{"a":' * 100
             + "1" + "}" * 100 + "}}}"),
            ("seed canary weak int",
             '{"canary_seed": 42, "pool_version": "v"}'),
            ("not object", "[1, 2]"),
            ("key not known",
             '{"canary_seed": "x", "pool_version": "v",'
             ' "ngawur": 1}'),
            ("type wrong (canary_seed bool)",
             '{"canary_seed": true, "pool_version": "v"}')):
        cmd = "evaluate" if ("shadow" in teks
                             or "canary\":" in teks) else "plan"
        p = cli([cmd, "--input", "-"], teks)
        check(f"CLI {nama} -> exit 2 without traceback",
              p.returncode == 2 and "Traceback" not in p.stderr)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "plan.json"
        f.write_text(json.dumps({"canary_seed": SEED_B,
                                 "pool_version": "v9",
                                 "canary_count": 8}), encoding="utf-8")
        p = cli(["plan", "--input", str(f)], "")
        check("CLI plan from file exit 0, 8 canary 2/class",
              p.returncode == 0
              and json.loads(p.stdout)["canary_per_kelas"]
              == {k: 2 for k in TEMPLATE_CLASSES})
        p = cli(["plan", "--input", str(Path(d) / "tidak-ada.json")], "")
        check("CLI file missing -> exit 2", p.returncode == 2)
    p = cli([], "")
    check("CLI without subperintah -> exit 2", p.returncode == 2)

    p = cli(["plan", "--input", "-"],
            json.dumps({"canary_seed": SEED_A,
                        "pool_version": "pool-v1"}),
            env_key="\udcff\udcfe-bukan-utf8")
    check("CLI env HMAC non-UTF8 -> exit 2 without traceback",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["plan", "--input", "-"],
            json.dumps({"canary_seed": SEED_A,
                        "pool_version": "pool-v1"}),
            env_key="pendek")
    check("CLI env HMAC too short -> exit 2",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["evaluate", "--input", "-"],
            json.dumps({"shadow": {"metrics": {"n": 100}}}),
            env_key="pendek")
    check("CLI env HMAC broken but not used: exit 0 + warning",
          p.returncode == 0
          and any("not used" in w
                  for w in json.loads(p.stdout)["warnings"]))
    p = cli(["evaluate", "--input", "-"],
            json.dumps({"canary": {
                "pool_version": "pool-v1", "canary_seed": SEED_A,
                "outcomes": [True]}}),
            env_key="pendek")
    check("CLI env HMAC broken and used: exit 2",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["evaluate", "--input", "-"],
            '{"shadow": {"metrics": {"n": ' + '{"a":' * 10000
            + "1" + "}" * 10000 + "}}}")
    check("CLI nesting extreme -> exit 2 without traceback",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["plan", "--input", "-"],
            json.dumps({"canary_seed": SEED_A,
                        "shadow_seed": SEED_A,
                        "pool_version": "pool-v1",
                        "shadow_items": [{"id": "a",
                                          "edge": True}]}))
    check("CLI seed same canary+shadow -> exit 2",
          p.returncode == 2 and "Traceback" not in p.stderr)

    p = cli(["plan", "--input", "-"],
            json.dumps({"canary_seed": SEED_A,
                        "pool_version": "pool-v1"}),
            env_key="")
    check("CLI env HMAC empty and used -> exit 2",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["evaluate", "--input", "-"],
            json.dumps({"shadow": {"metrics": {"n": 100}}}),
            env_key="")
    check("CLI env HMAC empty not used: exit 0 + warning",
          p.returncode == 0
          and any("not used" in w
                  for w in json.loads(p.stdout)["warnings"]))
    p = cli(["plan", "--input", "-"],
            json.dumps({"canary_seed": SEED_A,
                        "pool_version": "pool-v1"}),
            env_key="kunci-uji-bukan-rahasia-asli-2026" * 5)
    check("CLI env HMAC >128 byte -> exit 2 (cap key)",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["evaluate", "--input", "-"],
            '{"canary": {"outcomes": ['
            + "true," * MAX_JSON_LIST + "true]}}")
    check("CLI JSON list width >cap -> exit 2 without traceback",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["evaluate", "--input", "-"],
            '{"shadow": {"metrics": {"n": 300, "exact": 1'
            + "0" * 5000 + "e999}}}")
    check("CLI echo number meluap giant cut exit 2",
          p.returncode == 2 and len(p.stderr) < 200
          and "0" * 100 not in p.stderr)

    p = cli(["evaluate", "--input", "-"],
            json.dumps({"shadow": {"metrics": {"n": 10 ** 18}}}))
    check("CLI n=10**18 exit 0 CAP_EXCEEDED (control round 10)",
          p.returncode == 0
          and json.loads(p.stdout)["shadow"]["decision"]["status"]
          == "CAP_EXCEEDED")
    p = cli(["evaluate", "--input", "-"],
            json.dumps({"shadow": {"metrics": {
                "n": 10 ** 18 + 1}}}))
    check("CLI n=10**18+1 exit 2 clean (cap int in-process)",
          p.returncode == 2 and "Traceback" not in p.stderr)

    print(f"self-test: OK (canary_shadow: {len(checks)} inspection — "
          "canary deterministic, rotation, Wilson/recall, commitment "
          "without leak, sampling/IPW all metric, stopping + "
          "denominator graduation, seed separate/entropi, "
          "rolling epoch/class, CLI JSON/env exit 2)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
