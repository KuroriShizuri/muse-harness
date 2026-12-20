# Gerbang review bertanda tangan (review gate)

`scripts/review_gate.py` (stdlib Python 3.10+, tanpa dependensi):
manifest review JSON yang terikat konteks dan ditandatangani
HMAC-SHA256, plus perintah `verify` fail-closed untuk lokal/CI.
Self-test: **219 pemeriksaan** (`python3 scripts/review_gate.py
--self-test`), terdaftar di `SCRIPTS_SELF_TEST`
`scripts/ci_calibration.py`.

## Masalah yang diselesaikan — dan yang tidak

Tanpa ikatan, hasil review mudah basi atau dipalsukan tanpa
terdeteksi: PASS untuk commit lama dipakai ulang sesudah head
berubah, rubrik/model berganti diam-diam, atau status diubah dari
BLOCKER menjadi PASS di berkas. Manifest ini mengikat satu vonis
ke satu konteks persis dan membuat perubahan isi terdeteksi.

Yang **tidak** dibuktikan manifest ini: bahwa review benar-benar
independen atau berkualitas. HMAC bersifat simetris — siapa pun
yang memegang kunci bisa membuat manifest PASS yang sah. Jadi
kunci hanya boleh dipegang layanan reviewer / secret CI tepercaya,
**bukan** penulis PR; bila penulis PR memegang kunci, gerbang ini
hanya bukti integritas + audit, bukan bukti review independen.
`model_snapshot_id`, `findings`, dan agregat canary adalah klaim
penandatangan, bukan atestasi penyedia model.

## Manifest

| Field | Isi |
|---|---|
| `schema` | `review-gate/1` |
| `head_sha`, `base_sha` | commit yang direview dan basisnya (40 atau 64 hex) |
| `rubric_sha256` | sha256 berkas rubrik (64 hex) |
| `model_snapshot_id` | id snapshot model reviewer (string bebas, wajib diisi) |
| `status` | `PASS` / `BLOCKER` / `SERVICE_UNAVAILABLE` |
| `findings` | list `{id, severity, resolved, summary}`; severity `blocker`/`major`/`minor`/`info` |
| `canary` | agregat `{total, passed, failed}`, `passed+failed=total` |
| `created_at` | timestamp ISO-8601 berzona waktu |
| `signature_alg`, `signature` | `HMAC-SHA256`, hex 64 |

Tanda tangan dihitung atas JSON kanonis (kunci terurut, separator
rapat, UTF-8) dari seluruh field kecuali `signature`. Memformat
ulang atau mengurutkan kunci berkas tidak membatalkan tanda
tangan; mengubah isi apa pun membatalkannya. Field tak dikenal
ditolak, jadi tidak ada ruang menyelundupkan field tak
bertanda tangan.

Kunci tidak pernah hardcode. Sumber, berurutan:
`--key-file` > env `REVIEW_GATE_HMAC_KEY_FILE` > env
`REVIEW_GATE_HMAC_KEY`. Sumber terpilih yang kosong (`--key-file
""`, env terpasang tetapi `""`) ditolak exit 2 — konfigurasi
kosong eksplisit tidak jatuh diam-diam ke sumber berikutnya, dan
konfigurasi kunci break-glass kosong tidak downgrade ke kunci
utama (kunci utama hanya dipakai bila tidak ada konfigurasi
break-glass sama sekali). Aturan kosong yang sama berlaku untuk
`--findings-file`, `--break-glass-manifest`, `--audit-out`,
`--out`, `--manifest`, `--created-at`, dan `--timestamp`.
Minimal 16 byte; pakai 32 byte acak atau
lebih (mis. `openssl rand -hex 32` di secret store, bukan di repo).
Berkas kunci dibaca apa adanya kecuali newline di akhir (kunci
biner non-UTF-8 dari berkas sah); kunci dari env wajib UTF-8 sah —
env bukan UTF-8 adalah konfigurasi rusak (exit 2, audit tetap
tercetak). Rotasi kunci membatalkan manifest lama (tidak ada field
id kunci — manifest lama harus dibuat ulang; ini celah yang
diketahui).

Semua masukan berkas (manifest, manifest break-glass, findings,
berkas kunci) wajib **berkas reguler** dan dibaca dengan cap
ukuran: path sistem (`/dev`, `/proc`, `/sys`) ditolak secara
leksikal tanpa disentuh, lalu stat dulu — FIFO/device/socket/
direktori ditolak exit 2 tanpa dibuka (membuka FIFO menggantung
menunggu penulis) — lalu dibuka `O_NONBLOCK`, di-`fstat` ulang
(lomba tukar berkas), dan dibaca streaming berhenti di cap+1
byte. Cap: JSON 1 MiB, berkas/env kunci 64 KiB, `--findings-json`
1 MiB. Melebihi cap atau bukan reguler = exit 2. Symlink masukan
ke berkas reguler sah; symlink ke FIFO ditolak.

## Perintah

```bash
# Layanan reviewer sesudah review selesai:
python3 scripts/review_gate.py create --out review.json \
  --head-sha "$HEAD_SHA" --base-sha "$BASE_SHA" \
  --rubric-sha256 "$(sha256sum references/rubric_v1.2.yaml | cut -d' ' -f1)" \
  --model-snapshot-id "<snapshot model reviewer>" \
  --status PASS --findings-file findings.json \
  --canary-total 3 --canary-passed 3 --canary-failed 0

# CI / lokal sebelum merge (head/base dari konteks PR, bukan dari manifest):
python3 scripts/review_gate.py verify review.json \
  --head-sha "$HEAD_SHA" --base-sha "$BASE_SHA" \
  --rubric-sha256 "$RUBRIC_SHA256" \
  --model-snapshot-id "<snapshot yang diharapkan>" \
  --audit-out review-audit.json
```

`create` hanya memeriksa skema lalu menandatangani — termasuk
kombinasi tak konsisten seperti PASS dengan finding blocker
terbuka. Konsistensi ditegakkan `verify`, bukan dipercaya dari
penandatangan (pertahanan berlapis).

`verify` mewajibkan `--head-sha`, `--base-sha`, `--rubric-sha256`,
dan `--model-snapshot-id` — keempat ikatan konteks tidak bisa
dilewati dengan menghilangkan argumen. Umur manifest maksimum
**default 7 hari**; `--max-age-seconds N` mengubahnya secara
eksplisit (1 detik s.d. 10 tahun) dan tidak ada mode tanpa batas
umur — manifest replay sangat lama (mis. `created_at` 1970)
ditolak exit 1. Singkatan opsi (`--head` untuk `--head-sha`) dan
argumen duplikat ditolak: nilai terakhir tidak menang diam-diam.
`verify` selalu mencetak audit JSON ke stdout (keputusan, alasan,
status, head/base, batas umur efektif, break-glass), termasuk
pada masukan rusak kelas 2 **dan pada kesalahan parse argumen**
(argumen wajib hilang, tak dikenal, tipe salah, singkatan,
duplikat) — parser kustom mengubah kesalahan argparse menjadi
audit `BLOCKED` exit 2, bukan usage stderr tanpa audit; pada
kesalahan parse audit hanya ke stdout karena `--audit-out`
sendiri belum tervalidasi. Audit juga ditulis ke `--audit-out`
bila diminta dan argumen sah. Audit yang gagal ditulis membuat
hasil lolos menjadi gagal (fail-closed), tetapi tidak mengubah
kode gagal yang sudah ada (2 tetap 2, 1 tetap 1).

Keluaran (`--audit-out`, `--out` pada `create`/
`create-break-glass`) tidak boleh menimpa berkas arbitrer atau
spesial. Yang diizinkan hanya path yang belum ada, berkas reguler
kosong, atau keluaran sejenis sebelumnya (JSON dengan `schema`
sama — rerun CI menimpa audit/manifest lamanya sendiri). Ditolak
exit 2 tanpa diubah: target ada yang bukan reguler (FIFO/device/
socket/direktori), symlink keluaran (termasuk ke berkas reguler
atau audit lama), berkas executable/skrip, skrip `review_gate.py`
sendiri (termasuk hardlink), berkas kritis repo (`SKILL.md`,
`README.md`, `CHANGELOG.md`, `invariants.yaml`,
`references/review-gate.md`, skrip di direktori yang sama, dll.),
path di dalam `.git`, path sistem (`/dev`, `/proc`, `/sys`,
termasuk lewat symlink direktori induk), berkas masukan yang
diaudit (manifest/break-glass/kunci/findings, termasuk hardlink),
dan berkas reguler lain apa pun yang isinya bukan keluaran
sejenis. `--self-test` tidak boleh digabung sub-perintah apa pun
(kombinasi = exit 2, dengan audit bila perintahnya `verify`).

### Kode keluar verify

| Kode | Arti |
|---|---|
| 0 | Lolos: PASS sah, atau `SERVICE_UNAVAILABLE` + manifest break-glass bertanda tangan sah + `--audit-out` persisten berhasil ditulis |
| 1 | Gerbang gagal: manifest hilang, JSON rusak/tidak ter-parse, tanda tangan hilang/salah, isi ditamper, head/base basi, rubric/model tidak cocok, `created_at` masa depan / umur melebihi batas (default 7 hari atau `--max-age-seconds` eksplisit), status `BLOCKER`, finding blocker belum selesai, canary gagal, PASS tanpa canary (`total` 0), `SERVICE_UNAVAILABLE` tanpa manifest break-glass sah atau tanpa `--audit-out`, break-glass tidak sah (termasuk timestamp masa depan / mendahului manifest review mis. 1970) |
| 2 | Masukan rusak skema/pemakaian, tanpa traceback dan audit tetap tercetak: kunci JSON duplikat (termasuk bersarang), tipe salah (termasuk bool/float untuk integer canary), format sha salah, field hilang/tak dikenal, enum salah, kunci HMAC tidak tersedia/terlalu pendek, konfigurasi kunci/path kosong eksplisit, surrogate lone, nesting JSON > 100 tingkat, integer > 18 digit / canary di atas batas / float tak hingga, env kunci bukan UTF-8, masukan melebihi cap ukuran, masukan/keluaran bukan berkas reguler (FIFO/device/socket/direktori/symlink keluaran), `--audit-out`/`--out` menimpa berkas arbitrer/kritis/masukan, kesalahan parse argumen (wajib hilang/tak dikenal/tipe salah/singkatan/duplikat), `--self-test` digabung sub-perintah, path tidak sah (mis. memuat NUL, path sistem) |

Pembeda 1 vs 2 disengaja: berkas hilang/tidak ter-parse adalah
kegagalan gerbang (1); JSON ter-parse tetapi skemanya salah adalah
masukan rusak (2). Pemeriksaan skema berjalan sebelum tanda
tangan, jadi manifest bertipe salah keluar 2 walaupun tanda
tangannya juga tidak akan cocok. Keduanya bukan-nol: tidak ada
jalur lolos untuk masukan rusak.

Kebijakan isi (heuristik lokal, **bukan** standar paper): finding
`blocker` belum selesai memblokir apa pun statusnya; `major`/
`minor`/`info` belum selesai tidak memblokir; canary gagal
memblokir; PASS wajib punya canary `total >= 1` (PASS vakum
ditolak), sedangkan `SERVICE_UNAVAILABLE` boleh `total` 0 karena
layanan bisa mati sebelum canary jalan. Ambang-ambang ini pilihan
kebijakan repo ini, bukan turunan literatur — ubah dengan sadar,
bukan karena dianggap baku.

## Break-glass

`SERVICE_UNAVAILABLE` hanya lolos dengan manifest break-glass
terpisah bertanda tangan **dan** `--audit-out` persisten yang
berhasil ditulis. Tidak ada bentuk argumen actor/reason: actor
yang dinyatakan sendiri oleh pemanggil `verify` bukan bukti
otorisasi maintainer, jadi `--break-glass-actor` /
`--break-glass-reason` tidak ada (argumen tak dikenal = exit 2).

`create-break-glass --manifest review.json --actor ... --reason
...` menolak manifest yang tanda tangannya tidak sah atau
statusnya bukan `SERVICE_UNAVAILABLE`. Manifest break-glass
memuat actor + reason + timestamp dan terikat `head_sha` +
`base_sha` + digest manifest review (sha256 bentuk kanonis
termasuk tanda tangan), jadi tidak bisa dipakai ulang untuk PR
atau manifest lain. Verifikasi:
`verify ... --break-glass-manifest break-glass.json --audit-out
audit.json`. Tanpa `--audit-out`, jalur break-glass ditolak
(exit 1, keputusan `BLOCKED`, `used: false`) — stdout saja bukan
bukti persisten. Kunci break-glass terpisah dianjurkan
(`--break-glass-key-file` > env
`REVIEW_GATE_BREAK_GLASS_HMAC_KEY_FILE` > env
`REVIEW_GATE_BREAK_GLASS_HMAC_KEY`); hanya tanpa konfigurasi
break-glass sama sekali kunci utama dipakai — konfigurasi kosong
ditolak, tidak downgrade diam-diam.
Timestamp break-glass tidak boleh di masa depan (melebihi
toleransi jam 300 detik) dan tidak boleh mendahului `created_at`
manifest review melebihi toleransi yang sama (timestamp 1970
ditolak): break-glass tidak bisa diterbitkan sebelum review yang
diloloskannya. Kedua cek ditegakkan `create-break-glass` (exit 2)
dan `verify` (exit 1) untuk manifest buatan manual.

Break-glass **tidak pernah** meloloskan: status `BLOCKER`,
finding blocker belum selesai, canary gagal, manifest
tamper/basi/rusak skema, atau break-glass yang sendiri tidak sah
(tanda tangan salah, ikatan head/base/digest berbeda, timestamp
tidak waras). Break-glass yang diberikan selalu divalidasi apa pun
status manifestnya — masukan eksplisit yang rusak tidak diabaikan
diam-diam; pada PASS sah ia dicatat di audit dengan `used: false`
dan `--audit-out` tidak wajib karena tidak ada override yang
terjadi.

## Desain lokal / CI

- **Lokal:** reviewer (manusia atau layanan) menjalankan `create`
  dengan kunci di berkas di luar repo; sebelum merge, `verify`
  dengan head/base dari git saat itu. Manifest bisa disimpan
  sebagai artefak PR, bukan di-commit ke branch yang direview
  (meng-commit manifest mengubah head dan membasikannya sendiri).
- **CI:** job verify mengambil head/base dari konteks event PR
  (bukan dari manifest — manifest yang menentukan head-nya sendiri
  tidak membuktikan apa-apa), rubric sha dari berkas rubrik di
  base, model snapshot yang diharapkan dari konfigurasi reviewer
  tepercaya (bukan dari manifest), dan kunci dari secret. Untuk
  jalur break-glass, `--audit-out` wajib dan berkas auditnya
  disimpan sebagai artefak job. Hati-hati: secret tidak tersedia
  untuk workflow PR dari fork, dan menjalankan kode PR dengan
  secret (`pull_request_target` yang checkout head PR) adalah pola
  berbahaya — job verify hanya menjalankan skrip gerbang dari
  base/branch tepercaya atas manifest sebagai data, tidak pernah
  mengeksekusi kode dari head PR. Bila kunci tidak tersedia di
  konteks itu, verify keluar 2 (fail-closed), bukan lolos.
- Umur manifest: ikatan head/base adalah cek kebasian utama,
  ditambah umur maksimum default 7 hari (`--max-age-seconds`
  untuk mengubahnya secara eksplisit; tidak ada mode tanpa
  batas, jadi artefak manifest lama tidak bisa di-replay
  diam-diam).

## Ruleset GitHub: repo ini TIDAK memasangnya

Dokumen dan skrip ini **tidak** memasang ruleset atau branch
protection apa pun, dan tidak mengubah workflow CI. Gerbang ini
baru mengikat merge bila owner memasangnya sendiri. Langkah
opsional owner:

1. Tambahkan job CI tepercaya yang menjalankan `verify` (di atas)
   dan jadikan status check wajib lewat ruleset untuk branch
   utama, beserta syarat pull request.
2. Simpan kunci HMAC sebagai secret yang hanya bisa diakses job
   reviewer/verify tepercaya; kunci break-glass terpisah hanya
   untuk maintainer.
3. Untuk jalan darurat maintainer, daftarkan tim maintainer
   sebagai bypass actor pada ruleset dengan mode `pull_request`
   (hanya bisa bypass lewat PR) atau `always`. Bypass lewat mode
   `always`/`pull_request` tercatat di audit log GitHub, sedangkan
   aktor `exempt` dikecualikan dari aturan dan bypass-nya tidak
   tercatat dengan cara yang sama — untuk akuntabilitas
   break-glass, hindari `exempt` dan pakai `pull_request`.
   Bypass ruleset GitHub dan break-glass manifest adalah dua
   lapis berbeda: yang pertama melewati aturan platform, yang
   kedua melewati status `SERVICE_UNAVAILABLE` di gerbang ini;
   idealnya keduanya tercatat (audit log GitHub + audit JSON).

## Celah yang diketahui

- HMAC simetris: pemegang kunci bisa memalsukan PASS (lihat atas).
  Tanda tangan asimetris (kunci privat reviewer, kunci publik di
  CI) lebih kuat tetapi di luar stdlib murni.
- Tidak ada id kunci / daftar pencabutan: rotasi membatalkan semua
  manifest lama sekaligus.
- `created_at` dan timestamp break-glass dipercaya dari jam
  penandatangan; verify menolak masa depan > 300 detik, timestamp
  break-glass yang mendahului manifest review, dan umur melebihi
  batas (default 7 hari; pemanggil bisa memperpanjangnya secara
  eksplisit sampai 10 tahun, jadi kebijakan umur tetap keputusan
  pemanggil tepercaya).
- Cek target keluaran dan bacaan reguler adalah cek sesaat
  (stat/lstat + fstat + cek ulang sebelum rename), bukan kunci:
  penyerang lokal yang bisa menukar direktori induk di jendela
  sempit antara cek dan rename masih bisa mengarahkan tulisan —
  rename sendiri tidak pernah menulis menembus symlink/hardlink
  target. Direktori keluaran tetap harus tepercaya.
- Agregat canary tanpa bukti per-canary; findings tanpa bukti
  terlampir. Keduanya klaim penandatangan.
- Actor break-glass adalah klaim pemegang kunci break-glass;
  tanpa kunci terpisah, pemegang kunci utama bisa menerbitkan
  break-glass sendiri (audit persisten tetap wajib).
