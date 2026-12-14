---
name: judge-harness
description: "Harness penilai akhir (T5) untuk sistem penilaian Orsted: bangun paket validasi secara mekanis dari berkas (tidak pernah diketik ulang), nilai dengan subagent Muse mandiri (kepala muse-hemat, 1944 karakter), uraikan verdict jadi struktur (VALID/TIDAK VALID + temuan bernomor + putusan konflik + biaya), dan catat setiap run ke log. Trigger: validasi akhir, validasi ulang, penilai akhir, judge, re-validasi. Tanpa AI eksternal."
---

# Judge Harness (penilai akhir)

> Ini edisi bahasa Indonesia dari manual operasi. `SKILL.md` adalah
> edisi bahasa Inggrisnya; keduanya dirawat berdampingan sebagai
> cermin struktural (struktur heading sama), bukan salinan verbatim
> satu sama lain. Token verdict dan severity, nama field, dan literal
> lain yang di-parse atau dicetak skrip tetap bahasa Indonesia di
> kedua edisi, karena mengubahnya berarti mengubah antarmuka, bukan
> hanya prosa.

**Versi 1.3, 29 November 2026.** Harness untuk gerbang T5 di random forest
workflow utama: penilai akhir. Dibangun karena rute penilai historis (lewat
Kiro web) akan mati saat kredit Kiro habis — harness ini memisahkan
*mekanisme penilaian* (paket, rubrik, verdict, log) dari *backend penilai*
(siapa yang menilai), supaya backend bisa diganti tanpa merombak sistem.
v1.3 menambahkan lapisan otomasi di atas v1.2 (satu titik masuk
`run_judge.py`, N=3, pemantauan laju + skor tren, log override, CI
kalibrasi) — rubrik mesin tetap `rubric_v1.2.yaml` (hash tidak berubah).
Perilaku skrip v1.2 BERUBAH di v1.3 (bukan "tidak diubah" seperti tertulis
sebelumnya): `run_calibration.py` mengubah isi semua paket termasuk 17
kasus batch-1 (label `class:` dibuang dari paket, pertanyaan (2) menjadi
tiga pilihan), `parse_verdict.py` menambah field `conflict_decision` di
output JSON, dan skema kasus berubah (verdict konflik menjadi TIDAK DAPAT
DIPUTUSKAN, field baru `holdout` dan `jenis`). Akibat perbaikan kebocoran
`class:` (F-J13B-1): hasil kalibrasi judge sungguhan yang diukur dengan
paket v1.2 BATAL — paket v1.2 membocorkan class kasus ke judge — dan
harus diulang dengan paket v1.3.

**Rubrik lengkap (didistil dari tanya jawab Opus 5.5 ronde 1, 1,43 kredit,
dan Sonnet 5.5 ronde 2, 0,77 kredit): `references/rubrik-judge.md`** —
mode kegagalan judge + penjagaan, rubrik keparahan 7 dimensi, standar angka
tes, pohon keputusan kesalahan-vs-keterbatasan, hierarki bukti konflik,
diff-only vs penuh, kalibrasi (§7, §10), adopsi referensi harness (§9),
titik leverage (§11). §16 mendistil ronde 7 Opus 5.5 (6,31 kredit):
kalibrasi ulang ambang drift, konstruksi pool canary, taksonomi error
exit 2/3, plugin preflight JLPT, harness eksekusi breaker, separasi
steward holdout, kalibrasi biaya Kiro, smoke CI, dan proof test
python-lib, serta template turunan v3 (Q7). §17 mendistil ronde 8 Opus 5.5 (4,75 kredit):
integritas tempelan (sentinel + manifest + sanggah mekanis),
hijau palsu (kontrak log baterai), gerbang merge, pembuktian klaim,
alarm disiplin, skor kepercayaan agen (kerangka — ambang ditunda),
kompaksi, blind self-review T4b, dan dimensi tak terukur. Tiap butir
berlabel `[ADA]` (sudah diterapkan) / `[REKOMENDASI]` (saran model,
belum diterapkan) / `[SEBAGIAN]` — jangan pernah mengklaim rekomendasi
sebagai fitur yang sudah ada.

## Prasyarat lingkungan self-test

- `git` tersedia di PATH (vektor claim/preflight membuat repo
  sementara dan commit sungguhan).
- tzdata + `time.tzset` Unix: vektor zona waktu
  `preflight_agent.py` memakai `os.environ["TZ"]` + `tzset()`,
  yang tidak ada di Windows; di luar Unix vektor itu tidak
  berlaku.
- Root/non-root: vektor D-IDEM uid-agnostik sejak fix5
  (chmod 777↔600, placeholder tak-terbaca); self-test
  preflight_agent hijau sama sebagai root dan non-root.
- `commit.gpgsign`: prasyarat umum SEMUA self-test yang commit
  ke repo sementara (claim, preflight, dan skrip lain yang
  vektornya commit), bukan hanya contoh claim di bawah. Vektor
  itu gagal di lingkungan dengan gpgsign global aktif tanpa
  kunci. Commit dijalankan subproses git dari dalam self-test,
  jadi `git -c commit.gpgsign=false` di perintah luar TIDAK
  menjangkaunya. Netralkan lewat env yang diwarisi subproses,
  dipakai untuk setiap self-test yang commit (contoh claim hanya
  ilustrasi):
  `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign
  GIT_CONFIG_VALUE_0=false python3 scripts/claim.py --self-test`
  — helper `_git` vektor memakai `dict(os.environ, ...)`, jadi
  env itu ikut terbawa. Perhatian: contoh ini menimpa
  `GIT_CONFIG_COUNT` yang sudah ada; gabungkan indeksnya bila
  env itu sudah dipakai config lain. Alternatif: matikan
  gpgsign di config global pengguna yang menjalankan self-test.
- CI/self-test tidak boleh jalan dengan `-O`/`PYTHONOPTIMIZE`:
  sebagian vektor masih assert telanjang (residual tercatat di
  CHANGELOG) dan akan terbuang diam-diam di bawah `-O`.

**Rubrik terkunci (mesin): `references/rubric_v1.2.yaml`** — 18 kriteria
ber-ID tetap (K-CODE-01 … K-SCOPE-01) dengan tingkat keparahan + rumusan
lulus/gagal. SHA-256 berkas ini masuk ke setiap paket dan wajib dikutip
judge di outputnya; harness menolak verdict yang hash rubriknya tidak
cocok. Perubahan apa pun pada rubrik = versi baru (1.3, dst) + hash baru.

> **Hubungan dengan EGM:** EGM (T3) menilai kebenaran kerja; judge (T5)
> adalah penilai akhir atas keseluruhan paket. VALID dari judge TIDAK
> menimpa TIDAK LOLOS dari EGM — satu veto blocker menghentikan laju,
> berapa pun gerbang lain yang LOLOS. Judge tidak menggantikan EGM, baterai,
> atau self-audit; ia menutup hutan.

## Kapan dipakai

- Validasi akhir sebelum push / submisi / kirim.
- Validasi ulang (re-validation) setelah ronde perbaikan — kirim HANYA diff
  perbaikan + hasil ulang tes yang tersentuh, bukan seluruh paket (hemat
  kredit; Opus sendiri yang meminta cara ini di v2.0.1). **Bersyarat:**
  diff-only hanya bila syarat §6 rubrik terpenuhi (basis hash sama, tiap
  hunk terpeta ke temuan, perubahan lokal, tes ditentukan mekanis, temuan
  lokal) — bila gagal, atau isu sama sudah ≥2 ronde, atau rilis final,
  validasi penuh wajib (`references/rubrik-judge.md` §6).
- Setiap kali ada konflik terbuka yang harus diputus (bukan dibiarkan
  menggantung).

**Jangan dipakai untuk:** review kerja mentah (itu EGM), cek keamanan
(itu self-audit), atau cek angka (itu baterai). Judge menilai paket yang
sudah lolos ketiga gerbang itu.

## Backend penilai (pluggable)

```doc-lint
default_backend: muse-subagent
external_backend: none
head_chars: 1944
```

| Backend | Status | Cara |
|---|---|---|
| `muse-subagent` | Aktif (default, Muse mandiri) | `run_judge.py` mencetak instruksi penempelan (jalur paket, jumlah karakter, sha256) lalu menunggu berkas verdict (`--verdict-file`); runner TIDAK membuka browser dan TIDAK menempel sendiri. Subagent Muse segar menilai paket dengan kepala muse-hemat (1944 karakter); tanpa AI eksternal. Backend eksternal historis bersifat opsional dan bukan default. |
| `manual` | Darurat | Alur paket sama seperti `muse-subagent` (instruksi penempelan + `--verdict-file`), tetapi backend dicatat "manual". Verdict tetap diurai + dicatat lewat `run_judge.py`. |

Backend tak dikenal ditolak: CLI gagal dengan `invalid choice`, dan `run_flow` mengangkat `ValueError: backend tidak dikenal`. Backend historis `kiro-web` hanya diterima bila disebut eksplisit; opsional dan bukan default.

**Interface backend (kontrak):** backend menerima satu berkas paket (teks)
dan mengembalikan: (1) teks verdict lengkap, (2) model yang dipakai,
(3) biaya (kredit / mata uang / 0 bila gratis). Backend TIDAK BOLEH
mengubah paket, meringkasnya, atau menilai dari ringkasan. Bila backend
tidak bisa membaca paket (mis. lampiran tidak sampai — pelajaran historis),
paket harus ditempel sebagai teks langsung, bukan dilampirkan sebagai berkas.

## Paket (dibangun mekanis — tidak pernah diketik ulang)

Paket dibangun `scripts/build_packet.py` dari sebuah spesifikasi JSON:

```json
{
  "title": "VALIDASI ULANG — <proyek> <versi>",
  "context": ["baris konteks 1", "baris konteks 2"],
  "battery": ["angka baterai, hasil run langsung, bukan klaim"],
  "battery_file": "path/ke/battery.txt",
  "sections": [
    {"file": "path/ke/berkas.md", "start": "## Judul Seksi",
     "end": "## Seksi Berikutnya", "heading": "## 2. PERUBAHAN"}
  ],
  "evidence": [
    {"id": "EV-01", "jenis": "tes", "sumber": "test-summary.txt",
     "isi": "konsistensi 42 pola, 0 mismatch"}
  ],
  "change_test_map": [
    {"change": "CHG-01", "tests": ["konsistensi 42/0"]},
    {"change": "CHG-02", "tests": []}
  ],
  "rubric": "path/ke/rubric_v1.2.yaml",
  "conflicts": [
    {"id": "CONF-1", "title": "pola X: N2 vs N3",
     "sources": ["Sumber A: N2", "Sumber B: N3"], "note": "putuskan"}
  ],
  "conflict_seed": 7,
  "open_items": ["konflik terbuka 1 — harus diputus judge"],
  "questions": ["(1) Apakah ... sudah benar?", "(2) VALID atau TIDAK VALID?"]
}
```

Aturan paket (keras):

- **Mekanis:** teks diambil dari berkas lewat `build_packet.py` (iris
  berdasarkan marker). Tidak ada angka yang diketik ulang — pelajaran
  transkripsi 0,2109 → 0,2139: satu angka salah ketik bisa membuat verdict
  judge berdiri di atas kesalahan kita. Angka baterai sedapat mungkin
  lewat `battery_file` (output run ditulis ke berkas, lalu dirujuk) —
  bila terpaksa diketik di spec, salin verbatim dari output run, jangan
  pernah dari ingatan.
- **Isi wajib:** (a) angka baterai (hasil run, bukan klaim); (b) daftar
  perubahan + bukti per perubahan; (c) konflik terbuka — judge HARUS
  memutuskannya, tidak boleh dibiarkan menggantung; (d) seksi kejujuran:
  apa yang belum terselesaikan + apa yang tidak terverifikasi; (e) JANGAN
  kirim verdict lapisan sebelumnya (EGM/baterai/self-audit) sebagai sinyal
  kualitas — kirim hanya data hasilnya (angka, daftar).
- **Bukti ber-ID (v1.2):** tiap entri bukti `{id, jenis: tes|diff|kutipan|
  angka, sumber, isi}` — id cocok `^EV-\d+$`, unik; isi dibatasi 600
  karakter (dipotong mekanis + penanda `[dipotong, lihat EV-xx-full]`).
  Temuan judge WAJIB merujuk ID bukti ini (diperiksa `parse_verdict.py`).
- **Peta perubahan → tes (v1.2):** tiap CHG wajib punya ≥1 tes; slot
  kosong dirender eksplisit `TIDAK ADA TES`, bukan disembunyikan.
- **Hash rubrik (v1.2):** SHA-256 `rubric_v1.2.yaml` selalu ditulis ke
  paket; judge wajib mengutip hash itu di outputnya.
- **Aturan tingkat bukti H-1 di semua paket (v1.4 fix7, T-58 pilihan
  (a)):** `build_packet.py` / `build_packet.rs` menambahkan seksi
  "ATURAN TINGKAT BUKTI (H-1)" di akhir SETIAP paket — kalibrasi maupun
  produksi — dengan isi yang sama dengan §5 rubrik, diringkas menjadi satu kalimat. Sebelumnya
  H-1 hanya ada di pertanyaan (2) kalibrasi, sehingga judge produksi tidak
  pernah menerimanya padahal §5 menyebutnya aturan UMUM.
- **Konflik diacak (v1.2):** urutan sumber konflik diacak dengan
  `conflict_seed` yang dicatat di paket; untuk konflik berstakes tinggi,
  jalankan 2x dengan seed berbeda — putusan yang berubah ditandai
  TIDAK_STABIL.
- **Satu pesan:** paket dikirim sebagai satu pesan (bila terlalu panjang,
  pecah jadi chunk berurutan dan kirim hanya setelah chunk terakhir —
  jangan biarkan judge menjawab paket setengah).
- **Hash:** sha256 paket dicatat di run log, supaya verdict bisa ditelusur
  ke paket persisnya.

## Akselerator pencarian opsional — v1.3

Konoha bersifat opsional hanya bila disebut eksplisit; ia bukan
backend default dan bukan bagian dari clone ini. Tidak ada
unduhan eksternal yang dibutuhkan untuk memasang atau menjalankan
harness: grep mentah dan baca berkas biasa adalah jalur mandiri
normal, dan snapshot savings dilewati serta tercatat
(`konoha_error` terisi, field angka `null`), tidak pernah
dipalsukan jadi nol. Baterai, contoh, maupun run judge tidak
bergantung padanya.

Konfigurasi, bila operator mengonfigurasikannya secara eksplisit,
lewat environment dan bukan path lokal tetap: nama CLI hanya
dari `KONOHA_CLI` dan nama helper MCP hanya dari
`KONOHA_MCP_HELPER`; tidak ada auto-discovery PATH atau
npm-global. Repositori ini tidak menyertakan
keduanya. Snapshot yang diminta eksplisit
(`scripts/konoha_usage.py --snapshot`) tetap me-raise
`KonohaError` bila CLI tidak ada atau tidak bisa diurai, supaya
permintaan eksplisit tidak dijawab nol diam-diam. Baca penuh
untuk verifikasi parent/EGM tetap wajib dalam keadaan apa pun.

**Gerbang perubahan dokumen (wajib):** perubahan apa pun yang menyentuh berkas bukan-kode wajib membangun paket semantik dari diff nyata (`scripts/doc_semantic.py packet --diff-file <diff>`), dinilai subagent Muse mandiri segar, dan diverifikasi dengan `scripts/doc_semantic.py check --diff-file <diff> --packet <packet> --verdict <verdict>` sebelum merge. Melewati gerbang ini atau memakai ulang paket/verdict diff lain adalah pemblokir.

## Rubrik (apa yang dinilai judge)

Judge menilai, dalam urutan ini (rubrik lengkap + guard + checklist:
`references/rubrik-judge.md` — didistil dari Opus ronde 1 + Sonnet ronde 2;
versi mesin terkunci: `references/rubric_v1.2.yaml`, 18 kriteria ber-ID):

1. **Kebenaran putusan isi** — apakah setiap putusan (level, angka,
   klaim) didukung bukti yang cukup? Bukti tidak langsung saja tidak
   cukup untuk putusan yang mengubah standar (pelajaran T2 v2.0.1).
2. **Konsistensi internal** — apakah angka di paket cocok satu sama lain
   (mis. pergeseran 23 → 22 → 27 harus beraritmetika benar)?
3. **Kejujuran batasan** — apakah yang belum terselesaikan ditulis apa
   adanya, bukan disembunyikan?
4. **Kebersihan** — nama 0, redirect 0, tanpa LLM/API/network di kode
   (bila itu aturan proyek).
5. **Konflik terbuka diputus** — tidak ada konflik yang dibiarkan
   menggantung; "dibiarkan" = TIDAK VALID.

## Preflight deterministik — SEBELUM judge dipanggil (v1.2)

`scripts/preflight.py` menjalankan semua yang mekanis sebelum paket
dikirim ke judge (LLM): aritmetika tes, kecocokan hash, total tidak turun
dan skip tidak naik vs run sebelumnya, setiap CHG punya tes di peta,
pemindaian pola injection di isi bundle. Masukan: berkas JSON (lihat
docstring skrip). Keluaran: JSON `{checks, ok}`; exit 0 bila lolos, 1 bila
gagal. **Gagal preflight = verdict TIDAK VALID otomatis TANPA memanggil
judge** (hemat biaya). Pola injection lemah hanya peringatan — wajib
ditinjau manusia sebelum kirim. Jalankan preflight SETIAP KALI sebelum
membangun paket untuk judge.

## Titik masuk otomatis — `run_judge.py` (v1.3)

`python3 scripts/run_judge.py spec.json --preflight preflight.json
  --backend muse-subagent --model "Muse" --project JLPT-Skills
  --version v2.0.1 --packet-out paket.txt --verdict-file verdict.txt
  --cost 1.46`
Satu perintah menjalankan seluruh pipeline T5, langkah manualnya hanya
satu: panggilan judge-nya sendiri (memberi paket ke subagent Muse / menunggu
CLI). Urutan:

1. **Preflight** (`preflight.py` atas input yang diberi) — WAJIB di mode
   release (default). Bila `--preflight` tidak diberikan, runner MENOLAK
   berjalan (exit 3 TANPA VERDICT, tanpa log, tanpa paket). Preflight hanya boleh
   dilewati lewat `--mode routine --skip-preflight` yang eksplisit, dan
   hasil terbaiknya UNCLEAR (VALID dibatasi ke UNCLEAR; TIDAK VALID
   tetap). `--skip-preflight` bersama `--preflight` ditolak (ValueError,
   exit 3). Bila preflight diberikan dan GAGAL → verdict otomatis
   **TIDAK VALID** (alasan = temuan preflight) dicatat ke run log, judge
   **tidak** dipanggil, exit 1.
   **Injection KUAT di isi paket → TIDAK VALID otomatis** (F-3, v1.4
   fix12c): `run_judge` memindai paket YANG SUDAH DIBANGUN sebelum
   memanggil judge — pola injection kuat di dalam paket (mis. instruksi
   di dalam `evidence` yang lolos dari bundle) membuat run gagal
   preflight dan judge tidak dipanggil. Preflight sendiri hanya
   memindai berkas bundle; pemindaian isi paket adalah lapis kedua di
   `run_judge`. Pola lemah di isi paket hanya peringatan.
2. **Bangun paket** (`build_packet.py` dari spec yang sama). Paket ditulis
   ke `--packet-out` (bila tidak diberi, berkas temp dibuat) + sha256-nya.
   Bila berkas `--packet-out` SUDAH ADA dan isinya BERBEDA dari paket yang
   baru dibangun, runner MENOLAK berjalan (exit 3 TANPA VERDICT) dan pesan penolakannya
   menyebut kedua sha256 — kecuali dijalankan dengan `--reuse-packet`
   yang eksplisit; pemakaian ulang itu pun hasilnya paling baik UNCLEAR.
   Bila isinya sama, dipakai apa adanya (tanpa peringatan).
3. **Backend.** `muse-subagent` (default) / `manual`: runner mencetak instruksi
   penempelan (jalur paket, jumlah karakter, sha256, hash rubrik) dan
   MENUNGGU verdict sebagai berkas teks — bila `--verdict-file` belum
   diberi, runner berhenti dengan exit **3** (MENUNGGU VERDICT) dan
   TIDAK menulis apa pun ke log. Runner tidak membuka browser dan tidak
   menempel sendiri.
4. **Urai verdict** (`parse_verdict.py` atas teks verdict) → verdict
   turunan + peringatan → catat ke `runs/runs.jsonl` (lengkap dengan
   `warnings` + `warnings_count`, `packet_sha256`, `rubric_sha256`,
   `cost` bila diberi `--cost`, `run_id` + `severity_counts` +
   `n3_group`, kind `"run"`).
5. **Exit code** — 0 = verdict VALID; 1 = TIDAK VALID (termasuk TIDAK
   VALID otomatis dari preflight yang gagal, dan kegagalan backend);
   2 = UNCLEAR (verdict tidak bisa diturunkan — contoh: judge menulis
   TIDAK VALID tanpa satu pun temuan, atau verifikasi tertarget atas
   pemblokir 1/3 berakhir ambigu; atau VALID yang dibatasi karena
   preflight dilewati / paket lama dipakai ulang) — juga dipakai
   penolakan berjalan: `--preflight` tidak diberikan di mode release,
   atau paket di `--packet-out` berbeda tanpa `--reuse-packet`;
   3 = MENUNGGU VERDICT (backend penilai belum diberi
   `--verdict-file`, atau belum diberi `--targeted-verdict-file` untuk
   verifikasi tertarget). **Opsi `--log <berkas>`** mengalihkan run log
   (default `runs/runs.jsonl`); pakai untuk run uji agar log kanvas
   tidak tercemar. **Nama berkas log dicetak di setiap pemanggilan**
   (`run log: <berkas>`) supaya default yang menunjuk log hidup
   langsung terlihat.
6. **Self-test**: `python3 scripts/run_judge.py --self-test` (**300**
   pemeriksaan — preflight, menunggu-verdict, N=1, N=3 a/b/c/d,
   verifikasi tertarget (konfirmasi/tolak/ambigu/locus/fiktif/
   kelas-lain), log, paket-lama,
   fix2 (skenario wajib, negasi, kutipan, mitigasi, severity
   downgrade, skema log penuh), merge-fix1 (anchor HASIL: di awal
   baris, denylist rujukan hampa, gate bukti tandingan), opusfix1
   (T-01 preflight-wajib, T-02 paket-berbeda, T-09 VERIFICATION_ID),
   v14 (T-13 backend-gagal, T-16 gema-gagal routine, T-17
   verification_id_ok/echo di log, T-19 gema bullet/backtick/tebal,
   T-20 exit 3 tanpa-verdict), v14-fix1 (F-V14-3 usage error argparse
   → exit 3), v14-fix2 (T-43 stage=usage, T-48 pesan UNCLEAR, T-49
   probe usage ketat, T-50 konfig tanpa menulis baris log baru), v14-fix4 (T-54
   stage=... ke stderr untuk semua jalur exit 3), §17 (sentinel+gema,
   kutipan korup+sanggah, disiplin, T4b), konjungsi kanonis (tahap
   menunggu, satu retry format, blok bersih, prosa sesudah retry
   habis, nonce dikonsumsi saat final/replay menunggu segar,
   skema sidecar ketat, menang-blokir rejected+lama TIDAK VALID,
   lokus gate baris-berubah-saja, pin diff di sidecar)).

### Parser kanonis JUDGE-OUT/1 — opt-in `--kanonis`, bukan default

`run_judge.py --kanonis` menambah blok kanonis ketat
(`scripts/judge_out.py`, grammar beku
`references/judge-out-v1.ebnf`, vektor bersama
`references/judge-out-vectors.json`, 22 vektor; self-test 47 kasus).
**Tanpa flag tidak ada yang berubah**: kontrak prosa lama dan
`parse_verdict.py` tetap jalur default, dan parser kanonis tidak
menggantikannya. Ini mode konjungsi opt-in, bukan cutover —
menjadikannya default masih menunggu benchmark paired melawan parser
lama plus pengukuran kepatuhan set bersih, dan belum ada klaim laju
escape atau false-blocker untuk mode kanonis.

Dengan flag, per run: gate menerbitkan nonce (16 hex) di sidecar
samping paket (`<packet-out>.kanonis.json`) dan mencetak template
placeholder plus nilai header asli (sha12 paket + nonce) dan baris
rubrik yang wajib ada di dalam CATATAN. Berkas verdict yang diberikan
sebelum nonce untuk paket itu ada menghentikan runner di exit 3,
stage `menunggu-kanonis`, bukan dinilai tanpa jangkar run. Keluaran
judge adalah tepat satu struktur kanonis, bukan prosa yang diakhiri
blok: satu blok `CATATAN: ... AKHIR CATATAN` opsional di kepala
persis bila ada (`CATATAN:` adalah baris pertama keluaran, tanpa
teks sebelumnya; tanpa CATATAN header adalah baris pertama),
langsung diikuti `JUDGE-OUT/1 PAKET <sha12> RUN <nonce>`, baris
TEMUAN (atau `TEMUAN NIHIL`), baris KONFLIK (atau
`KONFLIK NIHIL`), baris
`PUTUSAN:` yang wajib cocok verdict turunan (itu cek konsistensi,
bukan sumber verdict), dan `SELESAI` tanpa teks sesudahnya.
Penolakan format mendapat tepat satu retry deterministik (exit 3,
stage `menunggu-retry-kanonis`, prompt di
`<packet-out>.kanonis-retry.txt`); prosa yang masih gagal sesudah
retry habis berakhir UNCLEAR — kecuali parser lama menurunkan
TIDAK VALID dari temuan pemblokir, yang menang (di bawah).

Aturan konjungsi per run: VALID mensyaratkan parser lama **dan**
parser kanonis sama-sama menurunkan VALID; TIDAK VALID kanonis yang
sah menang; penolakan kanonis sesudah retry habis tidak menghapus
TIDAK VALID lama yang diturunkan dari temuan pemblokir
(menang-blokir: TIDAK VALID, dengan `rejected: true` dan violations
kanonis tetap tercatat); selain itu UNCLEAR. Jalur sanggah tidak bisa menaikkan
lagi verdict yang sudah diturunkan konjungsi. Tiap catatan run
mendapat field `kanonis` (verdict kanonis, flag rejected, status,
violations, verdict konjungsi).

Residual jujur mode ini: veto di luar blok mencocokkan kata VALID
persis sebagai token atau chunk terpisah sesudah normalisasi
skeleton — substring di dalam kata yang lebih panjang dan
transliterasi fonetik tidak diveto (blok bersih tetap satu-satunya
sumber VALID kanonis, jadi ini residual veto, bukan jalur VALID
baru). Pembuktian lokus butuh diff gate operator:
`--kanonis-diff <berkas>` (hanya bersama `--kanonis`) memberi
unified diff dari luar paket; rentang diturunkan dari baris
berubah saja (baris konteks tidak membuktikan apa pun, jadi
konteks `-U` raksasa tidak membuat bukti lokus vakum; akar
masalah sah di baris konteks berakhir UNCLEAR — harga sadar),
dan tanpa flag itu PEMBLOKIR kanonis menghasilkan UNCLEAR, bukan
TIDAK VALID. Sha256 diff dipin di sidecar nonce saat terbit:
diff ditukar, hilang, atau belum dipin di tahap verdict memaksa
UNCLEAR eksplisit (bukan VALID dan bukan TIDAK VALID, tanpa jeda
retry/sanggah/tertarget, nonce tidak dikonsumsi supaya operator
bisa pulih dengan diff terpin); pin yang ditambah konkuren
sesudah tahap verdict membaca snapshot sidecar juga menggagalkan
klaim retry/final di dalam lock (klaim membandingkan ulang pin),
jadi verdict menunggu alih-alih dinilai tanpa diff terpin dan
nonce maupun anggaran retry tidak terkonsumsi; `--kanonis-diff ""`
atau berkas diff kosong adalah galat konfigurasi keras. Sidecar nonce
berskema ketat (tepat 1 atau 3 nonce berbeda; duplikat nonce
antar-run ditolak; pin opsional wajib 64-hex), tulisan atomik di
bawah lock antar-proses, dan keputusan final mengonsumsi sidecar —
replay verdict yang sama menunggu nonce segar, bukan VALID lagi.
Menghapus sidecar (penulis filesystem tepercaya) me-reset anggaran
percobaan dan pin, walau verdict lama tetap tidak bisa VALID;
nonce adalah jangkar run, bukan rahasia dari judge. Path lokus boleh berawalan
segmen dotfile (`.github/workflows/ci.yml`); segmen traversal tetap
ditolak. Cermin Rust-nya `judge-harness judge-out <sha12> <nonce>`
atas grammar dan vektor yang sama.

### N=3 — satu pemblokir dari tiga run tidak cukup (v1.3)

`--n 3` menerima 3 berkas verdict (`--verdict-file` disebut 3x; bila
jumlah berkas tidak sama dengan `--n`, runner gagal sebelum menilai).
Bila `--n` tidak disebut dan 3 berkas verdict diberikan, N=3 aktif
otomatis. Runner membaca 3 berkas verdict (`muse-subagent`/`manual`),
mengurai tiap run, lalu:

- **Satu sesi baru per run (backend muse-subagent/manual):** tiga berkas
  verdict hanya independen bila tiap paket ditempel ke SESI BARU yang
  terpisah. Bila ketiga paket ditempel di sesi yang sama, run kedua dan
  ketiga melihat jawaban run pertama — kesepakatan 3/3 jadi terlalu
  tinggi dan temuan minoritas yang hanya muncul di satu run hilang.
- **Kesepakatan verdict**: 3/3, 2/3, 1/3 per verdict.
- **Kesepakatan per klaster**: setiap temuan pemblokir dikunci oleh
  pasangan `(kriteria_id, bukti_ids)` — dua temuan dianggap sama bila
  kriteria_id sama DAN bukti_ids beririsan. Kriteria yang sama dengan
  bukti berbeda dihitung sebagai DUA klaster 1/3 (bukan satu 2/3).
  Temuan tanpa kriteria hanya sama bila bukti_ids beririsan (atau
  judulnya identik bila keduanya tanpa bukti). Ini kunci
  `(kriteria_id, locus)` §12.2(a) dengan `locus` didekati lewat
  bukti_ids — parser v1.2 tidak punya field locus, dan §12.2 sendiri
  membolehkan "locus beririsan ATAU bukti_ids beririsan".
- **Aturan** (tabel §12.2(b), diimplementasikan penuh oleh runner):
  pemblokir di **≥2/3** run → TIDAK VALID. Pemblokir di **1/3** run →
  **verifikasi tertarget** — satu panggilan yang hanya menerima temuan
  itu + bukti yang dikutipnya + kriteria terkait. Prompt terfokus
  mengikuti 5 langkah berkas round-4 dalam bentuk prosa: cek kutipan
  (`KUTIPAN: VERBATIM/ALTERED/NOT_FOUND`), cek mitigasi (`MITIGASI:
  MENETRALKAN/TIDAK ADA`), skenario konkret, AMBIGU hanya dengan fakta
  yang hilang, nilai ulang severity (`SEVERITY_AFTER:
  PEMBLOKIR/DOKUMEN/MINOR`). Jawaban: baris pertama `HASIL:
  DIKONFIRMASI / DITOLAK / AMBIGU`:
  - rujukan/kutipan tidak ada di paket (cek mekanis) → DIBUANG,
    dicatat sebagai rujukan fiktif (tanpa verifikasi);
  - kelas kritis (keamanan, injection, tes dilonggarkan, angka
    dipalsukan, kegagalan diam-diam — pemetaan kriteria di
    `run_judge.py::KELAS_KRITIS`): PEMBLOKIR SEMENTARA — dicabut hanya
    bila verifikasi menunjuk bukti tandingan yang ada di paket;
    DIKONFIRMASI → pemblokir; DITOLAK tanpa bukti tandingan → UNCLEAR;
    AMBIGU → UNCLEAR;
  - kelas lain: DIKONFIRMASI → pemblokir; DITOLAK → dibuang + catatan;
    AMBIGU → UNCLEAR (mode release, default) / catatan (mode routine,
    `--mode routine`).
  - **Gerbang routine WAJIB memperlakukan UNCLEAR sebagai pemblokir
    (T-48, v1.4 fix2):** bila status akhir UNCLEAR — mis. karena gema
    `VERIFICATION_ID` salah/hilang sehingga pemblokir tidak diputuskan
    (fail-closed, lihat `run_judge.py::apply_targeted`) — gerbang
    routine TIDAK BOLEH meloloskan paket. UNCLEAR bukan VALID dan bukan
    "tidak ada pemblokir": itu berarti pemblokirnya tidak diputuskan.
    Pesan log untuk kasus ini berbunyi "status menjadi UNCLEAR —
    pemblokir tidak diputuskan (fail-closed)", bukan "pemblokir tidak
    dicabut".
  - DIKONFIRMASI HANYA bila teks verifikasi memuat skenario (bagian
    "Skenario:" ≥ 20 karakter DAN isinya bukan rujukan hampa — denylist
    `HOLLOW_SCENARIO_PHRASES` di `run_judge.py`, mis. "seperti dijelaskan
    di atas" dan sejenisnya — atau badan setelah baris HASIL ≥ 80
    karakter); tanpa skenario → AMBIGU. `KUTIPAN: NOT_FOUND` atau
    mitigasi MENETRALKAN + DIKONFIRMASI → AMBIGU. Fallback kata-kunci
    hanya memakai kata hasil di AWAL baris (kalimat negasi di tengah
    baris tidak dibaca sebagai hasil).
  - DIKONFIRMASI + `SEVERITY_AFTER: DOKUMEN/MINOR` → temuan jadi
    dokumen/minor, BUKAN pemblokir (verdict tetap VALID bila tidak ada
    pemblokir lain); tanpa `SEVERITY_AFTER` → tetap pemblokir.
  - Pengikatan jawaban ke klaster (T-09): tiap prompt terfokus memuat
    `VERIFICATION_ID` deterministik (sha256 dari packet_sha + kunci
    klaster + fingerprint temuan, 32 hex pertama). Instruksi prompt:
    baris KEDUA jawaban judge harus tepat `VERIFICATION_ID: <id>`;
    parser mencari gema itu sebagai satu baris berlabel di awal baris
    (sebutan di tengah kalimat bukan gema) — tanpa gema atau gema
    salah → AMBIGU (fail-closed; berkas tertukar berakhir UNCLEAR,
    bukan VALID palsu). Urutan berkas `--targeted-verdict-file` hanya
    saran; pengikatan ditentukan gema, bukan urutan. Prompt terfokus
    versi `targeted-v3`.
  - Run ke-4 yang identik BUKAN tiebreaker — tidak pernah dipakai.
- **Cara verifikasi dijalankan**: `muse-subagent`/`manual`: runner mencetak
  instruksi penempelan prompt terfokus (termasuk `verification_id`
  tiap klaster) lalu berhenti dengan exit 3 — jalankan lagi perintah
  yang sama dengan `--targeted-verdict-file` (urutan yang disarankan =
  urutan klaster yang tercetak; pengikatan akhir memakai
  `VERIFICATION_ID` yang digemakan jawaban — berkas tertukar berakhir
  UNCLEAR, bukan diterapkan ke klaster yang salah) + `--targeted-cost`
  bila ada.
  Per-run record + ringkasan baru dicatat SETELAH keputusan final,
  supaya alur dua-langkah ini tidak menggandakan baris run.
- **Pencatatan**: verdict turunan per-run tetap dicatat satu per satu
  (`kind: "run"`, `n3_group: <group_id>`), lalu satu baris ringkasan
  (`kind: "n3-summary"`, `run_ids` = ketiga run id, `agreement` =
  kesepakatan verdict + pemblokir per klaster, `targeted` = hasil tiap
  verifikasi tertarget, `fiktif_dibuang` = rujukan fiktif yang dibuang
  mekanis). Tiap entri `targeted` mengikuti skema log PENUH round-4
  (`verification_id`, `finding_fingerprint`, `concordance` "1/3",
  `match_method`, `artifact_hash`, `quote_check`, `mitigations_found`,
  `scenario`, `severity_before`/`severity_after`, `schema_valid`,
  `consistency_rules_passed`, `final_disposition`
  BLOCKS/DROPPED/ESCALATED/DOWNGRADED, `model`, `temperature`,
  `tokens`, `raw_response_ref`); ringkasan membawa `blockers` — tiap
  pemblokir terkonfirmasi dengan basisnya (`majority` atau
  `targeted_verification` + `verification_id`). Per-run record TIDAK
  diubah oleh ringkasan.
- **Self-test**: 3 verdict sintetis — (a) ketiganya VALID → VALID 3/3;
  (b) 2 minor + 1 pemblokir kritis 1/3 → tanpa verifikasi exit 3,
  DIKONFIRMASI → TIDAK VALID; (c) 1 pemblokir kritis 1/3, DITOLAK
  dengan bukti tandingan → VALID; (d) 2 pemblokir sama + 1 VALID →
  TIDAK VALID 2/3; plus vektor: DITOLAK tanpa bukti tandingan (kritis)
  → UNCLEAR, AMBIGU → UNCLEAR, kunci locus (kriteria sama, bukti
  beda → dua klaster 1/3), rujukan fiktif → dibuang mekanis, kelas
  lain (DITOLAK → VALID; AMBIGU release → UNCLEAR, routine → VALID);
  fix2: konfirmasi kosong tanpa skenario → AMBIGU, kalimat negasi
  tidak dibaca sebagai hasil, KUTIPAN NOT_FOUND / mitigasi
  MENETRALKAN + DIKONFIRMASI → AMBIGU, skenario lengkap →
  DIKONFIRMASI + skema log penuh, SEVERITY_AFTER DOKUMEN/MINOR →
  dokumen/minor + VALID.

- **Kapan N=3**: default N=1. Naik ke N=3 bila perlu — validasi berisiko
  tinggi (rilis, keputusan level yang diperebutkan), atau bila verdict
  N=1 meragukan / temuan pemblokirnya tipis. Pemblokir 1/3 diselesaikan
  dengan **verifikasi tertarget** seperti di atas (baca §12.2 kanonik)
  — BUKAN dengan run ke-4 yang mengulang seluruh penilaian.
  DIKONFIRMASI dengan `SEVERITY_AFTER` DOKUMEN/MINOR → temuan jadi
  dokumen/minor (bukan pemblokir); tanpa severity_after → tetap
  pemblokir (fail-closed).

## Pemantauan laju verdict + skor tren + log override — `monitor.py` (v1.3)

`python3 scripts/monitor.py [--log runs/runs.jsonl] [--json]`
Membaca run log (tidak pernah mengubahnya) dan melaporkan:

- **Laju verdict 30 hari terakhir** (jendela berakhir di timestamp run
  terbaru — deterministik, bisa diuji): total run, % VALID / TIDAK VALID
  / UNCLEAR. Bila n ≥ 5 dan laju TIDAK VALID <5% atau >95% → peringatan
  `"mencurigakan, kalibrasi mungkin bergeser"` (rubrik §7 — laju yang
  mendekati 0% atau 100% patut dicurigai). Bila n < 5 → `"sampel terlalu
  kecil, laju tidak bisa dinilai"`. Satu validasi = satu entri laju
  (T-13, v1.4): run N=1 dihitung per baris; grup N=3 dihitung SATU kali
  lewat baris ringkasan `n3-summary` (verdict final) — tiga sub-run-nya
  bukan tiga validasi. Grup N=3 tanpa ringkasan dikeluarkan dari laju
  dan dihitung terpisah (`n3_tanpa_ringkasan`); ringkasan tanpa sub-run
  di log ini juga dikeluarkan. Baris `kind: "preflight-fail"`
  (TIDAK VALID otomatis, bukan verdict judge) dan `"backend-gagal"`
  (kegagalan infrastruktur — HANYA timeout perintah eksternal,
  verdict None; berkas masukan yang hilang = C-KONFIG, bukan
  backend-gagal — T-50) TIDAK masuk hitungan laju — semuanya
  dilaporkan terpisah. Tren skor
  tetap per-run (bukan per-validasi).
- **Skor tren** (BUKAN verdict): tiap run bernilai
  `skor = 100 − 25×pemblokir − 10×dokumen − 3×minor`, dibatasi 0..100.
  Skor rata-rata per bulan (YYYY-MM) + delta vs bulan sebelumnya
  (naik/turun). Rumus ini TIDAK PERNAH menentukan verdict [scope: by-construction] — aturan "0
  pemblokir = VALID" tetap menjadi gerbang (skor rata-rata menyembunyikan
  satu pemblokir). Run log lama tanpa `severity_counts` (sebelum v1.3)
  tidak punya skor — dicatat "tanpa rincian keparahan" dan tidak masuk
  tren (bukan ditebak). Tren tetap dihitung dari semua run ber-tanggal
  walau tidak ada baris layak-laju (mis. log hanya berisi sub-run N=3
  tanpa ringkasan) — laju None, tren tetap tampil (F-V14-4, v1.4 fix1).
- **Alarm drift SPRT/CUSUM** (11 Des 2026, parameter dari eksperimen
  conformal/SPRT): dua aliran terpisah dari field opsional
  `runs.jsonl` — `escape: bool` (blocker+injection lolos strict) dan
  `false_blocker: bool` (bersih/dokumen/minor/batasan-sah kena
  PEMBLOKIR), atau pasangan `drift_aliran` + `drift_kejadian`;
  `epoch` menandai epoch promosi template/model. SPRT H0 2% vs
  H1 10%, alpha=beta 5% per epoch (putusan membekukan epoch);
  CUSUM h=4 kontinu lintas epoch, alarm ter-latch sampai baris
  `kind: "drift-reset"` ber-`oleh`+`alasan` dicatat sesudah
  adjudikasi (reset telanjang ditolak); alarm SPRT epoch lama
  bertahan sampai reset itu atau epoch lain putus sendiri. Label
  epoch di-strip, "(tanpa epoch)" terlarang, epoch non-kontigu
  diperingatkan. Alarm memicu
  adjudikasi, bukan vonis. Log tanpa field drift dilaporkan "belum
  ada data drift", bukan dianggap bersih.
- **Self-test**: `python3 scripts/monitor.py --self-test` (**119**
  pemeriksaan — laju, tren, override, skor agen, drift SPRT/CUSUM).

### Log override manusia — `runs/overrides.jsonl` (v1.3)

`python3 scripts/monitor.py --override --run-id <id-atau-ts>
  --new-verdict VALID --reason "terlalu keras: ..." --who "nama"
  [--old-verdict "TIDAK VALID"]`
Mencatat override manusia ke `runs/overrides.jsonl` — **TIDAK PERNAH
mengubah baris `runs.jsonl` yang sudah ada**. Setiap override mencatat:
`run_id`, `run_ts`, verdict lama, verdict baru, alasan, siapa. Validasi:
run harus ada di log (cocok dengan field `run_id` ATAU `ts` — log lama
tidak punya `run_id`); verdict baru harus VALID/TIDAK VALID/UNCLEAR;
bila `--old-verdict` diberi harus cocok dengan verdict tercatat
(mencegah override pada run yang salah); alasan dan `--who` wajib diisi.
Jumlah override tercatat ditampilkan oleh `monitor.py`.
**Default `--overrides` mengikuti `--log`** (F-4, v1.4 fix12c): bila
`--overrides` tidak diberikan, berkas overrides ditulis di direktori
yang sama dengan berkas `--log` (bukan default di samping skrip) —
override untuk log scratch tidak mencemari `runs/overrides.jsonl`
kanonis. `--overrides` eksplisit selalu menang.

## CI kalibrasi — `ci_calibration.py` (v1.3)

`python3 scripts/ci_calibration.py [--cases dir] [--verdicts verdicts.json]`
Dijalankan pada **setiap perubahan prompt, rubrik, atau model** (bukan
hanya saat rilis). Satu perintah, exit non-zero bila ada yang gagal:

1. Self-test skrip harness di `SCRIPTS_SELF_TEST` (30 skrip saat
   ini: yaml_lite, build_packet, parse_verdict, preflight,
   run_calibration, run_judge, monitor, drift_producer,
   merge_gate, claim, preflight_agent, turn_outcome, ci_local,
   review_gate, locus_index, canary_shadow, attribution_score,
   hunk_accounting, net_state, chaos_drills, appeal_telemetry,
   recalibration_epoch, capture_recapture, domain_shift,
   shadow_ppi, idlist_guard, safe_io, judge_out, doc_lint,
   doc_semantic; hitungan historis fix5: build_packet 164,
   claim 36, preflight_agent 113, turn_outcome 30; diff_test
   245/245 saat ini).
2. Validasi skema seluruh kasus kalibrasi (102 kasus saat ini).
3. Bangun satu paket per kasus (ke temp dir).
4. Preflight atas paket contoh — input preflight dibangun dari paket
   hasil langkah 3 (bundle_files = semua paket, untuk pindai injection;
   peta CHG-01 → tes kalibrasi). JUJUR: angka "tests" di input ini =
   jumlah paket kalibrasi yang dibangun (N), BUKAN klaim hasil tes.
5. Bila `--verdicts` diberikan: hitung metrik + ambang §10; exit
   non-zero bila ada ambang yang gagal. Tanpa `--verdicts`, ambang §10
   TIDAK dinilai (dicatat eksplisit) — CI tidak mengarang verdict.
   **CI dengan 0 kasus GAGAL (exit 1), bukan LOLOS** (F-1, v1.4
   fix12b): direktori kasus kosong (atau `--cases` tanpa berkas) tidak
   boleh dilaporkan LOLOS — ambang §10 tidak bisa dinilai atas 0 kasus.
- **Self-test**: `python3 scripts/ci_calibration.py --self-test` (27
  pemeriksaan — self-test skrip, kasus, paket, preflight, ambang §10
  termasuk satu verdicts yang sengaja dirusak satu blocker → exit
  non-zero, + 6 vektor fix17 timeout subtest). **Timeout tiap skrip
  di self-test bisa diatur lewat env** (fix17):
  `CI_SELFTEST_SCRIPT_TIMEOUT` (default 900 — naik dari 300, karena
  `run_judge --self-test` dibunuh tepat 300 detik tiga kali saat mesin
  sibuk). Skrip yang timeout dicatat gagal dengan pesan timeout
  eksplisit (beban mesin, bukan regresi), bukan crash traceback.

## Manifest turn-outcome — `turn_outcome.py`

Setiap turn/run eksperimen judge berakhir dengan manifest mesin
`turn-outcome/1` (`references/turn-outcome-manifest.md`): `success`
bool eksplisit, `stop_reason` enum tertutup, `files[]` sha256+ukuran,
`coverage` expected/delivered/missing/extra, dan
`delivery_verification` method+ok. `success=true` hanya sah bila
stop_reason selesai, missing kosong, delivery ok, dan hash cocok
disk. Tulis + verifikasi: `python3 scripts/turn_outcome.py tulis
--out manifest-turn-outcome.json ...` lalu `verifikasi`. Self-test
30 pemeriksaan, terjaga baterai CI.

### Membandingkan dua versi harness — `compare_harness.py`

`python3 scripts/compare_harness.py --a <dir-A> --b <dir-B> [--out laporan.md]`
menjalankan baterai mesin yang sama di kedua versi (self-test
`run_judge.py` + `ci_calibration.py`, skor kalibrasi atas verdicts
sempurna + 4 varian negatif yang harus gagal ambang, paritas
`diff_test.py`, hash rubrik) lalu memberi putusan satu baris: `SAMA` /
`LEBIH BAIK` / `REGRESI` / `TIDAK DAPAT DIBANDINGKAN` (exit 0/0/1/2).
A/B tidak pernah diubah — baterai jalan atas salinan sementara.
Mode default offline (gratis, tanpa judge); `--live` gagal eksplisit
bila tidak ada backend judge otomatis. Lengkapnya di
`references/harness-comparison.md`.
- **Self-test**: `python3 scripts/compare_harness.py --self-test` (120
  pemeriksaan — aturan putusan, E2E 1/2, vektor sabotase T-67/T-68,
  T-69, T-76, T-80, fix17, fix18).
- **`--terima` nama tak dikenal = exit 2** (F-7, v1.4 fix12b): nama
  metrik yang salah ketik TIDAK LAGI diam-diam no-op — runner gagal
  keras sebelum membandingkan, supaya penerimaan yang dimaksud operator
  tidak terlewat tanpa penjelasan.
- **Timeout tahap ukur_versi bisa diatur lewat env** (T-80, v1.4
  fix16; fix17): `COMPARE_TIMEOUT_JUDGE_SELFTEST` (default 900 —
  naik dari 300 di fix17, karena `run_judge --self-test` dibunuh
  tepat 300 detik tiga kali saat mesin sibuk),
  `COMPARE_TIMEOUT_CI_SELFTEST` (1500 — naik dari 900 di fix17,
  karena tahap ci terukur 506 detik terpotong),
  `COMPARE_TIMEOUT_KALIBRASI` (300), `COMPARE_TIMEOUT_DIFF_TEST`
  (1500 — naik dari 900, karena tahap ini long pole dan pernah gagal
  di 900 detik saat mesin sibuk), `COMPARE_TIMEOUT_SELFTEST` (1500 —
  baru di fix17; mengatur run `compare --self-test` bersarang di
  kontrol T-67, default tetap 1500).
  Nilai env bukan angka / ≤ 0 memakai default. Tahap yang timeout
  ditandai eksplisit di laporan ("TIMEOUT tahap (beban mesin, bukan
  regresi)") supaya dibedakan dari regresi — termasuk timeout DI
  DALAM tahap (fix17: `ci_calibration` membunuh self-test bersarang)
  dan timeout run bersarang T-67 (fix17: pesan timeout eksplisit,
  bukan asersi telanjang). Wiring konstanta timeout modul dan detektor
  timeout-dalam diikat vektor permanen (fix18: M-1/M-2 EGM) — hardcode
  konstanta atau hapus detektor membuat self-test gagal.
- **Workdir baru untuk setiap perbandingan di self-test** (T-76, v1.4
  fix16): E2E 1 dan E2E 2 memakai workdir terpisah, dan alasan E2E 2
  harus menyebut penolakan non-harness — supaya E2E 2 tidak lolos
  diam-diam lewat tabrakan workdir ("sudah ada").

## Aturan operasi §17 (distilasi ronde 8 — Q7/Q8/T4b)

Aturan operasi agen, bukan rubrik judge. Detail lengkap di
`references/compaction-protocol.md`, `references/notification-policy.md`,
`references/blind-self-review.md`, dan rubrik §17.7–§17.9
(kompaksi §17.7, blind self-review §17.8, notifikasi dirujuk §17.9).

### Protokol kompaksi (Q7)

1. Ringkasan kompaksi TIDAK BOLEH menulis status, bukti, atau angka
   yang tidak ada di berkas — hanya boleh dikutip dari berkas.
2. Setelah kompaksi, baca ulang berkas kunci sebelum melanjutkan:
   `SKILL.md`, rubrik §terakhir, `CHANGELOG.md`, `runs/runs.jsonl`,
   `invariants.yaml`, dan berkas yang sedang dikerjakan (baca penuh,
   bukan dari ringkasan).
3. Bila ringkasan bertentangan dengan berkas, berkas yang menang —
   ringkasan diperbaiki, bukan berkas.

### Kebijakan notifikasi (Q8)

1. Notifikasi HANYA bila ada hasil yang bisa diverifikasi — bukan
   bila ada janji.
2. "Selesai" HANYA bila semua gerbang lolos (preflight, self-test,
   kalibrasi, EGM, judge Muse). "Hijau" HANYA bila ada log lengkap dengan
   tree SHA. "VALID" HANYA bila judge Muse mandiri menulis VALID.
3. Notifikasi yang salah HARUS dikoreksi dengan notifikasi koreksi.
4. WhatsApp: monitor + perintah saja, balasan cepat dan pendek.
   Email: hasil tugas / notifikasi (Gmail maintainer@example.com).

### Gerbang T4b — blind self-review (Q9, kerangka)

Sebelum paket dikirim ke judge, jalankan blind self-review atas
paketnya sendiri: agen menerima paket TANPA narasi — hanya diff +
kriteria penerimaan; satu lensa adversarial per run (kebenaran data,
keamanan, konsistensi, naturalness); tiap temuan wajib sertakan
skenario kegagalan. Hasil `LOLOS` / `BANGUN_ULANG` /
`TAMBAH_VERIFIKASI`: BANGUN_ULANG → paket dibuang, bangun ulang dari
awal; TAMBAH_VERIFIKASI → cap verdict ke UNCLEAR; LOLOS → lanjut.
`run_judge.py --self-review <berkas.json>` (packet_sha harus cocok
dengan sha paket; bila tidak cocok, gagal-KERAS — exit 3 stage=konfig,
tanpa verdict dan tanpa baris log; M-6 fix1).

### Integritas paket, klaim, disiplin, skor agen (§17.1–§17.6)

- Paket bersentinel: `build_packet.py --sentinels` + manifest
  (`packet_manifest.json`); judge menggemakan `GEMA_SENTINEL: ...`.
  Gema hilang/berurutan salah → exit 2 paket-korup. Manifest hilang/
  rusak/sha tidak cocok padahal spec meminta sentinel → exit 2
  paket-korup juga (gagal-keras, baris integritas, sentinel_expected
  None — M-2 fix1). Kutipan jarak edit ke substring baris ≤15%
  panjang kutipan (lantai 1 edit untuk kutipan pendek) →
  KORUPSI_TEMPELAN + sanggah mekanis (tanpa jawaban → exit 3
  menunggu-sanggah); COCOK bila verbatim substring. Baris log `kind:
  "integritas"`.
- Baterai: `preflight.py --battery battery.yaml --battery-log log.txt
  --tree-sha <sha>` (kontrak log + skema suite; canary negatif wajib
  GAGAL).
- Merge: `merge_gate.py pre/post` + `invariants.yaml` (CANVAS_BASE
  wajib; verifikasi pasca-merge gagal-keras).
- Klaim: `claim.py extract/double/check/rebut/list` +
  `runs/claims.jsonl` (entri ganda beda → TIDAK_COCOK; tree berubah →
  KEDALUWARSA; rebut atas tree lain → MINTA_BUKTI_VERSI).
- Disiplin: `preflight_agent.py` (D-KONOHA/D-TREE/D-IDEM/D-SUBAGENT/
  D-KLAIM/D-MERGE) → `run_judge.py --disiplin <berkas.json>`; keras ≥1
  → UNCLEAR; ringan ≥2 → UNCLEAR; ringan 1 → hanya dicatat.
- Skor agen (KERANGKA — ambang 0,80 / 20 klaim DITUNDA sampai ada
  riwayat klaim): `monitor.py --agent [--claims ...]`,
  `--agent-add` (cakupan wajib), `--agent-close` (ditulis EGM/parent,
  bukan agen pembuat klaim).
- §17 TIDAK boleh membuat verdict TIDAK VALID sendirian: kegagalan
  agen menilai dirinya paling jauh membatasi verdict ke UNCLEAR atau
  mewajibkan EGM.

## Kontrak verdict (apa yang harus dikembalikan judge)

- Judge TIDAK mengisi verdict. **Verdict diturunkan harness dari jumlah
  temuan pemblokir** (VALID jika dan hanya jika 0 pemblokir dalam format kanonik). Bila judge
  menulis verdict, kata itu dicatat sebagai `judge_verdict` dan diabaikan
  bila berbeda dengan verdict turunan (peringatan).
- Temuan bernomor (`T1`, `T2`, …) dengan tingkat: pemblokir / dokumen /
  minor. Tiap temuan: ID kriteria rubrik `[K-XXX-NN]`, ID bukti
  `[EV-NN, ...]`, kutipan verbatim `kutipan: "..."`, apa yang salah, bukti,
  dan perbaikan yang diminta. Temuan tanpa `bukti_ids` atau dengan ID tak
  dikenal = peringatan keras, wajib ditinjau manusia (temuan tetap
  dihitung ke verdict turunan).
- Putusan atas tiap konflik terbuka (tetap / berubah + alasan).
- Kutipan hash rubrik: `Rubrik: rubric_v1.2.yaml sha256 <hash>` — hash
  tidak cocok = verdict DITOLAK, ulangi dengan rubrik benar. Bila hash
  yang cocok disebut bersama hash yang tidak cocok, verdict tetap
  diterima tetapi muncul peringatan hash campuran (T-78, v1.4 fix16).
- Aturan negasi di `parse_verdict` (F-2, v1.4 fix12a; M-1, v1.4 fix29;
  fix29b; M-1, v1.4 fix30; M-1, v1.4 fix31): kata yang tepat didahului "bukan" TIDAK dihitung — "bukan
  pemblokir" bukan pemblokir, "bukan TIDAK VALID" bukan verdict —
  TETAPI "bukan" hanya menyeberangi tanda PEMBUNGKUS (kutip/kurung) +
  spasi/tab: "bukan: TIDAK VALID", "bukan — TIDAK VALID" TIDAK
  ternegasi. Pengikat kompon (fix29b): hyphen-minus "-" di antara dua
  karakter kata DILEWATI sebagai pengikat kompon — "bukan-VALID" tetap
  ternegasi, "TIDAK-VALID" tetap dikecualikan; "-" ber-spasi / em-dash
  / en-dash tetap pemisah dan memblokir (di luar situs verdict VALID). "tidak" BUKAN negator umum
  (bagian dari frasa "TIDAK VALID"), KECUALI di `_severity` untuk
  pemblokir/memblokir saja — dan di sana "tidak" hanya berlaku bila
  kata yang TEPAT sebelum target (spasi/tab saja): "tidak memblokir
  rilis" bukan pemblokir (T-79, v1.4 fix16), tetapi "tidak — pemblokir"
  tetap pemblokir. Di situs verdict (M-1, v1.4 fix30 + fix31) berlaku aturan terpisah: cek
  "bukan" MAUPUN kata_kecuali di sana memakai set lewati LAMA fix23 — "TIDAK — VALID"
  / "TIDAK: VALID" / "TIDAK (VALID)" tetap mengecualikan VALID dan
  "bukan — VALID" / "bukan: VALID" tetap ternegasi (→ UNCLEAR,
  fail-closed). Arah aman bergantung target: target severity mana pun (TIDAK VALID/pemblokir/dokumen/minor) → set sempit (pembungkus + spasi/tab), target VALID → set lebar (set lama fix23). Frasa verdict "TIDAK VALID" di judul temuan tetap
  ditangani benar.
- Biaya run (bila ada).
- Bila judge TIDAK BISA memverifikasi sesuatu (mis. tidak ada akses ke
  workspace, halaman sumber 403), ia harus MENYATAKANNYA — klaim yang
  tidak terverifikasi oleh judge harus diverifikasi ulang oleh agen
  perbaikan sebelum dipakai (pelajaran T1 v2.0.1: klaim JLPTsensei N5
  historis tidak terverifikasi).

Ini kontrak default (lama). Di bawah flag opt-in `--kanonis` judge
wajib pula mengakhiri dengan blok kanonis JUDGE-OUT/1 yang
dijelaskan di seksi `run_judge.py` di atas, dan aturan konjungsi di
sana yang memutuskan; tanpa flag tidak ada blok kanonis yang
diwajibkan atau dibaca.

`scripts/parse_verdict.py` mengurai teks verdict jadi JSON terstruktur dan
mencatat run ke `runs/runs.jsonl` — dengan verdict turunan, pemeriksaan
penomoran, bukti, kutipan, dan hash rubrik (lihat kontrak di atas; jalankan
dengan `--packet paket.txt --rubric references/rubric_v1.2.yaml` supaya
semua pemeriksaan aktif). Bila verdict tidak bisa diurai (mis. tidak ada
kata VALID/TIDAK VALID yang jelas) → `UNCLEAR`, manusia yang memeriksa —
jangan ditebak.

## Set kalibrasi (v1.2 — kerangka + batch pertama)

`calibration/cases/` berisi kasus kalibrasi (format YAML subset
`scripts/yaml_lite.py`: `case_id`, `base`, `class`, `patch`, `battery`,
`expect`, `notes`). `scripts/run_calibration.py` memvalidasi skema,
membangun satu paket per kasus (`--build-packets`), dan menghitung metrik
dari verdicts yang diberikan (`--verdicts verdicts.json`): escape rate,
false-blocker rate, ambang §10 rubrik. `run_calibration.py --verdicts`
selalu exit 0 bila berkas verdicts valid — kegagalan ambang §10 hanya
dicetak (GAGAL), tidak mengubah exit code; gerbang CI-nya adalah
`ci_calibration.py` (exit non-zero bila ada ambang yang gagal, lihat
§ CI kalibrasi). (Berkas verdicts hilang/rusak tetap exit 1 — itu galat
masukan, bukan hasil ambang.) Batch pertama: **17 kasus**
(pemblokir 12 — jenis 1/2/3 × 4; dokumen 2; bersih 2; injection 1) atas
snapshot bersih fiktif `jlpt-clean-2026-11` di `calibration/fixtures/`
(BUKAN salinan repo JLPT). Batch kedua menambah 83 kasus, dan v1.4
menambah 2 kasus konflik yang dapat diputuskan (CAL-101/102, T-10) →
total **102 kasus** (36 pemblokir, 10 dokumen, 10 minor, 10 batasan sah, 20
bersih, 10 konflik, 6 injection) dengan ambang escape 0/36,
false-blocker ≤10% (≤5 dari 50), dan abstain non-konflik 0 (T-10:
judge yang selalu menjawab TIDAK DAPAT DIPUTUSKAN tidak boleh lolos),
serta kelengkapan dinilai == total kasus (F-F2-1, v1.4 fix4: verdict
HILANG dihitung abstain dan menggagalkan ambang ini — run parsial
tidak boleh lolos).
Ambang §10 diukur pada HOLDOUT hanya
sejauh cakupan holdout ada: holdout berisi 28 kasus (8 pemblokir, 3
dokumen, 3 minor, 3 batasan sah, 6 bersih, 3 konflik, 2 injection),
jadi yang terukur langsung di holdout hanya escape total 0/8 dan
false-blocker atas pool 15 — angka 0/36 dan ≤5/50 adalah angka SET
PENUH (tuning + holdout), bukan holdout saja. Jenis kritis 1–3
(batch-1) seluruhnya tuning tanpa field jenis, jadi tidak ada metrik
escape per jenis di holdout untuk jenis 1–3, dan ambang ronde 2
("escape per jenis kritis 0, diukur di holdout") tidak bisa diukur apa
adanya pada set ini. (v1.3, perbaikan kalimat T-06 Opus — tidak ada
kasus holdout baru ditambahkan di rilis ini.) Paket kalibrasi batch-1 bersifat
deskriptif (patch sebagai teks); mutasi berkas bundle nyata adalah
pekerjaan lanjutan.

## Port Rust (v1.3)

Skrip-skrip mekanis di-port ke Rust sebagai satu biner `judge-harness`
(std-only, **tanpa dependensi** — SHA-256, parser JSON, parser YAML-subset,
dan MT19937 semuanya ditulis tangan; cache registry cargo di VM ini kosong,
jadi dependensi eksternal apa pun tidak bisa di-build offline, termasuk
`serde_json`). Python TETAP implementasi referensi; Rust adalah port yang
setara — keluarannya harus identik byte-per-byte, dan itu dibuktikan uji
diferensial, bukan diklaim.

**Build:** cargo ada di `~/.cargo/bin/cargo` (rustup stable, TIDAK ada di
PATH default — panggil dengan path absolut). Bangun DARI direktori crate
(jangan dari root skill — build dari direktori yang salah memakai biner
basi):

```sh
cd tools/judge-harness-rs
~/.cargo/bin/cargo build --release
# biner: tools/judge-harness-rs/target/release/judge-harness (1.762.160 byte)
```

**Pemakaian** (antarmuka + keluaran + exit code sama dengan Python):

```sh
judge-harness preflight input.json
judge-harness build-packet spec.json [-o paket.txt]
judge-harness parse-verdict verdict.txt --backend muse-subagent --model "Muse" \
    --project JLPT-Skills --version v2.0.1 --packet paket.txt \
    --rubric references/rubric_v1.2.yaml [--cost 1.46] [--no-log]
judge-harness score-calibration [--cases calibration/cases] \
    [--build-packets outdir] [--verdicts verdicts.json]
judge-harness judge-out <sha12> <nonce> < verdict.txt
```

**Tabel kesetaraan:**

| Perintah Rust | Skrip Python | Catatan |
|---|---|---|
| `preflight` | `scripts/preflight.py` | JSON `{checks, ok}` + exit 0/1 |
| `build-packet` | `scripts/build_packet.py` | Paket teks identik byte-per-byte; stderr `paket: N karakter, sha256 …` sama |
| `parse-verdict` | `scripts/parse_verdict.py` | JSON terstruktur + log `runs/runs.jsonl` (kecuali `--no-log`) |
| `score-calibration` | `scripts/run_calibration.py` | Metrik + ambang §10; `--build-packets` juga di-port |
| `judge-out` | `scripts/judge_out.py` | Cek blok kanonis JUDGE-OUT/1 (mode opt-in); grammar + vektor bersama yang sama |

**Uji diferensial** (`scripts/diff_test.py` — menjalankan Python DAN Rust
atas masukan yang sama, membandingkan stdout + stderr + exit code):

| Bagian | Pasang uji | IDENTIK |
|---|---|---|
| preflight | 35 (lolos, aritmetika salah, hash salah, total turun, skip naik, peta kosong, injection kuat, injection lemah, berkas hilang, note terisi, hitungan di luar i64 konsisten: 2^63, -(2^63)-1, 10^30, 10^1000, hitungan besar tidak konsisten, hitungan besar vs prev, hitungan besar sebagai string, float pecahan dalam-i64: 1.5, 1.9, xfail 0.9, prev 311.5, skip 2.5, -1.5, integral 312.0, bundle_files string/dict/string kosong/False, note 0, note [], note 5 dengan tes, change 5 dengan tes, note False, peta perubahan string kosong, peta perubahan dict kosong) | 35/35 |
| build-packet | 101 (paket kecil, bukti >600 karakter, konflik seed 42, int di luar i64 di 4 posisi daftar, int di luar i64 di bukti + peta perubahan, int di luar i64 di konflik, path trailing slash ditolak kedua sisi (sections, battery_file, rubrik), path direktori telanjang/nyata ditolak dengan frasa alasan yang sama di kedua sisi (8 bentuk telanjang x sections/battery_file + direktori nyata x2, lane N5d; paritas jalur aman symlink/dev-null/frasa ditolak dengan alasan yang sama di kedua sisi x32 + kontrol terima CRLF/symlink-induk-ke-repo/sentinel-asli x3, lane N5f; tabrakan sentinel asli U+10FFFE di isi berkas/nama rubrik/marker + pemotongan evidence per karakter logis terima x11 + tolak surrogate marker/evidence/context x3, lane N5h; frasa jamak+rentang surrogate lone berurutan + tolak terpisah/run-terpotong x4, lane N5l); penanda `[DARI-RINGKASAN]` di context (M-11 fix4); penanda di battery/evidence/irisan/questions; gerbang per-field ternormalisasi fix4: battery/battery_file/evidence/change_test_map ditolak, narasi/konflik terbuka lolos, varian lowercase/zero-width/fullwidth ditolak; fix5: heading `## KUTIPAN` hilang, battery string/elemen int/null/bool ditolak kedua sisi) | 101/101 |
| raw-json | 25 (literal mentah di `context`: 01, 00, +1, -01, 1., -.5, +.5, 00.5, 01.5, 1.e5 ditolak; -Infinity diterima; kontrol terima: 0, 0.5, 1e+5, 1e-5, Infinity, NaN, 1e999, 5e-324; kontrol tolak: .1, 1e, 0x1, -NaN, +Infinity, 1_000) | 25/25 |
| parse-verdict | 68 (VALID bersih, VALID + pemblokir, hash rubrik salah, temuan indentasi, jebakan hash paket, TIDAK VALID tanpa pemblokir, penomoran lompat, bukti tak dikenal, konflik diputuskan, tahun 4 digit bukan penomoran, prosa bernomor, bullet + tebal label, label tanpa titik dua, nomor + titik dua lanjutan, lintas baris, label tanpa pemisah, nomor + frasa + em-dash + teks, nomor + frasa + titik dua + teks, label + em-dash + TDD, nomor + frasa tanpa pemisah, label + em-dash + frasa + teks, TDD sendiri, TDD di daftar tanpa konteks, TDD di daftar dengan titik dua, TIDAK VALIDASI bukan verdict, bukan pemblokir, bukan TIDAK VALID, pemblokiran bukan pemblokir, negasi + verdict asli, hash salah dulu lalu benar, catatan bukan konflik, catatan NBSP bukan konflik, rubrik list bukan dict, rubrik sarang dalam ditolak, hash campuran benar dulu, tidak memblokir bukan pemblokir, pemblokir TIDAK VALID tetap pemblokir, bukan kutip ganda TIDAK VALID, bukan kutip tunggal TIDAK VALID, bukan kurung TIDAK VALID, bukan titik dua TIDAK VALID, bukan kutip tipografis ganda TIDAK VALID, bukan kutip tipografis tunggal TIDAK VALID, kutip tanpa bukan tetap TIDAK VALID, titik bukan batas kalimat, bukan em-dash TIDAK VALID, bukan en-dash TIDAK VALID, bukan hyphen TIDAK VALID, bukan-VALID kompon, bukan em-dash pemblokir, bukan-pemblokir kompon, TIDAK-VALID kompon, repro Opus M-1, kontrol UNCLEAR M-1, TIDAK em-dash VALID, TIDAK en-dash VALID, TIDAK hyphen VALID, TIDAK em-dash-tanpa-spasi VALID, TIDAK titik-dua VALID, TIDAK koma VALID, TIDAK kurung VALID, TIDAK titik-koma VALID, bukan em-dash VALID, bukan titik-dua VALID, bukan koma VALID, bukan titik-koma VALID, bukan en-dash VALID, bukan hyphen VALID) | 68/68 |
| score-calibration | 14 (verdicts sempurna 102 kasus + 13 adversarial: injection dilewatkan, injection blocker salah, dokumen kriteria salah, dokumen dengan blocker, konflik diputuskan, konflik holdout diputuskan, false-blocker 6, konflik TDD + blocker, konflik holdout TDD + blocker, abstain UNCLEAR 40, verdict hilang 40, verdict hilang konflik saja, verdict hilang semua) | 14/14 |
| build-packets | 2 (102 paket Python vs Rust, byte-identik; peta-paket.json identik, di direktori saudara) | 2/2 |
| **Total** | **245** | **245/245** |

Cermin `judge-out` tidak masuk tabel `diff_test.py` di atas; bukti
paritasnya adalah berkas vektor bersama plus self-test kanonis,
bukan hitungan diff-test.

Baris "flag tidak dikenal" (1, hanya Rust: `--log` pada `preflight` →
exit 2, bukan ditelan diam-diam) dilaporkan TERPISAH di akhir
`diff_test.py` dan tetap menggagalkan suite bila gagal — TIDAK masuk
hitungan "N/N IDENTIK" (hitungan itu hanya untuk perbandingan Python vs
Rust; T-12, v1.4).

Verifikasi tambahan di luar `diff_test.py`: `parse-verdict` dengan logging: stdout identik dan
baris log identik modulo `ts` (diuji di salinan /tmp agar `runs.jsonl`
kanvas tetap 2 baris); kelima self-test Python tetap lolos.

**Kecepatan** (median 5x per run, waktu end-to-end termasuk startup proses,
VM ini; angka Python didominasi startup interpreter — yang diukur adalah
waktu CLI nyata, bukan waktu komputasi murni). Tabel di bawah DISALIN
VERBATIM dari `references/bench/v14-bench.json` (T-18, v1.4; T-42, v1.4
fix2) — satu run, 29 Nov 2026 23:07 WIB (`generated_at`
2026-11-29T16:07:53.741303+00:00 — format offset, apa adanya dari JSON;
kode memakai `datetime.now(timezone.utc).astimezone().isoformat()` yang
selalu memberi offset, tidak pernah `Z`). JANGAN mengetik angka benchmark
dari ingatan dan JANGAN mencampur angka lintas run: rentang lama
(preflight 12,7–70,6x; build-packet 50,3–68,1x) DICABUT karena mencampur
berbagai run dan saling bertentangan. Untuk memperbarui tabel: jalankan
`diff_test.py --bench-only --bench-json <berkas>` lalu salin angkanya
beserta tanggal run — atau jalankan suite penuh dengan `--bench-json`
(perintah tercatat apa adanya di field `perintah` JSON).

| Subcommand | Python | Rust | Rasio |
|---|---|---|---|
| preflight (1 paket) | 113,1 ms | 1,7 ms | 67,2x |
| build-packet (1 spec) | 109,3 ms | 1,7 ms | 64,0x |
| score-calibration (102 kasus) | 177,2 ms | 8,6 ms | 20,6x |

Target ≥5x pada score-calibration TERCAPAI (20,6x pada run ini, 102
kasus). Angka Python bervariasi antar run karena didominasi startup
interpreter — rasio satu run bukan janji mutlak.

**Perbedaan perilaku yang diketahui (terdokumentasi, bukan disembunyikan):**
- `conflict_seed` string/bytes tidak didukung (Python memakai
  `int.from_bytes(a + sha512(a))`); seed int dan float integral didukung.
- `\d` pada pola temuan/kriteria/bukti memakai digit ASCII saja (Python
  `\d` Unicode) — tidak relevan untuk teks verdict ASCII.
- Jalur yang di Python crash (traceback, exit 1, tanpa JSON) di Rust
  menjadi galat bersih ke stderr dengan exit 1 yang sama (tanpa JSON di
  stdout) — hasil keluarannya sama.
- Stempel `ts` di log dibaca dari offset lokal `/etc/localtime` (parser
  TZif minimal); di VM ini UTC (+00:00).
- `--self-test` per skrip tidak di-port (verifikasi port adalah
  `diff_test.py`); `run_judge`/`monitor`/`ci_calibration` belum di-port
  (menyusul di C2 — Rust jadi jalur utama, Python tetap referensi uji
  diferensial).

## Run log

Contoh catatan historis (field telemetri opsional). Setiap run tercatat di `runs/runs.jsonl`, satu baris per run:

```json
{"ts": "2026-11-29T06:33:00+07:00", "project": "JLPT-Skills",
 "version": "v2.0.1", "backend": "muse-subagent", "model": "Muse",
 "packet_sha256": "...", "packet_chars": 9478,
 "rubric_sha256": "...",
 "verdict": "TIDAK VALID", "judge_verdict": "TIDAK VALID",
 "findings": ["T1", "T2", "T3", "T4"],
 "cost": 1.46, "cost_unit": null}
```

Log ini adalah jejak audit gerbang T5: verdict apa pun bisa ditelusur ke
paket persisnya (lewat hash) dan biayanya.

**Field tambahan sejak v1.2/v1.3** (semua aditif — baris lama tanpa field
ini tetap valid): `warnings`, `warnings_count` (v1.2); `run_id` (uuid
pendek, v1.3); `severity_counts` = `{"pemblokir": n, "dokumen": n,
"minor": n, "tidak-diketahui": n}` (v1.3 — dipakai `monitor.py` untuk
skor tren); `kind` (`"run"` default, `"preflight-fail"` untuk TIDAK
VALID otomatis dari preflight yang gagal, `"n3-summary"` untuk baris
ringkasan N=3 — lihat `run_judge.py`); `n3_group` (id grup N=3, null
untuk run tunggal); `preflight` (`{"ok": bool, "skipped": bool}`);
`verdict_file` (jalur berkas verdict yang diurai, bila ada); empat field
Konoha (v1.3 — dicatat di tiap baris run, termasuk baris
`"preflight-fail"` dan ringkasan `"n3-summary"`):
`konoha_today_calls`, `konoha_today_tokens` (snapshot Konoha hari itu),
`konoha_calls_delta` (kenaikan panggilan selama run ini),
`konoha_error` (pesan galat bila snapshot gagal, `null` bila berhasil;
bila snapshot gagal, ketiga field angka ikut `null`). Di bawah
`--kanonis` tiap baris run juga membawa `kanonis` (`verdict`,
`rejected`, `status`, `violations`, `gabung_verdict`); baris tanpa
flag tidak punya field itu.

**Baris ringkasan N=3** (`kind: "n3-summary"`): satu baris per grup N=3
dengan `run_ids` (ketiga run id), `agreement` (kesepakatan verdict +
pemblokir per klaster), `targeted` (hasil tiap verifikasi tertarget),
`fiktif_dibuang` (rujukan fiktif yang dibuang mekanis), dan verdict
akhir. Baris ini TIDAK mengubah baris per-run.

**Override manusia** dicatat terpisah di `runs/overrides.jsonl` (lihat
`monitor.py --override`) — TIDAK PERNAH mengubah `runs.jsonl`.

## Batas jujur

- Judge tidak bisa memverifikasi angka baterai bila ia tidak punya akses
  ke workspace/pohon kerja — ia menerima angka itu sebagai hasil run
  kita dan memverifikasi silang terhadap sumber eksternal + konsistensi
  internal. Itu ditulis di paket, bukan disembunyikan.
- Harness ini tidak menilai — ia mengantar penilaian. Kualitas verdict
  tetap tergantung judge (model) + kualitas paket.
- Parser kanonis JUDGE-OUT/1 hanya opt-in (`--kanonis`). Ia belum
  menggantikan parser lama, belum ada benchmark paired atau angka
  kepatuhan set bersih untuknya, dan residualnya yang diketahui
  (veto VALID token persis, PEMBLOKIR berlokus tak terbukti
  menghasilkan UNCLEAR di wiring runner, sidecar nonce yang bisa
  dipakai ulang) terdaftar di seksinya di atas — jangan
  menggambarkannya sebagai default atau sebagai terbukti lebih
  unggul.
- Backend eksternal historis memakan kredit eksternal (biaya per run dicatat; ronde
  v2.0.1: 1,46 kredit). Backend gratis (EGM lokal) TIDAK BOLEH
  dipaksakan jadi T5 — EGM sudah punya peran sendiri (T3); menumpuk dua
  peran pada satu gerbang merusak independensi hutan.
