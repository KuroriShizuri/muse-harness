# Pemisahan steward holdout (round 7 Q6 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet implemented and not yet is tested. Melengkapi
`references/holdout-governance.md` (pemegang label, format
holdout_runs.log, jatah usage, schedule rotation, procedure leak):
file this arranging side STEWARD — what that may read steward, how
case diserahkan terenkripsi, and how audit prove steward
never see content judge/.

## That may read steward

All bahan is prepared by scripts/export_steward.py to export/steward/.
Script that also produce export_manifest.json that contains hash every
file.

| File | Content | Redaksi |
|---|---|---|
| taksonomi.md | 8 type defect, class document, minor, limit valid, clean, conflict, and injection. For each type: mechanism, example world real, signal detection, and area | No ID criterion, text criterion, definition severity version rubric, or anchor. Severity only written as label class case |
| signatures.csv | Signature case that already exists, (type, area, mechanism, signal), for deduplikasi | Without content case and without ID case |
| komposisi.yaml | Target count per class | - |
| base_snapshots/ | Snapshot clean that become base patch | - |
| style_samples/ | 30 packet production real, so that steward can meniru force | Only packet, without verdict, finding, report monitor, or brief EGM |
| format_kasus.md | Schema file case: patch, type, locus, mechanism, expectation_class | - |

Steward not write criterion_id. Steward write label in istilah
taksonomi, misalnya type: 2, locus: tests/routing/cases.yaml:L44. Table
mapping taksonomi → {kriteria_id yang diterima} is stored in judge/ and
applied by job CI terproteksi when assessment. Its consequence, steward can
make case that can is judged without ever see criterion.

Ekspor also pass lint redaksi. Ekspor fail if its content match with
regex K-[A-Z]+-\d+, load sentence any from judge/ (is tested with
n-gram 8 word), or load honeytoken (see audit below).

## Isolation session steward

Steward proceed in workspace or container separate that only memasang
export/steward/ in a way read-only and outbox/ for write. Steward not
have kredensial git for repo judge. It only can opening PR to path
holdout/inbox/ in repo separate, or mengunggah artifact.

## Penyerahan terenkripsi

1. Steward mengenkripsi every case with age -r <holdout_pubkey>.
   Steward only hold key public. Therefore it can mengenkripsi,
   but cannot mendekripsi case its old itself or holdout
   active.
2. PR to holdout/inbox/ only contains file *.age and penyerahan.json
   in form text ordinary. Content penyerahan.json: count case, sha256
   every ciphertext, export_manifest_hash, ID session steward, and time.
3. Job CI holdout-steward mendekripsi case then run inspection:
   validation schema, lint leak label, deduplikasi toward
   signatures.csv, patch can applied to snapshot base, pipeline can
   building packet from its result. If all pass, case is moved to set
   holdout active in form terenkripsi repeat, then recorded type:
   "penyerahan" in holdout_runs.log.

## Audit that steward never see content judge

1. Evidence installation. In early session, steward noting list mount and content
   directory its work. Hash list that enter to penyerahan.json.
2. Transkrip invocation tool. Ekspor log tool call session steward. Script
   audit mark every path that read outside export/steward/ and
   outbox/.
3. Honeytoken. Sisipkan string random that unique (UUID) in every file
   judge/, misalnya in comment manifest or line that not dirender
   to prompt. Simpan list string that outside jangkauan steward. If exists honeytoken in transkrip, case, or penyerahan.json, mean terkontaminasi.
   Entire penyerahan rejected and recorded as leak.
4. Kemiripan content. Count overlap overlap n-gram between text case and
   anchor or template. If overlap overlap 8-gram more than 0, case reviewed manual.

Separasi this mencegah informasi from judge leak to steward. Separasi this
not mencegah point buta together. If steward and judge originate from
keluarga model that same, its second can melewatkan defect that same — that
risk that accepted, and its reason holdout remain need sample review
human.
