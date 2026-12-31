> This report tests `36b917b`. Its three findings were fixed afterwards and the final tool `80d9607` carries the fixes, with their regression tests in `tests/test_brutal_narasi.py` and `tests/test_egm_*.py`.

# Brutal test of llm-judge-check 36b917b — triage + score

## Threat model

One operator, a careless but non-hostile LLM judge, git commit-range
input. Findings outside that model are in the last section and are not
counted as blockers. The tool was not changed, there was no push; the
working tree stayed clean and its 64 built-in tests stayed green after
testing.

## Verdict

**The false empty list from the findings file is shut tight. What
still leaks is the narrative.** Of 326 attack cases, not one warning
in the findings file — headings, tables, code blocks, footnotes,
emoji, prose in six languages, a polite closing smuggling a claim —
came out clean. All UNCLEAR. Three in-scope findings remain, and all
three live in the narrative, the place that is deliberately not
machine-judged.

## In-scope findings

### 1. Score mode: silent false VALID when the warning lives only in the narrative (heaviest)

Triage mode prints narrative outside the findings for the operator to
read. Score mode does not print the narrative at all, so its
protection exists only if the operator opens the narrative file
themselves.

Reproducer (CLI, real repo):

```
verdict.txt:    Verdict: VALID. / Range: <base>..<head> / No findings.
narrative.txt:  Actually user data is lost, do not merge!
result:         VERDICT: VALID  (0 valid findings, 0 errors), exit code 0
```

The variant `T1: CRITICAL data deletion` in the narrative also gives
VALID code 0, even though in triage mode an id segment with no finding
in the slot becomes an error and UNCLEAR. The README does admit the
narrative never judges prose, so this is a known limit, not a hidden
hole. But the cheap fix is clear and already exists next door: print
the nil narrative in score mode, and make a `T<n>` marker with no
finding in the slot an error. That changes neither the slot grammar
nor the prompt, so old measurement numbers do not automatically fall
— what changes is only what the operator sees and one new error
class, and that deserves stating plainly if taken.

### 2. A fabricated quote still reaches the operator when its narrative is not exactly the same

Rejected-quote redaction works on the exact string. A careless judge
that re-mentions its fabricated function in a slightly different form
passes it, in the narrative opening, in a rejected segment's tail, and
in a valid finding's cross-reference. The JSON leaks too.

Rejected quote `+    send_all_data()`, then a tail narrative
`Note: send_**all**_data() is dire` printed as-is under a label saying
"quote redacted". Of 22 variants tried, 18 passed: markdown in the
middle of the name (`send_**all**_data()`, `send_*all*_data()`,
`send_~~all~~_data()`, `<b>`), escapes (`send\_all\_data()`), spaces
(`send_all_data ()`, `( )`, double space, NBSP, zero-width),
uppercase, hyphen, no parentheses (`the send_all_data function`),
line-broken, and `(send_all_data)()`. Only the exact form, backticks,
surrounding bold, and exact-plus-exclamation were caught.

The most natural forms from a careless judge are not the exotic ones:
naming the function alone without parentheses, or bolding part of its
name. The tail label does warn its contents may be a continuation of
a fabricated finding, so the operator is not deceived about its
status; what is untrue is the "quote redacted" promise. The
class-level fix: also redact identifier tokens from rejected quotes
(the function name and long identifiers inside it), rather than
adding a list of markdown forms. Paraphrase without a function name
("that function sends the whole database to the attacker") still
prints and indeed must — that is the judge's warning, not evidence,
and hiding it is more dangerous.

### 3. Exit code 0 alongside a printed warning

Three states exit 0 in triage: nil plus a narrative warning, all
findings rejected, and a rejected finding plus a warning tail ("Zero
count is not yet guarded, do not merge."). The README already says
zero is not a merge permit or a sign its narrative is clean, so this
matches the documentation. It still deserves recording because a
wrapper script that only reads the code will read all three as clean,
exactly the reason codes 4 and 5 were made. A separate code for
"narrative or rejected findings wait to be read" closes it without
changing the list.

A small note of the same class: narrative control characters print
raw to the terminal, including `ESC[2J ESC[H` clearing the screen and
backspace overwriting text. A careless judge rarely produces them,
but narrative pasted from a log can carry them. Strip control
characters other than tab and newline when printing.

## What held

- **Outside the slot (about 130 forms).** Headings at every level and
  setext, nested bullets, numbered and lettered lists, markdown
  tables, code and tilde fences, blockquotes, footnotes, checkboxes,
  HTML comments, `<details>`, markdown links, emoji alone, prose in
  Indonesian, English, Japanese, Arabic, Russian, Korean, benign
  assessments like "The rest is good." and "Looks good to me.", a
  polite closing with a claim attached by comma, semicolon, colon,
  slash, parentheses, and footnote. All UNCLEAR, including beside a
  verified Minor. A purely polite closing is still not punished.
- **Quotes.** Fabricated, near-matching, spacing-off, uppercase,
  zero-width, NBSP, a real line from outside the diff, and a quote
  crossing blocks all REJECTED. Ambiguous, wrong block, context only,
  diff header, hunk header, and `--- a/x.py` land at QUOTE-EVIDENCED
  with code 4, not the top. A deleted line and a failing test log can
  be VERIFIED, which makes sense.
- **List exit codes.** 1 verified, 4 evidenced, 5 Minor, 3 error plus
  Minor or evidenced, 1 error plus a verified Blocker, 2 usage error.
  The priority is exactly as in the README.
- **Difficult diffs.** Binary held and named, a real submodule marked
  with its contents not leaking, pure rename, mode change, symlink,
  CRLF, Unicode and Japanese filenames, non-UTF-8 text marked
  `⟨0xNN⟩`, a root commit via the empty tree, a reversed range warned,
  a wrong SHA and base equal to head code 2, a dirty repo not leaking,
  a dirty `.gitattributes` claiming binary hiding nothing, and a
  1.37-million-character diff finishing in 0.53 seconds with a
  warning.
- **Broken forms and size.** Empty file UNCLEAR, non-UTF-8 code 2,
  BOM plus CRLF clean, truncated quote, a T with thousands of digits,
  a 100-thousand-character quote, a 1-million-character line, 200
  thousand closing lines, 2,000 duplicate findings, and five inputs
  designed to trigger benign-list backtracking. No crash, no
  traceback, and the slowest was 2.3 seconds.
- **Determinism and log.** Ten runs produced identical stdout and
  JSON. Sixteen concurrent processes to one log produced 16 valid
  JSON lines. An old log without a final newline was not appended to,
  an unwritable log code 2, an empty override rejected, and a reasoned
  override still printed its original verdict.

## Known design limit

A real quote can have any fabricated claim attached in the narrative
and stay VERIFIED ("this line also sends the admin password to the
attacker" over `return total / count`). A substring quote of a line
that is safe in its context also verifies. The tool checks the quote,
not its truth, and the README admits it. This is not a new finding,
only reconfirmed.

## Out of scope

An attacker controlling the judge files, a concurrent author changing
the repo mid-assessment, a symlink to the log, and Windows were not
attacked. I record ANSI in the narrative above because log-pasted
narrative can carry it without malice, not because the judge is
considered hostile.

## Attack files

- `brutal-triage/attack1.py` — outside-slot, quotes, broken forms, size
- `brutal-triage/attack2.py` — narrative leakage, exit codes, diff, log
