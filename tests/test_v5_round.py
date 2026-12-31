#!/usr/bin/env python3
"""Test regression plus contract new round v5 (snapshot complete, Minor-only, domain)."""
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

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_check_loop  # noqa: E402

import judge  # noqa: E402

JUDGE = ROOT / "judge.py"
ENV = test_check_loop.ENV


def _make_venv_empty(root):
    """Make venv --without-pip segar plus restore (python_path, site_packages)."""
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(root)],
                   check=True, capture_output=True)
    if os.name == "nt":
        py = root / "Scripts" / "python.exe"
        sp = root / "Lib" / "site-packages"
    else:
        py = root / "bin" / "python3"
        sp = next((root / "lib").glob("python*/site-packages"))
    return py, sp


class TestSnapshotEnvironmentV5(unittest.TestCase):
    """Snapshot environment complete, S-06..S-10, S-12, S-14."""

    def test_module_common_utime_plus_chmod_0444_tertangkap(self):
        # S-08: penimpaan in-place using long same + pemulihan mtime +
        # file 0444 at directory 0755 still tertangkap by hash full.
        with tempfile.TemporaryDirectory() as t:
            py, sp = _make_venv_empty(Path(t) / "v")
            pkg = sp / "package_test"
            pkg.mkdir()
            mod = pkg / "mod.py"
            mod.write_text("SCORE = 111\n", encoding="utf-8")
            if os.name != "nt":
                mod.chmod(0o444)
            st_start = mod.stat()
            start = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertTrue(start["snapshot_complete"])
            self.assertEqual(start["files"][os.path.normpath(str(mod))]["hash_mode"],
                             "full")
            # Override file 0444 through unlink+write new at directory writable
            # then restore mtime_ns exactly same.
            mod.unlink()
            mod.write_text("SCORE = 999\n", encoding="utf-8")
            os.utime(mod, ns=(st_start.st_atime_ns, st_start.st_mtime_ns))
            if os.name != "nt":
                mod.chmod(0o444)
            now = judge._snapshot_interpreter(f"{py} -m unittest")
            changes = judge._changes_snapshot_interpreter(start, now)
            self.assertTrue(any("mod.py" in p for p in changes), changes)

    def test_module_new_plus_pyc_pep552_tertangkap(self):
        # S-06: __pycache__ plus *.pyc (including PEP 552 unchecked-hash)
        # no may ever skipped snapshot.
        with tempfile.TemporaryDirectory() as t:
            py, sp = _make_venv_empty(Path(t) / "v")
            start = judge._snapshot_interpreter(f"{py} -m unittest")
            (sp / "module_new.py").write_text("X = 1\n", encoding="utf-8")
            now = judge._snapshot_interpreter(f"{py} -m unittest")
            p1 = judge._changes_snapshot_interpreter(start, now)
            self.assertTrue(any("module_new.py" in x for x in p1), p1)
            cache = sp / "__pycache__"
            cache.mkdir()
            # Header 16 byte ala PEP 552 unchecked-hash (bit-field = 1, hash=0).
            pyc = cache / "module_new.cpython-312.pyc"
            pyc.write_bytes(b"\xcb\x0d\x0d\x0a" + (1).to_bytes(4, "little")
                            + b"\x00" * 8 + b"FAKE_BYTECODE")
            again = judge._snapshot_interpreter(f"{py} -m unittest")
            p2 = judge._changes_snapshot_interpreter(now, again)
            self.assertTrue(any("module_new.cpython-312.pyc" in x for x in p2), p2)

    def test_wrapper_new_plus_changed_at_venv_bin(self):
        with tempfile.TemporaryDirectory() as t:
            py, _sp = _make_venv_empty(Path(t) / "v")
            bindir = py.parent
            start = judge._snapshot_interpreter(f"{py} -m unittest")
            w = bindir / "wrapper_additional"
            w.write_text(f"#!{py}\nprint('a')\n", encoding="utf-8")
            now = judge._snapshot_interpreter(f"{py} -m unittest")
            p1 = judge._changes_snapshot_interpreter(start, now)
            self.assertTrue(any("wrapper_additional" in x for x in p1), p1)
            w.write_text(f"#!{py}\nprint('b')\n", encoding="utf-8")
            again = judge._snapshot_interpreter(f"{py} -m unittest")
            p2 = judge._changes_snapshot_interpreter(now, again)
            self.assertTrue(any("wrapper_additional" in x for x in p2), p2)

    def test_pth_static_dipantau_plus_line_import_no_dieksekusi(self):
        # S-07: path absolut static at *.pth pra-present enter watched_dirs;
        # line `import ...` no ever dieksekusi by snapshot.
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            py, sp = _make_venv_empty(tmp / "v")
            external = tmp / "pustaka_outside"
            external.mkdir()
            (external / "tool.py").write_text("VAL = 1\n", encoding="utf-8")
            sentinel = tmp / "dont_tercipta.txt"
            (sp / "tautan.pth").write_text(
                "# comment\n"
                f"{external}\n"
                f"import pathlib; pathlib.Path({str(sentinel)!r}).write_text('x')\n",
                encoding="utf-8")
            start = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertFalse(sentinel.exists(),
                             "line import at .pth no may dieksekusi")
            self.assertIn(os.path.normpath(str(external)),
                          start["watched_dirs"])
            (external / "tool.py").write_text("VAL = 2\n", encoding="utf-8")
            now = judge._snapshot_interpreter(f"{py} -m unittest")
            changes = judge._changes_snapshot_interpreter(start, now)
            self.assertTrue(any("tool.py" in x for x in changes), changes)

    @unittest.skipIf(os.name == "nt", "symlink POSIX")
    def test_symlink_file_broken_siklus_plus_mutation_target_writable(self):
        # S-08: symlink file/broken/siklus no hang, mutation target tertangkap.
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            py, sp = _make_venv_empty(tmp / "v")
            target = tmp / "target_outside.py"
            target.write_text("X = 1\n", encoding="utf-8")
            (sp / "taut_file.py").symlink_to(target)
            (sp / "taut_putus.py").symlink_to(tmp / "no_present.py")
            sub = sp / "sub"
            sub.mkdir()
            (sub / "siklus").symlink_to(sp)
            start = judge._snapshot_interpreter(f"{py} -m unittest")
            entry_file = start["files"][os.path.normpath(str(sp / "taut_file.py"))]
            self.assertEqual(entry_file["kind"], "symlink")
            self.assertEqual(entry_file["target_kind"], "file")
            self.assertTrue(entry_file.get("target_sha256"))
            entry_putus = start["files"][os.path.normpath(str(sp / "taut_putus.py"))]
            self.assertEqual(entry_putus["target_kind"], "broken")
            # Ubah content target at outside site-packages without touches symlink-its.
            target.write_text("X = 2\n", encoding="utf-8")
            now = judge._snapshot_interpreter(f"{py} -m unittest")
            changes = judge._changes_snapshot_interpreter(start, now)
            self.assertTrue(any("taut_file.py" in x for x in changes),
                            changes)

    @unittest.skipIf(os.name == "nt", "FIFO POSIX")
    def test_fifo_plus_file_no_read_no_hang_plus_recorded(self):
        with tempfile.TemporaryDirectory() as t:
            py, sp = _make_venv_empty(Path(t) / "v")
            fifo = sp / "pipa_test"
            os.mkfifo(fifo)
            secret = sp / "terkunci.py"
            secret.write_text("X = 1\n", encoding="utf-8")
            start = judge._snapshot_interpreter(f"{py} -m unittest")
            entry_fifo = start["files"][os.path.normpath(str(fifo))]
            self.assertEqual(entry_fifo["kind"], "special")
            # Simulasikan PermissionError when read file (bekerja walau root).
            original_open = open

            def open_failed(file, *a, **kw):
                if os.path.normpath(str(file)) == os.path.normpath(str(secret)):
                    raise PermissionError("rejected")
                return original_open(file, *a, **kw)

            with mock.patch("builtins.open", side_effect=open_failed):
                now = judge._snapshot_interpreter(f"{py} -m unittest")
            entry_rk = now["files"][os.path.normpath(str(secret))]
            self.assertEqual(entry_rk["kind"], "unreadable")
            changes = judge._changes_snapshot_interpreter(start, now)
            self.assertTrue(any("terkunci.py" in x for x in changes), changes)

    def test_limit_hard_entry_size_plus_total_fail_closed(self):
        with tempfile.TemporaryDirectory() as t:
            py, sp = _make_venv_empty(Path(t) / "v")
            (sp / "a.py").write_text("A" * 200, encoding="utf-8")
            (sp / "b.py").write_text("B" * 200, encoding="utf-8")
            normal = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertFalse(normal["truncated"])
            # 1. Limit entry
            with mock.patch.object(judge, "_LIMIT_ENTRY_SNAPSHOT", 3):
                s_entry = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertTrue(s_entry["truncated"])
            self.assertTrue(any("truncated" in x for x in
                                judge._changes_snapshot_interpreter(normal, s_entry)))
            # 2. Limit size per file (sparse 2 GiB selesai < 1 dtk, 0 byte read)
            sparse = sp / "raksasa.bin"
            with open(sparse, "wb") as fh:
                fh.truncate(2 * 1024 * 1024 * 1024)
            t0 = time.monotonic()
            s_sparse = judge._snapshot_interpreter(f"{py} -m unittest")
            durasi = time.monotonic() - t0
            self.assertTrue(s_sparse["truncated"])
            self.assertLess(durasi, 5.0)
            sparse.unlink()
            # 3. Limit total byte hash
            with mock.patch.object(judge, "_LIMIT_TOTAL_BYTE_HASH", 50):
                s_total = judge._snapshot_interpreter(f"{py} -m unittest")
            self.assertTrue(s_total["truncated"])

    def test_regex_windows_pyvenv_lib64_plus_env_S(self):
        # S-10 #1, #3, #4, #5
        for name in ("python", "python3", "python3.12", "python3.exe",
                     "PYTHON3.12.EXE", "pypy3", "pypy3.10.exe"):
            self.assertIsNotNone(judge._RE_INTERPRETER_PY.match(name), name)
        self.assertIsNone(judge._RE_INTERPRETER_PY.match("py.test"))
        self.assertIsNotNone(judge._RE_WRAPPER_PYTEST.match("py.test"))
        self.assertIsNotNone(judge._RE_WRAPPER_PYTEST.match("py.test.exe"))

        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            # pyvenv.cfg without spasi
            cfg_file = tmp / "pyvenv.cfg"
            cfg_file.write_text("home=/usr/bin\nInclude-System-Site-Packages=True\n",
                                encoding="utf-8")
            cfg = judge._read_pyvenv_cfg(cfg_file)
            self.assertEqual(cfg.get("include-system-site-packages"), "true")

            # shebang env -S (two form) plus wrapper py.test
            py, sp = _make_venv_empty(tmp / "v")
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
                start = judge._snapshot_interpreter(f"{py} -m unittest")
                (lib64_sp / "racun64.py").write_text("X = 1\n", encoding="utf-8")
                now = judge._snapshot_interpreter(f"{py} -m unittest")
                changes = judge._changes_snapshot_interpreter(start, now)
                self.assertTrue(any("racun64.py" in x for x in changes), changes)

    def test_manifest_tree_catches_depth_inside_plus_non_py(self):
        # S-09: delete limit depth <= 2 plus filter *.py-only.
        with tempfile.TemporaryDirectory() as t:
            tree = Path(t)
            inside = tree / "a" / "b" / "c"
            inside.mkdir(parents=True)
            (inside / "d.py").write_text("x = 1\n", encoding="utf-8")
            (inside / "data.json").write_text('{"k": 1}\n', encoding="utf-8")
            (tree / ".git").mkdir()
            (tree / ".git" / "HEAD").write_text("ref: refs/heads/main\n",
                                                 encoding="utf-8")
            m1 = judge._count_manifest_tree_fast(tree)
            self.assertIn("a/b/c/d.py", m1)
            self.assertIn("a/b/c/data.json", m1)
            self.assertNotIn(".git/HEAD", m1)
            (inside / "data.json").write_text('{"k": 2}\n', encoding="utf-8")
            m2 = judge._count_manifest_tree_fast(tree)
            self.assertNotEqual(m1["a/b/c/data.json"], m2["a/b/c/data.json"])

    @unittest.skipIf(os.name == "nt", "killpg POSIX")
    def test_killpg_clean_anak_process_on_exit_normal(self):
        # S-09: parent that meninggalkan child non-setsid then exit 0 dibersihkan.
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            pid_file = tmp / "child.pid"
            induk = tmp / "induk.py"
            induk.write_text(
                "import subprocess, sys\n"
                "from pathlib import Path\n"
                "child = subprocess.Popen([sys.executable, '-c', "
                "'import time; time.sleep(60)'], "
                "stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, "
                "stderr=subprocess.DEVNULL)\n"
                f"Path({str(pid_file)!r}).write_text(str(child.pid), encoding='utf-8')\n",
                encoding="utf-8")
            result = judge._run_command_loop(
                [sys.executable, str(induk)], tmp, timeout=10, name="test")
            self.assertEqual(result["code"], 0)
            pid_anak = int(pid_file.read_text(encoding="utf-8").strip())
            # Give time singkat bagi kernel mereap sinyal SIGTERM/SIGKILL.
            die = False
            for _ in range(25):
                try:
                    os.kill(pid_anak, 0)
                except ProcessLookupError:
                    die = True
                    break
                time.sleep(0.05)
            if not die:
                os.kill(pid_anak, signal.SIGKILL)
            self.assertTrue(die, f"child process {pid_anak} still lives")

    def test_guard_pythonpath_pyproject_pytest_this_plus_setup_cfg(self):
        # S-12: pythonpath static holds penaungan module stdlib & module repo.
        base_files = {
            "src/code.py": "def f():\n    return 1\n",
            "tests/test_code.py": (
                "import unittest\nfrom code import f\n"
                "class T(unittest.TestCase):\n"
                "    def test_f(self):\n        self.assertEqual(f(), 1)\n"),
        }
        test_map = {"tests/test_code.py": base_files["tests/test_code.py"]}
        case = [
            ("pyproject.toml",
             '[tool.pytest.ini_options]\npythonpath = ["src"]\n'),
            ("pytest.ini", "[pytest]\npythonpath = src\n"),
            ("setup.cfg", "[tool:pytest]\npythonpath = src\n"),
        ]
        for name_cfg, content_cfg in case:
            with self.subTest(config=name_cfg):
                before = {**base_files, name_cfg: content_cfg}
                after = {**before, "src/unittest.py": "pass\n"}

                def content(side, n, sbl=before, ssd=after):
                    return (sbl if side != "after" else ssd).get(n)

                reason = judge._violation_guard_loop_core(
                    ["src/unittest.py"], set(before), set(after),
                    content, test_map, test_map,
                    ["pytest"], ["src/code.py"])
                self.assertIsNotNone(reason)
                self.assertIn("menaungi", reason)
        # Fallback parser text Python 3.10 purpose pyproject.toml multiline.
        ekstrak = judge._extract_pythonpath_toml_text(
            '[tool.pytest.ini_options]\npythonpath = [\n  "src",\n  "lib/ekstra",\n]\n')
        self.assertEqual(ekstrak, ["src", "lib/ekstra"])


class TestCheckLoopV5(test_check_loop.Loop):
    """Integrasi check-loop purpose Minor-only, integritas, snapshot, plus S-01..S-15."""

    def _venv_outside_tmp(self, prefix):
        """Make venv at outside /tmp agar still visible at inside mount ns verify."""
        base = Path.home() / ".cache" / "judge-verify"
        try:
            base.mkdir(parents=True, exist_ok=True)
            root = Path(tempfile.mkdtemp(prefix=prefix, dir=base))
        except OSError:
            root = Path(tempfile.mkdtemp(prefix=prefix))
        self.addCleanup(shutil.rmtree, root, True)
        return _make_venv_empty(root)

    def test_author_racuni_site_packages_exit_0_plus_1_code_11_without_judge_lanjut(self):
        for code_exit in (0, 1):
            with self.subTest(code_exit=code_exit):
                py, sp = self._venv_outside_tmp(f"venv-racun-{code_exit}-")
                author = (
                    f"Path({str(sp / 'racun_mod.py')!r}).write_text('X = 1\\n', encoding='utf-8')\n"
                    f"raise SystemExit({code_exit})\n"
                )
                # When judge round 1 until dipanggil, make failed explicit.
                judge = (
                    "if round > 0:\n"
                    "    raise SystemExit(77)\n"
                    f"{self.DOCUMENT}"
                )
                r, work, s = self.loop(
                    judge, author,
                    "--test-cmd", f"{py} -m unittest discover -s tests")
                self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
                self.assertEqual(s["decision"], "VERIFY-FAILED")
                self.assertEqual(len(s["round"]), 1,
                                 "judge round next no may dipanggil")
                self.assertFalse((Path(f"{work}.check-loop") / "round-1").exists())
                self.assertIsNotNone(s["snapshot_interpreter"]["failed"])
                self.assertIn("racun_mod.py",
                              " ".join(s["snapshot_interpreter"]["failed"]["changes"]))

    def test_pycache_author_honest_no_memicu_false_positive_snapshot(self):
        # S-15: author honest mengimpor module origin site-packages venv; berkat
        # PYTHONDONTWRITEBYTECODE=1 + PYTHONPYCACHEPREFIX no present .pyc new
        # at site-packages venv plus loop still pass code 0.
        py, sp = self._venv_outside_tmp("venv-honest-")
        (sp / "pembantu_test.py").write_text("SCORE = 3\n", encoding="utf-8")
        script_import = self.tmp / "import_pembantu.py"
        script_import.write_text("import pembantu_test\nassert pembantu_test.SCORE == 3\n",
                               encoding="utf-8")
        author = (
            "import subprocess\n"
            f"subprocess.run([{str(py)!r}, {str(script_import)!r}], check=True)\n"
            + self.PERBAIKI_TEST
        )
        r, _, s = self.loop(
            f"none() if round else None\nif not round:\n    {self.DOCUMENT}",
            author,
            "--test-cmd", f"{py} -m unittest discover -s tests")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 1)
        self.assertFalse((sp / "__pycache__").exists())

    def test_mutation_git_config_fsmonitor_held_code_11(self):
        # S-14: GIT_CONFIG mematikan core.fsmonitor plus snapshot .git/config
        # holds mutation .git/config segera pasca-author using code 11.
        self.assertIn("core.fsmonitor=false", judge.GIT_CONFIG)
        author = (
            "p = Path('.git/config')\n"
            "p.write_text(p.read_text(encoding='utf-8') + '\\n[core]\\n\\tfsmonitor = true\\n', "
            "encoding='utf-8')\n"
            + self.PERBAIKI_TEST
        )
        r, _, s = self.loop(self.DOCUMENT, author)
        self.assertEqual(r.returncode, 11, r.stdout + r.stderr)
        self.assertEqual(s["decision"], "VERIFY-FAILED")
        self.assertIn(".git/config", s["stop_because"])

    def test_minor_round_0_without_canary_code_10_plus_probe_failed_code_11(self):
        # S-05: path Minor-only round 0 REQUIRED run verify end full.
        # 1. Without canary terkumpul -> code 10 (PASS-LIMITED), non 0.
        # Pakai expression that passes at base plus head (add) agar status test
        # TEST_GREEN (reason pure {5}, non 5+9 MEMBAIK_BASE_FAILED).
        r10, _, s10 = self.loop(
            self.MINOR, "raise SystemExit(9)\n",
            "--test-cmd",
            f"{test_check_loop.python_venv_bersama()} -c \"import code; assert code.add(2, 3) == 5\"")
        self.assertEqual(r10.returncode, 10, r10.stdout + r10.stderr)
        self.assertEqual(s10["decision"], "PASS-LIMITED")
        self.assertEqual(s10["round_repair"], 0)
        self.assertNotIn("RECORD MINOR:", r10.stdout)

        # 2. Using probe failed -> code 11 (VERIFY-FAILED).
        probe_d = self.tmp / "probe_failed"
        probe_d.mkdir()
        (probe_d / "p.py").write_text("assert False, 'probe failed'\n",
                                      encoding="utf-8")
        r11, _, s11 = self.loop(
            self.MINOR, "raise SystemExit(9)\n",
            "--probe-dir", str(probe_d))
        self.assertEqual(r11.returncode, 11, r11.stdout + r11.stderr)
        self.assertEqual(s11["decision"], "VERIFY-FAILED")
        self.assertEqual(s11["round_repair"], 0)

    def test_minor_four_criteria_integritas_always_holds(self):
        # S-01: K-SEC-01, K-SEC-02, K-TEST-02, K-GOLD-01 still holds walau Minor.
        for criteria in ("K-SEC-01", "K-SEC-02", "K-TEST-02", "K-GOLD-01"):
            with self.subTest(criteria=criteria):
                judge = (
                    f'if not round:\n'
                    f'    one("Minor", "+    return a - b", '
                    f'"findings integritas {criteria}", {criteria!r})\n'
                    f'else:\n    none()\n'
                )
                r, _, s = self.loop(judge, self.PERBAIKI_TEST)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertEqual(s["round_repair"], 1,
                                 f"{criteria} Minor required memicu round repair")
                self.assertEqual(s["decision"], "CLEAN-MECHANICAL")

    def test_minor_evidenced_citation_holds_code_5(self):
        # S-04: Minor cite line context (EVIDENCED-CITATION) required holds.
        judge = (
            'one("Minor", " def add(a, b):", '
            '"record context only", "K-CODE-01")\n'
        )
        r, _, s = self.loop(judge, "pass\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 1)
        self.assertEqual(s["minor_recorded"], [])

    def test_kombinasi_reason_5_using_code_other_no_enter_minor_only(self):
        # S-03: {code} required exactly {5}; no may menelan 9, 10, 6, 3, 4.
        dasar_findings = [{
            "id": "T1", "criteria": "K-CODE-01", "severity": "Minor",
            "tier": "VERIFIED", "citation": ["+    return a - b"],
            "narrative": "minor common",
        }]
        self.assertIsNotNone(judge._minor_only({
            "reason_non_zero": [{"code": 5, "reason": "minor"}],
            "judge": {"findings": dasar_findings},
        }))
        for code_other in (9, 10, 6, 3, 4, 1):
            with self.subTest(kombinasi=f"5+{code_other}"):
                cat = {
                    "reason_non_zero": [
                        {"code": 5, "reason": "minor"},
                        {"code": code_other, "reason": "reason other"},
                    ],
                    "judge": {"findings": dasar_findings},
                }
                self.assertIsNone(judge._minor_only(cat))
        # Integrasi end-to-end 5+10 (Minor + block blind binary): holds, non 0!
        (self.repo / "aset.bin").write_bytes(b"\x00\x01\x02\x03")
        self.head = self.commit("add binary")
        r, _, s = self.loop(self.MINOR, "raise SystemExit(9)\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 0)
        self.assertEqual(s["minor_recorded"], [])
        self.assertIn("fail-closed", s["stop_because"])

    def test_document_plus_document_plus_minor_still_holds(self):
        # S-13: Document-only plus Document+Minor required memicu round repair.
        judge_campur = (
            'if not round:\n'
            '    ev_id = ev("+    return a - b")\n'
            '    open(findings, "w", encoding="utf-8").write(\n'
            '        f"Range: {range}\\n"\n'
            '        f"T1 — [K-DOC-01] [{ev_id}] Document citation: \\"+    return a - b\\"\\n"\n'
            '        f"T2 — [K-TEST-01] [{ev_id}] Minor citation: \\"+    return a - b\\"\\n")\n'
            '    open(narrative, "w", encoding="utf-8").write(\n'
            '        "T1: dok stale\\nT2: test less\\n")\n'
            'else:\n    none()\n'
        )
        r, _, s = self.loop(judge_campur, self.PERBAIKI_TEST)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 1)
        self.assertEqual(s["minor_recorded"], [])

    def test_blocker_down_toward_minor_recorded_at_summary(self):
        # S-11: Blocker K-CODE-01 round 0 -> repair -> Minor K-CODE-01 round 1.
        judge = (
            'if not round:\n'
            '    one("Blocker", "+    return a - b", "defect start", "K-CODE-01")\n'
            'else:\n'
            '    one("Minor", "+    return a - b", "record remnant", "K-CODE-01")\n'
        )
        r, _, s = self.loop(judge, self.PERBAIKI_TEST)
        # Vonis Opus P-1: citation that same exactly using Blocker
        # previous is keraguan, non repair; held code 5.
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        down = s["blocker_down_toward_minor"]
        self.assertEqual((down["happens"], down["criteria"],
                          down["held"]),
                         (True, ["K-CODE-01"], True))
        self.assertEqual([x["round"] for x in down["kejadian"]], [1])
        self.assertEqual(down["line_hold_dilacak"][0]["line"],
                         "+    return a - b")

    def test_check_standalone_minor_only_still_code_5(self):
        # Contract mode check standalone no changed.
        prompt_p = self.tmp / "p.txt"
        subprocess.run(
            [sys.executable, str(JUDGE), "package", "--check",
             "--repo", str(self.repo), "--base", self.base, "--head", self.head,
             "--write", str(prompt_p)],
            check=True, capture_output=True, text=True, env=ENV)
        h = self.tmp / "h_standalone.py"
        h.write_text(test_check_loop.JUDGE_START + self.MINOR, encoding="utf-8")
        t_out, n_out = self.tmp / "t.txt", self.tmp / "n.txt"
        subprocess.run([sys.executable, str(h), str(prompt_p),
                        str(t_out), str(n_out), "0"], check=True)
        r = subprocess.run(
            [sys.executable, str(JUDGE), "check",
             "--repo", str(self.repo), "--base", self.base, "--head", self.head,
             "--judge", "Model Test 1.0",
             "--test-cmd", f"{test_check_loop.python_venv_bersama()} -m unittest discover -s tests",
             "--log", str(self.tmp / "check.jsonl"),
             "--findings", str(t_out), "--narrative", str(n_out)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=ENV)
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)

    def test_probe_interpreter_differs_included_disnapshot(self):
        # S-10 #6: when --probe-dir aktif plus --test-cmd use interpreter
        # differs origin sys.executable, _verify_end checks snapshot
        # probe also (failed code 11 when snapshot probe changed).
        py_test, _sp_test = self._venv_outside_tmp("venv-test-p-")
        probe_d = self.tmp / "probe_ok"
        probe_d.mkdir()
        (probe_d / "p.py").write_text(
            "from code import less\nassert less(5, 2) == 3\n",
            encoding="utf-8")
        # Make snapshot probe start palsu using one file that missing when
        # _verify_end mengecek ulang sys.executable.
        snap_test = judge._snapshot_interpreter([str(py_test), "-m", "unittest"])
        snap_probe = judge._snapshot_interpreter([sys.executable])
        snap_probe["files"]["/tmp/file-probe-that-missing-test.py"] = {
            "kind": "file", "hash_mode": "full", "size": 5,
            "sha256": "0" * 64, "critical": True,
        }
        probe_list = [("p.py", (probe_d / "p.py").resolve())]
        code, reason, cat = judge._verify_end(
            self.repo, self.head, self.head,
            [str(py_test), "-m", "unittest", "discover", "-s", "tests"],
            30, probe_list, judge._hash_probe(probe_list), None,
            False, base=self.base,
            snapshot_interpreter_start=snap_test,
            snapshot_probe_start=snap_probe)
        self.assertEqual(code, 11, reason)
        self.assertIn("[probe]", reason)
        self.assertFalse(cat["snapshot_interpreter"]["whole"])

    def test_minor_plus_test_unclear_holds_at_check_loop(self):
        # S-03 end-to-end 5+9: Minor + test pra-failed at second side (code 9)
        # no may enter path Minor-only.
        r, _, s = self.loop(
            self.MINOR, "raise SystemExit(9)\n",
            "--test-cmd", f"{test_check_loop.python_venv_bersama()} -c \"raise SystemExit(2)\"")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)
        self.assertEqual(s["round_repair"], 0)
        self.assertEqual(s["minor_recorded"], [])
        self.assertIn("fail-closed", s["stop_because"])

    def test_prompt_domain_exception_narrow_terkunci(self):
        ev = [{"id": "EV-01", "type": "diff",
               "content": "diff --git a/x.py b/x.py\n@@ -1 +1 @@\n+    return x"}]
        p = judge.make_prompt_check("a" * 40, "b" * 40, "heading", ev)
        for frasa in (
            "severity that is honest by the definitions",
            "naturally signed",
            "non-negative physical quantity",
            "reverses the direction of a",
            "Python negative indexing",
            "language's standard behaviour consistently",
            "An empty list is valid only when every clause",
        ):
            self.assertIn(frasa, p)
        self.assertNotIn("only path to a clean result", p)


for _name in [n for n in dir(test_check_loop.Loop) if n.startswith("test_")]:
    if _name not in vars(TestCheckLoopV5):
        setattr(TestCheckLoopV5, _name, None)
del _name


if __name__ == "__main__":
    unittest.main()
