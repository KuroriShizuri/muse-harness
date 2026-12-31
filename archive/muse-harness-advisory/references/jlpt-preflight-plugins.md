# Set plugin preflight domain JLPT (round 7 Q4 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet implemented and not yet is tested. Set this melengkapi
interface plugin in `references/preflight-plugin-interface.md` (contract
`ObservasiPreflight`, rule block, registrasi through `preflight_plugins`
in profile.yaml). Plugin-plugin in here is content domain JLPT from
interface that; criterion that dirujuk is criterion domain JLPT
(K-DATA-*, K-SRC-*, K-TEST-*, K-GOLD-*, K-ROUTE-*, K-FMT-*, K-MCP-*,
K-DOC-*, K-NAT-*).

## Table 10 plugin (prioritas = sequence pengerjaan)

| Prioritas | Plugin | Criterion | Block only for | Besides that |
|---|---|---|---|---|
| 1 | jlpt_schema | K-DATA-04: header, count column, type, format ID, ID unique, value level in {N1…N5}, level in column that correct (e.g.. n3.tsv contains N3) | All violation this, because sepenuhnya mechanical | - |
| 2 | jlpt_reading_dupes (round 6) | K-DATA-01, 02, 03 | Duplicate cross level without contested | Violation bacaan and NFC: send_to_judge |
| 3 | jlpt_source_trace | K-SRC-01 (critical): every entry that level-nya change or new mencantumkan sources, ID its source exists in sources.yaml, and entry contested have minimal 2 source | Source empty or ID source no | Source only bertingkat 4 (inferensi): send_to_judge |
| 4 | test_weakening (per suite: consistency, golden, routing, false-positive, naturalness, MCP) | K-TEST-03, K-TEST-05: case deleted, assertion dilonggarkan, skip/xfail is added, korpus false-positive is reduced | assert True, or skip is added in area that change | Penghapusan or change case: send_to_judge, because reason perubahannya need assessment |
| 5 | golden_parity | K-GOLD-01: count golden remain 7, change golden have EV reason type GOLDEN_CHANGE that menunjuk change specification, and golden new not identical with output code that also change | Golden change without entry GOLDEN_CHANGE | Golden change with reason: send_to_judge |
| 6 | routing_config | K-ROUTE-01, 02: trigger menunjuk skill or tool that exists, no skill that not terjangkau, trigger overlap overlap between-skill (is tested with korpus example permintaan), and every trigger that change have test routing that its touch | Reference to skill or tool that no | Overlap overlap and trigger without test: send_to_judge, because overlap overlap can disengaja through prioritas |
| 7 | consistency_extra | K-DATA-03, K-FMT-01: NFC in all file, width full vs half in column that dideklarasikan, newline, BOM, and format ID cross file outside 42 pattern | NFC violated in column that marked key in schema, because damaging matching | Its remainder: send_to_judge |
| 8 | mcp_manifest | K-MCP-01: tool in manifest MCP match with 19 case smoke, and change schema input tool disertai change smoke | Tool used in routing or smoke but no in manifest | Change schema without change smoke: send_to_judge |
| 9 | doc_claims | K-DOC-01, 02: number in README and table coverage (count entry per level, level that supported) is compared with data | No | Difference: send_to_judge. Judge that determine whether difference that rise become blocker |
| 10 | naturalness_coverage | K-NAT-01: every example sentence that change or new have field register and tersentuh suite naturalness or antrean review | No | send_to_judge |

Plugin naturalness not judge kenaturalan. It only check
coverage. Heuristic keigo berbasis pattern deliberately not dimasukkan to
preflight, because will produce false-blocker.

## Sequence execution through requires

- jlpt_schema run first, because all plugin data read TSV
  that its schema already tervalidasi.
- jlpt_reading_dupes, jlpt_source_trace, and consistency_extra depend
  at jlpt_schema.
- routing_config run before mcp_manifest.
- test_weakening, golden_parity, doc_claims, and naturalness_coverage
  independent.
- Prioritas in table is sequence pengerjaan: plugin that most many
  closing error berkorelasi with kepastian mechanical tertinggi
  is worked on more first.

## Rule block

Rule block remain equal to round 6: only for criterion class
critical that can is decided mechanically. If plugin write block
for criterion that not critical, harness its lower. K-DATA-04, K-SRC-01, K-GOLD-01, and K-ROUTE-01 must marked class: critical in kriteria.yaml — criterion critical read from field class in kriteria.yaml. If not, harness will lower block become send_to_judge.
