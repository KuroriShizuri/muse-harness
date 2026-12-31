#!/usr/bin/env python3
"""Akuntansi hunk: buktikan every line change correct-correct enter packet judge.

Problem: packet judge that truncated (truncation) or partisi parallel that
lose hunk make judge judge subset change sambil verdict-nya
read seolah judge its all. Module this make coverage that mechanical:

1. ``verify``: parse unified diff (recommended ``-U0``; context ``-U>0``
   accepted but not is calculated change) become set identity line
   change ``L_diff`` per file, parse packet/prompt terindeks become
   ``L_prompt``, then tuntut ``uncovered = L_diff - L_prompt == 0``.
   Not zero -> exit 1 + list uncovered. Input broken -> exit 2
   fail-closed, without traceback, without pemotongan silent-silent.

   Identity line change: ``("+", path_new, number_line_new)`` for
   penambahan and ``("-", path_old, number_line_old)`` for penghapusan.
   Change without line text that can is judged (binary, rename pure,
   change mode pure, file empty made/deleted, block index-only
   without line change) become unit meta ``("meta", path, type)``
   (binary/rename/mode/create/delete/index) that also must covered —
   never missing silent-silent from count (uncovered=0 false).

   Format packet that dikenali (label MUST in early line; pattern that same
   in middle content is content, not label — anti-spoof):
     ``F<n>:L<nnn>|content``        penambahan in file F<n> line nnn
     ``F<n>:L<nnn>:+|content``      same, explicit
     ``F<n>:L<nnn>:-|content``      penghapusan line nnn file F<n>
     ``F<n>:META:<type>|...``  unit meta (binary/rename/mode/create/delete/index)
     index locus: header ``=== F<n> "<path-json>" lines=N sha256=...``
       followed ``L<nnn>|content`` (penambahan) / ``L<nnn>:-|content`` (penghapusan)
   Label ter-escape force locus index (``L001[|]``) NOT is calculated label.
   Mapping F<n> -> path: manifest locus (``--manifest``, otoritatif)
   > header locus in packet > sequence file in diff. Conflict manifest vs
   header = input broken exit 2. Line packet that no in diff
   reported as ``extra`` (fatal only with ``--strict-extra``).

2. ``partition``: bin-pack unit intact (one hunk = one unit, never
   dipecah/cut) to partisi berbudget line and/or token estimate
   (``ceil(chars/4)``, estimate deterministic — not tokenizer original).
   First-fit-decreasing (pencarian bin first via segment tree on
   remainder budget — near-linear, not scan all bin per unit) with
   key urut canonical full (including tie-breaker path old/new)
   so that permutation sequence file in diff produce partisi that
   exactly the same. Estimate token calculating line context also. Unit that alone exceed budget enter partisi itself
   and marked ``oversize`` — not ditruncasi. ``--partitions k``
   demand result <= k partisi; not load -> exit 1, not piece.
   Manifest JSON: ``changed_lines_total``/``judged``/``uncovered``/
   ``partition_count`` + rincian partisi.

Limit honest: module this prove coverage LABEL, not that content after
label equal to content diff (that task hash locus / paste-integrity), and
not that judge correct-correct read/judge each line. See
references/hunk-accounting.md.

Usage:
  python3 hunk_accounting.py verify --diff D --prompt P [--manifest M]
                               [--strict-extra] [--out manifest.json]
  python3 hunk_accounting.py partition --diff D --budget-lines N
                               [--budget-tokens T] [--partitions k]
                               [--out manifest.json]
  python3 hunk_accounting.py --self-test
"""
import argparse
import json
import math
from fractions import Fraction
import os
import re
import stat as stat_mod
import sys
import tempfile
from pathlib import Path

MAX_INPUT_BYTES = 64_000_000
MAX_FILES = 10_000
MAX_CHANGED_LINES = 2_000_000
MAX_HUNKS = 200_000
MAX_LINE_CHARS = 1_000_000
MAX_PROMPT_LINES = 4_000_000
MAX_LISTED = 500          # cap list uncovered/extra in output
MAX_BUDGET = 100_000_000
MAX_UNITS = 200_000       # cap Global unit partisi (hunk + meta)
MAX_OUTPUT_BYTES = 128_000_000  # cap manifest: anti-amplifikasi output
MAX_PATH_CHARS = 4096
MAX_DIGITS = 18           # cap digit number from input (anti number giant)
MAX_LINE_NO = 1_000_000_000_000
META_KINDS = ("binary", "rename", "mode", "create", "delete", "index")


class InputError(Exception):
    """Input broken / not valid -> exit 2 fail-closed, without traceback."""


def _bounded_int(text, what):
    """int() from input with cap digit: number giant rejected as
    InputError, not ValueError digit-limit Python / alokasi large."""
    if len(text) > MAX_DIGITS:
        raise InputError(f"{what}: number exceed {MAX_DIGITS} digit")
    return int(text)


def _strict_json_loads(text, what):
    """JSON strict: key duplicate, constant NaN/Infinity, int/float
    giant all rejected (duplicate-key must not overwrite silent-silent)."""
    def no_dup(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise InputError(f"{what}: key JSON duplicate {k!r}")
            obj[k] = v
        return obj

    def parse_int(tok):
        if len(tok.lstrip("-")) > MAX_DIGITS:
            raise InputError(f"{what}: number JSON exceed {MAX_DIGITS} digit")
        return int(tok)

    def parse_float(tok):
        if len(tok) > 64:
            raise InputError(f"{what}: number JSON too long")
        val = float(tok)
        if not math.isfinite(val):
            raise InputError(f"{what}: number JSON not until")
        return val

    try:
        return json.loads(
            text, object_pairs_hook=no_dup, parse_int=parse_int,
            parse_float=parse_float,
            parse_constant=lambda n: (_ for _ in ()).throw(
                InputError(f"{what}: constant {n} not valid")))
    except InputError:
        raise
    except ValueError as exc:
        raise InputError(f"{what} not JSON valid: {exc}") from exc


_JSON_SPECIAL_RE = re.compile(r'["\\\\\x00-\x1f]|[^\x00-\x7f]')


def _estimate_json_bytes(obj):
    """Estimate On size JSON ter-indentasi without building stringnya:
    manifest patologis (path long is repeated per unit) rejected before
    json.dumps mengalokasikan output giant. String repeatedly that
    its object same in-cache per id (object living during manifest exists)."""
    cache = {}
    total = 0
    stack = [obj]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            total += 64
            for k, v in cur.items():
                stack.append(k)
                stack.append(v)
                total += 32
        elif isinstance(cur, (list, tuple)):
            total += 64 + 32 * len(cur)
            stack.extend(cur)
        elif isinstance(cur, str):
            hit = cache.get(id(cur))
            if hit is not None and hit[0] == len(cur):
                total += hit[1]
            else:
                # 1 byte/char base + extra only for char spesial
                # (regex C memindai; Python only touch that spesial)
                est = 2 + len(cur)
                for mch in _JSON_SPECIAL_RE.finditer(cur):
                    o = ord(mch.group())
                    if o < 0x20:
                        est += 5
                    elif o < 0x80:
                        est += 1
                    elif o < 0x800:
                        est += 1
                    elif o < 0x10000:
                        est += 2
                    else:
                        est += 3
                cache[id(cur)] = (len(cur), est)
                total += est
        else:
            total += 32
        if total > MAX_OUTPUT_BYTES:
            return total
    return total


# ---------------------------------------------------------------- util

def read_regular_bytes(path, what, max_bytes=MAX_INPUT_BYTES):
    """Read file REGULAR ber-cap, anti-hang FIFO/device/socket:
    stat first (non-regular rejected without is opened), buka O_NONBLOCK,
    fstat repeat, read streaming stop in cap+1."""
    if path is None or "\x00" in str(path):
        raise InputError(f"{what}: path not valid {path!r}")
    try:
        info = os.stat(path)
    except (OSError, ValueError) as exc:
        raise InputError(f"{what} cannot read: {exc}") from exc
    if not stat_mod.S_ISREG(info.st_mode):
        raise InputError(f"{what} not file regular ({path!r}): "
                         "FIFO/device/socket/directory rejected")
    if info.st_size > max_bytes:
        raise InputError(f"{what} exceed limit {max_bytes} byte")
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    except (OSError, ValueError) as exc:
        raise InputError(f"{what} cannot read: {exc}") from exc
    chunks, total = [], 0
    try:
        opened = os.fstat(fd)
        if not stat_mod.S_ISREG(opened.st_mode) or opened.st_size > max_bytes:
            raise InputError(f"{what} not file regular berukuran valid ({path!r})")
        while total <= max_bytes:
            chunk = os.read(fd, min(65536, max_bytes + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
    except InputError:
        raise
    except OSError as exc:
        raise InputError(f"{what} cannot read: {exc}") from exc
    finally:
        os.close(fd)
    if total > max_bytes:
        raise InputError(f"{what} exceed limit {max_bytes} byte")
    return b"".join(chunks)


def read_text(path, what):
    raw = read_regular_bytes(path, what)
    if b"\x00" in raw:
        raise InputError(f"{what} contain byte NUL (binary?) — rejected")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InputError(f"{what} not UTF-8 valid: {exc}") from exc
    if any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise InputError(f"{what} contain surrogate yatim")
    return text


def split_lines(text):
    norm = text.replace("\r\n", "\n").replace("\r", "\n")
    if norm == "":
        return []
    lines = norm.split("\n")
    if norm.endswith("\n"):
        lines.pop()
    return lines


def _same_file(a, b):
    pa, pb = Path(a), Path(b)
    try:
        if pa.resolve() == pb.resolve():
            return True
    except OSError:
        pass
    try:
        return os.path.samefile(pa, pb)
    except OSError:
        return False


def guard_output(dest, dest_what, protected):
    """Reject output overwrite input (hardlink/symlink) And file
    arbitrary/spesial: only path new (parent must already exists), file
    empty, or manifest hunk-accounting previous."""
    for path, what in protected:
        if _same_file(dest, path):
            raise InputError(f"{dest_what} overwrite {what}: {str(dest)!r}")
    dest = Path(dest)
    if "\x00" in str(dest) or str(dest).endswith("/"):
        raise InputError(f"{dest_what}: path not valid {str(dest)!r}")
    parent = dest.parent if str(dest.parent) else Path(".")
    if not parent.is_dir():
        raise InputError(f"{dest_what}: directory parent no "
                         f"{str(parent)!r} (not made silent-silent)")
    try:
        resolved = parent.resolve() / dest.name
    except (OSError, RuntimeError, ValueError):
        resolved = Path(os.path.abspath(str(dest)))
    if ".git" in resolved.parts or any(
            str(resolved) == pre or str(resolved).startswith(pre + "/")
            for pre in ("/dev", "/proc", "/sys")):
        raise InputError(f"{dest_what}: path system/.git rejected {str(dest)!r}")
    if dest.suffix in (".py", ".sh", ".bash", ".zsh"):
        raise InputError(f"{dest_what} suffix script rejected {str(dest)!r}")
    try:
        info = os.lstat(dest)
    except FileNotFoundError:
        return
    except (OSError, ValueError) as exc:
        raise InputError(f"{dest_what} cannot checked: {exc}") from exc
    if stat_mod.S_ISLNK(info.st_mode) or not stat_mod.S_ISREG(info.st_mode):
        raise InputError(f"{dest_what} symlink/not file regular, "
                         f"rejected {str(dest)!r}")
    if info.st_mode & 0o111:
        raise InputError(f"{dest_what} file executable, rejected {str(dest)!r}")
    if info.st_size == 0:
        return
    try:
        data = _strict_json_loads(read_regular_bytes(dest, "output old").decode("utf-8"), "output old")
    except (InputError, UnicodeDecodeError, ValueError):
        data = None
    if not (isinstance(data, dict) and data.get("kind") == "hunk_accounting"
            and "changed_lines_total" in data and "uncovered" in data):
        raise InputError(f"{dest_what} overwrite file arbitrary that exists "
                         f"rejected {str(dest)!r}: only path new, file "
                         "empty, or manifest sejenis that may ditimpa")


def write_output(dest, text):
    """Write through staging temp in directory dest + os.replace atomik."""
    dest = Path(dest)
    fd, tmp = tempfile.mkstemp(dir=str(dest.parent),
                               prefix=dest.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, dest)
    except BaseException as exc:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        if isinstance(exc, OSError):
            raise InputError(f"fail write output {str(dest)!r}: {exc}") from exc
        raise


# ---------------------------------------------------------------- diff

_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
_DIFF_GIT_RE = re.compile(r"^diff --git (.+) (.+)$")


def _unquote_path(raw):
    """Path git: buang prefiks a/ b/, decode C-quoting if berkuotip."""
    raw = raw.strip()
    # header ---/+++ can carry tab+timestamp
    if "\t" in raw:
        raw = raw.split("\t", 1)[0].strip()
    if raw == "/dev/null":
        return None
    if len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"':
        body = raw[1:-1]
        out = bytearray()
        i = 0
        escapes = {'n': 10, 't': 9, '"': 34, '\\': 92, 'a': 7, 'b': 8,
                   'f': 12, 'v': 11, 'r': 13}
        while i < len(body):
            c = body[i]
            if c == "\\" and i + 1 < len(body):
                nxt = body[i + 1]
                if nxt in escapes:
                    out.append(escapes[nxt])
                    i += 2
                elif nxt in "01234567":
                    j = i + 1
                    while j < len(body) and j < i + 4 and body[j] in "01234567":
                        j += 1
                    out.append(int(body[i + 1:j], 8) & 0xFF)
                    i = j
                else:
                    raise InputError(f"path diff: escape not valid \\{nxt}")
            else:
                out.extend(c.encode("utf-8"))
                i += 1
        try:
            raw = out.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise InputError(f"path diff not UTF-8: {exc}") from exc
    if raw.startswith(("a/", "b/")):
        raw = raw[2:]
    if raw == "" or "\x00" in raw or len(raw) > MAX_PATH_CHARS:
        raise InputError(f"path diff not valid/too long: {raw[:80]!r}")
    return raw


class FileDiff:
    __slots__ = ("old_path", "new_path", "hunks", "meta", "binary",
                 "renamed", "mode_changed", "deleted", "created")

    def __init__(self):
        self.old_path = None
        self.new_path = None
        self.hunks = []        # {old_start,new_start,lines:[ident...],chars}
        self.meta = []         # type meta: binary/rename/mode
        self.binary = False
        self.renamed = False
        self.mode_changed = False
        self.deleted = False
        self.created = False

    @property
    def path(self):
        return self.new_path or self.old_path

    def identities(self):
        ids = []
        for h in self.hunks:
            ids.extend(h["lines"])
        for kind in self.meta:
            ids.append(("meta", self.path, kind))
        return ids


def parse_diff(text):
    """Parse unified diff -> [FileDiff]. Fail-closed on count hunk
    that mismatch with badan, line not known inside hunk, and
    cap file/hunk/line change."""
    lines = split_lines(text)
    files = []
    cur = None
    hunk = None          # dict proceed + remainder count
    total_changed = 0
    total_hunks = 0   # cap Global cross file, not per-file

    def finish_file():
        nonlocal cur
        if cur is None:
            return
        if cur.old_path is None and cur.new_path is None:
            raise InputError("diff: block file without path ---/+++ or "
                             "rename/binary that dikenali")
        # meta: change without line text remain must covered
        if cur.binary and "binary" not in cur.meta:
            cur.meta.append("binary")
        if cur.renamed and "rename" not in cur.meta:
            cur.meta.append("rename")
        if cur.mode_changed and "mode" not in cur.meta:
            cur.meta.append("mode")
        # B1: block without line change And without meta (file empty
        # made/deleted, index-only, hunk empty) must not pass
        # uncovered=0 — must unit meta create/delete/index.
        if not cur.meta and not any(h["lines"] for h in cur.hunks):
            if cur.created:
                cur.meta.append("create")
            elif cur.deleted:
                cur.meta.append("delete")
            else:
                cur.meta.append("index")
        files.append(cur)
        if len(files) > MAX_FILES:
            raise InputError(f"diff: exceed MAX_FILES={MAX_FILES}")
        cur = None

    def need_hunk_done(where):
        if hunk is not None and (hunk["old_left"] or hunk["new_left"]):
            raise InputError(
                f"diff: hunk @{hunk['old_start']} badan less than "
                f"header (remainder old={hunk['old_left']} "
                f"baru={hunk['new_left']}) before {where}")

    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if len(line) > MAX_LINE_CHARS:
            raise InputError(f"diff: line exceed {MAX_LINE_CHARS} character")
        if hunk is not None and (hunk["old_left"] or hunk["new_left"]):
            if line.startswith("\\"):
                continue                      # \ No newline at end of file
            if line.startswith("+"):
                if hunk["new_left"] <= 0:
                    raise InputError("diff: line + exceed count hunk")
                hunk["lines"].append(("+", cur.new_path, hunk["new_no"]))
                hunk["new_no"] += 1
                hunk["new_left"] -= 1
                hunk["chars"] += len(line)
                total_changed += 1
            elif line.startswith("-"):
                if hunk["old_left"] <= 0:
                    raise InputError("diff: line - exceed count hunk")
                hunk["lines"].append(("-", cur.old_path, hunk["old_no"]))
                hunk["old_no"] += 1
                hunk["old_left"] -= 1
                hunk["chars"] += len(line)
                total_changed += 1
            elif line.startswith(" ") or line == "":
                if hunk["old_left"] <= 0 or hunk["new_left"] <= 0:
                    raise InputError("diff: line context exceed count hunk")
                hunk["old_no"] += 1
                hunk["new_no"] += 1
                hunk["old_left"] -= 1
                hunk["new_left"] -= 1
                hunk["chars"] += len(line)  # context follow budget token
            else:
                raise InputError(f"diff: line not known inside hunk: "
                                 f"{line[:80]!r}")
            if total_changed > MAX_CHANGED_LINES:
                raise InputError(f"diff: exceed MAX_CHANGED_LINES="
                                 f"{MAX_CHANGED_LINES}")
            continue
        if hunk is not None and line.startswith("\\"):
            continue
        hunk = None
        if line.startswith("diff --git "):
            need_hunk_done("diff --git")
            finish_file()
            cur = FileDiff()
            m = _DIFF_GIT_RE.match(line)
            if m:
                # only instruction early; ---/+++ / rename that otoritatif.
                # Path ber-space make belahan this ambiguous: do not percaya
                # if later exists header explicit.
                try:
                    cur.old_path = _unquote_path(m.group(1))
                    cur.new_path = _unquote_path(m.group(2))
                except InputError:
                    cur.old_path = cur.new_path = None
            continue
        if line.startswith("diff --cc") or line.startswith("diff --combined"):
            raise InputError("diff combined (merge) not supported — "
                             "fail-closed, hasilkan diff two-side")
        if cur is None:
            if line.strip() == "" or line.startswith(("index ", "Index:")):
                continue
            # diff plain without 'diff --git': start block in ---.
            if line.startswith("--- "):
                cur = FileDiff()
                cur.old_path = _unquote_path(line[4:])
                continue
            raise InputError(f"diff: line outside block file: {line[:80]!r}")
        if line.startswith("--- "):
            if cur.hunks:
                finish_file()
                cur = FileDiff()
            cur.old_path = _unquote_path(line[4:])
            if cur.old_path is None:
                cur.created = True
        elif line.startswith("+++ "):
            cur.new_path = _unquote_path(line[4:])
            if cur.new_path is None:
                cur.deleted = True
        elif line.startswith("rename from "):
            cur.old_path = _unquote_path(line[len("rename from "):])
            cur.renamed = True
        elif line.startswith("rename to "):
            cur.new_path = _unquote_path(line[len("rename to "):])
            cur.renamed = True
        elif line.startswith("copy from ") or line.startswith("copy to "):
            raise InputError("diff: copy not supported — fail-closed")
        elif line.startswith("deleted file mode"):
            cur.deleted = True
        elif line.startswith("new file mode"):
            cur.created = True
        elif line.startswith("old mode") or line.startswith("new mode"):
            cur.mode_changed = True
        elif line.startswith("Binary files ") or line.startswith("GIT binary patch"):
            cur.binary = True
            if line.startswith("Binary files "):
                m = re.match(r"^Binary files (.+) and (.+) differ$", line)
                if m:
                    if cur.old_path is None:
                        cur.old_path = _unquote_path(m.group(1))
                    if cur.new_path is None:
                        cur.new_path = _unquote_path(m.group(2))
        elif line.startswith("@@"):
            m = _HUNK_RE.match(line)
            if not m:
                raise InputError(f"diff: header hunk not valid: {line[:80]!r}")
            if cur.old_path is None and not cur.created:
                raise InputError("diff: hunk before path old known")
            if cur.new_path is None and not cur.deleted:
                raise InputError("diff: hunk before path new known")
            if total_hunks >= MAX_HUNKS:
                raise InputError(f"diff: exceed MAX_HUNKS global={MAX_HUNKS}")
            total_hunks += 1
            old_start = _bounded_int(m.group(1), "diff hunk")
            old_n = _bounded_int(m.group(2), "diff hunk") if m.group(2) else 1
            new_start = _bounded_int(m.group(3), "diff hunk")
            new_n = _bounded_int(m.group(4), "diff hunk") if m.group(4) else 1
            if old_start > MAX_LINE_NO or new_start > MAX_LINE_NO \
                    or old_n > MAX_INPUT_BYTES or new_n > MAX_INPUT_BYTES:
                raise InputError("diff: number hunk giant rejected")
            if (old_n and old_start == 0) or (new_n and new_start == 0):
                raise InputError("diff: hunk start 0 with count > 0")
            hunk = {"old_start": old_start, "new_start": new_start,
                    "old_no": old_start, "new_no": new_start,
                    "old_left": old_n, "new_left": new_n,
                    "lines": [], "chars": len(line)}
            cur.hunks.append(hunk)
        elif line.startswith(("index ", "similarity index",
                              "dissimilarity index", "---")):
            continue
        elif line.strip() == "":
            continue
        elif cur.binary:
            continue          # badan GIT binary patch (base85)
        else:
            raise InputError(f"diff: line not known: {line[:80]!r}")
    need_hunk_done("final diff")
    finish_file()
    # identity duplicate = diff broken (two hunk mengklaim line same)
    seen = set()
    for f in files:
        for ident in f.identities():
            if ident in seen:
                raise InputError(f"diff: identity line change duplicate: "
                                 f"{ident!r}")
            seen.add(ident)
    return files


# ---------------------------------------------------------------- prompt

_LABEL_RE = re.compile(r"^F(\d+):L(\d+)(?::([+-]))?\|")
_META_RE = re.compile(r"^F(\d+):META:([a-z]+)\|")
_LOCUS_HEAD_RE = re.compile(r'^=== F(\d+) ("(?:[^"\\]|\\.)*") lines=(\d+) sha256=([0-9a-f]{64})\s*$')
_LOCUS_LINE_RE = re.compile(r"^L(\d+)(?::([+-]))?\|")


def load_manifest_map(path):
    """Manifest locus -> {file_id_int: path}. Strict: key duplicate,
    constant/number giant, form wrong = InputError."""
    text = read_text(path, "manifest")
    data = _strict_json_loads(text, "manifest")
    if not isinstance(data, dict) or not isinstance(data.get("files"), list):
        raise InputError("manifest: form must object with files[]")
    if len(data["files"]) > MAX_FILES:
        raise InputError("manifest: too many file")
    mapping = {}
    for entry in data["files"]:
        if not isinstance(entry, dict):
            raise InputError("manifest: entry files must object")
        fid, pth = entry.get("file_id"), entry.get("path")
        m = re.fullmatch(r"F(\d+)", fid) if isinstance(fid, str) else None
        if not m or not isinstance(pth, str) or not pth or "\x00" in pth \
                or len(pth) > MAX_PATH_CHARS:
            raise InputError(f"manifest: entry not valid {entry!r:.120}")
        n = _bounded_int(m.group(1), "manifest file_id")
        if n in mapping:
            raise InputError(f"manifest: file_id duplicate F{n}")
        mapping[n] = pth
    return mapping


def parse_prompt(text, diff_files, manifest_map=None):
    """Packet terindeks -> set identity L_prompt.

    Label only is admitted in early line; label ter-escape ``L001[|]`` and
    pattern in middle content not is calculated (anti-spoof). Mapping F->path:
    manifest > header locus > sequence diff; conflict = InputError.
    Resolusi O(1) per label through index path (not scan all
    file per label). Rename+recreate path old valid: label ``+``
    file new and label ``-``/META rename is distinguished through role
    path (old/new) + type meta, not ambiguous."""
    lines = split_lines(text)
    if len(lines) > MAX_PROMPT_LINES:
        raise InputError(f"prompt: exceed MAX_PROMPT_LINES={MAX_PROMPT_LINES}")
    order_map = {i + 1: f for i, f in enumerate(diff_files)}
    # index path -> file that its touch (old/new/main)
    by_path = {}
    for f in diff_files:
        for pth in {f.old_path, f.new_path, f.path} - {None}:
            by_path.setdefault(pth, []).append(f)
    header_map = {}
    # lintasan 1: kumpulkan header locus + validation conflict
    for line in lines:
        if len(line) > MAX_LINE_CHARS:
            raise InputError(f"prompt: line exceed {MAX_LINE_CHARS} character")
        m = _LOCUS_HEAD_RE.match(line)
        if m:
            n = _bounded_int(m.group(1), "prompt header F")
            _bounded_int(m.group(3), "prompt header lines")
            try:
                pth = _strict_json_loads(m.group(2), "prompt header path")
            except InputError as exc:
                raise InputError(f"prompt: path header locus broken: {exc}") from exc
            if not isinstance(pth, str) or not pth \
                    or len(pth) > MAX_PATH_CHARS:
                raise InputError("prompt: path header locus empty/too long")
            if n in header_map and header_map[n] != pth:
                raise InputError(f"prompt: header F{n} conflict path")
            header_map[n] = pth
    if manifest_map:
        for n, pth in header_map.items():
            if n in manifest_map and manifest_map[n] != pth:
                raise InputError(
                    f"prompt/manifest conflict: F{n} header={pth!r} "
                    f"manifest={manifest_map[n]!r}")

    def side_path(f, side, mapped):
        if side == "-" and f.old_path:
            return f.old_path
        if side == "+" and f.new_path:
            return f.new_path
        return f.path or mapped

    def resolve(n, side="+", meta_kind=None):
        # sadar-side: label "-" at rename menunjuk path Old, "+"
        # path New — one F<n> must not force its second same.
        if manifest_map and n in manifest_map:
            mapped = manifest_map[n]
        elif n in header_map:
            mapped = header_map[n]
        elif n in order_map:
            # sequence diff: identity its file directly, without ambiguitas
            # path (rename a->b + recreate a remain terbedakan).
            return side_path(order_map[n], side, order_map[n].path)
        else:
            raise InputError(f"prompt: label F{n} not known "
                             "(not in manifest/header/sequence diff)")
        cands = by_path.get(mapped, [])
        if not cands:
            return mapped
        if len(cands) == 1:
            return side_path(cands[0], side, mapped)
        # beberapa file touch path that same (rename+recreate,
        # delete+create): saring according to role that is requested label.
        if meta_kind == "rename":
            role = [f for f in cands if f.renamed]
        elif meta_kind == "create":
            role = [f for f in cands if f.created and f.new_path == mapped]
        elif meta_kind == "delete":
            role = [f for f in cands if f.deleted and f.old_path == mapped]
        elif meta_kind in ("binary", "mode", "index"):
            role = [f for f in cands if f.path == mapped]
        elif side == "+":
            role = [f for f in cands if f.new_path == mapped]
        elif side == "-":
            role = [f for f in cands if f.old_path == mapped]
        else:
            role = []
        if len(role) == 1:
            return side_path(role[0], side, mapped)
        pool = role or cands
        exact = [f for f in pool if f.path == mapped]
        if len(exact) == 1:
            return side_path(exact[0], side, mapped)
        raise InputError(f"prompt: F{n} path {mapped!r} ambiguous in diff")

    covered = set()
    current = None      # file_id locus proceed

    def add(ident):
        covered.add(ident)
        if len(covered) > MAX_CHANGED_LINES + MAX_UNITS:
            raise InputError("prompt: too many label unique")

    for line in lines:
        m = _LOCUS_HEAD_RE.match(line)
        if m:
            current = _bounded_int(m.group(1), "prompt header F")
            continue
        m = _LABEL_RE.match(line)
        if m:
            n = _bounded_int(m.group(1), "prompt label F")
            lineno = _bounded_int(m.group(2), "prompt label line")
            if lineno <= 0 or lineno > MAX_LINE_NO:
                raise InputError(f"prompt: number line not valid {line[:40]!r}")
            side = m.group(3) or "+"
            add((side, resolve(n, side), lineno))
            continue
        m = _META_RE.match(line)
        if m:
            kind = m.group(2)
            if kind not in META_KINDS:
                raise InputError(f"prompt: type META not known {kind!r}")
            n = _bounded_int(m.group(1), "prompt label F")
            add(("meta", resolve(n, "meta", kind), kind))
            continue
        m = _LOCUS_LINE_RE.match(line)
        if m and current is not None:
            lineno = _bounded_int(m.group(1), "prompt label line")
            if lineno <= 0 or lineno > MAX_LINE_NO:
                raise InputError(f"prompt: number line not valid {line[:40]!r}")
            side = m.group(2) or "+"
            add((side, resolve(current, side), lineno))
            continue
        # line other = content/prose packet; label in its middle not label.
    return covered


def _ident_sort_key(ident):
    side, path, loc = ident
    return (str(path), str(side), loc if isinstance(loc, int) else 0, str(loc))


def _ident_json(ident):
    side, path, loc = ident
    if side == "meta":
        return {"kind": "meta", "path": path, "meta": loc}
    return {"kind": "line", "side": side, "path": path, "line": loc}


def verify(diff_files, covered, strict_extra=False):
    """Return (manifest_dict, ok). ok=False if uncovered>0
    (or extra>0 with strict_extra)."""
    l_diff = set()
    per_file = []
    for f in diff_files:
        ids = f.identities()
        l_diff.update(ids)
        per_file.append({"path": f.path, "old_path": f.old_path,
                         "new_path": f.new_path,
                         "changed_lines": sum(1 for i in ids if i[0] != "meta"),
                         "meta_units": [i[2] for i in ids if i[0] == "meta"],
                         "hunks": len(f.hunks)})
    uncovered = sorted(l_diff - covered, key=_ident_sort_key)
    extra = sorted(covered - l_diff, key=_ident_sort_key)
    judged = len(l_diff) - len(uncovered)
    manifest = {
        "kind": "hunk_accounting", "mode": "verify", "version": 1,
        "changed_lines_total": len(l_diff),
        "judged": judged,
        "uncovered": len(uncovered),
        "uncovered_list": [_ident_json(i) for i in uncovered[:MAX_LISTED]],
        "uncovered_list_truncated": len(uncovered) > MAX_LISTED,
        "extra": len(extra),
        "extra_list": [_ident_json(i) for i in extra[:MAX_LISTED]],
        "extra_list_truncated": len(extra) > MAX_LISTED,
        "partition_count": 1,
        "files": per_file,
    }
    ok = not uncovered and (not strict_extra or not extra)
    return manifest, ok


# ---------------------------------------------------------------- partition

def partition(diff_files, budget_lines=None, budget_tokens=None,
              max_partitions=None):
    """Bin-pack unit intact (hunk / meta) first-fit-decreasing canonical.

    Deterministic toward permutation sequence file: key urut only
    (weight desc, path, position hunk). Unit oversize = partisi itself
    bertanda oversize, not ditruncasi. Return (manifest, ok);
    ok=False if max_partitions terlampaui."""
    for name, val in (("budget-lines", budget_lines),
                      ("budget-tokens", budget_tokens),
                      ("partitions", max_partitions)):
        if val is not None and (not isinstance(val, int)
                                or isinstance(val, bool)
                                or val <= 0 or val > MAX_BUDGET):
            raise InputError(f"--{name} must bilangan round 1..{MAX_BUDGET}")
    if budget_lines is None and budget_tokens is None:
        raise InputError("partition: beri --budget-lines and/or --budget-tokens")
    units = []
    for f in diff_files:
        for idx, h in enumerate(f.hunks):
            units.append({
                "path": f.path, "old_path": f.old_path,
                "new_path": f.new_path, "hunk_index": idx,
                "old_start": h["old_start"], "new_start": h["new_start"],
                "lines": len(h["lines"]),
                "tokens_est": math.ceil(h["chars"] / 4),
                "meta": None})
        for kind in f.meta:
            units.append({
                "path": f.path, "old_path": f.old_path,
                "new_path": f.new_path, "hunk_index": None,
                "old_start": None, "new_start": None,
                "lines": 1, "tokens_est": 16, "meta": kind})
    if len(units) > MAX_UNITS:
        raise InputError(f"partition: exceed MAX_UNITS global={MAX_UNITS}")
    total = sum(u["lines"] for u in units)

    def weight(u):
        # Fraction exact: float can menyamakan ratio that different thin
        # at budget giant -> tie semu -> sequence not canonical.
        w = Fraction(0)
        if budget_lines is not None:
            w = max(w, Fraction(u["lines"], budget_lines))
        if budget_tokens is not None:
            w = max(w, Fraction(u["tokens_est"], budget_tokens))
        return w

    # key canonical Full: tie weight/line/path/position dipecah by
    # path old/new, index hunk, token, meta — permutation file
    # (including delete+create path same) not change sequence.
    units.sort(key=lambda u: (-weight(u), -u["lines"], str(u["path"]),
                              str(u["old_path"]), str(u["new_path"]),
                              u["old_start"] if u["old_start"] is not None else -1,
                              u["new_start"] if u["new_start"] is not None else -1,
                              u["hunk_index"] if u["hunk_index"] is not None else -1,
                              -u["tokens_est"], str(u["meta"])))
    # First-fit via segment tree on remainder budget each bin: bin first
    # that load is sought O(log bins) at budget one dimension (maximum
    # segment exact) and terpruning strong at two dimension — not
    # scan linear all bin per unit (quadratic). Result penempatan
    # identical with first-fit naif (bin first that load).
    bins = []   # {units, lines, tokens_est, oversize}
    _INF = 10 ** 18
    seg_cap = 1
    seg_l = [-1, -1]
    seg_t = [-1, -1]

    def seg_rebuild():
        nonlocal seg_cap, seg_l, seg_t
        seg_cap = 1
        while seg_cap < max(1, len(bins)):
            seg_cap *= 2
        seg_l = [-1] * (2 * seg_cap)
        seg_t = [-1] * (2 * seg_cap)
        for i, b in enumerate(bins):
            seg_l[seg_cap + i], seg_t[seg_cap + i] = remaining(b)
        for i in range(seg_cap - 1, 0, -1):
            seg_l[i] = max(seg_l[2 * i], seg_l[2 * i + 1])
            seg_t[i] = max(seg_t[2 * i], seg_t[2 * i + 1])

    def remaining(b):
        if b["oversize"]:
            return (-1, -1)
        rl = budget_lines - b["lines"] if budget_lines is not None else _INF
        rt = budget_tokens - b["tokens_est"] \
            if budget_tokens is not None else _INF
        return (rl, rt)

    def seg_update(i):
        j = seg_cap + i
        seg_l[j], seg_t[j] = remaining(bins[i])
        j //= 2
        while j:
            seg_l[j] = max(seg_l[2 * j], seg_l[2 * j + 1])
            seg_t[j] = max(seg_t[2 * j], seg_t[2 * j + 1])
            j //= 2

    def seg_first_fit(need_l, need_t):
        if seg_l[1] < need_l or seg_t[1] < need_t:
            return None
        # fall kiri-first; segment that its maximum not enough dipruning.
        stack = [1]
        while stack:
            node = stack.pop()
            if seg_l[node] < need_l or seg_t[node] < need_t:
                continue
            if node >= seg_cap:
                idx = node - seg_cap
                return idx if idx < len(bins) else None
            stack.append(2 * node + 1)
            stack.append(2 * node)
        return None

    for u in units:
        need_l = u["lines"] if budget_lines is not None else 0
        need_t = u["tokens_est"] if budget_tokens is not None else 0
        idx = seg_first_fit(need_l, need_t) if bins else None
        if idx is not None:
            b = bins[idx]
            b["units"].append(u)
            b["lines"] += u["lines"]
            b["tokens_est"] += u["tokens_est"]
            seg_update(idx)
        else:
            oversize = (budget_lines is not None and u["lines"] > budget_lines) or \
                       (budget_tokens is not None and u["tokens_est"] > budget_tokens)
            bins.append({"units": [u], "lines": u["lines"],
                         "tokens_est": u["tokens_est"], "oversize": oversize})
            if len(bins) > seg_cap:
                seg_rebuild()
            else:
                seg_update(len(bins) - 1)
    # sequence partisi = sequence pembuatan FFD; deterministic because units
    # sorted canonical full before penempatan.
    partitions = []
    for i, b in enumerate(bins):
        partitions.append({
            "index": i, "lines": b["lines"], "tokens_est": b["tokens_est"],
            "oversize": b["oversize"],
            "units": [{k: u[k] for k in ("path", "old_path", "new_path",
                                          "hunk_index", "old_start",
                                          "new_start", "lines",
                                          "tokens_est", "meta")}
                      for u in b["units"]]})
    ok = max_partitions is None or len(bins) <= max_partitions
    manifest = {
        "kind": "hunk_accounting", "mode": "partition", "version": 1,
        "changed_lines_total": total,
        "judged": total,          # all unit ter-assign, without truncasi
        "uncovered": 0,
        "partition_count": len(bins),
        "budget_lines": budget_lines, "budget_tokens": budget_tokens,
        "max_partitions": max_partitions,
        "oversize_partitions": sum(1 for b in bins if b["oversize"]),
        "partitions": partitions,
    }
    return manifest, ok


# ---------------------------------------------------------------- CLI

def _emit(manifest, out, protected):
    if _estimate_json_bytes(manifest) > MAX_OUTPUT_BYTES:
        raise InputError(
            f"manifest exceed cap output {MAX_OUTPUT_BYTES} byte "
            "(amplifikasi rejected, not cut silent-silent)")
    text = json.dumps(manifest, ensure_ascii=False, indent=2,
                      sort_keys=False) + "\n"
    if len(text.encode("utf-8")) > MAX_OUTPUT_BYTES:
        raise InputError(f"manifest exceed cap output "
                         f"{MAX_OUTPUT_BYTES} byte")
    if out:
        guard_output(Path(out), "--out", protected)
        write_output(Path(out), text)
    sys.stdout.write(text)


def cmd_verify(args):
    diff_files = parse_diff(read_text(args.diff, "diff"))
    manifest_map = load_manifest_map(args.manifest) if args.manifest else None
    covered = parse_prompt(read_text(args.prompt, "prompt"),
                           diff_files, manifest_map)
    manifest, ok = verify(diff_files, covered, args.strict_extra)
    protected = [(args.diff, "--diff"), (args.prompt, "--prompt")]
    if args.manifest:
        protected.append((args.manifest, "--manifest"))
    _emit(manifest, args.out, protected)
    if manifest["uncovered"]:
        print(f"uncovered={manifest['uncovered']} from "
              f"{manifest['changed_lines_total']} — packet TIDAK judge "
              "all line change", file=sys.stderr)
    return 0 if ok else 1


def cmd_partition(args):
    diff_files = parse_diff(read_text(args.diff, "diff"))
    manifest, ok = partition(diff_files, args.budget_lines,
                             args.budget_tokens, args.partitions)
    _emit(manifest, args.out, [(args.diff, "--diff")])
    if not ok:
        print(f"partition_count={manifest['partition_count']} exceed "
              f"--partitions {args.partitions} — not cut",
              file=sys.stderr)
    return 0 if ok else 1


# ---------------------------------------------------------------- self-test

_DIFF_MULTI = """diff --git a/src/a.py b/src/a.py
index 111..222 100644
--- a/src/a.py
+++ b/src/a.py
@@ -2.1 +2.2 @@
-old
+new1
+new2
@@ -10,0 +11,1 @@
+added
diff --git a/src/b.py b/src/b.py
--- a/src/b.py
+++ b/src/b.py
@@ -1.1 +0.0 @@
-gone
"""


def self_test():
    checks = []

    def check(name, cond):
        if not cond:
            raise AssertionError(f"self-test fail: {name}")
        checks.append(name)

    def expect_error(name, fn):
        try:
            fn()
        except InputError:
            checks.append(name)
            return
        raise AssertionError(f"self-test fail (without InputError): {name}")

    files = parse_diff(_DIFF_MULTI)
    check("multi-file terparse 2 file", len(files) == 2)
    ids = set()
    for f in files:
        ids.update(f.identities())
    check("L_diff multi-file = 5", len(ids) == 5)
    check("identity + path new", ("+", "src/a.py", 2) in ids
          and ("+", "src/a.py", 3) in ids and ("+", "src/a.py", 11) in ids)
    check("identity - path old", ("-", "src/a.py", 2) in ids
          and ("-", "src/b.py", 1) in ids)
    prompt = ("F1:L002|new1\nF1:L003|+|new2\nF1:L011|added\n"
              "F1:L002:-|old\nF2:L001:-|gone\n")
    man, ok = verify(files, parse_prompt(prompt, files))
    check("verify full uncovered=0 ok", ok and man["uncovered"] == 0
          and man["judged"] == 5 and man["changed_lines_total"] == 5)
    man, ok = verify(files, parse_prompt("F1:L002|new1\n", files))
    check("verify partial uncovered=4 not ok",
          not ok and man["uncovered"] == 4 and len(man["uncovered_list"]) == 4)
    # spoof: label in middle content / ter-escape not is calculated
    spoof = ("prose F1:L002|false\nF1:L003|content L011[|] ter-escape\n"
             "  F1:L011|indentasi not label\n")
    cov = parse_prompt(spoof, files)
    check("spoof middle/escape/indentasi not is calculated",
          cov == {("+", "src/a.py", 3)})
    # duplicate label not menggandakan judged
    man, ok = verify(files, parse_prompt(prompt + prompt, files))
    check("label duplicate didedup", ok and man["judged"] == 5)
    # extra reported; strict-extra fatal
    man, ok = verify(files, parse_prompt(prompt + "F1:L099|hantu\n", files))
    check("extra reported not fatal", ok and man["extra"] == 1)
    man, ok = verify(files, parse_prompt(prompt + "F1:L099|hantu\n", files),
                     strict_extra=True)
    check("strict-extra fatal", not ok and man["extra"] == 1)
    expect_error("label F not known rejected",
                 lambda: parse_prompt("F9:L001|x\n", files))
    expect_error("label line 0 rejected",
                 lambda: parse_prompt("F1:L000|x\n", files))
    # index locus: header + Lnnn|
    locus = ('=== F1 "src/a.py" lines=11 sha256=' + "a" * 64 + "\n"
             "L002|new1\nL003|new2\nL011|added\nL002:-|old\n"
             '=== F2 "src/b.py" lines=0 sha256=' + "b" * 64 + "\n"
             "L001:-|gone\n")
    man, ok = verify(files, parse_prompt(locus, files))
    check("packet index locus uncovered=0", ok and man["uncovered"] == 0)
    expect_error("conflict header vs manifest rejected",
                 lambda: parse_prompt(locus, files, {1: "lain.py"}))
    man, ok = verify(files, parse_prompt(locus, files,
                                         {1: "src/a.py", 2: "src/b.py"}))
    check("manifest match header accepted", ok)

    # rename pure / delete / binary / mode = unit meta must covered
    diff_meta = """diff --git a/old.py b/new.py
similarity index 100%
rename from old.py
rename to new.py
diff --git a/del.py b/del.py
deleted file mode 100644
--- a/del.py
+++ /dev/null
@@ -1.2 +0.0 @@
-x
-y
diff --git a/img.png b/img.png
index 111..222 100644
Binary files a/img.png and b/img.png differ
diff --git a/run.sh b/run.sh
old mode 100644
new mode 100755
"""
    mf = parse_diff(diff_meta)
    mids = set()
    for f in mf:
        mids.update(f.identities())
    check("rename meta", ("meta", "new.py", "rename") in mids)
    check("binary meta", ("meta", "img.png", "binary") in mids)
    check("mode meta", ("meta", "run.sh", "mode") in mids)
    check("delete line -", ("-", "del.py", 1) in mids
          and ("-", "del.py", 2) in mids)
    man, ok = verify(mf, parse_prompt(
        "F1:META:rename|old.py->new.py\nF2:L001:-|x\nF2:L002:-|y\n"
        "F3:META:binary|img.png\nF4:META:mode|run.sh\n", mf))
    check("meta covered uncovered=0", ok and man["uncovered"] == 0)
    man, ok = verify(mf, parse_prompt("F2:L001:-|x\nF2:L002:-|y\n", mf))
    check("meta not covered = uncovered 3", not ok and man["uncovered"] == 3)
    expect_error("META type foreign rejected",
                 lambda: parse_prompt("F1:META:ajaib|x\n", mf))
    # rename + ubah: meta rename remain must + line is judged
    diff_ren_mod = """diff --git a/o.py b/n.py
similarity index 90%
rename from o.py
rename to n.py
--- a/o.py
+++ b/n.py
@@ -1.1 +1.1 @@
-a
+b
"""
    rf = parse_diff(diff_ren_mod)
    man, ok = verify(rf, parse_prompt("F1:L001|b\nF1:L001:-|a\n", rf))
    check("rename+ubah without META uncovered=1",
          not ok and man["uncovered"] == 1)
    # file new / hunk empty / without newline
    diff_new = """diff --git a/n.py b/n.py
new file mode 100644
--- /dev/null
+++ b/n.py
@@ -0.0 +1.1 @@
+halo
\\ No newline at end of file
diff --git a/e.py b/e.py
--- a/e.py
+++ b/e.py
@@ -5.0 +5.0 @@
"""
    nf = parse_diff(diff_new)
    man, ok = verify(nf, parse_prompt("F1:L001|halo\n", nf))
    check("B1 hunk empty without META uncovered=1 (index)",
          not ok and man["uncovered"] == 1
          and man["uncovered_list"][0]["meta"] == "index")
    man, ok = verify(nf, parse_prompt("F1:L001|halo\nF2:META:index|e.py\n", nf))
    check("file new + hunk empty META index uncovered=0",
          ok and man["uncovered"] == 0)
    check("diff empty = 0 line", verify(parse_diff(""), set())[1]
          and verify(parse_diff(""), set())[0]["changed_lines_total"] == 0)
    # context -U3 not is calculated change
    diff_ctx = """diff --git a/c.py b/c.py
--- a/c.py
+++ b/c.py
@@ -1.3 +1.3 @@
 same
-old
+new
 same2
"""
    cf = parse_diff(diff_ctx)
    man, ok = verify(cf, parse_prompt("F1:L002|baru\nF1:L002:-|lama\n", cf))
    check("context not is calculated change", ok
          and man["changed_lines_total"] == 2)
    # content line diawali ++ / -- remain line change (count hunk memerintah)
    diff_plus = """diff --git a/p.py b/p.py
--- a/p.py
+++ b/p.py
@@ -1.1 +1.1 @@
---minus
+++plus
"""
    pf = parse_diff(diff_plus)
    check("content ++/-- counted", len(pf[0].identities()) == 2)
    # path ber-space + C-quoting
    diff_q = 'diff --git "a/sp ace.py" "b/sp ace.py"\n' \
             '--- "a/sp ace.py"\n+++ "b/sp ace.py"\n@@ -1.0 +2.1 @@\n+x\n'
    qf = parse_diff(diff_q)
    check("path C-quoted ber-space", qf[0].path == "sp ace.py")
    # count hunk lie -> fail-closed
    expect_error("hunk less badan rejected", lambda: parse_diff(
        "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1.2 +1.2 @@\n-a\n+b\n"))
    expect_error("hunk kelebihan badan rejected", lambda: parse_diff(
        "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1.1 +1.1 @@\n-a\n-b\n+c\n"))
    expect_error("line foreign in hunk rejected", lambda: parse_diff(
        "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1.1 +1.1 @@\n?strange\n"))
    expect_error("identity duplicate rejected", lambda: parse_diff(
        _DIFF_MULTI + _DIFF_MULTI.split("diff --git a/src/b.py")[0]
        .replace("diff --git a/src/a.py b/src/a.py",
                 "diff --git a/src/a.py b/src/a.py")))
    expect_error("diff combined rejected", lambda: parse_diff(
        "diff --cc x\n--- a/x\n+++ b/x\n"))
    expect_error("copy rejected", lambda: parse_diff(
        "diff --git a/x b/y\ncopy from x\ncopy to y\n"))
    # cap DoS (constant is lowered temporary)
    g = globals()
    saved = (g["MAX_CHANGED_LINES"], g["MAX_FILES"], g["MAX_PROMPT_LINES"])
    try:
        g["MAX_CHANGED_LINES"] = 3
        expect_error("cap line change", lambda: parse_diff(_DIFF_MULTI))
        g["MAX_CHANGED_LINES"] = saved[0]
        g["MAX_FILES"] = 1
        expect_error("cap file", lambda: parse_diff(_DIFF_MULTI))
        g["MAX_FILES"] = saved[1]
        g["MAX_PROMPT_LINES"] = 2
        expect_error("cap line prompt",
                     lambda: parse_prompt(prompt, files))
    finally:
        g["MAX_CHANGED_LINES"], g["MAX_FILES"], g["MAX_PROMPT_LINES"] = saved

    # partition: budget, without truncasi, oversize, deterministic permutation
    man, ok = partition(files, budget_lines=2)
    check("partition budget2 ok", ok and man["uncovered"] == 0
          and man["judged"] == man["changed_lines_total"] == 5)
    check("partition no bin > budget (except oversize)",
          all(p["lines"] <= 2 or p["oversize"] for p in man["partitions"]))
    check("partition count unit intact",
          sum(len(p["units"]) for p in man["partitions"]) == 3)
    man_k, ok = partition(files, budget_lines=2, max_partitions=1)
    check("partition k not load not ok without truncasi",
          not ok and man_k["judged"] == 5)
    man_o, ok = partition(files, budget_lines=1)
    check("unit oversize partisi itself bertanda",
          ok and man_o["oversize_partitions"] >= 1
          and any(p["oversize"] and p["lines"] == 3
                  for p in man_o["partitions"]))
    man_t, ok = partition(files, budget_tokens=10)
    check("partition budget token", ok and man_t["partition_count"] >= 2)
    expect_error("partition without budget rejected",
                 lambda: partition(files))
    expect_error("partition budget 0 rejected",
                 lambda: partition(files, budget_lines=0))
    expect_error("partition budget bool rejected",
                 lambda: partition(files, budget_lines=True))
    # permutation sequence file -> partisi identical (key canonical)
    blocks = _DIFF_MULTI.split("diff --git ")
    permuted = "diff --git " + blocks[2] + "diff --git " + blocks[1]
    man_a, _ = partition(parse_diff(_DIFF_MULTI), budget_lines=2)
    man_b, _ = partition(parse_diff(permuted), budget_lines=2)
    check("partition deterministic thd permutation file",
          man_a["partitions"] == man_b["partitions"])
    man_a2, _ = partition(parse_diff(_DIFF_MULTI), budget_lines=2)
    check("partition deterministic rerun", man_a == man_a2)

    # ---- regression EGM B1: file empty create/delete/index-only ----
    diff_empty = """diff --git a/empty_new.py b/empty_new.py
new file mode 100644
index 0000000..e69de29
diff --git a/empty_del.py b/empty_del.py
deleted file mode 100644
index e69de29..0000000
diff --git a/touched.py b/touched.py
index 1111111..2222222 100644
"""
    ef = parse_diff(diff_empty)
    man, ok = verify(ef, parse_prompt("", ef))
    check("B1 empty create/delete/index uncovered=3 not 0",
          not ok and man["uncovered"] == 3
          and man["changed_lines_total"] == 3)
    man, ok = verify(ef, parse_prompt(
        "F1:META:create|empty_new.py\nF2:META:delete|empty_del.py\n"
        "F3:META:index|touched.py\n", ef))
    check("B1 META create/delete/index covered uncovered=0",
          ok and man["uncovered"] == 0)
    # create/delete empty force ---/+++ /dev/null without hunk
    ef2 = parse_diff("diff --git a/e.py b/e.py\nnew file mode 100644\n"
                     "--- /dev/null\n+++ b/e.py\n")
    check("B1 create empty /dev/null meta create",
          ef2[0].identities() == [("meta", "e.py", "create")])
    ef3 = parse_diff("diff --git a/e.py b/e.py\ndeleted file mode 100644\n"
                     "--- a/e.py\n+++ /dev/null\n")
    check("B1 delete empty /dev/null meta delete",
          ef3[0].identities() == [("meta", "e.py", "delete")])
    man_p, ok = partition(ef, budget_lines=10)
    check("B1 partition load 3 unit meta empty",
          ok and man_p["changed_lines_total"] == 3
          and sum(len(x["units"]) for x in man_p["partitions"]) == 3)

    # ---- regression minor: rename+recreate path old valid must pass ----
    diff_rr = """diff --git a/a.py b/b.py
similarity index 90%
rename from a.py
rename to b.py
--- a/a.py
+++ b/b.py
@@ -1.1 +1.1 @@
-old
+new
diff --git a/a.py b/a.py
new file mode 100644
--- /dev/null
+++ b/a.py
@@ -0.0 +1.1 @@
+fresh
"""
    rrf = parse_diff(diff_rr)
    rr_prompt = ("F1:META:rename|a.py->b.py\nF1:L001|baru\n"
                 "F1:L001:-|lama\nF2:L001|segar\n")
    man, ok = verify(rrf, parse_prompt(rr_prompt, rrf))
    check("rename+recreate sequence diff pass uncovered=0",
          ok and man["uncovered"] == 0)
    # through manifest/header path: role +/- distinguishing a.py old vs new
    man, ok = verify(rrf, parse_prompt(rr_prompt, rrf,
                                       {1: "b.py", 2: "a.py"}))
    check("rename+recreate through manifest pass", ok and man["uncovered"] == 0)
    # delete+create path same
    diff_dc = """diff --git a/x.py b/x.py
deleted file mode 100644
--- a/x.py
+++ /dev/null
@@ -1.1 +0.0 @@
-old
diff --git a/x.py b/x.py
new file mode 100644
--- /dev/null
+++ b/x.py
@@ -0.0 +1.1 @@
+new
"""
    dcf = parse_diff(diff_dc)
    man, ok = verify(dcf, parse_prompt("F1:L001:-|lama\nF2:L001|baru\n", dcf))
    check("delete+create path same pass", ok and man["uncovered"] == 0)
    man, ok = verify(dcf, parse_prompt("F1:L001:-|lama\nF2:L001|baru\n",
                                       dcf, {1: "x.py", 2: "x.py"}))
    check("delete+create manifest role side pass",
          ok and man["uncovered"] == 0)

    # ---- regression B3: cap hunk Global + unit + output ----
    g2 = globals()
    saved_h = g2["MAX_HUNKS"]
    try:
        g2["MAX_HUNKS"] = 2
        expect_error("B3 MAX_HUNKS global cross file",
                     lambda: parse_diff(_DIFF_MULTI))
    finally:
        g2["MAX_HUNKS"] = saved_h
    saved_u = g2["MAX_UNITS"]
    try:
        g2["MAX_UNITS"] = 2
        expect_error("B3 cap unit partisi global",
                     lambda: partition(files, budget_lines=2))
    finally:
        g2["MAX_UNITS"] = saved_u
    saved_o = g2["MAX_OUTPUT_BYTES"]
    try:
        g2["MAX_OUTPUT_BYTES"] = 10
        expect_error("B3 cap output manifest",
                     lambda: _emit({"kind": "x", "data": "y" * 100},
                                   None, []))
    finally:
        g2["MAX_OUTPUT_BYTES"] = saved_o
    check("B3 estimate output path repeatedly counted per unit",
          _estimate_json_bytes({"u": [{"path": "p" * 100}] * 10}) > 1000)

    # ---- regression minor: token calculating context ----
    diff_ctx_big = ("diff --git a/c.py b/c.py\n--- a/c.py\n+++ b/c.py\n"
                    "@@ -1.2 +1.2 @@\n " + "k" * 400 + "\n-lama\n+baru\n")
    man_c, ok = partition(parse_diff(diff_ctx_big), budget_tokens=100000)
    check("token context follow is calculated (>100 from context 400 char)",
          ok and man_c["partitions"][0]["tokens_est"] > 100)

    # ---- regression minor: number giant cap digit ----
    expect_error("number giant label rejected InputError",
                 lambda: parse_prompt("F1:L" + "9" * 5000 + "|x\n", files))
    expect_error("number giant F rejected InputError",
                 lambda: parse_prompt("F" + "9" * 5000 + ":L001|x\n", files))
    expect_error("number giant hunk rejected InputError", lambda: parse_diff(
        "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -" + "9" * 5000
        + ",1 +1.1 @@\n-a\n+b\n"))
    expect_error("manifest number giant rejected", lambda: _strict_json_loads(
        '{"files": [{"file_id": "F1", "path": "x", "n": ' + "9" * 5000 + "}]}",
        "manifest"))
    expect_error("manifest duplicate-key rejected", lambda: _strict_json_loads(
        '{"a": 1, "a": 2}', "manifest"))
    expect_error("manifest NaN rejected",
                 lambda: _strict_json_loads('{"a": NaN}', "manifest"))

    # ---- regression B3/minor: partisi near-linear + tie deterministic ----
    # many unit 1 line budget 1: FFD naif quadratic, segment tree fast
    many = "".join(
        f"diff --git a/f{i}.py b/f{i}.py\n--- a/f{i}.py\n+++ b/f{i}.py\n"
        f"@@ -1.0 +1.1 @@\n+x{i}\n" for i in range(3000))
    # Hour check durasi (N7f, pattern N7d): threshold main process_time
    # (second CPU, threshold same <5) so that load external machine
    # together not make red false; regression quadratic
    # remain raise CPU. Wall perf_counter loose <50 (10x)
    # as anti-hang; its second recorded in name check.
    import time as _time
    _cpu0 = _time.process_time()
    _wall0 = _time.perf_counter()
    man_m, ok = partition(parse_diff(many), budget_lines=1)
    _cpu = _time.process_time() - _cpu0
    _wall = _time.perf_counter() - _wall0
    check("B3 partisi 3000 unit budget1 near-linear "
          f"(CPU<5 dtk, wall<50) [cpu={_cpu:.3f} wall={_wall:.3f}]",
          ok and man_m["partition_count"] == 3000
          and _cpu < 5 and _wall < 50)
    # first-fit segment tree = first-fit naif at case campur
    man_ff, ok = partition(parse_diff(many[:0] + _DIFF_MULTI),
                           budget_lines=2, budget_tokens=1000)
    check("B3 segment-tree first-fit result same budget campur",
          ok and man_ff["judged"] == 5)
    # tie: delete+create path same, permutation block -> partisi identical
    blocks_dc = diff_dc.split("diff --git ")
    perm_dc = "diff --git " + blocks_dc[2] + "diff --git " + blocks_dc[1]
    man_dc_a, _ = partition(parse_diff(diff_dc), budget_lines=1)
    man_dc_b, _ = partition(parse_diff(perm_dc), budget_lines=1)
    check("tie partisi delete+create deterministic thd permutation",
          man_dc_a["partitions"] == man_dc_b["partitions"])
    # resolve many file x many label not quadratic
    _cpu0 = _time.process_time()
    _wall0 = _time.perf_counter()
    cov_many = parse_prompt(
        "".join(f"F{i + 1}:L001|x\n" for i in range(3000)),
        parse_diff(many))
    _cpu = _time.process_time() - _cpu0
    _wall = _time.perf_counter() - _wall0
    check("B3 resolve prompt 3000x3000 near-linear "
          f"(CPU<5 dtk, wall<50) [cpu={_cpu:.3f} wall={_wall:.3f}]",
          len(cov_many) == 3000 and _cpu < 5 and _wall < 50)


    # CLI + guard_output + FIFO through file sungguhan
    import subprocess
    here = Path(__file__).resolve()
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "d.diff").write_text(_DIFF_MULTI)
        (td / "p.txt").write_text(prompt)
        r = subprocess.run([sys.executable, str(here), "verify",
                            "--diff", str(td / "d.diff"),
                            "--prompt", str(td / "p.txt"),
                            "--out", str(td / "m.json")],
                           capture_output=True, text=True, timeout=60)
        check("CLI verify exit 0 + manifest written",
              r.returncode == 0 and (td / "m.json").exists()
              and json.loads(r.stdout)["uncovered"] == 0)
        r = subprocess.run([sys.executable, str(here), "verify",
                            "--diff", str(td / "d.diff"),
                            "--prompt", str(td / "p.txt"),
                            "--out", str(td / "m.json")],
                           capture_output=True, text=True, timeout=60)
        check("CLI rerun overwrite manifest sejenis may", r.returncode == 0)
        (td / "p2.txt").write_text("F1:L002|new1\n")
        r = subprocess.run([sys.executable, str(here), "verify",
                            "--diff", str(td / "d.diff"),
                            "--prompt", str(td / "p2.txt")],
                           capture_output=True, text=True, timeout=60)
        check("CLI uncovered exit 1", r.returncode == 1
              and json.loads(r.stdout)["uncovered"] == 4)
        r = subprocess.run([sys.executable, str(here), "verify",
                            "--diff", str(td / "d.diff"),
                            "--prompt", str(td / "p.txt"),
                            "--out", str(td / "d.diff")],
                           capture_output=True, text=True, timeout=60)
        check("guard_output reject overwrite input exit 2", r.returncode == 2)
        (td / "penting.txt").write_text("do not timpa")
        r = subprocess.run([sys.executable, str(here), "partition",
                            "--diff", str(td / "d.diff"),
                            "--budget-lines", "2",
                            "--out", str(td / "penting.txt")],
                           capture_output=True, text=True, timeout=60)
        check("guard_output reject file arbitrary exit 2",
              r.returncode == 2
              and (td / "penting.txt").read_text() == "do not timpa")
        if hasattr(os, "mkfifo"):
            os.mkfifo(td / "fifo")
            r = subprocess.run([sys.executable, str(here), "verify",
                                "--diff", str(td / "fifo"),
                                "--prompt", str(td / "p.txt")],
                               capture_output=True, text=True, timeout=60)
            check("FIFO rejected without hang exit 2", r.returncode == 2)
        r = subprocess.run([sys.executable, str(here), "partition",
                            "--diff", str(td / "d.diff"),
                            "--budget-lines", "2", "--partitions", "1"],
                           capture_output=True, text=True, timeout=60)
        check("CLI partition k not load exit 1", r.returncode == 1)
    print(f"self-test: OK (hunk_accounting: {len(checks)} inspection)")
    return 0


def _budget_arg(text):
    if not text.isdigit() or len(text) > MAX_DIGITS:
        raise argparse.ArgumentTypeError(
            f"number not valid/too long: {text[:40]!r}")
    return int(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("verify")
    p.add_argument("--diff", required=True)
    p.add_argument("--prompt", required=True)
    p.add_argument("--manifest", default=None)
    p.add_argument("--strict-extra", action="store_true")
    p.add_argument("--out", default=None)
    p = sub.add_parser("partition")
    p.add_argument("--diff", required=True)
    p.add_argument("--budget-lines", type=_budget_arg, default=None)
    p.add_argument("--budget-tokens", type=_budget_arg, default=None)
    p.add_argument("--partitions", type=_budget_arg, default=None)
    p.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    try:
        if args.self_test:
            return self_test()
        if args.cmd == "verify":
            return cmd_verify(args)
        if args.cmd == "partition":
            return cmd_partition(args)
        ap.print_usage(sys.stderr)
        return 2
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 2
    except Exception as exc:  # fail-closed: do not bocorkan traceback
        print(f"error: failure not terduga: {type(exc).__name__}: {exc}",
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
