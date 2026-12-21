# -*- coding: utf-8 -*-
"""Tes _pelanggaran_penjaga_loop untuk metadata tanpa baris.

Tes ini dijalankan dengan: python3 -m unittest tests.test_v4_penjaga -v
Dari kanvas-v4/, membangun repo git sementara untuk reproduksi.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
import subprocess
import shutil

# Impor judge untuk akses langsung fungsi
sys.path.insert(0, str(Path(__file__).parent.parent))
import judge


class TestPenjagaMetadata(unittest.TestCase):
    """Tes _pelanggaran_penjaga_loop: chmod, typechange, berkas kosong."""

    def setUp(self):
        """Buat repo git sementara untuk setiap tes."""
        self.tmpdir = tempfile.mkdtemp(prefix="judge-penjaga-test-")
        self.kerja = Path(self.tmpdir) / "repo"
        self.kerja.mkdir()
        self._git("init")
        self._git("config", "user.email", "test@test.local")
        self._git("config", "user.name", "Test")

    def tearDown(self):
        """Hapus repo sementara."""
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _git(self, *args, **kw):
        """Jalankan perintah git di kerja."""
        wajib = kw.pop("wajib", True)
        env = kw.pop("env", os.environ.copy())
        env.update({
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@test.local",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@test.local",
            "GIT_CONFIG_GLOBAL": "/dev/null",
        })
        r = subprocess.run(
            ["git", "-C", str(self.kerja)] + list(args),
            capture_output=True, text=True, env=env, **kw
        )
        if wajib and r.returncode != 0:
            raise RuntimeError(f"git {args} gagal: {r.stderr}")
        return r
    
    def _hash_object(self, content):
        """Hash konten dan simpan ke object store."""
        # Gunakan echo + git hash-object -w --stdin
        r = subprocess.run(
            ["git", "-C", str(self.kerja), "hash-object", "-w", "--stdin"],
            input=content, text=True, capture_output=True,
            env={
                "GIT_CONFIG_GLOBAL": "/dev/null",
                "GIT_AUTHOR_NAME": "Test",
                "GIT_AUTHOR_EMAIL": "test@test.local",
                "GIT_COMMITTER_NAME": "Test",
                "GIT_COMMITTER_EMAIL": "test@test.local",
            }
        )
        if r.returncode != 0:
            raise RuntimeError(f"hash-object failed: {r.stderr}")
        return r.stdout.strip()

    def _commit(self, files_dict, msg):
        """Buat commit dengan berkas dari dict {path: content}."""
        for path, content in files_dict.items():
            p = self.kerja / path
            p.parent.mkdir(parents=True, exist_ok=True)
            if content is None:
                p.unlink(missing_ok=True)
            else:
                p.write_text(content, encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-m", msg)

    def _get_hash(self, ref):
        """Dapatkan commit hash dari ref."""
        r = self._git("rev-parse", ref)
        return r.stdout.strip()

    def _make_executable(self, path):
        """Buat berkas executable menggunakan git update-index."""
        rel_path = str(Path(path).relative_to(self.kerja))
        self._git("update-index", "--chmod=+x", rel_path)
        self._git("commit", "-m", f"chmod +x {rel_path}")

    def _make_symlink(self, link_path, target):
        """Buat symlink menggunakan git plumbing."""
        rel_path = str(Path(link_path).relative_to(self.kerja))
        # Hitung SHA dari target blob
        target_sha = self._git("hash-object", "-w", str(target)).stdout.strip()
        # Update index dengan symlink (mode 120000)
        self._git("update-index", "--add", "--cacheinfo",
                 f"120000,{target_sha},{rel_path}")
        self._git("commit", "-m", f"add symlink {rel_path}")

    def _make_regular_file_from_symlink(self, path, content):
        """Ubah symlink menjadi file regular."""
        rel_path = str(Path(path).relative_to(self.kerja))
        # Hitung SHA dari konten baru
        content_sha = self._git("hash-object", "-w", "-", input=content).stdout.strip()
        # Update index dengan file biasa (mode 100644)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100644,{content_sha},{rel_path}")
        self._git("commit", "-m", f"typechange {rel_path}")


    def test_chmod_plus_x_ditolak(self):
        """Perubahan mode +x pada berkas yang ada adalah keputusan manusia."""
        # Commit 0: berkas normal (100644)
        rel_path = "script.sh"
        content = "#!/bin/bash\necho 'hello'"
        content_sha = self._hash_object(content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100644,{content_sha},{rel_path}")
        self._git("commit", "-m", "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_awal): awal loop, berkas masih 100644
        sebelum = base

        # Commit 2 (calon): ubah mode +x (dari 100644 ke 100755)
        content_sha = self._hash_object(content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100755,{content_sha},{rel_path}")
        self._git("commit", "-m", "make executable")
        calon = self._get_hash("HEAD")

        tes_sebelum = {"berkas": {}}
        tes_sesudah = {"berkas": {}}
        perintah_tes = ["python3", "-m", "unittest", "discover"]
        berkas_asli = set()

        hasil = judge._pelanggaran_penjaga_loop(
            str(self.kerja), base, sebelum, calon,
            tes_sebelum, tes_sesudah, perintah_tes, berkas_asli
        )

        self.assertIsNotNone(hasil, "chmod +x harus ditolak")
        self.assertIn("mode", hasil.lower(), "Pesan harus menyebut mode")

    def test_chmod_minus_x_ditolak(self):
        """Perubahan mode -x pada berkas adalah keputusan manusia."""
        # Commit 0: berkas executable
        rel_path = "script.sh"
        content = "#!/bin/bash\necho 'hello'"
        content_sha = self._hash_object(content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100755,{content_sha},{rel_path}")
        self._git("commit", "-m", "init with exec")
        base = self._get_hash("HEAD")

        # Commit 1 (head_awal)
        sebelum = base
        
        # Commit 2 (calon): ubah mode -x (remove executable bit)
        content_sha = self._hash_object(content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100644,{content_sha},{rel_path}")
        self._git("commit", "-m", "make non-executable")
        calon = self._get_hash("HEAD")

        tes_sebelum = {"berkas": {}}
        tes_sesudah = {"berkas": {}}
        perintah_tes = ["python3", "-m", "unittest", "discover"]
        berkas_asli = set()

        hasil = judge._pelanggaran_penjaga_loop(
            str(self.kerja), base, sebelum, calon,
            tes_sebelum, tes_sesudah, perintah_tes, berkas_asli
        )

        self.assertIsNotNone(hasil, "chmod -x harus ditolak")

    def test_typechange_symlink_to_file_ditolak(self):
        """Perubahan tipe symlink->berkas adalah keputusan manusia."""
        # Commit 0: target file
        self._commit({
            "target.txt": "target content",
        }, "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_awal): symlink ke target.txt
        rel_path = "link.py"
        target_content = "target content"
        target_sha = self._hash_object(target_content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"120000,{target_sha},{rel_path}")
        self._git("commit", "-m", "add symlink")
        sebelum = self._get_hash("HEAD")

        # Commit 2 (calon): ubah symlink menjadi file biasa
        file_content = "regular file content"
        file_sha = self._hash_object(file_content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100644,{file_sha},{rel_path}")
        self._git("commit", "-m", "symlink to file")
        calon = self._get_hash("HEAD")

        tes_sebelum = {"berkas": {}}
        tes_sesudah = {"berkas": {}}
        perintah_tes = ["python3", "-m", "unittest", "discover"]
        berkas_asli = set()

        hasil = judge._pelanggaran_penjaga_loop(
            str(self.kerja), base, sebelum, calon,
            tes_sebelum, tes_sesudah, perintah_tes, berkas_asli
        )

        self.assertIsNotNone(hasil, "typechange harus ditolak")
        self.assertIn("tipe", hasil.lower(), "Pesan harus menyebut tipe")

    def test_empty_init_py_baru_ditolak(self):
        """__init__.py kosong baru di bawah direktori adalah keputusan manusia."""
        # Commit 0: direktori kosong
        self._commit({
            "pkg/__init__.py": "",
            "pkg/mod.py": "def f(): pass",
        }, "init")
        base = self._get_hash("HEAD")
        sebelum = base

        # Commit 2 (calon): tambah __init__.py kosong baru di sub-dir
        self._commit({
            "pkg/sub/__init__.py": "",
            "pkg/sub/util.py": "def g(): pass",
        }, "add sub with init")
        calon = self._get_hash("HEAD")

        tes_sebelum = {"berkas": {}}
        tes_sesudah = {"berkas": {}}
        perintah_tes = ["python3", "-m", "unittest", "discover"]
        berkas_asli = set()

        hasil = judge._pelanggaran_penjaga_loop(
            str(self.kerja), base, sebelum, calon,
            tes_sebelum, tes_sesudah, perintah_tes, berkas_asli
        )

        self.assertIsNotNone(hasil, "empty __init__.py baru harus ditolak")
        self.assertIn("__init__", hasil, "Pesan harus menyebut __init__.py")

    def test_empty_code_file_baru_ditolak(self):
        """Berkas kode kosong baru (non-__init__) adalah keputusan manusia."""
        # Commit 0: berkas kosong
        self._commit({
            "data.txt": "",
        }, "init")
        base = self._get_hash("HEAD")
        sebelum = base

        # Commit 2 (calon): tambah berkas kode kosong baru
        self._commit({
            "empty.py": "",
        }, "add empty python")
        calon = self._get_hash("HEAD")

        tes_sebelum = {"berkas": {}}
        tes_sesudah = {"berkas": {}}
        perintah_tes = ["python3", "-m", "unittest", "discover"]
        berkas_asli = set()

        hasil = judge._pelanggaran_penjaga_loop(
            str(self.kerja), base, sebelum, calon,
            tes_sebelum, tes_sesudah, perintah_tes, berkas_asli
        )

        self.assertIsNotNone(hasil, "empty code file baru harus ditolak")
        self.assertIn("kosong", hasil.lower(), "Pesan harus menyebut kosong")

    def test_gitkeep_kosong_diizinkan(self):
        """Berkas .gitkeep kosong diizinkan (bukan kode)."""
        # Commit 0
        self._commit({
            "dir/.gitkeep": "",
        }, "init")
        base = self._get_hash("HEAD")
        sebelum = base

        # Commit 2 (calon): tambah .gitkeep baru
        self._commit({
            "dir2/.gitkeep": "",
        }, "add gitkeep")
        calon = self._get_hash("HEAD")

        tes_sebelum = {"berkas": {}}
        tes_sesudah = {"berkas": {}}
        perintah_tes = ["python3", "-m", "unittest", "discover"]
        berkas_asli = set()

        hasil = judge._pelanggaran_penjaga_loop(
            str(self.kerja), base, sebelum, calon,
            tes_sebelum, tes_sesudah, perintah_tes, berkas_asli
        )

        self.assertIsNone(hasil, ".gitkeep kosong harus diizinkan")

    def test_rename_murni_ditolak(self):
        """Rename murni modul adalah keputusan manusia."""
        # Commit 0
        self._commit({
            "old.py": "def f(): pass",
        }, "init")
        base = self._get_hash("HEAD")
        sebelum = base

        # Commit 2 (calon): rename
        # Gunakan git mv untuk rename yang terdeteksi
        self._git("mv", "old.py", "new.py")
        self._git("commit", "-m", "rename")
        calon = self._get_hash("HEAD")

        tes_sebelum = {"berkas": {}}
        tes_sesudah = {"berkas": {}}
        perintah_tes = ["python3", "-m", "unittest", "discover"]
        berkas_asli = set()

        hasil = judge._pelanggaran_penjaga_loop(
            str(self.kerja), base, sebelum, calon,
            tes_sebelum, tes_sesudah, perintah_tes, berkas_asli
        )

        self.assertIsNotNone(hasil, "rename murni harus ditolak")
        self.assertIn("pindah", hasil.lower(), "Pesan harus menyebut pindah/rename")

    def test_kode_baru_dengan_isi_diizinkan(self):
        """Berkas kode baru dengan isi (tidak kosong) diizinkan."""
        # Commit 0
        self._commit({
            "init.py": "x = 1",
        }, "init")
        base = self._get_hash("HEAD")
        sebelum = base

        # Commit 2 (calon): tambah berkas kode baru dengan isi
        self._commit({
            "new.py": "def new_func(): return 42",
        }, "add new code")
        calon = self._get_hash("HEAD")

        tes_sebelum = {"berkas": {}}
        tes_sesudah = {"berkas": {}}
        perintah_tes = ["python3", "-m", "unittest", "discover"]
        berkas_asli = set()

        hasil = judge._pelanggaran_penjaga_loop(
            str(self.kerja), base, sebelum, calon,
            tes_sebelum, tes_sesudah, perintah_tes, berkas_asli
        )

        self.assertIsNone(hasil, "berkas kode baru dengan isi harus diizinkan")


if __name__ == "__main__":
    unittest.main()
