# Pattern green false (false-green patterns) — §17.2

Distillation Q2 round 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
preflight already [EXISTS] (memastikan no file that skipped,
command fail, or condition that not dieksekusi); canary negative
already [EXISTS] (v1.4 fix5) and must in each suite; `tree_sha` already [EXISTS]
and direkam in `build_sha`; `preflight.py --battery` (contract log +
schema suite): [Recommendation] Opus that now implemented.

## Problem (K-2): "green" from battery not prove what-what

Evidence (introspeksi 29 Nov 2026):

- Battery 29 Nov midday: 9/9 "green" 44,9x on fix1 that
  `git status`-nya not change — but no that prove
  battery correct-correct run in tree that. Can become runner
  mengeksekusi file from branch other, or log from run old.
- Battery 25 Nov: 2 from 6 battery "green" even though never
  run — battery fail is opened (file not found) so that
  runner menerjemahkan "no output" as "its all
  succeed". Impact: claim "all battery green" menutupi two run that
  never exists.

## Definition (Opus Q2(a))

One claim "all battery green" only mean: all suite recorded
`pass=true` for `tree_sha` that same and in accordance with input that
is requested. Claim that not mean: change repairing any, or
all case relevan is tested. Claim "battery that relevan green" mean
map CHG → test relevan already checked complete.

## Pattern-pattern green false (Q2(b), verbatim maknanya)

1. runner not dieksekusi — file not found, error written to
   /dev/null, path wrong;
2. command succeed without run any — `python3
   run_judge.py --self-test` that run from directory other,
   so that `--self-test` finding module that different, or script that
   fail diimpor so that pytest arrest 0 test (case battery
   v14-TP/SL: scipy system broken → ImportError → pytest arrest 0
   test, remain "green");
3. result from tree that wrong — `git stash`, `git reset --hard`,
   or pindah branch; can occur in one session if runner
   beralih context;
4. result from time that wrong — log from yesterday, before change,
   or from branch other;
5. test that in-skip not counted — "9/9 green" on subset, not
   on keseluruhan, without exists that check whether entire suite
   already run;
6. test passive — inspection that only check "no error"
   without input that is designed for fail;
7. script change in middle way — `importlib.reload` or file
   that ditimpa after test;
8. no evidence that can is tested repeat — only "green" without
   `tree_sha` or without log output;
9. output that not verified — runner report result without
   prove result that originate from command that is requested.

## Contract log (Q2(c), [Recommendation] → implemented)

Every suite in `battery.yaml` must follow schema:

```yaml
- name: selftest-scripts
  cmd: "cd {tree} && python3 scripts/run_judge.py --self-test"
  tree_arg: required
  expected_min: 257
  summary_regex: "OK \\(run_judge: (?P<RAN>\\d+) inspection"
  skip_allowlist:
  negative:
    - fix1
  invariant:
    - "no file that change: git status clean"
    - "no bare word terlarang in skill + reference"
  total_manifest: 257
```

- `summary_regex`: regex with group named RAN/SKIP/PASS, or 3 group
  positional sequentially, or RAN only (exact 1 group — SKIP=0, PASS=RAN;
  N-D-1 fix2: only for line summary that indeed carry one
  number, e.g.. line real `self-test: OK (run_judge: 257 inspection`
  from `run_judge --self-test` — example above using form this
  because line that not have number SKIP/PASS; suite that runner-nya
  can me-skip MUST using form 3 group, because RAN-only
  hide skip).
- `expected_min`: total inspection minimum that must recorded.
- `skip_allowlist`: list test that may in-skip; SKIP outside list
  → HP-1, `preflight` fail.
- `negative`: List Name canary negative (M-5 fix1; string single
  accepted as 1 name); each name must recorded in log as
  `CANARY_NEGATIF=<name> Result=FAIL` (fail-closed if LOLOS or
  not recorded — HP-2 if log not have GATE, HP-6 if RAN
  not same total_manifest).
- `invariant`: list invariant that is verified on tree.
- `cmd` example above can run as is after `{tree}`
  replaced path tree: `run_judge.py` not have flag `--tree`
  (D-9 fix4 — example old `--self-test --tree {tree}` always fail
  argument not known), become tree dibawa through `cd {tree}`.
- `tree_arg`: must `"required"` (C-10 fix1 — value other → fail
  schema). `tree_arg` is marker ("tree must dibawa as
  argument"), not name flag — flag-nya exists in `cmd` as `{tree}`
  (example document early write `--tree` in here; diselaraskan to
  `required` so that example that itself pass schema); `cmd` must
  load `{tree}` (HP-3 if not).
- `expected_min` / `total_manifest`: must int (C-10 fix1 — null →
  message schema, not TypeError).
- `total_manifest`: count total inspection that is hoped.

Every suite also must noting:

- `TREE_SHA=<sha>` in log (tree SHA when run);
- line that match with `summary_regex` (with group named
  RAN/SKIP/PASS, or RAN only — see above);
- `GATE=<name> LOLOS=<0/1>` (if no → HP-2);
- `CANARY_NEGATIF=<name> Result=FAIL` (or LOLOS, that menandakan
  violation);
- `SKIP_ALASAN=<list>` if SKIP>0.

Implementation: `scripts/preflight.py --battery battery.yaml
--battery-log log.txt --tree-sha <sha>` (`check_battery`).
Its contract checked mechanical: RAN < expected_min → HP-1; SKIP outside
allowlist → HP-1; log without GATE → HP-2; TREE_SHA different → HP-3; cmd
without `{tree}` → HP-3; regex mismatch → HP-4; invariant empty →
HP-5; RAN ≠ total_manifest → HP-6; canary LOLOS or not recorded →
violation.

Adaptasi that is decided when implementation: `yaml_lite` NOT
mendukung flow collection `[]` — list empty in battery.yaml written
as key without value (null), not `[]` like example Opus; and
`negative` written as list block (M-7 fix1 — example above
using form that supported `yaml_lite`, and `preflight.py
--self-test` load example document that through `yaml_lite.load`).

## Canary negative (v1.4 fix5, [EXISTS])

Every suite must have canary that deliberately is designed fail if
runner not correct-correct mengeksekusi. If canary pass, mean
runner not way and entire suite rejected. Example: `fix1` in
`battery.yaml` above. Prinsip: evidence negative more strong from evidence
positive — "fail when must fail" more meyakinkan than "green
when must green".

## Self-test

- `preflight.py --self-test`: vector happy path + HP-1 (RAN <
  expected_min; SKIP outside allowlist) + HP-2 (without GATE) + HP-3
  (TREE_SHA different; cmd without `{tree}`) + HP-4 (regex not match) + HP-5
  (invariant empty) + HP-6 (RAN ≠ total_manifest) + canary LOLOS /
  canary not recorded + schema without `negative` + group named
  + `check_battery` on example `battery.yaml` in document this as is
  (N-D-1 fix2: ok=True with log that memenuhi contract other).
- `diff_test.py`: preflight ~53–117x, build-packet ~46–143x,
  score-calibration ~11–22x (speed relative toward harness Rust;
  not claim "green"). Ratio VARYING MENURUT BEBAN Machine —
  measurement reviewer two times (77,0x/82,6x/16,3x and 77,4x/82,8x/
  15,6x), measurement distillation (117,4x/142,7x/21,8x), and measurement
  fix1 in machine berbeban (52,9x/45,5x/10,9x) different far; that
  is judged is 0 different parity, not number rasionya.
