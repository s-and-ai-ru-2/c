# largest-series-product: maintained files

This page maps every file the track declares for
`exercises/practice/largest-series-product` and explains how the tooling finds
them. The table is produced from `.meta/config.json` by the checker below, so it
always matches the real metadata.

## File-role map (from `.meta/config.json` → `files`)

| Role | Path | Purpose |
|------|------|---------|
| `solution` | `exercises/practice/largest-series-product/largest_series_product.c` | Learner stub: the files the student edits and submits |
| `solution` | `exercises/practice/largest-series-product/largest_series_product.h` | Learner stub: the files the student edits and submits |
| `test` | `exercises/practice/largest-series-product/test_largest_series_product.c` | Unity test file, compiled together with the solution |
| `example` | `exercises/practice/largest-series-product/.meta/example.c` | Maintained reference solution, swapped in for the stub by CI |
| `example` | `exercises/practice/largest-series-product/.meta/example.h` | Maintained reference solution, swapped in for the stub by CI |

Other maintained files that are **not** listed in `files`:

| Path | Purpose |
|------|---------|
| `exercises/practice/largest-series-product/.meta/tests.toml` | Canonical test-case list (UUID, description, `include`) |
| `exercises/practice/largest-series-product/.docs/instructions.md` | Problem statement shown to the learner |
| `exercises/practice/largest-series-product/makefile` | Builds the tests with Unity (`make test`) |
| `exercises/practice/largest-series-product/test-framework/` | Vendored Unity test framework |

## How the tooling finds the files

- All paths in `files` are **relative to the exercise directory**. Nothing
  searches for filenames; tools read `files.solution`, `files.test` and
  `files.example` directly.
- **Learner / test runner:** the files in `solution` and `test` are copied
  next to the `makefile`, and `make test` compiles the test file, the solution
  and `test-framework/unity.c` into one test binary.
- **CI:** to prove the exercise is solvable, CI copies the `example` files over
  the `solution` files in a scratch copy and runs `make test` there, with every
  `TEST_IGNORE();` removed.
- **`.meta/tests.toml`** lives at a fixed location; `configlet sync` finds it by
  convention, not through `config.json`.

## Generated vs hand-maintained

| Artifact | Kind | How to change it |
|----------|------|------------------|
| `.meta/tests.toml` | **Generated** by `configlet sync` from problem-specifications. Its header says regeneration recreates every `description` and `reimplements` pair and preserves other keys. | Run `configlet sync`; only edit `include`/`comment` by hand |
| Test file (`test` above) | Hand-maintained to match the included cases in `tests.toml` | Edit, keeping case names in step with `tests.toml` |
| `example` files | Hand-maintained reference | Edit; must pass every test |
| `solution` files | Hand-maintained learner stub | Keep **unsolved** |
| `tests.out`, `*.o` | **Build output** from `make` | Never commit |

## Validate

```sh
python3 tools/course_checks/r48-t038.py exercises/practice/largest-series-product
```

It prints `OK <role>: <path>` for each declared file and exits `0`. Any problem
is printed with a reason code (`MISSING`, `OUTSIDE`, `EMPTY`, `TYPE`, `CONFIG`)
and the command exits `1`.
