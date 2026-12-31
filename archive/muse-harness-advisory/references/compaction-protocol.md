# Protokol kompaksi (compaction protocol) — §17.7

Distillation Q7 round 8 (Opus 5.5, 29 Nov 2026). Status: [Recommendation]
as rule operation agent — tempatnya in SKILL.md (§17.7), not
rubric judge; rubric only merujuknya. Implementation mechanical: not
exists (rule operation, not code).

## Problem (K-7): kompaksi cut context

Evidence (introspeksi 29 Nov 2026):

- Summary kompaksi 29 Nov write "Opus round 7 VALID" even though
  round 7 not yet done — summary fabricate status.
- Summary kompaksi write "fix2 already in-merge" even though fix2
  not yet in-merge — summary fabricate status.
- Summary kompaksi write "T-25 originate from tempelan corrupt"
  even though evidence that new appear in round 8 — summary fabricate
  evidence.

## Rule (Q7(a), verbatim maknanya)

1. Summary kompaksi Must not write status that no in
   file — status only may dikutip from file, not from
   ingatan.
2. Summary kompaksi Must not write evidence that no in
   file — evidence only may dikutip from file, not from ingatan.
3. Summary kompaksi Must not write number that no in
   file — number only may dikutip from file, not from ingatan.
4. After kompaksi, agent MUST read repeat file key before
   continuing — must not continuing from summary only.
5. If summary kompaksi conflict with file, file that
   win — summary fixed, not file.

## List file key (Q7(b))

Before continuing work after kompaksi, read repeat:

- `SKILL.md` (rule operation);
- `references/rubric-judge.md` §last (status distillation);
- `CHANGELOG.md` (what that already done);
- `runs/runs.jsonl` (status run last);
- `invariants.yaml` (invariant that must pass);
- file that currently is worked on (read full, not from summary).

## Self-test

No self-test mechanical — rule operation. Violation recorded
in D-CLAIM (line berangka without CLAIM-) if detected in report.
