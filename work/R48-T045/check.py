#!/usr/bin/env python3
"""Verify the clock reference and capture a tolerant scaling measurement."""

import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "clock"
WORK_DIR = Path(__file__).resolve().parent
EVIDENCE_PATH = WORK_DIR / "evidence.json"
BENCH_SIZES = (144_000, 1_440_000, 14_400_000)
REPETITIONS = 9
BATCH_SIZE = 10

TIMER_C = r"""
#define _POSIX_C_SOURCE 199309L
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

long long now_ns(void)
{
   struct timespec ts;
   if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) {
      perror("clock_gettime");
      exit(EXIT_FAILURE);
   }
   return (long long)ts.tv_sec * 1000000000LL + (long long)ts.tv_nsec;
}
"""

BENCH_C = r"""
#include <stdio.h>
#include <string.h>
#include "clock.h"

long long now_ns(void);

int main(void)
{
   const int sizes[3] = { 144000, 1440000, 14400000 };
   const int reps = 9;
   const int batch_size = 10;
   volatile unsigned long sink = 0;

   for (int s = 0; s < 3; s++) {
      int neg_minutes = -sizes[s];
      clock_t check = clock_create(0, neg_minutes);
      if (strcmp(check.text, "00:00") != 0) {
         fprintf(stderr, "clock_create failed for offset %d: %s\n",
                 neg_minutes, check.text);
         return 1;
      }

      /* Warm the code path before collecting measurements. */
      for (int warmup = 0; warmup < 2; warmup++) {
         clock_t result = clock_create(0, neg_minutes);
         sink += (unsigned char)result.text[0];
      }

      for (int r = 0; r < reps; r++) {
         long long t0 = now_ns();
         for (int i = 0; i < batch_size; i++) {
            clock_t result = clock_create(0, neg_minutes);
            sink += (unsigned char)result.text[0];
         }
         long long t1 = now_ns();
         printf("SIZE=%d REP=%d NS=%lld\n", sizes[s], r + 1,
                (t1 - t0) / batch_size);
      }
   }

   (void)sink;
   return 0;
}
"""


def require(condition: bool, message: str) -> None:
    """Raise even when Python is run with optimization enabled."""
    if not condition:
        raise RuntimeError(message)


def get_tool_versions() -> dict:
    versions = {"python3": sys.version.split()[0]}
    for tool, args in (("make", ["make", "--version"]), ("cc", ["cc", "--version"])):
        result = subprocess.run(args, capture_output=True, text=True, check=False)
        output = result.stdout or result.stderr
        versions[tool] = output.splitlines()[0].strip() if output else "unknown"
    return versions


def write_evidence(evidence: dict) -> None:
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")


def ensure_learner_stub_is_unsolved(solution_files: list[str]) -> None:
    headers = [path for path in solution_files if Path(path).suffix == ".h"]
    sources = [path for path in solution_files if Path(path).suffix == ".c"]
    require(headers and sources, "config.json must list the clock C source and header")

    header_text = "\n".join((EXERCISE_DIR / path).read_text(encoding="utf-8") for path in headers)
    api_names = re.findall(
        r"^[ \t]*[A-Za-z_]\w*[ \t]+(clock_[A-Za-z_]\w*)[ \t]*\([^;\n]*\)[ \t]*;",
        header_text,
        flags=re.MULTILINE,
    )
    require(api_names, "could not find public clock API declarations in configured headers")

    for source_path in sources:
        source = (EXERCISE_DIR / source_path).read_text(encoding="utf-8")
        for api_name in api_names:
            definition = re.compile(
                r"^[ \t]*(?:static[ \t]+)?(?:[A-Za-z_]\w*[ \t*]+)+"
                + re.escape(api_name)
                + r"[ \t\r\n]*\([^;{}]*\)[ \t\r\n]*\{",
                flags=re.MULTILINE | re.DOTALL,
            )
            require(
                not definition.search(source),
                f"Learner stub implements public function {api_name} in {source_path}",
            )


def run_verification() -> dict:
    config = json.loads((EXERCISE_DIR / ".meta" / "config.json").read_text(encoding="utf-8"))
    solution_files = config["files"]["solution"]
    test_files = config["files"]["test"]
    example_files = config["files"]["example"]

    ensure_learner_stub_is_unsolved(solution_files)

    ex_text = (EXERCISE_DIR / example_files[0]).read_text(encoding="utf-8")
    require(
        "O(|*minute| / 60 + |*hour| / 24)" in ex_text,
        "Expected complexity comment not found in .meta/example.c",
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        scratch = Path(tmpdir) / "clock"
        shutil.copytree(EXERCISE_DIR, scratch)
        for solution_path, example_path in zip(solution_files, example_files):
            shutil.copy2(scratch / example_path, scratch / solution_path)

        for test_file in test_files:
            test_path = scratch / test_file
            content = test_path.read_text(encoding="utf-8")
            content = re.sub(
                r"^[ \t]*TEST_IGNORE\(\);[ \t]*(?://[^\r\n]*)?\r?$",
                "",
                content,
                flags=re.MULTILINE,
            )
            test_path.write_text(content, encoding="utf-8")

        test_proc = subprocess.run(
            ["make", "test"], cwd=scratch, capture_output=True, text=True, check=False
        )
        clean_stdout = re.sub(r"\x1b\[[0-9;]*m", "", test_proc.stdout)
        match = re.search(
            r"(\d+)\s+Tests\s+(\d+)\s+Failures\s+(\d+)\s+Ignored",
            clean_stdout,
            flags=re.IGNORECASE,
        )
        require(
            test_proc.returncode == 0,
            f"make test exited {test_proc.returncode}:\n{test_proc.stdout}\n{test_proc.stderr}",
        )
        require(bool(match), f"Could not parse Unity summary:\n{clean_stdout}")
        tests_run, failures, ignored = (int(value) for value in match.groups())
        require(tests_run > 0, "Zero-test run detected")
        require(failures == 0, f"Expected 0 failures, got {failures}")
        require(ignored == 0, f"Expected 0 ignored tests, got {ignored}")

        bench_dir = Path(tmpdir) / "bench"
        bench_dir.mkdir()
        c_source = next(path for path in example_files if Path(path).suffix == ".c")
        c_header = next(path for path in solution_files if Path(path).suffix == ".h")
        shutil.copy2(EXERCISE_DIR / c_source, bench_dir / "clock.c")
        shutil.copy2(EXERCISE_DIR / c_header, bench_dir / "clock.h")
        (bench_dir / "timer.c").write_text(TIMER_C, encoding="utf-8")
        (bench_dir / "bench.c").write_text(BENCH_C, encoding="utf-8")

        comp = subprocess.run(
            ["cc", "-std=c99", "-Wall", "-Wextra", "-pedantic", "-Werror",
             "bench.c", "timer.c", "clock.c", "-o", "bench.out"],
            cwd=bench_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        require(comp.returncode == 0, f"Benchmark compile failed:\n{comp.stderr}")
        bench_proc = subprocess.run(
            ["./bench.out"], cwd=bench_dir, capture_output=True, text=True, check=False
        )
        require(bench_proc.returncode == 0, f"Benchmark failed:\n{bench_proc.stderr}")

    timings = {size: [] for size in BENCH_SIZES}
    for line in bench_proc.stdout.splitlines():
        result = re.fullmatch(r"SIZE=(\d+)\s+REP=(\d+)\s+NS=(\d+)", line.strip())
        if not result:
            continue
        size, repetition, nanoseconds = map(int, result.groups())
        require(size in timings, f"Unexpected benchmark input size {size}")
        require(1 <= repetition <= REPETITIONS, f"Unexpected repetition index {repetition}")
        timings[size].append(nanoseconds)

    summary = {}
    for size, samples in timings.items():
        require(
            len(samples) == REPETITIONS,
            f"Expected {REPETITIONS} samples for size {size}, got {len(samples)}",
        )
        minute_iters = (size + 59) // 60
        hour_iters = (minute_iters + 23) // 24
        summary[str(size)] = {
            "minute_loop_iters": minute_iters,
            "hour_loop_iters": hour_iters,
            "samples_ns_per_call": samples,
            "median_ns_per_call": statistics.median(samples),
        }

    medians = [summary[str(size)]["median_ns_per_call"] for size in BENCH_SIZES]
    growth_ratios = [medians[i + 1] / medians[i] if medians[i] else None for i in range(2)]
    require(
        all(ratio is not None and ratio >= 2.0 for ratio in growth_ratios),
        "Scaling signal too weak: for each 10x input increase, median runtime must grow at least 2x; "
        f"measured medians={medians}, growth ratios={growth_ratios}",
    )

    return {
        "task": "R48-T045",
        "exercise": "exercises/practice/clock",
        "test_run": {
            "tests": tests_run,
            "failures": failures,
            "ignored": ignored,
            "returncode": test_proc.returncode,
        },
        "scaling_measurements": summary,
        "median_growth_ratios": growth_ratios,
        "tool_versions": get_tool_versions(),
        "benchmark": {
            "sizes": list(BENCH_SIZES),
            "repetitions_per_size": REPETITIONS,
            "calls_per_sample": BATCH_SIZE,
            "warmup_calls_per_size": 2,
        },
    }


def main() -> int:
    started_at = datetime.now(timezone.utc).isoformat()
    # Replace any prior pass before doing work, so an interrupted or failed rerun
    # cannot leave an old successful evidence record looking current.
    write_evidence({
        "task": "R48-T045",
        "status": "running",
        "started_at_utc": started_at,
    })

    try:
        evidence = run_verification()
    except Exception as error:
        failure = {
            "task": "R48-T045",
            "status": "failed",
            "started_at_utc": started_at,
            "finished_at_utc": datetime.now(timezone.utc).isoformat(),
            "error": f"{type(error).__name__}: {error}",
        }
        try:
            failure["tool_versions"] = get_tool_versions()
        except Exception as version_error:
            failure["tool_version_error"] = str(version_error)
        write_evidence(failure)
        print(f"R48-T045 FAIL: {failure['error']}", file=sys.stderr)
        return 1

    evidence.update({
        "status": "passed",
        "started_at_utc": started_at,
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
    })
    write_evidence(evidence)
    medians = [evidence["scaling_measurements"][str(size)]["median_ns_per_call"] for size in BENCH_SIZES]
    print(
        f"R48-T045 PASS: {evidence['test_run']['tests']} Tests / 0 Failures; "
        f"median ns/call: 144k={medians[0]}, 1.44M={medians[1]}, 14.4M={medians[2]}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
