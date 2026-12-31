//! Zona waktu lokal + stempel ISO ala
//! `datetime.now(timezone.utc).astimezone().isoformat()`.
//!
//! Offset dibaca dari /etc/localtime (parser TZif v2 minimal): transisi
//! terakhir <= sekarang menentukan gmtoff. Bila berkas tidak ada /
//! tidak terurai, jatuh ke +00:00. (VM ini: Etc/UTC.)

use std::time::{SystemTime, UNIX_EPOCH};

fn read_u32_be(b: &[u8], off: usize) -> u32 {
    u32::from_be_bytes([b[off], b[off + 1], b[off + 2], b[off + 3]])
}

fn read_i32_be(b: &[u8], off: usize) -> i32 {
    i32::from_be_bytes([b[off], b[off + 1], b[off + 2], b[off + 3]])
}

fn read_i64_be(b: &[u8], off: usize) -> i64 {
    i64::from_be_bytes([
        b[off], b[off + 1], b[off + 2], b[off + 3], b[off + 4], b[off + 5], b[off + 6], b[off + 7],
    ])
}

/// Offset lokal (detik dari UTC) untuk `now_unix`.
pub fn local_offset_seconds(now_unix: i64) -> i32 {
    let data = match std::fs::read("/etc/localtime") {
        Ok(d) => d,
        Err(_) => return 0,
    };
    if data.len() < 44 || &data[0..4] != b"TZif" {
        return 0;
    }
    let version = data[4];
    let isutcnt = read_u32_be(&data, 20) as usize;
    let isstdcnt = read_u32_be(&data, 24) as usize;
    let leapcnt = read_u32_be(&data, 28) as usize;
    let timecnt = read_u32_be(&data, 32) as usize;
    let typecnt = read_u32_be(&data, 36) as usize;
    let charcnt = read_u32_be(&data, 40) as usize;
    // Blok v1: transisi i32, indeks u8, ttinfo 6 byte, abbr, leap, std, ut.
    let v1_len = 44
        + timecnt * 5
        + typecnt * 6
        + charcnt
        + leapcnt * 12
        + isstdcnt
        + isutcnt;
    let (trans, types, ttinfo_off): (Vec<i64>, Vec<u8>, usize) = if version >= b'2' {
        // Blok v2 dimulai setelah blok v1 + header kedua (44 byte).
        let base = v1_len + 44;
        if data.len() < base + 24 {
            return 0;
        }
        let timecnt2 = read_u32_be(&data, base + 12) as usize;
        let _typecnt2 = read_u32_be(&data, base + 16) as usize;
        let charcnt2 = read_u32_be(&data, base + 20) as usize;
        let leapcnt2 = read_u32_be(&data, base + 8) as usize;
        let isstdcnt2 = read_u32_be(&data, base + 4) as usize;
        let isutcnt2 = read_u32_be(&data, base) as usize;
        let _ = (charcnt2, leapcnt2, isstdcnt2, isutcnt2);
        let mut tr: Vec<i64> = Vec::with_capacity(timecnt2);
        let mut off = base + 44;
        for _ in 0..timecnt2 {
            if off + 8 > data.len() {
                return 0;
            }
            tr.push(read_i64_be(&data, off));
            off += 8;
        }
        let mut ty: Vec<u8> = Vec::with_capacity(timecnt2);
        for _ in 0..timecnt2 {
            if off >= data.len() {
                return 0;
            }
            ty.push(data[off]);
            off += 1;
        }
        (tr, ty, off)
    } else {
        let mut tr: Vec<i64> = Vec::with_capacity(timecnt);
        let mut off = 44;
        for _ in 0..timecnt {
            if off + 4 > data.len() {
                return 0;
            }
            tr.push(read_i32_be(&data, off) as i64);
            off += 4;
        }
        let mut ty: Vec<u8> = Vec::with_capacity(timecnt);
        for _ in 0..timecnt {
            if off >= data.len() {
                return 0;
            }
            ty.push(data[off]);
            off += 1;
        }
        (tr, ty, off)
    };
    let typecnt_eff = if version >= b'2' {
        // typecnt v2 dibaca di atas sebagai typecnt2 — hitung ulang dari
        // posisi: ttinfo dimulai di ttinfo_off, tiap entri 6 byte.
        // (Jumlahnya = typecnt dari header kedua.)
        let base = v1_len + 44;
        read_u32_be(&data, base + 16) as usize
    } else {
        typecnt
    };
    if ttinfo_off + typecnt_eff * 6 > data.len() {
        return 0;
    }
    let mut offs: Vec<i32> = Vec::with_capacity(typecnt_eff);
    for i in 0..typecnt_eff {
        offs.push(read_i32_be(&data, ttinfo_off + i * 6));
    }
    if offs.is_empty() {
        return 0;
    }
    // Transisi terakhir <= now; bila tidak ada, pakai tipe pertama.
    let mut idx: usize = 0;
    let mut found = false;
    for (k, t) in trans.iter().enumerate() {
        if *t <= now_unix {
            idx = types.get(k).copied().unwrap_or(0) as usize;
            found = true;
        } else {
            break;
        }
    }
    if !found {
        // Bila semua transisi di masa depan: tipe pertama yang bukan LMT
        // biasanya indeks 0; pakai ttinfo[0].
        idx = 0;
    }
    offs.get(idx).copied().unwrap_or(0)
}

/// Konversi hari sejak epoch -> (tahun, bulan, hari) — algoritma
/// civil-from-days Howard Hinnant.
fn civil_from_days(z: i64) -> (i64, u32, u32) {
    let z = z + 719468;
    let era = if z >= 0 { z } else { z - 146096 } / 146097;
    let doe = (z - era * 146097) as u64; // [0, 146096]
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365; // [0, 399]
    let y = yoe as i64 + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100); // [0, 365]
    let mp = (5 * doy + 2) / 153; // [0, 11]
    let d = (doy - (153 * mp + 2) / 5 + 1) as u32; // [1, 31]
    let m = if mp < 10 { mp + 3 } else { mp - 9 } as u32; // [1, 12]
    (if m <= 2 { y + 1 } else { y }, m, d)
}

/// Stempel ISO lokal sekarang, format
/// `datetime.now(timezone.utc).astimezone().isoformat()`.
pub fn now_iso_local() -> String {
    let dur = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default();
    let secs = dur.as_secs() as i64;
    let micros = dur.subsec_micros();
    let off = local_offset_seconds(secs);
    let local = secs + off as i64;
    let days = local.div_euclid(86400);
    let rem = local.rem_euclid(86400);
    let (y, m, d) = civil_from_days(days);
    let hh = rem / 3600;
    let mm = (rem % 3600) / 60;
    let ss = rem % 60;
    let sign = if off < 0 { '-' } else { '+' };
    let aoff = off.abs();
    let off_str = format!("{}{:02}:{:02}", sign, aoff / 3600, (aoff % 3600) / 60);
    if micros == 0 {
        format!(
            "{:04}-{:02}-{:02}T{:02}:{:02}:{:02}{}",
            y, m, d, hh, mm, ss, off_str
        )
    } else {
        format!(
            "{:04}-{:02}-{:02}T{:02}:{:02}:{:02}.{:06}{}",
            y, m, d, hh, mm, ss, micros, off_str
        )
    }
}
