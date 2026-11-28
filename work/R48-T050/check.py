#!/usr/bin/env python3
"""Isolated validation for the R48-T050 isogram guidance task."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/isogram"
EVIDENCE = Path(__file__).resolve().parent
CONFIG = EXERCISE / ".meta/config.json"

EXPECTED_CANONICAL_TESTS = 14
SUMMARY = re.compile(
    r"(\d+)\s+Tests?\s+(\d+)\s+Failures?\s+(\d+)\s+Ignored",
    re.IGNORECASE,
)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_command(command, cwd):
    return subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )


def parse_summary(output):
    matches = SUMMARY.findall(output)
    if not matches:
        raise RuntimeError("Unity test summary was not found in output")
    return tuple(map(int, matches[-1]))


def prepare_scratch(reference_source, enable_tests):
    temporary = tempfile.TemporaryDirectory(prefix="R48-T050-")
    scratch_root = Path(temporary.name)
    scratch_exercise = scratch_root / "isogram"

    shutil.copytree(EXERCISE, scratch_exercise)

    config = json.loads((scratch_exercise / ".meta/config.json").read_text())
    solution_files = config["files"]["solution"]
    test_files = config["files"]["test"]
    example_files = config["files"]["example"]

    if len(solution_files) != 2 or len(test_files) != 1:
        temporary.cleanup()
        raise RuntimeError("Unexpected exercise file configuration")
    if len(example_files) != 1:
        temporary.cleanup()
        raise RuntimeError("Expected exactly one reference example")

    solution_c = scratch_exercise / solution_files[0]
    test_c = scratch_exercise / test_files[0]
    example_c = scratch_exercise / example_files[0]

    shutil.copyfile(reference_source, solution_c)

    test_text = test_c.read_text()
    if enable_tests:
        test_text, removed = re.subn(
            r"^[ \t]*TEST_IGNORE\(\);[^\n]*(?:\n|$)",
            "",
            test_text,
            flags=re.MULTILINE,
        )
        if removed != EXPECTED_CANONICAL_TESTS:
            temporary.cleanup()
            raise RuntimeError(
                f"Expected to enable {EXPECTED_CANONICAL_TESTS} tests; "
                f"found {removed} ignore markers"
            )

    test_c.write_text(test_text)
    return temporary, scratch_exercise, example_c


def execute_case(name, reference_source, enable_tests, expected):
    temporary, scratch, example = prepare_scratch(
        reference_source, enable_tests
    )
    try:
        clean = run_command(["make", "clean"], scratch)
        if clean.returncode != 0:
            raise RuntimeError(f"{name}: make clean failed\n{clean.stdout}")

        result = run_command(["make", "test"], scratch)
        output = result.stdout
        tests, failures, ignored = parse_summary(output)

        record = (
            f"Scenario: {name}\n"
            f"Reference: {reference_source.name}\n"
            f"Enabled canonical tests: "
            f"{EXPECTED_CANONICAL_TESTS if enable_tests else 0}\n"
            f"Command return code: {result.returncode}\n"
            f"Unity summary: {tests} tests, {failures} failures, "
            f"{ignored} ignored\n"
            f"Expected: {expected}\n\n"
            f"Output:\n{output}\n"
        )
        return result.returncode, tests, failures, ignored, record
    finally:
        temporary.cleanup()


def main():
    if not CONFIG.is_file():
        print(f"Missing configuration: {CONFIG}", file=sys.stderr)
        return 2

    config = json.loads(CONFIG.read_text())
    solution_files = config["files"]["solution"]
    learner_files = [EXERCISE / name for name in solution_files]
    before = {path: sha256(path) for path in learner_files}

    reference = EXERCISE / config["files"]["example"][0]
    if not reference.is_file():
        print(f"Missing reference implementation: {reference}", file=sys.stderr)
        return 2

    evidence = []

    # The maintained reference must pass all 14 canonical tests and test_null.
    code, tests, failures, ignored, record = execute_case(
        "maintained reference", reference, True, "15 tests, 0 failures, 0 ignored"
    )
    evidence.append(record)
    if code != 0 or (tests, failures, ignored) != (15, 0, 0):
        print(record)
        return 1

    # A deliberately incorrect implementation must be caught by assertions.
    with tempfile.TemporaryDirectory(prefix="R48-T050-failing-") as temp:
        failing_reference = Path(temp) / "failing.c"
        failing_reference.write_text(
            '#include "isogram.h"\n'
            "bool is_isogram(const char phrase[])\n"
            "{\n"
            "    (void)phrase;\n"
            "    return false;\n"
            "}\n"
        )
        code, tests, failures, ignored, record = execute_case(
            "deliberately failing reference",
            failing_reference,
            True,
            "non-zero return code and at least one assertion failure",
        )
        evidence.append(record)
        if code == 0 or failures == 0:
            print(record)
            return 1

    # Empty canonical selection: only the separate NULL test remains enabled.
    code, tests, failures, ignored, record = execute_case(
        "empty canonical selection",
        reference,
        False,
        "15 total tests, 0 failures, 14 ignored (1 active test)",
    )
    evidence.append(record)
    if code != 0 or (tests, failures, ignored) != (15, 0, 14):
        print(record)
        return 1

    after = {path: sha256(path) for path in learner_files}
    if before != after:
        print("Learner solution files changed during validation!", file=sys.stderr)
        return 1

    (EVIDENCE / "test-results.txt").write_text("\n".join(evidence))
    (EVIDENCE / "learner-after.sha256").write_text(
        "".join(f"{digest}  {path.relative_to(ROOT)}\n"
                for path, digest in after.items())
    )

    versions = []
    for command in (
        ["python3", "--version"],
        ["clang", "--version"],
        ["make", "--version"],
    ):
        result = run_command(command, ROOT)
        versions.append(result.stdout.splitlines()[0] if result.stdout else "unknown")
    (EVIDENCE / "tool-versions.txt").write_text("\n".join(versions) + "\n")

    print("PASS: maintained reference passed all 15 tests.")
    print("PASS: deliberately failing reference was detected.")
    print("PASS: empty canonical selection ran only the NULL test.")
    print("PASS: learner solution files are unchanged.")
    print(f"Evidence saved in: {EVIDENCE}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(2)
