"""Test _violation_guard_loop purpose metadata without line.

Test this run using: python3 -m unittest tests.test_v4_guard -v
Origin kanvas-v4/, membangun repo git while purpose reproduction.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# Import judge purpose akses directly function
sys.path.insert(0, str(Path(__file__).parent.parent))
import judge


class TestGuardMetadata(unittest.TestCase):
    """Test _violation_guard_loop: chmod, typechange, file empty."""

    def setUp(self):
        """Make repo git while purpose each test."""
        self.tmpdir = tempfile.mkdtemp(prefix="judge-guard-test-")
        self.work = Path(self.tmpdir) / "repo"
        self.work.mkdir()
        self._git("init")
        self._git("config", "user.email", "test@test.local")
        self._git("config", "user.name", "Test")

    def tearDown(self):
        """Delete repo meanwhile."""
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _git(self, *args, **kw):
        """Run command git at work."""
        required = kw.pop("required", True)
        env = kw.pop("env", os.environ.copy())
        env.update({
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@test.local",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@test.local",
            "GIT_CONFIG_GLOBAL": "/dev/null",
        })
        r = subprocess.run(
            ["git", "-C", str(self.work)] + list(args),
            capture_output=True, text=True, env=env, **kw
        )
        if required and r.returncode != 0:
            raise RuntimeError(f"git {args} failed: {r.stderr}")
        return r
    
    def _hash_object(self, content):
        """Hash konten plus simpan toward object store."""
        # Gunakan echo + git hash-object -w --stdin
        r = subprocess.run(
            ["git", "-C", str(self.work), "hash-object", "-w", "--stdin"],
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
        """Make commit using file origin dict {path: content}."""
        for path, content in files_dict.items():
            p = self.work / path
            p.parent.mkdir(parents=True, exist_ok=True)
            if content is None:
                p.unlink(missing_ok=True)
            else:
                p.write_text(content, encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-m", msg)

    def _get_hash(self, ref):
        """Dapatkan commit hash origin ref."""
        r = self._git("rev-parse", ref)
        return r.stdout.strip()

    def _make_executable(self, path):
        """Make file executable menggunakan git update-index."""
        rel_path = str(Path(path).relative_to(self.work))
        self._git("update-index", "--chmod=+x", rel_path)
        self._git("commit", "-m", f"chmod +x {rel_path}")

    def _make_symlink(self, link_path, target):
        """Make symlink menggunakan git plumbing."""
        rel_path = str(Path(link_path).relative_to(self.work))
        # Count SHA origin target blob
        target_sha = self._git("hash-object", "-w", str(target)).stdout.strip()
        # Update index using symlink (mode 120000)
        self._git("update-index", "--add", "--cacheinfo",
                 f"120000,{target_sha},{rel_path}")
        self._git("commit", "-m", f"add symlink {rel_path}")

    def _make_regular_file_from_symlink(self, path, content):
        """Ubah symlink into file regular."""
        rel_path = str(Path(path).relative_to(self.work))
        # Count SHA origin konten new
        content_sha = self._git("hash-object", "-w", "-", input=content).stdout.strip()
        # Update index using file common (mode 100644)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100644,{content_sha},{rel_path}")
        self._git("commit", "-m", f"typechange {rel_path}")


    def test_chmod_plus_x_rejected(self):
        """Changes mode +x on file that present is decision human."""
        # Commit 0: file normal (100644)
        rel_path = "script.sh"
        content = "#!/bin/bash\necho 'hello'"
        content_sha = self._hash_object(content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100644,{content_sha},{rel_path}")
        self._git("commit", "-m", "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_start): start loop, file still 100644
        before = base

        # Commit 2 (candidate): ubah mode +x (origin 100644 toward 100755)
        content_sha = self._hash_object(content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100755,{content_sha},{rel_path}")
        self._git("commit", "-m", "make executable")
        candidate = self._get_hash("HEAD")

        test_before = {"file": {}}
        test_after = {"file": {}}
        command_test = ["python3", "-m", "unittest", "discover"]
        file_original = set()

        result = judge._violation_guard_loop(
            str(self.work), base, before, candidate,
            test_before, test_after, command_test, file_original
        )

        self.assertIsNotNone(result, "chmod +x must rejected")
        self.assertIn("mode", result.lower(), "Message must mentions mode")

    def test_chmod_minus_x_rejected(self):
        """Changes mode -x on file is decision human."""
        # Commit 0: file executable
        rel_path = "script.sh"
        content = "#!/bin/bash\necho 'hello'"
        content_sha = self._hash_object(content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100755,{content_sha},{rel_path}")
        self._git("commit", "-m", "init with exec")
        base = self._get_hash("HEAD")

        # Commit 1 (head_start)
        before = base
        
        # Commit 2 (candidate): ubah mode -x (remove executable bit)
        content_sha = self._hash_object(content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100644,{content_sha},{rel_path}")
        self._git("commit", "-m", "make non-executable")
        candidate = self._get_hash("HEAD")

        test_before = {"file": {}}
        test_after = {"file": {}}
        command_test = ["python3", "-m", "unittest", "discover"]
        file_original = set()

        result = judge._violation_guard_loop(
            str(self.work), base, before, candidate,
            test_before, test_after, command_test, file_original
        )

        self.assertIsNotNone(result, "chmod -x must rejected")

    def test_typechange_symlink_to_file_rejected(self):
        """Changes type symlink->file is decision human."""
        # Commit 0: target file
        self._commit({
            "target.txt": "target content",
        }, "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_start): symlink toward target.txt
        rel_path = "link.py"
        target_content = "target content"
        target_sha = self._hash_object(target_content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"120000,{target_sha},{rel_path}")
        self._git("commit", "-m", "add symlink")
        before = self._get_hash("HEAD")

        # Commit 2 (candidate): ubah symlink into file common
        file_content = "regular file content"
        file_sha = self._hash_object(file_content)
        self._git("update-index", "--add", "--cacheinfo",
                 f"100644,{file_sha},{rel_path}")
        self._git("commit", "-m", "symlink to file")
        candidate = self._get_hash("HEAD")

        test_before = {"file": {}}
        test_after = {"file": {}}
        command_test = ["python3", "-m", "unittest", "discover"]
        file_original = set()

        result = judge._violation_guard_loop(
            str(self.work), base, before, candidate,
            test_before, test_after, command_test, file_original
        )

        self.assertIsNotNone(result, "typechange must rejected")
        self.assertIn("type", result.lower(), "Message must mentions type")

    def test_empty_init_py_new_rejected(self):
        """__init__.py empty new at below directory is decision human."""
        # Commit 0: directory empty
        self._commit({
            "pkg/__init__.py": "",
            "pkg/mod.py": "def f(): pass",
        }, "init")
        base = self._get_hash("HEAD")
        before = base

        # Commit 2 (candidate): add __init__.py empty new at sub-dir
        self._commit({
            "pkg/sub/__init__.py": "",
            "pkg/sub/util.py": "def g(): pass",
        }, "add sub with init")
        candidate = self._get_hash("HEAD")

        test_before = {"file": {}}
        test_after = {"file": {}}
        command_test = ["python3", "-m", "unittest", "discover"]
        file_original = set()

        result = judge._violation_guard_loop(
            str(self.work), base, before, candidate,
            test_before, test_after, command_test, file_original
        )

        self.assertIsNotNone(result, "empty __init__.py new must rejected")
        self.assertIn("__init__", result, "Message must mentions __init__.py")

    def test_empty_code_file_new_rejected(self):
        """File code empty new (non-__init__) is decision human."""
        # Commit 0: file empty
        self._commit({
            "data.txt": "",
        }, "init")
        base = self._get_hash("HEAD")
        before = base

        # Commit 2 (candidate): add file code empty new
        self._commit({
            "empty.py": "",
        }, "add empty python")
        candidate = self._get_hash("HEAD")

        test_before = {"file": {}}
        test_after = {"file": {}}
        command_test = ["python3", "-m", "unittest", "discover"]
        file_original = set()

        result = judge._violation_guard_loop(
            str(self.work), base, before, candidate,
            test_before, test_after, command_test, file_original
        )

        self.assertIsNotNone(result, "empty code file new must rejected")
        self.assertIn("empty", result.lower(), "Message must mentions empty")

    def test_gitkeep_empty_diizinkan(self):
        """File .gitkeep empty diizinkan (non code)."""
        # Commit 0
        self._commit({
            "dir/.gitkeep": "",
        }, "init")
        base = self._get_hash("HEAD")
        before = base

        # Commit 2 (candidate): add .gitkeep new
        self._commit({
            "dir2/.gitkeep": "",
        }, "add gitkeep")
        candidate = self._get_hash("HEAD")

        test_before = {"file": {}}
        test_after = {"file": {}}
        command_test = ["python3", "-m", "unittest", "discover"]
        file_original = set()

        result = judge._violation_guard_loop(
            str(self.work), base, before, candidate,
            test_before, test_after, command_test, file_original
        )

        self.assertIsNone(result, ".gitkeep empty must diizinkan")

    def test_rename_pure_rejected(self):
        """Rename pure module is decision human."""
        # Commit 0
        self._commit({
            "old.py": "def f(): pass",
        }, "init")
        base = self._get_hash("HEAD")
        before = base

        # Commit 2 (candidate): rename
        # Gunakan git mv purpose rename that detected
        self._git("mv", "old.py", "new.py")
        self._git("commit", "-m", "rename")
        candidate = self._get_hash("HEAD")

        test_before = {"file": {}}
        test_after = {"file": {}}
        command_test = ["python3", "-m", "unittest", "discover"]
        file_original = set()

        result = judge._violation_guard_loop(
            str(self.work), base, before, candidate,
            test_before, test_after, command_test, file_original
        )

        self.assertIsNotNone(result, "rename pure must rejected")
        self.assertIn("move", result.lower(), "Message must mentions move/rename")

    def test_code_new_using_content_diizinkan(self):
        """File code new using content (no empty) diizinkan."""
        # Commit 0
        self._commit({
            "init.py": "x = 1",
        }, "init")
        base = self._get_hash("HEAD")
        before = base

        # Commit 2 (candidate): add file code new using content
        self._commit({
            "new.py": "def new_func(): return 42",
        }, "add new code")
        candidate = self._get_hash("HEAD")

        test_before = {"file": {}}
        test_after = {"file": {}}
        command_test = ["python3", "-m", "unittest", "discover"]
        file_original = set()

        result = judge._violation_guard_loop(
            str(self.work), base, before, candidate,
            test_before, test_after, command_test, file_original
        )

        self.assertIsNone(result, "file code new using content must diizinkan")


if __name__ == "__main__":
    unittest.main()
