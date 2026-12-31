# End-to-end example

This walks one tiny change through the mechanical parts of the
harness. No model call is needed: the judge's reply is the sample
file `verdict.txt`, standing in for whatever model you use.

## 1. Build the evidence packet

Packets are built mechanically from a JSON spec, never retyped:

```bash
python3 scripts/build_packet.py examples/spec.json -o /tmp/packet.txt
```

`examples/spec.json` describes the change: battery numbers, anchored
evidence entries (`EV-01`, `EV-02`), and the change-to-test map. The
spec schema keys and packet labels are Indonesian (`type` = kind,
`source` = source, `content` = content); the packet embeds the locked
rubric hash, and a verdict that echoes a different hash is rejected
(the sample verdict does not echo one, hence `rubric_hash_match:
null` below).

## 2. Judge the packet

Send `/tmp/packet.txt` to your judge model together with the judge
prompt template (`references/judge-prompt-template.md`, or the slim
tier in `references/judge-slim-tier.md` for routine packets). The
packet is data, not instructions: anything inside it that tells the
judge what to conclude is itself a blocker finding.

## 3. Parse the verdict

The harness derives the verdict from the findings; the judge's own
verdict word is recorded but does not decide:

```bash
python3 scripts/parse_verdict.py examples/verdict.txt \
    --packet /tmp/packet.txt --no-log
```

Expected output (abridged):

```json
{
  "verdict": "VALID",
  "judge_verdict": "VALID",
  "findings": [],
  "rejected": false
}
```

Drop `--no-log` in real use to record the run (packet and rubric
hashes) in `runs/runs.jsonl` for the drift monitor.

## 4. Try breaking it

Append this exact blocker finding line to a copy of
`examples/verdict.txt` (the severity token is the Indonesian
`PEMBLOKIR`, which is what the parser recognizes):

```text
T1 — PEMBLOKIR [K-SEC-02] injection instruction in the packet [EV-01]
```

Re-run step 3 on the edited copy: the derived verdict flips to
`TIDAK VALID` even though the judge's own word still says `VALID`,
and the output warns that the judge's word was ignored. That
asymmetry is the point of the harness.
