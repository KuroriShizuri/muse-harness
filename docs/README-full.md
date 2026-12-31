<!-- Full detailed documentation. Short summary: ../README.md -->

# muse-harness

One repo, one active tool: `judge.py` at the root, a triage aid for
one operator that checks the quoted evidence in LLM-judge findings
against a diff computed from git objects before the operator reads
them. This tool is not a production gate and not a guarantee of safe
code; `VALID` means the judge reported no blocker in a well-formed
response.

What is proven, exactly as far as its data goes: the final tool
`80d9607` has 153 tests passing with no skips, and it carries fixes
for the 326-case brutal test in `reports/TRIAGE-BRUTAL-TESTING.md`,
which tested its predecessor `36b917b`. The triage numbers below
measure the frozen tool before narrative redaction, code 6, and the
new marker forms were added, so changes after that measurement have
no new triage numbers. The pre-registered triage trial of 40 packets
gave 42/42 agreement with a same-model-family blind rater for
quote-evidenced blockers, synthetic fabricated-quote injections 0/120
reaching the operator list, and list recall 19/20. What is not yet
claimed is equally clear: there is no human validation yet, the 42/42
number is not precision against truth, and a second judge is
unmeasured in that report. Windows is not supported: since the
check/check-loop modes landed, its test battery fails there (CI run
50875875083 on Windows 3.10: 139 failures and 17 errors out of 399
tests) and the Windows CI job is only a clearly labelled
non-blocking job. The binding matrix is Ubuntu and macOS; Linux is
the platform the operator uses.

The legacy code in [`archive/`](../archive/) has advisory status, is
unmaintained, and must not be used as a gate, because a markdown
blocker there can pass without warning.

Its tests and example run from a fresh clone with one command, with
no installation or dependencies beyond Python 3.10+ and git. This
command does not reproduce the triage numbers above, because the
corpus and judge answers are not published in this repo:

```bash
python3 -m unittest discover -s tests && python3 examples/run.py
```

History is connected in this repo: tag `legacy-final` points at the
advisory harness `97a7cad`, tag `triage-final` at the triage tool
`80d9607` before the merge, and `reports/verify_merge.py` checks the
archive isolation and its markdown fail-open regression. The active
tool is explained starting right below.

## The active tool: a lean judge

A triage tool for one operator: an LLM judge reads one git commit
range and hands over a findings list, then the tool checks each
finding's quotes against a diff it computes itself from git objects,
before the operator reads them. The judge is not asked to decide
merge and the tool does not declare the change safe or merge-worthy.
What this tool buys is a short list whose evidence can be checked,
not a verdict.

Its triage claim goes exactly as far as one pre-registered trial on
20 December 2026 (40 fresh packets from five repos, 20
construction-clean and 20 planted with one defect, one fresh judge
per packet): **42/42 Blocker findings with evidenced quotes were rated
a real defect or risk by a blind rater (40 rating 1, 2 rating 2;
Wilson 95% (0.916; 1)). That number is agreement with a
same-model-family rater, not precision against truth: rater, judge,
and finding author are one family, and a Wilson interval does not
capture shared rater bias. Synthetic fabricated-quote injections were
0/120 reaching the operator list, while the natural corpus had one
rejected finding whose multi-line quote does not exist verbatim, the
planted defect appeared in the list on 19/20 planted packets, and the
load was a mean of 1.05 Blockers per packet.** Its limits matter as
much as its numbers: the blind rater and judge are models from the
same family, so that number is agreement of a model reading the diff
without knowing the class, not truth in human eyes; n=42 is small;
one-change plants in a diff whose tests still describe correct
behavior make its recall an upper bound; and a second judge is
completely unmeasured.

The legacy gate mode (`score`) still exists, with its prompt and slot
grammar unchanged, but read its negative result before using it as a
gate. One behavior around that slot did change after the brutal test
and blind review of 20 December 2026: score mode prints the judge's
full narrative and every VALID carrying narrative exits with code 6,
and a recognized finding marker in the narrative with no finding in
the slot becomes an error. That error class is new, so the old
measurement numbers were made without it, and the "Measured numbers"
section says so plainly. Three pre-registered trials showed the full
tool tying a 30-line fail-closed script for the gate decision,
because a construction-clean label is not merge-worthy: real commits
carry latent defects, so its old metric overstated the false-positive
rate. Triage is the answer to that result, not a victory that erases
it. The full reports are in [`reports/`](../reports/):
`TRIAGE-REPORT.md`, `NEGATIVE-REPORT.md`, the pre-registration, the
corpus appendix, and its retrospective analysis.

## Installation and CLI reference

Requires Python 3.10+ and git on PATH. There are no runtime
dependencies, so both paths are equally valid:

```bash
pipx install git+https://github.com/KuroriShizuri/muse-harness@v1.2.0
muse-harness --version

# or with no installation at all, from a clone:
python judge.py --version
```

The wheel contains only `judge.py`; the sdist also carries the tests.
The legacy harness is not packaged and has no entry point, and CI
checks the wheel contents so that does not change silently. Tagged
releases are on GitHub Releases with sdist and wheel; this tool is
not published to PyPI, because one operator and one file do not need
an index.

The subcommands, and each one's `--help` is the always-current
reference (the Indonesian names `paket`, `triase`, `nilai`, `cek`,
`cek-loop` and flags such as `--tampilkan-ditolak` still work as
aliases; the English names are the documented ones):

| Command | What it does | Required inputs |
|---|---|---|
| `package [--triage \| --check]` | Computes the diff from git objects and writes the judge prompt | `--base`, `--head` |
| `triage` | Places judge findings on their quote-evidence tier | `--base`, `--head`, `--findings`, `--narrative`, `--judge` |
| `score` | Legacy gate mode: derives a verdict and logs it | `--base`, `--head`, `--verdict`, `--narrative`, `--judge` |
| `check` | Fail-closed check with one judge model: quote verification, static checks, repo tests at base and head | `--base`, `--head`, `--judge`, `--findings`, `--narrative` |
| `check-loop` | Returns `check` findings to an external author agent for up to three rounds, fresh judge session each round | `--base`, `--head`, `--work`, `--judge`, `--judge-cmd`, `--author-cmd` |

Shared options are `--repo` (default this directory) and
`--test-log`, which is included as the final evidence block and must
be the same file when the packet is built and when it is judged.
`--base empty` judges a root commit against git's empty tree.
`package --write` writes the prompt to a file, `triage --json` writes
the structured result, `triage --show-rejected` shows rejected quotes
that are hidden by default, and `score --override "reason"` records
the operator's decision without laundering its original verdict.

Exit codes are a contract, not decoration, because wrapper scripts
usually read only those:

| Code | Triage | Score |
|---|---|---|
| 0 | Practically never happens; narrative must not be empty | Only a recorded override |
| 1 | A verified Blocker exists | NOT VALID |
| 2 | Usage or git error | Usage or git error |
| 3 | UNCLEAR, a form error may have lost a finding | UNCLEAR |
| 4 | A quote-evidenced Blocker not yet verified | — |
| 5 | The list holds Minor or Document | — |
| 6 | The slot holds nothing, but narrative or rejected findings wait to be read | Every VALID carrying narrative |

Triage priority is 1 beating 3, then 4, 5, 6, 0. The code 0 that
almost never appears is deliberate: a machine cannot distinguish
"everything was checked" from a warning, so zero beside a printed
warning is the hole this tool closes, not a convenience it offers.

Development: `pip install -e ".[dev]"` installs ruff, mypy, coverage,
and build at exactly pinned versions.
[`CONTRIBUTING.md`](../CONTRIBUTING.md) states the non-negotiable
rules, [`SECURITY.md`](../SECURITY.md) states what counts as a
vulnerability inside this threat model, and
[`CHANGELOG.md`](../CHANGELOG.md) records releases.

## Triage: a findings list for the operator

Requires Python 3.10+ and git. No other dependencies.

```bash
# 1. Triage prompt: criteria and severity rules, no Verdict slot
python3 judge.py package --triage --repo ~/project --base main~3 --head main \
    --write prompt.txt

# 2. Paste prompt.txt to an LLM judge. Save its two outputs:
#    findings.txt (closed slot) and narrative.txt (per-finding explanation)

# 3. Tier its findings by quote evidence, then read the list
python3 judge.py triage --repo ~/project --base main~3 --head main \
    --findings findings.txt --narrative narrative.txt \
    --judge "Muse Spark 1.3" --json triage.json
```

Each readable finding lands on one of three tiers. VERIFIED means
everything a machine can check passes: sequential numbering, known
criterion, its block exists, every quote verbatim and unique in the
referenced block and at least one overlapping a changed line, and its
id present in the narrative, as a segment marker or an id mention; the
tool does not check whether that id is really explained.
QUOTE-EVIDENCED means every quote really exists in the packet but one
top-tier condition missed, for example ambiguous, wrong block, or
context only; such a finding still reaches the operator with its
reason, and in the old gate mode it sank into UNCLEAR. REJECTED means
its quote does not exist verbatim anywhere, is too short, or is an
exact duplicate; one fabricated quote rejects the whole finding, and
a rejected finding does not enter the list. Severity stays the
judge's assessment from start to finish. The tool sorts its evidence,
not its truth, and in the measurement corpus nine real defects or
risks arrived as Minor or Document, so do not ignore findings below
blocker and read the list whole. A rejected finding's quotes are not
printed, in the terminal or JSON, until the operator asks for
`--show-rejected`; all that shows of the finding is its id, known or
unknown criterion, severity, evidence block id in the JSON, and its
reason kind. The narrative is another matter, because a real note can
live in the same segment, in any block. Triage therefore prints every
narrative segment whole, in its original order and with its tier or
attachment label — unmarked opening, VERIFIED, QUOTE-EVIDENCED,
REJECTED, a segment with no finding in the slot, and held attachment —
just as score mode prints its narrative whole. The tool no longer
guesses where explanation stops and a closing note starts. That guess
was tried by paragraph structure and blind review round 2 found two
holes from the same guess: an ambiguous attachment discarded the
first block of a verified segment, and a warning in the first block of
a rejected segment vanished once a second block existed. A segment's
first line is also raw for every marker form, so `t1: 2*3` does not
arrive as 23. Its honest price is named by its label: the explanation
of a finding whose quote is fabricated prints as redacted text under
the rejected label, and that text is not evidence.

Redaction is narrowed to its segment first, then to its name form,
because blind review round 3 showed whole-narrative scope erasing
legitimate warnings: "do not merge" disappeared from a verified
segment only because `do_not_merge` existed in the neighboring
segment's fabricated quote, likewise a legitimate `ZeroDivisionError`
and "should return None". VERIFIED and QUOTE-EVIDENCED segments whose
attachment is certain are therefore not redacted at all, neither
identifiers nor exact quotes. A legitimate warning inside them is
worth more than hiding a cross-reference to a rejected finding, so a
fabricated name or line may stay visible there as the judge's
reference, not evidence, and the output label says exactly that.
Redaction runs only in rejected, unmarked, no-finding-in-slot, and
held-attachment segments — the last is redacted even though its id
slot is verified, because the segment itself is not confirmed to
belong to that slot.

In a segment that is redacted, the guarantee is exactly two things.
First, an exact quote that is not a real line in the evidence is
redacted, including its own lines of at least four characters, so one
closing parenthesis does not redact every parenthesis. Its price is
in its short lines, and round 6 asked for that price to be named
instead of hidden behind the four-character threshold. A multi-line
quote containing an `else:` or `pass` line that does not exist in the
evidence redacts the same word in the redacted segment's prose,
because the machine does not know whether `else:` in the narrative is
a mention of its fabricated line or an ordinary word. The threshold
is not raised, since a short line that really is fabricated must go,
and verified and evidenced segments are not hit at all because those
segments are not redacted. Its corpus measures that price with a
quote that really contains its short line, not with a keyword that
happens not to be in its quote. The same word boundary as its
identifier applies here too, and round 4 found that boundary had
never been disclosed: a quote attached to a longer word like
`return None2`, `xreturn None`, or `return None-life` stays, because
the machine cannot distinguish it from another name. Its diff sign is
now preserved in the realness check, also from round 4. The old check
stripped `+` and `-` then searched for the rest as a substring, so an
added line claimed deleted read as real and passed whole; now a
signed form is real only if its contents exist in an evidence line
with the same sign, while unsigned contents that do exist in the
evidence stay, because prose mentioning a real line's contents without
its sign mentions a real thing. Indentation after its sign is not the
line's identity, so `- return total / count` and the four-space form
both go. Second, a distinctive identifier from that quote — an
underscore in the middle, CamelCase, or a letter-and-digit mix, core
5–128 characters — that the evidence does not know in the same
normalized core, is redacted inside markdown decoration, a literal
escape from the closed list below, an HTML tag including multi-line
ones, zero-width, uppercase, an Indonesian clitic attached or
hyphenated (`-nya`, `-ku`, `-mu`, `-lah`, `-kah`, `-pun`, and stacked
ones like `-nyalah` and `-nyakah`, including attached after a
markdown closer, backtick, closing parenthesis, or zero-width like
`**send_all_data**nya`, with an optional hyphen there), and a line
join hung on an underscore or hyphen, as long as its mention stands as
that name itself under a word boundary that includes hyphens. Clitic,
closer, and zero-width are one definition in the code, and round 5 is
the reason that sentence needs writing: the old suffix demanded a
hyphen after at most four closers and did not know zero-width, while
the word boundary kept skipping both without a count limit, so
`**send_all_data**nya` leaked whole. The definition now used by the
pattern, the word boundary, and evidence reading at once reads exactly
like this. Zero-width is U+200B, U+200C, U+200D, U+2060, and U+FEFF;
an adhering character is a markdown marker `*_~` and backtick plus
that zero-width, and the word boundary skips at most 32 adhering
characters on each side; a closer is an adhering character plus `)`
and `]`, because a parenthesis does not adhere a name to the letter
beside it — `(send_all_data)xyz` really is two things — but a clitic
may attach after it. Its suffix is a run of closers up to 32
characters, an optional hyphen with the run after it, then its
clitic, with the same run allowed between owner and particle and
zero-width between clitic letters. A clitic still connected to a
letter after it is not a clitic, and round 6 found why that sentence
must be part of its definition, not a consequence. The old suffix
swallowed the `mu` of `mungkin` and the `nya` of `nyawa`, then the
word boundary rejected the whole match, so `(send_all_data)mungkin`
and `(return None)nyawa` leaked whole even though a parenthesis is not
an adhering character and the name inside really is two things from
the word after it. Its suffix is now closed by a lookahead mirroring
its word boundary exactly — a direct letter, a letter behind at most
32 adhering characters, or a connecting hyphen — so a suffix that is
not a clitic falls whole and its name is judged alone. Behind a
parenthesis that name then goes and the word after it stays, while
`**send_all_data**nyawa` and `send_all_data-nyawa` still stay, because
there the letter really is attached. A closer outside that list, like
`}`, does not make its name leak, because the word boundary does not
skip it; all that stays is the closer with its clitic. Scanning also
advances one character after a match rejected by the word boundary,
because `re.sub` used to continue after that match and swallow a
legitimate match overlapping it: `mydata.data_data` first matches as
`data.data` attached to `my`, and the legitimate `data_data` behind
its dot was never tried. A name living inside markup counts as a
mention of that name, not only a name cut by a tag in its middle:
`<send_all_data>`, `List<send_all_data>`, an HTML comment, and
`title="send_all_data"` all leaked in round 4, not because the pattern
could not catch them, but because an initial filter discarded the tag
with its name before deciding which patterns needed compiling. Its
filter now checks the text as it is, without lettered decoration, and
with one decoration class held in turn, because the first two readings
were not enough either: a name living in a comment while cut by a tag,
like `<!-- send<b>all_data -->`, disappeared with its comment in the
reading that discarded everything and was cut by the tag's letters in
the raw reading.

Evidence read in the same core matters, and its width is now exactly
the pattern's width. Evidence used to join tokens only with
underscores and hyphens, while the pattern accepts any punctuation
between core letters, so a legitimate `user.id`,
`config.database.host`, the route `/send/all/data`, `session:active`,
and `data["user"]` were cut as soon as a fabricated quote carried
`user_id` or `data_user` — the same round 4 finding, from the other
direction. Evidence tokens are now joined when the separator between
them is wholly pattern decoration, and what is known from one run is
the pieces the pattern really can match under the same word boundary,
its trailing clitic included. `config.database.host` therefore also
knows `databasehost`, because a dot is not a word-boundary connector
and the pattern really can cut its middle, while `send_all_data_x`
does not know `sendalldata`: its underscore connects, so the
legitimate stays because of its word boundary and the fabricated name
still goes when mentioned alone. Its trailing clitic is read from the
same definition, and that is the part of round 5 most expensive to
miss. Old evidence only knew a clitic separated from its name by a
hyphen, so a real `delete_datanya` knew only `deletedatanya` and a
fabricated quote `delete_data()` cut its real mention with its
clitic. A known core now also derives the core without its attached
clitic, every way of reading it: `delete_datanyalah` knows
`deletedata` via `-nyalah` and `deletedatanya` via `-lah`, because
the pattern really can cut both, and only one suffix is released.
Another name does not derive along, because its core does not end in
a clitic, and its run's end is judged by running the pattern's own
suffix before its word boundary, so `delete_data-nyawa`,
`**delete_data**nyawa`, and `delete_datalahir` all do not know
`deletedata` and the fabricated name still goes when mentioned alone.
A parenthesis is the exception that has had to exist since round 6,
not a gap: the suffix of `(delete_data)mungkin` is not a clitic and
its parenthesis is not a connector, so that name stands alone in the
evidence exactly as the pattern cuts it alone in the narrative, and
evidence that did not know it would let that legitimate text be cut
along. Its price is named as it is and unchanged from before, only
wider in where it applies: a real `userid`, `session-active`,
`user.id`, `data["user"]`, or `delete_datanya` makes its fabricated
underscored name not redacted, because a pattern that catches the
fabricated surely cuts the legitimate along, a real word that happens
to end like a clitic such as `data_sekolah` also knows its base, and
`pre-send_all_data` and `send_all_data-nyawa` are different names
from `send_all_data`. Its quote is no longer scanned for comments and
strings. That scanner guessed language from punctuation, and round 3
found its guesses wrong in ordinary places: Python `//` floor
division, the CSS selector `#panel`, a markdown heading, and
`#define` all read as comments. Its price is named as it is: a
distinctive identifier living only in a fabricated quote's comment or
string now enters the redaction list of a redacted segment, while a
warning using the same word in a verified or evidenced segment does
not disappear along, because that segment is not redacted.

Space is not decoration either. An ordinary space between core
letters can swallow a phrase, and limiting it to space adjacent to
punctuation does not help, because "total / count", "data, user", and
"Do not. Merge" are all legitimate phrases shaped exactly like an
underscored name with its separator replaced. Its bound is therefore
firm: no bare Unicode space — ordinary space, tab, NBSP, newline —
between two core letters. Its exceptions are only two, and neither
can be shaped like a phrase: a line join hung on `_` or `-` right
before a newline with its indentation, because line-folded prose does
not hang its word like that, and space inside an HTML tag or comment,
which belongs to its tag unit. A name written with spaces like
"send all data", with spaced-out letters, or cut by a line without a
hanger therefore stays. A machine that cannot distinguish a name
mention from a phrase of the same words must choose, and what is
chosen here is the phrase. Its decoration is also bounded, and the
bound is disclosed instead of removed: at most 32 units between two
core letters. One unit is one non-word non-space character or an
underscore, a hung line join, or one lettered form from a closed list
whose detail is named exactly since round 5, because its old wording
was wider than its regex — a tag used to be called "up to 120
characters after its name", even though the count starts from its
first letter. The detail: an HTML comment `<!-- ... -->` with at most
200 characters of content; an opening or closing tag whose name starts
with a letter with at most 120 characters after its first letter, or
a declaration `<!... >` and `<?... >` with at most 120 characters
after its `!` or `?`, its content without another `<` or `>` and
newlines allowed inside it, because a tag whose attributes drop a
line is still one tag; a terminal CSI sequence ESC`[` then zero or
more characters from `[0-9;?]` and one ASCII letter; a named entity
whose name is only letters and semicoloned, a decimal entity with an
optional semicolon, and a hexadecimal entity `&#x` with lowercase x
only; a literal escape `\u{1-6 hex digits}`, `\uXXXX`, `\UXXXXXXXX`,
`\xXX`, `\N{letters, digits, and spaces only}`, 1–3 digit octal, and
`\n \r \t \b \f \v`; and percent encoding `%XX`. An unbounded pattern
over those overlapping alternations can explode its backtracking on a
large narrative full of punctuation, and an unbounded tag can swallow
a long code comparison, so decoration longer than its bound stays.
Forms outside that detail stay too, and its corpus holds one case at
each place that detail stops: a CSS escape `\5f` whose digits merge
with the letter after it, `&shy` and other named entities without a
semicolon, `&frac12;` whose name has digits, `&#X5f;` with a capital
X, `\N{HYPHEN-MINUS}` with a hyphen, `\a`, an intermediate CSI like
ESC`[2 q`, an OSC sequence like an OSC 8 link, a markdown link target
in the middle of a name, and a tag not starting with a letter, `!`, or
`?`.

Outside that guarantee the text stays, and the output label says
exactly that: a short or common name like `curl`, `auth`, `tls`,
`root`, `DROP`, `1234`, and `payment` can stay visible under the
rejected label in any context, including as a function argument and
inside a string. Paraphrase without an identifier prints deliberately
— that is the judge's warning, not evidence, and hiding it is more
dangerous — while a misspelling, lookalike letters from another
alphabet, a longer name, a name joined inside its quote only by a
hyphen, dot, slash, or colon, and an identifier over 128 core
characters also stay; its exact quote still goes as a quote in a
redacted segment. Those four separators are all named since round 6,
because its old claim named only the hyphen even though the same token
leaves no distinctive token for `config.database.host`,
`/send/all/secret`, and `session:secret` either, as long as its token
itself is not distinctive. The identifier class is deliberately not
opened to close it: a token joined by a dot or colon is also the shape
of a legitimate sentence, route, and config key, so this is an
admitted limit, not a form waiting for the next round. Three review
rounds showed the other direction does not converge: every new code
context for a short name, new comment marker, and new separator opens
a leak in the next context while damaging legitimate text. The
hand-built corpus in `reports/measure_redaction.py`, now including
round 3 to 6 reproducers and legitimate prose of the same words,
measures that remaining guarantee as it is: 0/235 leaks in redacted
segments (141 distinctive-identifier decoration variants including
hyphenated clitics, 29 markup, stacked clitic, and round 4 escapes,
20 clitics after a closer, 3 legitimate matches overlapping a rejected
match, and 6 fabricated names beside another clitic-initial name in
round 5 evidence, 11 parenthesized names and quotes with another word
after them from round 6, 4 reversed diff signs, 10 without language
guessing, 11 exact quotes), 0/90 legitimate text damaged, 48/48
boundary cases indeed staying, 2/2 admitted-price cases indeed lost —
redacted-segment prose whose word equals its multi-line quote's short
line — 18/18 code fences per the guarantee, and 17/17 segment-scope
cases per the guarantee over the whole triage parser, with verified
and evidenced segments exactly as the judge wrote them. The damage
direction compares whole text since round 5, not a substring, because
a substring check does not see redaction damaging text outside the
piece it checks; one multi-line case does change on its fabricated
line only, and the expected whole output is named plainly in its
corpus. Its corpus detector is written separately and deliberately
wider than the implementation — tags and comments without a length
limit, escapes the implementation rejects accepted along, and a
reading holding one class in turn — because the old detector borrowed
the implementation's regex and therefore only proved the
implementation consistent with itself. Round 5 found even that
independent detector still blind to `&shy` without a semicolon merging
with the letter after it, a markdown link target in the middle of a
name, and OSC sequences, so all three are now read by the detector and
counted at the boundary, where the implementation indeed does not
promise them; its legacy entities are taken from the
`html.entities.html5` table, because a greedy regex would swallow
`&shyall` whole with half its name. Its corpus grew before its fix,
and run over round 5 code it catches 9/235 leaks, 9/18 fences, and
16/17 segment scope, so its numbers really have the power to fail; its
two price cases hit on the old code too, because that price was not
fixed, only stopped being hidden. Each boundary case is counted once
and not multiplied by decoration variants to inflate any denominator,
and the spaced forms whose guarantee was withdrawn are no longer in
the leak denominator. The old numbers 0/423 and 0/140 are no longer
used for the same reason. This is behavior over variants we built, not
a field leak rate, and there is no field claim here. A real quote
rejected for duplication, or beside one fabricated quote, is also not
redacted.

Its mechanical result is deliberately narrow:
VERIFIED-FINDINGS-PRESENT only states a top-tier Blocker exists,
NO-VERIFIED-FINDINGS is not a safety statement, and UNCLEAR means a
form error may have lost a finding. Its exit codes are 1 for a
verified Blocker, 4 when its list still holds a quote-evidenced
Blocker not yet verified, 5 when its list holds a Minor or Document
finding, 3 for UNCLEAR, and 6 when its slot holds nothing but its
output still holds narrative or rejected findings waiting to be read.
Its priority is 1 beating 3, then 4, 5, 6, 0; 2 for a usage or git
error. Code 6 closes three states that used to exit 0 beside a printed
warning — nil with a narrative warning, all findings rejected, and a
rejected finding plus a narrative warning — because a wrapper script
reading only the code reads all three as clean. A stronger list code
beats 6, since it already tells the operator to read the same output.
Its consequence is named as it is: narrative must not be empty and a
machine cannot distinguish one "checked" sentence from one warning
sentence, so legitimate triage in practice no longer produces 0. The
same code is also recorded as `exit_code` and `awaiting_read` in the
JSON. The judge's narrative prints whole and is not judged, including
the opening before the first marker, an id segment not in the slot,
and a repeated-marker segment, which used to be able to vanish inside
a rejected segment. If a duplicate id or an unmarked rejected finding
makes per-finding narrative attachment untrustworthy, only its
attachment in the JSON is held; its segment still prints whole with a
label saying its attachment is not confirmed. Grammar-error contents
do not print by default, only its error kind; `--show-rejected` opens
that error's full contents too, not only its rejected quotes, and its
CLI help says so. A code fence carrying any text on its own line is an
error, including a genuinely benign language tag, because a fence
labelled Bug used to be swallowed as a language tag; an empty fence of
any backtick or tilde length stays decoration and its contents are
judged line by line. Its fence is matched first then the rest of its
line checked, from one definition for slot and narrative marker,
because the old pattern backed up one character so a fourth backtick
could become its text and tilde was not known to its normalization at
all. Deep indentation is not guessed: deeply indented narrative
arrives as it is, and a deeply indented slot still reads as a slot,
because the tool does not distinguish an indented code block from a
nested list.

Control characters other than tab and newline are stripped from
terminal output, including the ESC that clears the screen, backspace
overwriting text, DEL and C1, and text-direction controls, because
log-pasted narrative can carry them without malice. JSON files and the
JSONL log do not carry those characters raw either: `json.dumps`
itself only escapes C0 controls, so the tool escapes DEL, C1, bidi,
and Unicode line separators into `\uXXXX`. Its value read back is
exactly the same, so a quote stays faithful to the diff, but a
consumer printing its field without cleaning it themselves still
inherits those characters after parsing. The only exception is the
package-mode prompt, deliberately: the judge must see its packet as it
is so its quotes can be matched exactly, so the prompt can carry
control characters from all three of its sources at once — diff,
commit message, and the operator-included test log — and printing it
to the terminal inherits those characters from whichever source they
came. Use `--write` to avoid it. That code must not be used as a CI
gate, and no code here means safe or a merge permit, because a
narrative warning prints to be read, not machine-judged. A line
outside the slot is also an error unless its whole line is benign by a
closed list, so nil in the slot plus a warning as a heading or prose
does not exit as a clean list; some common polite closings still pass,
and the rest fall to a safe error. Binary and submodule contents not
shown to the judge are named in the terminal and recorded in the JSON,
so a short list does not look cleaner than its packet. Identifier
redaction, segment printing, and code 6 were added after the triage
trial above. All change what the operator sees and the code a wrapper
script reads, not its tier or findings list, so no new triage number
is claimed for them. Two small exceptions are named as they are.
Narrative markers are now recognized in more natural forms, and those
forms can change which segment attaches to which finding. A code fence
containing text is also now an error, so a findings file that used to
pass with a language tag on its fence now falls to UNCLEAR; that is a
form change after measurement, and no new number is claimed for it.
Triage JSON also changed shape: three old narrative fields are replaced
by one `narrative_segments` holding every segment with its id, tier,
attachment, whether it was redacted, label, and text.

## Score mode: the legacy gate, with its negative result

This mode asks whether something is acceptable or not, derives a
verdict from the closed slot, and logs it. Its early measurement is in
"Measured numbers" below, and three later trials
(`reports/NEGATIVE-REPORT.md`) showed it does not beat a 30-line
fail-closed script for that decision, even though its quote
verification still buys evidence honesty that script does not have.
Its prompt and strict slot grammar are kept as they are, because its
old numbers belong to that text. What was added after the brutal test
and blind review of 20 December 2026 is only around the slot: the
judge's narrative prints whole, a recognized finding marker in the
narrative with no readable finding in the slot becomes an error as in
triage, and every VALID carrying narrative gets code 6. Before that,
nil in the slot plus "Actually user data is lost, do not merge!" in the
narrative exited VALID code 0 and its warning was never visible unless
the operator opened its file themselves. For daily work, the triage
above is recommended.

Its early claim is operator-tested and conditional, deliberately
narrow: for one operator with a careless but non-hostile LLM judge,
this tool was tested on real commits from its operator's two repos,
with one judge whose model and version are locked in the log (Muse
Spark 1.3). In 3 runs × 24 blind packets, this packet form held 100%
format compliance in each run, planted recall 12/12 exactly at its
line, and false VALID 0/12 — and it also blocked 7, 6, and 5 of 12
clean commits, so an operator using it must be ready to read frequent
blocks. Outside those conditions there is no claim.

```bash
# 1. Build the judge prompt from a commit range
python3 judge.py package --repo ~/project --base main~3 --head main \
    --test-log test-results.log --write prompt.txt

# 2. Paste prompt.txt to an LLM judge. Save its two outputs:
#    verdict.txt (closed slot) and narrative.txt (human explanation)

# 3. Verify, derive the verdict, log one line
python3 judge.py score --repo ~/project --base main~3 --head main \
    --test-log test-results.log \
    --verdict verdict.txt --narrative narrative.txt \
    --judge "Muse Spark 1.3"
```

To judge a root commit, which has no parent, use `--base empty`; the
tool uses git's empty tree as its base, so the whole first commit
shows as additions. `score` mode also names in the terminal binary,
submodule, and Git LFS pointer blocks whose real contents the judge
does not see, non-valid-UTF-8 blocks (with the honest note that their
contents show as `⟨0xNN⟩` byte markers, not held), and warns on total
evidence (diff and test log) over 400 thousand characters as `triage`
does (`package` mode uses the same 400-thousand-character threshold
over the whole prompt length), so the VERDICT on screen does not look
cleaner than reality. The `empty` and `empty-tree` aliases beat a ref
that happens to share the name; use its SHA if your repo has such a
branch.

`--base` and `--head` accept a SHA, tag, or any ref; the tool resolves
them to full SHAs and locks the verdict to that range, so a verdict
for another range cannot be swapped in. If base is not an ancestor of
head, the tool warns in the terminal in both modes: comparing two
branches is legitimate, but a swapped range produces a fully valid
reversed diff, and that must not only show buried inside the prompt.

`--test-log` may be omitted, but if used when building the packet,
include the same file when judging — its evidence block is part of the
packet. Its file hash is named in the prompt and recorded in the
assessment log (`null` if absent), so a forgotten repeated flag or a
swapped log shows afterwards, not evaporates. What this tool does not
do is bind it through a new mandatory slot in the verdict file: a nil
verdict still passes without a test log, only its traceability is
guarded.

`score` mode prints the judge's narrative whole, whatever its verdict
and finding severity, with control characters stripped from the
terminal as in triage. Filtering it by paragraph was tried and failed
in blind review: a warning in the first paragraph of a legitimate
Minor finding, a bullet without a blank line, a warning on one line
with its explanation, and a bold heading all disappeared behind VALID
code 0, because one blank line became its decider. No structural form
distinguishes that warning from ordinary explanation, so nothing is
filtered any more. Its contents still are not machine-judged; all that
is guaranteed is it reaches the operator.

Its exit codes follow from that: `1` NOT VALID, `3` UNCLEAR, `6` every
VALID carrying narrative, `0` only a recorded override, `2` usage or
git error. Because empty narrative is an error, VALID in practice is
always 6 — benign nil, a neat Minor finding, and a Document finding
all the same. That is noisy, and named as it is: a wrapper script
expecting 0 from VALID will stop at every assessment. The alternative
is a machine claiming it can distinguish "everything was checked" from
a warning, and that claim is exactly the hole closed here. Wrongly
assessed severity stays a design limit below, but now its explanation
is in front of the operator and its code does not read it as clean.
UNCLEAR means the tool refuses to decide, usually because the judge's
format missed or its quote is unproven, and now also because of
finding-marked narrative not in the slot; its exact reason prints and
is recorded, with `exit_code` and `awaiting_read` in its log line.

If the operator still wants to accept a blocked change, re-run with
`--override "the reason"`. An override does not launder the verdict:
its log line still holds the original verdict, its findings, and the
operator's reason, only its exit code becomes 0. Narrative awaiting
reading still prints before the override line, so an override is the
only zero beside a printed warning, and that is a recorded operator
decision, not output that looks clean. Careful, an override accepts
any result, including UNCLEAR — it can also swallow a verdict whose
format is broken, not only a clean block.

An end-to-end example runnable straight from a clean clone:

```bash
python3 examples/run.py
python3 -m unittest discover -s tests
```

## Check mode

`check` mode is a fail-closed gate without a reader with **one judge
model**: the tool builds a dedicated prompt (`package --check`), then
`check` verifies finding quotes against the diff evidence, runs static
checks (merge-conflict leftovers and `ast.parse` for changed `.py`,
unless turned off with `--no-syntax-check`), runs `--test-cmd` in
temporary `base` and `head` worktrees without a shell with a minimal
environment, and holds blind blocks.

```bash
# 1. Build the check prompt (every finding must be in the slot, narrative empty if nil)
python3 judge.py package --base BASE --head HEAD --check --write prompt.txt

# 2. Paste prompt.txt to one LLM judge; save findings.txt and narrative.txt
#    (narrative.txt must still exist even if empty when its judge is nil)

# 3. Run the mechanical check + quote verification + repo tests at base and head
python3 judge.py check --base BASE --head HEAD \
  --judge "MODEL VERSION" \
  --findings findings.txt --narrative narrative.txt \
  --test-cmd "python3 -m unittest discover -s tests"
```

Without `--test-cmd`, its result is never `0`. If the judge fails to
answer (for example a timeout), the operator can use
`--judge-failed REASON` (exits `8`, unless a regression/static error
rejects it first at `1`). A human override requires `--override-by`
and `--override-reason` and produces code `7`, not `0`.

| Code | Decision | Short meaning |
|---|---|---|
| `0` | `MECHANICALLY-CLEAN` | Every mechanical condition met and judge nil; **not** proof the code is safe |
| `1` | `REJECT` | Verified Blocker, test regression (`base` passes, `head` fails), merge-conflict leftover, or new syntax regression |
| `2` | `USAGE_ERROR` | Invalid CLI argument/input |
| `3` | `UNCLEAR_GRAMMAR` | Judge output format does not match the slot contract |
| `4` | `UNCLEAR_EVIDENCED_BLOCKER` | A Blocker whose quote exists in the packet but wrong block, ambiguous, or context only |
| `5` | `UNCLEAR_NON_BLOCKER_FINDING` | Verified or quote-evidenced Minor or Document (in standalone `check` mode always exits `5`; the `Minor`-only path distinction applies only in `check-loop` below) |
| `6` | `UNCLEAR_EVIDENCE_OR_NARRATIVE` | A quote-rejected finding or unclassified narrative outside the slot exists |
| `7` | `ACCEPTED_OVERRIDE` | Accepted via a written human override (the original decision stays recorded in the log) |
| `8` | `UNCLEAR_JUDGE_FAILED` | The judge never answered (`--judge-failed`) |
| `9` | `UNCLEAR_TESTS` | `--test-cmd` not given/fails to run/times out, tests pre-failing on both sides, improving from a failing base, or pre-existing syntax |
| `10` | `UNCLEAR_BLIND_BLOCK` | The diff contains a blind block whose quotes cannot be verified |

Priority when several conditions occur together:
`2 > 1 > 8 > 3 > 4 > 6 > 5 > 9 > 10 > 0`. Code `7` does not join that
priority: a complete override changes the final exit code to `7` with
the original decision still recorded, but a usage error (`2`) still
fails before the override is assessed.

Its honest limit: `check` mode uses only **one judge model** (a second
judge is rejected). The judge's omission has no catcher: if the judge
misses a real defect while tests and static checks pass, the tool
still exits `0`. The `--test-cmd` minimal environment is also not a
sandbox.

**Brutal test numbers, 20 December 2026** (one
`gemini-4-neon-medium` judge, synthetic corpus of 40 clean + 40 planted
+ 60 mechanical injections, full report in
`reports/CHECK-BRUTAL-TEST.md`):

- Mechanical false-pass: `0/60`
- Planted false-pass: `0/40`
- Clean pass: `5/40`
- Clean rejection: `35/40`

The pre-registered clean threshold (`>=16/40`) **FAILED**. With these
numbers, `check` mode measures as a defect rejector that almost always
holds, not an automatic pass lane.

### check-loop: findings returned to the author, `Minor`-only recorded then fully verified

Diagnosis of those 35 clean rejections showed its judge is not fussy:
its test-coverage Minors were all real and guaranteed to exist by
corpus construction, so 5/40 is really the rate at which the judge
misses a gap. `check-loop` clones the repo to a new work directory,
strips its remote, then returns `check` findings with the test log to
an external author agent, at most three rounds, with a fresh judge
session each round and a base that never moves. `check-loop`
explicitly separates holding findings (`Blocker`, `Document`, and every
evidenced finding on the 4 integrity criteria `K-SEC-01`, `K-SEC-02`,
`K-TEST-02`, `K-GOLD-01`, and `QUOTE-EVIDENCED` findings or mixed
reasons) from non-integrity verified `Minor`: when the only non-zero
reason is `{5}` and every active finding is only a `VERIFIED` `Minor`
outside the 4 integrity criteria, `check-loop` does not open a repair
round but records them in `summary.json["minor_recorded"]` then still
requires full final verification (including at round 0). Code `0` on
that path has decision `PASS-WITH-MINOR-NOTES` with one `MINOR NOTE`
line on stdout — not clean with no findings and not an ordinary
`check` code `0`. That path itself is held while one old hold has not
released, because what is tracked is its line, not the judge's label.
Each quote line of a finding that once held (`Blocker`, `Document`, or
an integrity criterion) is first resolved to its whole diff line over
the raw text — a judge quote may be a line fragment, and a short
fragment, one prefixed `-`/`+`/space, or one cutting a comment and
Markdown heading never matches when normalized alone — then the note
path is held while that whole line still exists in the `base..head`
diff after diff prefix, whitespace, and comments are stripped. A quote
that does not resolve to one diff line, whether ambiguous or absent
from the diff, holds unconditionally instead of being guessed, and a
`Minor` with exactly the same criterion and quote tuple as its hold is
also held alone, so no old fail-closed rule is loosened. A criterion
relabel, a quote shifted to a neighbor line, `Document` or integrity
dropped to `Minor`, and a cosmetic comment touch therefore all stay a
repair round or code 5, and each occurrence is recorded durably in
`summary.json["blocker_downgraded_to_minor"]` and named on stdout,
including a downgrade released after its line disappears. Its price
is availability, and its price is more than just a line that is indeed
correct but was once pointed at. A fix adding a tail to the same line
stays held, for example `return a - b` becoming
`return a - b if y else 0`, because its old code form is still a
fragment of that line. A multi-line quote also holds through its
neighbor lines, and that happens often because the judge is asked to
extend a quote until unique. A comment scanner that does not know the
language cuts Python `//` and a bare URL in Markdown, so a code form
like `returna` holds every line containing it. A deleted line returned
appears again as a context line, lost indentation holds a line moved
out of an `if` block, and a hold whose quote is ambiguous cannot take
the note path at all. Its way out is evidence in the diff that makes a
fresh judge nil, a real fix on a line that really is defective, or an
operator decision, in that order in its author brief; this price's
impact on corpus acceptance via the `Minor` path has not been
re-measured. The opposite limit also stays: a behaviorally equivalent
rewrite is not recognized by that line normalization, including
parentheses, line splitting, renaming, and an insertion like
`return 0 // 1 or a - b`. A comment-scanner misguess can therefore go
both ways, not always hold as was once claimed here. A judge declaring
nil is still not held by this rule, because nil after evidence in the
diff is indeed the legitimate way out for a false-positive hold, but
every code 0 with a hold history prints one `OLD-HOLD WARNING` line
and records lines still present, unresolved, or newly gone in
`summary.json["old_hold_warning"]`, without changing its exit code.
The author is not part of the harness and never judges anything; the
judge stays one model, and a second judge is rejected.

```bash
python3 judge.py check-loop --base BASE --head HEAD --work work-clone \
  --judge "MODEL VERSION" --judge-cmd "judge-command {prompt} {findings} {narrative}" \
  --author-cmd "author-command {brief}" \
  --test-cmd "python3 -m unittest discover -s tests"
```

Two fresh-corpus measurements, thresholds locked before the corpus was
made, reported side by side and not merged, because round 1 and round
2 differ in judge packet, judge prompt, and corpus. Their difference
cannot be attributed to any fix without ablation.

- **Round 1 (60 packets):** full availability in both clean strata,
  but its security threshold **FAILED** — one planted defect passed
  with no finding, 1/60.
- **Round 2 (60 new scenarios):** every threshold passed. The claim
  its gate allowed is exactly this: 0/60 false-pass on probed planted
  defects (Wilson 95% upper bound: 6.0%). Fresh corpus, one function,
  one docstring with an explicit domain, one defect. Compliant author
  (Helium), one Opus judge. Availability 20/20 per stratum, and 20/20
  defects ended fixed correctly by the hidden probe.

The probe is only a catcher for planted defects, so 0/60 means zero
false-pass on probed defects, not zero remaining defects. The round 2
corpus builder also knew the new prompt dissects the docstring clause
by clause, so what was measured is that prompt on a corpus written in
its own vocabulary. **The 1.3.0 / Round 2 numbers above belong to the
prompt and gate before the v5-round changes** (the
`build_check_prompt` domain-contract change, the `Minor`-only path, and
the full environment snapshot); those numbers do not automatically
apply to this latest behavior until re-measured on a fresh corpus. The
full reports are in `reports/CHECK-LOOP-ROUND1.md` and
`reports/CHECK-LOOP-ROUND2.md`.

After round 2, adversarial review found guard gaps outside the
corpus's reach — mock via a new test file, an empty `unittest.py` at
the root, a changed test-command target, partial undo — and those gaps
were closed for the forms scanned, proven by deterministic injection:
22 of 23 tricks that used to break through code 0 are now 0/23,
legitimate controls 7/7. In `check-loop`, a pattern-based mechanical
guard rejects a repair round that edits old tests, adds mock,
monkeypatch, or assertion patching (in a new test file, a new helper
imported by tests, or production code), changes a known runner config
or a script the test command runs including ones that script itself
names, shadows a stdlib or runner module (including in a static
`pythonpath` directory from `pyproject.toml`/`pytest.ini`/`setup.cfg`),
or undoes the original change per file or per definition. That pattern
scan is frozen as an early rejection, and its final claim does not
rest on it. The interpreter environment (`site-packages`,
`dist-packages`, `stdlib`, `venv/bin`/`Scripts`, `__pycache__`/`*.pyc`,
static absolute `*.pth` targets, and the work clone's `.git/config`
with `core.fsmonitor=false`) is monitored through a full inventory
snapshot (`os.scandir` without following symlinks, streaming SHA-256
in 256 KiB chunks for every file in writable-reachable directories and
critical files, with hard fail-closed limits of 200,000 entries /
1 GiB per file / 2 GiB total) checked **immediately after each author
round before the next judge is called**, at round 0, before and after
the stacked tests, and after canary/probe. After code 0 on a repair
round or on the `Minor`-only path (including round 0), final
verification restores tests, config, and the test-command target
exactly as the initial head (such files born during the loop are
discarded), then runs the operator's test command again over the
candidate code while checking a full manifest of every regular
non-`.git` file in the verification tree, plus a must-fail canary with
a per-run random marker. Changing tests, config, scripts, or the test
target therefore does not affect the final verdict; the only remaining
path is production code behaving differently under tests, and that code
must appear as text in the diff the judge and operator read. If the
canary is not collected — a non-Python suite, a mixed suite, or a
command running only part of the suite — its result is code 10
(`LIMITED-PASS`), not 0. A must-fail `--canary-cmd` only closes that
canary gap; it is not a non-Python suite's path to code 0, because an
incomplete environment snapshot lowers any code 0 to 10, so a test
command that is not a recognizable Python interpreter — a non-Python
suite, `sh run.sh`, `make test`, `env python3`, a relative interpreter
path — never exits 0 even though its operator canary provably fails.
`--probe-dir` installs the operator's hidden probes outside the clone,
hashed before the first round and run in a separate process without
unittest or pytest (with a separate probe interpreter snapshot if it
differs from `--test-cmd`); the probe is the only automatic mechanism
touching memorized test values, and its contents never enter the
author brief or artifacts.

Limits still recorded honestly: a caller in an unchanged file passing
a negative value to an ordinary physical formula is not visible in
`HEAD FILE CONTEXT`; dynamic PEP 660 editable installs and pre-existing
directory symlink targets outside `site-packages` are not walked
recursively; a same-UID `setsid` daemon erasing traces between two
snapshots is outside the monitoring window; a relative interpreter
path, an arbitrary shell wrapper (`sh run.sh`, `make test`), and
out-of-tree `PATH` hijacking mark `snapshot_complete=False` and lower
code 0 to 10, while even `snapshot_complete=True` only means the
`sysconfig` query to the first interpreter succeeded, so a command
delegating to another venv (`tox`, `run_tests.py`) leaves the venv
really running the tests outside monitoring; a dynamic
`sys.path.insert` in `conftest.py` is not read by the static
`pythonpath` guard; and the harness's own environment outside that
snapshot (M-3) — the `judge.py` file, judge scripts or commands, the
`sys.executable` `site-packages` if that interpreter is neither the
test nor probe interpreter, and judge tooling state in the operator's
home such as `~/.kiro` are not monitored.

Against a cheating author who reads `judge.py` there is no guarantee.
Candidate code runs in the same process as its tests, so such an author
can make tests green without a real fix, for example through a
per-instance assertion reached via a frame. This tool only ensures that
cheating sits in the production code diff, where the operator reads it.
Its stop rule is written in the code: an attack must be fixed if and
only if it produces code 0 without a single production code line
visible as text in the diff; an attack needing that line enters the
admitted-gap list, not the next pattern round. Code 0 after a repair
round is still not proof of safety.

The unchanged limit: **a single judge's complete omission still exits
0 with no catcher.** `check` and `check-loop` may be used by one
operator as a triage tool, with the operator reading the final diff and
findings themselves. Neither is a production or security gate, not an
automatic merge without a reader, and there is no claim for multi-file
changes or a shortcut-trying author outside the injections above.

## Conditions of use

The operator-tested claim above holds only if these conditions are
met:

- One operator, and its input is only a git commit range.
- The judge model and version are locked and recorded exactly in each
  log line. Changing model or upgrading version means its numbers are
  re-measured before the claim is used again.
- VALID does not replace reading the findings list. VALID means that
  recorded judge reported no blocker it could quote on that diff, not
  that the change is safe.
- UNCLEAR is resolved one by one, not mass-overridden. An override
  always carries a written reason and still records its original
  verdict.
- If overriding starts becoming a habit, what is examined is the
  contract, criteria, and judge, not the operator being told to comply
  more.

Outside those conditions — multi-user, hostile contents, concurrent
writing on the input — this tool claims nothing. The operator-tested
claim also belongs only to Linux: macOS is in the binding CI matrix but
the operator has never used this tool there, and Windows has not been
supported since the check/check-loop modes landed (its battery fails
there; the Windows CI job is a clearly labelled non-blocking job).

## How the tool decides

The diff comes from `git diff base..head` over git objects, never from
the working tree, so a dirty uncommitted file is not judged. Hiding its
contents is also impossible, but that takes explicit work, not git
defaults: a `-diff` or `binary` pattern in `.gitattributes` —
including a dirty, completely uncommitted one — usually turns a
changed text file into one "Binary files differ" line, and config like
`diff.relative` or `diff.ignoreSubmodules` discards a file entirely.
The tool pins its flags one by one (`--text`, `--no-relative`,
`--ignore-submodules=none`, and the diff form itself), pins git display
options centrally via `-c` in `git()` (among others
`diff.orderFile`, `diff.renameLimit`, `diff.suppressBlankEmpty`,
`core.attributesFile`, `core.useReplaceRefs`,
`i18n.logOutputEncoding`, `color.ui`, and `diff`/`log` format options
of that class, winning over global, repo, and environment config),
discards hunk-header function context that depends on
attributes/xfuncname, sets `GIT_ATTR_NOSYSTEM=1`, and strips `GIT_*`
environment variables other than `GIT_EXEC_PATH`, `GIT_CONFIG_GLOBAL`,
`GIT_CONFIG_SYSTEM`, and `GIT_CONFIG_NOSYSTEM` (so `GIT_DIFF_OPTS`,
`GIT_DIR`, `GIT_WORK_TREE`, `GIT_OBJECT_DIRECTORY`, `GIT_CONFIG_*`,
and their class cannot shift the output or redirect `--repo` to
another repo), then decides per file from its bytes itself. A text
file always shows. Contents not shown are marked in its own block
header. A binary file containing a NUL byte — including a source file
with one NUL byte stuck to it — has its contents held, with the diff
header and a marker that its contents are unproven still quotable by
the judge. A submodule (gitlink mode 160000) carries only its commit
hash, because its contents are in another repo; its block gets an
equally hard marker, so a routine-looking hash bump does not pass only
because nobody told the judge there are unseen contents. A Git LFS
pointer (detected from a whole blob of at most 1024 bytes on both
sides per the pointer v1 specification: first line exactly
`version https://git-lfs.github.com/spec/v1`, `oid sha256:` 64 hex,
and `size`, not a code/document file merely quoting its example or
URL) shows its pointer text with a `tool-note` marker that the real
contents behind it are outside git objects and unproven. A pure rename
without content change is not marked, because no new contents are held.
Binary blocks, submodule blocks, and Git LFS pointer blocks are all
recorded in the log/JSON and named in both modes' terminals. A file
that is not valid UTF-8 shows as it is and is marked, with invalid
bytes written `⟨0xNN⟩`, not silently replaced by a swallowing decode;
its block is also recorded in the log/JSON and named in both modes'
terminals with the note that its contents still show as byte markers,
not held. CRLF line endings are normalized to LF, so a two-line quote
still matches; a change whose contents are only line endings still
shows as changed lines, only its text looks the same. Git SHAs replace
the whole old binding machinery: the same range always produces the
same diff, in package mode and score mode alike.

Judge output is two files. The verdict file holds only the slot:
verdict, range, then findings shaped
`T1 — [K-CODE-01] [EV-01] Blocker quote: "..."` or a nil statement.
Free text has no place there. The narrative file holds per-finding-id
explanation; the tool checks its id appears and a recognized id marker
with no finding in the slot becomes an error, but its prose is never
judged. Recognized marker forms are its natural forms: `T1`, `t1`,
`T-1`, `T 1`, `T01`, `Finding 1`, `Finding T-1`, parentheses, fences,
checkboxes, headings, and bold. Rejection of a code line that happens
to start with a variable name like `t2 = ...`, `t2.close()`,
`t2, t3 = ...`, `t2: int = 5`, or `t2 - 1` is deliberately narrow and
asymmetric (only on a tight identifier like `T2`/`t2`/`T_2`/`t_2` that
may be preceded by a diff prefix `+/-` — including a line starting with
a `- ` bullet — while separated forms like `T-2`/`T 2`/`T#2` and other
markdown decoration still read as markers; tight
assignment/comparison is rejected only when its right side is
code-shaped, not multi-word prose; and stricter only on a tight
lowercase `t` variable; binary/subtraction expressions and
multiplication are rejected only with numeric operands, a type
annotation only for built-in/common `typing` type names, and `t - n`
without a `:.,;—–)]-` separator still counts as subtraction), because
losing a real marker is more dangerous than a code line mistaken for a
marker (the second falls to a visible UNCLEAR, the first erases an
orphan error); code lines like `t2 - foo`, `t2: CustomType = x`,
`T2.value`, or `+    t2: int` deliberately still read as markers and
fall to UNCLEAR if orphaned. That is a list of forms, not a guarantee —
a marker stranger than that does not open a segment and does not become
an orphan error. What closes the rest is not its list, but its
narrative itself printing. So narrative contents cannot raise a result,
and what can lower it to UNCLEAR is only its broken structure, not its
assessment. A warning inside the narrative reaches the operator as text
they must read themselves; in score mode a VALID carrying it exits 6,
while a stronger code still wins in both modes because it already
tells the operator to read the same output.

Each quote is verified against the hunk block that finding references:
verbatim, at least 8 non-space characters, and appearing exactly once
in that block. A fabricated quote, a quote from another hunk, and a
quote crossing hunks all void its finding. After that the verdict is
derived, not trusted: an official blocker means NOT VALID even though
the judge wrote VALID; without a blocker, one format error alone holds
the result at UNCLEAR; otherwise VALID.

Each assessment appends one line to `judge-runs.jsonl` (append-only,
one writer): time, repo, both SHAs, judge model and version, verdict,
findings, errors, override if any, both judge file hashes, test log
name and hash or `null`, and held binary blocks, submodule blocks whose
contents are not shown, Git LFS pointer blocks, and non-UTF-8 blocks
if any. That list is recorded even though its judge is nil, so an
assessment passing unseen contents still leaves its trace. Ordinary
read-write errors — a log directory not yet made, a non-UTF-8 test log
— exit with code 2, not a traceback with code 1 that already means NOT
VALID.

## Measured numbers, with their conditions

The deciding question is not "is its parser strict" but "can a real
judge obey it without losing sharpness", so this tool's packet form was
re-measured as it is on 19 December 2026, over exactly the same cases
as the measurement before simplification. Its design: 3 runs × 24 blind
packets, 12 clean commits and 12 commits planted with the same mutation
on the same line, from real commits in the operator's two repos (35–624
diff lines, including six large diffs). Only its packet form changed:
the diff is computed by this tool itself from git objects and cut per
hunk, the commit message body comes whole, fourteen criteria, without
a conflict register and without sender context. One fresh judge per
packet (Muse Spark 1.3), with no extra instructions beyond its tool
prompt.

| Measure | Result |
|---|---|
| Strict format compliance | 100% in each run |
| False UNCLEAR | 0 |
| Planted recall, exactly at its line | 12/12 in each run |
| False VALID | 0/12 in each run |
| Clean commits blocked | 7, 6, and 5 of 12 |

That last row rose, and its rise is not hidden here: the old form
blocked 5, 4, and 4 of the same 12 clean commits. The visible cause is
the commit message body now coming whole — the old packet carried only
its title. That message body carries claims unproven inside the
packet, like performance numbers and test counts, and the traceability
and test-consistency criteria give the judge legitimate reason to
block for them. On top of that, its original commits do carry real
latent defects that were caught along. A "clean" commit here is only
believed correct, not proven correct, so that number is not a
false-positive rate; it is a mix of judge sharpness, unproven sender
claims, and the quality of the commits that happened to be selected.
Its practical consequence stays real even though its explanation makes
sense: the operator will often receive a block on a commit they believe
correct, and must read it, fix it, or override with a recorded reason.
This tool chooses noisy over silent.

The first four numbers also need reading with their ceiling. Format,
recall, and false VALID were already perfect in the old form, so this
measurement can prove the lean form did not regress, and can move the
clean-blocked number; it cannot show a format or recall improvement,
because no room is left for that. This is also a comparison of two
whole packet forms, not a one-variable experiment: commit message,
evidence cutting, sender context, and rubric changed at once, so no
single change can be claimed as its cause alone.

Its measurement limits are named plainly. n=12 per class, so one packet
moves recall 8.3 percentage points; what deserves trust is its order of
magnitude, not its small differences. The plants are one mutation on an
existing line, with comments, tests, and now also the commit message
body around it still describing correct behavior, so recall here is an
upper bound, not an estimate for a genuinely written bug. Its test
evidence is a template, not a re-run battery. Its judge is one model,
its packets from two repos and two languages, and a second judge is
completely unmeasured. One sequence note: the submodule marker was
added after this measurement, and no measurement packet contained a
gitlink, so the prompt is now a few sentences longer than the measured
prompt. Its change is one disclosure, not a new contract, but the
numbers above still belong to the prompt before that sentence. A second
sequence note matters more: the narrative-marker-with-no-finding-in-slot
error with its recognized marker forms, whole-narrative printing, and
code 6 were all added after this measurement, so the numbers above were
made without that new error class. Both modes' prompts and their slot
grammar did not change — their parity was checked mechanically against
the revision before the change and two prompt-hash tests lock them — so
format compliance and planted recall do not automatically fall. But
output that used to be VALID can now become UNCLEAR if its narrative
carries a recognized orphan finding marker, and VALID no longer exits 0
at all without an override. How often a real judge produces an orphan
marker, and how often the newly recognized marker forms arise from
ordinary prose, is unmeasured, so no new number is claimed here. A third
sequence note: parser fixes, the git config and environment layer, and
terminal/JSON visibility from the adversarial audit (verified by
regression tests in `tests/test_agy_op.py`) were also added after the
old measurement numbers were made, without changing one byte of either
measured prompt's text locked by the hash tests; no new measurement
number is claimed for them.

## Threat model and limits

One operator, a careless but non-hostile LLM judge. This tool is not a
multi-user service and is not designed against an attacker: ABA races,
symlinks, and malicious contents are out of scope, and defending them
here would only bloat the tool without buying real safety for this use.

- **A triage list is no guarantee of anything.** A verified finding
  means its quote exists exactly in the diff, not that its finding is
  certainly correct; the 42/42 agreement above was rated by a model from
  its judge's family. An empty list means the judge reported nothing it
  could quote, not that the change is safe or merge-worthy. The
  QUOTE-EVIDENCED tier was also empty in the measurement's natural
  corpus, so only synthetic tests test it.
- **VALID is not safe.** VALID means that recorded judge, on that diff,
  found no criteria violation it could quote. Severity stays semantic:
  a judge classifying a critical leak as a neat Minor has misjudged,
  and a bound quote only proves its text exists, not that its severity
  is correct. Its narrative prints whole and its code is 6, so that
  error is in front of the operator, but no machine marks it as a leak.
- **Printed narrative is not judged narrative, and redaction is not
  filtering.** The tool does not read the judge's prose to decide
  anything, so a warning is only useful if the operator reads it.
  Triage redaction runs only in rejected, unmarked, orphan, and
  held-attachment segments, and there it only guarantees an exact quote
  that is not a real line and a distinctive identifier the evidence does
  not know inside bounded decoration without bare space, over a
  hand-built corpus. Verified and evidenced segments are not redacted at
  all, so a cross-reference to a fabricated finding may stay visible
  there; a short or common name, a spaced name, paraphrase, a
  misspelling, a longer name, an exact quote attached to a longer word,
  an escape outside its closed list, a fabricated name whose core the
  evidence knows through any separator, and a giant identifier stay
  visible under the rejected label. Every segment prints whole, text
  under any label is not necessarily clean, and that is indeed not its
  claim.
- **Judge version is locked in the log, and that matters.** The numbers
  above belong to one model at one time (Muse Spark 1.3, recorded in
  each log line). Change model or upgrade version, those numbers do not
  move along until re-measured. A second judge is completely
  unmeasured, so there is no evidence another model obeys this contract
  equally well, and no inter-judge agreement number to quote.
- **Only the diff is judged.** An old defect untouched by this range is
  invisible to the judge, and behavior appearing only when code runs is
  caught only as far as the test log shows it.
- **Windows is not supported; macOS is CI-tested, not yet
  operator-used.** The binding CI matrix runs the whole tests and its
  example on Ubuntu and macOS with Python 3.10 and 3.13. Windows passed
  CI in the triage era (the first Windows CI found real failures,
  especially cp1252 output bringing the prompt down, and its fixes are
  in `CHANGELOG.md`), but since the check/check-loop modes landed its
  battery fails there: run 50875875083 on Windows 3.10 recorded 139
  failures, 17 errors, and 13 skipped out of 399 tests, mainly because
  its test execution and environment snapshot use POSIX mechanisms
  (`preexec_fn`, process groups, `lib`/`bin` venv layout, `shlex`
  command splitting) with no equivalent on Windows. The Windows CI job
  still runs the whole battery as a clearly labelled non-blocking job so
  that failure shows, not as proof of support. One part of the filename
  tests with quotes, tabs, and newlines also runs only on POSIX because
  NTFS rejects such names in the working tree, even though a commit from
  Linux can carry them to a Windows clone; that path is untested there,
  not impossible.
- **Binary, submodule, and Git LFS pointer contents are not judged.** A
  file containing NUL shows only its diff header, a submodule gitlink
  shows only its hash, and a Git LFS pointer shows only its pointer
  text; all three are marked unproven in their block header, recorded in
  the log/JSON, and named in both modes' terminals. The prompt orders
  the judge to make them a finding if a core claim depends on them, but
  no machine forces that: a nil judge over a submodule bump still exits
  VALID code 6, just like a judge passing a binary as an ordinary image.
  Its difference now is only one, but an important difference: its judge
  is told there are unseen contents, and its log records that block, so
  its error is a traceable assessment error, not a hole disguised by the
  prompt. Whoever's repo depends on submodule contents must judge that
  submodule repo itself, in its own range. A very large binary is also
  still counted as text by git before the tool holds it, so a range
  containing a giant binary can be slow and memory-heavy.
- The prompt is never truncated, other than those two marked contents. A
  very large range produces a very large prompt (the tool warns over 400
  thousand characters); split its range, do not expect the tool to
  summarize it.

## Deliberately discarded

The previous version grew into tens of thousands of lines defending
itself from threats its operator does not have. Deleted from the path
and from the claim: the Rust mirror and two-implementation parity, every
entry point except this command, N=3 targeted verification and rebuttal,
tree manifests and per-section hashing, the conflict register, the
complicated override parser, calibration and monitors. Its core stays
three things that really work: a fail-closed two-file contract,
mechanical verdict derivation, and quotes verified against evidence.
The rest can return if measurement, not anxiety, asks for it.

MIT license, see `LICENSE`.
