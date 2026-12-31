#!/usr/bin/env python3
"""Score atribusi multi-defect: prediction vs ground truth (antrean batch67).

Judge whether judge/examiner menunjuk defect that Correct — criterion,
file, and location — not sekadar verdict that correct. One bundle can
load many defect (graft 2-4 defect + distractor is case test
its main); matching prediction <-> ground truth is assignment
bipartite minimum-cost that is solved with algoritme Hungarian
rectangular original O(min(n,m)^2 * max(n,m)) (potensial, not greedy,
not brute-force — brute-force only used in --self-test for
n small as oracle; matrix NOT in-pad to square, become
1000 prediction x 1 gold not become kubik 1000^3).

Requirement sepasang (prediction, gold) MAY dicocokkan (all must):
  1. file exactly the same (string `file` identical);
  2. IoU span >= threshold (default 0.5). Span = [early, final] INKLUSIF
     in unit that consistent (number line or offset); long =
     final-early+1. IoU is calculated exact as Fraction and threshold
     is compared as Fraction desimalnya, become span giant
     that IoU float-nya membulat to threshold (e.g.. exact below 0.5
     readable 0.5) not pass false;
  3. criterion match: exists label prediction that equivalent with label
     gold. Label = primary (`criterion`/`primary`) + `secondary`
     (multi-label). Equivalence from `equivalence_classes` that
     given caller — without class, only label identical that match.

Cost pair that eligible (more small = more good; can negative):
  cost_label + alpha * (1 - IoU) - epsilon_blocker
  cost_label = level_primary
                - count reward TP on label canonical intersection
  reward TP code c = 0.4 / (P_c + G_c)
  level_primary = 0    primary prediction equivalent primary gold
                    0.25 primary wrong one side equivalent secondary
                         side other
                    0.5  only secondary-secondary that equivalent
P_c/G_c is total appearance label canonical c in ALL prediction/
gold ALL bundle (akuntansi global, is calculated before matching).
This replace penalty symmetric-difference round 3 that buta
composition: prediction less-secondary (FN) series with prediction
complete+secondary garbage (FP) at |XOR| that same, and pemenang
its draw can reverse only because name label its garbage — score follow
change. Akuntansi its global: label garbage counted FP entah
its prediction match or not match (except ter-suppress), whereas
label gold that only dibawa prediction complete become TP if
prediction that that match and FP+FN if it that lose; that
distinguishing choice is TP that diraih, not count XOR.
Weight 1/(P_c+G_c) is marginal macro-F1 code c (F1_c =
2*TP_c/(P_c+G_c) at akuntansi raw without suppression), diskalakan
so that TP code langka (P_c+G_c=2) bernilai 0.2 = two error label
(FP+FN that is avoided) x 0.1; TP code that often appear bernilai
more small bagi macro-F1. Prediction clean vs ber-garbage with
intersection TP that same indeed series in a way akuntansi (per-code-nya
identical: garbage FP in second choice) — series that decided feature
structural invariant renaming/id, NOT name label garbage and not
id automatic positional: (i) credit epsilon konsekuensi suppression —
prediction that if match can menyerap prediction other that not match
(relation equivalence/precedence_pairs + IoU to parent and gold parent;
benefit akuntansinya FP primary that missing, secondary that become
TP/terduplikasi, and false blocker that terhindari) didahulukan,
because choice pemenang series determine whether that lose absorbed
or become false blocker (EGM4: DATA vs CODE+[TEST] series cost,
false_blockers reverse follow sequence input without id); (ii)
epsilon count label (prediction/gold labeled more sedikit more
clean at series akuntansi); digit series benefit + composition
(see below); new content label as pemutus free-sequence
last. Key sequence canonical prediction+gold is mark
structural then content label (id only after content identical), become
replace name label garbage not change pemenang or
score during benefit/composition/structural its distinguishing, and
permutation input not change result.
epsilon_blocker = 1e-9 per
side blocker (prediction blocker and/or gold blocker): decision
explicit series blocker — at cost that series (difference < 1e-9
is considered series), prediction blocker that dicocokkan (that not match
is non-blocker, not false blocker) and gold blocker that
dicocokkan (that missed is non-blocker). Blocker not
dimension cost besides epsilon series this.
Assignment memaksimalkan Count pair eligible more first, new
meminimalkan total cost (edge not-eligible is given cost BIG that more
large from total cost eligible maximum that maybe, become minimisasi
total automatic meminimalkan count edge BIG). Threshold IoU 0.5 and alpha
(default 1.0) is HEURISTIK antrean batch67 — not standar, not yet
terkalibrasi; see references/attribution-score.md. Cost diskalakan
to int with factor 10^12 for Hungarian exact: difference cost in
below 10^-12 unit cost can series (kualifikasi scale — alpha that
very small make difference location below resolusi that not
terbedakan).

No dedup BUTA before matching, but exists sort canonical
+ dedup finding Exact before scoring (EGM6): prediction/gold
is sorted signature structural (without id/name label) and
finding that identical exactly (file, span, blocker, primary,
secondary) berbagi ONE slot matching — kapasitas unit per
finding ground-truth and per prediction in assignment bipartite
Hungarian, become duplicate exact not become two TP and one
prediction not mencocokkan two gold. Duplicate non-representative remain
is judged full after matching (ter-suppress, or FP/FN).
Matching remain sadar-gold for defect that different: two
prediction different that each match to gold different not
ever discarded, and pemenang on one gold elected cost
label+location, not precedence that throw away match location
exactly. Weight pair match exactly (exact) = 1.0; kontribusi
suppression didiskon 0.5 < 1 (benefit series + value slot), become
report absorbed never bernilai equivalent finding exact.
Series cost terkuantisasi — including series consequence SATURASI credit
epsilon suppression B/(B+0.01) that difference benefit its large falling
below scale int/float (EGM6: 50 vs 40 report absorbed
reverse follow permutation) — decided digit series leksikografik
below cost Hungarian: total benefit suppression Exact (Fraction
ter-diskon, diskalakan KPK its denominator — benefit sub-mikro also
exact), then COMPOSITION benefit (false blocker absorbed, count
absorbed, TP secondary, -garbage secondary, duplicate secondary;
EGM7 B1: benefit series 1/5 ber-composition different first flip
false_blockers 1 vs 2 follow permutation without id), then
rank key pair (mark structural + content label). Basis
each digit exceed total penalty maximum digit that on all
pair, become its order leksikografik between pair, not
only per pair (EGM7 M1). Not sequence input/id positional.
Sequence process bundle also canonical (mark structural full +
multiset relation internal bundle + digest content bundle as
pemutus free-sequence last; multiset feature/reward/content
enter mark as digest berukuran remain so that comparison
sort not comparable factor label/relation — sequence digest
not sequence leksikografis its content, tabrakan digest ignored)
so that saturasi pool budget global not depend sequence
input bundle without bundle_id sekalipun (EGM7 B2); alokasi
pool relation + sequence process cut off series digest content with
bundle_id (EGM12 B1: bundle identical ber-bundle_id explicit
different first kebagian relation/credit follow sequence input and
score per-bundle_id reverse permutation when pool jenuh);
report remain sequence input. Edge candidate matching built sparse
through index label/file (check IoU integer before intersection
label; matrix cost/benefit/composition/rank dense not
ever built — EGM8 B3), dikecilkan to component conflict;
work Hungarian total component charged pool matching
Global entire input 20 million unit (not cap fresh per
bundle — EGM8 B4: 250 bundle 200x200 dense first ~270 second),
above remainder pool rejected fail-closed (matrix eligible dense
800x800, EGM7 M2). After matching, prediction NOT match may
in-suppress (reported `deduped_predicted`, not false positive)
only if it label pesaing on defect that equal to prediction that
Match: file same, IoU span >= threshold toward prediction match that
And toward gold its parent (N3 — without requirement gold, span can
shift berantai: IoU >= threshold to prediction match that itself
shift from gold, but only 0.25 to gold-nya; that defect other,
not duplicate), primary different, And wrong one from:
  (a) primary-nya equivalent with primary prediction match; or
  (b) pair explicit `precedence_pairs` [generic, specific]
      state primary-nya generic from primary prediction match.
      Relation pair this closed transitif Only until
      depth dmax=2 (EGM6): [A,B] + [B,C] mean A generic
      from C and may ter-suppress directly by parent C that
      match, but chain 3 step not mengimplikasikan
      suppression (caller mendaftarkan pair its directly if
      its desiring). Closure full without cap quadratic
      (chain/hub pair), become pair/closure/work
      construction ancestor ber-cap fail-closed, asiklik
      is proven Tarjan SCC, ancestor in-precompute for
      tuple sorted (iteration free hashseed), and audit
      subsumption sample deterministic
      memverifikasi invariant depth <= dmax. Remain must
      pass requirement IoU to parent + gold parent; suppression NOT
      transitif through prediction ter-suppress other.
If beberapa parent match memenuhi requirement, assignment ALL
prediction ter-suppress to its parent elected Together (joint), not
greedy sekuensial per prediction: choice parent prediction first can
menghabiskan slot label that is needed prediction second (label that
already tergabung not giving TP second), so that optimum together
missed although each step greedy visible best when that. Goal
its together is value slot label tergabung: slot (parent, label
secondary new that not yet exists in label parent itself) bernilai
reward TP 0.4/(P_c+G_c) if its label belonging gold parent, and penalty
FP 0.2/(P_c+G_c) if not; slot that diaktifkan beberapa prediction
ter-suppress to parent that same is calculated ONCE (combined set).
Series value decided count IoU to gold parent, count IoU to parent,
count specificity parent (ditransformasi s/(1+s)), then tie-break
STRUCTURAL count slot TP teraktifkan terbanyak and slot FP
teraktifkan tersedikit, new tuple id parent smallest according to
sequence canonical ter-suppress. Tie-break TP/FP must mendahului
kept_id: value slot weighted can series exactly between assignment
2 TP + 1 FP and 1 TP + 2 FP (denominator appearance code different),
and kept_id — apalagi id automatic positional for parent without
id — flip choice follow permutation input, score per-code/
micro follow reverse (EGM5). Sequence that same used DP exact,
pencarian local, and pemangkasan dominasi (option terdominasi not
ever more good TP/FP-nya in context which also). Assignment
together this is solved exact per component conflict (prediction
ter-suppress that berbagi slot) with DP on set slot
teraktifkan, during budget work Real DP not terlampaui:
perkiraan transition = state per layer x count option item that
(not only state x item — option per item and penyalinan tuple
choice is work dominan that first not counted: n=25
beropsi 16 pass budget old but proceed puluhan second),
is added work slot per transition, work mask sebesar bit-length
mask slot (operation int giant per transition not free —
mask quadratic if slot very many), pengurutan rank
state, and state kumulatif for parent-pointer DP.
Budget that Global for entire input (all component all
bundle berbagi one pool DP/local/trim/credit series/
matching/construction/relation), not in-reset per component/
bundle — many component menengah no longer each
menghabiskan budget full. Work construction that first
leak outside pool which also now diestimasi before built
and charged pool construction global 4 million unit
(enumerasi edge candidate matching + edge/intersection signature
label per unit, construction option suppression + trim slot +
component + table local — EGM8 B2/B3, estimate option
terkalibrasi 12/option + 6/label secondary + sort option per
item EGM17 (factor label EGM16 sebesar 2 melewatkan hash
slot + component + table per label: 28 thousand option ber-63
secondary from input ~0.1 MB proceed ~6-8 second/RSS
~204-216 MB) and cap memory option per bundle
Sigma candidate x (1 + secondary) <= 262144 unit checked
before option built (210 thousand option ber-1 secondary first
RSS ~342 MB); TP/FP/value slot option diagregat per
(item, label secondary that absorbed parent, label TP
gold) so that loop Fraction per option x label missing —
above cap/remainder pool rejected fail-closed), loop
credit suppression only calculating benefit pair edge
candidate matching (not entire parent x gold — EGM16 B1:
660 thousand entry not terpakai 11,97 second/RSS 576 MB) with
gate on-the-fly without dict gate full, charged factor
puluhan per entry + cap entry to pool credit (above pool/
cap degradasi without gate gold, candidate base above pool
credit zero), and relation internal
mark bundle charged pool relation global 600 thousand unit
with alokasi sequence (digest content, bundle_id) (above pool
marker
size; estimate pair candidate relation/credit from
aggregate count Before list candidate built and
degradasi relation menghabiskan remainder poolnya — EGM9 B1/M1,
construction candidate first leak repeatedly per bundle with
pool intact). Intersection label matching + relation internal
charged per pair signature AKTUAL sebesar
3 x min(count label second side) Before intersection/count
Fraction/digest-nya built — not flat-flat label
bundle (EGM10 B1: filler 1-label interesting flat-flat fall
so that 34 bundle 80x80 ber-64 label + 920 filler pass
pool construction even though work Fraction intersection 63 label
per pair proceed 23,3 second; flat-flat not used
again in second path that, and above remainder pool relation
degradasinya marker size + pool exhausted). Label per
defect limited (primary + secondary
<= 64), total appearance label entire input <= 1 million,
string label/file/id <= 512 character, and total character
string defect <= 8 million, so that phase linear per label/character
not explode from cap per defect x total defect. Option that
terdominasi in all context (slot positive extra / slot negative
that is avoided + tie-break not more bad) dipangkas before
DP/local. Component that melampaui budget using pencarian
local together bounded work global that same (start from
greedy/pairwise/IoU sejauh budget memungkinkan, move one
prediction until optimum local or budget exhausted; budget
local global exhausted = choice structural best per item) —
path backup that NOT dijamin optimum global and stated
as is in references/attribution-score.md.
Registrasi `specificity`/`precedence` only NOT triggering suppression —
rank specificity not relation generic->specific on sepasang
code (two defect different ber-span same that its code same-same
registered specificity is two defect, not one). Direction (b)
asimetris with deliberately: generic that lose from specific that match
absorbed (specific correct mengimplikasikan generic), but specific
not match beside generic that match remain false positive
(generic correct not mengimplikasikan specific). Primary identical that
overlap overlap also NOT in-suppress: report double coded same
hit penalty FP. Secondary prediction ter-suppress merged to label
prediction match Only for akuntansi per-code (penggabungan after
matching — not change kelayakan/cost pair, and NOT
ever make label_exact_match correct; see below).
Prediction not match other always false positive, including that lose
from gold that same without relation explicit/equivalence.

Metric per-code (code = label canonical; representative class equivalence =
member smallest after sort canonical): on pair match, label intersection =
TP, label prediction-only = FP, label gold-only = FN; prediction not
match = FP all its label, gold not match = FN all its label.
precision/recall/F1 per code + macro-F1 (flat-flat F1 all code that
appear) + micro. Strict bundle exact-match: all gold ketemu And zero
prediction not match (that mean also zero false blocker; false
blocker = prediction not match with blocker=true, reported
separate). `label_exact_match` more strict again and NOT
komposit: primary canonical each pair match must same, set
label canonical prediction match that Itself (without secondary combined
from prediction ter-suppress) identical with gold, And zero prediction
ter-suppress in bundle — secondary that only complete through
penggabungan suppression remain can credit TP per-code, but not
label-exact, and report generic extra that absorbed remain report
extra. Primary/secondary that tertukar also not label-exact although
himpunannya same. Decision explicit: label_exact_match (and
strict) judge LABEL only — ketidakcocokan flag blocker at
pair that match (prediction non-blocker on gold blocker or
sebaliknya) NOT its damaging, and span that only pass threshold IoU
not span identical also not; blocker only is judged through
false_blockers for prediction not match. Prediction/gold that
mismatch always reported per bundle (unmatched_*), never
discarded silent-silent.

Format input JSON (key not known rejected — fail-closed):

  {
    "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
    "specificity": {"K-CODE-01": 10, "K-GEN-01": 1},
    "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
    "alpha": 1.0,
    "iou_threshold": 0.5,
    "bundles": [
      {"bundle_id": "B1",
       "gold":      [{"id": "g1", "criterion": "K-CODE-01",
                      "secondary": ["K-TEST-03"],
                      "file": "a.py", "span": [10, 20],
                      "blocker": true}],
       "predicted": [{"id": "p1", "primary": "K-CODE-01",
                      "file": "a.py", "span": [11, 19]}]}
    ]
  }

Form one bundle without "bundles" also accepted: {"gold": [...],
"predicted": [...], ...kunci global yang sama...}. `precedence`
(list code from most specific) is alternative `specificity`
(its second sekaligus rejected); its second only rank (tie-break
pemilihan parent suppression), not trigger dedup. `precedence_pairs`
is list pair explicit [generic, specific] — the only
relation precedence that triggering suppression pasca-matching, closed
transitif only until depth dmax=2 (closure [A,B]+[B,C] =>
A generic from C, chain 3 step not; `parameters`
menggemakan pair terkanonisasi sorted + depth cap + audit
subsumption); pair duplicate/overturned/siklus (Tarjan
SCC)/equivalent rejected, and pair > 8192 / closure depth
<= 2 > 65536 pair / work construction ancestor above cap
rejected fail-closed (closure without cap quadratic). Bundle >
2048, total member equivalence_classes > 16384, and entry
specificity/precedence > 16384 also rejected. End pair and key
specificity dikanonisasi through equivalence_classes (member class
inheriting specificity/pair its representative; specificity that conflict
inside one class rejected). `id`/`bundle_id` optional: id
automatic evade tabrakan id explicit (mixture
"pred-2" explicit + without id accepted in sequence which also) and
melekat at content that same free permutation (sequence digest
content canonical, not positional — EGM7 B3/EGM8), `blocker`
default true, `secondary` default [] (primary + secondary
max 64 label per defect, total label max 1 million, string
max 512 character, span max 128 bit, specificity max
1e15).

Usage:
  python3 attribution_score.py score berkas.json [--alpha X]
                                                 [--iou-threshold Y]
  python3 attribution_score.py --self-test

Report CLI printed JSON COMPACT one line (without indent —
EGM10 M1: indent=2 mengamplifikasi report dense label
become 204 MB / RSS ~2 GB) and ber-cap
MAX_OUTPUT_CHARS character: above cap rejected fail-closed
exit 2 without JSON partial (broken bundle-nya). EGM15:
estimate report pra-scoring calculating long representative
canonical ter-escape per appearance label distinct per defect
(9 class representative 512 beranggota short Z0..Z8 x 100 bundle x
1000 prediction first building string serialization ~470 MB /
RSS 613 MB during 8.2 second new rejected cap output;
estimate per_code distinct EGM11 only see 9 code) and
its reject before scoring above cap output; encode
report then elected from estimate total report
pra-scoring — limit on <= cap using encode C once
way (EGM14 M1), in its on encode streaming ber-cap
stop so cap terlampaui without building string intact
and without write any to stdout, so that amplifikasi
serialization other (parameters/kept_id terulang) also
limited cap + one chunk. EGM11 B1: estimate size entry per_code
(code canonical distinct x overhead JSON + long code)
is calculated in pra-scan and rejected fail-closed above
32 million character Before scoring/per_code_out built —
cap output old new ketahuan after dict report
giant built (15625 prediction ber-63 secondary distinct,
label 1 million: 12,6 second/RSS 658 MB then exit 2). Message
error also cut count+its long (EGM11 B2: key
foreign/duplicate/span no longer printed intact to stderr),
count Fraction benefit/value slot/reward intersection/DP
diskalakan repeat to grid 10^24 if its denominator pass
256 bit (EGM11 B3: denominator prima sequentially no longer
growing ribuan bit not terbebankan; below threshold that
remain exact, error scale repeat < ~10^-21), and digest content
bundle for bundle_id automatic load id defect as
pemutus series content (permutation bundle ber-content same ber-id
defect different no longer flip pair bundle_id/id).
EGM12: cap file input ditegakkan at read binary limited
MAX_INPUT_BYTES + 1 byte, not st_size (symlink /dev/zero
first MemoryError exit 1, FIFO without author hang; now
exit 2 fast, author FIFO that new coming belakangan
not ditunggu), count Fraction secondary/intersection/slot
diiterasi sorted so that scale repeat grid not depend
sequence frozenset/PYTHONHASHSEED, and OSError write report
(BrokenPipeError/ENOSPC, including flush shutdown) become
exit 2 + message stderr small, not traceback exit 1/120.
EGM13: report JSON ensure_ascii=True (label non-ASCII in
stdout ber-encoding ascii first UnicodeEncodeError in middle
streaming = JSON partial + traceback exit 1; now report
pure ASCII \\uXXXX and UnicodeEncodeError write any
exit 2), token structural JSON ({ [ , outside string)
ber-cap MAX_JSON_STRUCTURAL_TOKENS at pra-scan byte
Before json.loads (10 million [] 30 MB first RSS 814 MB
before cap bundle had time reject; now rejected exit 2
with memory limited cap token), and ancestors precedence
tuple sorted (not frozenset) + iteration ancestor credit
sorted — sequence candidate absorbed no longer follow
PYTHONHASHSEED so that count Fraction benefit between
entry absorbed free hashseed.
EGM14: kolon (entry object k:v) outside string ber-cap
separate MAX_JSON_OBJECT_ENTRIES at pra-scan that
same — cap token structural only membiarkan object 2.2 million
entry k:v (koma+parenthesis pas below cap) ter-parse become
dict giant (RSS 729 MB measured reviewer) before key
foreign rejected; cap entry terkalibrasi kebutuhan valid maximum
(100 thousand defect x 7 key + 2048 bundle x 3 key +
specificity 16384 + key level on) so that input valid
maximum remain pass, in its on rejected exit 2 before
parse with memory limited. Report JSON in-encode C
once way (json.dumps) then its long checked cap that
same before written — iterencode two lintasan (count +
write) on report 48 million character first 14,9 second/RSS
390 MB measured reviewer.
EGM15: amplifikasi output representative canonical equivalence
closed estimate label pra-scoring + encode streaming
ber-cap above; FIFO berpenulis that not kunjung
sending data/EOF now ber-timeout read total
MAX_INPUT_READ_TIMEOUT_SECONDS (first select without timeout
menggantung its during), and pra-scan token calculating
run backslash before quote with window rstrip C
membesar + segment outside string short is calculated directly
(run 20 million backslash first 1.7 second loop Python per
byte; quote ter-escape/run long now comparable work C).

Exit: 0 = succeed is judged (metric bad NOT failure script — this
scorer, not gate); 2 = input broken/not valid (fail-closed:
JSON broken/too in nested, key JSON duplicate, type wrong,
key not known, span overturned, id explicit duplicate, class
equivalence overlap overlap, alpha/threshold/specificity outside
range including int giant, lone surrogate, work matching/
construction above pool global, total label/string above
cap, report compact above cap output, estimate label
canonical above cap pra-scoring, token structural
+ entry object JSON above cap pra-scan, timeout read
FIFO, file missing —
EGM7 B4: no crash exit 1 for
class-class that). Stdlib only, Python 3.10+.
"""
import hashlib
import json
import math
import os
import select
import sys
import time
from fractions import Fraction
from pathlib import Path

DEFAULT_IOU_THRESHOLD = 0.5
DEFAULT_ALPHA = 1.0
MAX_ALPHA = 1000.0
MAX_DEFECTS_PER_SIDE = 1000
# Label per defect (primary + secondary) limited: secondary not
# limited make slot suppression per option — and mask DP on slot
# that — explode from one defect (mask int giant, work quadratic
# bit-length-nya). 64 far above kebutuhan criterion judge real;
# in its on input rejected fail-closed, not is judged slow.
MAX_LABELS_PER_DEFECT = 64
# Total appearance label (primary + secondary all defect all
# bundle) + total character string defect also ber-cap global
# (EGM8): phase linear per label (validation, weight global, mark,
# info label, akuntansi per-code) proceed beberapa times on
# total that, become cap per defect x cap total defect only
# (100000 x 64 = 6.4 million label) make phase "linear" that
# itself puluhan second. Above cap input rejected fail-closed
# from pra-scan long list raw, before validation.
MAX_TOTAL_LABELS = 1000000
MAX_TOTAL_STRING_CHARS = 8000000
# String label/file/id is code/path short; string giant
# make comparison sort/hash/strip comparable its long in
# many phase. Above cap rejected fail-closed.
MAX_STRING_LENGTH = 512
# Span is number line/offset: value outside 64 bit not location
# real, and int giant make arithmetic Fraction IoU quadratic
# bit-length. Span giant 10^30 (~100 bit) in self-test remain valid.
MAX_SPAN_BIT_LENGTH = 128
# Cost float -> int for Hungarian exact. 10^12: difference cost
# >= 10^-12 terbedakan; below that can series (kualifikasi scale).
# With alpha <= 1000 cost eligible max ~1000,5 -> terskala ~10^15,
# and BIG in _optimal_matching ~10^18 for n=1000 — int Python
# exact and inf Hungarian is calculated from matrix, become safe.
_COST_SCALE = 10 ** 12
# Reward TP per label intersection: _TP_REWARD_SCALE / (P_c + G_c) with
# P_c/G_c total appearance global code c (all bundle). Scale 0.4
# make TP langka (P_c+G_c=2) bernilai 0.2 = FP+FN that is avoided
# (2 x 0.1, unit error label old). Penalty FP slot suppression
# separuhnya per denominator that same: one error label.
_TP_REWARD_SCALE = 0.4
_FP_PENALTY_SCALE = 0.2
# Weight code not known (denominator 1): constant together so that
# dict.get default not building Fraction new per label
# (default argument dievaluasi each call — 640 thousand label
# mean 1.28 million construction Fraction sia-sia, EGM8).
_BOBOT_DEFAULT = (Fraction(1, 5), Fraction(1, 10))
# Constant Fraction together: Fraction(str(x)) per entry loop
# credit/suppression pay parse string + regex per entry
# (sejuta entry = second-second sia-sia, EGM8).
_FALSE_BLOCKER_FRACTION = Fraction(1, 5)
_SUPPRESSION_DISCOUNT_FRACTION = Fraction(1, 2)
# Epsilon series blocker: prediction/gold blocker didahulukan dicocokkan
# at cost series; difference cost < epsilon this is considered series.
_BLOCKER_TIE_EPSILON = 1e-9
# Hierarki epsilon series below blocker (count its second < 1e-9,
# become blocker remain win on series other): credit konsekuensi
# suppression max 4e-10 (prediction that if match menyerap prediction
# other that not match — that lose not become FP/false blocker),
# then epsilon count label 5e-12/label (max 10 label counted).
# Its second feature structural invariant renaming label/id: benefit
# suppression is calculated from relation + weight akuntansi label that
# absorbed, not name its label; id only pemutus series last.
_SUPPRESSION_TIE_EPSILON = 4e-10
_LABEL_COUNT_TIE_EPSILON = 5e-12
# Weight evade one false blocker in benefit suppression series
# (unit that equal to penalty FP label langka 0.2).
_FALSE_BLOCKER_TIE_WEIGHT = 0.2
# Budget work calculation credit suppression series (group prediction x
# group gold x group absorbed); in its on credit using potensi
# suppression without gate gold (remain invariant permutation/renaming),
# and if perkiraan work its group itself melampaui remainder
# budget global, credit zero for bundle that (stated in
# references/attribution-score.md).
_SUPPRESSION_CREDIT_WORK_BUDGET = 2000000
# EGM16 B1: cap entry benefit credit (pair group parent x
# gold that correct-correct is calculated). Benefit first is calculated for
# ALL parent x gold although only edge candidate matching that
# its using (660 SPEC + 340 GEN identical, precedence
# GEN->SPECi, gold 660 SPEC + 340 other: 660 thousand entry
# benefit + dict gate 661 thousand entry from input 0.17 MB =
# 11,97 second/RSS 576 MB, even though edge matching only 660
# diagonal). Now benefit only pair edge candidate
# matching (caller score_input), dict gate full deleted
# (gate is calculated on-the-fly per entry absorbed x gold edge),
# and bebangan per entry berfaktor puluhan (measured ~13
# mikrodetik/entry benefit 1 entry absorbed: Fraction
# times+add, credit float, 3 dict) — above cap entry this
# or remainder pool credit degradasi to potensi without gate gold
# like previous, not entry not limited.
_SUPPRESSION_CREDIT_MAX_ENTRIES = 65536
# Budget DP assignment suppression together before falling to
# pencarian local; see suppress_duplicates. Pool-nya Global
# for entire input (all component conflict all bundle
# berbagi one budget, not in-reset per component/bundle —
# budget per component only make total work not limited
# follow count component). Work Real that is calculated:
# transition = state layer x option item (budget old only
# state x item, melewatkan factor option and penyalinan tuple
# choice — n=25 beropsi 16 pass budget old but proceed
# puluhan second), work slot = transition x slot option (loop
# additional value) IS ADDED work mask transition x word-mask
# (bit-length mask slot / 30 bit per digit int Python: operation
# OR/AND/hash mask int giant per transition berbiaya comparable
# bit-length-nya, not O(1) — mask quadratic) and pengurutan
# rank state, and state kumulatif all layer
# (memory parent-pointer DP, including size mask its key).
_SUPPRESSION_DP_STATE_BUDGET = 120000
_SUPPRESSION_DP_TRANSITION_BUDGET = 800000
_SUPPRESSION_DP_SLOT_WORK_BUDGET = 1600000
_SUPPRESSION_DP_CUMULATIVE_STATE_BUDGET = 300000
# Budget work pencarian local backup, in unit evaluation
# option x (1 + count slot option): membatasi total move that
# dievaluasi all assignment early, become component 500x500 also
# done exact time (result best sejauh budget used).
# Pool global that same: component/bundle next using
# its remainder, and if exhausted choice falling to option structural
# best per item (value standalone, IoU, specificity, TP/FP,
# kept_id) — deterministic, not not limited.
_SUPPRESSION_LOCAL_WORK_BUDGET = 3000000
# Budget pemangkasan option terdominasi berpasangan (unit
# pair option, banding Fraction tie-break that expensive); only
# for item beropsi <= 64 — in its on pemangkasan slot-set
# identical (linear) only that way, so that pemangkasan itself
# not become ledakan quadratic component 500x500. Pool global.
_SUPPRESSION_PRUNE_WORK_BUDGET = 200000
_SUPPRESSION_PRUNE_MAX_OPTIONS = 64
# EGM6: weight pair match exactly (exact) = 1.0; kontribusi
# suppression always didiskon in its below (0.5) — report absorbed
# never bernilai equivalent finding match exactly. Diskon this
# menskalakan benefit series suppression + value slot assignment
# suppression in a way uniform (sequence optimum slot not change,
# but bobotnya explicit < exact).
EXACT_MATCH_WEIGHT = 1.0
SUPPRESSION_DISCOUNT = 0.5
# EGM6: relation precedence only closed until depth
# dmax=2 ([A,B]+[B,C] => A generic from C; chain 3 step
# NOT mengimplikasikan suppression — caller that its desiring
# mendaftarkan pair its directly). Closure full without cap
# quadratic: chain n pair produce n(n-1)/2 pair
# closure, hub 1000 generic -> MID -> 1000 specific produce
# 10^6 pair from 2000 pair input. Therefore pair,
# closure terwujud, and work construction ancestor its all
# ber-cap and rejected fail-closed in its on; ancestor lookup
# after precompute is tuple TERURUT (EGM13 M1: not
# frozenset — sequence its iteration follow PYTHONHASHSEED and
# sequence candidate credit/benefit follow reverse between process;
# keanggotaan only used audit sample limited).
PRECEDENCE_DEPTH_CAP = 2
MAX_PRECEDENCE_PAIRS = 8192
MAX_PRECEDENCE_CLOSURE_PAIRS = 65536
# Limit work bitmask: pair (<=8192) x word-mask node
# (<=16384/64=256) <= 2.097.152 operation word C; cap in its on
# as pengaman if cap pair/node change.
MAX_PRECEDENCE_CLOSURE_WORK = 4194304
MAX_BUNDLES = 2048
MAX_TOTAL_DEFECTS = 100000
MAX_INPUT_BYTES = 64 * 1024 * 1024
# EGM13 B2: cap token structural JSON ({ [ , outside string)
# at pra-scan byte before json.loads. Cap byte only
# not membatasi amplifikasi parse: 10 million [] (30 MB)
# building 10 million list empty (RSS 814 MB measured) before
# cap bundle/total defect had time its reject. Every element/
# key object after that first menyumbang one koma and
# every kontainer one parenthesis buka, become count object
# Python result parse O(token this). Cap above kebutuhan
# valid maximum counted ~1.97 million token (2048 bundle +
# 100 thousand defect x 7 key + 1 million label + class
# equivalence/specificity/pair precedence maximum
# sekaligus); above cap rejected fail-closed exit 2
# before parse, memory limited cap token + byte input.
# EGM14 B1: cap that only NOT membatasi object k:v — object
# 2.2 million entry menyumbang 2.199.999 koma + 1 parenthesis =
# pas below cap, then ter-parse become dict 2.2 million entry
# (RSS 729 MB measured reviewer) before key foreign had time
# rejected. Kolon outside string (= entry object) therefore
# ber-cap separate MAX_JSON_OBJECT_ENTRIES below,
# terkalibrasi kebutuhan valid maximum.
MAX_JSON_STRUCTURAL_TOKENS = 2200000
# Cap report CLI (EGM10 M1): JSON compact one line, not
# indent=2 that mengamplifikasi report dense label (204 MB /
# RSS ~2 GB measured reviewer). Above cap this rejected
# fail-closed exit 2 without JSON partial. EGM14 M1: encode C
# once way (json.dumps) + check long before write —
# iterencode two lintasan on report 48 million character first
# 14,9 second/RSS 390 MB. EGM15: dumps only used if
# estimate total report pra-scoring (limit on, is calculated
# normalize_input) <= cap this, become string its serialization
# proven <= cap; estimate above cap using encode
# streaming ber-cap that stop so cap terlampaui
# without string intact (amplifikasi parameters/kept_id
# terulang that not rejected estimate label below remain
# limited cap + one chunk, not built full first).
MAX_OUTPUT_CHARS = 64 * 1024 * 1024
# EGM15: cap estimate label canonical report, checked in
# pra-scan normalize_input Before validation bundle/
# scoring: count on all defect from long ter-escape
# (+ quote/koma) each label canonical DISTINCT per defect —
# exactly set `labels` unmatched and limit on
# `matched_labels` (intersection, including secondary combined
# defect ter-suppress that its label counted in its defect
# itself). Representative class long that terulang per defect
# first not visible cap which also: member short Z0..Z8
# pass cap character string, 9 code distinct pass estimate
# per_code, but report menggemakan representative 512 sebanyak
# 100 thousand defect x 9 label = string ~470 MB/RSS 613 MB/8.2
# second new rejected cap output after scoring + dumps.
# Above cap output rejected fail-closed pra-scoring;
# estimate calculating second side (gold+predicted) and
# label match in second sisinya, become report that
# actually below cap can follow tertolak — price
# fail-closed that stated, broken bundle-nya.
MAX_LABEL_REPORT_ESTIMATE_CHARS = MAX_OUTPUT_CHARS
# EGM15 minor: timeout read total file input. FIFO
# berpenulis that not kunjung sending data/EOF (or
# meneteskan byte without done) first menggantung its during
# in select without timeout; now through limit this rejected
# InputError exit 2. File regular never waiting,
# become limit this only touch FIFO/pipe slow.
MAX_INPUT_READ_TIMEOUT_SECONDS = 30.0
# EGM11 B1: cap estimate entry per_code report, checked in
# pra-scan normalize_input from code canonical distinct
# Before validation bundle/scoring/per_code_out built.
# Each entry per_code JSON compact minimal ~99 character
# overhead (key + tp/fp/fn/precision/recall/f1/support/
# predicted) + long code ter-escape; overhead 104
# giving margin digit count. Separuh cap output:
# remainder report (bundle/unmatched/parameters) still have
# space, and dict per_code/per_code_out that built
# limited ~300 thousand entry code short — not 1 million
# entry that first built full (RSS 658 MB, 12,6 second)
# only for rejected cap output its after. Code
# distinct that finally not enter per_code (primary
# generic ter-suppress) follow counted estimate: this cap
# distinct/estimate fail-closed, stated as is.
MAX_PER_CODE_ESTIMATE_CHARS = 32 * 1024 * 1024
_PER_CODE_ENTRY_OVERHEAD = 104
# EGM11 B3: count Fraction (benefit credit suppression, value
# slot, reward intersection, goal DP/local) diskalakan repeat
# to grid 10^24 so denominator result pass bit this.
# Denominator weight is count appearance code; code
# berhitungan prima sequentially make denominator count
# growing as result times prima (540 prima = benefit
# berpenyebut 5523 bit, +3.19 second work gcd/penjumlahan
# int giant that not charged pool which also).
# Below threshold count remain Exact (all case series
# small/sub-mikro not change); scale repeat only
# mengorbankan difference total below ~10^-21, kualifikasi
# that equal to fallback KPK digit series.
_FRACTION_MAX_DENOMINATOR_BITS = 256
_FRACTION_RESCALE = 10 ** 24
MAX_EQUIVALENCE_MEMBERS = 16384
MAX_SPECIFICITY_ENTRIES = 16384
# EGM14 B1: cap entry object JSON (kolon outside string)
# at pra-scan byte before json.loads, terkalibrasi
# kebutuhan valid maximum exactly: each defect max 7 key
# (_DEFECT_KEYS), each bundle max 3 key (_BUNDLE_KEYS),
# specificity max MAX_SPECIFICITY_ENTRIES entry, plus
# key level on (max 10 _TOP_KEYS; +16 giving space
# form bundles/single sekaligus). Total 722.544 — input
# valid maximum (722.535 kolon: 7 key on form bundles
# + 2048x3 + 100000x7 + 16384) remain pass; object foreign
# 2.2 million entry rejected before dict-nya built.
MAX_JSON_OBJECT_ENTRIES = (
    MAX_TOTAL_DEFECTS * 7 + MAX_BUNDLES * 3
    + MAX_SPECIFICITY_ENTRIES + 16)
_SUBSUMPTION_AUDIT_SAMPLE = 64
# Specificity is rank, not besaran fisik: value in
# on cap this (including int giant that float()-nya overflow)
# rejected fail-closed, not crash OverflowError (EGM7 B4).
MAX_SPECIFICITY = 10 ** 15
# Work Hungarian matching limited fail-closed (EGM7 M2):
# matrix eligible dense 800x800 is min^2*max = 512 million
# unit loop Python (> 100 second); submatriks eligible +
# component conflict dikecilkan first, then total work component
# above cap this rejected exit 2, not is judged berjam-hour.
# 20 million unit ~ 3 second Hungarian dense in VM this
# (200x200 = 8 million measured ~1.3 second including digit series).
# EGM8 B4: cap this is POOL Global entire input, not
# in-reset per bundle — 250 bundle 200x200 dense first each-
# each below cap but totalnya ~270 second; now bundle
# that make total Σ min^2*max component pass pool
# rejected before Hungarian-nya way (component that growing
# pass remainder pool rejected when construction edge candidate).
MAX_MATCHING_WORK = 20000000
# Pool construction global (EGM8 B2/B3): enumerasi edge candidate
# matching (posting index label / pair seberkas + intersection
# label per pair signature different + pengkodean digit
# series per edge) and construction option suppression (pair
# candidate ter-suppress x parent x (1 + secondary), including
# trim slot-identical, component conflict, and table local)
# diestimasi Before built and charged to pool this;
# estimate above remainder pool rejected fail-closed, not
# built first new ketahuan expensive (200 parent + 200 generic
# ber-63 secondary first 14,6 second outside pool which also;
# matrix cost 1000x1000 label disjoint first 25 second).
_WORK_CONSTRUCTION_BUDGET = 4000000
# EGM17 B2: cap memory option suppression per bundle, in unit
# Sigma_item candidate_parent x (1 + |secondary item|) — limit
# on count option x (1 + slot per option) Before filter
# file/IoU/primary, checked from aggregate count candidate
# before one option also built. Pool construction only
# membebankan work, not memory that living simultaneously:
# 300 parent x 700 generic ber-1 secondary = 210 thousand option
# (dict option + frozenset slot + table local its copy)
# from input ~0.08 MB first RSS ~342 MB even though estimate
# its construction pass pool. Cap 262144 unit detain case
# valid EGM16 (340 x 660 option secondary-0 = 224.400 unit,
# RSS ~185 MB) and membatasi form terburuk that accepted
# (option secondary-0/1/63 in limit cap) to RSS orde that
# same; above cap rejected fail-closed exit 2 before
# construction, including candidate that finally tersaring
# file/IoU — price fail-closed that stated, broken
# bundle-nya. Cap per bundle (memory option free after
# bundle done); total work between bundle remain limited
# pool construction global above.
_SUPPRESSION_OPTION_MEMORY_BUDGET = 262144
# Pool relation internal bundle global (EGM8): multiset relation
# for mark bundle first ber-cap potensial 100 thousand PER
# BUNDLE (reset follow count bundle, factor its label also
# not charged). Now estimate work relation (posting +
# pair candidate + entry + intersection signature + sort)
# charged to pool global this with alokasi sequence
# (digest content, bundle_id) (free permutation, including bundle
# identical ber-id explicit — EGM12 B1); bundle above remainder
# pool
# using marker size only, like cap old. EGM9 B1:
# estimate pair suppression from aggregate count before
# list candidate built, degradasi menghabiskan remainder
# pool, pool exhausted directly marker without construction.
# EGM10 B1: intersection/digest relation charged per pair
# signature aktual 3 x min(label second side) before
# built (not flat-flat label that ditarik fall
# filler 1-label); above remainder pool degradasi marker
# size + pool exhausted, same like degradasi estimate.
_RELATION_WORK_BUDGET = 600000


def _anggaran_global_baru():
    """One pool budget work for ENTIRE input.

    score_input make one pool and meneruskannya to credit
    series + suppression each bundle; each component conflict subtracting
    pool that same. Without this budget per component/bundle
    make total work DP/local/trim/credit not limited
    follow count component/bundle (EGM5). Caller directly
    function suppression without pool getting pool fresh sebesar
    budget one input.
    """
    return {"dp_transisi": _SUPPRESSION_DP_TRANSITION_BUDGET,
            "dp_slot": _SUPPRESSION_DP_SLOT_WORK_BUDGET,
            "dp_keadaan": _SUPPRESSION_DP_CUMULATIVE_STATE_BUDGET,
            "lokal": _SUPPRESSION_LOCAL_WORK_BUDGET,
            "pangkas": _SUPPRESSION_PRUNE_WORK_BUDGET,
            "kredit": _SUPPRESSION_CREDIT_WORK_BUDGET,
            "matching": MAX_MATCHING_WORK,
            "konstruksi": _WORK_CONSTRUCTION_BUDGET,
            "relasi": _RELATION_WORK_BUDGET}


def _bebankan_kerja(anggaran, kunci, jumlah, konteks):
    """Bebankan estimate work to pool global Before work that
    built; above remainder pool rejected fail-closed (EGM8:
    work construction must not leak outside pool/cap then
    new ketahuan expensive after built)."""
    if jumlah > anggaran[kunci]:
        raise InputError(
            f"{konteks}: estimate work {jumlah} unit exceed "
            f"remainder pool {kunci} global {anggaran[kunci]} unit "
            f"(input too dense/large for judged in "
            f"budget work — broken bundle or kurangi "
            f"defect/label per bundle)")
    anggaran[kunci] -= jumlah


def _digest_objek(objek):
    """Digest deterministic object tuple/string/number for
    key sort berukuran remain: comparison key that load
    tuple secondary/feature/reward long comparable its long
    per comparison sort (work sort leak factor label);
    digest blake2b 16 byte make comparison O(1) and
    its order remain free permutation input. Tabrakan digest
    in a way kriptografis can ignored; sequence digest not
    sequence leksikografis content (stated in references)."""
    return hashlib.blake2b(repr(objek).encode("utf-8"),
                           digest_size=16).digest()


def _digest_multiset_fraction(nilai):
    """Digest multiset Fraction through count pair
    (pembilang, denominator) int: sorting 64 Fraction per
    defect pay comparison Fraction ~log per label in
    phase mark/relation; count int O(label) with key
    tuple int cheap, multiset that same -> digest same."""
    hitung = {}
    for x in nilai:
        kunci = (x.numerator, x.denominator)
        hitung[kunci] = hitung.get(kunci, 0) + 1
    return _digest_objek(tuple(sorted(hitung.items())))

def _panjang_terescape_json(teks):
    """Long content string after escape JSON ensure_ascii.

    Limit on long ter-encode without quote wrapper:
    quote/backslash +1, non-ASCII BMP become \\uXXXX (+5),
    astral pair surrogate (+11), character control
    is calculated 6 per character (partial actually 2).
    String > 4096 character certain rejected cap string 512 in
    validation; estimate enough its long, without memindai
    string giant repeatedly times (EGM11 B1, used repeat
    estimate label/total report EGM15)."""
    if len(teks) > 4096:
        return len(teks)
    panjang = len(teks) + teks.count('"') + teks.count("\\")
    if not teks.isascii():
        panjang += sum(11 if ord(c) > 0xFFFF else 5
                       for c in teks if ord(c) > 127)
    if not teks.isprintable():
        panjang = max(panjang, 6 * len(teks))
    return panjang


def _potong_teks(teks, maks=80):
    """Piece text message error: count + initially only.

    EGM11 B2: message error that print value input intact
    is amplifikasi output that pass cap report
    (4 million key foreign = stderr 46,9 MB/10,6 second;
    one key 60 million character = stderr 60 MB). All
    value input in message error through summary this.
    """
    if len(teks) <= maks:
        return teks
    return f"{teks[:maks]}...<total {len(teks)} character>"


def _ringkas_nilai(x, _dalam=0):
    """Summary value input for message error, berukuran
    remain how many also large its value: string cut
    its long, list/set/dict only count item +
    example first that follow cut, int giant only
    bit-length-nya (repr-nya itself can explode)."""
    if isinstance(x, str):
        if len(x) <= 80:
            return repr(x)
        return f"{x[:80]!r}...<total {len(x)} character>"
    if type(x) is int:
        if x.bit_length() > 128:
            return f"<int {x.bit_length()} bit>"
        return repr(x)
    if isinstance(x, (list, tuple, set, frozenset)):
        if _dalam >= 2:
            return f"<{type(x).__name__} {len(x)} item>"
        contoh = []
        for item in x:
            if len(contoh) >= 5:
                break
            contoh.append(_ringkas_nilai(item, _dalam + 1))
        return (f"<{len(x)} item: [{', '.join(contoh)}"
                f"{', ...' if len(x) > 5 else ''}]>" )
    if isinstance(x, dict):
        contoh = []
        for kunci in x:
            if len(contoh) >= 5:
                break
            contoh.append(_ringkas_nilai(kunci, _dalam + 1))
        return (f"<dict {len(x)} key: [{', '.join(contoh)}"
                f"{', ...' if len(x) > 5 else ''}]>" )
    if x is None or type(x) in (bool, float):
        return repr(x)
    return f"<{type(x).__name__}>"


def _ringkas_duplikat(daftar):
    """Summary duplicate for message error: count value
    that duplicate + example truncated, not entire list
    (list id/code duplicate can ribuan entry x 512
    character — EGM11 B2)."""
    terlihat = set()
    duplikat = []
    duplikat_set = set()
    for x in daftar:
        if x in terlihat:
            if x not in duplikat_set:
                duplikat_set.add(x)
                duplikat.append(x)
        else:
            terlihat.add(x)
    contoh = ", ".join(_ringkas_nilai(x) for x in duplikat[:5])
    return (f"<{len(duplikat)} value duplicate from "
            f"{len(daftar)} item: [{contoh}"
            f"{', ...' if len(duplikat) > 5 else ''}]>")


def _tambah_fraction_terbatas(a, b):
    """a + b as Fraction berpenyebut limited bit.

    Exact during denominator result <= 256 bit; in its on
    result diskalakan repeat to grid 10^24 (error <= 0,5e-24
    per scale repeat) so that penjumlahan next not
    pay gcd int ribuan bit from result times denominator
    prima count code (EGM11 B3). Valid for all
    count Fraction benefit/value slot/reward/goal DP.
    """
    hasil = a + b
    if hasil.denominator.bit_length() \
            > _FRACTION_MAX_DENOMINATOR_BITS:
        hasil = Fraction(round(hasil * _FRACTION_RESCALE),
                         _FRACTION_RESCALE)
    return hasil


def _jumlah_fraction_terbatas(nilai):
    # Sequence penjumlahan MUST deterministic from caller
    # (secondary/intersection/slot sorted): scale repeat grid 10^24
    # in _add_fraction_limited make result depend
    # sequence, and iteration set/frozenset string follow
    # PYTHONHASHSEED — benefit that same first different between
    # process only because hashseed (EGM12 M1).
    total = Fraction(0)
    for x in nilai:
        total = _tambah_fraction_terbatas(total, x)
    return total


_TOP_KEYS = {"bundles", "bundle_id", "gold", "predicted",
             "equivalence_classes", "specificity", "precedence",
             "precedence_pairs", "alpha", "iou_threshold"}
_BUNDLE_KEYS = {"bundle_id", "gold", "predicted"}
_DEFECT_KEYS = {"id", "criterion", "primary", "secondary",
                "file", "span", "blocker"}


class InputError(ValueError):
    """Input not valid — caller CLI its change become exit 2."""


# ---------------------------------------------------------------- Hungarian

def hungarian(cost):
    """Assignment minimum-cost rectangular, cost int >= 0.

    cost: n line x m column with n <= m (each line dipasang to
    column different; column berlebih not terpasang). Algoritme
    Hungarian with potensial (form e-maxx/Jonker) proceed
    O(n^2 * m) — for matrix square O(n^3), for rectangular
    far more cheap than mem-pad to square max(n,m)^3
    (1000x1 first kubik 1000^3, now ~1000 unit). Return
    (assignment, total) with assignment[i] = column line i.
    Not greedy (greedy fail at [[1.2],[2,100]]: 101 vs
    optimum 4) and not brute-force (n! — only oracle
    self-test for n small). Line > column: transpose first
    (see _optimal_matching).
    """
    n = len(cost)
    if n == 0:
        return [], 0
    m = len(cost[0])
    if m < n:
        raise ValueError("matrix cost must line <= column "
                         "(transpose for rectangular high)")
    for row in cost:
        if len(row) != m:
            raise ValueError("matrix cost must rectangular tidy")
        for c in row:
            if type(c) is not int or c < 0:
                raise ValueError("cost Hungarian must int >= 0")
    # inf must melampaui reduced cost which also that maybe appear
    # (potensial terakumulasi O(n * cost max)); constant remain will
    # broken for cost terskala large (scale 10^12 + BIG ~10^18).
    maks_biaya = max(max(row) for row in cost)
    inf = (4 * n + 10) * (maks_biaya + 1) + 10 ** 18
    u = [0] * (n + 1)      # potensial line
    v = [0] * (m + 1)      # potensial column
    p = [0] * (m + 1)      # p[j] = line that terpasang to column j (1-based)
    way = [0] * (m + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [inf] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = inf
            j1 = 0
            row = cost[i0 - 1]
            for j in range(1, m + 1):
                if used[j]:
                    continue
                cur = row[j - 1] - u[i0] - v[j]
                if cur < minv[j]:
                    minv[j] = cur
                    way[j] = j0
                if minv[j] < delta:
                    delta = minv[j]
                    j1 = j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    assignment = [0] * n
    for j in range(1, m + 1):
        if p[j]:
            assignment[p[j] - 1] = j - 1
    total = sum(cost[i][assignment[i]] for i in range(n))
    return assignment, total


def _digit_seri(nilai_per_tepi, k_pasangan, kerja_komponen):
    """Kodekan one digit series as penalty int per edge.

    value_per_edge: list value (int/Fraction, dimaksimalkan)
    sejajar edge eligible component. Return (penalty, basis):
    penalty edge = value max - value edge, diskalakan Exact
    through KPK denominator value that present (benefit sub-mikro
    0,9e-6 + 0,9e-6 defeat 1e-6 + 0 — kuantisasi mikro
    floor old wrong urut, EGM7 M1), and basis = k*range + 1
    with k = count pair maximum component, so that
    total penalty digit this on assignment which also
    < basis: digit never meluber (carry) to digit
    cost/benefit in its on, how many also pair that
    menjumlah (digit old its basis only ~penalty max one
    pair, become two pair berpenalti max defeat
    difference cost one kuantum — not leksikografik).
    KPK giant (> 1024 bit) falling to scale 10^24 (difference
    total below ~10^-21 can wrong urut — kualifikasi
    stated in references). EGM8: limit this valid always,
    not only component berkerja large — KPK denominator benefit
    can growing ribuan bit from many denominator prima although
    its component small, and perkalian int its giant itself
    is work not terbebankan.
    """
    import math as _math
    penyebut = set()
    for nilai in nilai_per_tepi:
        if isinstance(nilai, Fraction):
            penyebut.add(nilai.denominator)
        elif type(nilai) is not int:
            raise ValueError("digit series: value must int/Fraction")
    kpk = 1
    for d in penyebut:
        kpk = kpk // _math.gcd(kpk, d) * d
        if kpk.bit_length() > 1024:
            skala = 10 ** 24
            terskala = [nilai * skala
                        if not isinstance(nilai, Fraction)
                        else (nilai.numerator * skala
                              // nilai.denominator)
                        for nilai in nilai_per_tepi]
            break
    else:
        terskala = [nilai * kpk if type(nilai) is int
                    else nilai.numerator * (kpk // nilai.denominator)
                    for nilai in nilai_per_tepi]
    maks = max(terskala) if terskala else 0
    rentang = maks - min(terskala) if terskala else 0
    penalti = [maks - nilai for nilai in terskala]
    return penalti, k_pasangan * rentang + 1


def _optimal_matching_sparse(n_rows, n_cols, tepi_biaya,
                             manfaat_seri=None,
                             peringkat_struktural=None,
                             komposisi_seri=None, anggaran=None):
    """Matching optimal on edge eligible SPARSE {(i, j): biaya}.

    Sequence goal leksikografik equal to _optimal_matching:
    kardinalitas, cost terkuantisasi, benefit series, composition
    series, rank structural. benefit_draw/composition_draw/
    rank_structural is dict {(i, j): nilai} sparse
    (edge that absent bernilai 0) — matrix dense n x m not
    ever built in path score_input (EGM8 B3: matrix
    cost/benefit/composition/rank 1000x1000 per bundle
    is work + memory quadratic outside pool, ber-reset
    per bundle). Work Hungarian total component charged to
    pool matching Global budget (EGM8 B4, not cap fresh
    per bundle); pengkodean digit series per edge charged to
    pool construction global before dikodekan. Above remainder
    pool which also rejected InputError fail-closed before
    Hungarian way.
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    if n_rows == 0 or n_cols == 0 or not tepi_biaya:
        return []
    digit_seri = [("manfaat_seri", manfaat_seri, True)]
    if komposisi_seri:
        digit_seri += [(f"komposisi_seri[{k}]", d, True)
                       for k, d in enumerate(komposisi_seri)]
    digit_seri.append(("peringkat_struktural",
                       peringkat_struktural, False))
    tepi = list(tepi_biaya)
    sisa_matching = anggaran["matching"]
    # Way pintas: work submatriks eligible intact below remainder
    # pool not need dekomposisi component (union-find on
    # edge dense itself expensive); dekomposisi only for
    # menyelamatkan matrix large that its component small.
    baris_layak = sorted({i for i, _j in tepi})
    kolom_layak = sorted({j for _i, j in tepi})
    kerja_utuh = min(len(baris_layak), len(kolom_layak)) ** 2 \
        * max(len(baris_layak), len(kolom_layak))
    if kerja_utuh <= sisa_matching:
        rencana = [(baris_layak, kolom_layak, tepi, kerja_utuh)]
        total_kerja = kerja_utuh
    else:
        induk_uf = list(range(n_rows + n_cols))

        def akar(x):
            while induk_uf[x] != x:
                induk_uf[x] = induk_uf[induk_uf[x]]
                x = induk_uf[x]
            return x

        # Count line/column per component for rejection
        # dini: component only growing, become work component
        # that already pass remainder pool global will not
        # fall again — matrix dense rejected without memproses
        # all edge, and bundle to-n that menghabiskan pool
        # global rejected before Hungarian-nya (EGM8 B4).
        hitung_baris = [1] * n_rows + [0] * n_cols
        hitung_kolom = [0] * n_rows + [1] * n_cols
        for i, j in tepi:
            a, b = akar(i), akar(n_rows + j)
            if a != b:
                induk_uf[a] = b
                hitung_baris[b] += hitung_baris[a]
                hitung_kolom[b] += hitung_kolom[a]
                kerja_komponen = min(hitung_baris[b],
                                     hitung_kolom[b]) ** 2 \
                    * max(hitung_baris[b], hitung_kolom[b])
                if kerja_komponen > sisa_matching:
                    raise InputError(
                        f"matching: work Hungarian component "
                        f"exceed remainder pool matching global "
                        f"{sisa_matching} unit (total entire "
                        f"input ber-cap {MAX_MATCHING_WORK} — "
                        f"matrix eligible too dense/large, "
                        f"broken bundle or kurangi defect per "
                        f"bundle)")
        komponen = {}
        for i, j in tepi:
            komponen.setdefault(akar(i), []).append((i, j))
        rencana = []
        total_kerja = 0
        for tepi_komponen in komponen.values():
            baris = sorted({i for i, _j in tepi_komponen})
            kolom = sorted({j for _i, j in tepi_komponen})
            kerja = min(len(baris), len(kolom)) ** 2 \
                * max(len(baris), len(kolom))
            total_kerja += kerja
            rencana.append((baris, kolom, tepi_komponen, kerja))
    if total_kerja > sisa_matching:
        raise InputError(
            f"matching: work Hungarian {total_kerja} unit "
            f"exceed remainder pool matching global "
            f"{sisa_matching} unit (total entire input "
            f"ber-cap {MAX_MATCHING_WORK})")
    # Pengkodean digit series: work per edge x digit active,
    # is added factor bit-length denominator benefit (pembagian
    # int giant per edge not free), charged to pool
    # construction Before pengkodean built.
    digit_aktif = [d for _n, d, _m in digit_seri if d]
    maks_bit_penyesbut = 0
    if manfaat_seri:
        for nilai in manfaat_seri.values():
            if isinstance(nilai, Fraction):
                maks_bit_penyesbut = max(
                    maks_bit_penyesbut,
                    nilai.denominator.bit_length(),
                    nilai.numerator.bit_length())
    _bebankan_kerja(
        anggaran, "konstruksi",
        len(tepi) * (1 + len(digit_aktif))
        * (1 + maks_bit_penyesbut // 256),
        "matching digit series")
    pairs = []
    kerja_efektif_total = 0
    for baris, kolom, tepi_komponen, kerja in rencana:
        indeks_baris = {i: k for k, i in enumerate(baris)}
        indeks_kolom = {j: k for k, j in enumerate(kolom)}
        k_pasangan = min(len(baris), len(kolom))
        # Cost terkuantisasi digeser >= 0 (reward TP negative).
        scaled = {}
        for i, j in tepi_komponen:
            biaya = tepi_biaya[(i, j)]
            if type(biaya) not in (int, float) \
                    or (type(biaya) is float
                        and not math.isfinite(biaya)):
                raise ValueError(
                    "costs: cost eligible must number berhingga")
            scaled[(i, j)] = int(round(biaya * _COST_SCALE))
        geser = -min(scaled.values())
        if geser > 0:
            scaled = {tepi_: nilai + geser
                      for tepi_, nilai in scaled.items()}
        # Digit series below cost, sequence prioritas digit.
        terkode = dict(scaled)
        for _nama, peta, dimaksimalkan in digit_seri:
            if not peta:
                # Digit all zero: penalty zero, basis 1 — not
                # change terkode, skip pengkodeannya.
                continue
            nilai = [peta.get((i, j), 0) if dimaksimalkan
                     else -peta.get((i, j), 0)
                     for i, j in tepi_komponen]
            if any(type(v) not in (int, Fraction) for v in nilai):
                raise ValueError(
                    f"{_nama}: value must int/Fraction")
            penalti, basis = _digit_seri(nilai, k_pasangan, kerja)
            for (i, j), pen in zip(tepi_komponen, penalti):
                terkode[(i, j)] = terkode[(i, j)] * basis + pen
        maks_terkode = max(terkode.values())
        # Int terkode giant (digit series berpenyebut KPK large)
        # make each operation Hungarian comparable bit-length:
        # work effective charged to pool matching global and
        # above its remainder rejected fail-closed.
        kerja_efektif = kerja * max(
            1, maks_terkode.bit_length() // 128)
        kerja_efektif_total += kerja_efektif
        if kerja_efektif_total > sisa_matching:
            raise InputError(
                "matching: digit series too large for remainder "
                f"pool matching global {sisa_matching} unit "
                "efektif")
        big = (k_pasangan + 1) * (maks_terkode + 1)
        if len(baris) <= len(kolom):
            matrix = [[big] * len(kolom) for _ in baris]
            for (i, j), nilai in terkode.items():
                matrix[indeks_baris[i]][indeks_kolom[j]] = nilai
            assignment, _total = hungarian(matrix)
            for k, i in enumerate(baris):
                j = kolom[assignment[k]]
                if (i, j) in terkode:
                    pairs.append((i, j, tepi_biaya[(i, j)]))
        else:
            matrix = [[big] * len(baris) for _ in kolom]
            for (i, j), nilai in terkode.items():
                matrix[indeks_kolom[j]][indeks_baris[i]] = nilai
            assignment, _total = hungarian(matrix)
            for k, j in enumerate(kolom):
                i = baris[assignment[k]]
                if (i, j) in terkode:
                    pairs.append((i, j, tepi_biaya[(i, j)]))
    anggaran["matching"] -= kerja_efektif_total
    return sorted(pairs)


def _optimal_matching(costs, manfaat_seri=None,
                      peringkat_struktural=None,
                      komposisi_seri=None, anggaran=None):
    """Pair optimal on matrix square-long cost float/None.

    Wrapper matrix on _optimal_matching_sparse (path
    score_input using form sparse directly with edge
    candidate terindeks; matrix dense in here is input
    caller directly/self-test). Sequence goal leksikografik:
    (1) kardinalitas pair eligible maximum, (2) total cost
    terkuantisasi minimum, (3) total benefit_draw maximum
    (Fraction exact), (4) each matrix composition_draw maximum
    sequentially (composition benefit: false blocker absorbed,
    count absorbed, TP secondary, -garbage secondary,
    duplicate secondary — EGM7 B1), (5) total
    rank_structural minimum. Each digit dikodekan penalty
    int with basis exceed total penalty maximum digit that
    on k pair (_digit_draw), become its order leksikografik
    exactly between pair (EGM7 M1). Work Hungarian total
    component above remainder pool matching global rejected
    InputError fail-closed (EGM7 M2 + EGM8 B4).
    costs[i][j] = cost pair, None if not eligible.
    Return [(i, j, cost)] sorted.
    """
    n_rows = len(costs)
    n_cols = len(costs[0]) if n_rows else 0
    if n_rows == 0 or n_cols == 0:
        return []
    matriks_seri = [("manfaat_seri", manfaat_seri)]
    if komposisi_seri:
        matriks_seri += [(f"komposisi_seri[{k}]", m)
                         for k, m in enumerate(komposisi_seri)]
    matriks_seri.append(("peringkat_struktural",
                         peringkat_struktural))
    for nama, matriks in matriks_seri:
        if matriks is not None and (
                len(matriks) != n_rows
                or any(len(row) != n_cols for row in matriks)):
            raise ValueError(f"{nama}: form must sejajar costs")
    tepi_biaya = {(i, j): costs[i][j]
                  for i in range(n_rows) for j in range(n_cols)
                  if costs[i][j] is not None}
    if not tepi_biaya:
        return []

    def ke_sparse(matriks):
        if matriks is None:
            return None
        return {(i, j): matriks[i][j] for (i, j) in tepi_biaya
                if matriks[i][j]}

    return _optimal_matching_sparse(
        n_rows, n_cols, tepi_biaya, ke_sparse(manfaat_seri),
        ke_sparse(peringkat_struktural),
        [ke_sparse(m) for m in komposisi_seri]
        if komposisi_seri else None, anggaran)


# ---------------------------------------------------------------- validation

def _is_num(x):
    # int always berhingga; math.isfinite(int giant) throw
    # OverflowError when konversi float (EGM7 B4) — range
    # value checked caller with comparison int exact.
    if type(x) is int:
        return True
    return type(x) is float and math.isfinite(x)


def _str_nonempty(x, konteks):
    if isinstance(x, str) and len(x) > MAX_STRING_LENGTH:
        raise InputError(
            f"{konteks}: string {len(x)} character exceed limit "
            f"{MAX_STRING_LENGTH} (label/file/id is code "
            f"short; string giant make sort/hash comparable "
            f"its long — EGM8)")
    if not isinstance(x, str) or not x or x.isspace():
        raise InputError(f"{konteks}: must string not-empty, "
                         f"can {type(x).__name__}")
    # Lone surrogate (e.g.. JSON "\\ud800") not text UTF-8 valid:
    # pass to report it explode UnicodeEncodeError when print
    # exit 1 (EGM7 B4) — reject fail-closed in validation. ASCII
    # always UTF-8 valid, skip encode per label.
    if x.isascii():
        return x
    try:
        x.encode("utf-8")
    except UnicodeEncodeError:
        raise InputError(
            f"{konteks}: string load lone surrogate "
            f"(not UTF-8 valid)") from None
    return x


def _tolak_kunci_asing(obj, diizinkan, konteks):
    # Without sorted(set(obj) - ...): 4 million key foreign first
    # is sorted + printed intact (stderr 46,9 MB, 10,6 second —
    # EGM11 B2). Count + example truncated only; pemindaian
    # key linear comparable input that already ter-parse.
    jumlah_asing = 0
    contoh = []
    for kunci in obj:
        if kunci not in diizinkan:
            jumlah_asing += 1
            if len(contoh) < 5:
                contoh.append(_ringkas_nilai(kunci))
    if jumlah_asing:
        raise InputError(
            f"{konteks}: {jumlah_asing} key not known "
            f"[{', '.join(contoh)}"
            f"{', ...' if jumlah_asing > 5 else ''}] "
            f"(allowed: {sorted(diizinkan)})")


def _validasi_defect(raw, konteks, id_default):
    if not isinstance(raw, dict):
        raise InputError(f"{konteks}: defect must object, "
                         f"can {type(raw).__name__}")
    _tolak_kunci_asing(raw, _DEFECT_KEYS, konteks)
    primary = raw.get("primary")
    criterion = raw.get("criterion")
    if primary is not None and criterion is not None and primary != criterion:
        raise InputError(
            f"{konteks}: primary {_ringkas_nilai(primary)} != "
            f"criterion {_ringkas_nilai(criterion)}")
    primary = _str_nonempty(primary if primary is not None else criterion,
                            f"{konteks}.primary/criterion")
    secondary = raw.get("secondary", [])
    if not isinstance(secondary, list):
        raise InputError(f"{konteks}.secondary: must list")
    if len(secondary) + 1 > MAX_LABELS_PER_DEFECT:
        raise InputError(
            f"{konteks}: {len(secondary) + 1} label exceed limit "
            f"{MAX_LABELS_PER_DEFECT} label per defect "
            f"(primary + secondary)")
    # Sequence secondary dikanonisasi: permutation secondary not
    # finding different (dedup exact + signature structural).
    secondary = sorted(_str_nonempty(s, f"{konteks}.secondary[{k}]")
                       for k, s in enumerate(secondary))
    if len(set(secondary)) != len(secondary):
        raise InputError(
            f"{konteks}.secondary: duplicate "
            f"{_ringkas_duplikat(secondary)}")
    if primary in secondary:
        raise InputError(
            f"{konteks}.secondary: load primary "
            f"{_ringkas_nilai(primary)}")
    file_ = _str_nonempty(raw.get("file"), f"{konteks}.file")
    span = raw.get("span")
    if (not isinstance(span, list) or len(span) != 2
            or any(type(s) is not int for s in span)):
        raise InputError(
            f"{konteks}.span: must [awal, akhir] int, "
            f"can {_ringkas_nilai(span)}")
    if span[0] < 0 or span[1] < span[0]:
        raise InputError(
            f"{konteks}.span: must 0 <= early <= final, "
            f"can {_ringkas_nilai(span)}")
    if span[1].bit_length() > MAX_SPAN_BIT_LENGTH:
        raise InputError(
            f"{konteks}.span: final exceed "
            f"{MAX_SPAN_BIT_LENGTH} bit (not location real; "
            f"arithmetic IoU int giant quadratic bit-length)")
    blocker = raw.get("blocker", True)
    if type(blocker) is not bool:
        raise InputError(f"{konteks}.blocker: must boolean")
    defect_id = raw.get("id", id_default)
    if defect_id is not None:
        defect_id = _str_nonempty(defect_id, f"{konteks}.id")
    return {"id": defect_id, "primary": primary, "secondary": secondary,
            "file": file_, "span": (span[0], span[1]), "blocker": blocker}


def _validasi_sisi(raw, konteks, prefiks_id):
    if not isinstance(raw, list):
        raise InputError(f"{konteks}: must list defect")
    if len(raw) > MAX_DEFECTS_PER_SIDE:
        raise InputError(f"{konteks}: {len(raw)} defect exceed limit "
                         f"{MAX_DEFECTS_PER_SIDE} per side per bundle")
    defects = [_validasi_defect(d, f"{konteks}[{k}]", None)
               for k, d in enumerate(raw)]
    eksplisit = [d["id"] for d in defects if d["id"] is not None]
    if len(set(eksplisit)) != len(eksplisit):
        raise InputError(
            f"{konteks}: id duplicate "
            f"{_ringkas_duplikat(eksplisit)}")
    # Id automatic evade tabrakan id explicit and free
    # sequence input (EGM7 B3): first id positional pred-{k+1}
    # crashing with id explicit "pred-2" at one sequence
    # (rejected) but not at its permutation (accepted).
    # Now defect without id is sorted content its canonical then is given
    # number smallest that not yet used explicit/automatic —
    # id that same melekat at content that same in permutation
    # which also, and mixture explicit/automatic always accepted
    # if id its explicit itself unique.
    terpakai = set(eksplisit)
    # Key content using digest secondary (EGM8): comparison
    # tuple secondary 63 label per comparison sort is
    # work factor label not terbebankan; digest make
    # comparison O(1), sequence remain melekat content free
    # permutation (not sequence leksikografis secondary).
    tanpa_id = sorted(
        (d for d in defects if d["id"] is None),
        key=lambda d: (d["file"], d["span"], not d["blocker"],
                       d["primary"],
                       _digest_objek(tuple(d["secondary"]))))
    nomor = 1
    for d in tanpa_id:
        while f"{prefiks_id}-{nomor}" in terpakai:
            nomor += 1
        d["id"] = f"{prefiks_id}-{nomor}"
        terpakai.add(d["id"])
        nomor += 1
    return defects


def _digest_isi_defect(defect):
    """Digest content defect without id (file, span, blocker,
    primary, secondary) — key free permutation berukuran
    remain for id automatic + mark bundle."""
    return _digest_objek((defect["file"], defect["span"],
                          defect["blocker"], defect["primary"],
                          tuple(defect["secondary"])))


def _digest_isi_bundle(bundle):
    """Digest content bundle: digest defect sorted second side.
    Multiset content that same -> digest same free sequence input;
    comparison digest O(1) how many also size bundle.
    Id defect follow as pemutus series content (EGM11 minor):
    two bundle ber-content exactly same but id defect
    its explicit different first series digest, become bundle_id
    its automatic follow sequence input and pair
    (bundle_id, id defect) reverse follow permutation
    bundle. Id automatic defect already terpasang before
    digest this is calculated, become bundle that correct-correct
    identical including id remain series (not terbedakan).
    """
    return _digest_objek(tuple(
        _digest_objek(tuple(sorted(
            (_digest_isi_defect(d), d["id"])
            for d in bundle[sisi])))
        for sisi in ("gold", "predicted")))


def _repr_aman(x):
    """Summary value for message error that not follow
    explode: int giant (limit digit int->str), string/
    list/dict giant (amplifikasi stderr — EGM11 B2)."""
    return _ringkas_nilai(x)


def _validasi_alpha(x, konteks="alpha"):
    if not _is_num(x) or not (0 < x <= MAX_ALPHA):
        raise InputError(f"{konteks}: must number 0 < alpha <= "
                         f"{MAX_ALPHA:g}, can {_repr_aman(x)}")
    return float(x)


def _validasi_ambang(x, konteks="iou_threshold"):
    if not _is_num(x) or not (0 < x <= 1):
        raise InputError(f"{konteks}: must number 0 < threshold <= 1, "
                         f"can {_repr_aman(x)}")
    return float(x)


def _tarjan_scc(nodes, graf):
    """Component terhubung strong (Tarjan) iteratif on graf berarah.

    Iteratif explicit: chain pair long (cap 8192) not
    may menabrak limit rekursi and pass as crash.
    Return list component (list node); graf asiklik iff
    every component berukuran 1 and no self-loop.
    """
    indeks = {}
    lowlink = {}
    di_tumpukan = set()
    tumpukan = []
    komponen = []
    penghitung = 0
    for akar in nodes:
        if akar in indeks:
            continue
        kerja = [(akar, iter(graf.get(akar, ())))]
        indeks[akar] = lowlink[akar] = penghitung
        penghitung += 1
        tumpukan.append(akar)
        di_tumpukan.add(akar)
        while kerja:
            node, iterator = kerja[-1]
            lanjut = False
            for tujuan in iterator:
                if tujuan not in indeks:
                    indeks[tujuan] = lowlink[tujuan] = penghitung
                    penghitung += 1
                    tumpukan.append(tujuan)
                    di_tumpukan.add(tujuan)
                    kerja.append((tujuan,
                                  iter(graf.get(tujuan, ()))))
                    lanjut = True
                    break
                if tujuan in di_tumpukan:
                    lowlink[node] = min(lowlink[node], indeks[tujuan])
            if lanjut:
                continue
            kerja.pop()
            if kerja:
                induk = kerja[-1][0]
                lowlink[induk] = min(lowlink[induk], lowlink[node])
            if lowlink[node] == indeks[node]:
                isi = []
                while True:
                    anggota = tumpukan.pop()
                    di_tumpukan.discard(anggota)
                    isi.append(anggota)
                    if anggota == node:
                        break
                komponen.append(isi)
    return komponen


def _precedence_depth(generik, spesifik, graf,
                      cap=PRECEDENCE_DEPTH_CAP):
    """Depth path generic->...->specific terpendek, <= cap.

    BFS limited depth cap (dmax=2): only check neighbor
    directly and neighbor from neighbor, become its cost comparable
    degree exit, not size graf. None if not tercapai
    in cap (including tercapai only through chain more in).
    """
    if generik == spesifik:
        return 0
    tingkat1 = set(graf.get(generik, ()))
    if spesifik in tingkat1:
        return 1
    if cap >= 2:
        for tengah in tingkat1:
            if spesifik in graf.get(tengah, ()):
                return 2
    return None


def _audit_subsumption_sample(pairs, graf, ancestors,
                              sample=_SUBSUMPTION_AUDIT_SAMPLE):
    """Audit subsumption on sample DETERMINISTIC (EGM6).

    Sample positive: pair closure sorted is taken stride
    merata (without random, without hash() that depend
    PYTHONHASHSEED) — each sample must berkedalaman BFS 1..dmax
    and its generic exists in ancestors[specific] (tuple
    sorted; sample <= 64 become scan keanggotaannya
    limited, EGM13 M1).
    Sample negative: pair node elected arithmetic index
    deterministic that no in ancestors — must not
    tercapai in dmax. Invariant depth: depth sample
    terbesar <= dmax. Failure audit is invariant internal
    that broken -> InputError fail-closed, not score silent-silent.
    Return summary audit for parameters/report.
    """
    closure_terurut = sorted(
        (generik, spesifik)
        for spesifik, generiks in ancestors.items()
        for generik in generiks)
    nodes = sorted({node for pasangan in pairs for node in pasangan})
    positif = []
    if closure_terurut:
        langkah = max(1, len(closure_terurut) // sample)
        positif = closure_terurut[::langkah][:sample]
    kedalaman_maks = 0
    for generik, spesifik in positif:
        kedalaman = _precedence_depth(generik, spesifik, graf)
        if kedalaman is None or kedalaman > PRECEDENCE_DEPTH_CAP \
                or generik not in ancestors.get(spesifik, ()):
            raise InputError(
                f"audit subsumption fail: "
                f"{_ringkas_nilai(generik)} -> "
                f"{_ringkas_nilai(spesifik)} "
                f"depth {kedalaman}")
        kedalaman_maks = max(kedalaman_maks, kedalaman)
    negatif = 0
    if len(nodes) >= 2:
        for k in range(sample):
            generik = nodes[(k * 37 + 11) % len(nodes)]
            spesifik = nodes[(k * 91 + 17) % len(nodes)]
            if generik == spesifik \
                    or generik in ancestors.get(spesifik, ()):
                continue
            if _precedence_depth(generik, spesifik, graf) is not None:
                raise InputError(
                    f"audit subsumption fail (negative): "
                    f"{_ringkas_nilai(generik)} -> "
                    f"{_ringkas_nilai(spesifik)} tercapai "
                    f"in dmax but not in ancestors")
            negatif += 1
    return {"sample_positive": len(positif),
            "sample_negative": negatif,
            "max_depth_sampled": kedalaman_maks,
            "depth_cap": PRECEDENCE_DEPTH_CAP}


def _precedence_dag(pairs):
    """Wake up DAG precedence + ancestor ter-precompute (EGM6).

    pairs: list (generic, specific) terkanonisasi, sorted.
    Return (closure, ancestors, audit):
      - closure: {(generik, spesifik)} only depth <= dmax=2;
      - ancestors: {spesifik: tuple(generik) terurut} —
        iteration free PYTHONHASHSEED (EGM13 M1: frozenset
        make sequence candidate credit + count Fraction
        benefit different between process);
      - audit: summary _audit_subsumption_sample.
    Siklus (SCC Tarjan berukuran > 1 / self-loop), closure
    terwujud above cap, or work construction ancestor above
    cap -> InputError fail-closed. Without cap this closure
    quadratic: chain 2000 pair = 2.001.000 pair
    closure; hub 1000+1000 pair = 1.002.000 pair.
    Work construction is calculated per element that diiterasi when
    menggabung ancestor parent, become hub/overlap adversarial
    stop in cap work, not after ledakan done.
    """
    graf = {}
    induk = {}
    nodes = set()
    for generik, spesifik in pairs:
        graf.setdefault(generik, []).append(spesifik)
        induk.setdefault(spesifik, set()).add(generik)
        nodes.add(generik)
        nodes.add(spesifik)
    for node in nodes:
        graf.setdefault(node, [])
        induk.setdefault(node, set())
    for komponen in _tarjan_scc(sorted(nodes), graf):
        if len(komponen) > 1 or komponen[0] in graf[komponen[0]]:
            raise InputError(
                "precedence_pairs: siklus generic->specific "
                f"(SCC {_ringkas_nilai(komponen)})")
    # Ancestor depth <= 2 via bitmask int: mask parent each
    # node in-OR per edge (work C comparable word-mask, not
    # union set repeatedly that reject DAG overlap valid — 200
    # generic -> 20 mid -> 200 specific closure-nya only 48000
    # but union naifnya 800 thousand element). Cap work is calculated
    # edge x word-mask; cap closure from popcount before
    # tuple ancestors built.
    nodes_terurut = sorted(nodes)
    indeks_node = {node: k for k, node in enumerate(nodes_terurut)}
    kata_mask = max(1, (len(nodes_terurut) + 63) // 64)
    kerja_mask = len(pairs) * kata_mask
    if kerja_mask > MAX_PRECEDENCE_CLOSURE_WORK:
        raise InputError(
            "precedence_pairs: work construction ancestor "
            f"exceed cap {MAX_PRECEDENCE_CLOSURE_WORK} "
            "(closure quadratic — EGM6)")
    mask_induk = {}
    for node in nodes_terurut:
        mask = 0
        for generik in induk[node]:
            mask |= 1 << indeks_node[generik]
        mask_induk[node] = mask
    ancestors = {}
    total_closure = 0
    for spesifik in nodes_terurut:
        mask = mask_induk[spesifik]
        for tengah in induk[spesifik]:
            mask |= mask_induk[tengah]
        jumlah = bin(mask).count("1")
        total_closure += jumlah
        if total_closure > MAX_PRECEDENCE_CLOSURE_PAIRS:
            raise InputError(
                "precedence_pairs: closure depth <= "
                f"{PRECEDENCE_DEPTH_CAP} exceed cap "
                f"{MAX_PRECEDENCE_CLOSURE_PAIRS} pair "
                "(closure quadratic — EGM6)")
        if mask:
            # Bit lit menaik on nodes_sorted = generic
            # sorted leksikografis without sort additional.
            generiks = []
            sisa = mask
            while sisa:
                bit_terendah = sisa & -sisa
                generiks.append(
                    nodes_terurut[bit_terendah.bit_length() - 1])
                sisa ^= bit_terendah
            ancestors[spesifik] = tuple(generiks)
    closure = {(generik, spesifik)
               for spesifik, generiks in ancestors.items()
               for generik in generiks}
    audit = _audit_subsumption_sample(pairs, graf, ancestors)
    return closure, ancestors, audit



def normalize_input(raw, alpha_override=None, iou_override=None):
    """Validation + normalization input raw (dict result JSON).

    Fail-closed: any that not matching schema -> InputError.
    """
    if not isinstance(raw, dict):
        raise InputError(f"input: must object JSON, "
                         f"can {type(raw).__name__}")
    _tolak_kunci_asing(raw, _TOP_KEYS, "input")

    # Class equivalence: representative canonical = member smallest (sort).
    classes = raw.get("equivalence_classes", [])
    if not isinstance(classes, list):
        raise InputError("equivalence_classes: must list class")
    if sum(len(kelas) for kelas in classes
           if isinstance(kelas, list)) > MAX_EQUIVALENCE_MEMBERS:
        raise InputError(
            f"equivalence_classes: total member exceed limit "
            f"{MAX_EQUIVALENCE_MEMBERS}")
    canon = {}
    norm_classes = []
    for k, kelas in enumerate(classes):
        if not isinstance(kelas, list) or len(kelas) < 2:
            raise InputError(f"equivalence_classes[{k}]: must list "
                             f">= 2 code")
        # Representative canonical = member smallest after sort, not
        # member first input: permutation class/member not
        # change code canonical report per-code.
        kelas = sorted(_str_nonempty(c, f"equivalence_classes[{k}]")
                       for c in kelas)
        if len(set(kelas)) != len(kelas):
            raise InputError(
                f"equivalence_classes[{k}]: duplicate "
                f"{_ringkas_duplikat(kelas)}")
        for c in kelas:
            if c in canon:
                raise InputError(
                    f"equivalence_classes: code "
                    f"{_ringkas_nilai(c)} appear in two class")
            canon[c] = kelas[0]
        norm_classes.append(kelas)
    norm_classes.sort()

    # Specificity / precedence (wrong one only).
    if "specificity" in raw and "precedence" in raw:
        raise InputError("specificity and precedence must not "
                         "given sekaligus")
    specificity = {}
    if "specificity" in raw:
        spec = raw["specificity"]
        if isinstance(spec, dict) \
                and len(spec) > MAX_SPECIFICITY_ENTRIES:
            raise InputError(
                f"specificity: {len(spec)} entry exceed limit "
                f"{MAX_SPECIFICITY_ENTRIES}")
        if not isinstance(spec, dict):
            raise InputError("specificity: must object code -> number")
        for code, nilai in spec.items():
            _str_nonempty(code, "specificity (key)")
            if not _is_num(nilai) or nilai < 0 \
                    or nilai > MAX_SPECIFICITY:
                raise InputError(
                    f"specificity[{_ringkas_nilai(code)}]: "
                    f"must number "
                    f"0 <= specificity <= {MAX_SPECIFICITY:g}, "
                    f"can {_repr_aman(nilai)}")
            specificity[code] = float(nilai)
    elif "precedence" in raw:
        prec = raw["precedence"]
        if not isinstance(prec, list):
            raise InputError("precedence: must list code")
        if len(prec) > MAX_SPECIFICITY_ENTRIES:
            raise InputError(
                f"precedence: {len(prec)} entry exceed limit "
                f"{MAX_SPECIFICITY_ENTRIES}")
        prec = [_str_nonempty(c, "precedence") for c in prec]
        if len(set(prec)) != len(prec):
            raise InputError(
                f"precedence: duplicate "
                f"{_ringkas_duplikat(prec)}")
        specificity = {code: float(len(prec) - k)
                       for k, code in enumerate(prec)}
    # Kanonisasi specificity through equivalence_classes: member class
    # inheriting specificity its representative (and sebaliknya). Value different
    # for code that equivalent is contradiction -> rejected.
    specificity_kanonis = {}
    for code, nilai in specificity.items():
        wakil = canon.get(code, code)
        if (wakil in specificity_kanonis
                and specificity_kanonis[wakil] != nilai):
            raise InputError(
                f"specificity: code equivalent "
                f"{_ringkas_nilai(code)} (representative "
                f"{_ringkas_nilai(wakil)}) bernilai "
                f"{nilai:g} != "
                f"{specificity_kanonis[wakil]:g}")
        specificity_kanonis[wakil] = nilai
    specificity = dict(sorted(specificity_kanonis.items()))

    # Pair precedence explicit [generic, specific] — the only
    # relation that triggering suppression non-equivalent. End dikanonisasi
    # (member class inheriting pair its representative).
    pairs_raw = raw.get("precedence_pairs", [])
    if isinstance(pairs_raw, list) \
            and len(pairs_raw) > MAX_PRECEDENCE_PAIRS:
        raise InputError(
            f"precedence_pairs: {len(pairs_raw)} pair exceed "
            f"limit {MAX_PRECEDENCE_PAIRS} (closure without cap "
            f"quadratic — EGM6)")
    if not isinstance(pairs_raw, list):
        raise InputError("precedence_pairs: must list pair "
                         "[generic, specific]")
    precedence_pairs = []
    pair_set = set()
    for k, pasangan in enumerate(pairs_raw):
        if not isinstance(pasangan, list) or len(pasangan) != 2:
            raise InputError(f"precedence_pairs[{k}]: must "
                             f"[generik, spesifik]")
        generik, spesifik = (_str_nonempty(pasangan[0],
                                           f"precedence_pairs[{k}][0]"),
                             _str_nonempty(pasangan[1],
                                           f"precedence_pairs[{k}][1]"))
        generik = canon.get(generik, generik)
        spesifik = canon.get(spesifik, spesifik)
        if generik == spesifik:
            raise InputError(
                f"precedence_pairs[{k}]: generic and specific "
                f"equivalent/identical {_ringkas_nilai(generik)}")
        if (generik, spesifik) in pair_set:
            raise InputError(
                f"precedence_pairs: pair duplicate "
                f"{_ringkas_nilai([generik, spesifik])}")
        if (spesifik, generik) in pair_set:
            raise InputError(
                f"precedence_pairs: pair overturned "
                f"conflict "
                f"{_ringkas_nilai([generik, spesifik])}")
        pair_set.add((generik, spesifik))
        precedence_pairs.append((generik, spesifik))
    # Sequence pair dikanonisasi: permutation precedence_pairs
    # not change DAG, audit, or parameters report.
    precedence_pairs.sort()
    # DAG precedence: asiklik is proven Tarjan SCC iteratif,
    # ancestor (generic) each specific in-precompute only
    # until depth dmax=2 with cap closure/work, then
    # audit subsumption sample deterministic memverifikasi
    # tuple ancestors toward BFS depth <= 2 (EGM6).
    (precedence_closure, precedence_ancestors,
     precedence_audit) = _precedence_dag(precedence_pairs)
    # EGM15: component parameters estimate total report
    # (limit on serialization, for choose encode dumps
    # vs streaming ber-cap in CLI — not rejection):
    # member class + key specificity representative + end
    # pair precedence representative ter-escape, each
    # + quote/koma and overhead value/parenthesis loose.
    # Representative long terulang in specificity/pair is
    # amplifikasi serialization that same its class with
    # label per defect, only its count ber-cap entry.
    _cache_panjang = {}

    def _panjang_cache(teks):
        panjang = _cache_panjang.get(teks)
        if panjang is None:
            panjang = _panjang_terescape_json(teks)
            _cache_panjang[teks] = panjang
        return panjang

    estimasi_parameters = 1024
    for kelas in norm_classes:
        estimasi_parameters += 2 + sum(
            _panjang_cache(c) + 3 for c in kelas)
    estimasi_parameters += sum(
        _panjang_cache(c) + 32 for c in specificity)
    estimasi_parameters += sum(
        _panjang_cache(g) + _panjang_cache(s) + 8
        for g, s in precedence_pairs)

    alpha = _validasi_alpha(raw.get("alpha", DEFAULT_ALPHA))
    if alpha_override is not None:
        alpha = _validasi_alpha(alpha_override, "--alpha")
    ambang = _validasi_ambang(raw.get("iou_threshold",
                                      DEFAULT_IOU_THRESHOLD))
    if iou_override is not None:
        ambang = _validasi_ambang(iou_override, "--iou-threshold")

    if "bundles" in raw:
        if any(k in raw for k in ("gold", "predicted", "bundle_id")):
            raise InputError("input: 'bundles' must not dicampur "
                             "gold/predicted/bundle_id level on")
        bundles_raw = raw["bundles"]
        if isinstance(bundles_raw, list) \
                and len(bundles_raw) > MAX_BUNDLES:
            raise InputError(
                f"bundles: {len(bundles_raw)} bundle exceed "
                f"limit {MAX_BUNDLES}")
        if not isinstance(bundles_raw, list) or not bundles_raw:
            raise InputError("bundles: must list not-empty")
    else:
        if "gold" not in raw or "predicted" not in raw:
            raise InputError("input: must exists 'bundles', or "
                             "'gold' + 'predicted'")
        bundles_raw = [{"gold": raw["gold"],
                        "predicted": raw["predicted"]}]
        if "bundle_id" in raw:
            bundles_raw[0]["bundle_id"] = raw["bundle_id"]

    # Total defect checked from long list raw before
    # validation per defect: 2048 bundle x 1000 defect not
    # is validated one-one only for rejected cap total.
    total_mentah = 0
    for b in bundles_raw:
        if isinstance(b, dict):
            for sisi in ("gold", "predicted"):
                if isinstance(b.get(sisi), list):
                    total_mentah += len(b[sisi])
    if total_mentah > MAX_TOTAL_DEFECTS:
        raise InputError(
            f"input: {total_mentah} defect total exceed limit "
            f"{MAX_TOTAL_DEFECTS} (work matching total ber-cap)")
    # Total label + character string also checked pra-validation
    # with stop dini (EGM8): phase linear per label
    # proceed beberapa times, become 6.4 million label that valid per
    # cap per defect/total defect remain puluhan second.
    total_label = 0
    total_karakter = 0
    # EGM11 B1: estimate size per_code from code canonical
    # distinct, is calculated in pra-scan that same and
    # rejected Immediately when estimate pass cap — before
    # validation bundle, scoring, and per_code_out built.
    # First 15625 prediction ber-63 secondary distinct (label
    # 1 million) building dict report ~1 million entry per_code
    # (12,6 second, RSS 658 MB) new rejected cap output.
    # EGM15: pra-scan that same also calculating estimate
    # label canonical per appearance distinct per defect
    # (rejected above cap output — representative long
    # terulang per defect first building string ~470 MB
    # new rejected) and component raw estimate total
    # report (id/file/primary ter-escape weighted
    # its repetition in report + id prediction terpanjang
    # for kept_id terulang), limit on serialization
    # for choose encode CLI.
    code_distinct = {}
    estimasi_per_code = 0
    estimasi_per_code_total = 0
    estimasi_label = 0
    estimasi_mentah = 0
    total_pred_pindai = 0
    total_cacat_pindai = 0
    maks_id_pred = 16

    def catat_code_distinct(nilai):
        nonlocal estimasi_per_code, estimasi_per_code_total
        code = canon.get(nilai, nilai)
        panjang = code_distinct.get(code)
        if panjang is not None:
            return code, panjang
        panjang = _panjang_terescape_json(code)
        code_distinct[code] = panjang
        estimasi_per_code += _PER_CODE_ENTRY_OVERHEAD + panjang
        # Overhead limit on total report: entry
        # per_code terpanjang (digit count 7 + three
        # float repr full + koma) 173 + code ter-escape.
        estimasi_per_code_total += 176 + panjang
        if estimasi_per_code > MAX_PER_CODE_ESTIMATE_CHARS:
            raise InputError(
                f"input: estimate report per_code "
                f"{estimasi_per_code} character from "
                f"{len(code_distinct)} code canonical distinct "
                f"exceed cap estimate "
                f"{MAX_PER_CODE_ESTIMATE_CHARS} character "
                f"(dict per_code/report too large for "
                f"built — broken bundle or kurangi code "
                f"distinct per input)")
        return code, panjang

    def tambah_estimasi_label(panjang):
        nonlocal estimasi_label
        estimasi_label += panjang + 3
        if estimasi_label > MAX_LABEL_REPORT_ESTIMATE_CHARS:
            raise InputError(
                f"input: estimate report label canonical "
                f"{estimasi_label} character exceed cap "
                f"estimate {MAX_LABEL_REPORT_ESTIMATE_CHARS} "
                f"character (representative class equivalence long "
                f"terulang per defect in report — broken "
                f"bundle or kurangi defect/label)")

    for b in bundles_raw:
        if not isinstance(b, dict):
            continue
        for sisi in ("gold", "predicted"):
            daftar = b.get(sisi)
            if not isinstance(daftar, list):
                continue
            for d in daftar:
                if not isinstance(d, dict):
                    continue
                secondary = d.get("secondary")
                total_label += 1 + (len(secondary)
                                    if isinstance(secondary, list)
                                    else 0)
                if total_label > MAX_TOTAL_LABELS:
                    raise InputError(
                        f"input: total label exceed limit "
                        f"{MAX_TOTAL_LABELS} appearance label "
                        f"(work per label global ber-cap — EGM8)")
                for kunci in ("primary", "criterion", "file", "id"):
                    nilai = d.get(kunci)
                    if isinstance(nilai, str):
                        total_karakter += len(nilai)
                primary_mentah = d.get("primary")
                if not isinstance(primary_mentah, str):
                    primary_mentah = d.get("criterion")
                # Component raw estimate total report:
                # id prediction appear max 2x (unmatched+
                # false_blockers or deduped+merged_from),
                # id gold 1x, file/primary raw 1x
                # (unmatched/deduped); id automatic <= 16
                # character ter-escape + quote/koma.
                total_cacat_pindai += 1
                bobot_id = 2 if sisi == "predicted" else 1
                if sisi == "predicted":
                    total_pred_pindai += 1
                id_mentah = d.get("id")
                if isinstance(id_mentah, str):
                    panjang_id = _panjang_cache(id_mentah) + 3
                    estimasi_mentah += bobot_id * panjang_id
                    if sisi == "predicted" \
                            and panjang_id > maks_id_pred:
                        maks_id_pred = panjang_id
                else:
                    estimasi_mentah += bobot_id * 16
                file_mentah = d.get("file")
                if isinstance(file_mentah, str):
                    estimasi_mentah += \
                        _panjang_cache(file_mentah) + 3
                if isinstance(primary_mentah, str):
                    estimasi_mentah += \
                        _panjang_cache(primary_mentah) + 3
                # Label canonical distinct per defect: set
                # that equal to `labels` report unmatched
                # (secondary sekelas menyatu to one representative,
                # not is calculated per member) and limit on
                # matched_labels intersection.
                label_cacat = set()
                if isinstance(primary_mentah, str):
                    code, panjang = catat_code_distinct(
                        primary_mentah)
                    label_cacat.add(code)
                    tambah_estimasi_label(panjang)
                if isinstance(secondary, list):
                    for x in secondary:
                        if isinstance(x, str):
                            total_karakter += len(x)
                            code, panjang = \
                                catat_code_distinct(x)
                            if code not in label_cacat:
                                label_cacat.add(code)
                                tambah_estimasi_label(panjang)
                if total_karakter > MAX_TOTAL_STRING_CHARS:
                    raise InputError(
                        f"input: total character string defect "
                        f"exceed limit {MAX_TOTAL_STRING_CHARS} "
                        f"(work per character global ber-cap)")
    bundles = []
    for k, b in enumerate(bundles_raw):
        konteks = f"bundles[{k}]"
        if not isinstance(b, dict):
            raise InputError(f"{konteks}: must object")
        _tolak_kunci_asing(b, _BUNDLE_KEYS, konteks)
        if "gold" not in b or "predicted" not in b:
            raise InputError(f"{konteks}: must exists gold + predicted")
        bundle_id = b.get("bundle_id")
        if bundle_id is not None:
            bundle_id = _str_nonempty(bundle_id,
                                      f"{konteks}.bundle_id")
        bundle_baru = {
            "bundle_id": bundle_id,
            "gold": _validasi_sisi(b["gold"], f"{konteks}.gold", "gold"),
            "predicted": _validasi_sisi(b["predicted"],
                                        f"{konteks}.predicted", "pred"),
        }
        bundle_baru["digest_isi"] = _digest_isi_bundle(bundle_baru)
        bundles.append(bundle_baru)
    eksplisit = [b["bundle_id"] for b in bundles
                 if b["bundle_id"] is not None]
    if len(set(eksplisit)) != len(eksplisit):
        raise InputError(
            f"bundles: bundle_id duplicate "
            f"{_ringkas_duplikat(eksplisit)}")
    # Bundle_id automatic same like id defect (EGM7 B3):
    # evade tabrakan explicit "bundle-2" and free sequence
    # input — bundle without id is sorted digest content its canonical
    # (multiset defect second side without id; EGM8: digest, not
    # tuple content long that its comparison comparable size
    # bundle per comparison sort) then is given number smallest
    # that not yet used.
    terpakai = set(eksplisit)
    nomor = 1
    for bundle in sorted(
            (b for b in bundles if b["bundle_id"] is None),
            key=lambda b: b["digest_isi"]):
        while f"bundle-{nomor}" in terpakai:
            nomor += 1
        bundle["bundle_id"] = f"bundle-{nomor}"
        terpakai.add(bundle["bundle_id"])
        nomor += 1
    total_cacat = sum(len(b["gold"]) + len(b["predicted"])
                      for b in bundles)
    if total_cacat > MAX_TOTAL_DEFECTS:
        raise InputError(
            f"input: {total_cacat} defect total exceed limit "
            f"{MAX_TOTAL_DEFECTS} (work matching total ber-cap)")
    # EGM15: estimate total report = limit on long
    # serialization JSON compact report (label canonical +
    # per_code + parameters + string raw weighted
    # repetition + kept_id terpanjang x count prediction +
    # overhead structural/span/float loose per defect and
    # per bundle). CLI its using choose encode: <= cap
    # output dumps C once way proven <= cap, in
    # its on streaming ber-cap stop in cap. Estimate
    # this itself not reject any (rejection label/
    # per_code in pra-scan above); kelebihan estimate
    # only choose path streaming that more slow.
    total_pred = sum(len(b["predicted"]) for b in bundles)
    estimasi_laporan = (
        estimasi_parameters + estimasi_label
        + estimasi_per_code_total + estimasi_mentah
        + maks_id_pred * total_pred
        + 168 * total_cacat + 384 * len(bundles)
        + sum(_panjang_cache(b["bundle_id"]) + 3
              for b in bundles))

    return {"bundles": bundles, "canon": canon,
            "estimasi_laporan": estimasi_laporan,
            "equivalence_classes": norm_classes,
            "specificity": specificity,
            "precedence_pairs": precedence_pairs,
            "precedence_closure": precedence_closure,
            "precedence_ancestors": precedence_ancestors,
            "precedence_audit": precedence_audit,
            "alpha": alpha, "iou_threshold": ambang,
            # Threshold as Fraction desimal that dimaksud caller
            # (0.1 = 1/10, not float its binary) for comparison
            # IoU exact on span giant.
            "iou_threshold_fraction": Fraction(str(ambang))}


def _pindai_token_json(data, cap=MAX_JSON_STRUCTURAL_TOKENS,
                       cap_entri=MAX_JSON_OBJECT_ENTRIES):
    """Count token structural + entry object JSON pra-parse.

    EGM13 B2 + EGM14 B1: called on byte raw Before
    json.loads so that amplifikasi memory parse (10 million []
    30 MB -> RSS 814 MB; object 2.2 million entry k:v that
    token its structural pas below cap -> dict giant
    RSS 729 MB) rejected fail-closed exit 2 before one
    object also built. Token structural ({ [ ,) ber-cap
    `cap`, kolon outside string (= entry object k:v)
    ber-cap separate `cap_entry` terkalibrasi kebutuhan
    valid maximum. Path fast: count raw bytes.count
    (C) on entire data — if its second <= cap each-
    each, count outside string certain <= cap also
    (value back path fast is limit on raw
    token structural, not count exactly; caller
    only using decision cap-nya). Only if wrong
    one count raw pass cap-nya (parenthesis/koma/
    kolon inside string follow counted) segment outside
    string is calculated exactly:
    skip between mark quote with bytes.find + parity
    backslash before quote penutup (quote ter-escape not
    closing string), segment outside is calculated bytes.count
    ber-limit early/final without menyalin, and stop
    so total pass cap. String not closed: remainder
    data is considered inside string (JSON-nya itself will
    rejected parser exit 2). Memory additional O(1) outside
    byte input that already ber-cap. EGM15 minor: segment
    outside short (<= 16 byte, form general between string
    small) is calculated directly per byte without four call
    bytes.count, and run backslash long before quote
    is calculated window membesar + rstrip C — loop Python per
    byte old on run 20 million backslash 1.7 second, now
    ~0.1 second; run 1 (quote ter-escape general) remain path
    fast two check byte.
    """
    mentah = (data.count(b"{") + data.count(b"[")
              + data.count(b","))
    if mentah <= cap and data.count(b":") <= cap_entri:
        return mentah
    total = 0
    total_entri = 0
    pos = 0
    n = len(data)
    find = data.find
    count = data.count
    while pos < n:
        kutip = find(b'"', pos)
        akhir_segmen = n if kutip < 0 else kutip
        if akhir_segmen > pos:
            if akhir_segmen - pos <= 16:
                for c in data[pos:akhir_segmen]:
                    if c == 123 or c == 91 or c == 44:
                        total += 1
                    elif c == 58:
                        total_entri += 1
            else:
                total += (count(b"{", pos, akhir_segmen)
                          + count(b"[", pos, akhir_segmen)
                          + count(b",", pos, akhir_segmen))
                total_entri += count(
                    b":", pos, akhir_segmen)
            if total > cap:
                raise InputError(
                    f"JSON: token structural (parenthesis/koma in "
                    f"outside string) exceed limit {cap} "
                    f"(element/key JSON too many for "
                    f"in-parse in memory limited — broken "
                    f"bundle or kurangi defect/label)")
            if total_entri > cap_entri:
                raise InputError(
                    f"JSON: entry object (kolon outside "
                    f"string) exceed limit {cap_entri} "
                    f"(entry k:v JSON too many for "
                    f"in-parse in memory limited — broken "
                    f"bundle or kurangi defect/specificity)")
        if kutip < 0:
            break
        # Search quote penutup: quote that didahului backslash
        # berjumlah ganjil ter-escape, not penutup.
        j = kutip + 1
        pos = n
        while True:
            tutup = find(b'"', j)
            if tutup < 0:
                break
            if data[tutup - 1] != 92:
                pos = tutup + 1
                break
            if tutup - 2 <= kutip or data[tutup - 2] != 92:
                # Run exact 1 backslash: quote ter-escape.
                j = tutup + 1
                continue
            # Run >= 2: count its parity with window
            # membesar to belakang + rstrip C (EGM15 minor;
            # loop per byte old comparable long run).
            # Window that its entire backslash is expanded;
            # window contains byte other closing run inside
            # window that, become total copy O(long run)
            # work C and run between quote saling lepas.
            backslash = 0
            akhir_run = tutup
            ukuran = 64
            while akhir_run > kutip + 1:
                awal = akhir_run - ukuran
                if awal < kutip + 1:
                    awal = kutip + 1
                potong = data[awal:akhir_run]
                sisa = potong.rstrip(b"\\")
                backslash += len(potong) - len(sisa)
                if sisa:
                    break
                akhir_run = awal
                ukuran *= 8
            if backslash % 2 == 0:
                pos = tutup + 1
                break
            j = tutup + 1
    return total


def load_json_file(path, batas_waktu=None):
    """Read file JSON; key duplicate in level which also rejected.

    json.loads default silent-silent take value last for key
    duplicate — in here that input broken (fail-closed), not ditolerir.
    NaN/Infinity (not JSON valid) also rejected.

    EGM12 B2: cap byte ditegakkan at READ binary limited
    (total most many MAX_INPUT_BYTES + 1 byte), not
    st_size — file specific ber-st_size 0 pass check size
    old: symlink to /dev/zero read read_text without limit
    until MemoryError exit 1, FIFO without author menggantung
    in open/read. Now os.open O_NONBLOCK (FIFO without author
    that already opening directly EOF exit 2, not hang —
    author that new coming belakangan not ditunggu,
    fail-closed; FIFO that its author already opening remain
    read until EOF through select when datanya not yet arriving,
    ber-timeout read total MAX_INPUT_READ_TIMEOUT_SECONDS
    EGM15 — author that opening then silent/menetes without
    EOF first menggantung its during in select without timeout,
    now InputError exit 2 through limit that; `limit_time`
    only for self-test) and
    akumulasi stop so total pass cap -> InputError
    exit 2 with memory limited cap + 1 byte. EGM13 B2 +
    EGM14 B1: after byte readable, token structural And
    entry object (kolon) dipra-scan (_scan_token_json)
    before decode/parse — amplifikasi element or
    entry k:v JSON rejected before its object built.
    """
    try:
        fd = os.open(path, os.O_RDONLY
                     | getattr(os, "O_NONBLOCK", 0)
                     | getattr(os, "O_BINARY", 0))
    except OSError as exc:
        raise InputError(
            f"file cannot read: "
            f"{_potong_teks(str(exc))}") from exc
    potongan = []
    total = 0
    if batas_waktu is None:
        batas_waktu = MAX_INPUT_READ_TIMEOUT_SECONDS
    tenggat = time.monotonic() + batas_waktu
    try:
        while total <= MAX_INPUT_BYTES:
            try:
                chunk = os.read(
                    fd, min(1024 * 1024,
                            MAX_INPUT_BYTES + 1 - total))
            except BlockingIOError:
                # FIFO/pipe berpenulis that datanya not yet arriving:
                # wait data/EOF (semantic stream), not
                # piece become JSON broken, but only until
                # deadline read total (EGM15 minor: select
                # without timeout first menggantung its during
                # at author that opening then silent).
                # FIFO Without author not until here —
                # read-nya EOF b"" above.
                sisa = tenggat - time.monotonic()
                if sisa <= 0 or not select.select(
                        [fd], [], [], sisa)[0]:
                    raise InputError(
                        f"file not done read in "
                        f"{batas_waktu:g} second (FIFO/pipe "
                        f"berpenulis without data/EOF — timeout "
                        f"read fail-closed, not hang)")
                continue
            if not chunk:
                break
            potongan.append(chunk)
            total += len(chunk)
    except OSError as exc:
        raise InputError(
            f"file cannot read: "
            f"{_potong_teks(str(exc))}") from exc
    finally:
        os.close(fd)
    if total > MAX_INPUT_BYTES:
        raise InputError(
            f"file exceed limit {MAX_INPUT_BYTES} byte "
            f"(read limited {MAX_INPUT_BYTES + 1} byte; "
            f"size st_size not is believed)")
    data = b"".join(potongan)
    del potongan  # bebaskan copy chunk before pra-scan
    _pindai_token_json(data)
    try:
        teks = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InputError(
            f"file not UTF-8 valid: "
            f"{_potong_teks(str(exc))}") from exc

    def _tanpa_duplikat(pairs):
        obj = {}
        for kunci, nilai in pairs:
            if kunci in obj:
                raise InputError(
                    f"key JSON duplicate: "
                    f"{_ringkas_nilai(kunci)}")
            obj[kunci] = nilai
        return obj

    def _konstanta_terlarang(nama):
        raise InputError(
            f"constant JSON not valid: {_ringkas_nilai(nama)}")

    try:
        return json.loads(teks, object_pairs_hook=_tanpa_duplikat,
                          parse_constant=_konstanta_terlarang)
    except InputError:
        raise
    except RecursionError:
        # Nesting JSON extreme (e.g.. 100 thousand '[') menabrak
        # limit rekursi decoder — input broken fail-closed
        # exit 2, not crash exit 1 (EGM7 B4).
        raise InputError(
            "JSON broken: nesting too in") from None
    except ValueError as exc:
        raise InputError(
            f"JSON broken: {_potong_teks(str(exc))}") from exc


# ---------------------------------------------------------------- matching

def iou(span_a, span_b):
    """IoU two span inklusif [early, final] as Fraction exact.

    Float will membulatkan IoU span giant that exact below
    threshold become exact threshold (e.g.. big/(2*big+2) readable 0.5);
    Fraction mempertahankan sequence its exact for comparison
    >= threshold. Konversi float only for cost/report.
    """
    if span_a == span_b:
        return Fraction(1)
    inter = max(0, min(span_a[1], span_b[1]) - max(span_a[0], span_b[0]) + 1)
    union = (span_a[1] - span_a[0] + 1) + (span_b[1] - span_b[0] + 1) - inter
    return Fraction(inter, union) if union else Fraction(0)


def _label_kanonis(defect, canon):
    """(primary canonical, set label canonical) — secondary that
    equivalent with primary menyatu become one code."""
    if not canon:
        labels = set(defect["secondary"])
        labels.add(defect["primary"])
        return defect["primary"], labels
    primary = canon.get(defect["primary"], defect["primary"])
    labels = {primary}
    for s in defect["secondary"]:
        labels.add(canon.get(s, s))
    return primary, labels


def _bobot_label_global(bundles, canon):
    """Weight akuntansi global per code canonical.

    Return {code: (reward_tp, penalti_fp)} as Fraction exact
    from total appearance raw code in all prediction/gold all
    bundle: reward = 0.4/(P_c+G_c) (marginal macro-F1 code that,
    diskalakan), penalty FP slot suppression = 0.2/(P_c+G_c). Code that
    only appear in one side remain weighted (penalty garbage new
    P_c+G_c=1 is that terbesar).
    """
    total = {}
    for bundle in bundles:
        for sisi in ("predicted", "gold"):
            for defect in bundle[sisi]:
                for code in _label_kanonis(defect, canon)[1]:
                    total[code] = total.get(code, 0) + 1
    # Weight only depend denominator P_c+G_c: cache per
    # denominator so that 640 thousand code different not building
    # 1.28 million Fraction pembagian (EGM8 phase label).
    cache_penyesbut = {}
    bobot = {}
    for code, penyebut in total.items():
        nilai = cache_penyesbut.get(penyebut)
        if nilai is None:
            nilai = (Fraction(2, 5) / penyebut,
                     Fraction(1, 5) / penyebut)
            cache_penyesbut[penyebut] = nilai
        bobot[code] = nilai
    return bobot


def _biaya_label(pred, gold, canon, bobot, info_pred=None,
                 info_gold=None):
    """Cost label pair, or None if not exists label equivalent.

    Level primary (0 / 0.25 / 0.5) IS REDUCED reward TP label
    intersection weighted global. Not penalty symmetric-difference:
    |XOR| menyamakan less-secondary (FN) with complete+garbage
    (FP), even though akuntansi its global different — garbage FP in second
    choice, label complete that lose become FP+FN. That dibayar
    matching is TP that diraih; name label garbage not enter
    cost at all.
    """
    p_primary, p_labels = info_pred or _label_kanonis(pred, canon)
    g_primary, g_labels = info_gold or _label_kanonis(gold, canon)
    irisan = p_labels & g_labels
    if not irisan:
        return None
    if p_primary == g_primary:
        tingkat = 0.0
    elif p_primary in g_labels or g_primary in p_labels:
        tingkat = 0.25
    else:
        tingkat = 0.5
    # Count reward berpenyebut limited bit (EGM11 B3):
    # intersection 64 code berhitungan prima first berpenyebut
    # ~850 bit per cache-miss, charged only 3x label.
    reward = _jumlah_fraction_terbatas(
        bobot[code][0] for code in sorted(irisan))
    return tingkat - float(reward)


def _kunci_kanonis(defect, canon=None):
    """Sequence canonical defect: permutation input not change matching,
    suppression, or sequence report. Deliberately Without name
    primary/secondary: name label (including label garbage) not
    may cut off series. Count label is feature structural
    invariant renaming, become it mendahului id — id (apalagi id
    automatic positional for defect without id) only pemutus series
    last between defect that its structure also identical."""
    jumlah_label = len(_label_kanonis(defect, canon or {})[1])
    return (defect["file"], defect["span"], not defect["blocker"],
            jumlah_label, defect["id"])


def _ukuran_kelas(canon):
    """Size class equivalence per representative, exact.

    canon memetakan EVERY member (including representative) to representative,
    become count value canon is size its class exactly —
    adding 1 again for representative is off-by-one (EGM7 M3:
    class 2 member readable 3, class single default 1).
    """
    ukuran = {}
    for wakil in canon.values():
        ukuran[wakil] = ukuran.get(wakil, 0) + 1
    return ukuran


def _turunan_precedence(ancestors):
    """Descendant (depth <= dmax) per generic, sorted."""
    turunan = {}
    for spesifik, generiks in ancestors.items():
        for generik in generiks:
            turunan.setdefault(generik, []).append(spesifik)
    return {generik: tuple(sorted(spesifiks))
            for generik, spesifiks in turunan.items()}


def _fitur_kode(code, specificity, bobot):
    """Feature renaming-invariant one code: specificity
    tertransformasi + reward appearance its global."""
    spec = specificity.get(code, 0.0)
    return (Fraction(spec / (1.0 + spec)) if spec > 0
            else Fraction(0),
            (bobot or {}).get(code, _BOBOT_DEFAULT)[0])


def _tanda_struktural(defect, canon, specificity, ancestors,
                      keturunan, bobot, ukuran_kelas,
                      turunan=None, anggota_kelas=None,
                      cache_fitur=None, cache_tanda=None):
    """Signature structural defect Without id and Without name label.

    Feature invariant renaming label consistent + permutation input:
    file, span, blocker, count label, specificity primary,
    count + feature (specificity/reward) ancestor/descendant
    precedence depth <= dmax, size + feature member class
    equivalence primary, and multiset reward label (denominator
    appearance its global). Count ancestor/descendant only
    not enough (EGM7 B2: relation internal different with
    count same flip score when pool jenuh) — feature
    its relation follow. Series that tersisa after benefit +
    composition benefit decided content label (primary/secondary)
    as pemutus free-sequence last in sort canonical,
    not id positional. Multiset feature/reward enter mark
    as digest berukuran remain (EGM8): tuple feature
    ancestor/class can ribuan element and tuple reward 64
    Fraction — comparison sort on tuple that comparable
    its long per comparison, work factor label/relation
    not terbebankan. Digest remain invariant renaming/permutation;
    sequence digest not sequence leksikografis multisetnya.
    """
    if cache_tanda is not None and id(defect) in cache_tanda:
        return cache_tanda[id(defect)]
    primary, labels = _label_kanonis(defect, canon)
    spec = specificity.get(primary, 0.0)
    reward = _digest_multiset_fraction(
        bobot.get(code, _BOBOT_DEFAULT)[0] for code in labels)
    # Feature relation per primary in-cache caller: primary that
    # same repeatedly in many defect/bundle, ancestor-nya can
    # ribuan — building tuple its sorted per defect quadratic.
    # Total construction feature on primary different bound
    # closure precedence + member class (ber-cap).
    if cache_fitur is not None and primary in cache_fitur:
        fitur_ancestor, fitur_turunan, fitur_kelas = \
            cache_fitur[primary]
    else:
        fitur_ancestor = _digest_objek(tuple(sorted(
            _fitur_kode(code, specificity, bobot)
            for code in ancestors.get(primary, ()))))
        fitur_turunan = _digest_objek(tuple(sorted(
            _fitur_kode(code, specificity, bobot)
            for code in (turunan or {}).get(primary, ()))))
        fitur_kelas = _digest_objek(tuple(sorted(
            _fitur_kode(code, specificity, bobot)
            for code in (anggota_kelas or {}).get(primary, ()))))
        if cache_fitur is not None:
            cache_fitur[primary] = (fitur_ancestor, fitur_turunan,
                                    fitur_kelas)
    tanda = (defect["file"], defect["span"], not defect["blocker"],
             len(labels), -Fraction(spec / (1.0 + spec))
             if spec > 0 else Fraction(0),
             -len(ancestors.get(primary, ())), fitur_ancestor,
             -keturunan.get(primary, 0), fitur_turunan,
             -ukuran_kelas.get(primary, 1), fitur_kelas, reward)
    if cache_tanda is not None:
        cache_tanda[id(defect)] = tanda
    return tanda


def _keturunan_precedence(ancestors):
    """Count descendant (depth <= dmax) per generic, once.

    Is calculated once per input by score_input: its building per
    bundle make work closure x count bundle (65536 x 2048
    adversarial) even though ancestors not change between bundle.
    """
    keturunan = {}
    for generiks in ancestors.values():
        for generik in generiks:
            keturunan[generik] = keturunan.get(generik, 0) + 1
    return keturunan


def _canonical_sort_dedup_findings(predicted, gold, canon,
                                   specificity, ancestors, bobot,
                                   keturunan=None, turunan=None,
                                   anggota_kelas=None,
                                   ukuran_kelas=None,
                                   cache_fitur=None,
                                   cache_tanda=None):
    """Sort canonical + dedup finding exact before scoring (EGM6).

    Return (predicted, gold, eligible_pred, eligible_gold,
    key_pred, key_gold, rank_pred, rank_gold): second side sorted signature
    structural then content label (primary, secondary — pemutus
    free-sequence; id only after content identical, that mean
    finding exact same), eligible_* = index representative each group
    finding Exact identical (file, span, blocker, primary,
    set secondary exactly the same), key_* = (mark
    structural, primary, digest secondary) sejajar list
    sorted, and rank_* = rank key terkompresi
    (key identical berbagi rank) for digit series
    matching — is calculated from list sorted, not
    sorted(set(key)) that its comparison repeating work
    sort. Id positional/explicit
    no longer cut off series between content different (EGM7 B1):
    permutation input not change sequence canonical.
    Dedup this NOT dedup buta pra-matching round 1: only
    finding that identical exactly that berbagi one slot matching
    (kapasitas unit per finding ground-truth and per prediction —
    duplicate exact cannot mencocokkan two gold identical
    become two TP, and one prediction not mencocokkan two
    gold). Duplicate non-representative remain exists in list: it remain
    can ter-suppress pasca-matching, and if not, remain FP
    (prediction) / FN (gold) full — akuntansi not dimakan
    dedup, only kapasitas matchingnya that unit. Defect different
    ber-span same (code/secondary/blocker different) never
    ter-dedup.
    """
    if keturunan is None:
        keturunan = _keturunan_precedence(ancestors)
    if ukuran_kelas is None:
        ukuran_kelas = _ukuran_kelas(canon)
    if turunan is None:
        turunan = _turunan_precedence(ancestors)
    if anggota_kelas is None:
        anggota_kelas = {}
        for code, wakil in canon.items():
            anggota_kelas.setdefault(wakil, []).append(code)
    if cache_fitur is None:
        cache_fitur = {}

    def siapkan(defects):
        berpasangan = [
            ((_tanda_struktural(d, canon, specificity, ancestors,
                                keturunan, bobot, ukuran_kelas,
                                turunan, anggota_kelas,
                                cache_fitur, cache_tanda),
              d["primary"],
              _digest_objek(tuple(d["secondary"]))), d)
            for d in defects]
        berpasangan.sort(key=lambda pasangan: (pasangan[0],
                                               pasangan[1]["id"]))
        terurut = [d for _kunci, d in berpasangan]
        kunci = [k for k, _d in berpasangan]
        layak = set()
        terlihat = set()
        peringkat = []
        for i, d in enumerate(terurut):
            # Mark exact RAW: primary equivalent but
            # different (K-DOC-01 vs K-DOC-02) can two defect
            # different ber-span same (P1) — not duplicate exact.
            # Digest secondary key[i][2] replace tuple
            # secondary (hash tuple 63 string per defect).
            tanda_eksak = (d["file"], d["span"], d["blocker"],
                           d["primary"], kunci[i][2])
            if tanda_eksak not in terlihat:
                terlihat.add(tanda_eksak)
                layak.add(i)
            if i == 0 or kunci[i] != kunci[i - 1]:
                peringkat.append(
                    peringkat[-1] + 1 if peringkat else 0)
            else:
                peringkat.append(peringkat[-1])
        return terurut, layak, kunci, peringkat

    (pred_terurut, layak_pred, kunci_pred,
     peringkat_pred) = siapkan(predicted)
    (gold_terurut, layak_gold, kunci_gold,
     peringkat_gold) = siapkan(gold)
    return (pred_terurut, gold_terurut, layak_pred, layak_gold,
            kunci_pred, kunci_gold, peringkat_pred, peringkat_gold)


def _relasi_internal_bundle(bundle, canon, ancestors, bobot,
                            ambang_fraction, turunan=None,
                            anggaran=None):
    """Multiset relation internal bundle, renaming-invariant.

    Relation that determine result inside bundle: pair
    prediction-gold that eligible match (level primary, IoU,
    digest reward intersection, blocker, count label) and pair
    generic->parent that eligible suppression (reason equivalence/
    precedence, IoU, blocker, count label, digest reward
    secondary generic, secondary duplicate/calon TP). Mark
    bundle old only calculating ancestor/descendant per
    defect: two bundle berhitungan same but relation
    its internal different (generic blocker menempel candidate A in
    one bundle, candidate B in bundle other) series, and saturasi
    pool budget global flip score follow permutation
    bundle without bundle_id (EGM7 B2).

    EGM8: estimate work relation (posting index label +
    iteration derived primary different + pair candidate
    suppression + entry relation + intersection label per pair mark
    hand different + sort entry) charged to pool relation
    Global entire input Before relation built — cap
    potensial 100 thousand per bundle old ber-reset follow
    count bundle and factor label intersection/reward-nya not
    charged. Above remainder pool its summary marker size
    only (deterministic free sequence; alokasi pool by
    caller in sequence digest content bundle so that permutation
    not change bundle which that terdegradasi) and digest
    content bundle in _mark_bundle that cut off sequence process.
    Reward intersection/secondary enter as digest (tuple reward
    64 Fraction per entry make sort relation comparable factor
    label per comparison) and in-cache per pair mark
    hand label; reward secondary is calculated once per
    prediction, not per relation.

    EGM9 B1: list candidate suppression per primary first built
    Before estimate checked to pool and degradasi not
    mengonsumsi pool — precedence [A{i}, B] (i<500) with
    500 prediction A{i} + 500 B per bundle building 250.500
    tuple candidate per bundle, then terdegradasi marker
    size with pool intact, repeatedly 99 bundle = 8.4 second.
    Now pasangan_suppression diestimasi from aggregate count
    primary (Σ count x Σ count primary+its derived, without
    list candidate), degradasi membebankan/menghabiskan remainder
    pool relation (alokasi sequence digest content caller, become
    permutation bundle not change bundle which that
    terdegradasi), pool exhausted directly marker size without
    construction any, and list candidate only built
    after estimate pass + charged (entry its construction
    <= pasangan_suppression that already charged).

    EGM10 B1 (audit consistency pattern matching): intersection label
    relation first charged pasangan_sig x average_label —
    flat-flat that same that ditarik fall filler 1-label,
    even though digest Fraction intersection aktual comparable label
    pair mark its hand itself. Now estimate base
    (posting/pair/entry/sort) checked + charged before
    signature built, then each cache-miss intersection
    prediction-gold, intersection secondary-parent, and digest
    reward secondary charged 3 x min(label second side)
    (digest secondary: 3 x count secondary-nya) Before
    intersection/digest that built; pass remainder pool =
    degradasi marker size + pool exhausted (work that already
    terlanjur built comparable pool that terbebankan).
    Flat-flat label not used again in path this.
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    predicted = bundle["predicted"]
    gold = bundle["gold"]
    if not predicted:
        return (0, ())
    if anggaran["relasi"] <= 0:
        return (1, len(predicted), len(gold))
    info_pred = [_label_kanonis(d, canon) for d in predicted]
    info_gold = [_label_kanonis(d, canon) for d in gold]
    gold_per_label = {}
    for j, (_primary, labels) in enumerate(info_gold):
        for code in labels:
            gold_per_label.setdefault(code, []).append(j)
    pred_per_kanonis = {}
    for i, (primary, _labels) in enumerate(info_pred):
        pred_per_kanonis.setdefault(primary, []).append(i)
    if turunan is None:
        turunan = _turunan_precedence(ancestors)
    # --- Estimate work before enumerasi relation built.
    posting_total = 0
    for _primary, labels in info_pred:
        posting_total += sum(len(gold_per_label.get(code, ()))
                             for code in labels)
    hitung_primary = {}
    for primary, _labels in info_pred:
        hitung_primary[primary] = hitung_primary.get(primary, 0) + 1
    # Iteration derived per primary different itself is work:
    # primary with 8000 descendant in 2048 bundle first
    # building set its candidate per prediction per bundle.
    kerja_turunan = sum(len(turunan.get(primary, ()))
                        for primary in hitung_primary)
    if kerja_turunan > anggaran["relasi"]:
        # Degradasi charged to pool (EGM9 B1): remainder pool
        # exhausted, bundle next directly marker size
        # without repeating construction/estimate that same.
        anggaran["relasi"] = 0
        return (1, len(predicted), len(gold))
    # Pair suppression from aggregate count only (EGM9 B1):
    # len(candidate[primary]) exactly count primary that
    # itself + count each its derived — list its candidate
    # NOT built before estimate pass pool below.
    pasangan_supresi = 0
    for primary, jumlah in hitung_primary.items():
        len_kandidat = jumlah + sum(
            hitung_primary.get(code, 0)
            for code in turunan.get(primary, ()))
        pasangan_supresi += jumlah * len_kandidat
    # Limit below estimate (posting + work_derived +
    # pair + 4x entry_on >= pair): if that only in
    # on remainder pool, degradasi without construction signature.
    if posting_total + kerja_turunan \
            + 5 * pasangan_supresi > anggaran["relasi"]:
        anggaran["relasi"] = 0
        return (1, len(predicted), len(gold))
    entri_pg = min(len(predicted) * len(gold), posting_total)
    entri_atas = entri_pg + pasangan_supresi
    # Estimate base without intersection (EGM10 B1): checked +
    # charged Before signature label built.
    # Intersection/digest per pair signature aktual
    # charged per unit below (3 x min label second
    # side) — not pasangan_sig x flat-flat label bundle,
    # that ditarik fall filler 1-label even though pair
    # ber-64 label pay digest Fraction 63 label.
    estimasi_dasar = (posting_total + pasangan_supresi
                      + kerja_turunan + entri_atas * 4
                      + entri_atas
                      * max(1, entri_atas.bit_length()))
    if estimasi_dasar > anggaran["relasi"]:
        anggaran["relasi"] = 0
        return (1, len(predicted), len(gold))
    anggaran["relasi"] -= estimasi_dasar

    def bebankan_irisan_relasi(jumlah):
        # True = pass + terbebankan; False = degradasi
        # marker size + pool exhausted (EGM9/EGM10), intersection/
        # digest unit this NOT built.
        if jumlah > anggaran["relasi"]:
            anggaran["relasi"] = 0
            return False
        anggaran["relasi"] -= jumlah
        return True

    sig_pred = {}
    sig_id_pred = []
    for _primary, labels in info_pred:
        kunci_sig = frozenset(labels)
        sig_id_pred.append(sig_pred.setdefault(kunci_sig,
                                               len(sig_pred)))
    sig_gold = {}
    sig_id_gold = []
    for _primary, labels in info_gold:
        kunci_sig = frozenset(labels)
        sig_id_gold.append(sig_gold.setdefault(kunci_sig,
                                               len(sig_gold)))
    sec_kanonis = [frozenset(canon.get(x, x)
                             for x in d["secondary"])
                   for d in predicted]
    sig_sec = {}
    sig_id_sec = [sig_sec.setdefault(sec, len(sig_sec))
                  for sec in sec_kanonis]
    # List candidate new built in here (EGM9 B1): total
    # its entry <= pasangan_suppression that already charged.
    kandidat_per_primary = {}
    for primary in hitung_primary:
        kandidat = []
        for code in (primary,) + tuple(turunan.get(primary, ())):
            kandidat.extend((j, code)
                            for j in pred_per_kanonis.get(code, ()))
        kandidat_per_primary[primary] = kandidat

    def reward_digest(codes):
        return _digest_multiset_fraction(
            (bobot or {}).get(code, _BOBOT_DEFAULT)[0]
            for code in codes)

    cache_reward_irisan = {}
    cache_sec = {}
    cache_iou = {}

    def iou_cache(span_a, span_b):
        kunci = (span_a, span_b)
        hasil = cache_iou.get(kunci)
        if hasil is None:
            hasil = iou(span_a, span_b)
            cache_iou[kunci] = hasil
        return hasil
    # Digest reward secondary lazy: only prediction that
    # correct-correct form relation suppression that its pay
    # (first all prediction x 63 label although its relation empty).
    reward_secondary = [None] * len(predicted)
    relasi = []
    pasangan_pg = set()
    for i, (_primary, labels) in enumerate(info_pred):
        for code in labels:
            for j in gold_per_label.get(code, ()):
                pasangan_pg.add((i, j))
    for i, j in pasangan_pg:
        pred, g = predicted[i], gold[j]
        if pred["file"] != g["file"]:
            continue
        tumpang = iou_cache(pred["span"], g["span"])
        if tumpang < ambang_fraction:
            continue
        p_primary, p_labels = info_pred[i]
        g_primary, g_labels = info_gold[j]
        if p_primary == g_primary:
            tingkat = 0
        elif p_primary in g_labels or g_primary in p_labels:
            tingkat = 1
        else:
            tingkat = 2
        kunci_cache = (sig_id_pred[i], sig_id_gold[j])
        digest_irisan = cache_reward_irisan.get(kunci_cache)
        if digest_irisan is None:
            if not bebankan_irisan_relasi(
                    3 * min(len(p_labels), len(g_labels))):
                return (1, len(predicted), len(gold))
            digest_irisan = reward_digest(p_labels & g_labels)
            cache_reward_irisan[kunci_cache] = digest_irisan
        relasi.append((0, tingkat, tumpang, digest_irisan,
                       int(pred["blocker"]), int(g["blocker"]),
                       len(p_labels), len(g_labels)))
    for i, pred in enumerate(predicted):
        p_primary, _p_labels = info_pred[i]
        secondary = sec_kanonis[i]
        for j, code in kandidat_per_primary[p_primary]:
            if j == i:
                continue
            induk = predicted[j]
            if induk["file"] != pred["file"] \
                    or induk["primary"] == pred["primary"]:
                continue
            tumpang = iou_cache(pred["span"], induk["span"])
            if tumpang < ambang_fraction:
                continue
            _j_primary, j_labels = info_pred[j]
            kunci_cache = (sig_id_sec[i], sig_id_pred[j])
            hitung_sec = cache_sec.get(kunci_cache)
            if hitung_sec is None:
                if not bebankan_irisan_relasi(
                        3 * min(len(secondary), len(j_labels))):
                    return (1, len(predicted), len(gold))
                duplikat = len(secondary & j_labels)
                hitung_sec = (duplikat, len(secondary) - duplikat)
                cache_sec[kunci_cache] = hitung_sec
            if reward_secondary[i] is None:
                if not bebankan_irisan_relasi(3 * len(secondary)):
                    return (1, len(predicted), len(gold))
                reward_secondary[i] = reward_digest(secondary)
            relasi.append((
                1, 0 if code == p_primary else 1, tumpang,
                int(pred["blocker"]), int(induk["blocker"]),
                len(info_pred[i][1]), len(j_labels),
                reward_secondary[i],
                hitung_sec[0], hitung_sec[1]))
    return (0, tuple(sorted(relasi)))


def _tanda_bundle(bundle, canon, specificity, ancestors,
                  keturunan=None, bobot=None,
                  ambang_fraction=Fraction(1, 2), turunan=None,
                  anggota_kelas=None, ukuran_kelas=None,
                  cache_fitur=None, anggaran=None,
                  cache_tanda=None):
    """Signature bundle for sequence process canonical.

    Pool budget global dibagi all bundle: bundle that
    diproses more first getting pool more large, become sequence
    process Must not follow sequence input — saturasi pool
    will flip score follow permutation bundle (EGM6/B2).
    Sequence process is sorted: (1) mark structural full per
    defect (digest feature relation ancestor/descendant/class,
    size class exact), (2) multiset relation internal bundle
    (pair eligible match + eligible suppression, work its relation
    charged pool relation global — caller mengalokasikan
    pool that in sequence digest content bundle), (3) digest content
    bundle exactly (multiset defect second side without id) as
    pemutus free-sequence last — two bundle that its mark
    same until digest content is bundle that same (tabrakan
    digest ignored), sequence process in its between not
    change score aggregate. Report remain sequence input.
    Kualifikasi: digest content using name label, become renaming
    label can change sequence process bundle that structural+
    its relation series exactly when pool jenuh (stated in
    references; permutation never its change).
    """
    if keturunan is None:
        keturunan = _keturunan_precedence(ancestors)
    if ukuran_kelas is None:
        ukuran_kelas = _ukuran_kelas(canon)
    if turunan is None:
        turunan = _turunan_precedence(ancestors)
    if anggota_kelas is None:
        anggota_kelas = {}
        for code, wakil in canon.items():
            anggota_kelas.setdefault(wakil, []).append(code)
    if cache_fitur is None:
        cache_fitur = {}

    def tanda_sisi(defects):
        return tuple(sorted(
            _tanda_struktural(d, canon, specificity, ancestors,
                              keturunan, bobot or {},
                              ukuran_kelas, turunan, anggota_kelas,
                              cache_fitur, cache_tanda)
            for d in defects))

    return (tanda_sisi(bundle["gold"]),
            tanda_sisi(bundle["predicted"]),
            _relasi_internal_bundle(bundle, canon, ancestors,
                                    bobot, ambang_fraction,
                                    turunan, anggaran),
            bundle.get("digest_isi")
            or _digest_isi_bundle(bundle))


def _kredit_supresi_seri(predicted, gold, canon, precedence_closure,
                         ambang_fraction, bobot, anggaran=None,
                         kembalikan_manfaat=False, ancestors=None,
                         pasangan_tepi=None):
    """Credit epsilon konsekuensi suppression per pair (pred, gold).

    If prediction i match to gold j, prediction other k that not
    match can ter-suppress by i (requirement that equal to
    suppress_duplicates: file same, primary different, IoU >=
    threshold to i And to gold j, relation equivalence/
    precedence_pairs). Benefit akuntansi penyerapan k: FP
    primary k missing (penalty FP weighted global), secondary k
    that already exists in label i no longer FP duplicate, secondary
    k that belonging gold j become TP (reward TP), and false
    blocker terhindari if k blocker. Without credit this, series
    cost matching decided sequence line/id automatic positional
    — pemenang DATA vs CODE+[TEST] (series exactly) reverse
    follow permutation input without id, and false_blockers follow
    reverse because that lose absorbed only if CODE that
    win (EGM4). Credit limited _SUPPRESSION_TIE_EPSILON
    through B/(B+0.01) so that remain below epsilon blocker and
    only cut off series (difference cost real above ~4e-10
    not diganggu).

    Is calculated per group mark-hand (file, span, blocker,
    primary, set label) so that case identical massal not
    quadratic-kubik; weight label from appearance its global,
    become renaming label consistent not change credit.
    EGM8 B1: group candidate absorbed diindeks per primary
    canonical (candidate parent A only group berprimary canonical A
    or ancestor precedence-nya) and ENTIRE work loop
    charged to pool credit global Before loop built,
    including factor its label: estimate candidate =
    Σ_parent Σ_group candidate (1 + |secondary candidate|) from
    aggregate index per code, estimate gate gold =
    group_pred x group_gold + group_gold x Σ_entry absorbed
    (1 + |calon TP|). First only pair group that charged
    and loop secondary 63 per pair group leak outside pool
    (class equivalence 400 + 400 prediction ber-63 secondary +
    400 gold = 46,5 second, cap 1000 ~290 second). Estimate
    candidate above remainder pool -> credit/benefit/composition zero
    for bundle this; only gate gold that above remainder pool
    -> potensi suppression without gate gold/TP secondary (remain
    invariant permutation; stated in references).
    EGM9 M1: list candidate per canonical first built
    Before check estimate that (pattern EGM9 B1 relation) —
    precedence [A, B{i}] with 500 group A + 500 B{i} per
    bundle building 250.500 entry candidate per bundle
    before credit zero decided, repeatedly 99 bundle = 5.9
    second. Now work_label diestimasi from aggregate index
    per code only (without list candidate; iteration ancestor-nya
    already charged work_index to pool credit, including
    when terdegradasi), and list candidate only built
    after estimate pass + charged (entry its construction
    <= Σ work_label that already charged berfaktor 3).

    EGM16 B1: pasangan_edge (list (index prediction, index
    gold) edge candidate matching from caller) membatasi
    benefit only to pair group parent x gold that correct-
    correct used matching — parent outside edge not built
    list its absorbed and gold outside edge not is calculated
    benefit/gate-nya (first entire parent x gold: 660 thousand
    entry not terpakai, 11,97 second/RSS 576 MB from input
    0.17 MB). Without pasangan_edge (caller directly) all
    pair remain is calculated, but bebangan benefit now
    berfaktor puluhan per entry (24 + 8/entry absorbed +
    4/label calon TP, measured ~13 mikrodetik/entry) and
    count entry ber-cap _SUPPRESSION_CREDIT_MAX_ENTRIES:
    above remainder pool/cap degradasi potensi without gate gold.
    Dict gate group-k x group-gold full deleted; gate file+
    IoU is calculated on-the-fly per entry absorbed at gold
    its edge only (cache IoU per pair span that is requested).

    EGM6 saturasi: credit epsilon B/(B+0.01) jenuh — benefit
    large that different (50 vs 40 report absorbed) same-same
    membulat to credit terskala that same and pemenang series
    reverse follow permutation input. Therefore benefit
    is calculated Exact as Fraction (didiskon
    SUPPRESSION_DISCOUNT/EXACT_MATCH_WEIGHT = 0.5 < 1).
    EGM7 B1 composition: total benefit can series exactly with
    composition different — candidate A menyerap one false blocker
    (benefit 1/5), candidate B menyerap penalty label senilai
    same — and series that first falling to id positional so that
    false_blockers reverse 1 vs 2 follow permutation without
    id. Therefore composition benefit dikembalikan also as
    tuple digit series leksikografik after total benefit:
    (false blocker absorbed, count absorbed, TP secondary
    tergabung, -secondary garbage tergabung, secondary duplicate
    absorbed), dimaksimalkan sequentially.

    Form result: return_benefit=True -> (kredit_group,
    benefit_group, composition_group, group_pred_of, group_gold_of)
    with dict sparse berkunci (group_pred, group_gold) — key
    (group_pred, -1) mean potensi without gate, same for
    all gold — so that matrix dense pred x gold not built
    (EGM8 B3). Without return_benefit -> matrix credit
    float sejajar predicted x gold (caller directly).
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    kredit_grup = {}
    manfaat_grup = {}
    komposisi_grup = {}

    def hasil(grup_pred_of, grup_gold_of):
        if kembalikan_manfaat:
            return (kredit_grup, manfaat_grup, komposisi_grup,
                    grup_pred_of, grup_gold_of)
        kredit = [[0.0] * len(gold) for _ in predicted]
        for i, a in enumerate(grup_pred_of):
            nilai = kredit_grup.get((a, -1))
            if nilai is not None:
                kredit[i] = [nilai] * len(gold)
            for j, g in enumerate(grup_gold_of):
                nilai = kredit_grup.get((a, g))
                if nilai is not None:
                    kredit[i][j] = nilai
        return kredit

    if not predicted or not gold \
            or (not precedence_closure and not canon):
        return hasil([0] * len(predicted), [0] * len(gold))
    if ancestors is None:
        ancestors = {}
        for generik, spesifik in precedence_closure:
            ancestors.setdefault(spesifik, set()).add(generik)

    def tanda_pred(d):
        primary, labels = _label_kanonis(d, canon)
        # Secondary tuple TERURUT, not frozenset (EGM12 M1):
        # loop benefit/calon-TP mengiterasinya and count
        # Fraction berskala repeat depend sequence — sequence
        # frozenset string follow PYTHONHASHSEED so that
        # benefit credit different between process. Tuple sorted
        # same for set that same (key group remain valid).
        return (d["file"], d["span"], d["blocker"], d["primary"],
                primary, frozenset(labels),
                tuple(sorted({canon.get(s, s)
                              for s in d["secondary"]})))

    grup_pred = {}
    grup_pred_of = []
    for i, d in enumerate(predicted):
        tanda = tanda_pred(d)
        if tanda not in grup_pred:
            grup_pred[tanda] = len(grup_pred)
        grup_pred_of.append(grup_pred[tanda])
    grup_gold = {}
    grup_gold_of = []
    for j, d in enumerate(gold):
        _primary, labels = _label_kanonis(d, canon)
        tanda = (d["file"], d["span"], frozenset(labels))
        if tanda not in grup_gold:
            grup_gold[tanda] = len(grup_gold)
        grup_gold_of.append(grup_gold[tanda])
    tanda_preds = [None] * len(grup_pred)
    for tanda, idx in grup_pred.items():
        tanda_preds[idx] = tanda
    tanda_golds = [None] * len(grup_gold)
    for tanda, idx in grup_gold.items():
        tanda_golds[idx] = tanda
    jumlah_per_grup_pred = [0] * len(tanda_preds)
    for a in grup_pred_of:
        jumlah_per_grup_pred[a] += 1
    # Pair group that its benefit correct-correct is requested
    # (EGM16 B1): edge candidate matching only, sorted unique
    # so that sequence count/alokasi pool free permutation edge.
    if pasangan_tepi is None:
        pasangan_diminta = None
        induk_diminta = None
    else:
        pasangan_diminta = sorted({
            (grup_pred_of[i], grup_gold_of[j])
            for i, j in pasangan_tepi})
        induk_diminta = {a for a, _g in pasangan_diminta}
        if not pasangan_diminta:
            return hasil(grup_pred_of, grup_gold_of)
    # Index group candidate per primary canonical + aggregate work
    # its label: Σ_group (1 + |secondary|) per code, so that
    # estimate factor label candidate is calculated from aggregate
    # without mengiterasi pair its group (EGM8 B1).
    indeks_kanonis = {}
    for idx, tanda in enumerate(tanda_preds):
        entri = indeks_kanonis.setdefault(tanda[4], [0, []])
        entri[0] += 1 + len(tanda[6])
        entri[1].append(idx)
    hitung_induk_per_kanonis = {}
    for idx, tanda in enumerate(tanda_preds):
        if induk_diminta is not None \
                and idx not in induk_diminta:
            continue
        hitung_induk_per_kanonis[tanda[4]] = \
            hitung_induk_per_kanonis.get(tanda[4], 0) + 1
    # Estimate iteration ancestor per primary canonical different
    # first (len() O(1) per code): above remainder pool credit
    # zero before ancestor which also diiterasi.
    kerja_indeks = sum(1 + len(ancestors.get(kanonis, ()))
                       for kanonis in hitung_induk_per_kanonis)
    if kerja_indeks > anggaran["kredit"]:
        return hasil(grup_pred_of, grup_gold_of)
    anggaran["kredit"] -= kerja_indeks
    # Work label from aggregate index only (EGM9 M1): list
    # candidate per canonical NOT built before estimate
    # pass pool below — its construction itself first leak
    # repeatedly per bundle when credit terdegradasi zero.
    estimasi_kandidat = 0
    for kanonis, jumlah_induk in hitung_induk_per_kanonis.items():
        grup_kandidat = 0
        sec_kandidat = 0
        for code in (kanonis,) + tuple(
                sorted(ancestors.get(kanonis, ()))):
            entri = indeks_kanonis.get(code)
            if entri is not None:
                grup_kandidat += len(entri[1])
                sec_kandidat += entri[0] - len(entri[1])
        # Calibration EGM16: construction entry absorbed measured
        # ~4.2 mikrodetik/group candidate ber-secondary 0
        # (check file/primary/IoU + tuple entry) and loop
        # secondary-nya ~0.8 mikrodetik/label terburuk
        # (keanggotaan + count Fraction duplicate); unit
        # pool credit ~0.4 mikrodetik, become 12/group + 2/label.
        # Factor old 3 x (1 + secondary) membebankan group
        # secondary-0 only 3 unit (~1.2 mikrodetik).
        estimasi_kandidat += jumlah_induk * (
            12 * grup_kandidat + 2 * sec_kandidat)
    if estimasi_kandidat > anggaran["kredit"]:
        return hasil(grup_pred_of, grup_gold_of)
    anggaran["kredit"] -= estimasi_kandidat
    kandidat_per_kanonis = {}
    for kanonis in hitung_induk_per_kanonis:
        kandidat = []
        # Ancestor TERURUT (EGM13 M1): sequence candidate
        # absorbed determine sequence count Fraction
        # benefit_total between entry; frozenset/set from
        # caller directly is sorted in here also.
        for code in (kanonis,) + tuple(
                sorted(ancestors.get(kanonis, ()))):
            entri = indeks_kanonis.get(code)
            if entri is not None:
                kandidat.extend(entri[1])
        kandidat_per_kanonis[kanonis] = kandidat

    def penalti(code):
        return bobot.get(code, _BOBOT_DEFAULT)[1]

    def reward(code):
        return bobot.get(code, _BOBOT_DEFAULT)[0]

    diskon = _SUPPRESSION_DISCOUNT_FRACTION

    def kredit_dari_manfaat(manfaat_total):
        # benefit_total Fraction exact ter-diskon; credit epsilon
        # jenuhnya only series soft, rank benefit exact in
        # _optimal_matching that mencegah flip permutation (EGM6).
        ter_diskon = manfaat_total * diskon
        return float(_SUPPRESSION_TIE_EPSILON * ter_diskon
                     / (ter_diskon + Fraction(1, 100))), ter_diskon

    # Benefit base per group k (penalty primary + false blocker)
    # is calculated once per group, not per pair parent-k.
    manfaat_dasar = [
        penalti(tanda[4]) + (_FALSE_BLOCKER_FRACTION
                             if tanda[2] else Fraction(0))
        for tanda in tanda_preds]
    ambang_num = ambang_fraction.numerator
    ambang_den = ambang_fraction.denominator
    id_span = {}
    for tanda in tanda_preds + tanda_golds:
        if tanda[1] not in id_span:
            id_span[tanda[1]] = len(id_span)
    cache_iou_lolos = {}

    def iou_lolos(span_a, span_b):
        kunci = (id_span[span_a], id_span[span_b])
        hasil = cache_iou_lolos.get(kunci)
        if hasil is None:
            inter = min(span_a[1], span_b[1]) \
                - max(span_a[0], span_b[0]) + 1
            if inter <= 0:
                hasil = False
            else:
                union = (span_a[1] - span_a[0] + 1) \
                    + (span_b[1] - span_b[0] + 1) - inter
                hasil = inter * ambang_den >= union * ambang_num
            cache_iou_lolos[kunci] = hasil
        return hasil

    # Per group parent A: list group k that can diserap A, with
    # benefit constant (without gold) + secondary calon TP. Only
    # group candidate from index primary canonical that diiterasi.
    terserap_per_induk = {}
    for a, tanda_a in enumerate(tanda_preds):
        if induk_diminta is not None \
                and a not in induk_diminta:
            continue
        file_a, span_a, _blk_a, primary_a, kanonis_a, labels_a, \
            _sec_a = tanda_a
        terserap = []
        for idx_k in kandidat_per_kanonis[kanonis_a]:
            tanda_k = tanda_preds[idx_k]
            file_k, span_k, blocker_k, primary_k, _kanonis_k, \
                _lab_k, sec_k = tanda_k
            if file_k != file_a or primary_k == primary_a:
                continue
            if not iou_lolos(span_k, span_a):
                continue
            manfaat = manfaat_dasar[idx_k]
            calon_tp = None
            duplikat = 0
            for code in sec_k:
                if code in labels_a:
                    manfaat = _tambah_fraction_terbatas(
                        manfaat, penalti(code))
                    duplikat += 1
                else:
                    if calon_tp is None:
                        calon_tp = []
                    calon_tp.append(code)
            terserap.append((idx_k, jumlah_per_grup_pred[idx_k],
                             manfaat, calon_tp or (), duplikat))
        terserap_per_induk[a] = terserap
    # Estimate benefit entry that correct-correct is calculated
    # (EGM16 B1): per pair parent x gold 24 unit remain
    # (count Fraction + credit float + 3 dict, measured ~13
    # mikrodetik/entry 1 entry absorbed) + 8/entry absorbed
    # (gate on-the-fly + count Fraction, measured ~2.8
    # mikrodetik/entry additional) + 4/label calon TP (check
    # keanggotaan + reward Fraction terburuk). Bebangan old
    # (group_pred x group_gold + 2 x group_gold x entry) only
    # ~3 unit/entry so that 660 thousand entry not terpakai
    # pass pool 2 million and proceed 11,97 second/RSS 576 MB.
    kerja_per_induk = {
        a: (len(terserap),
            sum(len(calon_tp)
                for _k, _j, _m, calon_tp, _d in terserap))
        for a, terserap in terserap_per_induk.items() if terserap}
    if pasangan_diminta is None:
        jumlah_entri = len(kerja_per_induk) * len(tanda_golds)
        estimasi_manfaat = len(tanda_golds) * sum(
            24 + 8 * entri + 4 * calon
            for entri, calon in kerja_per_induk.values())
        gold_per_induk = None
    else:
        gold_per_induk = {}
        for a, idx_g in pasangan_diminta:
            if a in kerja_per_induk:
                gold_per_induk.setdefault(a, []).append(idx_g)
        jumlah_entri = sum(len(golds)
                           for golds in gold_per_induk.values())
        estimasi_manfaat = sum(
            24 + 8 * kerja_per_induk[a][0]
            + 4 * kerja_per_induk[a][1]
            for a, golds in gold_per_induk.items()
            for _g in golds)
    pakai_gate_gold = (
        jumlah_entri <= _SUPPRESSION_CREDIT_MAX_ENTRIES
        and estimasi_manfaat <= anggaran["kredit"])
    if pakai_gate_gold:
        anggaran["kredit"] -= estimasi_manfaat
    else:
        # Degradasi potensi without gate: loop per parent only,
        # charged remainder pool (exhausted for bundle following).
        anggaran["kredit"] = max(0, anggaran["kredit"] - sum(
            24 + 8 * entri
            for entri, _calon in kerja_per_induk.values()))
    for a in sorted(terserap_per_induk):
        terserap = terserap_per_induk[a]
        if not terserap:
            continue
        if not pakai_gate_gold:
            # Potensi without gate: benefit same for all gold;
            # composition TP/garbage using calon secondary what
            # its exists (gate gold not known).
            manfaat_total = Fraction(0)
            fb = jumlah_terserap = tp_sec = dup_sec = 0
            manfaat_run = None
            jumlah_run = 0
            for idx_k, jumlah, manfaat, calon_tp, duplikat \
                    in terserap:
                # Aggregate run benefit same: perkalian+penjumlahan
                # Fraction per entry sejuta times is work
                # real outside unit estimate.
                if manfaat == manfaat_run:
                    jumlah_run += jumlah
                else:
                    if manfaat_run is not None:
                        manfaat_total = \
                            _tambah_fraction_terbatas(
                                manfaat_total,
                                jumlah_run * manfaat_run)
                    manfaat_run = manfaat
                    jumlah_run = jumlah
                if tanda_preds[idx_k][2]:
                    fb += jumlah
                jumlah_terserap += jumlah
                tp_sec += jumlah * len(calon_tp)
                dup_sec += jumlah * duplikat
            if manfaat_run is not None:
                manfaat_total = _tambah_fraction_terbatas(
                    manfaat_total, jumlah_run * manfaat_run)
            if manfaat_total <= 0:
                continue
            nilai_kredit, ter_diskon = kredit_dari_manfaat(
                manfaat_total)
            kredit_grup[(a, -1)] = nilai_kredit
            manfaat_grup[(a, -1)] = ter_diskon
            komposisi_grup[(a, -1)] = (fb, jumlah_terserap,
                                       tp_sec, 0, dup_sec)
            continue
        gold_diminta = range(len(tanda_golds)) \
            if gold_per_induk is None \
            else gold_per_induk.get(a, ())
        for idx_g in gold_diminta:
            tanda_g = tanda_golds[idx_g]
            labels_gold = tanda_g[2]
            manfaat_total = Fraction(0)
            fb = jumlah_terserap = tp_sec = sampah = dup_sec = 0
            for idx_k, jumlah, manfaat, calon_tp, duplikat \
                    in terserap:
                # Gate on-the-fly (EGM16 B1): dict gate full
                # group-k x group-gold not built again.
                tanda_k = tanda_preds[idx_k]
                if tanda_k[0] != tanda_g[0] or not iou_lolos(
                        tanda_k[1], tanda_g[1]):
                    continue
                nilai = manfaat
                tp_k = 0
                for code in calon_tp:
                    if code in labels_gold:
                        nilai = _tambah_fraction_terbatas(
                            nilai, reward(code))
                        tp_k += 1
                manfaat_total = _tambah_fraction_terbatas(
                    manfaat_total, jumlah * nilai)
                if tanda_preds[idx_k][2]:
                    fb += jumlah
                jumlah_terserap += jumlah
                tp_sec += jumlah * tp_k
                sampah += jumlah * (len(calon_tp) - tp_k)
                dup_sec += jumlah * duplikat
            if manfaat_total <= 0:
                continue
            nilai_kredit, ter_diskon = kredit_dari_manfaat(
                manfaat_total)
            kredit_grup[(a, idx_g)] = nilai_kredit
            manfaat_grup[(a, idx_g)] = ter_diskon
            komposisi_grup[(a, idx_g)] = (
                fb, jumlah_terserap, tp_sec, -sampah, dup_sec)
    return hasil(grup_pred_of, grup_gold_of)


def _specificity_of(primary, canon, specificity):
    """Specificity primary, inheriting representative class its equivalence."""
    return specificity.get(canon.get(primary, primary), 0.0)


def _tp_fp_slot(slot, bobot_slot):
    """(count slot TP, count slot FP) one set slot.

    Slot weighted positive is label secondary tergabung that
    belonging gold parent (TP per-code); weighted negative is
    label tergabung that not belonging gold parent (FP per-code).
    Weight slot never zero at construction real
    (reward/penalty > 0); zero is calculated not its second.
    """
    tp = fp = 0
    for s in slot:
        if bobot_slot[s] > 0:
            tp += 1
        elif bobot_slot[s] < 0:
            fp += 1
    return tp, fp


def _nilai_assignment_supresi(pilihan, opsi_per_item, bobot_slot):
    """Value goal together one assignment suppression.

    choice: list index option per item. Return tuple goal
    (value slot teraktifkan, count IoU to gold, count IoU to
    parent, count specificity tertransformasi, count slot TP
    teraktifkan, -count slot FP teraktifkan) — dimaksimalkan
    leksikografis, new tuple kept_id smallest. Slot that
    diaktifkan beberapa item is calculated once (value And TP/FP).
    TP terbanyak/FP tersedikit is tie-break structural
    before kept_id (EGM5): value weighted can series between
    2 TP + 1 FP and 1 TP + 2 FP, and kept_id positional
    flip choice + score follow permutation input.
    """
    aktif = set()
    iou_gold = Fraction(0)
    iou_induk = Fraction(0)
    spec = Fraction(0)
    for item, idx_opsi in enumerate(pilihan):
        opsi = opsi_per_item[item][idx_opsi]
        aktif |= opsi["slot"]
        iou_gold = _tambah_fraction_terbatas(
            iou_gold, opsi["iou_gold"])
        iou_induk = _tambah_fraction_terbatas(
            iou_induk, opsi["iou_induk"])
        spec = _tambah_fraction_terbatas(spec, opsi["spec"])
    nilai = _jumlah_fraction_terbatas(
        bobot_slot[s] for s in sorted(aktif))
    tp, fp = _tp_fp_slot(aktif, bobot_slot)
    return (nilai, iou_gold, iou_induk, spec, tp, -fp)


def _opsi_lokal(items, opsi_per_item, bobot_slot, buat_mask=False):
    """Petakan slot component this to index local 0..m-1.

    Index slot global can achieve ratusan thousand (ter-suppress x
    parent x label); mask bit on index global is int giant.
    Inside one component conflict slot that relevan far more
    sedikit, become DP/pencarian local work on index local.
    Return (option local per item sejajar items, weight local).
    Mask only made if is requested (DP) — pencarian local using
    tuple slot + count aktivasi, without int giant per option.
    """
    peta = {}
    bobot_lokal = []
    opsi_lokal = []
    for item in items:
        daftar = []
        for opsi in opsi_per_item[item]:
            slot_lokal = []
            # Slot sorted (EGM13 M1 sweep frozenset):
            # index local determine sequence count
            # Fraction additional DP.
            for s in sorted(opsi["slot"]):
                if s not in peta:
                    peta[s] = len(bobot_lokal)
                    bobot_lokal.append(bobot_slot[s])
                slot_lokal.append(peta[s])
            salinan = dict(opsi)
            salinan["slot"] = frozenset(slot_lokal)
            salinan["slot_tuple"] = tuple(slot_lokal)
            daftar.append(salinan)
        opsi_lokal.append(daftar)
    if buat_mask:
        # Mask built through bytearray + int.from_bytes:
        # sum(1 << s) make int sebesar s bit per slot
        # (quadratic bit-length mask); bytearray linear size
        # mask. Size mask itself charged to budget DP
        # before function this called with buat_mask.
        n_byte = (len(bobot_lokal) + 7) // 8
        for daftar in opsi_lokal:
            for salinan in daftar:
                bit = bytearray(n_byte)
                for s in salinan["slot_tuple"]:
                    bit[s // 8] |= 1 << (s % 8)
                salinan["mask"] = int.from_bytes(bit, "little")
    return opsi_lokal, bobot_lokal


def _kunci_opsi(opsi):
    """Key tie-break parent suppression: rank content parent
    (file, span, blocker, primary, digest secondary, id
    last — rank int-nya is calculated once per parent in
    suppress_duplicates so that comparison key O(1), EGM8),
    not kept_id only — id positional/explicit adversarial
    not flip series suppression follow permutation/renaming
    id (EGM7 B1). Option manual self-test without rank/key
    parent falling to kept_id.
    """
    if "peringkat_induk" in opsi:
        return opsi["peringkat_induk"]
    return opsi.get("kunci_induk", opsi["kept_id"])


def _tp_fp_nilai_opsi(opsi, bobot_slot):
    """(TP, FP, value slot standalone) option: from value
    tersimpan when construction option (is calculated once in loop
    slot that already charged estimate construction — EGM8 B2:
    trim/table local/DP one item first calculating repeat
    TP/FP/value per option on 63 slot outside pool), or
    is calculated from slot for option manual self-test."""
    if "tp" in opsi:
        return opsi["tp"], opsi["fp"], opsi["nilai_slot"]
    tp, fp = _tp_fp_slot(opsi["slot"], bobot_slot)
    nilai = _jumlah_fraction_terbatas(
        bobot_slot[x] for x in sorted(opsi["slot"]))
    return tp, fp, nilai


def _mendominasi_opsi(a, b, bobot_slot):
    """True if option a never more bad from b, context
    assignment item other any: slot extra a its all bernilai
    >= 0 and slot extra b its all <= 0 (value teraktifkan a >= b
    although slot extra already teraktifkan item other), tie-break
    IoU/specificity a >= b, and series full dimenangkan a (kept_id
    more small or tie-break first that different more large).
    Requirement slot extra that same prove tie-break TP/FP
    a never more bad in context which also: extra a
    not load slot FP and extra b not load slot TP, become
    TP teraktifkan a >= b and FP teraktifkan a <= b although slot
    extra already diaktifkan item other — pemangkasan consistent
    with sequence goal DP/local (TP/FP before kept_id)."""
    if a["iou_gold"] < b["iou_gold"] \
            or a["iou_induk"] < b["iou_induk"] \
            or a["spec"] < b["spec"]:
        return False
    for s in a["slot"] - b["slot"]:
        if bobot_slot[s] < 0:
            return False
    for s in b["slot"] - a["slot"]:
        if bobot_slot[s] > 0:
            return False
    if _kunci_opsi(a) <= _kunci_opsi(b):
        return True
    return a["iou_gold"] > b["iou_gold"] \
        or (a["iou_gold"] == b["iou_gold"]
            and a["iou_induk"] > b["iou_induk"]) \
        or (a["iou_gold"] == b["iou_gold"]
            and a["iou_induk"] == b["iou_induk"]
            and a["spec"] > b["spec"])


def _pangkas_opsi_dominasi(opsi_per_item, bobot_slot,
                           anggaran=None):
    """Buang option parent that terdominasi in all context.

    Option sorted kept_id (index option = sequence kept_id, used DP
    for series leksikografis). Two stage: (1) slot-set identical —
    only tie-break best (series: kept_id smallest) that can
    optimal, linear (slot-set identical = TP/FP identical, become
    tie-break TP/FP not its distinguishing); (2) dominasi
    berpasangan _mendominasi_option, bounded pool budget work
    Global so that pemangkasan itself not become ledakan
    quadratic at component 500x500 (above budget, option
    its remainder retained as is). Option that discarded not
    ever section from assignment optimum: its replace with
    pendominasinya not lower goal together, including
    TP/FP-nya.
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    sisa_anggaran = anggaran["pangkas"]
    hasil = []
    for opsi_list in opsi_per_item:
        opsi_list = sorted(opsi_list, key=_kunci_opsi)
        per_slot = {}
        for opsi in opsi_list:
            lama = per_slot.get(opsi["slot"])
            tp, fp, _nilai = _tp_fp_nilai_opsi(opsi, bobot_slot)
            kunci = (opsi["iou_gold"], opsi["iou_induk"],
                     opsi["spec"], tp, -fp)
            if lama is None or kunci > lama[0]:
                per_slot[opsi["slot"]] = (kunci, opsi)
        opsi_list = sorted((opsi for _k, opsi in per_slot.values()),
                           key=_kunci_opsi)
        if 1 < len(opsi_list) <= _SUPPRESSION_PRUNE_MAX_OPTIONS \
                and sisa_anggaran > 0:
            pendominasi = [[] for _ in opsi_list]
            for b in range(len(opsi_list)):
                for a in range(len(opsi_list)):
                    if a == b:
                        continue
                    # Bebankan limit on work pair Before
                    # symdiff slot built (EGM8).
                    sisa_anggaran -= 5 + len(
                        opsi_list[a]["slot"]) + len(
                        opsi_list[b]["slot"])
                    if sisa_anggaran < 0:
                        break
                    if _mendominasi_opsi(opsi_list[a], opsi_list[b],
                                         bobot_slot):
                        pendominasi[b].append(a)
                if sisa_anggaran < 0:
                    break
            if sisa_anggaran >= 0:
                # Only buang if exists pendominasi that itself
                # not terdominasi (chain dominasi end in
                # option that retained).
                terdominasi = [bool(p) for p in pendominasi]
                opsi_list = [
                    opsi for b, opsi in enumerate(opsi_list)
                    if not terdominasi[b]
                    or not any(not terdominasi[a]
                               for a in pendominasi[b])]
        hasil.append(opsi_list)
    anggaran["pangkas"] = max(0, sisa_anggaran)
    return hasil


def _assignment_supresi_eksak(items, opsi_per_item, bobot_slot,
                              anggaran=None):
    """Assignment together optimum exact via DP mask slot, or None
    if remainder pool budget Global terlampaui (caller falling to
    pencarian local). items: index item component this to
    option_per_item (option per item sorted kept_id).

    Budget is calculated from work actually before DP way and
    dikurangkan from pool global entire input (component/bundle
    next using its remainder — not budget fresh per
    component): transition = limit on state layer x count
    option item that (budget old state x item melewatkan
    factor option — n=25 beropsi 16 pass but proceed puluhan
    second); work slot = transition x slot option IS ADDED work
    mask transition x word-mask (bit-length mask slot visible
    dibagi 30 bit per digit int Python — OR/AND/hash mask int
    giant per transition berbiaya comparable bit-length-nya,
    mask quadratic if slot very many), construction mask
    per option, and pengurutan rank state per layer;
    state kumulatif = memory all layer parent-pointer
    including size mask its key. Limit state per layer
    remain per component (memory one layer). DP store
    parent-pointer (mask previous + index option) per state,
    not tuple choice that copied O(n) per transition; goal
    load TP/FP slot teraktifkan (function mask, become state
    semask TP/FP-nya identical) before series kept_id; series goal
    full decided rank leksikografis sequence index option
    (= tuple kept_id smallest, because option sorted kept_id):
    rank layer is sorted from (rank parent, index
    option), that exactly sequence leksikografis choice layer that.
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    if len(items) == 1:
        # One item: option best directly, without DP/mask.
        opsi_list = opsi_per_item[items[0]]

        def kunci_satu(k):
            opsi = opsi_list[k]
            tp, fp, nilai = _tp_fp_nilai_opsi(opsi, bobot_slot)
            return (-nilai,
                    -opsi["iou_gold"], -opsi["iou_induk"],
                    -opsi["spec"], -tp, fp, _kunci_opsi(opsi))

        return [min(range(len(opsi_list)), key=kunci_satu)]
    # Pra-check cheap: work slot DP >= total entry slot all
    # option (limit state layer >= 1), become total that above
    # pool dp_slot reject DP before union slot visible
    # built per option (EGM8).
    if sum(len(o["slot"]) for item in items
           for o in opsi_per_item[item]) > anggaran["dp_slot"]:
        return None
    # Perkiraan work real per layer (limit on state:
    # min(2^slot visible, result times option sejauh this)).
    slot_terlihat = set()
    batas_keadaan = 1
    transisi = 0
    kerja_slot = 0
    keadaan_kumulatif = 1
    total_opsi = 0
    for item in items:
        opsi_list = opsi_per_item[item]
        total_opsi += len(opsi_list)
        transisi_lapis = batas_keadaan * len(opsi_list)
        transisi += transisi_lapis
        kerja_slot += batas_keadaan * sum(len(o["slot"])
                                          for o in opsi_list)
        for opsi in opsi_list:
            slot_terlihat |= opsi["slot"]
        # Word-mask: bit-length mask layer this / 30 bit per
        # digit int Python. Each transition meng-OR/meng-AND/
        # meng-hash mask sebesar that — not O(1).
        kata_mask = (len(slot_terlihat) + 29) // 30
        kerja_slot += transisi_lapis * kata_mask
        batas_keadaan = min(
            _SUPPRESSION_DP_STATE_BUDGET + 1,
            (1 << len(slot_terlihat))
            if len(slot_terlihat) <= 30
            else _SUPPRESSION_DP_STATE_BUDGET + 1,
            batas_keadaan * len(opsi_list))
        # Pengurutan rank state layer this.
        kerja_slot += batas_keadaan * max(
            1, batas_keadaan.bit_length())
        keadaan_kumulatif += batas_keadaan * (1 + kata_mask)
        if batas_keadaan > _SUPPRESSION_DP_STATE_BUDGET \
                or transisi > anggaran["dp_transisi"] \
                or kerja_slot > anggaran["dp_slot"] \
                or keadaan_kumulatif > anggaran["dp_keadaan"]:
            return None
    # Construction mask all option (bytearray sebesar mask per option).
    kata_mask_total = (len(slot_terlihat) + 29) // 30
    kerja_slot += total_opsi * kata_mask_total
    if kerja_slot > anggaran["dp_slot"]:
        return None
    anggaran["dp_transisi"] -= transisi
    anggaran["dp_slot"] -= kerja_slot
    anggaran["dp_keadaan"] -= keadaan_kumulatif
    opsi_lokal, bobot_lokal = _opsi_lokal(items, opsi_per_item,
                                          bobot_slot, buat_mask=True)
    # dp[mask] = [goal, mask_parent, index_option, rank]
    dp = {0: [(Fraction(0), Fraction(0), Fraction(0), Fraction(0),
               0, 0), None, -1, 0]}
    lapisan = []
    for opsi_list in opsi_lokal:
        dp_baru = {}
        for mask, (tujuan, _induk, _idx, peringkat_induk) \
                in dp.items():
            nilai_mask = tujuan[0]
            for idx_opsi, opsi in enumerate(opsi_list):
                mask_baru = mask | opsi["mask"]
                # Slot that new teraktifkan = bit option outside
                # mask; iteration bit lit only (not shift
                # mask giant per slot: mask >> s quadratic).
                baru = opsi["mask"] & ~mask
                tambahan = Fraction(0)
                tp_baru = fp_baru = 0
                while baru:
                    bit = baru & -baru
                    s = bit.bit_length() - 1
                    bobot_s = bobot_lokal[s]
                    tambahan = _tambah_fraction_terbatas(
                        tambahan, bobot_s)
                    if bobot_s > 0:
                        tp_baru += 1
                    elif bobot_s < 0:
                        fp_baru += 1
                    baru ^= bit
                nilai_baru = _tambah_fraction_terbatas(
                    nilai_mask, tambahan)
                lama = dp_baru.get(mask_baru)
                if lama is not None and nilai_baru < lama[0][0]:
                    continue
                tujuan_baru = (nilai_baru,
                               _tambah_fraction_terbatas(
                                   tujuan[1], opsi["iou_gold"]),
                               _tambah_fraction_terbatas(
                                   tujuan[2], opsi["iou_induk"]),
                               _tambah_fraction_terbatas(
                                   tujuan[3], opsi["spec"]),
                               tujuan[4] + tp_baru,
                               tujuan[5] - fp_baru)
                kunci_seri = (peringkat_induk, idx_opsi)
                if lama is None or tujuan_baru > lama[0] or (
                        tujuan_baru == lama[0]
                        and kunci_seri < lama[3]):
                    dp_baru[mask_baru] = [tujuan_baru, mask, idx_opsi,
                                          kunci_seri]
        if len(dp_baru) > _SUPPRESSION_DP_STATE_BUDGET:
            return None
        # Rank leksikografis sequence choice layer this.
        for peringkat, (_mask, entri) in enumerate(sorted(
                dp_baru.items(), key=lambda kv: kv[1][3])):
            entri[3] = peringkat
        lapisan.append(dp_baru)
        dp = dp_baru
    mask_terbaik = max(dp, key=lambda m: (dp[m][0], -dp[m][3]))
    pilihan = [None] * len(items)
    mask = mask_terbaik
    for lapis in range(len(items) - 1, -1, -1):
        entri = lapisan[lapis][mask]
        pilihan[lapis] = entri[2]
        mask = entri[1]
    return pilihan


def _assignment_supresi_lokal(items, opsi_per_item, bobot_slot,
                              anggaran=None):
    """Backup component outside budget DP: pencarian local
    together bounded work.

    Start from assignment early deterministic (greedy sekuensial
    sequence canonical, best pairwise per item, IoU gold best —
    sejauh budget work memungkinkan; component giant only
    using early best that terjangkau), then move one item
    to parent other during goal together rise (optimum local).
    Total evaluation move limited remainder pool budget Global
    entire input (unit option x (1 + slot), including construction
    table option component this): component 500x500 done exact
    time with result best sejauh budget used, not
    berjam-hour pursue optimum local, and component/bundle
    next using remainder pool that same. Pool exhausted before
    component this: choice structural best per item (value
    standalone, IoU, specificity, TP terbanyak/FP tersedikit,
    kept_id) — sequence goal that equal to DP, including
    tie-break TP/FP before kept_id in key early greedy/
    pairwise/IoU, candidate move, and delta move. Delta move
    is calculated float
    (path backup indeed not dijamin optimum global);
    comparison final between assignment early using goal
    Fraction exact. If option per item very many and one
    lintasan full melampaui budget, candidate move per item
    limited to option standalone/IoU best + window bergilir
    sequence kept_id (keeping keragaman slot parent identical).
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    opsi_global = [opsi_per_item[item] for item in items]
    # Estimate construction table local Before table built
    # (EGM8 B2: table first built full — option x 63 slot —
    # new its cost dikurangkan from pool). Above remainder pool
    # local: structural best per item from value TP/FP/value
    # tersimpan option, O(option) without loop slot.
    biaya_lintasan = sum(1 + len(opsi["slot"])
                         for opsi_list in opsi_global
                         for opsi in opsi_list)
    if biaya_lintasan > anggaran["lokal"]:
        hasil = []
        for opsi_list in opsi_global:
            def kunci_struktural(k, opsi_list=opsi_list):
                opsi = opsi_list[k]
                tp, fp, nilai = _tp_fp_nilai_opsi(opsi, bobot_slot)
                return (-nilai,
                        -opsi["iou_gold"], -opsi["iou_induk"],
                        -opsi["spec"], -tp, fp, _kunci_opsi(opsi))

            hasil.append(min(range(len(opsi_list)),
                             key=kunci_struktural))
        return hasil
    # Table float per option for loop hot without dict/Fraction,
    # slot diremap to index local component this: count
    # aktivasi + weight float sebesar slot component, not slot
    # global bundle that built repeat per component (EGM8).
    # Entry table: (slot_tuple local, value standalone, IoU
    # gold, IoU parent, spec, slot frozenset local, TP, -FP).
    n_item = len(items)
    peta_slot = {}
    bobot_float = []
    tabel = []
    kunci_pairwise = []
    kunci_iou = []
    for opsi_list in opsi_global:
        baris = []
        for opsi in opsi_list:
            slot_lokal = []
            for x in sorted(opsi["slot"]):
                if x not in peta_slot:
                    peta_slot[x] = len(bobot_float)
                    bobot_float.append(float(bobot_slot[x]))
                slot_lokal.append(peta_slot[x])
            tp, fp, nilai = _tp_fp_nilai_opsi(opsi, bobot_slot)
            baris.append((
                tuple(slot_lokal), float(nilai),
                float(opsi["iou_gold"]), float(opsi["iou_induk"]),
                float(opsi["spec"]), frozenset(slot_lokal),
                tp, -fp))
        tabel.append(baris)
        kunci_pairwise.append([(o[1], o[2], o[3], o[4], o[6], o[7])
                               for o in baris])
        kunci_iou.append([(o[2], o[3], o[4], o[6], o[7])
                          for o in baris])
    anggaran_awal = anggaran["lokal"]
    # Construction table itself charged to pool global.
    sisa_kerja = anggaran_awal - biaya_lintasan

    def greedy_sekuensial():
        nonlocal sisa_kerja
        hitung = [0] * len(bobot_float)
        pilihan = [0] * n_item
        for item in range(n_item):
            terbaik = None
            for idx_opsi, opsi in enumerate(tabel[item]):
                sisa_kerja -= 1 + len(opsi[0])
                if sisa_kerja < 0:
                    return None
                tambahan = 0.0
                tp_marginal = fp_marginal = 0
                for s in opsi[0]:
                    if hitung[s] == 0:
                        tambahan += bobot_float[s]
                        if bobot_float[s] > 0:
                            tp_marginal += 1
                        elif bobot_float[s] < 0:
                            fp_marginal += 1
                kunci = (tambahan, opsi[2], opsi[3], opsi[4],
                         tp_marginal, -fp_marginal)
                if terbaik is None or kunci > terbaik[0]:
                    terbaik = (kunci, idx_opsi)
            pilihan[item] = terbaik[1]
            for s in tabel[item][terbaik[1]][0]:
                hitung[s] += 1
        return pilihan

    def terbaik_per_item(kunci_per_item):
        # max first = kept_id smallest at series (option sorted).
        nonlocal sisa_kerja
        pilihan = [0] * n_item
        for item in range(n_item):
            sisa_kerja -= len(tabel[item])
            kunci = kunci_per_item[item]
            pilihan[item] = max(range(len(kunci)),
                                key=kunci.__getitem__)
        return pilihan

    awal = []
    # Greedy only if its cost not menghabiskan budget move.
    if biaya_lintasan <= anggaran_awal // 2:
        hasil_greedy = greedy_sekuensial()
        if hasil_greedy is not None:
            awal.append(hasil_greedy)
    awal.append(terbaik_per_item(kunci_pairwise))
    if biaya_lintasan * 6 <= anggaran_awal:
        awal.append(terbaik_per_item(kunci_iou))
    # Candidate move per item: all option (cost table already
    # proven <= pool above; move limited remainder pool).
    kandidat = [list(range(len(baris))) for baris in tabel]

    def lebih_baik(a, b):
        for x, y in zip(a, b):
            if x > y + 1e-12:
                return True
            if x < y - 1e-12:
                return False
        return False

    terbaik_global = None
    for pilihan in awal:
        hitung = [0] * len(bobot_float)
        for item in range(n_item):
            for s in tabel[item][pilihan[item]][0]:
                hitung[s] += 1
        aktif = [s for s, c in enumerate(hitung) if c > 0]
        tp_aktif = sum(1 for s in aktif if bobot_float[s] > 0)
        fp_aktif = sum(1 for s in aktif if bobot_float[s] < 0)
        tujuan = (sum(bobot_float[s] for s in aktif),
                  sum(tabel[item][pilihan[item]][2]
                      for item in range(n_item)),
                  sum(tabel[item][pilihan[item]][3]
                      for item in range(n_item)),
                  sum(tabel[item][pilihan[item]][4]
                      for item in range(n_item)),
                  float(tp_aktif), float(-fp_aktif))
        for _lintasan in range(50):
            if sisa_kerja <= 0:
                break
            bergerak = False
            for item in range(n_item):
                kini = tabel[item][pilihan[item]]
                for idx_opsi in kandidat[item]:
                    if idx_opsi == pilihan[item]:
                        continue
                    opsi = tabel[item][idx_opsi]
                    sisa_kerja -= 1 + len(opsi[0]) + len(kini[0])
                    if sisa_kerja < 0:
                        break
                    delta_nilai = 0.0
                    delta_tp = delta_fp = 0
                    for s in kini[0]:
                        if s not in opsi[5] and hitung[s] == 1:
                            delta_nilai -= bobot_float[s]
                            if bobot_float[s] > 0:
                                delta_tp -= 1
                            elif bobot_float[s] < 0:
                                delta_fp -= 1
                    for s in opsi[0]:
                        if s not in kini[5] and hitung[s] == 0:
                            delta_nilai += bobot_float[s]
                            if bobot_float[s] > 0:
                                delta_tp += 1
                            elif bobot_float[s] < 0:
                                delta_fp += 1
                    tujuan_baru = (
                        tujuan[0] + delta_nilai,
                        tujuan[1] + opsi[2] - kini[2],
                        tujuan[2] + opsi[3] - kini[3],
                        tujuan[3] + opsi[4] - kini[4],
                        tujuan[4] + delta_tp,
                        tujuan[5] - delta_fp)
                    if lebih_baik(tujuan_baru, tujuan):
                        for s in kini[0]:
                            hitung[s] -= 1
                        for s in opsi[0]:
                            hitung[s] += 1
                        pilihan[item] = idx_opsi
                        tujuan = tujuan_baru
                        bergerak = True
                        break  # move first that improve
                if sisa_kerja < 0:
                    break
            if not bergerak:
                break
        # Evaluation goal exact per early charged to remainder
        # pool (entry slot selected + slot active, limit on
        # item x label per defect) so that not leak per component.
        sisa_kerja -= n_item * (1 + MAX_LABELS_PER_DEFECT)
        tujuan_eksak = _nilai_assignment_supresi(
            pilihan, opsi_global, bobot_slot)
        kunci_id = tuple(
            _kunci_opsi(opsi_global[item][pilihan[item]])
            for item in range(n_item))
        if terbaik_global is None \
                or tujuan_eksak > terbaik_global[0] \
                or (tujuan_eksak == terbaik_global[0]
                    and kunci_id < terbaik_global[1]):
            terbaik_global = (tujuan_eksak, kunci_id, list(pilihan))
        if sisa_kerja <= 0:
            break
    anggaran["lokal"] = max(0, sisa_kerja)
    return terbaik_global[2]


def suppress_duplicates(predicted, gold, induk_ke_gold, canon,
                        specificity, precedence_closure, ambang,
                        bobot=None, anggaran=None, turunan=None):
    """Suppression pasca-matching; return (ter_suppress, deduped).

    parent_to_gold: {indeks prediksi cocok: indeks gold pasangannya};
    threshold: Fraction exact; weight: weight label global from
    _bobot_label_global (None = count local from predicted+gold
    bundle this only). ter_suppress: {indeks prediksi tak cocok:
    (indeks prediksi cocok induknya, alasan)}. Only prediction NOT
    match that can ter-suppress, and only by relation Directly to
    prediction that Match (not transitif through prediction ter-suppress
    other, never throw away prediction that match to gold which
    also):
      - "equivalence": primary different but equivalent;
      - "precedence_pair": (primary its canonical, primary canonical
        parent) exists in closure transitif pair explicit
        [generic, specific].
    Requirement location (N3): file same + IoU span >= threshold toward
    parent And toward gold parent (drift berantai to span that only
    0.25 to gold not duplicate). Primary identical never
    ter-suppress (duplicate coded same hit FP).

    Assignment ter-suppress -> parent elected Together on all
    prediction ter-suppress (not greedy sekuensial that can
    menghabiskan slot label that is needed prediction other):
    memaksimalkan value slot label tergabung — slot (parent, label
    secondary new outside label parent itself) bernilai reward TP
    weighted global if its label belonging gold parent, penalty FP
    weighted global if not, is calculated once per slot although
    beberapa prediction mengaktifkannya — then count IoU to gold
    parent, count IoU to parent, count specificity parent
    tertransformasi, slot TP teraktifkan terbanyak, slot FP
    teraktifkan tersedikit, new tuple id parent smallest
    (tie-break TP/FP structural before kept_id — kept_id
    positional no longer flip series value + score follow
    permutation). Option terdominasi in all context dipangkas
    more first (consistent TP/FP: pendominasi never more
    bad TP/FP-nya). Exact via DP mask parent-pointer per
    component conflict during remainder pool budget work Global
    entire input (transition state x option + work slot/mask
    bit-length + state kumulatif; pool that same for all
    component/bundle) enough; component outside budget using
    pencarian local together bounded pool global that same
    (optimum local sejauh budget, not dijamin global).
    EGM8 B2: parent candidate diindeks per primary canonical
    (parent eligible for generic p only berprimary canonical p
    or descendant precedence-nya) and estimate construction
    option + trim slot-identical + component conflict + table
    local — Σ_item candidate_parent x (1 + |secondary item|)
    berfaktor stage-stage that — charged to pool construction
    global Before option built; above remainder pool rejected
    fail-closed (200 parent + 200 generic ber-63 secondary first
    14,6 second construction/trim/table outside pool which
    also). TP/FP/value slot option is calculated once when
    construction and is stored in option. EGM17: cap memory option
    Sigma candidate x (1 + secondary) <= 262144 unit per
    bundle checked from aggregate count before construction
    (210 thousand option ber-1 secondary first RSS ~342 MB from
    input ~0.08 MB), factor per label secondary is raised
    2 -> 6 (hash slot + component + table local per label
    first not terbebankan: 28 thousand option ber-63 secondary
    ~6-8 second/RSS ~204-216 MB), and TP/FP/value slot
    diagregat per (item, secondary absorbed parent, label
    TP gold) — loop Fraction per option x label dihilangkan,
    that tersisa per option only index slot its label.
    """
    if anggaran is None:
        anggaran = _anggaran_global_baru()
    if bobot is None:
        bobot = _bobot_label_global(
            [{"predicted": predicted, "gold": gold}], canon)
    # Info parent is calculated once (not per pair ter-suppress x
    # parent — component 500x500 is 250 thousand pair), along with
    # rank content its parent (key digest secondary, comparison
    # O(1)) and index parent per primary canonical.
    info_induk = []
    for j in sorted(induk_ke_gold):
        induk = predicted[j]
        gold_induk = gold[induk_ke_gold[j]]
        spec = _specificity_of(induk["primary"], canon, specificity)
        info_induk.append({
            "j": j, "induk": induk, "gold_induk": gold_induk,
            "kanonis": canon.get(induk["primary"],
                                 induk["primary"]),
            "label_induk": _label_kanonis(induk, canon)[1],
            "label_gold": _label_kanonis(gold_induk, canon)[1],
            "spec": Fraction(spec / (1.0 + spec))
            if spec > 0 else Fraction(0),
            "kunci": (induk["file"], induk["span"],
                      not induk["blocker"], induk["primary"],
                      _digest_objek(tuple(induk["secondary"])),
                      induk["id"])})
    for peringkat, info in enumerate(sorted(
            info_induk, key=lambda info: info["kunci"])):
        info["peringkat"] = peringkat
    induk_per_kanonis = {}
    for info in info_induk:
        induk_per_kanonis.setdefault(info["kanonis"],
                                     []).append(info)
    if turunan is None:
        # Sorted (EGM13 M1): precedence_closure set, sequence
        # its iteration follow hashseed and sequence candidate
        # parent/option suppression must not follow reverse.
        turunan_mentah = {}
        for generik, spesifik in precedence_closure:
            turunan_mentah.setdefault(generik, []).append(spesifik)
        turunan = {generik: tuple(sorted(spesifiks))
                   for generik, spesifiks
                   in turunan_mentah.items()}
    tak_cocok = []
    for i, pred in enumerate(predicted):
        if i in induk_ke_gold:
            continue
        tak_cocok.append((
            i, pred, canon.get(pred["primary"], pred["primary"]),
            sorted({canon.get(x, x) for x in pred["secondary"]})))
    # --- Estimate construction before option built (EGM8 B2).
    primary_berbeda = {p_kanonis
                       for _i, _pred, p_kanonis, _sec in tak_cocok}
    _bebankan_kerja(
        anggaran, "konstruksi",
        sum(len(turunan.get(p_kanonis, ()))
            for p_kanonis in primary_berbeda),
        "suppression index derived")
    # Long candidate from aggregate count parent only
    # (sweep pattern EGM9 B1/M1): list candidate per primary
    # not built before estimate option pass pool
    # construction — its construction itself first mendahului check.
    len_kandidat_per_primary = {}
    for p_kanonis in primary_berbeda:
        len_kandidat_per_primary[p_kanonis] = len(
            induk_per_kanonis.get(p_kanonis, ())) + sum(
                len(induk_per_kanonis.get(code, ()))
                for code in turunan.get(p_kanonis, ()))
    # Cap memory option EGM17 B2: unit option x (1 + slot)
    # limit on from count candidate, before list
    # candidate/option built. 210 thousand option ber-1 secondary
    # (300 parent x 700 generic, input ~0.08 MB) first RSS
    # ~342 MB — dict option + frozenset slot + copy table
    # local living simultaneously — even though estimate work pool
    # its construction pass; pool membebankan work, not
    # memory. Above cap rejected fail-closed in here.
    unit_memori_opsi = sum(
        len_kandidat_per_primary[p_kanonis]
        * (1 + len(secondary_terurut))
        for _i, _pred, p_kanonis, secondary_terurut in tak_cocok)
    if unit_memori_opsi > _SUPPRESSION_OPTION_MEMORY_BUDGET:
        raise InputError(
            f"suppression cap memory option: estimate "
            f"{unit_memori_opsi} unit option x (1 + slot) "
            f"exceed cap memory option per bundle "
            f"{_SUPPRESSION_OPTION_MEMORY_BUDGET} unit "
            f"(option suppression too many/dense for "
            f"built in budget memory — broken bundle "
            f"or kurangi defect/label per bundle)")
    # Calibration EGM16: option measured ~5-8 mikrodetik/option
    # secondary-0 (dict option + frozenset slot + trim
    # slot-identical + component) and loop slotnya ~1
    # mikrodetik/label terburuk (dict slot + count Fraction
    # value); sort option per item in trim dominasi
    # ~candidate x log2(candidate) comparison key int that
    # first not charged at all. Factor old
    # 4 x (1 + secondary) membebankan option secondary-0 only
    # 4 unit: 224.400 option (340 GEN x 660 parent SPEC,
    # case EGM16 B1) pass 0.9 million from pool construction
    # 4 million even though construction+assignment-nya 1.72 second.
    # EGM16 its raise to 12/option + 2/label, but factor
    # label 2 that melewatkan work per label in stage
    # next — hash tuple slot + frozenset slot, hash
    # frozenset in trim slot-identical, loop pemilik slot
    # component conflict, sorted + tuple/frozenset copy
    # table local, and count Fraction value per option x
    # label (EGM17 B1: 28 thousand option ber-63 secondary from
    # input ~0.1 MB pass estimate ~3.98 million from pool
    # 4 million but proceed ~6-8 second/RSS ~204-216 MB).
    # Now loop Fraction that diagregat per (item, mark
    # parent/gold) below and factor label charged 6:
    # remainder work real per label (index slot + hash +
    # component + table) measured orde 3 mikrodetik/label
    # at form limit cap, unit construction ~0.5
    # mikrodetik. Form EGM17 B1 now rejected cap memory
    # option above before construction; factor 6 membatasi
    # total label-option between bundle through pool global.
    estimasi_opsi = sum(
        len_kandidat_per_primary[p_kanonis]
        * (12 + 6 * len(secondary_terurut))
        + len_kandidat_per_primary[p_kanonis]
        * len_kandidat_per_primary[p_kanonis].bit_length() // 2
        for _i, _pred, p_kanonis, secondary_terurut in tak_cocok)
    estimasi_opsi += 4 * len(info_induk) * max(
        1, len(info_induk).bit_length())
    _bebankan_kerja(anggaran, "konstruksi", estimasi_opsi,
                    "suppression construction option")
    kandidat_per_primary = {}
    for p_kanonis in primary_berbeda:
        kandidat = []
        for code in (p_kanonis,) + tuple(
                turunan.get(p_kanonis, ())):
            kandidat.extend(
                (info, code)
                for info in induk_per_kanonis.get(code, ()))
        kandidat_per_primary[p_kanonis] = kandidat
    opsi_per_pred = {}
    slot_index = {}
    bobot_slot = []
    cache_iou = {}

    def iou_cache(span_a, span_b):
        kunci = (span_a, span_b)
        hasil = cache_iou.get(kunci)
        if hasil is None:
            hasil = iou(span_a, span_b)
            cache_iou[kunci] = hasil
        return hasil
    diskon_slot = _SUPPRESSION_DISCOUNT_FRACTION
    for i, pred, p_kanonis, secondary_terurut in tak_cocok:
        opsi = []
        # Aggregate EGM17 B1: TP/FP/value slot option only
        # depend at (secondary item this, label
        # secondary that already dimiliki parent, label
        # secondary belonging gold parent) — not at its parent
        # itself. Parent-parent bertanda same (case dense:
        # parent/gold labeled disjoint from secondary item)
        # berbagi one aggregate, become count Fraction value
        # proceed once per mark different, not per option
        # x label (28 thousand option x 63 label first 1.76 million
        # add Fraction + banding mark). Intersection mark
        # is operation set C on <= 63 label; sequence
        # count Fraction aggregate exactly the same with loop
        # old (secondary sorted, label parent skipped),
        # become value/tp/fp identical bit demi bit. That
        # tersisa per option only index slot per label
        # (slot indeed per parent), charged factor label
        # estimate + cap unit memory above.
        himpunan_secondary = set(secondary_terurut)
        cache_agregat = {}
        for info, code in kandidat_per_primary[p_kanonis]:
            induk = info["induk"]
            gold_induk = info["gold_induk"]
            if induk["file"] != pred["file"] \
                    or pred["primary"] == induk["primary"]:
                continue
            alasan = "equivalence" if code == p_kanonis \
                else "precedence_pair"
            tumpang = iou_cache(pred["span"], induk["span"])
            if tumpang < ambang:
                continue
            # N3: must also >= threshold to gold parent, not only to
            # prediction match that maybe already shift from gold.
            if pred["file"] != gold_induk["file"]:
                continue
            tumpang_gold = iou_cache(pred["span"],
                                     gold_induk["span"])
            if tumpang_gold < ambang:
                continue
            terserap_induk = frozenset(
                himpunan_secondary & info["label_induk"])
            label_tp = frozenset(
                (himpunan_secondary & info["label_gold"])
                - terserap_induk)
            kunci_agregat = (terserap_induk, label_tp)
            agregat = cache_agregat.get(kunci_agregat)
            if agregat is None:
                label_slot = tuple(
                    label for label in secondary_terurut
                    if label not in terserap_induk)
                tp = fp = 0
                nilai_slot = Fraction(0)
                for label in label_slot:
                    reward, penalti = bobot.get(
                        label, _BOBOT_DEFAULT)
                    # Value slot suppression didiskon 0.5 < exact
                    # 1.0 (EGM6), uniform TP/FP so that sequence
                    # optimum assignment not change.
                    # Weight never zero (reward/penalty
                    # > 0), become mark = keanggotaan gold.
                    if label in label_tp:
                        nilai_slot = _tambah_fraction_terbatas(
                            nilai_slot, reward * diskon_slot)
                        tp += 1
                    else:
                        nilai_slot = _tambah_fraction_terbatas(
                            nilai_slot, -penalti * diskon_slot)
                        fp += 1
                agregat = (label_slot, tp, fp, nilai_slot)
                cache_agregat[kunci_agregat] = agregat
            label_slot, tp, fp, nilai_slot = agregat
            slot = []
            for label in label_slot:
                kunci_slot = (info["j"], label)
                idx_slot = slot_index.get(kunci_slot)
                if idx_slot is None:
                    idx_slot = len(bobot_slot)
                    slot_index[kunci_slot] = idx_slot
                    reward, penalti = bobot.get(
                        label, _BOBOT_DEFAULT)
                    bobot_slot.append(
                        (reward if label in label_tp
                         else -penalti) * diskon_slot)
                slot.append(idx_slot)
            opsi.append({
                "induk": info["j"], "alasan": alasan,
                "kept_id": induk["id"],
                "peringkat_induk": info["peringkat"],
                "slot": frozenset(slot), "tp": tp, "fp": fp,
                "nilai_slot": nilai_slot,
                "iou_gold": tumpang_gold, "iou_induk": tumpang,
                "spec": info["spec"]})
        if opsi:
            opsi_per_pred[i] = opsi
    if not opsi_per_pred:
        return {}, []

    items = sorted(opsi_per_pred)
    # Trim option terdominasi in all context + urutkan kept_id
    # before component/DP/local (option that discarded never
    # section assignment optimum).
    opsi_per_item = _pangkas_opsi_dominasi(
        [opsi_per_pred[i] for i in items], bobot_slot, anggaran)
    # Component conflict: item that berbagi slot must is decided
    # together; component separate independent exactly.
    induk_komponen = list(range(len(items)))

    def akar(x):
        while induk_komponen[x] != x:
            induk_komponen[x] = induk_komponen[induk_komponen[x]]
            x = induk_komponen[x]
        return x

    pemilik_slot = {}
    for item, opsi_list in enumerate(opsi_per_item):
        for opsi in opsi_list:
            for s in opsi["slot"]:
                if s in pemilik_slot:
                    a, b = akar(item), akar(pemilik_slot[s])
                    if a != b:
                        induk_komponen[a] = b
                else:
                    pemilik_slot[s] = item
    komponen = {}
    for item in range(len(items)):
        komponen.setdefault(akar(item), []).append(item)

    pilihan = [None] * len(items)
    # Sequence component deterministic (item canonical smallest first)
    # so that pembagian pool global not depend sequence dict.
    for anggota in sorted(komponen.values(), key=lambda a: a[0]):
        hasil = _assignment_supresi_eksak(anggota, opsi_per_item,
                                         bobot_slot, anggaran)
        if hasil is None:
            hasil = _assignment_supresi_lokal(anggota, opsi_per_item,
                                              bobot_slot, anggaran)
        for item, idx_opsi in zip(anggota, hasil):
            pilihan[item] = idx_opsi

    ter_suppress = {}
    deduped = []
    for item, i in enumerate(items):
        opsi = opsi_per_item[item][pilihan[item]]
        j = opsi["induk"]
        ter_suppress[i] = (j, opsi["alasan"])
        pred = predicted[i]
        deduped.append({"id": pred["id"],
                        "kept_id": predicted[j]["id"],
                        "primary": pred["primary"],
                        "file": pred["file"],
                        "span": list(pred["span"]),
                        "reason": opsi["alasan"]})
    return ter_suppress, deduped


def _ringkas_defect(defect, canon):
    _primary, labels = _label_kanonis(defect, canon)
    return {"id": defect["id"], "primary": defect["primary"],
            "labels": sorted(labels), "file": defect["file"],
            "span": list(defect["span"]), "blocker": defect["blocker"]}


def score_input(raw, alpha_override=None, iou_override=None):
    """Value input raw (dict) -> report dict. InputError if broken."""
    return _score_data(normalize_input(
        raw, alpha_override, iou_override))


def _score_data(data):
    """Value input normalized -> report dict.

    Dipisah from score_input so that CLI hold
    data["estimate_laporan"] (limit on serialization
    pra-scoring, EGM15) for choose encode report
    without menormalisasi two times."""
    canon = data["canon"]
    alpha = data["alpha"]
    ambang = data["iou_threshold"]
    ambang_fraction = data["iou_threshold_fraction"]
    # Weight TP/FP akuntansi global: total appearance code in all
    # bundle, before matching/suppression bundle which also.
    bobot = _bobot_label_global(data["bundles"], canon)
    # One pool budget work global for credit series + suppression
    # all bundle (not budget fresh per bundle/component).
    anggaran = _anggaran_global_baru()

    per_code = {}

    def catat_banyak(codes, indeks):
        # index 0=tp, 1=fp, 2=fn; one call per group
        # label, not per code (640 thousand call function +
        # setdefault dict per code in phase label — EGM8).
        for code in codes:
            entri = per_code.get(code)
            if entri is None:
                entri = per_code[code] = [0, 0, 0]
            entri[indeks] += 1

    laporan_per_indeks = {}
    total_false_blocker = 0
    jumlah_exact = 0
    # Sequence Process bundle canonical (EGM6): pool budget global
    # dibagi all bundle, become saturasi pool must not
    # depend sequence input bundle. Report remain sequence input.
    keturunan = _keturunan_precedence(data["precedence_ancestors"])
    turunan = _turunan_precedence(data["precedence_ancestors"])
    ukuran_kelas = _ukuran_kelas(canon)
    anggota_kelas = {}
    for code, wakil in canon.items():
        anggota_kelas.setdefault(wakil, []).append(code)
    cache_fitur = {}
    cache_tanda = {}
    # Mark bundle is calculated in sequence (digest content,
    # bundle_id): alokasi pool relation global inside mark
    # must not depend sequence input bundle (permutation
    # not change bundle which that its relation terdegradasi
    # marker). Bundle_id MUST follow cut off series digest
    # (EGM12 B1): bundle ber-content exactly same ber-bundle_id
    # explicit different first series digest so that alokasi relation
    # follow sequence input (sort stable), mark full vs
    # marker degradasi then determine sequence process +
    # alokasi credit, and score per-bundle_id reverse
    # follow permutation when pool relation+credit jenuh.
    tanda_per_bundle = {}
    for k in sorted(
            range(len(data["bundles"])),
            key=lambda k: (data["bundles"][k]["digest_isi"],
                           data["bundles"][k]["bundle_id"])):
        tanda_per_bundle[k] = _tanda_bundle(
            data["bundles"][k], canon, data["specificity"],
            data["precedence_ancestors"], keturunan, bobot,
            ambang_fraction, turunan, anggota_kelas, ukuran_kelas,
            cache_fitur, anggaran, cache_tanda)
    urutan_bundle = sorted(
        range(len(data["bundles"])),
        key=lambda k: (tanda_per_bundle[k],
                       data["bundles"][k]["digest_isi"],
                       data["bundles"][k]["bundle_id"]))
    for indeks_bundle in urutan_bundle:
        bundle = data["bundles"][indeks_bundle]
        # Sort canonical + dedup finding exact before scoring
        # (EGM6): kapasitas matching unit per finding exact,
        # duplicate non-representative remain is judged FP/FN/suppression.
        (predicted, gold, layak_pred, layak_gold,
         kunci_pred, kunci_gold, peringkat_pred,
         peringkat_gold) = _canonical_sort_dedup_findings(
            bundle["predicted"], bundle["gold"], canon,
            data["specificity"], data["precedence_ancestors"],
            bobot, keturunan, turunan, anggota_kelas,
            ukuran_kelas, cache_fitur, cache_tanda)
        # Edge candidate matching through index, not matrix
        # dense (EGM8 B3): gold diindeks per label and per
        # file; strategi enumerasi that more cheap that
        # used — posting label (label disjoint = zero edge
        # candidate, first intersection label 1000x1000x64 = 25 second
        # before IoU/cap had time check) or pair
        # seberkas with check IoU integer Before intersection label.
        # Estimate work enumerasi charged pool construction
        # global before enumerasi; work edge/digit + intersection
        # per pair signature label different charged
        # per unit Before edge/intersection that built (limit on
        # candidate before filter file/IoU too rough:
        # diagonal 1000x1000 label same span disjoint candidate
        # postingnya sejuta but its edge only 1000). Intersection
        # charged 3 x min(count label prediction, gold)
        # pair signature AKTUAL that (EGM10 B1) — not
        # flat-flat label bundle, that ditarik fall filler
        # 1-label: 34 bundle 80x80 ber-64 label + 920 filler
        # first pass pool even though count Fraction intersection
        # 63 label per pair proceed 23,3 second. Above
        # remainder pool rejected fail-closed.
        info_pred = [_label_kanonis(d, canon) for d in predicted]
        info_gold = [_label_kanonis(d, canon) for d in gold]
        gold_per_label = {}
        gold_per_berkas = {}
        for j_gold, g in enumerate(gold):
            if j_gold not in layak_gold:
                continue
            gold_per_berkas.setdefault(g["file"],
                                       []).append(j_gold)
            for code in info_gold[j_gold][1]:
                gold_per_label.setdefault(code, []).append(j_gold)
        sig_pred = {}
        sig_id_pred = []
        for _primary, labels in info_pred:
            sig_id_pred.append(sig_pred.setdefault(
                frozenset(labels), len(sig_pred)))
        sig_gold = {}
        sig_id_gold = []
        for _primary, labels in info_gold:
            sig_id_gold.append(sig_gold.setdefault(
                frozenset(labels), len(sig_gold)))
        posting_total = 0
        kandidat_atas = 0
        berkas_total = 0
        for i_pred, pred in enumerate(predicted):
            if i_pred not in layak_pred:
                continue
            posting_i = sum(len(gold_per_label.get(code, ()))
                            for code in info_pred[i_pred][1])
            posting_total += posting_i
            kandidat_atas += min(len(layak_gold), posting_i)
            berkas_total += len(gold_per_berkas.get(
                pred["file"], ()))
        pakai_indeks_label = posting_total <= berkas_total
        enumerasi_total = posting_total if pakai_indeks_label \
            else berkas_total
        if not pakai_indeks_label:
            kandidat_atas = berkas_total
        _bebankan_kerja(
            anggaran, "konstruksi", enumerasi_total * 2,
            "matching enumerasi edge candidate")
        # Remainder pool construction for edge + intersection signature
        # that correct-correct built; charged per unit in
        # below before unitnya built, then dikurangkan
        # totalnya after enumerasi bundle this.
        kerja_tepi_sig = [0]

        def bebankan_tepi_sig(jumlah, konteks):
            kerja_tepi_sig[0] += jumlah
            if kerja_tepi_sig[0] > anggaran["konstruksi"]:
                raise InputError(
                    f"{konteks}: work edge/intersection candidate "
                    f"exceed remainder pool construction global "
                    f"{anggaran['konstruksi']} unit (input "
                    f"too dense/large — broken bundle or "
                    f"kurangi defect/label per bundle)")

        cache_reward = {}

        def reward_irisan(i_pred, j_gold):
            kunci_cache = (sig_id_pred[i_pred], sig_id_gold[j_gold])
            hasil = cache_reward.get(kunci_cache)
            if hasil is None:
                p_labels = info_pred[i_pred][1]
                g_labels = info_gold[j_gold][1]
                # 3 x min label aktual (EGM10 B1): iteration
                # side small + lookup weight + count Fraction
                # on intersection (<= side small) — charged
                # Before intersection built, filler 1-label in
                # bundle that same not its lower.
                bebankan_tepi_sig(
                    3 * min(len(p_labels), len(g_labels)),
                    "matching intersection label candidate")
                kecil, besar = (p_labels, g_labels) \
                    if len(p_labels) <= len(g_labels) \
                    else (g_labels, p_labels)
                irisan = sorted(code for code in kecil
                                if code in besar)
                hasil = (float(_jumlah_fraction_terbatas(
                    bobot[code][0] for code in irisan)),
                    bool(irisan))
                cache_reward[kunci_cache] = hasil
            return hasil

        # Component eligible is tracked sambil edge built: work
        # Hungarian component that pass remainder pool matching
        # global rejected dini (fail-closed) without building
        # entire edge dense (EGM8 B4).
        induk_uf = list(range(len(predicted) + len(gold)))
        hitung_baris = [1] * len(predicted) + [0] * len(gold)
        hitung_kolom = [0] * len(predicted) + [1] * len(gold)

        def akar_uf(x):
            while induk_uf[x] != x:
                induk_uf[x] = induk_uf[induk_uf[x]]
                x = induk_uf[x]
            return x

        ambang_num = ambang_fraction.numerator
        ambang_den = ambang_fraction.denominator
        tepi_biaya = {}
        manfaat_tepi = {}
        komposisi_tepi = [{} for _ in range(5)]
        peringkat_tepi = {}
        lebar_gold = (max(peringkat_gold) + 1) if peringkat_gold \
            else 1

        tepi_kandidat = []

        def catat_tepi(i_pred, j_gold, inter, union, reward):
            # Edge recorded first, cost/benefit built after
            # credit series is calculated only for edge this
            # (EGM16 B1: benefit parent x gold outside edge
            # candidate matching never used).
            bebankan_tepi_sig(8, "matching construction edge")
            a_uf = akar_uf(i_pred)
            b_uf = akar_uf(len(predicted) + j_gold)
            if a_uf != b_uf:
                induk_uf[a_uf] = b_uf
                hitung_baris[b_uf] += hitung_baris[a_uf]
                hitung_kolom[b_uf] += hitung_kolom[a_uf]
                if min(hitung_baris[b_uf],
                       hitung_kolom[b_uf]) ** 2 \
                        * max(hitung_baris[b_uf],
                              hitung_kolom[b_uf]) \
                        > anggaran["matching"]:
                    raise InputError(
                        f"matching: work Hungarian component "
                        f"exceed remainder pool matching global "
                        f"{anggaran['matching']} unit (total "
                        f"entire input ber-cap "
                        f"{MAX_MATCHING_WORK} — matrix eligible "
                        f"too dense/large, broken bundle or "
                        f"kurangi defect per bundle)")
            tepi_kandidat.append(
                (i_pred, j_gold, inter, union, reward))

        for i_pred, pred in enumerate(predicted):
            if i_pred not in layak_pred:
                continue
            awal_p, akhir_p = pred["span"]
            panjang_p = akhir_p - awal_p + 1
            if pakai_indeks_label:
                kandidat_gold = []
                terlihat = set()
                for code in info_pred[i_pred][1]:
                    for j_gold in gold_per_label.get(code, ()):
                        if j_gold not in terlihat:
                            terlihat.add(j_gold)
                            kandidat_gold.append(j_gold)
            else:
                kandidat_gold = gold_per_berkas.get(
                    pred["file"], ())
            for j_gold in kandidat_gold:
                g = gold[j_gold]
                if g["file"] != pred["file"]:
                    continue
                awal_g, akhir_g = g["span"]
                inter = min(akhir_p, akhir_g) \
                    - max(awal_p, awal_g) + 1
                if inter <= 0:
                    continue
                union = panjang_p + (akhir_g - awal_g + 1) - inter
                if inter * ambang_den < union * ambang_num:
                    continue
                reward, ada_irisan = reward_irisan(i_pred, j_gold)
                if not ada_irisan:
                    continue
                catat_tepi(i_pred, j_gold, inter, union, reward)
        anggaran["konstruksi"] -= kerja_tepi_sig[0]
        # Credit series konsekuensi suppression (EGM4) + benefit exact
        # anti-saturasi (EGM6): pemenang series that menyerap that
        # lose didahulukan on id/sequence input. Result sparse
        # per group (EGM8 B1/B3) and only pair edge
        # candidate matching above (EGM16 B1), not entire
        # parent x gold.
        (kredit_grup, manfaat_grup, komposisi_grup,
         grup_pred_of, grup_gold_of) = _kredit_supresi_seri(
            predicted, gold, canon, data["precedence_closure"],
            ambang_fraction, bobot, anggaran,
            kembalikan_manfaat=True,
            ancestors=data["precedence_ancestors"],
            pasangan_tepi=[(i_pred, j_gold)
                           for i_pred, j_gold, _inter, _union,
                           _reward in tepi_kandidat])
        for i_pred, j_gold, inter, union, reward in tepi_kandidat:
            pred = predicted[i_pred]
            g = gold[j_gold]
            p_primary, p_labels = info_pred[i_pred]
            g_primary, g_labels = info_gold[j_gold]
            if p_primary == g_primary:
                tingkat = 0.0
            elif p_primary in g_labels or g_primary in p_labels:
                tingkat = 0.25
            else:
                tingkat = 0.5
            grup_a = grup_pred_of[i_pred]
            grup_g = grup_gold_of[j_gold]
            kredit = kredit_grup.get(
                (grup_a, grup_g),
                kredit_grup.get((grup_a, -1), 0.0))
            # Hierarki epsilon series (decision explicit):
            # blocker first (1e-9/side), then credit konsekuensi
            # suppression (max 4e-10), then count label
            # prediction+gold that more sedikit (5e-12/label).
            tepi_biaya[(i_pred, j_gold)] = (
                tingkat - reward
                + alpha * (1.0 - inter / union)
                - _BLOCKER_TIE_EPSILON
                * (bool(pred["blocker"]) + bool(g["blocker"]))
                - kredit
                + _LABEL_COUNT_TIE_EPSILON
                * (min(len(p_labels), 10)
                   + min(len(g_labels), 10)))
            manfaat = manfaat_grup.get(
                (grup_a, grup_g), manfaat_grup.get((grup_a, -1)))
            if manfaat:
                manfaat_tepi[(i_pred, j_gold)] = manfaat
            komposisi = komposisi_grup.get(
                (grup_a, grup_g), komposisi_grup.get((grup_a, -1)))
            if komposisi and any(komposisi):
                for k in range(5):
                    if komposisi[k]:
                        komposisi_tepi[k][(i_pred, j_gold)] = \
                            komposisi[k]
            # Rank key pair (mark structural + content
            # label, without id) digit series last after
            # benefit + composition (EGM7 B1).
            peringkat_tepi[(i_pred, j_gold)] = (
                peringkat_pred[i_pred] * lebar_gold
                + peringkat_gold[j_gold])
        pairs = _optimal_matching_sparse(
            len(predicted), len(gold), tepi_biaya,
            manfaat_tepi or None, peringkat_tepi,
            komposisi_tepi, anggaran)
        pred_cocok = {i for i, _j, _c in pairs}
        gold_cocok = {j for _i, j, _c in pairs}
        ter_suppress, deduped = suppress_duplicates(
            predicted, gold, {i: j for i, j, _c in pairs}, canon,
            data["specificity"], data["precedence_closure"],
            ambang_fraction, bobot, anggaran, turunan=turunan)
        # Secondary ter-suppress merged to parent its match for
        # akuntansi label (after matching; cost not change).
        secondary_gabungan = {}
        merged_from = {}
        for i, (j, _alasan) in sorted(ter_suppress.items()):
            secondary_gabungan.setdefault(j, []).extend(
                predicted[i]["secondary"])
            merged_from.setdefault(j, []).append(predicted[i]["id"])

        matched = []
        label_exact = True
        for i, j, biaya in pairs:
            efektif = dict(predicted[i])
            efektif["secondary"] = (list(predicted[i]["secondary"])
                                    + secondary_gabungan.get(i, []))
            p_primary, p_labels = _label_kanonis(efektif, canon)
            g_primary, g_labels = _label_kanonis(gold[j], canon)
            catat_banyak(p_labels & g_labels, 0)
            catat_banyak(p_labels - g_labels, 1)
            catat_banyak(g_labels - p_labels, 2)
            # label_exact NOT komposit: is judged on label prediction
            # match that itself, not label effective result combined
            # suppression (credit TP per-code remain komposit above).
            # Primary tertukar with secondary also not label-exact
            # although set its label identical.
            sendiri_primary, sendiri_labels = _label_kanonis(
                predicted[i], canon)
            if sendiri_labels != g_labels \
                    or sendiri_primary != g_primary:
                label_exact = False
            matched.append({
                "predicted_id": predicted[i]["id"],
                "gold_id": gold[j]["id"],
                "iou": round(float(iou(predicted[i]["span"],
                                       gold[j]["span"])), 6),
                "cost": round(biaya, 6),
                "matched_labels": sorted(p_labels & g_labels),
                "merged_from": merged_from.get(i, [])})
        unmatched_pred = [predicted[i] for i in range(len(predicted))
                          if i not in pred_cocok
                          and i not in ter_suppress]
        unmatched_gold = [gold[j] for j in range(len(gold))
                          if j not in gold_cocok]
        for pred in unmatched_pred:
            catat_banyak(_label_kanonis(pred, canon)[1], 1)
        for g in unmatched_gold:
            catat_banyak(_label_kanonis(g, canon)[1], 2)
        false_blockers = [d["id"] for d in unmatched_pred if d["blocker"]]
        total_false_blocker += len(false_blockers)
        strict = not unmatched_pred and not unmatched_gold
        jumlah_exact += 1 if strict else 0
        laporan_per_indeks[indeks_bundle] = {
            "bundle_id": bundle["bundle_id"],
            "matched": matched,
            "unmatched_predicted": [_ringkas_defect(d, canon)
                                    for d in unmatched_pred],
            "unmatched_gold": [_ringkas_defect(d, canon)
                               for d in unmatched_gold],
            "deduped_predicted": deduped,
            "false_blockers": false_blockers,
            "strict_exact_match": strict,
            # Zero ter-suppress also must: report extra that
            # absorbed not atribusi label that exactly.
            "label_exact_match": bool(strict and label_exact
                                      and not deduped),
            "counts": {"gold": len(gold),
                       "predicted_raw": len(bundle["predicted"]),
                       "predicted_kept": len(predicted) - len(deduped),
                       "matched": len(pairs),
                       "unmatched_predicted": len(unmatched_pred),
                       "unmatched_gold": len(unmatched_gold),
                       "deduped": len(deduped),
                       "false_blockers": len(false_blockers)},
        }

    def metrik(tp, fp, fn):
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
        return precision, recall, f1

    # Gate exact before per_code_out built (EGM11
    # B1, pertahanan lapis second after estimate pra-
    # scan): size entry per_code aktual must not
    # pass cap estimate that same.
    estimasi_aktual = sum(
        _PER_CODE_ENTRY_OVERHEAD + len(code)
        for code in per_code)
    if estimasi_aktual > MAX_PER_CODE_ESTIMATE_CHARS:
        raise InputError(
            f"input: estimate report per_code "
            f"{estimasi_aktual} character from "
            f"{len(per_code)} code exceed cap estimate "
            f"{MAX_PER_CODE_ESTIMATE_CHARS} character "
            f"(broken bundle or kurangi code distinct)")
    per_code_out = {}
    micro_tp = micro_fp = micro_fn = 0
    jumlah_macro = [0.0, 0.0, 0.0]
    hitung_macro = [0, 0, 0]
    for code in sorted(per_code):
        tp, fp, fn = per_code[code]
        precision, recall, f1 = metrik(tp, fp, fn)
        per_code_out[code] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": precision, "recall": recall, "f1": f1,
            "support_gold": tp + fn, "predicted": tp + fp}
        micro_tp += tp
        micro_fp += fp
        micro_fn += fn
        for k, nilai in enumerate((precision, recall, f1)):
            if nilai is not None:
                jumlah_macro[k] += nilai
                hitung_macro[k] += 1
    m_precision, m_recall, m_f1 = metrik(micro_tp, micro_fp, micro_fn)

    def macro(k):
        return jumlah_macro[k] / hitung_macro[k] \
            if hitung_macro[k] else None

    total_bundle = len(data["bundles"])
    return {
        "bundles": [laporan_per_indeks[k]
                    for k in range(len(data["bundles"]))],
        "per_code": per_code_out,
        "macro_precision": macro(0),
        "macro_recall": macro(1),
        "macro_f1": macro(2),
        "micro": {"tp": micro_tp, "fp": micro_fp, "fn": micro_fn,
                  "precision": m_precision, "recall": m_recall,
                  "f1": m_f1},
        "strict_bundle_exact_match": {
            "exact": jumlah_exact, "total": total_bundle,
            "rate": jumlah_exact / total_bundle if total_bundle else None},
        "false_blockers_total": total_false_blocker,
        "parameters": {"iou_threshold": ambang, "alpha": alpha,
                       "equivalence_classes": data["equivalence_classes"],
                       "specificity": data["specificity"],
                       "precedence_pairs": [list(pasangan) for pasangan
                                            in data["precedence_pairs"]],
                       "precedence_depth_cap": PRECEDENCE_DEPTH_CAP,
                       "precedence_closure_pairs":
                           len(data["precedence_closure"]),
                       "precedence_audit": data["precedence_audit"],
                       "exact_match_weight": EXACT_MATCH_WEIGHT,
                       "suppression_discount": SUPPRESSION_DISCOUNT}
    }


# ---------------------------------------------------------------- self-test

def self_test():
    import contextlib
    import io
    import itertools
    import random
    import tempfile

    checks = []
    # Hour check durasi: 19 check komputasi in-process using
    # time.process_time() (second CPU, threshold same) so that load
    # external machine together not make red false;
    # regression kompleksitas remain raise CPU. Three check
    # hang/I/O (symlink /dev/zero that read until cap,
    # FIFO without author, FIFO berpenulis timeout) remain
    # monotonic wall-clock: its semantic not menggantung.

    def check(name, cond):
        assert cond, name
        checks.append(name)

    def approx(a, b, eps=1e-9):
        return a is not None and abs(a - b) <= eps

    # --- Hungarian vs brute-force: matrix square random seed remain.
    rng = random.Random(20261212)
    for n in range(1, 8):
        for _trial in range(60):
            matriks = [[rng.randint(0, 30) for _ in range(n)]
                       for _ in range(n)]
            assignment, total = hungarian(matriks)
            optimum = min(
                sum(matriks[i][perm[i]] for i in range(n))
                for perm in itertools.permutations(range(n)))
            assert sorted(assignment) == list(range(n)), "permutasi"
            assert total == optimum, f"Hungarian n={n}: {total} != {optimum}"
        checks.append(f"Hungarian == brute-force square n={n} (60 random)")
    # Case greedy fail: greedy line-first = 101, optimum = 4.
    _a, total_greedy_case = hungarian([[1, 2], [2, 100]])
    check("Hungarian defeat greedy [[1.2],[2,100]] -> 4",
          total_greedy_case == 4)
    # n large: not brute-force — done fast, permutation valid, and
    # total <= total greedy line-demi-line.
    besar = [[rng.randint(0, 1000) for _ in range(70)] for _ in range(70)]
    assignment_besar, total_besar = hungarian(besar)
    sisa = set(range(70))
    total_greedy = 0
    for i in range(70):
        j = min(sisa, key=lambda c: besar[i][c])
        sisa.remove(j)
        total_greedy += besar[i][j]
    check("Hungarian n=70 permutation valid + total <= greedy",
          sorted(assignment_besar) == list(range(70))
          and total_besar <= total_greedy)
    # P7 scale cost: difference 10^-7 (below resolusi scale old
    # 10^6) must terbedakan scale 10^12 — diagonal win.
    pairs_halus = _optimal_matching([[0.5, 0.5000001],
                                     [0.5000001, 0.5]])
    check("P7 difference cost 1e-7 terbedakan (scale 1e12)",
          [(i, j) for i, j, _c in pairs_halus] == [(0, 0), (1, 1)])
    # P7 inf dinamis: cost int far above 10^18 remain optimum
    # (inf constant old will broken in here).
    _a, total_raksasa = hungarian([[10 ** 19, 3 * 10 ** 19],
                                   [3 * 10 ** 19, 10 ** 19]])
    check("P7 Hungarian cost > 1e18: inf dinamis, optimum 2e19",
          total_raksasa == 2 * 10 ** 19)

    # --- _optimal_matching vs brute-force matching (square-long,
    # edge not-eligible): kardinalitas maximum then cost minimum.
    def brute_matching(costs):
        n_rows = len(costs)
        n_cols = len(costs[0]) if n_rows else 0
        terbaik = (0, 0.0)  # (kardinalitas, -cost) dimaksimalkan
        for pilihan in itertools.product(range(-1, n_cols),
                                         repeat=n_rows):
            kolom = [j for j in pilihan if j >= 0]
            if len(set(kolom)) != len(kolom):
                continue
            if any(costs[i][j] is None
                   for i, j in enumerate(pilihan) if j >= 0):
                continue
            biaya = sum(costs[i][j] for i, j in enumerate(pilihan)
                        if j >= 0)
            terbaik = max(terbaik, (len(kolom), -biaya))
        return terbaik[0], -terbaik[1]

    for (n_rows, n_cols) in [(1, 3), (3, 1), (3, 4), (4, 3), (4, 4)]:
        for _trial in range(40):
            costs = [[None if rng.random() < 0.4
                      else round(rng.random(), 3)
                      for _ in range(n_cols)] for _ in range(n_rows)]
            pairs = _optimal_matching(costs)
            kard_brute, biaya_brute = brute_matching(costs)
            assert len(pairs) == kard_brute, (costs, pairs)
            assert approx(sum(c for _i, _j, c in pairs), biaya_brute,
                          1e-6), (costs, pairs)
        checks.append(f"matching optimal == brute-force {n_rows}x{n_cols} "
                      f"(40 random, edge not-eligible)")

    # --- EGM5 Hungarian rectangular efisien: line <= column without
    # pad square (pad max^3 make 500x2 kubik), transpose for
    # matrix high. Brute-force permutation column for form width.
    for (n_rows, n_cols) in [(1, 5), (2, 5), (3, 4)]:
        for _trial in range(40):
            matriks = [[rng.randint(0, 30) for _ in range(n_cols)]
                       for _ in range(n_rows)]
            assignment, total = hungarian(matriks)
            optimum = min(
                sum(matriks[i][perm[i]] for i in range(n_rows))
                for perm in itertools.permutations(range(n_cols),
                                                   n_rows))
            assert len(set(assignment)) == n_rows, "column different"
            assert total == optimum, (matriks, total, optimum)
        checks.append(f"EGM5 Hungarian rectangular {n_rows}x{n_cols} "
                      f"== brute-force (40 random)")
    import time as _time_rect
    mulai_rect = _time_rect.process_time()
    pairs_tinggi = _optimal_matching(
        [[0.0 if i == j else 10.0 for j in range(2)]
         for i in range(500)])
    pairs_lebar = _optimal_matching(
        [[0.0 if i == j else 10.0 for j in range(500)]
         for i in range(2)])
    durasi_rect = _time_rect.process_time() - mulai_rect
    check("EGM5 matching rectangular 500x2 + 2x500 optimum, "
          "without pad square kubik",
          [(i, j) for i, j, _c in pairs_tinggi] == [(0, 0), (1, 1)]
          and [(i, j) for i, j, _c in pairs_lebar] == [(0, 0), (1, 1)]
          and durasi_rect < 5)
    check("EGM5 matching rectangular not-eligible all -> empty",
          _optimal_matching([[None], [None], [None]]) == []
          and _optimal_matching([[None, None]]) == [])

    # --- Greedy sequence-input fail, Hungarian not: prediction A match
    # to two gold, B only to gold-1; A duluan must not merebut.
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 10]},
                 {"id": "g2", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [5, 14]}],
        "predicted": [{"id": "pA", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [3, 12]},
                      {"id": "pB", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [1, 10]}]})
    pasangan = {(m["predicted_id"], m["gold_id"])
                for m in rep["bundles"][0]["matched"]}
    check("assignment global: pA->g2, pB->g1 (greedy fail)",
          pasangan == {("pA", "g2"), ("pB", "g1")}
          and rep["bundles"][0]["strict_exact_match"] is True)

    # --- Graft 2-4 defect + distractor.
    katalog = [("K-CODE-01", "a.py", [10, 20]),
               ("K-DATA-02", "b.py", [30, 40]),
               ("K-TEST-03", "c.py", [50, 60]),
               ("K-SEC-02", "d.py", [70, 80])]
    for k in (2, 3, 4):
        gold = [{"id": f"g{t + 1}", "criterion": c, "file": f,
                 "span": list(s)} for t, (c, f, s) in enumerate(katalog[:k])]
        pred_bersih = [{"id": f"p{t + 1}", "criterion": c, "file": f,
                        "span": list(s)}
                       for t, (c, f, s) in enumerate(katalog[:k])]
        pred_acak = list(reversed(pred_bersih))  # sequence not position
        rep_bersih = score_input({"gold": gold, "predicted": pred_acak})
        b = rep_bersih["bundles"][0]
        check(f"graft {k} defect without distractor -> strict exact",
              b["counts"]["matched"] == k
              and b["strict_exact_match"] is True
              and rep_bersih["macro_f1"] == 1.0
              and rep_bersih["false_blockers_total"] == 0)
        distractor = {"id": "pX", "criterion": "K-DOC-01",
                      "file": katalog[0][1], "span": list(katalog[0][2])}
        rep_dist = score_input({"gold": gold,
                                "predicted": pred_acak + [distractor]})
        b = rep_dist["bundles"][0]
        check(f"graft {k} defect + distractor -> all ketemu, "
              f"distractor unmatched + false blocker",
              b["counts"]["matched"] == k
              and [d["id"] for d in b["unmatched_predicted"]] == ["pX"]
              and b["false_blockers"] == ["pX"]
              and b["strict_exact_match"] is False
              and rep_dist["per_code"]["K-DOC-01"]["fp"] == 1)
    # Distractor non-blocker: remain FP + damaging strict, not false blocker.
    rep_nb = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 5]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01", "file": "a.py",
                       "span": [1, 5]},
                      {"id": "p2", "criterion": "K-DOC-01", "file": "a.py",
                       "span": [1, 5], "blocker": False}]})
    check("distractor non-blocker: FP but not false blocker",
          rep_nb["false_blockers_total"] == 0
          and rep_nb["bundles"][0]["strict_exact_match"] is False
          and rep_nb["per_code"]["K-DOC-01"]["fp"] == 1)

    # --- Requirement match: file different / criterion different mismatch.
    for nama, pred in [
            ("file different", {"id": "p1", "criterion": "K-CODE-01",
                             "file": "lain.py", "span": [1, 10]}),
            ("criterion different", {"id": "p1", "criterion": "K-DATA-01",
                               "file": "a.py", "span": [1, 10]})]:
        rep = score_input({
            "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                      "span": [1, 10]}],
            "predicted": [pred]})
        check(f"mismatch: {nama} -> unmatched two side",
              rep["bundles"][0]["counts"]["matched"] == 0
              and len(rep["bundles"][0]["unmatched_gold"]) == 1
              and len(rep["bundles"][0]["unmatched_predicted"]) == 1)

    # --- IoU limit: exact 0.5 pass, below fail.
    check("IoU [1.3]/[2.4] == 0.5 exactly", iou((1, 3), (2, 4)) == 0.5)
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 3]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [2, 4]}]})
    check("IoU exact threshold 0.5 -> match (>=)",
          rep["bundles"][0]["counts"]["matched"] == 1)
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 100]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [35, 134]}]})
    check("IoU 66/134 = 0,4925 < 0.5 -> mismatch",
          rep["bundles"][0]["counts"]["matched"] == 0)
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 100]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [34, 133]}]})
    check("IoU 67/133 = 0,5038 > 0.5 -> match",
          rep["bundles"][0]["counts"]["matched"] == 1)

    # --- Equivalence classes.
    rep = score_input({
        "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
        "gold": [{"id": "g1", "criterion": "K-DOC-01", "file": "a.md",
                  "span": [1, 5]}],
        "predicted": [{"id": "p1", "criterion": "K-DOC-02",
                       "file": "a.md", "span": [1, 5]}]})
    check("equivalence: K-DOC-02 match K-DOC-01, TP in code canonical",
          rep["bundles"][0]["counts"]["matched"] == 1
          and rep["per_code"]["K-DOC-01"]["tp"] == 1
          and "K-DOC-02" not in rep["per_code"])
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-DOC-01", "file": "a.md",
                  "span": [1, 5]}],
        "predicted": [{"id": "p1", "criterion": "K-DOC-02",
                       "file": "a.md", "span": [1, 5]}]})
    check("without equivalence class: K-DOC-02 mismatch K-DOC-01",
          rep["bundles"][0]["counts"]["matched"] == 0)

    # --- Multi-label primary/secondary.
    rep = score_input({
        "gold": [{"id": "g1", "primary": "K-CODE-01",
                  "secondary": ["K-TEST-03"], "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "primary": "K-TEST-03",
                       "secondary": ["K-DOC-01"], "file": "a.py",
                       "span": [1, 10]}]})
    b = rep["bundles"][0]
    # Cost: level 0.25 - reward TP TEST 0.4/(1+1) = 0.05.
    # DOC garbage not enter cost (FP in choice which also).
    check("multi-label: primary pred = secondary gold -> match",
          b["counts"]["matched"] == 1
          and b["matched"][0]["matched_labels"] == ["K-TEST-03"]
          and approx(b["matched"][0]["cost"], 0.05))
    check("multi-label per-code: TEST TP, CODE FN, DOC FP",
          rep["per_code"]["K-TEST-03"]["tp"] == 1
          and rep["per_code"]["K-CODE-01"]["fn"] == 1
          and rep["per_code"]["K-DOC-01"]["fp"] == 1
          and b["strict_exact_match"] is True
          and b["label_exact_match"] is False)
    rep = score_input({
        "gold": [{"id": "g1", "primary": "K-CODE-01",
                  "secondary": ["K-TEST-03"], "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "primary": "K-CODE-01",
                       "secondary": ["K-TEST-03"], "file": "a.py",
                       "span": [1, 10]}]})
    check("multi-label identical -> label_exact_match",
          rep["bundles"][0]["label_exact_match"] is True
          and rep["macro_f1"] == 1.0)
    # P8: primary/secondary tertukar — set label identical and
    # per-code TP full, but NOT label_exact perfect.
    rep = score_input({
        "gold": [{"id": "g1", "primary": "K-CODE-01",
                  "secondary": ["K-TEST-03"], "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "primary": "K-TEST-03",
                       "secondary": ["K-CODE-01"], "file": "a.py",
                       "span": [1, 10]}]})
    b = rep["bundles"][0]
    check("P8 primary tertukar: match + strict, not label_exact",
          b["counts"]["matched"] == 1
          and b["strict_exact_match"] is True
          and b["label_exact_match"] is False
          and rep["macro_f1"] == 1.0)

    # --- Alpha change pemenang: primary match IoU 0.5 vs secondary
    # match IoU 1.0 on one gold.
    dasar_alpha = {
        "gold": [{"id": "g1", "primary": "K-CODE-01",
                  "secondary": ["K-TEST-03"], "file": "a.py",
                  "span": [1, 3]}],
        "predicted": [{"id": "pPrimer", "primary": "K-CODE-01",
                       "file": "a.py", "span": [2, 4]},
                      {"id": "pSekunder", "primary": "K-TEST-03",
                       "file": "a.py", "span": [1, 3]}]}
    # Its second attain one TP langka (reward 0.2 same), become alpha
    # remain that flip pemenang: pPrimer level 0 - 0.2 +
    # alpha*0.5; pSekunder level 0.25 - 0.2 + alpha*0 = 0.05.
    rep = score_input({**dasar_alpha, "alpha": 1.0})
    check("alpha=1: secondary IoU full (0.05) defeat "
          "primary IoU 0.5 (0.3)",
          rep["bundles"][0]["matched"][0]["predicted_id"] == "pSekunder")
    rep = score_input({**dasar_alpha, "alpha": 0.1})
    check("alpha=0.1: primary IoU 0.5 (-0.15) defeat secondary",
          rep["bundles"][0]["matched"][0]["predicted_id"] == "pPrimer")

    # --- Suppression pasca-matching: pair explicit generic->specific.
    rep = score_input({
        "specificity": {"K-CODE-01": 10, "K-GEN-01": 1},
        "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pUmum", "criterion": "K-GEN-01",
                       "secondary": ["K-DOC-01"], "file": "a.py",
                       "span": [1, 10]},
                      {"id": "pSpesifik", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [1, 10]}]})
    b = rep["bundles"][0]
    check("pair explicit: generic ter-suppress by specific match",
          b["counts"]["predicted_kept"] == 1
          and b["deduped_predicted"][0]["id"] == "pUmum"
          and b["deduped_predicted"][0]["kept_id"] == "pSpesifik"
          and b["deduped_predicted"][0]["reason"] == "precedence_pair"
          and b["matched"][0]["merged_from"] == ["pUmum"]
          and b["counts"]["matched"] == 1
          and b["strict_exact_match"] is True)
    check("pair explicit: secondary ter-suppress tergabung "
          "(DOC become FP, GEN not is calculated)",
          rep["per_code"]["K-DOC-01"]["fp"] == 1
          and "K-GEN-01" not in rep["per_code"])
    # Specificity/precedence Only (without pair explicit) not
    # relation generic->specific: no suppression.
    for nama, ekstra in [
            ("specificity", {"specificity": {"K-CODE-01": 10,
                                              "K-GEN-01": 1}}),
            ("precedence list", {"precedence": ["K-CODE-01",
                                                   "K-GEN-01"]})]:
        rep = score_input({
            **ekstra,
            "gold": [{"id": "g1", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": [{"id": "pUmum", "criterion": "K-GEN-01",
                           "file": "a.py", "span": [1, 10]},
                          {"id": "pSpesifik", "criterion": "K-CODE-01",
                           "file": "a.py", "span": [1, 10]}]})
        check(f"{nama} only without pair explicit: not in-suppress, "
              f"generic FP",
              rep["bundles"][0]["counts"]["deduped"] == 0
              and rep["per_code"]["K-GEN-01"]["fp"] == 1)

    # --- P1 (B1): two defect span Same code different, its second registered
    # specificity, prediction exactly its second -> value full, not
    # separuh. Even pair explicit must not throw away prediction
    # that match to gold different (sadar-gold).
    for nama, ekstra in [
            ("specificity registered",
             {"specificity": {"K-CODE-01": 10, "K-DATA-01": 5}}),
            ("pair explicit",
             {"precedence_pairs": [["K-DATA-01", "K-CODE-01"]]})]:
        rep = score_input({
            **ekstra,
            "gold": [{"id": "g1", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 10]},
                     {"id": "g2", "criterion": "K-DATA-01",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                           "file": "a.py", "span": [1, 10]},
                          {"id": "p2", "criterion": "K-DATA-01",
                           "file": "a.py", "span": [1, 10]}]})
        b = rep["bundles"][0]
        check(f"P1 two defect span same ({nama}): its second match, "
              f"strict + macro-F1 full",
              b["counts"]["matched"] == 2
              and b["counts"]["deduped"] == 0
              and b["strict_exact_match"] is True
              and rep["macro_f1"] == 1.0)
    # P1 variant equivalence: two gold ber-span same coded equivalent,
    # two prediction exactly -> its second match, not ter-suppress.
    rep = score_input({
        "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
        "gold": [{"id": "g1", "criterion": "K-DOC-01", "file": "a.py",
                  "span": [1, 10]},
                 {"id": "g2", "criterion": "K-DOC-02", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-DOC-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-DOC-02",
                       "file": "a.py", "span": [1, 10]}]})
    check("P1 equivalence two gold span same: its second match",
          rep["bundles"][0]["counts"]["matched"] == 2
          and rep["bundles"][0]["counts"]["deduped"] == 0
          and rep["bundles"][0]["strict_exact_match"] is True)

    # --- P2 (B1): chain transitif A-B-C (A~B, B~C, A not ~C) not
    # menelan C. Three defect shift, prediction exactly -> all match.
    rep = score_input({
        "specificity": {"K-A": 3, "K-B": 2, "K-C": 1},
        "precedence_pairs": [["K-B", "K-A"], ["K-C", "K-B"]],
        "gold": [{"id": "gA", "criterion": "K-A", "file": "a.py",
                  "span": [1, 10]},
                 {"id": "gB", "criterion": "K-B", "file": "a.py",
                  "span": [4, 13]},
                 {"id": "gC", "criterion": "K-C", "file": "a.py",
                  "span": [7, 16]}],
        "predicted": [{"id": "pA", "criterion": "K-A", "file": "a.py",
                       "span": [1, 10]},
                      {"id": "pB", "criterion": "K-B", "file": "a.py",
                       "span": [4, 13]},
                      {"id": "pC", "criterion": "K-C", "file": "a.py",
                       "span": [7, 16]}]})
    b = rep["bundles"][0]
    check("P2 chain A-B-C three gold: C not tertelan, all match",
          b["counts"]["matched"] == 3 and b["counts"]["deduped"] == 0
          and b["strict_exact_match"] is True and rep["macro_f1"] == 1.0)
    # P2 variant suppression: only A match; B ter-suppress directly by A,
    # but C NOT follow ter-suppress through B -> FP. Closure pair
    # indeed giving relation C->A, but IoU C to A/gold A only
    # 4/16 < threshold (gate location N3), become remain FP.
    rep = score_input({
        "precedence_pairs": [["K-B", "K-A"], ["K-C", "K-B"]],
        "gold": [{"id": "gA", "criterion": "K-A", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pA", "criterion": "K-A", "file": "a.py",
                       "span": [1, 10]},
                      {"id": "pB", "criterion": "K-B", "file": "a.py",
                       "span": [4, 13]},
                      {"id": "pC", "criterion": "K-C", "file": "a.py",
                       "span": [7, 16]}]})
    b = rep["bundles"][0]
    check("P2 suppression not transitif: B ter-suppress, C remain FP",
          [d["id"] for d in b["deduped_predicted"]] == ["pB"]
          and [d["id"] for d in b["unmatched_predicted"]] == ["pC"]
          and rep["per_code"]["K-C"]["fp"] == 1)

    # --- P3: pemenang precedence not throw away match location.
    # Gold generic; prediction generic exactly location, prediction specific
    # shift (IoU thd generic >= threshold but label not match gold).
    # Matching mempertahankan generic exactly; specific not match remain
    # FP (direction asimetris), not sebaliknya.
    rep = score_input({
        "specificity": {"K-CODE-01": 10, "K-GEN-01": 1},
        "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
        "gold": [{"id": "g1", "criterion": "K-GEN-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pUmumPersis", "criterion": "K-GEN-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pSpesifikGeser", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [4, 13]}]})
    b = rep["bundles"][0]
    check("P3 location exactly generic retained, specific FP",
          b["matched"][0]["predicted_id"] == "pUmumPersis"
          and b["counts"]["deduped"] == 0
          and [d["id"] for d in b["unmatched_predicted"]]
          == ["pSpesifikGeser"]
          and b["false_blockers"] == ["pSpesifikGeser"])
    # P3 equivalence: that location exactly win matching, that shift
    # ter-suppress as equivalent (not span tersempit that win).
    rep = score_input({
        "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
        "gold": [{"id": "g1", "criterion": "K-DOC-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pPersis", "criterion": "K-DOC-02",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pGeser", "criterion": "K-DOC-01",
                       "file": "a.py", "span": [3, 8]}]})
    b = rep["bundles"][0]
    check("P3 equivalent: location exactly match, shift ter-suppress",
          b["matched"][0]["predicted_id"] == "pPersis"
          and [d["id"] for d in b["deduped_predicted"]] == ["pGeser"]
          and b["deduped_predicted"][0]["reason"] == "equivalence"
          and b["strict_exact_match"] is True)

    # --- P4: equivalence inheriting specificity + pair its representative.
    # Specificity and pair is registered on representative K-DOC-01;
    # prediction using member K-DOC-02 -> remain parent suppression generic.
    rep = score_input({
        "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
        "specificity": {"K-DOC-01": 10, "K-GEN-01": 1},
        "precedence_pairs": [["K-GEN-01", "K-DOC-01"]],
        "gold": [{"id": "g1", "criterion": "K-DOC-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pUmum", "criterion": "K-GEN-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pAnggota", "criterion": "K-DOC-02",
                       "file": "a.py", "span": [1, 10]}]})
    b = rep["bundles"][0]
    check("P4 member class inheriting pair representative: generic "
          "ter-suppress by K-DOC-02",
          b["matched"][0]["predicted_id"] == "pAnggota"
          and [d["id"] for d in b["deduped_predicted"]] == ["pUmum"]
          and b["deduped_predicted"][0]["kept_id"] == "pAnggota"
          and _specificity_of("K-DOC-02", {"K-DOC-02": "K-DOC-01"},
                              {"K-DOC-01": 10.0}) == 10.0)
    # Primary identical overlap overlap: NOT in-suppress (can two defect
    # coded same; duplicate pure hit FP).
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [2, 9]}]})
    check("primary identical overlap overlap: not in-suppress, one FP",
          rep["bundles"][0]["counts"]["deduped"] == 0
          and rep["per_code"]["K-CODE-01"]["fp"] == 1)
    # Overlap overlap not equivalent + without pair: NOT in-suppress,
    # including if that lose not have parent match at all.
    rep = score_input({
        "precedence_pairs": [["K-DATA-01", "K-CODE-01"]],
        "gold": [{"id": "g1", "criterion": "K-TEST-03", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-DATA-01",
                       "file": "a.py", "span": [1, 10]}]})
    check("its second not match gold: no suppression, two FP",
          rep["bundles"][0]["counts"]["deduped"] == 0
          and rep["bundles"][0]["counts"]["unmatched_predicted"] == 2)

    # --- N1: matching sadar-secondary. Prediction clean vs garbage
    # primary+location same: reward TP make that clean (intersection
    # CODE+TEST) win on garbage (intersection CODE only) in ALL
    # permutation prediction+gold.
    gold_n1 = [{"id": "g1", "primary": "K-CODE-01",
                "secondary": ["K-TEST-03"], "file": "a.py",
                "span": [1, 10]},
               {"id": "g2", "criterion": "K-DATA-01", "file": "b.py",
                "span": [1, 10]}]
    pred_n1 = [{"id": "pBersih", "primary": "K-CODE-01",
                "secondary": ["K-TEST-03"], "file": "a.py",
                "span": [1, 10]},
               {"id": "pSampah", "primary": "K-CODE-01",
                "secondary": ["K-DOC-01", "K-SEC-01"], "file": "a.py",
                "span": [1, 10]},
               {"id": "pData", "criterion": "K-DATA-01", "file": "b.py",
                "span": [1, 10]}]
    tanda_n1 = set()
    for perm_pred in itertools.permutations(pred_n1):
        for perm_gold in itertools.permutations(gold_n1):
            rep = score_input({"gold": list(perm_gold),
                               "predicted": list(perm_pred)})
            b = rep["bundles"][0]
            tanda_n1.add((
                tuple(sorted((m["predicted_id"], m["gold_id"])
                             for m in b["matched"])),
                tuple(d["id"] for d in b["unmatched_predicted"]),
                rep["macro_f1"],
                tuple(sorted((c, e["tp"], e["fp"], e["fn"])
                             for c, e in rep["per_code"].items()))))
    check("N1 clean defeat garbage secondary in 12 permutation",
          len(tanda_n1) == 1
          and next(iter(tanda_n1))[0] == (("pBersih", "g1"),
                                          ("pData", "g2"))
          and next(iter(tanda_n1))[1] == ("pSampah",))
    # N1 variant less: secondary missing also hit penalty.
    for perm_pred in itertools.permutations([
            {"id": "pKurang", "primary": "K-CODE-01",
             "secondary": ["K-TEST-03"], "file": "a.py", "span": [1, 10]},
            {"id": "pLengkap", "primary": "K-CODE-01",
             "secondary": ["K-TEST-03", "K-DOC-01"], "file": "a.py",
             "span": [1, 10]}]):
        rep = score_input({
            "gold": [{"id": "g1", "primary": "K-CODE-01",
                      "secondary": ["K-TEST-03", "K-DOC-01"],
                      "file": "a.py", "span": [1, 10]}],
            "predicted": list(perm_pred)})
        assert rep["bundles"][0]["matched"][0]["predicted_id"] \
            == "pLengkap", perm_pred
    checks.append("N1 complete defeat less secondary, "
                  "second sequence")

    # --- N2: parent suppression elected match secondary vs gold
    # parent, not IoU/specificity/sequence. Secondary pUmum (TEST)
    # belonging gold CODE; specificity DATA deliberately far more high
    # and sequence dipermutasi — parent remain pCode, TEST become TP
    # (not FP+FN because tergabung to gold DATA).
    gold_n2 = [{"id": "gCode", "primary": "K-CODE-01",
                "secondary": ["K-TEST-03"], "file": "a.py",
                "span": [1, 10]},
               {"id": "gData", "primary": "K-DATA-01",
                "secondary": ["K-DOC-01"], "file": "a.py",
                "span": [1, 10]}]
    pred_n2 = [{"id": "pCode", "criterion": "K-CODE-01",
                "file": "a.py", "span": [1, 10]},
               {"id": "pData", "criterion": "K-DATA-01",
                "file": "a.py", "span": [1, 10]},
               {"id": "pUmum", "criterion": "K-GEN-01",
                "secondary": ["K-TEST-03"], "file": "a.py",
                "span": [1, 10]}]
    tanda_n2 = set()
    for perm_pred in itertools.permutations(pred_n2):
        for perm_gold in itertools.permutations(gold_n2):
            rep = score_input({
                "specificity": {"K-DATA-01": 99, "K-CODE-01": 1},
                "precedence_pairs": [["K-GEN-01", "K-CODE-01"],
                                     ["K-GEN-01", "K-DATA-01"]],
                "gold": list(perm_gold),
                "predicted": list(perm_pred)})
            b = rep["bundles"][0]
            tanda_n2.add((
                tuple((d["id"], d["kept_id"])
                      for d in b["deduped_predicted"]),
                rep["per_code"]["K-TEST-03"]["tp"],
                rep["per_code"]["K-TEST-03"]["fp"],
                rep["macro_f1"]))
    check("N2 parent = gold pemilik secondary in 12 permutation "
          "(specificity lose)",
          len(tanda_n2) == 1
          and next(iter(tanda_n2))[:3] == ((("pUmum", "pCode"),), 1, 0))

    # --- N3: drift suppression. pCode shift from gold (IoU 7/13),
    # pUmum shift again searah: IoU to pCode 7/13 >= threshold but
    # to gold only 4/16 = 0.25 -> NOT ter-suppress, remain FP.
    pred_n3 = [{"id": "pCode", "criterion": "K-CODE-01",
                "file": "a.py", "span": [4, 13]},
               {"id": "pUmum", "criterion": "K-GEN-01",
                "file": "a.py", "span": [7, 16]}]
    for perm_pred in itertools.permutations(pred_n3):
        rep = score_input({
            "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
            "gold": [{"id": "g1", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": list(perm_pred)})
        b = rep["bundles"][0]
        assert b["counts"]["deduped"] == 0 \
            and [d["id"] for d in b["unmatched_predicted"]] == ["pUmum"] \
            and rep["per_code"]["K-GEN-01"]["fp"] == 1, perm_pred
    checks.append("N3 drift IoU 0.25 to gold: not ter-suppress, "
                  "second sequence")
    # N3 control: pUmum segeser pCode (IoU to gold 7/13) pass gate
    # gold and ter-suppress like ordinary.
    rep = score_input({
        "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pUmum", "criterion": "K-GEN-01",
                       "file": "a.py", "span": [4, 13]},
                      {"id": "pCode", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [4, 13]}]})
    check("N3 control IoU to gold >= threshold: ter-suppress",
          [d["id"] for d in rep["bundles"][0]["deduped_predicted"]]
          == ["pUmum"])

    # --- Closure precedence_pairs transitif explicit: GEN->MID and
    # MID->CODE mean GEN generic from CODE.
    pred_closure = [{"id": "pCode", "criterion": "K-CODE-01",
                     "file": "a.py", "span": [1, 10]},
                    {"id": "pUmum", "criterion": "K-GEN-01",
                     "secondary": ["K-DOC-01"], "file": "a.py",
                     "span": [1, 10]}]
    for perm_pred in itertools.permutations(pred_closure):
        rep = score_input({
            "precedence_pairs": [["K-GEN-01", "K-MID-01"],
                                 ["K-MID-01", "K-CODE-01"]],
            "gold": [{"id": "g1", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": list(perm_pred)})
        b = rep["bundles"][0]
        assert [(d["id"], d["kept_id"], d["reason"])
                for d in b["deduped_predicted"]] \
            == [("pUmum", "pCode", "precedence_pair")], perm_pred
    checks.append("closure precedence_pairs: GEN ter-suppress by "
                  "CODE through MID, second sequence")

    # --- label_exact not komposit: secondary gold only complete
    # through combined suppression -> TP per-code yes, label_exact not.
    pred_komposit = [{"id": "pCode", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 10]},
                     {"id": "pUmum", "criterion": "K-GEN-01",
                      "secondary": ["K-DOC-01"], "file": "a.py",
                      "span": [1, 10]}]
    for perm_pred in itertools.permutations(pred_komposit):
        rep = score_input({
            "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
            "gold": [{"id": "g1", "primary": "K-CODE-01",
                      "secondary": ["K-DOC-01"], "file": "a.py",
                      "span": [1, 10]}],
            "predicted": list(perm_pred)})
        b = rep["bundles"][0]
        assert b["strict_exact_match"] is True \
            and b["label_exact_match"] is False \
            and rep["per_code"]["K-DOC-01"]["tp"] == 1, perm_pred
    checks.append("label_exact komposit rejected: combined suppression "
                  "TP per-code, not label-exact, second sequence")
    # Variant: label prediction match itself exactly, but exists report
    # generic absorbed -> remain not label-exact.
    rep = score_input({
        "precedence_pairs": [["K-GEN-01", "K-CODE-01"]],
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pCode", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pUmum", "criterion": "K-GEN-01",
                       "file": "a.py", "span": [1, 10]}]})
    check("label_exact: report absorbed damaging label-exact "
          "although strict exact",
          rep["bundles"][0]["strict_exact_match"] is True
          and rep["bundles"][0]["label_exact_match"] is False)

    # --- A (EGM3): series symmetric-difference buta composition.
    # pKurang less K-C (FN), pLengkap complete + garbage (FP):
    # |XOR| its second 1, penalty symdiff old series and pemenangnya
    # reverse follow name garbage (macro 0,333 vs 0,583).
    # Reward TP its distinguishing: pLengkap attain TP K-C, garbage FP in
    # second choice — pemenang + score same for name garbage what
    # also, in all permutation.
    tanda_a = set()
    for sampah in ("K-A-SAMPAH", "K-Z-SAMPAH"):
        pred_a = [
            {"id": "pKurang", "primary": "K-CODE",
             "secondary": ["K-B"], "file": "a.py", "span": [1, 10]},
            {"id": "pLengkap", "primary": "K-CODE",
             "secondary": ["K-B", "K-C", sampah], "file": "a.py",
             "span": [1, 10]}]
        for perm_pred in itertools.permutations(pred_a):
            rep = score_input({
                "gold": [{"id": "g1", "primary": "K-CODE",
                          "secondary": ["K-B", "K-C"], "file": "a.py",
                          "span": [1, 10]}],
                "predicted": list(perm_pred)})
            b = rep["bundles"][0]
            tanda_a.add((
                b["matched"][0]["predicted_id"], rep["macro_f1"],
                rep["per_code"]["K-C"]["tp"],
                rep["per_code"][sampah]["fp"]))
    check("A renaming garbage: complete+FP defeat less/FN, "
          "pemenang+macro same (7/12)",
          len(tanda_a) == 1
          and next(iter(tanda_a))[0] == "pLengkap"
          and approx(next(iter(tanda_a))[1], 7 / 12)
          and next(iter(tanda_a))[2:] == (1, 1))
    # A variant series akuntansi true: clean vs garbage intersection TP
    # same — per-code identical in second choice, series decided id,
    # not name garbage (renaming not change pemenang/score).
    tanda_a2 = set()
    for sampah in ("K-A-SAMPAH", "K-Z-SAMPAH"):
        rep = score_input({
            "gold": [{"id": "g1", "primary": "K-CODE",
                      "secondary": ["K-TEST"], "file": "a.py",
                      "span": [1, 10]}],
            "predicted": [
                {"id": "pSampah", "primary": "K-CODE",
                 "secondary": ["K-TEST", sampah], "file": "a.py",
                 "span": [1, 10]},
                {"id": "pBersih", "primary": "K-CODE",
                 "secondary": ["K-TEST"], "file": "a.py",
                 "span": [1, 10]}]})
        tanda_a2.add((rep["bundles"][0]["matched"][0]["predicted_id"],
                      rep["macro_f1"]))
    check("A renaming series TP same: pemenang id + macro same (4/9)",
          len(tanda_a2) == 1
          and next(iter(tanda_a2))[0] == "pBersih"
          and approx(next(iter(tanda_a2))[1], 4 / 9))
    # A weight global: TP code langka vs code often, level+location
    # same. Code often appear 4x again in bundle other (reward TP
    # 0.4/10=0.04), code langka only in here (0.4/2=0.2) — that
    # langka win because marginal macro-F1-nya more large.
    # Menukar name second code in all place (renaming) not
    # change id pemenang: that determine appearance, not name.
    def input_bobot_global(langka, sering):
        return {"bundles": [
            {"bundle_id": "utama",
             "gold": [{"id": "g1", "primary": "K-OTHER",
                       "secondary": [langka, sering], "file": "a.py",
                       "span": [1, 10]}],
             "predicted": [
                 {"id": "pSering", "criterion": sering,
                  "file": "a.py", "span": [1, 10]},
                 {"id": "pLangka", "criterion": langka,
                  "file": "a.py", "span": [1, 10]}]},
            {"bundle_id": "latar",
             "gold": [{"id": f"g{t}", "criterion": sering,
                       "file": f"f{t}.py", "span": [1, 10]}
                      for t in range(4)],
             "predicted": [{"id": f"p{t}", "criterion": sering,
                            "file": f"f{t}.py", "span": [1, 10]}
                           for t in range(4)]}]}

    pemenang_bobot = set()
    for langka, sering in (("K-RARE", "K-FREQ"), ("K-FREQ", "K-RARE")):
        rep = score_input(input_bobot_global(langka, sering))
        pemenang_bobot.add(
            rep["bundles"][0]["matched"][0]["predicted_id"])
    check("A weight global: TP langka defeat TP often, "
          "renaming name not change pemenang",
          pemenang_bobot == {"pLangka"})

    # --- B (EGM3): assignment suppression together defeat greedy
    # sekuensial. s1 can to pCode (TP TEST, FP DOC) or pData
    # (TP DOC, FP TEST) — series; s2 only can to pCode (TP TEST).
    # Greedy take pCode for s1 (specificity/id) then slot
    # TEST exhausted for s2: DOC become FP+FN. Optimum together
    # s1->pData + s2->pCode: TEST+DOC TP. Renaming id parent +
    # menukar specificity not change assignment per identity
    # parent, in all permutation.
    tanda_b = set()
    for id_code, id_data, spec_code, spec_data in (
            ("pA", "pB", 99, 1), ("pZ", "pY", 1, 99)):
        gold_b = [
            {"id": "gCode", "primary": "K-CODE",
             "secondary": ["K-TEST"], "file": "a.py", "span": [1, 10]},
            {"id": "gData", "primary": "K-DATA",
             "secondary": ["K-DOC"], "file": "a.py", "span": [1, 10]}]
        pred_b = [
            {"id": id_code, "criterion": "K-CODE", "file": "a.py",
             "span": [1, 10]},
            {"id": id_data, "criterion": "K-DATA", "file": "a.py",
             "span": [1, 10]},
            {"id": "s1", "criterion": "K-GEN",
             "secondary": ["K-TEST", "K-DOC"], "file": "a.py",
             "span": [1, 10]},
            {"id": "s2", "criterion": "K-GEN2",
             "secondary": ["K-TEST"], "file": "a.py", "span": [1, 10]}]
        for perm_pred in itertools.permutations(pred_b):
            for perm_gold in itertools.permutations(gold_b):
                rep = score_input({
                    "specificity": {"K-CODE": spec_code,
                                    "K-DATA": spec_data},
                    "precedence_pairs": [["K-GEN", "K-CODE"],
                                         ["K-GEN", "K-DATA"],
                                         ["K-GEN2", "K-CODE"]],
                    "gold": list(perm_gold),
                    "predicted": list(perm_pred)})
                b = rep["bundles"][0]
                kept = {d["id"]: d["kept_id"]
                        for d in b["deduped_predicted"]}
                tanda_b.add((
                    kept.get("s1") == id_data,
                    kept.get("s2") == id_code,
                    rep["per_code"]["K-TEST"]["tp"],
                    rep["per_code"]["K-DOC"]["tp"],
                    rep["per_code"]["K-DOC"]["fn"],
                    rep["macro_f1"]))
    check("B assignment together: s1->DATA + s2->CODE optimum "
          "(renaming id/specificity + 96 permutation)",
          len(tanda_b) == 1
          and next(iter(tanda_b))[:5] == (True, True, 1, 1, 0)
          and approx(next(iter(tanda_b))[5], 11 / 12))

    # --- EGM4 breaker 1: series cost DATA vs CODE+[TEST] without id.
    # Gold X+[DATA,CODE,TEST]; bundle latar make denominator CODE
    # and TEST 4 (reward 0.1+0.1) and DATA 2 (reward 0.2), level
    # its second 0.25 — cost series exactly 0.05. If CODE win,
    # DATA absorbed pair precedence (zero false blocker); if
    # DATA win, CODE+[TEST] not match become false blocker.
    # Without id, id automatic positional first cut off series follow
    # sequence input. Credit konsekuensi suppression (feature structural
    # invariant renaming/id) must memenangkan CODE in all
    # permutation, renaming label consistent, and renaming id.
    def input_seri_egm4(data, code, test, x, id_data=None,
                        id_code=None):
        pred_data = {"primary": data, "file": "a.py", "span": [1, 10]}
        pred_code = {"primary": code, "secondary": [test],
                     "file": "a.py", "span": [1, 10]}
        if id_data is not None:
            pred_data["id"] = id_data
            pred_code["id"] = id_code
        return pred_data, pred_code, {
            "precedence_pairs": [[data, code]],
            "bundles": [
                {"bundle_id": "utama",
                 "gold": [{"primary": x,
                           "secondary": [data, code, test],
                           "file": "a.py", "span": [1, 10]}],
                 "predicted": None},
                {"bundle_id": "latar",
                 "gold": [{"primary": code, "secondary": [test],
                           "file": "b.py", "span": [1, 10]}],
                 "predicted": [{"primary": code,
                                "secondary": [test],
                                "file": "b.py", "span": [1, 10]}]}]}

    tanda_egm4 = set()
    for nama in (("K-DATA", "K-CODE", "K-TEST", "K-X"),
                 ("K-ZZZ", "K-AAA", "K-MMM", "K-QQQ")):
        pred_data, pred_code, masukan = input_seri_egm4(*nama)
        for perm_pred in itertools.permutations(
                [pred_data, pred_code]):
            masukan["bundles"][0]["predicted"] = list(perm_pred)
            rep = score_input(masukan)
            b = rep["bundles"][0]
            tanda_egm4.add((
                tuple(b["matched"][0]["matched_labels"])
                == tuple(sorted([nama[1], nama[2]])),
                [d["primary"] for d in b["deduped_predicted"]]
                == [nama[0]],
                b["false_blockers"] == [], rep["macro_f1"]))
    for id_data, id_code in (("pA", "pZ"), ("pZ", "pA")):
        pred_data, pred_code, masukan = input_seri_egm4(
            "K-DATA", "K-CODE", "K-TEST", "K-X", id_data, id_code)
        for perm_pred in itertools.permutations(
                [pred_data, pred_code]):
            masukan["bundles"][0]["predicted"] = list(perm_pred)
            rep = score_input(masukan)
            b = rep["bundles"][0]
            tanda_egm4.add((
                b["matched"][0]["predicted_id"] == id_code,
                [d["primary"] for d in b["deduped_predicted"]]
                == ["K-DATA"],
                b["false_blockers"] == [], rep["macro_f1"]))
    check("EGM4 series DATA vs CODE+[TEST]: CODE win, DATA "
          "absorbed, zero false blocker (without id + renaming "
          "label/id + permutation)",
          len(tanda_egm4) == 1
          and next(iter(tanda_egm4))[:3] == (True, True, True)
          and approx(next(iter(tanda_egm4))[3], 0.5))
    # Series akuntansi clean vs garbage: epsilon count label
    # memenangkan that clean although id-nya lose sequence.
    rep = score_input({
        "gold": [{"id": "g1", "primary": "K-CODE",
                  "secondary": ["K-TEST"], "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [
            {"id": "pA", "primary": "K-CODE",
             "secondary": ["K-TEST", "K-SAMPAH"], "file": "a.py",
             "span": [1, 10]},
            {"id": "pZ", "primary": "K-CODE",
             "secondary": ["K-TEST"], "file": "a.py",
             "span": [1, 10]}]})
    check("EGM4 series clean vs garbage: clean win although id lose",
          rep["bundles"][0]["matched"][0]["predicted_id"] == "pZ")

    # --- EGM4 breaker 2: budget DP work real + parent-pointer
    # + trim dominasi + local bounded work.
    # Trim: option slot extra negative and slot same tie-break
    # lose discarded; slot positive different retained.
    def opsi_manual(kept_id, slot, iou_gold=Fraction(1)):
        return {"induk": 0, "alasan": "precedence_pair",
                "kept_id": kept_id, "slot": frozenset(slot),
                "iou_gold": iou_gold, "iou_induk": Fraction(1),
                "spec": Fraction(0)}

    terpangkas = _pangkas_opsi_dominasi(
        [[opsi_manual("pB", {0, 1}), opsi_manual("pA", {0}),
          opsi_manual("pC", {2}),
          opsi_manual("pD", {0}, Fraction(1, 2))]],
        [Fraction(1, 10), Fraction(-1, 10), Fraction(1, 20)])
    check("EGM4 trim dominasi: extra negative + slot same "
          "lose discarded, positive different retained",
          [o["kept_id"] for o in terpangkas[0]] == ["pA", "pC"])
    # DP parent-pointer == brute-force (goal + tuple kept_id
    # smallest at series) on option random seed remain.
    for _trial in range(40):
        bobot_acak = [Fraction(rng.randint(-3, 5), 10)
                      for _ in range(5)]
        opsi_acak = []
        for item in range(6):
            daftar = []
            for k in range(3):
                daftar.append({
                    "induk": k, "alasan": "precedence_pair",
                    "kept_id": f"p{k}",
                    "slot": frozenset(
                        s for s in range(5) if rng.random() < 0.4),
                    "iou_gold": Fraction(rng.randint(1, 4), 4),
                    "iou_induk": Fraction(rng.randint(1, 4), 4),
                    "spec": Fraction(rng.randint(0, 3), 4)})
            opsi_acak.append(daftar)
        hasil_dp = _assignment_supresi_eksak(
            list(range(6)), opsi_acak, bobot_acak)
        assert hasil_dp is not None
        tujuan_dp = _nilai_assignment_supresi(
            hasil_dp, opsi_acak, bobot_acak)
        kept_dp = tuple(opsi_acak[i][hasil_dp[i]]["kept_id"]
                        for i in range(6))
        terbaik_brute = None
        for pilihan in itertools.product(range(3), repeat=6):
            tujuan = _nilai_assignment_supresi(
                list(pilihan), opsi_acak, bobot_acak)
            kept = tuple(opsi_acak[i][pilihan[i]]["kept_id"]
                         for i in range(6))
            if terbaik_brute is None or tujuan > terbaik_brute[0] \
                    or (tujuan == terbaik_brute[0]
                        and kept < terbaik_brute[1]):
                terbaik_brute = (tujuan, kept)
        assert (tujuan_dp, kept_dp) == terbaik_brute, _trial
    checks.append("EGM4 DP parent-pointer == brute-force "
                  "(40 option random, series kept_id)")
    # n=25 beropsi 16 (case 7.7 second EGM4): budget old
    # state x item its pass; budget transition real
    # reject DP and local finding optimum (16 slot active).
    opsi_25 = [[opsi_manual(f"p{k:02d}", {k}) for k in range(16)]
               for _ in range(25)]
    bobot_25 = [Fraction(1, 10)] * 16
    assert _assignment_supresi_eksak(
        list(range(25)), opsi_25, bobot_25) is None
    hasil_lokal_25 = _assignment_supresi_lokal(
        list(range(25)), opsi_25, bobot_25)
    check("EGM4 budget DP real: n=25 option 16 rejected DP, "
          "local optimum 16 slot",
          _nilai_assignment_supresi(
              hasil_lokal_25, opsi_25, bobot_25)[0]
          == Fraction(16, 10))
    # Component local large exact time: 200 ter-suppress x 200
    # parent identical, all absorbed to parent different (slot TP
    # maximum), far below limit loose 10 second.
    import time as _time
    n_besar = 200
    gold_besar = [{"id": f"g{j}", "primary": "K-CODE",
                   "secondary": ["K-TEST"], "file": "a.py",
                   "span": (1, 10), "blocker": True}
                  for j in range(n_besar)]
    pred_besar = [{"id": f"p{j}", "primary": "K-CODE",
                   "secondary": [], "file": "a.py", "span": (1, 10),
                   "blocker": True} for j in range(n_besar)] + [
        {"id": f"s{i}", "primary": "K-GEN", "secondary": ["K-TEST"],
         "file": "a.py", "span": (1, 10), "blocker": True}
        for i in range(n_besar)]
    mulai = _time.process_time()
    _ter, dedup_besar = suppress_duplicates(
        pred_besar, gold_besar, {j: j for j in range(n_besar)},
        {}, {}, {("K-GEN", "K-CODE")}, Fraction(1, 2))
    durasi_besar = _time.process_time() - mulai
    check("EGM4 local 200x200 exact time, parent different all",
          len(dedup_besar) == n_besar
          and len({d["kept_id"] for d in dedup_besar}) == n_besar
          and durasi_besar < 10)

    # --- EGM5 series suppression: value slot series 2 TP + 1 FP vs
    # 1 TP + 2 FP, kept_id positional first flip parent + score
    # follow permutation. Gold CODE+[A,B] and DATA+[C]; s GEN
    # +[A,B,C] ter-suppress to CODE (slot A,B TP denominator 4:
    # reward 0.1+0.1, C FP denominator 2: penalty 0.1; value 0.1)
    # or DATA (C TP reward 0.2, A,B FP penalty 0.05+0.05;
    # value 0.1) — IoU/specificity series. Bundle latar A+[B]
    # make denominator A,B = 4. Tie-break TP terbanyak/FP
    # tersedikit must memenangkan CODE in all permutation
    # without id and renaming id parent.
    def input_seri_supresi_egm5(urutan_induk, id_induk=None):
        induk = [{"primary": "K-CODE", "file": "a.py",
                  "span": [1, 10]},
                 {"primary": "K-DATA", "file": "a.py",
                  "span": [1, 10]}]
        if id_induk is not None:
            induk[0]["id"], induk[1]["id"] = id_induk
        terserap = {"primary": "K-GEN",
                    "secondary": ["K-A", "K-B", "K-C"],
                    "file": "a.py", "span": [1, 10]}
        return {
            "precedence_pairs": [["K-GEN", "K-CODE"],
                                 ["K-GEN", "K-DATA"]],
            "bundles": [
                {"bundle_id": "utama",
                 "gold": [
                     {"primary": "K-CODE",
                      "secondary": ["K-A", "K-B"],
                      "file": "a.py", "span": [1, 10]},
                     {"primary": "K-DATA", "secondary": ["K-C"],
                      "file": "a.py", "span": [1, 10]}],
                 "predicted": [induk[k] for k in urutan_induk]
                 + [terserap]},
                {"bundle_id": "latar",
                 "gold": [{"primary": "K-A", "secondary": ["K-B"],
                           "file": "b.py", "span": [1, 10]}],
                 "predicted": [{"primary": "K-A",
                                "secondary": ["K-B"],
                                "file": "b.py", "span": [1, 10]}]}]}

    tanda_egm5 = set()
    for urutan in [(0, 1), (1, 0)]:
        for id_induk in (None, ("pA", "pZ"), ("pZ", "pA")):
            rep = score_input(input_seri_supresi_egm5(urutan,
                                                      id_induk))
            b = rep["bundles"][0]
            kept_id = b["deduped_predicted"][0]["kept_id"]
            label_induk = [tuple(m["matched_labels"])
                           for m in b["matched"]
                           if m["predicted_id"] == kept_id]
            tanda_egm5.add((tuple(label_induk),
                            (rep["micro"]["tp"], rep["micro"]["fp"],
                             rep["micro"]["fn"]), rep["macro_f1"]))
    check("EGM5 series suppression 2TP+1FP vs 1TP+2FP: parent CODE "
          "win all permutation without id + renaming id, "
          "micro 6/1/1",
          tanda_egm5 == {((("K-A", "K-B", "K-CODE"),), (6, 1, 1),
                          0.8)})
    # Consistency DP/local/trim on option manual that same:
    # rich TP (slot 0.1 TP + 2 FP, value 0.1) kept_id lose
    # melawan poor TP (slot 3 TP + 4.5 FP, value 0.1).
    bobot_seri = [Fraction(1, 10), Fraction(1, 10),
                  Fraction(-1, 10), Fraction(1, 5),
                  Fraction(-1, 20), Fraction(-1, 20)]
    for id_kaya, id_miskin in (("pZ", "pA"), ("pA", "pZ")):
        opsi_kaya = opsi_manual(id_kaya, {0, 1, 2})
        opsi_miskin = opsi_manual(id_miskin, {3, 4, 5})
        opsi_seri = [[opsi_miskin, opsi_kaya],
                     [opsi_manual("pM", set())]]
        terpangkas_seri = _pangkas_opsi_dominasi(
            [opsi_seri[0]], bobot_seri)
        hasil_dp_seri = _assignment_supresi_eksak(
            [0, 1], opsi_seri, bobot_seri)
        hasil_lokal_seri = _assignment_supresi_lokal(
            [0, 1], opsi_seri, bobot_seri)
        hasil_satu_seri = _assignment_supresi_eksak(
            [0], opsi_seri, bobot_seri)
        assert len(terpangkas_seri[0]) == 2, "trim throw away series"
        assert opsi_seri[0][hasil_dp_seri[0]] is opsi_kaya
        assert opsi_seri[0][hasil_lokal_seri[0]] is opsi_kaya
        assert opsi_seri[0][hasil_satu_seri[0]] is opsi_kaya
        assert _nilai_assignment_supresi(
            hasil_dp_seri, opsi_seri, bobot_seri)[4:] == (2, -1)
    checks.append("EGM5 tie-break TP/FP consistent DP + local + "
                  "trim + one item (kept_id two direction)")
    # Budget Global: pool DP that enough for one component
    # not enough for component second that same (first each
    # component budget fresh, total not limited).
    opsi_pool = [[opsi_manual(f"p{k}", {k}) for k in range(4)]
                 for _ in range(8)]
    bobot_pool = [Fraction(1, 10)] * 4
    anggaran_ukur = _anggaran_global_baru()
    assert _assignment_supresi_eksak(
        list(range(8)), opsi_pool, bobot_pool,
        anggaran_ukur) is not None
    pakai_pool = (_SUPPRESSION_DP_TRANSITION_BUDGET
                  - anggaran_ukur["dp_transisi"])
    anggaran_pool = _anggaran_global_baru()
    anggaran_pool["dp_transisi"] = pakai_pool + pakai_pool // 2
    check("EGM5 budget DP global: component second kehabisan "
          "pool that same",
          pakai_pool > 0
          and _assignment_supresi_eksak(
              list(range(8)), opsi_pool, bobot_pool,
              anggaran_pool) is not None
          and _assignment_supresi_eksak(
              list(range(8)), opsi_pool, bobot_pool,
              anggaran_pool) is None)
    # Pool local/trim/credit global exhausted: fallback structural
    # TP/FP, dominasi berpasangan not way, credit zero.
    anggaran_habis = _anggaran_global_baru()
    anggaran_habis["lokal"] = 0
    hasil_habis = _assignment_supresi_lokal(
        [0], [[opsi_manual("pA", {3, 4, 5}),
               opsi_manual("pZ", {0, 1, 2})]], bobot_seri,
        anggaran_habis)
    anggaran_pangkas_habis = _anggaran_global_baru()
    anggaran_pangkas_habis["pangkas"] = 0
    terpangkas_habis = _pangkas_opsi_dominasi(
        [[opsi_manual("pB", {0, 1}), opsi_manual("pA", {0}),
          opsi_manual("pC", {2})]],
        [Fraction(1, 10), Fraction(-1, 10), Fraction(1, 20)],
        anggaran_pangkas_habis)
    anggaran_kredit_habis = _anggaran_global_baru()
    anggaran_kredit_habis["kredit"] = 0
    kredit_habis = _kredit_supresi_seri(
        [{"id": "p1", "primary": "K-CODE", "secondary": [],
          "file": "a.py", "span": (1, 10), "blocker": True}],
        [{"id": "g1", "primary": "K-CODE", "secondary": [],
          "file": "a.py", "span": (1, 10), "blocker": True}],
        {}, {("K-GEN", "K-CODE")}, Fraction(1, 2), {},
        anggaran_kredit_habis)
    check("EGM5 pool local/trim/credit global exhausted: "
          "structural TP/FP, without trim berpasangan, credit 0",
          hasil_habis == [1]
          and [o["kept_id"] for o in terpangkas_habis[0]]
          == ["pA", "pB", "pC"]
          and kredit_habis == [[0.0]])
    # Mask quadratic: 2 item x 100 option x 63 slot different
    # (mask 12600 bit) — transition/work slot raw pass
    # budget old, work mask bit-length reject DP before
    # mask giant built, pool not decrease.
    opsi_mask = [
        [{"induk": k, "alasan": "precedence_pair",
          "kept_id": f"p{k}",
          "slot": frozenset(range(k * 63, (k + 1) * 63)),
          "iou_gold": Fraction(1), "iou_induk": Fraction(1),
          "spec": Fraction(0)} for k in range(100)],
        [{"induk": k, "alasan": "precedence_pair",
          "kept_id": f"q{k}",
          "slot": frozenset(range(6300 + k * 63,
                                  6300 + (k + 1) * 63)),
          "iou_gold": Fraction(1), "iou_induk": Fraction(1),
          "spec": Fraction(0)} for k in range(100)]]
    anggaran_mask = _anggaran_global_baru()
    check("EGM5 mask 12600 bit: work bit-length reject DP, "
          "pool intact",
          _assignment_supresi_eksak(
              [0, 1], opsi_mask, [Fraction(1, 100)] * 12600,
              anggaran_mask) is None
          and anggaran_mask == _anggaran_global_baru())
    # Limit label per defect: 64 label valid, 65 rejected (in list
    # input broken below).
    label_63 = [f"K-S{k}" for k in range(63)]
    rep_label = score_input({
        "gold": [{"primary": "K-CODE", "secondary": label_63,
                  "file": "a.py", "span": [1, 10]}],
        "predicted": [{"primary": "K-CODE", "secondary": label_63,
                       "file": "a.py", "span": [1, 10]}]})
    check("EGM5 limit label: primary + 63 secondary valid, macro 1",
          rep_label["macro_f1"] == 1.0)

    # --- Note series blocker, decision explicit: cost series ->
    # prediction blocker that match (remainder non-blocker, zero false
    # blocker) although id-nya lose sequence; gold blocker that match
    # although id-nya lose sequence.
    pred_blocker = [
        {"id": "pA", "criterion": "K-CODE", "file": "a.py",
         "span": [1, 10], "blocker": False},
        {"id": "pZ", "criterion": "K-CODE", "file": "a.py",
         "span": [1, 10], "blocker": True}]
    for perm_pred in itertools.permutations(pred_blocker):
        rep = score_input({
            "gold": [{"id": "g1", "criterion": "K-CODE",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": list(perm_pred)})
        b = rep["bundles"][0]
        assert b["matched"][0]["predicted_id"] == "pZ" \
            and b["false_blockers"] == [], perm_pred
    checks.append("series blocker: prediction blocker match, "
                  "zero false blocker, second sequence")
    gold_blocker = [
        {"id": "gA", "criterion": "K-CODE", "file": "a.py",
         "span": [1, 10], "blocker": False},
        {"id": "gZ", "criterion": "K-CODE", "file": "a.py",
         "span": [1, 10], "blocker": True}]
    for perm_gold in itertools.permutations(gold_blocker):
        rep = score_input({
            "gold": list(perm_gold),
            "predicted": [{"id": "p1", "criterion": "K-CODE",
                           "file": "a.py", "span": [1, 10]}]})
        b = rep["bundles"][0]
        assert b["matched"][0]["gold_id"] == "gZ" \
            and [d["id"] for d in b["unmatched_gold"]] == ["gA"], \
            perm_gold
    checks.append("series blocker: gold blocker match, second sequence")
    # label_exact judge label only (decision explicit):
    # ketidakcocokan blocker pair match not damaging
    # strict/label_exact.
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE", "file": "a.py",
                  "span": [1, 10], "blocker": True}],
        "predicted": [{"id": "p1", "criterion": "K-CODE",
                       "file": "a.py", "span": [1, 10],
                       "blocker": False}]})
    check("label_exact blocker different: remain strict + label-exact",
          rep["bundles"][0]["strict_exact_match"] is True
          and rep["bundles"][0]["label_exact_match"] is True
          and rep["false_blockers_total"] == 0)

    # --- IoU Fraction exact on span giant: exact below 0.5
    # (float-nya membulat to 0.5) not pass; exact 0.5 pass.
    big = 10 ** 30
    check("IoU giant Fraction exact below 0.5",
          iou((0, 2 * big + 1), (big + 2, 2 * big + 2))
          == Fraction(big, 2 * big + 3)
          and float(Fraction(big, 2 * big + 3)) == 0.5)
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [0, 2 * big + 1]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [big + 2, 2 * big + 2]}]})
    check("IoU giant exact below threshold: mismatch",
          rep["bundles"][0]["counts"]["matched"] == 0)
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                  "span": [0, 2 * big + 1]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                       "file": "a.py", "span": [big + 1, 2 * big + 1]}]})
    check("IoU giant exact 0.5: match, report iou float JSON",
          rep["bundles"][0]["counts"]["matched"] == 1
          and rep["bundles"][0]["matched"][0]["iou"] == 0.5
          and json.dumps(rep))

    # --- Metric per-code + macro-F1 count hand, two bundle.
    rep = score_input({"bundles": [
        {"bundle_id": "B1",
         "gold": [{"id": "g1", "criterion": "K-CODE-01", "file": "a.py",
                   "span": [1, 5]},
                  {"id": "g2", "criterion": "K-DATA-01", "file": "a.py",
                   "span": [10, 15]}],
         "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                        "file": "a.py", "span": [1, 5]},
                       {"id": "p2", "criterion": "K-CODE-01",
                        "file": "a.py", "span": [10, 15]}]},
        {"bundle_id": "B2",
         "gold": [{"id": "g1", "criterion": "K-DATA-01", "file": "b.py",
                   "span": [1, 5]}],
         "predicted": [{"id": "p1", "criterion": "K-DATA-01",
                        "file": "b.py", "span": [1, 5]}]}]})
    # K-CODE-01: TP1 FP1 FN0 -> P=1/2 R=1 F1=2/3.
    # K-DATA-01: TP1 FP0 FN1 -> P=1 R=1/2 F1=2/3. Macro-F1=2/3.
    check("per-code P/R/F1 count hand",
          approx(rep["per_code"]["K-CODE-01"]["precision"], 0.5)
          and approx(rep["per_code"]["K-CODE-01"]["recall"], 1.0)
          and approx(rep["per_code"]["K-DATA-01"]["precision"], 1.0)
          and approx(rep["per_code"]["K-DATA-01"]["recall"], 0.5))
    check("macro-F1 = 2/3, strict rate 1/2",
          approx(rep["macro_f1"], 2 / 3)
          and rep["strict_bundle_exact_match"]
          == {"exact": 1, "total": 2, "rate": 0.5})

    # --- Bundle clean empty: exact vakum, macro None (not 1 false).
    rep = score_input({"gold": [], "predicted": []})
    check("bundle empty: strict exact, macro-F1 None",
          rep["bundles"][0]["strict_exact_match"] is True
          and rep["macro_f1"] is None and rep["per_code"] == {})

    # --- EGM6 (1) saturasi credit suppression: benefit 50 vs 40
    # report absorbed same-same menjenuhkan credit epsilon
    # B/(B+0.01) to value terskala that same; without rank
    # benefit exact pemenang series cost reverse follow
    # sequence input without id (false_blockers 41 vs 51). Now
    # candidate penyerap 50 always win in all permutation block
    # + shuffle random, score identical.
    def kasus_saturasi(urutan_blok, n_a=50, n_b=40):
        blok = {
            "A": [{"criterion": "K-A", "file": "a.py",
                   "span": [1, 10]}],
            "B": [{"criterion": "K-B", "file": "a.py",
                   "span": [1, 10]}],
            "genA": [{"criterion": "K-GENA", "file": "a.py",
                      "span": [1, 10]} for _ in range(n_a)],
            "genB": [{"criterion": "K-GENB", "file": "a.py",
                      "span": [1, 10]} for _ in range(n_b)],
        }
        predicted = [d for nama in urutan_blok for d in blok[nama]]
        return {"precedence_pairs": [["K-GENA", "K-A"],
                                     ["K-GENB", "K-B"]],
                "gold": [{"criterion": "K-X",
                          "secondary": ["K-A", "K-B"],
                          "file": "a.py", "span": [1, 10]}],
                "predicted": predicted}

    def tanda_hasil(rep):
        return (rep["macro_f1"], rep["micro"]["tp"],
                rep["micro"]["fp"], rep["micro"]["fn"],
                rep["false_blockers_total"],
                tuple(sorted(
                    (tuple(m["matched_labels"]),
                     len(m["merged_from"]))
                    for b in rep["bundles"] for m in b["matched"])),
                tuple(sorted(
                    (d["primary"], d["kept_id"] is not None)
                    for b in rep["bundles"]
                    for d in b["deduped_predicted"])),
                tuple(sorted(
                    d["primary"] for b in rep["bundles"]
                    for d in b["unmatched_predicted"])),
                tuple(sorted(
                    d["primary"] for b in rep["bundles"]
                    for d in b["unmatched_gold"])))

    tanda_saturasi = None
    for urutan_blok in itertools.permutations(
            ["A", "B", "genA", "genB"]):
        rep = score_input(kasus_saturasi(list(urutan_blok)))
        b = rep["bundles"][0]
        assert b["matched"][0]["matched_labels"] == ["K-A"] \
            and len(b["deduped_predicted"]) == 50 \
            and len(b["unmatched_predicted"]) == 41 \
            and rep["false_blockers_total"] == 41, urutan_blok
        if tanda_saturasi is None:
            tanda_saturasi = tanda_hasil(rep)
        assert tanda_hasil(rep) == tanda_saturasi, urutan_blok
    rng_saturasi = random.Random(60606)
    for _trial in range(30):
        kasus = kasus_saturasi(["A", "B", "genA", "genB"])
        rng_saturasi.shuffle(kasus["predicted"])
        rep = score_input(kasus)
        assert tanda_hasil(rep) == tanda_saturasi
    checks.append(
        "EGM6 saturasi credit 50 vs 40: penyerap terbesar win, "
        "score identical 24 permutation block + 30 shuffle without id")
    # Benefit exact ter-diskon < exact and berperingkat different
    # although credit epsilonnya jenuh same.
    rep = score_input(kasus_saturasi(["B", "A", "genB", "genA"],
                                     n_a=20, n_b=19))
    check("EGM6 saturasi 20 vs 19 + weight exact 1.0 > diskon 0.5",
          rep["bundles"][0]["matched"][0]["matched_labels"]
          == ["K-A"]
          and len(rep["bundles"][0]["deduped_predicted"]) == 20
          and EXACT_MATCH_WEIGHT == 1.0
          and 0 < SUPPRESSION_DISCOUNT < EXACT_MATCH_WEIGHT
          and rep["parameters"]["suppression_discount"] == 0.5)

    # --- EGM6 permutation explicit case small: ALL permutation
    # prediction (5! = 120) x gold (3! = 6) score + assignment
    # identical (id explicit).
    gold_kecil = [
        {"id": "g1", "primary": "K-CODE", "secondary": ["K-TEST"],
         "file": "a.py", "span": [1, 10]},
        {"id": "g2", "criterion": "K-DATA", "file": "b.py",
         "span": [1, 10]},
        {"id": "g3", "criterion": "K-SEC", "file": "c.py",
         "span": [1, 10]}]
    pred_kecil = [
        {"id": "pCode", "primary": "K-CODE", "file": "a.py",
         "span": [1, 10]},
        {"id": "pGen", "primary": "K-GEN", "secondary": ["K-TEST"],
         "file": "a.py", "span": [1, 10]},
        {"id": "pData", "criterion": "K-DATA", "file": "b.py",
         "span": [2, 11]},
        {"id": "pDoc", "criterion": "K-DOC", "file": "c.py",
         "span": [1, 10], "blocker": False},
        {"id": "pSec", "criterion": "K-SEC", "file": "c.py",
         "span": [1, 10]}]
    tanda_kecil = None
    jumlah_perm = 0
    for perm_pred in itertools.permutations(pred_kecil):
        for perm_gold in itertools.permutations(gold_kecil):
            rep = score_input({
                "precedence_pairs": [["K-GEN", "K-CODE"]],
                "gold": list(perm_gold),
                "predicted": list(perm_pred)})
            b = rep["bundles"][0]
            tanda = (tanda_hasil(rep),
                     tuple(sorted(
                         (m["predicted_id"], m["gold_id"])
                         for m in b["matched"])),
                     tuple(sorted(
                         (d["id"], d["kept_id"])
                         for d in b["deduped_predicted"])))
            if tanda_kecil is None:
                tanda_kecil = tanda
            assert tanda == tanda_kecil, (perm_pred, perm_gold)
            jumlah_perm += 1
    check(f"EGM6 all permutation case small identical ({jumlah_perm})",
          jumlah_perm == 720
          and tanda_kecil[1] == (("pCode", "g1"), ("pData", "g2"),
                                 ("pSec", "g3"))
          and tanda_kecil[2] == (("pGen", "pCode"),))

    # --- EGM6 shuffle case large multi-bundle: sequence bundle,
    # prediction, and gold diacak 50x (seed remain), score identical —
    # including pembagian pool budget global (sequence process
    # bundle canonical, report remain sequence input).
    bundles_besar = []
    for t in range(6):
        gold_b = [{"id": f"g{t}-{k}", "criterion": f"K-{k % 4}",
                   "file": f"f{k % 3}.py",
                   "span": [k * 20 + 1, k * 20 + 10]}
                  for k in range(8)]
        pred_b = [{"id": f"p{t}-{k}", "criterion": f"K-{k % 4}",
                   "file": f"f{k % 3}.py",
                   "span": [k * 20 + 1, k * 20 + 10]}
                  for k in range(8)]
        pred_b.append({"id": f"p{t}-gen", "criterion": "K-GEN",
                       "secondary": ["K-1"], "file": "f0.py",
                       "span": [1, 10]})
        pred_b.append({"id": f"p{t}-dist", "criterion": "K-DOC",
                       "file": "f1.py", "span": [21, 30],
                       "blocker": False})
        bundles_besar.append({"bundle_id": f"B{t}", "gold": gold_b,
                              "predicted": pred_b})
    dasar_besar = {"precedence_pairs": [["K-GEN", "K-0"]],
                   "bundles": bundles_besar}
    tanda_besar = tanda_hasil(score_input(dasar_besar))
    rng_besar = random.Random(20261212)
    for _trial in range(50):
        import copy as _copy
        kasus = _copy.deepcopy(dasar_besar)
        rng_besar.shuffle(kasus["bundles"])
        for bundle in kasus["bundles"]:
            rng_besar.shuffle(bundle["gold"])
            rng_besar.shuffle(bundle["predicted"])
        rep = score_input(kasus)
        assert tanda_hasil(rep) == tanda_besar
        # Report follow sequence input bundle that diacak.
        assert [b["bundle_id"] for b in rep["bundles"]] == [
            b["bundle_id"] for b in kasus["bundles"]]
    checks.append(
        "EGM6 shuffle large 6 bundle x 50: score identical, "
        "report sequence input")

    # --- EGM6 canonical sort/dedup + kapasitas unit: finding
    # exact identical berbagi one slot matching (one prediction
    # not mencocokkan two gold, duplicate exact not become
    # two TP), but duplicate non-representative remain FP/FN full.
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE", "file": "a.py",
                  "span": [1, 10]},
                 {"id": "g2", "criterion": "K-CODE", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-CODE",
                       "file": "a.py", "span": [1, 10]}]})
    b = rep["bundles"][0]
    check("EGM6 dedup exact kapasitas unit: 1 match, 1 FP, 1 FN",
          b["counts"]["matched"] == 1
          and b["counts"]["unmatched_predicted"] == 1
          and b["counts"]["unmatched_gold"] == 1
          and b["strict_exact_match"] is False
          and rep["false_blockers_total"] == 1)
    # Defect different ber-span same NOT ter-dedup (dedup not
    # dedup buta): its second match to gold each.
    rep = score_input({
        "gold": [{"id": "g1", "criterion": "K-CODE", "file": "a.py",
                  "span": [1, 10]},
                 {"id": "g2", "criterion": "K-DATA", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-CODE",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-DATA",
                       "file": "a.py", "span": [1, 10]}]})
    check("EGM6 dedup only exact: code different span same remain 2 match",
          rep["bundles"][0]["counts"]["matched"] == 2
          and rep["bundles"][0]["strict_exact_match"] is True)
    # Duplicate generic exact: its second ter-suppress pasca-
    # matching (dedup kapasitas not memakan akuntansi suppression).
    rep = score_input({
        "precedence_pairs": [["K-GEN", "K-CODE"]],
        "gold": [{"id": "g1", "criterion": "K-CODE", "file": "a.py",
                  "span": [1, 10]}],
        "predicted": [{"id": "pCode", "criterion": "K-CODE",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pGen1", "criterion": "K-GEN",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "pGen2", "criterion": "K-GEN",
                       "file": "a.py", "span": [1, 10]}]})
    b = rep["bundles"][0]
    check("EGM6 duplicate generic exact: its second ter-suppress",
          b["counts"]["matched"] == 1
          and b["counts"]["deduped"] == 2
          and b["strict_exact_match"] is True
          and b["label_exact_match"] is False)

    # --- EGM6 precedence DAG: Tarjan SCC, cap depth dmax=2,
    # ancestor tuple sorted, audit subsumption deterministic,
    # invariant depth, cap closure quadratic.
    scc_siklus = _tarjan_scc(
        ["K-A", "K-B", "K-C"],
        {"K-A": ["K-B"], "K-B": ["K-C"], "K-C": ["K-A"]})
    scc_dag = _tarjan_scc(
        ["K-A", "K-B", "K-C"],
        {"K-A": ["K-B"], "K-B": ["K-C"], "K-C": []})
    check("EGM6 Tarjan SCC: siklus 1 component, DAG all single",
          len(scc_siklus) == 1 and len(scc_siklus[0]) == 3
          and sorted(len(c) for c in scc_dag) == [1, 1, 1])
    # Depth 2 ter-suppress, depth 3 not; pair
    # directly memulihkannya.
    def kasus_rantai(pasangan):
        return score_input({
            "precedence_pairs": pasangan,
            "gold": [{"id": "g1", "criterion": "K-CODE",
                      "file": "a.py", "span": [1, 10]}],
            "predicted": [
                {"id": "pCode", "criterion": "K-CODE",
                 "file": "a.py", "span": [1, 10]},
                {"id": "pGen", "criterion": "K-GEN",
                 "file": "a.py", "span": [1, 10]}]})
    rep2 = kasus_rantai([["K-GEN", "K-MID"], ["K-MID", "K-CODE"]])
    rep3 = kasus_rantai([["K-GEN", "K-A"], ["K-A", "K-B"],
                         ["K-B", "K-CODE"]])
    rep3s = kasus_rantai([["K-GEN", "K-A"], ["K-A", "K-B"],
                          ["K-B", "K-CODE"], ["K-GEN", "K-CODE"]])
    check("EGM6 dmax=2: chain 2 ter-suppress, chain 3 not, "
          "pair directly memulihkan",
          rep2["bundles"][0]["counts"]["deduped"] == 1
          and rep3["bundles"][0]["counts"]["deduped"] == 0
          and rep3["bundles"][0]["counts"]["unmatched_predicted"]
          == 1
          and rep3s["bundles"][0]["counts"]["deduped"] == 1
          and rep3["parameters"]["precedence_depth_cap"] == 2)
    # Ancestor precompute + audit deterministic + invariant.
    data_dag = normalize_input({
        "precedence_pairs": [["K-GEN", "K-MID"],
                             ["K-MID", "K-CODE"],
                             ["K-GEN2", "K-CODE"]],
        "gold": [], "predicted": []})
    audit1 = data_dag["precedence_audit"]
    data_dag2 = normalize_input({
        "precedence_pairs": [["K-GEN2", "K-CODE"],
                             ["K-MID", "K-CODE"],
                             ["K-GEN", "K-MID"]],
        "gold": [], "predicted": []})
    check("EGM6 ancestor tuple sorted + audit deterministic + "
          "invariant depth <= dmax (EGM13 M1)",
          data_dag["precedence_ancestors"]["K-CODE"]
          == ("K-GEN", "K-GEN2", "K-MID")
          and "K-GEN" in data_dag["precedence_ancestors"]["K-CODE"]
          and audit1 == data_dag2["precedence_audit"]
          and audit1["max_depth_sampled"] <= PRECEDENCE_DEPTH_CAP
          and audit1["sample_positive"] > 0
          and data_dag["precedence_pairs"]
          == data_dag2["precedence_pairs"])
    # Chain long: closure depth <= 2 linear, not
    # quadratic (2000 pair -> 3999 pair closure).
    data_rantai = normalize_input({
        "precedence_pairs": [[f"K-{k}", f"K-{k + 1}"]
                             for k in range(2000)],
        "gold": [], "predicted": []})
    check("EGM6 chain 2000 pair: closure dmax linear 3999",
          len(data_rantai["precedence_closure"]) == 3999)
    # Hub quadratic rejected fail-closed by cap closure, and
    # pair above cap rejected before construction.
    for nama_cap, pasangan_cap in [
            ("hub 500+500 closure > cap",
             [[f"K-G{k}", "K-MID"] for k in range(500)]
             + [["K-MID", f"K-S{k}"] for k in range(500)]),
            ("pair > cap",
             [[f"K-{k}", f"K-{k + 1}"]
              for k in range(MAX_PRECEDENCE_PAIRS + 1)])]:
        try:
            normalize_input({"precedence_pairs": pasangan_cap,
                             "gold": [], "predicted": []})
        except InputError:
            checks.append(f"EGM6 cap precedence rejected: {nama_cap}")
        else:
            raise AssertionError(
                f"EGM6 cap precedence accepted: {nama_cap}")
    # Primary equivalent but different NOT duplicate exact:
    # two defect equivalent ber-span same remain two slot (P1).
    rep = score_input({
        "equivalence_classes": [["K-DOC-01", "K-DOC-02"]],
        "gold": [{"id": "g1", "criterion": "K-DOC-01",
                  "file": "a.py", "span": [1, 10]},
                 {"id": "g2", "criterion": "K-DOC-02",
                  "file": "a.py", "span": [1, 10]}],
        "predicted": [{"id": "p1", "criterion": "K-DOC-01",
                       "file": "a.py", "span": [1, 10]},
                      {"id": "p2", "criterion": "K-DOC-02",
                       "file": "a.py", "span": [1, 10]}]})
    check("EGM6 equivalent different primary: not dedup, 2 match",
          rep["bundles"][0]["counts"]["matched"] == 2)
    # File input giant rejected from size, without read.
    with tempfile.TemporaryDirectory() as d_raksasa:
        p_raksasa = Path(d_raksasa) / "raksasa.json"
        with p_raksasa.open("wb") as f_raksasa:
            f_raksasa.truncate(MAX_INPUT_BYTES + 1)
        try:
            load_json_file(str(p_raksasa))
        except InputError:
            checks.append("EGM6 file > cap byte rejected")
        else:
            raise AssertionError("EGM6 file giant accepted")
    # Count benefit exact between pair defeat count
    # rank: 51+51 > 100+0 although its rank series.
    pasangan_manfaat = _optimal_matching(
        [[0.0, 0.0], [0.0, 0.0]],
        manfaat_seri=[[Fraction(100), Fraction(51)],
                      [Fraction(51), Fraction(0)]])
    check("EGM6 benefit multi-pair: 51+51 defeat 100+0",
          [(i, j) for i, j, _c in pasangan_manfaat]
          == [(0, 1), (1, 0)])
    # DAG overlap valid not rejected cap work: 200 generic ->
    # 20 mid -> 200 specific, closure 48000 < cap.
    data_overlap = normalize_input({
        "precedence_pairs":
            [[f"K-G{g}", f"K-M{m}"] for g in range(200)
             for m in range(20)]
            + [[f"K-M{m}", f"K-S{t}"] for m in range(20)
               for t in range(200)],
        "gold": [], "predicted": []})
    check("EGM6 DAG overlap valid accepted, closure 48000",
          len(data_overlap["precedence_closure"]) == 48000)
    # Bundle above cap rejected fail-closed.
    try:
        score_input({"bundles": [
            {"bundle_id": f"B{k}", "gold": [], "predicted": []}
            for k in range(MAX_BUNDLES + 1)]})
    except InputError:
        checks.append("EGM6 bundle > cap rejected fail-closed")
    else:
        raise AssertionError("EGM6 bundle > cap accepted")

    # --- EGM7 B1 composition benefit series: benefit A = B = 1/5
    # exactly, but A menyerap false blocker (generic blocker)
    # and B menyerap penalty label (generic non-blocker +
    # secondary TP). Series first falling to id positional:
    # false_blockers reverse 1 vs 2 follow permutation without
    # id. Digit composition (false blocker absorbed first)
    # choose A in all permutation, also with id explicit
    # adversarial (A ber-id terbesar).
    def kasus_komposisi(urutan, id_peta=None):
        blok = {
            "A": {"criterion": "K-A", "file": "a.py",
                  "span": [1, 10]},
            "B": {"criterion": "K-B", "file": "a.py",
                  "span": [1, 10]},
            "GA": {"criterion": "K-GA", "file": "a.py",
                   "span": [1, 10]},
            "GB": {"criterion": "K-GB", "secondary": ["K-S"],
                   "file": "a.py", "span": [1, 10],
                   "blocker": False},
        }
        if id_peta:
            for nama, id_eksplisit in id_peta.items():
                blok[nama]["id"] = id_eksplisit
        return {"precedence_pairs": [["K-GA", "K-A"],
                                     ["K-GB", "K-B"]],
                "gold": [{"criterion": "K-X",
                          "secondary": ["K-A", "K-B", "K-S"],
                          "file": "a.py", "span": [1, 10]}],
                "predicted": [dict(blok[nama]) for nama in urutan]}

    for id_peta in (None, {"A": "zzz", "B": "aaa",
                           "GA": "yyy", "GB": "bbb"}):
        tanda_komposisi = None
        for urutan in itertools.permutations(
                ["A", "B", "GA", "GB"]):
            rep = score_input(kasus_komposisi(list(urutan),
                                              id_peta))
            assert rep["false_blockers_total"] == 1 \
                and rep["bundles"][0]["matched"][0][
                    "matched_labels"] == ["K-A"], (urutan, id_peta)
            if tanda_komposisi is None:
                tanda_komposisi = tanda_hasil(rep)
            assert tanda_hasil(rep) == tanda_komposisi
    checks.append(
        "EGM7 B1 composition benefit series 1/5: penyerap false "
        "blocker win, score identical 24 permutation without id + "
        "id explicit adversarial")

    # --- EGM7 B2 saturasi pool + mark bundle series without
    # bundle_id, is updated EGM8 then EGM16: credit only
    # is calculated for edge candidate matching, become 75 group
    # pengisi sekelas equivalence ber-63 secondary that not
    # edge matching no longer menjenuhkan pool credit
    # (first estimate its candidate ~1.08 million/bundle although
    # its benefit never used) — second bundle now
    # kebagian credit and score its permutation remain identical.
    # Saturasi credit from work terpakai real dicakup
    # EGM12 B1 below. Type P (generic blocker menempel
    # A) vs Q (menempel B): with credit pemenang menyerap
    # generic blocker (0 false blocker), without credit series
    # falling rank content A (Q menyisakan 1 false blocker),
    # become total depend bundle which that diproses first.
    # Mark relation internal + digest content make sequence process
    # free sequence input: permutation bundle + back prediction
    # score aggregate identical.
    def bundle_saturasi(tipe):
        ga = {"criterion": "K-GA", "file": "a.py", "span": [1, 10]}
        gb = {"criterion": "K-GB", "file": "a.py", "span": [1, 10]}
        if tipe == "P":
            gb.update(secondary=["K-S"], blocker=False)
        else:
            ga.update(secondary=["K-S"], blocker=False)
        pred = [{"criterion": "K-A", "file": "a.py",
                 "span": [1, 10], "blocker": False},
                {"criterion": "K-B", "file": "a.py",
                 "span": [1, 10], "blocker": False}, ga, gb]
        pred += [{"criterion": f"K-C{k}",
                  "secondary": [f"K-J{k}-{x}" for x in range(63)],
                  "file": "a.py", "span": [1, 10],
                  "blocker": False}
                 for k in range(75)]
        return {"gold": [{"criterion": "K-X",
                          "secondary": ["K-A", "K-B", "K-S"],
                          "file": "a.py", "span": [1, 10]}],
                "predicted": pred}

    tanda_saturasi_pool = None
    for urutan_bundle in ("PQ", "QP"):
        for balik in (False, True):
            bundles_pool = [bundle_saturasi(t)
                            for t in urutan_bundle]
            if balik:
                for bundle_pool in bundles_pool:
                    bundle_pool["predicted"].reverse()
            rep = score_input({
                "equivalence_classes": [
                    [f"K-C{k}" for k in range(75)]],
                "precedence_pairs": [["K-GA", "K-A"],
                                     ["K-GB", "K-B"]],
                "bundles": bundles_pool})
            assert rep["false_blockers_total"] <= 1, urutan_bundle
            if tanda_saturasi_pool is None:
                tanda_saturasi_pool = tanda_hasil(rep)
            assert tanda_hasil(rep) == tanda_saturasi_pool, \
                urutan_bundle
    checks.append(
        "EGM7 B2/EGM16 pool credit 2 bundle without bundle_id "
        "(pengisi not edge matching not menjenuhkan): "
        "permutation bundle + back prediction score identical")

    # --- EGM7 B3 id mixture explicit/automatic: id explicit
    # "pred-2"/"bundle-2" first crashing with id automatic
    # positional at one sequence (rejected) but not at
    # its permutation (accepted). Id automatic now evade
    # explicit and melekat at content that same.
    for urutan_id in (0, 1):
        preds_campur = [
            {"id": "pred-2", "criterion": "K-A", "file": "a.py",
             "span": [1, 10]},
            {"criterion": "K-B", "file": "a.py", "span": [1, 10]}]
        gold_campur = [
            {"id": "gold-2", "criterion": "K-A", "file": "b.py",
             "span": [1, 10]},
            {"criterion": "K-B", "file": "b.py", "span": [1, 10]}]
        if urutan_id:
            preds_campur.reverse()
            gold_campur.reverse()
        rep = score_input({"gold": gold_campur,
                           "predicted": preds_campur})
        id_per_primary = {
            d["primary"]: d["id"]
            for d in rep["bundles"][0]["unmatched_predicted"]}
        assert id_per_primary == {"K-A": "pred-2",
                                  "K-B": "pred-1"}, urutan_id
        bundles_campur = [
            {"bundle_id": "bundle-2", "gold": [],
             "predicted": [{"criterion": "K-A", "file": "a.py",
                            "span": [1, 10]}]},
            {"gold": [],
             "predicted": [{"criterion": "K-B", "file": "a.py",
                            "span": [1, 10]}]}]
        if urutan_id:
            bundles_campur.reverse()
        rep = score_input({"bundles": bundles_campur})
        id_bundle_per_primary = {
            b["unmatched_predicted"][0]["primary"]: b["bundle_id"]
            for b in rep["bundles"]}
        assert id_bundle_per_primary == {"K-A": "bundle-2",
                                         "K-B": "bundle-1"}, \
            urutan_id
    checks.append(
        "EGM7 B3 id mixture explicit/automatic pred-2/gold-2/"
        "bundle-2: accepted two sequence, id automatic stable content")

    # --- EGM7 M1 digit series leksikografik between pair +
    # benefit sub-mikro exact: difference cost one kuantum
    # must not dikalahkan total benefit two pair, and
    # 0,9e-6 + 0,9e-6 defeat 1e-6 + 0 (kuantisasi mikro
    # floor old wrong urut its second).
    pasangan_leks = _optimal_matching(
        [[0.0, 1e-12], [0.0, 0.0]],
        manfaat_seri=[[Fraction(0), Fraction(100)],
                      [Fraction(100), Fraction(0)]])
    pasangan_submikro = _optimal_matching(
        [[0.0, 0.0], [0.0, 0.0]],
        manfaat_seri=[[Fraction(9, 10 ** 7),
                       Fraction(1, 10 ** 6)],
                      [Fraction(0), Fraction(9, 10 ** 7)]])
    pasangan_komposisi = _optimal_matching(
        [[0.0, 0.0]],
        manfaat_seri=[[Fraction(1, 5), Fraction(1, 5)]],
        komposisi_seri=[[[1, 0]], [[1, 1]], [[0, 1]],
                        [[0, 0]], [[0, 0]]])
    check("EGM7 M1 digit series leksikografik + sub-mikro exact "
          "+ composition false blocker",
          [(i, j) for i, j, _c in pasangan_leks]
          == [(0, 0), (1, 1)]
          and [(i, j) for i, j, _c in pasangan_submikro]
          == [(0, 0), (1, 1)]
          and [(i, j) for i, j, _c in pasangan_komposisi]
          == [(0, 0)])

    # --- EGM7 M2 Hungarian dense: submatriks eligible dikecilkan
    # + component conflict dipecah (diagonal 800 = 800 component
    # 1x1 done), matrix eligible dense 800x800 above cap
    # work rejected fail-closed, not > 100 second.
    diagonal_800 = [[0.0 if i == j else None for j in range(800)]
                    for i in range(800)]
    check("EGM7 M2 component diagonal 800x800 done, "
          "submatriks eligible dikecilkan",
          len(_optimal_matching(diagonal_800)) == 800
          and _optimal_matching([[0.0]] + [[None]] * 999)
          == [(0, 0, 0.0)])
    try:
        _optimal_matching([[0.0] * 800 for _ in range(800)])
    except InputError:
        checks.append(
            "EGM7 M2 matrix eligible dense 800x800 above cap "
            "work Hungarian rejected fail-closed")
    else:
        raise AssertionError("EGM7 M2 matrix dense accepted")

    # --- EGM7 M3 size class equivalence exact (not +1).
    check("EGM7 M3 size class equivalence exact",
          _ukuran_kelas({"K-A": "K-A", "K-B": "K-A"})
          == {"K-A": 2}
          and _ukuran_kelas({}) == {})

    # --- EGM8 akuntansi work: work leak outside pool/cap.
    # B1 credit suppression loop secondary 63 not charged first
    # (class 400 + 400 pred ber-63 secondary + 400 gold =
    # 46,5 second): estimate candidate factor label now above
    # pool credit -> benefit/composition zero fast, not loop.
    pred_b1 = [{"id": f"p{i}", "primary": f"K{i}",
                "secondary": [f"S{i}-{k}" for k in range(63)],
                "file": "a.py", "span": (1, 10), "blocker": True}
               for i in range(400)]
    gold_b1 = [{"id": f"g{i}", "primary": f"K{i}",
                "secondary": [], "file": "a.py", "span": (1, 10),
                "blocker": True} for i in range(400)]
    canon_b1 = {f"K{i}": "K0" for i in range(400)}
    mulai = _time.process_time()
    (_kredit_b1, manfaat_b1, komposisi_b1, _gp_b1,
     _gg_b1) = _kredit_supresi_seri(
        pred_b1, gold_b1, canon_b1, set(), Fraction(1, 2), {},
        _anggaran_global_baru(), kembalikan_manfaat=True,
        ancestors={})
    check("EGM8 B1 credit factor label charged: class 400 "
          "ber-63 secondary benefit zero fast (<10 second CPU)",
          manfaat_b1 == {} and komposisi_b1 == {}
          and _time.process_time() - mulai < 10)
    # B2 construction option suppression + trim slot + table local
    # before pool first (200 parent + 200 GEN ber-63 secondary =
    # 14,6 second): estimate construction above pool global
    # rejected fail-closed before option built (since EGM17
    # cap memory option its reject more first — rejection that
    # same, more early).
    try:
        score_input({
            "precedence_pairs": [["GEN", f"SPEC{i}"]
                                 for i in range(200)],
            "bundles": [{
                "gold": [{"primary": f"SPEC{i}", "file": "a.py",
                          "span": [1, 10]} for i in range(200)],
                "predicted": (
                    [{"primary": f"SPEC{i}", "file": "a.py",
                      "span": [1, 10]} for i in range(200)]
                    + [{"primary": "GEN",
                        "secondary": [f"J{i}-{k}"
                                      for k in range(63)],
                        "file": "a.py", "span": [1, 10]}
                       for i in range(200)])}]})
    except InputError as exc_b2:
        assert "cap memory option" in str(exc_b2), exc_b2
        checks.append(
            "EGM8 B2 construction option suppression 200+200 GEN63 "
            "rejected cap memory option (EGM17) before built")
    else:
        raise AssertionError("EGM8 B2 construction option accepted")
    # B3 matrix cost intersection label before IoU/cap first
    # (1000x1000 label disjoint ber-63 secondary = 25 second):
    # index label make zero edge candidate, done orde
    # second with score correct (all not match).
    mulai = _time.process_time()
    rep_b3 = score_input({"bundles": [{
        "gold": [{"primary": f"G{i}",
                  "secondary": [f"GS{i}-{k}" for k in range(63)],
                  "file": "a.py", "span": [1, 10]}
                 for i in range(1000)],
        "predicted": [{"primary": f"P{i}",
                       "secondary": [f"PS{i}-{k}"
                                     for k in range(63)],
                       "file": "a.py", "span": [1, 10]}
                      for i in range(1000)]}]})
    check("EGM8 B3 index label: 1000x1000 disjoint 63 label "
          "zero match orde second (<15 second CPU)",
          rep_b3["false_blockers_total"] == 1000
          and rep_b3["bundles"][0]["counts"]["matched"] == 0
          and _time.process_time() - mulai < 15)
    # Construction edge candidate dense labeled many diestimasi
    # + rejected pool construction before intersection built.
    try:
        score_input({"bundles": [{
            "gold": [{"primary": f"G{i}", "secondary":
                      ["SHARED"] + [f"GS{i}-{k}"
                                    for k in range(62)],
                      "file": "a.py", "span": [1, 10]}
                     for i in range(400)],
            "predicted": [{"primary": f"P{i}", "secondary":
                           ["SHARED"] + [f"PS{i}-{k}"
                                         for k in range(62)],
                           "file": "a.py", "span": [1, 10]}
                          for i in range(400)]}]})
    except InputError as exc_b3:
        assert "konstruksi" in str(exc_b3), exc_b3
        checks.append(
            "EGM8 B3 construction edge candidate dense 400x400 "
            "ber-63 label rejected pool construction")
    else:
        raise AssertionError("EGM8 B3 edge candidate accepted")
    # B4 cap Hungarian reset per bundle first (250 bundle
    # 200x200 dense ~270 second): pool matching global entire
    # input — two matching 200x200 (8 million unit) pass,
    # third rejected remainder pool that same.
    tepi_padat = {(i, j): 0.0 for i in range(200)
                  for j in range(200)}
    anggaran_matching = _anggaran_global_baru()
    assert len(_optimal_matching_sparse(
        200, 200, tepi_padat, anggaran=anggaran_matching)) == 200
    assert len(_optimal_matching_sparse(
        200, 200, tepi_padat, anggaran=anggaran_matching)) == 200
    try:
        _optimal_matching_sparse(200, 200, tepi_padat,
                                 anggaran=anggaran_matching)
    except InputError:
        checks.append(
            "EGM8 B4 pool matching global: matching dense "
            "third 200x200 rejected remainder pool that same")
    else:
        raise AssertionError("EGM8 B4 pool matching reset")
    # Pool relation global exhausted: relation internal terdegradasi
    # marker size, not built per bundle without cap.
    anggaran_relasi = _anggaran_global_baru()
    anggaran_relasi["relasi"] = 0
    check("EGM8 pool relation global exhausted: marker size",
          _relasi_internal_bundle(
              {"gold": [{"primary": "K-A", "secondary": [],
                         "file": "a.py", "span": (1, 10),
                         "blocker": True}],
               "predicted": [{"primary": "K-A", "secondary": [],
                              "file": "a.py", "span": (1, 10),
                              "blocker": True}]},
              {}, {}, {}, Fraction(1, 2), {},
              anggaran_relasi) == (1, 1, 1))
    # --- EGM9 B1 relation internal: candidate_per_primary first
    # built before estimate + degradasi not konsumsi pool
    # (precedence [A{i}, B] i<500, gold ZZZ, pred 500 A{i} +
    # 500 B = 250.500 tuple/bundle, 99 bundle 8.4 second pool
    # intact). Now aggregate count first, degradasi
    # menghabiskan remainder pool, pool exhausted skip construction:
    # 99 pengulangan bundle that same orde milidetik.
    bundle_egm9_b1 = {
        "gold": [{"primary": "ZZZ", "secondary": [],
                  "file": "a.py", "span": (1, 10),
                  "blocker": True}],
        "predicted": (
            [{"primary": f"A{i}", "secondary": [],
              "file": "a.py", "span": (1, 10), "blocker": True}
             for i in range(500)]
            + [{"primary": "B", "secondary": [],
                "file": "a.py", "span": (1, 10),
                "blocker": True} for _ in range(500)])}
    anggaran_egm9_b1 = _anggaran_global_baru()
    mulai = _time.process_time()
    hasil_egm9_b1 = [
        _relasi_internal_bundle(
            bundle_egm9_b1, {},
            {"B": {f"A{i}" for i in range(500)}}, {},
            Fraction(1, 2), None, anggaran_egm9_b1)
        for _ in range(99)]
    check("EGM9 B1 relation aggregate before candidate: "
          "degradasi habiskan pool, 99x marker fast "
          "(<5 second CPU)",
          hasil_egm9_b1 == [(1, 1000, 1)] * 99
          and anggaran_egm9_b1["relasi"] == 0
          and _time.process_time() - mulai < 5)
    # Permutation safe at breaker that same through score_input:
    # sequence bundle ditukar + prediction dibalik, score identical
    # (alokasi degradasi sequence digest content).
    def input_egm9_b1(balik):
        bundles_egm9 = []
        for _ in range(2):
            pred_egm9 = (
                [{"primary": f"A{i}", "file": "a.py",
                  "span": [1, 10]} for i in range(500)]
                + [{"primary": "B", "file": "a.py",
                    "span": [1, 10]} for _ in range(500)])
            if balik:
                pred_egm9.reverse()
            bundles_egm9.append({
                "gold": [{"primary": "ZZZ", "file": "a.py",
                          "span": [1, 10]}],
                "predicted": pred_egm9})
        return {"precedence_pairs": [[f"A{i}", "B"]
                                     for i in range(500)],
                "bundles": bundles_egm9}

    rep_egm9_b1 = score_input(input_egm9_b1(False))
    check("EGM9 B1 permutation bundle+prediction score identical",
          rep_egm9_b1["false_blockers_total"] == 2000
          and tanda_hasil(score_input(input_egm9_b1(True)))
          == tanda_hasil(rep_egm9_b1))
    # --- EGM9 M1 credit series: candidate_per_canonical first
    # built before check estimate (precedence [A, B{i}],
    # 500 group A ber-secondary different + 500 B{i} = 250.500
    # entry/bundle, 99 bundle 5.9 second). Now work_label
    # aggregate first; degradasi remain membebankan work_index
    # to pool credit and list candidate not built.
    pred_egm9_m1 = (
        [{"id": f"pa{i}", "primary": "A",
          "secondary": [f"S{i}"], "file": "a.py",
          "span": (1, 10), "blocker": True}
         for i in range(500)]
        + [{"id": f"pb{i}", "primary": f"B{i}",
            "secondary": [], "file": "a.py", "span": (1, 10),
            "blocker": True} for i in range(500)])
    gold_egm9_m1 = [{"id": "g0", "primary": "ZZZ",
                     "secondary": [], "file": "a.py",
                     "span": (1, 10), "blocker": True}]
    anggaran_egm9_m1 = _anggaran_global_baru()
    anggaran_egm9_m1["kredit"] = 2000
    mulai = _time.process_time()
    (_kredit_m1, manfaat_m1, komposisi_m1, _gp_m1,
     _gg_m1) = _kredit_supresi_seri(
        pred_egm9_m1, gold_egm9_m1, {},
        {("A", f"B{i}") for i in range(500)},
        Fraction(1, 2), {}, anggaran_egm9_m1,
        kembalikan_manfaat=True,
        ancestors={f"B{i}": {"A"} for i in range(500)})
    check("EGM9 M1 credit aggregate work_label before "
          "candidate: benefit zero fast (<5 second CPU), "
          "work_index terbebankan",
          manfaat_m1 == {} and komposisi_m1 == {}
          and anggaran_egm9_m1["kredit"] == 2000 - 1001
          and _time.process_time() - mulai < 5)
    # --- EGM10 B1 intersection matching charged flat-flat label
    # that ditarik fall filler 1-label (34 bundle 80x80
    # ber-64 label + 920 filler accepted 23,3 second: flat-flat
    # ~10/pair signature even though count Fraction
    # intersection aktual 63 label/pair). Now 3 x min label
    # aktual per cache-miss: form same diskalakan 4 bundle
    # (bebanan intersection 4 x 6400 x 192 = 4.9 million > pool
    # construction 4 million; bebangan flat-flat old only
    # 4 x 6400 x 10) rejected fail-closed orde second.
    bersama_63 = [f"S{k}" for k in range(63)]

    def bundle_filler_egm10():
        return {
            "gold": [{"primary": f"G{i}", "secondary": bersama_63,
                      "file": "a.py", "span": [1, 10]}
                     for i in range(80)],
            "predicted": (
                [{"primary": f"P{i}", "secondary": bersama_63,
                  "file": "a.py", "span": [1, 10]}
                 for i in range(80)]
                + [{"primary": f"F{i}", "file": "filler.py",
                    "span": [1, 10]} for i in range(920)])}

    mulai = _time.process_time()
    try:
        score_input({"bundles": [bundle_filler_egm10()
                                 for _ in range(4)]})
    except InputError as exc_egm10:
        assert "matching intersection label" in str(exc_egm10), \
            exc_egm10
        checks.append(
            "EGM10 B1 filler 1-label not interesting bebangan "
            "intersection matching: 4x(80x80 label64 + 920 filler) "
            "rejected pool construction fast (<10 second CPU)")
        assert _time.process_time() - mulai < 10
    else:
        raise AssertionError(
            "EGM10 B1 filler penarik flat-flat accepted")
    # Audit consistency relation internal: pattern flat-flat that
    # same in there. 20x20 ber-64 label + 180 filler 1-label,
    # pool relation 150 thousand: estimate flat-flat old ~147 thousand
    # pass + digest Fraction 400 pair x 63 label way;
    # now estimate base ~97 thousand pass but bebangan
    # intersection aktual 400 x 192 pass remainder pool ->
    # degradasi marker size + pool exhausted.
    bundle_relasi_egm10 = {
        "gold": [{"primary": f"G{i}", "secondary": bersama_63,
                  "file": "a.py", "span": (1, 10), "blocker": True}
                 for i in range(20)],
        "predicted": (
            [{"primary": f"P{i}", "secondary": bersama_63,
              "file": "a.py", "span": (1, 10), "blocker": True}
             for i in range(20)]
            + [{"primary": f"F{i}", "secondary": [],
                "file": "filler.py", "span": (1, 10),
                "blocker": True} for i in range(180)])}
    anggaran_relasi_egm10 = _anggaran_global_baru()
    anggaran_relasi_egm10["relasi"] = 150000
    check("EGM10 B1 relation internal: filler not interesting "
          "bebangan intersection, degradasi marker + pool exhausted",
          _relasi_internal_bundle(
              bundle_relasi_egm10, {}, {}, {}, Fraction(1, 2),
              {}, anggaran_relasi_egm10) == (1, 200, 20)
          and anggaran_relasi_egm10["relasi"] == 0)
    # --- EGM10 M1 output JSON indent mengamplifikasi report
    # dense label (204 MB / RSS ~2 GB): now compact one
    # line + cap output fail-closed without JSON partial.
    buf_compact = io.StringIO()
    _tulis_laporan_json({"a": 1, "b": [1, 2]}, buf_compact)
    check("EGM10 M1 report JSON compact one line",
          buf_compact.getvalue() == '{"a":1,"b":[1,2]}\n')
    buf_cap = io.StringIO()
    try:
        _tulis_laporan_json({"label": ["K" * 100] * 100},
                            buf_cap, cap=1000)
    except InputError as exc_cap:
        assert "cap output" in str(exc_cap), exc_cap
        checks.append(
            "EGM10 M1 report above cap output rejected "
            "without JSON partial in stdout")
        assert buf_cap.getvalue() == ""
    else:
        raise AssertionError("EGM10 M1 cap output accepted")
    # --- EGM11 B1 output cap after dict giant: 15625
    # prediction ber-63 secondary distinct (label 1 million)
    # first building per_code ~1 million entry (12,6 second,
    # RSS 658 MB) new rejected cap output. Now estimate
    # per_code from code distinct in pra-scan reject
    # before scoring. Cap is lowered temporary so that
    # its case small; value cap its original checked separate.
    check("EGM11 B1 cap estimate per_code = separuh cap "
          "keluaran",
          MAX_PER_CODE_ESTIMATE_CHARS == MAX_OUTPUT_CHARS // 2)
    cap_asli_egm11 = globals()["MAX_PER_CODE_ESTIMATE_CHARS"]
    globals()["MAX_PER_CODE_ESTIMATE_CHARS"] = 100000
    try:
        mulai = _time.process_time()
        try:
            score_input({"bundles": [{
                "gold": [],
                "predicted": [
                    {"primary": f"P{i}",
                     "secondary": [f"S{i}-{j}"
                                   for j in range(63)],
                     "file": "f.py", "span": [1, 1],
                     "blocker": False}
                    for i in range(100)]}]})
        except InputError as exc_b1:
            assert "estimate report per_code" in str(exc_b1), \
                exc_b1
            checks.append(
                "EGM11 B1 code distinct above estimate "
                "per_code rejected pra-scoring fast")
            assert _time.process_time() - mulai < 5
        else:
            raise AssertionError(
                "EGM11 B1 estimate per_code accepted")
    finally:
        globals()["MAX_PER_CODE_ESTIMATE_CHARS"] = cap_asli_egm11
    # --- EGM11 B2 error bypass cap output: key foreign /
    # duplicate / span / value giant first printed intact to
    # stderr (4 million key = 46,9 MB; key 60 million
    # character = 60 MB). All message now count + example
    # truncated, berukuran remain.
    kasus_error_egm11 = [
        ("key foreign 400 thousand",
         {f"k{i}": 1 for i in range(400000)}),
        ("key foreign 1 million character",
         {"gold": [], "predicted": [], "x" * 1000000: 1}),
        ("alpha string 1 million character",
         {"alpha": "x" * 1000000, "gold": [],
          "predicted": []}),
        ("span list 100 thousand",
         {"gold": [], "predicted": [
             {"primary": "K", "file": "f.py",
              "span": list(range(100000))}]}),
        ("primary != criterion giant",
         {"gold": [{"primary": "x" * 100000,
                    "criterion": "y" * 100000,
                    "file": "f.py", "span": [1, 1]}],
          "predicted": []}),
        ("id duplicate long",
         {"gold": [], "predicted": [
             {"id": "x" * 512, "primary": "K",
              "file": "f.py", "span": [1, 1]}] * 2}),
        ("secondary duplicate long",
         {"gold": [], "predicted": [
             {"primary": "K",
              "secondary": ["x" * 512] * 2,
              "file": "f.py", "span": [1, 1]}]}),
        ("class equivalence duplicate large",
         {"equivalence_classes": [
             [f"K{i}" for i in range(10000)] + ["K0"]],
          "gold": [], "predicted": []}),
        ("precedence duplicate large",
         {"precedence": [f"K{i}" for i in range(10000)]
          + ["K0"], "gold": [], "predicted": []}),
        ("bundle_id duplicate long",
         {"bundles": [
             {"bundle_id": "x" * 512, "gold": [],
              "predicted": []}] * 2}),
    ]
    for nama_egm11, data_egm11 in kasus_error_egm11:
        mulai = _time.process_time()
        try:
            score_input(data_egm11)
        except InputError as exc_b2:
            assert len(str(exc_b2)) < 600, \
                (nama_egm11, len(str(exc_b2)))
            assert _time.process_time() - mulai < 5, nama_egm11
            checks.append(
                f"EGM11 B2 message error truncated: {nama_egm11}")
        else:
            raise AssertionError(
                f"EGM11 B2 accepted: {nama_egm11}")
    # --- EGM11 B3 Fraction credit suppression berpenyebut
    # prima: 540 code berhitungan prima make benefit
    # berpenyebut ribuan bit (5523 bit measured reviewer,
    # +3.19 second) without bebangan pool. Now count
    # Fraction diskalakan repeat above 256 bit: denominator
    # benefit limited, value remain accurate ~1e-21.
    prima_egm11 = []
    calon_egm11 = 1000
    while len(prima_egm11) < 540:
        calon_egm11 += 1
        if all(calon_egm11 % d for d in range(
                2, int(calon_egm11 ** 0.5) + 1)):
            prima_egm11.append(calon_egm11)
    pred_egm11 = [{"id": "induk", "primary": "IND",
                   "secondary": [], "file": "f.py",
                   "span": (1, 10), "blocker": True}]
    bobot_egm11 = {"IND": (Fraction(1, 5), Fraction(1, 10))}
    closure_egm11 = set()
    for i_egm11, prima in enumerate(prima_egm11):
        pred_egm11.append({
            "id": f"g{i_egm11}", "primary": f"G{i_egm11}",
            "secondary": [], "file": "f.py", "span": (1, 10),
            "blocker": False})
        bobot_egm11[f"G{i_egm11}"] = (
            Fraction(2, 5) / prima, Fraction(1, 5) / prima)
        closure_egm11.add((f"G{i_egm11}", "IND"))
    mulai = _time.process_time()
    (_kredit_egm11, manfaat_egm11, _komp_egm11, _gp_egm11,
     _gg_egm11) = _kredit_supresi_seri(
        pred_egm11,
        [{"id": "gold", "primary": "IND", "secondary": [],
          "file": "f.py", "span": (1, 10), "blocker": True}],
        {}, closure_egm11, Fraction(1, 2), bobot_egm11,
        _anggaran_global_baru(), kembalikan_manfaat=True,
        ancestors={"IND": {f"G{i}" for i in range(540)}})
    manfaat_satu_egm11 = next(iter(manfaat_egm11.values()))
    harap_egm11 = sum(0.1 / prima for prima in prima_egm11)
    check("EGM11 B3 benefit 540 prima denominator limited "
          "bit + value accurate + fast",
          manfaat_satu_egm11.denominator.bit_length() <= 256
          and abs(float(manfaat_satu_egm11) - harap_egm11)
          < 1e-12
          and _time.process_time() - mulai < 5)
    # Audit path Fraction other: value slot assignment
    # (540 slot prima), DP suppression, reward intersection label.
    bobot_slot_egm11 = [Fraction(1, 5) / prima
                        for prima in prima_egm11]
    opsi_egm11 = [[{
        "kept_id": "k", "slot": frozenset(range(540)),
        "iou_gold": Fraction(1), "iou_induk": Fraction(1),
        "spec": Fraction(0)}]]
    nilai_egm11 = _nilai_assignment_supresi(
        [0], opsi_egm11, bobot_slot_egm11)[0]
    check("EGM11 B3 value slot 540 prima denominator "
          "limited bit",
          nilai_egm11.denominator.bit_length() <= 256
          and abs(float(nilai_egm11)
                  - sum(0.2 / p for p in prima_egm11)) < 1e-12)
    opsi_dp_egm11 = []
    for i_egm11 in range(12):
        opsi_dp_egm11.append([
            {"kept_id": f"k{i_egm11}",
             "slot": frozenset(range(i_egm11 * 10,
                                     (i_egm11 + 1) * 10)),
             "iou_gold": Fraction(1),
             "iou_induk": Fraction(1), "spec": Fraction(0)},
            {"kept_id": f"z{i_egm11}", "slot": frozenset(),
             "iou_gold": Fraction(1),
             "iou_induk": Fraction(1), "spec": Fraction(0)}])
    check("EGM11 B3 DP value slot prima remain optimum",
          _assignment_supresi_eksak(
              list(range(12)), opsi_dp_egm11,
              bobot_slot_egm11[:120],
              _anggaran_global_baru()) == [0] * 12)
    label_egm11 = [f"L{i}" for i in range(64)]
    bobot_irisan_egm11 = {
        label: (Fraction(2, 5) / prima_egm11[i],
                Fraction(1, 5) / prima_egm11[i])
        for i, label in enumerate(label_egm11)}
    biaya_egm11 = _biaya_label(
        {"primary": "L0", "secondary": label_egm11[1:]},
        {"primary": "L0", "secondary": label_egm11[1:]},
        {}, bobot_irisan_egm11)
    check("EGM11 B3 reward intersection 64 prima accurate",
          abs(biaya_egm11 - (-sum(
              0.4 / prima_egm11[i] for i in range(64))))
          < 1e-12)
    # --- EGM11 minor bundle_id automatic tie content: bundle
    # ber-content same ber-id defect explicit different first series
    # digest content (without id defect), bundle_id automatic
    # follow sequence input and pair (bundle_id, id
    # defect) reverse follow permutation bundle.
    def bundle_tie_egm11(pid):
        return {"gold": [], "predicted": [
            {"id": pid, "primary": "K", "secondary": [],
             "file": "f.py", "span": [1, 1], "blocker": True}]}
    pasangan_egm11 = []
    for urutan_egm11 in ((bundle_tie_egm11("a"),
                          bundle_tie_egm11("z")),
                         (bundle_tie_egm11("z"),
                          bundle_tie_egm11("a"))):
        rep_egm11 = score_input(
            {"bundles": list(urutan_egm11)})
        pasangan_egm11.append(sorted(
            (b["bundle_id"],
             b["unmatched_predicted"][0]["id"])
            for b in rep_egm11["bundles"]))
    check("EGM11 minor bundle_id automatic tie content not "
          "reverse permutation bundle",
          pasangan_egm11[0] == pasangan_egm11[1])
    # --- EGM12 B1 bundle identical bundle_id explicit, pool
    # relation+credit jenuh: 40 bundle ber-content exactly same
    # (150 generic ber-63 secondary precedence to K-A and
    # K-B; work credit edge matching real ~119.837
    # unit/bundle — index 305 + candidate 41.464 +
    # benefit 78.068 — > pool credit 2 million for all:
    # 16 bundle gate full, bundle to-17 degradasi without
    # gate, its remainder credit zero) ber-id explicit B00..B39.
    # First alokasi relation urut digest
    # only: series digest follow sequence input, bundle that
    # kebagian relation full diproses + kebagian credit more
    # first, false_blockers per bundle_id reverse follow
    # permutation (aggregate same 14). Now alokasi relation +
    # sequence process cut off series (digest_content, bundle_id).
    def bundle_identik_egm12(bid):
        pred = [{"criterion": "K-A", "file": "a.py",
                 "span": [1, 10], "blocker": False},
                {"criterion": "K-B", "file": "a.py",
                 "span": [1, 10], "blocker": False},
                {"criterion": "K-GA", "file": "a.py",
                 "span": [1, 10], "secondary": ["K-S"],
                 "blocker": False},
                {"criterion": "K-GB", "file": "a.py",
                 "span": [1, 10]}]
        pred += [{"criterion": f"K-G{k}",
                  "secondary": [f"K-J{k}-{x}"
                                for x in range(63)],
                  "file": "a.py", "span": [1, 10],
                  "blocker": False}
                 for k in range(150)]
        return {"bundle_id": bid,
                "gold": [{"criterion": "K-X",
                          "secondary": ["K-A", "K-B", "K-S"],
                          "file": "a.py", "span": [1, 10]}],
                "predicted": pred}

    ids_egm12 = [f"B{k:02d}" for k in range(40)]
    fb_per_id_egm12 = []
    for urutan_egm12 in (ids_egm12, list(reversed(ids_egm12))):
        rep_egm12 = score_input({
            "precedence_pairs": (
                [["K-GA", "K-A"], ["K-GB", "K-B"]]
                + [[f"K-G{k}", "K-A"] for k in range(150)]
                + [[f"K-G{k}", "K-B"] for k in range(150)]),
            "bundles": [bundle_identik_egm12(bid)
                        for bid in urutan_egm12]})
        fb_per_id_egm12.append({
            b["bundle_id"]: b["counts"]["false_blockers"]
            for b in rep_egm12["bundles"]})
        assert rep_egm12["false_blockers_total"] == 23
    check("EGM12 B1 saturasi relation+credit bundle identical "
          "bundle_id explicit: false_blockers per bundle_id "
          "not reverse permutation (17x0 + 23x1, saturasi "
          "correct-correct menggigit)",
          fb_per_id_egm12[0] == fb_per_id_egm12[1]
          and [fb_per_id_egm12[0][bid] for bid in ids_egm12]
          == [0] * 17 + [1] * 23)
    # --- EGM12 M1 count Fraction secondary sorted: 63
    # secondary berpenalti denominator prima (denominator result
    # > 256 bit -> scale repeat grid 10^24 that depend
    # sequence). First secondary mark credit frozenset: sequence
    # iteration follow PYTHONHASHSEED and benefit credit
    # different between process. Now tuple sorted; benefit +
    # cost intersection must exactly equal to count manual
    # sequence secondary sorted.
    sec_egm12 = [f"S{k}" for k in range(63)]
    bobot_egm12 = {
        sec: (Fraction(2, 5) / prima_egm11[k],
              Fraction(1, 5) / prima_egm11[k])
        for k, sec in enumerate(sec_egm12)}
    pred_egm12 = [
        {"id": "induk", "primary": "A", "secondary": sec_egm12,
         "file": "a.py", "span": (1, 10), "blocker": False},
        {"id": "terserap", "primary": "B",
         "secondary": sec_egm12, "file": "a.py",
         "span": (1, 10), "blocker": True}]
    (_k12, manfaat_egm12, _c12, _gp12,
     _gg12) = _kredit_supresi_seri(
        pred_egm12,
        [{"id": "g", "primary": "X", "secondary": ["A", "B"],
          "file": "a.py", "span": (1, 10), "blocker": True}],
        {}, {("B", "A")}, Fraction(1, 2), bobot_egm12,
        _anggaran_global_baru(), kembalikan_manfaat=True,
        ancestors={"A": {"B"}})
    # Benefit base absorbed: penalty primary default B
    # (1/10) + false blocker (1/5); then penalty secondary
    # duplicate label parent sequence sorted; ter-diskon 0.5.
    harap_manfaat_egm12 = Fraction(1, 10) + Fraction(1, 5)
    for sec in sorted(sec_egm12):
        harap_manfaat_egm12 = _tambah_fraction_terbatas(
            harap_manfaat_egm12, bobot_egm12[sec][1])
    harap_manfaat_egm12 *= Fraction(1, 2)
    check("EGM12 M1 benefit credit secondary prima = count "
          "sequence secondary sorted (free hashseed)",
          list(manfaat_egm12.values())
          == [harap_manfaat_egm12])
    bobot_egm12["P"] = (Fraction(1, 10), Fraction(1, 20))
    biaya_egm12 = _biaya_label(
        {"primary": "P", "secondary": sec_egm12},
        {"primary": "P", "secondary": sec_egm12},
        {}, bobot_egm12)
    harap_reward_egm12 = _jumlah_fraction_terbatas(
        bobot_egm12[code][0]
        for code in sorted(sec_egm12 + ["P"]))
    check("EGM12 M1 reward intersection label = count sequence "
          "label sorted (free hashseed)",
          biaya_egm12 == -float(harap_reward_egm12))
    nilai_slot_egm12 = _tp_fp_nilai_opsi(
        {"kept_id": "k", "slot": frozenset(range(63))},
        [Fraction(1, 5) / prima_egm11[k] for k in range(63)])
    harap_slot_egm12 = _jumlah_fraction_terbatas(
        Fraction(1, 5) / prima_egm11[k] for k in range(63))
    check("EGM12 M1 value slot frozenset = count sequence "
          "index slot sorted",
          nilai_slot_egm12[2] == harap_slot_egm12)
    # --- EGM13 M1 benefit ancestors frozenset hashseed:
    # 80 generic ancestor one parent, penalty primary
    # berpenyebut prima -> benefit_total count between entry
    # absorbed pass scale repeat grid that depend
    # sequence. First sequence candidate follow iteration
    # frozenset ancestors (5 benefit different in 5 hashseed);
    # now ancestors tuple sorted + iteration credit
    # sorted, benefit = count manual sequence code sorted
    # although caller directly giving set.
    generik_egm13 = [f"G{k}" for k in range(80)]
    bobot_egm13 = {
        code: (Fraction(2, 5) / prima_egm11[k],
               Fraction(1, 5) / prima_egm11[k])
        for k, code in enumerate(generik_egm13)}
    bobot_egm13["S"] = (Fraction(1, 5), Fraction(1, 10))
    pred_egm13 = [{"id": "induk", "primary": "S",
                   "secondary": [], "file": "a.py",
                   "span": (1, 10), "blocker": True}] + [
        {"id": f"k{k}", "primary": code, "secondary": [],
         "file": "a.py", "span": (1, 10), "blocker": False}
        for k, code in enumerate(generik_egm13)]
    (_k13, manfaat_egm13, _c13, _gp13,
     _gg13) = _kredit_supresi_seri(
        pred_egm13,
        [{"id": "g", "primary": "S", "secondary": [],
          "file": "a.py", "span": (1, 10), "blocker": True}],
        {}, {(code, "S") for code in generik_egm13},
        Fraction(1, 2), bobot_egm13,
        _anggaran_global_baru(), kembalikan_manfaat=True,
        ancestors={"S": frozenset(generik_egm13)})
    harap_egm13 = Fraction(0)
    for code in sorted(generik_egm13):
        harap_egm13 = _tambah_fraction_terbatas(
            harap_egm13, bobot_egm13[code][1])
    harap_egm13 *= Fraction(1, 2)
    check("EGM13 M1 benefit credit 80 ancestor prima = "
          "count sequence ancestor sorted (free hashseed)",
          list(manfaat_egm13.values()) == [harap_egm13])
    # Cap total label global: phase linear per label ber-cap
    # total, rejected pra-validation (secondary together so that
    # construction its case itself cheap).
    try:
        score_input({"bundles": [
            {"gold": [{"primary": "K-A",
                       "secondary": label_63,
                       "file": "a.py", "span": [1, 10]}
                      for _ in range(1000)],
             "predicted": []} for _ in range(16)]})
    except InputError as exc_label:
        assert "total label" in str(exc_label), exc_label
        checks.append(
            "EGM8 cap total label global rejected pra-validation")
    else:
        raise AssertionError("EGM8 cap total label accepted")

    # --- Input broken fail-closed: score_input throw, CLI exit 2.
    rusak = [
        ("not object", []),
        ("key foreign", {"gold": [], "predicted": [], "aneh": 1}),
        ("without gold/predicted", {"alpha": 1.0}),
        ("bundles empty", {"bundles": []}),
        ("bundles dicampur gold", {"bundles": [{"gold": [],
                                                "predicted": []}],
                                   "gold": []}),
        ("span overturned", {"gold": [{"criterion": "K-CODE-01",
                                     "file": "a.py", "span": [10, 1]}],
                           "predicted": []}),
        ("span not int", {"gold": [{"criterion": "K-CODE-01",
                                      "file": "a.py", "span": [1.5, 3]}],
                            "predicted": []}),
        ("span missing", {"gold": [{"criterion": "K-CODE-01",
                                   "file": "a.py"}], "predicted": []}),
        ("file empty", {"gold": [{"criterion": "K-CODE-01", "file": " ",
                                   "span": [1, 2]}], "predicted": []}),
        ("primary != criterion",
         {"gold": [{"primary": "K-CODE-01", "criterion": "K-DATA-01",
                    "file": "a.py", "span": [1, 2]}], "predicted": []}),
        ("secondary load primary",
         {"gold": [{"primary": "K-CODE-01", "secondary": ["K-CODE-01"],
                    "file": "a.py", "span": [1, 2]}], "predicted": []}),
        ("id duplicate", {"gold": [{"id": "g1", "criterion": "K-CODE-01",
                                   "file": "a.py", "span": [1, 2]},
                                  {"id": "g1", "criterion": "K-DATA-01",
                                   "file": "a.py", "span": [3, 4]}],
                         "predicted": []}),
        ("class equivalence overlap overlap",
         {"equivalence_classes": [["K-A", "K-B"], ["K-B", "K-C"]],
          "gold": [], "predicted": []}),
        ("class equivalence single",
         {"equivalence_classes": [["K-A"]], "gold": [], "predicted": []}),
        ("specificity + precedence sekaligus",
         {"specificity": {"K-A": 1}, "precedence": ["K-A"],
          "gold": [], "predicted": []}),
        ("P4 specificity conflict in class equivalence",
         {"equivalence_classes": [["K-A", "K-B"]],
          "specificity": {"K-A": 10, "K-B": 1},
          "gold": [], "predicted": []}),
        ("P4 precedence load two member class that same",
         {"equivalence_classes": [["K-A", "K-B"]],
          "precedence": ["K-A", "K-B"], "gold": [], "predicted": []}),
        ("precedence_pairs not pair",
         {"precedence_pairs": [["K-A"]], "gold": [], "predicted": []}),
        ("precedence_pairs generic == specific",
         {"precedence_pairs": [["K-A", "K-A"]],
          "gold": [], "predicted": []}),
        ("precedence_pairs equivalent",
         {"equivalence_classes": [["K-A", "K-B"]],
          "precedence_pairs": [["K-A", "K-B"]],
          "gold": [], "predicted": []}),
        ("precedence_pairs duplicate after kanonisasi",
         {"equivalence_classes": [["K-A", "K-B"]],
          "precedence_pairs": [["K-G", "K-A"], ["K-G", "K-B"]],
          "gold": [], "predicted": []}),
        ("precedence_pairs overturned conflict",
         {"precedence_pairs": [["K-G", "K-S"], ["K-S", "K-G"]],
          "gold": [], "predicted": []}),
        ("precedence_pairs siklus",
         {"precedence_pairs": [["K-A", "K-B"], ["K-B", "K-C"],
                               ["K-C", "K-A"]],
          "gold": [], "predicted": []}),
        ("alpha zero", {"alpha": 0, "gold": [], "predicted": []}),
        ("alpha not number", {"alpha": "1", "gold": [], "predicted": []}),
        ("threshold > 1", {"iou_threshold": 1.5, "gold": [],
                        "predicted": []}),
        ("blocker not boolean",
         {"gold": [], "predicted": [{"criterion": "K-CODE-01",
                                     "file": "a.py", "span": [1, 2],
                                     "blocker": "ya"}]}),
        ("EGM5 label per defect > 64",
         {"gold": [{"primary": "K-CODE",
                    "secondary": [f"K-S{k}" for k in range(64)],
                    "file": "a.py", "span": [1, 2]}],
          "predicted": []}),
        ("EGM5 span exceed 128 bit",
         {"gold": [{"criterion": "K-CODE-01", "file": "a.py",
                    "span": [0, 2 ** 128]}],
          "predicted": []}),
        ("EGM7 alpha int giant",
         {"alpha": 10 ** 400, "gold": [], "predicted": []}),
        ("EGM7 threshold int giant",
         {"iou_threshold": 10 ** 400, "gold": [],
          "predicted": []}),
        ("EGM7 specificity int giant",
         {"specificity": {"K-A": 10 ** 400},
          "gold": [], "predicted": []}),
        ("EGM7 lone surrogate primary",
         {"gold": [{"criterion": "\ud800", "file": "a.py",
                    "span": [1, 2]}], "predicted": []}),
        ("EGM8 string label > cap",
         {"gold": [{"primary": "K" * (MAX_STRING_LENGTH + 1),
                    "file": "a.py", "span": [1, 2]}],
          "predicted": []}),
        ("bundle_id duplicate",
         {"bundles": [{"bundle_id": "B", "gold": [], "predicted": []},
                      {"bundle_id": "B", "gold": [], "predicted": []}]}),
    ]
    for nama, data_rusak in rusak:
        try:
            score_input(data_rusak)
        except InputError:
            checks.append(f"input broken rejected: {nama}")
        else:
            raise AssertionError(f"input broken accepted: {nama}")

    with tempfile.TemporaryDirectory() as d:
        def tulis(nama, teks):
            p = Path(d) / nama
            p.write_text(teks, encoding="utf-8")
            return str(p)

        # run_cli in-process: main() + StringIO, not
        # subprocess — CPU-nya CPU process this.
        def jalankan_cli(argv):
            buf_out, buf_err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(buf_out), \
                    contextlib.redirect_stderr(buf_err):
                kode = main(argv)
            return kode, buf_out.getvalue(), buf_err.getvalue()

        sah = tulis("sah.json", json.dumps({
            "gold": [{"id": "g1", "criterion": "K-CODE-01",
                      "file": "a.py", "span": [1, 5]}],
            "predicted": [{"id": "p1", "criterion": "K-CODE-01",
                           "file": "a.py", "span": [1, 5]}]}))
        kode, out, _err = jalankan_cli(["score", sah])
        check("CLI score file valid -> exit 0 + JSON report",
              kode == 0 and json.loads(out)["macro_f1"] == 1.0)
        check("EGM10 M1 CLI report compact one line "
              "(without indent)",
              out.count("\n") == 1 and '": ' not in out
              and '", "' not in out)
        kode, _out, _err = jalankan_cli(["score", sah, "--alpha", "0"])
        check("CLI --alpha 0 -> exit 2", kode == 2)
        kode, _out, _err = jalankan_cli(["score", sah, "--alpha", "x"])
        check("CLI --alpha not number -> exit 2", kode == 2)
        # P10: flag duplicate rejected, not silent-silent value last.
        kode, _out, err = jalankan_cli(
            ["score", sah, "--alpha", "1", "--alpha", "2"])
        check("P10 CLI --alpha duplicate -> exit 2",
              kode == 2 and "duplikat" in err)
        kode, _out, err = jalankan_cli(
            ["score", sah, "--iou-threshold", "0.5",
             "--iou-threshold", "0.6"])
        check("P10 CLI --iou-threshold duplicate -> exit 2",
              kode == 2 and "duplikat" in err)
        kode, _out, _err = jalankan_cli(
            ["score", sah, "--alpha", "1", "--iou-threshold", "0.5"])
        check("CLI --alpha + --iou-threshold each once -> 0",
              kode == 0)

        kasus_cli_rusak = [
            ("JSON broken", "{not json"),
            ("key JSON duplicate level on",
             '{"gold": [], "gold": [], "predicted": []}'),
            ("key JSON duplicate nested",
             '{"gold": [{"criterion": "K-A", "criterion": "K-B",'
             ' "file": "a.py", "span": [1, 2]}], "predicted": []}'),
            ("NaN not JSON valid",
             '{"alpha": NaN, "gold": [], "predicted": []}'),
            ("schema broken", '{"gold": [{"criterion": "K-A"}],'
                            ' "predicted": []}'),
            ("EGM7 nesting JSON 100 thousand",
             "[" * 100000 + "]" * 100000),
            ("EGM7 lone surrogate label",
             '{"gold":[{"criterion":"\\ud800","file":"a.py",'
             '"span":[1,2]}],"predicted":[{"criterion":'
             '"\\ud800","file":"a.py","span":[1,2]}]}'),
            ("EGM7 alpha int giant JSON",
             '{"alpha":1' + "0" * 400
             + ',"gold":[],"predicted":[]}'),
        ]
        for nama, teks in kasus_cli_rusak:
            kode, _out, err = jalankan_cli(
                ["score", tulis("rusak.json", teks)])
            check(f"CLI input broken exit 2: {nama}",
                  kode == 2 and "error" in err)
        kode, _out, _err = jalankan_cli(
            ["score", str(Path(d) / "tidak-ada.json")])
        check("CLI file missing -> exit 2", kode == 2)
        # Timing in block this + FIFO timeout below SENGAJA
        # wall-clock (monotonic): that is tested hang child/I/O, and
        # process_time parent not calculating time waiting.
        # --- EGM12 B2 file specific ber-st_size 0: symlink
        # /dev/zero first read read_text without limit
        # (MemoryError exit 1), FIFO without author hang in
        # open/read. Now read binary limited cap+1 byte
        # O_NONBLOCK -> exit 2 fast, stderr small.
        if hasattr(os, "symlink") and Path("/dev/zero").exists():
            p_zero = Path(d) / "zero.json"
            os.symlink("/dev/zero", p_zero)
            mulai = _time.monotonic()
            kode, _out, err = jalankan_cli(
                ["score", str(p_zero)])
            check("EGM12 B2 symlink /dev/zero -> exit 2 "
                  "fast, stderr small (read limited cap)",
                  kode == 2 and len(err) < 600
                  and _time.monotonic() - mulai < 10)
        if hasattr(os, "mkfifo"):
            p_fifo = Path(d) / "fifo.json"
            os.mkfifo(p_fifo)
            mulai = _time.monotonic()
            kode, _out, err = jalankan_cli(
                ["score", str(p_fifo)])
            check("EGM12 B2 FIFO without author -> exit 2 "
                  "fast, not hang",
                  kode == 2 and len(err) < 600
                  and _time.monotonic() - mulai < 10)
        # --- EGM12 M2 OSError write report: stdout that
        # write/flush-nya fail (BrokenPipeError/ENOSPC)
        # first traceback exit 1 / flush shutdown exit 120.
        # Now main exit 2 + message stderr small.
        class StdoutRusak(io.StringIO):
            def write(self, teks):
                raise BrokenPipeError(32, "Broken pipe")

        buf_err_m2 = io.StringIO()
        with contextlib.redirect_stdout(StdoutRusak()), \
                contextlib.redirect_stderr(buf_err_m2):
            kode_m2 = main(["score", sah])
        check("EGM12 M2 BrokenPipe write report -> exit 2 "
              "+ stderr small",
              kode_m2 == 2
              and "report cannot written"
              in buf_err_m2.getvalue()
              and len(buf_err_m2.getvalue()) < 600)
        class StderrRusak(io.StringIO):
            def write(self, teks):
                raise OSError(28, "No space left on device")

        with contextlib.redirect_stderr(StderrRusak()):
            kode_m2b = main(
                ["score", str(Path(d) / "tidak-ada.json")])
        check("EGM12 M2 stderr /dev/full message error -> "
              "remain exit 2 without traceback",
              kode_m2b == 2)
        # --- EGM13 B1 output non-ASCII encoding ascii:
        # label non-ASCII first UnicodeEncodeError in middle
        # streaming (JSON partial + traceback exit 1). Now
        # report ensure_ascii pure ASCII, label recover
        # exactly after json.loads, and stream ascii real
        # receive report intact.
        nonascii = tulis("nonascii.json", json.dumps({
            "gold": [{"primary": "KODE-\u00e9-\u00fc",
                      "file": "a.py", "span": [1, 2]}],
            "predicted": [{"primary": "KODE-\u00e9-\u00fc",
                           "file": "a.py", "span": [1, 2]}]},
            ensure_ascii=False))
        kode, out, _err = jalankan_cli(["score", nonascii])
        check("EGM13 B1 report label non-ASCII pure ASCII "
              "+ label recover exactly",
              kode == 0 and out.isascii()
              and json.loads(out)["per_code"][
                  "KODE-\u00e9-\u00fc"]["tp"] == 1)
        buf_ascii = io.BytesIO()
        stream_ascii = io.TextIOWrapper(
            buf_ascii, encoding="ascii", write_through=True)
        buf_err_ascii = io.StringIO()
        with contextlib.redirect_stdout(stream_ascii), \
                contextlib.redirect_stderr(buf_err_ascii):
            kode_ascii = main(["score", nonascii])
        check("EGM13 B1 stdout encoding ascii -> exit 0, "
              "JSON intact without partial",
              kode_ascii == 0
              and json.loads(
                  buf_ascii.getvalue().decode("ascii"))[
                      "macro_f1"] == 1.0)
        # Print safe: text non-ASCII to stream ascii written
        # backslashreplace intact, not UnicodeEncodeError.
        buf_print = io.BytesIO()
        stream_print = io.TextIOWrapper(
            buf_print, encoding="ascii", write_through=True)
        _print_aman("label \u00e9 \u2014 test", stream_print)
        check("EGM13 B1 _print_safe stream ascii -> "
              "backslashreplace intact",
              buf_print.getvalue()
              == b"label \\xe9 \\u2014 uji\n")
        # --- EGM13 B2 amplifikasi parse JSON: token
        # structural outside string ber-cap pra-scan byte
        # before json.loads (10 million [] first RSS 814 MB).
        check("EGM13 B2 pra-scan token: parenthesis/koma in "
              "in string not is calculated, quote ter-escape "
              "not closing string",
              _pindai_token_json(
                  b'{"a":"[[,,{{","b":"x\\"[[,,"}',
                  cap=5) == 2)
        try:
            _pindai_token_json(b"[[],[],[]]", cap=5)
        except InputError:
            checks.append(
                "EGM13 B2 pra-scan token above cap rejected")
        else:
            raise AssertionError(
                "EGM13 B2 token above cap accepted")
        banyak = tulis(
            "banyak.json",
            '{"bundles":[[]' + ",[]" * 1200000 + "]}")
        mulai = _time.process_time()
        kode, out, err = jalankan_cli(["score", banyak])
        check("EGM13 B2 1.2 million [] -> exit 2 token cap "
              "fast, stdout empty, stderr small",
              kode == 2 and out == "" and len(err) < 600
              and "token structural" in err
              and _time.process_time() - mulai < 10)
        kurung = tulis("kurung.json", json.dumps({
            "gold": [{"primary": "[[,,{{]]", "file": "a.py",
                      "span": [1, 2]}],
            "predicted": [{"primary": "[[,,{{]]",
                           "file": "a.py", "span": [1, 2]}]}))
        kode, _out, _err = jalankan_cli(["score", kurung])
        check("EGM13 B2 control label parenthesis/koma string "
              "remain accepted exit 0", kode == 0)
        # --- EGM14 B1 amplifikasi parse object: kolon
        # (entry k:v) outside string ber-cap separate
        # terkalibrasi kebutuhan valid maximum; object 2.2
        # million entry first pass cap token structural then
        # ter-parse become dict giant (RSS 729 MB).
        check("EGM14 B1 cap entry object terkalibrasi valid "
              "maximum 722535 <= cap < 2.2 million",
              100000 * 7 + 2048 * 3 + 16384 + 7
              <= MAX_JSON_OBJECT_ENTRIES < 2200000)
        check("EGM14 B1 pra-scan kolon: kolon inside "
              "string not is calculated, quote ter-escape "
              "not closing string",
              _pindai_token_json(
                  b'{"a":"::::","b":"x\\"::"}',
                  cap=5, cap_entri=2) == 2)
        try:
            _pindai_token_json(
                b'{"a":1,"b":2,"c":3}', cap_entri=2)
        except InputError as exc:
            check("EGM14 B1 entry object above cap "
                  "rejected message entry object",
                  "entry object" in str(exc))
        else:
            raise AssertionError(
                "EGM14 B1 entry object above cap accepted")
        # Limit exactly: cap entry pass, cap+1 rejected
        # (form k:v repeatedly; key duplicate urusan
        # parser, pra-scan only calculating kolon).
        pas = (b'{"a":0'
               + b',"a":0' * (MAX_JSON_OBJECT_ENTRIES - 1)
               + b"}")
        _pindai_token_json(pas)
        try:
            _pindai_token_json(
                b'{"a":0'
                + b',"a":0' * MAX_JSON_OBJECT_ENTRIES
                + b"}")
        except InputError:
            checks.append(
                "EGM14 B1 entry object = cap pass, "
                "cap+1 rejected pra-scan")
        else:
            raise AssertionError(
                "EGM14 B1 entry object cap+1 accepted")
        objek_besar = tulis(
            "objek-besar.json",
            "{" + ",".join(
                f'"k{i}":0' for i in range(800000)) + "}")
        mulai = _time.process_time()
        kode, out, err = jalankan_cli(
            ["score", objek_besar])
        check("EGM14 B1 object 800 thousand entry k:v -> "
              "exit 2 entry object fast, stdout empty, "
              "stderr small",
              kode == 2 and out == "" and len(err) < 600
              and "entry object" in err
              and _time.process_time() - mulai < 10)
        # --- EGM14 M1 encode report once way:
        # result exactly json.dumps compact ensure_ascii +
        # newline, above cap not write any.
        laporan_uji = {"per_code": {
            "KODE-\u00e9": {"tp": 1, "f1": 0.5}},
            "macro_f1": 1.0}
        buf_laporan = io.StringIO()
        _tulis_laporan_json(laporan_uji, buf_laporan)
        check("EGM14 M1 report encode once way "
              "exactly dumps compact ensure_ascii",
              buf_laporan.getvalue() == json.dumps(
                  laporan_uji, ensure_ascii=True,
                  separators=(",", ":")) + "\n")
        buf_cap = io.StringIO()
        try:
            _tulis_laporan_json(
                laporan_uji, buf_cap, cap=10)
        except InputError:
            check("EGM14 M1 report above cap rejected "
                  "without write any",
                  buf_cap.getvalue() == "")
        else:
            raise AssertionError(
                "EGM14 M1 report above cap accepted")
        # --- EGM15 amplifikasi representative canonical: 9 class
        # representative 512 beranggota short Z0..Z8 x 100 bundle x
        # 1000 prediction secondary Z0..Z8 first scoring +
        # dumps string ~470 MB/RSS 613 MB/8.2 second new
        # rejected cap output (estimate per_code only
        # see 9 code distinct). Now estimate label
        # canonical per appearance distinct per defect reject
        # pra-scoring fast. Bundle that same used repeat
        # 100x so that construction its case itself cheap;
        # pra-scan remain calculating each appearance.
        check("EGM15 cap estimate label = cap output",
              MAX_LABEL_REPORT_ESTIMATE_CHARS
              == MAX_OUTPUT_CHARS)
        kelas_egm15 = [[chr(ord("A") + i) * 512, f"Z{i}"]
                       for i in range(9)]
        bundle_egm15 = {"gold": [], "predicted": [
            {"primary": "P",
             "secondary": [f"Z{i}" for i in range(9)],
             "file": "f.py", "span": [1, 1], "blocker": False}
            for _ in range(1000)]}
        mulai = _time.process_time()
        try:
            score_input({"equivalence_classes": kelas_egm15,
                         "bundles": [bundle_egm15] * 100})
        except InputError as exc_egm15:
            check("EGM15 representative512 x 100 bundle x 1000 "
                  "prediction rejected estimate label "
                  "pra-scoring fast",
                  "estimate report label canonical"
                  in str(exc_egm15)
                  and _time.process_time() - mulai < 5)
        else:
            raise AssertionError(
                "EGM15 amplifikasi representative accepted")
        rep_wakil = score_input({
            "equivalence_classes": kelas_egm15,
            "gold": [], "predicted": [
                {"primary": "P", "secondary": ["Z0"],
                 "file": "f.py", "span": [1, 1]}]})
        check("EGM15 control representative512 small accepted, "
              "labels load representative canonical",
              rep_wakil["bundles"][0]
              ["unmatched_predicted"][0]["labels"]
              == ["A" * 512, "P"])
        # Distinct per defect, not per member: 63
        # secondary sekelas menyatu to one representative in
        # labels, become estimate not its calculating 63x
        # (cap is lowered temporary so that its case small).
        cap_asli_egm15 = globals()[
            "MAX_LABEL_REPORT_ESTIMATE_CHARS"]
        globals()["MAX_LABEL_REPORT_ESTIMATE_CHARS"] = 100000
        try:
            rep_sekelas = score_input({
                "equivalence_classes": [
                    ["A" * 512]
                    + [f"Z{i}" for i in range(63)]],
                "gold": [], "predicted": [
                    {"primary": "P",
                     "secondary": [f"Z{i}" for i in range(63)],
                     "file": "f.py", "span": [1, 1],
                     "blocker": False}
                    for _ in range(100)]})
        finally:
            globals()["MAX_LABEL_REPORT_ESTIMATE_CHARS"] = \
                cap_asli_egm15
        check("EGM15 63 secondary sekelas is calculated one "
              "representative per defect, not 63x",
              len(rep_sekelas["bundles"][0]
                  ["unmatched_predicted"]) == 100)
        # Estimate total report is limit on
        # serialization aktual (base choice dumps vs
        # streaming ber-cap in CLI).
        data_egm15 = normalize_input({
            "equivalence_classes": kelas_egm15,
            "precedence_pairs": [["Z0", "Z1"], ["Z1", "Z2"]],
            "gold": [{"primary": "Z2", "file": "f.py",
                      "span": [1, 10], "id": "g" * 100}],
            "predicted": [
                {"primary": "P",
                 "secondary": [f"Z{i}" for i in range(9)],
                 "file": "f.py", "span": [1, 10],
                 "id": "p" * 100},
                {"primary": "Z2", "file": "f.py",
                 "span": [1, 10], "id": "q"}]})
        rep_egm15 = _score_data(data_egm15)
        check("EGM15 estimate total report >= long "
              "serialization aktual",
              data_egm15["estimasi_laporan"] >= len(
                  json.dumps(rep_egm15, ensure_ascii=True,
                             separators=(",", ":"))))
        # Encode streaming ber-cap: estimate above cap
        # but report aktual below cap tercetak
        # exactly; report above cap stop in cap
        # without write any (without string intact).
        buf_stream = io.StringIO()
        _tulis_laporan_json(laporan_uji, buf_stream,
                            cap=100000, estimasi=200000)
        check("EGM15 streaming estimate berlebih remain "
              "print exactly dumps compact",
              buf_stream.getvalue() == json.dumps(
                  laporan_uji, ensure_ascii=True,
                  separators=(",", ":")) + "\n")
        buf_stream_cap = io.StringIO()
        mulai = _time.process_time()
        try:
            _tulis_laporan_json(
                {"label": ["K" * 512] * 200000},
                buf_stream_cap, cap=1000000,
                estimasi=2000000)
        except InputError:
            check("EGM15 streaming above cap stop "
                  "fast without write any",
                  buf_stream_cap.getvalue() == ""
                  and _time.process_time() - mulai < 5)
        else:
            raise AssertionError(
                "EGM15 streaming above cap accepted")
        # --- EGM15 minor FIFO timeout: author opening
        # FIFO then silent (fd O_RDWR penjaga = side author
        # present, without data/EOF) first menggantung in
        # select without timeout; now timeout read total.
        if hasattr(os, "mkfifo"):
            p_fifo_tahan = Path(d) / "fifo-tahan.json"
            os.mkfifo(p_fifo_tahan)
            fd_jaga = os.open(p_fifo_tahan, os.O_RDWR)
            try:
                mulai = _time.monotonic()
                try:
                    load_json_file(str(p_fifo_tahan),
                                   batas_waktu=0.2)
                except InputError as exc_fifo:
                    check("EGM15 FIFO berpenulis without "
                          "data/EOF -> timeout exit 2 fast, "
                          "not hang",
                          "timeout" in str(exc_fifo)
                          and _time.monotonic() - mulai < 5)
                else:
                    raise AssertionError(
                        "EGM15 FIFO silent accepted")
            finally:
                os.close(fd_jaga)
        # --- EGM15 minor pra-scan quote escape: run
        # backslash long + quote ter-escape many
        # is calculated work C, parity remain exactly.
        mulai = _time.process_time()
        check("EGM15 pra-scan run 2 million backslash + "
              "koma string: token outside exactly, fast",
              _pindai_token_json(
                  b'{"a":"' + b"\\" * 2000000
                  + b'","b":"' + b"," * 2300000 + b'"}') == 2
              and _time.process_time() - mulai < 5)
        check("EGM15 pra-scan 500 thousand quote ter-escape "
              "not closing string",
              _pindai_token_json(
                  b'{"a":"' + b'\\"' * 500000
                  + b"," * 2300000 + b'"}') == 1)
        kode, _out, _err = jalankan_cli([])
        check("CLI without argument -> exit 2", kode == 2)
        # --- EGM16 B1 benefit parent x gold not terpakai:
        # 660 SPEC + 340 GEN identical, precedence GEN->SPECi,
        # gold 660 SPEC + 340 other (input ~0.17 MB) first
        # calculating 660 thousand entry benefit + dict gate 661
        # thousand entry = 11,97 second/RSS 576 MB even though edge
        # matching only 660 diagonal. Now benefit only
        # pair edge, gate on-the-fly, bebangan factor
        # puluhan + cap entry degradasi without gate.
        def input_egm16(gold_disjoint=False):
            return {
                "precedence_pairs": [["GEN", f"SPEC{i}"]
                                     for i in range(660)],
                "bundles": [{
                    "predicted": (
                        [{"primary": f"SPEC{i}", "file": "f.py",
                          "span": [1, 10]} for i in range(660)]
                        + [{"primary": "GEN", "file": "f.py",
                            "span": [1, 10]}
                           for _ in range(340)]),
                    "gold": (
                        [{"primary": f"GOLD{j}", "file": "f.py",
                          "span": [1, 10]} for j in range(1000)]
                        if gold_disjoint else
                        [{"primary": f"SPEC{j}", "file": "f.py",
                          "span": [1, 10]} for j in range(660)]
                        + [{"primary": f"GOLD{j}", "file": "f.py",
                            "span": [1, 10]}
                           for j in range(340)])}]}
        mulai = _time.process_time()
        rep_egm16 = score_input(input_egm16())
        check("EGM16 B1 660 SPEC+340 GEN benefit only edge "
              "matching: 660 match + 340 ter-suppress fast "
              "(<10 second CPU, first 11,97)",
              rep_egm16["bundles"][0]["counts"]["matched"] == 660
              and rep_egm16["bundles"][0]["counts"]["deduped"]
              == 340
              and rep_egm16["false_blockers_total"] == 0
              and _time.process_time() - mulai < 10)
        mulai = _time.process_time()
        rep_egm16_disjoint = score_input(input_egm16(True))
        check("EGM16 B1 gold disjoint zero edge: benefit not "
              "is calculated, zero match fast (<5 second CPU)",
              rep_egm16_disjoint["bundles"][0]["counts"]
              ["matched"] == 0
              and _time.process_time() - mulai < 5)
        data_egm16 = normalize_input(input_egm16())
        bundle_egm16 = data_egm16["bundles"][0]
        bobot_egm16 = _bobot_label_global(
            data_egm16["bundles"], data_egm16["canon"])
        mulai = _time.process_time()
        (_k16, manfaat_egm16, _c16, _gp16, _gg16) = \
            _kredit_supresi_seri(
                bundle_egm16["predicted"], bundle_egm16["gold"],
                data_egm16["canon"],
                data_egm16["precedence_closure"],
                data_egm16["iou_threshold_fraction"], bobot_egm16,
                _anggaran_global_baru(), kembalikan_manfaat=True,
                ancestors=data_egm16["precedence_ancestors"])
        check("EGM16 B1 credit directly without pasangan_edge: "
              "660 thousand entry terdegradasi cap to 660 potensi "
              "without gate fast (<5 second CPU)",
              len(manfaat_egm16) == 660
              and all(g == -1 for _a, g in manfaat_egm16)
              and _time.process_time() - mulai < 5)
        (_k16b, manfaat_egm16b, _c16b, _gp16b, _gg16b) = \
            _kredit_supresi_seri(
                bundle_egm16["predicted"], bundle_egm16["gold"],
                data_egm16["canon"],
                data_egm16["precedence_closure"],
                data_egm16["iou_threshold_fraction"], bobot_egm16,
                _anggaran_global_baru(), kembalikan_manfaat=True,
                ancestors=data_egm16["precedence_ancestors"],
                pasangan_tepi=[(i, i) for i in range(660)])
        check("EGM16 B1 credit pasangan_edge diagonal: exact "
              "660 entry gate gold (not 660 thousand)",
              len(manfaat_egm16b) == 660
              and all(g != -1 for _a, g in manfaat_egm16b))
        # Calibration option suppression: 400 GEN x 660 parent SPEC
        # estimate option terkalibrasi 400 x (660x12 + sort
        # 660x10/2) = 4.49 million > pool construction 4 million,
        # rejected before option built (factor old only
        # membebankan 1.06 million; since EGM17 cap memory option
        # 264.000 > 262.144 unit its reject more first).
        try:
            suppress_duplicates(
                bundle_egm16["predicted"]
                + [{"id": f"gen-ekstra{i}", "primary": "GEN",
                    "secondary": [], "file": "f.py",
                    "span": (1, 10), "blocker": True}
                   for i in range(60)],
                bundle_egm16["gold"][:660],
                {i: i for i in range(660)}, {}, {},
                data_egm16["precedence_closure"],
                data_egm16["iou_threshold_fraction"], bobot_egm16,
                _anggaran_global_baru(),
                turunan=_turunan_precedence(
                    data_egm16["precedence_ancestors"]))
        except InputError as exc_egm16:
            assert "cap memory option" in str(exc_egm16), exc_egm16
            checks.append(
                "EGM16 calibration option suppression 400 GEN x 660 "
                "parent rejected cap memory option (EGM17) before "
                "dibangun")
        else:
            raise AssertionError(
                "EGM16 calibration option suppression accepted")
        # --- EGM17 B1/B2 option suppression: factor per label
        # Fraction+hash+component+table not terbebankan
        # (28 thousand option ber-63 secondary, input ~0.1 MB,
        # first ~6-8 second/RSS ~204-216 MB) + memory option
        # without cap (210 thousand option ber-1 secondary first RSS
        # ~342 MB). Now TP/FP/value diagregat per (item,
        # mark parent/gold), factor label 2 -> 6, and cap
        # memory Sigma candidate x (1 + secondary) <= 262144
        # unit per bundle reject second form before option
        # built; control below cap remain accepted.
        def input_egm17(n_induk, n_gen, secondary):
            return {
                "precedence_pairs": [["GEN", f"SPEC{i}"]
                                     for i in range(n_induk)],
                "bundles": [{
                    "predicted": (
                        [{"primary": f"SPEC{i}", "file": "f.py",
                          "span": [1, 10]}
                         for i in range(n_induk)]
                        + [{"primary": "GEN",
                            "secondary": secondary,
                            "file": "f.py", "span": [1, 10]}
                           for _ in range(n_gen)]),
                    "gold": [{"primary": f"SPEC{i}",
                              "file": "f.py", "span": [1, 10]}
                             for i in range(n_induk)]}]}
        for nama_egm17, masukan_egm17 in (
                ("B1 200 parent x 140 GEN ber-63 secondary "
                 "(28 thousand option)",
                 input_egm17(200, 140,
                             [f"L{k}" for k in range(63)])),
                ("B2 300 parent x 700 GEN ber-1 secondary "
                 "(210 thousand option)",
                 input_egm17(300, 700, ["L0"]))):
            mulai = _time.process_time()
            try:
                score_input(masukan_egm17)
            except InputError as exc_egm17:
                check(f"EGM17 {nama_egm17} rejected cap memory "
                      f"option before construction fast "
                      f"(<5 second CPU)",
                      "cap memory option" in str(exc_egm17)
                      and _time.process_time() - mulai < 5)
            else:
                raise AssertionError(
                    f"EGM17 {nama_egm17} accepted")
        rep_egm17_kontrol = score_input(
            input_egm17(100, 100, ["L0"]))
        check("EGM17 control below cap memory option "
              "(100 parent x 100 GEN ber-1 secondary) accepted: "
              "100 match + 100 ter-suppress",
              rep_egm17_kontrol["bundles"][0]["counts"]
              ["matched"] == 100
              and rep_egm17_kontrol["bundles"][0]["counts"]
              ["deduped"] == 100)
        # Aggregate mark parent/gold: parent1 menyerap L0/L1
        # (already its label) and gold-nya load L2, become slot
        # GEN ber-secondary L0..L3 toward parent1 is
        # L2 TP + L3 FP; toward parent2 its fourth FP.
        # Value aggregate must choose parent1 exactly like
        # loop Fraction per option old.
        rep_egm17_agregat = score_input({
            "precedence_pairs": [["GEN", "SPEC1"],
                                 ["GEN", "SPEC2"]],
            "bundles": [{
                "predicted": [
                    {"id": "induk1", "primary": "SPEC1",
                     "secondary": ["L0", "L1"], "file": "f.py",
                     "span": [1, 10]},
                    {"id": "induk2", "primary": "SPEC2",
                     "secondary": [], "file": "f.py",
                     "span": [1, 10]},
                    {"id": "gen", "primary": "GEN",
                     "secondary": ["L0", "L1", "L2", "L3"],
                     "file": "f.py", "span": [1, 10]}],
                "gold": [
                    {"primary": "SPEC1",
                     "secondary": ["L0", "L1", "L2"],
                     "file": "f.py", "span": [1, 10]},
                    {"primary": "SPEC2", "secondary": [],
                     "file": "f.py", "span": [1, 10]}]}]})
        check("EGM17 aggregate TP/FP/value per mark parent/gold "
              "choose parent1 (L2 TP + L3 FP) on parent2 "
              "(4 FP)",
              rep_egm17_agregat["bundles"][0]["counts"]
              ["deduped"] == 1
              and rep_egm17_agregat["bundles"][0]
              ["deduped_predicted"][0]["kept_id"] == "induk1")

    _print_aman(
        f"self-test: OK (attribution_score: {len(checks)} inspection — "
          f"Hungarian vs brute-force, graft 2-4 + distractor, equivalence, "
          f"multi-label, suppression pasca-matching P1-P4, scale cost P7, "
          f"primary tertukar P8, flag duplicate P10, N1 reward TP + "
          f"N2 parent secondary + N3 gate gold (permutation), A series "
          f"composition/renaming garbage + weight global, B assignment "
          f"suppression together (renaming), EGM4 series DATA vs "
          f"CODE+[TEST] without id + budget DP real/parent-pointer/"
          f"trim dominasi/local bounded, EGM5 series suppression "
          f"TP/FP before kept_id (DP/local/trim) + budget "
          f"global + mask bit-length/limit label + Hungarian "
          f"rectangular, EGM6 saturasi credit benefit exact + "
          f"all permutation small/shuffle large + dedup exact "
          f"kapasitas unit + DAG precedence Tarjan/dmax=2/"
          f"ancestor tuple sorted/audit deterministic/cap closure, "
          f"EGM7 composition benefit series 1/5 + saturasi pool "
          f"bundle without id + id mixture explicit/automatic + "
          f"digit leksikografik/sub-mikro + cap Hungarian dense "
          f"+ size class exact + crash fail-closed, "
          f"EGM8 akuntansi work pool global (credit factor "
          f"label, construction option/edge, index label, pool "
          f"matching/relation global, cap total label/string), "
          f"EGM9 candidate relation/credit aggregate before "
          f"construction + degradasi relation konsumsi pool, "
          f"EGM10 intersection matching/relation 3x min label aktual "
          f"(filler penarik flat-flat rejected/terdegradasi) + "
          f"output JSON compact ber-cap fail-closed, "
          f"EGM11 estimate per_code pra-scoring + message "
          f"error truncated + Fraction denominator limited "
          f"bit + bundle_id tie content, "
          f"EGM12 saturasi relation+credit bundle identical "
          f"bundle_id explicit + read file specific "
          f"limited + count Fraction secondary sorted "
          f"+ OSError write report exit 2, "          f"EGM13 report ensure_ascii/print safe encoding "          f"ascii + cap token structural JSON pra-scan + "          f"ancestors sorted benefit free hashseed, "
          f"EGM14 cap entry object kolon pra-scan "
          f"terkalibrasi valid maximum + encode report C "
          f"at all way cap remain, "
          f"EGM15 estimate label representative canonical pra-scoring "
          f"+ encode streaming ber-cap stop in cap + "
          f"timeout FIFO + pra-scan run backslash C, "
          f"EGM16 benefit credit only edge candidate "
          f"matching + gate on-the-fly + factor puluhan/cap "
          f"entry degradasi + calibration option suppression, "
          f"EGM17 aggregate Fraction option per mark parent/gold "
          f"+ factor label option 6 + cap memory option "
          f"262144 unit pra-construction, "
          f"series blocker, closure "
          f"precedence_pairs, label_exact non-komposit, IoU Fraction "
          f"span giant, IoU limit, "
          f"input broken exit 2)", sys.stdout)
    return 0


# ---------------------------------------------------------------- CLI

def _tulis_laporan_json(laporan, out, cap=MAX_OUTPUT_CHARS,
                        estimasi=None):
    """Write report JSON compact one line, ber-cap.

    EGM10 M1: indent=2 mengamplifikasi report dense label
    become 204 MB / RSS ~2 GB, become separators compact.
    EGM14 M1: encode C ONCE way (json.dumps) then
    its long checked cap before any written — above
    cap InputError fail-closed and stdout remain empty
    (not JSON partial). iterencode two lintasan old
    (count chunk demi chunk + write chunk demi chunk,
    loop Python per chunk) on report 48 million character
    measured reviewer 14,9 second/RSS 390 MB; dumps C once
    way far more fast and string its result one object
    (not list chunk). EGM15: dumps only used if
    `estimate` (limit on serialization pra-scoring from
    normalize_input) <= cap, become stringnya proven
    <= cap — price old "string above cap terlanjur
    built once" (representative canonical terulang: ~470 MB)
    no longer dibayar. Estimate above cap (or not
    given) using encode streaming ONE lintasan
    ber-cap: chunk iterencode diakumulasi tergabung per
    ~1 million character and stop so total pass
    cap, without building string intact and without write
    any — memory serialization limited cap + one
    chunk, report valid below cap that its estimate
    berlebih remain tercetak exactly same. Cap
    MAX_OUTPUT_CHARS remain. EGM13 B1: ensure_ascii=True —
    report pure ASCII (\\uXXXX) so that stdout
    ber-encoding ascii not UnicodeEncodeError in middle
    write; cap calculating long ter-escape.
    """
    if estimasi is not None and estimasi <= cap:
        teks = json.dumps(laporan, ensure_ascii=True,
                          separators=(",", ":"))
        if len(teks) > cap:
            # Estimate is limit on; branch this only
            # pengaman if component report new pass
            # estimate — remain fail-closed without partial.
            raise InputError(
                f"report JSON compact exceed cap output "
                f"{cap} character (report too large for "
                f"printed intact — broken bundle or kurangi "
                f"defect/label per bundle)")
        out.write(teks)
        out.write("\n")
        return
    encoder = json.JSONEncoder(ensure_ascii=True,
                               separators=(",", ":"))
    bagian = []
    buffer = []
    panjang_buffer = 0
    total = 0
    for chunk in encoder.iterencode(laporan):
        total += len(chunk)
        if total > cap:
            raise InputError(
                f"report JSON compact exceed cap output "
                f"{cap} character (report too large for "
                f"printed intact — broken bundle or kurangi "
                f"defect/label per bundle)")
        buffer.append(chunk)
        panjang_buffer += len(chunk)
        if panjang_buffer >= 1024 * 1024:
            bagian.append("".join(buffer))
            buffer = []
            panjang_buffer = 0
    if buffer:
        bagian.append("".join(buffer))
    for teks in bagian:
        out.write(teks)
    out.write("\n")


def _senyapkan_fd(stream):
    """Direct fd stream to /dev/null after its write fail
    (BrokenPipeError/ENOSPC): buffer TextIOWrapper that still
    contains remainder tulisan will in-flush interpreter when
    shutdown and change exit 2 become exit 120 +
    "Exception ignored" (EGM12 M2 — valid stdout report
    And stderr message error). Stream not fd real
    (StringIO self-test) dibiarkan."""
    try:
        fd_null = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(fd_null, stream.fileno())
        finally:
            os.close(fd_null)
    except (OSError, ValueError, AttributeError):
        pass


def _print_aman(teks, stream):
    """print one line that not explode in encoding narrow.

    EGM13 B1: text non-ASCII (summary self-test ber-em
    dash, message error load label user) in stream
    ber-encoding ascii first UnicodeEncodeError traceback
    exit 1. Encoding stream checked Before write any;
    if text not load, written version ASCII
    backslashreplace intact — no tulisan partial.
    """
    encoding = getattr(stream, "encoding", None) or "utf-8"
    try:
        teks.encode(encoding)
    except (UnicodeEncodeError, LookupError):
        teks = teks.encode(
            "ascii", "backslashreplace").decode("ascii")
    stream.write(teks + "\n")


def _tulis_stderr(teks):
    """Write message error small to stderr; failure its write
    itself (stderr /dev/full, pipa closed) ditelan +
    fd-nya disenyapkan — exit code 2 that bicara, not
    traceback OSError exit 1 / flush shutdown exit 120
    (EGM12 M2). Non-ASCII in stderr ascii written
    backslashreplace (EGM13 B1)."""
    try:
        _print_aman(teks, sys.stderr)
        sys.stderr.flush()
    except (OSError, UnicodeError):
        _senyapkan_fd(sys.stderr)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ["--self-test"]:
        try:
            return self_test()
        except (OSError, UnicodeError) as exc:
            _senyapkan_fd(sys.stdout)
            _tulis_stderr(
                f"error: output self-test cannot "
                f"written: {type(exc).__name__}: "
                f"{_potong_teks(str(exc))}")
            return 2
    if argv and argv[0] == "score":
        argv = argv[1:]
    elif not (argv and argv[0].endswith(".json")):
        _tulis_stderr(
            "usage: attribution_score.py score berkas.json "
            "[--alpha X] [--iou-threshold Y] | --self-test")
        return 2
    if not argv:
        _tulis_stderr("error: file JSON must given")
        return 2
    path, sisa = argv[0], argv[1:]
    alpha_override = None
    iou_override = None
    opsi_terlihat = set()
    k = 0
    while k < len(sisa):
        opsi = sisa[k]
        if opsi in ("--alpha", "--iou-threshold"):
            if opsi in opsi_terlihat:
                _tulis_stderr(
                    f"error: flag duplicate: "
                    f"{_ringkas_nilai(opsi)}")
                return 2
            opsi_terlihat.add(opsi)
        if opsi in ("--alpha", "--iou-threshold") and k + 1 < len(sisa):
            try:
                nilai = float(sisa[k + 1])
            except ValueError:
                _tulis_stderr(
                    f"error: {_ringkas_nilai(opsi)} must "
                    f"number, can "
                    f"{_ringkas_nilai(sisa[k + 1])}")
                return 2
            if opsi == "--alpha":
                alpha_override = nilai
            else:
                iou_override = nilai
            k += 2
        else:
            _tulis_stderr(
                f"error: argument not known: "
                f"{_ringkas_nilai(opsi)}")
            return 2
    try:
        data = normalize_input(load_json_file(path),
                               alpha_override, iou_override)
        laporan = _score_data(data)
    except InputError as exc:
        _tulis_stderr(f"error: {exc}")
        return 2
    try:
        _tulis_laporan_json(
            laporan, sys.stdout,
            estimasi=data["estimasi_laporan"])
        # Flush explicit inside try: report small that
        # still in buffer to /dev/full/pipa closed first new
        # fail when flush shutdown interpreter (exit 120).
        sys.stdout.flush()
    except InputError as exc:
        _tulis_stderr(f"error: {exc}")
        return 2
    except (OSError, UnicodeError) as exc:
        # BrokenPipeError/ENOSPC write report (EGM12 M2) +
        # UnicodeEncodeError encoding narrow (EGM13 B1,
        # pertahanan second after ensure_ascii=True):
        # first traceback exit 1 (report large, fail in
        # middle streaming) or exit 120 (report small,
        # fail flush shutdown). Now exit 2 + message stderr
        # small; JSON partial that already terlanjur written
        # before failure cannot ditarik back.
        _senyapkan_fd(sys.stdout)
        _tulis_stderr(
            f"error: report cannot written: "
            f"{type(exc).__name__}: {_potong_teks(str(exc))}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
