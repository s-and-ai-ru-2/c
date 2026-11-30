#!/usr/bin/env python3
"""
R48-T027 checker.

Part 1: builds the hamming reference implementation
(exercises/practice/hamming/.meta/example.c) in a throwaway temporary copy of
the exercise and runs the Unity test suite against it (with TEST_IGNORE()
removed so every enabled case executes).

Part 2: compiles and runs work/R48-T027/micro_example.c, a standalone
snippet (not the hamming solution) that isolates the one construct compute()
actually relies on -- null-termination-based string length via strlen() --
and asserts its two printed strlen() values match what the published hint
in hamming/.docs/hints.md claims.

Exits non-zero on a build error, a child crash, an assertion failure, a
zero-test run, or a micro-example output mismatch. Evidence is written to
work/R48-T027/evidence.json.
"""
import hashlib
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
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "hamming"
MICRO_EXAMPLE = WORK_DIR / "micro_example.c"

TEST_IGNORE_RE = re.compile(r"[ \t]*TEST_IGNORE\(\);[^\n]*\n")
SUMMARY_RE = re.compile(
    r"(?P<tests>\d+)\s+Tests\s+(?P<failures>\d+)\s+Failures\s+(?P<ignored>\d+)\s+Ignored"
)

# Expected micro-example output, must match the worked example in hints.md.
EXPECTED_MICRO_OUTPUT = {
    "terminated": 4,
    "embedded_null": 2,
}


def load_config() -> dict:
    config_path = EXERCISE_DIR / ".meta" / "config.json"
    return json.loads(config_path.read_text())["files"]


def pick(paths, suffix):
    for p in paths:
        if p.endswith(suffix):
            return p
    raise ValueError(f"no {suffix} entry among {paths}")


def hash_tree(paths):
    return {
        str(p.relative_to(EXERCISE_DIR)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in paths
    }


def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)


def run_reference_tests(files: dict):
    with tempfile.TemporaryDirectory(prefix="r48-t027-") as tmp:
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

        result = run(["make", "test"], cwd=dest)
        summary = SUMMARY_RE.search(result.stdout + result.stderr)

        return {
            "returncode": result.returncode,
            "test_ignore_lines_removed": removed,
            "summary_line": summary.group(0) if summary else None,
            "tests": int(summary.group("tests")) if summary else 0,
            "failures": int(summary.group("failures")) if summary else None,
            "ignored": int(summary.group("ignored")) if summary else None,
            "stdout_tail": result.stdout[-4000:],
            "stderr_tail": result.stderr[-2000:],
        }


def run_micro_example():
    with tempfile.TemporaryDirectory(prefix="r48-t027-micro-") as tmp:
        binary = Path(tmp) / "micro_example.out"
        compile_result = run(
            [
                "cc",
                "-std=c99",
                "-Wall",
                "-Wextra",
                "-pedantic",
                "-Werror",
                str(MICRO_EXAMPLE),
                "-o",
                str(binary),
            ]
        )
        if compile_result.returncode != 0:
            return {
                "compiled": False,
                "compile_stderr": compile_result.stderr,
                "run_returncode": None,
                "stdout": "",
                "parsed": {},
            }

        run_result = run([str(binary)])
        parsed = {}
        for line in run_result.stdout.splitlines():
            m = re.match(r"(\w+) strlen=(\d+)", line)
            if m:
                parsed[m.group(1)] = int(m.group(2))

        return {
            "compiled": True,
            "compile_stderr": compile_result.stderr,
            "run_returncode": run_result.returncode,
            "stdout": run_result.stdout,
            "parsed": parsed,
        }


def main() -> int:
    files = load_config()
    stub_paths = [EXERCISE_DIR / name for name in files["solution"]]
    before_hashes = hash_tree(stub_paths)

    problems = []

    reference_run = run_reference_tests(files)
    if reference_run["returncode"] != 0:
        problems.append(f"reference: child exited with status {reference_run['returncode']}")
    if reference_run["summary_line"] is None:
        problems.append("reference: could not parse a Unity summary line")
    else:
        if reference_run["tests"] == 0:
            problems.append("reference: zero-test run")
        if reference_run["failures"]:
            problems.append(f"reference: {reference_run['failures']} assertion failure(s)")

    micro_run = run_micro_example()
    if not micro_run["compiled"]:
        problems.append(f"micro-example: failed to compile: {micro_run['compile_stderr']}")
    else:
        if micro_run["run_returncode"] != 0:
            problems.append(f"micro-example: exited with status {micro_run['run_returncode']}")
        for key, expected in EXPECTED_MICRO_OUTPUT.items():
            actual = micro_run["parsed"].get(key)
            if actual != expected:
                problems.append(
                    f"micro-example: {key} strlen expected {expected}, got {actual}"
                )

    after_hashes = hash_tree(stub_paths)
    if before_hashes != after_hashes:
        problems.append("learner stub files changed on disk during the check")

    evidence = {
        "task": "R48-T027",
        "exercise": "hamming",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "tool_versions": {
            "python": platform.python_version(),
            "cc_version": run(["cc", "--version"]).stdout.splitlines()[0],
            "make_version": run(["make", "--version"]).stdout.splitlines()[0],
            "platform": platform.platform(),
        },
        "config_files": files,
        "expected_micro_output": EXPECTED_MICRO_OUTPUT,
        "reference_run": reference_run,
        "micro_run": micro_run,
        "stub_hashes_before": before_hashes,
        "stub_hashes_after": after_hashes,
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
        f"micro-example output matches hints.md ({micro_run['parsed']})."
    )
    print(f"Evidence written to {WORK_DIR / 'evidence.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
