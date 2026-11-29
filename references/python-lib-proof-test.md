# Proof test profil kedua: python-lib (ronde 7 Q10 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum dijalankan dan belum diuji. Proof ini membuktikan
pemisahan generik-vs-domain di §14 rubrik: harness harus generik, semua
yang khas JLPT tinggal di profil. Isi profil python-lib yang diuji di
sini adalah rancangan di `references/profile-python-lib.md` (ronde 6 Q4).

## Langkah-langkah

1. Tandai titik awal. Buat tag harness-proof-start. Catat harness_hash =
   hash(git ls-files | grep -v '^profiles/' | isi).
2. Pilih pustaka nyata. Pustaka kecil yang sudah punya tes dan anotasi
   tipe, dengan commit yang di-pin sebagai snapshot dasar.
3. Tulis isi profil, dan hanya di profiles/python-lib/. Isinya:
   profile.yaml, kriteria.yaml, anchors_domain.yaml, sources.yaml,
   plugin (test_weakening, api_surface, dependency_diff, version_bump),
   parser untuk mypy_summary dan ruff_summary, scripts/api_snapshot.py,
   dan breaker_allowlist.
4. Uji jalur positif. Ambil 3 commit nyata dari riwayat pustaka itu, lalu
   jalankan preflight, pembangun paket, dan run_judge dengan N=1.
   Ketiganya harus menghasilkan verdict yang masuk akal dan lolos cek
   mekanis.
5. Bangun set kalibrasi.
   - Sekitar 62 kasus mengikuti komposisi profil (ronde 6 Q4), sebagai
     set tuning yang ditulis pengembang.
   - Holdout sekitar 20 kasus ditulis steward (Q6).
   - Siapkan pool canary kecil: 6 positif dan 4 negatif.
6. Jalankan CI kalibrasi dengan --profile python-lib, ambang default, set
   tuning, lalu holdout lewat tag rc.
7. Cek separasi. git diff harness-proof-start -- . ':!profiles/' harus
   kosong, dan harness_hash harus tidak berubah.
8. Kriteria lulus proof. Diff harness kosong, dan gerbang kalibrasi lulus
   di holdout. Kalau ada gerbang yang gagal, kegagalan itu harus bisa
   ditelusuri ke profil, bukan ke harness.

## Daftar cek "separasi gagal"

Setiap item di bawah adalah bukti bahwa harness belum generik.

| # | Perubahan yang terpaksa dilakukan di luar profiles/ | Kategori |
|---|---|---|
| 1 | Menghapus atau mengubah literal domain di kode harness. Uji dengan rg -i 'jlpt\|kanji\|reading\|naturalness\|furigana\|N[1-5]\b\|golden\|routing' di luar profiles/. Setiap kecocokan adalah kegagalan | Kebocoran domain |
| 2 | Angka baterai yang ditulis langsung di kode (42, 7, 30, 58, 41, 19) atau nama suite JLPT di preflight generik | Kebocoran domain |
| 3 | if kriteria_id == "K-…" di kode, atau kelas kritis yang ditulis langsung alih-alih dibaca dari kriteria.yaml | Kebocoran domain |
| 4 | Pembangun paket mengasumsikan TSV, kolom tertentu, atau path data/vocab/ | Kebocoran domain |
| 5 | Format locus hanya mendukung berkas:L<n>, sehingga locus fungsi seperti src/core.py::parse tidak bisa dicocokkan di agregasi N=3 | Fitur generik kurang |
| 6 | Registry parser tertutup, sehingga mypy_summary dan ruff_summary harus ditambah ke kode harness, bukan didaftarkan dari profil | Fitur generik kurang |
| 7 | Preflight generik hanya memahami suite berbasis jumlah (min_count), sehingga gagal pada expect: {errors: 0} atau parser: exit_code | Fitur generik kurang |
| 8 | Suite dengan matrix (beberapa versi Python) tidak bisa direpresentasikan di TES dan PETA tanpa mengubah pembangun paket | Fitur generik kurang |
| 9 | Komposisi kalibrasi (36/10/10/…) atau gerbang "escape per jenis 1, 2, 3, 6" ditulis langsung di CI, bukan dibaca dari profil | Kebocoran domain |
| 10 | Teks template berisi kata domain di luar {{placeholder}}, atau parameter lang diabaikan | Kebocoran domain |
| 11 | Lensa EGM (terutama naturalness) ditulis langsung di brief, bukan dibaca dari profil | Kebocoran domain |
| 12 | Monitor atau baseline drift tidak dipartisi per profil, sehingga baseline JLPT bercampur dengan python-lib | Fitur generik kurang |
| 13 | Pool canary, set kalibrasi, atau holdout memakai path global, bukan path per profil | Fitur generik kurang |
| 14 | Allowlist breaker atau entrypoint eksekusi ditulis langsung di kode harness | Kebocoran domain |
| 15 | Aturan keterbatasan, eskalasi severity, atau hierarki sumber memuat kondisi domain (misalnya "contested" atau sumber JLPT tertentu) | Kebocoran domain |

## Tindakan kalau salah satu item muncul

1. Jangan perbaiki diam-diam di tengah proof. Catat di
   proof/separasi_log.md: nomor cek, berkas dan baris, perubahan yang
   dibutuhkan, dan kategorinya. Kategori ada tiga: kebocoran domain, fitur generik kurang, atau bug.
2. Perbaiki dengan membuat titik ekstensi generik di harness. Nilai yang
   tadinya ditulis langsung dipindah ke profil JLPT, dan profil python-lib
   mengisi nilainya sendiri, misalnya daftar kriteria kritis.
3. Regresi profil JLPT. Karena kode harness berubah, jalankan kalibrasi
   penuh JLPT. Metriknya tidak boleh memburuk. Naikkan versi harness.
4. Tambahkan pencegah kekambuhan. Untuk kebocoran domain, masukkan pola
   literalnya ke lint denylist di CI. Untuk fitur generik kurang, tambahkan
   tes yang gagal kalau fitur itu hilang.
5. Ulangi proof dari tag baru, misalnya harness-proof-start-2. Proof
   dinyatakan lulus hanya kalau satu putaran penuh selesai dengan diff
   harness kosong. Kalau ada lebih dari 3 perbaikan dalam satu putaran, proof belum cukup sebagai bukti. Ulangi dengan profil ketiga yang berbeda jauh, misalnya bundle dokumentasi saja tanpa kode.
