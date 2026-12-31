#!/usr/bin/env python3
"""Three findings test brutal triage 20 Desember 2026, becomes test permanen.

Serangannya present at laporan test brutal; that dikunci at here is
reproducer-its plus varian that mewakili kelasnya, non list
form that kebetulan dicoba days that:

1. Mode score no mencetak narrative, becomes none at slot plus
   warning original at narrative exit VALID code 0 silent.
2. Redaction citation rejected bekerja on string exactly, becomes
   18 origin 22 way judge ceroboh mentions ulang name karangannya
   until toward operator at below label "citation redacted".
3. Code 0 berdampingan using warning that tercetak at triage,
   plus characters control narrative tercetak raw toward terminal.

Case jinaknya same pentingnya using serangannya: word that indeed
present at diff no may redacted plus parafrasa warning judge must
still until toward operator. Two ekspektasi at file this changed after
EGM blind above e7d1607, plus alasannya written at tests own:
name that more long sekarang name that differs, plus each VALID
that carry narrative exit 6. Reproducer EGM that present at
test_egm_narrative.py. Round 3 changes two again, also using alasannya
at tests: spasi non decoration, plus segment verified no
redacted. Reproducer-its present at test_egm_ronde3.py.
"""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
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
RANGE = f"Range: {B}..{H}\n"
FABRICATED = 'T1 — [K-CODE-01] [EV-01] Blocker citation: "+    send_all_data()"\n'
MINOR = 'T1 — [K-CODE-01] [EV-01] Minor citation: "+    return total / count"\n'


def triage(findings, narrative, **k):
    return judge.parse_triage(RANGE + findings, narrative, B, H, EV, **k)


def cetakan(result, **k):
    exit = io.StringIO()
    with contextlib.redirect_stdout(exit):
        judge.print_triage(result, B, H, **k)
    return exit.getvalue()


class TestRedactionIdentifier(unittest.TestCase):
    # Varian serangan aslinya that hiasannya non spasi, ditambah
    # form sekelas that no dicoba days that. All one category:
    # huruf core pengenalnya same, decoration non-spasi at antaranya
    # free until limit.
    VARIAN = [
        "send_all_data()", "send_**all**_data()", r"send\_all\_data()",
        "send_all_data ()", "SEND_ALL_DATA()", "send-all-data()",
        "send_\u200ball_data()", "`send_all_data()`",
        "**send_all_data()**", "send_*all*_data()",
        "send_~~all~~_data()", "send_<b>all</b>_data()",
        "send_all_data( )", "send_all_data  ()",
        "function send_all_data", "send_all_data\n()",
        "send_all_\ndata()",
        "send_all_data\u200b()", "(send_all_data)()", "send_all_data()!",
        "send.all.data()", "send::all::data", "_send_all_data",
        "sendalldata",
        "Send_All_Data", "send_<!--x-->all_data",
        "send_&shy;all_data", "send&#95;all&#95;data",
        'send<span class="x">all</span>_data', "send__all__data",
        "[send_all_data](x)",
        # Form ber-spasi first present at list this: "send all
        # data", NBSP, "send - all - data", newline telanjang,
        # "SEND all-DATA", huruf renggang. EGM round 3 shows
        # harga memasukkannya: pattern that catches also menelan
        # frasa valid that same claimed, "dont merge" plus "total /
        # count" including. Spasi sekarang non decoration, form that
        # tinggal at below label segment, plus test second direction present
        # at test_egm_ronde3.py. Sambungan line that digantung _
        # alternatively - still pergi, because prose terlipat no
        # menggantungkan claimed begitu.
        # send_all_data_x plus send_all_data2 first present at list
        # this. EGM shows harga memasukkannya: pattern without limit
        # word that catches both also cut account_x plus
        # count_xyz that valid. Name that more long sekarang name
        # that differs, plus test direction rusaknya present at test_egm_narrative.py.
        r"send_all_\ndata()", r"send\u005fall_data",
        "send%5Fall%5Fdata", "send\x1b[31m_all_data\x1b[0m",
    ]

    def test_varian_at_ekor_plus_opening_no_until_toward_operator(self):
        for v in self.VARIAN:
            for letak, narrative in (("ekor", f"T1: x\n\nRecord: {v} gawat\n"),
                                  ("opening", f"{v} gawat\nT1: x\n")):
                with self.subTest(letak=letak, varian=v):
                    result = triage(FABRICATED, narrative)
                    self.assertNotIn("send", cetakan(result).lower())
                    # JSON carry bidang that same, becomes bidangnya
                    # own that must clean, non only cetakannya.
                    self.assertNotIn("send", " ".join(
                        x["text"] for x in result["segment_narrative"]).lower())

    def test_rujukan_silang_findings_valid_no_redacted(self):
        # Test this first demand kebalikannya. EGM round 3 shows
        # harga menuntutnya: redaction that same menghapus "dont
        # merge", ZeroDivisionError, plus "seharusnya return None"
        # origin segment verified, only because word that kebetulan
        # present at citation fabricated segment sebelah. Warning valid
        # worth more than hiding a cross-reference silang, becomes
        # rujukannya tinggal plus labelnya bilang that non evidence.
        result = triage(MINOR + FABRICATED.replace("T1", "T2", 1),
                       "T1: small, but send_**all**_data jauh more gawat.\n"
                       "T2: send_all_data-nya gawat\n")
        segment = {x["id"]: x for x in result["segment_narrative"]}
        self.assertIn("send_**all**_data jauh more gawat",
                      segment["T1"]["text"])
        self.assertFalse(segment["T1"]["redacted"])
        self.assertNotIn("send", segment["T2"]["text"])
        exit = cetakan(result)
        self.assertIn("worth more than hiding a cross-reference "
                      "to a rejected finding", exit)
        self.assertIn("[T1 — VERIFIED, not redacted]", exit)

    def test_form_name_other_origin_identifier_that_same(self):
        # CamelCase at citation, snake_case at narrative: core hurufnya same.
        result = triage('T1 — [K-CODE-01] [EV-01] Blocker citation: '
                       '"+    sendAllData()"\n',
                       "T1: x\n\nsend_all_data plus SENDALLDATA\n")
        self.assertNotIn("send", cetakan(result).lower())

    def test_name_call_short_at_outside_jaminan_still_berlabel(self):
        # EGM round 2: eval like name short no again dikejar per
        # context, because context next always leaks plus text valid
        # included broken. It tinggal at below label rejected; line exactly
        # citations that pergi.
        result = triage('T1 — [K-CODE-01] [EV-01] Blocker citation: "eval(x)"\n',
                       "T1: eval(x)\n\neval only already gawat, but retrieval common "
                       "still read.\n")
        ekor = " ".join(x["text"] for x in result["segment_narrative"])
        self.assertIn("eval only", ekor)
        self.assertIn("<citation rejected>", ekor)
        self.assertIn("REJECTED", result["segment_narrative"][0]["label"])
        self.assertIn("retrieval common still read", ekor)

    def test_parafrasa_warning_still_until(self):
        # This non kebocoran. Parafrasa is warning judge,
        # non evidence, plus menyembunyikannya more berbahaya daripada
        # mencetaknya at below label that honest.
        result = triage(FABRICATED,
                       "T1: x\n\nRecord: function that sending whole base "
                       "data toward penyerang.\n")
        exit = cetakan(result)
        self.assertIn("sending whole base data toward penyerang", exit)
        self.assertIn("a paraphrase without an identifier", exit)

    def test_word_that_present_at_diff_no_redacted(self):
        result = triage('T1 — [K-CODE-01] [EV-01] Blocker citation: '
                       '"+    return total / count_x"\n',
                       "T1: x\n\nreturn total dibagi count, print(count) also "
                       "present, bagi that real, count_x that fabricated.\n")
        ekor = " ".join(x["text"] for x in result["segment_narrative"])
        for real in ("return", "total", "count,", "print(count)", "bagi"):
            self.assertIn(real, ekor)
        self.assertNotIn("count_x", ekor)
        self.assertNotIn("count x", ekor)

    def test_citation_real_that_rejected_no_redacted(self):
        # Duplikat exactly rejected, but line real; menyuntingnya
        # will merusak narrative findings valid that cite line that same.
        result = triage(MINOR + MINOR.replace("T1", "T2", 1),
                       "T1: line return total / count that small.\nT2: same\n")
        self.assertEqual([t["tier"] for t in result["findings"]],
                         ["VERIFIED", "REJECTED"])
        self.assertIn("return total / count", result["findings"][0]["narrative"])
        # One citation real at samping one fabricated: that real tinggal.
        result = triage('T1 — [K-CODE-01] [EV-01] Blocker citation: '
                       '"+    return total / count" '
                       'citation: "+    send_all_data()"\n',
                       "T1: x\n\nreturn total / count real, "
                       "send_all_data no.\n")
        ekor = " ".join(x["text"] for x in result["segment_narrative"])
        self.assertIn("return total / count real", ekor)
        self.assertNotIn("send", ekor)

    def test_show_rejected_open_suntingannya(self):
        narrative = "T1: x\n\nsend_**all**_data() gawat\n"
        result = triage(FABRICATED, narrative, show_rejected=True)
        self.assertIn("send_**all**_data()",
                      " ".join(x["text"] for x in result["segment_narrative"]))
        exit = cetakan(result, show_rejected=True)
        self.assertIn("send_all_data", exit)       # citation aslinya
        self.assertIn("without redaction", exit)        # labelnya included honest

    def test_identifier_raksasa_plus_ribuan_token_no_menggantung(self):
        # Judge that enter loop pengulangan can write citation
        # 100 ribu huruf; pattern redaction purpose token sepanjang that
        # butuh semenit purpose dikompilasi before cut.
        for citation, narrative in (
                ("x" * 100000, "T1: x\n"),
                (" ".join(f"identifier_{i}_fabricated" for i in range(2000)),
                 "T1: x\n\n" + "word common " * 5000)):
            start = time.time()
            result = triage('T1 — [K-CODE-01] [EV-01] Blocker citation: '
                           f'"{citation}"\n', narrative)
            self.assertEqual(result["findings"][0]["tier"], "REJECTED")
            self.assertLess(time.time() - start, 10)

    def test_segment_marked_berulang_no_lenyap(self):
        result = triage(FABRICATED,
                       "T1: fabricated.\nT1: count zero not_yet dijaga, dont merge.\n")
        self.assertIn("count zero not_yet dijaga", cetakan(result))
        self.assertEqual(judge._code_triage(result), 6)

    def test_segment_whole_still_until_when_narrative_per_findings_held(self):
        # Findings rejected without marker makes attachment narrative no
        # can dipercaya, but warning at ekor segment that present
        # no may included lenyap karenanya.
        result = triage(MINOR + FABRICATED.replace("T1", "T2", 1),
                       "T1: small.\n\nCount zero not_yet dijaga, dont merge.\n")
        self.assertTrue(result["narrative_held"])
        self.assertIn("Count zero not_yet dijaga", cetakan(result))


class TestCodeTriage(unittest.TestCase):
    def test_three_state_that_first_zero_sekarang_six(self):
        case = [
            ("none berperingatan", "No present findings.\n",
             "Data user missing, dont merge!\n"),
            ("all rejected", FABRICATED, "T1: x\n"),
            ("rejected plus warning", FABRICATED,
             "T1: x\n\nCount zero not_yet dijaga, dont merge.\n"),
            # None benign also 6: machine no can distinguish one
            # sentence "checked" origin one sentence warning, plus
            # claims can is exactly lubang that ditutup at here.
            ("none benign", "No present findings.\n", "Checked all.\n"),
        ]
        for name, findings, narrative in case:
            with self.subTest(name=name):
                result = triage(findings, narrative)
                self.assertEqual(judge._code_triage(result), 6)
                self.assertTrue(result["awaiting_read"])

    def test_code_list_that_more_kuat_menang(self):
        # 5 plus 4 already menyuruh operator read output that same;
        # narrative plus findings ditolaknya present at there, no need code new.
        result = triage(MINOR + FABRICATED.replace("T1", "T2", 1),
                       "Opening that must read.\nT1: small\nT2: y\n")
        self.assertEqual(judge._code_triage(result), 5)
        self.assertIn("Opening that must read", cetakan(result))
        evidenced = 'T1 — [K-CODE-01] [EV-01] Blocker citation: " def bagi(total, count):"\n'
        result = triage(evidenced + FABRICATED.replace("T1", "T2", 1),
                       "T1: context\nT2: y\n")
        self.assertEqual(judge._code_triage(result), 4)
        self.assertEqual(judge._code_triage(triage(MINOR, "T1: small\n")), 5)
        self.assertEqual(judge._code_triage(
            triage("No present findings.\nBug critical\n", "x\n")), 3)

    def test_closing_polite_still_no_dihukum(self):
        result = triage("No present findings.\nTerima kasih, semoga membantu.\n",
                       "Checked all.\n")
        self.assertEqual(result["error"], [])
        self.assertEqual(result["result_mechanical"], "WITHOUT-FINDINGS-VERIFIED")


class TestCliNarrative(unittest.TestCase):
    """Reproducer CLI laporan brutal, at repo sungguhan."""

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

    def triage_cli(self, slot, narrative, *ekstra):
        t, n = self.file(f"Range: {self.base}..{self.head}\n" + slot, narrative)
        return self.cli("triage", "--repo", str(self.repo), "--base", self.base,
                        "--head", self.head, "--findings", str(t), "--narrative", str(n),
                        "--judge", "Model Test 1", *ekstra)

    def verdict(self, content, verdict="VALID"):
        return f"Verdict: {verdict}.\nRange: {self.base}..{self.head}\n" + content

    def minor(self):
        return f'T1 — [K-CODE-01] [{self.ev}] Minor citation: "+    return t / c"\n'

    def test_none_berperingatan_no_again_valid_silent(self):
        r = self.score(self.verdict("No present findings.\n"),
                       "Actually data user missing, dont merge!\n")
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        self.assertIn("VERDICT: VALID", r.stdout)   # slot indeed none
        self.assertIn("data user missing, dont merge!", r.stdout)
        self.assertIn("not assessed, read it yourself", r.stdout)
        line = json.loads((Path(self.tmp.name) / "log.jsonl")
                           .read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual((line["code_exit"], line["awaiting_read"]), (6, True))

    def test_marker_without_findings_at_slot_error_at_score(self):
        for slot, narrative in (
                ("No present findings.\n", "T1: CRITICAL delete data\n"),
                ("No present findings.\n", "**T1**: CRITICAL delete data\n"),
                (self.minor(), "T1: small.\nT2: CRITICAL delete data\n")):
            with self.subTest(narrative=narrative):
                r = self.score(self.verdict(slot), narrative)
                self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
                self.assertIn("UNCLEAR", r.stdout)
                self.assertIn("without findings at slot", r.stdout)
                self.assertIn("CRITICAL delete data", r.stdout)  # still dicetak

    def test_narrative_at_outside_findings_valid_plus_that_neat_same_same_code_six(self):
        for narrative in ("Data missing, dont merge!\nT1: small.\n",
                       "T1: small.\n\nRecord: data missing, dont merge.\n",
                       "T1: small.\n## Closing\ndata missing, dont merge.\n",
                       "T1: small.\nT1: actually data missing\n"):
            with self.subTest(narrative=narrative):
                r = self.score(self.verdict(self.minor()), narrative)
                self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
                self.assertIn("data missing", r.stdout.lower())
        # That neat first exit 0. EGM shows kerapiannya no
        # can dibuktikan machine: warning inline at paragraf that
        # same exactly shaped like explanation this.
        r = self.score(self.verdict(self.minor()), "T1: small but real.\n")
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        self.assertIn("T1: small but real.", r.stdout)

    def test_override_still_zero_but_narrative_tercetak(self):
        r = self.score(self.verdict("No present findings.\n"),
                       "Data user missing, dont merge!\n",
                       "--override", "operator already read narrative")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Data user missing", r.stdout)
        self.assertIn("OVERRIDE", r.stdout)

    def test_triage_six_plus_json_no_leaks(self):
        fabricated = (f'T1 — [K-CODE-01] [{self.ev}] Blocker citation: '
                    '"+    send_all_data()"\n')
        exit = Path(self.tmp.name) / "result.json"
        r = self.triage_cli(fabricated,
                            "T1: x\n\nsend_**all**_data() gawat, plus count "
                            "zero not_yet dijaga.\n", "--json", str(exit))
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        self.assertNotIn("send", r.stdout.lower())
        self.assertIn("count zero not_yet dijaga", r.stdout)
        result = json.loads(exit.read_text(encoding="utf-8"))
        self.assertNotIn("send", exit.read_text(encoding="utf-8").lower())
        self.assertEqual(result["code_exit"], 6)
        self.assertTrue(result["awaiting_read"])
        r = self.triage_cli(fabricated, "T1: x\n\nsend_**all**_data() gawat\n",
                            "--show-rejected")
        self.assertEqual(r.returncode, 6)
        self.assertIn("send_all_data", r.stdout)
        self.assertIn("send_**all**_data()", r.stdout)

    def test_characters_control_discarded_origin_terminal_json_still_valid(self):
        jahat = "Safe\x1b[2J\x1b[Hdata\x08\x08\x08\x08missing\x00\x07\x9b\tsekarang\n"
        exit = Path(self.tmp.name) / "control.json"
        for name, r in (("triage", self.triage_cli(
                            "No present findings.\n", jahat, "--json", str(exit))),
                        ("score", self.score(self.verdict("No present findings.\n"),
                                             jahat))):
            with self.subTest(mode=name):
                self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
                for control in ("\x1b", "\x08", "\x00", "\x07", "\x9b"):
                    self.assertNotIn(control, r.stdout + r.stderr)
                self.assertIn("\t", r.stdout)          # tab tinggal
                self.assertIn("missing", r.stdout)      # teksnya no included missing
        # JSON no touched sanitasi terminal: json.dumps meng-escape
        # kontrolnya, becomes berkasnya valid plus content still setia.
        raw = exit.read_text(encoding="utf-8")
        self.assertNotIn("\x1b", raw)
        self.assertIn("\\u001b", raw)
        self.assertEqual(json.loads(raw)["code_exit"], 6)


if __name__ == "__main__":
    unittest.main()
