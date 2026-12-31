# Pembuktian claim (claim evidence) — §17.4

Distillation Q4 round 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
claim with evidence already [EXISTS] as praktik (number from log, not
from ingatan); `scripts/claim.py` + `runs/claims.jsonl` + entry double +
`MINTA_BUKTI_VERSI`: [Recommendation] Opus that now implemented.

## Problem (K-4): number from ingatan, not from log

Evidence (introspeksi 29 Nov 2026):

- Transkripsi 0,2109 vs 0,2139 — number that same typed two times
  different. No that can prove which that correct without
  run repeat.
- Claim "battery green" without log — no evidence that can is tested
  repeat.

## Rule (Q4(a), verbatim maknanya)

One claim only may written if exists evidence that can is tested repeat:

- claim number must have: command that run, output raw
  (cut 500 character first in evidence — `evidence["output"]` not
  output complete), tree SHA, and timestamp;
- claim "X green" must have: log complete, not only summary;
- claim from summary (`[From-RINGKASAN]`) must not used as
  evidence — only as instruction for searching evidence.

Implementation: `scripts/claim.py` sub-command `extract` (run
`--cmd`, ekstrak number via `--regex` group 1, simpan regex in evidence,
write `runs/claims.jsonl`, ID auto `CLAIM-NNN`), `double` (entry double
value1/value2; different → status `TIDAK_COCOK`, exit 1, value None — case
0,2109/0,2139), `check` (run repeat, bandingkan value + tree_sha;
tree change → `EXPIRED`), `rebut` (tree_sha claim vs
`--dinilai-sha`; different/without tree_sha → `MINTA_BUKTI_VERSI`, exit 2),
`list`. `[From-RINGKASAN]` rejected in extract/double (including
variant case/zero-width/fullwidth — EGM-B2-2 fix4-b3), and in
`build_packet.py` at field evidence (battery/battery_file/evidence
content/source — EGM-B-1 fix4-b2; change_test_map change/tests/note —
EGM-B2-1 fix4-b3; matching normalized); in
context/sections/questions marker that pass as quote
naratif/diff, and in conflicts/open_items as conflict open
that must decided judge.

`_tree_sha()`: hash Content tree work (manifest path + sha256 content,
sorted) — always from content, never from `git rev-parse HEAD`
(M-8 fix4: HEAD not change by change that not yet in-commit,
become EXPIRED never appear in tree git; two tree with
content same have sha same although history git-nya different — evidence that
is judged is content tree, not its history). Tree without `.git`
berperilaku same. Ignore `.git`, `__pycache__`, `target`,
`*.pyc`, and ENTIRE `runs/` — M-3 fix1: `runs/claims.jsonl` written
each extract and `runs/runs.jsonl` change each run, become without
exception this write claim directly menginvalidasi claim that).

Assumption kepercayaan (C-6): `claim.py check` run repeat command
tersimpan from `claims.jsonl` with `shell=True` — safe during file
claim is believed (written agent itself).

## Schema claims.jsonl (Q4(b))

```json
{"claim_id":"CLAIM-042","ts":"2026-11-29T…","statement":"run_judge self-test = 257","label":"run_judge self-test","value":"257","evidence":{"perintah":"python3 scripts/run_judge.py --self-test","regex":"run_judge: (\\d+)","output":"self-test: OK (run_judge: 257 pemeriksaan ...)","ts":"2026-11-29T…","tree_sha":"<hash isi pohon>","exit_code":0},"status":"Match"}
```

`cmd`, `regex`, and `tree_sha` live Inside object `evidence` (not
in level on entry); no file `runs/claims/CLAIM-042.log`
— code never write file log per claim, its evidence inline in
entry. Regex example `run_judge: (\d+)` match with line real
`self-test: OK (run_judge: 257 inspection ...)` (first example write
`OK \((\d+) inspection` that Mismatch with line that — defect
N-D-1 that terulang; extract will ValueError).

Status that WRITTEN to claims.jsonl (by extract/double): `Match`
(value match when run repeat / entry double same), `TIDAK_COCOK`
(entry double different). `EXPIRED` (tree change since claim made)
and `MINTA_BUKTI_VERSI` (claim is judged on tree that different —
rebuttal rejected until evidence version that given) Never
written to claims.jsonl — its second only dikembalikan `check`/`rebut`
as status inspection, without change entry claim.

Note: rule BELUM_TERVERIFIKASI (claim without evidence in packet)
is rule level packet that Not yet DIIMPLEMENTASI in claim.py —
script this not write packet and not have status that (see
docstring claim.py).

## Self-test

- `claim.py --self-test` (36 inspection in environment bergit):
  extract/double/check/rebut/list, entry double different → TIDAK_COCOK,
  tree change → EXPIRED, rebut without tree_sha →
  MINTA_BUKTI_VERSI, M-3 fix1 (extract → check one tree with claim
  inside tree → Match), M-8 fix4 (tree git: ubah without commit →
  EXPIRED; commit empty → remain Match). Fix5: parity
  `_load_marker` claim vs build_packet locked (including
  homoglyph outside class normalized). Three vector M-8 need
  `git` in PATH; without git self-test print skip explicit and
  count fall to 33 — environment CI must providing git so that
  regression M-8 correct-correct teruji (EGM-B-7).
