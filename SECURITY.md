# Security

Read the threat model first, because it decides what counts as a
vulnerability here. This tool is a triage aid for one operator with a
careless but non-hostile LLM judge. It is not a production gate, not a
multi-user service, and not designed against an attacker. `VALID`
means the judge reported no blocker in a well-formed response, not
that the code is safe.

What is a vulnerability, and please report it:

- A careless blocker reaching the operator as clean, for example a
  real warning in the narrative disappearing or exiting with code 0.
- A fabricated quote rising to the verified tier, or fabricated
  evidence leaking into the operator list, the JSON, or the log.
- A diff that can be hidden from the judge without a marker, through
  git configuration, environment variables, attributes, or file shape.
- Output that can deceive the terminal, for example raw control or
  bidi characters getting through.

What is out of scope, and already written as a limit in the README:
a judge downgrading severity or omitting a finding entirely,
paraphrase and misspelling under the rejected label, binary and
submodule content that is deliberately not judged, ABA races,
malicious symlinks, and an attacker who controls the repo or the
operator's machine. Reports about those are still read, but the answer
is usually documentation, not a new layer.

The code in `archive/` has advisory status and is known fail-open: a
markdown blocker there can pass without warning. That is not a new
finding, and the fix is not to use it.

## Reporting

Use GitHub's [private vulnerability reporting](https://github.com/KuroriShizuri/muse-harness/security/advisories/new),
with a runnable reproducer: the commit range or a script that builds
it, the judge files, and the output you got. One operator maintains
this, so there is no SLA; reports with a reproducer are usually
answered before those without.
