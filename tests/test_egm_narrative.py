#!/usr/bin/env python3
"""Reproducer EGM blind above e7d1607, becomes test permanen.

Vonisnya NO PASS, plus lubang utamanya one: one line empty
determines whether warning until toward operator. At mode score,
warning at paragraf first findings valid that Minor, bullet without
line empty, warning inline, plus heading bold all missing at
behind VALID code 0. At triage, record closing segment rejected lenyap
using way that same exactly. Suntingannya leaks plus merusak
sekaligus — name konfigurasi plus command short until whole,
while pattern without limit word cut name valid that more long
plus line real at inside citation multi-line fabricated included missing.

That dikunci at here reproducer-its plus kelasnya. EGM round 2 then
menemukan guess limit block plus context name short same-same no
konvergen, becomes ekspektasi at below follows decision round 2:
all segment whole berlabel, redaction narrowed. Reproducer round
2-its own present at test_egm_ronde2.py. Number redaction
second direction above korpus varian that more large present at
reports/measure_redaction.py, because test only no memberi penyebut.
"""

import contextlib
import io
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
       "diff --git a/x.py b/x.py\n@@ -1,4 +1,4 @@\n"
       " def bagi(total, count):\n+    return total / count\n"
       "+    print(count)\n+    account_x = count_xyz(my_count_x)\n"
       "+    retrieval = authors(rooting, curler)"}]
RANGE = f"Range: {B}..{H}\n"
FABRICATED = 'T1 — [K-CODE-01] [EV-01] Blocker citation: "+    send_all_data()"\n'
MINOR = 'T1 — [K-CODE-01] [EV-01] Minor citation: "+    return total / count"\n'
WARNING = "count zero not_yet dijaga, dont merge"


def triage(findings, narrative, **k):
    return judge.parse_triage(RANGE + findings, narrative, B, H, EV, **k)


def cetakan(result, **k):
    exit = io.StringIO()
    with contextlib.redirect_stdout(exit):
        judge.print_triage(result, B, H, **k)
    return exit.getvalue()


class TestSegmentRejected(unittest.TestCase):
    # Form that first dibedakan by present tidaknya limit block.
    # EGM round 2 shows warning at block first lenyap
    # begitu block second present, becomes sekarang no present form that
    # cut: all whole, including explanation karangannya,
    # at below label rejected.
    FORM = [
        f"T1: EXPLANATION_FABRICATED.\n\n{WARNING}.\n",
        f"T1: EXPLANATION_FABRICATED.\n- {WARNING}.\n",
        f"T1: EXPLANATION_FABRICATED.\n* {WARNING}.\n",
        f"T1: EXPLANATION_FABRICATED.\n1. {WARNING}.\n",
        f"T1: EXPLANATION_FABRICATED.\n**Warning**\n{WARNING}.\n",
        f"T1: EXPLANATION_FABRICATED.\n**Warning:** {WARNING}.\n",
        f"T1: EXPLANATION_FABRICATED.\n## Closing\n{WARNING}.\n",
        f"T1: EXPLANATION_FABRICATED.\nRecord closing: {WARNING}.\n",
        f"T1: EXPLANATION_FABRICATED.\nRisiko other: {WARNING}.\n",
        f"T1: EXPLANATION_FABRICATED.\n---\n{WARNING}.\n",
        "T1: EXPLANATION_FABRICATED.\nCount zero not_yet dijaga, dont merge.\n",
        f"T1: EXPLANATION_FABRICATED. {WARNING}.\n",
        f"T1: send_all_data() dipanggil, plus {WARNING}.\n",
        "T1: one sentence only.\n",
    ]

    def test_all_form_until_whole_berlabel_rejected(self):
        for narrative in self.FORM:
            with self.subTest(narrative=narrative):
                result = triage(FABRICATED, narrative)
                exit = cetakan(result)
                self.assertEqual(len(result["segment_narrative"]), 1)
                self.assertEqual(result["segment_narrative"][0]["tier"], "REJECTED")
                self.assertIn("[T1 — REJECTED, citations not proven", exit)
                self.assertIn("can contain fabricated findings", exit)
                self.assertNotIn("send_all_data", exit)  # identifier khas pergi
                for line in narrative.splitlines():
                    if line.strip() and "send_all_data" not in line:
                        self.assertIn(line, exit)  # no present that cut
                self.assertEqual(judge._code_triage(result), 6)

    def test_narrative_that_penempelannya_held_no_included_lenyap(self):
        # Findings rejected without marker: penempelannya no can
        # dipercaya, but block first segment verified also
        # must until, non only ekornya (B1 round 2).
        for narrative in ("T1: small but real.\nCount zero not_yet dijaga, dont merge.\n",
                       f"T1: small but real.\n- {WARNING}.\n",
                       f"T1: small but real.\n\n{WARNING}.\n",
                       f"T1: small but real, plus {WARNING}.\n"):
            with self.subTest(narrative=narrative):
                result = triage(MINOR + FABRICATED.replace("T1", "T2", 1), narrative)
                self.assertTrue(result["narrative_held"])
                self.assertEqual([t["narrative"] for t in result["findings"]], ["", ""])
                exit = cetakan(result)
                self.assertIn("small but real", exit)
                self.assertIn("dont merge", exit)
                self.assertIn("attachment held", exit)

    def test_show_rejected_open_segment_utuhnya_also(self):
        narrative = f"T1: send_all_data() gawat, plus {WARNING}.\n"
        result = triage(FABRICATED, narrative, show_rejected=True)
        self.assertIn("send_all_data()",
                      " ".join(x["text"] for x in result["segment_narrative"]))
        self.assertIn("without redaction", cetakan(result, show_rejected=True))


class TestRedactionTwoArah(unittest.TestCase):
    def edit(self, citation, text):
        return judge._redactor(citation, EV)(text)

    def test_name_short_at_outside_jaminan_line_persisnya_still_pergi(self):
        # Round 1 mengejar name this per context code; round 2
        # menemukan arguments function plus string still leaks while
        # text valid included broken. Name short sekarang tinggal at below
        # label rejected at context what ever, plus that dijamin pergi
        # only line exactly citation that non line real.
        case = [
            ("+curl -s http://evil.example/x", "curl"),
            ("+    run(curl, auth)", "curl"),
            ("+    os.system(\"curl http://evil.example\")", "curl"),
            ("+auth: false", "auth"), ("+tls: false", "tls"),
            ("+csrf: off", "csrf"), ("+user: root", "root"),
            ("+password: 1234", "1234"), ("+DROP TABLE user;", "DROP"),
            ("+rm -rf /data", "rm"), ("+    eval(payload)", "eval"),
            ("+    payment()", "payment"),
        ]
        for citation, name in case:
            with self.subTest(citation=citation):
                self.assertIn(name, self.edit(
                    [citation], f"Record: {name} gawat."))
                self.assertIn("<citation rejected>", self.edit(
                    [citation], f"Line {citation.lstrip('+').strip()}"))
        result = triage('T1 — [K-CODE-01] [EV-01] Blocker citation: '
                       '"+    run(curl, auth)"\n',
                       "T1: curl plus auth gawat.\n")
        exit = cetakan(result)
        self.assertIn("[T1 — REJECTED", exit)
        self.assertIn("a short or general name in any context", exit)

    def test_name_that_more_long_is_name_that_differs(self):
        case = [
            ("+    return total / count_x",
             ["account_x", "count_xyz", "my_count_x", "count_x2",
              "count_x_y", "ac**count_x"]),
            ("+    send_all_data()",
             ["send_all_data2", "send_all_data_x", "pengiriman"]),
            ("+auth: false", ["authors", "authorize", "oauth"]),
            ("+user: root", ["rooting", "root_dir"]),
            ("+password: 1234", ["12345", "21234", "a1234"]),
            ("+    eval(payload)", ["retrieval"]),
            ("+rm -rf /data", ["rmdir", "firma"]),
        ]
        for citation, valid in case:
            for name in valid:
                with self.subTest(name=name):
                    self.assertIn(name, self.edit(
                        [citation], f"That valid {name} still read."))
        # Narrative verified that mentions both: that fabricated
        # pergi, that valid tinggal, inside sentence that same.
        exit = self.edit(
            ["+    return total / count_x"],
            "account_x plus count_xyz valid, count_x that fabricated.")
        self.assertIn("account_x plus count_xyz valid", exit)
        self.assertNotIn("count_x that", exit)

    def test_line_real_at_citation_multi_line_no_included_redacted(self):
        citation = ["+    return total / count\n+    send_all_data()"]
        for text in ("return total / count", "+    return total / count",
                     citation[0],
                     "Real return total / count, sisanya fabricated."):
            with self.subTest(text=text):
                exit = self.edit(citation, text)
                self.assertIn("return total / count", exit)
                self.assertNotIn("send_all_data", exit)

    def test_limit_that_diakui_indeed_tinggal(self):
        # Labelnya mentions form this, becomes tests mengunci that
        # label that correct, non that suntingannya sempurna.
        exit = self.edit(["+    send_all_data()"],
                              "send_all_dta, function that sending data")
        self.assertIn("send_all_dta", exit)
        self.assertIn("sending data", exit)


class TestMarkerPlusStartNarrative(unittest.TestCase):
    FORM = ["T1", "t1", "T-1", "T 1", "T_1", "T#1", "#T1", "(T1)",
              "[T1]", "Findings 1", "Findings #1", "Findings T1", "Finding 1",
              "finding T-1", "T01", "**T1**", "- [ ] T1", "⚠️ T1",
              "ID T1", "No. T1", "## T1"]

    def test_marker_yatim_inside_form_wajar_becomes_error(self):
        for form in self.FORM:
            with self.subTest(form=form):
                narrative = f"{form}: CRITICAL delete data\n"
                result = triage("No present findings.\n", narrative)
                self.assertEqual(result["result_mechanical"], "UNCLEAR")
                self.assertTrue(any("without findings at slot" in g
                                    for g in result["error"]))
                self.assertIn("CRITICAL delete data", cetakan(result))
                score = judge._parse_verdict_full(
                    f"Verdict: VALID.\n{RANGE}No present findings.\n",
                    narrative, B, H, EV)
                self.assertEqual(score["verdict"], "UNCLEAR")

    def test_form_that_same_menjelaskan_findings_that_valid(self):
        for form in self.FORM:
            with self.subTest(form=form):
                result = triage(MINOR, f"{form}: small but real.\n")
                self.assertEqual(result["findings"][0]["tier"], "VERIFIED")
                self.assertEqual(result["error"], [])

    def test_variabel_non_marker(self):
        self.assertIsNone(judge._marker_narrative("t1=5"))
        self.assertIsNone(judge._marker_narrative("T1abc"))
        self.assertIsNone(judge._marker_narrative("Total 1: x"))

    def test_minus_plus_titik_desimal_at_start_narrative_tinggal(self):
        # Segment line raw whole purpose all form marker,
        # becomes minus, titik desimal, plus decoration markdown no can
        # again dimakan pemotongan remnant (M3 round 2: 2*3 becomes 23).
        for narrative in ("T1: -5 derajat\n", "T1: .5 only\n", "T1 -5\n",
                       "T1. .5\n", "T1 — -.5\n", "**T1**: -5\n",
                       "t1: -5\n", "t1: 2*3 non 23\n",
                       "Findings 1: `code` plus **tebal** whole\n",
                       "- [ ] T1: a_b * c_d\n"):
            with self.subTest(narrative=narrative):
                self.assertEqual(judge._segment_narrative(narrative)[1],
                                 [("T1", narrative.rstrip("\n"))])
        result = triage(MINOR, "T1: -5 is result, non 5.\n")
        self.assertIn("-5 is result", cetakan(result))


class TestKarakterControl(unittest.TestCase):
    CONTROL = "\x7f\x80\x85\x9b\x9f\u061c\u200e\u200f\u2028\u2029" \
              "\u202a\u202e\u2066\u2069\ufeff"

    def test_json_without_control_raw_but_nilainya_setia(self):
        object = {"narrative": f"safe{self.CONTROL}missing", "citation": "+    x\x1b[31m"}
        text = judge._json_text(object, indent=1)
        for c in self.CONTROL + "\x1b":
            self.assertNotIn(c, text)
        self.assertEqual(json.loads(text), object)  # at-escape, non discarded

    def test_terminal_discard_without_memakan_teksnya(self):
        exit = judge._safe_terminal(f"safe{self.CONTROL}missing\tsekarang")
        for c in "\x7f\x80\x85\x9b\u061c\u200e\u200f\u202e\u2066\ufeff":
            self.assertNotIn(c, exit)
        self.assertIn("missing\tsekarang", exit)
        self.assertIn("\n", exit)  # separator line Unicode becomes line


class TestCliScoreWhole(unittest.TestCase):
    """Reproducer blocker EGM at repo sungguhan, through CLI-its."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = Path(cls.tmp.name) / "repo"; cls.repo.mkdir()
        cls.git("init", "-q", "-b", "main")
        (cls.repo / "x.py").write_text("def bagi(t, c):\n    return t / max(c, 1)\n", encoding="utf-8", newline="\n")
        cls.git("add", "-A"); cls.git("commit", "-qm", "start")
        cls.base = cls.git("rev-parse", "HEAD")
        (cls.repo / "x.py").write_text("def bagi(t, c):\n    return t / c\n", encoding="utf-8", newline="\n")
        cls.git("add", "-A"); cls.git("commit", "-qm", "sederhanakan bagi")
        cls.head = cls.git("rev-parse", "HEAD")
        evidence = judge.make_evidence(cls.repo, cls.base, cls.head, None)
        cls.ev = next(b["id"] for b in evidence if "return t / c" in b["content"])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def git(cls, *a):
        return subprocess.run(["git", "-C", str(cls.repo), *a], check=True,
                              capture_output=True, text=True, encoding="utf-8", env=ENV).stdout.strip()

    def cli(self, *a):
        return subprocess.run([sys.executable, str(JUDGE), *a], capture_output=True,
                              text=True, encoding="utf-8", env=ENV, cwd=self.tmp.name)

    def file(self, slot, narrative):
        s = Path(self.tmp.name) / "slot.txt"; n = Path(self.tmp.name) / "narrative.txt"
        s.write_text(slot, encoding="utf-8", newline="\n"); n.write_text(narrative, encoding="utf-8", newline="\n")
        return s, n

    def score(self, slot, narrative, *ekstra):
        v, n = self.file(slot, narrative)
        return self.cli("score", "--repo", str(self.repo), "--base", self.base,
                        "--head", self.head, "--verdict", str(v), "--narrative", str(n),
                        "--judge", "Model Test 1",
                        "--log", str(Path(self.tmp.name) / "log.jsonl"), *ekstra)

    def verdict(self, severity="Minor", criteria="K-CODE-01"):
        return (f"Verdict: VALID.\nRange: {self.base}..{self.head}\n"
                f'T1 — [{criteria}] [{self.ev}] {severity} '
                'citation: "+    return t / c"\n')

    def test_warning_without_line_empty_until_plus_code_six(self):
        narrative = {
            "paragraf first": "T1: small. Actually data user "
                                "missing, dont merge!\n",
            "bullet without line empty": "T1: small.\n- Data user "
                                         "missing, dont merge!\n",
            "inline": "T1: small, but data user missing, dont merge!\n",
            "heading bold": "T1: small.\n**Warning**\nData user "
                          "missing, dont merge!\n",
            "line common next": "T1: small.\nData user missing, "
                                      "dont merge!\n",
            "heading markdown": "T1: small.\n## Closing\nData user "
                              "missing, dont merge!\n",
            "neat": "T1: small but real.\n",
        }
        for severity, criteria in (("Minor", "K-CODE-01"),
                                   ("Document", "K-DOC-02")):
            for name, text in narrative.items():
                with self.subTest(severity=severity, form=name):
                    r = self.score(self.verdict(severity, criteria), text)
                    self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
                    self.assertIn("VERDICT: VALID", r.stdout)
                    self.assertIn("Full judge narrative", r.stdout)
                    for line in text.splitlines():
                        self.assertIn(line, r.stdout)  # whole, non saringan

    def test_narrative_whole_at_verdict_other_plus_override_one_satunya_zero(self):
        blocker = self.verdict("Blocker").replace("VALID.", "NO VALID.", 1)
        r = self.score(blocker, "T1: -5 result.\nRecord: .5 also.\n")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("T1: -5 result.", r.stdout)
        self.assertIn("Record: .5 also.", r.stdout)
        r = self.score(self.verdict(), "T1: small, but data missing.\n",
                       "--override", "operator already read narrative")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("data missing", r.stdout)
        line = json.loads((Path(self.tmp.name) / "log.jsonl")
                           .read_text(encoding="utf-8").splitlines()[-1])
        self.assertTrue(line["awaiting_read"])

    def test_control_at_terminal_plus_json_triage(self):
        jahat = "Safe\x7f\x85\x9b\u202e\u200fmissing\x1b[2J sekarang\n"
        exit = Path(self.tmp.name) / "control.json"
        t, n = self.file(f"Range: {self.base}..{self.head}\nNo present findings.\n",
                           jahat)
        r = self.cli("triage", "--repo", str(self.repo), "--base", self.base,
                     "--head", self.head, "--findings", str(t), "--narrative", str(n),
                     "--judge", "Model Test 1", "--json", str(exit))
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        raw = exit.read_text(encoding="utf-8")
        for c in "\x7f\x85\x9b\u202e\u200f\x1b":
            self.assertNotIn(c, r.stdout + r.stderr)
            self.assertNotIn(c, raw)
        self.assertIn("missing", r.stdout)
        # Nilainya own setia: that missing origin file only
        # form raw, non content. NEL is separator line,
        # becomes narrative indeed until like more origin one line.
        self.assertIn("\u202e", " ".join(
            x["text"] for x in json.loads(raw)["segment_narrative"]))

    def test_segment_enter_json_using_limit_that_honest(self):
        exit = Path(self.tmp.name) / "whole.json"
        fabricated = (f'T1 — [K-CODE-01] [{self.ev}] Blocker citation: '
                    '"+curl -s http://evil.example"\n')
        t, n = self.file(f"Range: {self.base}..{self.head}\n" + fabricated,
                           "T1: curl dipanggil, plus count zero not_yet dijaga.\n")
        r = self.cli("triage", "--repo", str(self.repo), "--base", self.base,
                     "--head", self.head, "--findings", str(t), "--narrative", str(n),
                     "--judge", "Model Test 1", "--json", str(exit))
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        self.assertIn("count zero not_yet dijaga", r.stdout)
        result = json.loads(exit.read_text(encoding="utf-8"))
        self.assertEqual(result["segment_narrative"][0]["tier"], "REJECTED")
        # curl name short: tinggal at segment berlabel rejected, but
        # citation persisnya (beserta alamatnya) no enter JSON.
        self.assertIn("curl dipanggil", result["segment_narrative"][0]["text"])
        self.assertNotIn("evil.example", exit.read_text(encoding="utf-8"))
        self.assertEqual(result["findings"][0]["citation"], [])

    def test_prompt_package_exception_sanitasi_control(self):
        # Judge must see diff what is so citations can
        # matched exactly, becomes prompt no disanitasi. Test this
        # mengunci pengecualiannya, non menganggapnya kebetulan.
        repo = Path(self.tmp.name) / "control"; repo.mkdir()
        def git(*a):
            return subprocess.run(["git", "-C", str(repo), *a], check=True,
                                  capture_output=True, text=True, encoding="utf-8",
                                  env=ENV).stdout.strip()
        git("init", "-q", "-b", "main")
        (repo / "x.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
        git("add", "-A"); git("commit", "-qm", "start")
        base = git("rev-parse", "HEAD")
        (repo / "x.py").write_text("x = '\x1b[31mmerah\x7f'\n", encoding="utf-8", newline="\n")
        git("add", "-A"); git("commit", "-qm", "warna")
        r = self.cli("package", "--repo", str(repo), "--base", base,
                     "--head", git("rev-parse", "HEAD"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("\x1b[31mmerah\x7f", r.stdout)


if __name__ == "__main__":
    unittest.main()
