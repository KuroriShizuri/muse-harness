# Harness eksekusi breaker EGM (ronde 7 Q5 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diimplementasikan dan belum diuji. Harness ini
mengeksekusi input pemecah dari temuan EGM (protokol blind di
`references/egm-blind-brief.md`) dan mengubah temuan yang TERBUKTI
menjadi tes permanen. Syarat format: hasil_diharapkan dan hasil_diduga
temuan EGM WAJIB terstruktur seperti di bawah — format ini mengubah
format temuan ronde 6 Q7; oracle bebas membuat temuan berstatus
TIDAK_DAPAT_DIEKSEKUSI dengan alasan oracle_bebas.

## Isolasi

- Setiap breaker dijalankan di container sekali-pakai. Repo dipasang
  read-only pada commit yang diuji, dengan direktori kerja di tmpfs yang
  bisa ditulis.
- Batasan container: --network none, user non-root, 1 CPU, 1 GB RAM,
  pids-limit 128, tanpa variabel lingkungan berisi secret, dan output
  dibatasi 64 KB.
- Kalau container tidak tersedia, pakai bubblewrap atau nsjail dengan
  batasan yang setara.
- Breaker tidak pernah dijalankan di workspace parent.

## Runner per jenis input

Tidak ada eval atas teks bebas.

| Jenis | Cara eksekusi | Timeout |
|---|---|---|
| panggilan | breaker_runner mengimpor modul:fungsi dan memanggilnya dengan argumen dari JSON. Hanya JSON yang boleh, bukan ekspresi kode | 10 detik |
| baris_data | Salin berkas data ke tmp, sisipkan atau ganti baris, lalu jalankan entrypoint data yang terdaftar di profil | 60 detik |
| berkas | Tulis berkas ke path tmp, lalu jalankan entrypoint dari allowlist profil dengan path itu | 60 detik |
| perintah | Hanya dijalankan kalau cocok dengan templat di breaker_allowlist profil, misalnya cli check {path}. Shell bebas tidak dieksekusi | 120 detik |

Selain timeout per input, ada batas total 5 menit per temuan.

## Oracle terstruktur

Supaya hasil bisa dibandingkan secara mekanis, format temuan EGM dari
ronde 6 Q7 perlu diubah: hasil_diharapkan dan hasil_diduga masing-masing
berbentuk {jenis: sama_dengan|mengandung|exit_code|error_tipe|tidak_error,
nilai}. Oracle yang tidak terstruktur membuat temuan berstatus
TIDAK_DAPAT_DIEKSEKUSI dengan alasan oracle_bebas.

## Status hasil

| Status | Syarat | Akibat |
|---|---|---|
| TERBUKTI | Hasil cocok dengan hasil_diduga dan tidak cocok dengan hasil_diharapkan pada 2 dari 2 run, dan tidak terjadi di commit dasar | Masuk ke paket sebagai EV, dan dijadikan tes permanen |
| TERBUKTI_PRAADA | Sama seperti di atas, tetapi juga gagal di commit dasar | Dikirim ke judge sebagai observasi "bug praada". Ini bukan regresi dari paket ini. Buat issue terpisah. |
| TERBANTAH | Hasil cocok dengan hasil_diharapkan | Tidak dikirim ke judge |
| TIDAK_KONKLUSIF | Hasil tidak cocok dengan keduanya, atau berbeda antar-run (flaky) | Dikirim sebagai HIPOTESIS_REVIEWER, disertai output aktual sebagai EV. Output itu sendiri adalah bukti adanya perilaku yang tidak terduga. |
| TIDAK_DAPAT_DIEKSEKUSI | Alasan dari daftar tertutup: naturalness, di_luar_allowlist, simbol_tidak_ada, oracle_bebas, butuh_jaringan | Dikirim sebagai HIPOTESIS_REVIEWER |
| GAGAL_INFRA | Sandbox gagal | Diulang sesuai kebijakan Q3 |

## Tes permanen

- ID breaker = sha256(kanonik(jenis, target, input yang dinormalisasi,
  oracle hasil_diharapkan))[:8]. Normalisasinya: kunci JSON diurutkan,
  whitespace dipangkas, dan teks dinormalisasi NFC.
- Lokasi.
  - Breaker kode: tests/breakers/<area>/test_brk_<id>.py.
  - Breaker data: tests/breakers/data/brk_<id>.yaml, yang dibaca oleh satu
    tes terparametrisasi.
- Semua breaker didaftarkan sebagai suite breakers di profil, dan otomatis
  masuk PETA.
- Header berkas berisi asal_temuan: [..], egm_run, commit, tanggal, dan
  kriteria.
- Asersi tes menyatakan perilaku yang benar (hasil_diharapkan). Jadi tes
  itu gagal sampai bug diperbaiki, dan kegagalan itu yang menjadi bukti
  pemblokir di paket berikutnya. Tes breaker tidak boleh di-xfail.
- Deduplikasi.
  - ID sama berarti tes yang sama. Tes baru tidak dibuat, dan
    asal_temuan diperbarui.
  - ID berbeda tetapi target fungsi, jenis oracle, dan fingerprint
    kegagalan (tipe exception plus frame teratas) sama: keduanya masuk
    kelompok_akar yang sama. Kedua tes tetap disimpan dan tidak dihapus
    otomatis.

## Satu breaker membuktikan dua temuan berbeda

- Tes yang dibuat hanya satu, dengan asal_temuan berisi kedua temuan.
- Locus sama dan fingerprint kegagalan sama: harness mengusulkan
  penggabungan menjadi satu temuan dengan dua kriteria_id. Keputusan
  penggabungan ada di judge, lewat EV yang menyebut keterkaitan itu.
- Locus berbeda: kedua temuan tetap terpisah, dan masing-masing merujuk
  EV hasil eksekusi yang sama.
- Penutupan temuan dinilai sendiri-sendiri. Tes yang lolos tidak otomatis
  menutup temuan kedua kalau kriteria temuan itu punya aspek lain,
  misalnya dokumen yang juga harus diperbaiki.
- Metrik (escape, minority capture) dihitung per kelompok_akar, supaya
  satu akar masalah tidak dihitung dua kali. Verdict tidak terpengaruh,
  karena satu pemblokir tetap satu pemblokir.
