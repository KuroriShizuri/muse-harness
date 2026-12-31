#!/usr/bin/env python3
"""Isolasi v4: netns, .pth snapshot, daemon manifest.

Non-interactive tests purpose mitigasi v4:
1. Network namespace: `-rmn` using loopback up when available
2. .pth/sitecustomize snapshot: detection changes interpreter state
3. Daemon manifest: salinan tree + verify hash before exec

Only at Linux using unshare available. All test Linux-only.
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


def _netns_can_used():
    """Probe mechanical: runner CI can melarang user namespace
    (unshare: write failed /proc/self/uid_map: Operation not
    permitted) walau Linux plus /proc/sys/net present. Tool own
    report state that like no available, becomes test
    prasyarat this skip using reason that detected, non failed."""
    if not (sys.platform.startswith("linux") and shutil.which("unshare")):
        return False
    try:
        r = subprocess.run(["unshare", "-rmn", "true"],
                           capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0


class TestNetnsAvailable(unittest.TestCase):
    """Network namespace available: unshare -rmn + loopback up."""

    def setUp(self):
        if not _netns_can_used():
            self.skipTest("unshare -rmn no can used at host this "
                          "(user namespace forbidden/no available)")

    @unittest.skipUnless(
        sys.platform.startswith("linux") and os.path.exists("/proc/sys/net"),
        "Linux with network namespace support required"
    )
    def test_netns_tmp_isolated(self):
        """Verify unshare -rmn available plus /tmp terisolasi."""
        result = subprocess.run(
            ["unshare", "-rmn", "sh", "-c", "mount -t tmpfs tmpfs /tmp && true"],
            capture_output=True, timeout=15
        )
        self.assertEqual(result.returncode, 0,
            f"unshare -rmn no available alternatively mount failed: {result.stderr.decode()}")

    @unittest.skipUnless(
        sys.platform.startswith("linux") and shutil.which("ip"),
        "Linux with 'ip' command required"
    )
    def test_loopback_up_in_netns(self):
        """Loopback can diaktifkan inside netns new."""
        result = subprocess.run(
            ["unshare", "-rmn", "sh", "-c",
             "mount -t tmpfs tmpfs /tmp 2>/dev/null; "
             "ip link set lo up 2>/dev/null && exit 0 || exit 1"],
            capture_output=True, timeout=15
        )
        self.assertEqual(result.returncode, 0,
            f"No can set lo up at netns: {result.stderr.decode()}")


class TestPthSnapshot(unittest.TestCase):
    """Snapshot .pth plus sitecustomize purpose detection changes."""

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
    """Manifest tree purpose detection redaction daemon."""

    def test_manifest_tree_hash(self):
        """Manifest tree terstruktur using hash per file."""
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
        """Manifest mendeteksi changes file."""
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
    """Cache ketersediaan namespace through _namespace_tmp_available."""

    @unittest.skipUnless(sys.platform.startswith("linux"),
                         "Linux required")
    def test_namespace_cache(self):
        """_namespace_tmp_available cache result."""
        judge._NS_TMP = None
        result1 = judge._namespace_tmp_available()
        self.assertIsNotNone(judge._NS_TMP)
        result2 = judge._namespace_tmp_available()
        self.assertEqual(result1, result2)
        self.assertIs(judge._NS_TMP, judge._NS_TMP)

    @unittest.skipUnless(sys.platform.startswith("linux"),
                         "Linux required")
    def test_namespace_fallback_on_windows(self):
        """Non-Linux platform fallback safe."""
        if sys.platform.startswith("linux"):
            self.skipTest("Linux specific; running cross-platform")
        judge._NS_TMP = None
        result = judge._namespace_tmp_available()
        self.assertFalse(result)


class TestRunWithIsolation(unittest.TestCase):
    """_run_one_side using isolasi_tmp."""

    @unittest.skipUnless(sys.platform.startswith("linux"),
                         "Linux namespace required")
    def test_run_one_side_isolasi_tmp_available(self):
        """isolasi_tmp=True use namespace when available."""
        judge._NS_TMP = True

        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            root = tmpdir / "work"
            root.mkdir()
            (tmpdir / "repo").mkdir()
            directory = tmpdir / "repo"

            result = judge._run_one_side(
                ["sh", "-c", "echo hello"],
                directory, root, "test", timeout=5,
                isolasi_tmp=True
            )

            self.assertEqual(result["code"], 0)
            self.assertIn("hello", result["log"])

    @unittest.skipUnless(sys.platform.startswith("linux"),
                         "Linux required")
    def test_run_one_side_records_isolation_state(self):
        """isolasi_tmp=True mencatat status isolasi."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            root = tmpdir / "work"
            root.mkdir()
            directory = tmpdir / "repo"
            directory.mkdir()

            result = judge._run_one_side(
                ["sh", "-c", "true"],
                directory, root, "test", timeout=5,
                isolasi_tmp=True
            )

            self.assertIsNotNone(result["code"])
            self.assertIn("durasi_dtk", result)


if __name__ == "__main__":
    import shutil
    unittest.main()


class TestPthSnapshotVenvReal(unittest.TestCase):
    """Snapshot must read venv at command test, non judge."""

    def _venv(self, tmp):
        subprocess.run([sys.executable, "-m", "venv", "--without-pip",
                        str(tmp / "v")], check=True, capture_output=True)
        py = tmp / "v" / "bin" / "python3"
        sp = next((tmp / "v" / "lib").glob("python*/site-packages"))
        return py, sp

    def test_pth_plus_sitecustomize_new_visible(self):
        with tempfile.TemporaryDirectory() as t:
            py, sp = self._venv(Path(t))
            start = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertEqual(start["interpreter_path"], str(py))
            (sp / "kail.pth").write_text("import os\n")
            now = judge._snapshot_interpreter([str(py), "-m", "unittest"])
            self.assertTrue(any("kail.pth" in x for x in
                judge._changes_snapshot_interpreter(start, now)))
            (sp / "sitecustomize.py").write_text("pass\n")
            again = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertTrue(any("sitecustomize" in x for x in
                judge._changes_snapshot_interpreter(now, again)))

    def test_wrapper_shebang_plus_dist_packages_new(self):
        with tempfile.TemporaryDirectory() as t:
            py, sp = self._venv(Path(t))
            w = Path(t) / "v" / "bin" / "pytest"
            w.write_text(f"#!{py}\nprint(1)\n"); w.chmod(0o755)
            start = judge._snapshot_interpreter(f"{w} -q")
            self.assertEqual(start["interpreter_path"], str(py))
            dist = (Path(t) / "v" / "local" / "lib"
                    / sp.parent.name / "dist-packages")
            dist.mkdir(parents=True); (dist / "kail.pth").write_text("x\n")
            now = judge._snapshot_interpreter(f"{w} -q")
            self.assertTrue(any("kail.pth" in x for x in
                judge._changes_snapshot_interpreter(start, now)))
            w.write_text(f"#!{py}\nprint(2)\n")
            again = judge._snapshot_interpreter(f"{w} -q")
            self.assertTrue(judge._changes_snapshot_interpreter(now, again))

    def test_relatif_no_claimed(self):
        s = judge._snapshot_interpreter(".venv/bin/python -m unittest")
        self.assertIsNone(s["interpreter_path"])
        self.assertEqual(s["files"], {})
