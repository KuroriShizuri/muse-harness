# AGENTS.md

Alat satu berkas (`judge.py`) tanpa dependensi selain Python 3.10+ dan
git. Tesnya `python3 -m unittest discover -s tests -v`, contohnya
`python3 contoh/jalankan.py`. Keduanya membangun repo git sungguhan di
direktori sementara, jadi tidak butuh fixture.

Aturan yang menjaga alat ini tetap ramping:

- Klaim README hanya sejauh angka yang terukur. Hakim kedua belum
  terukur, dan kalimat itu tidak boleh hilang sebelum ada datanya.
- Model ancamannya satu operator dengan hakim yang ceroboh tapi tidak
  bermusuhan. Temuan di luar model itu dicatat sebagai di luar
  cakupan, bukan dikejar dengan lapisan baru.
- Perubahan perilaku wajib disertai tes, dan perubahan prompt
  membuat angka pengukuran lama tidak otomatis berlaku lagi.
- Jangan menambah pintu masuk, implementasi kedua, atau manifest
  ikatan tanpa pengukuran yang menuntutnya.
- Triase dan nilai sengaja tidak berbagi prompt maupun gramatika.
  Angka di laporan/ milik teks masing-masing, dan dua tes hash prompt
  menjaga suntingan diam-diam. Mode nilai jangan dilonggarkan atas
  nama triase; itu perubahan perilaku gerbang yang belum diukur.
- Laporan negatif gerbang tetap terbit di laporan/. Hasil triase yang
  bagus bukan alasan menghapus atau melunakkannya.
- Repo ini hasil penggabungan 20 Desember 2026: alat aktif di akar,
  harness lama di `arsip/` berstatus advisory. Jangan menghidupkan
  kode arsip, memasukkannya ke CI atau packaging, atau melunakkan
  peringatan di baris pertama README-nya. `laporan/verifikasi_gabungan.py`
  satu-satunya yang menjalankannya, untuk membuktikan fail-open-nya.

Rekayasa sejak 1.2.0: `pyproject.toml` satu modul eksplisit dengan
perintah `muse-harness`, versi hanya dari `judge.__version__`, dan
CI matriks mengikat Ubuntu/macOS pada Python 3.10 dan 3.13 ditambah
ruff, mypy (`check_untyped_defs`, kalau tidak hijaunya kosong),
cakupan, verifikasi gabungan, dan pemeriksaan isi wheel. Encoding
dinyatakan eksplisit di mana-mana, termasuk tes: locale cp1252
Windows menjatuhkan alat ini sekali, dan `tests/test_platform.py`
menjaganya di Linux juga. Mode eksekusi dan symlink di tes dibuat
lewat plumbing git, bukan pohon kerja. Windows di luar klaim sejak
mode cek/cek-loop masuk: eksekusi tes dan snapshot lingkungannya
memakai mekanisme POSIX (`preexec_fn`, process group, tata letak
venv `lib`/`bin`, pemecahan perintah `shlex`) tanpa padanan setara
di Windows; run 50875875083 windows 3.10 gagal 139 failures + 17
errors dari 399 tes. Job Windows di CI non-blocking dan berlabel
jelas, tetap menjalankan seluruh baterai supaya kegagalannya
terlihat; jangan mengklaim Windows lulus atau menaikkannya jadi
mengikat sebelum ada port Windows yang dirancang dan diukur
tersendiri.
