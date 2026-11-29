//! Parser + serialisasi JSON yang meniru `json` CPython sejauh yang
//! dipakai harness: `json.load` (terima NaN/Infinity, kunci duplikat
//! menimpa di tempat) dan `json.dumps(v, indent=2, ensure_ascii=False)`.

use crate::pystr::{py_repr_float, py_repr_str};

#[derive(Clone, Debug, PartialEq)]
pub enum Value {
    Null,
    Bool(bool),
    Int(i64),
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
    let chars: Vec<char> = text.chars().collect();
    let mut p = Parser { chars, i: 0 };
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
            Some('-') | Some('+') => self.parse_number(),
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
        let start = self.i;
        if self.peek() == Some('-') || self.peek() == Some('+') {
            self.i += 1;
        }
        while let Some(c) = self.peek() {
            if c.is_ascii_digit() || matches!(c, '.' | 'e' | 'E' | '+' | '-') {
                self.i += 1;
            } else {
                break;
            }
        }
        let tok: String = self.chars[start..self.i].iter().collect();
        if tok.contains('.') || tok.contains('e') || tok.contains('E') {
            tok.parse::<f64>()
                .map(Value::Float)
                .map_err(|_| format!("angka tidak valid: {}", tok))
        } else {
            match tok.parse::<i64>() {
                Ok(n) => Ok(Value::Int(n)),
                Err(_) => tok
                    .parse::<f64>()
                    .map(Value::Float)
                    .map_err(|_| format!("angka tidak valid: {}", tok)),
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
                                    self.i += 2;
                                    let lo = self.parse_hex4()?;
                                    if (0xdc00..0xe000).contains(&lo) {
                                        let c = 0x10000 + ((cp - 0xd800) << 10) + (lo - 0xdc00);
                                        out.push(char::from_u32(c).unwrap_or('\u{fffd}'));
                                    } else {
                                        return Err("pasangan surrogate tidak valid".to_string());
                                    }
                                } else {
                                    return Err("surrogate tinggi tanpa pasangan".to_string());
                                }
                            } else if (0xdc00..0xe000).contains(&cp) {
                                return Err("surrogate rendah tanpa pasangan".to_string());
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
