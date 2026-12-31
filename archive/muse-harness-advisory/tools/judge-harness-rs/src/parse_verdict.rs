//! Port `parse_verdict.py` v1.2: urai teks verdict jadi JSON terstruktur
//! (verdict DITURUNKAN dari jumlah pemblokir, bukan dari kata judge),
//! + pencatatan run ke runs/runs.jsonl.
//!
//! Perilaku yang dipertahankan persis: aturan UNCLEAR (judge TIDAK VALID
//! tanpa pemblokir), urutan peringatan, jangkar hash rubrik ke baris
//! "rubrik" (F-J12-4), temuan ter-indentasi (F-J12-5), dedup bukti
//! menjaga urutan kemunculan pertama.
//!
//! F-2 (v1.4 fix12a): verdict/severity dicocokkan berbatas kata +
//! negasi "bukan X" tidak dihitung (cerminan `_frasa_tanpa_negasi`
//! Python); F-8: semua hash rubrik yang disebut dipertimbangkan;
//! F-9: label catatan biasa bukan konflik.

use crate::json::Value;
use crate::pystr::{py_is_space, py_is_word_char, py_lower, py_repr_str, py_strip, py_upper};
use crate::regexlite::find_sub_ci;
use crate::sha256::sha256_hex;
use crate::yaml;
use std::path::PathBuf;

/// Tanda pembungkus yang dilewati saat memindai mundur sebelum kata
/// "bukan" (M-1, v1.4 fix29 — cerminan `_TANDA_BACA_BUKAN` Python):
/// spasi/tab + kutip dan kurung. Titik dua/koma/titik koma/dash TIDAK
/// dilewati: negator tidak boleh menyeberangi pemisah kalimat
/// ("bukan — TIDAK VALID" kini TIDAK ternegasi, repro Opus #12).
/// Titik/./!/? juga TIDAK dilewati: batas kalimat (sejak F-2R).
/// Pengecualian (fix29b): hyphen-minus "-" yang MENGIKAT kompon
/// (karakter kata tepat sebelumnya) dilewati di `kata_sebelumnya` —
/// "bukan-VALID" tetap ternegasi; em-dash/en-dash tetap memblokir.
/// (Kecuali situs verdict VALID, fix31 — di sana set lama fix23 dipakai untuk cek "bukan".)
fn lewati_tanda_baca_bukan(c: char) -> bool {
    matches!(
        c,
        ' ' | '\t'
            | '"'
            | '\''
            | '('
            | ')'
            | '['
            | ']'
            | '{'
            | '}'
            | '\u{201c}'
            | '\u{201d}'
            | '\u{2018}'
            | '\u{2019}'
    )
}

/// Yang dilewati sebelum kata_kecuali ("tidak"/"TIDAK", M-1 fix29):
/// spasi/tab SAJA — negator harus kata yang tepat sebelum target
/// tanpa pemisah apa pun ("tidak — pemblokir" TIDAK dinegasikan).
fn lewati_tanda_baca_kecuali(c: char) -> bool {
    matches!(c, ' ' | '\t')
}

/// Set lewati LAMA fix23 untuk cek kata_kecuali DAN cek "bukan" di SITUS VERDICT
/// (M-1, v1.4 fix30 + fix31 — cerminan `_TANDA_BACA_LEWAT_VERDICT` Python,
/// salinan persis `lewati_tanda_baca` push clone e9ba550): spasi/tab
/// + kutip, kurung, titik dua, titik koma, koma, em-dash, en-dash,
/// hyphen-minus. Di situs verdict, "TIDAK" adalah kata pertama frasa
/// verdict itu sendiri — "TIDAK — VALID" / "TIDAK: VALID" / "TIDAK
/// (VALID)" tetap mengecualikan VALID (→ UNCLEAR, fail-closed).
fn lewati_tanda_baca_verdict(c: char) -> bool {
    matches!(
        c,
        ' ' | '\t'
            | '"'
            | '\''
            | '('
            | ')'
            | '['
            | ']'
            | '{'
            | '}'
            | ':'
            | ';'
            | ','
            | '\u{201c}'
            | '\u{201d}'
            | '\u{2018}'
            | '\u{2019}'
            | '\u{2014}'
            | '\u{2013}'
            | '-'
    )
}

/// Hyphen-minus "-" yang mengikat kompon (fix29b): karakter tepat
/// sebelumnya (chars[i - 2]) adalah karakter kata. "-" di antara dua
/// karakter kata adalah pengikat kompon ("bukan-VALID" = satu kata
/// majemuk), bukan pemisah kalimat. Em-dash U+2014 / en-dash U+2013
/// BUKAN hyphen-minus dan tidak pernah dilewati — M-1 tidak hidup
/// kembali (repro vc69 memakai em-dash).
fn hyphen_pengikat(chars: &[char], i: usize) -> bool {
    i >= 2 && chars[i - 1] == '-' && py_is_word_char(chars[i - 2])
}

/// Kata terakhir sebelum posisi `pos` (karakter di `lewati` di ujung
/// dibuang); None bila tidak ada kata. Cerminan `_kata_sebelumnya`
/// Python (F-2, v1.4 fix12a; F-2R, v1.4 fix22a; M-1, v1.4 fix29) —
/// pindai mundur tanpa menyalin prefiks. Aturan pengikat kompon
/// (fix29b) berlaku untuk semua set lewati (tiga); isi ketiga set TIDAK diubah.
fn kata_sebelumnya(chars: &[char], pos: usize, lewati: fn(char) -> bool) -> Option<String> {
    let mut i = pos;
    while i > 0 && (lewati(chars[i - 1]) || hyphen_pengikat(chars, i)) {
        i -= 1;
    }
    let mut j = i;
    while j > 0 && py_is_word_char(chars[j - 1]) {
        j -= 1;
    }
    if j < i {
        Some(chars[j..i].iter().collect())
    } else {
        None
    }
}

/// F-2 (v1.4 fix12a): `kata` cocok dengan batas kata di kedua ujung,
/// dan kata tepat sebelumnya bukan "bukan" dan bukan salah satu
/// `kecuali` (mis. "tidak" untuk VALID — "VALID" di dalam "TIDAK
/// VALID" bukan verdict VALID tersendiri). Cerminan
/// `_frasa_tanpa_negasi` Python (satu kata). Dua aturan lewati
/// (M-1, v1.4 fix29): "bukan" dicek sesudah tanda pembungkus,
/// `kecuali` dicek sesudah spasi/tab saja — KECUALI di situs verdict,
/// yang memakai `lewati_tanda_baca_verdict` (set lama fix23, M-1
/// fix30 + fix31) untuk KEDUA cek. Arah aman bergantung target:
/// target TIDAK VALID/pemblokir → set sempit, target VALID → set
/// lebar (set lama fix23). Perbandingan negator memakai huruf kecil
/// agar sama untuk teks upper (verdict) maupun lower (severity).
fn cocok_kata(chars: &[char], kata: &str, kecuali: &[&str], lewati_kecuali: fn(char) -> bool, lewati_bukan: fn(char) -> bool) -> bool {
    let w: Vec<char> = kata.chars().collect();
    let n = chars.len();
    let mut i = 0usize;
    while i + w.len() <= n {
        if chars[i..i + w.len()] == w[..]
            && (i == 0 || !py_is_word_char(chars[i - 1]))
            && (i + w.len() >= n || !py_is_word_char(chars[i + w.len()]))
        {
            let sebelum = kata_sebelumnya(chars, i, lewati_bukan)
                .unwrap_or_default()
                .to_lowercase();
            if sebelum == "bukan" {
                // Ternegasi oleh "bukan" — cari kecocokan berikutnya.
            } else {
                let sebelum_k = kata_sebelumnya(chars, i, lewati_kecuali)
                    .unwrap_or_default()
                    .to_lowercase();
                if !kecuali.iter().any(|k| *k == sebelum_k) {
                    return true;
                }
            }
        }
        i += 1;
    }
    false
}

/// F-2 (v1.4 fix12a): `TIDAK[ \t]+VALID` berbatas kata, tidak ternegasi
/// ("bukan" tepat sebelumnya). Cerminan pola `\bTIDAK[ \t]+VALID\b`
/// Python — spasi/tab minimal satu (bukan \s, tidak lintas baris).
fn cocok_tidak_valid(chars: &[char]) -> bool {
    let tidak: Vec<char> = "TIDAK".chars().collect();
    let valid: Vec<char> = "VALID".chars().collect();
    let n = chars.len();
    let mut i = 0usize;
    while i + tidak.len() <= n {
        if chars[i..i + tidak.len()] == tidak[..]
            && (i == 0 || !py_is_word_char(chars[i - 1]))
        {
            let mut j = i + tidak.len();
            let mut sp = 0usize;
            while j < n && (chars[j] == ' ' || chars[j] == '\t') {
                j += 1;
                sp += 1;
            }
            if sp > 0
                && j + valid.len() <= n
                && chars[j..j + valid.len()] == valid[..]
                && (j + valid.len() >= n || !py_is_word_char(chars[j + valid.len()]))
            {
                let sebelum = kata_sebelumnya(chars, i, lewati_tanda_baca_bukan)
                    .unwrap_or_default()
                    .to_lowercase();
                if sebelum != "bukan" {
                    return true;
                }
            }
        }
        i += 1;
    }
    false
}

fn severity(title: &str) -> &'static str {
    let low = py_lower(title);
    let low_chars: Vec<char> = low.chars().collect();
    // F-2 (v1.4 fix12a): batas kata + negasi (cerminan _severity Python).
    // T-79 (v1.4 fix16, dikoreksi fix29): "tidak" juga negator untuk
    // pemblokir/memblokir SAJA — "tidak" di sini tidak menyentuh frasa
    // verdict "TIDAK VALID": severity hanya membaca judul temuan, dan
    // "tidak" berlaku hanya bila ia kata tepat sebelum pemblokir/
    // memblokir (spasi/tab saja — lebih ketat dari "bukan").
    if cocok_kata(&low_chars, "pemblokir", &["tidak"], lewati_tanda_baca_kecuali, lewati_tanda_baca_bukan)
        || cocok_kata(&low_chars, "memblokir", &["tidak"], lewati_tanda_baca_kecuali, lewati_tanda_baca_bukan)
    {
        "pemblokir"
    } else if cocok_kata(&low_chars, "dokumen", &[], lewati_tanda_baca_kecuali, lewati_tanda_baca_bukan) {
        "dokumen"
    } else if cocok_kata(&low_chars, "minor", &[], lewati_tanda_baca_kecuali, lewati_tanda_baca_bukan) {
        "minor"
    } else {
        "tidak-diketahui"
    }
}

/// `T\d+` + pemisah — F-J12-5: spasi awal baris diizinkan.
fn parse_finding_line(line: &str) -> Option<(String, String)> {
    let chars: Vec<char> = line.chars().collect();
    let mut i = 0usize;
    while i < chars.len() && py_is_space(chars[i]) {
        i += 1;
    }
    let t_start = i;
    if i >= chars.len() || chars[i] != 'T' {
        return None;
    }
    i += 1;
    let d_start = i;
    while i < chars.len() && chars[i].is_ascii_digit() {
        i += 1;
    }
    if i == d_start {
        return None;
    }
    let id: String = chars[t_start..i].iter().collect();
    while i < chars.len() && py_is_space(chars[i]) {
        i += 1;
    }
    if i >= chars.len() || !matches!(chars[i], '\u{2014}' | '\u{2013}' | '-' | '.' | ':') {
        return None;
    }
    i += 1;
    let rest_chars = &chars[i..];
    if rest_chars.is_empty() {
        return None;
    }
    let rest: String = rest_chars.iter().collect();
    let rest = py_strip(&rest).to_string();
    Some((id, rest))
}

/// `findall` untuk `\b(K-[A-Z]+-\d+)\b` / `\b(EV-\d+)\b` (non-overlapping,
/// kiri ke kanan; \d ASCII — divergensi mikroskopis vs Python \d Unicode,
/// dicatat di manifest).
fn find_tokens(rest: &str, prefix: &str) -> Vec<String> {
    let chars: Vec<char> = rest.chars().collect();
    let p: Vec<char> = prefix.chars().collect();
    let mut out: Vec<String> = Vec::new();
    let mut i = 0usize;
    while i < chars.len() {
        let mut matched: Option<usize> = None;
        if i + p.len() <= chars.len()
            && chars[i..i + p.len()] == p[..]
            && (i == 0 || !py_is_word_char(chars[i - 1]))
        {
            let mut j = i + p.len();
            if prefix == "K-" {
                let a_start = j;
                while j < chars.len() && chars[j].is_ascii_uppercase() {
                    j += 1;
                }
                if j > a_start && j < chars.len() && chars[j] == '-' {
                    j += 1;
                    let d_start = j;
                    while j < chars.len() && chars[j].is_ascii_digit() {
                        j += 1;
                    }
                    if j > d_start {
                        matched = Some(j);
                    }
                }
            } else {
                // EV-
                let d_start = j;
                while j < chars.len() && chars[j].is_ascii_digit() {
                    j += 1;
                }
                if j > d_start {
                    matched = Some(j);
                }
            }
            if let Some(end) = matched {
                if end < chars.len() && py_is_word_char(chars[end]) {
                    matched = None;
                }
            }
        }
        if let Some(end) = matched {
            out.push(chars[i..end].iter().collect());
            i = end;
        } else {
            i += 1;
        }
    }
    out
}

/// `kutipan:\s*"([^"]+)"` (IGNORECASE) pada `rest`.
fn find_kutipan(rest: &str) -> Option<String> {
    let chars: Vec<char> = rest.chars().collect();
    let needle: Vec<char> = "kutipan".chars().collect();
    let mut i = 0usize;
    while i + needle.len() <= chars.len() {
        let mut ok = true;
        for k in 0..needle.len() {
            if chars[i + k].to_lowercase().collect::<Vec<char>>()
                != needle[k].to_lowercase().collect::<Vec<char>>()
            {
                ok = false;
                break;
            }
        }
        if ok {
            let mut j = i + needle.len();
            if j < chars.len() && chars[j] == ':' {
                j += 1;
                while j < chars.len() && py_is_space(chars[j]) {
                    j += 1;
                }
                if j < chars.len() && chars[j] == '"' {
                    let start = j + 1;
                    let mut k = start;
                    while k < chars.len() && chars[k] != '"' {
                        k += 1;
                    }
                    if k < chars.len() && k > start {
                        return Some(chars[start..k].iter().collect());
                    }
                }
            }
        }
        i += 1;
    }
    None
}

/// `rubrik[^\n]{0,80}?sha256\s*[:=]?\s*([0-9a-f]{64})` (IGNORECASE).
/// Mengembalikan SEMUA hash yang cocok (F-8, v1.4 fix12a — dulu hanya
/// yang pertama; F-J12-4: jangkar "rubrik" dipertahankan).
fn find_rubrik_hashes(text: &str) -> Vec<String> {
    let chars: Vec<char> = text.chars().collect();
    let mut out: Vec<String> = Vec::new();
    let mut pos = 0usize;
    while pos + 6 <= chars.len() {
        if find_sub_ci(&chars[pos..].iter().collect::<String>(), "rubrik") == Some(0) {
            // "rubrik" cocok di pos (case-insensitive).
            let after = pos + 6;
            let mut found_end: Option<usize> = None;
            for gap in 0..=80usize {
                if after + gap > chars.len() {
                    break;
                }
                let gap_chars = &chars[after..after + gap];
                if gap_chars.contains(&'\n') {
                    break;
                }
                let s_pos = after + gap;
                if s_pos + 6 <= chars.len()
                    && chars[s_pos..s_pos + 6]
                        .iter()
                        .collect::<String>()
                        .eq_ignore_ascii_case("sha256")
                {
                    let mut j = s_pos + 6;
                    while j < chars.len() && py_is_space(chars[j]) {
                        j += 1;
                    }
                    if j < chars.len() && (chars[j] == ':' || chars[j] == '=') {
                        j += 1;
                    }
                    while j < chars.len() && py_is_space(chars[j]) {
                        j += 1;
                    }
                    if j + 64 <= chars.len()
                        && chars[j..j + 64].iter().all(|c| c.is_ascii_hexdigit())
                    {
                        out.push(chars[j..j + 64].iter().collect());
                        found_end = Some(j + 64);
                        break;
                    }
                }
            }
            if let Some(end) = found_end {
                // Lanjut sesudah hash yang ditemukan (hindari duplikat
                // dari "rubrik" kedua yang menunjuk hash yang sama).
                pos = end;
                continue;
            }
        }
        pos += 1;
    }
    out
}

fn contains_decision_word(rest: &str) -> bool {
    let chars: Vec<char> = rest.chars().collect();
    for word in ["tetap", "dipertahankan", "ditutup"] {
        let w: Vec<char> = word.chars().collect();
        let mut i = 0usize;
        while i + w.len() <= chars.len() {
            if chars[i..i + w.len()] == w[..]
                && (i == 0 || !py_is_word_char(chars[i - 1]))
                && (i + w.len() >= chars.len() || !py_is_word_char(chars[i + w.len()]))
            {
                return true;
            }
            i += 1;
        }
    }
    false
}

/// Baris konflik: `^\s*(.+?):\s*(.*\b(tetap|dipertahankan|ditutup)\b.*)$`.
/// F-9 (v1.4 fix12a): label catatan biasa ("Catatan:", "Keterangan:", ...)
/// BUKAN konflik — kata pertama label ada di stoplist -> None.
fn parse_conflict_line(line: &str) -> Option<String> {
    let chars: Vec<char> = line.chars().collect();
    let mut i = 0usize;
    while i < chars.len() && py_is_space(chars[i]) {
        i += 1;
    }
    // (.+?) malas: coba tiap ':' dari yang terpendek.
    for colon in (i + 1)..chars.len() {
        if chars[colon] != ':' {
            continue;
        }
        // Label = kata pertama sebelum ':' (lowercase); bila label
        // catatan biasa, baris ini bukan konflik (cerminan LABEL_CATATAN
        // Python — F-9). M-2 (v1.4 fix13): belah dengan py_is_space
        // (Unicode), cerminan str.split() Python — belah spasi/tab ASCII
        // saja salah mencatat "Catatan\u{a0}Tambahan:" sebagai konflik.
        let label: String = chars[i..colon].iter().collect();
        let kata_pertama = label
            .split(py_is_space)
            .next()
            .unwrap_or("")
            .to_lowercase();
        if matches!(
            kata_pertama.as_str(),
            "catatan" | "note" | "notes" | "keterangan" | "peringatan" | "informasi" | "tambahan"
        ) {
            return None;
        }
        let mut j = colon + 1;
        while j < chars.len() && py_is_space(chars[j]) {
            j += 1;
        }
        let rest: String = chars[j..].iter().collect();
        if contains_decision_word(&rest) {
            return Some(py_strip(line).chars().take(200).collect());
        }
    }
    None
}

/// Keputusan konflik F-J13B-5 (port v1.3) — cerminan regex Python
/// (T-11, v1.4; T-44, v1.4 fix2; T-55, v1.4 fix4; T-59, v1.4 fix7):
/// frasa — atau singkatannya "tdd", HANYA di cabang berlabel (a1) —
/// hanya dihitung sebagai keputusan bila (a1) [nomor +] label kata
/// diikuti pemisah ':' / '—' / '–' / '-' — teks lanjutan sesudah frasa
/// diizinkan; (a2) nomor + pemisah — teks lanjutan diizinkan; (a3)
/// nomor N. / N) / (N) + frasa diikuti pemisah + teks, atau frasa di
/// AKHIR baris (titik opsional); ATAU (b) frasa itu SENDIRI membentuk
/// seluruh baris (titik akhir opsional). Di (a2), (a3), dan (b) hanya
/// frasa lengkap yang diterima: baris daftar berkode seperti
/// "3. TDD - tidak dipakai …" atau "2) TDD: …" dan baris "TDD" saja
/// BUKAN keputusan. Label TANPA pemisah ("Putusan. ...") dan prosa
/// bernomor ("1. Tidak dapat diputuskan bahwa ...") BUKAN keputusan —
/// pemisah WAJIB ada antara frasa dan teks lanjutan.
/// F-V14-2 (EGM v1.4): larian digit penomoran dibatasi MAKS 2 digit
/// (cerminan `\d{1,2}` Python) — tahun 4 digit bukan penomoran.
/// T-44: normalisasi bullet/tebal seperti gema (T-19) — penomoran
/// TIDAK dibuang. Pencocokan per baris (Rust selalu per baris),
/// cerminan regex Python yang memakai [ \t] (bukan \s) sehingga tidak
/// pernah lintas baris ("Konflik:\nTidak dapat diputuskan bahwa ..."
/// = None di kedua bahasa).
fn line_is_conflict_decision(line: &str) -> bool {
    // Normalisasi (cerminan _normalisasi_baris_keputusan Python):
    // buang satu penanda bullet/kutip di awal + hapus backtick dan **.
    let lower = line.to_lowercase();
    let mut chars: Vec<char> = lower.trim().chars().collect();
    if chars.len() >= 2
        && matches!(chars[0], '-' | '*' | '+' | '>' | '•')
        && (chars[1] == ' ' || chars[1] == '\t')
    {
        let mut k = 1;
        while k < chars.len() && (chars[k] == ' ' || chars[k] == '\t') {
            k += 1;
        }
        chars = chars[k..].to_vec();
    }
    let s: String = chars
        .into_iter()
        .collect::<String>()
        .replace('`', "")
        .replace("**", "");
    let chars: Vec<char> = s.trim().chars().collect();
    let n = chars.len();
    let phrase: Vec<char> = "tidak dapat diputuskan".chars().collect();
    let phrase_short: Vec<char> = "tdd".chars().collect();
    let labels = ["putusan", "jawaban", "keputusan", "kesimpulan", "verdict", "konflik"];
    // Spasi/tab (cerminan [ \t] Python — BUKAN \s, tidak menelan newline).
    let sp = |c: char| c == ' ' || c == '\t';
    // Pemisah keputusan (cerminan [:—–-] Python, T-55): ':' / '—' / '–' / '-'.
    let is_sep = |c: char| matches!(c, ':' | '\u{2014}' | '\u{2013}' | '-');
    // Digit 1-2 di posisi pos; kembalikan panjang digit.
    let digits_at = |pos: usize| -> Option<usize> {
        let mut k = pos;
        while k < n && chars[k].is_ascii_digit() && k - pos < 2 {
            k += 1;
        }
        if k > pos {
            Some(k - pos)
        } else {
            None
        }
    };
    // Bentuk nomor N. / N) / (N); kembalikan posisi sesudah nomor.
    let nomor_at = |pos: usize| -> Option<usize> {
        if pos < n && chars[pos] == '(' {
            if let Some(d) = digits_at(pos + 1) {
                let e = pos + 1 + d;
                if e < n && chars[e] == ')' {
                    return Some(e + 1);
                }
            }
            return None;
        }
        if let Some(d) = digits_at(pos) {
            let e = pos + d;
            if e < n && (chars[e] == '.' || chars[e] == ')') {
                return Some(e + 1);
            }
        }
        None
    };
    // Frasa (panjang atau singkat "tdd", T-55) di posisi pos +
    // word-boundary sesudahnya (cerminan \b); kembalikan panjang frasa.
    // T-59 (v1.4 fix7): "tdd" HANYA di (a1) — cabang lain memakai
    // phrase_full_len_at (frasa lengkap saja).
    let phrase_len_at = |pos: usize| -> Option<usize> {
        for p in [&phrase, &phrase_short] {
            if pos + p.len() <= n && chars[pos..pos + p.len()] == p[..] {
                let end = pos + p.len();
                if end >= n || !py_is_word_char(chars[end]) {
                    return Some(p.len());
                }
            }
        }
        None
    };
    // Frasa LENGKAP saja di posisi pos + word-boundary (T-59):
    // untuk (a2), (a3), dan (b).
    let phrase_full_len_at = |pos: usize| -> Option<usize> {
        if pos + phrase.len() <= n && chars[pos..pos + phrase.len()] == phrase[..] {
            let end = pos + phrase.len();
            if end >= n || !py_is_word_char(chars[end]) {
                return Some(phrase.len());
            }
        }
        None
    };
    // Akhir baris sesudah frasa sepanjang len: [spasi]* ["."]? [spasi]* EOL.
    let eol_after_phrase = |pos: usize, len: usize| -> bool {
        let mut k = pos + len;
        while k < n && sp(chars[k]) {
            k += 1;
        }
        if k < n && chars[k] == '.' {
            k += 1;
        }
        while k < n && sp(chars[k]) {
            k += 1;
        }
        k == n
    };
    // Pemisah + teks sesudah frasa sepanjang len: [spasi]* pemisah
    // [spasi]* teks (minimal 1 karakter) — cerminan `[ \t]*[:—–-][ \t]*.+`
    // Python (T-55). Tanpa pemisah, teks lanjutan BUKAN keputusan.
    let sep_text_after_phrase = |pos: usize, len: usize| -> bool {
        let mut k = pos + len;
        while k < n && sp(chars[k]) {
            k += 1;
        }
        if k < n && is_sep(chars[k]) {
            k += 1;
            while k < n && sp(chars[k]) {
                k += 1;
            }
            return k < n;
        }
        false
    };
    let mut i = 0usize;
    while i < n && sp(chars[i]) {
        i += 1;
    }
    // (a1) [nomor + spasi] label kata [spasi "(N)"] spasi* pemisah spasi* frasa.
    let mut j = i;
    if let Some(e) = nomor_at(j) {
        let mut k = e;
        while k < n && sp(chars[k]) {
            k += 1;
        }
        if k > e {
            j = k;
        }
    }
    for w in labels {
        let wc: Vec<char> = w.chars().collect();
        if j + wc.len() <= n && chars[j..j + wc.len()] == wc[..] {
            let mut k = j + wc.len();
            while k < n && sp(chars[k]) {
                k += 1;
            }
            if k < n && chars[k] == '(' {
                if let Some(d) = digits_at(k + 1) {
                    let e = k + 1 + d;
                    if e < n && chars[e] == ')' {
                        k = e + 1;
                        while k < n && sp(chars[k]) {
                            k += 1;
                        }
                    }
                }
            }
            if k < n && is_sep(chars[k]) {
                k += 1;
                while k < n && sp(chars[k]) {
                    k += 1;
                }
                if phrase_len_at(k).is_some() {
                    return true;
                }
            }
            break;
        }
    }
    // (a2) nomor + pemisah + frasa LENGKAP (teks lanjutan diizinkan, T-59).
    if let Some(d) = digits_at(i) {
        let mut e = i + d;
        while e < n && sp(chars[e]) {
            e += 1;
        }
        if e < n && is_sep(chars[e]) {
            let mut k = e + 1;
            while k < n && sp(chars[k]) {
                k += 1;
            }
            if phrase_full_len_at(k).is_some() {
                return true;
            }
        }
    }
    // (a3) nomor + spasi + frasa LENGKAP + (pemisah + teks | akhir baris, T-59).
    if let Some(e) = nomor_at(i) {
        let mut k = e;
        while k < n && sp(chars[k]) {
            k += 1;
        }
        if k > e {
            if let Some(len) = phrase_full_len_at(k) {
                if eol_after_phrase(k, len) || sep_text_after_phrase(k, len) {
                    return true;
                }
            }
        }
    }
    // (b) frasa LENGKAP sendiri sebagai seluruh baris (T-59).
    phrase_full_len_at(i).is_some_and(|len| eol_after_phrase(i, len))
}

fn conflict_decision(text: &str) -> Option<&'static str> {
    for line in text.split('\n') {
        if line_is_conflict_decision(line) {
            return Some("TIDAK DAPAT DIPUTUSKAN");
        }
    }
    None
}

/// `Est\.?\s*Credits\s*Used:\s*([0-9]+(?:[.,][0-9]+)?)` (case-sensitive),
/// lalu `([0-9]+(?:[.,][0-9]+)?)\s*kredit` (IGNORECASE).
fn parse_cost(text: &str) -> Option<f64> {
    let chars: Vec<char> = text.chars().collect();
    // Pola 1.
    let mut i = 0usize;
    while i + 3 <= chars.len() {
        if chars[i] == 'E' && chars[i + 1] == 's' && chars[i + 2] == 't' {
            let mut j = i + 3;
            if j < chars.len() && chars[j] == '.' {
                j += 1;
            }
            while j < chars.len() && py_is_space(chars[j]) {
                j += 1;
            }
            if j + 7 <= chars.len() && chars[j..j + 7].iter().collect::<String>() == "Credits" {
                j += 7;
                while j < chars.len() && py_is_space(chars[j]) {
                    j += 1;
                }
                if j + 5 <= chars.len() && chars[j..j + 5].iter().collect::<String>() == "Used:" {
                    j += 5;
                    while j < chars.len() && py_is_space(chars[j]) {
                        j += 1;
                    }
                    if let Some((num, _)) = parse_number_at(&chars, j) {
                        return num_str_to_float(&num);
                    }
                }
            }
        }
        i += 1;
    }
    // Pola 2.
    let mut i = 0usize;
    while i < chars.len() {
        if chars[i].is_ascii_digit() {
            if let Some((num, end)) = parse_number_at(&chars, i) {
                let mut j = end;
                while j < chars.len() && py_is_space(chars[j]) {
                    j += 1;
                }
                if j + 6 <= chars.len()
                    && chars[j..j + 6].iter().collect::<String>().eq_ignore_ascii_case("kredit")
                {
                    return num_str_to_float(&num);
                }
            }
        }
        i += 1;
    }
    None
}

fn parse_number_at(chars: &[char], start: usize) -> Option<(String, usize)> {
    let mut j = start;
    while j < chars.len() && chars[j].is_ascii_digit() {
        j += 1;
    }
    if j == start {
        return None;
    }
    if j + 1 < chars.len() && (chars[j] == ',' || chars[j] == '.') && chars[j + 1].is_ascii_digit() {
        j += 1;
        while j < chars.len() && chars[j].is_ascii_digit() {
            j += 1;
        }
    }
    Some((chars[start..j].iter().collect(), j))
}

fn num_str_to_float(num: &str) -> Option<f64> {
    num.replace(',', ".").parse::<f64>().ok()
}

fn dedup_keep_order(items: Vec<String>) -> Vec<String> {
    let mut out: Vec<String> = Vec::new();
    for it in items {
        if !out.contains(&it) {
            out.push(it);
        }
    }
    out
}

/// `parse_verdict(text, packet_text, rubric_hash, criteria_ids)` Python.
pub fn parse_verdict(
    text: &str,
    packet_text: Option<&str>,
    rubric_hash: Option<&str>,
    criteria_ids: Option<&Vec<String>>,
) -> Value {
    let upper = py_upper(text);
    let upper_chars: Vec<char> = upper.chars().collect();
    // F-2 (v1.4 fix12a): batas kata + negasi (cerminan Python).
    // M-1 (v1.4 fix30 + fix31, EGM merge-level fix29 + Opus #13 N-1):
    // situs verdict memakai set lewati LAMA fix23 untuk KEDUA cek
    // ("bukan" dan kata_kecuali) — "TIDAK"/"bukan" yang dipisah dari
    // "VALID" oleh pemisah apa pun tetap mengecualikan/menegasi VALID
    // (→ UNCLEAR, fail-closed, seperti e9ba550).
    let judge_verdict: Option<&'static str> = if cocok_tidak_valid(&upper_chars) {
        Some("TIDAK VALID")
    } else if cocok_kata(&upper_chars, "VALID", &["tidak"], lewati_tanda_baca_verdict, lewati_tanda_baca_verdict) {
        Some("VALID")
    } else {
        None
    };

    let mut findings: Vec<Value> = Vec::new();
    for line in text.split('\n') {
        if let Some((fid, rest)) = parse_finding_line(line) {
            let krit = find_tokens(&rest, "K-");
            let bukti = find_tokens(&rest, "EV-");
            let kut = find_kutipan(&rest);
            let title: String = rest.chars().take(200).collect();
            findings.push(Value::Obj(vec![
                ("id".to_string(), Value::Str(fid)),
                ("severity".to_string(), Value::Str(severity(&rest).to_string())),
                ("title".to_string(), Value::Str(title)),
                (
                    "kriteria_id".to_string(),
                    match krit.first() {
                        Some(k) => Value::Str(k.clone()),
                        None => Value::Null,
                    },
                ),
                (
                    "bukti_ids".to_string(),
                    Value::Arr(dedup_keep_order(bukti).into_iter().map(Value::Str).collect()),
                ),
                (
                    "kutipan".to_string(),
                    match kut {
                        Some(k) => Value::Str(k),
                        None => Value::Null,
                    },
                ),
            ]));
        }
    }
    // Hapus duplikat id (pakai kemunculan pertama).
    let mut seen: Vec<String> = Vec::new();
    let mut uniq: Vec<Value> = Vec::new();
    for f in findings {
        let id = f.get("id").and_then(|v| v.as_str()).unwrap_or("").to_string();
        if !seen.contains(&id) {
            seen.push(id);
            uniq.push(f);
        }
    }
    findings = uniq;

    let has_blocker = findings
        .iter()
        .any(|f| matches!(f.get("severity"), Some(Value::Str(s)) if s == "pemblokir"));
    let verdict: &'static str = if has_blocker {
        "TIDAK VALID"
    } else if judge_verdict == Some("TIDAK VALID") {
        "UNCLEAR"
    } else if judge_verdict == Some("VALID") {
        "VALID"
    } else if findings.is_empty() {
        "UNCLEAR"
    } else {
        "VALID"
    };

    let mut warnings: Vec<String> = Vec::new();
    if verdict == "UNCLEAR" {
        if judge_verdict == Some("TIDAK VALID") {
            warnings.push("judge menulis TIDAK VALID tanpa satu pun temuan pemblokir — kontradiksi, periksa manual".to_string());
        } else {
            warnings.push("tidak ada kata VALID/TIDAK VALID yang jelas — periksa manual".to_string());
        }
    }
    if let Some(jv) = judge_verdict {
        if jv != verdict && verdict != "UNCLEAR" {
            warnings.push(format!(
                "verdict judge ({}) diabaikan; verdict diturunkan dari temuan: {}",
                jv, verdict
            ));
        }
    }
    let expected: Vec<String> = (1..=findings.len()).map(|i| format!("T{}", i)).collect();
    let actual: Vec<String> = findings
        .iter()
        .map(|f| f.get("id").and_then(|v| v.as_str()).unwrap_or("").to_string())
        .collect();
    if actual != expected {
        warnings.push("penomoran temuan tidak berurutan T1..Tn (ada lompat/duplikat) — periksa manual".to_string());
    }
    if let Some(ids) = criteria_ids {
        for f in &findings {
            if let Some(Value::Str(k)) = f.get("kriteria_id") {
                if !ids.contains(k) {
                    warnings.push(format!(
                        "{} merujuk kriteria tidak dikenal: {}",
                        f.get("id").and_then(|v| v.as_str()).unwrap_or(""),
                        k
                    ));
                }
            }
        }
    }
    if let Some(pkt) = packet_text {
        let known_ev: Vec<String> = find_tokens(pkt, "EV-");
        for f in &findings {
            let bukti_ids: Vec<String> = match f.get("bukti_ids") {
                Some(Value::Arr(a)) => a.iter().filter_map(|v| v.as_str().map(|s| s.to_string())).collect(),
                _ => Vec::new(),
            };
            let fid = f.get("id").and_then(|v| v.as_str()).unwrap_or("");
            if bukti_ids.is_empty() {
                warnings.push(format!(
                    "{} tanpa bukti_ids — peringatan keras, wajib ditinjau manusia",
                    fid
                ));
            } else {
                let bad: Vec<String> = bukti_ids
                    .iter()
                    .filter(|b| !known_ev.contains(b))
                    .cloned()
                    .collect();
                if !bad.is_empty() {
                    warnings.push(format!(
                        "{} merujuk bukti tidak dikenal: {}",
                        fid,
                        bad.join(", ")
                    ));
                }
            }
            if let Some(Value::Str(kut)) = f.get("kutipan") {
                if !pkt.contains(kut.as_str()) {
                    warnings.push(format!("{} kutipan tidak ditemukan verbatim di paket", fid));
                }
            }
        }
    }
    let mut rubric_hash_match: Option<bool> = None;
    let mut rejected = false;
    if let Some(rh) = rubric_hash {
        // F-8 (v1.4 fix12a): pertimbangkan SEMUA hash yang disebut
        // (cerminan Python) — ditolak hanya bila tidak ada yang cocok.
        let semua = find_rubrik_hashes(text);
        if !semua.is_empty() {
            let ok = semua.iter().any(|h| h.to_lowercase() == rh.to_lowercase());
            rubric_hash_match = Some(ok);
            if !ok {
                rejected = true;
                warnings.push("hash rubrik tidak cocok — verdict DITOLAK, ulangi dengan rubrik benar".to_string());
            } else {
                // T-78 (v1.4 fix16): hash campuran — hash yang cocok ada
                // di samping hash yang tidak cocok. Verdict tidak berubah;
                // hanya peringatan (cerminan Python, string sama persis).
                if let Some(tak) = semua.iter().find(|h| h.to_lowercase() != rh.to_lowercase()) {
                    warnings.push(format!(
                        "hash rubrik lain ikut disebut dan tidak cocok: {}",
                        &tak[..12]
                    ));
                }
            }
        }
    }

    let mut conflicts: Vec<Value> = Vec::new();
    for line in text.split('\n') {
        if let Some(t) = parse_conflict_line(line) {
            conflicts.push(Value::Obj(vec![("text".to_string(), Value::Str(t))]));
        }
    }
    let cost = parse_cost(text);
    let decision = conflict_decision(text);

    Value::Obj(vec![
        ("verdict".to_string(), Value::Str(verdict.to_string())),
        (
            "judge_verdict".to_string(),
            match judge_verdict {
                Some(j) => Value::Str(j.to_string()),
                None => Value::Null,
            },
        ),
        ("findings".to_string(), Value::Arr(findings)),
        ("conflicts".to_string(), Value::Arr(conflicts)),
        (
            "conflict_decision".to_string(),
            match decision {
                Some(d) => Value::Str(d.to_string()),
                None => Value::Null,
            },
        ),
        (
            "cost".to_string(),
            match cost {
                Some(c) => Value::Float(c),
                None => Value::Null,
            },
        ),
        (
            "warnings".to_string(),
            Value::Arr(warnings.into_iter().map(Value::Str).collect()),
        ),
        (
            "rubric_hash_match".to_string(),
            match rubric_hash_match {
                Some(b) => Value::Bool(b),
                None => Value::Null,
            },
        ),
        ("rejected".to_string(), Value::Bool(rejected)),
    ])
}

/// `load_rubric(path)` Python: (sha256 berkas, {id kriteria}).
pub fn load_rubric(path: &str) -> Result<(String, Vec<String>), String> {
    let bytes = std::fs::read(path).map_err(|e| format!("tidak bisa membaca {}: {}", path, e))?;
    let hash = sha256_hex(&bytes);
    let text = String::from_utf8(bytes).map_err(|_| format!("{} bukan UTF-8 valid", path))?;
    let data = yaml::load(&text)?;
    let criteria = data
        .get("criteria")
        .ok_or("rubrik tidak punya 'criteria'")?;
    let arr = criteria
        .as_arr()
        .ok_or("'criteria' bukan daftar")?;
    let mut ids: Vec<String> = Vec::new();
    for c in arr {
        let id = c
            .get("id")
            .and_then(|v| v.as_str())
            .ok_or("entri criteria tanpa 'id'")?;
        ids.push(id.to_string());
    }
    Ok((hash, ids))
}

/// Path log runs.jsonl (di samping skill root).
pub fn log_path(skill_root: &std::path::Path) -> PathBuf {
    skill_root.join("runs").join("runs.jsonl")
}

pub fn _unused(_s: &str) {
    let _ = py_repr_str(_s);
}
