# Negative report on llm-judge-check: the gate that does not beat a 30-line script

> Publication note, 20 December 2026: this report was written before
> the triage trial ran, and its last section therefore still speaks
> of two remaining trials. Triage has since run and passed its three
> pre-registered thresholds (`TRIAGE-REPORT.md` in this directory).
> That changes none of the gate conclusions below, and the original
> text is deliberately unedited so the sequence can be audited. The
> mandatory-reproduction trial was not run, because the product was
> already decided not to be a gate.


Three pre-registered trials gave the same answer from different
directions, and that answer deserves publication as it stands. With a
compliant judge, the full llm-judge-check tool is equivalent to a
30-line fail-closed script for the gate decision. Only two components
proved their worth, fail-closed and quote verification, and
availability is bounded by the judge's standard, not the parser.
There is no victory claim, and the repo was not changed on this
result.

## Stop rules (Opus 5.5, locked before the next trial)

1. At most two more trials: mandatory reproduction and triage. Each
   uses thresholds written in advance; there is no third trial because
   the second result was "just short".
2. Mandatory reproduction failing to reach clean-VALID of at least
   17/20 with planted recall of at least 90% means stop chasing the
   gate. The tool is kept as an evidence checker, not a merge gate.
3. Judge noise per packet larger than the effect being sought means
   stop comparing single runs. Comparisons after that must use
   repeated runs per packet or per-finding metrics, not one verdict
   per packet.

These rules bind precisely because earlier thresholds were always
honored. A tool that only wins after its threshold is loosened has
not won.

## Three trials, one pattern

The first real comparison (60 packets, two runs) tied exactly: six
arms, including the 30-line script and config-only promptfoo, landed
at false VALID 1/30 and clean VALID 7/30 on natural output, and an
injection aggregate of 88/266 for every fail-closed gate. The second
fresh corpus (40 packets) fixed the test prompt and three clean
packets previously blocked by test gaps became VALID, then lost to
between-run variance and new code blocks: clean 12/20 against 13/20
for the old prompt plus 30 lines, threshold 17/20, McNemar p=1.0. The
third trial attacked its clean blocks directly with adjudication by
one fresh checker per blocked packet, and released zero packets out
of 24, clean staying 13/20 in all three arms, at the price of 24
extra adjudicator calls. Stressed conditions did not save the loose
parser either: UNCLEAR 39/40 against 40/40.

Ablation explains why. Over clean judge output, trusting the judge's
word produced the same decision in 72/72 cases. Fail-closed carries
almost all the protection under injected carelessness, mechanical
derivation carries one narrow class (flipped verdict), and the strict
format contract buys no safety, it charges an availability price.
Downgraded severity and complete omission are caught by nothing,
because both are perfectly shaped with correct evidence.

## The metric was wrong, and its replacement

Opus concluded the clean-VALID metric against construction labels was
aimed at the wrong target. A clean label means no defect was planted,
while the judge assesses merge-worthiness, so a real commit carrying
a latent defect or a core change without tests will be blocked
correctly and still counted a failure. The retrospective analysis
accompanying this report supports that conclusion: of 80 clean
blockers in the primary runs of three trials, 41 real defects
reproducible from the diff, 11 real risks not yet reproduced, 28 test
coverage or style gaps, and zero proven wrong from their packet. That
number is a retrospective reading by the same author, not a blind
rating, so it directs the next metric rather than proving it.

The replacement metric is twofold: blind-rated blocker precision,
with a rater who does not know a finding's origin and decoys to
measure whether the rater reads the diff, and the rate of unverified
evidence reaching the operator. On the second metric this tool does
have a measured service. On fabricated-quote injections, blocks on
false evidence were 0/27 against 27/27 for the 30-line script,
because that script cannot see the fabrication. That evidence honesty
is real value for an operator reading findings, but it is not false
VALID and must not be sold as such.

## Claims that survive, and those that do not

What survives is narrow and defensible: fail-closed plus verdict
derivation from findings is measurable protection, and 30 lines
already buy it; quote verification buys evidence honesty, not a
safety number; one-sided redundancy buys protection against one run's
omission at the price of twice the judge calls. What does not survive
is the claim that a parser, prompt, or same-model adjudicator raises
clean availability above judge noise.

The limits do not change. This tool is not a production security
gate. VALID means the judge reported no blocker in a well-formed
response with correct evidence, not that the change is safe. One
judge model, one-change plants in diffs whose tests still describe
correct behavior, n=20-30 per class, and wide Wilson intervals are
reminders of how little one run proves. Zero discordant pairs is not
proof of equivalence; it only means the arms are indistinguishable at
this n, and the practical threshold still was not met.

## What next, and when to stop

Two trials remain under the rules above. Triage uses the prepared
blind rating packet (230 items: all primary-run blockers plus
decoys), and mandatory reproduction demands a blocker accompanied by a
breaking input that is actually run. If mandatory reproduction does
not reach 17/20 clean with 90% planted recall, the gate chase stops
and this report becomes its final result, not a draft waiting for a
victory.
