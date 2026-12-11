# Blind self-review T4b — §17.8

Distilasi Q9 ronde 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
self-review sudah [ADA] sebagai praktik (agen memeriksa hasil
sendiri sebelum kirim); gerbang T4b (blind self-review dengan
pemutusan otomatis): [REKOMENDASI] Opus yang kini diimplementasikan
sebagai KERANGKA di `run_judge.py` (flag `--self-review`).

## Masalah (Q9, kerangka T4b): agen menilai dirinya sendiri tanpa buta

(K-8 di rubrik §17.0 adalah notifikasi; blind self-review bukan
salah satu K-1..K-8 — ia kerangka Q9 untuk menilai diri sendiri.)

Bukti (introspeksi 29 Nov 2026):

- Agen menulis "sudah verifikasi penuh" lalu mengirim — tidak ada
  yang memeriksa apakah verifikasi benar-benar penuh.
- Agen menulis "sudah baca berkas" lalu mengirim — tidak ada yang
  memeriksa apakah berkas benar-benar dibaca.

## Gerbang T4b (Q9(a), verbatim maknanya)

Sebelum paket dikirim ke judge, agen HARUS menjalankan blind
self-review atas paketnya sendiri:

1. Agen menerima paket TANPA narasi — hanya diff + kriteria
   penerimaan. Narasi agen, identitas penulis, hasil review
   sebelumnya, hasil tes agen TIDAK dikirim.
2. Agen memeriksa paket dengan lensa adversarial sempit — satu lensa
   per run (kebenaran data, keamanan, konsistensi, naturalness).
   Tiap lensa hanya lapor temuan di lensanya, tiap temuan wajib
   sertakan skenario kegagalan.
3. Hasil: `LOLOS`, `BANGUN_ULANG`, atau `TAMBAH_VERIFIKASI`.

Pemutusan otomatis (Q9(b)):

- `BANGUN_ULANG` → paket dibuang, bangun ulang dari awal, exit 3,
  stage "paket-bangun-ulang", tanpa baris log.
- `TAMBAH_VERIFIKASI` → cap verdict ke UNCLEAR (bukan TIDAK VALID).
- `LOLOS` → lanjut.

Implementasi: `run_judge.py --self-review <berkas.json>`
(`_muat_self_review`). Berkas self-review harus memuat
`packet_sha` yang cocok dengan sha paket yang dibangun dan `hasil`
(LOLOS/BANGUN_ULANG/TAMBAH_VERIFIKASI). Bila `packet_sha` TIDAK cocok
(M-6 fix1): gagal-KERAS — `ValueError`, CLI memetakan ke exit 3
stage=konfig, tanpa verdict dan tanpa baris log (kode dipertahankan;
dokumen awal yang menjanjikan "diabaikan dengan peringatan" sudah
diselaraskan ke gagal-keras di sini, di SKILL.md §17.8, dan di rubrik
§17.8 — self-review basi yang tidak sengaja diteruskan membunuh satu
run, tetapi itu lebih aman daripada memakai review untuk paket lain).
Cap T4b diterapkan sebelum ringkasan; field `self_review` dibawa di
baris log `n3-summary` bila ada.

## Self-test

- `run_judge.py --self-test` (§17): T4b bangun-ulang → exit 3
  paket-bangun-ulang; T4b tambah-verifikasi → UNCLEAR; T4b lolos →
  lanjut; M-6 fix1: T4b packet_sha tak cocok → gagal-keras (exit 3
  stage=konfig).
