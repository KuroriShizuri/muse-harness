# Drill kekacauan gerbang merge (chaos drills)

`scripts/chaos_drills.py` (stdlib Python 3.10+, tanpa jaringan):
suite drill lokal deterministik yang membuktikan gerbang merge
gagal dengan aman saat upstream, manifest, head, atau worker
rusak. Self-test: **57 pemeriksaan** termasuk 12 drill
(`python3 scripts/chaos_drills.py --self-test`), terdaftar di
`SCRIPTS_SELF_TEST` `scripts/ci_calibration.py`. Laporan drill
JSON: `python3 scripts/chaos_drills.py run [--out laporan.json]`.

## Drill dan jaminan

| Kekacauan | Perilaku yang dibuktikan |
|---|---|
| Upstream 503 terus | Maksimal 3 percobaan total, backoff deterministik 0,5/1,0 dtk, lalu manifest `DEGRADED_OUTAGE` bertanda tangan HMAC; gerbang tetap BLOCK (degraded bukan PASS) |
| Upstream 429 + `Retry-After` raksasa | Anggaran waktu total menang: backoff yang melampaui sisa anggaran tidak dijalani, tidak ada tidur 3600 dtk |
| Upstream pulih di percobaan ke-3 | PASS sah, gerbang PASS |
| Upstream 4xx non-retry (403) | Berhenti seketika: `BLOCKER`, 1 percobaan |
| Badai retry 50 pemanggil | Cap bersama membatasi total percobaan upstream (drill: 10); pemanggil sesudah cap habis tidak menyentuh upstream |
| Manifest rusak (12 varian: terpotong, kunci duplikat, `NaN`, field selundupan, tipe salah, kegedean) | Selalu BLOCK, tidak pernah PASS |
| Tamper 1 byte / status diganti PASS / kunci salah | BLOCK (HMAC + `manifest_id` terikat isi) |
| Balapan `head_sha` basi | Manifest PASS sah untuk head lama ditolak `head_sha_basi` |
| Replay manifest lama / `created_at` masa depan | BLOCK; tepi umur persis batas masih PASS (tidak ada mode tanpa batas umur) |
| Worker timeout (tidur 30 dtk, batas 0,3 dtk) | `REVIEW_RUNNER_ABORTED`, grup proses dibunuh + di-reap ber-deadline (wait + tutup pipe, bukan `communicate()` tanpa batas), selesai jauh di bawah 5 dtk — bukan hang |
| Cucu worker `setsid` lepas grup + memegang pipe (induk tidur / induk langsung keluar) | Reap tidak menunggu EOF cucu: `REVIEW_RUNNER_ABORTED` < 2,5 dtk walau cucu tidur 3 dtk |
| Worker PASS palsu (JSON polos `{"status":"PASS"}`, PASS telanjang, kunci JSON duplikat BLOCKER→PASS, field selundupan, tanpa kunci/head/now, head basi, kunci salah, manifest basi) | Semua `BLOCKER`; PASS hanya dari manifest bertanda tangan sah yang lolos `evaluate_gate` penuh (parse ketat field persis + HMAC + head + segar) |
| Argumen worker rusak (`None`/int/string/`[123]`/NUL) | `REVIEW_RUNNER_ABORTED` rapi, bukan `TypeError` |
| Worker terbunuh SIGKILL | `REVIEW_RUNNER_ABORTED` dengan returncode sinyal |
| Konfigurasi pemanggil di atas cap (`timeout_seconds` > 3600, `StormCap` > 10.000) / clock-sleeper suntikan rusak (bukan callable, meledak, NaN/inf/bool, clock mundur) | `DrillError` rapi kelas masukan; tepi cap persis (3600 / 10.000) sah |
| Worker keluaran sampah / crash | `BLOCKER`, bukan PASS tebakan; status non-PASS dari manifest bertanda tangan sah diteruskan apa adanya |

Tanda tangan memakai pola `review_gate` (HMAC-SHA256 atas JSON
kanonis tanpa `signature`) bila modul itu bisa diimpor, selain
itu implementasi mandiri identik. Status juga wajib konsisten
dengan bukti percobaan: PASS tanpa upstream 2xx ditolak walau
bertanda tangan sah.

## Caveat jujur

- Manifest drill **bukan** manifest review produksi dan kunci
  drill bawaan diketahui publik di kode; gerbang produksi tetap
  `review_gate.py verify` dengan kunci rahasia layanan reviewer.
  Drill membuktikan perilaku fail-closed, bukan independensi
  review.
- Anggaran waktu membatasi retry + backoff, bukan durasi satu
  panggilan upstream yang menggantung; gantungan ditangani batas
  worker (`run_worker`) atau timeout klien upstream pemanggil.
- Cap badai bersifat per-proses (thread-safe di dalam proses);
  cap lintas mesin butuh pembatas bersama di infrastruktur.
- Worker adalah subprocess lokal tepercaya; keluaran dibatasi
  cap ukuran sesudah proses selesai, jadi worker jahat yang
  membanjiri stdout tetap bisa memakai memori selama timeout-nya.
