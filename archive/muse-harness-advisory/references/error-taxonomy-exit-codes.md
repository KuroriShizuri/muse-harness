# Taksonomi error and kebijakan retry: exit 3 vs exit 2 (round 7 Q3 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet implemented and not yet is tested — EXCEPT pembedaan
exit 2 vs exit 3, that implemented in `run_judge.py` v1.4 (T-20).
Rule this MEMPERHALUS penetapan exit 2 vs exit 3. Pembedaan this finishing one inkonsistensi from round previous: in round 4 Q3, output call 2 that not valid two times produce UNCLEAR; in round 6 Q5, condition that same produce exit 3. Opus (round 7 Q3) merekomendasikan exit 3 for all case output not valid, because failure that not giving informasi any about packet — and text round 4 fixed so that consistent (see §12.1 rubric, pseudocode validation release).

## Pembedaan base

- **Exit 2** mean verdict is produced, but evidence not enough for
  decide, so that its case diteruskan to human as question
  about content.
- **Exit 3** mean no verdict that is produced, so that that
  bermasalah is its system.

### Mapping run_judge.py (v1.4, T-20 — implemented)

Exit 2 Only for verdict UNCLEAR (verdict exists, evidence not enough).
Exit 3 for all Without VERDICT — sub-artinya is distinguished through field
`stage` in summary (not through exit code), and every path exit 3
Also print `stage=<stage>` to stderr (T-54, v1.4 fix4) so that CI
enough read stderr:
- `waiting-verdict` / `waiting-verification-targeted`: jeda that can
  is continued (preflight pass, packet built, waiting file judge).
- `preflight-must` / `packet-different`: rejection configuration (C-Config)
  — runner reject proceed: `--preflight` not given in mode release
  (`stage=preflight-must`), or packet in `--packet-out` different without
  `--reuse-packet` (`stage=packet-different`). Exit 3 `stage=preflight-must` /
  `stage=packet-different`; runner stop before run any recorded,
  so that invocation this not write line log.
- `packet-too-large` (design, T-53, v1.4 fix4): packet exceed limit
  token and cannot dipecah — exit 3, without verdict; pengemasan
  repeat by human (see table class error). Not yet exists path code
  that its produce; if inspection size packet added,
  MUST using stage this (not `packet-different`, that artinya content
  --packet-out different).
- Usage error argparse (F-V14-3, v1.4 fix1; T-43, v1.4 fix2): flag not
  known, argument missing/conflict, choice not valid — exit 3,
  without verdict, And print `stage=usage` to
  stderr (marker machine — argparse default exit 2 will wrong read CI
  as verdict UNCLEAR). Handler not write line log; line run that already recorded before error NOT in-rollback — exit 3 stage=usage mean entire invocation not valid, including line that already exists.
- Failure backend (timeout command external): exit 3 + line log
  kind `backend-fail` (verdict None) — not run judge, monitor
  its exclude from rate (T-13). File input that missing NOT
  backend-fail — that C-Config: exit 3 + `stage=config`
  to stderr (T-50, v1.4 fix2). Handler not write line log; line run that already recorded before error NOT in-rollback — exit 3 stage=config mean entire invocation not valid, including line that already exists.
  ValueError/RuntimeError (configuration/usage): exit 3 + `stage=config` to stderr. Handler not write line log; line run that already recorded before error NOT in-rollback — exit 3 stage=config mean entire invocation not valid, including line that already exists.
- Bug harness (B-HARNESS, T-83, v1.4 fix19): exception not terduga in
  code harness (e.g.. KeyError) — exit 3, without verdict, traceback complete to stderr + `stage=harness-bug`. Handler not write line log; line run that already recorded before exception NOT in-rollback — exit 3 stage=harness-bug mean entire invocation not valid, including line that already exists. Not
  C-Config (not error usage) and not verdict TIDAK VALID
  (exit 1 already mean verdict) — stage separate so that CI
  its distinguishing without read log.

**Rule retry for exit 3 (T-43, v1.4 fix2): CI Must not repeating
exit 3 without read stage.** Stage `waiting-*` (jeda that can
is continued) may is repeated after file judge available; stage
`usage` / `config` / `preflight-must` / `packet-different` /
`packet-too-large` / `backend-fail` / `harness-bug` Must not is repeated automatic — perbaiki first its cause
(typo flag, file missing, configuration, packet, bug harness), then run repeat
once in a way manual. Repeating exit 3 without read stage berisiko
loop its during at typo flag: usage error always exit 3, always without
verdict — Handler not write line log; line run that already recorded before error NOT in-rollback — exit 3 stage=usage mean entire invocation not valid, including line that already exists. No that change in repetition next.

## Table class error

| Class | Example | Retry in call | Retry level job | Page human |
|---|---|---|---|---|
| T-TRANSIEN | HTTP 429, 5xx, connection putus, timeout network, SQLite database is locked | Backoff eksponensial with jitter ±20%: 2 second, 8 second, 30 second, 2 minute, 10 minute (5 experiment). Hormati header Retry-After if exists. | Job dikembalikan to antrean with jeda 30 minute, maksimal 3 times | After retry job exhausted, or circuit open more than 30 minute |
| T-TIMEOUT-GEN | Generasi model pass limit time | 1 repetition. If fail again, perlakukan as T-TRANSIEN | Equal to above | Equal to above |
| M-OUTPUT | JSON broken, schema not valid, mayoritas reference fictitious | 1 repetition with seed different, matching design | 1 times, after 15 minute | If fingerprint that same appear in 3 job different in 1 hour, therefore mark prompt or model bermasalah, not content packet |
| C-Config | 401 or 403, model not found (404), hash manifest mismatch, rubric or template missing, plugin fail diimpor, version schema DB mismatch | Not is repeated | Not is repeated. Circuit directly open | Directly |
| B-HARNESS | Exception in code harness | Not is repeated | 1 times | If fingerprint that same appear in 2 packet different, or 1 times in validation release |
| P-Packet | Packet exceed limit token and cannot dipecah | Not valid | Not valid | Yes (directly — packet must dikemas repeat by human). This exit 3, stage `packet-too-large` (T-53, v1.4 fix4) — stage design separate, NOT `packet-different` (stage that artinya content --packet-out different, T-02); NOT exit 2; exit 2 only for verdict UNCLEAR (verdict exists, evidence not enough). Reason page Yes (not Not like round 6): in round 6 packet this exit 2 (UNCLEAR) so that until to human through path eskalasi verdict without page; in v1.4 (T-20) packet too large NOT produce verdict (exit 3) so that no that until to human except in-page — and pengemasan repeat indeed need human. |
| A-Budget | Kuota budget exhausted | Not valid | Is postponed to periode next | Only if backup critical exhausted. Exit 4 (design — code currently only using 0–3; see run-judge-composition.md) |

Failure plugin preflight remain follow rule round 6 (plugin critical
produce exit 2), except plugin fail diimpor, that enter C-Config.

## Distinguishing temporary from persisten

1. Based on class. C-Config always persisten.
2. Fingerprint. fingerprint = sha1(class + type exception + frame teratas
   + code HTTP). Failure temporary berkorelasi with time, and appear
   in many job different at when that same then missing. Failure
   persisten berkorelasi with content or configuration: fingerprint that
   same appear again every times job or configuration tertentu run,
   including after jeda.
3. Health probe. After 3 failure berturut-turut, send call
   minimal with prompt small that already known its answer.
   - Probe fail: its problem in penyedia (temporary).
   - Probe succeed but job remain fail: its problem in content job or
     configuration (persisten).

## Circuit breaker

- Open if exists 5 failure T-* in 10 minute, 3 probe fail, or
  1 event C-Config.
- During open, job waiting in ANTRE with next_attempt_ts and not
  run.
- Probe is sent every 5 minute. If one probe succeed, circuit enter
  state half-open and one job run. If job that succeed,
  circuit closed.

## Column and idempotency

Column additional in validations: attempt, next_attempt_ts, error_class,
error_fingerprint. Every experiment write event in runs.jsonl with
attempt that increase. job_id remain same, so that retry bersifat
idempoten.

## Page directly without waiting

Exit 3 at validation release, at run repeat N=3 for confirmation escape
canary, or at validation repeat consequence freeze/rollback.
