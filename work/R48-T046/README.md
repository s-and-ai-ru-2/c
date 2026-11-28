# R48-T046: run-length-encoding implementation comparison

This work compares the track's maintained reference implementation with an independent, single-pass implementation that uses a growable output buffer.

## Files

- `alternative.c` — independent implementation of `encode` and `decode`; it is an experiment and is not copied into the learner exercise solution.
- `check.py` — creates temporary copies of the exercise, enables the supplied ignored tests only in those copies, substitutes the configured reference or alternative source, and runs the exercise's own `make test` target.
- `evidence.json` — Unity test totals, tool versions, and sample inputs with expected and actual outputs for both implementations.
- `test-output.txt` — captured Unity output for both implementations.

## Run

From the root of the C track repository:

```sh
python3 work/R48-T046/check.py
```

The script reads the exercise file paths from `.meta/config.json`. It does not modify the learner solution, exercise tests, or reference implementation. All test enabling and implementation substitution happen inside a temporary directory.

## Result

Both implementations pass all 13 supplied tests with zero failures and zero ignored tests. The reference uses a two-pass exact-size allocation strategy; the alternative appends to a dynamically resized buffer as it scans each run.
