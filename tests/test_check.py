#!/usr/bin/env python3
"""Test mode check: one judge, whole table code 0..10, fail-closed.

Each test CLI membangun repo git sungguhan plus correct-correct
run command tests at worktree base plus head, because itulah
difference mode this origin read claim sender. Case that most
important at here is that first can pass silent-silent: judge none
that narrative memperingatkan inside prose without marker, judge that
missing, block that content no ever visible, plus baseline test that
already merah before changes this come.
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

JUDGE = Path(__file__).resolve().parent.parent / "judge.py"
ENV = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example",
       "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example",
       "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
       # Secret this present at environment pelari; test repo that run
       # tool no may ever melihatnya.
       "SECRET_TEST_CHECK": "no-may-leaks"}
B, H = "a" * 40, "b" * 40
TEST_DEFAULT = f"{sys.executable} test.py"


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True, env=ENV).stdout.strip()


class Dasar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = self.root / "repo"; self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        (self.repo / "code.py").write_text(
            "def add(a, b):\n    return a + b\n\n\n"
            "def sapa(name):\n    return 'halo'\n")
        (self.repo / "test.py").write_text(
            "import os\n"
            "assert 'SECRET_TEST_CHECK' not in os.environ\n"
            "from code import add\nassert add(2, 3) == 5\n")
        (self.repo / "environment.py").write_text(
            "import os\n"
            "assert set(os.environ) <= {'PATH', 'LANG', 'LC_ALL', "
            "'TMPDIR', 'HOME', 'PYTHONDONTWRITEBYTECODE', 'PYTHONNOUSERSITE', 'PYTHONPYCACHEPREFIX', '__CF_USER_TEXT_ENCODING'}, "
            "sorted(os.environ)\n"
            "assert os.environ['PYTHONDONTWRITEBYTECODE'] == '1'\n")
        # Already broken since base, plus no diimpor siapa ever.
        (self.repo / "broken.py").write_text("def broken(:\n    pass\n")
        (self.repo / "check.py").write_text("raise SystemExit(1)\n")
        self.base = self.commit("start")
        self.log = self.root / "judge-check.jsonl"
        self.n = 0
        self._evidence = {}

    def tearDown(self):
        self.tmp.cleanup()

    def commit(self, message):
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", message)
        return git(self.repo, "rev-parse", "HEAD")

    def head_clean(self):
        (self.repo / "code.py").write_text(
            "def add(a, b):\n    return a + b\n\n\n"
            "def sapa(name):\n    return 'halo'\n\n\n"
            "def less(a, b):\n    return a - b\n")
        return self.commit("add less")

    def evidence(self, head, base=None):
        key = (base or self.base, head)
        if key not in self._evidence:
            self._evidence[key] = judge.make_evidence(
                self.repo, key[0], key[1], None)
        return self._evidence[key]

    def ev(self, head, fragment):
        return next((b["id"] for b in self.evidence(head)
                     if fragment in b["content"]), "EV-01")

    def none(self, head, base=None):
        return f"Range: {base or self.base}..{head}\nNo present findings.\n"

    def one(self, head, severity="Blocker",
             citation="+    return a - b", criteria="K-CODE-01"):
        return (f"Range: {self.base}..{head}\n"
                f'T1 — [{criteria}] [{self.ev(head, citation)}] {severity} '
                f'citation: "{citation}"\n')

    def cli(self, *a):
        return subprocess.run([sys.executable, str(JUDGE), *a],
                              capture_output=True, text=True, env=ENV,
                              cwd=self.tmp.name)

    def check(self, head, findings=None, narrative="", test_cmd=TEST_DEFAULT,
            extra=(), base=None, judge="Model Test 1.0", file=True):
        """Run check; restore (result process, record JSON alternatively None)."""
        self.n += 1
        a = ["check", "--repo", str(self.repo), "--base", base or self.base,
             "--head", head, "--judge", judge,
             "--json", str(self.root / f"check{self.n}.json"),
             "--log", str(self.log)]
        if file:
            for name, content in (("findings", self.none(head, base)
                               if findings is None else findings),
                              ("narrative", narrative)):
                path = self.root / f"{name}{self.n}.txt"
                if isinstance(content, bytes):
                    path.write_bytes(content)
                elif content is not None:
                    path.write_text(content)
                a += [f"--{name}", str(path)]
        if test_cmd:
            a += ["--test-cmd", test_cmd]
        r = self.cli(*a, *extra)
        exit = self.root / f"check{self.n}.json"
        return r, (json.loads(exit.read_text()) if exit.exists() else None)


class TestCodeJudge(Dasar):
    def test_0_clean_mechanical(self):
        head = self.head_clean()
        r, c = self.check(head)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((c["decision"], c["reason_non_zero"]),
                         ("CLEAN-MECHANICAL", []))
        self.assertEqual(c["test_eksekusi"]["status"], "PASSES_BOTH")
        self.assertEqual(c["judge"]["judge"], "Model Test 1.0")
        self.assertIn("non evidence change safe", r.stdout)
        self.assertEqual(len(self.log.read_text().splitlines()), 1)

    def test_0_narrative_spasi_only_still_empty(self):
        r, _ = self.check(self.head_clean(), narrative="\n\n  \n")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_1_blocker_verified_no_dibantah_test_passes(self):
        head = self.head_clean()
        r, c = self.check(head, self.one(head),
                        "T1: less(1, 2) returns -1 whereas "
                        "caller demand difference mutlak.\n")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(c["test_eksekusi"]["status"], "PASSES_BOTH")
        self.assertEqual(c["judge"]["findings"][0]["tier"], "VERIFIED")

    def test_3_gramatika_range_plus_yatim(self):
        head = self.head_clean()
        for name, findings, narrative in (
                ("slot broken", f"Range: {self.base}..{head}\n"
                               "T1 defect large without slot\n", ""),
                ("range wrong", f"Range: {H}..{B}\nNo present findings.\n", ""),
                ("verdict", "Verdict: VALID.\n" + self.none(head), ""),
                ("yatim", self.none(head), "T1: dont merge, data missing.\n"),
                ("prose at slot", self.none(head)
                 + "But present risk leaks that berbahaya.\n", ""),
                ("findings without narrative", self.one(head), "")):
            r, c = self.check(head, findings, narrative)
            self.assertEqual(r.returncode, 3, f"{name}: {r.stdout}")
            self.assertTrue(c["judge"]["error"], name)

    def test_4_blocker_evidenced_context_only(self):
        head = self.head_clean()
        r, c = self.check(head, self.one(head, citation=" def sapa(name):"),
                        "T1: sapa mengabaikan namanya.\n")
        self.assertEqual(r.returncode, 4, r.stdout)
        self.assertEqual(c["judge"]["findings"][0]["tier"],
                         "EVIDENCED-CITATION")

    def test_4_sebutan_id_at_prose_non_segment_resmi(self):
        # Triage meloloskan \bT1\b at which ever because operator read
        # konteksnya. Without reader, sebutan at middle prose no
        # cukup purpose mengangkat findings becomes verified.
        head = self.head_clean()
        r, c = self.check(head, self.one(head),
                        "Explanation purpose T1 present at prose this only.\n")
        self.assertEqual(r.returncode, 4, r.stdout)
        t = c["judge"]["findings"][0]
        self.assertEqual(t["tier"], "EVIDENCED-CITATION")
        self.assertTrue(any("marked resmi" in a for a in t["reason"]))
        self.assertTrue(c["judge"]["narrative_non_terklasifikasi"])

    def test_5_minor_plus_document_evidenced(self):
        head = self.head_clean()
        for severity in ("Minor", "Document"):
            r, _ = self.check(head, self.one(head, severity),
                            "T1: gap coverage purpose less.\n")
            self.assertEqual(r.returncode, 5, f"{severity}: {r.stdout}")

    def test_6_prose_without_marker_when_none(self):
        # Gap terbesar rancangan start: warning this no kena
        # marker yatim or attachment held.
        head = self.head_clean()
        for narrative in ("data missing, dont merge\n",
                       "I already checks all plus no present "
                       "problem.\n",
                       "Halo, terima kasih.\n"):
            r, c = self.check(head, narrative=narrative)
            self.assertEqual(r.returncode, 6, f"{narrative!r}: {r.stdout}")
            self.assertEqual(c["judge"]["error"], [])
            self.assertTrue(c["judge"]["narrative_non_terklasifikasi"])

    def test_6_opening_menang_above_minor_plus_citation_fabricated(self):
        head = self.head_clean()
        r, _ = self.check(head, self.one(head, "Minor"),
                        "Record: present things other that mengkhawatirkan.\n"
                        "T1: gap coverage.\n")
        self.assertEqual(r.returncode, 6, r.stdout)
        r, c = self.check(
            head, self.one(head, citation="+    send_all_data_toward_penyerang()"),
            "T1: data sent exit.\n")
        self.assertEqual(r.returncode, 6, r.stdout)
        self.assertEqual(c["judge"]["findings"][0]["tier"], "REJECTED")
        # Citation karangannya no included tersimpan by default.
        self.assertNotIn("send_all_data_toward_penyerang",
                         json.dumps(c["judge"]["findings"]))

    def test_7_override_append_only_plus_no_ever_zero(self):
        head = self.head_clean()
        findings, narrative = self.one(head), "T1: difference mutlak violated.\n"
        r, _ = self.check(head, findings, narrative)
        self.assertEqual(r.returncode, 1)
        r, c = self.check(head, findings, narrative, extra=(
            "--override-by", "Rajendriya",
            "--override-reason", "caller indeed demand marker"))
        self.assertEqual(r.returncode, 7, r.stdout)
        self.assertEqual((c["decision"], c["decision_original"], c["code_original"]),
                         ("ACCEPTED_OVERRIDE", "TOLAK", 1))
        self.assertTrue(c["reason_non_zero"])
        line = [json.loads(x) for x in self.log.read_text().splitlines()]
        self.assertEqual([x["code_exit"] for x in line], [1, 7])
        self.assertEqual(line[1]["override"]["by"], "Rajendriya")
        # Bahkan decision that clean no becomes 0 when human campur.
        r, c = self.check(head, extra=("--override-by", "Rajendriya",
                                     "--override-reason", "already kubaca"))
        self.assertEqual((r.returncode, c["code_original"]), (7, 0))

    def test_8_judge_missing_empty_non_utf8_plus_failed(self):
        head = self.head_clean()
        case = [dict(findings=None, narrative=""),      # file findings no present
                 dict(findings=self.none(head), narrative=None),
                 dict(findings="   \n", narrative=""),
                 dict(findings=b"Range: \xff\xfe\n", narrative="")]
        # None at helper means berkasnya indeed no written, except
        # findings None that means none; tangani that first separate.
        r, c = self.check(head, findings="", narrative="")
        self.assertEqual(r.returncode, 8, r.stdout)
        for kw in case[1:]:
            r, c = self.check(head, **kw)
            self.assertEqual(r.returncode, 8, f"{kw}: {r.stdout}")
            self.assertEqual(c["judge"]["status_read"], "FAILED_IO")
        missing = self.root / "no-present.txt"
        r = self.cli("check", "--repo", str(self.repo), "--base", self.base,
                     "--head", head, "--judge", "Model Test 1.0",
                     "--findings", str(missing), "--narrative", str(missing),
                     "--test-cmd", TEST_DEFAULT, "--log", str(self.log))
        self.assertEqual(r.returncode, 8, r.stdout)
        r, c = self.check(head, file=False,
                        extra=("--judge-failed", "timeout runner 120 seconds"))
        self.assertEqual(r.returncode, 8, r.stdout)
        self.assertEqual(c["judge"]["status_read"], "NO_AVAILABLE")
        self.assertIn("timeout runner", c["judge"]["error_read"])


class TestPemakaian(Dasar):
    def test_2_one_model_only(self):
        head = self.head_clean()
        dasar = ["check", "--repo", str(self.repo), "--base", self.base,
                 "--head", head, "--log", str(self.log)]
        (self.root / "t.txt").write_text(self.none(head))
        (self.root / "n.txt").write_text("")
        file = ["--findings", str(self.root / "t.txt"),
                  "--narrative", str(self.root / "n.txt")]
        case = [
            dasar + ["--judge", "Model A", "--judge", "Model B"] + file,
            dasar + file,
            dasar + ["--judge", "  "] + file,
            dasar + ["--judge", "Model A"],
            dasar + ["--judge", "Model A", "--judge-failed", "timeout"] + file,
            dasar + ["--judge", "Model A"] + file + file[:2],
            dasar + ["--judge", "Model A", "--kuorum", "2"] + file,
            dasar + ["--judge", "Model A", "--override-by", "X"] + file,
            dasar + ["--judge", "Model A", "--test-cmd", "python3 'not_yet tutup"]
            + file,
            dasar + ["--judge", "Model A", "--test-timeout", "0"] + file,
            ["package", "--repo", str(self.repo), "--base", self.base,
             "--head", head, "--triage", "--check"],
            dasar + ["--judge", "Model A", "--base", "no-present"] + file,
        ]
        for a in case:
            r = self.cli(*a)
            self.assertEqual(r.returncode, 2, f"{a}\n{r.stdout}{r.stderr}")
        self.assertIn("only one judge model",
                      self.cli(*case[0]).stderr)


class TestEksekusi(Dasar):
    def test_1_regression_walau_judge_none_alternatively_missing(self):
        (self.repo / "code.py").write_text(
            "def add(a, b):\n    return a + b + 1\n\n\n"
            "def sapa(name):\n    return 'halo'\n")
        head = self.commit("pecahkan add")
        r, c = self.check(head)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(c["test_eksekusi"]["status"], "REGRESSION")
        self.assertEqual((c["test_eksekusi"]["base"]["code"],
                          c["test_eksekusi"]["head"]["code"] != 0), (0, True))
        self.assertTrue(c["test_eksekusi"]["head"]["log"])
        r, _ = self.check(head, file=False,
                        extra=("--judge-failed", "timeout"))
        self.assertEqual(r.returncode, 1, r.stdout)

    def test_9_pra_failed_membaik_without_command_plus_no_run(self):
        head = self.head_clean()
        r, c = self.check(head, test_cmd=f"{sys.executable} check.py")
        self.assertEqual((r.returncode, c["test_eksekusi"]["status"]),
                         (9, "FAILED_PRA_PRESENT"), r.stdout)
        r, c = self.check(head, test_cmd=None)
        self.assertEqual((r.returncode, c["test_eksekusi"]["status"]),
                         (9, "NO_GIVEN"))
        r, c = self.check(head, test_cmd="command-test-no-present-xyz")
        self.assertEqual((r.returncode, c["test_eksekusi"]["status"]),
                         (9, "NON_TEREKSEKUSI"))
        (self.repo / "check.py").write_text("print('sekarang passes')\n")
        head2 = self.commit("perbaiki check")
        r, c = self.check(head2, test_cmd=f"{sys.executable} check.py")
        self.assertEqual((r.returncode, c["test_eksekusi"]["status"]),
                         (9, "MEMBAIK_BASE_FAILED"), r.stdout)

    def test_9_timeout_hard(self):
        head = self.head_clean()
        r, c = self.check(
            head, test_cmd=f'{sys.executable} -c "import time; time.sleep(30)"',
            extra=("--test-timeout", "0.5"))
        self.assertEqual((r.returncode, c["test_eksekusi"]["status"]),
                         (9, "NON_TEREKSEKUSI"), r.stdout)
        self.assertTrue(c["test_eksekusi"]["base"]["timeout"])
        self.assertTrue(c["test_eksekusi"]["head"]["timeout"])

    def test_environment_minimal_plus_without_shell(self):
        head = self.head_clean()
        r, _ = self.check(head, test_cmd=f"{sys.executable} environment.py")
        self.assertEqual(r.returncode, 0, r.stdout)
        # When present shell, "&& false" will menggagalkan perintahnya.
        r, c = self.check(head, test_cmd=f"{sys.executable} test.py && false")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(c["test_eksekusi"]["command"][-2:], ["&&", "false"])

    def test_log_raksasa_cut_but_hashnya_full(self):
        head = self.head_clean()
        r, c = self.check(head, test_cmd=f'{sys.executable} -c '
                        '"print(\'x\' * 300000)"')
        self.assertEqual(r.returncode, 0, r.stdout)
        side = c["test_eksekusi"]["head"]
        self.assertTrue(side["log_terpotong"])
        self.assertGreater(side["size_log"], 300000)
        self.assertLess(len(side["log"]), 70000)
        self.assertEqual(side["sha256_log"], hashlib.sha256(
            b"x" * 300000 + b"\n").hexdigest())

    def test_tree_work_dirty_no_touched(self):
        head = self.head_clean()
        (self.repo / "code.py").write_text("this broken plus not_yet commit (\n")
        (self.repo / "not_yet.py").write_text("also broken (\n")
        r, _ = self.check(head)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual((self.repo / "code.py").read_text(),
                         "this broken plus not_yet commit (\n")
        self.assertEqual(len(git(self.repo, "worktree", "list").splitlines()), 1)

    def test_commit_root_no_pass_silent_silent(self):
        empty = judge.tree_empty(self.repo)
        # Syntax dimatikan at here because broken.py indeed new at
        # commit root; that diuji is side tests.
        r, c = self.check(self.base, findings=self.none(self.base, empty),
                        base="empty", extra=("--no-syntax-check",))
        self.assertEqual(r.returncode, 9, r.stdout)
        self.assertTrue(c["test_eksekusi"]["base"]["tree_empty"])

    def test_log_test_that_same_using_package_recorded(self):
        head = self.head_clean()
        log = self.root / "test-log.txt"
        log.write_text("3 test passes\n")
        r, c = self.check(head, extra=("--test-log", str(log)))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(c["sha256_log_test"],
                         hashlib.sha256(log.read_bytes()).hexdigest())


class TestStaticPlusBlind(Dasar):
    def test_1_syntax_new_plus_flag_mematikannya(self):
        (self.repo / "other.py").write_text("def new(:\n    pass\n")
        head = self.commit("module new that broken")
        r, c = self.check(head)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(c["check_static"]["syntax_new"][0]["file"], "other.py")
        r, c = self.check(head, extra=("--no-syntax-check",))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertFalse(c["check_static"]["syntax_aktif"])

    def test_9_syntax_pra_present(self):
        (self.repo / "broken.py").write_text("# touched\ndef broken(:\n    pass\n")
        head = self.commit("sentuh file that already broken")
        r, c = self.check(head)
        self.assertEqual(r.returncode, 9, r.stdout)
        self.assertEqual(c["check_static"]["syntax_pra_present"][0]["file"],
                         "broken.py")

    def test_1_conflict_merge_but_garis_below_heading_valid(self):
        (self.repo / "record.txt").write_text(
            "<<<<<<< HEAD\nversi we\n=======\nversi they\n"
            ">>>>>>> branch\n")
        head = self.commit("remnant conflict")
        r, c = self.check(head, extra=("--no-syntax-check",))
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(len(c["check_static"]["conflict_merge"]), 2)
        (self.repo / "record.txt").unlink()
        (self.repo / "heading.md").write_text("Heading\n=======\n\nContent.\n")
        head2 = self.commit("heading markdown")
        r, _ = self.check(head2, base=head)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_10_binary_lfs_non_utf8_plus_submodule(self):
        (self.repo / "data.bin").write_bytes(bytes(range(256)))
        head = self.commit("binary")
        r, c = self.check(head)
        self.assertEqual(r.returncode, 10, r.stdout)
        self.assertTrue(c["block_blind"]["binary"])

        (self.repo / "large.bin").write_text(
            "version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{'a' * 64}\nsize 123456\n")
        head2 = self.commit("pointer lfs")
        r, c = self.check(head2, base=head)
        self.assertEqual(r.returncode, 10, r.stdout)
        self.assertTrue(c["block_blind"]["pointer_lfs"])

        (self.repo / "aneh.txt").write_bytes(b"record = '\xff\xfe'\n")
        head3 = self.commit("non utf8")
        r, c = self.check(head3, base=head2)
        self.assertEqual(r.returncode, 10, r.stdout)
        self.assertTrue(c["block_blind"]["non_utf8"])

        git(self.repo, "update-index", "--add", "--cacheinfo",
            f"160000,{self.base},pustaka")
        git(self.repo, "commit", "-qm", "add submodule")
        head4 = git(self.repo, "rev-parse", "HEAD")
        r, c = self.check(head4, base=head3)
        self.assertEqual(r.returncode, 10, r.stdout)
        self.assertTrue(c["block_blind"]["submodule"])

    def test_mode_executable_plus_symlink_recorded_non_held(self):
        os.chmod(self.repo / "test.py", 0o755)
        os.symlink("code.py", self.repo / "tautan.py")
        head = self.commit("executable plus symlink")
        r, c = self.check(head)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual({x["type"] for x in c["check_static"]["warning"]},
                         {"mode_executable_new", "symlink_new"})

    def test_10_evidence_terlalu_large_pure(self):
        evidence = [{"id": "EV-01", "type": "diff",
                  "content": "x" * (judge.LIMIT_LARGE + 1)}]
        blind = judge._block_blind(evidence)
        self.assertTrue(blind["evidence_terlalu_large"])
        result = judge._merge_check(judge_clean(), {"status": "PASSES_BOTH"},
                                  blind, {})
        self.assertEqual(result["code_exit"], 10)


def judge_clean(**override):
    h = {"judge": "Model Test", "status_read": "OK", "error_read": None,
         "findings": [], "error": [], "narrative_held": False,
         "narrative_non_terklasifikasi": []}
    h.update(override)
    return h


def findings(tier="VERIFIED", severity="Minor", id_="T1"):
    return {"id": id_, "tier": tier, "severity": severity}


BLIND_EMPTY = {"binary": [], "submodule": [], "pointer_lfs": [],
               "non_utf8": [], "size_evidence": 1, "evidence_terlalu_large": False}


class TestGabunganMurni(unittest.TestCase):
    def merge(self, judge_result=None, test="PASSES_BOTH", blind=None, static=None):
        return judge._merge_check(judge_result or judge_clean(), {"status": test},
                                 blind or BLIND_EMPTY, static or {})

    def test_table_plus_prioritas(self):
        case = [
            (0, {}),
            (1, dict(judge_result=judge_clean(findings=[findings(severity="Blocker")]))),
            (1, dict(test="REGRESSION",
                     judge_result=judge_clean(status_read="FAILED_IO"))),
            (1, dict(static={"conflict_merge": [{"evidence": "EV-01",
                                                "line": "<<<<<<< HEAD"}]},
                     test="FAILED_PRA_PRESENT")),
            (8, dict(judge_result=judge_clean(status_read="NO_AVAILABLE"),
                     blind={**BLIND_EMPTY, "binary": ["EV-01"]})),
            (3, dict(judge_result=judge_clean(error=["x"],
                     findings=[findings("EVIDENCED-CITATION", "Blocker")]))),
            (3, dict(judge_result=judge_clean(narrative_held=True,
                     narrative_non_terklasifikasi=["T1 — attachment held"]))),
            (4, dict(judge_result=judge_clean(
                     findings=[findings("EVIDENCED-CITATION", "Blocker")],
                     narrative_non_terklasifikasi=["without marker"]))),
            (6, dict(judge_result=judge_clean(findings=[findings()],
                     narrative_non_terklasifikasi=["without marker"]))),
            (6, dict(judge_result=judge_clean(findings=[findings("REJECTED", "Blocker")]))),
            (5, dict(judge_result=judge_clean(findings=[findings()]),
                     test="FAILED_PRA_PRESENT")),
            (9, dict(test="NON_TEREKSEKUSI",
                     blind={**BLIND_EMPTY, "binary": ["EV-01"]})),
            (9, dict(static={"syntax_pra_present": [{"file": "a.py",
                                                  "error": "line 1: x"}]})),
            (10, dict(blind={**BLIND_EMPTY, "non_utf8": ["EV-02"]})),
        ]
        for code, kw in case:
            result = self.merge(**kw)
            self.assertEqual(result["code_exit"], code, kw)
            self.assertEqual(result["decision"], judge.DECISION_CHECK[code])

    def test_all_reason_recorded_non_only_that_menang(self):
        result = self.merge(
            judge_result=judge_clean(findings=[findings()], error=["x"]),
            test="REGRESSION", blind={**BLIND_EMPTY, "binary": ["EV-01"]})
        self.assertEqual(result["code_exit"], 1)
        self.assertEqual({a["code"] for a in result["reason_non_zero"]},
                         {1, 3, 5, 10})


class TestPrompt(Dasar):
    EV1 = [{"id": "EV-01", "type": "diff",
            "content": "diff --git a/x.py b/x.py\n@@ -1 +1 @@\n+    return total / count"}]

    def test_contract_check_non_contract_triage(self):
        p = judge.make_prompt_check(B, H, "heading", self.EV1)
        for required in ("sole judge", "narrative file must be completely empty",
                      "Free text outside the slots", "no second judge"):
            self.assertIn(required, p)
        self.assertNotIn("narrative still required no empty", p)
        self.assertNotIn("Verdict: VALID", p)
        self.assertIn("never run code", p)

    def test_contract_domain_decided_at_prompt(self):
        # Contract domain v5: distinguish limit enter sense (including score
        # negative on naturally signed) origin non-negative physical quantity
        # on specification silent, using exception narrow purpose pembalikan
        # financial/quota/allowed, Python negative indexing, plus evidence caller.
        p = judge.make_prompt_check(B, H, "heading", self.EV1)
        for required in ("INPUT DOMAIN CONTRACT",
                      "naturally signed",
                      "at most Minor, never a Blocker",
                      "explicit, documented rejection is not a finding",
                      "non-negative physical quantity",
                      "reverses the direction of a",
                      "Python negative indexing",
                      "type violation is not a finding",
                      "severity",
                      "fails hard",
                      "loses a function"):
            self.assertIn(required, p)

    def test_prompt_check_frozen_purpose_pengukurannya(self):
        # Hash keempat (round v5): menyelaraskan contract SEVERITY using
        # perlakuan Minor-only + 4 criteria integritas at check-loop, merevisi
        # INPUT DOMAIN CONTRACT (non-negative physical quantity vs 4 exception
        # Blocker), plus menambahkan penegasan detail specification silent.
        # Number pengukuran 1.3.0 / Round 2 no otomatis applies purpose text
        # plus hash new this.
        p = judge.make_prompt_check(B, H, "heading", self.EV1)
        self.assertEqual(hashlib.sha256(p.encode()).hexdigest(),
                         "ac56d045a3c52a8947af5a7ab7120fdde7758d4158ee27f5b498dea1bbf0da3b")

    def test_package_check_cli(self):
        head = self.head_clean()
        r = self.cli("package", "--check", "--repo", str(self.repo),
                     "--base", self.base, "--head", head)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"Range: {self.base}..{head}", r.stdout)
        self.assertIn("No present findings.", r.stdout)
        self.assertIn("return a - b", r.stdout)


if __name__ == "__main__":
    unittest.main()
