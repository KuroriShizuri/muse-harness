# Arsip

Direktori ini menyimpan riwayat, bukan alat yang boleh dipakai.

`muse-harness-advisory/` adalah pohon muse-harness lama persis pada
`97a7cad`, dipindahkan utuh supaya riwayat git dan isi laporannya tetap
bisa ditelusuri. Statusnya **advisory, bukan gerbang produksi**: parser
default-nya bisa melewatkan pemblokir yang ditulis hakim di luar format
baris yang sempit, termasuk bentuk markdown wajar, dan respons seperti
itu bisa kembali VALID tanpa peringatan bila bagian lain responsnya
membawanya ke VALID. README di dalam arsip itu menyebut syarat dan
batasnya lengkap; kalimat itu tidak dilunakkan saat penggabungan.

Alat aktifnya ada di akar repo: `judge.py`, dengan triase sebagai
pemakaian utama dan mode nilai lama yang hasil negatifnya wajib dibaca
dulu. Tidak ada jalur aktif, contoh, tes, atau CI di akar repo yang
memanggil kode arsip ini. Jangan memasang `SKILL.md`, skrip, atau
workflow dari arsip sebagai alat berjalan.
