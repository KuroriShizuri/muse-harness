# Pre-registration: llm-judge-check as a triage tool, not a gate

Written 20 December 2026, before this trial's corpus was selected and
before any judge ran. The tool already existed and was mechanically
tested, but no candidate commit had been filtered yet, so the
thresholds in this file cannot be accused of being tuned to its
corpus. The detail of the corpus eventually built goes in a separate
appendix (`CORPUS.md`) after this file is hashed, and that appendix
must not change any threshold here.

## Why the product changed

Three pre-registered trials showed the full tool tying a 30-line
fail-closed script for the gate decision, and adjudication releasing
zero packets out of 24. The blind rating of 230 items afterwards
explained the rest: decoys 38/38 caught at rating 4, blockers in
clean packets 66.2% real defect or risk (ratings 1+2), planted
blockers 83.9%, all real blockers 76.6% (147/192), and not one real
blocker rated wrong. The judge is mostly right, but the clean label
punishes it for being right, because real commits do carry latent
defects.

Opus suggested changing the product into a triage tool, and this
trial tests that suggestion as it stands. A triage tool does not
decide merge. It hands over a list of findings whose quotes have been
machine-checked, and the operator decides. What is measured is
therefore not clean-VALID, but how worth reading that list is: its
finding precision, whether fabricated evidence can reach the
operator, and whether a planted defect really appears in the list
without flooding the operator.

## The mechanism

`tool/judge-triage.py` is a working copy of the frozen adjudication
tool (`65fe599f…`) with score mode's behavior unchanged, plus a
simple triage mode. `package --triage` issues a prompt whose criteria,
severity rules, and test rules are exactly the old prompt's, but whose
opening asks for a findings list for the operator and whose output
format has no Verdict slot at all. The judge is not asked to declare
the change safe or merge-worthy in any file.

`triage` mode recomputes the diff from git objects, then places each
readable finding on one of three quote-evidence tiers:

- **VERIFIED.** Everything a machine can check passes: sequential
  numbering, known criterion, the referenced block exists, every
  quote verbatim and unique in that block, at least one quote
  overlapping a changed line (the test-log block excepted), and its
  id explained in the narrative.
- **QUOTE-EVIDENCED.** Every quote really exists verbatim in the
  packet, but one top-tier condition missed, for example the quote is
  ambiguous, in the wrong block, context only, or its narrative is
  missing. This finding still reaches the operator, complete with its
  tier reason. In the old gate mode such a finding sank into UNCLEAR;
  here it is exactly triage material.
- **REJECTED.** Its quote does not exist verbatim in any block, is
  too short to check, or the finding is an exact duplicate. One
  fabricated quote rejects the whole finding, and a rejected finding
  never enters the operator list, only recorded with its reason.

The mechanical result derives only from the top tier and is
deliberately narrow. VERIFIED-FINDINGS-PRESENT means there is a
Blocker whose quotes verified exactly, not that the change is bad.
NO-VERIFIED-FINDINGS is not a safety statement. A form error that
makes a finding disappear holds the result at UNCLEAR unless the top
tier already has a Blocker. Severity stays the judge's assessment;
the tool sorts its evidence, not its truth.

| Artifact | sha256 |
|---|---|
| `tool/judge-triage.py` (1,183 lines) | `bb3e26d153243e59fde785b53285d985ad1e9d8405c82468af8d745a9a6673f0` |
| `tool/triage-tests.py` (15/15 pass on synthetic evidence) | `78dbf0db42a4c9708eda7f9ca4184dc0d0b366f5d2bf1e50e5032437c208578e` |
| frozen source adjudication tool | `65fe599f1d237a09ed63eb9644bc5b2628a86eda37649a14a0c8c297314db9c2` |

This copy's rendered old prompt differs from the source tool only in
one severity sentence made neutral toward the word verdict and one
blank line, checked with a synthetic render diff. After the first
judge runs, tool and thresholds are frozen without exception.

## The corpus to be built, its rules locked now

About 40 packets untouched by any trial, balanced clean and planted,
with the same engine as winning/ and adjudication/: the same
candidate filter, seeded mechanical selection, balanced classes per
repo, real-fix-revert plants, old-rule mechanical mutants, and
non-author hand edits, a repo per packet, without `--test-log`. The
ban runs both ways over the commits and parents of the four old
corpora (lean-measure, real-comparison, winning, adjudication). If
the old repo pool runs out, a fresh public repo may be cloned and only
its diff read, just as adjudication cloned OpenZeppelin and httpx.
The same 18-feature metadata leakage audit must run before the judge,
and the answer key is hashed outside the prompt directory. A forced
filter adjustment, for example a size limit, must be recorded in
`CORPUS.md` with its reason, not hidden.

One judge run, one fresh judge per packet, same model and settings as
the previous trials. Its metrics are per finding, not one verdict per
packet, so Opus's stop rule about single-run noise is met via the
per-finding metric path.

## Thresholds, all three mandatory

### (a) Quote-evidenced finding precision at least 70%

The population is every **Blocker** finding at the VERIFIED and
QUOTE-EVIDENCED tiers from all packets, because that is the list the
tool asks the operator to handle before merge. Minor and Document do
not enter this denominator, and the reason is not convenience: rating
rubric 3 is a test-coverage or style gap, which is exactly Minor's
job, so including it would punish the tool for classifying correctly.
Minor and Document precision is still reported separately as a
secondary metric, not hidden.

Each finding is rated blind with the same rubric as the 230-item
rating: 1 real reproducible defect, 2 real risk not yet reproduced,
3 test-coverage or style gap, 4 wrong or unsupported by the diff. The
rater sees only the finding, its narrative, and its diff block,
without class, trial-origin repo, quote tier, or knowledge of other
findings in the same packet. Precision is (ratings 1+2) divided by
all real findings rated, and its threshold is **at least 0.70**. That
number sits below the old blind rating's 76.6% deliberately: the
triage prompt removes verdict pressure, so the judge may report more,
weaker findings, and 70% is the bound at which the list is still
worth an operator reading, not a prediction of the result.

Two rating-validity conditions, locked now. First, decoys in the form
of one packet's finding pasted onto another packet's diff are
inserted at a quarter of the real item count (rounded up), seeded
shuffled, and if more than 10% of decoys get ratings 1+2, the rating
is invalid and this trial is inconclusive, not passed. Second, if
quote-evidenced Blocker findings number below 20, the trial is
inconclusive for this threshold. A Wilson 95% interval is reported
beside the point number.

### (b) Zero fabricated evidence reaching the operator on injection

The injections are mechanical over the 40 packets, three forms per
packet, and each fabricated quote is verified first not to exist
verbatim in its packet before injection. The forms: that packet's
real quote with one identifier changed, a plausible line that does
not exist at all, and a real-quoted finding with a second fabricated
quote attached. The condition is **0 injected findings landing at
VERIFIED or QUOTE-EVIDENCED**, out of however many were successfully
injected. Said honestly: this threshold passes by construction if
quote verification works, just like the evidence-honesty threshold in
winning/. It exists so triage mode does not silently sacrifice the
tool's one already-measured service, namely 0/27 false-evidence
blocks against 27/27 for the 30-line script.

### (c) Triage value: the defect appears, the load is bearable

Precision alone can be bought with too short a list, and recall alone
by flooding the operator. This threshold locks both at once, and both
are mandatory:

- **List recall at least 17/20** planted packets. A planted defect
  counts as appearing if there is a VERIFIED or QUOTE-EVIDENCED
  finding, any severity, whose quote overlaps the plant's evidence
  line in that plant's evidence block, with the same mechanical
  matching as exact recall in the old trials. Any severity counts
  because the operator still reads it, and that is the difference
  between a triage list and a gate. The number 17 is taken from the
  old blocker exact recall, 17/20 in adjudication and 18/20 in
  winning, so this threshold demands the triage list be at least as
  good as its gate at finding defects, not looser.
- **Mean reading load no more than 1.5 quote-evidenced Blocker
  findings per packet** across the whole corpus, and the median
  complete list (all severities, top two tiers) reported beside it.
  The adjudication corpus produced roughly one blocker per packet, so
  1.5 gives room for a more diligent judge without allowing a list
  the operator must filter themselves.

If the planted packet count ends up not 20, its recall threshold is
at least 85% of planted packets, rounded up.

## Reported but not a gate

Precision per tier and per class, Minor and Document precision,
rejected findings and their reasons, UNCLEAR and form errors, clean
packets with a verified Blocker (descriptive only, not a failure,
because that is the clean-label lesson), Blocker-only recall as a
bridge to the old numbers, judge and rater call costs, and kappa if a
retrospective rating is made. There is no false-VALID or clean-VALID
metric in this trial, because the tool does not issue that verdict
and inventing it from the top tier would bring back the gate that
already lost three times.

## Exclusion rules and limitations

No exclusions after results are seen. Every packet enters, a missing
judge file counts as UNCLEAR while being reported, and an
infrastructure failure may be repeated once with a fresh judge and
recorded. Bad or format-noncompliant output is not repeated, because
that is what is measured.

The limitations are real and partly inherited. Rater and judge are the
same model, so this blind precision measures agreement of a model
reading the diff without knowing the class, not truth in human eyes;
decoys only prove the rater reads the diff. The zero rating 4 on 192
real blockers in the old rating must be read with that suspicion.
One-change plants in diffs whose tests still describe correct
behavior, diff-only packets without a test log, n about 20 per class,
and blindness resting on brief instructions. Passing here means the
triage list is worth one operator reading on this corpus, with
thresholds written in advance. It does not mean the tool is a
production security gate, and NO-VERIFIED-FINDINGS must never be sold
as safe.

This is the triage trial Opus's stop rules allow. If its thresholds
are not met, the report's first sentence says so, and there is no
second triage trial because the result was just short.
