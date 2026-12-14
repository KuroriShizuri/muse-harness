# Alarm disiplin (discipline alarms) — §17.5

Distilasi Q5 ronde 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
preflight sudah [ADA] (memastikan tidak ada file yang dilewati,
perintah gagal, atau kondisi yang tidak dieksekusi); `scripts/preflight_agent.py` (cek D-KONOHA/D-TREE/D-IDEM/D-SUBAGENT/D-KLAIM/
D-MERGE) + field `disiplin` di `run_judge.py`: [REKOMENDASI] Opus
yang kini diimplementasikan.

## Masalah (K-5): disiplin agen tidak bisa dinilai dari dalam

Bukti (introspeksi 29 Nov 2026):

- Agen bisa mengklaim "sudah pakai Konoha" (akselerator pencarian
  opsional, bila terkonfigurasi) tanpa bukti — tidak ada yang
  memeriksa apakah Konoha benar-benar dipakai.
- Agen bisa mengklaim "sudah verifikasi penuh" tanpa bukti — tidak ada
  yang memeriksa apakah verifikasi benar-benar penuh.
- Agen bisa mengklaim "sudah baca berkas" tanpa bukti — tidak ada
  yang memeriksa apakah berkas benar-benar dibaca.

## Enam cek (Q5(a), verbatim maknanya)

| Kode | Cek | Kelas |
|------|-----|-------|
| D-KONOHA | Konoha terkonfigurasi dipakai (panggilan tercatat); tidak terkonfigurasi = dilewati, bukan pelanggaran | ringan |
| D-TREE | tree SHA di log cocok dengan tree yang dinilai | keras |
| D-IDEM | jalankan perintah 2x atas salinan segar, hasil sama | keras |
| D-SUBAGENT | subagent yang dijanjikan benar-benar selesai | ringan (keras bila run target juga berakhir) |
| D-KLAIM | baris berangka di laporan punya KLAIM- | ringan |
| D-MERGE | merge-gate-post.json ada dan ok=true | keras |

Kelas keras: pelanggaran → verdict UNCLEAR (bukan TIDAK VALID —
lihat §17.9: kegagalan agen menilai dirinya paling jauh membatasi
verdict ke UNCLEAR). Kelas ringan: 1 ringan → hanya dicatat; ≥2
ringan → UNCLEAR.

Implementasi: `scripts/preflight_agent.py` (baru). Output JSON
`{"versi": "d1", "pelanggaran": [{kode, kelas, detail}], "keras": n,
"ringan": n, "dilewati": [...]}`; exit 1 bila keras ≥1. Tanpa masukan
suatu cek → `dilewati`, bukan pelanggaran.

- D-KONOHA bentuk lemah: `today_calls=0` di hari dengan ≥1 run
  harness. Bentuk kuat: `--search-events N`>0 dan today_calls=0.
  Snapshot Konoha hanya diambil bila ada data pembanding, kalau
  tidak cek dilewati. Konoha opsional dan bukan bagian clone:
  lingkungan tanpa Konoha terkonfigurasi melewati cek ini, bukan
  melanggarnya.
- D-TREE: TREE_SHA di `--battery-log` vs `--tree-sha`.
- D-IDEM: jalankan `--idem-cmd` 2x atas salinan segar `--idem-dir`,
  run ke-2 harus diff kosong.
- D-SUBAGENT: butuh `--subagent-events` JSONL; keras bila run target
  juga berakhir. SETIAP send ke subagent berjalan adalah pelanggaran
  (D-8 fix1) — aturan "stuck" 2 observasi ≥10 menit + mtime output
  tidak berubah TIDAK diimplementasikan; docstring lama yang
  mengklaimnya sudah diperbaiki.
- D-KLAIM: baris berangka di `--laporan` tanpa `KLAIM-`; tahun
  4-digit (19xx/20xx) yang berdiri sendiri BUKAN klaim berangka
  (C-8 fix1).
- D-MERGE: `merge-gate-post.json` harus ada dan ok=true di
  `--merge-dir`.

`run_judge.py`: flag `--disiplin <berkas.json>` memuat hasil
preflight_agent; `_terapkan_batas_disiplin` menerapkan cap (keras≥1
→ UNCLEAR; ringan≥2 → UNCLEAR; ringan 1 → hanya dicatat). Field
`disiplin` dibawa di baris log `n3-summary` bila ada.

## Self-test

- `preflight_agent.py --self-test` (**113 pemeriksaan**): keenam cek +
  kombinasi keras/ringan + dilewati + C-8 (tahun saja lolos) +
  vektor M-4/M-5/M-6/M-7 fix4 (idem, subagent semua-send, klaim
  tanggal/§/versi, jam-beku lintas zona waktu). Fix5: pengenal
  D-KLAIM tidak salah-positif, D-IDEM berkas/dir tak terbaca,
  fifo, symlink materialisasi, pohon dalam, uid/gid/xattr.
- `run_judge.py --self-test` (§17): disiplin keras → UNCLEAR;
  disiplin ringan-2 → UNCLEAR; disiplin ringan-1 → hanya dicatat.
