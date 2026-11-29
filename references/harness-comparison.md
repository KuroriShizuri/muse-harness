# Membandingkan dua versi harness (v1.3)

Untuk pemilik harness yang tidak tahu cara membandingkan dua versi:
alatnya satu perintah, dua versi masuk, laporan perbandingan + putusan
keluar. Tidak perlu paham isi skripnya — baca tabel dan satu baris
putusan di laporan.

## Apa yang dibandingkan

Alat `scripts/compare_harness.py` menjalankan **baterai mesin yang sama**
di kedua versi, lalu membandingkan angkanya:

| Yang diukur | Dari mana |
|---|---|
| Self-test `run_judge.py` (jumlah pemeriksaan) | `run_judge.py --self-test` |
| Self-test `ci_calibration.py` (jumlah pemeriksaan) | `ci_calibration.py --self-test` |
| Escape / false-blocker / injection / konflik atas verdicts sempurna | `run_calibration.py` (skor in-process dari `expect` tiap kasus) |
| Ambang §10 pada set penuh dan pada holdout | `rc.thresholds()` |
| 4 varian negatif (escape, injection dilewatkan, konflik diputuskan, false-blocker) — keempatnya HARUS gagal ambang sebagai desain | Varian verdicts yang sengaja dirusak |
| Paritas Python/Rust | `diff_test.py` (bila tersedia) |
| Hash `references/rubric_v1.2.yaml` + perbedaan berkas + waktu tiap tahap | Dihitung langsung |

Kedua versi TIDAK PERNAH diubah: alat hanya membaca, lalu menjalankan
baterai atas **salinan** di direktori kerja sementara. `runs.jsonl` ASLI
kedua versi dicek hash-nya sebelum menyalin dan sesudah baterai selesai,
lalu dilaporkan — baterai offline tidak mencatat run judge palsu.

## Kapan dipakai

- **Sebelum merge**: bandingkan kanvas perbaikan dengan skill kanonik.
  Kalau putusannya REGRESI, jangan merge.
- **Sebelum rilis**: bandingkan versi yang akan dirilis dengan versi
  yang sedang berjalan (mis. v1.2 vs v1.3).
- **Setelah port Rust**: bandingkan tree Python-lama dengan tree yang
  Rust-nya baru di-port — paritas `diff_test.py` ikut dibandingkan.
- **Kapan saja ragu**: satu perintah, tanpa biaya kredit Kiro (mode
  offline tidak memanggil judge/LLM sama sekali).

## Perintah

```bash
# Kanvas vs kanonik (uji kontrol: salinan identik harus SAMA)
python3 scripts/compare_harness.py \
  --a <dir-kanvas> --b <dir-kanonik>

# Dua checkout versi (mis. v1.2 vs v1.3)
python3 scripts/compare_harness.py --a ~/muse-harness-v12 --b ~/muse-harness-v13

# Simpan laporannya ke berkas tertentu
python3 scripts/compare_harness.py --a <dir-A> --b <dir-B> \
  --out perbandingan-v12-vs-v13.md

# Self-test alat ini (kanvas vs kanvas + kanvas vs tree bukan-harness)
python3 scripts/compare_harness.py --self-test
```

Laporan markdown ditulis ke `--out` (default:
`comparison-<A>-vs-<B>.md` di direktori kerja saat ini) DAN dicetak ke
stdout. Durasi: satu perbandingan penuh memakan ~7–15 menit (terukur:
demo 418,7 dtk, kontrol 914,7 dtk; self-test `run_judge.py` +
`ci_calibration.py` yang dominan) — itu wajar, karena yang diukur
adalah baterai sungguhan, bukan tebakan.

## Cara membaca tabel + putusan

Laporan memuat satu tabel per baris metrik gerbang:

| Metrik | A | B | Delta | Status | Keterangan |
|---|---|---|---|---|---|
| self-test run_judge.py (pemeriksaan) | 124 | 124 | 0 | sama | — |
| escape (verdicts sempurna) | 0 | 1 | 1 | memburuk | — |

Status tiap baris: `membaik` / `memburuk` / `sama` /
`tidak_dapat_dinilai` (tahapnya tidak bisa dijalankan di KEDUA sisi —
satu sisi gagal menghasilkan `memburuk`/`membaik`, bukan
`tidak_dapat_dinilai`). Kolom Keterangan menjelaskan bila ada yang
tidak biasa (mis. "keduanya gagal menjalankan tahap").

**Putusan** (satu baris di atas laporan):

- `SAMA` — semua metrik gerbang identik DAN semua terukur. Aman dilanjutkan.
- `LEBIH BAIK` — ada gerbang yang membaik, tidak ada yang memburuk, dan
  semua gerbang terukur.
- `REGRESI` — ada gerbang yang memburuk. Jangan merge/rilis sebelum
  diperbaiki. Lihat baris yang berstatus `memburuk` untuk tahu apa yang
  rusak.
- `TIDAK DAPAT DIBANDINGKAN` — salah satu tree bukan tree harness
  (berkas inti hilang), mode live diminta tapi tidak ada backend judge,
  ATAU ada gerbang yang tidak terukur di kedua sisi. Bukan regresi —
  perbandingannya yang tidak sah.

**Exit code**: 0 bila LEBIH BAIK/SAMA, 1 bila REGRESI, 2 bila TIDAK
DAPAT DIBANDINGKAN. Jadi bisa dipakai di CI: `compare_harness.py ... ||
exit 1` menggagalkan merge bila regresi.

Bagian "Info (bukan penentu putusan)" memuat hash rubrik, jumlah
berkas, waktu tiap tahap, dan bukti `runs.jsonl` tidak berubah.
Perbedaan berkas (ditambah/dihapus/berubah di root + `scripts/` +
`references/` — termasuk `SKILL.md`) dicantumkan supaya jelas apa yang
berbeda di antara kedua versi — tapi putusan hanya ditentukan metrik
gerbang, bukan jumlah berkas yang berubah.

## Perbandingan live (penilaian judge nyata)

Mode `--live` menjalankan SATU penilaian judge nyata yang sama di
kedua versi (N=1, satu paket kecil yang sama, kasus kalibrasi pemblokir
dengan verdict harapan yang diketahui) — dan membandingkan apakah
verdict-nya benar di tiap versi.

```bash
python3 scripts/compare_harness.py --a <dir-A> --b <dir-B> --live
```

**Saat ini mode live selalu gagal eksplisit (exit 2)**: tidak ada
backend judge otomatis di harness — `kiro-web`/`manual` butuh manusia
yang menempel paket ke Kiro web. Alat ini tidak pernah pura-pura
membandingkan; tanpa backend, ia berhenti dengan pesan yang jelas.

Cara membandingkan live secara manual (bila dibutuhkan):

1. Di tiap versi, bangun paket yang sama:
   `python3 scripts/run_judge.py spec.json --preflight preflight.json
   --backend kiro-web --model "Opus 5.5" --project <nama> --version
   <versi> --packet-out paket-live.txt` (exit 3 = menunggu verdict).
2. Tempel paket itu ke sesi judge yang sama, simpan teks verdict-nya.
3. Parse + catat dengan `--verdict-file verdict.txt` di tiap versi.
4. Bandingkan verdict kedua versi dengan verdict harapan kasus itu
   (kasus pemblokir → TIDAK VALID). Benar di A tapi salah di B =
   regresi penilaian; benar di keduanya = sama.

## Apa yang TIDAK dibandingkan alat ini

- **Kualitas penilaian judge terhadap kasus baru.** Baterai offline
  memakai verdicts sempurna (dari `expect`) — ia menguji apakah
  *mesin* (skor, ambang, parser, paritas) bekerja, bukan apakah judge
  menilai kasus baru dengan benar. Itu butuh mode `--live` + kasus
  holdout yang belum pernah dilihat judge.
- **Biaya kredit Kiro.** Biaya adalah ranah model biaya
  (`references/validation-cost-model.md`), bukan alat ini. Dua versi
  bisa sama-sama benar tapi berbeda biaya — alat ini tidak melihatnya.
- **Isi dokumen/skill di luar metrik.** Perubahan kata-kata di rubrik
  atau referensi yang tidak mengubah angka baterai tidak muncul sebagai
  REGRESI/LEBIH BAIK — tapi muncul di daftar perbedaan berkas dan di
  hash rubrik (bila `rubric_v1.2.yaml` berubah, hash-nya berubah).

## Batasan (jujur)

- Baterai offline menguji MESIN, bukan judge. Putusan SAMA tidak
  berarti "judge akan menilai sama baiknya di kasus baru" — hanya
  berarti mesinnya berperilaku sama di baterai yang diukur.
- Satu paket live (N=1) bukan bukti statistik. Untuk klaim kualitas
  penilaian, jalankan set kalibrasi penuh + holdout, bukan satu kasus.
- Perbandingan hanya sah bila kedua tree memakai skema kasus kalibrasi
  yang sama (kasus `CAL-*` + `expect`). Tree dari skill lain (mis.
  tree JLPT) ditolak dengan TIDAK DAPAT DIBANDINGKAN, bukan dibandingkan
  paksa.
