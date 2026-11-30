# Model biaya validasi (ronde 6 Q10 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum dikalibrasi ke tarif Kiro yang sebenarnya. Opus tidak tahu
tarif kredit sistem ini — model ini memakai token dan bobot; isi tarif
sebenarnya ke rumus berikut:

```
kredit = Σ_panggilan (tokens_in × tarif_in + tokens_out × tarif_out)
```

## Asumsi contoh (ganti dengan median dari runs.jsonl setelah dua minggu berjalan)

- Paket P = 30k token, prompt tetap T = 6k, output panggilan 1 O = 3k.
- Panggilan 2: 13k input, 1,5k output. Verifikasi dan arbitrase: masing-masing
  4k input, 0,5k output.
- Rasio tarif output terhadap input 5:1 (umum di banyak penyedia — cek tarif
  Anda).
- Satuan "U" = 1k token setara input. Satu panggilan 1 = 36 + 3×5 = 51 U.

## Biaya per konfigurasi

| Konfigurasi | Rincian | U | Relatif |
|---|---|---|---|
| N=1 | 1 panggilan 1 | 51 | 1,0× |
| N=1 lalu eskalasi ke N=3 | 3 × 51, plus rata-rata 1 verifikasi (6,5) | ~160 | 3,1× |
| N=3 | 153, plus rata-rata 1,5 verifikasi (~10) | ~163 | 3,2× |
| N=3 + panggilan 2 | 163 + 20,5 | ~184 | 3,6× |
| N=3 + panggilan 2 + arbitrase | 184, plus rata-rata 2 arbitrase (13) | ~197 | 3,9× |
| Konflik berstakes tinggi, per konflik | Panggilan pendek dengan urutan dibalik | +~10 | - |

Prompt caching untuk bagian [0]–[3] bisa menurunkan biaya input bila
penyedia mendukungnya. Pengacakan urutan hanya terjadi di dalam paket, jadi
prefiks yang sama tetap bisa di-cache.

## Contoh beban mingguan

Asumsi: 20 validasi rutin per hari, 1 rilis per minggu, canary 1 per 10
validasi, pool canary mingguan 20 canary dengan N=1, 1 run kalibrasi CI per
minggu dengan 100 kasus × N=3.

| Komponen | U per minggu |
|---|---|
| Rutin, sebelum meta-policy (70% N=1, 20% eskalasi, 10% critical_paths dengan N=3): 140 × (0,7×51 + 0,2×160 + 0,1×163) | ~11.500 |
| Canary inline (14 per minggu, sebagian besar N=1) | ~900 |
| Pool canary mingguan (20 × 51) | ~1.000 |
| Rilis (1 × 197) | ~200 |
| Kalibrasi CI penuh (100 × 163) | ~16.300 |

**Kalibrasi adalah komponen terbesar.** Untuk menekannya: pakai cache hasil PR
dengan kunci kombinasi hash; untuk draft PR jalankan subset "smoke" ~30 kasus
yang mencakup setiap kelas kritis; set penuh hanya saat merge dan pada run
mingguan.

## Kapan turun ke N=1

Ambangnya sama dengan meta-policy (Q2 ronde 5). Bila m = 0, f ≤ 2%, dan
b + c < 3 pada ≥100 kasus, N=3 hanya dipakai untuk aturan 2, sedangkan
aturan 3 dan 4 turun ke N=1 dengan eskalasi. Dengan contoh beban di atas,
10% validasi critical_paths turun dari ~163 U ke rata-rata ~70 U (N=1
ditambah peluang eskalasi) — penghematan ~1.300 U per minggu, kira-kira 4%
dari total. Penghematan dari meta-policy ini KECIL dibanding penghematan dari
mengatur biaya kalibrasi.

## Guardrail anggaran (config/budget.yaml)

Mis. harian: X, mingguan: Y, cadangan_kritis: 20%.

| Kondisi | Tindakan |
|---|---|
| 80% kuota harian terpakai | Peringatan. Kalibrasi smoke untuk draft PR ditunda ke hari berikutnya. |
| 100% kuota di luar cadangan | Validasi rutin baru masuk status DITUNDA_ANGGARAN (exit 4) dan antre ke periode berikutnya. Validasi TIDAK diturunkan dari N=3 ke N=1 untuk menghemat biaya. |
| Cadangan kritis | Hanya untuk rilis, canary positif, run ulang N=3 untuk konfirmasi escape, dan validasi ulang akibat freeze atau rollback. |
| Cadangan habis | Semua validasi berhenti, kecuali konfirmasi escape canary. Kirim notifikasi ke manusia. |
| Per validasi: paket > batas token (mis. 120k) | Paket dipecah per kelompok CHG. Bila tidak bisa dipecah, exit 3 tanpa verdict, stage `paket-terlalu-besar` (T-53, v1.4 fix4) — BUKAN verdict UNCLEAR (exit 2 hanya untuk verdict UNCLEAR: verdict ada, bukti tidak cukup). Paket tidak boleh dipotong diam-diam; pengemasan ulang oleh manusia (page Ya). |
| Per validasi: percobaan ulang | Maksimal satu ulangan per panggilan, seperti di Q5. Tidak ada loop ulang tanpa batas. |

**Prinsip guardrail anggaran:** kehabisan anggaran hanya boleh MENUNDA
validasi, tidak boleh melonggarkannya. Tidak ada jalur di mana kurangnya
kredit menghasilkan VALID. Laporan mingguan monitor (Q2) menambahkan
pengeluaran per tahap dari runs.jsonl, supaya terlihat tahap mana yang
paling mahal.
