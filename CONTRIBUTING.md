# Berkontribusi

Alat ini kecil dengan sengaja: satu berkas `judge.py`, tanpa dependensi
selain Python 3.10+ dan git, untuk satu operator dengan hakim LLM yang
ceroboh tetapi tidak bermusuhan. Kontribusi yang paling berguna adalah
reproducer yang jalan untuk perilaku yang salah di dalam model ancaman
itu. Lapisan baru untuk ancaman di luar modelnya hampir pasti ditolak,
karena persis itulah yang dulu membuat harness lama membengkak sampai
diturunkan jadi advisory.

## Menjalankan semuanya

```bash
python -m unittest discover -s tests -v
python contoh/jalankan.py
pip install -e ".[dev]"
ruff check judge.py tests contoh laporan/*.py
mypy
coverage run -m unittest discover -s tests && coverage report
python laporan/verifikasi_gabungan.py
```

Tesnya membangun repo git sungguhan di direktori sementara, jadi tidak
butuh fixture dan tidak butuh jaringan. CI yang mengikat
menjalankannya di Ubuntu dan macOS. Windows tidak didukung sejak mode
cek/cek-loop masuk (baterainya gagal di sana; lihat README), dan job
Windows di CI hanya non-blocking berlabel jelas supaya kegagalannya
tetap terlihat.

## Aturan yang tidak bisa ditawar

- Klaim README hanya sejauh angka yang terukur. Jangan menaikkan klaim,
  melunakkan batas, atau menghapus laporan negatif di `laporan/`.
- Perubahan perilaku wajib disertai tes, dan temuan tanpa reproducer
  yang jalan turun jadi catatan, bukan perbaikan.
- Perubahan prompt membuat angka pengukuran lama tidak otomatis
  berlaku lagi. Dua tes hash prompt menjaga suntingan diam-diam; kalau
  tes itu merah, itu memang maksudnya, dan PR-nya harus bilang begitu.
- Triase dan nilai sengaja tidak berbagi prompt maupun gramatika.
- Jangan menghidupkan kode `arsip/`, memasukkannya ke CI atau
  packaging, atau melunakkan peringatan di baris pertama README-nya.
- Jangan menambah pintu masuk, implementasi kedua, atau dependensi
  runtime tanpa pengukuran yang menuntutnya.

## Gaya

Bahasa kodenya Indonesia, termasuk nama fungsi dan komentar, karena
begitulah operatornya membacanya. Komentar menjelaskan kenapa, bukan
apa. Ruff di sini gerbang kebenaran, bukan reformat: `judge.py` sengaja
padat, jadi jangan mengirim PR yang isinya memformat ulang berkasnya.

## Pull request

Satu perubahan logis per PR, dengan reproducer atau tesnya lebih dulu
di deskripsi. Sebutkan platform yang kamu uji sendiri; CI yang hijau
sudah cukup untuk sisanya.
