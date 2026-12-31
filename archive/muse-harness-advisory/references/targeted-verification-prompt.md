# Prompt Verification Targeted + Schema Log — from training round 4, session "Harness Training — N=3 Verification" (Opus 5.5)

Used for blocker that appear in 1 from 3 run judge. Setting
call: model judge that same or more strong, temperature 0, context
clean without transkrip run original. Do not sertakan informasi that two run
other not its finding besides sentence "1 from 3" above, so that
verifikator not terdorong for follow reject.

## Prompt verification targeted (text complete)

Placeholder written in `{{...}}`. Selebihnya is sent as is.

```
You is verifikator independent. Task You is check ONE finding blocker that reported by evaluator previous. Finding this only appear in 1 from 3 run evaluation independent, become exists possibility real that finding this keliru. Do not berasumsi finding this correct. Do not pula berasumsi finding this wrong. Check itself toward artifact.

=== CRITERION ===
ID criterion: {{criterion_id}}
Text criterion (exactly):
"""
{{criterion_text}}
"""

=== FINDING THAT CHECKED ===
ID finding: {{finding_id}}
Level keparahan that claimed: BLOCKER
Description finding:
"""
{{finding_description}}
"""
Evidence quote that diajukan evaluator (claimed originate from artifact):
"""
{{quoted_evidence}}
"""
Location that claimed: {{claimed_location}}

=== ARTEFAK ===
"""
{{artifact_content}}
"""

=== INSTRUCTION ===
Kerjakan step-step following in a way sequentially.

1. CEK KUTIPAN. Search evidence quote inside artifact. Report whether quote that appear in a way verbatim, appear with perbedaan (explain perbedaannya), or not found. If not found or maknanya change, finding must not is confirmed based on quote that.

2. CHECK MITIGASI. Search section other from artifact that maybe mencegah problem that, misalnya validation in place other, guard, middleware, default, penanganan error, or documentation that change requirement. Quote every mitigasi that You temukan.

3. BUKTIKAN With SCENARIO KONKRET Or TARIK Back FINDING THAT. Susun one scenario concrete that showing that criterion violated:
- input or condition early that specific (value real, not "input tertentu"),
- step execution or reasoning that can is tracked to line/sentence in artifact,
- result that observed according to artifact,
- result that is required by criterion,
- word or phrase which in text criterion that violated.
If You cannot composing scenario like that only from content artifact and text criterion, You MUST interesting back finding that (RETRACTED). Possibility, kecurigaan, or "praktik that less good" not enough.

4. AMBIGU only may elected if scenario depend at ONE fakta specific that no in artifact (misalnya configuration, version, size data), or if text criterion in a way reasonable own two tafsiran that produce verdict different. Sebutkan fakta or tafsiran that explicitly, and sebutkan what that will its finishing. AMBIGU must not used for evade decision.

5. Value ULANG KEPARAHAN. If violation real but not memenuhi definition blocker (not thwart criterion in a way keseluruhan), confirmation finding with keparahan that is lowered and explain its reason.

=== FORMAT Output ===
Balas Only with JSON following, without text other:
{
  "finding_id": "{{finding_id}}",
  "quote_check": {
    "status": "VERBATIM" | "ALTERED" | "NOT_FOUND",
    "located_at": "<lokasi aktual atau null>",
    "difference": "<jelaskan jika ALTERED, selain itu null>"
  },
  "mitigations_found": [
    {"quote": "<kutipan verbatim>", "location": "<lokasi>", "neutralizes_finding": true | false}
  ],
  "scenario": {
    "input_or_precondition": "<nilai konkret>",
    "steps": ["<langkah 1 + rujukan lokasi>", "..."],
    "observed_result": "<...>",
    "required_result": "<...>",
    "violated_criterion_phrase": "<frasa persis dari teks kriteria>"
  } | null,
  "verdict": "CONFIRMED" | "RETRACTED" | "AMBIGUOUS",
  "severity_after": "BLOCKER" | "MAJOR" | "MINOR" | null,
  "missing_fact_or_interpretation": "<must if AMBIGUOUS, besides that null>",
  "resolution_needed": "<must if AMBIGUOUS: what that will its decide>",
  "rationale": "<maksimal 5 sentence>"
}

Rule consistency:
- CONFIRMED mensyaratkan quote_check.status = VERBATIM (or ALTERED without change makna), scenario not null, and no mitigasi with neutralizes_finding = true.
- RETRACTED mensyaratkan scenario = null Or exists mitigasi that menetralkan Or quote_check.status = NOT_FOUND.
- AMBIGUOUS mensyaratkan missing_fact_or_interpretation not null.
```

## Standar evidence per result

| Result | Requirement that must terpenuhi all |
|---|---|
| Mengonfirmasi | Quote found verbatim in location that can appointed. Exists scenario with input concrete that path its execution can is tracked to artifact. Its result violating phrase tertentu in criterion. No mitigasi in section other artifact. |
| Reject | Enough one from this: quote no or maknanya change, exists mitigasi that menetralkan problem, criterion actually not require matter that, or scenario concrete cannot is arranged. |
| Ambiguous | Quote valid and scenario reasonable, but its verdict depend at one fakta that disebutkan explicitly and be located outside artifact, or at two tafsiran criterion that same-same reasonable. |

Example mengonfirmasi. Its criterion: "All endpoint /admin/* must reject request without authentication." Quote router.get('/admin/export', exportCsv) found verbatim in routes.js:42. Middleware requireAuth only dipasang at /fire/* (app.js:15), and no guard inside exportCsv. Its scenario: GET /admin/export without header Authorization will run exportCsv and return 200 contains CSV. This violating phrase "must reject request without authentication".

Example reject. Its finding: "SQL injection in function search." Quote that diajukan is query = f"SELECT ... WHERE name = '{term}'". In artifact, line that only exists in tests/fixtures/legacy_example.py. Code production search.py:18 using cursor.execute(sql, (term,)), that already diparameterisasi. Scenario injeksi toward code production cannot is arranged, so that finding ditarik back.

Example ambiguous. Its criterion: "Yard list pesanan must is loaded below 500 ms." Its finding is pattern N+1 query in orders.py:30, and quote that valid. Scenario violation only occur if user own more than around 200 pesanan, temporary artifact not mention size data or pagination. Fakta that missing is limit count pesanan per yard or size data realistis. Matter that can is solved with configuration pagination or data production.

Kebijakan disposisi (pilih one and record in log):

- CONFIRMED: blocker remain valid although only appear in 1 from 3 run.
- RETRACTED: finding discarded from result aggregate. Its note remain is stored.
- AMBIGUOUS: dieskalasi to human. In a way default finding this not block automatic. For criterion security or lose data, fail-closed, yaitu remain block until human decide.

## Pencatatan in run log

Prinsipnya: log bersifat append-only. Line run N=3 never changed.
Verification recorded as record separate that merujuk to line run
that, then result aggregate merujuk to its second.

Field must at record verification:

| Group | Field |
|---|---|
| Identity | verification_id, eval_id (parent batch N=3), timestamp |
| Origin finding | finding_id, source_run_id (run that memunculkannya), finding_fingerprint (hash from criterion_id + location + quote that normalized) |
| Konkordansi | concordance (misalnya "1/3"), other_runs (status in run other: absent or present_lower_severity along with finding_id padanannya), match_method (way mencocokkan finding between run) |
| Reproducibility | artifact_hash, criterion_id, criterion_text_hash, prompt_template_version, prompt_hash (prompt that already dirender), model, temperature, seed if exists |
| Result | quote_check.status, quote_check.located_at, mitigations_found, scenario, verdict, severity_before, severity_after, missing_fact_or_interpretation, rationale |
| Validation | schema_valid, consistency_rules_passed (rule consistency from prompt above), retry_count |
| Disposisi | disposition_policy_version, final_disposition (BLOCKS / DROPPED / ESCALATED / DOWNGRADED), resolved_by (auto / human:<id>), human_decision and human_rationale if dieskalasi |
| Bahan raw | raw_response_ref (path or ID blob response complete), tokens_in, tokens_out, cost |

Relationship with line run N=3 (example):

```
{"type":"judge_run","eval_id":"ev-0412","run_id":"ev-0412-r1","run_index":1,"artifact_hash":"sha256:ab12…","prompt_template_version":"judge-v7","model":"…","findings":[{"finding_id":"f-r1-03","fingerprint":"fp-9c1e","severity":"BLOCKER","criterion_id":"C4"}]}
{"type":"judge_run","eval_id":"ev-0412","run_id":"ev-0412-r2","run_index":2,"artifact_hash":"sha256:ab12…","findings":[]}
{"type":"judge_run","eval_id":"ev-0412","run_id":"ev-0412-r3","run_index":3,"artifact_hash":"sha256:ab12…","findings":[{"finding_id":"f-r3-01","fingerprint":"fp-77aa","severity":"MINOR","criterion_id":"C2"}]}
{"type":"targeted_verification","verification_id":"tv-0412-01","eval_id":"ev-0412","finding_id":"f-r1-03","source_run_id":"ev-0412-r1","finding_fingerprint":"fp-9c1e","concordance":"1/3","other_runs":[{"run_id":"ev-0412-r2","status":"absent"},{"run_id":"ev-0412-r3","status":"absent"}],"match_method":"fingerprint_exact+criterion_id","artifact_hash":"sha256:ab12…","prompt_template_version":"tverify-v2","prompt_hash":"sha256:5f0d…","model":"…","temperature":0,"quote_check":{"status":"VERBATIM","located_at":"routes.js:42"},"mitigations_found":[],"scenario":{"input_or_precondition":"GET /admin/export tanpa header Authorization","steps":["…"],"observed_result":"200 + CSV","required_result":"401/403","violated_criterion_phrase":"wajib menolak request tanpa autentikasi"},"verdict":"CONFIRMED","severity_before":"BLOCKER","severity_after":"BLOCKER","schema_valid":true,"consistency_rules_passed":true,"disposition_policy_version":"disp-v1","final_disposition":"BLOCKS","resolved_by":"auto","raw_response_ref":"blobs/tv-0412-01.json","timestamp":"2026-11-29T10:14:02Z"}
{"type":"aggregate","eval_id":"ev-0412","run_ids":["ev-0412-r1","ev-0412-r2","ev-0412-r3"],"verification_ids":["tv-0412-01"],"blockers":[{"fingerprint":"fp-9c1e","basis":"targeted_verification","verification_id":"tv-0412-01"}],"final_verdict":"FAIL"}
```

Rule so that jejak audit complete:

- Every blocker in record aggregate must have basis, yaitu majority (2/3 or 3/3) or targeted_verification with verification_id. Blocker without basis mean log broken.
- Every finding blocker 1/3 in line judge_run must have exact one record targeted_verification with finding_id that same. If verification is repeated because fail schema, record as record new that menunjuk to record previous through supersedes. Record old do not ditimpa.
- artifact_hash in record verification must equal to hash in third line run. If different, verification that not valid because check artifact that different.
- Decision human for case AMBIGUOUS added as record human_resolution that merujuk to verification_id, then record aggregate new diterbitkan with supersedes that menunjuk to aggregate previous.

With arrangement this, auditor can trace one path: verdict final,
then basis blocker, then record verification (prompt, model, scenario,
evidence), then line run origin and status finding that in two run its other.
