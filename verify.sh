#!/usr/bin/env bash
# verify.sh — deterministic gate of the new workflow (2026-12-31).
#
# Rebuild from source -> test battery -> checks/ -> evidence ledger
# per crit_id at evidence/<task>/<crit_id>.json. One failed criterion
# is a veto (exit 1); the task does not proceed to the review gate
# (EGM). A claim of "already checked" without a ledger is worthless.
#
# Per-repo configuration in verify.conf.sh (sourced when present):
#   BUILD_CMD        rebuild-from-source command (required; empty = veto)
#   TEST_CMD         test battery command (required; empty = veto)
#   LINT_CMD         optional; if set but the tool is absent = veto,
#                    unless LINT_OPTIONAL=1 (recorded skipped, not pass)
#   BINARY_PAIRS     array of "binary:source" for the stale-binary check
#   PROTECTED_FILES  array of files that must not change during verify
#   DOCX_FILES       array of org-plain profile docx files (opt-in)
#   PYTHON           interpreter for the checks (default python3)
#
# Usage: ./verify.sh [--task NAME] [--profile org-plain DOCX...]
#                    [--only CRIT-ID]...
# Exit: 0 all criteria passed/recorded-skipped, 1 veto, 2 usage error.
set -u
cd "$(dirname "$0")" || exit 2
ROOT="$(pwd)"

TASK="adhoc"
PROFILE_DOCX=()
ONLY=()
while [ $# -gt 0 ]; do
  case "$1" in
    --task) TASK="${2:?--task needs a name}"; shift 2 ;;
    --profile)
      [ "${2:-}" = "org-plain" ] || { echo "unknown profile: ${2:-}"; exit 2; }
      shift 2
      while [ $# -gt 0 ] && [ "${1#--}" = "$1" ]; do
        PROFILE_DOCX+=("$1"); shift
      done ;;
    --only) ONLY+=("${2:?--only needs a crit_id}"); shift 2 ;;
    *) echo "unknown argument: $1"; exit 2 ;;
  esac
done
case "$TASK" in *[!A-Za-z0-9._-]*) echo "unsafe task name: $TASK"; exit 2 ;; esac

BUILD_CMD=""; TEST_CMD=""; LINT_CMD=""; LINT_OPTIONAL=0
BINARY_PAIRS=(); PROTECTED_FILES=(); DOCX_FILES=()
PYTHON="${PYTHON:-python3}"
# shellcheck disable=SC1091
[ -f verify.conf.sh ] && . ./verify.conf.sh

EVID="evidence/$TASK"
mkdir -p "$EVID/logs"
GIT_SHA="$(git rev-parse HEAD 2>/dev/null || echo no-git)"
GIT_DIRTY="$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')"

declare -a RESULTS=()
VETO=0

wanted() {
  [ ${#ONLY[@]} -eq 0 ] && return 0
  local c; for c in "${ONLY[@]}"; do [ "$c" = "$1" ] && return 0; done
  return 1
}

# run_crit CRIT_ID "shell command" [skip-status-reason]
run_crit() {
  local crit="$1" cmd="$2" skip="${3:-}"
  wanted "$crit" || return 0
  local log="$EVID/logs/$crit.log" start end dur rc status
  start=$(date +%s)
  if [ -n "$skip" ]; then
    printf 'SKIPPED: %s\n' "$skip" > "$log"; rc=0; status="skipped"
  elif [ -z "$cmd" ]; then
    printf 'FAIL: command for %s is empty in verify.conf.sh (fail-closed)\n' "$crit" > "$log"
    rc=1; status="fail"
  else
    bash -c "$cmd" > "$log" 2>&1; rc=$?
    [ "$rc" -eq 0 ] && status="pass" || status="fail"
  fi
  end=$(date +%s); dur=$((end - start))
  [ "$status" = "fail" ] && VETO=1
  RESULTS+=("$crit:$status")
  printf '[%s] %s (%ss) log=%s\n' "$status" "$crit" "$dur" "$log"
  [ "$status" = "fail" ] && sed 's/^/    /' "$log" | head -30
  CRIT="$crit" CMD="$cmd" RC="$rc" STATUS="$status" DUR="$dur" \
  LOG="$log" EVID="$EVID" GIT_SHA="$GIT_SHA" GIT_DIRTY="$GIT_DIRTY" \
  BINARY_PAIRS_JOINED="${BINARY_PAIRS[*]:-}" "$PYTHON" - <<'PYEOF'
import glob, hashlib, json, os, time
log = os.environ["LOG"]
stdout_sha = hashlib.sha256(open(log, "rb").read()).hexdigest()
binary_sha, build_mtime = None, None
pairs = os.environ.get("BINARY_PAIRS_JOINED", "").split()
if pairs:
    b = pairs[0].split(":", 1)[0]
    hits = glob.glob(b)
    if hits:
        b = max(hits, key=os.path.getmtime)
    if os.path.exists(b):
        binary_sha = hashlib.sha256(open(b, "rb").read()).hexdigest()
        build_mtime = int(os.path.getmtime(b))
rec = {
    "crit_id": os.environ["CRIT"],
    "cmd": os.environ["CMD"],
    "git_sha": os.environ["GIT_SHA"],
    "git_dirty_files": int(os.environ["GIT_DIRTY"]),
    "binary_sha256": binary_sha,
    "build_mtime": build_mtime,
    "exit_code": int(os.environ["RC"]),
    "status": os.environ["STATUS"],
    "duration_s": int(os.environ["DUR"]),
    "stdout_sha256": stdout_sha,
    "log_path": log,
    "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
}
with open(os.path.join(os.environ["EVID"], rec["crit_id"] + ".json"),
          "w", encoding="utf-8") as fh:
    json.dump(rec, fh, indent=2, sort_keys=True)
PYEOF
}

# Snapshot protected files BEFORE anything runs (probes/build/tests
# must not write into the canvas).
SNAP="$EVID/.protected-snapshot.json"
if [ ${#PROTECTED_FILES[@]} -gt 0 ]; then
  "$PYTHON" checks/check_canvas_immutability.py --snapshot "$SNAP" \
    "${PROTECTED_FILES[@]}" > "$EVID/logs/.snapshot.log" 2>&1 \
    || { echo "[fail] protected-file snapshot"; VETO=1; }
fi

run_crit CRIT-BUILD "$BUILD_CMD"

STALE_CMD=""
for pair in "${BINARY_PAIRS[@]:-}"; do
  [ -n "$pair" ] && STALE_CMD="$STALE_CMD --pair '$pair'"
done
if [ -n "$STALE_CMD" ]; then
  run_crit CRIT-STALE-BINARY "$PYTHON checks/check_stale_binary.py$STALE_CMD"
else
  run_crit CRIT-STALE-BINARY "" "no BINARY_PAIRS in verify.conf.sh"
fi

run_crit CRIT-TESTS "$TEST_CMD"

if [ -n "$LINT_CMD" ]; then
  LINT_BIN="${LINT_CMD%% *}"
  if command -v "$LINT_BIN" >/dev/null 2>&1; then
    run_crit CRIT-LINT "$LINT_CMD"
  elif [ "$LINT_OPTIONAL" = "1" ]; then
    run_crit CRIT-LINT "" "lint tool '$LINT_BIN' not installed (LINT_OPTIONAL=1); CI still runs it"
  else
    run_crit CRIT-LINT "echo lint tool missing: $LINT_BIN; exit 1"
  fi
else
  run_crit CRIT-LINT "" "LINT_CMD not configured"
fi

run_crit CRIT-DIFF-HYGIENE "$PYTHON checks/check_diff_hygiene.py"
run_crit CRIT-SECRETS "$PYTHON checks/check_secrets.py"

ALL_DOCX=("${DOCX_FILES[@]:-}" "${PROFILE_DOCX[@]:-}")
DOCX_LIST=()
for d in "${ALL_DOCX[@]}"; do [ -n "$d" ] && DOCX_LIST+=("$d"); done
if [ ${#DOCX_LIST[@]} -gt 0 ]; then
  run_crit CRIT-PLAIN-DOCX "$PYTHON checks/check_plain_docx.py ${DOCX_LIST[*]}"
else
  run_crit CRIT-PLAIN-DOCX "" "org-plain profile not requested (opt-in)"
fi

if [ ${#PROTECTED_FILES[@]} -gt 0 ]; then
  run_crit CRIT-CANVAS-IMMUTABILITY \
    "$PYTHON checks/check_canvas_immutability.py --compare '$SNAP'"
else
  run_crit CRIT-CANVAS-IMMUTABILITY "" "no PROTECTED_FILES in verify.conf.sh"
fi

# Ledger summary: a combined hash for the parent to compare after merge.
RESULTS_JOINED="${RESULTS[*]:-}" EVID="$EVID" TASK="$TASK" \
GIT_SHA="$GIT_SHA" VETO="$VETO" "$PYTHON" - <<'PYEOF'
import hashlib, json, os
evid = os.environ["EVID"]
crits = {}
for name in sorted(os.listdir(evid)):
    if name.endswith(".json") and not name.startswith(".") \
            and name != "summary.json":
        with open(os.path.join(evid, name), encoding="utf-8") as fh:
            rec = json.load(fh)
        crits[rec["crit_id"]] = rec["status"]
ledger_hash = hashlib.sha256(
    json.dumps(crits, sort_keys=True).encode()).hexdigest()
summary = {
    "task": os.environ["TASK"],
    "git_sha": os.environ["GIT_SHA"],
    "verdict": "VETO" if os.environ["VETO"] == "1" else "PASS",
    "crits": crits,
    "ledger_hash": ledger_hash,
}
with open(os.path.join(evid, "summary.json"), "w", encoding="utf-8") as fh:
    json.dump(summary, fh, indent=2, sort_keys=True)
print(f"ledger: {evid}/summary.json hash={ledger_hash[:16]}")
PYEOF

if [ "$VETO" -eq 1 ]; then
  echo "VETO: verify failed — the task does not proceed to the review gate."
  exit 1
fi
echo "PASS: all criteria passed (skipped ones are recorded in the ledger, not passed)."
exit 0
