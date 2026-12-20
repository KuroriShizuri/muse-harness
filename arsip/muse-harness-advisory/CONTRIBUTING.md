# Contributing

Thanks for your interest in muse-harness. This project is MIT-licensed;
by contributing you agree that your contribution is licensed under the
same terms.

## Ground rules

- **Evidence over narrative.** Every claim in a change (numbers, test
  counts, "fixed") must be reproducible from files in the repo. The
  harness exists because unverifiable claims are how validation fails.
- **One canvas per change.** Work on your own branch or fork; do not
  edit shared staging trees in parallel.
- **Tests travel with the change.** If you change a script, extend its
  `--self-test` in the same change. A change without a test that would
  have caught the old behavior is incomplete.
- **No stale binaries.** If you touch the Rust port, rebuild it from the
  exact tree you are testing before trusting its output.
- **Honest limits.** If a check has a known blind spot, document it in
  the same change. Undocumented limits are treated as bugs.

## Before you open a pull request

Run the self-tests (Python 3.10+, standard library only, no network):

```bash
python3 scripts/ci_local.py
```

That is the full battery — the skeleton-table drift check
(`gen_skeleton_table.py --check`; skipped with a loud notice
under a Python whose Unicode differs from the 15.0.0 pin, with
the hosted `rust-parity` job as the binding gate — see `CI.md`),
every script self-test, calibration case validation, and help
smoke checks — and it is the same
command hosted CI runs on Python 3.10 and 3.12, alongside a
`rust-parity` differential job (see `CI.md`). It must exit 0. Do not run
it under `python3 -O`. Expect a few minutes in total; the
calibration self-test inside it is silent until it finishes —
that is normal, not a hang. `python3 scripts/ci_local.py --quick`
is a fast pre-push subset, not a substitute for the full battery.

## What makes a good contribution

- A new calibration case with a locked label and a defect that current
  rules miss (escape) or wrongly block (false-blocker).
- A measured failure of the judge template, with the packet that
  reproduces it — template rules are only added after a measured
  failure, never on speculation.
- Deterministic preflight checks for failure modes that are currently
  left to the judge model.
- Documentation fixes, especially where the English docs and the
  Indonesian operating manual (`SKILL.md`) disagree.

## What will be declined

- Prompt rules added without a reproducing case.
- Accuracy claims without denominators, confidence bounds, and the
  set they were measured on.
- Vendoring external frameworks; design ideas are adopted, code is not.
