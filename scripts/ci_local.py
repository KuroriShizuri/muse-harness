#!/usr/bin/env python3
"""Local CI mirror for muse-harness.

One command that runs exactly what hosted CI will run once
enabled (see CI.md), so the check is
reproducible on any machine with Python 3.10+ and git — no hosted
CI account, no workflow scope, no network, no model call:

    python3 scripts/ci_local.py           # full battery
    python3 scripts/ci_local.py --quick   # fast subset
    python3 scripts/ci_local.py --self-test

Full mode runs the calibration CI self-test (which itself runs the
self-tests of all harness scripts, validates the 102 calibration
cases, and builds one packet per case) plus help smoke checks.
Quick mode runs the three fastest high-signal self-tests plus the
same help smoke; it is a pre-push sanity check, not a substitute
for the full battery before merging.

Exit code is 0 only if every command exits 0. Failures are listed
by name at the end; nothing is silently skipped.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

FULL = [
    ("ci_calibration self-test (all script self-tests + 102 cases)",
     ["scripts/ci_calibration.py", "--self-test"]),
    ("parse_verdict --help", ["scripts/parse_verdict.py", "--help"]),
    ("preflight --help", ["scripts/preflight.py", "--help"]),
]

QUICK = [
    ("run_judge self-test", ["scripts/run_judge.py", "--self-test"]),
    ("monitor self-test", ["scripts/monitor.py", "--self-test"]),
    ("turn_outcome self-test", ["scripts/turn_outcome.py", "--self-test"]),
    ("parse_verdict --help", ["scripts/parse_verdict.py", "--help"]),
    ("preflight --help", ["scripts/preflight.py", "--help"]),
]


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
