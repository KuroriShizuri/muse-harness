#!/usr/bin/env python3
"""Akselerator pencarian optional (Konoha) — frugal token evidence.

Konoha OPTIONAL: not section clone this, not must for memasang
or run harness, and no unduhan external that
is needed. If operator mengonfigurasikannya explicitly through env,
`token_efficient_grep` return only line that match,
not ribuan line raw. Its without, grep
raw / read file ordinary is path normal and snapshot savings
skipped recorded by caller (field number null + konoha_error),
never dipalsukan become zero. Call module this in a way
explicit remain fail hard (KonohaError) if CLI/helper no
or its output cannot parsed.

Module this (stdlib only) providing three function:
  savings_snapshot()  — read penghitung frugal CLI Konoha (NOT zero
                        silent-silent if fail: raise KonohaError).
  grep(pattern, dir)  — panggil helper MCP token_efficient_grep.
  check_calls_grew()  — True if today_calls rise between two snapshot.

Configuration through environment (without path local operator):
  KONOHA_CLI         — executable CLI Konoha; without this no
                       auto-discovery (optional explicit-only).
  KONOHA_MCP_HELPER  — script helper MCP; without this grep() raise
                       KonohaError not-configured.

Output savings_snapshot(): dict
  {"today_calls": int, "today_tokens": int, "today_pct": int|None,
   "last7_calls": int, "last7_tokens": int, "last7_pct": int|None,
   "all_calls": int, "all_tokens": int, "all_pct": int|None}
Token "~52.3k" parsed become 52300, "~3.61M" become 3610000, "~0" become 0.
Line "no data" -> tokens 0, pct None.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

def _cli_default():
    # Explicit-env-only: without KONOHA_CLI no auto-discovery
    # PATH/npm-global, so that "optional only if is called explicit"
    # correct in code, not only in document.
    env = os.environ.get("KONOHA_CLI")
    return Path(env) if env else None


KONOHA_CLI = _cli_default()
_env_helper = os.environ.get("KONOHA_MCP_HELPER")
KONOHA_MCP_HELPER = Path(_env_helper) if _env_helper else None

_SAVINGS_LINE_RE = re.compile(
    r"(Today|Last 7 Days|All Time):\s+(\d+)\s+calls\s+~([\d.,]+[kKmM]?)\s+tokens\s+(\d+%|no data)")
_GREP_ENTRY_RE = re.compile(r"^\[([^:\]]+):(\d+)\]\s?(.*)$")
_GREP_SHOWING_RE = re.compile(r"^Showing\s+(\d+)\s+of\s+(\d+)\s+matches")


class KonohaError(RuntimeError):
    """Konoha cannot used / its output cannot parsed.

    Deliberately fail hard: return zero silent-silent will make
    report frugal visible correct even though no call Konoha
    at all.
    """


def _tokens_to_int(raw):
    suffix = ""
    if raw and raw[-1] in "kKmM":
        suffix = raw[-1].lower()
        raw = raw[:-1]
    raw = raw.replace(",", ".")
    try:
        value = float(raw)
    except ValueError:
        raise KonohaError("number token cannot parsed: %r" % raw)
    if suffix == "k":
        value *= 1000
    elif suffix == "m":
        value *= 1_000_000
    return int(round(value))


def parse_savings_output(text):
    """Parse output `konoha savings` become dict snapshot.

    Raise KonohaError if not any line Total Savings that
    found (format CLI change / output not from `konoha savings`).
    """
    found = {}
    for line in text.splitlines():
        m = _SAVINGS_LINE_RE.search(line)
        if not m:
            continue
        label, calls, tokens, pct = m.groups()
        key = {"Today": "today", "Last 7 Days": "last7",
               "All Time": "all"}[label]
        found[key + "_calls"] = int(calls)
        found[key + "_tokens"] = _tokens_to_int(tokens)
        found[key + "_pct"] = None if pct == "no data" else int(pct.rstrip("%"))
    for key in ("today", "last7", "all"):
        if key + "_calls" not in found:
            raise KonohaError(
                "line %r not found in output `konoha savings` "
                "(format CLI change?)" % key)
    return found


def savings_snapshot(cli=None):
    """Run CLI `konoha savings` (full path) and uraikan its result.

    Raise KonohaError if CLI no, fail run, or
    its output cannot parsed. Never return zero
    silent-silent.
    """
    cli = Path(cli) if cli is not None else KONOHA_CLI
    if cli is None:
        raise KonohaError("CLI Konoha not configured — "
                          "set env KONOHA_CLI if want its using")
    if not cli.exists():
        raise KonohaError(
            "CLI Konoha not found in %s — Konoha optional; set "
            "env KONOHA_CLI to executable-nya if want its using" % cli)
    try:
        proc = subprocess.run([str(cli), "savings"], capture_output=True,
                              text=True, timeout=120,
                              cwd=str(Path.home()))
    except (OSError, subprocess.TimeoutExpired) as e:
        raise KonohaError("fail run %s: %s" % (cli, e))
    if proc.returncode != 0:
        raise KonohaError(
            "`konoha savings` exit %d: %s" % (proc.returncode,
                                              proc.stderr.strip()[:300]))
    return parse_savings_output(proc.stdout)


def _content_text(result):
    """Merge all item text from result.content (payload MCP)."""
    if not isinstance(result, dict):
        return ""
    text = ""
    for item in result.get("content") or []:
        if isinstance(item, dict) and item.get("type") == "text":
            text += item.get("text") or ""
    return text


def _unwrap_error_text(text):
    """If text is JSON {"error": "..."}, return value error-nya.

    Helper write cause actually to result.content in form
    that, temporary stderr only contains line init.
    """
    try:
        inner = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text
    if isinstance(inner, dict) and inner.get("error"):
        return str(inner["error"])
    return text


def _parse_grep_result_text(text):
    """Parse text result token_efficient_grep become {"matches", "total"}.

    Raise KonohaError if text non-empty but not pregnant one
    also line entry `[file:line] text` and no line
    "Showing N of M matches" — that mean format output helper
    change, not "pattern no" (result without match that valid
    return text Empty).
    """
    matches = []
    total = None
    for line in text.splitlines():
        m = _GREP_SHOWING_RE.match(line)
        if m:
            total = int(m.group(2))
            continue
        m = _GREP_ENTRY_RE.match(line)
        if m:
            matches.append({"file": m.group(1), "line": int(m.group(2)),
                            "text": m.group(3)})
    if total is None and not matches and text.strip():
        raise KonohaError(
            "format output helper change: text non-empty without line "
            "entry and without line 'Showing N of M': %r" % text[:300])
    if total is None:
        total = len(matches)
    return {"matches": matches, "shown": len(matches), "total": total}


def grep(pattern, directory, max_matches=5, helper=None):
    """Panggil helper MCP token_efficient_grep; return match only.

    Return: {"matches": [{"file", "line", "text"}], "shown": int,
             "total": int}. Pattern mismatch -> 0 match, not error.
    Helper fail (exit not 0 / JSON broken / isError / payload without
    'result' / format change) -> KonohaError. Message error menyertakan
    cause actually from payload helper, not only line init
    in stderr.
    """
    helper = Path(helper) if helper is not None else KONOHA_MCP_HELPER
    if helper is None:
        raise KonohaError(
            "helper MCP Konoha not configured — Konoha optional; "
            "set env KONOHA_MCP_HELPER if want its using")
    if not helper.exists():
        raise KonohaError("helper MCP Konoha not found in %s" % helper)
    args = json.dumps({"pattern": pattern, "dir": str(directory),
                       "max_matches": int(max_matches)}, ensure_ascii=False)
    try:
        proc = subprocess.run(
            [sys.executable, str(helper), "call-tool",
             "--name", "token_efficient_grep", "--arguments", args],
            capture_output=True, text=True, timeout=180,
            cwd=str(Path.home()))
    except (OSError, subprocess.TimeoutExpired) as e:
        raise KonohaError("fail run helper MCP: %s" % e)
    if proc.returncode != 0:
        # Cause actually exists in payload JSON stdout
        # (result.content), not in stderr (only line init).
        detail = ""
        try:
            payload = json.loads(proc.stdout)
            if isinstance(payload, dict):
                detail = _unwrap_error_text(
                    _content_text(payload.get("result")))
        except (json.JSONDecodeError, TypeError):
            detail = ""
        if not detail:
            detail = proc.stderr.strip()[:300]
        raise KonohaError("helper MCP exit %d: %s"
                          % (proc.returncode, detail))
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise KonohaError("output helper MCP not JSON: %r"
                          % proc.stdout[:300])
    if not isinstance(payload, dict) or "result" not in payload:
        raise KonohaError("payload helper MCP without key 'result' "
                          "(format change?): %r" % proc.stdout[:300])
    result = payload.get("result") or {}
    if result.get("isError"):
        detail = _unwrap_error_text(_content_text(result))
        raise KonohaError("token_efficient_grep isError: %s"
                          % (detail or "without message")[:300])
    return _parse_grep_result_text(_content_text(result))


def check_calls_grew(before, after):
    """True if today_calls rise from `before` to `after`.

    Second snapshot must have key "today_calls" (int) — if not,
    ValueError, not False silent-silent.
    """
    for name, snap in (("before", before), ("after", after)):
        if not isinstance(snap, dict) or "today_calls" not in snap:
            raise ValueError("snapshot %s not have today_calls" % name)
    return after["today_calls"] > before["today_calls"]


# Output example `konoha savings` 29 Nov 2026 (for self-test V1).
_SAMPLE_SAVINGS = """    Tiktoken Accuracy (cl100k_base): 4.078 bytes/token

    Total Savings

    Total Savings Metric
    Today:           2 calls   ~52.3k   tokens   100%
    Last 7 Days:     5 calls   ~134.5k  tokens   100%
    All Time:      262 calls   ~3.61M   tokens   94%
"""

_SAMPLE_NODATA = """    Total Savings Metric
    Today:           0 calls   ~0       tokens   no data
    Last 7 Days:     0 calls   ~0       tokens   no data
    All Time:        0 calls   ~0       tokens   no data
"""


def self_test():
    # V1: parse output example 29 Nov 2026 — number exactly.
    s = parse_savings_output(_SAMPLE_SAVINGS)
    assert s["today_calls"] == 2 and s["today_tokens"] == 52300, s
    assert s["today_pct"] == 100, s
    assert s["last7_calls"] == 5 and s["last7_tokens"] == 134500, s
    assert s["all_calls"] == 262 and s["all_tokens"] == 3610000, s
    assert s["all_pct"] == 94, s
    # V2: variant "no data" -> token 0, pct None.
    n = parse_savings_output(_SAMPLE_NODATA)
    assert n["today_calls"] == 0 and n["today_tokens"] == 0, n
    assert n["today_pct"] is None and n["all_pct"] is None, n
    # V3: output garbage -> KonohaError, not zero silent-silent.
    try:
        parse_savings_output("no number in here\n")
    except KonohaError:
        pass
    else:
        raise AssertionError("V3: output garbage must raise KonohaError")
    # V4/V5/V8 grep real + V7 snapshot live only if Konoha
    # configured in environment this (optional, not section
    # clone): without configuration section live skipped recorded,
    # vector false V10 remain closing path grep() end to end.
    canvas = Path(__file__).resolve().parent.parent
    helper_live = (KONOHA_MCP_HELPER is not None
                   and KONOHA_MCP_HELPER.exists())
    if helper_live:
        # V4: grep real on canvas, pattern that EXISTS.
        r4 = grep("REKOMENDASI", canvas / "references", max_matches=5)
        assert r4["total"] >= 1 and r4["shown"] >= 1, r4
        assert r4["total"] >= r4["shown"], r4
        assert all(set(m) == {"file", "line", "text"}
                   for m in r4["matches"]), r4
        # V5: grep real, pattern that No -> 0 match, not error.
        # (Pattern dirakit from potongan so that string its intact not
        # appear in file this itself and make V5 finding
        # dirinya.)
        absent = "zz-tidak-ada-" + "pola-" + "ini-zzq"
        r5 = grep(absent, canvas, max_matches=5)
        assert r5["total"] == 0 and r5["matches"] == [], r5
    elif KONOHA_MCP_HELPER is None:
        print("self-test: grep live skipped (KONOHA_MCP_HELPER "
              "not configured; Konoha optional)")
    else:
        print("self-test: grep live skipped (KONOHA_MCP_HELPER=%s "
              "no; Konoha optional)" % KONOHA_MCP_HELPER)
    # V6: check_calls_grew second direction + without key -> ValueError.
    assert check_calls_grew({"today_calls": 2}, {"today_calls": 3}) is True
    assert check_calls_grew({"today_calls": 3}, {"today_calls": 3}) is False
    assert check_calls_grew({"today_calls": 3}, {"today_calls": 2}) is False
    try:
        check_calls_grew({}, {"today_calls": 1})
    except ValueError:
        pass
    else:
        raise AssertionError("V6: snapshot without today_calls must ValueError")
    # V7: snapshot live from CLI — only sanity structural, without
    # number exactly (number move every times exists call
    # Konoha); skipped recorded if CLI no (optional).
    live = None
    if KONOHA_CLI is not None and KONOHA_CLI.exists():
        live = savings_snapshot()
        for key in ("today_calls", "today_tokens", "last7_calls",
                    "last7_tokens", "all_calls", "all_tokens"):
            assert isinstance(live[key], int) and live[key] >= 0, (key, live)
        for key in ("today_pct", "last7_pct", "all_pct"):
            assert live[key] is None or 0 <= live[key] <= 100, (key, live)
    else:
        print("self-test: snapshot live skipped (CLI Konoha not "
              "exists; Konoha optional)")
    # V8: grep() free-cwd — panggil from /tmp (F-J13D-1). Subprocess
    # helper now using cwd explicit (home), become cwd caller
    # must not memengaruhi result.
    if helper_live:
        prev_cwd = os.getcwd()
        try:
            os.chdir("/tmp")
            r8 = grep("REKOMENDASI", canvas / "references",
                      max_matches=5)
        finally:
            os.chdir(prev_cwd)
        assert r8["total"] >= 1 and r8["shown"] >= 1, r8
    # V9: _parse_grep_result_text — text empty -> 0 match (result valid
    # without match); entry + Showing -> number correct; text random
    # non-empty -> KonohaError (F-J13D-2).
    p9a = _parse_grep_result_text("")
    assert p9a == {"matches": [], "shown": 0, "total": 0}, p9a
    p9b = _parse_grep_result_text("[f.md:3] one\nShowing 1 of 1 matches.")
    assert p9b["total"] == 1 and len(p9b["matches"]) == 1, p9b
    assert p9b["matches"][0] == {"file": "f.md", "line": 3,
                                 "text": "satu"}, p9b
    try:
        _parse_grep_result_text("text random without format\nline other\n")
    except KonohaError as e:
        assert "format output helper change" in str(e), e
    else:
        raise AssertionError("V9: text random must raise KonohaError")
    # V10: helper false — (a) payload without key 'result' -> raise;
    # (b) text non-empty without format -> raise (F-J13D-2, end to
    # end); (c) isError contains {"error": ...} -> message load
    # cause actually (F-J13D-3); (d) exit 1 + payload JSON error
    # -> message load its cause, not only stderr (F-J13D-3).
    import shutil
    import tempfile
    fake_dir = tempfile.mkdtemp(prefix="konoha-fake-")
    try:
        fake = Path(fake_dir) / "fake_helper.py"
        fake.write_text(
            "import json, os, sys\n"
            "sys.stdout.write(os.environ.get('FAKE_PAYLOAD', ''))\n"
            "sys.exit(int(os.environ.get('FAKE_EXIT', '0')))\n")

        def _grep_fake(payload, exit_code=0):
            os.environ["FAKE_PAYLOAD"] = payload
            os.environ["FAKE_EXIT"] = str(exit_code)
            try:
                return grep("apa-saja", canvas, helper=fake)
            finally:
                os.environ.pop("FAKE_PAYLOAD", None)
                os.environ.pop("FAKE_EXIT", None)

        def _expect_konoha(fragment, payload, exit_code=0):
            try:
                _grep_fake(payload, exit_code)
            except KonohaError as e:
                assert fragment in str(e), e
            else:
                raise AssertionError(
                    "V10: must raise KonohaError contains %r" % fragment)

        _expect_konoha("without key 'result'",
                       '{"jsonrpc": "2.0", "id": 1}')
        _expect_konoha("format output helper change",
                       '{"jsonrpc": "2.0", "id": 1, "result": '
                       '{"content": [{"type": "text", "text": '
                       '"text random without format\\n"}], "isError": false}}')
        err_json = json.dumps({"error": "Path outside workspace: /tmp/x"})
        _expect_konoha("Path outside workspace: /tmp/x",
                       json.dumps({"jsonrpc": "2.0", "id": 1, "result": {
                           "content": [{"type": "text", "text": err_json}],
                           "isError": True}}))
        _expect_konoha("Path outside workspace: /tmp/x",
                       json.dumps({"jsonrpc": "2.0", "id": 1, "result": {
                           "content": [{"type": "text", "text": err_json}],
                           "isError": True}}), exit_code=1)
    finally:
        shutil.rmtree(fake_dir, ignore_errors=True)
    # V11: without configuration, grep() explicit fail hard with
    # reason optional (not zero silent-silent, not path local).
    if KONOHA_MCP_HELPER is None:
        try:
            grep("apa-saja", canvas)
        except KonohaError as e:
            assert "not configured" in str(e), e
            assert "KONOHA_MCP_HELPER" in str(e), e
        else:
            raise AssertionError(
                "V11: grep without helper must raise KonohaError")
    print("self-test: OK (konoha_usage: parse example + no-data + garbage "
          "raise + grep exists/not-exists/free-cwd if configured + "
          "check_calls_grew + snapshot live if exists + "
          "format-change raise + message error original + "
          "without-configuration raise)")
    if live is not None:
        print("snapshot live: today %d calls ~%d token, all %d calls "
              "~%d token (%s%%)" % (live["today_calls"],
                                    live["today_tokens"],
                                    live["all_calls"],
                                    live["all_tokens"],
                                    live["all_pct"]))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--snapshot", action="store_true",
                    help="cetak snapshot savings JSON")
    ap.add_argument("--grep", metavar="POLA",
                    help="pattern regex for token_efficient_grep")
    ap.add_argument("--dir", default=".", help="directory grep")
    ap.add_argument("--max-matches", type=int, default=5)
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if args.snapshot:
        print(json.dumps(savings_snapshot(), ensure_ascii=False, indent=2))
        return 0
    if args.grep:
        print(json.dumps(grep(args.grep, args.dir, args.max_matches),
                         ensure_ascii=False, indent=2))
        return 0
    ap.error("need wrong one: --self-test, --snapshot, or --grep Pattern")


if __name__ == "__main__":
    raise SystemExit(main())
