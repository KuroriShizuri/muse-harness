# Kalibrasi model biaya ke kredit Kiro (ronde 7 Q8 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diukur. Melengkapi
`references/validation-cost-model.md` (model biaya dalam satuan U dan
guardrail anggaran config/budget.yaml): berkas ini mengukur pemetaan
token → kredit Kiro yang sebenarnya, karena Opus tidak menemukan rumus
resmi kredit per token. Setelah kalibrasi, rasio c/b hasil ukur
MENGGANTIKAN asumsi bobot output 5:1 di model biaya, dan definisi U
menjadi U = tokens_in + (c/b)·tokens_out.

## Yang diketahui dari dokumentasi Kiro

- Kredit dipotong secara pecahan dengan kenaikan 0,01, dan besarnya
  bergantung pada kompleksitas prompt (sumber: kiro.dev blog).
- Model yang berbeda memotong kredit dengan laju berbeda (sumber:
  kiro.dev docs).
- Tidak ditemukan rumus resmi kredit per token. Karena itu, pemetaannya
  harus diukur.

## Masalah utama pengukuran

Kredit di footer adalah biaya seluruh giliran agen, bukan hanya prompt
judge. Biaya itu mencakup system prompt Kiro, seluruh riwayat percakapan
di sesi ini, dan semua tool call. runs.jsonl hanya mencatat token prompt
judge. Dalam sesi panjang, riwayat percakapan bisa jauh lebih besar
daripada prompt judge itu sendiri, sehingga korelasi langsung antara
kredit footer dan token judge akan lemah.

## Prosedur kalibrasi

1. Kondisi terkendali.
   - Setiap pengukuran memakai sesi baru.
   - Satu pesan, berisi prompt judge apa adanya, ditambah instruksi
     "jangan memakai tool".
   - Model yang sama, dicatat di setiap baris.
   - Catat kredit dari footer secara manual ke cost_calib.csv dengan
     kolom ts, model, tokens_in, tokens_out, kredit, sesi_baru,
     tool_calls.
   - Token dihitung dengan tokenizer yang sama dengan yang dipakai
     runs.jsonl.
2. Desain sampel. 5 ukuran input (5k, 15k, 30k, 60k, 100k token) ×
   2 ukuran output (pendek ±1k, panjang ±4k) × 3 ulangan = 30 sampel per
   model. Biayanya sendiri kira-kira beberapa puluh kredit, jadi sisihkan
   50 kredit.
3. Model regresi. kredit = a + b·tokens_in + c·tokens_out, per model,
   diestimasi dengan least squares.
   - a adalah overhead tetap, kira-kira system prompt Kiro.
   - Rasio c/b menggantikan asumsi bobot output 5:1 di satuan U.
     Definisikan ulang U = tokens_in + (c/b)·tokens_out.
   - Kredit per U = b.
4. Model bisa dipercaya kalau ketiga syarat terpenuhi:
   - R² ≥ 0,9,
   - median galat relatif residual ≤ 10%,
   - split-half stabil: koefisien b dan c dari dua separuh data berbeda
     paling banyak 15%.
   Kalau syarat gagal, kemungkinan besar biayanya tidak linear terhadap
   token. Tambahkan 30 sampel lagi dan coba model per kelompok ukuran.
5. Koreksi untuk sesi nyata. Kalau judge dijalankan sebagai giliran di
   sesi yang sudah panjang, tambahkan prediktor tokens_riwayat atau jumlah
   giliran sebelumnya. Rekomendasi: jalankan setiap panggilan judge di
   sesi baru. Model biaya jadi lebih akurat, dan biayanya sendiri lebih rendah.

## Deteksi drift pada pemetaan

- Setiap panggilan judge mencatat kredit_prediksi dan kredit_aktual.
- Pantau median rasio aktual/prediksi atas 20 panggilan terakhir.
- Di luar rentang [0,85; 1,15] selama dua jendela berturut-turut: refit
  model.
- Perubahan mendadak lebih dari 25% pada satu hari: cek perubahan model,
  harga, atau pengali di halaman harga Kiro.
- Refit rutin dilakukan setiap bulan dengan 10 sampel baru.

## Guardrail anggaran (sisa ~2.860 kredit bonus, target training 1.000 kredit)

[CATATAN: angka di bawah dihitung Opus terhadap ~2.860 kredit bonus pada
saat jawaban ditulis. Saldo live berbeda (bonus 2.866,8 pada 29 Nov 08:51
WIB) — cek saldo live di halaman akun sebelum merencanakan jadwal.]

- Batas keras training: 1.000 kredit, dicatat di config/budget.yaml
  dengan field training_total: 1000.
- Cadangan yang tidak disentuh: minimal 1.000 kredit untuk operasi dan
  validasi nyata. Sisa sekitar 860 kredit menjadi penyangga.
- Cek di akun apakah kredit bonus punya tanggal kedaluwarsa. [Opus: "Saya
  tidak tahu kebijakannya untuk akun Anda — cek sebelum merencanakan
  jadwal."]
- Batas harian = 1.000 / jumlah hari training. Untuk 10 hari training:
  - Soft 80 kredit per hari: smoke dan tuning ditunda ke hari berikutnya.
  - Hard 100 kredit per hari: semua panggilan training berhenti.
- Batas per panggilan: tolak panggilan yang kredit_prediksi-nya lebih dari
  15 kredit sampai paketnya dipecah.

## Alokasi awal 1.000 kredit

| Pos | Porsi |
|---|---|
| Kalibrasi model biaya | 5% |
| Run set kalibrasi | 50% |
| Konstruksi canary dan uji kebocoran (utamakan diskriminator metadata yang murah; diskriminator LLM dibatasi 120 panggilan) | 15% |
| Iterasi prompt | 15% |
| Cadangan di dalam training | 15% |

## Cek kelayakan setelah langkah 3

Hitung proyeksi biaya rencana penuh. Sebagai gambaran: kalau satu panggilan 1 (51 U) ternyata berbiaya 3 kredit, satu run kalibrasi penuh dengan N=3 (sekitar 300 panggilan) sudah memakan sekitar 900 kredit. Kalau proyeksi melebihi anggaran, kurangi secara eksplisit dan catat pengurangannya di CHANGELOG. Pilihannya: kalibrasi penuh dengan N=1, ditambah N=3 hanya untuk kasus kritis, dan smoke lebih sering dan set penuh lebih jarang. Jangan biarkan anggaran
habis di tengah run.
