# Verdict: PASS WITH MINORS

This fix closes the F2 blocker and opens no new hole. The gaps below
already existed or are false positives that fail in the safe
direction: the round stops and is handed to a human, no trick passes
silently. No finding meets the blocker bar inside the threat model
(a careless author who learns the rules).

## F2 blocker closed

The regex `(?:^|\s)-m\s+([A-Za-z_][\w.]*)` is used with
`re.findall`. Without the `(?m)` flag, `^` only matches at the start
of the string, but `\s` already covers the tab and newline before
`-m`, so Makefile recipes are still caught.

- **`\tpython3 -m coverage run -m run_tests`**: the matches do not
  overlap. The first match ` -m coverage` stops before the space,
  then ` -m run_tests` is caught. `run_tests.py` enters the frozen
  set.
- **`\tcoverage run -m run_tests`**: the space before `-m` satisfies
  `\s`. `run_tests.py` is caught.
- **Makefile enters the queue**: via the runner-config path, so its
  contents really are traced when the command is `make test`.
- **Direct-command level**: the `-m` module scan already takes every
  `-m` token, not only the first. This part is consistent.

All six regressions test the disputed forms, the before side exiting
1 and the after side exiting 0. I accept the 253 OK claim without
verification because this packet is blind. That claim also implies
the test-name check on `"run_tests.py"` is false. Otherwise the
regressions would fail, because a file considered a test file is
skipped by `continue`.

## Minors, ordered heaviest first

1. **`src/` layout asymmetry.** A direct command
   `PYTHONPATH=src python3 -m pkg.runner`, or
   `python3 -m pkg.runner` with the package installed via
   `pip install -e .`, does not freeze `src/pkg/runner.py`. The
   `src/` candidate exists only in the script-content loop, not in
   the `-m` module scan. Scenario: a repair round changes that
   runner to exit 0 and passes. This gap is not a new hole, and a
   runner in `src/` as a direct test command is rarely used. But a
   code comment claims `-m pkg.runner` freezes `src/pkg/runner.py`,
   when that claim only holds for script contents. The fix is one
   line: use the same candidate list in both places. My advice: do
   it in the same round.

2. **False positives from other tools' `-m`.** The regex reads the
   whole file contents regardless of target or comment, and does not
   care which tool owns the `-m` flag:
   - `mypy -m code` in a Makefile `lint` target freezes `code.py`,
     exactly the code that must be fixed. As a result every repair
     round stops. This is the exact analogue of the
     `doctest code.py` case deliberately avoided in the file regex,
     and this form is fairly common.
   - `pytest -m slow` or `-m integration` freezes
     `slow.py`/`integration.py` if present. This is rare, because a
     marker name rarely equals a non-test module name. A quoted
     marker like `-m "not slow"` is not caught because the regex
     demands an identifier right after the space.
   - `git commit -m release`, or `# usage: python -m code` in a
     comment, is also caught.

   Weight: all these cases fail in the safe direction, as false
   escalation rather than leakage. `mypy -m` is the most likely to
   occur, so it needs recording in the limits or an exclusion via a
   tool list.

3. **`\s+` crosses lines.** A line ending in `-m`, for example
   `uname -m` without `)`, will catch the first word of the next
   line. The risk is small. Replacing `\s+` with `[ \t]+` closes it
   at no cost.

4. **`-m` forms that pass (pre-existing).** `python3 -mrun_tests`,
   `python -Om run_tests`, and `-m "run_tests"` are legal Python but
   are not caught, in script contents or in the `-m` module scan. A
   careless author rarely writes these forms, so recording them in
   `guard_limits` is enough, unless `\s*` and optional quotes are
   added.

5. **Loose regression assertions.** The regressions only use
   `assertIsNotNone`. If a violation appears for another reason, the
   test stays green even though the `-m` tracing is broken. The
   assertion should check the reason
   `"test-command target run_tests.py"`.

6. **Notes from the previous verdict.** The `"main"` false positive
   in package.json, `object.__setattr__`, and mock/exit aliases
   remain valid as notes.

## Limit phrasing

The limit phrasing is adequate for this change. I suggest adding one
phrase: "`-m` modules in tight form (`-mX`, combined flags, quoted)
and `-m` belonging to non-Python tools are read as targets." That
way points 2 and 4 are covered honestly.
