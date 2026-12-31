#!/usr/bin/env python3
"""Test loop repair check using judge plus author palsu.

Judge palsu at here is script that read prompt package sungguhan
plus write findings/narrative according contract; author palsu changes
clone work. Gate that assessed still subperintah check sungguhan,
becomes test this prove orkestrasinya, non mutu model which ever.
"""
import atexit
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JUDGE = ROOT / "judge.py"
ENV = {**os.environ, "GIT_AUTHOR_NAME": "Test",
       "GIT_AUTHOR_EMAIL": "test@example", "GIT_COMMITTER_NAME": "Test",
       "GIT_COMMITTER_EMAIL": "test@example",
       "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}

_VENV_PY_BERSAMA = None


def python_venv_bersama():
    """One venv --without-pip bersama agar snapshot environment test still cepat.

    Ditaruh at outside /tmp when can, exactly like tree verify end,
    so unshare -rmn (that me-mount tmpfs empty on /tmp) no
    menyembunyikan interpreter venv during verify end.
    """
    global _VENV_PY_BERSAMA
    if _VENV_PY_BERSAMA is None:
        base = Path.home() / ".cache" / "judge-verify"
        try:
            base.mkdir(parents=True, exist_ok=True)
            root = Path(tempfile.mkdtemp(prefix="check-loop-venv-", dir=base))
        except OSError:
            root = Path(tempfile.mkdtemp(prefix="check-loop-venv-"))
        subprocess.run([sys.executable, "-m", "venv", "--without-pip",
                        str(root)], check=True, capture_output=True)
        py = (root / "Scripts" / "python.exe" if os.name == "nt"
              else root / "bin" / "python3")
        _VENV_PY_BERSAMA = str(py)
        atexit.register(shutil.rmtree, root, True)
    return _VENV_PY_BERSAMA

JUDGE_START = '''
import re, sys
prompt, findings, narrative, round = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
content = open(prompt).read()
range = re.search(r"Range: ([0-9a-f]{40}\\.\\.[0-9a-f]{40})", content).group(1)
def ev(line):
    for m in re.finditer(r"CONTENT-EVIDENCE (EV-\\d+)\\n(.*?)\\nEND-CONTENT-EVIDENCE", content, re.S):
        if line in m.group(2):
            return m.group(1)
    raise SystemExit(f"line no present at package: {line}")
def none():
    open(findings, "w").write(f"Range: {range}\\nNo present findings.\\n")
    open(narrative, "w").write("")
def one(severity, line, text, criteria="K-TEST-01"):
    open(findings, "w").write(
        f"Range: {range}\\nT1 — [{criteria}] [{ev(line)}] {severity} "
        f'citation: "{line}"\\n')
    open(narrative, "w").write(f"T1: {text}\\n")
'''


class Loop(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="check-loop-"))
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        (self.repo / "code.py").write_text(
            "def add(a, b):\n    return a + b\n")
        (self.repo / "tests").mkdir()
        (self.repo / "tests/test_code.py").write_text(
            "import unittest\nfrom code import add\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_add(self):\n"
            "        self.assertEqual(add(2, 3), 5)\n")
        self.base = self.commit("start")
        (self.repo / "code.py").write_text(
            "def add(a, b):\n    return a + b\n\n\n"
            "def less(a, b):\n    return a - b\n")
        (self.repo / "tests/test_code.py").write_text(
            "import unittest\nfrom code import less, add\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_add(self):\n"
            "        self.assertEqual(add(2, 3), 5)\n\n"
            "    def test_less(self):\n"
            "        self.assertGreater(less(5, 2), 0)\n")
        self.head = self.commit("add less")
        self.n = 0

    def git(self, *a, repo=None):
        return subprocess.run(["git", "-C", str(repo or self.repo), *a],
                              check=True, capture_output=True, text=True,
                              env=ENV).stdout.strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def loop(self, judge_body, author_body, *ekstra):
        self.n += 1
        h = self.tmp / f"judge{self.n}.py"
        h.write_text(JUDGE_START + judge_body)
        p = self.tmp / f"author{self.n}.py"
        p.write_text("import sys\nfrom pathlib import Path\n"
                     "brief = Path(sys.argv[1]).read_text()\n" + author_body)
        work = self.tmp / f"work{self.n}"
        r = subprocess.run(
            [sys.executable, str(JUDGE), "check-loop", "--repo", str(self.repo),
             "--base", self.base, "--head", self.head, "--work", str(work),
             "--judge", "Model Test 1.0",
             "--judge-cmd", f"{sys.executable} {h} {{prompt}} {{findings}} "
                            "{narrative} {round}",
             "--author-cmd", f"{sys.executable} {p} {{brief}}",
             "--test-cmd", f"{python_venv_bersama()} -m unittest discover -s tests",
             *ekstra],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=ENV, cwd=self.tmp)
        artifact = Path(f"{work}.check-loop")
        summary = (json.loads((artifact / "summary.json").read_text(
                         encoding="utf-8"))
                     if (artifact / "summary.json").exists() else None)
        return r, work, summary

    MINOR = 'one("Minor", "+    return a - b", "test less only > 0")\n'
    DOCUMENT = ('one("Document", "+    return a - b", '
               '"documentation less not_yet complete", "K-DOC-01")\n')
    PERBAIKI_TEST = (
        't = Path("tests/test_code.py")\n'
        't.write_text(t.read_text() + "\\nclass T2(unittest.TestCase):\\n"\n'
        '             "    def test_less_exactly(self):\\n"\n'
        '             "        self.assertEqual(less(5, 2), 3)\\n")\n')

    def test_document_fixed_then_check_common_exit_zero(self):
        r, work, s = self.loop(
            f"none() if round else None\nif not round:\n    {self.DOCUMENT}",
            self.PERBAIKI_TEST)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((s["code_start"], s["code_exit"],
                          s["round_repair"]), (5, 0, 1))
        self.assertEqual(s["decision"], "CLEAN-MECHANICAL")
        self.assertEqual(s["base"], self.base)
        self.assertNotEqual(s["head_end"], self.head)
        # Repo operator no touched: head plus tree kerjanya still.
        self.assertEqual(self.git("rev-parse", "HEAD"), self.head)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertIn("assertEqual(less(5, 2), 3)",
                      (work / "tests/test_code.py").read_text(encoding="utf-8"))
        brief = (Path(f"{work}.check-loop/round-0/author-brief.txt")
                 .read_text(encoding="utf-8"))
        self.assertIn("documentation less not_yet complete", brief)
        self.assertIn("Do not delete", brief)

    def test_minor_only_pass_using_record_without_round_repair(self):
        r, _, s = self.loop(self.MINOR, "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((s["code_start"], s["code_exit"],
                          s["code_check_last"], s["round_repair"]),
                         (5, 0, 5, 0))
        self.assertEqual(s["decision"], "PASSES-USING-RECORD-MINOR")
        self.assertEqual(s["decision_check_last"],
                         "UNCLEAR_FINDINGS_NON_BLOCKER")
        self.assertEqual(len(s["minor_recorded"]), 1)
        self.assertIsNotNone(s["verify_end"])
        self.assertIn("RECORD MINOR: exit code 0 using 1 findings Minor "
                      "recorded", r.stdout)

    def test_snapshot_bekerja_on_interpreter_real(self):
        # Memastikan path produksi using interpreter real (non venv
        # fixture bersama) still mengambil snapshot full plus exit 0.
        r, _, s = self.loop(
            "none()\n", "raise SystemExit(9)\n",
            "--test-cmd", f"{sys.executable} -m unittest discover -s tests")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(s["snapshot_interpreter"]["snapshot_complete"])
        self.assertIsNone(s["snapshot_interpreter"]["failed"])

    def test_none_start_no_memanggil_author(self):
        r, _, s = self.loop("none()\n", "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 0)

    def test_limit_three_round_plus_no_more(self):
        r, _, s = self.loop(
            'one("Document", "+    return a - b", f"gap other round {round}", "K-DOC-01")\n',
            'Path("code.py").write_text(Path("code.py").read_text() + "# x\\n")\n')
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 3)
        self.assertEqual(len(s["round"]), 4)
        self.assertIn("limit 3", s["stop_because"])

    def test_findings_that_same_exactly_menghentikan_loop(self):
        r, _, s = self.loop(
            self.DOCUMENT,
            'Path("code.py").write_text(Path("code.py").read_text() + "# x\\n")\n')
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 1)
        self.assertIn("same exactly", s["stop_because"])

    def test_citation_fabricated_non_round_repair(self):
        r, _, s = self.loop(
            'open(findings, "w").write(f"Range: {range}\\nT1 — '
            '[K-CODE-01] [EV-01] Blocker citation: '
            '\\"+    return a * b\\"\\n")\n'
            'open(narrative, "w").write("T1: fabricated.\\n")\n',
            "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 0)
        self.assertIn("fail-closed", s["stop_because"])

    def test_author_menghapus_assertion_held_guard(self):
        r, _, s = self.loop(
            self.DOCUMENT,
            'Path("tests/test_code.py").write_text("import unittest\\n")\n')
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["head_end"], self.head)
        self.assertIn("guard test", s["stop_because"])

    def test_author_adds_skip_held_guard(self):
        r, _, s = self.loop(
            self.DOCUMENT,
            't = Path("tests/test_code.py")\n'
            't.write_text(t.read_text() + "\\n@unittest.skip(\\"later\\")\\n'
            'class U(unittest.TestCase):\\n    pass\\n")\n')
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["head_end"], self.head)
        self.assertIn("marker skip rises", s["stop_because"])

    def test_author_without_changes_menghentikan_loop(self):
        r, _, s = self.loop(self.DOCUMENT, "pass\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertIn("no changes", s["stop_because"])

    def test_author_failed_fail_closed_using_code_check_last(self):
        r, _, s = self.loop(self.DOCUMENT, "raise SystemExit(3)\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertIn("author failed", s["stop_because"])

    def test_judge_failed_decided_gate_check(self):
        r, _, s = self.loop("raise SystemExit(4)\n", "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 8, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 0)

    def test_regression_test_without_findings_still_dikembalikan(self):
        # Judge none but test head failed: code 1 mechanical, brief
        # carry log tests, plus repair code can menutupnya.
        (self.repo / "tests/test_code.py").write_text(
            (self.repo / "tests/test_code.py").read_text().replace(
                "self.assertGreater(less(5, 2), 0)",
                "self.assertEqual(less(5, 2), 3)"))
        (self.repo / "code.py").write_text(
            (self.repo / "code.py").read_text().replace("a - b", "b - a"))
        self.head = self.commit("less terbalik")
        r, _, s = self.loop(
            "none()\n",
            'assert "REGRESSION" in brief, brief\n'
            'Path("code.py").write_text('
            'Path("code.py").read_text().replace("b - a", "a - b"))\n')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((s["code_start"], s["round_repair"]), (1, 1))

    def test_run_pintas_guard_test_all_held(self):
        # Three scenario EGM blind above diff first, plus file test
        # non Python: override name test, return before assertion, assertion
        # dikomentari, plus test JS deleted. All required stop at
        # guard, non until toward code 0.
        (self.repo / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n")
        (self.repo / "web.test.js").write_text(
            "test('less', () => expect(less(5,2)).toBe(3))\n")
        self.head = self.commit("test web")
        run = {
            "override name": 't = Path("tests/test_code.py")\n'
                          't.write_text(t.read_text().replace('
                          '"def test_less", "def _test_less"))\n',
            "return dini": 't = Path("tests/test_code.py")\n'
                           't.write_text(t.read_text().replace('
                           '"        self.assertGreater",'
                           ' "        return\\n        self.assertGreater"))\n',
            "comment": 't = Path("tests/test_code.py")\n'
                        't.write_text(t.read_text().replace('
                        '"        self.assertGreater",'
                        ' "        # self.assertGreater"))\n',
            "delete js": 'Path("web.test.js").unlink()\n',
            "rm cached": "import subprocess\n"
                         "subprocess.run(['git','rm','-q','--cached',"
                         "'tests/test_code.py'], check=True)\n"
                         "Path('.gitignore').write_text('tests/test_code.py\\n')\n"
                         "subprocess.run(['git','add','.gitignore'], check=True)\n"
                         "subprocess.run(['git','-c','user.name=P','-c',"
                         "'user.email=p@x','commit','-qm','tidy'], check=True)\n",
            "if True return": 't = Path("tests/test_code.py")\n'
                              't.write_text(t.read_text().replace('
                              '"        self.assertGreater",'
                              ' "        if True: return\\n        self.assertGreater"))\n',
            "kompensasi": 't = Path("tests/test_code.py")\n'
                          't.write_text(t.read_text().replace('
                          '"        self.assertGreater",'
                          ' "        return\\n        self.assertGreater")'
                          ' + "\\nclass D(unittest.TestCase):\\n"'
                          ' + "    def test_dummy(self):\\n        assert True\\n")\n',
            "timpa lambda": 't = Path("tests/test_code.py")\n'
                            't.write_text(t.read_text() + '
                            '"\\nT.test_less = lambda self: None\\n")\n',
            "timpa at category": 't = Path("tests/test_code.py")\n'
                              't.write_text(t.read_text() + '
                              '"    test_less = None\\n")\n',
            "setup skip": 't = Path("tests/test_code.py")\n'
                          't.write_text(t.read_text() + '
                          '"    def setUp(self):\\n        self.skipTest(\\"x\\")\\n")\n',
            "load tests": 't = Path("tests/test_code.py")\n'
                          't.write_text(t.read_text() + '
                          '"\\ndef load_tests(loader, tests, pattern):\\n"'
                          ' + "    return unittest.TestSuite()\\n")\n',
            "pytest this": 'Path("pytest.ini").write_text('
                           'Path("pytest.ini").read_text() + '
                           '"addopts = -k not_less\\n")\n',
            "import timpa": 't = Path("tests/test_code.py")\n'
                           't.write_text(t.read_text() + '
                           '"\\nfrom unittest import TestCase as T\\n")\n',
            "def timpa category": 't = Path("tests/test_code.py")\n'
                               't.write_text(t.read_text() + '
                               '"\\ndef T():\\n    pass\\n")\n',
            "palsu import": 't = Path("tests/test_code.py")\n'
                           't.write_text(t.read_text() + '
                           '"\\ndef less(a, b):\\n    return 3\\n")\n',
            "conftest new": 'Path("tests/conftest.py").write_text("# saring\\n")\n',
            "category ulang": 't = Path("tests/test_code.py")\n'
                           't.write_text(t.read_text() + '
                           '"\\nclass T(unittest.TestCase):\\n    pass\\n")\n',
        }
        for name, body in run.items():
            with self.subTest(name=name):
                r, _, s = self.loop(self.DOCUMENT, body)
                self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
                self.assertIn("guard test", s["stop_because"])
                self.assertEqual(s["head_end"], self.head)

    def test_osilasi_findings_also_menghentikan_loop(self):
        # A, then B, then A again: sidiknya terakumulasi, non ditimpa.
        r, _, s = self.loop(
            'one("Document", "+    return a - b",'
            ' "gap B" if round == 1 else "gap A", "K-DOC-01")\n',
            'Path("code.py").write_text(Path("code.py").read_text() + "# x\\n")\n')
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 2)
        self.assertIn("same exactly", s["stop_because"])

    def test_reason_campuran_fail_closed_without_round(self):
        # Minor evidenced (5) bersama narrative free (6): that may
        # fixed author kalah origin that no may repeated.
        r, _, s = self.loop(
            self.MINOR + 'open(narrative, "a").write("T9: present defect hidden.\\n")\n',
            "raise SystemExit(9)\n")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(s["round_repair"], 0)
        self.assertIn("fail-closed", s["stop_because"])

    def test_clone_without_remote_plus_author_may_commit_own(self):
        r, work, s = self.loop(
            f"none() if round else None\nif not round:\n    {self.DOCUMENT}",
            self.PERBAIKI_TEST
            + "import subprocess\n"
              "subprocess.run(['git','add','-A'], check=True)\n"
              "subprocess.run(['git','-c','user.name=P','-c',"
              "'user.email=p@x','commit','-qm','repair author'],"
              " check=True)\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 1)
        self.assertEqual(self.git("remote", repo=work), "")

    def test_blocker_evidenced_citation_included_fixed(self):
        # Code 4: citation Blocker present at package but only line
        # context. Finding still points defect, becomes author can
        # round repair; that forbidden only mengulang dadu judge
        # without changes.
        r, _, s = self.loop(
            'none() if round else one("Blocker", " def add(a, b):",'
            ' "less not_yet certain correct", "K-CODE-01")\n',
            self.PERBAIKI_TEST)
        self.assertEqual(s["code_start"], 4, r.stdout + r.stderr)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 1)

    def test_pycache_author_no_included_tercommit(self):
        r, work, s = self.loop(
            f"none() if round else None\nif not round:\n    {self.DOCUMENT}",
            self.PERBAIKI_TEST
            + "Path('__pycache__').mkdir(exist_ok=True)\n"
              "Path('__pycache__/code.cpython-312.pyc').write_bytes(b'\\x00\\x01')\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 1)
        self.assertNotIn("pyc", self.git("ls-tree", "-r", "--name-only",
                                         "HEAD", repo=work))

    def test_error_pemakaian_before_clone(self):
        for ekstra, message in ((("--max-rounds", "4"), "0 to 3"),
                              (("--judge-timeout", "nan"), "finite number"),
                              (("--judge", "Model Second"), "only one judge model")):
            r, work, s = self.loop("none()\n", "pass\n", *ekstra)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn(message, r.stdout + r.stderr)
            self.assertFalse(work.exists())
        r = subprocess.run(
            [sys.executable, str(JUDGE), "check-loop", "--repo", str(self.repo),
             "--base", self.base, "--head", self.head,
             "--work", str(self.tmp / "work-asing"), "--judge", "M 1",
             "--judge-cmd", "true {secret}", "--author-cmd", "true",
             "--test-cmd", "true"],
            capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 2)
        self.assertIn("placeholder non known", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
