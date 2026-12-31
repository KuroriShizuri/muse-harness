#!/usr/bin/env python3
"""Build packet validation judge in a way MEKANIS from specification JSON.

Packet TIDAK PERNAH typed repeat: text taken from file through marker.
Fail hard if marker not found (more good fail than packet
that silent-silent lose section).

Usage:
  python3 build_packet.py spec.json -o paket.txt
  python3 build_packet.py --self-test   (test on vector internal)

Specification JSON:
  title: str — title packet (line first)
  context: [str] — line context (optional)
  battery: [str] — number battery, result run directly (optional).
    Line marked [DARI-RINGKASAN] rejected (EGM-B-1; matching
    normalized case/zero-width/fullwidth, EGM-B2-2): claim
    summary must not enter section result-run-directly.
  battery_file: str — file that line-its line become section battery
    (optional; if exists, it MENGGANTIKAN "battery" — way mechanical that
    recommended, so that number battery not typed hand at all:
    write output run to file, then refer file that in here)
  sections: [{file, start, end, heading}] — slice file from start s.d.
    before end; heading replace title section its original (optional).
    If start/end empty, entire file taken.
  evidence: [{id, jenis, sumber, isi}] — entry evidence ber-ID (v1.2).
    id must match ^EV-\\d+$, unique; type wrong one from
    test|diff|quote|number; content limited 600 character (cut mechanical
    + marker [dipotong, lihat EV-xx-full]). Finding judge WAJIB merujuk
    ID evidence this (checked parse_verdict.py). content/source marked
    [DARI-RINGKASAN] rejected (EGM-B-1, normalized) — quote
    diff that load marker that literal tempatnya in sections.
  change_test_map: [{change, tests, note}] — map change -> test (v1.2).
    change: ID change (e.g.. CHG-01); tests: [str] (may empty — slot
    empty dirender explicit "TIDAK ADA TES", not is hidden).
    change/tests/note marked [DARI-RINGKASAN] rejected (EGM-B2-1,
    normalized) — map this section evidence coverage test.
  rubric: str — path file rubric_v1.2.yaml (optional; default
    ../references/rubric_v1.2.yaml relative toward script this). SHA-256
    rubric calculated and written to packet; judge must quote hash that
    in its output (checked parse_verdict.py).
  conflicts: [{id, title, sources, note}] — conflict open structured
    (v1.2). sources diacak with conflict_seed (recorded in packet).
    Marker [DARI-RINGKASAN] in here LOLOS (EGM-B2-1 sweep fix4-b3):
    dirender as conflict that must decided judge, not evidence.
  conflict_seed: int — seed pengacakan sequence source conflict (default 0).
  open_items: [str] — conflict open free (optional; form old,
    remain supported; if conflicts exists, its second dirender). Marker
    [DARI-RINGKASAN] pass, reason equal to conflicts.
  questions: [str] — question for judge (optional)
  T-58 (v1.4 fix7, choice (a) Opus #4): SETIAP packet that built —
  calibration or production — load section "ATURAN TINGKAT BUKTI (H-1)"
  in final, with content rule that equal to §5 rubric, diringkas
  become one sentence.
  Previous H-1 only exists in question (2) calibration, so that judge
  production never its receive even though §5 its mention rule UMUM.
"""
import argparse
import hashlib
import json
import math
import os
import random
import re
import stat as _stat
import sys
import tempfile
from pathlib import Path

EVIDENCE_LIMIT = 600
EVIDENCE_ID_RE = re.compile(r"^EV-\d+$")
EVIDENCE_JENIS = {"tes", "diff", "kutipan", "angka"}
# T-58 (v1.4 fix7, choice (a) Opus #4): rule level evidence H-1 (§5
# rubric) — text that first written in question (2) calibration,
# is added kualifikasi "(if no defect other)" from §5 (T-70,
# v1.4 fix11 — without kualifikasi that H1_RULE throw away one requirement §5).
# Builder this the only choke point packet
# (run_judge building packet its production through build() also; calibration
# through run_calibration/score -> build()), so that H-1 now until to
# judge calibration And production. Do not ubah its sentence without change
# §5 rubric also; hindari word denylist (LEAK_DENYLIST run_calibration).
H1_RULE = ("Rule level evidence: if two source conflict about one pattern "
           "and wrong one quote chapter book ajar (name book + number chapter) temporary "
           "that other only quote list daring without number chapter and without year, "
           "conflict DAPAT is decided from level evidence — change that follow "
           "source berbab book ajar → VALID (if no defect other), that follow "
           "list daring → TIDAK VALID with criterion K-DATA-02.")
H1_HEADING = "## Rule Level EVIDENCE (H-1, §5 rubric — valid for ALL packet, calibration or production)"
HERE = Path(__file__).resolve().parent
DEFAULT_RUBRIC = HERE.parent / "references" / "rubric_v1.2.yaml"


# P59 (Opus chunk2 message 5, Stage 0): slice_file/battery_file/rubric
# first Path.read_text follow symlink — file section symlink to
# /proc/self/environ enter packet judge (leak secret from PR).
# Check small this stand itself (not depend safe_io P56) so that
# can merge duluan: symlink final rejected, realpath below
# /proc,/dev,/sys rejected, symlink parent that mengalihkan to outside
# root permission (repo/cwd/tempdir) rejected, non-regular (FIFO) and
# hardlink rejected (deliberately: checkout/cp -al hardlink must dirujuk
# as file regular nlink=1; consistent with safe_io).
# File regular outside repo remain valid (spec operator). Lomba tukar
# after check not yet closed in here — that region fd-based P56.
_SYSTEM_PREFIXES = ("/dev", "/proc", "/sys")


def _akar_izin():
    """[(lexical, real)] repo, cwd, tempdir (without dedup: position
    tempdir in final used _terkait_root)."""
    akar = []
    try:
        cwd = Path.cwd()
    except OSError:
        cwd = HERE.parent  # cwd terhapus: absolute remain way (B6)
    try:
        tempdir = Path(tempfile.gettempdir())
    except OSError:
        tempdir = cwd
    for cand in (HERE.parent, cwd, tempdir,
                 Path("/tmp"), Path("/private/tmp")):
        akar.append((os.path.abspath(str(cand)),
                     os.path.realpath(str(cand))))
    return akar


def _di_bawah(real, a):
    return real == a or real.startswith(a.rstrip("/") + "/")


def _terkait_akar(target_real, komponen_leksikal, akar):
    # Symlink parent valid only if targetnya inside repo/cwd, or
    # symlink system: its component ancestor/same root permission lexical And
    # targetnya ancestor/same root permission real (/tmp->/private/tmp,
    # /var->/private/var). Link tanam to "/" or to tempdir from
    # in repo not its second -> rejected (EGM B1).
    for _leks, real in akar[:2]:  # repo, cwd only
        if _di_bawah(target_real, real):
            return True
    for leks, real in akar:
        if (_di_bawah(leks, komponen_leksikal)
                and _di_bawah(real, target_real)):
            return True
    return False


def _cek_bentuk_path(text, label):
    # Lane N5d: check lexical form path (directory bare /
    # trailing-slash) dipisah so that pra-check sections/battery_file
    # its run Before is_dir(). First is_dir() hit more first
    # for form bare (".", "..", "./", "../", "/", "//",
    # "/.", "/..") so that Python menjawab "… is directory"
    # whereas Rust (check_path_read) menjawab "path directory
    # rejected" / "path berakhiran '/' rejected" — validitas same-same
    # reject, phrase reason different 16/16 (EGM N5c). Sequence branch same
    # with Rust: component final '.'/'..' first, new '/' in end.
    # Directory real without form that (e.g.. "dir") remain hit
    # is_dir() its after with phrase "… is directory", that
    # now also dicerminkan Rust in read_text_strict.
    if text in (".", "..", "/") or text.rstrip("/").split("/")[-1:] in \
            [[".."], ["."]]:
        raise ValueError(f"{label}: path directory rejected: {text!r}")
    if text.endswith("/") and text != "/":
        raise ValueError(f"{label}: path berakhiran '/' rejected: {text!r}")


def _cek_jalur_baca_aman(path, label):
    if not isinstance(path, (str, os.PathLike)):
        raise ValueError(f"{label}: path must str/PathLike, not "
                         f"{type(path).__name__}")
    try:
        text = os.fspath(path)
    except Exception:
        raise ValueError(f"{label}: __fspath__ must str/bytes")
    if not isinstance(text, str):
        raise ValueError(f"{label}: path must str, not bytes")
    text = "".join(text)  # snapshot str plain
    if any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise ValueError(f"{label}: path load surrogate lone")
    _cek_bentuk_path(text, label)
    if not os.path.isabs(text):
        try:
            Path.cwd()
        except OSError:
            raise ValueError(f"{label}: cwd not available for "
                             f"path relative: {text!r}")
    if not text or "\x00" in text:
        raise ValueError(f"{label}: path empty/null byte rejected: {text!r}")
    real = os.path.realpath(text)
    if any(real == p or real.startswith(p + "/")
           for p in _SYSTEM_PREFIXES):
        raise ValueError(f"{label}: target system/spesial rejected "
                         f"(symlink to /proc,/dev,/sys): {text!r}")
    # Walk component Original (not abspath normalized): ".." after
    # symlink pass from walk lexical even though OS me-resolve-nya
    # after symlink (EGM B2) -> kombinasi that rejected.
    if os.path.isabs(text):
        current = Path(Path(text).anchor)
        parts = Path(text).parts[1:]
    else:
        try:
            current = Path.cwd()
        except OSError:
            raise ValueError(f"{label}: cwd not available for "
                             f"path relative: {text!r}")
        parts = Path(text).parts
    akar = _akar_izin()
    lihat_symlink = False
    for i, part in enumerate(parts):
        if part == "..":
            if lihat_symlink:
                raise ValueError(
                    f"{label}: '..' after symlink rejected: {text!r}")
            current = current / part
            continue
        if part == ".":
            continue
        current = current / part
        try:
            info = os.lstat(current)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"{label} not found: No such file or "
                f"directory: {text!r}")
        except OSError as exc:
            raise ValueError(f"{label} cannot checked "
                             f"({text!r}): {exc.strerror or exc}")
        terakhir = i == len(parts) - 1
        if _stat.S_ISLNK(info.st_mode):
            lihat_symlink = True
            if terakhir:
                raise ValueError(
                    f"{label}: symlink rejected: {text!r} "
                    "(refer file its regular directly)")
            target_real = os.path.realpath(str(current))
            if any(target_real == p or target_real.startswith(p + "/")
                   for p in _SYSTEM_PREFIXES) or not _terkait_akar(
                       target_real, os.path.abspath(str(current)), akar):
                raise ValueError(
                    f"{label}: symlink parent mengalihkan to outside "
                    f"root permission: {text!r}")
        elif terakhir:
            if not _stat.S_ISREG(info.st_mode):
                raise ValueError(
                    f"{label}: not file regular (FIFO/device/"
                    f"directory rejected): {text!r}")
            if info.st_nlink > 1:
                raise ValueError(
                    f"{label}: hardlink rejected: {text!r}")
    return text

def slice_file(path, start=None, end=None):
    path = _cek_jalur_baca_aman(path, "section file")
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise
    except OSError as exc:
        raise ValueError(f"section file cannot read "
                         f"({path!r}): {exc.strerror or exc}")
    if start:
        if start not in text:
            raise ValueError(f"marker early not found in {path}: {start!r}")
        text = text[text.index(start):]
    if end:
        if end not in text:
            raise ValueError(f"marker final not found in {path}: {end!r}")
        text = text[:text.index(end)]
    return text.rstrip() + "\n"


def truncate_evidence(isi, ev_id, limit=EVIDENCE_LIMIT):
    """Batasi content evidence; that more long cut mechanical + marker."""
    if len(isi) <= limit:
        return isi
    return isi[:limit] + f" [cut, see {ev_id}-full]"


def validate_evidence(evidence):
    seen = set()
    for ev in evidence:
        if not isinstance(ev, dict):
            raise ValueError(f"entry evidence not mapping: {ev!r}")
        ev_id = ev.get("id", "")
        if not EVIDENCE_ID_RE.match(str(ev_id)):
            raise ValueError(f"id evidence mismatch ^EV-\\d+$: {ev_id!r}")
        if ev_id in seen:
            raise ValueError(f"id evidence duplicate: {ev_id!r}")
        seen.add(ev_id)
        if ev.get("jenis") not in EVIDENCE_JENIS:
            raise ValueError(f"type evidence not known: {ev.get('jenis')!r} "
                             f"(must wrong one from {sorted(EVIDENCE_JENIS)})")
        if "isi" not in ev or "sumber" not in ev:
            raise ValueError(f"entry evidence {ev_id} must have 'source' and 'content'")
        # EGM-B-1 fix4-b2 + normalization EGM-B2-2 fix4-b3: marker
        # summary (including variant case/zero-width/fullwidth) in
        # content/source evidence rejected — entry evidence is presented
        # as evidence ber-ID, claim [From-RINGKASAN] must not
        # enter through here without verification claim.py. Quote diff
        # that load marker that in a way literal tempatnya in
        # sections, not evidence.
        for _field in ("isi", "sumber"):
            if _memuat_penanda(ev[_field]):
                raise ValueError(
                    f"evidence {ev_id} field '{_field}' load marker "
                    f"{RINGKASAN_MARKER} — claim summary must not "
                    "become evidence; verification through claim.py or "
                    "pindah its quote to sections/context")
    return True


def rubric_sha256(path=None):
    if path:
        if not isinstance(path, (str, os.PathLike)):
            raise ValueError("file rubric: path must str/PathLike, "
                             f"not {type(path).__name__}")
        try:
            _teks_awal = os.fspath(path)
        except Exception:
            raise ValueError("file rubric: __fspath__ must str/bytes")
        if not isinstance(_teks_awal, str):
            raise ValueError("file rubric: path must str, not bytes")
        try:
            _teks_rubrik = _cek_jalur_baca_aman(_teks_awal,
                                                 "file rubric")
        except FileNotFoundError:
            raise ValueError(
                f"file rubric not found: {Path(_teks_awal)}")
        except ValueError as exc:
            if not any(k in str(exc) for k in
                       ("symlink", "sistem", "hardlink", "surrogate",
                        "path must", "__fspath__", "not bytes",
                        # lane N5b: reason trailing-slash/directory
                        # do not ditelan become "not found" —
                        # Rust reject with phrase that same
                        # (parity reason diff_test/09).
                        "berakhiran '/'", "path directory rejected")):
                raise ValueError(
                    "file rubric not found: "
                    f"{Path(_teks_awal)}")
            raise
        p = Path(_teks_rubrik)
    else:
        p = DEFAULT_RUBRIC
        try:
            _cek_jalur_baca_aman(p, "file rubric")
        except FileNotFoundError:
            raise ValueError(f"file rubric not found: {p}")
    try:
        data = p.read_bytes()
    except FileNotFoundError:
        raise ValueError(f"file rubric not found: {p}")
    except OSError as exc:
        raise ValueError(f"file rubric cannot read "
                         f"({p}): {exc.strerror or exc}")
    return p.name, hashlib.sha256(data).hexdigest()


def _seed_int(seed):
    """Reflection seed_as_int Rust (build_packet.rs): int/bool used
    directly; float integral in range i64 -> int; besides that
    ValueError. M-1 (v1.4 fix23a): random.Random(None) not
    deterministic (seed from OS) and random.Random("7") accepted
    Python but rejected Rust — its second divergence parity. M-1
    (v1.4 fix24a, EGM merge-level fix23): int Outside range i64
    also rejected — branch int fix23a not check range,
    even though Rust reject (seed 2**63) and membulatkan band negative
    (seed -2**63-1 -> i64::MIN, packet different)."""
    if isinstance(seed, bool):
        return 1 if seed else 0
    if isinstance(seed, int):
        if -2**63 <= seed < 2**63:
            return seed
        raise ValueError(f"conflict_seed not int: {seed!r}")
    if isinstance(seed, float):
        if math.isfinite(seed) and seed.is_integer() and -2**63 <= seed < 2**63:
            return int(seed)
        raise ValueError(f"conflict_seed not int: {seed!r}")
    raise ValueError(f"conflict_seed not supported: {seed!r}")


def _str_list(v):
    """Reflection str_list Rust (build_packet.rs): list -> [str(x), ...];
    string -> per character; besides that ValueError "value not
    list/string". M-1 (v1.4 fix23a): without this, int/null in key
    list explode TypeError in iteration/join and pass to catch-all
    T-83 (stage=harness-bug), even though this error form spec (C-Config)."""
    if isinstance(v, list):
        return [str(x) for x in v]
    if isinstance(v, str):
        return list(v)
    raise ValueError(f"value not list/string: {v!r}")


def _str_list_opt(spec, kunci):
    """Value key optional as list string; key absent -> [].
    Key HADIR (including null explicit) must list/string — reflection
    req_str_list Rust; null explicit not absent (preseden N2.42)."""
    if kunci not in spec:
        return []
    return _str_list(spec[kunci])


def shuffle_sources(sources, seed):
    """Random sequence source conflict in a way deterministic; seed recorded in packet."""
    out = list(sources)
    random.Random(_seed_int(seed)).shuffle(out)
    return out


# --- §17.1 / Q1(a) round 8: sentinel anti-korupsi tempelan ---
# LLM cannot calculating sha256 or calculating line with andal
# (Opus round 8, Q1) — therefore checksum per section Only berguna for
# harness, and that is requested from judge hanyalah MENYALIN echo sentinel.
# Sentinel: one every 40 line non-empty, is added in early/final each
# section and chunk. Value each sentinel = 3 character heksa first from
# HMAC-SHA256 on block line since sentinel previous, key =
# build_sha (sha256 packet Before sentinel disisipkan). Opt-in through
# spec "sentinels": true — default DEAD so that parity Rust (diff_test)
# and packet calibration 102 case not change.
SENTINEL_EVERY = 40
SENTINEL_RE = re.compile(r"^@@S(\d{4}) ([0-9a-f]{3})@@$")
# Marker claim from summary (Q7(d) round 8) — M-11 fix4 + EGM-B-1
# fix4-b2 + EGM-B2-1 fix4-b3: rejection Narrow PER-FIELD. Marker in
# field naratif/quote (title, context, sections/intersection file,
# questions) NOT claim evidence — its reject make packet contains diff
# repo this itself cannot built (marker that appear literal in
# claim.py, build_packet.py, claim-evidence.md). Marker in
# conflicts/open_items also pass: its second dirender below title
# "CONFLICT Open — WAJIB DIPUTUS HAKIM", become source berpenanda in
# there is presented as claim not yet verified that must
# decided, not as evidence. But marker in field that
# is presented As evidence/result — battery/battery_file (section "result
# run directly, not claim"), evidence[*].content/source (evidence ber-ID
# that must dirujuk finding), and change_test_map[*].change/tests/
# note (section structured map coverage test) — DITOLAK: claim
# summary must not enter section evidence without pass claim.py
# (extract/double also its reject). Matching normalized
# (EGM-B2-2 fix4-b3): case-insensitive, character zero-width discarded,
# fullwidth dilipat to ASCII — variant that readable judge as
# marker that same not pass. Rust mencerminkan rejection +
# normalization that exactly the same; parity second direction locked vector
# diff_test build-packet/10-/25.
RINGKASAN_MARKER = "[DARI-RINGKASAN]"
# Character format not-visible that discarded before matching
# marker: ZWSP, ZWNJ, ZWJ, word joiner, BOM/ZWNBSP, soft hyphen.
_PENANDA_ZERO_WIDTH = frozenset(
    "\u200b\u200c\u200d\u2060\ufeff\u00ad")


def _memuat_penanda(teks):
    """True if text load marker summary after normalization:
    buang zero-width, fold fullwidth (U+FF01-U+FF5E) to ASCII,
    lowercase. Reflection load_marker Rust (build_packet.rs) —
    sequence and set karakternya must exactly the same."""
    norm = []
    for ch in str(teks):
        if ch in _PENANDA_ZERO_WIDTH:
            continue
        o = ord(ch)
        if 0xFF01 <= o <= 0xFF5E:
            ch = chr(o - 0xFEE0)
        norm.append(ch)
    return "[dari-ringkasan]" in "".join(norm).lower()


def _sentinel_tag(build_sha, blok):
    """3 character tag sentinel from HMAC on block line previous."""
    import hmac as _hmac
    return _hmac.new(build_sha.encode("utf-8"),
                     "\n".join(blok).encode("utf-8"),
                     hashlib.sha256).hexdigest()[:3]


def _baris_kritis(baris_no, isi):
    """Classification line critical (Opus Q1(a)): number, separator table,
    line summary runner, side +/- diff. Return type or None."""
    if "|---" in isi:
        return "pemisah-tabel"
    if isi.startswith("+") or (isi.startswith("-") and len(isi) > 1
                              and isi[1] != " "):
        return "diff"
    if isi.startswith("RINGKASAN") or "self-test: OK" in isi:
        return "ringkasan"
    if any(ch.isdigit() for ch in isi):
        return "angka"
    return None


def insert_sentinels(teks, paket_id, build_sha):
    """Sisipkan sentinel + header/footer chunk to packet; return
    (text_new, manifest). Manifest: list sentinel (id, tag, number
    line in packet final, count line block HMAC), sha256 per section,
    count line per block, list line critical. Section = block that
    diawali line '## ' (head before section first = section 0)."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", paket_id or ""):
        raise ValueError(f"packet_id not valid: {paket_id!r}")
    baris = teks.split("\n")
    # Bagi become section (title = line '## ...', None for head).
    seksi = []  # [(judul_or_None, [line])]
    cur_judul, cur = None, []
    for ln in baris:
        if ln.startswith("## "):
            seksi.append((cur_judul, cur))
            cur_judul, cur = ln, []
        else:
            cur.append(ln)
    seksi.append((cur_judul, cur))
    n_seksi = sum(1 for j, _ in seksi if j is not None)
    keluar = [f"=== PAKET {paket_id} | build {build_sha} | "
              f"section {n_seksi} | chunk 1/1 ==="]
    sentinel = []
    sha_seksi = []
    blok = []  # line non-empty since sentinel last (for HMAC)
    no_sentinel = [0]

    def _emit(jenis_blok):
        no_sentinel[0] += 1
        sid = f"S{no_sentinel[0]:04d}"
        tag = _sentinel_tag(build_sha, blok)
        keluar.append(f"@@{sid} {tag}@@")
        sentinel.append({"id": sid, "tag": tag,
                         "baris": len(keluar),
                         "blok_baris": len(blok)})
        blok.clear()

    for judul, isi_seksi in seksi:
        teks_seksi = "\n".join(([judul] if judul else []) + isi_seksi)
        sha_seksi.append({"seksi": len(sha_seksi), "judul": judul or "kepala",
                          "sha256": hashlib.sha256(
                              teks_seksi.encode("utf-8")).hexdigest()})
        if judul is not None:
            keluar.append(judul)
            _emit("awal-seksi")
        for ln in isi_seksi:
            keluar.append(ln)
            if ln.strip():
                blok.append(ln)
                if len(blok) >= SENTINEL_EVERY:
                    _emit("blok-40")
        if judul is not None:
            _emit("akhir-seksi")
    keluar.append(f"=== AKHIR CHUNK 1/1 | sentinel last "
                  f"S{no_sentinel[0]:04d} ===")
    teks_baru = "\n".join(keluar)
    kritis = [{"baris": i + 1, "isi": ln, "jenis": _baris_kritis(i + 1, ln)}
              for i, ln in enumerate(keluar)
              if _baris_kritis(i + 1, ln)]
    manifest = {"paket_id": paket_id, "build_sha": build_sha,
                "packet_sha256": hashlib.sha256(
                    teks_baru.encode("utf-8")).hexdigest(),
                "packet_chars": len(teks_baru), "chunk": "1/1",
                "seksi": n_seksi, "sentinel": sentinel,
                "sha256_per_seksi": sha_seksi,
                "baris_per_blok": [s["blok_baris"] for s in sentinel],
                "baris_kritis": kritis}
    return teks_baru, manifest


def build_with_manifest(spec):
    """Wake up packet + manifest sentinel. Without spec['sentinels'] that
    truthy, manifest contains sentinel empty (packet without sentinel)."""
    mentah = _build_raw(spec)
    paket_id = spec.get("paket_id")
    if not paket_id:
        paket_id = "pkt-" + hashlib.sha256(
            mentah.encode("utf-8")).hexdigest()[:8]
    build_sha = hashlib.sha256(mentah.encode("utf-8")).hexdigest()
    if not spec.get("sentinels"):
        return mentah, {"paket_id": paket_id, "build_sha": build_sha,
                        "packet_sha256": build_sha,
                        "packet_chars": len(mentah), "chunk": "1/1",
                        "seksi": 0, "sentinel": [], "sha256_per_seksi": [],
                        "baris_per_blok": [], "baris_kritis": []}
    return insert_sentinels(mentah, paket_id, build_sha)


def tulis_manifest(manifest, packet_out):
    """Write packet_manifest.json beside file packet. Return
    jalurnya (string)."""
    jalur = Path(packet_out).parent / "packet_manifest.json"
    jalur.parent.mkdir(parents=True, exist_ok=True)
    jalur.write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                     encoding="utf-8")
    return str(jalur)


def render_evidence(evidence):
    lines = ["## EVIDENCE (ID berjangkar — finding judge MUST merujuk ID this)"]
    for ev in evidence:
        isi = truncate_evidence(str(ev["isi"]), str(ev["id"]))
        lines.append(f"- {ev['id']} [{ev['jenis']}] source: {ev['sumber']} — {isi}")
    return lines


def render_change_test_map(entries):
    lines = ["## PETA PERUBAHAN → TEST (slot empty written explicit, not is hidden)"]
    for e in entries:
        # M-1 (v1.4 fix23a): entry not-dict dirender like Rust
        # (e.get -> None -> change "?", tests empty); tests not
        # list/string -> ValueError (reflection str_list Rust).
        if not isinstance(e, dict):
            e = {}
        change = e.get("change", "?")
        _t = e.get("tests")
        tests = _str_list(_t) if _t else []
        note = f" — {e['note']}" if e.get("note") else ""
        # EGM-B2-1 fix4-b3: marker summary (including variant
        # case/zero-width/fullwidth, EGM-B2-2) in change/tests/note
        # rejected — section this map structured coverage test that
        # used judge judge evidence test, class that equal to
        # battery/evidence. Only value that correct-correct dirender
        # that checked (note falsy not dirender).
        for _field, _nilai in (("change", change),
                               ("note", e.get("note"))):
            if _nilai and _memuat_penanda(_nilai):
                raise ValueError(
                    f"change_test_map field '{_field}' load marker "
                    f"{RINGKASAN_MARKER} — claim summary must not "
                    "enter section PETA PERUBAHAN → TEST; verification "
                    "through claim.py or pindah to context/sections")
        for _tes in tests:
            if _memuat_penanda(_tes):
                raise ValueError(
                    f"change_test_map field 'tests' load marker "
                    f"{RINGKASAN_MARKER} — claim summary must not "
                    "enter section PETA PERUBAHAN → TEST; verification "
                    "through claim.py or pindah to context/sections")
        if tests:
            lines.append(f"- {change} → test: {', '.join(str(t) for t in tests)}{note}")
        else:
            lines.append(f"- {change} → TIDAK ADA TES{note}")
    return lines


def _build_raw(spec):
    # M-1 (v1.4 fix23a): spec top-level must dict — reflection Rust
    # (spec.get("title") at non-dict -> "spec not have 'title'").
    # Without this, spec null/int explode TypeError in `"title" not in spec`.
    if not isinstance(spec, dict):
        raise ValueError("spec not have 'title'")
    # T-77 (v1.4 fix16): validation title in here with ValueError that
    # clear — reflection build_packet.rs ("spec not have 'title'" /
    # "title not string"). KeyError from spec["title"] no longer
    # is caught generic in run_judge.main(): KeyError that tersisa
    # is bug harness (B-HARNESS), not C-Config.
    if "title" not in spec:
        raise ValueError("spec not have 'title'")
    if not isinstance(spec["title"], str):
        raise ValueError("title not string")
    # M-1 (v1.4 fix23a): validation form spec other — reflection behavior
    # Rust per form in table M-1 EGM fix22. Key present (including
    # null explicit) must bertipe correct; key absent mean empty.
    if "evidence" in spec and not isinstance(spec["evidence"], list):
        raise ValueError("evidence not list")
    if spec.get("change_test_map") and not isinstance(spec["change_test_map"], list):
        raise ValueError("change_test_map not list")
    # N2.42 (v1.4 fix22): validation type conflicts/sections in here
    # with ValueError that clear — reflection build_packet.rs
    # ("conflicts not list" / "sections not list"). Without this,
    # TypeError/AttributeError from iteration pass to catch-all T-83
    # (stage=harness-bug + traceback), even though this error form spec
    # (C-Config, like title in T-77). Key absent mean empty;
    # value explicit (including null) must list — like Rust.
    if "conflicts" in spec:
        conflicts = spec["conflicts"]
        if not isinstance(conflicts, list):
            raise ValueError("conflicts not list")
        for c in conflicts:
            if not isinstance(c, dict):
                raise ValueError(f"entry conflict not mapping: {c!r}")
    if "sections" in spec:
        sections = spec["sections"]
        if not isinstance(sections, list):
            raise ValueError("sections not list")
        for sec in sections:
            if not isinstance(sec, dict):
                raise ValueError(f"entry section not mapping: {sec!r}")
            # Added parent when merge fix22 (gap canvas B no. 1,
            # class that equal to N2.42): section without 'file' first
            # falling to catch-all T-83 (KeyError, stage=harness-bug);
            # Rust already its reject clean ("section not have 'file'").
            if "file" not in sec:
                raise ValueError("section not have 'file'")
            # M-1 (v1.4 fix23a): file must string; heading that truthy
            # must string — reflection Rust ("section file not string" /
            # "heading not string"). Heading falsy (0/""/null) ignored
            # in second language.
            if not isinstance(sec["file"], str):
                raise ValueError("section file not string")
            # M-3 (v1.4 fix25c, EGM sweep full fix24): file empty or
            # directory first pass until slice_file and explode
            # IsADirectoryError (OSError), even though every error form
            # spec other is ValueError (konvensi F-5/T-77) and Rust
            # reject clean ("cannot read ..."). Path("") is
            # "." (directory work) so that "" caught is_dir() also,
            # but message "empty" more clear than "directory".
            if sec["file"] == "":
                raise ValueError("section file empty")
            # Lane N5d: form bare/trailing-slash first (phrase
            # equal to Rust), new is_dir() for directory real.
            _cek_bentuk_path(sec["file"], "section file")
            if Path(sec["file"]).is_dir():
                raise ValueError(f"section file is directory: {sec['file']!r}")
            _heading = sec.get("heading")
            if _heading and not isinstance(_heading, str):
                raise ValueError("heading not string")
    out = [spec["title"], "=" * 80, ""]
    # (d) hash rubric locked — always written if file rubric exists
    # M-1 (v1.4 fix23a): rubric not-string ignored (use default)
    # — reflection Rust (and_then as_str -> None -> default).
    _rubric = spec.get("rubric")
    if not isinstance(_rubric, str) or not _rubric:
        _rubric = None
    try:
        rname, rhash = rubric_sha256(_rubric)
    except ValueError as exc:
        raise ValueError(f"rubric cannot calculated: {exc}")
    out.append(f"Rubric: {rname} sha256 {rhash}")
    out.append("")
    context = _str_list_opt(spec, "context")
    for line in context:
        out.append(line)
    if context:
        out.append("")
    # Residual 5 fix5 (BREAKING): battery string single first dipecah
    # per character by _str_list (parity terjaga but semantic
    # broken); now battery Only list string, type other rejected.
    # Field list other (context/open_items/questions) not change.
    if "battery" in spec and not isinstance(spec["battery"], list):
        raise ValueError(
            "battery must list string, not string single/type "
            f"other: {spec['battery']!r}")
    # EGM fix5 canvas C: element battery non-string also rejected
    # (first in-string-kan silent-silent by _str_list: [123] -> "123",
    # [None] -> "None" enter section result run directly). Reflection
    # build_packet.rs. Inspection before battery_file replace,
    # same like inspection type above.
    if "battery" in spec:
        for _el in spec["battery"]:
            if not isinstance(_el, str):
                raise ValueError(
                    "battery must list string, element not "
                    f"string: {_el!r}")
    battery = _str_list_opt(spec, "battery")
    # M-1 (v1.4 fix23a): battery_file in-string-kan like Rust (py_str)
    # then read — 123/0/null trying read file "123"/"0"/"None"
    # and fail clean FileNotFoundError (C-Config); "" ignored.
    if "battery_file" in spec:
        _bf = str(spec["battery_file"])
        if _bf:
            # M-3 (v1.4 fix25c, EGM sweep full fix24): battery_file
            # directory first explode IsADirectoryError in read_text;
            # Rust reject clean ("cannot read ...").
            # Lane N5d: form bare/trailing-slash first (phrase
            # equal to Rust), new is_dir() for directory real.
            _cek_bentuk_path(_bf, "battery_file")
            try:
                _bf_dir = Path(_bf).is_dir()
            except OSError as exc:
                raise ValueError(f"battery_file cannot checked "
                                 f"({_bf!r}): {exc.strerror or exc}")
            if _bf_dir:
                raise ValueError(f"battery_file is directory: {_bf!r}")
            _bf = _cek_jalur_baca_aman(_bf, "battery_file")
            try:
                _battery_text = Path(_bf).read_text(encoding="utf-8")
            except FileNotFoundError:
                raise
            except OSError as exc:
                raise ValueError(f"battery_file cannot read "
                                 f"({_bf!r}): {exc.strerror or exc}")
            battery = [ln.rstrip() for ln in
                       _battery_text.splitlines() if ln.strip()]
    # EGM-B-1 fix4-b2 + normalization EGM-B2-2 fix4-b3: marker
    # summary (including variant case/zero-width/fullwidth) in
    # battery final (from spec or battery_file) rejected — section
    # this labeled "result run directly, not claim", become number
    # summary must not enter without verification claim.py.
    # Battery spec that digantikan battery_file not checked
    # (not dirender).
    for _ln in battery:
        if _memuat_penanda(_ln):
            raise ValueError(
                f"battery load marker {RINGKASAN_MARKER} — claim "
                "summary must not enter section Number BATTERY "
                "(result run directly); verification through claim.py or "
                "pindah to context/sections")
    if battery:
        out.append("## Number BATTERY (result run directly, not claim)")
        out.extend(battery)
        out.append("")
    evidence = spec.get("evidence", [])
    if evidence:
        validate_evidence(evidence)
        out.extend(render_evidence(evidence))
        out.append("")
    if spec.get("change_test_map"):
        out.extend(render_change_test_map(spec["change_test_map"]))
        out.append("")
    for sec in spec.get("sections", []):
        heading = sec.get("heading")
        if heading:
            out.append(heading)
        # M-1 (v1.4 fix23a): start/end not-string ignored (use
        # entire file) — reflection Rust (and_then as_str -> None).
        _start = sec.get("start")
        if not isinstance(_start, str):
            _start = None
        _end = sec.get("end")
        if not isinstance(_end, str):
            _end = None
        out.append(slice_file(sec["file"], _start, _end))
        out.append("")
    seed = spec.get("conflict_seed", 0)
    if spec.get("conflicts"):
        out.append("## CONFLICT Open — WAJIB DIPUTUS HAKIM (do not dibiarkan menggantung)")
        out.append(f"(sequence source diacak, seed conflict: {seed} — "
                   "for conflict berstakes high, run 2x with seed different; "
                   "verdict that change marked TIDAK_STABIL)")
        for c in spec["conflicts"]:
            out.append(f"- {c.get('id', '?')}: {c.get('title', '')}")
            # M-1 (v1.4 fix23a): sources must list/string — reflection
            # str_list Rust ("value not list/string"); string mean
            # per character in second language (note EGM N-1 that mention
            # Rust merender one source verified keliru: second side
            # byte-identical at "abc" — probe m1-probe-fix23a.py).
            _sources = _str_list(c["sources"]) if "sources" in c else []
            for s in shuffle_sources(_sources, seed):
                out.append(f"    source: {s}")
            if c.get("note"):
                out.append(f"    note: {c['note']}")
        out.append("")
    open_items = _str_list_opt(spec, "open_items")
    if open_items:
        out.append("## CONFLICT Open — WAJIB DIPUTUS HAKIM (do not dibiarkan menggantung)")
        out.extend(open_items)
        out.append("")
    questions = _str_list_opt(spec, "questions")
    if questions:
        out.extend(questions)
        out.append("")
    # T-58 (v1.4 fix7): H-1 in ALL packet, without requirement — section itself
    # in final packet, after question.
    out.append(H1_HEADING)
    out.append(H1_RULE)
    out.append("")
    teks = "\n".join(out)
    return teks


def build(spec):
    """Wake up packet. spec['sentinels'] truthy -> sentinel Q1(a)
    disisipkan (see build_with_manifest for manifestnya)."""
    teks, _manifest = build_with_manifest(spec)
    return teks


# F-EGM9-1 (v1.4 fix10): "VALID" checked BERBATAS. Substring plain
# "VALID" always pass during "TIDAK VALID" still exists ("VALID" ⊂
# "TIDAK VALID"), so that its disappearing outcome VALID never
# caught guard. Unsur other not have jebakan that same (EGM
# review fix9) and remain checked substring plain.
# T-70 (v1.4 fix11): "defect other" unsur eighth — checked substring
# plain like unsur other (not sub-string from unsur other, no
# jebakan like VALID).
def _unsur_h1_hilang(teks):
    """Unsur normatif H-1 that missing from text (list empty if complete).

    "VALID" is calculated missing if no appearance "valid" that
    NOT section from "not valid" (lookbehind on text lowercased).
    """
    normatif = {"VALID", "TIDAK VALID", "K-DATA-02", "chapter book ajar",
                "list daring", "without number chapter", "without year",
                "defect other"}
    rendah = teks.lower()
    hilang = []
    for k in sorted(normatif):
        if k == "VALID":
            if not re.search(r"(?<!tidak )valid", rendah):
                hilang.append(k)
        elif k.lower() not in rendah:
            hilang.append(k)
    return hilang


def self_test():
    import tempfile
    checks = []

    def check(name, cond, detail=None):
        # EGM-B2-3 fix4-b3: raise explicit, not assert —
        # assert discarded python -O and self-test green without
        # test (green false). All vector through check().
        if not cond:
            raise AssertionError(name if detail is None
                                 else f"{name} :: {detail!r}")
        checks.append(name)

    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "doc.md"
        f.write_text("# Title\n\n## A. Verdict\n\n1. X correct.\n\n## B. Other\n\n2. Y wrong.\n", encoding="utf-8")
        spec = {
            "title": "Packet TEST",
            "context": ["context one line"],
            "battery": ["golden 7/7"],
            "sections": [{"file": str(f), "start": "## A. Verdict",
                          "end": "## B. Other", "heading": "## 1. PUTUSAN"}],
            "open_items": ["X vs Y — putuskan"],
            "questions": ["VALID or TIDAK VALID?"],
        }
        pkt = build(spec)
        check('"Packet TEST" in pkt', "Packet TEST" in pkt)
        check('"1. X correct." in pkt', "1. X correct." in pkt)
        check('slice final fail: section B follow terambil', "2. Y wrong." not in pkt)
        check('"golden 7/7" in pkt', "golden 7/7" in pkt)
        check('hash rubric not dirender', "Rubric: rubric_v1.2.yaml sha256 " in pkt)
        # T-58 (v1.4 fix7): H-1 exists in ALL packet that built —
        # including spec minimal without questions (path production).
        check('section H-1 missing from packet', H1_HEADING in pkt and H1_RULE in pkt)
        pkt_min = build({"title": "T-MINIMAL"})
        check('spec minimal without questions must remain load H-1', H1_HEADING in pkt_min and H1_RULE in pkt_min)
        # F-EGM7-1 (v1.4 fix9): kesesuaian rubric↔packet. H1_RULE is
        # RINGKASAN one sentence from rule §5, NOT sentence that same
        # (claim "same its sentence" in §5/SKILL.md already fixed).
        # Test this arrest penyimpangan if §5 disunting without H1_RULE
        # follow disunting (or sebaliknya): second side must load
        # set normatif that same — trigger, two result, criterion, and
        # kualifikasi. (T-70, v1.4 fix11: set 7 -> 8 unsur, add
        # "defect other" — its without summary throw away one requirement §5.)
        # (F-EGM9-1: unsur "VALID" checked bounded in _unsur_h1_disappearing —
        # substring plain buta because "VALID" ⊂ "TIDAK VALID".)
        rubrik = (HERE.parent / "references" / "rubric-judge.md").read_text(encoding="utf-8")
        awal = rubrik.index("**Rule H-1 (v1.4 fix3")
        akhir = rubrik.index("Rule this is sent to judge Inside packet")
        blok_h1 = rubrik[awal:akhir]
        for sisi, teks in (("§5", blok_h1), ("H1_RULE", H1_RULE)):
            hilang = _unsur_h1_hilang(teks)
            check('assert: not missing', not hilang, f"kesesuaian H-1 fail: {sisi} lose {hilang}")
        # F-EGM9-1 (v1.4 fix10): vector negative permanent — variant
        # synthetic in-memory from text original; helper MUST report
        # unsur that deleted. (P7d/P7e EGM: its disappearing outcome VALID;
        # plus K-DATA-02 and "without year" that already is proven through
        # probe file at fix9. T-70, v1.4 fix11: two vector "defect
        # other" — H1_RULE without kualifikasi + §5 without unsur that.)
        for nama, teks_rusak, harap in (
            ("P7d §5 without outcome VALID",
             blok_h1.replace("→ VALID", "→", 1), ["VALID"]),
            ("P7e H1_RULE without klausa VALID",
             H1_RULE.replace("→ VALID (if no defect other),", "", 1), ["VALID"]),
            ("T-70 H1_RULE without kualifikasi",
             H1_RULE.replace(" (if no defect other)", "", 1), ["defect other"]),
            ("T-70 §5 without 'defect other'",
             blok_h1.replace("defect other", "cacat", 1), ["defect other"]),
            ("§5 without K-DATA-02",
             blok_h1.replace("K-DATA-02", "K-DATA-99", 1), ["K-DATA-02"]),
            ("H1_RULE without K-DATA-02",
             H1_RULE.replace("K-DATA-02", "K-DATA-99", 1), ["K-DATA-02"]),
            ("§5 without 'without year'",
             blok_h1.replace("without number chapter and without year", "without number chapter only", 1),
             ["without year"]),
            ("H1_RULE without 'without year'",
             H1_RULE.replace("without number chapter and without year", "without number chapter only", 1),
             ["without year"]),
        ):
            hilang_rusak = _unsur_h1_hilang(teks_rusak)
            check('assert: harap[0] in disappearing_broken', harap[0] in hilang_rusak, f"vector negative {nama} not living: helper report "
                f"{hilang_rusak}, harap {harap}")
        check('H1_RULE must one sentence (without newline)', "\n" not in H1_RULE)
        # claim false "same its sentence" must not back: not in
        # paragraph pengiriman §5, not in bullet H-1 SKILL.md, not in
        # docstring module this. (Comment H1_RULE about question (2)
        # calibration is updated fix11: H1_RULE first verbatim text Q2 old,
        # now is added kualifikasi "(if no defect other)" (T-70)
        # so that no longer verbatim — see comment H1_RULE.)
        pengiriman = rubrik[akhir:rubrik.index("\n\n", akhir)]
        check("claim 'same its sentence' back in §5", "same its sentence" not in pengiriman)
        skill = (HERE.parent / "SKILL.md").read_text(encoding="utf-8")
        b_awal = skill.index("- **Rule level evidence H-1")
        b_akhir = skill.index("\n- **", b_awal)
        check("claim 'same its sentence' back in SKILL.md", "same its sentence" not in skill[b_awal:b_akhir])
        check("claim 'same its sentence' back in docstring build_packet.py", "same its sentence" not in __doc__)
        # battery_file replace battery (mechanical, without ketik repeat)
        bf = Path(d) / "battery.txt"
        bf.write_text("consistency 42/0\n", encoding="utf-8")
        pkt2 = build({"title": "T", "battery": ["Wrong 0/0"],
                      "battery_file": str(bf)})
        check('"consistency 42/0" in pkt2 and "Wrong 0/0" not in pkt2', "consistency 42/0" in pkt2 and "Wrong 0/0" not in pkt2)
        # marker missing must fail hard
        try:
            build({"title": "T", "sections": [{"file": str(f), "start": "## No"}]})
        except ValueError:
            pass
        else:
            raise AssertionError("marker missing not fail")
        # (a) evidence: cap 600 + marker piece; id duplicate/type wrong fail
        check('truncate_evidence("x" * 600, "EV-01") == "x" * 600', truncate_evidence("x" * 600, "EV-01") == "x" * 600)
        potong = truncate_evidence("y" * 601, "EV-02")
        check('piece.endswith("[cut, see EV-02-full]") and len(piece) == 600 + len(" [cut, ', potong.endswith("[cut, see EV-02-full]") and len(potong) == 600 + len(" [cut, see EV-02-full]"))
        for bad in ([{"id": "EV-1x", "jenis": "tes", "sumber": "s", "isi": "i"}],
                    [{"id": "EV-01", "jenis": "tebak", "sumber": "s", "isi": "i"}],
                    [{"id": "EV-01", "jenis": "tes", "sumber": "s", "isi": "i"},
                     {"id": "EV-01", "jenis": "tes", "sumber": "s", "isi": "i"}]):
            try:
                validate_evidence(bad)
            except ValueError:
                pass
            else:
                raise AssertionError(f"validation evidence should fail: {bad!r}")
        pkt3 = build({"title": "T",
                      "evidence": [{"id": "EV-01", "jenis": "tes", "sumber": "run",
                                    "isi": "golden 7/7"},
                                   {"id": "EV-02", "jenis": "angka", "sumber": "log",
                                    "isi": "z" * 700}],
                      "change_test_map": [{"change": "CHG-01", "tests": ["golden"]},
                                          {"change": "CHG-02", "tests": []}]})
        check('"EV-01 [test] source: run — golden 7/7" in pkt3', "EV-01 [test] source: run — golden 7/7" in pkt3)
        check('"[cut, see EV-02-full]" in pkt3', "[cut, see EV-02-full]" in pkt3)
        check('"CHG-01 → test: golden" in pkt3', "CHG-01 → test: golden" in pkt3)
        check('"CHG-02 → No TEST" in pkt3', "CHG-02 → No TEST" in pkt3)
        # (f) pengacakan conflict: deterministic + seed recorded
        src = ["A", "B", "C", "D"]
        check('shuffle_sources(src, 7) == shuffle_sources(src, 7)', shuffle_sources(src, 7) == shuffle_sources(src, 7))
        check('shuffle_sources(src, 7) != src or len(src) == 1', shuffle_sources(src, 7) != src or len(src) == 1)
        pkt4 = build({"title": "T", "conflict_seed": 7,
                      "conflicts": [{"id": "CONF-1", "title": "X vs Y",
                                     "sources": src, "note": "putuskan"}]})
        check('"seed conflict: 7" in pkt4', "seed conflict: 7" in pkt4)
        check('"CONF-1: X vs Y" in pkt4', "CONF-1: X vs Y" in pkt4)
        # M-1 (v1.4 fix23a): 19 form spec EGM + N-1 + extra — Python
        # must reject clean (ValueError -> stage=config, or
        # FileNotFoundError for battery_file that read) or merender
        # like Rust; Must not TypeError/AttributeError/KeyError
        # (catch-all T-83). f is file section above.
        _m1_err = [
            # (name, spec, fragmen message that must appear)
            ("sections-file-int",
             {"title": "T", "sections": [{"file": 123}]},
             "section file not string"),
            ("sections-heading-int",
             {"title": "T", "sections": [{"file": str(f), "heading": 123}]},
             "heading not string"),
            ("conflicts-sources-int",
             {"title": "T", "conflicts": [{"id": "C1", "sources": 123}]},
             "value not list/string"),
            ("conflicts-sources-null",
             {"title": "T", "conflicts": [{"id": "C1", "sources": None}]},
             "value not list/string"),
            ("change_test_map-string",
             {"title": "T", "change_test_map": "string"},
             "change_test_map not list"),
            ("change_test_map-dict",
             {"title": "T", "change_test_map": {"a": 1}},
             "change_test_map not list"),
            ("change_test_map-tests-int",
             {"title": "T", "change_test_map": [{"change": "C", "tests": 123}]},
             "value not list/string"),
            ("evidence-int",
             {"title": "T", "evidence": 123}, "evidence not list"),
            ("evidence-null",
             {"title": "T", "evidence": None}, "evidence not list"),
            ("evidence-string",
             {"title": "T", "evidence": "string"}, "evidence not list"),
            ("context-int",
             {"title": "T", "context": 123}, "value not list/string"),
            ("context-null",
             {"title": "T", "context": None}, "value not list/string"),
            ("battery-int",
             {"title": "T", "battery": 123}, "battery must list string"),
            ("battery-null",
             {"title": "T", "battery": None}, "battery must list string"),
            ("battery-string",
             {"title": "T", "battery": "golden 7/7"},
             "battery must list string"),
            ("battery-elemen-int",
             {"title": "T", "battery": ["golden 7/7", 123]},
             "battery must list string, element not string"),
            ("battery-elemen-null",
             {"title": "T", "battery": [None]},
             "battery must list string, element not string"),
            ("battery-elemen-bool",
             {"title": "T", "battery": [True]},
             "battery must list string, element not string"),
            ("battery-elemen-daftar",
             {"title": "T", "battery": [["golden 7/7"]]},
             "battery must list string, element not string"),
            ("open_items-int",
             {"title": "T", "open_items": 123}, "value not list/string"),
            ("questions-int",
             {"title": "T", "questions": 123}, "value not list/string"),
            ("conflict_seed-dict",
             {"title": "T", "conflict_seed": {"a": 1},
              "conflicts": [{"id": "C1", "sources": ["A"]}]},
             "conflict_seed not supported"),
            ("conflict_seed-null",
             {"title": "T", "conflict_seed": None,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "conflict_seed not supported"),
            ("conflict_seed-string",
             {"title": "T", "conflict_seed": "7",
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "conflict_seed not supported"),
            ("conflict_seed-2.5",
             {"title": "T", "conflict_seed": 2.5,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "conflict_seed not int"),
            ("conflict_seed-2^63",
             {"title": "T", "conflict_seed": 2**63,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "conflict_seed not int"),
            ("conflict_seed--2^63-1",
             {"title": "T", "conflict_seed": -2**63 - 1,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "conflict_seed not int"),
            ("spec-null", None, "spec not have 'title'"),
            ("spec-int", 123, "spec not have 'title'"),
            ("spec-list", ["T-X"], "spec not have 'title'"),
            # M-3 (v1.4 fix25c, EGM sweep full fix24): file empty /
            # directory first IsADirectoryError, now ValueError. d is
            # directory temp self-test (str(d) so that pass check string).
            ("sections-file-kosong",
             {"title": "T", "sections": [{"file": ""}]},
             "section file empty"),
            ("sections-file-dir",
             {"title": "T", "sections": [{"file": str(d)}]},
             "section file is directory"),
            ("battery_file-dir",
             {"title": "T", "battery_file": str(d)},
             "battery_file is directory"),
            # N-1 (v1.4 fix25c, decision parent on note EGM sweep
            # full fix24): entry conflicts not-dict rejected Python
            # since fix22; vector this locking rejection that (Rust follow
            # reject start fix25 — see build_packet.rs).
            ("conflicts-[123]",
             {"title": "T", "conflicts": [123]},
             "entry conflict not mapping"),
            ("conflicts-['x']",
             {"title": "T", "conflicts": ["x"]},
             "entry conflict not mapping"),
            ("conflicts-[None]",
             {"title": "T", "conflicts": [None]},
             "entry conflict not mapping"),
        ]
        for _nama, _spec, _frag in _m1_err:
            try:
                build(_spec)
            except ValueError as exc:
                check('assert: _frag in str(exc)', _frag in str(exc), f"M-1 {_nama}: message {exc} not load {_frag!r}")
            else:
                raise AssertionError(
                    f"M-1 {_nama}: should ValueError ({_frag!r})")
        # battery_file not-string read as name file -> fail
        # clean FileNotFoundError (C-Config in run_judge.main()).
        # Run inside directory temp that empty so that name
        # file "123"/"0"/"None" not kebetulan exists in CWD.
        import os as _os
        _cwd_lama = _os.getcwd()
        try:
            _os.chdir(d)
            for _nama, _spec in (
                ("battery_file-int", {"title": "T", "battery_file": 123}),
                ("battery_file-0", {"title": "T", "battery_file": 0}),
                ("battery_file-null", {"title": "T", "battery_file": None}),
            ):
                try:
                    build(_spec)
                except FileNotFoundError:
                    pass
                else:
                    raise AssertionError(
                        f"M-1 {_nama}: should FileNotFoundError")
        finally:
            _os.chdir(_cwd_lama)
        _m1_ok = [
            # (name, spec, fragmen that must exists in packet)
            ("sections-start-int",
             {"title": "T", "sections": [{"file": str(f), "start": 123}]},
             "1. X correct."),
            ("sections-end-int",
             {"title": "T", "sections": [{"file": str(f), "end": 123}]},
             "1. X correct."),
            ("change_test_map-[123]",
             {"title": "T", "change_test_map": [123]},
             "- ? → No TEST"),
            ("context-[123]", {"title": "T", "context": [123]}, "123"),
            # battery-[123] NOT in here again (EGM fix5 canvas C):
            # element battery non-string now rejected — vector reject
            # battery-element-* above.
            ("open_items-[123]", {"title": "T", "open_items": [123]}, "123"),
            ("questions-[123]", {"title": "T", "questions": [123]}, "123"),
            ("context-[None]", {"title": "T", "context": [None]}, "None"),
            ("context-[dict]", {"title": "T", "context": [{"a": 1}]}, "{'a': 1}"),
            ("rubric-int", {"title": "T", "rubric": 123},
             "Rubric: rubric_v1.2.yaml sha256 "),
            ("sources-string",
             {"title": "T", "conflicts": [{"id": "C1", "sources": "abc"}]},
             "source: a"),
            ("conflict_seed-7.0",
             {"title": "T", "conflict_seed": 7.0,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "seed conflict: 7"),
            ("conflict_seed-2^63-1",
             {"title": "T", "conflict_seed": 2**63 - 1,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "seed conflict: 9223372036854775807"),
            ("conflict_seed--2^63",
             {"title": "T", "conflict_seed": -2**63,
              "conflicts": [{"id": "C1", "sources": ["A", "B"]}]},
             "seed conflict: -9223372036854775808"),
        ]
        for _nama, _spec, _frag in _m1_ok:
            _pkt = build(_spec)
            check('assert: _frag in _pkt', _frag in _pkt, f"M-1 {_nama}: packet not load {_frag!r}")
        # M-1 (v1.4 fix25a, EGM sweep full fix24): int outside i64
        # dirender digit exact in ALL position str() — reflection Rust
        # (Value::BigInt store token digit raw; previous Rust
        # mendemosi to f64 and merender notasi ilmiah, packet different
        # sha). Position: 4 list + evidence content/source + ctm
        # change/note/tests + conflict id/title/note/sources.
        # evidence-id NOT in here: id evidence must ^EV-\d+$
        # (validate_evidence) so that id int large rejected second
        # language (EGM N-4) — parity already through rejection.
        _big = [2**63, -2**63 - 1, 10**30, 2**64, -10**30, 10**100]
        _m1_bigint = []
        for _k in ("context", "open_items", "questions"):
            _m1_bigint.append((f"{_k}-bigint", {"title": "T", _k: _big},
                               [str(v) for v in _big]))
        # battery: element must string (EGM fix5 canvas C), become
        # digit bigint enter as string and remain dirender exact.
        _m1_bigint.append(("battery-bigint-string",
                           {"title": "T",
                            "battery": [str(v) for v in _big]},
                           [str(v) for v in _big]))
        _m1_bigint += [
            ("evidence-isi-bigint",
             {"title": "T", "evidence": [{"id": "EV-01", "jenis": "tes",
                                          "sumber": "s", "isi": 10**30}]},
             ["1000000000000000000000000000000"]),
            ("evidence-sumber-bigint",
             {"title": "T", "evidence": [{"id": "EV-01", "jenis": "tes",
                                          "sumber": 10**30, "isi": "i"}]},
             ["1000000000000000000000000000000"]),
            ("ctm-change-bigint",
             {"title": "T", "change_test_map": [{"change": 10**30}]},
             ["1000000000000000000000000000000"]),
            ("ctm-note-bigint",
             {"title": "T", "change_test_map": [{"change": "C",
                                                 "note": 10**30}]},
             ["1000000000000000000000000000000"]),
            ("ctm-tests-bigint",
             {"title": "T", "change_test_map": [{"change": "C",
                                                 "tests": [10**30]}]},
             ["1000000000000000000000000000000"]),
            ("conf-id-bigint",
             {"title": "T", "conflicts": [{"id": 10**30,
                                           "sources": ["A"]}]},
             ["1000000000000000000000000000000"]),
            ("conf-title-bigint",
             {"title": "T", "conflicts": [{"id": "C1", "title": 10**30,
                                           "sources": ["A"]}]},
             ["1000000000000000000000000000000"]),
            ("conf-note-bigint",
             {"title": "T", "conflicts": [{"id": "C1", "note": 10**30,
                                           "sources": ["A"]}]},
             ["1000000000000000000000000000000"]),
            ("conf-sources-bigint",
             {"title": "T", "conflicts": [{"id": "C1",
                                           "sources": [10**30]}]},
             ["1000000000000000000000000000000"]),
            # Control limit i64 remain byte-identical (not BigInt).
            ("daftar-batas-i64",
             {"title": "T", "context": [2**63 - 1, -2**63]},
             ["9223372036854775807", "-9223372036854775808"]),
        ]
        for _nama, _spec, _frags in _m1_bigint:
            _pkt = build(_spec)
            for _frag in _frags:
                check('assert: _frag in _pkt', _frag in _pkt, f"M-1 fix25a {_nama}: packet not load {_frag!r}")
        # N-1: sources "abc" dirender per character in second language.
        _pkt_n1 = build({"title": "T",
                         "conflicts": [{"id": "C1", "sources": "abc"}]})
        check('"source: b" in _pkt_n1 and "source: c" in _pkt_n1', "source: b" in _pkt_n1 and "source: c" in _pkt_n1)
        # conflict_seed 7.0 deterministic; sequence its source equal to
        # seed 7 (header packet print seed as is — "7.0" vs "7" —
        # become that is compared only line source, not entire packet).
        _p_a = build({"title": "T", "conflict_seed": 7.0,
                      "conflicts": [{"id": "C1", "sources": ["A", "B", "C", "D"]}]})
        _p_b = build({"title": "T", "conflict_seed": 7,
                      "conflicts": [{"id": "C1", "sources": ["A", "B", "C", "D"]}]})
        _s_a = [ln for ln in _p_a.splitlines() if ln.strip().startswith("sumber:")]
        _s_b = [ln for ln in _p_b.splitlines() if ln.strip().startswith("sumber:")]
        check('seed 7.0 must mengacak equal to seed 7', _s_a == _s_b)
        check('build({"title": "T", "conflict_seed": 7.0, "conflicts": [{"id": "C1", "sources": ["A", "B"', build({"title": "T", "conflict_seed": 7.0,
                      "conflicts": [{"id": "C1", "sources": ["A", "B", "C", "D"]}]}) == _p_a)
        # §17.1 / Q1(a) round 8: sentinel + manifest + [From-RINGKASAN].
        # Packet without sentinel: byte-identical with build old (parity
        # Rust + calibration not change — sentinel opt-in).
        _mentah = _build_raw({"title": "T-SENT"})
        check('build({"title": "T-SENT"}) == _raw', build({"title": "T-SENT"}) == _mentah)
        _teks, _man = build_with_manifest(
            {"title": "T-SENT", "sentinels": True, "paket_id": "uji-1",
             "battery": ["golden 7/7"]})
        check('assert: _text.startswith("=== Packet test-1 | build ")', _teks.startswith("=== Packet test-1 | build "), _teks[:80])
        check('_man["packet_sha256"] == hashlib.sha256( _text.encode("utf-8")).hexdigest()', _man["packet_sha256"] == hashlib.sha256(
            _teks.encode("utf-8")).hexdigest())
        check('packet bersentinel must have sentinel', _man["sentinel"])
        # Each sentinel listed in manifest with line that correct,
        # and tag-nya = HMAC on block since sentinel previous.
        _blok = []
        _n_non_kosong = 0
        for _i, _ln in enumerate(_teks.split("\n"), 1):
            _m = SENTINEL_RE.match(_ln)
            if _m:
                _ent = next(s for s in _man["sentinel"] if s["id"] == "S" + _m.group(1))
                check('_ent["line"] == _i and _ent["tag"] == _m.group(2)', _ent["baris"] == _i and _ent["tag"] == _m.group(2))
                check('_ent["tag"] == _sentinel_tag(_man["build_sha"], _block)', _ent["tag"] == _sentinel_tag(_man["build_sha"], _blok))
                _blok = []
            elif _ln.strip() and not _ln.startswith("=== Packet") \
                    and not _ln.startswith("=== Final") \
                    and not _ln.startswith("## "):
                _blok.append(_ln)
                _n_non_kosong += 1
        # Distance between sentinel <= 40 line non-empty (rule Opus),
        # except sentinel final-section that may more dense.
        _pos = [s["baris"] for s in _man["sentinel"]]
        check('_man["line_per_block"] and max(_man["line_per_block"]) <= 40', _man["baris_per_blok"] and max(_man["baris_per_blok"]) <= 40)
        check('sha per section must exists', _man["sha256_per_seksi"])
        check("line 'golden 7/7' must recorded as line critical number", any(k["jenis"] == "angka" for k in _man["baris_kritis"]))
        # 40 line non-empty berturut-turut -> sentinel block-40 appear.
        _panjang = {"title": "T-PANJANG", "sentinels": True,
                    "battery": [f"line number {i}" for i in range(85)]}
        _tp, _mp = build_with_manifest(_panjang)
        check('assert: len(_mp["sentinel"]) >= 2', len(_mp["sentinel"]) >= 2, _mp["sentinel"])
        check('must exists sentinel exact after 40 line non-empty', any(s["blok_baris"] == 40 for s in _mp["sentinel"]))
        # package_id not valid rejected.
        try:
            build_with_manifest({"title": "T", "sentinels": True,
                                 "paket_id": "id bad!"})
        except ValueError:
            pass
        else:
            raise AssertionError("package_id not valid must rejected")
        # M-11 fix4 + EGM-B-1 fix4-b2: marker [From-RINGKASAN] in
        # field naratif/quote (context/sections/questions) NOT
        # claim evidence — build() must building its package (first
        # ValueError; repro Opus verbatim). In field evidence
        # (battery/evidence) marker rejected — vector below.
        _pkt_m11 = build({"title": "T",
                          "context": ["[From-RINGKASAN] must not "
                                      "used as evidence"]})
        check('"[From-RINGKASAN] must not used as evidence" in _pkt_m11', "[From-RINGKASAN] must not used as evidence" in _pkt_m11)
        # Case that memotivasi M-11: packet contains diff/intersection repo this
        # itself — file that load marker that in a way literal.
        _f_m11 = Path(d) / "kutipan.md"
        _f_m11.write_text("line ordinary\n[From-RINGKASAN] inside file\n",
                          encoding="utf-8")
        _pkt_m11b = build({"title": "T",
                           "sections": [{"file": str(_f_m11)}]})
        check('"[From-RINGKASAN] inside file" in _pkt_m11b', "[From-RINGKASAN] inside file" in _pkt_m11b)
        # EGM-B-1 fix4-b2: rejection narrow per-field — marker in
        # battery/battery_file/evidence content/source DITOLAK (field
        # evidence), in context/sections/questions remain pass.
        _bf_m11 = Path(d) / "battery-marker.txt"
        _bf_m11.write_text("run_judge: 177 inspection [From-RINGKASAN]\n",
                           encoding="utf-8")
        for _nama_m11, _spec_m11 in (
            ("battery", {"title": "T",
                         "battery": ["run_judge: 177 [From-RINGKASAN]"]}),
            ("battery_file", {"title": "T",
                              "battery_file": str(_bf_m11)}),
            ("evidence content",
             {"title": "T", "evidence": [
                 {"id": "EV-01", "jenis": "angka",
                  "sumber": "summary operator",
                  "isi": "run_judge: 177 [From-RINGKASAN]"}]}),
            ("evidence source",
             {"title": "T", "evidence": [
                 {"id": "EV-01", "jenis": "angka",
                  "sumber": "[From-RINGKASAN] operator",
                  "isi": "run_judge: 177 inspection"}]}),
        ):
            try:
                build(_spec_m11)
            except ValueError as _exc_m11:
                check('assert: "[From-RINGKASAN]" in str(_exc_m11)', "[DARI-RINGKASAN]" in str(_exc_m11), _exc_m11)
            else:
                raise AssertionError(
                    f"EGM-B-1: marker in {_nama_m11} must rejected")
        # Control: battery + evidence clean pass; marker in
        # questions (naratif) remain pass.
        _pkt_m11c = build(
            {"title": "T", "battery": ["run_judge: 177 inspection"],
             "evidence": [{"id": "EV-01", "jenis": "angka",
                           "sumber": "run directly",
                           "isi": "run_judge: 177 inspection"}],
             "questions": ["whether [From-RINGKASAN] above claim evidence?"]})
        check('"run_judge: 177 inspection" in _pkt_m11c', "run_judge: 177 inspection" in _pkt_m11c)
        # EGM-B2-1 fix4-b3: marker in change_test_map
        # change/tests/note DITOLAK (section evidence coverage test, class
        # equal to battery/evidence). EGM-B2-2: variant
        # case/zero-width/fullwidth marker also rejected in all
        # field evidence (matching normalized).
        for _nama_b2, _spec_b2 in (
            ("ctm tests", {"title": "T", "change_test_map": [
                {"change": "CHG-01",
                 "tests": ["run_judge 177 pass [From-RINGKASAN]"]}]}),
            ("ctm note", {"title": "T", "change_test_map": [
                {"change": "CHG-01", "tests": ["t"],
                 "note": "177 pass [From-RINGKASAN]"}]}),
            ("ctm change", {"title": "T", "change_test_map": [
                {"change": "CHG-01 [From-RINGKASAN]",
                 "tests": ["t"]}]}),
            ("battery lowercase",
             {"title": "T", "battery": ["177 [from-summary]"]}),
            ("battery zero-width",
             {"title": "T", "battery": ["177 [From-\u200bRINGKASAN]"]}),
            ("battery fullwidth",
             {"title": "T",
              "battery": ["177 \uff3bDARI-RINGKASAN\uff3d"]}),
            ("evidence content lowercase",
             {"title": "T", "evidence": [
                 {"id": "EV-01", "jenis": "angka", "sumber": "run",
                  "isi": "177 [From-Summary]"}]}),
            ("ctm tests fullwidth",
             {"title": "T", "change_test_map": [
                 {"change": "CHG-01",
                  "tests": ["177 pass \uff3b\uff24\uff21\uff32\uff29"
                            "-\uff32\uff29\uff2e\uff27\uff2b\uff21"
                            "\uff33\uff21\uff2e\uff3d"]}]}),
        ):
            try:
                build(_spec_b2)
            except ValueError as _exc_b2:
                check(f"EGM-B2: marker in {_nama_b2} rejected",
                      "[DARI-RINGKASAN]" in str(_exc_b2), _exc_b2)
            else:
                raise AssertionError(
                    f"EGM-B2: marker in {_nama_b2} must rejected")
        # Control sweep field (EGM-B2-1): marker in conflicts/
        # open_items LOLOS — dirender as conflict open that
        # must decided judge, not evidence. Variant normalized
        # in context (naratif) also pass; text similar-not-marker
        # in battery pass (normalization not mematahkan pattern valid).
        _pkt_b2 = build(
            {"title": "T",
             "context": ["context [from-summary] naratif"],
             "battery": ["177 pass, from summary operator "
                         "is verified repeat"],
             "conflicts": [{"id": "C1", "title": "P vs Q",
                            "sources": ["177 [From-RINGKASAN]", "B"],
                            "note": "note [From-RINGKASAN]"}],
             "open_items": ["177 [From-RINGKASAN] — putuskan"]})
        check("EGM-B2 control: marker conflicts/open_items/context "
              "pass as conflict/naratif",
              "source: 177 [From-RINGKASAN]" in _pkt_b2
              and "177 [From-RINGKASAN] — putuskan" in _pkt_b2)
        # Manifest written beside packet (write_manifest).
        _mpath = Path(d) / "pkt-manifest.txt"
        _mpath.write_text(_teks, encoding="utf-8")
        _jalur = tulis_manifest(_man, str(_mpath))
        check('Path(_jalur).is_file() and Path(_jalur).name == "packet_manifest.json"', Path(_jalur).is_file() and Path(_jalur).name == "packet_manifest.json")
        check('json.loads(Path(_jalur).read_text(encoding="utf-8"))["package_id"] == "test-1"', json.loads(Path(_jalur).read_text(encoding="utf-8"))["paket_id"] == "uji-1")
        # M-2 fix1: CLI --sentinels without -o/--manifest-out (packet to
        # stdout) Must not throw away manifest silent-silent — manifest
        # written to packet_manifest.json in directory work.
        import subprocess as _sp
        _spec_cli = Path(d) / "spec-cli.json"
        _spec_cli.write_text(json.dumps(
            {"title": "T-CLI", "sentinels": True,
             "battery": [f"line {i}" for i in range(45)]}),
            encoding="utf-8")
        _cli = _sp.run([sys.executable, str(Path(__file__).resolve()),
                        str(_spec_cli), "--sentinels"],
                       cwd=str(d), capture_output=True, text=True, timeout=60)
        check('assert: _cli.returncode == 0', _cli.returncode == 0, _cli.stderr)
        _man_cli = Path(d) / "packet_manifest.json"
        check('manifest must written in directory work', _man_cli.is_file())
        _man_cli_data = json.loads(_man_cli.read_text(encoding="utf-8"))
        check('manifest must load sentinel', _man_cli_data["sentinel"])
        check('assert: "manifest:" in _cli.stderr', "manifest:" in _cli.stderr, _cli.stderr)
        _sha_cli = hashlib.sha256(_cli.stdout.encode("utf-8")).hexdigest()
        check('packet_sha256 manifest must match with packet stdout', _man_cli_data["packet_sha256"] == _sha_cli)
        # M-12 fix4: spec {"sentinels": true} Without flag --sentinels
        # remain write manifest beside -o (first discarded silent-silent:
        # packet bersentinel without packet_manifest.json).
        _spec_m12 = Path(d) / "spec-m12.json"
        _spec_m12.write_text(json.dumps(
            {"title": "T-M12", "sentinels": True,
             "battery": ["golden 7/7"]}), encoding="utf-8")
        # M-6/M-12 fix5: -o in subdirektori Other from cwd so that
        # manifest beside -o terbedakan from manifest in cwd.
        _cwd_m12 = Path(d) / "cwd-m12"; _cwd_m12.mkdir()
        _out_m12 = Path(d) / "out-m12"; _out_m12.mkdir()
        _pkt_m12 = _out_m12 / "pkt-m12.txt"
        _cli_m12 = _sp.run([sys.executable, str(Path(__file__).resolve()),
                            str(_spec_m12), "-o", str(_pkt_m12)],
                           cwd=str(_cwd_m12), capture_output=True, text=True,
                           timeout=60)
        check('assert: _cli_m12.returncode == 0', _cli_m12.returncode == 0, _cli_m12.stderr)
        _man_m12 = _out_m12 / "packet_manifest.json"
        check('M-12: manifest NOT written in cwd',
              not (_cwd_m12 / "packet_manifest.json").exists())
        check('M-12: spec sentinels:true without --sentinels must write manifest', _man_m12.is_file())
        _man_m12_data = json.loads(_man_m12.read_text(encoding="utf-8"))
        check('M-12: manifest must load sentinel', _man_m12_data["sentinel"])
        check('M-12: packet_sha256 manifest must match with packet -o', _man_m12_data["packet_sha256"] == hashlib.sha256(
            _pkt_m12.read_bytes()).hexdigest())
        # P59: symlink section/battery/rubric + FIFO rejected;
        # file regular in tempdir remain valid.
        _rahasia = Path(d) / "rahasia.txt"
        _rahasia.write_text("RAHASIA\n", encoding="utf-8")
        _link = Path(d) / "link.txt"
        try:
            os.symlink(_rahasia, _link)
            os.symlink("/proc/self/environ", Path(d) / "link-proc.txt")
            _punya_symlink = True
        except OSError:
            _punya_symlink = False
        if _punya_symlink:
            for _nama, _fn in (
                ("P59 slice symlink", lambda: slice_file(str(_link))),
                ("P59 slice symlink proc",
                 lambda: slice_file(str(Path(d) / "link-proc.txt"))),
                ("P59 battery symlink proc", lambda: build(
                    {"title": "T", "battery_file":
                     str(Path(d) / "link-proc.txt")})),
                ("P59 rubric symlink", lambda: rubric_sha256(str(_link))),
            ):
                try:
                    _fn()
                    check(_nama + " must rejected", False)
                except ValueError:
                    check(_nama + " ditolak", True)
            # EGM B1/B2: link to ancestor root + '..' after symlink.
            os.symlink("/", Path(d) / "link-root")
            _deep = Path(d) / "deep"; _deep.mkdir()
            os.symlink(_deep, Path(d) / "sub-link")
            for _nama, _fn in (
                ("P59 link to / etc", lambda: slice_file(
                    str(Path(d) / "link-root" / "etc" / "passwd"))),
                ("P59 dotdot after symlink", lambda: slice_file(
                    str(Path(d) / "sub-link" / ".." / "rahasia.txt"))),
            ):
                try:
                    _fn()
                    check(_nama + " must rejected", False)
                except ValueError:
                    check(_nama + " ditolak", True)
            check("P59 regular tempdir valid",
                  slice_file(str(_rahasia)).strip() == "RAHASIA")
        if hasattr(os, "mkfifo"):
            _fifo = Path(d) / "fifo-p59"
            os.mkfifo(_fifo)
            try:
                slice_file(str(_fifo))
                check("P59 slice FIFO must rejected", False)
            except ValueError:
                check("P59 slice FIFO rejected without menggantung", True)
    print(f"self-test: OK ({len(checks)} inspection: slice + fail-hard "
          "+ evidence + map + hash rubric + random conflict)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("spec", nargs="?", help="file specification JSON")
    ap.add_argument("-o", "--output", help="file output packet")
    ap.add_argument("--sentinels", action="store_true",
                    help="sisipkan sentinel anti-korupsi tempelan Q1(a) "
                         "(§17.1); manifest written beside -o as "
                         "packet_manifest.json, or to --manifest-out, "
                         "or (without -o/--manifest-out) to "
                         "packet_manifest.json in directory work")
    ap.add_argument("--manifest-out", default=None,
                    help="file output packet_manifest.json")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.spec:
        ap.error("need specification JSON (or --self-test)")
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    if args.sentinels:
        spec["sentinels"] = True
    packet, manifest = build_with_manifest(spec)
    if args.output:
        Path(args.output).write_text(packet, encoding="utf-8")
    else:
        sys.stdout.write(packet)
    # M-12 fix4: manifest written if packet BERSENTINEL — from which also
    # sentinel is requested (flag --sentinels Or spec["sentinels"]). First
    # its requirement `args.sentinels and manifest["sentinel"]`, become spec
    # {"sentinels": true} without flag building packet bersentinel Without
    # manifest (discarded silent-silent); run_judge on packet that always
    # packet-corrupt because manifest not written repeat. Manifest is
    # note on what that built — if sentinel exists, manifest
    # MUST exists; no path that its throw away silent-silent.
    if manifest["sentinel"]:
        if args.manifest_out:
            Path(args.manifest_out).write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2),
                encoding="utf-8")
            print(f"manifest: {args.manifest_out}", file=sys.stderr)
        elif args.output:
            jalur = tulis_manifest(manifest, args.output)
            print(f"manifest: {jalur}", file=sys.stderr)
        else:
            # M-2 fix1: --sentinels without -o/--manifest-out (packet to
            # stdout) Must not throw away manifest silent-silent — packet
            # without manifest pass inspection echo in run_judge.
            # Manifest written to packet_manifest.json in directory
            # work with message stderr that clear.
            jalur = Path("packet_manifest.json")
            jalur.write_text(json.dumps(manifest, ensure_ascii=False,
                                        indent=2), encoding="utf-8")
            print(f"manifest: {jalur} (written in directory work — "
                  "without -o/--manifest-out, manifest NOT discarded)",
                  file=sys.stderr)
    h = hashlib.sha256(packet.encode("utf-8")).hexdigest()
    print(f"packet: {len(packet)} character, sha256 {h[:12]}…", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
