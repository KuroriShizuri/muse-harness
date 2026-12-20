# Keamanan

Baca model ancamannya dulu, karena ia menentukan apa yang dihitung
sebagai kerentanan di sini. Alat ini bantuan triase untuk satu operator
dengan hakim LLM yang ceroboh tetapi tidak bermusuhan. Ia bukan gerbang
produksi, bukan layanan multi-user, dan tidak dirancang melawan
penyerang. `VALID` berarti hakim tidak melaporkan pemblokir dalam
respons yang sah, bukan bahwa kodenya aman.

Yang memang kerentanan, dan tolong laporkan:

- Pemblokir ceroboh yang sampai ke operator sebagai bersih, misalnya
  peringatan asli di narasi yang lenyap atau keluar dengan kode 0.
- Kutipan karangan yang naik ke tingkat terverifikasi, atau bukti
  karangan yang bocor ke daftar operator, JSON, atau log.
- Diff yang bisa disembunyikan dari hakim tanpa penanda, lewat
  konfigurasi git, variabel lingkungan, atribut, atau bentuk berkas.
- Keluaran yang bisa menipu terminal, misalnya karakter kontrol atau
  bidi yang sampai mentah.

Yang di luar cakupan, dan sudah tertulis sebagai batas di README:
hakim yang menurunkan severity atau melalaikan temuan sepenuhnya,
parafrasa dan salah eja di bawah label ditolak, isi biner dan submodule
yang memang tidak dinilai, balapan ABA, symlink jahat, dan penyerang
yang mengendalikan repo atau mesin operator. Laporan soal itu tetap
dibaca, tapi jawabannya biasanya dokumentasi, bukan lapisan baru.

Kode di `arsip/` berstatus advisory dan diketahui fail-open: pemblokir
markdown di sana bisa lolos tanpa peringatan. Itu bukan temuan baru,
dan perbaikannya adalah tidak memakainya.

## Melaporkan

Pakai [private vulnerability reporting](https://github.com/KuroriShizuri/muse-harness/security/advisories/new)
GitHub, dengan reproducer yang jalan: rentang commit atau skrip yang
membangunnya, berkas hakimnya, dan keluaran yang kamu dapat. Satu
operator yang memelihara ini, jadi tidak ada SLA; laporan dengan
reproducer biasanya dijawab lebih dulu daripada yang tanpa.
