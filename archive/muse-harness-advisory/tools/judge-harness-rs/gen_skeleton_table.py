#!/usr/bin/env python3
"""Generate src/skeleton_table.rs from unicodedata Python (pin version).

Skeleton veto judge_out.py is function per-codepoint: NFKD entire
text only mengurut repeat combining mark (ccc>0), and all mark that
discarded step first _skeleton, become kontribusi each codepoint
can ditabelkan exactly then merged sequentially. Table this arrest
entire behavior Python as is, not aproksimasi class:

- combining (ccc!=0) discarded; category Cf/Co/Cn/Cs/Mn/Me discarded
  (Mn/Cn including; Mc ccc=0 not alfanumerik -> space, except
  dekomposisi NFKD-nya produce other, follow Python);
- NFKD full (including dekomposisi multi-letter So/Sc/No and parenthesis
  parenthesized that become space separator token);
- homoglyph _HOMOGLYPH judge_out.py -> ASCII;
- alfanumerik Python (str.isalnum, not Alphabetic Rust) -> upper
  Python; besides that -> space. Hangul jamo is Lo alfanumerik
  (identity), not combining; suku word Hangul terdekomposisi
  algoritmik to jamo in side Rust (is verified in here per suku
  word, not ditabelkan one-one).

Two variant control Cc (pisah_control True/False) only different at
65 codepoint Cc that itself; generator thwart diri if exists
codepoint other that different antarvarian (e.g.. dekomposisi to Cc).

Pin: unicodedata.unidata_version must equal to UNICODE_PIN.
If Python/Unicode rise version, regenerasi table this and run
repeat sweep parity before merge; do not edit table hand.

Use: python3 gen_skeleton_table.py [--check]
--check ter-wire to CI: ci_local.py (full + quick, skipped with
pemberitahuan hard if unicodedata interpreter != pin) and
step not-conditional job rust-parity workflow CI (Python 3.12 =
Unicode 15.0.0) — drift table/homoglyph/Unicode thwart CI.
"""
import sys
import unicodedata
from pathlib import Path

UNICODE_PIN = "15.0.0"
HERE = Path(__file__).resolve().parent
OUT = HERE / "src" / "skeleton_table.rs"
sys.path.insert(0, str(HERE.parent.parent / "scripts"))
import judge_out  # noqa: E402  (source _HOMOGLYPH normatif)

_CC = frozenset(list(range(0x20)) + list(range(0x7F, 0xA0)))
_BUANG = frozenset(("Cf", "Co", "Cn", "Cs", "Mn", "Me"))


def _kontribusi():
    """-> list (codepoint, skeleton pisah_control=True) all scalar.

    Cc marked '\\x01' (space at variant pisah, missing at variant
    delete); marker never appear from codepoint other.
    """
    cps = [cp for cp in range(0x110000)
           if not 0xD800 <= cp <= 0xDFFF]
    # NFKD batch with separator NUL: pengurutan repeat canonical not
    # menyeberangi starter NUL, and mark that sorted repeat toh
    # discarded. Codepoint 0 (Cc) ditangani separate in early list.
    gabung = "\x00".join(chr(cp) for cp in cps[1:])
    dekomp = unicodedata.normalize("NFKD", gabung).split("\x00")
    assert len(dekomp) == len(cps) - 1
    def potong(ch):
        if unicodedata.combining(ch):
            return ""
        h = judge_out._HOMOGLYPH.get(ch, ch)
        kat = unicodedata.category(h)
        if kat in _BUANG:
            return ""
        if kat == "Cc":
            return "\x01"
        return h.upper() if h.isalnum() else " "

    hasil = [(0, "\x01")]
    for cp, d in zip(cps[1:], dekomp):
        hasil.append((cp, "".join(potong(ch) for ch in d)))
    return hasil


def _hangul(cp):
    """Dekomposisi suku word Hangul -> jamo (rumus Unicode)."""
    s = cp - 0xAC00
    keluar = chr(0x1100 + s // 588) + chr(0x1161 + (s % 588) // 28)
    if s % 28:
        keluar += chr(0x11A7 + s % 28)
    return keluar


def _rentang(cps):
    rentang = []
    for cp in cps:
        if rentang and cp == rentang[-1][1] + 1:
            rentang[-1][1] = cp
        else:
            rentang.append([cp, cp])
    return [(a, b) for a, b in rentang]


def _escape(s):
    keluar = []
    for ch in s:
        if ch == '"':
            keluar.append('\\"')
        elif ch == "\\":
            keluar.append("\\\\")
        elif 0x20 <= ord(ch) < 0x7F:
            keluar.append(ch)
        else:
            keluar.append("\\u{%x}" % ord(ch))
    return "".join(keluar)


def buat():
    if unicodedata.unidata_version != UNICODE_PIN:
        raise SystemExit(
            f"unicodedata {unicodedata.unidata_version} != pin "
            f"{UNICODE_PIN}; perbarui pin sadar + regenerasi + sweep")
    buang, spasi, peta = [], [], []
    for cp, out in _kontribusi():
        if "\x01" in out:
            # Only Cc itself that may carry marker variant.
            assert cp in _CC and out == "\x01", (hex(cp), out)
            continue
        if 0xAC00 <= cp <= 0xD7A3:
            assert out == _hangul(cp), (hex(cp), out)
            continue
        if out == "":
            buang.append(cp)
        elif out == " ":
            spasi.append(cp)
        elif out == chr(cp):
            pass  # identity: default Rust
        else:
            peta.append((cp, out))
    r_buang, r_spasi = _rentang(buang), _rentang(spasi)
    baris = [
        "//! Table skeleton veto judge_out — DIGENERATE, do not edit.",
        "//! Source: tools/judge-harness-rs/gen_skeleton_table.py from",
        f"//! unicodedata Python (Unicode {UNICODE_PIN}, dipin) + table",
        "//! homoglyph scripts/judge_out.py. Kontribusi per codepoint:",
        "//! MAP = output explicit; BUANG = missing (combining,",
        "//! Cf/Co/Cn/Cs/Mn/Me); SPACE = separator token (including Mc",
        "//! ccc=0); besides that identity (including Hangul jamo Lo).",
        "//! Suku word Hangul didekomposisi algoritmik in judge_out.rs.",
        "//! Cc ditangani caller (two variant pisah/delete control).",
        "",
        "#[allow(dead_code)]  // pin version, read generator/review",
        f'pub const UNICODE_VERSION: &str = "{UNICODE_PIN}";',
        "",
        f"pub static PETA: &[(u32, &str)] = &[  // {len(peta)} entry",
    ]
    baris += [f'    (0x{cp:04X}, "{_escape(out)}"),' for cp, out in peta]
    baris += ["];", ""]
    for nama, rentang in (("BUANG", r_buang), ("SPASI", r_spasi)):
        baris.append(
            f"pub static {nama}: &[(u32, u32)] = &[  // {len(rentang)} range")
        for i in range(0, len(rentang), 4):
            baris.append("    " + " ".join(
                f"(0x{a:04X}, 0x{b:04X})," for a, b in rentang[i:i + 4]))
        baris += ["];", ""]
    return "\n".join(baris), len(peta), len(r_buang), len(r_spasi)


def main():
    teks, n_peta, n_buang, n_spasi = buat()
    if "--check" in sys.argv[1:]:
        if OUT.read_text(encoding="utf-8") != teks:
            print("skeleton_table.rs Mismatch result generate")
            return 1
        print("skeleton_table.rs match result generate")
        return 0
    OUT.write_text(teks, encoding="utf-8")
    print(f"write {OUT}: PETA {n_peta}, BUANG {n_buang} range, "
          f"SPASI {n_spasi} range, Unicode {UNICODE_PIN}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
