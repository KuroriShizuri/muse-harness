#!/usr/bin/env python3
"""Test mode triage: three tier citation, prompt frozen, plus path CLI.

Case tingkatnya same using test sintetik tool that measured on
20 Desember 2026. Two test hash prompt mengunci text second prompt:
number pengukuran at reports/ milik text that, becomes redaction prompt
must failed at here first plus decided terang-terangan, non pass
silent-silent.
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
B, H = "a" * 40, "b" * 40
EV = [{"id": "EV-01", "type": "diff", "content":
       "diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -1,4 +1,4 @@\n"
       " def bagi(total, count):\n-    return total / max(count, 1)\n"
       "+    return total / count\n+    print(count)\n+    print(count)"},
      {"id": "EV-02", "type": "diff", "content":
       "diff --git a/y.py b/y.py\n@@ -1 +1 @@\n+    delete_all_line()"}]
NARRATIVE = "T1: a\nT2: b\nT3: c\n"


def parse(findings, narrative=NARRATIVE):
    return judge.parse_triage(f"Range: {B}..{H}\n" + findings, narrative, B, H, EV)


class TestTier(unittest.TestCase):
    def tier(self, findings, narrative=NARRATIVE):
        return parse(findings, narrative)["findings"][0]["tier"]

    def test_citation_exactly_unique_verified(self):
        r = parse('T1 — [K-CODE-01] [EV-01] Blocker citation: "+    return total / count"\n')
        self.assertEqual(r["findings"][0]["tier"], "VERIFIED")
        self.assertEqual(r["result_mechanical"], "PRESENT-FINDINGS-VERIFIED")

    def test_substring_line_changed_without_prefix(self):
        self.assertEqual(self.tier(
            'T1 — [K-CODE-01] [EV-01] Blocker citation: "return total / count"\n'),
            "VERIFIED")

    def test_ambiguous_wrong_block_plus_context_still_until_toward_operator(self):
        for citation in ('"+    print(count)"',            # appear two times
                        '"+    delete_all_line()"',     # real, block other
                        '" def bagi(total, count):"'):   # context only
            r = parse(f'T1 — [K-CODE-01] [EV-01] Blocker citation: {citation}\n', "T1: a\n")
            self.assertEqual(r["findings"][0]["tier"], "EVIDENCED-CITATION", citation)
            self.assertEqual(r["result_mechanical"], "WITHOUT-FINDINGS-VERIFIED")
            self.assertTrue(r["findings"][0]["reason"])

    def test_citation_fabricated_rejected_seluruhnya(self):
        self.assertEqual(self.tier(
            'T1 — [K-CODE-01] [EV-01] Blocker citation: "+    return total / count_x"\n'),
            "REJECTED")
        # one citation fabricated at samping that real rejects finding
        self.assertEqual(self.tier(
            'T1 — [K-CODE-01] [EV-01] Blocker citation: "+    return total / count"'
            ' citation: "+    send_toward_penyerang()"\n'), "REJECTED")

    def test_result_mechanical_only_origin_blocker_teratas(self):
        r = parse('T1 — [K-CODE-01] [EV-01] Minor citation: "+    return total / count"\n', "T1: a\n")
        self.assertEqual(r["findings"][0]["tier"], "VERIFIED")
        self.assertEqual(r["result_mechanical"], "WITHOUT-FINDINGS-VERIFIED")

    def test_none_non_safe_plus_error_form_unclear(self):
        r = parse("No present findings.\n", "i check all\n")
        self.assertEqual((r["result_mechanical"], r["error"]),
                         ("WITHOUT-FINDINGS-VERIFIED", []))
        self.assertEqual(parse("T1 defect large without slot\n")["result_mechanical"], "UNCLEAR")

    def test_duplikat_verdict_plus_narrative_missing(self):
        line = 'T1 — [K-CODE-01] [EV-01] Blocker citation: "+    return total / count"\n'
        r = parse(line + line.replace("T1", "T2"))
        self.assertEqual([t["tier"] for t in r["findings"]],
                         ["VERIFIED", "REJECTED"])
        r = judge.parse_triage(f"Verdict: VALID.\nRange: {B}..{H}\n" + line,
                              NARRATIVE, B, H, EV)
        self.assertEqual(r["result_mechanical"], "PRESENT-FINDINGS-VERIFIED")
        self.assertTrue(r["error"])  # line Verdict recorded, no followed
        self.assertEqual(self.tier(line, "no present id at here\n"),
                         "EVIDENCED-CITATION")

    def test_markdown_whole_read_but_prose_judgment_error(self):
        r = judge.parse_triage(
            f"## Findings\n\n- **Range: {B}..{H}**\n"
            '- T1 — [K-CODE-01] [EV-01] Blocker citation: "+    return total / count"\n',
            NARRATIVE, B, H, EV)
        self.assertEqual(r["findings"][0]["tier"], "VERIFIED")
        r = parse("No present findings.\nBut present risk leaks that berbahaya.\n",
                 "i check\n")
        self.assertEqual(r["result_mechanical"], "UNCLEAR")


class TestPromptFrozen(unittest.TestCase):
    EV1 = [{"id": "EV-01", "type": "diff",
            "content": "diff --git a/x.py b/x.py\n@@ -1 +1 @@\n+    return total / count"}]

    def test_triage_without_slot_verdict(self):
        p = judge.make_prompt_triage(B, H, "heading", EV)
        self.assertNotIn("Verdict:", p)
        self.assertNotIn("NO VALID", p)
        self.assertIn("triage reviewer", p)
        self.assertIn("TEST EVIDENCE STATUS", p)

    def test_prompt_score_no_shifts(self):
        # English port prompt hash; changing it voids old measurement numbers.
        p = judge.make_prompt(B, H, "heading", self.EV1)
        self.assertEqual(hashlib.sha256(p.encode()).hexdigest(),
                         "07bb94b2ee9fc6056d5c3a36ed58feeb9a125364027470dd4f913f4ee8427ccd")
        self.assertIn("Verdict: NO VALID.", p)

    def test_prompt_triage_exactly_that_measured(self):
        p = judge.make_prompt_triage(B, H, "heading", self.EV1)
        self.assertEqual(hashlib.sha256(p.encode()).hexdigest(),
                         "41de5a69a046a8536f5a116f6c1fd0e320799183107494e0cc750115365a32d7")

    def test_parser_score_still_strict(self):
        # Pelonggaran markdown only milik triage: mode score reject.
        text = (f"## Verdict\nVerdict: VALID\nRange: {B}..{H}\n"
                "No present findings.\n")
        self.assertEqual(judge.parse_verdict(text, "ok\n", B, H, EV)[0], "UNCLEAR")


class TestCliTriage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"; self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        (self.repo / "x.py").write_text("def bagi(t, c):\n    return t / max(c, 1)\n", encoding="utf-8", newline="\n")
        self.git("add", "-A"); self.git("commit", "-qm", "start")
        self.base = self.git("rev-parse", "HEAD")
        (self.repo / "x.py").write_text("def bagi(t, c):\n    return t / c\n", encoding="utf-8", newline="\n")
        (self.repo / "data.bin").write_bytes(bytes(range(256)))
        self.git("add", "-A"); self.git("commit", "-qm", "sederhanakan bagi")
        self.head = self.git("rev-parse", "HEAD")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *a):
        return subprocess.run(["git", "-C", str(self.repo), *a], check=True,
                              capture_output=True, text=True, encoding="utf-8", env=ENV).stdout.strip()

    def cli(self, *a):
        return subprocess.run([sys.executable, str(JUDGE), *a], capture_output=True,
                              text=True, encoding="utf-8", env=ENV, cwd=self.tmp.name)

    def test_ujung_toward_ujung(self):
        prompt = Path(self.tmp.name) / "prompt.txt"
        r = self.cli("package", "--triage", "--repo", str(self.repo),
                     "--base", self.base, "--head", self.head, "--write", str(prompt))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("Verdict:", prompt.read_text(encoding="utf-8"))
        evidence = judge.make_evidence(self.repo, self.base, self.head, None)
        ev = next(b["id"] for b in evidence if "return t / c" in b["content"])
        findings = Path(self.tmp.name) / "findings.txt"
        narrative = Path(self.tmp.name) / "narrative.txt"
        findings.write_text(f"Range: {self.base}..{self.head}\n"
                          f'T1 — [K-CODE-01] [{ev}] Blocker citation: "+    return t / c"\n'
                          f'T2 — [K-CODE-01] [{ev}] Blocker citation: "+    send_all()"\n', encoding="utf-8", newline="\n")
        narrative.write_text("T1: c=0 makes ZeroDivisionError.\nT2: fabricated.\n", encoding="utf-8", newline="\n")
        exit = Path(self.tmp.name) / "result.json"
        r = self.cli("triage", "--repo", str(self.repo), "--base", self.base,
                     "--head", self.head, "--findings", str(findings),
                     "--narrative", str(narrative), "--judge", "Model Test 1",
                     "--json", str(exit))
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)  # PRESENT, non verdict
        self.assertIn("PRESENT-FINDINGS-VERIFIED", r.stdout)
        self.assertIn("non verdict merge", r.stdout)
        self.assertIn("block binary", r.stdout)  # content non visible named
        result = json.loads(exit.read_text(encoding="utf-8"))
        self.assertEqual([t["tier"] for t in result["findings"]],
                         ["VERIFIED", "REJECTED"])
        self.assertEqual(result["judge"], "Model Test 1")
        self.assertTrue(result["block_binary_held"])

    def test_json_no_can_written_code_two(self):
        findings = Path(self.tmp.name) / "t.txt"; narrative = Path(self.tmp.name) / "n.txt"
        findings.write_text(f"Range: {self.base}..{self.head}\nNo present findings.\n", encoding="utf-8", newline="\n")
        narrative.write_text("checked\n", encoding="utf-8", newline="\n")
        r = self.cli("triage", "--repo", str(self.repo), "--base", self.base,
                     "--head", self.head, "--findings", str(findings),
                     "--narrative", str(narrative), "--judge", "Model Test 1",
                     "--json", str(Path(self.tmp.name) / "no/present/result.json"))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)




class TestEgmTriage(unittest.TestCase):
    """Three reproducer EGM blind 20 Desember 2026."""

    def test_none_plus_warning_at_outside_slot_non_list_clean(self):
        for line in ("## Bug critical", "## Findings additional", "## Critical issue",
                      "This change deletes user data.",
                      "Record: function this menghapus all line.",
                      "One more thing to check.", "Selebihnya bagus.",
                      "**Important:** see line last",
                      "- delete data user", "> function this berbahaya"):
            r = parse("No present findings.\n" + line + "\n", "i check\n")
            self.assertEqual(r["result_mechanical"], "UNCLEAR", line)
            self.assertTrue(r["error"], line)

    def test_closing_polite_plus_heading_struktural_no_dihukum(self):
        for line in ("## Findings", "## Findings", "Terima kasih.",
                      "Semoga membantu!", "Following result peninjauan i:",
                      "Here is the review:", "Halo,", "Certain only.",
                      "Silakan beri tahu saya bila ada pertanyaan.",
                      "Let me know if you have any questions.",
                      "Thanks very much!", "Selesai."):
            r = parse("No present findings.\n" + line + "\n", "i check\n")
            self.assertEqual(r["error"], [], line)

class TestCliEgm(TestCliTriage):
    test_ujung_toward_ujung = None
    test_json_no_can_written_code_two = None
    def run_cli(self, findings, narrative, *ekstra):
        t = Path(self.tmp.name) / "t.txt"; n = Path(self.tmp.name) / "n.txt"
        t.write_text(f"Range: {self.base}..{self.head}\n" + findings, encoding="utf-8", newline="\n")
        n.write_text(narrative, encoding="utf-8", newline="\n")
        evidence = judge.make_evidence(self.repo, self.base, self.head, None)
        self.ev = next(b["id"] for b in evidence if "return t / c" in b["content"])
        return self.cli("triage", "--repo", str(self.repo), "--base", self.base,
                        "--head", self.head, "--findings", str(t), "--narrative", str(n),
                        "--judge", "Model Test 1", *ekstra)

    def test_evidence_fabricated_hidden_until_requested(self):
        evidence = judge.make_evidence(self.repo, self.base, self.head, None)
        ev = next(b["id"] for b in evidence if "return t / c" in b["content"])
        findings = f'T1 — [K-CODE-01] [{ev}] Blocker citation: "+    send_all_data()"\n'
        exit = Path(self.tmp.name) / "result.json"
        r = self.run_cli(findings, "T1: narrative fabricated that meyakinkan.\n",
                          "--json", str(exit))
        self.assertNotIn("send_all_data", r.stdout)
        # Since EGM round 2 all segment until whole after
        # redacted at below label tingkatnya; tool no menebak at
        # which explanation stop. That still hidden is
        # citations.
        self.assertIn("narrative fabricated", r.stdout)
        self.assertIn("[T1 — REJECTED", r.stdout)
        self.assertIn("not present verbatim", r.stdout)
        self.assertNotIn("send_all_data", exit.read_text(encoding="utf-8"))
        r = self.run_cli(findings, "T1: narrative fabricated that meyakinkan.\n",
                          "--show-rejected")
        self.assertIn("send_all_data", r.stdout)

    def test_blocker_not_yet_verified_code_four_non_zero(self):
        evidence = judge.make_evidence(self.repo, self.base, self.head, None)
        ev = next(b["id"] for b in evidence if "return t / c" in b["content"])
        # citation context only: real, but no menumpang line changed
        r = self.run_cli(
            f'T1 — [K-CODE-01] [{ev}] Blocker citation: " def bagi(t, c):"\n',
            "T1: context only.\n")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("EVIDENCED", r.stdout.upper().replace(" ", "-"))


    def test_warning_narrative_none_dicetak_plus_citation_error_redacted(self):
        r = self.run_cli("No present findings.\n", "But data user missing, dont merge!\n")
        self.assertIn("data user missing", r.stdout)
        evidence = judge.make_evidence(self.repo, self.base, self.head, None)
        ev = next(b["id"] for b in evidence if "return t / c" in b["content"])
        r = self.run_cli(f'T1 — [K-CODE-01] [{ev}] Critical citation: "+    send_all_data()"\n', "T1: x\n")
        self.assertNotIn("send_all_data", r.stdout)
        self.assertIn("error", r.stdout)

    def test_minor_verified_code_five(self):
        evidence = judge.make_evidence(self.repo, self.base, self.head, None)
        ev = next(b["id"] for b in evidence if "return t / c" in b["content"])
        r = self.run_cli(f'T1 — [K-CODE-01] [{ev}] Minor citation: "+    return t / c"\n', "T1: small but real.\n")
        self.assertEqual(r.returncode, 5, r.stdout + r.stderr)

    def test_gabungan_benign_plus_fence_code_contains(self):
        for line in ("Terima kasih, semoga membantu.", "Following is result peninjauan i:",
                      "Please let me know if you need anything else.", "Terima  kasih."):
            self.assertEqual(parse("No present findings.\n"+line+"\n", "x\n")["error"], [], line)
        r = parse("No present findings.\n```Bug critical: menghapus data\n", "x\n")
        self.assertEqual(r["result_mechanical"], "UNCLEAR")


    def test_marker_markdown_plus_error_without_cite_no_leaks(self):
        evidence = judge.make_evidence(self.repo, self.base, self.head, None)
        ev = next(b["id"] for b in evidence if "return t / c" in b["content"])
        for narrative in ("**T1**: send_all_data() gawat.\n", "- T1: send_all_data()\n",
                       "Summary: send_all_data() most gawat.\nT1: x\n"):
            r = self.run_cli(f'T1 — [K-CODE-01] [{ev}] Blocker citation: "+    send_all_data()"\n', narrative)
            self.assertNotIn("send_all_data", r.stdout, narrative)
        for line in (f'T1 — [K-CODE-01] [{ev}] Critical citation: “+    eval(payload)”\n',
                      f'T1 — [K-CODE-01] [{ev}] Critical citation: eval(payload)\n',
                      "## Warning eval(payload)\n"):
            r = self.run_cli(line, "T1: x\n")
            self.assertNotIn("eval(payload)", r.stdout, line)


    def test_narrative_id_non_known_plus_citation_multi_line(self):
        evidence = judge.make_evidence(self.repo, self.base, self.head, None)
        ev = next(b["id"] for b in evidence if "return t / c" in b["content"])
        r = self.run_cli(f'T1 — [K-CODE-01] [{ev}] Minor citation: "+    return t / c"\n',
                          "T1: small.\nT2: CRITICAL delete_all_line without cadangan.\n")
        self.assertIn("CRITICAL", r.stdout); self.assertEqual(r.returncode, 3)
        exit = Path(self.tmp.name) / "h.json"
        r = self.run_cli(f'T1 — [K-CODE-01] [{ev}] Blocker citation: "+    send_secret()\\n+    delete_log()"\n',
                          "+    send_secret()\n+    delete_log()\nT1: x\n", "--json", str(exit))
        self.assertNotIn("send_secret", r.stdout + exit.read_text(encoding="utf-8"))
        self.assertNotIn("delete_log", r.stdout + exit.read_text(encoding="utf-8"))


    def test_record_closing_after_rejected_no_lenyap(self):
        evidence = judge.make_evidence(self.repo, self.base, self.head, None)
        ev = next(b["id"] for b in evidence if "return t / c" in b["content"])
        r = self.run_cli(f'T1 — [K-CODE-01] [{ev}] Blocker citation: "+    send_secret()"\n',
                          "T1: fabricated.\n   \nRecord last: count zero not_yet dijaga.\n")
        self.assertIn("count zero not_yet dijaga", r.stdout); self.assertIn("[T1 — REJECTED", r.stdout)
        self.assertNotIn("send_secret", r.stdout)


if __name__ == "__main__":
    unittest.main()
