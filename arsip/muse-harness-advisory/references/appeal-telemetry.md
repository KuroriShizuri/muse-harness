# Telemetri banding metadata-saja (appeal telemetry)

`scripts/appeal_telemetry.py` (stdlib Python 3.10+): event banding
atas temuan judge yang hanya membawa metadata terstruktur, plus
agregasi laju overturn per kriteria. Self-test: **120 pemeriksaan**
(`python3 scripts/appeal_telemetry.py --self-test`), terdaftar di
`SCRIPTS_SELF_TEST` `scripts/ci_calibration.py`.

## Skema event

Field persis (tidak lebih, tidak kurang): `schema`
(`appeal-telemetry/1`), `manifest_id_hash` (sha256 64 hex — id
mentah ditolak), `criterion_id` (`K-XXX-NN`/`K-XXX-YYY-NN`, segmen tengah wajib dari allowlist domain kriteria `CRITERION_SEGMENTS`, ekor persis dua digit),
`severity` (`blocker/major/minor/info`), `confidence` (0..1,
maksimal 3 desimal), `locus_verified` (bool), `overturned`
(bool), `override_reason` (wajib salah satu `FALSE_LOCUS`,
`INTENTIONAL_PATTERN`, `AMBIGUOUS_SPEC`, `STALE_RULE` bila
overturn; wajib `null` bila tidak), dan `ast_summary`
{`language`, `node_type`, `span_len`, `file_role`} yang semuanya
enum tertutup kecuali `span_len` (int 1..100000).

## Penolakan fail-closed

Validasi menolak — bukan membersihkan diam-diam — field tak
dikenal (`code`, `path`, `note`, identifier di dalam
`ast_summary`), string berbentuk path/kode/literal berkutip/
email/teks bebas, identifier camelCase sebagai `criterion_id`, `criterion_id`
berbentuk PII (`JOHN-DOE-19800101`, `K-JOHN-DOE-01`, nomor
telepon, ekor tanggal 8 digit) atau segmen di luar allowlist,
angka bool/`NaN`/di luar rentang, alasan inkonsisten dengan
`overturned`, kunci JSON duplikat, baris kegedean, dan event
duplikat `(manifest_id_hash, criterion_id)` (replay event yang
sama tidak boleh mengencerkan laju overturn). Satu baris rusak
menolak seluruh berkas; tidak ada agregasi parsial.

## Agregasi

`aggregate` (skema keluaran `appeal-telemetry-aggregate/1.1`)
melaporkan per `criterion_id`: n, jumlah overturn, laju titik,
interval Wilson 95%, `flagged` bila laju titik > 5% (tepat 5%
tidak terflag), `flag_strong` bila batas bawah Wilson juga
> 5%, dan `low_n` bila n < 20. Kriteria n<10 atau hitungan
overturn/sisanya 1-4 disupresi (`suppressed_small_cell`),
total dan alasan global ikut disupresi bila ada sel
tersupresi (anti-differencing), dan
`n_suppressed_flag_unknown` menyatakan berapa kriteria yang
status flag-nya tidak diketahui. Urutan deterministik.
`wilson_interval(k, n)` di-cap `n <= MAX_EVENTS` (1.000.000,
cap yang sama dengan agregasi) — integer raksasa ditolak
`TelemetryError`, bukan `OverflowError`. `aggregate` wajib
list/tuple event (`None`/dict/string ditolak rapi, bukan
agregasi kosong diam-diam).

## Caveat jujur

- Metadata tetap bisa berkorelasi: `span_len` + `node_type` +
  hash manifest adalah sidik jari lemah, bukan anonimitas
  kriptografis. Hash tanpa garam atas id yang bisa ditebak dapat
  dibalik dengan kamus; pemanggil yang butuh itu wajib memakai
  HMAC ber-kunci rahasia sebagai `manifest_id_hash`.
- Flag > 5% adalah pemicu investigasi kriteria, bukan vonis:
  pada n kecil laju titik berisik (lihat `low_n` dan Wilson),
  dan banding yang tidak diajukan tidak terhitung — laju
  overturn mengukur banding yang masuk, bukan semua kesalahan.
- Enum tertutup berarti bahasa/node/role baru wajib perubahan
  skema eksplisit; `other` menampung sisanya dengan kehilangan
  resolusi yang disadari. Sama untuk segmen `criterion_id`:
  domain kriteria baru wajib ditambah ke allowlist secara
  eksplisit — itu harga menutup kanal PII nama/tanggal/telepon.

## Skema v2 (denominator eligible; abstain di luar)

Audit bias seleksi membuktikan metrik v1 bergerak 2,70%-85,45%
pada kualitas judge yang sama hanya karena siapa yang appeal —
v1 sah hanya sebagai "overturn di antara appeal". Skema
`appeal-telemetry/2` mencatat satu event per **temuan**
(termasuk non-appeal) dengan field tambahan: `appealed`,
`adjudicator_independent`, `appeal_friction_bucket`, audit acak
non-appeal (`audit_selected`, `audit_probability` >= 0,05
tercatat untuk **semua** non-appeal agar desain dapat diaudit,
`audit_false_blocker`), dan `post_override_outcome`
(`NONE_OBSERVED/DEFECT_ESCAPED/REVERTED/INCIDENT/UNKNOWN`)
terpisah dari keputusan overturn. Anti-fingerprint:
`confidence_bucket` dan `span_bucket` menggantikan nilai
presisi, `finding_id_hmac` wajib `hash_scheme =
HMAC_SHA256_SALTED` + `salt_epoch` (rotasi garam), dan tidak
ada id manifest bersama untuk linkage lintas temuan. Campuran
v1/v2 dan campuran `salt_epoch` dalam satu agregasi ditolak;
duplikat `finding_id_hmac` ditolak.

Agregasi v2 per kriteria (dan overall terstratifikasi):
propensity appeal dari denominator, cek positivity
(0,05-0,95 selaras cap bobot; strata nol-appeal
menggugurkan IPW overall),
IPW Hajek **hanya overall terstratifikasi** (per-kriteria ia
identitas laju appeal) bobot ter-cap 20 + ESS + gerbang
ESS>=10 + CI aproksimasi, estimator audit Horvitz-Thompson
atas non-appeal dengan cek konsistensi fraksi terpilih vs
desain, estimator gabungan false-blocker ter-clip [0,1]
dengan asumsi dan CI dinyatakan, sensitivitas MNAR grid
odds-ratio gamma 0,25-4 (kosong dan ditandai tak
teridentifikasi di batas p=0/1) plus batas worst-case
berasumsi dinyatakan, pangsa outcome UNKNOWN, dan laju
outcome buruk pasca-override. Supresi sel kecil: kriteria
n<10 tidak diterbitkan, sub-hitungan 1-4 dan turunannya
disupresi, supresi komplementer antar-kategori, dan total
serta alasan global ikut disupresi bila ada sel tersupresi
(anti-differencing); agregasi v1 kini juga mensupresi sel
kecil, melabeli estimand-nya, dan skema agregatnya naik ke
`appeal-telemetry-aggregate/1.1`.

Pembacaan berkas streaming per chunk dengan cap 256 MB
total, 4096 byte per baris, 10.000 baris kosong, dan
1.000.000 event; konsistensi desain audit diperiksa per
strata probabilitas dan kontribusi estimator di-clip per
strata probabilitas.

Caveat v2: IPW kovariat tidak mengidentifikasi seleksi MNAR
berdasarkan kebenaran temuan — itu gunanya audit acak
non-appeal dan rentang sensitivitas; jangan terbitkan satu
angka proxy tanpa rentang. Overturn hasil gaming override
tetap menggelembungkan estimator gabungan; outcome
pasca-override adalah detektornya, bukan koreksi otomatis.
Self-test kini 120 pemeriksaan (111 v2 + 9 konsumsi kanonis).

Konsumsi kanonis (lane K2): event v2 wajib `kanonis_status`
(`OK|PARSE_FAIL|INCONSISTENT|NOT_RUN`), disalin produsen dari
`kanonis.status` run log; `NOT_RUN` untuk run tanpa mode
kanonis. Non-OK adalah abstain — appeal/audit atas temuan itu
ditolak fail-closed dan event dikeluarkan dari denominator
estimator (hanya hitungan global `kanonis_non_ok` ter-supresi
yang diterbitkan, tanpa rincian per kriteria). Campuran
`OK`+`NOT_RUN` dalam satu agregasi ditolak (estimand dua
parser berbeda), begitu pula `NOT_RUN`+non-OK: non-OK
membuktikan kanonis jalan, `NOT_RUN` menyatakan tidak, jadi
campurannya adalah jendela transisi dua rezim yang subset
eligible-nya terseleksi. Kombinasi sah hanya OK+non-OK,
`NOT_RUN` murni, dan non-OK murni (mode null).

Caveat seleksi abstain: estimand kondisional pada parse
sukses, jadi abstain yang terkonsentrasi (mis. satu kriteria
seluruhnya `PARSE_FAIL`) menggeser combined tanpa label apa
pun berubah. Jangan bandingkan combined lintas mode/waktu
tanpa pangsa abstain (`kanonis_non_ok` terhadap total event),
dan seleksi abstain bisa MNAR — tidak ada sensitivitas untuk
strata abstain seperti grid MNAR non-appeal.

Jebakan wiring produsen: event abstain tetap wajib
`audit_probability` angka tercatat dan seluruh field temuan
(`criterion_id`/`severity`/`ast_summary`) walau tidak boleh
diaudit — mengisi null untuk abstain menggagalkan seluruh
agregasi. `kanonis_non_ok.n` menghitung event temuan, bukan
run: satu run `PARSE_FAIL` dengan 50 temuan terhitung 50.
Telemetri ini advisory dan ortogonal ke jalur keputusan: modul tidak mengimpor `run_judge`/`judge_out`,
tidak mengeluarkan verdict, dan `overturned` adalah label
telemetri — bukan mutasi verdict dan tidak dapat menaikkan
verdict yang diturunkan konjungsi kanonis/sanggah.
