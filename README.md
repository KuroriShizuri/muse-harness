# muse-harness

A judge harness for AI agents: a mechanical, auditable way to have one
model validate another agent's work — with the verdict derived from
findings, not from the judge's word.

## What it is

Five layers, each with a different kind of evidence:

- **T1 Router** — pick the right skill / connector / MCP tool for the task.
- **T2 Self-check** — the builder verifies its own output (tests, numbers).
- **T3 EGM goldfish review** — an independent reviewer reads the work and
  runs its own adversarial checks. Verdict: LOLOS or TIDAK LOLOS.
- **T4 Self-audit** — a security scan (CRITICAL / HIGH / MEDIUM).
- **T5 Judge** — an external model validates a mechanical evidence packet.
  Verdict: VALID or TIDAK VALID. One blocker vetoes the line.

No single layer is trusted alone. Parent verification (full battery +
full read of the result) is the out-of-bag check.

## Quickstart

Requirements: Python 3.10+ (standard library only for the Python
scripts — no third-party packages), git. No network and no model
call are needed for the battery. The optional Konoha savings
snapshot is skipped safely when that CLI is absent, and the
optional Rust port under `tools/judge-harness-rs/` needs a Rust
toolchain.

Runtime-tested: CPython 3.10.22 (full battery green locally,
2026-12-12) and hosted CI on Python 3.10 and 3.12 (first green
run 48945315955, 2026-12-12). Other Python versions are not
runtime-tested for this tree. Some self-tests assume Unix
(`time.tzset`); Windows is not runtime-tested.

```bash
git clone https://github.com/KuroriShizuri/muse-harness.git
cd muse-harness

# Self-tests (no model call, no network):
python3 scripts/ci_local.py --quick   # fast subset, under a minute
python3 scripts/ci_local.py           # full battery, a few minutes
```

`ci_local.py` is the single definition of the CI battery; hosted
CI runs the same command on Python 3.10 and 3.12 (see `CI.md`).

Note: some self-tests spawn git subprocesses. If your global git config
forces commit signing, run them with
`GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign GIT_CONFIG_VALUE_0=false`
prefixed. Do not run the self-tests under `python3 -O`.

## How the judge works

1. **Packet, built mechanically, never retyped** (`scripts/build_packet.py`).
   Battery numbers, change list with evidence, open conflicts the judge
   must decide, and an honesty section. No previous-layer verdicts as
   quality signals; no sender narrative.
2. **Deterministic preflight** (`scripts/preflight.py`) — test arithmetic,
   hash match, totals not down, skip not up, change-to-test map,
   injection-pattern scan. Any failure is an automatic TIDAK VALID;
   the judge is never called.
3. **Verdict derived by the harness, not the judge**
   (`scripts/parse_verdict.py`). The judge writes findings; the harness
   derives VALID iff zero blockers. Judge verdict words are recorded
   and ignored when they disagree.
4. **Locked rubric** (`references/rubric_v1.2.yaml`, SHA-256 in every
   packet). The judge must quote the hash; a mismatch rejects the verdict.
5. **Calibration set** (`calibration/`, 102 cases) — one defect per
   case, locked labels, escape-rate and false-blocker thresholds.
6. **Runner** (`scripts/run_judge.py`) — preflight, packet, backend
   dispatch (manual paste / CLI), parse, log. N=3 support, drift
   monitor (SPRT/CUSUM, `scripts/monitor.py`), override log,
   calibration CI (`scripts/ci_calibration.py`).
7. **Judge prompt template** (`references/judge-prompt-template.md`) —
   the distilled single-model judge instructions: injection escalation,
   conflict abstention, an ordered criteria-classification tree, and
   severity rules, each added only after a measured failure.

`SKILL.md` is the full operating manual (in Indonesian).

## Measured results (read the caveats)

Internal blind evaluations, single judge model, locked labels,
descriptive and hybrid packets. These are measurements on our sets,
not general superiority claims:

- Fresh descriptive pool: verdict 174/175. Of those, 91 were blocker
  cases (escape 0/91, exact 95% upper bound 3.2%) and 59 were clean
  cases (false-blocker 0/59, upper bound 4.9%); the remaining 25 were
  conflict/minor/document cases, counted in neither denominator.
- Adaptive-attacker co-evolution, 3 rounds: escape 0/60 (upper bound 4.9%).
- Injection regression: capture 37/37 (lower bound about 92%).
- Head-to-head vs style adaptations of well-known judge harnesses
  (MT-Bench-style, G-Eval-style, promptfoo llm-rubric-style, Inspect
  model-graded-style, DeepSeek Harness preset, and others) at matched
  prompt budgets: no opponent beat muse-harness on any unit; detection
  was tied, the observed differences were in conflict abstention and criteria
  attribution. Comparisons used style adaptations, not the official
  frameworks, and sample sizes were small (McNemar mostly
  non-significant).

Known limits: one judge model (same-model bias is an untestable upper
bound from inside), mostly small explicit-spec packets, criteria
attribution lags verdict accuracy, real large-bundle evidence is
still limited.

## Layout

- `SKILL.md` — how to use the harness (operating manual).
- `scripts/` — `build_packet.py`, `parse_verdict.py`, `preflight.py`,
  `preflight_agent.py`, `run_judge.py`, `run_calibration.py`,
  `ci_calibration.py`, `ci_local.py`, `monitor.py`,
  `compare_harness.py`, `claim.py`, `merge_gate.py`, `diff_test.py`,
  `konoha_usage.py`, `turn_outcome.py`, `yaml_lite.py`.
- `examples/` — worked end-to-end example, no model call needed.
- `CI.md` — how to run the battery locally and in hosted CI.
- `references/` — rubric (`rubrik-judge.md`, `rubric_v1.2.yaml`),
  judge prompt template and anchors, design notes.
- `calibration/` — 102 cases + fixtures + README.
- `runs/` — run log (`runs.jsonl`) and overrides.
- `tools/judge-harness-rs/` — Rust port, differentially tested
  against the Python reference.

## Design references

The design draws on public evaluation-harness work (promptfoo,
lm-eval-harness, DeepEval, Inspect, MT-Bench, G-Eval, JudgeBench) and
on the scaffold-over-model idea: improve a frozen model by improving
the execution scaffold around it, rather than the model itself.
Ideas are adopted; no external framework is installed or vendored.

## Contributing and security

See `CONTRIBUTING.md` for how to propose changes (evidence over
narrative, tests travel with the change) and `SECURITY.md` for
reporting vulnerabilities. A worked end-to-end example lives in
`examples/`.

## License

MIT — see `LICENSE`. Use it, fork it, ship it.
