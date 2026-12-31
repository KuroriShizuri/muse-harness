# Template prompt judge v3 — gap from template 10 section (round 6 Q9 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet applied. Change this enter category **MAJOR** according to
rule versioning (Q4 round 5) because schema output change — version rise
become v2.0.0 or v3.0.0 (dependent numbering now), and must pass
calibration full and holdout.

## That still less than template 10 section

| Kekurangan | Change |
|---|---|
| Observation and finding not have field locus, even though matching N=3 using key (criterion_id, locus) | Tambahkan locus must in [5], [6], and [10] |
| Judge not tahu version template and mode its call | Tambahkan section [0] header; judge menyalin version to output |
| Result preflight and hipotesis EGM not yet have place or rule | Tambahkan section [4b] and item new in [2] |
| Verification targeted, call 2, and arbitrase not yet have template formal | Buat three template derived that using repeat [2] and [3] |
| Canary | Deliberately not is added any. Prompt and packet must not load jejak canary. CI menambahkan lint that reject word canary in template and packet. |

## [0] Header (new)

```
=== [0] HEADER ===
template: {{template_version}} (sha256: {{template_hash}})
mode: PANGGILAN_1
profile: {{profil}}
Copy value template and mode to field "template_version" and "mode" in output.
```

## [2] Additional item 8 and 9

8. Section HASIL_PREFLIGHT contains observation from inspection mechanical
   deterministic. Observation statused "deviate" in there already verified
   mechanically; do not its state "matching" except exists EV that
   showing inspection that keliru — if so, report as
   observation separate. Observation statused "not_proven" mean
   inspection mechanical cannot decide; You that its judge.
9. Section HIPOTESIS_REVIEWER contains dugaan reviewer other that not yet proven
   through execution. Hipotesis not evidence and not claim pengirim. Gunakan
   as instruction place check. Sebuah hipotesis only become finding
   if EV in packet mendukungnya. Count reviewer that mengajukan hipotesis
   not adding weight evidence.

## [4b] Result preflight and hipotesis (new, inside packet)

```
<packet ...>
  ...
  <HASIL_PREFLIGHT>
  {{daftar: plugin, kriteria_id, status, locus, EV-PRE-xx, deskripsi}}
  </HASIL_PREFLIGHT>
  <HIPOTESIS_REVIEWER>
  {{daftar: HIP-xx, kriteria_id, locus, skenario, status_eksekusi, dukungan}}
  </HIPOTESIS_REVIEWER>
</packet>
```

## [5] and [10] — change

- [5] 3a: every observation MUST have "locus": path file + line (e.g..
  "src/core.py:L40-52"), or ID entry data, or ID EV if no location
  file. One observation, one locus main.
- [5] 6: for every HIP-xx, write one observation that merujuknya in
  "hipotesis_ids", with status matching evidence that found.
- [10] schema: add in root `"template_version": "string", "mode":
  "PANGGILAN_1"`; add in observation and finding `"locus": "string",
  "hipotesis_ids": ["HIP-01"]`.

## Template verification targeted (new)

- [0] template: {{v}} | mode: Verification
- [1] You check ONE finding that only diajukan by partial judge.
  Task You: buktikan finding this with evidence below, or tarik.
- [2] {{aturan data, butir 1-7}} — [3] {{rubrik, definisi severity,
  kriteria terkait, jangkar}}
- [4] Finding: criterion {{kriteria_id}}, locus {{locus}}. Scenario that
  diajukan: {{skenario}}. Evidence: {{isi EV asli}}. Limit terkait: {{EV
  dokumentasi di locus}}.
- [5] Jawab: "kokoh" (scenario can is traced from evidence to failure
  without assumption that no in evidence — write chain its evidence); "tarik"
  (evidence showing scenario not occur — quote evidence its rival);
  "ambiguous" (evidence not enough for its second — sebut informasi that
  less). Do not judge severity if its answer "tarik".
- [10] {"template_version","mode","hasil":"kokoh|tarik|ambigu",
  "rantai_bukti","bukti_tandingan_ids","info_kurang","severity"}

## Template call 2 (formalisasi Q3 round 4)

- [0] template: {{v}} | mode: PANGGILAN_2
- [1] You judge severity for list observation. You not see packet
  complete and not write verdict.
- [2] {{aturan data, butir 1, 2, 7}} — [3] {{rubrik utuh, hash sama dengan
  panggilan 1}}
- [4] <observation>{{obs_id, kriteria, locus, EV asli, batasan terkait}}</observation>
- [5] For every observation: criterion_violated, scenario, who_dirugikan,
  inspection limitation a-e, severity, reason_not_more_high,
  need_context.
- [8] Menjawab "not" for criterion_violated is result that valid.
- [10] {"template_version","mode","penilaian":[...]}

## Template arbitrase

- [0] template: {{v}} | mode: ARBITRASE
- [1] Two reasoning different about one observation. You not tahu its origin.
  Pilih that matching rubric and evidence.
- [2] {{aturan data, butir 1, 2, 7}} — [3] {{rubrik, kriteria terkait,
  jangkar}}
- [4] Evidence: {{EV}} — Reasoning X: {{...}} — Reasoning Y: {{...}}
- [5] Check every step second reasoning toward evidence. Reasoning that
  using assumption without evidence lose. If its second bertumpu at assumption that
  cannot checked, jawab TIDAK_DAPAT_DIPUTUSKAN.
- [10] {"template_version","mode","pilihan":"X|Y|TIDAK_DAPAT_DIPUTUSKAN",
  "langkah_gagal":"...","severity_terpilih":"..."}
