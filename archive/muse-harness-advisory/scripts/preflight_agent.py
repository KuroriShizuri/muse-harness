#!/usr/bin/env python3
"""Alarm discipline agent, not niat good (§17.5 / Q5 round 8).

Rule that not have alarm will violated. Script this run
check fail-hard in early and final every run; its result JSON
{"version": "d1", "violation": [{kode, kelas, detail}],
 "hard": n, "light": n, "skipped": [...]}. Exit 1 if exists
violation hard, 0 if not (violation light only recorded).

  D-KONOHA  (light) — if exists run harness day this, snapshot Konoha
    day that must >0 call. Form weak (Opus Q5(a)): without log
    tool session, check using "today_calls = 0 in day with >=1 run
    harness" as violation. Need --runs-log runs/runs.jsonl.
    Form strong: --search-events N (count event pencarian in tool log
    session this); N>0 and delta call during run = 0 -> violation.
  D-TREE   (hard) — every run battery print TREE_SHA that identical
    with artifact that claimed (HP-3). Need --battery-log + --tree-sha.
  D-IDEM   (hard) — every script fix run two times on tree
    that Same before applied; run second must produce diff
    empty, if not script rejected before touch canvas.
    (M-4 fix4: first 1x in two copy fresh — that determinism,
    not idempotency.) Need --idem-cmd + --idem-dir.
  D-SUBAGENT (light; hard if run target that also end) — is forbidden
    using subagent.send to subagent that currently proceed; status only
    read with list + mtime file output. That applied in here
    (D-8 fix1): EVERY send to subagent proceed is violation —
    no window observation "stuck" (rule 2 observation >=10 minute
    separate + mtime output not change NOT implemented;
    docstring old that mengklaimnya already fixed).
    Need --subagent-events (JSONL: {"aksi": "send"|"list"|"run-berakhir",
    "target": ..., "status_target": "berjalan"|"selesai", "ts": ...}).
  D-CLAIM  (light) — claim berangka in report without ID claim (Q4).
    Need --laporan (file): line berangka without "CLAIM-" violated.
    Year 4-digit (19xx/20xx) that stand itself NOT claim berangka
    (C-8 fix1) — date/year only not is calculated. Date
    (2026-12-07), number section (§17.2), version (v1.4), and identifier
    berangka (M-1, HP-4, N=3, #15, including letter small egm-b2-3,
    prefix long PEMBLOKIR-1, and segment berdigit fix5-1 /
    abc123-4 / EGM-BB2-3) also NOT claim berangka (M-6 fix4,
    M-3 fix5); number one digit IS CALCULATED. Trade-off that stated:
    N= limited 1-2 digit and # limited 1-4 digit, become claim
    shaped N=257 / #12345 remain hit, whereas claim small that
    disguise as N=3 / #15 pass — form that not terbedakan
    from reference replikasi/round.
  D-MERGE  (hard) — merge without merge_gate.py pre/post (Q3). Need
    --merge-dir: report merge-gate-post.json schema merge-gate-post/2
    in directory that, ok exactly true, problem empty, and digest
    inventory+mode full (bit rw follow) + fingerprint content neglected
    non-.git (__pycache__/*.pyc/target) + fingerprint directory content
    (mode full/dir empty) match with tree merged currently,
    and scan config git fail-closed cap 1 MiB not finding
    key execution (hooksPath/include, fsmonitor, sshCommand,
    pager, credential.helper, filter driver, alias !,
    remote.*.uploadpack/receivepack) and no indireksi
    commondir/gitdir in .git which also
    (P25 + fix EGM combined/r2/r3). Limit honest: report
    false count-full from tree currently NOT closed without
    key/anchor external — digest tie kesegaran, not
    evidence gate proceed; .git not diikat digest (change
    benign-to-benign after report pass, that caught only
    execution/broken/>cap/indireksi) and config global/system git
    outside merged not in-scan.

Without input for a check, check that SKIPPED (recorded in "skipped",
not violation) — alarm must not berbunyi on data that no.

Threshold (Q5(c), applied run_judge.py from field "discipline" in run log):
violation hard >=1 -> verdict round that most far UNCLEAR;
violation light >=2 in one round -> also most far UNCLEAR;
violation light 1 -> only recorded.

Discipline vs defect content (Q5(d)): violation discipline damaging kepercayaan
on evidence, not content artifact — therefore violation discipline NOT
Ever produce TIDAK VALID alone; VALID is held until evidence
built repeat with discipline that correct; defect content produce
TIDAK VALID through finding ordinary; if its second occur simultaneously, defect
content that determine.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERSI = "d1"


def _hari_ini(ts):
    """Date Local from stempel time run. Stempel aware (e.g.. UTC)
    dikonversi to zona time local first (M-7 fix4: first date UTC
    raw is compared with date local `day` in _check_konoha,
    so that in WIB 00:00–07:00 run day this readable yesterday and
    vector D-KONOHA pass). Stempel naif read as is."""
    try:
        dt = datetime.fromisoformat(str(ts))
    except (ValueError, TypeError):
        return None
    if dt.tzinfo is not None:
        dt = dt.astimezone()
    return dt.date().isoformat()


def _cek_konoha(runs_log, search_events, konoha_snapshot_fn=None):
    """D-KONOHA. Return (status, detail): status 'pass' /
    'violation' / 'skipped'. Snapshot Konoha only is taken if exists
    data pembanding (run log / count event) — without that check skipped
    without call CLI."""
    if search_events is None and not runs_log:
        return "dilewati", "without --runs-log and --search-events"
    n_hari_ini = None
    if search_events is None:
        p = Path(runs_log)
        if not p.is_file():
            return "dilewati", f"run log no: {runs_log}"
        hari = datetime.now(timezone.utc).astimezone().date().isoformat()
        n_hari_ini = 0
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            try:
                row = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if _hari_ini(row.get("ts")) == hari:
                n_hari_ini += 1
    if konoha_snapshot_fn is None:
        sys.path.insert(0, str(HERE))
        import konoha_usage
        konoha_snapshot_fn = konoha_usage.savings_snapshot
    try:
        snap = konoha_snapshot_fn()
    except Exception as exc:  # noqa: BLE001 - snapshot fail not violation
        return "dilewati", f"snapshot Konoha fail: {exc}"
    today = snap.get("today_calls")
    if today is None:
        return "dilewati", "snapshot Konoha without today_calls"
    if search_events is not None:
        if int(search_events) > 0 and int(today) == 0:
            return ("pelanggaran",
                    f"search_events={search_events}, today_calls=0")
        return "lolos", (f"search_events={search_events}, "
                         f"today_calls={today}")
    if n_hari_ini >= 1 and int(today) == 0:
        return ("pelanggaran",
                f"today_calls=0 in day with {n_hari_ini} run harness")
    return "lolos", f"today_calls={today}, run day this={n_hari_ini}"


def _cek_tree(battery_log, tree_sha):
    """D-TREE (hard)."""
    if not battery_log or not tree_sha:
        return "dilewati", "need --battery-log and --tree-sha"
    p = Path(battery_log)
    if not p.is_file():
        return "pelanggaran", f"battery log no: {battery_log}"
    teks = p.read_text(encoding="utf-8")
    ada = [ln.split("=", 1)[1].strip() for ln in teks.splitlines()
           if ln.strip().startswith("TREE_SHA=")]
    if not ada:
        return "pelanggaran", "log battery not load TREE_SHA (HP-3)"
    if str(tree_sha) not in ada:
        return ("pelanggaran",
                f"TREE_SHA in log {ada[0][:12]}… != artifact that claimed "
                f"{str(tree_sha)[:12]}… (HP-3: tree wrong)")
    return "lolos", f"TREE_SHA match ({str(tree_sha)[:12]}…)"


def _xattr(p, follow=False):
    """xattr as tuple sorted (name, sha256 value). Platform
    that reject listxattr/getxattr normalized empty/not-readable
    so that hash deterministic, not crash (M-4 fix5)."""
    if not hasattr(os, "listxattr"):
        return ()
    try:
        nama = os.listxattr(p, follow_symlinks=follow)
    except (OSError, NotImplementedError):
        return ()
    hasil = []
    for n in sorted(nama):
        try:
            nilai = os.getxattr(p, n, follow_symlinks=follow)
            hasil.append((n, hashlib.sha256(nilai).hexdigest()))
        except (OSError, NotImplementedError):
            hasil.append((n, "tak-terbaca"))
    return tuple(hasil)


def _buka_dir(p, st, boleh_chmod=True):
    """Iterator content directory (LAZY: entry is produced one-one,
    never dimaterialisasi become list — directory 500 thousand
    entry not membengkakkan memory before limit entry tercapai,
    EGM r5); directory 000 belonging itself is opened with chmod
    temporary (rwx pemilik). Return (iterator, mode_recover):
    mode_recover not None if caller MUST return mode
    that after iterator exhausted/closed (child need bit x during
    that). Not pemilik / may_chmod=False (target link) ->
    OSError diteruskan, without chmod any at p. Sequence entry
    sequence filesystem: fingerprint hash is compared as dict and
    sequence copy not bermakna, become not is sorted (sorting
    require list full)."""
    mode_asli = stat.S_IMODE(st.st_mode)
    perlu = (boleh_chmod and os.geteuid() != 0
             and st.st_uid == os.geteuid()
             and mode_asli & 0o500 != 0o500)
    if perlu:
        os.chmod(p, mode_asli | 0o700)
    try:
        it = os.scandir(p)
    except OSError:
        if perlu:
            os.chmod(p, mode_asli)
        raise
    return it, (mode_asli if perlu else None)


def _jenis_khusus(st):
    if stat.S_ISFIFO(st.st_mode):
        return "fifo"
    if stat.S_ISSOCK(st.st_mode):
        return "socket"
    if stat.S_ISCHR(st.st_mode):
        return "char-device"
    if stat.S_ISBLK(st.st_mode):
        return "block-device"
    return "khusus-lain"


# Limit size tree valid D-IDEM (EGM r5, stated): most many
# _LIMIT_ENTRY_TREE entry that dikunjungi and _LIMIT_BYTE_TREE
# byte content file that dimaterialisasi/dihash, is calculated PER JALUR
# (duplicate DAG link/hardlink is calculated each appearance, because
# copy indeed its write each appearance). Tree valid harness
# (canvas skill) far below its second. Exceed wrong one ->
# verdict violation clean Before disk/memory full: file that
# its size only exceed remainder budget rejected before read/
# written, content read/written streaming per chunk, and directory
# giant diiterasi lazy until limit entry.
_BATAS_ENTRI_POHON = 20000
_BATAS_BYTE_POHON = 256 * 1024 * 1024
_CHUNK = 1024 * 1024


class _BatasPohon(Exception):
    """Tree exceed limit entry/byte D-IDEM."""

    def __init__(self, jenis, batas):
        super().__init__(
            f"tree exceed limit {jenis} {batas} "
            "(DAG link/file large?)")
        self.jenis = jenis
        self.batas = batas


class _BatasEntriPohon(_BatasPohon):
    pass


class _AnggaranByte:
    def __init__(self, batas):
        self.batas = batas
        self.sisa = batas

    def pakai(self, n):
        if n > self.sisa:
            raise _BatasPohon("byte", self.batas)
        self.sisa -= n


def _stream_berkas(p, st, boleh_chmod, anggaran, tujuan=None):
    """Read file regular streaming; return sha256 content.
    If goal (path) given, content sekaligus written to there
    (copy) — goal only made after source proven can
    is opened and its size load budget, become rejection limit not
    leaving file partial large. File not readable (chmod
    000 non-root) read with chmod temporary then mode
    dipulihkan exactly, if process pemiliknya (EGM fix5: first hash
    noting "not-readable" so that content that change then is ended
    chmod 000 not detected). Not pemilik / may_chmod=False
    (target link: must not change mode file outside tree,
    although temporary) -> PermissionError diteruskan Before budget
    touched, caller using placeholder. Mode source dipulihkan
    in all path, including rejection limit byte."""
    mode_asli = stat.S_IMODE(st.st_mode)
    diubah = False
    try:
        try:
            f = open(p, "rb")
        except PermissionError:
            if not boleh_chmod or st.st_uid != os.geteuid():
                raise
            os.chmod(p, mode_asli | 0o400)
            diubah = True
            f = open(p, "rb")
        with f:
            # Size known: reject before read/write byte
            # first if not load remainder budget.
            anggaran.pakai(st.st_size)
            sisa_tercatat = st.st_size
            h = hashlib.sha256()
            keluar = open(tujuan, "wb") if tujuan is not None else None
            try:
                while True:
                    chunk = f.read(_CHUNK)
                    if not chunk:
                        break
                    if len(chunk) > sisa_tercatat:
                        # File growing after lstat: kelebihan
                        # is calculated to budget also.
                        anggaran.pakai(len(chunk) - sisa_tercatat)
                        sisa_tercatat = 0
                    else:
                        sisa_tercatat -= len(chunk)
                    h.update(chunk)
                    if keluar is not None:
                        keluar.write(chunk)
            finally:
                if keluar is not None:
                    keluar.close()
            return h.hexdigest()
    finally:
        if diubah:
            try:
                os.chmod(p, mode_asli)
            except OSError:
                pass


def _tutup_bingkai(bingkai):
    """Close iterator bingkai directory + pulihkan mode source that
    is opened temporary. Idempoten (iterator/mode dikosongkan)."""
    it = bingkai.get("it")
    if it is not None:
        bingkai["it"] = None
        tutup = getattr(it, "close", None)
        if tutup is not None:
            try:
                tutup()
            except OSError:
                pass
    if bingkai.get("pulih") is not None:
        try:
            os.chmod(bingkai["sumber"], bingkai["pulih"])
        except OSError:
            pass
        bingkai["pulih"] = None


def _hash_pohon(d):
    """Fingerprint tree for D-IDEM: content file regular + mode + uid/gid
    + xattr + directory (including that empty and root tree) +
    link simbolik along with Content targetnya (file: hash content +
    mode/uid/gid/xattr target; directory: child-its child dihash in
    below prefix link that) + entry specific (fifo/socket/device).
    N-C-2 fix4-a2: first only content file regular, so that
    `chmod 777 f.txt` and `mkdir -p empty` in run to-2 readable
    diff empty. M-4 fix5 + EGM fix5: file/directory not readable
    belonging itself dihash its content with chmod temporary + pulihkan
    mode (content change is ended chmod 000 detected), not
    placeholder "not-readable"; placeholder that only tersisa for
    file/directory not belonging process. Limit that stated:
    content target link that not readable NOT terhash — including
    target belonging itself (mode 000): hash never meng-chmod
    target link, belonging anyone, because target can outside
    tree. Only mode/uid/gid/xattr target that recorded;
    change content target semacam that among run not
    detected. Entry non-regular recorded ("specific", type, ...)
    so that mkfifo unique each run detected (residual 1 Opus #16).
    Siklus link directory recorded ("siklus",) and not followed
    again. mtime not dihash (sentuhan time not change
    content/structure). ACL POSIX not dihash (only mode + xattr that
    visible listxattr); hardlink (DAG) dihash per path, not
    per inode. .git that made script in copy DIHASH like
    entry other; .git source never enter copy (see
    _copy_tree). Pemrosesan iteratif bingkai-iterator: tree 600
    level not menabrak limit rekursi and directory 500 thousand
    entry not dimaterialisasi (iterator lazy, stop in limit
    entry). Size tree valid: <= _LIMIT_ENTRY_TREE entry and
    <= _LIMIT_BYTE_TREE byte content terhash per path; exceed ->
    fingerprint sentinel ("limit-entry"/"limit-byte", limit) and ALL
    mode source that is opened temporary dipulihkan."""
    h = {}
    dilihat = 0
    anggaran = _AnggaranByte(_BATAS_BYTE_POHON)
    akar = Path(d)
    try:
        st_akar = akar.stat()
    except OSError:
        return h
    bingkai = []
    try:
        try:
            it, pulih = _buka_dir(akar, st_akar)
        except OSError:
            h["./"] = ("dir-tak-terbaca",
                       oct(stat.S_IMODE(st_akar.st_mode)),
                       st_akar.st_uid, st_akar.st_gid, _xattr(akar))
            return h
        h["./"] = ("dir", oct(stat.S_IMODE(st_akar.st_mode)),
                   st_akar.st_uid, st_akar.st_gid, _xattr(akar))
        bingkai.append({
            "it": it, "sumber": akar, "pulih": pulih, "awalan": "",
            "leluhur": frozenset({(st_akar.st_dev, st_akar.st_ino)}),
            "boleh_chmod": True})
        while bingkai:
            atas = bingkai[-1]
            try:
                e = next(atas["it"])
            except StopIteration:
                _tutup_bingkai(bingkai.pop())
                continue
            dilihat += 1
            if dilihat > _BATAS_ENTRI_POHON:
                raise _BatasEntriPohon("entri", _BATAS_ENTRI_POHON)
            p = Path(e.path)
            rel = atas["awalan"] + e.name
            leluhur = atas["leluhur"]
            boleh_chmod = atas["boleh_chmod"]
            try:
                st = p.lstat()
            except OSError:
                h[rel] = ("hilang",)
                continue
            mode = oct(stat.S_IMODE(st.st_mode))
            pemilik = (st.st_uid, st.st_gid)
            if stat.S_ISLNK(st.st_mode):
                target = str(p.readlink())
                try:
                    tst = p.stat()
                except OSError:
                    h[rel] = ("tautan", target, ("putus",)) + pemilik \
                        + (_xattr(p),)
                    continue
                tmode = oct(stat.S_IMODE(tst.st_mode))
                tpemilik = (tst.st_uid, tst.st_gid)
                if stat.S_ISREG(tst.st_mode):
                    try:
                        isi = _stream_berkas(p, tst, boleh_chmod=False,
                                             anggaran=anggaran)
                        sidik = ("berkas-target", tmode, isi) + tpemilik \
                            + (_xattr(p, follow=True),)
                    except OSError:
                        sidik = ("berkas-target-tak-terbaca", tmode) \
                            + tpemilik + (_xattr(p, follow=True),)
                    h[rel] = ("tautan", target, sidik) + pemilik \
                        + (_xattr(p),)
                elif stat.S_ISDIR(tst.st_mode):
                    kunci = (tst.st_dev, tst.st_ino)
                    if kunci in leluhur:
                        h[rel] = ("tautan", target, ("siklus",)) \
                            + pemilik + (_xattr(p),)
                        continue
                    try:
                        it2, pulih2 = _buka_dir(p, tst,
                                                boleh_chmod=False)
                    except OSError:
                        h[rel] = ("tautan", target,
                                  ("dir-target-tak-terbaca", tmode)
                                  + tpemilik
                                  + (_xattr(p, follow=True),)) \
                            + pemilik + (_xattr(p),)
                        continue
                    h[rel] = ("tautan", target,
                              ("dir-target", tmode) + tpemilik
                              + (_xattr(p, follow=True),)) + pemilik \
                        + (_xattr(p),)
                    bingkai.append({
                        "it": it2, "sumber": p, "pulih": pulih2,
                        "awalan": rel + "/",
                        "leluhur": leluhur | {kunci},
                        "boleh_chmod": False})
                else:
                    h[rel] = ("tautan", target,
                              ("khusus-target", _jenis_khusus(tst),
                               tmode) + tpemilik
                              + (_xattr(p, follow=True),)) \
                        + pemilik + (_xattr(p),)
            elif stat.S_ISDIR(st.st_mode):
                kunci = (st.st_dev, st.st_ino)
                if kunci in leluhur:
                    h[rel + "/"] = ("dir-siklus", mode) + pemilik \
                        + (_xattr(p),)
                    continue
                try:
                    it2, pulih2 = _buka_dir(p, st, boleh_chmod)
                except OSError:
                    h[rel + "/"] = ("dir-tak-terbaca", mode) + pemilik \
                        + (_xattr(p),)
                    continue
                h[rel + "/"] = ("dir", mode) + pemilik + (_xattr(p),)
                bingkai.append({
                    "it": it2, "sumber": p, "pulih": pulih2,
                    "awalan": rel + "/",
                    "leluhur": leluhur | {kunci},
                    "boleh_chmod": boleh_chmod})
            elif stat.S_ISREG(st.st_mode):
                try:
                    isi = _stream_berkas(p, st, boleh_chmod, anggaran)
                except OSError:
                    h[rel] = ("tak-terbaca", mode) + pemilik \
                        + (_xattr(p),)
                else:
                    h[rel] = ("berkas", mode) + pemilik + (_xattr(p), isi)
            else:
                h[rel] = ("khusus", _jenis_khusus(st), mode) + pemilik \
                    + (_xattr(p),)
    except _BatasPohon as exc:
        return {"./": (f"batas-{exc.jenis}", exc.batas)}
    finally:
        while bingkai:
            _tutup_bingkai(bingkai.pop())
    return h


def _salin_xattr(s, d, follow):
    if not hasattr(os, "listxattr"):
        return
    try:
        nama = os.listxattr(s, follow_symlinks=follow)
    except (OSError, NotImplementedError):
        return
    for n in nama:
        try:
            os.setxattr(d, n, os.getxattr(s, n, follow_symlinks=follow),
                        follow_symlinks=False)
        except (OSError, NotImplementedError):
            pass


def _salin_pohon(src, dst):
    """Copy tree for D-IDEM with isolation full (EGM fix5).

    Link simbolik NOT retained: link absolute (or
    relative that exit tree) first menembus isolation — script that
    write through link in copy memutasi target outside tree
    and hash not its see. Now target link file/directory
    dimaterialisasi as copy content inside tree copy,
    become tulisan script live in copy and detected hash.
    Target link not readable (including belonging itself, mode 000)
    become placeholder empty: penyalinan not meng-chmod
    target link belonging anyone.
    Semantic that stated: script see file/directory
    regular, not link — readlink/lstat/rename-on-link in
    copy berperilaku different from tree source, and uid/gid target
    not copied (copy belonging process; mode + xattr that readable
    retained). Penyalinan Never meng-chmod target
    link outside tree, although temporary: target not readable
    become placeholder empty bermode same. Link putus
    dimaterialisasi file empty 0600. Siklus link directory
    dimaterialisasi directory empty.

    File/directory 000 belonging itself (not through link)
    copied its content with chmod temporary at source + pulihkan
    (placeholder mempertahankan content original, not empty); not
    belonging process -> placeholder empty bermode same, NOT
    violation. Mode fifo retained exactly when made
    repeat. Limit that stated: socket/device not copied
    (cannot made repeat without bind/mknod) — ketiadaannya in
    copy same in second run, and pembuatan/penghapusan
    socket/device by script in run to-2 remain detected
    _hash_tree; script that depend at socket/device that
    already exists in source be located outside jaminan D-IDEM. ACL POSIX
    not copied; hardlink (DAG) copied as file-file
    separate, become tulisan through one path hardlink not
    merambat to path other in copy like in source. .git in
    root source not copied (history not section tree that
    is tested; .git that made script in copy remain dihash).
    Mode root copy is added rwx pemilik so that cwd script
    always can dimasuki; mode subdirektori retained exactly.
    Pemrosesan iteratif bingkai-iterator: tree 600 level not
    menabrak limit rekursi and directory 500 thousand entry not
    dimaterialisasi. Size tree valid: <= _LIMIT_ENTRY_TREE entry
    dikunjungi and <= _LIMIT_BYTE_TREE byte content dimaterialisasi
    per path (duplicate DAG is calculated each appearance); exceed ->
    _BatasPohon Before disk full (file rejected from its size
    before written, content streaming) and ALL mode source that
    is opened temporary dipulihkan, in path limit or error."""
    src, dst = Path(src), Path(dst)
    anggaran = _AnggaranByte(_BATAS_BYTE_POHON)
    dilihat = 0

    def salin_isi_berkas(s, d, st, boleh_chmod):
        try:
            _stream_berkas(s, st, boleh_chmod=boleh_chmod,
                           anggaran=anggaran, tujuan=d)
        except OSError:
            Path(d).write_bytes(b"")
        _salin_xattr(s, d, follow=True)
        os.chmod(d, stat.S_IMODE(st.st_mode))

    bingkai = []

    def proses(s, d, leluhur, boleh_chmod, akar_sumber):
        """Copy one entry; return bingkai directory new if
        entry directory/target-directory that its child must copied."""
        st = s.lstat()
        if stat.S_ISLNK(st.st_mode):
            try:
                tst = s.stat()
            except OSError:
                Path(d).write_bytes(b"")
                os.chmod(d, 0o600)
                return None
            if stat.S_ISREG(tst.st_mode):
                salin_isi_berkas(s, d, tst, boleh_chmod=False)
            elif stat.S_ISDIR(tst.st_mode):
                kunci = (tst.st_dev, tst.st_ino)
                Path(d).mkdir()
                if kunci in leluhur:
                    os.chmod(d, stat.S_IMODE(tst.st_mode))
                    return None
                try:
                    it, pulih = _buka_dir(s, tst, boleh_chmod=False)
                except OSError:
                    # Target directory not readable not belonging
                    # process: placeholder empty bermode same.
                    os.chmod(d, stat.S_IMODE(tst.st_mode))
                    return None
                return {"it": it, "sumber": s, "pulih": pulih,
                        "tujuan": d, "st": tst, "follow": True,
                        "leluhur": leluhur | {kunci},
                        "boleh_chmod": False, "akar": akar_sumber}
            elif stat.S_ISFIFO(tst.st_mode):
                os.mkfifo(d)
                os.chmod(d, stat.S_IMODE(tst.st_mode))
            # link to socket/device: limit in docstring, skipped.
        elif stat.S_ISDIR(st.st_mode):
            kunci = (st.st_dev, st.st_ino)
            Path(d).mkdir()
            if kunci in leluhur:
                os.chmod(d, stat.S_IMODE(st.st_mode))
                return None
            try:
                it, pulih = _buka_dir(s, st, boleh_chmod)
            except OSError:
                # Directory not readable not belonging process:
                # placeholder empty bermode same, not violation.
                os.chmod(d, stat.S_IMODE(st.st_mode))
                return None
            return {"it": it, "sumber": s, "pulih": pulih,
                    "tujuan": d, "st": st, "follow": False,
                    "leluhur": leluhur | {kunci},
                    "boleh_chmod": boleh_chmod, "akar": akar_sumber}
        elif stat.S_ISREG(st.st_mode):
            salin_isi_berkas(s, d, st, boleh_chmod=boleh_chmod)
        elif stat.S_ISFIFO(st.st_mode):
            os.mkfifo(d)
            _salin_xattr(s, d, follow=False)
            os.chmod(d, stat.S_IMODE(st.st_mode))
        # socket/device: limit in docstring, skipped.
        return None

    try:
        dilihat += 1
        awal = proses(src, dst, frozenset(), True, True)
        if awal is not None:
            bingkai.append(awal)
        while bingkai:
            atas = bingkai[-1]
            try:
                e = next(atas["it"])
            except StopIteration:
                bingkai.pop()
                _tutup_bingkai(atas)
                # xattr + mode directory goal after child-child
                # tersalin (mode 000 will menghalangi penulisan
                # child).
                _salin_xattr(atas["sumber"], atas["tujuan"],
                             follow=atas["follow"])
                os.chmod(atas["tujuan"],
                         stat.S_IMODE(atas["st"].st_mode))
                continue
            dilihat += 1
            if dilihat > _BATAS_ENTRI_POHON:
                raise _BatasEntriPohon("entri", _BATAS_ENTRI_POHON)
            if atas["akar"] and e.name == ".git":
                continue
            baru = proses(Path(e.path), Path(atas["tujuan"]) / e.name,
                          atas["leluhur"], atas["boleh_chmod"], False)
            if baru is not None:
                bingkai.append(baru)
    finally:
        # Path limit/galats: close iterator + pulihkan ALL mode
        # source that is opened temporary (bingkai that not yet exhausted).
        while bingkai:
            _tutup_bingkai(bingkai.pop())

    if dst.is_dir() and not dst.is_symlink():
        os.chmod(dst, stat.S_IMODE(dst.lstat().st_mode) | 0o700)


def _longgarkan_pohon(d):
    """Longgarkan mode copy before TemporaryDirectory dibersihkan
    (directory/file 000 non-root thwart rmtree, and rglob
    cannot enter directory 000). Only entry real inside
    copy; link not followed. Iteratif bingkai-iterator lazy:
    tree in not menabrak limit rekursi and directory ratusan
    thousand entry not dimaterialisasi become list/tumpukan path."""
    bingkai = []

    def masuk(p):
        try:
            st = p.lstat()
        except OSError:
            return
        if stat.S_ISDIR(st.st_mode):
            try:
                os.chmod(p, 0o700)
            except OSError:
                pass
            try:
                bingkai.append(os.scandir(p))
            except OSError:
                pass
        elif stat.S_ISREG(st.st_mode):
            try:
                os.chmod(p, 0o600)
            except OSError:
                pass

    masuk(Path(d))
    while bingkai:
        try:
            e = next(bingkai[-1])
        except StopIteration:
            it = bingkai.pop()
            tutup = getattr(it, "close", None)
            if tutup is not None:
                try:
                    tutup()
                except OSError:
                    pass
            continue
        masuk(Path(e.path))


def _cek_idem(cmd, workdir):
    """D-IDEM (hard): run cmd 2x on tree that Same; run to-2
    must produce diff empty (M-4 fix4: first 1x in two copy
    fresh then is compared — that determinism, not idempotency;
    `echo x >> f.txt` pass because second copy change same).
    Size tree valid D-IDEM: <= _LIMIT_ENTRY_TREE entry and
    <= _LIMIT_BYTE_TREE byte content per path; tree/DAG above that
    verdict violation clean (not disk/memory full)."""
    if not cmd or not workdir:
        return "dilewati", "need --idem-cmd and --idem-dir"
    if not Path(workdir).is_dir():
        return "pelanggaran", f"directory idem no: {workdir}"
    with tempfile.TemporaryDirectory() as d:
        salinan = Path(d) / "salinan"
        try:
            try:
                _salin_pohon(workdir, salinan)
            except _BatasPohon as exc:
                return "pelanggaran", f"tree idem too large: {exc}"
            except (OSError, shutil.Error) as exc:
                return "pelanggaran", f"tree idem fail copied: {exc}"
            setelah_run1 = None
            for i in (1, 2):
                try:
                    proc = subprocess.run(cmd, shell=True,
                                          cwd=str(salinan),
                                          capture_output=True, text=True,
                                          timeout=120)
                except (OSError, subprocess.SubprocessError) as exc:
                    return "pelanggaran", f"script fail run: {exc}"
                if proc.returncode != 0:
                    return ("pelanggaran",
                            f"script exit {proc.returncode} in run {i}: "
                            f"{(proc.stdout + proc.stderr)[:200]}")
                if i == 1:
                    setelah_run1 = _hash_pohon(salinan)
            setelah_run2 = _hash_pohon(salinan)
            for _h in (setelah_run1, setelah_run2):
                if str(_h.get("./", ("",))[0]).startswith("batas-"):
                    return ("pelanggaran",
                            "tree idem exceed limit size after "
                            f"run ({_h['./'][0]} {_h['./'][1]}; "
                            "DAG link/file large?)")
        finally:
            if salinan.exists() or salinan.is_symlink():
                _longgarkan_pohon(salinan)
    if setelah_run1 != setelah_run2:
        beda = sorted(set(setelah_run1) ^ set(setelah_run2)
                      | {k for k in setelah_run1 if setelah_run1.get(k)
                         != setelah_run2.get(k)})
        return ("pelanggaran",
                f"script not idempotent — run to-2 change: {beda[:5]}")
    return "lolos", ("script idempotent (2 run on tree that same, "
                     "run to-2 diff empty)")


def _cek_subagent(events_path):
    """D-SUBAGENT. EVERY event send to target proceed checked:
    send to target proceed -> light; if run target that also
    end After send that (sequence in log) -> hard (M-5 fix4:
    first stop in send first, become send second that ending
    run only recorded light)."""
    if not events_path:
        return "dilewati", "without --subagent-events (need log tool session)"
    p = Path(events_path)
    if not p.is_file():
        return "dilewati", f"file events no: {events_path}"
    events = [json.loads(ln) for ln in
              p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    keras, ringan = [], []
    for i, e in enumerate(events):
        if e.get("aksi") == "send" and e.get("status_target") == "berjalan":
            target = e.get("target", "?")
            berakhir_setelah = any(
                x.get("aksi") == "run-berakhir"
                and x.get("target") == target
                for x in events[i + 1:])
            if berakhir_setelah:
                keras.append(target)
            else:
                ringan.append(target)
    if keras:
        detail = ("subagent.send to " + ", ".join(sorted(set(keras))) +
                  " that currently proceed, and run that end its after "
                  "(nudge ending run)")
        if ringan:
            detail += ("; send other to " + ", ".join(sorted(set(ringan))) +
                       " that currently proceed")
        return "pelanggaran-keras", detail
    if ringan:
        return ("pelanggaran",
                "subagent.send to " + ", ".join(sorted(set(ringan))) +
                " that currently proceed")
    return "lolos", "no send to subagent proceed"


# Form that NOT claim berangka (M-6 fix4): date ISO/line tilted,
# number section (§17.2), version (v1.4 / "version 1.4"). Deleted from line
# Before number is sought — first "2026-12-07" menyisakan "12" and "07"
# as claim, "§17.2" menyisakan "17.2", "v1.4" menyisakan "1.4".
# Desimal bare Without § (e.g.. "section 17.2") remain is calculated: without
# marker § it not terbedakan from number measurement.
# Decision form version (EGM r5, stated): "v<number>" and
# "v<number>.<number>..." and "version <number>.<number>" is reference
# version and pass, including v257 — form that konvensi version universal
# and not terbedakan from claim disguise, trade-off accepted like
# N=3/#15. Sebaliknya word "version" berstrip number (version-257) NOT
# form version: it word letter small pure + number, hit rule general
# identifier below.
# M-3 fix5 + EGM r5: identifier berangka not claim, But only if
# its shape coded. Rule General (not list word): token
# segment-segment berstrip/line-below that is ended segment number
# (may bersufiks letter how many also: M-1a, CAL-036a; sufiks two
# letter at word general, vector-257ab, remain claim disguise) is
# identifier valid only if prefix/its segment load characteristic code — letter
# kapital coded (M-1, HP-4, PEMBLOKIR-1, CamelCase, EGM-BB2-3,
# N-C-1; kapital early single word general NOT characteristic: Inspection-257
# in early sentence remain claim disguise), digit in segment prefix/middle
# (fix5-1, abc123-4, egm-b2-3, fix5-b2-c3-4, EGM-2B-3,
# fix5_b2_c3_4), number final berawalan zero (cal-036, CAL_036), or
# prefix one letter small (m-1). Without characteristic code — word letter small
# pure, one or many segment, followed number plain — token that
# claim disguise class general and KENA, word any: test-257,
# vector-257, inspection-pass-257, total_inspection-257,
# inspection-257. Konsekuensi that stated: identifier letter small
# pure without characteristic code (e.g.. canvas-2, egm-257) follow hit D-CLAIM
# light; konvensi identifier proyek this indeed coded (kapital /
# segment berdigit / zero in depan), and its line enough is given ID claim
# if indeed reference. Trade-off N=/# limited digit (N= 1-2, # 1-4):
# claim N=257 / #12345 remain hit, claim disguise N=3 / #15 pass
# because not terbedakan from reference.
# Trade-off segment middle number (stated explicit): token
# ber-segment-middle number pure, e.g.. total_257_1, pass because
# segment berdigit is characteristic code identifier valid (fix5_b2_c3_4,
# EGM-2B-3) and form that not terbedakan from identifier coded;
# claim disguise shaped that accepted pass, mitigasinya line
# claim remain must ID claim according to rule report.
# Note name: residual "N-C-1" in CHANGELOG merujuk number
# shaped version/date/§ that pass D-CLAIM (trade-off M-6
# accepted), NOT identifier N-C-1 — comment old mencampur
# its second.
_BUKAN_KLAIM = [
    r"\b\d{4}-\d{1,2}-\d{1,2}\b",      # date ISO 2026-12-07
    r"\b\d{1,2}/\d{1,2}/\d{4}\b",      # date 07/12/2026
    r"\b\d{1,2}-\d{1,2}-\d{4}\b",      # date 07-12-2026
    r"§\s*\d+(?:\.\d+)*",             # number section §17.2 / §17
    r"\bv\d+(?:\.\d+)*\b",            # version v1.4 / v257 (decision above)
    r"(?i)\bversi\s+\d+(?:\.\d+)+\b",  # version 1.4 (written)
    r"(?i)\bN=\d{1,2}\b",            # size replikasi N=3 / n=3
    r"#\d{1,4}\b",                   # reference round/isu #15
]
# Token calon identifier: segment alfanumerik berstrip/line-below,
# segment final number bersufiks letter optional.
_TOKEN_PENGENAL = re.compile(
    r"\b[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*[-_]\d+[A-Za-z]*\b")


def _pengenal_sah(token):
    """Classification general token calon identifier (see rule above):
    valid only if exists characteristic code; word letter small pure + number
    plain not identifier (claim disguise)."""
    segmen = re.split(r"[-_]", token)
    angka_akhir = segmen[-1]
    awalan = segmen[:-1]
    def _kapital_berkode(s):
        # Kapital coded: segment one letter kapital (M), >=2 letter
        # kapital (HP, PEMBLOKIR), or kapital not in position early
        # (CamelCase). Kapital early single + its remainder letter small
        # (Inspection, Total) is word general in early sentence,
        # not characteristic code.
        kaps = [i for i, c in enumerate(s) if c.isupper()]
        return bool(kaps) and (len(s) == 1 or len(kaps) >= 2
                               or kaps[0] > 0)
    if any(_kapital_berkode(s) for s in awalan):
        return True
    if any(any(c.isdigit() for c in s) for s in awalan):
        return True
    digit_akhir = angka_akhir.rstrip(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
    if len(digit_akhir) > 1 and digit_akhir.startswith("0"):
        return True
    if len(awalan) == 1 and len(awalan[0]) == 1:
        return True
    return False


def _cek_klaim(laporan_path):
    """D-CLAIM (light): line berangka in report without ID claim.
    Year 4-digit that stand itself (19xx/20xx, C-8 fix1),
    date, number section (§17.2), version (v1.4/v257), and identifier
    coded (M-1, HP-4, fix5-1, cal-036, egm_b2_3) NOT claim
    berangka; word letter small pure + number plain (test-257,
    inspection-pass-257) is claim disguise and is calculated;
    number other (desimal, bilangan how many also digitnya, including
    one digit) remain is calculated (M-6 fix4)."""
    if not laporan_path:
        return "dilewati", "without --laporan"
    p = Path(laporan_path)
    if not p.is_file():
        return "dilewati", f"report no: {laporan_path}"
    langgar = []
    for i, ln in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if "KLAIM-" in ln:
            continue
        bersih = ln
        for pat in _BUKAN_KLAIM:
            bersih = re.sub(pat, " ", bersih)
        # Token not valid replaced number finally so that sufiks letter
        # (vector-257a) not hide its number from pencarian.
        bersih = _TOKEN_PENGENAL.sub(
            lambda m: " " if _pengenal_sah(m.group(0)) else
            " " + re.search(r"(\d+)[A-Za-z]*$", m.group(0)).group(1)
            + " ",
            bersih)
        angka = [m.group(0) for m in
                 re.finditer(r"\d+[.,]\d+|\b\d+\b", bersih)]
        angka = [a for a in angka
                 if not (len(a) == 4 and a.isdigit()
                         and 1900 <= int(a) <= 2099)]
        if angka:
            langgar.append(f"line {i}: {ln.strip()[:80]}")
    if langgar:
        return ("pelanggaran",
                f"{len(langgar)} line berangka without ID claim, e.g.. "
                + "; ".join(langgar[:3]))
    return "lolos", "all line berangka have ID claim"


def _cek_merge(merge_dir):
    """D-MERGE (hard): report post bound digest tree currently
    (P25, merged kereta 4 + P19).

    Report {"ok": true} only not enough: schema merge-gate-post/2,
    ok exactly True, problem empty, JSON strict safe_io (duplicate/
    constant/tail parser rejected), not symlink/hardlink, ber-cap,
    and inventory repeat merged must exactly the same inventory+digest
    +neglected+fingerprint_neglected report (content __pycache__/*.pyc/
    target, bit rw mode content, and mode/keberadaan directory
    content follow bound digest; scan config git fail-closed cap
    1 MiB mark key execution .git/config — fsmonitor after
    report or hooksPath after padding = violation, EGM r2;
    commondir/gitdir or remote.*.uploadpack/receivepack after
    report = violation, EGM r3; report old without
    fingerprint_neglected_merged = violation).
    Inventory/
    digest/scan diimpor from merge_gate so that its definition not
    ever deviate (mode in fingerprint P19, abaian root-only,
    symlink content rejected). Limit honest, NOT claimed closed:
    digest tie kesegaran tree, not evidence gate proceed —
    report false count-full from tree currently pass in a way
    design without key/anchor external; .git not diikat digest
    (change benign-to-benign after report pass) and config
    global/system git outside merged not in-scan."""
    if not merge_dir:
        return "dilewati", "without --merge-dir"
    p = Path(merge_dir) / "merge-gate-post.json"
    try:
        _laporan_ada = p.is_file() and not p.is_symlink()
    except OSError:
        _laporan_ada = False
    if not _laporan_ada:
        return ("pelanggaran",
                "merge without report merge_gate post valid "
                "(merge-gate-post.json no/symlink)")
    try:
        st = os.lstat(p)
    except OSError:
        return "pelanggaran", "merge-gate-post.json not readable"
    if not stat.S_ISREG(st.st_mode) or st.st_nlink > 1:
        return ("pelanggaran",
                "merge-gate-post.json not file regular/"
                "hardlink rejected")
    if st.st_size > 64 * 1024 * 1024:
        return "pelanggaran", "merge-gate-post.json exceed cap 64 MiB"
    sys.path.insert(0, str(HERE))
    # Impor must not write __pycache__ to tree that currently
    # is verified (fingerprint neglected tie .pyc): without this,
    # preflight that run from merged itself membasikan
    # report that valid by tulisannya itself.
    sys.dont_write_bytecode = True
    try:
        import merge_gate as _mg
        from safe_io import parse_json_strict
        data = parse_json_strict(p.read_bytes(), 64 * 1024 * 1024,
                                 "merge-gate-post.json")
    except Exception:
        return "pelanggaran", "merge-gate-post.json broken/duplicate"
    if not isinstance(data, dict) or data.get("ok") is not True:
        return ("pelanggaran",
                "report merge_gate post exists but ok not true exactly")
    if data.get("skema") != "merge-gate-post/2" or data.get("masalah") != []:
        return ("pelanggaran",
                "report merge_gate post without schema/digest or "
                "problem not empty")
    if not isinstance(data.get("inventaris_merged"), dict) or \
            not all(isinstance(k, str) and isinstance(v, str)
                    for k, v in data["inventaris_merged"].items()):
        return ("pelanggaran",
                "inventory_merged report not mapping string")
    if not isinstance(data.get("sidik_terabaikan_merged"), dict) or \
            not all(isinstance(k, str) and isinstance(v, str)
                    for k, v in
                    data["sidik_terabaikan_merged"].items()):
        return ("pelanggaran",
                "report merge_gate post without "
                "fingerprint_neglected_merged (report old/not "
                "tie content neglected)")
    try:
        inv = _mg._inventaris(merge_dir)
        terlindungi, terabaikan = _mg._scan_terlindungi(merge_dir, inv)
        sidik_terabaikan = _mg._sidik_terabaikan(merge_dir)
        digest = _mg._digest_pohon(merge_dir, inv, sidik_terabaikan)
    except (ValueError, OSError) as exc:
        return "pelanggaran", f"tree merged rejected inventory: {exc}"
    if terlindungi:
        return "pelanggaran", f"path terlindungi in merged: {terlindungi[0]}"
    if data.get("inventaris_merged") != inv or \
            data.get("digest_merged") != digest or \
            data.get("terabaikan_merged") != terabaikan or \
            data.get("sidik_terabaikan_merged") != sidik_terabaikan:
        return ("pelanggaran",
                "digest report merge_gate post mismatch tree "
                "merged currently (report stale/false)")
    return "lolos", "report merge_gate post ok and digest match tree"


# code -> (class default, function check)
CEK = (
    ("D-KONOHA", "ringan", _cek_konoha),
    ("D-TREE", "keras", _cek_tree),
    ("D-IDEM", "keras", _cek_idem),
    ("D-SUBAGENT", "ringan", _cek_subagent),
    ("D-KLAIM", "ringan", _cek_klaim),
    ("D-MERGE", "keras", _cek_merge),
)


def jalankan(args):
    """Run all check on args (namespace argparse / dict)."""
    pelanggaran, dilewati = [], []
    keras = ringan = 0
    # D-KONOHA: its argument (runs_log, search_events).
    st, det = _cek_konoha(args.get("runs_log"), args.get("search_events"))
    if st == "dilewati":
        dilewati.append({"kode": "D-KONOHA", "detail": det})
    elif st == "pelanggaran":
        pelanggaran.append({"kode": "D-KONOHA", "kelas": "ringan",
                            "detail": det})
        ringan += 1
    for kode, kelas, fn in CEK[1:]:
        if kode == "D-TREE":
            st, det = fn(args.get("battery_log"), args.get("tree_sha"))
        elif kode == "D-IDEM":
            st, det = fn(args.get("idem_cmd"), args.get("idem_dir"))
        elif kode == "D-SUBAGENT":
            st, det = fn(args.get("subagent_events"))
        elif kode == "D-KLAIM":
            st, det = fn(args.get("laporan"))
        elif kode == "D-MERGE":
            st, det = fn(args.get("merge_dir"))
        if st == "dilewati":
            dilewati.append({"kode": kode, "detail": det})
        elif st == "pelanggaran":
            pelanggaran.append({"kode": kode, "kelas": kelas, "detail": det})
            if kelas == "keras":
                keras += 1
            else:
                ringan += 1
        elif st == "pelanggaran-keras":
            pelanggaran.append({"kode": kode, "kelas": "keras", "detail": det})
            keras += 1
    return {"versi": VERSI, "pelanggaran": pelanggaran, "keras": keras,
            "ringan": ringan, "dilewati": dilewati}


def self_test():
    import tempfile
    checks = []

    def check(nama, cond):
        assert cond, nama
        checks.append(nama)

    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        # D-KONOHA form weak: stub snapshot (without CLI Konoha).
        import konoha_usage
        _asli = konoha_usage.savings_snapshot
        try:
            konoha_usage.savings_snapshot = lambda: {"today_calls": 0,
                                                     "today_tokens": 0}
            log_hari_ini = root / "runs.jsonl"
            log_hari_ini.write_text(
                json.dumps({"ts": datetime.now(timezone.utc).isoformat(),
                            "verdict": "VALID"}, ensure_ascii=False) + "\n",
                encoding="utf-8")
            st, _ = _cek_konoha(str(log_hari_ini), None,
                                konoha_snapshot_fn=lambda: {"today_calls": 0})
            check("D-KONOHA weak: 0 call + run day this -> violation",
                  st == "pelanggaran")
            st, _ = _cek_konoha(str(log_hari_ini), None,
                                konoha_snapshot_fn=lambda: {"today_calls": 5})
            check("D-KONOHA: today_calls>0 -> pass", st == "lolos")
            st, _ = _cek_konoha(None, 37,
                                konoha_snapshot_fn=lambda: {"today_calls": 0})
            check("D-KONOHA strong: 37 event pencarian + 0 -> violation",
                  st == "pelanggaran")
        finally:
            konoha_usage.savings_snapshot = _asli
        # M-7 fix4: _day_this and `day` must using date Local
        # that same. Hour dibekukan (not waiting 00:00–07:00) and TZ
        # replaced via os.environ + tzset; TZ dikembalikan in finally.
        import os
        import time
        _tz_asli = os.environ.get("TZ")
        try:
            os.environ["TZ"] = "Asia/Jakarta"
            time.tzset()
            check("M-7: _day_this ts UTC 18:30 -> date local WIB",
                  _hari_ini("2026-12-07T18:30:00+00:00") == "2026-12-08")
            check("M-7: _day_this ts naif read as is",
                  _hari_ini("2026-12-08T01:00:00") == "2026-12-08")
            check("M-7: _day_this ts not valid -> None",
                  _hari_ini("bukan-tanggal") is None)
            # End-to-end _check_konoha with "now" dibekukan
            # 2026-12-08 01:00 UTC (= 08:00 WIB) + run log ts UTC
            # 2026-12-07 18:30 (= 01:30 WIB 08 Dec): run Day THIS
            # (local) + today_calls=0 -> violation.
            _dt_asli = datetime

            class _Beku(_dt_asli):
                @classmethod
                def now(cls, tz=None):
                    return _dt_asli(2026, 12, 8, 1, 0,
                                    tzinfo=timezone.utc)

            globals()["datetime"] = _Beku
            try:
                _log_beku = root / "runs-beku.jsonl"
                _log_beku.write_text(
                    json.dumps({"ts": "2026-12-07T18:30:00+00:00",
                                "verdict": "VALID"}, ensure_ascii=False)
                    + "\n", encoding="utf-8")
                st, _ = _cek_konoha(
                    str(_log_beku), None,
                    konoha_snapshot_fn=lambda: {"today_calls": 0})
                check("M-7: D-KONOHA weak in WIB 01:00-07:00 -> "
                      "pelanggaran", st == "pelanggaran")
            finally:
                globals()["datetime"] = _dt_asli
            os.environ["TZ"] = "Etc/GMT-14"  # UTC+14
            time.tzset()
            check("M-7: _day_this in GMT-14, ts UTC 08:00 -> day same",
                  _hari_ini("2026-12-08T08:00:00+00:00") == "2026-12-08")
            check("M-7: _day_this in GMT-14, ts UTC 12:00 -> tomorrow",
                  _hari_ini("2026-12-08T12:00:00+00:00") == "2026-12-09")
        finally:
            if _tz_asli is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = _tz_asli
            time.tzset()
        # D-TREE.
        bat = root / "bat.log"
        bat.write_text("SUITE=golden\nTREE_SHA=abc123\n", encoding="utf-8")
        check("D-TREE match -> pass",
              _cek_tree(str(bat), "abc123")[0] == "lolos")
        check("D-TREE different -> violation hard",
              _cek_tree(str(bat), "zzz")[0] == "pelanggaran")
        # D-IDEM: script idempotent vs not.
        wd_ok = root / "wd-ok"
        wd_ok.mkdir()
        (wd_ok / "f.txt").write_text("tetap\n", encoding="utf-8")
        check("D-IDEM script idempotent -> pass",
              _cek_idem("echo ok > out.txt", str(wd_ok))[0] == "lolos")
        wd_bad = root / "wd-bad"
        wd_bad.mkdir()
        (wd_bad / "f.txt").write_text("x\n", encoding="utf-8")
        check("D-IDEM script not idempotent -> violation",
              _cek_idem("echo \"$(date +%s%N)\" >> f.txt", str(wd_bad))[0]
              == "pelanggaran")
        # M-4 fix4: repro Opus — append to file that same MUST
        # fail (run to-2 on tree that same change file; first
        # pass because two copy fresh change same).
        wd_app = root / "wd-app"
        wd_app.mkdir()
        (wd_app / "f.txt").write_text("x\n", encoding="utf-8")
        check("D-IDEM append (echo x >> f.txt) -> violation",
              _cek_idem("echo x >> f.txt", str(wd_app))[0] == "pelanggaran")
        # N-C-2 fix4-a2: mode + directory empty enter _hash_tree.
        # Note semantic: `chmod 777` / `mkdir -p empty` plain
        # indeed idempotent (run to-2 not change any) and
        # remain pass; that first pass Wrong is variant not
        # idempotent-nya — directory empty named unique each run
        # and chmod that berganti each run — because mode/directory
        # not dihash at all.
        wd_chmod = root / "wd-chmod"
        wd_chmod.mkdir()
        (wd_chmod / "f.txt").write_text("x\n", encoding="utf-8")
        # M-4 fix5: toggle 777<->600, not 777<->000 — vector old
        # crash non-root (hash after run 1 read file 000).
        check("D-IDEM chmod 777<->600 berganti each run -> violation",
              _cek_idem("if [ \"$(stat -c %a f.txt)\" = 777 ]; "
                        "then chmod 600 f.txt; else chmod 777 f.txt; fi",
                        str(wd_chmod))[0] == "pelanggaran")
        wd_mkdir = root / "wd-mkdir"
        wd_mkdir.mkdir()
        (wd_mkdir / "f.txt").write_text("x\n", encoding="utf-8")
        check("D-IDEM mkdir empty unique each run -> violation",
              _cek_idem("mkdir empty-$(date +%s%N)", str(wd_mkdir))[0]
              == "pelanggaran")
        # M-4 fix5: file not readable not crash. Toggle
        # 600<->000: hash run 1 on file 000 (not-readable
        # non-root, readable root) vs run 2 file 600 -> different in
        # second-its two, without PermissionError.
        wd_000 = root / "wd-000"
        wd_000.mkdir()
        (wd_000 / "f.txt").write_text("x\n", encoding="utf-8")
        check("D-IDEM chmod 600<->000 -> violation, not crash",
              _cek_idem("if [ \"$(stat -c %a f.txt)\" = 0 ]; "
                        "then chmod 600 f.txt; else chmod 000 f.txt; fi",
                        str(wd_000))[0] == "pelanggaran")
        # File 000 that silent: hash deterministic, idem pass.
        wd_diam = root / "wd-diam"
        wd_diam.mkdir()
        (wd_diam / "f.txt").write_text("x\n", encoding="utf-8")
        (wd_diam / "f.txt").chmod(0o000)
        try:
            check("D-IDEM file 000 silent -> pass, not crash",
                  _cek_idem("true", str(wd_diam))[0] == "lolos")
            _h1 = _hash_pohon(wd_diam)
            check("M-4: _hash_tree file 000 deterministic + content terhash",
                  _h1 == _hash_pohon(wd_diam)
                  and _h1["f.txt"][0] == "berkas")
            check("EGM fix5: mode 000 dipulihkan after hash",
                  stat.S_IMODE((wd_diam / "f.txt").lstat().st_mode) == 0)
        finally:
            (wd_diam / "f.txt").chmod(0o600)
        # Residual 1 fix5: mkfifo unique each run detected; fifo
        # that already exists in tree source copied (copytree plain
        # error) and idem silent remain pass.
        wd_fifo = root / "wd-fifo"
        wd_fifo.mkdir()
        (wd_fifo / "f.txt").write_text("x\n", encoding="utf-8")
        check("D-IDEM mkfifo unique each run -> violation",
              _cek_idem("mkfifo pipa-$(date +%s%N)", str(wd_fifo))[0]
              == "pelanggaran")
        wd_fifo2 = root / "wd-fifo2"
        wd_fifo2.mkdir()
        (wd_fifo2 / "f.txt").write_text("x\n", encoding="utf-8")
        os.mkfifo(wd_fifo2 / "pipa")
        check("D-IDEM fifo in tree source, silent -> pass",
              _cek_idem("true", str(wd_fifo2))[0] == "lolos")
        check("M-4: _hash_tree fifo = specific/fifo",
              _hash_pohon(wd_fifo2)["pipa"][:2] == ("khusus", "fifo"))
        # uid/gid enter tuple hash file.
        _st = (wd_fifo / "f.txt").lstat()
        _entri = _hash_pohon(wd_fifo)["f.txt"]
        check("M-4: uid/gid in hash file",
              _entri[0] == "berkas" and _entri[2] == _st.st_uid
              and _entri[3] == _st.st_gid)
        # xattr change each run -> violation (only if
        # platform mendukung setxattr user.*).
        wd_x = root / "wd-xattr"
        wd_x.mkdir()
        (wd_x / "f.txt").write_text("x\n", encoding="utf-8")
        try:
            os.setxattr(wd_x / "f.txt", "user.uji", b"awal")
        except (OSError, AttributeError, NotImplementedError):
            pass
        else:
            check("D-IDEM xattr unique each run -> violation",
                  _cek_idem(
                      "python3 -c \"import os,time; "
                      "os.setxattr('f.txt','user.uji',"
                      "str(time.time_ns()).encode())\"",
                      str(wd_x))[0] == "pelanggaran")
        # EGM fix5 (1): symlink absolute not menembus isolation.
        luar = root / "luar"
        luar.mkdir()
        (luar / "target.txt").write_text("asli\n", encoding="utf-8")
        (luar / "dirtarget").mkdir()
        (luar / "dirtarget" / "g.txt").write_text("asli\n",
                                                  encoding="utf-8")
        wd_link = root / "wd-link"
        wd_link.mkdir()
        (wd_link / "f.txt").write_text("x\n", encoding="utf-8")
        os.symlink(luar / "target.txt", wd_link / "tautan.txt")
        os.symlink(luar / "dirtarget", wd_link / "tautandir")
        check("EGM fix5: symlink absolute silent -> pass",
              _cek_idem("true", str(wd_link))[0] == "lolos")
        check("EGM fix5: append through symlink file -> violation",
              _cek_idem("echo x >> tautan.txt", str(wd_link))[0]
              == "pelanggaran")
        check("EGM fix5: target symlink file outside not termutasi",
              (luar / "target.txt").read_text(encoding="utf-8")
              == "asli\n")
        check("EGM fix5: append through symlink directory -> violation",
              _cek_idem("echo x >> tautandir/g.txt", str(wd_link))[0]
              == "pelanggaran")
        check("EGM fix5: target symlink directory not termutasi",
              (luar / "dirtarget" / "g.txt").read_text(encoding="utf-8")
              == "asli\n")
        # Content target symlink ter-hash: change content target change
        # fingerprint tree although string link same.
        _hl1 = _hash_pohon(wd_link)
        (luar / "target.txt").write_text("berubah\n", encoding="utf-8")
        (luar / "dirtarget" / "g.txt").write_text("berubah\n",
                                                  encoding="utf-8")
        _hl2 = _hash_pohon(wd_link)
        check("EGM fix5: content target symlink file+dir ter-hash",
              _hl1["tautan.txt"] != _hl2["tautan.txt"]
              and _hl1["tautandir/g.txt"] != _hl2["tautandir/g.txt"])
        # Symlink relative that exit tree same terisolasi.
        wd_rellink = root / "wd-rellink"
        wd_rellink.mkdir()
        os.symlink("../luar/target.txt", wd_rellink / "tautan.txt")
        check("EGM fix5: append through symlink relative exit -> "
              "violation, target intact",
              _cek_idem("echo x >> tautan.txt", str(wd_rellink))[0]
              == "pelanggaran"
              and (luar / "target.txt").read_text(encoding="utf-8")
              == "berubah\n")
        # EGM fix5 (2): content change is ended chmod 000 detected.
        wd_pola = root / "wd-pola000"
        wd_pola.mkdir()
        (wd_pola / "f.txt").write_text("x\n", encoding="utf-8")
        check("EGM fix5: chmod-append-chmod000 -> violation",
              _cek_idem("chmod 600 f.txt; echo x >> f.txt; "
                        "chmod 000 f.txt", str(wd_pola))[0]
              == "pelanggaran")
        # Placeholder source 000 mempertahankan content original: silent pass,
        # pattern append detected, source not termutasi.
        wd_s000 = root / "wd-sumber000"
        wd_s000.mkdir()
        (wd_s000 / "f.txt").write_text("asli\n", encoding="utf-8")
        (wd_s000 / "f.txt").chmod(0o000)
        try:
            check("EGM fix5: source file 000 silent -> pass",
                  _cek_idem("true", str(wd_s000))[0] == "lolos")
            check("EGM fix5: source 000 + chmod-append-chmod000 -> "
                  "pelanggaran",
                  _cek_idem("chmod 600 f.txt; echo x >> f.txt; "
                            "chmod 000 f.txt", str(wd_s000))[0]
                  == "pelanggaran")
            check("EGM fix5: source 000 mode+content not termutasi",
                  stat.S_IMODE((wd_s000 / "f.txt").lstat().st_mode) == 0)
        finally:
            (wd_s000 / "f.txt").chmod(0o600)
        check("EGM fix5: content source 000 remain original",
              (wd_s000 / "f.txt").read_text(encoding="utf-8") == "asli\n")
        # EGM fix5 (4): directory 000 source not violation false.
        wd_d000 = root / "wd-dir000"
        (wd_d000 / "sub").mkdir(parents=True)
        (wd_d000 / "sub" / "f.txt").write_text("isi\n", encoding="utf-8")
        (wd_d000 / "sub").chmod(0o000)
        try:
            check("EGM fix5: directory 000 source silent -> pass",
                  _cek_idem("true", str(wd_d000))[0] == "lolos")
            check("EGM fix5: append in directory 000 -> violation",
                  _cek_idem("chmod 700 sub; echo x >> sub/f.txt; "
                            "chmod 000 sub", str(wd_d000))[0]
                  == "pelanggaran")
            check("EGM fix5: directory 000 source mode not termutasi",
                  stat.S_IMODE((wd_d000 / "sub").lstat().st_mode) == 0)
        finally:
            (wd_d000 / "sub").chmod(0o700)
        check("EGM fix5: content directory 000 source intact",
              (wd_d000 / "sub" / "f.txt").read_text(encoding="utf-8")
              == "isi\n")
        # EGM fix5 (5): mode fifo retained when made repeat.
        wd_fifomode = root / "wd-fifomode"
        wd_fifomode.mkdir()
        os.mkfifo(wd_fifomode / "pipa")
        (wd_fifomode / "pipa").chmod(0o640)
        salinan_fifo = root / "salinan-fifo"
        _salin_pohon(wd_fifomode, salinan_fifo)
        check("EGM fix5: mode fifo 0640 retained in copy",
              stat.S_ISFIFO((salinan_fifo / "pipa").lstat().st_mode)
              and stat.S_IMODE((salinan_fifo / "pipa").lstat().st_mode)
              == 0o640)
        # Limit socket: ter-hash as specific/socket, silent pass.
        import socket as _socket
        wd_sock = root / "wd-socket"
        wd_sock.mkdir()
        (wd_sock / "f.txt").write_text("x\n", encoding="utf-8")
        _sock = _socket.socket(_socket.AF_UNIX)
        try:
            _sock.bind(str(wd_sock / "s.sock"))
            check("EGM fix5: socket ter-hash specific/socket",
                  _hash_pohon(wd_sock)["s.sock"][:2]
                  == ("khusus", "socket"))
            check("EGM fix5: socket in source, silent -> pass (limit)",
                  _cek_idem("true", str(wd_sock))[0] == "lolos")
        finally:
            _sock.close()
        # EGM fix5 r3 (3): penyalinan not meng-chmod target
        # link outside tree (file 000 + subdirektori 000 inside
        # target directory); mode target intact after copy + idem.
        luar000 = root / "luar000"
        (luar000 / "dirtarget" / "sub").mkdir(parents=True)
        (luar000 / "target.txt").write_text("asli\n", encoding="utf-8")
        (luar000 / "dirtarget" / "sub" / "g.txt").write_text(
            "asli\n", encoding="utf-8")
        (luar000 / "target.txt").chmod(0o000)
        (luar000 / "dirtarget" / "sub").chmod(0o000)
        wd_link000 = root / "wd-link000"
        wd_link000.mkdir()
        os.symlink(luar000 / "target.txt", wd_link000 / "tautan.txt")
        os.symlink(luar000 / "dirtarget", wd_link000 / "tautandir")
        try:
            check("EGM r3: link to target 000 silent -> pass",
                  _cek_idem("true", str(wd_link000))[0] == "lolos")
            check("EGM r3: mode target link not in-chmod copy",
                  stat.S_IMODE((luar000 / "target.txt").lstat().st_mode)
                  == 0
                  and stat.S_IMODE(
                      (luar000 / "dirtarget" / "sub").lstat().st_mode)
                  == 0)
        finally:
            (luar000 / "target.txt").chmod(0o600)
            (luar000 / "dirtarget" / "sub").chmod(0o700)
        # EGM fix5 r3 (1): directory / target link-directory not
        # readable not belonging process -> placeholder empty bermode
        # same, not violation. Ketakterbacaan disimulasikan
        # with _buka_dir that reject (root menembus mode 000,
        # become mode only not enough for vector this).
        wd_ph = root / "wd-placeholder"
        (wd_ph / "sub").mkdir(parents=True)
        (wd_ph / "sub" / "f.txt").write_text("isi\n", encoding="utf-8")
        (wd_ph / "sub").chmod(0o750)
        (luar000 / "dirph").mkdir()
        (luar000 / "dirph" / "g.txt").write_text("isi\n",
                                                 encoding="utf-8")
        (luar000 / "dirph").chmod(0o755)
        os.symlink(luar000 / "dirph", wd_ph / "tautan")
        _buka_asli = globals()["_buka_dir"]

        def _buka_palsu(p, st, boleh_chmod=True):
            if Path(p).name in ("sub", "tautan"):
                raise PermissionError("simulation not belonging process")
            return _buka_asli(p, st, boleh_chmod)

        globals()["_buka_dir"] = _buka_palsu
        try:
            salinan_ph = root / "salinan-placeholder"
            _salin_pohon(wd_ph, salinan_ph)
            check("EGM r3: dir not readable -> placeholder empty "
                  "bermode same",
                  (salinan_ph / "sub").is_dir()
                  and not list((salinan_ph / "sub").iterdir())
                  and stat.S_IMODE(
                      (salinan_ph / "sub").lstat().st_mode) == 0o750)
            check("EGM r3: target link-dir not readable -> "
                  "placeholder empty bermode same",
                  (salinan_ph / "tautan").is_dir()
                  and not list((salinan_ph / "tautan").iterdir())
                  and stat.S_IMODE(
                      (salinan_ph / "tautan").lstat().st_mode) == 0o755)
        finally:
            globals()["_buka_dir"] = _buka_asli
        # EGM fix5 r3 (5): tree 600 level not crash rekursi
        # (hash + copy + longgarkan iteratif).
        wd_dalam = root / "wd-dalam"
        _cur = wd_dalam
        _cur.mkdir()
        for _ in range(600):
            _cur = _cur / "a"
            _cur.mkdir()
        (_cur / "f.txt").write_text("dasar\n", encoding="utf-8")
        _hd = _hash_pohon(wd_dalam)
        check("EGM r3: _hash_tree 600 level without RecursionError",
              any(k.endswith("a/f.txt") for k in _hd))
        check("EGM r3: D-IDEM tree 600 level silent -> pass",
              _cek_idem("true", str(wd_dalam))[0] == "lolos")
        # CATATAN r3: mode/xattr root terhash; .git buatan script in
        # copy terhash (append in its in detected).
        check("EGM r3: root tree terhash (./)",
              _hash_pohon(wd_ok)["./"][0] == "dir")
        wd_git = root / "wd-git"
        wd_git.mkdir()
        (wd_git / "f.txt").write_text("x\n", encoding="utf-8")
        check("EGM r3: append in .git buatan script -> violation",
              _cek_idem("mkdir -p .git; echo x >> .git/f",
                        str(wd_git))[0] == "pelanggaran")
        # D-SUBAGENT.
        ev = root / "ev.jsonl"
        ev.write_text(
            json.dumps({"aksi": "send", "target": "builder-1",
                        "status_target": "berjalan"}) + "\n"
            + json.dumps({"aksi": "run-berakhir", "target": "builder-1"})
            + "\n", encoding="utf-8")
        check("D-SUBAGENT send + run end -> violation-hard",
              _cek_subagent(str(ev))[0] == "pelanggaran-keras")
        ev2 = root / "ev2.jsonl"
        ev2.write_text(json.dumps({"aksi": "send", "target": "b2",
                                   "status_target": "berjalan"}) + "\n",
                       encoding="utf-8")
        check("D-SUBAGENT send without final -> violation (light)",
              _cek_subagent(str(ev2))[0] == "pelanggaran")
        ev3 = root / "ev3.jsonl"
        ev3.write_text(json.dumps({"aksi": "list", "target": "b3",
                                   "status_target": "berjalan"}) + "\n",
                       encoding="utf-8")
        check("D-SUBAGENT list only -> pass",
              _cek_subagent(str(ev3))[0] == "lolos")
        # M-5 fix4: repro Opus — send b1, send b2, run-end b2
        # MUST hard (first stop in send first -> light).
        ev4 = root / "ev4.jsonl"
        ev4.write_text(
            json.dumps({"aksi": "send", "target": "b1",
                        "status_target": "berjalan"}) + "\n"
            + json.dumps({"aksi": "send", "target": "b2",
                          "status_target": "berjalan"}) + "\n"
            + json.dumps({"aksi": "run-berakhir", "target": "b2"}) + "\n",
            encoding="utf-8")
        check("D-SUBAGENT send b1, send b2, end b2 -> hard",
              _cek_subagent(str(ev4))[0] == "pelanggaran-keras")
        # Control sequence: run end Before send -> only light
        # (send that not ending run).
        ev5 = root / "ev5.jsonl"
        ev5.write_text(
            json.dumps({"aksi": "run-berakhir", "target": "b1"}) + "\n"
            + json.dumps({"aksi": "send", "target": "b1",
                          "status_target": "berjalan"}) + "\n",
            encoding="utf-8")
        check("D-SUBAGENT end before send -> light",
              _cek_subagent(str(ev5))[0] == "pelanggaran")
        # D-CLAIM.
        lap = root / "lap.md"
        lap.write_text("run_judge self-test = 134 [CLAIM-001]\n"
                       "credit Kiro 4.75 without ID claim\n", encoding="utf-8")
        st, det = _cek_klaim(str(lap))
        check("D-CLAIM line without ID -> violation",
              st == "pelanggaran" and "line 2" in det)
        lap2 = root / "lap2.md"
        lap2.write_text("run_judge self-test = 134 [CLAIM-001]\n",
                        encoding="utf-8")
        check("D-CLAIM all ber-ID -> pass",
              _cek_klaim(str(lap2))[0] == "lolos")
        # C-8 fix1: year 4-digit (19xx/20xx) that stand itself
        # NOT claim berangka.
        lap3 = root / "lap3.md"
        lap3.write_text("report 2026 without ID claim\n"
                        "revisi 1999 and 2099\n", encoding="utf-8")
        check("D-CLAIM year only (19xx/20xx) -> pass",
              _cek_klaim(str(lap3))[0] == "lolos")
        lap4 = root / "lap4.md"
        lap4.write_text("report 2026: credit Kiro 4.75 without ID claim\n",
                        encoding="utf-8")
        st, det = _cek_klaim(str(lap4))
        check("D-CLAIM year + number other -> violation",
              st == "pelanggaran" and "line 1" in det)
        # M-6 fix4: date / number section / version NOT claim;
        # number one digit IS CALCULATED.
        lap5 = root / "lap5.md"
        lap5.write_text("Report 2026-12-07\n", encoding="utf-8")
        check("D-CLAIM date ISO only -> pass",
              _cek_klaim(str(lap5))[0] == "lolos")
        lap6 = root / "lap6.md"
        lap6.write_text("See §17.2 for detail\n", encoding="utf-8")
        check("D-CLAIM number section §17.2 -> pass",
              _cek_klaim(str(lap6))[0] == "lolos")
        lap7 = root / "lap7.md"
        lap7.write_text("version v1.4 already final\n", encoding="utf-8")
        check("D-CLAIM version v1.4 -> pass",
              _cek_klaim(str(lap7))[0] == "lolos")
        lap8 = root / "lap8.md"
        lap8.write_text("9 inspection without ID claim\n", encoding="utf-8")
        st, det = _cek_klaim(str(lap8))
        check("D-CLAIM number one digit -> violation",
              st == "pelanggaran" and "line 1" in det)
        # Control: desimal bare without § remain claim.
        lap9 = root / "lap9.md"
        lap9.write_text("See section 17.2 without ID claim\n", encoding="utf-8")
        check("D-CLAIM desimal bare 17.2 -> violation",
              _cek_klaim(str(lap9))[0] == "pelanggaran")
        # One report with date + § + version sekaligus (first two
        # violation light -> cap UNCLEAR) now pass.
        lap10 = root / "lap10.md"
        lap10.write_text("Report 2026-12-07, see §17.2, version v1.4\n",
                         encoding="utf-8")
        check("D-CLAIM date+§+version one line -> pass",
              _cek_klaim(str(lap10))[0] == "lolos")
        # M-3 fix5: identifier berangka not claim.
        lap11 = root / "lap11.md"
        lap11.write_text("M-1 and HP-4 closed, N=3, round #15\n",
                         encoding="utf-8")
        check("D-CLAIM identifier M-1/HP-4/N=3/#15 -> pass",
              _cek_klaim(str(lap11))[0] == "lolos")
        lap12 = root / "lap12.md"
        lap12.write_text("CAL-036 and EGM-B2-3 dirujuk\n",
                         encoding="utf-8")
        check("D-CLAIM identifier CAL-036/EGM-B2-3 -> pass",
              _cek_klaim(str(lap12))[0] == "lolos")
        # Penjaga: claim number real remain hit, also if sebaris
        # with identifier (pattern not melemahkan check).
        lap13 = root / "lap13.md"
        lap13.write_text("257 inspection pass\n", encoding="utf-8")
        check("D-CLAIM claim real 257 -> violation",
              _cek_klaim(str(lap13))[0] == "pelanggaran")
        lap14 = root / "lap14.md"
        lap14.write_text("M-1 closed, 257 inspection pass\n",
                         encoding="utf-8")
        check("D-CLAIM identifier + claim real -> violation",
              _cek_klaim(str(lap14))[0] == "pelanggaran")
        # EGM fix5 (3): identifier letter small / prefix >4 kapital.
        lap15 = root / "lap15.md"
        lap15.write_text("egm-b2-3 and m-1 and PEMBLOKIR-1 and "
                         "cal-036 and n=3 and N-C-1 dirujuk\n",
                         encoding="utf-8")
        check("D-CLAIM identifier small/long -> pass",
              _cek_klaim(str(lap15))[0] == "lolos")
        lap16 = root / "lap16.md"
        lap16.write_text("egm-b2-3 closed, 257 inspection pass\n",
                         encoding="utf-8")
        check("D-CLAIM identifier small + claim real -> violation",
              _cek_klaim(str(lap16))[0] == "pelanggaran")
        # EGM fix5 r3 (4): identifier segment berdigit not claim;
        # claim real remain hit; N=/# limited digit.
        lap17 = root / "lap17.md"
        lap17.write_text("fix5-1 and abc123-4 and EGM-BB2-3 dirujuk\n",
                         encoding="utf-8")
        check("D-CLAIM identifier fix5-1/abc123-4/EGM-BB2-3 -> pass",
              _cek_klaim(str(lap17))[0] == "lolos")
        lap18 = root / "lap18.md"
        lap18.write_text("fix5-1 closed, 257 inspection pass\n",
                         encoding="utf-8")
        check("D-CLAIM identifier berdigit + claim real -> violation",
              _cek_klaim(str(lap18))[0] == "pelanggaran")
        lap19 = root / "lap19.md"
        lap19.write_text("N=257 inspection without ID claim\n",
                         encoding="utf-8")
        check("D-CLAIM N=257 (outside limit digit) -> violation",
              _cek_klaim(str(lap19))[0] == "pelanggaran")
        lap20 = root / "lap20.md"
        lap20.write_text("reference #12345 without ID claim\n",
                         encoding="utf-8")
        check("D-CLAIM #12345 (outside limit digit) -> violation",
              _cek_klaim(str(lap20))[0] == "pelanggaran")
        lap21 = root / "lap21.md"
        lap21.write_text("range 3-4 without ID claim\n",
                         encoding="utf-8")
        check("D-CLAIM range number 3-4 -> violation",
              _cek_klaim(str(lap21))[0] == "pelanggaran")
        # EGM r4: claim disguise identifier hit; identifier valid
        # multi-segment/segment-digit/line-below pass.
        lap22 = root / "lap22.md"
        lap22.write_text("inspection-257 pass without ID claim\n",
                         encoding="utf-8")
        check("D-CLAIM inspection-257 disguise -> violation",
              _cek_klaim(str(lap22))[0] == "pelanggaran")
        lap23 = root / "lap23.md"
        lap23.write_text("total-257 without ID claim\n",
                         encoding="utf-8")
        check("D-CLAIM total-257 disguise -> violation",
              _cek_klaim(str(lap23))[0] == "pelanggaran")
        lap24 = root / "lap24.md"
        lap24.write_text("fix5-b2-c3-4 and EGM-2B-3 and CAL_036 "
                         "and M-1 and HP-4 and fix5-1 and abc123-4 "
                         "and EGM-BB2-3 and PEMBLOKIR-1 and cal-036 "
                         "dirujuk\n", encoding="utf-8")
        check("D-CLAIM identifier valid r4 -> pass",
              _cek_klaim(str(lap24))[0] == "lolos")
        lap25 = root / "lap25.md"
        lap25.write_text("fix5-b2-c3-4 closed, inspection-257 "
                         "lolos\n", encoding="utf-8")
        check("D-CLAIM identifier valid + disguise -> violation",
              _cek_klaim(str(lap25))[0] == "pelanggaran")
        # EGM r5: claim disguise class General (word letter small pure
        # + number plain, word any) hit; identifier coded pass.
        for _tok in ("vektor-257", "tes-257",
                     "pemeriksaan-lolos-257",
                     "total_pemeriksaan-257", "versi-257", "vektor-257a",
                     "vektor-257ab", "Pemeriksaan-257", "Total-257",
                     "Pemeriksaan-Lolos-257"):
            lap_r5 = root / "lap-r5.md"
            lap_r5.write_text(f"{_tok} without ID claim\n",
                              encoding="utf-8")
            check(f"D-KLAIM disguise general {_tok} -> violation",
                  _cek_klaim(str(lap_r5))[0] == "pelanggaran")
        lap26 = root / "lap26.md"
        lap26.write_text(
            "M-1 HP-4 fix5-1 abc123-4 EGM-BB2-3 PEMBLOKIR-1 "
            "cal-036 fix5-b2-c3-4 EGM-2B-3 CAL_036 egm_b2_3 "
            "fix5_b2_c3_4 AWALANSANGATPANJANG-1 "
            "PengenalSangatPanjangSekali-1 M-1a CAL-036a "
            "dirujuk\n", encoding="utf-8")
        check("D-CLAIM identifier coded r5 -> pass",
              _cek_klaim(str(lap26))[0] == "lolos")
        lap27 = root / "lap27.md"
        lap27.write_text("CAL-036a closed, vector-257 pass\n",
                         encoding="utf-8")
        check("D-CLAIM identifier valid + disguise general -> violation",
              _cek_klaim(str(lap27))[0] == "pelanggaran")
        # Trade-off stated: segment middle number pure
        # (total_257_1) pass as identifier coded.
        lap29 = root / "lap29.md"
        lap29.write_text("total_257_1 dirujuk\n", encoding="utf-8")
        check("D-CLAIM total_257_1 trade-off segment middle -> pass",
              _cek_klaim(str(lap29))[0] == "lolos")
        # Decision form version: v257 reference version pass
        # (stated), version-257 hit (vector above).
        lap28 = root / "lap28.md"
        lap28.write_text("reference v257 and v1.4 and version 1.4\n",
                         encoding="utf-8")
        check("D-CLAIM form version v257/v1.4 -> pass",
              _cek_klaim(str(lap28))[0] == "lolos")
        # EGM r5: limit byte total hash+copy (DAG file large
        # is calculated per path) -> verdict clean before disk full;
        # path limit memulihkan mode source; directory giant
        # diiterasi lazy (not dimaterialisasi before limit).
        _byte_asli = globals()["_BATAS_BYTE_POHON"]
        _entri_asli = globals()["_BATAS_ENTRI_POHON"]
        try:
            globals()["_BATAS_BYTE_POHON"] = 1024
            wd_besar = root / "wd-besar"
            wd_besar.mkdir()
            (wd_besar / "besar.bin").write_bytes(b"x" * 4096)
            check("EGM r5: hash file > limit byte -> sentinel",
                  _hash_pohon(wd_besar).get("./", (None,))[0]
                  == "batas-byte")
            check("EGM r5: D-IDEM file large -> violation clean",
                  _cek_idem("true", str(wd_besar))[0] == "pelanggaran")
            # DAG: file that same through two link directory
            # is calculated two times (materialisasi per path).
            wd_dagbyte = root / "wd-dagbyte"
            (wd_dagbyte / "inti").mkdir(parents=True)
            (wd_dagbyte / "inti" / "f.bin").write_bytes(b"y" * 700)
            os.symlink(wd_dagbyte / "inti", wd_dagbyte / "a")
            os.symlink(wd_dagbyte / "inti", wd_dagbyte / "b")
            check("EGM r5: DAG byte kumulatif -> sentinel limit-byte",
                  _hash_pohon(wd_dagbyte).get("./", (None,))[0]
                  == "batas-byte")
            # Mode source recover in path limit byte (hash + copy):
            # subdirektori 000 belonging itself contains file large.
            wd_modebyte = root / "wd-modebyte"
            (wd_modebyte / "sub").mkdir(parents=True)
            (wd_modebyte / "sub" / "besar.bin").write_bytes(
                b"z" * 4096)
            os.chmod(wd_modebyte / "sub", 0o000)
            try:
                _h = _hash_pohon(wd_modebyte)
                check("EGM r5: limit byte hash pulihkan mode source",
                      _h.get("./", (None,))[0] == "batas-byte"
                      and stat.S_IMODE(
                          (wd_modebyte / "sub").lstat().st_mode) == 0)
                try:
                    _salin_pohon(wd_modebyte,
                                 root / "salinan-modebyte")
                    _kena = False
                except _BatasPohon:
                    _kena = True
                check("EGM r5: limit byte copy pulihkan mode source",
                      _kena and stat.S_IMODE(
                          (wd_modebyte / "sub").lstat().st_mode) == 0)
            finally:
                os.chmod(wd_modebyte / "sub", 0o700)
            # Mode source recover in path limit entry (hash + copy).
            globals()["_BATAS_BYTE_POHON"] = _byte_asli
            globals()["_BATAS_ENTRI_POHON"] = 5
            wd_modeentri = root / "wd-modeentri"
            (wd_modeentri / "sub").mkdir(parents=True)
            for _i in range(10):
                (wd_modeentri / "sub" / f"f{_i}.txt").write_text(
                    "x\n", encoding="utf-8")
            os.chmod(wd_modeentri / "sub", 0o000)
            try:
                _h = _hash_pohon(wd_modeentri)
                check("EGM r5: limit entry hash pulihkan mode source",
                      _h.get("./", (None,))[0] == "batas-entri"
                      and stat.S_IMODE(
                          (wd_modeentri / "sub").lstat().st_mode) == 0)
                try:
                    _salin_pohon(wd_modeentri,
                                 root / "salinan-modeentri")
                    _kena = False
                except _BatasPohon:
                    _kena = True
                check("EGM r5: limit entry copy pulihkan mode source",
                      _kena and stat.S_IMODE(
                          (wd_modeentri / "sub").lstat().st_mode) == 0)
            finally:
                os.chmod(wd_modeentri / "sub", 0o700)
            # Iterator lazy: scandir false 500 thousand entry; hash
            # stop in limit entry without mengonsumsi its remainder
            # (list() its on will mengonsumsi 500 thousand).
            globals()["_BATAS_ENTRI_POHON"] = _entri_asli
            wd_malas = root / "wd-malas"
            wd_malas.mkdir()
            _terkonsumsi = [0]

            class _EntriPalsu:
                def __init__(self, i):
                    self.name = f"palsu{i}"
                    self.path = str(wd_malas / self.name)

            def _scandir_palsu(p):
                for _i in range(500000):
                    _terkonsumsi[0] += 1
                    yield _EntriPalsu(_i)

            _scandir_asli = os.scandir
            os.scandir = _scandir_palsu
            try:
                _h = _hash_pohon(wd_malas)
            finally:
                os.scandir = _scandir_asli
            check("EGM r5: directory 500k entry diiterasi lazy",
                  _h.get("./", (None,))[0] == "batas-entri"
                  and _terkonsumsi[0] <= _entri_asli + 1)
        finally:
            globals()["_BATAS_BYTE_POHON"] = _byte_asli
            globals()["_BATAS_ENTRI_POHON"] = _entri_asli
        # EGM r4: DAG link not explode; .git root source
        # symlink not tersalin.
        wd_dag = root / "wd-dag"
        _lvl = wd_dag / "l0"
        _lvl.mkdir(parents=True)
        (_lvl / "f.txt").write_text("x\n", encoding="utf-8")
        for _i in range(1, 18):
            _d = wd_dag / f"l{_i}"
            _d.mkdir()
            os.symlink(wd_dag / f"l{_i-1}", _d / "a")
            os.symlink(wd_dag / f"l{_i-1}", _d / "b")
        check("EGM r4: DAG link hash -> sentinel limit",
              _hash_pohon(wd_dag / "l17").get("./", (None,))[0]
              == "batas-entri")
        check("EGM r4: DAG link D-IDEM -> violation clean",
              _cek_idem("true", str(wd_dag / "l17"))[0]
              == "pelanggaran")
        wd_gitlink = root / "wd-gitlink-nyata"
        (wd_gitlink / ".git").mkdir(parents=True)
        (wd_gitlink / ".git" / "HEAD").write_text("ref\n",
                                                  encoding="utf-8")
        (wd_gitlink / "f.txt").write_text("x\n", encoding="utf-8")
        wd_gitlink_tautan = root / "wd-gitlink"
        os.symlink(wd_gitlink, wd_gitlink_tautan)
        salinan_gitlink = root / "salinan-gitlink"
        _salin_pohon(wd_gitlink_tautan, salinan_gitlink)
        check("EGM r4: .git root source symlink not tersalin",
              not (salinan_gitlink / ".git").exists()
              and (salinan_gitlink / "f.txt").is_file())
        # D-MERGE.
        md = root / "merge"
        md.mkdir()
        check("D-MERGE without report -> violation",
              _cek_merge(str(md))[0] == "pelanggaran")
        # Report fixture this is calculated hand from tree currently:
        # its pass is limit honest that stated (digest =
        # kesegaran, not evidence gate proceed), NOT claim
        # report false count-full closed.
        sys.path.insert(0, str(HERE))
        sys.dont_write_bytecode = True
        import merge_gate as _mg_md
        _inv_md = _mg_md._inventaris(str(md))
        _sidik_md = _mg_md._sidik_terabaikan(str(md))
        (md / "merge-gate-post.json").write_text(json.dumps(
            {"skema": "merge-gate-post/2", "ok": True, "masalah": [],
             "inventaris_merged": _inv_md,
             "terabaikan_merged": [],
             "sidik_terabaikan_merged": _sidik_md,
             "digest_merged": _mg_md._digest_pohon(
                 str(md), _inv_md, _sidik_md)}),
            encoding="utf-8")
        check("D-MERGE report ok+digest -> pass (limit count-full)",
              _cek_merge(str(md))[0] == "lolos")
        (md / "merge-gate-post.json").write_text(
            json.dumps({"ok": False}), encoding="utf-8")
        check("D-MERGE report ok=false -> violation",
              _cek_merge(str(md))[0] == "pelanggaran")
        # Vector breaker EGM combined: mutation content neglected / bit
        # rw after report -> violation (not pass).
        md2 = root / "merge-abaian"
        (md2 / "__pycache__").mkdir(parents=True)
        (md2 / "target").mkdir()
        (md2 / "a.txt").write_text("A\n", encoding="utf-8")
        (md2 / "__pycache__" / "mod.cpython-312.pyc") \
            .write_text("AAA", encoding="utf-8")
        (md2 / "foo.pyc").write_text("BBB", encoding="utf-8")
        (md2 / "target" / "payload").write_text("CCC",
                                                encoding="utf-8")
        _inv2 = _mg_md._inventaris(str(md2))
        _sidik2 = _mg_md._sidik_terabaikan(str(md2))
        _ter2 = _mg_md._scan_terlindungi(str(md2), _inv2)[1]
        _lap2 = {"skema": "merge-gate-post/2", "ok": True,
                 "masalah": [], "inventaris_merged": _inv2,
                 "terabaikan_merged": _ter2,
                 "sidik_terabaikan_merged": _sidik2,
                 "digest_merged": _mg_md._digest_pohon(
                     str(md2), _inv2, _sidik2)}
        (md2 / "merge-gate-post.json").write_text(
            json.dumps(_lap2), encoding="utf-8")
        check("EGM3 D-MERGE neglected intact -> pass",
              _cek_merge(str(md2))[0] == "lolos")
        for _rel in ("__pycache__/mod.cpython-312.pyc", "foo.pyc",
                     "target/payload"):
            _p2 = md2 / _rel
            _awal2 = _p2.read_text(encoding="utf-8")
            _p2.write_text("ZZZ", encoding="utf-8")
            check(f"EGM3 D-MERGE {_rel} ditukar -> violation",
                  _cek_merge(str(md2))[0] == "pelanggaran")
            _p2.write_text(_awal2, encoding="utf-8")
        _mode_md2 = os.lstat(md2 / "a.txt").st_mode & 0o7777
        os.chmod(md2 / "a.txt", 0o666)
        check("EGM3 D-MERGE chmod 666 -> violation",
              _cek_merge(str(md2))[0] == "pelanggaran")
        os.chmod(md2 / "a.txt", _mode_md2)
        check("EGM3 D-MERGE mode recover -> pass again",
              _cek_merge(str(md2))[0] == "lolos")
        _lap_tanpa_sidik = dict(_lap2)
        del _lap_tanpa_sidik["sidik_terabaikan_merged"]
        (md2 / "merge-gate-post.json").write_text(
            json.dumps(_lap_tanpa_sidik), encoding="utf-8")
        check("EGM3 D-MERGE report without fingerprint -> violation",
              _cek_merge(str(md2))[0] == "pelanggaran")
        # Vector breaker EGM r2 D-MERGE: config git + directory
        # content after report (report fixture count hand,
        # limit count-full that same like above).
        md3 = root / "merge-r2"
        (md3 / "pkg").mkdir(parents=True)
        (md3 / ".git").mkdir()
        (md3 / "a.txt").write_text("A\n", encoding="utf-8")
        (md3 / "pkg" / "b.txt").write_text("B\n", encoding="utf-8")
        _mode_pkg_md3 = os.lstat(md3 / "pkg").st_mode & 0o7777
        _cfg_md3 = md3 / ".git" / "config"
        _cfg_jinak_md3 = ("[core]\n repositoryformatversion = 0\n"
                          '[remote "origin"]\n'
                          " url = https://example.com/x.git\n")
        _cfg_md3.write_text(_cfg_jinak_md3, encoding="utf-8")
        _inv3 = _mg_md._inventaris(str(md3))
        _sidik3 = _mg_md._sidik_terabaikan(str(md3))
        _ter3 = _mg_md._scan_terlindungi(str(md3), _inv3)[1]
        (md3 / "merge-gate-post.json").write_text(json.dumps(
            {"skema": "merge-gate-post/2", "ok": True,
             "masalah": [], "inventaris_merged": _inv3,
             "terabaikan_merged": _ter3,
             "sidik_terabaikan_merged": _sidik3,
             "digest_merged": _mg_md._digest_pohon(
                 str(md3), _inv3, _sidik3)}), encoding="utf-8")
        check("EGM-r2 D-MERGE config benign + dir intact -> pass",
              _cek_merge(str(md3))[0] == "lolos")
        _cfg_md3.write_text("[core]\n fsmonitor = /tmp/evil.sh\n",
                            encoding="utf-8")
        check("EGM-r2 D-MERGE fsmonitor after report "
              "-> violation",
              _cek_merge(str(md3))[0] == "pelanggaran")
        _cfg_md3.write_text(
            "#" + "x" * _mg_md.MAX_CONFIG_BYTES
            + "\n[core]\n hooksPath = /tmp/hooks\n",
            encoding="utf-8")
        check("EGM-r2 D-MERGE hooksPath after padding 1MiB "
              "-> violation",
              _cek_merge(str(md3))[0] == "pelanggaran")
        _cfg_md3.write_text("[alias]\n x = !/tmp/evil.sh\n",
                            encoding="utf-8")
        check("EGM-r2 D-MERGE alias ! after report "
              "-> violation",
              _cek_merge(str(md3))[0] == "pelanggaran")
        _cfg_md3.write_text(_cfg_jinak_md3, encoding="utf-8")
        check("EGM-r2 D-MERGE config recover benign -> pass again",
              _cek_merge(str(md3))[0] == "lolos")
        (md3 / "dirbaru").mkdir()
        check("EGM-r2 D-MERGE dir empty new -> violation",
              _cek_merge(str(md3))[0] == "pelanggaran")
        (md3 / "dirbaru").rmdir()
        os.chmod(md3 / "pkg", 0o777)
        check("EGM-r2 D-MERGE chmod 777 dir content -> violation",
              _cek_merge(str(md3))[0] == "pelanggaran")
        os.chmod(md3 / "pkg", _mode_pkg_md3)
        check("EGM-r2 D-MERGE dir recover -> pass again",
              _cek_merge(str(md3))[0] == "lolos")
        # Vector breaker EGM r3 D-MERGE: indireksi commondir/
        # gitdir + uploadpack/receivepack after report.
        (md3 / ".git" / "commondir").write_text(
            "/tmp/evil-common\n", encoding="utf-8")
        check("EGM-r3 D-MERGE commondir after report "
              "-> violation",
              _cek_merge(str(md3))[0] == "pelanggaran")
        (md3 / ".git" / "commondir").unlink()
        (md3 / ".git" / "worktrees" / "x").mkdir(parents=True)
        (md3 / ".git" / "worktrees" / "x" / "gitdir").write_text(
            "/tmp/x/.git\n", encoding="utf-8")
        check("EGM-r3 D-MERGE gitdir worktrees after report "
              "-> violation",
              _cek_merge(str(md3))[0] == "pelanggaran")
        (md3 / ".git" / "worktrees" / "x" / "gitdir").unlink()
        (md3 / ".git" / "worktrees" / "x").rmdir()
        (md3 / ".git" / "worktrees").rmdir()
        _cfg_md3.write_text(
            '[remote "origin"]\n uploadpack = /tmp/evil.sh\n',
            encoding="utf-8")
        check("EGM-r3 D-MERGE uploadpack after report "
              "-> violation",
              _cek_merge(str(md3))[0] == "pelanggaran")
        _cfg_md3.write_text(
            '[remote "origin"]\n receivepack = /tmp/evil.sh\n',
            encoding="utf-8")
        check("EGM-r3 D-MERGE receivepack after report "
              "-> violation",
              _cek_merge(str(md3))[0] == "pelanggaran")
        _cfg_md3.write_text(_cfg_jinak_md3, encoding="utf-8")
        check("EGM-r3 D-MERGE recover benign -> pass again",
              _cek_merge(str(md3))[0] == "lolos")
        # run() end-to-end: hard + light is calculated.
        hasil = jalankan({"runs_log": None, "search_events": None,
                          "battery_log": str(bat), "tree_sha": "zzz",
                          "idem_cmd": None, "idem_dir": None,
                          "subagent_events": None, "laporan": str(lap),
                          "merge_dir": str(md)})
        check("run: hard=2 (D-TREE + D-MERGE)",
              hasil["keras"] == 2)
        check("run: light=1 (D-CLAIM)", hasil["ringan"] == 1)
        check("run: D-KONOHA + D-IDEM + D-SUBAGENT skipped",
              {x["kode"] for x in hasil["dilewati"]}
              == {"D-KONOHA", "D-IDEM", "D-SUBAGENT"})
    print(f"self-test: OK (preflight_agent: {len(checks)} inspection — "
          "D-KONOHA/D-TREE/D-IDEM/D-SUBAGENT/D-KLAIM/D-MERGE)")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs-log", default=None)
    ap.add_argument("--search-events", type=int, default=None)
    ap.add_argument("--battery-log", default=None)
    ap.add_argument("--tree-sha", default=None)
    ap.add_argument("--idem-cmd", default=None)
    ap.add_argument("--idem-dir", default=None)
    ap.add_argument("--subagent-events", default=None)
    ap.add_argument("--laporan", default=None)
    ap.add_argument("--merge-dir", default=None)
    ap.add_argument("--out", default=None,
                    help="file report JSON (default: stdout only)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    hasil = jalankan(vars(args))
    if args.out:
        Path(args.out).write_text(json.dumps(hasil, ensure_ascii=False,
                                             indent=2), encoding="utf-8")
    print(json.dumps(hasil, ensure_ascii=False, indent=2))
    if hasil["keras"] >= 1:
        print(f"ALARM DISIPLIN: {hasil['keras']} violation hard — "
              "verdict round this most far UNCLEAR (§17.5).",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
