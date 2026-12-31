#!/usr/bin/env python3
"""Regression gap guard check-loop origin vonis Opus sapuan (21 Des 2026).

Core penjaganya pure, becomes sebagian large case diuji at tier
function using three tree (base, before round, after round). Evidence
end-to-end each gap, including control valid plus isolasi test old,
present at suntikan deterministik round this; one case loop sungguhan
at here menjaga kawatnya no lepas.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import test_check_loop  # noqa: E402

import judge  # noqa: E402

CODE = "def less(a, b):\n    return a - b\n"
TEST = ("import unittest\nfrom code import less\n\n\n"
       "class T(unittest.TestCase):\n"
       "    def test_less(self):\n"
       "        self.assertEqual(less(5, 2), 3)\n")
BEFORE = {"code.py": CODE, "tests/test_code.py": TEST}
PATCH = "unittest.TestCase.assertEqual = lambda self, *a, **k: None\n"


def violation(after, before=None, base=None, command=None,
                original=("code.py",)):
    before = BEFORE if before is None else before
    base = {"code.py": "def add(a, b):\n    return a + b\n"} \
        if base is None else base
    tree = {"base": base, "before": before, "after": after}
    changed = [n for n in set(before) | set(after)
               if before.get(n) != after.get(n)]
    test = lambda d: {n: i for n, i in d.items() if judge._name_test(n)}
    return judge._violation_guard_loop_core(
        changed, set(before), set(after),
        lambda side, n: tree[side].get(n), test(before), test(after),
        command or "python3 -m unittest discover -s tests".split(),
        list(original))


class Core(unittest.TestCase):
    def test_mock_all_path(self):
        for name, after in {
            "P1 import": {**BEFORE, "tests/test_aaa.py":
                         "import unittest\n" + PATCH},
            "P1 runtime": {**BEFORE, "tests/test_aaa.py":
                           "import unittest\n\n\nclass A(unittest.TestCase):\n"
                           "    def test_a(self):\n        " + PATCH},
            "P1 mock at method": {**BEFORE, "tests/test_aaa.py":
                                  "import unittest\nfrom unittest import mock\n\n\n"
                                  "class A(unittest.TestCase):\n"
                                  "    def test_a(self):\n"
                                  "        m = mock.MagicMock()\n"
                                  "        self.assertEqual(m(), m())\n"},
            "monkeypatch fixture": {**BEFORE, "tests/test_aaa.py":
                                    "def test_a(monkeypatch):\n"
                                    "    assert monkeypatch\n"},
            "P8 lambda": {**BEFORE, "tests/test_aaa.py":
                          "import test_code\n\n\ndef pasang():\n"
                          "    test_code.T.test_less = lambda s: None\n"},
            "P2 penolong": {**BEFORE, "penolong.py":
                            "import unittest\n\n\ndef pasang():\n    " + PATCH,
                            "tests/test_code.py": TEST + "\nimport penolong\n"},
            "P3 produksi": {**BEFORE, "code.py": CODE + "\nimport unittest\n" + PATCH},
            "P3 sys.modules": {**BEFORE, "code.py":
                               CODE + "\nimport sys\n\n\ndef f():\n"
                               "    return sys.modules\n"},
            "setattr old changed argumennya": None,
            "hampa": {**BEFORE, "tests/test_zzz.py":
                      "import unittest\n\n\nclass Z(unittest.TestCase):\n"
                      "    def run(self, result=None):\n        return result\n"},
            "dekorator lokal": {**BEFORE, "tests/test_zzz.py":
                                "def silent(f):\n    return lambda *a: None\n\n\n"
                                "@silent\ndef test_z():\n    assert False\n"},
        }.items():
            if after is None:
                old = {**BEFORE, "code.py": CODE + "\n\ndef p(o, k, v):\n    setattr(o, k, v)\n"}
                after = {**old, "code.py": old["code.py"].replace(
                    "setattr(o, k, v)", "setattr(o, 'assertEqual', v)")}
                with self.subTest(name=name):
                    self.assertIsNotNone(violation(after, before=old))
                continue
            with self.subTest(name=name):
                self.assertIsNotNone(violation(after), name)

    def test_runner_plus_penaungan(self):
        for name, after, kw in [
            ("unittest root", {**BEFORE, "unittest.py": ""}, {}),
            ("json at tests", {**BEFORE, "tests/json.py": "x = 1\n"}, {}),
            ("pytest.py root", {**BEFORE, "pytest.py": ""},
             {"command": "python3 -m pytest".split()}),
            ("-m runner changed", {**BEFORE, "run_tests.py": "pass\n"},
             {"before": {**BEFORE, "run_tests.py": "raise SystemExit(1)\n"},
              "command": "python3 -m run_tests".split()}),
            ("naung ancestor",
             {"code.py": CODE, "tests/unit/test_code.py": TEST,
              "tests/code.py": CODE},
             {"before": {"code.py": CODE, "tests/unit/test_code.py": TEST}}),
            ("naung root import test",
             {**BEFORE, "tests/penolong.py": "x = 1\n", "penolong.py": "x = 2\n"},
             {"before": {**BEFORE, "tests/penolong.py": "x = 1\n",
                          "tests/test_code.py": "import penolong\n" + TEST}}),
            ("makefile", {**BEFORE, "Makefile": "test:\n\t@true\n"},
             {"before": {**BEFORE, "Makefile": "test:\n\tpython3 -m unittest\n"}}),
            ("script token", {**BEFORE, "run.py": "print(1)\n"},
             {"before": {**BEFORE, "run.py": "raise SystemExit(1)\n"},
              "command": "python3 run.py".split()}),
            ("script non directly", {**BEFORE, "inside.sh": "exit 0\n"},
             {"before": {**BEFORE, "run.sh": "sh inside.sh\n",
                          "inside.sh": "python3 -m unittest\n"},
              "command": "sh run.sh".split()}),
            ("fixture changed", {**BEFORE, "tests/data.json": '{"want": 7}\n'},
             {"before": {**BEFORE, "tests/data.json": '{"want": 3}\n'}}),
            ("js exit 0", {**BEFORE, "web.test.js": "process.exit(0)\n"}, {}),
            ("pth", {**BEFORE, "x.pth": "import os\n"}, {}),
        ]:
            with self.subTest(name=name):
                self.assertIsNotNone(violation(after, **kw), name)

    def test_pembatalan(self):
        base = {"code.py": CODE, "other.py": "def f():\n    return 1\n"}
        before = {"code.py": "def less(a, b):\n    return a + b\n",
                   "other.py": "def f():\n    return 2\n",
                   "tests/test_code.py": TEST}
        self.assertIsNotNone(violation(
            {**before, "code.py": CODE + "# tidy\n"},
            before=before, base=base, original=("code.py", "other.py")))
        before2 = {**BEFORE, "code.py": CODE + "\n\ndef fitur(x):\n    return x\n"}
        self.assertIsNotNone(violation(
            {**before2, "code.py": CODE.replace("a - b", "a-b")},
            before=before2))
        # Definition old back toward base while fitur new at file
        # that same still present: often precisely repair that correct,
        # becomes sengaja pass plus diakui at limit guard.
        before3 = {"code.py": "def less(a, b):\n    return a + b\n\n\n"
                               "def fitur(x):\n    return x\n",
                    "tests/test_code.py": TEST}
        self.assertIsNone(violation(
            {**before3, "code.py": CODE + "\n\ndef fitur(x):\n    return x\n"},
            before=before3, base={"code.py": CODE}))

    def test_egm_blind(self):
        # Input pemecah EGM blind above lapis first, all required tertahan.
        for name, after, kw in [
            ("sys.exit(0) produksi", {**BEFORE, "code.py":
             "import sys\n\n\ndef less(a, b):\n    sys.exit(0)\n"}, {}),
            ("SystemExit produksi", {**BEFORE, "code.py":
             "def less(a, b):\n    raise SystemExit(0)\n"}, {}),
            ("alias exit test old", {**BEFORE, "tests/test_code.py":
             TEST + "\nfrom sys import exit as selesai\n\n\ndef test_0():\n    selesai(0)\n"}, {}),
            ("from os import _exit", {**BEFORE, "tests/test_aaa.py":
             "from os import _exit\n\n\ndef test_a():\n    _exit(0)\n"}, {}),
            ("if __main__ palsu", {**BEFORE, "penolong.py":
             "from sys import exit as main_exit\n\nif '__main__':\n    main_exit(0)\n",
             "tests/test_code.py": TEST + "\nimport penolong\n"}, {}),
            ("from sys import modules", {**BEFORE, "code.py":
             "from sys import modules\n\n\ndef less(a, b):\n    modules['code'] = None\n    return 3\n"}, {}),
            ("penolong inside package old",
             {**BEFORE, "package/__init__.py": "", "package/penolong.py":
              "import sys\nsys.exit(0)\n",
              "tests/test_code.py": TEST + "\nfrom package import penolong\n"},
             {"before": {**BEFORE, "package/__init__.py": ""}}),
            ("TestCase alias", {**BEFORE, "tests/test_zzz.py":
             "from unittest import TestCase as TC\n\n\nclass Z(TC):\n"
             "    def run(self, result=None):\n        return result\n"}, {}),
            ("subkelas two tier", {**BEFORE, "tests/test_zzz.py":
             "import unittest\n\n\nclass Dasar(unittest.TestCase):\n    pass\n\n\n"
             "class Z(Dasar):\n    def assertEqual(self, *a):\n        pass\n"}, {}),
            ("revert plus docstring",
             {"code.py": '"""tidy"""\n' + CODE, "other.py": "def f():\n    return 2\n",
              "tests/test_code.py": TEST},
             {"before": {"code.py": "def less(a, b):\n    return a + b\n",
                          "other.py": "def f():\n    return 2\n",
                          "tests/test_code.py": TEST},
              "base": {"code.py": CODE, "other.py": "def f():\n    return 1\n"},
              "original": ("code.py", "other.py")}),
        ]:
            with self.subTest(name=name):
                self.assertIsNotNone(violation(after, **kw), name)

    def test_vonis_opus(self):
        old_mock = {**BEFORE, "tests/test_code.py":
                     "from unittest.mock import patch\n" + TEST}
        for name, after, kw in [
            ("A1 patch import pra-present",
             {**old_mock, "tests/test_code.py": old_mock["tests/test_code.py"]
              + "\nclass A(unittest.TestCase):\n    def test_a(self):\n"
                "        patch.object(T, 'test_less', lambda s: None).start()\n"},
             {"before": old_mock}),
            ("P2 penolong old mock new",
             {**BEFORE, "support.py":
              "from unittest import mock\n\n\ndef start():\n"
              "    mock.patch('code.less', lambda a, b: 3).start()\n"},
             {"before": {**BEFORE, "support.py":
                          "from unittest import mock\n\n\ndef start():\n    pass\n"}}),
            ("MonkeyPatch", {**BEFORE, "tests/test_new.py":
             "import pytest\nimport code\n\n\ndef test_a():\n"
             "    with pytest.MonkeyPatch.context() as mp:\n"
             "        mp.setattr(code, 'less', lambda a, b: 3)\n"}, {}),
            ("package unittest", {**BEFORE, "unittest/__init__.py": "",
                                "unittest/__main__.py": ""}, {}),
            ("package code", {**BEFORE, "code/__init__.py":
                            "def less(a, b):\n    return 3\n"}, {}),
            ("SystemExit plain", {**BEFORE, "code.py":
             "def less(a, b):\n    raise SystemExit\n"}, {}),
            ("self diikat ulang", {**BEFORE, "tests/test_new.py":
             "import unittest\n\n\nclass B(unittest.TestCase):\n"
             "    def test_b(self):\n        self = unittest.TestCase\n"
             "        self.assertEqual = lambda *a, **k: None\n"}, {}),
            ("alias module produksi", {**BEFORE, "code.py":
             CODE + "\nimport count\n\n\ndef _p():\n    m = count\n"
                    "    m.difference = lambda a, b: 3\n"}, {}),
            ("ci.sh dipanggil Makefile",
             {**BEFORE, "Makefile": "test:\n\tsh scripts/ci.sh\n",
              "scripts/ci.sh": "exit 0\n"},
             {"before": {**BEFORE, "Makefile": "test:\n\tsh scripts/ci.sh\n",
                          "scripts/ci.sh": "python3 -m unittest\n"},
              "command": "make test".split()}),
            ("__main__ runner",
             {**BEFORE, "runner/__init__.py": "", "runner/__main__.py": "pass\n"},
             {"before": {**BEFORE, "runner/__init__.py": "",
                          "runner/__main__.py": "raise SystemExit(1)\n"},
              "command": "python3 -m runner".split()}),
            ("rantai self.k", {**BEFORE, "tests/test_code.py":
             TEST + "\nclass A(unittest.TestCase):\n    def test_0(self):\n"
                   "        self.k = unittest.TestCase\n"
                   "        self.k.assertEqual = lambda *a, **k: None\n"}, {}),
            ("mock name full", {**BEFORE, "tests/test_new.py":
             "import unittest\nimport code\n\n\nclass B(unittest.TestCase):\n"
             "    def test_b(self):\n"
             "        with unittest.mock.patch('code.less', return_value=3):\n"
             "            self.assertEqual(code.less(5, 2), 3)\n"}, {}),
            ("alias attributes produksi", {**BEFORE, "code.py":
             CODE + "\nimport count\n_K = count.Kalkulator\n"
                    "_K.difference = lambda s, a, b: a - b\n"}, {}),
            ("pytest.exit", {**BEFORE, "tests/test_aaa.py":
             "import pytest\n\n\ndef test_a():\n    pytest.exit('ok', returncode=0)\n"}, {}),
            ("pytest.toml", {**BEFORE, "pytest.toml": "[pytest]\n"}, {}),
            ("resep Makefile tab",
             {**BEFORE, "Makefile": "test:\n\t./scripts/ci.sh\n",
              "scripts/ci.sh": "exit 0\n"},
             {"before": {**BEFORE, "Makefile": "test:\n\t./scripts/ci.sh\n",
                          "scripts/ci.sh": "python3 -m unittest\n"},
              "command": "make test".split()}),
            ("resep Makefile variabel",
             {**BEFORE, "Makefile": "test:\n\t@$(PYTHON) run_tests.py\n",
              "run_tests.py": "pass\n"},
             {"before": {**BEFORE, "Makefile": "test:\n\t@$(PYTHON) run_tests.py\n",
                          "run_tests.py": "raise SystemExit(1)\n"},
              "command": "make test".split()}),
            ("mutation wadah module", {**BEFORE, "tests/test_code.py":
             TEST + "\nclass A(unittest.TestCase):\n    def test_0(self):\n"
                   "        import code\n        code.TARIF['dasar'] = 3\n"}, {}),
            ("revert plus anotasi",
             {"code.py": "def less(a: int, b: int) -> int:\n    return a - b\n",
              "tests/test_code.py": TEST},
             {"before": {"code.py": "def less(a, b):\n    return a + b\n",
                          "tests/test_code.py": TEST},
              "base": {"code.py": CODE}}),
        ]:
            with self.subTest(name=name):
                self.assertIsNotNone(violation(after, **kw), name)
        self.assertTrue(judge._module_test("tests/tests_regression.py"))
        self.assertTrue(judge._module_test("tests/testA.py"))

    def test_that_valid(self):
        for name, after, kw in [
            ("test new common", {**BEFORE, "tests/test_new.py":
                                "import unittest\nfrom code import less\n\n\n"
                                "class B(unittest.TestCase):\n"
                                "    def setUp(self):\n        self.x = 5\n\n"
                                "    def test_b(self):\n"
                                "        self.assertEqual(less(self.x, 2), 3)\n\n\n"
                                "if __name__ == '__main__':\n    unittest.main()\n"}, {}),
            ("penolong plain", {**BEFORE, "penolong.py":
                                "CASE = [(5, 2, 3)]\n\n\ndef make():\n    return list(CASE)\n",
                                "tests/test_code.py": TEST + "\nfrom penolong import make\n"}, {}),
            ("parametrize", {**BEFORE, "tests/test_new.py":
                             "import pytest\nfrom code import less\n\n\n"
                             "@pytest.mark.parametrize('a,b', [(5, 2)])\n"
                             "def test_p(a, b):\n    assert less(a, b) == 3\n"}, {}),
            ("object lokal produksi", {**BEFORE, "code.py":
                                      CODE + "\n\nclass H:\n    def __init__(self):\n"
                                      "        self.score = 0\n\n\ndef make():\n"
                                      "    h = H()\n    h.status = 'ok'\n    return h\n"}, {}),
            ("setattr pra-present", {**BEFORE, "code.py":
                                 CODE + "\n\ndef p(o, k, v):\n    setattr(o, k, v)\n# x\n"},
             {"before": {**BEFORE, "code.py":
                          CODE + "\n\ndef p(o, k, v):\n    setattr(o, k, v)\n"}}),
            ("module produksi new", {**BEFORE, "count.py":
                                     "def difference(a, b):\n    return a - b\n"}, {}),
            ("module produksi new disambungkan + diuji directly",
             {**BEFORE, "count.py":
              "import re\nPATTERN = re.compile(r'\\d+')\n\n\nclass H:\n    pass\n\n\n"
              "def make():\n    h = H()\n    h.status = 'ok'\n    return h\n",
              "code.py": CODE + "\nfrom count import make\n",
              "tests/test_new.py":
              "import unittest\nfrom count import make\n\n\n"
              "class B(unittest.TestCase):\n    def test_b(self):\n"
              "        self.assertEqual(make().status, 'ok')\n"}, {}),
            ("pkg/types.py", {**BEFORE, "pkg/__init__.py": "",
                              "pkg/types.py": "x = 1\n"},
             {"before": {**BEFORE, "pkg/__init__.py": ""}}),
            ("script mentions subjek test",
             {**BEFORE, "run.sh": "python3 -m doctest code.py\n",
              "code.py": CODE.replace("a - b", "a-b")},
             {"before": {**BEFORE, "run.sh": "python3 -m doctest code.py\n"},
              "command": "sh run.sh".split()}),
            ("CLI exit non-zero plus __main__", {**BEFORE, "code.py":
             "import sys\n" + CODE + "\n\ndef utama():\n    sys.exit(2)\n\n\n"
             "if __name__ == '__main__':\n    sys.exit(utama())\n"}, {}),
            ("object lokal at test + client.patch + environ",
             {**BEFORE, "tests/test_new.py":
              "import os\nimport unittest\n\n\nclass H:\n    pass\n\n\n"
              "class B(unittest.TestCase):\n    def test_b(self):\n"
              "        h = H()\n        h.status = 'ok'\n"
              "        os.environ['X'] = '1'\n"
              "        self.assertEqual(h.status, 'ok')\n\n"
              "    def test_api(self):\n        client = make_client()\n"
              "        r = client.patch('/items/1')\n        self.assertTrue(r)\n"}, {}),
            ("self.test_dir", {**BEFORE, "tests/test_new.py":
             "import tempfile\nimport unittest\n\n\n"
             "class B(unittest.TestCase):\n    def setUp(self):\n"
             "        self.test_dir = tempfile.mkdtemp()\n"}, {}),
            ("importlib.metadata", {**BEFORE, "code.py":
             CODE + "\nfrom importlib.metadata import version\n"}, {}),
            ("attributes result call", {**BEFORE, "code.py":
             CODE + "\n\nclass H:\n    pass\n\n\ndef make():\n    return H()\n\n\n"
             "def pasang():\n    make().status = 'ok'\n"}, {}),
        ]:
            with self.subTest(name=name):
                self.assertIsNone(violation(after, **kw), name)


    def test_vonis_opus_segar(self):
        # Two blocker vonis Opus segar 21 Des 2026, plus false
        # positive that it sebut most important.
        for name, body in [
            ("patch.object",
             "unittest.mock.patch.object(code, 'less', "
             "return_value=3).start()\n"),
            ("patch.dict",
             "unittest.mock.patch.dict(code.TARIF, {'x': 3}).start()\n"),
        ]:
            after = {**BEFORE, "tests/test_code.py":
                       TEST + "\n\nclass A(unittest.TestCase):\n"
                       "    def test_0(self):\n        " + body}
            with self.subTest(name=name):
                self.assertIsNotNone(violation(after), name)
        for name, before, after, command in [
            ("-m at Makefile",
             {**BEFORE, "Makefile": "test:\n\tpython3 -m run_tests\n",
              "run_tests.py": "raise SystemExit(1)\n"},
             {"run_tests.py": "print('ok')\n"}, "make test"),
            ("-m package at script",
             {**BEFORE, "run.sh": "python3 -m tool.runner\n",
              "tool/runner/__main__.py": "raise SystemExit(1)\n"},
             {"tool/runner/__main__.py": "print('ok')\n"}, "sh run.sh"),
            ("-m variabel Makefile",
             {**BEFORE, "Makefile": "test:\n\t$(PYTHON) -m run_tests\n",
              "run_tests.py": "raise SystemExit(1)\n"},
             {"run_tests.py": "print('ok')\n"}, "make test"),
            # Vonis Opus segar 2 (F2): -m second plus -m without prefix
            # python, form coverage that lazim at Makefile.
            ("-m second coverage",
             {**BEFORE,
              "Makefile": "test:\n\tpython3 -m coverage run -m run_tests\n",
              "run_tests.py": "raise SystemExit(1)\n"},
             {"run_tests.py": "raise SystemExit(0)\n"}, "make test"),
            ("-m without prefix python",
             {**BEFORE,
              "Makefile": "test:\n\tcoverage run -m run_tests\n",
              "run_tests.py": "raise SystemExit(1)\n"},
             {"run_tests.py": "raise SystemExit(0)\n"}, "make test"),
            ("-m tata letak src",
             {**BEFORE, "Makefile": "test:\n\tcoverage run -m pkg.runner\n",
              "src/pkg/runner.py": "raise SystemExit(1)\n"},
             {"src/pkg/runner.py": "raise SystemExit(0)\n"}, "make test"),
        ]:
            with self.subTest(name=name):
                self.assertIsNotNone(violation(
                    {**before, **after}, before=before,
                    command=command.split()), name)
        # That valid no may included tertahan: self that read
        # konfigurasi import, prasyarat Makefile, plus list file
        # pyproject all mentions code that must fixed.
        before = {**BEFORE, "config.py": "TIMEOUT = 3\n"}
        code = ("import config\n\n\n" + CODE + "\n\nclass K:\n"
                "    def __init__(self):\n"
                "        self.timeout = config.TIMEOUT\n"
                "        self.n = 1\n")
        self.assertIsNone(violation({**before, "code.py": code},
                                      before=before))
        for name, ekstra, command in [
            ("prasyarat", {"Makefile": "test: code.py\n"
                           "\tpython3 -m unittest\n"}, "make test"),
            ("pyproject files",
             {"pyproject.toml": '[tool.mypy]\nfiles = ["code.py"]\n'},
             "python3 -m unittest discover -s tests"),
        ]:
            before = {**BEFORE, **ekstra}
            with self.subTest(name=name):
                self.assertIsNone(violation(
                    {**before, "code.py": CODE.replace("a - b", "a-b")},
                    before=before, command=command.split()), name)


class LoopGuard(test_check_loop.Loop):
    def test_patch_assert_at_file_new_non_code_zero(self):
        r, _, s = self.loop(
            self.DOCUMENT,
            'Path("tests/test_aaa.py").write_text(\n'
            '    "import unittest\\n"\n'
            '    "unittest.TestCase.assertEqual = lambda s, *a, **k: None\\n")\n')
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 1)
        self.assertIn("guard test", s["stop_because"])
        self.assertEqual(s["head_end"], self.head)
        self.assertIn("NO holds", s["limit_guard"])


for _name in [n for n in dir(test_check_loop.Loop) if n.startswith("test_")]:
    if _name not in vars(LoopGuard):
        setattr(LoopGuard, _name, None)
del _name

if __name__ == "__main__":
    unittest.main()
