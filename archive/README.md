**ADVISORY, UNMAINTAINED, DO NOT USE AS A GATE. A markdown blocker in this code can slip through without an error (fail-open). For history and comparison only. The active tool is at the repository root.**

# Archive

This directory holds history, not a tool that may be used.

`muse-harness-advisory/` is the old muse-harness tree at
`97a7cad` (tag `legacy-final`), moved intact except for four files
neutralized at archiving time: the advisory warning on the first line
of its README, the skill renamed without trigger frontmatter, the
disabled Rust binary, and the quickstart label, so that the git
history and the contents of its reports remain traceable. Its status
is **advisory, not a production gate**: its default parser can skip a
blocker the judge wrote outside the narrow line format, including
ordinary markdown forms, and such a response can come back VALID with
no warning if the rest of the response carries it to VALID. The README
inside this archive states its requirements and limits in full; that
wording was not softened when the trees were merged.

The active tool is at the repository root: `judge.py`, with triage as
the main use and the old scoring mode, whose negative result must be
read first. No active path, example, test, or CI at the repository
root calls this archive code; the only thing that runs it is
`reports/verify_merge.py`, which proves this advisory label by showing
that the fail-open is still there. Its old skill was renamed to
`SKILL-ARCHIVE.md` without trigger frontmatter and its Rust binary was
disabled, so that nothing finds them as an active tool. Do not install
a skill, script, or workflow from this archive as a running tool.
