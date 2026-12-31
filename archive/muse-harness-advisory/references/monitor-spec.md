# Specification monitor.py (round 6 Q2 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet implemented and not yet is tested. Threshold = table Q9 round 5.

## Source data

- `state/harness.db` (table Q3 + view `v_validation_real`).
- `runs.jsonl` (event stage: check mechanical, S1/S2, model_id).
- `calibration_report.json` latest from CI.

## Window (is calculated per query, monitor not store state itself)

- **Window work:** 30 validation real last (canary not is calculated), status Done.
- **Baseline:** validation real 90 day last, is reduced 30 validation window work (so that window not comparing dirinya itself). Only validation that `judge_bundle_hash`-nya never terkena freeze or rollback.
- **Canary:** 10 canary negative last + all canary positive since report last.

```python
@dataclass
class Window:
    validation: list[Row]          # 30 last
    baseline: list[Row]          # 90 day minus window
    canary_neg: list[CanaryRow]  # 10 last
    canary_pos_new: list[CanaryRow]
    events: list[dict]           # runs.jsonl for job_id in window
    calibration: dict | None       # report latest + baseline version active

@dataclass
class HasilMetrik:
    name: str
    value: float | None
    baseline: float | None
    n: int
    level: Literal["OK","DATA_KURANG","VIGILANT","INVESTIGASI","FREEZE","ROLLBACK"]
    detail: str
```

All metric shaped `f(j: Window, cfg) -> HasilMetrik`. Threshold is stored in
`monitor.yaml`, its value equal to table Q9 round 5.

## Function per metric

| Function | Rumus | n minimum |
|---|---|---|
| canary_pos_escape | Count ESCAPE with terkonfirmasi=1 in canary_pos_new | 1 |
| canary_neg_false_block | Count FALSE_BLOCK in 10 canary negative last, plus detection 2 berturut-turut | 5 |
| calibration_escape_critical | Is taken from report CI latest | - |
| calibration_false_block_delta | False-blocker report latest is reduced baseline version active, in point percent | - |
| rate_not_valid | Difference point percent proportion TIDAK_VALID window vs baseline | 30 (window), 50 (baseline) |
| reference_fictitious | Reference discarded check mechanical ÷ total reference, from event check_mechanical | 200 reference |
| agreement_3of3 | Finding blocker dukungan 3/3 ÷ finding blocker dukungan ≥1/3 (validation N=3), bandingkan with baseline | 10 finding |
| s1s2_not_sepakat | Observation S1 ≠ S2 ÷ observation that is sent to call 2 (use 30 observation last, not 30 validation — validation release rarely) | 30 observation |
| output_not_complete | Call judge fail check schema/coverage at experiment first ÷ total call | 30 call |
| model_id_change | model_id in event latest different from that in-pin in config/model.yaml | 1 |

n below minimum → DATA_KURANG, not triggering any. Exception: canary
positive and model_id remain active at n=1.

## Schedule and tindakan

- Every day: metric canary + model_id_change.
- Every week: all metric + write report.
- Trigger event (canary positive pass, model change) diproses directly by
  `canary.detect`, without waiting schedule monitor. Monitor only memastikan
  its trigger not missed — e.g.. exists escape terkonfirmasi but freeze not
  active → monitor call freeze itself.

| Level | Tindakan automatic | Need human |
|---|---|---|
| VIGILANT | Recorded in report | Not |
| INVESTIGASI | Dispatch CI calibration set tuning, sample 10 verdict latest enter antrean review, made tiket | Yes, for closing tiket |
| FREEZE | canary.freeze(reason, versi_tersangka) | Yes, for unfreeze |
| ROLLBACK | Automatic Only if third requirement terpenuhi: version active change in 14 day last, version previous pass calibration, its trigger occur after version new active. If not, monitor make usulan rollback and system remain freeze. | Yes, if rollback not automatic |

Threshold FREEZE/ROLLBACK (equal to Q9 round 5): FREEZE = canary positive
pass and terkonfirmasi, or calibration mingguan have escape critical ≥1.
ROLLBACK = >4 from 10 canary negative diblokir, false-blocker calibration rise
+10 point percent, reference fictitious >5%, or model change then fail gate
calibration.

## Format report mingguan

Written to `reports/monitor/2026-W48.md` and `.json`. Content: version active
(judge-v1.3.0, bundle hash), model (pin match: yes/not), freeze active,
tiket investigasi open, table metric (value, baseline, n, level), tindakan
week this, change since week then.
