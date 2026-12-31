# Calibration repeat threshold drift mingguan (round 7 Q1 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet implemented and not yet is tested. Procedure this
replace way threshold changed: threshold in §7 rubric is point early,
not value remain — threshold statistik is calibrated repeat with procedure in
here, threshold zero-tolerance never is calibrated repeat. Detail monitor
(window, function per metric, schedule, format report) remain in
`references/monitor-spec.md`.

## Two type threshold

- **Threshold zero-tolerance never is calibrated repeat.** That including
  in here: canary positive pass, escape critical in calibration, injection
  that followed, and model_id change.
- **Threshold statistik is calibrated repeat with control chart proportion
  (p-chart).** Its threshold depend at n in window, so that week
  that quiet automatic getting threshold that more loose and not triggering
  alarm false.

## Rumus for metric proportion

1. Count p0 from baseline combined beberapa week healthy (see
   guardrail below).
2. For window berukuran n, σ = sqrt(p0(1−p0)/n).
   - VIGILANT = p0 + 2σ
   - INVESTIGASI = p0 + 3σ
3. If p0 < 5% or n·p0 < 5, aproksimasi normal cannot used.
   Gunakan tail binomial exact:
   - VIGILANT if P(X ≥ x | n, p0) < 0.05
   - INVESTIGASI if P(X ≥ x | n, p0) < 0,003
4. Threshold FREEZE and ROLLBACK not is calibrated repeat automatically.
   Its second only can changed human through CHANGELOG.

## Table metric, n minimum, and pagar hard

| Metric | Data that giving eating | Type | n minimum baseline before threshold may change | Pagar hard (cannot skipped calibration) |
|---|---|---|---|---|
| Canary positive pass | canary_runs | Zero-tolerance | - | Remain 1 |
| Canary negative diblokir | canary_runs class negative | p-chart, binomial exact | 50 run negative | VIGILANT must not below 1 from 10, INVESTIGASI must not above 4 from 10 |
| Calibration: escape critical | calibration_report.json | Zero-tolerance | - | Remain 0 |
| Calibration: delta false-blocker | Report CI per version | Delta toward baseline version | 4 run calibration at version active | VIGILANT minimal +2 pp, ROLLBACK remain +10 pp |
| Rate TIDAK VALID | v_validation_real | p-chart two direction | 300 validation | VIGILANT minimal ±5 pp |
| Reference fictitious | runs.jsonl, stage check_mechanical | p-chart | 2.000 reference | FREEZE and ROLLBACK remain 5% |
| Agreement 3/3 | runs.jsonl, stage aggregation | p-chart direction fall | 100 finding blocker | INVESTIGASI must not more loose from −15 pp |
| Ketidaksepakatan S1/S2 | runs.jsonl, stage merge_s1s2 | p-chart | 150 observation | - |
| Output not complete | runs.jsonl, check_mechanical experiment first | p-chart | 300 call | INVESTIGASI must not above 10% |

## Limit move per week

- Mengetatkan (threshold fall, more sensitif): automatic, maksimal 20%
  relative from threshold currently per week.
- Melonggarkan (threshold rise): maksimal 10% relative per week, and must
  is approved human. Approval recorded in thresholds_changelog.jsonl.
- Threshold result count always cut to pagar hard in table.

## Guardrail so that not overfit to noise

1. Baseline combined bergulir 12 week. Baseline is calculated from total
   event and total sample during 12 week, not from flat-flat
   mingguan.
2. Week quiet not is calculated. Week with n below 25% from
   flat-flat mingguan not enter baseline, and threshold week previous
   used again.
3. Week that not healthy dikeluarkan. This mencakup week with
   freeze, rollback, change version judge, or change model. Datanya is given bendera and dikeluarkan from baseline until two week after event that.
4. Floor p0. p0 = max(p0_estimate, 1/n_baseline). With so, baseline
   that kebetulan zero event not make threshold shrinking to zero.
   Pagar hard above also membatasi.
5. Histeresis. Threshold only change if candidate new different more
   from 10% from threshold currently during two week berturut-turut.
6. Holdout never used for mengkalibrasi threshold. Source
   datanya only production, canary, and set tuning.
7. Every change threshold recorded. Its content: date, metric, threshold old
   and new, p0, n, week that dikeluarkan, and who that approve.
   Report mingguan monitor displaying all change threshold.
