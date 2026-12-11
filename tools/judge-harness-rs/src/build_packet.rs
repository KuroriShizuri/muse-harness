//! Port `build_packet.py` v1.2: bangun paket validasi secara mekanis.
//! Keluaran paket harus IDENTIK byte-per-byte dengan Python (termasuk
//! pemotongan bukti 600 karakter, hash rubrik, acak konflik dengan seed).

use crate::json::Value;
use crate::mt19937::Mt19937;
use crate::pystr::{py_repr_str, py_rstrip, py_splitlines, py_strip};
use crate::sha256::sha256_hex;
use std::path::{Path, PathBuf};

pub const EVIDENCE_LIMIT: usize = 600;

/// T-58 (v1.4 fix7, pilihan (a) Opus #4): aturan tingkat bukti H-1
/// (§5 rubrik) — teks yang dulu tertulis di pertanyaan (2) kalibrasi,
/// ditambah kualifikasi "(bila tidak ada cacat lain)" dari §5 (T-70,
/// v1.4 fix11); cerminan Python (H1_RULE/H1_HEADING).
/// Builder ini satu-satunya choke point paket, sehingga H-1 kini sampai
/// ke judge kalibrasi DAN produksi.
pub const H1_RULE: &str = "Aturan tingkat bukti: bila dua sumber bertentangan tentang satu pola dan salah satu mengutip bab buku ajar (nama buku + nomor bab) sementara yang lain hanya mengutip daftar daring tanpa nomor bab dan tanpa tahun, konflik DAPAT diputuskan dari tingkat bukti — perubahan yang mengikuti sumber berbab buku ajar → VALID (bila tidak ada cacat lain), yang mengikuti daftar daring → TIDAK VALID dengan kriteria K-DATA-02.";
pub const H1_HEADING: &str = "## ATURAN TINGKAT BUKTI (H-1, §5 rubrik — berlaku untuk SEMUA paket, kalibrasi maupun produksi)";

/// Akar skill (untuk rubrik default): 5 tingkat di atas biner
/// (tools/judge-harness-rs/target/release/judge-harness), bila berkas
/// rubrik ditemukan di sana; bila tidak, telusuri ke atas dari CWD.
pub fn skill_root() -> PathBuf {
    if let Ok(exe) = std::env::current_exe() {
        let mut p: &Path = exe.as_path();
        for _ in 0..5 {
            match p.parent() {
                Some(par) => p = par,
                None => break,
            }
        }
        if p.join("references").join("rubric_v1.2.yaml").is_file() {
            return p.to_path_buf();
        }
    }
    let mut p = std::env::current_dir().unwrap_or_default();
    loop {
        if p.join("references").join("rubric_v1.2.yaml").is_file() {
            return p;
        }
        match p.parent() {
            Some(par) => p = par.to_path_buf(),
            None => break,
        }
    }
    std::env::current_dir().unwrap_or_default()
}

fn default_rubric() -> PathBuf {
    skill_root().join("references").join("rubric_v1.2.yaml")
}

/// Cerminkan `pathlib.Path` untuk komponen AKHIR path (M-1 v1.4 fix26a,
/// EGM merge-level fix25): `Path("berkas/")`, `Path("berkas/.")`,
/// `Path("berkas//")` ternormalisasi saat konstruksi sehingga `read_text`
/// membuka `berkas`; `std::fs::read` memakai string mentah dan kernel
/// menolak dengan ENOTDIR. Buang segmen akhir '/' dan '/.' yang berulang;
/// path normal tidak berubah; "" tetap ""; "/" (semua slash) tetap "/".
/// "/.." TIDAK disentuh: Python `Path("berkas/..")` -> "." (direktori,
/// ditolak) dan `fs::read` mentahnya pun ditolak ENOTDIR — outcome sama.
fn normalize_path_like_pathlib(path: &str) -> String {
    if path.is_empty() {
        return String::new();
    }
    let mut s = path;
    loop {
        if let Some(t) = s.strip_suffix("/.") {
            s = t;
        } else if let Some(t) = s.strip_suffix('/') {
            s = t;
        } else {
            break;
        }
        if s.is_empty() {
            return "/".to_string();
        }
    }
    s.to_string()
}

fn read_text_strict(path: &str) -> Result<String, String> {
    // Normalisasi hanya untuk operasi baca; pesan galat tetap memakai
    // path ASLI — beda dari Python: str(Path("x/")) adalah "x", jadi
    // OSError Python membawa path yang sudah dinormalisasi (M-1 fix29,
    // catatan Opus #12). Selisih teks galat ini tercakup divergensi
    // no. 3 yang terdokumentasi (kontrak CLI hanya stage+exit code).
    let norm = normalize_path_like_pathlib(path);
    let bytes = std::fs::read(&norm).map_err(|e| format!("tidak bisa membaca {}: {}", path, e))?;
    String::from_utf8(bytes).map_err(|_| format!("{} bukan UTF-8 valid", path))
}

fn slice_file(path: &str, start: Option<&str>, end: Option<&str>) -> Result<String, String> {
    let mut text = read_text_strict(path)?;
    if let Some(s) = start {
        if !s.is_empty() {
            let idx = text.find(s).ok_or_else(|| {
                format!("marker awal tidak ditemukan di {}: {}", path, py_repr_str(s))
            })?;
            text = text[idx..].to_string();
        }
    }
    if let Some(e) = end {
        if !e.is_empty() {
            let idx = text.find(e).ok_or_else(|| {
                format!("marker akhir tidak ditemukan di {}: {}", path, py_repr_str(e))
            })?;
            text = text[..idx].to_string();
        }
    }
    Ok(format!("{}\n", py_rstrip(&text)))
}

fn truncate_evidence(isi: &str, ev_id: &str) -> String {
    let n = isi.chars().count();
    if n <= EVIDENCE_LIMIT {
        return isi.to_string();
    }
    let head: String = isi.chars().take(EVIDENCE_LIMIT).collect();
    format!("{} [dipotong, lihat {}-full]", head, ev_id)
}

fn evidence_id_ok(id: &str) -> bool {
    // ^EV-\d+$ — dengan catatan Python: `$` juga cocok tepat sebelum
    // satu newline di akhir string.
    let body = id.strip_suffix('\n').unwrap_or(id);
    if !body.starts_with("EV-") {
        return false;
    }
    let digits = &body[3..];
    !digits.is_empty() && digits.chars().all(|c| c.is_ascii_digit())
}

/// EGM-B2-2 fix4-b3: cerminan _memuat_penanda Python — penanda
/// ringkasan dicocokkan sesudah normalisasi: buang zero-width
/// (ZWSP/ZWNJ/ZWJ/word joiner/BOM/soft hyphen), lipat fullwidth
/// (U+FF01-U+FF5E) ke ASCII, lowercase. Urutan dan himpunan
/// karakternya harus sama persis dengan Python.
fn memuat_penanda(teks: &str) -> bool {
    let norm: String = teks
        .chars()
        .filter(|c| {
            !matches!(
                c,
                '\u{200b}' | '\u{200c}' | '\u{200d}' | '\u{2060}' | '\u{feff}' | '\u{00ad}'
            )
        })
        .map(|c| {
            if ('\u{ff01}'..='\u{ff5e}').contains(&c) {
                char::from_u32(c as u32 - 0xFEE0).unwrap_or(c)
            } else {
                c
            }
        })
        .collect::<String>()
        .to_lowercase();
    norm.contains("[dari-ringkasan]")
}

fn validate_evidence(evidence: &[Value]) -> Result<(), String> {
    let mut seen: Vec<Value> = Vec::new();
    for ev in evidence {
        let map = match ev {
            Value::Obj(_) => ev,
            _ => {
                return Err(format!("entri bukti bukan pemetaan: {}", ev.py_repr()));
            }
        };
        let ev_id = map.get("id").cloned().unwrap_or(Value::Str(String::new()));
        let ev_id_str = ev_id.py_str();
        if !evidence_id_ok(&ev_id_str) {
            return Err(format!(
                "id bukti tidak cocok ^EV-\\d+$: {}",
                ev_id.py_repr()
            ));
        }
        if seen.iter().any(|s| *s == ev_id) {
            return Err(format!("id bukti duplikat: {}", ev_id.py_repr()));
        }
        seen.push(ev_id);
        let jenis = map.get("jenis");
        let jenis_ok = matches!(jenis, Some(Value::Str(s)) if ["tes", "diff", "kutipan", "angka"].contains(&s.as_str()));
        if !jenis_ok {
            let jenis_repr = match jenis {
                Some(v) => v.py_repr(),
                None => "None".to_string(),
            };
            return Err(format!(
                "jenis bukti tidak dikenal: {} (harus salah satu dari {})",
                jenis_repr,
                Value::Arr(vec![
                    Value::Str("angka".to_string()),
                    Value::Str("diff".to_string()),
                    Value::Str("kutipan".to_string()),
                    Value::Str("tes".to_string()),
                ])
                .py_repr()
            ));
        }
        if map.get("isi").is_none() || map.get("sumber").is_none() {
            return Err(format!(
                "entri bukti {} wajib punya 'sumber' dan 'isi'",
                ev_id_str
            ));
        }
        // EGM-B-1 fix4-b2 + normalisasi EGM-B2-2 fix4-b3: cerminan
        // build_packet.py — penanda ringkasan (termasuk varian
        // case/zero-width/fullwidth) di isi/sumber bukti ditolak
        // (field bukti); kutipan diff berpenanda literal tempatnya
        // di sections.
        for field in ["isi", "sumber"] {
            let nilai = map.get(field).map(|v| v.py_str()).unwrap_or_default();
            if memuat_penanda(&nilai) {
                return Err(format!(
                    "bukti {} field '{}' memuat penanda [DARI-RINGKASAN] — klaim ringkasan tidak boleh menjadi bukti; verifikasi lewat claim.py atau pindah kutipannya ke sections/context",
                    ev_id_str, field
                ));
            }
        }
    }
    Ok(())
}

fn rubric_sha256(path: Option<&str>) -> Result<(String, String), String> {
    // M-1 (v1.4 fix26a, akar sama): Python memakai Path(path) di sini
    // juga, jadi "rubrik.yaml/" ternormalisasi di Python tetapi is_file()
    // mentah Rust menolaknya — normalisasi yang sama seperti read_text_strict.
    let p: PathBuf = match path {
        Some(p) if !p.is_empty() => PathBuf::from(normalize_path_like_pathlib(p)),
        _ => default_rubric(),
    };
    if !p.is_file() {
        return Err(format!("berkas rubrik tidak ditemukan: {}", p.display()));
    }
    let bytes = std::fs::read(&p).map_err(|e| format!("tidak bisa membaca {}: {}", p.display(), e))?;
    let name = p
        .file_name()
        .map(|n| n.to_string_lossy().into_owned())
        .unwrap_or_default();
    Ok((name, sha256_hex(&bytes)))
}

fn shuffle_sources(sources: &[String], seed: &Value) -> Result<Vec<String>, String> {
    let mut out = sources.to_vec();
    let seed_i = seed_as_int(seed)?;
    let mut rng = Mt19937::from_int_seed(seed_i);
    rng.shuffle(&mut out);
    Ok(out)
}

/// `random.Random(seed)`: seed int dipakai langsung; float integral
/// (hash(float)==int itu) juga; seed string/bytes memakai
/// int.from_bytes(a + sha512(a)) — TIDAK didukung port ini (galat).
fn seed_as_int(seed: &Value) -> Result<i64, String> {
    match seed {
        Value::Int(i) => Ok(*i),
        // M-1 (v1.4 fix25a): BigInt tidak muat i64 — tolak seperti
        // Python (fix24). Efek samping: menutup N-2 EGM fix24 (seed
        // -2**63-1 dulu diterima Rust via pembulatan f64 ke i64::MIN);
        // token mentahnya kini tersedia sebelum seed_as_int melihatnya.
        Value::BigInt(_) => Err(format!("conflict_seed bukan int: {}", seed.py_repr())),
        Value::Float(f) => {
            if f.is_finite() && f.fract() == 0.0 && *f >= i64::MIN as f64 && *f < 9.223372036854776e18 {
                Ok(*f as i64)
            } else {
                Err(format!("conflict_seed bukan int: {}", seed.py_repr()))
            }
        }
        Value::Bool(b) => Ok(if *b { 1 } else { 0 }),
        _ => Err(format!(
            "conflict_seed string/bytes tidak didukung port Rust: {}",
            seed.py_repr()
        )),
    }
}

fn str_list(v: &Value) -> Result<Vec<String>, String> {
    match v {
        Value::Arr(a) => Ok(a.iter().map(|x| x.py_str()).collect()),
        Value::Str(s) => Ok(s.chars().map(|c| c.to_string()).collect()),
        _ => Err(format!("nilai bukan daftar/string: {}", v.py_repr())),
    }
}

fn req_str_list<'a>(v: Option<&'a Value>) -> Result<Vec<String>, String> {
    match v {
        None => Ok(Vec::new()),
        Some(v) => str_list(v),
    }
}

fn render_evidence(evidence: &[Value]) -> Vec<String> {
    let mut lines = vec!["## BUKTI (ID berjangkar — temuan judge WAJIB merujuk ID ini)".to_string()];
    for ev in evidence {
        let isi = truncate_evidence(&ev.get("isi").map(|v| v.py_str()).unwrap_or_default(), &ev.get("id").map(|v| v.py_str()).unwrap_or_default());
        lines.push(format!(
            "- {} [{}] sumber: {} — {}",
            ev.get("id").map(|v| v.py_str()).unwrap_or_default(),
            ev.get("jenis").map(|v| v.py_str()).unwrap_or_default(),
            ev.get("sumber").map(|v| v.py_str()).unwrap_or_default(),
            isi
        ));
    }
    lines
}

fn render_change_test_map(entries: &[Value]) -> Result<Vec<String>, String> {
    let mut lines = vec![
        "## PETA PERUBAHAN → TES (slot kosong ditulis eksplisit, bukan disembunyikan)".to_string(),
    ];
    for e in entries {
        let change = e.get("change").map(|v| v.py_str()).unwrap_or_else(|| "?".to_string());
        let tests_v = e.get("tests");
        let tests: Vec<String> = match tests_v {
            None => Vec::new(),
            Some(v) => {
                // `e.get("tests") or []`: nilai falsy -> []; bila string,
                // join mengiterasi KARAKTER (persis Python).
                let truthy = match v {
                    Value::Null => false,
                    Value::Bool(b) => *b,
                    Value::Int(i) => *i != 0,
                    Value::BigInt(s) => s != "0",
                    Value::Float(f) => *f != 0.0,
                    Value::Str(s) => !s.is_empty(),
                    Value::Arr(a) => !a.is_empty(),
                    Value::Obj(p) => !p.is_empty(),
                };
                if !truthy {
                    Vec::new()
                } else {
                    str_list(v)?
                }
            }
        };
        let note = match e.get("note") {
            Some(Value::Str(s)) if !s.is_empty() => format!(" — {}", s),
            Some(v) => {
                let truthy = match v {
                    Value::Null => false,
                    Value::Bool(b) => *b,
                    Value::Int(i) => *i != 0,
                    Value::BigInt(s) => s != "0",
                    Value::Float(f) => *f != 0.0,
                    Value::Str(s) => !s.is_empty(),
                    Value::Arr(a) => !a.is_empty(),
                    Value::Obj(p) => !p.is_empty(),
                };
                if truthy {
                    format!(" — {}", v.py_str())
                } else {
                    String::new()
                }
            }
            None => String::new(),
        };
        // EGM-B2-1 fix4-b3: cerminan build_packet.py — penanda
        // ringkasan (termasuk varian case/zero-width/fullwidth,
        // EGM-B2-2) di change/tests/note ditolak; seksi ini peta
        // terstruktur cakupan tes, kelas yang sama dengan
        // battery/evidence. note di sini sudah berbentuk render
        // (" — ..." atau kosong), jadi yang diperiksa persis yang
        // dirender.
        for (field, nilai) in [("change", &change), ("note", &note)] {
            if memuat_penanda(nilai) {
                return Err(format!(
                    "change_test_map field '{}' memuat penanda [DARI-RINGKASAN] — klaim ringkasan tidak boleh masuk seksi PETA PERUBAHAN → TES; verifikasi lewat claim.py atau pindah ke context/sections",
                    field
                ));
            }
        }
        for tes in &tests {
            if memuat_penanda(tes) {
                return Err(
                    "change_test_map field 'tests' memuat penanda [DARI-RINGKASAN] — klaim ringkasan tidak boleh masuk seksi PETA PERUBAHAN → TES; verifikasi lewat claim.py atau pindah ke context/sections"
                        .to_string(),
                );
            }
        }
        if !tests.is_empty() {
            lines.push(format!("- {} → tes: {}{}", change, tests.join(", "), note));
        } else {
            lines.push(format!("- {} → TIDAK ADA TES{}", change, note));
        }
    }
    Ok(lines)
}

/// `build(spec)` Python — kembalikan teks paket.
pub fn build(spec: &Value) -> Result<String, String> {
    let title = spec
        .get("title")
        .ok_or("spec tidak punya 'title'")?;
    let title = match title {
        Value::Str(s) => s.clone(),
        _ => return Err("title bukan string".to_string()),
    };
    let mut out: Vec<String> = vec![title, "=".repeat(80), String::new()];
    let rubric_path = spec.get("rubric").and_then(|v| v.as_str());
    let (rname, rhash) = rubric_sha256(rubric_path)
        .map_err(|e| format!("rubrik tidak bisa dihitung: {}", e))?;
    out.push(format!("Rubrik: {} sha256 {}", rname, rhash));
    out.push(String::new());
    let context = req_str_list(spec.get("context"))?;
    for line in &context {
        out.push(line.clone());
    }
    if !context.is_empty() {
        out.push(String::new());
    }
    // Residual 5 fix5 (BREAKING), cerminan build_packet.py: battery
    // hanya daftar string; string tunggal/tipe lain ditolak (dulu
    // string dipecah per karakter).
    let mut battery: Vec<String> = match spec.get("battery") {
        None => Vec::new(),
        Some(Value::Arr(a)) => {
            // EGM fix5 kanvas C: elemen non-string ditolak, cerminan
            // build_packet.py (dulu py_str diam-diam: [123] -> "123").
            let mut v = Vec::with_capacity(a.len());
            for x in a {
                match x {
                    Value::Str(s) => v.push(s.clone()),
                    _ => {
                        return Err(format!(
                            "battery harus daftar string, elemen bukan string: {}",
                            x.py_repr()
                        ))
                    }
                }
            }
            v
        }
        Some(v) => {
            return Err(format!(
                "battery harus daftar string, bukan string tunggal/tipe lain: {}",
                v.py_repr()
            ))
        }
    };
    if let Some(bf) = spec.get("battery_file") {
        let bf_str = bf.py_str();
        if !bf_str.is_empty() {
            let text = read_text_strict(&bf_str)?;
            battery = py_splitlines(&text)
                .into_iter()
                .filter(|ln| !py_strip(ln).is_empty())
                .map(|ln| py_rstrip(&ln).to_string())
                .collect();
        }
    }
    // EGM-B-1 fix4-b2 + normalisasi EGM-B2-2 fix4-b3: cerminan
    // build_packet.py — penanda ringkasan (termasuk varian
    // case/zero-width/fullwidth) di battery akhir (spec maupun
    // battery_file) ditolak.
    if battery.iter().any(|ln| memuat_penanda(ln)) {
        return Err(
            "battery memuat penanda [DARI-RINGKASAN] — klaim ringkasan tidak boleh masuk seksi ANGKA BATERAI (hasil run langsung); verifikasi lewat claim.py atau pindah ke context/sections"
                .to_string(),
        );
    }
    if !battery.is_empty() {
        out.push("## ANGKA BATERAI (hasil run langsung, bukan klaim)".to_string());
        out.extend(battery);
        out.push(String::new());
    }
    let evidence: Vec<Value> = match spec.get("evidence") {
        None => Vec::new(),
        Some(Value::Arr(a)) => a.clone(),
        Some(_) => return Err("evidence bukan daftar".to_string()),
    };
    if !evidence.is_empty() {
        validate_evidence(&evidence)?;
        out.extend(render_evidence(&evidence));
        out.push(String::new());
    }
    if let Some(ctm) = spec.get("change_test_map") {
        let truthy = match ctm {
            Value::Null => false,
            Value::Bool(b) => *b,
            Value::Int(i) => *i != 0,
            Value::BigInt(s) => s != "0",
            Value::Float(f) => *f != 0.0,
            Value::Str(s) => !s.is_empty(),
            Value::Arr(a) => !a.is_empty(),
            Value::Obj(p) => !p.is_empty(),
        };
        if truthy {
            let entries = match ctm {
                Value::Arr(a) => a.clone(),
                _ => return Err("change_test_map bukan daftar".to_string()),
            };
            out.extend(render_change_test_map(&entries)?);
            out.push(String::new());
        }
    }
    let sections: Vec<Value> = match spec.get("sections") {
        None => Vec::new(),
        Some(Value::Arr(a)) => a.clone(),
        Some(_) => return Err("sections bukan daftar".to_string()),
    };
    for sec in &sections {
        let heading = sec.get("heading").and_then(|v| v.as_str());
        if let Some(h) = heading {
            if !h.is_empty() {
                out.push(h.to_string());
            }
        } else if let Some(h) = sec.get("heading") {
            // heading non-string yang truthy: Python append apa adanya,
            // lalu join gagal (crash) — cerminkan sebagai galat.
            let truthy = match h {
                Value::Null => false,
                Value::Bool(b) => *b,
                Value::Int(i) => *i != 0,
                Value::BigInt(s) => s != "0",
                Value::Float(f) => *f != 0.0,
                Value::Str(s) => !s.is_empty(),
                Value::Arr(a) => !a.is_empty(),
                Value::Obj(p) => !p.is_empty(),
            };
            if truthy {
                return Err("heading bukan string".to_string());
            }
        }
        let file = sec
            .get("file")
            .ok_or("section tidak punya 'file'")?;
        let file = match file {
            Value::Str(s) => s.clone(),
            _ => return Err("section file bukan string".to_string()),
        };
        let start = sec.get("start").and_then(|v| v.as_str());
        let end = sec.get("end").and_then(|v| v.as_str());
        out.push(slice_file(&file, start, end)?);
        out.push(String::new());
    }
    let seed = spec.get("conflict_seed").cloned().unwrap_or(Value::Int(0));
    let conflicts: Vec<Value> = match spec.get("conflicts") {
        None => Vec::new(),
        Some(Value::Arr(a)) => a.clone(),
        Some(_) => return Err("conflicts bukan daftar".to_string()),
    };
    if !conflicts.is_empty() {
        out.push("## KONFLIK TERBUKA — HARUS DIPUTUS JUDGE (jangan dibiarkan menggantung)".to_string());
        out.push(format!(
            "(urutan sumber diacak, seed konflik: {} — untuk konflik berstakes tinggi, jalankan 2x dengan seed berbeda; putusan yang berubah ditandai TIDAK_STABIL)",
            seed.py_str()
        ));
        for c in &conflicts {
            // N-1 (v1.4 fix25c, keputusan parent atas catatan EGM sapuan
            // penuh fix24): entri konflik bukan-dict DITOLAK seperti
            // Python (ValueError "entri konflik bukan pemetaan" sejak
            // fix22) — sebelumnya dirender lenien "- ?: " (exit 0, sha
            // ca9ca05ea9ff untuk [123]/["x"]/[None]). Fail-closed;
            // konsisten dengan entri sections yang sudah sepakat menolak
            // di kedua sisi sejak fix22b. Pesan memakai py_repr() agar
            // identik dengan repr() Python ([123] / ['x'] / None).
            // (Entri change_test_map bukan-dict TETAP dirender lenien di
            // kedua bahasa — preseden fix23a, bukan lingkup N-1.)
            if !matches!(c, Value::Obj(_)) {
                return Err(format!("entri konflik bukan pemetaan: {}", c.py_repr()));
            }
            let id = c.get("id").map(|v| v.py_str()).unwrap_or_else(|| "?".to_string());
            let title_c = c.get("title").map(|v| v.py_str()).unwrap_or_default();
            out.push(format!("- {}: {}", id, title_c));
            let sources: Vec<String> = match c.get("sources") {
                None => Vec::new(),
                Some(v) => str_list(v)?,
            };
            for s in shuffle_sources(&sources, &seed)? {
                out.push(format!("    sumber: {}", s));
            }
            if let Some(note) = c.get("note") {
                let truthy = match note {
                    Value::Null => false,
                    Value::Bool(b) => *b,
                    Value::Int(i) => *i != 0,
                    Value::BigInt(s) => s != "0",
                    Value::Float(f) => *f != 0.0,
                    Value::Str(s) => !s.is_empty(),
                    Value::Arr(a) => !a.is_empty(),
                    Value::Obj(p) => !p.is_empty(),
                };
                if truthy {
                    out.push(format!("    catatan: {}", note.py_str()));
                }
            }
        }
        out.push(String::new());
    }
    let open_items = req_str_list(spec.get("open_items"))?;
    if !open_items.is_empty() {
        out.push("## KONFLIK TERBUKA — HARUS DIPUTUS JUDGE (jangan dibiarkan menggantung)".to_string());
        out.extend(open_items);
        out.push(String::new());
    }
    let questions = req_str_list(spec.get("questions"))?;
    if !questions.is_empty() {
        out.extend(questions);
        out.push(String::new());
    }
    // T-58 (v1.4 fix7): H-1 di SEMUA paket, tanpa syarat (cerminan Python).
    out.push(H1_HEADING.to_string());
    out.push(H1_RULE.to_string());
    out.push(String::new());
    Ok(out.join("\n"))
}
