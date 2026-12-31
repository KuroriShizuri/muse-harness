# Comparing two version harness (v1.3)

For pemilik harness that not tahu way comparing two version:
its tool one command, two version enter, report comparison + verdict
exit. Not need paham content its script — read table and one line
verdict in report.

## What that is compared

Tool `scripts/compare_harness.py` run **battery machine that same**
in second version, then comparing its number:

| That is measured | From which |
|---|---|
| Self-test `run_judge.py` (count inspection) | `run_judge.py --self-test` |
| Self-test `ci_calibration.py` (count inspection) | `ci_calibration.py --self-test` |
| Escape / false-blocker / injection / conflict / abstain non-conflict / completeness is judged on verdicts perfect | `run_calibration.py` (score in-process from `expect` each case) — abstain + completeness have line itself (T-60); if one side not have its metric, line that cannot is judged |
| Threshold §10 at set full and at holdout | `rc.thresholds()` |
| 4 variant negative (escape, injection dilewatkan, conflict is decided, false-blocker) — its fourth MUST fail threshold as design | Variant verdicts that deliberately dirusak |
| Content calibration: count case, count per class, count holdout | `run_calibration.py` (driver penskor) — penurunan = worsen |
| Hash each file `calibration/cases/*.yaml` | Is calculated directly — `expect` case that exists in second side change = cannot is judged; set name file is added/deleted = cannot is judged (name is called in description) |
| Hash `references/rubric_v1.2.yaml` (Gate) | Is calculated directly — different = cannot is judged, except `--terima rubric_hash=<hash-B>` |
| Parity Python/Rust | `diff_test.py` (if available) |
| Perbedaan file + time each stage | Is calculated directly |

Tool itself not write to A/B if `--workdir`/`--out` outside A/B
(rejected if not). Stage battery run with cwd copy;
tulisan script through path absolute not is prevented and only detected
partial (hash `runs.jsonl`, map file — Info). Tool only read,
then run battery on **copy** in directory work temporary,
with directory work (cwd) copy for ALL stage battery.
`--workdir` that be located inside A or B rejected before battery
proceed, like `--out`. Directory temp default also is validated
toward A/B before made (T-62) — if TMPDIR be located inside A/B,
tool reject before one directory also made. Map file tree Original second version (root +
`scripts/` + `references/` + `calibration/cases/`) and hash `runs.jsonl`
Original is compared before menyalin and after battery done, then
reported — battery offline not noting run judge false. Note:
map file original NOT mencakup subdirektori other in root besides
`scripts/`, `references/`, `calibration/cases/`, and status
"not change"-nya only Info, not gate. Report default written
in parent directory work temporary, outside A and B; `--out` that
be located inside A or B rejected.

## When used

- **Before merge**: bandingkan canvas fix with skill canonical.
  If its verdict REGRESSION, do not merge.
- **Before release**: bandingkan version that will dirilis with version
  that currently proceed (e.g.. v1.2 vs v1.3).
- **After port Rust**: bandingkan tree Python-old with tree that
  Rust-nya new in-port — parity `diff_test.py` follow is compared.
- **When only doubt**: one command, without cost credit Kiro (mode
  offline not call judge/LLM at all).

## Command

```bash
# Canvas vs canonical (test control: copy identical must Same)
python3 scripts/compare_harness.py \
  --a <dir-canvas> --b <dir-canonical>

# Two checkout version (e.g.. v1.2 vs v1.3)
python3 scripts/compare_harness.py --a ~/muse-harness-v12 --b ~/muse-harness-v13

# Simpan laporannya to file tertentu
python3 scripts/compare_harness.py --a <dir-A> --b <dir-B> \
  --out perbandingan-v12-vs-v13.md

# Accept penurunan that disengaja (e.g.. self-test fall because a
# inspection deleted deliberately) — value must exactly the same with value B,
# and acceptance recorded in report
python3 scripts/compare_harness.py --a <dir-A> --b <dir-B> \
  --terima "self-test run_judge.py (inspection)=117"

# Self-test tool this (canvas vs canvas + canvas vs tree not-harness)
python3 scripts/compare_harness.py --self-test
```

Report markdown written to `--out` (default:
`comparison-<A>-vs-<B>.md` in parent directory work temporary — in
outside A and B) And printed to stdout. Durasi: one comparison full memakan ~7–15 minute (measured:
demo 418,7 dtk, control 914,7 dtk, demo fix2 577,0 dtk; self-test `run_judge.py` +
`ci_calibration.py` that dominan) — that reasonable, because that is measured
is battery sungguhan, not tebakan.

## Way read table + verdict

Report load one table per line metric gate:

| Metric | A | B | Delta | Status | Description |
|---|---|---|---|---|---|
| self-test run_judge.py (inspection) | 117 | 117 | 0 | same | — |
| escape (verdicts perfect) | 0 | 1 | 1 | worsen | — |

Status each line: `improve` / `worsen` / `same` /
`not_can_is judged` (its stage cannot run in Second side —
one side fail produce `worsen`/`improve`, not
`not_can_is judged`). Column Description explaining if exists that
not ordinary (e.g.. "its second fail run stage").

**Verdict** (one line above report):

- `Same` — all metric gate identical And all measured. Safe is continued.
- `LEBIH BAIK` — exists gate that improve, no that worsen, and
  all gate measured.
- `REGRESSION` — exists gate that worsen. Do not merge/release before
  fixed. See line that statused `worsen` for tahu what that
  broken.
- `TIDAK DAPAT DIBANDINGKAN` — wrong one tree not tree harness
  (file core missing), mode live is requested but no backend judge,
  Or exists gate that not measured in second side. Not regression —
  its comparison that not valid.

**Exit code**: 0 if More Good/Same, 1 if REGRESSION, 2 if NOT
DAPAT DIBANDINGKAN. Become can used in CI: `compare_harness.py ... ||
exit 1` thwart merge if regression.

Section "Info (not penentu verdict)" load hash rubric complete
(hash rubric itself is Gate — see table; different without
`--terima` = cannot is judged), count file, time each stage,
evidence `runs.jsonl` and map file tree original not change, note
`diff_test` if not valid (Rust no in second tree), and
acceptance explicit (`--terima`) if exists. Evidence map file original
not change only Info: it not mencakup subdirektori other in root
besides `scripts/`, `references/`, `calibration/cases/` and not
determine verdict — rejection `--workdir`/`--out` inside A/B only
mencegah tulisan tool itself; tulisan script through path absolute not
is prevented.
Perbedaan file (is added/deleted/change in root + `scripts/` +
`references/` + `calibration/cases/` — including `SKILL.md`) dicantumkan so that clear what that
different among second version — but verdict only is determined metric
gate, not count file that change.

## Comparison live (assessment judge real)

Mode `--live` run ONE assessment judge real that same in
second version (N=1, one packet small that same, case calibration blocker
with verdict harapan that known) — and comparing whether
verdict-nya correct in each version.

```bash
python3 scripts/compare_harness.py --a <dir-A> --b <dir-B> --live
```

**Currently mode live always fail explicit (exit 2)**: no
backend judge automatic in harness — backend manual need human
that menempel packet to subagent Muse independent. Tool this never
pura-pura comparing; without backend, it stop with message
that clear.

Way comparing live in a way manual (if is needed):

1. In each version, wake up packet that same:
   `python3 scripts/run_judge.py spec.json --preflight preflight.json
   --backend muse-subagent --model "Muse" --project <name> --version
   <version> --packet-out paket-live.txt` (exit 3 = waiting verdict).
2. Tempel packet that to session judge that same, simpan text verdict-nya.
3. Parse + record with `--verdict-file verdict.txt` in each version.
4. Bandingkan verdict second version with verdict harapan case that
   (case blocker → TIDAK VALID). Correct in A but wrong in B =
   regression assessment; correct in its second = same.

## What that NOT is compared tool this

- **Quality assessment judge toward case new.** Battery offline
  using verdicts perfect (from `expect`) — it test whether
  *machine* (score, threshold, parser, parity) work, not whether judge
  judge case new with correct. That need mode `--live` + case
  holdout that not yet ever is seen judge.
- **Cost credit Kiro.** Cost is ranah model cost
  (`references/validation-cost-model.md`), not tool this. Two version
  can same-same correct but different cost — tool this not its see.
- **Content document/skill outside metric.** Change word-word in rubric
  or reference that not change number battery not appear as
  REGRESSION/More Good — but appear in list perbedaan file and
  as gate hash rubric (if `rubric_v1.2.yaml` change, verdict
  become cannot is judged except accepted explicit).

## Limit (honest)

- **History metric: completeness + abstain (T-61, T-66).** Line "conflict
  can-is decided wrong" only measured at tree since fix2 (key
  `conflict_can_wrong`); at tree previous line that TIDAK DAPAT
  DINILAI (fallback `None`, fail-closed — not 0 that fabricate
  value). Line completeness is judged measured Since v1.3 — concise()
  its calculating itself from `is judged` / `total_case`, and canvas
  v1.3 have second key that (100/100); that new in fix4 is
  Threshold completeness harness (`is judged == total_case`), not
  capability tool this its measuring. Line abstain: key
  `abstain_nonkonflik` exists since v1.4 fix1 (T-10), but its definition
  change two times — only TDD in fix1, all verdict outside VALID /
  TIDAK VALID in fix2 (T-40), pool full including verdict missing in
  fix4 (F-F2-1). Comparing two tree that definition abstainnya
  different below label that same readable "same" above verdict
  perfect — become comparison cross definition abstain only valid in
  on verdict perfect. Its consequence tool this NOT gate v1.3 → v1.4:
  comparison that certain TIDAK DAPAT DIBANDINGKAN because CAL-101/102
  adding case — comparison for merge recorded manual in
  manifest. Note small: tree fix1 (pool conflict 10 mixture)
  read through fallback as "conflict ordinary" — its label keliru
  for tree that.
- Battery offline test Machine, not judge. Verdict Same not
  mean "judge will judge same its good in case new" — only
  mean its machine berperilaku same in battery that is measured.
- One packet live (N=1) not evidence statistik. For claim quality
  assessment, run set calibration full + holdout, not one case.
- Comparison only valid if second tree using schema case calibration
  that same (case `CAL-*` + `expect`). Tree from skill other (e.g..
  tree JLPT) rejected with TIDAK DAPAT DIBANDINGKAN, not is compared
  paksa.
