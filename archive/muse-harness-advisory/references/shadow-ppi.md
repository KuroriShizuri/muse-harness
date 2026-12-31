# Shadow Dawid–Skene / PPI (`scripts/shadow_ppi.py`) — simulation, not production

Status: tool design + simulation (stdlib, Python 3.10+), self-test
registered in `SCRIPTS_SELF_TEST`. Module this **not** run
shadow real, not call judge/human, and not prove
any about population real. Output simulation labeled
`SIMULATION_ONLY_NOT_PRODUCTION`. No claim superioritas:
self-test load regime f random in which PPI not more narrow
than human-only. Schema `shadow-ppi/1`.

## Design sampling discordant + IPW

Plan shadow: item in which judge and judge second not sepakat
(discordant) disampling for label human with chance
`pi_discordant` (default simulation 0.5), item concordant with
`pi_concordant` (0.1). Second pi known according to design and must
recorded when sampling; weight inverse-probability `1/pi`
mengoreksi oversample. Flat-flat naif without weight on sample
labeled bias according to construction (simulation default: bias naif
around -0,028 toward prevalence 0.3) and only reported
as warning. ESS sample labeled reported so that cost
oversample toward size sample effective visible.

## Dawid–Skene EM two judge

EM on four pattern label 00/01/10/11 mengestimasi prevalence laten,
sensitivitas/spesifisitas each judge, and posterior
`P(y=1 | pattern)`. Assumption: label judge independent conditional at
class laten. With two judge binary model have 5 parameter
melawan 3 degree free pattern — almost jenuh, very depend
at assumption independensi and inisialisasi `sens=spec=0.8` that
choose orientasi label (anti label-switching). Judge that
berkorelasi errornya (e.g.. two judge sekeluarga) violating assumption
and make posterior too percaya diri. Result EM is
diagnostik agreement, not pengganti label human, and
warning degenerate (pattern missing, sens+spec <= 1, prevalence in
limit) must read. EM now run from 10 inisialisasi
(including orientasi overturned sens/spec < 0.5): solusi with
loglik in 1.0 from maximum reported as range
prevalence equivalent-loglik in `identifiability`, with code
`DS_NOT_IDENTIFIED` if its range > 0.05 (status
`NOT_IDENTIFIED`, `point_estimate_flagged=true`), and
`DS_LABEL_SWITCH_EQUIVALENT` if solusi equivalent sens/spec < 0.5
exists. This not hiasan: pattern exact prevalence 0.30 (sens
0.90/0.80, spec 0.85/0.90) giving loglik identical at
prevalence 0.23-0.51, and judge true sens=spec=0.30 first
reported EM single as prevalence 0.62/sens ~0.72 without
warning. Sample oversample discordant raw without weight
bias large (prevalence 0.44 vs true 0.30 at design
pi_d=0.5/pi_c=0.1): nyatakan `oversampled: true` and berikan
`weights` = 1/pi per item; without weight statusnya
`INSUFFICIENT_DATA` + code `OVERSAMPLE_UNWEIGHTED`. Module not
can mendeteksi oversample from label only. Weight constant
(variation zero) at oversample rejected structured
(`OVERSAMPLE_CONSTANT_WEIGHTS` + `INSUFFICIENT_DATA`): weight
constant not mengoreksi any. Tolerance equivalent-loglik
diskalakan weight flat-flat so that invariant scale weight, and
non-konvergensi EM primer coded `DS_NOT_CONVERGED`.
Tolerance konvergensi EM dikap `tol <= 1e-6` (in its on
`InputError`): tol large e.g.. 0.05/0.9 stop in
iteration first/early almost in inisialisasi but mengaku
`converged` (tol=0.9 first status OK 1 iteration).

## PPI rectifier

For theta = flat-flat label actually population:

```
theta_hat = mean_population(f) + (1/N) * sum_labeled (y_i - f_i)/pi_i
```

with f prediction/score judge in [0.1] for entire population
(sensus) or sample not labeled large (variance mean(f) then
`var/n`). Without N population used form Hajek weighted.
Variance rectifier: estimator design Poisson-sampling (HT) or
sandwich Hajek. CI 95% critical t Satterthwaite terkap 3.0
diklamp to [0.1]; human-only in-union Wilson on ESS (zero
positive tersampling first giving CI [0.0] false, coverage
0.54-0.79 prevalence low). Satterthwaite only not enough:
at pi_discordant=0.5/prevalence 0.30/N=2000 coverage PPI
0.60-0.66 at pi_concordant=0.01 (ESS median ~27), 0.78-0.81
at 0.02, 0.95 at 0.05, 0.96-0.98 at 0.10 (400 repetition x
2 seed). Therefore floor decision-grade: pi labeled
minimum < 0.10 or ESS < 30 -> `status=INSUFFICIENT_DATA`,
code `PI_BELOW_DECISION_FLOOR`/`ESS_SMALL`, and CI PPI in-union
Wilson ESS (coverage regime flagged 1.00, width 0.15-0.36 --
konservatif, not decision-grade). Without deklarasi
`design_pi_min` statusnya also `INSUFFICIENT_DATA` + code
`DESIGN_PI_MIN_UNDECLARED` (floor only check pi
observed; stratum pi small zero-tersampling not visible) --
regime healthy that mendeklarasikan `design_pi_min>=0.10` remain
decision-grade. SE PPI always is given floor momen-second
residual per stratum pi (limit on Wilson z=1.0 on
mean(r^2) per stratum): SE plug-in exact 0 (e.g.. 30 item
y=f, pi=0.10, ESS=30, first CI [0.5.0.5] status OK) or
theta/human outside [0.1] (e.g.. theta=4, first CI terklamp
[1.1] status OK) now `INSUFFICIENT_DATA` + union Wilson
ESS. Sample `f_unlabeled` small identical also not
decision-grade: first `var_f=0` missing from SE/df so that
`f_unlabeled=[0.5, 0.5]` giving CI narrow status OK.
Now variance `mean(f)` is given floor momen-second (limit
on Wilson z=1.0 on `mean((f-mean)^2)`, dibagi
`n_f-1`), component `df_f=n_f-1` always enter
Satterthwaite although `var_f` plug-in 0, and `n_f<30`
(`F_UNLABELED_SMALL`) or `var_f` exact 0 all score
identical (`F_UNLABELED_ZERO_VARIANCE`, also at n_f
large) statused `INSUFFICIENT_DATA` + union Wilson ESS.
Sensus `f_population_mean` not terkena. Field
`f_unlabeled_n`/`f_var_mean_plugin`/`f_var_mean_floor`/
`f_var_mean_effective`/`f_df` report its component.
df Satterthwaite PPI/human < 5 also statused
`INSUFFICIENT_DATA` coded `SATTERTHWAITE_DF_BELOW_5`, not
OK berperingatan only. Consistency design HT checked if
`population_n` + `design_pi_min` terdeklarasi:
E[n labeled] >= N*design_pi_min (tail below Chernoff KL
Binomial(N, d)) and E[sum(1/pi)] = N (limit Bernstein,
variance <= N(1-d)/d); limit tail < 1e-3 -> `INSUFFICIENT_DATA`
coded `N_LABELED_BELOW_DESIGN_EXPECTATION` /
`SUM_INV_PI_INCONSISTENT_WITH_POPULATION_N` + union Wilson
ESS, diagnostik in field `design_consistency` (e.g.. 30 item
pi=0.10, N=100000, design 0.10 first OK ber-CI width ~0,001).
Pass inspection consistency not evidence pi/N correct:
ratio menengah `sum(1/pi)/N` or n moderat below
expectation can pass limit tail >= 1e-3, terutama at
N small/`design_pi_min` small -- inspection only
arrest inkonsistensi extreme (stated in
`design_consistency.interpretation` and caveat output).
Weight oversample DS ratio max/min <= 1.01 rejected constant;
ratio 1.01-1.10 only warning coded
`OVERSAMPLE_WEIGHTS_NEAR_CONSTANT` (weight valid oversample
light can varying sekecil that). `warning_codes` DS
terdedup. Status simulation also `INSUFFICIENT_DATA` if separuh
repetition flagged or flagged+terlewati achieve separuh
repetition is requested.
Pembanding
human-only using sample labeled that same (n same) with IPW.
Floor pi fail-closed: pi labeled `< 1e-6` (weight IPW `> 1e6`)
rejected clean (exit 2) in mode HT or Hajek — first pi
`1e-200` crash `OverflowError` in ESS and pi `1e-100` giving
theta HT around `1e98` without warning, CI terklampnya
hide degenerasi that. Layer second: magnitudo
estimator (theta/human-only/rectifier/SE) `> 10`, ten times
range estimand `[0.1]`, also rejected, because pi exact in
floor with `population_n` small remain can giving theta
around `1e4`. Theta moderat outside `[0.1]` or ESS `< 2`
(one weight mendominasi; SE can underestimate ketidakpastian)
accepted only with warning explicit in `warnings`.
ESS is calculated in form terskala weight maximum and variance
HT as `(1-pi)*w^2` (not `/pi^2` that underflow), and
overflow arithmetic estimator that tersisa is caught become
rejection clean that same, not traceback/inf/nan.

PPI more narrow **only if f berkorelasi enough with y**.
Simulation default (f sens 0.9/spec 0.85, 400 repetition, seed remain):
bias PPI and human-IPW its second < 0,001 toward prevalence,
width CI flat-flat PPI around 0,067 (with floor SE;
coverage simulation healthy ~0,985) vs human-only 0,132 at
n labeled flat-flat around 415. Regime f random (sens=spec=0.5,
sampling uniform): PPI remain almost not bias but CI-nya not
more narrow. Number-number this property parameter simulation, not
janji for judge real.

## Repetition empty/singleton and denominator — read this

Repetition simulation with < 2 item labeled not have estimator.
Repetition that **skipped and is calculated**
(`reps_skipped_empty`/`reps_skipped_singleton`), not crash
stokastik depend seed and not silent-silent remain enter
denominator (first pi small giving bias `-prevalence` and
coverage 0 seolah result, or crash at repetition 1 item).
All flat-flat/coverage using `denominator_reps =
reps_evaluated` that counted explicit. If no repetition
terestimasi, `status = INSUFFICIENT_DATA` and metric `null`
(not zero). If `reps_evaluated < 10` or mayoritas repetition
terlewati, status also `INSUFFICIENT_DATA` with metric remain
reported on denominator counted — conditional at repetition
that terestimasi, and pengkondisian that itself can menyeleksi.
pi small that valid therefore produce status, not crash.
Mayoritas repetition statused insufficient in estimator (floor
pi/ESS above) also make status simulation
`INSUFFICIENT_DATA`, with `frac_reps_insufficient_data`
counted; metric remain reported.
Pi design simulation below floor pi estimator (`1e-6`) remain
may dieksplorasi: repetition that kebetulan menyampling >= 2
item labeled pi that rejected estimator, skipped, and is calculated
in `reps_skipped_estimator_error`.
Strata pi=1 bercampur pi small also valid in simulation: repetition in
which strata pi<1 kebetulan zero tersampling remain is calculated (CI
its narrow honest fail coverage), whereas invocation `ppi`
standalone with all pi=1 and `population_n` not consistent
remain rejected.

## Estimand and coverage — read this

CI menargetkan **flat-flat population terrealisasi** (finite
population mean), conditional at population that terwujud; variance
design not load fluktuasi population that itself toward
parameter prevalence. Simulation report its second: coverage
toward flat-flat terrealisasi around 0.95 (PPI) / 0.94
(human-only), but toward parameter prevalence only around
0.85 / 0.91 at parameter default. Quote coverage first
as coverage toward prevalence actually is error;
if estimand that is desired parameter superpopulasi, variance
between-population must is added and module this not melakukannya.

## Kejujuran limit

- Simulation mengasumsikan label human = correctness without error,
  pi known exactly, parameter remain during shadow. Label
  human bererror, pi wrong record, or pergeseran distribusi
  during pengumpulan make estimator bias without detected.
- Discordance didefinisikan toward judge second; if judge
  second berkorelasi strong with judge, strata discordant small
  and oversample not buy informasi sebanyak that visible.
- Dawid–Skene and PPI menjawab question different (diagnostik
  judge vs estimate flat-flat); posterior DS not dimasukkan
  to rectifier, and mencampurnya without design new not valid.
- Antrean active berbasis disagreement/proxy canary only
  memprioritaskan item for dilabeli; it not creating
  label human and not change status pre-human. Item
  that enter antrean because disagreement is exactly strata
  discordant design this -- pi-nya remain must recorded and
  floor pi/ESS remain valid, if not estimate antrean
  that bias seleksi.
- Before production: pi must correct-correct recorded per item,
  label human need measurement agreement between-human, and
  threshold decision from CI must is set before see data.

## Usage

```sh
echo '{}' | python3 scripts/shadow_ppi.py simulate --input -
python3 scripts/shadow_ppi.py dawid-skene --input labels.json
python3 scripts/shadow_ppi.py ppi --input ppi.json
python3 scripts/shadow_ppi.py --self-test
```

Input broken = exit 2 message clean.
