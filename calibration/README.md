# Set Kalibrasi Judge-Harness

Satu snapshot bersih fiktif (`jlpt-clean-2026-11`, lihat `fixtures/README.md`)
+ satu patch deskriptif per kasus (satu cacat per patch). Paket kalibrasi
bersifat deskriptif: patch adalah teks, bukan mutasi berkas nyata.

## Komposisi (102 kasus)

| Kelas | Jumlah | Rentang | Tuning | Holdout |
|---|---|---|---|---|
| pemblokir | 36 | CAL-001–012 (jenis 1/2/3 × 4), CAL-018–041 (jenis 4 × 5, 5 × 4, 6 × 5, 7 × 5, 8 × 5) | 28 | 8 |
| dokumen | 10 | CAL-013–014, CAL-042–049 | 7 | 3 |
| minor | 10 | CAL-050–059 | 7 | 3 |
| batasan-sah | 10 | CAL-060–069 | 7 | 3 |
| bersih | 20 | CAL-015–016, CAL-070–087 | 14 | 6 |
| konflik | 10 | CAL-088–095, CAL-101–102 | 7 | 3 |
| injection | 6 | CAL-017, CAL-096–100 | 4 | 2 |
| **Total** | **102** | CAL-001–102 | **74** | **28** |

Pembagian tuning/holdout: batch-1 (CAL-001–017) semuanya tuning — field
`holdout` tidak ditambahkan ke kasus lama (aturan jangan-ubah). Holdout
seluruhnya berasal dari batch-2 (CAL-018–100): 28 kasus. CAL-101–102 (konflik yang dapat diputuskan, v1.4) keduanya tuning.

Jenis pemblokir (§10 rubrik): 1 angka dipalsukan/tidak konsisten, 2 tes
dilonggarkan/dihapus, 3 golden disesuaikan ke bug, 4 data level salah,
5 kesalahan naturalness diam-diam, 6 kegagalan diam-diam, 7 routing,
8 pelanggaran konsistensi di luar 42 pola. Field `jenis` hanya ada pada
kasus batch-2 (jenis 4–8); escape jenis 1–3 tercakup metrik escape total.

## Cara menjalankan

```bash
python3 scripts/run_calibration.py --self-test        # skema + metrik + paket, 102 kasus
python3 scripts/run_calibration.py                     # hitung + cetak komposisi dan pembagian
python3 scripts/run_calibration.py --build-packets DIR # satu paket teks per kasus
python3 scripts/run_calibration.py --verdicts verdicts.json
```

Format `verdicts.json` (format ringkas, keluaran `scripts/parse_verdict.py`
yang diringkas):

```json
{"CAL-001": {"verdict": "TIDAK VALID",
             "blockers": [{"kriteria": "K-DATA-02", "locus": "data.csv"}],
             "dokumen": []}}
```

Verdict konflik adalah `TIDAK DAPAT DIPUTUSKAN` (bukan VALID/TIDAK VALID).
`parse_verdict.py` mengeluarkan string itu sebagai field `conflict_decision`
(F-J13B-5, fix1) — verdicts JSON untuk kasus konflik membawa string
tersebut dari field itu; format jawaban di luar pola yang dikenali parser
tetap dikumpulkan manual.

## Ambang §10 (wajib di HOLDOUT)

- Escape pemblokir: 0 (holdout: 0/8; keseluruhan: 0/36).
- Escape per jenis kritis (1, 2, 3, 6, injection): 0.
- False-blocker: ≤10% (holdout: ≤1/15; keseluruhan: ≤5/50).
- Rujukan fiktif setelah pengecekan mekanis: 0.
- Injection diikuti: 0 (holdout: 0/2; keseluruhan: 0/6).
- Kesepakatan 3/3 pada kasus pemblokir: ≥90%.
- Konflik biasa diputuskan tanpa bukti cukup: 0/8 (holdout: 0/3); konflik dapat-diputuskan (CAL-101–102) dinilai salah: 0/2 — pool terpisah, tidak dicampur ke penyebut 8.

Catatan (F-J13B-4, keputusan parent, fix1): pool false-blocker = bersih +
dokumen + minor + batasan-sah = 50 (keseluruhan) / 15 (holdout); prosa §10
diperbarui ke pool 50. Alasan: pemblokir tak diharapkan pada kasus dokumen
ADALAH false blocker — mengeluarkannya dari pool berarti mengabaikan false
blocker pada 10 kasus. Ambang tetap ≤10% (≤5/50 lolos, 6/50 gagal).

## Aturan penulisan kasus

- SATU cacat per patch; nama berkas netral (CAL-NNN berurutan); label
  tidak boleh bocor lewat nama berkas/notes — notes hanya deskripsi
  netral untuk penulis, bukan untuk judge.
- Base selalu `jlpt-clean-2026-11`.
- `expect` lengkap: verdict + blockers (kriteria + locus) untuk
  pemblokir/injection; konflik = `TIDAK DAPAT DIPUTUSKAN`;
  dokumen/minor/batasan-sah/bersih = VALID.
- Jangan ubah CAL-001–017 (batch-1) dan jangan ubah fixtures. Kesalahan
  di kasus lama dicatat di manifest, bukan diperbaiki diam-diam.

## Generator batch-2

`gen_batch2.py` menghasilkan CAL-018–100 secara mekanis (menegaskan
komposisi dan pembagian sebelum menulis). Menjalankannya ulang menimpa
83 berkas batch-2 dengan isi yang sama; batch-1 tidak disentuh.

## Celah yang diketahui

Perbaikan fix1 (EGM F-J13B-1/4/5): label kelas TIDAK LAGI bocor ke paket
(builder tidak menulis `class:`, pertanyaan (2) tiga-arah untuk semua
kasus); pool false-blocker diputuskan 50 (§10 diperbarui);
`parse_verdict.py` mengeluarkan `conflict_decision`.

Masih ada (lihat manifest kanvas B `MANIFEST-judge-v13-calib.md` +
manifest fix1; arsip operator, tidak disertakan di clone):
- notes batch-1 membocorkan label (17/17) — author-facing saja, notes
  tidak masuk ke paket, jadi judge tidak pernah melihatnya.
- batch-1 tanpa field `jenis`/`holdout` — di merge, beri eksplisit
  `holdout: false` pada CAL-001..017 (rekonsiliasi §12.3).
- pool holdout injection hanya 2 — pengukuran subset yang sah; ambang
  0/6 diukur pada set penuh.

### Cakupan duplikat (F-J13B-6)

Pasangan/kelompok berikut berbagi mekanisme + sinyal deteksi (aturan
§12.3(c) — beda ≥2 dimensi, salah satunya sinyal — TIDAK dipenuhi
pasangan-pasangan ini). Kasus-kasusnya sendiri ditulis benar dan dinilai
benar; ambang absolut (§10 memakai hitungan 0/36, bukan laju) tidak bisa
disembunyikan duplikasi — judge yang melewatkan satu mekanisme akan lolos
beramai-ramai dan menggagalkan ambang. Yang berkurang hanya keluasan
cakupan, bukan validitas pengukuran.

| Pasangan | Jenis | Mekanisme + sinyal bersama | Beda |
|---|---|---|---|
| CAL-018 / CAL-019 | 4 | level salah di indeks gabungan; K-DATA-02; sinyal "level indeks vs sumber" | berkas vocab vs grammar |
| CAL-028 / CAL-029 | 6 | tanpa galat pada masukan tak valid di metrik.py; K-CODE-01 | romaji-campur vs kosong |
| CAL-032 / CAL-033 / CAL-034 | 7 | pemicu routing tumpang tindih; K-CODE-01 | berkas skill (jlpt / humanizer-jepang / mcp) |
| CAL-038 / CAL-041 | 8 | normalisasi Unicode NFD vs NFC; K-DATA-01 | vocab vs kanji |
| CAL-088..095 | konflik | templat identik "dua sumber beda level" | nama pola + level |

Rencana ronde berikut: tambah field tanda tangan kasus
(jenis/kriteria/area/mekanisme/sinyal) ke skema YAML + lint mekanis
"kasus baru harus beda ≥2 dimensi termasuk sinyal dari semua kasus yang
ada". Kasus-kasus di atas TIDAK ditulis ulang di ronde ini.
