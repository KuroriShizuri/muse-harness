# Composition run_judge.py (round 6 Q5 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet implemented and not yet is tested. Replace alur
run_judge v1.3 (preflight → packet → backend → parse → log) with pipeline
14 stage + exit code 0–4 + event log per stage.

Note sinkronisasi (v1.4 fix2, T-43): document this RANCANGAN — pipeline
14 stage + exit 4 (is postponed because budget) Not yet implemented.
Code that implemented (run_judge.py v1.4) only using exit 0–3:
0 VALID, 1 TIDAK VALID, 2 UNCLEAR (verdict exists, evidence not enough),
3 Without VERDICT (with stage — see
references/error-taxonomy-exit-codes.md § Mapping v1.4). Rejection without
verdict (preflight must, packet different, usage error, file missing) =
exit 3, NOT exit 2. Line "exit 4" in table below is design.

## Exit code

| Code | Arti |
|---|---|
| 0 | VALID |
| 1 | TIDAK VALID, including because preflight fail |
| 2 | UNCLEAR, including VALID that tertahan because freeze |
| 3 | Without VERDICT (with stage): waiting-verdict / waiting-verification-targeted, rejection configuration (preflight-must, packet-different, usage, file missing), or failure backend (backend-fail). Every path exit 3 Also print `stage=<stage>` to stderr (T-54, v1.4 fix4) |
| 4 | Is postponed because budget (Q10) — Design, not yet implemented |

## Format event runs.jsonl (one line per stage)

```json
{"ts":"...","job_id":"...","stage":"...","version":{"template":"...","rubric":"...",
 "anchors":"...","model":"...","preflight":"..."},"input_hash":"...","output_hash":"...",
 "tokens_in":0,"tokens_out":0,"durasi_ms":0,"result":"...","detail":{}}
```

## Sequence operation

| # | Stage | Mechanism | Possibility exit | Detail that recorded |
|---|---|---|---|---|
| 0 | start | Load manifest version, profile, status freeze, check budget | 4 if budget not enough | Type job, freeze_id, remainder budget |
| 1 | preflight | Preflight generic, then plugin (Q6) | 1 if exists observation block. 2 if plugin critical fail. | List observation per plugin, plugin that fail |
| 2 | wake up_package | Pembangun packet: menyuntikkan EV from preflight, menyamarkan label severity pengirim | 3 if fail | Count CHG/EV, size token, seed random |
| 3 | putus_n | Rule runtime Q1 (§12.2) | - | Rule that match, N |
| 4 | call1[i] | Judge with sequence diacak (seed i), then check mechanical. If fail, is repeated once. | 3 if fail two times | Seed, pass schema, reference discarded |
| 5 | eskalasi | Only if N=1: check trigger rule 5. If terpicu, run run 2 and 3. | - | Trigger that terpenuhi |
| 6 | aggregation | Matching key (criterion_id, locus), count dukungan k/3 | - | List finding along with k, perbedaan severity |
| 7 | verification[obs] | For finding blocker 1/3 that pass check reference: call "buktikan or tarik" | - | Result: confirmation, tarik, or ambiguous |
| 8 | conflict_back | Conflict berstakes high run repeat with sequence source dibalik | - | Stable or not stable |
| 9 | call2 | Only for release or when freeze active. Input buta matching Q3 round 4. | 3 if fail two times | Observation that is sent, S2 |
| 10 | merge_s1s2 | Table penggabungan round 4 | - | Pair S1/S2, case that enter arbitrase |
| 11 | arbitrase[obs] | Reasoning X/Y diacak | - | Choice, or TIDAK_DAPAT_DIPUTUSKAN |
| 12 | verdict | Penurunan verdict. When freeze active, VALID changed become UNCLEAR with reason "need approval human". | 0, 1, or 2 | Verdict, blocker, reason UNCLEAR |
| 13 | simpan | Write validations. If job exists in canary_registry, write canary_runs then panggil detect. | - | verdict_path |

```python
def main(job):
    ctx = start(job)                          # exit 4 if budget exhausted (Design — not yet implemented)
    pre = preflight(ctx)                      # generic -> plugin
    if pre.block:      return done(ctx, Verdict.TIDAK_VALID, 1, pre)
    if pre.plugin_critical_fail: return done(ctx, Verdict.UNCLEAR, 2, pre)
    packet = wake up_package(ctx, pre)
    n, rule = putus_n(ctx, packet)           # rule Q1
    runs = [panggil1(packet, seed=s) for s in seeds(n)]
    if n == 1 and trigger_eskalasi(runs[0]):
        runs += [panggil1(packet, seed=s) for s in seeds(2, offset=1)]
    finding = aggregation(runs) if len(runs) == 3 else from_one_run(runs[0])
    finding = [verify_targeted(t, packet) if t.dukungan == 1 and t.blocker else t
              for t in finding]
    conflict = conflict_back(packet, runs)
    if ctx.type == "release" or ctx.freeze_active:
        finding = merge_s1s2(finding, call2(finding, packet), packet)  # + arbitrase
    v, code = turunkan_verdict(finding, conflict, pre, ctx.freeze_active)
    return done(ctx, v, code, finding)
```

Every call LLM, including verification and arbitrase, write tokens_in
and tokens_out. Model cost (Q10) and monitor (Q2) read from number this.
