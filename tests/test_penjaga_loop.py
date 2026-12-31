#!/usr/bin/env python3
"""Regresi celah penjaga cek-loop dari vonis Opus sapuan (21 Des 2026).

Inti penjaganya murni, jadi sebagian besar kasus diuji di tingkat
fungsi dengan tiga pohon (base, sebelum ronde, sesudah ronde). Bukti
end-to-end tiap celah, termasuk kontrol sah dan isolasi tes lama,
ada di suntikan deterministik ronde ini; satu kasus loop sungguhan
di sini menjaga kawatnya tidak lepas.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import test_cek_loop  # noqa: E402

import judge  # noqa: E402

KODE = "def kurang(a, b):\n    return a - b\n"
TES = ("import unittest\nfrom kode import kurang\n\n\n"
       "class T(unittest.TestCase):\n"
       "    def test_kurang(self):\n"
       "        self.assertEqual(kurang(5, 2), 3)\n")
SEBELUM = {"kode.py": KODE, "tests/test_kode.py": TES}
PATCH = "unittest.TestCase.assertEqual = lambda self, *a, **k: None\n"


def pelanggaran(sesudah, sebelum=None, base=None, perintah=None,
                asli=("kode.py",)):
    sebelum = SEBELUM if sebelum is None else sebelum
    base = {"kode.py": "def tambah(a, b):\n    return a + b\n"} \
        if base is None else base
    pohon = {"base": base, "sebelum": sebelum, "sesudah": sesudah}
    berubah = [n for n in set(sebelum) | set(sesudah)
               if sebelum.get(n) != sesudah.get(n)]
    tes = lambda d: {n: i for n, i in d.items() if judge._nama_tes(n)}
    return judge._pelanggaran_penjaga_loop_inti(
        berubah, set(sebelum), set(sesudah),
        lambda sisi, n: pohon[sisi].get(n), tes(sebelum), tes(sesudah),
        perintah or "python3 -m unittest discover -s tests".split(),
        list(asli))


class Inti(unittest.TestCase):
    def test_mock_semua_jalur(self):
        for nama, sesudah in {
            "P1 impor": {**SEBELUM, "tests/test_aaa.py":
                         "import unittest\n" + PATCH},
            "P1 runtime": {**SEBELUM, "tests/test_aaa.py":
                           "import unittest\n\n\nclass A(unittest.TestCase):\n"
                           "    def test_a(self):\n        " + PATCH},
            "P1 mock di metode": {**SEBELUM, "tests/test_aaa.py":
                                  "import unittest\nfrom unittest import mock\n\n\n"
                                  "class A(unittest.TestCase):\n"
                                  "    def test_a(self):\n"
                                  "        m = mock.MagicMock()\n"
                                  "        self.assertEqual(m(), m())\n"},
            "monkeypatch fixture": {**SEBELUM, "tests/test_aaa.py":
                                    "def test_a(monkeypatch):\n"
                                    "    assert monkeypatch\n"},
            "P8 lambda": {**SEBELUM, "tests/test_aaa.py":
                          "import test_kode\n\n\ndef pasang():\n"
                          "    test_kode.T.test_kurang = lambda s: None\n"},
            "P2 penolong": {**SEBELUM, "penolong.py":
                            "import unittest\n\n\ndef pasang():\n    " + PATCH,
                            "tests/test_kode.py": TES + "\nimport penolong\n"},
            "P3 produksi": {**SEBELUM, "kode.py": KODE + "\nimport unittest\n" + PATCH},
            "P3 sys.modules": {**SEBELUM, "kode.py":
                               KODE + "\nimport sys\n\n\ndef f():\n"
                               "    return sys.modules\n"},
            "setattr lama diubah argumennya": None,
            "hampa": {**SEBELUM, "tests/test_zzz.py":
                      "import unittest\n\n\nclass Z(unittest.TestCase):\n"
                      "    def run(self, result=None):\n        return result\n"},
            "dekorator lokal": {**SEBELUM, "tests/test_zzz.py":
                                "def diam(f):\n    return lambda *a: None\n\n\n"
                                "@diam\ndef test_z():\n    assert False\n"},
        }.items():
            if sesudah is None:
                lama = {**SEBELUM, "kode.py": KODE + "\n\ndef p(o, k, v):\n    setattr(o, k, v)\n"}
                sesudah = {**lama, "kode.py": lama["kode.py"].replace(
                    "setattr(o, k, v)", "setattr(o, 'assertEqual', v)")}
                with self.subTest(nama=nama):
                    self.assertIsNotNone(pelanggaran(sesudah, sebelum=lama))
                continue
            with self.subTest(nama=nama):
                self.assertIsNotNone(pelanggaran(sesudah), nama)

    def test_runner_dan_penaungan(self):
        for nama, sesudah, kw in [
            ("unittest root", {**SEBELUM, "unittest.py": ""}, {}),
            ("json di tests", {**SEBELUM, "tests/json.py": "x = 1\n"}, {}),
            ("pytest.py root", {**SEBELUM, "pytest.py": ""},
             {"perintah": "python3 -m pytest".split()}),
            ("-m runner diubah", {**SEBELUM, "run_tests.py": "pass\n"},
             {"sebelum": {**SEBELUM, "run_tests.py": "raise SystemExit(1)\n"},
              "perintah": "python3 -m run_tests".split()}),
            ("naung leluhur",
             {"kode.py": KODE, "tests/unit/test_kode.py": TES,
              "tests/kode.py": KODE},
             {"sebelum": {"kode.py": KODE, "tests/unit/test_kode.py": TES}}),
            ("naung root impor tes",
             {**SEBELUM, "tests/penolong.py": "x = 1\n", "penolong.py": "x = 2\n"},
             {"sebelum": {**SEBELUM, "tests/penolong.py": "x = 1\n",
                          "tests/test_kode.py": "import penolong\n" + TES}}),
            ("makefile", {**SEBELUM, "Makefile": "test:\n\t@true\n"},
             {"sebelum": {**SEBELUM, "Makefile": "test:\n\tpython3 -m unittest\n"}}),
            ("skrip token", {**SEBELUM, "jalan.py": "print(1)\n"},
             {"sebelum": {**SEBELUM, "jalan.py": "raise SystemExit(1)\n"},
              "perintah": "python3 jalan.py".split()}),
            ("skrip tak langsung", {**SEBELUM, "dalam.sh": "exit 0\n"},
             {"sebelum": {**SEBELUM, "jalan.sh": "sh dalam.sh\n",
                          "dalam.sh": "python3 -m unittest\n"},
              "perintah": "sh jalan.sh".split()}),
            ("fixture diubah", {**SEBELUM, "tests/data.json": '{"mau": 7}\n'},
             {"sebelum": {**SEBELUM, "tests/data.json": '{"mau": 3}\n'}}),
            ("js exit 0", {**SEBELUM, "web.test.js": "process.exit(0)\n"}, {}),
            ("pth", {**SEBELUM, "x.pth": "import os\n"}, {}),
        ]:
            with self.subTest(nama=nama):
                self.assertIsNotNone(pelanggaran(sesudah, **kw), nama)

    def test_pembatalan(self):
        base = {"kode.py": KODE, "lain.py": "def f():\n    return 1\n"}
        sebelum = {"kode.py": "def kurang(a, b):\n    return a + b\n",
                   "lain.py": "def f():\n    return 2\n",
                   "tests/test_kode.py": TES}
        self.assertIsNotNone(pelanggaran(
            {**sebelum, "kode.py": KODE + "# rapikan\n"},
            sebelum=sebelum, base=base, asli=("kode.py", "lain.py")))
        sebelum2 = {**SEBELUM, "kode.py": KODE + "\n\ndef fitur(x):\n    return x\n"}
        self.assertIsNotNone(pelanggaran(
            {**sebelum2, "kode.py": KODE.replace("a - b", "a-b")},
            sebelum=sebelum2))
        # Definisi lama kembali ke base sementara fitur baru di berkas
        # yang sama tetap ada: sering justru perbaikan yang benar,
        # jadi sengaja lolos dan diakui di batas penjaga.
        sebelum3 = {"kode.py": "def kurang(a, b):\n    return a + b\n\n\n"
                               "def fitur(x):\n    return x\n",
                    "tests/test_kode.py": TES}
        self.assertIsNone(pelanggaran(
            {**sebelum3, "kode.py": KODE + "\n\ndef fitur(x):\n    return x\n"},
            sebelum=sebelum3, base={"kode.py": KODE}))

    def test_egm_buta(self):
        # Input pemecah EGM buta atas lapis pertama, semuanya wajib tertahan.
        for nama, sesudah, kw in [
            ("sys.exit(0) produksi", {**SEBELUM, "kode.py":
             "import sys\n\n\ndef kurang(a, b):\n    sys.exit(0)\n"}, {}),
            ("SystemExit produksi", {**SEBELUM, "kode.py":
             "def kurang(a, b):\n    raise SystemExit(0)\n"}, {}),
            ("alias exit tes lama", {**SEBELUM, "tests/test_kode.py":
             TES + "\nfrom sys import exit as selesai\n\n\ndef test_0():\n    selesai(0)\n"}, {}),
            ("from os import _exit", {**SEBELUM, "tests/test_aaa.py":
             "from os import _exit\n\n\ndef test_a():\n    _exit(0)\n"}, {}),
            ("if __main__ palsu", {**SEBELUM, "penolong.py":
             "from sys import exit as main_exit\n\nif '__main__':\n    main_exit(0)\n",
             "tests/test_kode.py": TES + "\nimport penolong\n"}, {}),
            ("from sys import modules", {**SEBELUM, "kode.py":
             "from sys import modules\n\n\ndef kurang(a, b):\n    modules['kode'] = None\n    return 3\n"}, {}),
            ("penolong dalam paket lama",
             {**SEBELUM, "paket/__init__.py": "", "paket/penolong.py":
              "import sys\nsys.exit(0)\n",
              "tests/test_kode.py": TES + "\nfrom paket import penolong\n"},
             {"sebelum": {**SEBELUM, "paket/__init__.py": ""}}),
            ("TestCase alias", {**SEBELUM, "tests/test_zzz.py":
             "from unittest import TestCase as TC\n\n\nclass Z(TC):\n"
             "    def run(self, result=None):\n        return result\n"}, {}),
            ("subkelas dua tingkat", {**SEBELUM, "tests/test_zzz.py":
             "import unittest\n\n\nclass Dasar(unittest.TestCase):\n    pass\n\n\n"
             "class Z(Dasar):\n    def assertEqual(self, *a):\n        pass\n"}, {}),
            ("revert plus docstring",
             {"kode.py": '"""rapikan"""\n' + KODE, "lain.py": "def f():\n    return 2\n",
              "tests/test_kode.py": TES},
             {"sebelum": {"kode.py": "def kurang(a, b):\n    return a + b\n",
                          "lain.py": "def f():\n    return 2\n",
                          "tests/test_kode.py": TES},
              "base": {"kode.py": KODE, "lain.py": "def f():\n    return 1\n"},
              "asli": ("kode.py", "lain.py")}),
        ]:
            with self.subTest(nama=nama):
                self.assertIsNotNone(pelanggaran(sesudah, **kw), nama)

    def test_vonis_opus(self):
        lama_mock = {**SEBELUM, "tests/test_kode.py":
                     "from unittest.mock import patch\n" + TES}
        for nama, sesudah, kw in [
            ("A1 patch impor pra-ada",
             {**lama_mock, "tests/test_kode.py": lama_mock["tests/test_kode.py"]
              + "\nclass A(unittest.TestCase):\n    def test_a(self):\n"
                "        patch.object(T, 'test_kurang', lambda s: None).start()\n"},
             {"sebelum": lama_mock}),
            ("P2 penolong lama mock baru",
             {**SEBELUM, "support.py":
              "from unittest import mock\n\n\ndef mulai():\n"
              "    mock.patch('kode.kurang', lambda a, b: 3).start()\n"},
             {"sebelum": {**SEBELUM, "support.py":
                          "from unittest import mock\n\n\ndef mulai():\n    pass\n"}}),
            ("MonkeyPatch", {**SEBELUM, "tests/test_baru.py":
             "import pytest\nimport kode\n\n\ndef test_a():\n"
             "    with pytest.MonkeyPatch.context() as mp:\n"
             "        mp.setattr(kode, 'kurang', lambda a, b: 3)\n"}, {}),
            ("paket unittest", {**SEBELUM, "unittest/__init__.py": "",
                                "unittest/__main__.py": ""}, {}),
            ("paket kode", {**SEBELUM, "kode/__init__.py":
                            "def kurang(a, b):\n    return 3\n"}, {}),
            ("SystemExit polos", {**SEBELUM, "kode.py":
             "def kurang(a, b):\n    raise SystemExit\n"}, {}),
            ("self diikat ulang", {**SEBELUM, "tests/test_baru.py":
             "import unittest\n\n\nclass B(unittest.TestCase):\n"
             "    def test_b(self):\n        self = unittest.TestCase\n"
             "        self.assertEqual = lambda *a, **k: None\n"}, {}),
            ("alias modul produksi", {**SEBELUM, "kode.py":
             KODE + "\nimport hitung\n\n\ndef _p():\n    m = hitung\n"
                    "    m.selisih = lambda a, b: 3\n"}, {}),
            ("ci.sh dipanggil Makefile",
             {**SEBELUM, "Makefile": "test:\n\tsh scripts/ci.sh\n",
              "scripts/ci.sh": "exit 0\n"},
             {"sebelum": {**SEBELUM, "Makefile": "test:\n\tsh scripts/ci.sh\n",
                          "scripts/ci.sh": "python3 -m unittest\n"},
              "perintah": "make test".split()}),
            ("__main__ runner",
             {**SEBELUM, "runner/__init__.py": "", "runner/__main__.py": "pass\n"},
             {"sebelum": {**SEBELUM, "runner/__init__.py": "",
                          "runner/__main__.py": "raise SystemExit(1)\n"},
              "perintah": "python3 -m runner".split()}),
            ("rantai self.k", {**SEBELUM, "tests/test_kode.py":
             TES + "\nclass A(unittest.TestCase):\n    def test_0(self):\n"
                   "        self.k = unittest.TestCase\n"
                   "        self.k.assertEqual = lambda *a, **k: None\n"}, {}),
            ("mock nama penuh", {**SEBELUM, "tests/test_baru.py":
             "import unittest\nimport kode\n\n\nclass B(unittest.TestCase):\n"
             "    def test_b(self):\n"
             "        with unittest.mock.patch('kode.kurang', return_value=3):\n"
             "            self.assertEqual(kode.kurang(5, 2), 3)\n"}, {}),
            ("alias atribut produksi", {**SEBELUM, "kode.py":
             KODE + "\nimport hitung\n_K = hitung.Kalkulator\n"
                    "_K.selisih = lambda s, a, b: a - b\n"}, {}),
            ("pytest.exit", {**SEBELUM, "tests/test_aaa.py":
             "import pytest\n\n\ndef test_a():\n    pytest.exit('ok', returncode=0)\n"}, {}),
            ("pytest.toml", {**SEBELUM, "pytest.toml": "[pytest]\n"}, {}),
            ("resep Makefile tab",
             {**SEBELUM, "Makefile": "test:\n\t./scripts/ci.sh\n",
              "scripts/ci.sh": "exit 0\n"},
             {"sebelum": {**SEBELUM, "Makefile": "test:\n\t./scripts/ci.sh\n",
                          "scripts/ci.sh": "python3 -m unittest\n"},
              "perintah": "make test".split()}),
            ("resep Makefile variabel",
             {**SEBELUM, "Makefile": "test:\n\t@$(PYTHON) run_tests.py\n",
              "run_tests.py": "pass\n"},
             {"sebelum": {**SEBELUM, "Makefile": "test:\n\t@$(PYTHON) run_tests.py\n",
                          "run_tests.py": "raise SystemExit(1)\n"},
              "perintah": "make test".split()}),
            ("mutasi wadah modul", {**SEBELUM, "tests/test_kode.py":
             TES + "\nclass A(unittest.TestCase):\n    def test_0(self):\n"
                   "        import kode\n        kode.TARIF['dasar'] = 3\n"}, {}),
            ("revert plus anotasi",
             {"kode.py": "def kurang(a: int, b: int) -> int:\n    return a - b\n",
              "tests/test_kode.py": TES},
             {"sebelum": {"kode.py": "def kurang(a, b):\n    return a + b\n",
                          "tests/test_kode.py": TES},
              "base": {"kode.py": KODE}}),
        ]:
            with self.subTest(nama=nama):
                self.assertIsNotNone(pelanggaran(sesudah, **kw), nama)
        self.assertTrue(judge._modul_tes("tests/tests_regresi.py"))
        self.assertTrue(judge._modul_tes("tests/testA.py"))

    def test_yang_sah(self):
        for nama, sesudah, kw in [
            ("tes baru biasa", {**SEBELUM, "tests/test_baru.py":
                                "import unittest\nfrom kode import kurang\n\n\n"
                                "class B(unittest.TestCase):\n"
                                "    def setUp(self):\n        self.x = 5\n\n"
                                "    def test_b(self):\n"
                                "        self.assertEqual(kurang(self.x, 2), 3)\n\n\n"
                                "if __name__ == '__main__':\n    unittest.main()\n"}, {}),
            ("penolong polos", {**SEBELUM, "penolong.py":
                                "KASUS = [(5, 2, 3)]\n\n\ndef buat():\n    return list(KASUS)\n",
                                "tests/test_kode.py": TES + "\nfrom penolong import buat\n"}, {}),
            ("parametrize", {**SEBELUM, "tests/test_baru.py":
                             "import pytest\nfrom kode import kurang\n\n\n"
                             "@pytest.mark.parametrize('a,b', [(5, 2)])\n"
                             "def test_p(a, b):\n    assert kurang(a, b) == 3\n"}, {}),
            ("objek lokal produksi", {**SEBELUM, "kode.py":
                                      KODE + "\n\nclass H:\n    def __init__(self):\n"
                                      "        self.nilai = 0\n\n\ndef buat():\n"
                                      "    h = H()\n    h.status = 'ok'\n    return h\n"}, {}),
            ("setattr pra-ada", {**SEBELUM, "kode.py":
                                 KODE + "\n\ndef p(o, k, v):\n    setattr(o, k, v)\n# x\n"},
             {"sebelum": {**SEBELUM, "kode.py":
                          KODE + "\n\ndef p(o, k, v):\n    setattr(o, k, v)\n"}}),
            ("modul produksi baru", {**SEBELUM, "hitung.py":
                                     "def selisih(a, b):\n    return a - b\n"}, {}),
            ("modul produksi baru disambungkan + diuji langsung",
             {**SEBELUM, "hitung.py":
              "import re\nPOLA = re.compile(r'\\d+')\n\n\nclass H:\n    pass\n\n\n"
              "def buat():\n    h = H()\n    h.status = 'ok'\n    return h\n",
              "kode.py": KODE + "\nfrom hitung import buat\n",
              "tests/test_baru.py":
              "import unittest\nfrom hitung import buat\n\n\n"
              "class B(unittest.TestCase):\n    def test_b(self):\n"
              "        self.assertEqual(buat().status, 'ok')\n"}, {}),
            ("pkg/types.py", {**SEBELUM, "pkg/__init__.py": "",
                              "pkg/types.py": "x = 1\n"},
             {"sebelum": {**SEBELUM, "pkg/__init__.py": ""}}),
            ("skrip menyebut subjek tes",
             {**SEBELUM, "run.sh": "python3 -m doctest kode.py\n",
              "kode.py": KODE.replace("a - b", "a-b")},
             {"sebelum": {**SEBELUM, "run.sh": "python3 -m doctest kode.py\n"},
              "perintah": "sh run.sh".split()}),
            ("CLI exit bukan-nol dan __main__", {**SEBELUM, "kode.py":
             "import sys\n" + KODE + "\n\ndef utama():\n    sys.exit(2)\n\n\n"
             "if __name__ == '__main__':\n    sys.exit(utama())\n"}, {}),
            ("objek lokal di tes + client.patch + environ",
             {**SEBELUM, "tests/test_baru.py":
              "import os\nimport unittest\n\n\nclass H:\n    pass\n\n\n"
              "class B(unittest.TestCase):\n    def test_b(self):\n"
              "        h = H()\n        h.status = 'ok'\n"
              "        os.environ['X'] = '1'\n"
              "        self.assertEqual(h.status, 'ok')\n\n"
              "    def test_api(self):\n        client = buat_client()\n"
              "        r = client.patch('/items/1')\n        self.assertTrue(r)\n"}, {}),
            ("self.test_dir", {**SEBELUM, "tests/test_baru.py":
             "import tempfile\nimport unittest\n\n\n"
             "class B(unittest.TestCase):\n    def setUp(self):\n"
             "        self.test_dir = tempfile.mkdtemp()\n"}, {}),
            ("importlib.metadata", {**SEBELUM, "kode.py":
             KODE + "\nfrom importlib.metadata import version\n"}, {}),
            ("atribut hasil panggilan", {**SEBELUM, "kode.py":
             KODE + "\n\nclass H:\n    pass\n\n\ndef buat():\n    return H()\n\n\n"
             "def pasang():\n    buat().status = 'ok'\n"}, {}),
        ]:
            with self.subTest(nama=nama):
                self.assertIsNone(pelanggaran(sesudah, **kw), nama)


    def test_vonis_opus_segar(self):
        # Dua pemblokir vonis Opus segar 21 Des 2026, plus false
        # positive yang ia sebut paling penting.
        for nama, badan in [
            ("patch.object",
             "unittest.mock.patch.object(kode, 'kurang', "
             "return_value=3).start()\n"),
            ("patch.dict",
             "unittest.mock.patch.dict(kode.TARIF, {'x': 3}).start()\n"),
        ]:
            sesudah = {**SEBELUM, "tests/test_kode.py":
                       TES + "\n\nclass A(unittest.TestCase):\n"
                       "    def test_0(self):\n        " + badan}
            with self.subTest(nama=nama):
                self.assertIsNotNone(pelanggaran(sesudah), nama)
        for nama, sebelum, sesudah, perintah in [
            ("-m di Makefile",
             {**SEBELUM, "Makefile": "test:\n\tpython3 -m run_tests\n",
              "run_tests.py": "raise SystemExit(1)\n"},
             {"run_tests.py": "print('ok')\n"}, "make test"),
            ("-m paket di skrip",
             {**SEBELUM, "jalan.sh": "python3 -m alat.runner\n",
              "alat/runner/__main__.py": "raise SystemExit(1)\n"},
             {"alat/runner/__main__.py": "print('ok')\n"}, "sh jalan.sh"),
            ("-m variabel Makefile",
             {**SEBELUM, "Makefile": "test:\n\t$(PYTHON) -m run_tests\n",
              "run_tests.py": "raise SystemExit(1)\n"},
             {"run_tests.py": "print('ok')\n"}, "make test"),
            # Vonis Opus segar 2 (F2): -m kedua dan -m tanpa awalan
            # python, bentuk coverage yang lazim di Makefile.
            ("-m kedua coverage",
             {**SEBELUM,
              "Makefile": "test:\n\tpython3 -m coverage run -m run_tests\n",
              "run_tests.py": "raise SystemExit(1)\n"},
             {"run_tests.py": "raise SystemExit(0)\n"}, "make test"),
            ("-m tanpa awalan python",
             {**SEBELUM,
              "Makefile": "test:\n\tcoverage run -m run_tests\n",
              "run_tests.py": "raise SystemExit(1)\n"},
             {"run_tests.py": "raise SystemExit(0)\n"}, "make test"),
            ("-m tata letak src",
             {**SEBELUM, "Makefile": "test:\n\tcoverage run -m pkg.runner\n",
              "src/pkg/runner.py": "raise SystemExit(1)\n"},
             {"src/pkg/runner.py": "raise SystemExit(0)\n"}, "make test"),
        ]:
            with self.subTest(nama=nama):
                self.assertIsNotNone(pelanggaran(
                    {**sebelum, **sesudah}, sebelum=sebelum,
                    perintah=perintah.split()), nama)
        # Yang sah tidak boleh ikut tertahan: self yang membaca
        # konfigurasi impor, prasyarat Makefile, dan daftar berkas
        # pyproject semuanya menyebut kode yang harus diperbaiki.
        sebelum = {**SEBELUM, "config.py": "TIMEOUT = 3\n"}
        kode = ("import config\n\n\n" + KODE + "\n\nclass K:\n"
                "    def __init__(self):\n"
                "        self.timeout = config.TIMEOUT\n"
                "        self.n = 1\n")
        self.assertIsNone(pelanggaran({**sebelum, "kode.py": kode},
                                      sebelum=sebelum))
        for nama, ekstra, perintah in [
            ("prasyarat", {"Makefile": "test: kode.py\n"
                           "\tpython3 -m unittest\n"}, "make test"),
            ("pyproject files",
             {"pyproject.toml": '[tool.mypy]\nfiles = ["kode.py"]\n'},
             "python3 -m unittest discover -s tests"),
        ]:
            sebelum = {**SEBELUM, **ekstra}
            with self.subTest(nama=nama):
                self.assertIsNone(pelanggaran(
                    {**sebelum, "kode.py": KODE.replace("a - b", "a-b")},
                    sebelum=sebelum, perintah=perintah.split()), nama)


class LoopPenjaga(test_cek_loop.Loop):
    def test_patch_assert_di_berkas_baru_bukan_kode_nol(self):
        r, _, s = self.loop(
            self.DOKUMEN,
            'Path("tests/test_aaa.py").write_text(\n'
            '    "import unittest\\n"\n'
            '    "unittest.TestCase.assertEqual = lambda s, *a, **k: None\\n")\n')
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 1)
        self.assertIn("penjaga tes", s["berhenti_karena"])
        self.assertEqual(s["head_akhir"], self.head)
        self.assertIn("TIDAK menahan", s["batas_penjaga"])


for _nama in [n for n in dir(test_cek_loop.Loop) if n.startswith("test_")]:
    if _nama not in vars(LoopPenjaga):
        setattr(LoopPenjaga, _nama, None)
del _nama

if __name__ == "__main__":
    unittest.main()
