# Kebijakan notifikasi (notification policy) — dirujuk rubric §17.9

Distillation Q8 round 8 (Opus 5.5, 29 Nov 2026). Status: [Recommendation]
as rule operation agent — tempatnya in rule operation §17
SKILL.md, not rubric judge; rubric merujuknya in §17.9. Implementation mechanical: not
exists (rule operation, not code).

## Problem (K-8): notifikasi that not need

Evidence (introspeksi 29 Nov 2026):

- Notifikasi "already done" is sent even though work not yet done —
  user guessing work done, even though still exists that tertunda.
- Notifikasi "already green" is sent even though battery never
  run — user guessing green, even though no evidence.

## Rule (Q8(a), verbatim maknanya)

1. Notifikasi Only is sent if exists result that can is verified —
   not if exists janji.
2. Notifikasi "done" Only if all gate pass (preflight,
   self-test, calibration, EGM, judge Muse) — not if one gate pass.
3. Notifikasi "green" Only if exists log complete with tree SHA —
   not if only exists summary.
4. Notifikasi "VALID" Only if judge Muse independent write VALID — not if
   agent guessing VALID.
5. Notifikasi that wrong (status that ternyata not correct) MUST
   dikoreksi with notifikasi correction — not dibiarkan.

## Channel (Q8(b))

- WhatsApp: monitor + command only — not place work main.
  Balasan fast and short; work heavy way in background.
- Email: result task / notifikasi (Gmail maintainer@example.com).
- Chat main: report complete + manifest + number fresh.

## Self-test

No self-test mechanical — rule operation. Violation recorded
in D-CLAIM if detected in report.
