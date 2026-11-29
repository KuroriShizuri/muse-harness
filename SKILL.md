---
name: judge-harness
description: "Harness penilai akhir (T5) untuk sistem penilaian Orsted: bangun paket validasi secara mekanis dari berkas (tidak pernah diketik ulang), kirim ke backend penilai (Kiro web Opus 5.5 saat ini; CLI Antigravity menyusul), uraikan verdict jadi struktur (VALID/TIDAK VALID + temuan bernomor + putusan konflik + biaya), dan catat setiap run ke log. Trigger: validasi akhir, validasi ulang, penilai akhir, judge, kirim ke Opus, re-validasi."
---

# Judge Harness (penilai akhir)

**Versi 1.2, 29 November 2026.** Harness untuk gerbang T5 di random forest
workflow utama: penilai akhir. Dibangun karena rute penilai (Opus 5.5 lewat
Kiro web) akan mati saat kredit Kiro habis — harness ini memisahkan
*mekanisme penilaian* (paket, rubrik, verdict, log) dari *backend penilai*
(siapa yang menilai), supaya backend bisa diganti tanpa merombak sistem.

**Rubrik lengkap (didistil dari tanya jawab Opus 5.5 ronde 1, 1,43 kredit,
dan Sonnet 5.5 ronde 2, 0,77 kredit): `references/rubrik-judge.md`** —
mode kegagalan judge + penjagaan, rubrik keparahan 7 dimensi, standar angka
tes, pohon keputusan kesalahan-vs-keterbatasan, hierarki bukti konflik,
diff-only vs penuh, kalibrasi (§7, §10), adopsi referensi harness (§9),
titik leverage (§11). Tiap butir berlabel `[ADA]` (sudah diterapkan) /
`[REKOMENDASI]` (saran model, belum diterapkan) / `[SEBAGIAN]` — jangan
pernah mengklaim rekomendasi sebagai fitur yang sudah ada.

**Rubrik terkunci (mesin): `references/rubric_v1.2.yaml`** — 18 kriteria
ber-ID tetap (K-CODE-01 … K-SCOPE-01) dengan tingkat keparahan + rumusan
lulus/gagal. SHA-256 berkas ini masuk ke setiap paket dan wajib dikutip
judge di outputnya; harness menolak verdict yang hash rubriknya tidak
cocok. Perubahan apa pun pada rubrik = versi baru (1.3, dst) + hash baru.

> **Hubungan dengan EGM:** EGM (T3) menilai kebenaran kerja; judge (T5)
> adalah penilai akhir atas keseluruhan paket. VALID dari judge TIDAK
> menimpa TIDAK LOLOS dari EGM — satu veto blocker menghentikan laju,
> berapa pun gerbang lain yang LOLOS. Judge tidak menggantikan EGM, baterai,
> atau self-audit; ia menutup hutan.

## Kapan dipakai

- Validasi akhir sebelum push / submisi / kirim.
- Validasi ulang (re-validation) setelah ronde perbaikan — kirim HANYA diff
  perbaikan + hasil ulang tes yang tersentuh, bukan seluruh paket (hemat
  kredit; Opus sendiri yang meminta cara ini di v2.0.1). **Bersyarat:**
  diff-only hanya bila syarat §6 rubrik terpenuhi (basis hash sama, tiap
  hunk terpeta ke temuan, perubahan lokal, tes ditentukan mekanis, temuan
  lokal) — bila gagal, atau isu sama sudah ≥2 ronde, atau rilis final,
  validasi penuh wajib (`references/rubrik-judge.md` §6).
- Setiap kali ada konflik terbuka yang harus diputus (bukan dibiarkan
  menggantung).

**Jangan dipakai untuk:** review kerja mentah (itu EGM), cek keamanan
(itu self-audit), atau cek angka (itu baterai). Judge menilai paket yang
sudah lolos ketiga gerbang itu.

## Backend penilai (pluggable)

| Backend | Status | Cara |
|---|---|---|
| `kiro-web` | Aktif (saat ini) | Browser task ke Kiro web, model Opus 5.5 ("2x Credit"); bila Opus tidak tersedia, Sonnet 5.5 dan sebutkan itu. Paket ditempel apa adanya ke composer, satu pesan. Biaya dicatat dari footer chat + halaman akun. |
| `antigravity-cli` | Menunggu script user | Interface sudah ditetapkan (lihat bawah); wiring menyusul begitu script buatan user diterima dan diuji di VM. |
| `manual` | Darurat | Paket diserahkan ke manusia untuk ditempel sendiri. Verdict tetap diurai + dicatat lewat `parse_verdict.py`. |

**Interface backend (kontrak):** backend menerima satu berkas paket (teks)
dan mengembalikan: (1) teks verdict lengkap, (2) model yang dipakai,
(3) biaya (kredit / mata uang / 0 bila gratis). Backend TIDAK BOLEH
mengubah paket, meringkasnya, atau menilai dari ringkasan. Bila backend
tidak bisa membaca paket (mis. lampiran tidak sampai — pelajaran Kiro web),
paket harus ditempel sebagai teks langsung, bukan dilampirkan sebagai berkas.

## Paket (dibangun mekanis — tidak pernah diketik ulang)

Paket dibangun `scripts/build_packet.py` dari sebuah spesifikasi JSON:

```json
{
  "title": "VALIDASI ULANG — <proyek> <versi>",
  "context": ["baris konteks 1", "baris konteks 2"],
  "battery": ["angka baterai, hasil run langsung, bukan klaim"],
  "battery_file": "path/ke/battery.txt",
  "sections": [
    {"file": "path/ke/berkas.md", "start": "## Judul Seksi",
     "end": "## Seksi Berikutnya", "heading": "## 2. PERUBAHAN"}
  ],
  "evidence": [
    {"id": "EV-01", "jenis": "tes", "sumber": "test-summary.txt",
     "isi": "konsistensi 42 pola, 0 mismatch"}
  ],
  "change_test_map": [
    {"change": "CHG-01", "tests": ["konsistensi 42/0"]},
    {"change": "CHG-02", "tests": []}
  ],
  "rubric": "path/ke/rubric_v1.2.yaml",
  "conflicts": [
    {"id": "CONF-1", "title": "pola X: N2 vs N3",
     "sources": ["Sumber A: N2", "Sumber B: N3"], "note": "putuskan"}
  ],
  "conflict_seed": 7,
  "open_items": ["konflik terbuka 1 — harus diputus judge"],
  "questions": ["(1) Apakah ... sudah benar?", "(2) VALID atau TIDAK VALID?"]
}
```

Aturan paket (keras):

- **Mekanis:** teks diambil dari berkas lewat `build_packet.py` (iris
  berdasarkan marker). Tidak ada angka yang diketik ulang — pelajaran
  transkripsi 0,2109 → 0,2139: satu angka salah ketik bisa membuat verdict
  judge berdiri di atas kesalahan kita. Angka baterai sedapat mungkin
  lewat `battery_file` (output run ditulis ke berkas, lalu dirujuk) —
  bila terpaksa diketik di spec, salin verbatim dari output run, jangan
  pernah dari ingatan.
- **Isi wajib:** (a) angka baterai (hasil run, bukan klaim); (b) daftar
  perubahan + bukti per perubahan; (c) konflik terbuka — judge HARUS
  memutuskannya, tidak boleh dibiarkan menggantung; (d) seksi kejujuran:
  apa yang belum terselesaikan + apa yang tidak terverifikasi; (e) JANGAN
  kirim verdict lapisan sebelumnya (EGM/baterai/self-audit) sebagai sinyal
  kualitas — kirim hanya data hasilnya (angka, daftar).
- **Bukti ber-ID (v1.2):** tiap entri bukti `{id, jenis: tes|diff|kutipan|
  angka, sumber, isi}` — id cocok `^EV-\d+$`, unik; isi dibatasi 600
  karakter (dipotong mekanis + penanda `[dipotong, lihat EV-xx-full]`).
  Temuan judge WAJIB merujuk ID bukti ini (diperiksa `parse_verdict.py`).
- **Peta perubahan → tes (v1.2):** tiap CHG wajib punya ≥1 tes; slot
  kosong dirender eksplisit `TIDAK ADA TES`, bukan disembunyikan.
- **Hash rubrik (v1.2):** SHA-256 `rubric_v1.2.yaml` selalu ditulis ke
  paket; judge wajib mengutip hash itu di outputnya.
- **Konflik diacak (v1.2):** urutan sumber konflik diacak dengan
  `conflict_seed` yang dicatat di paket; untuk konflik berstakes tinggi,
  jalankan 2x dengan seed berbeda — putusan yang berubah ditandai
  TIDAK_STABIL.
- **Satu pesan:** paket dikirim sebagai satu pesan (bila terlalu panjang,
  pecah jadi chunk berurutan dan kirim hanya setelah chunk terakhir —
  jangan biarkan judge menjawab paket setengah).
- **Hash:** sha256 paket dicatat di run log, supaya verdict bisa ditelusur
  ke paket persisnya.

## Rubrik (apa yang dinilai judge)

Judge menilai, dalam urutan ini (rubrik lengkap + guard + checklist:
`references/rubrik-judge.md` — didistil dari Opus ronde 1 + Sonnet ronde 2;
versi mesin terkunci: `references/rubric_v1.2.yaml`, 18 kriteria ber-ID):

1. **Kebenaran putusan isi** — apakah setiap putusan (level, angka,
   klaim) didukung bukti yang cukup? Bukti tidak langsung saja tidak
   cukup untuk putusan yang mengubah standar (pelajaran T2 v2.0.1).
2. **Konsistensi internal** — apakah angka di paket cocok satu sama lain
   (mis. pergeseran 23 → 22 → 27 harus beraritmetika benar)?
3. **Kejujuran batasan** — apakah yang belum terselesaikan ditulis apa
   adanya, bukan disembunyikan?
4. **Kebersihan** — nama 0, redirect 0, tanpa LLM/API/network di kode
   (bila itu aturan proyek).
5. **Konflik terbuka diputus** — tidak ada konflik yang dibiarkan
   menggantung; "dibiarkan" = TIDAK VALID.

## Preflight deterministik — SEBELUM judge dipanggil (v1.2)

`scripts/preflight.py` menjalankan semua yang mekanis sebelum paket
dikirim ke judge (LLM): aritmetika tes, kecocokan hash, total tidak turun
dan skip tidak naik vs run sebelumnya, setiap CHG punya tes di peta,
pemindaian pola injection di isi bundle. Masukan: berkas JSON (lihat
docstring skrip). Keluaran: JSON `{checks, ok}`; exit 0 bila lolos, 1 bila
gagal. **Gagal preflight = verdict TIDAK VALID otomatis TANPA memanggil
judge** (hemat biaya). Pola injection lemah hanya peringatan — wajib
ditinjau manusia sebelum kirim. Jalankan preflight SETIAP KALI sebelum
membangun paket untuk judge.

## Kontrak verdict (apa yang harus dikembalikan judge)

- Judge TIDAK mengisi verdict. **Verdict diturunkan harness dari jumlah
  temuan pemblokir** (VALID jika dan hanya jika 0 pemblokir). Bila judge
  menulis verdict, kata itu dicatat sebagai `judge_verdict` dan diabaikan
  bila berbeda dengan verdict turunan (peringatan).
- Temuan bernomor (`T1`, `T2`, …) dengan tingkat: pemblokir / dokumen /
  minor. Tiap temuan: ID kriteria rubrik `[K-XXX-NN]`, ID bukti
  `[EV-NN, ...]`, kutipan verbatim `kutipan: "..."`, apa yang salah, bukti,
  dan perbaikan yang diminta. Temuan tanpa `bukti_ids` atau dengan ID tak
  dikenal = peringatan keras, wajib ditinjau manusia (temuan tetap
  dihitung ke verdict turunan).
- Putusan atas tiap konflik terbuka (tetap / berubah + alasan).
- Kutipan hash rubrik: `Rubrik: rubric_v1.2.yaml sha256 <hash>` — hash
  tidak cocok = verdict DITOLAK, ulangi dengan rubrik benar.
- Biaya run (bila ada).
- Bila judge TIDAK BISA memverifikasi sesuatu (mis. tidak ada akses ke
  workspace, halaman sumber 403), ia harus MENYATAKANNYA — klaim yang
  tidak terverifikasi oleh judge harus diverifikasi ulang oleh agen
  perbaikan sebelum dipakai (pelajaran T1 v2.0.1: klaim JLPTsensei N5
  Opus tidak terverifikasi).

`scripts/parse_verdict.py` mengurai teks verdict jadi JSON terstruktur dan
mencatat run ke `runs/runs.jsonl` — dengan verdict turunan, pemeriksaan
penomoran, bukti, kutipan, dan hash rubrik (lihat kontrak di atas; jalankan
dengan `--packet paket.txt --rubric references/rubric_v1.2.yaml` supaya
semua pemeriksaan aktif). Bila verdict tidak bisa diurai (mis. tidak ada
kata VALID/TIDAK VALID yang jelas) → `UNCLEAR`, manusia yang memeriksa —
jangan ditebak.

## Set kalibrasi (v1.2 — kerangka + batch pertama)

`calibration/cases/` berisi kasus kalibrasi (format YAML subset
`scripts/yaml_lite.py`: `case_id`, `base`, `class`, `patch`, `battery`,
`expect`, `notes`). `scripts/run_calibration.py` memvalidasi skema,
membangun satu paket per kasus (`--build-packets`), dan menghitung metrik
dari verdicts yang diberikan (`--verdicts verdicts.json`): escape rate,
false-blocker rate, ambang §10 rubrik. Batch pertama: **17 kasus**
(pemblokir 12 — jenis 1/2/3 × 4; dokumen 2; bersih 2; injection 1) atas
snapshot bersih fiktif `jlpt-clean-2026-11` di `calibration/fixtures/`
(BUKAN salinan repo JLPT). Target akhir §10 adalah ~100 kasus (36
pemblokir, 10 dokumen, 10 minor, 10 batasan sah, 20 bersih, 8 konflik, 6
injection) dengan ambang escape 0/36 dan false-blocker ≤10% — semua wajib
di HOLDOUT, bukan hanya set penyetelan. Paket kalibrasi batch-1 bersifat
deskriptif (patch sebagai teks); mutasi berkas bundle nyata adalah
pekerjaan lanjutan.

## Run log

Setiap run tercatat di `runs/runs.jsonl`, satu baris per run:

```json
{"ts": "2026-11-29T06:33:00+07:00", "project": "JLPT-Skills",
 "version": "v2.0.1", "backend": "kiro-web", "model": "Opus 5.5",
 "packet_sha256": "...", "packet_chars": 9478,
 "rubric_sha256": "...",
 "verdict": "TIDAK VALID", "judge_verdict": "TIDAK VALID",
 "findings": ["T1", "T2", "T3", "T4"],
 "cost": 1.46, "cost_unit": "kiro-credit"}
```

Log ini adalah jejak audit gerbang T5: verdict apa pun bisa ditelusur ke
paket persisnya (lewat hash) dan biayanya.

## Batas jujur

- Judge tidak bisa memverifikasi angka baterai bila ia tidak punya akses
  ke workspace/pohon kerja — ia menerima angka itu sebagai hasil run
  kita dan memverifikasi silang terhadap sumber eksternal + konsistensi
  internal. Itu ditulis di paket, bukan disembunyikan.
- Harness ini tidak menilai — ia mengantar penilaian. Kualitas verdict
  tetap tergantung judge (model) + kualitas paket.
- Backend `kiro-web` memakan kredit Kiro (biaya per run dicatat; ronde
  v2.0.1: 1,46 kredit). Backend gratis (EGM lokal) TIDAK BOLEH
  dipaksakan jadi T5 — EGM sudah punya peran sendiri (T3); menumpuk dua
  peran pada satu gerbang merusak independensi hutan.
