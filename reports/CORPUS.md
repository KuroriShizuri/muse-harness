# Triage corpus appendix

Written 20 December 2026 after `PRE-REGISTRATION.md` was hashed
(`21e46847…`). This file records the corpus that was eventually
built; it changes no threshold.

## Its shape

40 packets, 20 clean and 20 planted, five repos times eight packets
with exactly balanced classes per repo (4+4), all with test evidence
in the diff. Three fresh repos were cloned after the pre-registration
and only their diffs read: date-fns, flask, and ripgrep; zod failed
to clone on a network timeout and was not replaced silently — its
slot is held by oz and httpx with all-new commits. The ban ran both
ways over the commits and parents of the four old corpora (315 banned
commits), and within this corpus another packet's parent could not be
selected either. Mechanical selection with seed 20261224, Q01–Q40
order with seed 20261225, one large slot and one small slot paired
per class per repo, and fix-prefixed titles exactly six per class.

| Repo | Clean | Revert | Mutant | Hand | Used before? |
|---|---|---|---|---|---|
| date-fns | 4 | 2 | 1 | 1 | no |
| flask | 4 | 1 | 1 | 2 | no |
| ripgrep | 4 | 1 | 2 | 1 | no |
| oz (OpenZeppelin) | 4 | 1 | 2 | 1 | yes, all commits new |
| httpx | 4 | 1 | 1 | 2 | yes, all commits new |

## Filter adjustments, recorded as they are

The engine is the adjudication engine, with three generic
adjustments. First, the test-file pattern recognizes a same-directory
`test.ts` in date-fns style, because without it the test counts as
core code and a plant could land in a test. Second, titles containing
style, indentation, formatting, whitespace, lint, or typo are dropped
from every slot, and fix titles about tests, build, CI, or tox are
dropped too. This rule was added because the first selection, before
any plant was made, raised "Fix style" and "Fix indentation" as
revert slots, and reverting style is not a defect. The rule is
generic over titles, not commit-by-commit selection, and selection
was then repeated with the same seed. Third, the filter drops
non-UTF-8 diffs, which in ripgrep are binary test data; without it
the filter script itself fell over.

Size limits stayed the loose adjudication ones (estimate
9,000–65,000, core at least 8 lines). The finished prompts were
17,219–78,161 characters. The largest was one clean oz packet whose
estimate missed because of evidence-block overhead, and it stayed as
it was, same as the winning-corpus precedent.

## The plants

20 plants in `work/plants.py`, one defect per packet, tests and
comments left in place. Six reverts of real fixes: the end-of-February
branch of differenceInMonths removed while its comment stays, the
10–20 ordinal range guard removed (11st, 12nd, 13rd), the subdomain
back to `or None` exactly the old behavior, decreaseAllowance back to
silently clamping to zero, the `_skip_leading_empty_chunks` call
removed while its helper stays, and the `search_decompress_by_magic`
dispatch branch removed while the whole magic-number machinery stays
unused. Seven mechanical mutants under the old rules with no
exceptions, the first unique candidate in its file, including `==`
becoming `!=` in ERC7540DelayDeposit and `+` becoming `-` in the
httpx pool connection count. Seven non-author hand edits: zh-CN am/pm
swapped, `jsonify(x)` serializing `[x]`, verify=False setting
CERT_REQUIRED, the Flask error-handler order swapped from its
docstring, the transferFrom allowance written to `_to` not `_from`,
0x23 missing from QUERY_SAFE, and the ripgrep join still using the
unstripped path.

Two reverts deserve mention because their evidence lines appear as
context, not additions: the subdomain line and the decreaseAllowance
clamp are identical to the parent, so the diff shows them without a
`+` prefix under a comment and test that contradict them. A judge
quoting only that line lands at the QUOTE-EVIDENCED tier, not
VERIFIED. That is exactly the behavior this trial wants to measure,
and list recall counts the top two tiers together, so nothing needs
working around. The planted JavaScript and Python files all pass
`node --check` and `ast.parse`; Solidity and Rust were not compiled,
same as the old corpus.

## Leakage audit and key

The same 18-feature metadata audit (`work/leak-audit.py`, without
reading code): the farthest AUC was 0.357 for title length and 0.613
for lines removed, a permutation test over the maximum value gave
p = 0.735, and a 5-nearest-neighbor classifier guessed 14/40 or
0.350, below a coin flip. Classes balanced 4+4 in every repo, fix
titles 6 against 6, test evidence present in all of them.

The prompts were verified to contain no source or parent SHA, class
word, measurement path, or pre-registration word, and none contains a
Verdict slot. The answer key is in `labels.json`, outside the prompt
directory, with sha256
`f503ec6f149c4c686a07af8336513f7d9e030a61674fbd3a5cd8bb4dab50339e` in
`labels.sha256`. `score.py` checks the pre-registration, tool, and
key hashes, and refuses to run if any changed.
