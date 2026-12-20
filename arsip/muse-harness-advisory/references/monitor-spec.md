# Spesifikasi monitor.py (ronde 6 Q2 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diimplementasikan dan belum diuji. Ambang = tabel Q9 ronde 5.

## Sumber data

- `state/harness.db` (tabel Q3 + view `v_validasi_nyata`).
- `runs.jsonl` (event tahap: cek mekanis, S1/S2, model_id).
- `calibration_report.json` terbaru dari CI.

## Jendela (dihitung per query, monitor tidak menyimpan state sendiri)

- **Jendela kerja:** 30 validasi nyata terakhir (canary tidak dihitung), status SELESAI.
- **Baseline:** validasi nyata 90 hari terakhir, dikurangi 30 validasi jendela kerja (supaya jendela tidak membandingkan dirinya sendiri). Hanya validasi yang `judge_bundle_hash`-nya tidak pernah terkena freeze atau rollback.
- **Canary:** 10 canary negatif terakhir + semua canary positif sejak laporan terakhir.

```python
@dataclass
class Jendela:
    validasi: list[Row]          # 30 terakhir
    baseline: list[Row]          # 90 hari minus jendela
    canary_neg: list[CanaryRow]  # 10 terakhir
    canary_pos_baru: list[CanaryRow]
    events: list[dict]           # runs.jsonl untuk job_id di jendela
    kalibrasi: dict | None       # laporan terbaru + baseline versi aktif

@dataclass
class HasilMetrik:
    nama: str
    nilai: float | None
    baseline: float | None
    n: int
    level: Literal["OK","DATA_KURANG","WASPADA","INVESTIGASI","FREEZE","ROLLBACK"]
    detail: str
```

Semua metrik berbentuk `f(j: Jendela, cfg) -> HasilMetrik`. Ambang disimpan di
`monitor.yaml`, nilainya sama dengan tabel Q9 ronde 5.

## Fungsi per metrik

| Fungsi | Rumus | n minimum |
|---|---|---|
| canary_pos_escape | Jumlah ESCAPE dengan terkonfirmasi=1 di canary_pos_baru | 1 |
| canary_neg_false_block | Jumlah FALSE_BLOCK di 10 canary negatif terakhir, plus deteksi 2 berturut-turut | 5 |
| kalibrasi_escape_kritis | Diambil dari laporan CI terbaru | - |
| kalibrasi_false_block_delta | False-blocker laporan terbaru dikurangi baseline versi aktif, dalam poin persen | - |
| laju_tidak_valid | Selisih poin persen proporsi TIDAK_VALID jendela vs baseline | 30 (jendela), 50 (baseline) |
| rujukan_fiktif | Rujukan dibuang cek mekanis ÷ total rujukan, dari event cek_mekanis | 200 rujukan |
| kesepakatan_3of3 | Temuan pemblokir dukungan 3/3 ÷ temuan pemblokir dukungan ≥1/3 (validasi N=3), bandingkan dengan baseline | 10 temuan |
| s1s2_tidak_sepakat | Observasi S1 ≠ S2 ÷ observasi yang dikirim ke panggilan 2 (pakai 30 observasi terakhir, bukan 30 validasi — validasi rilis jarang) | 30 observasi |
| output_tidak_lengkap | Panggilan judge gagal cek skema/cakupan pada percobaan pertama ÷ total panggilan | 30 panggilan |
| model_id_berubah | model_id di event terbaru berbeda dari yang di-pin di config/model.yaml | 1 |

n di bawah minimum → DATA_KURANG, tidak memicu apa pun. Pengecualian: canary
positif dan model_id tetap aktif pada n=1.

## Jadwal dan tindakan

- Setiap hari: metrik canary + model_id_berubah.
- Setiap minggu: semua metrik + tulis laporan.
- Pemicu kejadian (canary positif lolos, model berubah) diproses langsung oleh
  `canary.detect`, tanpa menunggu jadwal monitor. Monitor hanya memastikan
  pemicunya tidak terlewat — mis. ada escape terkonfirmasi tetapi freeze tidak
  aktif → monitor memanggil freeze sendiri.

| Level | Tindakan otomatis | Butuh manusia |
|---|---|---|
| WASPADA | Dicatat di laporan | Tidak |
| INVESTIGASI | Dispatch CI kalibrasi set tuning, sampel 10 verdict terbaru masuk antrean tinjauan, dibuat tiket | Ya, untuk menutup tiket |
| FREEZE | canary.freeze(alasan, versi_tersangka) | Ya, untuk unfreeze |
| ROLLBACK | Otomatis HANYA bila ketiga syarat terpenuhi: versi aktif berubah dalam 14 hari terakhir, versi sebelumnya lulus kalibrasi, pemicunya terjadi setelah versi baru aktif. Bila tidak, monitor membuat usulan rollback dan sistem tetap freeze. | Ya, bila rollback tidak otomatis |

Ambang FREEZE/ROLLBACK (sama dengan Q9 ronde 5): FREEZE = canary positif
lolos dan terkonfirmasi, atau kalibrasi mingguan punya escape kritis ≥1.
ROLLBACK = >4 dari 10 canary negatif diblokir, false-blocker kalibrasi naik
+10 poin persen, rujukan fiktif >5%, atau model berubah lalu gagal gerbang
kalibrasi.

## Format laporan mingguan

Ditulis ke `reports/monitor/2026-W48.md` dan `.json`. Isi: versi aktif
(judge-v1.3.0, bundle hash), model (pin cocok: ya/tidak), freeze aktif,
tiket investigasi terbuka, tabel metrik (nilai, baseline, n, level), tindakan
minggu ini, perubahan sejak minggu lalu.
