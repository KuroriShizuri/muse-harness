# criteria.md — verify.sh pilot in muse-harness

Written before any code was touched (new workflow, 2026-12-31).
The repo claim does not change: a one-operator triage/check tool, not
a production gate; old measurement numbers are not inherited silently.
`archive/` stays isolated advisory material and does not enter the
build, tests, or lint.

| crit_id | Acceptance criterion | Change -> test/evidence map |
|---|---|---|
| CRIT-BUILD | `judge.py`, `tests/`, `examples/` compile from source | verify.sh CRIT-BUILD |
| CRIT-STALE-BINARY | `__pycache__/judge.cpython-*.pyc` is not older than `judge.py` after the build | checks/check_stale_binary.py |
| CRIT-TESTS | Full battery green: `python3 -m unittest discover -s tests -v` | verify.sh CRIT-TESTS |
| CRIT-LINT | `ruff check judge.py tests examples` clean; an absent tool is recorded as skipped, CI still runs it | verify.sh CRIT-LINT |
| CRIT-DIFF-HYGIENE | No `__pycache__`/`target/`/build artifacts/`evidence/` in git status | checks/check_diff_hygiene.py |
| CRIT-SECRETS | No secret patterns in the working tree; the only exception is the archive self-test fixture at the exact file:line:pattern in `checks/secrets-allowlist.txt` with written evidence; `archive/` is not exempted wholesale | checks/check_secrets.py |
| CRIT-PLAIN-DOCX | Opt-in org-plain only; this repo has no organizational docx, so skipped | checks/check_plain_docx.py |
| CRIT-CANVAS-IMMUTABILITY | `judge-runs.jsonl` is not created or changed during verify | checks/check_canvas_immutability.py |

One failed criterion is a veto; it does not proceed to EGM. The
evidence ledger lives at `evidence/<task>/<crit_id>.json`; the parent
compares `ledger_hash` in `summary.json` after the canvas merge.
