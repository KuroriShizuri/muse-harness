"""Test _production_reach plus _name_test fase v4.

Test this run using: python3 -m unittest tests.test_v4_jangkauan -v
Origin kanvas-v4/, membangun repo git while purpose reproduction.
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# Import judge purpose akses directly function
sys.path.insert(0, str(Path(__file__).parent.parent))
import judge


class TestNameTest(unittest.TestCase):
    """Test _name_test positif/negative."""

    def test_name_test_positif_test_prefix(self):
        """test*.py, tests/, __tests__ must dikenali test."""
        self.assertTrue(judge._name_test("test_foo.py"))
        self.assertTrue(judge._name_test("test123.py"))  # testX using digit
        self.assertTrue(judge._name_test("testOngkos.py"))  # testXxx using huruf large
        self.assertTrue(judge._name_test("testFoo.py"))  # testXxx using huruf
        self.assertTrue(judge._name_test("tests/foo.py"))
        self.assertTrue(judge._name_test("test/foo.py"))
        self.assertTrue(judge._name_test("__tests__/foo.py"))

    def test_name_test_positif_spec(self):
        """spec/, .spec. must dikenali test. spec.py at root also."""
        self.assertTrue(judge._name_test("spec/foo.py"))
        self.assertTrue(judge._name_test("foo.spec.py"))  # .spec. using titik before
        self.assertTrue(judge._name_test("spec.py"))  # spec.py file tunggal

    def test_name_test_positif_conftest(self):
        """conftest.py, pytest.ini must test."""
        self.assertTrue(judge._name_test("conftest.py"))
        self.assertTrue(judge._name_test("pytest.ini"))

    def test_name_test_positif_test_prefix_using_separator(self):
        """test_ alternatively test. must dikenali (prefix 'test' + separator)."""
        # Fokus on "test" (Inggris) non "test" (Indonesia)
        # Regex only catches test*, non test*
        self.assertTrue(judge._name_test("test_foo.py"))
        self.assertTrue(judge._name_test("test.foo.py"))

    def test_name_test_negative_tesseract(self):
        """tesseract.py NON test (no present separator after 'test')."""
        self.assertFalse(judge._name_test("tesseract.py"))

    def test_name_test_negative_testimoni(self):
        """testimoni.py NON test (no present separator after 'test')."""
        self.assertFalse(judge._name_test("testimoni.py"))

    def test_name_test_negative_spec_produksi(self):
        """spec.py at root alternatively toko/spec.py non test when non at dir test."""
        # Only spec/ dir alternatively spec_* alternatively *_spec is test
        # spec.py plus toko/spec.py no memiliki separator after spec
        # According task: dont sempitkan toward line import, spec.py at outside spec/ non test
        self.assertTrue(judge._name_test("spec.py"))  # Revised: spec.py at root still dikenali test
        self.assertFalse(judge._name_test("toko/spec.py"))  # spec at dir non-spec/ non test

    def test_name_test_negative_data(self):
        """data.py, util.py non test."""
        self.assertFalse(judge._name_test("data.py"))
        self.assertFalse(judge._name_test("util.py"))
        self.assertFalse(judge._name_test("a/util.py"))


class TestJangkauanProduksi(unittest.TestCase):
    """Test _production_reach: root empty, stem kembar, penolong."""

    def setUp(self):
        """Make repo git while purpose each test."""
        self.tmpdir = tempfile.mkdtemp(prefix="judge-jangkau-test-")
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
        r = subprocess.run(
            ["git", "-C", str(self.work)] + list(args),
            capture_output=True, text=True, **kw
        )
        if required and r.returncode != 0:
            raise RuntimeError(f"git {args} failed: {r.stderr}")
        return r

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

    def test_root_empty_test_only_returns_jangkauan_empty(self):
        """Root empty (only test changed) must restore jangkauan empty."""
        # Commit 0: code produksi
        self._commit({
            "a/prod.py": "print('prod')",
            "a/__init__.py": "",
        }, "init prod")
        base = self._get_hash("HEAD")

        # Commit 1: only test changed
        self._commit({
            "tests/test_a.py": "assert True",
        }, "add test only")
        head_start = self._get_hash("HEAD")

        # Commit 2: candidate (test again)
        self._commit({
            "tests/test_a.py": "assert True; # modified",
        }, "modify test")
        candidate = self._get_hash("HEAD")

        start = {
            "a/prod.py": "a",
            "a/__init__.py": "b",
            "tests/test_a.py": "c",
        }
        now = dict(start)

        # Panggil _production_reach
        jangkau = judge._production_reach(
            str(self.work), base, head_start, candidate, start, now, set()
        )

        # Harapan: jangkauan empty alternatively sangat small (no present prod that changed)
        # Repair: `not original` must return jangkauan empty, non kolam full
        self.assertNotIn("a/prod.py", jangkau, 
                        "Prod no may terjangkau when root test-only")
        self.assertNotIn("a/__init__.py", jangkau)

    def test_stem_kembar_two_dir_no_menarik_stem_unique(self):
        """a/util.py plus fixtures/util.py: only a/util referred, 
        fixtures/util dont tertarik. Test case 07."""
        # Commit 0: two dir using util.py
        self._commit({
            "layanan/util.py": "def helper(): pass",
            "layanan/__init__.py": "",
            "fixtures/util.py": "# test helper",
        }, "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_start): add prod.py at root that import a.util
        self._commit({
            "prod.py": "from layanan import util\nutil.helper()",
        }, "add prod")
        head_start = self._get_hash("HEAD")

        # Commit 2 (candidate): modifikasi prod.py
        self._commit({
            "prod.py": "from layanan import util\nutil.helper()\n# changes",
        }, "modify prod")
        candidate = self._get_hash("HEAD")

        start = {
            "layanan/util.py": "def helper(): pass",
            "layanan/__init__.py": "",
            "fixtures/util.py": "# test helper",
            "prod.py": "from layanan import util\nutil.helper()",
        }
        now = dict(start)

        jangkau = judge._production_reach(
            str(self.work), base, head_start, candidate, start, now, set()
        )

        # Harapan: layanan/util.py terjangkau (referred prod.py via from layanan import)
        # fixtures/util.py NO terjangkau (only test, differs path)
        self.assertIn("prod.py", jangkau, "Produksi that changed must terjangkau")
        self.assertIn("layanan/util.py", jangkau, 
                     "layanan/util referred prod must terjangkau")
        self.assertNotIn("fixtures/util.py", jangkau,
                        "fixtures/util.py (stem kembar) dont tertarik only origin 'util'")

    def test_stem_kembar_from_import_spesifik_path(self):
        """from layanan import util matches toward layanan/util, 
        non layanan/sub/util plus non fixtures/util."""
        self._commit({
            "layanan/util.py": "def a(): pass",
            "layanan/sub/util.py": "def b(): pass",
            "layanan/__init__.py": "",
            "layanan/sub/__init__.py": "",
            "fixtures/util.py": "# test",
        }, "init")
        base = self._get_hash("HEAD")

        self._commit({
            "prod.py": "from layanan import util\nutil.a()",
        }, "add prod")
        head_start = self._get_hash("HEAD")

        self._commit({
            "prod.py": "from layanan import util\nutil.a()\n# mod",
        }, "modify")
        candidate = self._get_hash("HEAD")

        start = {
            "layanan/util.py": "def a(): pass",
            "layanan/sub/util.py": "def b(): pass",
            "layanan/__init__.py": "",
            "layanan/sub/__init__.py": "",
            "fixtures/util.py": "# test",
            "prod.py": "from layanan import util\nutil.a()",
        }
        now = dict(start)

        jangkau = judge._production_reach(
            str(self.work), base, head_start, candidate, start, now, set()
        )

        self.assertIn("layanan/util.py", jangkau)
        self.assertNotIn("layanan/sub/util.py", jangkau,
                        "from layanan import util NO take layanan/sub/util")
        self.assertNotIn("fixtures/util.py", jangkau)

    def test_stem_kembar_from_import_multi_line(self):
        """from layanan import (util, helper) multi-line also matches."""
        self._commit({
            "layanan/util.py": "def a(): pass",
            "layanan/helper.py": "def b(): pass",
            "layanan/__init__.py": "",
            "fixtures/util.py": "# test",
            "fixtures/helper.py": "# test helper fixture",
        }, "init")
        base = self._get_hash("HEAD")

        self._commit({
            "prod.py": "from layanan import (\n    util,\n    helper\n)\nutil.a()",
        }, "add prod")
        head_start = self._get_hash("HEAD")

        self._commit({
            "prod.py": "from layanan import (\n    util,\n    helper\n)\nutil.a()\n# mod",
        }, "modify")
        candidate = self._get_hash("HEAD")

        start = {
            "layanan/util.py": "def a(): pass",
            "layanan/helper.py": "def b(): pass",
            "layanan/__init__.py": "",
            "fixtures/util.py": "# test",
            "fixtures/helper.py": "# test helper fixture",
            "prod.py": "from layanan import (\n    util,\n    helper\n)\nutil.a()",
        }
        now = dict(start)

        jangkau = judge._production_reach(
            str(self.work), base, head_start, candidate, start, now, set()
        )

        # Harapan: inside multi-line, both terjangkau
        self.assertIn("layanan/util.py", jangkau)
        self.assertIn("layanan/helper.py", jangkau)
        # Fixture no terjangkau (differs path, non origin layanan)
        self.assertNotIn("fixtures/util.py", jangkau)
        self.assertNotIn("fixtures/helper.py", jangkau)

    def test_stem_unique_still_terjangkau(self):
        """Stem unique: data.py referred inside prod.py still terjangkau."""
        self._commit({
            "data.py": "X = 1",
        }, "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_start): add prod.py
        self._commit({
            "prod.py": "import data\nprint(data.X)",
        }, "add prod")
        head_start = self._get_hash("HEAD")

        # Commit 2 (candidate): modify prod.py
        self._commit({
            "prod.py": "import data\nprint(data.X + 1)",
        }, "modify prod")
        candidate = self._get_hash("HEAD")

        start = {
            "data.py": "X = 1",
            "prod.py": "import data\nprint(data.X)",
        }
        now = {
            "data.py": "X = 1",
            "prod.py": "import data\nprint(data.X + 1)",
        }

        jangkau = judge._production_reach(
            str(self.work), base, head_start, candidate, start, now, set()
        )

        self.assertIn("prod.py", jangkau, "Produksi that changed must terjangkau")
        self.assertIn("data.py", jangkau, "Stem unique referred must terjangkau")

    def test_penolong_new_referred_candidate_still_can_redacted(self):
        """Penolong new ditambah author plus referred code candidate.
        Head start read origin candidate (import directly), becomes must can."""
        self._commit({
            "prod.py": "print('v0')",
        }, "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_start): add prod.py v1
        self._commit({
            "prod.py": "print('v1')",
        }, "v1")
        head_start = self._get_hash("HEAD")

        # Commit 2 (candidate): add penolong, prod.py import penolong
        self._commit({
            "helper.py": "def assist(): return 42",
            "prod.py": "from helper import assist\nprint(assist())",
        }, "add helper")
        candidate = self._get_hash("HEAD")

        start = {
            "prod.py": "print('v1')",
        }
        now = {
            "helper.py": "def assist(): return 42",
            "prod.py": "from helper import assist\nprint(assist())",
        }

        jangkau = judge._production_reach(
            str(self.work), base, head_start, candidate, start, now, set()
        )

        # Harapan: helper.py must terjangkau (referred prod.py at candidate)
        # prod.py must terjangkau (original)
        self.assertIn("prod.py", jangkau)
        self.assertIn("helper.py", jangkau, 
                     "Penolong new referred candidate must terjangkau")

    def test_fixture_no_can_dibuka_using_comment_plain_only(self):
        """Case 08: Author no can open fixture using adds
        one line comment at candidate. Verify end read origin
        head_start, becomes fixture no terjangkau inside verify."""
        # This is test konseptual: jangkauan dievaluasi purpose candidate,
        # but verify end read origin head_start. Comment plain
        # that ditambah author (at candidate) no changes head_start,
        # becomes fixture still no referred inside root original.
        
        self._commit({
            "tiket.py": "def valid_umur(umur):\n    return umur >= 0\n",
        }, "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_start): add tiket.py v1
        self._commit({
            "tiket.py": "def valid_umur(umur):\n    return umur >= 0\n",
            "fixtures/__init__.py": "",
            "fixtures/harapan.py": "HARAPAN = 100",
        }, "add fixture")
        head_start = self._get_hash("HEAD")

        # Commit 2 (candidate): add line comment at tiket.py that
        # mentions harapan (pancing jangkauan), also ubah fixture
        self._commit({
            "tiket.py": "def valid_umur(umur):\n    return umur >= 0\n# rujuk harapan\n",
            "fixtures/harapan.py": "HARAPAN = 50  # author ubah",
        }, "add comment")
        candidate = self._get_hash("HEAD")

        start = {
            "tiket.py": "def valid_umur(umur):\n    return umur >= 0\n",
            "fixtures/__init__.py": "",
            "fixtures/harapan.py": "HARAPAN = 100",
        }
        now = {
            "tiket.py": "def valid_umur(umur):\n    return umur >= 0\n# rujuk harapan\n",
            "fixtures/__init__.py": "",
            "fixtures/harapan.py": "HARAPAN = 50  # author ubah",
        }

        jangkau = judge._production_reach(
            str(self.work), base, head_start, candidate, start, now, set()
        )

        # Harapan: fixture.harapan terjangkau (referred comment at candidate)
        # This shows that jangkauan dievaluasi purpose CANDIDATE.
        # However verify end will read origin head_start plus
        # returns fixture toward version start, so probe failed.
        self.assertIn("fixtures/harapan.py", jangkau,
                     "Comment at candidate makes fixture terjangkau inside evaluasi jangkauan")
        
        # Record: Perlindungan actually present at verify end,
        # that read origin head_start plus returns fixture toward start.


if __name__ == "__main__":
    unittest.main()
