# R48-T047 — nucleotide-count C hint

This task adds a C-specific hint explaining the reference implementation's use of `strlen`, the terminating null character, the difference between string length and array size, and the caller's responsibility to free the allocated result returned by `count`.

## Validation

Run from the repository root:

```sh
python3 work/R48-T047/check.py
```

The checker copies the full exercise directory (including dotfiles) to a temporary directory, substitutes the configured reference implementation only in that copy, enables the currently ignored Unity cases in that copy, and invokes the exercise's own `make test`. It also compiles and runs the standalone `strlen` example and asserts its exact output. The learner solution files in the working tree are not modified.

Recorded inputs, expected and actual results, and tool versions are in `evidence.json`; raw test output and the micro-example source/output are stored alongside it.
