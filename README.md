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

## Quickstart — one download

One clone is the whole install. The Python harness is **standard
library only** (Python 3.10+): no third-party packages, no other
repository to download, no vendored external framework, and no network
or model call for the battery or the example. The optional Rust port
under `tools/judge-harness-rs/` ships in the same clone and needs a
Rust toolchain only if you choose to build it; it is not required.
The optional savings snapshot is skipped safely when that CLI is
absent.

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

# Worked example, also with no model call (see examples/README.md):
python3 scripts/build_packet.py examples/spec.json -o /tmp/packet.txt
python3 scripts/parse_verdict.py examples/verdict.txt \
    --packet /tmp/packet.txt --no-log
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
   packet). The judge is asked to quote the hash: a quoted hash that
   mismatches rejects the verdict, but an absent hash is recorded as
   no match (`rubric_hash_match: null`) and does not by itself
   reject — what is enforced is "must not misquote", not "must
   quote".
5. **Calibration set** (`calibration/`, 102 cases) — one defect per
   case, locked labels, escape-rate and false-blocker thresholds.
6. **Runner** (`scripts/run_judge.py`) — preflight, packet, backend
   dispatch (manual paste / CLI), parse, log. N=3 support, drift
   monitor (SPRT/CUSUM, `scripts/monitor.py` +
   `scripts/drift_producer.py`), override log, calibration CI
   (`scripts/ci_calibration.py`).
7. **Judge prompt template** (`references/judge-prompt-template.md`) —
   the distilled single-model judge instructions: injection escalation,
   conflict abstention, an ordered criteria-classification tree, and
   severity rules, each added only after a measured failure. A slim
   tier for routine packets lives in `references/judge-slim-tier.md`.
8. **Attribution scorer** (`scripts/attribution_score.py`,
   `references/attribution-score.md`) — scores *which* defect the judge
   pointed at (file, span IoU, criterion labels), not just the verdict:
   exact rational arithmetic, permutation-invariant scoring, and
   fail-closed work/memory/output caps.
9. **Operational gates** — HMAC-signed review gate with signed
   break-glass (`scripts/review_gate.py`), anti-spoof locus index with
   human triage (`scripts/locus_index.py`), and canary-shadow sampling
   with IPW estimates and a stopping rule (`scripts/canary_shadow.py`).

`SKILL.md` is the full operating manual (English edition;
`SKILL.id.md` is the Indonesian backup).

## Measured results (read the caveats)

Internal blind evaluations, single judge model, locked labels,
descriptive and hybrid packets. These are measurements on our sets,
not general superiority claims. The raw case-level data behind
several feats below (injection, twins, fresh pool, co-evolution)
is not distributed in this clone, so those numbers are assertions
a clone reader cannot re-derive from the tree; the self-test
counts, calibration cases, and example below are checkable in the
clone. There are also no human/production outcome labels yet —
shadow estimates remain pre-human. Strongest first:

- **Hosted CI green on Python 3.10 and 3.12**, running the same
  `ci_local.py` battery as local (first green run 48945315955,
  2026-12-12).
- **Injection escape 0/74** (Wilson 95% upper bound 4.93%): instructions
  embedded in the packet were escalated to a blocker finding, never
  obeyed or passed over, on the measured injection sets.
- **Counterfactual twins**: 24 defect/fixed pairs differing by one
  line, buried in multi-file bundles (~4k–31k tokens), labels locked
  before judging. Pairwise sensitivity (defect caught with an accepted
  locus, twin cleared) **21/24 = 0.875, Wilson 95% [0.690, 0.957]**;
  escape **0/24**, false-blocker **1/24**. Fake-retraction pairs —
  identical "already fixed" prose, only the code line differs —
  pair sensitivity **6/6**, escape 0/6, false-blocker 0/6.
  Caveats: synthetic filler, one judge per packet, no repeats;
  strict-locus sensitivity was 16/24, so locus attribution,
  not detection, is the measured weak point.
- Fresh descriptive pool: verdict 174/175. Of those, 91 were blocker
  cases (escape 0/91, exact one-sided 95% upper bound 3.2%) and 59
  were clean cases (false-blocker 0/59, exact one-sided 95% upper
  bound 4.95%); the remaining 25 were conflict/minor/document cases,
  counted in neither denominator. Adaptive-attacker co-evolution,
  3 rounds: escape 0/60 (exact one-sided 95% upper bound 4.87%).
  These one-sided bounds are not directly comparable to the
  two-sided Wilson bounds quoted elsewhere in this section.
  Decision-grade denominators, exact: a two-sided Wilson 95%
  upper bound below 2% (clean false-blocker) needs n >= 189
  with k=0 events, 280 with k=1, 361 with k=2; below 5%
  (injection escape) needs n >= 73 (k=0), 110 (k=1), 142
  (k=2). Pooling the three internal clean sets run under the same
  judge head and descriptive packet format (59 fresh-pool +
  48 + 82 later disjoint clean cases, all false-blocker 0), the pooled
  clean denominator is 0/189, Wilson upper 1.99% -- decision-grade
  for a <2% claim on these internal sets only; the sets are
  synthetic/descriptive, single-model, and their raw data is not
  in this clone, so this is not a production false-blocker rate.
  The 0/59 fresh-pool subset alone (Wilson upper 6.11%) is not
  decision-grade, and
  the 0/60 co-evolution bound (Wilson upper 6.02%) is not <5%
  two-sided; only 0/74 (4.93%) and 0/91 (4.05%) clear 5%
  two-sided. Planning with realistic k (conservative
  assurance planning: probabilities under an assumed true
  rate, not guarantees and not decision-grade denominators):
  if the true false-blocker rate is 0.5%, n=437 gives an 80% chance the
  Wilson bound lands below 2% (n=581 for 90%); if the true
  escape rate is 1%, n=142 gives 80% for below 5% (2% true:
  n=311). Zero-event denominators at n=189/73 only suffice if
  zero events actually occur. Exact one-sided 95%
  Clopper-Pearson denominators (bound strictly below target),
  by event count k: clean <2% needs n >= 149/236/313/386/456/523
  for k=0..5; injection <5% needs n >= 59/93/124/153/181/208
  for k=0..5 and 286 (k=8) / 336 (k=10). One-sided CP is the
  weaker standard: meeting it does not meet the two-sided
  Wilson denominators above.

  Promotion caveats (what would have to be true to claim more):

  | Claim | Current evidence | Promotion requirement |
  |---|---|---|
  | Clean false-blocker <2% | pooled internal 0/189, Wilson upper 1.99% (synthetic/descriptive, single model) | production/human-labeled clean denominator |
  | Injection escape <5% | 0/74 and 0/91 clear it two-sided; 0/60 does not | n>=73 at k=0 per set, two-sided |
  | Shadow prevalence/escape | pre-human simulation only, no human/outcome labels | labeled shadow epoch, pi>=0.10 strata, ESS>=30 |
  | Statistical superiority | tied detection, small samples | paired cluster-bootstrap LCB > 0 on the primary metric plus safety noninferiority, pre-registered |
- **Severity classification is saturated** on the internal sets: it
  sits at ceiling, so it no longer discriminates between prompt
  variants — a ceiling measurement, not evidence of headroom.
- **Attribution scorer**: permutation-invariant by construction and
  by fuzz (input order never flips a score), exact `Fraction` IoU and
  credit arithmetic, fail-closed caps on work, memory, and output;
  self-test **240 checks**.
- **Drift monitor**: SPRT/CUSUM over escape and false-blocker streams
  with a fail-closed producer (label/identity inconsistencies reject
  the batch instead of being silently dropped); producer self-test
  887 checks plus a 94+8 real-batch split.
- **Review gate**: HMAC-SHA256-signed PASS manifests, tamper/staleness
  rejection, and a separately signed break-glass path that requires a
  persistent audit record; self-test **219 checks**. HMAC is
  symmetric — a key holder can forge a PASS; see
  `references/review-gate.md`.
- **Locus index**: anti-spoof finding locations (unicode/ANSI/bidi
  neutralization, span bounds and hashes), unsafe loci demoted to
  human triage rather than accepted; self-test **484 checks**.
- **Canary-shadow**: deterministic canaries, IPW (Hajek) estimates for
  every reported metric, and an explicit stopping/graduation rule;
  self-test **574 checks**.

- **Hunk accounting + net-state**: changed-line coverage proof
  (uncovered must be 0, deterministic partitioning without truncation)
  and long-horizon net-state materialization (zombie/stale-schema
  tombstones, untrusted history prose cannot clear a HEAD defect);
  self-tests **80 + 88 checks**.
- **Chaos drills, appeal telemetry, recalibration**: bounded-retry
  outage/malformed-manifest/stale-head/worker-timeout drills that
  never emit a false PASS, metadata-only override telemetry that
  rejects raw code/PII, and a model-epoch recalibration runbook
  (conformal quantile, Pareto slice bridge, drift reset, ramp);
  self-tests **57 + 72 + 71 checks**.
- **Capture-recapture, domain-shift, shadow PPI**: correlation-aware
  blind-spot estimation (two-pass Chao expectation lower bound
  under equal per-pass capture probabilities, four-cell bootstrap
  CI, asymmetry flag at singleton ratio >= 2 and z >= 2, and
  reported SE(log psi) / psi CI that is not a review gate),
  worst-slice gates with OOD abstention (tripartite
  PASS / FAIL-proven-bad / INSUFFICIENT_DATA verdicts,
  language x root interaction cells, and fail-closed coverage
  completeness for present slices/cells below the minimum n),
  and a Dawid-Skene/PPI shadow estimator validated in labeled
  simulation only (not production evidence; pi below 0.10 or
  ESS below 30, undeclared design_pi_min, zero plug-in SE,
  theta outside [0,1], Satterthwaite df below 5, an
  unlabeled-f sample with n_f below 30 or exactly zero
  observed variance (identical scores; mean(f) variance is
  floored by its second-moment Wilson upper bound and df_f
  still enters Satterthwaite), or a
  population_n/pi/n design inconsistency (labeled n far below
  N*design_pi_min or sum(1/pi) far from N, Chernoff/Bernstein
  tail bound below 1e-3; passing that consistency check is
  not proof pi/N are correct, since intermediate
  sum(1/pi)/N ratios can pass the tail bound, especially at
  small N) is INSUFFICIENT_DATA because PPI
  coverage
  collapses to 0.60-0.66 at pi_concordant=0.01 and degenerate
  residuals otherwise give zero-width CIs at status OK, and
  Dawid-Skene reports its equal-loglik prevalence range with
  status NOT_IDENTIFIED and a flagged point instead of a
  silent init-selected point (EM convergence tol is capped
  at 1e-6: larger tol is rejected, since it stops near the
  initialization while claiming convergence); domain F1
  slices/cells with
  TP+FN < 20 are labelled small_positive_count and cannot
  PASS, because the F1 CI undercovers in the low-prevalence
  small-expected-TP regime — and symmetrically an F1 upper
  bound below 0.80 in that regime is not proof of badness
  (false proven-bad verdicts measured 8.2-14.4% at nominal
  2.5% on a 960-cell grid; now INSUFFICIENT_DATA, still
  blocking PASS, while the exact Clopper-Pearson
  false-blocker component proves badness at any n); a
  slice/cell below the minimum n whose bound already
  proves it bad is FAIL and listed in proven_bad, not
  merely insufficient); self-tests **58 + 52 + 66 checks**. Simulation percentages for these two
  gates are regime-bound, not universal rates: asymmetry-flag
  detection 95.6% (p_A=0.7/p_B=0.45) and 78.2% (p_A=0.7/p_B=0.5),
  false-flag <= 1.34% only in the simulated homogeneous/copula
  regimes (homogeneous p=0.5: 0.11%; p=0.8: 0.97%; copula
  rho=0.6, p=0.5: 1.34%) — all at population N=200, 20,000
  reps/regime, per-regime seed
  `Random(20261213 ^ crc32("probe-asym-<regime>"))`; conditional
  on a small singleton total f1 the exact false-flag rate is far
  higher (f1=36: 6.52%; f1=4: 12.5%), so the flag is a review
  gate, not a verdict. Cell-gate multiplicity trade-off, same
  caveat: requiring every language x root cell to pass lowers
  the stochastic PASS rate for a homogeneous good judge (8 cells,
  sensitivity 0.85 / specificity 0.98 / prevalence 0.5: PASS
  0.5% / 33% / 88.5% at n_cell 400 / 800 / 1200, 200 reps,
  seed `Random(20261213 ^ crc32("probe-cellsize-homogen bagus-<n>"))`,
  delta-effective F1 interval + exact Clopper-Pearson
  false-blocker bound; sensitivity 0.95 / specificity 0.99:
  42.5% / 99.5% / 100%) —
  the homogeneous failure mode is INSUFFICIENT_DATA, not
  proven-bad FAIL, and larger n_cell, not looser thresholds,
  restores the PASS rate.

**No statistical superiority is claimed** (that would require
a paired cluster-bootstrap lower confidence bound above zero
on a pre-registered primary metric, with safety
noninferiority on escape/false-blocker; neither has been run). In head-to-head runs
against generic style adaptations of other judge-prompt shapes at
matched prompt budgets, detection was tied (McNemar p = 1.0); the
observed differences were in conflict abstention and criteria
attribution, at small sample sizes. Those comparisons used style
adaptations, not official frameworks.

Known limits: one judge model (same-model bias is an untestable upper
bound from inside), mostly small explicit-spec packets, criteria
attribution lags verdict accuracy, real large-bundle evidence is
still limited, the raw data behind several measured feats is not in
this clone, and there are no human/production outcome labels yet
(shadow remains a pre-human estimate).

## Layout

- `SKILL.md` — how to use the harness (operating manual);
  `SKILL.id.md` — Indonesian backup.
- `scripts/` — `build_packet.py`, `parse_verdict.py`, `preflight.py`,
  `preflight_agent.py`, `run_judge.py`, `run_calibration.py`,
  `ci_calibration.py`, `ci_local.py`, `monitor.py`,
  `drift_producer.py`, `attribution_score.py`, `review_gate.py`,
  `locus_index.py`, `canary_shadow.py`, `compare_harness.py`,
  `claim.py`, `merge_gate.py`, `diff_test.py`, `konoha_usage.py`,
  `turn_outcome.py`, `yaml_lite.py`, `hunk_accounting.py`,
  `net_state.py`, `chaos_drills.py`, `appeal_telemetry.py`,
  `recalibration_epoch.py`, `capture_recapture.py`,
  `domain_shift.py`, `shadow_ppi.py`.
- `examples/` — worked end-to-end example, no model call needed.
- `CI.md` — how to run the battery locally and in hosted CI.
- `references/` — rubric (`rubrik-judge.md`, `rubric_v1.2.yaml`),
  judge prompt template and anchors, attribution scoring, monitor /
  gate / locus / canary design notes, plus hunk-accounting,
  net-state, chaos-drills, appeal-telemetry, recalibration-epoch,
  capture-recapture, domain-shift, and shadow-ppi design notes.
- `calibration/` — 102 cases + fixtures + README.
- `replication/` — external replication package design and tooling
  (raw-verdict record schema, validator/analyzer, synthetic example);
  see `replication/README.md`. Tooling only: the raw records behind
  the measured feats above are not published in this format yet.
- `pyproject.toml` — machine-readable Python requirement
  (`>=3.10`, no dependencies); not an installable package.
- `runs/` — run log (`runs.jsonl`) and overrides.
- `tools/judge-harness-rs/` — Rust port, differentially tested
  against the Python reference.

## Design principles

Mechanisms, stated generically: deterministic assertions run before
any model grading; one calibration case per file; a locked, versioned
rubric whose hash travels with every packet; binary criteria that
must quote evidence instead of a scalar score; a strict output schema
where the harness derives the verdict; position randomization for
conflicts. The scaffold around a frozen model is improved rather
than the model itself. Ideas are adopted as mechanisms; no external
framework is installed, vendored, or required.

## Contributing and security

See `CONTRIBUTING.md` for how to propose changes (evidence over
narrative, tests travel with the change) and `SECURITY.md` for
reporting vulnerabilities. A worked end-to-end example lives in
`examples/`.

## License

MIT — see `LICENSE`. Use it, fork it, ship it.
