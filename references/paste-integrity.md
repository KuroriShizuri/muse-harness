# Integritas tempelan (paste integrity) — §17.1

Distilasi Q1 ronde 8 (Opus 5.5, 29 Nov 2026, jawaban 4,75 kredit, sesi
1801b364). Status: [SEBAGIAN] — pemeriksaan kutipan atas paket sudah
[ADA] untuk rujukan fiktif; gema VERIFICATION_ID sudah [ADA] dan dipakai
ulang sebagai pola; sentinel, manifest, klasifikasi KORUPSI_TEMPELAN,
dan sanggah mekanis: [REKOMENDASI] Opus yang kini diimplementasikan di
`scripts/build_packet.py` + `scripts/run_judge.py` (lihat §17.1).

## Masalah (K-1): aku percaya tempelan — 5 korupsi dalam 1 hari

Bukti (introspeksi 29 Nov 2026, dari sesi kerja hari itu sendiri):

- B1: ", kaiwa N3" hilang dari tempelan → Opus tuduh golden kontradiksi
  (GUGUR).
- P1: baris log "SAMA 19.2=19.2" berubah jadi "MCP=25.6 CLI=19.2" di
  tempelan → Opus tuduh P1 pemblokir (GUGUR).
- P2: ok-tenin-006 "berubah diam-diam" + 5 konflik stem↔subType — tidak
  ada di berkas (GUGUR).
- Item (c): nilai hilang saat tempel.
- T-31: baris `hb.get("jumlah_berkas_references"))` lenyap antar-chunk →
  Opus tuduh T-28.
- T-25: tempelan fix1 menunjukkan 3 pemisah padahal berkas fix1 sudah 5
  (grep fix1: drift:37, error-taxonomy:24, jlpt-preflight:14). Koreksi
  Opus ronde 8 atas bukti ini: atribusi T-25 kini diterima — grep atas
  fix1 menunjukkan 5 pemisah. Artinya temuan T-25 berasal dari tempelan
  yang korup, bukan dari berkas. Opus: "Saya salah karena tidak meminta
  bukti berkas sebelum menulis temuan itu."

Dampak: Opus menilai berkas yang TIDAK PERNAH ADA. Dua ronde validasi
(v2.0.3 #1, compare) hangus sebagian karena ini. Antidot lama (log
mentah di paket + baris RINGKASAN ganda + sha256/git diff, T-31) reaktif
dan manual — tiap paket harus diingat untuk menerapkannya.

## Batasan desain (Opus Q1, verbatim maknanya)

LLM tidak bisa menghitung sha256 atau menghitung baris dengan andal.
Karena itu, checksum per seksi hanya berguna untuk harness. Kalau judge
diminta "menggemakan checksum", ia akan menyalin angka dari teks, dan
itu tidak membuktikan apa pun soal integritas tempelan. Dua deteksi yang
andal: sentinel yang hanya perlu disalin judge, dan pemeriksaan kutipan
secara mekanis setelah verdict diterima. Perbaikan struktural yang
paling efektif adalah menghilangkan langkah tempel, misalnya lewat
lampiran berkas atau otomatisasi backend; sampai saat itu, pakai
protokol ini.

## (a) Format paket yang memeriksa dirinya sendiri

Implementasi: `scripts/build_packet.py` (`build_with_manifest`,
`insert_sentinels`, `tulis_manifest`; opt-in lewat spec
`"sentinels": true` atau flag `--sentinels`).

- Header: `=== PAKET {paket_id} | build {build_sha} | seksi 7 | chunk 1/3 ===`
- Sentinel: `@@S0001 k7q@@`, `@@S0002 m2x@@` — satu setiap 40 baris
  non-kosong, ditambah di awal/akhir tiap seksi dan chunk.
- Footer: `=== AKHIR CHUNK 1/3 | sentinel terakhir S0014 ===`
- Setiap sentinel memuat nomor urut dan 3 karakter acak; nilainya dari
  HMAC atas blok 40 baris sebelumnya, kunci = `build_sha`. (Di
  implementasi: 3 karakter heksa pertama HMAC-SHA256 atas blok baris
  sejak sentinel sebelumnya — blok di batas seksi boleh kurang dari 40
  baris; `build_sha` = sha256 paket SEBELUM sentinel disisipkan.
  `paket_id` default `pkt-<8 heksa sha paket mentah>`.)
- Harness menyimpan `packet_manifest.json` di samping paket: daftar
  sentinel, sha256 per seksi, jumlah baris per blok, daftar baris kritis
  (baris yang memuat angka, pemisah tabel, baris ringkasan runner, dan
  sisi +/- dari diff).
- Judge wajib membuka output dengan
  `GEMA_SENTINEL: S0001 k7q, S0002 m2x, ..., S0041 p9a`.
- `run_judge.py` membandingkan gema dengan manifest: sentinel
  hilang/berurutan salah → paket korup di blok itu, exit 2, stage
  "paket-korup", blok yang terdampak disebut, verdict tidak dipakai; tag
  salah tetapi nomor ada → judge salah salin, ulangi sekali, kalau salah
  lagi maka M-OUTPUT.
- Sentinel tidak menangkap perubahan nilai di dalam satu blok, misalnya
  P1 ("19.2" → "25.6"); yang itu ditangkap oleh (c).

Catatan implementasi (menyimpang dari contoh Opus bila perlu):

- Sentinel opt-in, bukan default: paket tanpa sentinel byte-identik
  dengan build lama — paritas Rust (`diff_test.py`) dan paket kalibrasi
  102 kasus tidak berubah.
- Manifest terikat ke paketnya lewat `packet_sha256`: `muat_manifest`
  menolak manifest yang sha-nya tidak cocok dengan berkas paket (dua
  paket di satu direktori tidak boleh saling memakai manifest).
  Ditemukan saat self-test: manifest paket sentinel sempat dibaca untuk
  paket biasa di direktori temp yang sama dan memicu paket-korup palsu.
  Bila spec meminta sentinel tetapi manifest hilang / rusak / tanpa
  sentinel / sha-nya tidak cocok (M-2 fix1): gagal-KERAS — exit 2,
  verdict UNCLEAR, stage "paket-korup" + baris kind "integritas"
  (sentinel_expected None bila manifest tak ada), bukan peringatan.
- Contoh Opus memakai chunk 1/3; implementasi saat ini chunk 1/1
  (paket tunggal, tanpa pemecahan chunk). Pemecahan chunk tetap menjadi
  pekerjaan lanjutan — lihat (b) butir (3).

## (b) Kapan diff-only dilarang

Validasi penuh tidak mengurangi risiko korupsi; paket yang lebih besar
justru lebih berisiko. Yang harus diatur adalah asal diff. Diff-only
dilarang dalam empat kondisi (Opus Q1(b), verbatim):

1. diff tidak dibuat dari git (`git diff <sha>..<sha>`), misalnya dari
   backup di /tmp (lihat T-15);
2. ronde sebelumnya punya temuan KORUPSI_TEMPELAN yang belum tertutup
   atas berkas yang sama;
3. paket butuh lebih dari 3 chunk — harus dipecah per berkas menjadi
   beberapa validasi, karena sambungan antar-chunk adalah titik korupsi
   yang terbukti (T-31);
4. temuan yang ditutup bergantung pada satu baris yang hanya ada di
   tempelan.

Butir-butir ini [REKOMENDASI] sebagai pemeriksaan mekanis — belum ada
skrip yang menegakkannya; §6 rubrik (syarat diff-only) tetap berlaku
dan butir (2) dicatat manual di paket sampai ada penegakan.

## (c) Prosedur sanggah mekanis

Dijalankan `run_judge.py` setelah parsing, sebelum verdict diturunkan
(N=1; N=3: klasifikasi + lampiran ke prompt terfokus — lihat bawah):

1. untuk setiap kutipan di setiap temuan, cari di berkas paket asli,
   bukan di teks tempelan;
2. kutipan tidak ditemukan persis tetapi ada baris dengan jarak edit
   ke substring baris itu ≤15% panjang kutipan (lantai 1 edit untuk
   kutipan pendek — M-1 fix1) → KORUPSI_TEMPELAN, simpan baris yang
   benar beserta nomor barisnya;
3. kutipan tidak ditemukan dan tidak ada baris mirip → RUJUKAN_FIKTIF
   (mekanisme sudah ada);
4. untuk temuan KORUPSI_TEMPELAN: kirim satu panggilan VERIFIKASI berisi
   kutipan judge, teks berkas yang benar, path, baris, sha;
   instruksinya: "Kutipan Anda tidak cocok dengan berkas. Pertahankan
   temuan hanya dengan bukti lain yang ada di teks berkas di bawah, atau
   tarik."; agen tidak menulis argumen — isi sanggahan hanya teks berkas;
5. kalau temuan ditarik, hapus; kalau dipertahankan dengan bukti lain,
   temuan berdiri dengan rujukan baru.

Implementasi: `klasifikasi_kutipan` (jarak Levenshtein ke substring
baris terbaik, ambang 15% panjang kutipan + lantai 1 edit untuk
kutipan pendek; COCOK bila verbatim substring — M-1 fix1),
`periksa_kutipan`, `bangun_prompt_sanggah`, `parse_sanggah` di
`run_judge.py`; titik keputusan gugur/berdirinya temuan adalah
cabang fail-closed di `run_flow` (fungsi yang sama yang
menjalankan sanggah), bukan `bangun_prompt_sanggah` yang hanya
membangun prompt. Vektor self-test DITARIK/DIPERTAHANKAN ada;
vektor khusus sanggah-tak-valid belum ada. Jawaban sanggah: baris pertama `SANGGAH: DITARIK` atau
`SANGGAH: DIPERTAHANKAN`; bila dipertahankan, baris
`KUTIPAN_BARU: "<kutipan verbatim dari teks berkas>"`. Sanggah yang tak
terurai atau kutipan barunya tidak ada di paket → temuan gugur
(fail-closed). Tanpa jawaban sanggah, runner berhenti exit 3, stage
"menunggu-sanggah" (tanpa baris log — seperti menunggu-verdict).

Perilaku N=3: temuan korup 1/3 TIDAK dibuang sebagai fiktif
(`is_fiktif` diperhalus) — ia masuk verifikasi tertarget dengan catatan
korupsi dilampirkan ke prompt terfokus (`PERINGATAN MEKANIS (Q1(c))`).
Sanggah mekanis N=3 belum diimplementasikan — dicatat sebagai
pekerjaan lanjutan di manifest distilasi.

Skema log (baris `kind: "integritas"` di runs.jsonl, verbatim Opus):

```json
{"kind":"integritas","run_id":"…","packet_sha256":"…","build_sha":"…","sentinel_expected":41,"sentinel_echoed":40,"sentinel_missing":["S0023"],"kutipan_total":12,"kutipan_cocok":10,"korupsi":[{"temuan":"T-31","kutipan":"…","berkas":"scripts/x.py","baris":412,"teks_berkas":"…","jarak_edit":0.07,"sanggah":"ditarik"}],"fiktif":[],"keputusan":"lanjut|paket-korup"}
```

Catatan: field `berkas` di contoh Opus (path sumber klaim) tidak selalu
diketahui harness — entri korupsi implementasi memakai `temuan`,
`kutipan`, `status`, `baris`, `teks_berkas`, `jarak_edit`, plus
`sanggah` setelah jawaban sanggah. `sentinel_echoed` diisi jumlah
sentinel yang digemakan (None bila manifest tidak ada).

Contoh (Opus Q1(c)): T-31 — sentinel di blok sambungan chunk akan
hilang, jadi paket ditandai korup sebelum dinilai.

Kualifikasi batas aturan (M-1/D-5 fix1 — contoh di bawah TIDAK bisa
direproduksi apa adanya oleh aturan yang diimplementasikan, dan
dokumen ini tidak lagi mengklaimnya bisa):

- T-25 — kutipan `|---|---|---|` vs berkas `|---|---|---|---|---|`:
  kutipan itu adalah verbatim substring dari baris berkas, jadi
  statusnya COCOK (bukan KORUPSI_TEMPELAN). Aturan sengaja
  mempertahankan COCOK untuk substring verbatim (perilaku pra-§17)
  supaya kutipan parsial yang sah tidak regresi; pemisah tabel yang
  terpotong tidak bisa dibedakan dari kutipan parsial yang sah.
  Fakta historisnya tetap: temuan T-25 berasal dari tempelan yang
  korup (berkas sudah 5 pemisah, tempelan menunjukkan 3) — hanya saja
  deteksi mekanisnya bukan lewat klasifikasi kutipan ini, melainkan
  lewat sentinel/gema dan pemeriksaan manual.
- P1 — nilai "25.6" tidak ada di berkas, sedangkan "19.2=19.2" ada:
  kutipan `25.6` tidak punya jendela mirip dalam ambang (jarak 3 dari
  4 karakter, jauh di atas lantai 1 edit untuk kutipan pendek), jadi
  statusnya RUJUKAN_FIKTIF — bukan KORUPSI_TEMPELAN. Statusnya
  berbeda dari klaim dokumen awal, tetapi kesimpulannya sama:
  kutipan itu tidak dipercaya dan temuan yang bersandar padanya tidak
  berdiri apa adanya. KORUPSI_TEMPELAN hanya untuk kutipan yang
  dekat dengan satu baris berkas (mis. `golden 7/8` vs `golden 7/7`,
  1 edit).

Asumsi kepercayaan (C-11): `run_judge` membandingkan gema dengan tag
di manifest TANPA menghitung ulang HMAC dari isi paket; manifest
dipercaya penuh. Itu konsisten dengan ancaman korupsi-tempel yang
tidak-adversarial (operator/judge yang salah salin, bukan penyerang
yang memalsukan manifest) — tetapi perlu dicatat sebagai asumsi.

## Yang tidak bisa Opus putuskan

Jarak sentinel 40 baris dan ambang jarak edit 15% adalah titik awal
yang belum diuji; tidak diketahui apakah UI Kiro sendiri mengubah teks
atau proses tempel manual — kalau UI yang mengubahnya, jalur "lampiran
berkas" perlu diselidiki dulu.

## Self-test

- `build_packet.py --self-test`: paket tanpa sentinel byte-identik
  dengan build lama; sentinel HMAC terverifikasi per blok; sentinel
  blok-40 muncul tepat setelah 40 baris non-kosong; paket_id tidak valid
  ditolak; `[DARI-RINGKASAN]` ditolak di field bukti (battery,
  battery_file, evidence isi/sumber — EGM-B-1; change_test_map
  change/tests/note — EGM-B2-1; pencocokan ternormalisasi
  case/zero-width/fullwidth — EGM-B2-2) tetapi lolos di
  context/sections/questions (kutipan diff berpenanda literal)
  dan conflicts/open_items (konflik terbuka yang harus diputus
  judge, bukan bukti).
- `run_judge.py --self-test` (§17): gema lengkap → VALID; satu sentinel
  hilang → exit 2 paket-korup + baris integritas; tag salah → exit 3
  (ulangi sekali) lalu M-OUTPUT; kutipan "golden 7/8" vs berkas
  "golden 7/7" → menunggu-sanggah; DITARIK → temuan gugur;
  DIPERTAHANKAN + kutipan baru verbatim → temuan berdiri; kutipan tanpa
  baris mirip → RUJUKAN_FIKTIF, verdict jalan. M-1 fix1: kutipan pendek
  "7/8" vs "golden 7/7" → KORUPSI_TEMPELAN; kutipan di tengah baris
  panjang (1 karakter berubah) → KORUPSI_TEMPELAN; T-25 (pemisah
  terpotong, substring verbatim) → COCOK; P1 ("25.6" vs "SAMA
  19.2=19.2") → RUJUKAN_FIKTIF. M-2 fix1: manifest hilang atau
  packet_sha256 tidak cocok → exit 2 paket-korup + baris integritas
  (sentinel_expected None), bukan peringatan.
