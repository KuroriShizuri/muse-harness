#!/usr/bin/env python3
"""Generate src/skeleton_table.rs dari unicodedata Python (pin versi).

Skeleton veto judge_out.py adalah fungsi per-codepoint: NFKD seluruh
teks hanya mengurut ulang combining mark (ccc>0), dan semua mark itu
dibuang langkah pertama _skeleton, jadi kontribusi tiap codepoint
dapat ditabelkan persis lalu digabung berurutan. Tabel ini menangkap
seluruh perilaku Python apa adanya, bukan aproksimasi kelas:

- combining (ccc!=0) dibuang; kategori Cf/Co/Cn/Cs/Mn/Me dibuang
  (Mn/Cn termasuk; Mc ccc=0 bukan alfanumerik -> spasi, kecuali
  dekomposisi NFKD-nya menghasilkan lain, mengikuti Python);
- NFKD penuh (termasuk dekomposisi multi-huruf So/Sc/No dan kurung
  parenthesized yang menjadi spasi pemisah token);
- homoglyph _HOMOGLYPH judge_out.py -> ASCII;
- alfanumerik Python (str.isalnum, bukan Alphabetic Rust) -> upper
  Python; selain itu -> spasi. Hangul jamo adalah Lo alfanumerik
  (identitas), bukan combining; suku kata Hangul terdekomposisi
  algoritmik ke jamo di sisi Rust (diverifikasi di sini per suku
  kata, tidak ditabelkan satu-satu).

Dua varian kontrol Cc (pisah_kontrol True/False) hanya berbeda pada
65 codepoint Cc itu sendiri; generator menggagalkan diri bila ada
codepoint lain yang berbeda antarvarian (mis. dekomposisi ke Cc).

Pin: unicodedata.unidata_version wajib sama dengan UNICODE_PIN.
Bila Python/Unicode naik versi, regenerasi tabel ini dan jalankan
ulang sapuan paritas sebelum merge; jangan edit tabel tangan.

Pakai: python3 gen_skeleton_table.py [--check]
--check ter-wire ke CI: ci_local.py (full + quick, dilewati dengan
pemberitahuan keras bila unicodedata interpreter != pin) dan
langkah tak-bersyarat job rust-parity workflow CI (Python 3.12 =
Unicode 15.0.0) — drift tabel/homoglyph/Unicode menggagalkan CI.
"""
import sys
import unicodedata
from pathlib import Path

UNICODE_PIN = "15.0.0"
HERE = Path(__file__).resolve().parent
OUT = HERE / "src" / "skeleton_table.rs"
sys.path.insert(0, str(HERE.parent.parent / "scripts"))
import judge_out  # noqa: E402  (sumber _HOMOGLYPH normatif)

_CC = frozenset(list(range(0x20)) + list(range(0x7F, 0xA0)))
_BUANG = frozenset(("Cf", "Co", "Cn", "Cs", "Mn", "Me"))


def _kontribusi():
    """-> list (codepoint, skeleton pisah_kontrol=True) semua scalar.

    Cc ditandai '\\x01' (spasi pada varian pisah, hilang pada varian
    hapus); penanda tidak pernah muncul dari codepoint lain.
    """
    cps = [cp for cp in range(0x110000)
           if not 0xD800 <= cp <= 0xDFFF]
    # NFKD batch dengan pemisah NUL: pengurutan ulang kanonis tidak
    # menyeberangi starter NUL, dan mark yang terurut ulang toh
    # dibuang. Codepoint 0 (Cc) ditangani terpisah di awal daftar.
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
    """Dekomposisi suku kata Hangul -> jamo (rumus Unicode)."""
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
            f"{UNICODE_PIN}; perbarui pin sadar + regenerasi + sapuan")
    buang, spasi, peta = [], [], []
    for cp, out in _kontribusi():
        if "\x01" in out:
            # Hanya Cc sendiri yang boleh membawa penanda varian.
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
            pass  # identitas: default Rust
        else:
            peta.append((cp, out))
    r_buang, r_spasi = _rentang(buang), _rentang(spasi)
    baris = [
        "//! Tabel skeleton veto judge_out — DIGENERATE, jangan edit.",
        "//! Sumber: tools/judge-harness-rs/gen_skeleton_table.py dari",
        f"//! unicodedata Python (Unicode {UNICODE_PIN}, dipin) + tabel",
        "//! homoglyph scripts/judge_out.py. Kontribusi per codepoint:",
        "//! PETA = keluaran eksplisit; BUANG = hilang (combining,",
        "//! Cf/Co/Cn/Cs/Mn/Me); SPASI = pemisah token (termasuk Mc",
        "//! ccc=0); selain itu identitas (termasuk Hangul jamo Lo).",
        "//! Suku kata Hangul didekomposisi algoritmik di judge_out.rs.",
        "//! Cc ditangani pemanggil (dua varian pisah/hapus kontrol).",
        "",
        "#[allow(dead_code)]  // pin versi, dibaca generator/review",
        f'pub const UNICODE_VERSION: &str = "{UNICODE_PIN}";',
        "",
        f"pub static PETA: &[(u32, &str)] = &[  // {len(peta)} entri",
    ]
    baris += [f'    (0x{cp:04X}, "{_escape(out)}"),' for cp, out in peta]
    baris += ["];", ""]
    for nama, rentang in (("BUANG", r_buang), ("SPASI", r_spasi)):
        baris.append(
            f"pub static {nama}: &[(u32, u32)] = &[  // {len(rentang)} rentang")
        for i in range(0, len(rentang), 4):
            baris.append("    " + " ".join(
                f"(0x{a:04X}, 0x{b:04X})," for a, b in rentang[i:i + 4]))
        baris += ["];", ""]
    return "\n".join(baris), len(peta), len(r_buang), len(r_spasi)


def main():
    teks, n_peta, n_buang, n_spasi = buat()
    if "--check" in sys.argv[1:]:
        if OUT.read_text(encoding="utf-8") != teks:
            print("skeleton_table.rs TIDAK cocok hasil generate")
            return 1
        print("skeleton_table.rs cocok hasil generate")
        return 0
    OUT.write_text(teks, encoding="utf-8")
    print(f"tulis {OUT}: PETA {n_peta}, BUANG {n_buang} rentang, "
          f"SPASI {n_spasi} rentang, Unicode {UNICODE_PIN}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
