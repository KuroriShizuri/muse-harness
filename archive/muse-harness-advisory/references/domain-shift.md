# Gate pergeseran domain per-slice + OOD (`scripts/domain_shift.py`)

Status: komputasi local pure (stdlib, Python 3.10+), self-test
registered in `SCRIPTS_SELF_TEST`. Module not call judge and
not store state. Schema `domain-shift/1`.

## Strata and metric per-slice

Record labeled (`y_true`, `y_pred` 0/1; class positive =
defect/blocker) diiris according to three dimension: `language`, size
bundle (`bundle_tokens`: small < 4000, medium 4000–15999,
large >= 16000), and `root`. Per slice: n, TP/FP/FN/TN, precision,
recall, F1, rate false-blocker `FP/(FP+TN)`, and interval
Wilson 95% for F1 with trials effective delta-method.

Pseudo-count old (successful `2TP`, experiment `2TP+FP+FN`)
**undercover measured**: coverage two side 0,918-0,946 and
P(lower <= F1) serendah 0,965 (nominal 0,975) at grid
prevalence/sens/spec/n (20.000 repetition/sel) — claim "limit
below konservatif" its for wrong. Version delta-effective
(variance F1 gradien multinomial, `m_eff = F1(1-F1)/Var`,
Wilson on `(F1*m_eff, m_eff)`): coverage 0,944-0,964,
P(lower <= F1) 0,976-1,000, except sel extreme prevalence
0.02/sens 0.99/spec 0,999 n<=100 (coverage 0,908-0,924, miss
side on only). In limit F1=0/1 fallback pseudo-count.
Regime that dilabeli: slice/sel with denominator positive
observed TP+FN < 20 labeled
`f1_ci_regime=small_positive_count`,
`f1_ci_decision_grade=false`, and gate-nya
INSUFFICIENT_DATA although limit below nominal >= 0.80 (e.g..
TP=12/TN=988 perfect first PASS). Denominator coverage grid
conditional at n slice/sel remain: positive ~
Binomial(n, prevalence), expected TP =
n*prevalence*sensitivitas; denominator F1 2TP+FP+FN random,
denominator false-blocker FP+TN conditional negative observed.
API internal `f1_ci95`/`cp_lower`/`cp_upper`/Wilson reject
input not valid (negative/NaN/inf/successes>trials/alpha in
outside (0.1)) with InputError (ValueError) clear.
False-blocker is proportion binomial sungguhan and gate
using limit **Clopper-Pearson exact** two side 95% (field
`false_blocker_cp_*`; Wilson remain reported): Wilson
undercover exact in threshold gate, P(lower > 0.05 | p=0.05) =
0,061 at n=30 (nominal one side 0,025); CP menjamin
<= 0,025 for all p/n.

## Shrinkage empirical-Bayes (slice sparse)

Inside each dimension, prior Beta(alpha, beta) diestimasi
method-of-moments from slice-slice dimension that: flat-flat combined
mu, variance between-slice is reduced variance sampling flat-flat,
kappa = alpha+beta diklamp 2..200. Value shrinking slice =
`(2TP + alpha)/(2TP+FP+FN + kappa)`. Slice sparse (e.g.. F1 raw
0 from 2 item) ditarik to flat-flat dimension; slice large almost
not change. If slice-slice dimension indeed heterogen, kappa
small and shrinkage weak — matching maksudnya.

Shrinkage **not** used pass gate. Gate using
limit below F1 delta-effective raw so that slice bad not
is hidden prior; value
shrinking only for read slice sparse without over-reaksi.

## Gate slice terburuk

Slice `n >= 30` is judged full, and so pula **sel interaksi
`language x root`** (field `interaction_cells`/`failing_cells`):
one sel bad can terdilusi in second marginalnya — simulation
calibration (8 sel, one sel bad sens 0.70/spec 0.94 and 7 sel
sens 0.95/spec 0.99, prevalence 0.5, 200 repetition, seed
`Random(20261213 ^ crc32("probe-cellsize-sel bad_fine-1200"))`):
PASS false marginal 70,5% at `n_sel=1200`, candidate
gate sel 0/200, and n more large locking dilusi that.
Trade-off multiplisitasnya: PASS mensyaratkan all sel pass
limit gate, become PASS-rate stokastik judge homogen bagus
fall seiring count sel without exists sel that sungguh bad —
simulation that same, 8 sel homogen sens 0.85/spec 0.98/
prevalence 0.5: PASS 0.5% / 33% / 88,5% at `n_sel` 400 / 800 /
1200 (200 repetition, seed `"probe-cellsize-homogen bagus-<n>"`,
F1 delta-effective + CP); homogen sens 0.95/spec 0.99:
42,5% / 99,5% / 100%. That cost
disengaja gate sel terburuk without correction multiplisitas:
failure homogennya INSUFFICIENT_DATA, not FAIL proven
bad, and `n_sel` more large — not threshold more loose —
that memulihkan PASS-rate. Pass if
**all** slice and sel that is judged have F1 delta-lower
>= 0.80, denominator positive TP+FN >= 20, **and** limit
**on** CP exact false-blocker <= 0.05 — not rate its point: 5/215 = 0,023
pass as point but limit its on 0,053, still consistent
with rate true above threshold, become not PASS. Status
not-pass is distinguished without change threshold kebijakan
0.80/0.05 (set PASS menyempit exactly at hole
interaksi/completeness below): **FAIL** only if
exists slice/sel **proven bad** (limit side sebaliknya also
pass threshold: F1 delta-upper < 0.80 **with denominator
positive TP+FN >= 20** or false-blocker CP-lower > 0.05
exact; field `failure_kind=proven_bad`,
list `proven_bad_slices`); fail other — point pass but
limit not yet prove, or metric not measured — is
**INSUFFICIENT_DATA** `not yet_enough_data` (list
`insufficient_evidence_slices`), not verdict judge bad. This
closing hole calibration gate old that memvonis FAIL judge
homogen bagus at almost all n realistis because limit on
CP false-blocker <= 0.05 impossible is proven at n small.
**Completeness coverage fail-closed:** slice marginal or sel
`language x root` that present (present) in record
with `n < 30` block PASS become
`INSUFFICIENT_DATA` and registered in
`incomplete_slices`/`incomplete_cells` (`coverage_complete`
false) — including language n=29 all-TN that F1-nya not measured
(20 language like that first remain PASS) and slice small
observed good. Exception verdict: slice/sel `n < 30` that
its limit **proven bad** (F1 upper < 0.80 with
TP+FN >= 20, or false-blocker CP-lower > 0.05 exact at
n how many also; e.g.. sel n=29 all FN upper ~0.12) is
**FAIL** registered in `failing_*`/`proven_bad_*`
(field `proven_bad=true`, `gate_pass=false`), not sekadar
`INSUFFICIENT_DATA` — n small detain verdict pass, not
verdict bad that already is proven its limit. Requirement TP+FN
>= 20 at component F1 must: grid width 960 sel
(prevalence 0.01-0.95, sens 0.5-1.0, spec 0.5-1.0,
n 30-1000, 4.000 repetition/sel) showing F1-upper
< 0.80 at regime small_positive_count memvonis
proven-bad false 8.2-14,4% at sel prevalence
low F1 true 0.80-0.89 (nominal one side 2.5%;
confirmation 20.000 repetition/sel), because CI F1 undercover
side on in regime that also; with requirement denominator
verdict false sel that same 0.0% and slice-nya
INSUFFICIENT_DATA (remain block PASS). PASS false
grid that same max 1.4% (F1 true 0,798, exact in
below threshold) and <= 0.3% in sel other. Slice small that
**observed bad** (F1 point
< 0.80 or false-blocker point > 0.05 — e.g.. n=29 all wrong)
also remain registered in `small_bad_slices`. Slice/sel that not
present at all not is judged and not evidence safe
(`coverage_scope`); PASS only state coverage that present.
Cost its honest: coverage small that valid detain PASS until
datanya enough — that maksud fail-closed-nya. Without slice that
can is judged its result also `INSUFFICIENT_DATA`, not pass. FAIL proven
bad didahulukan on INSUFFICIENT_DATA. Metric mikro keseluruhan
reported but not menutupi slice fail — self-test prove
case mikro F1 > 0.95 with gate FAIL because one slice bad.
Slice all-TN (F1 not terdefinisi, false-blocker 0) not pass
requirement F1 if n >= 30: no evidence detection in slice that —
statusnya INSUFFICIENT_DATA, not FAIL, because no evidence
bad also. Sebaliknya slice without case clean (false-blocker
not measured) also not pass: not measured not evidence <= 0.05,
and same-same INSUFFICIENT_DATA.

## Gate OOD

Caller give vector feature numerik reference and candidate —
without embedding external; choice feature and its scale tanggung
jawab caller. After standardisasi per dimension by simpangan
baku reference (std 0 → scale 1), candidate pass only if
**second** requirement terpenuhi: (i) distance Euclidean to centroid
reference <= persentil-95 distance reference (nearest-rank);
(ii) **dukungan neighbor terdekat** — distance to vector reference
terdekat <= persentil-95 distance leave-one-out neighbor-terdekat
reference. Requirement (ii) closing kekosongan between-cluster: candidate
in point middle two cluster far berjarak ~0 from centroid
but not have reference in its near, and now abstain
with reason `nearest_neighbor_support`. Reference for
neighbor limited subsample deterministic stride max 2000
vector (`nn_reference_used`/`nn_reference_subsampled` in output;
pencarian exact kd-tree on subsample that). Reference duplicate
exactly giving threshold neighbor 0 — candidate must exactly same
with reference for pass requirement (ii), fail-closed. Fail
requirement which also → `ABSTAIN_HUMAN_TRIAGE`. Reference < 20 vector
→ `HUMAN_TRIAGE` fail-closed.

Kejujuran: threshold p95 mark ~5% reference that itself as
OOD according to construction, and requirement neighbor adding abstain at
candidate valid that rarely from distribusi that same. Standardisasi
per dimension remain buta korelasi between-feature (not Mahalanobis),
and subsample neighbor melemahkan detection kekosongan narrow at
reference very large. This gate triase "visible foreign, human
see first", not detektor OOD terkalibrasi and not evidence
candidate safe if inside threshold.

## Kejujuran limit

- Threshold 0.80 / 0.05 / n>=30 / bucket size / p95 is
  heuristic internal, not yet terkalibrasi empiris, not standar.
- Interaksi `language x root` now is judged as sel, but
  interaksi other (language X only bad at bundle large) remain
  not visible except marginal kebetulan its arrest.
  Slice that never appear in data
  labeled not is judged at all — ketiadaan slice not evidence
  security slice that; gate OOD is the only jaring for
  region that not yet terlabeli, with limit above.
- Label `y_true` diasumsikan correct; error label shift all
  metric slice without detected module this.
- Many slice/sel mean many chance one slice/sel fail
  prove threshold because kebetulan (multiplisitas without
  correction; number PASS-rate homogen in section gate above);
  gate this deliberately konservatif (worst-slice/cell), become
  FAIL proven bad is signal investigasi slice that, and
  INSUFFICIENT_DATA mean kumpulkan data slice more many
  (orde ~1200/slice for judge bagus at prevalence 0.5
  according to simulation calibration), not verdict judge bad.

## Usage

```sh
python3 scripts/domain_shift.py evaluate --input eval.json
python3 scripts/domain_shift.py --self-test
```

Input broken = exit 2 message clean. Gate FAIL/INSUFFICIENT_DATA and
ABSTAIN not error: exit remain 0, decision exists in JSON.
