# Model cost validation (round 6 Q10 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet is calibrated to tarif Kiro that actually. Opus not tahu
tarif credit system this — model this using token and weight; content tarif
actually to rumus following:

```
credit = Σ_call (tokens_in × tarif_in + tokens_out × tarif_out)
```

## Assumption example (ganti with median from runs.jsonl after two week proceed)

- Packet P = 30k token, prompt remain T = 6k, output call 1 O = 3k.
- Call 2: 13k input, 1,5k output. Verification and arbitrase: each
  4k input, 0,5k output.
- Ratio tarif output toward input 5:1 (general in many penyedia — check tarif
  You).
- Unit "U" = 1k token equivalent input. One call 1 = 36 + 3×5 = 51 U.

## Cost per configuration

| Configuration | Rincian | U | Relative |
|---|---|---|---|
| N=1 | 1 call 1 | 51 | 1.0× |
| N=1 then eskalasi to N=3 | 3 × 51, plus flat-flat 1 verification (6.5) | ~160 | 3.1× |
| N=3 | 153, plus flat-flat 1.5 verification (~10) | ~163 | 3.2× |
| N=3 + call 2 | 163 + 20,5 | ~184 | 3.6× |
| N=3 + call 2 + arbitrase | 184, plus flat-flat 2 arbitrase (13) | ~197 | 3.9× |
| Conflict berstakes high, per conflict | Call short with sequence dibalik | +~10 | - |

Prompt caching for section [0]–[3] can lower cost input if
penyedia mendukungnya. Pengacakan sequence only occur inside packet, become
prefiks that same remain can in-cache.

## Example load mingguan

Assumption: 20 validation rutin per day, 1 release per week, canary 1 per 10
validation, pool canary mingguan 20 canary with N=1, 1 run calibration CI per
week with 100 case × N=3.

| Component | U per week |
|---|---|
| Rutin, before meta-policy (70% N=1, 20% eskalasi, 10% critical_paths with N=3): 140 × (0.7×51 + 0.2×160 + 0.1×163) | ~11.500 |
| Canary inline (14 per week, partial large N=1) | ~900 |
| Pool canary mingguan (20 × 51) | ~1.000 |
| Release (1 × 197) | ~200 |
| Calibration CI full (100 × 163) | ~16.300 |

**Calibration is component terbesar.** For menekannya: use cache result PR
with key kombinasi hash; for draft PR run subset "smoke" ~30 case
that mencakup every class critical; set full only when merge and at run
mingguan.

## When fall to N=1

Its threshold equal to meta-policy (Q2 round 5). If m = 0, f ≤ 2%, and
b + c < 3 at ≥100 case, N=3 only used for rule 2, whereas
rule 3 and 4 fall to N=1 with eskalasi. With example load above,
10% validation critical_paths fall from ~163 U to flat-flat ~70 U (N=1
is added chance eskalasi) — penghematan ~1.300 U per week, approximately 4%
from total. Penghematan from meta-policy this Small dibanding penghematan from
arranging cost calibration.

## Guardrail budget (config/budget.yaml)

E.g.. harian: X, mingguan: Y, cadangan_critical: 20%.

| Condition | Tindakan |
|---|---|
| 80% kuota harian terpakai | Warning. Calibration smoke for draft PR is postponed to day next. |
| 100% kuota outside backup | Validation rutin new enter status DITUNDA_ANGGARAN (exit 4) and antre to periode next. Validation NOT is lowered from N=3 to N=1 for menghemat cost. |
| Backup critical | Only for release, canary positive, run repeat N=3 for confirmation escape, and validation repeat consequence freeze or rollback. |
| Backup exhausted | All validation stop, except confirmation escape canary. Send notifikasi to human. |
| Per validation: packet > limit token (e.g.. 120k) | Packet dipecah per group CHG. If cannot dipecah, exit 3 without verdict, stage `packet-too-large` (T-53, v1.4 fix4) — NOT verdict UNCLEAR (exit 2 only for verdict UNCLEAR: verdict exists, evidence not enough). Packet must not cut silent-silent; pengemasan repeat by human (page Yes). |
| Per validation: experiment repeat | Maksimal one repetition per call, like in Q5. No loop repeat without limit. |

**Prinsip guardrail budget:** kehabisan budget only may DELAYING
validation, must not melonggarkannya. No path in which its less
credit produce VALID. Report mingguan monitor (Q2) menambahkan
pengeluaran per stage from runs.jsonl, so that visible stage which that
most expensive.
