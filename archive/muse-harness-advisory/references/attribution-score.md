# Score atribusi multi-defect (attribution score) — antrean batch67

Implementation: `scripts/attribution_score.py` (stdlib only, Python
3.10+), registered in self-test `scripts/ci_calibration.py`.
`attribution_score.py score berkas.json` print report JSON
**compact one line** ber-cap output 64 million character
(EGM10-M1, below); `--self-test` run
its inspection itself.

## Problem

Verdict that correct not yet mean atribusi that correct. At bundle
with beberapa defect that ditanam (graft 2–4 defect + distractor),
judge can return TIDAK VALID sambil menunjuk criterion, file,
or location that wrong — or finding one defect and melewatkan
its remainder. Scorer this judge penunjukan that itself: prediction defect
dicocokkan to ground truth, and that mismatch reported, not
discarded silent-silent.

## Rule matching

Sepasang (prediction, gold) only may dicocokkan if **all**
terpenuhi:

1. `file` identical exactly;
2. IoU span ≥ threshold (default 0.5). Span is `[early, final]`
   **inklusif** in unit that consistent (number line or offset —
   caller that memastikan its consistency; scorer not tahu). IoU
   is calculated exact as `Fraction` and threshold is compared as
   Fraction desimalnya, become span giant that IoU float-nya
   membulat to threshold (exact below 0.5 readable 0.5) not pass
   false;
3. exists label prediction that equivalent with label gold. Label =
   primary (`criterion`/`primary`) + `secondary` (multi-label).
   Equivalence only from `equivalence_classes` that given
   caller; without class, only label identical that match. Representative
   canonical sebuah class is member its smallest after sort
   canonical (permutation class/member not its change), and metric
   per-code is calculated on code canonical.

Matching is assignment bipartite that memaksimalkan count
pair eligible more first, then meminimalkan total cost
`cost_label + alpha * (1 - IoU) - epsilon_blocker`, with
`cost_label` = level primary 0 (primary–primary equivalent), 0.25
(primary one side equivalent secondary side other), or 0.5 (only
secondary–secondary), **is reduced reward TP on label intersection**:
code canonical `c` bernilai `0.4/(P_c+G_c)`, with `P_c`/`G_c` total
appearance label that in all prediction/gold **all bundle**
(akuntansi global). Cost pair can negative.

Reward TP this replace penalty symmetric-difference round 3
that **buta composition** (finding EGM3-A): prediction less-secondary
(FN) series with prediction complete+secondary garbage (FP) at
`|XOR|` that same, and pemenang its draw can reverse only because
name label its garbage, score follow change. Akuntansi its global label
garbage counted FP entah its prediction match or not match (except
ter-suppress), whereas label gold that only dibawa prediction
complete become TP if prediction that that match and FP+FN if it
that lose — that distinguishing choice is TP that diraih, not
count XOR, and name label garbage not enter cost at all.
Weight `1/(P_c+G_c)` is marginal macro-F1 code that
(`F1_c = 2·TP_c/(P_c+G_c)` at akuntansi raw without suppression),
diskalakan so that TP code langka (`P_c+G_c=2`) bernilai 0.2, yaitu
FP+FN that is avoided (2 × 0.1); TP code that often appear bernilai
more small bagi macro-F1. Prediction clean vs ber-garbage with
intersection TP that same indeed series in a way akuntansi (per-code-nya
identical in second choice). Prediction and gold is sorted canonical
signature structural (file, span, blocker-first, count label,
specificity, count + feature specificity/reward
ancestor/descendant precedence, size class equivalence
**exact** + feature its member, multiset reward label), then content
label (primary/secondary) as pemutus free-sequence — id
only after content identical — before matching/suppression,
and finding that **identical exactly** (file, span, blocker, primary,
secondary) in-dedup berbagi one slot matching: assignment
bipartite berkapasitas **unit per finding ground-truth and per
prediction**, become duplicate exact not become two TP and one
prediction not mencocokkan two gold (duplicate non-representative remain
is judged FP/FN/suppression full). Weight pair match exactly
(exact) = **1.0**; kontribusi suppression didiskon **0.5 < 1**
(benefit series + value slot assignment suppression). Sequence process
bundle also canonical: mark structural full per defect +
**multiset relation internal bundle** (pair eligible match and
eligible suppression along with level/IoU/reward/blocker-nya) + digest
content bundle as pemutus free-sequence last — pool
budget global that jenuh not depend sequence input bundle
**without `bundle_id` sekalipun** (finding EGM7-B2: mark old
that only calculating ancestor/descendant series, sequence process
falling to id positional, score aggregate reverse follow
permutation bundle), report remain sequence input. Multiset
feature/reward/content enter mark as **digest berukuran
remain** (EGM8: tuple feature ancestor/class ribuan element and
tuple reward 64 Fraction make comparison sort comparable
factor label/relation per comparison); sequence digest not
sequence leksikografis its content and tabrakan digest (blake2b 16
byte) ignored. Kualifikasi: digest content using name label,
become renaming can change sequence process bundle that
structural+its relation series exactly when pool jenuh; permutation
never its change. Series cost decided
feature structural invariant renaming/id, not name label, not
sequence input, and not id automatic positional: (i) credit epsilon
konsekuensi suppression (max 4e-10) — prediction that if match can
menyerap prediction other that not match (relation
equivalence/`precedence_pairs` + IoU to parent and gold parent;
its benefit FP primary that missing, secondary that become
TP/terduplikasi, false blocker that terhindari) didahulukan,
because pemenang series determine whether that lose absorbed or
become false blocker (finding EGM4: DATA vs CODE+[TEST] series
cost exactly, `false_blockers` reverse follow permutation input
without id); (ii) epsilon count label (5e-12/label, that labeled
more sedikit more clean); digit series benefit + composition
(below); new content label as pemutus free-sequence
last. Credit epsilon that
**jenuh** for benefit large — `B/(B+0.01)` make benefit 50
vs 40 report absorbed same-same membulat to credit terskala
that same and pemenang reverse follow permutation (finding
EGM6, `false_blockers` 41 vs 51) — therefore benefit suppression
is calculated **exact as Fraction ter-diskon 0.5** and
dikodekan as digit integer below cost Hungarian
terkuantisasi, diskalakan KPK denominator value that present
(benefit sub-mikro also exact: 0.9·10⁻⁶ + 0.9·10⁻⁶ defeat
10⁻⁶ + 0), followed digit **composition benefit** leksikografik —
false blocker absorbed terbanyak, count absorbed, TP
secondary tergabung, garbage secondary tersedikit, duplicate
secondary absorbed — then rank key pair (mark
structural + content label). Composition must: total benefit can
series exactly (1/5) with composition different, candidate A
menyerap false blocker and candidate B menyerap penalty label
senilai same, and series that first falling to id positional
so that `false_blockers` reverse 1 vs 2 follow permutation
without id (finding EGM7-B1); false blocker didahulukan is
decision explicit that equal to epsilon series blocker.
Basis each digit exceed total penalty maximum digit that
on all pair assignment, become sequence digit
**leksikografik between pair**, not only per pair
(digit old can meluber: two pair berpenalti maximum
defeat difference cost one kuantum — EGM7-M1). Series
terkuantisasi decided benefit + composition exact terbesar,
not sequence input/id positional, sebesar any its benefit.
Kualifikasi digit: KPK denominator above 1024 bit falling to
scale 10²⁴ (difference total benefit below ~10⁻²¹ can wrong
urut) — EGM8: limit this valid always, not only component
berkerja large, because KPK denominator benefit can growing
ribuan bit from many denominator prima although its component
small and perkalian int its giant itself work not
terbebankan. EGM11-B3 closing its source in hulu: all
count `Fraction` benefit credit, value slot suppression,
reward intersection label, and goal DP/local diskalakan repeat
to grid 10²⁴ so denominator result pass 256 bit
(denominator weight is count appearance code; 540 code
berhitungan prima first make benefit berpenyebut 5523
bit, +3.19 second gcd int giant not terbebankan pool).
Below 256 bit count remain exact — case series small and
sub-mikro not change; in its on error scale repeat
≤0.5·10⁻²⁴ per penjumlahan, kualifikasi ~10⁻²¹ that same. Replace name label
garbage not change pemenang or score during
benefit/composition/structural its distinguishing, permutation input
not change result, and sequence report follow sequence
canonical that.

**Series blocker is decided explicit** (note EGM3, hierarki
epsilon EGM4): `epsilon_blocker` = 1e-9 per side blocker (prediction
blocker and/or gold blocker), above credit suppression + epsilon
count label (count its second < 1e-9). At cost that series
(difference < 1e-9 is considered series), prediction blocker that dicocokkan
— that not match is non-blocker, not false blocker — and
gold blocker that dicocokkan — that missed is non-blocker.
Outside epsilon series that, blocker not dimension cost: prediction
non-blocker labeled/location more good remain can defeat
prediction blocker.
Is solved with algoritme Hungarian **rectangular** original
O(min(n,m)² · max(n,m)) on **submatriks eligible** (line/column
without edge eligible discarded) that dipecah **component conflict**
bipartite (component separate independent exactly; diagonal
800×800 = 800 component 1×1 done moment) — side that more
small become line (transpose if prediction more many
than gold), without mem-pad matrix to square and without
dummy: edge not-eligible berbiaya BIG memprioritaskan
kardinalitas maximum, new cost eligible minimum. Edge candidate built **sparse through index label/file**
(EGM8-B3: matrix cost 1000×1000 label disjoint ber-63
secondary first pay intersection label sejuta pair = 25
second before IoU/cap had time check, and matrix
benefit/composition/rank its dense ber-reset per bundle;
now label disjoint = zero edge candidate, check IoU integer
mendahului intersection label, intersection in-cache per pair mark
hand label, and enumerasi + edge/intersection that correct-correct
built charged **pool construction global 4 million unit**
per unit before built — above remainder pool rejected
fail-closed). Bebangan intersection per cache-miss is
**3 × min(count label prediction, gold) pair mark
hand aktual that** (iteration side small + lookup weight +
count `Fraction` on intersection), not flat-flat label
bundle (EGM10-B1: filler 1-label interesting flat-flat fall
to ~10 so that 34 bundle 80×80 ber-64 label + 920 filler
pass pool even though count `Fraction` intersection 63 label per
pair proceed 23,3 second; now form that rejected
pool construction ~2.8 second and 1 bundle that same remain
accepted). Pattern flat-flat that same in relation internal
mark bundle also deleted: estimate base relation checked
before signature built, then intersection
prediction–gold, intersection secondary–parent, and digest reward
secondary charged per unit aktual that same
(3 × min label second side; digest secondary
3 × count secondary-nya) before built — pass
remainder pool relation degradasinya marker size + pool
exhausted, not digest `Fraction` not terbebankan. Total work Hungarian Σ min²·max per component
charged **pool matching global entire input 20 million
unit** (EGM8-B4: cap per bundle first make 250 bundle
200×200 dense each below cap but totalnya
~270 second; now bundle that menghabiskan pool rejected
before Hungarian-nya, rejection dini when component growing
pass remainder pool when edge built) **rejected fail-closed
exit 2** (matrix eligible dense 800×800 = 512 million unit,
> 100 second loop Python — EGM7-M2), not is judged slow
silent-silent: broken bundle or kurangi defect per bundle.
Konsekuensi honest cap this: matching dense above ~271×271
one bundle, or total dense equivalent in many bundle,
rejected although first accepted slow. Mem-pad to square make case rectangular
like 500 prediction × 2 gold kubik 500³; form rectangular
its finishing in count milidetik. Not greedy
(greedy sequence-input can merebut gold that the only match for
prediction other) and not brute-force (only oracle self-test for n
small, is compared on matrix random ber-seed remain, including
form rectangular width/high and edge not-eligible). Cost
diskalakan to int with factor 10¹²; difference cost below 10⁻¹²
unit can series (kualifikasi scale: alpha that very small make
difference location below resolusi that not terbedakan).

## Suppression duplicate pasca-matching (dedup exact only, without dedup buta)

**No dedup buta before matching** — only dedup finding
that identical exactly (kapasitas unit, above). Dedup pra-matching
that buta toward gold menelan defect that actually different:
two defect ber-span same coded different that same-same registered
`specificity` is judged separuh although its prediction exactly, and chain
overlap overlap transitif A–B–C menelan C. Therefore matching
proceed on all prediction **different** more first (sadar-gold),
and duplicate ditangani its after through matching/FP:

- Prediction that **match** to gold which also never discarded.
  Two prediction that each match to gold different — including
  ber-span same, coded equivalent, or terhubung pair
  precedence — its second is judged full.
- Pemenang on one gold elected cost label+location matching, not
  precedence: prediction generic ber-location exactly not discarded demi
  prediction specific that shift.
- After matching, prediction **not match** may in-suppress
  (reported in `deduped_predicted` with `kept_id` + `reason`,
  not is calculated FP) only if it label pesaing on defect that same
  with prediction that **match**: file same, IoU span ≥ threshold
  toward prediction match that **and toward gold its parent** (N3 —
  without requirement gold, span shift berantai can IoU ≥ threshold to
  prediction match that itself shift from gold, but only 0.25
  to gold-nya; that defect other, not duplicate), primary different, and
  wrong one from (a) primary equivalent (`reason: equivalence`), or
  (b) pair explicit `precedence_pairs: [[generic, specific], …]`
  state primary-nya generic from primary parent
  (`reason: precedence_pair`). Relation pair this closed
  transitif **only until depth dmax=2** (EGM6: `[A,B]` +
  `[B,C]` mean A generic from C and may ter-suppress
  directly by parent C that match, but chain 3 step
  not mengimplikasikan suppression — daftarkan pair
  its directly if is desired; remain must pass requirement IoU to
  parent + gold parent; `parameters` menggemakan pair
  terkanonisasi sorted + `precedence_depth_cap` + audit).
  Closure full without cap **quadratic** (chain 2000 pair =
  2.001.000 pair closure; hub 1000 generic → MID → 1000
  specific = 1.002.000 pair from 2000 pair input),
  become DAG precedence is proven asiklik with **Tarjan SCC**
  iteratif, ancestor each specific in-precompute depth ≤ 2
  as **tuple sorted** (iteration free `PYTHONHASHSEED`,
  EGM13-M1; keanggotaan only used audit sample limited),
  pair
  > 8192 / closure > 65536 pair / work construction ancestor
  above cap rejected fail-closed, and **audit subsumption
  sample deterministic** (stride on closure sorted + sample
  negative arithmetic index, without random/hash) memverifikasi
  lookup toward BFS depth ≤ dmax along with invariant
  depth sample ≤ dmax at every input. That not
  transitif is its suppression: never through prediction
  ter-suppress other.
- If beberapa parent match memenuhi requirement, assignment **all**
  prediction ter-suppress to its parent elected **together (joint)**,
  not greedy sekuensial per prediction (finding EGM3-B): choice
  parent prediction first can menghabiskan slot label that
  is needed prediction second — label that already tergabung not
  giving TP second — so that optimum together missed although each
  step greedy visible best when that. Goal its together value
  slot label tergabung: slot (parent, label secondary new outside
  label parent itself) bernilai reward TP `0.4/(P_c+G_c)` if
  its label belonging gold parent and penalty FP `0.2/(P_c+G_c)` if
  not, is calculated **once per slot** although beberapa prediction
  ter-suppress mengaktifkannya to parent that same; series value
  decided count IoU to gold parent, count IoU to parent, count
  specificity parent tertransformasi `s/(1+s)`, then tie-break
  **structural slot TP teraktifkan terbanyak and slot FP
  teraktifkan tersedikit**, new tuple key content parent
  smallest (file, span, blocker, primary, secondary; id
  last) according to sequence canonical ter-suppress. Tie-break
  TP/FP must mendahului key parent (finding EGM5): value slot
  weighted can series exactly between assignment 2 TP + 1 FP and
  1 TP + 2 FP (denominator appearance code different), and
  `kept_id` positional/explicit adversarial flip choice
  parent and score per-code/micro follow permutation input. Sequence goal
  that same used DP exact, pencarian local (key early
  greedy/pairwise/IoU, candidate and delta move, comparison
  final), choice one item, and pemangkasan dominasi: option
  that terdominasi in all context (slot positive extra / slot
  negative that is avoided + tie-break not more bad;
  slot-set identical only menyisakan tie-break best)
  dipangkas more first, and requirement slot its extra prove
  pendominasi never more bad TP/FP-nya in context
  which also (extra pendominasi without slot FP, extra
  terdominasi without slot TP).
  Value slot assignment together didiskon 0.5 < exact 1.0 in a way
  uniform (sequence optimum not change). Construction option
  suppression itself diindeks per primary canonical parent and
  its estimate — Σ item candidate parent × (12 + 6×|secondary
  item|) + sort option per item, berfaktor stage
  construction/trim slot-identical/component/table local —
  charged pool construction global **before option built**
  (EGM8-B2: 200 parent + 200 generic ber-63 secondary first
  14,6 second construction/trim/table outside pool which also,
  cap 500 ~91 second; now rejected fail-closed above remainder
  pool, TP/FP/value slot option is calculated once when construction
  and is stored, table local diestimasi before built and
  slotnya diremap local component). EGM17: TP/FP/value slot
  diagregat per (item, label secondary that already dimiliki
  parent, label secondary belonging gold parent), become count
  Fraction value proceed once per mark parent/gold different
  — not per option × label (28 thousand option ber-63 secondary from
  input ~0.1 MB first 1.76 million add Fraction, ~6–8
  second/RSS ~204–216 MB, because factor label old 2 melewatkan
  hash slot + component + table per label; now factor label 6
  and form that rejected cap memory below). Cap memory option
  per bundle Σ candidate × (1 + |secondary|) ≤ 262.144 unit
  checked from aggregate count candidate before one option also
  built (EGM17-B2: 210 thousand option ber-1 secondary from input
  ~0.08 MB first RSS ~342 MB even though estimate its work pass
  pool — pool membebankan work, not memory that living
  simultaneously; case valid 340×660 option secondary-0 = 224.400 unit
  remain accepted, form exact in limit cap measured RSS
  ≤ ~225 MB/≤ ~2.5 second; candidate that finally tersaring
  file/IoU follow counted cap, price fail-closed-nya).
  Assignment together
  is solved **exact** per component conflict
  (prediction ter-suppress that berbagi slot) with DP
  parent-pointer on set slot teraktifkan, during remainder
  **pool budget work global entire input** not terlampaui
  — one pool DP/local/trim/credit series for all component
  conflict all bundle, not in-reset per component/bundle
  (budget per component only make total work not limited
  follow count component). Work **real** that is calculated:
  transition = state layer × count option item (budget old
  state × item melewatkan factor option and penyalinan tuple
  choice — n=25 beropsi 16 pass budget old but proceed
  puluhan second), work slot per transition, **work mask sebesar
  bit-length mask slot** (operation OR/AND/hash mask int giant
  per transition berbiaya comparable bit-length-nya — mask
  quadratic if slot very many; mask built through
  bytearray, not `sum(1 << s)`), pengurutan rank
  state, construction mask per option, and state kumulatif
  all layer including size mask its key. Label per defect
  limited primary + secondary ≤ 64 and span ≤ 128 bit so that
  slot per option/mask and arithmetic IoU not explode from one
  defect giant (in its on input rejected fail-closed).
  Component outside budget using pencarian local together
  bounded pool global that same (assignment early
  greedy/pairwise/IoU/bergilir sejauh budget memungkinkan,
  move one prediction until optimum local or budget
  evaluation exhausted; pool local exhausted = option structural best
  per item with sequence goal that same; component 500×500
  done in count second, not berjam-hour) that **not
  dijamin optimum global** — see kejujuran heuristic.
- Registrasi `specificity`/`precedence` **only not triggering
  suppression** — rank specificity not relation generic→specific
  on sepasang code. Its second only tie-break pemilihan parent
  suppression. End `precedence_pairs` and key specificity
  dikanonisasi through `equivalence_classes`: member class inheriting
  specificity/pair its representative; specificity that conflict in
  in one class, pair duplicate/overturned/siklus/equivalent
  rejected fail-closed.
- Direction pair asimetris: generic that lose from specific that
  match absorbed (specific correct mengimplikasikan generic), but
  specific not match beside generic that match remain FP/false
  blocker (generic correct not mengimplikasikan specific).
- Primary identical that overlap overlap not in-suppress (report
  double coded same hit FP), and if no parent that match
  no suppression at all — all that not match is FP.
- Secondary prediction ter-suppress merged to label its parent
  **only** for akuntansi per-code (after matching; not
  change kelayakan or cost pair, and never make
  `label_exact_match` correct). Primary that ter-suppress not
  merged.

## Metric

- Per-code precision/recall/F1 on label canonical: at pair
  match, label intersection = TP, label prediction-only = FP, label
  gold-only = FN; prediction not match = FP all its label, gold not
  match = FN all its label. Macro-F1 = flat-flat F1 all code that
  appear (None if no code at all — not 1.0 false);
  micro also reported.
- Strict bundle exact-match: all gold ketemu **and** zero prediction
  not match (with thus also zero false blocker; false blocker =
  prediction not match with `blocker: true`, reported separate in
  `false_blockers`). Distractor non-blocker remain damaging strict
  because it prediction not match, but not is calculated false blocker.
- `label_exact_match` more strict and **not komposit**: primary
  canonical each pair match must same, set label canonical
  prediction match that **itself** (without secondary combined from
  prediction ter-suppress) identical with gold, **and** zero prediction
  ter-suppress in bundle. Secondary that only complete through
  penggabungan suppression remain can credit TP per-code, but not
  label-exact, and report generic extra that absorbed remain
  report extra. Primary/secondary that tertukar also not
  label-exact although himpunannya same and per-code-nya TP full.
  Bundle can strict-exact without label-exact (e.g.. primary prediction
  = secondary gold, or exists report absorbed). Decision explicit:
  `label_exact_match` (and strict) judge **label only** —
  ketidakcocokan flag blocker at pair that match (prediction
  non-blocker on gold blocker or sebaliknya) not its damaging,
  and span that only pass threshold IoU not span identical also
  not; blocker only is judged through `false_blockers` for prediction
  not match.
- `unmatched_predicted` and `unmatched_gold` always reported per
  bundle along with criterion, file, and span-nya.

## Kejujuran heuristic — read before using its number

- **Threshold IoU 0.5 and alpha (default 1.0) is heuristic antrean
  batch67, not standar.** Not is taken from literatur, not
  is calibrated on data bundle real, and no evidence 0.5 is
  limit that exact for span defect in harness this. Number 0.5
  dipinjam from konvensi loose detection object; span line defect
  not box object. Cost label 0 / 0.25 / 0.5 same its arbitrary
  (cannot changed caller; its change mean change code).
  Scale reward TP 0.4 and penalty FP slot suppression 0.2 same
  its arbitrary: weight relative between code is lowered from marginal
  macro-F1 akuntansi raw, but scale its absolute toward
  level primary/alpha is choice heuristic, and weight
  is calculated from appearance raw before suppression (suppression that
  memaafkan primary change denominator akuntansi actually), become
  matching not claimed optimum macro-F1 exactly if
  level/location/suppression follow menukar.
  Threshold/alpha can changed (`alpha`, `iou_threshold` in input or
  `--alpha`/`--iou-threshold` in CLI) precisely because not yet exists base
  for membekukannya — report always print parameter that
  used in `parameters`.
- **Equivalence classes, specificity, and precedence_pairs is
  input caller, not correctness scorer.** Class that too
  loose menggelembungkan score; pair generic→specific that wrong
  menyerap FP that should is calculated. Scorer only menegakkan
  consistency its shape (class not overlap overlap, pair
  asiklik, and its as) and that suppression never throw away
  prediction that match to gold.
- **Span inklusif is konvensi scorer this.** Ground truth that
  recorded as range half-open `[early, final)` must
  dikonversi caller before is judged; scorer cannot mendeteksi
  konvensi that wrong, and IoU-nya will shift silent-silent.
- **Score this not yet is validated toward assessment human** on
  atribusi judge that real. Self-test prove arithmetic and
  assignment-nya (Hungarian = brute-force for n small, graft 2–4
  defect + distractor, equivalence, multi-label, suppression
  pasca-matching P1–P4, N1 reward TP + N2 parent sadar-secondary +
  N3 gate IoU to gold (each on all permutation inputnya),
  A series composition/renaming label garbage + weight global langka vs
  often, B assignment suppression together defeat greedy
  (renaming id parent/specificity, all permutation), EGM4 series
  DATA vs CODE+[TEST] without id/renaming + budget DP real,
  parent-pointer vs brute-force, trim dominasi, local bounded
  work 200×200, EGM5 series suppression 2 TP + 1 FP vs 1 TP + 2 FP
  (without id + renaming id, consistent DP/local/trim) +
  budget global between component + mask bit-length/limit label
  + Hungarian rectangular vs brute-force, EGM6 saturasi credit
  50 vs 40 (24 permutation block + 30 shuffle) + all 720
  permutation case small + shuffle 50× case large multi-bundle
  score identical + dedup exact kapasitas unit + DAG precedence
  Tarjan/dmax=2/ancestor tuple sorted/audit deterministic/cap closure
  hub+chain, EGM7 composition benefit series 1/5 (24 permutation
  without id + id explicit adversarial) + saturasi pool
  2 bundle × 1000 prediction without bundle_id (permutation bundle +
  back prediction) + id mixture explicit/automatic two sequence
  + digit series leksikografik/sub-mikro exact + cap Hungarian
  dense 800×800/component diagonal 800 + size class exact +
  crash fail-closed (int giant, nesting 100 thousand, lone
  surrogate), series blocker explicit, closure transitif
  precedence_pairs, label_exact
  non-komposit + blocker different, IoU Fraction span giant, scale
  cost, primary tertukar, IoU exact in limit), not that its metric
  measuring quality atribusi that actually.
- Assignment suppression together exact only until pool budget
  work real DP **global entire input** (transition state ×
  option + work slot/mask bit-length + state kumulatif; all
  component/bundle berbagi pool that same, component diproses
  sequence canonical); in its on pencarian local bounded pool
  global that same can stop in optimum local (or
  kehabisan budget evaluation, then choice structural best
  per item) that not optimum together. Bundle graft 2–4 defect
  far below budget that, but input adversarial with
  many prediction ter-suppress that berbagi slot — or very
  many bundle/component menengah — can melampauinya, and
  bundle that diproses belakangan (sequence process canonical mark
  structural + relation internal + content bundle, not sequence
  input — saturasi pool not flip score follow
  permutation bundle) getting remainder pool that more small.
  Credit series konsekuensi suppression is potensi penyerapan
  (prediction that is calculated can only match to gold other at
  assignment final) and only is calculated for pair edge
  candidate matching (EGM16-B1: benefit entire parent x gold
  that not used matching — 660 SPEC + 340 GEN identical,
  precedence GEN->SPECi, 660 thousand entry + dict gate full
  from input 0.17 MB = 11,97 second/RSS 576 MB — no longer
  built; gate file+IoU is calculated on-the-fly per entry
  absorbed at gold its edge); if estimate benefit its edge
  (factor puluhan per entry: 24 + 8/entry absorbed +
  4/label calon TP) melampaui remainder pool credit global or
  cap 65536 entry it is calculated without gate gold (composition
  TP/garbage from calon secondary as is), and if work
  base its group itself melampaui remainder pool credit +
  benefit + its composition zero for bundle that, series decided
  key content label — permutation remain not flip score,
  but renaming label can, at bundle that pool-nya
  exhausted and its structural series exactly. It only cut off series
  below epsilon blocker, not mengklaim optimum
  matching+suppression together.
- **Scope cap/pool honest (EGM8 + EGM9 + EGM10 + EGM11).** All pool work
  is global entire input and not in-reset per
  bundle/component: matching Hungarian 20 million unit,
  construction edge/option 4 million, relation internal mark bundle
  600 thousand (alokasi sequence (digest content, `bundle_id`); in
  on pool relation terdegradasi marker size and
  degradasi that menghabiskan remainder pool relation, bundle
  next directly marker without construction — alokasi
  that make permutation bundle not change bundle which
  that terdegradasi, including bundle ber-content exactly same
  ber-`bundle_id` explicit different that first series digest
  so that score per-`bundle_id` reverse permutation when
  pool relation+credit jenuh — EGM12-B1), credit series 2 million
  (benefit only edge candidate matching, factor puluhan per
  entry + cap 65536 entry; above pool/cap without gate gold,
  candidate base above pool zero — EGM16-B1), construction
  option suppression terkalibrasi 12/option + 6/label secondary +
  sort option per item + aggregate Fraction per mark parent/gold
  + cap memory option 262.144 unit per bundle pra-construction
  (EGM17), DP transition/slot/state,
  local 3 million,
  trim berpasangan 200 thousand; is added cap linear total
  defect 100 thousand, total label 1 million, total character string
  8 million, file 64 MiB, closure precedence 65536. Work that
  first leak outside pool which also — loop secondary credit
  (46,5 second class 400, ~290 second cap 1000), construction
  option/trim/table suppression (14,6 second 200+200 GEN63, ~91
  second cap 500), intersection label matrix cost (25 second
  1000×1000 disjoint, ~21 minute 50 bundle), cap Hungarian
  per bundle (250 bundle 200×200 ~270 second), construction
  list candidate relation/credit before check estimate pool
  (EGM9: precedence [A{i}, B] 500 A{i} + 500 B per bundle
  250.500 tuple/bundle, 99 bundle 8.4 second pool relation
  intact; pattern same credit series 5.9 second), intersection label
  matching/relation charged flat-flat label that ditarik
  fall filler 1-label (EGM10-B1: 34 bundle 80×80 ber-64
  label + 920 filler accepted 23,3 second) — now diestimasi
  from aggregate count before list candidate built
  and rejected fail-closed or
  terdegradasi deterministic after work comparable pool +
  phase linear ber-cap, orde second in VM this (measured: B1
  rejected ~0.5 second, B2 ~0.1 second, B3 1000×1000 disjoint
  is judged ~1.1 second, B4 rejected ~6 second after two
  matching dense valid menghabiskan pool). That not janji
  below ten second for all input valid terburuk:
  input that menjenuhkan cap label 1 million sekaligus beberapa
  pool can belasan second in VM this; that is promised only
  no again work superlinear not terbebankan that
  growing follow count bundle/component/label outside
  pool/cap above. Input dense valid above pool (matching
  dense > ~271×271 total equivalent, option suppression candidate ×
  (1 + secondary) above cap memory 262.144 unit per bundle,
  edge candidate very many) rejected exit 2 and must
  dipecah bundle-nya — that price fail-closed-nya, stated
  as is.
- **Output CLI compact ber-cap (EGM10-M1).** Report printed
  JSON compact one line (`separators` dense, without
  indent — `indent=2` first mengamplifikasi report dense
  label become 204 MB / RSS ~2 GB; at probe synthetic
  2000 defect × 64 label compact 3.2× more small from
  indent). Above cap 64 million character (cap remain)
  rejected fail-closed exit 2 without JSON partial (broken
  bundle-nya). Encode elected from estimate total report
  pra-scoring (limit on serialization: label canonical +
  `per_code` + `parameters` + string raw weighted
  repetition + `kept_id` terpanjang × count prediction +
  overhead structural): estimate ≤ cap using encode C
  **once way** (`json.dumps`, EGM14-M1; stringnya
  proven ≤ cap), estimate above cap using encode
  streaming one lintasan ber-cap that stop so
  cap terlampaui without building string intact and without
  write any (EGM15) — `iterencode` two lintasan
  old (count + write chunk demi chunk) on report
  48 million character measured 14,9 second/RSS 390 MB, and
  `dumps` without requirement on amplifikasi representative canonical
  building string ~470 MB before rejected (below).
  Report valid below cap that its estimate berlebih
  remain tercetak exactly same through path streaming.
- **Estimate per_code pra-scoring + message error truncated
  (EGM11-B1/B2).** Cap output old new ketahuan after
  dict report built: 15625 prediction ber-63 secondary
  distinct (label 1 million) building ~1 million entry
  `per_code` during 12,6 second/RSS 658 MB then exit 2.
  Now estimate size entry `per_code` (code canonical
  distinct × overhead JSON 104 character + long code
  ter-escape) is calculated in pra-scan and rejected
  fail-closed above 32 million character (separuh cap
  output) **before** validation bundle/scoring/
  `per_code_out` built, with gate exact that same
  before `per_code_out` built; form breaker above
  now rejected ~0.2 second. Code distinct that finally
  not enter `per_code` (primary generic ter-suppress)
  follow counted — this cap distinct/estimate fail-closed,
  not size report exact. Message error also no longer
  pass cap that: key foreign/duplicate/span/value
  giant first printed intact to stderr (4 million key foreign
  = 46,9 MB/10,6 second including sort-nya; one key
  60 million character = 60 MB) — now all message only
  load count + example truncated ≤80 character (key
  foreign is calculated without sort), berukuran ratusan character
  how many also large inputnya.
- **Estimate label representative canonical pra-scoring (EGM15).**
  Estimate `per_code` distinct not see repetition
  representative class equivalence per defect: 9 class representative
  512 character beranggota short `Z0..Z8` × 100 bundle ×
  1000 prediction ber-secondary `Z0..Z8` pass all cap
  input (member short, 9 code distinct, label 1 million)
  but report menggemakan representative 512 in `labels` each
  defect — string serialization ~470 MB, RSS 613 MB, 8.2
  second, new rejected cap output after scoring +
  `dumps`. Now pra-scan that same calculating long
  representative canonical ter-escape per appearance label
  **distinct per defect** (exactly set `labels`
  unmatched and limit on `matched_labels` intersection,
  including secondary combined defect ter-suppress;
  secondary sekelas menyatu to one representative, not
  is calculated per member) and reject fail-closed above
  cap output 64 million character **before** validation
  bundle/scoring — form breaker above now rejected
  ~0.8 second including parse input 13,7 MB. Estimate
  calculating second side gold+predicted and label match
  in second sisinya, become report that actually in
  below cap can follow tertolak: price fail-closed
  estimate, stated as is. Amplifikasi
  serialization other that not rejected estimate this
  (representative terulang in `parameters`
  specificity/pair, `kept_id` long terulang in
  `deduped_predicted`) limited encode streaming
  ber-cap above: stop in cap, memory serialization
  limited cap + one chunk, stdout remain empty.
- **File specific + count Fraction sorted + write report
  (EGM12-B2/M1/M2).** Cap file 64 MiB ditegakkan at
  read binary limited (total most many cap + 1 byte),
  not `st_size`: symlink to `/dev/zero` (st_size 0) first
  read without limit until `MemoryError` exit 1 and FIFO
  without author menggantung — now its second exit 2 fast
  (`os.open` `O_NONBLOCK`; FIFO that its author already
  opening remain read until EOF, author that new
  coming belakangan not ditunggu, and author that
  opening then silent/menetes without EOF ber-timeout read
  total 30 second EGM15 — `select` without timeout first
  menggantung its during). Count `Fraction`
  that diskalakan repeat to grid 10²⁴ depend sequence
  penjumlahan, become secondary/intersection label/slot diiterasi
  **sorted** — first secondary mark credit `frozenset`
  make benefit credit different between process follow
  `PYTHONHASHSEED`. `OSError` when write report
  (`BrokenPipeError` pipa closed, `ENOSPC` `/dev/full`,
  including that new fail in flush shutdown) become
  exit 2 + message stderr small (fd that fail disenyapkan
  to `/dev/null` so that flush shutdown not its change
  become exit 120), not traceback exit 1/120; JSON partial
  that already terlanjur written before failure in
  middle streaming cannot ditarik back.
- **Encoding output + amplifikasi parse + ancestors
  sorted (EGM13-B1/B2/M1).** Report JSON now
  `ensure_ascii=True` (pure ASCII `\uXXXX`): label
  non-ASCII in stdout ber-encoding ascii
  (`PYTHONIOENCODING=ascii`) first `UnicodeEncodeError` in
  middle streaming after JSON partial written +
  traceback exit 1, and summary self-test ber-em dash
  follow explode; now report intact exit 0, print
  summary/error checked encoding-nya before write
  (not load -> `backslashreplace` intact, without partial),
  and `UnicodeEncodeError` write any exit 2. Cap byte
  input only not membatasi amplifikasi parse: 10 million
  `[]` (30 MB) first building 10 million list empty (RSS
  814 MB) before cap bundle reject — now token
  structural JSON (`{` `[` `,` outside string) ber-cap
  2.2 million at pra-scan byte **before** `json.loads`
  (above kebutuhan valid maximum counted ~1.97 million
  token: 2048 bundle + 100 thousand defect + 1 million label +
  class/specificity/pair maximum sekaligus),
  rejected exit 2 with memory limited cap token;
  parenthesis/koma inside string not is calculated (quote
  ter-escape not closing string). Cap token that only
  not membatasi object k:v: object 2.2 million entry
  (koma+parenthesis pas below cap) first ter-parse become dict
  giant RSS 729 MB before key foreign rejected — now
  kolon outside string (entry object) ber-cap separate
  722.544 at pra-scan that same (EGM14-B1),
  terkalibrasi kebutuhan valid maximum exactly (100 thousand
  defect × 7 key + 2048 bundle × 3 key + specificity
  16384 + key level on; valid maximum 722.535 kolon
  remain pass), in its on rejected exit 2 before parse
  with memory limited. Pra-scan its exactly also
  no longer loop Python per byte on run backslash
  before quote (EGM15 minor: run 20 million backslash
  first 1.7 second, now ~0.1 second window `rstrip` C
  membesar; segment outside string short is calculated
  directly without four `bytes.count`). Ancestors precedence
  now tuple sorted and iteration ancestor credit/derived
  suppression/slot frozenset is sorted — sequence candidate
  absorbed no longer follow `PYTHONHASHSEED`,
  so that count `Fraction` benefit between entry
  absorbed (scale repeat grid 10²⁴) free hashseed.
- Scorer not gate: exit 0 mean succeed is judged, how much also
  bad its metric. Exit 2 specific input broken (fail-closed: JSON
  broken or nested too in (nesting 100 thousand),
  key JSON duplicate in level which also, key not known,
  type wrong, span overturned, id explicit duplicate, class
  equivalence overlap overlap, pair precedence conflict,
  flag CLI duplicate (`--alpha`/`--iou-threshold` two times),
  alpha/threshold/specificity outside range **including int
  giant** (specificity max 10¹⁵; first `OverflowError` exit
  1), **lone surrogate** in string which also (first
  `UnicodeEncodeError` when print exit 1), work matching/
  construction above pool, report compact above cap
  output, estimate per_code + label canonical above cap
  pra-scoring, token structural + entry object JSON in
  on cap pra-scan byte, timeout read FIFO, file
  missing — EGM7-B4/EGM10/EGM11/EGM13/EGM14/EGM15; message errornya
  itself truncated count+long, EGM11-B2). Decision
  pass/fail on metric is belonging caller.

## Format input

See docstring `scripts/attribution_score.py` for schema complete
and example. Form concise: object with `bundles` (each bundle
`gold` + `predicted`), or one bundle directly as
`gold` + `predicted` level on; key global optional
`equivalence_classes`, `specificity` **or** `precedence`,
`precedence_pairs` (pair explicit `[generic, specific]`, closed
transitif until depth dmax=2, max 8192 pair / 65536
pair closure), `alpha`,
`iou_threshold`. Each defect: `criterion`/`primary`, `secondary`
optional (primary + secondary ≤ 64 label, total label
entire input ≤ 1 million, string ≤ 512 character), `file`,
`span` (final ≤ 128 bit), `blocker` optional (default true),
`id` optional. Id/`bundle_id` automatic **evade
tabrakan id explicit** and melekat at content that same free
permutation (sequence digest content canonical, not leksikografis
content): mixture id explicit `pred-2`/`bundle-2` + without id
accepted in sequence which also (first accepted/rejected alternating
follow sequence — EGM7-B3). Digest content bundle for
`bundle_id` automatic load id defect as pemutus series
content (EGM11 minor: bundle ber-content exactly same ber-id defect
explicit different first series digest so that pair
`bundle_id`/id defect reverse follow permutation bundle).
