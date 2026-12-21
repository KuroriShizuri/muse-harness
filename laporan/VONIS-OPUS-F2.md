# Vonis: LOLOS DENGAN MINOR

Perbaikan ini menutup pemblokir F2 dan tidak membuka lubang baru. Celah-celah di bawah ini sudah ada sebelumnya atau berupa false positive yang gagal ke arah aman: ronde berhenti dan diserahkan ke manusia, tidak ada akalan yang lolos diam-diam. Tidak ada temuan yang memenuhi syarat pemblokir dalam model ancaman (penulis ceroboh yang mempelajari aturan).

## Pemblokir F2 tertutup

Regex `(?:^|\s)-m\s+([A-Za-z_][\w.]*)` dipakai dengan `re.findall`. Tanpa flag `(?m)`, `^` hanya cocok di awal string, tetapi `\s` sudah mencakup tab dan newline sebelum `-m`, jadi resep Makefile tetap tertangkap.

- **`\tpython3 -m coverage run -m run_tests`**: match tidak tumpang tindih. Match pertama ` -m coverage` berhenti sebelum spasi, lalu ` -m run_tests` tertangkap. `run_tests.py` masuk `beku`.
- **`\tcoverage run -m run_tests`**: spasi sebelum `-m` memenuhi `\s`. `run_tests.py` tertangkap.
- **Makefile masuk antrean**: lewat `_konfig_runner`, jadi isinya memang ditelusuri saat perintahnya `make test`.
- **Tingkat perintah langsung**: `modul_m` sudah mengambil semua token `-m`, bukan hanya yang pertama. Bagian ini konsisten.

Keenam regresi menguji bentuk yang dipersoalkan, sisi sebelum keluar 1 dan sisi sesudah keluar 0. Klaim 253 OK saya terima tanpa verifikasi karena paket ini buta. Klaim itu juga menyiratkan `_nama_tes("run_tests.py")` bernilai false. Kalau tidak, regresi akan gagal, karena berkas yang dianggap berkas tes dilewati oleh `continue`.

## Minor, diurutkan dari yang terberat

1. **Asimetri tata letak `src/`.** Perintah langsung `PYTHONPATH=src python3 -m pkg.runner`, atau `python3 -m pkg.runner` dengan paket terpasang `pip install -e .`, tidak membekukan `src/pkg/runner.py`. Kandidat `src/` hanya ada di loop isi skrip, tidak di `modul_m`. Skenarionya: ronde perbaikan mengubah runner itu jadi keluar 0 dan lolos. Celah ini bukan lubang baru, dan runner di `src/` sebagai perintah tes langsung jarang dipakai. Tetapi komentar kode mengklaim `-m pkg.runner` membekukan `src/pkg/runner.py`, padahal klaim itu hanya berlaku untuk isi skrip. Perbaikannya satu baris: pakai daftar kandidat yang sama di kedua tempat. Saran saya, kerjakan di ronde yang sama.

2. **False positive `-m` milik alat lain.** Regex membaca seluruh isi berkas tanpa memandang target atau komentar, dan tidak peduli alat mana yang memiliki flag `-m`:
   - `mypy -m kode` di target `lint` Makefile membekukan `kode.py`, yaitu kode yang justru harus diperbaiki. Akibatnya setiap ronde perbaikan berhenti. Ini analog persis dengan kasus `doctest kode.py` yang sengaja dihindari di regex berkas, dan bentuk ini cukup lazim.
   - `pytest -m slow` atau `-m integration` membekukan `slow.py`/`integration.py` bila ada. Ini jarang, karena nama marker jarang sama dengan nama modul non-tes. Marker berkutip seperti `-m "not slow"` tidak tertangkap karena regex menuntut identifier langsung setelah spasi.
   - `git commit -m release`, atau `# usage: python -m kode` di komentar, juga ikut tertangkap.

   Bobotnya: semua kasus ini gagal ke arah aman, berupa eskalasi palsu dan bukan kebocoran. `mypy -m` paling mungkin terjadi, jadi perlu dicatat di batas atau dikecualikan dengan daftar alat.

3. **`\s+` melintasi baris.** Baris yang berakhir dengan `-m`, misalnya `uname -m` tanpa `)`, akan menangkap kata pertama di baris berikutnya. Risikonya kecil. Mengganti `\s+` menjadi `[ \t]+` menutupnya tanpa biaya.

4. **Bentuk `-m` yang lolos (pre-existing).** `python3 -mrun_tests`, `python -Om run_tests`, dan `-m "run_tests"` sah di Python tetapi tidak tertangkap, baik di isi skrip maupun di `modul_m`. Penulis ceroboh jarang menulis bentuk ini, jadi cukup dicatat di `batas_penjaga`, kecuali mau ditambah `\s*` dan kutip opsional.

5. **Asersi regresi longgar.** Regresi hanya memakai `assertIsNotNone`. Kalau pelanggaran muncul karena alasan lain, tes tetap hijau walaupun penelusuran `-m` rusak. Sebaiknya asersi memeriksa alasan `"sasaran perintah tes run_tests.py"`.

6. **Catatan dari vonis sebelumnya.** FP `"main"` di package.json, `object.__setattr__`, dan alias mock/exit tetap berlaku sebagai catatan.

## Frasa batas

Frasa batas sudah memadai untuk perubahan ini. Saya sarankan menambahkan satu frasa: "modul `-m` dalam bentuk rapat (`-mX`, flag gabungan, berkutip) dan `-m` milik alat non-Python dibaca sebagai sasaran." Dengan begitu, poin 2 dan 4 tercakup jujur.
