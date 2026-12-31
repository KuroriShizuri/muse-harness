#!/usr/bin/env python3
"""Regression lintas platform origin CI Windows first (20 Desember 2026).

Failure aslinya 45 fail plus 4 error, hampir all one root:
Python at Windows mewarisi cp1252, becomes prompt plus warning that
contains marker ⟨0xNN⟩ falls using UnicodeEncodeError, while
file that written without encoding tersimpan like cp1252 plus
rejected tool like non UTF-8. Test at here forces locale narrow
that through PYTHONIOENCODING, becomes regresinya tertangkap at Linux also,
non only when runner Windows kebetulan run.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import judge  # noqa: E402

JUDGE = Path(__file__).resolve().parent.parent / "judge.py"
ENV = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example",
       "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example",
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True, encoding="utf-8",
                          env=ENV).stdout.strip()


class TestPlatform(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        (self.repo / "a.py").write_bytes(b"x = 1\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "start")
        self.base = git(self.repo, "rev-parse", "HEAD")
        # Byte non UTF-8 valid: buktinya contains marker ⟨0xe9⟩.
        (self.repo / "a.py").write_bytes(b"x = 'caf\xe9'\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "non utf8")
        self.head = git(self.repo, "rev-parse", "HEAD")

    def tearDown(self):
        self.tmp.cleanup()

    def cli_narrow(self, *a):
        """Run CLI using stdout cp1252; restore byte raw."""
        return subprocess.run(
            [sys.executable, str(JUDGE), *a], capture_output=True,
            env={**ENV, "PYTHONIOENCODING": "cp1252"}, cwd=self.tmp.name)

    def test_prompt_no_falls_at_locale_cp1252(self):
        r = self.cli_narrow("package", "--triage", "--repo", str(self.repo),
                            "--base", self.base, "--head", self.head)
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        self.assertIn("⟨0xe9⟩", r.stdout.decode("utf-8"))

    def test_warning_terminal_no_falls_at_locale_cp1252(self):
        t = Path(self.tmp.name) / "t.txt"; n = Path(self.tmp.name) / "n.txt"
        t.write_text(f"Range: {self.base}..{self.head}\nNo present findings.\n",
                     encoding="utf-8", newline="\n")
        n.write_text("Checked.\n", encoding="utf-8", newline="\n")
        r = self.cli_narrow("triage", "--repo", str(self.repo), "--base", self.base,
                            "--head", self.head, "--findings", str(t),
                            "--narrative", str(n), "--judge", "Judge Test")
        self.assertEqual(r.returncode, 6, r.stderr.decode("utf-8", "replace"))
        self.assertIn("⟨0xNN⟩", r.stdout.decode("utf-8"))

    def test_file_output_lf_plus_utf8(self):
        exit = Path(self.tmp.name) / "prompt.txt"
        r = self.cli_narrow("package", "--triage", "--repo", str(self.repo),
                            "--base", self.base, "--head", self.head,
                            "--write", str(exit))
        self.assertEqual(r.returncode, 0, r.stderr.decode("utf-8", "replace"))
        raw = exit.read_bytes()
        self.assertNotIn(b"\r\n", raw)
        raw.decode("utf-8")

    def test_tree_empty_without_dev_null(self):
        self.assertEqual(judge.tree_empty(self.repo),
                         "4b825dc642cb6eb9a060e54bf8d69288fbee4904")

    def test_pipa_putus_no_changes_code_exit(self):
        # EGM Helium: BrokenPipeError that membungkus whole main()
        # changes blocker becomes zero begitu pembacanya stop.
        # Narrative created jauh more large origin buffer pipa so
        # penulisnya correct-correct menabrak pipa that already ditutup.
        t = Path(self.tmp.name) / "t.txt"; n = Path(self.tmp.name) / "n.txt"
        t.write_text(f"Range: {self.base}..{self.head}\nNo present findings.\n",
                     encoding="utf-8", newline="\n")
        n.write_text("Warning that awaiting read.\n" * 20000,
                     encoding="utf-8", newline="\n")
        p = subprocess.Popen(
            [sys.executable, str(JUDGE), "triage", "--repo", str(self.repo),
             "--base", self.base, "--head", self.head, "--findings", str(t),
             "--narrative", str(n), "--judge", "Judge Test"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV,
            cwd=self.tmp.name)
        p.stdout.close()
        error = p.stderr.read().decode("utf-8", "replace"); p.stderr.close()
        self.assertEqual(p.wait(), 6, error)
        self.assertNotIn("Traceback", error)

    def test_version_one_source(self):
        r = subprocess.run([sys.executable, str(JUDGE), "--version"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.stdout.strip(), f"judge-ramping {judge.__version__}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
