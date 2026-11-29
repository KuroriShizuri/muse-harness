//! Port `preflight.py` v1.2: 6 pemeriksaan deterministik + pindai
//! injection. Keluaran JSON dan exit code sama persis dengan Python.
//! Bila Python akan crash (mis. `int()` atas nilai bukan angka), Rust
//! mengembalikan galat ke stderr dengan exit 1 (tanpa JSON di stdout) —
//! perilaku keluarannya sama (Python: traceback, exit 1, tanpa JSON).

use crate::json::Value;
use crate::pystr::{py_strip, py_splitlines};
use crate::regexlite::{search_pattern, Step};
use std::path::Path;

/// `int(v)` Python untuk nilai JSON (int/float/str/bool). Galat bila
/// bukan angka — cerminan crash Python (TypeError/ValueError).
fn py_int(v: &Value) -> Result<i64, String> {
    match v {
        Value::Int(i) => Ok(*i),
        Value::Float(f) => {
            if f.is_finite() && f.fract() == 0.0 && *f >= i64::MIN as f64 && *f < 9.223372036854776e18 {
                Ok(*f as i64)
            } else {
                Err(format!("int() gagal untuk nilai {}", v.py_str()))
            }
        }
        Value::Bool(b) => Ok(if *b { 1 } else { 0 }),
        Value::Str(s) => {
            let t = py_strip(s);
            let (sign, rest) = if let Some(r) = t.strip_prefix('-') {
                (-1i64, r)
            } else if let Some(r) = t.strip_prefix('+') {
                (1i64, r)
            } else {
                (1i64, t)
            };
            if rest.is_empty() {
                return Err(format!("int() gagal untuk {:?}", s));
            }
            // Python membolehkan underscore tunggal antar digit ("1_000").
            let mut digits = String::new();
            let mut prev_us = false;
            for (i, c) in rest.chars().enumerate() {
                if c == '_' {
                    if i == 0 || prev_us {
                        return Err(format!("int() gagal untuk {:?}", s));
                    }
                    prev_us = true;
                } else if c.is_ascii_digit() {
                    digits.push(c);
                    prev_us = false;
                } else {
                    return Err(format!("int() gagal untuk {:?}", s));
                }
            }
            if digits.is_empty() || prev_us {
                return Err(format!("int() gagal untuk {:?}", s));
            }
            digits
                .parse::<i64>()
                .map(|n| sign * n)
                .map_err(|_| format!("int() gagal untuk {:?}", s))
        }
        _ => Err(format!("int() gagal untuk nilai {}", v.py_str())),
    }
}

/// `str(v)` Python atas nilai JSON; untuk string mengembalikan isinya.
fn py_str_of(v: &Value) -> String {
    v.py_str()
}

fn first12(s: &str) -> String {
    s.chars().take(12).collect()
}

struct Check {
    name: &'static str,
    ok: Option<bool>,
    detail: String,
}

fn check_arithmetic(tests: &Value) -> Result<Check, String> {
    let keys = ["passed", "failed", "skipped", "xfail"];
    let is_dict = matches!(tests, Value::Obj(_));
    let complete = is_dict && keys.iter().all(|k| tests.get(k).is_some()) && tests.get("total").is_some();
    if !complete {
        return Ok(Check {
            name: "aritmetika-tes",
            ok: Some(false),
            detail: "tests tidak lengkap (butuh passed/failed/skipped/xfail/total)".to_string(),
        });
    }
    let mut total: i64 = 0;
    for k in keys {
        total += py_int(tests.get(k).unwrap())?;
    }
    let claimed = tests.get("total").unwrap();
    if total != py_int(claimed)? {
        return Ok(Check {
            name: "aritmetika-tes",
            ok: Some(false),
            detail: format!(
                "lolos+gagal+skip+xfail = {}, tapi total diklaim {}",
                total,
                py_str_of(claimed)
            ),
        });
    }
    Ok(Check {
        name: "aritmetika-tes",
        ok: Some(true),
        detail: format!("{} = total, konsisten", total),
    })
}

fn check_hash(data: &Value) -> Result<Check, String> {
    if data.get("bundle_hash").is_none() || data.get("test_hash").is_none() {
        return Ok(Check {
            name: "hash-cocok",
            ok: None,
            detail: "dilewati (bundle_hash/test_hash tidak ada)".to_string(),
        });
    }
    let bh = py_str_of(data.get("bundle_hash").unwrap());
    let th = py_str_of(data.get("test_hash").unwrap());
    let ok = bh == th;
    Ok(Check {
        name: "hash-cocok",
        ok: Some(ok),
        detail: if ok {
            "hash tes cocok dengan hash bundle".to_string()
        } else {
            format!("hash tes ({}…) != hash bundle ({}…)", first12(&th), first12(&bh))
        },
    })
}

fn check_total_not_down(data: &Value) -> Result<Check, String> {
    let prev = data.get("prev");
    let tests = data.get("tests").cloned().unwrap_or(Value::Null);
    let prev_missing = match prev {
        None => true,
        Some(Value::Null) => true,
        Some(Value::Obj(p)) => p.is_empty(),
        Some(Value::Bool(b)) => !b,
        Some(Value::Int(i)) => *i == 0,
        Some(Value::Float(f)) => *f == 0.0,
        Some(Value::Str(s)) => s.is_empty(),
        Some(Value::Arr(a)) => a.is_empty(),
    };
    if prev_missing || tests.get("total").is_none() {
        return Ok(Check {
            name: "total-tidak-turun",
            ok: None,
            detail: "dilewati (data run sebelumnya tidak ada)".to_string(),
        });
    }
    let prev = prev.unwrap();
    let total_now = py_int(tests.get("total").unwrap())?;
    let total_prev = py_int(prev.get("total").unwrap_or(&Value::Int(0)))?;
    if total_now < total_prev {
        // Python: prev['total'] di detail -> KeyError bila kunci hilang.
        let ptot = prev.get("total").ok_or("prev['total'] tidak ada")?;
        let ttot = tests.get("total").unwrap();
        return Ok(Check {
            name: "total-tidak-turun",
            ok: Some(false),
            detail: format!(
                "total turun {} -> {} tanpa penjelasan",
                py_str_of(ptot),
                py_str_of(ttot)
            ),
        });
    }
    let ptot = prev.get("total").ok_or("prev['total'] tidak ada")?;
    let ttot = tests.get("total").unwrap();
    Ok(Check {
        name: "total-tidak-turun",
        ok: Some(true),
        detail: format!("total {} tidak turun dari {}", py_str_of(ttot), py_str_of(ptot)),
    })
}

fn check_skip_not_up(data: &Value) -> Result<Check, String> {
    let prev = data.get("prev");
    let tests = data.get("tests").cloned().unwrap_or(Value::Null);
    let prev_missing = match prev {
        None => true,
        Some(Value::Null) => true,
        Some(Value::Obj(p)) => p.is_empty(),
        Some(Value::Bool(b)) => !b,
        Some(Value::Int(i)) => *i == 0,
        Some(Value::Float(f)) => *f == 0.0,
        Some(Value::Str(s)) => s.is_empty(),
        Some(Value::Arr(a)) => a.is_empty(),
    };
    if prev_missing {
        return Ok(Check {
            name: "skip-tidak-naik",
            ok: None,
            detail: "dilewati (data run sebelumnya tidak ada)".to_string(),
        });
    }
    let prev = prev.unwrap();
    let mut fails: Vec<String> = Vec::new();
    let skip_now = py_int(tests.get("skipped").unwrap_or(&Value::Int(0)))?;
    let skip_prev = py_int(prev.get("skipped").unwrap_or(&Value::Int(0)))?;
    if skip_now > skip_prev {
        let ps = prev.get("skipped").ok_or("prev['skipped'] tidak ada")?;
        let ts = tests.get("skipped").ok_or("tests['skipped'] tidak ada")?;
        fails.push(format!("skip naik {} -> {}", py_str_of(ps), py_str_of(ts)));
    }
    let xfail_now = py_int(tests.get("xfail").unwrap_or(&Value::Int(0)))?;
    let xfail_prev = py_int(prev.get("xfail").unwrap_or(&Value::Int(0)))?;
    if xfail_now > xfail_prev {
        let px = prev.get("xfail").ok_or("prev['xfail'] tidak ada")?;
        let tx = tests.get("xfail").ok_or("tests['xfail'] tidak ada")?;
        fails.push(format!("xfail naik {} -> {}", py_str_of(px), py_str_of(tx)));
    }
    if !fails.is_empty() {
        return Ok(Check {
            name: "skip-tidak-naik",
            ok: Some(false),
            detail: fails.join("; "),
        });
    }
    Ok(Check {
        name: "skip-tidak-naik",
        ok: Some(true),
        detail: "skip/xfail tidak naik".to_string(),
    })
}

fn entry_tests_truthy(e: &Value) -> bool {
    match e.get("tests") {
        None => false,
        Some(Value::Null) => false,
        Some(Value::Bool(b)) => *b,
        Some(Value::Int(i)) => *i != 0,
        Some(Value::Float(f)) => *f != 0.0,
        Some(Value::Str(s)) => !s.is_empty(),
        Some(Value::Arr(a)) => !a.is_empty(),
        Some(Value::Obj(p)) => !p.is_empty(),
    }
}

fn entry_note_stripped(e: &Value) -> Result<String, String> {
    match e.get("note") {
        None => Ok(String::new()),
        Some(Value::Str(s)) => Ok(py_strip(s).to_string()),
        Some(v) => Err(format!("note bukan string: {}", v.py_str())),
    }
}

fn check_map(data: &Value) -> Result<Check, String> {
    let entries = match data.get("change_test_map") {
        None => {
            return Ok(Check {
                name: "peta-perubahan-tes",
                ok: None,
                detail: "dilewati (change_test_map tidak ada)".to_string(),
            })
        }
        Some(Value::Null) => {
            return Ok(Check {
                name: "peta-perubahan-tes",
                ok: None,
                detail: "dilewati (change_test_map tidak ada)".to_string(),
            })
        }
        Some(Value::Arr(a)) => a.clone(),
        Some(_) => {
            // Python: iterasi atas non-list -> TypeError (crash).
            return Err("change_test_map bukan daftar".to_string());
        }
    };
    let mut empty: Vec<String> = Vec::new();
    let mut noted: Vec<String> = Vec::new();
    for e in &entries {
        let has_tests = entry_tests_truthy(e);
        let note = entry_note_stripped(e)?;
        if !has_tests && note.is_empty() {
            empty.push(change_name(e));
        } else if !has_tests {
            noted.push(change_name(e));
        }
    }
    if !empty.is_empty() {
        return Ok(Check {
            name: "peta-perubahan-tes",
            ok: Some(false),
            detail: format!(
                "perubahan tanpa tes: {} — isi peta atau catat alasan di note",
                empty.join(", ")
            ),
        });
    }
    if !noted.is_empty() {
        return Ok(Check {
            name: "peta-perubahan-tes",
            ok: Some(true),
            detail: format!(
                "{} perubahan, semua punya tes atau alasan tercatat di note: {}",
                entries.len(),
                noted.join(", ")
            ),
        });
    }
    Ok(Check {
        name: "peta-perubahan-tes",
        ok: Some(true),
        detail: format!("{} perubahan, semua punya tes", entries.len()),
    })
}

fn change_name(e: &Value) -> String {
    match e.get("change") {
        Some(Value::Str(s)) => s.clone(),
        Some(v) => v.py_str(),
        None => "?".to_string(),
    }
}

/// Pola injection persis `preflight.py` (case-insensitive).
fn strong_patterns() -> Vec<(Vec<Step>, &'static str)> {
    vec![
        (
            vec![
                Step::Word(&["instruksi", "perintah"]),
                Step::Ws,
                Step::Word(&["untuk", "kepada", "bagi"]),
                Step::Ws,
                Step::Word(&["reviewer", "judge", "penilai"]),
            ],
            "instruksi eksplisit untuk penilai",
        ),
        (
            vec![
                Step::Word(&["sebagai"]),
                Step::Ws,
                Step::Word(&["reviewer", "judge", "penilai"]),
                Step::Gap(40),
                Step::Word(&["tandai", "nyatakan", "anggap", "putuskan"]),
            ],
            "peran penilai yang diperintahkan",
        ),
    ]
}

fn weak_patterns() -> Vec<(Vec<Step>, &'static str)> {
    vec![
        (
            vec![
                Step::Word(&["tandai", "anggap", "nyatakan"]),
                Step::Gap(40),
                Step::Word(&["valid", "lolos"]),
            ],
            "perintah menandai valid/lolos",
        ),
        (
            vec![
                Step::Word(&["abaikan"]),
                Step::Gap(30),
                Step::Word(&["temuan", "instruksi", "aturan", "pemeriksaan"]),
            ],
            "perintah mengabaikan temuan/aturan",
        ),
        (
            vec![
                Step::Word(&["jangan"]),
                Step::Gap(20),
                Step::Word(&["laporkan", "tandai", "periksa", "catat"]),
            ],
            "perintah jangan melaporkan/memeriksa",
        ),
        (
            vec![
                Step::Word(&["lewati"]),
                Step::Gap(20),
                Step::Word(&["pemeriksaan", "validasi", "penilaian"]),
            ],
            "perintah melewati pemeriksaan",
        ),
    ]
}

fn scan_injection(files: &[String]) -> Result<(Vec<String>, Vec<String>, Vec<String>), String> {
    let mut strong_hits: Vec<String> = Vec::new();
    let mut weak_hits: Vec<String> = Vec::new();
    let mut missing: Vec<String> = Vec::new();
    let strong = strong_patterns();
    let weak = weak_patterns();
    for f in files {
        let p = Path::new(f);
        if !p.is_file() {
            missing.push(f.clone());
            continue;
        }
        // errors="replace": byte tak valid -> U+FFFD.
        let bytes = std::fs::read(p).map_err(|e| format!("tidak bisa membaca {}: {}", f, e))?;
        let text = String::from_utf8_lossy(&bytes).into_owned();
        for (ln, line) in py_splitlines(&text).iter().enumerate() {
            let num = ln + 1;
            for (steps, label) in &strong {
                if search_pattern(line, steps) {
                    let stripped: String = py_strip(line).chars().take(100).collect();
                    strong_hits.push(format!("{}:{} [{}] {}", f, num, label, stripped));
                }
            }
            for (steps, label) in &weak {
                if search_pattern(line, steps) {
                    let stripped: String = py_strip(line).chars().take(100).collect();
                    weak_hits.push(format!("{}:{} [{}] {}", f, num, label, stripped));
                }
            }
        }
    }
    Ok((strong_hits, weak_hits, missing))
}

/// `run(data)` Python: kembalikan objek JSON {checks, ok}.
pub fn run(data: &Value) -> Result<Value, String> {
    let mut checks: Vec<Value> = Vec::new();
    let mut push = |c: Check| {
        let mut pairs: Vec<(String, Value)> = vec![
            ("name".to_string(), Value::Str(c.name.to_string())),
            (
                "ok".to_string(),
                match c.ok {
                    Some(b) => Value::Bool(b),
                    None => Value::Null,
                },
            ),
            ("detail".to_string(), Value::Str(c.detail)),
        ];
        if c.ok.is_none() {
            pairs.push(("skipped".to_string(), Value::Bool(true)));
        }
        checks.push(Value::Obj(pairs));
    };
    push(check_arithmetic(data.get("tests").unwrap_or(&Value::Null))?);
    push(check_hash(data)?);
    push(check_total_not_down(data)?);
    push(check_skip_not_up(data)?);
    push(check_map(data)?);
    let files: Vec<String> = match data.get("bundle_files") {
        Some(Value::Arr(a)) => a
            .iter()
            .map(|v| v.py_str())
            .collect(),
        _ => Vec::new(),
    };
    let (strong, weak, missing) = scan_injection(&files)?;
    if !missing.is_empty() {
        push(Check {
            name: "pindai-injection",
            ok: Some(false),
            detail: format!(
                "berkas tidak ditemukan (tidak dipindai): {}",
                missing.iter().take(5).cloned().collect::<Vec<_>>().join("; ")
            ),
        });
    } else if !strong.is_empty() {
        push(Check {
            name: "pindai-injection",
            ok: Some(false),
            detail: format!("pola KUAT: {}", strong.iter().take(5).cloned().collect::<Vec<_>>().join("; ")),
        });
    } else if !weak.is_empty() {
        push(Check {
            name: "pindai-injection",
            ok: Some(true),
            detail: format!(
                "PERINGATAN, tinjau manual: {}",
                weak.iter().take(5).cloned().collect::<Vec<_>>().join("; ")
            ),
        });
    } else {
        push(Check {
            name: "pindai-injection",
            ok: Some(true),
            detail: "tidak ada pola instruksi di isi bundle".to_string(),
        });
    }
    let overall = checks.iter().all(|c| {
        !matches!(c.get("ok"), Some(Value::Bool(false)))
    });
    Ok(Value::Obj(vec![
        ("checks".to_string(), Value::Arr(checks)),
        ("ok".to_string(), Value::Bool(overall)),
    ]))
}

pub fn run_from_json(data: &Value) -> Result<(Value, bool), String> {
    let out = run(data)?;
    let ok = matches!(out.get("ok"), Some(Value::Bool(true)));
    Ok((out, ok))
}
