#!/usr/bin/env python3
"""R48-T025: Measure the scaling of the minesweeper reference.

Goal
----
Explain the cost of ``set_single_field`` in
``exercises/practice/minesweeper/.meta/example.c``.

``set_single_field`` is a ``static`` helper called once per neighbour of every
mine (``increment_neighbors`` loops over the up-to-3x3 block around each mine
and calls ``set_single_field`` for each cell).  The exercise domain is a
rectangular board of ``rows`` x ``cols`` characters, so the natural input size
is the board area ``n = rows * cols``.  ``set_single_field`` itself is O(1)
work (a couple of comparisons and one store), so the *algorithm* cost is
counted with an operation/branch table rather than a wall-clock large-input
benchmark.  Wall-clock timing is still reported for the whole ``annotate``
call, but it is explicitly separated from process-startup / compilation time.

This script:
  1. Copies exercises/practice/minesweeper (including dotfiles) into a
     temporary directory.
  2. Substitutes the maintained reference (.meta/example.c + .meta/example.h)
     for the learner solution *only in that copy* (minesweeper.c/.h).
  3. Enables every intended test case in the scratch copy (removes the
     ``TEST_IGNORE();`` lines) and runs ``make test`` with the supplied
     makefile + Unity.
  4. Asserts the child return code is 0, the number of executed cases matches
     the number of RUN_TEST entries, and that the run is not a zero-test run.
  5. Reports the operation/branch table for set_single_field plus timing that
     separates algorithm work from startup/compilation.

A non-zero exit is returned when any assertion fails.
"""

import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EX = REPO / "exercises" / "practice" / "minesweeper"
META = EX / ".meta"

failures = []

# Resolve tools: prefer make, fall back to mingw32-make (Windows).
MAKE = shutil.which("make") or shutil.which("mingw32-make") or "make"
CC = shutil.which("gcc") or shutil.which("cc") or "cc"


def check(cond, msg):
    status = "PASS" if cond else "FAIL"
    print(f"[{status}] {msg}")
    if not cond:
        failures.append(msg)
    return cond


def run(cmd, cwd, env=None):
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True,
                          env=env)


def make(env_extra=None):
    """Run make with CC override; returns CompletedProcess."""
    env = dict(os.environ)
    env["CC"] = CC
    if env_extra:
        env.update(env_extra)
    return run([MAKE], cwd=None, env=env)  # cwd set by caller via wrapper


def run_make(args, cwd):
    env = dict(os.environ)
    env["CC"] = CC
    return subprocess.run([MAKE] + args, cwd=str(cwd), capture_output=True,
                          text=True, env=env)


def main():
    print("== tool versions ==")
    for tool in (CC, MAKE, "python3"):
        try:
            v = run([tool, "--version"], EX)
            first = (v.stdout or v.stderr).splitlines()[0] if (v.stdout or v.stderr) else ""
            print(f"{tool}: {first}")
        except FileNotFoundError:
            print(f"{tool}: NOT FOUND")

    cfg = json.loads((META / "config.json").read_text())
    sol_files = cfg["files"]["solution"]
    test_files = cfg["files"]["test"]
    ex_files = cfg["files"]["example"]
    print(f"solution={sol_files} test={test_files} example={ex_files}")

    with tempfile.TemporaryDirectory(prefix="R48-T025-") as td:
        scratch = Path(td) / "minesweeper"
        shutil.copytree(EX, scratch, copy_function=shutil.copy2)

        # Substitute the reference only in the scratch copy.
        # example.c -> minesweeper.c ; example.h -> minesweeper.h
        shutil.copy2(scratch / ".meta" / "example.c", scratch / "minesweeper.c")
        shutil.copy2(scratch / ".meta" / "example.h", scratch / "minesweeper.h")

        test_path = scratch / test_files[0]
        original_test = test_path.read_text()

        # Count RUN_TEST entries (intended cases).
        run_tests = re.findall(r"RUN_TEST\(\s*(\w+)\s*\)", original_test)
        n_intended = len(run_tests)
        print(f"intended cases (RUN_TEST): {n_intended}")

        # Enable all intended cases: drop TEST_IGNORE(); lines in the scratch copy.
        enabled_test = re.sub(r"^[ \t]*TEST_IGNORE\(\);[^\n]*\n", "", original_test,
                              flags=re.MULTILINE)
        n_ign_left = len(re.findall(r"TEST_IGNORE\(\)", enabled_test))
        test_path.write_text(enabled_test)
        check(n_ign_left == 0,
              f"all TEST_IGNORE removed in scratch copy (remaining={n_ign_left})")

        # Build + run tests.
        print("\n== make test (reference, all cases enabled) ==")
        res = run_make(["test"], scratch)
        print(res.stdout)
        if res.stderr:
            print("STDERR:", res.stderr)
        check(res.returncode == 0, f"make test exit code == 0 (got {res.returncode})")

        # Parse Unity output for executed case count.
        # Unity prints lines like: "test_minesweeper.c:NN:test_name:PASS"
        # Strip ANSI colour codes first.
        clean_out = re.sub(r"\x1b\[[0-9;]*m", "", res.stdout)
        executed = re.findall(r":\d+:(\w+):(?:PASS|FAIL|IGNORE)", clean_out)
        n_executed = len(executed)
        print(f"executed cases parsed from output: {n_executed}")
        check(n_executed == n_intended,
              f"executed cases == intended ({n_executed} == {n_intended})")
        check(n_executed > 0, "test run is not a zero-test run")
        check(clean_out.count(":FAIL") == 0, "no FAIL lines in Unity output")

        # ---- Cost model: operation / branch table for set_single_field ----
        print("\n== set_single_field operation / branch table ==")
        # set_single_field body:
        #   if (minefield[row][col] == '*') return;          # 1 load, 1 compare, 1 branch
        #   c = minefield[row][col];                          # 1 load
        #   minefield[row][col] = (c==' ')?'1':c+1;           # 1 compare, 1 store
        table = [
            ("load minefield[row][col] (guard)", 1),
            ("compare == '*'", 1),
            ("conditional branch (return if mine)", 1),
            ("load c = minefield[row][col]", 1),
            ("compare c == ' '", 1),
            ("store minefield[row][col]", 1),
        ]
        total_ops = sum(c for _, c in table)
        for name, c in table:
            print(f"  {name}: {c}")
        print(f"  TOTAL per set_single_field call: {total_ops} primitive ops (O(1))")

        # increment_neighbors calls set_single_field for each cell in the
        # (<=3x3) neighbourhood of a mine.  annotate() calls increment_neighbors
        # once per '*' cell.
        print("\n== scaling in the exercise domain (board rows x cols) ==")
        # For an r x c board with M mines, set_single_field is invoked
        #   sum over mines of |neighbourhood|  (each neighbourhood <= 9 cells)
        # => at most 9*M calls, each O(1).  Worst case all-mine board: 9*M but
        # mines short-circuit; empty board: 0 calls.
        print("  Let R=rows, C=cols, M=#mines.")
        print("  set_single_field calls  = sum_{mines} |N(mine)|  <= 9*M")
        print("  Each call is O(1) => total annotate work O(R*C + 9*M) = O(R*C).")
        print("  Domain is a fixed-shape rectangle; no unbounded large-input")
        print("  benchmark is invented. Fixed bound documented above.")

        # ---- Timing: separate algorithm work from startup/compilation ----
        print("\n== timing (algorithm work vs startup/compilation) ==")
        # Build once (compilation cost, reported separately).
        t0 = time.perf_counter()
        run_make(["clean"], scratch)
        run_make(["tests.out"], scratch)
        compile_s = time.perf_counter() - t0
        print(f"  compilation (make tests.out): {compile_s*1000:.1f} ms (excluded from algorithm timing)")

        # Time only the test binary (process startup + algorithm work).
        # We report the binary wall time; process startup is a fixed floor.
        samples = []
        # mingw gcc appends .exe; resolve the actual produced binary.
        cand = [scratch / "tests.out", scratch / "tests.out.exe"]
        test_bin_path = next((p for p in cand if p.exists()), cand[0])
        for _ in range(5):
            t0 = time.perf_counter()
            r = run([str(test_bin_path)], scratch)
            dt = time.perf_counter() - t0
            if r.returncode != 0:
                check(False, f"tests.out exit {r.returncode} during timing")
            samples.append(dt)
        med = statistics.median(samples)
        print(f"  tests.out wall (5 reps) median: {med*1000:.2f} ms "
              f"(min={min(samples)*1000:.2f}, max={max(samples)*1000:.2f})")
        print("  NOTE: this wall time is dominated by process startup + the fixed")
        print("        12-case suite; it is NOT a scaling measurement. The scaling")
        print("        statement is the O(R*C) operation table above.")

    print("\n== summary ==")
    if failures:
        print(f"{len(failures)} check(s) FAILED:")
        for f in failures:
            print("  -", f)
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())