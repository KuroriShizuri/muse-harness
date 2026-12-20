**ADVISORY, TIDAK DIPELIHARA, JANGAN DIPAKAI SEBAGAI GATE. Pemblokir markdown di kode ini bisa lolos tanpa error (fail-open). Hanya untuk riwayat dan perbandingan. Alat aktif ada di root repo.**

# Arsip

Direktori ini menyimpan riwayat, bukan alat yang boleh dipakai.

`muse-harness-advisory/` adalah pohon muse-harness lama pada
`97a7cad` (tag `legacy-final`), dipindahkan utuh kecuali empat berkas yang
dinetralkan saat pengarsipan: peringatan advisory di baris pertama
README-nya, skill yang diganti nama tanpa frontmatter pemicu, binari
Rust yang dinonaktifkan, dan label quickstart, supaya riwayat git dan isi laporannya tetap
bisa ditelusuri. Statusnya **advisory, bukan gerbang produksi**: parser
default-nya bisa melewatkan pemblokir yang ditulis hakim di luar format
baris yang sempit, termasuk bentuk markdown wajar, dan respons seperti
itu bisa kembali VALID tanpa peringatan bila bagian lain responsnya
membawanya ke VALID. README di dalam arsip itu menyebut syarat dan
batasnya lengkap; kalimat itu tidak dilunakkan saat penggabungan.

Alat aktifnya ada di akar repo: `judge.py`, dengan triase sebagai
pemakaian utama dan mode nilai lama yang hasil negatifnya wajib dibaca
dulu. Tidak ada jalur aktif, contoh, tes, atau CI di akar repo yang
memanggil kode arsip ini; satu-satunya yang menjalankannya adalah
`laporan/verifikasi_gabungan.py`, yang memang membuktikan label
advisory ini dengan menunjukkan fail-open-nya masih ada. Skill lamanya diganti nama jadi `SKILL-ARSIP.md` tanpa frontmatter pemicu dan binari Rust-nya dinonaktifkan, supaya tidak ada yang menemukannya sebagai alat aktif. Jangan memasang skill, skrip, atau
workflow dari arsip sebagai alat berjalan.
