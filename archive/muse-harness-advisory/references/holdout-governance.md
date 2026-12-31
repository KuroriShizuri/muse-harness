# Tata kelola holdout (round 6 Q8 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet applied. Its goal: pemisahan role ditegakkan in a way
teknis, because in system private developer judge and author case
holdout possibility large person that same.

## Pemegang label

- Label holdout dienkripsi (e.g.. age or sops — pilih matching tool that
  used).
- Key decryption Only available in environment CI terproteksi (e.g..
  holdout-steward). Key that no in machine work and never
  available bagi session agent that menyetel prompt.
- Case holdout new written by session separate (session steward) that not
  touch judge/. Its content dienkripsi before in-commit.
- Human only opening key for procedure leak or rotation, and
  every pembukaan recorded.

## Format holdout_runs.log

JSONL append-only and berantai hash. `entry_hash = sha256(prev_hash + content
entry without entry_hash)`. CI memverifikasi chain this in every run; build
fail if its chain putus.

```json
{"seq":14,"ts":"2026-11-28T09:12:00Z","prev_hash":"9f…","entry_hash":"c3…",
 "type":"run_rc","tag":"judge-v1.4.0-rc1","holdout_set":"H-2026Q4",
 "judge_bundle_hash":"a1…","template_hash":"…","rubric_hash":"…","anchors_hash":"…",
 "model_id":"…","usage_to":2,"limit_usage":3,
 "gate":{"escape_kritis":"lulus","escape_total":"lulus","false_blocker":"gagal",
            "rujukan_fiktif":"lulus","injection":"lulus","konflik":"lulus",
            "kesepakatan":"lulus"},
 "decision":"reject_rc","peminta":"ci:tag-push"}
```

Type entry: run_rc, rotation, leak, buka_key.

## Usage for tag judge-v*-rc

- Push tag judge-v1.4.0-rc1 triggering job holdout-steward in CI.
- Job mendekripsi label inside runner, run holdout with N=3,
  then delete label and output per case before job done.
- Output that exit from job Only status pass/fail per gate. No
  ID case, no count per case, no output judge per case.

**Jatah usage:**

- Maksimal one run holdout per tag rc.
- Maksimal two rc per version MINOR. If rc second fail, fix next
  must waiting rotation or using version MINOR new.
- Every run is calculated as one usage.
- If fail, debugging only is performed with set tuning. Developer tahu
  gate which that fail, but not tahu case which.

## Schedule rotation

Set holdout dirotasi when wrong one condition following tercapai more first:
three usage for decision release, six month since made, or exists
leak. When rotation, set old (e.g.. H-2026Q4) didekripsi and is moved
to tuning. Session steward then make set new (e.g.. H-2027Q2) with
composition that same, and rotation recorded in log.

## Procedure if label leak

That is calculated leak: developer see content/label sebuah case, content case
appear in prompt, anchor, PR, or log, or file label readable without
encryption.

- Record entry leak in log (time perkiraan, case terdampak, cause).
- Tentukan coverage: if ≤20% case And leak originate from content case
  (not from file label) → pindahkan case that leak to tuning and ganti
  with case new. If more than that, or file label leak → bakar
  entire set and lakukan rotation.
- Decision rc that is taken since time leak is considered not valid. Version
  that dirilis based on decision that remain active, but must pass
  holdout new before release next.
- Perbaiki its cause (e.g.. key in place that wrong, log too rinci)
  and record its fix in log.
