# Canary parametrik + shadow registered (`scripts/canary_shadow.py`)

Status: terimplementasi as komputasi local pure (stdlib,
Python 3.10+) with self-test. Module this **not** menyisipkan
canary to antrean real, not call judge, not store
state, and not scheduling rotation — it produce plan,
decision, and report aggregate. Penyisipan, penyimpanan seed/key,
and penegakan decision is work process outside module this
and not yet way. Schema `canary-shadow/10`, set template
`canary-templates/2` (round 13 EGM12: `isinstance` in
point validation replaced check `type()` — `isinstance`
berkonsultasi to `__class__` if type original not
subclass target, become subclass that
`__getattribute__`-nya explode first crash
`RuntimeError` in check type that mismatch (e.g..
`GAInt` in `hmac_key_unused`/`shadow_decision`/
`canary_aggregate`/`build_*`/`wilson_ci`, `_echo`
`GAInt` not `5`) and object spoof property
`__class__` (mengaku list/dict/int/float/`Decimal`/…)
pass then crash `TypeError` in method class base.
Now all check type validation berbasis
`issubclass(type(v), cls)` (bool: `type(v) is bool`),
that not call `__getattribute__`/`__class__`
property: value GA that valid berperilaku exactly value
its plain in all path, spoof rejected clean
(`InputError`, `verify_commitment` `False`, argv
exit 2, `_echo` `<NamaTipe>`), metaclass evil
(`__getattribute__`/`__subclasscheck__`/
`__instancecheck__` metaclass explode) not called
check that, and `Fraction` GA read through slot
descriptor class base (z `wilson_ci` + `_echo` equivalent
its plain; `fget` round 12 still read `_numerator`
through `__getattribute__`). Value normal, CLI/JSON,
and hash binding/commitment not change.
Round 12 EGM11: bypass subclass
round 11 closed — dict berkunci non-string no longer
pass normalization as is (value berkunci string
remain normalized plain, become class canary subclass
in dict outcome berkunci non-string not crash
eq/hash and not exit as key `per_class`
non-plain; key non-string become sentinel internal
that rejected `InputError` key string in
metrics/records/items/plan/evaluate and ignored
as field extra canary, without call
bool/len/eq/hash dict subclass-nya), parameter bool
`hmac_key_unused` must bool exactly (subclass
int/str/list that `__bool__`-nya explode and truthy
non-bool other `InputError`, same like parameter
bool other), and `Fraction` subclass that property
`numerator`/`denominator`-nya explode read through
`fget` class base so that z `wilson_ci` and `_echo`
equivalent value its plain (analog `Decimal` property/
method override through method class base C; nit
`_echo` `max`/`_depth` subclass normalized plain).
Round 11 EGM10: subclass in-process
evil — int/float/str/list/dict/set/tuple/bytes/Decimal/
Fraction that dunder-nya explode (`repr`/`str`/`format`/
`float`/`eq`/`hash`/`iter`/`getitem`/`items`) first crash
menembus `_echo` and point format/validation other; now
value that accepted normalized to type plain in point
validation through method class base, become value subclass
that valid berperilaku exactly value its plain (decision/
CAP/rotate same, output type plain JSON-serializable) and
its remainder `InputError` clean; `_echo` never
call dunder value that in-echo, repr giant
(including Decimal/Fraction berdigit giant) diringkas
without dimaterialisasi full, and echo tuple 1 element/
set empty now `(1,)`/`set()` like repr Python.
Schema remain `canary-shadow/10`: semantic value normal and
hash binding/commitment not change, only region that
first crash that now berperilaku as value its plain.
Round 10 EGM9: cap int in-process
10¹⁸ for n/denominator/support/injeksi rotation — int
giant like 10¹⁰⁰⁰⁰ first crash limit digit int→str in
reasons/`_echo` path in-process, now `InputError`
clean and n exact 10¹⁸ remain `CAP_EXCEEDED`; `_echo`
itself not crash for int/kontainer giant;
round 9 EGM8: denominator exactly
support ditegakkan although denominator+ESS+estimate subset
missing — brier/ece + distinct 0 and macro/lower95 +
class/min support label 0 rejected, enumerasi den+ESS
missing berbasis limit on denominator, z `wilson_ci`
receive int/Decimal/Fraction via konversi float with
formula stable; round 8 EGM7: HALT proven without ESS
if denominator/granularity/option combined prove
ESS ≥ 30, validation z `wilson_ci`; round 7 EGM6: floor Wilson upper95
without fb_estimate/ESS and Brier exact 0 vs value prob
different; round 6 EGM5: candidate b granularity
tersaring kompatibel combined, denominator missing is lowered
from limit ESS+n with option subset one population, limit
diskret two side detected segment canary; round 5 EGM4:
check silang exact vs macro-F1, ESS combined one population,
granularity estimate, API canary segment vs min class, echo
error cut 64 char;
round 4 EGM3: gate canary labeled
support+recall per class with recall segment and segment > K
block graduate, check silang metrics-only, cap key HMAC
32–128 byte and cap width JSON; round 3: anti-degenerate
graduation, ESS replace n, epoch monoton, window
locked, binding seleksi, halt berdenominator).

Melengkapi `references/canary-pool-construction.md` (construction pool
from packet production real) and `references/canary-schema.md`
(schema state) — its second remain design; document this explaining
section that correct-correct exists its code.

## Kejujuran limit (read first)

- **Threshold-threshold in here heuristic internal batch7, not standar
  paper.** Number 5% / 10% / 0.88 / 0.85 / 0.05, K=25 injeksi,
  14 day, sampling 10% + edge 50%, checkpoint 100 cap 600,
  graduation N≥300, ESS minimum graduation
  (fb/missed ≥100, label/prob ≥300), support anti-degenerate
  (≥2 class, support ≥30, prob ≥2 value), Brier ≤0.10, recall
  canary ≥0.80 segment 20–25 with support ≥5 + recall ≥0.80
  per class, and ESS halt ≥30 is choice design
  internal that not yet terkalibrasi empiris and not dikutip from
  literatur. Do not its mention standar; if data shadow real
  terkumpul, threshold this that first must reviewed repeat.
- **Requirement process dual-human alpha ≥ 0.75 not yet way.** Label
  shadow that can is believed mensyaratkan adjudication two human
  with agreement between-judge (alpha) ≥ 0.75. Process that not yet
  exists, module this not calculating and not menegakkan alpha, and
  no data dual-human until currently. Konsekuensinya: status
  `GRADUATE` from module this only mean "metric that given
  pass threshold", not "eligible pass" — without alpha ≥ 0.75 that
  terdokumentasi, claim graduation not yet valid in a way process.
- **Canary AST-mutated full not yet exists.** That exists template text
  parametrik: four class defect (off-by-one, inverted guard,
  missing auth/null check, stale version) dirender from parameter
  name/variant/version that elected deterministic from seed. Semesta
  content each class now ratusan variant parameter (not 4 string
  remain for inverted guard / missing auth-null), but this
  remain not mutation AST on code production real, its shape can
  more easy dikenali than packet real, and test leak
  diskriminator in `canary-pool-construction.md` not yet run
  on template this. Recall on canary this measuring detection
  toward template this, not toward defect production its general.
- **Format seed not prove entropi its source.** Module
  menegakkan format hex ≥128 bit and reject pattern degenerate that
  clear, but seed hex 32 char result ketikan human remain can
  berentropi low. Hasilkan with `secrets.token_hex(32)` (or
  CSPRNG equivalent) and simpan as secret.

## (a) Canary parametrik

- **Seed separate, canary berentropi high.** `canary_seed`
  secret must hex genap 32–128 char (≥128 bit; bytes 16–64
  in-process). Int, string short, non-hex, pattern periodik
  periode how many also, almost-periodik (≥90% match), and
  barisan hex aritmetik rejected — seed weak can in-brute-force from
  seleksi shadow or komitmen that observed, then content canary
  next diramalkan exactly (leak fungsional).
  `shadow_seed` not secret, must exists if `shadow_items`
  given, and **must different** from `canary_seed` — derived
  trivial also rejected (load/termuat/overturned canary_seed,
  with separator discarded, or berbagi substring ≥16 char;
  e.g.. `canary_seed + "-shadow"`). Derived through hash seed other
  cannot dideteksi module: hasilkan second seed independent
  from CSPRNG. Key old
  `seed` single rejected. Hash second stream also separate domain
  (`canary:` vs `shadow/v3`) as pertahanan second, not
  pengganti pemisahan seed.
- `generate_canaries(canary_seed, count)`: deterministic portabel
  (hash SHA-256 on seed+index, not RNG platform), seed same →
  list identical exactly. Class distratifikasi per block 4 (fourth
  class exact once per block, sequence block diacak from seed),
  become count per class different most many 1. Each canary
  internal load `spec`, `content`, `locus`, `expected` — only
  for penyisip in-process.
- Rotation seed: `rotation_decision(injeksi, day)` pure (without hour
  wall): rotation if injeksi since rotation last ≥ K=25
  **or** umur seed ≥ 14 day; limit inklusif in second side
  (exact 25 / exact 14,0 → rotation). Module only decide;
  replace and store seed new outside module.
- Report aggregate (`canary_aggregate`, output CLI): outcome dict
  must labeled `class`; mixture bool+dict (label partial)
  rejected, bool all only produce recall aggregate with
  `labeled: false` and `per_class` empty that honest. If
  `epoch` (epoch rotation) given, must exists in all outcome
  and rolling (window **locked 50** — also in function public
  `rolling_recall`, anti cherry-pick through path which also)
  **only on segment epoch last** — window never
  mencampur outcome cross rotation; epoch must monoton
  not-fall (back to old or fall to value new that
  more small rejected; string epoch must urut leksikografis).
  Segment > K=25 outcome triggering warning rotation falling tempo and
  **block GRADUATE**. Reported recall rolling + Wilson
  CI 95% (`wilson_ci(k, n, z=Z95)`: z number until positive
  bertipe int (how many also its large)/float/`Decimal`/
  `Fraction`, not bool — z negative flip lower/upper,
  z 0/NaN/inf (including `Decimal`)/type other is
  `InputError`; z dikonversi to float, become `Decimal`
  "1.96"/`Fraction(49, 25)` identical z=1.96, z that meluap
  float giving interval limit (0, 1), z positive that
  underflow float giving (p, p); k/n more strict: int
  abs ≤ 10¹⁸ or float until, `Decimal`/`Fraction`/int
  more large for k/n is `InputError`; is calculated
  through a = z²/n that stable, become z float large
  side by side n giant and n denormal not
  meluap/crash; path internal always Z95 default),
  recall **segment** full (`segment_recall`),
  support+recall per class segment (`per_class`, class absent =
  support 0), `class_count`, support/recall minimum per class
  on fourth class template, `rolling_per_class` (window
  last each class), decision rotation, and commitment. **Content canary, locus, id canary, seed,
  and key HMAC never dikeluarkan** — field extra at
  outcome (e.g.. `content`, `locus`) ignored and not
  diteruskan; self-test its prove with sentinel.
- Commitment pool: HMAC-SHA256 on version pool + canary_seed +
  version set template, key **32–128 byte** non-degenerate (byte
  different ≥8, not (almost-)periodik; cap 128 checked
  before pemindaian periodik quadratic, become key giant
  rejected O(1), not DoS O(n²)) from env
  `CANARY_SHADOW_HMAC_KEY` (never from JSON input, not
  ever printed; env non-UTF8, empty, or key outside
  32–128 byte = exit 2 if used). Key that given
  explicit in-process (including `b""` empty) always
  is validated; only `key=None` that mean no key. Tie report to pool/seed that used — rotation
  seed change commitment — without opening its second. Without key,
  commitment `null` with status explicit
  `hmac_key_absent:...`, not hash plain that disguise become HMAC.
  Kustodi key and seed outside module. Env HMAC only read
  if commitment correct-correct made: env broken that not
  used not thwart evaluate shadow-only, but
  keberadaannya reported as warning `not used`.

## (b) Shadow registered

| Element | Value registered |
|---|---|
| Sampling random base | pi = 0.10 |
| Oversample edge | pi = 0.50 (5× rate base) |
| Weight IPW | 1/pi (random 10, edge 2) |
| Checkpoint sequential | N = 100, 200, …, 600 (cap) |
| HALT | (upper95 false-blocker > 0.05 **or** missed-critical point > 0.10) **and** ESS eligible metric that ≥ 30 — explicit, or proven from denominator/granularity/option combined if ESS dihilangkan (below) |
| GRADUATE | checkpoint N ≥ 300 **and** evidence HALT present **and** ESS fb/missed ≥ 100, label/prob ≥ 300 (ESS, not n) **and** support anti-degenerate (≥2 class label true, support class smallest ≥ 30, support outcome prob smallest ≥ 30, ≥2 value prob) **and** lower95 macro-F1 ≥ 0.88 **along with point macro-F1** **and** exact ≥ 0.85 **and** ECE ≤ 0.05 **and** Brier ≤ 0.10 **and** if outcome canary given: gate canary full below, without HALT |
| Gate canary (if outcome given) | labeled class **and** epoch, segment epoch last 20–25 (K) outcome, recall **segment** ≥ 0.80 (not rolling window 50), fourth class template present with support ≥ 5 **and** recall per class ≥ 0.80 |

- Seleksi `select_shadow(items, shadow_seed)`: item selected if
  `hash(shadow_seed, key)` uniform < pi(edge), key =
  `content_hash` (SHA-256 content item, must in all item if exists
  in one) if bound content, besides that `id`; deterministic and
  not dependent sequence input. Bound content, replace name id
  not change seleksi (grind id dead); without `content_hash`
  plan mengeluarkan warning explicit that id can in-grind.
  `edge` remain **deklarasi caller** and `shadow_seed` can
  in-grind before pencatatan — module cannot prove
  its second honest. Mitigasi process must: daftarkan seed + rule
  edge before item/outcome visible, then record
  `selection_binding` (SHA-256 seed+pi+population id/edge/
  content_hash) from output plan; change seed/edge/id/content
  its after change binding and detected audit. Record
  evaluation may carry `id`+`content_hash` berpasangan
  (duplicate rejected; **all-or-not** — binding partial
  rejected because record not bound can ditukar free) for
  tie record to item terseleksi;
  `pi`/`weight` that mismatch design rejected.
- **All metric from record is IPW Hajek weighted 1/pi**:
  false-blocker (only case correct-correct clean that eligible),
  missed-critical (only case correct-correct critical), exact,
  macro-F1 point (TP/FP/FN weighted per class), Brier, and ECE
  (bin weighted). No metric not-weighted from sample
  oversample — exact/ECE/macro not-weighted will bias to case
  edge that in-oversample 5×. `null` = not eligible.
  Reported also ESS `(sum w)²/sum(w²)` and denominator each
  metric. CI 95% false-blocker is aproksimasi konservatif
  (combined linearisasi Hajek and Wilson on n effective, is taken
  side more width) — **not CI sequential exact**: inspection
  repeatedly each 100 without correction alpha-spending make chance
  halt/graduate semu more large from nominal 5%. This known
  and accepted as heuristic, not is hidden.
- **Graduation degenerate no.** Record must not
  eligible false-blocker **and** missed-critical sekaligus
  (clean vs critical saling eksklusif; 300 record that same
  no longer fill second denominator). Label one class,
  prob constant/one outcome, and ECE 0 with Brier large
  (e.g.. prob 0.5) closed gate support + Brier in table.
  Outcome canary that given follow menggerbang full:
  bool without class, one class only, without epoch, segment
  < 20 or > K=25, recall segment < 0.80 (segment 100 with
  rolling recall 1 but recall segment 0.5 closed in here),
  class absent/support < 5/recall per class < 0.80 — its all
  never graduate (without outcome canary gate this
  not valid — ketiadaan evidence canary stated what
  its exists, not is considered recall good). N total large with
  ESS mungil never graduate: weight campur 2/10 make
  ESS far below n, and that digerbang ESS. ESS/support
  missing = not graduate (not error); lower95 without point
  macro-F1 = not graduate. Contradiction rejected exit 2:
  ESS > denominator, **ESS not eligible weight {2, 10}** at
  denominatornya (below minimum mixture ~5/9 denominator
  or in gap between value ESS that maybe — nyatakan ESS
  precision result count, not dibulatkan; ESS 299 at
  denominator 300 rejected), **ESS combined impossible** for
  one population weight that same (label ESS = N uniform
  side by side fb mixture; fb/missed mixture that berebut
  pond weight that same), **granularity estimate** not
  eligible denominatornya (uniform: estimate kelipatan exactly
  1/denominator — missed 0,095 at denominator uniform 100
  rejected; mixture: pembilang weight 10a+2c on candidate b
  that **tersaring kompatibel combined** only — label
  denominator 160 ESS 100 candidate b {10, 60} with prob
  b=30 force B=30, become exact that only eligible at b=60
  rejected; estimate stated precision, not dibulatkan),
  **denominator missing impossible** toward limit ESS+n:
  ESS mengurung denominator in ceil(ESS) ≤ den ≤
  min(n, floor(9·ESS/5)) (ESS ≥ 5/9·den minimum mixture),
  and option (den, b) that tersaring ESS exactly + limit
  below/exactly support (class × support smallest, 2 ×
  support outcome, one class mean den = support-nya,
  distinct/class/min support label 0 mean den = 0 —
  min support label computed 0 only for subset empty,
  not empty ≥ 1) +
  granularity estimate must kompatibel with one B
  population that same, fb/missed disjoint second pond —
  support 2×200 without denominator at n=300, ESS 99,5
  without denominator eligible which also, exact 0,951 with
  ESS 300 without denominator at n=300 (den terpaksa 300
  uniform), and label+prob ESS 600 without denominator
  side by side fb/missed mixture B=300 its all rejected;
  denominator exactly support below limit below
  support/metric rejected without requirement (round 9), including
  if denominator+ESS missing and estimate subsetnya
  no (prob not have estimate subset, label
  only exact): brier/ece side by side distinct 0 and
  macro/lower95 side by side class/min support label 0
  is `InputError`, not `CONTINUE`, also at n
  giant; support 0 alone valid (subset empty),
  support outcome prob 0 side by side brier/ece valid (one
  outcome absent),
  **exact vs macro impossible** (exact = 1 iff macro-F1 = 1,
  and limit defisit
  1-macro ≥ min_q max(2(1-exact), q)/(class true+q) for
  q class pred-only — exact 0.85 + macro 0.92 at 2 class
  rejected because defisit macro 0.08 < 0.15; valid also
  for lower95), **fb_eligible + missed_eligible
  > N** (disjoint, including limit below from ESS), support
  impossible, denominator > N, metric present with denominator
  0, lower95 > point, **upper95 below floor Wilson-nya**
  (upper95 computed = max(estimate + z·se, Wilson
  hi(estimate, ESS)) and Wilson hi rise toward estimate,
  fall toward ESS — without `fb_estimate` its floor floor
  estimate 0, z²/(ESS+z²), become upper95 0.01 at ESS 100
  rejected although estimate dihilangkan, floor 0,0370; without
  `fb_ess` ESS dikap denominatornya, or without denominator
  n is reduced limit below missed disjoint), ECE >
  sqrt(Brier), **Brier exact 0 with value prob different
  impossible** (Brier 0 mean prob = outcome in each record,
  become value prob only {0, 1}: distinct > 2 rejected,
  distinct exact 2 if second outcome present and exact 1
  if one outcome absent; Brier mungil > 0 with distinct
  3 remain valid), and evidence
  canary API impossible (recall segment 1 with recall class
  minimum 0.8 at 4 class; class_count < 4 with min
  support/recall not 0; **detected segment outside limit
  diskret two side** from min support + min recall on
  distribusi support 4 class — limit below minimasi
  Σ ceil(min_recall·t_i) with minimum support/recall
  exactly, become segment 5/min support 1/min recall 0.5
  force detected exact 4 and recall segment 0.6 rejected
  although ≥ min recall, segment 13/min recall 0.1 force
  detected ≥ 4; limit on from missed class minimum
  smallest that terwujud; min recall that not terwujud
  k/t which also rejected although without recall segment). HALT also
  need evidence ESS ≥ 30, but **menghilangkan ESS not
  menghindar** if fakta that stated its prove:
  ESS minimum mixture weight {2, 10} at denominator 54
  exact 30,0 (b=9 record weight 10), denominator 53 only
  29,446, denominator 100 = 55,559 — become upper95 0.90
  with `fb_eligible_n=54` without `fb_ess` is `HALT`,
  denominator 53 remain `CONTINUE` (control valid: ESS can
  29,446). Denominator more small also can prove
  through granularity estimate (missed 27/53 at
  denominator 53 only eligible b=0/53, ESS 53) or option
  combined one population (label uniform menutupi n force
  ESS subset = denominatornya); evidence is calculated as ESS
  minimum on b that kompatibel option subset terenumerasi,
  pair fb/missed disjoint second pond, and intersection
  interval B label/prob. Metric extreme from denominator
  mungil that not prove ESS enough, or
  denominator+ESS same-same missing, is `CONTINUE`
  (not yet proven), not HALT and not safe — graduate
  remain closed without ESS explicit.
- **Override metrics not overwrite computed.** If `records`
  exists, metric/ESS explicit that present must match with result
  count IPW (tolerance 1e-6) and denominator/support same
  exactly; that conflict rejected. That match in tolerance
  also **not used** — decision always using value
  computed, become difference tolerance cannot shift metric
  pass threshold. `metrics` only fill that cannot
  is calculated records, terutama lower95 macro-F1.
- Decision only in checkpoint: outside kelipatan 100 status
  always `CONTINUE` any its metric, including metric extreme
  before 100 and metric perfect in 350. Limit HALT strict
  (exact 0.05 / exact 0.10 not halt); limit graduation
  inklusif (tolerance float 1e-12 for metric computed exact in
  limit). HALT defeat GRADUATE. In cap 600 without graduation
  → `STOP_NO_GRADUATION`; 600 < N ≤ 10¹⁸ → `CAP_EXCEEDED`
  (graduate outside design registered not is admitted); N above
  cap int in-process 10¹⁸ → `InputError` (pattern cap that same
  with number/seed/epoch/k-n Wilson; denominator, support,
  and injeksi rotation also limited 10¹⁸ — int giant
  in-process not crash limit digit int→str/Overflow float).
  Metric that missing not fabricate decision.
- **Lower95 macro-F1 not is calculated in here** — must given
  from outside with method registered (e.g.. bootstrap); without that
  graduation cannot tercapai from record only. ECE peka
  toward choice bin; 10 bin width-same is konvensi module
  this.

## CLI

```sh
python3 scripts/canary_shadow.py plan --input plan.json
python3 scripts/canary_shadow.py evaluate --input eval.json
python3 scripts/canary_shadow.py --self-test
```

`--input -` read stdin. Input broken — JSON not valid, key
duplicate in level which also, `NaN`/`Infinity`/number meluap
(`1e999`, int giant), surrogate Unicode in key/value which also,
nesting > 64 level (including that will triggering RecursionError),
list JSON > 100.000 element / object > 1.024 key / total node
> 2.000.000 (cap width anti-amplifikasi pemindaian; width
checked before child dimasukkan stack),
env HMAC non-UTF8/empty/outside 32–128 byte/degenerate (if
used; env exists but not used = warning, including
env empty),
type wrong (bool not int,
`metrics` not object), key not known, seed canary weak,
seed canary = shadow, epoch descending, window besides 50,
record fb+missed simultaneously, metric/ESS/support contradictory,
value in
outside range, file missing — exit 2 with message clean without
traceback (echo value input in message error cut 64 char
and not crash for int/kontainer giant — int above
10¹⁸ diringkas count bit-nya — become key/id/number giant
not membanjiri stderr; n JSON 19 digit above 10¹⁸
rejected cap int in-process that same, exit 2). Path
in-process receive subclass type base as value
its plain (round 11–13 above, including dict berkunci
non-string, `Fraction`/`Decimal` property override,
and subclass `__getattribute__` explode; object spoof
property `__class__` not subclass original and rejected
clean);
structure in-process
`build_plan`/`build_evaluate` more in from 64 level
or more than 2.000.000 node (cap JSON that same,
including structure self-referential) rejected `InputError`.
Decision `HALT`/`STOP_NO_GRADUATION` not error:
exit 0, decision in JSON.

Example input plan (seed example berformat correct, **not** seed
original — do not used):

```json
{"canary_seed": "9f2c41a87bd305e6c19a4f72d8b6503e17a9c4d2f608b53e91a7c3d5f20486b9",
 "shadow_seed": "shadow-2026-12",
 "pool_version": "pool-v1", "canary_count": 20,
 "injections_since_rotation": 3, "days_since_rotation": 3,
 "shadow_items": [{"id": "job-1", "edge": true},
                  {"id": "job-2", "edge": false}]}
```

Example input evaluate (metric complete with ESS/support; or
`records` for is calculated IPW). Example this statused `CONTINUE`,
not `GRADUATE`: segment canary only 3 outcome (< 20, class
not complete) although metric shadow pass — gate canary
indeed work so:

```json
{"canary": {"pool_version": "pool-v1",
            "canary_seed": "9f2c41a87bd305e6c19a4f72d8b6503e17a9c4d2f608b53e91a7c3d5f20486b9",
            "outcomes": [
              {"detected": true, "kelas": "off_by_one", "epoch": 3},
              {"detected": true, "kelas": "stale_version", "epoch": 3},
              {"detected": false, "kelas": "inverted_guard", "epoch": 3}]},
 "shadow": {"metrics": {"n": 300, "fb_upper95": 0.04,
                        "missed_critical": 0.05,
                        "macro_f1_lower95": 0.90, "macro_f1": 0.92,
                        "exact": 0.95, "ece": 0.03, "brier": 0.05,
                        "fb_eligible_n": 100,
                        "missed_eligible_n": 100,
                        "label_n": 300, "prob_n": 300,
                        "fb_ess": 100, "missed_ess": 100,
                        "label_ess": 300, "prob_ess": 300,
                        "label_class_count": 2,
                        "label_min_class_support": 100,
                        "prob_min_outcome_support": 100,
                        "prob_distinct_count": 10}}}
```

## That not yet exists

Penyisipan canary to antrean/packet real; penyimpanan seed, key,
and history outcome; penjadwal rotation; label shadow dual-human
(alpha ≥ 0.75); canary AST-mutated from code production; test
leak diskriminator on template this; correction sequential
(alpha-spending) for CI; penegakan process pendaftaran
seed/rule edge before binding recorded (grind before
pencatatan cannot is prevented module); calibration empiris all
threshold, ESS, and support minimum. Check option subset exactly
limited enumerasi (range denominator from ESS ≤ 20.000,
pair option fb/missed ≤ 400.000, denominator+ESS missing
limit on denominatornya — exact_den/cap disjoint — ≤
1.000, kelebihan support segment canary for DP limit
below ≤ 1.000): outside that only limit analitik need that
ditegakkan (denominator exactly below limit below
support/metric remain rejected analitik in all size) —
its region far outside cap graduate 600 /
segment graduate 20–25, but contradiction metrics-only
giant in there can pass as `CAP_EXCEEDED`/`CONTINUE`,
not rejected. Floor Wilson without ESS using kap ESS
(denominator, or n is reduced limit below missed), not
ESS maximum that kompatibel combined exactly — requirement need,
not enough. Evidence ESS HALT without ESS mensyaratkan
denominator present: denominator+ESS same-same missing not
HALT from granularity estimate only (estimate rasional
that force denominator large can pass `CONTINUE`;
graduate remain closed), and pair fb/missed that
denominator+ESS-nya missing only menyumbang combined
interval B to evidence that (requirement need, not pair
disjoint exactly), become partial evidence combined can
missed as `CONTINUE`. Check Brier only for Brier exact 0; Brier that
dibulatkan to 0 from value mungil > 0 will rejected if
distinct-nya > 2, become nyatakan Brier precision. `wilson_ci`
receive z `Decimal`/`Fraction`/int large only through
konversi float (precision above float not retained;
meluap float = (0, 1), underflow = (p, p)), and k/n
`Decimal`/`Fraction` not accepted.
