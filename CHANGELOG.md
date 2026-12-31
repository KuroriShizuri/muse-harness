# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the versioning [SemVer](https://semver.org/). One note binds all
of it: a behavior change here never raises a measurement claim. The
numbers in the README belong to the frozen tool that was measured,
and a newer release does not inherit them silently.

## [1.4.1] - 2026-12-22

### Fixed

- P-1R2, line-fragment quotes in `check-loop` (Opus verdict on v5b):
  P-1R tracking still normalized its own fragments, so short
  fragments, fragments prefixed with `-`/`+`/space, and comment or
  Markdown-heading fragments were tracked without ever being able to
  match, and their hold released even though the line had not
  changed — looser even than the old 2e01407 key for the exact same
  quote. Now every quote line is first resolved to its whole diff
  line over the raw text, anything unresolved holds unconditionally,
  and the old key (criterion, quote tuple) is back as an additional
  hold condition. The cheap M-4 was done along the way: every code 0
  with a hold history, including a nil judge, prints
  `OLD-HOLD WARNING` and records lines still present, unresolved, or
  newly gone in the summary without changing the exit code, and the
  `criteria_downgraded` signal for a released downgrade is back. Its
  availability cost is written out in full in the README and the
  `claim` (line tails, neighbor lines of multi-line quotes, `//`
  truncation, deleted lines returning as context, ambiguous quotes),
  the author brief is reordered to put diff evidence first, M-3 went
  into `guard_limits`, and the claim that a comment-scanner
  misguess always holds is corrected: an insertion like
  `return 0 // 1 or a - b` releases a hold whose behavior is
  identical. The tests are `tests/test_p1r2_potongan.py`; all five
  fragment and ambiguous cases exited code 0 on the v5b copy and
  code 5 now.
- P-1R, severity downgrade in `check-loop` (repeat Opus verdict on
  2e01407): the old key demanded the same criterion and the whole
  quote tuple as the earlier `Blocker`, so a criterion relabel, a
  quote shifted to a neighbor line, `Document` or an integrity
  criterion dropped to `Minor`, and a cosmetic comment touch still
  exited code 0 even though the production line had not changed
  behaviorally. Now every quote line of a holding finding
  (`Blocker`, `Document`, and the 4 integrity criteria) is tracked
  without criterion or severity labels, and the `Minor`-only path is
  held as long as any of those lines, after diff prefix, whitespace,
  and comments are stripped, is still present in the current
  `base..head` diff. New `Minor` quotes decide nothing. The full
  shape of the line is also stored so a line that really is a
  comment or Markdown heading does not vanish, and a fence inside a
  string is not stripped as a comment. All five verdict inputs are
  locked by scripted-judge tests (`tests/test_p1r_penurunan.py`, all
  exiting 0 on the old code and 5 now) together with two legitimate
  controls; a behaviorally equivalent rewrite is still not
  recognized and is recorded as a limit, not claimed as caught. The
  downgrade trace persists across rounds (an append-only event list,
  not an overwritten marker), is named in `stopped_because`, in a
  `MINOR NOTE` or `SEVERITY-DOWNGRADE HELD` line on stdout, and the
  next author brief names which old lines are still holding.
- M-1R: an incomplete environment snapshot now has a test that locks
  code 10 in isolation (the operator's must-fail canary is present
  and actually used, the frozen stack is green, so the snapshot is
  the only cause), and its conversion is named as-is in
  `stopped_because` and the summary `claim`. The claim of
  `--canary-cmd` as a non-Python suite's path to 0 was wrong and is
  fixed in the README, the 1.4.0 notes below, the CLI help, and the
  final-verification reason: the canary only covers runner honesty,
  so a non-Python suite, `sh run.sh`, `make test`, `env python3`,
  and relative interpreter paths never exit 0. The definition of
  `snapshot_complete=True` is also written honestly in the README
  and `guard_limits` — it only means the `sysconfig` query to the
  first interpreter succeeded, so delegation to another venv (`tox`,
  `run_tests.py`) is not monitored.
- A note left over from the v5 round: `_run_one_side` adds
  `PYTHONNOUSERSITE=1`, `PYTHONDONTWRITEBYTECODE=1`, and a temporary
  `PYTHONPYCACHEPREFIX`, and that function is used by standalone
  `check` mode too, not only by `check-loop` final verification. The
  practical impact is near zero, but repo tests in `check` now run
  without user site-packages and without writing bytecode into the
  tree.

## [1.4.0] - 2026-12-21

### Added

- `check-loop` final verification after code 0 on both a repair round
  and the `Minor`-only path (including round 0): tests, config, and
  the test-command target are restored exactly to the initial head,
  then the operator's test command is run again, plus a must-fail
  canary with a random marker. Without a collected canary the result
  is code 10 (`LIMITED-PASS`), not 0; `--canary-cmd` closes the
  canary gap only; a non-Python suite still ends at code 10 because
  its environment snapshot is incomplete (claim correction, see
  1.4.1). `--probe-dir` runs the operator's hidden probes in a
  separate process.
- Full interpreter environment snapshot (v5 round): an inventory of
  every `site`, `stdlib`, and `venv/bin`/`Scripts` directory and the
  static absolute targets of `*.pth` files via `os.scandir`
  (`follow_symlinks=False`, including `__pycache__`/`*.pyc`),
  streaming SHA-256 in 256 KiB chunks for every file in
  writable-reachable directories and critical files (with hard
  fail-closed limits of 200,000 entries / 1 GiB per file / 2 GiB
  total), plus monitoring of the work clone's `.git/config` and
  `core.fsmonitor=false`. Checked immediately after the author,
  before the next round's judge is called, at round 0, before/after
  the stacked tests, and after canary/probe.
  `PYTHONDONTWRITEBYTECODE=1` and a temporary `PYTHONPYCACHEPREFIX`
  are passed to author/judge; `os.killpg` cleans up leftover child
  processes on normal exit; the verification-tree manifest covers
  every regular non-`.git` file at all depths; the round guard reads
  static `pythonpath` from `pyproject.toml`/`pytest.ini`/`setup.cfg`.
- `Minor`-only handling and a domain-contract revision in
  `build_check_prompt` (v5 round): in `check-loop`, when every
  non-zero reason is only `{5}` and all active findings are
  `VERIFIED` at `Minor` severity outside the 4 integrity criteria
  (`K-SEC-01`, `K-SEC-02`, `K-TEST-02`, `K-GOLD-01`), the findings
  are recorded in `summary.json["minor_recorded"]` and forwarded
  straight to full final verification (`PASS-WITH-MINOR-NOTES`, code
  0 with one `MINOR NOTE` line on stdout — not clean with no
  findings). `Document`, the 4 integrity criteria, `QUOTE-EVIDENCED`
  `Minor`, and reason-code combinations (`5+9`, `5+10`, etc.) still
  hold; standalone `check` mode is unchanged (still code 5). The
  domain contract in the `check` prompt distinguishes a non-negative
  physical quantity in a silent specification from a plausibility
  bound, naturally signed quantities, financial/quota/permission
  reversals, and Python negative indexing. The 1.3.0 / Round 2
  measurement numbers are not inherited by this new prompt and gate
  behavior.

## [1.3.0] - 2026-12-21

The `check` and `check-loop` modes landed, with the claim still
narrow: a one-operator triage tool that reads the final diff itself,
not a production or security gate. A single judge's complete omission
still exits 0 with no catcher.

### Added

- `package --check` and `check`: one judge model (a second judge is
  rejected), finding quotes verified against the diff, static checks,
  and repo tests run by the tool itself at base and head. Code 0 only
  for a nil judge with no narrative, green tests on both sides, and
  no blind blocks.
- `check-loop`: findings are returned to an external author, at most
  three rounds, a fresh judge session each round, base unmoving. A
  pattern-based mechanical guard rejects new mocks and assertion
  patches, a changed test-command target (including tabbed Makefile
  recipes and every scanned `-m` form), stdlib shadowing, and undoing
  the original change; its gaps are closed only for the forms it
  scans.
- Two measurement rounds side by side in `reports/`: round 1 failed
  the security threshold (1/60), round 2 was 0/60 on probed planted
  defects (Wilson 95%: up to 6.0%); their corpora and prompts differ,
  so they are not merged. Guard injections 0/23 tricks, legitimate
  controls 7/7.

## [1.2.0] - 2026-12-20

An engineering release. Same tool, same claim: a triage aid for one
operator, not a production gate and not a guarantee of safe code. A
judge that downgrades severity or omits a finding entirely is still
caught by nothing.

### Fixed

- Windows, which had never been tested at all before. The first
  Windows CI failed with 45 failures and 4 errors ([the run](https://github.com/KuroriShizuri/muse-harness/actions/runs/50631041003)),
  almost all one root cause: Python inherited cp1252 from the locale,
  so prompts and warnings containing the `⟨0xNN⟩` marker fell over
  with `UnicodeEncodeError`. The tool now forces stdout/stderr to
  UTF-8 with LF and writes files with LF, so diff content does not
  change just because of the machine's locale.
- Git's empty tree is computed via `--stdin`, not `/dev/null`, which
  does not exist on Windows.
- A prompt piped to `head` no longer leaves a traceback, and Ctrl-C
  exits 130 like other console tools.

### Added

- Correct packaging: `pyproject.toml` with one explicit module, the
  installed `muse-harness` command, the version from the single
  source `judge.__version__`, no runtime dependencies. CI checks the
  wheel contains only `judge.py`; `archive/` is not packaged and has
  no entry point.
- CI matrix on Ubuntu, Windows, and macOS with Python 3.10 and 3.13,
  plus a lint gate (ruff), type check (mypy with
  `check_untyped_defs`), test coverage, merge verification, and
  building and installing the package. The development tools are
  pinned exactly in the `dev` extra.
- A cross-platform regression test that forces the cp1252 locale, so
  the regression is caught on Linux too. The end-to-end example now
  runs triage mode, not only the legacy score mode.
- `CONTRIBUTING.md`, `SECURITY.md`, issue and pull request templates,
  a tagged release flow, and a CLI reference in the README.

### Limits that remain

- The old triage numbers were made before these fixes, so those 183
  tests are evidence of the fixes, not evidence the numbers still
  hold exactly.
- The filename tests with quotes, tabs, and newlines only run on
  POSIX, because NTFS rejects such names. The rest of the tests run
  on all three platforms.
- In-process coverage 83%; CLI paths are exercised by tests through
  subprocesses and are not counted in that number.

## 1.1.0 (retroactive numbering, no tag) - 2026-12-20

Nine adversarial attack findings closed in five rounds (`2a729f5`,
177 tests), after the one-repo merge at `935b4cd`: the triage tool
became the main contents, the old harness stayed in `archive/` with
advisory status because a markdown blocker there can still pass
silently.

## 1.0.0 (retroactive numbering, no tag) - 2026-12-20

The final triage tool `80d9607` (tag `triage-final`), with its
pre-registered triage trial and negative gate report in `reports/`.
Tag `legacy-final` points at the advisory harness `97a7cad`.

[1.2.0]: https://github.com/KuroriShizuri/muse-harness/releases/tag/v1.2.0
