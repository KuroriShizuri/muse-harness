# Kebijakan notifikasi (notification policy) — dirujuk rubrik §17.9

Distilasi Q8 ronde 8 (Opus 5.5, 29 Nov 2026). Status: [REKOMENDASI]
sebagai aturan operasi agen — tempatnya di aturan operasi §17
SKILL.md, bukan rubrik judge; rubrik merujuknya di §17.9. Implementasi mekanis: tidak
ada (aturan operasi, bukan kode).

## Masalah (K-8): notifikasi yang tidak perlu

Bukti (introspeksi 29 Nov 2026):

- Notifikasi "sudah selesai" dikirim padahal kerja belum selesai —
  user mengira kerja selesai, padahal masih ada yang tertunda.
- Notifikasi "sudah hijau" dikirim padahal baterai tidak pernah
  dijalankan — user mengira hijau, padahal tidak ada bukti.

## Aturan (Q8(a), verbatim maknanya)

1. Notifikasi HANYA dikirim bila ada hasil yang bisa diverifikasi —
   bukan bila ada janji.
2. Notifikasi "selesai" HANYA bila semua gerbang lolos (preflight,
   self-test, kalibrasi, EGM, judge Muse) — bukan bila satu gerbang lolos.
3. Notifikasi "hijau" HANYA bila ada log lengkap dengan tree SHA —
   bukan bila hanya ada ringkasan.
4. Notifikasi "VALID" HANYA bila judge Muse mandiri menulis VALID — bukan bila
   agen mengira VALID.
5. Notifikasi yang salah (status yang ternyata tidak benar) HARUS
   dikoreksi dengan notifikasi koreksi — bukan dibiarkan.

## Kanal (Q8(b))

- WhatsApp: monitor + perintah saja — bukan tempat kerja utama.
  Balasan cepat dan pendek; kerja berat jalan di background.
- Email: hasil tugas / notifikasi (Gmail maintainer@example.com).
- Chat utama: laporan lengkap + manifest + angka segar.

## Self-test

Tidak ada self-test mekanis — aturan operasi. Pelanggaran dicatat
di D-KLAIM bila terdeteksi di laporan.
