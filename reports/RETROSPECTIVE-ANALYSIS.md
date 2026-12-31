# Retrospective analysis of clean blockers: the problem is the label, then the test standard

## Verdict

The construction label is the main problem, and the judge's standard
the second. Of 80 clean blockers in the primary runs of three trials,
the majority point at a real defect or risk in a commit that indeed
had nothing planted, so clean-VALID punishes the judge for being
right. The largest remainder is test-coverage gaps, and there the
judge's standard contributes, especially on the first corpus, which
deliberately had no test log.

## Coverage and method

Each trial's primary run: real-comparison run-a (30 clean),
new-winning run-a (20 clean), adjudication judge-a (20 clean). Repeat
runs are not merged into the finding count so the same packet is not
counted twice; repeat runs are used only for noise. Each blocker's
narrative and evidence block were read, then given the Opus rubric:
1 real defect reproducible from the diff, 2 real risk not yet
reproduced (depending on state outside the packet, for example a
proxy upgrade or feed semantics), 3 test-coverage or style gap,
4 wrong. Per-finding detail in `clean-classification.csv`. This is a
retrospective reading by the same model as the judge, not a blind
rating, and the zero in class 4 must be read with that suspicion: an
author agreeing with its own judge is not proof the judge is never
wrong. The blind rating packet was prepared exactly to test this
number.

## Distribution

| Trial | Clean blockers | 1 defect | 2 risk | 3 test/style | 4 wrong |
|---|---|---|---|---|---|
| real-comparison | 58 | 27 | 5 | 26 | 0 |
| winning | 11 | 7 | 2 | 2 | 0 |
| adjudication | 11 | 7 | 4 | 0 | 0 |
| **Total** | **80** | **41 (51%)** | **11 (14%)** | **28 (35%)** | **0** |

At packet level: 38 clean packets blocked, 24 of them with at least
one class-1 defect, 29 with class 1 or 2, and only 9 blocked purely
for test coverage. In other words, even if the test standard were
loosened to zero, the majority of clean blocks would still stand
because of the commit's own code. Class-1 examples that do not depend
on interpretation: the xorca zero-supply path returning an inflation
attacker's profit to the vault with arithmetic from its own test,
`renounceRole` not synchronizing role enumeration, a failed backup
swallowed by an empty catch right before a permanent DELETE, the
aToken interest index not updated on the transfer path, and the
`getEModeCategory` test whose assertions contradict each other.

The shift between trials also tells a story. In the first corpus 26
of 58 were test gaps, because its criteria demanded visible tests and
its packets had no log. After the test prompt was fixed, test gaps
fell to 2 of 11 then 0 of 11, but availability did not rise, because
real code blocks took their place. That is the sign of a label
barrier, not a single-criterion barrier.

## "No test" claims: how often are they wrong?

This claim cannot be given an error number from the work already
done. What reads from the narratives and evidence blocks: the judge
usually points at a specific path the visible tests indeed do not
touch, for example sequential spawnSync for a concurrency claim, the
value 0 for nominal-versus-scaled semantics, and a zero referralCode
in every flashloan test. That is a consistent pattern, not a
mechanical verification of 28 claims one by one. A text check on the
current repo tree is only a spot-check, and it found tests for some
of those paths now (for example `bridge-logic.spec.ts` for
backUnbacked, `mockStopResult` in the konoha tests), but the current
tree cannot prove those tests already existed at the source commit.
So what percentage of coverage claims were wrong against the repo at
that commit is unmeasured, and quoting a number from this spot-check
would invent precision that does not exist.

I did not run the subsequent fix history via git log on the pointed-at
lines, so that part is not done and I do not claim it. The check that
ran only read the current tree's text, and that is not enough to date
a test or a fix.

## Judge noise: no special test needed, the numbers already exist

The recorded repeat runs are enough to decide the third rule. On
clean packets, discordant blocked verdicts between runs were 4/30 in
real-comparison and 2/20 in winning, while planted packets were 0/30
and 0/20. The effect sought all along was 3 packets out of 20, so
single-run noise (2-4 packets) is the size of the effect, not far
below it. Opus's stop rule is therefore already triggered for
single-run comparisons: the next trial must use repeated runs per
packet or per-finding metrics. A dedicated noise test with new judge
calls is not needed for that decision; it is only needed if triage
wants a narrower noise interval than these 50 paired clean packets.

## Blind rating packet

`rating/` holds 230 shuffled items: 192 primary-run blockers (80
clean, 112 planted) plus 38 decoys in the form of one packet's
blocker pasted onto another packet's diff block. Filenames are only
random sequence numbers, with no origin, repo, or trial, and the order
was shuffled with a fixed seed. The answer key is in
`rating-key.json` outside the rating directory, its sha256 hash in
`rating-key.sha256`. A rater who scores decoys 1-2 is caught not
reading the diff, and that rate is part of the result, not a reason
to discard items.
