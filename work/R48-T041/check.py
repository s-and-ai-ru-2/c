#!/usr/bin/env python3
"""Run every darts canonical test against the maintained reference copy."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXERCISE = ROOT / "exercises/practice/darts"
EVIDENCE = Path(__file__).resolve().parent
EXPECTED_TESTS = 13
SELECTED_UUIDS = {
    "9033f731-0a3a-4d9c-b1c0-34a1c8362afb": "test_missed_target",
    "4c9f6ff4-c489-45fd-be8a-1fcb08b4d0ba": "test_on_the_outer_circle",
    "14378687-ee58-4c9b-a323-b089d5274be8": "test_on_the_middle_circle",
}


def parse_metadata(text: str) -> dict[str, dict[str, object]]:
    """Parse this file's TOML subset, using tomllib when the runtime provides it."""
    try:
        import tomllib  # type: ignore[import-not-found]

        return tomllib.loads(text)
    except ModuleNotFoundError:
        # macOS may provide Python 3.9 as `python3`; use another installed
        # standard-library TOML parser when available, then a strict local
        # parser for the simple tables used by this generated metadata file.
        for executable in ("python3.12", "python3.11"):
            path = shutil.which(executable)
            if not path:
                continue
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".toml", delete=False) as source:
                source.write(text)
                source_path = Path(source.name)
            try:
                result = subprocess.run(
                    [path, "-c", "import json,sys,tomllib; print(json.dumps(tomllib.loads(open(sys.argv[1], encoding='utf-8').read())))", str(source_path)],
                    text=True,
                    capture_output=True,
                    check=False,
                )
                if result.returncode == 0:
                    return json.loads(result.stdout)
                raise ValueError(f"TOML parser rejected tests.toml: {result.stderr.strip()}")
            finally:
                source_path.unlink(missing_ok=True)

        # Validate all syntax used here without adding a third-party runtime
        # dependency: UUID tables with quoted string values and optional booleans.
        parsed: dict[str, dict[str, object]] = {}
        current: dict[str, object] | None = None
        for line_number, raw_line in enumerate(text.splitlines(), 1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            table = re.fullmatch(r"\[([0-9a-f-]{36})\]", line)
            if table:
                key = table.group(1)
                if key in parsed:
                    raise ValueError(f"duplicate TOML table {key} on line {line_number}")
                current = parsed.setdefault(key, {})
                continue
            assignment = re.fullmatch(r"([a-z_]+)\s*=\s*(.+)", line)
            if not assignment or current is None:
                raise ValueError(f"unsupported or invalid TOML syntax on line {line_number}: {line}")
            key, value = assignment.groups()
            if key in current:
                raise ValueError(f"duplicate TOML key {key} on line {line_number}")
            if value in ("true", "false"):
                current[key] = value == "true"
            elif re.fullmatch(r'"(?:[^"\\]|\\.)*"', value):
                current[key] = json.loads(value)
            else:
                raise ValueError(f"unsupported TOML value on line {line_number}: {value}")
        return parsed


def command_version(command: list[str]) -> str:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    return (result.stdout or result.stderr).strip().splitlines()[0]


def main() -> int:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    metadata_path = EXERCISE / ".meta/tests.toml"
    metadata_text = metadata_path.read_text(encoding="utf-8")
    metadata = parse_metadata(metadata_text)
    config = json.loads((EXERCISE / ".meta/config.json").read_text(encoding="utf-8"))
    included_before = len(metadata)
    excluded_before = sum(bool(case.get("include") is False) for case in metadata.values())
    included_after = included_before
    excluded_after = excluded_before

    assert included_before == EXPECTED_TESTS, f"expected {EXPECTED_TESTS} canonical cases, found {included_before}"
    assert excluded_before == 0, f"expected no exclusions, found {excluded_before}"
    for case_uuid, test_name in SELECTED_UUIDS.items():
        assert case_uuid in metadata, f"missing selected UUID {case_uuid}"
        assert test_name in metadata[case_uuid].get("comment", ""), f"rationale for {case_uuid} must name {test_name}"

    solution_paths = config["files"]["solution"]
    test_path, = config["files"]["test"]
    example_paths = config["files"]["example"]
    assert len(solution_paths) == len(example_paths), "config.json solution/example file counts differ"
    reference_pairs = list(zip(solution_paths, example_paths))
    test_source = (EXERCISE / test_path).read_text(encoding="utf-8")
    cases = []
    case_pattern = re.compile(
        r"static void (test_[a-z0-9_]+)\(void\)\s*\{(?P<body>.*?)\n\}",
        flags=re.DOTALL,
    )
    for match in case_pattern.finditer(test_source):
        body = match.group("body")
        input_match = re.search(r"landing_position\s*=\s*\{\s*([-+\d.]+)F?,\s*([-+\d.]+)F?\s*\}", body)
        expected_match = re.search(r"uint8_t expected\s*=\s*(\d+)", body)
        if input_match and expected_match:
            cases.append({
                "test": match.group(1),
                "landing_position": [float(input_match.group(1)), float(input_match.group(2))],
                "expected_score": int(expected_match.group(1)),
            })
    assert len(cases) == EXPECTED_TESTS, f"expected {EXPECTED_TESTS} input cases, found {len(cases)}"
    (EVIDENCE / "inputs.json").write_text(json.dumps(cases, indent=2) + "\n", encoding="utf-8")
    ignore_count = len(re.findall(r"^\s*TEST_IGNORE\(\);\s*(?://[^\n]*)?$", test_source, flags=re.MULTILINE))
    assert ignore_count == EXPECTED_TESTS - 1, f"expected {EXPECTED_TESTS - 1} ignored learner tests, found {ignore_count}"
    enabled_source = re.sub(r"^\s*TEST_IGNORE\(\);\s*(?://[^\n]*)?\n", "", test_source, flags=re.MULTILINE)
    assert "TEST_IGNORE();" not in enabled_source, "could not enable every intended case in scratch copy"

    with tempfile.TemporaryDirectory(prefix="darts-reference-") as temp_dir:
        scratch = Path(temp_dir) / "darts"
        shutil.copytree(EXERCISE, scratch, ignore=shutil.ignore_patterns("*.out", "*.o", "*.dSYM"))
        # Use config.json paths and make all intended generated cases active in this copy only.
        for solution_path, example_path in reference_pairs:
            (scratch / solution_path).write_text((EXERCISE / example_path).read_text(encoding="utf-8"), encoding="utf-8")
        (scratch / test_path).write_text(enabled_source, encoding="utf-8")
        run = subprocess.run(["make", "test"], cwd=scratch, text=True, capture_output=True, check=False)
        output = run.stdout + run.stderr
        plain_output = re.sub(r"\x1b\[[0-9;]*m", "", output)
        count_match = re.search(
            r"(?:OK\s*\(\s*(\d+) tests?,\s*(\d+) failures?,\s*(\d+) ignored\s*\)|(\d+) Tests\s+(\d+) Failures\s+(\d+) Ignored)",
            plain_output,
            flags=re.IGNORECASE,
        )
        counts = tuple(map(int, count_match.groups()[:3])) if count_match and count_match.group(1) else (
            tuple(map(int, count_match.groups()[3:])) if count_match else None
        )
        if run.returncode != 0:
            reason = f"make test exited with status {run.returncode}"
        elif not count_match:
            reason = "Unity test count was missing from output"
        elif counts[0] != EXPECTED_TESTS:
            reason = f"expected {EXPECTED_TESTS} executed tests, found {counts[0]}"
        elif counts[1] != 0:
            reason = f"Unity reported {counts[1]} failures"
        elif counts[2] != 0:
            reason = f"Unity reported {counts[2]} ignored tests"
        else:
            reason = "all assertions passed"

    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "exercise": "exercises/practice/darts",
        "scratch_inputs": {
            "reference_pairs": [{"source": source, "destination": destination} for destination, source in reference_pairs],
            "test_source": test_path,
            "ignored_tests_removed_in_copy": ignore_count,
            "case_inputs_file": str(EVIDENCE / "inputs.json"),
        },
        "canonical_case_counts": {
            "before": {"included": included_before, "excluded": excluded_before},
            "after": {"included": included_after, "excluded": excluded_after},
        },
        "expected": {"executed": EXPECTED_TESTS, "failures": 0, "ignored": 0},
        "actual": {
            "return_code": run.returncode,
            "unity_counts": {
                "executed": counts[0] if counts else None,
                "failures": counts[1] if counts else None,
                "ignored": counts[2] if counts else None,
            },
            "output": output,
        },
        "tool_versions": {
            "python": sys.version.split()[0],
            "make": command_version(["make", "--version"]),
            "compiler": command_version(["cc", "--version"]),
        },
        "result": reason,
    }
    (EVIDENCE / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Canonical cases: {included_after} included, {excluded_after} excluded (unchanged)")
    print(f"Expected: {EXPECTED_TESTS} executed, 0 failures, 0 ignored")
    print(f"Actual: {reason}")
    print(f"Evidence: {EVIDENCE / 'results.json'}")
    return 0 if reason == "all assertions passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
