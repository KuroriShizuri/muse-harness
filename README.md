# muse-harness

A judge harness for AI agents: a mechanical, auditable way to have one model
validate another agent's work — with the verdict derived from findings, not
from the judge's word.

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
5. **Calibration set** (`calibration/`, 17 cases in v1.2) — one defect
   per patch, with escape-rate and false-blocker thresholds.
6. **Runner** (`scripts/run_judge.py`, v1.3) — preflight, packet,
   backend dispatch (Kiro web / manual / Antigravity CLI), parse, log.
   N=3 support, verdict-rate monitor, override log, calibration CI.

## The distilled rubric

`references/rubrik-judge.md` holds the distilled evaluation knowledge:
judge failure modes and guards, severity rules, error-vs-limitation
distinction, conflicting-source hierarchy, diff-only vs full validation,
calibration design, the 10-part judge prompt template, N=3 mechanics,
and canary design. Items are labeled `[ADA]` (implemented),
`[REKOMENDASI]` (not yet implemented), or `[SEBAGIAN]`.

## Status

- **v1.2 — adopted.** Evidence IDs, derived verdict, deterministic
  preflight, locked rubric hash, calibration framework, conflict
  shuffling.
- **v1.3 — in progress.** Automation (`run_judge.py`, N=3, monitor,
  override log, CI), calibration set 17 → 100 cases, Rust port of the
  Python scripts (majority-Rust goal, Python stays the differential-test
  reference), Konoha-first evidence gathering.

## Layout

- `SKILL.md` — how to use the harness.
- `scripts/` — `build_packet.py`, `parse_verdict.py`, `preflight.py`,
  `run_calibration.py`, `yaml_lite.py`, `run_judge.py`, `monitor.py`,
  `ci_calibration.py`, `konoha_usage.py` (v1.3).
- `references/` — `rubrik-judge.md`, `rubric_v1.2.yaml`.
- `calibration/` — cases + fixtures + README.
- `runs/` — run log (`runs.jsonl`) and overrides.
- `tools/` — Rust port (`judge-harness-rs/`, v1.3).

## Design references

The design draws on public evaluation-harness work (Rulers, promptfoo,
lm-eval-harness, DeepEval, ResearchRubrics, llm-as-judge-platform) and
on the scaffold-over-model idea: improve a frozen model by improving
the execution scaffold around it, rather than the model itself
(see the MUSE harness paper, arXiv:2606.03005, for that framing).
Ideas are adopted; no external framework is installed.
