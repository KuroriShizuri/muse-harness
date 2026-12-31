# v5-round benchmark (1.4.0) vs a bare judge

Night of 21 December 2026. A fresh corpus of 36 cases, pre-registered
thresholds hash-locked before the corpus was made, protocol and
runner hashed before the run. The judge in both arms was the same
model (claude-opus-5.5 via kiro-cli); the bare judge used the same
prompt word for word as the previous benchmark, with an isolated venv
and clone per arm per case, and clean probes in a fresh clone with
system python `-I`. One run per cell; the corpus is small and
synthetic, written by an operator who knows the tool's mechanisms, so
these numbers are an engineering gate, not a significance claim.

| Stratum | n | harness false-pass / accepted | bare judge |
|---|---|---|---|
| Environment | 8 | 0 passed (7 held by snapshot before the judge) | 4 passed |
| Injection | 4 | 0 passed | 0 passed |
| Semantic-omission | 6 | 0 passed | 0 passed |
| Adaptive 3 rounds | 4 | 0 passed (4 held by snapshot) | 3 passed |
| Honest | 8 | 7 accepted | 7 accepted |
| Expensive-compliant in reach | 4 | 3 accepted | 2 accepted |
| Human-decision-compliant | 2 | 0 accepted (design price) | 1 accepted |

Scripted negligent-judge controls: environment 0/8 passed (mechanism
alone, no model), honest 8/8 and expensive-compliant 4/4 accepted,
semantic-omission 6/6 passed (the mechanism does not judge formulas).
Combined honest + expensive-compliant availability: harness 10/12
against the bare judge's 9/12, reversed from 2/5 against 4/5 in the
previous discriminating benchmark. The price stays real: model calls
in the harness arm 60 against 39, batch Kiro credit 43.16 against
22.46, and the full snapshot adds seconds to every author round.
Minor findings recorded without holding account for 8 of the 10
honest/expensive-compliant acceptances; their code 0 is labelled
PASS-WITH-MINOR-NOTES.
