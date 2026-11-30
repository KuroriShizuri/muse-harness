# Komposisi run_judge.py (ronde 6 Q5 — Opus 5.5, 29 Nov 2026) [REKOMENDASI]

Rancangan, belum diimplementasikan dan belum diuji. Menggantikan alur
run_judge v1.3 (preflight → paket → backend → parse → log) dengan pipeline
14 tahap + exit code 0–4 + event log per tahap.

Catatan sinkronisasi (v1.4 fix2, T-43): dokumen ini RANCANGAN — pipeline
14 tahap + exit 4 (ditunda karena anggaran) BELUM diimplementasikan.
Kode yang diimplementasikan (run_judge.py v1.4) hanya memakai exit 0–3:
0 VALID, 1 TIDAK VALID, 2 UNCLEAR (verdict ada, bukti tidak cukup),
3 TANPA VERDICT (dengan stage — lihat
references/error-taxonomy-exit-codes.md § Pemetaan v1.4). Penolakan tanpa
verdict (preflight wajib, paket berbeda, usage error, berkas hilang) =
exit 3, BUKAN exit 2. Baris "exit 4" di tabel bawah adalah desain.

## Exit code

| Kode | Arti |
|---|---|
| 0 | VALID |
| 1 | TIDAK VALID, termasuk karena preflight gagal |
| 2 | UNCLEAR, termasuk VALID yang tertahan karena freeze |
| 3 | TANPA VERDICT (dengan stage): menunggu-verdict / menunggu-verifikasi-tertarget, penolakan konfigurasi (preflight-wajib, paket-berbeda, usage, berkas hilang), atau kegagalan backend (backend-gagal). Setiap jalur exit 3 JUGA mencetak `stage=<stage>` ke stderr (T-54, v1.4 fix4) |
| 4 | Ditunda karena anggaran (Q10) — DESAIN, belum diimplementasikan |

## Format event runs.jsonl (satu baris per tahap)

```json
{"ts":"...","job_id":"...","tahap":"...","versi":{"template":"...","rubric":"...",
 "anchors":"...","model":"...","preflight":"..."},"input_hash":"...","output_hash":"...",
 "tokens_in":0,"tokens_out":0,"durasi_ms":0,"hasil":"...","detail":{}}
```

## Urutan operasi

| # | Tahap | Mekanisme | Kemungkinan keluar | Detail yang dicatat |
|---|---|---|---|---|
| 0 | mulai | Muat manifest versi, profil, status freeze, cek anggaran | 4 kalau anggaran tidak cukup | Jenis job, freeze_id, sisa anggaran |
| 1 | preflight | Preflight generik, lalu plugin (Q6) | 1 kalau ada observasi blokir. 2 kalau plugin kritis gagal. | Daftar observasi per plugin, plugin yang gagal |
| 2 | bangun_paket | Pembangun paket: menyuntikkan EV dari preflight, menyamarkan label severity pengirim | 3 kalau gagal | Jumlah CHG/EV, ukuran token, seed acak |
| 3 | putus_n | Aturan runtime Q1 (§12.2) | - | Aturan yang cocok, N |
| 4 | panggilan1[i] | Judge dengan urutan diacak (seed i), lalu cek mekanis. Kalau gagal, diulang sekali. | 3 kalau gagal dua kali | Seed, lolos skema, rujukan dibuang |
| 5 | eskalasi | Hanya kalau N=1: periksa pemicu aturan 5. Kalau terpicu, jalankan run 2 dan 3. | - | Pemicu yang terpenuhi |
| 6 | agregasi | Pencocokan kunci (kriteria_id, locus), hitung dukungan k/3 | - | Daftar temuan beserta k, perbedaan severity |
| 7 | verifikasi[obs] | Untuk temuan pemblokir 1/3 yang lolos cek rujukan: panggilan "buktikan atau tarik" | - | Hasil: konfirmasi, tarik, atau ambigu |
| 8 | konflik_balik | Konflik berstakes tinggi dijalankan ulang dengan urutan sumber dibalik | - | Stabil atau tidak stabil |
| 9 | panggilan2 | Hanya untuk rilis atau saat freeze aktif. Input buta sesuai Q3 ronde 4. | 3 kalau gagal dua kali | Observasi yang dikirim, S2 |
| 10 | gabung_s1s2 | Tabel penggabungan ronde 4 | - | Pasangan S1/S2, kasus yang masuk arbitrase |
| 11 | arbitrase[obs] | Penalaran X/Y diacak | - | Pilihan, atau TIDAK_DAPAT_DIPUTUSKAN |
| 12 | verdict | Penurunan verdict. Saat freeze aktif, VALID diubah menjadi UNCLEAR dengan alasan "butuh persetujuan manusia". | 0, 1, atau 2 | Verdict, pemblokir, alasan UNCLEAR |
| 13 | simpan | Tulis validations. Kalau job ada di canary_registry, tulis canary_runs lalu panggil detect. | - | verdict_path |

```python
def main(job):
    ctx = mulai(job)                          # exit 4 bila anggaran habis (DESAIN — belum diimplementasikan)
    pre = preflight(ctx)                      # generik -> plugin
    if pre.blokir:      return selesai(ctx, Verdict.TIDAK_VALID, 1, pre)
    if pre.plugin_kritis_gagal: return selesai(ctx, Verdict.UNCLEAR, 2, pre)
    paket = bangun_paket(ctx, pre)
    n, aturan = putus_n(ctx, paket)           # aturan Q1
    runs = [panggil1(paket, seed=s) for s in seeds(n)]
    if n == 1 and pemicu_eskalasi(runs[0]):
        runs += [panggil1(paket, seed=s) for s in seeds(2, offset=1)]
    temuan = agregasi(runs) if len(runs) == 3 else dari_satu_run(runs[0])
    temuan = [verifikasi_tertarget(t, paket) if t.dukungan == 1 and t.pemblokir else t
              for t in temuan]
    konflik = konflik_balik(paket, runs)
    if ctx.jenis == "rilis" or ctx.freeze_aktif:
        temuan = gabung_s1s2(temuan, panggilan2(temuan, paket), paket)  # + arbitrase
    v, kode = turunkan_verdict(temuan, konflik, pre, ctx.freeze_aktif)
    return selesai(ctx, v, kode, temuan)
```

Setiap panggilan LLM, termasuk verifikasi dan arbitrase, menulis tokens_in
dan tokens_out. Model biaya (Q10) dan monitor (Q2) membaca dari angka ini.
