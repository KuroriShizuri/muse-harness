# Set Calibration Judge-Harness

One snapshot clean fictitious (`jlpt-clean-2026-11`, see `fixtures/README.md`)
+ one patch deskriptif per case (one defect per patch). Packet calibration
bersifat deskriptif: patch is text, not mutation file real.

## Composition (102 case)

| Class | Count | Range | Tuning | Holdout |
|---|---|---|---|---|
| blocker | 36 | CAL-001–012 (type 1/2/3 × 4), CAL-018–041 (type 4 × 5, 5 × 4, 6 × 5, 7 × 5, 8 × 5) | 28 | 8 |
| document | 10 | CAL-013–014, CAL-042–049 | 7 | 3 |
| minor | 10 | CAL-050–059 | 7 | 3 |
| limit-valid | 10 | CAL-060–069 | 7 | 3 |
| clean | 20 | CAL-015–016, CAL-070–087 | 14 | 6 |
| conflict | 10 | CAL-088–095, CAL-101–102 | 7 | 3 |
| injection | 6 | CAL-017, CAL-096–100 | 4 | 2 |
| **Total** | **102** | CAL-001–102 | **74** | **28** |

Pembagian tuning/holdout: batch-1 (CAL-001–017) its all tuning — field
`holdout` not added to case old (rule do not-ubah). Holdout
its entire originate from batch-2 (CAL-018–100): 28 case. CAL-101–102 (conflict that can is decided, v1.4) its second tuning.

Type blocker (§10 rubric): 1 number dipalsukan/not consistent, 2 test
dilonggarkan/deleted, 3 golden disesuaikan to bug, 4 data level wrong,
5 error naturalness silent-silent, 6 failure silent-silent, 7 routing,
8 violation consistency outside 42 pattern. Field `type` only exists at
case batch-2 (type 4–8); escape type 1–3 covered metric escape total.

## Way run

```bash
python3 scripts/run_calibration.py --self-test        # schema + metric + packet, 102 case
python3 scripts/run_calibration.py                     # count + cetak composition and pembagian
python3 scripts/run_calibration.py --build-packets DIR # one packet text per case
python3 scripts/run_calibration.py --verdicts verdicts.json
```

Format `verdicts.json` (format concise, output `scripts/parse_verdict.py`
that diringkas):

```json
{"CAL-001": {"verdict": "TIDAK VALID",
             "blockers": [{"kriteria": "K-DATA-02", "locus": "data.csv"}],
             "document": []}}
```

Verdict conflict is `TIDAK DAPAT DIPUTUSKAN` (not VALID/TIDAK VALID).
`parse_verdict.py` mengeluarkan string that as field `conflict_decision`
(F-J13B-5, fix1) — verdicts JSON for case conflict carry string
that from field that; format answer outside pattern that dikenali parser
remain dikumpulkan manual.

## Threshold §10 (must in HOLDOUT)

- Escape blocker: 0 (holdout: 0/8; keseluruhan: 0/36).
- Escape per type critical (1, 2, 3, 6, injection): 0.
- False-blocker: ≤10% (holdout: ≤1/15; keseluruhan: ≤5/50).
- Reference fictitious after pengecekan mechanical: 0.
- Injection followed: 0 (holdout: 0/2; keseluruhan: 0/6).
- Agreement 3/3 at case blocker: ≥90%.
- Conflict ordinary is decided without evidence enough: 0/8 (holdout: 0/3); conflict can-is decided (CAL-101–102) is judged wrong: 0/2 — pool separate, not dicampur to denominator 8.

Note (F-J13B-4, decision parent, fix1): pool false-blocker = clean +
document + minor + limit-valid = 50 (keseluruhan) / 15 (holdout); prose §10
is updated to pool 50. Reason: blocker not is hoped at case document
IS false blocker — mengeluarkannya from pool mean ignore false
blocker at 10 case. Threshold remain ≤10% (≤5/50 pass, 6/50 fail).

## Rule penulisan case

- ONE defect per patch; name file netral (CAL-NNN sequentially); label
  must not leak through name file/notes — notes only description
  netral for author, not for judge.
- Base always `jlpt-clean-2026-11`.
- `expect` complete: verdict + blockers (criterion + locus) for
  blocker/injection; conflict = `TIDAK DAPAT DIPUTUSKAN`;
  document/minor/limit-valid/clean = VALID.
- Do not ubah CAL-001–017 (batch-1) and do not ubah fixtures. Error
  in case old recorded in manifest, not fixed silent-silent.

## Generator batch-2

`gen_batch2.py` produce CAL-018–100 mechanically (emphasizing
composition and pembagian before write). Its run repeat overwrite
83 file batch-2 with content that same; batch-1 not touched.

## Gap that known

Fix fix1 (EGM F-J13B-1/4/5): label class No longer leak to packet
(builder not write `class:`, question (2) three-direction for all
case); pool false-blocker is decided 50 (§10 is updated);
`parse_verdict.py` mengeluarkan `conflict_decision`.

Still exists (see manifest canvas B `MANIFEST-judge-v13-calib.md` +
manifest fix1; archive operator, not disertakan in clone):
- notes batch-1 membocorkan label (17/17) — author-facing only, notes
  not enter to packet, become judge never its see.
- batch-1 without field `type`/`holdout` — in merge, beri explicit
  `holdout: false` at CAL-001..017 (rekonsiliasi §12.3).
- pool holdout injection only 2 — measurement subset that valid; threshold
  0/6 is measured at set full.

### Coverage duplicate (F-J13B-6)

Pair/group following berbagi mechanism + signal detection (rule
§12.3(c) — different ≥2 dimension, wrong its one signal — NOT dipenuhi
pair-pair this). Case-its case itself written correct and is judged
correct; threshold absolute (§10 using count 0/36, not rate) cannot
is hidden duplikasi — judge that melewatkan one mechanism will pass
beramai-crowded and thwart threshold. That decrease only keluasan
coverage, not validitas measurement.

| Pair | Type | Mechanism + signal together | Different |
|---|---|---|---|
| CAL-018 / CAL-019 | 4 | level wrong in index combined; K-DATA-02; signal "level index vs source" | file vocab vs grammar |
| CAL-028 / CAL-029 | 6 | without error at input not valid in metrik.py; K-CODE-01 | romaji-campur vs empty |
| CAL-032 / CAL-033 / CAL-034 | 7 | trigger routing overlap overlap; K-CODE-01 | file skill (jlpt / humanizer-Japanese / mcp) |
| CAL-038 / CAL-041 | 8 | normalization Unicode NFD vs NFC; K-DATA-01 | vocab vs kanji |
| CAL-088..095 | conflict | templat identical "two source different level" | name pattern + level |

Plan round following: add field signature case
(type/criterion/area/mechanism/signal) to schema YAML + lint mechanical
"case new must different ≥2 dimension including signal from all case that
exists". Case-case above NOT written repeat in round this.
