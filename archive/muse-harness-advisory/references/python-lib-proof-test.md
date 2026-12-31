# Proof test profile second: python-lib (round 7 Q10 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet run and not yet is tested. Proof this prove
pemisahan generic-vs-domain in §14 rubric: harness must generic, all
that khas JLPT live in profile. Content profile python-lib that is tested in
here is design in `references/profile-python-lib.md` (round 6 Q4).

## Step-step

1. Tandai point early. Buat tag harness-proof-start. Record harness_hash =
   hash(git ls-files | grep -v '^profiles/' | content).
2. Pilih pustaka real. Pustaka small that already have test and annotation
   type, with commit that in-pin as snapshot base.
3. Write content profile, and only in profiles/python-lib/. Its content:
   profile.yaml, kriteria.yaml, anchors_domain.yaml, sources.yaml,
   plugin (test_weakening, api_surface, dependency_diff, version_bump),
   parser for mypy_summary and ruff_summary, scripts/api_snapshot.py,
   and breaker_allowlist.
4. Test path positive. Ambil 3 commit real from history pustaka that, then
   run preflight, pembangun packet, and run_judge with N=1.
   Its third must produce verdict that reasonable and pass check
   mechanical.
5. Wake up set calibration.
   - Around 62 case follow composition profile (round 6 Q4), as
     set tuning that written developer.
   - Holdout around 20 case written steward (Q6).
   - Siapkan pool canary small: 6 positive and 4 negative.
6. Run CI calibration with --profile python-lib, threshold default, set
   tuning, then holdout through tag rc.
7. Check separasi. git diff harness-proof-start -- . ':!profiles/' must
   empty, and harness_hash must not change.
8. Criterion pass proof. Diff harness empty, and gate calibration pass
   in holdout. If exists gate that fail, failure that must can
   is traced to profile, not to harness.

## List check "separasi fail"

Every item below is evidence that harness not yet generic.

| # | Change that terpaksa is performed outside profiles/ | Category |
|---|---|---|
| 1 | Delete or change literal domain in code harness. Test with rg -i 'jlpt\|kanji\|reading\|naturalness\|furigana\|N[1-5]\b\|golden\|routing' outside profiles/. Every match is failure | Leak domain |
| 2 | Number battery that written directly in code (42, 7, 30, 58, 41, 19) or name suite JLPT in preflight generic | Leak domain |
| 3 | if criterion_id == "K-…" in code, or class critical that written directly instead-instead read from kriteria.yaml | Leak domain |
| 4 | Pembangun packet mengasumsikan TSV, column tertentu, or path data/vocab/ | Leak domain |
| 5 | Format locus only mendukung file:L<n>, so that locus function like src/core.py::parse cannot dicocokkan in aggregation N=3 | Feature generic less |
| 6 | Registry parser closed, so that mypy_summary and ruff_summary must is added to code harness, not is registered from profile | Feature generic less |
| 7 | Preflight generic only understanding suite berbasis count (min_count), so that fail at expect: {errors: 0} or parser: exit_code | Feature generic less |
| 8 | Suite with matrix (beberapa version Python) cannot direpresentasikan in TEST and MAP without change pembangun packet | Feature generic less |
| 9 | Composition calibration (36/10/10/…) or gate "escape per type 1, 2, 3, 6" written directly in CI, not read from profile | Leak domain |
| 10 | Text template contains word domain outside {{placeholder}}, or parameter lang ignored | Leak domain |
| 11 | Lens EGM (terutama naturalness) written directly in brief, not read from profile | Leak domain |
| 12 | Monitor or baseline drift not dipartisi per profile, so that baseline JLPT bercampur with python-lib | Feature generic less |
| 13 | Pool canary, set calibration, or holdout using path global, not path per profile | Feature generic less |
| 14 | Allowlist breaker or entrypoint execution written directly in code harness | Leak domain |
| 15 | Rule limitation, eskalasi severity, or hierarki source load condition domain (misalnya "contested" or source JLPT tertentu) | Leak domain |

## Tindakan if wrong one item appear

1. Do not perbaiki silent-silent in middle proof. Record in
   proof/separasi_log.md: number check, file and line, change that
   is needed, and its category. Category exists three: leak domain, feature generic less, or bug.
2. Perbaiki with make point ekstensi generic in harness. Value that
   its earlier written directly is moved to profile JLPT, and profile python-lib
   fill its value itself, misalnya list criterion critical.
3. Regression profile JLPT. Because code harness change, run calibration
   full JLPT. Its metric must not worsen. Naikkan version harness.
4. Tambahkan pencegah kekambuhan. For leak domain, masukkan pattern
   literalnya to lint denylist in CI. For feature generic less, tambahkan
   test that fail if feature that missing.
5. Ulangi proof from tag new, misalnya harness-proof-start-2. Proof
   stated pass only if one putaran full done with diff
   harness empty. If exists more than 3 fix in one putaran, proof not yet enough as evidence. Ulangi with profile third that different far, misalnya bundle documentation only without code.
