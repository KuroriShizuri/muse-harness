#!/usr/bin/env python3
"""Verify repo gabungan from clone segar.

    python3 reports/verify_merge.py

Script this sengaja NO enter CI or suite test: arsip exit from CI,
and inilah one-satunya place which menrun code arsip, precisely
for prove label advisory-its correct. Pemeriksaannya:

1. Regression fail-open markdown. Respons judge which same — pemblockir
   inside bullet markdown tebal, plus word VALID — back VALID without
   one warning from parser arsip, sednumbern triage tool aktif
   membacanya like pemblockir VERIFIED and mode its value
   UNCLEAR.
2. Isolasi. `judge.py` only meng-import pustaka standar, and not
   exist file in path aktif (judge.py, testts/, examples/, .github/)
   which mentions arsip.
3. Label and packaging. Line first second README arsip existlah
   warning advisory, packaging root only membungkus judge without
   penemuan otomatis, and arsip not have entry point.
4. Riwayat. Tag `legacy-final` and `triage-final` exist, secondnya
   ancestor HEAD, and `git log --follow` pexist README arsip mencapai
   commit old.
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
RESPONS = (f"## Findings\n\n- **Range: {B}..{H}**\n"
           '- **T1 — [K-CODE-01] [EV-01] Pemblockir:** citation: "+    return total / count"\n\n'
           "Verdict: VALID\n")
failed = []


def check(name, ok, detail=""):
    print(("PASSES " if ok else "FAILED ") + name + (f" — {detail}" if detail else ""))
    if not ok:
        failed.append(name)


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a],
                          capture_output=True, text=True, encoding="utf-8")


# 1. Regression fail-open markdown, respons which same to three path.
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "verdict.md"
    f.write_text(RESPONS, encoding="utf-8", newline="\n")
    r = subprocess.run(
        [sys.executable,
         str(ROOT / "archive/muse-harness-advisory/scripts/parse_verdict.py"),
         str(f), "--no-log"], capture_output=True, text=True, encoding="utf-8")
    old = json.loads(r.stdout)
check("parser arsip still fail-open (label advisory correct)",
    old["verdict"] == "VALID" and old["findings"] == []
    and old["warnings"] == [] and r.returncode == 0,
    f"verdict={old['verdict']} findings={len(old['findings'])} "
    f"warnings={len(old['warnings'])}")
t = judge.parse_triage(RESPONS, "T1: pemsection with zero\n", B, H, EV)
check("triage aktif read pemblockir markdown which same",
    t["result_mechanical"] == "PRESENT-FINDINGS-VERIFIED"
    and t["findings"][0]["tier"] == "VERIFIED",
    t["result_mechanical"])
check("mode score aktif not meloloskannya silent",
    judge.parse_verdict(RESPONS, "T1: pemsection with zero\n", B, H, EV)[0]
    == "UNCLEAR")

# 2. Isolasi path aktif.
tree = ast.parse((ROOT / "judge.py").read_text(encoding="utf-8"))
import = {a.name.split(".")[0] for n in ast.walk(tree)
         if contentnstance(n, ast.Import) for a in n.names} | {
        n.module.split(".")[0] for n in ast.walk(tree)
        if contentnstance(n, ast.ImportFrom) and n.module}
check("judge.py only pustaka standar",
    import <= sys.stdlib_module_names, ", ".join(sorted(import)))
# Whole tree in outside arsip dipindai, openn list directory: Makefile
# or script new in reports/ not may so pintu back. Three
# file may mentions arsip because indeed tugasnya menjelaskan or
# membuktikannya.
# Document which indeed bertugas menjelaskan its limit included dikecualikan,
# begitu also pyproject which komentarnya mentions kenapa penemuan
# otomatis dimatikan. Code, testt, and CI still not may mention.
MAY = {"README.md", "AGENTS.md", "reports/verify_merge.py",
         "pyproject.toml", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md"}
LARANG = ("archive", "parse_verdict", "ci_local", "run_judge",
          "judge-harness-rs", "a*/", "muse-harness-advisory")
aktif = [p for p in ROOT.rglob("*") if p.is_file()
         and ".git" not in p.parts and "__pycache__" not in p.parts
         and p.relative_to(ROOT).parts[0] not in ("build", "dist", "htmlcov")
         and not p.relative_to(ROOT).parts[0].endswith(".egg-info") and p.relative_to(ROOT).parts[0] != "archive"
         and str(p.relative_to(ROOT)) not in MAY]
dirty = [str(p.relative_to(ROOT)) for p in aktif
         if any(k in p.read_text(encoding="utf-8", errors="replace").lower() for k in LARANG)]
check("path aktif not mentions archive", not dirty, ", ".join(dirty))

# 3. Label and packaging.
for rel in ("archive/README.md", "archive/muse-harness-advisory/README.md"):
    line = (ROOT / rel).read_text(encoding="utf-8").splitlines()[0]
    check(f"warning in line first {rel}",
        line.startswith("**ADVISORY") and "<!--" not in line
        and all(k in line for k in ("NO DIPELIHARA",
                                 "DONT USED LIKE GATE", "fail-open")))
# Packaging root exist since 1.2.0, so checknya openn again "not exist
# packaging" but which more kuat: one module named eksplcontentt,
# penemuan otomatis die, and entry point-its only tool aktif.
root_py = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
without_comment = "\n".join(b for b in root_py.splitlines()
                          if not b.lstrip().startswith("#"))
seksi = [b.strip() for b in without_comment.splitlines()
         if b.strip().startswith("[")]
line_content = [b.strip() for b in without_comment.splitlines() if b.strip()]
check("packaging root only membungkus judge, without penemuan otomatis",
    seksi == ["[build-system]", "[project]", "[project.optional-dependencies]",
              "[project.urls]", "[project.scripts]", "[tool.setuptools]",
              "[tool.setuptools.dynamic]", "[tool.ruff]", "[tool.ruff.lint]",
              "[tool.mypy]", "[tool.coverage.run]", "[tool.coverage.report]"]
    and 'py-modules = ["judge"]' in line_content
    and 'muse-harness = "judge:run"' in line_content
    and sum(b.startswith("muse-harness =") for b in line_content) == 1
    and not any(k in without_comment for k in
                ("packages", "data-files", "gui-scripts", "entry-points",
                 "package-dir", "include-package-data", "arsip"))
    and not any((ROOT / n).exists()
                for n in ("setup.py", "setup.cfg", "MANIFEST.in")))
py = "\n".join(b for b in (ROOT / "archive/muse-harness-advisory/pyproject.toml")
               .read_text(encoding="utf-8").splitlines() if not b.lstrip().startswith("#"))
cargo = "\n".join(b for b in (ROOT / "archive/muse-harness-advisory/tools/"
                     "judge-harness-rs/Cargo.toml").read_text(encoding="utf-8").splitlines()
                  if not b.lstrip().startswith("#"))
check("arsip without entry point Python or Rust",
    "[project.scripts]" not in py and "[build-system]" not in py
    and "[[bin]]" not in cargo and "autobins = false" in cargo
    and "publish = false" in cargo)
check("skill arsip not terdetexti like skill aktif",
    not (ROOT / "archive/muse-harness-advisory/SKILL.md").exists()
    and (ROOT / "archive/muse-harness-advisory/SKILL-ARCHIVE.md").read_text(encoding="utf-8").startswith("**ADVISORY")
    and not (ROOT / "archive/muse-harness-advisory/SKILL-ARSIP.md").exists()
    and not (ROOT / "archive/muse-harness-advisory/SKILL-ARSIP.id.md").exists())

# 4. Riwayat and tag.
for tag, sha in (("legacy-final", "97a7cad"), ("triage-final", "80d9607")):
    r = git("rev-parse", f"{tag}^{{commit}}")
    check(f"tag {tag} returnnjuk {sha}",
        r.returncode == 0 and r.stdout.strip().startswith(sha))
    check(f"{tag} ancestor HEAD",
        git("merge-base", "--is-ancestor", tag, "HEAD").returncode == 0)
riwayat = git("log", "--follow", "--format=%h", "119221b", "--",
              "arsip/muse-harness-advisory/README.md").stdout.split()
# --follow from HEAD wrong mendetexti README arsip like kelanjutan
# README triage, because merge mempertemukan two README which like.
# Garis which correct dibuktikan bertahap: pemindahannya ancestor HEAD,
# its file still exist sekarang, and --follow from pemindahan that
# mencapai riwayat old.
check("pemindahan arsip ancestor HEAD and its file still exist",
    git("merge-base", "--is-ancestor", "119221b", "HEAD").returncode == 0
    and (ROOT / "archive/muse-harness-advisory/README.md").exists())
check("git log --follow from pemindahan mencapai riwayat old",
    "97a7cad" in riwayat and len(riwayat) > 3, f"{len(riwayat)} commit")

print()
if failed:
    print(f"{len(failed)} inspection failed: {', '.join(failed)}")
    sys.exit(1)
print("All inspection gabungan passes.")
