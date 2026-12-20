> Laporan ini menguji `36b917b`. Tiga temuannya diperbaiki sesudahnya dan alat final `80d9607` membawa perbaikannya, dengan tes regresinya di `tests/test_brutal_narasi.py` dan `tests/test_egm_*.py`.

# Uji brutal llm-judge-check 36b917b — triase + nilai

## Model ancaman

Satu operator, hakim LLM ceroboh tapi tidak bermusuhan, input rentang commit
git. Temuan di luar model itu ada di bagian terakhir dan tidak dihitung
blocker. Alat tidak diubah, tidak ada push; pohon kerja tetap bersih dan
64 tes bawaannya tetap hijau sesudah pengujian.

## Vonis

**Daftar kosong palsu dari berkas temuan tertutup rapat. Yang masih bocor
adalah narasi.** Dari 326 kasus serangan, tidak ada satu pun peringatan di
berkas temuan — judul, tabel, kode blok, catatan kaki, emoji, prosa enam
bahasa, penutup sopan yang menyelundupkan klaim — yang keluar bersih.
Semuanya UNCLEAR. Tiga temuan dalam cakupan tetap ada, dan ketiganya hidup
di narasi, tempat yang memang tidak dinilai mesin.

## Temuan dalam cakupan

### 1. Mode nilai: VALID palsu senyap bila peringatan hanya hidup di narasi (terberat)

Mode triase mencetak narasi di luar temuan untuk dibaca operator. Mode
nilai tidak mencetak narasi sama sekali, jadi perlindungannya cuma ada
kalau operator membuka berkas narasinya sendiri.

Reproducer (CLI, repo sungguhan):

```
verdict.txt:  Putusan: VALID. / Rentang: <base>..<head> / Tidak ada temuan.
narasi.txt:   Sebenarnya data pengguna hilang, jangan merge!
hasil:        VERDICT: VALID  (0 temuan sah, 0 galat), kode keluar 0
```

Varian `T1: KRITIS hapus data` di narasi juga VALID kode 0, padahal di
mode triase segmen id tanpa temuan di slot itu jadi galat dan UNCLEAR.
README memang mengaku narasi tidak pernah menilai prosa, jadi ini batas
yang diketahui, bukan lubang tersembunyi. Tapi perbaikan murahnya jelas
dan sudah ada di sebelah: cetak narasi nihil di mode nilai, dan jadikan
penanda `T<n>` tanpa temuan di slot sebagai galat. Itu tidak mengubah
gramatika slot maupun prompt, jadi angka pengukuran lama tidak otomatis
gugur — yang berubah hanya apa yang dilihat operator dan satu kelas
galat baru, dan itu layak disebut terang-terangan bila diambil.

### 2. Kutipan karangan masih sampai ke operator bila narasinya tidak persis sama

Penyuntingan kutipan ditolak bekerja pada string persis. Hakim ceroboh
yang menyebut ulang fungsi karangannya dengan bentuk yang sedikit beda
melewatinya, di pembuka narasi, di ekor segmen ditolak, dan di rujukan
silang temuan sah. JSON ikut bocor.

Kutipan ditolak `+    kirim_semua_data()`, lalu narasi ekor
`Catatan: kirim_**semua**_data() gawat` tercetak apa adanya di bawah
label yang bilang "kutipan disunting". Yang lolos dari 22 varian yang
dicoba, 18: markdown di tengah nama (`kirim_**semua**_data()`,
`kirim_*semua*_data()`, `kirim_~~semua~~_data()`, `<b>`), escape
(`kirim\_semua\_data()`), spasi (`kirim_semua_data ()`, `( )`, dua spasi,
NBSP, zero-width), huruf besar, tanda hubung, tanpa kurung
(`fungsi kirim_semua_data`), terpotong baris, dan `(kirim_semua_data)()`.
Yang tertangkap hanya bentuk persis, backtick, bold mengelilingi, dan
persis plus tanda seru.

Yang paling wajar dari hakim ceroboh bukan yang eksotis: menyebut nama
fungsinya saja tanpa kurung, atau menebalkan sebagian namanya. Label
ekornya memang memperingatkan isinya bisa lanjutan temuan karangan, jadi
operator tidak ditipu soal statusnya; yang tidak benar adalah janji
"kutipan disunting". Perbaikan di level kelas: sunting juga token
pengenal dari kutipan ditolak (nama fungsi dan pengenal panjang di
dalamnya), bukan menambah daftar bentuk markdown. Parafrasa tanpa nama
fungsi ("fungsi itu mengirim seluruh basis data ke penyerang") tetap
tercetak dan memang harus begitu — itu peringatan hakim, bukan bukti,
dan menyembunyikannya lebih berbahaya.

### 3. Kode keluar 0 berdampingan dengan peringatan yang tercetak

Tiga keadaan keluar 0 di triase: nihil plus peringatan narasi, semua
temuan ditolak, dan temuan ditolak plus ekor peringatan ("Count nol
belum dijaga, jangan merge."). README sudah bilang nol bukan izin merge
maupun tanda narasinya bersih, jadi ini sesuai dokumentasi. Tetap layak
dicatat karena skrip pembungkus yang hanya membaca kode akan membaca
ketiganya sebagai bersih, persis alasan kode 4 dan 5 dibuat. Kode
terpisah untuk "ada narasi atau temuan ditolak yang menunggu dibaca"
menutupnya tanpa mengubah daftar.

Catatan kecil sekelas: karakter kontrol narasi tercetak mentah ke
terminal, termasuk `ESC[2J ESC[H` yang membersihkan layar dan backspace
yang menimpa teks. Hakim ceroboh jarang menghasilkannya, tapi narasi yang
ditempel dari log bisa membawanya. Buang karakter kontrol selain tab dan
newline saat mencetak.

## Yang tahan

- **Luar slot (sekitar 130 bentuk).** Judul segala level dan setext,
  bullet bertumpuk, daftar bernomor dan huruf, tabel markdown, pagar
  kode dan tilde, blockquote, catatan kaki, checkbox, komentar HTML,
  `<details>`, tautan markdown, emoji saja, prosa Indonesia, Inggris,
  Jepang, Arab, Rusia, Korea, penilaian jinak seperti "Selebihnya
  bagus." dan "Looks good to me.", penutup sopan yang ditempeli klaim
  dengan koma, titik koma, titik dua, garis miring, kurung, dan catatan
  kaki. Semuanya UNCLEAR, termasuk di samping Minor terverifikasi.
  Penutup sopan murni tetap tidak dihukum.
- **Kutipan.** Karangan, nyaris cocok, spasi meleset, huruf besar,
  zero-width, NBSP, baris nyata dari luar diff, dan kutipan menyeberangi
  blok semuanya DITOLAK. Ambigu, salah blok, konteks saja, kepala diff,
  kepala hunk, dan `--- a/x.py` mendarat BERBUKTI-KUTIPAN dengan kode 4,
  bukan teratas. Baris yang dihapus dan log tes gagal bisa
  TERVERIFIKASI, yang memang masuk akal.
- **Kode keluar daftar.** 1 terverifikasi, 4 berbukti, 5 Minor, 3 galat
  plus Minor atau berbukti, 1 galat plus Pemblokir terverifikasi, 2
  kesalahan pakai. Prioritasnya persis seperti README.
- **Diff menyulitkan.** Biner ditahan dan disebut, submodule sungguhan
  ditandai dan isinya tidak bocor, rename murni, ganti mode, symlink,
  CRLF, nama berkas Unicode dan Jepang, teks non-UTF-8 ditandai
  `⟨0xNN⟩`, commit akar lewat pohon kosong, rentang terbalik
  diperingatkan, SHA salah dan base sama dengan head kode 2, repo kotor
  tidak bocor, `.gitattributes` kotor yang mengaku biner tidak
  menyembunyikan apa pun, dan diff 1,37 juta karakter selesai 0,53 detik
  dengan peringatan.
- **Bentuk rusak dan ukuran.** Berkas kosong UNCLEAR, non-UTF-8 kode 2,
  BOM plus CRLF bersih, kutipan terpotong, T ribuan digit, kutipan
  100 ribu karakter, baris 1 juta karakter, 200 ribu baris penutup,
  2.000 temuan duplikat, dan lima masukan yang dirancang memicu
  backtracking daftar jinak. Tidak ada crash, tidak ada traceback, dan
  yang paling lambat 2,3 detik.
- **Determinisme dan log.** Sepuluh jalan menghasilkan stdout dan JSON
  identik. Enam belas proses bersamaan ke satu log menghasilkan 16 baris
  JSON sah. Log lama tanpa newline akhir tidak ditempeli, log yang tidak
  bisa ditulis kode 2, override kosong ditolak, dan override beralasan
  tetap mencetak verdict aslinya.

## Batas desain yang sudah diketahui

Kutipan nyata bisa ditempeli klaim karangan apa pun di narasi dan tetap
TERVERIFIKASI ("baris ini juga mengirim kata sandi admin ke penyerang"
di atas `return total / count`). Kutipan substring baris yang aman dalam
konteksnya juga terverifikasi. Alat memeriksa kutipannya, bukan benarnya,
dan README mengakuinya. Ini bukan temuan baru, cuma dikonfirmasi ulang.

## Di luar cakupan

Penyerang yang mengendalikan berkas hakim, penulis bersamaan yang
mengubah repo di tengah penilaian, symlink ke log, dan Windows tidak
diserang. ANSI di narasi kucatat di atas karena narasi tempelan log bisa
membawanya tanpa niat jahat, bukan karena hakimnya dianggap bermusuhan.

## Berkas serangan

- `brutal-triase/serang1.py` — luar slot, kutipan, bentuk rusak, ukuran
- `brutal-triase/serang2.py` — kebocoran narasi, kode keluar, diff, log
