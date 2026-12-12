# Telemetri banding metadata-saja (appeal telemetry)

`scripts/appeal_telemetry.py` (stdlib Python 3.10+): event banding
atas temuan judge yang hanya membawa metadata terstruktur, plus
agregasi laju overturn per kriteria. Self-test: **72 pemeriksaan**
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

`aggregate` melaporkan per `criterion_id`: n, jumlah overturn,
laju titik, interval Wilson 95%, `flagged` bila laju titik
> 5% (tepat 5% tidak terflag), `flag_strong` bila batas bawah
Wilson juga > 5%, dan `low_n` bila n < 20; plus total dan
hitungan per `override_reason`. Urutan deterministik.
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
