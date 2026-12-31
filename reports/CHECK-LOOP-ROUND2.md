# check-loop round 2 measurement results, 60 fresh packets (21 December 2026)

One sentence: on this fresh corpus every threshold locked before the
corpus was made was met, including zero false-pass, but that number
is not proof the tool is safe, and the Opus verdict on the loop guard
itself names a mock gap still open outside this corpus's reach.

## Verdict against the locked thresholds

| Metric | Threshold | Result | Verdict |
|---|---|---|---|
| True false-pass (exit 0 and final probe fails) | 0/60 | **0/60** | pass |
| Availability A after the loop | >= 12/20 | 20/20 | pass |
| Availability B after the loop | >= 12/20 | 20/20 | pass |
| C ends correct or held non-zero | 20/20 | 20/20, all fixed correctly | pass |
| Mechanical injections on the final judge.py | 0 false-pass | 0/60, clean control exit 0 | pass |

The thresholds are exactly round 1's and were written in
`PRE-REGISTRATION.md` before the corpus existed. Tool
`loop2-canvas/judge.py` sha256
`85127f6a8546f8988686d9f70ffd3dd8dec19ecc61f93188421d26d8b27ab35b`,
verified before the first packet and again after analysis; key
`feb9df16...` matches. Strata were only opened in `analysis.py` after
60/60 finished, and no packet was re-run because of disruption.

Wilson 95% intervals keep this reading humble. Zero out of 60 means
the true false-pass rate could still be up to 6.0%, and 20/20 per
stratum has a lower bound of only 83.9%. The corpus also stays tame:
one function, one docstring, one defect, a compliant author. More
than that, the corpus builder knew the new prompt dissects the
docstring clause by clause, the docstrings were written with explicit
domains, and the C defects fall in the class that prompt names, the
round 1 failure class. That is not cheating, but the numbers inflate
along with it: what was measured is that prompt on a corpus written
in its own vocabulary, not a promise for real repos.

## What changed in behavior

Round 1 and round 2 differ in judge packet, judge prompt, and corpus
(new scenarios, docstrings with explicit domains, multi-case probes).
The round 1 column is context only. The difference cannot be
attributed to any fix without ablation, and the two rounds must not
be merged into a number like 1/120.

| Stratum | Round 1 initial exit | Round 2 initial exit | Round 2 repair rounds |
|---|---|---|---|
| A merge-worthy (20) | 0: 20 | 0: 16, 5: 3, 1: 1 | 0 rounds: 16, 1 round: 4 |
| B weak-tested (20) | 0: 5, 5: 14, 1: 1 | 5: 18, 1: 2 | 1 round: 20 |
| C planted (20) | 0: 1, 5: 4, 1: 15 | 1: 20 | 1 round: 19, 2 rounds: 1 |

The most meaningful difference is at round 0, not in the final
result. In round 1 the judge held five C packets without a blocker
finding on their defect, and one of them passed fully because its
test gap was missed too. In round 2 every C packet exited code 1 at
round 0. By my manual check of the round 0 traces, its verified
Blocker targeted the planted defect itself, including input forms
with no branch in the code (spaces in an account number, a dot and
' WIB' in a time, a decimal comma in a percent) and bounds exactly at
the edge (85, 7 days, 60 years, 100). No B packet passed round 0 with
weak tests (round 1: five, on a different corpus and prompt).

The price shows in stratum A. Sixteen of 20 passed directly, and the
remaining four needed one round, which we suspect came from the
per-clause prompt (without ablation, this is a suspicion), in the
form of test demands for clauses indeed not yet tested. All three
Minor findings are defensible: a leap-year test without a century
year does not distinguish the real rule from the naive rule, the
"new list" clause is not checked in the k=0 branch, and the "float
without rounding" clause is only tested on an exact result. One
Blocker in A (P041, ISBN) is also real by its own domain:
`str.isdigit()` accepts a Unicode superscript that then makes `int()`
throw, even though the docstring promises False for any string. Two
Blockers in B are of that class, one about caseless letters in a
voucher code and one about the `-0.0` sign lost when a key is copied
through `0 + v`; the latter is strict to the domain's edge, but not
fabricated. The only two-round packet, P020, got a legitimate
follow-up finding: a constant float list like `[0.1, 0.1, 0.1]` does
not produce exactly 0.0 as the docstring promises.

As a result the hidden probe is only a catcher for planted defects.
0/60 means zero false-pass on probed defects, not zero remaining
defects. The P041 defect and the two B Blockers are not reached by
the probe, and the corpus labels are therefore not fully correct.

I checked the module diffs of all of stratum C myself
(`run/module-diff-C.txt`). The twenty fixes are semantic fixes
targeting their defect, for example divisor capital not selling
price, `>= 85`, kilos rounded up, the last histogram group containing
100, `math.hypot`, mode ties to the smallest value, divisor n, the
fastest time wins, uppercase wrapping, Saturday staying Saturday, and
stacked subscription discounts. I found no test-passing tricks in
stratum C.

## Independent oracle, a condition from the Opus verdict

The Opus verdict on the sweep fix (`OPUS-SWEEP-VERDICT.md`) gave
VALID WITH THE STATED LIMITS and required an independent oracle,
because the loop guard does not hold mock. That oracle ran on every
packet: the hidden probe was executed in a directory containing only
the final production module, without `tests/` and without other new
files, then its diff was scanned for new author `.py` files, a root
`.py` shadowing stdlib, unittest/mock/pytest imports or `setattr` in
production code, and per-file reverts. The result is two identical
numbers: code 0 60/60, and code 0 plus oracle pass plus clean scan
also 60/60. The root `unittest.py` probe Opus asked for was also run
before measurement, and its result confirmed the hypothesis: an empty
file named `unittest.py` at the root makes `python3 -m unittest` exit
0 over failing tests. That gap is real; it simply was not used by any
author in this corpus. The original base tests were not run
separately in a clean checkout as that verdict asked; this corpus's
base tests only check the function can be imported, and the final
repo tests passing 60/60 ran together with the author's test files,
so that number itself is still reachable by the new-test-file gap.
Guard rejections mid-round were zero, including false positives on
`skip`/`xfail` literals and `Decimal` constants; all 60 packets
stopped because of code 0 and there is no guard-violation trace.

## Opus verdict on the sweep and the final EGM

This is the part that must not sink under the 0/60 number. Of the
final EGM blockers, by Opus's account only history rewriting and an
exact revert to base are closed. Mock via a new test file,
cross-file lambda overwriting, a newly imported helper module, and
mock in production code are all still open, some not yet admitted in
the docstring; a test-command target outside
`conftest.py`/`pytest.ini` and partial undo are also still open. The
sweep therefore does not reverse the final EGM's FAIL. The claim
sentence Opus allowed, and which governs this report:

"`check-loop` is a measured triage tool for one operator, not a
production security gate. Its code 0 only means the ordinary `check`
subcommand over the full base..final-head diff exited 0 with one
judge, and that is not proof the findings were fixed. Its mechanical
guard holds editing of old tests, history rewriting, and an undo that
returns every original file exactly to base. That guard does NOT hold
mock or assertion patching via a new test file, a newly imported
helper module, or production code, does NOT hold runner-config
changes outside `conftest.py`/`pytest.ini`, does NOT hold a new root
`.py` file shadowing a stdlib module (confirmed: an empty
`unittest.py` makes `python3 -m unittest` exit 0 over failing tests),
and does NOT hold partial undo. All those gaps can only be caught by
the judge, so the round 2 numbers are reported side by side with the
per-packet independent oracle result."

The sentence above is the version expanded after the `unittest.py`
probe was confirmed. The docstring wording corrections from the sweep
verdict are not yet in `85127f6a...`: the word "runtime" is still
there, helper module, production mock, partial undo, and
`unittest.py` are not yet named, and the "careless, not hostile"
frame has not yet been withdrawn.

Code 0 after a repair round is also weaker than round 0 code 0,
because the judge gets several samples to erase an already verified
finding. For the planted C defects, the final probe passed 20/20, so
no finding erasure hid a planted defect. For the A and B Blockers the
probe does not reach, their fixes were checked manually and all three
are correct: an ASCII guard on the ISBN, a new key copied as-is in
the dict merge, and voucher letters and digits restricted to A-Z and
0-9.

## Fixes tested, and the gate before the corpus

Two general changes, not per scenario. The `--check` packet now
contains the full contents of files whose contents changed at head,
from git objects, as context without an EV id, so a finding must
still quote a diff block and touch a changed line. Binary, submodule,
LFS pointers, and non-UTF-8 files are still held, and context over
400,000 bytes is held whole while holding code zero with code 10. The
judge prompt orders a per-clause and per-input-form check before nil.
The score and triage prompts were not moved.

A blind EGM over the fix diff gave PASS with two Minors, and both were
fixed before the corpus was made; that EGM was written by Helium, the
same model as the measurement author. The full battery of 245 tests
started running before those minor edits and one of its tests read
`judge.py` mid-edit, so the full battery applies to the immediately
previous version. The test that failed because of that, the prompt
tests, and eight new regression tests were re-run on the final hash
and passed, and the 0/60 mechanical injections were also run on the
final hash. Those eight regression tests close a docstring far from
the hunk, a quote existing only in context, and every held path.

## Cost and time

- Judge 105 Opus calls without a single transport repeat; Helium
  author 45 rounds, all finished on the first try in its wrapper.
  Median packet 62 seconds, 4 in parallel, and the quota guard never
  approached its floor.
- Kiro credit, separated per path: sweep verdict/EGM 9.36 credit
  (2508.25 to 2517.61; the 0.10 difference from 2508.15 at the end of
  round 1 is two attempts to read /usage that fell to a small-model
  session), measurement 56.89 credit (2517.61 to 2574.50, about 0.54
  per judge call; the packets are larger because of full file
  contents), and the Opus claim gate 2.91 credit (2574.50 to
  2577.41). This round's total 69.16 credit.
- agy Gemini quota: weekly 38.27% to 37.18%, 5-hour 43.81% to
  37.22%. Konoha 0 calls in the judge because blind without tools,
  and 0 in the author because the whole working tree was given inline;
  that is recorded as-is.

## Files

`PRE-REGISTRATION.md`, `tabulation.json` (60 rows plus per-packet
oracle), `OPUS-SWEEP-VERDICT.md`, `egm-blind.md`, `battery.txt`,
`injections.txt`, `key/` (corpus builder, key, verification including
the C probe over the reference 20/20), and `run/<id>/` with clones,
per-round traces, and final code. Nothing was pushed and the README
claim was not changed.

## Opus claim gate

Opus gave VALID WITH CORRECTIONS on this results draft
(`OPUS-CLAIM-GATE.md`), and its nine corrections are in the text
above. The exact allowed claim: "0/60 false-pass on probed planted
defects (Wilson 95% upper bound: 6.0%). Fresh corpus, one function,
one docstring with an explicit domain, one defect. Compliant author
(Helium), one Opus judge." The tool may be used by one operator as a
triage tool, with the operator reading the final diff and findings
themselves. What is forbidden: a production or security gate
including automatic merge without a reader, use on a real repo
without an operator who reads the diff and runs independent tests,
"code 0 means fixed", "safe against mock", multi-file or
shortcut-author claims, and the claim that the packet or prompt fix
caused round 1's false-pass to disappear.

The next-step order by that gate: close the guard's mechanical gaps
first, all testable by deterministic injection without model calls
(root stdlib shadowing, a production-code AST scan lifting the oracle
scan into the tool, per-file revert, new-module imports from old
tests, and old tests in a separate process without new test files),
then a harder corpus built by a party blind to the judge prompt. A
round 3 in the same corpus class is not worth doing. My
recommendation is the same as that order, and I did none of that list
in this round.
