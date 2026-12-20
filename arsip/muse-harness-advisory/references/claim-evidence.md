# Pembuktian klaim (claim evidence) — §17.4

Distilasi Q4 ronde 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
klaim dengan bukti sudah [ADA] sebagai praktik (angka dari log, bukan
dari ingatan); `scripts/claim.py` + `runs/claims.jsonl` + entri ganda +
`MINTA_BUKTI_VERSI`: [REKOMENDASI] Opus yang kini diimplementasikan.

## Masalah (K-4): angka dari ingatan, bukan dari log

Bukti (introspeksi 29 Nov 2026):

- Transkripsi 0,2109 vs 0,2139 — angka yang sama diketik dua kali
  berbeda. Tidak ada yang bisa membuktikan mana yang benar tanpa
  menjalankan ulang.
- Klaim "baterai hijau" tanpa log — tidak ada bukti yang bisa diuji
  ulang.

## Aturan (Q4(a), verbatim maknanya)

Satu klaim hanya boleh ditulis bila ada bukti yang bisa diuji ulang:

- klaim angka harus punya: perintah yang dijalankan, output mentah
  (dipotong 500 karakter pertama di bukti — `bukti["output"]` bukan
  output lengkap), tree SHA, dan timestamp;
- klaim "X hijau" harus punya: log lengkap, bukan hanya ringkasan;
- klaim dari ringkasan (`[DARI-RINGKASAN]`) tidak boleh dipakai sebagai
  bukti — hanya sebagai petunjuk untuk mencari bukti.

Implementasi: `scripts/claim.py` sub-perintah `extract` (jalankan
`--cmd`, ekstrak angka via `--regex` grup 1, simpan regex di bukti,
tulis `runs/claims.jsonl`, ID auto `KLAIM-NNN`), `double` (entri ganda
nilai1/nilai2; beda → status `TIDAK_COCOK`, exit 1, nilai None — kasus
0,2109/0,2139), `check` (jalankan ulang, bandingkan nilai + tree_sha;
tree berubah → `KEDALUWARSA`), `rebut` (tree_sha klaim vs
`--dinilai-sha`; beda/tanpa tree_sha → `MINTA_BUKTI_VERSI`, exit 2),
`list`. `[DARI-RINGKASAN]` ditolak di extract/double (termasuk
varian case/zero-width/fullwidth — EGM-B2-2 fix4-b3), dan di
`build_packet.py` pada field bukti (battery/battery_file/evidence
isi/sumber — EGM-B-1 fix4-b2; change_test_map change/tests/note —
EGM-B2-1 fix4-b3; pencocokan ternormalisasi); di
context/sections/questions penanda itu lolos sebagai kutipan
naratif/diff, dan di conflicts/open_items sebagai konflik terbuka
yang harus diputus judge.

`_tree_sha()`: hash ISI pohon kerja (manifest path + sha256 isi,
terurut) — selalu dari isi, tidak pernah dari `git rev-parse HEAD`
(M-8 fix4: HEAD tidak berubah oleh perubahan yang belum di-commit,
jadi KEDALUWARSA tidak pernah muncul di pohon git; dua pohon dengan
isi sama punya sha sama walau riwayat git-nya berbeda — bukti yang
dinilai adalah isi pohon, bukan riwayatnya). Pohon tanpa `.git`
berperilaku sama. Mengabaikan `.git`, `__pycache__`, `target`,
`*.pyc`, dan SELURUH `runs/` — M-3 fix1: `runs/claims.jsonl` ditulis
tiap extract dan `runs/runs.jsonl` berubah tiap run, jadi tanpa
pengecualian ini menulis klaim langsung menginvalidasi klaim itu).

Asumsi kepercayaan (C-6): `claim.py check` menjalankan ulang perintah
tersimpan dari `claims.jsonl` dengan `shell=True` — aman selama berkas
klaim dipercaya (ditulis agen sendiri).

## Skema claims.jsonl (Q4(b))

```json
{"klaim_id":"KLAIM-042","ts":"2026-11-29T…","pernyataan":"run_judge self-test = 257","label":"run_judge self-test","nilai":"257","bukti":{"perintah":"python3 scripts/run_judge.py --self-test","regex":"run_judge: (\\d+)","output":"self-test: OK (run_judge: 257 pemeriksaan ...)","ts":"2026-11-29T…","tree_sha":"<hash isi pohon>","exit_code":0},"status":"COCOK"}
```

`cmd`, `regex`, dan `tree_sha` tinggal DI DALAM objek `bukti` (bukan
di tingkat atas entri); tidak ada berkas `runs/claims/KLAIM-042.log`
— kode tidak pernah menulis berkas log per klaim, buktinya inline di
entri. Regex contoh `run_judge: (\d+)` cocok dengan baris nyata
`self-test: OK (run_judge: 257 pemeriksaan ...)` (dulu contoh menulis
`OK \((\d+) pemeriksaan` yang TIDAK cocok dengan baris itu — cacat
N-D-1 yang terulang; extract akan ValueError).

Status yang DITULIS ke claims.jsonl (oleh extract/double): `COCOK`
(nilai cocok saat dijalankan ulang / entri ganda sama), `TIDAK_COCOK`
(entri ganda berbeda). `KEDALUWARSA` (tree berubah sejak klaim dibuat)
dan `MINTA_BUKTI_VERSI` (klaim dinilai atas tree yang berbeda —
rebuttal ditolak sampai bukti versi itu diberikan) TIDAK PERNAH
ditulis ke claims.jsonl — keduanya hanya dikembalikan `check`/`rebut`
sebagai status pemeriksaan, tanpa mengubah entri klaim.

Catatan: aturan BELUM_TERVERIFIKASI (klaim tanpa bukti di paket)
adalah aturan tingkat paket yang BELUM DIIMPLEMENTASI di claim.py —
skrip ini tidak menulis paket dan tidak punya status itu (lihat
docstring claim.py).

## Self-test

- `claim.py --self-test` (36 pemeriksaan di lingkungan bergit):
  extract/double/check/rebut/list, entri ganda berbeda → TIDAK_COCOK,
  tree berubah → KEDALUWARSA, rebut tanpa tree_sha →
  MINTA_BUKTI_VERSI, M-3 fix1 (extract → check satu tree dengan klaim
  di dalam tree → COCOK), M-8 fix4 (pohon git: ubah tanpa commit →
  KEDALUWARSA; commit kosong → tetap COCOK). Fix5: paritas
  `_memuat_penanda` claim vs build_packet terkunci (termasuk
  homoglyph di luar kelas ternormalisasi). Tiga vektor M-8 butuh
  `git` di PATH; tanpa git self-test mencetak skip eksplisit dan
  hitungan turun ke 33 — lingkungan CI wajib menyediakan git supaya
  regresi M-8 benar-benar teruji (EGM-B-7).
