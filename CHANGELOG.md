# CHANGELOG — judge-harness

Riwayat perubahan skill judge-harness. Entri terbaru di atas.

## 2026-11-29 — Distilasi ronde 7 Opus 5.5 (6,31 kredit)

- §16 (Q1–Q10) ditambahkan ke `references/rubrik-judge.md` + 10 berkas
  referensi baru (`drift-recalibration.md`, `canary-pool-construction.md`,
  `error-taxonomy-exit-codes.md`, `jlpt-preflight-plugins.md`,
  `breaker-execution-harness.md`, `holdout-steward-separation.md`,
  `kiro-cost-calibration.md`, `ci-smoke-subset.md`,
  `python-lib-proof-test.md`, `judge-templates-v3.md`).
- Hash `references/rubric_v1.2.yaml` TIDAK berubah
  (`4aecbbaf161db37fdc2e0ebb0b0d57278959d97ab805ff517f812d6f9d05db67`).
- Aturan arbitrase langkah 4 dicatat sebagai PERUBAHAN RUBRIK (bukan sekadar perubahan template): bila kedua penalaran sama-sama benar menurut rubrik, pilih yang severity-nya lebih tinggi dan tulis alasannya. Aturan ini hidup di `references/rubrik-judge.md` §16.10 dan di template ARBITRASE (`references/judge-templates-v3.md`); `references/rubric_v1.2.yaml` BELUM memuatnya (hash di atas TIDAK berubah) — aturan ini akan masuk rubric_v1.3.yaml (versi rubrik berikutnya). Sampai saat itu, run yang memakai rubric_hash v1.2 tidak bisa dibedakan dari run yang memakai aturan baru berdasarkan hash saja.
- Template turunan v3 (VERIFIKASI / PANGGILAN_2 / ARBITRASE) diadopsi sebagai teks kanonik di `references/judge-templates-v3.md` (berlabel [SEBAGIAN]: teks kanonik diadopsi; belum dipakai run_judge.py, yang memakai targeted-v3; PANGGILAN_2/ARBITRASE belum diimplementasikan; VERIFIKASI butuh VERIFICATION_ID sebelum diimplementasikan).
- Klarifikasi Q9 (keputusan validasi Opus 29 Nov 2026): 15 kasus N=3 = 12 pemblokir kritis + 2 injection + 1 kasus "batasan palsu" jenis 6 dari kelas Batasan sah; biaya 15 × 163 + 15 × 51 = 3.210 U (≈ 3.200 U); baris komposisi "Batasan sah" dipecah menjadi "Batasan sah 2" + "Batasan palsu (pemblokir jenis 6, N=3) 1" (total tetap 30); pool false-blocker smoke = 2 kasus batasan-sah asli.
- Versi rubrik TERPISAH dari versi harness: "rubrik mesin v1.3 (belum ada) ≠ judge-harness v1.3". Keduanya kebetulan sama-sama "v1.3".
- `rubric_v1.3.yaml` ditandai sebagai rencana [REKOMENDASI] (belum ada berkasnya). Saat berkas itu dibuat, hash rubrik berubah, sehingga kalibrasi, canary, dan baseline drift harus dijalankan ulang sesuai ronde 5 Q4.
- Kelayakan biaya Q8: satu panggilan 1 (51 U) berbiaya 3 kredit → satu run kalibrasi penuh N=3 (sekitar 300 panggilan) memakan sekitar 900 kredit; bila proyeksi melebihi anggaran, pengurangannya dicatat di entri ini secara eksplisit.
