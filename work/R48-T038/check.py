#!/usr/bin/env python3
"""R48-T038 check: real config passes the path checker; three broken fixtures
fail for the intended reason; all enabled tests pass on the reference; learner
stub stays unsolved; the maintenance doc names every declared path."""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REL = "exercises/practice/largest-series-product"
EX = ROOT / REL
CHECKER = ROOT / "tools" / "course_checks" / "r48-t038.py"
DOC = ROOT / "docs" / "maintenance" / "largest-series-product.md"
SUMMARY = re.compile(r"(\d+) Tests (\d+) Failures (\d+) Ignored")

cfg = json.loads((EX / ".meta" / "config.json").read_text())["files"]
sol_c = next(f for f in cfg["solution"] if f.endswith(".c"))
sol_h = next((f for f in cfg["solution"] if f.endswith(".h")), None)
ex_c = next(f for f in cfg["example"] if f.endswith(".c"))
ex_h = next((f for f in cfg["example"] if f.endswith(".h")), None)
tests = cfg["test"]
errors, record = [], {}

def version(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True).stdout.splitlines()[0]
    except Exception as e:
        return f"unavailable: {e}"

def run_checker(exdir):
    r = subprocess.run([sys.executable, str(CHECKER), str(exdir)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr

# 1. real metadata
rc, out = run_checker(EX)
record["real_config"] = {"expected": "exit 0", "actual": f"exit {rc}", "output": out}
print(f"real config            -> exit {rc}")
if rc != 0:
    errors.append("real config failed the path checker")

# 2. broken fixtures, each in its own temp copy
def fx_missing_reference(d):
    (d / ex_c).unlink()
def fx_missing_test(d):
    (d / tests[0]).unlink()
def fx_outside(d):
    p = d / ".meta" / "config.json"
    c = json.loads(p.read_text())
    c["files"]["solution"].append("../hello-world/hello_world.c")
    p.write_text(json.dumps(c, indent=2))

fixtures = [("missing_reference", fx_missing_reference, f"MISSING example: {ex_c}"),
            ("missing_test", fx_missing_test, f"MISSING test: {tests[0]}"),
            ("outside_exercise", fx_outside, "OUTSIDE solution: ../hello-world/hello_world.c")]
for name, mutate, reason in fixtures:
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "ex"
        shutil.copytree(EX, d)
        mutate(d)
        rc, out = run_checker(d)
    ok = rc != 0 and reason in out
    record[name] = {"expected": f"non-zero exit with '{reason}'", "actual": f"exit {rc}",
                    "output": out, "passed": ok}
    print(f"fixture {name:17} -> exit {rc}, intended reason found: {reason in out}")
    if not ok:
        errors.append(f"fixture {name} did not fail for the intended reason")

# 3. tests: reference passes, stub unsolved
def run_tests(use_reference):
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "ex"
        shutil.copytree(EX, d)
        if use_reference:
            shutil.copy(EX / ex_c, d / sol_c)
            if sol_h and ex_h:
                shutil.copy(EX / ex_h, d / sol_h)
        for t in tests:
            p = d / t
            p.write_text(re.sub(r"^\s*TEST_IGNORE\(\);.*\n", "", p.read_text(), flags=re.M))
        r = subprocess.run(["make", "test"], cwd=d, capture_output=True, text=True)
    out = r.stdout + r.stderr
    m = SUMMARY.findall(out)
    total, fails, ign = map(int, m[-1]) if m else (0, 0, 0)
    return {"returncode": r.returncode, "tests": total, "failures": fails,
            "ignored": ign, "output_tail": out[-3000:]}

ref, stub = run_tests(True), run_tests(False)
record["reference_tests"], record["learner_stub"] = ref, stub
print(f"reference              -> executed {ref['tests']} cases, rc={ref['returncode']} fail={ref['failures']} ign={ref['ignored']}")
if ref["tests"] == 0:
    errors.append("reference: zero tests executed")
if ref["returncode"] or ref["failures"] or ref["ignored"]:
    errors.append("reference did not pass all enabled tests")
stub_solved = stub["returncode"] == 0 and stub["tests"] > 0 and stub["failures"] == 0
print(f"learner_stub unsolved  -> {not stub_solved}")
if stub_solved:
    errors.append("learner stub passes - it must stay unsolved")

# 4. doc names every declared path and the generated artifact
doc = DOC.read_text() if DOC.exists() else ""
missing = [f"{REL}/{p}" for ps in cfg.values() for p in ps if f"{REL}/{p}" not in doc]
if f"{REL}/.meta/tests.toml" not in doc:
    missing.append(f"{REL}/.meta/tests.toml")
if "Generated" not in doc:
    missing.append("'Generated' section")
record["doc"] = {"expected": "all declared paths named", "missing": missing}
print(f"doc names all paths    -> {not missing}")
if missing:
    errors.append(f"doc is missing: {missing}")

record["tools"] = {"cc": version(["cc", "--version"]), "make": version(["make", "--version"]),
                   "python": sys.version.split()[0]}
record["inputs"] = {"exercise": REL, "config_files": cfg}
record["errors"] = errors
(HERE / "results.json").write_text(json.dumps(record, indent=2))
if errors:
    print("FAIL:\n  " + "\n  ".join(errors))
    sys.exit(1)
print(f"OK: config valid, 3 fixtures rejected, reference passes {ref['tests']} cases, stub unsolved")
