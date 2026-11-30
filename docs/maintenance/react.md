# Maintenance notes: react

Path: `exercises/practice/react/`

## Isolated test runner

[`tools/course_checks/r48-t029.py`](../../tools/course_checks/r48-t029.py)
runs the react Unity test suite against a chosen implementation inside a
throwaway temporary copy of the exercise, resolving the solution, test, and
example paths from `.meta/config.json`. It never writes to the real
exercise directory — in particular, it never touches the unsolved learner
stub `react.c` / `react.h` — because every build happens in its own
`tempfile.TemporaryDirectory()`, which is removed automatically even if the
build or run fails or times out.

### Command

```console
$ python3 tools/course_checks/r48-t029.py
<N> Tests 0 Failures 0 Ignored (child exit 0)
```

This builds the `.meta/example.c` reference with every `TEST_IGNORE()` line
removed (so the full enabled suite runs) and exits non-zero if the child
process fails, if any test fails, or if zero tests actually ran.

### As a library

Because the module's filename contains a hyphen, load it with
`importlib` rather than a normal `import` statement:

```python
import importlib.util
spec = importlib.util.spec_from_file_location("r48_t029", "tools/course_checks/r48-t029.py")
r48_t029 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r48_t029)

result = r48_t029.run_isolated()                     # reference, full suite
result = r48_t029.run_isolated(impl_source=some_path) # a different .c file
result = r48_t029.run_isolated(empty_selection=True)  # simulate zero tests
```

`run_isolated()` raises `RuntimeError` if the real exercise's learner-stub
files change hash across the call, as an extra guard beyond what the
calling checker verifies itself.

### Tool requirements

Same as every other exercise in this track: a C compiler (`cc`/`gcc`/
`clang`), GNU Make, Python 3, and the Unity test framework vendored under
`test-framework/` in each exercise directory.

### Automated check

The full check for this task (which runs three scenarios — a passing
reference, a deliberately failing implementation, and an empty test
selection — and hashes the learner stub files before and after every run)
is:

```console
$ python3 work/R48-T029/check.py
```
