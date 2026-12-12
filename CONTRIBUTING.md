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
python3 scripts/run_judge.py --self-test
python3 scripts/ci_calibration.py --self-test
python3 scripts/monitor.py --self-test
python3 scripts/build_packet.py --self-test
python3 scripts/parse_verdict.py --self-test
python3 scripts/preflight.py --self-test
```

All must exit 0. Do not run them under `python3 -O`. Expect a few
minutes in total: `ci_calibration.py --self-test` alone takes
about three minutes with no output until it finishes — that is
normal, not a hang.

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
