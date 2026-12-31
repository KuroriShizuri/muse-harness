//! Cermin Rust parser kanonis JUDGE-OUT/1 (scripts/judge_out.py).
//! Dibangun dari grammar references/judge-out-v1.ebnf + vektor bersama
//! references/judge-out-vectors.json. Di dalam blok ASCII persis tanpa
//! normalisasi; veto kata VALID di luar blok memakai skeleton agresif
//! yang sama persis: tabel per-codepoint digenerate dari unicodedata
//! Python (Unicode dipin, lihat skeleton_table.rs +
//! gen_skeleton_table.py) — NFKD penuh, combining/Cf/Co/Cn/Cs/Mn/Me
//! dibuang, Mc ccc=0 -> spasi, homoglyph judge_out.py -> ASCII,
//! alfanumerik+upper Python, Hangul jamo identitas dan suku kata
//! Hangul terdekomposisi ke jamo; dua varian kontrol Cc.

use crate::json::Value;
use crate::skeleton_table::{BUANG, PETA, SPASI};

const MAX_BYTES: usize = 262144;
const MAX_TEMUAN: usize = 64;
const MAX_KONFLIK: usize = 16;
const MAX_CATATAN_BARIS: usize = 64;
const MAX_CATATAN_KARAKTER: usize = 8000;
const KRITERIA: &[&str] = &[
    "K-CODE-01", "K-TEST-01", "K-TEST-02", "K-TEST-03", "K-DATA-01",
    "K-DATA-02", "K-DOC-01", "K-DOC-02", "K-SEC-01", "K-SEC-02",
    "K-TRACE-01", "K-REPRO-01", "K-LIMIT-01", "K-CONF-01", "K-DIFF-01",
    "K-GOLD-01", "K-AGG-01", "K-SCOPE-01",
];

fn dalam_rentang(rentang: &[(u32, u32)], u: u32) -> bool {
    rentang
        .binary_search_by(|&(awal, akhir)| {
            if u < awal {
                std::cmp::Ordering::Greater
            } else if u > akhir {
                std::cmp::Ordering::Less
            } else {
                std::cmp::Ordering::Equal
            }
        })
        .is_ok()
}

/// Skeleton veto identik judge_out._skeleton Python (Unicode dipin di
/// skeleton_table.rs). Per codepoint: Cc -> spasi/hilang menurut
/// varian; suku kata Hangul -> jamo algoritmik (jamo Lo identitas,
/// bukan combining); PETA -> keluaran eksplisit hasil NFKD penuh +
/// homoglyph + upper Python; BUANG -> hilang (combining dan
/// Cf/Co/Cn/Cs/Mn/Me); SPASI -> pemisah (termasuk Mc ccc=0 yang
/// bukan alfanumerik); selain itu karakter itu sendiri.
fn skeleton(teks: &str, pisah_kontrol: bool) -> Vec<String> {
    let mut keluar = String::new();
    for c in teks.chars() {
        let u = c as u32;
        if u < 0x20 || (0x7F..=0x9F).contains(&u) {
            if pisah_kontrol {
                keluar.push(' ');
            }
        } else if (0xAC00..=0xD7A3).contains(&u) {
            let s = u - 0xAC00;
            keluar.push(char::from_u32(0x1100 + s / 588).unwrap());
            keluar.push(char::from_u32(0x1161 + (s % 588) / 28).unwrap());
            if s % 28 != 0 {
                keluar.push(char::from_u32(0x11A7 + s % 28).unwrap());
            }
        } else if let Ok(i) = PETA.binary_search_by_key(&u, |&(cp, _)| cp) {
            keluar.push_str(PETA[i].1);
        } else if dalam_rentang(BUANG, u) {
            // dibuang
        } else if dalam_rentang(SPASI, u) {
            keluar.push(' ');
        } else {
            keluar.push(c);
        }
    }
    keluar
        .split(' ')
        .filter(|t| !t.is_empty())
        .map(|t| t.to_string())
        .collect()
}

fn veto_valid(luar: &str) -> bool {
    for pisah in [true, false] {
        let token = skeleton(luar, pisah);
        if token.iter().any(|t| t == "VALID") {
            return true;
        }
        for i in 0..token.len() {
            let mut gabung = String::new();
            for t in token.iter().skip(i).take(5) {
                gabung.push_str(t);
                if gabung == "VALID" {
                    return true;
                }
                if gabung.len() >= 5 || !"VALID".starts_with(&gabung) {
                    break;
                }
            }
        }
    }
    false
}

fn py_space(c: char) -> bool {
    matches!(c, '\t' | '\n' | '\u{b}' | '\u{c}' | '\r' | ' '
        | '\u{1c}'..='\u{1f}' | '\u{85}' | '\u{a0}' | '\u{1680}'
        | '\u{2000}'..='\u{200a}' | '\u{2028}' | '\u{2029}'
        | '\u{202f}' | '\u{205f}' | '\u{3000}')
}

fn strip_py(s: &str) -> &str {
    s.trim_matches(py_space)
}

fn teks_buruk(s: &str) -> bool {
    // Sub-blok sudah ASCII persis sebelum validasi idlist; yang dapat
    // muncul di sini hanya kontrol ASCII/DEL seperti Python.
    s.chars().any(|c| (c as u32) < 32 || (0x7F..=0x9F).contains(&(c as u32)))
}

fn ringkasan_sah(s: &str) -> bool {
    let n = s.chars().count();
    n > 0 && n <= 300 && !teks_buruk(s) && !s.contains("  ")
        && strip_py(s) == s
}

fn hex_kecil(s: &str, n: usize) -> bool {
    s.len() == n && s.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

struct HasilIdlist {
    verdict: &'static str,
    violations: Vec<String>,
    temuan: Vec<Value>,
    konflik: Vec<String>,
    rejected: bool,
}

fn tolak_idlist(pesan: &str) -> HasilIdlist {
    HasilIdlist {
        verdict: "UNCLEAR",
        violations: vec![pesan.to_string()],
        temuan: vec![],
        konflik: vec![],
        rejected: true,
    }
}

fn angka_sah(s: &str) -> Option<i64> {
    if s.is_empty() || s.len() > 7 || !s.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    if s.len() > 1 && s.starts_with('0') {
        return None;
    }
    s.parse().ok()
}

fn kriteria_regex(s: &str) -> bool {
    // K-[A-Z]+(-[A-Z]+)?-[0-9]{2}
    let Some(rest) = s.strip_prefix("K-") else { return false };
    let Some((kiri, dua)) = rest.rsplit_once('-') else { return false };
    if dua.len() != 2 || !dua.bytes().all(|b| b.is_ascii_digit()) {
        return false;
    }
    let mut bagian = kiri.split('-');
    let a = bagian.next().unwrap_or("");
    if a.is_empty() || !a.bytes().all(|b| b.is_ascii_uppercase()) {
        return false;
    }
    match bagian.next() {
        None => true,
        Some(b) => {
            !b.is_empty()
                && b.bytes().all(|x| x.is_ascii_uppercase())
                && bagian.next().is_none()
        }
    }
}

/// Cermin idlist_guard.validasi atas sub-blok temuan/konflik + SELESAI.
fn validasi_idlist(teks: &str) -> HasilIdlist {
    if strip_py(teks).is_empty() {
        return tolak_idlist("keluaran kosong/bukan teks");
    }
    if teks.len() > MAX_BYTES {
        return tolak_idlist("keluaran melebihi 256KiB");
    }
    if teks.contains('\r') || teks_buruk(&teks.replace('\n', "")) {
        return tolak_idlist("karakter kontrol/bidi/zero-width/NBSP/CR ditolak");
    }
    let isi = teks.trim_matches('\n');
    if isi != strip_py(teks) || isi.contains("\n\n") {
        return tolak_idlist("spasi tepi/baris kosong ditolak");
    }
    let baris: Vec<&str> = isi.split('\n').collect();
    if baris.len() < 3 || baris[baris.len() - 1] != "SELESAI" {
        return tolak_idlist("baris terakhir harus persis SELESAI");
    }
    let badan = &baris[..baris.len() - 1];
    let mut temuan: Vec<Value> = Vec::new();
    let mut kunci: Vec<String> = Vec::new();
    let mut konflik: Vec<String> = Vec::new();
    let mut fase = "temuan";
    for ln in badan {
        if *ln == "TEMUAN NIHIL" {
            if fase != "temuan" || !temuan.is_empty() {
                return tolak_idlist("TEMUAN NIHIL tidak pada tempatnya");
            }
            fase = "konflik";
            continue;
        }
        if *ln == "KONFLIK NIHIL" {
            if !konflik.is_empty() || fase == "selesai"
                || (fase == "temuan" && temuan.is_empty())
            {
                return tolak_idlist("KONFLIK NIHIL tidak pada tempatnya");
            }
            fase = "selesai";
            continue;
        }
        if let Some(t) = parse_temuan(ln) {
            if fase != "temuan" {
                return tolak_idlist("baris TEMUAN sesudah blok konflik");
            }
            let (nomor, krit, sev, berkas, awal, akhir, ringkasan) = t;
            if nomor as usize != temuan.len() + 1 {
                return tolak_idlist("nomor T tidak berurutan dari T1");
            }
            if !KRITERIA.contains(&krit.as_str()) {
                return tolak_idlist("kriteria_id di luar enum 18");
            }
            // Berkas berakhir titik (a., a/b.) sah per EBNF: segmennya
            // bukan "."; segmen "."/".." ditolak cek segmen ini.
            if berkas.starts_with(['/', '\\'])
                || berkas.contains("//")
                || berkas.split('/').any(|s| matches!(s, "" | "." | ".."))
                || berkas.ends_with('/')
            {
                return tolak_idlist("berkas tidak sah");
            }
            if !(1 <= awal && awal <= akhir && akhir <= 10_000_000) {
                return tolak_idlist("lokus baris tidak sah/terbalik");
            }
            if !ringkasan_sah(&ringkasan) {
                return tolak_idlist("ringkasan tidak sah");
            }
            kunci.push(format!("{}|{}|{}|{}|{}|{}", krit, sev, berkas,
                               awal, akhir, ringkasan));
            temuan.push(Value::Obj(vec![
                ("id".into(), Value::Str(format!("T{}", nomor))),
                ("kriteria_id".into(), Value::Str(krit)),
                ("severity".into(), Value::Str(sev)),
                ("berkas".into(), Value::Str(berkas)),
                ("baris_awal".into(), Value::Int(awal)),
                ("baris_akhir".into(), Value::Int(akhir)),
                ("ringkasan".into(), Value::Str(ringkasan)),
            ]));
            if temuan.len() > MAX_TEMUAN {
                return tolak_idlist("temuan melebihi 64");
            }
            continue;
        }
        if let Some(isi_k) = ln.strip_prefix("KONFLIK | ") {
            if !isi_k.is_empty()
                && !isi_k.starts_with(py_space)
                && !isi_k.ends_with(py_space)
            {
                if fase == "selesai" {
                    return tolak_idlist("baris KONFLIK sesudah KONFLIK NIHIL");
                }
                if fase == "temuan" {
                    if temuan.is_empty() {
                        return tolak_idlist("blok temuan hilang sebelum konflik");
                    }
                    fase = "konflik";
                }
                if !ringkasan_sah(isi_k) {
                    return tolak_idlist("isi konflik tidak sah");
                }
                konflik.push(isi_k.to_string());
                if konflik.len() > MAX_KONFLIK {
                    return tolak_idlist("konflik melebihi 16");
                }
                continue;
            }
        }
        return tolak_idlist("baris di luar format kanonik (prosa/fence/JSON ditolak)");
    }
    if fase == "temuan" {
        return tolak_idlist("blok konflik hilang");
    }
    if fase == "konflik" && konflik.is_empty() {
        return tolak_idlist("blok konflik kosong tanpa KONFLIK NIHIL");
    }
    let mut k2 = kunci.clone();
    k2.sort();
    k2.dedup();
    if k2.len() != kunci.len() {
        return tolak_idlist("temuan duplikat persis");
    }
    let mut k3 = konflik.clone();
    k3.sort();
    k3.dedup();
    if k3.len() != konflik.len() {
        return tolak_idlist("konflik duplikat persis");
    }
    let ada_pemblokir = temuan.iter().any(|t| {
        t.get("severity").and_then(|v| v.as_str()) == Some("PEMBLOKIR")
    });
    let verdict = if ada_pemblokir {
        "TIDAK VALID"
    } else if !konflik.is_empty() {
        "TIDAK DAPAT DIPUTUSKAN"
    } else {
        "VALID"
    };
    HasilIdlist {
        verdict,
        violations: vec![],
        temuan,
        konflik,
        rejected: false,
    }
}

fn parse_temuan(ln: &str) -> Option<(i64, String, String, String, i64, i64, String)> {
    let (kiri, ringkasan) = ln.split_once(" | ")?;
    if ringkasan.is_empty()
        || ringkasan.starts_with(py_space)
        || ringkasan.ends_with(py_space)
    {
        return None;
    }
    let f: Vec<&str> = kiri.split(' ').collect();
    if f.len() != 7 || f[0] != "TEMUAN" {
        return None;
    }
    let nomor_s = f[1].strip_prefix('T')?;
    if nomor_s.is_empty() || nomor_s.len() > 2
        || !nomor_s.bytes().all(|b| b.is_ascii_digit())
        || nomor_s.starts_with('0')
    {
        return None;
    }
    if !kriteria_regex(f[2]) {
        return None;
    }
    if !matches!(f[3], "PEMBLOKIR" | "DOKUMEN" | "MINOR") {
        return None;
    }
    let berkas = f[4];
    // Cermin _BERKAS idlist_guard.py: awalan alnum, atau dotfile/
    // dotdir "."+alnum (.github/...); "."/".."/"./"/"../" mustahil
    // karena titik wajib diikuti alnum. Segmen interior ""/"."/".."
    // ditolak cek segmen di validasi_idlist.
    let b0 = berkas.as_bytes();
    let awalan_sah = !b0.is_empty() && (b0[0].is_ascii_alphanumeric()
        || (b0[0] == b'.' && b0.len() > 1
            && b0[1].is_ascii_alphanumeric()));
    if berkas.is_empty() || berkas.len() > 200 || !awalan_sah
        || !berkas.bytes().all(|b| b.is_ascii_alphanumeric()
            || matches!(b, b'.' | b'_' | b'/' | b'-'))
    {
        return None;
    }
    Some((
        nomor_s.parse().ok()?,
        f[2].to_string(),
        f[3].to_string(),
        berkas.to_string(),
        angka_sah(f[5])?,
        angka_sah(f[6])?,
        ringkasan.to_string(),
    ))
}

fn hasil(verdict: &str, rejected: bool, violations: Vec<String>,
         temuan: Vec<Value>, konflik: Vec<String>, status: &str) -> Value {
    Value::Obj(vec![
        ("verdict".into(), Value::Str(verdict.into())),
        ("rejected".into(), Value::Bool(rejected)),
        ("violations".into(),
         Value::Arr(violations.into_iter().map(Value::Str).collect())),
        ("temuan".into(), Value::Arr(temuan)),
        ("konflik".into(),
         Value::Arr(konflik.into_iter().map(Value::Str).collect())),
        ("status".into(), Value::Str(status.into())),
    ])
}

fn tolak(pesan: &str) -> Value {
    hasil("UNCLEAR", true, vec![pesan.into()], vec![], vec![],
          "PARSE_FAIL")
}

/// Cermin judge_out.parse_kanonis.
pub fn parse_kanonis(teks: &str, paket_sha12: &str, nonce: &str) -> Value {
    if strip_py(teks).is_empty() {
        return tolak("keluaran kosong/bukan teks");
    }
    if teks.len() > MAX_BYTES {
        return tolak("keluaran melebihi 256KiB");
    }
    if !hex_kecil(paket_sha12, 12) {
        return tolak("paket_sha12 gate tidak sah");
    }
    if !hex_kecil(nonce, 16) {
        return tolak("nonce gate tidak sah");
    }
    if teks.contains('\r') {
        return tolak("CR ditolak (ASCII persis, tanpa normalisasi)");
    }
    let badan = teks.trim_matches('\n');
    if badan != strip_py(teks) || badan.contains("\n\n") {
        return tolak("spasi tepi/baris kosong ditolak");
    }
    let mut baris: Vec<&str> = badan.split('\n').collect();
    let mut luar = String::new();
    if baris[0] == "CATATAN:" {
        let Some(akhir) = baris.iter().skip(1)
            .position(|x| *x == "AKHIR CATATAN").map(|i| i + 1)
        else {
            return tolak("blok CATATAN tanpa AKHIR CATATAN");
        };
        let catatan = &baris[1..akhir];
        // Cap = codepoint isi gabungan persis (newline antarbaris
        // ikut, tanpa +1 ekor): tepat 8000 diterima (P5).
        if catatan.len() > MAX_CATATAN_BARIS
            || catatan.join("\n").chars().count() > MAX_CATATAN_KARAKTER
        {
            return tolak("blok CATATAN melebihi cap");
        }
        luar = catatan.join("\n");
        baris = baris[akhir + 1..].to_vec();
        if baris.is_empty() {
            return tolak("blok kanonis hilang sesudah CATATAN");
        }
    }
    if baris.iter().any(|x| matches!(*x, "CATATAN:" | "AKHIR CATATAN")) {
        return tolak("blok CATATAN kedua/salah tempat ditolak");
    }
    if baris.iter().filter(|x| x.starts_with("JUDGE-OUT/")).count() != 1 {
        return tolak("header JUDGE-OUT wajib tepat sekali");
    }
    let header = format!("JUDGE-OUT/1 PAKET {} RUN {}", paket_sha12, nonce);
    // Header bentuk grammar tetapi nilai lain = blok run lain; bentuk
    // rusak = tidak persis grammar (pesan sama seperti Python).
    let h = baris[0];
    let bentuk = h.strip_prefix("JUDGE-OUT/1 PAKET ")
        .and_then(|r| r.split_once(" RUN "))
        .map(|(a, b)| hex_kecil(a, 12) && hex_kecil(b, 16))
        .unwrap_or(false);
    if !bentuk {
        return tolak("header JUDGE-OUT/1 tidak persis grammar");
    }
    if h != header {
        return tolak("header PAKET/RUN tidak cocok gate (blok run lain)");
    }
    if baris.len() < 5 || baris[baris.len() - 1] != "SELESAI" {
        return tolak("blok wajib berakhir PUTUSAN lalu SELESAI, tanpa teks sesudahnya");
    }
    let putusan = baris[baris.len() - 2];
    if !matches!(putusan,
                 "PUTUSAN: VALID" | "PUTUSAN: TIDAK VALID"
                 | "PUTUSAN: UNCLEAR")
    {
        return tolak("baris PUTUSAN tidak persis grammar");
    }
    if baris[..baris.len() - 2].iter().any(|x| x.starts_with("PUTUSAN")) {
        return tolak("baris PUTUSAN ganda/salah tempat ditolak");
    }
    if baris.iter().any(|x| !x.is_ascii()) {
        return tolak("blok kanonis wajib ASCII persis");
    }
    let mut sub: Vec<&str> = baris[1..baris.len() - 2].to_vec();
    sub.push("SELESAI");
    let hasil_id = validasi_idlist(&sub.join("\n"));
    if hasil_id.rejected {
        return tolak(&format!("grammar temuan/konflik: {}",
                              hasil_id.violations.join("; ")));
    }
    if veto_valid(&luar) {
        return hasil("UNCLEAR", true,
                     vec!["veto: kata VALID di luar blok kanonis".into()],
                     hasil_id.temuan, hasil_id.konflik, "INCONSISTENT");
    }
    let turunan = match hasil_id.verdict {
        "VALID" => "PUTUSAN: VALID",
        "TIDAK VALID" => "PUTUSAN: TIDAK VALID",
        _ => "PUTUSAN: UNCLEAR",
    };
    if putusan != turunan {
        return hasil("UNCLEAR", true,
                     vec!["PUTUSAN tidak cocok verdict turunan temuan/konflik".into()],
                     hasil_id.temuan, hasil_id.konflik, "INCONSISTENT");
    }
    let verdict = match hasil_id.verdict {
        "VALID" => "VALID",
        "TIDAK VALID" => "TIDAK VALID",
        _ => "UNCLEAR",
    };
    hasil(verdict, false, vec![], hasil_id.temuan, hasil_id.konflik, "OK")
}

pub fn tolak_utf8() -> Value {
    tolak("keluaran bukan UTF-8 sah")
}
