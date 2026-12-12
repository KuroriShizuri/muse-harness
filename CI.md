# Continuous integration

## Status

Hosted CI is **enabled**: `.github/workflows/ci.yml` runs the
full battery on Python 3.10 and 3.12 for every push and pull
request. First green run: 48945315955 (2026-12-12, both jobs).
Private vulnerability reporting is enabled in repository
settings. The same battery is one local command and needs no
hosted service.

## Run the battery anywhere

```bash
python3 scripts/ci_local.py           # full battery (merge gate)
python3 scripts/ci_local.py --quick   # fast pre-push subset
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

Full mode runs `scripts/ci_calibration.py --self-test` — the
self-tests of all harness scripts, schema validation of the 102
calibration cases, and one built packet per case — plus
`--help` smoke checks. Expect a few minutes; the calibration
self-test is silent until it finishes. Exit code is 0 only if
every command exits 0.

## Hosted workflow

The workflow file `.github/workflows/ci.yml` contains exactly:

```yaml
name: ci
permissions:
  contents: read
on:
  push:
  pull_request:
jobs:
  self-tests:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    strategy:
      matrix:
        python-version: ["3.10", "3.12"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
      - name: full battery (same command as local CI)
        run: python3 scripts/ci_local.py
```

The workflow deliberately calls `scripts/ci_local.py` instead of
listing test commands itself, so hosted CI and local CI can never
drift apart: there is one definition of the battery.

**Private vulnerability reporting** is enabled (Settings →
Security → Private vulnerability reporting), which `SECURITY.md`
points reporters to. Optionally require the `ci` check on `main`
under branch protection.
