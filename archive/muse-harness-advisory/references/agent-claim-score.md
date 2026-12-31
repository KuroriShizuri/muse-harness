# Score kepercayaan agent (agent claim score) — §17.6

Distillation Q6 round 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
rate verdict judge already [EXISTS] in `monitor.py` (window 30 day,
warning sample small, trend bulanan); `monitor.py --agent` +
`--agent-add` + `--agent-close` (precision + Wilson + gap on
claim verification): [Recommendation] Opus that now implemented
as KERANGKA — threshold IS POSTPONED until exists history claim.

## Problem (K-6): verification parent not have score

Evidence (introspeksi 29 Nov 2026):

- Verification parent 29 Nov finding 3 finding that Opus bantah
  (T-25, T-31, and one again) — but no that noting
  precision verification parent from time to time.
- Without score, no that tahu whether verification parent improve
  or worsen.

## Definition (Q6(a), verbatim maknanya)

One claim verification = one statement "GREEN" or "LOLOS" that
made agent on artifact tertentu, with coverage that dideklarasikan.
Example: "fix4 GREEN (self-test run_judge 257, calibration 102 case,
not content document)". Claim without coverage rejected when written.

Status closure (written by EGM or parent that receive finding,
NOT by agent that make claim):

- `ENDURE` — claim correct when is judged repeat;
- `IS REFUTED` — claim wrong, with type refutation
  (`tree-wrong`, `green-false`, or other);
- `CELAH_CAKUPAN` — finding outside coverage that dideklarasikan
  (not refutation — recorded in metric separate);
- `TIDAK_TERUJI` — claim not yet ever is judged repeat (not enter
  denominator precision).

## Metric (Q6(b))

- precision = ENDURE / (ENDURE + IS REFUTED), on 20 claim closed
  last;
- limit below Wilson 95% on precision that;
- gap = CELAH_CAKUPAN in 20 claim closed last / count
  claim in window 20 that (D-6 fix1 — document early write
  "CELAH_CAKUPAN / claim closed" without window, whereas code
  `monitor.py` calculating `gap_n / len(window)` with window =
  20 claim closed last; that correct is rumusan code this);
- 5 refutation last (with type refutation).

Implementation: `scripts/monitor.py --agent [--claims
runs/agent_claims.jsonl]`, `wilson_lower(k, n)`,
`agent_report()`, `agent_add()`, `agent_close()`. Jejak claim
separate from runs.jsonl: `runs/agent_claims.jsonl`.

## Threshold — IS POSTPONED (Q6(c), verbatim maknanya)

Threshold 0.80 and window 20 claim is point early that not yet
is calibrated — no history claim. Threshold IS POSTPONED until history
claim diisi repeat (manual 29 Nov) and threshold is set from data
that. `agent_report()` calculating + report, but NOT
menegakkan threshold as gate. Warning that reported
(kerangka):

- <10 claim closed → "Data less. Use rule most strict
  (EGM must)."
- limit below Wilson < 0.80 → "Verification parent must not become
  the only base pengiriman to Opus. EGM must more first."
- ≥1 IS REFUTED type tree-wrong/green-false in 10 claim last
  → warning that same.
- gap > 0.5 in 20 claim last → "Blind self-review (Q9)
  must, with lens coverage."

Example Opus (Q6(c)): if precision 0.75 on 20 claim (15 ENDURE,
5 IS REFUTED), limit below Wilson ≈ 0.53 — far below 0.80, become
verification parent must not become the only base pengiriman
to Opus; EGM must more first.

## Self-test

- `monitor.py --self-test` (§17.6): vector Wilson (20/20 → 0,839;
  16/20 → 0,584; 0/10 → 0.0; 0/0 → None) + report (precision 8/10,
  gap 1/11, wilson below < 0.80) + close claim + reject add
  without coverage / id duplicate / status closure wrong.
