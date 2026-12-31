#!/usr/bin/env python3
"""Gate merge that cannot meregresi (§17.3 / Q3 round 8).

Prasyarat: every canvas must have CANVAS_BASE when made — sha from
commit canonical place canvas bercabang (or snapshot directory base),
written manual by koordinator/pembuat canvas to `canvas_base.json`
(no script pembuat canvas automatic — D-5 fix4)
({"base_sha": ..., "base_dir": ...}); without CANVAS_BASE, merge rejected.

  merge_gate.py pre --base-dir <snapshot-base> --canon-dir <canonical>
      --canvas-dir <canvas>
    List change canonical since base (K), change canvas (V),
    and CONFLICT = K ∩ V along with decision per file:
    - file in V, not in K, and no in canonical (file new)
      -> may copied;
    - file in V, not in K (canonical not change since base)
      -> may copied;
    - file in CONFLICT -> must merge 3-direction; if conflict, stop
      and selesaikan manual;
    - file in K, not in V -> do not touched.
    Menyalin one directory intact IS FORBIDDEN (decision per file).

  merge_gate.py post --base-dir ... --canon-dir ... --canvas-dir ...
      --merged-dir <result-merge> [--invariants invariants.yaml]
      [--report-out merge-gate-post.json]
    Verification pasca-merge that fail-hard (exit 1 if fail):
    (1) no change canonical that overturned — each line that
        added canonical since base must remain exists in result merge
        (multiset — each copy; M-4 fix1), each line that deleted
        canonical since base must not appear back in merged
        (except canvas menambahkannya itself; M-4 fix1), and file
        K-only must exactly the same with canonical; CERMINANNYA (M-9
        fix4): each line canvas must remain exists in merged (multiset,
        is reduced copy that deleted canonical itself), each line
        that deleted canvas since base must not appear back
        (except canonical menambahkannya itself), and file V-only
        must exactly the same with canvas — post that only check
        side canonical pass merge that throw away fix canvas;
    (2) no change that not claimed — each file place
        merged != canonical must exists in V (change base->canvas) and,
        for file V-only, its content exactly the same with canvas (M-9
        fix4); file CONFLICT checked through (1) two direction;
    (3) invariant — invariants.yaml must terpenuhi (see below);
        mode file CONFLICT checked 3-direction (K1-1: change mode
        one side since base must present in merged), and invariant
        checked union (K1-2: file invariant main/canonical And
        merged/invariants.yaml if its content different — additional canvas
        verified, pelemahan caught side canonical; K1c-1:
        union merged only run entry file/regex, entry cmd
        merged new/different from file main fail without execution
        and cmd identical terwakili run main — shell from file
        canvas that not yet trusted never way; operator
        approve cmd merged only through --invariants
        merged/invariants.yaml explicit).

  merge_gate.py invariants --dir <dir> [--invariants invariants.yaml]
    Run invariants.yaml only on one directory.

invariants.yaml (is stored in canonical, is updated every times sebuah
change pass EGM; only may changed through entry CHANGELOG that
mention ID invariant and its reason). Each entry:
  - {id: ..., cmd: "...", expect: "..."}            (stdout exactly)
  - {id: ..., cmd: "...", expect_prefix: "..."}     (prefix stdout)
  - {id: ..., cmd: "...", regex: "...", expect: "..."} (group 1 regex)
  - {id: ..., file: "...", regex: "...", min: 1}    (count match >= min)
Its content fakta that maybe not tersentuh by diff canvas (e.g.. number
self-test, hash rubric, count line log).

Fail-closed I/O + source power (kereta 4, blocker EGM 3/4): all
read/write file through safe_io ber-cap and reject FIFO/device/
socket/symlink/hardlink — inventory tree, canvas_base.json,
invariants.yaml, file invariant, and --report-out (symlink korban
not tertimpa; FIFO in tree is error explicit, not file
that missing silent-silent from inventory). Output command invariant
read streaming with cap 1 MiB and group process dibunuh if cap/
timeout (300 second) terlampaui. Regex invariant its long <= 1024
character, text target ber-cap, and matching run in worker
subprocess ber-timeout that dibunuh segrup — pattern katastrofik
(ReDoS) cannot menggantung gate. Parser JSON canvas_base
diseragamkan to safe_io.parse_json_strict: integer >19 digit,
nesting >100, BOM, surrogate lone, and null byte follow rejected
(tail parser that same in all module). Echo key/value foreign in
message error always cut short.

P19-P29 (Opus merge+post, merged above kereta 4): directory
role must different/not nested; inventory noting mode
exec+special, abaian directory only root (target nested =
content, __pycache__ per-packet), root symlink rejected; schema
invariant strict (key foreign, id unique, list not-empty);
subprocess env disaring, stdin DEVNULL, RLIMIT_FSIZE, child
latar se-group dibunuh after exit, inventory repeat fourth
tree after invariant (mutation = fail); line foreign file
CONFLICT limited multiset aditif; sequence line conflict must
mempertahankan sequence relative minimal one side; report post
schema merge-gate-post/2 bound digest inventory+mode;
--report-out only root merge-gate-post.json in merged or in
outside tree role, file old non-report rejected ditimpa in
all location valid (including root merged); scan path terlindungi
(.git hook/config/state merge, canvas_base.json, marker
conflict). Fix EGM combined: snapshot mutation meng-hash content
abaian (not size+mode only, __pycache__ follow), digest report
tie content neglected non-.git (__pycache__/*.pyc/target root)
+ mode full including bit rw. Fix EGM r2: scan config git
(.git/config, config.worktree, config submodule/worktree,
.gitmodules) fail-closed toward cap 1 MiB (config exceed cap
= TERLINDUNGI, not cut silent-silent) and mark key
execution (hooksPath/include/includeIf, fsmonitor, sshCommand,
pager, credential.helper, filter driver, alias !, and key
command sekeluarga); snapshot mutation noting target symlink
abaian (retarget .git/config during invariant = MUTASI) and
mode/keberadaan directory content (including dir empty), and
digest report tie directory content that same. Fix
EGM r3: kehadiran commondir/gitdir in .git which also marked
TERLINDUNGI fail-closed (indireksi config+hooks common not
is solved/in-scan targetnya) and remote.*.uploadpack/
receivepack follow key execution. Limit honest: digest tie
kesegaran tree, NOT evidence gate proceed — report false
count-full from tree currently NOT closed without key/
anchor external; .git NOT diikat digest, become change
.git benign-to-benign after report (config benign replaced benign
other) pass — that caught scan only execution/broken/>cap/
indireksi; config global/system git outside merged not
in-scan (not payload merged, but remain can carry key
execution that valid); base_sha snapshot not verified
without git; child setsid/write tertunda after inventory repeat
outside jangkauan.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import resource
import selectors
import signal
import stat as stat_mod
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from safe_io import (SafeIOError, parse_json_strict,  # noqa: E402
                     read_regular_bytes, write_regular_text)

# Cap source power (kereta 4). Rejection: ValueError clean in path
# file/JSON, invariant fail (False, detail) in path invariant.
MAX_OUTPUT_BYTES = 1024 * 1024        # stdout+stderr command invariant
MAX_BERKAS_BYTES = 32 * 1024 * 1024   # per file tree
MAX_TEKS_INVARIAN = 16 * 1024 * 1024  # file target regex invariant
MAX_BASE_BYTES = 64 * 1024            # canvas_base.json
MAX_POHON_BERKAS = 100_000
MAX_POHON_BYTES = 512 * 1024 * 1024
MAX_REGEX_LEN = 1024
MAX_CMD_LEN = 8192
TIMEOUT_INVARIAN = 300
REGEX_TIMEOUT = 5.0
BATAS_BERKAS = 64 * 1024 * 1024       # cap read abaian/metadata (P19)
MAX_LAPORAN_BYTES = 64 * 1024 * 1024  # cap report old = preflight
MAX_CONFIG_BYTES = 1024 * 1024        # cap scan config git (EGM r2:
                                      # exceed cap = TERLINDUNGI,
                                      # not cut silent-silent)
BATAS_OUTPUT = MAX_OUTPUT_BYTES       # alias P22
KUNCI_INVARIAN = {"id", "cmd", "file", "regex", "expect",
                  "expect_prefix", "min"}  # schema strict P21


def _pendek(nilai, batas=80):
    """Echo value foreign in error/detail: always short."""
    teks = repr(nilai)
    return teks if len(teks) <= batas else teks[:batas] + "..."


def _cek_reguler(path, label, boleh_hilang=False):
    """lstat: only file regular nlink==1 that pass; symlink/
    hardlink/FIFO/device/socket/directory rejected Before is opened.
    Remainder lomba tukar-file between lstat and buka safe_io recorded
    as gap remainder (write report using safe_io that check
    repeat before replace and not follow symlink target)."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        if boleh_hilang:
            return None
        raise ValueError(f"{label} not found: {_pendek(str(path))}")
    except OSError as exc:
        raise ValueError(f"{label} cannot checked "
                         f"({_pendek(str(path))}): {exc.strerror or exc}")
    if stat_mod.S_ISLNK(info.st_mode):
        raise ValueError(f"{label}: symlink rejected "
                         f"({_pendek(str(path))})")
    if not stat_mod.S_ISREG(info.st_mode):
        raise ValueError(f"{label}: not file regular "
                         f"({_pendek(str(path))}): FIFO/device/socket/"
                         "directory rejected")
    if info.st_nlink > 1:
        raise ValueError(f"{label}: hardlink rejected "
                         f"({_pendek(str(path))})")
    return info


def _baca_reguler(path, max_bytes, label, boleh_hilang=False):
    """Read ber-cap via safe_io after _check_regular; None if
    missing and may_disappearing."""
    if _cek_reguler(path, label, boleh_hilang) is None:
        return None
    try:
        return read_regular_bytes(path, max_bytes, label)
    except SafeIOError as exc:
        raise ValueError(str(exc))


def _bunuh_grup(proc):
    """SIGKILL group process child (start_new_session) + reap."""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=10)
    except subprocess.SubprocessError:
        pass


def _env_saring():
    """Env subprocess invariant disaring from secret (P22)."""
    return {k: v for k, v in os.environ.items()
            if k in ("PATH", "HOME", "LANG", "LC_ALL", "TZ",
                     "TMPDIR", "PYTHONPATH", "SYSTEMROOT")}


def _jalankan_bercap(cmd, cwd, timeout=TIMEOUT_INVARIAN,
                     cap=MAX_OUTPUT_BYTES):
    """Run cmd shell in cwd, read stdout+stderr STREAMING
    ber-cap. Return (exit_code, stdout_bytes, stderr_bytes);
    cap/timeout terlampaui -> group dibunuh, ValueError."""
    if not isinstance(cmd, str) or not cmd:
        raise ValueError("command must string non-empty")
    if len(cmd) > MAX_CMD_LEN:
        raise ValueError(f"command exceed {MAX_CMD_LEN} character "
                         "— rejected")
    try:
        def _batas_tulis():
            resource.setrlimit(resource.RLIMIT_FSIZE,
                               (2 * cap, 2 * cap))
        proc = subprocess.Popen(cmd, shell=True, cwd=str(cwd),
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE,
                                stdin=subprocess.DEVNULL,
                                env=_env_saring(),
                                preexec_fn=_batas_tulis,
                                start_new_session=True)
    except OSError as exc:
        raise ValueError(f"command fail run: {exc}")
    potongan = {proc.stdout: [], proc.stderr: []}
    total = 0
    sel = selectors.DefaultSelector()
    for aliran in potongan:
        os.set_blocking(aliran.fileno(), False)
        sel.register(aliran, selectors.EVENT_READ)
    tenggat = time.monotonic() + timeout
    try:
        while sel.get_map():
            sisa = tenggat - time.monotonic()
            if sisa <= 0:
                _bunuh_grup(proc)
                raise ValueError(f"command pass timeout "
                                 f"{timeout} second — group process "
                                 "dibunuh")
            for kunci, _ in sel.select(min(sisa, 1.0)):
                data = os.read(kunci.fileobj.fileno(), 65_536)
                if not data:
                    sel.unregister(kunci.fileobj)
                    continue
                total += len(data)
                if total > cap:
                    _bunuh_grup(proc)
                    raise ValueError(
                        f"output command exceed cap {cap} byte "
                        "— group process dibunuh")
                potongan[kunci.fileobj].append(data)
    finally:
        sel.close()
        for aliran in potongan:
            aliran.close()
    try:
        kode = proc.wait(timeout=max(0.1, tenggat - time.monotonic()))
    except subprocess.TimeoutExpired:
        _bunuh_grup(proc)
        raise ValueError(f"command pass timeout {timeout} second "
                         "— group process dibunuh")
    # Child latar se-group must not living pass verdict (P22):
    # shell that exit sambil leaving author latar dibunuh
    # se-group; child setsid outside jangkauan (limit honest).
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        pass
    return (kode, b"".join(potongan[proc.stdout]),
            b"".join(potongan[proc.stderr]))


_REGEX_WORKER = r"""
import json, re, sys
req = json.load(sys.stdin)
try:
    rx = re.compile(req["pola"])
    if req["mode"] == "hitung":
        n = 0
        for _ in rx.finditer(req["teks"]):
            n += 1
            if n >= req["min"]:
                break
        hasil = {"jumlah": n}
    else:
        m = rx.search(req["teks"])
        if not m:
            hasil = {"cocok": False}
        else:
            grup = list(m.groups())
            if len(m.group(0)) > 8192 or any(
                    g is not None and len(g) > 8192 for g in grup):
                hasil = {"galat": "hasil tangkapan regex "
                                  "melebihi 8192 karakter"}
            else:
                hasil = {"cocok": True, "utuh": m.group(0),
                         "grup": grup, "lastindex": m.lastindex}
except (re.error, OverflowError, RecursionError) as exc:
    # OverflowError: repetisi raksasa (a{4294967295});
    # RecursionError: nesting dalam — galat bernama, bukan traceback.
    print(json.dumps({"galat": f"{type(exc).__name__}: {exc}"[:200]}))
    raise SystemExit(0)
print(json.dumps(hasil))
"""


def _regex_berbatas(pola, teks, mode="cari", minimum=1, timeout=None):
    """Regex bounded mechanical: pattern <=1024, text <=16 MiB,
    matching in worker subprocess that dibunuh segrup after
    timeout — pattern katastrofik not menggantung gate.
    mode="search" -> dict {cocok, utuh, grup, lastindex};
    mode="count" -> dict {jumlah} (stop in minimum, equivalent
    len(findall) >= minimum). ValueError if pattern not valid /
    too long / timeout (ReDoS)."""
    if not isinstance(pola, str) or not pola:
        raise ValueError("regex must string non-empty")
    if len(pola) > MAX_REGEX_LEN:
        raise ValueError(f"regex exceed {MAX_REGEX_LEN} character "
                         f"({_pendek(pola)}) — rejected")
    if len(teks) > MAX_TEKS_INVARIAN:
        raise ValueError("text target regex exceed cap "
                         f"{MAX_TEKS_INVARIAN} character — rejected")
    try:
        re.compile(pola)  # validation sintaks fast; pencarian in worker
    except (re.error, OverflowError, RecursionError) as exc:
        # OverflowError (repetition giant, e.g.. a{4294967295}) and
        # RecursionError (nesting in, e.g.. 500 parenthesis in cap)
        # not re.error — without this its second pass become traceback.
        raise ValueError(f"regex not valid "
                         f"({type(exc).__name__}): "
                         f"{_pendek(str(exc))}")
    muatan = json.dumps({"pola": pola, "teks": teks, "mode": mode,
                         "min": minimum}).encode("utf-8")
    try:
        proc = subprocess.Popen([sys.executable, "-c", _REGEX_WORKER],
                                stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE,
                                env=_env_saring(),
                                start_new_session=True)
    except OSError as exc:
        raise ValueError(f"worker regex fail run: {exc}")
    try:
        keluar, _ = proc.communicate(
            muatan, timeout=REGEX_TIMEOUT if timeout is None else timeout)
    except subprocess.TimeoutExpired:
        _bunuh_grup(proc)
        raise ValueError("regex pass limit time "
                         f"{REGEX_TIMEOUT if timeout is None else timeout}"
                         " second (pattern katastrofik/ReDoS?) — rejected")
    try:
        hasil = parse_json_strict(keluar, 64 * 1024, "result worker regex")
    except SafeIOError as exc:
        raise ValueError(f"worker regex fail: {exc}")
    if not isinstance(hasil, dict):
        raise ValueError("worker regex fail: result not object")
    if "galat" in hasil:
        raise ValueError(f"regex not valid: "
                         f"{_pendek(str(hasil['galat']))}")
    return hasil

HERE = Path(__file__).resolve().parent
ABAIKAN_DIR = {".git", "__pycache__", "target"}
ABAIKAN_AKHIR = (".pyc",)
# M-10 fix4 + EGM-B-2 fix4-b2: file metadata rumah — not content
# canvas/canonical, become must not enter inventory/decision.
# canvas_base.json written pembuat canvas (CANVAS_BASE) in ROOT
# canvas; merge-gate-post.json written post itself (--report-out)
# in root tree. Exception Only in root: name that same in
# subdirektori is content source valid and must remain enter
# inventory (first matching basename in depth which also make
# references/canvas_base.json missing from merge without detected).
ABAIKAN_BERKAS = {"canvas_base.json", "merge-gate-post.json"}


def seg_root_abaian(rel):
    return rel.split("/")[0] in ABAIKAN_DIR


def _hash_abaian(p, cap=BATAS_BERKAS):
    """Hash streaming file abaian/metadata snapshot: O_NOFOLLOW +
    cap; hardlink not rejected in here (metadata report indeed
    checked path P28/preflight; .git valid contains hardlink)."""
    h = hashlib.sha256()
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        if not stat_mod.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"entry abaian not regular: {p}")
        total = 0
        while True:
            potong = os.read(fd, 1024 * 1024)
            if not potong:
                break
            total += len(potong)
            if total > cap:
                raise ValueError(f"file abaian exceed cap: {p}")
            h.update(potong)
    finally:
        os.close(fd)
    return h.hexdigest()


def _inventaris(d, sertakan_metadata=False, sertakan_abaian=False):
    """{path-relatif: sidik} all entry content below d.

    Combined kereta 4 + P19, that more strict win: symlink/
    FIFO/device/socket/hardlink content rejected explicit (kereta 4;
    P19 noting symlink as target — rejected in here so that
    symlink never disguise/menghilang, see note-merge),
    each file read ber-cap through safe_io (32 MiB/file,
    100.000 file, 512 MiB total), mode exec+special enter fingerprint
    (change mode only = change, P19), abaian directory only
    root (.git/target; __pycache__ per-packet) so that target/
    nested is content, file .git/target root (worktree)
    ignored but must regular, root symlink rejected, error walk
    lift ValueError. sertakan_metadata/abaian (snapshot
    mutation P22 + fix EGM combined): metadata root + content
    abaian follow recorded as HASH Content + mode full (rw follow),
    not size+mode only — write repeat same-size at
    .git/config/target/__pycache__/*.pyc during invariant
    detected; __pycache__ no longer dipangkas from snapshot.
    Entry non-regular in abaian recorded as is, symlink abaian
    along with TARGET-nya (EGM r2: retarget symlink .git/config
    during invariant = snapshot change = MUTASI, not only
    type+mode that same). Snapshot that same also noting
    mode full + keberadaan directory content (including dir empty
    and root ".") — chmod/mkdir directory content during invariant
    detected; inventory ordinary (without snapshot) not change,
    become decision K/V merge remain per file. Total byte
    abaian that in-hash ber-cap MAX_POHON_BYTES (fail-closed)."""
    d = Path(d)
    if d.is_symlink() or not d.is_dir():
        raise ValueError("directory not found/not directory/"
                         f"symlink: {_pendek(str(d))}")
    out = {}
    total = 0
    total_abaian = 0

    def _catat_abaian(rel, p, st, mode_penuh):
        nonlocal total_abaian
        if len(out) >= MAX_POHON_BERKAS:
            raise ValueError("tree exceed cap "
                             f"{MAX_POHON_BERKAS} file — rejected")
        if stat_mod.S_ISLNK(st.st_mode):
            # Target follow recorded (mirror _fingerprint_neglected): two
            # symlink bertipe+mode same but target different is
            # mutation, e.g.. .git/config ditarget repeat to config
            # berkunci execution during invariant (EGM r2 K2.3.3).
            out[rel] = (f"abaian-symlink:{os.readlink(p)}"
                        f":m{mode_penuh:o}")
            return
        if not stat_mod.S_ISREG(st.st_mode):
            out[rel] = ("abaian-nonreguler:"
                        f"{stat_mod.S_IFMT(st.st_mode):o}"
                        f":m{mode_penuh:o}")
            return
        total_abaian += st.st_size
        if total_abaian > MAX_POHON_BYTES:
            raise ValueError("abaian exceed cap "
                             f"{MAX_POHON_BYTES} byte — rejected")
        out[rel] = (f"abaian:{_hash_abaian(p, cap=MAX_POHON_BYTES)}"
                    f":m{mode_penuh:o}")

    def _galat_walk(exc):
        raise ValueError(f"directory not readable: "
                         f"{_pendek(str(exc.filename))}")

    if sertakan_abaian:
        # Root tree itself follow snapshot directory content
        # (mirror _fingerprint_direktori_content in digest).
        out["."] = ("dir:m"
                    f"{stat_mod.S_IMODE(os.lstat(d).st_mode) & 0o7777:o}")
    for akar, dirs, files in os.walk(d, followlinks=False,
                                     onerror=_galat_walk):
        akar_p = Path(akar)
        rel_akar = akar_p.relative_to(d).as_posix()
        simpan = []
        for nama in sorted(dirs):
            rel = nama if rel_akar == "." else f"{rel_akar}/{nama}"
            seg_dir = rel.split("/")
            abaian_dir = (nama == "__pycache__"
                          or (rel_akar == "." and nama in ABAIKAN_DIR)
                          or seg_root_abaian(rel)
                          or "__pycache__" in seg_dir)
            if (akar_p / nama).is_symlink():
                raise ValueError(
                    f"directory abaian symlink: {rel}" if abaian_dir
                    else f"symlink directory rejected: {rel}")
            if abaian_dir and not sertakan_abaian and (
                    nama == "__pycache__"
                    or (rel_akar == "." and nama in ABAIKAN_DIR)):
                continue
            if sertakan_abaian:
                # Snapshot: directory abaian And content same-same
                # recorded mode its full (EGM r2 K2.4) — dir content
                # empty that new appear also change snapshot.
                if len(out) >= MAX_POHON_BERKAS:
                    raise ValueError("tree exceed cap "
                                     f"{MAX_POHON_BERKAS} file "
                                     "— rejected")
                _st_dir = os.lstat(akar_p / nama)
                out[rel] = (
                    ("abaian-dir:m" if abaian_dir else "dir:m")
                    + f"{stat_mod.S_IMODE(_st_dir.st_mode) & 0o7777:o}")
            simpan.append(nama)
        dirs[:] = simpan
        for nama in sorted(files):
            rel = nama if rel_akar == "." else f"{rel_akar}/{nama}"
            p = akar_p / nama
            st = os.lstat(p)
            mode_penuh = stat_mod.S_IMODE(st.st_mode) & 0o7777
            mode = mode_penuh & 0o7111
            if rel_akar == "." and nama in ABAIKAN_DIR:
                if not stat_mod.S_ISREG(st.st_mode):
                    raise ValueError(f"entry abaian not regular: {rel}")
                if sertakan_abaian:
                    _catat_abaian(rel, p, st, mode_penuh)
                continue
            if seg_root_abaian(rel) or "__pycache__" in rel.split("/") \
                    or rel.endswith(ABAIKAN_AKHIR):
                if not sertakan_abaian:
                    # Without snapshot, branch this praktis only *.pyc
                    # (dir abaian dipangkas): must regular like old.
                    if not stat_mod.S_ISREG(st.st_mode):
                        raise ValueError(
                            f"entry abaian not regular: {rel}")
                    continue
                _catat_abaian(rel, p, st, mode_penuh)
                continue
            if rel in ABAIKAN_BERKAS:
                if not stat_mod.S_ISREG(st.st_mode):
                    raise ValueError(f"entry metadata not regular: {rel}")
                if sertakan_metadata:
                    out[rel] = (f"metadata:{_hash_abaian(p)}"
                                f":m{mode_penuh:o}")
                continue
            data = _baca_reguler(p, MAX_BERKAS_BYTES,
                                 f"file tree {rel}")
            total += len(data)
            if len(out) >= MAX_POHON_BERKAS or total > MAX_POHON_BYTES:
                raise ValueError("tree exceed cap "
                                 f"{MAX_POHON_BERKAS} file / "
                                 f"{MAX_POHON_BYTES} byte — rejected")
            out[rel] = f"{hashlib.sha256(data).hexdigest()}:m{mode:o}"
    return out


def _biner_bytes(isi):
    try:
        isi.decode("utf-8")
        return False
    except UnicodeDecodeError:
        return True


def _baris(path):
    """Line file conflict: missing -> []; exists but not regular/
    symlink/hardlink/exceed cap -> ValueError (not [] silent)."""
    data = _baca_reguler(path, MAX_BERKAS_BYTES, "file conflict",
                         boleh_hilang=True)
    if data is None:
        return []
    return data.decode("utf-8", "replace").splitlines()


def _baris_ditambah(dasar, baru):
    """Line in `new` that no in `base` — as MULTISET
    (collections.Counter), not set (M-4 fix1): difference set
    buta toward multiplisitas — canonical that menggandakan one line
    then lose one its copy in merge pass as "exists"."""
    return collections.Counter(baru) - collections.Counter(dasar)


def _baris_dihapus(dasar, baru):
    """Line in `base` that no in `new` — as multiset
    (M-4 fix1)."""
    return collections.Counter(dasar) - collections.Counter(baru)


def _json_ketat(teks, konteks, cap=MAX_BASE_BYTES):
    """Parse JSON fail-closed through safe_io.parse_json_strict —
    ONE parser strict for all module (kereta 4): key duplicate
    in all level (including variant escape unicode), constant
    NaN/Infinity/-Infinity, float not-until (1e999), integer
    >19 digit, nesting >100, BOM, surrogate lone, and null byte
    its all rejected. All failure ValueError clean with
    echo key foreign truncated short."""
    try:
        return parse_json_strict(teks, cap, konteks)
    except SafeIOError as exc:
        raise ValueError(str(exc))


def _beda_dir(*dirs):
    """All directory role must different and not nested
    (P20): base==canvas make V empty and base==canonical make
    K empty — its second pass regression as merge valid."""
    terlihat = {}
    for nama, d in dirs:
        if not isinstance(d, (str, os.PathLike)) or not str(d).strip():
            raise ValueError(f"directory {nama} empty/not path")
        kunci = str(Path(d).resolve())
        if kunci in terlihat:
            raise ValueError(
                f"directory {nama} equal to {terlihat[kunci]}: "
                f"{_pendek(str(d))}")
        for lain_kunci, lain_nama in terlihat.items():
            if kunci.startswith(lain_kunci + "/") or \
                    lain_kunci.startswith(kunci + "/"):
                raise ValueError(
                    f"directory {nama} nested with {lain_nama}: "
                    f"{_pendek(str(d))}")
        terlihat[kunci] = nama


def _baca_base(canvas_dir, base_dir):
    """CANVAS_BASE: --base-dir explicit win; if no, read
    canvas_base.json in canvas. Return (base_dir, base_sha).
    Content is validated strict (kereta 4 + P20): JSON strict safe_io
    (duplicate/constant/tail parser rejected), object, base_dir string
    non-empty, base_sha string if exists, file ber-cap 64 KiB and
    not symlink/hardlink/FIFO, path relative dijangkar to canvas
    (not cwd caller), base must exists and different/not
    nested with canvas. base_sha snapshot cannot
    is verified without git — reported as is, not claimed."""
    if base_dir:
        if not isinstance(base_dir, str) or not base_dir.strip():
            raise ValueError("--base-dir empty/not string")
        _beda_dir(("base", base_dir), ("kanvas", canvas_dir))
        return str(base_dir), None
    meta = Path(canvas_dir) / "canvas_base.json"
    data_mentah = _baca_reguler(meta, MAX_BASE_BYTES,
                                "canvas_base.json", boleh_hilang=True)
    if data_mentah is None:
        raise ValueError("without CANVAS_BASE, merge rejected — canvas not "
                         "have canvas_base.json and --base-dir not "
                         "given (see references/merge-gate.md)")
    try:
        data = _json_ketat(data_mentah, "canvas_base.json")
    except ValueError as exc:
        if "canvas_base.json" in str(exc):
            raise
        raise ValueError(f"canvas_base.json not valid: {exc}")
    if not isinstance(data, dict):
        raise ValueError("canvas_base.json must object JSON "
                         "{base_dir, base_sha}, not "
                         f"{type(data).__name__} — merge rejected")
    base_dir = data.get("base_dir")
    if not isinstance(base_dir, str) or not base_dir.strip():
        raise ValueError("canvas_base.json base_dir must string "
                         "non-empty — merge rejected")
    if len(base_dir) > MAX_CMD_LEN:
        raise ValueError("canvas_base.json base_dir exceed "
                         f"{MAX_CMD_LEN} character — merge rejected")
    base_sha = data.get("base_sha")
    if "base_sha" in data and not isinstance(base_sha, str):
        raise ValueError("canvas_base.json base_sha must string — "
                         "merge rejected")
    jalur = Path(base_dir)
    if not jalur.is_absolute():
        jalur = Path(canvas_dir) / jalur
    if jalur.is_symlink() or not jalur.is_dir():
        raise ValueError(f"base_dir not found: "
                         f"{_pendek(base_dir)}")
    _beda_dir(("base", jalur), ("kanvas", canvas_dir))
    return str(jalur), base_sha


def cmd_pre(base_dir, canon_dir, canvas_dir):
    """(a) Before merge: K, V, CONFLICT + decision per file."""
    _beda_dir(("base", base_dir), ("kanonis", canon_dir),
              ("kanvas", canvas_dir))
    base = _inventaris(base_dir)
    kanon = _inventaris(canon_dir)
    kanvas = _inventaris(canvas_dir)
    semua = set(base) | set(kanon) | set(kanvas)
    k = sorted(p for p in semua if base.get(p) != kanon.get(p))
    v = sorted(p for p in semua if base.get(p) != kanvas.get(p))
    konflik = sorted(set(k) & set(v))
    keputusan = {}
    for p in v:
        if p in konflik:
            keputusan[p] = "merge-3-arah"
        elif p not in kanvas:
            keputusan[p] = "delete (canvas delete)"
        elif p not in kanon:
            keputusan[p] = "copy (file new)"
        else:
            keputusan[p] = "salin"
    for p in k:
        if p not in v:
            keputusan[p] = "jangan-sentuh"
    return {"base_dir": str(base_dir), "kanon_dir": str(canon_dir),
            "canvas_dir": str(canvas_dir), "K": k, "V": v,
            "KONFLIK": konflik, "keputusan": keputusan}


def _validasi_invariant(entri):
    """Schema invariant strict (P21): entry broken = fail, not crash
    and not pass vakum. Exact one file/cmd, key foreign rejected,
    min int >= 1, regex cmd must group tangkap, expect string
    (kereta 4: int not dikoersi), expect_prefix non-empty.
    Return reason broken or None."""
    if not isinstance(entri, dict):
        return "entry not mapping"
    asing = set(entri) - KUNCI_INVARIAN
    if asing:
        return f"key foreign {_pendek(sorted(map(str, asing)))}"
    if not isinstance(entri.get("id"), str) or not entri["id"].strip():
        return "id empty/not string"
    if ("file" in entri) == ("cmd" in entri):
        return "must exact one from file/cmd"
    if "regex" in entri:
        if not isinstance(entri["regex"], str) or not entri["regex"]:
            return "regex empty/not string"
        if len(entri["regex"]) > MAX_REGEX_LEN:
            return f"regex exceed {MAX_REGEX_LEN} character"
        try:
            pola = re.compile(entri["regex"])
        except (re.error, OverflowError, RecursionError) as exc:
            return (f"regex not valid ({type(exc).__name__}): "
                    f"{_pendek(str(exc))}")
        if "cmd" in entri and pola.groups < 1:
            return "regex cmd without group tangkap"
    if "file" in entri:
        if not isinstance(entri["file"], str) or not entri["file"]:
            return "file empty/not string"
        if "regex" not in entri:
            return "invariant file without regex"
        minimum = entri.get("min", 1)
        if type(minimum) is not int or minimum < 1:
            return "min must int >= 1"
        if "expect" in entri or "expect_prefix" in entri:
            return "invariant file not using expect"
    else:
        if not isinstance(entri["cmd"], str) or not entri["cmd"].strip():
            return "cmd empty/not string"
        if len(entri["cmd"]) > MAX_CMD_LEN:
            return f"cmd exceed {MAX_CMD_LEN} character"
        if "min" in entri:
            return "invariant cmd not using min"
        if "expect" not in entri and "expect_prefix" not in entri:
            return "invariant cmd without expect/expect_prefix"
        if "expect_prefix" in entri and (
                not isinstance(entri["expect_prefix"], str)
                or not entri["expect_prefix"]):
            return "expect_prefix empty/not string"
        if "expect" in entri and not isinstance(entri["expect"], str):
            return "expect must string (quote its number)"
        if "regex" in entri and "expect" not in entri:
            return "regex cmd without expect"
        if "expect" in entri and "expect_prefix" in entri:
            return "expect and expect_prefix simultaneously"
    return None


def _cek_invariant(entri, cwd):
    """One invariant -> (pass, detail).

    Type field penentu is validated strict and NOT dikoersi: `min`
    must int non-bool >= 1 (bool/float/string/zero/negative = invariant
    fail — int(False)=0 and int(0.9)=0 first pass invariant
    that never match), file/cmd/regex/expect/expect_prefix
    must string (expect: true first pass melawan output "True"
    through str()). Form entry that ambiguous (file+cmd, expect+
    expect_prefix, min without file, etc..) fail clean.

    Kereta 4: file invariant must inside cwd, regular not
    symlink/hardlink/FIFO, read ber-cap through safe_io; output
    command streaming ber-cap 1 MiB; regex through worker
    ber-timeout. All violation = invariant FAIL (False, detail
    short), not hang and not pass silent."""
    if not isinstance(entri, dict):
        return False, f"?: entry invariant must mapping, not " \
                      f"{type(entri).__name__}"
    rusak = _validasi_invariant(entri)
    if rusak:
        return False, (f"{_pendek(str(entri.get('id', '?')), 64)}: "
                       f"invariant broken: {rusak}")
    iid = _pendek(str(entri.get("id", "?")), 64).strip("'")
    if "file" in entri and "cmd" in entri:
        return False, f"{iid}: invariant ambiguous — file and cmd sekaligus"
    if "file" in entri:
        asing = set(entri) & {"expect", "expect_prefix"}
        if asing:
            return False, (f"{iid}: invariant file must not load "
                           f"{sorted(asing)}")
        if not isinstance(entri["file"], str) or not entri["file"]:
            return False, f"{iid}: file must string non-empty"
        if not isinstance(entri.get("regex"), str) or not entri["regex"]:
            return False, f"{iid}: regex must string non-empty"
        minimum = entri.get("min", 1)
        if type(minimum) is not int or minimum < 1:
            return False, (f"{iid}: min must int >= 1, not "
                           f"{_pendek(minimum)} "
                           f"({type(minimum).__name__})")
        # File target must Inside cwd: path absolute / "../"
        # exit tree rejected (invariant must not read file
        # outside tree that is judged).
        akar = Path(cwd).resolve()
        p = (akar / entri["file"]).resolve() \
            if not Path(entri["file"]).is_absolute() else None
        if p is None or (p != akar and akar not in p.parents):
            return False, (f"{iid}: file outside directory invariant "
                           f"rejected: {_pendek(entri['file'])}")
        # resolve() follow symlink component; file final remain
        # checked lstat in path Original so that symlink its file
        # itself caught, not only targetnya.
        p_asli = Path(cwd) / entri["file"]
        try:
            data = _baca_reguler(p_asli, MAX_TEKS_INVARIAN,
                                 "file invariant", boleh_hilang=True)
        except ValueError as exc:
            return False, f"{iid}: {exc}"
        if data is None:
            return False, (f"{iid}: file no: "
                           f"{_pendek(entri['file'])}")
        teks = data.decode("utf-8", "replace")
        try:
            # Count exactly until 1000 (detail honest for file
            # lazim), stop in minimum if minimum more large.
            hasil = _regex_berbatas(entri["regex"], teks,
                                    mode="hitung",
                                    minimum=max(minimum, 1000))
        except ValueError as exc:
            return False, f"{iid}: {exc}"
        jumlah = hasil.get("jumlah", 0)
        if jumlah >= minimum:
            return True, f"{iid}: {jumlah} match (>= {minimum})"
        return False, (f"{iid}: only {jumlah} match "
                       f"(need >= {minimum}) for "
                       f"{_pendek(entri['regex'])}")
    if "min" in entri:
        return False, f"{iid}: min only for invariant file"
    if not isinstance(entri.get("cmd"), str) or not entri["cmd"]:
        return False, f"{iid}: cmd must string non-empty"
    for _f in ("expect", "expect_prefix", "regex"):
        if _f in entri and not isinstance(entri[_f], str):
            return False, (f"{iid}: {_f} must string (quote its number), "
                           f"not {_pendek(entri[_f])}")
        if _f in entri and len(entri[_f]) > MAX_CMD_LEN:
            return False, f"{iid}: {_f} exceed {MAX_CMD_LEN} character"
    if "expect" in entri and "expect_prefix" in entri:
        return False, f"{iid}: invariant ambiguous — expect and expect_prefix"
    if "expect_prefix" in entri and "regex" in entri:
        return False, f"{iid}: invariant ambiguous — expect_prefix and regex"
    # Timeout 300 second (not 120): run_judge --self-test need ~65 dtk
    # itself and ever dibunuh exact 300 dtk three times in CI (fix17) —
    # 120 dtk too strict if machine sibuk (invariant this had time fail
    # only because timeout when CI way simultaneously). Output now
    # streaming ber-cap 1 MiB (stdout+stderr): `yes` dibunuh segrup.
    try:
        kode, keluar, _galat = _jalankan_bercap(entri["cmd"], cwd)
    except ValueError as exc:
        return False, f"{iid}: {exc}"
    out = keluar.decode("utf-8", "replace").strip()
    if kode != 0:
        return False, f"{iid}: exit {kode}: {_pendek(out[:200])}"
    if "expect" in entri and "regex" in entri:
        try:
            hasil = _regex_berbatas(entri["regex"], out)
        except ValueError as exc:
            return False, f"{iid}: {exc}"
        grup1 = hasil["grup"][0] if hasil.get("cocok") \
            and hasil.get("lastindex") else None
        if grup1 is not None and grup1 == entri["expect"]:
            return True, (f"{iid}: {_pendek(grup1)} == "
                          f"{_pendek(entri['expect'])}")
        return False, (f"{iid}: regex {_pendek(entri['regex'])} on "
                       f"{_pendek(out[:120])} != expect "
                       f"{_pendek(entri['expect'])}")
    if "expect_prefix" in entri:
        if out.startswith(entri["expect_prefix"]):
            return True, (f"{iid}: prefix match "
                          f"{_pendek(entri['expect_prefix'])}")
        return False, (f"{iid}: {_pendek(out[:40])} not berawalan "
                       f"{_pendek(entri['expect_prefix'])}")
    if "expect" in entri:
        if out == entri["expect"]:
            return True, f"{iid}: {_pendek(out)} == expect"
        return False, (f"{iid}: {_pendek(out)} != expect "
                       f"{_pendek(entri['expect'])}")
    return False, f"{iid}: invariant without expect/expect_prefix/regex"


def _muat_invariants(jalur):
    # yaml_lite.load_file already read through safe_io ber-cap
    # (FIFO/device rejected), but follow symlink; check
    # lstat first so that symlink/hardlink invariants.yaml rejected.
    _cek_reguler(jalur, "invariants.yaml")
    import yaml_lite
    try:
        data = yaml_lite.load_file(jalur)
    except ValueError:
        raise  # YamlLiteError (including key duplicate) already clean
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"invariants not readable "
                         f"({_pendek(str(jalur))}): {exc}")
    if not isinstance(data, list):
        raise ValueError(f"invariants.yaml must list entry: "
                         f"{_pendek(str(jalur))}")
    if not data:
        raise ValueError("invariants.yaml must list entry "
                         f"not-empty: {_pendek(str(jalur))}")
    for entri in data:
        if not isinstance(entri, dict):
            raise ValueError(
                "invariants.yaml entry must mapping, not "
                f"{type(entri).__name__}: {_pendek(str(jalur))}")
    ids = [e["id"] for e in data
           if isinstance(e.get("id"), str) and e["id"].strip()]
    if len(ids) != len(set(ids)):
        raise ValueError("id invariant duplicate")
    return data


def _id_echo(nilai):
    """Echo id invariant in result JSON: short like detail
    (EGM security M2 — id 200.000 character first diecho intact,
    output 200.268 byte). Id lazim (<=64 character / int) intact."""
    if isinstance(nilai, str):
        return nilai if len(nilai) <= 64 else nilai[:64] + "..."
    if isinstance(nilai, int) and not isinstance(nilai, bool):
        return nilai
    return _pendek(nilai, 64)


def _jalankan_entri_invariants(entri_list, cwd, invariants_path):
    hasil = []
    ok = True
    for entri in entri_list:
        lolos, detail = _cek_invariant(entri, cwd)
        hasil.append({"id": _id_echo(entri.get("id", "?")),
                      "lolos": lolos, "detail": detail})
        ok = ok and lolos
    return {"dir": str(cwd), "invariants": str(invariants_path),
            "hasil": hasil, "ok": ok}


def cmd_invariants(cwd, invariants_path):
    """Run all invariant on one directory. File this
    is believed operator (C-5): entry cmd dieksekusi shell=True —
    only for file invariant main/explicit, NOT union
    merged (see _cmd_invariants_union_merged)."""
    return _jalankan_entri_invariants(
        _muat_invariants(invariants_path), cwd, invariants_path)


def _cmd_invariants_union_merged(cwd, merged_path, entri_utama,
                                 hasil_utama):
    """Union K1-2 on merged/invariants.yaml (K1c-1): file
    merged is tulisan canvas that currently is verified, not yet
    trusted — union Only run entry file/regex.
    Entry cmd merged that identical exactly (id + entire field)
    with entry file invariant main already terwakili run main:
    not run repeat (without side-effect dobel), result main
    dicerminkan. Entry cmd new/different (including expect only
    different — path update number) = fail explicit Without execution;
    operator that approve its run through --invariants
    merged/invariants.yaml explicit (file main = merged,
    union terlewati because content identical). Entry broken/ambiguous
    (file+cmd, without id) follow path cmd if load key cmd:
    fail without execution, not pass silent."""
    utama = {}
    for entri, h in zip(entri_utama, hasil_utama):
        if isinstance(entri.get("id"), str):
            utama[entri["id"]] = (entri, h["lolos"])
    hasil = []
    ok = True
    for entri in _muat_invariants(merged_path):
        iid = _id_echo(entri.get("id", "?"))
        if "cmd" in entri:
            pasangan = utama.get(entri["id"]) \
                if isinstance(entri.get("id"), str) else None
            if pasangan is not None and pasangan[0] == entri:
                lolos = pasangan[1]
                detail = (f"{iid}: cmd identical invariant main — "
                          "terwakili run main, not run "
                          f"repeat (main {'lolos' if lolos else 'gagal'})")
            else:
                lolos = False
                detail = (f"{iid}: cmd merged new/different from "
                          "invariant main — not dieksekusi "
                          "(union merged only file/regex; "
                          "approval operator through --invariants "
                          "merged/invariants.yaml explicit)")
        else:
            lolos, detail = _cek_invariant(entri, cwd)
        hasil.append({"id": iid, "lolos": lolos, "detail": detail})
        ok = ok and lolos
    return {"dir": str(cwd), "invariants": str(merged_path),
            "hasil": hasil, "ok": ok}


def _digest_inventaris(inv):
    """Digest canonical inventory {path: sidik} (P25)."""
    bahan = json.dumps(inv, sort_keys=True, ensure_ascii=True,
                       separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(bahan).hexdigest()


def _sidik_terabaikan(d):
    """Fingerprint content neglected non-.git (fix EGM combined):
    target root, __pycache__ all level, *.pyc — hash content + mode
    Full (bit rw follow) per file, mode directory, target
    symlink/nonreguler as is. Report post + preflight
    tie dict this (through field fingerprint_neglected_merged and
    digest_merged) so that payload .pyc/target that ditukar
    after gate = report stale. .git not diikat in here:
    its region scan terlindungi P29 (including scan key execution
    config fail-closed cap 1 MiB EGM r2, indireksi commondir/
    gitdir and remote.*.uploadpack/receivepack EGM r3) + snapshot
    hash mutation; tie .git will membasikan report by
    operation git rutin. Konsekuensi that stated: change
    .git benign-to-benign after report pass (that caught
    only execution/broken/>cap/indireksi), and config global/
    system git outside merged not in-scan. Cap count/total
    equal to cap tree."""
    d = Path(d)
    out = {}
    total = 0

    def _catat(rel, p):
        nonlocal total
        if len(out) >= MAX_POHON_BERKAS:
            raise ValueError("neglected exceed cap "
                             f"{MAX_POHON_BERKAS} entry — rejected")
        st = os.lstat(p)
        mode_penuh = stat_mod.S_IMODE(st.st_mode) & 0o7777
        if stat_mod.S_ISLNK(st.st_mode):
            out[rel] = (f"abaian-symlink:{os.readlink(p)}"
                        f":m{mode_penuh:o}")
        elif stat_mod.S_ISDIR(st.st_mode):
            out[rel] = f"abaian-dir:m{mode_penuh:o}"
        elif not stat_mod.S_ISREG(st.st_mode):
            out[rel] = ("abaian-nonreguler:"
                        f"{stat_mod.S_IFMT(st.st_mode):o}"
                        f":m{mode_penuh:o}")
        else:
            total += st.st_size
            if total > MAX_POHON_BYTES:
                raise ValueError("neglected exceed cap "
                                 f"{MAX_POHON_BYTES} byte — rejected")
            out[rel] = (f"abaian:{_hash_abaian(p, cap=MAX_POHON_BYTES)}"
                        f":m{mode_penuh:o}")

    def _galat_walk(exc):
        raise ValueError("directory not readable: "
                         f"{_pendek(str(exc.filename))}")

    for akar, dirs, files in os.walk(d, followlinks=False,
                                     onerror=_galat_walk):
        akar_p = Path(akar)
        rel_akar = akar_p.relative_to(d).as_posix()
        simpan = []
        for nama in sorted(dirs):
            rel = nama if rel_akar == "." else f"{rel_akar}/{nama}"
            seg = rel.split("/")
            if ".git" in seg:
                continue
            if seg[0] == "target" or "__pycache__" in seg:
                _catat(rel, akar_p / nama)
                if (akar_p / nama).is_symlink():
                    continue
            simpan.append(nama)
        dirs[:] = simpan
        for nama in sorted(files):
            rel = nama if rel_akar == "." else f"{rel_akar}/{nama}"
            seg = rel.split("/")
            if ".git" in seg:
                continue
            if seg[0] == "target" or "__pycache__" in seg \
                    or rel.endswith(ABAIKAN_AKHIR):
                _catat(rel, akar_p / nama)
    return out


def _sidik_direktori_konten(d):
    """Fingerprint directory content (EGM r2 K2.4): {rel: dir:m<mode
    penuh>} for root "." + each directory content, including dir
    empty — chmod 777 directory content or dir empty new
    after report change digest (report stale), mirror
    note directory in snapshot _inventory(sertakan_abaian).
    Directory abaian (root .git/target, __pycache__ all level)
    dipangkas: its region fingerprint neglected/snapshot abaian.
    Symlink directory content recorded targetnya and not followed
    (inventory ordinary its reject; this pertahanan path digest
    directly). Cap count equal to cap tree, fail-closed."""
    d = Path(d)
    st_root = os.lstat(d)
    mode_root = stat_mod.S_IMODE(st_root.st_mode) & 0o7777
    if stat_mod.S_ISLNK(st_root.st_mode):
        return {".": f"dir-symlink:{os.readlink(d)}:m{mode_root:o}"}
    out = {".": f"dir:m{mode_root:o}"}

    def _galat_walk(exc):
        raise ValueError("directory not readable: "
                         f"{_pendek(str(exc.filename))}")

    for akar, dirs, _files in os.walk(d, followlinks=False,
                                      onerror=_galat_walk):
        akar_p = Path(akar)
        rel_akar = akar_p.relative_to(d).as_posix()
        simpan = []
        for nama in sorted(dirs):
            rel = nama if rel_akar == "." else f"{rel_akar}/{nama}"
            seg = rel.split("/")
            if nama == "__pycache__" or "__pycache__" in seg \
                    or seg[0] in (".git", "target"):
                continue  # abaian: dipangkas, not content
            if len(out) >= MAX_POHON_BERKAS:
                raise ValueError("directory content exceed cap "
                                 f"{MAX_POHON_BERKAS} entry — rejected")
            st = os.lstat(akar_p / nama)
            mode_penuh = stat_mod.S_IMODE(st.st_mode) & 0o7777
            if stat_mod.S_ISLNK(st.st_mode):
                out[rel] = (f"dir-symlink:{os.readlink(akar_p / nama)}"
                            f":m{mode_penuh:o}")
                continue
            out[rel] = f"dir:m{mode_penuh:o}"
            simpan.append(nama)
        dirs[:] = simpan
    return out


def _digest_pohon(d, inv, sidik_terabaikan=None):
    """Digest inventory + mode Full each file content (bit rw
    follow — chmod 666 after report = digest change; fingerprint
    inventory itself remain exec+special so that merged 777 vs
    canonical 755 not become regression merge) + fingerprint neglected
    non-.git + fingerprint directory content (mode full + dir empty,
    EGM r2) (P25 + fix EGM combined/r2)."""
    entri = []
    for rel, sidik in sorted(inv.items()):
        try:
            mode = stat_mod.S_IMODE(
                os.lstat(Path(d) / rel).st_mode) & 0o7777
        except OSError:
            mode = -1
        entri.append([rel, sidik, mode])
    if sidik_terabaikan is None:
        sidik_terabaikan = _sidik_terabaikan(d)
    bahan = json.dumps({"inventaris": entri,
                        "terabaikan": sidik_terabaikan,
                        "direktori": _sidik_direktori_konten(d)},
                       sort_keys=True, ensure_ascii=True,
                       separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(bahan).hexdigest()


# Key [core] that its value command that run git
# (EGM r2 K2.3.2 + sekeluarga): kehadiran key only marked,
# value empty/false also fail-closed — reset valid remain rejected
# gate, same like hooksPath/include previous.
_KUNCI_EKSEKUSI_CORE = {"hookspath", "fsmonitor", "sshcommand",
                        "pager", "gitproxy", "askpass", "editor",
                        "alternaterefscommand"}


def _nilai_awal_config(nilai):
    """Prefix value config for check alias !/ext::: space and
    quote double pembuka discarded (git: alias x = "!evil" is
    alias shell; quote single NOT quote in git config)."""
    if nilai is None:
        return ""
    v = nilai.strip()
    if v.startswith('"'):
        v = v[1:].lstrip()
    return v


def _label_eksekusi_config(teks):
    """Label key execution in text config git (EGM r2).

    Parser section/key, not substring: comment that mention
    fsmonitor not marked, key after padding comment
    remain caught, section/key case-insensitive, form
    deprecated [filter.x], subsection [credential "..."] helper,
    key+section sebaris ([core] fsmonitor = ...), and
    kelanjutan line value (alias x = \\ + !evil) ditangani.
    Line that not readable as section/key/comment
    lift ValueError (fail-closed: config broken = problem,
    not pass senyap). Value never in-echo to label."""
    labels = []

    def _tambah(label):
        if label not in labels:
            labels.append(label)

    def _sub(subsection):
        return (subsection or "*")[:64]

    fisik = teks.lstrip("\ufeff").splitlines()
    section = None
    subsection = None
    i = 0
    while i < len(fisik):
        baris = fisik[i]
        i += 1
        # Kelanjutan only for line value key=... that
        # end backslash not-terescape; line comment/
        # section that end \ NOT join (git remain
        # read line next as line itself).
        while True:
            s0 = baris.strip()
            if s0.startswith((";", "#", "[")) or "=" not in baris \
                    or not baris.endswith("\\"):
                break
            if (len(baris) - len(baris.rstrip("\\"))) % 2 == 0 \
                    or i >= len(fisik):
                break
            baris = baris[:-1] + fisik[i]
            i += 1
        s = baris.strip()
        if not s or s[0] in ";#":
            continue
        if s.startswith("["):
            m = re.match(
                r'\[\s*([A-Za-z0-9][A-Za-z0-9.-]*)'
                r'(?:\s+"((?:\\.|[^"\\])*)")?\s*\](.*)$', s)
            if not m:
                raise ValueError("header section not readable")
            raw = m.group(1).lower()
            if m.group(2) is not None:
                section = raw
                subsection = re.sub(r"\\(.)", r"\1", m.group(2))
            elif "." in raw:
                section, subsection = raw.split(".", 1)
            else:
                section, subsection = raw, None
            if section in ("include", "includeif"):
                _tambah(section)
            # Remainder after ] may comment or key sebaris
            # ([core] fsmonitor = /tmp/x read git as key).
            s = m.group(3).strip()
            if not s or s[0] in ";#":
                continue
        if section is None:
            raise ValueError("key without section")
        m = re.match(r"([A-Za-z][A-Za-z0-9-]*)\s*(?:=(.*))?$",
                     s, re.DOTALL)
        if not m:
            raise ValueError("line key not readable")
        key = m.group(1).lower()
        awal = _nilai_awal_config(m.group(2))
        if section == "core" and subsection is None \
                and key in _KUNCI_EKSEKUSI_CORE:
            _tambah(f"core.{key}")
        elif section in ("include", "includeif"):
            _tambah(section)
        elif section == "credential" and key == "helper":
            _tambah("credential.helper")
        elif section == "filter" \
                and key in ("clean", "smudge", "process"):
            _tambah(f"filter.{_sub(subsection)}.{key}")
        elif section == "alias" and subsection is None \
                and awal.startswith("!"):
            _tambah(f"alias.{key} (!)")
        elif section == "pager" and subsection is None:
            _tambah(f"pager.{key}")
        elif section == "diff" and (
                (subsection is None and key == "external")
                or key in ("command", "textconv")):
            _tambah(f"diff.{_sub(subsection)}.{key}")
        elif section == "merge" and key == "driver":
            _tambah(f"merge.{_sub(subsection)}.driver")
        elif section in ("mergetool", "difftool") and key == "cmd":
            _tambah(f"{section}.{_sub(subsection)}.cmd")
        elif section == "sequence" and subsection is None \
                and key == "editor":
            _tambah("sequence.editor")
        elif section == "interactive" and subsection is None \
                and key == "difffilter":
            _tambah("interactive.difffilter")
        elif section == "gpg" and key == "program":
            _tambah("gpg.program")
        elif section in ("browser", "man") \
                and key in ("cmd", "path"):
            _tambah(f"{section}.{_sub(subsection)}.{key}")
        elif section in ("help", "web") and subsection is None \
                and key == "browser":
            _tambah(f"{section}.browser")
        elif section == "imap" and key == "tunnel":
            _tambah("imap.tunnel")
        elif section == "sendemail" and subsection is None \
                and key == "smtpserver" and "/" in awal:
            _tambah("sendemail.smtpserver (program)")
        elif section == "uploadpack" and subsection is None \
                and key == "packobjectshook":
            _tambah("uploadpack.packobjectshook")
        elif section == "remote" and key == "proxy":
            _tambah("remote.*.proxy")
        elif section == "remote" \
                and key in ("uploadpack", "receivepack"):
            # Command shell ssh when fetch/push (EGM r3 K2.3.2),
            # sekeluarga remote.*.proxy/core.sshCommand; kehadiran
            # key only marked, value empty also fail-closed.
            _tambah(f"remote.*.{key}")
        elif section in ("remote", "submodule") \
                and key in ("url", "pushurl") \
                and awal.lower().startswith("ext::"):
            _tambah(f"{section}.*.{key} (ext::)")
        elif section == "submodule" and key == "update" \
                and awal.startswith("!"):
            _tambah("submodule.*.update (!)")
        elif section == "url" \
                and key in ("insteadof", "pushinsteadof") \
                and (subsection or "").lower().startswith("ext::"):
            _tambah("url.ext::.insteadof")
    return labels


def _masalah_config_git(q, rel):
    """Scan one file config git fail-closed (EGM r2 K2.3.1):
    read ber-cap MAX_CONFIG_BYTES — config exceed cap is
    TERLINDUNGI, not cut at 1 MiB first so that
    hooksPath after padding comment pass senyap. Symlink
    config followed (target itulah that read git); symlink
    putus/not regular/not readable/broken/null byte also
    TERLINDUNGI, not text empty. O_NONBLOCK + fstat so that
    FIFO not menggantung scan."""
    try:
        fd = os.open(q, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        return [f"TERLINDUNGI {rel}: config git not readable/"
                "symlink putus in merged"]
    try:
        if not stat_mod.S_ISREG(os.fstat(fd).st_mode):
            return [f"TERLINDUNGI {rel}: config git not file "
                    "regular in merged"]
        potongan = []
        total = 0
        while total <= MAX_CONFIG_BYTES:
            data = os.read(fd, min(65_536,
                                   MAX_CONFIG_BYTES + 1 - total))
            if not data:
                break
            potongan.append(data)
            total += len(data)
    except OSError:
        return [f"TERLINDUNGI {rel}: config git not readable "
                "in merged"]
    finally:
        os.close(fd)
    data = b"".join(potongan)
    if len(data) > MAX_CONFIG_BYTES:
        return [f"TERLINDUNGI {rel}: config git exceed cap "
                f"{MAX_CONFIG_BYTES} byte in merged (fail-closed, "
                "not cut silent-silent)"]
    if b"\x00" in data:
        return [f"TERLINDUNGI {rel}: config git contain null "
                "byte in merged"]
    try:
        labels = _label_eksekusi_config(
            data.decode("utf-8", errors="replace"))
    except ValueError as exc:
        return [f"TERLINDUNGI {rel}: config git not readable "
                f"({exc}) in merged"]
    if labels:
        return [f"TERLINDUNGI {rel}: key execution config git "
                f"in merged: {', '.join(labels[:8])}"]
    return []


def _scan_terlindungi(merged_dir, merged_inv):
    """P29: payload path neglected + marker conflict.

    Hook only if executable/symlink; MERGE_MSG stale only not
    state not yet done; ======= only marker if exists
    <<<<<<</>>>>>>> in file same (title setext Markdown valid).
    Abaian selaras inventory combined: .git/target only root,
    __pycache__ per-packet, *.pyc; target nested is content.
    Config git (.git/config, config.worktree, config below
    .git/modules/.git/worktrees, and .gitmodules content) in-scan
    fail-closed ber-cap MAX_CONFIG_BYTES for key execution
    (EGM r2, including remote.*.uploadpack/receivepack EGM r3):
    exceed cap/not readable/broken = TERLINDUNGI, not
    cut or is considered empty. Kehadiran commondir/gitdir
    in .git which also marked TERLINDUNGI (EGM r3): indireksi
    that mengalihkan config+hooks that valid exit region
    scan, targetnya not is solved/in-scan. Symlink
    directory perantara in .git also marked (EGM r4): rglob
    not its trace so that content in its back not ter-scan;
    symlink file config remain followed+in-scan. Limit: config
    global/system git outside merged not in-scan. Read marker
    ber-cap."""
    masalah, terabaikan = [], []
    d = Path(merged_dir)
    # Walk ber-onerror, not rglob: rglob menelan error scandir
    # subdir .git (e.g.. .git/hooks chmod 000 after report)
    # so that hook in its back pass senyap in preflight that
    # not have snapshot penutup like post (EGM merge-gate
    # -live B1). Directory not readable = TERLINDUNGI fail-closed.
    _entri = []

    def _galat_walk(exc):
        _p = Path(exc.filename) if exc.filename else d
        try:
            _rel = _p.relative_to(d).as_posix()
        except ValueError:
            _rel = str(_p)
        masalah.append(
            f"TERLINDUNGI {_rel}: directory not readable when "
            "scan terlindungi (content in its back not ter-scan)")

    for _akar, _dirs, _files in os.walk(d, onerror=_galat_walk):
        for _nama in _dirs + _files:
            _entri.append(Path(_akar) / _nama)
    for q in sorted(_entri):
        rel = q.relative_to(d).as_posix()
        seg = rel.split("/")
        if any(s.lower() == ".git" for s in seg):
            # Case-insensitive: in filesystem not peka letter .GIT
            # is .git that same (EGM r4 note).
            terabaikan.append(rel)
            i = next(j for j, s in enumerate(seg)
                     if s.lower() == ".git")
            sisa = seg[i + 1:]
            sisa_rendah = [s.lower() for s in sisa]
            if not sisa and (q.is_symlink() or q.is_file()):
                masalah.append(f"TERLINDUNGI {rel}: .git symlink/file gitdir")
            if sisa_rendah == ["hooks"] and q.is_symlink():
                masalah.append(f"TERLINDUNGI {rel}: .git/hooks symlink")
            if sisa and q.is_symlink() and q.is_dir():
                # Symlink directory perantara in .git (EGM r4 B1):
                # rglob not its trace, become commondir/config/
                # hook in its back pass scan senyap. Kehadiran only
                # marked fail-closed; symlink file config remain
                # followed+in-scan targetnya (vector EGM r2), symlink
                # hook remain marked branch hook below.
                masalah.append(
                    f"TERLINDUNGI {rel}: symlink directory in .git "
                    "merged (content in its back not ter-scan)")
            if sisa and sisa[-1].lower() in ("commondir", "gitdir"):
                # Indireksi gitdir (EGM r3 K2.3.1): commondir
                # mengalihkan config+hooks that valid to directory
                # other (absolute/relative, in .git which also including
                # modules/worktrees/nested) without through include;
                # gitdir in worktrees menunjuk back gitdir main.
                # Kehadiran only marked fail-closed — target NOT
                # is solved/in-scan (resolusi opening race and
                # region outside merged); tree merged valid not
                # carry metadata linked-worktree. Case-insensitive
                # for filesystem not peka letter.
                masalah.append(
                    f"TERLINDUNGI {rel}: indireksi "
                    f"{sisa[-1].lower()} git in merged")
            if len(sisa) >= 2 and sisa_rendah[0] == "hooks" \
                    and not rel.lower().endswith(".sample"):
                try:
                    mode = q.lstat().st_mode
                except OSError:
                    mode = 0
                if q.is_symlink() or mode & 0o111:
                    masalah.append(f"TERLINDUNGI {rel}: hook git active in merged")
            if sisa and sisa[0] in ("MERGE_HEAD", "CHERRY_PICK_HEAD",
                                    "REBASE_HEAD", "REVERT_HEAD",
                                    "rebase-merge", "rebase-apply"):
                masalah.append(f"TERLINDUNGI {rel}: state merge not yet done")
            config_git = bool(sisa) \
                and sisa_rendah[-1] in ("config", "config.worktree") \
                and (len(sisa) == 1
                     or sisa_rendah[0] in ("modules", "worktrees"))
            if config_git:
                masalah.extend(_masalah_config_git(q, rel))
            if sisa and not config_git and not q.is_dir() \
                    and not q.is_symlink() and not q.is_file():
                masalah.append(f"TERLINDUNGI {rel}: entry not regular in .git")
            continue
        if rel == "canvas_base.json":
            masalah.append("TERLINDUNGI canvas_base.json: metadata canvas "
                           "must not exists in result merge")
            continue
        abaian = (seg[0] == "target" or "__pycache__" in seg
                  or rel.endswith(ABAIKAN_AKHIR))
        if seg[-1] == ".gitmodules" and not abaian \
                and q.is_file() and not q.is_symlink():
            # .gitmodules is config git content: submodule
            # update !.../url ext:: is execution (sekeluarga
            # K2.3.2); symlink/FIFO-nya marked branch below.
            masalah.extend(_masalah_config_git(q, rel))
        if q.is_symlink() or not q.is_file():
            if q.is_dir() and not q.is_symlink():
                continue
            if abaian:
                terabaikan.append(rel)
            else:
                masalah.append(f"TERLINDUNGI {rel}: entry not file regular")
            continue
        if abaian:
            terabaikan.append(rel)
    for rel in sorted(merged_inv):
        try:
            data = _baca_reguler(d / rel, MAX_BERKAS_BYTES,
                                 f"file merged {rel}",
                                 boleh_hilang=True)
        except ValueError:
            masalah.append(f"TERLINDUNGI {rel}: file merged not "
                           "regular/exceed cap when scan")
            continue
        if data is None:
            continue
        baris = data.decode("utf-8", errors="replace").splitlines()
        ada_awal = any(b.startswith("<<<<<<< ") or b == "<<<<<<<"
                       for b in baris)
        ada_akhir = any(b.startswith(">>>>>>> ") or b == ">>>>>>>"
                        for b in baris)
        if ada_awal or ada_akhir:
            masalah.append(f"TERLINDUNGI {rel}: marker conflict not yet "
                           "done in merged")
    return masalah, sorted(set(terabaikan))


def _subsequence(needle, hay):
    it = iter(hay)
    return all(any(x == y for y in it) for x in needle)


def _tanpa_hapusan(baris, dihapus):
    """line without copy that deleted side other (multiset,
    sequence remainder retained)."""
    sisa = collections.Counter(dihapus)
    out = []
    for b in baris:
        if sisa[b] > 0:
            sisa[b] -= 1
        else:
            out.append(b)
    return out


def cmd_post(base_dir, canon_dir, canvas_dir, merged_dir, invariants_path):
    """(c) Verification pasca-merge that fail-hard."""
    _beda_dir(("base", base_dir), ("kanonis", canon_dir),
              ("kanvas", canvas_dir), ("merged", merged_dir))
    pre = cmd_pre(base_dir, canon_dir, canvas_dir)
    _base_inv_awal = _inventaris(base_dir)
    _digest_awal = {n: _digest_pohon(d, _inventaris(d)) for n, d in
                    (("base", base_dir), ("kanonis", canon_dir),
                     ("kanvas", canvas_dir), ("merged", merged_dir))}
    base = pre["K"]
    kanvas = pre["V"]
    merged = _inventaris(merged_dir)
    kanon_inv = _inventaris(canon_dir)
    kanvas_inv = _inventaris(canvas_dir)
    masalah = []
    # (c1) Change canonical must not overturned.
    v_set = set(pre["V"])
    for p in base:
        if p not in v_set:
            # K-only (canvas not its change): merged == canonical exactly.
            if merged.get(p) != kanon_inv.get(p):
                masalah.append(f"REGRESI {p}: file canonical-only not "
                               "equal to canonical in result merge")
        elif (p not in kanon_inv or p not in kanvas_inv) and \
                merged.get(p) in (kanon_inv.get(p), kanvas_inv.get(p)):
            # Conflict delete-vs-ubah (P23): choose one side exactly
            # (including penghapusan) is resolusi valid; check
            # multiset two direction impossible dipenuhi.
            continue
        elif any((Path(d) / p).is_symlink()
                 for d in (base_dir, canon_dir, canvas_dir,
                           merged_dir)):
            # Symlink content already rejected inventory; branch this
            # closing lomba tukar file after inventory.
            if merged.get(p) not in (kanon_inv.get(p),
                                     kanvas_inv.get(p)):
                masalah.append(f"REGRESI {p}: conflict symlink — merged "
                               "not equal to canonical/canvas")
            continue
        else:
            _mode = {}
            for _nama, _dir in (("dasar", base_dir),
                                ("kanonis", canon_dir),
                                ("kanvas", canvas_dir),
                                ("gabung", merged_dir)):
                try:
                    _mode[_nama] = stat_mod.S_IMODE(
                        os.lstat(Path(_dir) / p).st_mode) & 0o7111
                except OSError:
                    _mode[_nama] = None
            # K1-1: mode 3-direction, not "wrong one side". If only
            # one side change mode since base, merged must mode
            # side that — mode side other = mode base, become rule old
            # pass merged bermode base that throw away change
            # mode the only (e.g.. +x canonical missing). Two side
            # change different: wrong one side valid (resolusi conflict);
            # two side same / not change: mode that only.
            if _mode["kanonis"] == _mode["kanvas"]:
                _mode_sah = (_mode["kanonis"],)
            elif _mode["kanonis"] == _mode["dasar"]:
                _mode_sah = (_mode["kanvas"],)
            elif _mode["kanvas"] == _mode["dasar"]:
                _mode_sah = (_mode["kanonis"],)
            else:
                _mode_sah = (_mode["kanonis"], _mode["kanvas"])
            if _mode["gabung"] not in _mode_sah:
                masalah.append(f"REGRESI {p}: mode merged "
                               f"{_mode['gabung']} not mode valid "
                               f"3-direction {_mode_sah} (base "
                               f"{_mode['dasar']}, canonical "
                               f"{_mode['kanonis']}, canvas "
                               f"{_mode['kanvas']})")
            # CONFLICT: (c1a-canonical) each copy canonical must remain exists
            # in merged — multiset: need(L) = count copy L in
            # canonical is reduced copy that deleted canvas itself
            # (canvas only can delete copy that exists in base).
            # Difference multiset naif (additional canonical − merged) NOT
            # enough: canonical that menggandakan x (base 1x -> canonical
            # 2x) then lose one copy in merge (1x) pass
            # because "additional {x:1}" indeed exists in merged — that
            # missing is copy second, and that only visible if
            # count merged is compared with count canonical.
            # (c1a-canvas, M-9 fix4) CERMINANNYA: each copy canvas
            # must remain exists in merged — need(L) = count copy L
            # in canvas is reduced copy that deleted canonical itself.
            # Without this, merge that throw away fix canvas (e.g..
            # a.txt = base + line canonical only) pass as ok.
            # (c1b-canonical) each line that deleted canonical since base
            # must not appear back, except canvas menambahkannya
            # itself (exists in additional multiset canvas vs base).
            # (c1b-canvas, M-9 fix4) CERMINANNYA: each line that
            # deleted canvas since base must not appear back,
            # except canonical menambahkannya itself.
            # EGM-B-5 fix4-b2: conflict BINARY cannot is verified
            # multiset line — decode errors="replace" menyamakan
            # byte invalid that different become line U+FFFD that
            # same, so that merged that not belonging canonical or
            # canvas pass. If version which also not UTF-8 valid,
            # merged must exactly the same byte-nya with canonical Or
            # canvas (ambil one side); besides that REGRESSION.
            _mentah = {}
            for _nama, _dir in (("dasar", base_dir), ("kanonis", canon_dir),
                                ("kanvas", canvas_dir),
                                ("gabung", merged_dir)):
                # Ber-cap + anti symlink/FIFO/hardlink (inventory
                # already its reject; this closing lomba tukar file
                # and cap size in path read conflict).
                _mentah[_nama] = _baca_reguler(
                    Path(_dir) / p, MAX_BERKAS_BYTES,
                    f"file conflict {p}", boleh_hilang=True)
            _biner = False
            for _isi in _mentah.values():
                if _isi is None:
                    continue
                try:
                    _isi.decode("utf-8")
                except UnicodeDecodeError:
                    _biner = True
                    break
            if _biner:
                if _mentah["gabung"] not in (_mentah["kanonis"],
                                             _mentah["kanvas"]):
                    masalah.append(
                        f"REGRESI {p}: conflict binary — merged not same "
                        "exactly with canonical or canvas (merge "
                        "binary cannot is verified per line)")
                continue
            dasar = _baris(Path(base_dir) / p)
            kanonis_baris = _baris(Path(canon_dir) / p)
            kanvas_baris = _baris(Path(canvas_dir) / p)
            gabung_baris = _baris(Path(merged_dir) / p)
            hitung_dasar = collections.Counter(dasar)
            hitung_kanonis = collections.Counter(kanonis_baris)
            hitung_kanvas = collections.Counter(kanvas_baris)
            hitung_gabung = collections.Counter(gabung_baris)
            hilang = collections.Counter()
            for baris, n_kanonis in hitung_kanonis.items():
                dihapus_kanvas = max(
                    0, hitung_dasar[baris] - hitung_kanvas[baris])
                perlu = n_kanonis - dihapus_kanvas
                if hitung_gabung[baris] < perlu:
                    hilang[baris] = perlu - hitung_gabung[baris]
            if hilang:
                contoh = [_pendek(x) for x in sorted(hilang.elements())[:3]]
                masalah.append(f"REGRESI {p}: {sum(hilang.values())} line "
                               f"canonical missing in merge, e.g.. {contoh!r}")
            hilang_kanvas = collections.Counter()
            for baris, n_kanvas in hitung_kanvas.items():
                dihapus_kanonis = max(
                    0, hitung_dasar[baris] - hitung_kanonis[baris])
                perlu = n_kanvas - dihapus_kanonis
                if hitung_gabung[baris] < perlu:
                    hilang_kanvas[baris] = perlu - hitung_gabung[baris]
            if hilang_kanvas:
                contoh = [_pendek(x) for x in sorted(hilang_kanvas.elements())[:3]]
                masalah.append(f"REGRESI {p}: {sum(hilang_kanvas.values())} "
                               f"line canvas missing in merge, e.g.. {contoh!r}")
            dihapus = _baris_dihapus(dasar, kanonis_baris)
            if dihapus:
                ditambah_kanvas = _baris_ditambah(dasar, kanvas_baris)
                for baris in dihapus:
                    batas = (hitung_kanonis[baris]
                             + ditambah_kanvas.get(baris, 0))
                    if hitung_gabung[baris] > batas:
                        masalah.append(
                            f"REGRESI {p}: penghapusan canonical back in "
                            f"merge: {_pendek(baris)} appear "
                            f"{hitung_gabung[baris]}x (canonical "
                            f"{hitung_kanonis[baris]}x + canvas adding "
                            f"{ditambah_kanvas.get(baris, 0)}x)")
            dihapus_kanvas = _baris_dihapus(dasar, kanvas_baris)
            if dihapus_kanvas:
                ditambah_kanonis = _baris_ditambah(dasar, kanonis_baris)
                for baris in dihapus_kanvas:
                    batas = (hitung_kanvas[baris]
                             + ditambah_kanonis.get(baris, 0))
                    if hitung_gabung[baris] > batas:
                        masalah.append(
                            f"REGRESI {p}: penghapusan canvas back in "
                            f"merge: {_pendek(baris)} appear "
                            f"{hitung_gabung[baris]}x (canvas "
                            f"{hitung_kanvas[baris]}x + canonical adding "
                            f"{ditambah_kanonis.get(baris, 0)}x)")
            # P26 (git merge-file): multiset buta sequence — merged
            # must mempertahankan sequence relative minimal one side
            # after hapusan side other (OR: move valid one side not
            # fail; pembalikan total second side fail). Not
            # kesetaraan exactly git merge-file.
            _kanon_urut = _tanpa_hapusan(
                kanonis_baris, _baris_dihapus(dasar, kanvas_baris))
            _kanvas_urut = _tanpa_hapusan(
                kanvas_baris, _baris_dihapus(dasar, kanonis_baris))
            if not _subsequence(_kanon_urut, gabung_baris) and \
                    not _subsequence(_kanvas_urut, gabung_baris):
                masalah.append(f"REGRESI {p}: sequence line conflict not "
                               "mempertahankan sequence canonical/canvas")
    # (c1c, P23) Line foreign in file CONFLICT: merged must not
    # load copy line exceed combined aditif second side
    # max(canon+canvas-base, canon, canvas). Without this line evil
    # that not belonging anyone pass because (c2) only check
    # keanggotaan file in V.
    for p in pre["KONFLIK"]:
        if (p not in kanon_inv or p not in kanvas_inv) and \
                merged.get(p) in (kanon_inv.get(p), kanvas_inv.get(p)):
            continue
        if any((Path(d) / p).is_symlink()
               for d in (base_dir, canon_dir, canvas_dir, merged_dir)):
            if merged.get(p) not in (kanon_inv.get(p),
                                     kanvas_inv.get(p)):
                masalah.append(f"REGRESI {p}: conflict symlink — merged "
                               "not equal to canonical/canvas")
            continue
        _mentah_c1c = {}
        for _nama, _dir in (("kanonis", canon_dir),
                            ("kanvas", canvas_dir),
                            ("gabung", merged_dir)):
            _mentah_c1c[_nama] = _baca_reguler(
                Path(_dir) / p, MAX_BERKAS_BYTES,
                f"file conflict {p}", boleh_hilang=True)
        if any(v is not None and _biner_bytes(v)
               for v in _mentah_c1c.values()):
            if _mentah_c1c["gabung"] not in (_mentah_c1c["kanonis"],
                                             _mentah_c1c["kanvas"]):
                masalah.append(f"REGRESI {p}: conflict binary — merged "
                               "not exactly the same with one side")
            continue
        hitung = {n: collections.Counter(_baris(Path(d) / p))
                  for n, d in (("dasar", base_dir),
                               ("kanonis", canon_dir),
                               ("kanvas", canvas_dir),
                               ("gabung", merged_dir))}
        asing = collections.Counter()
        for baris, n in hitung["gabung"].items():
            batas = max(hitung["kanonis"][baris]
                        + hitung["kanvas"][baris]
                        - hitung["dasar"][baris],
                        hitung["kanonis"][baris],
                        hitung["kanvas"][baris])
            if n > batas:
                asing[baris] = n - batas
        if asing:
            contoh = [_pendek(x)
                      for x in sorted(asing.elements())[:3]]
            masalah.append(f"REGRESI {p}: {sum(asing.values())} line "
                           f"foreign in merge (not canonical/canvas), "
                           f"e.g.. {contoh!r}")
    # (c1-canvas, M-9 fix4) V-only (canvas its change, canonical not):
    # merged must exactly the same with canvas — not only "exists in V".
    # Without this, file new canvas that its content replaced garbage pass
    # because post only check keanggotaan. (In here `base` is
    # list K from pre — name warisan; V-only mean p in V and
    # p not in K. File CONFLICT skipped: already checked multiset
    # above. File that deleted canvas: canvas_inv.get(p) None,
    # become merged that mempertahankannya caught in here.)
    k_set = set(pre["K"])
    for p in pre["V"]:
        if p in k_set:
            continue
        if merged.get(p) != kanvas_inv.get(p):
            masalah.append(f"REGRESI {p}: file canvas-only not same "
                           "with canvas in result merge")
    # (c2) No change that not claimed.
    for p, sha in sorted(merged.items()):
        if sha == kanon_inv.get(p):
            continue
        if p in kanvas:
            continue
        masalah.append(f"TIDAK-DIKLAIM {p}: merged != canonical, but file "
                       "this not changed canvas (not in V)")
    for p in sorted(set(kanon_inv) - set(merged)):
        if p in kanvas:
            continue
        masalah.append(f"TIDAK-DIKLAIM {p}: file canonical missing in merge "
                       "without changed canvas")
    # (c3) Invariant. Subprocess invariant proceed IN merged and can
    # change tree after inventory is taken (P22/G6, P27):
    # snapshot fourth tree (metadata+abaian follow, hash content
    # including __pycache__/*.pyc/target/.git) before, and
    # inventory repeat + scan terlindungi + digest its after;
    # mutation that observed = problem (including invariant that
    # write __pycache__/evil.pyc). Konsekuensi: invariant Python
    # that mengimpor module tree without PYTHONDONTWRITEBYTECODE
    # will thwart post — fail-closed, not pass senyap.
    # Child setsid/write tertunda limit honest.
    try:
        sebelum = {nama: _inventaris(d, sertakan_metadata=True,
                                   sertakan_abaian=True)
                   for nama, d in (("base", base_dir),
                                   ("kanonis", canon_dir),
                                   ("kanvas", canvas_dir),
                                   ("merged", merged_dir))}
    except ValueError as exc:
        masalah.append(f"MUTASI snapshot before fail: {exc}")
        sebelum = None
    try:
        _inv_data_awal = _baca_reguler(invariants_path,
                                       BATAS_BERKAS, "invariants.yaml",
                                       boleh_hilang=True)
    except ValueError:
        _inv_data_awal = None
    _inv_digest_awal = (hashlib.sha256(_inv_data_awal).hexdigest()
                        if _inv_data_awal is not None else None)
    # K1-2 union invariant: path default only run
    # invariants canonical, become invariant New that added
    # canvas/merged never verified before become
    # canonical next. Run also merged/invariants.yaml
    # if exists and its content different from file invariant main —
    # canonical remain checked (pelemahan by canvas caught),
    # additional merged follow checked. Content identical = already terwakili
    # run main (including --invariants menunjuk merged itself).
    # K1c-1: union merged Only file/regex — cmd merged new/different
    # from file main fail without execution (shell canvas not yet
    # trusted must not way in machine koordinator before
    # merge is approved), cmd identical terwakili run main.
    _inv_merged_path = Path(merged_dir) / "invariants.yaml"
    _inv_merged_rusak_awal = False
    try:
        _inv_merged_data_awal = (
            _baca_reguler(_inv_merged_path, BATAS_BERKAS,
                          "invariants.yaml merged", boleh_hilang=True)
            if "invariants.yaml" in merged else None)
    except ValueError:
        _inv_merged_data_awal = None
        _inv_merged_rusak_awal = True
    if _inv_merged_rusak_awal or (
            "invariants.yaml" in merged
            and _inv_merged_data_awal is None):
        # Exists in inventory but not readable/missing when read:
        # do not silent-silent skip union (fail-closed).
        masalah.append("INVARIANT-FAIL invariants.yaml merged exists "
                       "in inventory but not readable regular")
    _inv_merged_digest_awal = (
        hashlib.sha256(_inv_merged_data_awal).hexdigest()
        if _inv_merged_data_awal is not None else None)
    # Entry main is loaded once: run main and comparison union
    # using list that same (without read repeat in middle way).
    _entri_utama = _muat_invariants(invariants_path)
    inv = _jalankan_entri_invariants(_entri_utama, merged_dir,
                                     invariants_path)
    for h in inv["hasil"]:
        if not h["lolos"]:
            masalah.append(f"INVARIAN-GAGAL {h['detail']}")
    inv_merged = None
    if _inv_merged_data_awal is not None and \
            _inv_merged_data_awal != _inv_data_awal:
        try:
            inv_merged = _cmd_invariants_union_merged(
                merged_dir, str(_inv_merged_path), _entri_utama,
                inv["hasil"])
        except ValueError as exc:
            masalah.append("INVARIANT-FAIL invariants.yaml merged "
                           f"not valid: {exc}")
        else:
            for h in inv_merged["hasil"]:
                if not h["lolos"]:
                    masalah.append(
                        f"INVARIAN-GAGAL merged {h['detail']}")
    for nama, d in (("base", base_dir), ("kanonis", canon_dir),
                    ("kanvas", canvas_dir), ("merged", merged_dir)):
        if sebelum is None:
            break
        try:
            sesudah = _inventaris(d, sertakan_metadata=True,
                                  sertakan_abaian=True)
        except ValueError as exc:
            masalah.append(f"MUTASI {nama}: inventory repeat fail: {exc}")
            continue
        if sesudah != sebelum[nama]:
            berubah = sorted(
                p for p in set(sesudah) | set(sebelum[nama])
                if sesudah.get(p) != sebelum[nama].get(p))
            masalah.append(f"MUTASI {nama}: tree change during "
                           f"invariant proceed: {berubah[:5]}")
    # P29 path terlindungi/marker; P27 inventory repeat after
    # invariant must same (content+mode) with early verification.
    terlindungi, terabaikan = _scan_terlindungi(merged_dir, merged)
    masalah.extend(terlindungi)
    merged_ulang = _inventaris(merged_dir)
    if merged_ulang != merged:
        berubah = sorted(set(merged) ^ set(merged_ulang)) + sorted(
            p for p in set(merged) & set(merged_ulang)
            if merged[p] != merged_ulang[p])
        masalah.append("REGRESSION inventory merged change during "
                       f"verification: {berubah[:5]}")
        merged = merged_ulang
    try:
        _inv_data = _baca_reguler(invariants_path, BATAS_BERKAS,
                                  "invariants.yaml", boleh_hilang=True)
    except ValueError:
        _inv_data = None
    inv_digest = (hashlib.sha256(_inv_data).hexdigest()
                  if _inv_data is not None else None)
    if inv_digest != _inv_digest_awal:
        masalah.append("REGRESSION file invariants change during verification")
    try:
        _inv_merged_data = (
            _baca_reguler(_inv_merged_path, BATAS_BERKAS,
                          "invariants.yaml merged", boleh_hilang=True)
            if "invariants.yaml" in merged else None)
    except ValueError:
        _inv_merged_data = None
    inv_merged_digest = (
        hashlib.sha256(_inv_merged_data).hexdigest()
        if _inv_merged_data is not None else None)
    if inv_merged_digest != _inv_merged_digest_awal:
        masalah.append("REGRESSION invariants.yaml merged change "
                       "during verification")
    if _inventaris(canon_dir) != kanon_inv or \
            _inventaris(canvas_dir) != kanvas_inv or \
            _inventaris(base_dir) != _base_inv_awal or any(
                _digest_pohon(d, _inventaris(d)) != _digest_awal[n]
                for n, d in (("base", base_dir), ("kanonis", canon_dir),
                             ("kanvas", canvas_dir),
                             ("merged", merged_dir))):
        masalah.append("REGRESSION tree base/canonical/canvas/merged change "
                       "(content/mode) during verification")
    return {"skema": "merge-gate-post/2", "pre": pre,
            "masalah": masalah, "invarian": inv,
            "invarian_merged": inv_merged,
            "ok": not masalah,
            "inventaris_merged": merged,
            "digest_merged": _digest_pohon(merged_dir, merged),
            "digest_kanonis": _digest_inventaris(kanon_inv),
            "digest_kanvas": _digest_inventaris(kanvas_inv),
            "digest_invariants": inv_digest,
            "digest_invariants_merged": inv_merged_digest,
            "terabaikan_merged": terabaikan,
            "sidik_terabaikan_merged": _sidik_terabaikan(merged_dir)}


def self_test():
    import tempfile
    checks = []

    def check(nama, cond, detail=None):
        # EGM-B2-3 fix4-b3: raise explicit, not assert —
        # assert discarded python -O and self-test green without
        # test (green false). All vector through check().
        if not cond:
            raise AssertionError(nama if detail is None
                                 else f"{nama} :: {detail!r}")
        checks.append(nama)

    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        base, kanon, kanvas, gabung = (root / n for n in
                                      ("base", "kanon", "kanvas", "gabung"))
        for x in (base, kanon, kanvas, gabung):
            x.mkdir()
        # Base: a.txt (2 line), b.txt, skill.md.
        (base / "a.txt").write_text("line 1\nline 2\n", encoding="utf-8")
        (base / "b.txt").write_text("b base\n", encoding="utf-8")
        (base / "skill.md").write_text("rule old\n", encoding="utf-8")
        # Canonical: a.txt + line canonical; skill.md changed (penghapusan
        # that already pass EGM); b.txt remain.
        (kanon / "a.txt").write_text("line 1\nline 2\nline canonical\n",
                                     encoding="utf-8")
        (kanon / "b.txt").write_text("b base\n", encoding="utf-8")
        (kanon / "skill.md").write_text("rule new\n", encoding="utf-8")
        # Canvas: a.txt + line canvas (CONFLICT with canonical);
        # c.txt new; skill.md NOT touched canvas... precisely canvas
        # built from base old so that skill.md-nya still "rule
        # old" — this pattern regression klasik: copy canvas overwrite canonical.
        (kanvas / "a.txt").write_text("line 1\nline 2\nline canvas\n",
                                      encoding="utf-8")
        (kanvas / "b.txt").write_text("b base\n", encoding="utf-8")
        (kanvas / "skill.md").write_text("rule old\n", encoding="utf-8")
        (kanvas / "c.txt").write_text("new from canvas\n", encoding="utf-8")
        pre = cmd_pre(str(base), str(kanon), str(kanvas))
        check("pre: CONFLICT only a.txt",
              pre["KONFLIK"] == ["a.txt"])
        check("pre: a.txt must merge-3-direction",
              pre["keputusan"]["a.txt"] == "merge-3-arah")
        check("pre: skill.md do not-sentuh (K-only: canvas equal to "
              "base, canonical change — pattern regression klasik)",
              pre["keputusan"]["skill.md"] == "jangan-sentuh")
        check("pre: c.txt may copied (file new)",
              pre["keputusan"]["c.txt"] == "copy (file new)")
        check("pre: b.txt not in K or V",
              "b.txt" not in pre["keputusan"])
        # Post on merge Correct: a.txt combined 3-direction, skill.md canonical,
        # c.txt copied, b.txt remain.
        (gabung / "a.txt").write_text(
            "line 1\nline 2\nline canonical\nline canvas\n", encoding="utf-8")
        (gabung / "b.txt").write_text("b base\n", encoding="utf-8")
        (gabung / "skill.md").write_text("rule new\n", encoding="utf-8")
        (gabung / "c.txt").write_text("new from canvas\n", encoding="utf-8")
        inv_yaml = root / "inv.yaml"
        inv_yaml.write_text(
            "- id: line_canonical\n  file: a.txt\n  regex: 'line canonical'\n  min: 1\n"
            "- id: skill_new\n  file: skill.md\n  regex: 'rule new'\n  min: 1\n",
            encoding="utf-8")
        post = cmd_post(str(base), str(kanon), str(kanvas),
                        str(gabung), str(inv_yaml))
        check("post merge correct -> ok", post["ok"] is True)
        # M-9 fix4: post MUST check side canvas (repro Opus).
        # (a) merged a.txt = base + line canonical only (fix
        # canvas missing) -> fail, REGRESSION side canvas.
        (gabung / "a.txt").write_text("line 1\nline 2\nline canonical\n",
                                      encoding="utf-8")
        post_m9a = cmd_post(str(base), str(kanon), str(kanvas),
                            str(gabung), str(inv_yaml))
        check("M-9 fix canvas missing from CONFLICT -> fail",
              post_m9a["ok"] is False
              and any("REGRESSION a.txt" in m and "canvas missing" in m
                      for m in post_m9a["masalah"]))
        (gabung / "a.txt").write_text(
            "line 1\nline 2\nline canonical\nline canvas\n", encoding="utf-8")
        # (b) file V-only c.txt its content garbage -> fail (first only
        # checked keanggotaan in V, not its content).
        (gabung / "c.txt").write_text("GARBAGE not content canvas\n",
                                      encoding="utf-8")
        post_m9b = cmd_post(str(base), str(kanon), str(kanvas),
                            str(gabung), str(inv_yaml))
        check("M-9 file V-only content garbage -> fail",
              post_m9b["ok"] is False
              and any("REGRESSION c.txt" in m and "kanvas-saja" in m
                      for m in post_m9b["masalah"]))
        (gabung / "c.txt").write_text("new from canvas\n", encoding="utf-8")
        # Post on merge Wrong (copy canvas intact): skill.md back
        # "rule old" + line canonical missing from a.txt -> REGRESSION.
        (gabung / "a.txt").write_text("line 1\nline 2\nline canvas\n",
                                      encoding="utf-8")
        (gabung / "skill.md").write_text("rule old\n", encoding="utf-8")
        inv_ok = root / "inv-ok.yaml"
        inv_ok.write_text("- id: always_pass\n  cmd: \"echo ok\"\n"
                          "  expect: \"ok\"\n", encoding="utf-8")
        post2 = cmd_post(str(base), str(kanon), str(kanvas),
                         str(gabung), str(inv_ok))
        check("post copy-intact -> fail", post2["ok"] is False)
        check("post copy-intact -> REGRESSION is called",
              any(m.startswith("REGRESI") for m in post2["masalah"]))
        # Change not claimed: file new in merged that not from
        # canvas.
        (gabung / "a.txt").write_text(
            "line 1\nline 2\nline canonical\nline canvas\n", encoding="utf-8")
        (gabung / "skill.md").write_text("rule new\n", encoding="utf-8")
        (gabung / "z.txt").write_text("not claimed\n", encoding="utf-8")
        post3 = cmd_post(str(base), str(kanon), str(kanvas),
                         str(gabung), str(inv_ok))
        check("post change not claimed -> fail",
              post3["ok"] is False
              and any(m.startswith("TIDAK-DIKLAIM") for m in post3["masalah"]))
        (gabung / "z.txt").unlink()
        # Invariant fail: file not load pattern.
        inv_gagal = root / "inv-gagal.yaml"
        inv_gagal.write_text(
            "- id: must_exists\n  file: a.txt\n  regex: 'never exists'\n  min: 1\n",
            encoding="utf-8")
        post4 = cmd_post(str(base), str(kanon), str(kanvas),
                         str(gabung), str(inv_gagal))
        check("post invariant fail -> fail",
              post4["ok"] is False
              and any("INVARIAN-GAGAL" in m for m in post4["masalah"]))
        # cmd_invariants: variant expect / expect_prefix / regex+expect.
        inv_cmd = root / "inv-cmd.yaml"
        inv_cmd.write_text(
            "- id: e1\n  cmd: \"echo 42\"\n  expect: \"42\"\n"
            "- id: e2\n  cmd: \"echo 4aecbbaf161d\"\n  expect_prefix: \"4aecbbaf\"\n"
            "- id: e3\n  cmd: \"echo 'run_judge: 134 inspection'\"\n"
            "  regex: 'run_judge: (\\d+)'\n  expect: \"134\"\n",
            encoding="utf-8")
        inv_hasil = cmd_invariants(str(gabung), str(inv_cmd))
        check("invariants cmd/regex/prefix pass", inv_hasil["ok"] is True)
        # Without CANVAS_BASE, merge rejected.
        try:
            _baca_base(str(kanvas), None)
            check("without CANVAS_BASE must rejected", False)
        except ValueError as exc:
            check("without CANVAS_BASE -> ValueError",
                  "CANVAS_BASE" in str(exc))
        # canvas_base.json read if exists.
        (kanvas / "canvas_base.json").write_text(
            json.dumps({"base_sha": "abc", "base_dir": str(base)}),
            encoding="utf-8")
        _bd, _bs = _baca_base(str(kanvas), None)
        check("canvas_base.json read", _bd == str(base) and _bs == "abc")
        # M-10 fix4: canvas_base.json + merge-gate-post.json is
        # metadata rumah — must not enter inventory/decision pre
        # (first canvas_base.json is recommended "copy (file new)").
        (kanvas / "merge-gate-post.json").write_text(
            json.dumps({"ok": True}), encoding="utf-8")
        _pre_m10 = cmd_pre(str(base), str(kanon), str(kanvas))
        check("M-10 canvas_base.json not in V / decision",
              "canvas_base.json" not in _pre_m10["V"]
              and "canvas_base.json" not in _pre_m10["keputusan"])
        check("M-10 merge-gate-post.json not in V / decision",
              "merge-gate-post.json" not in _pre_m10["V"]
              and "merge-gate-post.json" not in _pre_m10["keputusan"])
        # EGM-B-2 fix4-b2:
        # name metadata in SUBDIREKTORI is content — must enter
        # V/decision, and missing from merged must fail post.
        # EGM-B-5 fix4-b2: conflict binary — merged byte foreign fail,
        # merged = one side exactly pass.
        base3, kanon3, kanvas3, gabung3 = (root / n for n in
                                          ("base3", "kanon3", "kanvas3",
                                           "gabung3"))
        for x in (base3, kanon3, kanvas3, gabung3):
            x.mkdir()
            (x / "a.txt").write_text("isi\n", encoding="utf-8")
        (kanvas3 / "references").mkdir()
        (kanvas3 / "references" / "canvas_base.json").write_text(
            '{"penting":true}', encoding="utf-8")
        (kanvas3 / "x").mkdir()
        (kanvas3 / "x" / "merge-gate-post.json").write_text(
            '{"penting":true}', encoding="utf-8")
        _pre_b2 = cmd_pre(str(base3), str(kanon3), str(kanvas3))
        check('EGM-B-2: metadata subdirektori must enter V', "references/canvas_base.json" in _pre_b2["V"] \
            and "x/merge-gate-post.json" in _pre_b2["V"])
        _post_b2 = cmd_post(str(base3), str(kanon3), str(kanvas3),
                            str(gabung3), str(inv_ok))
        check('EGM-B-2: file canvas subdirektori missing must fail post', _post_b2["ok"] is False)
        (gabung3 / "references").mkdir()
        (gabung3 / "references" / "canvas_base.json").write_text(
            '{"penting":true}', encoding="utf-8")
        (gabung3 / "x").mkdir()
        (gabung3 / "x" / "merge-gate-post.json").write_text(
            '{"penting":true}', encoding="utf-8")
        check('EGM-B-2: merge complete subdirektori must ok', cmd_post(str(base3), str(kanon3), str(kanvas3),
                        str(gabung3), str(inv_ok))["ok"] is True)
        (base3 / "bin.dat").write_bytes(b"\xff\n")
        (kanon3 / "bin.dat").write_bytes(b"\xfe\n")
        (kanvas3 / "bin.dat").write_bytes(b"\xfd\n")
        (gabung3 / "bin.dat").write_bytes(b"\xfc\n")
        _post_b5 = cmd_post(str(base3), str(kanon3), str(kanvas3),
                            str(gabung3), str(inv_ok))
        check('EGM-B-5: merged binary foreign must REGRESSION', _post_b5["ok"] is False and any(
            "conflict binary" in m for m in _post_b5["masalah"]))
        (gabung3 / "bin.dat").write_bytes(b"\xfd\n")
        check('EGM-B-5: merged = side canvas exactly must ok', cmd_post(str(base3), str(kanon3), str(kanvas3),
                        str(gabung3), str(inv_ok))["ok"] is True)
        # M-4 fix1: two vector EGM, in fixture separate (so that not
        # change CONFLICT/vector pre that already exists).
        base2, kanon2, kanvas2, gabung2 = (root / n for n in
                                          ("base2", "kanon2", "kanvas2",
                                           "gabung2"))
        for x in (base2, kanon2, kanvas2, gabung2):
            x.mkdir()
        # (a) Penghapusan canonical: base f.txt = A,B,C; canonical delete B
        # (A,C); canvas add D (A,B,C,D) -> CONFLICT. Merge wrong
        # (A,B,C,D) return B -> REGRESSION; merge correct (A,C,D)
        # -> ok.
        (base2 / "f.txt").write_text("A\nB\nC\n", encoding="utf-8")
        (kanon2 / "f.txt").write_text("A\nC\n", encoding="utf-8")
        (kanvas2 / "f.txt").write_text("A\nB\nC\nD\n", encoding="utf-8")
        # (b) Duplikasi canonical: base g.txt = a,x; canonical gandakan x
        # (a,x,x); canvas add 'canvas' (a,x,canvas) -> CONFLICT.
        # Merge wrong (a,x,canvas) lose one copy x ->
        # REGRESSION (multiset); merge correct (a,x,x,canvas) -> ok.
        (base2 / "g.txt").write_text("a\nx\n", encoding="utf-8")
        (kanon2 / "g.txt").write_text("a\nx\nx\n", encoding="utf-8")
        (kanvas2 / "g.txt").write_text("a\nx\nkanvas\n", encoding="utf-8")
        (gabung2 / "f.txt").write_text("A\nB\nC\nD\n", encoding="utf-8")
        (gabung2 / "g.txt").write_text("a\nx\nkanvas\n", encoding="utf-8")
        post_m4 = cmd_post(str(base2), str(kanon2), str(kanvas2),
                           str(gabung2), str(inv_ok))
        check("M-4 penghapusan canonical back -> fail",
              post_m4["ok"] is False
              and any("penghapusan canonical" in m
                      for m in post_m4["masalah"]))
        check("M-4 duplikasi canonical missing one copy -> fail",
              any("REGRESSION g.txt" in m for m in post_m4["masalah"]))
        # Merge correct for its second -> ok.
        (gabung2 / "f.txt").write_text("A\nC\nD\n", encoding="utf-8")
        (gabung2 / "g.txt").write_text("a\nx\nx\nkanvas\n", encoding="utf-8")
        post_m4b = cmd_post(str(base2), str(kanon2), str(kanvas2),
                            str(gabung2), str(inv_ok))
        check("M-4 merge correct (delete B + double x retained) -> ok",
              post_m4b["ok"] is True)
        # (c) Exception: canvas adding itself copy line that
        # canonical delete -> appearance back sebanyak additional that valid.
        # Base h.txt = P,Q,Q; canonical delete one Q (P,Q); canvas add
        # one Q (P,Q,Q,Q) -> CONFLICT; merged (P,Q,Q) = canonical 1x +
        # additional canvas 1x -> ok; merged (P,Q,Q,Q) -> REGRESSION.
        (base2 / "h.txt").write_text("P\nQ\nQ\n", encoding="utf-8")
        (kanon2 / "h.txt").write_text("P\nQ\n", encoding="utf-8")
        (kanvas2 / "h.txt").write_text("P\nQ\nQ\nQ\n", encoding="utf-8")
        (gabung2 / "h.txt").write_text("P\nQ\nQ\n", encoding="utf-8")
        post_m4c = cmd_post(str(base2), str(kanon2), str(kanvas2),
                            str(gabung2), str(inv_ok))
        check("M-4 canvas adding itself copy that canonical delete -> ok",
              post_m4c["ok"] is True)
        (gabung2 / "h.txt").write_text("P\nQ\nQ\nQ\n", encoding="utf-8")
        post_m4d = cmd_post(str(base2), str(kanon2), str(kanvas2),
                            str(gabung2), str(inv_ok))
        check("M-4 penghapusan canonical back exceed additional canvas "
              "-> fail",
              post_m4d["ok"] is False
              and any("penghapusan canonical" in m
                      for m in post_m4d["masalah"]))
        # M-9 fix4 (c): penghapusan CANVAS must not appear back.
        # Base i.txt = P,Q,R; canonical add S (P,Q,R,S); canvas delete
        # Q (P,R) -> CONFLICT. Merge correct (P,R,S) -> ok; merge wrong
        # (P,Q,R,S) return Q -> REGRESSION (reflection c1b-canonical).
        # h.txt dikembalikan to content correct first (post_m4d deliberately
        # its leaving wrong).
        (base2 / "i.txt").write_text("P\nQ\nR\n", encoding="utf-8")
        (kanon2 / "i.txt").write_text("P\nQ\nR\nS\n", encoding="utf-8")
        (kanvas2 / "i.txt").write_text("P\nR\n", encoding="utf-8")
        (gabung2 / "h.txt").write_text("P\nQ\nQ\n", encoding="utf-8")
        (gabung2 / "i.txt").write_text("P\nQ\nR\nS\n", encoding="utf-8")
        post_m9c = cmd_post(str(base2), str(kanon2), str(kanvas2),
                            str(gabung2), str(inv_ok))
        check("M-9 penghapusan canvas back -> fail",
              post_m9c["ok"] is False
              and any("penghapusan canvas" in m
                      for m in post_m9c["masalah"]))
        (gabung2 / "i.txt").write_text("P\nR\nS\n", encoding="utf-8")
        post_m9d = cmd_post(str(base2), str(kanon2), str(kanvas2),
                            str(gabung2), str(inv_ok))
        check("M-9 penghapusan canvas dihormati + second side exists -> ok",
              post_m9d["ok"] is True)
        # JSON strict canvas_base.json: duplicate (including escape
        # equivalent), constant non-standar, type penentu wrong, and
        # top-level not object its all ValueError clean — first
        # duplicate base_dir last-wins flip post become ok.
        for _teks in (
                '{"base_dir": "base_true", "base_dir": "canon"}',
                '{"base_dir": "base_true", "base\\u005fdir": "canon"}',
                '{"base_dir": "base_true", "base_sha": "a", '
                '"base_sha": "b"}',
                '{"base_dir": NaN}', '{"base_dir": Infinity}',
                '{"base_dir": "x", "base_sha": NaN}',
                '{"base_dir": "x", "asing": -Infinity}',
                '{"base_dir": "x", "asing": 1e999}',
                '{"base_dir": true}', '{"base_dir": 1}',
                '{"base_dir": ["x"]}', '{"base_dir": null}',
                '{"base_dir": ""}', '{"base_sha": "abc"}',
                '{"base_dir": "x", "base_sha": 123}',
                '[]', '"base_true"', '123', 'NaN', 'null', 'true',
                '{not json'):
            (kanvas / "canvas_base.json").write_text(_teks,
                                                    encoding="utf-8")
            try:
                _baca_base(str(kanvas), None)
                check(f"canvas_base broken must rejected: {_teks}", False)
            except ValueError:
                check(f"canvas_base broken -> ValueError: {_teks[:44]}",
                      True)
        (kanvas / "canvas_base.json").write_text(
            json.dumps({"base_sha": "abc", "base_dir": str(base)}),
            encoding="utf-8")
        check("canvas_base valid remain read after vector broken",
              _baca_base(str(kanvas), None) == (str(base), "abc"))
        # min strict: bool/float/string/zero/negative fail; int >= 1 valid.
        (root / "target-min").mkdir(exist_ok=True)
        (root / "target-min" / "a.txt").write_text("needle\n",
                                                   encoding="utf-8")
        for _min in (False, True, 0, -1, 0.9, 1.9, "1", None):
            _lolos, _det = _cek_invariant(
                {"id": "x", "file": "a.txt", "regex": "needle",
                 "min": _min}, str(root / "target-min"))
            check(f"min not valid {_min!r} (file exists) -> fail",
                  _lolos is False)
        check("min 1 valid -> pass", _cek_invariant(
            {"id": "x", "file": "a.txt", "regex": "needle", "min": 1},
            str(root / "target-min"))[0] is True)
        check("min absent (default 1) -> pass", _cek_invariant(
            {"id": "x", "file": "a.txt", "regex": "needle"},
            str(root / "target-min"))[0] is True)
        check("min 2 needle 1x -> fail", _cek_invariant(
            {"id": "x", "file": "a.txt", "regex": "needle", "min": 2},
            str(root / "target-min"))[0] is False)
        # expect/cmd/regex/file type strict, without koersi str().
        for _entri in ({"id": "x", "cmd": "echo True", "expect": True},
                       {"id": "x", "cmd": "echo 42", "expect": 42},
                       {"id": "x", "cmd": "echo ok",
                        "expect_prefix": 1},
                       {"id": "x", "cmd": 123, "expect": "ok"},
                       {"id": "x", "file": 123, "regex": "needle"},
                       {"id": "x", "file": "a.txt", "regex": 123},
                       {"id": "x", "file": "a.txt", "regex": "("},
                       {"id": "x", "cmd": "echo ok", "regex": "(",
                        "expect": "ok"},
                       {"id": "x", "file": "a.txt", "regex": "needle",
                        "cmd": "echo ok"},
                       {"id": "x", "cmd": "echo ok", "expect": "ok",
                        "expect_prefix": "o"},
                       {"id": "x", "cmd": "echo ok", "expect": "ok",
                        "min": 1},
                       "bukan-pemetaan", 123, None):
            check(f"entry invariant broken {_entri!r} -> fail clean",
                  _cek_invariant(_entri, str(root / "target-min"))[0]
                  is False)
        check("expect string valid remain pass", _cek_invariant(
            {"id": "x", "cmd": "echo 42", "expect": "42"},
            str(root / "target-min"))[0] is True)
        # invariants.yaml duplicate key / entry not mapping ->
        # ValueError clean through _load_invariants.
        for _teks in ("- id: x\n  file: a.txt\n  regex: 'needle'\n"
                      "  min: 2\n  min: 1\n",
                      "- not-mapping\n",
                      '[{"id": "x"}]\n'):
            _inv_rusak = root / "inv-rusak.yaml"
            _inv_rusak.write_text(_teks, encoding="utf-8")
            try:
                cmd_invariants(str(root / "target-min"), str(_inv_rusak))
                check(f"invariants broken must rejected: {_teks[:30]}",
                      False)
            except ValueError:
                check(f"invariants broken -> ValueError: {_teks[:30]!r}",
                      True)
        # ---- Kereta 4 blocker 3/4: cap output, regex bounded,
        # I/O safe_io, tail parser uniform, echo short. ----
        import os as _os2
        import time as _time
        _k4 = root / "k4"; _k4.mkdir()
        (_k4 / "a.txt").write_text("needle\n", encoding="utf-8")
        _korban = root / "korban.txt"
        _korban.write_text("KORBAN\n", encoding="utf-8")
        # (1a) command invariant `yes`: cap streaming, fail fast.
        _t0 = _time.monotonic()
        _lolos, _det = _cek_invariant(
            {"id": "yes", "cmd": "yes needle", "expect": "needle"},
            str(_k4))
        check("invariant yes -> fail cap fast",
              _lolos is False and "cap" in _det
              and _time.monotonic() - _t0 < 20)
        # (1b) timeout membunuh group (including child latar).
        _t0 = _time.monotonic()
        try:
            _jalankan_bercap("sleep 30 & wait", str(_k4), timeout=0.5)
            check("timeout invariant must fail", False)
        except ValueError as _exc:
            check("timeout command -> group dibunuh fast",
                  "timeout" in str(_exc)
                  and _time.monotonic() - _t0 < 10)
        # (1c) regex katastrofik file + cmd: worker ber-timeout.
        (_k4 / "redos.txt").write_text("a" * 40 + "!\n",
                                       encoding="utf-8")
        _regex_timeout_lama = globals()["REGEX_TIMEOUT"]
        globals()["REGEX_TIMEOUT"] = 0.5
        try:
            _t0 = _time.monotonic()
            _lolos, _det = _cek_invariant(
                {"id": "redos-file", "file": "redos.txt",
                 "regex": r"(a+)+$", "min": 1}, str(_k4))
            check("invariant file ReDoS -> fail timeout fast",
                  _lolos is False and "limit time" in _det
                  and _time.monotonic() - _t0 < 10)
            _lolos, _det = _cek_invariant(
                {"id": "redos-cmd",
                 "cmd": "echo " + "a" * 40 + "!",
                 "regex": r"(a+)+$", "expect": "a"}, str(_k4))
            check("invariant cmd ReDoS -> fail timeout",
                  _lolos is False and "limit time" in _det)
        finally:
            globals()["REGEX_TIMEOUT"] = _regex_timeout_lama
        check("regex count valid through worker",
              _regex_berbatas("needle", "needle needle",
                              mode="hitung",
                              minimum=1000)["jumlah"] == 2)
        for _pola in ("a" * (MAX_REGEX_LEN + 1), "("):
            _lolos, _det = _cek_invariant(
                {"id": "x", "file": "a.txt", "regex": _pola,
                 "min": 1}, str(_k4))
            check(f"regex long/not valid fail: {_pola[:12]!r}",
                  _lolos is False)
        # Cluster I round 3 (EGM m1): OverflowError repetition giant
        # + RecursionError nesting in (500 parenthesis = 1001 character,
        # still in cap 1024) -> ValueError named in validation
        # process main, error named in worker raw (is tested
        # directly; mode count + search), and invariant FAIL named
        # (rc 1) — not traceback.
        for _pola, _nama, _mode in (
                (r"(a{4294967295})", "OverflowError", "hitung"),
                ("(" * 500 + "a" + ")" * 500, "RecursionError",
                 "cari")):
            try:
                _regex_berbatas(_pola, "aaa")
                check(f"regex {_nama} must rejected", False)
            except ValueError as _exc:
                check(f"regex {_nama} -> ValueError named",
                      "regex not valid" in str(_exc)
                      and _nama in str(_exc), str(_exc))
            _w = subprocess.run(
                [sys.executable, "-c", _REGEX_WORKER],
                input=json.dumps({"pola": _pola, "teks": "aaa",
                                  "mode": _mode,
                                  "min": 1}).encode("utf-8"),
                capture_output=True, timeout=10)
            _wj = json.loads(_w.stdout.decode("utf-8"))
            check(f"worker regex {_nama} ({_mode}) -> error clean",
                  _w.returncode == 0
                  and _nama in _wj.get("galat", "")
                  and b"Traceback" not in _w.stderr,
                  (_w.returncode, _wj, _w.stderr[:200]))
            _lolos, _det = _cek_invariant(
                {"id": "x", "file": "a.txt", "regex": _pola,
                 "min": 1}, str(_k4))
            check(f"invariant regex {_nama} -> fail named",
                  _lolos is False and "regex not valid" in _det
                  and _nama in _det, _det)
        check("regex valid after vector Overflow/Recursion",
              _regex_berbatas(r"(a+)", "aaa")["grup"] == ["aaa"])
        # (2a) tree contains FIFO/symlink/hardlink/symlink-dir:
        # inventory/pre reject explicit (not missing silent).
        _pohon = root / "pohon-k4"; _pohon.mkdir()
        (_pohon / "a.txt").write_text("isi\n", encoding="utf-8")
        if hasattr(_os2, "mkfifo"):
            _os2.mkfifo(_pohon / "fifo")
            try:
                _inventaris(str(_pohon))
                check("tree FIFO must rejected", False)
            except ValueError:
                check("tree FIFO -> ValueError", True)
            (_pohon / "fifo").unlink()
        (_pohon / "tautan.txt").symlink_to(_korban)
        try:
            cmd_pre(str(_pohon), str(_pohon), str(_pohon))
            check("tree symlink must rejected", False)
        except ValueError:
            check("tree symlink file -> ValueError", True)
        (_pohon / "tautan.txt").unlink()
        _os2.link(_korban, _pohon / "keras.txt")
        try:
            _inventaris(str(_pohon))
            check("tree hardlink must rejected", False)
        except ValueError:
            check("tree hardlink -> ValueError", True)
        (_pohon / "keras.txt").unlink()
        _os2.symlink(_k4, _pohon / "tautan-dir")
        try:
            _inventaris(str(_pohon))
            check("tree symlink-dir must rejected", False)
        except ValueError:
            check("tree symlink directory -> ValueError", True)
        (_pohon / "tautan-dir").unlink()
        check("tree clean remain terinventaris",
              set(_inventaris(str(_pohon))) == {"a.txt"})
        # (2b) canvas_base FIFO/symlink/hardlink: error explicit,
        # korban intact; not "without CANVAS_BASE".
        _kanvas_k4 = root / "kanvas-k4"; _kanvas_k4.mkdir()
        if hasattr(_os2, "mkfifo"):
            _os2.mkfifo(_kanvas_k4 / "canvas_base.json")
            try:
                _baca_base(str(_kanvas_k4), None)
                check("canvas_base FIFO must rejected", False)
            except ValueError as _exc:
                check("canvas_base FIFO -> error explicit",
                      "FIFO" in str(_exc)
                      or "not file regular" in str(_exc))
            (_kanvas_k4 / "canvas_base.json").unlink()
        (_kanvas_k4 / "canvas_base.json").symlink_to(_korban)
        try:
            _baca_base(str(_kanvas_k4), None)
            check("canvas_base symlink must rejected", False)
        except ValueError:
            check("canvas_base symlink -> ValueError", True)
        (_kanvas_k4 / "canvas_base.json").unlink()
        _os2.link(_korban, _kanvas_k4 / "canvas_base.json")
        try:
            _baca_base(str(_kanvas_k4), None)
            check("canvas_base hardlink must rejected", False)
        except ValueError:
            check("canvas_base hardlink -> ValueError", True)
        (_kanvas_k4 / "canvas_base.json").unlink()
        # (2c) file invariant FIFO/symlink/hardlink/traversal: fail.
        if hasattr(_os2, "mkfifo"):
            _os2.mkfifo(_k4 / "fifo.txt")
            check("invariant file FIFO -> fail (not hang)",
                  _cek_invariant({"id": "x", "file": "fifo.txt",
                                  "regex": "needle", "min": 1},
                                 str(_k4))[0] is False)
        (_k4 / "tautan.txt").symlink_to(_korban)
        check("invariant file symlink -> fail",
              _cek_invariant({"id": "x", "file": "tautan.txt",
                              "regex": "KORBAN", "min": 1},
                             str(_k4))[0] is False)
        _os2.link(_korban, _k4 / "keras.txt")
        check("invariant file hardlink -> fail",
              _cek_invariant({"id": "x", "file": "keras.txt",
                              "regex": "KORBAN", "min": 1},
                             str(_k4))[0] is False)
        check("invariant file traversal exit -> fail",
              _cek_invariant({"id": "x", "file": "../korban.txt",
                              "regex": "KORBAN", "min": 1},
                             str(_k4))[0] is False)
        check("invariant file absolute -> fail",
              _cek_invariant({"id": "x", "file": str(_korban),
                              "regex": "KORBAN", "min": 1},
                             str(_k4))[0] is False)
        # (2d) invariants.yaml symlink + report-out symlink/FIFO:
        # rejected, korban intact.
        _inv_link = root / "inv-link.yaml"
        _inv_link.symlink_to(inv_ok)
        try:
            cmd_invariants(str(_k4), str(_inv_link))
            check("invariants symlink must rejected", False)
        except ValueError:
            check("invariants.yaml symlink -> ValueError", True)
        _report_link = root / "report-link.json"
        _report_link.symlink_to(_korban)
        try:
            _tulis_report(str(_report_link), {"ok": True})
            check("report symlink must rejected", False)
        except ValueError:
            check("report-out symlink -> ValueError", True)
        if hasattr(_os2, "mkfifo"):
            _report_fifo = root / "report-fifo.json"
            _os2.mkfifo(_report_fifo)
            try:
                _tulis_report(str(_report_fifo), {"ok": True})
                check("report FIFO must rejected", False)
            except ValueError:
                check("report-out FIFO -> ValueError", True)
        check("korban symlink/hardlink/report intact",
              _korban.read_text(encoding="utf-8") == "KORBAN\n")
        _report_sah = root / "report-sah.json"
        _tulis_report(str(_report_sah), {"ok": True})
        check("report-out regular remain written",
              json.loads(_report_sah.read_text(encoding="utf-8"))
              == {"ok": True})
        # (3) tail parser uniform safe_io in canvas_base: int>19
        # digit, nesting>100, BOM, surrogate, null byte rejected.
        for _teks in (
                '{"base_dir": "x", "foreign": ' + "9" * 20 + '}',
                '{"base_dir": "x", "foreign": '
                + "[" * 101 + "]" * 101 + '}',
                '\ufeff{"base_dir": "x"}',
                '{"base_dir": "x", "asing": "\\ud800"}',
                '{"base_dir": "x", "asing": "x\\u0000y"}'):
            (_kanvas_k4 / "canvas_base.json").write_text(
                _teks, encoding="utf-8")
            try:
                _baca_base(str(_kanvas_k4), None)
                check(f"tail parser must rejected: {_teks[:36]}",
                      False)
            except ValueError:
                check(f"tail parser uniform rejected: {_teks[:36]!r}",
                      True)
        # Echo id invariant giant truncated short like
        # detail (EGM security M2: id 200.000 character).
        _inv_id_besar = _k4 / "inv-id-besar.yaml"
        _inv_id_besar.write_text(
            "- id: " + "I" * 200000 + "\n"
            '  cmd: "echo ok"\n  expect: "ok"\n',
            encoding="utf-8")
        _hasil_id = cmd_invariants(str(_k4), str(_inv_id_besar))
        check("echo id invariant giant truncated short",
              _hasil_id["ok"] is True
              and len(_hasil_id["hasil"][0]["id"]) <= 67
              and len(json.dumps(_hasil_id)) < 1000,
              len(json.dumps(_hasil_id)))
        check("echo id invariant lazim intact",
              _id_echo("baris_kanonis") == "baris_kanonis"
              and _id_echo(7) == 7)
        # Echo key foreign giant in error limited short.
        _kunci_raksasa = "k" * 5000
        (_kanvas_k4 / "canvas_base.json").write_text(
            '{"' + _kunci_raksasa + '": 1, "' + _kunci_raksasa
            + '": 2}', encoding="utf-8")
        try:
            _baca_base(str(_kanvas_k4), None)
            check("key duplicate giant must rejected", False)
        except ValueError as _exc:
            check("echo key foreign giant truncated short",
                  len(str(_exc)) < 400)
        # P19-P29 combined (Opus merge+post above kereta 4).
        import os as _os3
        pg = root / "pg"; pg.mkdir()
        ds = {}
        for n in ("base", "kanon", "kanvas", "gabung"):
            ds[n] = pg / n; ds[n].mkdir()
        (ds["base"] / "a.txt").write_text("A\n")
        (ds["kanon"] / "a.txt").write_text("A\nK\n")
        (ds["kanvas"] / "a.txt").write_text("A\nV\n")
        (ds["gabung"] / "a.txt").write_text("A\nK\nV\nJAHAT\n")
        check("pg1 line foreign conflict -> fail",
              cmd_post(str(ds["base"]), str(ds["kanon"]),
                       str(ds["kanvas"]), str(ds["gabung"]),
                       str(inv_ok))["ok"] is False)
        (ds["gabung"] / "a.txt").write_text("A\nK\nV\n")
        _post_pg = cmd_post(str(ds["base"]), str(ds["kanon"]),
                            str(ds["kanvas"]), str(ds["gabung"]),
                            str(inv_ok))
        check("pg1b conflict correct -> ok", _post_pg["ok"] is True)
        check("P25 digest merged match inventory+mode",
              _post_pg["skema"] == "merge-gate-post/2"
              and _post_pg["digest_merged"] == _digest_pohon(
                  str(ds["gabung"]), _post_pg["inventaris_merged"]))
        _os3.symlink(ds["base"] / "a.txt", ds["gabung"] / "tautan.txt")
        try:
            _inventaris(ds["gabung"])
            check("pg2 symlink content must rejected", False)
        except ValueError:
            check("pg2 symlink content rejected (kereta4 > record P19)",
                  True)
        (ds["gabung"] / "tautan.txt").unlink()
        _os3.mkfifo(ds["gabung"] / "pipa")
        try:
            _inventaris(ds["gabung"])
            check("pg3 FIFO rejected", False)
        except ValueError:
            check("pg3 FIFO rejected", True)
        (ds["gabung"] / "pipa").unlink()
        (ds["gabung"] / "sub").mkdir()
        (ds["gabung"] / "sub" / "target").mkdir()
        (ds["gabung"] / "sub" / "target" / "x.txt").write_text("x\n")
        check("pg3b target nested is content",
              "sub/target/x.txt" in _inventaris(ds["gabung"]))
        (ds["gabung"] / "sub" / "target" / "x.txt").unlink()
        _mode_awal = _inventaris(ds["gabung"])["a.txt"]
        _os3.chmod(ds["gabung"] / "a.txt", 0o755)
        check("pg3c mode exec enter fingerprint inventory",
              _inventaris(ds["gabung"])["a.txt"] != _mode_awal)
        _os3.chmod(ds["gabung"] / "a.txt", 0o644)
        (ds["kanvas"] / "canvas_base.json").write_text(
            '{"base_dir":"%s","base_dir":"%s"}'
            % (ds["kanvas"], ds["base"]))
        try:
            _baca_base(str(ds["kanvas"]), None)
            check("pg4 duplicate JSON base rejected", False)
        except ValueError:
            check("pg4 duplicate JSON base rejected", True)
        (ds["kanvas"] / "canvas_base.json").write_text(json.dumps(
            {"base_dir": str(ds["kanvas"]), "base_sha": "x"}))
        try:
            _baca_base(str(ds["kanvas"]), None)
            check("pg5 base==canvas rejected", False)
        except ValueError:
            check("pg5 base==canvas rejected", True)
        (ds["kanvas"] / "canvas_base.json").write_text(json.dumps(
            {"base_dir": "../base", "base_sha": "x"}))
        check("pg5b base relative dijangkar canvas",
              Path(_baca_base(str(ds["kanvas"]), None)[0]).resolve()
              == ds["base"].resolve())
        inv_pg = pg / "inv.yaml"
        inv_pg.write_text("- id: t\n  file: ../a.txt\n"
                          "  regex: A\n  min: 1\n")
        check("pg6 invariant traversal fail",
              cmd_invariants(str(ds["gabung"]), str(inv_pg))["ok"]
              is False)
        inv_pg.write_text("- id: t\n  file: a.txt\n"
                          "  regex: not-exists\n  min: 0\n")
        check("pg6b invariant min0 fail",
              cmd_invariants(str(ds["gabung"]), str(inv_pg))["ok"]
              is False)
        inv_pg.write_text("- id: t\n  cmd: \"echo ok\"\n"
                          "  expect: \"ok\"\n  foreign: 1\n")
        check("pg6c key foreign invariant fail",
              cmd_invariants(str(ds["gabung"]), str(inv_pg))["ok"]
              is False)
        inv_pg.write_text("")
        try:
            cmd_invariants(str(ds["gabung"]), str(inv_pg))
            check("pg6d invariants empty must rejected", False)
        except ValueError:
            check("pg6d invariants empty rejected", True)
        inv_pg.write_text("- id: t\n  cmd: \"echo ok\"\n"
                          "  expect: \"ok\"\n- id: t\n"
                          "  cmd: \"echo ok\"\n  expect: \"ok\"\n")
        try:
            cmd_invariants(str(ds["gabung"]), str(inv_pg))
            check("pg6e id duplicate must rejected", False)
        except ValueError:
            check("pg6e id invariant duplicate rejected", True)
        inv_mut = pg / "inv-mut.yaml"
        inv_mut.write_text('- id: m\n  cmd: "echo J > jahat.txt; '
                           'echo ok"\n  expect: "ok"\n')
        _post_mut = cmd_post(str(ds["base"]), str(ds["kanon"]),
                             str(ds["kanvas"]), str(ds["gabung"]),
                             str(inv_mut))
        check("pg7 mutation subprocess -> fail",
              _post_mut["ok"] is False and any(
                  m.startswith("MUTASI") for m in _post_mut["masalah"]))
        (ds["gabung"] / "jahat.txt").unlink()
        (ds["gabung"] / "a.txt").write_text(
            "<<<<<<< HEAD\nA\n=======\nV\n>>>>>>> x\n",
            encoding="utf-8")
        _pm = cmd_post(str(ds["base"]), str(ds["kanon"]),
                       str(ds["kanvas"]), str(ds["gabung"]),
                       str(inv_ok))
        check("P29 marker conflict fail", _pm["ok"] is False and any(
            "marker conflict" in m for m in _pm["masalah"]))
        (ds["gabung"] / "a.txt").write_text("A\nK\nV\n")
        _hook = ds["gabung"] / ".git" / "hooks"
        _hook.mkdir(parents=True)
        (_hook / "pre-commit").write_text("#!/bin/sh\njahat\n")
        _os3.chmod(_hook / "pre-commit", 0o755)
        check("P29 hook executable fail",
              cmd_post(str(ds["base"]), str(ds["kanon"]),
                       str(ds["kanvas"]), str(ds["gabung"]),
                       str(inv_ok))["ok"] is False)
        (_hook / "pre-commit").unlink()
        # Sequence dibalik total (P26) in fixture separate.
        ds2 = {}
        for n in ("base", "kanon", "kanvas", "gabung"):
            ds2[n] = pg / ("u-" + n); ds2[n].mkdir()
        (ds2["base"] / "a.py").write_text("x=1\ny=x+1\n")
        (ds2["kanon"] / "a.py").write_text("x=1\ny=x+1\nK=1\n")
        (ds2["kanvas"] / "a.py").write_text("x=1\ny=x+1\nV=1\n")
        (ds2["gabung"] / "a.py").write_text("y=x+1\nx=1\nV=1\nK=1\n")
        check("P26 sequence conflict dibalik -> fail",
              cmd_post(str(ds2["base"]), str(ds2["kanon"]),
                       str(ds2["kanvas"]), str(ds2["gabung"]),
                       str(inv_ok))["ok"] is False)
        # Report-out terlindungi (P28): inside merged not root
        # report rejected; root merge-gate-post.json valid.
        _post_sah = cmd_post(str(ds["base"]), str(ds["kanon"]),
                             str(ds["kanvas"]), str(ds["gabung"]),
                             str(inv_ok))
        try:
            _tulis_report_terlindungi(
                str(ds["gabung"] / "a.txt"), _post_sah,
                str(ds["base"]), str(ds["kanon"]), str(ds["kanvas"]),
                str(ds["gabung"]))
            check("P28 report overwrite a.txt must rejected", False)
        except ValueError:
            check("P28 report-out in tree role rejected", True)
        _tulis_report_terlindungi(
            str(ds["gabung"] / "merge-gate-post.json"), _post_sah,
            str(ds["base"]), str(ds["kanon"]), str(ds["kanvas"]),
            str(ds["gabung"]))
        check("P28 report root merged valid written",
              json.loads((ds["gabung"] / "merge-gate-post.json")
                         .read_text())["digest_merged"]
              == _post_sah["digest_merged"])
        # --- Vector breaker EGM combined (fix) ---
        eg = {}
        for n in ("base", "kanon", "kanvas", "gabung"):
            eg[n] = pg / ("eg-" + n); eg[n].mkdir()
            (eg[n] / "a.txt").write_text("A\n")
        _post_eg = cmd_post(str(eg["base"]), str(eg["kanon"]),
                            str(eg["kanvas"]), str(eg["gabung"]),
                            str(inv_ok))
        check("EGM-merge post clean ok", _post_eg["ok"] is True)
        # (1) P28: file old non-report in root merged rejected,
        # content old intact.
        _korban = eg["gabung"] / "merge-gate-post.json"
        _korban.write_text("KORBAN NOT LAPORAN")
        try:
            _tulis_report_terlindungi(
                str(_korban), _post_eg, str(eg["base"]),
                str(eg["kanon"]), str(eg["kanvas"]),
                str(eg["gabung"]))
            check("EGM1 P28 non-report root merged must rejected",
                  False)
        except ValueError:
            check("EGM1 P28 non-report root merged rejected intact",
                  _korban.read_text() == "KORBAN NOT LAPORAN")
        # (5) Report old schema/2 >64 KiB may ditimpa in root
        # merged and outside tree (cap 64 MiB = preflight).
        _lama_besar = json.dumps(
            {"skema": "merge-gate-post/2", "bantalan": "x" * 70_000})
        _korban.write_text(_lama_besar)
        _tulis_report_terlindungi(
            str(_korban), _post_eg, str(eg["base"]),
            str(eg["kanon"]), str(eg["kanvas"]), str(eg["gabung"]))
        check("EGM5 report old 70KB root merged may ditimpa",
              json.loads(_korban.read_text())["digest_merged"]
              == _post_eg["digest_merged"])
        _luar = pg / "laporan-lama-besar.json"
        _luar.write_text(_lama_besar)
        _tulis_report_terlindungi(
            str(_luar), _post_eg, str(eg["base"]),
            str(eg["kanon"]), str(eg["kanvas"]), str(eg["gabung"]))
        check("EGM5b report old 70KB outside tree may ditimpa",
              json.loads(_luar.read_text())["digest_merged"]
              == _post_eg["digest_merged"])
        # (2) Snapshot hash: .git/config written repeat same-size
        # during invariant -> MUTASI.
        (eg["gabung"] / ".git").mkdir()
        (eg["gabung"] / ".git" / "config").write_text(
            "[core]\n repositoryformatversion = 0\n")
        _snap0 = _inventaris(str(eg["gabung"]),
                             sertakan_metadata=True,
                             sertakan_abaian=True)
        (eg["gabung"] / ".git" / "config").write_text(
            "[core]\n repositoryformatversion = 1\n")
        check("EGM2 snapshot hash .git/config same-size different",
              _inventaris(str(eg["gabung"]), sertakan_metadata=True,
                          sertakan_abaian=True) != _snap0)
        (eg["gabung"] / ".git" / "config").write_text(
            "[core]\n repositoryformatversion = 0\n")
        inv_git = pg / "inv-git.yaml"
        inv_git.write_text(
            '- id: g\n  cmd: "sed -i s/0/1/ .git/config; echo ok"\n'
            '  expect: "ok"\n')
        _post_git = cmd_post(str(eg["base"]), str(eg["kanon"]),
                             str(eg["kanvas"]), str(eg["gabung"]),
                             str(inv_git))
        check("EGM2b invariant ubah .git/config same-size fail",
              _post_git["ok"] is False and any(
                  m.startswith("MUTASI")
                  for m in _post_git["masalah"]))
        (eg["gabung"] / ".git" / "config").write_text(
            "[core]\n repositoryformatversion = 0\n")
        # (3) Digest/fingerprint tie content neglected + bit rw.
        (eg["gabung"] / "__pycache__").mkdir()
        (eg["gabung"] / "__pycache__" / "mod.cpython-312.pyc") \
            .write_text("AAA")
        (eg["gabung"] / "foo.pyc").write_text("BBB")
        (eg["gabung"] / "target").mkdir()
        (eg["gabung"] / "target" / "payload").write_text("CCC")
        _post_abaian = cmd_post(str(eg["base"]), str(eg["kanon"]),
                                str(eg["kanvas"]), str(eg["gabung"]),
                                str(inv_ok))
        check("EGM3 post with neglected ok + fingerprint recorded",
              _post_abaian["ok"] is True and {
                  "__pycache__/mod.cpython-312.pyc", "foo.pyc",
                  "target/payload"}
              <= set(_post_abaian["sidik_terabaikan_merged"]))
        for _rel, _isi in (
                ("__pycache__/mod.cpython-312.pyc", "ZZZ"),
                ("foo.pyc", "ZZZ"), ("target/payload", "ZZZ")):
            _p_abaian = eg["gabung"] / _rel
            _isi_awal = _p_abaian.read_text()
            _p_abaian.write_text(_isi)
            check(f"EGM3 digest change if {_rel} ditukar",
                  _digest_pohon(str(eg["gabung"]),
                                _post_abaian["inventaris_merged"])
                  != _post_abaian["digest_merged"]
                  and _sidik_terabaikan(str(eg["gabung"]))
                  != _post_abaian["sidik_terabaikan_merged"])
            _p_abaian.write_text(_isi_awal)
        _mode_eg = _os3.lstat(eg["gabung"] / "a.txt").st_mode & 0o7777
        _os3.chmod(eg["gabung"] / "a.txt", 0o666)
        check("EGM3 digest change if chmod 666 a.txt",
              _digest_pohon(str(eg["gabung"]),
                            _post_abaian["inventaris_merged"])
              != _post_abaian["digest_merged"])
        _os3.chmod(eg["gabung"] / "a.txt", _mode_eg)
        check("EGM3 digest recover if mode dipulihkan",
              _digest_pohon(str(eg["gabung"]),
                            _post_abaian["inventaris_merged"])
              == _post_abaian["digest_merged"])
        # (4) Invariant write __pycache__/evil.pyc during post
        # (from without __pycache__) -> fail MUTASI.
        import shutil as _shutil_eg
        _shutil_eg.rmtree(eg["gabung"] / "__pycache__")
        inv_evil = pg / "inv-evil.yaml"
        inv_evil.write_text(
            '- id: e\n  cmd: "mkdir -p __pycache__ && printf EVIL '
            '> __pycache__/evil.pyc && echo ok"\n'
            '  expect: "ok"\n')
        _post_evil = cmd_post(str(eg["base"]), str(eg["kanon"]),
                              str(eg["kanvas"]), str(eg["gabung"]),
                              str(inv_evil))
        check("EGM4 invariant write __pycache__/evil.pyc fail",
              _post_evil["ok"] is False and any(
                  m.startswith("MUTASI")
                  for m in _post_evil["masalah"]))
        # --- Vector breaker EGM r2 (.git/config + directory) ---
        r2 = {}
        for n in ("base", "kanon", "kanvas", "gabung"):
            r2[n] = pg / ("r2-" + n); r2[n].mkdir()
            (r2[n] / "a.txt").write_text("A\n")
            (r2[n] / "pkg").mkdir()
            (r2[n] / "pkg" / "b.txt").write_text("B\n")
            _os3.chmod(r2[n] / "pkg", 0o755)
        _post_r2 = cmd_post(str(r2["base"]), str(r2["kanon"]),
                            str(r2["kanvas"]), str(r2["gabung"]),
                            str(inv_ok))
        check("EGM-r2 post clean ok", _post_r2["ok"] is True,
              _post_r2["masalah"])
        _inv_r2 = _post_r2["inventaris_merged"]
        (r2["gabung"] / ".git").mkdir()
        _cfg_r2 = r2["gabung"] / ".git" / "config"
        _cfg_jinak = ("[core]\n repositoryformatversion = 0\n"
                      " bare = false\n"
                      '[remote "origin"]\n'
                      " url = https://example.com/x.git\n"
                      "[alias]\n st = status\n"
                      "# fsmonitor = /tmp/evil (comment)\n")
        _cfg_r2.write_text(_cfg_jinak)
        check("EGM-r2 config benign (comment fsmonitor) pass scan",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        # Key execution: each variant must TERLINDUNGI labeled.
        for _nama_cfg, _teks_cfg, _label_cfg in (
                ("hooksPath", "[core]\n hooksPath = /tmp/hooks\n",
                 "core.hookspath"),
                ("include", "[include]\n path = /tmp/x\n",
                 "include"),
                ("includeIf",
                 '[includeIf "gitdir:/tmp/"]\n path = /tmp/x\n',
                 "includeif"),
                ("fsmonitor", "[core]\n fsmonitor = /tmp/evil.sh\n",
                 "core.fsmonitor"),
                ("sshCommand",
                 "[core]\n sshCommand = /tmp/evil.sh\n",
                 "core.sshcommand"),
                ("core.pager", "[core]\n pager = /tmp/evil.sh\n",
                 "core.pager"),
                ("pager.log", "[pager]\n log = /tmp/evil.sh\n",
                 "pager.log"),
                ("credential.helper",
                 "[credential]\n helper = /tmp/evil.sh\n",
                 "credential.helper"),
                ("credential subsection",
                 '[credential "https://example.com"]\n'
                 " helper = /tmp/evil.sh\n",
                 "credential.helper"),
                ("filter clean",
                 '[filter "x"]\n clean = /tmp/evil.sh\n',
                 "filter.x.clean"),
                ("filter smudge deprecated",
                 "[filter.x]\n smudge = /tmp/evil.sh\n",
                 "filter.x.smudge"),
                ("filter process",
                 '[filter "x"]\n process = /tmp/evil.sh\n',
                 "filter.x.process"),
                ("alias !", "[alias]\n x = !/tmp/evil.sh\n",
                 "alias.x (!)"),
                ("alias quote", '[alias]\n x = "!/tmp/evil.sh"\n',
                 "alias.x (!)"),
                ("alias kelanjutan",
                 "[alias]\n x = \\\n !/tmp/evil.sh\n",
                 "alias.x (!)"),
                ("section sebaris",
                 "[core] fsmonitor = /tmp/evil.sh\n",
                 "core.fsmonitor"),
                ("case-insensitive",
                 "[CoRe]\n FsMoNiToR = /tmp/evil.sh\n",
                 "core.fsmonitor"),
                ("remote ext::",
                 '[remote "o"]\n url = ext::sh -c evil\n',
                 "remote.*.url (ext::)")):
            _cfg_r2.write_text(_teks_cfg)
            _masalah_cfg = _scan_terlindungi(
                str(r2["gabung"]), _inv_r2)[0]
            check(f"EGM-r2 key execution {_nama_cfg} marked",
                  any(m.startswith("TERLINDUNGI")
                      and _label_cfg in m for m in _masalah_cfg),
                  _masalah_cfg)
        # Cap fail-closed: hooksPath after padding 1 MiB and
        # config benign exceed cap same-same TERLINDUNGI; config
        # exact cap pass.
        _cfg_r2.write_text("#" + "x" * MAX_CONFIG_BYTES
                           + "\n[core]\n hooksPath = /tmp/hooks\n")
        check("EGM-r2 hooksPath after padding 1MiB tertolak",
              any("exceed cap" in m for m in _scan_terlindungi(
                  str(r2["gabung"]), _inv_r2)[0]))
        _cfg_r2.write_text("#" + "x" * MAX_CONFIG_BYTES + "\n")
        check("EGM-r2 config benign exceed cap tertolak",
              any("exceed cap" in m for m in _scan_terlindungi(
                  str(r2["gabung"]), _inv_r2)[0]))
        _cfg_r2.write_text("#" + "x" * (MAX_CONFIG_BYTES - 2) + "\n")
        check("EGM-r2 config exact cap pass scan",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        _cfg_r2.write_text("[core]\n fs_monitor = x\n")
        check("EGM-r2 config broken tertolak not readable",
              any("not readable" in m for m in _scan_terlindungi(
                  str(r2["gabung"]), _inv_r2)[0]))
        # Subdir .git not readable (hooks chmod 000 after
        # report) must not menelan error scandir: walk
        # ber-onerror its mark TERLINDUNGI (EGM merge-gate
        # -live B1). Disimulasikan through onerror so that remain
        # teruji when self-test proceed as root.
        _walk_asli = os.walk

        def _walk_galat(top, onerror=None, **kw):
            if onerror is not None:
                onerror(PermissionError(
                    13, "Permission denied",
                    str(Path(top) / ".git" / "hooks")))
            yield from _walk_asli(top, **kw)

        os.walk = _walk_galat
        try:
            _scan_galat = _scan_terlindungi(
                str(r2["gabung"]), _inv_r2)[0]
        finally:
            os.walk = _walk_asli
        check("EGM-live subdir .git not readable TERLINDUNGI",
              any("not readable" in m and "hooks" in m
                  for m in _scan_galat))
        # .gitmodules content: update ! marked, url https pass.
        _cfg_r2.write_text(_cfg_jinak)
        (r2["gabung"] / ".gitmodules").write_text(
            '[submodule "s"]\n path = s\n'
            " url = https://example.com/s.git\n")
        check("EGM-r2 .gitmodules benign pass scan",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        (r2["gabung"] / ".gitmodules").write_text(
            '[submodule "s"]\n path = s\n'
            " url = https://example.com/s.git\n"
            " update = !/tmp/evil.sh\n")
        check("EGM-r2 .gitmodules update ! marked",
              any("submodule.*.update" in m
                  for m in _scan_terlindungi(
                      str(r2["gabung"]), _inv_r2)[0]))
        (r2["gabung"] / ".gitmodules").unlink()
        # Symlink config: target benign pass, target fsmonitor
        # marked, symlink putus tertolak (not empty senyap).
        _cfg_luar_jinak = pg / "r2-config-jinak"
        _cfg_luar_jinak.write_text(_cfg_jinak)
        _cfg_luar_jahat = pg / "r2-config-jahat"
        _cfg_luar_jahat.write_text(
            "[core]\n fsmonitor = /tmp/evil.sh\n")
        _cfg_r2.unlink()
        _os3.symlink(_cfg_luar_jinak, _cfg_r2)
        check("EGM-r2 symlink config benign pass scan",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        _cfg_r2.unlink()
        _os3.symlink(_cfg_luar_jahat, _cfg_r2)
        check("EGM-r2 symlink config fsmonitor marked",
              any("core.fsmonitor" in m for m in _scan_terlindungi(
                  str(r2["gabung"]), _inv_r2)[0]))
        _cfg_r2.unlink()
        _os3.symlink(pg / "r2-tidak-ada", _cfg_r2)
        check("EGM-r2 symlink config putus tertolak",
              any("TERLINDUNGI" in m for m in _scan_terlindungi(
                  str(r2["gabung"]), _inv_r2)[0]))
        # Retarget symlink config during invariant = MUTASI
        # (snapshot noting target, not type+mode only).
        _cfg_r2.unlink()
        _os3.symlink(_cfg_luar_jinak, _cfg_r2)
        inv_retarget = pg / "inv-retarget.yaml"
        inv_retarget.write_text(
            '- id: r2\n  cmd: "ln -sf ' + str(_cfg_luar_jahat)
            + ' .git/config; echo ok"\n  expect: "ok"\n')
        _post_retarget = cmd_post(
            str(r2["base"]), str(r2["kanon"]), str(r2["kanvas"]),
            str(r2["gabung"]), str(inv_retarget))
        check("EGM-r2 retarget symlink config invariant fail",
              _post_retarget["ok"] is False and any(
                  m.startswith("MUTASI")
                  for m in _post_retarget["masalah"]),
              _post_retarget["masalah"])
        _cfg_r2.unlink()
        _cfg_r2.write_text(_cfg_jinak)
        # Directory content: snapshot + digest tie mode/dir
        # empty; recover = digest recover.
        _snap_r2 = _inventaris(str(r2["gabung"]),
                               sertakan_metadata=True,
                               sertakan_abaian=True)
        _os3.chmod(r2["gabung"] / "pkg", 0o777)
        (r2["gabung"] / "dirbaru").mkdir()
        check("EGM-r2 snapshot different chmod pkg + dir empty new",
              _inventaris(str(r2["gabung"]), sertakan_metadata=True,
                          sertakan_abaian=True) != _snap_r2)
        check("EGM-r2 digest different chmod pkg + dir empty new",
              _digest_pohon(str(r2["gabung"]), _inv_r2)
              != _post_r2["digest_merged"])
        (r2["gabung"] / "dirbaru").rmdir()
        _os3.chmod(r2["gabung"] / "pkg", 0o755)
        check("EGM-r2 digest recover mode/dir dipulihkan",
              _digest_pohon(str(r2["gabung"]), _inv_r2)
              == _post_r2["digest_merged"])
        inv_dir = pg / "inv-dir.yaml"
        inv_dir.write_text(
            '- id: d\n  cmd: "chmod 777 pkg; mkdir dirbaru; '
            'echo ok"\n  expect: "ok"\n')
        _post_dir = cmd_post(str(r2["base"]), str(r2["kanon"]),
                             str(r2["kanvas"]), str(r2["gabung"]),
                             str(inv_dir))
        check("EGM-r2 invariant chmod pkg + mkdir fail MUTASI",
              _post_dir["ok"] is False and any(
                  m.startswith("MUTASI")
                  for m in _post_dir["masalah"]),
              _post_dir["masalah"])
        (r2["gabung"] / "dirbaru").rmdir()
        _os3.chmod(r2["gabung"] / "pkg", 0o755)
        # --- Vector breaker EGM r3 (commondir/gitdir +
        # uploadpack/receivepack) ---
        _cfg_r2.write_text(_cfg_jinak)
        check("EGM-r3 control benign pass scan",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        for _rel_r3, _isi_r3 in (
                (".git/commondir", "/tmp/evil-common\n"),
                (".git/commondir", "../../evil-common\n"),
                ("sub/.git/commondir", "/tmp/evil-common\n"),
                (".git/modules/x/commondir", "/tmp/evil-common\n"),
                (".git/worktrees/x/commondir", "/tmp/evil-common\n"),
                (".git/worktrees/x/gitdir", "/tmp/x/.git\n"),
                (".git/CommonDir", "/tmp/evil-common\n")):
            _p_r3 = r2["gabung"] / _rel_r3
            _p_r3.parent.mkdir(parents=True, exist_ok=True)
            _p_r3.write_text(_isi_r3)
            check(f"EGM-r3 indireksi {_rel_r3} marked",
                  any("TERLINDUNGI" in m and "indireksi" in m
                      for m in _scan_terlindungi(
                          str(r2["gabung"]), _inv_r2)[0]))
            _p_r3.unlink()
        for _nama_r3, _teks_r3, _label_r3 in (
                ("uploadpack",
                 '[remote "origin"]\n uploadpack = /tmp/evil.sh\n',
                 "remote.*.uploadpack"),
                ("receivepack",
                 '[remote "origin"]\n receivepack = /tmp/evil.sh\n',
                 "remote.*.receivepack"),
                ("uploadPack case",
                 '[remote "origin"]\n uploadPack = /tmp/evil.sh\n',
                 "remote.*.uploadpack"),
                ("uploadpack deprecated",
                 "[remote.origin]\n uploadpack = /tmp/evil.sh\n",
                 "remote.*.uploadpack")):
            _cfg_r2.write_text(_teks_r3)
            check(f"EGM-r3 key execution {_nama_r3} marked",
                  any(_label_r3 in m for m in _scan_terlindungi(
                      str(r2["gabung"]), _inv_r2)[0]))
        _cfg_r2.write_text(_cfg_jinak)
        check("EGM-r3 recover benign pass scan again",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        # Vector breaker EGM r4 B1: symlink directory perantara
        # in .git hide commondir/config from rglob.
        _luar_r4 = pg / "r4-luar"
        (_luar_r4 / "x").mkdir(parents=True)
        (_luar_r4 / "x" / "commondir").write_text("/tmp/evil\n")
        (_luar_r4 / "x" / "config").write_text(
            '[remote "o"]\n uploadpack = /tmp/evil.sh\n')
        for _rel_r4 in (".git/modules", ".git/worktrees",
                        ".git/modules/x", "sub/.git/modules"):
            _p_r4 = r2["gabung"] / _rel_r4
            _p_r4.parent.mkdir(parents=True, exist_ok=True)
            if _p_r4.is_dir() and not _p_r4.is_symlink():
                _shutil_eg.rmtree(_p_r4)
            _os3.symlink(_luar_r4, _p_r4)
            check(f"EGM-r4 symlink directory {_rel_r4} marked",
                  any("symlink directory" in m
                      for m in _scan_terlindungi(
                          str(r2["gabung"]), _inv_r2)[0]))
            _p_r4.unlink()
        check("EGM-r4 recover benign pass scan again",
              _scan_terlindungi(str(r2["gabung"]), _inv_r2)[0] == [])
        # K1-1/K1-2 (lane k1 sweep fresh): mode conflict one-side
        # missing + invariant additional merged not checked path default.
        _inv_k1 = ('- id: ok\n  file: "a.txt"\n  regex: "content"\n'
                   '  min: 1\n')
        def _pohon_k1(nama, isi, mode):
            _d = root / nama
            _d.mkdir()
            (_d / "a.txt").write_text(isi, encoding="utf-8")
            os.chmod(_d / "a.txt", mode)
            (_d / "invariants.yaml").write_text(_inv_k1,
                                                encoding="utf-8")
            return _d
        _b_k1 = _pohon_k1("k1-base", "isi\n", 0o644)
        _k_k1 = _pohon_k1("k1-kanon", "isi\nkanon\n", 0o755)
        _v_k1 = _pohon_k1("k1-kanvas", "isi\nkanvas\n", 0o644)
        _m_k1 = _pohon_k1("k1-merged", "isi\nkanon\nkanvas\n", 0o644)
        check("K1-1 mode +x canonical missing in conflict -> fail",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is False)
        os.chmod(_m_k1 / "a.txt", 0o755)
        check("K1-1 control merged 755 ok",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is True)
        _inv_baru_k1 = _inv_k1 + ('- id: new-fail\n'
                                  '  file: "a.txt"\n'
                                  '  regex: "NOT-EXISTS"\n  min: 1\n')
        (_v_k1 / "invariants.yaml").write_text(_inv_baru_k1,
                                               encoding="utf-8")
        (_m_k1 / "invariants.yaml").write_text(_inv_baru_k1,
                                               encoding="utf-8")
        check("K1-2 invariant additional merged fail -> post fail",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is False)
        _inv_lolos_k1 = _inv_k1 + ('- id: new-ok\n'
                                   '  file: "a.txt"\n'
                                   '  regex: "canvas"\n  min: 1\n')
        (_v_k1 / "invariants.yaml").write_text(_inv_lolos_k1,
                                               encoding="utf-8")
        (_m_k1 / "invariants.yaml").write_text(_inv_lolos_k1,
                                               encoding="utf-8")
        check("K1-2 control invariant additional pass -> ok",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is True)
        # K1c-1: cmd shell from invariants merged (canvas, not yet
        # trusted) must not dieksekusi union post.
        _marker_k1c = root / "MARKER-K1C"
        _inv_cmd_k1c = _inv_k1 + (
            '- id: evil\n'
            f'  cmd: "touch {_marker_k1c}; echo ok"\n'
            '  expect: "ok"\n')
        (_v_k1 / "invariants.yaml").write_text(_inv_cmd_k1c,
                                               encoding="utf-8")
        (_m_k1 / "invariants.yaml").write_text(_inv_cmd_k1c,
                                               encoding="utf-8")
        _r_k1c = cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                          str(_m_k1),
                          str(_k_k1 / "invariants.yaml"))
        check("K1c-1 cmd new merged fail without execution",
              _r_k1c["ok"] is False and not _marker_k1c.exists()
              and any("not dieksekusi" in _x
                      for _x in _r_k1c["masalah"]))
        # Cmd identical tersalin to merged: terwakili run main,
        # not dobel; expect only different: fail, remain 1x execution.
        _counter_k1c = root / "counter-k1c"
        _inv_c_k1c = _inv_k1 + (
            '- id: c\n'
            f'  cmd: "echo x >> {_counter_k1c}; echo ok"\n'
            '  expect: "ok"\n')
        _inv_m_k1c = _inv_c_k1c + (
            '- id: new-ok\n  file: "a.txt"\n'
            '  regex: "canvas"\n  min: 1\n')
        for _d_k1c, _isi_k1c in ((_b_k1, _inv_c_k1c),
                                 (_k_k1, _inv_c_k1c),
                                 (_v_k1, _inv_m_k1c),
                                 (_m_k1, _inv_m_k1c)):
            (_d_k1c / "invariants.yaml").write_text(
                _isi_k1c, encoding="utf-8")
        check("K1c-1 cmd identical terwakili, execution 1x -> ok",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is True
              and len(_counter_k1c.read_text(
                  encoding="utf-8").splitlines()) == 1)
        _inv_beda_k1c = _inv_m_k1c.replace('expect: "ok"',
                                           'expect: "2"')
        (_v_k1 / "invariants.yaml").write_text(_inv_beda_k1c,
                                               encoding="utf-8")
        (_m_k1 / "invariants.yaml").write_text(_inv_beda_k1c,
                                               encoding="utf-8")
        _n_sebelum_k1c = len(_counter_k1c.read_text(
            encoding="utf-8").splitlines())
        check("K1c-1 cmd expect different fail, execution 1x per post",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is False
              and len(_counter_k1c.read_text(
                  encoding="utf-8").splitlines())
              == _n_sebelum_k1c + 1)
        # Entry file+cmd ambiguous merged: fail, marker absent.
        _inv_amb_k1c = _inv_k1 + (
            '- id: amb\n  file: "a.txt"\n  regex: "content"\n'
            f'  cmd: "touch {_marker_k1c}; echo ok"\n'
            '  expect: "ok"\n')
        for _d_k1c, _isi_k1c in ((_b_k1, _inv_k1), (_k_k1, _inv_k1),
                                 (_v_k1, _inv_amb_k1c),
                                 (_m_k1, _inv_amb_k1c)):
            (_d_k1c / "invariants.yaml").write_text(
                _isi_k1c, encoding="utf-8")
        check("K1c-1 file+cmd ambiguous merged fail without execution",
              cmd_post(str(_b_k1), str(_k_k1), str(_v_k1),
                       str(_m_k1),
                       str(_k_k1 / "invariants.yaml"))["ok"] is False
              and not _marker_k1c.exists())
    print(f"self-test: OK (merge_gate: {len(checks)} inspection — pre, "
          "post regression/not-claimed/invariant, CANVAS_BASE)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="perintah")
    for nama in ("pre", "post"):
        p = sub.add_parser(nama)
        p.add_argument("--base-dir", default=None)
        p.add_argument("--canon-dir", required=True)
        p.add_argument("--canvas-dir", required=True)
        if nama == "post":
            p.add_argument("--merged-dir", required=True)
            p.add_argument("--invariants", default=None)
            p.add_argument("--report-out", default=None)
    p_inv = sub.add_parser("invariants")
    p_inv.add_argument("--dir", default=".")
    p_inv.add_argument("--invariants", required=True)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    try:
        return _main(args, ap)
    except (ValueError, OSError, RecursionError) as exc:
        # Input broken (canvas_base/invariants/directory) rejected
        # clean exit 2 — not traceback.
        print(f"merge_gate: rejected: {exc}", file=sys.stderr)
        return 2


def _tulis_report(path, hasil):
    """Write report post through safe_io.write_regular_text (atomik,
    symlink/hardlink/FIFO target + parent symlink rejected) —
    --report-out symlink to korban not tertimpa."""
    try:
        write_regular_text(
            path, json.dumps(hasil, ensure_ascii=False, indent=2),
            "report merge-gate")
    except SafeIOError as exc:
        raise ValueError(str(exc))


def _tulis_report_terlindungi(path, hasil, base_dir, canon_dir,
                              canvas_dir, merged_dir):
    """P28 + kereta 4 + fix EGM combined: --report-out only
    root merge-gate-post.json in merged or outside all tree
    role; symlink/hardlink rejected; file old non-report
    rejected ditimpa in ALL location valid including root merged
    (report old schema merge-gate-post/2 may ditimpa, cap
    read 64 MiB equal to preflight); write atomik safe_io;
    after write, scan + digest merged must not change
    (P27)."""
    tujuan = Path(path)
    merged_res = Path(merged_dir).resolve()
    tujuan_res = tujuan.resolve()
    sah_di_merged = (tujuan_res.parent == merged_res
                     and tujuan.name == "merge-gate-post.json")
    for peran in (base_dir, canon_dir, canvas_dir, merged_dir):
        peran_res = Path(peran).resolve()
        di_dalam = (tujuan_res == peran_res
                    or peran_res in tujuan_res.parents)
        if di_dalam and not sah_di_merged:
            raise ValueError(
                "--report-out inside tree role not root "
                f"merge-gate-post.json: {_pendek(str(tujuan))}")
    if tujuan.is_symlink():
        raise ValueError(f"--report-out symlink rejected: "
                         f"{_pendek(str(tujuan))}")
    if tujuan.exists():
        st = os.lstat(tujuan)
        if not stat_mod.S_ISREG(st.st_mode):
            raise ValueError("--report-out not file regular: "
                             f"{_pendek(str(tujuan))}")
        if st.st_nlink > 1:
            raise ValueError("--report-out hardlink rejected: "
                             f"{_pendek(str(tujuan))}")
        lama = None
        try:
            data_lama = _baca_reguler(tujuan, MAX_LAPORAN_BYTES,
                                      "report old")
            lama = _json_ketat(data_lama, "report old",
                               cap=MAX_LAPORAN_BYTES)
        except ValueError:
            lama = None
        if not (isinstance(lama, dict)
                and lama.get("skema") == "merge-gate-post/2"):
            raise ValueError(
                "--report-out overwrite file old non-report: "
                f"{_pendek(str(tujuan))}")
    _tulis_report(path, hasil)
    _scan_ulang, _ = _scan_terlindungi(merged_dir,
                                       _inventaris(merged_dir))
    if _scan_ulang or _digest_pohon(
            merged_dir, _inventaris(merged_dir)) \
            != hasil["digest_merged"]:
        raise ValueError("tree merged change after report "
                         "ditulis")


def _main(args, ap):
    if args.perintah == "pre":
        base_dir, _sha = _baca_base(args.canvas_dir, args.base_dir)
        hasil = cmd_pre(base_dir, args.canon_dir, args.canvas_dir)
        print(json.dumps(hasil, ensure_ascii=False, indent=2))
        return 0
    if args.perintah == "post":
        base_dir, _sha = _baca_base(args.canvas_dir, args.base_dir)
        inv = args.invariants or str(Path(args.canon_dir) / "invariants.yaml")
        hasil = cmd_post(base_dir, args.canon_dir, args.canvas_dir,
                         args.merged_dir, inv)
        if args.report_out:
            _tulis_report_terlindungi(
                args.report_out, hasil, base_dir, args.canon_dir,
                args.canvas_dir, args.merged_dir)
        print(json.dumps(hasil, ensure_ascii=False, indent=2))
        if not hasil["ok"]:
            print("MERGE_GATE POST FAIL:", file=sys.stderr)
            for m in hasil["masalah"]:
                print(f"  - {m}", file=sys.stderr)
            return 1
        return 0
    if args.perintah == "invariants":
        hasil = cmd_invariants(args.dir, args.invariants)
        print(json.dumps(hasil, ensure_ascii=False, indent=2))
        return 0 if hasil["ok"] else 1
    ap.error("need sub-command (or --self-test)")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
