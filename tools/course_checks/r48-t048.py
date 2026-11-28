#!/usr/bin/env python3
"""Validate word-count exercise file paths declared in .meta/config.json."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_EXERCISE = Path("exercises/practice/word-count")
FILE_ROLES = {"solution", "test", "example", "editor"}


class ConfigError(ValueError):
    pass


def validate_config(config_path: Path, exercise_dir: Path) -> dict[str, list[str]]:
    try:
        config: Any = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"cannot read config JSON: {exc}") from exc
    if not isinstance(config, dict) or not isinstance(config.get("files"), dict):
        raise ConfigError("config must contain a 'files' object")

    files = config["files"]
    resolved: dict[str, list[str]] = {}
    for role, entries in files.items():
        if role not in FILE_ROLES:
            raise ConfigError(f"unsupported files role {role!r}")
        if not isinstance(entries, list) or not entries:
            raise ConfigError(f"files.{role} must be a non-empty array")
        resolved[role] = []
        for entry in entries:
            if not isinstance(entry, str) or not entry:
                raise ConfigError(f"files.{role} contains a non-string or empty path")
            candidate = Path(entry)
            if candidate.is_absolute() or ".." in candidate.parts:
                raise ConfigError(f"files.{role} path {entry!r} must stay inside the exercise")
            target = (exercise_dir / candidate).resolve()
            root = exercise_dir.resolve()
            if not target.is_relative_to(root):
                raise ConfigError(f"files.{role} path {entry!r} resolves outside the exercise")
            if not target.is_file():
                raise ConfigError(f"files.{role} path {entry!r} does not exist")
            resolved[role].append(entry)
    for required in ("solution", "test", "example"):
        if required not in resolved:
            raise ConfigError(f"files.{required} is required")
    return resolved


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=REPOSITORY_ROOT / DEFAULT_EXERCISE / ".meta/config.json")
    parser.add_argument("--exercise", type=Path, default=REPOSITORY_ROOT / DEFAULT_EXERCISE)
    args = parser.parse_args()
    try:
        resolved = validate_config(args.config, args.exercise)
    except ConfigError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print("PASS: word-count metadata paths resolve inside the exercise")
    for role, paths in resolved.items():
        print(f"  {role}: {', '.join(paths)}")
    if "editor" not in resolved:
        print("  editor: not declared (no editor files are configured for this exercise)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
