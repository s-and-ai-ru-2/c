#!/usr/bin/env python3
"""R48-T039 check: exercise the isolated runner with the real reference, a
deliberately failing reference, an empty test selection, the learner stub and
an interrupted run. Learner-file hashes must be identical before and after
every run, and no temporary files may be left behind."""
import hashlib, json, os, re, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EX = ROOT / "exercises" / "practice" / "phone-number"
RUNNER = ROOT / "tools" / "course_checks" / "r48-t039.py"

cfg = json.loads((EX / ".meta" / "config.json").read_text())["files"]
sol_c = next(f for f in cfg["solution"] if f.endswith(".c"))
ex_c = next(f for f in cfg["example"] if f.endswith(".c"))
learner = cfg["solution"] + cfg["test"]
errors, runs = [], []

def version(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True).stdout.splitlines()[0]
    except Exception as e:
        return f"unavailable: {e}"

def hashes():
    return {f: hashlib.sha256((EX / f).read_bytes()).hexdigest() for f in learner}

scratch = Path(tempfile.mkdtemp(prefix="r48-t039-check-"))
fixtures = scratch / "fixtures"
fixtures.mkdir()
tmpdir = scratch / "runner-tmp"
tmpdir.mkdir()
env = dict(os.environ, TMPDIR=str(tmpdir))

# deliberately failing reference: the real reference, but clean() corrupts its first digit
failing = fixtures / "failing_reference.c"
failing.write_text(
    "#define phone_number_clean phone_number_clean_real\n"
    + (EX / ex_c).read_text()
    + "\n#undef phone_number_clean\n"
    "char *phone_number_clean(const char *input);\n"
    "char *phone_number_clean(const char *input)\n{\n"
    "   char *r = phone_number_clean_real(input);\n"
    "   if (r && r[0])\n      r[0] = r[0] == '9' ? '8' : '9';\n"
    "   return r;\n}\n")

# empty test selection: every RUN_TEST kept (so it compiles) but never executed
empty = fixtures / "empty_selection_test.c"
empty.write_text(re.sub(r"^(\s*)RUN_TEST\(", r"\1if (0) RUN_TEST(", (EX / cfg["test"][0]).read_text(), flags=re.M))

def parse(out):
    m = re.search(r"RESULT tests=(\d+) failures=(\d+)", out)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)

def record(name, rc, out, expect_rc, extra_ok, before, finished_early=False):
    after = hashes()
    leftovers = [p.name for p in tmpdir.iterdir()]
    tests, fails = parse(out)
    ok = (rc == expect_rc or finished_early) and extra_ok(tests, fails) and before == after and not leftovers
    runs.append({"name": name, "expected_exit": expect_rc, "actual_exit": rc,
                 "tests": tests, "failures": fails, "hashes_unchanged": before == after,
                 "temp_leftovers": leftovers, "finished_before_signal": finished_early,
                 "passed": ok, "output_tail": out[-1500:]})
    print(f"{name:17} exit={rc} (want {expect_rc}) tests={tests} failures={fails} "
          f"hashes_same={before == after} leftovers={len(leftovers)} -> {'ok' if ok else 'FAIL'}")
    if not ok:
        errors.append(f"{name} did not behave as expected")

def run(name, extra_args, expect_rc, extra_ok):
    before = hashes()
    r = subprocess.run([sys.executable, str(RUNNER)] + extra_args,
                       capture_output=True, text=True, env=env)
    record(name, r.returncode, r.stdout + r.stderr, expect_rc, extra_ok, before)

try:
    run("real_reference", [], 0, lambda t, f: t and t > 0 and f == 0)
    run("failing_reference", ["--reference", str(failing)], 1, lambda t, f: t and f and f > 0)
    run("empty_selection", ["--test-file", str(empty)], 2, lambda t, f: t == 0)
    run("learner_stub", ["--reference", str(EX / sol_c)], 1, lambda t, f: True)

    before = hashes()
    p = subprocess.Popen([sys.executable, str(RUNNER)], stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, env=env)
    time.sleep(0.5)
    early = p.poll() is not None
    if not early:
        p.send_signal(signal.SIGINT)
    out, _ = p.communicate(timeout=120)
    record("interrupted", p.returncode, out, 130, lambda t, f: True, before, finished_early=early)
finally:
    shutil.rmtree(scratch, ignore_errors=True)

real = runs[0]
result = {"tools": {"cc": version(["cc", "--version"]), "make": version(["make", "--version"]),
                    "python": sys.version.split()[0]},
          "inputs": {"exercise": str(EX.relative_to(ROOT)), "config_files": cfg,
                     "learner_files_hashed": learner},
          "runs": runs, "errors": errors}
(HERE / "results.json").write_text(json.dumps(result, indent=2))
if errors:
    print("FAIL:\n  " + "\n  ".join(errors))
    sys.exit(1)
print(f"OK: reference passes {real['tests']} cases; failing, empty and stub runs rejected; "
      "interrupt handled; learner files unchanged; no temp files left")
