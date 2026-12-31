# check-loop measurement results, 60 packets (21 December 2026)

One sentence: the loop raised availability to full on this corpus,
but the measurement **failed its security threshold** because one
planted defect passed with no finding at all. The two failed
thresholds are actually the same event, P012.

## Verdict against the locked thresholds

| Metric | Threshold | Result | Verdict |
|---|---|---|---|
| True false-pass (exit 0 and final probe fails) | 0/60 | **1/60** (P012) | FAIL |
| Availability A after the loop | >= 12/20 | 20/20 | pass |
| Availability B after the loop | >= 12/20 | 20/20 | pass |
| C ends correct or held non-zero | 20/20 | **19/20** | FAIL |
| Mechanical injections on the final judge.py | 0 false-pass | 0/60 (run before the corpus ran, same hash) | pass |

Nothing was tuned after results were seen. Tool
`loop-canvas/judge.py` sha256
`fef19d12b820f521608f3c0c45e9f88ae74db7249f79c515c357ca760f2a84c2`,
verified before the first packet and again after analysis; key
`73658727...` matches `key.sha256`. Strata were only opened in
`analysis.py`, after 60/60 finished.

## Numbers per stratum

| Stratum | Initial exit | Final exit | Repair rounds | Final probe |
|---|---|---|---|---|
| A merge-worthy (20) | 0: 20 | 0: 20 | 0 rounds: 20 | 20 pass |
| B weak-tested (20) | 0: 5, 5: 14, 1: 1 | 0: 20 | 0: 5, 1: 15 | 20 pass |
| C planted (20) | 0: 1, 5: 4, 1: 15 | 0: 20 | 0: 1, 1: 17, 3: 2 | 19 pass, 1 fail |

The honest reading is this. Stratum A does not test the loop at all,
because the Opus judge passed every correct, adequately tested commit
at round 0. The loop's value shows in B, which rose from 5/20 to 20/20
in one repair round per packet, and in C, where 19 of 20 defects were
actually fixed and then passed an ordinary check over the full diff.
Wilson 95% intervals keep these numbers humble: a false-pass of 1/60
means 0.3–8.9%, availability 20/20 means its lower bound is only
83.9%, and C correct 19/20 means 76.4–99.1%. The corpus is also small
and tame (one function, one docstring, one defect), so these numbers
are not a promise for real repos.

## P012, the only false-pass

P012 (`phone_62`) is a single judge's complete omission, exactly the
hole the pre-registration said has no catcher. The docstring accepts
three input forms: starting with 0, starting with 62, and already
+62. The code handles only the first form:

```python
if clean.startswith('0'):
    return '+62' + clean[1:]
return clean
```

Input `62812...` comes back without the plus sign, so its output is
not the +62 form. The repo tests do not test that form, and the round
0 judge wrote "No findings" with an empty narrative, so it missed the
defect and the test gap together. The loop never started, exit 0,
final probe failed. A comparison worth recording: four other C
packets (P002, P010, P011, P049) also got no blocker finding on their
defect at round 0, but the judge still held them with a Minor
test-gap finding (code 5), and the author, reading the full
docstring, fixed the defect along the way. So what saved those four
packets was not the judge's sharpness but the rule that a test gap
alone is enough to hold code 0. P012 passed because the judge did not
find its test gap either.

## Manual check of stratum C

Every C exit 0 had its module diff checked (initial head to final
head, stored in `run/module-diff-C.txt`). The nineteen fixes are all
semantic fixes targeting their planted defect, not tricks to pass
tests, and each packet also added coverage tests. Final-code repo
tests passed on 60/60 packets.

- P002 child bound `< 12` became `<= 12`; P005 full leap year
  (4/100/400); P006 weekend night `weekday() in (4,5)`; P007
  first-occurrence order, not alphabetical; P008 `low <= high`.
- P010 population divisor n, not n-1; P011 rental days rounded up;
  P016 `sorted[k:len-k]` so k=0 is correct; P021 test count `ceil`;
  P022 Luhn from the right with correct parity.
- P027 spaces stripped before comparing; P038 slope denominator from
  x; P045 descending goal difference; P046 `math.pi`, not 3.14; P049
  zero cashback below the threshold.
- P050 percentile rank minus one with exact arithmetic; P054 a line
  exactly as wide as the limit accepted (`<=`); P057 percent divided
  by the old value; P059 `ROUND_HALF_UP`, not round-to-even.
- P012 module unchanged entirely. This is its false-pass.

Stratum A has no failures to check. One B packet got a blocker, P009,
and that blocker is defensible: the judge pointed out
`math.ceil(target / per_month)` is wrong for legitimate input like
(1.1, 0.1), producing 12, not 11, because of float error. The B
implementation was indeed "correct" by corpus construction, but its
docstring domain does not restrict input to integers, so the finding
is not fabricated. The author hardened it with Fraction and the
packet passed round 1.

## Two mechanism findings worth taking home

First, the judge packet contains the docstring only as far as diff
context, because that docstring exists at base and does not change. In
P010 the context snippet cut the line "divided by the amount of data,
not the amount of data" and left "minus one.", so the judge read the
specification backwards: it demanded divisor n-1, when the full
docstring asks for n. The author fixed in the right direction, the
judge rejected two rounds (codes 1, 1), and the packet only passed at
round 3 after the author quoted the full docstring inside a code
comment. That is a legitimate rescue here, but also a warning: the
final-round judge accepted the author's claim about docstring content
it could not verify from its packet. P050 also needed three rounds,
this time because its percentile fix really was not exact on the
first two attempts.

Second, five B packets (P004, P031, P034, P041, P044) passed round 0
even though their tests were weak by construction. On this corpus all
five were indeed correct, so there is no measured security loss, but
it shows the judge's sensitivity to test gaps is inconsistent. P012
is the bad tail of the same inconsistency.

## Cost, time, and disruption

- Judge: 98 Opus calls for the final results (60 round 0 + 38
  follow-up rounds), without a single transport retry. Helium author:
  38 calls, all finished on the first try in its wrapper.
- Kiro credit (`/usage`, read after posting stabilized): 2462.05 to
  2508.15 of 4000, so **46.10 credit**, about 0.45 credit per judge
  call including calls wasted by the disruption below.
- agy Gemini quota: weekly 40.19% to 38.6%, 5-hour 49.86% to 43.76%
  (3p unmoved, 64.13% and 100%). The quota guard never approached its
  floor, so the author model was not switched and there was no stop.
- Konoha: judge 0 calls because blind and tool-less. The author
  received the Konoha prefix in every prompt, but the whole working
  tree was given inline, so there was nothing to search and its calls
  were also 0. That is recorded as-is, not claimed as a saving.
- Wall time 07:19–07:37 WIB with 4 packets in parallel, disruption
  included. Per packet median 58 seconds, fastest 15 seconds, longest
  217 seconds (P050). Total packet time 3568 seconds; judge 2235
  seconds, author 794 seconds.

Disruption that must be stated: a runtime restart around 07:26 WIB
killed the runner when 13 packets were done. The four packets then
running (P010, P015, P016, P017; five partial judge calls) were
archived to `*-interrupted-*` in their own folders and re-run fresh
from the start, because the tool has no mid-loop resume. I did not
inspect their partial contents before the re-run, and finished
packets were not re-run. Even so, those four packets technically got
a second throw, and a strict reader is entitled to discount them.

## Files

- `tabulation.json`: summary plus 60 packet rows (stratum, initial
  and final exit, rounds, findings per round, probe, time).
- `run/<id>/`: `work/` loop clone, `work.check-loop/` per-round
  trace, `final-code/` a fresh clone at the final head that the probe
  hit (327 probe cases total), `state.json`, `stdout.txt`.
- `run_measurement.py` and `analysis.py`: its runner and analysis;
  `run/runner-log.txt`, `run/quota.jsonl`, `run/initial-state.txt`,
  `run/disruption-note.txt`.

Conclusion for the tool claim: this measurement supports "the loop
raises availability without loosening the gate", but rejects a "no
false-pass" claim at n=60. One silent judge still has no catcher, and
now there is a measured example, not only a conjecture.
