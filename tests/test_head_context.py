#!/usr/bin/env python3
"""Context file head at package check: specification whole, block blind still blind.

Pengukuran check-loop round 1 shows defect package by concrete:
docstring that no changed only until toward judge sebatas three line
context hunk, plus potongannya can cut sentence at middle until
meaning terbalik. Package check now carry content full file that
changed. Test at here menjaga three sisinya sekaligus: specification that
jauh origin hunk correct-correct until, content that held at diff no
leaks through context, plus context no into run citation new,
because findings still required touches line that changed.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import judge  # noqa: E402

ENV = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "u@c",
       "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "u@c",
       "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True, env=ENV).stdout.strip()


class Dasar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"; self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        # Clause kuncinya jauh at above badannya, becomes context hunk three
        # line no will ever membawanya.
        (self.repo / "code.py").write_text(
            'def rata(list):\n'
            '    """Rata-rata list, dibagi banyaknya data,\n'
            '    non banyaknya data dikurangi one.\n'
            '\n'
            '    Domain: list non empty.\n'
            '    """\n'
            '    total = 0\n'
            '    for x in list:\n'
            '        total += x\n'
            '    n = len(list)\n'
            '    return 0\n')
        self.base = self.commit("stub")

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, message):
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", message)
        return git(self.repo, "rev-parse", "HEAD")

    def package(self, head):
        evidence = judge.make_evidence(self.repo, self.base, head, None)
        context = judge._context_head(self.repo, self.base, head)
        return (judge.make_prompt_check(self.base, head, "message", evidence,
                                       context), evidence, context)

    def override_body(self):
        p = self.repo / "code.py"
        p.write_text(p.read_text().replace("return 0", "return total / n"))
        return self.commit("implementasikan rata")


class TestContentFull(Dasar):
    def test_docstring_jauh_origin_hunk_until_whole(self):
        head = self.override_body()
        p, evidence, context = self.package(head)
        clause = "non banyaknya data dikurangi one."
        self.assertNotIn(clause, "\n".join(b["content"] for b in evidence))
        self.assertIn(clause, p)
        self.assertIn("CONTEXT FILE HEAD", p)
        self.assertLess(p.index("CONTEXT FILE HEAD"), p.index("## EVIDENCE"))
        self.assertIn('|     """Rata-rata list', p)

    def test_prompt_mewajibkan_inspection_per_clause(self):
        p, _, _ = self.package(self.override_body())
        for required in ("SPECIFICATION INSPECTION BEFORE AN EMPTY LIST",
                      "clause by clause",
                      "each accepted input form",
                      "An empty list is valid only when every clause"):
            self.assertIn(required, p)

    def test_citation_only_at_context_still_rejected(self):
        head = self.override_body()
        _, evidence, _ = self.package(head)
        findings = (f"Range: {self.base}..{head}\n"
                  'T1 — [K-CODE-01] [EV-01] Blocker citation: '
                  '"    non banyaknya data dikurangi one."\n')
        result = judge._parse_judge_check(findings, "T1: pembaginya wrong.\n",
                                      self.base, head, evidence)
        self.assertEqual([t["tier"] for t in result["findings"]],
                         ["REJECTED"])

    def test_file_new_plus_test_included_whole(self):
        (self.repo / "new.py").write_text("X = 1\n" * 1 + "Y = 2\n")
        head = self.commit("add new")
        _, _, context = self.package(head)
        x = next(x for x in context["file"] if x["path"] == "new.py")
        self.assertEqual(x["content"], "X = 1\nY = 2\n")


class TestThatHeld(Dasar):
    def test_binary_non_utf8_plus_lfs_no_leaks(self):
        (self.repo / "a.bin").write_bytes(b"SECRET-BINARY\x00\x01")
        (self.repo / "b.txt").write_bytes(b"SECRET-UTF8 \xff\xfe\n")
        (self.repo / "c.dat").write_text(
            "version https://git-lfs.github.com/spec/v1\n"
            "oid sha256:" + "a" * 64 + "\nsize 123\n")
        head = self.commit("add file")
        p, evidence, context = self.package(head)
        for x in context["file"]:
            self.assertIsNone(x["content"], x)
        self.assertNotIn("SECRET-BINARY", p.split("## EVIDENCE")[0]
                         .split("CONTEXT FILE HEAD")[1])
        blind = judge._block_blind(evidence, context)
        self.assertTrue(blind["binary"] and blind["non_utf8"]
                        and blind["pointer_lfs"])
        self.assertFalse(blind["context_terlalu_large"])

    def test_delete_rename_pure_plus_symlink_non_kebutaan(self):
        (self.repo / "old.txt").write_text("content still\n")
        (self.repo / "buang.txt").write_text("pergi\n")
        self.base = self.commit("siapkan")
        git(self.repo, "mv", "old.txt", "new.txt")
        (self.repo / "buang.txt").unlink()
        os.symlink("code.py", self.repo / "tautan")
        head = self.commit("move delete tautan")
        _, evidence, context = self.package(head)
        sebab = {x["path"]: x["sebab"] for x in context["file"]}
        self.assertIn("no changed", sebab["new.txt"])
        self.assertIn("deleted", sebab["buang.txt"])
        self.assertIn("symlink", sebab["tautan"])
        self.assertFalse(judge._block_blind(evidence, context)
                         ["context_terlalu_large"])

    def test_total_exceeds_limit_held_seluruhnya_plus_holds_zero(self):
        (self.repo / "x.py").write_text("# " + "x" * 80 + "\n")
        (self.repo / "y.py").write_text("# " + "y" * 80 + "\n")
        head = self.commit("two file")
        with mock.patch.object(judge, "LIMIT_CONTEXT_HEAD", 100):
            context = judge._context_head(self.repo, self.base, head)
            evidence = judge.make_evidence(self.repo, self.base, head, None)
            blind = judge._block_blind(evidence, context)
            judge_result = {"judge": "test", "status_read": "OK", "findings": [],
                     "error": [], "narrative_held": False,
                     "narrative_non_terklasifikasi": []}
            merge = judge._merge_check(judge_result, {"status": "PASSES_BOTH"},
                                       blind, {})
        self.assertTrue(context["terlalu_large"])
        self.assertTrue(all(x["content"] is None for x in context["file"]))
        self.assertEqual(merge["code_exit"], 10)

    def test_one_file_raksasa_no_read_plus_holds(self):
        (self.repo / "large.py").write_text("# " + "z" * 500 + "\n")
        (self.repo / "small.py").write_text("A = 1\n")
        head = self.commit("large small")
        original, blob_read = judge.git, []
        def mata(repo, *a, **k):
            if a[:2] == ("cat-file", "blob"):
                blob_read.append(a[2])
            return original(repo, *a, **k)
        with mock.patch.object(judge, "LIMIT_CONTEXT_HEAD", 100), \
                mock.patch.object(judge, "git", mata):
            context = judge._context_head(self.repo, self.base, head)
        # Only blob small.py that read; size large.py already cukup
        # purpose reject before content dimuat.
        self.assertEqual(len(blob_read), 1)
        per = {x["path"]: x for x in context["file"]}
        self.assertTrue(context["terlalu_large"])
        self.assertIsNone(per["large.py"]["content"])
        self.assertIn("non cut", per["large.py"]["sebab"])
        self.assertEqual(per["small.py"]["content"], "A = 1\n")


if __name__ == "__main__":
    unittest.main()
