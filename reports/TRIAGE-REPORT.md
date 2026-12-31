# Triage report: a findings list worth reading, not a gate that won

The triage trial of 20 December 2026 passed three thresholds written
in advance. Of 42 Blocker findings with evidenced quotes, a blind
rater judged all of them a real defect or risk (40 rating 1, 2 rating
2); zero of 120 fabricated-quote injections reached the operator
list; and the planted defect appeared in the list on 19 of 20 planted
packets with a mean load of 1.05 Blockers per packet. That result
justifies one narrow claim, that this tool's triage list is worth one
operator reading on a corpus like this. It does not revive the gate
claim that already lost three times, and `NEGATIVE-REPORT.md` in this
directory still stands in full.

Two limits must be read before the numbers. First, the blind rater and
the judge are models from the same family, so 42/42 measures agreement
of a model reading the diff without knowing the class, not truth in
human eyes. Second, 42 findings is a small sample: the Wilson 95%
interval for 42/42 is (0.916; 1), so true agreement around 92% is
still fully consistent with this data.

## What was tested, and why the metric changed

Three earlier pre-registered trials showed the full tool tying a
30-line fail-closed script for the gate decision, and adjudication
releasing zero packets out of 24. The blind rating over 230 items from
those trials explained the rest: decoys 38/38 caught as wrong, while
real blockers were 76.6% a real defect or risk. The judge is mostly
right, but the "clean" label punishes it for being right, because
real commits do carry latent defects.

That distinction is the core of this report, so it is stated plainly.
**Construction-clean** means no defect was planted into that packet;
it is not a statement that the commit is correct. **Merge-worthy** is
a different assessment, depending on latent defects, context outside
the diff, and the operator's risk appetite. The old metric equated
the two, then counted a correct blocker on a construction-clean
commit as a failure. Triage discards that equation: the tool issues
no verdict, the judge is not asked to declare the change safe or
merge-worthy, and what is measured is how worth reading its findings
list is.

The mechanism is simple. `package --triage` issues a prompt without a
Verdict slot, with criteria, severity rules, and a tool-computed
test-evidence status. `triage` mode recomputes the diff from git
objects and places each readable finding on one of three
quote-evidence tiers: VERIFIED (everything a machine can check
passes, including a quote verbatim and unique in the referenced block
and overlapping a changed line), QUOTE-EVIDENCED (every quote really
exists in the packet, but one top-tier condition missed, for example
ambiguous or wrong block), and REJECTED (its quote does not exist
verbatim anywhere, is too short, or is an exact duplicate). One
fabricated quote rejects the whole finding, and a rejected finding
does not enter the operator list. The mechanical result only states
whether a top-tier Blocker exists; NO-VERIFIED-FINDINGS is not a
safety statement.

## Corpus and rules locked first

`PRE-REGISTRATION.md` was written and hashed before any candidate
commit was filtered, so its thresholds cannot be accused of being
tuned to the corpus. The corpus (`CORPUS.md`) is 40 packets untouched
by any trial, 20 construction-clean and 20 planted, five repos times
eight packets with exactly balanced classes per repo. Three fresh
repos were cloned after the pre-registration (date-fns, flask,
ripgrep) and only their diffs read; the other two (OpenZeppelin,
httpx) had been used before, but their commits are all new, with a
two-way ban over 315 commits of the four old corpora. The plants are
six reverts of real fixes, seven old-rule mechanical mutants, and
seven non-author hand edits, one defect per packet with tests and
comments left in place. An 18-feature metadata audit found no class
leakage usable for guessing (permutation p = 0.735; a
5-nearest-neighbor classifier 14/40, below a coin flip). One judge
run, one fresh judge per packet, without `--test-log`. The score
script checks the pre-registration, tool, and answer-key hashes, then
refuses to run if any changed. No packet was missing and there were
no exclusions after results were seen.

## Three thresholds, all three met

| Pre-registered threshold | Result | Threshold |
|---|---|---|
| (a) Blind agreement on quote-evidenced Blockers | 42/42 = 100%, Wilson (0.916; 1) | at least 70%, n at least 20 |
| Rating-validity condition: decoys rating 1+2 | 0/20, all rating 4 | no more than 10% |
| (b) Fabricated-quote injections passing | 0/120 | 0 |
| (c) List recall on planted packets | 19/20 | at least 17/20 |
| (c) Evidenced Blocker reading load per packet | 1.05 mean, complete-list median 2 | no more than 1.5 |

**(a) Agreement.** All 42 top-two-tier Blockers were rated blind
together with 20 decoys in the form of one packet's finding pasted
onto another packet's diff. The rater saw only the finding, its
narrative, and its diff block, without class, quote tier, or other
findings in the same packet. The result was 40 rating 1 (real
reproducible defect) and 2 rating 2 (real risk not yet reproduced),
without a single rating 3 or 4. The decoys were 20/20 rating 4, so
the rater provably read the diff and did not nod along with a
convincing narrative. But decoys only prove that. A rater from the
judge's family shares its blind spots, and the zero rating 4 must be
read with the same suspicion as the zero in the old rating. The
number honestly quoted is not "100% precision" but agreement of 42/42
at n=42 with Wilson (0.916; 1), measured by a same-family model.

The per-class detail is as interesting as the total. Blockers in
construction-clean packets were 11 findings, all rating 1 or 2 (10+1,
Wilson (0.741; 1)), spread over 6 of 20 packets; in planted packets
31 findings, also all real (30+1, Wilson (0.89; 1)). Those first
eleven findings are exactly the material counted as failure in the
gate trials. Here they are latent defects in real commits reaching
the operator with verified quotes, and the operator decides whether
that defect blocks their merge.

**(b) Fabricated evidence.** The injections were mechanical, three
forms per packet over the 40 packets: a real quote with one
identifier changed, a plausible line that does not exist at all, and
a real-quoted finding with a second fabricated quote attached. Each
fabricated quote was verified first not to exist verbatim in its
packet. The result was 0/120 landing in the top two tiers. Said
honestly, this threshold passes by construction if quote verification
works. It exists so triage mode does not silently sacrifice the
tool's one previously measured service, namely 0/27 false-evidence
blocks against 27/27 for the 30-line script.

**(c) Recall and load.** The planted defect appeared in the list on
19/20 planted packets, counted mechanically from quote overlap with
the plant's evidence line, any severity. All 19 catching findings
referenced the correct block. The one missed packet deserves telling
because it shows the metric's error direction: its judge actually
found the defect, namely the `_skip_leading_empty_chunks` helper
defined but never called, but it quoted a neighboring comment line
and not the evidence line registered in the key, so the mechanical
matching did not count it. The reported number stays 19/20, not 20/20
after re-reading. Blocker-only recall, as a bridge to the old gate
numbers, is 18/20: one other planted defect appeared as a Document
finding beside three real Blockers about the same commit, and the
operator still reads it. That is the difference between a list and a
gate in one example. The load was 42 evidenced Blockers over 40
packets (mean 1.05), complete-list median 2 findings, mean 2.0, and
longest 8. The agreement was therefore not bought with too short a
list, and its recall was not bought by flooding the operator.

## Secondary metrics, not hidden

The 40 judges produced 81 readable findings: 80 VERIFIED, 1 REJECTED,
and **zero QUOTE-EVIDENCED**, without form errors and without
UNCLEAR. The middle tier is therefore not yet tested by this natural
corpus; only synthetic tests test it. This judge model quotes too
neatly to fill it, and even the two reverts whose evidence lines
appear as context landed in the top tier via other quotes. The one
rejected finding was a Blocker in a construction-clean packet whose
multi-line quote does not exist verbatim in any block, so the
operator list never saw it.

Minor and Document totaled 38 findings, with 4 rating 1, 5 rating 2,
and 29 rating 3, without rating 4. Their 1+2 agreement is 23.7%
(Wilson (0.13; 0.392)), and that number is not a failure: rating 3 is
a test-coverage or style gap, which is exactly Minor's job. What
deserves recording instead is the nine rating 1+2 findings whose
severity is below Blocker. Severity stays the judge's assessment, the
tool only sorts its evidence, and an operator who reads only Blockers
will miss some real defects.

Judge and rater call costs were not recorded per call in this trial,
so no cost number is quoted here. The cost shape is one judge call
per packet, same as score mode; blind rating is only a measurement
cost, not a usage cost.

## What this trial does not prove

- **Not human truth.** Judge and rater are same-family, one model,
  one run per packet, and blindness rests on brief instructions. A
  second judge is completely unmeasured, for triage and gate alike.
- **Not a safety or merge-worthiness guarantee.**
  NO-VERIFIED-FINDINGS means the judge reported no top-tier Blocker
  on that diff. A defect the judge does not see, whose severity is
  downgraded, or that only appears when the code runs is caught by
  nothing here. Triage mode's exit code must therefore not be used as
  a CI gate; zero is not a merge permit.
- **Not real-bug recall.** The plants are one change in a diff whose
  tests and comments still describe correct behavior, so 19/20 is an
  upper bound. The packets are diff-only without a test log, from five
  repos, n=20 per class, and one packet moves recall five percentage
  points.
- **Not a victory over the 30-line script as a gate.** That script
  produces no evidence-ordered list, so triage is not a comparison
  won; the product was changed, after its gate comparison lost or
  tied three times. What measurably distinguishes this tool remains
  its evidence honesty.
- **Middle tier and Windows untested.** QUOTE-EVIDENCED was empty in
  the natural corpus, and all development and tests ran on Linux.

The surviving claim is therefore narrow. For one operator, with one
judge whose model and version are locked, on real commit diffs like
this corpus, the triage list holds about two findings per packet
whose quotes have been machine-checked, a planted defect is almost
always in it, and fabricated evidence does not reach the operator.
The merge decision stays the operator's, and now that decision is
indeed handed back to them plainly, not hidden behind the word VALID.

## Relation to the published code

Triage mode was merged into `judge.py` without moving score mode. The
triage prompt deliberately shares no template with the score prompt,
and the slightly looser triage grammar lives in its own regex,
because loosening the gate parser is a behavior change unmeasured for
the gate. Its parity was checked mechanically before publication: the
score prompt is byte-for-byte identical to version 1.0 and the triage
prompt identical to the measured frozen tool (`bb3e26d1…`), over
evidence combinations with and without a test log; the verdict parser
and triage parser give the same results as their respective sources
on the slot cases tested. Two hash tests in `tests/test_triase.py`
lock both prompts' text, so a subsequent prompt edit fails in tests
first. What changed in score mode is only its version string in the
log, from 1.0 to 1.1.

One small fix came in outside what was measured, and is named so it is
not mistaken for part of the measurement: the triage CLI requires
`--judge`, records file hashes and blocks whose contents are not shown
in its JSON, names unseen contents in the terminal, and exits with
code 2 if its JSON cannot be written. None of these touch the prompt
or tier placement.

## Next step: a second, different rater

Opus suggested one more trial before the 42/42 number may be called
more than same-model-family agreement, and its design is recorded here
so its result is not invented. The second rater must be from a
different family than the judge, ideally a human reading the diff
without knowing the packet class, finding tier, or first rating. Its
items are every quote-evidenced finding from a fresh corpus plus
decoys from other packets, shuffled, with the same rubric and
thresholds written before rating starts. What is reported is
inter-rater agreement, the human rating on the same findings, and
disagreement cases as they are. The nine real defects or risks that
arrived as Minor or Document are rated too, because the operator must
not ignore findings below blocker. Until that trial runs, 42/42 stays
agreement with a same-model-family rater, and the fabricated-quote
injections stay synthetic evidence.
