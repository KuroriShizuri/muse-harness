# Blind-spot two pass (`scripts/capture_recapture.py`)

Status: komputasi local pure (stdlib, Python 3.10+), self-test
registered in `SCRIPTS_SELF_TEST`. Module this not run pass
review, not menanam canary, and not store state; it
calculating estimator from count 2x2 that given caller.
Schema `capture-recapture/1`.

## Definition

Two pass on population defect that same: `n11` found its second,
`n10` only pass A, `n01` only pass B, `n00` not found
its second (not observed — inilah blind-spot that diestimasi).
`D = n11+n10+n01` observed.

- **Lincoln–Petersen:** `N = (n11+n10)(n11+n01)/n11`. Not terdefinisi
  if `n11 = 0` (reported `null`). Mengasumsikan independensi
  between-pass and chance tangkap homogen.
- **Chapman:** `N = ((n11+n10+1)(n11+n01+1)/(n11+1)) - 1`, correction
  bias sample small; remain mengasumsikan independensi.
- **Chao two-pass (bias-corrected), limit below expectation:**
  `D + f1(f1-1)/(4(f2+1))`, `f1 = n10+n01`, `f2 = n11` (form
  not terkoreksi `f1^2/(4 f2)` is plug-in from
  Cauchy-Schwarz `E[n00] >= (E[f1]/2)^2/E[f2]`; `f1/f2`
  observed replace `E[f1]/E[f2]`). **Factor 4 only valid
  if each item `i` have chance tangkap `p_i` that same in
  second pass** — heterogenitas between-item may, different
  between-pass not. Only below assumption that
  `E[f1] = sum 2 p_i(1-p_i)`, `E[f2] = sum p_i^2`,
  `E[n00] = sum (1-p_i)^2`, and `E[n10] = E[n01]`. If `p_i`
  different between-pass its limit collapsed: homogen `p_A=0.9`,
  `p_B=0.1` (N=1000: `n11=90, n10=810, n01=10`) giving
  Chao=2755, ~2.76 x N true — not limit below at all;
  singleton very asimetris or Chao far above estimate
  point therefore must review (see bendera). Factor 2
  is Chao1 Poisson/many-sample and wrong in here: at
  rho=0 it bias +25% and melampaui N true at ~99% repetition
  simulation. This limit in expectation, not limit hard per
  sample (at rho=0 version factor 4 remain above N at
  ~47-54% repetition because noise) and not estimate point;
  field `chao_bound_kind` state assumption `p_i` same this in
  output.
- **Correction dependensi from canary:** bank canary that ditanam
  giving table full including `c00` that known, so that odds
  ratio dependensi measured: `psi = (c11*c00)/(c10*c01)`, then
  `n00_corr = psi * n10 * n01 / max(1, n11)`,
  `N_corr = D + n00_corr`. `psi = 1` equivalent independensi;
  `psi > 1` korelasi positive (second pass finding/melewatkan item
  that same) and LP underestimate N. Sel canary zero using smoothing
  Haldane–Anscombe +0.5 and marked in output. Ketidakpastian psi
  reported as `psi_se_log` (SE delta-method
  `sqrt(1/c11+1/c10+1/c01+1/c00)` on sel that equal to psi)
  and `psi_ci95` — **reported, not gate review**: flag
  SE>0.30 in simulation calibration make review ~100% in almost
  all regime without subtracting danger mismatch canary (SE median
  mismatch precisely small). Table canary extreme not crash:
  psi is calculated in scale log (Q = tanh(log psi / 2)), CI psi
  `null` if psi not finite > 0 or limit exp-nya outside
  range float (e.g.. `c11=c00=10^154, c10=c01=1` and
  `c11=c00=1, c10=c01=10^200` in self-test), and `estimate()`
  reject table above cap count with error clean.
- **Yule Q:** `Q = (psi-1)/(psi+1)` in [-1, 1] from table canary.
  `Q > 0.6` → `decorrelation_insufficient`: two pass too
  berkorelasi for is believed as source independent. Correction
  psi remain reported, but review human must.
  `Q < -0.6` → `negative_dependence_extreme`: dependensi negative
  extreme (`psi << 1`) mengecilkan `n00_corr` almost to zero;
  same must not is believed without human (canary maybe not
  mewakili population, or second pass saling evade item
  that same in a way artifisial).
- **CI bootstrap deterministic** (seed default remain, can replaced):
  resampling multinomial **four sel** population (`n11, n10, n01`,
  and `n00` terestimasi; total resampling `round(estimate point)`)
  **tersmoothing Jeffreys +0.5 pseudocount per sel** and table
  canary full; persentil **bias-corrected (BC, akselerasi 0)**
  for `N_corr` (or Chapman without canary; in limit
  `n00_hat=0` persentil plain, because geseran BC can
  menyempitkan interval limit until almost/until degenerate —
  and field `method` state branch that correct-correct
  used, not mengklaim BC in limit that). Resampling 3 sel
  observed only detain D remain, menghilangkan variance `n00`,
  and CI nominal 95% undercover 80-92% at simulation calibration
  (N=200, C=200). Coverage 4-sel BC raw at grid width:
  **0.87-0,997** (24 scenario canary N=50/200/1000, 300
  repetition/scenario, bootstrap 300) — claim old 92,4-94,4%
  only 4 scenario. Limit persentil therefore dilebarkan in
  scale log from point x1,3 (subset 8 scenario
  terburuk/healthy: coverage 0,956-0,992, 250 repetition,
  bootstrap 500, width rise ~35-50%), limit below diklamp
  to D observed. CI psi delta-method at grid that same
  coverage 0.93-0.99. Alternative BCa/parametric-Dirichlet
  not diadopsi: not yet terkalibrasi in grid this, and
  pelebaran log above is calibration that measured.
  Dependensi without canary remain bias that not
  dicover bootstrap which also (coverage 0% at rho=0.6 without
  canary; bendera `psi_not_available` must review).
  Smoothing this must, not kosmetik:
  without that sel singleton zero never appear in resample and
  CI degenerate `[N, N]` — overlap perfect `n11=100, n10=n01=0`
  first giving CI `[100, 100]` and pass without review.
  Smoothing subtracting, not delete, degenerasi: case
  extreme very small (e.g.. `n11=1, n10=n01=0`) remain can
  width-zero and is caught bendera `ci_degenerate`. Total
  > 5000 using aproksimasi normal binomial — stated in
  field `method` output.

## Bendera review human (heuristic internal)

`human_review_required` if wrong one: `n11 = 0` or `n11 < 10`,
**singleton zero** (`n10 = 0` or `n01 = 0`: estimate point
`n00 = 0` is value limit, not evidence blind-spot zero — CI
tersmoothing its ordinary not degenerate in here, not dijamin,
but decision remain must human),
**singleton asimetris**
(`singleton_asimetris_extreme`: ratio `max(n10,n01)/min(n10,n01)
>= 2` — singleton zero one side rasionya not until,
reported `ratio: null`, and z that determine flag, e.g..
`n10=100, n01=0` giving z=10 and flagged — and
`|n10-n01|/sqrt(f1) >= 2`, field structured
`singleton_asymmetry` — below `p_i` same second
pass `E[n10]=E[n01]` and conditional at `f1`,
`n10 ~ Binomial(f1, 0.5)`, become asimetri sebesar that doubting
assumption Chao factor 4; threshold old >=3/>=3 too blunt in
asimetri currently — simulation calibration (population N=200, 20000
repetition/regime, seed per regime
`Random(20261213 ^ crc32("probe-asym-<regime>"))`): detection
`p_A=0.7/p_B=0.45` 43,1% -> 95,6%, `p_A=0.7/p_B=0.5`
14,6% -> 78,2%. Flag false <= 1.34% only at regime that
disimulasikan (homogen p=0.5: 0.11%; homogen p=0.8: 0.97%;
kopula rho=0.6, p=0.5: 1.34%; all N=200), not limit
universal: conditional at `f1` small rate its exact far more
high and not monoton because diskret (`f1=36`: 6.52%;
`f1=4`: 12,5%). Cost flag false that review extra, not
verdict; regression `p_A=0.9/p_B=0.1` in self-test),
**Chao melampaui estimate point in a way material**
(`chao_exceed_estimate_point`: Chao `> 1.05` x point — limit
below expectation that far above point is inkonsistensi
internal assumption `p_i` same / psi; lampauan epsilon not
marked because below homogenitas Chao ~ LP ~ point is
noise ordinary), `Q > 0.6`, `Q < -0.6` (dependensi negative extreme),
**total canary < 30** (`canary_small`; psi/Q from bank sekecil
that too berisik for is believed, betapa also its calm point;
field `canary_total`), fraction missed terestimasi
`(point-D)/point > 0.10`, **fraction missed tersirat limit on
CI** `(upper-D)/upper > 0.10` (field
`estimated_missed_fraction_ci_upper`: point that calm not
may menutupi tail on that width; fraction missed point
`null` at singleton zero (point n00=0 value limit, not
0.0) and fraction CI-upper `null` at CI degenerate — regression
`n11=1000, n10=n01=224`, canary `1/1/1/1` giving point missed
0,033 and width CI relative < 1 but CI-upper menyiratkan
~0.44 missed, and first pass without review), width CI relative
> 1.0, CI degenerate width-zero (jaring pengaman, e.g.. psi very
small so that variation resample below precision float), or
psi not available (without canary, dependensi not measured).
Threshold this choice design internal that not yet terkalibrasi
empiris, not standar literatur.

## Kejujuran limit

- Correction psi mengasumsikan odds ratio dependensi canary same
  with population real. Assumption this **not verified** from
  data observed: canary that more easy, more difficult, or
  berkorelasi with way different make correction wrong, can
  wrong direction. Canary must semirip maybe distribusinya with
  defect real and ditanam without known pass reviewer.
- Population diasumsikan closed during two pass (no defect
  new/fixed in its between) and item that same must can
  dicocokkan between-pass without error matching; error matching
  menggelembungkan `n10/n01` and mengecilkan `n11`.
- Heterogenitas chance tangkap inside pass (item difficult for
  all person) is exactly korelasi positive that make LP
  underestimate; Chao only giving limit below expectation for
  that, and only if `p_i` item that same valid in second
  pass. Pass that sistematis more strong/weak (e.g.. model or
  prompt different) violating assumption that: Chao can far above
  N true, and bendera asimetri singleton / Chao-in-on-point
  is detektornya, not its fix.
- Self-test simulation (kopula Gaussian, rho 0/0.3/0.6/0.9, seed
  remain) prove direction bias LP and that correction psi more near
  to correctness **below model simulation that**, including canary
  rho that same. That verification implementation, not evidence that
  canary real berperilaku same.
- Number exit is tool triase blind-spot ("approximately how many
  that missed, and how much not certain"), not evidence count
  defect actually and not pengganti pass third/human.

## Usage

```sh
echo '{"n11":40,"n10":10,"n01":10,"canary":{"c11":30,"c10":10,"c01":10,"c00":30}}' \
  | python3 scripts/capture_recapture.py estimate --input -
python3 scripts/capture_recapture.py --self-test
```

Input broken (type wrong, bool as count, negative, key
foreign/duplicate, NaN, count above cap) = exit 2 message clean.
Review human must not error: exit remain 0.
