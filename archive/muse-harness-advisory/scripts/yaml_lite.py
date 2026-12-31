#!/usr/bin/env python3
"""Parser YAML subset minimal (stdlib only) for judge-harness v1.2.

HANYA subset this that supported — deliberately, so that parser small and
its behavior can is tested full:
- mapping `key: value` nested based on indentasi (2 space),
- list `- item` (scalar, or mapping that its key start in line `-`),
- list mapping nested,
- value scalar plain, 'quote single', or "quote double" (escape \\, \",
  \n, and '' in quote single),
- comment `#` outside quote, line empty ignored,
- scalar plain `true`/`false`/`null`/`~`/number dikenali its type.

TIDAK supported (fail with ValueError): anchor/alias (&, *), flow
collection ({}, []), block scalar (|, >), tag (!), key kompleks (?),
multi-document (---). If file use feature that, write repeat to subset.
"""
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


class YamlLiteError(ValueError):
    pass


# F-5 (S1.8b, v1.4 fix12b): limit depth nesting explicit. Parser this
# rekursif (2 frame Python per level nesting); without limit, document 500
# level menabrak recursion limit and dead RecursionError (traceback).
# 300 level must remain terurai (stress S1.8) — limit 400 giving space
# above that sambil keeping frame (~800) far below limit default
# 1000. If limit this tercapai, load() fail with YamlLiteError
# clean, not RecursionError.
BATAS_KEDALAMAN = 400

# Fuzz parser: cap number + size. Integer 10.000 digit first
# throw ValueError limit digit Python (not YamlLiteError);
# float giant become inf silent-silent.
BATAS_DIGIT_INT = 19
BATAS_PANJANG_FLOAT = 64
BATAS_BYTE = 2 * 1024 * 1024
# Homoglyph Cyrillic/Yunani that menyerupai letter Latin + zero-width:
# key critical (criteria/id/severity) must not disamarkan.
_HOMOGLYPH = set(
    "\u0430\u0435\u043e\u0440\u0441\u0445\u0443\u0456\u0458"
    "\u0410\u0412\u0415\u041a\u041c\u041d\u041e\u0420\u0421\u0422\u0425"
    "\u03b1\u03bf\u03c1\u03c4\u03c5\u03c7\u0391\u0392\u0395\u0397"
    "\u0399\u039a\u039c\u039d\u039f\u03a1\u03a4\u03a7\u0396"
    "\u200b\u200c\u200d\ufeff")


def _strip_comment(line):
    in_s = in_d = False
    for i, ch in enumerate(line):
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d and (i == 0 or line[i - 1] in " \t"):
            return line[:i].rstrip()
    return line.rstrip()


def _scalar(token):
    token = token.strip()
    if token == "":
        return None
    if len(token) >= 2 and token[0] == '"' and token[-1] == '"':
        body = token[1:-1]
        out, i = [], 0
        while i < len(body):
            c = body[i]
            if c == "\\" and i + 1 < len(body):
                nxt = body[i + 1]
                out.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(nxt, nxt))
                i += 2
            else:
                out.append(c)
                i += 1
        return "".join(out)
    if len(token) >= 2 and token[0] == "'" and token[-1] == "'":
        return token[1:-1].replace("''", "'")
    if token in ("true", "True", "TRUE"):
        return True
    if token in ("false", "False", "FALSE"):
        return False
    if token in ("null", "Null", "NULL", "~"):
        return None
    if re.fullmatch(r"[+-]?\d+", token):
        if len(token.lstrip("+-")) > BATAS_DIGIT_INT:
            raise YamlLiteError(
                f"integer exceed {BATAS_DIGIT_INT} digit: "
                f"{token[:20]}...")
        return int(token)
    if re.fullmatch(r"[+-]?\d+\.\d+", token):
        if len(token) > BATAS_PANJANG_FLOAT:
            raise YamlLiteError("float too long")
        nilai = float(token)
        if not math.isfinite(nilai):
            raise YamlLiteError(f"float not until: {token[:20]}...")
        return nilai
    if token[0] in "&*!{}[]|>?":
        raise YamlLiteError(f"feature YAML not supported in subset this: {token!r}")
    return token


def _lines(text):
    out = []
    for raw in text.splitlines():
        line = _strip_comment(raw)
        if not line.strip():
            continue
        if "\t" in line[: len(line) - len(line.lstrip())]:
            raise YamlLiteError("tab as indentasi not supported")
        indent = len(line) - len(line.lstrip(" "))
        out.append((indent, line.strip()))
    return out


def _split_key(line):
    """Pisah 'key: value' / 'key:' — key plain without space/quote."""
    m = re.match(r"^([^:\s][^:]*?):(?:\s+(.*))?$", line)
    if not m:
        raise YamlLiteError(f"line not mapping: {line!r}")
    key = m.group(1).strip()
    if any(c in _HOMOGLYPH or c == "\x00" for c in key):
        raise YamlLiteError(
            f"key load homoglyph/zero-width/null: {key!r}")
    return key, (m.group(2) or "")


def _parse_block(lines, i, indent, kedalaman=0):
    if kedalaman > BATAS_KEDALAMAN:
        raise YamlLiteError(
            f"depth nesting YAML exceed limit {BATAS_KEDALAMAN} level")
    if i >= len(lines):
        return None, i
    ind, content = lines[i]
    if ind < indent:
        return None, i
    if content == "-" or content.startswith("- "):
        return _parse_list(lines, i, ind, kedalaman)
    return _parse_map(lines, i, ind, kedalaman)


def _parse_map(lines, i, indent, kedalaman=0):
    out = {}
    while i < len(lines):
        ind, content = lines[i]
        if ind != indent or content == "-" or content.startswith("- "):
            break
        key, val = _split_key(content)
        if key in out:
            raise YamlLiteError(f"key duplicate: {key!r}")
        if val != "":
            out[key] = _scalar(val)
            i += 1
            continue
        # value nested: line following berindentasi more in, or
        # list at indentasi that equal to key
        if i + 1 < len(lines):
            nind, ncontent = lines[i + 1]
            if nind > indent:
                val2, i = _parse_block(lines, i + 1, nind, kedalaman + 1)
                out[key] = val2
                continue
            if nind == indent and (ncontent == "-" or ncontent.startswith("- ")):
                val2, i = _parse_list(lines, i + 1, nind, kedalaman + 1)
                out[key] = val2
                continue
        out[key] = None
        i += 1
    return out, i


def _parse_list(lines, i, indent, kedalaman=0):
    out = []
    while i < len(lines):
        ind, content = lines[i]
        if ind != indent or not (content == "-" or content.startswith("- ")):
            break
        rest = content[1:].strip()
        if rest == "":
            # item nested in line following
            if i + 1 < len(lines) and lines[i + 1][0] > indent:
                val, i = _parse_block(lines, i + 1, lines[i + 1][0], kedalaman + 1)
                out.append(val)
                continue
            out.append(None)
            i += 1
            continue
        if re.match(r"^[^:\s][^:]*?:(?:\s+.*)?$", rest):
            # item mapping: key first inline, its remainder in indent+2
            key, val = _split_key(rest)
            item = {}
            if val != "":
                item[key] = _scalar(val)
                i += 1
            else:
                if i + 1 < len(lines) and lines[i + 1][0] > indent:
                    v, i = _parse_block(lines, i + 1, lines[i + 1][0], kedalaman + 1)
                    item[key] = v
                else:
                    item[key] = None
                    i += 1
            # key continuation mapping this exists in indent+2
            while i < len(lines) and lines[i][0] == indent + 2:
                k2, v2 = _split_key(lines[i][1])
                if k2 in item:
                    raise YamlLiteError(f"key duplicate: {k2!r}")
                if v2 != "":
                    item[k2] = _scalar(v2)
                    i += 1
                else:
                    if i + 1 < len(lines) and lines[i + 1][0] > indent + 2:
                        v3, i = _parse_block(lines, i + 1, lines[i + 1][0], kedalaman + 1)
                        item[k2] = v3
                    else:
                        item[k2] = None
                        i += 1
            out.append(item)
            continue
        out.append(_scalar(rest))
        i += 1
    return out, i


def load(text):
    if not isinstance(text, str):
        raise YamlLiteError("input YAML not text")
    if len(text.encode("utf-8", "surrogatepass")) > BATAS_BYTE:
        raise YamlLiteError(f"YAML exceed limit {BATAS_BYTE} byte")
    if text.startswith("\ufeff"):
        raise YamlLiteError("BOM rejected")
    if "\x00" in text:
        raise YamlLiteError("null byte rejected")
    lines = _lines(text)
    if not lines:
        return None
    value, i = _parse_block(lines, 0, lines[0][0])
    if i != len(lines):
        raise YamlLiteError(f"line not terurai in line {i + 1}: {lines[i][1]!r}")
    return value


def load_file(path):
    # File regular ber-cap: FIFO/device not menggantung.
    from safe_io import SafeIOError, read_regular_text
    try:
        teks = read_regular_text(path, BATAS_BYTE, "file YAML")
    except SafeIOError as exc:
        # Caller old arrest YamlLiteError only.
        raise YamlLiteError(str(exc)) from exc
    return load(teks)


def self_test():
    doc = """
# comment
version: "1.2"
active: true
empty: null
count: 17
criteria:
  - id: K-TEST-03
    severity: blocker
    pass: "number match"
    fail: 'number mismatch'
  - id: K-DOC-01
    severity: document
    pass: document match
    fail: document stale
expect:
  verdict: TIDAK VALID
  blockers:
    - criterion: K-TEST-03
      locus: README.md
list-word:
  - one
  - two
"""
    d = load(doc)
    assert d["version"] == "1.2", d
    assert d["aktif"] is True and d["kosong"] is None and d["jumlah"] == 17, d
    assert len(d["criteria"]) == 2, d
    assert d["criteria"][0]["id"] == "K-TEST-03", d
    assert d["criteria"][1]["gagal"] == "document stale", d
    assert d["expect"]["verdict"] == "TIDAK VALID", d
    assert d["expect"]["blockers"][0]["locus"] == "README.md", d
    assert d["daftar-kata"] == ["satu", "dua"], d
    # feature not supported must fail
    for bad in ["a: {x: 1}\n", "a: &j \"x\"\n", "a: |\n  text\n", "a: [1, 2]\n"]:
        try:
            load(bad)
        except YamlLiteError:
            pass
        else:
            raise AssertionError(f"should fail: {bad!r}")
    # key duplicate fail
    try:
        load("a: 1\na: 2\n")
    except YamlLiteError:
        pass
    else:
        raise AssertionError("key duplicate not fail")
    # F-5 (S1.8b, v1.4 fix12b): limit depth nesting explicit —
    # 300 level remain terurai (stress S1.8), 500 level fail clean
    # with YamlLiteError (not RecursionError).
    def _sarang(n):
        garis = []
        for i in range(n):
            garis.append("  " * i + f"k{i}:")
        garis.append("  " * n + "v: 1")
        return "\n".join(garis) + "\n"

    d300 = load(_sarang(300))
    assert d300["k0"]["k1"]["k2"] is not None, "nesting 300 fail terurai"
    d400 = load(_sarang(400))
    assert d400["k0"] is not None, "nesting 400 (exact in limit) fail terurai"
    try:
        load(_sarang(500))
    except YamlLiteError as exc:
        assert "kedalaman" in str(exc), exc
    else:
        raise AssertionError("nesting 500 not fail")
    # Fuzz parser: overflow/BOM/null/homoglyph fail YamlLiteError.
    for bad in ["a: " + "9" * 10000 + "\n",
                "a: " + "9" * 400 + ".5\n",
                "\ufeffa: 1\n",
                "a: x\x00y\n",
                "crit\u0435ria: 1\n",
                "a\u200b: 1\n"]:
        try:
            load(bad)
        except YamlLiteError:
            pass
        else:
            raise AssertionError(f"should fail: {bad[:30]!r}")
    print("self-test: OK (yaml_lite: mapping, list, quote, type, rejection feature)")
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(self_test())
