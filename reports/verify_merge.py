#!/usr/bin/env python3
"""Verify the merged repo from a fresh clone.

    python3 reports/verify_merge.py

This script deliberately does NOT enter CI or the test suite: the archive stays out of CI,
and this is the only place that runs archive code, precisely
to prove its advisory label is correct. Its checks:

1. Markdown fail-open regression. The same judge response — a blocker
   inside a bold markdown bullet, plus the word VALID — returns VALID without
   a single warning from the archive parser, whereas the active tool's triage
   reads it as a VERIFIED blocker and its score mode
   UNCLEAR.
2. Isolation. `judge.py` imports only the standard library, and no
   file in the active path (judge.py, tests/, examples/, .github/)
   mentions the archive.
3. Label and packaging. The first line of both archive READMEs is
   the advisory warning, root packaging wraps only judge without
   auto-discovery, and the archive has no entry point.
4. History. The `legacy-final` and `triage-final` tags exist, both are
   ancestors of HEAD, and `git log --follow` on the archive README reaches
   the old commits.
"""

import ast
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import judge  # noqa: E402

B, H = "a" * 40, "b" * 40
EV = [{"id": "EV-01", "type": "diff", "content":
       "diff --git a/x.py b/x.py\n@@ -1,2 +1,2 @@\n"
       " def split(total, count):\n+    return total / count"}]
RESPONSE = (f"## Findings\n\n- **Range: {B}..{H}**\n"
           '- **T1 — [K-CODE-01] [EV-01] Blocker:** citation: "+    return total / count"\n\n'
           "Verdict: VALID\n")
failed = []


def check(name, ok, detail=""):
    print(("PASSES " if ok else "FAILED ") + name + (f" — {detail}" if detail else ""))
    if not ok:
        failed.append(name)


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a],
                          capture_output=True, text=True, encoding="utf-8")


# 1. Markdown fail-open regression, same response to three paths.
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "verdict.md"
    f.write_text(RESPONSE, encoding="utf-8", newline="\n")
    r = subprocess.run(
        [sys.executable,
         str(ROOT / "archive/muse-harness-advisory/scripts/parse_verdict.py"),
         str(f), "--no-log"], capture_output=True, text=True, encoding="utf-8")
    old = json.loads(r.stdout)
check("archive parser still fail-open (advisory label correct)",
    old["verdict"] == "VALID" and old["findings"] == []
    and old["warnings"] == [] and r.returncode == 0,
    f"verdict={old['verdict']} findings={len(old['findings'])} "
    f"warnings={len(old['warnings'])}")
t = judge.parse_triage(RESPONSE, "T1: division by zero\n", B, H, EV)
check("active triage reads the same markdown blocker",
    t["result_mechanical"] == "PRESENT-FINDINGS-VERIFIED"
    and t["findings"][0]["tier"] == "VERIFIED",
    t["result_mechanical"])
check("active score mode does not let it through silently",
    judge.parse_verdict(RESPONSE, "T1: division by zero\n", B, H, EV)[0]
    == "UNCLEAR")

# 2. Active-path isolation.
tree = ast.parse((ROOT / "judge.py").read_text(encoding="utf-8"))
imports = {a.name.split(".")[0] for n in ast.walk(tree)
         if isinstance(n, ast.Import) for a in n.names} | {
        n.module.split(".")[0] for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom) and n.module}
check("judge.py imports only the standard library",
    imports <= sys.stdlib_module_names, ", ".join(sorted(imports)))
# The whole tree outside the archive is scanned, not a directory list: a Makefile
# or a new script in reports/ must not become a back door. Three
# files may mention the archive because their job is to explain or
# prove it.
# Documents whose job is to explain its limits are excluded,
# as is pyproject, whose comments mention why auto-discovery
# is disabled. Code, tests, and CI still must not mention it.
MAY = {"README.md", "AGENTS.md", "reports/verify_merge.py",
         "pyproject.toml", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md"}
FORBIDDEN = ("archive", "parse_verdict", "ci_local", "run_judge",
          "judge-harness-rs", "a*/", "muse-harness-advisory")
active = [p for p in ROOT.rglob("*") if p.is_file()
         and ".git" not in p.parts and "__pycache__" not in p.parts
         and p.relative_to(ROOT).parts[0] not in ("build", "dist", "htmlcov")
         and not p.relative_to(ROOT).parts[0].endswith(".egg-info") and p.relative_to(ROOT).parts[0] != "archive"
         and str(p.relative_to(ROOT)) not in MAY]
dirty = [str(p.relative_to(ROOT)) for p in active
         if any(k in p.read_text(encoding="utf-8", errors="replace").lower() for k in FORBIDDEN)]
check("active path does not mention the archive", not dirty, ", ".join(dirty))

# 3. Label and packaging.
for rel in ("archive/README.md", "archive/muse-harness-advisory/README.md"):
    line = (ROOT / rel).read_text(encoding="utf-8").splitlines()[0]
    check(f"warning on the first line of {rel}",
        line.startswith("**ADVISORY") and "<!--" not in line
        and all(k in line for k in ("UNMAINTAINED",
                                 "DO NOT USE AS A GATE", "fail-open")))
# Root packaging exists since 1.2.0, so the check is no longer "no
# packaging" but stronger: one explicitly named module,
# auto-discovery off, and its entry point is only the active tool.
root_py = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
without_comments = "\n".join(b for b in root_py.splitlines()
                          if not b.lstrip().startswith("#"))
sections = [b.strip() for b in without_comments.splitlines()
         if b.strip().startswith("[")]
content_lines = [b.strip() for b in without_comments.splitlines() if b.strip()]
check("root packaging wraps only judge, without auto-discovery",
    sections == ["[build-system]", "[project]", "[project.optional-dependencies]",
              "[project.urls]", "[project.scripts]", "[tool.setuptools]",
              "[tool.setuptools.dynamic]", "[tool.ruff]", "[tool.ruff.lint]",
              "[tool.mypy]", "[tool.coverage.run]", "[tool.coverage.report]"]
    and 'py-modules = ["judge"]' in content_lines
    and 'muse-harness = "judge:run"' in content_lines
    and sum(b.startswith("muse-harness =") for b in content_lines) == 1
    and not any(k in without_comments for k in
                ("packages", "data-files", "gui-scripts", "entry-points",
                 "package-dir", "include-package-data", "arsip"))
    and not any((ROOT / n).exists()
                for n in ("setup.py", "setup.cfg", "MANIFEST.in")))
py = "\n".join(b for b in (ROOT / "archive/muse-harness-advisory/pyproject.toml")
               .read_text(encoding="utf-8").splitlines() if not b.lstrip().startswith("#"))
cargo = "\n".join(b for b in (ROOT / "archive/muse-harness-advisory/tools/"
                     "judge-harness-rs/Cargo.toml").read_text(encoding="utf-8").splitlines()
                  if not b.lstrip().startswith("#"))
check("archive has no Python or Rust entry point",
    "[project.scripts]" not in py and "[build-system]" not in py
    and "[[bin]]" not in cargo and "autobins = false" in cargo
    and "publish = false" in cargo)
check("archive skill is not detected as an active skill",
    not (ROOT / "archive/muse-harness-advisory/SKILL.md").exists()
    and (ROOT / "archive/muse-harness-advisory/SKILL-ARCHIVE.md").read_text(encoding="utf-8").startswith("**ADVISORY")
    and not (ROOT / "archive/muse-harness-advisory/SKILL-ARSIP.md").exists()
    and not (ROOT / "archive/muse-harness-advisory/SKILL-ARSIP.id.md").exists())

# 4. History and tags.
for tag, sha in (("legacy-final", "97a7cad"), ("triage-final", "80d9607")):
    r = git("rev-parse", f"{tag}^{{commit}}")
    check(f"tag {tag} points to {sha}",
        r.returncode == 0 and r.stdout.strip().startswith(sha))
    check(f"{tag} ancestor HEAD",
        git("merge-base", "--is-ancestor", tag, "HEAD").returncode == 0)
history = git("log", "--follow", "--format=%h", "119221b", "--",
              "archive/muse-harness-advisory/README.md").stdout.split()
# --follow from HEAD wrongly detects the archive README as a continuation of
# the triage README, because the merge brought two similar READMEs together.
# The correct line is proven in stages: the move is an ancestor of HEAD,
# its file still exists now, and --follow from that move
# reaches the old history.
check("archive move is an ancestor of HEAD and its file still exists",
    git("merge-base", "--is-ancestor", "119221b", "HEAD").returncode == 0
    and (ROOT / "archive/muse-harness-advisory/README.md").exists())
check("git log --follow from the move reaches the old history",
    "97a7cad" in history and len(history) > 3, f"{len(history)} commits")

print()
if failed:
    print(f"{len(failed)} checks failed: {', '.join(failed)}")
    sys.exit(1)
print("All merged-repo checks pass.")
