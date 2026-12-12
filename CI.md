# Continuous integration

## Status

There is **no hosted CI workflow in this repository yet**. The
maintainer's automation token does not carry the GitHub `workflow`
scope, so pushing `.github/workflows/ci.yml` is rejected. That is
an account-permission gap, not a missing test suite: the full
battery is one local command and needs no hosted service.

## Run the battery anywhere

```bash
python3 scripts/ci_local.py           # full battery (merge gate)
python3 scripts/ci_local.py --quick   # fast pre-push subset
```

Requirements: Python 3.10+ (standard library only) and git. No
network, no model call, no other tooling. The optional Konoha
savings snapshot is not required: when that CLI is absent the
self-tests exercise the same subprocess path against a
deterministic fake and assert the same log fields.

Full mode runs `scripts/ci_calibration.py --self-test` — the
self-tests of all harness scripts, schema validation of the 102
calibration cases, and one built packet per case — plus
`--help` smoke checks. Expect a few minutes; the calibration
self-test is silent until it finishes. Exit code is 0 only if
every command exits 0.

## Enable hosted CI (repository owner, one time)

Either grant the automation token the `workflow` scope, or add
the workflow through the GitHub web UI (Actions tab → "set up a
workflow yourself"), which needs no token scope. Paste exactly
this as `.github/workflows/ci.yml`:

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

While in repository settings, also confirm that **private
vulnerability reporting** is enabled (Settings → Security →
Private vulnerability reporting), which `SECURITY.md` points
reporters to. Optionally require the `ci` check on `main` under
branch protection once the first hosted run is green.
