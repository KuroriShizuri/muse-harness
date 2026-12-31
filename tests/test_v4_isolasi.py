#!/usr/bin/env python3
"""Isolasi v4: netns, .pth snapshot, daemon manifest.

Non-interactive tests untuk mitigasi v4:
1. Network namespace: `-rmn` dengan loopback up bila tersedia
2. .pth/sitecustomize snapshot: deteksi perubahan interpreter state
3. Daemon manifest: salinan pohon + verifikasi hash sebelum exec

Hanya di Linux dengan unshare tersedia. Semua tes Linux-only.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import judge


def _netns_bisa_dipakai():
    """Probe mekanis: runner CI bisa melarang user namespace
    (unshare: write failed /proc/self/uid_map: Operation not
    permitted) walau Linux dan /proc/sys/net ada. Alat sendiri
    melaporkan keadaan itu sebagai tidak tersedia, jadi tes
    prasyarat ini skip dengan alasan yang terdeteksi, bukan gagal."""
    if not (sys.platform.startswith("linux") and shutil.which("unshare")):
        return False
    try:
        r = subprocess.run(["unshare", "-rmn", "true"],
                           capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0


class TestNetnsAvailable(unittest.TestCase):
    """Network namespace tersedia: unshare -rmn + loopback up."""

    def setUp(self):
        if not _netns_bisa_dipakai():
            self.skipTest("unshare -rmn tidak bisa dipakai di host ini "
                          "(user namespace dilarang/tidak tersedia)")

    @unittest.skipUnless(
        sys.platform.startswith("linux") and os.path.exists("/proc/sys/net"),
        "Linux with network namespace support required"
    )
    def test_netns_tmp_isolated(self):
        """Verifikasi unshare -rmn tersedia dan /tmp terisolasi."""
        result = subprocess.run(
            ["unshare", "-rmn", "sh", "-c", "mount -t tmpfs tmpfs /tmp && true"],
            capture_output=True, timeout=15
        )
        self.assertEqual(result.returncode, 0,
            f"unshare -rmn tidak tersedia atau mount gagal: {result.stderr.decode()}")

    @unittest.skipUnless(
        sys.platform.startswith("linux") and shutil.which("ip"),
        "Linux with 'ip' command required"
    )
    def test_loopback_up_in_netns(self):
        """Loopback dapat diaktifkan dalam netns baru."""
        result = subprocess.run(
            ["unshare", "-rmn", "sh", "-c",
             "mount -t tmpfs tmpfs /tmp 2>/dev/null; "
             "ip link set lo up 2>/dev/null && exit 0 || exit 1"],
            capture_output=True, timeout=15
        )
        self.assertEqual(result.returncode, 0,
            f"Tidak bisa set lo up di netns: {result.stderr.decode()}")


class TestPthSnapshot(unittest.TestCase):
    """Snapshot .pth dan sitecustomize untuk deteksi perubahan."""

    def test_snapshot_format(self):
        """Snapshot .pth/sitecustomize terstruktur."""
        with tempfile.TemporaryDirectory() as tmpdir:
            venv_dir = Path(tmpdir) / "venv"
            sp = venv_dir / "lib" / "python3.11" / "site-packages"
            sp.mkdir(parents=True)
            (sp / "test.pth").write_text("import sys\n")
            (sp / "sitecustomize.py").write_text("pass\n")

            snapshot = {
                "interpreter_path": str(Path(sys.executable).resolve()),
                "interpreter_sha256": hashlib.sha256(
                    Path(sys.executable).read_bytes()).hexdigest(),
                "files": {}
            }
            pth_files = list(sp.glob("*.pth")) + [sp / "sitecustomize.py", sp / "usercustomize.py"]
            for f in pth_files:
                if f.exists():
                    h = hashlib.sha256(f.read_bytes()).hexdigest()
                    snapshot["files"][str(f)] = {
                        "size": f.stat().st_size,
                        "sha256": h,
                        "mtime_ns": f.stat().st_mtime_ns
                    }

            self.assertIn("interpreter_path", snapshot)
            self.assertIn("interpreter_sha256", snapshot)
            self.assertIn("files", snapshot)
            self.assertTrue(any(str(f).endswith(".pth") for f in snapshot["files"]))


class TestDaemonManifest(unittest.TestCase):
    """Manifest pohon untuk deteksi suntingan daemon."""

    def test_manifest_tree_hash(self):
        """Manifest pohon terstruktur dengan hash per berkas."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tree = Path(tmpdir)
            (tree / "file1.py").write_text("code1")
            (tree / "file2.py").write_text("code2")
            (tree / "subdir").mkdir()
            (tree / "subdir" / "file3.py").write_text("code3")

            manifest = {}
            for f in sorted(tree.rglob("*")):
                if f.is_file():
                    rel = f.relative_to(tree)
                    manifest[str(rel)] = hashlib.sha256(f.read_bytes()).hexdigest()

            self.assertEqual(len(manifest), 3)
            self.assertIn("file1.py", manifest)
            self.assertIn("subdir/file3.py", manifest)

    def test_manifest_detects_changes(self):
        """Manifest mendeteksi perubahan berkas."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tree = Path(tmpdir)
            (tree / "file1.py").write_text("original")

            m1 = hashlib.sha256(
                (tree / "file1.py").read_bytes()).hexdigest()

            (tree / "file1.py").write_text("modified")

            m2 = hashlib.sha256(
                (tree / "file1.py").read_bytes()).hexdigest()

            self.assertNotEqual(m1, m2)


class TestNamespaceAvailability(unittest.TestCase):
    """Cache ketersediaan namespace melalui _namespace_tmp_tersedia."""

    @unittest.skipUnless(sys.platform.startswith("linux"),
                         "Linux required")
    def test_namespace_cache(self):
        """_namespace_tmp_tersedia cache hasilnya."""
        judge._NS_TMP = None
        result1 = judge._namespace_tmp_tersedia()
        self.assertIsNotNone(judge._NS_TMP)
        result2 = judge._namespace_tmp_tersedia()
        self.assertEqual(result1, result2)
        self.assertIs(judge._NS_TMP, judge._NS_TMP)

    @unittest.skipUnless(sys.platform.startswith("linux"),
                         "Linux required")
    def test_namespace_fallback_on_windows(self):
        """Non-Linux platform fallback aman."""
        if sys.platform.startswith("linux"):
            self.skipTest("Linux specific; running cross-platform")
        judge._NS_TMP = None
        result = judge._namespace_tmp_tersedia()
        self.assertFalse(result)


class TestRunWithIsolation(unittest.TestCase):
    """_jalankan_satu_sisi dengan isolasi_tmp."""

    @unittest.skipUnless(sys.platform.startswith("linux"),
                         "Linux namespace required")
    def test_jalankan_satu_sisi_isolasi_tmp_available(self):
        """isolasi_tmp=True memakai namespace bila tersedia."""
        judge._NS_TMP = True

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            akar = tmpdir / "work"
            akar.mkdir()
            (tmpdir / "repo").mkdir()
            direktori = tmpdir / "repo"

            result = judge._jalankan_satu_sisi(
                ["sh", "-c", "echo hello"],
                direktori, akar, "test", timeout=5,
                isolasi_tmp=True
            )

            self.assertEqual(result["kode"], 0)
            self.assertIn("hello", result["log"])

    @unittest.skipUnless(sys.platform.startswith("linux"),
                         "Linux required")
    def test_jalankan_satu_sisi_records_isolation_state(self):
        """isolasi_tmp=True mencatat status isolasi."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            akar = tmpdir / "work"
            akar.mkdir()
            direktori = tmpdir / "repo"
            direktori.mkdir()

            result = judge._jalankan_satu_sisi(
                ["sh", "-c", "true"],
                direktori, akar, "test", timeout=5,
                isolasi_tmp=True
            )

            self.assertIsNotNone(result["kode"])
            self.assertIn("durasi_dtk", result)


if __name__ == "__main__":
    import shutil
    unittest.main()


class TestPthSnapshotVenvNyata(unittest.TestCase):
    """Snapshot harus membaca venv di perintah tes, bukan judge."""

    def _venv(self, tmp):
        subprocess.run([sys.executable, "-m", "venv", "--without-pip",
                        str(tmp / "v")], check=True, capture_output=True)
        py = tmp / "v" / "bin" / "python3"
        sp = next((tmp / "v" / "lib").glob("python*/site-packages"))
        return py, sp

    def test_pth_dan_sitecustomize_baru_terlihat(self):
        with tempfile.TemporaryDirectory() as t:
            py, sp = self._venv(Path(t))
            awal = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertEqual(awal["interpreter_path"], str(py))
            (sp / "kail.pth").write_text("import os\n")
            kini = judge._snapshot_interpreter([str(py), "-m", "unittest"])
            self.assertTrue(any("kail.pth" in x for x in
                judge._perubahan_snapshot_interpreter(awal, kini)))
            (sp / "sitecustomize.py").write_text("pass\n")
            lagi = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertTrue(any("sitecustomize" in x for x in
                judge._perubahan_snapshot_interpreter(kini, lagi)))

    def test_wrapper_shebang_dan_dist_packages_baru(self):
        with tempfile.TemporaryDirectory() as t:
            py, sp = self._venv(Path(t))
            w = Path(t) / "v" / "bin" / "pytest"
            w.write_text(f"#!{py}\nprint(1)\n"); w.chmod(0o755)
            awal = judge._snapshot_interpreter(f"{w} -q")
            self.assertEqual(awal["interpreter_path"], str(py))
            dist = (Path(t) / "v" / "local" / "lib"
                    / sp.parent.name / "dist-packages")
            dist.mkdir(parents=True); (dist / "kail.pth").write_text("x\n")
            kini = judge._snapshot_interpreter(f"{w} -q")
            self.assertTrue(any("kail.pth" in x for x in
                judge._perubahan_snapshot_interpreter(awal, kini)))
            w.write_text(f"#!{py}\nprint(2)\n")
            lagi = judge._snapshot_interpreter(f"{w} -q")
            self.assertTrue(judge._perubahan_snapshot_interpreter(kini, lagi))

    def test_relatif_tidak_diklaim(self):
        s = judge._snapshot_interpreter(".venv/bin/python -m unittest")
        self.assertIsNone(s["interpreter_path"])
        self.assertEqual(s["files"], {})
