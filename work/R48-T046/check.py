#!/usr/bin/env python3
"""Compare the reference and growable-buffer RLE implementations safely."""

from __future__ import annotations

import json
import platform
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/run-length-encoding"
WORK = ROOT / "work/R48-T046"
CONFIG = json.loads((EXERCISE / ".meta/config.json").read_text())


def version(command: list[str]) -> str:
    result = subprocess.run(command, text=True, capture_output=True, check=True)
    return (result.stdout or result.stderr).splitlines()[0]


def run_checked(command: list[str], cwd: Path) -> str:
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    output = result.stdout + result.stderr
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed ({result.returncode}): {' '.join(command)}\n{output}"
        )
    return output


def prepare_scratch(destination: Path, source: Path) -> Path:
    shutil.copytree(EXERCISE, destination, ignore=shutil.ignore_patterns("*.out", "*.o"))

    solution_files = CONFIG["files"]["solution"]
    solution_c = destination / solution_files[0]
    shutil.copy2(source, solution_c)

    # Enable every supplied Unity test in the scratch copy only.
    test_file = destination / CONFIG["files"]["test"][0]
    test_text = test_file.read_text()
    test_text, ignored = re.subn(r"^[ \t]*TEST_IGNORE\(\);[^\n]*\n", "", test_text, flags=re.M)
    if ignored == 0:
        raise RuntimeError("No TEST_IGNORE() lines were removed; refusing partial test run")
    test_file.write_text(test_text)
    return destination


def test_implementation(name: str, source: Path, scratch_root: Path) -> dict:
    scratch = scratch_root / name
    prepare_scratch(scratch, source)
    run_checked(["make", "clean"], scratch)
    output = run_checked(["make", "test"], scratch)
    match = re.search(r"(\d+) Tests?\s+(\d+) Failures?\s+(\d+) Ignored", output)
    if not match:
        raise RuntimeError(f"Could not find Unity test totals for {name}:\n{output}")
    tests, failures, ignored = map(int, match.groups())
    if tests == 0 or failures != 0 or ignored != 0:
        raise RuntimeError(
            f"Invalid Unity result for {name}: {tests} tests, {failures} failures, {ignored} ignored"
        )
    return {"tests": tests, "failures": failures, "ignored": ignored, "output": output}


def sample_results(source: Path, build_dir: Path) -> list[dict]:
    driver = build_dir / "sample_driver.c"
    driver.write_text(r'''#include "run_length_encoding.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 3) return 2;
    char *result = strcmp(argv[1], "encode") == 0 ? encode(argv[2]) : decode(argv[2]);
    if (result == NULL) return 3;
    puts(result);
    free(result);
    return 0;
}
''')
    binary = build_dir / "sample_driver"
    header = EXERCISE / CONFIG["files"]["solution"][1]
    run_checked(["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-I", str(header.parent), str(driver), str(source), "-o", str(binary), "-lm"], ROOT)
    cases = [
        ("encode", "", ""),
        ("encode", "XYZ", "XYZ"),
        ("encode", "AABBBCCCC", "2A3B4C"),
        ("encode", "  hsqq qww  ", "2 hs2q q2w2 "),
        ("decode", "", ""),
        ("decode", "XYZ", "XYZ"),
        ("decode", "2A3B4C", "AABBBCCCC"),
        ("decode", "2 hs2q q2w2 ", "  hsqq qww  "),
    ]
    results = []
    for operation, input_text, expected in cases:
        actual = run_checked([str(binary), operation, input_text], ROOT).rstrip("\n")
        results.append({"operation": operation, "input": input_text,
                        "expected": expected, "actual": actual,
                        "passed": actual == expected})
    if not all(item["passed"] for item in results):
        raise RuntimeError(f"Sample mismatch for {source}: {results}")
    return results


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    reference_source = EXERCISE / CONFIG["files"]["example"][0]
    alternative_source = WORK / "alternative.c"

    with tempfile.TemporaryDirectory(prefix="rle-check-") as temporary:
        scratch_root = Path(temporary)
        reference = test_implementation("reference", reference_source, scratch_root)
        alternative = test_implementation("alternative", alternative_source, scratch_root)

        sample_dir = scratch_root / "samples"
        sample_dir.mkdir()
        # Keep sample builds separate so their generated files cannot collide.
        reference_build = sample_dir / "reference"
        alternative_build = sample_dir / "alternative"
        reference_build.mkdir()
        alternative_build.mkdir()
        reference_samples = sample_results(reference_source, reference_build)
        alternative_samples = sample_results(alternative_source, alternative_build)

    report = {
        "exercise": "run-length-encoding",
        "tool_versions": {
            "python": platform.python_version(),
            "compiler": version(["cc", "--version"]),
            "make": version(["make", "--version"]),
        },
        "unity": {"reference": reference, "alternative": alternative},
        "sample_outputs": {
            "reference": reference_samples,
            "alternative": alternative_samples,
        },
    }
    (WORK / "evidence.json").write_text(json.dumps(report, indent=2) + "\n")
    (WORK / "test-output.txt").write_text(
        "REFERENCE UNITY OUTPUT\n" + reference["output"] +
        "\nALTERNATIVE UNITY OUTPUT\n" + alternative["output"]
    )
    print(f"PASS: reference {reference['tests']} tests; alternative {alternative['tests']} tests")
    print(f"Evidence written to {WORK / 'evidence.json'}")


if __name__ == "__main__":
    main()
