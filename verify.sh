#!/usr/bin/env bash
# verify.sh — gerbang deterministik workflow baru (2026-12-31).
#
# Rebuild dari source -> baterai tes -> checks/ -> ledger bukti
# per crit_id di evidence/<task>/<crit_id>.json. Satu crit gagal =
# veto (exit 1), tugas tidak naik ke gerbang penilaian (EGM).
# Klaim "sudah dicek" tanpa ledger tidak punya nilai.
#
# Konfigurasi per repo di verify.conf.sh (di-source bila ada):
#   BUILD_CMD        perintah rebuild dari source (wajib; kosong = veto)
#   TEST_CMD         perintah baterai tes (wajib; kosong = veto)
#   LINT_CMD         opsional; bila diisi tapi tool tidak ada = veto,
#                    kecuali LINT_OPTIONAL=1 (dicatat skipped, bukan pass)
#   BINARY_PAIRS     array "binari:source" untuk cek stale binary
#   PROTECTED_FILES  array berkas yang tidak boleh berubah selama verify
#   DOCX_FILES       array docx profil org-plain (opt-in)
#   PYTHON           interpreter untuk checks (default python3)
#
# Pakai: ./verify.sh [--task NAMA] [--profile org-plain DOCX...]
#                    [--only CRIT-ID]...
# Exit: 0 semua crit lulus/skipped-tercatat, 1 veto, 2 salah pakai.
set -u
cd "$(dirname "$0")" || exit 2
ROOT="$(pwd)"

TASK="adhoc"
PROFILE_DOCX=()
ONLY=()
while [ $# -gt 0 ]; do
  case "$1" in
    --task) TASK="${2:?--task perlu nama}"; shift 2 ;;
    --profile)
      [ "${2:-}" = "org-plain" ] || { echo "profil tidak dikenal: ${2:-}"; exit 2; }
      shift 2
      while [ $# -gt 0 ] && [ "${1#--}" = "$1" ]; do
        PROFILE_DOCX+=("$1"); shift
      done ;;
    --only) ONLY+=("${2:?--only perlu crit_id}"); shift 2 ;;
    *) echo "argumen tidak dikenal: $1"; exit 2 ;;
  esac
done
case "$TASK" in *[!A-Za-z0-9._-]*) echo "nama task tidak aman: $TASK"; exit 2 ;; esac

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

# run_crit CRIT_ID "perintah shell" [status-skip-alasan]
run_crit() {
  local crit="$1" cmd="$2" skip="${3:-}"
  wanted "$crit" || return 0
  local log="$EVID/logs/$crit.log" start end dur rc status
  start=$(date +%s)
  if [ -n "$skip" ]; then
    printf 'SKIPPED: %s\n' "$skip" > "$log"; rc=0; status="skipped"
  elif [ -z "$cmd" ]; then
    printf 'FAIL: perintah untuk %s kosong di verify.conf.sh (fail-closed)\n' "$crit" > "$log"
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

# Snapshot berkas terlindung SEBELUM apa pun jalan (probe/build/tes
# tidak boleh menulis kanvas).
SNAP="$EVID/.protected-snapshot.json"
if [ ${#PROTECTED_FILES[@]} -gt 0 ]; then
  "$PYTHON" checks/check_canvas_immutability.py --snapshot "$SNAP" \
    "${PROTECTED_FILES[@]}" > "$EVID/logs/.snapshot.log" 2>&1 \
    || { echo "[fail] snapshot berkas terlindung"; VETO=1; }
fi

run_crit CRIT-BUILD "$BUILD_CMD"

STALE_CMD=""
for pair in "${BINARY_PAIRS[@]:-}"; do
  [ -n "$pair" ] && STALE_CMD="$STALE_CMD --pair '$pair'"
done
if [ -n "$STALE_CMD" ]; then
  run_crit CRIT-STALE-BINARY "$PYTHON checks/check_stale_binary.py$STALE_CMD"
else
  run_crit CRIT-STALE-BINARY "" "tidak ada BINARY_PAIRS di verify.conf.sh"
fi

run_crit CRIT-TESTS "$TEST_CMD"

if [ -n "$LINT_CMD" ]; then
  LINT_BIN="${LINT_CMD%% *}"
  if command -v "$LINT_BIN" >/dev/null 2>&1; then
    run_crit CRIT-LINT "$LINT_CMD"
  elif [ "$LINT_OPTIONAL" = "1" ]; then
    run_crit CRIT-LINT "" "tool lint '$LINT_BIN' tidak terpasang (LINT_OPTIONAL=1); CI tetap menjalankannya"
  else
    run_crit CRIT-LINT "echo tool lint tidak ada: $LINT_BIN; exit 1"
  fi
else
  run_crit CRIT-LINT "" "LINT_CMD tidak dikonfigurasi"
fi

run_crit CRIT-DIFF-HYGIENE "$PYTHON checks/check_diff_hygiene.py"
run_crit CRIT-SECRETS "$PYTHON checks/check_secrets.py"

ALL_DOCX=("${DOCX_FILES[@]:-}" "${PROFILE_DOCX[@]:-}")
DOCX_LIST=()
for d in "${ALL_DOCX[@]}"; do [ -n "$d" ] && DOCX_LIST+=("$d"); done
if [ ${#DOCX_LIST[@]} -gt 0 ]; then
  run_crit CRIT-PLAIN-DOCX "$PYTHON checks/check_plain_docx.py ${DOCX_LIST[*]}"
else
  run_crit CRIT-PLAIN-DOCX "" "profil org-plain tidak diminta (opt-in)"
fi

if [ ${#PROTECTED_FILES[@]} -gt 0 ]; then
  run_crit CRIT-CANVAS-IMMUTABILITY \
    "$PYTHON checks/check_canvas_immutability.py --compare '$SNAP'"
else
  run_crit CRIT-CANVAS-IMMUTABILITY "" "tidak ada PROTECTED_FILES di verify.conf.sh"
fi

# Ringkasan ledger: hash gabungan untuk dibandingkan parent sesudah merge.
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
  echo "VETO: verify gagal — tugas tidak naik ke gerbang penilaian."
  exit 1
fi
echo "PASS: semua crit lulus (skipped tercatat di ledger, bukan pass)."
exit 0
