## Reproducer or its test

<!-- What failed before this change, and is green after it. -->

## What changed

## Checks

- [ ] `python -m unittest discover -s tests` green
- [ ] `ruff check judge.py tests examples reports/*.py` and `mypy` green
- [ ] Measured prompts unchanged, or this PR states plainly that the old numbers no longer apply
- [ ] README claims not raised and its limits not softened
- [ ] Legacy advisory code not touched as an active path
