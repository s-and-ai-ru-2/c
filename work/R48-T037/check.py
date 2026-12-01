#!/usr/bin/env python3
"""R48-T037 check: tests pass on the reference, learner stub stays unsolved,
the construct really is in the reference, and the hint's micro-example
compiles and prints exactly the output the hint publishes."""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EX = ROOT / "exercises" / "practice" / "secret-handshake"
HINTS = EX / ".docs" / "hints.md"
SUMMARY = re.compile(r"(\d+) Tests (\d+) Failures (\d+) Ignored")

cfg = json.loads((EX / ".meta" / "config.json").read_text())["files"]
sol_c = next(f for f in cfg["solution"] if f.endswith(".c"))
sol_h = next((f for f in cfg["solution"] if f.endswith(".h")), None)
ex_c = next(f for f in cfg["example"] if f.endswith(".c"))
ex_h = next((f for f in cfg["example"] if f.endswith(".h")), None)
tests = cfg["test"]
errors = []

def version(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True).stdout.splitlines()[0]
    except Exception as e:
        return f"unavailable: {e}"

def run_tests(label, use_reference):
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "ex"
        shutil.copytree(EX, dst)
        if use_reference:
            shutil.copy(EX / ex_c, dst / sol_c)
            if sol_h and ex_h:
                shutil.copy(EX / ex_h, dst / sol_h)
        for t in tests:
            p = dst / t
            p.write_text(re.sub(r"^\s*TEST_IGNORE\(\);.*\n", "", p.read_text(), flags=re.M))
        r = subprocess.run(["make", "test"], cwd=dst, capture_output=True, text=True)
    out = r.stdout + r.stderr
    m = SUMMARY.findall(out)
    total, fails, ign = map(int, m[-1]) if m else (0, 0, 0)
    return {"label": label, "returncode": r.returncode, "tests": total,
            "failures": fails, "ignored": ign, "output_tail": out[-3000:]}

# 1. tests
ref = run_tests("reference", True)
stub = run_tests("learner_stub", False)
print(f"reference    executed {ref['tests']} cases -> rc={ref['returncode']} fail={ref['failures']} ign={ref['ignored']}")
if ref["tests"] == 0:
    errors.append("reference: zero tests executed")
if ref["returncode"] or ref["failures"] or ref["ignored"]:
    errors.append("reference did not pass all enabled tests")
stub_solved = stub["returncode"] == 0 and stub["tests"] > 0 and stub["failures"] == 0
print(f"learner_stub unsolved: {not stub_solved}")
if stub_solved:
    errors.append("learner stub passes - it must stay unsolved")

# 2. construct really present: callee allocates, caller frees
ref_src = (EX / ex_c).read_text()
test_src = "".join((EX / t).read_text() for t in tests)
construct = {"reference_allocates": bool(re.search(r"\b(malloc|calloc|realloc)\s*\(", ref_src)),
             "tests_free_result": "free(" in test_src}
print(f"construct check: {construct}")
for k, v in construct.items():
    if not v:
        errors.append(f"construct check failed: {k}")

# 3. micro-example from hints.md
hints = HINTS.read_text()
code = re.search(r"```c\n(.*?)```", hints, re.S)
expected = re.search(r"```text\n(.*?)```", hints, re.S)
micro = {"expected": None, "actual": None}
if not code or not expected:
    errors.append("hints.md is missing the ```c example or the ```text expected output")
else:
    micro["expected"] = expected.group(1)
    with tempfile.TemporaryDirectory() as tmp:
        src, exe = Path(tmp) / "micro.c", Path(tmp) / "micro"
        src.write_text(code.group(1))
        c = subprocess.run(["cc", "-std=c99", "-Wall", "-Werror", "-o", str(exe), str(src)],
                           capture_output=True, text=True)
        if c.returncode:
            errors.append("micro-example does not compile: " + c.stderr[-500:])
        else:
            r = subprocess.run([str(exe)], capture_output=True, text=True)
            micro["actual"], micro["returncode"] = r.stdout, r.returncode
            if r.returncode:
                errors.append(f"micro-example exited {r.returncode}")
            for line in expected.group(1).splitlines():
                print(f"micro expected: {line!r}  present in actual: {line in r.stdout.splitlines()}")
            if r.stdout != expected.group(1):
                errors.append("micro-example output differs from the hint")

results = {"tools": {"cc": version(["cc", "--version"]), "make": version(["make", "--version"]),
                     "python": sys.version.split()[0]},
           "inputs": {"exercise": str(EX.relative_to(ROOT)), "config": cfg},
           "runs": [ref, stub], "construct": construct, "micro_example": micro, "errors": errors}
(HERE / "results.json").write_text(json.dumps(results, indent=2))
if errors:
    print("FAIL:\n  " + "\n  ".join(errors))
    sys.exit(1)
print(f"OK: reference passes {ref['tests']} cases; stub unsolved; micro-example matches hint")
