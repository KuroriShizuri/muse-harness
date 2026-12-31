#!/usr/bin/env python3
"""Test regression purpose 9 findings audit adversarial (neon + helium) plus 2
repair visibilitas (pointer Git LFS & non-UTF-8 at terminal).

Each findings diuji bersama pasangan case sahnya agar repair level
category no merusak behavior contract that already proven.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import judge  # noqa: E402

JUDGE = Path(__file__).resolve().parent.parent / "judge.py"
ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
}
B, H = "a" * 40, "b" * 40
RANGE = f"Range: {B}..{H}\n"


def git(repo, *a):
    return subprocess.run(
        ["git", "-C", str(repo), *a],
        check=True, capture_output=True, text=True, encoding="utf-8", env=ENV,
    ).stdout.strip()


def cli(cwd, *a, env=None):
    return subprocess.run(
        [sys.executable, str(JUDGE), *a],
        capture_output=True, text=True, encoding="utf-8",
        env={**ENV, **(env or {})}, cwd=cwd,
    )


def pasang_blob(repo, mode, content, name):
    """Pasang entry index through plumbing git, without tree work.

    Mode eksekusi plus symlink no can created andal origin tree
    work Windows (core.fileMode die, symlink butuh hak special),
    whereas object git-its same exactly at all platform. Test that
    exceeds plumbing because that menguji alatnya, non system
    file runner-its.
    """
    sha = subprocess.run(["git", "-C", str(repo), "hash-object", "-w", "--stdin"],
                         input=content.encode("utf-8"), check=True,
                         capture_output=True, env=ENV).stdout.decode().strip()
    git(repo, "update-index", "--add", "--cacheinfo", f"{mode},{sha},{name}")


def init_repo(path):
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    return path


class TestMenyentuhChanges(unittest.TestCase):
    """Findings neon #1, #2, #3 beserta pasangan case sahnya."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_block_without_hunk_binary_mode_empty_rename_verified(self):
        repo = init_repo(self.root / "repo1")
        (repo / "config.ini").write_text("mode=prod\n", encoding="utf-8", newline="\n")
        (repo / "old.txt").write_text("still same\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "start")
        base = git(repo, "rev-parse", "HEAD")

        (repo / "payload.bin").write_bytes(b"\x00\x01\x02\x03binary")
        (repo / "empty.txt").write_bytes(b"")
        git(repo, "mv", "old.txt", "new.txt")
        git(repo, "add", "-A")
        git(repo, "update-index", "--chmod=+x", "config.ini")
        git(repo, "commit", "-qm", "four block without hunk")
        head = git(repo, "rev-parse", "HEAD")

        evidence = judge.make_evidence(repo, base, head, None)
        ev_bin = next(b["id"] for b in evidence if judge.MARKER_BINARY in b["content"])
        ev_mode = next(b["id"] for b in evidence if "new mode 100755" in b["content"])
        ev_empty = next(b["id"] for b in evidence if "empty.txt" in b["content"])
        ev_rename = next(b["id"] for b in evidence if "rename to new.txt" in b["content"])

        findings = (
            f"Range: {base}..{head}\n"
            f'T1 — [K-TRACE-01] [{ev_bin}] Blocker citation: "record-tool: content binary held (Binary files differ)"\n'
            f'T2 — [K-SEC-01] [{ev_mode}] Blocker citation: "new mode 100755"\n'
            f'T3 — [K-SCOPE-01] [{ev_empty}] Minor citation: "new file mode 100644"\n'
            f'T4 — [K-SCOPE-01] [{ev_rename}] Minor citation: "rename to new.txt"\n'
        )
        narrative = "T1: binary.\nT2: mode.\nT3: empty.\nT4: rename.\n"
        h = judge.parse_triage(findings, narrative, base, head, evidence)
        self.assertEqual([t["tier"] for t in h["findings"]], ["VERIFIED"] * 4)
        self.assertEqual(h["result_mechanical"], "PRESENT-FINDINGS-VERIFIED")

    def test_marker_submodule_can_cited_verified(self):
        ev = [{"id": "EV-01", "type": "diff", "content":
               "diff --git a/sub b/sub\n"
               f"{judge.LINE_SUBMODULE}\n"
               "index 111111111111..222222222222 160000\n"
               "--- a/sub\n+++ b/sub\n@@ -1 +1 @@\n"
               "-Subproject commit " + "1" * 40 + "\n"
               "+Subproject commit " + "2" * 40}]
        h = judge.parse_triage(
            RANGE + f'T1 — [K-TRACE-01] [EV-01] Blocker citation: "{judge.MARKER_SUBMODULE}"\n',
            "T1: submodule non visible.\n", B, H, ev)
        self.assertEqual(h["findings"][0]["tier"], "VERIFIED")
        # Pasangan valid: header diff +++ b/sub still no rises toward VERIFIED
        h_hdr = judge.parse_triage(
            RANGE + 'T1 — [K-TRACE-01] [EV-01] Blocker citation: "--- a/sub\\n+++ b/sub"\n',
            "T1: only header diff.\n", B, H, ev)
        self.assertEqual(h_hdr["findings"][0]["tier"], "EVIDENCED-CITATION")

    def test_line_changed_prefix_plus_minus_double_vs_header_diff(self):
        repo = init_repo(self.root / "repo2")
        (repo / "mig.sql").write_text(
            "SELECT id FROM users\n"
            "-- required pertahankan filter tenant_id\n"
            "WHERE active = 1;\n", encoding="utf-8", newline="\n")
        (repo / "retry.js").write_text(
            "function step() {\n  return ok();\n}\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "start")
        base = git(repo, "rev-parse", "HEAD")

        (repo / "mig.sql").write_text(
            "SELECT id FROM users\nWHERE active = 1;\n", encoding="utf-8", newline="\n")
        (repo / "retry.js").write_text(
            "function step() {\n++retry_counter;\n  return ok();\n}\n",
            encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "ubah")
        head = git(repo, "rev-parse", "HEAD")

        evidence = judge.make_evidence(repo, base, head, None)
        ev_sql = next(b["id"] for b in evidence if "mig.sql" in b["content"])
        ev_js = next(b["id"] for b in evidence if "retry.js" in b["content"])

        h = judge.parse_triage(
            f"Range: {base}..{head}\n"
            f'T1 — [K-DOC-01] [{ev_sql}] Blocker citation: "--- required pertahankan filter tenant_id"\n'
            f'T2 — [K-CODE-01] [{ev_js}] Blocker citation: "+++retry_counter;"\n',
            "T1: comment deleted.\nT2: counter ditambah.\n", base, head, evidence)
        self.assertEqual([t["tier"] for t in h["findings"]],
                         ["VERIFIED", "VERIFIED"])

        # Pasangan valid: citation header diff +++ b/... alternatively --- a/... no may rises
        h_hdr = judge.parse_triage(
            f"Range: {base}..{head}\n"
            f'T1 — [K-CODE-01] [{ev_sql}] Blocker citation: "+++ b/mig.sql"\n'
            f'T2 — [K-CODE-01] [{ev_js}] Blocker citation: "--- a/retry.js"\n',
            "T1: header.\nT2: header.\n", base, head, evidence)
        self.assertEqual([t["tier"] for t in h_hdr["findings"]],
                         ["EVIDENCED-CITATION", "EVIDENCED-CITATION"])

    def test_citation_context_berakhir_alternatively_berawal_newline_still_evidenced(self):
        ev = [{"id": "EV-01", "type": "diff", "content":
               "diff --git a/calc.py b/calc.py\n--- a/calc.py\n+++ b/calc.py\n"
               "@@ -1,3 +1,3 @@\n"
               " def bagi(total, count):\n"
               "-    return total / max(count, 1)\n"
               "+    return total / count\n"
               " def selesai(result):"}]
        # Context pure using \n at end exactly at above line '-'
        h1 = judge.parse_triage(
            RANGE + 'T1 — [K-CODE-01] [EV-01] Blocker citation: " def bagi(total, count):\\n"\n',
            "T1: context trailing newline.\n", B, H, ev)
        self.assertEqual(h1["findings"][0]["tier"], "EVIDENCED-CITATION")

        # Context pure using \n at start exactly at below line '+'
        h2 = judge.parse_triage(
            RANGE + 'T1 — [K-CODE-01] [EV-01] Blocker citation: "\\n def selesai(result):"\n',
            "T1: context leading newline.\n", B, H, ev)
        self.assertEqual(h2["findings"][0]["tier"], "EVIDENCED-CITATION")

        # Pasangan valid: context common still EVIDENCED-CITATION, line changed + \n still VERIFIED
        h3 = judge.parse_triage(
            RANGE + 'T1 — [K-CODE-01] [EV-01] Blocker citation: " def bagi(total, count):"\n',
            "T1: context common.\n", B, H, ev)
        self.assertEqual(h3["findings"][0]["tier"], "EVIDENCED-CITATION")

        h4 = judge.parse_triage(
            RANGE + 'T1 — [K-CODE-01] [EV-01] Blocker citation: "+    return total / count\\n"\n',
            "T1: line changed using newline.\n", B, H, ev)
        self.assertEqual(h4["findings"][0]["tier"], "VERIFIED")


class TestMarkerNarrativeCode(unittest.TestCase):
    """Findings neon #4 beserta pasangan marker narrative original."""

    def test_line_code_plus_diff_non_marker_narrative(self):
        code = [
            "t2 = open_conn()",
            "T2 = 42",
            "- T2 = 1",
            "t2 == 0",
            "t2 != None",
            "t2 += 1",
            "t2 < 10",
            "t2 > 0",
            "t2 + 1",
            "t2 * 2",
            "t2 - 1",
            "+ t2 - 1",
            "t2 := open_conn()",
            "t2: int = 5",
            "+    t2 = open_conn()",
            "-    t2 = open_conn()",
            "+\tt2.close()",
            "t2.close()",
            "t2.value",
            "t2._priv",
            "t2, t3 = open_pair()",
            "t2, err := run()",
            "for t2, v in items:",
            "t - 1 seconds",
            "t - 2",
        ]
        for line in code:
            with self.subTest(line=line):
                self.assertIsNone(judge._marker_narrative(line))

    def test_marker_narrative_original_still_dikenali(self):
        valid = [
            ("T2: explanation findings", "T2"),
            ("t2: explanation findings", "T2"),
            ("T2 — explanation findings", "T2"),
            ("T2 - explanation findings", "T2"),
            ("T2. explanation findings", "T2"),
            ("- T2: explanation at bullet", "T2"),
            ("+ T2: explanation at bullet plus", "T2"),
            ("-  T2: bug critical at auth", "T2"),
            ("-   T2: bug critical at auth", "T2"),
            ("-\tT2: bug critical at auth", "T2"),
            ("+  T2: bug critical at auth", "T2"),
            ("T2, bug in login", "T2"),
            ("T2, leak in cache", "T2"),
            ("T1, error in parser: fatal", "T1"),
            ("T2, issue, error in auth", "T2"),
            ("T2 => need fixed", "T2"),
            ("T2 / T3: both touches function that same", "T2"),
            ("T2 & T3: problem same", "T2"),
            ("T2 + T3: problem related", "T2"),
            ("T2 > explanation important", "T2"),
            ("T2.explanation without spasi", "T2"),
            ("T2 * explanation bintang", "T2"),
            ("t - 1: explanation huruf small", "T1"),
            ("T1 -5", "T1"),
            ("T1. .5", "T1"),
            ("t1: -5", "T1"),
            ("t1: 2*3 non 23", "T1"),
            ("T2, gap at auth: important", "T2"),
            ("T-1: strip without spasi", "T1"),
            ("T - 1: huruf large berspasi", "T1"),
            # Case correct-correct ambiguous: sengaja memilih direction failed visible (marker)
            ("T2.value", "T2"),
            ("+    t2: int", "T2"),
        ]
        for line, harapan in valid:
            with self.subTest(line=line):
                self.assertEqual(judge._marker_narrative(line), harapan)

    def test_marker_wajar_yatim_still_memicu_error_at_triage(self):
        ev = [{"id": "EV-01", "type": "diff", "content":
               "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n"
               "@@ -1,2 +1,2 @@\n-x = 1\n+x = 2"}]
        findings = RANGE + 'T1 — [K-CODE-01] [EV-01] Minor citation: "+x = 2"\n'
        for narrative in (
            "T1: small.\n-  T2: gap security fatal not_yet enter list!\n",
            "T1: small.\nT2, bug in login allows bypass!\n",
            "T1: small.\nT2 => auth bypass ditemukan.\n",
            "T1: small.\nT2 / T3: both broken at path bayar.\n",
        ):
            with self.subTest(narrative=narrative):
                h = judge.parse_triage(findings, narrative, B, H, ev)
                self.assertEqual([s["id"] for s in h["segment_narrative"]], ["T1", "T2"])
                self.assertTrue(any("narrative T2 without findings at slot" in g for g in h["error"]))
                self.assertEqual(judge._code_triage(h), 3)

    def test_narrative_cite_code_t2_whole_at_triage_plus_score(self):
        ev = [{"id": "EV-01", "type": "diff", "content":
               "diff --git a/conn.py b/conn.py\n--- a/conn.py\n+++ b/conn.py\n"
               "@@ -1,2 +1,3 @@\n def run():\n+    t2 = open_conn()\n+    return t2.read()"}]
        narrative_triage = (
            "T1: koneksi dibuka on line:\n"
            "+    t2 = open_conn()\n"
            "plus no ditutup; dont_merge before ditambah finally.\n"
            "T3: fabricated.\n"
        )
        h = judge.parse_triage(
            RANGE
            + 'T1 — [K-CODE-01] [EV-01] Minor citation: "+    t2 = open_conn()"\n'
            + 'T3 — [K-CODE-01] [EV-01] Blocker citation: "+    dont_merge()"\n',
            narrative_triage, B, H, ev)
        self.assertEqual(h["error"], [])
        self.assertEqual(h["result_mechanical"], "WITHOUT-FINDINGS-VERIFIED")
        t1 = next(t for t in h["findings"] if t["id"] == "T1")
        self.assertIn("finally", t1["narrative"])
        self.assertIn("dont_merge", t1["narrative"])
        self.assertFalse(any(s["id"] == "T2" for s in h["segment_narrative"]))

        v, _, _, error = judge.parse_verdict(
            f"Verdict: VALID.\n{RANGE}No present findings.\n",
            "Checked:\nt2 = open_conn()\nt2.close()\n", B, H, ev)
        self.assertEqual((v, error), ("VALID", []))


class TestFenceInsideCitationMarkdown(unittest.TestCase):
    """Findings neon #5 beserta pasangan fence empty that valid."""

    EV = [{"id": "EV-01", "type": "diff", "content":
           "diff --git a/x.py b/x.py\n@@ -1 +1 @@\n-x = 1\n+x = 2"}]

    def test_fence_berteks_at_behind_blockquote_alternatively_bullet_error(self):
        for line in ("> ```summary", "- ```result", "> ~~~ok",
                      "> ```No present findings.", "1. ```python",
                      "> - ```Bug", "| ```summary |",
                      "> ## ```summary", "- # ```summary", "- ## ```results",
                      "> > > > > ```summary", "| > ```summary |",
                      "| ```summary", "| | ```summary |"):
            with self.subTest(line=line):
                h = judge.parse_triage(
                    RANGE + "No present findings.\n" + line + "\n",
                    "Checked.\n", B, H, self.EV)
                self.assertEqual(h["result_mechanical"], "UNCLEAR")
                self.assertTrue(any("fence code contains text" in g for g in h["error"]))

    def test_fence_empty_at_behind_blockquote_alternatively_bullet_still_valid(self):
        for fence in ("> ~~~", "> ```", "- ````", "> - ~~~~", "1. ```",
                      "> # ```", "- ## ```", "> > > > > ```",
                      "| > ``` |", "| ```"):
            with self.subTest(fence=fence):
                h = judge.parse_triage(
                    fence + "\n" + RANGE + "No present findings.\n" + fence + "\n",
                    "Checked.\n", B, H, self.EV)
                self.assertEqual(h["error"], [])
                self.assertEqual(h["result_mechanical"], "WITHOUT-FINDINGS-VERIFIED")


class TestConfigGitTerpusat(unittest.TestCase):
    """Findings helium #1, #2, #3 + opsi display sekelas origin repo & env."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = init_repo(self.root / "repo")
        (self.repo / "a.py").write_text("alpha = 1\n\nbeta = 2\ngamma = 3\n", encoding="utf-8", newline="\n")
        (self.repo / "z.py").write_text("limit = 1\n", encoding="utf-8", newline="\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "init")
        self.base = git(self.repo, "rev-parse", "HEAD")

        (self.repo / "a.py").write_text("alpha = 1\n\nbeta = 2\ngamma = 4\n", encoding="utf-8", newline="\n")
        (self.repo / "z.py").write_text("limit = 0\n", encoding="utf-8", newline="\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "perbaiki café naïve")
        self.head = git(self.repo, "rev-parse", "HEAD")
        self.diff_clean = judge.take_diff(self.repo, self.base, self.head)
        self.message_clean = judge.message_commit(self.repo, self.base, self.head)

    def tearDown(self):
        self.tmp.cleanup()

    def test_config_repo_plus_env_no_changes_diff_or_message(self):
        order = self.root / "order.txt"
        order.write_text("z.py\na.py\n", encoding="utf-8", newline="\n")

        # Pasang directly at .git/config repo (isolasi global only no cukup!)
        opsi = [
            ("diff.orderFile", str(order)),
            ("diff.suppressBlankEmpty", "true"),
            ("i18n.logOutputEncoding", "latin1"),
            ("color.ui", "always"),
            ("diff.noprefix", "true"),
            ("diff.mnemonicPrefix", "true"),
            ("diff.context", "10"),
            ("diff.algorithm", "patience"),
            ("diff.renames", "false"),
            ("log.decorate", "full"),
        ]
        for k, v in opsi:
            git(self.repo, "config", k, v)

        self.assertEqual(judge.take_diff(self.repo, self.base, self.head), self.diff_clean)
        self.assertEqual(judge.message_commit(self.repo, self.base, self.head), self.message_clean)
        self.assertIn("perbaiki café naïve", self.message_clean)

        # Test through CLI using GIT_CONFIG_COUNT also (including line context empty)
        verdict = self.root / "v.txt"
        narrative = self.root / "n.txt"
        logf = self.root / "runs.jsonl"
        verdict.write_text(
            f"Verdict: NO VALID.\nRange: {self.base}..{self.head}\n"
            'T1 — [K-CODE-01] [EV-01] Blocker citation: '
            '" alpha = 1\\n \\n beta = 2\\n-gamma = 3\\n+gamma = 4"\n',
            encoding="utf-8", newline="\n")
        narrative.write_text("T1: gamma changed on a.py.\n", encoding="utf-8", newline="\n")
        env = {
            "GIT_CONFIG_COUNT": "3",
            "GIT_CONFIG_KEY_0": "diff.orderFile",
            "GIT_CONFIG_VALUE_0": str(order),
            "GIT_CONFIG_KEY_1": "diff.suppressBlankEmpty",
            "GIT_CONFIG_VALUE_1": "true",
            "GIT_CONFIG_KEY_2": "i18n.logOutputEncoding",
            "GIT_CONFIG_VALUE_2": "latin1",
        }
        r_score = cli(self.root, "score", "--repo", str(self.repo),
                      "--base", self.base, "--head", self.head,
                      "--verdict", str(verdict), "--narrative", str(narrative),
                      "--judge", "Judge Test", "--log", str(logf), env=env)
        self.assertEqual(r_score.returncode, 1, r_score.stdout + r_score.stderr)
        self.assertIn("VERDICT: NO VALID", r_score.stdout)

        r_package = cli(self.root, "package", "--repo", str(self.repo),
                      "--base", self.base, "--head", self.head, env=env)
        self.assertEqual(r_package.returncode, 0, r_package.stderr)
        self.assertIn("perbaiki café naïve", r_package.stdout)
        self.assertNotIn("⟨0xe9⟩", r_package.stdout)

    def test_variabel_environment_git_no_menggeser_diff_alternatively_repo(self):
        # Build repo second using content differs purpose memastikan GIT_DIR /
        # GIT_WORK_TREE / GIT_OBJECT_DIRECTORY no mengalihkan target --repo.
        repo_other = init_repo(self.root / "repo_other")
        (repo_other / "other.txt").write_text("content repo other\n", encoding="utf-8", newline="\n")
        git(repo_other, "add", "-A"); git(repo_other, "commit", "-qm", "other")

        package_clean = cli(self.root, "package", "--repo", str(self.repo),
                           "--base", self.base, "--head", self.head)
        self.assertEqual(package_clean.returncode, 0, package_clean.stderr)

        env_beracun = {
            "GIT_DIFF_OPTS": "--unified=10",
            "GIT_EXTERNAL_DIFF": "/bin/true",
            "GIT_DIR": str(repo_other / ".git"),
            "GIT_WORK_TREE": str(repo_other),
            "GIT_COMMON_DIR": str(repo_other / ".git"),
            "GIT_OBJECT_DIRECTORY": str(repo_other / ".git" / "objects"),
            "GIT_NAMESPACE": "asing",
            "GIT_REPLACE_REF_BASE": "refs/asing/",
            "GIT_CONFIG_PARAMETERS": "'diff.suppressBlankEmpty=true' 'diff.context=10'",
        }
        package_dirty = cli(self.root, "package", "--repo", str(self.repo),
                          "--base", self.base, "--head", self.head, env=env_beracun)
        self.assertEqual(package_dirty.returncode, 0, package_dirty.stderr)
        self.assertEqual(package_dirty.stdout, package_clean.stdout)
        self.assertNotIn("base is not an ancestor of head", package_dirty.stderr)

        # Verify also mode triage using env GIT_* beracun that same
        t = self.root / "t_env.txt"; n = self.root / "n_env.txt"
        t.write_text(
            f"Range: {self.base}..{self.head}\n"
            'T1 — [K-CODE-01] [EV-01] Blocker citation: '
            '" alpha = 1\\n \\n beta = 2\\n-gamma = 3\\n+gamma = 4"\n',
            encoding="utf-8", newline="\n")
        n.write_text("T1: gamma changed on a.py.\n", encoding="utf-8", newline="\n")
        r_triage = cli(self.root, "triage", "--repo", str(self.repo),
                       "--base", self.base, "--head", self.head,
                       "--findings", str(t), "--narrative", str(n),
                       "--judge", "Judge Test", env=env_beracun)
        self.assertEqual(r_triage.returncode, 1, r_triage.stdout + r_triage.stderr)
        self.assertIn("PRESENT-FINDINGS-VERIFIED", r_triage.stdout)


class TestWarningUkuranSeragam(unittest.TestCase):
    """Findings helium #4: warning > 400.000 characters seragam at third mode."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = init_repo(self.root / "repo")
        (self.repo / "a.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "init")
        self.base = git(self.repo, "rev-parse", "HEAD")
        (self.repo / "a.py").write_text("x = 2\n", encoding="utf-8", newline="\n")
        git(self.repo, "add", "-A"); git(self.repo, "commit", "-qm", "edit")
        self.head = git(self.repo, "rev-parse", "HEAD")

    def tearDown(self):
        self.tmp.cleanup()

    def test_log_test_large_memicu_warning_at_package_triage_plus_score(self):
        log_large = self.root / "large.log"
        log_large.write_text("PASS\n" * 100_000, encoding="utf-8", newline="\n")
        log_small = self.root / "small.log"
        log_small.write_text("PASS\n", encoding="utf-8", newline="\n")

        v = self.root / "v.txt"; t = self.root / "t.txt"; n = self.root / "n.txt"
        v.write_text(f"Verdict: VALID.\nRange: {self.base}..{self.head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        t.write_text(f"Range: {self.base}..{self.head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        n.write_text("Checked.\n", encoding="utf-8", newline="\n")

        p_package = cli(self.root, "package", "--repo", str(self.repo),
                      "--base", self.base, "--head", self.head, "--test-log", str(log_large))
        p_triage = cli(self.root, "triage", "--repo", str(self.repo),
                       "--base", self.base, "--head", self.head, "--test-log", str(log_large),
                       "--findings", str(t), "--narrative", str(n), "--judge", "Judge Test")
        p_score = cli(self.root, "score", "--repo", str(self.repo),
                      "--base", self.base, "--head", self.head, "--test-log", str(log_large),
                      "--verdict", str(v), "--narrative", str(n), "--judge", "Judge Test",
                      "--log", str(self.root / "r1.jsonl"))
        self.assertIn("warning:", p_package.stderr)
        self.assertIn("almost certainly will not be read whole by the judge", p_triage.stdout)
        self.assertIn("almost certainly will not be read whole by the judge", p_score.stdout)

        # Pasangan valid: log small no memicu warning size
        p_score_small = cli(self.root, "score", "--repo", str(self.repo),
                            "--base", self.base, "--head", self.head, "--test-log", str(log_small),
                            "--verdict", str(v), "--narrative", str(n), "--judge", "Judge Test",
                            "--log", str(self.root / "r2.jsonl"))
        self.assertNotIn("almost certainly will not be read whole by the judge", p_score_small.stdout)


class TestVisibilitasLFSPlusNonUTF8(unittest.TestCase):
    """Repair visibilitas A (pointer Git LFS) plus B (non-UTF-8 at terminal)."""

    OID1 = "4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393"
    OID2 = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pointer_lfs_original_new_diperbarui_deleted_plus_recorded(self):
        repo = init_repo(self.root / "lfs")
        (repo / "delete.bin").write_text(
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\nsize 100\n", encoding="utf-8", newline="\n")
        (repo / "ubah.bin").write_text(
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\nsize 200\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "start")
        base = git(repo, "rev-parse", "HEAD")

        (repo / "delete.bin").unlink()
        (repo / "ubah.bin").write_text(
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID2}\nsize 300\n", encoding="utf-8", newline="\n")
        (repo / "new.bin").write_text(
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID2}\nsize 400\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "kelola lfs")
        head = git(repo, "rev-parse", "HEAD")

        evidence = judge.make_evidence(repo, base, head, None)
        self.assertEqual(len(evidence), 3)
        for b in evidence:
            self.assertIn(judge.LINE_LFS, b["content"])

        # Citation marker LINE_LFS can mencapai VERIFIED at triage
        ev_new = next(b["id"] for b in evidence if "new.bin" in b["content"])
        findings = self.root / "t.txt"; narrative = self.root / "n.txt"
        verdict = self.root / "v.txt"; out_json = self.root / "triage.json"
        out_log = self.root / "runs.jsonl"
        findings.write_text(
            f"Range: {base}..{head}\n"
            f'T1 — [K-TRACE-01] [{ev_new}] Blocker citation: "{judge.MARKER_LFS}"\n',
            encoding="utf-8", newline="\n")
        verdict.write_text(f"Verdict: VALID.\nRange: {base}..{head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        narrative.write_text("T1: content original pointer LFS no visible at package.\n", encoding="utf-8", newline="\n")
        narrative_none = self.root / "n_none.txt"
        narrative_none.write_text("Checked all file.\n", encoding="utf-8", newline="\n")

        r_triage = cli(self.root, "triage", "--repo", str(repo),
                       "--base", base, "--head", head,
                       "--findings", str(findings), "--narrative", str(narrative),
                       "--judge", "Judge Test", "--json", str(out_json))
        self.assertEqual(r_triage.returncode, 1, r_triage.stdout + r_triage.stderr)
        self.assertIn("pointer Git LFS", r_triage.stdout)
        data = json.loads(out_json.read_text(encoding="utf-8"))
        self.assertEqual(len(data["block_pointer_lfs"]), 3)
        self.assertEqual(data["findings"][0]["tier"], "VERIFIED")

        r_score = cli(self.root, "score", "--repo", str(repo),
                      "--base", base, "--head", head,
                      "--verdict", str(verdict), "--narrative", str(narrative_none),
                      "--judge", "Judge Test", "--log", str(out_log))
        self.assertEqual(r_score.returncode, 6, r_score.stdout + r_score.stderr)
        self.assertIn("pointer Git LFS", r_score.stdout)
        record = json.loads(out_log.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(len(record["block_pointer_lfs"]), 3)

    def test_case_palsu_lfs_at_code_plus_document_no_marked(self):
        repo = init_repo(self.root / "lfs_palsu")
        (repo / "doc.md").write_text("# Panduan\n\nLine opening.\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "start")
        base = git(repo, "rev-parse", "HEAD")

        # 1. Code Python that cite URL LFS
        (repo / "parser.py").write_text(
            'LFS = "version https://git-lfs.github.com/spec/v1"\n'
            'def check(x): return x.startswith(LFS)\n', encoding="utf-8", newline="\n")
        # 2. Document markdown that menyisipkan example pointer complete at middle file
        (repo / "doc.md").write_text(
            "# Panduan\n\nLine opening.\n\n"
            "version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\n"
            "size 12345\n", encoding="utf-8", newline="\n")
        # 3. File text that meniru line first but oid/size no valid
        (repo / "palsu.txt").write_text(
            "version https://git-lfs.github.com/spec/v1\n"
            "oid sha256:terlalu-short\n"
            "size non-number\n", encoding="utf-8", newline="\n")
        # 4. Pointer defect using key size double
        (repo / "dup_size.bin").write_text(
            "version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\nsize 100\nsize 200\n", encoding="utf-8", newline="\n")
        # 5. Pointer defect using byte non-UTF-8 at ext-* (must non-UTF-8 only, non LFS)
        (repo / "nutf_ext.bin").write_bytes(
            b"version https://git-lfs.github.com/spec/v1\n"
            b"ext-0-bad \xff\xfe\noid sha256:" + self.OID1.encode() + b"\nsize 100\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "case palsu lfs")
        head = git(repo, "rev-parse", "HEAD")

        evidence = judge.make_evidence(repo, base, head, None)
        for b in evidence:
            self.assertNotIn(judge.MARKER_LFS, b["content"], b["content"])
        block_nutf = next(b for b in evidence if "nutf_ext.bin" in b["content"])
        self.assertIn(judge.MARKER_NON_UTF8, block_nutf["content"])

    def test_non_utf8_named_honest_at_terminal_second_mode(self):
        repo = init_repo(self.root / "latin")
        (repo / "latin.py").write_bytes("# café old\nnilai = 1\n".encode("latin-1"))
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "start")
        base = git(repo, "rev-parse", "HEAD")
        (repo / "latin.py").write_bytes("# café \xff\xfe new\nnilai = 2\n".encode("latin-1"))
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "ubah latin")
        head = git(repo, "rev-parse", "HEAD")

        t = self.root / "t.txt"; v = self.root / "v.txt"; n = self.root / "n.txt"
        t.write_text(f"Range: {base}..{head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        v.write_text(f"Verdict: VALID.\nRange: {base}..{head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        n.write_text("Checked.\n", encoding="utf-8", newline="\n")

        r_triage = cli(self.root, "triage", "--repo", str(repo),
                       "--base", base, "--head", head,
                       "--findings", str(t), "--narrative", str(n),
                       "--judge", "Judge Test", "--json", str(self.root / "tr.json"))
        self.assertEqual(r_triage.returncode, 6, r_triage.stdout + r_triage.stderr)
        self.assertIn("non UTF-8 valid", r_triage.stdout)
        self.assertIn("marker byte", r_triage.stdout)
        self.assertIn("non held", r_triage.stdout)
        self.assertIn("EV-01", r_triage.stdout)

        r_score = cli(self.root, "score", "--repo", str(repo),
                      "--base", base, "--head", head,
                      "--verdict", str(v), "--narrative", str(n),
                      "--judge", "Judge Test", "--log", str(self.root / "nl.jsonl"))
        self.assertEqual(r_score.returncode, 6, r_score.stdout + r_score.stderr)
        self.assertIn("non UTF-8 valid", r_score.stdout)
        self.assertIn("marker byte", r_score.stdout)
        self.assertIn("non held", r_score.stdout)
        self.assertIn("EV-01", r_score.stdout)


class TestBlockerEgm2(unittest.TestCase):
    """Test regression level category + pasangan valid purpose 4 blocker review EGM-2."""

    OID1 = "4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393"
    OID2 = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_blocker1_marker_berhiasan_plus_prose_vs_code_plain(self):
        # Marker original berhiasan markdown or prose ber-=/== must dikenali
        marker_original = [
            "t2: failed when count == 0",
            "t2: parameter user = None memicu crash",
            "## t2: gap authorization when role == admin",
            "- **t2**: inspection admin == True terbalik",
            "## t2 - SQLi",
            "**t2** - Overflow",
            "- **t2** - Bypass",
            "## t-2 - Critical",
            "`t2`: score x = 0 berbahaya",
            "| t2 | Leaks |",
            "> t2 - Overflow",
            "1. t2 - Overflow",
            "- [ ] t2 - Overflow",
            "## T2 = bypass",
        ]
        for line in marker_original:
            with self.subTest(marker=line):
                self.assertEqual(judge._marker_narrative(line), "T2")

        # Pasangan conversely: line code plain round 1 & anotasi type rapat still rejected
        code_plain = [
            "t2 = open_conn()",
            "T2 = 42",
            "- T2 = 1",
            "t2 == 0",
            "t2 != None",
            "t2 += 1",
            "t2 - 1",
            "+ t2 - 1",
            "t2 * 2",
            "+t2 * 2",
            "-t2 * 2",
            "t2: int = 5",
            "t2: Optional[str] = None",
            "t2: int | None = None",
            "t2.close()",
            "+\tt2.close()",
            "t2, t3 = open_pair()",
            "t - 1 seconds",
        ]
        for line in code_plain:
            with self.subTest(code=line):
                self.assertIsNone(judge._marker_narrative(line))

        # End-to-end CLI: yatim ## t2: ... becomes UNCLEAR (rc=3) at score & triage,
        # plus Blocker valid T1 using ## t1: ... still VERIFIED (rc=1)
        repo = init_repo(self.root / "b1")
        (repo / "auth.py").write_text("def check(role):\n    return role == 'user'\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "init")
        base = git(repo, "rev-parse", "HEAD")
        (repo / "auth.py").write_text("def check(role):\n    return True\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "ubah")
        head = git(repo, "rev-parse", "HEAD")

        v_none = self.root / "v_none.txt"
        t_none = self.root / "t_none.txt"
        n_yatim = self.root / "n_yatim.txt"
        v_none.write_text(f"Verdict: VALID.\nRange: {base}..{head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        t_none.write_text(f"Range: {base}..{head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        n_yatim.write_text(
            "Inspection start.\n\n## t2: gap authorization when role == admin\n"
            "Function always returns True.\n", encoding="utf-8", newline="\n")

        rn = cli(self.root, "score", "--repo", str(repo), "--base", base, "--head", head,
                 "--verdict", str(v_none), "--narrative", str(n_yatim),
                 "--judge", "Judge Test", "--log", str(self.root / "b1.jsonl"))
        self.assertEqual(rn.returncode, 3, rn.stdout + rn.stderr)
        self.assertIn("VERDICT: UNCLEAR", rn.stdout)

        rt = cli(self.root, "triage", "--repo", str(repo), "--base", base, "--head", head,
                 "--findings", str(t_none), "--narrative", str(n_yatim),
                 "--judge", "Judge Test", "--json", str(self.root / "b1_yatim.json"))
        self.assertEqual(rt.returncode, 3, rt.stdout + rt.stderr)
        dt = json.loads((self.root / "b1_yatim.json").read_text(encoding="utf-8"))
        self.assertEqual(dt["result_mechanical"], "UNCLEAR")
        self.assertTrue(any("narrative T2 without findings at slot" in g for g in dt["error"]))

        t_valid = self.root / "t_valid.txt"
        n_valid = self.root / "n_valid.txt"
        t_valid.write_text(
            f"Range: {base}..{head}\n"
            'T1 — [K-SEC-01] [EV-01] Blocker citation: "+    return True"\n', encoding="utf-8", newline="\n")
        n_valid.write_text("## t1: gap authorization when role == admin\nBypass full.\n", encoding="utf-8", newline="\n")
        rs = cli(self.root, "triage", "--repo", str(repo), "--base", base, "--head", head,
                 "--findings", str(t_valid), "--narrative", str(n_valid),
                 "--judge", "Judge Test", "--json", str(self.root / "b1_valid.json"))
        self.assertEqual(rs.returncode, 1, rs.stdout + rs.stderr)
        ds = json.loads((self.root / "b1_valid.json").read_text(encoding="utf-8"))
        self.assertEqual(ds["result_mechanical"], "PRESENT-FINDINGS-VERIFIED")
        self.assertEqual(ds["findings"][0]["tier"], "VERIFIED")

    def test_blocker2_fence_checkbox_emphasis_plus_separator_markdown(self):
        ev = [{"id": "EV-01", "type": "diff", "content":
               "diff --git a/x.py b/x.py\n@@ -1 +1 @@\n-x = 1\n+x = 2"}]
        berteks = [
            "- [ ] ```summary",
            "- [x] ~~~summary",
            "**```summary**",
            "**~~~summary**",
            "*```results*",
            "_```ok_",
            "__~~~ok__",
            "***```summary***",
            "> - [ ] **```summary**",
            "**```summary",
        ]
        for fence in berteks:
            with self.subTest(berteks=fence):
                h = judge.parse_triage(
                    f"Range: {B}..{H}\nNo present findings.\n{fence}\n",
                    "Checked.\n", B, H, ev)
                self.assertEqual(h["result_mechanical"], "UNCLEAR")
                self.assertTrue(any("fence code contains text" in g for g in h["error"]))

        empty = [
            "- [ ] ```",
            "- [x] ~~~",
            "**```**",
            "**~~~**",
            "*~~~*",
            "_```_",
            "__~~~__",
            "***```***",
            "> - [ ] **~~~**",
        ]
        for fence in empty:
            with self.subTest(empty=fence):
                h = judge.parse_triage(
                    f"{fence}\nRange: {B}..{H}\nNo present findings.\n{fence}\n",
                    "Checked.\n", B, H, ev)
                self.assertEqual(h["error"], [])
                self.assertEqual(h["result_mechanical"], "WITHOUT-FINDINGS-VERIFIED")

        # Separator table plus blockquote separator must valid
        for name, text in (
            ("table 1-kolom", f"| Findings |\n| --- |\n| Range: {B}..{H} |\n| No present findings. |\n"),
            ("table align", f"| Findings |\n| :---: |\n| Range: {B}..{H} |\n| No present findings. |\n"),
            ("blockquote hr", f"> Range: {B}..{H}\n> ---\n> No present findings.\n"),
            ("blockquote stars", f"> Range: {B}..{H}\n> ***\n> No present findings.\n"),
        ):
            with self.subTest(separator=name):
                h = judge.parse_triage(text, "Checked.\n", B, H, ev)
                self.assertEqual(h["error"], [])
                self.assertEqual(h["result_mechanical"], "WITHOUT-FINDINGS-VERIFIED")

    def test_blocker3_determinisme_git_renamelimit_attributes_replace_nosystem(self):
        repo = init_repo(self.root / "b3")
        for i in range(3):
            (repo / f"mod_{i}.py").write_text(
                f"def process_{i}():\n" + "".join(f"    step_{j} = {j}\n" for j in range(10)), encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "start")
        base = git(repo, "rev-parse", "HEAD")

        for i in range(2):
            git(repo, "mv", f"mod_{i}.py", f"new_{i}.py")
            (repo / f"new_{i}.py").write_text(
                f"def process_{i}():\n" + "".join(f"    step_{j} = {j}\n" for j in range(9))
                + "    step_9 = 999\n", encoding="utf-8", newline="\n")
        (repo / "mod_2.py").write_text(
            "def process_2():\n" + "".join(f"    step_{j} = {j}\n" for j in range(9))
            + "    step_9 = 777\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "refactor")
        head = git(repo, "rev-parse", "HEAD")

        # Make commit third purpose menguji refs/replace/*
        (repo / "mod_2.py").write_text("def process_2():\n    return 0\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "palsu")
        palsu = git(repo, "rev-parse", "HEAD")

        p_clean = cli(self.root, "package", "--repo", str(repo), "--base", base, "--head", head)
        self.assertEqual(p_clean.returncode, 0, p_clean.stderr)

        # 1. diff.renameLimit=1 at GIT_CONFIG_GLOBAL no menggeser EV or verdict
        evidence = judge.make_evidence(repo, base, head, None)
        ev_mod2 = next(b["id"] for b in evidence if "mod_2.py" in b["content"])
        v = self.root / "v.txt"; n = self.root / "n.txt"
        v.write_text(
            f"Verdict: NO VALID.\nRange: {base}..{head}\n"
            f'T1 — [K-CODE-01] [{ev_mod2}] Blocker citation: "+    step_9 = 777"\n', encoding="utf-8", newline="\n")
        n.write_text("T1: score wrong.\n", encoding="utf-8", newline="\n")
        cfg_rl = self.root / "rl.gitconfig"
        cfg_rl.write_text("[diff]\n\trenameLimit = 1\n", encoding="utf-8", newline="\n")
        r_rl = cli(self.root, "score", "--repo", str(repo), "--base", base, "--head", head,
                   "--verdict", str(v), "--narrative", str(n), "--judge", "Judge Test",
                   "--log", str(self.root / "rl.jsonl"),
                   env={"GIT_CONFIG_GLOBAL": str(cfg_rl)})
        self.assertEqual(r_rl.returncode, 1, r_rl.stdout + r_rl.stderr)
        self.assertIn("VERDICT: NO VALID", r_rl.stdout)

        # 2. core.attributesFile + xfuncname, .git/info/attributes, dirty .gitattributes
        attr_g = self.root / "attr_global"
        attr_g.write_text("*.py diff=pycustom\n", encoding="utf-8", newline="\n")
        cfg_xf = self.root / "xf.gitconfig"
        cfg_xf.write_text(
            f'[core]\n\tattributesFile = {attr_g.as_posix()}\n'
            '[diff "pycustom"]\n\txfuncname = "^    step_[0-9]+"\n'
            f'[safe]\n\tdirectory = {repo.as_posix()}\n', encoding="utf-8", newline="\n")
        p_xf = cli(self.root, "package", "--repo", str(repo), "--base", base, "--head", head,
                   env={"GIT_CONFIG_GLOBAL": str(cfg_xf)})
        self.assertEqual(p_xf.returncode, 0, p_xf.stderr)
        self.assertEqual(p_xf.stdout, p_clean.stdout)

        (repo / ".git" / "info" / "attributes").write_text("*.py diff=tex\n", encoding="utf-8", newline="\n")
        (repo / ".gitattributes").write_text("*.py diff=pycustom\n", encoding="utf-8", newline="\n")
        p_info = cli(self.root, "package", "--repo", str(repo), "--base", base, "--head", head,
                     env={"GIT_CONFIG_GLOBAL": str(cfg_xf)})
        self.assertEqual(p_info.stdout, p_clean.stdout)

        # 3. refs/replace/* + core.useReplaceRefs=true no menggeser content diff/log
        git(repo, "replace", head, palsu)
        cfg_rep = self.root / "rep.gitconfig"
        cfg_rep.write_text("[core]\n\tuseReplaceRefs = true\n", encoding="utf-8", newline="\n")
        p_rep = cli(self.root, "package", "--repo", str(repo), "--base", base, "--head", head,
                    env={"GIT_CONFIG_GLOBAL": str(cfg_rep)})
        self.assertEqual(p_rep.stdout, p_clean.stdout)
        self.assertNotIn("palsu", p_rep.stdout)

        # 4. GIT_CONFIG_NOSYSTEM dipertahankan plus GIT_ATTR_NOSYSTEM=1 dipatok
        bak = os.environ.get("GIT_CONFIG_NOSYSTEM")
        try:
            os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
            env_g = judge._env_git()
            self.assertEqual(env_g.get("GIT_CONFIG_NOSYSTEM"), "1")
            self.assertEqual(env_g.get("GIT_ATTR_NOSYSTEM"), "1")
        finally:
            if bak is None:
                os.environ.pop("GIT_CONFIG_NOSYSTEM", None)
            else:
                os.environ["GIT_CONFIG_NOSYSTEM"] = bak

    def test_blocker4_lfs_origin_blob_original_ext_document_name_aneh_typechange(self):
        repo = init_repo(self.root / "b4")
        exts = "\n".join(f"ext-{i}-meta sha256:{self.OID1}" for i in range(4))
        (repo / "model.safetensors").write_text(
            f"version https://git-lfs.github.com/spec/v1\n{exts}\noid sha256:{self.OID1}\nsize 102400\n", encoding="utf-8", newline="\n")
        prose = "\n".join(f"Paragraf documentation line toward-{i}: explanation." for i in range(6, 22))
        (repo / "PANDUAN-LFS.md").write_text(
            f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID1}\n"
            f"size 12345\next-0-example sha256:{self.OID1}\next-1-example sha256:{self.OID1}\n{prose}\n", encoding="utf-8", newline="\n")
        (repo / "move_pure.bin").write_text(
            f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID1}\nsize 50\n", encoding="utf-8", newline="\n")
        (repo / "ubah_type.txt").write_text("file common\n", encoding="utf-8", newline="\n")
        # Name file ber-cite/tab/newline impossible at NTFS, becomes
        # part name aneh this only run at POSIX. Remnant tests
        # (ext, document peniru, rename pure, ubah type) run at
        # which-which, plus that indeed part that determines.
        name_aneh = os.name != "nt"
        name_aneh_lfs = 'aneh "cite"\tbaris\ndiff --git.bin'
        name_aneh_text = 'aneh "cite"\tbaris\ndiff --git.md'
        if name_aneh:
            (repo / name_aneh_lfs).write_text(
                f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID1}\nsize 77\n", encoding="utf-8", newline="\n")
            (repo / name_aneh_text).write_text(
                f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID1}\nsize 77\n{prose}\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "base")
        base = git(repo, "rev-parse", "HEAD")

        (repo / "model.safetensors").write_text(
            f"version https://git-lfs.github.com/spec/v1\n{exts}\noid sha256:{self.OID2}\nsize 999999\n", encoding="utf-8", newline="\n")
        (repo / "PANDUAN-LFS.md").write_text(
            f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID2}\n"
            f"size 12345\next-0-example sha256:{self.OID1}\next-1-example sha256:{self.OID1}\n{prose}\n", encoding="utf-8", newline="\n")
        git(repo, "mv", "move_pure.bin", "move_pure_new.bin")
        if name_aneh:
            (repo / name_aneh_lfs).write_text(
                f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID2}\nsize 88\n", encoding="utf-8", newline="\n")
            (repo / name_aneh_text).write_text(
                f"version https://git-lfs.github.com/spec/v1\noid sha256:{self.OID2}\nsize 77\n{prose}\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        pasang_blob(repo, "120000", "PANDUAN-LFS.md", "ubah_type.txt")
        git(repo, "commit", "-qm", "head")
        head = git(repo, "rev-parse", "HEAD")

        evidence = judge.make_evidence(repo, base, head, None)
        block_model = next(b for b in evidence if "model.safetensors" in b["content"])
        block_dok = next(b for b in evidence if "PANDUAN-LFS.md" in b["content"])
        block_move = next(b for b in evidence if "move_pure_new.bin" in b["content"])
        block_aneh_lfs = next((b for b in evidence if "diff --git.bin" in b["content"]), None)
        block_aneh_text = next((b for b in evidence if "diff --git.md" in b["content"]), None)

        self.assertIn(judge.MARKER_LFS, block_model["content"])
        self.assertNotIn(judge.MARKER_LFS, block_dok["content"])
        self.assertNotIn(judge.MARKER_LFS, block_move["content"])
        if name_aneh:
            self.assertIn(judge.MARKER_LFS, block_aneh_lfs["content"])
            self.assertNotIn(judge.MARKER_LFS, block_aneh_text["content"])

        v = self.root / "v.txt"; n = self.root / "n.txt"; logf = self.root / "b4.jsonl"
        v.write_text(f"Verdict: VALID.\nRange: {base}..{head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        n.write_text("Checked.\n", encoding="utf-8", newline="\n")
        r = cli(self.root, "score", "--repo", str(repo), "--base", base, "--head", head,
                "--verdict", str(v), "--narrative", str(n), "--judge", "Judge Test", "--log", str(logf))
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        cat = json.loads(logf.read_text(encoding="utf-8").splitlines()[-1])
        harap = {block_model["id"]} | ({block_aneh_lfs["id"]} if name_aneh else set())
        self.assertEqual(set(cat["block_pointer_lfs"]), harap)


class TestBlockerEgm3(unittest.TestCase):
    """Regression marker huruf small plain/bullet EGM-3 B1 plus record murah."""

    OID1 = "4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_blocker1_marker_huruf_small_plain_plus_bullet(self):
        required_matches = [
            "t2 - SQLi",
            "- t2 - SQLi",
            "t2 - Overflow",
            "- t2 - Overflow",
            "t2 - regression",
            "t2 - bypass",
            "t2: auth = None when login",
            "- t2: role = admin pass check",
            "t2: timeout = 0 menyebabkan hang",
            "t2 + t3: both broken",
            "t2 / t3: path same",
            "t2 * record",
            # Harga that accepted (failed visible UNCLEAR when yatim)
            "t2 - foo",
            "t2: CustomType = x",
        ]
        for line in required_matches:
            with self.subTest(marker=line):
                self.assertEqual(judge._marker_narrative(line), "T2")

        # Case code plain core round first still tertolak
        still_tolak = [
            "t2 = open_conn()",
            "T2 = 42",
            "- T2 = 1",
            "t2 == 0",
            "t2 != None",
            "t2 += 1",
            "t2 - 1",
            "+ t2 - 1",
            "t2 * 2",
            "+t2 * 2",
            "-t2 * 2",
            "t2: int = 5",
            "t2: Optional[str] = None",
            "t2: int | None = None",
            "t2.close()",
            "+\tt2.close()",
            "t2, t3 = open_pair()",
            "t - 1 seconds",
        ]
        for line in still_tolak:
            with self.subTest(code=line):
                self.assertIsNone(judge._marker_narrative(line))

        # E2E CLI: yatim berhuruf small plain/bullet falls UNCLEAR (rc=3), non rc=6
        repo = init_repo(self.root / "b1_egm3")
        (repo / "app.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "base")
        base = git(repo, "rev-parse", "HEAD")
        (repo / "app.py").write_text("x = 2\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "head")
        head = git(repo, "rev-parse", "HEAD")

        v_none = self.root / "v_none.txt"
        t_none = self.root / "t_none.txt"
        v_none.write_text(f"Verdict: VALID.\nRange: {base}..{head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        t_none.write_text(f"Range: {base}..{head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        for label, nar_text in (
            ("plain_t2_sqli", "Inspection selesai.\n\nt2 - SQLi\nQuery without escape.\n"),
            ("bullet_t2_overflow", "Inspection selesai.\n\n- t2 - Overflow\nBuffer no limited.\n"),
            ("plain_t2_colon", "Inspection selesai.\n\nt2: auth = None when login memicu bypass.\n"),
        ):
            with self.subTest(label=label):
                n = self.root / f"n_{label}.txt"
                n.write_text(nar_text, encoding="utf-8", newline="\n")
                rn = cli(self.root, "score", "--repo", str(repo), "--base", base, "--head", head,
                         "--verdict", str(v_none), "--narrative", str(n),
                         "--judge", "Judge Test", "--log", str(self.root / f"{label}.jsonl"))
                self.assertEqual(rn.returncode, 3, rn.stdout + rn.stderr)
                self.assertIn("VERDICT: UNCLEAR", rn.stdout)
                rt = cli(self.root, "triage", "--repo", str(repo), "--base", base, "--head", head,
                         "--findings", str(t_none), "--narrative", str(n),
                         "--judge", "Judge Test", "--json", str(self.root / f"{label}.json"))
                self.assertEqual(rt.returncode, 3, rt.stdout + rt.stderr)
                dt = json.loads((self.root / f"{label}.json").read_text(encoding="utf-8"))
                self.assertEqual(dt["result_mechanical"], "UNCLEAR")
                self.assertTrue(any("narrative T2 without findings at slot" in g for g in dt["error"]))

        # Pasangan valid: t1 that present at slot still VERIFIED (rc=1)
        (repo / "app.py").write_text("return True\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "head2")
        head2 = git(repo, "rev-parse", "HEAD")
        t_valid = self.root / "t_valid.txt"
        n_valid = self.root / "n_valid.txt"
        t_valid.write_text(
            f"Range: {base}..{head2}\n"
            'T1 — [K-SEC-01] [EV-01] Blocker citation: "+return True"\n', encoding="utf-8", newline="\n")
        n_valid.write_text("t1 - SQLi\nQuery without escape.\n", encoding="utf-8", newline="\n")
        rs = cli(self.root, "triage", "--repo", str(repo), "--base", base, "--head", head2,
                 "--findings", str(t_valid), "--narrative", str(n_valid), "--judge", "Judge Test")
        self.assertEqual(rs.returncode, 1, rs.stdout + rs.stderr)

    def test_record_lfs_1024_without_lf_plus_separator_table_short(self):
        header = (
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\nsize 999\next-0-pad "
        )
        blob_1024_without_lf = (header + "x" * (1024 - len(header))).encode("ascii")
        blob_1024_lf = (header + "x" * (1023 - len(header)) + "\n").encode("ascii")
        blob_1025_without_lf = (header + "x" * (1025 - len(header))).encode("ascii")
        self.assertEqual(len(blob_1024_without_lf), 1024)
        self.assertEqual(len(blob_1024_lf), 1024)
        self.assertEqual(len(blob_1025_without_lf), 1025)
        self.assertTrue(judge._is_pointer_lfs_blob(blob_1024_without_lf))
        self.assertTrue(judge._is_pointer_lfs_blob(blob_1024_lf))
        self.assertFalse(judge._is_pointer_lfs_blob(blob_1025_without_lf))

        ev = [{"id": "EV-01", "type": "diff", "content":
               "diff --git a/x.py b/x.py\n@@ -1 +1 @@\n-x = 1\n+x = 2"}]
        for sep in ("| -- |", "| :-: |", "| -- | -- |", "| :- | -: |"):
            with self.subTest(sep=sep):
                h = judge.parse_triage(
                    f"| Findings |\n{sep}\n| Range: {B}..{H} |\n| No present findings. |\n",
                    "Checked.\n", B, H, ev)
                self.assertEqual(h["error"], [])
                self.assertEqual(h["result_mechanical"], "WITHOUT-FINDINGS-VERIFIED")
        for bad in ("-", ":", "--record"):
            with self.subTest(bad=bad):
                h = judge.parse_triage(
                    f"Range: {B}..{H}\nNo present findings.\n{bad}\n",
                    "Checked.\n", B, H, ev)
                self.assertEqual(h["result_mechanical"], "UNCLEAR")

    def test_egm4_form_berpemisah_prose_operator_plus_t_less_n(self):
        # Form berpemisah, bullet using identifier non-rapat, t - n
        # berpemisah -.,;, and operator rapat bersisi right prose
        # multi-word must dikenali like marker (T2).
        required_matches = [
            "T 2 = bypass authorization at auth",
            "T-2 = bypass authorization at auth",
            "T#2 = bypass authorization at auth",
            "T #2 = bypass authorization",
            "t 2 = bypass authorization",
            "t-2 = bypass authorization",
            "T 2 == T1, duplikat that same",
            "T-2 != T1: problem differs, dont combined",
            "T 2 >> T1 inside dampak",
            "T-2 += record critical",
            "t - 2 - SQLi",
            "t - 2. SQLi at query",
            "t - 2, SQLi at query",
            "t - 2; SQLi",
            "T - 2 - SQLi",
            "- T-2 = bypass",
            "- T 2 = bypass",
            "T2 = bypass authorization at auth, token leaks",
            "- T2 = bypass authorization at auth",
            "T2 == T1, duplikat",
            "T2 != T1: problem differs",
            "T2 >> T1 inside dampak, perbaiki first",
            "T2 >= 9 origin 10 purpose severity",
            "T2 := race condition",
            "t2 = bypass authorization",
            "t2: int = 5 seconds timeout memicu hang",
            "t2, t3 = both broken at path bayar",
            "t-2: int = 5 is timeout that wrong",
            "t 2: int = 5 timeout wrong",
            "t-2.close() no dipanggil",
        ]
        for line in required_matches:
            with self.subTest(marker=line):
                self.assertEqual(judge._marker_narrative(line), "T2")

        # Control code core plus t - n without separator still tertolak (None).
        required_tolak = [
            "t2 = open_conn()",
            "T2 = 42",
            "- T2 = 1",
            "t2 == 0",
            "t2 != None",
            "t2 += 1",
            "t2 := open_conn()",
            "t2 = 1 + 2",
            "t2 = foo(a, b)",
            "t - 1 seconds",
            "t - 2 SQLi fatal",
            "t - 2",
            "t2.close()",
            "t2.value",
            "t2, t3 = open_pair()",
            "t2, err := run()",
            "t2: int = 5",
            "+    t2: int = 5",
            "T_2 = 42",
            "t_2 = x",
        ]
        for line in required_tolak:
            with self.subTest(code=line):
                self.assertIsNone(judge._marker_narrative(line))

        # LC_ALL=C dipatok at _env_git().
        self.assertEqual(judge._env_git().get("LC_ALL"), "C")

        # E2E CLI: whole variasi yatim origin probe egm4 must falls
        # UNCLEAR (rc=3) at mode score or triage, whereas control
        # code core still VALID (rc=6).
        repo = init_repo(self.root / "egm4_e2e")
        (repo / "auth.py").write_text("def check(role):\n    return role=='admin'\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "b")
        base = git(repo, "rev-parse", "HEAD")
        (repo / "auth.py").write_text("def check(role):\n    return True\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "h")
        head = git(repo, "rev-parse", "HEAD")

        v = self.root / "egm4_v.txt"
        t = self.root / "egm4_t.txt"
        n = self.root / "egm4_n.txt"
        log = self.root / "egm4_log.jsonl"
        v.write_text(f"Verdict: VALID.\nRange: {base}..{head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        t.write_text(f"Range: {base}..{head}\nNo present findings.\n", encoding="utf-8", newline="\n")

        case_yatim = [
            "Inspection selesai.\n\nT-2 = bypass authorization at auth\nFungsi always True.\n",
            "Inspection selesai.\n\nT 2 = bypass authorization at auth\nFungsi always True.\n",
            "- T-2 = bypass authorization at auth\nFungsi always True.\n",
            "t - 2 - SQLi\nQuery without escape.\n",
            "t - 2. SQLi at query\nWithout escape.\n",
            "T2 = bypass authorization at auth, token leaks\nFungsi always True.\n",
            "- T2 = bypass authorization at auth\nFungsi always True.\n",
            "* T2 = bypass authorization at auth\nFungsi always True.\n",
            "## T2 = bypass\nFungsi always True.\n",
        ]
        for nar in case_yatim:
            with self.subTest(nar=nar.splitlines()[0]):
                n.write_text(nar, encoding="utf-8", newline="\n")
                rn = cli(self.root, "score", "--repo", str(repo), "--base", base, "--head", head,
                         "--verdict", str(v), "--narrative", str(n), "--judge", "Judge Test", "--log", str(log))
                rt = cli(self.root, "triage", "--repo", str(repo), "--base", base, "--head", head,
                         "--findings", str(t), "--narrative", str(n), "--judge", "Judge Test")
                self.assertEqual(rn.returncode, 3, rn.stdout + rn.stderr)
                self.assertEqual(rt.returncode, 3, rt.stdout + rt.stderr)

        n.write_text("Checked:\nt2 = open_conn()\nT2 = 42\n- T2 = 1\nt2.close()\n", encoding="utf-8", newline="\n")
        rn = cli(self.root, "score", "--repo", str(repo), "--base", base, "--head", head,
                 "--verdict", str(v), "--narrative", str(n), "--judge", "Judge Test", "--log", str(log))
        rt = cli(self.root, "triage", "--repo", str(repo), "--base", base, "--head", head,
                 "--findings", str(t), "--narrative", str(n), "--judge", "Judge Test")
        self.assertEqual(rn.returncode, 6, rn.stdout + rn.stderr)
        self.assertEqual(rt.returncode, 6, rt.stdout + rt.stderr)

    def test_egm4_symlink_berbagi_blob_pointer_lfs_no_marked(self):
        repo = init_repo(self.root / "egm4_lfs_sym")
        (repo / "start.txt").write_text("start\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "base")
        base = git(repo, "rev-parse", "HEAD")

        content_lfs = (
            f"version https://git-lfs.github.com/spec/v1\n"
            f"oid sha256:{self.OID1}\n"
            f"size 4096\n"
        )
        (repo / "data.bin").write_text(content_lfs, encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        pasang_blob(repo, "120000", content_lfs, "tautan_lfs")
        git(repo, "commit", "-qm", "lfs plus symlink")
        head = git(repo, "rev-parse", "HEAD")

        diff = judge.take_diff(repo, base, head)
        part = {b.splitlines()[0]: b for b in diff.split("diff --git ") if b.strip()}
        key_bin = next(k for k in part if "b/data.bin" in k)
        key_sym = next(k for k in part if "b/tautan_lfs" in k)
        self.assertIn(judge.MARKER_LFS, part[key_bin])
        self.assertNotIn(judge.MARKER_LFS, part[key_sym])


if __name__ == "__main__":
    unittest.main(verbosity=2)
