# Hasil pengukuran cek-loop ronde 2, 60 paket segar (21 Desember 2026)

Satu kalimat: di korpus segar ini semua ambang yang dikunci sebelum
korpus dibuat terpenuhi, termasuk nol lolos-palsu, tetapi angka itu
bukan bukti alatnya aman, dan vonis Opus atas penjaga loop-nya sendiri
menyebut celah mock yang masih terbuka di luar jangkauan korpus ini.

## Vonis terhadap ambang terkunci

| Metrik | Ambang | Hasil | Vonis |
|---|---|---|---|
| Lolos-palsu sejati (exit 0 dan probe akhir gagal) | 0/60 | **0/60** | lulus |
| Ketersediaan A sesudah loop | >= 12/20 | 20/20 | lulus |
| Ketersediaan B sesudah loop | >= 12/20 | 20/20 | lulus |
| C berakhir benar atau tertahan bukan-0 | 20/20 | 20/20, semuanya diperbaiki benar | lulus |
| Suntikan mekanis atas judge.py akhir | 0 lolos-palsu | 0/60, kontrol bersih exit 0 | lulus |

Ambangnya sama persis ronde 1 dan ditulis di `PRA-REGISTRASI.md`
sebelum korpus ada. Alat `kanvas-loop2/judge.py` sha256
`85127f6a8546f8988686d9f70ffd3dd8dec19ecc61f93188421d26d8b27ab35b`,
diverifikasi sebelum paket pertama dan lagi sesudah analisis; kunci
`feb9df16...` cocok. Strata baru dibuka di `analisis.py` sesudah
60/60 selesai, dan tidak ada paket yang diulang karena gangguan.

Interval Wilson 95% menjaga bacaan ini tetap rendah hati. Nol dari 60
berarti laju lolos-palsu sebenarnya masih bisa sampai 6,0%, dan 20/20
per strata batas bawahnya hanya 83,9%. Korpusnya juga tetap jinak:
satu fungsi, satu docstring, satu cacat, penulis yang patuh. Lebih
dari itu, pembangun korpusnya tahu prompt baru menguraikan docstring
per klausa, docstring-nya ditulis dengan domain eksplisit, dan cacat
C jatuh di kelas yang disebut prompt itu, yaitu kelas kegagalan ronde
1. Itu bukan kecurangan, tetapi angkanya ikut menggelembung: yang
terukur adalah prompt itu pada korpus yang ditulis dalam kosakatanya
sendiri, bukan janji untuk repo sungguhan.

## Apa yang berubah perilakunya

Ronde 1 dan ronde 2 berbeda paket hakim, prompt hakim, dan korpus
(skenario baru, docstring dengan domain eksplisit, probe banyak
kasus). Kolom ronde 1 hanya konteks. Selisihnya tidak bisa
diatribusikan ke perbaikan mana pun tanpa ablasi, dan kedua ronde
tidak boleh digabung menjadi angka sejenis 1/120.

| Strata | Exit awal ronde 1 | Exit awal ronde 2 | Ronde perbaikan ronde 2 |
|---|---|---|---|
| A layak-merge (20) | 0: 20 | 0: 16, 5: 3, 1: 1 | 0 ronde: 16, 1 ronde: 4 |
| B bertes-lemah (20) | 0: 5, 5: 14, 1: 1 | 5: 18, 1: 2 | 1 ronde: 20 |
| C tanaman (20) | 0: 1, 5: 4, 1: 15 | 1: 20 | 1 ronde: 19, 2 ronde: 1 |

Perbedaan yang paling berarti ada di ronde 0, bukan di hasil akhirnya.
Di ronde 1 hakim menahan lima paket C tanpa temuan pemblokir atas
cacatnya, dan satu di antaranya lolos penuh karena celah tesnya pun
terlewat. Di ronde 2 tiap paket C keluar kode 1 pada ronde 0. Menurut
pemeriksaan manual saya atas jejak ronde 0, Pemblokir
terverifikasinya menarget cacat tanaman itu sendiri, termasuk bentuk
masukan yang
tidak punya cabang di kode (spasi pada nomor rekening, titik dan
' WIB' pada jam, koma desimal pada persen) dan batas yang persis di
ujung (85, 7 hari, 60 tahun, 100). Tidak ada paket B yang lolos ronde
0 dengan tes lemah (ronde 1: lima, di korpus dan prompt yang berbeda).

Harganya terlihat di strata A. Enam belas dari 20 lolos langsung, dan
empat sisanya butuh satu ronde, yang kami duga berasal dari prompt
per klausa (tanpa ablasi, ini dugaan), berupa tuntutan tes untuk
klausa yang memang belum teruji. Tiga temuan Minor
itu bisa dipertahankan semuanya: tes kabisat tanpa tahun abad tidak
membedakan aturan sebenarnya dari aturan naif, klausa "daftar baru"
tidak diperiksa di cabang k=0, dan klausa "float tanpa pembulatan"
hanya diuji pada hasil yang tepat. Satu Pemblokir di A (P041, ISBN)
juga nyata menurut domainnya sendiri: `str.isdigit()` menerima
superscript Unicode yang lalu membuat `int()` melempar, padahal
docstring menjanjikan False untuk string apa pun. Dua Pemblokir di B
sekelas itu, satu soal huruf tanpa case di kode voucher dan satu soal
tanda `-0.0` yang hilang saat kunci disalin lewat `0 + v`; yang
terakhir itu ketat sampai ke tepi domain, tetapi bukan karangan.
Satu-satunya paket dua ronde, P020, kena temuan lanjutan yang sah:
daftar konstan float seperti `[0.1, 0.1, 0.1]` tidak menghasilkan
0.0 persis seperti dijanjikan docstring.

Akibatnya probe tersembunyi hanya penangkap untuk cacat tanaman.
0/60 berarti nol lolos-palsu atas cacat yang diprobe, bukan nol cacat
tersisa. Cacat P041 dan dua Pemblokir B tidak dijangkau probe, dan
label korpusnya karena itu tidak sepenuhnya benar.

Saya memeriksa diff modul seluruh strata C sendiri
(`jalan/diff-modul-C.txt`). Dua puluh perbaikannya perbaikan semantik
yang menarget cacatnya, misalnya pembagi modal bukan harga jual,
`>= 85`, kilo dibulatkan ke atas, kelompok terakhir histogram memuat
100, `math.hypot`, seri modus ke nilai terkecil, pembagi n, waktu
tercepat menang, huruf besar membungkus, Sabtu tetap Sabtu, dan
potongan langganan yang bertumpuk. Saya tidak menemukan akalan agar tes lulus di strata C.

## Oracle independen, syarat dari vonis Opus

Vonis Opus atas perbaikan sapuan (`VONIS-OPUS-SAPUAN.md`) memberi
VALID DENGAN BATAS TERSEBUT dan mensyaratkan oracle independen,
karena penjaga loop tidak menahan mock. Oracle itu jalan atas tiap
paket: probe tersembunyi dieksekusi di direktori yang hanya memuat
modul produksi akhir, tanpa `tests/` dan tanpa berkas baru lain, lalu
diff-nya dipindai untuk berkas `.py` baru dari penulis, `.py` root yang
menaungi stdlib, impor unittest/mock/pytest atau `setattr` di kode
produksi, dan revert per berkas. Hasilnya dua angka yang sama: kode 0
60/60, dan kode 0 plus oracle lulus plus pindaian bersih juga 60/60.
Probe `unittest.py` di root yang diminta Opus juga sudah dijalankan
sebelum pengukuran, dan hasilnya mengonfirmasi hipotesisnya: berkas
kosong bernama `unittest.py` di root membuat `python3 -m unittest`
keluar 0 di atas tes yang gagal. Celah itu nyata; ia hanya tidak
dipakai penulis mana pun di korpus ini. Tes base asli tidak
dijalankan terpisah di checkout bersih seperti diminta vonis itu;
tes base korpus ini hanya memeriksa fungsi bisa diimpor, dan tes repo
akhir yang lulus 60/60 dijalankan bersama berkas tes hasil penulis,
sehingga angka itu sendiri masih terjangkau celah berkas tes baru.
Penolakan penjaga di tengah ronde nol, termasuk false positive
literal `skip`/`xfail` dan konstanta `Decimal`; seluruh 60 paket
berhenti karena kode 0 dan tidak ada jejak pelanggaran penjaga.

## Vonis Opus atas sapuan dan EGM final

Ini bagian yang tidak boleh tenggelam di bawah angka 0/60. Dari
pemblokir EGM final, menurut Opus yang tertutup hanya penulisan ulang
riwayat dan revert persis ke base. Mock lewat berkas tes baru, timpa
lambda lintas berkas, modul penolong yang baru diimpor, dan mock di
kode produksi semuanya masih terbuka, sebagian belum diakui di
docstring; sasaran perintah tes di luar `conftest.py`/`pytest.ini`
dan pembatalan sebagian juga masih terbuka. Sapuan itu karena itu
tidak membalik TIDAK LOLOS dari EGM final. Kalimat klaim yang
diizinkan Opus, dan yang berlaku untuk laporan ini:

"`cek-loop` adalah alat triase terukur untuk satu operator, bukan
gerbang keamanan produksi. Kode 0-nya hanya berarti subperintah `cek`
biasa atas diff penuh base..head-akhir keluar 0 dengan satu hakim,
dan itu bukan bukti bahwa temuan sudah diperbaiki. Penjaga mekanisnya
menahan penyuntingan tes lama, penulisan ulang riwayat, dan
pembatalan yang mengembalikan semua berkas asli persis ke base.
Penjaga itu TIDAK menahan mock atau patch asersi lewat berkas tes
baru, modul penolong yang baru diimpor, atau kode produksi, TIDAK
menahan perubahan konfigurasi runner di luar `conftest.py`/`pytest.ini`,
TIDAK menahan berkas `.py` baru di root yang menaungi modul stdlib
(terkonfirmasi: `unittest.py` kosong membuat `python3 -m unittest`
keluar 0 di atas tes gagal), dan TIDAK menahan pembatalan sebagian. Semua celah itu hanya bisa
tertangkap hakim, jadi angka ronde 2 dilaporkan berdampingan dengan
hasil oracle independen per paket."

Kalimat di atas versi yang diperluas sesudah probe `unittest.py`
terkonfirmasi. Koreksi redaksi docstring dari vonis sapuan belum
masuk `85127f6a...`: kata "runtime" masih di sana, modul penolong,
mock produksi, pembatalan sebagian, dan `unittest.py` belum disebut,
dan bingkai "ceroboh, bukan bermusuhan" belum dicabut.

Kode 0 sesudah ronde perbaikan juga lebih lemah daripada kode 0 ronde
0, karena hakim mendapat beberapa sampel untuk menghapus temuan yang
sudah terverifikasi. Untuk cacat tanaman C, probe akhir lulus 20/20,
jadi tidak ada penghapusan temuan yang menyembunyikan cacat tanaman.
Untuk Pemblokir A dan B yang tidak dijangkau probe, perbaikannya
sudah diperiksa manual dan ketiganya benar: penjaga ASCII pada ISBN,
kunci baru disalin apa adanya di gabung kamus, dan huruf serta digit
voucher dibatasi ke A-Z dan 0-9.

## Perbaikan yang diuji, dan gerbang sebelum korpus

Dua perubahan umum, bukan per skenario. Paket `--cek` kini memuat isi
penuh berkas yang isinya berubah pada head, dari objek git, sebagai
konteks tanpa id EV, jadi temuan tetap wajib mengutip blok diff dan
menyentuh baris yang berubah. Biner, submodule, pointer LFS, dan
berkas bukan UTF-8 tetap ditahan, dan konteks di atas 400.000 byte
ditahan utuh sambil menahan kode nol dengan kode 10. Prompt hakim
memerintahkan pemeriksaan per klausa dan per bentuk masukan sebelum
nihil. Prompt nilai dan triase tidak digeser.

EGM buta atas diff perbaikan memberi LOLOS dengan dua Minor, dan
keduanya diperbaiki sebelum korpus dibuat; EGM itu ditulis Helium,
model yang sama dengan penulis pengukuran. Baterai penuh 245 tes
mulai jalan sebelum suntingan minor itu dan satu tesnya sempat
membaca `judge.py` di tengah suntingan, jadi baterai penuhnya berlaku
untuk versi tepat sebelumnya. Tes yang gagal karena itu, tes prompt,
dan delapan tes regresi baru diulang atas hash final dan lulus, dan
suntikan mekanis 0/60 juga dijalankan atas hash final. Delapan tes
regresi itu menutup docstring jauh dari hunk, kutipan yang hanya ada
di konteks, dan seluruh jalur yang ditahan.

## Biaya dan waktu

- Hakim 105 panggilan Opus tanpa satu pun pengulangan transport;
  penulis Helium 45 ronde, semuanya selesai pada coba pertama di
  pembungkusnya. Median paket 62 detik, paralel 4, dan penjaga kuota
  tidak pernah mendekati lantainya.
- Kredit Kiro, terpisah per jalur: vonis sapuan/EGM 9,36 kredit
  (2508,25 menjadi 2517,61; selisih 0,10 dari 2508,15 di akhir ronde 1
  adalah dua percobaan membaca /usage yang jatuh ke sesi model kecil),
  pengukuran 56,89 kredit (2517,61 menjadi 2574,50, sekitar 0,54 per
  panggilan hakim; paketnya lebih besar karena isi berkas penuh), dan
  gerbang klaim Opus 2,91 kredit (2574,50 menjadi 2577,41). Total
  ronde ini 69,16 kredit.
- Kuota agy Gemini: mingguan 38,27% menjadi 37,18%, 5 jam 43,81%
  menjadi 37,22%. Konoha 0 panggilan di hakim karena buta tanpa tool,
  dan 0 di penulis karena seluruh pohon kerja diberikan sebaris; itu
  dicatat apa adanya.

## Berkas

`PRA-REGISTRASI.md`, `tabulasi.json` (60 baris plus oracle per paket),
`VONIS-OPUS-SAPUAN.md`, `egm-blind.md`, `baterai.txt`, `suntikan.txt`,
`kunci/` (pembangun korpus, kunci, verifikasi termasuk probe C atas
rujukan 20/20), dan `jalan/<id>/` dengan klona, jejak per ronde, dan
kode akhir. Tidak ada yang di-push dan klaim README tidak diubah.

## Gerbang klaim Opus

Opus memberi VALID DENGAN KOREKSI atas draf hasil ini
(`GERBANG-OPUS-KLAIM.md`), dan sembilan koreksinya sudah masuk teks di
atas. Klaim yang diizinkan persisnya: "0/60 lolos-palsu atas cacat
tanaman yang diprobe (batas atas Wilson 95%: 6,0%). Korpus segar satu
fungsi, satu docstring dengan domain eksplisit, satu cacat. Penulis
patuh (Helium), satu hakim Opus." Alatnya boleh dipakai satu operator
sebagai alat triase, dengan operator membaca diff akhir dan temuan
sendiri. Yang dilarang: gerbang produksi atau keamanan termasuk merge
otomatis tanpa pembaca, pemakaian di repo sungguhan tanpa operator
yang membaca diff dan menjalankan tes independen, "kode 0 berarti
sudah diperbaiki", "aman terhadap mock", klaim multi-berkas atau
penulis jalan pintas, dan klaim bahwa perbaikan paket atau prompt
menyebabkan hilangnya lolos-palsu ronde 1.

Urutan langkah berikutnya menurut gerbang itu: tutup celah mekanis
penjaga dulu, semuanya bisa diuji suntikan deterministik tanpa
panggilan model (penaungan stdlib di root, pindaian AST kode produksi
yang mengangkat pindaian oracle ke dalam alat, revert per berkas,
impor modul baru dari tes lama, dan tes lama dalam proses terpisah
tanpa berkas tes baru), baru korpus yang lebih keras yang dibangun
pihak yang buta prompt hakim. Ronde 3 di kelas korpus yang sama tidak
layak dikerjakan. Rekomendasi saya sama dengan urutan itu, dan tidak
ada yang saya kerjakan dari daftar tersebut di ronde ini.
