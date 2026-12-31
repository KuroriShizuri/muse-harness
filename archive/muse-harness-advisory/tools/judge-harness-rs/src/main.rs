//! CLI `judge-harness` — satu biner untuk 4 subcommand port Rust:
//! `preflight`, `build-packet`, `parse-verdict`, `score-calibration`.
//! Antarmuka + keluaran + exit code mengikuti skrip Python v1.2.

mod build_packet;
mod judge_out;
mod json;
mod mt19937;
mod parse_verdict;
mod preflight;
mod pystr;
mod regexlite;
mod score;
mod sha256;
mod skeleton_table;
mod tz;
mod yaml;

use json::Value;
use std::io::Write;
use std::path::PathBuf;
use std::process::ExitCode;

fn err_exit(msg: &str) -> ExitCode {
    eprintln!("galat: {}", msg);
    ExitCode::from(1)
}

fn usage_exit() -> ExitCode {
    eprintln!("penggunaan: judge-harness <preflight|build-packet|parse-verdict|score-calibration|judge-out> [opsi]");
    ExitCode::from(2)
}

struct Args {
    pos: Vec<String>,
    opts: Vec<(String, Option<String>)>,
}

fn parse_args(rest: &[String]) -> Args {
    let mut pos = Vec::new();
    let mut opts: Vec<(String, Option<String>)> = Vec::new();
    let mut i = 0usize;
    while i < rest.len() {
        let a = &rest[i];
        if let Some(long) = a.strip_prefix("--") {
            if let Some((k, v)) = long.split_once('=') {
                opts.push((format!("--{}", k), Some(v.to_string())));
            } else {
                // Opsi boolean atau opsi bernilai (nilai = argumen berikut
                // bila ada dan bukan opsi).
                let known_value_opts = [
                    "--output", "--packet", "--rubric", "--cost", "--backend", "--model",
                    "--project", "--version", "--cases", "--build-packets", "--verdicts",
                ];
                if known_value_opts.contains(&a.as_str()) && i + 1 < rest.len() && !rest[i + 1].starts_with('-') {
                    opts.push((a.clone(), Some(rest[i + 1].clone())));
                    i += 1;
                } else {
                    opts.push((a.clone(), None));
                }
            }
        } else if let Some(short) = a.strip_prefix('-') {
            if short == "o" && i + 1 < rest.len() {
                opts.push(("--output".to_string(), Some(rest[i + 1].clone())));
                i += 1;
            } else {
                opts.push((a.clone(), None));
            }
        } else {
            pos.push(a.clone());
        }
        i += 1;
    }
    Args { pos, opts }
}

impl Args {
    fn opt(&self, name: &str) -> Option<&str> {
        self.opts
            .iter()
            .find(|(k, _)| k == name)
            .and_then(|(_, v)| v.as_deref())
    }
    fn flag(&self, name: &str) -> bool {
        self.opts.iter().any(|(k, _)| k == name)
    }
}

/// Flag yang dikenal di semua subcommand (F-J13C-3, merge v1.3).
/// Rust sebelumnya menelan flag `--` yang tidak dikenal diam-diam
/// (mis. `--log` yang sebenarnya milik skrip Python) — sekarang
/// ditolak dengan exit 2 seperti argparse Python.
const KNOWN_FLAGS: &[&str] = &[
    "--output", "--packet", "--rubric", "--cost", "--backend", "--model",
    "--project", "--version", "--cases", "--build-packets", "--verdicts",
    "--no-log",
];

fn unknown_flag(args: &Args) -> Option<String> {
    for (k, _) in &args.opts {
        if k.starts_with("--") {
            if !KNOWN_FLAGS.contains(&k.as_str()) {
                return Some(k.clone());
            }
        } else if k.starts_with('-') && k != "-o" {
            return Some(k.clone());
        }
    }
    None
}

fn read_json_file(path: &str) -> Result<Value, String> {
    let text = std::fs::read_to_string(path).map_err(|e| format!("tidak bisa membaca {}: {}", path, e))?;
    json::parse(&text).map_err(|e| format!("JSON tidak valid di {}: {}", path, e))
}

/// Lane N5f: spec build-packet diparse lenient-surrogate (seperti
/// json.loads Python); penolakan surrogate terjadi di situs
/// path/frasa Python, bukan di parser.
fn read_build_packet_spec(path: &str) -> Result<Value, String> {
    let text = std::fs::read_to_string(path).map_err(|e| format!("tidak bisa membaca {}: {}", path, e))?;
    json::parse_build_packet_spec(&text)
        .map_err(|e| format!("JSON tidak valid di {}: {}", path, e))
}

fn cmd_preflight(args: &Args) -> ExitCode {
    let Some(input) = args.pos.first() else {
        return usage_exit();
    };
    match read_json_file(input).and_then(|d| preflight::run_from_json(&d)) {
        Ok((out, ok)) => {
            println!("{}", out.dumps());
            if !ok {
                eprintln!("PREFLIGHT GAGAL — verdict TIDAK VALID otomatis, jangan panggil judge.");
                ExitCode::from(1)
            } else {
                ExitCode::SUCCESS
            }
        }
        Err(e) => err_exit(&e),
    }
}

fn cmd_build_packet(args: &Args) -> ExitCode {
    let Some(spec_path) = args.pos.first() else {
        return usage_exit();
    };
    let spec = match read_build_packet_spec(spec_path) {
        Ok(s) => s,
        Err(e) => return err_exit(&e),
    };
    match build_packet::build(&spec) {
        Ok(packet) => {
            // Surrogate lone di field naratif (title/context/dll)
            // lolos build seperti Python, lalu gagal saat paket
            // di-encode UTF-8 untuk stdout/-o — cerminkan frasa +
            // posisi UnicodeEncodeError Python, jangan terima.
            // Sentinel asli terkode ganda dilipat jadi satu di sini
            // (paket + hitungan karakter + sha sesudah pelipatan).
            let packet = {
                let chars: Vec<char> = packet.chars().collect();
                let mut out = String::with_capacity(packet.len());
                let mut posisi = 0usize;
                let mut i = 0;
                let mut galat: Option<String> = None;
                while i < chars.len() {
                    if chars[i] == pystr::SURROGATE_SENTINEL
                        && chars.get(i + 1) == Some(&pystr::SURROGATE_SENTINEL)
                    {
                        out.push(pystr::SURROGATE_SENTINEL);
                        i += 2;
                    } else if let Some(cp) = pystr::lone_surrogate_at(&chars, i) {
                        // Lane N5l (minor EGM N5k): CPython menggabung
                        // run surrogate lone yang berurutan jadi satu
                        // frasa jamak + rentang posisi awal-akhir
                        // ("can't encode characters in position 1-2"),
                        // bukan tunggal per surrogate pertama. Hitung
                        // run terkode yang kontigu (tiap surrogate =
                        // sentinel + 3 hex); surrogate yang terpisah
                        // karakter lain (termasuk sentinel asli ganda)
                        // tetap tunggal seperti Python.
                        let mut jumlah = 1usize;
                        while pystr::lone_surrogate_at(&chars, i + 4 * jumlah)
                            .is_some()
                        {
                            jumlah += 1;
                        }
                        galat = Some(if jumlah == 1 {
                            format!(
                                "UnicodeEncodeError: 'utf-8' codec can't encode character '\\u{:04x}' in position {}: surrogates not allowed",
                                cp, posisi
                            )
                        } else {
                            format!(
                                "UnicodeEncodeError: 'utf-8' codec can't encode characters in position {}-{}: surrogates not allowed",
                                posisi,
                                posisi + jumlah - 1
                            )
                        });
                        break;
                    } else {
                        out.push(chars[i]);
                        i += 1;
                    }
                    posisi += 1;
                }
                match galat {
                    Some(e) => return err_exit(&e),
                    None => out,
                }
            };
            if let Some(out_path) = args.opt("--output") {
                if let Err(e) = std::fs::write(out_path, packet.as_bytes()) {
                    return err_exit(&format!("tidak bisa menulis {}: {}", out_path, e));
                }
            } else {
                print!("{}", packet);
                let _ = std::io::stdout().flush();
            }
            let h = sha256::sha256_hex(packet.as_bytes());
            eprintln!(
                "paket: {} karakter, sha256 {}…",
                packet.chars().count(),
                &h[..12]
            );
            ExitCode::SUCCESS
        }
        Err(e) => err_exit(&e),
    }
}

fn cmd_parse_verdict(args: &Args) -> ExitCode {
    let Some(verdict_path) = args.pos.first() else {
        return usage_exit();
    };
    let text = match std::fs::read_to_string(verdict_path) {
        Ok(t) => t,
        Err(e) => return err_exit(&format!("tidak bisa membaca {}: {}", verdict_path, e)),
    };
    let mut packet_text: Option<String> = None;
    let mut packet_sha: Option<String> = None;
    let mut packet_chars: Option<i64> = None;
    if let Some(p) = args.opt("--packet") {
        let raw = match std::fs::read(p) {
            Ok(b) => b,
            Err(e) => return err_exit(&format!("tidak bisa membaca {}: {}", p, e)),
        };
        packet_sha = Some(sha256::sha256_hex(&raw));
        match String::from_utf8(raw) {
            Ok(s) => {
                packet_chars = Some(s.chars().count() as i64);
                packet_text = Some(s);
            }
            Err(_) => return err_exit(&format!("{} bukan UTF-8 valid", p)),
        }
    }
    let mut rubric_hash: Option<String> = None;
    let mut criteria_ids: Option<Vec<String>> = None;
    if let Some(r) = args.opt("--rubric") {
        match parse_verdict::load_rubric(r) {
            Ok((h, ids)) => {
                rubric_hash = Some(h);
                criteria_ids = Some(ids);
            }
            Err(e) => return err_exit(&e),
        }
    }
    let mut out = parse_verdict::parse_verdict(
        &text,
        packet_text.as_deref(),
        rubric_hash.as_deref(),
        criteria_ids.as_ref(),
    );
    if let Some(cost_s) = args.opt("--cost") {
        match cost_s.parse::<f64>() {
            Ok(c) => {
                if let Value::Obj(pairs) = &mut out {
                    if let Some(slot) = pairs.iter_mut().find(|(k, _)| k == "cost") {
                        slot.1 = Value::Float(c);
                    }
                }
            }
            Err(_) => return err_exit(&format!("--cost bukan angka: {}", cost_s)),
        }
    }
    if !args.flag("--no-log") {
        let root = build_packet::skill_root();
        let log = parse_verdict::log_path(&root);
        if let Some(parent) = log.parent() {
            if let Err(e) = std::fs::create_dir_all(parent) {
                return err_exit(&format!("tidak bisa membuat {}: {}", parent.display(), e));
            }
        }
        let backend = args.opt("--backend").unwrap_or("unknown");
        let rec = Value::Obj(vec![
            ("ts".to_string(), Value::Str(tz::now_iso_local())),
            (
                "project".to_string(),
                Value::Str(args.opt("--project").unwrap_or("unknown").to_string()),
            ),
            (
                "version".to_string(),
                Value::Str(args.opt("--version").unwrap_or("unknown").to_string()),
            ),
            ("backend".to_string(), Value::Str(backend.to_string())),
            (
                "model".to_string(),
                Value::Str(args.opt("--model").unwrap_or("unknown").to_string()),
            ),
            (
                "packet_sha256".to_string(),
                packet_sha.clone().map(Value::Str).unwrap_or(Value::Null),
            ),
            (
                "packet_chars".to_string(),
                packet_chars.map(Value::Int).unwrap_or(Value::Null),
            ),
            (
                "rubric_sha256".to_string(),
                rubric_hash.clone().map(Value::Str).unwrap_or(Value::Null),
            ),
            (
                "verdict".to_string(),
                out.get("verdict").cloned().unwrap_or(Value::Null),
            ),
            (
                "judge_verdict".to_string(),
                out.get("judge_verdict").cloned().unwrap_or(Value::Null),
            ),
            (
                "findings".to_string(),
                Value::Arr(
                    out.get("findings")
                        .and_then(|v| v.as_arr())
                        .map(|a| {
                            a.iter()
                                .map(|f| f.get("id").cloned().unwrap_or(Value::Null))
                                .collect()
                        })
                        .unwrap_or_default(),
                ),
            ),
            (
                "warnings".to_string(),
                out.get("warnings").cloned().unwrap_or(Value::Null),
            ),
            (
                "warnings_count".to_string(),
                Value::Int(
                    out.get("warnings")
                        .and_then(|v| v.as_arr())
                        .map(|a| a.len() as i64)
                        .unwrap_or(0),
                ),
            ),
            ("cost".to_string(), out.get("cost").cloned().unwrap_or(Value::Null)),
            (
                "cost_unit".to_string(),
                if backend == "kiro-web" {
                    Value::Str("kiro-credit".to_string())
                } else {
                    Value::Null
                },
            ),
        ]);
        let line = rec.dumps_compact() + "\n";
        if let Err(e) = append_to_file(&log, &line) {
            return err_exit(&format!("tidak bisa menulis {}: {}", log.display(), e));
        }
        if let Value::Obj(pairs) = &mut out {
            pairs.push(("logged_to".to_string(), Value::Str(log.to_string_lossy().into_owned())));
        }
    }
    println!("{}", out.dumps());
    ExitCode::SUCCESS
}

fn append_to_file(path: &PathBuf, line: &str) -> std::io::Result<()> {
    let mut f = std::fs::OpenOptions::new().create(true).append(true).open(path)?;
    f.write_all(line.as_bytes())
}

fn print_thresholds(metrics: &Value) {
    for t in score::thresholds(metrics) {
        let metrik = t.get("metrik").and_then(|v| v.as_str()).unwrap_or("");
        let nilai = t.get("nilai").map(|v| v.py_str()).unwrap_or_default();
        let ambang = t.get("ambang").and_then(|v| v.as_str()).unwrap_or("");
        let lolos = matches!(t.get("lolos"), Some(Value::Bool(true)));
        println!(
            "  ambang {}: {} (ambang {}) -> {}",
            metrik,
            nilai,
            ambang,
            if lolos { "LOLOS" } else { "GAGAL" }
        );
    }
}

fn cmd_score_calibration(args: &Args) -> ExitCode {
    let root = build_packet::skill_root();
    let cases_dir = match args.opt("--cases") {
        Some(d) => PathBuf::from(d),
        None => score::default_cases_dir(&root),
    };
    let criteria = match score::load_criteria(&root) {
        Ok(c) => c,
        Err(e) => return err_exit(&e),
    };
    let (cases, errors) = score::load_cases(&cases_dir, &criteria);
    if !errors.is_empty() {
        eprintln!("KESALAHAN SKEMA:");
        for e in &errors {
            eprintln!("  - {}", e);
        }
        return ExitCode::from(1);
    }
    println!("{}", score::composition_line(&cases));
    if let Some(outdir_s) = args.opt("--build-packets") {
        let outdir = PathBuf::from(outdir_s);
        if let Err(e) = std::fs::create_dir_all(&outdir) {
            return err_exit(&format!("tidak bisa membuat {}: {}", outdir.display(), e));
        }
        let fixtures = score::default_fixtures_dir(&root);
        for case in &cases {
            if let Err(e) = score::build_case_packet(case, &outdir, &fixtures) {
                return err_exit(&e);
            }
        }
        // T-47 (v1.4 fix2): peta nama -> case_id ditulis terpisah di
        // direktori saudara paket (peta-paket.json, T-57, v1.4 fix4) —
        // TIDAK PERNAH dikirim ke judge.
        let peta = match score::tulis_peta_paket(&outdir, &cases) {
            Ok(p) => p,
            Err(e) => return err_exit(&e),
        };
        println!("paket ditulis: {} berkas ke {}", cases.len(), outdir_s);
        println!("peta paket: {}", peta.display());
    }
    if let Some(vpath) = args.opt("--verdicts") {
        let verdicts = match read_json_file(vpath) {
            Ok(v) => v,
            Err(e) => return err_exit(&e),
        };
        let (rows, metrics) = match score::score(&cases, &verdicts) {
            Ok(r) => r,
            Err(e) => return err_exit(&e),
        };
        for r in &rows {
            println!(
                "  {} [{}] {} — {}",
                r.case_id,
                r.class,
                r.status,
                r.detail.clone().unwrap_or_default()
            );
        }
        println!("metrik: {}", metrics.py_repr());
        print_thresholds(&metrics);
        if let Some(hm) = metrics.get("holdout") {
            let hm_dinilai = hm.get("dinilai").and_then(|v| v.as_int_py().ok()).unwrap_or(0);
            let hm_total = hm.get("total_kasus").and_then(|v| v.as_int_py().ok()).unwrap_or(0);
            println!(
                "--- ambang §10 pada HOLDOUT ({}/{} kasus dinilai) ---",
                hm_dinilai, hm_total
            );
            print_thresholds(hm);
        }
    }
    ExitCode::SUCCESS
}

fn cmd_judge_out(args: &Args) -> ExitCode {
    // Cermin judge_out.py: judge-out <sha12> <nonce> < keluaran.txt;
    // JSON ke stdout, exit 2 bila rejected, 0 bila diterima.
    if args.pos.len() != 2 {
        eprintln!("penggunaan: judge-harness judge-out <sha12> <nonce> < keluaran.txt");
        return ExitCode::from(2);
    }
    use std::io::Read;
    let mut mentah = Vec::new();
    if std::io::stdin().take(262145).read_to_end(&mut mentah).is_err() {
        return err_exit("tidak bisa membaca stdin");
    }
    let hasil = match String::from_utf8(mentah) {
        Ok(teks) => judge_out::parse_kanonis(&teks, &args.pos[0], &args.pos[1]),
        Err(_) => judge_out::tolak_utf8(),
    };
    println!("{}", hasil.dumps_compact());
    if matches!(hasil.get("rejected"), Some(Value::Bool(true))) {
        ExitCode::from(2)
    } else {
        ExitCode::SUCCESS
    }
}

fn main() -> ExitCode {
    let argv: Vec<String> = std::env::args().skip(1).collect();
    if argv.is_empty() {
        return usage_exit();
    }
    let cmd = argv[0].as_str();
    let args = parse_args(&argv[1..]);
    if let Some(bad) = unknown_flag(&args) {
        eprintln!("flag tidak dikenal: {} — flag yang tidak dikenal ditolak (exit 2, seperti argparse Python)", bad);
        return usage_exit();
    }
    match cmd {
        "preflight" => cmd_preflight(&args),
        "build-packet" => cmd_build_packet(&args),
        "parse-verdict" => cmd_parse_verdict(&args),
        "score-calibration" => cmd_score_calibration(&args),
        "judge-out" => cmd_judge_out(&args),
        _ => {
            eprintln!("subcommand tidak dikenal: {}", cmd);
            usage_exit()
        }
    }
}
