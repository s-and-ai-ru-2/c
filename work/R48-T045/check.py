#!/usr/bin/env python3
"""Verification script for R48-T045 (exercises/practice/clock)."""

import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "clock"
WORK_DIR = Path(__file__).resolve().parent

TIMER_C = r"""
#define _POSIX_C_SOURCE 199309L
#include <time.h>

long long now_ns(void);

long long now_ns(void)
{
   struct timespec ts;
   clock_gettime(CLOCK_MONOTONIC, &ts);
   return (long long)ts.tv_sec * 1000000000LL + (long long)ts.tv_nsec;
}
"""

BENCH_C = r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "clock.h"

long long now_ns(void);

int main(void)
{
   const int sizes[3] = { 144000, 1440000, 14400000 };
   const int reps = 5;
   volatile char sink = 0;

   for (int s = 0; s < 3; s++) {
      int neg_minutes = -sizes[s];
      /* Assert correctness before timing */
      clock_t check = clock_create(0, neg_minutes);
      assert(strcmp(check.text, "00:00") == 0);

      for (int r = 0; r < reps; r++) {
         long long t0 = now_ns();
         clock_t res = clock_create(0, neg_minutes);
         long long t1 = now_ns();
         sink ^= res.text[0];
         printf("SIZE=%d REP=%d NS=%lld\n", sizes[s], r + 1, (t1 - t0));
      }
   }
   (void)sink;
   return 0;
}
"""


def get_tool_versions() -> dict:
    versions = {"python3": sys.version.split()[0]}
    for tool, args in [("make", ["make", "--version"]), ("cc", ["cc", "--version"])]:
        res = subprocess.run(args, capture_output=True, text=True, check=False)
        first_line = (res.stdout or res.stderr).splitlines()[0] if (res.stdout or res.stderr) else "unknown"
        versions[tool] = first_line.strip()
    return versions


def main() -> int:
    config = json.loads((EXERCISE_DIR / ".meta" / "config.json").read_text(encoding="utf-8"))
    solution_files = config["files"]["solution"]
    test_files = config["files"]["test"]
    example_files = config["files"]["example"]

    # Verify learner stub is still unsolved
    stub_text = (EXERCISE_DIR / solution_files[0]).read_text(encoding="utf-8")
    if "normalize_clock(" in stub_text:
        raise AssertionError("Learner stub appears to be solved!")

    # Verify complexity comment is present in .meta/example.c
    ex_text = (EXERCISE_DIR / example_files[0]).read_text(encoding="utf-8")
    assert "O(|*minute| / 60 + |*hour| / 24)" in ex_text, (
        "Expected complexity comment not found adjacent to normalize_clock"
    )

    # 1. Run make test in a temporary copy
    with tempfile.TemporaryDirectory() as tmpdir:
        scratch = Path(tmpdir) / "clock"
        shutil.copytree(EXERCISE_DIR, scratch)
        shutil.copy2(scratch / example_files[0], scratch / solution_files[0])

        for tf in test_files:
            tf_path = scratch / tf
            content = tf_path.read_text(encoding="utf-8")
            content = re.sub(r"^\s*TEST_IGNORE\(\);\s*(?://.*)?$", "", content, flags=re.MULTILINE)
            tf_path.write_text(content, encoding="utf-8")

        test_proc = subprocess.run(
            ["make", "test"],
            cwd=scratch,
            capture_output=True,
            text=True,
            check=False,
        )
        assert test_proc.returncode == 0, f"make test failed:\n{test_proc.stdout}\n{test_proc.stderr}"

        clean_stdout = re.sub(r"\x1b\[[0-9;]*m", "", test_proc.stdout)
        match = re.search(r"(\d+)\s+Tests\s+(\d+)\s+Failures\s+(\d+)\s+Ignored", clean_stdout)
        assert match, f"Could not parse Unity summary:\n{clean_stdout}"
        tests_run, failures, ignored = int(match.group(1)), int(match.group(2)), int(match.group(3))
        assert tests_run > 0, "Zero-test run detected!"
        assert failures == 0, f"Expected 0 failures, got {failures}"
        assert ignored == 0, f"Expected 0 ignored, got {ignored}"

        # 2. Compile and run scaling harness (in-process timing, excluding compile/startup)
        bench_dir = Path(tmpdir) / "bench"
        bench_dir.mkdir()
        shutil.copy2(EXERCISE_DIR / example_files[0], bench_dir / "clock.c")
        shutil.copy2(EXERCISE_DIR / "clock.h", bench_dir / "clock.h")
        (bench_dir / "timer.c").write_text(TIMER_C, encoding="utf-8")
        (bench_dir / "bench.c").write_text(BENCH_C, encoding="utf-8")

        comp = subprocess.run(
            ["cc", "-std=c99", "-Wall", "-Wextra", "-pedantic", "-Werror", "bench.c", "timer.c", "clock.c", "-o", "bench.out"],
            cwd=bench_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        assert comp.returncode == 0, f"Benchmark compile failed:\n{comp.stderr}"

        bench_proc = subprocess.run(
            ["./bench.out"],
            cwd=bench_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        assert bench_proc.returncode == 0, f"Benchmark failed:\n{bench_proc.stderr}"

    timings = {}
    for line in bench_proc.stdout.splitlines():
        m = re.match(r"SIZE=(\d+)\s+REP=(\d+)\s+NS=(\d+)", line)
        if m:
            sz = int(m.group(1))
            ns = int(m.group(3))
            timings.setdefault(sz, []).append(ns)

    assert len(timings) == 3, f"Expected 3 input sizes, got {len(timings)}"
    summary = {}
    for sz, samples in sorted(timings.items()):
        assert len(samples) >= 5, f"Expected >=5 reps for size {sz}, got {len(samples)}"
        summary[str(sz)] = {
            "minute_loop_iters": sz // 60,
            "hour_loop_iters": (sz // 60 + 23) // 24,
            "samples_ns": samples,
            "median_ns": statistics.median(samples),
        }

    # Verify monotonic scaling across the 10x size steps
    med_small = summary["144000"]["median_ns"]
    med_mid = summary["1440000"]["median_ns"]
    med_large = summary["14400000"]["median_ns"]
    assert med_small < med_mid < med_large, (
        f"Expected monotonic median timings, got {med_small}, {med_mid}, {med_large}"
    )

    evidence = {
        "task": "R48-T045",
        "exercise": "exercises/practice/clock",
        "test_run": {
            "tests": tests_run,
            "failures": failures,
            "ignored": ignored,
            "returncode": test_proc.returncode,
        },
        "scaling_measurements": summary,
        "tool_versions": get_tool_versions(),
    }
    (WORK_DIR / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    print(
        f"R48-T045 PASS: {tests_run} Tests / 0 Failures; "
        f"medians (ns): 144k={med_small}, 1.44M={med_mid}, 14.4M={med_large}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
