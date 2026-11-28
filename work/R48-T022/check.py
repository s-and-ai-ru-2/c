#!/usr/bin/env python3
"""Automated check for task R48-T022 (armstrong-numbers reproducible tests).

Two independent parts, both must pass:

PART 1 — build / test against the reference
  * Resolve solution / test / example files from
    ``exercises/practice/armstrong-numbers/.meta/config.json``.
  * Copy the whole exercise (dotfiles included) into a throw-away temp dir.
  * Substitute the maintained reference (``.meta/example.c`` / ``.h``) for the
    learner stub *only inside the copy*.
  * Enable every intended case (strip ``TEST_IGNORE();``).
  * Run ``make test`` with the supplied makefile + Unity.
  * Assert the child return code is 0, the executed-case count is the number of
    enabled cases, and there are zero failures / zero still-ignored cases.

PART 2 — generator reproducibility
  * Use the track's own generator ``bin/generate_tests`` (Jinja2 template
    ``.meta/template.j2`` + ``.meta/tests.toml`` + problem-specifications
    ``canonical-data.json``).
  * Run it in TWO fresh sandbox copies and compare the generated
    ``test_armstrong_numbers.c`` byte-for-byte (documented: ``generate_tests``
    embeds no timestamp, so no normalization is required; ``tests.toml`` is an
    input and is never rewritten by the generator).
  * Assert no case is silently dropped: number of generated ``RUN_TEST`` /
    test functions equals the number of enabled cases in ``tests.toml``.

Exit code is non-zero if any assertion fails, if ``make`` exits non-zero, if
zero tests run, or if the two generations differ.

Standard library only (plus ``jinja2`` for the generator, which the track's
``bin/generate_tests`` already requires). Works on POSIX and Windows.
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
EXERCISE = REPO_ROOT / "exercises" / "practice" / "armstrong-numbers"
CONFIG = EXERCISE / ".meta" / "config.json"
GENERATOR = REPO_ROOT / "bin" / "generate_tests"
# Vendored problem-specifications canonical data (evidence + offline input).
CANONICAL = WORK_DIR / "canonical-data.json"

# 11 canonical cases, 2 excluded (include=false) -> 9 enabled cases.
EXPECTED_CASES = 9


def log(msg: str) -> None:
    print(msg, flush=True)


def run(cmd, cwd=None, env=None):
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
    for c in [
        Path(r"C:\Program Files\Git\bin\bash.exe"),
        Path(r"C:\Program Files\Git\usr\bin\bash.exe"),
        Path(r"C:\Program Files\Git\bin\sh.exe"),
    ]:
        if c.exists():
            return c
    return None


def make_shims(tmp: Path, mingw_bin: Path | None) -> tuple[Path, Path | None]:
    shim = tmp / "shim-bin"
    shim.mkdir(parents=True, exist_ok=True)
    gcc_path = None
    if mingw_bin:
        gcc_path = mingw_bin / "gcc.exe"
        make_src = mingw_bin / "mingw32-make.exe"
        if make_src.exists():
            shutil.copy2(make_src, shim / "make.exe")
    return shim, gcc_path


# --------------------------------------------------------------------------- #
# Part 1: build / test
# --------------------------------------------------------------------------- #
def build_and_test(tmp: Path, config: dict, versions: dict) -> dict:
    files = config["files"]
    solution, test_files, example = files["solution"], files["test"], files["example"]

    scratch = tmp / "build" / "armstrong-numbers"
    shutil.copytree(EXERCISE, scratch, copy_function=shutil.copy2)

    # Substitute reference for the stub (copy only).
    sol_by_ext = {Path(s).suffix: s for s in solution}
    substituted = []
    for ex in example:
        ext = Path(ex).suffix
        if ext in sol_by_ext:
            shutil.copy2(scratch / ex, scratch / sol_by_ext[ext])
            substituted.append([ex, sol_by_ext[ext]])

    # Enable every intended case.
    ignored_removed = 0
    for tf in test_files:
        tpath = scratch / tf
        original = tpath.read_text(encoding="utf-8")
        kept = [ln for ln in original.splitlines() if "TEST_IGNORE();" not in ln]
        tpath.write_text("\n".join(kept) + ("\n" if original.endswith("\n") else ""), encoding="utf-8")
        ignored_removed += original.count("TEST_IGNORE();")

    # Build environment.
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

    return {
        "returncode": rc,
        "output": output,
        "tests": tests,
        "failures": failures,
        "ignored": ignored,
        "case_lines": case_lines,
        "substituted": substituted,
        "ignored_removed": ignored_removed,
        "make_cmd": [str(c) for c in make_cmd],
    }


# --------------------------------------------------------------------------- #
# Part 2: generator reproducibility
# --------------------------------------------------------------------------- #
def _sandbox(root: Path, tag: str) -> Path:
    dst = root / "exercises" / "practice" / "armstrong-numbers"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(EXERCISE, dst, copy_function=shutil.copy2)
    return dst


def generate_once(root: Path, home: Path) -> tuple[int, str]:
    env = dict(os.environ)
    env["HOME"] = str(home)
    env["XDG_CACHE_HOME"] = str(home / ".cache")
    return run([sys.executable, str(GENERATOR), "armstrong-numbers"], cwd=root, env=env)


def reproducibility(tmp: Path, config: dict) -> dict:
    # Fresh HOME cache with the vendored canonical data (offline).
    home = tmp / "repro-home"
    specs = home / ".cache" / "exercism" / "configlet" / "problem-specifications" / "exercises" / "armstrong-numbers"
    specs.mkdir(parents=True, exist_ok=True)
    if not CANONICAL.exists():
        return {"error": f"vendored canonical data missing: {CANONICAL}"}
    shutil.copy2(CANONICAL, specs / "canonical-data.json")

    root1 = tmp / "repro1"
    root2 = tmp / "repro2"
    ex1 = _sandbox(root1, "1")
    ex2 = _sandbox(root2, "2")

    rc1, out1 = generate_once(root1, home)
    rc2, out2 = generate_once(root2, home)

    test_name = config["files"]["test"][0]
    f1 = ex1 / test_name
    f2 = ex2 / test_name
    gen1 = f1.read_text(encoding="utf-8") if f1.exists() else None
    gen2 = f2.read_text(encoding="utf-8") if f2.exists() else None

    # tests.toml must be untouched by the generator (it is an input).
    toml1 = (ex1 / ".meta" / "tests.toml").read_text(encoding="utf-8")
    toml2 = (ex2 / ".meta" / "tests.toml").read_text(encoding="utf-8")

    # Count enabled cases in tests.toml and generated test functions.
    enabled_uuids = 0
    try:
        import tomllib

        data = tomllib.loads(toml1)
        enabled_uuids = sum(1 for v in data.values() if v.get("include", True))
    except Exception:
        enabled_uuids = -1
    run_tests = len(re.findall(r"RUN_TEST\(", gen1 or ""))
    test_funcs = len(re.findall(r"static void (test_\w+)\(void\)", gen1 or ""))

    return {
        "rc1": rc1,
        "rc2": rc2,
        "identical": (gen1 is not None and gen1 == gen2),
        "len1": len(gen1) if gen1 else None,
        "len2": len(gen2) if gen2 else None,
        "toml_unchanged": toml1 == toml2,
        "enabled_uuids": enabled_uuids,
        "run_tests": run_tests,
        "test_funcs": test_funcs,
        "out1": out1,
        "out2": out2,
        "gen1": gen1,
    }


# --------------------------------------------------------------------------- #
def main() -> None:
    if not CONFIG.exists():
        log(f"FAIL: config.json not found at {CONFIG}")
        sys.exit(1)
    config = json.loads(CONFIG.read_text(encoding="utf-8"))

    versions = {
        "python": first_line(run([sys.executable, "--version"])[1]),
        "platform": platform.platform(),
    }
    try:
        import jinja2

        versions["jinja2"] = jinja2.__version__
    except Exception:
        versions["jinja2"] = "MISSING"
    mingw_bin = find_mingw_bin()
    if mingw_bin and (mingw_bin / "gcc.exe").exists():
        versions["gcc"] = first_line(run([mingw_bin / "gcc.exe", "--version"])[1])
        mk = mingw_bin / "mingw32-make.exe"
        if mk.exists():
            versions["make"] = first_line(run([mk, "--version"])[1])

    tmp = Path(tempfile.mkdtemp(prefix="r48t022-"))
    build = build_and_test(tmp, config, versions)
    repro = reproducibility(tmp, config)

    # ---------------- evidence ---------------- #
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    (WORK_DIR / "versions.txt").write_text("\n".join(f"{k}: {v}" for k, v in versions.items()) + "\n", encoding="utf-8")
    (WORK_DIR / "build.log").write_text(build["output"], encoding="utf-8")
    (WORK_DIR / "inputs.json").write_text(json.dumps({
        "exercise": str(EXERCISE),
        "config": str(CONFIG),
        "generator": str(GENERATOR),
        "solution": config["files"]["solution"],
        "test": config["files"]["test"],
        "example": config["files"]["example"],
        "substituted": build["substituted"],
        "ignored_removed": build["ignored_removed"],
        "make_cmd": build["make_cmd"],
        "expected_cases": EXPECTED_CASES,
    }, indent=2) + "\n", encoding="utf-8")
    (WORK_DIR / "expected_vs_actual.json").write_text(json.dumps({
        "build": {
            "expected": {"tests": EXPECTED_CASES, "failures": 0, "ignored": 0, "returncode": 0},
            "actual": {
                "returncode": build["returncode"],
                "tests": build["tests"],
                "failures": build["failures"],
                "ignored": build["ignored"],
                "case_lines": build["case_lines"],
            },
        },
        "reproducibility": {k: v for k, v in repro.items() if k not in ("gen1", "out1", "out2")},
    }, indent=2) + "\n", encoding="utf-8")
    if repro.get("gen1"):
        (WORK_DIR / "generated_test_armstrong_numbers.c").write_text(repro["gen1"], encoding="utf-8")

    # ---------------- report ---------------- #
    log("")
    log("== R48-T022 armstrong-numbers check ==")
    log(f"[build] make rc   : {build['returncode']}")
    log(f"[build] executed  : {build['tests']}")
    log(f"[build] failures  : {build['failures']}")
    log(f"[build] ignored   : {build['ignored']}")
    for name, status in build["case_lines"]:
        log(f"    {name}: {status}")
    log(f"[repro] rc1/rc2   : {repro.get('rc1')}/{repro.get('rc2')}")
    log(f"[repro] identical : {repro.get('identical')} (len {repro.get('len1')}/{repro.get('len2')})")
    log(f"[repro] toml kept : {repro.get('toml_unchanged')}")
    log(f"[repro] enabled   : {repro.get('enabled_uuids')}  RUN_TEST={repro.get('run_tests')}  funcs={repro.get('test_funcs')}")

    problems = []
    # Part 1 assertions
    if build["returncode"] != 0:
        problems.append(f"make exited with {build['returncode']}")
    if build["tests"] is None:
        problems.append("could not parse Unity summary")
    else:
        if build["tests"] == 0:
            problems.append("zero tests executed")
        if build["tests"] != EXPECTED_CASES:
            problems.append(f"expected {EXPECTED_CASES} cases, ran {build['tests']}")
        if build["failures"]:
            problems.append(f"{build['failures']} assertion(s) failed")
        if build["ignored"]:
            problems.append(f"{build['ignored']} case(s) still ignored")
    # Part 2 assertions
    if repro.get("error"):
        problems.append("repro: " + repro["error"])
    else:
        if repro["rc1"] != 0 or repro["rc2"] != 0:
            problems.append(f"generator failed (rc {repro['rc1']}/{repro['rc2']})")
        if not repro["identical"]:
            problems.append("two generations differ")
        if not repro["toml_unchanged"]:
            problems.append("tests.toml changed during generation")
        if repro["enabled_uuids"] != EXPECTED_CASES:
            problems.append(f"enabled cases {repro['enabled_uuids']} != {EXPECTED_CASES}")
        if repro["run_tests"] != EXPECTED_CASES or repro["test_funcs"] != EXPECTED_CASES:
            problems.append(f"dropped cases: RUN_TEST={repro['run_tests']} funcs={repro['test_funcs']} != {EXPECTED_CASES}")

    if problems:
        log("")
        for p in problems:
            log("  - " + p)
        log(f"\nEvidence written to {WORK_DIR}")
        sys.exit(1)

    log("\nOK: all 9 enabled cases pass; two generations are byte-identical; no case dropped.")
    log(f"Evidence written to {WORK_DIR}")
    sys.exit(0)


if __name__ == "__main__":
    main()