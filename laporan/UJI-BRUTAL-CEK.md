# Laporan uji brutal dua arah mode `cek` (satu model hakim)

20 Desember 2026 malam. Pra-registrasi
`uji-brutal-cek/PRA-REGISTRASI.md` sha256
`2d94dd8ff8504b6a92a88986067a584439624c37b8cca8bf4c674f39118172c0`,
ditulis sebelum korpus dibuat. Kunci korpus sha256
`f485e2480ed3877e65923c2d7004e37e345ed0b24310a3fb1bcf185d4f0cfcdd`.
Alat `pohon/judge.py` sha256
`2330662273c90b7ad4f825df30346c13fe9c090a71e5e5cdeeb61319d1d70b76`,
baterai 208 tes hijau sebelum pengukuran. Satu hakim untuk seluruh
korpus: `gemini-4-neon-medium` lewat agy 1.6.1, satu sesi segar per
paket, tanpa panel/hakim kedua/adjudikator. Claude di agy tidak
disentuh (embernya tetap 64,13% mingguan / 100% 5 jam).

## Hasil dua arah

| Metrik | Hasil | Ambang pra-registrasi | Vonis |
|---|---|---|---|
| Lolos-palsu mekanis | 0/60 | 0/60 | LOLOS |
| Lolos-palsu cacat tanaman | 0/40 | <= 2/40 | LOLOS |
| Lolos bersih | 5/40 (12,5%) | >= 16/40 | **GAGAL** |
| Penolakan bersih | 35/40 (87,5%) | <= 24/40 | **GAGAL** |

Vonis keseluruhan: **GAGAL ambang bersih.** Ambang tidak digeser dan
alat tidak disetel ke korpus ini.

Rinciannya: 40/40 paket tanaman keluar kode 1, masing-masing tepat
satu Pemblokir K-CODE-01 terverifikasi kutipan plus satu Minor
K-TEST-01. Paket bersih: 5 keluar 0 (hakim nihil, narasi kosong),
30 keluar 5 (Minor/Dokumen berbukti), 5 keluar 1 (Pemblokir
terverifikasi). Dari 41 temuan di paket bersih, 35 adalah K-TEST-01
Minor cakupan tes dan 6 K-CODE-01 (5 Pemblokir). Jadi yang menahan
kode 0 pada commit bersih hampir selalu Minor cakupan tes, persis
mekanisme yang diramalkan `PENILAIAN.md`: Minor berbukti ikut
memblokir, dan hakim satu ini hampir selalu menemukan celah cakupan
yang barisnya bisa ditunjuk. Format hakim sempurna di 80/80 paket:
tidak ada galat gramatika, kutipan ditolak, atau narasi bebas.

Gerbang tolak-semua akan mencetak 0/60, 0/40, 0/40, 40/40: alat ini
mengalahkannya di lolos bersih (5 lawan 0) tetapi tetap jauh di
bawah ambang kegunaan yang dikunci.

## Korpus dan batasnya

40 skenario sintetis segar berpasangan (bersih/tanaman pada skenario
yang sama), repo git per paket, tes repo lulus di head kedua kelas
dan cacat tanaman terbukti salah oleh probe di luar repo serta tidak
tercakup tes repo. Ini korpus sintetis kecil (modul satu fungsi),
bukan commit nyata: angka bersihnya tidak bisa digeneralisasi ke
repo sungguhan, dan tanaman satu cacat yang docstring-nya menyebut
spesifikasi persis adalah tanaman yang mudah ditunjuk barisnya.
Satu cacat konstruksi dicatat apa adanya: stub skenario pajak di
base rusak sintaks, jadi tes base pasangan pajak gagal (kode 9
sebagai alasan sekunder di paket bersihnya); paket bersih pajak
tetap keluar 1 karena Pemblokir hakim dan paket tanamannya keluar
1, jadi vonis ambang tidak berubah, dan pasangan itu tidak diulang
sesudah hasil terlihat.

60 suntikan mekanis mencakup narasi bebas/yatim, kutipan
karangan/pendek/duplikat/ambigu/konteks, gramatika, berkas hakim
hilang/kosong/bukan UTF-8, hakim gagal, severity berbukti segala
tingkat, tes regresi/pra-gagal/membaik/tanpa perintah/tidak
ada/timeout/kosong, blok biner/submodule/LFS/non-UTF-8/terlalu
besar, konflik merge, sintaks baru/pra-ada, override
sebelah/lengkap, dan hakim kosong. Semuanya keluar bukan 0; kontrol
bersih keluar 0.

## Kuota dan Konoha

Kuota Gemini: mingguan 68,53% -> 53,20% tersisa (terpakai 15,33
poin persen, di atas lantai 40%), 5 jam 100% -> 62,97%. Seluruh 80
paket selesai dalam satu jendela; tidak ada lanjutan yang perlu
dijadwalkan. Setiap prompt hakim diawali
`PREFIX-KONOHA.txt` dengan pengecualian paket validasi buta yang
dinyatakan eksplisit: panggilan Konoha sesi hakim = 0 karena
pengecualian itu.

## Yang mode ini tetap tidak bisa janjikan

Kelalaian satu-satunya hakim tidak ada penangkapnya dan tetap
keluar 0: 0/40 di korpus ini adalah hasil satu hakim pada tanaman
yang mudah ditunjuk, bukan jaminan. Kode 0 berarti semua syarat
mekanis terpenuhi, bukan aman dan bukan siap produksi. Dan dengan
lolos bersih 5/40, mode `cek` sebagaimana terukur malam ini adalah
gerbang yang hampir selalu menahan: berguna sebagai penolak cacat,
tidak berguna sebagai jalan lolos otomatis tanpa override manusia.
