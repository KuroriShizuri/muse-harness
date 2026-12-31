# Manifest turn-outcome explicit

Diadopsi 2026-12-12 from pattern harness agent populer (turn outcome
structured): every turn/run eksperimen judge end with
manifest machine `turn-outcome/1`, not narasi free. This pattern
termurah with value tertinggi: failure silent (file missing,
hash change, kiriman not until, successful claimed even though
coverage less) become caught mechanical.

## Field must

| Field | Arti |
|---|---|
| `success` | bool explicit; not guessed from text |
| `stop_reason` | enum: `done`, `fail-test`, `fail-egm`, `fail-battery`, `timeout`, `is cancelled`, `terblokir` |
| `files[]` | `path` + `sha256` + `bytes`, is calculated mechanical |
| `coverage` | `expected` / `delivered` / `missing` / `extra` |
| `delivery_verification` | `method` + `ok` + `checked_at`; evidence until, not sekadar terkirim |

## Rule

- `success=true` only valid if `stop_reason=done`,
  `coverage.missing` empty, and `delivery_verification.ok=true`.
- Failure honest (`success=false` + stop_reason failure)
  is manifest valid; that rejected is structure lying.
- Hash is calculated repeat when verification; file change after
  manifest written = not valid.
- Manifest written per eksperimen in folder its result
  (`manifest-turn-outcome.json`) and is verified before
  report is considered done.

## Tool

`scripts/turn_outcome.py` — `write`, `verification`, `--self-test`
(30 inspection). Registered in `SCRIPTS_SELF_TEST`
`ci_calibration.py` so that battery full its keeping.
