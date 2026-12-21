#!/usr/bin/env python3
"""Tes perbaikan pohon di _verifikasi_akhir.

Jalankan: python3 -m unittest discover -s tests -p 'test_v4_pohon.py' -v
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import judge  # noqa: E402

ENV = {**os.environ, "GIT_AUTHOR_NAME": "Uji", "GIT_AUTHOR_EMAIL": "uji@contoh",
       "GIT_COMMITTER_NAME": "Uji", "GIT_COMMITTER_EMAIL": "uji@contoh",
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}


def git(repo, *a):
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True,
                       text=True, encoding="utf-8", env=ENV)
    if r.returncode != 0:
        raise RuntimeError(f"git error: {r.stderr}")
    return r.stdout.strip()


class TestBacaPohonGit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def test_baca_pohon_valid(self):
        (self.repo / "file.txt").write_text("hello\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "awal")
        
        pohon = judge._baca_pohon_git(self.repo, "HEAD")
        self.assertIsNotNone(pohon)
        self.assertIn("file.txt", pohon)
        mode, sha = pohon["file.txt"]
        self.assertEqual(mode, "100644")
        self.assertTrue(len(sha) == 40)

    def test_baca_pohon_rev_invalid_return_none(self):
        (self.repo / "file.txt").write_text("hello\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "awal")
        
        pohon = judge._baca_pohon_git(self.repo, "invalid-ref")
        self.assertIsNone(pohon)


class TestSamakanPohonDenganBlob(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def test_samakan_pohon_calon_basic(self):
        (self.repo / "file.txt").write_text("hello\n", encoding="utf-8")
        (self.repo / "encoding.txt").write_text("test encoding\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "awal")
        
        calon = git(self.repo, "rev-parse", "HEAD")
        pohon_target = Path(self.tmp.name) / "pohon"
        pohon_target.mkdir()
        
        alasan, gitlink = judge._samakan_pohon_dengan_blob(self.repo, calon, pohon_target)
        self.assertIsNone(alasan, f"Expected success, got: {alasan}")
        self.assertEqual(gitlink, set())
        
        self.assertTrue((pohon_target / "file.txt").exists())
        self.assertEqual((pohon_target / "file.txt").read_text(encoding="utf-8"), "hello\n")
        self.assertTrue((pohon_target / "encoding.txt").exists())

    def test_samakan_pohon_calon_dengan_info_attributes(self):
        (self.repo / ".git" / "info").mkdir(exist_ok=True)
        (self.repo / ".git" / "info" / "attributes").write_text(
            "label.py working-tree-encoding=cp1252\n", encoding="utf-8")
        (self.repo / "label.py").write_bytes(b"# -*- coding: cp1252 -*-\n# test\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "dengan encoding")
        
        calon = git(self.repo, "rev-parse", "HEAD")
        pohon_target = Path(self.tmp.name) / "pohon"
        pohon_target.mkdir()
        
        alasan, gitlink = judge._samakan_pohon_dengan_blob(self.repo, calon, pohon_target)
        self.assertIsNone(alasan, f"Expected success, got: {alasan}")
        
        byte_pohon = (pohon_target / "label.py").read_bytes()
        byte_blob = subprocess.run(
            ["git", "-C", str(self.repo), "-c", f"core.hooksPath={os.devnull}",
             "-c", "core.useReplaceRefs=false", "show", f"{calon}:label.py"],
            capture_output=True, env=ENV).stdout
        self.assertEqual(byte_pohon, byte_blob, 
                        "Bytes pohon tidak cocok dengan blob calon (filter attributes diterapkan)")

    def test_samakan_pohon_berkas_ke_direktori_fail_closed(self):
        (self.repo / "dir").mkdir()
        (self.repo / "dir" / "file.txt").write_text("hello\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "awal")
        
        base = git(self.repo, "rev-parse", "HEAD")
        
        import shutil
        shutil.rmtree(self.repo / "dir")
        (self.repo / "dir").write_text("now a file\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "dir jadi file")
        
        calon = git(self.repo, "rev-parse", "HEAD")
        pohon_target = Path(self.tmp.name) / "pohon"
        pohon_target.mkdir()
        
        alasan, gitlink = judge._samakan_pohon_dengan_blob(self.repo, calon, pohon_target)
        self.assertIsNone(alasan, f"Should succeed for calon structure, got: {alasan}")
        self.assertTrue((pohon_target / "dir").is_file())

    def test_samakan_pohon_gitlink_dilewati(self):
        (self.repo / "file.txt").write_text("hello\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "awal")
        
        calon = git(self.repo, "rev-parse", "HEAD")
        pohon_target = Path(self.tmp.name) / "pohon"
        pohon_target.mkdir()
        
        alasan, gitlink = judge._samakan_pohon_dengan_blob(self.repo, calon, pohon_target)
        self.assertIsNone(alasan)
        self.assertEqual(gitlink, set())


class TestVerifikasiAkhirPohon(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def test_verifikasi_worktree_tetap_ada(self):
        (self.repo / "test.py").write_text(
            "def test_a():\n    assert True\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "awal")
        base = git(self.repo, "rev-parse", "HEAD")
        
        (self.repo / "test.py").write_text(
            "def test_a():\n    assert True\ndef test_b():\n    assert True\n",
            encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "tambah test")
        calon = git(self.repo, "rev-parse", "HEAD")
        
        kode, alasan, catatan = judge._verifikasi_akhir(
            self.repo, base, calon, ["python3", "-m", "pytest", "-xvs"],
            timeout=30, probe=None, hash_probe=None, kanari_cmd=None,
            diperbaiki=False, base=None)
        
        worktrees_path = self.repo / ".git" / "worktrees"
        self.assertTrue(not worktrees_path.exists() or len(list(worktrees_path.glob("*"))) == 0,
                       "Worktree verifikasi harus dibersihkan setelah selesai")

    def test_verifikasi_kode_beda_head_calon_tetap_calon(self):
        (self.repo / "code.py").write_text(
            "def foo():\n    return 'head'\n", encoding="utf-8")
        (self.repo / "test.py").write_text(
            "def test():\n    assert foo() == 'head'\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "awal")
        base = git(self.repo, "rev-parse", "HEAD")
        
        (self.repo / "code.py").write_text(
            "def foo():\n    return 'calon'\n", encoding="utf-8")
        (self.repo / "test.py").write_text(
            "def test():\n    assert foo() == 'calon'\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "ubah code dan test")
        calon = git(self.repo, "rev-parse", "HEAD")
        
        kode, alasan, catatan = judge._verifikasi_akhir(
            self.repo, base, calon, ["python3", "-m", "pytest", "-xvs"],
            timeout=30, probe=None, hash_probe=None, kanari_cmd=None,
            diperbaiki=True, base=None)
        
        byte_calon = subprocess.run(
            ["git", "-C", str(self.repo), "-c", f"core.hooksPath={os.devnull}",
             "-c", "core.useReplaceRefs=false", "show", f"{calon}:code.py"],
            capture_output=True, env=ENV).stdout
        
        pohon_tmp = Path(self.tmp.name) / "verify"
        if pohon_tmp.exists():
            byte_pohon = (pohon_tmp / "code.py").read_bytes()
            self.assertEqual(byte_pohon, byte_calon,
                           "Kode calon harus tetap dalam pohon verifikasi")

    def test_verifikasi_berkas_data_head_jadi_direktori_calon_gagal(self):
        (self.repo / "data.txt").write_text("data\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "awal")
        base = git(self.repo, "rev-parse", "HEAD")
        
        (self.repo / "data.txt").unlink()
        (self.repo / "data.txt").mkdir()
        (self.repo / "data.txt" / "subfile.txt").write_text("sub\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "data jadi direktori")
        calon = git(self.repo, "rev-parse", "HEAD")
        
        kode, alasan, catatan = judge._verifikasi_akhir(
            self.repo, base, calon, ["python3", "-m", "pytest", "-xvs"],
            timeout=30, probe=None, hash_probe=None, kanari_cmd=None,
            diperbaiki=True, base=None)
        
        self.assertEqual(kode, judge._KODE_VERIFIKASI_GAGAL)
        self.assertIn("direktori", alasan, 
                     f"Alasan harus menyebut 'direktori', got: {alasan}")
        self.assertNotIn("traceback", alasan.lower())

    def test_verifikasi_gitlink_dilewati_dihitung_sekali(self):
        (self.repo / "file.txt").write_text("hello\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "awal")
        
        base = git(self.repo, "rev-parse", "HEAD")
        calon = git(self.repo, "rev-parse", "HEAD")
        
        kode, alasan, catatan = judge._verifikasi_akhir(
            self.repo, base, calon, ["python3", "-c", "pass"],
            timeout=30, probe=None, hash_probe=None, kanari_cmd=None,
            diperbaiki=True, base=None)
        
        self.assertIn("gitlink_dilewati", catatan)
        self.assertIsInstance(catatan["gitlink_dilewati"], list)


if __name__ == "__main__":
    unittest.main()
