#!/usr/bin/env python3
"""Check the nucleotide-count reference tests and the C strlen micro-example."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/nucleotide-count"
CONFIG = EXERCISE / ".meta/config.json"
WORK = ROOT / "work/R48-T047"

MICRO_EXAMPLE = r'''#include <stdio.h>
#include <string.h>

int main(void)
{
    char dna[] = "GATT";
    printf("strlen: %zu\n", strlen(dna));
    printf("sizeof: %zu\n", sizeof dna);
    return 0;
}
'''
EXPECTED_MICRO_OUTPUT = "strlen: 4\nsizeof: 5\n"


def run(command: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    solution_files = config["files"]["solution"]
    test_files = config["files"]["test"]
    example_files = config["files"]["example"]
    require(solution_files and test_files and example_files, "config.json must define solution, test and example paths")

    example_source = EXERCISE / example_files[0]
    solution_source = EXERCISE / solution_files[0]
    require(example_source.is_file(), f"Missing configured reference source: {example_source}")
    require(solution_source.is_file(), f"Missing configured learner source: {solution_source}")

    evidence: dict[str, object] = {
        "inputs": {
            "exercise": "exercises/practice/nucleotide-count",
            "solution_files": solution_files,
            "test_files": test_files,
            "example_files": example_files,
            "micro_example_source": MICRO_EXAMPLE,
        },
        "expected": {
            "reference_tests": {"executed": 5, "failures": 0, "ignored": 0},
            "micro_example_stdout": EXPECTED_MICRO_OUTPUT,
        },
    }

    try:
        with tempfile.TemporaryDirectory(prefix="R48-T047-") as temp_name:
            scratch_root = Path(temp_name)
            scratch_exercise = scratch_root / "nucleotide-count"
            shutil.copytree(EXERCISE, scratch_exercise, ignore=shutil.ignore_patterns("*.o", "*.out", "*.dSYM"))

            # Replace only the configured solution source in the scratch copy.
            shutil.copy2(scratch_exercise / example_files[0], scratch_exercise / solution_files[0])

            # Enable every currently ignored Unity case in the scratch copy only.
            for relative_test in test_files:
                test_path = scratch_exercise / relative_test
                text = test_path.read_text(encoding="utf-8")
                text, replacements = re.subn(r"^[ \t]*TEST_IGNORE\(\);[^\r\n]*\r?\n", "", text, flags=re.MULTILINE)
                require("TEST_IGNORE()" not in text, f"An ignored case remains in scratch test file {relative_test}")
                test_path.write_text(text, encoding="utf-8")

            expected_case_count = sum(
                len(re.findall(r"\bRUN_TEST\s*\(", (scratch_exercise / relative_test).read_text(encoding="utf-8")))
                for relative_test in test_files
            )
            test_result = run(["make", "test"], cwd=scratch_exercise)
            test_output = test_result.stdout + test_result.stderr
            match = re.search(r"(\d+) Tests\s+(\d+) Failures\s+(\d+) Ignored", test_output)
            require(test_result.returncode == 0, f"make test exited {test_result.returncode}:\n{test_output}")
            require(match is not None, f"Could not parse Unity test summary:\n{test_output}")
            executed, failures, ignored = map(int, match.groups())
            require(executed > 0, "Unity reported zero executed tests")
            require(executed == expected_case_count, f"Expected all {expected_case_count} configured cases to execute, got {executed}")
            require(failures == 0, f"Unity reported {failures} failure(s)")
            require(ignored == 0, f"Unity reported {ignored} ignored case(s)")

        with tempfile.TemporaryDirectory(prefix="R48-T047-micro-") as temp_name:
            micro_dir = Path(temp_name)
            source = micro_dir / "strlen_example.c"
            executable = micro_dir / "strlen_example"
            source.write_text(MICRO_EXAMPLE, encoding="utf-8")
            compile_result = run([os.environ.get("CC", "cc"), "-std=c99", "-Wall", "-Wextra", "-Werror", str(source), "-o", str(executable)], cwd=micro_dir)
            require(compile_result.returncode == 0, f"Micro-example compilation failed:\n{compile_result.stdout}{compile_result.stderr}")
            micro_result = run([str(executable)], cwd=micro_dir)
            actual_micro_output = micro_result.stdout
            require(micro_result.returncode == 0, f"Micro-example exited {micro_result.returncode}:\n{micro_result.stderr}")
            require(actual_micro_output == EXPECTED_MICRO_OUTPUT, f"Micro-example output mismatch: expected {EXPECTED_MICRO_OUTPUT!r}, got {actual_micro_output!r}")

        versions = {}
        for label, command in (("python", ["python3", "--version"]), ("compiler", [os.environ.get("CC", "cc"), "--version"]), ("make", ["make", "--version"])):
            result = subprocess.run(command, text=True, capture_output=True, check=False)
            versions[label] = (result.stdout or result.stderr).splitlines()[0] if result.returncode == 0 else f"unavailable (exit {result.returncode})"

        evidence["actual"] = {
            "reference_tests": {"executed": executed, "failures": failures, "ignored": ignored, "returncode": test_result.returncode},
            "reference_test_output": test_output,
            "micro_example_stdout": actual_micro_output,
            "micro_example_returncode": micro_result.returncode,
        }
        evidence["tool_versions"] = versions
        (WORK / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        (WORK / "test-output.txt").write_text(test_output, encoding="utf-8")
        (WORK / "micro-example.c").write_text(MICRO_EXAMPLE, encoding="utf-8")
        (WORK / "micro-example-output.txt").write_text(actual_micro_output, encoding="utf-8")
        print(f"Reference tests: {executed} executed, {failures} failures, {ignored} ignored")
        print("Micro-example assertions: 2 output lines passed")
        print("Evidence written to work/R48-T047/")
        return 0
    except Exception as error:  # Make every failed assertion a non-zero checker exit.
        evidence["error"] = str(error)
        (WORK / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        print(f"CHECK FAILED: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
