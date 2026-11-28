#!/usr/bin/env python3
"""Run zebra-puzzle reference tests in an isolated temporary copy."""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE = REPO_ROOT / "exercises/practice/zebra-puzzle"


def load_config():
    with (EXERCISE / ".meta/config.json").open(encoding="utf-8") as file:
        return json.load(file)


def safe_exercise_path(relative_path):
    path = (EXERCISE / relative_path).resolve()

    if not path.is_relative_to(EXERCISE.resolve()):
        raise ValueError(f"Path escapes exercise directory: {relative_path}")

    if not path.is_file():
        raise FileNotFoundError(path)

    return path


def copy_exercise(destination):
    shutil.copytree(EXERCISE, destination, dirs_exist_ok=True)


def run(args):
    config = load_config()
    files = config["files"]

    solutions = files["solution"]
    tests = files["test"]
    examples = files["example"]

    if len(solutions) != 2 or len(examples) != 2 or not tests:
        raise ValueError("Unexpected zebra-puzzle config file layout")

    solution_c = solutions[0]
    solution_h = solutions[1]

    example_c = next(path for path in examples if path.endswith(".c"))
    example_h = next(path for path in examples if path.endswith(".h"))

    reference = safe_exercise_path(example_c)
    reference_header = safe_exercise_path(example_h)

    if args.reference:
        reference = Path(args.reference).resolve()
        if not reference.is_file():
            raise FileNotFoundError(reference)

    with tempfile.TemporaryDirectory(prefix="r48-t049-") as temp:
        temp_exercise = Path(temp) / "zebra-puzzle"
        copy_exercise(temp_exercise)

        shutil.copy2(reference, temp_exercise / solution_c)
        shutil.copy2(reference_header, temp_exercise / solution_h)

        for test_file in tests:
            test_path = temp_exercise / test_file
            content = test_path.read_text(encoding="utf-8")

            if args.empty_selection:
                content = content.replace("static void test_", "void test_")
                content = re.sub(
                    r"^\s*RUN_TEST\s*\([^;]*\);\s*$",
                    "",
                    content,
                    flags=re.MULTILINE,
                )
            else:
                content = content.replace("TEST_IGNORE();", "")

            test_path.write_text(content, encoding="utf-8")

        if args.pause_after_copy:
            print(f"INTERRUPT_READY:{temp_exercise}", flush=True)
            sys.stdin.readline()

        clean = subprocess.run(
            ["make", "clean"],
            cwd=temp_exercise,
            text=True,
            capture_output=True,
        )

        if clean.returncode != 0:
            print(clean.stdout, end="")
            print(clean.stderr, end="", file=sys.stderr)
            return clean.returncode

        result = subprocess.run(
            ["make", "test"],
            cwd=temp_exercise,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )

        output = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout)
        print(output, end="")

        match = re.search(
            r"(\d+)\s+Tests?\s+(\d+)\s+Failures?\s+(\d+)\s+Ignored",
            output,
        )

        if not match:
            print("ERROR: Could not find Unity test summary.", file=sys.stderr)
            return 2

        count, failures, ignored = map(int, match.groups())

        print(
            f"Runner summary: {count} tests, "
            f"{failures} failures, {ignored} ignored."
        )

        if count == 0:
            print("ERROR: No tests were executed.", file=sys.stderr)
            return 2

        if result.returncode != 0 or failures != 0:
            return 1

        return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", help="Use a supplied C reference implementation.")
    parser.add_argument(
        "--empty-selection",
        action="store_true",
        help="Run with all test registrations removed.",
    )
    parser.add_argument(
        "--pause-after-copy",
        action="store_true",
        help="Pause after creating the temporary copy for interruption testing.",
    )

    args = parser.parse_args()

    try:
        return run(args)
    except KeyboardInterrupt:
        print("\nRunner interrupted; temporary directory cleanup requested.")
        return 130
    except (OSError, ValueError, KeyError, StopIteration) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
