# Drill chaos gate merge (chaos drills)

`scripts/chaos_drills.py` (stdlib Python 3.10+, without network):
suite drill local deterministic that prove gate merge
fail with safe when upstream, manifest, head, or worker
broken. Self-test: **57 inspection** including 12 drill
(`python3 scripts/chaos_drills.py --self-test`), registered in
`SCRIPTS_SELF_TEST` `scripts/ci_calibration.py`. Report drill
JSON: `python3 scripts/chaos_drills.py run [--out laporan.json]`.

## Drill and jaminan

| Chaos | Behavior that is proven |
|---|---|
| Upstream 503 terus | Maksimal 3 experiment total, backoff deterministic 0.5/1.0 dtk, then manifest `DEGRADED_OUTAGE` bertanda hand HMAC; gate remain BLOCK (degraded not PASS) |
| Upstream 429 + `Retry-After` giant | Budget time total win: backoff that melampaui remainder budget not dijalani, no sleep 3600 dtk |
| Upstream recover in experiment to-3 | PASS valid, gate PASS |
| Upstream 4xx non-retry (403) | Stop instantly: `BLOCKER`, 1 experiment |
| Badai retry 50 caller | Cap together membatasi total experiment upstream (drill: 10); caller after cap exhausted not touch upstream |
| Manifest broken (12 variant: truncated, key duplicate, `NaN`, field selundupan, type wrong, kegedean) | Always BLOCK, never PASS |
| Tamper 1 byte / status replaced PASS / key wrong | BLOCK (HMAC + `manifest_id` bound content) |
| Balapan `head_sha` stale | Manifest PASS valid for head old rejected `head_sha_stale` |
| Replay manifest old / `created_at` masa depan | BLOCK; edge umur exactly limit still PASS (no mode without limit umur) |
| Worker timeout (sleep 30 dtk, limit 0.3 dtk) | `REVIEW_RUNNER_ABORTED`, group process dibunuh + in-reap ber-deadline (wait + close pipe, not `communicate()` without limit), done far below 5 dtk — not hang |
| Cucu worker `setsid` lepas group + hold pipe (parent sleep / parent directly exit) | Reap not waiting EOF cucu: `REVIEW_RUNNER_ABORTED` < 2.5 dtk although cucu sleep 3 dtk |
| Worker PASS false (JSON plain `{"status":"PASS"}`, PASS bare, key JSON duplicate BLOCKER→PASS, field selundupan, without key/head/now, head stale, key wrong, manifest stale) | All `BLOCKER`; PASS only from manifest bertanda hand valid that pass `evaluate_gate` full (parse strict field exactly + HMAC + head + fresh) |
| Argument worker broken (`None`/int/string/`[123]`/NUL) | `REVIEW_RUNNER_ABORTED` tidy, not `TypeError` |
| Worker terbunuh SIGKILL | `REVIEW_RUNNER_ABORTED` with returncode signal |
| Configuration caller above cap (`timeout_seconds` > 3600, `StormCap` > 10.000) / clock-sleeper suntikan broken (not callable, explode, NaN/inf/bool, clock backward) | `DrillError` tidy class input; edge cap exactly (3600 / 10.000) valid |
| Worker output garbage / crash | `BLOCKER`, not PASS tebakan; status non-PASS from manifest bertanda hand valid diteruskan as is |

Signature using pattern `review_gate` (HMAC-SHA256 on JSON
canonical without `signature`) if module that can diimpor, besides
that implementation independent identical. Status also must consistent
with evidence experiment: PASS without upstream 2xx rejected although
bertanda hand valid.

## Caveat honest

- Manifest drill **not** manifest review production and key
  drill default known public in code; gate production remain
  `review_gate.py verify` with key secret layanan reviewer.
  Drill prove behavior fail-closed, not independensi
  review.
- Budget time membatasi retry + backoff, not durasi one
  call upstream that menggantung; gantungan ditangani limit
  worker (`run_worker`) or timeout client upstream caller.
- Cap badai bersifat per-process (thread-safe inside process);
  cap cross machine need pembatas together in infrastruktur.
- Worker is subprocess local trusted; output limited
  cap size after process done, become worker evil that
  membanjiri stdout remain can using memory during timeout-nya.
