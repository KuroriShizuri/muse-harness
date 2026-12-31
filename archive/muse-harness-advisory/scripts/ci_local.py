#!/usr/bin/env python3
"""Local CI mirror for muse-harness.

One command that runs exactly what hosted CI will run once
enabled (see CI.md), so the check is
reproducible on any machine with Python 3.10+ and git — no hosted
CI account, no workflow scope, no network, no model call:

    python3 scripts/ci_local.py           # full battery
    python3 scripts/ci_local.py --quick   # fast subset
    python3 scripts/ci_local.py --self-test

Full mode runs the skeleton-table drift check, the calibration CI
self-test (which itself runs the self-tests of all harness scripts,
validates the 102 calibration cases, and builds one packet per
case), plus help smoke checks. Quick mode runs the same drift
check, the three fastest high-signal self-tests, plus the same
help smoke; it is a pre-push sanity check, not a substitute for
the full battery before merging.

The drift check regenerates the Rust skeleton table
(tools/judge-harness-rs/src/skeleton_table.rs) from this
interpreter's unicodedata plus the homoglyph table in
scripts/judge_out.py and fails on any difference, so a hand-edited
table entry or a homoglyph change without regeneration fails CI.
Regeneration is only meaningful under the pinned Unicode version
(UNICODE_PIN in gen_skeleton_table.py; Python 3.12 ships Unicode
15.0.0, Python 3.10 ships an older Unicode): under a mismatched
unicodedata this runner skips the check with a loud notice instead
of failing a clean tree, and the hosted rust-parity job (pinned
Python 3.12) runs gen_skeleton_table.py --check unconditionally
as the binding gate — bumping that job's Python past the pin, or
the pin without regenerating, fails there. The self-test also
verifies that step still exists, unconditional, in the rust-parity
job of .github/workflows/ci.yml, so deleting or gating it fails
the full battery instead of silently dropping the pin gate.
See CI.md.

Exit code is 0 only if every command exits 0. Failures are listed
by name at the end; nothing is silently skipped.
"""
import argparse
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

SKELETON_CHECK = (
    "skeleton table drift check (gen_skeleton_table --check)",
    ["tools/judge-harness-rs/gen_skeleton_table.py", "--check"])

FULL = [
    SKELETON_CHECK,
    ("ci_calibration self-test (all script self-tests + 102 cases)",
     ["scripts/ci_calibration.py", "--self-test"]),
    ("parse_verdict --help", ["scripts/parse_verdict.py", "--help"]),
    ("preflight --help", ["scripts/preflight.py", "--help"]),
    ("doc_lint standalone docs", ["scripts/doc_lint.py"]),
    ("doc_semantic self-test", ["scripts/doc_semantic.py", "--self-test"]),
]

QUICK = [
    SKELETON_CHECK,
    ("run_judge self-test", ["scripts/run_judge.py", "--self-test"]),
    ("monitor self-test", ["scripts/monitor.py", "--self-test"]),
    ("turn_outcome self-test", ["scripts/turn_outcome.py", "--self-test"]),
    ("parse_verdict --help", ["scripts/parse_verdict.py", "--help"]),
    ("preflight --help", ["scripts/preflight.py", "--help"]),
    ("doc_lint standalone docs", ["scripts/doc_lint.py"]),
    ("doc_semantic self-test", ["scripts/doc_semantic.py", "--self-test"]),
]


def skeleton_pin():
    """UNICODE_PIN from gen_skeleton_table.py, or None if unreadable.

    Parsed, not duplicated, so the pin has one source of truth.
    """
    try:
        text = (ROOT / SKELETON_CHECK[1][0]).read_text(
            encoding="utf-8")
    except OSError:
        return None
    match = re.search(r'^UNICODE_PIN = "([^"]+)"', text, re.M)
    return match.group(1) if match else None


CI_WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"


def _yaml_key(name):
    """A mapping key as YAML allows it written: plain or quoted."""
    return rf'(?:{name}|"{name}"|\'{name}\')'


# Gating keys in every spelling YAML (or a case-insensitive reader)
# could honour: plain/quoted, space before the colon, any case.
# Matching wider than YAML here only ever fails closed.
_GATE_KEY = (rf'(?:{_yaml_key("if")}'
             rf'|{_yaml_key("continue-on-error")})')
_JOB_HEADER = re.compile(
    rf'^  {_yaml_key("rust-parity")} *:(?: +#.*)? *$')
_JOB_HEADER_COUNT = re.compile(
    rf'^  {_yaml_key("rust-parity")} *:', re.I)
_JOB_GATE = re.compile(rf'^    {_GATE_KEY}[ \t]*:', re.I)
_STEP_GATE = re.compile(
    rf'^(?:        |      - +){_GATE_KEY}[ \t]*:', re.I)
_STEPS_KEY = re.compile(rf'^    {_yaml_key("steps")}[ \t]*:', re.I)
_STEP_RUN_KEY = re.compile(
    rf'^(?:        |      - +){_yaml_key("run")}[ \t]*:', re.I)
# The run line counts only at the exact step-key indentation
# (8 spaces, or first key after "      - "), so a decoy "run:"
# nested under env:/with:/a block scalar (indent >= 9) never
# counts. Literal spaces only: a non-breaking space before the
# colon is a different YAML key, not this command.
_SKELETON_CMD = (r"python3 +tools/judge-harness-rs/"
                 r"gen_skeleton_table\.py +--check")
SKELETON_RUN = re.compile(
    rf'^(?:        |      - +){_yaml_key("run")} *: *'
    rf'(?:{_SKELETON_CMD}|"{_SKELETON_CMD}"|\'{_SKELETON_CMD}\')'
    rf'(?: +#.*)? *$')
# Spellings a text scan cannot resolve safely -- explicit keys
# ("? if"), merge keys ("<<: *anchor" injecting if/run), and
# double-quoted keys with escapes ("i\u0066" is the key "if") --
# fail closed wherever they could carry the gate.
_EXPLICIT_OR_MERGE = r'(?:\?(?:[ \t]|$)|<<[ \t]*:)'
_JOBS_LEVEL_SUSPECT = re.compile(
    rf'^(?:|  )(?:{_EXPLICIT_OR_MERGE}|"[^"\n]*\\)')
_JOB_LEVEL_SUSPECT = re.compile(
    rf'^    (?:{_EXPLICIT_OR_MERGE}|"[^"\n]*\\)')
_STEP_LEVEL_SUSPECT = re.compile(
    rf'^(?:        |      - +)(?:{_EXPLICIT_OR_MERGE}|"[^"\n]*\\)')


def workflow_has_skeleton_step(text):
    """True iff ci.yml's rust-parity job runs the drift check.

    Text-level, indentation-aware (no YAML dependency): the step
    must sit inside the single rust-parity job block, its run
    line must be exactly the --check command at step-key
    indentation (a commented-out, altered, or nested decoy line
    does not count), and neither the step nor the job may carry
    an if:/continue-on-error: -- in any YAML spelling, including
    as the step's first key ("- if: false") -- that could gate
    it off. Duplicate job/steps/run keys, explicit or merge
    keys, and escaped quoted keys fail closed, as does deleting
    the step or the whole job. Comment and blank lines never
    end the job block (YAML ignores them at any indentation).
    """
    lines = text.splitlines()
    seen_content = False
    for ln in lines:
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        # A second YAML document could shadow the first; a
        # leading "---" is the one harmless spelling.
        if re.match(r"^(?:\.\.\.(?:[ \t]|$)|---(?:[ \t]|$))", ln) \
                and seen_content:
            return False
        if _JOBS_LEVEL_SUSPECT.match(ln):
            return False
        seen_content = True
    headers = [i for i, ln in enumerate(lines)
               if _JOB_HEADER_COUNT.match(ln)]
    if len(headers) != 1 or not _JOB_HEADER.match(lines[headers[0]]):
        return False
    job = headers[0]
    end = len(lines)
    for i in range(job + 1, len(lines)):
        ln = lines[i]
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        if len(ln) - len(ln.lstrip(" ")) < 4:
            end = i
            break
    block = lines[job + 1:end]
    if any(_JOB_GATE.match(ln) or _JOB_LEVEL_SUSPECT.match(ln)
           or re.match(r"^ +\t", ln) for ln in block):
        return False
    if sum(1 for ln in block if _STEPS_KEY.match(ln)) != 1:
        return False
    # Split the job block into steps ("      - ..." items).
    steps, current = [], None
    for ln in block:
        if re.match(r"^      -(?:[ \t]|$)", ln):
            current = [ln]
            steps.append(current)
        elif current is not None:
            current.append(ln)
    for step in steps:
        if not any(SKELETON_RUN.match(ln) for ln in step):
            continue
        # A gated copy is fine beside an ungated one; a duplicate
        # run key or an unresolvable key spelling is ambiguous
        # across parsers, so it fails closed outright.
        if any(_STEP_LEVEL_SUSPECT.match(ln) for ln in step):
            return False
        if sum(1 for ln in step if _STEP_RUN_KEY.match(ln)) != 1:
            return False
        if any(_STEP_GATE.match(ln) for ln in step):
            continue
        return True
    return False


def effective_commands(commands, unidata_version, pin):
    """(commands to run, skeleton check skipped?).

    The drift check runs only when this interpreter's unicodedata
    matches the pin; a mismatch skips exactly that one command
    (announced by the caller, never silent). An unreadable pin
    fails closed: the check stays in and errors on its own.
    """
    if pin is None or unidata_version == pin:
        return list(commands), False
    kept = [c for c in commands if c is not SKELETON_CHECK]
    return kept, len(kept) != len(commands)


def run_all(commands, runner=None):
    """Run each (name, argv) with the current interpreter.

    Returns (ok, [(name, returncode, seconds), ...]). A command
    that cannot even start counts as a failure with returncode
    None, never as a skip.
    """
    if runner is None:
        def runner(argv):
            return subprocess.run(
                [sys.executable, *argv], cwd=str(ROOT)).returncode
    results = []
    for name, argv in commands:
        print(f"== {name}: python3 {' '.join(argv)}", flush=True)
        start = time.time()
        try:
            code = runner(argv)
        except OSError as exc:
            print(f"   could not start: {exc}", flush=True)
            code = None
        elapsed = time.time() - start
        print(f"   exit {code} in {elapsed:.1f}s", flush=True)
        results.append((name, code, elapsed))
    ok = all(code == 0 for _, code, _ in results)
    return ok, results


def self_test():
    checks = []

    def check(name, cond, detail=None):
        if not cond:
            raise AssertionError(f"{name} :: {detail!r}")
        checks.append(name)

    # Command lists are the contract with hosted CI (CI.md): the
    # full battery must include the calibration CI and help smoke,
    # quick mode must be a strict subset of distinct commands.
    full_argv = [tuple(argv) for _, argv in FULL]
    quick_argv = [tuple(argv) for _, argv in QUICK]
    check("full includes ci_calibration self-test",
          ("scripts/ci_calibration.py", "--self-test") in full_argv)
    check("full includes both help smoke checks",
          ("scripts/parse_verdict.py", "--help") in full_argv
          and ("scripts/preflight.py", "--help") in full_argv)
    check("quick has no duplicate commands",
          len(set(quick_argv)) == len(quick_argv))
    skeleton_argv = ("tools/judge-harness-rs/gen_skeleton_table.py",
                     "--check")
    check("full and quick both include the skeleton drift check",
          skeleton_argv in full_argv and skeleton_argv in quick_argv)
    check("skeleton pin parses from the generator",
          skeleton_pin() is not None, skeleton_pin())
    # The hosted rust-parity step is the binding pin gate; if it
    # is deleted or gated off, this self-test (run by the full
    # battery) must go red instead of the gate vanishing silently.
    try:
        workflow = CI_WORKFLOW.read_text(encoding="utf-8")
    except OSError:
        workflow = ""
    check("ci.yml rust-parity runs the skeleton drift check",
          workflow_has_skeleton_step(workflow), str(CI_WORKFLOW))
    # Mutation pins on a synthetic workflow (not string surgery
    # on the real ci.yml, so reformatting the real file cannot
    # silently no-op a pin): every spelling that deletes, gates,
    # decoys, or duplicates the step must read as absent, and
    # every harmless respelling must still read as present.
    cmd = ("python3 tools/judge-harness-rs/"
           "gen_skeleton_table.py --check")
    run_line = f"        run: {cmd}\n"
    step = f"      - name: skeleton\n{run_line}"
    synthetic = ("jobs:\n  rust-parity:\n"
                 "    runs-on: ubuntu-24.04\n    steps:\n" + step)
    mutations = [
        ("synthetic workflow passes", synthetic, True),
        ("deleted skeleton step",
         synthetic.replace(step, ""), False),
        ("commented-out skeleton step",
         synthetic.replace(run_line, "        # " + run_line.strip()
                           + "\n"), False),
        ("gated skeleton step",
         synthetic.replace(run_line, "        if: false\n"
                           + run_line), False),
        ("step if as first key",
         synthetic.replace(step, "      - if: false\n"
                           f"        name: skeleton\n{run_line}"),
         False),
        ("step continue-on-error as first key",
         synthetic.replace(step, "      - continue-on-error: true\n"
                           + run_line), False),
        ("step quoted if key",
         synthetic.replace(run_line, '        "if": false\n'
                           + run_line), False),
        ("step spaced if key",
         synthetic.replace(run_line, "        if : false\n"
                           + run_line), False),
        ("step quoted continue-on-error key",
         synthetic.replace(run_line,
                           "        'continue-on-error' : true\n"
                           + run_line), False),
        ("job quoted if key",
         synthetic.replace("  rust-parity:\n",
                           '  rust-parity:\n    "if": false\n'),
         False),
        ("job spaced continue-on-error key",
         synthetic.replace("  rust-parity:\n",
                           "  rust-parity:\n"
                           "    continue-on-error : true\n"), False),
        ("case-variant gating key",
         synthetic.replace(run_line, "        IF: false\n"
                           + run_line), False),
        ("escaped quoted gating key",
         synthetic.replace(run_line, '        "i\\u0066": false\n'
                           + run_line), False),
        ("explicit gating key",
         synthetic.replace(run_line, "        ? if\n"
                           "        : false\n" + run_line), False),
        ("merge key in skeleton step",
         synthetic.replace(step, "      - name: skeleton\n"
                           "        x-gate: &g {if: false}\n"
                           "        <<: *g\n" + run_line), False),
        ("decoy run nested under env",
         synthetic.replace(step, "      - name: decoy\n"
                           "        env:\n"
                           f"          run: {cmd}\n"
                           "        run: true\n"), False),
        ("decoy run in block scalar",
         synthetic.replace(step, "      - name: decoy\n"
                           "        run: |\n"
                           f"          run: {cmd}\n"), False),
        ("duplicate run key",
         synthetic.replace(run_line, run_line
                           + '        "run": true\n'), False),
        ("duplicate steps key",
         synthetic + "    steps:\n      - run: true\n", False),
        ("duplicate quoted job header",
         synthetic + '  "rust-parity":\n'
         "    runs-on: ubuntu-24.04\n    steps:\n"
         "      - run: true\n", False),
        ("job if after dedented comment",
         synthetic + "  # comment\n    if: false\n", False),
        ("second YAML document",
         synthetic + "---\njobs: {}\n", False),
        ("run as first key ungated",
         synthetic.replace(step, f"      - run: {cmd}\n"), True),
        ("quoted run key and value",
         synthetic.replace(run_line, f'        "run": "{cmd}"\n'),
         True),
        ("env var named if",
         synthetic.replace(run_line, "        env:\n"
                           "          if: something\n" + run_line),
         True),
        ("dedented comment before skeleton step",
         synthetic.replace(step, "  # comment\n" + step), True),
        ("gated copy beside ungated step",
         synthetic.replace(step, "      - name: gated\n"
                           "        if: false\n" + run_line + step),
         True),
    ]
    for name, text, expected in mutations:
        check(f"workflow check: {name}",
              workflow_has_skeleton_step(text) is expected, name)
    kept, skipped = effective_commands(QUICK, "15.0.0", "15.0.0")
    check("matching unicodedata keeps the drift check",
          kept == QUICK and skipped is False)
    kept, skipped = effective_commands(QUICK, "13.0.0", "15.0.0")
    check("mismatched unicodedata skips only the drift check",
          skipped is True and len(kept) == len(QUICK) - 1
          and SKELETON_CHECK not in kept, kept)
    kept, skipped = effective_commands(QUICK, "13.0.0", None)
    check("unreadable pin fails closed, drift check stays in",
          kept == QUICK and skipped is False)
    check("every command targets an existing script",
          all((ROOT / argv[0]).is_file() for argv in full_argv + quick_argv))

    # Failure propagation: one failing command fails the run, the
    # rest still run, and the failure is named in the results.
    seen = []

    def fake_runner(argv):
        seen.append(tuple(argv))
        return 3 if argv[0].endswith("monitor.py") else 0

    ok, results = run_all(QUICK, runner=fake_runner)
    check("one failure fails the whole run", ok is False)
    check("all commands still ran after the failure",
          len(seen) == len(QUICK), seen)
    check("failure is named with its exit code",
          ("monitor self-test", 3) in [(n, c) for n, c, _ in results],
          results)

    # A command that cannot start is a failure, not a skip.
    def broken_runner(argv):
        raise OSError("simulated missing interpreter")

    ok, results = run_all(QUICK[:1], runner=broken_runner)
    check("unstartable command fails, never skips",
          ok is False and results[0][1] is None, results)

    # All-green path.
    ok, _ = run_all(QUICK, runner=lambda argv: 0)
    check("all exit 0 means ok", ok is True)

    print(f"self-test: OK (ci_local: {len(checks)} checks — command "
          "contract, failure propagation, no silent skip)")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run the muse-harness CI battery locally.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--quick", action="store_true",
                      help="fast subset (pre-push sanity, not merge gate)")
    mode.add_argument("--self-test", action="store_true",
                      help="test this runner itself, run no battery")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    commands = QUICK if args.quick else FULL
    pin = skeleton_pin()
    commands, skipped = effective_commands(
        commands, unicodedata.unidata_version, pin)
    if skipped:
        print(f"NOTE: skeleton table drift check SKIPPED here: "
              f"unicodedata {unicodedata.unidata_version} != pin "
              f"{pin}; regeneration under a different Unicode "
              f"would flag a clean table. The binding gate is "
              f"gen_skeleton_table.py --check on the pinned "
              f"Python in hosted CI (rust-parity job); run it "
              f"locally under that Python before merging table "
              f"or homoglyph changes.", flush=True)
    ok, results = run_all(commands)
    failed = [name for name, code, _ in results if code != 0]
    if ok:
        print(f"ci_local: OK ({len(results)} commands, all exit 0)")
        return 0
    print(f"ci_local: FAILED ({len(failed)}/{len(results)}): "
          + ", ".join(failed))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
