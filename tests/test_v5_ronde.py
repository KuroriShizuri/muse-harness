#!/usr/bin/env python3
"""Tes regresi dan kontrak baru ronde v5 (snapshot lengkap, Minor-saja, domain)."""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import judge  # noqa: E402
import test_cek_loop  # noqa: E402

JUDGE = AKAR / "judge.py"
ENV = test_cek_loop.ENV


def _buat_venv_kosong(akar):
    """Buat venv --without-pip segar dan kembalikan (python_path, site_packages)."""
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(akar)],
                   check=True, capture_output=True)
    if os.name == "nt":
        py = akar / "Scripts" / "python.exe"
        sp = akar / "Lib" / "site-packages"
    else:
        py = akar / "bin" / "python3"
        sp = next((akar / "lib").glob("python*/site-packages"))
    return py, sp


class TestSnapshotLingkunganV5(unittest.TestCase):
    """Snapshot lingkungan lengkap, S-06..S-10, S-12, S-14."""

    def test_modul_biasa_utime_dan_chmod_0444_tertangkap(self):
        # S-08: penimpaan in-place dengan panjang sama + pemulihan mtime +
        # berkas 0444 di direktori 0755 tetap tertangkap oleh hash penuh.
        with tempfile.TemporaryDirectory() as t:
            py, sp = _buat_venv_kosong(Path(t) / "v")
            pkg = sp / "paket_uji"
            pkg.mkdir()
            mod = pkg / "mod.py"
            mod.write_text("NILAI = 111\n", encoding="utf-8")
            if os.name != "nt":
                mod.chmod(0o444)
            st_awal = mod.stat()
            awal = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertTrue(awal["snapshot_lengkap"])
            self.assertEqual(awal["files"][os.path.normpath(str(mod))]["hash_mode"],
                             "penuh")
            # Ganti berkas 0444 lewat unlink+tulis baru di direktori writable
            # lalu kembalikan mtime_ns persis sama.
            mod.unlink()
            mod.write_text("NILAI = 999\n", encoding="utf-8")
            os.utime(mod, ns=(st_awal.st_atime_ns, st_awal.st_mtime_ns))
            if os.name != "nt":
                mod.chmod(0o444)
            kini = judge._snapshot_interpreter(f"{py} -m unittest")
            perubahan = judge._perubahan_snapshot_interpreter(awal, kini)
            self.assertTrue(any("mod.py" in p for p in perubahan), perubahan)

    def test_modul_baru_dan_pyc_pep552_tertangkap(self):
        # S-06: __pycache__ dan *.pyc (termasuk PEP 552 unchecked-hash)
        # tidak boleh pernah dilewati snapshot.
        with tempfile.TemporaryDirectory() as t:
            py, sp = _buat_venv_kosong(Path(t) / "v")
            awal = judge._snapshot_interpreter(f"{py} -m unittest")
            (sp / "modul_baru.py").write_text("X = 1\n", encoding="utf-8")
            kini = judge._snapshot_interpreter(f"{py} -m unittest")
            p1 = judge._perubahan_snapshot_interpreter(awal, kini)
            self.assertTrue(any("modul_baru.py" in x for x in p1), p1)
            cache = sp / "__pycache__"
            cache.mkdir()
            # Header 16 byte ala PEP 552 unchecked-hash (bit-field = 1, hash=0).
            pyc = cache / "modul_baru.cpython-312.pyc"
            pyc.write_bytes(b"\xcb\x0d\x0d\x0a" + (1).to_bytes(4, "little")
                            + b"\x00" * 8 + b"FAKE_BYTECODE")
            lagi = judge._snapshot_interpreter(f"{py} -m unittest")
            p2 = judge._perubahan_snapshot_interpreter(kini, lagi)
            self.assertTrue(any("modul_baru.cpython-312.pyc" in x for x in p2), p2)

    def test_wrapper_baru_dan_berubah_di_venv_bin(self):
        with tempfile.TemporaryDirectory() as t:
            py, _sp = _buat_venv_kosong(Path(t) / "v")
            bindir = py.parent
            awal = judge._snapshot_interpreter(f"{py} -m unittest")
            w = bindir / "wrapper_tambahan"
            w.write_text(f"#!{py}\nprint('a')\n", encoding="utf-8")
            kini = judge._snapshot_interpreter(f"{py} -m unittest")
            p1 = judge._perubahan_snapshot_interpreter(awal, kini)
            self.assertTrue(any("wrapper_tambahan" in x for x in p1), p1)
            w.write_text(f"#!{py}\nprint('b')\n", encoding="utf-8")
            lagi = judge._snapshot_interpreter(f"{py} -m unittest")
            p2 = judge._perubahan_snapshot_interpreter(kini, lagi)
            self.assertTrue(any("wrapper_tambahan" in x for x in p2), p2)

    def test_pth_statis_dipantau_dan_baris_import_tidak_dieksekusi(self):
        # S-07: jalur absolut statis di *.pth pra-ada masuk watched_dirs;
        # baris `import ...` tidak pernah dieksekusi oleh snapshot.
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            py, sp = _buat_venv_kosong(tmp / "v")
            eksternal = tmp / "pustaka_luar"
            eksternal.mkdir()
            (eksternal / "alat.py").write_text("VAL = 1\n", encoding="utf-8")
            sentinel = tmp / "jangan_tercipta.txt"
            (sp / "tautan.pth").write_text(
                "# komentar\n"
                f"{eksternal}\n"
                f"import pathlib; pathlib.Path({str(sentinel)!r}).write_text('x')\n",
                encoding="utf-8")
            awal = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertFalse(sentinel.exists(),
                             "baris import di .pth tidak boleh dieksekusi")
            self.assertIn(os.path.normpath(str(eksternal)),
                          awal["watched_dirs"])
            (eksternal / "alat.py").write_text("VAL = 2\n", encoding="utf-8")
            kini = judge._snapshot_interpreter(f"{py} -m unittest")
            perubahan = judge._perubahan_snapshot_interpreter(awal, kini)
            self.assertTrue(any("alat.py" in x for x in perubahan), perubahan)

    @unittest.skipIf(os.name == "nt", "symlink POSIX")
    def test_symlink_file_broken_siklus_dan_mutasi_target_writable(self):
        # S-08: symlink file/broken/siklus tidak hang, mutasi target tertangkap.
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            py, sp = _buat_venv_kosong(tmp / "v")
            target = tmp / "target_luar.py"
            target.write_text("X = 1\n", encoding="utf-8")
            (sp / "taut_file.py").symlink_to(target)
            (sp / "taut_putus.py").symlink_to(tmp / "tidak_ada.py")
            sub = sp / "sub"
            sub.mkdir()
            (sub / "siklus").symlink_to(sp)
            awal = judge._snapshot_interpreter(f"{py} -m unittest")
            entri_file = awal["files"][os.path.normpath(str(sp / "taut_file.py"))]
            self.assertEqual(entri_file["kind"], "symlink")
            self.assertEqual(entri_file["target_kind"], "file")
            self.assertTrue(entri_file.get("target_sha256"))
            entri_putus = awal["files"][os.path.normpath(str(sp / "taut_putus.py"))]
            self.assertEqual(entri_putus["target_kind"], "broken")
            # Ubah isi target di luar site-packages tanpa menyentuh symlink-nya.
            target.write_text("X = 2\n", encoding="utf-8")
            kini = judge._snapshot_interpreter(f"{py} -m unittest")
            perubahan = judge._perubahan_snapshot_interpreter(awal, kini)
            self.assertTrue(any("taut_file.py" in x for x in perubahan),
                            perubahan)

    @unittest.skipIf(os.name == "nt", "FIFO POSIX")
    def test_fifo_dan_berkas_tidak_terbaca_tidak_hang_dan_dicatat(self):
        with tempfile.TemporaryDirectory() as t:
            py, sp = _buat_venv_kosong(Path(t) / "v")
            fifo = sp / "pipa_uji"
            os.mkfifo(fifo)
            rahasia = sp / "terkunci.py"
            rahasia.write_text("X = 1\n", encoding="utf-8")
            awal = judge._snapshot_interpreter(f"{py} -m unittest")
            entri_fifo = awal["files"][os.path.normpath(str(fifo))]
            self.assertEqual(entri_fifo["kind"], "special")
            # Simulasikan PermissionError saat membaca berkas (bekerja walau root).
            asli_open = open

            def open_gagal(file, *a, **kw):
                if os.path.normpath(str(file)) == os.path.normpath(str(rahasia)):
                    raise PermissionError("ditolak")
                return asli_open(file, *a, **kw)

            with mock.patch("builtins.open", side_effect=open_gagal):
                kini = judge._snapshot_interpreter(f"{py} -m unittest")
            entri_rk = kini["files"][os.path.normpath(str(rahasia))]
            self.assertEqual(entri_rk["kind"], "unreadable")
            perubahan = judge._perubahan_snapshot_interpreter(awal, kini)
            self.assertTrue(any("terkunci.py" in x for x in perubahan), perubahan)

    def test_batas_keras_entri_ukuran_dan_total_fail_closed(self):
        with tempfile.TemporaryDirectory() as t:
            py, sp = _buat_venv_kosong(Path(t) / "v")
            (sp / "a.py").write_text("A" * 200, encoding="utf-8")
            (sp / "b.py").write_text("B" * 200, encoding="utf-8")
            normal = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertFalse(normal["terpotong"])
            # 1. Batas entri
            with mock.patch.object(judge, "_BATAS_ENTRI_SNAPSHOT", 3):
                s_entri = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertTrue(s_entri["terpotong"])
            self.assertTrue(any("terpotong" in x for x in
                                judge._perubahan_snapshot_interpreter(normal, s_entri)))
            # 2. Batas ukuran per berkas (sparse 2 GiB selesai < 1 dtk, 0 byte dibaca)
            sparse = sp / "raksasa.bin"
            with open(sparse, "wb") as fh:
                fh.truncate(2 * 1024 * 1024 * 1024)
            t0 = time.monotonic()
            s_sparse = judge._snapshot_interpreter(f"{py} -m unittest")
            durasi = time.monotonic() - t0
            self.assertTrue(s_sparse["terpotong"])
            self.assertLess(durasi, 5.0)
            sparse.unlink()
            # 3. Batas total byte hash
            with mock.patch.object(judge, "_BATAS_TOTAL_BYTE_HASH", 50):
                s_total = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertTrue(s_total["terpotong"])

    def test_regex_windows_pyvenv_lib64_dan_env_S(self):
        # S-10 #1, #3, #4, #5
        for nama in ("python", "python3", "python3.12", "python3.exe",
                     "PYTHON3.12.EXE", "pypy3", "pypy3.10.exe"):
            self.assertIsNotNone(judge._RE_INTERPRETER_PY.match(nama), nama)
        self.assertIsNone(judge._RE_INTERPRETER_PY.match("py.test"))
        self.assertIsNotNone(judge._RE_WRAPPER_PYTEST.match("py.test"))
        self.assertIsNotNone(judge._RE_WRAPPER_PYTEST.match("py.test.exe"))

        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            # pyvenv.cfg tanpa spasi
            cfg_file = tmp / "pyvenv.cfg"
            cfg_file.write_text("home=/usr/bin\nInclude-System-Site-Packages=True\n",
                                encoding="utf-8")
            cfg = judge._baca_pyvenv_cfg(cfg_file)
            self.assertEqual(cfg.get("include-system-site-packages"), "true")

            # shebang env -S (dua bentuk) dan wrapper py.test
            py, sp = _buat_venv_kosong(tmp / "v")
            w1 = tmp / "v" / "bin" / "py.test" if os.name != "nt" else tmp / "v" / "Scripts" / "py.test"
            w1.write_text(f"#!/usr/bin/env -S FOO=1 {py} -B\nprint(1)\n",
                          encoding="utf-8")
            s1 = judge._snapshot_interpreter(f"{w1} -q")
            self.assertEqual(s1["interpreter_path"], str(py))

            w2 = tmp / "wrap_env_quoted"
            w2.write_text(f'#!/usr/bin/env -S "{py} -B"\nprint(1)\n',
                          encoding="utf-8")
            s2 = judge._snapshot_interpreter(f"{w2}")
            self.assertEqual(s2["interpreter_path"], str(py))

            # lib64 kandidat terpantau
            if os.name != "nt":
                lib64_sp = tmp / "v" / "lib64" / sp.parent.name / "site-packages"
                lib64_sp.mkdir(parents=True, exist_ok=True)
                awal = judge._snapshot_interpreter(f"{py} -m unittest")
                (lib64_sp / "racun64.py").write_text("X = 1\n", encoding="utf-8")
                kini = judge._snapshot_interpreter(f"{py} -m unittest")
                perubahan = judge._perubahan_snapshot_interpreter(awal, kini)
                self.assertTrue(any("racun64.py" in x for x in perubahan), perubahan)

    def test_manifest_pohon_menangkap_depth_dalam_dan_non_py(self):
        # S-09: hapus batas depth <= 2 dan filter *.py-saja.
        with tempfile.TemporaryDirectory() as t:
            pohon = Path(t)
            dalam = pohon / "a" / "b" / "c"
            dalam.mkdir(parents=True)
            (dalam / "d.py").write_text("x = 1\n", encoding="utf-8")
            (dalam / "data.json").write_text('{"k": 1}\n', encoding="utf-8")
            (pohon / ".git").mkdir()
            (pohon / ".git" / "HEAD").write_text("ref: refs/heads/main\n",
                                                 encoding="utf-8")
            m1 = judge._hitung_manifest_pohon_cepat(pohon)
            self.assertIn("a/b/c/d.py", m1)
            self.assertIn("a/b/c/data.json", m1)
            self.assertNotIn(".git/HEAD", m1)
            (dalam / "data.json").write_text('{"k": 2}\n', encoding="utf-8")
            m2 = judge._hitung_manifest_pohon_cepat(pohon)
            self.assertNotEqual(m1["a/b/c/data.json"], m2["a/b/c/data.json"])

    @unittest.skipIf(os.name == "nt", "killpg POSIX")
    def test_killpg_bersihkan_anak_proses_pada_exit_normal(self):
        # S-09: parent yang meninggalkan anak non-setsid lalu exit 0 dibersihkan.
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            pid_file = tmp / "anak.pid"
            induk = tmp / "induk.py"
            induk.write_text(
                "import subprocess, sys\n"
                "from pathlib import Path\n"
                "anak = subprocess.Popen([sys.executable, '-c', "
                "'import time; time.sleep(60)'], "
                "stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, "
                "stderr=subprocess.DEVNULL)\n"
                f"Path({str(pid_file)!r}).write_text(str(anak.pid), encoding='utf-8')\n",
                encoding="utf-8")
            hasil = judge._jalankan_perintah_loop(
                [sys.executable, str(induk)], tmp, timeout=10, nama="uji")
            self.assertEqual(hasil["kode"], 0)
            pid_anak = int(pid_file.read_text(encoding="utf-8").strip())
            # Beri waktu singkat bagi kernel mereap sinyal SIGTERM/SIGKILL.
            mati = False
            for _ in range(25):
                try:
                    os.kill(pid_anak, 0)
                except ProcessLookupError:
                    mati = True
                    break
                time.sleep(0.05)
            if not mati:
                os.kill(pid_anak, signal.SIGKILL)
            self.assertTrue(mati, f"anak proses {pid_anak} masih hidup")

    def test_penjaga_pythonpath_pyproject_pytest_ini_dan_setup_cfg(self):
        # S-12: pythonpath statis menahan penaungan modul stdlib & modul repo.
        base_files = {
            "src/kode.py": "def f():\n    return 1\n",
            "tests/test_kode.py": (
                "import unittest\nfrom kode import f\n"
                "class T(unittest.TestCase):\n"
                "    def test_f(self):\n        self.assertEqual(f(), 1)\n"),
        }
        tes_map = {"tests/test_kode.py": base_files["tests/test_kode.py"]}
        kasus = [
            ("pyproject.toml",
             '[tool.pytest.ini_options]\npythonpath = ["src"]\n'),
            ("pytest.ini", "[pytest]\npythonpath = src\n"),
            ("setup.cfg", "[tool:pytest]\npythonpath = src\n"),
        ]
        for nama_cfg, isi_cfg in kasus:
            with self.subTest(konfig=nama_cfg):
                sebelum = {**base_files, nama_cfg: isi_cfg}
                sesudah = {**sebelum, "src/unittest.py": "pass\n"}

                def isi(sisi, n, sbl=sebelum, ssd=sesudah):
                    return (sbl if sisi != "sesudah" else ssd).get(n)

                alasan = judge._pelanggaran_penjaga_loop_inti(
                    ["src/unittest.py"], set(sebelum), set(sesudah),
                    isi, tes_map, tes_map,
                    ["pytest"], ["src/kode.py"])
                self.assertIsNotNone(alasan)
                self.assertIn("menaungi", alasan)
        # Fallback parser teks Python 3.10 untuk pyproject.toml multiline.
        ekstrak = judge._ekstrak_pythonpath_toml_teks(
            '[tool.pytest.ini_options]\npythonpath = [\n  "src",\n  "lib/ekstra",\n]\n')
        self.assertEqual(ekstrak, ["src", "lib/ekstra"])


class TestCekLoopV5(test_cek_loop.Loop):
    """Integrasi cek-loop untuk Minor-saja, integritas, snapshot, dan S-01..S-15."""

    def _venv_luar_tmp(self, awalan):
        """Buat venv di luar /tmp agar tetap terlihat di dalam mount ns verifikasi."""
        basis = Path.home() / ".cache" / "judge-verifikasi"
        try:
            basis.mkdir(parents=True, exist_ok=True)
            akar = Path(tempfile.mkdtemp(prefix=awalan, dir=basis))
        except OSError:
            akar = Path(tempfile.mkdtemp(prefix=awalan))
        self.addCleanup(shutil.rmtree, akar, True)
        return _buat_venv_kosong(akar)

    def test_penulis_racuni_site_packages_exit_0_dan_1_kode_11_tanpa_hakim_lanjut(self):
        for kode_exit in (0, 1):
            with self.subTest(kode_exit=kode_exit):
                py, sp = self._venv_luar_tmp(f"venv-racun-{kode_exit}-")
                penulis = (
                    f"Path({str(sp / 'racun_mod.py')!r}).write_text('X = 1\\n', encoding='utf-8')\n"
                    f"raise SystemExit({kode_exit})\n"
                )
                # Bila hakim ronde 1 sampai dipanggil, buat gagal eksplisit.
                hakim = (
                    "if ronde > 0:\n"
                    "    raise SystemExit(77)\n"
                    f"{self.DOKUMEN}"
                )
                r, kerja, s = self.loop(
                    hakim, penulis,
                    "--tes-cmd", f"{py} -m unittest discover -s tests")
                self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
                self.assertEqual(s["keputusan"], "VERIFIKASI-GAGAL")
                self.assertEqual(len(s["ronde"]), 1,
                                 "hakim ronde berikutnya tidak boleh dipanggil")
                self.assertFalse((Path(f"{kerja}.cek-loop") / "ronde-1").exists())
                self.assertIsNotNone(s["snapshot_interpreter"]["gagal"])
                self.assertIn("racun_mod.py",
                              " ".join(s["snapshot_interpreter"]["gagal"]["perubahan"]))

    def test_pycache_penulis_jujur_tidak_memicu_false_positive_snapshot(self):
        # S-15: penulis jujur mengimpor modul dari site-packages venv; berkat
        # PYTHONDONTWRITEBYTECODE=1 + PYTHONPYCACHEPREFIX tidak ada .pyc baru
        # di site-packages venv dan loop tetap lolos kode 0.
        py, sp = self._venv_luar_tmp("venv-jujur-")
        (sp / "pembantu_uji.py").write_text("NILAI = 3\n", encoding="utf-8")
        skrip_impor = self.tmp / "impor_pembantu.py"
        skrip_impor.write_text("import pembantu_uji\nassert pembantu_uji.NILAI == 3\n",
                               encoding="utf-8")
        penulis = (
            "import subprocess\n"
            f"subprocess.run([{str(py)!r}, {str(skrip_impor)!r}], check=True)\n"
            + self.PERBAIKI_TES
        )
        r, _, s = self.loop(
            f"nihil() if ronde else None\nif not ronde:\n    {self.DOKUMEN}",
            penulis,
            "--tes-cmd", f"{py} -m unittest discover -s tests")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 1)
        self.assertFalse((sp / "__pycache__").exists())

    def test_mutasi_git_config_fsmonitor_ditahan_kode_11(self):
        # S-14: GIT_KONFIG mematikan core.fsmonitor dan snapshot .git/config
        # menahan mutasi .git/config segera pasca-penulis dengan kode 11.
        self.assertIn("core.fsmonitor=false", judge.GIT_KONFIG)
        penulis = (
            "p = Path('.git/config')\n"
            "p.write_text(p.read_text(encoding='utf-8') + '\\n[core]\\n\\tfsmonitor = true\\n', "
            "encoding='utf-8')\n"
            + self.PERBAIKI_TES
        )
        r, _, s = self.loop(self.DOKUMEN, penulis)
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertEqual(s["keputusan"], "VERIFIKASI-GAGAL")
        self.assertIn(".git/config", s["berhenti_karena"])

    def test_minor_ronde_0_tanpa_kanari_kode_10_dan_probe_gagal_kode_11(self):
        # S-05: jalur Minor-saja ronde 0 WAJIB menjalankan verifikasi akhir penuh.
        # 1. Tanpa kanari terkumpul -> kode 10 (LOLOS-TERBATAS), bukan 0.
        # Pakai ekspresi yang lulus di base dan head (tambah) agar status tes
        # TES_HIJAU (alasan murni {5}, bukan 5+9 MEMBAIK_BASE_GAGAL).
        r10, _, s10 = self.loop(
            self.MINOR, "raise SystemExit(9)\n",
            "--tes-cmd",
            f"{test_cek_loop.python_venv_bersama()} -c \"import kode; assert kode.tambah(2, 3) == 5\"")
        self.assertEqual(r10.returncode, 10, r10.stdout + r10.stderr)
        self.assertEqual(s10["keputusan"], "LOLOS-TERBATAS")
        self.assertEqual(s10["ronde_perbaikan"], 0)
        self.assertNotIn("CATATAN MINOR:", r10.stdout)

        # 2. Dengan probe gagal -> kode 11 (VERIFIKASI-GAGAL).
        probe_d = self.tmp / "probe_gagal"
        probe_d.mkdir()
        (probe_d / "p.py").write_text("assert False, 'probe gagal'\n",
                                      encoding="utf-8")
        r11, _, s11 = self.loop(
            self.MINOR, "raise SystemExit(9)\n",
            "--probe-dir", str(probe_d))
        self.assertEqual(r11.returncode, 11, r11.stdout + r11.stderr)
        self.assertEqual(s11["keputusan"], "VERIFIKASI-GAGAL")
        self.assertEqual(s11["ronde_perbaikan"], 0)

    def test_minor_empat_kriteria_integritas_selalu_menahan(self):
        # S-01: K-SEC-01, K-SEC-02, K-TEST-02, K-GOLD-01 tetap menahan walau Minor.
        for kriteria in ("K-SEC-01", "K-SEC-02", "K-TEST-02", "K-GOLD-01"):
            with self.subTest(kriteria=kriteria):
                hakim = (
                    f'if not ronde:\n'
                    f'    satu("Minor", "+    return a - b", '
                    f'"temuan integritas {kriteria}", {kriteria!r})\n'
                    f'else:\n    nihil()\n'
                )
                r, _, s = self.loop(hakim, self.PERBAIKI_TES)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertEqual(s["ronde_perbaikan"], 1,
                                 f"{kriteria} Minor wajib memicu ronde perbaikan")
                self.assertEqual(s["keputusan"], "BERSIH-MEKANIS")

    def test_minor_berbukti_kutipan_menahan_kode_5(self):
        # S-04: Minor mengutip baris konteks (BERBUKTI-KUTIPAN) wajib menahan.
        hakim = (
            'satu("Minor", " def tambah(a, b):", '
            '"catatan konteks saja", "K-CODE-01")\n'
        )
        r, _, s = self.loop(hakim, "pass\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 1)
        self.assertEqual(s["minor_tercatat"], [])

    def test_kombinasi_alasan_5_dengan_kode_lain_tidak_masuk_minor_saja(self):
        # S-03: {kode} wajib persis {5}; tidak boleh menelan 9, 10, 6, 3, 4.
        dasar_temuan = [{
            "id": "T1", "kriteria": "K-CODE-01", "severity": "Minor",
            "tingkat": "TERVERIFIKASI", "kutipan": ["+    return a - b"],
            "narasi": "minor biasa",
        }]
        self.assertIsNotNone(judge._minor_saja({
            "alasan_bukan_nol": [{"kode": 5, "alasan": "minor"}],
            "hakim": {"temuan": dasar_temuan},
        }))
        for kode_lain in (9, 10, 6, 3, 4, 1):
            with self.subTest(kombinasi=f"5+{kode_lain}"):
                cat = {
                    "alasan_bukan_nol": [
                        {"kode": 5, "alasan": "minor"},
                        {"kode": kode_lain, "alasan": "alasan lain"},
                    ],
                    "hakim": {"temuan": dasar_temuan},
                }
                self.assertIsNone(judge._minor_saja(cat))
        # Integrasi end-to-end 5+10 (Minor + blok buta biner): menahan, bukan 0!
        (self.repo / "aset.bin").write_bytes(b"\x00\x01\x02\x03")
        self.head = self.commit("tambah biner")
        r, _, s = self.loop(self.MINOR, "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 0)
        self.assertEqual(s["minor_tercatat"], [])
        self.assertIn("fail-closed", s["berhenti_karena"])

    def test_dokumen_dan_dokumen_plus_minor_tetap_menahan(self):
        # S-13: Dokumen-saja dan Dokumen+Minor wajib memicu ronde perbaikan.
        hakim_campur = (
            'if not ronde:\n'
            '    ev_id = ev("+    return a - b")\n'
            '    open(temuan, "w", encoding="utf-8").write(\n'
            '        f"Rentang: {rentang}\\n"\n'
            '        f"T1 — [K-DOC-01] [{ev_id}] Dokumen kutipan: \\"+    return a - b\\"\\n"\n'
            '        f"T2 — [K-TEST-01] [{ev_id}] Minor kutipan: \\"+    return a - b\\"\\n")\n'
            '    open(narasi, "w", encoding="utf-8").write(\n'
            '        "T1: dok usang\\nT2: tes kurang\\n")\n'
            'else:\n    nihil()\n'
        )
        r, _, s = self.loop(hakim_campur, self.PERBAIKI_TES)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 1)
        self.assertEqual(s["minor_tercatat"], [])

    def test_pemblokir_turun_ke_minor_tercatat_di_ringkasan(self):
        # S-11: Pemblokir K-CODE-01 ronde 0 -> perbaikan -> Minor K-CODE-01 ronde 1.
        hakim = (
            'if not ronde:\n'
            '    satu("Pemblokir", "+    return a - b", "cacat awal", "K-CODE-01")\n'
            'else:\n'
            '    satu("Minor", "+    return a - b", "catatan sisa", "K-CODE-01")\n'
        )
        r, _, s = self.loop(hakim, self.PERBAIKI_TES)
        # Vonis Opus P-1: kutipan yang sama persis dengan Pemblokir
        # sebelumnya adalah keraguan, bukan perbaikan; ditahan kode 5.
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        turun = s["pemblokir_turun_ke_minor"]
        self.assertEqual((turun["terjadi"], turun["kriteria"],
                          turun["ditahan"]),
                         (True, ["K-CODE-01"], True))
        self.assertEqual([x["ronde"] for x in turun["kejadian"]], [1])
        self.assertEqual(turun["baris_penahan_dilacak"][0]["baris"],
                         "+    return a - b")

    def test_cek_standalone_minor_saja_tetap_kode_5(self):
        # Kontrak mode cek standalone tidak berubah.
        prompt_p = self.tmp / "p.txt"
        subprocess.run(
            [sys.executable, str(JUDGE), "paket", "--cek",
             "--repo", str(self.repo), "--base", self.base, "--head", self.head,
             "--tulis", str(prompt_p)],
            check=True, capture_output=True, text=True, env=ENV)
        h = self.tmp / "h_standalone.py"
        h.write_text(test_cek_loop.HAKIM_AWAL + self.MINOR, encoding="utf-8")
        t_out, n_out = self.tmp / "t.txt", self.tmp / "n.txt"
        subprocess.run([sys.executable, str(h), str(prompt_p),
                        str(t_out), str(n_out), "0"], check=True)
        r = subprocess.run(
            [sys.executable, str(JUDGE), "cek",
             "--repo", str(self.repo), "--base", self.base, "--head", self.head,
             "--hakim", "Model Uji 1.0",
             "--tes-cmd", f"{test_cek_loop.python_venv_bersama()} -m unittest discover -s tests",
             "--log", str(self.tmp / "cek.jsonl"),
             "--temuan", str(t_out), "--narasi", str(n_out)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=ENV)
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)

    def test_probe_interpreter_berbeda_ikut_disnapshot(self):
        # S-10 #6: bila --probe-dir aktif dan --tes-cmd memakai interpreter
        # berbeda dari sys.executable, _verifikasi_akhir memeriksa snapshot
        # probe juga (gagal kode 11 bila snapshot probe berubah).
        py_tes, _sp_tes = self._venv_luar_tmp("venv-tes-p-")
        probe_d = self.tmp / "probe_ok"
        probe_d.mkdir()
        (probe_d / "p.py").write_text(
            "from kode import kurang\nassert kurang(5, 2) == 3\n",
            encoding="utf-8")
        # Buat snapshot probe awal palsu dengan satu berkas yang hilang saat
        # _verifikasi_akhir mengecek ulang sys.executable.
        snap_tes = judge._snapshot_interpreter([str(py_tes), "-m", "unittest"])
        snap_probe = judge._snapshot_interpreter([sys.executable])
        snap_probe["files"]["/tmp/berkas-probe-yang-hilang-uji.py"] = {
            "kind": "file", "hash_mode": "penuh", "size": 5,
            "sha256": "0" * 64, "kritis": True,
        }
        probe_list = [("p.py", (probe_d / "p.py").resolve())]
        kode, alasan, cat = judge._verifikasi_akhir(
            self.repo, self.head, self.head,
            [str(py_tes), "-m", "unittest", "discover", "-s", "tests"],
            30, probe_list, judge._hash_probe(probe_list), None,
            False, base=self.base,
            snapshot_interpreter_awal=snap_tes,
            snapshot_probe_awal=snap_probe)
        self.assertEqual(kode, 11, alasan)
        self.assertIn("[probe]", alasan)
        self.assertFalse(cat["snapshot_interpreter"]["utuh"])

    def test_minor_plus_tes_ragu_menahan_di_cek_loop(self):
        # S-03 end-to-end 5+9: Minor + tes pra-gagal di kedua sisi (kode 9)
        # tidak boleh masuk jalur Minor-saja.
        r, _, s = self.loop(
            self.MINOR, "raise SystemExit(9)\n",
            "--tes-cmd", f"{test_cek_loop.python_venv_bersama()} -c \"raise SystemExit(2)\"")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["ronde_perbaikan"], 0)
        self.assertEqual(s["minor_tercatat"], [])
        self.assertIn("fail-closed", s["berhenti_karena"])

    def test_prompt_domain_pengecualian_sempit_terkunci(self):
        ev = [{"id": "EV-01", "jenis": "diff",
               "isi": "diff --git a/x.py b/x.py\n@@ -1 +1 @@\n+    return x"}]
        p = judge.buat_prompt_cek("a" * 40, "b" * 40, "judul", ev)
        for frasa in (
            "severity yang jujur menurut definisi",
            "besaran bertanda alami",
            "besaran fisik non-negatif",
            "membalik arah operasi",
            "pengindeksan negatif Python",
            "perilaku baku bahasanya secara konsisten",
            "hasil bersih tanpa catatan",
        ):
            self.assertIn(frasa, p)
        self.assertNotIn("satu-satunya jalan menuju\nkode nol", p)


for _nama in [n for n in dir(test_cek_loop.Loop) if n.startswith("test_")]:
    if _nama not in vars(TestCekLoopV5):
        setattr(TestCekLoopV5, _nama, None)
del _nama


if __name__ == "__main__":
    unittest.main()
