# Pola hijau palsu (false-green patterns) — §17.2

Distilasi Q2 ronde 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
preflight sudah [ADA] (memastikan tidak ada file yang dilewati,
perintah gagal, atau kondisi yang tidak dieksekusi); canary negatif
sudah [ADA] (v1.4 fix5) dan wajib di tiap suite; `tree_sha` sudah [ADA]
dan direkam di `build_sha`; `preflight.py --battery` (kontrak log +
skema suite): [REKOMENDASI] Opus yang kini diimplementasikan.

## Masalah (K-2): "hijau" dari baterai tidak membuktikan apa-apa

Bukti (introspeksi 29 Nov 2026):

- Baterai 29 Nov siang: 9/9 "hijau" 44,9x atas fix1 yang
  `git status`-nya tidak berubah — tapi tidak ada yang membuktikan
  baterai benar-benar dijalankan di pohon itu. Bisa jadi runner
  mengeksekusi berkas dari cabang lain, atau log dari run lama.
- Baterai 25 Nov: 2 dari 6 baterai "hijau" padahal tidak pernah
  dijalankan — baterai gagal dibuka (file tidak ditemukan) sehingga
  runner menerjemahkan "tidak ada output" sebagai "semuanya
  berhasil". Dampak: klaim "semua baterai hijau" menutupi dua run yang
  tidak pernah ada.

## Definisi (Opus Q2(a))

Satu klaim "semua baterai hijau" hanya berarti: semua suite tercatat
`lolos=true` untuk `tree_sha` yang sama dan sesuai dengan input yang
diminta. Klaim itu tidak berarti: perubahan memperbaiki apa pun, atau
semua kasus relevan diuji. Klaim "baterai yang relevan hijau" berarti
peta CHG → tes relevan sudah diperiksa lengkap.

## Pola-pola hijau palsu (Q2(b), verbatim maknanya)

1. runner tidak dieksekusi — file tidak ditemukan, error ditulis ke
   /dev/null, path salah;
2. perintah berhasil tanpa menjalankan apa pun — `python3
   run_judge.py --self-test` yang dijalankan dari direktori lain,
   sehingga `--self-test` menemukan modul yang berbeda, atau skrip yang
   gagal diimpor sehingga pytest menangkap 0 tes (kasus battery
   v14-TP/SL: scipy sistem rusak → ImportError → pytest menangkap 0
   tes, tetap "hijau");
3. hasil dari tree yang salah — `git stash`, `git reset --hard`,
   atau pindah cabang; bisa terjadi dalam satu sesi jika runner
   beralih konteks;
4. hasil dari waktu yang salah — log dari kemarin, sebelum perubahan,
   atau dari cabang lain;
5. tes yang di-skip tidak terhitung — "9/9 hijau" atas subset, bukan
   atas keseluruhan, tanpa ada yang memeriksa apakah seluruh suite
   sudah dijalankan;
6. tes pasif — pemeriksaan yang hanya memeriksa "tidak ada error"
   tanpa input yang dirancang untuk gagal;
7. skrip berubah di tengah jalan — `importlib.reload` atau berkas
   yang ditimpa setelah uji;
8. tidak ada bukti yang bisa diuji ulang — hanya "hijau" tanpa
   `tree_sha` atau tanpa log output;
9. output yang tidak terverifikasi — runner melaporkan hasil tanpa
   membuktikan hasil itu berasal dari perintah yang diminta.

## Kontrak log (Q2(c), [REKOMENDASI] → diimplementasikan)

Setiap suite di `battery.yaml` harus mengikuti skema:

```yaml
- name: selftest-scripts
  cmd: "cd {tree} && python3 scripts/run_judge.py --self-test"
  tree_arg: required
  expected_min: 257
  summary_regex: "OK \\(run_judge: (?P<RAN>\\d+) pemeriksaan"
  skip_allowlist:
  negative:
    - fix1
  invarian:
    - "tidak ada berkas yang berubah: git status bersih"
    - "tidak ada bare kata terlarang di skill + referensi"
  total_manifest: 257
```

- `summary_regex`: regex dengan grup bernama RAN/SKIP/PASS, atau 3 grup
  posisional berurutan, atau RAN saja (tepat 1 grup — SKIP=0, PASS=RAN;
  N-D-1 fix2: hanya untuk baris ringkasan yang memang membawa satu
  angka, mis. baris nyata `self-test: OK (run_judge: 257 pemeriksaan`
  dari `run_judge --self-test` — contoh di atas memakai bentuk ini
  karena baris itu tidak punya angka SKIP/PASS; suite yang runner-nya
  bisa me-skip WAJIB memakai bentuk 3 grup, karena RAN-saja
  menyembunyikan skip).
- `expected_min`: total pemeriksaan minimum yang harus tercatat.
- `skip_allowlist`: daftar tes yang boleh di-skip; SKIP di luar daftar
  → HP-1, `preflight` gagal.
- `negative`: DAFTAR NAMA canary negatif (M-5 fix1; string tunggal
  diterima sebagai 1 nama); tiap nama harus tercatat di log sebagai
  `CANARY_NEGATIF=<nama> HASIL=GAGAL` (fail-closed bila LOLOS atau
  tidak tercatat — HP-2 bila log tidak punya GATE, HP-6 bila RAN
  tidak sama total_manifest).
- `invarian`: daftar invarian yang diverifikasi atas tree.
- `cmd` contoh di atas bisa dijalankan apa adanya sesudah `{tree}`
  diganti path pohon: `run_judge.py` tidak punya flag `--tree`
  (D-9 fix4 — contoh lama `--self-test --tree {tree}` selalu gagal
  argumen tak dikenal), jadi pohon dibawa lewat `cd {tree}`.
- `tree_arg`: harus `"required"` (C-10 fix1 — nilai lain → gagal
  skema). `tree_arg` adalah penanda ("tree wajib dibawa sebagai
  argumen"), bukan nama flag — flag-nya ada di `cmd` sebagai `{tree}`
  (contoh dokumen awal menulis `--tree` di sini; diselaraskan ke
  `required` agar contoh itu sendiri lolos skema); `cmd` harus
  memuat `{tree}` (HP-3 bila tidak).
- `expected_min` / `total_manifest`: harus int (C-10 fix1 — null →
  pesan skema, bukan TypeError).
- `total_manifest`: jumlah total pemeriksaan yang diharapkan.

Setiap suite juga wajib mencatat:

- `TREE_SHA=<sha>` di log (tree SHA saat dijalankan);
- baris yang cocok dengan `summary_regex` (dengan grup bernama
  RAN/SKIP/PASS, atau RAN saja — lihat di atas);
- `GATE=<nama> LOLOS=<0/1>` (bila tidak ada → HP-2);
- `CANARY_NEGATIF=<nama> HASIL=GAGAL` (atau LOLOS, yang menandakan
  pelanggaran);
- `SKIP_ALASAN=<daftar>` bila SKIP>0.

Implementasi: `scripts/preflight.py --battery battery.yaml
--battery-log log.txt --tree-sha <sha>` (`check_battery`).
Kontraknya diperiksa mekanis: RAN < expected_min → HP-1; SKIP di luar
allowlist → HP-1; log tanpa GATE → HP-2; TREE_SHA beda → HP-3; cmd
tanpa `{tree}` → HP-3; regex tidak cocok → HP-4; invarian kosong →
HP-5; RAN ≠ total_manifest → HP-6; canary LOLOS atau tidak tercatat →
pelanggaran.

Adaptasi yang diputuskan saat implementasi: `yaml_lite` TIDAK
mendukung flow collection `[]` — daftar kosong di battery.yaml ditulis
sebagai kunci tanpa nilai (null), bukan `[]` seperti contoh Opus; dan
`negative` ditulis sebagai daftar blok (M-7 fix1 — contoh di atas
memakai bentuk yang didukung `yaml_lite`, dan `preflight.py
--self-test` memuat contoh dokumen itu lewat `yaml_lite.load`).

## Canary negatif (v1.4 fix5, [ADA])

Setiap suite harus punya canary yang sengaja dirancang gagal bila
runner tidak benar-benar mengeksekusi. Bila canary lolos, berarti
runner tidak jalan dan seluruh suite ditolak. Contoh: `fix1` di
`battery.yaml` di atas. Prinsip: bukti negatif lebih kuat dari bukti
positif — "gagal saat harus gagal" lebih meyakinkan daripada "hijau
saat harus hijau".

## Self-test

- `preflight.py --self-test`: vektor happy path + HP-1 (RAN <
  expected_min; SKIP di luar allowlist) + HP-2 (tanpa GATE) + HP-3
  (TREE_SHA beda; cmd tanpa `{tree}`) + HP-4 (regex tak cocok) + HP-5
  (invarian kosong) + HP-6 (RAN ≠ total_manifest) + canary LOLOS /
  canary tak tercatat + skema tanpa `negative` + grup bernama
  + `check_battery` atas contoh `battery.yaml` di dokumen ini apa adanya
  (N-D-1 fix2: ok=True dengan log yang memenuhi kontrak lain).
- `diff_test.py`: preflight ~53–117x, build-packet ~46–143x,
  score-calibration ~11–22x (kecepatan relatif terhadap harness Rust;
  bukan klaim "hijau"). Rasio BERVARIASI MENURUT BEBAN MESIN —
  pengukuran reviewer dua kali (77,0x/82,6x/16,3x dan 77,4x/82,8x/
  15,6x), pengukuran distilasi (117,4x/142,7x/21,8x), dan pengukuran
  fix1 di mesin berbeban (52,9x/45,5x/10,9x) berbeda jauh; yang
  dinilai adalah 0 beda paritas, bukan angka rasionya.
