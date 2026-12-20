#!/usr/bin/env python3
"""I/O berkas + JSON ketat bersama untuk CLI judge-harness (P56-P58).

Primitif fail-closed fd-based; validasi path-string saja tidak cukup
karena stat/open/replace masing-masing me-resolve ulang path (lomba
tukar komponen, symlink keluar root, /proc terlihat reguler):

- read_under_root(root, rel): baca TERKURUNG di root. Root di-realpath
  sekali (basis tepercaya dari gate), lalu tiap komponen rel dibuka
  berantai dir_fd + O_NOFOLLOW|O_DIRECTORY, berkas akhir
  O_NOFOLLOW|O_NONBLOCK + fstat reguler + cap + st_nlink==1.
  Symlink keluar root, "..", path absolut, FIFO, dan hardlink
  ditolak. Mutasi in-place selama baca terdeteksi (fstat berubah
  atau dua lintasan baca berbeda).
- read_regular_bytes(path): HANYA untuk path yang dipin gate
  (rubrik/konfig). Komponen induk di-realpath sekali lalu dibuka
  berantai dir_fd O_NOFOLLOW (induk symlink sah seperti /tmp macOS
  tetap jalan karena yang dibuka rantai realpath-nya; tukar komponen
  menjadi symlink sesudah itu ditolak), berkas akhir O_NOFOLLOW,
  realpath akhir di bawah /proc,/dev,/sys ditolak. Ini BUKAN
  pengurungan root: pemanggil yang butuh kurungan pakai
  read_under_root.
- write_under_root(root, rel, data) / write_regular_bytes(path, data):
  temp O_CREAT|O_EXCL 0o600 di direktori induk yang sudah dibuka
  sebagai fd, fsync, cek ulang target (symlink/hardlink/non-reguler
  ditolak), os.replace(src_dir_fd=, dst_dir_fd=). Induk yang ditukar
  menjadi symlink sesudah cek tidak mengalihkan tulisan. Gabungan
  dengan kereta parser-tiga (EGM B1): induk symlink non-sistem hanya
  sah untuk target BARU (W3, mis. outdir symlink operator); menimpa
  berkas yang SUDAH ADA lewat induk symlink ditolak, supaya symlink
  direktori yang ditanam tidak menimpa korban di direktori tujuan.
  Alias sistem /tmp->/private/tmp dan /var->/private/var (macOS)
  dikecualikan. Append sama: log yang sudah ada di balik induk
  symlink non-sistem ditolak, log baru boleh dibuat.
  Keputusan lane C2 (pola append): append berulang operator ke log
  yang sudah ada di balik outdir symlink SAH dan append korban lewat
  symlink tanam TIDAK bisa dibedakan dari path/keadaan berkas saja
  (operasi mekanisnya identik), jadi kepercayaan tidak ditebak dari
  heuristik (owner/mtime/format isi — semua bisa dipalsukan proses
  se-uid). Pemanggil yang path-nya dipin operator sendiri (flag CLI/
  konfig tepercaya, mis. --log/--out operator) menyatakan itu
  eksplisit lewat induk_symlink_tepercaya=True pada
  write_regular_bytes/text dan append_regular_text; hanya itu yang
  mengizinkan target yang sudah ada di balik induk symlink.
  Default False = tolak. JANGAN teruskan True untuk path yang
  diturunkan dari pohon/kanvas tak tepercaya. Opt-in tidak melonggarkan
  cek lain: symlink/hardlink/non-reguler pada berkas akhir dan
  prefix /proc,/dev,/sys tetap ditolak.
- parse_json_strict: kunci duplikat (termasuk escape ekuivalen dan
  tabrakan sesudah normalisasi NFC), NaN/Infinity, integer di luar
  rentang i64 (paritas Rust), float tak-hingga atau lebih dari 64
  karakter (cap kereta parser-tiga), nesting dalam, surrogate lone,
  null byte, BOM ditolak. parse_json_object_strict mewajibkan objek
  di tingkat atas.
- API pemanggil kereta parser-tiga (build_packet, claim, monitor,
  parse_verdict, dll.) tersedia dengan tanda tangan yang sama:
  SafeIOError, read_regular_bytes/text(path, max_bytes, label),
  write_regular_bytes/text(path, data/text, label),
  append_regular_text(path, text, label), parse_json_strict(data,
  max_bytes, label). Semantik live yang lebih ketat berlaku untuk
  semuanya: symlink akhir dan hardlink pada BACA juga ditolak
  (kereta dulu mengikuti symlink baca), bukan hanya pada tulis.

Semua galat SafeIOError (subclass ValueError).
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
        raise SafeIOError(f"{label}: max_bytes harus int >= 0: "
                          f"{_short(max_bytes)!r}")
    try:
        max_bytes = int(max_bytes)
    except Exception:
        raise SafeIOError(f"{label}: max_bytes harus int >= 0")
    if max_bytes < 0:
        raise SafeIOError(f"{label}: max_bytes harus int >= 0: "
                          f"{_short(max_bytes)!r}")
    return max_bytes


def _cek_bytes(data, label):
    if isinstance(data, (bytes, bytearray, memoryview)):
        try:
            return bytes(data)
        except ValueError:
            raise SafeIOError(f"{label}: data memoryview sudah "
                              "di-release")
    raise SafeIOError(f"{label}: data harus bytes, bukan "
                      f"{type(data).__name__}")


def _cek_text(text, label):
    if not isinstance(text, str):
        raise SafeIOError(f"{label}: teks harus str, bukan "
                          f"{type(text).__name__}")
    return "".join(text)


def _abspath(path, label):
    try:
        return os.path.abspath(_path_text(path, label))
    except OSError as exc:
        raise SafeIOError(f"{label}: cwd tidak tersedia untuk path "
                          f"relatif ({_short(path)}): "
                          f"{exc.strerror or exc}")


def _split_parent_name(path, label):
    """(induk_teks, nama) tanpa normalisasi leksikal '..' (EGM B4):
    induk di-realpath fisik oleh pemanggil, jadi linkdir/../x
    me-resolve seperti POSIX, bukan saling meniadakan leksikal."""
    text = _path_text(path, label)
    if text.endswith("/") and text != "/":
        raise SafeIOError(f"{label}: path berakhiran '/' ditolak: "
                          f"{_short(path)!r}")
    induk, nama = os.path.split(text)
    if nama in ("", ".", ".."):
        raise SafeIOError(f"{label}: nama berkas tidak sah: "
                          f"{_short(path)!r}")
    return induk or ".", nama


def _path_text(path, label):
    if not isinstance(path, (str, os.PathLike)):
        raise SafeIOError(f"{label}: path harus str/PathLike, bukan "
                          f"{type(path).__name__}")
    try:
        text = os.fspath(path)
    except Exception:
        raise SafeIOError(f"{label}: __fspath__ harus str/bytes")
    if not isinstance(text, str):
        raise SafeIOError(f"{label}: path harus str, bukan bytes")
    text = "".join(text)  # snapshot str polos, lepas subclass jahat
    if any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise SafeIOError(f"{label}: path memuat surrogate lone")
    return text


def _check_path(path, label):
    if _path_text(path, label) == "":
        raise SafeIOError(f"{label}: path kosong ditolak")
    if "\x00" in _path_text(path, label):
        raise SafeIOError(f"{label}: path memuat null byte: {_short(path)!r}")
    absolute = _abspath(path, label)
    if any(absolute == p or absolute.startswith(p + "/")
           for p in _SYSTEM_PREFIXES):
        raise SafeIOError(f"{label}: path sistem/spesial ditolak: "
                          f"{_short(path)!r}")


def _kanon_alias_sistem(text):
    """Samakan alias symlink sistem macOS (/tmp, /var, /etc di bawah
    /private) supaya perbandingan leksikal-vs-real tidak menganggap
    alias sistem sebagai symlink tanam."""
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
    """True bila direktori induk dicapai lewat symlink non-sistem:
    realpath induk berbeda dari abspath leksikalnya (di luar alias
    sistem). Dipakai guard B1 pada tulis/append target yang sudah
    ada; target baru tetap sah (W3)."""
    leksikal = _abspath(induk_teks, label)
    real = os.path.realpath(induk_teks)
    return _kanon_alias_sistem(leksikal) != _kanon_alias_sistem(real)


def _tolak_target_ada(induk_teks, label, induk_symlink_tepercaya):
    """B1+C2: True bila target yang sudah ada di balik induk symlink
    non-sistem harus ditolak. Opt-in tepercaya wajib bool persis;
    nilai truthy lain (mis. string konfig) fail-closed ditolak."""
    if type(induk_symlink_tepercaya) is not bool:
        raise SafeIOError(
            f"{label}: induk_symlink_tepercaya harus bool, bukan "
            f"{type(induk_symlink_tepercaya).__name__}")
    return (not induk_symlink_tepercaya
            and _induk_symlink_non_sistem(induk_teks, label))


def _check_realpath_system(real, label, path):
    if any(real == p or real.startswith(p + "/")
           for p in _SYSTEM_PREFIXES):
        raise SafeIOError(f"{label}: target sistem/spesial ditolak: "
                          f"{_short(path)!r}")


def _open_dir_chain(absolute_dir, label):
    """Buka direktori absolut komponen demi komponen dir_fd+O_NOFOLLOW.

    absolute_dir wajib sudah realpath (tanpa symlink sah); komponen
    yang ditukar menjadi symlink sesudah realpath ditolak ELOOP."""
    try:
        fd = os.open("/", os.O_RDONLY | _O_DIRECTORY | _O_CLOEXEC)
    except OSError as exc:
        raise SafeIOError(f"{label}: direktori tidak bisa dibuka aman "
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
        raise SafeIOError(f"{label}: direktori tidak bisa dibuka aman "
                          f"({_short(absolute_dir)}): "
                          f"{exc.strerror or exc}")
    return fd


def _read_fd_capped(fd, max_bytes, label, path, tolak_hardlink=False):
    """Baca fd reguler <=cap; deteksi mutasi selama baca (K6b)."""
    def snapshot(info):
        return (info.st_ino, info.st_size, info.st_mtime_ns,
                info.st_ctime_ns, info.st_nlink)

    try:
        before = os.fstat(fd)
        if not stat_mod.S_ISREG(before.st_mode):
            raise SafeIOError(f"{label} bukan berkas reguler "
                              f"({_short(path)}): FIFO/device/socket/"
                              "direktori ditolak")
        if tolak_hardlink and before.st_nlink > 1:
            raise SafeIOError(f"{label}: hardlink ditolak "
                              f"({_short(path)})")
        if before.st_size > max_bytes:
            raise SafeIOError(f"{label} melebihi batas {max_bytes} "
                              f"byte (ukuran {before.st_size})")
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
                raise SafeIOError(f"{label} melebihi batas "
                                  f"{max_bytes} byte")
            passes.append(b"".join(chunks))
        after = os.fstat(fd)
    except SafeIOError:
        raise
    except OSError as exc:
        raise SafeIOError(f"{label} tidak bisa dibaca "
                          f"({_short(path)}): {exc.strerror or exc}")
    if snapshot(before) != snapshot(after) or passes[0] != passes[1]:
        raise SafeIOError(f"{label} berubah selama dibaca "
                          f"({_short(path)}): mutasi bersamaan ditolak")
    return passes[0]


def read_regular_bytes(path, max_bytes, label="berkas", root=None):
    """Baca berkas reguler <=max_bytes dari path pin gate (P56).

    Symlink akhir ditolak (O_NOFOLLOW); realpath di bawah
    /proc,/dev,/sys ditolak walau dicapai lewat symlink induk.
    Bila root diberikan, bacaan dikurung ke root itu (read_under_root)
    dan symlink induk ke luar root ikut ditolak."""
    path = _path_text(path, label)
    _check_path(path, label)
    _cek_cap(max_bytes, label)
    if root is not None:
        root = _path_text(root, label)
        _teks = _path_text(path, label)
        if _teks.endswith("/") or ".." in _teks.split("/") \
                or "." in _teks.split("/"):
            raise SafeIOError(f"{label}: komponen '.'/'..'/trailing "
                              f"slash ditolak dengan root=: "
                              f"{_short(path)!r}")
        rel = os.path.relpath(
            _kanon_alias_sistem(_abspath(path, label)),
            _kanon_alias_sistem(_abspath(root, label)))
        return read_under_root(root, rel, max_bytes, label)
    real = os.path.realpath(_path_text(path, label))
    _check_realpath_system(real, label, path)
    # Nama akhir dari path ASLI: symlink akhir harus ditolak, jadi
    # buka nama asli di induk realpath-nya, bukan nama realpath.
    induk_teks, nama = _split_parent_name(path, label)
    induk_asli_real = os.path.realpath(induk_teks)
    _check_realpath_system(induk_asli_real, label, path)
    dir_fd = _open_dir_chain(induk_asli_real, label)
    try:
        try:
            fd = os.open(nama, os.O_RDONLY | _O_NONBLOCK
                         | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=dir_fd)
        except OSError as exc:
            raise SafeIOError(f"{label} tidak bisa dibaca "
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
        raise SafeIOError(f"{label} bukan UTF-8 sah ({_short(path)})")


def _rel_parts(rel, label):
    text = _path_text(rel, label)
    if text == "":
        raise SafeIOError(f"{label}: path relatif kosong ditolak")
    if "\x00" in text:
        raise SafeIOError(f"{label}: path memuat null byte")
    if os.path.isabs(text):
        raise SafeIOError(f"{label}: path absolut ditolak di bawah "
                          f"root: {_short(text)!r}")
    parts = text.split("/")
    for part in parts:
        if part in ("", ".", ".."):
            raise SafeIOError(f"{label}: komponen path tidak sah "
                              f"{part!r} di {_short(text)!r}")
    return parts


def _open_root(root, label):
    _check_path(root, label)
    real = os.path.realpath(_path_text(root, label))
    _check_realpath_system(real, label, root)
    return _open_dir_chain(real, label)


def _open_parent_under_root(root, rel, label):
    """(parent_fd, nama_akhir); rantai rel dibuka O_NOFOLLOW."""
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
        raise SafeIOError(f"{label}: path di bawah root tidak bisa "
                          f"dibuka aman ({_short(rel)}): "
                          f"{exc.strerror or exc}")
    return fd, parts[-1]


def read_under_root(root, rel, max_bytes, label="berkas"):
    """Baca berkas reguler terkurung di root (P56, fd-based)."""
    _cek_cap(max_bytes, label)
    root = _path_text(root, label)
    dir_fd, name = _open_parent_under_root(root, rel, label)
    try:
        try:
            fd = os.open(name, os.O_RDONLY | _O_NONBLOCK
                         | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=dir_fd)
        except OSError as exc:
            raise SafeIOError(f"{label} tidak bisa dibaca di bawah "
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
        raise SafeIOError(f"{label} bukan UTF-8 sah ({_short(rel)})")


def _check_target_fd(dir_fd, name, label, path):
    try:
        info = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise SafeIOError(f"{label} tidak bisa diperiksa "
                          f"({_short(path)}): {exc.strerror or exc}")
    if stat_mod.S_ISLNK(info.st_mode):
        raise SafeIOError(f"{label}: target symlink ditolak "
                          f"({_short(path)})")
    if not stat_mod.S_ISREG(info.st_mode):
        raise SafeIOError(f"{label}: target bukan berkas reguler "
                          f"({_short(path)}): FIFO/device/socket/"
                          "direktori ditolak")
    if info.st_nlink > 1:
        raise SafeIOError(f"{label}: target hardlink ditolak "
                          f"({_short(path)})")


def _write_in_dir_fd(dir_fd, name, data, label, path,
                     tolak_target_ada=False):
    # tolak_target_ada (B1 kereta): induk dicapai lewat symlink
    # non-sistem, jadi target yang sudah ada adalah berkas di
    # direktori tujuan symlink — menimpanya ditolak, baik target itu
    # sudah ada sejak awal maupun muncul sebelum replace.
    if tolak_target_ada:
        try:
            os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        except OSError as exc:
            raise SafeIOError(f"{label} tidak bisa diperiksa "
                              f"({_short(path)}): {exc.strerror or exc}")
        else:
            raise SafeIOError(f"{label}: direktori induk symlink "
                              f"ditolak untuk target yang sudah ada "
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
            raise SafeIOError(f"{label} tidak bisa ditulis "
                              f"({_short(path)}): "
                              f"{exc.strerror or exc}")
    if fd is None:
        raise SafeIOError(f"{label}: tidak bisa membuat berkas "
                          "sementara unik")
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
                    f"{label} tidak bisa diperiksa "
                    f"({_short(path)}): {exc.strerror or exc}")
            else:
                raise SafeIOError(
                    f"{label}: direktori induk symlink ditolak untuk "
                    f"target yang sudah ada ({_short(path)})")
        _check_target_fd(dir_fd, name, label, path)
        os.replace(tmp, name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
        tmp = None
        try:
            os.fsync(dir_fd)
        except OSError:
            pass  # berkas sudah terganti; fsync direktori best-effort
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
        raise SafeIOError(f"{label} tidak bisa ditulis "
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
    """Tulis atomik terkurung di root (P57, dir_fd)."""
    data = _cek_bytes(data, label)
    root = _path_text(root, label)
    dir_fd, name = _open_parent_under_root(root, rel, label)
    try:
        _write_in_dir_fd(dir_fd, name, data, label, rel)
    finally:
        os.close(dir_fd)


def write_regular_bytes(path, data, label="keluaran",
                        induk_symlink_tepercaya=False):
    """Tulis atomik ke path pin gate; induk symlink sah jalan (P57).

    Induk di-realpath sekali (basis tepercaya), rantai realpath
    dibuka dir_fd O_NOFOLLOW, temp+replace di fd itu: induk yang
    ditukar menjadi symlink sesudah realpath ditolak, bukan diikuti.
    Target yang sudah ada di balik induk symlink non-sistem ditolak
    kecuali induk_symlink_tepercaya=True (path dipin operator; C2)."""
    path = _path_text(path, label)
    _check_path(path, label)
    data = _cek_bytes(data, label)
    induk_teks, nama = _split_parent_name(path, label)
    induk_real = os.path.realpath(induk_teks)
    _check_realpath_system(induk_real, label, path)
    if not os.path.isdir(induk_real):
        raise SafeIOError(f"{label}: direktori tujuan tidak ada "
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
        raise SafeIOError(f"{label}: teks memuat surrogate lone "
                          "(bukan UTF-8 sah)")


def write_regular_text(path, text, label="keluaran",
                       induk_symlink_tepercaya=False):
    write_regular_bytes(path, _encode_text(text, label), label,
                        induk_symlink_tepercaya=induk_symlink_tepercaya)


def append_regular_text(path, text, label="log",
                        induk_symlink_tepercaya=False):
    """Append hanya ke berkas reguler bukan symlink/hardlink (P57).

    Log yang sudah ada di balik induk symlink non-sistem ditolak
    kecuali induk_symlink_tepercaya=True (outdir/log dipin operator
    sendiri, append berulang sah; C2). Log baru lewat induk symlink
    selalu boleh dibuat."""
    path = _path_text(path, label)
    _check_path(path, label)
    data = _encode_text(text, label)
    induk_teks, nama = _split_parent_name(path, label)
    induk_real = os.path.realpath(induk_teks)
    _check_realpath_system(induk_real, label, path)
    dir_fd = _open_dir_chain(induk_real, label)
    try:
        # B1 kereta + C2: append ke log yang SUDAH ADA di balik induk
        # symlink non-sistem ditolak (korban di direktori tujuan
        # tidak ditambahi) kecuali pemanggil menyatakan induk itu
        # dipin operator (induk_symlink_tepercaya=True); membuat log
        # baru lewat induk symlink tetap sah seperti W3 pada tulis.
        if _tolak_target_ada(induk_teks, label,
                             induk_symlink_tepercaya):
            try:
                os.stat(nama, dir_fd=dir_fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            except OSError as exc:
                raise SafeIOError(
                    f"{label} tidak bisa diperiksa "
                    f"({_short(path)}): {exc.strerror or exc}")
            else:
                raise SafeIOError(
                    f"{label}: direktori induk symlink ditolak untuk "
                    f"target yang sudah ada ({_short(path)})")
        flags = (os.O_WRONLY | os.O_APPEND | os.O_CREAT
                 | _O_NOFOLLOW | _O_NONBLOCK | _O_CLOEXEC)
        if _tolak_target_ada(induk_teks, label,
                             induk_symlink_tepercaya):
            # Tutup lomba stat->open: berkas korban yang muncul
            # sesudah stat di atas tetap ditolak atomik oleh O_EXCL,
            # bukan ditambahi.
            flags |= os.O_EXCL
        try:
            fd = os.open(nama, flags, 0o644, dir_fd=dir_fd)
        except OSError as exc:
            raise SafeIOError(f"{label} tidak bisa dibuka "
                              f"({_short(path)}): {exc.strerror or exc}")
        try:
            try:
                info = os.fstat(fd)
            except OSError as exc:
                raise SafeIOError(f"{label} tidak bisa diperiksa "
                                  f"({_short(path)}): "
                                  f"{exc.strerror or exc}")
            if not stat_mod.S_ISREG(info.st_mode):
                raise SafeIOError(f"{label}: target bukan berkas "
                                  f"reguler ({_short(path)})")
            if info.st_nlink > 1:
                raise SafeIOError(f"{label}: target hardlink ditolak "
                                  f"({_short(path)})")
            try:
                while data:
                    data = data[os.write(fd, data):]
            except OSError as exc:
                raise SafeIOError(f"{label} tidak bisa ditulis "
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
        raise _BadNumber(f"integer melebihi {MAX_INT_DIGITS} digit")
    value = int(text)
    if not I64_MIN <= value <= I64_MAX:
        raise _BadNumber("integer di luar rentang i64")
    return value


def _parse_float_strict(text):
    # Cap kereta parser-tiga: float sah dari produsen JSON mana pun
    # jauh di bawah 64 karakter; yang lebih panjang adalah masukan
    # tak tepercaya yang ditolak bersih, bukan di-parse.
    if len(text) > 64:
        raise _BadNumber("float terlalu panjang")
    value = float(text)
    if not math.isfinite(value):
        raise _BadNumber("float tidak hingga")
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
                raise SafeIOError(f"{label}: nesting JSON melebihi "
                                  f"{MAX_JSON_DEPTH} tingkat")
        elif ch in "]}":
            depth = max(0, depth - 1)


def _check_strings(obj, label):
    stack = [obj]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            if "\x00" in item:
                raise SafeIOError(f"{label}: string memuat null byte")
            if any(0xD800 <= ord(c) <= 0xDFFF for c in item):
                raise SafeIOError(f"{label}: string memuat surrogate "
                                  "lone (bukan UTF-8 sah)")
        elif isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


def parse_json_strict(data, max_bytes, label="JSON"):
    """Parse JSON (bytes/str) ketat; galat selalu SafeIOError (P58)."""
    _cek_cap(max_bytes, label)
    if isinstance(data, (bytes, bytearray, memoryview)):
        try:
            data = bytes(data)
        except ValueError:
            raise SafeIOError(f"{label}: data memoryview sudah "
                              "di-release")
        if len(data) > max_bytes:
            raise SafeIOError(f"{label} melebihi batas {max_bytes} byte")
        try:
            text = bytes(data).decode("utf-8")
        except UnicodeDecodeError:
            raise SafeIOError(f"{label} bukan UTF-8 sah")
    elif isinstance(data, str):
        text = data
        if len(text.encode("utf-8", "surrogatepass")) > max_bytes:
            raise SafeIOError(f"{label} melebihi batas {max_bytes} byte")
    else:
        raise SafeIOError(f"{label}: data JSON harus bytes/str, bukan "
                          f"{type(data).__name__}")
    if text.startswith("\ufeff"):
        raise SafeIOError(f"{label}: BOM ditolak")
    _check_depth(text, label)
    try:
        parsed = json.loads(text,
                            object_pairs_hook=_object_no_duplicates,
                            parse_constant=_reject_constant,
                            parse_int=_parse_int_strict,
                            parse_float=_parse_float_strict)
    except _DuplicateKey as exc:
        raise SafeIOError(f"{label}: kunci JSON duplikat: "
                          f"{_short(exc.args[0])}")
    except _BadConstant as exc:
        raise SafeIOError(f"{label}: konstanta JSON tidak sah: "
                          f"{exc.args[0]}")
    except _BadNumber as exc:
        raise SafeIOError(f"{label}: angka tidak sah: {exc.args[0]}")
    except RecursionError:
        raise SafeIOError(f"{label}: nesting JSON terlalu dalam")
    except ValueError as exc:
        raise SafeIOError(f"{label} rusak: JSON tidak ter-parse ({exc})")
    _check_strings(parsed, label)
    return parsed


def parse_json_object_strict(data, max_bytes, label="JSON"):
    """parse_json_strict + objek wajib di tingkat atas (P58/J11)."""
    parsed = parse_json_strict(data, max_bytes, label)
    if not isinstance(parsed, dict):
        raise SafeIOError(f"{label}: tingkat atas harus objek JSON, "
                          f"bukan {type(parsed).__name__}")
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
        raise AssertionError(f"seharusnya ditolak: {name}")

    with tempfile.TemporaryDirectory() as d:
        root = Path(d) / "root"; root.mkdir()
        luar = Path(d) / "luar"; luar.mkdir()
        f = root / "a.txt"
        write_regular_text(f, "isi\n")
        check("tulis+baca reguler", read_regular_text(f, 100) == "isi\n")
        write_regular_text(f, "isi2\n")
        check("timpa reguler", read_regular_text(f, 100) == "isi2\n")
        rejects("cap ukuran", lambda: read_regular_bytes(f, 2))
        rejects("hilang", lambda: read_regular_bytes(root / "x", 10))
        rejects("direktori baca", lambda: read_regular_bytes(root, 10))
        rejects("devzero", lambda: read_regular_bytes("/dev/zero", 10))
        rejects("proc langsung",
                lambda: read_regular_bytes("/proc/self/environ", 100000))
        (luar / "rahasia.txt").write_text("RAHASIA\n", encoding="utf-8")
        os.symlink(luar / "rahasia.txt", root / "link-keluar.txt")
        os.symlink("/proc/self/environ", root / "link-proc.txt")
        os.symlink(luar, root / "linkdir")
        rejects("K3 symlink keluar baca pin",
                lambda: read_regular_bytes(root / "link-keluar.txt", 100))
        rejects("K5 symlink proc baca pin",
                lambda: read_regular_bytes(root / "link-proc.txt", 100000))
        # Residual tercatat: baca pin TANPA root mengikuti symlink
        # induk non-sistem (path dipin gate); kurungan wajib root=.
        check("linkdir baca pin tanpa root = residual",
              read_regular_text(root / "linkdir" / "rahasia.txt", 100)
              == "RAHASIA\n")
        rejects("linkdir baca dengan root ditolak",
                lambda: read_regular_bytes(
                    root / "linkdir" / "rahasia.txt", 100, root=root))
        if hasattr(os, "mkfifo"):
            fifo = root / "fifo"
            os.mkfifo(fifo)
            rejects("fifo baca", lambda: read_regular_bytes(fifo, 10))
            rejects("fifo tulis", lambda: write_regular_text(fifo, "x"))
            rejects("P56 fifo", lambda: read_under_root(root, "fifo", 10))
        victim = root / "victim.txt"
        victim.write_text("korban\n", encoding="utf-8")
        link = root / "link.txt"
        link.symlink_to(victim)
        rejects("symlink tulis", lambda: write_regular_text(link, "x"))
        check("victim symlink utuh",
              victim.read_text(encoding="utf-8") == "korban\n")
        hard = root / "hard.txt"
        os.link(victim, hard)
        rejects("hardlink tulis", lambda: write_regular_text(hard, "x"))
        rejects("P56 hardlink baca",
                lambda: read_under_root(root, "hard.txt", 100))
        check("victim hardlink utuh",
              victim.read_text(encoding="utf-8") == "korban\n")
        rejects("hardlink baca pin",
                lambda: read_regular_bytes(hard, 100))
        rejects("parent hilang",
                lambda: write_regular_text(root / "no" / "x.txt", "x"))
        # W3: induk symlink sah kini jalan (realpath basis), tujuan
        # sama dengan mengikuti symlink secara eksplisit.
        vdir = root / "vdir"; vdir.mkdir()
        os.symlink(vdir, root / "outdir")
        write_regular_text(root / "outdir" / "packet.txt", "BARU\n")
        check("W3 induk symlink sah tertulis di tujuan real",
              (vdir / "packet.txt").read_text(encoding="utf-8") == "BARU\n")
        # B1 kereta: menimpa target yang SUDAH ADA lewat induk
        # symlink non-sistem ditolak, korban di tujuan real utuh.
        rejects("B1 induk symlink target ada ditolak",
                lambda: write_regular_text(
                    root / "outdir" / "packet.txt", "x"))
        check("B1 victim induk utuh",
              (vdir / "packet.txt").read_text(encoding="utf-8")
              == "BARU\n")
        # P56 kurungan root
        check("P56 baca ok",
              read_under_root_text(root, "a.txt", 100) == "isi2\n")
        (root / "sub").mkdir()
        write_under_root(root, "sub/b.txt", b"sub\n")
        check("P57 tulis+baca sub",
              read_under_root_text(root, "sub/b.txt", 100) == "sub\n")
        rejects("P56 symlink keluar",
                lambda: read_under_root(root, "link-keluar.txt", 100))
        rejects("P56 linkdir",
                lambda: read_under_root(root, "linkdir/rahasia.txt", 100))
        rejects("P56 dotdot",
                lambda: read_under_root(root, "../luar/rahasia.txt", 100))
        rejects("P56 absolut",
                lambda: read_under_root(root, "/proc/self/environ", 100))
        rejects("P56 komponen titik",
                lambda: read_under_root(root, "./a.txt", 100))
        rejects("P57 linkdir tulis",
                lambda: write_under_root(root, "linkdir/jahat.txt", b"x"))
        check("P57 jahat tidak di luar", not (luar / "jahat.txt").exists())
        rejects("P57 dotdot tulis",
                lambda: write_under_root(root, "../luar/jahat.txt", b"x"))
        rejects("P57 target symlink",
                lambda: write_under_root(root, "link.txt", b"x"))
        # append log
        log = root / "runs.jsonl"
        append_regular_text(log, "{}\n")
        append_regular_text(log, "{}\n")
        check("append log reguler",
              log.read_text(encoding="utf-8") == "{}\n{}\n")
        os.symlink(victim, root / "log-link.jsonl")
        rejects("append symlink",
                lambda: append_regular_text(root / "log-link.jsonl", "x\n"))
        rejects("append hardlink",
                lambda: append_regular_text(hard, "x\n"))
        # B1 kereta pada append: log baru lewat induk symlink sah,
        # append berikutnya ke log yang sudah ada ditolak.
        append_regular_text(root / "outdir" / "log-baru.jsonl", "{}\n")
        check("B1 append log baru lewat induk symlink sah",
              (vdir / "log-baru.jsonl").read_text(encoding="utf-8")
              == "{}\n")
        rejects("B1 append log ada lewat induk symlink ditolak",
                lambda: append_regular_text(
                    root / "outdir" / "log-baru.jsonl", "{}\n"))
        check("B1 log korban utuh",
              (vdir / "log-baru.jsonl").read_text(encoding="utf-8")
              == "{}\n")
        # C2: outdir symlink dipin operator -> append berulang sah
        # hanya dengan opt-in eksplisit; tanpa opt-in tetap ditolak
        # (di atas), opt-in bukan bool fail-closed, dan opt-in tidak
        # melonggarkan symlink berkas akhir.
        append_regular_text(root / "outdir" / "log-baru.jsonl", "{}\n",
                            induk_symlink_tepercaya=True)
        append_regular_text(root / "outdir" / "log-baru.jsonl", "{}\n",
                            induk_symlink_tepercaya=True)
        check("C2 append berulang operator opt-in sah",
              (vdir / "log-baru.jsonl").read_text(encoding="utf-8")
              == "{}\n{}\n{}\n")
        write_regular_text(root / "outdir" / "packet.txt", "OP\n",
                           induk_symlink_tepercaya=True)
        check("C2 write ulang operator opt-in sah",
              (vdir / "packet.txt").read_text(encoding="utf-8") == "OP\n")
        rejects("C2 opt-in bukan bool ditolak",
                lambda: append_regular_text(
                    root / "outdir" / "log-baru.jsonl", "x\n",
                    induk_symlink_tepercaya="ya"))
        check("C2 alias firmlink macOS bukan symlink tanam",
              _kanon_alias_sistem("/System/Volumes/Data/Users/op/log")
              == _kanon_alias_sistem("/Users/op/log")
              and _kanon_alias_sistem("/private/tmp/x")
              == _kanon_alias_sistem("/tmp/x"))
        rejects("C2 opt-in symlink akhir tetap ditolak",
                lambda: append_regular_text(
                    root / "log-link.jsonl", "x\n",
                    induk_symlink_tepercaya=True))
    check("json sah", parse_json_strict(b'{"a": [1, 2.5, "x"]}', 100)
          == {"a": [1, 2.5, "x"]})
    rejects("dup key", lambda: parse_json_strict(
        b'{"success": false, "success": true}', 100))
    rejects("dup key nested", lambda: parse_json_strict(
        b'{"c": {"missing": ["a"], "missing": []}}', 100))
    rejects("dup key escape", lambda: parse_json_strict(
        b'{"a": 1, "\\u0061": 2}', 100))
    rejects("J10 kunci NFC/NFD", lambda: parse_json_strict(
        '{"caf\\u00e9": 1, "cafe\\u0301": 2}'.encode(), 100))
    check("kunci NFC tunggal sah", parse_json_strict(
        '{"caf\\u00e9": 1}'.encode(), 100) == {"café": 1})
    rejects("NaN", lambda: parse_json_strict(b'{"a": NaN}', 100))
    rejects("Infinity", lambda: parse_json_strict(b'{"a": Infinity}', 100))
    rejects("int raksasa", lambda: parse_json_strict(
        b'{"a": ' + b"9" * 10000 + b"}", 100000))
    rejects("J5 int di atas i64", lambda: parse_json_strict(
        b'{"a": 9999999999999999999}', 100))
    rejects("J5 int di bawah i64", lambda: parse_json_strict(
        b'{"a": -9999999999999999999}', 100))
    check("i64 max sah", parse_json_strict(
        b'{"a": 9223372036854775807}', 100)["a"] == I64_MAX)
    check("i64 min sah", parse_json_strict(
        b'{"a": -9223372036854775808}', 100)["a"] == I64_MIN)
    rejects("float overflow", lambda: parse_json_strict(
        b'{"a": 1e9999}', 100))
    rejects("float terlalu panjang (kereta)", lambda: parse_json_strict(
        b'{"a": 1.' + b"0" * 100 + b"}", 1000))
    check("float normal sah", parse_json_strict(
        b'{"a": 0.123456789012345678}', 100)["a"]
        == 0.123456789012345678)
    check("float tepat 64 char sah", parse_json_strict(
        b'{"a": 0.' + b"1" * 62 + b"}", 1000)["a"] > 0)
    rejects("float 65 char ditolak", lambda: parse_json_strict(
        b'{"a": 0.' + b"1" * 63 + b"}", 1000))
    rejects("nesting dalam", lambda: parse_json_strict(
        b"[" * 100000 + b"]" * 100000, 1000000))
    rejects("null mentah", lambda: parse_json_strict(b'{"a": "x\x00y"}', 100))
    rejects("null escape", lambda: parse_json_strict(
        b'{"a": "x\\u0000y"}', 100))
    rejects("surrogate", lambda: parse_json_strict(b'{"a": "\\ud800"}', 100))
    rejects("BOM", lambda: parse_json_strict(b'\xef\xbb\xbf{"a": 1}', 100))
    rejects("cap json", lambda: parse_json_strict(b'{"a": 1}', 2))
    check("J11 list tetap sah di parse_json_strict",
          parse_json_strict(b"[1, 2]", 100) == [1, 2])
    rejects("P58 object list", lambda: parse_json_object_strict(
        b"[1, 2]", 100))
    check("P58 object dict", parse_json_object_strict(
        b'{"a": 1}', 100) == {"a": 1})
    rejects("B3 json None", lambda: parse_json_strict(None, 100))
    rejects("B3 json cap str", lambda: parse_json_strict(b"{}", "100"))
    rejects("B3 write str",
            lambda: write_regular_bytes("x.txt", "teks"))
    print(f"self-test: OK (safe_io: {len(checks)} pemeriksaan)")
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv[1:]:
        raise SystemExit(self_test())
    print(__doc__)
