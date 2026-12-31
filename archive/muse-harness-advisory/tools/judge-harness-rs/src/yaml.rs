//! Port setia `yaml_lite.py` (parser subset YAML): map/list indentasi
//! 2 spasi, item list sebaris, skalar plain/'tunggal'/"ganda", komentar,
//! tipe true/false/null/~/int/float. Bukan parser YAML umum.
//!
//! Struktur mengikuti persis fungsi-fungsi Python `_lines`, `_split_key`,
//! `_scalar`, `_parse_block`, `_parse_map`, `_parse_list`, `load` —
//! termasuk perilaku tepi yang terverifikasi: `a:b` tanpa spasi setelah
//! `:` bukan pemetaan; `- - a` menjadi skalar "- a"; kunci duplikat
//! diperiksa SEBELUM nilai dihitung.

use crate::json::Value;
use crate::pystr::{py_is_space, py_lstrip, py_repr_str, py_rstrip, py_splitlines, py_strip};

const INDENT: usize = 2;

// D-1 (v1.4 fix15): batas kedalaman nesting, cerminan
// `BATAS_KEDALAMAN = 400` di `yaml_lite.py` (fix12b, F-5 S1.8b).
// Tanpa batas, parser Rust rekursif menabrak stack (~3000 level abort)
// sementara Python menolak bersih di atas 400 — divergensi perilaku +
// crash path. Semantik disalin persis dari Python: cek `kedalaman > 400`
// hanya di `parse_block` (bukan di `parse_map`/`parse_list`), tiap
// penurunan rekursif menambah 1.
const BATAS_KEDALAMAN: usize = 400;

/// Muat teks YAML-subset menjadi `Value`. Pesan galat sama dengan
/// `yaml_lite.py` (termasuk format `baris tak terurai ...`).
pub fn load(text: &str) -> Result<Value, String> {
    let lines = lines_of(text)?;
    if lines.is_empty() {
        return Ok(Value::Null);
    }
    let (v, i) = parse_block(&lines, 0, lines[0].0, 0)?;
    if i != lines.len() {
        return Err(format!(
            "baris tak terurai di baris {}: {}",
            i + 1,
            py_repr_str(&lines[i].1)
        ));
    }
    Ok(v.unwrap_or(Value::Null))
}

/// `_lines()`: buang komentar + baris kosong, catat indent (jumlah spasi
/// awal), tolak tab di awal baris.
fn lines_of(text: &str) -> Result<Vec<(usize, String)>, String> {
    let mut out: Vec<(usize, String)> = Vec::new();
    for raw in py_splitlines(text) {
        let line = strip_comment(&raw);
        if py_strip(&line).is_empty() {
            continue;
        }
        // Awalan whitespace (semua jenis whitespace) — bila mengandung
        // tab, gagal (persis `"\t" in line[:len(line)-len(line.lstrip())]`).
        let chars: Vec<char> = line.chars().collect();
        let mut lead = 0usize;
        while lead < chars.len() && py_is_space(chars[lead]) {
            lead += 1;
        }
        if chars[..lead].contains(&'\t') {
            return Err("tab sebagai indentasi tidak didukung".to_string());
        }
        let indent = line.len() - py_lstrip(&line).len();
        out.push((indent, py_strip(&line).to_string()));
    }
    Ok(out)
}

/// Buang komentar `#` di luar kutip — hanya bila `#` di awal baris atau
/// didahului spasi/tab. Kembalikan baris tanpa spasi akhir.
fn strip_comment(line: &str) -> String {
    let chars: Vec<char> = line.chars().collect();
    let mut in_s = false;
    let mut in_d = false;
    let mut i = 0usize;
    while i < chars.len() {
        let c = chars[i];
        if c == '\'' && !in_d {
            in_s = !in_s;
        } else if c == '"' && !in_s {
            in_d = !in_d;
        } else if c == '#' && !in_s && !in_d && (i == 0 || chars[i - 1] == ' ' || chars[i - 1] == '\t') {
            let s: String = chars[..i].iter().collect();
            return py_rstrip(&s).to_string();
        }
        i += 1;
    }
    py_rstrip(line).to_string()
}

/// `_split_key`: pecah `kunci: nilai` — regex
/// `^([^:\s][^:]*?):(?:\s+(.*))?$`. `a:b` tanpa spasi GAGAL.
fn split_key(line: &str) -> Result<(String, String), String> {
    let chars: Vec<char> = line.chars().collect();
    if chars.is_empty() || chars[0] == ':' || py_is_space(chars[0]) {
        return Err(format!("baris bukan pemetaan: {}", py_repr_str(line)));
    }
    let mut colon: Option<usize> = None;
    for (i, c) in chars.iter().enumerate() {
        if *c == ':' {
            colon = Some(i);
            break;
        }
    }
    let p = match colon {
        Some(p) => p,
        None => return Err(format!("baris bukan pemetaan: {}", py_repr_str(line))),
    };
    let key: String = chars[..p].iter().collect();
    let key = py_strip(&key).to_string();
    let rest: Vec<char> = chars[p + 1..].to_vec();
    if rest.is_empty() {
        return Ok((key, String::new()));
    }
    if py_is_space(rest[0]) {
        let mut j = 0usize;
        while j < rest.len() && py_is_space(rest[j]) {
            j += 1;
        }
        let v: String = rest[j..].iter().collect();
        Ok((key, v))
    } else {
        Err(format!("baris bukan pemetaan: {}", py_repr_str(line)))
    }
}

/// Gerbang regex di `_parse_list` untuk mengenali butir pemetaan:
/// `^[^:\s][^:]*?:(?:\s+.*)?$` (tanpa capture; sama penerimaannya dengan
/// `_split_key`).
fn is_map_line(rest: &str) -> bool {
    split_key(rest).is_ok()
}

fn scalar(token: &str) -> Result<Value, String> {
    let t = py_strip(token);
    if t.is_empty() {
        return Ok(Value::Null);
    }
    let chars: Vec<char> = t.chars().collect();
    if chars.len() >= 2 && chars[0] == '"' && chars[chars.len() - 1] == '"' {
        let body: String = chars[1..chars.len() - 1].iter().collect();
        let bc: Vec<char> = body.chars().collect();
        let mut out = String::new();
        let mut i = 0usize;
        while i < bc.len() {
            if bc[i] == '\\' && i + 1 < bc.len() {
                match bc[i + 1] {
                    'n' => out.push('\n'),
                    't' => out.push('\t'),
                    '"' => out.push('"'),
                    '\\' => out.push('\\'),
                    c => out.push(c),
                }
                i += 2;
            } else {
                out.push(bc[i]);
                i += 1;
            }
        }
        return Ok(Value::Str(out));
    }
    if chars.len() >= 2 && chars[0] == '\'' && chars[chars.len() - 1] == '\'' {
        let inner: String = chars[1..chars.len() - 1].iter().collect();
        return Ok(Value::Str(inner.replace("''", "'")));
    }
    match t {
        "true" | "True" | "TRUE" => return Ok(Value::Bool(true)),
        "false" | "False" | "FALSE" => return Ok(Value::Bool(false)),
        "null" | "Null" | "NULL" | "~" => return Ok(Value::Null),
        _ => {}
    }
    if is_int(t) {
        if let Ok(n) = t.parse::<i64>() {
            return Ok(Value::Int(n));
        }
    }
    if is_float(t) {
        if let Ok(f) = t.parse::<f64>() {
            return Ok(Value::Float(f));
        }
    }
    // Himpunan Python: "&*!{}[]|>?" (tanpa kutip tunggal — kutip
    // tunggal tak seimbang jatuh sebagai string polos).
    if let Some(c) = chars.first() {
        if "&*!{}[]|>?".contains(*c) {
            return Err(format!(
                "fitur YAML tidak didukung di subset ini: {}",
                py_repr_str(t)
            ));
        }
    }
    Ok(Value::Str(t.to_string()))
}

fn is_int(t: &str) -> bool {
    let b = t.as_bytes();
    let mut i = 0usize;
    if !b.is_empty() && (b[0] == b'+' || b[0] == b'-') {
        i = 1;
    }
    if i >= b.len() {
        return false;
    }
    b[i..].iter().all(|c| c.is_ascii_digit())
}

fn is_float(t: &str) -> bool {
    // [+-]?\d+\.\d+ — tanpa eksponen ("1e3" tetap string).
    let b = t.as_bytes();
    let mut i = 0usize;
    if !b.is_empty() && (b[0] == b'+' || b[0] == b'-') {
        i = 1;
    }
    let start_digits = i;
    while i < b.len() && b[i].is_ascii_digit() {
        i += 1;
    }
    if i == start_digits || i >= b.len() || b[i] != b'.' {
        return false;
    }
    i += 1;
    let start_frac = i;
    while i < b.len() && b[i].is_ascii_digit() {
        i += 1;
    }
    i == b.len() && i > start_frac
}

fn is_list_line(content: &str) -> bool {
    content == "-" || content.starts_with("- ")
}

/// `_parse_block`: bila indent baris < indent yang diminta -> (None, i);
/// bila baris list -> `_parse_list` dengan indent AKTUAL baris; bila
/// pemetaan -> `_parse_map` dengan indent AKTUAL baris.
/// D-1: cek kedalaman DI SINI (persis Python — cek dulu, baru batas baris).
fn parse_block(
    lines: &[(usize, String)],
    i: usize,
    indent: usize,
    kedalaman: usize,
) -> Result<(Option<Value>, usize), String> {
    if kedalaman > BATAS_KEDALAMAN {
        return Err(format!(
            "kedalaman nesting YAML melebihi batas {} level",
            BATAS_KEDALAMAN
        ));
    }
    if i >= lines.len() {
        return Ok((None, i));
    }
    let (ind, content) = lines[i].clone();
    if ind < indent {
        return Ok((None, i));
    }
    if is_list_line(&content) {
        let (v, j) = parse_list(lines, i, ind, kedalaman)?;
        Ok((Some(v), j))
    } else {
        let (v, j) = parse_map(lines, i, ind, kedalaman)?;
        Ok((Some(v), j))
    }
}

fn parse_map(
    lines: &[(usize, String)],
    mut i: usize,
    indent: usize,
    kedalaman: usize,
) -> Result<(Value, usize), String> {
    let mut pairs: Vec<(String, Value)> = Vec::new();
    while i < lines.len() {
        let (ind, content) = lines[i].clone();
        if ind != indent || is_list_line(&content) {
            break;
        }
        let (key, val) = split_key(&content)?;
        // Cek duplikat SEBELUM nilai dihitung (persis Python).
        if pairs.iter().any(|(k, _)| *k == key) {
            return Err(format!("kunci duplikat: {}", py_repr_str(&key)));
        }
        if !val.is_empty() {
            pairs.push((key, scalar(&val)?));
            i += 1;
            continue;
        }
        // Nilai bersarang: baris berikut berindentasi lebih dalam, atau
        // daftar pada indentasi yang sama dengan kunci.
        if i + 1 < lines.len() {
            let (nind, ncontent) = lines[i + 1].clone();
            if nind > indent {
                let (v2, j) = parse_block(lines, i + 1, nind, kedalaman + 1)?;
                pairs.push((key, v2.unwrap_or(Value::Null)));
                i = j;
                continue;
            }
            if nind == indent && is_list_line(&ncontent) {
                let (v2, j) = parse_list(lines, i + 1, nind, kedalaman + 1)?;
                pairs.push((key, v2));
                i = j;
                continue;
            }
        }
        pairs.push((key, Value::Null));
        i += 1;
    }
    Ok((Value::Obj(pairs), i))
}

fn parse_list(
    lines: &[(usize, String)],
    mut i: usize,
    indent: usize,
    kedalaman: usize,
) -> Result<(Value, usize), String> {
    let mut items: Vec<Value> = Vec::new();
    while i < lines.len() {
        let (ind, content) = lines[i].clone();
        if ind != indent || !is_list_line(&content) {
            break;
        }
        // rest = content[1:].strip() — hanya '-' pertama yang dibuang.
        let rest = py_strip(&content[1..]).to_string();
        if rest.is_empty() {
            // Butir bersarang di baris berikut.
            if i + 1 < lines.len() && lines[i + 1].0 > indent {
                let (v, j) = parse_block(lines, i + 1, lines[i + 1].0, kedalaman + 1)?;
                items.push(v.unwrap_or(Value::Null));
                i = j;
                continue;
            }
            items.push(Value::Null);
            i += 1;
            continue;
        }
        if is_map_line(&rest) {
            // Butir pemetaan: kunci pertama inline, sisanya di indent+2.
            let (key, val) = split_key(&rest)?;
            let mut item: Vec<(String, Value)> = Vec::new();
            if !val.is_empty() {
                item.push((key, scalar(&val)?));
                i += 1;
            } else {
                if i + 1 < lines.len() && lines[i + 1].0 > indent {
                    let (v, j) = parse_block(lines, i + 1, lines[i + 1].0, kedalaman + 1)?;
                    item.push((key, v.unwrap_or(Value::Null)));
                    i = j;
                } else {
                    item.push((key, Value::Null));
                    i += 1;
                }
            }
            // Kunci lanjutan pemetaan ini ada di indent+2.
            while i < lines.len() && lines[i].0 == indent + INDENT {
                let (k2, v2) = split_key(&lines[i].1)?;
                if item.iter().any(|(k, _)| *k == k2) {
                    return Err(format!("kunci duplikat: {}", py_repr_str(&k2)));
                }
                if !v2.is_empty() {
                    item.push((k2, scalar(&v2)?));
                    i += 1;
                } else {
                    if i + 1 < lines.len() && lines[i + 1].0 > indent + INDENT {
                        let (v3, j) = parse_block(lines, i + 1, lines[i + 1].0, kedalaman + 1)?;
                        item.push((k2, v3.unwrap_or(Value::Null)));
                        i = j;
                    } else {
                        item.push((k2, Value::Null));
                        i += 1;
                    }
                }
            }
            items.push(Value::Obj(item));
            continue;
        }
        items.push(scalar(&rest)?);
        i += 1;
    }
    Ok((Value::Arr(items), i))
}
