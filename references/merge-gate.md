# Gerbang merge (merge gate) — §17.3

Distilasi Q3 ronde 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
merge 3-arah sudah [ADA] sebagai praktik; `scripts/merge_gate.py` +
`invariants.yaml` (CANVAS_BASE, verifikasi pasca-merge gagal-keras,
daftar invarian): [REKOMENDASI] Opus yang kini diimplementasikan.

## Masalah (K-3): merge bisa membuang perbaikan kanonis

Bukti (introspeksi 29 Nov 2026):

- Fix1 masukkan `parse_verdict` dari merge clone: `git diff`
  menunjukkan tidak ada perubahan, padahal fix1 sudah di-merge dari
  kanvas lain. Jika merge dilakukan dengan cara yang salah, perbaikan
  kanonis bisa hilang tanpa terdeteksi.
- `git status` bersih setelah merge tidak membuktikan perbaikan kanonis
  masih ada — hanya membuktikan working tree bersih.

## Alur merge (Q3(a), verbatim maknanya)

1. Sebelum merge, catat `CANVAS_BASE` — commit terakhir yang sudah
   di-merge dari kanonis ke kanvas, beserta hash tree-nya.
2. Hitung perubahan: `K = file yang berubah dari base ke kanonis`,
   `V = file yang berubah dari base ke kanvas`.
3. Untuk tiap file di `K ∩ V`: merge 3-arah. Untuk tiap file hanya di
   `K` (K-saja): jangan-sentuh (kanvas sama dengan base; hasil merge
   mengambil kanonis apa adanya). Untuk tiap file hanya di `V`
   (V-saja): salin dari kanvas.
4. Salin direktori utuh dilarang — hanya file yang berubah yang
   disalin, satu per satu, dengan alasan yang tercatat.
5. Setelah merge, verifikasi: (a) file yang hanya berubah di kanonis
   harus sama persis dengan kanonis; (b) file yang berubah di kedua
   sisi harus mengandung perubahan dari kedua sisi — tiap salinan
   kanonis DAN tiap salinan kanvas (multiset, dikurangi salinan yang
   dihapus pihak lain), dan baris yang dihapus salah satu pihak tidak
   boleh muncul kembali kecuali pihak lain menambahkannya sendiri;
   file yang hanya berubah di kanvas harus sama persis dengan kanvas;
   (c) invarian (lihat bawah) lolos atas tree hasil merge.
6. Bila verifikasi gagal: merge DITOLAK, ulangi dari langkah 1 dengan
   `CANVAS_BASE` yang benar.

Implementasi: `scripts/merge_gate.py` sub-perintah `pre`
(K/V/KONFLIK + keputusan per berkas) dan `post` (verifikasi
pasca-merge gagal-keras, exit 1). `CANVAS_BASE` dibaca dari
`--base-dir` atau `canvas_base.json` di kanvas (`{base_sha,
base_dir}`); tanpa itu merge ditolak (ValueError). Keputusan per
berkas: `salin` (V-saja), `salin (berkas baru)`, `merge-3-arah`
(KONFLIK), `jangan-sentuh` (K-saja). Salin direktori utuh dilarang.

## Verifikasi pasca-merge (Q3(b), gagal-keras)

`merge_gate.py post` gagal-keras (exit 1) bila salah satu terjadi:

- (c1) file K-saja di merged ≠ kanonis (regresi kanonis — ini pola
  regresi yang ditemukan saat menulis tes: `skill.md` kanvas yang
  sama dengan base bukan di V melainkan K-saja, jadi `jangan-sentuh`
  adalah pola regresinya);
- (c1) file KONFLIK: tiap salinan kanonis harus tetap ada di merged
  (multiset — perlu(L) = jumlah salinan L di kanonis dikurangi salinan
  yang dihapus kanvas sendiri; selisih himpunan buta terhadap
  multiplisitas), DAN tiap baris yang dihapus kanonis sejak base tidak
  boleh muncul kembali di merged, KECUALI kanvas menambahkannya
  sendiri (baris itu ada di tambahan multiset kanvas vs base untuk
  berkas itu) — M-4 fix1. CERMINANNYA (M-9 fix4): tiap salinan kanvas
  harus tetap ada di merged (multiset — perlu(L) = jumlah salinan L di
  kanvas dikurangi salinan yang dihapus kanonis sendiri), DAN tiap
  baris yang dihapus kanvas sejak base tidak boleh muncul kembali di
  merged, KECUALI kanonis menambahkannya sendiri; file V-saja (kanvas
  mengubahnya, kanonis tidak) harus sama persis dengan kanvas di merged;
- (c2) file merged ≠ kanonis tetapi tidak ada di V (perubahan tak
  diklaim), atau file kanonis yang hilang di merge tetapi tidak
  diubah kanvas;
- (c3) satu invarian dari `invariants.yaml` gagal atas tree merged.

## Invarian (Q3(c))

`invariants.yaml` di root kanvas (baru), 6 entri (5 contoh Opus +
`pointer_compare` yang ada di berkas tetapi tidak disebut dokumen
distilasi awal — D-7 fix1):

1. `rubric_v1.2.yaml` tidak berubah — sha256 `4aecbbaf...` (cek
   terhadap sha kanonis yang tercatat).
2. `calibration/cases` tetap 102 kasus (entri `kasus_kalibrasi_102`,
   ditambahkan fix1 — dokumen distilasi awal menjanjikannya tetapi
   berkas tidak memuatnya, jadi `merge_gate.py post` tidak memeriksa
   ukuran set kalibrasi; kini diperiksa).
3. `runs/runs.jsonl` tetap 2 baris.
4. `run_judge.py --self-test` lolos — expect ditulis `"257"` (angka
   TERUKUR fix4 — self-test bertambah karena konversi assert→check
   EGM-B2-3; fix2 menulis 177, fix1 174, distilasi 134, Opus menulis
   117 — era v1.3, stale).
   Invarian memakai angka terukur dan harus diperbarui tiap kali
   self-test run_judge bertambah.
5. Tidak ada kata terlarang di `SKILL.md` + `references/` + `scripts/`
   (0 — hitungan kata terlarang di tiga path itu harus tetap 0; ID
   invarian yang memuat kata itu hanya boleh ada di `invariants.yaml`
   root, yang tidak di-grep).
6. `pointer_compare` — `SKILL.md` menyebut `compare_harness.py`
   (paritas Python↔Rust tetap dirujuk).

Ke-6 invarian ini yang diperiksa `merge_gate.py post`/`invariants`
atas pohon merged (cek atas kanvas fix1 adalah riwayat, bukan
jaminan pohon kini). Format entri mendukung `cmd`+`expect` /
`expect_prefix` / `regex`+`expect` (grup tangkap pertama) /
`file`+`regex`+`min`. `merge_gate.py invariants <dir>`
menjalankan invariants.yaml atas satu direktori.

Asumsi kepercayaan (C-5, diperbarui K1c-1): `_cek_invariant`
menjalankan perintah shell (`shell=True`) dari berkas invarian
UTAMA saja (default kanonis, atau `--invariants` eksplisit pilihan
operator) — aman selama berkas itu dipercaya sebagai berkas
kanonis/operator. Union `post` atas `merged/invariants.yaml`
(tulisan kanvas yang sedang diverifikasi, belum tepercaya) HANYA
menjalankan entri `file`/`regex`: entri `cmd` merged yang baru/
berbeda dari berkas utama = INVARIAN-GAGAL eksplisit tanpa
eksekusi, dan entri `cmd` yang identik persis terwakili run utama
(tidak dijalankan ulang). Operator yang menyetujui `cmd` merged
baru (mis. update angka `expect`) menjalankannya lewat
`--invariants merged/invariants.yaml` eksplisit.

## Self-test

- `merge_gate.py --self-test` (**29 pemeriksaan**): vektor salin-utuh →
  REGRESI; perubahan tak diklaim; invarian gagal; tanpa CANVAS_BASE →
  merge ditolak; happy path pre/post; file baru; konflik; M-4 fix1
  (penghapusan kanonis kembali, duplikasi kanonis hilang satu salinan,
  pengecualian kanvas-menambah-sendiri) + M-9/M-10 fix4 (perbaikan
  kanvas hilang, V-saja isi sampah, penghapusan kanvas kembali,
  penghapusan kanvas dihormati, canvas_base.json/merge-gate-post.json
  diabaikan inventaris hanya pada path root persis, EGM-B-2) +
  konflik biner byte-identik kanonis/kanvas (EGM-B-5).
