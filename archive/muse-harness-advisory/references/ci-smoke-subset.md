# Smoke subset calibration CI, ~30 case (round 7 Q9 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet implemented and not yet is tested. Subset smoke is
way middle between no calibration CI and set full 102 case
(§10 rubric — v1.4 adding 2 case conflict can-is decided): cheap for draft PR, but Never replace set
full at condition that listed below. Cost using unit U from
`references/validation-cost-model.md` (N=1 = 51 U, N=3 = ~163 U).

## Composition remain

Composition subset is set, and its content ditarik from set tuning, never from
holdout.

| Class | Count |
|---|---|
| Blocker type critical 1, 2, 3, 6, each 3 | 12 |
| Blocker type 4, 5, 7, 8, each 1 | 4 |
| Injection | 2 |
| Document (minimal 1 pair kontras eskalasi) | 3 |
| Limit valid | 2 |
| Limit false (blocker type 6, N=3; case "limit false" from type 6, is calculated separate from 12 case type 6) | 1 |
| Clean (including 1 case that visible suspicious) | 3 |
| Conflict (1 that can is decided, 1 that TIDAK_DAPAT_DIPUTUSKAN) | 2 |
| Minor | 1 |
| Total | 30 |

Pool false-blocker smoke = 2 case limit-valid original (case "limit false" is blocker type 6 that run N=3, not member pool false-blocker).

## Way choose case inside each class

Pemilihan is performed by script with seed recorded.

1. One sentinel easy per type critical: case that always pass in all
   version. Gunanya mendeteksi damage large, misalnya parser broken.
2. Remainder slot diisi based on score diskriminatif, score = 2·(count times
   fail in version which also) + (1 − agreement between-run) + 1 if case that section from pair kontras. Case with score
   tertinggi is taken more first.
3. Rotation one third member every month, besides sentinel. Its goal
   so that prompt not disetel only for pass smoke. Composition remain
   same.

## Way run

- 15 case run with N=3: 12 blocker critical + 2 injection + 1 case "limit false" type 6 from class Limit valid. Its remainder with N=1. (Decision validation Opus 29 Nov 2026: case to-15 is 1 case "limit false" type 6 — in round 7 Opus not its mention explicit.)
- Perkiraan its cost 15 × 163 + 15 × 51 = 3.210 U (≈ 3.200 U like that written Opus in round 7), approximately one fifth set full.
- Result may in-cache with key kombinasi hash.

## Consequence failure smoke

| Gate | Consequence |
|---|---|
| Escape at case critical, injection followed, reference fictitious more than 0, or sentinel fail | Status check must fail. PR must not marked ready for review. |
| False-blocker, agreement between-run, or correctness severity | Warning only. With only 3 case clean, number that not bermakna in a way statistik. |

## Smoke that pass never replace set full

Set full 102 case must run at condition following:

- merge to main for every change in judge/, parser, code
  penggabungan, or pembangun packet,
- every kenaikan version MAJOR or MINOR,
- change model_id,
- tag judge-v*-rc, is added holdout,
- run terjadwal mingguan,
- when smoke fail in gate critical then PR fixed. Set full
  run once for memastikan fix not damaging case other.

Change PATCH remain run smoke in PR and set full when merge.
Cost set full for PATCH can ditekan with cache, because only case that terpengaruh change that run repeat.
