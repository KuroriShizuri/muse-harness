# Taksonomi error dan kebijakan retry: exit 3 vs exit 2 (ronde 7 Q3 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diimplementasikan dan belum diuji — KECUALI pembedaan
exit 2 vs exit 3, yang diimplementasikan di `run_judge.py` v1.4 (T-20).
Aturan ini MEMPERHALUS penetapan exit 2 vs exit 3. Pembedaan ini menyelesaikan satu inkonsistensi dari ronde sebelumnya: di ronde 4 Q3, output panggilan 2 yang tidak valid dua kali menghasilkan UNCLEAR; di ronde 6 Q5, kondisi yang sama menghasilkan exit 3. Opus (ronde 7 Q3) merekomendasikan exit 3 untuk semua kasus output tidak valid, karena kegagalan itu tidak memberi informasi apa pun tentang paket — dan teks ronde 4 diperbaiki supaya konsisten (lihat §12.1 rubrik, pseudocode validasi rilis).

## Pembedaan dasar

- **Exit 2** berarti verdict dihasilkan, tetapi bukti tidak cukup untuk
  memutuskan, sehingga kasusnya diteruskan ke manusia sebagai pertanyaan
  tentang isi.
- **Exit 3** berarti tidak ada verdict yang dihasilkan, sehingga yang
  bermasalah adalah sistemnya.

### Pemetaan run_judge.py (v1.4, T-20 — diimplementasikan)

Exit 2 HANYA untuk verdict UNCLEAR (verdict ada, bukti tidak cukup).
Exit 3 untuk semua TANPA VERDICT — sub-artinya dibedakan lewat field
`stage` di ringkasan (bukan lewat exit code), dan setiap jalur exit 3
JUGA mencetak `stage=<stage>` ke stderr (T-54, v1.4 fix4) sehingga CI
cukup membaca stderr:
- `menunggu-verdict` / `menunggu-verifikasi-tertarget`: jeda yang bisa
  dilanjutkan (preflight lolos, paket dibangun, menunggu berkas judge).
- `preflight-wajib` / `paket-berbeda`: penolakan konfigurasi (C-KONFIG)
  — runner menolak berjalan: `--preflight` tidak diberikan di mode release
  (`stage=preflight-wajib`), atau paket di `--packet-out` berbeda tanpa
  `--reuse-packet` (`stage=paket-berbeda`). Exit 3 `stage=preflight-wajib` /
  `stage=paket-berbeda`; runner berhenti sebelum run apa pun dicatat,
  sehingga pemanggilan ini tidak menulis baris log.
- `paket-terlalu-besar` (desain, T-53, v1.4 fix4): paket melebihi batas
  token dan tidak bisa dipecah — exit 3, tanpa verdict; pengemasan
  ulang oleh manusia (lihat tabel kelas error). Belum ada jalur kode
  yang menghasilkannya; bila pemeriksaan ukuran paket ditambahkan,
  WAJIB memakai stage ini (bukan `paket-berbeda`, yang artinya isi
  --packet-out berbeda).
- Usage error argparse (F-V14-3, v1.4 fix1; T-43, v1.4 fix2): flag tak
  dikenal, argumen hilang/bertentangan, pilihan tidak valid — exit 3,
  tanpa verdict, DAN mencetak `stage=usage` ke
  stderr (penanda mesin — argparse bawaan exit 2 akan salah dibaca CI
  sebagai verdict UNCLEAR). Handler tidak menulis baris log; baris run yang sudah tercatat sebelum error TIDAK di-rollback — exit 3 stage=usage berarti seluruh pemanggilan tidak sah, termasuk baris yang sudah ada.
- Kegagalan backend (timeout perintah eksternal): exit 3 + baris log
  kind `backend-gagal` (verdict None) — bukan run judge, monitor
  mengecualikannya dari laju (T-13). Berkas masukan yang hilang BUKAN
  backend-gagal — itu C-KONFIG: exit 3 + `stage=konfig`
  ke stderr (T-50, v1.4 fix2). Handler tidak menulis baris log; baris run yang sudah tercatat sebelum error TIDAK di-rollback — exit 3 stage=konfig berarti seluruh pemanggilan tidak sah, termasuk baris yang sudah ada.
  ValueError/RuntimeError (konfigurasi/pemakaian): exit 3 + `stage=konfig` ke stderr. Handler tidak menulis baris log; baris run yang sudah tercatat sebelum error TIDAK di-rollback — exit 3 stage=konfig berarti seluruh pemanggilan tidak sah, termasuk baris yang sudah ada.
- Bug harness (B-HARNESS, T-83, v1.4 fix19): exception tak terduga di
  kode harness (mis. KeyError) — exit 3, tanpa verdict, traceback lengkap ke stderr + `stage=harness-bug`. Handler tidak menulis baris log; baris run yang sudah tercatat sebelum exception TIDAK di-rollback — exit 3 stage=harness-bug berarti seluruh pemanggilan tidak sah, termasuk baris yang sudah ada. Bukan
  C-KONFIG (bukan kesalahan pemakaian) dan bukan verdict TIDAK VALID
  (exit 1 sudah berarti verdict) — stage tersendiri supaya CI
  membedakannya tanpa membaca log.

**Aturan retry untuk exit 3 (T-43, v1.4 fix2): CI TIDAK BOLEH mengulang
exit 3 tanpa membaca stage.** Stage `menunggu-*` (jeda yang bisa
dilanjutkan) boleh diulang setelah berkas judge tersedia; stage
`usage` / `konfig` / `preflight-wajib` / `paket-berbeda` /
`paket-terlalu-besar` / `backend-gagal` / `harness-bug` TIDAK BOLEH diulang otomatis — perbaiki dulu penyebabnya
(typo flag, berkas hilang, konfigurasi, paket, bug harness), lalu jalankan ulang
sekali secara manual. Mengulang exit 3 tanpa membaca stage berisiko
loop selamanya pada typo flag: usage error selalu exit 3, selalu tanpa
verdict — Handler tidak menulis baris log; baris run yang sudah tercatat sebelum error TIDAK di-rollback — exit 3 stage=usage berarti seluruh pemanggilan tidak sah, termasuk baris yang sudah ada. Tidak ada yang berubah di ulangan berikutnya.

## Tabel kelas error

| Kelas | Contoh | Retry dalam panggilan | Retry tingkat job | Page manusia |
|---|---|---|---|---|
| T-TRANSIEN | HTTP 429, 5xx, koneksi putus, timeout jaringan, SQLite database is locked | Backoff eksponensial dengan jitter ±20%: 2 detik, 8 detik, 30 detik, 2 menit, 10 menit (5 percobaan). Hormati header Retry-After kalau ada. | Job dikembalikan ke antrean dengan jeda 30 menit, maksimal 3 kali | Setelah retry job habis, atau circuit terbuka lebih dari 30 menit |
| T-TIMEOUT-GEN | Generasi model melewati batas waktu | 1 ulangan. Kalau gagal lagi, perlakukan sebagai T-TRANSIEN | Sama dengan di atas | Sama dengan di atas |
| M-OUTPUT | JSON rusak, skema tidak valid, mayoritas rujukan fiktif | 1 ulangan dengan seed berbeda, sesuai desain | 1 kali, setelah 15 menit | Kalau fingerprint yang sama muncul di 3 job berbeda dalam 1 jam, karena itu tanda prompt atau model bermasalah, bukan isi paket |
| C-KONFIG | 401 atau 403, model tidak ditemukan (404), hash manifest tidak cocok, rubrik atau template hilang, plugin gagal diimpor, versi skema DB tidak cocok | Tidak diulang | Tidak diulang. Circuit langsung terbuka | Langsung |
| B-HARNESS | Exception di kode harness | Tidak diulang | 1 kali | Kalau fingerprint yang sama muncul di 2 paket berbeda, atau 1 kali di validasi rilis |
| P-PAKET | Paket melebihi batas token dan tidak bisa dipecah | Tidak berlaku | Tidak berlaku | Ya (langsung — paket harus dikemas ulang oleh manusia). Ini exit 3, stage `paket-terlalu-besar` (T-53, v1.4 fix4) — stage desain tersendiri, BUKAN `paket-berbeda` (stage itu artinya isi --packet-out berbeda, T-02); BUKAN exit 2; exit 2 hanya untuk verdict UNCLEAR (verdict ada, bukti tidak cukup). Alasan page Ya (bukan Tidak seperti ronde 6): di ronde 6 paket ini exit 2 (UNCLEAR) sehingga sampai ke manusia lewat jalur eskalasi verdict tanpa page; di v1.4 (T-20) paket terlalu besar TIDAK menghasilkan verdict (exit 3) sehingga tidak ada yang sampai ke manusia kecuali di-page — dan pengemasan ulang memang butuh manusia. |
| A-ANGGARAN | Kuota anggaran habis | Tidak berlaku | Ditunda ke periode berikutnya | Hanya kalau cadangan kritis habis. Exit 4 (desain — kode saat ini hanya memakai 0–3; lihat run-judge-composition.md) |

Kegagalan plugin preflight tetap mengikuti aturan ronde 6 (plugin kritis
menghasilkan exit 2), kecuali plugin gagal diimpor, yang masuk C-KONFIG.

## Membedakan sementara dari persisten

1. Berdasarkan kelas. C-KONFIG selalu persisten.
2. Fingerprint. fingerprint = sha1(kelas + tipe exception + frame teratas
   + kode HTTP). Kegagalan sementara berkorelasi dengan waktu, dan muncul
   di banyak job berbeda pada saat yang sama lalu hilang. Kegagalan
   persisten berkorelasi dengan isi atau konfigurasi: fingerprint yang
   sama muncul lagi setiap kali job atau konfigurasi tertentu dijalankan,
   termasuk setelah jeda.
3. Health probe. Setelah 3 kegagalan berturut-turut, kirim panggilan
   minimal dengan prompt kecil yang sudah diketahui jawabannya.
   - Probe gagal: masalahnya di penyedia (sementara).
   - Probe berhasil tetapi job tetap gagal: masalahnya di isi job atau
     konfigurasi (persisten).

## Circuit breaker

- Terbuka kalau ada 5 kegagalan T-* dalam 10 menit, 3 probe gagal, atau
  1 kejadian C-KONFIG.
- Selama terbuka, job menunggu di ANTRE dengan next_attempt_ts dan tidak
  dijalankan.
- Probe dikirim setiap 5 menit. Kalau satu probe berhasil, circuit masuk
  keadaan half-open dan satu job dijalankan. Kalau job itu berhasil,
  circuit tertutup.

## Kolom dan idempotensi

Kolom tambahan di validations: attempt, next_attempt_ts, error_class,
error_fingerprint. Setiap percobaan menulis event di runs.jsonl dengan
attempt yang bertambah. job_id tetap sama, sehingga retry bersifat
idempoten.

## Page langsung tanpa menunggu

Exit 3 pada validasi rilis, pada run ulang N=3 untuk konfirmasi escape
canary, atau pada validasi ulang akibat freeze/rollback.
