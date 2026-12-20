# Runbook transisi epoch + kalibrasi ulang (recalibration epoch)

`scripts/recalibration_epoch.py` (stdlib Python 3.10+): runbook
terprogram saat model/rubrik berganti epoch, atas bank jangkar
berpasangan lama-vs-baru. Self-test: **71 pemeriksaan**
(`python3 scripts/recalibration_epoch.py --self-test`),
terdaftar di `SCRIPTS_SELF_TEST` `scripts/ci_calibration.py`.
Melengkapi `references/drift-recalibration.md` (ambang statistik
berkala) dan parameter CUSUM `scripts/monitor.py`.

## Gerbang transisi (semua wajib lolos)

1. **Bank jangkar** n >= 30, `anchor_id_hash` unik, slice wajib
   `kode/tes/data/dokumen/keamanan` semuanya hadir (`lain`
   opsional); slice n < 10 berverdict `TIDAK_CUKUP_DATA` dan
   memblokir.
2. **Kuantil conformal baru** q = skor nonconformity ke-
   `ceil((n+1)(1-alpha))` terkecil (alpha di (0, 0,5], bawaan
   0,10). Peringkat > n berarti q tak hingga: transisi diblokir,
   bukan memakai skor maksimum diam-diam.
3. **Abstain vs SLA**: laju abstain model baru dalam +-3 poin
   persen dari target SLA (tepi tepat 3 pp lolos).
4. **Jembatan Pareto per slice**: bootstrap berpasangan
   deterministik ber-seed (B=2000, CI persentil 95%) atas selisih
   kualitas baru-lama; tiap slice wajib batas bawah CI >=
   -margin (bawaan 0,02, cap keras margin <= 0,05 — margin
   payload 0,5 ditolak kelas masukan, tidak meloloskan slice
   yang mundur -0,15). Kenaikan agregat tidak membeli
   kemunduran satu slice.
5. **Reset CUSUM**: baseline p0 / p1 baru, slack LLR cermin
   monitor (h=4), state S=0, latch lepas — hanya sah dengan
   `oleh` + `alasan` tak-kosong; reset telanjang ditolak.
6. **Event + ramp**: laporan `MODEL_EPOCH_TRANSITION`, lalu ramp
   cutover 10/50/100; tiap tahap digerbang escape rate, abstain
   SLA, dan alarm CUSUM. Tahap gagal = rollback ke persen
   sebelumnya (10 -> 0) dan ramp berhenti. Bucket ramp dari hash
   id bersifat monoton (10% subset 50% subset 100%).

Keputusan hanya `TRANSISI_DIIZINKAN` bila semua gerbang lolos;
selain itu `TRANSISI_DIBLOKIR` dengan daftar `blockers`.

## Simulasi sintetis

`simulate --seed N` membangkitkan bank jangkar sintetis
deterministik dan menjalankan runbook yang sama. Setiap keluaran
berlabel `data_kind: synthetic_simulation` + label
"SIMULASI SINTETIS" — bukan data produksi dan bukan bukti
kualitas model mana pun. Target SLA simulasi tetap 0,10, tidak
diturunkan dari data simulasi sendiri. Anchor sintetis
berpenanda prefiks khusus; payload sintetis yang dicuci lewat
jalur `provided_records`/`run` ditolak (penanda anchor, label
epoch sintetis/simulasi, atau oleh/alasan reset simulasi),
termasuk sesudah label epoch/cusum diganti. `degrade_slice`
wajib enum slice wajib — typo ditolak, bukan simulasi sehat
diam-diam.

## Caveat jujur

- Jaminan conformal mensyaratkan exchangeability bank jangkar
  dengan kasus produksi; bank yang basi/terpilih melanggar itu
  diam-diam. q adalah ambang nonconformity, bukan jaminan laju
  escape.
- Target SLA, margin, dan metrik tahap ramp adalah masukan
  pemanggil: runbook menggerbang angka yang diberikan, tidak
  membuktikan angka itu diukur jujur. Target/margin wajib
  terdaftar sebelum melihat hasil (pre-registered), metrik tahap
  wajib datang dari monitor, bukan ketikan tangan.
- Bootstrap persentil pada n slice kecil kasar; `TIDAK_CUKUP_DATA`
  dan margin adalah pagar, bukan pengganti bank yang lebih besar.
- Reset CUSUM menghapus latch alarm lama secara sah hanya
  bersama adjudikasi epoch lama; runbook mencatat oleh/alasan,
  tidak menilai kecukupannya.

- Anti-cuci sintetis menangkap penanda anchor + label; penyerang
  yang meng-hash ulang semua `anchor_id_hash` dan mengganti
  semua label membuat data tak terbedakan dari data nyata —
  runbook tidak bisa membuktikan asal-usul rekaman, hanya
  menolak label/penanda sintetis yang masih melekat. Payload
  nyata yang oleh/alasannya menyebut "simulasi" ikut ditolak
  (fail-closed; ganti redaksi alasan).
- Integer raksasa di field angka mana pun (margin/alpha/
  kualitas/seed/bootstrap) adalah galat masukan rapi exit 2,
  bukan `OverflowError`/traceback. Seed tepat di tepi
  `MAX_SEED_ABS` sah di semua pintu (turunan per-slice
  di-wrap deterministik, tidak melewati cap); `pct` ramp
  wajib int persis (`10.0`/`"10"` ditolak).
