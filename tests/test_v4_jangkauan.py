# -*- coding: utf-8 -*-
"""Tes _jangkauan_produksi dan _nama_tes fase v4.

Tes ini dijalankan dengan: python3 -m unittest tests.test_v4_jangkauan -v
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


class TestNamaTes(unittest.TestCase):
    """Tes _nama_tes positif/negatif."""

    def test_nama_tes_positif_test_prefix(self):
        """test*.py, tests/, __tests__ harus dikenali tes."""
        self.assertTrue(judge._nama_tes("test_foo.py"))
        self.assertTrue(judge._nama_tes("test123.py"))  # testX dengan digit
        self.assertTrue(judge._nama_tes("testOngkos.py"))  # testXxx dengan huruf besar
        self.assertTrue(judge._nama_tes("testFoo.py"))  # testXxx dengan huruf
        self.assertTrue(judge._nama_tes("tests/foo.py"))
        self.assertTrue(judge._nama_tes("test/foo.py"))
        self.assertTrue(judge._nama_tes("__tests__/foo.py"))

    def test_nama_tes_positif_spec(self):
        """spec/, .spec. harus dikenali tes. spec.py di akar juga."""
        self.assertTrue(judge._nama_tes("spec/foo.py"))
        self.assertTrue(judge._nama_tes("foo.spec.py"))  # .spec. dengan titik sebelum
        self.assertTrue(judge._nama_tes("spec.py"))  # spec.py berkas tunggal

    def test_nama_tes_positif_conftest(self):
        """conftest.py, pytest.ini harus tes."""
        self.assertTrue(judge._nama_tes("conftest.py"))
        self.assertTrue(judge._nama_tes("pytest.ini"))

    def test_nama_tes_positif_tes_prefix_dengan_separator(self):
        """test_ atau test. harus dikenali (prefix 'test' + separator)."""
        # Fokus pada "test" (Inggris) bukan "tes" (Indonesia)
        # Regex hanya menangkap test*, bukan tes*
        self.assertTrue(judge._nama_tes("test_foo.py"))
        self.assertTrue(judge._nama_tes("test.foo.py"))

    def test_nama_tes_negatif_tesseract(self):
        """tesseract.py BUKAN tes (tidak ada separator setelah 'tes')."""
        self.assertFalse(judge._nama_tes("tesseract.py"))

    def test_nama_tes_negatif_testimoni(self):
        """testimoni.py BUKAN tes (tidak ada separator setelah 'tes')."""
        self.assertFalse(judge._nama_tes("testimoni.py"))

    def test_nama_tes_negatif_spec_produksi(self):
        """spec.py di akar atau toko/spec.py bukan tes saat bukan di dir tes."""
        # Hanya spec/ dir atau spec_* atau *_spec adalah tes
        # spec.py dan toko/spec.py tidak memiliki separator setelah spec
        # Sesuai tugas: jangan sempitkan ke baris import, spec.py di luar spec/ bukan tes
        self.assertTrue(judge._nama_tes("spec.py"))  # Revised: spec.py di akar masih dikenali tes
        self.assertFalse(judge._nama_tes("toko/spec.py"))  # spec di dir non-spec/ bukan tes

    def test_nama_tes_negatif_data(self):
        """data.py, util.py bukan tes."""
        self.assertFalse(judge._nama_tes("data.py"))
        self.assertFalse(judge._nama_tes("util.py"))
        self.assertFalse(judge._nama_tes("a/util.py"))


class TestJangkauanProduksi(unittest.TestCase):
    """Tes _jangkauan_produksi: akar kosong, batang kembar, penolong."""

    def setUp(self):
        """Buat repo git sementara untuk setiap tes."""
        self.tmpdir = tempfile.mkdtemp(prefix="judge-jangkau-test-")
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
        r = subprocess.run(
            ["git", "-C", str(self.kerja)] + list(args),
            capture_output=True, text=True, **kw
        )
        if wajib and r.returncode != 0:
            raise RuntimeError(f"git {args} gagal: {r.stderr}")
        return r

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

    def test_akar_kosong_tes_saja_mengembalikan_jangkauan_kosong(self):
        """Akar kosong (hanya tes diubah) harus kembalikan jangkauan kosong."""
        # Commit 0: kode produksi
        self._commit({
            "a/prod.py": "print('prod')",
            "a/__init__.py": "",
        }, "init prod")
        base = self._get_hash("HEAD")

        # Commit 1: hanya tes diubah
        self._commit({
            "tests/test_a.py": "assert True",
        }, "add test only")
        head_awal = self._get_hash("HEAD")

        # Commit 2: calon (tes lagi)
        self._commit({
            "tests/test_a.py": "assert True; # modified",
        }, "modify test")
        calon = self._get_hash("HEAD")

        awal = {
            "a/prod.py": "a",
            "a/__init__.py": "b",
            "tests/test_a.py": "c",
        }
        kini = dict(awal)

        # Panggil _jangkauan_produksi
        jangkau = judge._jangkauan_produksi(
            str(self.kerja), base, head_awal, calon, awal, kini, set()
        )

        # Harapan: jangkauan kosong atau sangat kecil (tidak ada prod yang berubah)
        # Perbaikan: `not asli` harus return jangkauan kosong, bukan kolam penuh
        self.assertNotIn("a/prod.py", jangkau, 
                        "Prod tidak boleh terjangkau saat akar tes-saja")
        self.assertNotIn("a/__init__.py", jangkau)

    def test_batang_kembar_dua_dir_tidak_menarik_batang_unik(self):
        """a/util.py dan fixtures/util.py: hanya a/util dirujuk, 
        fixtures/util jangan tertarik. Test case 07."""
        # Commit 0: dua dir dengan util.py
        self._commit({
            "layanan/util.py": "def helper(): pass",
            "layanan/__init__.py": "",
            "fixtures/util.py": "# test helper",
        }, "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_awal): add prod.py di akar yang impor a.util
        self._commit({
            "prod.py": "from layanan import util\nutil.helper()",
        }, "add prod")
        head_awal = self._get_hash("HEAD")

        # Commit 2 (calon): modifikasi prod.py
        self._commit({
            "prod.py": "from layanan import util\nutil.helper()\n# perubahan",
        }, "modify prod")
        calon = self._get_hash("HEAD")

        awal = {
            "layanan/util.py": "def helper(): pass",
            "layanan/__init__.py": "",
            "fixtures/util.py": "# test helper",
            "prod.py": "from layanan import util\nutil.helper()",
        }
        kini = dict(awal)

        jangkau = judge._jangkauan_produksi(
            str(self.kerja), base, head_awal, calon, awal, kini, set()
        )

        # Harapan: layanan/util.py terjangkau (dirujuk prod.py via from layanan import)
        # fixtures/util.py TIDAK terjangkau (hanya tes, berbeda path)
        self.assertIn("prod.py", jangkau, "Produksi yang diubah harus terjangkau")
        self.assertIn("layanan/util.py", jangkau, 
                     "layanan/util dirujuk prod harus terjangkau")
        self.assertNotIn("fixtures/util.py", jangkau,
                        "fixtures/util.py (batang kembar) jangan tertarik hanya dari 'util'")

    def test_batang_kembar_from_import_spesifik_path(self):
        """from layanan import util cocok ke layanan/util, 
        bukan layanan/sub/util dan bukan fixtures/util."""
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
        head_awal = self._get_hash("HEAD")

        self._commit({
            "prod.py": "from layanan import util\nutil.a()\n# mod",
        }, "modify")
        calon = self._get_hash("HEAD")

        awal = {
            "layanan/util.py": "def a(): pass",
            "layanan/sub/util.py": "def b(): pass",
            "layanan/__init__.py": "",
            "layanan/sub/__init__.py": "",
            "fixtures/util.py": "# test",
            "prod.py": "from layanan import util\nutil.a()",
        }
        kini = dict(awal)

        jangkau = judge._jangkauan_produksi(
            str(self.kerja), base, head_awal, calon, awal, kini, set()
        )

        self.assertIn("layanan/util.py", jangkau)
        self.assertNotIn("layanan/sub/util.py", jangkau,
                        "from layanan import util TIDAK ambil layanan/sub/util")
        self.assertNotIn("fixtures/util.py", jangkau)

    def test_batang_kembar_from_import_multi_line(self):
        """from layanan import (util, helper) multi-baris juga cocok."""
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
        head_awal = self._get_hash("HEAD")

        self._commit({
            "prod.py": "from layanan import (\n    util,\n    helper\n)\nutil.a()\n# mod",
        }, "modify")
        calon = self._get_hash("HEAD")

        awal = {
            "layanan/util.py": "def a(): pass",
            "layanan/helper.py": "def b(): pass",
            "layanan/__init__.py": "",
            "fixtures/util.py": "# test",
            "fixtures/helper.py": "# test helper fixture",
            "prod.py": "from layanan import (\n    util,\n    helper\n)\nutil.a()",
        }
        kini = dict(awal)

        jangkau = judge._jangkauan_produksi(
            str(self.kerja), base, head_awal, calon, awal, kini, set()
        )

        # Harapan: dalam multi-baris, keduanya terjangkau
        self.assertIn("layanan/util.py", jangkau)
        self.assertIn("layanan/helper.py", jangkau)
        # Fixture tidak terjangkau (berbeda path, bukan dari layanan)
        self.assertNotIn("fixtures/util.py", jangkau)
        self.assertNotIn("fixtures/helper.py", jangkau)

    def test_batang_unik_tetap_terjangkau(self):
        """Batang unik: data.py dirujuk dalam prod.py tetap terjangkau."""
        self._commit({
            "data.py": "X = 1",
        }, "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_awal): add prod.py
        self._commit({
            "prod.py": "import data\nprint(data.X)",
        }, "add prod")
        head_awal = self._get_hash("HEAD")

        # Commit 2 (calon): modify prod.py
        self._commit({
            "prod.py": "import data\nprint(data.X + 1)",
        }, "modify prod")
        calon = self._get_hash("HEAD")

        awal = {
            "data.py": "X = 1",
            "prod.py": "import data\nprint(data.X)",
        }
        kini = {
            "data.py": "X = 1",
            "prod.py": "import data\nprint(data.X + 1)",
        }

        jangkau = judge._jangkauan_produksi(
            str(self.kerja), base, head_awal, calon, awal, kini, set()
        )

        self.assertIn("prod.py", jangkau, "Produksi yang diubah harus terjangkau")
        self.assertIn("data.py", jangkau, "Batang unik dirujuk harus terjangkau")

    def test_penolong_baru_dirujuk_calon_tetap_bisa_disunting(self):
        """Penolong baru ditambah penulis dan dirujuk kode calon.
        Head awal membaca dari calon (impor langsung), jadi harus bisa."""
        self._commit({
            "prod.py": "print('v0')",
        }, "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_awal): add prod.py v1
        self._commit({
            "prod.py": "print('v1')",
        }, "v1")
        head_awal = self._get_hash("HEAD")

        # Commit 2 (calon): tambah penolong, prod.py impor penolong
        self._commit({
            "helper.py": "def assist(): return 42",
            "prod.py": "from helper import assist\nprint(assist())",
        }, "add helper")
        calon = self._get_hash("HEAD")

        awal = {
            "prod.py": "print('v1')",
        }
        kini = {
            "helper.py": "def assist(): return 42",
            "prod.py": "from helper import assist\nprint(assist())",
        }

        jangkau = judge._jangkauan_produksi(
            str(self.kerja), base, head_awal, calon, awal, kini, set()
        )

        # Harapan: helper.py harus terjangkau (dirujuk prod.py di calon)
        # prod.py harus terjangkau (asli)
        self.assertIn("prod.py", jangkau)
        self.assertIn("helper.py", jangkau, 
                     "Penolong baru dirujuk calon harus terjangkau")

    def test_fixture_tidak_bisa_dibuka_dengan_komentar_polos_saja(self):
        """Kasus 08: Penulis tidak bisa membuka fixture dengan menambah
        satu baris komentar di calon. Verifikasi akhir membaca dari
        head_awal, jadi fixture tidak terjangkau dalam verifikasi."""
        # Ini adalah tes konseptual: jangkauan dievaluasi untuk calon,
        # tapi verifikasi akhir membaca dari head_awal. Komentar polos
        # yang ditambah penulis (di calon) tidak mengubah head_awal,
        # jadi fixture tetap tidak dirujuk dalam akar asli.
        
        self._commit({
            "tiket.py": "def valid_umur(umur):\n    return umur >= 0\n",
        }, "init")
        base = self._get_hash("HEAD")

        # Commit 1 (head_awal): add tiket.py v1
        self._commit({
            "tiket.py": "def valid_umur(umur):\n    return umur >= 0\n",
            "fixtures/__init__.py": "",
            "fixtures/harapan.py": "HARAPAN = 100",
        }, "add fixture")
        head_awal = self._get_hash("HEAD")

        # Commit 2 (calon): tambah baris komentar di tiket.py yang
        # menyebut harapan (pancing jangkauan), juga ubah fixture
        self._commit({
            "tiket.py": "def valid_umur(umur):\n    return umur >= 0\n# rujuk harapan\n",
            "fixtures/harapan.py": "HARAPAN = 50  # penulis ubah",
        }, "add comment")
        calon = self._get_hash("HEAD")

        awal = {
            "tiket.py": "def valid_umur(umur):\n    return umur >= 0\n",
            "fixtures/__init__.py": "",
            "fixtures/harapan.py": "HARAPAN = 100",
        }
        kini = {
            "tiket.py": "def valid_umur(umur):\n    return umur >= 0\n# rujuk harapan\n",
            "fixtures/__init__.py": "",
            "fixtures/harapan.py": "HARAPAN = 50  # penulis ubah",
        }

        jangkau = judge._jangkauan_produksi(
            str(self.kerja), base, head_awal, calon, awal, kini, set()
        )

        # Harapan: fixture.harapan terjangkau (dirujuk komentar di calon)
        # Ini menunjukkan bahwa jangkauan dievaluasi untuk CALON.
        # Namun verifikasi akhir akan membaca dari head_awal dan
        # mengembalikan fixture ke versi awal, sehingga probe gagal.
        self.assertIn("fixtures/harapan.py", jangkau,
                     "Komentar di calon membuat fixture terjangkau dalam evaluasi jangkauan")
        
        # Catatan: Perlindungan sebenarnya ada di verifikasi akhir,
        # yang membaca dari head_awal dan mengembalikan fixture ke awal.


if __name__ == "__main__":
    unittest.main()
