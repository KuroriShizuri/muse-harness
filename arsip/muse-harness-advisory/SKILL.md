---
name: judge-harness
description: "Final judge harness (T5) for the Orsted judging system: build a validation packet mechanically from files (never retyped), judge it with a standalone Muse subagent (muse-hemat head, 1944 characters), parse the verdict into structure (VALID/TIDAK VALID + numbered findings + conflict decisions + cost), and log every run. Trigger: final validation, re-validation, final judge, judge, re-validate. No external AI is required."
---

# Judge Harness (final judge)

> This is the English edition of the operating manual. `SKILL.id.md`
> is the Indonesian edition, maintained alongside this file in
> structural mirror (same heading structure), not a verbatim copy of
> an earlier original. Verdict and severity
> tokens (`TIDAK VALID` = not valid, `TIDAK LOLOS` = does not pass,
> `LOLOS` = passes, `TIDAK DAPAT DIPUTUSKAN` = cannot be decided,
> `PEMBLOKIR`/`DOKUMEN`/`MINOR` = blocker/document/minor), field names
> (`jenis`, `sumber`, `isi`), and other literals the scripts parse or
> print stay in Indonesian throughout, because changing them would
> change the interface, not just the prose.

**Version 1.3, 29 November 2026.** Harness for the T5 gate in the main
random-forest workflow: the final judge. Built because the judge route
(historical: an external judge route) dies when its credit runs out — this harness
separates the *judging mechanism* (packet, rubric, verdict, log) from
the *judge backend* (who judges), so the backend can be swapped without
rebuilding the system.
v1.3 adds an automation layer on top of v1.2 (one entry point
`run_judge.py`, N=3, rate monitoring + trend score, override log,
calibration CI) — the machine rubric stays `rubric_v1.2.yaml` (hash
unchanged).
v1.2 script behavior CHANGED in v1.3 (not "unchanged" as previously
written): `run_calibration.py` changes the contents of every packet,
including the 17 batch-1 cases (the `class:` label is dropped from the
packet, question (2) becomes three-way), `parse_verdict.py` adds a
`conflict_decision` field to its JSON output, and the case schema
changes (the conflict verdict becomes TIDAK DAPAT DIPUTUSKAN, new
fields `holdout` and `jenis`). Consequence of fixing the `class:` leak
(F-J13B-1): real-judge calibration results measured with v1.2 packets
are VOID — v1.2 packets leaked the case class to the judge — and must
be repeated with v1.3 packets.

**Full rubric (distilled from the Opus 5.5 round-1 Q&A, 1.43 credits,
and Sonnet 5.5 round 2, 0.77 credits): `references/rubrik-judge.md`** —
judge failure modes + guards, 7-dimension severity rubric, test-number
standards, error-vs-limitation decision tree, conflict evidence
hierarchy, diff-only vs full, calibration (§7, §10), adopting harness
references (§9), leverage points (§11). §16 distills Opus 5.5 round 7
(6.31 credits): drift-threshold recalibration, canary pool
construction, exit 2/3 error taxonomy, JLPT preflight plugin, breaker
execution harness, holdout steward separation, Kiro cost calibration,
CI smoke, and the python-lib proof test, plus the derived v3 templates
(Q7). §17 historically distills round 8: paste integrity
(sentinel + manifest + mechanical rebuttal), false green (battery log
contract), merge gate, claim proof, discipline alarms, agent trust
score (framework — thresholds deferred), compaction, T4b blind
self-review, and unmeasured dimensions. Every item is labelled
`[ADA]` (already implemented) / `[REKOMENDASI]` (model suggestion, not
yet implemented) / `[SEBAGIAN]` (partial) — never claim a recommendation
as an existing feature.

## Self-test environment prerequisites

- `git` available on PATH (claim/preflight vectors create a temporary
  repository and make real commits).
- tzdata + Unix `time.tzset`: the `preflight_agent.py` time-zone
  vector uses `os.environ["TZ"]` + `tzset()`, which does not exist on
  Windows; outside Unix that vector does not apply.
- Root/non-root: the D-IDEM vector is uid-agnostic since fix5
  (chmod 777↔600, unreadable placeholder); the preflight_agent
  self-test is equally green as root and non-root.
- `commit.gpgsign`: a general prerequisite for ALL self-tests that
  commit to a temporary repository (claim, preflight, and other
  scripts whose vectors commit), not just the claim example below.
  Those vectors fail in an environment with global gpgsign active and
  no key. Commits are run by a git subprocess from inside the
  self-test, so `git -c commit.gpgsign=false` on the outer command
  does NOT reach them. Neutralize it through an environment the
  subprocess inherits, used for every self-test that commits (the
  claim example is only an illustration):
  `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign
  GIT_CONFIG_VALUE_0=false python3 scripts/claim.py --self-test`
  — the vector `_git` helper uses `dict(os.environ, ...)`, so that
  environment is carried through. Caution: this example overwrites an
  existing `GIT_CONFIG_COUNT`; merge the indices if that environment
  is already used by other config. Alternative: turn gpgsign off in
  the global config of the user running the self-tests.
- CI/self-tests must not run with `-O`/`PYTHONOPTIMIZE`: some vectors
  are still bare asserts (residual recorded in the CHANGELOG) and
  would be silently dropped under `-O`.

**Locked rubric (machine): `references/rubric_v1.2.yaml`** — 18
criteria with fixed IDs (K-CODE-01 … K-SCOPE-01) with severity levels
+ pass/fail wording. This file's SHA-256 goes into every packet and
the judge must quote it in its output; the harness rejects a verdict
whose rubric hash does not match. Any change to the rubric = a new
version (1.3, etc.) + a new hash.

> **Relation to EGM:** EGM (T3) judges whether the work is correct;
> the judge (T5) is the final judge over the whole packet. A VALID
> from the judge does NOT override a TIDAK LOLOS from EGM — one
> blocker veto stops the line, however many other gates LOLOS. The
> judge does not replace EGM, the battery, or self-audit; it closes
> the forest.

## When to use it

- Final validation before push / submission / sending.
- Re-validation after a repair round — send ONLY the repair diff +
  re-run results of the touched tests, not the whole packet (saves
  credit; Opus itself asked for this in v2.0.1). **Conditional:**
  diff-only only when the §6 rubric conditions hold (same base hash,
  every hunk mapped to a finding, local changes, tests determined
  mechanically, local findings) — if that fails, or the same issue is
  already ≥2 rounds old, or it is a final release, full validation is
  mandatory (`references/rubrik-judge.md` §6).
- Whenever there is an open conflict that must be decided (not left
  hanging).

**Do not use it for:** reviewing raw work (that is EGM), security
checks (that is self-audit), or number checks (that is the battery).
The judge judges a packet that has already passed those three gates.

## Judge backend (pluggable)

```doc-lint
default_backend: muse-subagent
external_backend: none
head_chars: 1944
```

| Backend | Status | How |
|---|---|---|
| `muse-subagent` | Active (default, standalone Muse) | `run_judge.py` prints paste instructions (packet path, character count, sha256) then waits for a verdict file (`--verdict-file`); the runner does NOT open a browser and does NOT paste by itself. A fresh Muse subagent judges the packet with the muse-hemat head (1944 characters); no external AI is required. Historical external backends are optional and never the default. |
| `manual` | Emergency | Same packet flow as `muse-subagent` (paste instructions + `--verdict-file`), but the backend is recorded as "manual". The verdict is still parsed + logged via `run_judge.py`. |

An unknown backend is rejected: the CLI fails with `invalid choice`,
and `run_flow` raises `ValueError: backend tidak dikenal`. The
historical `kiro-web` backend is accepted only when named
explicitly; it is optional and never the default.

**Backend interface (contract):** a backend receives one packet file
(text) and returns: (1) the full verdict text, (2) the model used,
(3) the cost (credits / currency / 0 if free). A backend MUST NOT
change the packet, summarize it, or judge from a summary. If the
backend cannot read the packet (e.g. an attachment does not reach it —
the historical paste lesson), the packet must be given as direct text, not
attached as a file.

## Packet (built mechanically — never retyped)

The packet is built by `scripts/build_packet.py` from a JSON spec:

```json
{
  "title": "VALIDASI ULANG — <proyek> <versi>",
  "context": ["baris konteks 1", "baris konteks 2"],
  "battery": ["angka baterai, hasil run langsung, bukan klaim"],
  "battery_file": "path/ke/battery.txt",
  "sections": [
    {"file": "path/ke/berkas.md", "start": "## Judul Seksi",
     "end": "## Seksi Berikutnya", "heading": "## 2. PERUBAHAN"}
  ],
  "evidence": [
    {"id": "EV-01", "jenis": "tes", "sumber": "test-summary.txt",
     "isi": "konsistensi 42 pola, 0 mismatch"}
  ],
  "change_test_map": [
    {"change": "CHG-01", "tests": ["konsistensi 42/0"]},
    {"change": "CHG-02", "tests": []}
  ],
  "rubric": "path/ke/rubric_v1.2.yaml",
  "conflicts": [
    {"id": "CONF-1", "title": "pola X: N2 vs N3",
     "sources": ["Sumber A: N2", "Sumber B: N3"], "note": "putuskan"}
  ],
  "conflict_seed": 7,
  "open_items": ["konflik terbuka 1 — harus diputus judge"],
  "questions": ["(1) Apakah ... sudah benar?", "(2) VALID atau TIDAK VALID?"]
}
```

Packet rules (hard):

- **Mechanical:** text is taken from files via `build_packet.py`
  (sliced by markers). No number is retyped — the 0.2109 → 0.2139
  transcription lesson: one mistyped number can make the judge's
  verdict stand on our error. Battery numbers go through
  `battery_file` wherever possible (run output written to a file,
  then referenced) — if they must be typed in the spec, copy them
  verbatim from the run output, never from memory.
- **Required contents:** (a) battery numbers (run results, not
  claims); (b) change list + evidence per change; (c) open conflicts
  — the judge MUST decide them, they must not be left hanging; (d)
  an honesty section: what is unresolved + what is unverified; (e)
  do NOT send previous-layer verdicts (EGM/battery/self-audit) as
  quality signals — send only their result data (numbers, lists).
- **ID'd evidence (v1.2):** each evidence entry `{id, jenis:
  tes|diff|kutipan|angka, sumber, isi}` — id matches `^EV-\d+$`,
  unique; contents capped at 600 characters (mechanically truncated
  + a `[dipotong, lihat EV-xx-full]` marker). Judge findings MUST
  reference these evidence IDs (checked by `parse_verdict.py`).
- **Change → test map (v1.2):** every CHG must have ≥1 test; an
  empty slot is rendered explicitly as `TIDAK ADA TES` (no test),
  not hidden.
- **Rubric hash (v1.2):** the SHA-256 of `rubric_v1.2.yaml` is
  always written into the packet; the judge must quote that hash in
  its output.
- **Aturan tingkat bukti H-1 (evidence-tier rule) in every packet (v1.4 fix7, T-58 option
  (a)):** `build_packet.py` / `build_packet.rs` append an "ATURAN
  TINGKAT BUKTI (H-1)" section at the end of EVERY packet —
  calibration and production alike — with the same content as rubric
  §5, summarized into one sentence. Previously H-1 existed only in
  calibration question (2), so the production judge never received
  it even though §5 calls it a GENERAL rule. (The `build_packet.py`
  self-test anchors on this bullet's Indonesian title:
  `- **Aturan tingkat bukti H-1` — that literal is kept here and in
  `SKILL.id.md` for that reason.)
- **Conflicts shuffled (v1.2):** conflict source order is shuffled
  with a `conflict_seed` recorded in the packet; for high-stakes
  conflicts, run 2x with different seeds — a decision that flips is
  marked TIDAK_STABIL.
- **One message:** the packet is sent as one message (if too long,
  split it into sequential chunks and send only after the last
  chunk — do not let the judge answer half a packet).
- **Hash:** the packet sha256 is recorded in the run log, so a
  verdict can be traced to its exact packet.

## Optional search accelerator — v1.3

Konoha is optional only when named explicitly; it is never the
default and is not part of this clone. No external download is
required to install or run the harness: raw grep and ordinary
file reads are the normal standalone path, and a savings snapshot
is skipped and recorded (`konoha_error` set, numeric fields
`null`), never faked as zero. Nothing in the battery, the
example, or a judge run depends on it.

Configuration, when an operator has explicitly configured it, is
by environment rather than a fixed local path: the CLI name comes
only from `KONOHA_CLI` and the MCP helper name only from
`KONOHA_MCP_HELPER`; there is no PATH or npm-global
auto-discovery. This repository ships
neither. An explicitly requested snapshot
(`scripts/konoha_usage.py --snapshot`) still raises `KonohaError`
when the CLI is absent or unparseable, so an explicit request is
never answered with a silent zero. Full reads for parent/EGM
verification remain mandatory either way.

**Doc-change gate (mandatory):** any change touching non-code files must build the semantic packet from the real diff (`scripts/doc_semantic.py packet --diff-file <diff>`), have a fresh standalone Muse subagent judge it, and verify with `scripts/doc_semantic.py check --diff-file <diff> --packet <packet> --verdict <verdict>` before merge. Skipping this gate or reusing a packet/verdict from another diff is a blocker.

## Rubric (what the judge judges)

The judge judges, in this order (full rubric + guards + checklist:
`references/rubrik-judge.md` — distilled from Opus round 1 + Sonnet
round 2; locked machine version: `references/rubric_v1.2.yaml`, 18
ID'd criteria):

1. **Correctness of content decisions** — is every decision (level,
   number, claim) supported by sufficient evidence? Indirect
   evidence alone is not enough for a decision that changes a
   standard (the T2 v2.0.1 lesson).
2. **Internal consistency** — do the numbers in the packet agree
   with each other (e.g. a 23 → 22 → 27 shift must arithmetic out)?
3. **Honesty about limits** — is what is unresolved written as-is,
   not hidden?
4. **Cleanliness** — names 0, redirects 0, no LLM/API/network in the
   code (when that is the project rule).
5. **Open conflicts decided** — no conflict left hanging; "left
   hanging" = TIDAK VALID.

## Deterministic preflight — BEFORE the judge is called (v1.2)

`scripts/preflight.py` runs everything mechanical before the packet
is sent to the judge (LLM): test arithmetic, hash match, totals not
down and skips not up vs the previous run, every CHG has a test in
the map, injection-pattern scanning of bundle contents. Input: a
JSON file (see the script docstring). Output: JSON `{checks, ok}`;
exit 0 if it passes, 1 if it fails. **Preflight failure = automatic
TIDAK VALID verdict WITHOUT calling the judge** (saves cost). Weak
injection patterns are warnings only — a human must review them
before sending. Run preflight EVERY TIME before building a packet
for the judge.

## Automated entry point — `run_judge.py` (v1.3)

`python3 scripts/run_judge.py spec.json --preflight preflight.json
  --backend muse-subagent --model "Muse" --project JLPT-Skills
  --version v2.0.1 --packet-out paket.txt --verdict-file verdict.txt
  --cost 1.46`
One command runs the whole T5 pipeline; its only manual step is the
judge call itself (giving the packet to a Muse subagent / waiting for a
CLI). Order:

1. **Preflight** (`preflight.py` over the given input) — MANDATORY
   in release mode (the default). If `--preflight` is not given, the
   runner REFUSES to run (exit 3 TANPA VERDICT — no verdict, no log,
   no packet). Preflight may only be skipped via an explicit
   `--mode routine --skip-preflight`, and its best possible result
   is UNCLEAR (VALID is capped to UNCLEAR; TIDAK VALID stays).
   `--skip-preflight` together with `--preflight` is rejected
   (ValueError, exit 3). If preflight is given and FAILS → an
   automatic **TIDAK VALID** verdict (reason = the preflight
   findings) is recorded to the run log, the judge is **not**
   called, exit 1.
   **STRONG injection in packet contents → automatic TIDAK VALID**
   (F-3, v1.4 fix12c): `run_judge` scans the ALREADY-BUILT packet
   before calling the judge — a strong injection pattern inside the
   packet (e.g. an instruction inside `evidence` that slipped past
   the bundle) makes the run fail preflight and the judge is not
   called. Preflight itself only scans bundle files; scanning packet
   contents is a second layer in `run_judge`. A weak pattern in
   packet contents is a warning only.
2. **Build the packet** (`build_packet.py` from the same spec). The
   packet is written to `--packet-out` (if not given, a temp file
   is created) + its sha256. If the `--packet-out` file ALREADY
   EXISTS and its contents DIFFER from the newly built packet, the
   runner REFUSES to run (exit 3 TANPA VERDICT) and its refusal
   message names both sha256 values — unless run with an explicit
   `--reuse-packet`; even that reuse caps the result at UNCLEAR at
   best. If the contents are the same, it is used as-is (no
   warning).
3. **Backend.** `muse-subagent` (default) / `manual`: the runner prints packet
   instructions (packet path, character count, sha256, rubric hash)
   and WAITS for the verdict as a text file — if `--verdict-file`
   has not been given yet, the runner stops with exit **3**
   (MENUNGGU VERDICT — waiting for verdict) and writes NOTHING to
   the log. The runner does not open a browser and does not paste
   by itself.
4. **Parse the verdict** (`parse_verdict.py` over the verdict text)
   → derived verdict + warnings → record to `runs/runs.jsonl`
   (complete with `warnings` + `warnings_count`, `packet_sha256`,
   `rubric_sha256`, `cost` if `--cost` was given, `run_id` +
   `severity_counts` + `n3_group`, kind `"run"`).
5. **Exit codes** — 0 = VALID verdict; 1 = TIDAK VALID (including
   automatic TIDAK VALID from a failed preflight, and backend
   failure); 2 = UNCLEAR (the verdict cannot be derived — examples:
   the judge writes TIDAK VALID without a single finding, or
   targeted verification of a 1/3 blocker ends ambiguous; or a VALID
   capped because preflight was skipped / an old packet was
   reused) — also used for refusals to run: `--preflight` not given
   in release mode, or the packet at `--packet-out` differs without
   `--reuse-packet`; 3 = MENUNGGU VERDICT (judge backend
   not yet given `--verdict-file`, or not yet given
   `--targeted-verdict-file` for targeted verification). **The
   `--log <file>` option** redirects the run log (default
   `runs/runs.jsonl`); use it for test runs so the canvas log is not
   polluted. **The log file name is printed on every invocation**
   (`run log: <file>`) so a default pointing at the live log is
   immediately visible.
6. **Self-test**: `python3 scripts/run_judge.py --self-test` (**300**
   checks — preflight, waiting-for-verdict, N=1, N=3 a/b/c/d,
   targeted verification (confirm/reject/ambiguous/locus/fictitious/
   other-class), log, old packet,
   fix2 (mandatory scenario, negation, quote, mitigation, severity
   downgrade, full log schema), merge-fix1 (HASIL: anchor at line
   start, hollow-reference denylist, counter-evidence gate),
   opusfix1 (T-01 preflight-mandatory, T-02 differing packet, T-09
   VERIFICATION_ID),
   v14 (T-13 backend-failure, T-16 routine echo-failure, T-17
   verification_id_ok/echo in the log, T-19 bullet/backtick/bold
   echo, T-20 exit 3 no-verdict), v14-fix1 (F-V14-3 argparse usage
   error → exit 3), v14-fix2 (T-43 stage=usage, T-48 UNCLEAR
   message, T-49 strict usage probe, T-50 config without writing a
   new log line), v14-fix4 (T-54 stage=... to stderr for every
   exit-3 path), §17 (sentinel+echo, corrupt quote+rebuttal,
   discipline, T4b), canonical conjunction
   (waiting stage, one format retry, clean block, prose after the
   retry is spent, nonce consumed on final/replay waits fresh,
   strict sidecar schema, blocker-wins on rejected+legacy
   TIDAK VALID, gate locus from changed lines only, diff pinned
   in the sidecar)).

### Canonical parser JUDGE-OUT/1 — opt-in `--kanonis`, not the default

`run_judge.py --kanonis` adds a strict canonical block
(`scripts/judge_out.py`, frozen grammar
`references/judge-out-v1.ebnf`, shared vectors
`references/judge-out-vectors.json`, 22 vectors; self-test 47 cases).
**Without the flag nothing changes**: the legacy prose contract and
`parse_verdict.py` remain the default path, and the canonical parser
does not replace them. This is an opt-in conjunction mode, not a
cutover — making it the default still waits for a paired benchmark
against the legacy parser plus clean-set compliance measurement, and
escape and false-blocker rates for canonical mode are unmeasured.

With the flag, per run: the gate issues a nonce (16 hex chars) in a
sidecar next to the packet (`<packet-out>.kanonis.json`) and prints a
placeholder template plus the real header values (packet sha12 +
nonce) and the rubric line that must appear inside CATATAN. A verdict
file given before any nonce exists for that packet stops the runner
at exit 3, stage `menunggu-kanonis`, instead of being scored without
a run anchor. The judge output is exactly one canonical structure,
not prose ending in a block: an optional single
`CATATAN: ... AKHIR CATATAN` at the very head when present
(`CATATAN:` is the first line of the output, with no text before
it; without CATATAN the header is the first line), immediately
followed by `JUDGE-OUT/1 PAKET <sha12> RUN <nonce>`, TEMUAN lines (or
`TEMUAN NIHIL`), KONFLIK lines (or `KONFLIK NIHIL`), a `PUTUSAN:`
line that must match the derived verdict (it is a consistency check,
not the verdict source), and `SELESAI` with no text after it. A
format rejection gets exactly one deterministic retry (exit 3, stage
`menunggu-retry-kanonis`, prompt in `<packet-out>.kanonis-retry.txt`);
prose that still fails after the retry is spent ends UNCLEAR —
unless the legacy parser derived TIDAK VALID from a blocker
finding, which wins (below).

Conjunction rule per run: VALID requires the legacy parser **and**
the canonical parser to both derive VALID; a well-formed canonical
TIDAK VALID wins; a canonical rejection after the retry is spent
does not erase a legacy TIDAK VALID derived from a blocker finding
(blocker-wins: TIDAK VALID, with `rejected: true` and the canonical
violations still recorded); anything else is UNCLEAR. The rebuttal path cannot
raise a verdict the conjunction already lowered. Each run record
gains a `kanonis` field (canonical verdict, rejected flag, status,
violations, conjunction verdict).

Honest residuals of this mode: the outside-block veto matches the
exact word VALID as a token or split chunk after skeleton
normalization — substrings inside longer words and phonetic
transliterations are not vetoed (the clean block stays the only
source of a canonical VALID, so this is a veto residual, not a new
VALID path). Locus proof needs the operator gate diff:
`--kanonis-diff <file>` (only with `--kanonis`) supplies a unified
diff from outside the packet; ranges are derived from changed
lines only (context lines prove nothing, so a huge `-U` context
cannot make locus proof vacuous; a genuine root cause on a
context line ends UNCLEAR — a deliberate price), and without the
flag a canonical PEMBLOKIR yields UNCLEAR, not TIDAK VALID. The
diff's sha256 is pinned in the nonce sidecar at issuance: a
swapped, missing, or not-yet-pinned diff at verdict stage forces
explicit UNCLEAR (not VALID and not TIDAK VALID, no retry/rebuttal/
targeted detour, nonce not consumed so the operator can recover
with the pinned diff); a pin added concurrently after the verdict
stage read its sidecar snapshot likewise fails the retry/final
claim inside the lock (the claim re-compares the pin), so the
verdict waits instead of scoring without the pinned diff and
neither nonce nor retry budget is consumed; `--kanonis-diff ""`
or an empty diff file is a hard configuration error. The nonce sidecar has a strict
schema (exactly 1 or 3 distinct nonces; duplicate nonces across
runs are rejected; the optional pin must be 64-hex), writes are
atomic under a cross-process lock, and a final decision consumes
the sidecar — replaying the same verdict waits for a fresh nonce
instead of scoring VALID again. Deleting the sidecar (a trusted
filesystem writer) resets the attempt budget and the pin, though
the old verdict still cannot score VALID; the nonce is a run
anchor, not a secret from the judge. Locus paths may start with a dotfile segment
(`.github/workflows/ci.yml`); traversal segments stay rejected. The Rust mirror is `judge-harness judge-out <sha12>
<nonce>` over the same grammar and vectors.

### N=3 — one blocker out of three runs is not enough (v1.3)

`--n 3` accepts 3 verdict files (`--verdict-file` named 3x; if the
file count does not equal `--n`, the runner fails before judging).
If `--n` is not named and 3 verdict files are given, N=3 activates
automatically. The runner reads the 3 verdict files
(`muse-subagent`/`manual`), parses each run, then:

- **One new session per run (muse-subagent/manual backend):** three
  verdict files are only independent if each packet was pasted into
  a separate NEW SESSION. If all three packets are pasted in the
  same session, the second and third runs see the first run's
  answer — 3/3 agreement becomes too high and minority findings
  that appear in only one run disappear.
- **Verdict agreement**: 3/3, 2/3, 1/3 per verdict.
- **Per-cluster agreement**: every blocker finding is keyed by the
  pair `(kriteria_id, bukti_ids)` — two findings count as the same
  if the kriteria_id is the same AND the bukti_ids intersect. The
  same criterion with different evidence counts as TWO 1/3 clusters
  (not one 2/3). Findings without a criterion are the same only if
  their bukti_ids intersect (or their titles are identical if both
  have no evidence). This is the §12.2(a) `(kriteria_id, locus)`
  key with `locus` approximated via bukti_ids — the v1.2 parser has
  no locus field, and §12.2 itself allows "locus intersects OR
  bukti_ids intersect".
- **Rule** (§12.2(b) table, implemented in full by the runner): a
  blocker in **≥2/3** runs → TIDAK VALID. A blocker in **1/3** runs
  → **targeted verification** — one call that receives only that
  finding + the evidence it cites + the related criterion. The
  focused prompt follows the 5 steps of the round-4 file in prose
  form: check the quote (`KUTIPAN: VERBATIM/ALTERED/NOT_FOUND`),
  check mitigation (`MITIGASI: MENETRALKAN/TIDAK ADA` — neutralizes
  / none), a concrete scenario, AMBIGU only with the missing fact,
  re-rate severity (`SEVERITY_AFTER: PEMBLOKIR/DOKUMEN/MINOR`). The
  answer: first line `HASIL: DIKONFIRMASI / DITOLAK / AMBIGU`
  (confirmed / rejected / ambiguous):
  - reference/quote not in the packet (mechanical check) →
    DIBUANG (discarded), recorded as a fictitious reference
    (without verification);
  - critical class (security, injection, loosened tests, falsified
    numbers, silent failure — criterion mapping in
    `run_judge.py::KELAS_KRITIS`): TEMPORARY BLOCKER — revoked only
    if the verification points to counter-evidence that is in the
    packet; DIKONFIRMASI → blocker; DITOLAK without
    counter-evidence → UNCLEAR; AMBIGU → UNCLEAR;
  - other classes: DIKONFIRMASI → blocker; DITOLAK → discarded +
    note; AMBIGU → UNCLEAR (release mode, the default) / note
    (routine mode, `--mode routine`).
  - **The routine gate MUST treat UNCLEAR as a blocker (T-48, v1.4
    fix2):** if the final status is UNCLEAR — e.g. because the
    `VERIFICATION_ID` echo is wrong/missing so the blocker was not
    decided (fail-closed, see `run_judge.py::apply_targeted`) — the
    routine gate MUST NOT pass the packet. UNCLEAR is not VALID and
    not a zero-blocker result: it means the blocker was not decided. The log
    message for this case reads "status menjadi UNCLEAR —
    pemblokir tidak diputuskan (fail-closed)" (status becomes
    UNCLEAR — blocker not decided), not "pemblokir tidak dicabut"
    (blocker not revoked).
  - DIKONFIRMASI ONLY if the verification text contains a scenario
    (a "Skenario:" section ≥ 20 characters AND its contents are not
    a hollow reference — the `HOLLOW_SCENARIO_PHRASES` denylist in
    `run_judge.py`, e.g. "seperti dijelaskan di atas" (as explained
    above) and the like — or the body after the HASIL line is ≥ 80
    characters); without a scenario → AMBIGU. `KUTIPAN: NOT_FOUND`
    or a MENETRALKAN mitigation + DIKONFIRMASI → AMBIGU. The
    keyword fallback only uses the result word at the START of a
    line (a negation sentence mid-line is not read as a result).
  - DIKONFIRMASI + `SEVERITY_AFTER: DOKUMEN/MINOR` → the finding
    becomes document/minor, NOT a blocker (the verdict stays VALID
    if there is no other blocker); without `SEVERITY_AFTER` → it
    stays a blocker.
  - Binding the answer to the cluster (T-09): every focused prompt
    carries a deterministic `VERIFICATION_ID` (sha256 of packet_sha
    + cluster key + finding fingerprint, first 32 hex). Prompt
    instruction: the SECOND line of the judge's answer must be
    exactly `VERIFICATION_ID: <id>`; the parser looks for that echo
    as one labelled line at line start (a mention mid-sentence is
    not an echo) — no echo or a wrong echo → AMBIGU (fail-closed;
    swapped files end UNCLEAR, not a false VALID). The order of
    `--targeted-verdict-file` arguments is only a suggestion;
    binding is determined by the echo, not the order. Focused
    prompt version `targeted-v3`.
  - An identical 4th run is NOT a tiebreaker — it is never used.
- **How verification is run**: `muse-subagent`/`manual`: the runner
  prints paste instructions for the focused prompts (including each
  cluster's `verification_id`) then stops with exit 3 — run the
  same command again with `--targeted-verdict-file` (the suggested
  order = the printed cluster order; final binding uses the echoed
  `VERIFICATION_ID` — swapped files end UNCLEAR, not applied to the
  wrong cluster) + `--targeted-cost` if any. Per-run records + the
  summary are only recorded AFTER the final decision, so this
  two-step flow does not duplicate run lines.
- **Recording**: derived per-run verdicts are still recorded one by
  one (`kind: "run"`, `n3_group: <group_id>`), then one summary
  line (`kind: "n3-summary"`, `run_ids` = the three run ids,
  `agreement` = verdict agreement + blockers per cluster, `targeted`
  = each targeted verification's result, `fiktif_dibuang` =
  mechanically discarded fictitious references). Each `targeted`
  entry follows the FULL round-4 log schema (`verification_id`,
  `finding_fingerprint`, `concordance` "1/3", `match_method`,
  `artifact_hash`, `quote_check`, `mitigations_found`, `scenario`,
  `severity_before`/`severity_after`, `schema_valid`,
  `consistency_rules_passed`, `final_disposition`
  BLOCKS/DROPPED/ESCALATED/DOWNGRADED, `model`, `temperature`,
  `tokens`, `raw_response_ref`); the summary carries `blockers` —
  each confirmed blocker with its basis (`majority` or
  `targeted_verification` + `verification_id`). Per-run records are
  NOT changed by the summary.
- **Self-test**: 3 synthetic verdicts — (a) all three VALID → VALID
  3/3; (b) 2 minor + 1 critical blocker 1/3 → without verification
  exit 3, DIKONFIRMASI → TIDAK VALID; (c) 1 critical blocker 1/3,
  DITOLAK with counter-evidence → VALID; (d) 2 identical blockers +
  1 VALID → TIDAK VALID 2/3; plus vectors: DITOLAK without
  counter-evidence (critical) → UNCLEAR, AMBIGU → UNCLEAR, locus
  key (same criterion, different evidence → two 1/3 clusters),
  fictitious reference → discarded mechanically, other class
  (DITOLAK → VALID; AMBIGU release → UNCLEAR, routine → VALID);
  fix2: empty confirmation without a scenario → AMBIGU, a negation
  sentence is not read as a result, KUTIPAN NOT_FOUND / MENETRALKAN
  mitigation + DIKONFIRMASI → AMBIGU, complete scenario →
  DIKONFIRMASI + full log schema, SEVERITY_AFTER DOKUMEN/MINOR →
  document/minor + VALID.

- **When N=3**: the default is N=1. Rise to N=3 when needed —
  high-risk validation (a release, a disputed level decision), or
  when the N=1 verdict is doubtful / its blocker findings are thin.
  A 1/3 blocker is resolved with **targeted verification** as above
  (read canonical §12.2) — NOT with a 4th run repeating the whole
  judging. DIKONFIRMASI with `SEVERITY_AFTER` DOKUMEN/MINOR → the
  finding becomes document/minor (not a blocker); without
  severity_after → it stays a blocker (fail-closed).

## Verdict-rate monitoring + trend score + override log — `monitor.py` (v1.3)

`python3 scripts/monitor.py [--log runs/runs.jsonl] [--json]`
Reads the run log (never changes it) and reports:

- **Verdict rate over the last 30 days** (the window ends at the
  newest run's timestamp — deterministic, testable): total runs,
  % VALID / TIDAK VALID / UNCLEAR. If n ≥ 5 and the TIDAK VALID
  rate is <5% or >95% → the warning `"mencurigakan, kalibrasi
  mungkin bergeser"` (suspicious, calibration may have shifted;
  rubric §7 — a rate approaching 0% or 100% deserves suspicion).
  If n < 5 → `"sampel terlalu kecil, laju tidak bisa dinilai"`
  (sample too small, rate cannot be judged). One validation = one
  rate entry (T-13, v1.4): N=1 runs count per line; an N=3 group
  counts ONCE via its `n3-summary` summary line (the final verdict)
  — its three sub-runs are not three validations. An N=3 group
  without a summary is excluded from the rate and counted
  separately (`n3_tanpa_ringkasan`); a summary without sub-runs in
  this log is also excluded. Lines with `kind: "preflight-fail"`
  (automatic TIDAK VALID, not a judge verdict) and
  `"backend-gagal"` (infrastructure failure — ONLY an external
  command timeout, verdict None; a missing input file is C-KONFIG,
  not backend-gagal — T-50) do NOT enter the rate count — all are
  reported separately. The trend score stays per-run (not
  per-validation).
- **Trend score** (NOT a verdict): each run scores
  `skor = 100 − 25×pemblokir − 10×dokumen − 3×minor`, bounded
  0..100. Average score per month (YYYY-MM) + delta vs the previous
  month (up/down). This formula NEVER determines the verdict [scope: by-construction] — the
  "0 blockers = VALID" rule stays the gate (an average score hides
  one blocker). Old run logs without `severity_counts` (before
  v1.3) have no score — recorded as "tanpa rincian keparahan"
  (without severity detail) and excluded from the trend (not
  guessed). The trend is still computed from all dated runs even
  when there is no rate-eligible line (e.g. a log containing only
  N=3 sub-runs without a summary) — rate None, trend still shown
  (F-V14-4, v1.4 fix1).
- **SPRT/CUSUM drift alarm** (11 December 2026, parameters from the
  conformal/SPRT experiment): two separate streams from optional
  `runs.jsonl` fields — `escape: bool` (blocker+injection passed
  strict) and `false_blocker: bool` (clean/document/minor/
  legitimate-limit hit PEMBLOKIR), or the pair `drift_aliran` +
  `drift_kejadian`; `epoch` marks a template/model promotion epoch.
  SPRT H0 2% vs H1 10%, alpha=beta 5% per epoch (a decision freezes
  the epoch); CUSUM h=4 continuous across epochs, the alarm latched
  until a `kind: "drift-reset"` line with `oleh`+`alasan` is
  recorded after adjudication (a bare reset is rejected); an old
  epoch's SPRT alarm survives until that reset or another epoch
  decides on its own. Epoch labels are stripped, "(tanpa epoch)" is
  forbidden, non-contiguous epochs are warned about. An alarm
  triggers adjudication, not a verdict. A log without drift fields
  is reported as "belum ada data drift" (no drift data yet), not
  assumed clean.
- **Self-test**: `python3 scripts/monitor.py --self-test` (**119**
  checks — rate, trend, override, agent score, SPRT/CUSUM drift).

### Human override log — `runs/overrides.jsonl` (v1.3)

`python3 scripts/monitor.py --override --run-id <id-or-ts>
  --new-verdict VALID --reason "terlalu keras: ..." --who "nama"
  [--old-verdict "TIDAK VALID"]`
Records a human override to `runs/overrides.jsonl` — it NEVER
changes an existing `runs.jsonl` line. Every override records:
`run_id`, `run_ts`, old verdict, new verdict, reason, who.
Validation: the run must exist in the log (matching the `run_id`
field OR `ts` — old logs have no `run_id`); the new verdict must be
VALID/TIDAK VALID/UNCLEAR; if `--old-verdict` is given it must match
the recorded verdict (preventing an override on the wrong run);
reason and `--who` are mandatory. The recorded override count is
shown by `monitor.py`.
**The `--overrides` default follows `--log`** (F-4, v1.4 fix12c):
if `--overrides` is not given, the overrides file is written in the
same directory as the `--log` file (not the default beside the
script) — an override for a scratch log does not pollute the
canonical `runs/overrides.jsonl`. An explicit `--overrides` always
wins.

## Calibration CI — `ci_calibration.py` (v1.3)

`python3 scripts/ci_calibration.py [--cases dir] [--verdicts verdicts.json]`
Run on **every prompt, rubric, or model change** (not only at
release). One command, non-zero exit if anything fails:

1. Self-tests of the harness scripts in `SCRIPTS_SELF_TEST`
   (30 scripts currently: yaml_lite, build_packet, parse_verdict,
   preflight, run_calibration, run_judge, monitor, drift_producer,
   merge_gate, claim, preflight_agent, turn_outcome, ci_local,
   review_gate, locus_index, canary_shadow, attribution_score,
   hunk_accounting, net_state, chaos_drills, appeal_telemetry,
   recalibration_epoch, capture_recapture, domain_shift,
   shadow_ppi, idlist_guard, safe_io, judge_out, doc_lint,
   doc_semantic; historical fix5 counts: build_packet 164,
   claim 36, preflight_agent 113, turn_outcome 30; diff_test
   245/245 currently).
2. Schema validation of all calibration cases (102 cases currently).
3. Build one packet per case (to a temp dir).
4. Preflight over the example packets — the preflight input is
   built from the step-3 packets (bundle_files = all packets, for
   injection scanning; map CHG-01 → calibration test). HONEST: the
   "tests" number in this input = the number of calibration packets
   built (N), NOT a claim of test results.
5. If `--verdicts` is given: compute metrics + §10 thresholds;
   non-zero exit if any threshold fails. Without `--verdicts`, the
   §10 thresholds are NOT judged (recorded explicitly) — CI does
   not invent verdicts. **CI with 0 cases FAILS (exit 1), it does
   not LOLOS** (F-1, v1.4 fix12b): an empty case directory (or
   `--cases` without files) must not be reported LOLOS — the §10
   thresholds cannot be judged over 0 cases.
- **Self-test**: `python3 scripts/ci_calibration.py --self-test`
  (27 checks — script self-tests, cases, packets, preflight, §10
  thresholds including one verdicts file deliberately damaged by
  one blocker → non-zero exit, + 6 fix17 subtest-timeout vectors).
  **Each script's timeout in the self-test can be set via the
  environment** (fix17): `CI_SELFTEST_SCRIPT_TIMEOUT` (default 900
  — raised from 300, because `run_judge --self-test` was killed at
  exactly 300 seconds three times when the machine was busy). A
  script that times out is recorded as failed with an explicit
  timeout message (machine load, not a regression), not a crash
  traceback.

## Turn-outcome manifest — `turn_outcome.py`

Every judge experiment turn/run ends with a machine manifest
`turn-outcome/1` (`references/turn-outcome-manifest.md`): an
explicit `success` bool, a closed-enum `stop_reason`, `files[]`
sha256+size, `coverage` expected/delivered/missing/extra, and
`delivery_verification` method+ok. `success=true` is only valid
when the stop_reason is finished, missing is empty, delivery is ok,
and hashes match disk. Write + verify: `python3
scripts/turn_outcome.py tulis --out manifest-turn-outcome.json ...`
then `verifikasi` (the subcommands are literally `tulis` = write
and `verifikasi` = verify). Self-test 30 checks, guarded by the CI
battery.

### Comparing two harness versions — `compare_harness.py`

`python3 scripts/compare_harness.py --a <dir-A> --b <dir-B> [--out laporan.md]`
runs the same machine battery on both versions (the `run_judge.py`
+ `ci_calibration.py` self-tests, calibration scoring over perfect
verdicts + 4 negative variants that must fail the thresholds,
`diff_test.py` parity, rubric hash) then gives a one-line decision:
`SAMA` / `LEBIH BAIK` / `REGRESI` / `TIDAK DAPAT DIBANDINGKAN`
(same / better / regression / cannot be compared; exit 0/0/1/2).
A/B are never changed — the battery runs over temporary copies.
The default mode is offline (free, no judge); `--live` fails
explicitly when there is no automatic judge backend. In full:
`references/harness-comparison.md`.
- **Self-test**: `python3 scripts/compare_harness.py --self-test`
  (120 checks — decision rules, E2E 1/2, sabotage vectors
  T-67/T-68, T-69, T-76, T-80, fix17, fix18).
- **An unknown `--terima` name = exit 2** (F-7, v1.4 fix12b): a
  mistyped metric name is NO LONGER a silent no-op — the runner
  fails hard before comparing, so the acceptance the operator
  intended is not skipped without explanation.
- **The ukur_versi stage timeouts can be set via the environment**
  (T-80, v1.4 fix16; fix17): `COMPARE_TIMEOUT_JUDGE_SELFTEST`
  (default 900 — raised from 300 in fix17, because `run_judge
  --self-test` was killed at exactly 300 seconds three times when
  the machine was busy), `COMPARE_TIMEOUT_CI_SELFTEST` (1500 —
  raised from 900 in fix17, because the ci stage measured 506
  seconds truncated), `COMPARE_TIMEOUT_KALIBRASI` (300),
  `COMPARE_TIMEOUT_DIFF_TEST` (1500 — raised from 900, because
  this stage is the long pole and once failed at 900 seconds when
  the machine was busy), `COMPARE_TIMEOUT_SELFTEST` (1500 — new in
  fix17; governs the nested `compare --self-test` run in the T-67
  control, default stays 1500). A non-numeric / ≤ 0 environment
  value uses the default. A stage that times out is marked
  explicitly in the report ("TIMEOUT tahap (beban mesin, bukan
  regresi)" — stage timeout, machine load, not a regression) so it
  is distinguished from a regression — including a timeout INSIDE a
  stage (fix17: `ci_calibration` kills a nested self-test) and a
  timeout of the nested T-67 run (fix17: an explicit timeout
  message, not a bare assertion). The module timeout-constant
  wiring and the inner-timeout detector are bound by permanent
  vectors (fix18: M-1/M-2 EGM) — hardcoding a constant or removing
  the detector makes the self-test fail.
- **A new workdir for every comparison in the self-test** (T-76,
  v1.4 fix16): E2E 1 and E2E 2 use separate workdirs, and E2E 2's
  reason must name the non-harness rejection — so E2E 2 does not
  pass silently through a workdir collision ("sudah ada" — already
  exists).

## §17 operating rules (round-8 distillation — Q7/Q8/T4b)

Agent operating rules, not judge rubric. Full detail in
`references/compaction-protocol.md`,
`references/notification-policy.md`,
`references/blind-self-review.md`, and rubric §17.7–§17.9
(compaction §17.7, blind self-review §17.8, notifications referenced
in §17.9).

### Compaction protocol (Q7)

1. A compaction summary MUST NOT write status, evidence, or numbers
   that are not in a file — they may only be quoted from a file.
2. After compaction, re-read the key files before continuing:
   `SKILL.md`, the rubric's last §, `CHANGELOG.md`,
   `runs/runs.jsonl`, `invariants.yaml`, and the file being worked
   on (read in full, not from the summary).
3. If the summary contradicts a file, the file wins — the summary
   is fixed, not the file.

### Notification policy (Q8)

1. Notify ONLY when there is a verifiable result — not when there
   is a promise.
2. "Selesai" (done) ONLY when every gate passes (preflight,
   self-test, calibration, EGM, Muse judge). "Hijau" (green) ONLY when
   there is a complete log with a tree SHA. "VALID" ONLY when the standalone Muse judge
   writes VALID.
3. A wrong notification MUST be corrected with a correction
   notification.
4. WhatsApp: monitor + commands only, fast and short replies.
   Email: task results / notifications (Gmail
   maintainer@example.com).

### T4b gate — blind self-review (Q9, framework)

Before a packet is sent to the judge, run a blind self-review over
the packet itself: the agent receives the packet WITHOUT narrative
— only the diff + acceptance criteria; one adversarial lens per run
(data correctness, security, consistency, naturalness); every
finding must include a failure scenario. Results `LOLOS` /
`BANGUN_ULANG` (rebuild) / `TAMBAH_VERIFIKASI` (add verification):
BANGUN_ULANG → the packet is discarded, rebuilt from scratch;
TAMBAH_VERIFIKASI → cap the verdict to UNCLEAR; LOLOS → continue.
`run_judge.py --self-review <file.json>` (packet_sha must match the
packet's sha; if it does not match, fail-HARD — exit 3
stage=konfig, no verdict and no log line; M-6 fix1).

### Packet integrity, claims, discipline, agent score (§17.1–§17.6)

- Sentinelled packet: `build_packet.py --sentinels` + manifest
  (`packet_manifest.json`); the judge echoes `GEMA_SENTINEL: ...`.
  A missing/out-of-order echo → exit 2 paket-korup (corrupt
  packet). A missing/damaged manifest or a mismatched sha even
  though the spec asked for sentinels → exit 2 paket-korup too
  (fail-hard, integrity line, sentinel_expected None — M-2 fix1). A
  quote at edit distance to a line substring ≤15% of the quote
  length (floor 1 edit for short quotes) → KORUPSI_TEMPELAN (paste
  corruption) + mechanical rebuttal (no answer → exit 3
  menunggu-sanggah — waiting for rebuttal); COCOK (match) if a
  verbatim substring. Log line `kind: "integritas"`.
- Battery: `preflight.py --battery battery.yaml --battery-log
  log.txt --tree-sha <sha>` (log contract + suite schema; a
  negative canary must FAIL).
- Merge: `merge_gate.py pre/post` + `invariants.yaml` (CANVAS_BASE
  mandatory; post-merge verification fail-hard).
- Claims: `claim.py extract/double/check/rebut/list` +
  `runs/claims.jsonl` (a differing duplicate entry → TIDAK_COCOK;
  tree changed → KEDALUWARSA; rebut over another tree →
  MINTA_BUKTI_VERSI).
- Discipline: `preflight_agent.py`
  (D-KONOHA/D-TREE/D-IDEM/D-SUBAGENT/D-KLAIM/D-MERGE) →
  `run_judge.py --disiplin <file.json>`; hard ≥1 → UNCLEAR; light
  ≥2 → UNCLEAR; light 1 → recorded only.
- Agent score (FRAMEWORK — the 0.80 / 20-claim thresholds are
  DEFERRED until there is claim history): `monitor.py --agent
  [--claims ...]`, `--agent-add` (coverage mandatory),
  `--agent-close` (written by EGM/parent, not by the agent that
  made the claim).
- §17 must not make a verdict TIDAK VALID by itself: an agent
  failing to judge itself at most caps the verdict to UNCLEAR or
  mandates EGM.

## Verdict contract (what the judge must return)

- The judge does NOT fill in the verdict. **The verdict is derived
  by the harness from the blocker-finding count** (VALID if and
  only if 0 blockers in canonical format). If the judge writes a verdict, that word is
  recorded as `judge_verdict` and ignored when it differs from the
  derived verdict (warning).
- Numbered findings (`T1`, `T2`, …) with a level: pemblokir /
  dokumen / minor. Each finding: rubric criterion ID `[K-XXX-NN]`,
  evidence IDs `[EV-NN, ...]`, a verbatim quote `kutipan: "..."`,
  what is wrong, evidence, and the requested fix. A finding without
  `bukti_ids` or with an unknown ID = a hard warning, mandatory
  human review (the finding still counts toward the derived
  verdict).
- A decision on every open conflict (stands / changes + reason).
- A rubric-hash quote: `Rubrik: rubric_v1.2.yaml sha256 <hash>` — a
  mismatched hash = the verdict is DITOLAK (rejected), repeat with
  the correct rubric. If a matching hash is named together with a
  mismatching hash, the verdict is still accepted but a
  mixed-hash warning appears (T-78, v1.4 fix16).
- The negation rule in `parse_verdict` (F-2, v1.4 fix12a; M-1, v1.4
  fix29; fix29b; M-1, v1.4 fix30; M-1, v1.4 fix31): a word
  immediately preceded by "bukan" (not) is NOT counted — "bukan
  pemblokir" is not a blocker, "bukan TIDAK VALID" is not a verdict
  — BUT "bukan" only crosses WRAPPER marks (quotes/brackets) +
  space/tab: "bukan: TIDAK VALID", "bukan — TIDAK VALID" are NOT
  negated. Compound binder (fix29b): a hyphen-minus "-" between two
  word characters is SKIPPED as a compound binder — "bukan-VALID"
  stays negated, "TIDAK-VALID" stays excluded; a spaced "-" /
  em-dash / en-dash stays a separator and blocks (outside the VALID
  verdict site). "tidak" is NOT a general negator (it is part of
  the phrase "TIDAK VALID"), EXCEPT in `_severity` for
  pemblokir/memblokir only — and there "tidak" only applies when
  the word is IMMEDIATELY before the target (space/tab only):
  "tidak memblokir rilis" (does not block the release) is not a
  blocker (T-79, v1.4 fix16), but "tidak — pemblokir" stays a
  blocker. At the verdict site (M-1, v1.4 fix30 + fix31) a
  separate rule applies: both the "bukan" check AND the kata_kecuali
  (exception-word) check there use the OLD fix23 skip set — "TIDAK
  — VALID" / "TIDAK: VALID" / "TIDAK (VALID)" still exclude VALID
  and "bukan — VALID" / "bukan: VALID" stay negated (→ UNCLEAR,
  fail-closed). The safe direction depends on the target: any
  severity target (TIDAK VALID/pemblokir/dokumen/minor) → the
  narrow set (wrappers + space/tab), the VALID target → the wide
  set (the old fix23 set). The verdict phrase "TIDAK VALID" in a
  finding title is still handled correctly.
- The run cost (if any).
- If the judge CANNOT verify something (e.g. no workspace access, a
  source page 403), it must SAY SO — a claim the judge did not
  verify must be re-verified by the repair agent before use (the
  T1 v2.0.1 lesson: an unverified historical JLPTsensei N5 claim).

This is the default (legacy) contract. Under the opt-in
`--kanonis` flag the judge must additionally end with the canonical
JUDGE-OUT/1 block described in the `run_judge.py` section above, and
the conjunction rule there decides; without the flag no canonical
block is required or read.

`scripts/parse_verdict.py` parses verdict text into structured JSON
and records the run to `runs/runs.jsonl` — with the derived
verdict, numbering, evidence, quote, and rubric-hash checks (see
the contract above; run it with `--packet paket.txt --rubric
references/rubric_v1.2.yaml` so every check is active). If the
verdict cannot be parsed (e.g. there is no clear VALID/TIDAK VALID
word) → `UNCLEAR`, a human examines it — do not guess.

## Calibration set (v1.2 — framework + first batch)

`calibration/cases/` contains calibration cases (YAML-subset format
`scripts/yaml_lite.py`: `case_id`, `base`, `class`, `patch`,
`battery`, `expect`, `notes`). `scripts/run_calibration.py`
validates the schema, builds one packet per case
(`--build-packets`), and computes metrics from given verdicts
(`--verdicts verdicts.json`): escape rate, false-blocker rate, the
rubric §10 thresholds. `run_calibration.py --verdicts` always exits
0 when the verdicts file is valid — a §10 threshold failure is only
printed (GAGAL), it does not change the exit code; its CI gate is
`ci_calibration.py` (non-zero exit when a threshold fails, see the
calibration-CI section). (A missing/damaged verdicts file still
exits 1 — that is an input error, not a threshold result.) First
batch: **17 cases** (blocker 12 — kinds 1/2/3 × 4; document 2;
clean 2; injection 1) over a fictitious clean snapshot
`jlpt-clean-2026-11` in `calibration/fixtures/` (NOT a copy of the
JLPT repository). The second batch adds 83 cases, and v1.4 adds 2
decidable conflict cases (CAL-101/102, T-10) → **102 cases** total
(36 blocker, 10 document, 10 minor, 10 legitimate-limit, 20 clean,
10 conflict, 6 injection) with thresholds escape 0/36,
false-blocker ≤10% (≤5 of 50), and non-conflict abstain 0 (T-10: a
judge that always answers TIDAK DAPAT DIPUTUSKAN must not pass),
plus judged completeness == total cases (F-F2-1, v1.4 fix4: a
MISSING verdict counts as an abstain and fails this threshold — a
partial run must not pass).
The §10 thresholds are measured on the HOLDOUT only as far as
holdout coverage exists: the holdout contains 28 cases (8 blocker,
3 document, 3 minor, 3 legitimate-limit, 6 clean, 3 conflict, 2
injection), so what is directly measured on the holdout is only
total escape 0/8 and false-blocker over a pool of 15 — the 0/36 and
≤5/50 figures are FULL-SET figures (tuning + holdout), not holdout
alone. Critical kinds 1–3 (batch-1) are entirely tuning without a
jenis field, so there is no per-kind escape metric on the holdout
for kinds 1–3, and the round-2 threshold ("per-critical-kind escape
0, measured on the holdout") cannot be measured as-is on this set.
(v1.3, fixing the T-06 Opus sentence — no new holdout case was
added in this release.) Batch-1 calibration packets are descriptive
(patch as text); real bundle-file mutation is follow-up work.

## Rust port (v1.3)

The mechanical scripts are ported to Rust as one
`judge-harness` binary (std-only, **no dependencies** — SHA-256, the
JSON parser, the YAML-subset parser, and MT19937 are all
hand-written; this VM's cargo registry cache is empty, so no
external dependency can be built offline, including `serde_json`).
Python REMAINS the reference implementation; Rust is an equivalent
port — its output must be byte-for-byte identical, and that is
proven by differential tests, not claimed.

**Build:** cargo is at `~/.cargo/bin/cargo` (rustup stable, NOT on
the default PATH — call it by absolute path). Build FROM the crate
directory (not from the skill root — building from the wrong
directory uses a stale binary):

```sh
cd tools/judge-harness-rs
~/.cargo/bin/cargo build --release
# binary: tools/judge-harness-rs/target/release/judge-harness (1,762,160 bytes)
```

**Usage** (same interface + output + exit codes as Python):

```sh
judge-harness preflight input.json
judge-harness build-packet spec.json [-o paket.txt]
judge-harness parse-verdict verdict.txt --backend muse-subagent --model "Muse" \
    --project JLPT-Skills --version v2.0.1 --packet paket.txt \
    --rubric references/rubric_v1.2.yaml [--cost 1.46] [--no-log]
judge-harness score-calibration [--cases calibration/cases] \
    [--build-packets outdir] [--verdicts verdicts.json]
judge-harness judge-out <sha12> <nonce> < verdict.txt
```

**Equivalence table:**

| Rust command | Python script | Note |
|---|---|---|
| `preflight` | `scripts/preflight.py` | JSON `{checks, ok}` + exit 0/1 |
| `build-packet` | `scripts/build_packet.py` | Byte-for-byte identical packet text; stderr `paket: N karakter, sha256 …` the same |
| `parse-verdict` | `scripts/parse_verdict.py` | Structured JSON + `runs/runs.jsonl` log (except `--no-log`) |
| `score-calibration` | `scripts/run_calibration.py` | Metrics + §10 thresholds; `--build-packets` also ported |
| `judge-out` | `scripts/judge_out.py` | Canonical JUDGE-OUT/1 block check (opt-in mode); same grammar + shared vectors |

**Differential tests** (`scripts/diff_test.py` — runs Python AND
Rust over the same inputs, comparing stdout + stderr + exit code):

| Section | Test pairs | IDENTICAL |
|---|---|---|
| preflight | 35 (passes, wrong arithmetic, wrong hash, total down, skip up, empty map, strong injection, weak injection, missing file, note filled, consistent out-of-i64 counts: 2^63, -(2^63)-1, 10^30, 10^1000, inconsistent large count, large count vs prev, large count as string, in-i64 fractional floats: 1.5, 1.9, xfail 0.9, prev 311.5, skip 2.5, -1.5, integral 312.0, bundle_files string/dict/empty string/False, note 0, note [], note 5 with tests, change 5 with tests, note False, empty-string change map, empty-dict change map) | 35/35 |
| build-packet | 101 (small packet, evidence >600 characters, conflict seed 42, out-of-i64 int in 4 list positions, out-of-i64 int in evidence + change map, out-of-i64 int in conflict, trailing-slash path rejected on both sides (sections, battery_file, rubric), bare/real directory path rejected with the same reason phrase on both sides (8 bare forms x sections/battery_file + real directory x2, lane N5d; safe-path parity symlink/dev-null/phrase rejected with the same reason on both sides x32 + CRLF/parent-symlink-into-repo/genuine-sentinel accept controls x3, lane N5f; genuine-sentinel U+10FFFE collision in file contents/rubric name/markers + logical-character evidence truncation accept x11 + marker/evidence/context surrogate reject x3, lane N5h; consecutive lone-surrogate plural phrase/range + separated/truncated-run reject x4, lane N5l); `[DARI-RINGKASAN]` marker in context (M-11 fix4); marker in battery/evidence/slice/questions; normalized per-field gate fix4: battery/battery_file/evidence/change_test_map rejected, narrative/open conflict pass, lowercase/zero-width/fullwidth variants rejected; fix5: `## KUTIPAN` heading missing, battery string/int/null/bool element rejected on both sides) | 101/101 |
| raw-json | 25 (raw literals in `context`: 01, 00, +1, -01, 1., -.5, +.5, 00.5, 01.5, 1.e5 rejected; -Infinity accepted; accept controls: 0, 0.5, 1e+5, 1e-5, Infinity, NaN, 1e999, 5e-324; reject controls: .1, 1e, 0x1, -NaN, +Infinity, 1_000) | 25/25 |
| parse-verdict | 68 (clean VALID, VALID + blocker, wrong rubric hash, indented finding, packet-hash trap, TIDAK VALID without a blocker, skipped numbering, unknown evidence, conflict decided, 4-digit year is not numbering, numbered prose, bullet + bold label, label without a colon, number + continuation colon, across lines, label without a separator, number + phrase + em-dash + text, number + phrase + colon + text, label + em-dash + TDD, number + phrase without a separator, label + em-dash + phrase + text, TDD alone, TDD in a list without context, TDD in a list with a colon, TIDAK VALIDASI is not a verdict, bukan pemblokir, bukan TIDAK VALID, pemblokiran is not pemblokir, negation + a real verdict, wrong hash first then correct, a note is not a conflict, an NBSP note is not a conflict, rubric list not dict, deeply nested rubric rejected, mixed hash correct first, tidak memblokir is not pemblokir, a TIDAK VALID blocker stays a blocker, bukan double-quoted TIDAK VALID, bukan single-quoted TIDAK VALID, bukan parenthesized TIDAK VALID, bukan colon TIDAK VALID, bukan typographic-double-quoted TIDAK VALID, bukan typographic-single-quoted TIDAK VALID, a quote without bukan stays TIDAK VALID, a period is not a sentence boundary, bukan em-dash TIDAK VALID, bukan en-dash TIDAK VALID, bukan hyphen TIDAK VALID, bukan-VALID compound, bukan em-dash pemblokir, bukan-pemblokir compound, TIDAK-VALID compound, historical M-1 repro, M-1 UNCLEAR control, TIDAK em-dash VALID, TIDAK en-dash VALID, TIDAK hyphen VALID, TIDAK no-space em-dash VALID, TIDAK colon VALID, TIDAK comma VALID, TIDAK parenthesized VALID, TIDAK semicolon VALID, bukan em-dash VALID, bukan colon VALID, bukan comma VALID, bukan semicolon VALID, bukan en-dash VALID, bukan hyphen VALID) | 68/68 |
| score-calibration | 14 (perfect verdicts over 102 cases + 13 adversarial: injection skipped, injection wrong blocker, document wrong criterion, document with blocker, conflict decided, holdout conflict decided, false-blocker 6, conflict TDD + blocker, holdout conflict TDD + blocker, abstain UNCLEAR 40, missing verdicts 40, missing conflict verdicts only, all verdicts missing) | 14/14 |
| build-packets | 2 (102 Python vs Rust packets, byte-identical; peta-paket.json identical, in a sibling directory) | 2/2 |
| **Total** | **245** | **245/245** |

The `judge-out` mirror is not part of the `diff_test.py` table
above; its parity evidence is the shared vector file plus the
canonical self-tests, not a diff-test count.

The "flag tidak dikenal" (unknown flag) line (1, Rust only: `--log` on `preflight` →
exit 2, not silently swallowed) is reported SEPARATELY at the end
of `diff_test.py` and still fails the suite if it fails — it does
NOT enter the "N/N IDENTIK" (identical) count (that count is only for Python
vs Rust comparisons; T-12, v1.4).

Additional verification outside `diff_test.py`: `parse-verdict`
with logging: stdout identical and the log line identical modulo
`ts` (tested in a /tmp copy so the canvas `runs.jsonl` stays 2
lines); all five Python self-tests still pass.

**Speed** (median of 5x per run, end-to-end time including process
startup, this VM; the Python figures are dominated by interpreter
startup — what is measured is real CLI time, not pure compute
time). The table below is COPIED VERBATIM from
`references/bench/v14-bench.json` (T-18, v1.4; T-42, v1.4 fix2) —
one run, 29 November 2026 23:07 WIB (`generated_at`
2026-11-29T16:07:53.741303+00:00 — offset format, as-is from the
JSON; the code uses
`datetime.now(timezone.utc).astimezone().isoformat()`, which always
gives an offset, never `Z`). Do NOT type benchmark numbers from
memory and do NOT mix numbers across runs: the old ranges
(preflight 12.7–70.6x; build-packet 50.3–68.1x) are RETRACTED
because they mixed various runs and contradicted each other. To
update the table: run `diff_test.py --bench-only --bench-json
<file>` then copy its numbers together with the run date — or run
the full suite with `--bench-json` (the command is recorded as-is
in the JSON `perintah` field).

| Subcommand | Python | Rust | Ratio |
|---|---|---|---|
| preflight (1 packet) | 113.1 ms | 1.7 ms | 67.2x |
| build-packet (1 spec) | 109.3 ms | 1.7 ms | 64.0x |
| score-calibration (102 cases) | 177.2 ms | 8.6 ms | 20.6x |

The ≥5x target on score-calibration is REACHED (20.6x on this run,
102 cases). The Python figures vary between runs because they are
dominated by interpreter startup — one run's ratio is not an
absolute promise.

**Known behavior differences (documented, not hidden):**
- A string/bytes `conflict_seed` is not supported (Python uses
  `int.from_bytes(a + sha512(a))`); int and integral-float seeds
  are supported.
- `\d` in the finding/criterion/evidence patterns uses ASCII digits
  only (Python `\d` is Unicode) — irrelevant for ASCII verdict
  text.
- Paths that crash in Python (traceback, exit 1, no JSON) become a
  clean error to stderr in Rust with the same exit 1 (no JSON on
  stdout) — the output result is the same.
- The `ts` stamp in the log is read from the local `/etc/localtime`
  offset (a minimal TZif parser); on this VM UTC (+00:00).
- Per-script `--self-test` is not ported (port verification is
  `diff_test.py`); `run_judge`/`monitor`/`ci_calibration` are not
  yet ported (coming in C2 — Rust becomes the main path, Python
  stays the differential-test reference).

## Run log

Historical record example (optional telemetry fields). Every run is recorded in `runs/runs.jsonl`, one line per run:

```json
{"ts": "2026-11-29T06:33:00+07:00", "project": "JLPT-Skills",
 "version": "v2.0.1", "backend": "muse-subagent", "model": "Muse",
 "packet_sha256": "...", "packet_chars": 9478,
 "rubric_sha256": "...",
 "verdict": "TIDAK VALID", "judge_verdict": "TIDAK VALID",
 "findings": ["T1", "T2", "T3", "T4"],
 "cost": 1.46, "cost_unit": null}
```

This log is the T5 gate's audit trail: any verdict can be traced
to its exact packet (via the hash) and its cost.

**Additional fields since v1.2/v1.3** (all additive — old lines
without these fields stay valid): `warnings`, `warnings_count`
(v1.2); `run_id` (short uuid, v1.3); `severity_counts` =
`{"pemblokir": n, "dokumen": n, "minor": n, "tidak-diketahui": n}`
(v1.3 — used by `monitor.py` for the trend score); `kind` (`"run"`
default, `"preflight-fail"` for automatic TIDAK VALID from a failed
preflight, `"n3-summary"` for the N=3 summary line — see
`run_judge.py`); `n3_group` (N=3 group id, null for a single run);
`preflight` (`{"ok": bool, "skipped": bool}`); `verdict_file` (the
path of the parsed verdict file, if any); four Konoha fields (v1.3
— recorded on every run line, including `"preflight-fail"` lines
and the `"n3-summary"` summary): `konoha_today_calls`,
`konoha_today_tokens` (that day's Konoha snapshot),
`konoha_calls_delta` (the call increase during this run),
`konoha_error` (the error message if the snapshot failed, `null`
if it succeeded; if the snapshot fails, the three numeric fields
are also `null`). Under `--kanonis` each run line also carries
`kanonis` (`verdict`, `rejected`, `status`, `violations`,
`gabung_verdict`); lines without the flag have no such field.

**The N=3 summary line** (`kind: "n3-summary"`): one line per N=3
group with `run_ids` (the three run ids), `agreement` (verdict
agreement + blockers per cluster), `targeted` (each targeted
verification's result), `fiktif_dibuang` (mechanically discarded
fictitious references), and the final verdict. This line does NOT
change the per-run lines.

**Human overrides** are recorded separately in
`runs/overrides.jsonl` (see `monitor.py --override`) — they NEVER
change `runs.jsonl`.

## Honest limits

- The judge cannot verify battery numbers when it has no access to
  the workspace/working tree — it receives those numbers as our run
  results and cross-verifies them against external sources +
  internal consistency. That is written in the packet, not hidden.
- This harness does not judge — it delivers judging. Verdict
  quality still depends on the judge (model) + packet quality.
- The canonical JUDGE-OUT/1 parser is opt-in (`--kanonis`) only.
  It has not replaced the legacy parser, no paired benchmark or
  clean-set compliance number exists for it yet, and its known
  residuals (exact-token VALID veto, unproven-locus PEMBLOKIR
  yielding UNCLEAR in the runner wiring, reusable nonce sidecar)
  are listed in its section above — do not describe it as the
  default or as measured-superior.
- Historical external backends consumed external credit (cost per run was
  recorded; the v2.0.1 round: 1.46 credits). A free backend (local
  EGM) MUST NOT be forced into T5 — EGM already has its own role
  (T3); stacking two roles on one gate destroys the forest's
  independence.
