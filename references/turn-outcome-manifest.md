# Manifest turn-outcome eksplisit

Diadopsi 2026-12-12 dari pola harness agen populer (turn outcome
terstruktur): setiap turn/run eksperimen judge berakhir dengan
manifest mesin `turn-outcome/1`, bukan narasi bebas. Ini pola
termurah dengan nilai tertinggi: kegagalan diam (berkas hilang,
hash berubah, kiriman tidak sampai, sukses diklaim padahal
cakupan kurang) menjadi tertangkap mekanis.

## Field wajib

| Field | Arti |
|---|---|
| `success` | bool eksplisit; tidak ditebak dari teks |
| `stop_reason` | enum: `selesai`, `gagal-uji`, `gagal-egm`, `gagal-baterai`, `timeout`, `dibatalkan`, `terblokir` |
| `files[]` | `path` + `sha256` + `bytes`, dihitung mekanis |
| `coverage` | `expected` / `delivered` / `missing` / `extra` |
| `delivery_verification` | `method` + `ok` + `checked_at`; bukti sampai, bukan sekadar terkirim |

## Aturan

- `success=true` hanya sah bila `stop_reason=selesai`,
  `coverage.missing` kosong, dan `delivery_verification.ok=true`.
- Kegagalan jujur (`success=false` + stop_reason kegagalan)
  adalah manifest sah; yang ditolak adalah struktur bohong.
- Hash dihitung ulang saat verifikasi; berkas berubah sesudah
  manifest ditulis = tidak sah.
- Manifest ditulis per eksperimen di folder hasilnya
  (`manifest-turn-outcome.json`) dan diverifikasi sebelum
  laporan dianggap selesai.

## Alat

`scripts/turn_outcome.py` — `tulis`, `verifikasi`, `--self-test`
(30 pemeriksaan). Terdaftar di `SCRIPTS_SELF_TEST`
`ci_calibration.py` sehingga baterai penuh menjaganya.
