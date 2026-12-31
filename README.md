<div align="center">

# muse-harness

**Quote-verified triage for LLM-judge findings, for one operator.**

[![CI](https://github.com/KuroriShizuri/muse-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/KuroriShizuri/muse-harness/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![Runtime dependencies: none](https://img.shields.io/badge/runtime%20dependencies-none-brightgreen.svg)](pyproject.toml)

</div>

`judge.py` is a single-file tool that sits between one LLM judge and one
human operator. The judge reads a git commit range and reports findings;
the tool then checks every quoted piece of evidence in those findings
against a diff it computes itself from git objects, before the operator
reads anything. What you get back is a short, evidence-tiered list — not
a verdict, and not a merge decision.

> [!IMPORTANT]
> **This is a triage aid, not a production or security gate.**
> A verified finding means its quotes really exist in the diff, not that
> the finding is correct. An empty list means the judge reported nothing
> it could quote, not that the change is safe or mergeable. `VALID`
> means the recorded judge reported no quotable blocker on that diff —
> nothing more. The operator still reads the diff.

## How it works

```mermaid
flowchart LR
    A[Git range<br/>base..head] --> B["package<br/>diff computed from<br/>git objects"]
    B --> C[One LLM judge<br/>findings + narrative]
    C --> D{Quote verification<br/>verbatim, unique,<br/>in the cited hunk}
    D -->|all checks pass| E[VERIFIED]
    D -->|quotes real,<br/>one tier rule missed| F[QUOTE-EVIDENCED]
    D -->|fabricated / too short /<br/>exact duplicate| G[REJECTED]
    E --> H[Operator reads<br/>the short list]
    F --> H
    G -.->|hidden unless<br/>--show-rejected| H
```

Key mechanics:

- **The diff comes from git objects, never the working tree.** Display
  options are pinned centrally, so `.gitattributes`, local git config, or
  `GIT_*` environment variables cannot quietly hide changed content.
  Binary blobs, submodules, and Git LFS pointers are flagged as
  unproven instead of being silently skipped; non-UTF-8 content is
  shown with explicit byte markers.
- **Two-file judge contract.** Findings go in a closed slot grammar;
  free-form explanation goes in a separate narrative file. Narrative
  prose is printed in full for the operator but never machine-judged,
  so a warning buried in prose cannot be filtered away — and cannot
  raise a result either.
- **Verdicts are derived, not trusted.** If the judge writes `VALID`
  while a verified blocker exists, the tool overrides it. One format
  error holds the result at `UNCLEAR` instead of passing silently.
- **Severity stays the judge's call.** The tool sorts evidence, not
  truth. In the measured corpus, real defects also arrived as `Minor`
  or `Document` findings — read the whole list.
- **Everything is logged.** Each run appends one line to
  `judge-runs.jsonl`: both SHAs, judge model and version, verdict,
  findings, errors, any override with its written reason, and hashes of
  the judge files. Overrides never launder the original verdict.

## Quick start

Requires Python 3.10+ and git on `PATH`. No runtime dependencies.

```bash
# From a fresh clone: run the tests and the end-to-end example
python3 -m unittest discover -s tests
python3 examples/run.py

# Or install the tagged release
pipx install git+https://github.com/KuroriShizuri/muse-harness@v1.2.0
muse-harness --version
```

The wheel contains only `judge.py`; the sdist also carries the tests.
Releases are on GitHub Releases — this tool is not published to PyPI,
because one operator and one file do not need an index.

## Triage workflow

```bash
# 1. Build the triage prompt for a commit range
python3 judge.py package --triage --repo ~/project --base main~3 --head main \
    --write prompt.txt

# 2. Give prompt.txt to one LLM judge. Save its two outputs:
#    findings.txt (closed-slot findings) and narrative.txt (per-finding notes)

# 3. Tier the findings by quote evidence, then read the list
python3 judge.py triage --repo ~/project --base main~3 --head main \
    --findings findings.txt --narrative narrative.txt \
    --judge "MODEL VERSION" --json triage.json
```

`--base empty` reviews a root commit against git's empty tree.
`--test-log` attaches a test log as the final evidence block; if used
when building the packet, pass the same file when judging.

## Modes

| Command | What it does |
|---|---|
| `package [--triage \| --check]` | Computes the diff from git objects and writes the judge prompt |
| `triage` | Tiers judge findings by quote evidence for the operator to read |
| `score` | Legacy gate mode: derives a verdict from the closed slot and logs it |
| `check` | Fail-closed check with **one** judge model: quote verification, static checks, and your test command run at both `base` and `head` |
| `check-loop` | Returns `check` findings to an external author agent for up to three rounds, with a fresh judge session each round and full final verification |

The Indonesian subcommand and flag names (`paket`, `triase`, `nilai`,
`cek`, `cek-loop`, `--tampilkan-ditolak`, and friends) still work as
aliases; the English names above are the documented ones. Each subcommand's `--help` is the always-current reference. Exit codes
are part of the contract, not decoration — wrappers usually read only
those. In triage, for example: `1` verified blocker, `3` unclear,
`4` quote-evidenced blocker not fully verified, `5` minor/document
findings, `6` nothing held in the slot but narrative or rejected
findings wait to be read, `2` usage or git error, and `0` practically
never happens by design. The full tables are in the
[detailed documentation](docs/README-full.md).

The legacy `score` mode is kept with its prompt and slot grammar
unchanged, because its measured numbers belong to that exact text.
Read its negative result before using it as a gate: three
pre-registered trials showed it does not beat a 30-line fail-closed
script at that decision, even though its quote verification buys
evidence honesty the script does not have. For daily work, triage is
the recommended mode.

## Measured results, with their conditions

Numbers here are cross-model consistency, **not human-verified truth**:
no human validation exists yet, and a second judge model has not been
measured.

- **Triage, pre-registered trial (20 December 2026, 40 fresh packets
  from five repos):** 42/42 quote-evidenced blocker findings were rated
  a real defect or risk by a blind rater from the same model family
  (Wilson 95% CI 0.916–1.000). That is agreement with a same-family
  rater, not precision against truth. Synthetic fabricated-quote
  injections reaching the operator list: 0/120. Planted defects
  appearing in the list: 19/20.
- **Legacy gate packet shape (3 runs × 24 blind packets):** strict
  format compliance 100% per run, planted-defect recall 12/12 at the
  exact line, false `VALID` 0/12 — and it also blocked 7, 6, and 5 of
  12 believed-clean commits. This tool chooses noisy over silent.
- **`check` brutal test:** mechanical false-pass 0/60, planted
  false-pass 0/40, but clean pass only 5/40 against a pre-registered
  threshold of ≥16/40 — **failed**. As measured, `check` is a defect
  rejector that almost always holds, not an automatic pass lane.
- **`check-loop` fresh-corpus rounds** are reported side by side, never
  merged: round 1 failed its security threshold (1/60 planted defect
  passed with no finding); round 2 passed all thresholds (0/60
  false-pass on probed planted defects, Wilson 95% upper bound 6.0%).
  Those numbers belong to the prompt and gate as they were then;
  later changes are not re-measured and inherit nothing silently.

Full reports, pre-registrations, and corpus appendices live in
[`reports/`](reports/). The test and example commands above do not
reproduce the triage numbers — the corpus and judge answers are not
published in this repo.

## Repository verification: `verify.sh`

This repo also carries a deterministic verification gate for its own
development. One command rebuilds from source, runs the checks, and
writes an evidence ledger; a single failed criterion is a veto.

```bash
./verify.sh --task my-task
```

```mermaid
flowchart LR
    A[criteria.md<br/>crit_id + change-to-test map] --> B[./verify.sh]
    B --> C[Rebuild from source]
    C --> D[Test battery + checks/]
    D --> E{Any criterion<br/>failed?}
    E -->|yes| F[VETO — exit 1]
    E -->|no| G[Evidence ledger<br/>evidence/&lt;task&gt;/&lt;crit_id&gt;.json]
```

- Criteria are declared up front in [`criteria.md`](criteria.md), each
  with a `crit_id` and a map from change to test or evidence.
- [`checks/`](checks/) holds mechanical guards for failure modes that
  actually happened: stale build artifacts, a probe writing into the
  canvas, diff hygiene, secret patterns (values are never printed;
  the single allowlist entry is one proven self-test fixture, matched
  by exact file:line:pattern), and an opt-in plain-document profile.
- Every criterion writes `evidence/<task>/<crit_id>.json` with the
  command, git SHA, exit code, status, and output hash, plus a
  `summary.json` whose `ledger_hash` can be compared after a merge.
  Skipped criteria are recorded as skipped, never as passed. Empty
  build or test commands fail closed.
- Configuration lives in [`verify.conf.sh`](verify.conf.sh). The pilot
  run of this gate on this repo passed with the full battery green
  (399 tests, 2 skipped).

A green `verify.sh` proves the declared criteria ran and passed. It
does not prove the criteria were sufficient — that judgment stays with
the reviewer reading the diff and the ledger together.

## Threat model and limits

One operator; a careless but non-hostile LLM judge. This is not a
multi-user service and is not designed against an attacker: ABA races,
symlinks, and malicious content are out of scope.

- **A single judge's omission has no catcher.** If the judge misses a
  real defect while tests and static checks pass, `check` still exits
  `0`. A second judge model is rejected by design, not omitted.
- **Judge version is pinned in the log for a reason.** The numbers
  above belong to one model at one time. Change the model or version
  and they do not transfer until re-measured.
- **Only the diff is judged.** Pre-existing defects outside the range
  are invisible; runtime-only behavior shows only as far as the test
  log shows it.
- **Binary, submodule, and LFS content is not judged.** It is flagged
  as unproven in the block header, the log, and the terminal — but no
  machine forces the judge to act on that flag.
- **Linux is the operator-tested platform, and Windows is not
  supported.** The blocking CI matrix is Ubuntu and macOS (Python
  3.10 and 3.13). Since the `check`/`check-loop` modes landed, test
  execution and environment snapshotting rely on POSIX mechanisms
  (`preexec_fn`, process groups, `lib`/`bin` venv layout, `shlex`
  command splitting) with no Windows equivalent in this tool: the
  Windows 3.10 CI run 50875875083 failed with 139 failures and 17
  errors out of 399 tests. A clearly labelled non-blocking Windows
  job still runs the full suite so that failure stays visible; it
  does not make Windows a supported or passing platform.
- **Prompts are never truncated.** A very large range makes a very
  large prompt (the tool warns above 400,000 characters). Split the
  range; do not expect summarization.

## Repository layout

| Path | Contents |
|---|---|
| `judge.py` | The active tool — one file, standard library plus git |
| `tests/` | Test suite (`python3 -m unittest discover -s tests`) |
| `examples/` | Runnable end-to-end example |
| `reports/` | Measurement reports, pre-registrations, negative results |
| `verify.sh`, `verify.conf.sh`, `criteria.md`, `checks/` | Deterministic verification gate and its evidence ledger |
| `archive/` | Legacy advisory harness — **unmaintained, do not use as a gate**; its markdown blocker can pass without warning |

History is connected in this repo: tag `legacy-final` points at the
advisory harness, tag `triage-final` at the triage tool before the
merge.

## Development

```bash
pip install -e ".[dev]"   # pinned ruff, mypy, coverage, build
python3 -m unittest discover -s tests
./verify.sh --task dev
```

[`CONTRIBUTING.md`](CONTRIBUTING.md) states the non-negotiable rules,
[`SECURITY.md`](SECURITY.md) defines what counts as a vulnerability
inside this threat model, and [`CHANGELOG.md`](CHANGELOG.md) records
releases.

The complete documentation — decision mechanics, exit-code tables,
measured numbers with every caveat, and the threat model in full — is
in [`docs/README-full.md`](docs/README-full.md). Where this summary
and that document disagree, that document wins.

## License

MIT — see [`LICENSE`](LICENSE).
