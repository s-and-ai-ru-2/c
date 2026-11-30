#!/usr/bin/env python3
"""
R48-T030 checker.

Part 1: builds the scrabble-score reference implementation
(.meta/example.c / .meta/example.h) in a throwaway temporary copy of the
exercise and runs the Unity test suite against it (with TEST_IGNORE()
removed so every enabled case executes).

Part 2: in the same temp copy, compiles work/R48-T030/harness.c (a tiny
program that just calls score() and prints the result -- not the hamming
exercise's own test file) against the reference, and asserts its output
for every input in the decision table below matches both the published
hint in scrabble-score/.docs/hints.md and this exercise's own enabled test
cases in test_scrabble_score.c.

Exits non-zero on a build error, a child crash, an assertion failure, a
zero-test run, or a decision-table mismatch. Evidence is written to
work/R48-T030/evidence.json.
"""
import json
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

WORK_DIR = Path(__file__).resolve().parent
REPO_ROOT = WORK_DIR.parents[1]
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "scrabble-score"
HARNESS_SOURCE = WORK_DIR / "harness.c"

TEST_IGNORE_RE = re.compile(r"[ \t]*TEST_IGNORE\(\);[^\n]*\n")
SUMMARY_RE = re.compile(
    r"(?P<tests>\d+)\s+Tests\s+(?P<failures>\d+)\s+Failures\s+(?P<ignored>\d+)\s+Ignored"
)

# Exactly the inputs/outputs of this exercise's own enabled test cases
# (test_scrabble_score.c), and the same values published in hints.md.
DECISION_TABLE = [
    ("a", 1),
    ("A", 1),
    ("f", 4),
    ("at", 2),
    ("zoo", 12),
    ("street", 6),
    ("quirky", 22),
    ("OxyphenButazone", 41),
    ("pinata", 8),
    ("", 0),
    ("abcdefghijklmnopqrstuvwxyz", 87),
]


def load_config() -> dict:
    return json.loads((EXERCISE_DIR / ".meta" / "config.json").read_text())["files"]


def pick(paths, suffix):
    for p in paths:
        if p.endswith(suffix):
            return p
    raise ValueError(f"no {suffix} entry among {paths}")


def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60)


def main() -> int:
    files = load_config()
    problems = []

    with tempfile.TemporaryDirectory(prefix="r48-t030-") as tmp:
        dest = Path(tmp) / "exercise"
        shutil.copytree(EXERCISE_DIR, dest, dirs_exist_ok=True)

        sol_c = pick(files["solution"], ".c")
        sol_h = pick(files["solution"], ".h")
        example_c = pick(files["example"], ".c")
        example_h = pick(files["example"], ".h")

        shutil.copy(dest / example_c, dest / sol_c)
        shutil.copy(dest / example_h, dest / sol_h)

        test_file = dest / files["test"][0]
        original = test_file.read_text()
        enabled, removed = TEST_IGNORE_RE.subn("", original)
        test_file.write_text(enabled)

        test_result = run(["make", "test"], cwd=dest)
        summary = SUMMARY_RE.search(test_result.stdout + test_result.stderr)
        reference_run = {
            "returncode": test_result.returncode,
            "test_ignore_lines_removed": removed,
            "summary_line": summary.group(0) if summary else None,
            "tests": int(summary.group("tests")) if summary else 0,
            "failures": int(summary.group("failures")) if summary else None,
            "ignored": int(summary.group("ignored")) if summary else None,
            "stdout_tail": test_result.stdout[-4000:],
            "stderr_tail": test_result.stderr[-2000:],
        }
        if reference_run["returncode"] != 0:
            problems.append(f"reference: child exited with status {reference_run['returncode']}")
        if reference_run["summary_line"] is None:
            problems.append("reference: could not parse a Unity summary line")
        else:
            if reference_run["tests"] == 0:
                problems.append("reference: zero-test run")
            if reference_run["failures"]:
                problems.append(f"reference: {reference_run['failures']} assertion failure(s)")

        harness_binary = dest / "harness.out"
        compile_result = run(
            [
                "cc",
                "-std=c99",
                "-Wall",
                "-Wextra",
                "-pedantic",
                f"-I{dest}",
                str(HARNESS_SOURCE),
                str(dest / sol_c),
                "-o",
                str(harness_binary),
            ]
        )
        decision_table_results = []
        if compile_result.returncode != 0:
            problems.append(f"harness: failed to compile: {compile_result.stderr}")
        else:
            words = [word for word, _ in DECISION_TABLE]
            harness_run = run([str(harness_binary)] + words)
            parsed = {}
            for line in harness_run.stdout.splitlines():
                word, _, value = line.rpartition("=")
                parsed[word] = int(value)

            for word, expected in DECISION_TABLE:
                actual = parsed.get(word)
                decision_table_results.append(
                    {"word": word, "expected": expected, "actual": actual}
                )
                if actual != expected:
                    problems.append(
                        f"decision table: score({word!r}) expected {expected}, got {actual}"
                    )

    evidence = {
        "task": "R48-T030",
        "exercise": "scrabble-score",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "tool_versions": {
            "python": platform.python_version(),
            "cc_version": run(["cc", "--version"]).stdout.splitlines()[0],
            "make_version": run(["make", "--version"]).stdout.splitlines()[0],
            "platform": platform.platform(),
        },
        "config_files": files,
        "reference_run": reference_run,
        "decision_table": decision_table_results,
        "problems": problems,
    }
    (WORK_DIR / "evidence.json").write_text(json.dumps(evidence, indent=2))

    if problems:
        print("FAIL:")
        for p in problems:
            print(f"  - {p}")
        return 1

    print(
        f"PASS: reference executed {reference_run['tests']} tests with 0 failures; "
        f"all {len(DECISION_TABLE)} decision-table inputs matched hints.md."
    )
    print(f"Evidence written to {WORK_DIR / 'evidence.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
