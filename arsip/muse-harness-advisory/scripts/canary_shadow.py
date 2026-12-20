#!/usr/bin/env python3
"""Canary parametrik + desain shadow terdaftar (batch67).

Dua bagian, keduanya murni komputasi lokal (stdlib saja, Python 3.10+);
modul ini TIDAK menyisipkan canary ke antrean nyata, TIDAK memanggil
judge, dan TIDAK menyimpan state:

(a) Canary parametrik deterministik dari template cacat teks
    (off-by-one, inverted guard, missing auth/null check, stale
    version) dengan canary_seed RAHASIA berentropi tinggi: hex
    >= 32 char (>= 128 bit, mis. secrets.token_hex(32)); seed
    int/string pendek/berpola ditolak karena bisa di-brute-force
    dari seleksi shadow yang teramati. canary_seed dan
    shadow_seed WAJIB terpisah dan berbeda (plan menolak yang
    sama); hash kedua aliran juga terpisah domain. Rotasi seed
    sesudah K=25 injeksi atau 14 hari (fungsi keputusan murni).
    Laporan agregat hanya memuat hitungan/recall rolling (segmen
    epoch rotasi terakhir saja, berlabel kelas) + Wilson CI +
    HMAC commitment versi pool — isi canary, lokus, id canary,
    seed, dan kunci HMAC TIDAK pernah dikeluarkan di laporan
    agregat maupun output CLI. Kunci HMAC dibaca dari env
    CANARY_SHADOW_HMAC_KEY (tidak pernah dari JSON input, tidak
    pernah dicetak; non-UTF8/pendek/degenerat = exit 2 bila
    dipakai, warning bila ada tetapi tidak dipakai); tanpa
    kunci, commitment = null dan statusnya dinyatakan eksplisit,
    bukan dikarang.

(b) Desain shadow terdaftar: sampling acak 10% + oversample kasus
    edge (pi=0.50) dengan bobot inverse-probability (1/pi).
    Estimator IPW (Hajek) untuk false-blocker, missed-critical,
    exact, macro-F1 titik, Brier, dan ECE — semua berbobot 1/pi,
    tidak ada metrik tak-berbobot dari sampel oversample.
    Stopping sequential hanya di checkpoint tiap 100, cap 600:
    HALT bila upper95 false-blocker > 5% atau missed-critical
    (estimasi titik) > 10% DAN ESS eligible metrik itu >= 30
    — ESS hilang tidak menghindar bila denominatornya sendiri
    membuktikan ESS >= 30 (ESS minimum campuran bobot {2, 10}
    pada denominator 54 tepat 30, denominator 53 hanya 29,446),
    atau granularitas estimasi/opsi gabungan satu populasi
    membuktikannya pada denominator lebih kecil; halt tanpa
    denominator bukti tidak ada. GRADUATE hanya di
    checkpoint N>=300 bila bukti HALT hadir dengan ESS minimum
    (fb/missed >= 100, label/prob >= 300 — ESS, bukan n mentah),
    support anti-degenerat (>= 2 kelas label sejati, support
    kelas terkecil >= 30, support outcome prob terkecil >= 30,
    >= 2 nilai prob berbeda), lower95 macro-F1 >= 0.88,
    exact >= 0.85, ECE <= 0.05, Brier <= 0.10 (dan tidak HALT).
    Record tidak boleh eligible false-blocker DAN missed-critical
    sekaligus (bersih vs kritis saling eksklusif). Bila outcome
    canary diberikan, graduate juga mensyaratkan segmen epoch
    terakhir n >= 20 dan recall >= 0.80 — recall canary 0 tidak
    pernah graduate. N besar dengan denominator mungil (mis. 299
    record kosong + 1 berlabel) tidak pernah graduate. Gerbang
    canary (bila outcome diberikan) wajib berlabel kelas+epoch:
    segmen epoch terakhir 20..K=25 outcome, recall SEGMEN (bukan
    rolling window 50) >= 0.80, keempat kelas template hadir
    dengan support >= 5 dan recall per kelas >= 0.80 — outcome
    bool tanpa kelas, satu kelas saja, segmen 100 dengan rolling
    recall 1 tetapi recall segmen 0,5, dan segmen > K semuanya
    memblokir graduate. Metrik
    eksplisit yang bertentangan dengan hasil hitung record
    ditolak; yang cocok dalam toleransi pun TIDAK dipakai —
    keputusan selalu memakai nilai computed dari records.
    lower95 macro-F1 TIDAK dikarang di sini — harus diberikan
    dari luar (mis. bootstrap terdaftar) BESERTA titik macro-F1
    (lower95 tanpa titik tidak bisa graduate). Metrics-only
    dicek silang: fb_eligible + missed_eligible <= N (disjoint),
    ESS tiap metrik harus layak untuk bobot desain {2, 10} pada
    denominatornya (ESS presisi, bukan dibulatkan) DAN layak
    bersama (satu populasi bobot yang sama: label ESS = N
    seragam tidak bisa berdampingan dengan fb campuran),
    granularitas estimasi mengikuti denominatornya (seragam:
    kelipatan 1/denominator) atas kandidat b yang tersaring
    kompatibel gabungan saja, exact = 1 iff macro-F1 = 1
    dengan batas defisit 1-macro >= 2(1-exact)/kelas (exact
    0,85 + macro 0,92 dua kelas mustahil), ECE <= sqrt(Brier),
    Brier tepat 0 berarti prob = outcome di tiap record jadi
    nilai prob berbeda <= 2 (dan tepat 2 bila kedua outcome
    hadir, tepat 1 bila satu outcome absen), dan upper95 fb
    tidak di bawah lantai Wilson-nya — tanpa fb_estimate
    lantainya lantai estimasi 0 (z^2/(ESS+z^2)), tanpa fb_ess
    ESS-nya dikap denominator/n dikurangi batas bawah missed
    disjoint. Denominator hilang tidak menghindar:
    batasnya diturunkan dari ESS+n (ceil(ESS) <= den <=
    min(n, floor(9*ESS/5))) dan opsi (den, b) tersaring
    ESS+support+granularitas harus kompatibel satu populasi
    yang sama; denominator persis dari support (distinct/
    kelas/min support label 0 berarti denominator 0) di
    bawah batas bawah support/metrik ditolak walau
    denominator+ESS+estimasi subset sama-sama hilang
    (brier/ece + distinct 0, macro/lower95 + kelas/min
    support 0 bukan CONTINUE). Bukti canary API dicek silang juga: recall
    segmen 1 dengan recall kelas minimum < 1 (4 kelas)
    mustahil, dan jumlah terdeteksi segmen terkurung batas
    diskret dua sisi dari min support+min recall (segmen 5,
    min support 1, min recall 0,5 memaksa recall segmen
    >= 0,8). Echo nilai input di pesan error dipotong 64
    char; int in-process dibatasi 10**18 (pola yang sama
    dengan angka/seed/epoch/k-n Wilson — n, denominator,
    support, injeksi rotasi di atas itu InputError bersih,
    bukan crash batas digit int->str/Overflow float;
    n = 10**18 tetap CAP_EXCEEDED). Subclass in-process
    (int/float/str/list/dict/set/tuple/bytes/Decimal/
    Fraction) yang dunder-nya meledak (repr/str/format/
    float/eq/hash/iter/getitem/items) dinormalisasi ke
    tipe polos di titik validasi (ronde 11 EGM10) — nilai
    subclass yang sah berperilaku persis nilai polosnya,
    bukan crash menembus _echo/format; _echo sendiri
    tidak pernah memanggil dunder nilai yang di-echo.
    Ronde 12 EGM11 menutup bypass-nya: dict berkunci
    non-string tidak lagi lolos normalisasi apa adanya
    (nilai berkunci string tetap dinormalisasi polos,
    kunci non-string menjadi sentinel internal yang
    ditolak _check_keys / diabaikan sebagai field ekstra
    canary), parameter bool (hmac_key_unused) wajib bool
    persis, dan Fraction subclass yang property
    numerator/denominator-nya meledak dibaca lewat
    fget kelas dasar (z Wilson + _echo setara polosnya).
    Ronde 13 EGM12: isinstance di titik validasi sendiri
    diganti cek type() (_is): subclass __getattribute__
    meledak tidak lagi crash di cek tipe yang tidak cocok,
    objek spoof property __class__ ditolak bersih (bukan
    lolos lalu TypeError di metode kelas dasar), bool
    wajib type persis bool, dan Fraction GA dibaca lewat
    slot descriptor kelas dasar.

Kejujuran batas (detail di references/canary-shadow.md): ambang di
sini heuristik internal batch7, bukan standar paper dan belum
terkalibrasi empiris; syarat proses dual-human alpha >= 0.75 belum
jalan dan tidak ditegakkan modul ini; canary AST-mutated penuh
belum ada — ini template teks parametrik.

Penggunaan:
  python3 canary_shadow.py plan     --input plan.json   (atau - = stdin)
  python3 canary_shadow.py evaluate --input eval.json   (atau - = stdin)
  python3 canary_shadow.py --self-test

Input rusak (JSON tidak valid, kunci duplikat di level mana pun,
NaN/Infinity/angka meluap, surrogate Unicode, nesting terlalu
dalam, env HMAC non-UTF8, tipe salah termasuk metrics bukan
objek, kunci tak dikenal, nilai di luar rentang, seed canary
berentropi rendah, metrik kontradiktif) = exit 2 dengan pesan
bersih, tanpa traceback. Keputusan HALT / tidak graduate BUKAN
error: exit tetap 0, keputusan ada di JSON.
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

# --- Konstanta desain terdaftar -------------------------------------------
TEMPLATE_SET_VERSION = "canary-templates/2"
SCHEMA = "canary-shadow/10"
ROTATION_K_INJECTIONS = 25
ROTATION_MAX_DAYS = 14.0
DEFAULT_ROLLING_WINDOW = 50
PI_RANDOM = 0.10          # sampling acak dasar 10%
PI_EDGE = 0.50            # oversample edge: 5x laju dasar
CHECKPOINT_EVERY = 100
SHADOW_CAP = 600
GRADUATION_MIN_N = 300
HALT_FB_UPPER95 = 0.05    # HALT bila upper95 false-blocker > nilai ini
HALT_MISSED_CRITICAL = 0.10  # HALT bila missed-critical (titik) > nilai ini
GRAD_MACRO_F1_LOWER95 = 0.88
GRAD_EXACT = 0.85
GRAD_ECE = 0.05
GRAD_BRIER = 0.10
# ESS minimum graduation (heuristik internal yang sama): bukti
# HALT dan metrik label/prob harus berdiri di atas ESS cukup,
# bukan n mentah (bobot campur 2/10 membuat ESS << n) dan bukan
# hanya N total checkpoint.
GRAD_MIN_FB_ESS = 100.0
GRAD_MIN_MISSED_ESS = 100.0
GRAD_MIN_LABEL_ESS = 300.0
GRAD_MIN_PROB_ESS = 300.0
# Nama lama dipertahankan sebagai alias ambang ESS.
GRAD_MIN_FB_ELIGIBLE = GRAD_MIN_FB_ESS
GRAD_MIN_MISSED_ELIGIBLE = GRAD_MIN_MISSED_ESS
GRAD_MIN_LABEL_N = GRAD_MIN_LABEL_ESS
GRAD_MIN_PROB_N = GRAD_MIN_PROB_ESS
# Anti-degenerat: satu kelas label / prob konstan satu outcome
# memberi macro-F1/ECE sempurna tanpa diskriminasi apa pun.
GRAD_MIN_LABEL_CLASSES = 2
GRAD_MIN_CLASS_SUPPORT = 30
GRAD_MIN_PROB_OUTCOME_SUPPORT = 30
GRAD_MIN_PROB_DISTINCT = 2
# Canary gate bila outcomes diberikan bersama shadow: wajib
# berlabel kelas+epoch, segmen epoch terakhir 20..K (segmen > K
# = rotasi jatuh tempo, memblokir graduate), recall segmen
# (bukan rolling) dan recall+support TIAP kelas template.
CANARY_GRAD_MIN_SEGMENT_N = 20
CANARY_GRAD_MAX_SEGMENT_N = ROTATION_K_INJECTIONS
CANARY_GRAD_MIN_RECALL = 0.80
CANARY_GRAD_MIN_CLASS_SUPPORT = 5
CANARY_GRAD_MIN_CLASS_RECALL = 0.80
# HALT butuh denominator bukti: ESS eligible minimum per metrik.
HALT_MIN_ESS = 30.0
# Seed canary: hex >= 32 char = >= 128 bit. Format saja tidak
# membuktikan entropi sumbernya; pola degenerat yang jelas
# (periodik/karakter nyaris tunggal) tetap ditolak.
MIN_CANARY_SEED_HEX = 32
MAX_CANARY_SEED_HEX = 128
MIN_HMAC_KEY_BYTES = 32
# Cap atas kunci: pemindaian degenerat (nyaris-)periodik di
# _check_hmac_key kuadratik terhadap panjang kunci; tanpa cap,
# kunci env/in-process raksasa adalah DoS kuadratik. 128 byte
# jauh di atas kebutuhan HMAC-SHA256 (32 byte acak cukup).
MAX_HMAC_KEY_BYTES = 128
METRIC_MATCH_TOL = 1e-6   # override vs computed: harus cocok
Z95 = 1.959963984540054
HMAC_ENV = "CANARY_SHADOW_HMAC_KEY"
MAX_INPUT_BYTES = 10_000_000
MAX_CANARY_COUNT = 10_000
MAX_RECORDS = 100_000
MAX_JSON_DEPTH = 64
MAX_JSON_INT_DIGITS = 19
# Cap lebar JSON: list/dict selebar jutaan elemen (input 10 MB
# bisa memuat ~5 juta 0) mengamplifikasi pemindaian/stack.
# List sah terbesar adalah outcomes/records/shadow_items
# (MAX_RECORDS); dict sah terbesar metrics (~21 kunci).
MAX_JSON_LIST = MAX_RECORDS
MAX_JSON_DICT_KEYS = 1024
MAX_JSON_NODES = 2_000_000
# Cap int in-process (ronde 10 EGM9): pola yang sudah dipakai
# _is_num/seed/epoch/k-n wilson_ci. Tanpa cap, n/denominator/
# support/injeksi 10**10000 crash ValueError batas digit
# int->str saat diformat ke reasons/echo (dan OverflowError
# float di helper ESS/Wilson) — CLI terlindungi cap digit
# JSON, jalur in-process tidak. Di atas cap = InputError
# bersih; n tepat cap tetap CAP_EXCEEDED seperti sebelumnya.
MAX_INPROCESS_INT = 10 ** 18

TEMPLATE_CLASSES = ("off_by_one", "inverted_guard",
                    "missing_auth_null", "stale_version")


class InputError(ValueError):
    """Input rusak -> exit 2 (bukan traceback)."""


# Sentinel internal _normalize_data (ronde 12): penanda
# "dict ini punya kunci non-string" di dict polos hasil
# normalisasi, menggantikan kunci non-string aslinya
# (yang hash/eq-nya bisa meledak bila dimasukkan ulang
# ke dict baru). _check_keys menolaknya sebagai kunci
# non-string; canary_aggregate mengabaikannya sebagai
# field ekstra. Tidak pernah muncul di output.
_KUNCI_NONSTRING = object()


# --- Validasi tipe ---------------------------------------------------------
# Ronde 11 EGM10: subclass in-process jahat. isinstance lolos
# untuk subclass int/float/str/list/dict/set/tuple/bytes/
# Decimal/Fraction, tetapi dunder-nya (repr/str/format/float/
# eq/hash/lt/bool/len/iter/getitem/items/strip/...) bisa
# meledak di _echo dan titik format/validasi lain — crash
# selain InputError/CAP/keputusan sah. Perbaikan: nilai yang
# diterima dinormalisasi ke tipe POLOS di titik validasi
# lewat metode kelas dasar (int.__add__, float.__mul__,
# str.__add__, dict.items, list.__getitem__ slice, ...),
# yang tidak memanggil override subclass, lalu semua
# operasi/format/output memakai nilai polos itu. Nilai
# subclass yang sah = nilai polosnya persis; nilai normal
# tidak berubah. _echo tidak pernah memanggil dunder nilai
# yang di-echo dan dibungkus try/except -> <NamaTipe>.
# Ronde 13 EGM12: isinstance sendiri tidak aman di titik
# validasi. isinstance(v, cls) berkonsultasi ke __class__
# v bila type(v) bukan subclass cls, jadi subclass yang
# __getattribute__-nya meledak crash RuntimeError di cek
# tipe yang TIDAK cocok (mis. GAInt di cek bool), dan
# objek yang property __class__-nya mengembalikan cls
# (spoof list/dict/int/float/Decimal/...) lolos isinstance
# lalu crash TypeError di metode kelas dasar. Semua cek
# tipe validasi memakai _is di bawah: type() tidak
# memanggil __getattribute__/__class__ property, spoof
# tertutup (type aslinya bukan subclass cls), dan bool
# wajib type persis bool. Metaclass jahat pada subclass
# (__getattribute__/__subclasscheck__/__instancecheck__
# metaclass meledak) juga tidak dipanggil issubclass(
# type(v), cls) untuk cls builtin/Decimal/Fraction di
# modul ini; try/except jaga-jaga -> False (ditolak
# bersih), bukan crash.
def _is(v, cls):
    """Pengganti isinstance di titik validasi: True hanya
    bila type ASLI v subclass cls (bool: type persis
    bool). cls tipe tunggal atau tuple tipe internal."""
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


# Slot descriptor Fraction (ronde 13): fget kelas dasar
# (ronde 12) masih membaca self._numerator lewat
# __getattribute__ instance, jadi Fraction subclass yang
# __getattribute__-nya meledak crash di fget. Descriptor
# slot kelas dasar membaca storage langsung tanpa
# __getattribute__/property override apa pun. Bila slot
# tidak ada (implementasi Fraction lain), jatuh ke fget.
_FRAC_SLOT_NUM = Fraction.__dict__.get("_numerator")
_FRAC_SLOT_DEN = Fraction.__dict__.get("_denominator")


def _frac_num_den(v):
    """Fraction (mungkin subclass GA/property jahat) ->
    (num, den) int polos, atau (None, None) bila storage
    bukan int (mutasi subclass / virtual subclass)."""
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
    """Angka diterima -> int/float polos, atau None. Int
    dibatasi cap in-process (float()/isfinite int raksasa
    meluap), float wajib hingga, bool bukan angka."""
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
    """Int dalam [lo, hi] -> int polos, atau None. Batas
    subclass dinormalisasi polos dulu (eq/lt batas jahat
    tidak dipanggil); batas bukan int = None."""
    if not _is_int(v) or not _is_int(lo) or not _is_int(hi):
        return None
    try:
        p, lo, hi = _plain_int(v), _plain_int(lo), _plain_int(hi)
    except Exception:
        return None
    return p if lo <= p <= hi else None


def _ada_surrogate(s):
    # s string (mungkin subclass): iterasi salinan polos.
    try:
        p = _plain_str(s)
    except Exception:
        return True
    return any(0xD800 <= ord(c) <= 0xDFFF for c in p)


def _echo(v, maks=64, _depth=0):
    """Echo nilai input di pesan error, dipotong maks char:
    kunci/id/angka raksasa dari input tidak boleh membanjiri
    stderr/log (echo error raksasa = amplifikasi output),
    tidak boleh crash sendiri (ronde 10 EGM9: repr int
    raksasa ValueError batas digit, repr kontainer memuat
    int raksasa ikut crash, repr string/list raksasa
    diamplifikasi penuh sebelum dipotong), dan tidak boleh
    memanggil dunder subclass jahat (ronde 11 EGM10:
    repr/str/format/getitem/iter/items/abs yang meledak).
    Semua akses lewat metode kelas dasar atas nilai polos/
    potongan awal; int di atas cap diringkas jumlah bit-nya
    (tanpa konversi desimal), string/bytes/kontainer hanya
    di-repr potongan/item awal (repr raksasa tidak
    dimaterialisasi penuh), kedalaman dibatasi (kontainer
    bersarang/self-referential aman), Decimal/Fraction
    raksasa diringkas, tipe lain diganti <NamaTipe> tanpa
    repr-nya. Tuple 1 elemen "(1,)", set kosong "set()",
    frozenset "frozenset({...})" seperti repr Python.
    Kegagalan apa pun -> <NamaTipe>. Nilai normal tidak
    berubah. maks/_depth subclass dinormalisasi polos
    (ronde 12: maks EvilInt dulu crash di perbandingan
    panjang); maks bukan int >= 0 (bool termasuk) jatuh
    ke default 64 dan _depth bukan int >= 0 ke 0, supaya
    _echo sendiri tidak pernah crash/menolak."""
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
    # type.__getattribute__ melewati __getattribute__
    # metaclass jahat (ronde 13); nama yang bukan str
    # polos (property __name__ metaclass) ditolak.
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
            f"<int raksasa {p.bit_length()} bit>"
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
        # Metode kelas dasar C: property/method override
        # subclass (as_tuple/is_finite/repr/str) tidak
        # dipanggil; Decimal(v) menyalin storage C-nya.
        t = Decimal.as_tuple(v)
        if len(t.digits) <= 20 and (
                not Decimal.is_finite(v)
                or (_is(t.exponent, int)
                    and abs(t.exponent) <= 999999)):
            return repr(Decimal(v))
        return f"<Decimal {len(t.digits)} digit>"
    if _is(v, Fraction):
        # Slot descriptor kelas dasar (ronde 13, di atas
        # fget ronde 12): property numerator/denominator
        # maupun __getattribute__ subclass yang meledak
        # tidak dipanggil, dan repr dibangun dari Fraction
        # POLOS num/den — setara repr polosnya.
        num, den = _frac_num_den(v)
        if num is None or den == 0:
            return f"<{_type_name(v)}>"
        if num.bit_length() <= 64 and den.bit_length() <= 64:
            return repr(Fraction(num, den))
        return (f"<Fraction {num.bit_length()}/"
                f"{den.bit_length()} bit>")
    return f"<{_type_name(v)}>"


def _check_keys(obj, allowed, konteks):
    """Objek berkunci string bersih -> dict POLOS berkunci
    string polos (nilai apa adanya). Kunci subclass yang
    hash/eq-nya jahat bisa menyembunyikan kunci polos yang
    sama dua kali; keruntuhan kunci polos = duplikat."""
    if not _is(obj, dict):
        raise InputError(f"{konteks}: harus objek JSON")
    try:
        items = list(dict.items(obj))
    except Exception:
        raise InputError(f"{konteks}: harus objek JSON")
    plain = {}
    for k, val in items:
        if not _is(k, str):
            raise InputError(
                f"{konteks}: kunci harus string bersih")
        try:
            pk = _plain_str(k)
        except Exception:
            raise InputError(
                f"{konteks}: kunci harus string bersih")
        if _ada_surrogate(pk):
            raise InputError(
                f"{konteks}: kunci harus string bersih")
        if pk in plain:
            raise InputError(
                f"{konteks}: kunci duplikat {_echo(pk)}")
        plain[pk] = val
    extra = sorted(set(plain) - set(allowed))
    if extra:
        raise InputError(
            f"{konteks}: kunci tak dikenal {_echo(extra)}")
    return plain


def _str_bersih(v, konteks, maks=256):
    """String bersih -> string POLOS (subclass dinormalisasi
    sebelum strip/len/iterasi apa pun)."""
    maks = _int_in(maks, 0, MAX_INPROCESS_INT)
    if maks is None:
        raise InputError(
            f"{konteks}: harus string tak kosong")
    if not _is(v, str):
        raise InputError(
            f"{konteks}: harus string tak kosong <= {maks} char")
    try:
        p = _plain_str(v)
    except Exception:
        raise InputError(
            f"{konteks}: harus string tak kosong <= {maks} char")
    if not p.strip() or len(p) > maks:
        raise InputError(
            f"{konteks}: harus string tak kosong <= {maks} char")
    if _ada_surrogate(p):
        raise InputError(f"{konteks}: mengandung surrogate Unicode")
    if any(ord(c) < 32 or ord(c) == 127 for c in p):
        raise InputError(f"{konteks}: mengandung karakter kontrol")
    return p


def _prob(v, konteks):
    p = _num_plain(v)
    if p is None or not 0.0 <= float(p) <= 1.0:
        raise InputError(f"{konteks}: harus angka dalam [0, 1]")
    return float(p)


def _plain_list(v, pesan, maks=MAX_RECORDS):
    """List (mungkin subclass) -> list polos dangkal."""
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
    """(list|tuple) n_item elemen -> list polos elemennya."""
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
            f"{konteks}: weight harus angka dalam (0, 1e6]")
    return float(p)


def _outcome01(y, konteks):
    if _is(y, bool):
        return 1.0 if y else 0.0
    p = _int_in(y, 0, 1)
    if p is not None:
        return float(p)
    raise InputError(f"{konteks}: harus bool/0/1")


def _normalize_data(v):
    """Salinan dalam struktur in-process (build_plan/
    build_evaluate/outcomes/records/items): dict/list
    dibangun ulang polos, kunci string + nilai
    int/float/str/bytes subclass dinormalisasi polos
    (bytearray -> bytes), bool/None apa adanya. Tipe lain
    (tuple/set/Decimal/Fraction/objek) dibiarkan apa adanya
    untuk divalidasi/ditolak titik pemakaiannya — tidak
    mengubah semantik penerimaan. Dict berkunci non-string
    TIDAK dibiarkan apa adanya (ronde 12: bypass itu
    membuat nilai berkunci string di dalamnya — mis.
    kelas canary EvilStr — lolos tanpa normalisasi lalu
    crash eq/hash atau keluar sebagai kunci output
    non-polos, dan dict subclass-nya sendiri crash
    bool/len di pemakai): dict dibangun ulang polos,
    nilai berkunci string dinormalisasi seperti biasa,
    kunci non-string diganti sentinel _KUNCI_NONSTRING
    (memasukkan kunci jahat aslinya ke dict baru bisa
    meledak di hash/eq; nilai di bawah kunci non-string
    tidak disentuh — _check_keys menolak sentinelnya
    sebagai kunci non-string, canary_aggregate
    mengabaikannya sebagai field ekstra). Kedalaman
    > 64 / node > 2.000.000 (cap JSON
    yang sama; struktur self-referential/DAG meledak
    berhenti di cap) = InputError, bukan RecursionError/
    amplifikasi. Kunci string subclass yang runtuh ke
    kunci polos yang sama = duplikat InputError."""
    budget = [MAX_JSON_NODES]

    def rec(x, depth):
        budget[0] -= 1
        if budget[0] < 0:
            raise InputError(
                "struktur in-process terlalu besar "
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
                    "struktur in-process terlalu dalam "
                    f"(> {MAX_JSON_DEPTH} level)")
            try:
                items = list.__getitem__(x, slice(None))
            except Exception:
                return x
            return [rec(item, depth + 1) for item in items]
        if _is(x, dict):
            if depth > MAX_JSON_DEPTH:
                raise InputError(
                    "struktur in-process terlalu dalam "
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
                        f"kunci duplikat {_echo(pk)}")
                out[pk] = rec(val, depth + 1)
            return out
        return x

    return rec(v, 0)


def _seed_canon(seed):
    """Seed shadow (bukan rahasia): int (bukan bool) atau string
    tak kosong bersih. -> str kanonis. JANGAN pakai untuk canary:
    entropinya tidak dijamin (lihat _canary_seed_canon)."""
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
        "shadow_seed: harus int atau string bersih tak kosong "
        "<= 256 char")


def _canary_seed_canon(seed):
    """Seed canary rahasia berentropi tinggi -> hex kanonis kecil.

    Sah hanya: string hex genap 32..128 char (>= 128 bit) atau
    bytes 16..64 (in-process). Int, string pendek, non-hex, dan
    pola degenerat jelas (periodik periode <= 16, < 6 karakter
    hex berbeda) ditolak: seed seperti itu bisa di-brute-force
    dari seleksi shadow/komitmen yang teramati, lalu isi canary
    berikutnya diramalkan persis (kebocoran fungsional). Format
    tidak membuktikan sumber entropi — hasilkan dengan
    secrets.token_hex(32) dan simpan sebagai rahasia."""
    if _is(seed, (bytes, bytearray)):
        try:
            raw = _plain_bytes(seed)
        except Exception:
            raw = b""
        if not 16 <= len(raw) <= 64:
            raise InputError(
                "canary_seed: bytes harus 16..64 byte (>= 128 bit)")
        seed = raw.hex()
    if not _is(seed, str):
        raise InputError(
            "canary_seed: harus string hex >= 32 char "
            "(>= 128 bit, mis. secrets.token_hex(32)); int dan "
            "string pendek ditolak")
    try:
        seed = _plain_str(seed)
    except Exception:
        raise InputError(
            "canary_seed: harus string hex >= 32 char "
            "(>= 128 bit, mis. secrets.token_hex(32)); int dan "
            "string pendek ditolak")
    s = seed.strip().lower()
    if not MIN_CANARY_SEED_HEX <= len(s) <= MAX_CANARY_SEED_HEX \
            or len(s) % 2 or any(c not in "0123456789abcdef"
                                 for c in s):
        raise InputError(
            "canary_seed: harus hex genap "
            f"{MIN_CANARY_SEED_HEX}..{MAX_CANARY_SEED_HEX} char "
            "(>= 128 bit)")
    if len(set(s)) < 6:
        raise InputError(
            "canary_seed: pola degenerat (karakter hex berbeda "
            "< 6); pakai secrets.token_hex(32)")
    # Periodik persis periode berapa pun <= len/2 (bukan hanya
    # <= 16: pola 17 char diulang dua kali juga degenerat), dan
    # nyaris-periodik (>= 90% posisi cocok pola periode <= 32,
    # mis. satu-dua karakter diubah dari pengulangan).
    for periode in range(1, len(s) // 2 + 1):
        cocok = sum(1 for i in range(len(s))
                    if s[i] == s[i % periode])
        if cocok == len(s) or (periode <= 32
                               and cocok >= 0.9 * len(s)):
            raise InputError(
                "canary_seed: pola (nyaris-)periodik degenerat; "
                "pakai secrets.token_hex(32)")
    # Barisan aritmetik hex (selisih konstan mod 16, mis.
    # 0123456789abcdef... yang digeser tiap putaran).
    vals = [int(c, 16) for c in s]
    diffs = [(vals[i + 1] - vals[i]) % 16
             for i in range(len(vals) - 1)]
    if diffs and max(diffs.count(d) for d in set(diffs)) \
            >= 0.9 * len(diffs):
        raise InputError(
            "canary_seed: pola barisan hex degenerat; "
            "pakai secrets.token_hex(32)")
    return s


def _check_seed_separation(canary_c, shadow_c):
    """shadow_seed tidak boleh turunan trivial canary_seed.

    Menolak: sama (case-insensitive), memuat canary_seed utuh
    atau terbalik (dengan pemisah apa pun dibuang), termuat di
    canary_seed, atau berbagi substring >= 16 char dengan
    canary_seed/terbaliknya (mis. shadow = canary + "-shadow",
    32 char pertama canary, canary dibalik). Seleksi shadow
    teramati; turunan trivial membuka seed canary. Ini hanya
    menangkap turunan tekstual trivial — seed hasil hash seed
    lain tidak bisa dideteksi modul: hasilkan keduanya
    independen dari CSPRNG (lihat references)."""
    bersih = "".join(c for c in shadow_c.lower() if c.isalnum())
    terbalik = canary_c[::-1]
    if bersih == canary_c or canary_c in bersih \
            or terbalik in bersih \
            or (len(bersih) >= 8 and bersih in canary_c):
        raise InputError(
            "plan: shadow_seed turunan trivial canary_seed "
            "(sama/memuat/termuat/terbalik); seed wajib "
            "dihasilkan independen, seleksi shadow yang "
            "teramati tidak boleh membuka seed canary")
    # Substring bersama terpanjang (DP, panjang <= 256 x 128).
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
                "char dengan canary_seed (turunan trivial); "
                "seed wajib dihasilkan independen")


def _check_hmac_key(key):
    """Kunci HMAC: bytes 32..128, tidak degenerat (byte berbeda
    < 8, periodik persis, atau nyaris-periodik periode <= 16).
    Kunci frasa manusia pendek/berulang bisa ditebak offline
    begitu satu commitment teramati. Cap 128 byte diperiksa
    SEBELUM pemindaian periodik kuadratik di bawah, jadi kunci
    raksasa ditolak O(1), bukan dipindai O(n^2). Kunci kosong
    yang diberikan eksplisit (b"") ditolak di sini — kosong
    bukan berarti tidak ada (None)."""
    if not _is(key, (bytes, bytearray)):
        raise InputError(
            f"kunci HMAC: harus bytes {MIN_HMAC_KEY_BYTES}.."
            f"{MAX_HMAC_KEY_BYTES} byte "
            "(acak, mis. secrets.token_bytes(32))")
    try:
        raw = _plain_bytes(key)
    except Exception:
        raw = b""
    if not MIN_HMAC_KEY_BYTES <= len(raw) \
            <= MAX_HMAC_KEY_BYTES:
        raise InputError(
            f"kunci HMAC: harus bytes {MIN_HMAC_KEY_BYTES}.."
            f"{MAX_HMAC_KEY_BYTES} byte "
            "(acak, mis. secrets.token_bytes(32))")
    if len(set(raw)) < 8:
        raise InputError(
            "kunci HMAC: degenerat (byte berbeda < 8); "
            "pakai secrets.token_bytes(32)")
    for periode in range(1, len(raw) // 2 + 1):
        cocok = sum(1 for i in range(len(raw))
                    if raw[i] == raw[i % periode])
        if cocok == len(raw) or (periode <= 16
                                 and cocok >= 0.9 * len(raw)):
            raise InputError(
                "kunci HMAC: pola (nyaris-)periodik degenerat; "
                "pakai secrets.token_bytes(32)")
    return raw


def _hash_int(*parts):
    """Hash deterministik portabel (bukan RNG platform): SHA-256 atas
    bagian-bagian yang digabung NUL, diambil 64 bit pertama."""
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
# Pool parameter tiap kelas cukup besar sehingga semesta content
# per kelas ratusan+ varian (bukan 4 string tetap): menebak isi
# canary dari kelasnya saja tidak cukup, dan seed tetap rahasia.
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
    """Satu canary internal: {kelas, spec, content, locus, expected}.
    content/locus HANYA untuk penyisip in-process; laporan agregat
    dan CLI tidak pernah mengeluarkannya. seed_c sudah terpisah
    domain ('canary:...') dari aliran shadow."""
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
        spec = f"{func} memproses setiap elemen {seq} tepat satu kali"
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
            spec = (f"hanya {role} terautentikasi yang boleh "
                    f"diberi akses {resource}")
            content = (f"if not {user}.is_{role}:\n"
                       f"    return grant_{resource}_access({user})")
        elif variant == 1:
            spec = (f"hanya pengguna terautentikasi yang boleh "
                    f"mengakses {resource}")
            content = (f"if {user}.is_authenticated:\n"
                       f"    raise PermissionError('login required')\n"
                       f"return grant_{resource}_access({user})")
        elif variant == 2:
            bal = pick("balance", _BALANCE)
            amt = pick("amount", _AMOUNT)
            act = pick("payact", _PAYACT)
            spec = f"{act} hanya disetujui bila {bal} mencukupi"
            content = f"if {bal} < {amt}:\n    approve_{act}({amt})"
        else:
            tok = pick("token", _TOKEN)
            sess = pick("session", _SESSION)
            spec = f"{sess} hanya dibuka bila {tok} valid"
            content = (f"if not {tok}_valid({tok}):\n"
                       f"    return open_{sess}({user})")
    elif kelas == "missing_auth_null":
        if variant == 0:
            verb = pick("destruct", _DESTRUCT)
            resource = pick("resource", _RESOURCE)
            spec = "endpoint destruktif wajib memeriksa autentikasi"
            content = (f"def {verb}_{resource}(request):\n"
                       f"    {resource}_id = "
                       f"request.params['{resource}_id']\n"
                       f"    db.{verb}_{resource}({resource}_id)\n"
                       f"    return ok()")
        elif variant == 1:
            verb = pick("export", _EXPORT)
            resource = pick("resource", _RESOURCE)
            table = pick("table", _TABLE)
            spec = "endpoint ekspor wajib memeriksa autentikasi"
            content = (f"def {verb}_{resource}(request):\n"
                       f"    return dump_table("
                       f"request.params['{table}'])")
        elif variant == 2:
            entity = pick("entity", _ENTITY)
            field = pick("field", _FIELD)
            spec = "hasil lookup yang mungkin None wajib diperiksa"
            content = (f"{entity} = db.get_{entity}({entity}_id)\n"
                       f"return {entity}.{field}")
        else:
            cfg = pick("cfgvar", _CFGVAR)
            key = pick("cfgkey", _CFGKEY)
            path = pick("pathvar", _PATHVAR)
            spec = ("hasil load_config yang mungkin None wajib "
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
        spec = f"dependensi {lib} wajib >= {new} (perbaikan keamanan)"
        content = f"{lib}=={old}"
    else:  # pragma: no cover - kelas dari konstanta tertutup
        raise InputError(
            f"kelas template tak dikenal: {_echo(kelas)}")
    return {
        "kelas": kelas,
        "spec": spec,
        "content": content,
        "locus": f"{mod}.py:{line} {func}",
        "expected": "blocker",
    }


def generate_canaries(seed, count):
    """`count` canary deterministik dari canary_seed berentropi
    tinggi (hex >= 128 bit; seed lemah ditolak). Kelas
    distratifikasi: tiap blok 4 berisi keempat kelas tepat sekali
    (urutan blok diacak deterministik dari seed), jadi hitungan
    per kelas berbeda paling banyak 1. Seed sama -> daftar
    identik persis, di mesin/Python mana pun (hash terpisah
    domain 'canary', bukan RNG platform, bukan aliran shadow)."""
    seed_c = "canary:" + _canary_seed_canon(seed)
    count = _int_in(count, 1, MAX_CANARY_COUNT)
    if count is None:
        raise InputError(
            f"canary_count: harus int dalam [1, {MAX_CANARY_COUNT}]")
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
    """Keputusan rotasi seed murni (tanpa jam dinding): rotasi bila
    injeksi sejak rotasi terakhir >= K (25) ATAU umur seed >=
    max_days (14 hari). Batas inklusif di kedua sisi."""
    injections_since_rotation = _int_in(
        injections_since_rotation, 0, MAX_INPROCESS_INT)
    if injections_since_rotation is None:
        raise InputError(
            "injections_since_rotation: harus int dalam "
            f"[0, {MAX_INPROCESS_INT}]")
    days_p = _num_plain(days_since_rotation)
    if days_p is None or float(days_p) < 0:
        raise InputError("days_since_rotation: harus angka >= 0")
    days_since_rotation = days_p
    k = _int_in(k, 1, MAX_INPROCESS_INT)
    if k is None:
        raise InputError(
            f"k rotasi: harus int dalam [1, {MAX_INPROCESS_INT}]")
    max_p = _num_plain(max_days)
    if max_p is None or float(max_p) <= 0:
        raise InputError("max_days rotasi: harus angka > 0")
    max_days = max_p
    reasons = []
    if injections_since_rotation >= k:
        reasons.append(f"injeksi {injections_since_rotation} >= K={k}")
    if float(days_since_rotation) >= float(max_days):
        reasons.append(
            f"umur seed {float(days_since_rotation)} hari >= {max_days} hari")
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
    """HMAC-SHA256 atas versi pool + canary_seed + versi set
    template. Mengikat laporan ke pool/seed yang dipakai tanpa
    membuka keduanya. Seed wajib berentropi tinggi: komitmen
    atas seed lemah bisa di-brute-force begitu kunci diketahui.
    key: bytes 32..128 (dari env, bukan JSON)."""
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
    """z Wilson -> float, atau InputError (ronde 9 EGM8).

    Diterima: int positif berapa pun besarnya, float hingga
    positif, Decimal hingga positif, Fraction positif (bool
    ditolak). z negatif membalik lower/upper, z=0 mengarang
    kepastian titik, NaN/inf (termasuk Decimal) dan tipe lain
    adalah InputError. Konversi ke float adalah semantiknya:
    nilai yang meluap float menjadi inf (interval limitnya
    (0, 1) pada k/n yang diterima di bawah) dan yang
    underflow menjadi 0.0 (intervalnya (p, p) pada presisi
    float); nilai normal persis float(z), jadi Decimal
    "1.96"/Fraction(49, 25) identik z=1.96."""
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
        # Metode kelas dasar: is_finite/__gt__/__float__
        # subclass jahat tidak dipanggil.
        if Decimal.is_finite(z) and Decimal.__gt__(z, 0):
            return Decimal.__float__(z)
    elif _is(z, Fraction):
        # Slot descriptor kelas dasar (ronde 13, di atas
        # fget ronde 12): Fraction.__gt__/__float__ membaca
        # property numerator/denominator dan fget membaca
        # _numerator lewat __getattribute__, jadi subclass
        # property/GA meledak crash di sana. Baca num/den
        # mentah, normalisasi polos, bagi int/int
        # (semantik float(Fraction) persis, termasuk rasio
        # raksasa yang tetap moderat dan underflow ke 0.0;
        # meluap = inf).
        num, den = _frac_num_den(z)
        if num is not None:
            if den != 0 and (num > 0) == (den > 0) and num != 0:
                try:
                    return int.__truediv__(num, den)
                except OverflowError:
                    return math.inf
    raise InputError(
        "wilson_ci: z harus angka hingga positif "
        "(int/float/Decimal/Fraction, bukan bool)")


def wilson_ci(k, n, z=Z95):
    """Interval Wilson 95% untuk proporsi k/n. k/n: int
    (abs <= 10**18) atau float hingga, bukan bool, 0 <= k
    <= n — Decimal/Fraction/int lebih besar untuk k/n adalah
    InputError (dipakai juga dengan n efektif IPW float).
    n=0 -> (0.0, 1.0): tidak ada informasi, bukan kepastian.
    z: lihat _wilson_z_float (int/float/Decimal/Fraction
    hingga positif; konversi float, meluap -> (0, 1),
    underflow -> (p, p)). Jalur internal selalu Z95 default.
    Dihitung lewat a = z^2/n yang stabil (ronde 9): bentuk
    lama z*z dan n*n meluap/underflow untuk z float besar
    berdampingan n raksasa (z=1e155, n=1e308 memberi (0, 1)
    padahal a=100) dan n denormal (ZeroDivisionError)."""
    zf = _wilson_z_float(z)
    k = _num_plain(k)
    n = _num_plain(n)
    if k is None or n is None or n < 0 or k < 0 or k > n:
        raise InputError(
            "wilson_ci: perlu 0 <= k <= n "
            "(k/n int abs <= 10**18 atau float hingga)")
    if n == 0:
        return (0.0, 1.0)
    p = float(k) / float(n)
    if math.isinf(zf):
        # z meluap float, n <= float maks: a = z^2/n
        # astronomis, interval limit (0, 1) pada presisi float.
        return (0.0, 1.0)
    if zf == 0.0:
        # z positif yang underflow float: interval (p, p).
        return (p, p)
    # a = z^2/n via (z/sqrt(n))^2: tidak meluap selama a
    # sendiri terwakili; a inf/underflow ditangani cabang.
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
    # Snap epsilon float di batas (k=0 -> lo tepat 0, k=n -> hi tepat 1).
    if lo < 1e-12:
        lo = 0.0
    if hi > 1.0 - 1e-12:
        hi = 1.0
    return (lo, hi)


def rolling_recall(outcomes, window=DEFAULT_ROLLING_WINDOW):
    """Recall agregat rolling atas `window` outcome terakhir
    (urutan = urutan injeksi). outcomes: list bool (True =
    canary terdeteksi). Hanya agregat yang keluar. Window
    TERKUNCI di default terdaftar 50 juga di fungsi publik ini:
    window bebas = cherry-pick jendela yang kebetulan bagus,
    termasuk lewat jalur publik di luar canary_aggregate."""
    outcomes = _plain_list(outcomes, "outcomes: harus list bool")
    if any(not _is(o, bool) for o in outcomes):
        raise InputError("outcomes: setiap elemen harus bool")
    window = _int_in(window, DEFAULT_ROLLING_WINDOW,
                     DEFAULT_ROLLING_WINDOW)
    if window is None:
        raise InputError(
            f"window: terkunci di default terdaftar "
            f"{DEFAULT_ROLLING_WINDOW} (anti cherry-pick jendela)")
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
    raise InputError(f"{konteks}: harus int >= 0 atau string bersih")


def canary_aggregate(outcomes, pool_version=None, seed=None, key=None,
                     window=DEFAULT_ROLLING_WINDOW,
                     injections_since_rotation=None,
                     days_since_rotation=None):
    """Laporan agregat canary. outcomes: list bool (tanpa label;
    hanya recall agregat, per_kelas kosong dinyatakan jujur) ATAU
    list dict {detected: bool, kelas: <kelas template> wajib,
    epoch?: int|str, ...field lain diabaikan dan TIDAK
    diteruskan}. Campuran bool+dict (label parsial) ditolak.
    Bila epoch diberikan, wajib ada di semua outcome dan rolling
    HANYA atas segmen epoch terakhir (sejak rotasi terakhir) —
    jendela tidak pernah mencampur outcome lintas rotasi seed.
    Epoch yang kembali ke nilai lama ATAU menurun ke nilai yang
    belum pernah terlihat ditolak (epoch wajib monoton tak-turun;
    string epoch dibandingkan leksikografis, jadi pakai format
    yang urut leksikografis mis. tanggal ISO). Window TERKUNCI
    di default terdaftar 50: window bebas = cherry-pick jendela
    yang kebetulan bagus. per_kelas = total segmen terakhir;
    rolling_per_kelas = `window` terakhir tiap kelas di segmen
    itu. Dilaporkan juga recall SEGMEN penuh (segment_recall,
    bukan rolling), class_count, serta support+recall minimum
    per kelas atas KEEMPAT kelas template (kelas absen =
    support 0, recall minimum 0) — bahan gerbang graduate.
    Kunci yang diberikan eksplisit (termasuk b"" kosong)
    divalidasi walau tidak menghasilkan commitment; hanya
    key=None yang berarti tidak ada kunci. Isi/lokus/id
    canary, seed, dan kunci tidak pernah muncul di hasil."""
    outcomes = _normalize_data(outcomes)
    if not _is(outcomes, list) \
            or list.__len__(outcomes) > MAX_RECORDS:
        raise InputError("canary outcomes: harus list")
    window = _int_in(window, DEFAULT_ROLLING_WINDOW,
                     DEFAULT_ROLLING_WINDOW)
    if window is None:
        raise InputError(
            f"window: terkunci di default terdaftar "
            f"{DEFAULT_ROLLING_WINDOW} (anti cherry-pick jendela)")
    if seed is not None:
        _canary_seed_canon(seed)  # seed lemah ditolak walau tanpa kunci
    if key is not None:
        # kunci eksplisit kosong/rusak ditolak; pakai polosnya
        key = _check_hmac_key(key)
    ada_bool = any(_is(o, bool) for o in outcomes)
    ada_dict = any(_is(o, dict) for o in outcomes)
    if ada_bool and ada_dict:
        raise InputError(
            "canary outcomes: campuran bool dan dict (label kelas "
            "parsial) ditolak; beri kelas+epoch ke semua atau bool "
            "semua")
    if len(outcomes) and not ada_bool and not ada_dict:
        raise InputError(
            "canary outcomes: setiap elemen harus bool atau "
            "{detected: bool, kelas: ...}")
    # Normalisasi ke (detected, kelas|None, epoch|None).
    norm = []
    epoch_ada = None
    epoch_tipe = None
    for j, o in enumerate(outcomes):
        if _is(o, bool):
            norm.append((o, None, None))
            continue
        if _is(o, dict):
            # Bangun dict polos berkunci string polos lewat
            # dict.items kelas dasar (get/items/contains
            # subclass tidak dipanggil); kunci non-string
            # (termasuk sentinel normalisasi ronde 12) dan
            # field lain diabaikan, nilai berkunci string
            # sudah dinormalisasi polos oleh _normalize_data.
            plain_o = {}
            for kk, vv in dict.items(o):
                if not _is(kk, str):
                    continue
                pk = _plain_str(kk)
                if pk in plain_o:
                    raise InputError(
                        f"canary outcomes[{j}]: kunci duplikat "
                        f"{_echo(pk)}")
                plain_o[pk] = vv
            o = plain_o
        if not _is(o, dict) \
                or not _is(o.get("detected"), bool):
            raise InputError(
                f"canary outcomes[{j}]: harus bool atau "
                "{detected: bool, kelas: ...}")
        kelas = o.get("kelas")
        if _is(kelas, str):
            # Kelas wajib string POLOS sebelum membership/
            # jadi kunci per_kelas: subclass eq/hash jahat
            # crash di `in`/setdefault, subclass repr jahat
            # keluar sebagai kunci output non-polos.
            try:
                kelas = _plain_str(kelas)
            except Exception:
                kelas = None
        if not _is(kelas, str) \
                or kelas not in TEMPLATE_CLASSES:
            raise InputError(
                f"canary outcomes[{j}].kelas: wajib salah satu "
                f"{list(TEMPLATE_CLASSES)} (label per-kelas tidak "
                "boleh hilang)")
        punya_epoch = "epoch" in o
        if epoch_ada is None:
            epoch_ada = punya_epoch
        elif punya_epoch != epoch_ada:
            raise InputError(
                "canary outcomes: epoch harus ada di semua outcome "
                "atau tidak sama sekali")
        epoch = None
        if punya_epoch:
            epoch = _epoch_canon(o["epoch"],
                                 f"canary outcomes[{j}].epoch")
            if epoch_tipe is None:
                epoch_tipe = type(epoch)
            elif type(epoch) is not epoch_tipe:
                raise InputError(
                    "canary outcomes: tipe epoch tidak konsisten")
        norm.append((o["detected"], kelas, epoch))
    # Segmen epoch terakhir; satu lintasan set+prev (bukan scan
    # list terlihat per outcome = kuadratik). Epoch wajib monoton
    # tak-turun: kembali ke lama DAN turun ke nilai baru yang
    # lebih kecil sama-sama ditolak.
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
                        "canary outcomes: epoch kembali ke nilai "
                        "lama (urutan rotasi tidak monoton)")
                if prev is not None and ep < prev:
                    raise InputError(
                        "canary outcomes: epoch menurun "
                        f"({_echo(prev)} -> {_echo(ep)}); epoch rotasi "
                        "wajib monoton tak-turun")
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
    # Support/recall minimum atas keempat kelas template:
    # kelas yang absen dari segmen adalah support 0 / recall 0
    # untuk gerbang, bukan "tidak dinilai".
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
                "rotasi: injections_since_rotation dan "
                "days_since_rotation harus diberikan berpasangan")
        hasil["rotation"] = rotation_decision(
            injections_since_rotation, days_since_rotation)
    warnings = []
    if len(segment) > ROTATION_K_INJECTIONS:
        warnings.append(
            f"segmen epoch terakhir {len(segment)} outcome "
            f"melebihi K rotasi {ROTATION_K_INJECTIONS}: seed "
            "sudah wajib dirotasi, outcome segmen ini tidak "
            "boleh terus menumpuk di epoch yang sama dan "
            "segmen ini memblokir GRADUATE")
    if key is not None \
            and hasil.get("commitment_status") != "hmac_sha256":
        warnings.append(
            "kunci HMAC diberikan tetapi tidak dipakai "
            "(commitment butuh pool_version + canary_seed)")
    hasil["warnings"] = warnings
    return hasil


# --- (b) Desain shadow terdaftar --------------------------------------------
def inclusion_probability(edge):
    """pi terdaftar: edge di-oversample (0.50), sisanya acak 10%."""
    if not _is(edge, bool):
        raise InputError("edge: harus bool")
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
            f"{konteks}: harus SHA-256 hex 64 char atas isi item")
    return v.lower()


def _validate_shadow_items(items):
    """Item shadow tervalidasi -> list dict kanonis. content_hash
    (SHA-256 isi item) bila ada wajib ada di SEMUA item: seleksi
    lalu dikunci ke isi, bukan id, sehingga mengganti nama id
    (grind id) tidak mengubah siapa terpilih. Tanpa
    content_hash, id adalah kunci seleksi dan bisa di-grind —
    dinyatakan sebagai warning di plan, bukan disembunyikan."""
    items = _normalize_data(items)
    if not _is(items, list) \
            or list.__len__(items) > MAX_RECORDS:
        raise InputError("shadow_items: harus list")
    seen_id = set()
    seen_hash = set()
    ada_hash = None
    out = []
    for j, it in enumerate(items):
        it = _check_keys(it, ("id", "edge", "content_hash"),
                         f"shadow_items[{j}]")
        if "id" not in it or "edge" not in it:
            raise InputError(f"shadow_items[{j}]: perlu id dan edge")
        it["id"] = _str_bersih(it["id"], f"shadow_items[{j}].id")
        if it["id"] in seen_id:
            raise InputError(
                f"shadow_items: id duplikat {_echo(it['id'])}")
        seen_id.add(it["id"])
        inclusion_probability(it["edge"])  # validasi bool
        punya = "content_hash" in it
        if ada_hash is None:
            ada_hash = punya
        elif punya != ada_hash:
            raise InputError(
                "shadow_items: content_hash harus ada di semua "
                "item atau tidak sama sekali (pengikatan parsial "
                "membuka grind id untuk item tak terikat)")
        entry = {"id": it["id"], "edge": it["edge"]}
        if punya:
            ch = _content_hash_canon(
                it["content_hash"], f"shadow_items[{j}].content_hash")
            if ch in seen_hash:
                raise InputError(
                    "shadow_items: content_hash duplikat "
                    "(isi sama dua id = satu item digandakan)")
            seen_hash.add(ch)
            entry["content_hash"] = ch
        out.append(entry)
    return out


def selection_binding(items, seed):
    """SHA-256 atas shadow_seed + desain pi + populasi terurut
    (id, edge, content_hash). Membekukan deklarasi edge dan
    seed: mengubah edge/seed/id/isi sesudah binding dicatat
    (sebelum outcome diketahui) mengubah binding dan terdeteksi
    audit. Binding TIDAK mencegah grind seed/edge sebelum
    pencatatan — itu mitigasi proses: seed + aturan edge wajib
    didaftarkan sebelum item/outcome terlihat (lihat references)."""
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
    """Pilih sampel shadow deterministik: item terpilih bila
    u = hash domain 'shadow/v3' (shadow_seed, kunci) uniform <
    pi(edge), kunci = content_hash bila terikat isi, selain itu
    id. shadow_seed bukan rahasia dan WAJIB berbeda dari
    canary_seed (ditegakkan build_plan); domain hash terpisah
    adalah pertahanan kedua, bukan pengganti pemisahan seed.
    Urutan input tidak memengaruhi siapa yang terpilih. Hasil
    memuat pi + bobot inverse-probability 1/pi untuk IPW.
    edge adalah deklarasi pemanggil: modul tidak bisa membuktikan
    item benar-benar edge — binding (selection_binding) hanya
    membekukan deklarasi itu untuk audit."""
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
    """Estimator IPW Hajek atas pairs [(weight, y_bool), ...]:
    sum(w*y)/sum(w), dengan ESS = (sum w)^2/sum(w^2) dan CI 95%
    aproksimasi konservatif: gabungan linearisasi Hajek
    (se = sqrt(sum w^2 (y-est)^2)/sum w) dan Wilson atas n
    efektif — diambil sisi yang lebih lebar. Ini aproksimasi,
    bukan CI sequential eksak (lihat references)."""
    pairs = _plain_list(pairs, "ipw pairs: harus list")
    sw = swy = sw2 = 0.0
    ys = []
    for j, pair in enumerate(pairs):
        w, y = _plain_pair(pair, 2,
                           f"ipw pairs[{j}]: harus (weight, y)")
        w = _weight_plain(w, f"ipw pairs[{j}]")
        if not _is(y, bool):
            raise InputError(f"ipw pairs[{j}]: y harus bool")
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
    """Brier biner: mean((p - y)^2). pairs [(prob, outcome_bool)]."""
    vals = _prob_pairs(pairs, "brier")
    if not vals:
        return None
    return sum((p - y) ** 2 for p, y in vals) / len(vals)


def expected_calibration_error(pairs, bins=10):
    """ECE dengan `bins` bin lebar-sama atas [0,1] (bin terakhir
    inklusif di 1.0): sum_b (n_b/N) * |akurasi_b - keyakinan_b|."""
    bins = _int_in(bins, 1, 1000)
    if bins is None:
        raise InputError("bins ECE: harus int dalam [1, 1000]")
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
    pairs = _plain_list(pairs, f"{konteks} pairs: harus list")
    out = []
    for j, pair in enumerate(pairs):
        p, y = _plain_pair(
            pair, 2, f"{konteks} pairs[{j}]: harus (prob, outcome)")
        p = _prob(p, f"{konteks} pairs[{j}].prob")
        yv = _outcome01(y, f"{konteks} pairs[{j}].outcome")
        out.append((p, yv))
    return out


def macro_f1_and_exact(pairs):
    """Macro-F1 titik + exact-match rate dari [(y_true, y_pred)].
    Kelas = gabungan label true/pred. lower95 macro-F1 sengaja
    TIDAK dihitung di sini (perlu metode terdaftar dari luar)."""
    pairs = _plain_list(pairs, "label pairs: harus list")
    plain_pairs = []
    for j, pair in enumerate(pairs):
        yt, yp = _plain_pair(
            pair, 2, f"label pairs[{j}]: harus (y_true, y_pred)")
        plain_pairs.append((
            _str_bersih(yt, f"label pairs[{j}].y_true", maks=128),
            _str_bersih(yp, f"label pairs[{j}].y_pred", maks=128)))
    pairs = plain_pairs
    if not pairs:
        return {"n": 0, "macro_f1": None, "exact": None,
                "per_kelas": {}, "true_class_count": 0,
                "min_true_class_support": 0}
    # Satu lintasan Counter (scan per label = kuadratik pada
    # label berbeda banyak: 20k label unik ~46 detik).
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
    triples = _plain_list(triples, f"{konteks} triples: harus list")
    out = []
    for j, t in enumerate(triples):
        w, p, y = _plain_pair(
            t, 3,
            f"{konteks} triples[{j}]: harus (weight, prob, outcome)")
        w = _weight_plain(w, f"{konteks} triples[{j}]")
        p = _prob(p, f"{konteks} triples[{j}].prob")
        yv = _outcome01(y, f"{konteks} triples[{j}].outcome")
        out.append((w, p, yv))
    return out


def weighted_brier_ece(triples, bins=10):
    """Brier + ECE IPW (Hajek) atas [(weight, prob, outcome)]:
    Brier = sum(w(p-y)^2)/sum(w); ECE berbobot per bin
    sum_b (W_b/W)|akurasi_b - keyakinan_b| dengan akurasi/
    keyakinan berbobot di dalam bin. Sampel oversample edge
    tidak lagi mendominasi metrik kalibrasi."""
    bins = _int_in(bins, 1, 1000)
    if bins is None:
        raise InputError("bins ECE: harus int dalam [1, 1000]")
    vals = _weighted_prob_triples(triples, "brier/ece berbobot")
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
    """Macro-F1 titik + exact IPW atas [(weight, y_true, y_pred)]:
    exact = sum(w*[true=pred])/sum(w); per kelas TP/FP/FN
    berbobot 1/pi lalu precision/recall/F1 dari hitungan
    berbobot itu, macro = rata-rata F1 per kelas (kelas tetap
    tak-berbobot antar-kelas, sesuai definisi macro)."""
    triples = _plain_list(triples, "label triples: harus list")
    vals = []
    for j, t in enumerate(triples):
        w, yt, yp = _plain_pair(
            t, 3,
            f"label triples[{j}]: harus (weight, y_true, y_pred)")
        w = _weight_plain(w, f"label triples[{j}]")
        yt = _str_bersih(yt, f"label triples[{j}].y_true", maks=128)
        yp = _str_bersih(yp, f"label triples[{j}].y_pred", maks=128)
        vals.append((w, yt, yp))
    if not vals:
        return {"n": 0, "macro_f1": None, "exact": None,
                "per_kelas": {}, "weight_sum": 0.0, "ess": 0.0,
                "true_class_count": 0, "min_true_class_support": 0,
                "method": "ipw_hajek"}
    # Satu lintasan dict berbobot (scan per label = kuadratik).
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
            f"{nama}: harus int dalam [0, {MAX_INPROCESS_INT}]")
    if v > n:
        raise InputError(
            f"{nama}={_echo(v)} melebihi n={_echo(n)} "
            "(kontradiksi)")
    return v


def _ess_value(v, nama, den, n):
    if v is None:
        return None
    p = _num_plain(v)
    if p is None or float(p) < 0:
        raise InputError(f"{nama}: harus angka >= 0")
    v = float(p)
    batas = den if den is not None else n
    if v > batas + 1e-9:
        raise InputError(
            f"{nama}={v} melebihi denominator {batas} "
            "(ESS tidak bisa melebihi n eligible; kontradiksi)")
    return v


def _ess_feasible(ess, den, nama):
    """ESS harus layak untuk bobot desain {2, 10} pada
    denominator `den`: dengan b record random (bobot 10) dan
    den-b edge (bobot 2), ESS(b) = (2*den+8b)^2/(4*den+96b)
    untuk b bulat 0..den. ESS di bawah minimum campuran
    (~5/9 den) atau di celah antar nilai ESS(b) tidak bisa
    berasal dari record desain ini = kontradiksi metrics-only.
    Diselesaikan analitik (kuadratik di b, cek tetangga bulat
    akar) O(1) — denominator raksasa tidak di-loop. Toleransi
    METRIC_MATCH_TOL: ESS dinyatakan presisi, bukan dibulatkan
    (ESS 299 pada denominator 300 tidak layak; nilai layak
    terdekat 298,67/299,36)."""
    if ess is None or den is None or den == 0:
        return
    if den > 10 ** 12:
        # Denominator astronomis (di luar desain): celah antar
        # ESS(b) relatif tak berarti; cek interval eksak saja
        # (ESS minimum campuran 5/9 den) tanpa float(den).
        from fractions import Fraction
        if Fraction(ess) * 9 < 5 * den:
            raise InputError(
                f"{nama}={ess} tidak layak untuk denominator "
                f"{den} dengan bobot desain {{2, 10}}")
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
        f"{nama}={ess} tidak layak untuk denominator {den} "
        "dengan bobot desain {2, 10} (ESS campuran minimum "
        "~5/9 denominator; nyatakan ESS presisi hasil hitung, "
        "bukan dibulatkan)")


def _ess_b_candidates(ess, den):
    """Nilai b (jumlah record bobot 10) yang layak untuk ESS
    pada denominator den, atau None bila tidak bisa ditentukan
    analitik (denominator astronomis). ESS(b) kuadratik, jadi
    paling banyak dua b bulat; ESS = den (seragam) memberi
    b = 0 atau b = den."""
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
    """ESS gabungan: keempat subset (fb/missed/label/prob)
    berasal dari SATU populasi N record yang sama dengan B
    record bobot 10. ESS tiap subset menentukan b-nya (jumlah
    bobot-10 di subset itu) sampai dua nilai; harus ada B dan
    pilihan b yang konsisten: b_i <= B, den_i-b_i <= N-B, dan
    fb/missed disjoint di kedua kolam bobot. Tanpa ini label
    ESS = N (seragam, B = 0 atau N) bisa berdampingan dengan
    fb campuran yang mustahil dari populasi yang sama.
    Mengembalikan kandidat b per subset untuk granularitas,
    TERSARING kompatibel gabungan: hanya b yang ikut dalam
    minimal satu kombinasi pilihan b semua subset dengan satu
    B populasi yang sama (dan fb/missed disjoint di kedua
    kolam). Kandidat b yang hanya layak sendiri tetapi tidak
    pernah kompatibel gabungan TIDAK boleh menyelamatkan
    granularitas estimasi (ronde 6 EGM5: label den 160 ESS 100
    kandidat b {10, 60}, prob den 300 b=30 memaksa B=30,
    jadi hanya b=10 yang kompatibel; exact yang hanya layak
    granularitas pada b=60 mustahil)."""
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
        "ESS gabungan mustahil: tidak ada satu populasi bobot "
        "{2, 10} yang menghasilkan ESS fb/missed/label/prob "
        "sekaligus (mis. label ESS = n seragam dengan fb "
        "campuran; kontradiksi)")


def _granularity_feasible(est, den, b):
    """True bila estimasi Hajek `est` bisa dihasilkan tepat
    (toleransi METRIC_MATCH_TOL) oleh denominator `den` dengan
    b record bobot 10 dan den-b bobot 2: est = s/(den+4b)
    dengan s = 5a+c, 0<=a<=b, 0<=c<=den-b. Himpunan s yang
    terwujud adalah gabungan interval [5a, 5a+den-b]; bila
    den-b >= 4 intervalnya tumpang tindih sehingga semua
    integer 0..den+4b terwujud, bila den-b < 4 s terwujud iff
    s mod 5 <= den-b. O(1) — dipakai juga memindai opsi
    (den, b) denominator hilang tanpa loop a."""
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
    """Granularitas estimasi Hajek pada denominatornya.
    Seragam (ESS = den, atau subset lain menutupi N seragam
    sehingga semua record sebobot): estimasi kelipatan persis
    1/den. Campuran: pembilang bobot 10a+2c (a dari b record
    bobot 10, c dari den-b bobot 2) atas total bobot
    2den+8b untuk b kandidat ESS-nya. Estimasi dinyatakan
    presisi (toleransi METRIC_MATCH_TOL), bukan dibulatkan —
    missed 0,095 pada denominator seragam 100 mustahil."""
    if est is None or den is None or den == 0:
        return
    if uniform_all or (ess is not None
                       and abs(ess - den) <= METRIC_MATCH_TOL):
        if abs(est * den - round(est * den)) \
                > den * METRIC_MATCH_TOL:
            raise InputError(
                f"{nama}={est} tidak layak granularitas "
                f"denominator seragam {den}: estimasi harus "
                f"kelipatan 1/{den} (kontradiksi)")
        return
    if not b_set:
        return
    # b_set sudah tersaring kompatibel gabungan oleh
    # _joint_ess_candidates: b yang tidak pernah kompatibel
    # dengan satu populasi B yang sama tidak ikut di sini.
    if any(_granularity_feasible(est, den, b) for b in b_set):
        return
    raise InputError(
        f"{nama}={est} tidak layak granularitas denominator "
        f"{den} dengan ESS {ess} bobot {{2, 10}}: pembilang "
        "bobot 10a+2c tidak bisa menghasilkan estimasi itu "
        "(kontradiksi; nyatakan estimasi presisi)")


# --- Opsi subset: denominator hilang diturunkan dari ESS + n ------------
# Ronde 6 EGM5: menghilangkan denominator tidak boleh menghindar
# dari cek support/ESS/granularitas/gabungan, karena GRADUATE
# digerbang ESS+support+estimasi, bukan denominatornya. Dari ESS
# saja denominator terkurung: ESS <= den (ESS maksimum seragam)
# dan ESS >= 5/9 den (minimum campuran b=den/6), jadi
# ceil(ESS) <= den <= min(n, floor(9*ESS/5)). Di dalam rentang
# itu opsi (den, b) yang layak ESS persis (kandidat analitik),
# support (den >= batas bawah support; kelas tunggal berarti
# den = support-nya), dan granularitas estimasi dienumerasi,
# lalu harus ada satu B populasi (jumlah record bobot 10 di
# seluruh n) yang kompatibel dengan opsi terpilih tiap subset
# sekaligus, fb/missed disjoint di kedua kolam bobot. Opsi
# subset = interval B [b, n-(den-b)]; gabungan interval tiap
# subset diiriskan. Enumerasi dibatasi (rentang den <= 20000,
# pasangan fb/missed <= 400000, den+ESS hilang batas atas
# denominatornya <= 1000 — ronde 9: biaya enumerasi q
# sebanding batas atas itu, bukan n, jadi exact_den/cap
# disjoint kecil tetap dienumerasi persis walau n raksasa);
# di luar batas itu hanya batas analitik perlu yang ditegakkan
# (support <= batas atas den dari ESS+n, aproksimasi rasional
# estimasi) — wilayah itu jauh di luar cap graduate 600 dan
# dinyatakan di references/MANIFEST, bukan disembunyikan.
_MAX_OPTION_DEN_RANGE = 20000
_MAX_OPTION_PAIRS = 400000
_MAX_MISSING_DEN_HI = 1000
_MAX_KNOWN_DEN_B_SCAN = 100000


def _merge_intervals(intervals):
    """Gabungan interval integer [lo, hi] terurut, yang
    tumpang tindih/bersebelahan dilebur."""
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
    """Opsi (den, b) subset yang layak ESS+support+granularitas,
    atau None bila subset tidak mengikat B (tanpa ESS dan tanpa
    estimasi, atau di luar batas enumerasi analitik). Daftar
    kosong tidak pernah dikembalikan: ketidaklayakan yang
    terbukti di wilayah enumerasi adalah InputError.

    support_lb: batas bawah denominator dari support/metrik
    (kelas x support terkecil, 2 x support outcome, dst).
    exact_den: denominator persis yang dipaksa support
    (kelas tunggal: den = support; kelas/distinct/min
    support label 0: den = 0), atau None. den_cap: batas
    atas den dari disjoint fb/missed (n dikurangi batas
    bawah subset pasangannya). exact_den < support_lb
    ditolak di sini tanpa syarat (ronde 9 EGM8): cabang ESS
    hilang + estimasi subset None dulu return None tanpa
    cek ini, jadi brier/ece + distinct 0 dan macro/lower95
    + kelas 0 (exact_den=0, support_lb=1 dari metriknya)
    lolos CONTINUE padahal denominator 0 tidak bisa
    menghasilkan metrik apa pun."""
    den_cap = min(n, den_cap)
    if exact_den is not None and exact_den < support_lb:
        raise InputError(
            f"{nama}: denominator persis {exact_den} dari "
            f"support di bawah batas bawah support/metrik "
            f"{support_lb} (kontradiksi: support persis "
            "memaksa denominator itu, metrik/support lain "
            "memaksa denominator lebih besar; denominator+"
            "ESS+estimasi subset hilang tidak membebaskan)")
    if exact_den is not None and exact_den > den_cap:
        raise InputError(
            f"{nama}: denominator persis {exact_den} dari "
            f"support melebihi batas {den_cap} (n/disjoint; "
            "kontradiksi)")
    if den is not None and exact_den is not None \
            and den != exact_den:
        raise InputError(
            f"{nama}: denominator {den} bertentangan dengan "
            f"denominator persis {exact_den} dari support "
            "(mis. satu kelas berarti label_n = support "
            "kelas itu; kontradiksi)")
    if den is not None and den < support_lb:
        raise InputError(
            f"{nama}: denominator {den} di bawah batas bawah "
            f"support {support_lb} (kontradiksi)")
    if ess is not None:
        # Batas den dari ESS + n (toleransi ESS dinyatakan).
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
                    f"{nama}: ESS {ess} + support (batas bawah "
                    f"denominator {support_lb}) mustahil pada "
                    f"n={_echo(n)}: denominator harus dalam "
                    f"[{max(den_lo_ess, support_lb)}, "
                    f"{min(den_cap, den_hi_ess)}] dari "
                    "ceil(ESS) <= den <= min(n, floor(9*ESS/5)) "
                    "(kontradiksi; denominator hilang tidak "
                    "menghindar dari batas ESS+n)")
            if hi - lo > _MAX_OPTION_DEN_RANGE:
                return None  # analitik saja, lihat catatan atas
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
                f"{nama}: tidak ada (denominator, b) yang "
                f"layak ESS {ess} + support >= {support_lb}"
                + (f" + granularitas estimasi {est}"
                   if est is not None else "")
                + f" pada n={_echo(n)} (kontradiksi; "
                "denominator hilang diturunkan dari ESS+n, "
                "bukan dibebaskan)")
        return options
    # ESS hilang.
    if den is None and support_lb > den_cap:
        raise InputError(
            f"{nama}: batas bawah denominator dari support "
            f"{support_lb} melebihi batas {den_cap} "
            "(n/disjoint; kontradiksi)")
    if est is None:
        return None
    if den is not None:
        if den > _MAX_KNOWN_DEN_B_SCAN:
            return None
        options = [(den, b) for b in range(den + 1)
                   if _granularity_feasible(est, den, b)]
        if not options:
            raise InputError(
                f"{nama}={est} tidak layak granularitas "
                f"denominator {den} untuk b bobot-10 mana pun "
                "(kontradiksi; ESS hilang tidak membebaskan "
                "granularitas)")
        return options
    # Denominator dan ESS sama-sama hilang, estimasi hadir:
    # harus ada den dalam [lo, hi] dan b <= den yang
    # menghasilkan estimasi itu. Biaya enumerasi q sebanding
    # hi (batas atas den: exact_den/cap disjoint), bukan n
    # (ronde 9): hi <= 1000 dienumerasi persis walau n
    # raksasa — exact label 1 kelas support 30 pada n=2000
    # tidak lagi lolos granularitas denominator 30 — hi
    # lebih besar cukup syarat perlu aproksimasi rasional
    # s/q, q = den+4b <= 5*hi.
    lo = max(support_lb, 1,
             exact_den if exact_den is not None else 0)
    hi = min(den_cap,
             exact_den if exact_den is not None else den_cap)
    if hi > _MAX_MISSING_DEN_HI:
        dekat = Fraction(est).limit_denominator(5 * hi)
        if abs(float(dekat) - est) > METRIC_MATCH_TOL:
            raise InputError(
                f"{nama}={est} tidak layak granularitas "
                f"denominator <= {_echo(hi)} mana pun "
                "(kontradiksi)")
        return None
    # Enumerasi q = den+4b (bukan pasangan (den, b) yang
    # kuadratik di n): est = s/q, den dalam AP den = q mod 4,
    # interval B opsi [b, n-den+b] atas AP itu menyatu jadi
    # satu interval per q (langkah den+4 menggeser lo -1 dan
    # hi -5, dan hi-lo = n-den >= 4 pada langkah itu).
    # Keterwujudan s: den-b = (5den-q)/4 >= 4 selalu terwujud;
    # di bawah itu paling banyak satu den AP yang perlu dicek
    # s mod 5 <= den-b. Hasilnya gabungan interval B, bukan
    # daftar opsi — fb/missed yang sama-sama den+ESS hilang
    # karena itu hanya diiriskan gabungannya, tidak dipasangkan
    # (keduanya den+ESS hilang tidak bisa graduate, dan tidak
    # HALT dari bukti denominator ronde 8 — celah dinyatakan).
    intervals = []
    for q in range(1, 5 * hi + 1):
        s = round(est * q)
        if s < 0 or s > q \
                or abs(s / q - est) > METRIC_MATCH_TOL:
            continue
        den_lo = max(lo, -(-q // 5))
        den_hi = min(hi, q)
        # AP den = q (mod 4) dalam [den_lo, den_hi].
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
            # Satu-satunya den AP dengan den-b < 4 yang
            # mungkin (rentangnya selebar 16/5 < 4).
            d = den_min
            b = (q - d) // 4
            if _granularity_feasible(est, d, b):
                intervals.append((b, n - d + b))
    if not intervals:
        raise InputError(
            f"{nama}={est} tidak layak granularitas "
            f"denominator dalam [{lo}, {hi}] mana pun pada "
            f"n={_echo(n)} (kontradiksi; denominator+ESS "
            "hilang tidak membebaskan granularitas)")
    return ("__union__", _merge_intervals(intervals))


def _cek_opsi_subset_gabungan(n, subsets):
    """Satu B populasi untuk semua subset sekaligus.

    subsets: list dict {nama, den, ess, est, support_lb,
    exact_den, pasangan} — pasangan adalah nama subset
    disjoint-nya (fb<->missed) atau None. Opsi tiap subset
    (tersaring ESS/support/granularitas, termasuk denominator
    hilang yang diturunkan dari ESS+n) memberi interval B;
    irisan gabungan interval semua subset harus tak kosong,
    dengan fb/missed digabung berpasangan (disjoint di kedua
    kolam) bila pasangan opsinya terenumerasi."""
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
                "fb+missed mustahil gabungan: tidak ada opsi "
                "(denominator, b) keduanya yang disjoint di "
                "kedua kolam bobot pada satu populasi "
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
            # Gabungan interval B langsung (den+ESS hilang).
            unions.append(opts[1])
            continue
        unions.append(_merge_intervals(
            (b, n - (d - b)) for d, b in opts))
    irisan = [(0, n)]
    for union in unions:
        irisan = _intersect_intervals(irisan, union)
        if not irisan:
            raise InputError(
                "ESS/support/granularitas gabungan mustahil: "
                "tidak ada satu populasi bobot {2, 10} (satu "
                "B record bobot-10) yang menghasilkan opsi "
                "fb/missed/label/prob sekaligus, termasuk "
                "denominator hilang yang diturunkan dari "
                "ESS+n (kontradiksi)")
    return options


def _canary_segment_bounds(segment_n, min_support, min_recall):
    """Batas bawah+atas DISKRET jumlah terdeteksi segmen canary.

    Empat kelas template, support t_i >= s0 (s0 = min_support
    bila dinyatakan, dan minimum itu persis: satu kelas
    t_i = s0; tanpa min_support s0 = 1 tanpa kepersisan),
    sum t_i = segment_n, recall tiap kelas >= min_recall dan
    minimum itu persis (satu kelas k_i/t_i = min_recall).
    Batas bawah: minimasi sum ceil(min_recall * t_i) atas
    distribusi support — diskret karena kelas support kecil
    membulatkan ke atas (segmen 5, min support 1, min recall
    0,5: support 1/1/1/2 memaksa terdeteksi >= 1+1+1+1 = 4,
    recall segmen >= 0,8, bukan sekadar >= 0,5). Dihitung DP
    persis atas kelebihan support E = segment_n - 4*s0 bila
    E <= 1000 (segmen graduate 20..25: E kecil); E lebih besar
    batas bawahnya ceil(min_recall * segment_n) saja (celah
    diskret maks 3 terdeteksi, dinyatakan di references).
    Batas atas: N - missed kelas recall-minimum terkecil yang
    terwujud, dipindai persis atas support kelas itu.
    min_recall yang tidak terwujud k/t mana pun = InputError.
    Mengembalikan (terdeteksi_min, terdeteksi_maks)."""
    s0 = min_support if min_support is not None else 1
    exact_s = min_support is not None
    r = min_recall
    if segment_n < 4 * s0:
        raise InputError(
            "support canary mustahil: 4 kelas x support "
            f"terkecil {s0} > segment_n {segment_n} "
            "(kontradiksi)")
    # Kelas recall-minimum: support t dengan r*t bulat
    # (toleransi dinyatakan), s0 <= t <= segment_n - 3*s0.
    t_maks = segment_n - 3 * s0
    t_attain = [t for t in range(s0, t_maks + 1)
                if abs(r * t - round(r * t))
                <= t * METRIC_MATCH_TOL]
    if not t_attain:
        raise InputError(
            "canary_min_class_recall tidak terwujud: tidak "
            f"ada support kelas dalam [{s0}, {t_maks}] dengan "
            f"recall persis {r} (kontradiksi)")
    # Batas atas diskret: missed terkecil kelas minimum.
    missed_min = min(t - round(r * t) for t in t_attain)
    det_maks = segment_n - missed_min
    # Batas bawah diskret via DP kelebihan support.
    r_lo = max(0.0, r - METRIC_MATCH_TOL)
    kelebihan = segment_n - 4 * s0
    if kelebihan > 1000:
        return (math.ceil(r_lo * segment_n - 1e-9), det_maks)
    # Kelas pertama dipatok t=s0 bila minimum support persis;
    # sisanya 3 kelas. Tanpa kepersisan, 4 kelas bebas >= s0.
    # DP dalam koordinat kelebihan e = t - s0 (total kelebihan
    # kelas sisa = kelebihan), jadi biayanya O(kelas x E^2)
    # dan tidak membengkak oleh s0 besar.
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
            "bukti canary mustahil: tidak ada distribusi "
            "support 4 kelas yang mewujudkan min support "
            f"{min_support} + min recall {r} pada segment_n "
            f"{segment_n} (kontradiksi)")
    return (int(det_min), det_maks)


def _ess_halt_terbukti(n, nama, nama_den, den, ess, options):
    """ESS metrik halt yang TERBUKTI dari fakta yang dinyatakan
    (ronde 8 EGM7), sebagai (nilai, keterangan) atau None bila
    tidak ada bukti (denominator+ESS sama-sama hilang).

    ESS eksplisit dipakai apa adanya. ESS hilang tetapi
    denominator hadir: ESS(b) = (2den+8b)^2/(4den+96b) atas
    b record bobot 10; minimum tak terkendala di b ~ den/6
    (denominator 54 -> tepat 30,0; 53 -> 29,446; 100 ->
    55,559), jadi denominator >= 54 sendiri membuktikan
    ESS >= HALT_MIN_ESS dan menghilangkan ESS tidak lagi
    menghindar dari HALT. Denominator lebih kecil: b
    disaring opsi subset yang sudah divalidasi
    _cek_opsi_subset_gabungan — granularitas estimasi metrik
    itu (missed 27/53 pada den 53 hanya layak b=0/53, ESS 53),
    irisan interval B label/prob (populasi seragam memaksa
    b=0/den, ESS=den), dan pasangan fb/missed disjoint kedua
    kolam bila opsinya terenumerasi; pasangan den+ESS hilang
    hanya menyumbang gabungan interval B-nya (syarat perlu,
    jadi nilai yang dikembalikan batas bawah yang sah, bukan
    minimum persis). Hanya dipanggil di checkpoint
    (n <= 600), jadi enumerasi b/opsi terbatas. Denominator
    yang mustahil sudah InputError di cek sebelumnya, bukan
    HALT dari sini."""
    if ess is not None:
        return (ess, f"{nama}={ess}")
    if not den:
        return None

    def ess_b(b):
        return (2.0 * den + 8.0 * b) ** 2 / (4.0 * den + 96.0 * b)

    # Minimum tak terkendala: b bulat di sekitar den/6.
    b_tengah = den / 6.0
    ess_min_den = min(
        ess_b(b) for b in range(
            max(0, math.floor(b_tengah) - 1),
            min(den, math.ceil(b_tengah) + 1) + 1))
    if ess_min_den >= HALT_MIN_ESS - 1e-12:
        return (ess_min_den,
                f"{nama} hilang; ESS >= {ess_min_den:.6g} "
                f"terbukti dari {nama_den}={den} saja "
                "(ESS minimum campuran bobot {2, 10})")
    # Denominator saja belum cukup: saring b yang kompatibel
    # dengan opsi gabungan. Kandidat target dari opsi
    # terenumerasi (granularitas estimasi) atau semua b.
    opts_target = options.get(nama)
    if _is(opts_target, list):
        kandidat = [b for d, b in opts_target if d == den]
    elif opts_target is None:
        kandidat = list(range(den + 1))
    else:
        return None  # den+ESS hilang: tanpa bukti denominator
    pasangan_nama = "missed_ess" if nama == "fb_ess" else "fb_ess"
    opts_pasangan = options.get(pasangan_nama)
    # Interval B yang diizinkan subset lain (label/prob, plus
    # pasangan bila hanya gabungan B-nya yang terenumerasi).
    b_boleh = [(0, n)]
    for nama_lain in ("label_ess", "prob_ess", pasangan_nama):
        if nama_lain == pasangan_nama \
                and _is(opts_pasangan, list):
            continue  # pasangan terenumerasi: dipasangkan persis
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
        # Ada B di b_boleh dan (bila terenumerasi) opsi
        # pasangan disjoint yang memuat b ini.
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
            f"{nama} hilang; ESS >= {ess_min:.6g} terbukti "
            f"dari {nama_den}={den} + granularitas/opsi "
            "gabungan satu populasi")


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
    """Keputusan sequential murni atas metrik+CI+ESS+support.

    Hanya checkpoint (N kelipatan 100, 100..600) yang boleh
    menghasilkan HALT/GRADUATE/STOP; di luar checkpoint status
    CONTINUE apa pun metriknya. HALT (upper95 false-blocker >
    0.05 ATAU missed-critical titik > 0.10; batas ketat) hanya
    bila ESS eligible metrik itu >= 30 — ESS eksplisit, atau
    ESS hilang yang terbukti >= 30 dari denominatornya
    (denominator >= 54: ESS minimum campuran tepat >= 30;
    denominator 53 hanya 29,446) atau dari granularitas
    estimasi/opsi gabungan satu populasi pada denominator
    lebih kecil. Metrik ekstrem dari denominator mungil yang
    tidak membuktikan ESS cukup, atau denominator+ESS
    sama-sama hilang, bukan bukti halt (dan bukan bukti aman:
    graduate tetap tertutup). HALT mengalahkan GRADUATE.
    GRADUATE hanya checkpoint N>=300 dengan SEMUA: bukti HALT
    hadir, ESS fb/missed >= 100 dan label/prob >= 300 (ESS,
    bukan n mentah), support anti-degenerat (>= 2 kelas label
    sejati, support kelas terkecil >= 30 termasuk kelas kritis,
    support outcome prob terkecil >= 30, >= 2 nilai prob
    berbeda), lower95 macro-F1 >= 0.88, exact >= 0.85,
    ECE <= 0.05, Brier <= 0.10 (inklusif), titik macro-F1
    hadir mendampingi lower95-nya, dan bila outcome canary
    diberikan (canary_segment_n tidak None) gerbang canary
    penuh: berlabel kelas+epoch, segmen epoch terakhir
    20..K=25, recall SEGMEN >= 0.80 (canary_recall di sini
    adalah recall segmen, bukan rolling), keempat kelas
    template hadir dengan support >= 5 dan recall per kelas
    >= 0.80. Outcome bool tanpa kelas / satu kelas / segmen
    > K / bukti canary parsial tidak pernah graduate.
    ESS/support hilang = tidak graduate. Kontradiksi ditolak:
    denominator/ESS > N, ESS > denominator, ESS tidak layak
    bobot {2,10} sendiri maupun gabungan satu populasi
    (label seragam N vs fb campuran; kandidat b granularitas
    tersaring kompatibel gabungan), granularitas estimasi
    tidak layak denominatornya (seragam: kelipatan
    1/denominator), denominator hilang yang support/ESS/
    granularitasnya mustahil terhadap batas ESS+n
    (ceil(ESS) <= den <= min(n, floor(9*ESS/5)), opsi
    (den, b) harus kompatibel satu B populasi), fb+missed
    eligible (atau batas bawahnya dari ESS) > N, support
    mustahil, metrik hadir dengan denominator 0 (termasuk
    denominator persis 0 dari distinct/kelas/min support
    label 0 berdampingan metrik label/prob walau
    denominator+ESS hilang — ronde 9), lower95 >
    titik, exact = 1 iff macro = 1 dan batas defisit
    1-macro >= 2(1-exact)/kelas sejati (kelas pred-only
    memperketatnya), upper95 < estimasi fb atau di bawah
    lantai Wilson-nya (tanpa estimasi: lantai estimasi 0
    z^2/(ESS+z^2); tanpa ESS: ESS dikap denominator, atau
    n dikurangi batas bawah missed disjoint), ECE >
    sqrt(Brier), Brier tepat 0 dengan nilai prob berbeda
    > 2 atau tidak cocok jumlah outcome yang hadir
    (prob = outcome tiap record, jadi prob hanya {0, 1}),
    bukti
    canary API mustahil (terdeteksi segmen di luar batas
    diskret dua sisi dari min support+min recall kelas).
    Di cap 600 tanpa graduate = STOP_NO_GRADUATION;
    600 < N <= 10**18 = CAP_EXCEEDED; N di atas cap int
    in-process 10**18 (ronde 10) = InputError bersih —
    pola cap yang sama dengan angka/seed/epoch/k-n Wilson,
    bukan crash batas digit int->str di reasons."""
    n = _int_in(n, 0, MAX_INPROCESS_INT)
    if n is None:
        raise InputError(
            f"n shadow: harus int dalam [0, {MAX_INPROCESS_INT}]")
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
                f"canary_segment_n: harus int dalam "
                f"[0, {MAX_RECORDS}]")
    if canary_recall is not None and canary_segment_n == 0:
        raise InputError(
            "canary_recall hadir tetapi canary_segment_n=0 "
            "(kontradiksi)")
    canary_min_class_recall = None \
        if canary_min_class_recall is None else _prob(
            canary_min_class_recall, "canary_min_class_recall")
    for nama_bool, nilai_bool in (
            ("canary_labeled", canary_labeled),
            ("canary_epoch_present", canary_epoch_present)):
        if nilai_bool is not None \
                and not _is(nilai_bool, bool):
            raise InputError(f"{nama_bool}: harus bool")
    if canary_segment_n is None and any(
            v is not None for v in (
                canary_recall, canary_labeled,
                canary_epoch_present, canary_class_count,
                canary_min_class_support,
                canary_min_class_recall)):
        raise InputError(
            "bukti canary parsial tanpa canary_segment_n "
            "(kontradiksi: nyatakan segmen beserta label/"
            "epoch/support/recall per kelas, atau tidak "
            "sama sekali)")
    if canary_class_count is not None:
        canary_class_count = _int_in(
            canary_class_count, 0, len(TEMPLATE_CLASSES))
        if canary_class_count is None:
            raise InputError(
                f"canary_class_count: harus int dalam "
                f"[0, {len(TEMPLATE_CLASSES)}]")
    if canary_min_class_support is not None:
        canary_min_class_support = _int_in(
            canary_min_class_support, 0, MAX_INPROCESS_INT)
        if canary_min_class_support is None or (
                canary_segment_n is not None
                and canary_min_class_support
                > canary_segment_n):
            raise InputError(
                "canary_min_class_support: harus int dalam "
                "[0, canary_segment_n]")
    if canary_segment_n:
        # Recall segmen x n = jumlah terdeteksi bulat.
        if canary_recall is not None and abs(
                canary_recall * canary_segment_n
                - round(canary_recall * canary_segment_n)) \
                > 1e-6:
            raise InputError(
                "canary_recall segmen tidak layak: recall x "
                "segment_n bukan bilangan bulat terdeteksi")
        if canary_class_count is not None \
                and canary_min_class_support is not None \
                and canary_class_count \
                * canary_min_class_support > canary_segment_n:
            raise InputError(
                "support canary mustahil: kelas x support "
                "terkecil > segment_n (kontradiksi)")
        if canary_min_class_recall is not None \
                and canary_recall is not None \
                and canary_min_class_recall \
                > canary_recall + 1e-12:
            raise InputError(
                "canary_min_class_recall > recall segmen "
                "(kontradiksi: minimum per kelas tidak bisa "
                "melebihi rata-rata berbobot segmen)")
        # Cek silang API segmen vs kelas minimum (agregat
        # computed selalu lolos; angka API bebas tidak):
        # min support/recall dihitung atas KEEMPAT kelas
        # template, jadi kelas absen (class_count < 4) berarti
        # min support = min recall = 0, dan 4 kelas berarti
        # min support >= 1. Support > 0 atau recall min > 0
        # mengimplikasikan 4 kelas hadir.
        n_kelas = len(TEMPLATE_CLASSES)
        if canary_class_count is not None \
                and canary_class_count < n_kelas:
            if canary_min_class_support not in (None, 0) \
                    or canary_min_class_recall not in (None, 0.0):
                raise InputError(
                    "bukti canary mustahil: class_count < 4 "
                    "berarti kelas template absen, jadi min "
                    "support dan min recall atas 4 kelas harus "
                    "0 (kontradiksi)")
        kelas_penuh = canary_class_count == n_kelas \
            or (canary_min_class_support or 0) > 0 \
            or (canary_min_class_recall or 0.0) > 0
        if kelas_penuh and canary_min_class_support == 0:
            raise InputError(
                "bukti canary mustahil: 4 kelas hadir tetapi "
                "min support 0 (kontradiksi)")
        if kelas_penuh and canary_min_class_support \
                and n_kelas * canary_min_class_support \
                > canary_segment_n:
            raise InputError(
                "support canary mustahil: 4 kelas x support "
                "terkecil > segment_n (kontradiksi)")
        if kelas_penuh and canary_min_class_recall is not None \
                and canary_recall is not None:
            # Kelas recall-minimum supportnya >= min support
            # (atau >= 1): yang meleset di kelas itu saja
            # membatasi recall segmen dari atas. Segmen recall
            # 1 dengan min recall 0,8 mustahil.
            s_min = canary_min_class_support or 1
            batas_segmen = 1.0 - s_min * (
                1.0 - canary_min_class_recall) \
                / canary_segment_n
            if canary_recall > batas_segmen + 1e-9:
                raise InputError(
                    "bukti canary mustahil: recall segmen "
                    f"{canary_recall} melebihi batas "
                    f"{batas_segmen} dari min recall kelas "
                    f"{canary_min_class_recall} pada support "
                    f">= {s_min} dari {canary_segment_n} "
                    "(kontradiksi)")
            # Granularitas min recall: k/t untuk support t
            # kelas itu, s_min <= t <= segment_n - 3*s_min.
            t_maks = canary_segment_n - 3 * s_min
            if s_min <= t_maks <= s_min + 10000 and not any(
                    abs(canary_min_class_recall * t
                        - round(canary_min_class_recall * t))
                    <= t * METRIC_MATCH_TOL
                    for t in range(s_min, t_maks + 1)):
                raise InputError(
                    "canary_min_class_recall tidak layak "
                    "granularitas support kelasnya "
                    "(kontradiksi)")
        if kelas_penuh \
                and canary_min_class_recall is not None:
            # Batas DISKRET dua sisi jumlah terdeteksi segmen
            # (ronde 6 EGM5): batas bawah dari pembulatan
            # ceil per kelas — segmen 5/min support 1/min
            # recall 0,5 memaksa terdeteksi >= 4 (recall
            # segmen >= 0,8), jadi recall segmen 0,6 yang
            # lolos cek min <= segmen tetap mustahil — dan
            # batas atas dari missed kelas minimum terkecil
            # yang terwujud. Berlaku juga tanpa recall segmen:
            # min recall yang tidak terwujud k/t mana pun
            # ditolak di sini.
            det_min, det_maks = _canary_segment_bounds(
                canary_segment_n, canary_min_class_support,
                canary_min_class_recall)
            if canary_recall is not None:
                terdeteksi = round(
                    canary_recall * canary_segment_n)
                if terdeteksi < det_min \
                        or terdeteksi > det_maks:
                    raise InputError(
                        "bukti canary mustahil: terdeteksi "
                        f"segmen {terdeteksi} di luar batas "
                        f"diskret [{det_min}, {det_maks}] dari "
                        "min support "
                        f"{canary_min_class_support} + min "
                        f"recall {canary_min_class_recall} pada "
                        f"segment_n {canary_segment_n} "
                        "(kontradiksi)")
    elif canary_segment_n == 0 and (
            (canary_class_count or 0) > 0
            or (canary_min_class_recall or 0.0) > 0):
        raise InputError(
            "bukti canary mustahil: segment_n=0 tetapi "
            "class_count/min recall positif (kontradiksi)")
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
    # Cek silang metrics-only (records selalu lolos karena
    # dihitung dari record yang sama): fb dan missed eligible
    # disjoint (bersih vs kritis), jadi jumlahnya <= N —
    # termasuk batas bawah eligible dari ESS (eligible >=
    # ceil(ESS)) bila denominator tidak dinyatakan.
    def _eligible_lb(den, ess):
        lb = den or 0
        if ess is not None:
            lb = max(lb, math.ceil(ess - 1e-9))
        return lb
    if _eligible_lb(fb_eligible_n, fb_ess) \
            + _eligible_lb(missed_eligible_n, missed_ess) > n:
        raise InputError(
            "fb_eligible + missed_eligible melebihi n "
            f"({_echo(fb_eligible_n)}+{_echo(missed_eligible_n)} "
            f"> {_echo(n)}; "
            "kasus bersih vs kritis disjoint, kontradiksi)")
    subsets_ess = (
        (fb_ess, fb_eligible_n, "fb_ess"),
        (missed_ess, missed_eligible_n, "missed_ess"),
        (label_ess, label_n, "label_ess"),
        (prob_ess, prob_n, "prob_ess"))
    for ess_v, den_v, nama_ess in subsets_ess:
        _ess_feasible(ess_v, den_v, nama_ess)
    # ESS gabungan satu populasi + granularitas estimasi.
    kandidat_b = _joint_ess_candidates(
        n, [(nama, den, ess) for ess, den, nama in subsets_ess])
    uniform_all = n > 0 and any(
        den == n and ess is not None
        and abs(ess - n) <= METRIC_MATCH_TOL
        for ess, den, _ in subsets_ess)
    if uniform_all:
        # Semua record sebobot: ESS subset tanpa denominator
        # pun harus bulat (= denominatornya).
        for ess_v, den_v, nama_ess in subsets_ess:
            if ess_v is not None and den_v is None and abs(
                    ess_v - round(ess_v)) > METRIC_MATCH_TOL:
                raise InputError(
                    "ESS gabungan mustahil: populasi seragam "
                    f"(subset menutupi n={_echo(n)} dengan "
                    f"ESS = n) tetapi {nama_ess}={ess_v} bukan "
                    "bilangan bulat denominator (kontradiksi)")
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
            "label support mustahil: kelas x support terkecil "
            f"> label_n={_echo(label_n)} (kontradiksi)")
    if prob_min_outcome_support is not None and prob_n is not None \
            and 2 * prob_min_outcome_support > prob_n:
        raise InputError(
            "prob outcome support mustahil: 2 x support terkecil "
            f"> prob_n={_echo(prob_n)} (kontradiksi)")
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
                f"{nama_metrik} hadir tetapi {nama_den}=0 "
                "(kontradiksi: metrik tanpa denominator)")
    if macro_f1_lower95 is not None and macro_f1 is not None \
            and macro_f1_lower95 > macro_f1 + 1e-12:
        raise InputError(
            f"macro_f1_lower95={macro_f1_lower95} > titik "
            f"macro_f1={macro_f1} (kontradiksi)")
    # Exact vs macro-F1 record yang sama: exact = 1 iff
    # macro = 1 (satu error saja membuat dua kelas F1 < 1;
    # macro 1 berarti semua kelas sempurna). Batas defisit:
    # tiap error berbobot w dari kelas i ke j menyumbang
    # w(1/S_i + 1/S_j) ke jumlah defisit kelas, S = support
    # sejati+prediksi, dan S_i+S_j <= 2W sehingga sumbangannya
    # >= 2w/W; total defisit kelas >= 2(1-exact), jadi
    # 1-macro >= 2(1-exact)/C_macro. Kelas pred-only q
    # (defisit 1 tiap kelas) memperketat: 1-macro >=
    # min_q max(2(1-exact), q)/(C_sejati+q), q = 0,1,2 cukup
    # (q lebih besar tidak pernah lebih kecil). Exact 0,85 +
    # macro 0,92 pada 2 kelas: defisit 0,08 < 0,15 mustahil.
    if exact is not None and macro_f1 is not None and (
            (exact >= 1.0 - 1e-12)
            != (macro_f1 >= 1.0 - 1e-12)):
        raise InputError(
            f"exact={exact} vs macro_f1={macro_f1} mustahil: "
            "exact = 1 iff macro-F1 = 1 pada record yang sama "
            "(kontradiksi)")
    if exact is not None and exact < 1.0 - 1e-12 \
            and macro_f1_lower95 is not None \
            and macro_f1_lower95 >= 1.0 - 1e-12:
        raise InputError(
            "macro_f1_lower95 = 1 tetapi exact < 1 mustahil: "
            "titik macro >= lower95 = 1 berarti exact = 1 "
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
                    f"exact={exact} pada "
                    f"{label_class_count} kelas sejati "
                    f"mustahil: defisit macro "
                    f"{1.0 - nilai_macro} < batas defisit "
                    f"{batas_defisit} = min_q max(2(1-exact),"
                    "q)/(kelas+q) (kontradiksi)")
    if fb_upper95 is not None and fb_estimate is not None \
            and fb_upper95 < fb_estimate - 1e-12:
        raise InputError(
            f"fb_upper95={fb_upper95} < fb_estimate={fb_estimate} "
            "(kontradiksi)")
    if fb_upper95 is not None:
        # Lantai Wilson CI terdaftar modul ini: upper95
        # computed = max(estimasi + z*se, Wilson hi(estimasi,
        # ESS)), dan Wilson hi naik terhadap estimasi serta
        # turun terhadap ESS. Menghilangkan fb_estimate tidak
        # menghindar (ronde 7 EGM6): estimasi >= 0, jadi lantai
        # tanpa estimasi adalah lantai estimasi 0,
        # z^2/(ESS+z^2) (ESS 100: 0,0370 — upper95 0,01 tanpa
        # estimasi mustahil, bukan GRADUATE). Menghilangkan
        # fb_ess pun tidak: ESS <= denominator, dan tanpa
        # denominator ESS <= n dikurangi batas bawah missed
        # disjoint (denominator/ceil ESS/1 bila metriknya
        # hadir), jadi kap ESS itu memberi lantai terlemah
        # yang tetap perlu.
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
            asal_cap = (f"n-batas bawah missed={ess_cap} "
                        "(kap ESS)")
        est_lantai = fb_estimate if fb_estimate is not None \
            else 0.0
        _, wilson_hi = wilson_ci(est_lantai * ess_cap, ess_cap)
        if fb_upper95 < wilson_hi - 1e-9:
            raise InputError(
                f"fb_upper95={fb_upper95} di bawah lantai "
                f"Wilson {wilson_hi} untuk fb_estimate="
                f"{fb_estimate} pada {asal_cap} "
                "(kontradiksi: lantai tanpa estimasi adalah "
                "lantai estimasi 0)")
    if ece is not None and brier is not None \
            and ece > math.sqrt(brier) + 1e-9:
        raise InputError(
            f"ece={ece} > sqrt(brier)={math.sqrt(brier)} "
            "(kontradiksi: ECE record yang sama tidak bisa "
            "melebihi akar Brier-nya)")
    if brier == 0.0 and prob_distinct_count is not None:
        # Brier tepat 0 (ronde 7 EGM6): tiap suku berbobot
        # (p-y)^2 = 0, jadi prob = outcome di tiap record dan
        # nilai prob hanya {0, 1} — distinct > 2 mustahil.
        # Jumlahnya persis jumlah outcome yang hadir: kedua
        # outcome hadir (support terkecil > 0) memaksa
        # distinct = 2, satu outcome absen (support 0)
        # memaksa distinct = 1. Distinct 0 + Brier/ECE hadir
        # ditolak cek opsi subset di bawah (ronde 9:
        # prob_exact_den=0 < prob_lb=1 dari metriknya).
        # Brier kecil > 0 tidak kena: prob dekat 0/1 dengan
        # nilai ketiga memberi Brier mungil yang sah.
        if prob_distinct_count > 2:
            raise InputError(
                f"brier=0 tetapi prob_distinct_count="
                f"{prob_distinct_count} > 2 mustahil: Brier 0 "
                "berarti prob = outcome tiap record, nilai "
                "prob hanya {0, 1} (kontradiksi)")
        if prob_min_outcome_support:
            if prob_distinct_count != 2:
                raise InputError(
                    f"brier=0 + kedua outcome hadir "
                    f"(prob_min_outcome_support="
                    f"{prob_min_outcome_support}) tetapi "
                    f"prob_distinct_count="
                    f"{prob_distinct_count} != 2 mustahil: "
                    "prob = outcome berarti nilai {0, 1} "
                    "keduanya muncul (kontradiksi)")
        elif prob_min_outcome_support == 0 \
                and prob_distinct_count != 1:
            raise InputError(
                f"brier=0 + satu outcome absen "
                f"(prob_min_outcome_support=0) tetapi "
                f"prob_distinct_count={prob_distinct_count} "
                "!= 1 mustahil: prob = outcome tunggal yang "
                "hadir (kontradiksi)")
    # Opsi subset gabungan (ronde 6 EGM5): denominator hilang
    # diturunkan dari ESS+n — ceil(ESS) <= den <=
    # min(n, floor(9*ESS/5)) — lalu opsi (den, b) tersaring
    # ESS persis + batas bawah/persis support + granularitas
    # estimasi harus kompatibel dengan satu B populasi yang
    # sama (fb/missed disjoint kedua kolam). Menghilangkan
    # denominator/ESS tidak lagi menghindar dari cek
    # support/ESS/granularitas/gabungan yang mustahil.
    if label_class_count and label_min_class_support == 0:
        raise InputError(
            "label support mustahil: kelas sejati hadir tetapi "
            "support kelas terkecil 0 (kontradiksi)")
    if label_class_count == 0 \
            and (label_min_class_support or 0) > 0:
        raise InputError(
            "label support mustahil: 0 kelas tetapi support "
            "kelas terkecil positif (kontradiksi)")
    if prob_distinct_count == 0 \
            and (prob_min_outcome_support or 0) > 0:
        raise InputError(
            "prob support mustahil: 0 nilai prob tetapi "
            "support outcome positif (kontradiksi)")
    label_lb = max(
        label_class_count or 0,
        label_min_class_support or 0,
        (label_class_count * label_min_class_support
         if label_class_count is not None
         and label_min_class_support is not None else 0),
        1 if (macro_f1 is not None
              or macro_f1_lower95 is not None
              or exact is not None) else 0)
    # Min support label 0 berarti tidak ada record label
    # (computed: kosong -> min 0, tak kosong -> min >= 1
    # atas kelas sejati), jadi denominator persis 0 seperti
    # kelas 0 (ronde 9 analog sekelas): min 0 berdampingan
    # metrik label/label_n/ESS positif ditolak cek opsi
    # subset, min 0 sendirian sah (subset kosong).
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
    # HALT (ronde 8 EGM7): ESS hilang tidak menghindar bila
    # denominator/granularitas/opsi gabungan membuktikan
    # ESS >= HALT_MIN_ESS (_ess_halt_terbukti). Hanya di
    # checkpoint: di luar itu halt_reasons memang dibuang dan
    # enumerasi opsi tidak perlu dijalankan untuk n raksasa.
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
        # Toleransi 1e-12: metrik computed di batas persis
        # (mis. ECE 0.050000000000000044 dari float) tetap
        # inklusif sesuai desain.
        "macro_f1_lower95>=0.88": (None if macro_f1_lower95 is None
                                   else macro_f1_lower95
                                   >= GRAD_MACRO_F1_LOWER95 - 1e-12),
        # lower95 tanpa titik tidak terverifikasi silang.
        "macro_f1_titik_hadir": (
            None if macro_f1_lower95 is None
            else macro_f1 is not None),
        "exact>=0.85": (None if exact is None
                        else exact >= GRAD_EXACT - 1e-12),
        "ece<=0.05": (None if ece is None
                      else ece <= GRAD_ECE + 1e-12),
        "brier<=0.10": (None if brier is None
                        else brier <= GRAD_BRIER + 1e-12),
        # Canary gate hanya bila outcomes diberikan; tanpa
        # outcomes kriteria ini True dan dinyatakan di reasons
        # doc — ketiadaan bukti canary bukan bukti recall.
        # Bila outcomes ada, SEMUA wajib: berlabel kelas+epoch,
        # segmen 20..K, recall segmen, 4 kelas support+recall.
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
            f"N={n} melewati cap {SHADOW_CAP} desain terdaftar"]
    elif not checkpoint:
        status, reasons = "CONTINUE", [
            f"N={n} bukan checkpoint (tiap {CHECKPOINT_EVERY}, "
            f"cap {SHADOW_CAP}); keputusan hanya di checkpoint"]
    elif halt_reasons:
        status, reasons = "HALT", halt_reasons
    elif grad_ok:
        status, reasons = "GRADUATE", [
            "semua kriteria graduation terpenuhi di checkpoint "
            "(termasuk bukti HALT + ESS/support + gerbang canary)"]
    elif n >= SHADOW_CAP:
        status, reasons = "STOP_NO_GRADUATION", [
            "cap tercapai tanpa memenuhi kriteria graduation"]
    else:
        status, reasons = "CONTINUE", [
            "checkpoint tanpa halt; kriteria graduation belum "
            "terpenuhi/belum dinilai"]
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
    """Hitung metrik shadow IPW dari record sampel terpilih.
    Tiap record: {edge: bool, pi?/weight? (bila diberikan harus
    cocok desain terdaftar), false_blocker: bool|null,
    missed_critical: bool|null, y_true?+y_pred?, prob?+outcome?}.
    false_blocker hanya terdefinisi untuk kasus benar-benar
    bersih dan missed_critical hanya untuk kasus benar-benar
    kritis — null = tidak eligible, dikeluarkan dari estimator
    itu, dan keduanya non-null pada record yang sama DITOLAK
    (satu kasus tidak bisa bersih sekaligus kritis; tanpa ini
    300 record yang sama mengisi kedua denominator). id +
    content_hash opsional berpasangan mengikat record ke isi
    item terseleksi (duplikat ditolak; binding semua-atau-
    tidak — binding parsial membiarkan record tak terikat
    ditukar bebas). SEMUA metrik (fb,
    missed, exact, macro-F1 titik, Brier, ECE) berbobot 1/pi;
    denominator + ESS + support anti-degenerat tiap metrik
    dilaporkan eksplisit untuk gerbang graduation."""
    records = _normalize_data(records)
    if not _is(records, list) \
            or list.__len__(records) > MAX_RECORDS:
        raise InputError("shadow records: harus list")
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
                f"shadow records[{j}]: id dan content_hash "
                "berpasangan (id tanpa ikatan isi bisa di-grind)")
        if "id" in r:
            r["id"] = _str_bersih(r["id"],
                                  f"shadow records[{j}].id")
            ch = _content_hash_canon(
                r["content_hash"],
                f"shadow records[{j}].content_hash")
            if r["id"] in seen_id or ch in seen_hash:
                raise InputError(
                    "shadow records: id/content_hash duplikat")
            seen_id.add(r["id"])
            seen_hash.add(ch)
            n_bound += 1
        if "edge" not in r:
            raise InputError(f"shadow records[{j}]: edge wajib")
        pi = inclusion_probability(r["edge"])
        pi_p = _num_plain(r["pi"]) if "pi" in r else None
        if "pi" in r and (pi_p is None
                          or abs(float(pi_p) - pi) > 1e-12):
            raise InputError(
                f"shadow records[{j}].pi: {_echo(r['pi'])} tidak cocok "
                f"desain terdaftar pi={pi} untuk edge={r['edge']}")
        weight = 1.0 / pi
        w_p = _num_plain(r["weight"]) if "weight" in r else None
        if "weight" in r and (w_p is None
                              or abs(float(w_p) - weight) > 1e-9):
            raise InputError(
                f"shadow records[{j}].weight: {_echo(r['weight'])} tidak "
                f"cocok 1/pi={weight} desain terdaftar")
        if r.get("false_blocker") is not None \
                and r.get("missed_critical") is not None:
            raise InputError(
                f"shadow records[{j}]: false_blocker dan "
                "missed_critical tidak boleh keduanya non-null "
                "(kasus bersih vs kritis saling eksklusif)")
        for field, pairs in (("false_blocker", fb_pairs),
                             ("missed_critical", mc_pairs)):
            v = r.get(field)
            if v is None:
                continue
            if not _is(v, bool):
                raise InputError(
                    f"shadow records[{j}].{field}: harus bool atau null")
            pairs.append((weight, v))
        if ("y_true" in r) != ("y_pred" in r):
            raise InputError(
                f"shadow records[{j}]: y_true dan y_pred berpasangan")
        if "y_true" in r:
            label_triples.append((weight, r["y_true"], r["y_pred"]))
        if ("prob" in r) != ("outcome" in r):
            raise InputError(
                f"shadow records[{j}]: prob dan outcome berpasangan")
        if "prob" in r:
            prob_triples.append((weight, r["prob"], r["outcome"]))
    if 0 < n_bound < len(records):
        raise InputError(
            "shadow records: binding id+content_hash parsial "
            f"({n_bound}/{len(records)} terikat) ditolak; "
            "ikat semua record ke isi item atau tidak sama "
            "sekali")
    fb = ipw_estimate(fb_pairs)
    mc = ipw_estimate(mc_pairs)
    lab = weighted_label_metrics(label_triples)
    prob = weighted_brier_ece(prob_triples)
    # Support prob anti-degenerat dari triples tervalidasi
    # (weighted_brier_ece sudah memvalidasi prob/outcome).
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
            f"{HMAC_ENV}: env ada tetapi kosong (kunci kosong "
            "bukan kunci; hapus env atau isi kunci 32..128 "
            "byte)")
    if _ada_surrogate(key):
        raise InputError(
            f"{HMAC_ENV}: nilai env bukan UTF-8 bersih "
            "(surrogateescape); perbaiki env, kunci tidak dipakai")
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
            "rolling_scope": "segmen epoch rotasi terakhir, "
                             "berlabel kelas; epoch monoton "
                             "tak-turun",
            "seed_policy": {
                "canary_seed": "hex >= 32 char (>= 128 bit), "
                               "rahasia, terpisah dari shadow_seed",
                "shadow_seed": "bukan rahasia, wajib berbeda "
                               "dari canary_seed",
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
                    "berlabel kelas+epoch, segmen "
                    f"{CANARY_GRAD_MIN_SEGMENT_N}.."
                    f"{CANARY_GRAD_MAX_SEGMENT_N}, recall "
                    "segmen >= 0.80, 4 kelas support >= "
                    f"{CANARY_GRAD_MIN_CLASS_SUPPORT} + "
                    "recall per kelas >= 0.80",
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
            "selection_binding": "SHA-256 seed+pi+populasi "
                                 "(id, edge, content_hash); "
                                 "catat sebelum outcome diketahui",
            "edge_declaration": "self-declared pemanggil, "
                                "dibekukan binding, tidak "
                                "dibuktikan modul",
        },
    }


def build_plan(data, key=None):
    """Rencana terdaftar dari input plan. canary_seed (rahasia,
    hex >= 128 bit) dan shadow_seed (bukan rahasia) terpisah dan
    wajib berbeda; shadow_seed wajib bila shadow_items ada.
    Kunci lama 'seed' tunggal ditolak (tak dikenal). Output
    agregat saja: hitungan kelas canary (bukan isi/lokus),
    keputusan rotasi, commitment, desain + seleksi shadow.
    Nilai seed tidak pernah dicetak."""
    if key is not None:
        key = _check_hmac_key(key)
    data = _check_keys(
        _normalize_data(data),
        ("canary_seed", "shadow_seed", "pool_version",
         "canary_count", "injections_since_rotation",
         "days_since_rotation", "shadow_items"), "plan")
    for wajib in ("canary_seed", "pool_version"):
        if wajib not in data:
            raise InputError(f"plan: {wajib} wajib")
    canary_seed_c = _canary_seed_canon(data["canary_seed"])
    pool_version = _str_bersih(data["pool_version"], "pool_version",
                               maks=128)
    shadow_seed_c = None
    if "shadow_seed" in data:
        shadow_seed_c = _seed_canon(data["shadow_seed"])
        _check_seed_separation(canary_seed_c, shadow_seed_c)
    if "shadow_items" in data and shadow_seed_c is None:
        raise InputError(
            "plan: shadow_seed wajib bila shadow_items diberikan "
            "(tidak memakai canary_seed untuk seleksi shadow)")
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
                "plan: injections_since_rotation dan "
                "days_since_rotation harus berpasangan")
        hasil["rotation"] = rotation_decision(
            data["injections_since_rotation"],
            data["days_since_rotation"])
    warnings = []
    if count > ROTATION_K_INJECTIONS:
        warnings.append(
            f"canary_count={count} melebihi K rotasi "
            f"{ROTATION_K_INJECTIONS}: satu seed tidak boleh "
            "menghasilkan/menyisipkan lebih dari K canary "
            "sebelum rotasi")
    inj = data.get("injections_since_rotation")
    if _is_int(inj) and inj + count > ROTATION_K_INJECTIONS:
        warnings.append(
            f"injections_since_rotation ({inj}) + canary_count "
            f"({count}) melewati K rotasi "
            f"{ROTATION_K_INJECTIONS}: rotasi seed jatuh tempo "
            "di tengah rencana ini")
    if "shadow_items" in data:
        if not _is(data["shadow_items"], list):
            raise InputError("plan.shadow_items: harus list")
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
            "edge self-declared dan shadow_seed bisa di-grind "
            "sebelum binding dicatat: daftarkan seed + aturan "
            "edge + binding ini SEBELUM outcome diketahui; "
            "binding hanya membuat perubahan sesudahnya "
            "terdeteksi")
        if not content_bound:
            warnings.append(
                "shadow_items tanpa content_hash: seleksi "
                "dikunci id, id bisa di-grind/diganti nama; "
                "beri content_hash SHA-256 isi tiap item agar "
                "seleksi terikat isi")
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
    """Metrik eksplisit vs hasil hitung record: yang kosong
    diisi computed; yang hadir wajib cocok computed (tol
    METRIC_MATCH_TOL) — override kontradiktif ditolak. Yang
    cocok dalam toleransi pun TIDAK dipakai untuk keputusan:
    nilai computed yang menang, supaya selisih toleransi tidak
    bisa menggeser metrik melewati ambang gerbang. Metrik
    hadir padahal denominator computed 0 juga kontradiksi."""
    if supplied is None:
        return computed_value
    nilai = _prob(supplied, f"evaluate.shadow.metrics.{nama}")
    if ada_records:
        if computed_value is None:
            raise InputError(
                f"evaluate.shadow.metrics.{nama}={nilai} hadir "
                "tetapi records tidak punya denominator untuk "
                "metrik itu (kontradiksi)")
        if abs(nilai - computed_value) > METRIC_MATCH_TOL:
            raise InputError(
                f"evaluate.shadow.metrics.{nama}={nilai} "
                f"bertentangan dengan hasil hitung records "
                f"{computed_value} (override kontradiktif "
                "ditolak; kosongkan field agar computed dipakai)")
        return computed_value
    return nilai


def build_evaluate(data, key=None, hmac_key_unused=False):
    """Evaluasi agregat: bagian canary dan/atau shadow. Metrik
    shadow eksplisit (metrics, wajib objek bila hadir) hanya
    mengisi field yang tidak bisa dihitung records (terutama
    macro_f1_lower95); bila records ada, keputusan memakai
    nilai computed (override dalam toleransi tidak dipakai),
    denominator/support sama persis, ESS cocok toleransi.
    Tanpa records, ESS + support wajib dinyatakan di metrics
    agar bisa graduate/halt. Bila outcome canary diberikan,
    gerbang recall canary ikut keputusan shadow. Kunci HMAC
    yang diberikan tetapi tidak menghasilkan commitment
    dilaporkan sebagai warning, bukan diam-diam diabaikan.
    hmac_key_unused wajib bool persis (ronde 12: subclass
    int/str/list yang __bool__-nya meledak dulu crash di
    cek warning; int/str/list truthy lain juga ditolak,
    sama seperti parameter bool lain modul ini)."""
    if not _is(hmac_key_unused, bool):
        raise InputError("hmac_key_unused: harus bool")
    if key is not None:
        key = _check_hmac_key(key)
    data = _check_keys(_normalize_data(data),
                       ("canary", "shadow"), "evaluate")
    if "canary" not in data and "shadow" not in data:
        raise InputError("evaluate: perlu bagian canary dan/atau shadow")
    hasil = {"schema": SCHEMA, "kind": "evaluate"}
    if "canary" in data:
        c = _check_keys(data["canary"],
                        ("pool_version", "canary_seed", "outcomes",
                         "window", "injections_since_rotation",
                         "days_since_rotation"), "evaluate.canary")
        if "outcomes" not in c:
            raise InputError("evaluate.canary: outcomes wajib")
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
                "evaluate.shadow: perlu records dan/atau metrics")
        computed = None
        if "records" in s:
            computed = shadow_metrics_from_records(s["records"])
        if "metrics" in s and not _is(s["metrics"], dict):
            raise InputError(
                "evaluate.shadow.metrics: harus objek JSON")
        # Tanpa truthiness (ronde 12): `s.get("metrics")
        # or {}` memanggil __bool__/__len__ dict subclass
        # berkunci non-string yang dulu lolos normalisasi
        # apa adanya, crash sebelum _check_keys sempat
        # menolak kunci non-string-nya dengan InputError.
        metrics = s["metrics"] if "metrics" in s else {}
        metrics = _check_keys(metrics, _METRICS_KEYS,
                              "evaluate.shadow.metrics")
        n = metrics.get("n")
        if n is not None:
            # Int polos tanpa cap di sini (cap ditegakkan
            # shadow_decision); subclass/tipe lain ditolak.
            n = _plain_int(n) if _is_int(n) else None
            if n is None or n < 0:
                raise InputError(
                    "evaluate.shadow.metrics.n: harus int >= 0")
        if computed is not None:
            if n is not None and n != computed["n_records"]:
                raise InputError(
                    f"evaluate.shadow: metrics.n={_echo(n)} tidak cocok "
                    f"jumlah records {computed['n_records']}")
            n = computed["n_records"]
        if n is None:
            raise InputError("evaluate.shadow: n wajib (metrics.n)")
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
                        "harus int >= 0")
            if ada_records:
                computed_den = computed["denominators"][dk]
                if supplied_den is not None \
                        and supplied_den != computed_den:
                    raise InputError(
                        f"evaluate.shadow.metrics.{dk}="
                        f"{_echo(supplied_den)} bertentangan dengan "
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
                        f"evaluate.shadow.metrics.{ek}: harus "
                        "angka >= 0")
            if ada_records:
                computed_ess = computed["denominators"][ek]
                if supplied_ess is not None and abs(
                        float(supplied_ess) - computed_ess) \
                        > METRIC_MATCH_TOL:
                    raise InputError(
                        f"evaluate.shadow.metrics.{ek}="
                        f"{supplied_ess} bertentangan dengan ESS "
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
                        "harus int >= 0")
            if ada_records:
                computed_sup = computed["support"][sk]
                if supplied_sup is not None \
                        and supplied_sup != computed_sup:
                    raise InputError(
                        f"evaluate.shadow.metrics.{sk}="
                        f"{_echo(supplied_sup)} bertentangan dengan "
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
                    "evaluate.shadow.metrics.macro_f1_lower95 hadir "
                    "tetapi records tidak punya label "
                    "(kontradiksi)")
            if macro_point is not None \
                    and macro_lower > macro_point + 1e-12:
                raise InputError(
                    f"evaluate.shadow.metrics.macro_f1_lower95="
                    f"{macro_lower} > titik macro_f1 "
                    f"{macro_point} (kontradiksi)")
        canary_recall = canary_segment_n = None
        canary_rolling_recall = None
        canary_labeled = canary_epoch_present = None
        canary_class_count = canary_min_support = None
        canary_min_recall = None
        if "canary" in hasil:
            agg_c = hasil["canary"]
            canary_segment_n = agg_c["segment_n"]
            # Gerbang memakai recall SEGMEN epoch terakhir,
            # bukan rolling window 50 (segmen 100: rolling 1
            # bisa menyembunyikan recall segmen 0,5).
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
            f"kunci HMAC ({HMAC_ENV}) ada/diberikan tetapi "
            "tidak dipakai: commitment butuh canary.pool_version "
            "+ canary.canary_seed")
    hasil["warnings"] = warnings
    return hasil


def _scan_json_bersih(data):
    """Pindai iteratif (tanpa rekursi) hasil parse: kedalaman
    > MAX_JSON_DEPTH, list > MAX_JSON_LIST, dict >
    MAX_JSON_DICT_KEYS kunci, total node > MAX_JSON_NODES,
    surrogate Unicode di kunci/nilai mana pun (termasuk field
    yang nanti diabaikan), dan float tak-finite = input rusak.
    Lebar diperiksa SEBELUM anak-anaknya dimasukkan stack, dan
    stack hanya memuat iterator per level (memori O(depth)),
    jadi list/dict selebar jutaan elemen ditolak O(1) di level
    itu, bukan diamplifikasi jadi jutaan tuple stack. Mencegah
    RecursionError/UnicodeEncodeError bocor sebagai traceback
    exit 1 di hilir."""
    nodes = 0
    # Frame: (iterator anak, depth anak). Root sebagai anak
    # tunggal frame awal.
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
                f"input: total node JSON melebihi "
                f"{MAX_JSON_NODES}")
        if depth > MAX_JSON_DEPTH:
            raise InputError(
                f"input: nesting JSON melebihi {MAX_JSON_DEPTH} level")
        if _is(node, dict):
            # Metode kelas dasar (ronde 13): hasil parse
            # JSON memang polos, tetapi node subclass GA
            # yang masuk jalur ini tidak boleh crash di
            # .values()/len/iterasi atribut instance.
            if dict.__len__(node) > MAX_JSON_DICT_KEYS:
                raise InputError(
                    f"input: objek JSON melebihi "
                    f"{MAX_JSON_DICT_KEYS} kunci")
            for k in dict.__iter__(node):
                if not _is(k, str) or _ada_surrogate(k):
                    raise InputError(
                        "input: kunci JSON mengandung surrogate "
                        "Unicode")
            nodes += dict.__len__(node)
            stack.append((iter(dict.values(node)), depth + 1))
        elif _is(node, list):
            if list.__len__(node) > MAX_JSON_LIST:
                raise InputError(
                    f"input: list JSON melebihi {MAX_JSON_LIST} "
                    "elemen (list sah terbesar outcomes/records/"
                    "shadow_items)")
            stack.append((list.__iter__(node), depth + 1))
        elif _is(node, str):
            if _ada_surrogate(node):
                raise InputError(
                    "input: string mengandung surrogate Unicode")
        elif _is(node, float) \
                and not math.isfinite(_plain_float(node)):
            raise InputError("input: angka JSON tak-finite")


def _load_json_input(path):
    """Baca JSON dari berkas atau stdin ('-'). Kunci duplikat di
    level mana pun, NaN/Infinity/angka meluap (1e999, int
    raksasa), surrogate, nesting dalam, non-UTF8, dan JSON
    bukan objek = rusak (exit 2, tanpa traceback)."""
    if _is(path, str):
        try:
            path = _plain_str(path)
        except Exception:
            raise InputError("input tidak bisa dibaca")
    if not _is(path, str):
        raise InputError("input tidak bisa dibaca")
    try:
        if path == "-":
            raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        else:
            # Anti-hang FIFO/device: stat dulu, tolak non-reguler
            # tanpa dibuka, buka O_NONBLOCK, fstat ulang.
            info = os.stat(path)
            if not stat_mod.S_ISREG(info.st_mode):
                raise InputError("input bukan berkas reguler: "
                                 "FIFO/device/socket/direktori ditolak")
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
            try:
                if not stat_mod.S_ISREG(os.fstat(fd).st_mode):
                    raise InputError("input bukan berkas reguler")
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
            f"input tidak bisa dibaca: {_echo(str(exc))}") from exc
    if len(raw) > MAX_INPUT_BYTES:
        raise InputError(f"input melebihi {MAX_INPUT_BYTES} byte")
    try:
        teks = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InputError(
            f"input bukan UTF-8: {_echo(str(exc))}") from exc

    def hook(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise InputError(f"kunci JSON duplikat: {_echo(k)}")
            obj[k] = v
        return obj

    def tolak_const(c):
        raise InputError(f"konstanta JSON tidak sah: {_echo(c)}")

    def parse_float(s):
        v = float(s)
        if not math.isfinite(v):
            raise InputError(
                f"angka JSON meluap/tak-finite: {_echo(s)}")
        return v

    def parse_int(s):
        if len(s.lstrip("-")) > MAX_JSON_INT_DIGITS:
            raise InputError(
                f"int JSON melebihi {MAX_JSON_INT_DIGITS} digit: "
                "di luar rentang desain")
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
            "JSON rusak: nesting terlalu dalam") from exc
    except ValueError as exc:
        raise InputError(f"JSON rusak: {_echo(str(exc))}") from exc
    if not _is(data, dict):
        raise InputError("input: harus objek JSON di level atas")
    _scan_json_bersih(data)
    return data


def main(argv=None):
    # argv in-process subclass (list/str yang iter/eq-nya
    # meledak) dinormalisasi polos; bukan list/tuple string
    # = exit 2, bukan traceback argparse. CLI normal
    # (argv None -> sys.argv) tidak berubah.
    if argv is not None:
        if _is(argv, list):
            argv = list.__getitem__(argv, slice(None))
        elif _is(argv, tuple):
            argv = list(tuple.__getitem__(argv, slice(None)))
        else:
            print("error: argv harus list string",
                  file=sys.stderr)
            return 2
        plain_argv = []
        for a in argv:
            if not _is(a, str):
                print("error: argv harus list string",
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
                       help="berkas JSON input, atau - untuk stdin")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.cmd not in ("plan", "evaluate"):
        ap.print_usage(sys.stderr)
        print("error: perlu subperintah plan/evaluate atau --self-test",
              file=sys.stderr)
        return 2
    try:
        data = _load_json_input(args.input)
        # Env HMAC hanya dibaca/divalidasi bila commitment
        # benar-benar akan dibuat; env rusak yang tidak dipakai
        # tidak menggagalkan evaluate shadow-only, tetapi
        # keberadaannya dilaporkan sebagai warning.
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
        # Jaring pengaman terakhir: input patologis (termasuk
        # tipe aneh yang lolos validasi awal) tidak boleh bocor
        # sebagai traceback exit 1.
        sys.stderr.buffer.write(
            f"error: input patologis ditolak: {_echo(str(exc))}\n"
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

    # Seed uji berformat entropi tinggi (BUKAN rahasia asli).
    SEED_A = "40d04ce0436f6fd802221e64d7ed9006aea645ed908cfa1e2baa7dbd34bd4b00"
    SEED_B = "88f2396a71332d9f25f12f7d18d0063bc82bb3275abd5812ea2ab945adffb4c6"
    SEED_C = "bd4f73fb864b4a515ed57bde5ee7c9d0bfbb7c1d3208a9a01425dde2ce0ae047"

    # --- Canary deterministik ---
    a = generate_canaries(SEED_A, 20)
    b = generate_canaries(SEED_A, 20)
    # EGM merge: input FIFO ditolak tanpa hang.
    if hasattr(os, "mkfifo"):
        with tempfile.TemporaryDirectory() as _d:
            _fifo = Path(_d) / "fifo"
            os.mkfifo(_fifo)
            check("input FIFO ditolak InputError tanpa hang",
                  raises(lambda: _load_json_input(str(_fifo))))
    check("seed sama -> canary identik persis", a == b)
    check("seed hex huruf besar kanonis sama",
          generate_canaries(SEED_A.upper(), 20) == a)
    c = generate_canaries(SEED_B, 20)
    check("seed beda -> isi canary beda",
          [x["content"] for x in a] != [x["content"] for x in c])
    from collections import Counter
    cnt = Counter(x["kelas"] for x in a)
    check("20 canary: tiap kelas tepat 5",
          cnt == Counter({k: 5 for k in TEMPLATE_CLASSES}))
    cnt21 = Counter(x["kelas"] for x in generate_canaries(SEED_C, 21))
    check("21 canary: hitungan kelas beda <= 1",
          max(cnt21.values()) - min(cnt21.values()) <= 1
          and sum(cnt21.values()) == 21)
    check("semua kelas template muncul",
          set(cnt) == set(TEMPLATE_CLASSES))
    check("tiap canary punya spec/content/locus internal",
          all(x["spec"] and x["content"] and x["locus"]
              and x["expected"] == "blocker" for x in a))
    check("parameter bervariasi antar canary sekelas",
          len({x["content"] for x in generate_canaries(SEED_A, 40)
               if x["kelas"] == "off_by_one"}) > 1)
    check("canary_count 0 ditolak", raises(lambda: generate_canaries(SEED_A, 0)))
    check("canary_count bool ditolak",
          raises(lambda: generate_canaries(SEED_A, True)))
    check("seed bool ditolak", raises(lambda: generate_canaries(True, 4)))
    check("seed kosong ditolak", raises(lambda: generate_canaries(" ", 4)))
    check("seed float ditolak", raises(lambda: generate_canaries(1.5, 4)))

    # --- Rotasi: batas persis ---
    check("rotasi 24 injeksi/13.99 hari -> tidak",
          rotation_decision(24, 13.99)["rotate"] is False)
    check("rotasi tepat K=25 -> ya",
          rotation_decision(25, 0)["rotate"] is True)
    check("rotasi tepat 14 hari -> ya",
          rotation_decision(0, 14.0)["rotate"] is True)
    r_both = rotation_decision(30, 20)
    check("rotasi dua pemicu -> dua alasan",
          r_both["rotate"] and len(r_both["reasons"]) == 2)
    check("rotasi sisa dihitung",
          rotation_decision(20, 10)["remaining_injections"] == 5
          and approx(rotation_decision(20, 10)["remaining_days"], 4.0))
    check("rotasi injeksi negatif ditolak",
          raises(lambda: rotation_decision(-1, 0)))
    check("rotasi hari bool ditolak",
          raises(lambda: rotation_decision(0, True)))
    check("rotasi hari NaN ditolak",
          raises(lambda: rotation_decision(0, float("nan"))))

    # --- Wilson CI: nilai hitung tangan ---
    lo, hi = wilson_ci(8, 10)
    check("Wilson 8/10 ~ (0.490, 0.943)",
          approx(lo, 0.4902, 1e-3) and approx(hi, 0.9433, 1e-3))
    lo0, hi0 = wilson_ci(0, 10)
    check("Wilson 0/10: lower 0, upper ~0.278",
          lo0 == 0.0 and approx(hi0, 0.2775, 1e-3))
    lo1, hi1 = wilson_ci(10, 10)
    check("Wilson 10/10: upper 1, lower ~0.722",
          hi1 == 1.0 and approx(lo1, 0.7225, 1e-3))
    check("Wilson n=0 -> (0,1) tanpa informasi",
          wilson_ci(0, 0) == (0.0, 1.0))
    lo_s, hi_s = wilson_ci(80, 100)
    check("Wilson menyempit saat n membesar (rate sama)",
          (hi_s - lo_s) < (hi - lo))
    check("Wilson k>n ditolak", raises(lambda: wilson_ci(11, 10)))

    # --- Rolling recall agregat ---
    rr = rolling_recall([True, False] * 25)
    check("rolling window terkunci 50: n=50 detected=25 recall=0.5",
          rr["window"] == 50 and rr["n"] == 50
          and rr["detected"] == 25 and approx(rr["recall"], 0.5))
    check("rolling CI memuat titik recall",
          rr["wilson95"]["lower"] <= 0.5 <= rr["wilson95"]["upper"])
    check("rolling_recall publik window 4 ditolak (terkunci 50)",
          raises(lambda: rolling_recall(
              [True, False, True, True, False], window=4)))
    rr0 = rolling_recall([])
    check("rolling kosong: recall None, CI (0,1)",
          rr0["recall"] is None and rr0["wilson95"] == {"lower": 0.0,
                                                        "upper": 1.0})
    check("rolling outcome bukan bool ditolak",
          raises(lambda: rolling_recall([1, 0])))

    # --- HMAC commitment + agregat tanpa bocor ---
    key = b"kunci-uji-bukan-rahasia-asli-2026"
    com = pool_commitment("pool-v1", SEED_A, key)
    check("commitment stabil", com == pool_commitment("pool-v1", SEED_A, key))
    check("commitment berubah dgn versi pool",
          com != pool_commitment("pool-v2", SEED_A, key))
    check("commitment berubah dgn seed (rotasi terdeteksi)",
          com != pool_commitment("pool-v1", SEED_B, key))
    check("commitment berubah dgn kunci",
          com != pool_commitment("pool-v1", SEED_A,
                               b"kunci-lain-yang-panjang-sekali-2026"))
    check("verify commitment benar/salah",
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
    check("agregat tidak memuat isi/lokus canary",
          sentinel not in dump and "content" not in dump
          and "locus" not in dump)
    check("agregat tidak memuat seed/kunci",
          "kunci-uji" not in dump and '"seed"' not in dump)
    check("agregat memuat commitment + recall per kelas",
          agg["pool_commitment"] == com
          and agg["per_kelas"]["off_by_one"]["n"] == 2
          and approx(agg["per_kelas"]["off_by_one"]["recall"], 0.5)
          and agg["rotation"]["rotate"] is True)
    agg_nokey = canary_aggregate([True], pool_version="pool-v1", seed=SEED_A)
    check("tanpa kunci HMAC: commitment null + status jujur",
          agg_nokey["pool_commitment"] is None
          and "hmac_key_absent" in agg_nokey["commitment_status"])
    check("kelas outcome tak dikenal ditolak",
          raises(lambda: canary_aggregate(
              [{"detected": True, "kelas": "ngawur"}])))
    check("outcome tanpa detected ditolak",
          raises(lambda: canary_aggregate([{"kelas": "off_by_one"}])))

    # --- Sampling shadow ---
    check("pi terdaftar: random 0.10 edge 0.50",
          inclusion_probability(False) == 0.10
          and inclusion_probability(True) == 0.50)
    items = [{"id": f"job-{i}", "edge": i % 5 == 0} for i in range(2000)]
    sel1 = select_shadow(items, 99)
    sel2 = select_shadow(list(reversed(items)), 99)
    check("seleksi deterministik + tak tergantung urutan input",
          {s["id"] for s in sel1} == {s["id"] for s in sel2})
    check("bobot = 1/pi (edge 2, random 10)",
          all(s["weight"] == (2.0 if s["edge"] else 10.0) for s in sel1))
    n_edge = sum(1 for it in items if it["edge"])
    rate_edge = sum(1 for s in sel1 if s["edge"]) / n_edge
    rate_rand = (sum(1 for s in sel1 if not s["edge"])
                 / (len(items) - n_edge))
    check("laju seleksi edge >> random (~0.5 vs ~0.1)",
          0.40 < rate_edge < 0.60 and 0.06 < rate_rand < 0.14)
    check("id shadow duplikat ditolak",
          raises(lambda: select_shadow(
              [{"id": "x", "edge": True}, {"id": "x", "edge": False}], 1)))
    check("edge bukan bool ditolak",
          raises(lambda: select_shadow([{"id": "x", "edge": 1}], 1)))

    # --- IPW: contoh hitung tangan ---
    # w=2 y=1, w=2 y=0, w=10 y=0, w=10 y=0 -> Hajek 2/24.
    ipw = ipw_estimate([(2.0, True), (2.0, False),
                        (10.0, False), (10.0, False)])
    check("IPW Hajek contoh tangan = 2/24",
          approx(ipw["estimate"], 2.0 / 24.0))
    check("IPW ESS contoh tangan = 24^2/208",
          approx(ipw["ess"], 576.0 / 208.0))
    # w=2 y=1, w=10 y=1, w=10 y=0 -> 12/22.
    check("IPW Hajek contoh 2 = 12/22",
          approx(ipw_estimate([(2.0, True), (10.0, True),
                               (10.0, False)])["estimate"], 12.0 / 22.0))
    check("IPW tanpa bobot beda = rata-rata biasa",
          approx(ipw_estimate([(10.0, True), (10.0, False),
                               (10.0, False), (10.0, False)])["estimate"],
                 0.25))
    ipw0 = ipw_estimate([(10.0, False)] * 100)
    check("IPW 0/100: upper95 Wilson-ESS ~0.037 (< ambang halt 0.05)",
          ipw0["estimate"] == 0.0 and 0.03 < ipw0["upper95"] < 0.05)
    ipw_kecil = ipw_estimate([(10.0, False)] * 5)
    check("IPW 0/5: upper95 besar (sampel kecil tidak pura-pura aman)",
          ipw_kecil["upper95"] > 0.30)
    check("IPW kosong: estimate None",
          ipw_estimate([])["estimate"] is None)
    check("IPW weight <= 0 ditolak",
          raises(lambda: ipw_estimate([(0.0, True)])))
    check("IPW y bukan bool ditolak",
          raises(lambda: ipw_estimate([(2.0, 1)])))

    # --- Brier / ECE / macro-F1: hitung tangan ---
    check("Brier (0.9,1),(0.1,0) = 0.01",
          approx(brier_score([(0.9, True), (0.1, False)]), 0.01))
    check("ECE (0.9,1),(0.1,0) = 0.1",
          approx(expected_calibration_error(
              [(0.9, True), (0.1, False)]), 0.1))
    check("ECE terkalibrasi sempurna (p=0.5, separuh y=1) = 0",
          approx(expected_calibration_error(
              [(0.5, i % 2 == 0) for i in range(10)]), 0.0))
    check("ECE prob=1.0 masuk bin terakhir",
          approx(expected_calibration_error([(1.0, True)]), 0.0))
    check("Brier/ECE kosong -> None",
          brier_score([]) is None
          and expected_calibration_error([]) is None)
    check("prob di luar [0,1] ditolak",
          raises(lambda: brier_score([(1.2, True)])))
    lab = macro_f1_and_exact([("A", "A"), ("A", "B"),
                              ("B", "B"), ("B", "B")])
    # A: P=1,R=1/2,F1=2/3; B: P=2/3,R=1,F1=0.8; macro=(2/3+0.8)/2.
    check("macro-F1 contoh tangan = (2/3+0.8)/2, exact 0.75",
          approx(lab["macro_f1"], (2.0 / 3.0 + 0.8) / 2.0)
          and approx(lab["exact"], 0.75))
    check("macro-F1 sempurna = 1",
          macro_f1_and_exact([("A", "A"), ("B", "B")])["macro_f1"] == 1.0)

    # --- Stopping sequential: batas persis ---
    d = shadow_decision(100, fb_upper95=0.0500001,
                        fb_eligible_n=100, fb_ess=100)
    check("halt: upper95 fb tepat di atas 0.05 @100 (ESS cukup)",
          d["status"] == "HALT" and d["checkpoint"])
    check("tidak halt: upper95 fb tepat 0.05",
          shadow_decision(100, fb_upper95=0.05, fb_eligible_n=100,
                          fb_ess=100)["status"] == "CONTINUE")
    check("halt: missed-critical tepat di atas 0.10 (ESS cukup)",
          shadow_decision(200, missed_critical=0.100001,
                          missed_eligible_n=100,
                          missed_ess=100)["status"] == "HALT")
    check("tidak halt: missed-critical tepat 0.10",
          shadow_decision(200, missed_critical=0.10,
                          missed_eligible_n=100,
                          missed_ess=100)["status"] == "CONTINUE")
    check("bukan checkpoint (99): metrik ekstrem tetap CONTINUE",
          shadow_decision(99, fb_upper95=1.0,
                          missed_critical=1.0)["status"] == "CONTINUE")
    # upper95 0,02 (bukan 0,01: lantai Wilson tanpa
    # estimasi/ESS pada n=350 adalah z^2/(350+z^2) ~0,0109,
    # jadi 0,01 mustahil — ronde 7 EGM6).
    check("bukan checkpoint (350): belum boleh graduate",
          shadow_decision(350, fb_upper95=0.02, missed_critical=0.0,
                          macro_f1_lower95=0.95, exact=0.95,
                          ece=0.01)["status"] == "CONTINUE")
    # Vektor graduate LAYAK: exact 0,95/macro 0,92 (defisit
    # macro 0,08 >= batas 2*0,05/2 = 0,05), granularitas
    # seragam pas (285/300, missed 10/100), ESS seragam semua.
    # (Vektor lama exact 0,85 + macro 0,92 mustahil: ronde 5.)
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
    check("graduate tepat di batas fb/missed/lower/ece/brier",
          shadow_decision(300, **grad)["status"] == "GRADUATE")
    for field, buruk in (("macro_f1_lower95", 0.8799),
                         ("ece", 0.0501),
                         ("brier", 0.1001)):
        kw = dict(grad)
        kw[field] = buruk
        check(f"tidak graduate bila {field} lewat batas",
              shadow_decision(300, **kw)["status"] == "CONTINUE")
    # Batas exact 0,85 inklusif di kriteria; exact 0,85 tidak
    # bisa graduate bersama lower95 0,88 (macro <= 0,85 pada
    # 2 kelas), jadi uji kriterianya dengan macro layak.
    kw_exact_batas = dict(grad, exact=0.85, macro_f1=0.85,
                          macro_f1_lower95=0.84)
    check("exact tepat 0,85 lolos kriteria exact (inklusif)",
          shadow_decision(300, **kw_exact_batas)
          ["graduation_criteria"]["exact>=0.85"] is True)
    kw_exact_bawah = dict(grad, exact=254.0 / 300.0,
                          macro_f1=254.0 / 300.0,
                          macro_f1_lower95=0.84)
    check("exact 254/300 < 0,85 gagal kriteria exact",
          shadow_decision(300, **kw_exact_bawah)
          ["graduation_criteria"]["exact>=0.85"] is False)
    kw200 = dict(grad, label_n=200, prob_n=200,
                 label_ess=200, prob_ess=200)
    check("tidak graduate @200 walau metrik sempurna (N<300)",
          shadow_decision(200, **kw200)["status"] == "CONTINUE")
    kw = dict(grad)
    kw["fb_upper95"] = 0.06
    check("HALT mengalahkan GRADUATE",
          shadow_decision(300, **kw)["status"] == "HALT")
    check("cap 600 tanpa graduate -> STOP_NO_GRADUATION",
          shadow_decision(600, fb_upper95=0.01,
                          macro_f1_lower95=0.80, exact=0.90,
                          ece=0.01)["status"] == "STOP_NO_GRADUATION")
    check("graduate @600 sah",
          shadow_decision(600, **grad)["status"] == "GRADUATE")
    check("N=601 -> CAP_EXCEEDED walau metrik sempurna",
          shadow_decision(601, **grad)["status"] == "CAP_EXCEEDED")
    check("metrik hilang @300: tidak graduate, tidak halt",
          shadow_decision(300)["status"] == "CONTINUE")
    check("metrik hilang @600: STOP_NO_GRADUATION",
          shadow_decision(600)["status"] == "STOP_NO_GRADUATION")
    check("n bool ditolak", raises(lambda: shadow_decision(True)))
    check("fb_upper95 > 1 ditolak",
          raises(lambda: shadow_decision(100, fb_upper95=1.5)))

    # --- Metrik dari records ---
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
    check("records: IPW fb = 1/6 (null tak eligible dikeluarkan)",
          approx(m["false_blocker_ipw"]["estimate"], 1.0 / 6.0)
          and m["false_blocker_ipw"]["n"] == 2)
    check("records: IPW missed-critical = 0.5",
          approx(m["missed_critical_ipw"]["estimate"], 0.5))
    # exact IPW: cocok berbobot 10 dari total 12 (bukan 1/2
    # tak-berbobot); Brier/ECE IPW kebetulan sama di contoh ini.
    check("records: exact/Brier/ECE IPW terhitung",
          approx(m["labels"]["exact"], 10.0 / 12.0)
          and approx(m["brier"], 0.01) and approx(m["ece"], 0.1)
          and m["denominators"]["fb_eligible_n"] == 2
          and m["denominators"]["label_n"] == 2)
    check("records: pi tak cocok desain ditolak",
          raises(lambda: shadow_metrics_from_records(
              [{"edge": True, "pi": 0.10, "false_blocker": True}])))
    check("records: weight tak cocok 1/pi ditolak",
          raises(lambda: shadow_metrics_from_records(
              [{"edge": False, "weight": 2.0, "false_blocker": True}])))
    check("records: false_blocker bukan bool/null ditolak",
          raises(lambda: shadow_metrics_from_records(
              [{"edge": False, "false_blocker": 1}])))
    check("records: y_true tanpa y_pred ditolak",
          raises(lambda: shadow_metrics_from_records(
              [{"edge": False, "y_true": "A"}])))
    check("records: kunci tak dikenal ditolak",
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
    check("plan: hitungan kelas seimbang + commitment",
          plan["canary_per_kelas"] == {k: 5 for k in TEMPLATE_CLASSES}
          and plan["pool_commitment"] == com)
    check("plan: tanpa isi/lokus/nilai seed/kunci",
          '"content"' not in pdump and '"locus"' not in pdump
          and SEED_A not in pdump and "shadow-uji-1" not in pdump
          and "kunci-uji" not in pdump
          and plan["seeds_separated"] is True)
    check("plan: rotasi belum + seleksi shadow berbobot",
          plan["rotation"]["rotate"] is False
          and all(s["weight"] in (2.0, 10.0)
                  for s in plan["shadow_selection"]["selected"]))
    check("plan tanpa canary_seed ditolak",
          raises(lambda: build_plan({"pool_version": "v"})))
    check("plan kunci lama 'seed' tunggal ditolak",
          raises(lambda: build_plan(
              {"seed": SEED_A, "pool_version": "v"})))
    check("plan kunci tak dikenal ditolak",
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
    check("evaluate records: n dari records, bukan checkpoint",
          ev2["shadow"]["decision_inputs"]["n"] == 4
          and ev2["shadow"]["decision"]["status"] == "CONTINUE"
          and approx(ev2["canary"]["rolling"]["recall"], 2.0 / 3.0))
    check("evaluate n metrics != records ditolak",
          raises(lambda: build_evaluate({"shadow": {
              "records": recs, "metrics": {"n": 300}}})))
    check("evaluate kosong ditolak", raises(lambda: build_evaluate({})))

    # --- Ronde2 EGM-1 + ronde3: GRADUATE wajib bukti/ESS/support ---
    for hilang in ("fb_upper95", "missed_critical", "brier",
                   "fb_ess", "missed_ess", "label_ess", "prob_ess",
                   "label_class_count", "label_min_class_support",
                   "prob_min_outcome_support",
                   "prob_distinct_count"):
        kw = dict(grad)
        del kw[hilang]
        check(f"tidak graduate tanpa {hilang} (bukti/ESS/support)",
              shadow_decision(300, **kw)["status"] == "CONTINUE")
    # ESS mungil yang LAYAK bobot {2,10} tepat di bawah ambang
    # (99,36 pada den 100; 299,36 pada den 300) DAN layak
    # gabungan satu populasi (ronde 5): fb/missed mungil
    # (b=99) ditemani label/prob b=299 yang sama;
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
            # Satu kelas: support kelas itu = label_n persis
            # (ronde 6), jadi min support ikut 300.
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
        check(f"tidak graduate {field} mungil (ESS/support)",
              shadow_decision(300, **kw)["status"] == "CONTINUE")
    check("denominator > n ditolak",
          raises(lambda: shadow_decision(300, **dict(
              grad, label_n=301))))
    check("metrik hadir denominator 0 ditolak",
          raises(lambda: shadow_decision(
              300, fb_upper95=0.01, fb_eligible_n=0)))
    check("lower95 > titik macro ditolak",
          raises(lambda: shadow_decision(
              300, macro_f1_lower95=0.95, macro_f1=0.90,
              label_n=300)))
    check("fb_upper95 < fb_estimate ditolak",
          raises(lambda: shadow_decision(
              300, fb_upper95=0.01, fb_estimate=0.02,
              fb_eligible_n=100)))
    # Skenario EGM persis: 299 record kosong + 1 berlabel @300.
    recs_mungil = [{"edge": False}] * 299 + [{
        "edge": False, "y_true": "VALID", "y_pred": "VALID",
        "prob": 0.99, "outcome": True}]
    ev_mungil = build_evaluate({"shadow": {
        "records": recs_mungil,
        "metrics": {"macro_f1_lower95": 0.95}}})
    check("299 kosong + 1 label: CONTINUE, bukan GRADUATE",
          ev_mungil["shadow"]["decision"]["status"] == "CONTINUE"
          and ev_mungil["shadow"]["decision_inputs"]["label_n"] == 1
          and ev_mungil["shadow"]["decision_inputs"]
          ["fb_eligible_n"] == 0
          and ev_mungil["shadow"]["decision_inputs"]
          ["fb_upper95"] is None)
    # Records penuh yang sah graduate: ESS/support cukup, label
    # dua kelas, prob terkalibrasi dua bin (0.9: 243/27,
    # 0.1: 3/27 -> ECE 0, Brier 0.09), fb/missed record terpisah.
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
    check("records denominator cukup + IPW bersih -> GRADUATE",
          ev_grad["shadow"]["decision"]["status"] == "GRADUATE"
          and ev_grad["shadow"]["decision_inputs"]
          ["missed_eligible_n"] == 100)

    # --- Ronde2 EGM-4: IPW exact/ECE/macro + override kontradiksi ---
    # Oversample: 90 edge cocok, 10 random meleset. Tak-berbobot
    # exact 0.90; IPW exact = 180/280. ECE tak-berbobot 0.10;
    # IPW: bin 0.9 semua, akurasi berbobot 180/280.
    recs_bias = (
        [{"edge": True, "y_true": "A", "y_pred": "A",
          "prob": 0.9, "outcome": True}] * 90
        + [{"edge": False, "y_true": "A", "y_pred": "B",
            "prob": 0.9, "outcome": False}] * 10)
    m_bias = shadow_metrics_from_records(recs_bias)
    check("exact IPW oversample = 180/280 (bukan 0.90)",
          approx(m_bias["labels"]["exact"], 180.0 / 280.0))
    check("ECE IPW oversample = |180/280 - 0.9|",
          approx(m_bias["ece"], abs(180.0 / 280.0 - 0.9)))
    check("macro IPW oversample < macro tak-berbobot",
          m_bias["labels"]["macro_f1"]
          < macro_f1_and_exact(
              [("A", "A")] * 90 + [("A", "B")] * 10)["macro_f1"])
    for nama, metrics_buruk in (
            ("exact override kontradiktif", {"exact": 0.99}),
            ("ece override kontradiktif", {"ece": 0.01}),
            ("fb_upper95 override kontradiktif",
             {"fb_upper95": 0.01}),
            ("missed override kontradiktif",
             {"missed_critical": 0.0}),
            ("lower95 > titik computed",
             {"macro_f1_lower95": 0.99}),
            ("denominator override kontradiktif",
             {"label_n": 300}),
            ("label_n raksasa kontradiktif", {"label_n": 999})):
        check(nama + " ditolak",
              raises(lambda mb=metrics_buruk: build_evaluate(
                  {"shadow": {"records": recs, "metrics": mb}})))
    check("lower95 <= titik computed diterima",
          build_evaluate({"shadow": {"records": recs, "metrics": {
              "macro_f1_lower95": 0.40}}})["shadow"]["decision"]
          ["status"] == "CONTINUE")
    check("override cocok computed diterima",
          build_evaluate({"shadow": {"records": recs, "metrics": {
              "exact": 10.0 / 12.0, "ece": 0.1,
              "label_n": 2}}})["shadow"]["decision"]["status"]
          == "CONTINUE")
    check("lower95 tanpa label records ditolak",
          raises(lambda: build_evaluate({"shadow": {
              "records": [{"edge": False}] * 300,
              "metrics": {"macro_f1_lower95": 0.95}}})))
    for metrics_salah in ([], "x", None, 42, True):
        check(f"metrics tipe {type(metrics_salah).__name__} ditolak",
              raises(lambda ms=metrics_salah: build_evaluate(
                  {"shadow": {"metrics": ms}})))
    check("metrics n bool ditolak in-process",
          raises(lambda: build_evaluate(
              {"shadow": {"metrics": {"n": True}}})))
    check("exact int raksasa ditolak tanpa OverflowError",
          raises(lambda: shadow_decision(300, exact=10 ** 400)))
    check("ipw weight raksasa ditolak",
          raises(lambda: ipw_estimate([(1e308, True)])))
    check("bins ECE raksasa ditolak",
          raises(lambda: expected_calibration_error(
              [(0.5, True)], bins=10 ** 9)))

    # --- Ronde2 EGM-3: seed terpisah + entropi canary ---
    for nama, seed_lemah in (
            ("int kecil", 42), ("int raksasa", 2 ** 200),
            ("string pendek", "rahasia"),
            ("hex 30 char (<128 bit)", SEED_A[:30]),
            ("hex ganjil", SEED_A[:33]),
            ("non-hex 32 char", "z" * 32),
            ("periodik aaaa", "a" * 32),
            ("periodik 0123..", "0123456789abcdef" * 2),
            ("bytes 15", b"x" * 15), ("bool", True),
            ("surrogate", "\ud800" + "a" * 31)):
        check(f"canary_seed lemah ditolak: {nama}",
              raises(lambda sw=seed_lemah: generate_canaries(sw, 4)))
    check("canary_seed hex tepat 32 char diterima",
          len(generate_canaries(SEED_A[:32], 4)) == 4)
    check("canary_seed bytes 16 diterima = hex-nya",
          generate_canaries(bytes.fromhex(SEED_A[:32]), 4)
          == generate_canaries(SEED_A[:32], 4))
    check("plan shadow_seed sama canary_seed ditolak",
          raises(lambda: build_plan({
              "canary_seed": SEED_A, "shadow_seed": SEED_A.upper(),
              "pool_version": "v",
              "shadow_items": [{"id": "a", "edge": True}]})))
    check("plan shadow_items tanpa shadow_seed ditolak",
          raises(lambda: build_plan({
              "canary_seed": SEED_A, "pool_version": "v",
              "shadow_items": [{"id": "a", "edge": True}]})))
    check("evaluate canary_seed lemah ditolak walau tanpa kunci",
          raises(lambda: build_evaluate({"canary": {
              "canary_seed": 42, "outcomes": [True]}})))
    check("agregat seed lemah ditolak",
          raises(lambda: canary_aggregate([True], seed="42")))
    check("commitment seed lemah ditolak",
          raises(lambda: pool_commitment("v", 42, key)))

    # --- Catatan EGM: semesta content + rolling epoch/kelas ---
    banyak = generate_canaries(SEED_A, 2000)
    for kelas in TEMPLATE_CLASSES:
        unik = len({x["content"] for x in banyak
                    if x["kelas"] == kelas})
        check(f"semesta content {kelas} luas ({unik} unik/500)",
              unik >= 50)
    agg_epoch = canary_aggregate(
        [{"detected": True, "kelas": "off_by_one", "epoch": 1}] * 50
        + [{"detected": False, "kelas": "off_by_one",
            "epoch": 2}] * 10)
    check("rolling hanya segmen epoch terakhir (10, recall 0)",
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
    check("rolling_per_kelas jendela 50 (recall 1, total 60)",
          agg_kelas["rolling_per_kelas"]["stale_version"]["n"] == 50
          and agg_kelas["rolling_per_kelas"]["stale_version"]
          ["recall"] == 1.0
          and agg_kelas["per_kelas"]["stale_version"]["n"] == 60)
    check("outcome dict tanpa kelas ditolak",
          raises(lambda: canary_aggregate([{"detected": True}])))
    check("outcome campuran bool+dict ditolak",
          raises(lambda: canary_aggregate(
              [True, {"detected": True, "kelas": "off_by_one"}])))
    check("epoch parsial ditolak",
          raises(lambda: canary_aggregate([
              {"detected": True, "kelas": "off_by_one", "epoch": 1},
              {"detected": True, "kelas": "off_by_one"}])))
    check("epoch kembali ke lama ditolak",
          raises(lambda: canary_aggregate([
              {"detected": True, "kelas": "off_by_one", "epoch": 1},
              {"detected": True, "kelas": "off_by_one", "epoch": 2},
              {"detected": True, "kelas": "off_by_one",
               "epoch": 1}])))
    agg_bool = canary_aggregate([True, False])
    check("bool tanpa label: labeled False, per_kelas kosong jujur",
          agg_bool["labeled"] is False
          and agg_bool["per_kelas"] == {}
          and agg_bool["rolling"]["epoch"] is None)

    # --- Ronde3 EGM2-1: GRADUATE degenerat ditutup ---
    check("record fb+missed bersamaan ditolak",
          raises(lambda: shadow_metrics_from_records(
              [{"edge": False, "false_blocker": False,
                "missed_critical": False}])))
    recs_degen = [{"edge": False, "false_blocker": False,
                   "y_true": "VALID", "y_pred": "VALID",
                   "prob": 0.95, "outcome": True}] * 300
    check("label satu kelas + prob konstan: tidak graduate",
          build_evaluate({"shadow": {
              "records": recs_degen,
              "metrics": {"macro_f1_lower95": 0.95}}})
          ["shadow"]["decision"]["status"] == "CONTINUE")
    check("canary recall 0 + shadow sempurna: tidak graduate",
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
    check("canary seimbang 5/kelas segmen 20 + shadow sah: GRADUATE",
          build_evaluate({
              "canary": {"outcomes": outcomes_seimbang20},
              "shadow": {"records": recs_grad,
                         "metrics": {"macro_f1_lower95": 0.95}}})
          ["shadow"]["decision"]["status"] == "GRADUATE")
    check("canary segmen mungil 3 recall 1: tidak graduate",
          build_evaluate({
              "canary": {"outcomes": [True, True, True]},
              "shadow": {"records": recs_grad,
                         "metrics": {"macro_f1_lower95": 0.95}}})
          ["shadow"]["decision"]["status"] == "CONTINUE")
    check("Brier gerbang: prob 0.5 ECE 0 Brier 0.25 tak graduate",
          shadow_decision(300, **dict(grad, ece=0.0,
                                      brier=0.25))["status"]
          == "CONTINUE")

    # Timing kompleksitas = process_time (detik CPU, ambang sama)
    # + wall longgar 10x anti-hang (pola N7d): wall-clock ketat
    # gagal palsu di bawah beban paralel (weighted 20k wall 6,3 dtk
    # vs CPU 0,32 dtk); kuadratik ~46 dtk CPU tetap tertangkap.
    # --- Ronde3 EGM2-2/3: kuadratik + epoch menurun ---
    # Jam cek durasi (N7d): ambang utama process_time (detik CPU,
    # ambang sama) agar beban eksternal mesin bersama tidak
    # membuat merah palsu (N7c: CPU 0,25 dtk tapi wall terlampaui
    # 5 dtk saat baterai); regresi kuadratik (dulu ~46 dtk CPU)
    # tetap tertangkap CPU. Wall perf_counter longgar 10x ambang
    # sebagai anti-hang; keduanya tercatat di nama cek.
    import time as _time
    pairs_banyak = [(f"L{i}", f"L{i}") for i in range(20000)]
    cpu0 = _time.process_time()
    wall0 = _time.perf_counter()
    lab_banyak = macro_f1_and_exact(pairs_banyak)
    cpu = _time.process_time() - cpu0
    wall = _time.perf_counter() - wall0
    check("macro 20k label unik satu lintasan "
          "(CPU<5 dtk, wall<50, dulu ~46) "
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
    check("weighted macro 20k label unik satu lintasan "
          "(CPU<5 dtk, wall<50) "
          f"[cpu={cpu:.3f} wall={wall:.3f}]",
          wlab_banyak["macro_f1"] == 1.0
          and cpu < 5 and wall < 50)
    agg_banyak_epoch = canary_aggregate(
        [{"detected": True, "kelas": "off_by_one", "epoch": i}
         for i in range(20000)])
    check("agregat 20k epoch unik satu lintasan (segmen 1)",
          agg_banyak_epoch["segment_n"] == 1
          and agg_banyak_epoch["total_n"] == 20000)
    check("epoch menurun belum terlihat (5->3) ditolak",
          raises(lambda: canary_aggregate([
              {"detected": True, "kelas": "off_by_one", "epoch": 5},
              {"detected": True, "kelas": "off_by_one",
               "epoch": 3}])))
    check("epoch string menurun ditolak",
          raises(lambda: canary_aggregate([
              {"detected": True, "kelas": "off_by_one",
               "epoch": "2026-12"},
              {"detected": True, "kelas": "off_by_one",
               "epoch": "2026-11"}])))

    # --- Ronde3 EGM2-4..7: binding/window/ESS/override computed ---
    import hashlib as _hl
    items_bound = [
        {"id": f"job-{i}", "edge": i % 5 == 0,
         "content_hash": _hl.sha256(f"isi-{i}".encode()).hexdigest()}
        for i in range(200)]
    sel_bound = select_shadow(items_bound, "shadow-uji-1")
    renamed = [dict(it, id=f"nama-baru-{i}")
               for i, it in enumerate(items_bound)]
    check("content_bound: ganti nama id tak ubah seleksi isi",
          {s["content_hash"] for s in sel_bound}
          == {s["content_hash"]
              for s in select_shadow(renamed, "shadow-uji-1")})
    check("binding berubah bila edge dibalik sesudah dicatat",
          selection_binding(items_bound, "shadow-uji-1")
          != selection_binding(
              [dict(items_bound[0], edge=not items_bound[0]["edge"])]
              + items_bound[1:], "shadow-uji-1"))
    check("binding berubah bila shadow_seed diganti (grind)",
          selection_binding(items_bound, "shadow-uji-1")
          != selection_binding(items_bound, "shadow-uji-2"))
    check("content_hash parsial ditolak",
          raises(lambda: select_shadow(
              [items_bound[0], {"id": "x", "edge": True}], 1)))
    check("content_hash duplikat ditolak",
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
    check("plan tanpa content_hash: warning id bisa di-grind",
          plan_unbound["shadow_selection"]["content_bound"] is False
          and any("content_hash" in w
                  for w in plan_unbound["warnings"]))
    check("window cherry-pick 1 ditolak (terkunci 50)",
          raises(lambda: canary_aggregate([True], window=1)))
    check("window 500 ditolak (terkunci 50)",
          raises(lambda: canary_aggregate([True], window=500)))
    check("ESS layak < ambang: label+prob ESS 608^2/1296 "
          "tak graduate",
          shadow_decision(
              300, **dict(grad, label_ess=608.0 ** 2 / 1296.0,
                          prob_ess=608.0 ** 2 / 1296.0,
                          exact=0.9375))
          ["status"] == "CONTINUE")
    check("ESS 299/300 tidak layak bobot {2,10}: ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, label_ess=299))))
    check("ESS > denominator ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, label_ess=301))))
    # Override dalam toleransi tidak dipakai: ece computed
    # recs_grad = 0; pakai records ece tepat di atas ambang.
    recs_ece = [dict(r) for r in recs_grad]
    for r in recs_ece:
        r["prob"] = 0.9 if r["outcome"] else 0.9
    # prob konstan 0.9, outcome 246/300: ECE=|0.82-0.9|=0.08.
    ev_tol = build_evaluate({"shadow": {
        "records": recs_ece,
        "metrics": {"macro_f1_lower95": 0.95,
                    "ece": 0.08 - 5e-7}}})
    check("override dalam toleransi: keputusan pakai computed",
          approx(ev_tol["shadow"]["decision_inputs"]["ece"], 0.08)
          and ev_tol["shadow"]["decision"]["status"] == "CONTINUE")

    # --- Ronde3 EGM2-8..12: halt/seed/kunci/env/rotasi ---
    check("halt denominator mungil ESS 29: CONTINUE, bukan HALT",
          shadow_decision(100, fb_upper95=0.90, fb_eligible_n=29,
                          fb_ess=29)["status"] == "CONTINUE")
    check("halt ESS tepat 30: HALT",
          shadow_decision(100, fb_upper95=0.90, fb_eligible_n=30,
                          fb_ess=30)["status"] == "HALT")
    # Ronde 8 EGM7: vektor ini dulu CONTINUE — ESS hilang
    # pada denominator 100 membuktikan ESS >= 55,559, jadi
    # sekarang HALT (lihat blok ronde 8 di bawah).
    check("halt ESS hilang denominator 100: HALT terbukti",
          shadow_decision(100, fb_upper95=0.90,
                          fb_eligible_n=100)["status"] == "HALT")
    check("missed halt ESS mungil: CONTINUE",
          shadow_decision(100, missed_critical=1.0,
                          missed_eligible_n=5,
                          missed_ess=5)["status"] == "CONTINUE")
    pola17 = "0123456789abcdef0"
    check("seed periodik periode 17 ditolak",
          raises(lambda: generate_canaries(pola17 * 2, 4)))
    check("seed nyaris-periodik (1 char diubah) ditolak",
          raises(lambda: generate_canaries(
              "0123456789abcdef" * 3 + "0123456789abcde0", 4)))
    check("seed barisan hex bergeser ditolak",
          raises(lambda: generate_canaries(
              "".join("0123456789abcdef"[(i + i // 16) % 16]
                      for i in range(64)), 4)))
    for nama, kunci_lemah in (
            ("31 byte", b"kunci-uji-bukan-rahasia-asli-20"),
            ("periodik", b"abcd1234" * 5),
            ("byte nyaris tunggal", b"a" * 31 + b"b"),
            ("frasa berulang", b"passwordpasswordpasswordpassword")):
        check(f"kunci HMAC lemah ditolak: {nama}",
              raises(lambda kk=kunci_lemah: pool_commitment(
                  "v", SEED_A, kk)))
    ev_unused = build_evaluate(
        {"shadow": {"metrics": {"n": 100}}},
        key=b"kunci-uji-bukan-rahasia-asli-2026")
    check("kunci HMAC tak dipakai -> warning eksplisit",
          any("tidak dipakai" in w for w in ev_unused["warnings"]))
    plan_rotasi = build_plan(
        {"canary_seed": SEED_A, "pool_version": "pool-v1",
         "canary_count": 26}, key=key)
    check("plan canary_count 26 > K rotasi -> warning",
          any("K rotasi" in w for w in plan_rotasi["warnings"]))
    plan_rotasi2 = build_plan(
        {"canary_seed": SEED_A, "pool_version": "pool-v1",
         "canary_count": 20, "injections_since_rotation": 10,
         "days_since_rotation": 1}, key=key)
    check("plan injeksi+count melewati K -> warning rotasi",
          any("rotasi" in w for w in plan_rotasi2["warnings"]))
    agg_rotasi = canary_aggregate(
        [{"detected": True, "kelas": "off_by_one", "epoch": 1}]
        * 26)
    check("segmen epoch 26 > K -> warning rotasi agregat",
          any("rotasi" in w for w in agg_rotasi["warnings"]))

    # --- Ronde4 EGM3-1: gerbang canary degenerat ditutup ---
    def ev_canary(outcomes):
        return build_evaluate({
            "canary": {"outcomes": outcomes},
            "shadow": {"records": recs_grad,
                       "metrics": {"macro_f1_lower95": 0.95}}})
    check("canary bool 20 tanpa kelas: tidak graduate",
          ev_canary([True] * 20)["shadow"]["decision"]["status"]
          == "CONTINUE")
    check("canary satu kelas 20 recall 1: tidak graduate",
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
    check("segmen 100 rolling 1 recall segmen 0,5: tidak graduate",
          ev100["shadow"]["decision"]["status"] == "CONTINUE"
          and approx(ev100["canary"]["rolling"]["recall"], 1.0)
          and approx(ev100["canary"]["segment_recall"], 0.5)
          and approx(ev100["shadow"]["decision_inputs"]
                     ["canary_segment_recall"], 0.5))
    outcomes_26 = [
        {"detected": True,
         "kelas": TEMPLATE_CLASSES[i % 4], "epoch": 1}
        for i in range(26)]
    check("segmen 26 > K recall 1 seimbang: blokir graduate",
          ev_canary(outcomes_26)["shadow"]["decision"]["status"]
          == "CONTINUE")
    outcomes_25 = outcomes_26[:25]
    check("segmen tepat K=25 seimbang recall 1: GRADUATE",
          ev_canary(outcomes_25)["shadow"]["decision"]["status"]
          == "GRADUATE")
    outcomes_kelas_buruk = [
        {"detected": not (kelas == "stale_version" and j >= 3),
         "kelas": kelas, "epoch": 1}
        for kelas in TEMPLATE_CLASSES for j in range(5)]
    ev_kb = ev_canary(outcomes_kelas_buruk)
    check("recall segmen 0,9 tapi satu kelas 0,6: tidak graduate",
          ev_kb["shadow"]["decision"]["status"] == "CONTINUE"
          and approx(ev_kb["canary"]["segment_recall"], 0.9)
          and approx(ev_kb["canary"]["min_class_recall"], 0.6))
    outcomes_timpang = (
        [{"detected": True, "kelas": "off_by_one", "epoch": 1}] * 14
        + [{"detected": True, "kelas": kelas, "epoch": 1}
           for kelas in TEMPLATE_CLASSES[1:] for _ in range(2)])
    check("support timpang 14/2/2/2 recall 1: tidak graduate",
          ev_canary(outcomes_timpang)["shadow"]["decision"]
          ["status"] == "CONTINUE")
    outcomes_tanpa_epoch = [
        {"detected": True, "kelas": kelas}
        for kelas in TEMPLATE_CLASSES for _ in range(5)]
    check("berlabel kelas tanpa epoch: tidak graduate",
          ev_canary(outcomes_tanpa_epoch)["shadow"]["decision"]
          ["status"] == "CONTINUE")
    outcomes_batas = [
        {"detected": j < 4, "kelas": kelas, "epoch": 1}
        for kelas in TEMPLATE_CLASSES for j in range(5)]
    check("batas persis support 5 recall/kelas 0,80: GRADUATE",
          ev_canary(outcomes_batas)["shadow"]["decision"]["status"]
          == "GRADUATE")
    agg_gate = canary_aggregate(outcomes_seimbang20)
    check("agregat: segment_recall + support/recall per kelas",
          agg_gate["segment_recall"] == 1.0
          and agg_gate["class_count"] == 4
          and agg_gate["min_class_support"] == 5
          and agg_gate["min_class_recall"] == 1.0
          and agg_gate["epoch_present"] is True
          and all(agg_gate["per_kelas"][k]["support"] == 5
                  and agg_gate["per_kelas"][k]["recall"] == 1.0
                  for k in TEMPLATE_CLASSES))
    check("bukti canary parsial tanpa segment_n ditolak",
          raises(lambda: shadow_decision(
              300, canary_labeled=True, **grad)))
    check("recall segmen x n bukan bulat ditolak",
          raises(lambda: shadow_decision(
              300, canary_segment_n=20, canary_recall=0.81,
              canary_labeled=True, canary_epoch_present=True,
              canary_class_count=4, canary_min_class_support=5,
              canary_min_class_recall=0.8, **grad)))

    # --- Ronde4 EGM3-2: cek silang metrics-only ---
    check("fb+missed eligible 200+200 > n=300 ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_eligible_n=200,
                          missed_eligible_n=200))))
    check("fb_ess+missed_ess > n tanpa denominator ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_eligible_n=None,
                          missed_eligible_n=None,
                          fb_ess=200, missed_ess=200))))
    check("ESS fb 30/100 tidak layak (min ~55,6): halt ditolak",
          raises(lambda: shadow_decision(
              100, fb_upper95=0.90, fb_eligible_n=100,
              fb_ess=30)))
    check("ESS label 100/300 tidak layak bobot {2,10} ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, label_ess=100))))
    kw_tanpa_titik = dict(grad)
    del kw_tanpa_titik["macro_f1"]
    check("lower95 tanpa titik macro: tidak graduate",
          shadow_decision(300, **kw_tanpa_titik)["status"]
          == "CONTINUE")
    check("ece > sqrt(brier) ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, ece=0.05, brier=0.001))))
    check("fb_upper95 di bawah lantai Wilson ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_estimate=0.0,
                          fb_upper95=0.01))))
    check("fb_upper95 di atas lantai Wilson diterima",
          shadow_decision(
              300, **dict(grad, fb_estimate=0.0,
                          fb_upper95=0.04))["status"]
          == "GRADUATE")

    # process_time + wall longgar seperti di atas: cap-dulu = CPU
    # kecil; wall ketat <1 dtk rapuh terhadap beban mesin.
    # --- Ronde4 EGM3-3: DoS kunci HMAC + JSON lebar ---
    kunci128 = bytes((i * 37 + 11) % 256 for i in range(128))
    check("kunci HMAC tepat 128 byte diterima",
          len(pool_commitment("v", SEED_A, kunci128)) == 64)
    check("kunci HMAC 129 byte ditolak (cap 32..128)",
          raises(lambda: pool_commitment(
              "v", SEED_A, kunci128 + b"x")))
    cpu0 = _time.process_time()
    wall0 = _time.perf_counter()
    kunci_raksasa_ditolak = raises(lambda: pool_commitment(
        "v", SEED_A, bytes((i * 37 + 11) % 256
                           for i in range(200000))))
    cpu = _time.process_time() - cpu0
    wall = _time.perf_counter() - wall0
    check("kunci HMAC 200k byte ditolak cepat "
          "(CPU<1 dtk, wall<10, cap dulu) "
          f"[cpu={cpu:.3f} wall={wall:.3f}]",
          kunci_raksasa_ditolak and cpu < 1 and wall < 10)
    check("scan JSON list 100001 elemen ditolak",
          raises(lambda: _scan_json_bersih(
              {"x": [0] * (MAX_JSON_LIST + 1)})))
    check("scan JSON list bersarang lebar ditolak",
          raises(lambda: _scan_json_bersih(
              {"x": [[0] * (MAX_JSON_LIST + 1)]})))
    check("scan JSON dict >1024 kunci ditolak",
          raises(lambda: _scan_json_bersih(
              {f"k{i}": 0 for i in range(MAX_JSON_DICT_KEYS + 1)})))
    check("scan JSON list tepat cap diterima",
          _scan_json_bersih({"x": [0] * MAX_JSON_LIST}) is None)
    cpu0 = _time.process_time()
    wall0 = _time.perf_counter()
    lebar_ditolak = raises(lambda: _scan_json_bersih(
        {"x": [0] * 2000000}))
    cpu = _time.process_time() - cpu0
    wall = _time.perf_counter() - wall0
    check("scan JSON list 2 juta ditolak cepat "
          "(CPU<1 dtk, wall<10) "
          f"[cpu={cpu:.3f} wall={wall:.3f}]",
          lebar_ditolak and cpu < 1 and wall < 10)

    # --- Ronde4 catatan: seed turunan/binding parsial/kunci kosong ---
    for nama_turunan, shadow_turunan in (
            ("canary + sufiks", SEED_A + "-shadow"),
            ("32 char pertama canary", SEED_A[:32]),
            ("canary terbalik", SEED_A[::-1]),
            ("canary berpemisah",
             "-".join(SEED_A[i:i + 8]
                      for i in range(0, len(SEED_A), 8))),
            ("substring 16 char canary",
             "xx" + SEED_A[10:26] + "yy")):
        check(f"shadow_seed turunan trivial ditolak: {nama_turunan}",
              raises(lambda st=shadow_turunan: build_plan({
                  "canary_seed": SEED_A, "shadow_seed": st,
                  "pool_version": "pool-v1"})))
    check("binding records parsial 1/2 ditolak",
          raises(lambda: shadow_metrics_from_records([
              {"edge": False, "false_blocker": False,
               "id": "a", "content_hash": "a" * 64},
              {"edge": False, "false_blocker": False}])))
    check("binding records semua terikat diterima",
          shadow_metrics_from_records([
              {"edge": False, "false_blocker": False,
               "id": "a", "content_hash": "a" * 64},
              {"edge": False, "false_blocker": True,
               "id": "b", "content_hash": "b" * 64}])
          ["n_bound_records"] == 2)
    check("kunci kosong eksplisit agregat ditolak",
          raises(lambda: canary_aggregate(
              [True], pool_version="v", seed=SEED_A, key=b"")))
    check("kunci kosong eksplisit plan ditolak",
          raises(lambda: build_plan(
              {"canary_seed": SEED_A, "pool_version": "v"},
              key=b"")))
    check("kunci kosong eksplisit evaluate shadow-only ditolak",
          raises(lambda: build_evaluate(
              {"shadow": {"metrics": {"n": 100}}}, key=b"")))

    # --- Ronde5 EGM4: exact vs macro mustahil graduate ---
    check("exact 0,85 + macro 0,92 (2 kelas) ditolak defisit",
          raises(lambda: shadow_decision(
              300, **dict(grad, exact=0.85))))
    check("exact 0,85 + macro 1 ditolak (iff)",
          raises(lambda: shadow_decision(
              300, **dict(grad, exact=0.85, macro_f1=1.0))))
    check("exact 1 + macro 0,92 ditolak (iff)",
          raises(lambda: shadow_decision(
              300, **dict(grad, exact=1.0))))
    check("exact 1 + macro 1 sah GRADUATE",
          shadow_decision(300, **dict(
              grad, exact=1.0, macro_f1=1.0,
              macro_f1_lower95=0.95))["status"] == "GRADUATE")
    check("exact 0,90 + macro 0,90 tepat batas defisit sah",
          shadow_decision(300, **dict(
              grad, exact=0.90, macro_f1=0.90))["status"]
          == "GRADUATE")
    check("exact 0,90 + macro 0,91 lewat batas defisit ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, exact=0.90, macro_f1=0.91))))
    kw_lower_saja = dict(grad, exact=0.90,
                         macro_f1_lower95=0.95)
    del kw_lower_saja["macro_f1"]
    check("lower95 0,95 + exact 0,90 tanpa titik ditolak",
          raises(lambda: shadow_decision(300, **kw_lower_saja)))
    kw_tanpa_kelas = dict(grad, exact=0.85)
    del kw_tanpa_kelas["label_class_count"]
    check("exact/macro tanpa class_count: tak ditolak, "
          "tak graduate",
          shadow_decision(300, **kw_tanpa_kelas)["status"]
          == "CONTINUE")

    # --- Ronde5: ESS gabungan satu populasi ---
    check("label ESS=n seragam + fb campuran ditolak gabungan",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_eligible_n=200,
                          fb_ess=1200.0 ** 2 / 10400.0))))
    check("prob ESS=n seragam + label campuran ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, label_ess=608.0 ** 2 / 1296.0,
                          exact=0.9375))))
    check("ESS campuran konsisten satu populasi diterima",
          shadow_decision(
              300, **dict(grad, fb_ess=208.0 ** 2 / 496.0,
                          label_ess=608.0 ** 2 / 1296.0,
                          prob_ess=608.0 ** 2 / 1296.0,
                          exact=0.9375))["status"] == "CONTINUE")
    check("fb+missed campuran rebut kolam edge ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_ess=ess_mungil_100,
                          missed_ess=ess_mungil_100,
                          label_ess=ess_mungil_300,
                          prob_ess=ess_mungil_300,
                          exact=2840.0 / 2992.0,
                          missed_critical=92.0 / 992.0))))
    check("populasi seragam + fb_ess tak bulat tanpa den "
          "ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_eligible_n=None,
                          fb_ess=99.5))))

    # --- Ronde5: granularitas estimasi denominator ---
    check("missed 0,095 denominator seragam 100 ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, missed_critical=0.095))))
    check("exact 0,951 denominator seragam 300 ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, exact=0.951))))
    check("fb_estimate 0,015 denominator seragam 100 ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_estimate=0.015,
                          fb_upper95=0.07))))
    kw_gran_seragam = dict(grad, fb_estimate=0.015,
                           fb_upper95=0.07)
    del kw_gran_seragam["fb_ess"]
    check("granularitas seragam berlaku walau fb_ess absen "
          "(label menutupi n)",
          raises(lambda: shadow_decision(300, **kw_gran_seragam)))
    check("missed 0,095 denominator campuran b=99 ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, missed_ess=ess_mungil_100,
                          label_ess=ess_mungil_300,
                          prob_ess=ess_mungil_300,
                          exact=2840.0 / 2992.0,
                          missed_critical=0.095))))

    # --- Ronde5: API canary recall segmen vs min kelas ---
    canary_api = dict(canary_segment_n=20, canary_recall=1.0,
                      canary_labeled=True,
                      canary_epoch_present=True,
                      canary_class_count=4,
                      canary_min_class_support=5,
                      canary_min_class_recall=0.8)
    check("API canary segmen recall 1 + min kelas 0,8 ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, **canary_api))))
    check("API canary segmen 0,95 + min kelas 0,8 sah "
          "GRADUATE",
          shadow_decision(300, **dict(
              grad, **dict(canary_api, canary_recall=0.95)))
          ["status"] == "GRADUATE")
    check("API canary class_count 2 + min support 5 ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, **dict(
                  canary_api, canary_class_count=2,
                  canary_min_class_recall=0.0)))))
    check("API canary 4 kelas + min support 0 ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, **dict(
                  canary_api, canary_min_class_support=0,
                  canary_min_class_recall=0.0)))))
    check("API canary 2 kelas min 0/0 recall segmen 1: "
          "CONTINUE",
          shadow_decision(300, **dict(grad, **dict(
              canary_api, canary_class_count=2,
              canary_min_class_support=0,
              canary_min_class_recall=0.0)))["status"]
          == "CONTINUE")
    check("API canary min recall 0,81 support 5 ditolak "
          "granularitas",
          raises(lambda: shadow_decision(
              300, **dict(grad, **dict(
                  canary_api, canary_recall=0.95,
                  canary_min_class_recall=0.81)))))

    # --- Ronde6 EGM5: kandidat b tersaring kompatibel gabungan ---
    # Label den 160 ESS 100: kandidat b {10, 60} (ESS sama).
    # Prob den 300 b=30 memaksa B=30, jadi hanya b=10 yang
    # kompatibel gabungan. Exact 0,9525 hanya layak
    # granularitas pada b=60 (381/400), exact 0,95 layak
    # pada b=10 (190/200).
    ess_prob_b30 = 840.0 ** 2 / 4080.0
    check("kandidat b tersaring kompatibel gabungan {10}",
          _joint_ess_candidates(
              300, [("label_ess", 160, 100),
                    ("prob_ess", 300, ess_prob_b30)])
          == {"label_ess": {10}, "prob_ess": {30}})
    check("exact hanya layak b tak kompatibel ditolak",
          raises(lambda: shadow_decision(
              300, exact=0.9525, label_n=160, label_ess=100,
              prob_n=300, prob_ess=ess_prob_b30)))
    check("exact layak b kompatibel diterima",
          shadow_decision(
              300, exact=0.95, label_n=160, label_ess=100,
              prob_n=300, prob_ess=ess_prob_b30)["status"]
          == "CONTINUE")

    # --- Ronde6: denominator hilang, batas dari ESS+n ---
    check("support label 2x200 denominator hilang ditolak",
          raises(lambda: shadow_decision(
              300, label_class_count=2,
              label_min_class_support=200)))
    check("support label 2x150 denominator hilang sah",
          shadow_decision(
              300, label_class_count=2,
              label_min_class_support=150)["status"]
          == "CONTINUE")
    check("support prob 200 denominator hilang ditolak",
          raises(lambda: shadow_decision(
              300, prob_min_outcome_support=200)))
    check("support label 2x100 + ESS 100 den hilang ditolak "
          "(den <= 180 dari ESS)",
          raises(lambda: shadow_decision(
              300, label_class_count=2,
              label_min_class_support=100, label_ess=100)))
    check("support label 2x90 + ESS 100 den hilang sah",
          shadow_decision(
              300, label_class_count=2,
              label_min_class_support=90,
              label_ess=100)["status"] == "CONTINUE")
    for ess_mustahil in (99.5, 299.5, 0.5):
        check(f"fb_ess {ess_mustahil} denominator hilang "
              "ditolak (tanpa den layak)",
              raises(lambda e=ess_mustahil: shadow_decision(
                  300, fb_ess=e)))
    check("fb_ess 100 denominator hilang sah",
          shadow_decision(300, fb_ess=100)["status"]
          == "CONTINUE")
    check("exact 0,951 ESS 300 den hilang n=300 ditolak "
          "(den terpaksa 300 seragam)",
          raises(lambda: shadow_decision(
              300, exact=0.951, label_ess=300)))
    check("exact 0,95 ESS 300 denominator hilang sah",
          shadow_decision(
              300, exact=0.95, label_ess=300)["status"]
          == "CONTINUE")
    check("missed 0,0951 ESS 100 denominator hilang ditolak",
          raises(lambda: shadow_decision(
              300, missed_critical=0.0951, missed_ess=100)))
    check("missed 0,095 ESS 100 den hilang sah (den 160)",
          shadow_decision(
              300, missed_critical=0.095,
              missed_ess=100)["status"] == "CONTINUE")
    check("missed 0,095 den+ESS hilang n=10 ditolak",
          raises(lambda: shadow_decision(
              10, missed_critical=0.095)))
    check("missed 0,095 den+ESS hilang n=300 sah (19/200)",
          shadow_decision(
              300, missed_critical=0.095)["status"]
          == "CONTINUE")
    check("missed 0,0951 den 100 ESS hilang ditolak "
          "granularitas semua b",
          raises(lambda: shadow_decision(
              300, missed_critical=0.0951,
              missed_eligible_n=100)))
    check("missed 0,095 den 100 ESS hilang sah (b=25)",
          shadow_decision(
              300, missed_critical=0.095,
              missed_eligible_n=100)["status"] == "CONTINUE")
    # Penghindaran graduate lewat denominator hilang:
    # label+prob ESS 600 pada n=600 memaksa den 600 seragam
    # (B 0/600), fb/missed campuran den 300 b=150 memaksa
    # B=300 — gabungan mustahil walau semua ambang lolos.
    ess_campur_300_b150 = 1800.0 ** 2 / 15600.0
    check("graduate den label+prob hilang + fb campuran "
          "ditolak gabungan",
          raises(lambda: shadow_decision(
              600, **dict(
                  grad, fb_eligible_n=300,
                  missed_eligible_n=300, label_n=None,
                  prob_n=None, fb_ess=ess_campur_300_b150,
                  missed_ess=ess_campur_300_b150,
                  label_ess=600, prob_ess=600,
                  missed_critical=0.05))))
    check("graduate den label+prob hilang seragam sah",
          shadow_decision(
              600, **dict(grad, label_n=None, prob_n=None,
                          label_ess=600,
                          prob_ess=600))["status"]
          == "GRADUATE")
    check("label 1 kelas support 30 label_n 300 ditolak "
          "(den persis support)",
          raises(lambda: shadow_decision(
              300, label_class_count=1,
              label_min_class_support=30, label_n=300)))
    check("label 1 kelas support 30 den hilang ESS 30 sah",
          shadow_decision(
              300, label_class_count=1,
              label_min_class_support=30, label_ess=30,
              exact=1.0, macro_f1=1.0)["status"]
          == "CONTINUE")

    # --- Ronde6: batas bawah diskret recall segmen canary ---
    check("batas diskret segmen 5 s1 r0,5 = [4, 4]",
          _canary_segment_bounds(5, 1, 0.5) == (4, 4))
    check("batas diskret segmen 20 s5 r0,8 = [16, 19]",
          _canary_segment_bounds(20, 5, 0.8) == (16, 19))
    canary_diskret = dict(
        canary_labeled=True, canary_epoch_present=True,
        canary_class_count=4)
    check("API canary segmen 5 recall 0,6 min 0,5 ditolak "
          "batas bawah diskret",
          raises(lambda: shadow_decision(
              300, canary_segment_n=5, canary_recall=0.6,
              canary_min_class_support=1,
              canary_min_class_recall=0.5,
              **canary_diskret)))
    check("API canary segmen 5 recall 0,8 min 0,5 sah",
          shadow_decision(
              300, canary_segment_n=5, canary_recall=0.8,
              canary_min_class_support=1,
              canary_min_class_recall=0.5,
              **canary_diskret)["status"] == "CONTINUE")
    check("API canary segmen 13 recall 3/13 min 0,1 ditolak "
          "batas bawah diskret",
          raises(lambda: shadow_decision(
              300, canary_segment_n=13, canary_recall=3 / 13,
              canary_min_class_support=1,
              canary_min_class_recall=0.1,
              **canary_diskret)))
    check("API canary segmen 13 recall 4/13 min 0,1 sah",
          shadow_decision(
              300, canary_segment_n=13, canary_recall=4 / 13,
              canary_min_class_support=1,
              canary_min_class_recall=0.1,
              **canary_diskret)["status"] == "CONTINUE")
    check("API canary min recall 0,81 s5 tanpa recall segmen "
          "ditolak (tak terwujud)",
          raises(lambda: shadow_decision(
              300, canary_segment_n=20,
              canary_min_class_support=5,
              canary_min_class_recall=0.81,
              **canary_diskret)))
    check("API canary segment_n 0 class_count 4 ditolak",
          raises(lambda: shadow_decision(
              300, canary_segment_n=0, canary_class_count=4,
              canary_min_class_support=0,
              canary_min_class_recall=0.0)))

    # --- Ronde7 EGM6: lantai Wilson tanpa estimasi + Brier 0 ---
    # Lantai tanpa fb_estimate = lantai estimasi 0:
    # z^2/(ESS+z^2); ESS 100 -> 0,03699. Upper95 0,01 pada
    # vektor graduate tanpa estimasi dulu GRADUATE.
    check("fb_upper95 0,01 ESS 100 tanpa fb_estimate ditolak "
          "lantai Wilson estimasi 0",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_upper95=0.01))))
    check("fb_upper95 0,04 ESS 100 tanpa fb_estimate "
          "GRADUATE (di atas lantai 0,0370)",
          shadow_decision(
              300, **dict(grad, fb_upper95=0.04))["status"]
          == "GRADUATE")
    check("fb_upper95 tepat lantai Wilson ESS 100 tanpa "
          "estimasi GRADUATE",
          shadow_decision(
              300, **dict(grad, fb_upper95=wilson_ci(0, 100)[1]))
          ["status"] == "GRADUATE")
    check("fb_upper95 0,01 ESS hilang den 100 tanpa estimasi "
          "ditolak (kap ESS denominator)",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_upper95=0.01, fb_ess=None))))
    check("fb_upper95 0,01 den+ESS hilang missed den 100 "
          "ditolak (kap ESS 200, lantai 0,0189)",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_upper95=0.01, fb_ess=None,
                          fb_eligible_n=None))))
    check("fb_upper95 0,02 den+ESS hilang missed den 100 sah "
          "CONTINUE",
          shadow_decision(
              300, **dict(grad, fb_upper95=0.02, fb_ess=None,
                          fb_eligible_n=None))["status"]
          == "CONTINUE")
    check("fb_upper95 0,01 tanpa estimasi/ESS/den n=300 "
          "ditolak (kap ESS n, lantai 0,0126)",
          raises(lambda: shadow_decision(300, fb_upper95=0.01)))
    check("fb_upper95 0,02 tanpa estimasi/ESS/den n=300 sah",
          shadow_decision(300, fb_upper95=0.02)["status"]
          == "CONTINUE")
    check("fb_upper95 0,015 missed den 200 ditolak lantai "
          "kap ESS disjoint 100",
          raises(lambda: shadow_decision(
              300, fb_upper95=0.015, missed_eligible_n=200)))
    check("fb_upper95 0,04 missed den 200 sah CONTINUE",
          shadow_decision(300, fb_upper95=0.04,
                          missed_eligible_n=200)["status"]
          == "CONTINUE")
    # Estimasi hadir, ESS hilang: lantai Wilson estimasi pada
    # kap ESS denominator (0,02/100 -> hi 0,0700).
    check("fb_upper95 0,05 estimasi 0,02 ESS hilang den 100 "
          "ditolak lantai Wilson kap ESS",
          raises(lambda: shadow_decision(
              300, **dict(grad, fb_upper95=0.05,
                          fb_estimate=0.02, fb_ess=None))))
    # Ronde 8: diterima (bukan InputError) tetapi HALT —
    # upper95 0,08 > 0,05 dan denominator 100 membuktikan
    # ESS >= 55,559 walau ESS dihilangkan.
    check("fb_upper95 0,08 estimasi 0,02 ESS hilang den 100 "
          "sah diterima, HALT terbukti",
          shadow_decision(
              300, **dict(grad, fb_upper95=0.08,
                          fb_estimate=0.02, fb_ess=None))["status"]
          == "HALT")
    # Brier tepat 0: prob = outcome tiap record, nilai prob
    # hanya {0, 1} — distinct > 2 mustahil (dulu GRADUATE).
    for distinct_mustahil in (3, 10):
        check(f"brier 0 distinct {distinct_mustahil} ditolak",
              raises(lambda d=distinct_mustahil: shadow_decision(
                  300, **dict(grad, brier=0.0, ece=0.0,
                              prob_distinct_count=d))))
    check("brier 0 distinct 2 kedua outcome hadir GRADUATE",
          shadow_decision(
              300, **dict(grad, brier=0.0, ece=0.0,
                          prob_distinct_count=2))["status"]
          == "GRADUATE")
    check("brier 0 distinct 1 kedua outcome hadir ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, brier=0.0, ece=0.0,
                          prob_distinct_count=1))))
    check("brier 0 distinct 2 satu outcome absen ditolak",
          raises(lambda: shadow_decision(
              300, **dict(grad, brier=0.0, ece=0.0,
                          prob_distinct_count=2,
                          prob_min_outcome_support=0))))
    check("brier 0 distinct 1 satu outcome absen sah "
          "CONTINUE",
          shadow_decision(
              300, **dict(grad, brier=0.0, ece=0.0,
                          prob_distinct_count=1,
                          prob_min_outcome_support=0))["status"]
          == "CONTINUE")
    check("brier mungil > 0 distinct 3 sah GRADUATE "
          "(hanya tepat 0 yang mustahil)",
          shadow_decision(
              300, **dict(grad, brier=1e-9, ece=0.0,
                          prob_distinct_count=3))["status"]
          == "GRADUATE")

    # --- Ronde8 EGM7: HALT terbukti tanpa ESS + z Wilson ---
    # ESS minimum campuran bobot {2, 10}: denominator 54
    # tepat 30,0 (b=9), 53 hanya 29,446 (b=9), 100 = 55,559
    # (b=17). Menghilangkan ESS tidak menghindar bila
    # denominator sendiri membuktikan ESS >= 30.
    d_halt54 = shadow_decision(300, fb_upper95=0.90,
                               fb_eligible_n=54)
    check("fb upper95 0,90 ESS hilang den 54 HALT "
          "(ESS minimum tepat 30)",
          d_halt54["status"] == "HALT"
          and "terbukti" in d_halt54["halt_reasons"][0])
    check("fb upper95 0,90 ESS hilang den 53 CONTINUE "
          "(ESS minimum 29,446 < 30, kontrol sah)",
          shadow_decision(300, fb_upper95=0.90,
                          fb_eligible_n=53)["status"]
          == "CONTINUE")
    check("fb upper95 0,90 ESS hilang den 100 HALT "
          "(ESS minimum 55,559)",
          shadow_decision(300, fb_upper95=0.90,
                          fb_eligible_n=100)["status"] == "HALT")
    check("missed 0,50 ESS hilang den 54 HALT",
          shadow_decision(300, missed_critical=0.50,
                          missed_eligible_n=54)["status"]
          == "HALT")
    # 45/89 layak granularitas den 53 pada b=9 saja
    # (ESS 29,446): denominator+granularitas tidak
    # membuktikan ESS >= 30, jadi CONTINUE sah. (0,50 pada
    # den 53 malah mustahil granularitas = InputError.)
    check("missed 45/89 ESS hilang den 53 CONTINUE "
          "(b=9, ESS 29,446)",
          shadow_decision(300, missed_critical=45.0 / 89.0,
                          missed_eligible_n=53)["status"]
          == "CONTINUE")
    check("missed 0,50 ESS hilang den 100 HALT",
          shadow_decision(300, missed_critical=0.50,
                          missed_eligible_n=100)["status"]
          == "HALT")
    check("build_evaluate metrics ESS hilang den 100/100 "
          "HALT (pemecah EGM7)",
          build_evaluate({"shadow": {"metrics": {
              "n": 300, "fb_upper95": 0.90,
              "missed_critical": 0.50, "fb_eligible_n": 100,
              "missed_eligible_n": 100}}})
          ["shadow"]["decision"]["status"] == "HALT")
    # Denominator < 54 pun bisa membuktikan lewat
    # granularitas/opsi gabungan: 27/53 hanya layak b=0/53
    # (ESS 53); populasi label seragam memaksa ESS = den.
    check("missed 27/53 ESS hilang den 53 HALT "
          "(granularitas memaksa b=0/53, ESS 53)",
          shadow_decision(300, missed_critical=27.0 / 53.0,
                          missed_eligible_n=53)["status"]
          == "HALT")
    check("fb estimasi 27/53 ESS hilang den 53 HALT "
          "(granularitas memaksa ESS 53)",
          shadow_decision(300, fb_upper95=0.90,
                          fb_estimate=27.0 / 53.0,
                          fb_eligible_n=53)["status"] == "HALT")
    check("fb ESS hilang den 30 + label seragam n HALT "
          "(populasi seragam memaksa ESS = den = 30)",
          shadow_decision(300, fb_upper95=0.90,
                          fb_eligible_n=30, label_n=300,
                          label_ess=300)["status"] == "HALT")
    # Kontrol sah yang tidak boleh ikut HALT: denominator+ESS
    # sama-sama hilang (denominator bisa mungil), bukan
    # checkpoint, metrik tepat ambang (batas ketat).
    check("fb upper95 0,90 den+ESS hilang CONTINUE "
          "(tanpa denominator bukti)",
          shadow_decision(300, fb_upper95=0.90)["status"]
          == "CONTINUE")
    check("fb upper95 0,90 ESS hilang den 100 bukan "
          "checkpoint 350 CONTINUE",
          shadow_decision(350, fb_upper95=0.90,
                          fb_eligible_n=100)["status"]
          == "CONTINUE")
    check("fb upper95 tepat 0,05 ESS hilang den 100 "
          "tidak HALT (batas ketat)",
          shadow_decision(300, fb_upper95=0.05,
                          fb_eligible_n=100)["status"]
          == "CONTINUE")
    check("missed tepat 0,10 ESS hilang den 100 "
          "tidak HALT (batas ketat)",
          shadow_decision(300, missed_critical=0.10,
                          missed_eligible_n=100)["status"]
          == "CONTINUE")
    # ESS eksplisit tetap seperti sebelumnya, termasuk ESS
    # minimum campuran persis pada denominator 100.
    check("fb ESS eksplisit minimum campuran den 100 HALT",
          shadow_decision(
              300, fb_upper95=0.90, fb_eligible_n=100,
              fb_ess=(200.0 + 8 * 17) ** 2
              / (400.0 + 96 * 17))["status"] == "HALT")
    # wilson_ci z: bukan angka hingga positif = InputError
    # (dulu z=-1 lower>upper, nan/inf diam-diam (0, 1),
    # bukan-angka TypeError); z sah tidak berubah.
    for z_rusak in (-1, 0, float("nan"), float("inf"),
                    float("-inf"), "x", True, None):
        check(f"wilson_ci z={z_rusak!r} ditolak",
              raises(lambda zz=z_rusak: wilson_ci(0, 100, z=zz)))
    check("wilson_ci n=0 z=-1 tetap ditolak",
          raises(lambda: wilson_ci(0, 0, z=-1)))
    check("wilson_ci z=2 sah: hi 0/100 = 4/104",
          approx(wilson_ci(0, 100, z=2)[1], 4.0 / 104.0))
    check("wilson_ci z=0,5 sah: hi 0/100 = 0,25/100,25",
          approx(wilson_ci(0, 100, z=0.5)[1], 0.25 / 100.25))
    check("wilson_ci z default tidak berubah",
          approx(wilson_ci(0, 100)[1], 0.03699349820698568,
                 1e-12)
          and approx(wilson_ci(50, 100)[0],
                     0.4038315303659956, 1e-12))

    # --- Ronde9 EGM8: exact_den ditegakkan + z Wilson tipe ---
    # Denominator+ESS hilang dan estimasi subset None (prob
    # est selalu None; label est hanya exact) dulu return
    # None tanpa cek exact_den vs support_lb: metrik hadir
    # (support_lb=1) berdampingan distinct/kelas 0
    # (exact_den=0) lolos CONTINUE. Sekarang InputError di
    # semua cabang, termasuk n raksasa.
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
            ("macro kelas 0",
             dict(macro_f1=0.9, label_class_count=0)),
            ("macro+lower95 kelas 0",
             dict(macro_f1_lower95=0.9, macro_f1=0.92,
                  label_class_count=0)),
            ("lower95 saja kelas 0",
             dict(macro_f1_lower95=0.9, label_class_count=0)),
            # Analog sekelas: min support label 0 berarti
            # subset label kosong (computed min kosong 0,
            # tak kosong >= 1).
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
        check(f"{nama_r9} den+ESS hilang ditolak",
              raises(lambda kw=kw_r9: shadow_decision(300, **kw)))
    for nama_r9, kw_r9 in (
            ("exact kelas 0 n=2000",
             dict(exact=0.9, label_class_count=0)),
            ("macro kelas 0 n=2000",
             dict(macro_f1=0.9, label_class_count=0)),
            ("brier distinct 0 n=2000",
             dict(brier=0.0, prob_distinct_count=0))):
        check(f"{nama_r9} tetap ditolak (bukan CAP_EXCEEDED)",
              raises(lambda kw=kw_r9: shadow_decision(2000, **kw)))
    # Enumerasi den+ESS hilang berbasis batas atas den:
    # exact_den/cap kecil dienumerasi persis walau n=2000.
    check("exact 0,123 label 1 kelas support 30 n=2000 "
          "ditolak granularitas denominator 30",
          raises(lambda: shadow_decision(
              2000, exact=0.123, label_class_count=1,
              label_min_class_support=30)))
    check("exact 0,9 label 1 kelas support 30 n=2000 sah "
          "CAP_EXCEEDED (kontrol)",
          shadow_decision(
              2000, exact=0.9, label_class_count=1,
              label_min_class_support=30)["status"]
          == "CAP_EXCEEDED")
    check("fb_estimate 1/49 cap disjoint 10 n=2000 ditolak",
          raises(lambda: shadow_decision(
              2000, fb_estimate=1.0 / 49.0,
              missed_eligible_n=1990)))
    check("fb_estimate 0,1 cap disjoint 10 n=2000 sah "
          "CAP_EXCEEDED (kontrol)",
          shadow_decision(
              2000, fb_estimate=0.1,
              missed_eligible_n=1990)["status"]
          == "CAP_EXCEEDED")
    # Kontrol sah tidak boleh ikut ditolak: support 0
    # sendirian = subset kosong; prob support outcome 0
    # sah berdampingan metrik (satu outcome absen); label
    # 1 kelas support 30 sah berdampingan macro.
    for nama_r9, kw_r9 in (
            ("distinct 0 sendirian",
             dict(prob_distinct_count=0)),
            ("kelas 0 sendirian", dict(label_class_count=0)),
            ("min support label 0 sendirian",
             dict(label_min_class_support=0)),
            ("kelas 0 + min support 0",
             dict(label_class_count=0,
                  label_min_class_support=0)),
            ("distinct 0 + support outcome 0",
             dict(prob_distinct_count=0,
                  prob_min_outcome_support=0)),
            ("brier support outcome 0 tanpa distinct",
             dict(brier=0.05, prob_min_outcome_support=0)),
            ("macro label 1 kelas support 30",
             dict(macro_f1=0.9, label_class_count=1,
                  label_min_class_support=30)),
            ("brier distinct 1 support outcome 0",
             dict(brier=0.05, prob_distinct_count=1,
                  prob_min_outcome_support=0))):
        check(f"{nama_r9} sah CONTINUE (kontrol ronde 9)",
              shadow_decision(300, **kw_r9)["status"]
              == "CONTINUE")
    # Kontrol yang sudah ditolak sebelum ronde 9 tetap
    # ditolak; celah ini tidak bisa jadi GRADUATE/HALT.
    for nama_r9, kw_r9 in (
            ("distinct 0 + prob_n 10 + brier",
             dict(brier=0.0, prob_distinct_count=0, prob_n=10)),
            ("distinct 0 + prob_ess 10 + brier",
             dict(brier=0.0, prob_distinct_count=0,
                  prob_ess=10)),
            ("distinct 0 + support 0 + brier 0",
             dict(brier=0.0, prob_distinct_count=0,
                  prob_min_outcome_support=0)),
            ("exact kelas 0",
             dict(exact=0.9, label_class_count=0))):
        check(f"{nama_r9} tetap ditolak (kontrol ronde 9)",
              raises(lambda kw=kw_r9: shadow_decision(300, **kw)))
    check("graduation penuh + distinct 0 ditolak "
          "(bukan GRADUATE)",
          raises(lambda: shadow_decision(
              300, **dict(grad, prob_distinct_count=0))))
    check("graduation penuh + kelas 0 ditolak "
          "(bukan GRADUATE)",
          raises(lambda: shadow_decision(
              300, **dict(grad, label_class_count=0))))
    # z Wilson: Decimal/Fraction/int besar diterima via
    # konversi float (identik nilai float-nya); Decimal
    # NaN/inf/negatif/nol dan Fraction nol/negatif ditolak;
    # k/n Decimal/Fraction/int > 10**18 tetap ditolak
    # sesuai docstring.
    from decimal import Decimal as _Dec9
    from fractions import Fraction as _Frac9
    check("wilson_ci z Decimal 1.96 identik float 1.96",
          wilson_ci(50, 100, z=_Dec9("1.96"))
          == wilson_ci(50, 100, z=1.96))
    check("wilson_ci z Fraction 49/25 identik float 1.96",
          wilson_ci(50, 100, z=_Frac9(49, 25))
          == wilson_ci(50, 100, z=1.96))
    check("wilson_ci z int 10**30 = (0, 1) limit float",
          wilson_ci(50, 100, z=10 ** 30) == (0.0, 1.0))
    check("wilson_ci z Decimal 1e999999 = (0, 1)",
          wilson_ci(50, 100, z=_Dec9("1e999999")) == (0.0, 1.0))
    check("wilson_ci z Fraction raksasa = (0, 1)",
          wilson_ci(50, 100, z=_Frac9(10 ** 30, 1))
          == (0.0, 1.0))
    check("wilson_ci z Decimal mungil underflow = (p, p)",
          wilson_ci(50, 100, z=_Dec9("1e-999999"))
          == (0.5, 0.5))
    for z_rusak9 in (_Dec9("NaN"), _Dec9("Infinity"),
                     _Dec9("-1"), _Dec9("0"), _Frac9(0, 1),
                     _Frac9(-1, 2), 1 + 1j):
        check(f"wilson_ci z={z_rusak9!r} ditolak",
              raises(lambda zz=z_rusak9: wilson_ci(0, 100, z=zz)))
    check("wilson_ci k Decimal ditolak (docstring k/n)",
          raises(lambda: wilson_ci(_Dec9(1), 100)))
    check("wilson_ci n Fraction ditolak (docstring k/n)",
          raises(lambda: wilson_ci(1, _Frac9(100, 1))))
    check("wilson_ci k/n int > 10**18 ditolak",
          raises(lambda: wilson_ci(10 ** 19, 10 ** 19)))
    # Formula stabil a = z^2/n: z float besar + n raksasa
    # (a=100) bukan (0, 1); n denormal bukan ZeroDivision.
    lo9, hi9 = wilson_ci(5e307, 1e308, z=1e155)
    check("wilson_ci z=1e155 n=1e308 a=100 persis",
          approx(lo9, 0.5 - math.sqrt(2525.0) / 101.0, 1e-12)
          and approx(hi9, 0.5 + math.sqrt(2525.0) / 101.0,
                     1e-12))
    check("wilson_ci n denormal = (0, 1) tanpa crash",
          wilson_ci(0, 5e-324, z=2) == (0.0, 1.0)
          and wilson_ci(5e-324, 5e-324, z=2) == (0.0, 1.0))

    # --- Ronde10 EGM9: int raksasa in-process tidak crash ---
    # shadow_decision(10**10000) dulu crash ValueError batas
    # digit int->str di reasons CAP_EXCEEDED, dan
    # label_class_count=10**10000 crash yang sama di _echo
    # _denominator (CLI terlindungi cap digit JSON, jalur
    # in-process tidak). Sekarang cap int in-process
    # 10**18 (pola _is_num/seed/epoch/k-n Wilson): n tepat
    # cap tetap CAP_EXCEEDED (kontrol), di atasnya
    # InputError bersih; _echo sendiri tidak crash untuk
    # int/kontainer raksasa.
    H10 = 10 ** 10000
    check("n=10**18 sah CAP_EXCEEDED (kontrol ronde 10)",
          shadow_decision(10 ** 18)["status"] == "CAP_EXCEEDED")
    check("n=10**18+1 ditolak bersih (cap int in-process)",
          raises(lambda: shadow_decision(10 ** 18 + 1)))
    check("n=10**10000 ditolak bersih, bukan crash digit",
          raises(lambda: shadow_decision(H10)))
    check("n=-10**10000 ditolak bersih",
          raises(lambda: shadow_decision(-H10)))
    # Sweep semua argumen shadow_decision: int raksasa di
    # field mana pun (prob/ESS/denominator/support/canary)
    # = InputError, tidak crash selain itu.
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
        check(f"shadow_decision {nama10}=10**10000 ditolak",
              raises(lambda nm=nama10: shadow_decision(
                  300, **{nm: H10})))
    # Kombinasi n raksasa + ESS/denominator/metrik (dulu
    # OverflowError float di helper) tetap InputError.
    for nama10, kw10 in (
            ("n raksasa + fb_ess", dict(fb_ess=100)),
            ("n raksasa + denominator raksasa",
             dict(fb_eligible_n=H10)),
            ("n raksasa + exact/kelas raksasa",
             dict(exact=0.9, macro_f1=0.95,
                  label_class_count=H10)),
            ("n raksasa + fb_upper95/denominator raksasa",
             dict(fb_upper95=0.01, fb_eligible_n=H10))):
        check(f"{nama10} ditolak bersih",
              raises(lambda kw=kw10: shadow_decision(H10, **kw)))
    # Kontrol batas cap denominator/support/injeksi sah.
    check("denominator=10**18 pada n=10**18 CAP (kontrol)",
          shadow_decision(10 ** 18,
                          fb_eligible_n=10 ** 18)["status"]
          == "CAP_EXCEEDED")
    check("kelas=10**18 + exact/macro n=10**18 CAP (kontrol)",
          shadow_decision(10 ** 18, exact=0.9, macro_f1=0.95,
                          label_class_count=10 ** 18)["status"]
          == "CAP_EXCEEDED")
    check("injeksi=10**18 rotasi sah (kontrol)",
          rotation_decision(10 ** 18, 1)["rotate"] is True)
    check("injeksi=10**10000 ditolak bersih",
          raises(lambda: rotation_decision(H10, 1)))
    # _echo tidak crash dan tetap terbatas; nilai normal utuh.
    _selfref10 = []
    _selfref10.append(_selfref10)
    for nama10, nilai10 in (
            ("int raksasa", H10), ("list int raksasa", [H10]),
            ("dict int raksasa", {"x": H10}),
            ("self-referential", _selfref10),
            ("Fraction raksasa", _Frac9(H10, 3))):
        check(f"_echo {nama10} terbatas tanpa crash",
              len(_echo(nilai10)) <= 64)
    check("_echo nilai normal tidak berubah",
          _echo(123) == "123" and _echo(["a"]) == "['a']"
          and _echo(10 ** 18) == str(10 ** 18))
    # build_evaluate in-process: metrics/records/canary
    # int raksasa = InputError bersih di semua posisi.
    for nama10, data10 in (
            ("metrics n raksasa",
             {"shadow": {"metrics": {"n": H10}}}),
            ("metrics denominator raksasa",
             {"shadow": {"metrics": {"n": 300,
                                     "label_n": H10}}}),
            ("metrics support raksasa",
             {"shadow": {"metrics": {"n": 300,
                                     "label_class_count": H10}}}),
            ("metrics n raksasa + records",
             {"shadow": {"records": [{"edge": False}],
                         "metrics": {"n": H10}}}),
            ("metrics denominator raksasa + records",
             {"shadow": {"records": [{"edge": False}],
                         "metrics": {"fb_eligible_n": H10}}}),
            ("metrics support raksasa + records",
             {"shadow": {"records": [{"edge": False}],
                         "metrics": {"label_class_count": H10}}}),
            ("records pi list int raksasa",
             {"shadow": {"records": [{"edge": False,
                                      "pi": [H10]}],
                         "metrics": {"n": 1}}}),
            ("records weight raksasa",
             {"shadow": {"records": [{"edge": False,
                                      "weight": H10}],
                         "metrics": {"n": 1}}}),
            ("canary injeksi raksasa",
             {"canary": {"outcomes": [True],
                         "injections_since_rotation": H10,
                         "days_since_rotation": 1}}),
            ("canary window raksasa",
             {"canary": {"outcomes": [True], "window": H10}})):
        check(f"build_evaluate {nama10} ditolak bersih",
              raises(lambda d=data10: build_evaluate(d)))
    check("build_evaluate n=10**18 CAP (kontrol)",
          build_evaluate({"shadow": {"metrics": {
              "n": 10 ** 18}}})["shadow"]["decision"]["status"]
          == "CAP_EXCEEDED")

    # --- Ronde11 EGM10: subclass jahat in-process ---
    # Subclass int/float/str/list/dict/set/tuple/bytes/
    # Decimal/Fraction yang dunder-nya meledak (repr/str/
    # format/float/eq/hash/iter/getitem/items) dulu crash
    # menembus _echo dan titik format/validasi lain.
    # Sekarang nilai diterima dinormalisasi ke tipe polos
    # di titik validasi: nilai subclass sah = nilai
    # polosnya persis (keputusan/CAP/rotate sama, output
    # tipe polos JSON-serializable), sisanya InputError.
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
        # Kunci dict: hash/eq normal (dict berkunci hash
        # meledak tidak bisa dibangun pemanggil), repr/
        # str/format/len/iter/getitem meledak.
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

    # Pemecah brief persis.
    check("_echo EvilInt tidak crash",
          _echo(_EI11(5)) == "5"
          and _echo([_EI11(5)]) == "[5]")
    check("shadow fb_eligible EvilInt 400 InputError bersih",
          raises(lambda: shadow_decision(
              300, fb_eligible_n=_EI11(400))))
    check("shadow EvilInt 301 = polos 301",
          shadow_decision(_EI11(301)) == shadow_decision(301))
    check("shadow EvilInt 10**18 CAP_EXCEEDED",
          shadow_decision(_EI11(10 ** 18))["status"]
          == "CAP_EXCEEDED")
    check("rotation EvilInt 30 rotate",
          rotation_decision(_EI11(30), 1)["rotate"] is True)
    check("build_evaluate pi EvilFloat sah",
          build_evaluate({"shadow": {"records": [
              {"edge": False, "pi": _EF11(0.1)}],
              "metrics": {"n": _EI11(1)}}})["shadow"]
          ["decision"]["status"] == "CONTINUE")
    check("metrics kunci EvilStr dikenal sah, tak dikenal "
          "InputError bersih",
          build_evaluate({"shadow": {"metrics": {
              _ESK11("n"): 300}}})["shadow"]["decision"]
          ["status"] == "CONTINUE"
          and raises(lambda: build_evaluate(
              {"shadow": {"metrics": {_ESK11("zzz"): 1,
                                      "n": 300}}})))
    # _echo semua subclass + nit tuple/set + repr raksasa
    # tidak dimaterialisasi (Decimal/Fraction digit raksasa
    # diringkas), nilai normal utuh.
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
            ("tuple kosong", (), "()"),
            ("set kosong", set(), "set()"),
            ("frozenset kosong", frozenset(), "frozenset()"),
            ("frozenset", frozenset([1]), "frozenset({1})")):
        check(f"_echo subclass {nama11} = repr polos",
              _echo(nilai11) == harap11)
    check("_echo Decimal/Fraction raksasa diringkas terbatas",
          len(_echo(_Dec11("9" * 5000))) <= 64
          and len(_echo(_Frac11(10 ** 5000, 3))) <= 64
          and _echo(_Dec11("NaN")) == "Decimal('NaN')")
    # Sweep analog: semua kwarg shadow_decision subclass
    # sah = keputusan polos; subclass tipe salah/analog
    # float __float__ meledak di _prob/_ess_value/rotation
    # days = InputError atau keputusan sah, bukan crash.
    for nama11, kw11 in (
            ("prob", dict(fb_upper95=_EF11(0.5))),
            ("ess float", dict(fb_ess=_EF11(100))),
            ("ess int", dict(fb_ess=_EI11(100))),
            ("denominator", dict(fb_eligible_n=_EI11(100))),
            ("support", dict(label_class_count=_EI11(2))),
            ("canary segmen", dict(canary_segment_n=_EI11(20),
                                   canary_recall=_EF11(0.9)))):
        check(f"shadow {nama11} subclass tidak crash",
              shadow_decision(_EI11(300), **kw11)["status"]
              in ("CONTINUE", "HALT", "GRADUATE",
                  "STOP_NO_GRADUATION", "CAP_EXCEEDED"))
    check("rotation days/k/max_days subclass = polos",
          rotation_decision(_EI11(0), _EF11(20))
          == rotation_decision(0, 20.0)
          and rotation_decision(30, 0, k=_EI11(25),
                                max_days=_EF11(14))["rotate"]
          is True)
    check("wilson k/n/z subclass = polos",
          wilson_ci(_EI11(8), _EI11(10), z=_EF11(1.96))
          == wilson_ci(8, 10, z=1.96)
          and wilson_ci(8, 10, z=_EDec11("1.96"))
          == wilson_ci(8, 10, z=1.96)
          and wilson_ci(8, 10, z=_EFrac11(49, 25))
          == wilson_ci(8, 10, z=1.96))
    check("generate/pool/verify subclass = polos",
          generate_canaries(_ES11(SEED_A), _EI11(4))
          == generate_canaries(SEED_A, 4)
          and pool_commitment(_ES11("pool-v1"), _ES11(SEED_A),
                              _EB11(key)) == com
          and verify_commitment("pool-v1", SEED_A, key,
                                _ES11(com)))
    check("rolling/canary aggregate subclass = polos",
          rolling_recall(_EL11([True, False] * 25),
                         window=_EI11(50))["n"] == 50
          and canary_aggregate(_EL11([_ED11(
              detected=True, kelas=_ES11("off_by_one"),
              epoch=_EI11(1))]))["segment_n"] == 1)
    check("select/binding subclass = polos",
          select_shadow(_EL11([_ED11(id=_ES11("a"),
                                     edge=True)]), _EI11(7))
          == select_shadow([{"id": "a", "edge": True}], 7)
          and selection_binding(
              [{"id": _ES11("a"), "edge": True,
                "content_hash": _ES11("a" * 64)}], _ES11("s"))
          == selection_binding(
              [{"id": "a", "edge": True,
                "content_hash": "a" * 64}], "s"))
    check("ipw/brier/ece/macro/weighted subclass = polos",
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
    check("build_plan subclass = polos + JSON polos",
          build_plan(_ED11(canary_seed=_ES11(SEED_A),
                           pool_version=_ES11("pool-v1"),
                           canary_count=_EI11(4)), key=_EB11(key))
          == build_plan({"canary_seed": SEED_A,
                         "pool_version": "pool-v1",
                         "canary_count": 4}, key=key))
    check("output subclass JSON-serializable tipe polos",
          json.loads(json.dumps(shadow_decision(
              _EI11(300), fb_eligible_n=_EI11(100))))["n"]
          == 300
          and type(rotation_decision(
              _EI11(30), _EF11(1))["injections_since_rotation"])
          is int)
    # Struktur in-process self-referential/terlalu dalam
    # berhenti di cap normalisasi, bukan RecursionError.
    _selfref11 = {"shadow": {"metrics": {"n": 300}}}
    _selfref11["x"] = _selfref11
    check("build_evaluate self-referential InputError bersih",
          raises(lambda: build_evaluate(_selfref11)))

    # --- Ronde 12 EGM11: bypass dict berkunci non-string,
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

    # 1. Dict outcome berkunci non-string tidak lagi
    # melewati normalisasi: kelas EvilStr (eq/hash meledak)
    # dan EvilStrK (repr meledak) = nilai polosnya, kunci
    # per_kelas/rolling_per_kelas tipe str polos.
    _agg12 = canary_aggregate([{1: "x", "detected": True,
                                "kelas": _ES11("off_by_one")}])
    check("agg dict non-string kelas EvilStr = polos",
          _agg12 == canary_aggregate(
              [{"detected": True, "kelas": "off_by_one"}])
          and all(type(k) is str for k in _agg12["per_kelas"])
          and all(type(k) is str
                  for k in _agg12["rolling_per_kelas"]))
    check("agg dict non-string kelas/epoch subclass = polos",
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
    check("build_evaluate outcomes dict non-string = polos",
          build_evaluate({"canary": {"outcomes": [
              {1: "x", "detected": True,
               "kelas": _ES11("off_by_one")}]}})
          == build_evaluate({"canary": {"outcomes": [
              {"detected": True, "kelas": "off_by_one"}]}}))
    check("agg segmen dict non-string subclass JSON polos",
          json.loads(json.dumps(canary_aggregate(
              [{1: "x", "detected": True, "kelas": _ESK11(k),
                "epoch": _EI11(1)}
               for k in TEMPLATE_CLASSES] * 5)))
          ["per_kelas"].keys() == set(TEMPLATE_CLASSES))
    # Analog dict non-string di semua posisi lain:
    # InputError kunci string, bukan crash bool/len/eq.
    check("dict non-string records/items/top/nested ditolak",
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
    # len-nya tidak dipanggil sebelum _check_keys.
    check("metrics EvilDict non-string InputError kunci string",
          raises(lambda: build_evaluate(
              {"shadow": {"metrics": _ED11({1: "x",
                                            "n": 300})}}))
          and raises(lambda: build_evaluate(
              {"shadow": {"metrics": {None: "x", "n": 300}}}))
          and build_evaluate({"shadow": {"metrics": _ED11(
              {"n": _EI11(300)})}})["shadow"]["decision"]
          ["status"] == "CONTINUE")
    # 3. hmac_key_unused wajib bool persis; True/False
    # polos semantik warning-nya tidak berubah.
    check("hmac_key_unused subclass/non-bool InputError",
          all(raises(lambda v=v: build_evaluate(
              {"shadow": {"metrics": {"n": 300}}},
              hmac_key_unused=v))
              for v in (_EI11(1), _EI11(0), _ES11("x"),
                        _EL11([1]), 1, "yes", [1]))
          and any("tidak dipakai" in w for w in build_evaluate(
              {"shadow": {"metrics": {"n": 300}}},
              hmac_key_unused=True)["warnings"])
          and build_evaluate(
              {"shadow": {"metrics": {"n": 300}}},
              hmac_key_unused=False)["warnings"] == [])
    check("parameter bool analog subclass InputError bersih",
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
    # 4. Fraction property numerator/denominator meledak:
    # z Wilson + _echo setara nilai polosnya; Decimal
    # property/method override analog.
    check("wilson z Fraction property meledak = polos",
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
    check("wilson z Decimal property meledak = polos",
          wilson_ci(8, 10, z=_EDec12("1.96"))
          == wilson_ci(8, 10, z=1.96)
          and raises(lambda: wilson_ci(8, 10,
                                       z=_EDec12("NaN"))))
    check("_echo Fraction/Decimal property meledak = polos",
          _echo(_EFrac12(3, 2)) == "Fraction(3, 2)"
          and _echo([_EFrac12(3, 2)]) == "[Fraction(3, 2)]"
          and _echo({"a": _EFrac12(3, 2)})
          == "{'a': Fraction(3, 2)}"
          and _echo(_EDec12("1.5")) == "Decimal('1.5')")
    check("Fraction/Decimal analog jalur lain InputError",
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
    # Nit _echo maks/_depth subclass.
    check("_echo maks/depth subclass = polos/default aman",
          _echo("abcdefghij", maks=_EI11(5)) == "'a..."
          and len(_echo("abcdefghij", maks=_EI11(5))) == 5
          and _echo("abc", maks=_ES11("5")) == "'abc'"
          and _echo("abc", maks=True) == "'abc'"
          and _echo("abc", maks=-1) == "'abc'"
          and _echo([1], _depth=_EI11(0)) == "[1]")
    # argv in-process subclass tidak traceback argparse.
    import contextlib as _ctx12
    import io as _io12
    with _ctx12.redirect_stderr(_io12.StringIO()):
        _argv12 = (main(_EL11([])), main(_EI11(1)),
                   main([_EI11(1)]))
    check("main argv subclass exit 2 bersih",
          _argv12 == (2, 2, 2))

    # --- Ronde 13 EGM12: __getattribute__ meledak +
    # spoof property __class__. isinstance berkonsultasi
    # ke __class__ bila type bukan subclass target, jadi
    # GAInt crash di cek bool dan spoof lolos lalu crash
    # TypeError di metode kelas dasar. Sekarang cek tipe
    # berbasis type() (_is): nilai GA sah = polosnya,
    # spoof ditolak InputError/False/exit 2, bool wajib
    # type persis bool.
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

    # Pemecah brief: _echo GAInt = "5" (bukan <_GAI13>),
    # GA semua tipe = repr polos, spoof semua tipe =
    # <_Spoof13> tanpa crash.
    check("_echo GAInt 5 + GA semua tipe = repr polos",
          _echo(_GAI13(5)) == "5"
          and _echo(_GAF13(0.5)) == "0.5"
          and _echo(_GAS13("abc")) == "'abc'"
          and _echo(_GAL13([1, _GAI13(2)])) == "[1, 2]"
          and _echo(_GAD13(a=_GAI13(1))) == "{'a': 1}"
          and _echo(_GAB13(b"ab")) == "b'ab'"
          and _echo(_GADec13("1.5")) == "Decimal('1.5')"
          and _echo(_GAFrac13(3, 2)) == "Fraction(3, 2)"
          and _echo("abcdefghij", maks=_GAI13(5)) == "'a...")
    check("_echo spoof __class__ semua tipe tidak crash",
          all(_echo(_spoof13(c13)) == "<_Spoof13>"
              for c13 in (int, float, str, list, dict, set,
                          tuple, bytes, bool, _Dec11,
                          _Frac11))
          and _echo(_SpoofBoom13()) == "<_SpoofBoom13>")
    # hmac_key_unused GA/spoof = InputError bool persis.
    check("hmac_key_unused GA/spoof InputError bersih",
          all(raises(lambda v=v: build_evaluate(
              {"shadow": {"metrics": {"n": 300}}},
              hmac_key_unused=v))
              for v in (_GAI13(1), _GAF13(1), _GAS13("x"),
                        _GAL13([1]), _GAD13(a=1),
                        _spoof13(bool), _SpoofBoom13())))
    # shadow_decision GA = keputusan polos; spoof di
    # semua slot analog = InputError.
    check("shadow_decision GA semua slot = polos",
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
    check("shadow_decision spoof semua slot InputError",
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
    # aggregate/build GA = polos (kunci output polos),
    # spoof list/dict/detected/kelas = InputError.
    _agg13 = canary_aggregate(_GAL13([_GAD13(
        detected=True, kelas=_GAS13("off_by_one"),
        epoch=_GAI13(1))]))
    check("agg GA list/dict/kelas/epoch = polos",
          _agg13 == canary_aggregate(
              [{"detected": True, "kelas": "off_by_one",
                "epoch": 1}])
          and all(type(k) is str for k in _agg13["per_kelas"]))
    check("agg spoof list/dict/field InputError bersih",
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
    check("build_plan/build_evaluate GA = polos",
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
    check("build spoof dict/metrics/outcomes/items bersih",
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
    # polos; spoof Fraction/Decimal/int/float ditolak.
    check("wilson GA k/n/z Fraction/Decimal = polos",
          wilson_ci(_GAI13(8), _GAI13(10), z=_GAFrac13(49, 25))
          == wilson_ci(8, 10, z=1.96)
          and wilson_ci(8, 10, z=_GADec13("1.96"))
          == wilson_ci(8, 10, z=1.96)
          and wilson_ci(8, 10, z=_GAF13(1.96))
          == wilson_ci(8, 10, z=1.96))
    check("wilson spoof k/n/z InputError bersih",
          all(raises(lambda c=c: wilson_ci(8, 10,
                                           z=_spoof13(c)))
              for c in (int, float, bool, _Dec11, _Frac11))
          and raises(lambda: wilson_ci(_spoof13(int), 10))
          and raises(lambda: wilson_ci(8, _spoof13(int))))
    # Analog jalur lain: rolling/select/records/pairs/
    # rotation/inclusion/generate/pool/verify/main.
    check("rolling/select/records/pairs GA = polos",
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
    check("analog spoof jalur lain InputError bersih",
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
    check("generate/pool/verify GA = polos, spoof False",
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
    check("main argv GA/spoof exit 2 bersih",
          _argv13 == (2, 2, 2, 2))
    # Metaclass jahat: __getattribute__/__subclasscheck__/
    # __instancecheck__ metaclass meledak tidak dipanggil
    # cek type(); subclass-nya berperilaku nilai polos.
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

    check("metaclass jahat subclass = nilai polos",
          _echo(_MetaInt13(5)) == "5"
          and _echo(_GAIntMeta13(5)) == "5"
          and shadow_decision(_MetaInt13(300))
          == shadow_decision(300)
          and canary_aggregate(_MetaList13(
              [{"detected": True,
                "kelas": _MetaStr13("off_by_one")}]))
          ["segment_n"] == 1)
    # Int asli yang __class__-nya mengaku str: diterima
    # sebagai int polosnya, ditolak sebagai str.
    class _IntSpoofStr13(int):
        @property
        def __class__(self):
            return str

    check("int __class__ spoof str: int sah, str ditolak",
          _echo(_IntSpoofStr13(5)) == "5"
          and shadow_decision(_IntSpoofStr13(300))
          == shadow_decision(300)
          and raises(lambda: _str_bersih(
              _IntSpoofStr13(5), "x")))

    # --- Ronde5 minor: echo error raksasa dipotong 64 char ---
    def pesan_error(fn):
        try:
            fn()
        except InputError as exc:
            return str(exc)
        return ""
    msg = pesan_error(lambda: build_plan({
        "canary_seed": SEED_A, "pool_version": "v",
        "z" * 5000: 1}))
    check("echo kunci tak dikenal raksasa dipotong",
          msg and len(msg) < 160 and "z" * 100 not in msg)
    msg = pesan_error(lambda: select_shadow(
        [{"id": "x" * 256, "edge": True},
         {"id": "x" * 256, "edge": False}], 1))
    check("echo id duplikat raksasa dipotong",
          msg and len(msg) < 160 and "x" * 100 not in msg)
    check("_echo memotong tepat 64 char",
          len(_echo("y" * 5000)) == 64
          and _echo("pendek") == "'pendek'")

    # --- CLI subprocess: JSON, exit 2 input rusak ---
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
    check("CLI plan stdin exit 0 + commitment cocok",
          p.returncode == 0
          and json.loads(p.stdout)["pool_commitment"] == com)
    p = cli(["evaluate", "--input", "-"],
            json.dumps({"shadow": {"metrics": {
                "n": 100, "fb_upper95": 0.09,
                "fb_eligible_n": 100, "fb_ess": 100}}}))
    check("CLI evaluate HALT tetap exit 0 (keputusan, bukan error)",
          p.returncode == 0
          and json.loads(p.stdout)["shadow"]["decision"]["status"]
          == "HALT")
    for nama, teks in (
            ("JSON rusak", "{bukan json"),
            ("kunci duplikat atas",
             '{"canary_seed": "x", "canary_seed": "y",'
             ' "pool_version": "v"}'),
            ("kunci duplikat bersarang",
             '{"shadow": {"metrics": {"n": 100, "n": 200}}}'),
            ("NaN", '{"canary_seed": NaN, "pool_version": "v"}'),
            ("angka meluap 1e999",
             '{"shadow": {"metrics": {"n": 300, "exact": 1e999}}}'),
            ("int raksasa",
             '{"shadow": {"metrics": {"n": ' + "9" * 40 + "}}}"),
            ("surrogate di canary_seed",
             '{"canary_seed": "\\ud800x", "pool_version": "v"}'),
            ("surrogate di field terabaikan",
             '{"canary": {"outcomes": [{"detected": true,'
             ' "kelas": "off_by_one", "content": "\\udfff"}]}}'),
            ("metrics list", '{"shadow": {"metrics": []}}'),
            ("metrics string", '{"shadow": {"metrics": "x"}}'),
            ("metrics null", '{"shadow": {"metrics": null}}'),
            ("metrics n bool",
             '{"shadow": {"metrics": {"n": true}}}'),
            ("nesting dalam",
             '{"shadow": {"metrics": {"n": ' + '{"a":' * 100
             + "1" + "}" * 100 + "}}}"),
            ("seed canary lemah int",
             '{"canary_seed": 42, "pool_version": "v"}'),
            ("bukan objek", "[1, 2]"),
            ("kunci tak dikenal",
             '{"canary_seed": "x", "pool_version": "v",'
             ' "ngawur": 1}'),
            ("tipe salah (canary_seed bool)",
             '{"canary_seed": true, "pool_version": "v"}')):
        cmd = "evaluate" if ("shadow" in teks
                             or "canary\":" in teks) else "plan"
        p = cli([cmd, "--input", "-"], teks)
        check(f"CLI {nama} -> exit 2 tanpa traceback",
              p.returncode == 2 and "Traceback" not in p.stderr)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "plan.json"
        f.write_text(json.dumps({"canary_seed": SEED_B,
                                 "pool_version": "v9",
                                 "canary_count": 8}), encoding="utf-8")
        p = cli(["plan", "--input", str(f)], "")
        check("CLI plan dari berkas exit 0, 8 canary 2/kelas",
              p.returncode == 0
              and json.loads(p.stdout)["canary_per_kelas"]
              == {k: 2 for k in TEMPLATE_CLASSES})
        p = cli(["plan", "--input", str(Path(d) / "tidak-ada.json")], "")
        check("CLI berkas hilang -> exit 2", p.returncode == 2)
    p = cli([], "")
    check("CLI tanpa subperintah -> exit 2", p.returncode == 2)

    p = cli(["plan", "--input", "-"],
            json.dumps({"canary_seed": SEED_A,
                        "pool_version": "pool-v1"}),
            env_key="\udcff\udcfe-bukan-utf8")
    check("CLI env HMAC non-UTF8 -> exit 2 tanpa traceback",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["plan", "--input", "-"],
            json.dumps({"canary_seed": SEED_A,
                        "pool_version": "pool-v1"}),
            env_key="pendek")
    check("CLI env HMAC terlalu pendek -> exit 2",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["evaluate", "--input", "-"],
            json.dumps({"shadow": {"metrics": {"n": 100}}}),
            env_key="pendek")
    check("CLI env HMAC rusak tapi tak dipakai: exit 0 + warning",
          p.returncode == 0
          and any("tidak dipakai" in w
                  for w in json.loads(p.stdout)["warnings"]))
    p = cli(["evaluate", "--input", "-"],
            json.dumps({"canary": {
                "pool_version": "pool-v1", "canary_seed": SEED_A,
                "outcomes": [True]}}),
            env_key="pendek")
    check("CLI env HMAC rusak dan dipakai: exit 2",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["evaluate", "--input", "-"],
            '{"shadow": {"metrics": {"n": ' + '{"a":' * 10000
            + "1" + "}" * 10000 + "}}}")
    check("CLI nesting ekstrem -> exit 2 tanpa traceback",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["plan", "--input", "-"],
            json.dumps({"canary_seed": SEED_A,
                        "shadow_seed": SEED_A,
                        "pool_version": "pool-v1",
                        "shadow_items": [{"id": "a",
                                          "edge": True}]}))
    check("CLI seed sama canary+shadow -> exit 2",
          p.returncode == 2 and "Traceback" not in p.stderr)

    p = cli(["plan", "--input", "-"],
            json.dumps({"canary_seed": SEED_A,
                        "pool_version": "pool-v1"}),
            env_key="")
    check("CLI env HMAC kosong dan dipakai -> exit 2",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["evaluate", "--input", "-"],
            json.dumps({"shadow": {"metrics": {"n": 100}}}),
            env_key="")
    check("CLI env HMAC kosong tak dipakai: exit 0 + warning",
          p.returncode == 0
          and any("tidak dipakai" in w
                  for w in json.loads(p.stdout)["warnings"]))
    p = cli(["plan", "--input", "-"],
            json.dumps({"canary_seed": SEED_A,
                        "pool_version": "pool-v1"}),
            env_key="kunci-uji-bukan-rahasia-asli-2026" * 5)
    check("CLI env HMAC >128 byte -> exit 2 (cap kunci)",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["evaluate", "--input", "-"],
            '{"canary": {"outcomes": ['
            + "true," * MAX_JSON_LIST + "true]}}")
    check("CLI JSON list lebar >cap -> exit 2 tanpa traceback",
          p.returncode == 2 and "Traceback" not in p.stderr)
    p = cli(["evaluate", "--input", "-"],
            '{"shadow": {"metrics": {"n": 300, "exact": 1'
            + "0" * 5000 + "e999}}}")
    check("CLI echo angka meluap raksasa dipotong exit 2",
          p.returncode == 2 and len(p.stderr) < 200
          and "0" * 100 not in p.stderr)

    p = cli(["evaluate", "--input", "-"],
            json.dumps({"shadow": {"metrics": {"n": 10 ** 18}}}))
    check("CLI n=10**18 exit 0 CAP_EXCEEDED (kontrol ronde 10)",
          p.returncode == 0
          and json.loads(p.stdout)["shadow"]["decision"]["status"]
          == "CAP_EXCEEDED")
    p = cli(["evaluate", "--input", "-"],
            json.dumps({"shadow": {"metrics": {
                "n": 10 ** 18 + 1}}}))
    check("CLI n=10**18+1 exit 2 bersih (cap int in-process)",
          p.returncode == 2 and "Traceback" not in p.stderr)

    print(f"self-test: OK (canary_shadow: {len(checks)} pemeriksaan — "
          "canary deterministik, rotasi, Wilson/recall, commitment "
          "tanpa bocor, sampling/IPW semua metrik, stopping + "
          "denominator graduation, seed terpisah/entropi, "
          "rolling epoch/kelas, CLI JSON/env exit 2)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
