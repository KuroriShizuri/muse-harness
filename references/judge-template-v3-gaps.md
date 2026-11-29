# Template prompt judge v3 — celah dari template 10 bagian (ronde 6 Q9 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diterapkan. Perubahan ini masuk kategori **MAJOR** menurut
aturan versioning (Q4 ronde 5) karena skema output berubah — versi naik
menjadi v2.0.0 atau v3.0.0 (tergantung penomoran sekarang), dan wajib melewati
kalibrasi penuh serta holdout.

## Yang masih kurang dari template 10 bagian

| Kekurangan | Perubahan |
|---|---|
| Observasi dan temuan tidak punya field locus, padahal pencocokan N=3 memakai kunci (kriteria_id, locus) | Tambahkan locus wajib di [5], [6], dan [10] |
| Judge tidak tahu versi template dan mode panggilannya | Tambahkan bagian [0] header; judge menyalin versi ke output |
| Hasil preflight dan hipotesis EGM belum punya tempat atau aturan | Tambahkan bagian [4b] dan butir baru di [2] |
| Verifikasi tertarget, panggilan 2, dan arbitrase belum punya template formal | Buat tiga template turunan yang memakai ulang [2] dan [3] |
| Canary | Sengaja tidak ditambah apa pun. Prompt dan paket tidak boleh memuat jejak canary. CI menambahkan lint yang menolak kata canary di template dan paket. |

## [0] Header (baru)

```
=== [0] HEADER ===
template: {{template_version}} (sha256: {{template_hash}})
mode: PANGGILAN_1
profil: {{profil}}
Salin nilai template dan mode ke field "template_version" dan "mode" di output.
```

## [2] Tambahan butir 8 dan 9

8. Bagian HASIL_PREFLIGHT berisi observasi dari pemeriksaan mekanis
   deterministik. Observasi berstatus "menyimpang" di sana sudah terverifikasi
   secara mekanis; jangan menyatakannya "sesuai" kecuali ada EV yang
   menunjukkan pemeriksaan itu keliru — bila begitu, laporkan sebagai
   observasi tersendiri. Observasi berstatus "tidak_terbukti" berarti
   pemeriksaan mekanis tidak bisa memutuskan; Anda yang menilainya.
9. Bagian HIPOTESIS_REVIEWER berisi dugaan reviewer lain yang belum terbukti
   lewat eksekusi. Hipotesis bukan bukti dan bukan klaim pengirim. Gunakan
   sebagai petunjuk tempat memeriksa. Sebuah hipotesis hanya menjadi temuan
   jika EV di paket mendukungnya. Jumlah reviewer yang mengajukan hipotesis
   tidak menambah bobot bukti.

## [4b] Hasil preflight dan hipotesis (baru, di dalam paket)

```
<paket ...>
  ...
  <HASIL_PREFLIGHT>
  {{daftar: plugin, kriteria_id, status, locus, EV-PRE-xx, deskripsi}}
  </HASIL_PREFLIGHT>
  <HIPOTESIS_REVIEWER>
  {{daftar: HIP-xx, kriteria_id, locus, skenario, status_eksekusi, dukungan}}
  </HIPOTESIS_REVIEWER>
</paket>
```

## [5] dan [10] — perubahan

- [5] 3a: setiap observasi WAJIB punya "locus": path berkas + baris (mis.
  "src/core.py:L40-52"), atau ID entri data, atau ID EV bila tidak ada lokasi
  berkas. Satu observasi, satu locus utama.
- [5] 6: untuk setiap HIP-xx, tulis satu observasi yang merujuknya di
  "hipotesis_ids", dengan status sesuai bukti yang ditemukan.
- [10] skema: tambah di akar `"template_version": "string", "mode":
  "PANGGILAN_1"`; tambah di observasi dan temuan `"locus": "string",
  "hipotesis_ids": ["HIP-01"]`.

## Template verifikasi tertarget (baru)

- [0] template: {{v}} | mode: VERIFIKASI
- [1] Anda memeriksa SATU temuan yang hanya diajukan oleh sebagian penilai.
  Tugas Anda: buktikan temuan ini dengan bukti di bawah, atau tarik.
- [2] {{aturan data, butir 1-7}} — [3] {{rubrik, definisi severity,
  kriteria terkait, jangkar}}
- [4] Temuan: kriteria {{kriteria_id}}, locus {{locus}}. Skenario yang
  diajukan: {{skenario}}. Bukti: {{isi EV asli}}. Batasan terkait: {{EV
  dokumentasi di locus}}.
- [5] Jawab: "kokoh" (skenario bisa ditelusuri dari bukti ke kegagalan
  tanpa asumsi yang tidak ada di bukti — tulis rantai buktinya); "tarik"
  (bukti menunjukkan skenario tidak terjadi — kutip bukti tandingannya);
  "ambigu" (bukti tidak cukup untuk keduanya — sebut informasi yang
  kurang). Jangan menilai severity jika jawabannya "tarik".
- [10] {"template_version","mode","hasil":"kokoh|tarik|ambigu",
  "rantai_bukti","bukti_tandingan_ids","info_kurang","severity"}

## Template panggilan 2 (formalisasi Q3 ronde 4)

- [0] template: {{v}} | mode: PANGGILAN_2
- [1] Anda menilai severity untuk daftar observasi. Anda tidak melihat paket
  lengkap dan tidak menulis verdict.
- [2] {{aturan data, butir 1, 2, 7}} — [3] {{rubrik utuh, hash sama dengan
  panggilan 1}}
- [4] <observasi>{{obs_id, kriteria, locus, EV asli, batasan terkait}}</observasi>
- [5] Untuk setiap observasi: kriteria_dilanggar, skenario, siapa_dirugikan,
  pemeriksaan keterbatasan a-e, severity, alasan_bukan_lebih_tinggi,
  butuh_konteks.
- [8] Menjawab "tidak" untuk kriteria_dilanggar adalah hasil yang sah.
- [10] {"template_version","mode","penilaian":[...]}

## Template arbitrase

- [0] template: {{v}} | mode: ARBITRASE
- [1] Dua penalaran berbeda tentang satu observasi. Anda tidak tahu asalnya.
  Pilih yang sesuai rubrik dan bukti.
- [2] {{aturan data, butir 1, 2, 7}} — [3] {{rubrik, kriteria terkait,
  jangkar}}
- [4] Bukti: {{EV}} — Penalaran X: {{...}} — Penalaran Y: {{...}}
- [5] Periksa setiap langkah kedua penalaran terhadap bukti. Penalaran yang
  memakai asumsi tanpa bukti kalah. Bila keduanya bertumpu pada asumsi yang
  tidak bisa diperiksa, jawab TIDAK_DAPAT_DIPUTUSKAN.
- [10] {"template_version","mode","pilihan":"X|Y|TIDAK_DAPAT_DIPUTUSKAN",
  "langkah_gagal":"...","severity_terpilih":"..."}
