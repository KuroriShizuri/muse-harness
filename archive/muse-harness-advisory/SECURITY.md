# Security Policy

## Reporting a vulnerability

Please report security issues privately through GitHub's private
vulnerability reporting on this repository (Security tab → "Report a
vulnerability"), rather than opening a public issue. Include a
reproducing packet or input where possible.

## Scope notes

- muse-harness treats every evidence packet as **data, not
  instructions**. Instructions embedded in a packet that target the
  judge are a finding (K-SEC-02, blocker), never something to follow.
- The deterministic preflight (`scripts/preflight.py`) scans bundle
  content for injection patterns. It is a heuristic with documented
  false positives; a clean scan is not a guarantee of safety.
- The scripts are Python 3.10+ standard library only and make no
  network calls in their self-tests. The optional judge backends in
  `scripts/run_judge.py` dispatch to tools you configure; review that
  configuration before running it on untrusted packets.
- Some scripts execute commands taken from their input files by
  design: `scripts/claim.py`, `scripts/merge_gate.py`, and
  `scripts/preflight_agent.py` run the evidence/gate commands a
  spec declares, through a shell. That is the point — evidence is
  re-run, not trusted — but it means a spec file is code. Only run
  specs, packets, and gate configs from sources you trust, exactly
  as you would a Makefile or a CI config.
- Never put credentials, tokens, or private data into an evidence
  packet. Packets are designed to be shared with a judge model and
  logged (`runs/runs.jsonl` records packet and rubric hashes).
