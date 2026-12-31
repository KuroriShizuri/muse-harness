//! Port `build_packet.py` v1.2: bangun paket validasi secara mekanis.
//! Keluaran paket harus IDENTIK byte-per-byte dengan Python (termasuk
//! pemotongan bukti 600 karakter, hash rubrik, acak konflik dengan seed).

use crate::json::Value;
use crate::mt19937::Mt19937;
use crate::pystr::{
    contains_lone_surrogate, decode_genuine_sentinel, encode_genuine_sentinel,
    encoded_units, py_repr_str, py_rstrip, py_splitlines, py_strip,
};
use crate::sha256::sha256_hex;
use std::collections::VecDeque;
use std::os::unix::fs::MetadataExt;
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

/// Tolak path berakhiran '/' atau komponen akhir '.'/'..' — cerminan
/// `_cek_bentuk_path` Python (lane N5d). Urutan: komponen akhir
/// '.'/'..' (sesudah membuang '/' di ujung) = "path direktori
/// ditolak" lebih dulu, baru '/' di ujung = "path berakhiran '/'".
fn cek_bentuk_path(path: &str, label: &str) -> Result<(), String> {
    let terakhir = path.trim_end_matches('/').rsplit('/').next().unwrap_or("");
    if matches!(path, "." | ".." | "/") || matches!(terakhir, "." | "..") {
        return Err(format!(
            "{}: path direktori ditolak: {}",
            label,
            py_repr_str(path)
        ));
    }
    if path.ends_with('/') && path != "/" {
        return Err(format!(
            "{}: path berakhiran '/' ditolak: {}",
            label,
            py_repr_str(path)
        ));
    }
    Ok(())
}

/// `exc.strerror` Python dari galat OS Rust: Display io::Error adalah
/// "<strerror> (os error <errno>)"; buang sufiksnya.
fn strerror(e: &std::io::Error) -> String {
    let teks = e.to_string();
    if let Some(errno) = e.raw_os_error() {
        let sufiks = format!(" (os error {})", errno);
        if let Some(awal) = teks.strip_suffix(&sufiks) {
            return awal.to_string();
        }
    }
    teks
}

/// `os.path.normpath` POSIX (leksikal): buang '.'/komponen kosong,
/// lipat '..' secara leksikal; tepat dua '/' awalan dipertahankan
/// (anchor '//' pathlib), tiga+ jadi satu.
fn normpath_posix(text: &str) -> String {
    let anchor = if text.starts_with("//") && !text.starts_with("///") {
        "//"
    } else if text.starts_with('/') {
        "/"
    } else {
        ""
    };
    let mut parts: Vec<&str> = Vec::new();
    for comp in text.split('/') {
        match comp {
            "" | "." => {}
            ".." => {
                if matches!(parts.last(), Some(&p) if p != "..") {
                    parts.pop();
                } else if anchor.is_empty() {
                    parts.push("..");
                }
            }
            _ => parts.push(comp),
        }
    }
    if parts.is_empty() {
        if anchor.is_empty() {
            ".".to_string()
        } else {
            anchor.to_string()
        }
    } else {
        format!("{}{}", anchor, parts.join("/"))
    }
}

/// `os.path.abspath`: normpath(join(cwd, text)) bila relatif.
fn abspath_posix(text: &str) -> String {
    if text.starts_with('/') {
        normpath_posix(text)
    } else {
        let cwd = std::env::current_dir()
            .map(|p| p.to_string_lossy().into_owned())
            .unwrap_or_else(|_| "/".to_string());
        normpath_posix(&format!("{}/{}", cwd.trim_end_matches('/'), text))
    }
}

/// `os.path.realpath` non-strict: resolve symlink komponen demi
/// komponen; komponen hilang diteruskan leksikal ('..' sesudahnya
/// melipat komponen hilang itu, seperti Python); loop symlink
/// berhenti di komponen loop-nya (Python mengembalikan path loop).
fn realpath_posix(text: &str) -> String {
    let mut queue: VecDeque<String> = VecDeque::new();
    let mut current = String::new(); // "" = root belum terisi komponen
    if text.starts_with('/') {
        current = "/".to_string();
    } else if let Ok(cwd) = std::env::current_dir() {
        // cwd sudah absolut; resolve juga (symlink cwd, mis. /tmp).
        return realpath_posix(&format!(
            "{}/{}",
            cwd.to_string_lossy().trim_end_matches('/'),
            text
        ));
    }
    for comp in text.split('/') {
        if !comp.is_empty() {
            queue.push_back(comp.to_string());
        }
    }
    let mut symlink_dilihat = 0usize;
    while let Some(comp) = queue.pop_front() {
        match comp.as_str() {
            "." => {}
            ".." => {
                if current != "/" && !current.is_empty() {
                    match current.rfind('/') {
                        Some(0) => current = "/".to_string(),
                        Some(i) => current.truncate(i),
                        None => current.clear(),
                    }
                }
            }
            _ => {
                let kandidat = if current == "/" || current.is_empty() {
                    format!("/{}", comp)
                } else {
                    format!("{}/{}", current, comp)
                };
                let meta = std::fs::symlink_metadata(&kandidat);
                let is_link = meta
                    .as_ref()
                    .map(|m| m.file_type().is_symlink())
                    .unwrap_or(false);
                if is_link && symlink_dilihat < 40 {
                    symlink_dilihat += 1;
                    if let Ok(target) = std::fs::read_link(&kandidat) {
                        let target = target.to_string_lossy().into_owned();
                        if target.starts_with('/') {
                            current = "/".to_string();
                        }
                        // Komponen target mendahului sisa antrean;
                        // target relatif terhadap direktori induk
                        // (current), kandidat tidak ditambahkan.
                        let mut depan: VecDeque<String> = target
                            .split('/')
                            .filter(|c| !c.is_empty())
                            .map(|c| c.to_string())
                            .collect();
                        depan.extend(queue);
                        queue = depan;
                        continue;
                    }
                }
                current = kandidat;
            }
        }
    }
    if current.is_empty() {
        "/".to_string()
    } else {
        current
    }
}

const SYSTEM_PREFIXES: [&str; 3] = ["/dev", "/proc", "/sys"];

fn di_bawah_sistem(real: &str) -> bool {
    SYSTEM_PREFIXES
        .iter()
        .any(|p| real == *p || real.starts_with(&format!("{}/", p)))
}

/// `_akar_izin` Python: [(leksikal, real)] repo, cwd, tempdir,
/// /tmp, /private/tmp (posisi tempdir di akhir dipakai terkait_akar).
fn akar_izin() -> Vec<(String, String)> {
    let repo = skill_root().to_string_lossy().into_owned();
    let cwd = std::env::current_dir()
        .map(|p| p.to_string_lossy().into_owned())
        .unwrap_or_else(|_| repo.clone());
    let tempdir = std::env::temp_dir().to_string_lossy().into_owned();
    [repo, cwd, tempdir, "/tmp".to_string(), "/private/tmp".to_string()]
        .iter()
        .map(|cand| (abspath_posix(cand), realpath_posix(cand)))
        .collect()
}

fn di_bawah(real: &str, a: &str) -> bool {
    real == a || real.starts_with(&format!("{}/", a.trim_end_matches('/')))
}

/// `_terkait_akar` Python: symlink induk sah hanya bila targetnya di
/// dalam repo/cwd, atau symlink sistem (komponennya leluhur/sama akar
/// izin leksikal DAN targetnya leluhur/sama akar izin real).
fn terkait_akar(target_real: &str, komponen_leksikal: &str, akar: &[(String, String)]) -> bool {
    for (_, real) in &akar[..2] {
        if di_bawah(target_real, real) {
            return true;
        }
    }
    for (leks, real) in akar {
        if di_bawah(leks, komponen_leksikal) && di_bawah(real, target_real) {
            return true;
        }
    }
    false
}

/// Lane N5f: cerminan penuh `_cek_jalur_baca_aman` Python (P59) —
/// dulu Rust hanya mencerminkan cek bentuk + is_dir (N5b/N5d),
/// sehingga MENERIMA symlink-ke-berkas dan /dev/null di
/// sections/battery_file yang Python tolak (catatan EGM N5e), dan
/// frasa berkas-hilang/null/symlink-rusak beda. Urutan + frasa persis
/// Python: surrogate -> bentuk -> cwd -> kosong/null -> realpath
/// sistem -> walk komponen asli (lstat; '..' sesudah symlink,
/// symlink akhir, symlink induk keluar akar izin, non-reguler,
/// hardlink). FileNotFoundError dipertahankan sebagai prefiks frasa
/// karena itulah baris terakhir traceback Python (tipe galatnya
/// memang beda dari ValueError lain).
fn cek_jalur_baca_aman(path: &str, label: &str) -> Result<String, String> {
    if contains_lone_surrogate(path) {
        return Err(format!("{}: path memuat surrogate lone", label));
    }
    cek_bentuk_path(path, label)?;
    // Sentinel asli terkode ganda dilipat untuk akses filesystem;
    // frasa/repr tetap memakai bentuk terkode asal (py_repr_str
    // merendernya seperti repr Python).
    let fs_path = decode_genuine_sentinel(path);
    let absolut = fs_path.starts_with('/');
    let cwd = std::env::current_dir().ok();
    if !absolut && cwd.is_none() {
        return Err(format!(
            "{}: cwd tidak tersedia untuk path relatif: {}",
            label,
            py_repr_str(path)
        ));
    }
    if fs_path.is_empty() || fs_path.contains('\0') {
        return Err(format!(
            "{}: path kosong/null byte ditolak: {}",
            label,
            py_repr_str(path)
        ));
    }
    let real = realpath_posix(&fs_path);
    if di_bawah_sistem(&real) {
        return Err(format!(
            "{}: target sistem/spesial ditolak (symlink ke /proc,/dev,/sys): {}",
            label,
            py_repr_str(path)
        ));
    }
    // Walk komponen ASLI (Path(text).parts Python: '.' + komponen
    // kosong dibuang, '..' dipertahankan).
    let parts: Vec<&str> = fs_path
        .split('/')
        .filter(|c| !c.is_empty() && *c != ".")
        .collect();
    let mut current = if absolut {
        "/".to_string()
    } else {
        cwd.as_ref()
            .map(|p| p.to_string_lossy().into_owned())
            .unwrap_or_default()
    };
    let akar = akar_izin();
    let mut lihat_symlink = false;
    for (i, part) in parts.iter().enumerate() {
        if *part == ".." {
            if lihat_symlink {
                return Err(format!(
                    "{}: '..' sesudah symlink ditolak: {}",
                    label,
                    py_repr_str(path)
                ));
            }
            current = format!("{}/..", current.trim_end_matches('/'));
            if current == "/.." {
                // Path('/') / '..' Python = '/..'; lstat berikutnya
                // me-resolve-nya ke root oleh OS — bentuk ini benar.
            }
            continue;
        }
        current = if current == "/" {
            format!("/{}", part)
        } else {
            format!("{}/{}", current.trim_end_matches('/'), part)
        };
        let info = match std::fs::symlink_metadata(&current) {
            Ok(m) => m,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => {
                return Err(format!(
                    "FileNotFoundError: {} tidak ditemukan: No such file or directory: {}",
                    label,
                    py_repr_str(path)
                ));
            }
            Err(e) => {
                return Err(format!(
                    "{} tidak bisa diperiksa ({}): {}",
                    label,
                    py_repr_str(path),
                    strerror(&e)
                ));
            }
        };
        let terakhir = i == parts.len() - 1;
        if info.file_type().is_symlink() {
            lihat_symlink = true;
            if terakhir {
                return Err(format!(
                    "{}: symlink ditolak: {} (rujuk berkas regulernya langsung)",
                    label,
                    py_repr_str(path)
                ));
            }
            let target_real = realpath_posix(&current);
            if di_bawah_sistem(&target_real)
                || !terkait_akar(&target_real, &abspath_posix(&current), &akar)
            {
                return Err(format!(
                    "{}: symlink induk mengalihkan ke luar akar izin: {}",
                    label,
                    py_repr_str(path)
                ));
            }
        } else if terakhir {
            if !info.is_file() {
                return Err(format!(
                    "{}: bukan berkas reguler (FIFO/device/direktori ditolak): {}",
                    label,
                    py_repr_str(path)
                ));
            }
            if info.nlink() > 1 {
                return Err(format!(
                    "{}: hardlink ditolak: {}",
                    label,
                    py_repr_str(path)
                ));
            }
        }
    }
    Ok(fs_path)
}

/// `str(Path(text))` POSIX Python: anchor '//' tepat dua slash,
/// komponen '.'/kosong dibuang, tanpa komponen -> '.' (relatif) atau
/// anchor. Dipakai frasa rubrik tidak ditemukan.
fn py_path_display(text: &str) -> String {
    let anchor = if text.starts_with("//") && !text.starts_with("///") {
        "//"
    } else if text.starts_with('/') {
        "/"
    } else {
        ""
    };
    let parts: Vec<&str> = text
        .split('/')
        .filter(|c| !c.is_empty() && *c != ".")
        .collect();
    if parts.is_empty() {
        if anchor.is_empty() {
            ".".to_string()
        } else {
            anchor.to_string()
        }
    } else {
        format!("{}{}", anchor, parts.join("/"))
    }
}

/// Frasa UnicodeDecodeError Python untuk byte tidak valid pertama.
fn unicode_decode_error(bytes: &[u8], e: &std::str::Utf8Error) -> String {
    let awal = e.valid_up_to();
    let (akhir, alasan) = match e.error_len() {
        None => (bytes.len() - 1, "unexpected end of data"),
        Some(n) => {
            let b = bytes[awal];
            let invalid_start =
                n == 1 && ((0x80..=0xbf).contains(&b) || b >= 0xf5 || b == 0xc0 || b == 0xc1);
            (
                awal + n - 1,
                if invalid_start {
                    "invalid start byte"
                } else {
                    "invalid continuation byte"
                },
            )
        }
    };
    if akhir == awal {
        format!(
            "UnicodeDecodeError: 'utf-8' codec can't decode byte {:#04x} in position {}: {}",
            bytes[awal], awal, alasan
        )
    } else {
        format!(
            "UnicodeDecodeError: 'utf-8' codec can't decode bytes in position {}-{}: {}",
            awal, akhir, alasan
        )
    }
}

/// Baca berkas teks apa adanya (mentah, belum terkode sentinel).
/// Hanya untuk pencocokan marker slice_file di ruang logis Python;
/// teks yang masuk paket wajib lewat read_text_strict terkode.
fn read_text_strict_raw(path: &str, label: &str) -> Result<String, String> {
    let fs_path = cek_jalur_baca_aman(path, label)?;
    let bytes = std::fs::read(&fs_path).map_err(|e| {
        if e.kind() == std::io::ErrorKind::NotFound {
            // Python: FileNotFoundError dari read_text diteruskan apa
            // adanya (lomba sesudah cek; frasa [Errno 2] CPython).
            format!(
                "FileNotFoundError: [Errno 2] No such file or directory: {}",
                py_repr_str(&path)
            )
        } else {
            format!(
                "{} tidak bisa dibaca ({}): {}",
                label,
                py_repr_str(&path),
                strerror(&e)
            )
        }
    })?;
    let text = String::from_utf8(bytes).map_err(|e| {
        let utf8_err = e.utf8_error();
        unicode_decode_error(e.as_bytes(), &utf8_err)
    })?;
    // Path.read_text Python: newline universal (\r\n/\r -> \n).
    Ok(text.replace("\r\n", "\n").replace('\r', "\n"))
}

/// Baca berkas teks untuk masuk paket: sentinel asli U+10FFFE di
/// isi berkas digandakan (lane N5h, blocker EGM N5g) supaya bentuk
/// terkodenya sama dengan teks spec — pola asli sentinel+"000"
/// tidak lagi salah ditolak sebagai surrogate di keluaran, dan
/// sentinel ganda asli tidak dilipat hilang oleh main.
fn read_text_strict(path: &str, label: &str) -> Result<String, String> {
    Ok(encode_genuine_sentinel(&read_text_strict_raw(path, label)?))
}

/// Cari marker spec (terkode) di teks berkas mentah, di ruang logis
/// Python: marker bersurrogate lone tidak pernah cocok dengan isi
/// berkas UTF-8 sah (Python: surrogate != sentinel asli + hex),
/// marker sentinel asli dicari bentuk mentahnya (satu sentinel).
/// Mencari bentuk terkode di teks terkode akan false-match pada
/// sentinel kedua dari pasangan asli.
fn cari_marker(text_mentah: &str, marker_terkode: &str) -> Option<usize> {
    if contains_lone_surrogate(marker_terkode) {
        return None;
    }
    text_mentah.find(&decode_genuine_sentinel(marker_terkode))
}

fn slice_file(path: &str, start: Option<&str>, end: Option<&str>) -> Result<String, String> {
    let mut text = read_text_strict_raw(path, "section file")?;
    if let Some(s) = start {
        if !s.is_empty() {
            let idx = cari_marker(&text, s).ok_or_else(|| {
                format!(
                    "marker awal tidak ditemukan di {}: {}",
                    decode_genuine_sentinel(path),
                    py_repr_str(s)
                )
            })?;
            text = text[idx..].to_string();
        }
    }
    if let Some(e) = end {
        if !e.is_empty() {
            let idx = cari_marker(&text, e).ok_or_else(|| {
                format!(
                    "marker akhir tidak ditemukan di {}: {}",
                    decode_genuine_sentinel(path),
                    py_repr_str(e)
                )
            })?;
            text = text[..idx].to_string();
        }
    }
    // Hasil irisan masuk paket: kodekan sentinel aslinya (N5h).
    Ok(encode_genuine_sentinel(&format!(
        "{}\n",
        py_rstrip(&text)
    )))
}

fn truncate_evidence(isi: &str, ev_id: &str) -> String {
    // Lane N5h: hitung + potong per karakter logis Python
    // (pasangan sentinel asli = 1, surrogate terkode = 1), bukan
    // char Rust terkode — dulu pemotongan 600 membelah pengodean
    // surrogate (lolos sebagai sentinel tunggal) dan memotong
    // evidence tepat-600 berakhir sentinel asli.
    let units = encoded_units(isi);
    if units.len() <= EVIDENCE_LIMIT {
        return isi.to_string();
    }
    let head: String = units[..EVIDENCE_LIMIT].concat();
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
    // Lane N5f: cerminan rubric_sha256 Python — cek jalur aman penuh;
    // FileNotFoundError + ValueError tanpa kata kunci alasan keamanan
    // ditelan jadi "berkas rubrik tidak ditemukan: <Path ternormalisasi>"
    // (mis. './dir' -> 'dir', './ ' -> ' '), alasan symlink/sistem/
    // hardlink/surrogate/bentuk-path diteruskan apa adanya. Dulu Rust
    // hanya cek bentuk + is_file() mengikuti symlink: symlink-dir
    // rubrik menjawab "tidak ditemukan" (Python: "symlink ditolak")
    // dan symlink-ke-berkas rubrik DITERIMA.
    let p: String = match path {
        Some(p) if !p.is_empty() => {
            match cek_jalur_baca_aman(p, "berkas rubrik") {
                Ok(_) => {}
                Err(e) if e.starts_with("FileNotFoundError: ") => {
                    return Err(format!(
                        "berkas rubrik tidak ditemukan: {}",
                        decode_genuine_sentinel(&py_path_display(p))
                    ));
                }
                Err(e) => {
                    let diteruskan = [
                        "symlink",
                        "sistem",
                        "hardlink",
                        "surrogate",
                        "path harus",
                        "__fspath__",
                        "bukan bytes",
                        "berakhiran '/'",
                        "path direktori ditolak",
                    ]
                    .iter()
                    .any(|k| e.contains(k));
                    if diteruskan {
                        return Err(e);
                    }
                    return Err(format!(
                        "berkas rubrik tidak ditemukan: {}",
                        decode_genuine_sentinel(&py_path_display(p))
                    ));
                }
            }
            p.to_string()
        }
        _ => {
            // Lane N5h: path default dari filesystem dikodekan
            // sentinel aslinya seperti teks spec, supaya repr/frasa
            // cek jalur tidak salah menafsir pola sentinel+"000" di
            // nama direktori sebagai surrogate; frasa tidak
            // ditemukan tetap menampilkan bentuk mentahnya.
            let p = encode_genuine_sentinel(
                &default_rubric().to_string_lossy().into_owned(),
            );
            match cek_jalur_baca_aman(&p, "berkas rubrik") {
                Ok(_) => {}
                Err(e) if e.starts_with("FileNotFoundError: ") => {
                    return Err(format!(
                        "berkas rubrik tidak ditemukan: {}",
                        decode_genuine_sentinel(&p)
                    ));
                }
                Err(e) => return Err(e),
            }
            p
        }
    };
    let display = decode_genuine_sentinel(&py_path_display(&p));
    let bytes = std::fs::read(decode_genuine_sentinel(&p)).map_err(|e| {
        if e.kind() == std::io::ErrorKind::NotFound {
            format!("berkas rubrik tidak ditemukan: {}", display)
        } else {
            format!(
                "berkas rubrik tidak bisa dibaca ({}): {}",
                display,
                strerror(&e)
            )
        }
    })?;
    // Lane N5h: nama rubrik masuk baris "Rubrik: ..." paket, jadi
    // dikembalikan terkode sentinel (digandakan) seperti teks spec
    // — dulu bentuk mentah single-sentinel dilipat/ditolak main
    // (nama rub<S>000.yaml ditolak, rub<SS>.yaml kehilangan satu).
    let name = encode_genuine_sentinel(
        display.rsplit('/').next().unwrap_or_default(),
    );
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
        // Lane N5h: list(str) Python per karakter logis — pecah per
        // unit terkode, jangan belah pasangan sentinel/surrogate.
        Value::Str(s) => Ok(encoded_units(s)),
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
    // Lane N5f: pra-validasi bentuk spec SEBELUM rubrik, urutan +
    // frasa persis _build_raw Python (evidence/change_test_map/
    // conflicts/sections). Tanpa ini galat sections (kosong/bentuk/
    // direktori nyata) kalah dulu oleh galat rubrik di Rust, dan
    // entri section bukan-pemetaan menjawab "section tidak punya
    // 'file'" alih-alih frasa Python. Pemeriksaan render di bawah
    // tetap ada (tak tercapai untuk bentuk yang sudah ditolak di
    // sini).
    fn truthy(v: &Value) -> bool {
        match v {
            Value::Null => false,
            Value::Bool(b) => *b,
            Value::Int(i) => *i != 0,
            Value::BigInt(s) => s != "0",
            Value::Float(f) => *f != 0.0,
            Value::Str(s) => !s.is_empty(),
            Value::Arr(a) => !a.is_empty(),
            Value::Obj(p) => !p.is_empty(),
        }
    }
    if let Some(ev) = spec.get("evidence") {
        if !matches!(ev, Value::Arr(_)) {
            return Err("evidence bukan daftar".to_string());
        }
    }
    if let Some(ctm) = spec.get("change_test_map") {
        if truthy(ctm) && !matches!(ctm, Value::Arr(_)) {
            return Err("change_test_map bukan daftar".to_string());
        }
    }
    if let Some(conflicts) = spec.get("conflicts") {
        match conflicts {
            Value::Arr(a) => {
                for c in a {
                    if !matches!(c, Value::Obj(_)) {
                        return Err(format!("entri konflik bukan pemetaan: {}", c.py_repr()));
                    }
                }
            }
            _ => return Err("conflicts bukan daftar".to_string()),
        }
    }
    if let Some(sections) = spec.get("sections") {
        match sections {
            Value::Arr(a) => {
                for sec in a {
                    if !matches!(sec, Value::Obj(_)) {
                        return Err(format!("entri section bukan pemetaan: {}", sec.py_repr()));
                    }
                    let file = sec.get("file").ok_or("section tidak punya 'file'")?;
                    let file = match file {
                        Value::Str(s) => s,
                        _ => return Err("section file bukan string".to_string()),
                    };
                    if file.is_empty() {
                        return Err("section file kosong".to_string());
                    }
                    cek_bentuk_path(file, "section file")?;
                    if Path::new(&decode_genuine_sentinel(file)).is_dir() {
                        return Err(format!(
                            "section file adalah direktori: {}",
                            py_repr_str(file)
                        ));
                    }
                    if let Some(h) = sec.get("heading") {
                        if truthy(h) && !matches!(h, Value::Str(_)) {
                            return Err("heading bukan string".to_string());
                        }
                    }
                }
            }
            _ => return Err("sections bukan daftar".to_string()),
        }
    }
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
            // Pra-cek Python: bentuk path, lalu direktori nyata
            // (mengikuti symlink), baru cek jalur aman penuh di
            // read_text_strict.
            cek_bentuk_path(&bf_str, "battery_file")?;
            if Path::new(&decode_genuine_sentinel(&bf_str)).is_dir() {
                return Err(format!(
                    "battery_file adalah direktori: {}",
                    py_repr_str(&bf_str)
                ));
            }
            let text = read_text_strict(&bf_str, "battery_file")?;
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
