import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

work = Path(__file__).resolve().parent
ex = work.parents[1] / "exercises/practice/binary-search-tree"
files = json.loads((ex / ".meta/config.json").read_text())["files"]

def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)

results = {"inputs": files, "versions": {}, "runs": {}}
for tool in (["cc", "--version"], ["make", "--version"], [sys.executable, "--version"]):
    results["versions"][Path(tool[0]).name] = run(tool).stdout.splitlines()[0]

ok = True
sources = {"reference": ex / files["example"][0], "alternative": work / "alternative.c"}
for name, source in sources.items():
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "exercise"
        shutil.copytree(ex, copy)
        target = next(f for f in files["solution"] if f.endswith(".c"))
        shutil.copy(source, copy / target)
        expected = 0
        for f in files["test"]:
            path = copy / f
            text = re.sub(r"TEST_IGNORE\(\);.*", "", path.read_text())
            expected += len(re.findall(r"\bRUN_TEST\(", text))
            path.write_text(text)
        p = run(["make", "test"], copy)
        output = p.stdout + p.stderr
        m = re.search(r"(\d+) Tests (\d+) Failures (\d+) Ignored", output)
        actual = [int(x) for x in m.groups()] if m else None
        passed = p.returncode == 0 and expected > 0 and actual == [expected, 0, 0]
        ok = ok and passed
        results["runs"][name] = {"expected": [expected, 0, 0], "actual": actual,
                                 "returncode": p.returncode, "passed": passed, "output": output}
        print(name, "executed:", actual[0] - actual[2] if actual else 0,
              "PASS" if passed else "FAIL")

(work / "results.json").write_text(json.dumps(results, indent=2))
sys.exit(0 if ok else 1)
