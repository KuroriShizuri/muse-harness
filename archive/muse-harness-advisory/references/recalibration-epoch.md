# Runbook transition epoch + calibration repeat (recalibration epoch)

`scripts/recalibration_epoch.py` (stdlib Python 3.10+): runbook
terprogram when model/rubric berganti epoch, on bank anchor
berpasangan old-vs-new. Self-test: **71 inspection**
(`python3 scripts/recalibration_epoch.py --self-test`),
registered in `SCRIPTS_SELF_TEST` `scripts/ci_calibration.py`.
Melengkapi `references/drift-recalibration.md` (threshold statistik
berkala) and parameter CUSUM `scripts/monitor.py`.

## Gate transition (all must pass)

1. **Bank anchor** n >= 30, `anchor_id_hash` unique, slice must
   `code/test/data/document/security` its all present (`other`
   optional); slice n < 10 berverdict `TIDAK_CUKUP_DATA` and
   block.
2. **Kuantil conformal new** q = score nonconformity to-
   `ceil((n+1)(1-alpha))` smallest (alpha in (0, 0.5], default
   0.10). Rank > n mean q not until: transition diblokir,
   not using score maximum silent-silent.
3. **Abstain vs SLA**: rate abstain model new in +-3 point
   percent from target SLA (edge exact 3 pp pass).
4. **Bridge Pareto per slice**: bootstrap berpasangan
   deterministic ber-seed (B=2000, CI persentil 95%) on difference
   quality new-old; each slice must limit below CI >=
   -margin (default 0.02, cap hard margin <= 0.05 — margin
   payload 0.5 rejected class input, not pass slice
   that backward -0.15). Kenaikan aggregate not buy
   kemunduran one slice.
5. **Reset CUSUM**: baseline p0 / p1 new, slack LLR mirror
   monitor (h=4), state S=0, latch lepas — only valid with
   `by` + `reason` not-empty; reset bare rejected.
6. **Event + ramp**: report `MODEL_EPOCH_TRANSITION`, then ramp
   cutover 10/50/100; each stage digerbang escape rate, abstain
   SLA, and alarm CUSUM. Stage fail = rollback to percent
   previous (10 -> 0) and ramp stop. Bucket ramp from hash
   id bersifat monoton (10% subset 50% subset 100%).

Decision only `TRANSISI_DIIZINKAN` if all gate pass;
besides that `TRANSISI_DIBLOKIR` with list `blockers`.

## Simulation synthetic

`simulate --seed N` membangkitkan bank anchor synthetic
deterministic and run runbook that same. Every output
labeled `data_kind: synthetic_simulation` + label
"Simulation SINTETIS" — not data production and not evidence
quality model which also. Target SLA simulation remain 0.10, not
is lowered from data simulation itself. Anchor synthetic
berpenanda prefiks specific; payload synthetic that dicuci through
path `provided_records`/`run` rejected (marker anchor, label
epoch synthetic/simulation, or by/reason reset simulation),
including after label epoch/cusum replaced. `degrade_slice`
must enum slice must — typo rejected, not simulation healthy
silent-silent.

## Caveat honest

- Jaminan conformal mensyaratkan exchangeability bank anchor
  with case production; bank that stale/selected violating that
  silent-silent. q is threshold nonconformity, not jaminan rate
  escape.
- Target SLA, margin, and metric stage ramp is input
  caller: runbook menggerbang number that given, not
  prove number that is measured honest. Target/margin must
  registered before see result (pre-registered), metric stage
  must coming from monitor, not ketikan hand.
- Bootstrap persentil at n slice small rough; `TIDAK_CUKUP_DATA`
  and margin is pagar, not pengganti bank that more large.
- Reset CUSUM delete latch alarm old in a way valid only
  together adjudication epoch old; runbook noting by/reason,
  not judge its adequacy.

- Anti-cuci synthetic arrest marker anchor + label; penyerang
  that meng-hash repeat all `anchor_id_hash` and replace
  all label make data not terbedakan from data real —
  runbook cannot prove origin-usul record, only
  reject label/marker synthetic that still melekat. Payload
  real that by/its reason mention "simulation" follow rejected
  (fail-closed; ganti redaksi reason).
- Integer giant in field number which also (margin/alpha/
  quality/seed/bootstrap) is error input tidy exit 2,
  not `OverflowError`/traceback. Seed exact in edge
  `MAX_SEED_ABS` valid in all door (derived per-slice
  in-wrap deterministic, not pass cap); `pct` ramp
  must int exactly (`10.0`/`"10"` rejected).
