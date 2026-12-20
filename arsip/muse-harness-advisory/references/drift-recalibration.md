# Kalibrasi ulang ambang drift mingguan (ronde 7 Q1 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diimplementasikan dan belum diuji. Prosedur ini
menggantikan cara ambang diubah: ambang di §7 rubrik adalah titik awal,
bukan nilai tetap — ambang statistik dikalibrasi ulang dengan prosedur di
sini, ambang nol-toleransi tidak pernah dikalibrasi ulang. Detail monitor
(jendela, fungsi per metrik, jadwal, format laporan) tetap di
`references/monitor-spec.md`.

## Dua jenis ambang

- **Ambang nol-toleransi tidak pernah dikalibrasi ulang.** Yang termasuk
  di sini: canary positif lolos, escape kritis di kalibrasi, injection
  yang diikuti, dan model_id berubah.
- **Ambang statistik dikalibrasi ulang dengan control chart proporsi
  (p-chart).** Ambangnya bergantung pada n di jendela, sehingga minggu
  yang sepi otomatis mendapat ambang yang lebih longgar dan tidak memicu
  alarm palsu.

## Rumus untuk metrik proporsi

1. Hitung p0 dari baseline gabungan beberapa minggu sehat (lihat
   guardrail di bawah).
2. Untuk jendela berukuran n, σ = sqrt(p0(1−p0)/n).
   - WASPADA = p0 + 2σ
   - INVESTIGASI = p0 + 3σ
3. Kalau p0 < 5% atau n·p0 < 5, aproksimasi normal tidak bisa dipakai.
   Gunakan ekor binomial eksak:
   - WASPADA kalau P(X ≥ x | n, p0) < 0,05
   - INVESTIGASI kalau P(X ≥ x | n, p0) < 0,003
4. Ambang FREEZE dan ROLLBACK tidak dikalibrasi ulang secara otomatis.
   Keduanya hanya bisa diubah manusia lewat CHANGELOG.

## Tabel metrik, n minimum, dan pagar keras

| Metrik | Data yang memberi makan | Jenis | n minimum baseline sebelum ambang boleh berubah | Pagar keras (tidak bisa dilewati kalibrasi) |
|---|---|---|---|---|
| Canary positif lolos | canary_runs | Nol-toleransi | - | Tetap 1 |
| Canary negatif diblokir | canary_runs kelas negatif | p-chart, binomial eksak | 50 run negatif | WASPADA tidak boleh di bawah 1 dari 10, INVESTIGASI tidak boleh di atas 4 dari 10 |
| Kalibrasi: escape kritis | calibration_report.json | Nol-toleransi | - | Tetap 0 |
| Kalibrasi: delta false-blocker | Laporan CI per versi | Delta terhadap baseline versi | 4 run kalibrasi pada versi aktif | WASPADA minimal +2 pp, ROLLBACK tetap +10 pp |
| Laju TIDAK VALID | v_validasi_nyata | p-chart dua arah | 300 validasi | WASPADA minimal ±5 pp |
| Rujukan fiktif | runs.jsonl, tahap cek_mekanis | p-chart | 2.000 rujukan | FREEZE dan ROLLBACK tetap 5% |
| Kesepakatan 3/3 | runs.jsonl, tahap agregasi | p-chart arah turun | 100 temuan pemblokir | INVESTIGASI tidak boleh lebih longgar dari −15 pp |
| Ketidaksepakatan S1/S2 | runs.jsonl, tahap gabung_s1s2 | p-chart | 150 observasi | - |
| Output tidak lengkap | runs.jsonl, cek_mekanis percobaan pertama | p-chart | 300 panggilan | INVESTIGASI tidak boleh di atas 10% |

## Batas gerak per minggu

- Mengetatkan (ambang turun, lebih sensitif): otomatis, maksimal 20%
  relatif dari ambang saat ini per minggu.
- Melonggarkan (ambang naik): maksimal 10% relatif per minggu, dan wajib
  disetujui manusia. Persetujuan dicatat di thresholds_changelog.jsonl.
- Ambang hasil hitungan selalu dipotong ke pagar keras di tabel.

## Guardrail supaya tidak overfit ke noise

1. Baseline gabungan bergulir 12 minggu. Baseline dihitung dari total
   kejadian dan total sampel selama 12 minggu, bukan dari rata-rata
   mingguan.
2. Minggu sepi tidak dihitung. Minggu dengan n di bawah 25% dari
   rata-rata mingguan tidak masuk baseline, dan ambang minggu sebelumnya
   dipakai lagi.
3. Minggu yang tidak sehat dikeluarkan. Ini mencakup minggu dengan
   freeze, rollback, perubahan versi judge, atau perubahan model. Datanya diberi bendera dan dikeluarkan dari baseline sampai dua minggu setelah kejadian itu.
4. Lantai p0. p0 = max(p0_estimasi, 1/n_baseline). Dengan begitu, baseline
   yang kebetulan nol kejadian tidak membuat ambang menyusut ke nol.
   Pagar keras di atas juga membatasi.
5. Histeresis. Ambang hanya berubah kalau kandidat baru berbeda lebih
   dari 10% dari ambang saat ini selama dua minggu berturut-turut.
6. Holdout tidak pernah dipakai untuk mengkalibrasi ambang. Sumber
   datanya hanya produksi, canary, dan set tuning.
7. Setiap perubahan ambang dicatat. Isinya: tanggal, metrik, ambang lama
   dan baru, p0, n, minggu yang dikeluarkan, dan siapa yang menyetujui.
   Laporan mingguan monitor menampilkan semua perubahan ambang.
