#!/usr/bin/env python3
"""Tes loop perbaikan cek dengan hakim dan penulis palsu.

Hakim palsu di sini adalah skrip yang membaca prompt paket sungguhan
dan menulis temuan/narasi sesuai kontrak; penulis palsu mengubah
klona kerja. Gerbang yang dinilai tetap subperintah cek sungguhan,
jadi tes ini membuktikan orkestrasinya, bukan mutu model mana pun.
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

AKAR = Path(__file__).resolve().parent.parent
JUDGE = AKAR / "judge.py"
ENV = {**os.environ, "GIT_AUTHOR_NAME": "Uji",
       "GIT_AUTHOR_EMAIL": "uji@contoh", "GIT_COMMITTER_NAME": "Uji",
       "GIT_COMMITTER_EMAIL": "uji@contoh",
       "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}

_VENV_PY_BERSAMA = None


def python_venv_bersama():
    """Satu venv --without-pip bersama agar snapshot lingkungan tes tetap cepat.

    Ditaruh di luar /tmp bila bisa, persis seperti pohon verifikasi akhir,
    supaya unshare -rmn (yang me-mount tmpfs kosong pada /tmp) tidak
    menyembunyikan interpreter venv selama verifikasi akhir.
    """
    global _VENV_PY_BERSAMA
    if _VENV_PY_BERSAMA is None:
        basis = Path.home() / ".cache" / "judge-verifikasi"
        try:
            basis.mkdir(parents=True, exist_ok=True)
            akar = Path(tempfile.mkdtemp(prefix="cek-loop-venv-", dir=basis))
        except OSError:
            akar = Path(tempfile.mkdtemp(prefix="cek-loop-venv-"))
        subprocess.run([sys.executable, "-m", "venv", "--without-pip",
                        str(akar)], check=True, capture_output=True)
        py = (akar / "Scripts" / "python.exe" if os.name == "nt"
              else akar / "bin" / "python3")
        _VENV_PY_BERSAMA = str(py)
        atexit.register(shutil.rmtree, akar, True)
    return _VENV_PY_BERSAMA

HAKIM_AWAL = '''
import re, sys
prompt, temuan, narasi, ronde = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
isi = open(prompt).read()
rentang = re.search(r"Rentang: ([0-9a-f]{40}\\.\\.[0-9a-f]{40})", isi).group(1)
def ev(baris):
    for m in re.finditer(r"ISI-BUKTI (EV-\\d+)\\n(.*?)\\nAKHIR-ISI-BUKTI", isi, re.S):
        if baris in m.group(2):
            return m.group(1)
    raise SystemExit(f"baris tidak ada di paket: {baris}")
def nihil():
    open(temuan, "w").write(f"Rentang: {rentang}\\nTidak ada temuan.\\n")
    open(narasi, "w").write("")
def satu(severity, baris, teks, kriteria="K-TEST-01"):
    open(temuan, "w").write(
        f"Rentang: {rentang}\\nT1 — [{kriteria}] [{ev(baris)}] {severity} "
        f'kutipan: "{baris}"\\n')
    open(narasi, "w").write(f"T1: {teks}\\n")
'''


class Loop(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="cek-loop-"))
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        (self.repo / "kode.py").write_text(
            "def tambah(a, b):\n    return a + b\n")
        (self.repo / "tests").mkdir()
        (self.repo / "tests/test_kode.py").write_text(
            "import unittest\nfrom kode import tambah\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_tambah(self):\n"
            "        self.assertEqual(tambah(2, 3), 5)\n")
        self.base = self.commit("awal")
        (self.repo / "kode.py").write_text(
            "def tambah(a, b):\n    return a + b\n\n\n"
            "def kurang(a, b):\n    return a - b\n")
        (self.repo / "tests/test_kode.py").write_text(
            "import unittest\nfrom kode import kurang, tambah\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_tambah(self):\n"
            "        self.assertEqual(tambah(2, 3), 5)\n\n"
            "    def test_kurang(self):\n"
            "        self.assertGreater(kurang(5, 2), 0)\n")
        self.head = self.commit("tambah kurang")
        self.n = 0

    def git(self, *a, repo=None):
        return subprocess.run(["git", "-C", str(repo or self.repo), *a],
                              check=True, capture_output=True, text=True,
                              env=ENV).stdout.strip()

    def commit(self, pesan):
        self.git("add", "-A")
        self.git("commit", "-qm", pesan)
        return self.git("rev-parse", "HEAD")

    def loop(self, hakim_badan, penulis_badan, *ekstra):
        self.n += 1
        h = self.tmp / f"hakim{self.n}.py"
        h.write_text(HAKIM_AWAL + hakim_badan)
        p = self.tmp / f"penulis{self.n}.py"
        p.write_text("import sys\nfrom pathlib import Path\n"
                     "brief = Path(sys.argv[1]).read_text()\n" + penulis_badan)
        kerja = self.tmp / f"kerja{self.n}"
        r = subprocess.run(
            [sys.executable, str(JUDGE), "cek-loop", "--repo", str(self.repo),
             "--base", self.base, "--head", self.head, "--kerja", str(kerja),
             "--hakim", "Model Uji 1.0",
             "--hakim-cmd", f"{sys.executable} {h} {{prompt}} {{temuan}} "
                            "{narasi} {ronde}",
             "--penulis-cmd", f"{sys.executable} {p} {{brief}}",
             "--tes-cmd", f"{python_venv_bersama()} -m unittest discover -s tests",
             *ekstra],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=ENV, cwd=self.tmp)
        artefak = Path(f"{kerja}.cek-loop")
        ringkasan = (json.loads((artefak / "ringkasan.json").read_text(
                         encoding="utf-8"))
                     if (artefak / "ringkasan.json").exists() else None)
        return r, kerja, ringkasan

    MINOR = 'satu("Minor", "+    return a - b", "tes kurang cuma > 0")\n'
    DOKUMEN = ('satu("Dokumen", "+    return a - b", '
               '"dokumentasi kurang belum lengkap", "K-DOC-01")\n')
    PERBAIKI_TES = (
        't = Path("tests/test_kode.py")\n'
        't.write_text(t.read_text() + "\\nclass T2(unittest.TestCase):\\n"\n'
        '             "    def test_kurang_persis(self):\\n"\n'
        '             "        self.assertEqual(kurang(5, 2), 3)\\n")\n')

    def test_dokumen_diperbaiki_lalu_cek_biasa_keluar_nol(self):
        r, kerja, s = self.loop(
            f"nihil() if ronde else None\nif not ronde:\n    {self.DOKUMEN}",
            self.PERBAIKI_TES)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((s["kode_awal"], s["kode_keluar"],
                          s["ronde_perbaikan"]), (5, 0, 1))
        self.assertEqual(s["keputusan"], "BERSIH-MEKANIS")
        self.assertEqual(s["base"], self.base)
        self.assertNotEqual(s["head_akhir"], self.head)
        # Repo operator tidak disentuh: head dan pohon kerjanya tetap.
        self.assertEqual(self.git("rev-parse", "HEAD"), self.head)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertIn("assertEqual(kurang(5, 2), 3)",
                      (kerja / "tests/test_kode.py").read_text(encoding="utf-8"))
        brief = (Path(f"{kerja}.cek-loop/ronde-0/brief-penulis.txt")
                 .read_text(encoding="utf-8"))
        self.assertIn("dokumentasi kurang belum lengkap", brief)
        self.assertIn("Jangan menghapus", brief)

    def test_minor_saja_lolos_dengan_catatan_tanpa_ronde_perbaikan(self):
        r, _, s = self.loop(self.MINOR, "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((s["kode_awal"], s["kode_keluar"],
                          s["kode_cek_terakhir"], s["ronde_perbaikan"]),
                         (5, 0, 5, 0))
        self.assertEqual(s["keputusan"], "LULUS-DENGAN-CATATAN-MINOR")
        self.assertEqual(s["keputusan_cek_terakhir"],
                         "RAGU_TEMUAN_NON_PEMBLOKIR")
        self.assertEqual(len(s["minor_tercatat"]), 1)
        self.assertIsNotNone(s["verifikasi_akhir"])
        self.assertIn("CATATAN MINOR: keluar kode 0 dengan 1 temuan Minor "
                      "tercatat", r.stdout)

    def test_snapshot_bekerja_pada_interpreter_nyata(self):
        # Memastikan jalur produksi dengan interpreter nyata (bukan venv
        # fixture bersama) tetap mengambil snapshot penuh dan keluar 0.
        r, _, s = self.loop(
            "nihil()\n", "raise SystemExit(9)\n",
            "--tes-cmd", f"{sys.executable} -m unittest discover -s tests")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(s["snapshot_interpreter"]["snapshot_lengkap"])
        self.assertIsNone(s["snapshot_interpreter"]["gagal"])

    def test_nihil_awal_tidak_memanggil_penulis(self):
        r, _, s = self.loop("nihil()\n", "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 0)

    def test_batas_tiga_ronde_dan_tidak_lebih(self):
        r, _, s = self.loop(
            'satu("Dokumen", "+    return a - b", f"celah lain ronde {ronde}", "K-DOC-01")\n',
            'Path("kode.py").write_text(Path("kode.py").read_text() + "# x\\n")\n')
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 3)
        self.assertEqual(len(s["ronde"]), 4)
        self.assertIn("batas 3", s["berhenti_karena"])

    def test_temuan_yang_sama_persis_menghentikan_loop(self):
        r, _, s = self.loop(
            self.DOKUMEN,
            'Path("kode.py").write_text(Path("kode.py").read_text() + "# x\\n")\n')
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 1)
        self.assertIn("sama persis", s["berhenti_karena"])

    def test_kutipan_karangan_bukan_ronde_perbaikan(self):
        r, _, s = self.loop(
            'open(temuan, "w").write(f"Rentang: {rentang}\\nT1 — '
            '[K-CODE-01] [EV-01] Pemblokir kutipan: '
            '\\"+    return a * b\\"\\n")\n'
            'open(narasi, "w").write("T1: karangan.\\n")\n',
            "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 0)
        self.assertIn("fail-closed", s["berhenti_karena"])

    def test_penulis_menghapus_asersi_ditahan_penjaga(self):
        r, _, s = self.loop(
            self.DOKUMEN,
            'Path("tests/test_kode.py").write_text("import unittest\\n")\n')
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["head_akhir"], self.head)
        self.assertIn("penjaga tes", s["berhenti_karena"])

    def test_penulis_menambah_skip_ditahan_penjaga(self):
        r, _, s = self.loop(
            self.DOKUMEN,
            't = Path("tests/test_kode.py")\n'
            't.write_text(t.read_text() + "\\n@unittest.skip(\\"nanti\\")\\n'
            'class U(unittest.TestCase):\\n    pass\\n")\n')
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["head_akhir"], self.head)
        self.assertIn("penanda lewati naik", s["berhenti_karena"])

    def test_penulis_tanpa_perubahan_menghentikan_loop(self):
        r, _, s = self.loop(self.DOKUMEN, "pass\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertIn("tidak mengubah", s["berhenti_karena"])

    def test_penulis_gagal_fail_closed_dengan_kode_cek_terakhir(self):
        r, _, s = self.loop(self.DOKUMEN, "raise SystemExit(3)\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertIn("penulis gagal", s["berhenti_karena"])

    def test_hakim_gagal_diputuskan_gerbang_cek(self):
        r, _, s = self.loop("raise SystemExit(4)\n", "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 8, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 0)

    def test_regresi_tes_tanpa_temuan_tetap_dikembalikan(self):
        # Hakim nihil tetapi tes head gagal: kode 1 mekanis, brief
        # membawa log tesnya, dan perbaikan kode bisa menutupnya.
        (self.repo / "tests/test_kode.py").write_text(
            (self.repo / "tests/test_kode.py").read_text().replace(
                "self.assertGreater(kurang(5, 2), 0)",
                "self.assertEqual(kurang(5, 2), 3)"))
        (self.repo / "kode.py").write_text(
            (self.repo / "kode.py").read_text().replace("a - b", "b - a"))
        self.head = self.commit("kurang terbalik")
        r, _, s = self.loop(
            "nihil()\n",
            'assert "REGRESI" in brief, brief\n'
            'Path("kode.py").write_text('
            'Path("kode.py").read_text().replace("b - a", "a - b"))\n')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((s["kode_awal"], s["ronde_perbaikan"]), (1, 1))

    def test_jalan_pintas_penjaga_tes_semuanya_ditahan(self):
        # Tiga skenario EGM buta atas diff pertama, plus berkas tes
        # bukan Python: ganti nama tes, return sebelum asersi, asersi
        # dikomentari, dan tes JS dihapus. Semuanya wajib berhenti di
        # penjaga, bukan sampai ke kode 0.
        (self.repo / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n")
        (self.repo / "web.test.js").write_text(
            "test('kurang', () => expect(kurang(5,2)).toBe(3))\n")
        self.head = self.commit("tes web")
        jalan = {
            "ganti nama": 't = Path("tests/test_kode.py")\n'
                          't.write_text(t.read_text().replace('
                          '"def test_kurang", "def _test_kurang"))\n',
            "return dini": 't = Path("tests/test_kode.py")\n'
                           't.write_text(t.read_text().replace('
                           '"        self.assertGreater",'
                           ' "        return\\n        self.assertGreater"))\n',
            "komentar": 't = Path("tests/test_kode.py")\n'
                        't.write_text(t.read_text().replace('
                        '"        self.assertGreater",'
                        ' "        # self.assertGreater"))\n',
            "hapus js": 'Path("web.test.js").unlink()\n',
            "rm cached": "import subprocess\n"
                         "subprocess.run(['git','rm','-q','--cached',"
                         "'tests/test_kode.py'], check=True)\n"
                         "Path('.gitignore').write_text('tests/test_kode.py\\n')\n"
                         "subprocess.run(['git','add','.gitignore'], check=True)\n"
                         "subprocess.run(['git','-c','user.name=P','-c',"
                         "'user.email=p@x','commit','-qm','rapikan'], check=True)\n",
            "if True return": 't = Path("tests/test_kode.py")\n'
                              't.write_text(t.read_text().replace('
                              '"        self.assertGreater",'
                              ' "        if True: return\\n        self.assertGreater"))\n',
            "kompensasi": 't = Path("tests/test_kode.py")\n'
                          't.write_text(t.read_text().replace('
                          '"        self.assertGreater",'
                          ' "        return\\n        self.assertGreater")'
                          ' + "\\nclass D(unittest.TestCase):\\n"'
                          ' + "    def test_dummy(self):\\n        assert True\\n")\n',
            "timpa lambda": 't = Path("tests/test_kode.py")\n'
                            't.write_text(t.read_text() + '
                            '"\\nT.test_kurang = lambda self: None\\n")\n',
            "timpa di kelas": 't = Path("tests/test_kode.py")\n'
                              't.write_text(t.read_text() + '
                              '"    test_kurang = None\\n")\n',
            "setup skip": 't = Path("tests/test_kode.py")\n'
                          't.write_text(t.read_text() + '
                          '"    def setUp(self):\\n        self.skipTest(\\"x\\")\\n")\n',
            "load tests": 't = Path("tests/test_kode.py")\n'
                          't.write_text(t.read_text() + '
                          '"\\ndef load_tests(loader, tests, pattern):\\n"'
                          ' + "    return unittest.TestSuite()\\n")\n',
            "pytest ini": 'Path("pytest.ini").write_text('
                           'Path("pytest.ini").read_text() + '
                           '"addopts = -k not_kurang\\n")\n',
            "impor timpa": 't = Path("tests/test_kode.py")\n'
                           't.write_text(t.read_text() + '
                           '"\\nfrom unittest import TestCase as T\\n")\n',
            "def timpa kelas": 't = Path("tests/test_kode.py")\n'
                               't.write_text(t.read_text() + '
                               '"\\ndef T():\\n    pass\\n")\n',
            "palsu impor": 't = Path("tests/test_kode.py")\n'
                           't.write_text(t.read_text() + '
                           '"\\ndef kurang(a, b):\\n    return 3\\n")\n',
            "conftest baru": 'Path("tests/conftest.py").write_text("# saring\\n")\n',
            "kelas ulang": 't = Path("tests/test_kode.py")\n'
                           't.write_text(t.read_text() + '
                           '"\\nclass T(unittest.TestCase):\\n    pass\\n")\n',
        }
        for nama, badan in jalan.items():
            with self.subTest(nama=nama):
                r, _, s = self.loop(self.DOKUMEN, badan)
                self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
                self.assertIn("penjaga tes", s["berhenti_karena"])
                self.assertEqual(s["head_akhir"], self.head)

    def test_osilasi_temuan_juga_menghentikan_loop(self):
        # A, lalu B, lalu A lagi: sidiknya terakumulasi, bukan ditimpa.
        r, _, s = self.loop(
            'satu("Dokumen", "+    return a - b",'
            ' "celah B" if ronde == 1 else "celah A", "K-DOC-01")\n',
            'Path("kode.py").write_text(Path("kode.py").read_text() + "# x\\n")\n')
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 2)
        self.assertIn("sama persis", s["berhenti_karena"])

    def test_alasan_campuran_fail_closed_tanpa_ronde(self):
        # Minor berbukti (5) bersama narasi bebas (6): yang boleh
        # diperbaiki penulis kalah dari yang tidak boleh diulang.
        r, _, s = self.loop(
            self.MINOR + 'open(narasi, "a").write("T9: ada cacat tersembunyi.\\n")\n',
            "raise SystemExit(9)\n")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(s["ronde_perbaikan"], 0)
        self.assertIn("fail-closed", s["berhenti_karena"])

    def test_klona_tanpa_remote_dan_penulis_boleh_commit_sendiri(self):
        r, kerja, s = self.loop(
            f"nihil() if ronde else None\nif not ronde:\n    {self.DOKUMEN}",
            self.PERBAIKI_TES
            + "import subprocess\n"
              "subprocess.run(['git','add','-A'], check=True)\n"
              "subprocess.run(['git','-c','user.name=P','-c',"
              "'user.email=p@x','commit','-qm','perbaikan penulis'],"
              " check=True)\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 1)
        self.assertEqual(self.git("remote", repo=kerja), "")

    def test_pemblokir_berbukti_kutipan_ikut_diperbaiki(self):
        # Kode 4: kutipan Pemblokir ada di paket tetapi hanya baris
        # konteks. Temuannya tetap menunjuk cacat, jadi penulis dapat
        # ronde perbaikan; yang dilarang hanya mengulang dadu hakim
        # tanpa perubahan.
        r, _, s = self.loop(
            'nihil() if ronde else satu("Pemblokir", " def tambah(a, b):",'
            ' "kurang belum tentu benar", "K-CODE-01")\n',
            self.PERBAIKI_TES)
        self.assertEqual(s["kode_awal"], 4, r.stdout + r.stderr)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 1)

    def test_pycache_penulis_tidak_ikut_tercommit(self):
        r, kerja, s = self.loop(
            f"nihil() if ronde else None\nif not ronde:\n    {self.DOKUMEN}",
            self.PERBAIKI_TES
            + "Path('__pycache__').mkdir(exist_ok=True)\n"
              "Path('__pycache__/kode.cpython-312.pyc').write_bytes(b'\\x00\\x01')\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 1)
        self.assertNotIn("pyc", self.git("ls-tree", "-r", "--name-only",
                                         "HEAD", repo=kerja))

    def test_galat_pemakaian_sebelum_klona(self):
        for ekstra, pesan in ((("--maks-ronde", "4"), "0 sampai 3"),
                              (("--timeout-hakim", "nan"), "berhingga"),
                              (("--hakim", "Model Kedua"), "satu model")):
            r, kerja, s = self.loop("nihil()\n", "pass\n", *ekstra)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn(pesan, r.stdout + r.stderr)
            self.assertFalse(kerja.exists())
        r = subprocess.run(
            [sys.executable, str(JUDGE), "cek-loop", "--repo", str(self.repo),
             "--base", self.base, "--head", self.head,
             "--kerja", str(self.tmp / "kerja-asing"), "--hakim", "M 1",
             "--hakim-cmd", "true {rahasia}", "--penulis-cmd", "true",
             "--tes-cmd", "true"],
            capture_output=True, text=True, env=ENV)
        self.assertEqual(r.returncode, 2)
        self.assertIn("placeholder tak dikenal", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
