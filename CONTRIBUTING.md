# Contributing

This tool is small on purpose: one file, `judge.py`, no dependencies
beyond Python 3.10+ and git, for one operator with a careless but
non-hostile LLM judge. The most useful contribution is a runnable
reproducer for wrong behavior inside that threat model. New layers for
threats outside the model will almost certainly be rejected, because
that is exactly what made the old harness bloat until it was demoted
to advisory.

## Running everything

```bash
python -m unittest discover -s tests -v
python examples/run.py
pip install -e ".[dev]"
ruff check judge.py tests examples reports/*.py
mypy
coverage run -m unittest discover -s tests && coverage report
python reports/verify_merge.py
```

The tests build real git repos in temporary directories, so they need
no fixtures and no network. The binding CI runs them on Ubuntu and
macOS. Windows has not been supported since the check/check-loop modes
landed (the battery fails there; see the README), and the Windows CI
job is only a clearly labelled non-blocking job so the failure stays
visible.

## Non-negotiable rules

- README claims go only as far as the measured numbers. Do not raise
  a claim, soften a limit, or delete a negative report in `reports/`.
- Behavior changes must come with tests, and a finding without a
  runnable reproducer is demoted to a note, not a fix.
- Prompt changes void the automatic carry-over of old measurement
  numbers. Two prompt-hash tests guard against silent edits; if those
  tests go red, that is the point, and the PR must say so.
- Triage and score deliberately share neither prompt nor grammar.
- Do not revive `archive/` code, put it in CI or packaging, or soften
  the warning on the first line of its README.
- Do not add entry points, second implementations, or runtime
  dependencies without a measurement that demands it.

## Style

Comments explain why, not what. Ruff here is a correctness gate, not a
reformatter: `judge.py` is deliberately dense, so do not send a PR
whose content is reformatting the file.

## Pull requests

One logical change per PR, with the reproducer or its test first in
the description. State the platform you tested yourself; green CI is
enough for the rest.
