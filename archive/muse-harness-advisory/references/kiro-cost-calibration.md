# Calibration model cost to credit Kiro (round 7 Q8 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet is measured. Melengkapi
`references/validation-cost-model.md` (model cost in unit U and
guardrail budget config/budget.yaml): file this measuring mapping
token → credit Kiro that actually, because Opus not finding rumus
resmi credit per token. After calibration, ratio c/b result ukur
MENGGANTIKAN assumption weight output 5:1 in model cost, and definition U
become U = tokens_in + (c/b)·tokens_out.

## That known from documentation Kiro

- Credit cut in a way fraction with kenaikan 0.01, and its large
  depend at kompleksitas prompt (source: kiro.dev blog).
- Model that different cut credit with rate different (source:
  kiro.dev docs).
- Not found rumus resmi credit per token. Therefore, its mapping
  must is measured.

## Problem main measurement

Credit in footer is cost entire giliran agent, not only prompt
judge. Cost that mencakup system prompt Kiro, entire history percakapan
in session this, and all tool call. runs.jsonl only noting token prompt
judge. In session long, history percakapan can far more large
than prompt judge that itself, so that korelasi directly between
credit footer and token judge will weak.

## Procedure calibration

1. Condition terkendali.
   - Every measurement using session new.
   - One message, contains prompt judge as is, is added instruction
     "do not using tool".
   - Model that same, recorded in every line.
   - Record credit from footer in a way manual to cost_calib.csv with
     column ts, model, tokens_in, tokens_out, credit, session_new,
     tool_calls.
   - Token is calculated with tokenizer that equal to that used
     runs.jsonl.
2. Design sample. 5 size input (5k, 15k, 30k, 60k, 100k token) ×
   2 size output (short ±1k, long ±4k) × 3 repetition = 30 sample per
   model. Its cost itself approximately beberapa tens credit, become sisihkan
   50 credit.
3. Model regression. credit = a + b·tokens_in + c·tokens_out, per model,
   diestimasi with least squares.
   - a is overhead remain, approximately system prompt Kiro.
   - Ratio c/b replace assumption weight output 5:1 in unit U.
     Definisikan repeat U = tokens_in + (c/b)·tokens_out.
   - Credit per U = b.
4. Model can is believed if third requirement terpenuhi:
   - R² ≥ 0.9,
   - median error relative residual ≤ 10%,
   - split-half stable: koefisien b and c from two separuh data different
     most many 15%.
   If requirement fail, possibility large its cost not linear toward
   token. Tambahkan 30 sample again and coba model per group size.
5. Correction for session real. If judge run as giliran in
   session that already long, tambahkan prediktor tokens_history or count
   giliran previous. Recommendation: run every call judge in
   session new. Model cost become more accurate, and its cost itself more low.

## Detection drift at mapping

- Every call judge noting kredit_prediction and kredit_aktual.
- Pantau median ratio aktual/prediction on 20 call last.
- Outside range [0.85; 1.15] during two window berturut-turut: refit
  model.
- Change suddenly more than 25% at one day: check change model,
  price, or pengali in yard price Kiro.
- Refit rutin is performed every month with 10 sample new.

## Guardrail budget (remainder ~2.860 credit bonus, target training 1.000 credit)

[CATATAN: number below is calculated Opus toward ~2.860 credit bonus at
when answer written. Saldo live different (bonus 2.866,8 at 29 Nov 08:51
WIB) — check saldo live in yard account before planning schedule.]

- Limit hard training: 1.000 credit, recorded in config/budget.yaml
  with field training_total: 1000.
- Backup that not touched: minimal 1.000 credit for operation and
  validation real. Remainder around 860 credit become penyangga.
- Check in account whether credit bonus have date expired. [Opus: "I
  not tahu kebijakannya for account You — check before planning
  schedule."]
- Limit harian = 1.000 / count day training. For 10 day training:
  - Soft 80 credit per day: smoke and tuning is postponed to day next.
  - Hard 100 credit per day: all call training stop.
- Limit per call: reject call that kredit_prediction-nya more than
  15 credit until its package dipecah.

## Alokasi early 1.000 credit

| Pos | Porsi |
|---|---|
| Calibration model cost | 5% |
| Run set calibration | 50% |
| Construction canary and test leak (utamakan diskriminator metadata that cheap; diskriminator LLM limited 120 call) | 15% |
| Iteration prompt | 15% |
| Backup inside training | 15% |

## Check kelayakan after step 3

Count proyeksi cost plan full. As gambaran: if one call 1 (51 U) ternyata berbiaya 3 credit, one run calibration full with N=3 (around 300 call) already memakan around 900 credit. If proyeksi exceed budget, kurangi explicitly and record pengurangannya in CHANGELOG. Its choice: calibration full with N=1, is added N=3 only for case critical, and smoke more often and set full more rarely. Do not biarkan budget
exhausted in middle run.
