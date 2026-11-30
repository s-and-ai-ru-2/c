#!/usr/bin/env python3
"""
R48-T029: isolated Unity test runner for exercises/practice/react.

Runs a chosen react implementation against the exercise's own Unity test
suite inside a throwaway temporary copy, resolving solution/test/example
paths from .meta/config.json. The real exercise directory -- in particular
the unsolved learner stub react.c/react.h -- is only ever read, never
written: every build happens in a temp directory that is removed when the
run finishes (including after a crash, since it uses a context manager).

Usage as a library (the hyphen in the filename means it must be loaded with
importlib, as work/R48-T029/check.py does):

    import importlib.util
    spec = importlib.util.spec_from_file_location("r48_t029", "tools/course_checks/r48-t029.py")
    r48_t029 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r48_t029)

    result = r48_t029.run_isolated()                       # reference, full suite
    result = r48_t029.run_isolated(impl_source=some_path)   # a different .c file
    result = r48_t029.run_isolated(empty_selection=True)    # simulate zero tests

Usage from the command line:

    python3 tools/course_checks/r48-t029.py
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "react"

TEST_IGNORE_RE = re.compile(r"[ \t]*TEST_IGNORE\(\);[^\n]*\n")
RUN_TEST_RE = re.compile(r"RUN_TEST\(.*?\);", re.DOTALL)
SUMMARY_RE = re.compile(
    r"(?P<tests>\d+)\s+Tests\s+(?P<failures>\d+)\s+Failures\s+(?P<ignored>\d+)\s+Ignored"
)


def load_config(exercise_dir: Path = EXERCISE_DIR) -> dict:
    return json.loads((exercise_dir / ".meta" / "config.json").read_text())["files"]


def pick(paths, suffix):
    for p in paths:
        if p.endswith(suffix):
            return p
    raise ValueError(f"no {suffix} entry among {paths}")


def hash_learner_files(exercise_dir: Path = EXERCISE_DIR, files: dict = None) -> dict:
    files = files or load_config(exercise_dir)
    paths = [exercise_dir / name for name in files["solution"]]
    return {
        str(p.relative_to(exercise_dir)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in paths
    }


@dataclass
class RunResult:
    returncode: int
    summary_line: str
    tests: int
    failures: int
    ignored: int
    stdout: str
    stderr: str


def run_isolated(
    impl_source: Path = None,
    strip_ignore: bool = True,
    empty_selection: bool = False,
    exercise_dir: Path = EXERCISE_DIR,
) -> RunResult:
    """Build and run the react Unity suite in an isolated temp copy.

    `impl_source` defaults to the exercise's own .meta reference. Set
    `empty_selection=True` to delete every RUN_TEST() call first, simulating
    an empty test selection (the run must then report zero executed tests).
    `exercise_dir` is only ever read from; nothing under it is written.
    """
    files = load_config(exercise_dir)
    before_hash = hash_learner_files(exercise_dir, files)

    with tempfile.TemporaryDirectory(prefix="r48-t029-") as tmp:
        dest = Path(tmp) / "exercise"
        shutil.copytree(exercise_dir, dest, dirs_exist_ok=True)

        sol_c = pick(files["solution"], ".c")
        example_c = pick(files["example"], ".c")
        source = Path(impl_source) if impl_source is not None else dest / example_c
        shutil.copy(source, dest / sol_c)

        test_file = dest / files["test"][0]
        text = test_file.read_text()
        if empty_selection:
            text = RUN_TEST_RE.sub("", text)
        elif strip_ignore:
            text = TEST_IGNORE_RE.sub("", text)
        test_file.write_text(text)

        try:
            result = subprocess.run(
                ["make", "test"], cwd=dest, capture_output=True, text=True, timeout=120
            )
            stdout, stderr, returncode = result.stdout, result.stderr, result.returncode
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout or ""
            stderr = (exc.stderr or "") + "\n[timed out]"
            returncode = -1

    after_hash = hash_learner_files(exercise_dir, files)
    if before_hash != after_hash:
        raise RuntimeError(
            "learner stub files changed on disk during an isolated run "
            f"(before={before_hash}, after={after_hash})"
        )

    summary = SUMMARY_RE.search(stdout + stderr)
    return RunResult(
        returncode=returncode,
        summary_line=summary.group(0) if summary else None,
        tests=int(summary.group("tests")) if summary else 0,
        failures=int(summary.group("failures")) if summary else None,
        ignored=int(summary.group("ignored")) if summary else None,
        stdout=stdout,
        stderr=stderr,
    )


def main() -> int:
    result = run_isolated()
    if result.summary_line is None:
        print("FAIL: could not parse a Unity summary line")
        print(result.stdout[-2000:])
        return 1
    print(f"{result.summary_line} (child exit {result.returncode})")
    if result.returncode != 0 or result.tests == 0 or result.failures:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
