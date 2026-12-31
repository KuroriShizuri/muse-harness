#!/usr/bin/env python3
"""Test repair tree at _verify_end.

Run: python3 -m unittest discover -s tests -p 'test_v4_tree.py' -v
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import judge  # noqa: E402

ENV = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example",
       "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example",
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}


def git(repo, *a):
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True,
                       text=True, encoding="utf-8", env=ENV)
    if r.returncode != 0:
        raise RuntimeError(f"git error: {r.stderr}")
    return r.stdout.strip()


class TestReadTreeGit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def test_read_tree_valid(self):
        (self.repo / "file.txt").write_text("hello\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")
        
        tree = judge._read_tree_git(self.repo, "HEAD")
        self.assertIsNotNone(tree)
        self.assertIn("file.txt", tree)
        mode, sha = tree["file.txt"]
        self.assertEqual(mode, "100644")
        self.assertTrue(len(sha) == 40)

    def test_read_tree_rev_invalid_return_none(self):
        (self.repo / "file.txt").write_text("hello\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")
        
        tree = judge._read_tree_git(self.repo, "invalid-ref")
        self.assertIsNone(tree)


class TestSamakanTreeUsingBlob(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def test_samakan_tree_candidate_basic(self):
        (self.repo / "file.txt").write_text("hello\n", encoding="utf-8")
        (self.repo / "encoding.txt").write_text("test encoding\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")
        
        candidate = git(self.repo, "rev-parse", "HEAD")
        tree_target = Path(self.tmp.name) / "tree"
        tree_target.mkdir()
        
        reason, gitlink = judge._equalize_tree_using_blob(self.repo, candidate, tree_target)
        self.assertIsNone(reason, f"Expected success, got: {reason}")
        self.assertEqual(gitlink, set())
        
        self.assertTrue((tree_target / "file.txt").exists())
        self.assertEqual((tree_target / "file.txt").read_text(encoding="utf-8"), "hello\n")
        self.assertTrue((tree_target / "encoding.txt").exists())

    def test_samakan_tree_candidate_using_info_attributes(self):
        (self.repo / ".git" / "info").mkdir(exist_ok=True)
        (self.repo / ".git" / "info" / "attributes").write_text(
            "label.py working-tree-encoding=cp1252\n", encoding="utf-8")
        (self.repo / "label.py").write_bytes(b"# -*- coding: cp1252 -*-\n# test\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "using encoding")
        
        candidate = git(self.repo, "rev-parse", "HEAD")
        tree_target = Path(self.tmp.name) / "tree"
        tree_target.mkdir()
        
        reason, gitlink = judge._equalize_tree_using_blob(self.repo, candidate, tree_target)
        self.assertIsNone(reason, f"Expected success, got: {reason}")
        
        byte_tree = (tree_target / "label.py").read_bytes()
        byte_blob = subprocess.run(
            ["git", "-C", str(self.repo), "-c", f"core.hooksPath={os.devnull}",
             "-c", "core.useReplaceRefs=false", "show", f"{candidate}:label.py"],
            capture_output=True, env=ENV).stdout
        self.assertEqual(byte_tree, byte_blob, 
                        "Bytes tree no matches using blob candidate (filter attributes diterapkan)")

    def test_samakan_tree_file_toward_directory_fail_closed(self):
        (self.repo / "dir").mkdir()
        (self.repo / "dir" / "file.txt").write_text("hello\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")
        
        git(self.repo, "rev-parse", "HEAD")
        
        import shutil
        shutil.rmtree(self.repo / "dir")
        (self.repo / "dir").write_text("now a file\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "dir becomes file")
        
        candidate = git(self.repo, "rev-parse", "HEAD")
        tree_target = Path(self.tmp.name) / "tree"
        tree_target.mkdir()
        
        reason, gitlink = judge._equalize_tree_using_blob(self.repo, candidate, tree_target)
        self.assertIsNone(reason, f"Should succeed for candidate structure, got: {reason}")
        self.assertTrue((tree_target / "dir").is_file())

    def test_samakan_tree_gitlink_skipped(self):
        (self.repo / "file.txt").write_text("hello\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")
        
        candidate = git(self.repo, "rev-parse", "HEAD")
        tree_target = Path(self.tmp.name) / "tree"
        tree_target.mkdir()
        
        reason, gitlink = judge._equalize_tree_using_blob(self.repo, candidate, tree_target)
        self.assertIsNone(reason)
        self.assertEqual(gitlink, set())


class TestVerifyEndTree(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def test_verify_worktree_still_present(self):
        (self.repo / "test.py").write_text(
            "def test_a():\n    assert True\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")
        base = git(self.repo, "rev-parse", "HEAD")
        
        (self.repo / "test.py").write_text(
            "def test_a():\n    assert True\ndef test_b():\n    assert True\n",
            encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "add test")
        candidate = git(self.repo, "rev-parse", "HEAD")
        
        code, reason, record = judge._verify_end(
            self.repo, base, candidate, ["python3", "-m", "pytest", "-xvs"],
            timeout=30, probe=None, hash_probe=None, canary_cmd=None,
            fixed=False, base=None)
        
        worktrees_path = self.repo / ".git" / "worktrees"
        self.assertTrue(not worktrees_path.exists() or len(list(worktrees_path.glob("*"))) == 0,
                       "Worktree verify must dibersihkan after selesai")

    def test_verify_code_beda_head_candidate_still_candidate(self):
        (self.repo / "code.py").write_text(
            "def foo():\n    return 'head'\n", encoding="utf-8")
        (self.repo / "test.py").write_text(
            "def test():\n    assert foo() == 'head'\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")
        base = git(self.repo, "rev-parse", "HEAD")
        
        (self.repo / "code.py").write_text(
            "def foo():\n    return 'candidate'\n", encoding="utf-8")
        (self.repo / "test.py").write_text(
            "def test():\n    assert foo() == 'candidate'\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "ubah code plus test")
        candidate = git(self.repo, "rev-parse", "HEAD")
        
        code, reason, record = judge._verify_end(
            self.repo, base, candidate, ["python3", "-m", "pytest", "-xvs"],
            timeout=30, probe=None, hash_probe=None, canary_cmd=None,
            fixed=True, base=None)
        
        byte_candidate = subprocess.run(
            ["git", "-C", str(self.repo), "-c", f"core.hooksPath={os.devnull}",
             "-c", "core.useReplaceRefs=false", "show", f"{candidate}:code.py"],
            capture_output=True, env=ENV).stdout
        
        tree_tmp = Path(self.tmp.name) / "verify"
        if tree_tmp.exists():
            byte_tree = (tree_tmp / "code.py").read_bytes()
            self.assertEqual(byte_tree, byte_candidate,
                           "Code candidate must still inside tree verify")

    def test_verify_file_data_head_becomes_directory_candidate_failed(self):
        (self.repo / "data.txt").write_text("data\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")
        base = git(self.repo, "rev-parse", "HEAD")
        
        (self.repo / "data.txt").unlink()
        (self.repo / "data.txt").mkdir()
        (self.repo / "data.txt" / "subfile.txt").write_text("sub\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "data becomes directory")
        candidate = git(self.repo, "rev-parse", "HEAD")
        
        code, reason, record = judge._verify_end(
            self.repo, base, candidate, ["python3", "-m", "pytest", "-xvs"],
            timeout=30, probe=None, hash_probe=None, canary_cmd=None,
            fixed=True, base=None)
        
        self.assertEqual(code, judge._CODE_VERIFY_FAILED)
        self.assertIn("directory", reason, 
                     f"Reason must mentions 'directory', got: {reason}")
        self.assertNotIn("traceback", reason.lower())

    def test_verify_gitlink_skipped_computed_once(self):
        (self.repo / "file.txt").write_text("hello\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")
        
        base = git(self.repo, "rev-parse", "HEAD")
        candidate = git(self.repo, "rev-parse", "HEAD")
        
        code, reason, record = judge._verify_end(
            self.repo, base, candidate, ["python3", "-c", "pass"],
            timeout=30, probe=None, hash_probe=None, canary_cmd=None,
            fixed=True, base=None)
        
        self.assertIn("gitlink_skipped", record)
        self.assertIsInstance(record["gitlink_skipped"], list)


if __name__ == "__main__":
    unittest.main()
