# Harness execution breaker EGM (round 7 Q5 — Opus 5.5, 29 Nov 2026) [Recommendation]

Design, not yet implemented and not yet is tested. Harness this
mengeksekusi input breaker from finding EGM (protokol blind in
`references/egm-blind-brief.md`) and change finding that PROVEN
become test permanent. Requirement format: result_is hoped and result_diduga
finding EGM MUST structured like below — format this change
format finding round 6 Q7; oracle free make finding statused
TIDAK_DAPAT_DIEKSEKUSI with reason oracle_independent.

## Isolation

- Every breaker run in container once-use. Repo dipasang
  read-only at commit that is tested, with directory work in tmpfs that
  can written.
- Limit container: --network none, user non-root, 1 CPU, 1 GB RAM,
  pids-limit 128, without variable environment contains secret, and output
  limited 64 KB.
- If container not available, use bubblewrap or nsjail with
  limit that equivalent.
- Breaker never run in workspace parent.

## Runner per type input

No eval on text free.

| Type | Way execution | Timeout |
|---|---|---|
| call | breaker_runner mengimpor module:function and its call with argument from JSON. Only JSON that may, not ekspresi code | 10 second |
| line_data | Copy file data to tmp, sisipkan or ganti line, then run entrypoint data that registered in profile | 60 second |
| file | Write file to path tmp, then run entrypoint from allowlist profile with path that | 60 second |
| command | Only run if match with templat in breaker_allowlist profile, misalnya cli check {path}. Shell free not dieksekusi | 120 second |

Besides timeout per input, exists limit total 5 minute per finding.

## Oracle structured

So that result can is compared mechanically, format finding EGM from
round 6 Q7 need changed: result_is hoped and result_diduga each
shaped {jenis: sama_dengan|mengandung|exit_code|error_tipe|tidak_error,
nilai}. Oracle that not structured make finding statused
TIDAK_DAPAT_DIEKSEKUSI with reason oracle_independent.

## Status result

| Status | Requirement | Consequence |
|---|---|---|
| PROVEN | Result match with result_diduga and mismatch with result_is hoped at 2 from 2 run, and not occur in commit base | Enter to packet as EV, and dijadikan test permanent |
| TERBUKTI_PRAADA | Same like above, but also fail in commit base | Is sent to judge as observation "bug praada". This not regression from packet this. Buat issue separate. |
| TERBANTAH | Result match with result_is hoped | Not is sent to judge |
| TIDAK_KONKLUSIF | Result mismatch with its second, or different between-run (flaky) | Is sent as HIPOTESIS_REVIEWER, disertai output aktual as EV. Output that itself is evidence its exists behavior that not terduga. |
| TIDAK_DAPAT_DIEKSEKUSI | Reason from list closed: naturalness, in_outside_allowlist, simbol_not_exists, oracle_independent, need_network | Is sent as HIPOTESIS_REVIEWER |
| GAGAL_INFRA | Sandbox fail | Is repeated matching kebijakan Q3 |

## Test permanent

- ID breaker = sha256(canonical(type, target, input that normalized,
  oracle result_is hoped))[:8]. Its normalization: key JSON is sorted,
  whitespace dipangkas, and text normalized NFC.
- Location.
  - Breaker code: tests/breakers/<area>/test_brk_<id>.py.
  - Breaker data: tests/breakers/data/brk_<id>.yaml, that read by one
    test terparametrisasi.
- All breaker is registered as suite breakers in profile, and automatic
  enter MAP.
- Header file contains origin_finding: [..], egm_run, commit, date, and
  criterion.
- Assertion test state behavior that correct (result_is hoped). Become test
  that fail until bug fixed, and failure that that become evidence
  blocker in packet next. Test breaker must not in-xfail.
- Deduplikasi.
  - ID same mean test that same. Test new not made, and
    origin_finding is updated.
  - ID different but target function, type oracle, and fingerprint
    failure (type exception plus frame teratas) same: its second enter
    group_root that same. Second test remain is stored and not deleted
    automatic.

## One breaker prove two finding different

- Test that made only one, with origin_finding contains second finding.
- Locus same and fingerprint failure same: harness mengusulkan
  penggabungan become one finding with two criterion_id. Decision
  penggabungan exists in judge, through EV that mention keterkaitan that.
- Locus different: second finding remain separate, and each merujuk
  EV result execution that same.
- Closure finding is judged itself-itself. Test that pass not automatic
  closing finding second if criterion finding that have aspek other,
  misalnya document that also must fixed.
- Metric (escape, minority capture) is calculated per group_root, so that
  one root problem not is calculated two times. Verdict not terpengaruh,
  because one blocker remain one blocker.
