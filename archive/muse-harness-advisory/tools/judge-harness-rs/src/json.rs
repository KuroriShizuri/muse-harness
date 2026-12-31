//! Parser + serialisasi JSON yang meniru `json` CPython sejauh yang
//! dipakai harness: `json.load` (terima NaN/Infinity/-Infinity, kunci
//! duplikat menimpa di tempat; angka mengikuti NUMBER_RE ketat — tanpa
//! awalan `+`, tanpa nol awalan, titik/eksponen wajib diikuti digit)
//! dan `json.dumps(v, indent=2, ensure_ascii=False)`. Integer di luar
//! i64 disimpan sebagai digit mentah (`Value::BigInt`, M-1 fix25a) agar
//! rendernya sama dengan `str(int(...))` Python.

use crate::pystr::{encode_lone_surrogate, py_repr_float, py_repr_str, SURROGATE_SENTINEL};

#[derive(Clone, Debug, PartialEq)]
pub enum Value {
    Null,
    Bool(bool),
    Int(i64),
    /// Integer di luar i64: digit mentah dinormalisasi (M-1 v1.4 fix25a,
    /// EGM sapuan penuh fix24). Python `int` presisi arbitrer — `str()`
    /// mencetak digit eksak; demosi ke f64 dulu merender notasi ilmiah
    /// (`9.223372036854776e+18`) sehingga paket Py vs Rs berbeda sha.
    /// Invarian: opsional `-` + digit tanpa nol awalan, tanpa `+`.
    BigInt(String),
    Float(f64),
    Str(String),
    Arr(Vec<Value>),
    Obj(Vec<(String, Value)>),
}

impl Value {
    pub fn get(&self, key: &str) -> Option<&Value> {
        match self {
            Value::Obj(pairs) => pairs.iter().find(|(k, _)| k == key).map(|(_, v)| v),
            _ => None,
        }
    }
    pub fn as_str(&self) -> Option<&str> {
        match self {
            Value::Str(s) => Some(s),
            _ => None,
        }
    }
    pub fn as_arr(&self) -> Option<&Vec<Value>> {
        match self {
            Value::Arr(a) => Some(a),
            _ => None,
        }
    }
    /// `int(v)` Python untuk nilai JSON numerik/bool (dipakai preflight).
    /// Mengembalikan Err bila bukan angka.
    pub fn as_int_py(&self) -> Result<i64, String> {
        match self {
            Value::Int(i) => Ok(*i),
            Value::BigInt(s) => Err(format!("int() gagal untuk {}", s)),
            Value::Float(f) => {
                if f.is_finite() && f.fract() == 0.0 && *f >= i64::MIN as f64 && *f < 9.223372036854776e18 {
                    Ok(*f as i64)
                } else {
                    Err(format!("int() gagal untuk {}", py_repr_float(*f)))
                }
            }
            Value::Bool(b) => Ok(if *b { 1 } else { 0 }),
            _ => Err("bukan angka".to_string()),
        }
    }
    /// `str(v)` Python (dipakai preflight untuk nilai tes yang bukan str).
    pub fn py_str(&self) -> String {
        match self {
            Value::Null => "None".to_string(),
            Value::Bool(b) => {
                if *b {
                    "True".to_string()
                } else {
                    "False".to_string()
                }
            }
            Value::Int(i) => i.to_string(),
            Value::BigInt(s) => s.clone(),
            Value::Float(f) => py_repr_float(*f),
            Value::Str(s) => s.clone(),
            Value::Arr(a) => {
                let inner: Vec<String> = a.iter().map(|v| v.py_repr()).collect();
                format!("[{}]", inner.join(", "))
            }
            Value::Obj(pairs) => {
                let inner: Vec<String> = pairs
                    .iter()
                    .map(|(k, v)| format!("{}: {}", py_repr_str(k), v.py_repr()))
                    .collect();
                format!("{{{}}}", inner.join(", "))
            }
        }
    }
    /// `repr(v)` Python.
    pub fn py_repr(&self) -> String {
        match self {
            Value::Null => "None".to_string(),
            Value::Bool(b) => {
                if *b {
                    "True".to_string()
                } else {
                    "False".to_string()
                }
            }
            Value::Int(i) => i.to_string(),
            Value::BigInt(s) => s.clone(),
            Value::Float(f) => py_repr_float(*f),
            Value::Str(s) => py_repr_str(s),
            Value::Arr(a) => {
                let inner: Vec<String> = a.iter().map(|v| v.py_repr()).collect();
                format!("[{}]", inner.join(", "))
            }
            Value::Obj(pairs) => {
                let inner: Vec<String> = pairs
                    .iter()
                    .map(|(k, v)| format!("{}: {}", py_repr_str(k), v.py_repr()))
                    .collect();
                format!("{{{}}}", inner.join(", "))
            }
        }
    }
    /// `json.dumps(v, indent=2, ensure_ascii=False)` — persis, termasuk
    /// pemisah `", "` dan `": "` dan indentasi 2 spasi.
    pub fn dumps(&self) -> String {
        let mut out = String::new();
        self.dump_into(&mut out, 0);
        out
    }
    /// `json.dumps(v, ensure_ascii=False)` — kompak, pemisah `", "` dan
    /// `": "` (dipakai untuk baris runs.jsonl).
    pub fn dumps_compact(&self) -> String {
        let mut out = String::new();
        self.dump_compact_into(&mut out);
        out
    }
    fn dump_compact_into(&self, out: &mut String) {
        match self {
            Value::Null => out.push_str("null"),
            Value::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
            Value::Int(i) => out.push_str(&i.to_string()),
            Value::BigInt(s) => out.push_str(s),
            Value::Float(f) => out.push_str(&py_repr_float(*f)),
            Value::Str(s) => out.push_str(&json_escape(s)),
            Value::Arr(a) => {
                out.push('[');
                for (i, v) in a.iter().enumerate() {
                    if i > 0 {
                        out.push_str(", ");
                    }
                    v.dump_compact_into(out);
                }
                out.push(']');
            }
            Value::Obj(pairs) => {
                out.push('{');
                for (i, (k, v)) in pairs.iter().enumerate() {
                    if i > 0 {
                        out.push_str(", ");
                    }
                    out.push_str(&json_escape(k));
                    out.push_str(": ");
                    v.dump_compact_into(out);
                }
                out.push('}');
            }
        }
    }
    fn dump_into(&self, out: &mut String, level: usize) {
        match self {
            Value::Null => out.push_str("null"),
            Value::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
            Value::Int(i) => out.push_str(&i.to_string()),
            Value::BigInt(s) => out.push_str(s),
            Value::Float(f) => out.push_str(&py_repr_float(*f)),
            Value::Str(s) => out.push_str(&json_escape(s)),
            Value::Arr(a) => {
                if a.is_empty() {
                    out.push_str("[]");
                    return;
                }
                out.push_str("[\n");
                for (i, v) in a.iter().enumerate() {
                    out.push_str(&"  ".repeat(level + 1));
                    v.dump_into(out, level + 1);
                    if i + 1 < a.len() {
                        out.push(',');
                    }
                    out.push('\n');
                }
                out.push_str(&"  ".repeat(level));
                out.push(']');
            }
            Value::Obj(pairs) => {
                if pairs.is_empty() {
                    out.push_str("{}");
                    return;
                }
                out.push_str("{\n");
                for (i, (k, v)) in pairs.iter().enumerate() {
                    out.push_str(&"  ".repeat(level + 1));
                    out.push_str(&json_escape(k));
                    out.push_str(": ");
                    v.dump_into(out, level + 1);
                    if i + 1 < pairs.len() {
                        out.push(',');
                    }
                    out.push('\n');
                }
                out.push_str(&"  ".repeat(level));
                out.push('}');
            }
        }
    }
}

/// Token literal integer di luar i64 -> digit kanonik (M-1 v1.4 fix25a).
/// Normalisasi supaya rendernya sama dengan `str(int(...))` Python:
/// buang `+` dan nol awalan; `-0` -> `0`. Token yang bukan literal
/// integer polos (mis. `-`, `1-2`) -> None, jatuh ke cabang f64 seperti
/// semula. Bentuk non-kanonik (`01`, `+1`) urusan M-2; di sini
/// dinormalisasi defensif supaya hasilnya tetap benar apa pun urutan
/// pengetatan M-2.
fn normalize_bigint_token(tok: &str) -> Option<String> {
    let (neg, digits) = match tok.strip_prefix('-') {
        Some(rest) => (true, rest),
        None => (false, tok.strip_prefix('+').unwrap_or(tok)),
    };
    if digits.is_empty() || !digits.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    let digits = digits.trim_start_matches('0');
    if digits.is_empty() {
        // Semua nol — muat i64, tidak mungkin sampai sini; defensif.
        return Some("0".to_string());
    }
    Some(if neg {
        format!("-{}", digits)
    } else {
        digits.to_string()
    })
}

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            '\u{08}' => out.push_str("\\b"),
            '\u{0c}' => out.push_str("\\f"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

pub fn parse(text: &str) -> Result<Value, String> {
    parse_mode(text, false)
}

/// Lane N5f: parser khusus spec build-packet — surrogate lone diterima
/// terkode sentinel (lihat pystr::SURROGATE_SENTINEL) seperti
/// `json.loads` Python, supaya penolakan terjadi di situs path dengan
/// frasa Python, bukan di parser. Sentinel asli tetap ganda di
/// nilai hasil parse (dilipat di akses filesystem/keluaran paket).
/// Parser
/// subcommand lain tetap ketat.
pub fn parse_build_packet_spec(text: &str) -> Result<Value, String> {
    parse_mode(text, true)
}

fn parse_mode(text: &str, surrogate_lenient: bool) -> Result<Value, String> {
    let chars: Vec<char> = text.chars().collect();
    let mut p = Parser {
        chars,
        i: 0,
        surrogate_lenient,
    };
    p.skip_ws();
    let v = p.parse_value()?;
    p.skip_ws();
    if p.i != p.chars.len() {
        return Err(format!("data tambahan setelah nilai JSON pada posisi {}", p.i));
    }
    Ok(v)
}

struct Parser {
    chars: Vec<char>,
    i: usize,
    surrogate_lenient: bool,
}

impl Parser {
    fn skip_ws(&mut self) {
        while self.i < self.chars.len() && matches!(self.chars[self.i], ' ' | '\t' | '\n' | '\r') {
            self.i += 1;
        }
    }
    fn peek(&self) -> Option<char> {
        self.chars.get(self.i).copied()
    }
    fn parse_value(&mut self) -> Result<Value, String> {
        match self.peek() {
            Some('{') => self.parse_obj(),
            Some('[') => self.parse_arr(),
            Some('"') => Ok(Value::Str(self.parse_string()?)),
            Some('t') => {
                self.expect_lit("true")?;
                Ok(Value::Bool(true))
            }
            Some('f') => {
                self.expect_lit("false")?;
                Ok(Value::Bool(false))
            }
            Some('n') => {
                self.expect_lit("null")?;
                Ok(Value::Null)
            }
            Some('N') => {
                self.expect_lit("NaN")?;
                Ok(Value::Float(f64::NAN))
            }
            Some('I') => {
                self.expect_lit("Infinity")?;
                Ok(Value::Float(f64::INFINITY))
            }
            Some('-') => {
                // `-Infinity` diterima `json.load` CPython (parse_constant);
                // `-NaN` DITOLAK CPython — jangan samakan dengan positif.
                // (M-2 fix25b: diukur dari json.loads, bukan dari dugaan.)
                if self.chars.get(self.i + 1) == Some(&'I') {
                    self.i += 1;
                    self.expect_lit("Infinity")?;
                    Ok(Value::Float(f64::NEG_INFINITY))
                } else {
                    self.parse_number()
                }
            }
            Some(c) if c.is_ascii_digit() => self.parse_number(),
            Some(c) => Err(format!("karakter tak terduga {:?} pada posisi {}", c, self.i)),
            None => Err("akhir teks saat mem-parsing nilai".to_string()),
        }
    }
    fn expect_lit(&mut self, lit: &str) -> Result<(), String> {
        for (k, c) in lit.chars().enumerate() {
            if self.chars.get(self.i + k) != Some(&c) {
                return Err(format!("literal tidak valid pada posisi {}", self.i));
            }
        }
        self.i += lit.len();
        Ok(())
    }
    fn parse_number(&mut self) -> Result<Value, String> {
        // Tata bahasa angka KETAT `json.load` CPython (NUMBER_RE):
        //   -?(0 | [1-9][0-9]*) (.[0-9]+)? ([eE][+-]?[0-9]+)?
        // Ditolak: awalan `+`, nol awalan (`01`, `00.5`), titik tanpa
        // digit (`1.`, `1.e5`, `-.5`), eksponen tanpa digit (`1e`, `1e+`).
        // (M-2 fix25b: dulu pemindaian rakus + i64/f64::from_str Rust
        // menerima semua itu.) Integer di luar i64 disimpan sebagai
        // digit mentah (M-1 fix25a, `Value::BigInt`) — bukan demosi ke
        // f64 — sehingga rendernya byte-identik dengan Python.
        let start = self.i;
        if self.peek() == Some('-') {
            self.i += 1;
        }
        match self.peek() {
            Some('0') => {
                self.i += 1;
            }
            Some(c) if ('1'..='9').contains(&c) => {
                while matches!(self.peek(), Some(d) if d.is_ascii_digit()) {
                    self.i += 1;
                }
            }
            _ => return Err(format!("angka tidak valid pada posisi {}", start)),
        }
        let mut is_float = false;
        if self.peek() == Some('.') {
            is_float = true;
            self.i += 1;
            if !matches!(self.peek(), Some(c) if c.is_ascii_digit()) {
                return Err(format!(
                    "angka tidak valid: digit diharapkan setelah '.' pada posisi {}",
                    self.i
                ));
            }
            while matches!(self.peek(), Some(c) if c.is_ascii_digit()) {
                self.i += 1;
            }
        }
        if matches!(self.peek(), Some('e') | Some('E')) {
            is_float = true;
            self.i += 1;
            if matches!(self.peek(), Some('+') | Some('-')) {
                self.i += 1;
            }
            if !matches!(self.peek(), Some(c) if c.is_ascii_digit()) {
                return Err(format!(
                    "angka tidak valid: digit diharapkan setelah eksponen pada posisi {}",
                    self.i
                ));
            }
            while matches!(self.peek(), Some(c) if c.is_ascii_digit()) {
                self.i += 1;
            }
        }
        let tok: String = self.chars[start..self.i].iter().collect();
        if is_float {
            tok.parse::<f64>()
                .map(Value::Float)
                .map_err(|_| format!("angka tidak valid: {}", tok))
        } else {
            match tok.parse::<i64>() {
                Ok(n) => Ok(Value::Int(n)),
                Err(_) => {
                    // M-1 (v1.4 fix25a): integer di luar i64 — simpan
                    // token digit mentahnya, jangan demosi ke f64.
                    if let Some(digits) = normalize_bigint_token(&tok) {
                        Ok(Value::BigInt(digits))
                    } else {
                        tok.parse::<f64>()
                            .map(Value::Float)
                            .map_err(|_| format!("angka tidak valid: {}", tok))
                    }
                }
            }
        }
    }
    fn parse_string(&mut self) -> Result<String, String> {
        // chars[i] == '"'
        self.i += 1;
        let mut out = String::new();
        loop {
            match self.peek() {
                None => return Err("string JSON tidak ditutup".to_string()),
                Some('"') => {
                    self.i += 1;
                    return Ok(out);
                }
                Some('\\') => {
                    self.i += 1;
                    match self.peek() {
                        Some('"') => {
                            out.push('"');
                            self.i += 1;
                        }
                        Some('\\') => {
                            out.push('\\');
                            self.i += 1;
                        }
                        Some('/') => {
                            out.push('/');
                            self.i += 1;
                        }
                        Some('b') => {
                            out.push('\u{08}');
                            self.i += 1;
                        }
                        Some('f') => {
                            out.push('\u{0c}');
                            self.i += 1;
                        }
                        Some('n') => {
                            out.push('\n');
                            self.i += 1;
                        }
                        Some('r') => {
                            out.push('\r');
                            self.i += 1;
                        }
                        Some('t') => {
                            out.push('\t');
                            self.i += 1;
                        }
                        Some('u') => {
                            self.i += 1;
                            let cp = self.parse_hex4()?;
                            if (0xd800..0xdc00).contains(&cp) {
                                // pasangan surrogate
                                if self.peek() == Some('\\')
                                    && self.chars.get(self.i + 1) == Some(&'u')
                                {
                                    let simpan = self.i;
                                    self.i += 2;
                                    let lo = self.parse_hex4()?;
                                    if (0xdc00..0xe000).contains(&lo) {
                                        let c = 0x10000 + ((cp - 0xd800) << 10) + (lo - 0xdc00);
                                        let c = char::from_u32(c).unwrap_or('\u{fffd}');
                                        out.push(c);
                                        if self.surrogate_lenient && c == SURROGATE_SENTINEL {
                                            out.push(c);
                                        }
                                    } else if self.surrogate_lenient {
                                        // Python: surrogate tinggi lone +
                                        // escape berikutnya diproses
                                        // sendiri (bukan pasangan).
                                        self.i = simpan;
                                        out.push_str(&encode_lone_surrogate(cp));
                                    } else {
                                        return Err("pasangan surrogate tidak valid".to_string());
                                    }
                                } else if self.surrogate_lenient {
                                    out.push_str(&encode_lone_surrogate(cp));
                                } else {
                                    return Err("surrogate tinggi tanpa pasangan".to_string());
                                }
                            } else if (0xdc00..0xe000).contains(&cp) {
                                if self.surrogate_lenient {
                                    out.push_str(&encode_lone_surrogate(cp));
                                } else {
                                    return Err("surrogate rendah tanpa pasangan".to_string());
                                }
                            } else {
                                out.push(char::from_u32(cp).unwrap_or('\u{fffd}'));
                            }
                        }
                        Some(c) => return Err(format!("escape tidak valid \\{}", c)),
                        None => return Err("string JSON tidak ditutup".to_string()),
                    }
                }
                Some(c) => {
                    out.push(c);
                    if self.surrogate_lenient && c == SURROGATE_SENTINEL {
                        out.push(c);
                    }
                    self.i += 1;
                }
            }
        }
    }
    fn parse_hex4(&mut self) -> Result<u32, String> {
        let mut n: u32 = 0;
        for _ in 0..4 {
            match self.peek() {
                Some(c) if c.is_ascii_hexdigit() => {
                    n = n * 16 + c.to_digit(16).unwrap();
                    self.i += 1;
                }
                _ => return Err("escape \\u tidak valid".to_string()),
            }
        }
        Ok(n)
    }
    fn parse_arr(&mut self) -> Result<Value, String> {
        self.i += 1; // [
        let mut items = Vec::new();
        self.skip_ws();
        if self.peek() == Some(']') {
            self.i += 1;
            return Ok(Value::Arr(items));
        }
        loop {
            self.skip_ws();
            items.push(self.parse_value()?);
            self.skip_ws();
            match self.peek() {
                Some(',') => {
                    self.i += 1;
                }
                Some(']') => {
                    self.i += 1;
                    return Ok(Value::Arr(items));
                }
                _ => return Err(format!("',' atau ']' diharapkan pada posisi {}", self.i)),
            }
        }
    }
    fn parse_obj(&mut self) -> Result<Value, String> {
        self.i += 1; // {
        let mut pairs: Vec<(String, Value)> = Vec::new();
        self.skip_ws();
        if self.peek() == Some('}') {
            self.i += 1;
            return Ok(Value::Obj(pairs));
        }
        loop {
            self.skip_ws();
            if self.peek() != Some('"') {
                return Err(format!("kunci string diharapkan pada posisi {}", self.i));
            }
            let key = self.parse_string()?;
            self.skip_ws();
            if self.peek() != Some(':') {
                return Err(format!("':' diharapkan pada posisi {}", self.i));
            }
            self.i += 1;
            self.skip_ws();
            let val = self.parse_value()?;
            // Kunci duplikat menimpa di tempat (seperti dict Python).
            if let Some(slot) = pairs.iter_mut().find(|(k, _)| *k == key) {
                slot.1 = val;
            } else {
                pairs.push((key, val));
            }
            self.skip_ws();
            match self.peek() {
                Some(',') => {
                    self.i += 1;
                }
                Some('}') => {
                    self.i += 1;
                    return Ok(Value::Obj(pairs));
                }
                _ => return Err(format!("',' atau '}}' diharapkan pada posisi {}", self.i)),
            }
        }
    }
}
