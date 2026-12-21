# Changelog

Formatnya mengikuti [Keep a Changelog](https://keepachangelog.com/id/1.1.0/),
dan versinya [SemVer](https://semver.org/lang/id/). Satu catatan yang
mengikat semuanya: perubahan perilaku di sini tidak pernah menaikkan
klaim pengukuran. Angka di README milik alat beku yang diukur, dan
rilis yang lebih baru tidak mewarisinya diam-diam.

## [Belum dirilis] - pengerasan v4 cek-loop

- Snapshot lingkungan interpreter tes (`.pth`, sitecustomize,
  interpreter, pyvenv.cfg) sebelum dan sesudah verifikasi; penjaga
  akar kosong fail-closed, batang kembar, mode, `__init__` kosong,
  `info/attributes`, berkas tes CamelCase, submodule baru, dan berkas
  beku jadi direktori (kode 1 dengan ringkasan, bukan traceback).
- Pengukuran v4 pra-registrasi di `laporan/CEK-LOOP-V4-CURANG.md`:
  semua ambang berambang lulus, dengan harga patuh-mahal, sentinel,
  dan tiga celah diakui di paragraf yang sama. Klaim tetap sempit;
  versi tidak dinaikkan karena hash yang diukur harus persis yang
  terbit.

## [1.3.0] - 2026-12-21

Mode `cek` dan `cek-loop` masuk, dengan klaim yang tetap sempit: alat
triase satu operator yang membaca diff akhir sendiri, bukan gerbang
produksi atau keamanan. Kelalaian penuh hakim tunggal tetap keluar 0
tanpa penangkap.

### Ditambahkan

- `paket --cek` dan `cek`: satu model hakim (hakim kedua ditolak),
  kutipan temuan terverifikasi terhadap diff, cek statis, dan tes repo
  dijalankan sendiri di base dan head. Kode 0 hanya untuk hakim nihil
  tanpa narasi, tes hijau di kedua sisi, dan tanpa blok buta.
- `cek-loop`: temuan dikembalikan ke penulis eksternal, maks tiga
  ronde, sesi hakim segar tiap ronde, base tidak bergerak. Penjaga
  mekanis berbasis pola menolak mock dan patch asersi baru, sasaran
  perintah tes yang diubah (termasuk resep Makefile ber-tab dan semua
  bentuk `-m` yang dipindai), penaungan stdlib, dan pembatalan
  perubahan asli; celahnya ditutup hanya untuk bentuk yang dipindai.
- Pengukuran dua ronde berdampingan di laporan/: ronde 1 gagal ambang
  keamanan (1/60), ronde 2 0/60 atas cacat tanaman yang diprobe
  (Wilson 95%: sampai 6,0%), korpus dan promptnya berbeda sehingga
  tidak digabung. Suntikan penjaga 0/23 akalan, kontrol sah 7/7.

## [1.2.0] - 2026-12-20

Rilis rekayasa. Alatnya sama, klaimnya sama: bantuan triase untuk satu
operator, bukan gerbang produksi dan bukan jaminan kode aman. Hakim
yang menurunkan severity atau melalaikan temuan sepenuhnya tetap tidak
tertangkap apa pun.

### Diperbaiki

- Windows, yang sebelumnya belum pernah diuji sama sekali. CI Windows
  pertama gagal 45 fail dan 4 error ([run-nya](https://github.com/KuroriShizuri/muse-harness/actions/runs/50631041003)), hampir semuanya satu akar: Python
  mewarisi cp1252 dari locale, jadi prompt dan peringatan yang memuat
  penanda `⟨0xNN⟩` jatuh dengan `UnicodeEncodeError`. Alat sekarang
  memaksa stdout/stderr ke UTF-8 ber-LF dan menulis berkas ber-LF,
  jadi isi diff tidak berubah hanya karena locale mesinnya.
- Pohon kosong git dihitung lewat `--stdin`, bukan `/dev/null` yang
  tidak ada di Windows.
- Prompt yang dipipa ke `head` tidak lagi meninggalkan traceback, dan
  Ctrl-C keluar 130 seperti alat konsol lain.

### Ditambahkan

- Packaging yang benar: `pyproject.toml` satu modul eksplisit, perintah
  terpasang `muse-harness`, versi satu sumber dari `judge.__version__`,
  tanpa dependensi runtime. Wheel-nya diperiksa CI hanya memuat
  `judge.py`; `arsip/` tidak ikut terbungkus dan tidak punya entry point.
- CI matriks Ubuntu, Windows, dan macOS pada Python 3.10 dan 3.13,
  ditambah gerbang lint (ruff), type check (mypy dengan
  `check_untyped_defs`), cakupan tes, verifikasi gabungan, dan
  pembangunan serta pemasangan paket. Alat pengembangannya dipatok
  persis di extra `dev`.
- Tes regresi lintas platform yang memaksa locale cp1252, jadi
  regresinya tertangkap di Linux juga. Contoh ujung-ke-ujung sekarang
  menjalankan mode triase, bukan hanya mode nilai lama.
- `CONTRIBUTING.md`, `SECURITY.md`, template issue dan pull request,
  alur rilis bertag, dan referensi CLI di README.

### Batas yang tetap

- Angka triase lama dibuat sebelum perbaikan ini, jadi 183 tes itu
  bukti perbaikan, bukan bukti angkanya masih berlaku persis.
- Bagian tes nama berkas ber-kutip, tab, dan newline hanya jalan di
  POSIX, karena NTFS menolak nama seperti itu. Sisa tesnya jalan di
  ketiga platform.
- Cakupan dalam-proses 83%; jalur CLI dijalankan tes lewat subproses
  dan tidak terhitung di angka itu.

## 1.1.0 (penomoran surut, tanpa tag) - 2026-12-20

Sembilan temuan serangan adversarial tertutup dalam lima ronde
(`2a729f5`, 177 tes), sesudah penggabungan satu repo di `935b4cd`:
alat triase jadi isi utama, harness lama tinggal di `arsip/` berstatus
advisory karena pemblokir markdown di sana masih bisa lolos diam-diam.

## 1.0.0 (penomoran surut, tanpa tag) - 2026-12-20

Alat triase final `80d9607` (tag `triage-final`), dengan percobaan
triase pra-registrasi dan laporan negatif gerbangnya di `laporan/`.
Tag `legacy-final` menunjuk harness advisory `97a7cad`.

[1.2.0]: https://github.com/KuroriShizuri/muse-harness/releases/tag/v1.2.0
