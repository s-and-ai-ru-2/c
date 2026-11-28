#!/usr/bin/env python3
"""Scratch-copy validation for R48-T048; never edits learner working files."""
from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
EXERCISE_REL = Path("exercises/practice/word-count")
CONFIG_CHECKER = ROOT / "tools/course_checks/r48-t048.py"
EVIDENCE = ROOT / "work/R48-T048"


def run(command: list[str], *, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=cwd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=False)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def metadata_fixture_checks(temp_root: Path) -> list[dict[str, str]]:
    fixture = temp_root / "metadata-fixtures"
    exercise = fixture / "exercise"
    (exercise / ".meta").mkdir(parents=True)
    for name in ("stub.c", "stub.h", "test.c", "example.c"):
        (exercise / name).write_text("/* fixture */\n", encoding="utf-8")
    valid = {"files": {"solution": ["stub.c", "stub.h"], "test": ["test.c"], "example": ["example.c"]}}
    config = exercise / ".meta/config.json"
    results: list[dict[str, str]] = []
    cases = [
        ("missing-reference", {"files": {**valid["files"], "example": ["missing-example.c"]}}, "does not exist"),
        ("missing-test", {"files": {**valid["files"], "test": ["missing-test.c"]}}, "does not exist"),
        ("outside-exercise", {"files": {**valid["files"], "example": ["../outside.c"]}}, "must stay inside the exercise"),
    ]
    for name, data, expected_reason in cases:
        config.write_text(json.dumps(data), encoding="utf-8")
        result = run([sys.executable, str(CONFIG_CHECKER), "--config", str(config), "--exercise", str(exercise)])
        require(result.returncode != 0, f"fixture {name} unexpectedly passed")
        require(expected_reason in result.stdout, f"fixture {name} failed for wrong reason: {result.stdout}")
        results.append({"fixture": name, "expected": f"non-zero; {expected_reason}",
                        "actual": f"exit {result.returncode}; {result.stdout.strip().splitlines()[-1]}"})
    config.write_text(json.dumps(valid), encoding="utf-8")
    valid_result = run([sys.executable, str(CONFIG_CHECKER), "--config", str(config), "--exercise", str(exercise)])
    require(valid_result.returncode == 0, f"valid fixture failed: {valid_result.stdout}")
    results.append({"fixture": "valid-control", "expected": "exit 0", "actual": "exit 0"})
    return results


def main() -> int:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    metadata_result = run([sys.executable, str(CONFIG_CHECKER)])
    require(metadata_result.returncode == 0, f"real metadata check failed:\n{metadata_result.stdout}")

    with tempfile.TemporaryDirectory(prefix="r48-t048-") as temp_name:
        temp_root = Path(temp_name)
        fixtures = metadata_fixture_checks(temp_root)
        scratch = temp_root / "word-count"
        shutil.copytree(ROOT / EXERCISE_REL, scratch, ignore=shutil.ignore_patterns("*.out", "*.o", "*.dSYM"))
        config = json.loads((scratch / ".meta/config.json").read_text(encoding="utf-8"))
        example_rel = config["files"]["example"][0]
        solution_rel = config["files"]["solution"][0]
        test_rel = config["files"]["test"][0]
        shutil.copy2(scratch / example_rel, scratch / solution_rel)
        test_source = scratch / test_rel
        source = test_source.read_text(encoding="utf-8")
        source, removed = re.subn(r"^[ \t]*TEST_IGNORE\(\);[^\n]*\n", "", source, flags=re.MULTILINE)
        test_source.write_text(source, encoding="utf-8")
        require(removed > 0, "no ignored Unity cases were enabled in scratch copy")
        build = run(["make", "clean"], cwd=scratch)
        require(build.returncode == 0, f"make clean failed:\n{build.stdout}")
        result = run(["make", "test"], cwd=scratch)
        (EVIDENCE / "test-output.txt").write_text(result.stdout, encoding="utf-8")
        require(result.returncode == 0, f"make test exited {result.returncode}:\n{result.stdout}")
        match = re.search(r"(\d+) Tests?\s+(\d+) Failures?\s+(\d+) Ignored", result.stdout)
        require(match is not None, f"could not parse Unity test summary:\n{result.stdout}")
        tests, failures, ignored = map(int, match.groups())
        require(tests > 0, "Unity reported zero executed tests")
        require(failures == 0, f"Unity reported {failures} failures")
        require(ignored == 0, f"Unity reported {ignored} ignored tests")

    evidence = {
        "task": "R48-T048", "exercise": str(EXERCISE_REL),
        "metadata_check": metadata_result.stdout.strip(),
        "metadata_fixtures": fixtures,
        "reference_tests": {"executed": tests, "failures": failures, "ignored": ignored,
                            "child_exit_code": result.returncode},
        "scratch_only_changes": [f"copied {example_rel} over {solution_rel}",
                                  f"removed {removed} TEST_IGNORE() calls from {test_rel}"],
        "learner_working_tree_modified": False,
        "tool_versions": {"python": platform.python_version(),
                          "platform": platform.platform(),
                          "make": run(["make", "--version"]).stdout.splitlines()[0],
                          "compiler": run([os.environ.get("CC", "cc"), "--version"]).stdout.splitlines()[0]},
    }
    (EVIDENCE / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    summary = (f"R48-T048 checks passed\nMetadata: real config passed; "
               f"{len(fixtures)-1} invalid fixtures rejected for expected reasons\n"
               f"Unity: {tests} tests, {failures} failures, {ignored} ignored\n")
    (EVIDENCE / "README.md").write_text(summary, encoding="utf-8")
    print(metadata_result.stdout, end="")
    print(summary, end="")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError, KeyError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
