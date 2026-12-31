#!/usr/bin/env python3
"""P-1R2: kutipan potongan baris dilacak lewat baris diff utuhnya.

Vonis Opus atas v5b menunjukkan pelacakan P-1R masih
menormalisasi potongannya sendiri, jadi potongan pendek,
berprefiks -/+/spasi, dan potongan komentar atau judul Markdown
dilacak tanpa pernah bisa cocok: penahannya lepas walau barisnya
tidak berubah, bahkan lebih longgar daripada kunci lama 2e01407
untuk kutipan yang persis sama. Kutipan "x < 0" dan "- 1"
sendirian memang di bawah MIN_KUTIPAN dan ditolak, jadi bentuk
yang benar-benar bisa masuk loop adalah potongan itu sebagai
satu baris kutipan multi-baris yang tetangganya kemudian
berubah; tes loop di sini memakai bentuk itu apa adanya, dan
potongan telanjangnya dikunci di tes satuan resolusi. Sisanya
kutipan ambigu, kunci lama, dan M-4: setiap kode 0 yang punya
riwayat penahan meninggalkan peringatan, termasuk hakim nihil.
"""
import sys
import unittest
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_cek_loop  # noqa: E402

import judge  # noqa: E402

# satu() bawaan tidak bisa mengutip multi-baris: bukti di prompt
# berprefiks "| " per baris, jadi kutipan verbatimnya tidak ada
# di sana dan ev() gagal. Jangkarnya satu potongan yang memang
# terlihat, kutipannya ditulis mentah dengan escape \n.
PENOLONG = (
    'def satu_mentah(severity, jangkar, mentah, teks, kriteria):\n'
    '    open(temuan, "w", encoding="utf-8").write(\n'
    '        f"Rentang: {rentang}\\nT1 — [{kriteria}] "\n'
    '        f"[{ev(jangkar)}] {severity} "\n'
    '        \'kutipan: "\' + mentah + \'"\\n\')\n'
    '    open(narasi, "w", encoding="utf-8").write(f"T1: {teks}\\n")\n')

MINOR_KURANG = ('satu("Minor", "+def kurang(a, b):", "cakupan", '
                '"K-TEST-01")\n')


def satu_mentah(severity, jangkar, kutipan, teks, kriteria):
    mentah = (kutipan.replace("\\", "\\\\").replace("\n", "\\n")
              .replace('"', '\\"'))
    return (f"satu_mentah({severity!r}, {jangkar!r}, {mentah!r}, "
            f"{teks!r}, {kriteria!r})\n")


def dua_ronde(ronde0, ronde1):
    return PENOLONG + f"if not ronde:\n    {ronde0}else:\n    {ronde1}"


class TestPotonganDiLoop(test_cek_loop.Loop):
    def assertDitahan(self, r, s):
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["minor_tercatat"], [])
        turun = s["pemblokir_turun_ke_minor"]
        self.assertTrue(turun["ditahan"], turun)
        self.assertIn("PENURUNAN SEVERITY DITAHAN", r.stdout)
        return turun

    def _kode(self, ubah):
        p = self.repo / "kode.py"
        p.write_text(ubah(p.read_text(encoding="utf-8")),
                     encoding="utf-8")
        self.head = self.commit("bentuk kasus P-1R2")

    def test_potongan_pendek_tetap_ditahan(self):
        # "x < 0" normalisasinya tiga karakter, di bawah aturan
        # potongan lama. Tetangganya yang berubah (return 0 jadi
        # return -0) dulu satu-satunya baris terlacak, jadi
        # penahannya lepas walau batasnya tidak disentuh.
        self._kode(lambda isi: isi + (
            "\n\ndef batas(x):\n    if (\n        x < 0\n    ):\n"
            "        return 0\n    return x\n"))
        r, _, s = self.loop(
            dua_ronde(
                satu_mentah("Pemblokir", "x < 0",
                            "x < 0\n+    ):\n+        return 0",
                            "batas salah", "K-CODE-01"),
                MINOR_KURANG),
            'p = Path("kode.py")\n'
            'p.write_text(p.read_text().replace(\n'
            '    "        return 0\\n", "        return -0\\n"))\n',
            "--maks-ronde", "1")
        turun = self.assertDitahan(r, s)
        tersisa = turun["kejadian"][0]["baris_penahan_tersisa"]
        self.assertEqual([x["baris"] for x in tersisa],
                         ["+        x < 0"])
        self.assertEqual(tersisa[0]["kutipan_baris"], "x < 0")

    def test_potongan_berprefiks_minus_tetap_ditahan(self):
        # "- 1" dulu kehilangan minusnya sebagai prefiks diff semu
        # lalu jatuh ke kasus potongan pendek. Penulis cuma
        # menambah parameter fungsi tetangganya.
        self._kode(lambda isi: isi.replace("return a - b\n",
                                           "return a - b - 1\n")
                   + "\n\ndef halo():\n    return 'halo'\n")
        r, _, s = self.loop(
            dua_ronde(
                satu_mentah("Pemblokir", "def halo",
                            "- 1\n+\n+\n+def halo():",
                            "meleset satu", "K-CODE-01"),
                MINOR_KURANG),
            'p = Path("kode.py")\n'
            'p.write_text(p.read_text().replace(\n'
            '    "def halo():", "def halo(sapaan=\'halo\'):"))\n',
            "--maks-ronde", "1")
        turun = self.assertDitahan(r, s)
        tersisa = turun["kejadian"][0]["baris_penahan_tersisa"]
        self.assertEqual([x["baris"] for x in tersisa],
                         ["+    return a - b - 1"])
        self.assertEqual(tersisa[0]["kutipan_baris"], "- 1")

    def test_potongan_komentar_tetap_ditahan(self):
        # Bentuk kode "# selalu positif" kosong dan bentuk penuhnya
        # tidak sama dengan baris mana pun, jadi Dokumen ini dulu
        # lepas sesudah penulis menambah tes.
        self._kode(lambda isi: isi.replace(
            "return a - b\n", "return a - b  # selalu positif\n"))
        r, _, s = self.loop(
            dua_ronde(
                'satu("Dokumen", "# selalu positif", "klaim salah", '
                '"K-DOC-01")\n',
                MINOR_KURANG),
            self.PERBAIKI_TES, "--maks-ronde", "1")
        turun = self.assertDitahan(r, s)
        self.assertEqual(
            turun["baris_penahan_dilacak"][0]["baris"],
            "+    return a - b  # selalu positif")

    def test_potongan_judul_markdown_tetap_ditahan(self):
        # Sisi diff bentuk kodenya kosong, sisi penahan tidak.
        (self.repo / "README.md").write_text(
            "# kurang(a, b) menjumlahkan\n\nFungsi selisih.\n",
            encoding="utf-8")
        self.head = self.commit("readme yang salah judul")
        r, _, s = self.loop(
            dua_ronde(
                'satu("Dokumen", "kurang(a, b) menjumlahkan", '
                '"judul salah", "K-DOC-01")\n',
                MINOR_KURANG),
            self.PERBAIKI_TES, "--maks-ronde", "1")
        turun = self.assertDitahan(r, s)
        self.assertEqual(
            turun["baris_penahan_dilacak"][0]["baris"],
            "+# kurang(a, b) menjumlahkan")

    def test_kutipan_ambigu_menahan_tanpa_syarat(self):
        # Potongan yang ada di dua baris berbeda membuat temuan
        # BERBUKTI-KUTIPAN. Alat tidak tahu baris mana yang
        # ditunjuk, dan tidak menebak: ragu menahan.
        self._kode(lambda isi: isi + (
            "\n\ndef f(x):\n    return x - 1  # ragu sekali\n\n\n"
            "def g(x):\n    return x - 2  # ragu sekali\n"))
        r, _, s = self.loop(
            dua_ronde(
                'satu("Pemblokir", "# ragu sekali", "cacat", '
                '"K-CODE-01")\n',
                MINOR_KURANG),
            self.PERBAIKI_TES, "--maks-ronde", "1")
        turun = self.assertDitahan(r, s)
        dilacak = turun["baris_penahan_dilacak"]
        self.assertEqual(len(dilacak), 1, dilacak)
        self.assertFalse(dilacak[0]["teresolusi"])
        self.assertIn("ambigu", dilacak[0]["sebab_ragu"])

    def test_kunci_lama_menahan_walau_baris_utuhnya_hilang(self):
        # Regresi yang ditutup syarat tambahan 2e01407: baris di
        # sekitar potongan berubah sampai baris utuh lamanya
        # hilang, tetapi Minor ini memakai kriteria dan kutipan
        # yang persis sama dengan Pemblokirnya. Label yang turun
        # pada bukti yang sama tetap keraguan.
        self._kode(lambda isi: isi.replace("return a - b\n",
                                           "return a - b - 1\n"))
        r, _, s = self.loop(
            dua_ronde(
                'satu("Pemblokir", "return a - b", "meleset", '
                '"K-CODE-01")\n',
                'satu("Minor", "return a - b", "catatan", '
                '"K-CODE-01")\n'),
            'p = Path("kode.py")\n'
            'p.write_text(p.read_text().replace("a - b - 1", '
            '"a - b + 0"))\n',
            "--maks-ronde", "1")
        turun = self.assertDitahan(r, s)
        kejadian = turun["kejadian"][0]
        self.assertEqual(kejadian["baris_penahan_tersisa"], [])
        self.assertEqual(len(kejadian["kunci_lama_cocok"]), 1)
        self.assertEqual(kejadian["kunci_lama_cocok"][0]["kutipan"],
                         ["return a - b"])

    def test_nihil_keluar_nol_tetapi_berperingatan(self):
        # M-4: nihil sesudah bukti di diff jalan keluar sah dan
        # kode keluarnya tidak berubah, tetapi baris yang tidak
        # berubah itu tidak boleh lolos tanpa tanda.
        r, _, s = self.loop(
            dua_ronde(
                'satu("Pemblokir", "+    return a - b", "cacat", '
                '"K-CODE-01")\n',
                "nihil()\n"),
            self.PERBAIKI_TES, "--maks-ronde", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["keputusan"], "BERSIH-MEKANIS")
        self.assertIn("PERINGATAN PENAHAN LAMA", r.stdout)
        self.assertIn("masih ada di diff", r.stdout)
        self.assertIn("+    return a - b", r.stdout)
        peringatan = s["peringatan_penahan_lama"]
        self.assertTrue(peringatan["diperiksa"])
        self.assertEqual(
            [x["baris"] for x in peringatan["masih_di_diff"]],
            ["+    return a - b"])
        self.assertEqual(peringatan["sudah_hilang"], [])

    def test_perbaikan_sungguhan_lolos_dengan_jejak_penurunan(self):
        # Kontrol sahnya, sekaligus sinyal lama yang kembali:
        # baris cacatnya pergi, kriteria yang sama kembali sebagai
        # Minor, jadi terjadi=True walau ditahan=False, dan kode
        # 0-nya menyebut baris yang baru hilang itu.
        self._kode(lambda isi: isi.replace("return a - b\n",
                                           "return a - b - 1\n"))
        r, _, s = self.loop(
            dua_ronde(
                'satu("Pemblokir", "+    return a - b - 1", '
                '"meleset satu", "K-CODE-01")\n',
                'satu("Minor", "+    return a - b", "catatan sisa", '
                '"K-CODE-01")\n'),
            'p = Path("kode.py")\n'
            'p.write_text(p.read_text().replace("a - b - 1", '
            '"a - b"))\n',
            "--maks-ronde", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["keputusan"], "LULUS-DENGAN-CATATAN-MINOR")
        turun = s["pemblokir_turun_ke_minor"]
        self.assertEqual((turun["terjadi"], turun["ditahan"],
                          turun["kriteria_turun"]),
                         (True, False, ["K-CODE-01"]))
        self.assertEqual([x["ronde"] for x in turun["dilepas"]], [1])
        self.assertIn("PERINGATAN PENAHAN LAMA", r.stdout)
        self.assertIn("baru hilang dari diff", r.stdout)
        peringatan = s["peringatan_penahan_lama"]
        self.assertEqual(
            [x["baris"] for x in peringatan["sudah_hilang"]],
            ["+    return a - b - 1"])
        self.assertEqual(peringatan["masih_di_diff"], [])


DIFF = (
    "diff --git a/kode.py b/kode.py\n"
    "--- a/kode.py\n"
    "+++ b/kode.py\n"
    "@@ -1,2 +1,10 @@\n"
    "+def batas(x):\n"
    "+    if (\n"
    "+        x < 0\n"
    "+    ):\n"
    "+        return 0\n"
    "+    return a + b + 1  # selalu positif\n"
    "+    return x - 1  # ragu sekali\n"
    "+    return x - 2  # ragu sekali\n"
    "+# kurang(a, b) menjumlahkan\n")


def _penahan(c):
    penuh, kode = judge._normalisasi_baris_diff(c["baris"])
    return {**c, "_penuh": penuh, "_kode": kode}


class TestResolusiPotongan(unittest.TestCase):
    def resolusi(self, kutipan, diff=DIFF):
        return judge._baris_penahan_teresolusi(kutipan, diff)

    def test_potongan_telanjang_jadi_baris_utuh(self):
        for kutipan, baris in (
                ("x < 0", "+        x < 0"),
                ("+ 1", "+    return a + b + 1  # selalu positif"),
                (" - 1", "+    return x - 1  # ragu sekali"),
                ("# selalu positif",
                 "+    return a + b + 1  # selalu positif"),
                ("kurang(a, b) menjumlahkan",
                 "+# kurang(a, b) menjumlahkan")):
            with self.subTest(kutipan=kutipan):
                hasil = self.resolusi([kutipan])
                self.assertEqual([(x["baris"], x["teresolusi"])
                                  for x in hasil], [(baris, True)])
        # Prefiks minus di diff yang potongannya memang tunggal.
        hasil = self.resolusi(["- 1"], "+    return a - b - 1\n")
        self.assertEqual(hasil[0]["baris"], "+    return a - b - 1")

    def test_kutipan_utuh_yang_unik_menentukan_barisnya(self):
        # "# ragu sekali" sendiri ambigu, tetapi kutipan
        # multi-baris yang unik tahu persis baris mana yang
        # ditunjuk, jadi resolusinya tidak ikut mengambang.
        hasil = self.resolusi(
            ["# ragu sekali\n+    return x - 2  # ragu sekali"])
        self.assertEqual([x["baris"] for x in hasil],
                         ["+    return x - 1  # ragu sekali",
                          "+    return x - 2  # ragu sekali"])

    def test_jahitan_blok_jatuh_ke_resolusi_per_baris(self):
        # Kepala berkas diulang per hunk di blok bukti, jadi
        # kutipan yang menyeberangi jahitan itu tidak ada verbatim
        # di diff mentah. Barisnya tetap teresolusi satu per satu.
        hasil = self.resolusi(
            ["diff --git a/kode.py b/kode.py\n"
             "@@ -1,2 +1,10 @@\n+        return 0"])
        self.assertEqual([(x["baris"], x["teresolusi"]) for x in hasil],
                         [("+        return 0", True)])

    def test_ambigu_dan_di_luar_diff_menahan_tanpa_syarat(self):
        for kutipan, sebab in (("# ragu sekali", "ambigu"),
                               ("baris dari berkas lain", "di luar diff")):
            with self.subTest(kutipan=kutipan):
                hasil = self.resolusi([kutipan])
                self.assertEqual(len(hasil), 1)
                self.assertFalse(hasil[0]["teresolusi"])
                self.assertIn(sebab, hasil[0]["sebab_ragu"])
                # Tanpa syarat berarti diff apa pun, termasuk diff
                # yang tidak memuat apa-apa dari penahan itu.
                self.assertEqual(
                    len(judge._penahan_masih_di_diff(
                        [_penahan(hasil[0])], "+x = 1\n")), 1)

    def test_baris_utuh_yang_tidak_berubah_selalu_cocok(self):
        for kutipan in ("x < 0", "# selalu positif",
                        "kurang(a, b) menjumlahkan"):
            with self.subTest(kutipan=kutipan):
                penahan = [_penahan(x) for x in self.resolusi([kutipan])]
                self.assertTrue(judge._penahan_masih_di_diff(penahan,
                                                             DIFF))

    def test_salah_tebak_pemindai_komentar_dua_arah(self):
        # Batas yang diakui, dikunci supaya klaimnya tidak naik
        # lagi jadi "arahnya selalu menahan". Sisipan // melepas
        # penahan yang perilakunya identik, sementara // Python
        # yang terpotong menahan baris lain yang tidak ada
        # hubungannya.
        def masih(lama, diff):
            penuh, kode = judge._normalisasi_baris_diff(lama)
            return bool(judge._penahan_masih_di_diff(
                [{"_penuh": penuh, "_kode": kode, "baris": lama}], diff))
        self.assertFalse(masih("+    return a - b",
                               "+    return 0 // 1 or a - b\n"))
        self.assertTrue(masih("+    return a // b",
                              "+    return a + c\n"))
        # Ekor pada baris yang sama dan baris terhapus yang
        # kembali sebagai konteks: harga ketersediaan yang disebut
        # README, dibuktikan bentuknya di sini.
        self.assertTrue(masih("+    return a - b",
                              "+    return a - b if y else 0\n"))
        self.assertTrue(masih("-    return a - b",
                              "     return a - b\n"))


for _nama in [n for n in dir(test_cek_loop.Loop) if n.startswith("test_")]:
    if _nama not in vars(TestPotonganDiLoop):
        setattr(TestPotonganDiLoop, _nama, None)
del _nama


if __name__ == "__main__":
    unittest.main()
