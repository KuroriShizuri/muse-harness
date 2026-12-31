# Alarm discipline (discipline alarms) — §17.5

Distillation Q5 round 8 (Opus 5.5, 29 Nov 2026). Status: [SEBAGIAN] —
preflight already [EXISTS] (memastikan no file that skipped,
command fail, or condition that not dieksekusi); `scripts/preflight_agent.py` (check D-KONOHA/D-TREE/D-IDEM/D-SUBAGENT/D-CLAIM/
D-MERGE) + field `discipline` in `run_judge.py`: [Recommendation] Opus
that now implemented.

## Problem (K-5): discipline agent cannot is judged from in

Evidence (introspeksi 29 Nov 2026):

- Agent can mengklaim "already use Konoha" (akselerator pencarian
  optional, if configured) without evidence — no that
  check whether Konoha correct-correct used.
- Agent can mengklaim "already verification full" without evidence — no
  that check whether verification correct-correct full.
- Agent can mengklaim "already read file" without evidence — no
  that check whether file correct-correct read.

## Six check (Q5(a), verbatim maknanya)

| Code | Check | Class |
|------|-----|-------|
| D-KONOHA | Konoha configured used (call recorded); not configured = skipped, not violation | light |
| D-TREE | tree SHA in log match with tree that is judged | hard |
| D-IDEM | run command 2x on copy fresh, result same | hard |
| D-SUBAGENT | subagent that is promised correct-correct done | light (hard if run target also end) |
| D-CLAIM | line berangka in report have CLAIM- | light |
| D-MERGE | merge-gate-post.json exists and ok=true | hard |

Class hard: violation → verdict UNCLEAR (not TIDAK VALID —
see §17.9: failure agent judge dirinya most far membatasi
verdict to UNCLEAR). Class light: 1 light → only recorded; ≥2
light → UNCLEAR.

Implementation: `scripts/preflight_agent.py` (new). Output JSON
`{"version": "d1", "violation": [{kode, kelas, detail}], "hard": n,
"light": n, "skipped": [...]}`; exit 1 if hard ≥1. Without input
a check → `skipped`, not violation.

- D-KONOHA form weak: `today_calls=0` in day with ≥1 run
  harness. Form strong: `--search-events N`>0 and today_calls=0.
  Snapshot Konoha only is taken if exists data pembanding, if
  not check skipped. Konoha optional and not section clone:
  environment without Konoha configured pass check this, not
  its violating.
- D-TREE: TREE_SHA in `--battery-log` vs `--tree-sha`.
- D-IDEM: run `--idem-cmd` 2x on copy fresh `--idem-dir`,
  run to-2 must diff empty.
- D-SUBAGENT: need `--subagent-events` JSONL; hard if run target
  also end. EVERY send to subagent proceed is violation
  (D-8 fix1) — rule "stuck" 2 observation ≥10 minute + mtime output
  not change NOT implemented; docstring old that
  mengklaimnya already fixed.
- D-CLAIM: line berangka in `--laporan` without `CLAIM-`; year
  4-digit (19xx/20xx) that stand itself NOT claim berangka
  (C-8 fix1).
- D-MERGE: `merge-gate-post.json` must exists and ok=true in
  `--merge-dir`.

`run_judge.py`: flag `--disiplin <berkas.json>` load result
preflight_agent; `_terapkan_limit_discipline` menerapkan cap (hard≥1
→ UNCLEAR; light≥2 → UNCLEAR; light 1 → only recorded). Field
`discipline` dibawa in line log `n3-summary` if exists.

## Self-test

- `preflight_agent.py --self-test` (**113 inspection**): keenam check +
  kombinasi hard/light + skipped + C-8 (year only pass) +
  vector M-4/M-5/M-6/M-7 fix4 (idem, subagent all-send, claim
  date/§/version, hour-beku cross zona time). Fix5: identifier
  D-CLAIM not wrong-positive, D-IDEM file/dir not readable,
  fifo, symlink materialisasi, tree in, uid/gid/xattr.
- `run_judge.py --self-test` (§17): discipline hard → UNCLEAR;
  discipline light-2 → UNCLEAR; discipline light-1 → only recorded.
