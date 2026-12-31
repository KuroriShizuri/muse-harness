# AGENTS.md

A single-file tool (`judge.py`) with no dependencies beyond Python 3.10+
and git. Tests are `python3 -m unittest discover -s tests -v`; the
example is `python3 examples/run.py`. Both build real git repos in
temporary directories, so no fixtures are needed.

Rules that keep this tool lean:

- README claims go only as far as the measured numbers. A second judge
  is unmeasured, and that sentence must not disappear before there is
  data for it.
- The threat model is one operator with a careless but non-hostile
  judge. Findings outside that model are recorded as out of scope, not
  chased with new layers.
- Behavior changes must come with tests, and prompt changes void the
  automatic carry-over of old measurement numbers.
- Do not add entry points, second implementations, or binding
  manifests without a measurement that demands it.
- Triage and score deliberately share neither prompt nor grammar. The
  numbers in `reports/` belong to their own texts, and two prompt-hash
  tests guard against silent edits. Do not loosen score mode for
  triage's sake; that is a gate behavior change that has not been
  measured.
- Negative gate reports stay published in `reports/`. Good triage
  results are not a reason to delete or soften them.
- This repo is the result of a 20 December 2026 merge: the active tool
  at the root, the old harness in `archive/` with advisory status. Do
  not revive archive code, put it in CI or packaging, or soften the
  warning on the first line of its README. `reports/verify_merge.py`
  is the only thing that runs it, to prove its fail-open nature.

Engineering since 1.2.0: `pyproject.toml` declares one explicit module
with the `muse-harness` command, the version comes only from
`judge.__version__`, and the binding CI matrix is Ubuntu/macOS on
Python 3.10 and 3.13, plus ruff, mypy (`check_untyped_defs`, otherwise
its green is empty), coverage, merge verification, and a wheel-content
check. Encoding is declared explicitly everywhere, tests included: the
Windows cp1252 locale brought this tool down once, and
`tests/test_platform.py` guards it on Linux too. Executable modes and
symlinks in tests are created through git plumbing, not the working
tree. Windows has been outside the claim since the check/check-loop
modes landed: their test execution and environment snapshotting use
POSIX mechanisms (`preexec_fn`, process groups, `lib`/`bin` venv
layout, `shlex` command splitting) with no equivalent on Windows; run
50875875083 on Windows 3.10 failed with 139 failures + 17 errors out
of 399 tests. The Windows CI job is non-blocking and clearly labelled,
and still runs the full battery so the failure stays visible; do not
claim Windows passes or promote it to binding before a Windows port
has been designed and measured on its own.
