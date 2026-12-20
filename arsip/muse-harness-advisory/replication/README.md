# External replication package

Goal: a third party with one clone can re-derive every measured number
quoted in the top-level README, or can see exactly which numbers are not
yet re-derivable and why. Until raw records for a feat are published in
this format, that feat stays labelled internal/unreplicated in the README.

## Artifacts per run

Publish these together in one directory per run, but keep `labels.jsonl`
out of the judge workspace until scoring: the judge must not run in a
tree that contains it. Blindness is procedural plus the validator
rejecting label fields in records; there is no access control inside a
shared filesystem, so separation of workspaces is a hard rule.

| File | Contents | Seen by judge? |
|---|---|---|
| `records.jsonl` | One raw-verdict record per judgment (schema below) | No |
| `raw/<arm>/<case_ref>.txt` | Verbatim judge output per judgment | Produced by judge |
| `labels.jsonl` | Ground-truth label per case | **Never** |
| `labels.commitment` | Salted hash commitment, committed to version control **before** judging (encoding below) | No |
| `labels.nonce` | Commitment nonce (>= 32 hex chars from a CSPRNG), revealed only at scoring | No |
| `packet-order.json` | Shuffled packet order + shuffle seed | Order only |
| `packets/<case_ref>.txt` | Exact packet text the judge received | Yes (that is the point) |
| `prompt-<arm>.txt` | Exact judge prompt/head text per arm | Yes |
| `analysis.json` | Output of `replication.py analyze` | No |

## Blindness rules (label must not reach the judge)

1. `case_ref` is opaque: `sha256(salt + case_id)[:16]`, where `salt` is
   at least 32 hex chars (128 bits) from a CSPRNG, encoded as its ASCII
   hex bytes, fresh per run — same strength rule as the commitment
   nonce. A weak or empty salt is brute-forceable over small public
   case-id spaces and would leak the label. The salt and the
   `case_ref -> case_id` map stay with the coordinator until scoring.
2. Packets are built by the packet builder, which strips `class:`,
   `expect:`, `notes:`, `jenis:`, and `holdout:` fields. Packet file
   names are `case_ref`, never the original case id.
3. The salted label commitment is committed to version control before
   any judging (the commit timestamp is the time proof; the nonce
   prevents brute-forcing small label pools from the hash). Nonce and
   `labels.jsonl` are revealed at scoring.
4. `records.jsonl` must not contain label fields at any level. The
   validator rejects unknown keys everywhere, so renamed or nested
   label fields fail validation.
5. Packet order is shuffled; order and shuffle seed are recorded in
   `packet-order.json`. Grouped order would leak class even with
   opaque file names.

## Raw verdict record schema

See `raw-verdict-record.schema.json`. The schema mirrors the validator
where JSON Schema can express the rule; the validator is authoritative
for path binding to arm/case_ref, calendar validity, and reserved
names. Required per judgment:
`schema_version`, `run_id`, `arm`, `case_ref`, `packet_sha256`,
`prompt_sha256`, `harness_commit`, `model` (`name` + `snapshot`),
`seed`, `temperature`, `judged_at`
(ISO 8601 UTC), `raw_verdict_sha256`, and `parsed` (`verdict` plus
blocker criteria/loci as derived by the verdict parser, not the judge's
own summary word). Hashes bind the record to the exact packet, prompt,
and raw output, so a replicator can detect any post-hoc edit.

## Checklist for an external replicator

```bash
git clone <this repo> && cd muse-harness
python3 scripts/ci_local.py --quick          # install/battery sanity
python3 replication/replication.py self-test # validator + analysis sanity
python3 replication/replication.py validate replication/example/records.jsonl
python3 replication/replication.py analyze \
  replication/example/records.jsonl replication/example/labels.jsonl
```

Commitment encoding is exact bytes:
`sha256(nonce_ascii_bytes + labels.jsonl_bytes)` where the nonce is the
hex string in `labels.nonce` without its trailing newline. For a real
run: verify the salted commitment against the revealed nonce and
`labels.jsonl`, verify every `packet_sha256`/`raw_verdict_sha256`
against the published files, then run `analyze`. It reports per-arm
accuracy, abstentions, escape (blocker/injection cases judged VALID),
false-blocker (clean-side cases judged TIDAK VALID), upper ends of
two-sided 95% Wilson intervals, and — for exactly two arms over
identical case sets with identical packets per case (prompt may differ:
that is what an arm is) — discordant counts with exact McNemar p.
Duplicate labels, unknown classes, and duplicate arm+case records are
rejected, not silently merged. Report
those numbers with the model snapshot and prompt hash; a tie near ceiling
is reported as a tie, not as superiority.

## Honest status

`example/` is a synthetic fixture for the tooling only; it is not feat
data. Raw records behind the README feats (injection pool, twins, pooled
clean, co-evolution) and human/production labels are not yet published in
this format, so those numbers remain internal until they are.
