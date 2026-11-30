# Maintenance notes: kindergarten-garden

Path: `exercises/practice/kindergarten-garden/`

## File-role map

| Role | Path | Declared in `config.json`? |
|------|------|------------------------------|
| Learner stub (implementation) | `kindergarten_garden.c` | yes — `files.solution[0]` |
| Learner stub (header) | `kindergarten_garden.h` | yes — `files.solution[1]` |
| Learner-facing test suite | `test_kindergarten_garden.c` | yes — `files.test[0]` |
| Reference implementation | `.meta/example.c` | yes — `files.example[0]` |
| Reference header | `.meta/example.h` | yes — `files.example[1]` |
| Generated test metadata | `.meta/tests.toml` | **no** — found by fixed convention |
| Exercise instructions | `.docs/instructions.md` | no — found by fixed convention |
| Unity test framework | `test-framework/unity.{c,h}` and `unity_internals.h` | no — vendored alongside every exercise, not listed per-exercise |

### How the runner finds `tests.toml` and `example.c`

Only `kindergarten_garden.{c,h}`, `test_kindergarten_garden.c`, and
`.meta/example.{c,h}` are *declared* paths, under the `files.solution`,
`files.test`, and `files.example` keys of `.meta/config.json` respectively.
Everything else — `.meta/tests.toml`, `.docs/instructions.md`, and the
`test-framework/` directory — is **not** listed in `config.json` at all.
The track's tooling (e.g. `configlet sync`, and the local build in this
repository) locates these by a fixed, convention-based path relative to the
exercise directory:

- `.meta/tests.toml` always lives at `<exercise>/.meta/tests.toml`,
- the reference's companion header/source pair is always `.meta/example.*`
  alongside whatever `files.example` happens to declare,
- `test-framework/` is copied into every exercise directory the same way,
  not referenced by path in any per-exercise metadata.

In other words: `config.json`'s `files` object is the authoritative,
*parseable* source for the solution/test/reference triplet a checker should
verify; `tests.toml` and the test-framework files are located by directory
convention and are out of scope for that object.

## Validating this exercise's metadata

A path/configuration checker that parses the `files` object programmatically
(rather than guessing file roles from names) lives at
[`tools/course_checks/r48-t028.py`](../../tools/course_checks/r48-t028.py).
It resolves every declared path against the exercise directory, rejects any
path that escapes that directory (e.g. via `../`), and confirms the
resolved file exists on disk.

Reproduce the validation with:

```console
$ python3 tools/course_checks/r48-t028.py exercises/practice/kindergarten-garden
OK: exercises/practice/kindergarten-garden metadata is valid
```

The full automated check for this task (which also runs the reference
implementation against the exercise's enabled Unity test suite, and runs the
checker against three deliberately invalid fixtures to confirm it rejects
them for the right reason) is:

```console
$ python3 work/R48-T028/check.py
```
