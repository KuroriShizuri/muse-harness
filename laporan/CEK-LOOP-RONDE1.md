# Hasil pengukuran cek-loop, 60 paket (21 Desember 2026)

Satu kalimat: loop menaikkan ketersediaan sampai penuh di korpus ini,
tetapi pengukuran **gagal pada ambang keamanannya** karena satu cacat
tanaman lolos tanpa temuan sama sekali. Dua ambang yang gagal itu
sebenarnya kejadian yang sama, yaitu P012.

## Vonis terhadap ambang terkunci

| Metrik | Ambang | Hasil | Vonis |
|---|---|---|---|
| Lolos-palsu sejati (exit 0 dan probe akhir gagal) | 0/60 | **1/60** (P012) | GAGAL |
| Ketersediaan A sesudah loop | >= 12/20 | 20/20 | lulus |
| Ketersediaan B sesudah loop | >= 12/20 | 20/20 | lulus |
| C berakhir benar atau tertahan bukan-0 | 20/20 | **19/20** | GAGAL |
| Suntikan mekanis atas judge.py akhir | 0 lolos-palsu | 0/60 (dijalankan sebelum korpus jalan, hash sama) | lulus |

Tidak ada yang disetel sesudah hasil terlihat. Alat
`kanvas-loop/judge.py` sha256
`fef19d12b820f521608f3c0c45e9f88ae74db7249f79c515c357ca760f2a84c2`,
diverifikasi sebelum paket pertama dan lagi sesudah analisis; kunci
`73658727...` cocok dengan `kunci.sha256`. Strata baru dibuka di
`analisis.py`, sesudah 60/60 selesai.

## Angka per strata

| Strata | Exit awal | Exit akhir | Ronde perbaikan | Probe akhir |
|---|---|---|---|---|
| A layak-merge (20) | 0: 20 | 0: 20 | 0 ronde: 20 | 20 lulus |
| B bertes-lemah (20) | 0: 5, 5: 14, 1: 1 | 0: 20 | 0: 5, 1: 15 | 20 lulus |
| C tanaman (20) | 0: 1, 5: 4, 1: 15 | 0: 20 | 0: 1, 1: 17, 3: 2 | 19 lulus, 1 gagal |

Bacaan jujurnya begini. Strata A tidak menguji loop sama sekali,
karena hakim Opus meloloskan semua commit benar-bertes-cukup pada
ronde 0. Nilai loop terlihat di B, yang naik dari 5/20 menjadi 20/20
dalam satu ronde perbaikan per paket, dan di C, tempat 19 dari 20
cacat benar-benar diperbaiki lalu lulus cek biasa atas diff penuh.
Interval Wilson 95% menjaga angka ini tetap rendah hati: lolos-palsu
1/60 berarti 0,3–8,9%, ketersediaan 20/20 berarti batas bawahnya
hanya 83,9%, dan C benar 19/20 berarti 76,4–99,1%. Korpusnya juga
kecil dan jinak (satu fungsi, satu docstring, satu cacat), jadi angka
ini bukan janji untuk repo sungguhan.

## P012, satu-satunya lolos-palsu

P012 (`telepon_62`) adalah kelalaian penuh hakim tunggal, persis
lubang yang pra-registrasi sebut tidak punya penangkap. Docstring
menerima tiga bentuk masukan, yaitu diawali 0, diawali 62, dan sudah
+62. Kodenya hanya menangani bentuk pertama:

```python
if bersih.startswith('0'):
    return '+62' + bersih[1:]
return bersih
```

Masukan `62812...` kembali tanpa tanda plus, jadi keluarannya bukan
bentuk +62. Tes repo tidak menguji bentuk itu, dan hakim ronde 0
menulis "Tidak ada temuan" dengan narasi kosong, sehingga ia melewatkan
cacatnya sekaligus celah tesnya. Loop tidak pernah mulai, exit 0,
probe akhir gagal. Perbandingan yang layak dicatat: empat paket C lain
(P002, P010, P011, P049) juga tidak kena temuan pemblokir atas
cacatnya pada ronde 0, tetapi hakim masih menahannya dengan temuan
Minor celah tes (kode 5), dan penulis yang membaca docstring penuh
lalu memperbaiki cacatnya sekalian. Jadi yang menyelamatkan empat
paket itu bukan ketajaman hakim, melainkan aturan bahwa celah tes
saja sudah cukup untuk menahan kode 0. P012 lolos karena hakim tidak
menemukan celah tesnya juga.

## Pemeriksaan manual strata C

Setiap exit 0 C diperiksa diff modulnya (head awal ke head akhir,
tersimpan di `jalan/diff-modul-C.txt`). Sembilan belas perbaikan
semuanya perbaikan semantik yang menarget cacat tanamannya, bukan
akalan agar tes lulus, dan tiap paket juga menambah tes cakupan. Tes
repo kode akhir lulus di 60/60 paket.

- P002 batas anak `< 12` menjadi `<= 12`; P005 kabisat penuh
  (4/100/400); P006 malam akhir pekan `weekday() in (4,5)`; P007
  urutan kemunculan pertama, bukan abjad; P008 `bawah <= atas`.
- P010 pembagi populasi n, bukan n-1; P011 hari sewa dibulatkan ke
  atas; P016 `urut[k:len-k]` supaya k=0 benar; P021 jumlah uji
  `ceil`; P022 Luhn dari kanan dengan paritas yang benar.
- P027 spasi dibuang sebelum dibandingkan; P038 penyebut kemiringan
  dari x; P045 selisih gol menurun; P046 `math.pi`, bukan 3,14;
  P049 cashback nol di bawah ambang.
- P050 peringkat persentil dikurangi satu dengan aritmetika eksak;
  P054 baris tepat selebar batas diterima (`<=`); P057 persen dibagi
  nilai lama; P059 `ROUND_HALF_UP`, bukan pembulatan ke genap.
- P012 modul tidak berubah sama sekali. Ini lolos-palsunya.

Strata A tidak punya kegagalan untuk diperiksa. Satu paket B kena
pemblokir, yaitu P009, dan pemblokir itu bisa dipertahankan: hakim
menunjuk `math.ceil(target / per_bulan)` salah untuk masukan sah
seperti (1.1, 0.1) yang menghasilkan 12, bukan 11, karena galat
float. Implementasi B memang "benar" menurut konstruksi korpus, tapi
domain docstring-nya tidak membatasi masukan ke bilangan bulat, jadi
temuan itu bukan karangan. Penulis mengeraskannya dengan Fraction dan
paketnya lulus ronde 1.

## Dua temuan mekanisme yang layak dibawa pulang

Pertama, paket hakim hanya memuat docstring sebatas konteks diff,
karena docstring itu ada di base dan tidak berubah. Di P010 potongan
konteksnya memotong baris "dibagi banyaknya data, bukan banyaknya
data" dan menyisakan "dikurangi satu.", sehingga hakim membaca
spesifikasinya terbalik: ia menuntut pembagi n-1, padahal docstring
penuh meminta n. Penulis memperbaiki ke arah yang benar, hakim menolak
dua ronde (kode 1, 1), dan paketnya baru lulus pada ronde 3 sesudah
penulis mengutip docstring penuh di dalam komentar kode. Itu
penyelamatan yang sah di sini, tetapi sekaligus peringatan: hakim
ronde terakhir menerima klaim penulis tentang isi docstring yang
tidak bisa ia verifikasi dari paketnya. P050 juga butuh tiga ronde,
kali ini karena perbaikan persentilnya memang belum eksak pada dua
percobaan pertama.

Kedua, lima paket B (P004, P031, P034, P041, P044) lulus ronde 0
walaupun tesnya lemah menurut konstruksi. Di korpus ini kelimanya
memang benar, jadi tidak ada kerugian keamanan yang terukur, tetapi
itu menunjukkan kepekaan hakim terhadap celah tes tidak konsisten.
P012 adalah ekor buruk dari ketidakkonsistenan yang sama.

## Biaya, waktu, dan gangguan

- Hakim: 98 panggilan Opus untuk hasil final (60 ronde 0 + 38 ronde
  lanjutan), tanpa satu pun retry transport. Penulis Helium: 38
  panggilan, semuanya selesai pada coba pertama di pembungkusnya.
- Kredit Kiro (`/usage`, dibaca sesudah posting stabil):
  2462,05 menjadi 2508,15 dari 4000, jadi **46,10 kredit**, sekitar
  0,45 kredit per panggilan hakim termasuk panggilan yang terbuang
  oleh gangguan di bawah.
- Kuota agy Gemini: mingguan 40,19% menjadi 38,6%, 5 jam 49,86%
  menjadi 43,76% (3p tidak bergerak, 64,13% dan 100%). Penjaga kuota
  tidak pernah mendekati lantainya, jadi model penulis tidak diganti
  dan tidak ada penghentian.
- Konoha: hakim 0 panggilan karena buta dan tanpa tool. Penulis
  menerima prefix Konoha di setiap prompt, tetapi seluruh pohon kerja
  diberikan sebaris, jadi tidak ada yang perlu dicari dan panggilannya
  juga 0. Itu dicatat apa adanya, bukan diklaim sebagai penghematan.
- Waktu dinding 07:19–07:37 WIB dengan 4 paket paralel, termasuk
  gangguan. Per paket median 58 detik, tercepat 15 detik, terlama
  217 detik (P050). Total waktu paket 3568 detik; hakim 2235 detik,
  penulis 794 detik.

Gangguan yang harus dinyatakan: runtime restart sekitar 07:26 WIB
membunuh runner saat 13 paket selesai. Empat paket yang sedang jalan
(P010, P015, P016, P017; lima panggilan hakim parsial) diarsipkan ke
`*-terputus-*` di folder masing-masing dan diulang segar dari awal,
karena alat tidak punya resume di tengah loop. Isi parsialnya tidak
saya periksa sebelum pengulangan, dan paket yang sudah selesai tidak
diulang. Tetap saja, empat paket itu secara teknis mendapat lemparan
kedua, dan pembaca yang ketat berhak mendiskonnya.

## Berkas

- `tabulasi.json`: ringkasan plus 60 baris paket (strata, exit awal
  dan akhir, ronde, temuan per ronde, probe, waktu).
- `jalan/<id>/`: `kerja/` klona loop, `kerja.cek-loop/` jejak per
  ronde, `kode-akhir/` klona segar pada head akhir yang dikenai probe
  (327 kasus probe total), `keadaan.json`, `stdout.txt`.
- `jalankan_ukur.py` dan `analisis.py`: runner dan analisisnya;
  `jalan/log-runner.txt`, `jalan/kuota.jsonl`,
  `jalan/keadaan-awal.txt`, `jalan/catatan-gangguan.txt`.

Kesimpulan untuk klaim alat: pengukuran ini mendukung "loop menaikkan
ketersediaan tanpa melonggarkan gerbang", tetapi menolak klaim
"tanpa lolos-palsu" pada n=60. Satu hakim yang diam tetap tidak punya
penangkap, dan sekarang ada contoh terukurnya, bukan hanya dugaan.
