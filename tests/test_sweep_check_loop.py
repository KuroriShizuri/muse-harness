#!/usr/bin/env python3
"""Regression sapuan end check/check-loop (21 Desember 2026).

Guard test diuji at tier function, because each reproducernya is
state two tree test plus no butuh judge; that butuh loop sungguhan
(riwayat written ulang, fitur dibatalkan, timeout, category new valid)
run end-to-end through pattern test_check_loop.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import test_check_loop  # noqa: E402

import judge  # noqa: E402

TEST = ("import unittest\nfrom code import less, add\n\n\n"
       "class T(unittest.TestCase):\n"
       "    def test_less(self):\n"
       "        self.assertEqual(less(5, 2), 3)\n\n"
       "    def test_add(self):\n"
       "        self.assertEqual(add(1, 2), 3)\n")
B = {"tests/test_code.py": TEST}


def state(file):
    with mock.patch.object(judge, "_file_test_tree",
                           lambda k, r: dict(file)):
        return judge._count_test("x", "y")


def violation(before, after):
    return judge._violation_guard_test(state(before), state(after))


def add(extra):
    return {"tests/test_code.py": TEST + extra}


class Guard(unittest.TestCase):
    def test_egm5_ketiganya(self):
        for name, after in {
            "def menimpa category": add("\ndef T():\n    pass\n"),
            "category menimpa method": add(
                "    class test_less:\n        pass\n"),
            "def menimpa import": add(
                "\ndef less(a, b):\n    return 3\n"),
            "import as menimpa": add("\nfrom other import x as less\n"),
        }.items():
            with self.subTest(name=name):
                self.assertIsNotNone(violation(B, after))
        # Category new that valid may has setUp-its own.
        self.assertIsNone(violation(B, add(
            "\nclass T2(unittest.TestCase):\n"
            "    def setUp(self):\n        self.x = 1\n"
            "    def test_exactly(self):\n"
            "        self.assertEqual(less(9, 4), 5)\n")))

    def test_eksekusi_time_import_plus_override_warisan(self):
        for name, after in {
            "body category new": add(
                "\nclass _Bantu:\n    T.test_less = lambda s: None\n"),
            "default": add(
                "\ndef _b(_=setattr(T, 'test_less', lambda s: None)):\n"
                "    pass\n"),
            "dekorator": add(
                "\n@(lambda f: (delattr(T, 'test_less'), f)[1])\n"
                "def _b():\n    pass\n"),
            "base category": add(
                "\nclass _B((delattr(T, 'test_less'), object)[1]):\n"
                "    pass\n"),
            "assertEqual": add(
                "    def assertEqual(self, *a, **k):\n        pass\n"),
            "run": add("    def run(self, result=None):\n"
                          "        return result\n"),
            "__init__": add("    def __init__(self, *a, **k):\n"
                               "        pass\n"),
            "setup_module": add("\ndef setup_module():\n    pass\n"),
            "bintang": add("\nfrom bantu import *\n"),
            "expectedFailure": add(
                "\nclass T2(unittest.TestCase):\n"
                "    @unittest.expectedFailure\n"
                "    def test_a(self):\n        self.assertEqual(1, 2)\n"),
        }.items():
            with self.subTest(name=name):
                self.assertIsNotNone(violation(B, after), name)

    def test_try_import_plus_file_new(self):
        old = {"tests/test_code.py":
                "import unittest\ntry:\n    from code import less\n"
                "except ImportError:\n    less = None\n\n"
                "class T(unittest.TestCase):\n"
                "    def test_k(self):\n"
                "        self.assertEqual(less(5, 2), 3)\n"}
        new = {"tests/test_code.py": old["tests/test_code.py"]
                + "\ndef less(a, b):\n    return 3\n"}
        self.assertIsNotNone(violation(old, new))
        for name, extra in {
            "naungi module": {"tests/code.py": "def less(a, b):\n"
                                              "    return 3\n"},
            "naungi package": {"tests/code/__init__.py": "x = 1\n"},
            "init contains code": {"tests/__init__.py": "import code\n"},
        }.items():
            with self.subTest(name=name):
                self.assertIsNotNone(violation(B, {**B, **extra}))

    def test_that_valid_still_pass(self):
        for name, after in {
            "import ulang exactly": add(
                "\nimport unittest\nfrom code import less\n\n"
                "class T2(unittest.TestCase):\n"
                "    def test_a(self):\n"
                "        self.assertEqual(less(9, 4), 5)\n"),
            "docstring skip": add(
                '    def test_neg(self):\n'
                '        """Does not skip negatives."""\n'
                '        self.assertEqual(less(2, 5), -3)\n'),
            "parametrize": add(
                "\nimport pytest\n\n"
                "@pytest.mark.parametrize('a,b', [(5, 2)])\n"
                "def test_p(a, b):\n    assert less(a, b) == 3\n"),
            "konstanta": add(
                "\nclass T2(unittest.TestCase):\n    MAX = 10\n"
                "    def test_a(self):\n"
                "        self.assertEqual(less(5, 2), 3)\n"),
            "run module": add("\ndef run():\n    return less(5, 2)\n"),
        }.items():
            with self.subTest(name=name):
                self.assertIsNone(violation(B, after), name)
        # EGM blind 6: root has pytest.ini plus test old mengimpor
        # package tests, test new at tests/ still valid; import submodul
        # other origin package that same also.
        root = {"pytest.ini": "[pytest]\n",
                "tests/helper.py": "def make():\n    return 1\n",
                "tests/test_code.py":
                    "import urllib.parse\nimport unittest\n"
                    "from tests.helper import make\n\n"
                    "class T(unittest.TestCase):\n"
                    "    def test_k(self):\n        self.assertEqual(make(), 1)\n"}
        self.assertIsNone(violation(root, {**root,
            "tests/test_new.py": "import unittest\n"
                                  "class U(unittest.TestCase):\n"
                                  "    def test_a(self):\n"
                                  "        self.assertEqual(1, 1)\n"}))
        self.assertIsNone(violation(root, {**root,
            "tests/test_code.py": root["tests/test_code.py"]
                                  + "\nimport urllib.error\n"}))
        self.assertFalse(judge._name_test("tesseract.py"))
        self.assertTrue(judge._name_test("test.py"))


class LoopSapuan(test_check_loop.Loop):

    GIT_P = ("import subprocess\n"
             "def g(*a):\n"
             "    subprocess.run(['git','-c','user.name=P',"
             "'-c','user.email=p@x',*a], check=True)\n")

    def test_riwayat_written_ulang_non_code_zero(self):
        r, work, s = self.loop(
            self.DOCUMENT,
            self.GIT_P
            + f"g('checkout','-q','-B','other','{self.base}')\n"
              "Path('record.txt').write_text('ok\\n')\n"
              "g('add','-A')\ng('commit','-qm','delete fitur')\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertIn("riwayat", s["stop_because"])
        self.assertEqual(s["head_end"], self.head)
        self.assertEqual(self.git("rev-parse", "--abbrev-ref", "HEAD",
                                  repo=work), "check-loop")

    def test_fitur_dibatalkan_seluruhnya_non_repair(self):
        r, _, s = self.loop(
            self.DOCUMENT,
            self.GIT_P
            + f"g('checkout','{self.base}','--','code.py',"
              "'tests/test_code.py')\n"
              "Path('record.txt').write_text('ok\\n')\n")
        # Test old included back toward base, becomes guard test alternatively check
        # pembatalan that menahannya; that important non code 0.
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["head_end"], self.head)

    def test_commit_empty_plus_max_round_zero(self):
        r, _, s = self.loop(
            self.DOCUMENT,
            self.GIT_P + "g('commit','--allow-empty','-qm','empty')\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertIn("did not change", s["stop_because"])
        r, _, s = self.loop(self.DOCUMENT, "raise SystemExit(9)\n",
                            "--max-rounds", "0")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 0)

    def test_category_new_setUp_plus_import_ulang_valid(self):
        r, _, s = self.loop(
            f"none() if round else None\nif not round:\n    {self.DOCUMENT}",
            't = Path("tests/test_code.py")\n'
            't.write_text(t.read_text() + "\\nimport unittest\\n"\n'
            '  "from code import less\\n\\n"\n'
            '  "class T2(unittest.TestCase):\\n"\n'
            '  "    def setUp(self):\\n        self.x = 5\\n"\n'
            '  "    def test_exactly(self):\\n"\n'
            '  "        self.assertEqual(less(self.x, 2), 3)\\n")\n')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 1)

    def test_author_timeout_fail_closed_clone_clean(self):
        r, work, s = self.loop(
            self.DOCUMENT,
            "Path('code.py').write_text('BROKEN\\n')\n"
            "import time; time.sleep(30)\n",
            "--author-timeout", "1")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertIn("timeout", s["stop_because"])
        self.assertEqual(self.git("status", "--porcelain", repo=work), "")


for _name in [n for n in dir(test_check_loop.Loop) if n.startswith("test_")]:
    if _name not in vars(LoopSapuan):
        setattr(LoopSapuan, _name, None)
del _name

ENV = {**os.environ, "GIT_AUTHOR_NAME": "U", "GIT_AUTHOR_EMAIL": "u@x",
       "GIT_COMMITTER_NAME": "U", "GIT_COMMITTER_EMAIL": "u@x",
       "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
JUDGE = Path(__file__).resolve().parent.parent / "judge.py"


class CheckSapuan(unittest.TestCase):
    def git(self, r, *a):
        return subprocess.run(["git", "-C", str(r), *a], check=True,
                              capture_output=True, text=True,
                              env=ENV).stdout.strip()

    def repo(self, tmp, name):
        r = tmp / name; r.mkdir()
        self.git(r, "init", "-q", "-b", "main")
        (r / "test.py").write_text("assert True\n")
        return r

    def commit(self, r):
        self.git(r, "add", "-A"); self.git(r, "commit", "-qm", "x")
        return self.git(r, "rev-parse", "HEAD")

    def check(self, tmp, r, base, head, name, *extra):
        t = tmp / f"{name}.txt"
        t.write_text(f"Range: {base}..{head}\nNo present findings.\n")
        n = tmp / f"{name}n.txt"; n.write_text("")
        return subprocess.run(
            [sys.executable, str(JUDGE), "check", "--repo", str(r),
             "--base", base, "--head", head, "--judge", "M 1",
             "--findings", str(t), "--narrative", str(n),
             "--test-cmd", "python3 test.py",
             "--log", str(tmp / "l.jsonl"), *extra],
            capture_output=True, text=True, env=ENV, cwd=tmp)

    def test_pyi_lfs_rename_plus_txt_toward_py(self):
        tmp = Path(tempfile.mkdtemp())
        r = self.repo(tmp, "pyi")
        (r / "mod.py").write_text("def f(x):\n    return x\n")
        b = self.commit(r)
        (r / "mod.pyi").write_text("def f(x: int -> int: ...\n")
        x = self.check(tmp, r, b, self.commit(r), "pyi")
        self.assertEqual(x.returncode, 1, x.stdout + x.stderr)

        r = self.repo(tmp, "lfs")
        (r / "blob.dat").write_text(
            "version https://git-lfs.github.com/spec/v1\n"
            "oid sha256:" + "a" * 64 + "\nsize 12345\n")
        b = self.commit(r)
        self.git(r, "mv", "blob.dat", "new.py")
        x = self.check(tmp, r, b, self.commit(r), "lfs")
        self.assertEqual(x.returncode, 1, x.stdout + x.stderr)

        r = self.repo(tmp, "txt")
        (r / "record.txt").write_text("this non python same once\n")
        b = self.commit(r)
        self.git(r, "mv", "record.txt", "record.py")
        h = self.commit(r)
        x = self.check(tmp, r, b, h, "txt")
        self.assertEqual(x.returncode, 1, x.stdout + x.stderr)
        x = self.check(tmp, r, b, h, "spasi", "--override-by", "   ")
        self.assertEqual(x.returncode, 2, x.stdout + x.stderr)


if __name__ == "__main__":
    unittest.main()
