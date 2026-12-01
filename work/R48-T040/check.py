#!/usr/bin/env python3
"""R48-T040 check: all enabled tests pass on the reference, the learner stub
stays unsolved, the hints decision table exactly matches the inputs and
expected results parsed from the real test file, and every expected result
follows from the spec rule (all 26 ASCII letters, case-insensitive).
Run with --write-table to (re)generate the table inside hints.md."""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from string import ascii_lowercase

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EX = ROOT / "exercises" / "practice" / "pangram"
HINTS = EX / ".docs" / "hints.md"
START, END = "<!-- R48-T040 table start -->", "<!-- R48-T040 table end -->"
SUMMARY = re.compile(r"(\d+) Tests (\d+) Failures (\d+) Ignored")
LIT = re.compile(r'"((?:[^"\\]|\\.)*)"')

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

def c_value(arg, block):
    arg = arg.strip()
    if arg == "NULL":
        return None, "NULL"
    if arg.startswith('"'):
        raw = "".join(LIT.findall(arg))
        return raw.encode("latin-1", "backslashreplace").decode("unicode_escape"), f'"{raw}"'
    m = re.search(rf"\b{re.escape(arg)}\s*(?:\[\s*\])?\s*=\s*(.*?);", block, re.S)
    if not m:
        raise ValueError(f"cannot resolve test input {arg!r}")
    return c_value(m.group(1), block)

def parse_cases():
    src = "".join((EX / t).read_text() for t in tests)
    out = []
    for block in re.split(r"(?=\bstatic\s+void\s+test_)", src):
        m = re.match(r"static\s+void\s+(test_\w+)\s*\(\s*void\s*\)", block)
        if not m:
            continue
        a = re.search(r"TEST_ASSERT_(TRUE|FALSE)\s*\(\s*is_pangram\s*\((.*?)\)\s*\)\s*;", block, re.S)
        if not a:
            errors.append(f"{m.group(1)}: could not find a TEST_ASSERT_TRUE/FALSE(is_pangram(...))")
            continue
        value, shown = c_value(a.group(2), block)
        out.append({"test": m.group(1), "input": shown, "value": value,
                    "expected": a.group(1) == "TRUE"})
    return out

def condition(v):
    if v is None:
        return "NULL pointer: there is no string to read"
    if v == "":
        return "empty string: no letters at all"
    seen = {c.lower() for c in v if c.isascii() and c.isalpha()}
    missing = [c for c in ascii_lowercase if c not in seen]
    return "all 26 letters a–z present (ignoring case)" if not missing else "missing: " + ", ".join(missing)

def spec_model(v):
    if v is None:
        return False
    seen = {c.lower() for c in v if c.isascii() and c.isalpha()}
    return set(ascii_lowercase) <= seen

def table(cases):
    lines = ["| Test | C input | Deciding condition | Expected |",
             "|------|---------|--------------------|----------|"]
    for c in cases:
        shown = c["input"].replace("|", "\\|")
        tick = "``" if "`" in shown else "`"
        lines.append(f"| `{c['test']}` | {tick}{shown}{tick} | {condition(c['value'])} | "
                     f"`{'true' if c['expected'] else 'false'}` |")
    return "\n".join(lines)

cases = parse_cases()
hints = HINTS.read_text()
if START not in hints or END not in hints:
    print("hints.md is missing the table markers")
    sys.exit(1)
wanted = f"{START}\n{table(cases)}\n{END}"
current = hints[hints.index(START): hints.index(END) + len(END)]

if "--write-table" in sys.argv:
    HINTS.write_text(hints.replace(current, wanted))
    print(f"wrote decision table with {len(cases)} rows")
    sys.exit(0)

# 1. table matches the real tests exactly
table_ok = current == wanted
print(f"decision table matches test file ({len(cases)} rows): {table_ok}")
if not table_ok:
    errors.append("decision table in hints.md does not match the test file; run with --write-table")

# 2. every expected result follows from the spec rule
for c in cases:
    c["spec_model"] = spec_model(c["value"])
    c["agrees_with_spec"] = c["spec_model"] == c["expected"]
    if not c["agrees_with_spec"]:
        errors.append(f"{c['test']}: test expects {c['expected']} but the spec rule gives {c['spec_model']}")
print(f"all expected results follow from the spec rule: {all(c['agrees_with_spec'] for c in cases)}")

# 3. tests on reference, and stub unsolved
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
print(f"reference executed {ref['tests']} cases -> rc={ref['returncode']} fail={ref['failures']} ign={ref['ignored']}")
if ref["tests"] == 0:
    errors.append("reference: zero tests executed")
if ref["returncode"] or ref["failures"] or ref["ignored"]:
    errors.append("reference did not pass all enabled tests")
if ref["tests"] != len(cases):
    errors.append(f"parsed {len(cases)} cases but Unity ran {ref['tests']}")
stub_solved = stub["returncode"] == 0 and stub["tests"] > 0 and stub["failures"] == 0
print(f"learner_stub unsolved: {not stub_solved}")
if stub_solved:
    errors.append("learner stub passes - it must stay unsolved")

for c in cases:
    c.pop("value", None)
result = {"tools": {"cc": version(["cc", "--version"]), "make": version(["make", "--version"]),
                    "python": sys.version.split()[0]},
          "inputs": {"exercise": str(EX.relative_to(ROOT)), "config_files": cfg},
          "cases": cases, "reference": ref, "learner_stub": stub, "errors": errors}
(HERE / "results.json").write_text(json.dumps(result, indent=2))
if errors:
    print("FAIL:\n  " + "\n  ".join(errors))
    sys.exit(1)
print(f"OK: table matches all {len(cases)} cases; reference passes; stub unsolved")
