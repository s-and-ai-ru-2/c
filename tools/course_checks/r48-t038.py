#!/usr/bin/env python3
"""Validate the "files" object in <exercise>/.meta/config.json.

Every declared path must be relative, stay inside the exercise directory and
exist. Exits 1 on any problem. Problem lines start with a reason code:
MISSING, OUTSIDE, EMPTY, TYPE or CONFIG.

Usage: python3 tools/course_checks/r48-t038.py <exercise_dir> [--markdown]
"""
import json
import sys
from pathlib import Path, PurePosixPath

ROLES = {
    "solution": "Learner stub: the files the student edits and submits",
    "test": "Unity test file, compiled together with the solution",
    "example": "Maintained reference solution, swapped in for the stub by CI",
    "editor": "Read-only helper file shown to the learner",
    "invalidator": "Changing it invalidates existing community solutions",
}
REQUIRED = ("solution", "test", "example")


def check(exercise_dir):
    ex = Path(exercise_dir).resolve()
    problems, rows = [], []
    try:
        files = json.loads((ex / ".meta" / "config.json").read_text())["files"]
    except Exception as e:  # unreadable or malformed config
        return [f"CONFIG .meta/config.json: {e}"], rows
    for key in REQUIRED:
        if not files.get(key):
            problems.append(f"EMPTY {key}: no files declared")
    for key, paths in files.items():
        if not isinstance(paths, list) or not all(isinstance(p, str) for p in paths):
            problems.append(f"TYPE {key}: must be a list of strings")
            continue
        for p in paths:
            pure = PurePosixPath(p)
            target = (ex / p).resolve()
            if pure.is_absolute() or ".." in pure.parts or not target.is_relative_to(ex):
                problems.append(f"OUTSIDE {key}: {p}")
            elif not target.is_file():
                problems.append(f"MISSING {key}: {p}")
            else:
                rows.append((key, p))
    if not (ex / ".meta" / "tests.toml").is_file():
        problems.append("MISSING tests.toml: .meta/tests.toml")
    return problems, rows


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    problems, rows = check(argv[1])
    if "--markdown" in argv:
        prefix = argv[1].rstrip("/")
        print("| Role | Path | Purpose |")
        print("|------|------|---------|")
        for key, p in rows:
            print(f"| `{key}` | `{prefix}/{p}` | {ROLES.get(key, 'Declared in config.json')} |")
    else:
        for key, p in rows:
            print(f"OK {key}: {p}")
    for line in problems:
        print(line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
