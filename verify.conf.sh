# Configuration for the muse-harness verify.sh pilot (1.4.1).
# The test command is exactly the repo AGENTS.md one; archive/ is not
# touched and does not enter the build/tests/lint (isolated advisory
# status).

BUILD_CMD="python3 -m compileall -q judge.py tests examples"
TEST_CMD="python3 -m unittest discover -s tests -v"

# ruff/mypy are pinned in the pyproject dev dependencies and run in CI.
# On this VM ruff is not installed yet, so local lint is recorded as
# skipped in the ledger (not passed) until the tool is present.
LINT_CMD="ruff check judge.py tests examples"
LINT_OPTIONAL=1

# compileall artifacts; a glob because the .pyc name depends on the
# Python version (cpython-312, cpython-313, ...).
BINARY_PAIRS=("__pycache__/judge.cpython-*.pyc:judge.py")

# Probes/tests must not write run files at the repo root.
# If the battery is proven to legitimately create one, move it to
# --allow-create with evidence; do not loosen this silently.
PROTECTED_FILES=("judge-runs.jsonl")

# The plain-docx profile is opt-in only; this repo has no
# organizational docx.
DOCX_FILES=()
