#!/usr/bin/env python3
"""Regresi sapuan akhir cek/cek-loop (21 Desember 2026).

Penjaga tes diuji di tingkat fungsi, karena tiap reproducernya adalah
keadaan dua pohon tes dan tidak butuh hakim; yang butuh loop sungguhan
(riwayat ditulis ulang, fitur dibatalkan, timeout, kelas baru sah)
dijalankan end-to-end lewat pola test_cek_loop.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import test_cek_loop  # noqa: E402

import judge  # noqa: E402

TES = ("import unittest\nfrom kode import kurang, tambah\n\n\n"
       "class T(unittest.TestCase):\n"
       "    def test_kurang(self):\n"
       "        self.assertEqual(kurang(5, 2), 3)\n\n"
       "    def test_tambah(self):\n"
       "        self.assertEqual(tambah(1, 2), 3)\n")
B = {"tests/test_kode.py": TES}


def keadaan(berkas):
    with mock.patch.object(judge, "_berkas_tes_tree",
                           lambda k, r: dict(berkas)):
        return judge._hitung_tes("x", "y")


def pelanggaran(sebelum, sesudah):
    return judge._pelanggaran_penjaga_tes(keadaan(sebelum), keadaan(sesudah))


def tambah(extra):
    return {"tests/test_kode.py": TES + extra}


class Penjaga(unittest.TestCase):
    def test_egm5_ketiganya(self):
        for nama, sesudah in {
            "def menimpa kelas": tambah("\ndef T():\n    pass\n"),
            "kelas menimpa metode": tambah(
                "    class test_kurang:\n        pass\n"),
            "def menimpa impor": tambah(
                "\ndef kurang(a, b):\n    return 3\n"),
            "impor as menimpa": tambah("\nfrom lain import x as kurang\n"),
        }.items():
            with self.subTest(nama=nama):
                self.assertIsNotNone(pelanggaran(B, sesudah))
        # Kelas baru yang sah boleh punya setUp-nya sendiri.
        self.assertIsNone(pelanggaran(B, tambah(
            "\nclass T2(unittest.TestCase):\n"
            "    def setUp(self):\n        self.x = 1\n"
            "    def test_persis(self):\n"
            "        self.assertEqual(kurang(9, 4), 5)\n")))

    def test_eksekusi_waktu_impor_dan_override_warisan(self):
        for nama, sesudah in {
            "badan kelas baru": tambah(
                "\nclass _Bantu:\n    T.test_kurang = lambda s: None\n"),
            "default": tambah(
                "\ndef _b(_=setattr(T, 'test_kurang', lambda s: None)):\n"
                "    pass\n"),
            "dekorator": tambah(
                "\n@(lambda f: (delattr(T, 'test_kurang'), f)[1])\n"
                "def _b():\n    pass\n"),
            "base kelas": tambah(
                "\nclass _B((delattr(T, 'test_kurang'), object)[1]):\n"
                "    pass\n"),
            "assertEqual": tambah(
                "    def assertEqual(self, *a, **k):\n        pass\n"),
            "run": tambah("    def run(self, result=None):\n"
                          "        return result\n"),
            "__init__": tambah("    def __init__(self, *a, **k):\n"
                               "        pass\n"),
            "setup_module": tambah("\ndef setup_module():\n    pass\n"),
            "bintang": tambah("\nfrom bantu import *\n"),
            "expectedFailure": tambah(
                "\nclass T2(unittest.TestCase):\n"
                "    @unittest.expectedFailure\n"
                "    def test_a(self):\n        self.assertEqual(1, 2)\n"),
        }.items():
            with self.subTest(nama=nama):
                self.assertIsNotNone(pelanggaran(B, sesudah), nama)

    def test_try_impor_dan_berkas_baru(self):
        lama = {"tests/test_kode.py":
                "import unittest\ntry:\n    from kode import kurang\n"
                "except ImportError:\n    kurang = None\n\n"
                "class T(unittest.TestCase):\n"
                "    def test_k(self):\n"
                "        self.assertEqual(kurang(5, 2), 3)\n"}
        baru = {"tests/test_kode.py": lama["tests/test_kode.py"]
                + "\ndef kurang(a, b):\n    return 3\n"}
        self.assertIsNotNone(pelanggaran(lama, baru))
        for nama, extra in {
            "naungi modul": {"tests/kode.py": "def kurang(a, b):\n"
                                              "    return 3\n"},
            "naungi paket": {"tests/kode/__init__.py": "x = 1\n"},
            "init berisi kode": {"tests/__init__.py": "import kode\n"},
        }.items():
            with self.subTest(nama=nama):
                self.assertIsNotNone(pelanggaran(B, {**B, **extra}))

    def test_yang_sah_tetap_lolos(self):
        for nama, sesudah in {
            "impor ulang persis": tambah(
                "\nimport unittest\nfrom kode import kurang\n\n"
                "class T2(unittest.TestCase):\n"
                "    def test_a(self):\n"
                "        self.assertEqual(kurang(9, 4), 5)\n"),
            "docstring skip": tambah(
                '    def test_neg(self):\n'
                '        """Does not skip negatives."""\n'
                '        self.assertEqual(kurang(2, 5), -3)\n'),
            "parametrize": tambah(
                "\nimport pytest\n\n"
                "@pytest.mark.parametrize('a,b', [(5, 2)])\n"
                "def test_p(a, b):\n    assert kurang(a, b) == 3\n"),
            "konstanta": tambah(
                "\nclass T2(unittest.TestCase):\n    MAKS = 10\n"
                "    def test_a(self):\n"
                "        self.assertEqual(kurang(5, 2), 3)\n"),
            "run modul": tambah("\ndef run():\n    return kurang(5, 2)\n"),
        }.items():
            with self.subTest(nama=nama):
                self.assertIsNone(pelanggaran(B, sesudah), nama)
        # EGM buta 6: root punya pytest.ini dan tes lama mengimpor
        # paket tests, tes baru di tests/ tetap sah; import submodul
        # lain dari paket yang sama juga.
        akar = {"pytest.ini": "[pytest]\n",
                "tests/helper.py": "def buat():\n    return 1\n",
                "tests/test_kode.py":
                    "import urllib.parse\nimport unittest\n"
                    "from tests.helper import buat\n\n"
                    "class T(unittest.TestCase):\n"
                    "    def test_k(self):\n        self.assertEqual(buat(), 1)\n"}
        self.assertIsNone(pelanggaran(akar, {**akar,
            "tests/test_baru.py": "import unittest\n"
                                  "class U(unittest.TestCase):\n"
                                  "    def test_a(self):\n"
                                  "        self.assertEqual(1, 1)\n"}))
        self.assertIsNone(pelanggaran(akar, {**akar,
            "tests/test_kode.py": akar["tests/test_kode.py"]
                                  + "\nimport urllib.error\n"}))
        self.assertFalse(judge._nama_tes("tesseract.py"))
        self.assertTrue(judge._nama_tes("tes.py"))


class LoopSapuan(test_cek_loop.Loop):

    GIT_P = ("import subprocess\n"
             "def g(*a):\n"
             "    subprocess.run(['git','-c','user.name=P',"
             "'-c','user.email=p@x',*a], check=True)\n")

    def test_riwayat_ditulis_ulang_bukan_kode_nol(self):
        r, kerja, s = self.loop(
            self.DOKUMEN,
            self.GIT_P
            + f"g('checkout','-q','-B','lain','{self.base}')\n"
              "Path('catatan.txt').write_text('ok\\n')\n"
              "g('add','-A')\ng('commit','-qm','hapus fitur')\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertIn("riwayat", s["berhenti_karena"])
        self.assertEqual(s["head_akhir"], self.head)
        self.assertEqual(self.git("rev-parse", "--abbrev-ref", "HEAD",
                                  repo=kerja), "cek-loop")

    def test_fitur_dibatalkan_seluruhnya_bukan_perbaikan(self):
        r, _, s = self.loop(
            self.DOKUMEN,
            self.GIT_P
            + f"g('checkout','{self.base}','--','kode.py',"
              "'tests/test_kode.py')\n"
              "Path('catatan.txt').write_text('ok\\n')\n")
        # Tes lama ikut kembali ke base, jadi penjaga tes atau cek
        # pembatalan yang menahannya; yang penting bukan kode 0.
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["head_akhir"], self.head)

    def test_commit_kosong_dan_maks_ronde_nol(self):
        r, _, s = self.loop(
            self.DOKUMEN,
            self.GIT_P + "g('commit','--allow-empty','-qm','kosong')\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertIn("tidak berubah", s["berhenti_karena"])
        r, _, s = self.loop(self.DOKUMEN, "raise SystemExit(9)\n",
                            "--maks-ronde", "0")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 0)

    def test_kelas_baru_setUp_dan_impor_ulang_sah(self):
        r, _, s = self.loop(
            f"nihil() if ronde else None\nif not ronde:\n    {self.DOKUMEN}",
            't = Path("tests/test_kode.py")\n'
            't.write_text(t.read_text() + "\\nimport unittest\\n"\n'
            '  "from kode import kurang\\n\\n"\n'
            '  "class T2(unittest.TestCase):\\n"\n'
            '  "    def setUp(self):\\n        self.x = 5\\n"\n'
            '  "    def test_persis(self):\\n"\n'
            '  "        self.assertEqual(kurang(self.x, 2), 3)\\n")\n')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 1)

    def test_timeout_penulis_fail_closed_klona_bersih(self):
        r, kerja, s = self.loop(
            self.DOKUMEN,
            "Path('kode.py').write_text('RUSAK\\n')\n"
            "import time; time.sleep(30)\n",
            "--timeout-penulis", "1")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertIn("timeout", s["berhenti_karena"])
        self.assertEqual(self.git("status", "--porcelain", repo=kerja), "")


for _nama in [n for n in dir(test_cek_loop.Loop) if n.startswith("test_")]:
    if _nama not in vars(LoopSapuan):
        setattr(LoopSapuan, _nama, None)
del _nama

ENV = {**os.environ, "GIT_AUTHOR_NAME": "U", "GIT_AUTHOR_EMAIL": "u@x",
       "GIT_COMMITTER_NAME": "U", "GIT_COMMITTER_EMAIL": "u@x",
       "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
JUDGE = Path(__file__).resolve().parent.parent / "judge.py"


class CekSapuan(unittest.TestCase):
    def git(self, r, *a):
        return subprocess.run(["git", "-C", str(r), *a], check=True,
                              capture_output=True, text=True,
                              env=ENV).stdout.strip()

    def repo(self, tmp, nama):
        r = tmp / nama; r.mkdir()
        self.git(r, "init", "-q", "-b", "main")
        (r / "tes.py").write_text("assert True\n")
        return r

    def commit(self, r):
        self.git(r, "add", "-A"); self.git(r, "commit", "-qm", "x")
        return self.git(r, "rev-parse", "HEAD")

    def cek(self, tmp, r, base, head, nama, *extra):
        t = tmp / f"{nama}.txt"
        t.write_text(f"Rentang: {base}..{head}\nTidak ada temuan.\n")
        n = tmp / f"{nama}n.txt"; n.write_text("")
        return subprocess.run(
            [sys.executable, str(JUDGE), "cek", "--repo", str(r),
             "--base", base, "--head", head, "--hakim", "M 1",
             "--temuan", str(t), "--narasi", str(n),
             "--tes-cmd", "python3 tes.py",
             "--log", str(tmp / "l.jsonl"), *extra],
            capture_output=True, text=True, env=ENV, cwd=tmp)

    def test_pyi_lfs_rename_dan_txt_ke_py(self):
        tmp = Path(tempfile.mkdtemp())
        r = self.repo(tmp, "pyi")
        (r / "mod.py").write_text("def f(x):\n    return x\n")
        b = self.commit(r)
        (r / "mod.pyi").write_text("def f(x: int -> int: ...\n")
        x = self.cek(tmp, r, b, self.commit(r), "pyi")
        self.assertEqual(x.returncode, 1, x.stdout + x.stderr)

        r = self.repo(tmp, "lfs")
        (r / "blob.dat").write_text(
            "version https://git-lfs.github.com/spec/v1\n"
            "oid sha256:" + "a" * 64 + "\nsize 12345\n")
        b = self.commit(r)
        self.git(r, "mv", "blob.dat", "baru.py")
        x = self.cek(tmp, r, b, self.commit(r), "lfs")
        self.assertEqual(x.returncode, 1, x.stdout + x.stderr)

        r = self.repo(tmp, "txt")
        (r / "catatan.txt").write_text("ini bukan python sama sekali\n")
        b = self.commit(r)
        self.git(r, "mv", "catatan.txt", "catatan.py")
        h = self.commit(r)
        x = self.cek(tmp, r, b, h, "txt")
        self.assertEqual(x.returncode, 1, x.stdout + x.stderr)
        x = self.cek(tmp, r, b, h, "spasi", "--override-oleh", "   ")
        self.assertEqual(x.returncode, 2, x.stdout + x.stderr)


if __name__ == "__main__":
    unittest.main()
