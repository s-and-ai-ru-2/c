#!/usr/bin/env python3
"""Automated check for task R48-T024 (space-age is_planet readability refactor).

Verifies, in throw-away temporary copies (the working tree is never touched):

  1. The REFACTORED reference (current .meta/example.c) passes every enabled
     case: copy the exercise (dotfiles included), substitute the reference for
     the learner stub, enable all cases, run ``make test``; assert rc == 0,
     executed == EXPECTED_CASES, 0 failures, 0 ignored.

  2. BEFORE/AFTER AGREE: the ORIGINAL is_planet (reconstructed by swapping the
     refactored function back to the previous form) is built the same way and
     produces the SAME per-case results on all enabled cases. This proves the
     refactor is behaviour-preserving (no public API / dependency change).

Exit code is non-zero if the refactored build does not pass, if the original
does not pass, if the two disagree on any case, if zero tests run, or if a child
exits unexpectedly.  Evidence is written to ``work/R48-T024/``.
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

WORK_DIR = Path(__file__).resolve().parent
REPO_ROOT = WORK_DIR.parents[1]
EXERCISE = REPO_ROOT / "exercises" / "practice" / "space-age"
CONFIG = EXERCISE / ".meta" / "config.json"

EXPECTED_CASES = 9

# The previous (original) is_planet, kept verbatim so the check can rebuild the
# "before" variant and prove the refactor is behaviour-preserving.
ORIGINAL_IS_PLANET = """static bool is_planet(planet_t planet)
{
   bool result = false;

   switch (planet) {
      case MERCURY:
      case VENUS:
      case EARTH:
      case MARS:
      case JUPITER:
      case SATURN:
      case URANUS:
      case NEPTUNE:
         result = true;
   }

   return result;
}"""

# The refactored is_planet (current reference): no mutable `result`, explicit
# `default: return false;`.
REFACTORED_IS_PLANET = """static bool is_planet(planet_t planet)
{
   switch (planet) {
      case MERCURY:
      case VENUS:
      case EARTH:
      case MARS:
      case JUPITER:
      case SATURN:
      case URANUS:
      case NEPTUNE:
         return true;
      default:
         return false;
   }
}"""


def log(msg: str) -> None:
    print(msg, flush=True)


def run(cmd, cwd=None, env=None):
    log("$ " + " ".join(str(c) for c in cmd))
    proc = subprocess.run(
        [str(c) for c in cmd], cwd=str(cwd) if cwd else None, env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
    )
    return proc.returncode, proc.stdout


def first_line(text: str) -> str:
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ""


# --------------------------------------------------------------------------- #
# Tool discovery
# --------------------------------------------------------------------------- #
def find_mingw_bin() -> Path | None:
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
    for c in [Path(r"C:\msys64\mingw64\bin"), Path(r"C:\MinGW\bin"), Path(r"C:\mingw64\bin")]:
        if (c / "gcc.exe").exists():
            candidates.append(c)
    for name in ("gcc.exe", "gcc"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found).parent)
    for c in candidates:
        if (c / "gcc.exe").exists():
            return c
    return None


def find_bash() -> Path | None:
    for name in ("bash.exe", "bash", "sh.exe", "sh"):
        found = shutil.which(name)
        if found:
            return Path(found)
    for c in [Path(r"C:\Program Files\Git\bin\bash.exe"),
              Path(r"C:\Program Files\Git\usr\bin\bash.exe"),
              Path(r"C:\Program Files\Git\bin\sh.exe")]:
        if c.exists():
            return c
    return None


def make_shims(tmp: Path, mingw_bin: Path | None):
    shim = tmp / "shim-bin"
    shim.mkdir(parents=True, exist_ok=True)
    gcc_path = None
    if mingw_bin:
        gcc_path = mingw_bin / "gcc.exe"
        mk = mingw_bin / "mingw32-make.exe"
        if mk.exists():
            shutil.copy2(mk, shim / "make.exe")
    return shim, gcc_path


# --------------------------------------------------------------------------- #
# Build one variant of the reference and return parsed results.
# --------------------------------------------------------------------------- #
def build_variant(tmp: Path, config: dict, example_text: str, tag: str) -> dict:
    files = config["files"]
    solution, test_files, example = files["solution"], files["test"], files["example"]

    scratch = tmp / tag / "space-age"
    shutil.copytree(EXERCISE, scratch, copy_function=shutil.copy2)

    # Substitute the given reference text for the learner stub (copy only).
    # Only the .c solution is overridden with example_text; the header is copied
    # verbatim from .meta/example.h.
    sol_by_ext = {Path(s).suffix: s for s in solution}
    for ex in example:
        ext = Path(ex).suffix
        if ext in sol_by_ext:
            dst = scratch / sol_by_ext[ext]
            if ext == ".c":
                dst.write_text(example_text, encoding="utf-8")
            else:
                shutil.copy2(scratch / ex, dst)

    # Enable every intended case.
    for tf in test_files:
        tpath = scratch / tf
        original = tpath.read_text(encoding="utf-8")
        kept = [ln for ln in original.splitlines() if "TEST_IGNORE();" not in ln]
        tpath.write_text("\n".join(kept) + ("\n" if original.endswith("\n") else ""), encoding="utf-8")

    mingw_bin = find_mingw_bin()
    bash = find_bash()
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
        inner = "make test"
        if gcc_path is not None:
            inner = "CC=gcc " + inner
        make_cmd = [bash, "-c", inner]
    else:
        make_cmd = [make_exe, "test"]

    rc, output = run(make_cmd, cwd=scratch, env=env)

    m = re.search(r"(\d+)\s+Tests?\s+(\d+)\s+Failures?\s+(\d+)\s+Ignored", output)
    tests = failures = ignored = None
    if m:
        tests, failures, ignored = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    ansi = r"(?:\x1b\[[0-9;]*m)*"
    case_lines = re.findall(rf"(test_\w+):{ansi}(PASS|FAIL)", output)
    return {"returncode": rc, "output": output, "tests": tests, "failures": failures,
            "ignored": ignored, "case_lines": case_lines, "make_cmd": [str(c) for c in make_cmd]}


def main() -> None:
    if not CONFIG.exists():
        log(f"FAIL: config.json not found at {CONFIG}")
        sys.exit(1)
    config = json.loads(CONFIG.read_text(encoding="utf-8"))

    versions = {"python": first_line(run([sys.executable, "--version"])[1]),
                "platform": platform.platform()}
    mingw_bin = find_mingw_bin()
    if mingw_bin and (mingw_bin / "gcc.exe").exists():
        versions["gcc"] = first_line(run([mingw_bin / "gcc.exe", "--version"])[1])
        mk = mingw_bin / "mingw32-make.exe"
        if mk.exists():
            versions["make"] = first_line(run([mk, "--version"])[1])

    # Current (refactored) reference text.
    example_path = EXERCISE / config["files"]["example"][0]
    refactored_text = example_path.read_text(encoding="utf-8")
    if REFACTORED_IS_PLANET not in refactored_text:
        log("FAIL: current example.c does not contain the expected refactored is_planet")
        sys.exit(1)
    original_text = refactored_text.replace(REFACTORED_IS_PLANET, ORIGINAL_IS_PLANET)

    tmp = Path(tempfile.mkdtemp(prefix="r48t024-"))
    refactored = build_variant(tmp, config, refactored_text, "refactored")
    original = build_variant(tmp, config, original_text, "original")

    # ---------------- evidence ---------------- #
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    (WORK_DIR / "versions.txt").write_text("\n".join(f"{k}: {v}" for k, v in versions.items()) + "\n", encoding="utf-8")
    (WORK_DIR / "refactored_build.log").write_text(refactored["output"], encoding="utf-8")
    (WORK_DIR / "original_build.log").write_text(original["output"], encoding="utf-8")
    (WORK_DIR / "inputs.json").write_text(json.dumps({
        "exercise": str(EXERCISE), "config": str(CONFIG),
        "solution": config["files"]["solution"], "test": config["files"]["test"],
        "example": config["files"]["example"], "expected_cases": EXPECTED_CASES,
        "refactor": "is_planet: remove mutable `result` local; return true per valid case; explicit `default: return false;`",
        "refactored_make_cmd": refactored["make_cmd"], "original_make_cmd": original["make_cmd"],
    }, indent=2) + "\n", encoding="utf-8")

    def fmt(r):
        return {"returncode": r["returncode"], "tests": r["tests"], "failures": r["failures"],
                "ignored": r["ignored"], "case_lines": r["case_lines"]}

    (WORK_DIR / "expected_vs_actual.json").write_text(json.dumps({
        "refactored": {"expected": {"tests": EXPECTED_CASES, "failures": 0, "ignored": 0, "returncode": 0},
                       "actual": fmt(refactored)},
        "original": {"expected": {"tests": EXPECTED_CASES, "failures": 0, "ignored": 0, "returncode": 0},
                     "actual": fmt(original)},
        "per_case_agree": {n: s for (n, s) in refactored["case_lines"]} == {n: s for (n, s) in original["case_lines"]},
    }, indent=2) + "\n", encoding="utf-8")

    # ---------------- report ---------------- #
    log("")
    log("== R48-T024 space-age is_planet refactor check ==")
    for label, r in (("refactored", refactored), ("original", original)):
        log(f"[{label}] rc={r['returncode']} tests={r['tests']} failures={r['failures']} ignored={r['ignored']}")
        for name, status in r["case_lines"]:
            log(f"    {name}: {status}")

    problems = []
    for label, r in (("refactored", refactored), ("original", original)):
        if r["returncode"] != 0:
            problems.append(f"{label} make exited with {r['returncode']}")
        if r["tests"] != EXPECTED_CASES:
            problems.append(f"{label} ran {r['tests']} cases, expected {EXPECTED_CASES}")
        if r["failures"]:
            problems.append(f"{label} had {r['failures']} failure(s)")
        if r["ignored"]:
            problems.append(f"{label} had {r['ignored']} ignored case(s)")
    # before/after agree on every case
    if {n: s for (n, s) in refactored["case_lines"]} != {n: s for (n, s) in original["case_lines"]}:
        problems.append("refactored and original disagree on per-case results")

    if problems:
        log("")
        for p in problems:
            log("  - " + p)
        log(f"\nEvidence written to {WORK_DIR}")
        sys.exit(1)

    log(f"\nOK: refactored reference passes all {EXPECTED_CASES} cases and matches the original on every case.")
    log(f"Evidence written to {WORK_DIR}")
    sys.exit(0)


if __name__ == "__main__":
    main()