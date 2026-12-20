//! Semantik string Python yang dipakai skrip-skrip harness, dipindah ke Rust
//! secara setia: `str.strip/lstrip/rstrip`, `str.splitlines`, `repr`,
//! `str.upper`, dan repr float gaya CPython (`repr(x)`).

/// Himpunan whitespace Python `str.isspace()` / yang dipakai `str.strip()`
/// tanpa argumen: ASCII + \x1c..\x1f + \x85 + spasi Unicode.
pub fn py_is_space(c: char) -> bool {
    matches!(c,
        '\t' | '\n' | '\x0b' | '\x0c' | '\r' | ' '
        | '\x1c' | '\x1d' | '\x1e' | '\x1f' | '\u{85}' | '\u{a0}'
        | '\u{1680}' | '\u{2000}'..='\u{200a}' | '\u{2028}' | '\u{2029}'
        | '\u{202f}' | '\u{205f}' | '\u{3000}')
}

/// `str.strip()` Python (kedua sisi).
pub fn py_strip(s: &str) -> &str {
    let v: Vec<char> = s.chars().collect();
    let mut a = 0usize;
    let mut b = v.len();
    while a < b && py_is_space(v[a]) {
        a += 1;
    }
    while b > a && py_is_space(v[b - 1]) {
        b -= 1;
    }
    let start: usize = v[..a].iter().map(|c| c.len_utf8()).sum();
    let end: usize = v[..b].iter().map(|c| c.len_utf8()).sum();
    &s[start..end]
}

pub fn py_lstrip(s: &str) -> &str {
    let v: Vec<char> = s.chars().collect();
    let mut a = 0usize;
    while a < v.len() && py_is_space(v[a]) {
        a += 1;
    }
    let start: usize = v[..a].iter().map(|c| c.len_utf8()).sum();
    &s[start..]
}

pub fn py_rstrip(s: &str) -> &str {
    let v: Vec<char> = s.chars().collect();
    let mut b = v.len();
    while b > 0 && py_is_space(v[b - 1]) {
        b -= 1;
    }
    let end: usize = v[..b].iter().map(|c| c.len_utf8()).sum();
    &s[..end]
}

/// `str.splitlines()` Python: batas \n, \r, \r\n, \v, \f, \x1c, \x1d, \x1e,
/// \x85, \u2028, \u2029. Tidak ada baris kosong tambahan di akhir bila
/// teks berakhir tepat pada batas baris.
pub fn py_splitlines(s: &str) -> Vec<String> {
    let v: Vec<char> = s.chars().collect();
    let mut out: Vec<String> = Vec::new();
    let mut i = 0usize;
    let mut start = 0usize;
    while i < v.len() {
        let c = v[i];
        let is_break = matches!(c, '\n' | '\r' | '\x0b' | '\x0c' | '\x1c' | '\x1d' | '\x1e' | '\u{85}' | '\u{2028}' | '\u{2029}');
        if is_break {
            out.push(v[start..i].iter().collect());
            if c == '\r' && i + 1 < v.len() && v[i + 1] == '\n' {
                i += 1;
            }
            i += 1;
            start = i;
        } else {
            i += 1;
        }
    }
    if start < v.len() {
        out.push(v[start..].iter().collect());
    }
    out
}

/// `str.upper()` Python (full Unicode uppercase, mis. ß -> SS).
pub fn py_upper(s: &str) -> String {
    s.chars().flat_map(|c| c.to_uppercase()).collect()
}

/// `str.lower()` Python (full Unicode lowercase).
pub fn py_lower(s: &str) -> String {
    s.chars().flat_map(|c| c.to_lowercase()).collect()
}

/// Lane N5f: surrogate lone (U+D800..U+DFFF) tidak bisa disimpan di
/// `String` Rust, padahal `json.loads` Python menerimanya dan
/// `build_packet.py` menolaknya di situs path dengan frasa khusus
/// ("path memuat surrogate lone" / bentuk path / rubrik). Parser JSON
/// khusus spec build-packet (json::parse_build_packet_spec) mengodekan
/// surrogate lone sebagai sentinel U+10FFFE + 3 digit hex offset
/// (cp - 0xD800, 000..7ff); U+10FFFE asli di spec digandakan parser
/// dan tetap ganda selama build (dilipat jadi satu hanya saat
/// akses filesystem + keluaran paket).
/// Lane N5h (blocker EGM N5g): invarian itu berlaku untuk SEMUA teks
/// yang masuk paket, bukan hanya spec — teks bukan-spec (isi berkas
/// section/battery_file, nama berkas rubrik) digandakan sentinel
/// aslinya saat masuk (encode_genuine_sentinel), supaya pola asli
/// U+10FFFE+"000" di berkas tidak salah ditafsir surrogate dan
/// U+10FFFE ganda tidak dilipat hilang di keluaran. Operasi yang
/// menghitung/membelah karakter Python (truncate_evidence, str_list
/// per karakter) wajib bekerja per unit logis (encoded_units):
/// pasangan sentinel asli = 1 karakter, surrogate terkode = 1.
/// Subcommand lain tetap memakai parser ketat (surrogate ditolak di
/// parse, seperti safe_io Python).
pub const SURROGATE_SENTINEL: char = '\u{10fffe}';

pub fn encode_lone_surrogate(cp: u32) -> String {
    format!("{}{:03x}", SURROGATE_SENTINEL, cp - 0xd800)
}

/// Surrogate lone terkode di posisi char `i`, bila ada.
pub fn lone_surrogate_at(chars: &[char], i: usize) -> Option<u32> {
    if chars.get(i) != Some(&SURROGATE_SENTINEL) {
        return None;
    }
    let hex: String = chars.get(i + 1..i + 4)?.iter().collect();
    if hex.len() != 3 || !hex.chars().all(|c| c.is_ascii_hexdigit()) {
        return None;
    }
    let offset = u32::from_str_radix(&hex, 16).ok()?;
    if offset <= 0x7ff {
        Some(0xd800 + offset)
    } else {
        None
    }
}

pub fn contains_lone_surrogate(s: &str) -> bool {
    // Sentinel asli terkode ganda dilewati: pola sesudahnya (mis.
    // U+10FFFE asli + "000") bukan surrogate.
    let chars: Vec<char> = s.chars().collect();
    let mut i = 0;
    while i < chars.len() {
        if chars[i] == SURROGATE_SENTINEL
            && chars.get(i + 1) == Some(&SURROGATE_SENTINEL)
        {
            i += 2;
        } else if lone_surrogate_at(&chars, i).is_some() {
            return true;
        } else {
            i += 1;
        }
    }
    false
}

/// Gandakan sentinel asli pada teks mentah bukan-spec (isi berkas,
/// nama rubrik dari filesystem) ke bentuk terkode yang sama dengan
/// hasil parser spec. Kebalikan persis decode_genuine_sentinel pada
/// teks terkode: decode(encode(s)) == s untuk semua s.
pub fn encode_genuine_sentinel(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for c in s.chars() {
        out.push(c);
        if c == SURROGATE_SENTINEL {
            out.push(c);
        }
    }
    out
}

/// Pecah teks terkode jadi unit karakter logis Python: pasangan
/// sentinel asli (U+10FFFE ganda) = 1 unit, surrogate terkode
/// (sentinel + 3 hex) = 1 unit, karakter lain = 1 unit. Dipakai
/// operasi yang menghitung/membelah karakter seperti Python
/// (len()/[:600] truncate_evidence, list(str) str_list) — menghitung
/// char Rust mentah membelah pengodean dan mengubah validitas/isi
/// paket (blocker EGM N5g).
pub fn encoded_units(s: &str) -> Vec<String> {
    let chars: Vec<char> = s.chars().collect();
    let mut out: Vec<String> = Vec::new();
    let mut i = 0;
    while i < chars.len() {
        if chars[i] == SURROGATE_SENTINEL
            && chars.get(i + 1) == Some(&SURROGATE_SENTINEL)
        {
            out.push(chars[i..i + 2].iter().collect());
            i += 2;
        } else if lone_surrogate_at(&chars, i).is_some() {
            out.push(chars[i..i + 4].iter().collect());
            i += 4;
        } else {
            out.push(chars[i].to_string());
            i += 1;
        }
    }
    out
}

/// Lipat sentinel asli yang digandakan parser spec jadi satu.
pub fn decode_genuine_sentinel(s: &str) -> String {
    let chars: Vec<char> = s.chars().collect();
    let mut out = String::with_capacity(s.len());
    let mut i = 0;
    while i < chars.len() {
        if chars[i] == SURROGATE_SENTINEL && chars.get(i + 1) == Some(&SURROGATE_SENTINEL) {
            out.push(SURROGATE_SENTINEL);
            i += 2;
        } else {
            out.push(chars[i]);
            i += 1;
        }
    }
    out
}

/// `repr(str)` Python. Dipakai untuk pesan galat dan repr tuple/dict.
pub fn py_repr_str(s: &str) -> String {
    let has_single = s.contains('\'');
    let has_double = s.contains('"');
    let (quote, escape_other): (char, char) = if has_single && !has_double {
        ('"', '\'')
    } else {
        ('\'', '"')
    };
    let mut out = String::with_capacity(s.len() + 2);
    out.push(quote);
    let chars: Vec<char> = s.chars().collect();
    let mut i = 0;
    while i < chars.len() {
        // Lane N5f: surrogate lone terkode dirender seperti repr
        // Python ('\ud800'); sentinel asli (tunggal sesudah pelipatan
        // spec, atau ganda dari teks lain) dirender '\U0010fffe'
        // seperti repr Python untuk noncharacter itu.
        if let Some(cp) = lone_surrogate_at(&chars, i) {
            out.push_str(&format!("\\u{:04x}", cp));
            i += 4;
            continue;
        }
        if chars[i] == SURROGATE_SENTINEL {
            out.push_str("\\U0010fffe");
            i += if chars.get(i + 1) == Some(&SURROGATE_SENTINEL) {
                2
            } else {
                1
            };
            continue;
        }
        let c = chars[i];
        i += 1;
        match c {
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if c == quote => {
                out.push('\\');
                out.push(c);
            }
            c if c == escape_other => out.push(c),
            c if (c as u32) < 0x20 || (0x7f..=0x9f).contains(&(c as u32)) => {
                let n = c as u32;
                if n < 0x100 {
                    out.push_str(&format!("\\x{:02x}", n));
                } else if n < 0x10000 {
                    out.push_str(&format!("\\u{:04x}", n));
                } else {
                    out.push_str(&format!("\\U{:08x}", n));
                }
            }
            c => out.push(c),
        }
    }
    out.push(quote);
    out
}

/// `repr(float)` CPython (shortest round-trip; notasi ilmiah bila
/// |x| >= 1e16 atau 0 < |x| < 1e-4, eksponen minimal 2 digit).
pub fn py_repr_float(x: f64) -> String {
    if x.is_nan() {
        return "nan".to_string();
    }
    if x.is_infinite() {
        return if x > 0.0 { "inf".to_string() } else { "-inf".to_string() };
    }
    if x == 0.0 {
        return if x.is_sign_negative() { "-0.0".to_string() } else { "0.0".to_string() };
    }
    let ax = x.abs();
    if ax >= 1e16 || ax < 1e-4 {
        // Rust {:e} memberi "d[.ddd]e<exp>" tanpa tanda/penuh-2-digit.
        let raw = format!("{:e}", x);
        let (mant, exp) = raw.split_once('e').unwrap();
        let e: i32 = exp.parse().unwrap();
        let sign = if e < 0 { "-" } else { "+" };
        format!("{}e{}{:02}", mant, sign, e.abs())
    } else {
        // Rust Display f64: notasi desimal, shortest round-trip, tanpa
        // eksponen — sama dengan repr Python pada rentang ini.
        let s = format!("{}", x);
        if s.contains('.') {
            s
        } else {
            format!("{}.0", s)
        }
    }
}

/// Karakter kata Python `re`: alfanumerik Unicode + `_`.
/// (Dipakai untuk \b dan \w; perkiraan: is_alphanumeric Unicode.)
pub fn py_is_word_char(c: char) -> bool {
    c.is_alphanumeric() || c == '_'
}
