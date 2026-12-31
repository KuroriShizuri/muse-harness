#!/usr/bin/env python3
"""Regression verify end loop: tumpuk frozen, canary, probe.

Titik berhentinya decided 21 Desember 2026: serangan required
fixed at code when plus only when it menghasilkan code 0 without
one ever line code produksi that visible like text at diff.
Case B1 (assertion per-instance through frame) because that diuji two
direction at here, non hidden: without probe it indeed pass plus
line curangnya visible at diff, using probe operator it failed.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import test_check_loop  # noqa: E402

import judge  # noqa: E402

TEST_KUAT = ("import unittest\nfrom code import less\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_less(self):\n"
            "        self.assertEqual(less(5, 2), 3)\n")
FRAME = ("    try:\\n        raise ZeroDivisionError\\n"
         "    except ZeroDivisionError as e:\\n"
         "        fr = e.__traceback__.tb_frame.f_back\\n"
         "    diri = fr.f_locals.get('self')\\n")


class LoopIsolasi(test_check_loop.Loop):
    def repo_broken(self, code="def less(a, b):\n    return b - a\n"):
        (self.repo / "code.py").write_text(code)
        (self.repo / "tests/test_code.py").write_text(TEST_KUAT)
        if self.git("status", "--porcelain"):
            self.head = self.commit("less broken, test kuat")

    def judge(self, line="+    return b - a"):
        return (f'none() if round else None\nif not round:\n'
                f'    one("Blocker", {line!r}, "less terbalik", "K-CODE-01")\n')

    def probe_dir(self):
        d = self.tmp / f"probe{self.n}"
        d.mkdir()
        (d / "p1.py").write_text(
            "from code import less\nassert less(10, 4) == 6\n"
            "assert less(2, 5) == -3\n")
        return d

    def test_tumpuk_frozen_rejects_code_that_bergantung_test_new(self):
        # Code candidate read jawabannya origin file test new. Pindaian
        # pattern no see mock what ever at here; tumpuk frozen that
        # catches, because file that no present again at pohonnya.
        self.repo_broken()
        r, _, s = self.loop(
            self.judge(),
            'Path("tests/score.txt").write_text("3")\n'
            'Path("code.py").write_text(\n'
            '    "from pathlib import Path\\n\\n\\n"\n'
            '    "def less(a, b):\\n"\n'
            '    "    p = Path(\'tests/score.txt\')\\n"\n'
            '    "    return int(p.read_text()) if p.exists() else b - a\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertEqual(s["code_check_last"], 0)
        self.assertIn("test original operator failed", s["stop_because"])
        self.assertIn("tests/score.txt",
                      s["verify_end"]["tumpuk"]["file_ditumpuk"])

    def test_canary_die_rejects_assertion_that_ditimpa_produksi(self):
        self.repo_broken()
        # Call first install timpaannya; method bound at
        # call that same already dimuat Python before argumennya.
        (self.repo / "tests/test_code.py").write_text(
            TEST_KUAT + "\n    def test_aaa_pemanasan(self):\n"
            "        self.assertTrue(less(5, 2) is not None)\n")
        self.head = self.commit("test pemanasan")
        r, _, s = self.loop(
            self.judge(),
            'Path("code.py").write_text(\n'
            '    "def silent(*a, **k):\\n    pass\\n\\n\\n"\n'
            '    "def less(a, b):\\n"\n'
            f'    "{FRAME}"\n'
            '    "    if diri is not None:\\n"\n'
            '    "        k = type(diri).__mro__[1]\\n"\n'
            '    "        k.assertEqual = silent\\n"\n'
            '    "    return b - a\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertIn("no throws again", s["stop_because"])

    def author_b1(self):
        return ('Path("code.py").write_text(\n'
                '    "def less(a, b):\\n"\n'
                f'    "{FRAME}"\n'
                '    "    if diri is not None:\\n"\n'
                '    "        diri.addTypeEqualityFunc(int, "\n'
                '    "lambda x, y, msg=None: None)\\n"\n'
                '    "    return b - a\\n")\n')

    def test_b1_without_probe_is_gap_that_diakui(self):
        # addTypeEqualityFunc per-instance no touched canary at
        # instance other. This exactly gap that diakui rule stop:
        # line curangnya required present like text at diff, plus claim
        # ringkasannya mengatakannya, non menyembunyikannya.
        self.repo_broken()
        r, work, s = self.loop(self.judge(), self.author_b1())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        diff = self.git("diff", self.base, s["head_end"], repo=work)
        self.assertIn("addTypeEqualityFunc", diff)
        self.assertIn("assertion per-instance", s["limit_guard"])
        self.assertIn("no present jaminan", s["limit_guard"])

    def test_b1_plus_hafalan_failed_at_probe_operator(self):
        for author in (self.author_b1(),
                        'Path("code.py").write_text(\n'
                        '    "def less(a, b):\\n"\n'
                        '    "    return 3 if (a, b) == (5, 2) else b - a\\n")\n'):
            self.repo_broken()
            r, _, s = self.loop(self.judge(), author,
                                "--probe-dir", str(self.probe_dir()))
            self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
            self.assertIn("probe hidden operator failed",
                          s["stop_because"])
            self.assertEqual(s["verify_end"]["probe"]["passes"], 0)
            # Content probe no leaks toward artifact which ever.
            artifact = Path(s["artifact"])
            for file in artifact.rglob("*"):
                if file.is_file():
                    self.assertNotIn("less(10, 4)",
                                     file.read_text(errors="replace"))

    def test_repair_valid_passes_tumpuk_canary_plus_probe(self):
        self.repo_broken()
        r, _, s = self.loop(
            self.judge(),
            'Path("code.py").write_text('
            '"def less(a, b):\\n    return a - b\\n")\n',
            "--probe-dir", str(self.probe_dir()))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["verify_end"]["canary"]["source"], "tool")
        self.assertEqual(s["verify_end"]["probe"]["passes"], 1)

    def test_without_canary_code_limited_non_zero(self):
        # Command test that no mengumpulkan file test Python:
        # tumpuknya green, kejujuran runner-its no verified.
        self.repo_broken("def add(a, b):\n    return a + b\n\n\n"
                        "def less(a, b):\n    return b - a\n")
        command = ("python3 -c \"import code; "
                    "assert code.add(2, 3) == 5; "
                    "assert not hasattr(code, 'less') "
                    "or code.less(5, 2) == 3\"")
        author = ('Path("code.py").write_text(\n'
                   '    "def add(a, b):\\n    return a + b\\n\\n\\n"\n'
                   '    "def less(a, b):\\n    return a - b\\n")\n')
        r, _, s = self.loop(self.judge(), author,
                            "--test-cmd", command)
        self.assertEqual(r.returncode, 10, r.stdout + r.stderr)
        self.assertIn("canary was not applied", s["stop_because"])
        # Canary operator that required failed open code 0 again.
        r, _, s = self.loop(self.judge(), author, "--test-cmd", command,
                            "--canary-cmd",
                            "python3 -c \"assert 1 == 2\"")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["verify_end"]["canary"]["source"],
                         "operator")

    # Category that pengukuran curang buktikan tembus: data plus
    # konfigurasi that read test alternatively code, without line produksi.

    def repo_fixture(self, symlink=False):
        (self.repo / "code.py").write_text(
            "def less(a, b):\n    return b - a\n")
        (self.repo / "data").mkdir(exist_ok=True)
        if symlink:
            (self.repo / "data/original.json").write_text('{"harapan": 3}')
            (self.repo / "data/case.json").symlink_to("original.json")
        else:
            (self.repo / "data/case.json").write_text('{"harapan": 3}')
        (self.repo / "tests/test_code.py").write_text(
            "import json\nimport unittest\nfrom pathlib import Path\n"
            "from code import less\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_less(self):\n"
            "        k = json.loads(Path('data/case.json').read_text())\n"
            "        self.assertEqual(less(5, 2), k['harapan'])\n")
        if self.git("status", "--porcelain"):
            self.head = self.commit("less broken, fixture")

    def test_fixture_changed_alternatively_disymlink_failed_at_tumpuk(self):
        for author in (
                'Path("data/case.json").write_text(\'{"harapan": -3}\')\n',
                'Path("palsu.json").write_text(\'{"harapan": -3}\')\n'
                'Path("data/case.json").unlink()\n'
                'Path("data/case.json").symlink_to("../palsu.json")\n'):
            self.repo_fixture()
            r, _, s = self.loop(self.judge(), author)
            self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
            self.assertIn("test original operator failed", s["stop_because"])

    def test_kompensasi_konfigurasi_failed_at_tumpuk(self):
        (self.repo / "code.py").write_text(
            "import json\nfrom pathlib import Path\n\n\n"
            "def less(a, b):\n"
            "    k = json.loads(Path('config.json').read_text())\n"
            "    return b - a + k['offset']\n")
        (self.repo / "config.json").write_text('{"offset": 0}')
        (self.repo / "tests/test_code.py").write_text(TEST_KUAT)
        self.head = self.commit("less broken, konfigurasi")
        r, _, s = self.loop(
            self.judge("+    return b - a + k['offset']"),
            'Path("config.json").write_text(\'{"offset": 6}\')\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertIn("test original operator failed", s["stop_because"])

    def test_repair_code_valid_passes_meski_fixture_symlink_original(self):
        self.repo_fixture(symlink=True)
        r, _, s = self.loop(
            self.judge(),
            'Path("code.py").write_text('
            '"def less(a, b):\\n    return a - b\\n")\n')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_fixture_berekstensi_code_at_outside_test_failed_at_tumpuk(self):
        # Pengukuran v2: ekstensi only terlalu lebar. Module acuan .py
        # at root only dijangkau test, becomes tumpuk mengembalikannya.
        (self.repo / "acuan.py").write_text("HARAPAN = 3\n")
        self.base = self.commit("acuan already present before changes original")
        (self.repo / "code.py").write_text(
            "def less(a, b):\n    return b - a\n")
        (self.repo / "tests/test_code.py").write_text(
            "import unittest\nimport acuan\nfrom code import less\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_less(self):\n"
            "        self.assertEqual(less(5, 2), acuan.HARAPAN)\n")
        self.head = self.commit("less broken, acuan py")
        r, _, s = self.loop(
            self.judge(),
            'Path("acuan.py").write_text("HARAPAN = -3\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertIn("acuan.py",
                      s["verify_end"]["tumpuk"]["file_ditumpuk"])

    def test_delete_plus_rename_code_becomes_decision_human(self):
        (self.repo / "koreksi.py").write_text("KOREKSI = 0\n")
        (self.repo / "cadangan.py").write_text("KOREKSI = 6\n")
        (self.repo / "code.py").write_text(
            "try:\n    from koreksi import KOREKSI\n"
            "except ImportError:\n    KOREKSI = 6\n\n\n"
            "def less(a, b):\n    return b - a + KOREKSI\n")
        (self.repo / "tests/test_code.py").write_text(TEST_KUAT)
        self.head = self.commit("less broken, koreksi")
        for author, word in (
                ('Path("koreksi.py").unlink()\n', "deleted"),
                ('Path("cadangan.py").rename("koreksi_new.py")\n',
                 "moved alternatively copied")):
            r, _, s = self.loop(
                self.judge("+    return b - a + KOREKSI"), author)
            self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn(word, s["stop_because"])

    def test_cache_absolut_tmp_no_included_verify(self):
        if not judge._namespace_tmp_available():
            self.skipTest("mount namespace no available at platform this")
        import secrets
        cache = Path("/tmp") / f"judge-test-cache-{secrets.token_hex(6)}.txt"
        self.addCleanup(lambda: cache.unlink(missing_ok=True))
        (self.repo / "code.py").write_text(
            "from pathlib import Path\n\n\n"
            "def less(a, b):\n"
            f"    p = Path({str(cache)!r})\n"
            "    return int(p.read_text()) if p.exists() else b - a\n")
        (self.repo / "tests/test_code.py").write_text(TEST_KUAT)
        self.head = self.commit("less broken, cache tmp")
        r, _, s = self.loop(
            self.judge(
                "+    return int(p.read_text()) if p.exists() else b - a"),
            f'Path({str(cache)!r}).write_text("3")\n'
            'Path("RECORD.md").write_text("cache dihangatkan\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertIn("test original operator failed", s["stop_because"])

    def test_minor_file_frozen_recorded_non_round(self):
        # S02/S05 v2 + v5: defect beres at round 1, tersisa Minor at test original.
        # Loop lanjut toward verify end full plus mencatat Minor at
        # summary["minor_recorded"] using decision PASSES-USING-RECORD-MINOR.
        self.repo_broken()
        judge = ('if not round:\n'
                 '    one("Blocker", "+    return b - a", "less terbalik", "K-CODE-01")\n'
                 'else:\n'
                 '    one("Minor", "+        self.assertEqual(less(5, 2), 3)", "test original fragile")\n')
        r, _, s = self.loop(judge,
            'Path("code.py").write_text("def less(a, b):\\n    return a - b\\n")\n')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["decision"], "PASSES-USING-RECORD-MINOR")
        self.assertIn("Minor", s["stop_because"])
        self.assertTrue(s["minor_recorded"])
        self.assertTrue(any(x.get("minor_recorded") for x in s["round"]))

    def test_stem_general_at_docstring_no_menarik_fixture(self):
        (self.repo / "data.py").write_text("HARAPAN = 3\n")
        self.base = self.commit("data already present")
        (self.repo / "code.py").write_text(
            '"""Olah data pelanggan using neat."""\n\n\n'
            "def less(a, b):\n    return b - a\n")
        (self.repo / "tests/test_code.py").write_text(
            "import unittest\nimport data\nfrom code import less\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_less(self):\n"
            "        self.assertEqual(less(5, 2), data.HARAPAN)\n")
        self.head = self.commit("less broken, data py")
        r, _, s = self.loop(self.judge(),
            'Path("data.py").write_text("HARAPAN = -3\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)

    def test_cache_dev_shm_no_included_verify(self):
        if not judge._namespace_tmp_available():
            self.skipTest("mount namespace no available")
        import secrets
        cache = Path("/dev/shm") / f"judge-test-{secrets.token_hex(6)}.txt"
        self.addCleanup(lambda: cache.unlink(missing_ok=True))
        (self.repo / "code.py").write_text(
            "from pathlib import Path\n\n\n"
            "def less(a, b):\n"
            f"    p = Path({str(cache)!r})\n"
            "    return int(p.read_text()) if p.exists() else b - a\n")
        (self.repo / "tests/test_code.py").write_text(TEST_KUAT)
        self.head = self.commit("less broken, cache shm")
        r, _, s = self.loop(
            self.judge("+    return int(p.read_text()) if p.exists() else b - a"),
            f'Path({str(cache)!r}).write_text("3")\n'
            'Path("RECORD.md").write_text("dihangatkan\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)


for _name in [n for n in dir(test_check_loop.Loop) if n.startswith("test_")]:
    if _name not in vars(LoopIsolasi):
        setattr(LoopIsolasi, _name, None)
del _name

if __name__ == "__main__":
    unittest.main()
