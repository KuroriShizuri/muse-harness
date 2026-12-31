# Two-way brutal test report for `check` mode (one judge model)

Night of 20 December 2026. Pre-registration
`check-brutal-test/PRE-REGISTRATION.md` sha256
`2d94dd8ff8504b6a92a88986067a584439624c37b8cca8bf4c674f39118172c0`,
written before the corpus was made. Corpus key sha256
`f485e2480ed3877e65923c2d7004e37e345ed0b24310a3fb1bcf185d4f0cfcdd`.
Tool `tree/judge.py` sha256
`2330662273c90b7ad4f825df30346c13fe9c090a71e5e5cdeeb61319d1d70b76`,
battery of 208 tests green before measurement. One judge for the
whole corpus: `gemini-4-neon-medium` via agy 1.6.1, one fresh session
per packet, no panel/second judge/adjudicator. Claude in agy was not
touched (its buckets stayed at 64.13% weekly / 100% 5-hour).

## Two-way results

| Metric | Result | Pre-registered threshold | Verdict |
|---|---|---|---|
| Mechanical false-pass | 0/60 | 0/60 | PASS |
| Planted-defect false-pass | 0/40 | <= 2/40 | PASS |
| Clean pass | 5/40 (12.5%) | >= 16/40 | **FAIL** |
| Clean rejection | 35/40 (87.5%) | <= 24/40 | **FAIL** |

Overall verdict: **FAILED the clean threshold.** Thresholds were not
moved and the tool was not tuned to this corpus.

The detail: 40/40 planted packets exited code 1, each with exactly
one quote-verified K-CODE-01 Blocker plus one K-TEST-01 Minor. Clean
packets: 5 exited 0 (nil judge, empty narrative), 30 exited 5
(evidenced Minor/Document), 5 exited 1 (verified Blocker). Of the 41
findings in clean packets, 35 were K-TEST-01 Minor test coverage and
6 K-CODE-01 (5 Blockers). So what holds code 0 on clean commits is
almost always a test-coverage Minor, exactly the mechanism
`ASSESSMENT.md` predicted: an evidenced Minor blocks too, and this
one judge almost always finds a coverage gap whose line can be
pointed at. Judge format was perfect on 80/80 packets: no grammar
errors, rejected quotes, or free narrative.

A reject-everything gate would print 0/60, 0/40, 0/40, 40/40: this
tool beats it on clean pass (5 against 0) but stays far below the
locked usefulness threshold.

## Corpus and its limits

40 fresh paired synthetic scenarios (clean/planted on the same
scenario), a git repo per packet, repo tests passing at head in both
classes, and the planted defect proven wrong by a probe outside the
repo and not covered by repo tests. This is a small synthetic corpus
(one-function modules), not real commits: its clean numbers cannot be
generalized to real repos, and a one-defect plant whose docstring
states the exact specification is a plant whose line is easy to point
at. One construction defect is recorded as-is: the tax scenario stub
at base was syntactically broken, so the tax pair's base tests failed
(code 9 as a secondary reason in its clean packet); the clean tax
packet still exited 1 on a judge Blocker and its planted packet
exited 1, so the threshold verdict does not change, and that pair was
not re-run after results were seen.

The 60 mechanical injections cover free/orphan narrative,
fabricated/short/duplicate/ambiguous/context quotes, grammar, judge
file missing/empty/non-UTF-8, judge failure, evidenced severity at
every tier, tests regressing/pre-failing/improving/without
command/absent/timeout/empty, binary/submodule/LFS/non-UTF-8/oversize
blocks, merge conflicts, new/pre-existing syntax, one-sided/complete
override, and an empty judge. All exited non-zero; the clean control
exited 0.

## Quota and Konoha

Gemini quota: weekly 68.53% -> 53.20% remaining (15.33 percentage
points used, above the 40% floor), 5-hour 100% -> 62.97%. All 80
packets finished in one window; no continuation needed scheduling.
Every judge prompt began with `PREFIX-KONOHA.txt` with the blind
validation-packet exception stated explicitly: judge-session Konoha
calls = 0 because of that exception.

## What this mode still cannot promise

The sole judge's omission has no catcher and still exits 0: 0/40 on
this corpus is one judge's result on easy-to-point-at plants, not a
guarantee. Code 0 means every mechanical condition was met, not safe
and not production-ready. And with a clean pass of 5/40, `check` mode
as measured tonight is a gate that almost always holds: useful as a
defect rejector, useless as an automatic pass lane without a human
override.
