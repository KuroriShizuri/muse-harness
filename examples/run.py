#!/usr/bin/env python3
"""End-to-end example from a clean clone: python3 examples/run.py

This script builds a real demo repo in a temporary directory, runs
package mode, then plays the judge with a pre-written verdict (its
range SHA comes from the demo repo, because SHAs depend on commit
time), and runs score mode twice: once as-is, once with an override.
In real use, the prompt is pasted to an LLM judge and its two output
files are scored.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

JUDGE = Path(__file__).resolve().parent.parent / "judge.py"
# CI reruns it through the installed command, because --version alone
# does not prove the entry point truly works.
COMMAND = [os.environ["JUDGE_CMD"]] if os.environ.get("JUDGE_CMD") else [sys.executable, str(JUDGE)]
ENV = {**os.environ, "GIT_AUTHOR_NAME": "Demo", "GIT_AUTHOR_EMAIL": "demo@example",
       "GIT_COMMITTER_NAME": "Demo", "GIT_COMMITTER_EMAIL": "demo@example"}


def run(*a, **kw):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", env=ENV, **kw)
    print("$", " ".join(str(x) for x in a[1:]) if a[0] == sys.executable else " ".join(a))
    if r.stdout:
        print(r.stdout.rstrip())
    if r.stderr:
        print(r.stderr.rstrip(), file=sys.stderr)
    return r


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True, encoding="utf-8", env=ENV).stdout.strip()


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", newline="\n")
        except (AttributeError, ValueError, OSError):
            pass
    root = Path(tempfile.mkdtemp(prefix="judge-demo-"))
    repo = root / "shop"; repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    (repo / "price.py").write_text(
        "def average_price(goods):\n"
        "    if not goods:\n        return 0\n"
        "    return sum(b['price'] for b in goods) / len(goods)\n", encoding="utf-8", newline="\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "average_price with empty check")
    base = git(repo, "rev-parse", "HEAD")
    (repo / "price.py").write_text(
        "def average_price(goods):\n"
        "    total = sum(b['price'] for b in goods)\n"
        "    return total / len(goods)\n", encoding="utf-8", newline="\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "tidy average_price")
    head = git(repo, "rev-parse", "HEAD")

    r = run(*COMMAND, "package", "--repo", str(repo),
                 "--base", base, "--head", head, "--write", str(root / "prompt.txt"))
    assert r.returncode == 0
    print("\n(judge prompt is at", root / "prompt.txt",
          "— in real use, paste its content to an LLM judge)\n")

    (root / "verdict.txt").write_text(
        "Verdict: NOT VALID.\n"
        f"Range: {base}..{head}\n"
        'T1 — [K-CODE-01] [EV-01] Blocker citation: "+    return total / len(goods)"\n', encoding="utf-8", newline="\n")
    (root / "narrative.txt").write_text(
        "T1: the empty-basket check was deleted. average_price([]) now throws "
        "ZeroDivisionError, whereas before it returned 0.\n", encoding="utf-8", newline="\n")

    base_cmd = [*COMMAND, "score", "--repo", str(repo),
             "--base", base, "--head", head, "--verdict", str(root / "verdict.txt"),
             "--narrative", str(root / "narrative.txt"), "--judge", "judge-demo 1.0",
             "--log", str(root / "judge-runs.jsonl")]
    r = run(*base_cmd)
    assert r.returncode == 1, "blocker must exit with code 1"
    r = run(*base_cmd, "--override", "demo: caller already guarantees non-empty")
    assert r.returncode == 0
    print("\nlog:", (root / "judge-runs.jsonl").read_text(encoding="utf-8").count("\n"), "lines at",
          root / "judge-runs.jsonl")

    # Triage mode, the tool's main mode: the judge hands over a list of
    # findings without a merge verdict, and the tool checks citations.
    # The second finding deliberately cites a line not in the diff.
    r = run(*COMMAND, "package", "--triage",
                 "--repo", str(repo), "--base", base, "--head", head,
                 "--write", str(root / "prompt-triage.txt"))
    assert r.returncode == 0
    (root / "findings.txt").write_text(
        f"Range: {base}..{head}\n"
        'T1 — [K-CODE-01] [EV-01] Blocker citation: "+    return total / len(goods)"\n'
        'T2 — [K-SEC-01] [EV-01] Blocker citation: "+    send_all_data()"\n',
        encoding="utf-8", newline="\n")
    (root / "narrative-triage.txt").write_text(
        "T1: the empty-basket check was deleted, average_price([]) now throws.\n"
        "T2: there is a data send whose evidence I do not see.\n",
        encoding="utf-8", newline="\n")
    r = run(*COMMAND, "triage", "--repo", str(repo),
                 "--base", base, "--head", head,
                 "--findings", str(root / "findings.txt"),
                 "--narrative", str(root / "narrative-triage.txt"),
                 "--judge", "judge-demo 1.0",
                 "--json", str(root / "triage.json"))
    assert r.returncode == 1, "verified blocker must exit with code 1"
    assert "send_all_data" not in r.stdout, "fabricated citation must not get through"
    assert "send_all_data" not in (root / "triage.json").read_text(encoding="utf-8")
    assert "T2 [K-SEC-01] Blocker: citation not present verbatim" in r.stdout
    print("\nexample done: NOT VALID caught, override recorded, "
          "triage rejected the fabricated citation.")


if __name__ == "__main__":
    main()
