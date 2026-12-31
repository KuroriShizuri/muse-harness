#!/usr/bin/env python3
"""Baterai ramping: core parser, citation, git range real, override, log.

Run: python3 -m unittest discover -s tests -v   (alternatively file this directly)
Each test git membangun repo sungguhan at directory while; no
present fixture diff that diketik tangan purpose path git.
"""

import hashlib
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
ENV = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example",
       "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example",
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True,
                          capture_output=True, text=True, encoding="utf-8", env=ENV).stdout.strip()


def make_repo(root):
    """Repo two commit: hunk code, hunk second file same, file binary."""
    repo = Path(root) / "repo"; repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    (repo / "count.py").write_text(
        "def rata(xs):\n    return sum(xs) / len(xs)\n\n\n"
        + "\n".join(f"# pengisi {i}" for i in range(20))
        + "\n\n\ndef sapa(name):\n    return 'halo'\n", encoding="utf-8", newline="\n")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "start")
    base = git(repo, "rev-parse", "HEAD")
    content = (repo / "count.py").read_text(encoding="utf-8")
    content = content.replace("    return sum(xs) / len(xs)",
                      "    total = sum(xs)\n    return total / len(xs)")
    content = content.replace("    return 'halo'", '    return f"halo {name}"')
    (repo / "count.py").write_text(content, encoding="utf-8", newline="\n")
    (repo / "data.bin").write_bytes(bytes(range(256)))
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "rata plus sapa")
    return repo, base, git(repo, "rev-parse", "HEAD")


class Dasar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo, self.base, self.head = make_repo(self.tmp.name)
        self.evidence = judge.make_evidence(self.repo, self.base, self.head, None)
        self.header = f"Range: {self.base}..{self.head}\n"

    def tearDown(self):
        self.tmp.cleanup()

    def parse(self, verdict, narrative="T1: jelas. T2: jelas. T3: jelas.\n"):
        return judge.parse_verdict(verdict, narrative, self.base, self.head, self.evidence)

    def cli(self, *a, cwd=None, env=None):
        return subprocess.run([sys.executable, str(JUDGE), *a], capture_output=True,
                              text=True, encoding="utf-8", env={**ENV, **(env or {})},
                              cwd=cwd or self.tmp.name)

    def ev_contains(self, fragment):
        return next(b["id"] for b in self.evidence if fragment in b["content"])


class TestGit(Dasar):
    def test_hunk_plus_binary_becomes_block(self):
        # two hunk count.py + one part binary without hunk
        self.assertEqual(len(self.evidence), 3)
        self.assertTrue(any("Binary files" in b["content"] for b in self.evidence))

    def test_tree_work_dirty_no_read(self):
        (self.repo / "count.py").write_text("RACUN tree work\n", encoding="utf-8", newline="\n")
        (self.repo / "new.py").write_text("RACUN not_yet commit\n", encoding="utf-8", newline="\n")
        evidence = judge.make_evidence(self.repo, self.base, self.head, None)
        self.assertNotIn("RACUN", "\n".join(b["content"] for b in evidence))
        self.assertEqual([b["content"] for b in evidence], [b["content"] for b in self.evidence])

    def test_rev_short_plus_ref(self):
        b, h = judge.finish_range(self.repo, self.base[:8], "main")
        self.assertEqual((b, h), (self.base, self.head))

    def test_diff_empty_plus_rev_bad_rejected(self):
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "empty")
        empty = git(self.repo, "rev-parse", "HEAD")
        r = self.cli("package", "--repo", str(self.repo), "--base", self.head, "--head", empty)
        self.assertEqual(r.returncode, 2)
        r = self.cli("package", "--repo", str(self.repo), "--base", "no-present", "--head", self.head)
        self.assertEqual(r.returncode, 2)

    def test_prompt_whole_without_potong(self):
        r = self.cli("package", "--repo", str(self.repo), "--base", self.base, "--head", self.head)
        self.assertEqual(r.returncode, 0)
        for required in ("START PACKAGE", "END PACKAGE", f"Range: {self.base}..{self.head}",
                      "K-CODE-01", "CONTENT-EVIDENCE EV-01", "rata plus sapa", "Binary files"):
            self.assertIn(required, r.stdout)
        self.assertNotIn("K-CONF-01", r.stdout)


class TestParser(Dasar):
    def findings(self, severity="Blocker", criteria="K-CODE-01"):
        ev = self.ev_contains("return total / len(xs)")
        return f'T1 — [{criteria}] [{ev}] {severity} citation: "+    return total / len(xs)"\n'

    def test_valid_none(self):
        v, *_ = self.parse(f"Verdict: VALID.\n{self.header}No present findings.\n",
                          "Checked: diff plus tests.\n")
        self.assertEqual(v, "VALID")

    def test_blocker_lowers_no_valid(self):
        v, _, t, g = self.parse(f"Verdict: NO VALID.\n{self.header}{self.findings()}")
        self.assertEqual((v, len(t), g), ("NO VALID", 1, []))

    def test_minor_only_still_valid(self):
        v, *_ = self.parse(f"Verdict: VALID.\n{self.header}{self.findings('Minor', 'K-DOC-02')}")
        self.assertEqual(v, "VALID")

    def test_blocker_menang_above_prose_plus_verdict_bohong(self):
        v, _, _, g = self.parse(
            f"Verdict: VALID.\n{self.header}{self.findings()}Semoga membantu!\n")
        self.assertEqual(v, "NO VALID")
        self.assertGreaterEqual(len(g), 2)  # prose + verdict non matches still recorded

    def test_prose_without_blocker_unclear(self):
        for jahat in ("## Summary\n", "- T1 blocker\n", "SELESAI\n",
                      '{"verdict": "VALID"}\n', "No present findings. Bagus!\n"):
            v, *_ = self.parse(f"Verdict: VALID.\n{self.header}{jahat}")
            self.assertEqual(v, "UNCLEAR", jahat)

    def test_slot_missing_alternatively_wrong(self):
        case = [
            f"{self.header}No present findings.\n",                                  # without verdict
            "Verdict: VALID.\nNo present findings.\n",                               # without range
            f"Verdict: VALID.\nRange: {'0'*40}..{self.head}\nNo present findings.\n",
            f"Verdict: VALID.\n{self.header}",                                    # without none/findings
            f"Verdict: NO VALID.\n{self.header}No present findings.\n",           # verdict bohong
            f"Verdict: VALID\n{self.header}No present findings.\n",                  # titik missing
            "",
        ]
        for k in case:
            self.assertEqual(self.parse(k)[0], "UNCLEAR", k)

    def test_findings_broken(self):
        ev = self.ev_contains("return total")
        case = [
            f'T2 — [K-CODE-01] [{ev}] Blocker citation: "+    return total / len(xs)"\n',
            f'T1 — [K-FABRICATED] [{ev}] Blocker citation: "+    return total / len(xs)"\n',
            'T1 — [K-CODE-01] [EV-99] Blocker citation: "+    return total / len(xs)"\n',
            f"T1 — [K-CODE-01] [{ev}] Blocker\n",                               # without citation
            f'T1 - [K-CODE-01] [{ev}] Blocker citation: "+    return total / len(xs)"\n',
            f'T1 — [K-CODE-01] [{ev}] Critical citation: "+    return total / len(xs)"\n',
            f'T1 — [K-CODE-01] [{ev}] Blocker citation: "+    return total / len(xs)" parah\n',
        ]
        for k in case:
            self.assertEqual(self.parse(f"Verdict: NO VALID.\n{self.header}{k}")[0],
                             "UNCLEAR", k)

    def test_narrative_required_per_id(self):
        v, *_ = self.parse(f"Verdict: NO VALID.\n{self.header}{self.findings()}", "empty id\n")
        self.assertEqual(v, "NO VALID")  # blocker resmi still menang...
        v, _, _, g = self.parse(f"Verdict: VALID.\n{self.header}{self.findings('Minor')}", "\n")
        self.assertEqual(v, "UNCLEAR"); self.assertTrue(g)

    def test_none_bercampur_findings(self):
        v, *_ = self.parse(f"Verdict: VALID.\n{self.header}No present findings.\n{self.findings('Minor')}")
        self.assertEqual(v, "UNCLEAR")

    def test_duplikat_exactly_rejected(self):
        t = self.findings("Minor")
        v, *_ = self.parse(f"Verdict: VALID.\n{self.header}{t}{t.replace('T1', 'T2', 1)}")
        self.assertEqual(v, "UNCLEAR")


class TestCitation(Dasar):
    def one(self, ev, citation_raw, severity="Blocker"):
        return self.parse(f"Verdict: NO VALID.\n{self.header}"
                         f'T1 — [K-CODE-01] [{ev}] {severity} citation: "{citation_raw}"\n')

    def test_fabricated_plus_block_other_plus_message_commit(self):
        ev1 = self.ev_contains("return total")
        self.assertEqual(self.one(ev1, "+    return total / (len(xs) or 1)")[0], "UNCLEAR")
        self.assertEqual(self.one(ev1, 'return f\\"halo {name}\\"')[0], "UNCLEAR")  # hunk other
        self.assertEqual(self.one(ev1, "rata plus sapa")[0], "UNCLEAR")              # message commit

    def test_menyeberang_hunk_failed(self):
        ev1 = self.ev_contains("return total")
        gabungan = "+    return total / len(xs)\\n" + '    return f"halo {name}"'.replace('"', '\\"')
        self.assertEqual(self.one(ev1, gabungan)[0], "UNCLEAR")

    def test_long_minimum(self):
        ev1 = self.ev_contains("return total")
        self.assertEqual(self.one(ev1, "total")[0], "UNCLEAR")       # 5 non-spasi
        self.assertEqual(self.one(ev1, "t o t a l / l")[0], "UNCLEAR")

    def test_escape_cite_double(self):
        ev = self.ev_contains("halo {name}")
        v, _, t, g = self.one(ev, '+    return f\\"halo {name}\\"')
        self.assertEqual((v, g), ("NO VALID", []))
        self.assertEqual(t[0]["citation"], ['+    return f"halo {name}"'])

    def test_no_unique_then_unique_using_neighbor(self):
        # repo special: line same two times inside one hunk
        repo = Path(self.tmp.name) / "double"; repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        (repo / "a.py").write_text("x = 1\n", encoding="utf-8", newline="\n"); git(repo, "add", "-A"); git(repo, "commit", "-qm", "a")
        base = git(repo, "rev-parse", "HEAD")
        (repo / "a.py").write_text("x = 1\nprint(score)\ny = 2\nprint(score)\nz = 3\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "b")
        head = git(repo, "rev-parse", "HEAD")
        evidence = judge.make_evidence(repo, base, head, None)
        header = f"Range: {base}..{head}\n"
        def coba(k):
            return judge.parse_verdict(
                f'Verdict: NO VALID.\n{header}T1 — [K-CODE-01] [EV-01] Blocker citation: "{k}"\n',
                "T1: double.\n", base, head, evidence)[0]
        self.assertEqual(coba("+print(score)"), "UNCLEAR")
        self.assertEqual(coba("+y = 2\\n+print(score)"), "NO VALID")

    def test_log_test_can_cited_plus_must_consistently(self):
        log = Path(self.tmp.name) / "test.log"
        log.write_text("RAN=10 PASS=9 FAIL=0 SKIP=0\n", encoding="utf-8", newline="\n")
        evidence = judge.make_evidence(self.repo, self.base, self.head, log)
        ev = evidence[-1]["id"]
        v, *_ = judge.parse_verdict(
            f'Verdict: NO VALID.\n{self.header}T1 — [K-TEST-03] [{ev}] Blocker '
            'citation: "RAN=10 PASS=9 FAIL=0 SKIP=0"\n',
            "T1: 9+0+0 non 10.\n", self.base, self.head, evidence)
        self.assertEqual(v, "NO VALID")
        # lupa menyertakan log test that same when menilai -> UNCLEAR, non pass
        v, _, _, g = self.parse(
            f'Verdict: NO VALID.\n{self.header}T1 — [K-TEST-03] [{ev}] Blocker '
            'citation: "RAN=10 PASS=9 FAIL=0 SKIP=0"\n')
        self.assertEqual(v, "UNCLEAR")


class TestCLI(Dasar):
    def write_judge(self, verdict, narrative="T1: basket empty makes ZeroDivisionError.\n"):
        v = Path(self.tmp.name) / "v.txt"; n = Path(self.tmp.name) / "n.txt"
        v.write_text(verdict, encoding="utf-8", newline="\n"); n.write_text(narrative, encoding="utf-8", newline="\n"); return v, n

    def score(self, v, n, *ekstra):
        return self.cli("score", "--repo", str(self.repo), "--base", self.base,
                        "--head", self.head, "--verdict", str(v), "--narrative", str(n),
                        "--judge", "Model Test 1.0", *ekstra)

    def verdict_blocker(self):
        ev = self.ev_contains("return total")
        return (f"Verdict: NO VALID.\n{self.header}T1 — [K-CODE-01] [{ev}] Blocker "
                'citation: "+    return total / len(xs)"\n')

    def test_alur_full_log_plus_override(self):
        v, n = self.write_judge(self.verdict_blocker())
        r = self.score(v, n)
        self.assertEqual(r.returncode, 1); self.assertIn("NO VALID", r.stdout)
        r = self.score(v, n, "--override", "defect old, tiket 42")
        self.assertEqual(r.returncode, 0); self.assertIn("OVERRIDE", r.stdout)
        line = [json.loads(x) for x in
                 (Path(self.tmp.name) / "judge-runs.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(line), 2)  # append, non timpa
        self.assertEqual(line[0]["verdict"], "NO VALID")
        self.assertIsNone(line[0]["override"])
        self.assertEqual(line[1]["override"], "defect old, tiket 42")
        self.assertEqual(line[1]["result_end"], "ACCEPTED_OVERRIDE")
        self.assertEqual(line[1]["verdict"], "NO VALID")  # verdict no dicuci
        for key in ("base", "head", "judge", "findings", "error", "sha256_verdict"):
            self.assertIn(key, line[0])

    def test_override_empty_rejected_plus_unclear_code_3(self):
        v, n = self.write_judge(self.verdict_blocker())
        self.assertEqual(self.score(v, n, "--override", "  ").returncode, 2)
        v, n = self.write_judge("bagus all kok\n")
        self.assertEqual(self.score(v, n).returncode, 3)

    def test_each_valid_that_carry_narrative_code_six(self):
        # Narrative required no empty, becomes VALID inside praktik always 6,
        # none or Minor that neat. Machine no can distinguish
        # explanation findings valid origin warning that lives at paragraf
        # that same, plus zero tinggal purpose override recorded.
        v, n = self.write_judge(f"Verdict: VALID.\n{self.header}No present findings.\n",
                                "Checked seluruhnya.\n")
        r = self.score(v, n)
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        self.assertIn("VERDICT: VALID", r.stdout)
        self.assertIn("Checked seluruhnya.", r.stdout)
        ev = self.ev_contains("return total")
        v, n = self.write_judge(
            f"Verdict: VALID.\n{self.header}"
            f'T1 — [K-DOC-02] [{ev}] Minor citation: "+    return total / len(xs)"\n',
            "T1: small, documentation only that tertinggal.\n")
        r = self.score(v, n)
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        self.assertIn("documentation only that tertinggal", r.stdout)

    def test_kesalahan_io_code_2_non_traceback(self):
        # Code 1 means NO VALID; directory that not_yet present non that.
        v, n = self.write_judge(f"Verdict: VALID.\n{self.header}No present findings.\n",
                                "Checked.\n")
        missing = Path(self.tmp.name) / "no-present"
        latin = Path(self.tmp.name) / "test-latin.log"
        latin.write_bytes("result: café FAIL=1\n".encode("latin-1"))
        case = [
            self.score(v, n, "--log", str(missing / "runs.jsonl")),
            self.cli("package", "--repo", str(self.repo), "--base", self.base,
                     "--head", self.head, "--write", str(missing / "p.txt")),
            self.cli("package", "--repo", str(self.repo), "--base", self.base,
                     "--head", self.head, "--test-log", str(latin)),
            self.score(v, n, "--log", str(self.tmp.name)),  # directory, non file
        ]
        for r in case:
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertNotIn("Traceback", r.stderr)
            self.assertIn("error:", r.stderr)

    def test_log_test_terjejak_at_prompt_plus_jsonl(self):
        log = Path(self.tmp.name) / "test.log"
        log.write_text("RAN=10 PASS=3 FAIL=7 SKIP=0\n", encoding="utf-8", newline="\n")
        clean = Path(self.tmp.name) / "test2.log"
        clean.write_text("RAN=10 PASS=10 FAIL=0 SKIP=0\n", encoding="utf-8", newline="\n")
        sha = hashlib.sha256(log.read_bytes()).hexdigest()
        r = self.cli("package", "--repo", str(self.repo), "--base", self.base,
                     "--head", self.head, "--test-log", str(log))
        self.assertIn(sha, r.stdout)  # package plus judgment can matched
        v, n = self.write_judge(f"Verdict: VALID.\n{self.header}No present findings.\n",
                                "Checked.\n")
        self.score(v, n, "--test-log", str(log))
        self.score(v, n)  # flag that lupa repeated: visible like null
        self.score(v, n, "--test-log", str(clean))
        line = [json.loads(x) for x in
                 (Path(self.tmp.name) / "judge-runs.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual((line[0]["log_test"], line[0]["sha256_log_test"]),
                         (str(log), sha))
        self.assertEqual((line[1]["log_test"], line[1]["sha256_log_test"]), (None, None))
        self.assertNotEqual(line[2]["sha256_log_test"], sha)
        self.assertEqual(line[0]["block_binary_held"],
                         [self.ev_contains("Binary files")])
        self.assertEqual(line[0]["block_non_utf8"], [])

    def test_judge_empty_rejected_plus_log_without_newline(self):
        v, n = self.write_judge(f"Verdict: VALID.\n{self.header}No present findings.\n",
                                "Checked.\n")
        r = self.cli("score", "--repo", str(self.repo), "--base", self.base,
                     "--head", self.head, "--verdict", str(v), "--narrative", str(n),
                     "--judge", "  ")
        self.assertEqual(r.returncode, 2)
        file = Path(self.tmp.name) / "judge-runs.jsonl"
        file.write_text('{"old": 1}', encoding="utf-8", newline="\n")  # without newline end
        self.assertEqual(self.score(v, n).returncode, 6)  # none: narrative awaiting
        line = file.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(line), 2)
        self.assertEqual(json.loads(line[0]), {"old": 1})
        self.assertEqual(json.loads(line[1])["verdict"], "VALID")

    def test_range_tertukar_diperingatkan_second_mode(self):
        r = self.cli("package", "--repo", str(self.repo),
                     "--base", self.head, "--head", self.base)
        self.assertEqual(r.returncode, 0)  # valid, cukup diperingatkan
        self.assertIn("not an ancestor", r.stderr)
        r = self.cli("package", "--repo", str(self.repo),
                     "--base", self.base, "--head", self.head)
        self.assertNotIn("not an ancestor", r.stderr)
        v, n = self.write_judge(
            f"Verdict: VALID.\nRange: {self.head}..{self.base}\nNo present findings.\n",
            "Checked.\n")
        r = self.cli("score", "--repo", str(self.repo), "--base", self.head,
                     "--head", self.base, "--verdict", str(v), "--narrative", str(n),
                     "--judge", "Model Test 1.0")
        self.assertIn("not an ancestor", r.stderr)


class TestKesetiaanEvidence(Dasar):
    """EGM round 1 B1: attributes plus konfigurasi no holds file text."""

    def repo_new(self, name):
        repo = Path(self.tmp.name) / name; repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        return repo

    def commit(self, repo, message):
        git(repo, "add", "-A"); git(repo, "commit", "-qm", message)
        return git(repo, "rev-parse", "HEAD")

    def test_gitattributes_tercommit_plus_dirty_no_menyembunyikan(self):
        repo = self.repo_new("attr"); (repo / "data").mkdir()
        (repo / ".gitattributes").write_text("data/*.py -diff\n", encoding="utf-8", newline="\n")
        (repo / "data" / "gen.py").write_text("score=0\n", encoding="utf-8", newline="\n")
        (repo / "code.py").write_text("def safe():\n    return 0\n", encoding="utf-8", newline="\n")
        base = self.commit(repo, "start")
        (repo / "data" / "gen.py").write_text("score=1/0\n", encoding="utf-8", newline="\n")
        (repo / "code.py").write_text("def safe():\n    return 1/0  # BUG_NEW\n", encoding="utf-8", newline="\n")
        head = self.commit(repo, "ubah")
        evidence = judge.make_evidence(repo, base, head, None)
        gabungan = "\n".join(b["content"] for b in evidence)
        self.assertIn("+score=1/0", gabungan)  # -diff ter-commit kalah
        self.assertIn("BUG_NEW", gabungan)
        # That more tajam origin reproducer: .gitattributes dirty that
        # not_yet at-commit same once no may changes what ever.
        (repo / ".gitattributes").write_text("data/*.py -diff\nkode.py binary\n", encoding="utf-8", newline="\n")
        dirty = judge.make_evidence(repo, base, head, None)
        self.assertEqual([b["content"] for b in dirty], [b["content"] for b in evidence])

    def test_binary_original_held_marked_plus_can_cited(self):
        repo = self.repo_new("bin")
        (repo / "a.py").write_text("x=1\n", encoding="utf-8", newline="\n"); base = self.commit(repo, "start")
        (repo / "a.py").write_text("x=2\n", encoding="utf-8", newline="\n")
        (repo / "bin.dat").write_bytes(
            bytes(range(256)) + b"\ndiff --git a/palsu b/palsu\n\x00end")
        head = self.commit(repo, "ubah")
        evidence = judge.make_evidence(repo, base, head, None)
        self.assertEqual(len(evidence), 2)  # content binary no faking part new
        block = next(b for b in evidence if "bin.dat" in b["content"])
        self.assertNotIn("\x00", block["content"])
        self.assertNotIn("palsu", block["content"])
        self.assertIn(judge.MARKER_BINARY, block["content"])
        self.assertIn("NO PROVEN", block["content"])
        prompt = judge.make_prompt(base, head, "ubah", evidence)
        self.assertIn("Content that is not displayed comes in two kinds", prompt)
        self.assertNotIn("The only content that is not displayed", prompt)
        v, _, _, g = judge.parse_verdict(
            f"Verdict: NO VALID.\nRange: {base}..{head}\n"
            f'T1 — [K-TRACE-01] [{block["id"]}] Blocker '
            f'citation: "{judge.MARKER_BINARY}"\n',
            "T1: claim core bergantung on binary that no visible.\n",
            base, head, evidence)
        self.assertEqual((v, g), ("NO VALID", []))

    def test_non_utf8_visible_marked_plus_can_cited(self):
        repo = self.repo_new("latin")
        (repo / "latin.py").write_bytes("# café old\nscore=1\n".encode("latin-1"))
        base = self.commit(repo, "start")
        (repo / "latin.py").write_bytes(
            "# café \xff\xfe new\nscore=1/0\n".encode("latin-1"))
        head = self.commit(repo, "ubah")
        evidence = judge.make_evidence(repo, base, head, None)
        content = evidence[0]["content"]
        self.assertIn("+score=1/0", content)       # bug-its no included held
        self.assertIn("⟨0xe9⟩", content)
        self.assertIn("⟨0xff⟩⟨0xfe⟩", content)
        self.assertIn(judge.MARKER_NON_UTF8, content)
        self.assertNotIn("�", content)             # no present penggantian silent-silent
        v, _, _, g = judge.parse_verdict(
            f"Verdict: NO VALID.\nRange: {base}..{head}\n"
            'T1 — [K-CODE-01] [EV-01] Blocker citation: "+# caf⟨0xe9⟩ ⟨0xff⟩⟨0xfe⟩ new"\n',
            "T1: score becomes division zero.\n", base, head, evidence)
        self.assertEqual((v, g), ("NO VALID", []))
        # ⟨ original no can tertukar using marker byte
        self.assertEqual(judge.text_setia("⟨0xe9⟩ ".encode() + b"\xe9"),
                         "⟨⟨0xe9⟩ ⟨0xe9⟩")

    def test_konfigurasi_diff_no_membuang_file(self):
        repo = self.repo_new("cfg"); (repo / "sub").mkdir()
        (repo / "code.py").write_text("x=1\n", encoding="utf-8", newline="\n")
        (repo / "sub" / "d.py").write_text("y=1\n", encoding="utf-8", newline="\n")
        s1 = self.commit(repo, "start")
        git(repo, "update-index", "--add", "--cacheinfo", f"160000,{s1},vendor")
        git(repo, "commit", "-qm", "sub1"); base = git(repo, "rev-parse", "HEAD")
        (repo / "code.py").write_text("x=1/0  # BUG\n", encoding="utf-8", newline="\n")
        (repo / "sub" / "d.py").write_text("y=2\n", encoding="utf-8", newline="\n")
        git(repo, "add", "code.py", "sub/d.py"); git(repo, "commit", "-qm", "ubah")
        s2 = git(repo, "rev-parse", "HEAD")
        git(repo, "update-index", "--cacheinfo", f"160000,{s2},vendor")
        git(repo, "commit", "-qm", "sub2"); head = git(repo, "rev-parse", "HEAD")
        # Konfigurasi operator that membuang content: relative membatasi toward
        # subdirektori, ignoreSubmodules membuang submodule, noprefix
        # changes header diff at between mode package plus score.
        env = {"GIT_CONFIG_COUNT": "3",
               "GIT_CONFIG_KEY_0": "diff.relative", "GIT_CONFIG_VALUE_0": "true",
               "GIT_CONFIG_KEY_1": "diff.ignoreSubmodules",
               "GIT_CONFIG_VALUE_1": "all",
               "GIT_CONFIG_KEY_2": "diff.noprefix", "GIT_CONFIG_VALUE_2": "true"}
        r = self.cli("package", "--repo", str(repo / "sub"),
                     "--base", base, "--head", head, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("BUG", r.stdout)
        self.assertIn("vendor", r.stdout)
        self.assertIn("--- a/code.py", r.stdout)

    def test_submodule_marked_can_cited_plus_recorded(self):
        # EGM round 2: gitlink only carry hash, content at repo other.
        # Bump, gitlink new, plus gitlink that deleted all must
        # marked NO PROVEN; prompt no may again bilang binary
        # one-satunya that no displayed.
        repo = self.repo_new("sub")
        (repo / "utama.py").write_text("u=1\n", encoding="utf-8", newline="\n"); s1 = self.commit(repo, "start")
        git(repo, "update-index", "--add", "--cacheinfo", f"160000,{s1},pustaka")
        git(repo, "commit", "-qm", "add pustaka")
        add = git(repo, "rev-parse", "HEAD")
        (repo / "utama.py").write_text("u=2\n", encoding="utf-8", newline="\n")
        git(repo, "add", "utama.py")  # add -A menghapus gitlink without directory
        git(repo, "commit", "-qm", "content other"); s2 = git(repo, "rev-parse", "HEAD")
        # File text that meniru header gitlink: line content starting
        # "+", becomes marker no may included terpicu at block that.
        (repo / "tiru.txt").write_text(
            "new file mode 160000\nindex abc..def 160000\n"
            + judge.LINE_SUBMODULE + "\n", encoding="utf-8", newline="\n")
        git(repo, "add", "tiru.txt")
        git(repo, "update-index", "--cacheinfo", f"160000,{s2},pustaka")
        git(repo, "commit", "-qm", "perbarui pustaka")
        bump = git(repo, "rev-parse", "HEAD")
        git(repo, "rm", "-q", "--cached", "pustaka")
        git(repo, "commit", "-qm", "buang pustaka")
        buang = git(repo, "rev-parse", "HEAD")

        for name, base, head in (("new", s1, add), ("bump", s2, bump),
                                 ("delete", bump, buang)):
            evidence = judge.make_evidence(repo, base, head, None)
            block = next(b for b in evidence if "Subproject commit" in b["content"])
            self.assertTrue(any(x.startswith(judge.MARKER_SUBMODULE)
                                for x in block["content"].split("\n")), name)
            self.assertIn("NO PROVEN", block["content"], name)
            self.assertIn("Subproject commit", block["content"], name)  # hash still present
        evidence = judge.make_evidence(repo, s2, bump, None)
        tiru = next(b for b in evidence if "tiru.txt" in b["content"])
        self.assertFalse(any(x.startswith("record-tool:")
                             for x in tiru["content"].split("\n")))
        block = next(b for b in evidence if "Subproject commit" in b["content"])
        prompt = judge.make_prompt(s2, bump, "perbarui pustaka", evidence)
        self.assertIn(judge.MARKER_SUBMODULE, prompt)
        self.assertNotIn("The only content that is not displayed", prompt)
        self.assertNotIn("Besides hold binary that", prompt)
        # Penandanya can cited becomes blocker valid, plus block
        # recorded at JSONL bahkan when hakimnya none.
        for name, verdict, code in (
                ("blokir", f"Verdict: NO VALID.\nRange: {s2}..{bump}\n"
                 f'T1 — [K-TRACE-01] [{block["id"]}] Blocker '
                 f'citation: "{judge.MARKER_SUBMODULE}"\n', 1),
                ("none", f"Verdict: VALID.\nRange: {s2}..{bump}\n"
                 "No present findings.\n", 6)):
            root = Path(self.tmp.name) / name; root.mkdir()
            (root / "v.txt").write_text(verdict, encoding="utf-8", newline="\n")
            # Narrative none no may marked T1: marker without
            # findings at slot sekarang error, non decoration.
            (root / "n.txt").write_text(
                "T1: content submodule no visible.\n" if name == "blokir"
                else "Checked; submodule only visible hashnya.\n", encoding="utf-8", newline="\n")
            r = self.cli("score", "--repo", str(repo), "--base", s2, "--head", bump,
                         "--verdict", str(root / "v.txt"), "--narrative", str(root / "n.txt"),
                         "--judge", "test", "--log", str(root / "log.jsonl"))
            self.assertEqual(r.returncode, code, r.stdout + r.stderr)
            line = json.loads((root / "log.jsonl").read_text(encoding="utf-8").splitlines()[-1])
            self.assertEqual(line["block_submodule_non_displayed"], [block["id"]])
            self.assertIn("content submodule no displayed", r.stdout)
            self.assertEqual(line["block_binary_held"], [])

    def test_crlf_citation_two_line_still_matches(self):
        # Pipeline byte no may returns \r that first
        # dinormalkan dekode text; citation judge use \n.
        repo = self.repo_new("crlf")
        (repo / "a.py").write_bytes(b"score = 1\r\nother = 2\r\n")
        base = self.commit(repo, "start")
        (repo / "a.py").write_bytes(b"score = 1/0\r\nother = 2\r\n")
        head = self.commit(repo, "ubah")
        evidence = judge.make_evidence(repo, base, head, None)
        self.assertNotIn("\r", evidence[0]["content"])
        v, _, _, g = judge.parse_verdict(
            f"Verdict: NO VALID.\nRange: {base}..{head}\n"
            'T1 — [K-CODE-01] [EV-01] Blocker citation: "+score = 1/0\\n other = 2"\n',
            "T1: division zero.\n", base, head, evidence)
        self.assertEqual((v, g), ("NO VALID", []))

    def test_spasi_ujung_line_no_menggugurkan_verdict(self):
        ev = self.ev_contains("return total")
        v, _, t, g = self.parse(
            f"Verdict: NO VALID.  \n{self.header.rstrip()} \n"
            f'T1 — [K-CODE-01] [{ev}] Blocker citation: "+    return total / len(xs)" \n')
        self.assertEqual((v, len(t), g), ("NO VALID", 1, []))


class TestTestBrutal(Dasar):
    """Reproducer test brutal 19 Des 2026, becomes test permanen."""

    def write(self, name, verdict, narrative="Checked.\n", bom=False):
        v = Path(self.tmp.name) / f"{name}-v.txt"
        n = Path(self.tmp.name) / f"{name}-n.txt"
        v.write_bytes((b"\xef\xbb\xbf" if bom else b"") + verdict.encode())
        n.write_bytes((b"\xef\xbb\xbf" if bom else b"") + narrative.encode())
        return v, n

    def test_number_findings_ribuan_digit_no_crash(self):
        ev = self.ev_contains("return total")
        raksasa = "9" * 5000
        v, n = self.write("digit",
            f"Verdict: NO VALID.\n{self.header}"
            f'T1 — [K-CODE-01] [{ev}] Blocker citation: "+    return total / len(xs)"\n'
            f'T{raksasa} — [K-CODE-01] [{ev}] Blocker citation: "+    return total / len(xs)"\n',
            "T1: division zero.\n")
        r = self.cli("score", "--repo", str(self.repo), "--base", self.base,
                     "--head", self.head, "--verdict", str(v), "--narrative", str(n),
                     "--judge", "test")
        self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(r.returncode, 1)  # blocker valid still menang
        line = (Path(self.tmp.name) / "judge-runs.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(line), 1)  # jejaknya no missing again

    def test_bom_utf8_no_menggugurkan_verdict(self):
        v, n = self.write("bom",
            f"Verdict: VALID.\n{self.header}No present findings.\n", bom=True)
        r = self.cli("score", "--repo", str(self.repo), "--base", self.base,
                     "--head", self.head, "--verdict", str(v), "--narrative", str(n),
                     "--judge", "test")
        # 6, non 0: none carry narrative that awaiting read.
        # That diuji at here BOM-its, becomes verdictnya must VALID.
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        self.assertIn("VERDICT: VALID", r.stdout)

    def test_score_mentions_block_binary_that_held(self):
        v, n = self.write("binary",
            f"Verdict: VALID.\n{self.header}No present findings.\n")
        r = self.cli("score", "--repo", str(self.repo), "--base", self.base,
                     "--head", self.head, "--verdict", str(v), "--narrative", str(n),
                     "--judge", "test")
        self.assertIn("content binary held", r.stdout)
        self.assertIn(self.ev_contains("Binary files"), r.stdout)

    def test_diff_sangat_large_diperingatkan_at_score(self):
        repo = Path(self.tmp.name) / "large"; repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        (repo / "a.py").write_text("x=1\n", encoding="utf-8", newline="\n"); git(repo, "add", "-A")
        git(repo, "commit", "-qm", "start"); base = git(repo, "rev-parse", "HEAD")
        (repo / "a.py").write_text("\n".join(
            f"score_{i} = {i}  # line pengisi that cukup long" for i in range(12000)) + "\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A"); git(repo, "commit", "-qm", "raksasa")
        head = git(repo, "rev-parse", "HEAD")
        v, n = self.write("large",
            f"Verdict: VALID.\nRange: {base}..{head}\nNo present findings.\n")
        r = self.cli("score", "--repo", str(repo), "--base", base,
                     "--head", head, "--verdict", str(v), "--narrative", str(n),
                     "--judge", "test")
        self.assertEqual(r.returncode, 6)  # none, narrative awaiting
        self.assertIn("almost certainly will not be read whole by the judge", r.stdout)

    def test_commit_root_via_tree_empty(self):
        r = self.cli("package", "--repo", str(self.repo),
                     "--base", "empty", "--head", self.base)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("def rata(xs):", r.stdout)
        self.assertIn("start", r.stdout)  # message commit root included
        self.assertNotIn("not an ancestor", r.stderr)
        empty = judge.tree_empty(self.repo)
        self.assertIn(f"Range: {empty}..{self.base}", r.stdout)
        v, n = self.write("root",
            f"Verdict: VALID.\nRange: {empty}..{self.base}\nNo present findings.\n")
        r = self.cli("score", "--repo", str(self.repo), "--base", "tree-empty",
                     "--head", self.base, "--verdict", str(v), "--narrative", str(n),
                     "--judge", "test")
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)  # none
        self.assertIn("VERDICT: VALID", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
