#!/usr/bin/env python3
"""Validate the R48-T049 zebra-puzzle isolated test runner."""

import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "work/R48-T049"
RUNNER = ROOT / "tools/course_checks/r48-t049.py"
EXERCISE = ROOT / "exercises/practice/zebra-puzzle"

HASH_FILE = WORK / "learner-before.sha256"
EVIDENCE_FILE = WORK / "evidence.json"
FAILING_REFERENCE = WORK / "failing_reference.c"


def learner_hashes():
    files = [
        EXERCISE / "zebra_puzzle.c",
        EXERCISE / "zebra_puzzle.h",
    ]
    return {
        str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in files
    }


def saved_baseline():
    baseline = {}
    for line in HASH_FILE.read_text(encoding="utf-8").splitlines():
        digest, filename = line.split(maxsplit=1)
        baseline[filename.strip()] = digest
    return baseline


def check_hashes(baseline, scenario):
    actual = learner_hashes()
    expected = {name: baseline[name] for name in actual}

    if actual != expected:
        raise AssertionError(
            f"Learner files changed after {scenario}!\n"
            f"Expected: {expected}\nActual: {actual}"
        )

    return actual


def run_scenario(name, arguments, expected_success, baseline):
    command = [sys.executable, str(RUNNER), *arguments]

    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=60,
    )

    hashes = check_hashes(baseline, name)
    passed = (result.returncode == 0) == expected_success

    if name == "correct reference":
        passed = passed and "2 tests, 0 failures, 0 ignored" in result.stdout
    elif name == "incorrect reference":
        passed = passed and "FAIL" in result.stdout
    elif name == "empty test selection":
        passed = passed and "No tests were executed" in result.stdout

    record = {
        "scenario": name,
        "command": command,
        "expected_success": expected_success,
        "actual_exit_code": result.returncode,
        "actual_output": result.stdout,
        "learner_hashes_after_run": hashes,
        "passed": passed,
    }

    print(f"\n--- {name} ---")
    print(result.stdout)
    print(f"Exit code: {result.returncode}")
    print(f"Checker result: {'PASS' if passed else 'FAIL'}")

    if not passed:
        raise AssertionError(f"Scenario failed: {name}")

    return record


def run_interruption(baseline):
    command = [
        sys.executable,
        str(RUNNER),
        "--pause-after-copy",
    ]

    process = subprocess.Popen(
        command,
        cwd=ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    try:
        ready_line = process.stdout.readline().strip()

        if not ready_line.startswith("INTERRUPT_READY:"):
            raise AssertionError(
                f"Runner did not announce its temporary directory: {ready_line}"
            )

        temp_path = Path(ready_line.split(":", 1)[1])

        if not temp_path.is_dir():
            raise AssertionError("Temporary directory was not created")

        process.send_signal(signal.SIGINT)
        output, _ = process.communicate(timeout=10)

        hashes = check_hashes(baseline, "interrupted run")
        cleanup_ok = not temp_path.exists()
        exit_ok = process.returncode == 130

        passed = cleanup_ok and exit_ok

        record = {
            "scenario": "interrupted run",
            "command": command,
            "actual_exit_code": process.returncode,
            "actual_output": output,
            "temporary_directory": str(temp_path),
            "temporary_directory_removed": cleanup_ok,
            "learner_hashes_after_run": hashes,
            "passed": passed,
        }

        print("\n--- interrupted run ---")
        print(output, end="")
        print(f"Exit code: {process.returncode}")
        print(f"Temporary directory removed: {cleanup_ok}")
        print(f"Checker result: {'PASS' if passed else 'FAIL'}")

        if not passed:
            raise AssertionError("Interruption cleanup validation failed")

        return record

    finally:
        if process.poll() is None:
            process.kill()
            process.wait()


def main():
    baseline = saved_baseline()

    failing_code = """\
#include "zebra_puzzle.h"

solution_t solve_puzzle(void)
{
    solution_t result = {
        "Incorrect resident",
        "Incorrect resident"
    };
    return result;
}
"""
    FAILING_REFERENCE.write_text(failing_code, encoding="utf-8")

    evidence = {
        "task": "R48-T049",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_hashes": baseline,
        "scenarios": [],
    }

    scenarios = [
        ("correct reference", [], True),
        (
            "incorrect reference",
            ["--reference", str(FAILING_REFERENCE)],
            False,
        ),
        ("empty test selection", ["--empty-selection"], False),
    ]

    try:
        for name, arguments, expected_success in scenarios:
            evidence["scenarios"].append(
                run_scenario(name, arguments, expected_success, baseline)
            )

        evidence["scenarios"].append(run_interruption(baseline))

    except (AssertionError, subprocess.TimeoutExpired, OSError) as error:
        evidence["error"] = str(error)
        EVIDENCE_FILE.write_text(
            json.dumps(evidence, indent=2),
            encoding="utf-8",
        )
        print(f"\nCHECK FAILED: {error}", file=sys.stderr)
        return 1

    evidence["final_learner_hashes"] = learner_hashes()
    evidence["all_scenarios_passed"] = True

    EVIDENCE_FILE.write_text(
        json.dumps(evidence, indent=2),
        encoding="utf-8",
    )

    print("\nAll four scenarios passed.")
    print("Learner files remained unchanged.")
    print(f"Evidence saved to: {EVIDENCE_FILE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
