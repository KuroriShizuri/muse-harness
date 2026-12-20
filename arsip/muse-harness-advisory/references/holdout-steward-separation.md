# Pemisahan steward holdout (ronde 7 Q6 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diimplementasikan dan belum diuji. Melengkapi
`references/holdout-governance.md` (pemegang label, format
holdout_runs.log, jatah pemakaian, jadwal rotasi, prosedur kebocoran):
berkas ini mengatur sisi STEWARD — apa yang boleh dibaca steward, bagaimana
kasus diserahkan terenkripsi, dan bagaimana audit membuktikan steward
tidak pernah melihat isi judge/.

## Yang boleh dibaca steward

Semua bahan disiapkan oleh scripts/export_steward.py ke export/steward/.
Skrip itu juga menghasilkan export_manifest.json yang berisi hash setiap
berkas.

| Berkas | Isi | Redaksi |
|---|---|---|
| taksonomi.md | 8 jenis cacat, kelas dokumen, minor, batasan sah, bersih, konflik, dan injection. Untuk tiap jenis: mekanisme, contoh dunia nyata, sinyal deteksi, dan area | Tidak ada ID kriteria, teks kriteria, definisi severity versi rubrik, atau jangkar. Severity hanya ditulis sebagai label kelas kasus |
| signatures.csv | Tanda tangan kasus yang sudah ada, (jenis, area, mekanisme, sinyal), untuk deduplikasi | Tanpa isi kasus dan tanpa ID kasus |
| komposisi.yaml | Target jumlah per kelas | - |
| base_snapshots/ | Snapshot bersih yang menjadi dasar patch | - |
| style_samples/ | 30 paket produksi nyata, supaya steward bisa meniru gaya | Hanya paket, tanpa verdict, temuan, laporan monitor, atau brief EGM |
| format_kasus.md | Skema berkas kasus: patch, jenis, locus, mekanisme, ekspektasi_kelas | - |

Steward tidak menulis kriteria_id. Steward menulis label dalam istilah
taksonomi, misalnya jenis: 2, locus: tests/routing/cases.yaml:L44. Tabel
pemetaan taksonomi → {kriteria_id yang diterima} disimpan di judge/ dan
diterapkan oleh job CI terproteksi saat penilaian. Akibatnya, steward bisa
membuat kasus yang bisa dinilai tanpa pernah melihat kriteria.

Ekspor juga melewati lint redaksi. Ekspor gagal kalau isinya cocok dengan
regex K-[A-Z]+-\d+, memuat kalimat apa pun dari judge/ (diuji dengan
n-gram 8 kata), atau memuat honeytoken (lihat audit di bawah).

## Isolasi sesi steward

Steward berjalan di workspace atau container terpisah yang hanya memasang
export/steward/ secara read-only dan outbox/ untuk menulis. Steward tidak
punya kredensial git untuk repo judge. Ia hanya bisa membuka PR ke path
holdout/inbox/ di repo terpisah, atau mengunggah artefak.

## Penyerahan terenkripsi

1. Steward mengenkripsi setiap kasus dengan age -r <holdout_pubkey>.
   Steward hanya memegang kunci publik. Karena itu ia bisa mengenkripsi,
   tetapi tidak bisa mendekripsi kasus lamanya sendiri maupun holdout
   aktif.
2. PR ke holdout/inbox/ hanya berisi berkas *.age dan penyerahan.json
   dalam bentuk teks biasa. Isi penyerahan.json: jumlah kasus, sha256
   setiap ciphertext, export_manifest_hash, ID sesi steward, dan waktu.
3. Job CI holdout-steward mendekripsi kasus lalu menjalankan pemeriksaan:
   validasi skema, lint kebocoran label, deduplikasi terhadap
   signatures.csv, patch bisa diterapkan ke snapshot dasar, pipeline bisa
   membangun paket dari hasilnya. Kalau semua lolos, kasus dipindah ke set
   holdout aktif dalam bentuk terenkripsi ulang, lalu dicatat jenis:
   "penyerahan" di holdout_runs.log.

## Audit bahwa steward tidak pernah melihat isi judge

1. Bukti pemasangan. Di awal sesi, steward mencatat daftar mount dan isi
   direktori kerjanya. Hash daftar itu masuk ke penyerahan.json.
2. Transkrip pemanggilan tool. Ekspor log tool call sesi steward. Skrip
   audit menandai setiap path yang dibaca di luar export/steward/ dan
   outbox/.
3. Honeytoken. Sisipkan string acak yang unik (UUID) di setiap berkas
   judge/, misalnya di komentar manifest atau baris yang tidak dirender
   ke prompt. Simpan daftar string itu di luar jangkauan steward. Kalau ada honeytoken di transkrip, kasus, atau penyerahan.json, berarti terkontaminasi.
   Seluruh penyerahan ditolak dan dicatat sebagai kebocoran.
4. Kemiripan isi. Hitung tumpang tindih n-gram antara teks kasus dan
   jangkar atau template. Kalau tumpang tindih 8-gram lebih dari 0, kasus ditinjau manual.

Separasi ini mencegah informasi dari judge bocor ke steward. Separasi ini
tidak mencegah titik buta bersama. Kalau steward dan judge berasal dari
keluarga model yang sama, keduanya bisa melewatkan cacat yang sama — itu
risiko yang diterima, dan alasannya holdout tetap perlu sampel tinjauan
manusia.
