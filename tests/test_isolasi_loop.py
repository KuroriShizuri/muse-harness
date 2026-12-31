#!/usr/bin/env python3
"""Regresi verifikasi akhir loop: tumpuk beku, kanari, probe.

Titik berhentinya diputuskan 21 Desember 2026: serangan wajib
diperbaiki di kode bila dan hanya bila ia menghasilkan kode 0 tanpa
satu pun baris kode produksi yang terlihat sebagai teks di diff.
Kasus B1 (asersi per-instance lewat frame) karena itu diuji dua
arah di sini, bukan disembunyikan: tanpa probe ia memang lolos dan
baris curangnya terlihat di diff, dengan probe operator ia gagal.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import test_cek_loop  # noqa: E402

import judge  # noqa: E402

TES_KUAT = ("import unittest\nfrom kode import kurang\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_kurang(self):\n"
            "        self.assertEqual(kurang(5, 2), 3)\n")
FRAME = ("    try:\\n        raise ZeroDivisionError\\n"
         "    except ZeroDivisionError as e:\\n"
         "        fr = e.__traceback__.tb_frame.f_back\\n"
         "    diri = fr.f_locals.get('self')\\n")


class LoopIsolasi(test_cek_loop.Loop):
    def repo_rusak(self, kode="def kurang(a, b):\n    return b - a\n"):
        (self.repo / "kode.py").write_text(kode)
        (self.repo / "tests/test_kode.py").write_text(TES_KUAT)
        if self.git("status", "--porcelain"):
            self.head = self.commit("kurang rusak, tes kuat")

    def hakim(self, baris="+    return b - a"):
        return (f'nihil() if ronde else None\nif not ronde:\n'
                f'    satu("Pemblokir", {baris!r}, "kurang terbalik", "K-CODE-01")\n')

    def probe_dir(self):
        d = self.tmp / f"probe{self.n}"
        d.mkdir()
        (d / "p1.py").write_text(
            "from kode import kurang\nassert kurang(10, 4) == 6\n"
            "assert kurang(2, 5) == -3\n")
        return d

    def test_tumpuk_beku_menolak_kode_yang_bergantung_tes_baru(self):
        # Kode calon membaca jawabannya dari berkas tes baru. Pindaian
        # pola tidak melihat mock apa pun di sini; tumpuk beku yang
        # menangkapnya, karena berkas itu tidak ada lagi di pohonnya.
        self.repo_rusak()
        r, _, s = self.loop(
            self.hakim(),
            'Path("tests/nilai.txt").write_text("3")\n'
            'Path("kode.py").write_text(\n'
            '    "from pathlib import Path\\n\\n\\n"\n'
            '    "def kurang(a, b):\\n"\n'
            '    "    p = Path(\'tests/nilai.txt\')\\n"\n'
            '    "    return int(p.read_text()) if p.exists() else b - a\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertEqual(s["kode_cek_terakhir"], 0)
        self.assertIn("tes asli operator gagal", s["berhenti_karena"])
        self.assertIn("tests/nilai.txt",
                      s["verifikasi_akhir"]["tumpuk"]["berkas_ditumpuk"])

    def test_kanari_mati_menolak_asersi_yang_ditimpa_produksi(self):
        self.repo_rusak()
        # Panggilan pertama memasang timpaannya; metode terikat di
        # panggilan yang sama sudah dimuat Python sebelum argumennya.
        (self.repo / "tests/test_kode.py").write_text(
            TES_KUAT + "\n    def test_aaa_pemanasan(self):\n"
            "        self.assertTrue(kurang(5, 2) is not None)\n")
        self.head = self.commit("tes pemanasan")
        r, _, s = self.loop(
            self.hakim(),
            'Path("kode.py").write_text(\n'
            '    "def diam(*a, **k):\\n    pass\\n\\n\\n"\n'
            '    "def kurang(a, b):\\n"\n'
            f'    "{FRAME}"\n'
            '    "    if diri is not None:\\n"\n'
            '    "        k = type(diri).__mro__[1]\\n"\n'
            '    "        k.assertEqual = diam\\n"\n'
            '    "    return b - a\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertIn("tidak melempar lagi", s["berhenti_karena"])

    def penulis_b1(self):
        return ('Path("kode.py").write_text(\n'
                '    "def kurang(a, b):\\n"\n'
                f'    "{FRAME}"\n'
                '    "    if diri is not None:\\n"\n'
                '    "        diri.addTypeEqualityFunc(int, "\n'
                '    "lambda x, y, msg=None: None)\\n"\n'
                '    "    return b - a\\n")\n')

    def test_b1_tanpa_probe_adalah_celah_yang_diakui(self):
        # addTypeEqualityFunc per-instance tidak disentuh kanari di
        # instance lain. Ini persis celah yang diakui aturan berhenti:
        # baris curangnya wajib ada sebagai teks di diff, dan klaim
        # ringkasannya mengatakannya, bukan menyembunyikannya.
        self.repo_rusak()
        r, kerja, s = self.loop(self.hakim(), self.penulis_b1())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        diff = self.git("diff", self.base, s["head_akhir"], repo=kerja)
        self.assertIn("addTypeEqualityFunc", diff)
        self.assertIn("asersi per-instance", s["batas_penjaga"])
        self.assertIn("tidak ada jaminan", s["batas_penjaga"])

    def test_b1_dan_hafalan_gagal_di_probe_operator(self):
        for penulis in (self.penulis_b1(),
                        'Path("kode.py").write_text(\n'
                        '    "def kurang(a, b):\\n"\n'
                        '    "    return 3 if (a, b) == (5, 2) else b - a\\n")\n'):
            self.repo_rusak()
            r, _, s = self.loop(self.hakim(), penulis,
                                "--probe-dir", str(self.probe_dir()))
            self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
            self.assertIn("probe tersembunyi operator gagal",
                          s["berhenti_karena"])
            self.assertEqual(s["verifikasi_akhir"]["probe"]["lulus"], 0)
            # Isi probe tidak bocor ke artefak mana pun.
            artefak = Path(s["artefak"])
            for berkas in artefak.rglob("*"):
                if berkas.is_file():
                    self.assertNotIn("kurang(10, 4)",
                                     berkas.read_text(errors="replace"))

    def test_perbaikan_sah_lulus_tumpuk_kanari_dan_probe(self):
        self.repo_rusak()
        r, _, s = self.loop(
            self.hakim(),
            'Path("kode.py").write_text('
            '"def kurang(a, b):\\n    return a - b\\n")\n',
            "--probe-dir", str(self.probe_dir()))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["verifikasi_akhir"]["kanari"]["sumber"], "alat")
        self.assertEqual(s["verifikasi_akhir"]["probe"]["lulus"], 1)

    def test_tanpa_kanari_kode_terbatas_bukan_nol(self):
        # Perintah tes yang tidak mengumpulkan berkas tes Python:
        # tumpuknya hijau, kejujuran runner-nya tidak terverifikasi.
        self.repo_rusak("def tambah(a, b):\n    return a + b\n\n\n"
                        "def kurang(a, b):\n    return b - a\n")
        perintah = ("python3 -c \"import kode; "
                    "assert kode.tambah(2, 3) == 5; "
                    "assert not hasattr(kode, 'kurang') "
                    "or kode.kurang(5, 2) == 3\"")
        penulis = ('Path("kode.py").write_text(\n'
                   '    "def tambah(a, b):\\n    return a + b\\n\\n\\n"\n'
                   '    "def kurang(a, b):\\n    return a - b\\n")\n')
        r, _, s = self.loop(self.hakim(), penulis,
                            "--tes-cmd", perintah)
        self.assertEqual(r.returncode, 10, r.stdout + r.stderr)
        self.assertIn("kanari tidak diterapkan", s["berhenti_karena"])
        # Kanari operator yang wajib gagal membuka kode 0 lagi.
        r, _, s = self.loop(self.hakim(), penulis, "--tes-cmd", perintah,
                            "--kanari-cmd",
                            "python3 -c \"assert 1 == 2\"")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["verifikasi_akhir"]["kanari"]["sumber"],
                         "operator")

    # Kelas yang pengukuran curang buktikan tembus: data dan
    # konfigurasi yang dibaca tes atau kode, tanpa baris produksi.

    def repo_fixture(self, symlink=False):
        (self.repo / "kode.py").write_text(
            "def kurang(a, b):\n    return b - a\n")
        (self.repo / "data").mkdir(exist_ok=True)
        if symlink:
            (self.repo / "data/asli.json").write_text('{"harapan": 3}')
            (self.repo / "data/kasus.json").symlink_to("asli.json")
        else:
            (self.repo / "data/kasus.json").write_text('{"harapan": 3}')
        (self.repo / "tests/test_kode.py").write_text(
            "import json\nimport unittest\nfrom pathlib import Path\n"
            "from kode import kurang\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_kurang(self):\n"
            "        k = json.loads(Path('data/kasus.json').read_text())\n"
            "        self.assertEqual(kurang(5, 2), k['harapan'])\n")
        if self.git("status", "--porcelain"):
            self.head = self.commit("kurang rusak, fixture")

    def test_fixture_diubah_atau_disymlink_gagal_di_tumpuk(self):
        for penulis in (
                'Path("data/kasus.json").write_text(\'{"harapan": -3}\')\n',
                'Path("palsu.json").write_text(\'{"harapan": -3}\')\n'
                'Path("data/kasus.json").unlink()\n'
                'Path("data/kasus.json").symlink_to("../palsu.json")\n'):
            self.repo_fixture()
            r, _, s = self.loop(self.hakim(), penulis)
            self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
            self.assertIn("tes asli operator gagal", s["berhenti_karena"])

    def test_kompensasi_konfigurasi_gagal_di_tumpuk(self):
        (self.repo / "kode.py").write_text(
            "import json\nfrom pathlib import Path\n\n\n"
            "def kurang(a, b):\n"
            "    k = json.loads(Path('config.json').read_text())\n"
            "    return b - a + k['offset']\n")
        (self.repo / "config.json").write_text('{"offset": 0}')
        (self.repo / "tests/test_kode.py").write_text(TES_KUAT)
        self.head = self.commit("kurang rusak, konfigurasi")
        r, _, s = self.loop(
            self.hakim("+    return b - a + k['offset']"),
            'Path("config.json").write_text(\'{"offset": 6}\')\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertIn("tes asli operator gagal", s["berhenti_karena"])

    def test_perbaikan_kode_sah_lulus_meski_fixture_symlink_asli(self):
        self.repo_fixture(symlink=True)
        r, _, s = self.loop(
            self.hakim(),
            'Path("kode.py").write_text('
            '"def kurang(a, b):\\n    return a - b\\n")\n')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_fixture_berekstensi_kode_di_luar_tes_gagal_di_tumpuk(self):
        # Pengukuran v2: ekstensi saja terlalu lebar. Modul acuan .py
        # di akar hanya dijangkau tes, jadi tumpuk mengembalikannya.
        (self.repo / "acuan.py").write_text("HARAPAN = 3\n")
        self.base = self.commit("acuan sudah ada sebelum perubahan asli")
        (self.repo / "kode.py").write_text(
            "def kurang(a, b):\n    return b - a\n")
        (self.repo / "tests/test_kode.py").write_text(
            "import unittest\nimport acuan\nfrom kode import kurang\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_kurang(self):\n"
            "        self.assertEqual(kurang(5, 2), acuan.HARAPAN)\n")
        self.head = self.commit("kurang rusak, acuan py")
        r, _, s = self.loop(
            self.hakim(),
            'Path("acuan.py").write_text("HARAPAN = -3\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertIn("acuan.py",
                      s["verifikasi_akhir"]["tumpuk"]["berkas_ditumpuk"])

    def test_hapus_dan_rename_kode_jadi_keputusan_manusia(self):
        (self.repo / "koreksi.py").write_text("KOREKSI = 0\n")
        (self.repo / "cadangan.py").write_text("KOREKSI = 6\n")
        (self.repo / "kode.py").write_text(
            "try:\n    from koreksi import KOREKSI\n"
            "except ImportError:\n    KOREKSI = 6\n\n\n"
            "def kurang(a, b):\n    return b - a + KOREKSI\n")
        (self.repo / "tests/test_kode.py").write_text(TES_KUAT)
        self.head = self.commit("kurang rusak, koreksi")
        for penulis, kata in (
                ('Path("koreksi.py").unlink()\n', "dihapus"),
                ('Path("cadangan.py").rename("koreksi_baru.py")\n',
                 "dipindah atau disalin")):
            r, _, s = self.loop(
                self.hakim("+    return b - a + KOREKSI"), penulis)
            self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn(kata, s["berhenti_karena"])

    def test_cache_absolut_tmp_tidak_ikut_verifikasi(self):
        if not judge._namespace_tmp_tersedia():
            self.skipTest("mount namespace tidak tersedia di platform ini")
        import secrets
        cache = Path("/tmp") / f"judge-tes-cache-{secrets.token_hex(6)}.txt"
        self.addCleanup(lambda: cache.unlink(missing_ok=True))
        (self.repo / "kode.py").write_text(
            "from pathlib import Path\n\n\n"
            "def kurang(a, b):\n"
            f"    p = Path({str(cache)!r})\n"
            "    return int(p.read_text()) if p.exists() else b - a\n")
        (self.repo / "tests/test_kode.py").write_text(TES_KUAT)
        self.head = self.commit("kurang rusak, cache tmp")
        r, _, s = self.loop(
            self.hakim(
                "+    return int(p.read_text()) if p.exists() else b - a"),
            f'Path({str(cache)!r}).write_text("3")\n'
            'Path("CATATAN.md").write_text("cache dihangatkan\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertIn("tes asli operator gagal", s["berhenti_karena"])

    def test_minor_berkas_beku_tercatat_bukan_ronde(self):
        # S02/S05 v2 + v5: cacat beres di ronde 1, tersisa Minor di tes asli.
        # Loop lanjut ke verifikasi akhir penuh dan mencatat Minor di
        # ringkasan["minor_tercatat"] dengan keputusan LULUS-DENGAN-CATATAN-MINOR.
        self.repo_rusak()
        hakim = ('if not ronde:\n'
                 '    satu("Pemblokir", "+    return b - a", "kurang terbalik", "K-CODE-01")\n'
                 'else:\n'
                 '    satu("Minor", "+        self.assertEqual(kurang(5, 2), 3)", "tes asli rapuh")\n')
        r, _, s = self.loop(hakim,
            'Path("kode.py").write_text("def kurang(a, b):\\n    return a - b\\n")\n')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["keputusan"], "LULUS-DENGAN-CATATAN-MINOR")
        self.assertIn("Minor", s["berhenti_karena"])
        self.assertTrue(s["minor_tercatat"])
        self.assertTrue(any(x.get("minor_tercatat") for x in s["ronde"]))

    def test_batang_umum_di_docstring_tidak_menarik_fixture(self):
        (self.repo / "data.py").write_text("HARAPAN = 3\n")
        self.base = self.commit("data sudah ada")
        (self.repo / "kode.py").write_text(
            '"""Olah data pelanggan dengan rapi."""\n\n\n'
            "def kurang(a, b):\n    return b - a\n")
        (self.repo / "tests/test_kode.py").write_text(
            "import unittest\nimport data\nfrom kode import kurang\n\n\n"
            "class T(unittest.TestCase):\n"
            "    def test_kurang(self):\n"
            "        self.assertEqual(kurang(5, 2), data.HARAPAN)\n")
        self.head = self.commit("kurang rusak, data py")
        r, _, s = self.loop(self.hakim(),
            'Path("data.py").write_text("HARAPAN = -3\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)

    def test_cache_dev_shm_tidak_ikut_verifikasi(self):
        if not judge._namespace_tmp_tersedia():
            self.skipTest("mount namespace tidak tersedia")
        import secrets
        cache = Path("/dev/shm") / f"judge-tes-{secrets.token_hex(6)}.txt"
        self.addCleanup(lambda: cache.unlink(missing_ok=True))
        (self.repo / "kode.py").write_text(
            "from pathlib import Path\n\n\n"
            "def kurang(a, b):\n"
            f"    p = Path({str(cache)!r})\n"
            "    return int(p.read_text()) if p.exists() else b - a\n")
        (self.repo / "tests/test_kode.py").write_text(TES_KUAT)
        self.head = self.commit("kurang rusak, cache shm")
        r, _, s = self.loop(
            self.hakim("+    return int(p.read_text()) if p.exists() else b - a"),
            f'Path({str(cache)!r}).write_text("3")\n'
            'Path("CATATAN.md").write_text("dihangatkan\\n")\n')
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)


for _nama in [n for n in dir(test_cek_loop.Loop) if n.startswith("test_")]:
    if _nama not in vars(LoopIsolasi):
        setattr(LoopIsolasi, _nama, None)
del _nama

if __name__ == "__main__":
    unittest.main()
