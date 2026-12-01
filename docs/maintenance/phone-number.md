# phone-number: isolated test runner

Runs the maintained reference for `exercises/practice/phone-number` against
every test case without touching the learner files.

## Command

```sh
python3 tools/course_checks/r48-t039.py
```

Options:

| Option | Meaning |
|--------|---------|
| `--exercise DIR` | Exercise directory (default: `exercises/practice/phone-number`) |
| `--reference FILE` | Test this C file instead of the configured example |
| `--test-file FILE` | Use this test file instead of the configured one |

## What it does

1. Reads `files.solution`, `files.test` and `files.example` from
   `exercises/practice/phone-number/.meta/config.json`.
2. Copies the whole exercise, including dotfiles, into a new temporary directory.
3. In that copy only, replaces the learner stub with the reference and removes
   every `TEST_IGNORE();` so all cases run.
4. Runs `make test` with the exercise's own `makefile` and vendored Unity.
5. Parses Unity's `N Tests F Failures I Ignored` line and deletes the temporary
   directory, even on failure or interruption.

The learner files `phone_number.c`, `phone_number.h` and the test file are
never written to.

## Exit status

| Code | Meaning |
|------|---------|
| `0` | All cases ran and passed (at least one case) |
| `1` | A test failed, a case was still ignored, or the build failed |
| `2` | Zero test cases were executed |
| `130` | Interrupted (Ctrl+C or SIGTERM); temporary files are still removed |

## Requirements

- A C99 compiler available as `cc` (GCC or Clang)
- GNU make
- Python 3.9 or newer
- The Unity framework vendored in the exercise's `test-framework/` directory

No network access or extra packages are needed.
