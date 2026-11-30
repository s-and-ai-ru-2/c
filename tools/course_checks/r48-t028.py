#!/usr/bin/env python3
"""
R48-T028: config.json path/metadata checker.

Given an Exercism C-track exercise directory, validates the `files` object
in its `.meta/config.json`:

  * the file is present and parses as JSON with a `files` object,
  * every declared path, in every category (`solution`, `test`, `example`,
    and `editor` when present), resolves to a real file,
  * no declared path escapes the exercise directory (no `../` traversal,
    and no absolute path pointing elsewhere),
  * every resolved file actually exists on disk.

This parses the `files` object itself -- it does not guess roles from
filenames or extensions. It is intentionally independent of any one
exercise so it can be reused as a `tools/course_checks` module and as a
command-line validator:

    python3 tools/course_checks/r48-t028.py exercises/practice/<slug>

Exit status is 0 when the exercise's metadata is valid, 1 otherwise, with
one message per problem printed to stdout.
"""
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

FILE_CATEGORIES = ("solution", "test", "example", "editor")


@dataclass
class CheckResult:
    ok: bool
    errors: list = field(default_factory=list)


def resolve_declared_path(exercise_dir: Path, declared: str) -> Path:
    """Join `declared` onto `exercise_dir` without ever leaving it.

    Returns the resolved, real (symlink-free) path. Raises ValueError if
    `declared` is empty, absolute, or escapes `exercise_dir` via `..`.
    """
    if not declared or declared.strip() == "":
        raise ValueError("empty path")

    candidate = Path(declared)
    if candidate.is_absolute():
        raise ValueError(f"absolute path not allowed: {declared}")

    exercise_real = exercise_dir.resolve()
    joined = (exercise_dir / candidate).resolve()

    try:
        joined.relative_to(exercise_real)
    except ValueError:
        raise ValueError(f"path escapes exercise directory: {declared}")

    return joined


def check_exercise_metadata(exercise_dir: Path) -> CheckResult:
    exercise_dir = Path(exercise_dir)
    errors = []

    config_path = exercise_dir / ".meta" / "config.json"
    if not config_path.is_file():
        return CheckResult(False, [f"missing config.json: {config_path}"])

    try:
        config = json.loads(config_path.read_text())
    except json.JSONDecodeError as exc:
        return CheckResult(False, [f"config.json is not valid JSON: {exc}"])

    files = config.get("files")
    if not isinstance(files, dict):
        return CheckResult(False, ["config.json has no 'files' object"])

    declared_any = False
    for category in FILE_CATEGORIES:
        entries = files.get(category)
        if entries is None:
            continue
        if not isinstance(entries, list):
            errors.append(f"'files.{category}' is not a list")
            continue
        for declared in entries:
            declared_any = True
            try:
                resolved = resolve_declared_path(exercise_dir, declared)
            except ValueError as exc:
                errors.append(f"files.{category}: {exc}")
                continue
            if not resolved.is_file():
                errors.append(
                    f"files.{category}: declared file does not exist: {declared}"
                )

    if not declared_any:
        errors.append("config.json 'files' object declares no files at all")

    return CheckResult(ok=not errors, errors=errors)


def main(argv):
    if len(argv) != 2:
        print(f"usage: {argv[0]} <exercise-directory>", file=sys.stderr)
        return 2

    result = check_exercise_metadata(Path(argv[1]))
    if result.ok:
        print(f"OK: {argv[1]} metadata is valid")
        return 0

    print(f"FAIL: {argv[1]} metadata is invalid:")
    for error in result.errors:
        print(f"  - {error}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
