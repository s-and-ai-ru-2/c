#!/usr/bin/env python3
"""
R48-T028 checker.

Part 1: builds the kindergarten-garden reference implementation
(.meta/example.c / .meta/example.h) in a throwaway temporary copy of the
exercise and runs the Unity test suite against it (with TEST_IGNORE()
removed so every enabled case executes).

Part 2: runs tools/course_checks/r48-t028.py's check_exercise_metadata()
against:
  * the real exercises/practice/kindergarten-garden/.meta/config.json,
    which must pass, and
  * three deliberately invalid fixtures (built in temp copies, never on the
    real exercise), each of which must fail for the intended reason:
      - a declared example file that is missing from disk,
      - a declared test file that is missing from disk,
      - a declared path that escapes the exercise directory via '..'.

Exits non-zero on a build error, a child crash, an assertion failure, a
zero-test run, or any fixture producing an unexpected outcome. Evidence is
written to work/R48-T028/evidence.json.
"""
import importlib.util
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
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "kindergarten-garden"
CHECKER_MODULE_PATH = REPO_ROOT / "tools" / "course_checks" / "r48-t028.py"

TEST_IGNORE_RE = re.compile(r"[ \t]*TEST_IGNORE\(\);[^\n]*\n")
SUMMARY_RE = re.compile(
    r"(?P<tests>\d+)\s+Tests\s+(?P<failures>\d+)\s+Failures\s+(?P<ignored>\d+)\s+Ignored"
)


def load_checker_module():
    spec = importlib.util.spec_from_file_location("r48_t028", CHECKER_MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_config() -> dict:
    return json.loads((EXERCISE_DIR / ".meta" / "config.json").read_text())["files"]


def pick(paths, suffix):
    for p in paths:
        if p.endswith(suffix):
            return p
    raise ValueError(f"no {suffix} entry among {paths}")


def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)


def run_reference_tests(files: dict):
    with tempfile.TemporaryDirectory(prefix="r48-t028-tests-") as tmp:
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


def make_fixture(tmp_root: Path, name: str, mutate) -> Path:
    dest = tmp_root / name
    shutil.copytree(EXERCISE_DIR, dest, dirs_exist_ok=True)
    mutate(dest)
    return dest


def fixture_missing_example(dest: Path):
    (dest / ".meta" / "example.c").unlink()


def fixture_missing_test(dest: Path):
    config_path = dest / ".meta" / "config.json"
    config = json.loads(config_path.read_text())
    config["files"]["test"] = ["test_kindergarten_garden_missing.c"]
    config_path.write_text(json.dumps(config, indent=2))


def fixture_path_escape(dest: Path):
    config_path = dest / ".meta" / "config.json"
    config = json.loads(config_path.read_text())
    config["files"]["example"].append("../../../../etc/passwd")
    config_path.write_text(json.dumps(config, indent=2))


def main() -> int:
    checker = load_checker_module()
    files = load_config()
    config_text_before = (EXERCISE_DIR / ".meta" / "config.json").read_text()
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

    real_result = checker.check_exercise_metadata(EXERCISE_DIR)
    if not real_result.ok:
        problems.append(
            f"real config.json unexpectedly failed validation: {real_result.errors}"
        )

    fixtures = {
        "missing_example": (fixture_missing_example, "declared file does not exist"),
        "missing_test": (fixture_missing_test, "declared file does not exist"),
        "path_escape": (fixture_path_escape, "escapes exercise directory"),
    }
    fixture_results = {}

    with tempfile.TemporaryDirectory(prefix="r48-t028-fixtures-") as tmp:
        tmp_root = Path(tmp)
        for fixture_name, (mutate, expected_substring) in fixtures.items():
            fixture_dir = make_fixture(tmp_root, fixture_name, mutate)
            result = checker.check_exercise_metadata(fixture_dir)
            matched = result.ok is False and any(
                expected_substring in e for e in result.errors
            )
            fixture_results[fixture_name] = {
                "ok": result.ok,
                "errors": result.errors,
                "expected_substring": expected_substring,
                "failed_for_intended_reason": matched,
            }
            if result.ok:
                problems.append(f"fixture '{fixture_name}' unexpectedly passed validation")
            elif not matched:
                problems.append(
                    f"fixture '{fixture_name}' failed, but not for the intended reason: "
                    f"{result.errors}"
                )

    real_config_path = EXERCISE_DIR / ".meta" / "config.json"
    if real_config_path.read_text() != config_text_before:
        problems.append("real config.json was modified during the check")

    evidence = {
        "task": "R48-T028",
        "exercise": "kindergarten-garden",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "tool_versions": {
            "python": platform.python_version(),
            "cc_version": run(["cc", "--version"]).stdout.splitlines()[0],
            "make_version": run(["make", "--version"]).stdout.splitlines()[0],
            "platform": platform.platform(),
        },
        "config_files": files,
        "reference_run": reference_run,
        "real_metadata_result": {"ok": real_result.ok, "errors": real_result.errors},
        "fixture_results": fixture_results,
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
        f"real config.json is valid; all 3 invalid fixtures failed for the intended reason."
    )
    print(f"Evidence written to {WORK_DIR / 'evidence.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
