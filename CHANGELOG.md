# Changelog

Formatnya mengikuti [Keep a Changelog](https://keepachangelog.com/id/1.1.0/),
dan versinya [SemVer](https://semver.org/lang/id/). Satu catatan yang
mengikat semuanya: perubahan perilaku di sini tidak pernah menaikkan
klaim pengukuran. Angka di README milik alat beku yang diukur, dan
rilis yang lebih baru tidak mewarisinya diam-diam.

## [1.4.1] - 2026-12-22

### Diperbaiki

- P-1R2, kutipan potongan baris di `cek-loop` (vonis Opus atas
  v5b): pelacakan P-1R masih menormalisasi potongannya sendiri,
  jadi potongan pendek, berprefiks `-`/`+`/spasi, dan potongan
  komentar atau judul Markdown dilacak tanpa pernah bisa cocok
  dan penahannya lepas walau barisnya tidak berubah, bahkan
  lebih longgar daripada kunci lama 2e01407 untuk kutipan yang
  persis sama. Sekarang tiap baris kutipan diresolusikan dulu ke
  baris diff utuhnya atas teks mentah, yang tidak teresolusi
  menahan tanpa syarat, dan kunci lama (kriteria, tuple kutipan)
  hidup lagi sebagai syarat tahan tambahan. M-4 yang murah ikut
  dikerjakan: setiap kode 0 yang punya riwayat penahan, termasuk
  hakim nihil, mencetak `PERINGATAN PENAHAN LAMA` dan mencatat
  baris yang masih ada, tidak teresolusi, atau baru hilang di
  ringkasan tanpa mengubah kode keluarnya, dan sinyal
  `kriteria_turun` untuk penurunan yang dilepas kembali ada.
  Harga ketersediaannya ditulis lengkap di README dan `klaim`
  (ekor baris, baris tetangga kutipan multi-baris, pemotongan
  `//`, baris terhapus yang kembali sebagai konteks, kutipan
  ambigu), brief penulis dibalik urutannya jadi bukti di diff
  dulu, M-3 masuk `batas_penjaga`, dan klaim bahwa salah tebak
  pemindai komentar selalu menahan dikoreksi: sisipan seperti
  `return 0 // 1 or a - b` melepas penahan yang perilakunya
  identik. Tesnya `tests/test_p1r2_potongan.py`; kelima kasus
  potongan dan ambigu keluar kode 0 di salinan v5b dan kode 5
  sekarang.
- P-1R, penurunan severity di `cek-loop` (vonis Opus ulang atas
  2e01407): kunci lama menuntut kesamaan kriteria dan seluruh tuple
  kutipan dengan `Pemblokir` sebelumnya, jadi relabel kriteria,
  kutipan yang bergeser ke baris tetangga, `Dokumen` atau kriteria
  integritas yang turun ke `Minor`, dan sentuhan kosmetik berupa
  komentar masih keluar kode 0 walau baris produksinya tidak berubah
  secara perilaku. Sekarang tiap baris kutipan temuan yang menahan
  (`Pemblokir`, `Dokumen`, dan 4 kriteria integritas) dilacak tanpa
  label kriteria maupun severity, dan jalur `Minor`-saja ditahan
  selama salah satu baris itu, sesudah prefiks diff, whitespace, dan
  komentar dibuang, masih ada di diff `base..head` saat ini. Kutipan
  `Minor` yang baru tidak ikut menentukan apa pun. Bentuk penuh
  baris ikut disimpan supaya baris yang isinya memang komentar atau
  judul Markdown tidak lenyap, dan pagar di dalam string tidak
  dibuang sebagai komentar. Kelima masukan vonis dikunci tes hakim
  terskrip (`tests/test_p1r_penurunan.py`, semuanya keluar 0 di kode
  lama dan 5 sekarang) bersama dua kontrol sah; penulisan ulang
  yang setara secara perilaku tetap tidak dikenali dan dicatat
  sebagai batas, bukan diklaim tertangkap. Jejak penurunannya awet
  lintas ronde (daftar kejadian yang hanya bertambah, bukan penanda
  yang ditimpa), disebut di `berhenti_karena`, baris `CATATAN MINOR`
  atau `PENURUNAN SEVERITY DITAHAN` di stdout, dan brief penulis
  berikutnya menyebut baris lama mana yang masih menahan.
- M-1R: snapshot lingkungan yang tidak lengkap sekarang punya tes
  yang mengunci kode 10 secara terisolasi (kanari operator wajib
  gagal dan memang terpakai, tumpuk beku hijau, jadi satu-satunya
  sebabnya snapshot), dan konversinya disebut apa adanya di
  `berhenti_karena` serta `klaim` ringkasan. Klaim `--kanari-cmd`
  sebagai jalan suite bukan Python menuju 0 salah dan diperbaiki di
  README, catatan 1.4.0 di bawah, bantuan CLI, dan alasan verifikasi
  akhir: kanari hanya menutup kejujuran runner, jadi suite bukan
  Python, `sh run.sh`, `make test`, `env python3`, dan jalur
  interpreter relatif tidak pernah keluar 0. Definisi
  `snapshot_lengkap=True` juga ditulis jujur di README dan
  `batas_penjaga` — ia hanya berarti query `sysconfig` ke interpreter
  pertama berhasil, jadi delegasi ke venv lain (`tox`,
  `run_tests.py`) tidak terpantau.
- Catatan yang tertinggal dari ronde v5: `_jalankan_satu_sisi`
  menambah `PYTHONNOUSERSITE=1`, `PYTHONDONTWRITEBYTECODE=1`, dan
  `PYTHONPYCACHEPREFIX` sementara, dan fungsi itu dipakai mode `cek`
  mandiri juga, bukan cuma verifikasi akhir `cek-loop`. Dampak
  praktisnya hampir nol, tetapi tes repo di `cek` sekarang berjalan
  tanpa user site-packages dan tanpa menulis bytecode ke pohonnya.

## [1.4.0] - 2026-12-21

### Ditambahkan

- Verifikasi akhir `cek-loop` sesudah kode 0 pada ronde perbaikan maupun
  jalur `Minor`-saja (termasuk ronde 0): tes, konfigurasi, dan sasaran
  perintah tes dikembalikan persis ke head awal lalu perintah tes operator
  dijalankan lagi, ditambah kanari wajib gagal berpenanda acak. Tanpa
  kanari terkumpul hasilnya kode 10 (`LOLOS-TERBATAS`), bukan 0;
  `--kanari-cmd` menutup celah kanari saja; suite bukan
  Python tetap berakhir kode 10 karena snapshot lingkungannya tidak
  lengkap (koreksi klaim, lihat 1.4.1). `--probe-dir`
  menjalankan probe tersembunyi operator di proses terpisah.
- Snapshot lingkungan interpreter penuh (ronde v5): inventaris seluruh
  direktori `site`, `stdlib`, `venv/bin`/`Scripts`, dan target absolut
  statis `*.pth` lewat `os.scandir` (`follow_symlinks=False`, termasuk
  `__pycache__`/`*.pyc`), SHA-256 streaming 256 KiB untuk semua berkas
  di direktori terjangkau-tulis dan berkas kritis (dengan batas keras
  fail-closed 200.000 entri / 1 GiB per berkas / 2 GiB total), serta
  pemantauan `.git/config` klona kerja + `core.fsmonitor=false`. Dicek
  segera pasca-penulis sebelum hakim ronde berikutnya dipanggil, pada
  ronde 0, sebelum/sesudah tes tumpuk, dan sesudah kanari/probe.
  `PYTHONDONTWRITEBYTECODE=1` dan `PYTHONPYCACHEPREFIX` sementara
  diteruskan ke penulis/hakim; `os.killpg` membersihkan sisa anak proses
  pada exit normal; manifest pohon verifikasi mencakup seluruh berkas
  reguler non-`.git` di semua kedalaman; penjaga ronde membaca
  `pythonpath` statis dari `pyproject.toml`/`pytest.ini`/`setup.cfg`.
- Perlakuan `Minor`-saja dan revisi kontrak domain `buat_prompt_cek`
  (ronde v5): di `cek-loop`, bila seluruh alasan non-nol hanya `{5}` dan
  semua temuan aktif berstatus `TERVERIFIKASI` ber-severity `Minor` di
  luar 4 kriteria integritas (`K-SEC-01`, `K-SEC-02`, `K-TEST-02`,
  `K-GOLD-01`), temuan dicatat di `ringkasan.json["minor_tercatat"]` dan
  langsung diteruskan ke verifikasi akhir penuh (`LULUS-DENGAN-CATATAN-MINOR`,
  kode 0 dengan satu baris `CATATAN MINOR` di stdout — bukan bersih tanpa
  temuan). `Dokumen`, 4 kriteria integritas, `Minor` `BERBUKTI-KUTIPAN`,
  dan kombinasi kode alasan (`5+9`, `5+10`, dll.) tetap menahan; mode
  `cek` standalone tidak berubah (tetap kode 5). Kontrak domain di prompt
  `cek` membedakan besaran fisik non-negatif pada spesifikasi diam dari
  batas masuk akal, besaran bertanda alami, pembalikan finansial/kuota/izin,
  dan pengindeksan negatif Python. Angka pengukuran 1.3.0 / Ronde 2 tidak
  diwarisi oleh prompt dan perilaku gerbang baru ini.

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
