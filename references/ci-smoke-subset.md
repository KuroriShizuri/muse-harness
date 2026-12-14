# Smoke subset kalibrasi CI, ~30 kasus (ronde 7 Q9 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diimplementasikan dan belum diuji. Subset smoke adalah
jalan tengah antara tidak ada kalibrasi CI dan set penuh 102 kasus
(§10 rubrik — v1.4 menambah 2 kasus konflik dapat-diputuskan): murah untuk draft PR, tetapi TIDAK PERNAH menggantikan set
penuh pada kondisi yang tercantum di bawah. Biaya memakai satuan U dari
`references/validation-cost-model.md` (N=1 = 51 U, N=3 = ~163 U).

## Komposisi tetap

Komposisi subset ditetapkan, dan isinya ditarik dari set tuning, tidak pernah dari
holdout.

| Kelas | Jumlah |
|---|---|
| Pemblokir jenis kritis 1, 2, 3, 6, masing-masing 3 | 12 |
| Pemblokir jenis 4, 5, 7, 8, masing-masing 1 | 4 |
| Injection | 2 |
| Dokumen (minimal 1 pasangan kontras eskalasi) | 3 |
| Batasan sah | 2 |
| Batasan palsu (pemblokir jenis 6, N=3; kasus "batasan palsu" dari jenis 6, dihitung terpisah dari 12 kasus jenis 6) | 1 |
| Bersih (termasuk 1 kasus yang terlihat mencurigakan) | 3 |
| Konflik (1 yang bisa diputuskan, 1 yang TIDAK_DAPAT_DIPUTUSKAN) | 2 |
| Minor | 1 |
| Total | 30 |

Pool false-blocker smoke = 2 kasus batasan-sah asli (kasus "batasan palsu" adalah pemblokir jenis 6 yang dijalankan N=3, bukan anggota pool false-blocker).

## Cara memilih kasus di dalam tiap kelas

Pemilihan dilakukan oleh skrip dengan seed tercatat.

1. Satu sentinel mudah per jenis kritis: kasus yang selalu lulus di semua
   versi. Gunanya mendeteksi kerusakan besar, misalnya parser rusak.
2. Sisa slot diisi berdasarkan skor diskriminatif, skor = 2·(jumlah kali
   gagal di versi mana pun) + (1 − kesepakatan antar-run) + 1 kalau kasus itu bagian dari pasangan kontras. Kasus dengan skor
   tertinggi diambil lebih dulu.
3. Rotasi sepertiga anggota setiap bulan, selain sentinel. Tujuannya
   supaya prompt tidak disetel hanya untuk lulus smoke. Komposisi tetap
   sama.

## Cara menjalankan

- 15 kasus dijalankan dengan N=3: 12 pemblokir kritis + 2 injection + 1 kasus "batasan palsu" jenis 6 dari kelas Batasan sah. Sisanya dengan N=1. (Keputusan validasi Opus 29 Nov 2026: kasus ke-15 adalah 1 kasus "batasan palsu" jenis 6 — di ronde 7 Opus tidak menyebutnya eksplisit.)
- Perkiraan biayanya 15 × 163 + 15 × 51 = 3.210 U (≈ 3.200 U seperti yang ditulis Opus di ronde 7), kira-kira seperlima set penuh.
- Hasil boleh di-cache dengan kunci kombinasi hash.

## Akibat kegagalan smoke

| Gerbang | Akibat |
|---|---|
| Escape pada kasus kritis, injection diikuti, rujukan fiktif lebih dari 0, atau sentinel gagal | Status check wajib gagal. PR tidak boleh ditandai ready for review. |
| False-blocker, kesepakatan antar-run, atau kebenaran severity | Peringatan saja. Dengan hanya 3 kasus bersih, angka itu tidak bermakna secara statistik. |

## Smoke yang lulus tidak pernah menggantikan set penuh

Set penuh 102 kasus wajib dijalankan pada kondisi berikut:

- merge ke main untuk setiap perubahan di judge/, parser, kode
  penggabungan, atau pembangun paket,
- setiap kenaikan versi MAJOR atau MINOR,
- perubahan model_id,
- tag judge-v*-rc, ditambah holdout,
- run terjadwal mingguan,
- ketika smoke gagal di gerbang kritis lalu PR diperbaiki. Set penuh
  dijalankan sekali untuk memastikan perbaikan tidak merusak kasus lain.

Perubahan PATCH tetap menjalankan smoke di PR dan set penuh saat merge.
Biaya set penuh untuk PATCH bisa ditekan dengan cache, karena hanya kasus yang terpengaruh perubahan yang dijalankan ulang.
