# Gate merge (merge gate) — §17.3

Distillation Q3 round 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
merge 3-direction already [EXISTS] as praktik; `scripts/merge_gate.py` +
`invariants.yaml` (CANVAS_BASE, verification pasca-merge fail-hard,
list invariant): [Recommendation] Opus that now implemented.

## Problem (K-3): merge can throw away fix canonical

Evidence (introspeksi 29 Nov 2026):

- Fix1 masukkan `parse_verdict` from merge clone: `git diff`
  showing no change, even though fix1 already in-merge from
  canvas other. If merge is performed with way that wrong, fix
  canonical can missing without detected.
- `git status` clean after merge not prove fix canonical
  still exists — only prove working tree clean.

## Alur merge (Q3(a), verbatim maknanya)

1. Before merge, record `CANVAS_BASE` — commit last that already
   in-merge from canonical to canvas, along with hash tree-nya.
2. Count change: `K = file that change from base to canonical`,
   `V = file that change from base to canvas`.
3. For each file in `K ∩ V`: merge 3-direction. For each file only in
   `K` (K-only): do not-sentuh (canvas equal to base; result merge
   take canonical as is). For each file only in `V`
   (V-only): copy from canvas.
4. Copy directory intact is forbidden — only file that change that
   copied, one per one, with reason that recorded.
5. After merge, verification: (a) file that only change in canonical
   must exactly the same with canonical; (b) file that change in second
   side must pregnant change from second side — each copy
   canonical And each copy canvas (multiset, is reduced copy that
   deleted party other), and line that deleted wrong one party not
   may appear back except party other menambahkannya itself;
   file that only change in canvas must exactly the same with canvas;
   (c) invariant (see below) pass on tree result merge.
6. If verification fail: merge DITOLAK, ulangi from step 1 with
   `CANVAS_BASE` that correct.

Implementation: `scripts/merge_gate.py` sub-command `pre`
(K/V/CONFLICT + decision per file) and `post` (verification
pasca-merge fail-hard, exit 1). `CANVAS_BASE` read from
`--base-dir` or `canvas_base.json` in canvas (`{base_sha,
base_dir}`); without that merge rejected (ValueError). Decision per
file: `copy` (V-only), `copy (file new)`, `merge-3-direction`
(CONFLICT), `do not-sentuh` (K-only). Copy directory intact is forbidden.

## Verification pasca-merge (Q3(b), fail-hard)

`merge_gate.py post` fail-hard (exit 1) if wrong one occur:

- (c1) file K-only in merged ≠ canonical (regression canonical — this pattern
  regression that found when write test: `skill.md` canvas that
  equal to base not in V but rather K-only, become `do not-sentuh`
  is pattern its regression);
- (c1) file CONFLICT: each copy canonical must remain exists in merged
  (multiset — need(L) = count copy L in canonical is reduced copy
  that deleted canvas itself; difference set buta toward
  multiplisitas), And each line that deleted canonical since base not
  may appear back in merged, EXCEPT canvas menambahkannya
  itself (line that exists in additional multiset canvas vs base for
  file that) — M-4 fix1. CERMINANNYA (M-9 fix4): each copy canvas
  must remain exists in merged (multiset — need(L) = count copy L in
  canvas is reduced copy that deleted canonical itself), And each
  line that deleted canvas since base must not appear back in
  merged, EXCEPT canonical menambahkannya itself; file V-only (canvas
  its change, canonical not) must exactly the same with canvas in merged;
- (c2) file merged ≠ canonical but no in V (change not
  claimed), or file canonical that missing in merge but not
  changed canvas;
- (c3) one invariant from `invariants.yaml` fail on tree merged.

## Invariant (Q3(c))

`invariants.yaml` in root canvas (new), 6 entry (5 example Opus +
`pointer_compare` that exists in file but not is called document
distillation early — D-7 fix1):

1. `rubric_v1.2.yaml` not change — sha256 `4aecbbaf...` (check
   toward sha canonical that recorded).
2. `calibration/cases` remain 102 case (entry `case_calibration_102`,
   added fix1 — document distillation early menjanjikannya but
   file not its load, become `merge_gate.py post` not check
   size set calibration; now checked).
3. `runs/runs.jsonl` remain 2 line.
4. `run_judge.py --self-test` pass — expect written `"257"` (number
   MEASURED fix4 — self-test increase because konversi assert→check
   EGM-B2-3; fix2 write 177, fix1 174, distillation 134, Opus write
   117 — era v1.3, stale).
   Invariant using number measured and must is updated each times
   self-test run_judge increase.
5. No word terlarang in `SKILL.md` + `references/` + `scripts/`
   (0 — count word terlarang in three path that must remain 0; ID
   invariant that load word that only may exists in `invariants.yaml`
   root, that not in-grep).
6. `pointer_compare` — `SKILL.md` mention `compare_harness.py`
   (parity Python↔Rust remain dirujuk).

To-6 invariant this that checked `merge_gate.py post`/`invariants`
on tree merged (check on canvas fix1 is history, not
jaminan tree now). Format entry mendukung `cmd`+`expect` /
`expect_prefix` / `regex`+`expect` (group tangkap first) /
`file`+`regex`+`min`. `merge_gate.py invariants <dir>`
run invariants.yaml on one directory.

Assumption kepercayaan (C-5, is updated K1c-1): `_check_invariant`
run command shell (`shell=True`) from file invariant
Main only (default canonical, or `--invariants` explicit choice
operator) — safe during file that is believed as file
canonical/operator. Union `post` on `merged/invariants.yaml`
(tulisan canvas that currently is verified, not yet trusted) Only
run entry `file`/`regex`: entry `cmd` merged that new/
different from file main = INVARIANT-FAIL explicit without
execution, and entry `cmd` that identical exactly terwakili run main
(not run repeat). Operator that approve `cmd` merged
new (e.g.. update number `expect`) its run through
`--invariants merged/invariants.yaml` explicit.

## Self-test

- `merge_gate.py --self-test` (**29 inspection**): vector copy-intact →
  REGRESSION; change not claimed; invariant fail; without CANVAS_BASE →
  merge rejected; happy path pre/post; file new; conflict; M-4 fix1
  (penghapusan canonical back, duplikasi canonical missing one copy,
  exception canvas-adding-itself) + M-9/M-10 fix4 (fix
  canvas missing, V-only content garbage, penghapusan canvas back,
  penghapusan canvas dihormati, canvas_base.json/merge-gate-post.json
  ignored inventory only at path root exactly, EGM-B-2) +
  conflict binary byte-identical canonical/canvas (EGM-B-5).
