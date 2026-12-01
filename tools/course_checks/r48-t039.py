#!/usr/bin/env python3
"""Isolated test runner for exercises/practice/phone-number.

Copies the exercise (including dotfiles) to a temporary directory, puts the
reference named in .meta/config.json in place of the learner stub, enables
every test, runs `make test`, and reports the real number of executed cases.
The working tree is never written to; the temp directory is always removed.

Exit status: 0 all passed, 1 failure or build error, 2 zero tests ran,
130 interrupted.

Usage:
  python3 tools/course_checks/r48-t039.py [--exercise DIR] [--reference FILE] [--test-file FILE]
"""
import argparse
import json
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXERCISE = ROOT / "exercises" / "practice" / "phone-number"
SUMMARY = re.compile(r"(\d+) Tests (\d+) Failures (\d+) Ignored")


def _on_term(signum, frame):
    raise KeyboardInterrupt


def main():
    ap = argparse.ArgumentParser(description="Isolated runner for phone-number")
    ap.add_argument("--exercise", default=str(DEFAULT_EXERCISE))
    ap.add_argument("--reference", help="C file to test instead of the configured example")
    ap.add_argument("--test-file", help="test file to use instead of the configured one")
    args = ap.parse_args()

    ex = Path(args.exercise).resolve()
    files = json.loads((ex / ".meta" / "config.json").read_text())["files"]
    sol_c = next(f for f in files["solution"] if f.endswith(".c"))
    sol_h = next((f for f in files["solution"] if f.endswith(".h")), None)
    ex_c = next(f for f in files["example"] if f.endswith(".c"))
    ex_h = next((f for f in files["example"] if f.endswith(".h")), None)
    tests = files["test"]
    reference = Path(args.reference).resolve() if args.reference else ex / ex_c

    signal.signal(signal.SIGTERM, _on_term)
    tmp = Path(tempfile.mkdtemp(prefix="r48-t039-"))
    try:
        dst = tmp / "ex"
        shutil.copytree(ex, dst, symlinks=True)
        shutil.copy(reference, dst / sol_c)
        if sol_h and ex_h:
            shutil.copy(ex / ex_h, dst / sol_h)
        if args.test_file:
            shutil.copy(args.test_file, dst / tests[0])
        for t in tests:
            p = dst / t
            p.write_text(re.sub(r"^\s*TEST_IGNORE\(\);.*\n", "", p.read_text(), flags=re.M))
        r = subprocess.run(["make", "test"], cwd=dst, capture_output=True, text=True)
    except KeyboardInterrupt:
        print("RESULT interrupted", flush=True)
        return 130
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    out = r.stdout + r.stderr
    found = SUMMARY.findall(out)
    total, fails, ignored = map(int, found[-1]) if found else (0, 0, 0)
    print(f"RESULT tests={total} failures={fails} ignored={ignored} make_rc={r.returncode}")
    if r.returncode != 0 or fails or ignored:
        print(out[-2000:], file=sys.stderr)
        return 1
    if total == 0:
        print("no test cases were executed", file=sys.stderr)
        return 2
    print(f"executed {total} cases, all passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
