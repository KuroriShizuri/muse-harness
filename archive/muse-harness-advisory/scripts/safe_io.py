#!/usr/bin/env python3
"""I/O file + JSON strict together for CLI judge-harness (P56-P58).

Primitif fail-closed fd-based; validation path-string only not enough
because stat/open/replace each me-resolve repeat path (lomba
tukar component, symlink exit root, /proc visible regular):

- read_under_root(root, rel): read TERKURUNG in root. Root in-realpath
  once (basis trusted from gate), then each component rel is opened
  berantai dir_fd + O_NOFOLLOW|O_DIRECTORY, file final
  O_NOFOLLOW|O_NONBLOCK + fstat regular + cap + st_nlink==1.
  Symlink exit root, "..", path absolute, FIFO, and hardlink
  rejected. Mutation in-place during read detected (fstat change
  or two lintasan read different).
- read_regular_bytes(path): Only for path that dipin gate
  (rubric/config). Component parent in-realpath once then is opened
  berantai dir_fd O_NOFOLLOW (parent symlink valid like /tmp macOS
  remain way because that is opened chain realpath-nya; tukar component
  become symlink after that rejected), file final O_NOFOLLOW,
  realpath final below /proc,/dev,/sys rejected. This NOT
  pengurungan root: caller that need kurungan use
  read_under_root.
- write_under_root(root, rel, data) / write_regular_bytes(path, data):
  temp O_CREAT|O_EXCL 0o600 in directory parent that already is opened
  as fd, fsync, check repeat target (symlink/hardlink/non-regular
  rejected), os.replace(src_dir_fd=, etc._dir_fd=). Parent that ditukar
  become symlink after check not mengalihkan tulisan. Combined
  with kereta parser-three (EGM B1): parent symlink non-system only
  valid for target New (W3, e.g.. outdir symlink operator); overwrite
  file that Already EXISTS through parent symlink rejected, so that symlink
  directory that ditanam not overwrite korban in directory goal.
  Alias system /tmp->/private/tmp and /var->/private/var (macOS)
  dikecualikan. Append same: log that already exists in back parent
  symlink non-system rejected, log new may made.
  Decision lane C2 (pattern append): append repeatedly operator to log
  that already exists in back outdir symlink Valid and append korban through
  symlink tanam Cannot is distinguished from path/state file only
  (operation its mechanical identical), become kepercayaan not guessed from
  heuristic (owner/mtime/format content — all can dipalsukan process
  se-uid). Caller that path-nya dipin operator itself (flag CLI/
  config trusted, e.g.. --log/--out operator) state that
  explicit through parent_symlink_trusted=True at
  write_regular_bytes/text and append_regular_text; only that that
  allow target that already exists in back parent symlink.
  Default False = reject. DO NOT teruskan True for path that
  is lowered from tree/canvas not trusted. Opt-in not melonggarkan
  check other: symlink/hardlink/non-regular at file final and
  prefix /proc,/dev,/sys remain rejected.
- parse_json_strict: key duplicate (including escape equivalent and
  tabrakan after normalization NFC), NaN/Infinity, integer outside
  range i64 (parity Rust), float not-until or more than 64
  character (cap kereta parser-three), nesting in, surrogate lone,
  null byte, BOM rejected. parse_json_object_strict require object
  in level on.
- API caller kereta parser-three (build_packet, claim, monitor,
  parse_verdict, dll.) available with signature that same:
  SafeIOError, read_regular_bytes/text(path, max_bytes, label),
  write_regular_bytes/text(path, data/text, label),
  append_regular_text(path, text, label), parse_json_strict(data,
  max_bytes, label). Semantic live that more strict valid for
  its all: symlink final and hardlink at READ also rejected
  (kereta first follow symlink read), not only at write.

All error SafeIOError (subclass ValueError).
"""
import json
import math
import os
import secrets
import stat as stat_mod
import sys
import tempfile
import unicodedata
from pathlib import Path

MAX_INT_DIGITS = 19
MAX_JSON_DEPTH = 100
I64_MIN = -(2**63)
I64_MAX = 2**63 - 1
_SYSTEM_PREFIXES = ("/dev", "/proc", "/sys")
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_NONBLOCK = getattr(os, "O_NONBLOCK", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)


class SafeIOError(ValueError):
    pass


def _short(value, limit=80):
    try:
        text = "".join(str(value))
    except Exception:
        text = f"<{type(value).__name__}>"
    return text if len(text) <= limit else text[:limit] + "..."


def _cek_cap(max_bytes, label):
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int):
        raise SafeIOError(f"{label}: max_bytes must int >= 0: "
                          f"{_short(max_bytes)!r}")
    try:
        max_bytes = int(max_bytes)
    except Exception:
        raise SafeIOError(f"{label}: max_bytes must int >= 0")
    if max_bytes < 0:
        raise SafeIOError(f"{label}: max_bytes must int >= 0: "
                          f"{_short(max_bytes)!r}")
    return max_bytes


def _cek_bytes(data, label):
    if isinstance(data, (bytes, bytearray, memoryview)):
        try:
            return bytes(data)
        except ValueError:
            raise SafeIOError(f"{label}: data memoryview already "
                              "di-release")
    raise SafeIOError(f"{label}: data must bytes, not "
                      f"{type(data).__name__}")


def _cek_text(text, label):
    if not isinstance(text, str):
        raise SafeIOError(f"{label}: text must str, not "
                          f"{type(text).__name__}")
    return "".join(text)


def _abspath(path, label):
    try:
        return os.path.abspath(_path_text(path, label))
    except OSError as exc:
        raise SafeIOError(f"{label}: cwd not available for path "
                          f"relative ({_short(path)}): "
                          f"{exc.strerror or exc}")


def _split_parent_name(path, label):
    """(parent_text, name) without normalization lexical '..' (EGM B4):
    parent in-realpath fisik by caller, become linkdir/../x
    me-resolve like POSIX, not saling meniadakan lexical."""
    text = _path_text(path, label)
    if text.endswith("/") and text != "/":
        raise SafeIOError(f"{label}: path berakhiran '/' rejected: "
                          f"{_short(path)!r}")
    induk, nama = os.path.split(text)
    if nama in ("", ".", ".."):
        raise SafeIOError(f"{label}: name file not valid: "
                          f"{_short(path)!r}")
    return induk or ".", nama


def _path_text(path, label):
    if not isinstance(path, (str, os.PathLike)):
        raise SafeIOError(f"{label}: path must str/PathLike, not "
                          f"{type(path).__name__}")
    try:
        text = os.fspath(path)
    except Exception:
        raise SafeIOError(f"{label}: __fspath__ must str/bytes")
    if not isinstance(text, str):
        raise SafeIOError(f"{label}: path must str, not bytes")
    text = "".join(text)  # snapshot str plain, lepas subclass evil
    if any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise SafeIOError(f"{label}: path load surrogate lone")
    return text


def _check_path(path, label):
    if _path_text(path, label) == "":
        raise SafeIOError(f"{label}: path empty rejected")
    if "\x00" in _path_text(path, label):
        raise SafeIOError(f"{label}: path load null byte: {_short(path)!r}")
    absolute = _abspath(path, label)
    if any(absolute == p or absolute.startswith(p + "/")
           for p in _SYSTEM_PREFIXES):
        raise SafeIOError(f"{label}: path system/spesial rejected: "
                          f"{_short(path)!r}")


def _kanon_alias_sistem(text):
    """Samakan alias symlink system macOS (/tmp, /var, /etc below
    /private) so that comparison lexical-vs-real not menganggap
    alias system as symlink tanam."""
    if text.startswith("/System/Volumes/Data/"):
        # firmlink macOS: /Users/... == /System/Volumes/Data/Users/...
        text = text[len("/System/Volumes/Data"):]
    for a, b in (("/tmp/", "/private/tmp/"),
                 ("/var/", "/private/var/"),
                 ("/etc/", "/private/etc/")):
        if text == a.rstrip("/"):
            return b.rstrip("/")
        if text.startswith(a):
            return b + text[len(a):]
    return text


def _induk_symlink_non_sistem(induk_teks, label):
    """True if directory parent dicapai through symlink non-system:
    realpath parent different from abspath its lexical (outside alias
    system). Used guard B1 at write/append target that already
    exists; target new remain valid (W3)."""
    leksikal = _abspath(induk_teks, label)
    real = os.path.realpath(induk_teks)
    return _kanon_alias_sistem(leksikal) != _kanon_alias_sistem(real)


def _tolak_target_ada(induk_teks, label, induk_symlink_tepercaya):
    """B1+C2: True if target that already exists in back parent symlink
    non-system must rejected. Opt-in trusted must bool exactly;
    value truthy other (e.g.. string config) fail-closed rejected."""
    if type(induk_symlink_tepercaya) is not bool:
        raise SafeIOError(
            f"{label}: parent_symlink_trusted must bool, not "
            f"{type(induk_symlink_tepercaya).__name__}")
    return (not induk_symlink_tepercaya
            and _induk_symlink_non_sistem(induk_teks, label))


def _check_realpath_system(real, label, path):
    if any(real == p or real.startswith(p + "/")
           for p in _SYSTEM_PREFIXES):
        raise SafeIOError(f"{label}: target system/spesial rejected: "
                          f"{_short(path)!r}")


def _open_dir_chain(absolute_dir, label):
    """Buka directory absolute component demi component dir_fd+O_NOFOLLOW.

    absolute_dir must already realpath (without symlink valid); component
    that ditukar become symlink after realpath rejected ELOOP."""
    try:
        fd = os.open("/", os.O_RDONLY | _O_DIRECTORY | _O_CLOEXEC)
    except OSError as exc:
        raise SafeIOError(f"{label}: directory cannot is opened safe "
                          f"({_short(absolute_dir)}): "
                          f"{exc.strerror or exc}")
    try:
        for part in Path(absolute_dir).parts[1:]:
            nxt = os.open(part, os.O_RDONLY | _O_DIRECTORY
                          | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = nxt
    except OSError as exc:
        os.close(fd)
        raise SafeIOError(f"{label}: directory cannot is opened safe "
                          f"({_short(absolute_dir)}): "
                          f"{exc.strerror or exc}")
    return fd


def _read_fd_capped(fd, max_bytes, label, path, tolak_hardlink=False):
    """Read fd regular <=cap; detection mutation during read (K6b)."""
    def snapshot(info):
        return (info.st_ino, info.st_size, info.st_mtime_ns,
                info.st_ctime_ns, info.st_nlink)

    try:
        before = os.fstat(fd)
        if not stat_mod.S_ISREG(before.st_mode):
            raise SafeIOError(f"{label} not file regular "
                              f"({_short(path)}): FIFO/device/socket/"
                              "directory rejected")
        if tolak_hardlink and before.st_nlink > 1:
            raise SafeIOError(f"{label}: hardlink rejected "
                              f"({_short(path)})")
        if before.st_size > max_bytes:
            raise SafeIOError(f"{label} exceed limit {max_bytes} "
                              f"byte (size {before.st_size})")
        passes = []
        for _ in range(2):
            os.lseek(fd, 0, os.SEEK_SET)
            chunks, total = [], 0
            while total <= max_bytes:
                chunk = os.read(fd, min(65_536, max_bytes + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
            if total > max_bytes:
                raise SafeIOError(f"{label} exceed limit "
                                  f"{max_bytes} byte")
            passes.append(b"".join(chunks))
        after = os.fstat(fd)
    except SafeIOError:
        raise
    except OSError as exc:
        raise SafeIOError(f"{label} cannot read "
                          f"({_short(path)}): {exc.strerror or exc}")
    if snapshot(before) != snapshot(after) or passes[0] != passes[1]:
        raise SafeIOError(f"{label} change during read "
                          f"({_short(path)}): mutation simultaneously rejected")
    return passes[0]


def read_regular_bytes(path, max_bytes, label="berkas", root=None):
    """Read file regular <=max_bytes from path pin gate (P56).

    Symlink final rejected (O_NOFOLLOW); realpath below
    /proc,/dev,/sys rejected although dicapai through symlink parent.
    If root given, bacaan dikurung to root that (read_under_root)
    and symlink parent to outside root follow rejected."""
    path = _path_text(path, label)
    _check_path(path, label)
    _cek_cap(max_bytes, label)
    if root is not None:
        root = _path_text(root, label)
        _teks = _path_text(path, label)
        if _teks.endswith("/") or ".." in _teks.split("/") \
                or "." in _teks.split("/"):
            raise SafeIOError(f"{label}: component '.'/'..'/trailing "
                              f"slash rejected with root=: "
                              f"{_short(path)!r}")
        rel = os.path.relpath(
            _kanon_alias_sistem(_abspath(path, label)),
            _kanon_alias_sistem(_abspath(root, label)))
        return read_under_root(root, rel, max_bytes, label)
    real = os.path.realpath(_path_text(path, label))
    _check_realpath_system(real, label, path)
    # Name final from path Original: symlink final must rejected, become
    # buka name original in parent realpath-nya, not name realpath.
    induk_teks, nama = _split_parent_name(path, label)
    induk_asli_real = os.path.realpath(induk_teks)
    _check_realpath_system(induk_asli_real, label, path)
    dir_fd = _open_dir_chain(induk_asli_real, label)
    try:
        try:
            fd = os.open(nama, os.O_RDONLY | _O_NONBLOCK
                         | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=dir_fd)
        except OSError as exc:
            raise SafeIOError(f"{label} cannot read "
                              f"({_short(path)}): {exc.strerror or exc}")
        try:
            return _read_fd_capped(fd, max_bytes, label, path,
                                   tolak_hardlink=True)
        finally:
            os.close(fd)
    finally:
        os.close(dir_fd)


def read_regular_text(path, max_bytes, label="berkas", root=None):
    data = read_regular_bytes(path, max_bytes, label, root=root)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise SafeIOError(f"{label} not UTF-8 valid ({_short(path)})")


def _rel_parts(rel, label):
    text = _path_text(rel, label)
    if text == "":
        raise SafeIOError(f"{label}: path relative empty rejected")
    if "\x00" in text:
        raise SafeIOError(f"{label}: path load null byte")
    if os.path.isabs(text):
        raise SafeIOError(f"{label}: path absolute rejected below "
                          f"root: {_short(text)!r}")
    parts = text.split("/")
    for part in parts:
        if part in ("", ".", ".."):
            raise SafeIOError(f"{label}: component path not valid "
                              f"{part!r} in {_short(text)!r}")
    return parts


def _open_root(root, label):
    _check_path(root, label)
    real = os.path.realpath(_path_text(root, label))
    _check_realpath_system(real, label, root)
    return _open_dir_chain(real, label)


def _open_parent_under_root(root, rel, label):
    """(parent_fd, name_end); chain rel is opened O_NOFOLLOW."""
    parts = _rel_parts(rel, label)
    fd = _open_root(root, label)
    try:
        for part in parts[:-1]:
            nxt = os.open(part, os.O_RDONLY | _O_DIRECTORY
                          | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = nxt
    except OSError as exc:
        os.close(fd)
        raise SafeIOError(f"{label}: path below root cannot "
                          f"is opened safe ({_short(rel)}): "
                          f"{exc.strerror or exc}")
    return fd, parts[-1]


def read_under_root(root, rel, max_bytes, label="berkas"):
    """Read file regular terkurung in root (P56, fd-based)."""
    _cek_cap(max_bytes, label)
    root = _path_text(root, label)
    dir_fd, name = _open_parent_under_root(root, rel, label)
    try:
        try:
            fd = os.open(name, os.O_RDONLY | _O_NONBLOCK
                         | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=dir_fd)
        except OSError as exc:
            raise SafeIOError(f"{label} cannot read below "
                              f"root ({_short(rel)}): "
                              f"{exc.strerror or exc}")
        try:
            return _read_fd_capped(fd, max_bytes, label, rel,
                                   tolak_hardlink=True)
        finally:
            os.close(fd)
    finally:
        os.close(dir_fd)


def read_under_root_text(root, rel, max_bytes, label="berkas"):
    data = read_under_root(root, rel, max_bytes, label)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise SafeIOError(f"{label} not UTF-8 valid ({_short(rel)})")


def _check_target_fd(dir_fd, name, label, path):
    try:
        info = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise SafeIOError(f"{label} cannot checked "
                          f"({_short(path)}): {exc.strerror or exc}")
    if stat_mod.S_ISLNK(info.st_mode):
        raise SafeIOError(f"{label}: target symlink rejected "
                          f"({_short(path)})")
    if not stat_mod.S_ISREG(info.st_mode):
        raise SafeIOError(f"{label}: target not file regular "
                          f"({_short(path)}): FIFO/device/socket/"
                          "directory rejected")
    if info.st_nlink > 1:
        raise SafeIOError(f"{label}: target hardlink rejected "
                          f"({_short(path)})")


def _write_in_dir_fd(dir_fd, name, data, label, path,
                     tolak_target_ada=False):
    # reject_target_exists (B1 kereta): parent dicapai through symlink
    # non-system, become target that already exists is file in
    # directory goal symlink — its overwrite rejected, good target that
    # already exists since early or appear before replace.
    if tolak_target_ada:
        try:
            os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        except OSError as exc:
            raise SafeIOError(f"{label} cannot checked "
                              f"({_short(path)}): {exc.strerror or exc}")
        else:
            raise SafeIOError(f"{label}: directory parent symlink "
                              f"rejected for target that already exists "
                              f"({_short(path)})")
    _check_target_fd(dir_fd, name, label, path)
    tmp = None
    fd = None
    for _ in range(100):
        tmp = f".safe-io-{secrets.token_hex(8)}"
        try:
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                         | _O_NOFOLLOW | _O_CLOEXEC, 0o600,
                         dir_fd=dir_fd)
            break
        except FileExistsError:
            continue
        except OSError as exc:
            raise SafeIOError(f"{label} cannot written "
                              f"({_short(path)}): "
                              f"{exc.strerror or exc}")
    if fd is None:
        raise SafeIOError(f"{label}: cannot make file "
                          "temporary unique")
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view):]
        os.fsync(fd)
        os.close(fd)
        fd = None
        if tolak_target_ada:
            try:
                os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            except OSError as exc:
                raise SafeIOError(
                    f"{label} cannot checked "
                    f"({_short(path)}): {exc.strerror or exc}")
            else:
                raise SafeIOError(
                    f"{label}: directory parent symlink rejected for "
                    f"target that already exists ({_short(path)})")
        _check_target_fd(dir_fd, name, label, path)
        os.replace(tmp, name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
        tmp = None
        try:
            os.fsync(dir_fd)
        except OSError:
            pass  # file already terganti; fsync directory best-effort
    except SafeIOError:
        if fd is not None:
            os.close(fd)
        if tmp is not None:
            try:
                os.unlink(tmp, dir_fd=dir_fd)
            except OSError:
                pass
        raise
    except OSError as exc:
        if fd is not None:
            os.close(fd)
        if tmp is not None:
            try:
                os.unlink(tmp, dir_fd=dir_fd)
            except OSError:
                pass
        raise SafeIOError(f"{label} cannot written "
                          f"({_short(path)}): {exc.strerror or exc}")
    except BaseException:
        if fd is not None:
            os.close(fd)
        if tmp is not None:
            try:
                os.unlink(tmp, dir_fd=dir_fd)
            except OSError:
                pass
        raise


def write_under_root(root, rel, data, label="keluaran"):
    """Write atomik terkurung in root (P57, dir_fd)."""
    data = _cek_bytes(data, label)
    root = _path_text(root, label)
    dir_fd, name = _open_parent_under_root(root, rel, label)
    try:
        _write_in_dir_fd(dir_fd, name, data, label, rel)
    finally:
        os.close(dir_fd)


def write_regular_bytes(path, data, label="keluaran",
                        induk_symlink_tepercaya=False):
    """Write atomik to path pin gate; parent symlink valid way (P57).

    Parent in-realpath once (basis trusted), chain realpath
    is opened dir_fd O_NOFOLLOW, temp+replace in fd that: parent that
    ditukar become symlink after realpath rejected, not followed.
    Target that already exists in back parent symlink non-system rejected
    except parent_symlink_trusted=True (path dipin operator; C2)."""
    path = _path_text(path, label)
    _check_path(path, label)
    data = _cek_bytes(data, label)
    induk_teks, nama = _split_parent_name(path, label)
    induk_real = os.path.realpath(induk_teks)
    _check_realpath_system(induk_real, label, path)
    if not os.path.isdir(induk_real):
        raise SafeIOError(f"{label}: directory goal no "
                          f"({_short(induk_teks)})")
    dir_fd = _open_dir_chain(induk_real, label)
    try:
        _write_in_dir_fd(
            dir_fd, nama, data, label, path,
            tolak_target_ada=_tolak_target_ada(
                induk_teks, label, induk_symlink_tepercaya))
    finally:
        os.close(dir_fd)


def _encode_text(text, label):
    try:
        return _cek_text(text, label).encode("utf-8")
    except UnicodeEncodeError:
        raise SafeIOError(f"{label}: text load surrogate lone "
                          "(not UTF-8 valid)")


def write_regular_text(path, text, label="keluaran",
                       induk_symlink_tepercaya=False):
    write_regular_bytes(path, _encode_text(text, label), label,
                        induk_symlink_tepercaya=induk_symlink_tepercaya)


def append_regular_text(path, text, label="log",
                        induk_symlink_tepercaya=False):
    """Append only to file regular not symlink/hardlink (P57).

    Log that already exists in back parent symlink non-system rejected
    except parent_symlink_trusted=True (outdir/log dipin operator
    itself, append repeatedly valid; C2). Log new through parent symlink
    always may made."""
    path = _path_text(path, label)
    _check_path(path, label)
    data = _encode_text(text, label)
    induk_teks, nama = _split_parent_name(path, label)
    induk_real = os.path.realpath(induk_teks)
    _check_realpath_system(induk_real, label, path)
    dir_fd = _open_dir_chain(induk_real, label)
    try:
        # B1 kereta + C2: append to log that Already EXISTS in back parent
        # symlink non-system rejected (korban in directory goal
        # not ditambahi) except caller state parent that
        # dipin operator (parent_symlink_trusted=True); make log
        # new through parent symlink remain valid like W3 at write.
        if _tolak_target_ada(induk_teks, label,
                             induk_symlink_tepercaya):
            try:
                os.stat(nama, dir_fd=dir_fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            except OSError as exc:
                raise SafeIOError(
                    f"{label} cannot checked "
                    f"({_short(path)}): {exc.strerror or exc}")
            else:
                raise SafeIOError(
                    f"{label}: directory parent symlink rejected for "
                    f"target that already exists ({_short(path)})")
        flags = (os.O_WRONLY | os.O_APPEND | os.O_CREAT
                 | _O_NOFOLLOW | _O_NONBLOCK | _O_CLOEXEC)
        if _tolak_target_ada(induk_teks, label,
                             induk_symlink_tepercaya):
            # Close lomba stat->open: file korban that appear
            # after stat above remain rejected atomik by O_EXCL,
            # not ditambahi.
            flags |= os.O_EXCL
        try:
            fd = os.open(nama, flags, 0o644, dir_fd=dir_fd)
        except OSError as exc:
            raise SafeIOError(f"{label} cannot is opened "
                              f"({_short(path)}): {exc.strerror or exc}")
        try:
            try:
                info = os.fstat(fd)
            except OSError as exc:
                raise SafeIOError(f"{label} cannot checked "
                                  f"({_short(path)}): "
                                  f"{exc.strerror or exc}")
            if not stat_mod.S_ISREG(info.st_mode):
                raise SafeIOError(f"{label}: target not file "
                                  f"regular ({_short(path)})")
            if info.st_nlink > 1:
                raise SafeIOError(f"{label}: target hardlink rejected "
                                  f"({_short(path)})")
            try:
                while data:
                    data = data[os.write(fd, data):]
            except OSError as exc:
                raise SafeIOError(f"{label} cannot written "
                                  f"({_short(path)}): "
                                  f"{exc.strerror or exc}")
        finally:
            os.close(fd)
    finally:
        os.close(dir_fd)


class _DuplicateKey(Exception):
    pass


class _BadConstant(Exception):
    pass


class _BadNumber(Exception):
    pass


def _object_no_duplicates(pairs):
    obj = {}
    seen_nfc = {}
    for key, value in pairs:
        if key in obj:
            raise _DuplicateKey(key)
        nfc = unicodedata.normalize("NFC", key)
        if nfc in seen_nfc:
            raise _DuplicateKey(key)
        seen_nfc[nfc] = key
        obj[key] = value
    return obj


def _reject_constant(name):
    raise _BadConstant(name)


def _parse_int_strict(text):
    digits = text[1:] if text[:1] in "+-" else text
    if len(digits) > MAX_INT_DIGITS:
        raise _BadNumber(f"integer exceed {MAX_INT_DIGITS} digit")
    value = int(text)
    if not I64_MIN <= value <= I64_MAX:
        raise _BadNumber("integer outside range i64")
    return value


def _parse_float_strict(text):
    # Cap kereta parser-three: float valid from produsen JSON which also
    # far below 64 character; that more long is input
    # not trusted that rejected clean, not in-parse.
    if len(text) > 64:
        raise _BadNumber("float too long")
    value = float(text)
    if not math.isfinite(value):
        raise _BadNumber("float not until")
    return value


def _check_depth(text, label):
    depth = 0
    in_string = escaped = False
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
                raise SafeIOError(f"{label}: nesting JSON exceed "
                                  f"{MAX_JSON_DEPTH} level")
        elif ch in "]}":
            depth = max(0, depth - 1)


def _check_strings(obj, label):
    stack = [obj]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            if "\x00" in item:
                raise SafeIOError(f"{label}: string load null byte")
            if any(0xD800 <= ord(c) <= 0xDFFF for c in item):
                raise SafeIOError(f"{label}: string load surrogate "
                                  "lone (not UTF-8 valid)")
        elif isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


def parse_json_strict(data, max_bytes, label="JSON"):
    """Parse JSON (bytes/str) strict; error always SafeIOError (P58)."""
    _cek_cap(max_bytes, label)
    if isinstance(data, (bytes, bytearray, memoryview)):
        try:
            data = bytes(data)
        except ValueError:
            raise SafeIOError(f"{label}: data memoryview already "
                              "di-release")
        if len(data) > max_bytes:
            raise SafeIOError(f"{label} exceed limit {max_bytes} byte")
        try:
            text = bytes(data).decode("utf-8")
        except UnicodeDecodeError:
            raise SafeIOError(f"{label} not UTF-8 valid")
    elif isinstance(data, str):
        text = data
        if len(text.encode("utf-8", "surrogatepass")) > max_bytes:
            raise SafeIOError(f"{label} exceed limit {max_bytes} byte")
    else:
        raise SafeIOError(f"{label}: data JSON must bytes/str, not "
                          f"{type(data).__name__}")
    if text.startswith("\ufeff"):
        raise SafeIOError(f"{label}: BOM rejected")
    _check_depth(text, label)
    try:
        parsed = json.loads(text,
                            object_pairs_hook=_object_no_duplicates,
                            parse_constant=_reject_constant,
                            parse_int=_parse_int_strict,
                            parse_float=_parse_float_strict)
    except _DuplicateKey as exc:
        raise SafeIOError(f"{label}: key JSON duplicate: "
                          f"{_short(exc.args[0])}")
    except _BadConstant as exc:
        raise SafeIOError(f"{label}: constant JSON not valid: "
                          f"{exc.args[0]}")
    except _BadNumber as exc:
        raise SafeIOError(f"{label}: number not valid: {exc.args[0]}")
    except RecursionError:
        raise SafeIOError(f"{label}: nesting JSON too in")
    except ValueError as exc:
        raise SafeIOError(f"{label} broken: JSON not ter-parse ({exc})")
    _check_strings(parsed, label)
    return parsed


def parse_json_object_strict(data, max_bytes, label="JSON"):
    """parse_json_strict + object must in level on (P58/J11)."""
    parsed = parse_json_strict(data, max_bytes, label)
    if not isinstance(parsed, dict):
        raise SafeIOError(f"{label}: level on must object JSON, "
                          f"not {type(parsed).__name__}")
    return parsed


def self_test():
    checks = []

    def check(name, cond):
        if not cond:
            raise AssertionError(name)
        checks.append(name)

    def rejects(name, fn):
        try:
            fn()
        except SafeIOError:
            checks.append(name)
            return
        raise AssertionError(f"should rejected: {name}")

    with tempfile.TemporaryDirectory() as d:
        root = Path(d) / "root"; root.mkdir()
        luar = Path(d) / "luar"; luar.mkdir()
        f = root / "a.txt"
        write_regular_text(f, "isi\n")
        check("write+read regular", read_regular_text(f, 100) == "isi\n")
        write_regular_text(f, "isi2\n")
        check("timpa regular", read_regular_text(f, 100) == "isi2\n")
        rejects("cap size", lambda: read_regular_bytes(f, 2))
        rejects("hilang", lambda: read_regular_bytes(root / "x", 10))
        rejects("directory read", lambda: read_regular_bytes(root, 10))
        rejects("devzero", lambda: read_regular_bytes("/dev/zero", 10))
        rejects("proc directly",
                lambda: read_regular_bytes("/proc/self/environ", 100000))
        (luar / "rahasia.txt").write_text("RAHASIA\n", encoding="utf-8")
        os.symlink(luar / "rahasia.txt", root / "link-keluar.txt")
        os.symlink("/proc/self/environ", root / "link-proc.txt")
        os.symlink(luar, root / "linkdir")
        rejects("K3 symlink exit read pin",
                lambda: read_regular_bytes(root / "link-keluar.txt", 100))
        rejects("K5 symlink proc read pin",
                lambda: read_regular_bytes(root / "link-proc.txt", 100000))
        # Residual recorded: read pin Without root follow symlink
        # parent non-system (path dipin gate); kurungan must root=.
        check("linkdir read pin without root = residual",
              read_regular_text(root / "linkdir" / "rahasia.txt", 100)
              == "RAHASIA\n")
        rejects("linkdir read with root rejected",
                lambda: read_regular_bytes(
                    root / "linkdir" / "rahasia.txt", 100, root=root))
        if hasattr(os, "mkfifo"):
            fifo = root / "fifo"
            os.mkfifo(fifo)
            rejects("fifo read", lambda: read_regular_bytes(fifo, 10))
            rejects("fifo write", lambda: write_regular_text(fifo, "x"))
            rejects("P56 fifo", lambda: read_under_root(root, "fifo", 10))
        victim = root / "victim.txt"
        victim.write_text("korban\n", encoding="utf-8")
        link = root / "link.txt"
        link.symlink_to(victim)
        rejects("symlink write", lambda: write_regular_text(link, "x"))
        check("victim symlink intact",
              victim.read_text(encoding="utf-8") == "korban\n")
        hard = root / "hard.txt"
        os.link(victim, hard)
        rejects("hardlink write", lambda: write_regular_text(hard, "x"))
        rejects("P56 hardlink read",
                lambda: read_under_root(root, "hard.txt", 100))
        check("victim hardlink intact",
              victim.read_text(encoding="utf-8") == "korban\n")
        rejects("hardlink read pin",
                lambda: read_regular_bytes(hard, 100))
        rejects("parent missing",
                lambda: write_regular_text(root / "no" / "x.txt", "x"))
        # W3: parent symlink valid now way (realpath basis), goal
        # equal to follow symlink explicitly.
        vdir = root / "vdir"; vdir.mkdir()
        os.symlink(vdir, root / "outdir")
        write_regular_text(root / "outdir" / "packet.txt", "BARU\n")
        check("W3 parent symlink valid written in goal real",
              (vdir / "packet.txt").read_text(encoding="utf-8") == "BARU\n")
        # B1 kereta: overwrite target that Already EXISTS through parent
        # symlink non-system rejected, korban in goal real intact.
        rejects("B1 parent symlink target exists rejected",
                lambda: write_regular_text(
                    root / "outdir" / "packet.txt", "x"))
        check("B1 victim parent intact",
              (vdir / "packet.txt").read_text(encoding="utf-8")
              == "BARU\n")
        # P56 kurungan root
        check("P56 read ok",
              read_under_root_text(root, "a.txt", 100) == "isi2\n")
        (root / "sub").mkdir()
        write_under_root(root, "sub/b.txt", b"sub\n")
        check("P57 write+read sub",
              read_under_root_text(root, "sub/b.txt", 100) == "sub\n")
        rejects("P56 symlink exit",
                lambda: read_under_root(root, "link-keluar.txt", 100))
        rejects("P56 linkdir",
                lambda: read_under_root(root, "linkdir/rahasia.txt", 100))
        rejects("P56 dotdot",
                lambda: read_under_root(root, "../luar/rahasia.txt", 100))
        rejects("P56 absolute",
                lambda: read_under_root(root, "/proc/self/environ", 100))
        rejects("P56 component point",
                lambda: read_under_root(root, "./a.txt", 100))
        rejects("P57 linkdir write",
                lambda: write_under_root(root, "linkdir/jahat.txt", b"x"))
        check("P57 evil not outside", not (luar / "jahat.txt").exists())
        rejects("P57 dotdot write",
                lambda: write_under_root(root, "../luar/jahat.txt", b"x"))
        rejects("P57 target symlink",
                lambda: write_under_root(root, "link.txt", b"x"))
        # append log
        log = root / "runs.jsonl"
        append_regular_text(log, "{}\n")
        append_regular_text(log, "{}\n")
        check("append log regular",
              log.read_text(encoding="utf-8") == "{}\n{}\n")
        os.symlink(victim, root / "log-link.jsonl")
        rejects("append symlink",
                lambda: append_regular_text(root / "log-link.jsonl", "x\n"))
        rejects("append hardlink",
                lambda: append_regular_text(hard, "x\n"))
        # B1 kereta at append: log new through parent symlink valid,
        # append next to log that already exists rejected.
        append_regular_text(root / "outdir" / "log-baru.jsonl", "{}\n")
        check("B1 append log new through parent symlink valid",
              (vdir / "log-baru.jsonl").read_text(encoding="utf-8")
              == "{}\n")
        rejects("B1 append log exists through parent symlink rejected",
                lambda: append_regular_text(
                    root / "outdir" / "log-baru.jsonl", "{}\n"))
        check("B1 log korban intact",
              (vdir / "log-baru.jsonl").read_text(encoding="utf-8")
              == "{}\n")
        # C2: outdir symlink dipin operator -> append repeatedly valid
        # only with opt-in explicit; without opt-in remain rejected
        # (above), opt-in not bool fail-closed, and opt-in not
        # melonggarkan symlink file final.
        append_regular_text(root / "outdir" / "log-baru.jsonl", "{}\n",
                            induk_symlink_tepercaya=True)
        append_regular_text(root / "outdir" / "log-baru.jsonl", "{}\n",
                            induk_symlink_tepercaya=True)
        check("C2 append repeatedly operator opt-in valid",
              (vdir / "log-baru.jsonl").read_text(encoding="utf-8")
              == "{}\n{}\n{}\n")
        write_regular_text(root / "outdir" / "packet.txt", "OP\n",
                           induk_symlink_tepercaya=True)
        check("C2 write repeat operator opt-in valid",
              (vdir / "packet.txt").read_text(encoding="utf-8") == "OP\n")
        rejects("C2 opt-in not bool rejected",
                lambda: append_regular_text(
                    root / "outdir" / "log-baru.jsonl", "x\n",
                    induk_symlink_tepercaya="ya"))
        check("C2 alias firmlink macOS not symlink tanam",
              _kanon_alias_sistem("/System/Volumes/Data/Users/op/log")
              == _kanon_alias_sistem("/Users/op/log")
              and _kanon_alias_sistem("/private/tmp/x")
              == _kanon_alias_sistem("/tmp/x"))
        rejects("C2 opt-in symlink final remain rejected",
                lambda: append_regular_text(
                    root / "log-link.jsonl", "x\n",
                    induk_symlink_tepercaya=True))
    check("json valid", parse_json_strict(b'{"a": [1, 2.5, "x"]}', 100)
          == {"a": [1, 2.5, "x"]})
    rejects("dup key", lambda: parse_json_strict(
        b'{"success": false, "success": true}', 100))
    rejects("dup key nested", lambda: parse_json_strict(
        b'{"c": {"missing": ["a"], "missing": []}}', 100))
    rejects("dup key escape", lambda: parse_json_strict(
        b'{"a": 1, "\\u0061": 2}', 100))
    rejects("J10 key NFC/NFD", lambda: parse_json_strict(
        '{"caf\\u00e9": 1, "cafe\\u0301": 2}'.encode(), 100))
    check("key NFC single valid", parse_json_strict(
        '{"caf\\u00e9": 1}'.encode(), 100) == {"café": 1})
    rejects("NaN", lambda: parse_json_strict(b'{"a": NaN}', 100))
    rejects("Infinity", lambda: parse_json_strict(b'{"a": Infinity}', 100))
    rejects("int giant", lambda: parse_json_strict(
        b'{"a": ' + b"9" * 10000 + b"}", 100000))
    rejects("J5 int above i64", lambda: parse_json_strict(
        b'{"a": 9999999999999999999}', 100))
    rejects("J5 int below i64", lambda: parse_json_strict(
        b'{"a": -9999999999999999999}', 100))
    check("i64 max valid", parse_json_strict(
        b'{"a": 9223372036854775807}', 100)["a"] == I64_MAX)
    check("i64 min valid", parse_json_strict(
        b'{"a": -9223372036854775808}', 100)["a"] == I64_MIN)
    rejects("float overflow", lambda: parse_json_strict(
        b'{"a": 1e9999}', 100))
    rejects("float too long (kereta)", lambda: parse_json_strict(
        b'{"a": 1.' + b"0" * 100 + b"}", 1000))
    check("float normal valid", parse_json_strict(
        b'{"a": 0.123456789012345678}', 100)["a"]
        == 0.123456789012345678)
    check("float exact 64 char valid", parse_json_strict(
        b'{"a": 0.' + b"1" * 62 + b"}", 1000)["a"] > 0)
    rejects("float 65 char rejected", lambda: parse_json_strict(
        b'{"a": 0.' + b"1" * 63 + b"}", 1000))
    rejects("nesting in", lambda: parse_json_strict(
        b"[" * 100000 + b"]" * 100000, 1000000))
    rejects("null raw", lambda: parse_json_strict(b'{"a": "x\x00y"}', 100))
    rejects("null escape", lambda: parse_json_strict(
        b'{"a": "x\\u0000y"}', 100))
    rejects("surrogate", lambda: parse_json_strict(b'{"a": "\\ud800"}', 100))
    rejects("BOM", lambda: parse_json_strict(b'\xef\xbb\xbf{"a": 1}', 100))
    rejects("cap json", lambda: parse_json_strict(b'{"a": 1}', 2))
    check("J11 list remain valid in parse_json_strict",
          parse_json_strict(b"[1, 2]", 100) == [1, 2])
    rejects("P58 object list", lambda: parse_json_object_strict(
        b"[1, 2]", 100))
    check("P58 object dict", parse_json_object_strict(
        b'{"a": 1}', 100) == {"a": 1})
    rejects("B3 json None", lambda: parse_json_strict(None, 100))
    rejects("B3 json cap str", lambda: parse_json_strict(b"{}", "100"))
    rejects("B3 write str",
            lambda: write_regular_bytes("x.txt", "teks"))
    print(f"self-test: OK (safe_io: {len(checks)} inspection)")
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv[1:]:
        raise SystemExit(self_test())
    print(__doc__)
