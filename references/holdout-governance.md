# Tata kelola holdout (ronde 6 Q8 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diterapkan. Tujuannya: pemisahan peran ditegakkan secara
teknis, karena dalam sistem pribadi pengembang judge dan penulis kasus
holdout kemungkinan besar orang yang sama.

## Pemegang label

- Label holdout dienkripsi (mis. age atau sops — pilih sesuai alat yang
  dipakai).
- Kunci dekripsi HANYA tersedia di environment CI terproteksi (mis.
  holdout-steward). Kunci itu tidak ada di mesin kerja dan tidak pernah
  tersedia bagi sesi agen yang menyetel prompt.
- Kasus holdout baru ditulis oleh sesi terpisah (sesi steward) yang tidak
  menyentuh judge/. Isinya dienkripsi sebelum di-commit.
- Manusia hanya membuka kunci untuk prosedur kebocoran atau rotasi, dan
  setiap pembukaan dicatat.

## Format holdout_runs.log

JSONL append-only dan berantai hash. `entry_hash = sha256(prev_hash + isi
entri tanpa entry_hash)`. CI memverifikasi rantai ini di setiap run; build
gagal bila rantainya putus.

```json
{"seq":14,"ts":"2026-11-28T09:12:00Z","prev_hash":"9f…","entry_hash":"c3…",
 "jenis":"run_rc","tag":"judge-v1.4.0-rc1","holdout_set":"H-2026Q4",
 "judge_bundle_hash":"a1…","template_hash":"…","rubric_hash":"…","anchors_hash":"…",
 "model_id":"…","pemakaian_ke":2,"batas_pemakaian":3,
 "gerbang":{"escape_kritis":"lulus","escape_total":"lulus","false_blocker":"gagal",
            "rujukan_fiktif":"lulus","injection":"lulus","konflik":"lulus",
            "kesepakatan":"lulus"},
 "keputusan":"tolak_rc","peminta":"ci:tag-push"}
```

Jenis entri: run_rc, rotasi, kebocoran, buka_kunci.

## Penggunaan untuk tag judge-v*-rc

- Push tag judge-v1.4.0-rc1 memicu job holdout-steward di CI.
- Job mendekripsi label di dalam runner, menjalankan holdout dengan N=3,
  lalu menghapus label dan output per kasus sebelum job selesai.
- Output yang keluar dari job HANYA status lulus/gagal per gerbang. Tidak ada
  ID kasus, tidak ada jumlah per kasus, tidak ada output judge per kasus.

**Jatah pemakaian:**

- Maksimal satu run holdout per tag rc.
- Maksimal dua rc per versi MINOR. Bila rc kedua gagal, perbaikan berikutnya
  wajib menunggu rotasi atau memakai versi MINOR baru.
- Setiap run dihitung sebagai satu pemakaian.
- Bila gagal, debugging hanya dilakukan dengan set tuning. Pengembang tahu
  gerbang mana yang gagal, tetapi tidak tahu kasus mana.

## Jadwal rotasi

Set holdout dirotasi saat salah satu kondisi berikut tercapai lebih dulu:
tiga pemakaian untuk keputusan rilis, enam bulan sejak dibuat, atau ada
kebocoran. Saat rotasi, set lama (mis. H-2026Q4) didekripsi dan dipindahkan
ke tuning. Sesi steward lalu membuat set baru (mis. H-2027Q2) dengan
komposisi yang sama, dan rotasi dicatat di log.

## Prosedur bila label bocor

Yang dihitung bocor: pengembang melihat isi/label sebuah kasus, isi kasus
muncul di prompt, jangkar, PR, atau log, atau berkas label terbaca tanpa
enkripsi.

- Catat entri kebocoran di log (waktu perkiraan, kasus terdampak, penyebab).
- Tentukan cakupan: bila ≤20% kasus DAN kebocoran berasal dari isi kasus
  (bukan dari berkas label) → pindahkan kasus yang bocor ke tuning dan ganti
  dengan kasus baru. Bila lebih dari itu, atau berkas label bocor → bakar
  seluruh set dan lakukan rotasi.
- Keputusan rc yang diambil sejak waktu kebocoran dianggap tidak sah. Versi
  yang dirilis berdasarkan keputusan itu tetap aktif, tetapi wajib lulus
  holdout baru sebelum rilis berikutnya.
- Perbaiki penyebabnya (mis. kunci di tempat yang salah, log terlalu rinci)
  dan catat perbaikannya di log.
