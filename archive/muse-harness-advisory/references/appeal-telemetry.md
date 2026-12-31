# Telemetri banding metadata-only (appeal telemetry)

`scripts/appeal_telemetry.py` (stdlib Python 3.10+): event banding
on finding judge that only carry metadata structured, plus
aggregation rate overturn per criterion. Self-test: **120 inspection**
(`python3 scripts/appeal_telemetry.py --self-test`), registered in
`SCRIPTS_SELF_TEST` `scripts/ci_calibration.py`.

## Schema event

Field exactly (not more, not less): `schema`
(`appeal-telemetry/1`), `manifest_id_hash` (sha256 64 hex — id
raw rejected), `criterion_id` (`K-XXX-NN`/`K-XXX-YYY-NN`, segment middle must from allowlist domain criterion `CRITERION_SEGMENTS`, tail exactly two digit),
`severity` (`blocker/major/minor/info`), `confidence` (0..1,
maksimal 3 desimal), `locus_verified` (bool), `overturned`
(bool), `override_reason` (must wrong one `FALSE_LOCUS`,
`INTENTIONAL_PATTERN`, `AMBIGUOUS_SPEC`, `STALE_RULE` if
overturn; must `null` if not), and `ast_summary`
{`language`, `node_type`, `span_len`, `file_role`} that its all
enum closed except `span_len` (int 1..100000).

## Rejection fail-closed

Validation reject — not cleaning silent-silent — field not
known (`code`, `path`, `note`, identifier inside
`ast_summary`), string shaped path/code/literal berkutip/
email/text free, identifier camelCase as `criterion_id`, `criterion_id`
shaped PII (`JOHN-DOE-19800101`, `K-JOHN-DOE-01`, number
telepon, tail date 8 digit) or segment outside allowlist,
number bool/`NaN`/outside range, reason inkonsisten with
`overturned`, key JSON duplicate, line kegedean, and event
duplicate `(manifest_id_hash, criterion_id)` (replay event that
same must not mengencerkan rate overturn). One line broken
reject entire file; no aggregation partial.

## Aggregation

`aggregate` (schema output `appeal-telemetry-aggregate/1.1`)
report per `criterion_id`: n, count overturn, rate point,
interval Wilson 95%, `flagged` if rate point > 5% (exact 5%
not flagged), `flag_strong` if limit below Wilson also
> 5%, and `low_n` if n < 20. Criterion n<10 or count
overturn/its remainder 1-4 disupresi (`suppressed_small_cell`),
total and reason global follow disupresi if exists sel
tersupresi (anti-differencing), and
`n_suppressed_flag_unknown` state how many criterion that
status flag-nya not known. Sequence deterministic.
`wilson_interval(k, n)` in-cap `n <= MAX_EVENTS` (1.000.000,
cap that equal to aggregation) — integer giant rejected
`TelemetryError`, not `OverflowError`. `aggregate` must
list/tuple event (`None`/dict/string rejected tidy, not
aggregation empty silent-silent).

## Caveat honest

- Metadata remain can berkorelasi: `span_len` + `node_type` +
  hash manifest is fingerprint jari weak, not anonimitas
  kriptografis. Hash without salt on id that can guessed can
  dibalik with kamus; caller that need that must using
  HMAC ber-key secret as `manifest_id_hash`.
- Flag > 5% is trigger investigasi criterion, not verdict:
  at n small rate point berisik (see `low_n` and Wilson),
  and banding that not diajukan not counted — rate
  overturn measuring banding that enter, not all error.
- Enum closed mean language/node/role new must change
  schema explicit; `other` menampung its remainder with lose
  resolusi that is realized. Same for segment `criterion_id`:
  domain criterion new must is added to allowlist in a way
  explicit — that price closing channel PII name/date/telepon.

## Schema v2 (denominator eligible; abstain outside)

Audit bias seleksi prove metric v1 move 2.70%-85,45%
at quality judge that same only because who that appeal —
v1 valid only as "overturn among appeal". Schema
`appeal-telemetry/2` noting one event per **finding**
(including non-appeal) with field additional: `appealed`,
`adjudicator_independent`, `appeal_friction_bucket`, audit random
non-appeal (`audit_selected`, `audit_probability` >= 0.05
recorded for **all** non-appeal so that design can diaudit,
`audit_false_blocker`), and `post_override_outcome`
(`NONE_OBSERVED/DEFECT_ESCAPED/REVERTED/INCIDENT/UNKNOWN`)
separate from decision overturn. Anti-fingerprint:
`confidence_bucket` and `span_bucket` replace value
precision, `finding_id_hmac` must `hash_scheme =
HMAC_SHA256_SALTED` + `salt_epoch` (rotation salt), and not
exists id manifest together for linkage cross finding. Mixture
v1/v2 and mixture `salt_epoch` in one aggregation rejected;
duplicate `finding_id_hmac` rejected.

Aggregation v2 per criterion (and overall terstratifikasi):
propensity appeal from denominator, check positivity
(0.05-0.95 selaras cap weight; strata zero-appeal
menggugurkan IPW overall),
IPW Hajek **only overall terstratifikasi** (per-criterion it
identity rate appeal) weight ter-cap 20 + ESS + gate
ESS>=10 + CI aproksimasi, estimator audit Horvitz-Thompson
on non-appeal with check consistency fraction selected vs
design, estimator combined false-blocker ter-clip [0.1]
with assumption and CI stated, sensitivitas MNAR grid
odds-ratio gamma 0.25-4 (empty and marked not
teridentifikasi in limit p=0/1) plus limit worst-case
berasumsi stated, pangsa outcome UNKNOWN, and rate
outcome bad pasca-override. Suppression sel small: criterion
n<10 not diterbitkan, sub-count 1-4 and its derived
disupresi, suppression komplementer between-category, and total
and reason global follow disupresi if exists sel tersupresi
(anti-differencing); aggregation v1 now also mensupresi sel
small, melabeli estimand-nya, and schema its aggregate rise to
`appeal-telemetry-aggregate/1.1`.

Pembacaan file streaming per chunk with cap 256 MB
total, 4096 byte per line, 10.000 line empty, and
1.000.000 event; consistency design audit checked per
strata probabilitas and kontribusi estimator in-clip per
strata probabilitas.

Caveat v2: IPW kovariat not mengidentifikasi seleksi MNAR
based on correctness finding — that gunanya audit random
non-appeal and range sensitivitas; do not terbitkan one
number proxy without range. Overturn result gaming override
remain menggelembungkan estimator combined; outcome
pasca-override is detektornya, not correction automatic.
Self-test now 120 inspection (111 v2 + 9 konsumsi canonical).

Konsumsi canonical (lane K2): event v2 must `canonical_status`
(`OK|PARSE_FAIL|INCONSISTENT|NOT_RUN`), copied produsen from
`canonical.status` run log; `NOT_RUN` for run without mode
canonical. Non-OK is abstain — appeal/audit on finding that
rejected fail-closed and event dikeluarkan from denominator
estimator (only count global `canonical_non_ok` ter-suppression
that diterbitkan, without rincian per criterion). Mixture
`OK`+`NOT_RUN` in one aggregation rejected (estimand two
parser different), so pula `NOT_RUN`+non-OK: non-OK
prove canonical way, `NOT_RUN` state not, become
its mixture is window transition two regime that subset
eligible-nya terseleksi. Kombinasi valid only OK+non-OK,
`NOT_RUN` pure, and non-OK pure (mode null).

Caveat seleksi abstain: estimand kondisional at parse
successful, become abstain that terkonsentrasi (e.g.. one criterion
its entire `PARSE_FAIL`) shift combined without label what
also change. Do not bandingkan combined cross mode/time
without pangsa abstain (`canonical_non_ok` toward total event),
and seleksi abstain can MNAR — no sensitivitas for
strata abstain like grid MNAR non-appeal.

Jebakan wiring produsen: event abstain remain must
`audit_probability` number recorded and entire field finding
(`criterion_id`/`severity`/`ast_summary`) although must not
diaudit — fill null for abstain thwart entire
aggregation. `canonical_non_ok.n` calculating event finding, not
run: one run `PARSE_FAIL` with 50 finding counted 50.
Telemetri this advisory and ortogonal to path decision: module not mengimpor `run_judge`/`judge_out`,
not mengeluarkan verdict, and `overturned` is label
telemetri — not mutation verdict and cannot raise
verdict that is lowered konjungsi canonical/refute.
