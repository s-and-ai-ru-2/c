#!/usr/bin/env python3
"""Automated check for task R48-T021 (resistor-color canonical-case rationale).

What it does
------------
1. Resolves the solution / test / example files from
   ``exercises/practice/resistor-color/.meta/config.json``.
2. Copies the whole exercise (including dotfiles such as ``.meta`` and ``.docs``)
   into a throw-away temporary directory.  The working tree is never modified.
3. Substitutes the maintained reference implementation (``.meta/example.c`` /
   ``.meta/example.h``) for the learner stub *only inside the copy*.
4. Enables every intended case by stripping the ``TEST_IGNORE();`` lines from
   the copied test file.
5. Runs ``make test`` with the supplied exercise makefile and the bundled Unity
   framework.
6. Checks the child return code and the Unity test counts.  The script exits
   non-zero when the build fails, when zero tests run, or when any assertion
   fails / any case stays ignored.
7. Writes inputs, expected-vs-actual results, the build log and tool versions
   into ``work/R48-T021/``.

The script is self-contained (standard library only) and works on POSIX and on
Windows (where it locates the MinGW ``gcc`` / ``make`` and a ``bash`` to use as
the makefile ``SHELL``).
"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# --------------------------------------------------------------------------- #
# Locations
# --------------------------------------------------------------------------- #
WORK_DIR = Path(__file__).resolve().parent
REPO_ROOT = WORK_DIR.parents[1]
EXERCISE = REPO_ROOT / "exercises" / "practice" / "resistor-color"
CONFIG = EXERCISE / ".meta" / "config.json"

# The three canonical cases this task must give a rationale for, plus the
# fourth enabled case.  Used only to cross-check the executed test count.
EXPECTED_CASES = 4


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def log(msg: str) -> None:
    print(msg, flush=True)


def fail(msg: str) -> "NoReturn":  # type: ignore[name-defined]
    log("FAIL: " + msg)
    sys.exit(1)


def run(cmd, cwd=None, env=None):
    """Run a command, returning (returncode, combined_output)."""
    log("$ " + " ".join(str(c) for c in cmd))
    proc = subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd) if cwd else None,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    return proc.returncode, proc.stdout


def first_line(text: str) -> str:
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ""


# --------------------------------------------------------------------------- #
# Tool discovery (gcc / make / bash)
# --------------------------------------------------------------------------- #
def find_mingw_bin() -> Path | None:
    """Locate the MinGW bin directory that holds gcc.exe / mingw32-make.exe."""
    env = os.environ.get("MINGW_BIN")
    if env and (Path(env) / "gcc.exe").exists():
        return Path(env)

    candidates = []
    local = os.environ.get("LOCALAPPDATA")
    if local:
        base = Path(local) / "Microsoft" / "WinGet" / "Packages"
        if base.exists():
            for pkg in base.glob("*WinLibs*"):
                for gcc in pkg.rglob("gcc.exe"):
                    candidates.append(gcc.parent)
    # Common standalone locations.
    for c in [
        Path(r"C:\msys64\mingw64\bin"),
        Path(r"C:\MinGW\bin"),
        Path(r"C:\mingw64\bin"),
    ]:
        if (c / "gcc.exe").exists():
            candidates.append(c)

    # Also honour whatever is already on PATH.
    for name in ("gcc.exe", "gcc"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found).parent)

    for c in candidates:
        if (c / "gcc.exe").exists():
            return c
    return None


def find_bash() -> Path | None:
    """Locate a bash/sh usable as the makefile SHELL (needed on Windows)."""
    for name in ("bash.exe", "bash", "sh.exe", "sh"):
        found = shutil.which(name)
        if found:
            return Path(found)
    for c in [
        Path(r"C:\Program Files\Git\bin\bash.exe"),
        Path(r"C:\Program Files\Git\usr\bin\bash.exe"),
        Path(r"C:\Program Files\Git\bin\sh.exe"),
    ]:
        if c.exists():
            return c
    return None


def short_path(path: Path) -> str:
    """Return a space-free 8.3 short path on Windows, else the normal path."""
    if os.name != "nt":
        return str(path)
    try:
        import ctypes

        buf = ctypes.create_unicode_buffer(512)
        get = ctypes.windll.kernel32.GetShortPathNameW
        n = get(str(path), buf, 512)
        if n:
            return buf.value
    except Exception:
        pass
    return str(path)


def make_shims(tmp: Path, mingw_bin: Path | None) -> tuple[Path, Path | None]:
    """Create a temp bin dir exposing ``make`` (and gcc) for the build.

    Returns (shim_bin_dir, gcc_path).
    """
    shim = tmp / "shim-bin"
    shim.mkdir(parents=True, exist_ok=True)

    gcc_path = None
    if mingw_bin:
        gcc_path = mingw_bin / "gcc.exe"
        make_src = mingw_bin / "mingw32-make.exe"
        if make_src.exists():
            # mingw32-make is self-contained; a copy named make.exe lets the
            # literal ``make test`` invocation from the brief work verbatim.
            shutil.copy2(make_src, shim / "make.exe")
        if gcc_path.exists():
            # gcc needs its DLLs, so expose it via a tiny wrapper that calls the
            # real binary from its own directory (DLLs resolve next to it).
            (shim / "gcc.bat").write_text(
                f'@echo off\r\n"{gcc_path}" %*\r\n', encoding="utf-8"
            )
            (shim / "cc.bat").write_text(
                f'@echo off\r\n"{gcc_path}" %*\r\n', encoding="utf-8"
            )
    return shim, gcc_path


# --------------------------------------------------------------------------- #
# Core
# --------------------------------------------------------------------------- #
def main() -> None:
    if not CONFIG.exists():
        fail(f"config.json not found at {CONFIG}")

    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    files = config.get("files", {})
    solution = files.get("solution", [])
    test_files = files.get("test", [])
    example = files.get("example", [])
    if not solution or not test_files or not example:
        fail(f"config.json missing solution/test/example entries: {config}")

    # ---- tool versions (evidence) ------------------------------------- #
    mingw_bin = find_mingw_bin()
    bash = find_bash()
    versions = {
        "python": first_line(run([sys.executable, "--version"])[1]),
        "platform": platform.platform(),
        "mingw_bin": str(mingw_bin) if mingw_bin else None,
        "bash": str(bash) if bash else None,
    }
    if mingw_bin and (mingw_bin / "gcc.exe").exists():
        versions["gcc"] = first_line(run([mingw_bin / "gcc.exe", "--version"])[1])
        mk = mingw_bin / "mingw32-make.exe"
        if mk.exists():
            versions["make"] = first_line(run([mk, "--version"])[1])

    # ---- fresh temp copy of the exercise (dotfiles included) ---------- #
    tmp = Path(tempfile.mkdtemp(prefix="r48t021-"))
    scratch = tmp / "resistor-color"
    shutil.copytree(EXERCISE, scratch, copy_function=shutil.copy2)

    # Substitute the reference implementation only inside the copy.
    # Pair example files with solution files by extension.
    sol_by_ext = {Path(s).suffix: s for s in solution}
    substituted = []
    for ex in example:
        ext = Path(ex).suffix
        if ext in sol_by_ext:
            src = scratch / ex
            dst = scratch / sol_by_ext[ext]
            shutil.copy2(src, dst)
            substituted.append([ex, sol_by_ext[ext]])
    if not substituted:
        fail("could not map any example file onto a solution file")

    # Enable every intended case: drop the TEST_IGNORE() lines.
    enabled = []
    for tf in test_files:
        tpath = scratch / tf
        original = tpath.read_text(encoding="utf-8")
        kept = [ln for ln in original.splitlines() if "TEST_IGNORE();" not in ln]
        new = "\n".join(kept) + ("\n" if original.endswith("\n") else "")
        tpath.write_text(new, encoding="utf-8")
        enabled.append(
            {
                "file": tf,
                "ignored_removed": original.count("TEST_IGNORE();"),
            }
        )

    # ---- build environment -------------------------------------------- #
    env = dict(os.environ)
    shim, gcc_path = make_shims(tmp, mingw_bin)
    path_parts = [str(shim)]
    if mingw_bin:
        path_parts.append(str(mingw_bin))
    if bash:
        path_parts.append(str(bash.parent))
    path_parts.append(env.get("PATH", ""))
    env["PATH"] = os.pathsep.join(path_parts)

    make_exe = shim / "make.exe"
    if not make_exe.exists():
        make_exe = Path(shutil.which("make") or "make")

    if os.name == "nt" and bash is not None:
        # The supplied makefile is Unix-style (``./tests.out``, ``./*.c``,
        # ``rm -rf``).  Running make *from inside* bash makes it use a real
        # POSIX shell (``/usr/bin/sh``) instead of the Windows no-shell fast
        # path, so those recipes work verbatim.  ``CC=gcc`` overrides the
        # makefile default ``cc`` which is not installed here.
        inner = "make test"
        if gcc_path is not None:
            inner = "CC=gcc " + inner
        make_cmd = [bash, "-c", inner]
    else:
        make_cmd = [make_exe, "test"]

    rc, output = run(make_cmd, cwd=scratch, env=env)

    # ---- parse Unity summary ------------------------------------------ #
    # Unity prints e.g. "4 Tests 0 Failures 0 Ignored" then "OK".
    tests = failures = ignored = None
    m = re.search(
        r"(\d+)\s+Tests?\s+(\d+)\s+Failures?\s+(\d+)\s+Ignored", output
    )
    if m:
        tests, failures, ignored = (int(m.group(1)), int(m.group(2)), int(m.group(3)))

    # Per-test PASS/FAIL lines (Unity with color wraps the status in ANSI codes).
    ansi = r"(?:\x1b\[[0-9;]*m)*"
    case_lines = re.findall(rf"(test_\w+):{ansi}(PASS|FAIL)", output)

    # ---- evidence ----------------------------------------------------- #
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    (WORK_DIR / "versions.txt").write_text(
        "\n".join(f"{k}: {v}" for k, v in versions.items()) + "\n", encoding="utf-8"
    )
    (WORK_DIR / "build.log").write_text(output, encoding="utf-8")
    inputs = {
        "exercise": str(EXERCISE),
        "config": str(CONFIG),
        "solution": solution,
        "test": test_files,
        "example": example,
        "substituted": substituted,
        "enabled": enabled,
        "make_cmd": [str(c) for c in make_cmd],
        "expected_cases": EXPECTED_CASES,
        "expected": {"tests": EXPECTED_CASES, "failures": 0, "ignored": 0},
    }
    (WORK_DIR / "inputs.json").write_text(
        json.dumps(inputs, indent=2) + "\n", encoding="utf-8"
    )
    actual = {
        "returncode": rc,
        "tests": tests,
        "failures": failures,
        "ignored": ignored,
        "case_lines": case_lines,
        "parsed": tests is not None,
    }
    (WORK_DIR / "expected_vs_actual.json").write_text(
        json.dumps({"expected": inputs["expected"], "actual": actual}, indent=2) + "\n",
        encoding="utf-8",
    )

    # ---- report ------------------------------------------------------- #
    log("")
    log("== R48-T021 resistor-color check ==")
    log(f"make return code : {rc}")
    log(f"executed cases   : {tests}")
    log(f"failures         : {failures}")
    log(f"ignored          : {ignored}")
    if case_lines:
        for name, status in case_lines:
            log(f"  {name}: {status}")

    # ---- assertions (non-zero exit on any failure) -------------------- #
    problems = []
    if rc != 0:
        problems.append(f"make exited with {rc}")
    if tests is None:
        problems.append("could not parse Unity test summary")
    else:
        if tests == 0:
            problems.append("zero tests executed")
        if tests != EXPECTED_CASES:
            problems.append(f"expected {EXPECTED_CASES} cases, ran {tests}")
        if failures:
            problems.append(f"{failures} assertion(s) failed")
        if ignored:
            problems.append(f"{ignored} case(s) still ignored")

    if problems:
        log("")
        for p in problems:
            log("  - " + p)
        log(f"\nEvidence written to {WORK_DIR}")
        sys.exit(1)

    log("\nOK: all intended cases pass against the reference; learner stub untouched.")
    log(f"Evidence written to {WORK_DIR}")
    sys.exit(0)


if __name__ == "__main__":
    main()