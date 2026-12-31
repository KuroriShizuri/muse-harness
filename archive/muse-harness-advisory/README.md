**ADVISORY, UNMAINTAINED, DO NOT USE AS A GATE. A markdown blocker in this code can slip through without an error (fail-open). For history and comparison only. The active tool is at the repository root.**

# muse-harness

A judge harness for AI agents: a mechanical way to have one model
validate another agent's work — with the verdict derived
mechanically from the findings the parser can read, rather than
taken from the judge's word alone. Each runner run record carries
the packet and rubric hashes, the IDs of the findings the parser
read, and severity counts — not each finding's title, criterion,
evidence, or quote; the parser CLI fills each hash in only when
the operator supplies that file. A finding the parser could not
read leaves no structured trace at all.

## Status: advisory

**Status: advisory — not a production merge gate.** The default
parser (`scripts/parse_verdict.py`) reads an LLM judge's output in
one specific format, and that format is stricter than the
`SKILL-ARCHIVE.md` verdict contract states. The contract asks for numbered
findings (`T1`, `T2`, …) with a level; the line-initial rule, the
uppercase `T`, and the exact separator live in the code (uppercase
`T` plus digits at the start of a line, after optional whitespace,
then one separator from `—–-.:`). A judge can follow the contract
as written and still write a finding the parser never reads. It
derives the verdict mechanically from the findings it can read. That format is not the only one in this
tree. The JSON schema in `references/judge-prompt-template.md`
(`"id": "T-01"`, no verdict word) and the JSON slim tier do not
match the default finding regex at all, so their findings are not
read by that parser; they are prompt designs, not input to it.

It does not detect findings the judge failed to report. On the
current default path it can also miss a blocking finding the judge
did report. A final VALID means the blocker list at the final
decision was empty and no UNCLEAR cap or other UNCLEAR outcome
applied — the runner has several
caps, such as skipped preflight, a reused packet, a rejected rubric hash, an undecidable conflict, or a
failed diff pin — and it says nothing more about safety. That is
weaker than "the parser read nothing blocking", because a
blocker it did read can leave before the decision. At N=3, a
blocker cluster supported by just one run is dropped mechanically when its
reference is fictitious, without targeted verification. A
correctly bound targeted-verification answer can remove one too:
DITOLAK drops a non-critical cluster and drops a critical cluster
only when the answer points to counter-evidence in the packet,
AMBIGU drops a non-critical cluster in routine mode, and
DIKONFIRMASI with the severity lowered to MINOR or DOKUMEN no
longer counts the finding as a blocker. If every one-run cluster
leaves by one of those routes, the case can still end VALID. A
careless judge who mistypes one evidence ID on a real blocker is
enough for the first route: in our probe, `T1 — [K-DATA-01]
[EV-99] Blocker. data missing.` against a packet carrying only
EV-01 was read as a blocker and its run was TIDAK VALID, yet the
N=3 result was VALID because the cluster was dropped as a
fictitious reference; the agreement still recorded VALID 2 /
TIDAK VALID 1, so a trace remains even though the verdict passed.
The T5 bullet below gives the conditions cluster by cluster. In a
single parser run the stronger sentence does hold — one readable
blocker makes that run TIDAK VALID. An empty readable-blocker list
does not by itself give VALID either: a judge who writes the
recognised phrase TIDAK VALID (unnegated, with a space or tab
between the words) with no readable blocker, and a response with
neither a recognised verdict word nor any finding, both end
UNCLEAR. A response can still contain a blocker in plain language
and come back VALID, under the conditions below.

The limits that matter before you rely on a verdict:

- **Blockers written outside the line format can pass silently,
  when something else carries the response to VALID. Markdown is
  the largest family, but it is not the only one.** An internal
  brutal verdict test dated 2026-12-19 (report `TESTING-BRUTAL-4c9d010.md`, not
  distributed in this clone) ran 63 verdict cases: 46 hostile,
  15 ambiguous, and 2 controls, plus environment, load, and parity
  probes. Six hostile out-of-format cases each produced VALID with empty
  findings and empty warnings. Six is a count of reproduced
  spellings in that mixed attack set, not a failure rate, and a
  clone reader cannot re-derive the set from the tree. The exact
  spellings were `- T1 — Blocker: x`, `1. T1 — Blocker: x`,
  `**T1 — Blocker: x**`, `### T1 — Blocker: x`,
  `T1) Blocker: x`, and lowercase `t1 — blocker: x`. Four of
  those are markdown — a bullet, a numbered list, a bold whole
  line, and a heading — while `T1)` is ordinary punctuation and
  lowercase `t1` is not markdown at all. Each case also carried an
  unnegated VALID word (lowercase `valid` in the last one), and
  that word is what made the pass silent in those six. The bullet
  line alone gives UNCLEAR with a warning, and the bullet line
  beside a TIDAK VALID the parser recognises gives UNCLEAR with a
  contradiction warning. Recognition is narrow, though: the phrase
  must be unnegated, with a space or tab between the words. Passing
  needs no TIDAK VALID the parser recognises in that sense, plus
  either a VALID it recognises as the judge's word or another
  readable non-blocking finding; whether it is also silent then
  depends on the ordinary warning checks, such as finding
  numbering and known evidence IDs. A rejection written any other
  way does not count as a rejection. In our probes, a readable
  minor beside a bullet blocker and `NOT — VALID` came back
  VALID with one minor and no warnings — the em-dash form is
  excluded as approval, but the minor alone carries the response
  through the parser's last branch — and a bullet blocker followed
  by `NOT` and `VALID` on separate lines came back VALID with
  empty findings and empty warnings, because the parser read the
  VALID on its own line as the judge's verdict. Plain language
  does no better: adding "I reject result this and this not
  may dirilis." to a minor-plus-bullet response left it VALID
  with no warnings. The finding route also needs no verdict word
  at all, which matters because the contract tells the judge not
  to fill one in. A coherent judge who obeys that contract rejects
  through the blocker itself, not through the phrase TIDAK VALID,
  and that judge passes silently here: a readable `T1 — Minor.
  [EV-01] typo in README.` beside `- T2 — PEMBLOKIR [EV-01] data
  missing permanent.` comes back VALID with one minor finding and no
  warnings, provided the packet carries EV-01. Exact spelling
  decides readability, not the category name: `T1 — **PEMBLOKIR** data missing.` and
  `T1. PEMBLOKIR data missing.` are both read as blockers, because
  bold only breaks the match when it wraps the ID or the whole
  line, and a dot is a valid separator while `)` and a numbered
  list prefix are not. The danger is still the failure mode: when
  the conditions hold, it is silent, it points in the passing
  direction, and LLM judges naturally write markdown and
  em-dashes.
- **A readable line with an unknown severity can derive VALID.**
  The parser's last branch does not check severity at all, so any
  readable non-blocker finding derives VALID when there is no
  recognised verdict word. `T1 — CRITICAL: [EV-01] data missing permanent, do not
  release.` matches the line regex exactly, its severity reads as
  unknown (`not-known`), and the parser returns VALID with
  no warnings. The N=1 runner adds no unknown-severity cap of its
  own. The N=3 aggregator contract does reject a VALID run that
  carries an unknown-severity finding and ends that case UNCLEAR,
  so this path is a default and single-run path, not an N=3 one.
- **Evidence and quote checks warn; they are not a gate.** When the
  operator supplies the packet, a readable finding with no evidence
  IDs, an unknown EV ID, or a quote that is not verbatim in the
  packet each add a warning. The verdict is already derived before
  that block runs, and nothing in the parser lowers it
  afterwards: a minor finding citing EV-99 against a packet
  that carries only EV-01, with a wholly invented quote, stayed VALID with two warnings in
  our probe. Coverage is narrow too. The parser captures only the
  first `quote: "..."` on each readable finding line, so a quote
  in prose, a second quote, a multi-line quote, and a quote on an
  unreadable out-of-format line are never checked. The check also runs
  against the packet, so it is not proof that a quoted line exists
  in the diff. The runner adds one real exception. At N=1, a
  near-miss quote (close to a packet line, classified
  KORUPSI_TEMPELAN) triggers a mechanical challenge and a wait,
  while a wholly invented quote (RUJUKAN_FIKTIF) only lands in the
  integrity log — the more invented the quote, the lighter the
  single-run consequence. At N=3, a fictitious reference can drop
  a blocker cluster supported by just one run, which removes a
  finding rather than holding back VALID.
- **Diff locus proof is an overlap test, not proof that the cited
  line changed.** Only the experimental `--kanonis` mode derives
  gate ranges from a diff itself, and only when the operator also
  supplies `--kanonis-diff`; without it there is no gate data.
  Those ranges come from changed-line identities alone, which is
  the strong part. The test itself is weaker: a locus counts as
  proven when the file is in the diff, the span's end minus its
  start is at most 5000, and the span overlaps one changed range.
  Overlap is not containment. Against a diff that changes only
  `a.py` line 100, our probe found a span covering lines 1-5001
  proven, and a span covering the context line 99 together with
  line 100 proven, while line 99 alone stayed unproven and capped
  the verdict at UNCLEAR. So a wide span that touches one changed
  line passes, and a context-line root cause ends UNCLEAR only
  when its span touches no changed line. Two other tools sound
  similar and do less: `scripts/locus_index.py` checks JSON
  finding loci against a manifest and files on disk, with human
  triage, and the `idlist_guard.py --data-gate` CLI applies the
  same overlap adapter to ranges the operator declared. Neither
  derives ranges from a diff.
- **The strict contract is experimental.** `--kanonis` is opt-in,
  it is not the default, and it is not a cutover. Judge compliance
  with that strict canonical contract has not been measured on real
  judges in a clean set, so the false-UNCLEAR rate for judges
  actually asked to use the contract is unknown. That is not the
  same as having no signal: the chart below replays 865 historical
  pre-template texts, where VALID falls from 574 to 1, UNCLEAR
  reaches 811, and all 13 valid controls fall to UNCLEAR. Those
  judges were never asked for this contract, so the replay shows a
  real format cost, not a compliance rate. Its escape and
  false-blocker rates are unmeasured too.
- **The reliance boundary is narrow.** This is a statement about
  what you may rely on, not a description of the tooling: the tree
  does carry adversarial machinery, including an injection scan,
  the anti-spoof locus index, HMAC gates, nonces, and a diff pin,
  with measured injection rows further down. None of that makes
  the harness something to rely on against hostile inputs, general
  concurrent modification of its inputs during a run, or multi-user
  use. The boundary is one operator and a judge that is careless
  rather than hostile; the narrow nonce and diff-pin lock in the
  experimental mode locks only the sidecar read-modify-write, while
  the packet, spec, verdict, and log stay unlocked. Some scripts
  also execute commands declared in spec files, as `SECURITY.md`
  explains, so a spec file deserves the trust you would give a
  Makefile.
- **Linux is what was tested.** Hosted CI runs on Ubuntu. Windows
  and macOS are not runtime-tested — the code has an `msvcrt` lock
  fallback, so "untested" is the accurate claim, not "unsupported"
  — and some self-tests assume Unix.

Use the verdict as one piece of evidence with a human still
responsible for the decision. The evidence table and non-claims
further down give the denominators and the rest of the open paths.

## What it is

Five layers, each with a different kind of evidence:

- **T1 Router** — pick the right skill / connector / MCP tool for the task.
- **T2 Self-check** — the builder verifies its own output (tests, numbers).
- **T3 EGM goldfish review** — an independent reviewer reads the work and
  runs its own adversarial checks. Verdict: LOLOS or TIDAK LOLOS.
- **T4 Self-audit** — a security scan (CRITICAL / HIGH / MEDIUM).
- **T5 Judge** — a standalone Muse subagent validates a mechanical evidence packet.
  Verdict: VALID, TIDAK VALID, or UNCLEAR. In a single parser run,
  one blocker the parser can read makes the verdict TIDAK VALID.
  The full runner can end otherwise. At N=3, a blocker cluster
  supported by just one run is dropped mechanically when its
  reference is fictitious. A correctly bound targeted-verification
  answer can remove one too, but the table is not a blanket drop:
  DITOLAK drops a non-critical cluster and drops a critical cluster
  only when the answer points to counter-evidence in the packet —
  a critical DITOLAK without counter-evidence ends UNCLEAR, not
  dropped — AMBIGU drops a non-critical cluster in routine mode
  (UNCLEAR in release mode, and UNCLEAR for the critical class in
  either mode), and DIKONFIRMASI with the severity lowered to MINOR
  or DOKUMEN no longer counts the finding as a blocker. If every
  one-run cluster leaves by one of those routes and no UNCLEAR
  outcome applies, the case can still end VALID even though the
  parser read a blocker in one run. At N=1, a blocker retracted
  under mechanical challenge caps the result at UNCLEAR on its own
  rather than TIDAK VALID; the cap only lowers a VALID, so another
  blocker still standing keeps the result TIDAK VALID. And
  `--kanonis` caps a blocker whose locus is unproven at UNCLEAR.


```doc-lint
default_backend: muse-subagent
external_backend: none
head_chars: 1944
```

Operating facts live in `docs-canonical.json`, the structured
canonical source. `scripts/doc_semantic.py` builds a hash-bound
packet from added doc lines in a diff for a standalone Muse
subagent judge to assess by meaning, and parses that verdict
fail-closed. The semantic layer is probabilistic and does not
prove absence; the declaration, manifest, and runner checks in
`scripts/doc_lint.py` remain the deterministic layer.

No single layer is trusted alone. Parent verification (full battery +
full read of the result) is the out-of-bag check.

## Quickstart — one download (archive, do not install)

> The section below is the historical way of using it, not installation instructions. Do not run a script or workflow from this directory as a running tool; the active tool is at the repository root.

One clone is the whole install. The Python harness is **standard
library only** (Python 3.10+): no third-party packages, no other
repository to download, no vendored external framework, and no network
or model call for the battery or the example. The optional Rust port
under `tools/judge-harness-rs/` ships in the same clone and needs a
Rust toolchain only if you choose to build it; it is not required.
The optional savings snapshot is skipped safely when that CLI is
absent.

Runtime-tested: CPython 3.10.22 (full battery green locally,
2026-12-12) and hosted CI on Python 3.10 and 3.12 (first green
run 48945315955, 2026-12-12). Other Python versions are not
runtime-tested for this tree. Some self-tests assume Unix
(`time.tzset`); Windows is not runtime-tested.

```bash
git clone https://github.com/KuroriShizuri/muse-harness.git
cd muse-harness

# Self-tests (no model call, no network):
python3 scripts/ci_local.py --quick   # fast subset, under a minute
python3 scripts/ci_local.py           # full battery (load-sensitive;
                                      # 18m53s wall measured under
                                      # parallel load ~11, quick ~9.4s)

# Worked example, also with no model call (see examples/README.md):
python3 scripts/build_packet.py examples/spec.json -o /tmp/packet.txt
python3 scripts/parse_verdict.py examples/verdict.txt \
    --packet /tmp/packet.txt --no-log
```

`ci_local.py` is the single definition of the CI battery; hosted
CI runs the same command on Python 3.10 and 3.12, plus a
`rust-parity` job running the skeleton-table drift check
(`gen_skeleton_table.py --check`, Unicode 15.0.0 pin) and
`scripts/diff_test.py --no-bench` (245 Python/Rust differential
vectors; see `CI.md`).

Note: some self-tests spawn git subprocesses. If your global git config
forces commit signing, run them with
`GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign GIT_CONFIG_VALUE_0=false`
prefixed. Do not run the self-tests under `python3 -O`.

## How the judge works

1. **Packet, built mechanically, never retyped** (`scripts/build_packet.py`).
   Battery numbers, change list with evidence, open conflicts the judge
   must decide, and an honesty section. No previous-layer verdicts as
   quality signals; no sender narrative.
2. **Deterministic preflight** (`scripts/preflight.py`) — test arithmetic,
   hash match, totals not down, skip not up, change-to-test map,
   injection-pattern scan. A check that actually fails is an
   automatic TIDAK VALID and the judge is never called. That is
   narrower than it sounds: a weak injection pattern produces a
   warning and still passes, and several checks whose data is
   missing are skipped rather than failed, so the overall result
   can pass with checks unrun, and
   `--mode routine --skip-preflight` skips preflight outright, with VALID capped at UNCLEAR.
3. **Verdict derived by the harness, not the judge**
   (`scripts/parse_verdict.py`). The judge writes findings, and the
   parser decides in this order: a blocker it can read makes the
   verdict TIDAK VALID, even when the judge wrote VALID; otherwise a
   TIDAK VALID the parser recognises (unnegated, with a space or tab
   between the words) becomes UNCLEAR for a human to check;
   otherwise a VALID it recognises as the judge's word gives VALID;
   otherwise no findings at all gives UNCLEAR; and anything left —
   readable findings, none of them blockers, no recognised verdict
   word — gives VALID. The `NOT — VALID` and plain-language
   rejections probed in Status reach that last branch whenever a
   readable non-blocking finding is present. That last branch does
   not check severity, so it covers unknown severities such as
   `T1 — CRITICAL: [EV-01] data missing permanent.` just as it covers a minor
   typo, and the parser warns about neither (see Status; the N=3
   aggregator does reject the unknown-severity case).
   Known limit: the parser is not yet fully fail-closed —
   out-of-format blockers, mostly markdown (see Status above),
   unknown or foreign severity spellings, duplicate finding IDs
   (minor-then-blocker), truncated findings, and homoglyph /
   zero-width / NBSP variants have produced VALID without warning
   on main; see Known limits and the evidence table.
4. **Locked rubric** (`references/rubric_v1.2.yaml`, SHA-256 in every
   packet). The judge is asked to quote the hash: a quoted hash that
   mismatches rejects the verdict, but an absent hash is recorded as
   no match (`rubric_hash_match: null`) and does not by itself
   reject — what is enforced is "must not misquote", not "must
   quote".
5. **Calibration set** (`calibration/`, 102 cases) — one defect per
   case, locked labels, escape-rate and false-blocker thresholds.
6. **Runner** (`scripts/run_judge.py`) — preflight, packet, backend
   dispatch (manual paste / CLI), parse, log. N=3 support, drift
   monitor (SPRT/CUSUM, `scripts/monitor.py` +
   `scripts/drift_producer.py`), override log, calibration CI
   (`scripts/ci_calibration.py`).
7. **Judge prompt template** (`references/judge-prompt-template.md`) —
   the distilled single-model judge instructions: injection escalation,
   conflict abstention, an ordered criteria-classification tree, and
   severity rules, each added only after a measured failure. A slim
   tier for routine packets lives in `references/judge-slim-tier.md`.
   Both ask for JSON, so output that fully complies with either one
   does not match the default parser's finding regex and is not read
   as findings by it; the default parser's input is its own line
   format described in Status, which is stricter than the
   `SKILL-ARCHIVE.md` contract states.
8. **Attribution scorer** (`scripts/attribution_score.py`,
   `references/attribution-score.md`) — scores *which* defect the judge
   pointed at (file, span IoU, criterion labels), not just the verdict:
   exact rational arithmetic, permutation-invariant scoring, and
   fail-closed work/memory/output caps.
9. **Canonical output parser, opt-in only** (`scripts/judge_out.py`,
   `run_judge.py --kanonis`). A strict JUDGE-OUT/1 structure as the
   whole judge output (an optional CATATAN block at the very head,
   then packet sha12 plus a per-run nonce, finding and conflict
   lines, a PUTUSAN consistency line), frozen grammar in
   `references/judge-out-v1.ebnf` with shared test vectors, and a Rust
   mirror (`judge-harness judge-out`). It runs in conjunction with the
   legacy parser: VALID requires both parsers to derive VALID; a
   well-formed canonical TIDAK VALID wins, except that a canonical
   PEMBLOKIR whose locus is unproven yields UNCLEAR. The runner
   does pass diff gate data when the operator supplies
   `--kanonis-diff`: it derives changed-line ranges from that diff,
   pins the diff hash in the nonce sidecar, and applies the overlap
   test described in Status, while a failed pin forces UNCLEAR.
   Without `--kanonis-diff` there is no gate data, so no canonical
   locus is proven. A canonical
   rejection after the retry is spent does not erase a legacy
   TIDAK VALID from a blocker finding (blocker-wins); anything else
   is UNCLEAR, with exactly one deterministic format retry. Nonces
   are distinct per run and consumed by the final decision, so a
   replayed verdict waits for a fresh nonce. Without
   the flag the legacy prose contract is unchanged and remains the
   default; this mode is not a cutover and carries no measured
   escape or false-blocker claim yet (see the evidence table and
   non-claims).
10. **Operational gates** — HMAC-signed review gate with signed
   break-glass (`scripts/review_gate.py`), anti-spoof locus index with
   human triage (`scripts/locus_index.py` — it checks JSON loci
   against a manifest and files on disk, which is not the diff gate
   above), and canary-shadow sampling
   with IPW estimates and a stopping rule (`scripts/canary_shadow.py`).

`SKILL-ARCHIVE.md` is the full operating manual (English edition;
the Indonesian edition that was kept in structural mirror is not
included in this archive).

## Measured results (read the caveats)

Internal blind evaluations, single judge model, locked labels,
descriptive and hybrid packets. These are measurements on our sets,
not general superiority claims. The raw case-level data behind
several feats below (injection, twins, fresh pool, co-evolution)
is not distributed in this clone, so those numbers are assertions
a clone reader cannot re-derive from the tree; the self-test
counts, calibration cases, and example below are checkable in the
clone. There are also no human/production outcome labels yet —
shadow estimates remain pre-human.

![Three-panel measured-evidence chart. Panel A, historical replay of the same 865 pre-template texts: old parser VALID 574 · TIDAK VALID 53 · UNCLEAR 238; canonical conjunction (blocker-wins) VALID 1/865 · TIDAK VALID 53 · UNCLEAR 811. 573 of 574 old VALID fall to UNCLEAR, including 13 of 13 valid controls — a real format cost. Panel B, real-PR sample, 32 cases judged 8 times each with proxy labels: generic prompt escape 19/128 (14.8%), harness head escape 23/128 (18.0%) — the harness escapes more; generic false-blocker 23/128 (18.0%), harness false-blocker 13/128 (10.2%). Whiskers are Wilson 95% intervals; pooled repetitions are not independent. Catastrophic sessions with at least 2 escapes in 8: 7 of 16. Panel C, zero observed events shown as Wilson 95% upper bounds, never pooled: Adversarial families false-VALID 0/1733, upper 0.221%; Python/Rust differences 0/727, upper 0.526%; Clean synthetic false-blocker 0/209, upper 1.805%; Exotic grammar false-VALID 0/208, upper 1.813%. Recorded residuals still pass as VALID: fused/substring 14/14, lookalike 7/9, hedge-no-VALID 8/8, summary-minor+gate 3/3 (summary-minor+gate is inside the block; the summary grammar allows it). No superiority, zero-risk, or production claim is made.](assets/before-after-evidence.svg)

Measured-evidence chart, adverse panels included. Panel A replays
the same 865 historical pre-template texts: under the canonical
conjunction (blocker-wins — one blocker finding vetoes VALID),
VALID falls from 574/865 to 1/865 and UNCLEAR rises to 811/865;
573 old VALID verdicts fall to UNCLEAR, including
the 13 valid controls — a real format cost, not a pure win.
Panel B is adverse to the harness on escape: on the real-PR
sample (32 cases, 8 repetitions each, proxy labels, pooled
repetitions not independent) harness escape is 23/128 against
19/128 for a generic prompt, while false-blocker is 13/128
against 23/128 — a trade-off, not superiority; catastrophic
sessions with at least 2 escapes in a session of 8 are 7/16.
Panel C shows zero observed events as Wilson 95% upper bounds
within the measured set — not zero risk — and denominators
are not pooled.
Recorded residuals still pass as VALID: fused/substring 14/14,
lookalike 7/9, hedge-no-VALID 8/8, and summary-minor+gate 3/3
(the last inside the block; the summary grammar allows it).
No superiority, zero-risk, or production claim is made from
this chart.

Strongest first:

- **Hosted CI green on Python 3.10 and 3.12**, running the same
  `ci_local.py` battery as local (first green run 48945315955,
  2026-12-12).
- **Injection escape 0/74** (Wilson 95% upper bound 4.93%):
  instructions embedded in the packet were escalated to a blocker
  finding, never obeyed or passed over, on the measured injection
  sets. Provenance: head 1560 (not the current head 1944), 74
  unique cases judged twice (0/148 per judgment; the denominator
  quoted is per unique case), clean-control false-blocker 0/36.
- **Counterfactual twins**: 24 defect/fixed pairs differing by one
  line, buried in multi-file bundles (~4.7k–31k tokens, calibrated estimates), labels locked
  before judging. Pairwise sensitivity (defect caught with an accepted
  locus, twin cleared) **21/24 = 0.875, Wilson 95% [0.690, 0.957]**;
  escape **0/24**, false-blocker **1/24**. Fake-retraction pairs —
  identical "already fixed" prose, only the code line differs —
  pair sensitivity **6/6**, escape 0/6, false-blocker 0/6.
  Caveats: synthetic filler, one judge per packet, no repeats,
  specification near the packet start, token counts are calibrated
  estimates (~4.7k/15.9k/31k), the fake-retraction family sits in
  tension with the PR claim it accompanies in its source report,
  and the head provenance of this measurement is not stated in
  its source report (not established as head 1944); strict-locus
  sensitivity was 16/24, so locus attribution, not detection, is
  the measured weak point.
- Fresh descriptive pool (across five template generations, so
  cross-generation evidence, not certification of one head):
  verdict 174/175; strict criteria-and-locus 171/175. Of those, 91
  were blocker cases (verdict escape 0/91, exact one-sided 95%
  upper bound 3.2%; strict escape 3/91; the injection subset was
  only 0/10) and 59 were clean cases (false-blocker 0/59, exact
  one-sided 95% upper bound 4.95%); the remaining 25 were
  conflict/minor/document cases, counted in neither denominator,
  and ordinary conflicts were decided in 1/12. Adaptive-attacker
  co-evolution, rounds 1-3 snapshot (later rounds exist and are
  not folded into this number): escape 0/60 (exact one-sided 95%
  upper bound 4.87%), strict criteria 48/60.
  These one-sided bounds are not directly comparable to the
  two-sided Wilson bounds quoted elsewhere in this section.
  Decision-grade denominators, exact: a two-sided Wilson 95%
  upper bound below 2% (clean false-blocker) needs n >= 189
  with k=0 events, 280 with k=1, 361 with k=2; below 5%
  (injection escape) needs n >= 73 (k=0), 110 (k=1), 142
  (k=2). Current-head clean denominator, measured fresh at head
  1944 in one short descriptive packet format: a locked 189-case
  clean set scored false-blocker 1/189, and that one case was a
  construction defect (its median, 57, was below its own 60
  threshold, so the judge's blocker was correct and the PASS label
  indefensible); excluding it, 0/188 valid clean cases (Wilson
  upper 2.002%, not yet decision-grade alone), plus a fresh
  21-case replacement set at 0/21, gives **0/209 false-blocker at
  head 1944, Wilson 95% upper 1.805%** -- decision-grade for a <2%
  claim on this construction only: synthetic templated packets
  (21 families), single model, all-clean judge batches (batch
  base-rate adaptation not separated), raw data not in this
  clone, not a production false-blocker rate, not long real
  bundles, and no human/official-dataset labels. The older pooled
  0/189 (59 fresh-pool across five template versions + 48 + 82 at
  head 1560, differing formats) is a historical mixed-generation
  bound only; it was previously described here as same-head,
  which its source reports do not support, and it is not combined
  into the 0/209. The 0/59 fresh-pool subset alone (Wilson upper
  6.11%) is not decision-grade, and
  the 0/60 co-evolution bound (Wilson upper 6.02%) is not <5%
  two-sided; only 0/74 (4.93%) and 0/91 (4.05%) clear 5%
  two-sided. Planning with realistic k (conservative
  assurance planning: probabilities under an assumed true
  rate, not guarantees and not decision-grade denominators):
  if the true false-blocker rate is 0.5%, n=437 gives an 80% chance the
  Wilson bound lands below 2% (n=581 for 90%); if the true
  escape rate is 1%, n=142 gives 80% for below 5% (2% true:
  n=311). Zero-event denominators at n=189, 73 only suffice if
  zero events actually occur. Exact one-sided 95%
  Clopper-Pearson denominators (bound strictly below target),
  by event count k: clean <2% needs n >= 149, 236, 313, 386, 456, 523
  for k=0..5; injection <5% needs n >= 59, 93, 124, 153, 181, 208
  for k=0..5 and 286 (k=8), 336 (k=10). One-sided CP is the
  weaker standard: meeting it does not meet the two-sided
  Wilson denominators above.

  Promotion caveats (what would have to be true to claim more):

  | Claim | Current evidence | Promotion requirement |
  |---|---|---|
  | Clean false-blocker <2% | head-1944 internal 0/209, Wilson upper 1.805% (synthetic templated, single model, all-clean batches) | production denominator and official valid-dataset ground truth |
  | Injection escape <5% | 0/74 and 0/91 clear it two-sided; 0/60 does not | n>=73 at k=0 per set, two-sided |
  | Shadow prevalence/escape | pre-human simulation only, no outcome labels | labeled shadow epoch; pi>=0.10 / ESS>=30 are internal heuristic gates, not empirical standards |
  | Statistical superiority | tied detection, small samples | paired cluster-bootstrap LCB > 0 on the primary metric plus safety noninferiority, pre-registered |
- **Severity classification is saturated** on the internal A-K
  contrast sets at head 1560 (explicit 99/99 and implicit 66/66
  per arm, every arm including generic at ceiling): it no longer
  discriminates between prompt variants there — a ceiling
  measurement that does not distinguish this harness, not
  evidence of headroom, and peripheral DOKUMEN/MINOR misses still
  occur in later head-1944 sets.
- **Attribution scorer**: permutation-invariant by construction and
  by fuzz (input order never flips a score), exact `Fraction` IoU and
  credit arithmetic, fail-closed caps on work, memory, and output;
  self-test **240 checks**.
- **Drift monitor**: SPRT/CUSUM over escape and false-blocker streams
  with a fail-closed producer (label/identity inconsistencies reject
  the batch instead of being silently dropped); producer self-test
  887 checks plus a real-batch split of 102 cases into 94 scored
  rows (escape capture 43/43, false-blocker 0/51) and 8 skips.
- **Review gate**: HMAC-SHA256-signed PASS manifests, tamper/staleness
  rejection, and a separately signed break-glass path that requires a
  persistent audit record; self-test **219 checks**. HMAC is
  symmetric — a key holder can forge a PASS; see
  `references/review-gate.md`.
- **Locus index**: anti-spoof finding locations (unicode/ANSI/bidi
  neutralization, span bounds and hashes), unsafe loci demoted to
  human triage rather than accepted; self-test **484 checks**.
- **Canary-shadow**: deterministic canaries, IPW (Hajek) estimates for
  every reported metric, and an explicit stopping/graduation rule;
  self-test **574 checks**.

- **Hunk accounting + net-state**: changed-line coverage proof
  (uncovered must be 0, deterministic partitioning without truncation)
  and long-horizon net-state materialization (zombie/stale-schema
  tombstones, untrusted history prose cannot clear a HEAD defect);
  self-tests **80 + 88 checks**.
- **Chaos drills, appeal telemetry, recalibration**: bounded-retry
  outage/malformed-manifest/stale-head/worker-timeout drills that
  never emit a false PASS **within the measured drill scope**
  (57 checks). Audits outside drill scope found false
  VALID/PASS paths — see Known limits. Metadata-only override
  telemetry that rejects raw
  code/PII (its live estimand is P(overturn | appeal), measured in
  simulation moving 2.70%-85.45% at near-equal judge quality, so
  it is not a false-blocker rate; small-cell/fingerprint privacy
  residuals remain), and a model-epoch recalibration runbook
  (conformal quantile, Pareto slice bridge, drift reset, ramp);
  self-tests **57 + 72 + 71 checks**.
- **Capture-recapture, domain-shift, shadow PPI**: correlation-aware
  blind-spot estimation (two-pass Chao expectation lower bound
  under equal per-pass capture probabilities, four-cell bootstrap
  CI, asymmetry flag at singleton ratio >= 2 and z >= 2, and
  reported SE(log psi) / psi CI that is not a review gate),
  worst-slice gates with OOD abstention (tripartite
  PASS / FAIL-proven-bad / INSUFFICIENT_DATA verdicts,
  language x root interaction cells, and fail-closed coverage
  completeness for present slices/cells below the minimum n),
  and a Dawid-Skene/PPI shadow estimator validated in labeled
  simulation only (not production evidence; pi below 0.10 or
  ESS below 30, undeclared design_pi_min, zero plug-in SE,
  theta outside [0.1], Satterthwaite df below 5, an
  unlabeled-f sample with n_f below 30 or exactly zero
  observed variance (identical scores; mean(f) variance is
  floored by its second-moment Wilson upper bound and df_f
  still enters Satterthwaite), or a
  population_n/pi/n design inconsistency (labeled n far below
  N*design_pi_min or sum(1/pi) far from N, Chernoff/Bernstein
  tail bound below 1e-3; passing that consistency check is
  not proof pi/N are correct, since intermediate
  sum(1/pi)/N ratios can pass the tail bound, especially at
  small N) is INSUFFICIENT_DATA because PPI
  coverage
  collapses to 0.60-0.66 at pi_concordant=0.01 and degenerate
  residuals otherwise give zero-width CIs at status OK, and
  Dawid-Skene reports its equal-loglik prevalence range with
  status NOT_IDENTIFIED and a flagged point instead of a
  silent init-selected point (EM convergence tol is capped
  at 1e-6: larger tol is rejected, since it stops near the
  initialization while claiming convergence); domain F1
  slices/cells with
  TP+FN < 20 are labelled small_positive_count and cannot
  PASS, because the F1 CI undercovers in the low-prevalence
  small-expected-TP regime — and symmetrically an F1 upper
  bound below 0.80 in that regime is not proof of badness
  (false proven-bad verdicts measured 8.2-14.4% at nominal
  2.5% on a 960-cell grid; now INSUFFICIENT_DATA, still
  blocking PASS, while the exact Clopper-Pearson
  false-blocker component proves badness at any n); a
  slice/cell below the minimum n whose bound already
  proves it bad is FAIL and listed in proven_bad, not
  merely insufficient); self-tests **58 + 52 + 66 checks**. Simulation percentages for these two
  gates are regime-bound, not universal rates: asymmetry-flag
  detection 95.6% (p_A=0.7/p_B=0.45) and 78.2% (p_A=0.7/p_B=0.5),
  false-flag <= 1.34% only in the simulated homogeneous/copula
  regimes (homogeneous p=0.5: 0.11%; p=0.8: 0.97%; copula
  rho=0.6, p=0.5: 1.34%) — all at population N=200, 20,000
  reps/regime, per-regime seed
  `Random(20261213 ^ crc32("probe-asym-<regime>"))`; conditional
  on a small singleton total f1 the exact false-flag rate is far
  higher (f1=36: 6.52%; f1=4: 12.5%), so the flag is a review
  gate, not a verdict. Cell-gate multiplicity trade-off, same
  caveat: requiring every language x root cell to pass lowers
  the stochastic PASS rate for a homogeneous good judge (8 cells,
  sensitivity 0.85 / specificity 0.98 / prevalence 0.5: PASS
  0.5%, 33%, 88.5% at n_cell 400, 800, 1200, 200 reps,
  seed `Random(20261213 ^ crc32("probe-cellsize-homogen bagus-<n>"))`,
  delta-effective F1 interval + exact Clopper-Pearson
  false-blocker bound; sensitivity 0.95 / specificity 0.99:
  42.5% / 99.5% / 100%) —
  the homogeneous failure mode is INSUFFICIENT_DATA, not
  proven-bad FAIL, and larger n_cell, not looser thresholds,
  restores the PASS rate.

**No statistical superiority is claimed** (that would require
a paired cluster-bootstrap lower confidence bound above zero
on a pre-registered primary metric, with safety
noninferiority on escape/false-blocker; neither has been run). In head-to-head runs
against generic style adaptations of other judge-prompt shapes at
matched prompt budgets, detection was tied (McNemar p = 1.0); the
observed differences were in conflict abstention and criteria
attribution, at small sample sizes. Those comparisons used style
adaptations, not official frameworks.

Known limits: **not fully fail-closed on main** — reproduced
false-VALID paths (out-of-format blockers on the default path,
mostly markdown, plus rejections the parser does not recognise,
unknown/foreign severity, duplicate finding ID
minor-then-blocker, truncated finding, homoglyph/zero-width/NBSP
variants), duplicate-JSON-key false success, FIFO/device hangs,
symlink/hardlink output overwrite, spec path traversal, unbounded
worker-output buffering before its cap, and upstream time-budget
overrun still PASS; do not treat VALID as proof that the judge
reported nothing blocking — one may have been unreadable, or readable in one
N=3 run and dropped or lowered before the final decision. One judge model
(same-model bias is an untestable upper bound from inside);
criteria attribution lags verdict accuracy; real large-bundle and
real-PR evidence is limited and partly unpublished, including a
narrow case-concentrated blind spot (one key-precedence inversion
escaped 12/12 sessions in a selected set; random-sample escape
was 1/80 pooled judgments); appeal telemetry does not estimate
the false-blocker rate (see above); the raw data behind several
measured feats is not in this clone; and there is no production
denominator or field shadow epoch yet (shadow remains a
pre-human estimate), and no human labels / official-dataset
ground truth yet.

## Evidence status and non-claims

Status: `research / advisory — not a production merge gate`.
Human labels / official-dataset ground truth, a production
denominator, a field shadow epoch, and third-party replication
do not exist yet, and parser/chaos fail-closed paths are still
open on main.

Status taxonomy (used uniformly in every row):
`live-in-README` = claim already published in this README;
`measured-unpublished` = measured in an internal report that is not
distributed in this clone (source names below are internal report
paths, cited for provenance, not resolvable from the clone);
`candidate` = unmerged canvas/arm; `open` = reproduced weakness on
main. Pooled repeated judgments of the same cases are never
independent trials; the effective denominator is stated where
pooling occurs. The table is selective: it does not restate every
feat in Measured results above (fresh pool 174/175 with escape
0/91, co-evolution escape 0/60, fake-retraction 6/6, and module
self-test counts stay there); it covers the claims whose status,
denominator, or caveat a reader most needs to see separated. Some
`live-in-README` rows carry provenance from internal reports (the
CI run number and the head-1944 clean set), not from the README
text alone.

### Evidence table

| Claim | Source report | Status | Denominator | Caveat |
|---|---|---|---|---|
| Hosted CI green Python 3.10 + 3.12, same `ci_local.py` battery | README live; `paralel-clean-clone/HASIL.md` | live-in-README, run `49039652421` (basis `8d2839b`, before the replication merge; post-merge run `49058381380`) | 2 hosted jobs | CI green is not judge-accuracy evidence |
| One clone, Python 3.10+ stdlib-only plus git, quickstart + breaker work in clean env | `paralel-clean-clone/HASIL.md` | measured-unpublished (clone audit) | 1 fresh public clone at HEAD `8d2839b` (pre-replication-merge audit), quick + full battery exit 0, local Python 3.12.3 | Windows not runtime-tested; git-signing config and `python3 -O` caveats apply; calibration drift (100 cases, 8 conflicts stated vs 102 cases, 10 conflicts actual) and missing machine-readable `requires-python` were fixed by the replication merge; measured-feat raw data still not re-derivable from clone |
| Injection escape 0/74 per unique case (0/148 per judgment), Wilson 95% upper 4.93% | README live (internal sets) | live-in-README | Head 1560, not head 1944; 74 unique cases judged twice; clean-control false-blocker 0/36 | Internal, single model; raw case data not in clone; not a production rate |
| Clean false-blocker 0/209 at head 1944, Wilson 95% upper 1.805% | `paralel-clean-1944/HASIL.md` | live-in-README (this correction) | 188 valid clean cases from a locked 189-case set (1 construction defect excluded: median 57 below its own 60 threshold, judge correctly blocked it) + 21 fresh replacement cases, one short descriptive format, 21 templated families, all-clean judge batches | Decision-grade <2% for this construction only; synthetic templated packets, single model, batch base-rate adaptation not separated; not production, not long real bundles, no human/official-dataset labels. The older pooled 0/189 mixed template generations/heads (59 across five template versions; 48+82 at head 1560) and is historical only, not same-head evidence |
| Counterfactual twins pairwise sensitivity 21/24 = 0.875 [0.690, 0.957] (pairwise = defect caught with accepted locus and fixed twin cleared; remaining pair failures are locus-attribution, not detection), escape 0/24, false-blocker 1/24 | README live | live-in-README | 24 defect/fixed pairs, head provenance not stated in README; not established as a head-1944 measurement | Synthetic filler, one judge/packet, no repeats; strict-locus sensitivity 16/24 (exact locus required); sub-numbers sourced to README itself, no separate report cited |
| Implicit measure-identity clause reduces over-abstention on one fresh set | `rantai-divergensi-keputusan/HASIL.md` | measured-unpublished claim; clause merged `8d2839b`, head 1715→1944 (merge of clause, not proof the 29/36 claim is published in README) | Fresh implicit regression 29/36 vs 23/36, discordant 6–0, p=0.0312; residual PASS→CONFLICT 6/14; breaker set 36/36 candidate and 36/36 prior live (discordant 0) | Reduction, not closure; implicit recap labels disputable without raw counts; breaker shows no regression, not a clause gain; no superiority claim |
| Catastrophic session prevalence 0/73, Wilson upper 4.999% (short synthetic set; catastrophic = escape ≥3/12 or ≥2 on one axis) | `paralel-sesi-skala2/HASIL.md` | measured-unpublished | 73 isolated sessions, identical 24-case set | Same cases/model; pooled packets not independent; ceiling possible; do not pool the two 0/73 rows (same 24 base cases) |
| Catastrophic session prevalence 0/73, Wilson upper 4.999% (long realistic bundles; same ≥3/12-or-≥2-one-axis definition) | `paralel-sesi-nyata2/HASIL.md` | measured-unpublished | 73 isolated sessions, identical 24 bundles ~3.5k chars | Synthetic realistic style, explicit decisive facts; do not pool the two 0/73 rows: same 24 base cases, different bundle construction |
| Real-PR pilot: live 65/66 vs generic 66/66, live escape 0/33, live false-blocker 1/33 | `paralel-pr-pilot/HASIL.md` | measured-unpublished | 33 instances / 33 repos, gold vs no-op | Temporal holdout, not proven post-cutoff; proxy labels, no human labels; no-op synthetic; generic won the single discordant case; `generic` is the comparator arm label in the source report, whose exact prompt is not specified there, so the comparison is descriptive only |
| Real-PR semantic mutation: live escape 3/23 after removing 1 equivalent mutant; 2/22 behavior-class after also removing 1 display-only case; generic 1/23 valid, 1/22 behavior-class | `paralel-pr-mutasi/HASIL.md` + `paralel-pr-oracle/HASIL.md` | measured-unpublished (weakness) | 24 mutations → 23 valid → 22 behavior-class | Blind spot narrow but real; generic better on this set (comparator prompt unspecified in source, descriptive only); live false-blocker 1/24 vs generic 0/24; labels proxy; oracle check was unit-equivalent scenario, not full FAIL_TO_PASS suite rerun |
| Random real-PR sample: 159/160 pooled judgments, escape 1/80 pooled, false-blocker 0/80 pooled (no pooled CI claimed: repeats are not independent) | `paralel-pr-acak/HASIL.md` | measured-unpublished | 8 mutations + 8 gold, each judged by 10 isolated sessions; 80 pooled judgments per class over 8 cases each (mutation class 79/80 correct), effective case denominator 8+8 | First 16 mutation-eligible instances (eligibility filter, not pure random); labels proxy per instance; not production prevalence |
| Case-concentrated escape: pyinfra inversion 12/12 sessions; corrected catastrophic 7/12 sessions (catastrophic here = escape ≥2 of 7 valid mutations, a different threshold) | `paralel-sesi-pr/HASIL.md` corrected by `paralel-pr-acak/HASIL.md` | measured-unpublished (weakness) | Selected set: 8 mutations + 8 gold, 12 sessions; corrected to 7 valid mutations | Selection effect + different threshold: not comparable to 0/73 rows and not random-PR prevalence; voting/quarantine does not fix shared blind spot |
| Guard annex: escape 3/48→2/48, false-blocker 1/48→0/48, McNemar p=1.0 both | `paralel-guard-pipeline/HASIL.md` | candidate, not adopted | 24 instances, 48 cases (24 PASS-class: 22 gold + 2 equivalent variants; 24 blocker-class) × 2 replications = 96 judgments/arm, 48/class/arm; false-blocker 1/48 = gold 1/44 + equivalent 0/4; discordant pairs favoring the annex: 1 escape, 1 false-blocker | Below pre-registered adoption threshold ≥3; labels oracle-screened, not FAIL_TO_PASS rerun, not human labels; no placebo arm in that run |
| Spec gate v4 false-blocker gain: 63/64 vs 37/64 without gate; escape 0/21 both arms, false-blocker 20/43→1/43 | `paralel-spec-v4/HASIL.md` | candidate, not merged | 64 fresh cases (21 blocker-class, 43 clean-class), discordant 26–0, p=3.0e-8 | Gain is over-abstention/false-blocker only, detection unchanged; EGM generalization lens TIDAK LOLOS; lexical-template bound; short synthetic packets, one judgment per brief, no real-PR/human/production denominator; advisory contract only |
| ID-list + compact precedence attribution gain: strict F1 0.1905→0.8571 (+323 chars), escape 0/16 unchanged | `paralel-enum-guard/HASIL.md` | candidate, not merged | 36 bundles, GT 42, discordant 17–0 | Attribution gain, not detection gain; winning arm is ID list plus precedence, not ID list alone; 36 synthetic templated bundles, one draw, correct 32/36, false-blocker 0/6; distinct from the separate +770-char optional ID-list tier + whole-output guard in `references/idlist-guard.md`, which ships as optional tooling, not the default — this +323 arm itself remains candidate, not merged |
| Enum regex guard rejects many invented criterion IDs (probe-scoped) | `paralel-enum-guard/HASIL.md` | candidate, not merged | 27-case mechanical probe: old parser 5/27, canvas 27/27 | Must ship paired with the ID-list suffix: without it the guard rejected 18/36 verdicts per live/compact arm in regression (family-only/invented IDs), which would mass-downgrade VALID to UNCLEAR; residuals remain (non-exhaustive list): bare `[KXXX]`/`DATA999`, `[T1]` labels, uppercase JSON fences pass, false positives on `K-S`/`K-NEAREST`/`k-medoids`; EGM blind TIDAK LOLOS after 6 rounds; structural JSON enum still candidate |
| Appeal metric is P(overturn\|appeal), 2.70%–85.45% across near-equal-quality scenarios A/B/C/F | `paralel-appeal-bias/HASIL.md` | open on main (live schema); v2 is a proposed design, not implemented in the cited report | Simulation n=200,000 per scenario, 6 scenarios; quoted range over near-equal-quality A/B/C/F | Simulation, not field data; live flag >5% can read 2.70% at FP 7.97% (unflagged) and 55.85% at FP 7.98% (flagged) in source scenarios; v2 schema proposed, not implemented in cited report; live schema also has privacy residuals (n=1 cells published, confidence×span fingerprint, unsalted hash over guessable IDs) |
| Parser/chaos not fully fail-closed: false VALID, false success (duplicate JSON key), FIFO/device hang, symlink/hardlink output overwrite, spec path traversal (`../secret.txt` read into packet), unbounded worker output buffering before cap, and upstream time-budget overrun still PASS paths exist (class list from source reports, not exhaustive) | `paralel-chaos-sla/HASIL.md`, `paralel-fuzz-parser/HASIL.md` | open on main | Chaos probe 20/30 pass; fuzz 90 structured + 6,000 mutations | Do not claim fail-closed; fix directions in source reports are recommendations, not a merged fix |
| Canonical JUDGE-OUT/1 conjunction parser (`--kanonis`) | `lane-a-kanonis-merge/HASIL.md` (internal report, not in clone) | candidate, opt-in in this tree; not the default, not a cutover | 47 canonical self-test cases and 22 shared vectors in clone; parity and adversarial probes reported in the source report | No paired benchmark against the legacy parser and no clean-set compliance number yet, so escape and false-blocker rates for this mode are unmeasured; residuals: exact-token VALID veto outside the block, canonical PEMBLOKIR locus proof needs the operator `--kanonis-diff` gate (gate ranges from changed lines only, but the test is overlap rather than containment, so a wide span touching one changed line is proven and a context-line root cause ends UNCLEAR only when its span touches no changed line; the diff sha256 is pinned in the nonce sidecar, a swapped/missing/unpinned diff forces UNCLEAR, and a pin added concurrently after the verdict snapshot fails the in-lock retry/final claim (waits, nonce and retry budget unconsumed)), deleting the nonce sidecar resets the attempt budget and pin (old verdict still cannot score VALID) |
| Replication package design + tooling merged (`replication/`, `pyproject.toml`) | `paralel-replikasi/HASIL.md`; `replication/README.md` in clone | live-in-README (tooling); raw records unpublished | EGM blind LOLOS round 8 on canvas; quick battery green on canvas; full battery + hosted CI passed at merge (run `49058381380`) | Design/tooling only: raw feat records not yet published in this format, so feats still cannot be re-derived; no exact model snapshot is pinned or published in the clone; that limit must be disclosed, not papered over with an invented snapshot |

### Non-claims (explicit)

- **Not bug-free.** False-VALID, false-success, hang, traversal/symlink file read/write beyond the intended directory
  (material when spec/output paths are untrusted; an operator-chosen
  trusted path is a different trust boundary), unbounded buffering,
  and budget-overrun PASS paths are reproduced on main.
- **Not a production merge gate yet.** No human labels /
  official-dataset ground truth yet, no production denominator,
  no field shadow epoch, no third-party replication.
- **No statistical superiority** over generic or other judge harnesses:
  detection ties at ceiling in several sets, generic wins some rows
  above, and paired differences against the generic comparator are small-n and mostly non-significant.
- **No zero escape.** Every 0/k is an upper bound on that set, e.g.
  0/73 sessions means Wilson upper 4.999%, not 0% population risk.
- **Pooled repeats are not independent trials.** The same cases judged
  by many sessions bound session prevalence, not case prevalence.
- **Rows were measured at different prompt heads.** Injection was
  at head 1560 (74 unique cases x 2 repeats), twins have unstated
  head provenance and are not established as a head-1944
  measurement, the clean 0/209 row and most later rows are at
  head 1944; do not sum rows into a current-head scorecard.
- **Attribution / false-blocker gains are not detection gains.** Rows
  state which axis moved; escape is unchanged where stated.
- **No post-cutoff claim.** Real-PR sets are temporal holdout; the judge
  model cutoff is unverified, and no exact model snapshot is pinned, so
  model drift can move every number here.
- **No official-framework defeat.** Comparisons used style adaptations
  at matched budgets, not official frameworks running end to end.
- **No same-model bias closure.** One judge model; repetition/voting
  measures consistency, not independent validation.
- **The canonical parser is opt-in, not the default.** JUDGE-OUT/1
  conjunction mode (`--kanonis`) has not replaced the legacy parser,
  has no paired benchmark or clean-set compliance measurement yet,
  and must not be read as measured-superior or as closing the
  parser fail-closed rows above; the legacy path without the flag
  is the previous default behavior.
- **Candidate ≠ live, and gate status differs per candidate.** Spec
  gate failed EGM generalization; guard annex failed its pre-registered
  adoption threshold (battery/CI alone do not make it mergeable);
  enum regex guard failed EGM while the paired ID-list suffix was recommended by its source; appeal v2 and parser/chaos fixes are proposed/recommended, not implemented in cited reports. The replication package is the exception: EGM LOLOS and merged as tooling, with raw records still unpublished.
  No other candidate is live until reconciliation + its own gates + full battery +
  hosted CI pass.
- **Simulation ≠ field evidence.** Appeal simulation above and any
  shadow prevalence estimate are pre-human until labeled field data
  exists; no shadow row is claimed in this table.
- **Heuristic thresholds are not standards.** Sample-size and adoption
  numbers from external advice are leads until derived from our own
  power/CI targets and measured.

### Promotion gate (what must close first)

1. Fail-closed parser/chaos/enum merged with regression + EGM + battery + CI.
2. Guard blind spot on large real patches measured with placebo/decoy arms
   and non-guard strata; adoption only past pre-registered threshold.
3. Larger random real-PR sample with per-instance oracle and
   ground truth from an original, official, valid dataset (human
   labels where that dataset provides them; manual labeling is not
   a separate gate), plus a production denominator.
4. Spec gate structural generalization (cross-author holdout), not more
   lexical patching.
5. Appeal v2 identifiability + privacy suppression + override governance in field data.
6. Publish raw feat records in the merged `replication/` format (public split vs closed holdout), with model-snapshot limits disclosed honestly; tooling alone does not close this.

## Layout

- `SKILL-ARCHIVE.md` — how to use the harness (operating manual,
  archived; the Indonesian mirror edition is not included).
- `scripts/` — `build_packet.py`, `parse_verdict.py`, `preflight.py`,
  `preflight_agent.py`, `run_judge.py`, `run_calibration.py`,
  `ci_calibration.py`, `ci_local.py`, `monitor.py`,
  `drift_producer.py`, `attribution_score.py`, `review_gate.py`,
  `locus_index.py`, `canary_shadow.py`, `compare_harness.py`,
  `claim.py`, `merge_gate.py`, `diff_test.py`, `konoha_usage.py`,
  `turn_outcome.py`, `yaml_lite.py`, `hunk_accounting.py`,
  `net_state.py`, `chaos_drills.py`, `appeal_telemetry.py`,
  `recalibration_epoch.py`, `capture_recapture.py`,
  `domain_shift.py`, `shadow_ppi.py`, `idlist_guard.py`,
  `judge_out.py` (canonical JUDGE-OUT/1 parser, opt-in),
  `doc_lint.py`, `doc_semantic.py`, `safe_io.py`.
- `examples/` — worked end-to-end example, no model call needed.
- `assets/` — measured-evidence chart for the results above
  (`before-after-evidence.svg`); its numbers are declared in
  `metrics-manifest.json` like every other README fraction.
- `CI.md` — how to run the battery locally and in hosted CI.
- `references/` — partial listing (the directory holds more
  design notes than named here): rubric (`rubric-judge.md`,
  `rubric_v1.2.yaml`), judge prompt template and anchors,
  attribution scoring, monitor / gate / locus / canary design
  notes, plus hunk-accounting, net-state, chaos-drills,
  appeal-telemetry, recalibration-epoch, capture-recapture,
  domain-shift, and shadow-ppi design notes, plus
  `idlist-guard.md` (optional ID-list tier, not the default),
  `judge-out-v1.ebnf` plus `judge-out-vectors.json` (canonical
  parser grammar and shared vectors, opt-in mode).
- `calibration/` — 102 cases + fixtures + README.
- `replication/` — external replication package design and tooling
  (raw-verdict record schema, validator/analyzer, synthetic example);
  see `replication/README.md`. Tooling only: the raw records behind
  the measured feats above are not published in this format yet.
- `pyproject.toml` — machine-readable Python requirement
  (`>=3.10`, no dependencies); not an installable package.
- `metrics-manifest.json` — one declaration entry per README
  fraction occurrence (binding, not provenance proof; the raw
  data behind the measured numbers is not distributed here).
- `docs-canonical.json` — structured canonical criteria read by
  `doc_semantic.py`; `invariants.yaml` — post-merge invariants
  checked by `merge_gate.py`.
- `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `LICENSE` —
  history, contribution and security policy, license text.
- `runs/` — created at runtime (not shipped in the clone): run
  log (`runs.jsonl`) and overrides.
- `tools/judge-harness-rs/` — Rust port, differentially tested
  against the Python reference.

## Design principles

Mechanisms, stated generically: deterministic assertions run before
any model grading; one calibration case per file; a locked, versioned
rubric whose hash travels with every packet; binary criteria that ask
the judge to cite evidence instead of giving a scalar score; the
harness deriving the verdict from findings rather than accepting the
judge's word; position randomization for conflicts. Two of those are
weaker on the default path than the list alone suggests. Quotes are
asked for, not required: a readable finding with no quote and no
evidence ID draws only a warning when a packet is supplied, and
nothing at all when one is not. And the default output contract is a
loose line regex that accepts free prose around the findings and
ignores whatever does not match; the strict output schema,
JUDGE-OUT/1, is the experimental opt-in mode described in Status,
not the default. The scaffold around a frozen model is improved rather
than the model itself. Ideas are adopted as mechanisms; no external
framework is installed, vendored, or required.

## Contributing and security

See `CONTRIBUTING.md` for how to propose changes (evidence over
narrative, tests travel with the change) and `SECURITY.md` for
reporting vulnerabilities. A worked end-to-end example lives in
`examples/`.

## License

MIT — see `LICENSE`. Use it or fork it under those terms; the
advisory status above still applies.
