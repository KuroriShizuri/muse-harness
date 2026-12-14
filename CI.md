# Continuous integration

## Status

Hosted CI is **enabled**: `.github/workflows/ci.yml` runs the
full battery on Python 3.10 and 3.12 plus a separate
`rust-parity` job (skeleton-table drift check plus the
Python/Rust differential test, 245 vectors)
for every push and pull request. First green run: 48945315955
(2026-12-12, both Python jobs; the Rust job was added later
after an audit found parity had silently broken — trailing-slash
paths — with no hosted gate covering it).
Private vulnerability reporting is enabled in repository
settings. The same battery is one local command and needs no
hosted service.

## Run the battery anywhere

```bash
python3 scripts/ci_local.py           # full battery (merge gate)
python3 scripts/ci_local.py --quick   # fast pre-push subset
python3 scripts/diff_test.py --no-bench  # Rust parity (needs cargo)
python3 tools/judge-harness-rs/gen_skeleton_table.py --check
                                        # skeleton table drift
```

Requirements: Python 3.10+ (standard library only — no
third-party packages) and git. Runtime-tested: CPython 3.10.22
locally (full battery green, 2026-12-12) and hosted CI Python
3.10/3.12; other versions are not runtime-tested for this tree.
Some self-tests assume Unix (`time.tzset`); Windows is not
runtime-tested. No network, no model call, no other tooling. The optional Konoha
savings snapshot is not required: when that CLI is absent the
self-tests exercise the same subprocess path against a
deterministic fake and assert the same log fields.

Full mode runs the skeleton-table drift check (below),
`scripts/ci_calibration.py --self-test` — the self-tests of the
registered harness scripts, schema validation of the 102
calibration cases, and one built packet per case — plus
`--help` smoke checks. Quick mode runs the same drift check plus
its fast subset. Expect a few minutes for full mode; the
calibration self-test is silent until it finishes. Exit code is
0 only if every command exits 0.

## Skeleton table drift gate

`tools/judge-harness-rs/src/skeleton_table.rs` is generated from
the pinned Unicode version (15.0.0) plus the homoglyph table in
`scripts/judge_out.py`; never hand-edit it.
`gen_skeleton_table.py --check` regenerates the table and fails
on any difference, so a hand-edited entry or a homoglyph change
without regeneration fails CI. It is wired into `ci_local.py`
(full and quick) and, unconditionally, into the hosted
`rust-parity` job, whose Python 3.12 ships the pinned Unicode
15.0.0 — bumping that job's Python past the pin, or the pin
without regenerating and re-running the parity sweep, fails
there. Under an interpreter whose `unicodedata` differs from
the pin (the Python 3.10 matrix leg ships an older Unicode),
`ci_local.py` skips the check with a loud notice rather than
flagging a clean table; the hosted pinned job remains the
binding gate, and table/homoglyph changes must be checked
locally under the pinned Python before merging.

## Hosted workflow

The workflow file is `.github/workflows/ci.yml` — that file is
the single source of truth for its own contents (this page used
to duplicate the YAML verbatim, which drifts). In outline, on
every push, pull request, and manual dispatch, with read-only
permissions and cancel-in-progress concurrency per ref:

- `self-tests` (ubuntu-24.04, 30 min, `fail-fast: false`):
  Python 3.10/3.12 matrix running `python3 scripts/ci_local.py`
  with `CI_SELFTEST_SCRIPT_TIMEOUT=600` so a hung script fails
  with its own verdict instead of eating the whole job.
- `rust-parity` (ubuntu-24.04, 20 min, once — not per Python
  version): Python 3.12 + stable Rust toolchain running first
  `gen_skeleton_table.py --check` (the unconditional
  skeleton-table drift gate above), then
  `python3 scripts/diff_test.py --no-bench`, which builds the
  Rust port (`cargo build --release --locked --offline`, zero
  dependencies) and checks all 245 differential vectors.
  `--no-bench` skips the median-5x speed table, which is
  informational only and adds time and noise in CI.

The workflow deliberately calls `scripts/ci_local.py` /
`scripts/diff_test.py` instead of listing test commands itself,
so hosted CI and local CI can never drift apart: there is one
definition of each battery.

Deliberately **not** in hosted CI: `konoha_usage.py --self-test`
(its live checks need the Konoha CLI/helper on the machine —
absent on a clean runner, where it fails hard by design) and
`compare_harness.py --self-test` (it runs other batteries
against version trees; too expensive and tree-dependent for
every push). Both remain local/manual checks.

**Private vulnerability reporting** is enabled (Settings →
Security → Private vulnerability reporting), which `SECURITY.md`
points reporters to. Optionally require the `ci` check on `main`
under branch protection.
