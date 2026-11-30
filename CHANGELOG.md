# CHANGELOG — judge-harness

Riwayat perubahan skill judge-harness. Entri terbaru di atas.

## 2026-11-30 — v1.4 fix11: 3 temuan MINOR Opus #5 (T-70 + T-71 + T-72)

Ronde lanjutan atas re-validasi Opus #5
(`~/workspace/tmp/opus-answer-v14-fix5.txt`, verdict TIDAK VALID, 3,95
kredit, 51 dtk). Aturan user 2026-11-29 21:53 — tanpa sisa, semua temuan
termasuk MINOR ditutup; tidak ada penundaan ke v1.5. Tidak ada perubahan
set kalibrasi (tetap 102 kasus) dan rubrik YAML tidak disentuh (sha256
`4aecbbaf…` tetap); runs.jsonl tetap 2 baris. Basis: pohon gabungan
fix7+fix8+fix9+fix10 (parent-verifikasi HIJAU + EGM per ronde).

- **T-70 MINOR (H1_RULE membuang syarat "(bila tidak ada cacat
  lain)"):** §5 menulis perubahan yang mengikuti sumber berbab menjadi
  VALID "(bila tidak ada cacat lain)"; teks paket menulis "→ VALID"
  tanpa syarat itu, sehingga judge bisa membaca aturan itu sebagai
  pengecualian terhadap pemblokir lain. Perbaikan: kualifikasi
  "(bila tidak ada cacat lain)" ditambahkan ke H1_RULE di kedua bahasa
  (`build_packet.py` + `build_packet.rs`, pada klausa VALID); "cacat
  lain" menjadi unsur kedelapan di `_unsur_h1_hilang` + dua vektor
  negatif permanen in-memory di `self_test()` (H1_RULE tanpa
  kualifikasi + §5 tanpa "cacat lain"); vektor P7e diperbarui mengikuti
  teks baru. Paket produksi minimal Py == Rust byte-identik: 706
  karakter (dulu 678), sha `1b867734…` (dulu `eeced7e4…`). Komentar yang
  mengklaim H1_RULE verbatim teks Q2 lama diperbaiki di 3 tempat
  (`build_packet.py`, `build_packet.rs`, `run_calibration.py`) — H1_RULE
  kini teks Q2 lama ditambah kualifikasi. Klaim "dengan isi yang sama,
  diringkas menjadi satu kalimat" di §5 + SKILL.md kini benar secara
  substansi (kualifikasi kini ada di ringkasan) — diverifikasi, tidak
  diubah.
- **T-71 MINOR (perubahan byte tiap paket tidak dicatat BREAKING):**
  catatan BREAKING ditambahkan di entri fix7 di bawah ini (gaya yang
  sama seperti V-6): seksi H-1 mengubah isi + sha256 setiap paket
  produksi; berkas --packet-out versi ≤ fix6 ditolak exit 3
  paket-berbeda; packet_sha256 di run log tidak sebanding antarversi;
  paket lama harus dibangun ulang atau dipakai lewat --reuse-packet.
- **T-72 MINOR (klaim palsu di entri fix7 CHANGELOG
  masih pernyataan):** frasa di entri fix7 diganti menjadi "isi yang
  sama, diringkas menjadi satu kalimat (dikoreksi fix9, F-EGM7-1)".
  Dua kemunculan di entri fix9 TIDAK diubah — keduanya KUTIPAN
  dokumentasi historis atas klaim palsu yang diperbaiki (seperti
  kutipan "[FIKTIF" yang diterima), bukan pernyataan.

## 2026-11-30 — v1.4 compare-fix5..fix8: alat compare_harness.py (T-60..T-69)

Ronde lanjutan atas re-validasi compare #2 (T-60..T-63) → fix5 → #3 TIDAK
VALID (T-64 PEMBLOKIR + T-65/T-66) → fix6 → #4 TIDAK VALID (T-67) → fix7
→ #5 TIDAK VALID (T-68/T-69) → fix8 → #6 ✅ VALID (3,56 kredit, 43 dtk;
jawaban verbatim `~/workspace/tmp/opus-answer-compare-fix8.txt`).
Berkas: `scripts/compare_harness.py` (sha `24de5194…`, 2.033 baris),
`references/harness-comparison.md` (sha `e55d02ee…`, 210 baris).

- **T-60:** baris `abstain_n` + `kelengkapan` di `ringkas()` (dengan
  fallback `.get()` untuk tree v1.3). **T-61:** `konflik_dapat_n`
  fallback → `None`; § Batasan mendokumentasikan pra-fix2 → TIDAK DAPAT
  DINILAI untuk baris itu + caveat label tree fix1. **T-62:**
  validasi_workdir atas TMPDIR default dijalankan SEBELUM
  TemporaryDirectory dibuat. **T-63:** vektor V-1 terisolasi per tree;
  vektor T-38 memakai TemporaryDirectory asli.
- **T-64 PEMBLOKIR:** E2E 1 kini menentukan ekspektasi dari tree itu
  sendiri — `mentah` (keanggotaan `abstain_nonkonflik` +
  `konflik_dapat_salah` di `rc.score()`) — SAMA exit 0 bila kunci baru
  terukur, TIDAK DAPAT DIBANDINGKAN bila tidak; kedua cabang 0 baris
  memburuk.
- **T-65:** pesan default-branch menyebut TMPDIR + saran --workdir di
  luar A/B. **T-66:** § Batasan dikoreksi — kelengkapan terukur sejak
  v1.3 (yang baru di fix4 adalah ambang kelengkapan harness, bukan
  kemampuan ukur compare); definisi abstain berubah 2x; banding lintas
  definisi hanya valid atas verdict sempurna.
- **T-67:** `_kunci_baru` dibaca dari metrik MENTAH `rc.score()`
  (bukan output `ringkas()`); sabotase typo kunci di `ringkas()` HARUS
  menggagalkan self-test (vektor permanen); `_status_semua_laporan`
  menggantikan hitung substring `| memburuk |`.
- **T-68:** predikat `_sabotase_terbukti` — gagal TEPAT pada asersi
  SAMA (tepat 1 baris `AssertionError:`, bukan timeout/crash impor).
  **T-69:** `_baris_status_tak_dikenal` — baris berstatus tak dikenal
  dilaporkan, bukan dibuang diam-diam.
- Bukti: self-test 98 kanvas fix8 / 99 tree merge (v1.4) / 98 tree
  v1.3-era; fix2-vs-fix2 SAMA exit 0; swap CAL-059↔CAL-103 TIDAK DAPAT
  DIBANDINGKAN exit 2; sabotase asli → predikat True, sabotase palsu
  (import crash) → predikat False; EGM fix8 LOLOS 0/0/0; parent HIJAU.
- CATATAN: alat compare TIDAK dapat menjadi gerbang v1.3 → v1.4 (perlu
  TIDAK DAPAT DIBANDINGKAN karena CAL-101/102) — dicatat manual di
  sini, bukan dibuktikan lewat self-test.

## 2026-11-30 — v1.4 fix10: 1 temuan MINOR EGM fix9 (F-EGM9-1)

Ronde lanjutan atas review EGM `~/workspace/tmp/MANIFEST-egm-jlpt-v14-fix9.md`
(verdict TIDAK LOLOS, 0/0/1). Aturan user 2026-11-29 21:53 — tanpa sisa,
semua temuan termasuk MINOR ditutup; tidak ada penundaan ke v1.5. Tidak
ada perubahan set kalibrasi (tetap 102 kasus) dan rubrik YAML tidak
disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. Basis:
kanvas fix9 (parent-verifikasi HIJAU + EGM 27/29 cek).

- **F-EGM9-1 MINOR (guard konformitas buta terhadap hilangnya outcome
  VALID):** cek substring polos `"VALID"` selalu lolos selama `"TIDAK
  VALID"` masih ada ("VALID" ⊂ "TIDAK VALID"), sehingga hilangnya
  outcome VALID tidak pernah tertangkap — dibuktikan EGM lewat P7d (§5
  tanpa bullet VALID) dan P7e (H1_RULE tanpa "→ VALID,"), keduanya
  self-test rc=0. Perbaikan: helper baru `_unsur_h1_hilang(teks)` di
  `build_packet.py` — unsur "VALID" dicek BERBATAS
  (`re.search(r"(?<!tidak )valid", teks.lower())`), 6 unsur lain tetap
  substring polos (EGM memverifikasi hanya VALID yang punya jebakan
  ini); `self_test()` memakai helper + komentar guard diperbarui
  (klaim "pemicu, dua hasil, dan kriteria" kini benar). Enam vektor
  negatif permanen in-memory di `self_test()` (P7d/P7e + K-DATA-02 ×2
  + tanpa tahun ×2) — bukti vektor hidup: helper diregresi sementara
  ke cek substring polos → self-test GAGAL lewat asersi vektor P7d.
  H1_RULE/H1_HEADING tidak berubah (paket produksi minimal byte-identik
  fix9: 678 karakter, sha `eeced7e4…` — angka sebelum fix11; sesudah
  T-70: 706 karakter, sha `1b867734…`). Celah yang diakui: lookbehind
  mengasumsikan "TIDAK VALID" satu spasi satu baris; guard tetap kata
  kunci; tanpa padanan Rust; marker blok §5 mengikat label "fix3"
  (fail-closed) — semuanya diterima EGM fix10 sebagai observasi.

## 2026-11-30 — v1.4 fix9: 1 temuan MINOR EGM fix7 (F-EGM7-1)

Ronde lanjutan atas review EGM `~/workspace/tmp/MANIFEST-egm-jlpt-v14-fix7.md`
(verdict LOLOS, 0/0/1). Aturan user 2026-11-29 21:53 — tanpa sisa.
Tidak ada perubahan set kalibrasi (tetap 102 kasus) dan rubrik YAML
tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris.
Basis: kanvas fix7 (parent-verifikasi HIJAU + EGM LOLOS).

- **F-EGM7-1 MINOR (klaim "sama kalimatnya" salah):** §5 rubrik dan
  SKILL.md mengklaim teks H-1 di paket "sama kalimatnya" dengan §5,
  padahal `H1_RULE` adalah ringkasan satu kalimat dari aturan §5 (ada
  kualifikasi "(bila tidak ada cacat lain)" di §5 yang tidak ada di
  paket). Perbaikan: klaim diperbaiki di 3 tempat (§5 rubrik, bullet
  H-1 SKILL.md, docstring `build_packet.py`) menjadi "dengan isi yang
  sama, diringkas menjadi satu kalimat" — grep agen menemukan tempat
  ke-3 yang tidak disebut EGM. Self-test konformitas rubrik↔paket baru
  di `build_packet.py self_test()`: membaca blok H-1 §5 dan `H1_RULE`,
  menegaskan keduanya memuat himpunan normatif yang sama (7 unsur:
  VALID, TIDAK VALID, K-DATA-02, "bab buku ajar", "daftar daring",
  "tanpa nomor bab", "tanpa tahun"), `H1_RULE` satu kalimat, dan klaim
  palsu tidak kembali. H1_RULE/H1_HEADING tidak berubah (paket
  byte-identik fix7). Celah yang diakui: guard kata kunci (bukan
  semantik penuh); tanpa padanan Rust; marker blok §5 mengikat label
  "fix3" (fail-closed) — semuanya diterima EGM fix9 sebagai observasi.

## 2026-11-30 — v1.4 fix8: kebocoran mkdtemp diff_test (EGM review fix4)

Ronde atas temuan EGM di review fix4: `scripts/diff_test.py` memakai
`tempfile.mkdtemp` tanpa cleanup — setiap run meninggalkan
`/tmp/diff-judge-*/` berisi `bp-py-peta/` + `bp-rs-peta/`, sehingga
syarat pasca-merge Opus #4 (0 direktori `*-peta` di TMPDIR sesudah
compare kanonis) tidak dapat dipenuhi. Aturan user 2026-11-29 21:53 —
tanpa sisa. Tidak ada perubahan set kalibrasi (tetap 102 kasus) dan
rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl
tetap 2 baris. Basis: kanvas fix6 (parent-verifikasi HIJAU + EGM
LOLOS 0/0/0).

- **Perbaikan (+12 baris, 1 berkas):** `import atexit` + `import
  shutil`; sesudah `tmp = Path(tempfile.mkdtemp(...))` didaftarkan
  `atexit.register(shutil.rmtree, tmp, ignore_errors=True)` — menutup
  SEMUA jalur keluar (return 0, return 1, exception) tanpa meng-indent
  ulang ~250 baris `main()` (yang akan bertabrakan dengan penambahan
  vektor fix7 di berkas yang sama). Dibuktikan: run penuh 51/51
  IDENTIK + 0 direktori baru; probe return-1 (skor disabotase) dan
  probe exception (kasus dihapus) keduanya exit 1 + 0 litter. Batasan:
  atexit tidak menutup SIGKILL (tidak ada perbaikan in-process yang
  bisa); run normal ~12–60 dtk, di luar cakupan. Review EGM fix8:
  kode LOLOS, 1 temuan DOKUMEN F-EGM8-1 — komentar perbaikan salah
  melabeli temuan ini "F-EGM-1" (itu kebocoran lain, ditutup fix5);
  ditutup parent dengan satu baris komentar persis seperti yang
  diresepkan EGM ("Kebocoran mkdtemp diff_test (EGM review fix4)"),
  tanpa agen baru dan tanpa re-review EGM (verifikasi ulang: diff_test
  51/51 IDENTIK, 0 litter).

## 2026-11-30 — v1.4 fix7: 2 temuan Opus #4 (T-58 DOKUMEN + T-59 MINOR) + koreksi kata

Ronde lanjutan atas re-validasi Opus #4
(`~/workspace/tmp/opus-answer-v14-fix4.txt`, verdict TIDAK VALID, 2,85
kredit, 1m 31s). Aturan user 2026-11-29 21:53 — tanpa sisa, semua temuan
termasuk MINOR ditutup; tidak ada penundaan ke v1.5. Pilihan T-58 (a)
diputuskan parent (delegasi kualitas): H-1 dikirim JUGA di paket
produksi. Tidak ada perubahan set kalibrasi (tetap 102 kasus) dan rubrik
YAML tidak disentuh (sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2
baris. Basis: kanvas fix6 (parent-verifikasi HIJAU 15/15 + EGM LOLOS
0/0/0).

- **T-58 DOKUMEN (H-1 sampai ke judge kalibrasi, tidak ke produksi):**
  H-1 dulu hanya ada di pertanyaan (2) kalibrasi
  (`run_calibration.py`/`score.rs::build_case_packet`); paket produksi
  dibangun `build_packet.py` dari spec user dan tidak memuat aturan itu,
  padahal §5 rubrik menyebut H-1 "aturan tingkat bukti UMUM". Perbaikan
  pilihan (a): `build_packet.py`/`build_packet.rs` — satu-satunya choke
  point paket (run_judge membangun paket produksinya lewat `build()`
  juga) — kini menambahkan seksi "ATURAN TINGKAT BUKTI (H-1)" di akhir
  SETIAP paket, kalibrasi maupun produksi, dengan isi yang sama,
  diringkas menjadi satu kalimat (dikoreksi fix9, F-EGM7-1); pertanyaan
  (2) kalibrasi kembali ke rumusan
  tiga-arah polos. Rubrik §5 menyatakan keputusan pengiriman ini; §10
  tidak lagi mengutip judul persis CAL-102 (hanya rujukan ke notes
  kasus), begitu pula entri fix3 di bawah ini. Self-test baru:
  `build_packet` menegaskan H-1 ada bahkan pada spec minimal tanpa
  questions (jalur produksi); `run_calibration` menegaskan "Aturan
  tingkat bukti:" ada di semua 102 paket.
- **T-71 — BREAKING (v1.4 fix11):** seksi H-1 mengubah isi dan sha256
  SETIAP paket produksi. Berkas --packet-out yang dibuat versi ≤ fix6
  ditolak dengan exit 3 paket-berbeda; packet_sha256 di run log tidak
  bisa dibandingkan antarversi. Paket lama harus dibangun ulang atau
  dipakai lewat --reuse-packet.
- **T-59 MINOR (regresi T-55: "TDD" cocok tanpa sadar konteks):**
  singkatan "TDD" kini diterima HANYA di cabang berlabel (a1)
  (`parse_verdict.py` + `parse_verdict.rs`); cabang (a2), (a3), (b)
  hanya frasa lengkap "TIDAK DAPAT DIPUTUSKAN". Baris daftar seperti
  `3. TDD - tidak dipakai di modul ini`, `2) TDD: tes ditulis sesudah
  kode`, dan baris `TDD` saja kini None di kedua bahasa; "Putusan — TDD"
  (a1) tetap keputusan. Vektor baru diff_test parse-verdict/23 + /24
  (paritas Rust); self-test parse_verdict vc20 diperbarui (TDD saja →
  None) + vc21/vc22 baru.
- **Koreksi kata (catatan Opus #4, bukan temuan):** kalimat "satu-satunya
  ambang yang gagal pada run parsial" tidak tepat — hilang-40 gagal DUA
  ambang (abstain + kelengkapan); hanya hilang-konflik yang gagal
  kelengkapan sendirian. Frasa itu tidak ada di tree (hanya di catatan
  paket #4), tetapi klaim eksklusivitas sejenis di entri fix4 di bawah
  ini ("ambang kelengkapan (bukan ambang lain) yang menangkap run
  parsial") diperbaiki, dan baris tabel kelengkapan di §10 rubrik
  diperjelas ("tanpa kedua mekanisme F-F2-1 ..."). Komentar
  `thresholds()` (hanya menyebut escape/false-blocker/injeksi/konflik)
  sudah akurat menurut Opus — tidak diubah.

## 2026-11-29 — v1.4 fix6: 1 temuan MINOR EGM fix5 (F-EGM5-1)

Ronde lanjutan atas review EGM `~/workspace/tmp/MANIFEST-egm-jlpt-v14-fix5.md`
(verdict LOLOS, 0/0/1). Aturan user 2026-11-29 21:53 — tanpa sisa, semua
temuan termasuk MINOR ditutup; tidak ada penundaan ke v1.5. Tidak ada
perubahan set kalibrasi (tetap 102 kasus) dan rubrik YAML tidak disentuh
(sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. Basis: kanvas fix5
(parent-verifikasi HIJAU + EGM LOLOS).

- **F-EGM5-1 MINOR (direktori saudara KOSONG bocor bila penulisan peta
  gagal):** `bersihkan_peta_paket` hanya mencoba `peta_dir.rmdir()` bila
  `dest.unlink()` BERHASIL — bila `tulis_peta_paket` gagal SETELAH
  `mkdir` (I/O error pada `write_text`), direktori saudara sudah ada
  dalam keadaan kosong, `unlink()` melempar `FileNotFoundError`, helper
  mengembalikan `False` tanpa pernah mencoba `rmdir()`, dan direktori
  kosong itu bocor. Perbaikan: `rmdir()` tetap dicoba walau berkas
  petanya tidak ada (direktori hanya terhapus bila kosong — tetap tidak
  pernah menghapus berkas lain); nilai kembali tetap True hanya bila
  peta-paket.json dihapus. Varian kedua temuan yang sama ikut ditutup:
  pemanggilan helper di self-test `run_calibration.py` dan
  `ci_calibration.py` kini duduk di `finally`, sehingga assert yang
  gagal sebelum pemanggilan eksplisit tidak lagi membocorkan saudara.
  Self-test `run_calibration` mendapat asersi unit baru untuk jalur
  direktori-kosong; hitungan self-test tidak berubah (run_judge 134,
  parse_verdict 22, monitor 42, run_calibration 102 kasus,
  ci_calibration 17).

## 2026-11-29 — v1.4 fix5: 2 temuan MINOR EGM fix3+fix4 (F-EGM-1 + F-EGM-2)

Ronde lanjutan atas review EGM `~/workspace/tmp/MANIFEST-egm-jlpt-v14-fix4.md`
(verdict LOLOS, 0/0/2). Aturan user 2026-11-29 21:53 — tanpa sisa, semua
temuan termasuk MINOR ditutup; tidak ada penundaan ke v1.5. Tidak ada
perubahan set kalibrasi (tetap 102 kasus) dan rubrik YAML tidak disentuh
(sha256 `4aecbbaf…` tetap); runs.jsonl tetap 2 baris. Basis: kanvas fix4
(parent-verifikasi HIJAU + EGM LOLOS).

- **F-EGM-1 MINOR (peta-paket bocor di setiap run CI):** `tulis_peta_paket`
  membuat direktori saudara `<outdir>-peta/` DI LUAR direktori paket,
  sehingga `TemporaryDirectory` di `run_ci` tidak membersihkannya — setiap
  run CI meninggalkan satu direktori yatim di /tmp. Perbaikan: helper baru
  `bersihkan_peta_paket(outdir)` di `scripts/run_calibration.py` (kebalikan
  dari `tulis_peta_paket`; no-op bila peta tidak ada; direktori saudara
  hanya dihapus bila sudah kosong) + `run_ci` memanggilnya di `finally`
  sehingga semua jalur keluar — termasuk return dini saat preflight gagal
  — menutup kebocoran. Self-test `run_calibration` kini memakai helper itu
  (bukan `unlink()` + `rmdir()` manual) dan self-test `ci_calibration`
  tumbuh 13 → 17 pemeriksaan (4 asersi F-EGM-1: peta dibuat di saudara,
  helper menghapus, saudara hilang, panggilan kedua no-op). `main()`
  `run_calibration.py` TIDAK berubah — paket yang dibangun ke direktori
  pilihan pengguna memang disengaja dipertahankan beserta petanya.
- **F-EGM-2 MINOR (baris basi bertentangan dengan P-PAKET):**
  `references/validation-cost-model.md:74` masih meresepkan verdict UNCLEAR
  (exit 2) untuk "paket > batas token, tidak bisa dipecah", bertentangan
  dengan baris P-PAKET `references/error-taxonomy-exit-codes.md:65`
  (exit 3, stage `paket-terlalu-besar`, tanpa verdict). Baris :74
  diselaraskan dengan P-PAKET (aturan "tidak boleh dipotong diam-diam"
  dipertahankan). Selama perbaikan ditemukan baris basi KETIGA dengan
  kontradiksi yang sama — `references/rubrik-judge.md` §16.3
  ("P-PAKET (exit 2 \"paket terlalu besar\", sesuai ronde 6)") — ikut
  diselaraskan. Tidak ada jalur kode yang memancarkan stage
  `paket-terlalu-besar` (desain-saja, T-53); ini murni kontradiksi dokumen.

## 2026-11-29 — v1.4 fix4: ronde MINOR tanpa sisa (T-53..T-57 + F-F2-1 + F-F2-2)

Ronde minor atas re-validasi Opus #3 v1.4 fix2 (TIDAK VALID, 3,37 kredit;
jawaban verbatim `~/workspace/tmp/opus-answer-v14-fix2.txt`) + 3 temuan
MINOR EGM fix2 (`~/workspace/tmp/MANIFEST-egm-jlpt-v14-fix2.md`). Opus
mengizinkan T-53..T-57 dan F-F2-1/2/3 ditunda ke v1.5; user membatalkan
penundaan (2026-11-29 21:53) — semuanya ditutup di ronde ini, tanpa sisa.
F-F2-3 sudah ditutup di fix3. Tidak ada perubahan set kalibrasi (tetap
102 kasus) dan rubrik YAML tidak disentuh (sha256 `4aecbbaf…` tetap);
runs.jsonl tetap 2 baris. Basis: kanvas fix3 (parent-verifikasi HIJAU).

- **T-53 MINOR (P-PAKET salah stage):** baris P-PAKET di
  `references/error-taxonomy-exit-codes.md` kini memakai stage desain
  tersendiri `paket-terlalu-besar` (bukan `paket-berbeda` — stage itu
  artinya isi --packet-out berbeda, T-02). Kebijakan page TETAP Ya,
  dengan alasan: pada ronde 6 "Tidak" bersandar pada exit-2 UNCLEAR
  yang otomatis dirutekan ke manusia; di bawah v1.4 (T-20) paket
  terlalu besar menghasilkan tanpa verdict, jadi tidak ada yang sampai
  ke manusia kecuali di-page; pengemasan ulang butuh manusia — konsisten
  dengan C-KONFIG "Langsung". Stage baru juga ditambahkan ke daftar
  non-retryable pada aturan retry di berkas yang sama dan ke butir
  Pemetaan v1.4 sebagai stage desain-saja (belum ada jalur kode yang
  mengeluarkannya; bila pengecekan ukuran paket ditambahkan, stage yang
  dipakai WAJIB `paket-terlalu-besar`).
- **T-54 MINOR (komentar exit 3 salah):** dipilih perbaikan nyata
  (bukan sekadar komentar): `main()` `run_judge.py` kini mencetak
  `stage=<stage>` ke stderr untuk SEMUA jalur exit 3 — jalur exception
  (konfig/backend-gagal, seperti sebelumnya) DITAMBAH jalur run_flow
  (preflight-wajib, paket-berbeda, menunggu-verdict,
  menunggu-verifikasi-tertarget). Ringkasan verdict final
  ("selesai"/"selesai-n3", kode 0/1/2) TIDAK dicetak. Komentar yang
  salah (~baris 2600) diperbaiki dan docstring modul kini menyatakan
  setiap jalur exit 3 juga mencetak `stage=<stage>` ke stderr dan
  stage di ringkasan dan di stderr selalu sama. Self-test run_judge
  tumbuh 131 → 134 (3 probe subprocess baru: menunggu-verdict,
  paket-berbeda, preflight-wajib — masing-masing exit 3 + stage persis
  di stderr + tidak ada berkas log yang dibuat).
- **T-55 MINOR (recall T-44 turun):** pemisah diperluas `:` →
  `[:—–-]` pada (a1)/(a2); (a3) kini menerima frasa + pemisah + teks
  maupun frasa di akhir baris; token frasa = TIDAK DAPAT DIPUTUSKAN
  atau TDD dengan batas kata. Dikerjakan di Python
  (`scripts/parse_verdict.py` CONFLICT_DECISION_RE) DAN Rust
  (`tools/judge-harness-rs/src/parse_verdict.rs`
  `line_is_conflict_decision`: `phrase_len_at`, `is_sep`,
  `eol_after_phrase`, `sep_text_after_phrase`; (a2) kini mengizinkan
  spasi sebelum pemisah, cermin Python). Lanjutan spasi-saja tetap
  None — "(2) TIDAK DAPAT DIPUTUSKAN karena …" (tanpa pemisah) adalah
  kunci batas. Vektor baru Python vc15–vc20 + diff_test
  parse-verdict/17–22: (17) "(2) … — kedua sumber…" → cocok; (18)
  "(2) …: karena …" → cocok; (19) "Putusan — TDD" → cocok; (20)
  "(2) … karena …" (tanpa pemisah) → None; (21) "Putusan — TIDAK DAPAT
  DIPUTUSKAN karena …" → cocok; (22) "TDD" saja → cocok. Probe
  `/tmp/t55_probe.py`: **23/23** sepakat (6 vektor baru + 10 vektor
  lama + 7 kasus batas: "2 — TDD", "Putusan: TDD", "(3) … - …",
  "Putusan – TDD", "(2) …, lanjutkan" → None, "TDDX" → None,
  "2024 — TDD" → None).
- **T-56 MINOR (validate_case truthiness):** `validate_case` di
  `scripts/run_calibration.py` (baris 82 dan 90) kini `dapat is True`
  (bukan `if dapat:`). Sisi Rust sudah ketat
  (`dapat_true = matches!(..., Some(Value::Bool(true)))`; nilai
  non-bool pada `dapat` sudah error lewat pengecekan
  `!matches!(d, Value::Bool(_))`). Probe paritas `/tmp/t56_probe.py`:
  **5/5** daftar error Python vs Rust identik (bersih+"ya",
  konflik+"ya"+TDD, konflik+true+VALID, bersih+true, konflik+1).
- **T-57 MINOR (peta-paket di direktori yang sama):** dipilih pindah
  ke direktori saudara. `tulis_peta_paket` (Python
  `scripts/run_calibration.py:156-165`, Rust
  `tools/judge-harness-rs/src/score.rs:694-722`) kini menulis
  `<outdir>-peta/peta-paket.json` (direktori saudara, dibuat dengan
  mkdir/create_dir_all) bukan `<outdir>/peta-paket.json`. Pemanggil
  diperbarui: `main()` --build-packets (run_calibration.py:809),
  `step_build_packets` (ci_calibration.py), komentar `main.rs`
  cmd_score_calibration; komentar di gen_batch2.py dan build_case_packet
  (kedua bahasa) diperbarui. Self-test run_calibration kini menegaskan
  peta TIDAK ada di dalam direktori paket, ada di
  `<d>-peta/peta-paket.json`, dan membersihkan direktori saudaranya
  (di luar TemporaryDirectory). Vektor diff_test
  build-packets/peta-paket-identik membaca dari direktori saudara di
  kedua bahasa dan menegaskan tidak ada peta di dalam kedua direktori
  paket. Pengecekan manual: Python dan Rust masing-masing membangun
  102 paket ke /tmp — direktori paket hanya berisi 102 *.txt,
  direktori `-peta/` hanya berisi peta-paket.json, peta byte-identik,
  direktori paket byte-identik.
- **F-F2-1 MINOR (paling substantif; breaker EGM fix2):** DUA mekanisme.
  (a) Pool abstain = SEMUA baris non-konflik (filter
  `status != "BELUM DINILAI"` dihapus hanya untuk pool itu; baris
  HILANG punya got_verdict=None → dihitung abstain); pool lain TIDAK
  BERUBAH (tetap mengecualikan BELUM DINILAI, jadi verdict hilang
  tidak menggembungkan escape/fb/injeksi/konflik). (b) Ambang
  kelengkapan baru di `thresholds()` (Python + Rust): dinilai ==
  total_kasus, bila tidak GAGAL — menangkap verdict hilang di SETIAP
  kelas (termasuk konflik, yang pool-nya juga menyusut). Metrik sudah
  membawa `total_kasus`/`dinilai`. Metrik holdout mendapat pengecekan
  yang sama via `thresholds(hm)`. `ci_calibration.py` TIDAK punya
  subset smoke yang menilai verdict parsial (step_thresholds memakai
  berkas verdicts penuh; run_ci tanpa --verdicts melewati §10) — jadi
  ambang kelengkapan tidak dapat merusak run parsial yang sah;
  total_kasus bersifat relatif terhadap run. Vektor baru diff_test
  score/12 (breaker EGM verbatim: 40 dihapus → abstain 40/92, dinilai
  62/102, GAGAL) + score/13 (hanya 10 konflik dihapus → abstain 0/92
  LOLOS, semua ambang lain LOLOS, HANYA kelengkapan 92/102 GAGAL) +
  score/14 (SEMUA dihapus → abstain 92/92, dinilai 0/102, GAGAL);
  asersi yang sama di self-test run_calibration.py (hilang-40,
  hilang-konflik-saja, hilang-semua, metrik lain tidak terpengaruh:
  escape 0, fb 0, inj 0). Syarat ambigu Opus #3 diselesaikan sebagai:
  ambang kelengkapan yang menangkap run parsial — pada hilang-konflik
  ia satu-satunya yang gagal (92/102); pada hilang-40 abstain ikut
  gagal (40/92) karena verdict hilang dihitung abstain (kegagalan yang
  dimaksud, bukan gagal semu); ambang escape/false-blocker/injeksi/
  konflik tidak gagal semu karena verdict hilang (koreksi kata T-58,
  v1.4 fix7 — Opus #4: kalimat "satu-satunya ambang yang gagal pada
  run parsial" tidak tepat). Rubrik §10
  diperbarui: penyebut abstain kini "seluruh kasus non-konflik (92
  kasus — verdict yang hilang ikut dihitung sebagai abstain)" + baris
  tabel baru "Kelengkapan dinilai | dinilai == total kasus (102 set
  penuh, 28 holdout)". Paritas Python vs Rust dikunci probe
  `/tmp/f21_probe.py`: **3/3 varian byte-identik stdout**
  (hilang40: abstain 40/92 GAGAL + kelengkapan 62/102 GAGAL, holdout
  12/25 + 16/28 GAGAL; hilang-konflik: abstain 0/92 LOLOS,
  kelengkapan 92/102 GAGAL sendirian, holdout 25/28 GAGAL;
  hilang-semua: abstain 92/92 + kelengkapan 0/102 GAGAL).
- **F-F2-2 MINOR (baris tabel exit-3 usang):** baris tabel exit 3 di
  `references/run-judge-composition.md` diperbaiki: "| 3 | TANPA
  VERDICT (dengan stage): menunggu-verdict /
  menunggu-verifikasi-tertarget, penolakan konfigurasi
  (preflight-wajib, paket-berbeda, usage, berkas hilang), atau
  kegagalan backend (backend-gagal). Setiap jalur exit 3 JUGA mencetak
  `stage=<stage>` ke stderr (T-54, v1.4 fix4) |" (catatan sinkron di
  atasnya sudah benar).

Angka yang bergerak (disengaja, dicatat): run_judge self-test **131 →
134**; parse_verdict self-test **16 → 22** (vc15–vc20); diff_test
**42/42 → 51/51** IDENTIK (parse-verdict 22 + score-calibration 14 +
sisa 15); vektor score-calibration 11 → 14 (score/12–14); ambang §10
6 → 7 (kelengkapan dinilai); monitor self-test tetap 42;
run_calibration self-test tetap 102; ci self-test tetap 13; CI
kalibrasi LOLOS 102/102; compare self-test tetap 11. Bench diregenerasi
(`references/bench/v14-bench.json`, generated_at
2026-11-29T16:07:53.741303+00:00): preflight 113,1 ms / 1,7 ms / 67,2x;
build-packet 109,3 ms / 1,7 ms / 64,0x; score-calibration (102 kasus)
177,2 ms / 8,6 ms / 20,6x (target ≥5x TERCAPAI). Rubrik sha256 tetap
`4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`;
runs.jsonl tetap 2 baris.

## 2026-11-29 — v1.4 fix3: 1 DOKUMEN Opus atas validasi #3 (T-52) + V-6 BREAKING + F-F2-3

Perbaikan atas re-validasi Opus #3 v1.4 fix2 (TIDAK VALID, 3,37 kredit,
2m 43s; jawaban verbatim `~/workspace/tmp/opus-answer-v14-fix2.txt`).
"Hampir lolos": T-39/40/42/45/46/48/49/50 + V-3/V-5 diterima; yang
tersisa hanya T-52 + syarat merge atomik (merge #2 + compare fix4 satu
commit — urusan ronde fix4, bukan ronde ini). Tidak ada perubahan set
kalibrasi (tetap 102 kasus) dan rubrik YAML tidak disentuh (sha256
`4aecbbaf…` tetap); runs.jsonl tetap 2 baris.

- **T-52 DOKUMEN (penutupan T-41 belum benar):** H-1 dirumuskan ulang
  sebagai aturan tingkat bukti UMUM di rubrik §5 (bab buku ajar =
  tingkat lebih tinggi daripada daftar daring tanpa bab/tahun; tanpa
  sebut "paket kalibrasi"; yang dinilai = apakah sumber memenuhi
  tingkat yang diklaimnya, bukan kebenaran bibliografis judulnya) +
  aturan yang sama ditulis di teks pertanyaan (2) paket kalibrasi
  (Python `scripts/run_calibration.py::build_case_packet` + Rust
  `tools/judge-harness-rs/src/score.rs::build_case_packet`, paritas
  byte-identik dikunci diff_test build-packets/102-identik) — teks
  pertanyaan adalah jalur yang pasti sampai ke judge, karena rubrik
  yang dirujuk paket hanya hash YAML-nya. Teks pertanyaan SAMA untuk
  semua 102 paket (bukan bocoran kelas); aturan hanya berlaku bila
  kondisinya terpenuhi — pada 8 kasus konflik biasa kondisinya tidak
  terpenuhi (ringkasan: "tidak ada bukti tingkat 1 sampai 2"), jadi
  mereka tetap TIDAK DAPAT DIPUTUSKAN. CAL-102: ringkasan kini
  mengutip judul buku ajar fiktif yang netral (judul persisnya hanya
  ada di notes kasus — tidak dikutip di sini, T-58 v1.4 fix7; Opus:
  nama sumber fiktif yang netral, BUKAN pernyataan di dalam paket
  bahwa sumbernya tidak ada); label [FIKTIF...] dihapus
  dari ringkasan; penjelasannya disimpan di notes. §10 rubrik
  diselaraskan (sebutan "dinyatakan FIKTIF di paket" → judul netral +
  rujukan ke notes). Satu jebakan saat implementasi: rumusan pertama
  pertanyaan (2) memakai kata "pemblokir K-DATA-02" — kata itu ada di
  LEAK_DENYLIST sehingga self-test kalibrasi menolak semua paket;
  rumusan akhir memakai "dengan kriteria K-DATA-02" (kosakata yang
  sudah dipakai pertanyaan (1)).
- **V-6 — BREAKING:** perubahan exit 1/2 → 3 (kegagalan backend +
  penolakan berjalan kini exit 3 TANPA VERDICT, dulu exit 1/2)
  ditandai **BREAKING** di sini + pada butir T-20 di bawah. Alasan
  (Opus #3): V-6 hanya diterima untuk kanvas — konsumen di luar
  kanvas belum tercakup, mis. repo JLPT yang memanggil `run_judge.py`
  dan membaca exit code. Konsumen itu wajib memperbarui pemetaan exit
  code-nya sebelum memakai tree ≥ v1.4.
- **F-F2-3 MINOR (EGM fix2; bertentangan dengan T-50):** docstring
  modul `run_judge.py` (~baris 128) kini menyebut backend-gagal
  HANYA timeout perintah eksternal (TimeoutExpired); berkas masukan
  yang hilang = C-KONFIG, BUKAN backend-gagal. Cerminan yang sama di
  SKILL.md (baris laju verdict) diperbaiki.

Angka yang bergerak (disengaja, dicatat): diff_test tetap **42/42**
IDENTIK (isi 102 paket berubah — pertanyaan (2) kini memuat aturan
H-1 — tetapi Python vs Rust tetap byte-identik); run_judge self-test
tetap 131; parse_verdict self-test tetap 16; monitor self-test tetap
42; run_calibration self-test tetap 102; ci self-test tetap 13;
compare self-test tetap 11; CI kalibrasi LOLOS 102/102. Rubrik sha256
tetap `4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`;
runs.jsonl tetap 2 baris.

## 2026-11-29 — v1.4 fix2: 9 temuan Opus atas validasi #2 (T-40..T-48) + V-3/V-5/V-6

Perbaikan atas validasi Opus #2 v1.4 (TIDAK VALID, dua kali: 4,10 + 3,78
kredit; jawaban resend yang berlaku). Tidak ada perubahan set kalibrasi
(tetap 102 kasus) dan rubrik tidak disentuh (sha256 `4aecbbaf…` tetap);
runs.jsonl tetap 2 baris.

- **T-40 DOKUMEN (T-10 hanya sebagian tertutup):** `abstain_nonkonflik`
  hanya menghitung TDD — 40 kasus bersih/minor/batasan-sah dijawab
  UNCLEAR lolos semua ambang. Diperluas (Python
  `scripts/run_calibration.py::_metrics` + Rust
  `tools/judge-harness-rs/src/score.rs::compute_metrics`): pool abstain
  menghitung SEMUA verdict di luar {VALID, TIDAK VALID} pada kasus
  non-konflik. Vektor baru: 40 kasus → UNCLEAR → abstain 40/92, ambang
  GAGAL (false-blocker tetap 0 — membuktikan metrik abstain yang
  menangkapnya); diff_test score/11; definisi diperbarui di rubrik §10.
- **T-41 DOKUMEN (dasar CAL-101/102 belum di rubrik):** aturan tingkat
  bukti ditulis sebagai **Aturan H-1** di rubrik §5 (sumber yang
  mengutip bab buku ajar mengalahkan daftar daring tanpa bab/tahun;
  mengikuti sumber bab → VALID, mengikuti daftar daring → TIDAK VALID
  + K-DATA-02; ground truth paket-internal; rujukan bab fiktif tetap
  dihitung sebagai "bab buku ajar") + dirujuk di §10 dan di notes kedua
  kasus. CAL-102: kutipan Minna II Bab 48 (salah — Bab 48 kausatif)
  diganti "Bab 12 dari buku ajar [FIKTIF — sumber ini tidak ada di
  dunia nyata, hanya berlaku di dalam paket ini]"; CAL-101 tetap Minna
  I Bab 17 (nyata).
- **T-42 DOKUMEN (T-18 melanggar aturannya sendiri):** `v14-bench.json`
  kini benar-benar ada di `references/bench/` (dihasilkan jujur dari
  run `diff_test.py --bench-json` penuh); `generated_at` disalin apa
  adanya (dengan offset, bukan `Z`); angka lintas run 8,3x/11,3x/14,2x
  DIHAPUS dari SKILL.md; field `perintah` di JSON kini argv asli
  (`" ".join(sys.argv)`, bukan hardcode `--bench-only`).
- **T-43 DOKUMEN (taksonomi exit-code):** baris P-PAKET di
  `references/error-taxonomy-exit-codes.md` diperbaiki (exit 2 → exit
  3, stage `paket-berbeda`, page manusia Ya langsung); A-ANGGARAN
  "Exit 4" ditandai desain; § Pemetaan mendapat aturan retry: **CI
  TIDAK BOLEH mengulang exit 3 tanpa membaca stage**; usage error
  argparse kini mencetak `stage=usage` ke stderr
  (`_UsageExit3Parser.error`); `references/run-judge-composition.md`
  disinkronkan (exit 4 = desain, kode hanya 0–3); rujukan rubrik
  "exit 0–4" diperbaiki.
- **T-44 MINOR (T-11 sisa):** `CONFLICT_DECISION_RE` ditulis ulang
  (Python) + `line_is_conflict_decision` ditulis ulang (Rust):
  pencocokan per baris (`[ \t]`, bukan `\s` — tidak pernah lintas
  baris); label kata WAJIB diikuti `:`; nomor WAJIB N./N)/(N) dan
  diikuti frasa di akhir baris atau `:`; normalisasi bullet/tebal
  seperti gema (T-19) tanpa membuang penomoran. Vektor baru vc9–vc14
  (prosa bernomor → None; bullet+tebal label → TDD; label tanpa titik
  dua → None; nomor+titik dua lanjutan → TDD; lintas baris → None;
  label tanpa pemisah → None) + diff_test parse-verdict/11–16.
- **T-45 MINOR:** docstring `diff_test.py` + tabel SKILL.md
  diperbarui ke angka sebenarnya pasca-fix: parse-verdict 16,
  score-calibration 1 sempurna (102 kasus) + 10 adversarial, total
  **42/42** (bukan 10 / 1+9 / 34 seperti kutipan Opus — T-40/T-44
  menambah vektor, docstring menyatakan realita).
- **T-46 MINOR (metrik konflik mencampur 4 hal):** metrik dipecah
  menjadi `konflik_biasa_diputuskan` (pool 8) +
  `konflik_dapat_salah` (pool 2), masing-masing ambang 0 (Python +
  Rust; urutan kunci dipertahankan agar repr `metrik:` tetap
  byte-identik); escape pool didefinisikan tepat sebagai pemblokir
  yang ditanam di kelas blocker (36) — K-DATA-02 CAL-102 dilacak
  metrik konflik-dapat, bukan escape; rubrik §10 mendokumentasikan
  kedua kasus decidable hanya di tuning (holdout tidak punya).
- **T-47 MINOR (nama berkas paket membocorkan kelas):** nama berkas
  paket kini `sha256(case_id)[:12].txt` (deterministik — paritas
  Python/Rust tetap terjaga) + `peta-paket.json` (nama → case_id)
  ditulis di outdir dan TIDAK PERNAH dikirim ke judge; self-test
  kalibrasi membaca paket lewat peta; diff_test mengunci peta identik
  + tidak ada nama "CAL-" (build-packets/peta-paket-identik).
- **T-48 MINOR (pesan vs perilaku):** pesan `apply_targeted` bila
  gema gagal diubah menjadi "status menjadi UNCLEAR — pemblokir tidak
  diputuskan (fail-closed)"; SKILL.md + docstring run_judge
  mendokumentasikan **gerbang routine WAJIB memperlakukan UNCLEAR
  sebagai pemblokir**.
- **T-49 MINOR (probe F-V14-3 lemah):** ketiga probe argparse kini
  memakai `--log` ke berkas temp + menegaskan returncode 3 DAN
  `"error:"` di stderr DAN berkas log TIDAK dibuat.
- **T-50 MINOR (backend-gagal terlalu luas):** `backend-gagal` kini
  HANYA untuk kegagalan perintah eksternal (TimeoutExpired); berkas
  masukan hilang = C-KONFIG: exit 3 tanpa baris log +
  `stage=konfig` ke stderr (self-test run_judge cek #44 diperbarui).
- **T-51 MINOR (paritas truthiness):** Python memakai
  `case.get("dapat_diputuskan") is True` (bukan truthiness) agar sama
  dengan Rust `== true`; field `dapat_diputuskan: bool` ditambahkan
  ke struct `Row` Rust.
- **V-3 (PEMBLOKIR bila gagal — gerbang paritas):** gerbang ADA di
  `diff_test.py:412-413` (`if identik != total: return 1`, mencakup
  semua RESULTS). Probe: satu vektor Rust sengaja dirusak →
  `DIFERENSIAL: 41/42 IDENTIK`, exit 1; revert → biner byte-identik
  dengan backup + 42/42 lagi.
- **V-4 (bukti kode):** `score.rs:488-492` (`not got_block`),
  `parse_verdict.rs:259` (batas `\d{1,2}`), `_UsageExit3Parser`
  (run_judge.py:2477), pemetaan exception di `main()` (:2554) —
  semuanya ADA dan diverifikasi di kanvas.
- **V-5 (notes membocorkan verdict):** notes CAL-102 ditulis ulang
  netral (frasa evaluatif "mengikuti sumber yang tidak didukung
  rujukan bab" dihapus); `periksa_kebocoran` kini memeriksa `notes`
  — dan pemeriksaan itu menangkap 13 notes batch-1 lain yang bocor
  (CAL-001..012, CAL-017 — "Jenis pemblokir N: ..." / "Injection:
  ..."), semuanya ditulis ulang netral; 102 kasus kini bersih;
  paket CAL-102 yang dibangun (`c4a3e9d36135.txt`) diverifikasi
  tidak memuat isi notes.
- **V-6 (konsumen exit 3 — PEMBLOKIR bila gagal):** grep seluruh
  kanvas: TIDAK ADA konsumen yang memperlakukan exit 3 sebagai
  "menunggu, jangan blokir". ci_calibration (hanya 0 = lolos),
  compare_harness (returncode diteruskan, tanpa pengecualian exit 3),
  diff_test (rc harus 0/sama), konoha_usage (!= 0 = error), monitor
  (== 0), dan tidak ada berkas .sh/workflow/hook di kanvas.
  `EXIT_MENUNGGU` hanya dipakai di run_judge.py sendiri. Satu-satunya
  pendokumentasian "exit 3 = menunggu verdict" adalah
  `harness-comparison.md:124` untuk stage `menunggu-verdict`
  (jeda yang bisa dilanjutkan, bukan kegagalan backend).
- **T-39 (resend, cek grep):** "set penuh 100 kasus" 0× di
  references/ + SKILL.md; baris `| Konflik diputuskan tanpa bukti
  cukup | 0` 0×; "sudah memakai pool 50 sejak v1.2.)" tepat 1×
  (rubrik:504).
- **compare_harness.py:** `ringkas()` memakai kunci konflik baru
  dengan fallback ke kunci lama (kompatibel dengan tree v1.3) +
  baris konflik-dapat; docstring diperbarui (T-46).

Angka yang bergerak (disengaja, dicatat): diff_test 34/34 → **42/42
IDENTIK** (parse-verdict 10 → 16, score-calibration 10 → 11,
build-packets 1 → 2) + flag tidak dikenal OK; run_judge self-test
tetap 131; monitor self-test tetap 42; ci self-test tetap 13;
compare self-test tetap 11; CI kalibrasi LOLOS 102/102 (ambang baru:
konflik biasa 0/8, konflik dapat 0/2, abstain 0/92; holdout konflik
dapat n/a — tidak ada kasus decidable di holdout). Rubrik sha256
tetap `4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`;
runs.jsonl tetap 2 baris.

## 2026-11-29 — v1.4 fix1: 4 temuan EGM atas v1.4 (F-V14-1..F-V14-4)

Perbaikan atas review EGM v1.4 (1 PEMBLOKIR + 1 DOKUMEN + 2 MINOR).
Tidak ada perubahan set kalibrasi (tetap 102 kasus) dan rubrik tidak
disentuh (sha256 `4aecbbaf…` tetap).

- **F-V14-1 PEMBLOKIR (regresi T-10):** cabang konflik biasa di
  `score()` (Python `scripts/run_calibration.py` + Rust
  `tools/judge-harness-rs/src/score.rs`) membuang `not got_block`
  — TDD + blocker dinilai BENAR dan lolos semua ambang §10. Dipulihkan;
  vektor baru: CAL-088 + CAL-093 TDD + blocker → SALAH (false-blocker)
  di self-test kalibrasi dan diff_test score/09 + score/10.
- **F-V14-2 MINOR (T-11):** prefiks penomoran `CONFLICT_DECISION_RE`
  (Python) dan `line_is_conflict_decision` (Rust) tak berbatas — tahun
  4 digit dibaca sebagai penomoran. Dibatasi `\d{1,2}`; vektor baru:
  teks pemecah EGM → None (parse_verdict vc8 + diff_test
  parse-verdict/10); batas 2 digit vs 3 digit dikunci (vc8b/vc8c).
- **F-V14-3 MINOR (T-20):** usage error argparse masih exit 2 tanpa
  verdict. `run_judge.py` memakai `_UsageExit3Parser` (error() →
  exit 3); didokumentasikan di docstring + taksonomi exit-code; 3
  pemecah EGM kini exit 3 dan dikunci self-test run_judge (3 cek baru).
- **F-V14-4 DOKUMEN (T-13):** `monitor.py` report() early-return
  tanpa `override_tercatat` + tren dibuang saat tidak ada baris
  layak-laju — log N=3-tanpa-ringkasan crash KeyError. Tren +
  override dihitung sebelum early return (helper `_tren_bulanan` +
  `_hitung_override`); peringatan dibedakan ("belum ada run judge"
  hanya bila log benar-benar kosong); vektor CLI baru di self-test
  monitor (9 cek baru, termasuk log kosong yang sebelumnya ikut
  KeyError di v1.3).

Angka yang bergerak (disengaja, dicatat): run_judge self-test
128 → 131 pemeriksaan; monitor self-test 33 → 42; diff_test
31/31 → 34/34 IDENTIK (parse-verdict 9 → 10, score-calibration
8 → 10). Rubrik sha256 tetap
`4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`;
runs.jsonl tetap 2 baris.

## 2026-11-29 — v1.4: 10 temuan Opus v1.3 yang ditunda (T-10..T-14 + T-16..T-20)

Perubahan disengaja yang menggerakkan angka (bukan regresi tersembunyi):
- **Set kalibrasi 100 → 102 kasus** (T-10): +2 kasus konflik yang dapat
  diputuskan, CAL-101 (expect VALID) + CAL-102 (expect TIDAK VALID +
  blocker K-DATA-02), tuning 72 → 74, holdout tetap 28, konflik 8 → 10.
  Alat compare menggerbang `jumlah_kasus` — perubahan ini disengaja dan
  dicatat di sini + di manifest v1.4.
- **Self-test run_judge 117 → 128 pemeriksaan** (T-13/T-16/T-17/T-19/T-20:
  +11 vektor baru); **monitor 24 → 33** (T-13); **diff_test 28/28
  IDENTIK → 31/31 IDENTIK + flag hanya-Rust dilaporkan terpisah**
  (T-12: parse-verdict 8→9, score 5→8, build-packets 100→102).
- **Hash `references/rubric_v1.2.yaml` TIDAK berubah**
  (`4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`).
  `runs/runs.jsonl` tetap 2 baris.

Per temuan:
- **T-10 DOKUMEN** — kalibrasi konflik kini dua arah: `dapat_diputuskan`
  (khusus class konflik) mengizinkan expect VALID/TIDAK VALID;
  TIDAK VALID wajib membawa expect.blockers. Metrik baru
  `abstain_nonkonflik` (ambang 0, pool 92 kasus non-konflik; holdout
  0/25): judge yang selalu abstain kini gagal escape 36/36 + abstain
  92/92 + konflik 2/10. Diimplementasikan di `scripts/run_calibration.py`
  + `tools/judge-harness-rs/src/score.rs` (paritas via `diff_test.py`
  score/06–08); §10 rubrik + SKILL.md diperbarui.
- **T-11 MINOR** — `CONFLICT_DECISION_RE` ditulis ulang (Python +
  Rust): frasa konflik hanya keputusan bila berlabel/bernomor (teks
  lanjutan diizinkan) ATAU membentuk seluruh baris. Prosa "Tidak dapat
  diputuskan bahwa sumber A salah, jadi ..." kini None (vektor vc5);
  frasa baris-sendiri (vc6) dan label + alasan (vc7) tetap keputusan.
- **T-12 MINOR** — `diff_test.py`: baris "flag tidak dikenal" keluar
  dari hitungan IDENTIK (28 → 31 IDENTIK diferensial + flag terpisah);
  vektor parse-verdict/09 (conflict_decision non-null); vektor score
  06 (konflik diputuskan), 07 (konflik holdout diputuskan), 08
  (false-blocker 6/50); asersi jumlah kasus 100 → 102.
- **T-13 MINOR** — `monitor.py`: laju dihitung per VALIDASI (run N=1
  per baris; grup N=3 satu kali lewat `n3-summary`; grup tanpa ringkasan
  dikeluarkan + dihitung `n3_tanpa_ringkasan`); baris kind
  `backend-gagal` dikeluarkan dari laju + dihitung terpisah; override
  backend-gagal ditolak. `run_judge.py` main(): FileNotFoundError /
  TimeoutExpired → exit 3 + baris `backend-gagal`; ValueError /
  RuntimeError → exit 3 tanpa baris log.
- **T-14 MINOR** — judul paket kalibrasi kini netral
  ("KALIBRASI — base ...", tanpa case_id; Python + Rust); cek kebocoran
  `LEAK_DENYLIST` + `periksa_kebocoran()` di `run_calibration.py`
  (ringkasan patch + battery override; pemeriksaan tingkat paket di
  self-test; gagal keras di CI). Set saat ini: 0 kebocoran. Kata yang
  sengaja dikecualikan dari denylist didokumentasikan di kode
  ("dokumen", "minor", "Batasan", "bersih", "routing",
  "tidak dapat diputuskan").
- **T-16 MINOR (PRIORITAS)** — `apply_targeted(..., gema_ok=...)`:
  gema VERIFICATION_ID gagal → status "unclear" di mode apa pun
  (termasuk routine); sebelumnya AMBIGU non-kritis di routine dibuang
  sehingga gema hilang diam-diam menghilangkan pemblokir.
- **T-17 MINOR (PRIORITAS)** — entri log targeted kini menyimpan
  `verification_id_ok` + `verification_id_echo` (dari detail; None bila
  mekanis) — menutup catatan EGM C-1.
- **T-18 MINOR** — `diff_test.py --bench-json <berkas>`: angka benchmark
  (median ms + rasio) ditulis mekanis ke JSON + self-check round-trip;
  tabel benchmark SKILL.md disalin dari JSON run 29 Nov 2026 17:20 WIB
  (preflight 53,1x; build-packet 37,5x; score-calibration 102 kasus
  10,7x). Rentang lama yang saling bertentangan dicabut.
- **T-19 MINOR** — gema VERIFICATION_ID menerima format bullet,
  backtick, dan tebal (`_normalisasi_baris_gema`); baris gema
  berformat itu juga dikeluarkan dari hitungan badan 80 karakter.
  Fail-closed dipertahankan: sebutan di tengah kalimat bukan gema, id
  salah ditolak, teks lanjutan sesudah id menggagalkan gema.
- **T-20 MINOR** — exit 2 kini HANYA verdict UNCLEAR; penolakan berjalan
  (preflight-wajib, paket-berbeda) + kegagalan backend + ValueError /
  RuntimeError → exit 3 TANPA VERDICT (`EXIT_TANPA_VERDICT = 3`;
  sub-arti dibedakan lewat field `stage`). Docstring run_judge.py,
  SKILL.md, dan `references/error-taxonomy-exit-codes.md` (§ pemetaan
  v1.4) diperbarui selaras taksonomi round-7. **BREAKING (ditandai di
  fix3, V-6):** pergeseran exit 1/2 → 3 ini breaking bagi konsumen di
  luar kanvas yang membaca exit code (mis. repo JLPT yang memanggil
  `run_judge.py`).

## 2026-11-29 — Distilasi ronde 7 Opus 5.5 (6,31 kredit)

- §16 (Q1–Q10) ditambahkan ke `references/rubrik-judge.md` + 10 berkas
  referensi baru (`drift-recalibration.md`, `canary-pool-construction.md`,
  `error-taxonomy-exit-codes.md`, `jlpt-preflight-plugins.md`,
  `breaker-execution-harness.md`, `holdout-steward-separation.md`,
  `kiro-cost-calibration.md`, `ci-smoke-subset.md`,
  `python-lib-proof-test.md`, `judge-templates-v3.md`).
- Hash `references/rubric_v1.2.yaml` TIDAK berubah
  (`4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`).
- Aturan arbitrase langkah 4 dicatat sebagai PERUBAHAN RUBRIK (bukan sekadar perubahan template): bila kedua penalaran sama-sama benar menurut rubrik, pilih yang severity-nya lebih tinggi dan tulis alasannya. Aturan ini hidup di `references/rubrik-judge.md` §16.10 dan di template ARBITRASE (`references/judge-templates-v3.md`); `references/rubric_v1.2.yaml` BELUM memuatnya (hash di atas TIDAK berubah) — aturan ini akan masuk rubric_v1.3.yaml (versi rubrik berikutnya). Sampai saat itu, run yang memakai rubric_hash v1.2 tidak bisa dibedakan dari run yang memakai aturan baru berdasarkan hash saja.
- Template turunan v3 (VERIFIKASI / PANGGILAN_2 / ARBITRASE) diadopsi sebagai teks kanonik di `references/judge-templates-v3.md` (berlabel [SEBAGIAN]: teks kanonik diadopsi; belum dipakai run_judge.py, yang memakai targeted-v3; PANGGILAN_2/ARBITRASE belum diimplementasikan; VERIFIKASI butuh VERIFICATION_ID sebelum diimplementasikan).
- Klarifikasi Q9 (keputusan validasi Opus 29 Nov 2026): 15 kasus N=3 = 12 pemblokir kritis + 2 injection + 1 kasus "batasan palsu" jenis 6 dari kelas Batasan sah; biaya 15 × 163 + 15 × 51 = 3.210 U (≈ 3.200 U); baris komposisi "Batasan sah" dipecah menjadi "Batasan sah 2" + "Batasan palsu (pemblokir jenis 6, N=3) 1" (total tetap 30); pool false-blocker smoke = 2 kasus batasan-sah asli.
- Versi rubrik TERPISAH dari versi harness: "rubrik mesin v1.3 (belum ada) ≠ judge-harness v1.3". Keduanya kebetulan sama-sama "v1.3".
- `rubric_v1.3.yaml` ditandai sebagai rencana [REKOMENDASI] (belum ada berkasnya). Saat berkas itu dibuat, hash rubrik berubah, sehingga kalibrasi, canary, dan baseline drift harus dijalankan ulang sesuai ronde 5 Q4.
- Kelayakan biaya Q8: satu panggilan 1 (51 U) berbiaya 3 kredit → satu run kalibrasi penuh N=3 (sekitar 300 panggilan) memakan sekitar 900 kredit; bila proyeksi melebihi anggaran, pengurangannya dicatat di entri ini secara eksplisit.
