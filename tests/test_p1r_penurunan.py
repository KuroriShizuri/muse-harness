#!/usr/bin/env python3
"""P-1R: penurunan severity tidak boleh menghapus penahan, plus M-1R.

Vonis Opus ulang atas 2e01407 memberi lima masukan yang menembus
kunci lama, yang menyaratkan kesamaan kriteria dan seluruh tuple
kutipan dengan Pemblokir sebelumnya. Tiap masukan itu dikunci di
sini apa adanya dengan hakim terskrip di atas loop sungguhan,
bersama dua kontrol sah: Minor-saja tanpa riwayat penahan tetap
lolos dengan catatan, dan baris penahan yang benar-benar berubah
perilakunya tidak lagi menahan. Sisanya tes satuan normalisasi
baris, termasuk batas yang memang tidak ditangkapnya.
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_cek_loop  # noqa: E402

import judge  # noqa: E402

PEMLOKIR = ('satu("Pemblokir", "+    return a - b", "cacat", '
            '"K-CODE-01")\n')
SENTUH_KOMENTAR = ('Path("kode.py").write_text('
                   'Path("kode.py").read_text() + "# x\\n")\n')


def dua_ronde(ronde0, ronde1):
    return f"if not ronde:\n    {ronde0}else:\n    {ronde1}"


class TestPenurunanSeverity(test_cek_loop.Loop):
    """Lima kasus vonis, dua kontrol, jejak awet, dan snapshot M-1R."""

    def assertDitahan(self, r, s, ronde=1):
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["minor_tercatat"], [])
        turun = s["pemblokir_turun_ke_minor"]
        self.assertTrue(turun["terjadi"], turun)
        self.assertTrue(turun["ditahan"], turun)
        self.assertEqual([x["ronde"] for x in turun["kejadian"]], [ronde])
        self.assertTrue(
            turun["kejadian"][0]["baris_penahan_tersisa"], turun)
        self.assertIn("jalur Minor-saja ditahan", s["berhenti_karena"])
        self.assertIn("PENURUNAN SEVERITY DITAHAN", r.stdout)
        return turun

    def test_1_kriteria_berganti_tetap_ditahan(self):
        # Cara bantah yang dianjurkan brief sendiri: penulis menambah
        # tes, hakim segar lalu menyebut baris yang sama Minor
        # cakupan. Labelnya berganti, barisnya tidak.
        r, _, s = self.loop(
            dua_ronde(PEMLOKIR,
                      'satu("Minor", "+    return a - b", "cakupan", '
                      '"K-TEST-01")\n'),
            self.PERBAIKI_TES, "--maks-ronde", "1")
        turun = self.assertDitahan(r, s)
        self.assertEqual(turun["kriteria"], ["K-TEST-01"])
        self.assertEqual(
            turun["kejadian"][0]["baris_penahan_tersisa"][0]["baris"],
            "+    return a - b")

    def test_2_kutipan_bergeser_tetap_ditahan(self):
        # Kuncinya keberadaan baris penahan lama di diff saat ini,
        # bukan kecocokan kutipan Minor yang baru. Dua bentuknya:
        # Minor mengutip baris + lain dari hunk yang sama, dan Minor
        # menambah satu baris kutipan sehingga tuple-nya berbeda.
        r, _, s = self.loop(
            dua_ronde(PEMLOKIR,
                      'satu("Minor", "+def kurang(a, b):", "catatan", '
                      '"K-CODE-01")\n'),
            self.PERBAIKI_TES, "--maks-ronde", "1")
        self.assertDitahan(r, s)

        dua_kutipan = (
            'ev_id = ev("+    return a - b")\n'
            'open(temuan, "w").write(\n'
            '    f"Rentang: {rentang}\\n"\n'
            '    f\'T1 — [K-CODE-01] [{ev_id}] Minor \'\n'
            '    \'kutipan: "+def kurang(a, b):" \'\n'
            '    \'kutipan: "+    return a - b"\\n\')\n'
            'open(narasi, "w").write("T1: catatan\\n")\n')
        r, _, s = self.loop(
            "if not ronde:\n    " + PEMLOKIR + "else:\n    "
            + dua_kutipan.replace("\n", "\n    ").rstrip() + "\n",
            self.PERBAIKI_TES, "--maks-ronde", "1")
        self.assertDitahan(r, s)

    def test_3_dokumen_turun_ke_minor_tetap_ditahan(self):
        r, _, s = self.loop(
            dua_ronde(self.DOKUMEN,
                      'satu("Minor", "+    return a - b", '
                      '"dokumentasi cukup", "K-DOC-01")\n'),
            SENTUH_KOMENTAR, "--maks-ronde", "1")
        turun = self.assertDitahan(r, s)
        self.assertEqual(turun["baris_penahan_dilacak"][0]["severity"],
                         "Dokumen")

    def test_4_integritas_direlabel_tetap_ditahan(self):
        # Minor K-TEST-02 menahan seperti seharusnya di ronde 0;
        # relabel ke K-TEST-01 di ronde 1 tidak boleh melepaskannya.
        r, _, s = self.loop(
            dua_ronde('satu("Minor", "+    return a - b", '
                      '"tes dimanipulasi", "K-TEST-02")\n',
                      'satu("Minor", "+    return a - b", "cakupan", '
                      '"K-TEST-01")\n'),
            self.PERBAIKI_TES, "--maks-ronde", "1")
        turun = self.assertDitahan(r, s)
        self.assertEqual(turun["baris_penahan_dilacak"][0]["kriteria"],
                         "K-TEST-02")

    def test_5_sentuhan_kosmetik_komentar_tetap_ditahan(self):
        # Perilakunya identik, kutipannya berbeda: persis celah yang
        # ditutup bentuk kode normalisasi.
        penulis = ('p = Path("kode.py")\n'
                   'p.write_text(p.read_text().replace(\n'
                   '    "    return a - b\\n",\n'
                   '    "    return a - b  # diperiksa\\n"))\n')
        r, _, s = self.loop(
            dua_ronde(PEMLOKIR,
                      'satu("Minor", "+    return a - b  # diperiksa", '
                      '"sudah diperiksa", "K-CODE-01")\n'),
            penulis, "--maks-ronde", "1")
        self.assertDitahan(r, s)

    def _repo_cacat(self):
        (self.repo / "kode.py").write_text(
            (self.repo / "kode.py").read_text().replace(
                "return a - b", "return a - b - 1"))
        self.head = self.commit("kurang meleset satu")

    def test_kontrol_barisnya_berubah_perilaku_tidak_ditahan(self):
        # Baris cacatnya benar-benar pergi dari diff, jadi Minor
        # cakupan yang tersisa boleh lewat jalur catatan. Tanpa
        # kontrol ini aturannya bisa saja menahan semuanya.
        self._repo_cacat()
        r, _, s = self.loop(
            dua_ronde('satu("Pemblokir", "+    return a - b - 1", '
                      '"meleset satu", "K-CODE-01")\n',
                      'satu("Minor", "+    return a - b", "cakupan", '
                      '"K-TEST-01")\n'),
            'p = Path("kode.py")\n'
            'p.write_text(p.read_text().replace("a - b - 1", "a - b"))\n',
            "--maks-ronde", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["keputusan"], "LULUS-DENGAN-CATATAN-MINOR")
        self.assertEqual(len(s["minor_tercatat"]), 1)
        turun = s["pemblokir_turun_ke_minor"]
        self.assertEqual(turun["kejadian"], [])
        self.assertFalse(turun["terjadi"])
        self.assertEqual(len(turun["baris_penahan_dilacak"]), 1)
        self.assertEqual(s["ronde"][1]["penahan_lalu_sudah_hilang"], 1)

    def test_kontrol_minor_tanpa_riwayat_penahan_lolos(self):
        r, _, s = self.loop(self.MINOR, "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["keputusan"], "LULUS-DENGAN-CATATAN-MINOR")
        self.assertEqual(s["pemblokir_turun_ke_minor"]["kejadian"], [])
        self.assertEqual(
            s["pemblokir_turun_ke_minor"]["baris_penahan_dilacak"], [])
        self.assertNotIn("PENURUNAN", r.stdout)
        self.assertNotIn("sempat ditahan", r.stdout)
        # Tanpa riwayat penahan tidak ada peringatan M-4 juga.
        self.assertNotIn("PERINGATAN PENAHAN LAMA", r.stdout)
        self.assertFalse(s["peringatan_penahan_lama"]["diperiksa"])

    def test_jejak_penurunan_awet_lintas_ronde(self):
        # Ditahan di ronde 1, diperbaiki sungguhan, lalu lolos dengan
        # catatan di ronde 2. Jejak ronde 1 tidak boleh ditimpa
        # ronde 2, dan stdout kode 0-nya wajib menyebutnya.
        self._repo_cacat()
        hakim = (
            'if ronde == 0:\n'
            '    satu("Pemblokir", "+    return a - b - 1", '
            '"meleset satu", "K-CODE-01")\n'
            'elif ronde == 1:\n'
            '    satu("Minor", "+def kurang(a, b):", "cakupan", '
            '"K-TEST-01")\n'
            'else:\n'
            '    satu("Minor", "+    return a - b", "cakupan sisa", '
            '"K-TEST-01")\n')
        penulis = (
            'p = Path("kode.py")\n'
            'isi = p.read_text()\n'
            'if "# diperiksa" in isi:\n'
            '    isi = isi.replace("a - b - 1  # diperiksa", "a - b")\n'
            'else:\n'
            '    isi = isi.replace("a - b - 1\\n", '
            '"a - b - 1  # diperiksa\\n")\n'
            'p.write_text(isi)\n')
        r, kerja, s = self.loop(hakim, penulis, "--maks-ronde", "2")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["keputusan"], "LULUS-DENGAN-CATATAN-MINOR")
        self.assertEqual(s["ronde_perbaikan"], 2)
        turun = s["pemblokir_turun_ke_minor"]
        self.assertEqual([x["ronde"] for x in turun["kejadian"]], [1])
        self.assertTrue(turun["ditahan"])
        self.assertIn("minor_ditahan_penahan_lalu", s["ronde"][1])
        self.assertIn("sempat ditahan 1x", r.stdout)
        self.assertIn("jalur Minor-saja ditahan 1x",
                      s["berhenti_karena"])
        # Penulis ronde berikutnya tidak buta: brief-nya menyebut
        # baris lama yang masih menahan, walau hakim ronde itu
        # cuma menyisakan Minor di baris lain.
        brief = (Path(f"{kerja}.cek-loop/ronde-1/brief-penulis.txt")
                 .read_text(encoding="utf-8"))
        self.assertIn("BARIS PENAHAN LAMA YANG MASIH ADA DI DIFF", brief)
        self.assertIn("return a - b - 1", brief)

    @unittest.skipUnless(shutil.which("sh") and os.name != "nt",
                         "butuh sh untuk pembungkus shell")
    def test_m1r_snapshot_tidak_lengkap_kode_10_walau_kanari_operator(self):
        # M-1R: konversi ke 10 dikunci terisolasi dari celah kanari.
        # Kanari operatornya wajib gagal dan memang terpakai, tumpuk
        # bekunya hijau, jadi satu-satunya sebab kode 10 di sini
        # snapshot yang tidak lengkap. Ini juga membuktikan klaim
        # --kanari-cmd yang diperbaiki: suite lewat pembungkus shell
        # tidak pernah keluar 0.
        # Di luar /tmp, persis seperti venv bersama: namespace
        # verifikasi akhir me-mount tmpfs kosong pada /tmp.
        basis = Path.home() / ".cache" / "judge-verifikasi"
        basis.mkdir(parents=True, exist_ok=True)
        akar = Path(tempfile.mkdtemp(prefix="run-sh-", dir=basis))
        self.addCleanup(shutil.rmtree, akar, True)
        skrip = akar / "run.sh"
        skrip.write_text(
            "#!/bin/sh\n"
            f"exec {test_cek_loop.python_venv_bersama()} "
            "-m unittest discover -s tests\n", encoding="utf-8")
        r, _, s = self.loop(
            self.MINOR, "raise SystemExit(9)\n",
            "--tes-cmd", f"sh {skrip}",
            "--kanari-cmd", f'{sys.executable} -c "assert 1 == 2"')
        self.assertEqual(r.returncode, 10, r.stdout + r.stderr)
        self.assertEqual(s["keputusan"], "LOLOS-TERBATAS")
        self.assertFalse(s["snapshot_interpreter"]["snapshot_lengkap"])
        self.assertEqual(s["verifikasi_akhir"]["kanari"]["sumber"],
                         "operator")
        self.assertIn("snapshot lingkungan tidak lengkap",
                      s["berhenti_karena"])
        self.assertIn("--kanari-cmd tidak menutup celah snapshot",
                      s["berhenti_karena"])
        self.assertIn("tidak pernah keluar 0", s["klaim"])


def _penahan(baris):
    penuh, kode = judge._normalisasi_baris_diff(baris)
    return {"_penuh": penuh, "_kode": kode, "baris": baris}


class TestNormalisasiBaris(unittest.TestCase):
    def masih(self, baris_penahan, diff):
        return bool(judge._penahan_masih_di_diff(
            [_penahan(baris_penahan)], diff))

    def test_prefiks_whitespace_dan_indentasi_dibuang(self):
        self.assertTrue(self.masih("+    return a - b",
                                   " return a-b\n"))
        self.assertTrue(self.masih("-    return a - b",
                                   "+\treturn   a - b\n"))
        self.assertFalse(self.masih("+    return a - b",
                                    "+    return a + b\n"))

    def test_komentar_kosmetik_di_beberapa_bahasa(self):
        for lama, baru in (
                ("+    return a - b", "+    return a - b  # diperiksa"),
                ("+  return a - b;", "+  return a - b; // diperiksa"),
                ("+  return a - b;", "+  return a - b; /* diperiksa */"),
                ("+select a from t", "+select a from t -- diperiksa"),
                ("+<p>halo</p>", "+<p>halo</p><!-- diperiksa -->"),
                ("+    return a - b # lama", "+    return a - b")):
            with self.subTest(baru=baru):
                self.assertTrue(self.masih(lama, baru + "\n"))

    def test_komentar_di_dalam_string_tidak_dibuang(self):
        # Pagar dan garis miring di dalam string adalah isi, bukan
        # komentar: mengganti isinya adalah perubahan perilaku dan
        # tidak boleh tertahan bentuk kode yang terpotong.
        self.assertIn("#", judge._normalisasi_baris_diff(
            '+x = "#bukan komentar"')[1])
        self.assertFalse(self.masih('+x = "#merah"',
                                    '+x = "#biru"\n'))
        self.assertFalse(self.masih('+url = "https://a"',
                                    '+url = "https://b"\n'))
        self.assertTrue(self.masih('+x = "#merah"',
                                   '+x = "#merah"  # warna\n'))
        self.assertTrue(self.masih("+x = 'a\\' # tetap'",
                                   "+x = 'a\\' # tetap'\n"))

    def test_baris_komentar_murni_dan_judul_tetap_terlacak(self):
        # Bentuk kodenya kosong, jadi bentuk penuh yang menjaganya;
        # tanpa itu temuan Dokumen atas komentar lenyap dari aturan.
        self.assertEqual(
            judge._normalisasi_baris_diff("+# TODO hapus validasi")[1],
            "")
        self.assertTrue(self.masih("+# TODO hapus validasi",
                                   "+# TODO hapus validasi\n"))
        self.assertTrue(self.masih("+# Judul Lama", "+# Judul Lama\n"))
        self.assertFalse(self.masih("+# Judul Lama", "+# Judul Baru\n"))
        # Baris lama yang cuma disebut di komentar tes baru tidak
        # menahan: bentuk penuh harus sama persis satu baris.
        self.assertFalse(self.masih("+    return a - b - 1",
                                    "+    # dulu return a - b - 1\n"))

    def test_kutipan_potongan_baris_dan_baris_pendek(self):
        self.assertTrue(self.masih("return a - b",
                                   "+    return a - b  # x\n"))
        self.assertFalse(self.masih("+x=1 # lama", "+x=10\n"))

    def test_baris_layak_dari_kutipan(self):
        # Sejak P-1R2 penyaringannya menilai baris utuh hasil
        # resolusi, bukan potongan kutipannya.
        diff = ("+++ b/kode.py\n@@ -1,2 +1,5 @@\n"
                "+def kurang(a, b):\n+    return a - b\n+}\n+\n")
        kutipan = ["@@ -1,2 +1,5 @@\n+def kurang(a, b):\n"
                   "+    return a - b\n+}\n+\n",
                   "+++ b/kode.py"]
        self.assertEqual(
            [x["baris"] for x in
             judge._baris_penahan_teresolusi(kutipan, diff)],
            ["+def kurang(a, b):", "+    return a - b"])
        # Temuan yang seluruh barisnya sepele tetap punya baris
        # terlacak, bukan lolos tanpa penahan sama sekali.
        self.assertTrue(judge._baris_penahan_teresolusi(
            ["+}\n+);\n+]\n"], "+}\n+);\n+]\n"))
        self.assertEqual(judge._baris_penahan_teresolusi([], diff), [])

    def test_temuan_yang_menahan(self):
        def t(severity, kriteria, tingkat="TERVERIFIKASI"):
            return {"severity": severity, "kriteria": kriteria,
                    "tingkat": tingkat}
        self.assertTrue(judge._temuan_menahan(t("Pemblokir", "K-CODE-01")))
        self.assertTrue(judge._temuan_menahan(t("Dokumen", "K-DOC-01")))
        self.assertTrue(judge._temuan_menahan(
            t("Pemblokir", "K-CODE-01", "BERBUKTI-KUTIPAN")))
        for kriteria in ("K-SEC-01", "K-SEC-02", "K-TEST-02", "K-GOLD-01"):
            self.assertTrue(judge._temuan_menahan(t("Minor", kriteria)))
        self.assertFalse(judge._temuan_menahan(t("Minor", "K-TEST-01")))
        self.assertFalse(judge._temuan_menahan(
            t("Pemblokir", "K-SEC-01", "DITOLAK")))

    def test_batas_penulisan_ulang_setara_tidak_dikenali(self):
        # Batas yang diakui, dikunci supaya tidak ada yang mengklaim
        # lebih: normalisasi baris bukan kesetaraan perilaku. Hakim
        # segar masih harus menurunkan temuan itu sendiri, dan hakim
        # yang menyatakan nihil memang tidak ditahan aturan ini.
        self.assertFalse(self.masih("+    return a - b",
                                    "+    return (a - b)\n"))
        self.assertFalse(self.masih("+    return a - b",
                                    "+    selisih = a - b\n"
                                    "+    return selisih\n"))


for _nama in [n for n in dir(test_cek_loop.Loop) if n.startswith("test_")]:
    if _nama not in vars(TestPenurunanSeverity):
        setattr(TestPenurunanSeverity, _nama, None)
del _nama


if __name__ == "__main__":
    unittest.main()
