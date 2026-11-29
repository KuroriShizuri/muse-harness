//! Pencocok pola kecil untuk pola-pola TETAP yang dipakai skrip Python
//! (pola injection preflight, `\bVALID\b`, `kutipan:`). Bukan mesin
//! regex umum: pola ditulis sebagai urutan langkah (kata / spasi / celah)
//! dan dicocokkan per posisi dengan semantik `\b` + case-insensitive
//! ala `re.IGNORECASE`.

use crate::pystr::{py_is_space, py_is_word_char};

/// Satu langkah pola.
#[derive(Clone, Debug)]
pub enum Step {
    /// Salah satu kata alternatif, case-insensitive, dengan \b di kedua sisi.
    Word(&'static [&'static str]),
    /// 1+ whitespace (`\s+`).
    Ws,
    /// 0..=max karakter, tidak boleh '.' atau '\n' (`[^.\n]{0,max}`).
    Gap(usize),
}

fn word_matches_at(chars: &[char], pos: usize, word: &str) -> Option<usize> {
    let w: Vec<char> = word.chars().collect();
    if pos > 0 && py_is_word_char(chars[pos - 1]) {
        return None;
    }
    if pos + w.len() > chars.len() {
        return None;
    }
    for (k, wc) in w.iter().enumerate() {
        let hc = chars[pos + k];
        if hc.to_lowercase().collect::<Vec<char>>() != wc.to_lowercase().collect::<Vec<char>>() {
            return None;
        }
    }
    let end = pos + w.len();
    if end < chars.len() && py_is_word_char(chars[end]) {
        return None;
    }
    Some(end)
}

fn match_steps(chars: &[char], pos: usize, steps: &[Step]) -> Option<usize> {
    if steps.is_empty() {
        return Some(pos);
    }
    match &steps[0] {
        Step::Word(alts) => {
            for alt in *alts {
                if let Some(end) = word_matches_at(chars, pos, alt) {
                    if let Some(r) = match_steps(chars, end, &steps[1..]) {
                        return Some(r);
                    }
                }
            }
            None
        }
        Step::Ws => {
            let mut end = pos;
            while end < chars.len() && py_is_space(chars[end]) {
                end += 1;
            }
            if end == pos {
                return None;
            }
            // Coba dari konsumsi terpanjang ke terpendek.
            let mut n = end;
            while n > pos {
                if let Some(r) = match_steps(chars, n, &steps[1..]) {
                    return Some(r);
                }
                n -= 1;
            }
            None
        }
        Step::Gap(max) => {
            let mut off = 0usize;
            while off <= *max {
                if pos + off > chars.len() {
                    break;
                }
                if off > 0 {
                    let c = chars[pos + off - 1];
                    if c == '.' || c == '\n' {
                        break;
                    }
                }
                if let Some(r) = match_steps(chars, pos + off, &steps[1..]) {
                    return Some(r);
                }
                off += 1;
            }
            None
        }
    }
}

/// Cari pola di mana pun dalam teks (seperti `re.search`).
pub fn search_pattern(text: &str, steps: &[Step]) -> bool {
    let chars: Vec<char> = text.chars().collect();
    for start in 0..=chars.len() {
        if match_steps(&chars, start, steps).is_some() {
            return true;
        }
    }
    false
}

/// Cari substring case-insensitive (per karakter, `str.lower()`).
pub fn find_sub_ci(hay: &str, needle: &str) -> Option<usize> {
    let h: Vec<char> = hay.chars().collect();
    let n: Vec<char> = needle.chars().collect();
    if n.is_empty() || n.len() > h.len() {
        return None;
    }
    for i in 0..=h.len() - n.len() {
        let mut ok = true;
        for k in 0..n.len() {
            if h[i + k].to_lowercase().collect::<Vec<char>>()
                != n[k].to_lowercase().collect::<Vec<char>>()
            {
                ok = false;
                break;
            }
        }
        if ok {
            return Some(i);
        }
    }
    None
}
