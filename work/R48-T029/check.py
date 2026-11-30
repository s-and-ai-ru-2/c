#!/usr/bin/env python3
"""
R48-T029 checker.

Exercises tools/course_checks/r48-t029.py's isolated react test runner
against three scenarios, hashing the real learner stub files
(react.c / react.h) before and after every single run and asserting the
hashes never change -- including after a run that fails or crashes:

  1. Real reference (.meta/example.c)  -> must pass, non-zero test count,
     zero failures, exit 0.
  2. Deliberately failing implementation (work/R48-T029/failing_react.c,
     a copy of the reference with get_cell_value() always returning 0)
     -> must fail: non-zero failures and a non-zero exit status.
  3. Empty test selection (every RUN_TEST() call stripped out) -> must
     fail: zero tests executed.

Exits non-zero if any scenario produces an unexpected outcome, if a
learner-file hash ever changes, or on a zero-test run for scenario 1.
Evidence is written to work/R48-T029/evidence.json.
"""
import importlib.util
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

WORK_DIR = Path(__file__).resolve().parent
REPO_ROOT = WORK_DIR.parents[1]
RUNNER_MODULE_PATH = REPO_ROOT / "tools" / "course_checks" / "r48-t029.py"
FAILING_IMPL = WORK_DIR / "failing_react.c"


def load_runner_module():
    spec = importlib.util.spec_from_file_location("r48_t029", RUNNER_MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=30)


def result_to_dict(result):
    return {
        "returncode": result.returncode,
        "summary_line": result.summary_line,
        "tests": result.tests,
        "failures": result.failures,
        "ignored": result.ignored,
        "stdout_tail": result.stdout[-3000:],
        "stderr_tail": result.stderr[-1000:],
    }


def main() -> int:
    runner = load_runner_module()
    problems = []
    scenarios = {}

    hash_before_all = runner.hash_learner_files()

    # Scenario 1: real reference must pass.
    hash_before = runner.hash_learner_files()
    reference_result = runner.run_isolated()
    hash_after = runner.hash_learner_files()
    scenarios["reference"] = result_to_dict(reference_result)
    scenarios["reference"]["hash_stable"] = hash_before == hash_after
    if hash_before != hash_after:
        problems.append("scenario 'reference': learner file hashes changed")
    if reference_result.returncode != 0:
        problems.append(f"scenario 'reference': child exited with status {reference_result.returncode}")
    if reference_result.summary_line is None:
        problems.append("scenario 'reference': could not parse a Unity summary line")
    elif reference_result.tests == 0:
        problems.append("scenario 'reference': zero-test run")
    elif reference_result.failures:
        problems.append(f"scenario 'reference': {reference_result.failures} unexpected failure(s)")

    # Scenario 2: deliberately failing implementation must fail.
    hash_before = runner.hash_learner_files()
    failing_result = runner.run_isolated(impl_source=FAILING_IMPL)
    hash_after = runner.hash_learner_files()
    scenarios["failing"] = result_to_dict(failing_result)
    scenarios["failing"]["hash_stable"] = hash_before == hash_after
    if hash_before != hash_after:
        problems.append("scenario 'failing': learner file hashes changed")
    if failing_result.summary_line is None:
        problems.append("scenario 'failing': could not parse a Unity summary line")
    else:
        correctly_failed = failing_result.returncode != 0 and bool(failing_result.failures)
        scenarios["failing"]["correctly_failed"] = correctly_failed
        if not correctly_failed:
            problems.append(
                "scenario 'failing': expected a non-zero exit status and at least one "
                f"failure, got returncode={failing_result.returncode} "
                f"failures={failing_result.failures}"
            )

    # Scenario 3: empty test selection must report zero tests.
    hash_before = runner.hash_learner_files()
    empty_result = runner.run_isolated(empty_selection=True)
    hash_after = runner.hash_learner_files()
    scenarios["empty_selection"] = result_to_dict(empty_result)
    scenarios["empty_selection"]["hash_stable"] = hash_before == hash_after
    if hash_before != hash_after:
        problems.append("scenario 'empty_selection': learner file hashes changed")
    if empty_result.tests != 0:
        problems.append(
            f"scenario 'empty_selection': expected zero tests, got {empty_result.tests}"
        )

    hash_after_all = runner.hash_learner_files()
    if hash_before_all != hash_after_all:
        problems.append("learner stub files changed across the whole check run")

    evidence = {
        "task": "R48-T029",
        "exercise": "react",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "tool_versions": {
            "python": platform.python_version(),
            "cc_version": run(["cc", "--version"]).stdout.splitlines()[0],
            "make_version": run(["make", "--version"]).stdout.splitlines()[0],
            "platform": platform.platform(),
        },
        "learner_file_hashes": hash_before_all,
        "scenarios": scenarios,
        "problems": problems,
    }
    (WORK_DIR / "evidence.json").write_text(json.dumps(evidence, indent=2))

    if problems:
        print("FAIL:")
        for p in problems:
            print(f"  - {p}")
        return 1

    print(
        "PASS: reference passes "
        f"({scenarios['reference']['tests']} tests, 0 failures); "
        "failing implementation correctly reported failures; "
        "empty selection correctly reported a zero-test run; "
        "learner file hashes were stable across every run."
    )
    print(f"Evidence written to {WORK_DIR / 'evidence.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
