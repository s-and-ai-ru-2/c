#!/usr/bin/env python3
"""
R48-T026 checker.

Builds the protein-translation reference implementation
(exercises/practice/protein-translation/.meta/example.c) and an independently
written alternative implementation (work/R48-T026/alt_protein_translation.c)
in two throwaway temporary copies of the exercise, runs the Unity test suite
(with TEST_IGNORE() removed so every enabled case executes) against each, and
checks that:

  * both implementations build and run,
  * both report the same, non-zero number of executed test cases,
  * neither implementation reports a failure,
  * the learner stub files in the real exercise directory are untouched.

Exits non-zero on a build error, a child crash, an assertion failure, or a
zero-test run. Evidence (inputs, parsed results, raw output, tool versions)
is written to work/R48-T026/evidence.json.
"""
import hashlib
import json
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

WORK_DIR = Path(__file__).resolve().parent
REPO_ROOT = WORK_DIR.parents[1]
EXERCISE_DIR = REPO_ROOT / "exercises" / "practice" / "protein-translation"
ALT_IMPL = WORK_DIR / "alt_protein_translation.c"

TEST_IGNORE_RE = re.compile(r"[ \t]*TEST_IGNORE\(\);[^\n]*\n")
SUMMARY_RE = re.compile(
    r"(?P<tests>\d+)\s+Tests\s+(?P<failures>\d+)\s+Failures\s+(?P<ignored>\d+)\s+Ignored"
)


def load_config() -> dict:
    config_path = EXERCISE_DIR / ".meta" / "config.json"
    return json.loads(config_path.read_text())["files"]


def pick(paths, suffix):
    for p in paths:
        if p.endswith(suffix):
            return p
    raise ValueError(f"no {suffix} entry among {paths}")


def hash_tree(paths):
    digests = {}
    for p in paths:
        digests[str(p.relative_to(EXERCISE_DIR))] = hashlib.sha256(
            p.read_bytes()
        ).hexdigest()
    return digests


def stub_file_paths(files: dict):
    return [EXERCISE_DIR / name for name in files["solution"]]


def run(cmd, cwd):
    return subprocess.run(
        cmd, cwd=cwd, capture_output=True, text=True, timeout=120
    )


def build_and_test(tmp_root: Path, label: str, impl_source: Path, files: dict):
    dest = tmp_root / label
    shutil.copytree(EXERCISE_DIR, dest, dirs_exist_ok=True)

    sol_c = pick(files["solution"], ".c")
    sol_h = pick(files["solution"], ".h")
    example_c = pick(files["example"], ".c")
    example_h = pick(files["example"], ".h")

    # The reference .h is shared by both implementations; only the .c varies.
    shutil.copy(dest / example_h, dest / sol_h)
    shutil.copy(impl_source, dest / sol_c)

    test_file_name = files["test"][0]
    test_file = dest / test_file_name
    original = test_file.read_text()
    enabled, removed = TEST_IGNORE_RE.subn("", original)
    test_file.write_text(enabled)

    result = run(["make", "test"], cwd=dest)
    summary = SUMMARY_RE.search(result.stdout + result.stderr)

    return {
        "label": label,
        "returncode": result.returncode,
        "test_ignore_lines_removed": removed,
        "summary_line": summary.group(0) if summary else None,
        "tests": int(summary.group("tests")) if summary else 0,
        "failures": int(summary.group("failures")) if summary else None,
        "ignored": int(summary.group("ignored")) if summary else None,
        "stdout_tail": result.stdout[-4000:],
        "stderr_tail": result.stderr[-2000:],
    }


def evaluate(run_result: dict, source_label: str) -> list:
    problems = []
    if run_result["returncode"] != 0:
        problems.append(
            f"{source_label}: child exited with status {run_result['returncode']}"
        )
    if run_result["summary_line"] is None:
        problems.append(f"{source_label}: could not parse a Unity summary line")
    else:
        if run_result["tests"] == 0:
            problems.append(f"{source_label}: zero-test run")
        if run_result["failures"]:
            problems.append(
                f"{source_label}: {run_result['failures']} assertion failure(s)"
            )
    return problems


def main() -> int:
    files = load_config()
    stub_paths = stub_file_paths(files)
    before_hashes = hash_tree(stub_paths)

    problems = []
    evidence = {
        "task": "R48-T026",
        "exercise": "protein-translation",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "tool_versions": {
            "python": platform.python_version(),
            "cc_version": subprocess.run(
                ["cc", "--version"], capture_output=True, text=True
            ).stdout.splitlines()[0],
            "make_version": subprocess.run(
                ["make", "--version"], capture_output=True, text=True
            ).stdout.splitlines()[0],
            "platform": platform.platform(),
        },
        "config_files": files,
    }

    import tempfile

    with tempfile.TemporaryDirectory(prefix="r48-t026-") as tmp:
        tmp_root = Path(tmp)
        example_c = EXERCISE_DIR / pick(files["example"], ".c")

        reference_run = build_and_test(tmp_root, "reference", example_c, files)
        alternative_run = build_and_test(tmp_root, "alternative", ALT_IMPL, files)

    problems += evaluate(reference_run, "reference (.meta/example.c)")
    problems += evaluate(alternative_run, "alternative (alt_protein_translation.c)")

    if (
        reference_run["summary_line"]
        and alternative_run["summary_line"]
        and reference_run["tests"] != alternative_run["tests"]
    ):
        problems.append(
            "reference and alternative executed a different number of tests: "
            f"{reference_run['tests']} vs {alternative_run['tests']}"
        )

    after_hashes = hash_tree(stub_paths)
    if before_hashes != after_hashes:
        problems.append("learner stub files changed on disk during the check")

    evidence["reference_run"] = reference_run
    evidence["alternative_run"] = alternative_run
    evidence["stub_hashes_before"] = before_hashes
    evidence["stub_hashes_after"] = after_hashes
    evidence["problems"] = problems

    (WORK_DIR / "evidence.json").write_text(json.dumps(evidence, indent=2))

    if problems:
        print("FAIL:")
        for p in problems:
            print(f"  - {p}")
        return 1

    print(
        f"PASS: reference and alternative both executed "
        f"{reference_run['tests']} tests with 0 failures."
    )
    print(f"Evidence written to {WORK_DIR / 'evidence.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
