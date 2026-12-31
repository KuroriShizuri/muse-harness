//! Port `preflight.py` v1.2: 6 pemeriksaan deterministik + pindai
//! injection. Keluaran JSON dan exit code sama persis dengan Python.
//! Bila Python akan crash (mis. `int()` atas nilai bukan angka), Rust
//! mengembalikan galat ke stderr dengan exit 1 (tanpa JSON di stdout) —
//! perilaku keluarannya sama (Python: traceback, exit 1, tanpa JSON).
//! Situs crash yang dicerminkan (fix27): data/tests/prev bukan-dict,
//! bundle_files bukan-daftar atau berisi bukan-string, entri peta
//! bukan-dict, change bukan-string, note truthy bukan-string.
//! `check_map` mencerminkan iterasi Python (fix28): `""`/`{}` diterima
//! (iterasi kosong, 0 perubahan), string/dict tak-kosong masuk guard
//! entri bukan-dict, nilai bukan-iterable galat.

use crate::json::Value;
use crate::pystr::{py_strip, py_splitlines};
use crate::regexlite::{search_pattern, Step};
use std::cmp::Ordering;
use std::path::Path;

/// Bilangan bulat presisi arbitrer, cerminan `int()` Python.
///
/// Disimpan sebagai digit kanonik: opsional `-` + digit tanpa nol
/// awalan (`"0"` untuk nol). Perbandingan dan penjumlahan dikerjakan
/// atas digit (banding tanda, lalu panjang, lalu leksikografis) —
/// tanpa batas i64/i128, supaya hitungan preflight di luar i64
/// (2**63, 10**30, 10**1000) berperilaku seperti Python (M-2 fix26).
/// Dipakai HANYA untuk aritmetika preflight (jumlah total,
/// total-tidak-turun, skip-tidak-naik): hitungan tidak pernah dipakai
/// sebagai indeks, jadi tidak ada yang perlu dimuat ke i64.
#[derive(Clone, Debug, PartialEq, Eq)]
struct PyInt(String);

impl PyInt {
    fn from_i64(n: i64) -> Self {
        PyInt(n.to_string())
    }

    fn zero() -> Self {
        PyInt("0".to_string())
    }

    /// Kanonikalisasi digit mentah (opsional `-` + digit): buang nol
    /// awalan; `"-0"`/kosong -> `"0"`.
    fn canonical(signed: &str) -> Self {
        let (neg, digits) = match signed.strip_prefix('-') {
            Some(d) => (true, d),
            None => (false, signed),
        };
        let digits = digits.trim_start_matches('0');
        if digits.is_empty() {
            return PyInt::zero();
        }
        PyInt(if neg {
            format!("-{}", digits)
        } else {
            digits.to_string()
        })
    }

    fn is_negative(&self) -> bool {
        self.0.starts_with('-')
    }

    fn digits(&self) -> &str {
        self.0.strip_prefix('-').unwrap_or(&self.0)
    }

    /// Banding nilai absolut: panjang dulu, lalu leksikografis.
    fn cmp_abs(&self, other: &Self) -> Ordering {
        self.digits()
            .len()
            .cmp(&other.digits().len())
            .then_with(|| self.digits().cmp(other.digits()))
    }

    /// Penjumlahan digit dari belakang, dengan carry.
    fn add_abs(a: &str, b: &str) -> String {
        let mut out = Vec::new();
        let mut carry = 0u8;
        let (ab, bb): (Vec<u8>, Vec<u8>) =
            (a.bytes().rev().collect(), b.bytes().rev().collect());
        for i in 0..ab.len().max(bb.len()) {
            let da = if i < ab.len() { ab[i] - b'0' } else { 0 };
            let db = if i < bb.len() { bb[i] - b'0' } else { 0 };
            let s = da + db + carry;
            out.push(b'0' + (s % 10));
            carry = s / 10;
        }
        if carry > 0 {
            out.push(b'0' + carry);
        }
        out.reverse();
        String::from_utf8(out).expect("digit ascii")
    }

    /// `|a| - |b|`; mensyaratkan `|a| >= |b|`.
    fn sub_abs(a: &str, b: &str) -> String {
        let mut out = Vec::new();
        let mut borrow = 0i8;
        let (ab, bb): (Vec<u8>, Vec<u8>) =
            (a.bytes().rev().collect(), b.bytes().rev().collect());
        for i in 0..ab.len() {
            let da = (ab[i] - b'0') as i8 - borrow;
            let db = if i < bb.len() { (bb[i] - b'0') as i8 } else { 0 };
            let mut d = da - db;
            if d < 0 {
                d += 10;
                borrow = 1;
            } else {
                borrow = 0;
            }
            out.push(b'0' + (d as u8));
        }
        debug_assert_eq!(borrow, 0);
        while out.len() > 1 && *out.last().unwrap() == b'0' {
            out.pop();
        }
        out.reverse();
        String::from_utf8(out).expect("digit ascii")
    }

    fn add(&self, other: &Self) -> Self {
        if self.is_negative() == other.is_negative() {
            let sum = Self::add_abs(self.digits(), other.digits());
            PyInt::canonical(&format!(
                "{}{}",
                if self.is_negative() { "-" } else { "" },
                sum
            ))
        } else {
            match self.cmp_abs(other) {
                Ordering::Equal => PyInt::zero(),
                Ordering::Greater => {
                    let diff = Self::sub_abs(self.digits(), other.digits());
                    PyInt::canonical(&format!(
                        "{}{}",
                        if self.is_negative() { "-" } else { "" },
                        diff
                    ))
                }
                Ordering::Less => {
                    let diff = Self::sub_abs(other.digits(), self.digits());
                    PyInt::canonical(&format!(
                        "{}{}",
                        if other.is_negative() { "-" } else { "" },
                        diff
                    ))
                }
            }
        }
    }
}

impl std::fmt::Display for PyInt {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}

impl Ord for PyInt {
    fn cmp(&self, other: &Self) -> Ordering {
        match (self.is_negative(), other.is_negative()) {
            (true, false) => Ordering::Less,
            (false, true) => Ordering::Greater,
            (false, false) => self.cmp_abs(other),
            (true, true) => self.cmp_abs(other).reverse(),
        }
    }
}

impl PartialOrd for PyInt {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

/// `int(v)` Python untuk nilai JSON (int/float/str/bool), presisi
/// arbitrer untuk int dan string digit (cerminan `int()` Python yang
/// tidak punya batas i64). Galat bila bukan angka — cerminan crash
/// Python (TypeError/ValueError). Float dipotong ke nol seperti
/// `int()` Python; diterima bila hasil potongan muat i64 (M-1 fix27).
/// Float di luar i64 (mis. `1e30`, atau `2**63.0` tepat) tetap ditolak
/// — divergensi terdokumentasi di CHANGELOG, bukan opsi penuh konversi
/// f64 ke digit.
fn py_int(v: &Value) -> Result<PyInt, String> {
    match v {
        Value::Int(i) => Ok(PyInt::from_i64(*i)),
        // Token digit mentah fix25 (M-1): sudah kanonik di json.rs.
        Value::BigInt(s) => Ok(PyInt::canonical(s)),
        Value::Float(f) => {
            if !f.is_finite() {
                return Err(format!("int() gagal untuk nilai {}", v.py_str()));
            }
            let t = f.trunc();
            if t >= i64::MIN as f64 && t < 9.223372036854776e18 {
                Ok(PyInt::from_i64(t as i64))
            } else {
                Err(format!("int() gagal untuk nilai {}", v.py_str()))
            }
        }
        Value::Bool(b) => Ok(if *b { PyInt::from_i64(1) } else { PyInt::zero() }),
        Value::Str(s) => {
            let t = py_strip(s);
            let (neg, rest) = if let Some(r) = t.strip_prefix('-') {
                (true, r)
            } else if let Some(r) = t.strip_prefix('+') {
                (false, r)
            } else {
                (false, t)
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
            Ok(PyInt::canonical(&format!(
                "{}{}",
                if neg { "-" } else { "" },
                digits
            )))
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
    let mut total = PyInt::zero();
    for k in keys {
        total = total.add(&py_int(tests.get(k).unwrap())?);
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
        Some(Value::BigInt(s)) => s == "0",
        Some(Value::Float(f)) => *f == 0.0,
        Some(Value::Str(s)) => s.is_empty(),
        Some(Value::Arr(a)) => a.is_empty(),
    };
    if prev_missing {
        return Ok(Check {
            name: "total-tidak-turun",
            ok: None,
            detail: "dilewati (data run sebelumnya tidak ada)".to_string(),
        });
    }
    // Python: `"total" not in tests` — crash bila tests bukan dict
    // (M-3a fix27). Kunci tests yang tidak ada = {} (dict) di Python,
    // jadi tidak crash dan tetap dilewati.
    if !matches!(data.get("tests"), None | Some(Value::Obj(_))) {
        return Err("tests bukan pemetaan".to_string());
    }
    if tests.get("total").is_none() {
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
        Some(Value::BigInt(s)) => s == "0",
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
    // Python memanggil prev.get(...) dan tests.get(...) tanpa syarat
    // di sini — crash bila prev/tests bukan dict (M-3a + lubang
    // tambahan fix27). Kunci tests yang tidak ada = {} (dict) di
    // Python, jadi tidak crash.
    if !matches!(prev, Some(Value::Obj(_))) {
        return Err("prev bukan pemetaan".to_string());
    }
    if !matches!(data.get("tests"), None | Some(Value::Obj(_))) {
        return Err("tests bukan pemetaan".to_string());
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

/// Kebenaran Python (`bool(v)`) atas nilai JSON. Dipakai di semua
/// tempat Python memakai `or`/`not` atas nilai JSON (`files or []`,
/// `tests or []`, `(note or "")`).
fn py_truthy(v: &Value) -> bool {
    match v {
        Value::Null => false,
        Value::Bool(b) => *b,
        Value::Int(i) => *i != 0,
        // Token sudah kanonik ("-0" tidak terjangkau); jaga-jaga bila
        // ada yang lolos normalisasi.
        Value::BigInt(s) => s != "0" && s != "-0",
        Value::Float(f) => *f != 0.0,
        Value::Str(s) => !s.is_empty(),
        Value::Arr(a) => !a.is_empty(),
        Value::Obj(p) => !p.is_empty(),
    }
}

fn entry_tests_truthy(e: &Value) -> bool {
    match e.get("tests") {
        None => false,
        Some(v) => py_truthy(v),
    }
}

fn entry_note_stripped(e: &Value) -> Result<String, String> {
    match e.get("note") {
        None => Ok(String::new()),
        Some(Value::Str(s)) => Ok(py_strip(s).to_string()),
        // Python: (note or "").strip() — nilai falsy -> "" (M-3b fix27).
        // Nilai truthy bukan-string tetap galat (Python crash .strip()).
        Some(v) if !py_truthy(v) => Ok(String::new()),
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
        // Python: `for e in entries` tanpa cek daftar (fix28 M-1) —
        // string iterasi karakter, dict iterasi kunci; keduanya masuk
        // guard entri bukan-dict di bawah (kecuali "" / {} yang nol
        // iterasi -> ok True, 0 perubahan).
        Some(Value::Str(s)) => s.chars().map(|c| Value::Str(c.to_string())).collect(),
        Some(Value::Obj(o)) => o.iter().map(|(k, _)| Value::Str(k.clone())).collect(),
        Some(_) => {
            // Python: iterasi atas nilai bukan-iterable -> TypeError (crash).
            return Err("change_test_map bukan daftar".to_string());
        }
    };
    let mut empty: Vec<String> = Vec::new();
    let mut noted: Vec<String> = Vec::new();
    for e in &entries {
        // Python: e.get(...) -> crash bila entri bukan dict (M-3
        // tambahan fix27).
        if !matches!(e, Value::Obj(_)) {
            return Err("entri peta-perubahan bukan pemetaan".to_string());
        }
        let has_tests = entry_tests_truthy(e);
        if has_tests {
            // Python short-circuit: note tidak pernah disentuh bila
            // entri punya tes (M-3b fix27).
            continue;
        }
        let note = entry_note_stripped(e)?;
        if note.is_empty() {
            empty.push(change_name(e)?);
        } else {
            noted.push(change_name(e)?);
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

fn change_name(e: &Value) -> Result<String, String> {
    match e.get("change") {
        Some(Value::Str(s)) => Ok(s.clone()),
        // Python: ", ".join(...) -> TypeError bila change bukan string
        // dan entri masuk daftar kosong/bercatatan (M-3c fix27).
        // Entri yang punya tes tidak pernah sampai ke sini (short-circuit).
        Some(_) => Err("change bukan string".to_string()),
        None => Ok("?".to_string()),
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
    // Python: data.get(...) -> crash bila data bukan dict (M-3
    // tambahan fix27).
    if !matches!(data, Value::Obj(_)) {
        return Err("data preflight bukan pemetaan".to_string());
    }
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
    // Cerminan Python persis (`files or []`, lalu iterasi):
    // - kunci tidak ada / nilai falsy -> daftar kosong;
    // - string -> per karakter sebagai nama berkas (M-2 fix27);
    // - dict -> per kunci (M-2 fix27);
    // - daftar -> elemen harus string, bila tidak galat (Python crash
    //   Path(...) -> TypeError, M-3d fix27);
    // - int/float/bool truthy lain -> galat (Python crash iterasi, M-2).
    let files: Vec<String> = match data.get("bundle_files") {
        None => Vec::new(),
        Some(v) if !py_truthy(v) => Vec::new(),
        Some(Value::Str(s)) => s.chars().map(|c| c.to_string()).collect(),
        Some(Value::Obj(pairs)) => pairs.iter().map(|(k, _)| k.clone()).collect(),
        Some(Value::Arr(a)) => {
            let mut out = Vec::new();
            for el in a {
                match el {
                    Value::Str(s) => out.push(s.clone()),
                    _ => return Err("bundle_files berisi bukan-string".to_string()),
                }
            }
            out
        }
        Some(_) => return Err("bundle_files bukan daftar".to_string()),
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
