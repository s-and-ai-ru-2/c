# Zebra Puzzle Reference Test Runner

## Purpose

Validate the zebra-puzzle reference solution without modifying learner files.

## Files

- `tools/course_checks/r48-t049.py`: isolated reference test runner.
- `work/R48-T049/check.py`: validation checker.
- `.meta/config.json`: source of solution, test, and example paths.

## Runner behavior

1. Read paths from the exercise configuration.
2. Copy the complete exercise into a temporary directory.
3. Substitute the reference solution and header in that copy.
4. Enable intended tests in the temporary copy.
5. Run `make clean` and `make test`.
6. Parse the Unity summary and reject zero executed tests.
7. Remove the temporary directory.

## Run the reference tests

From the repository root, run:

    python3 tools/course_checks/r48-t049.py

Expected result: two tests, zero failures, zero ignored.

## Run the validation checker

    python3 work/R48-T049/check.py

The checker tests a correct reference, an incorrect reference, and an empty test selection. It also verifies that learner-file hashes remain unchanged.

## Evidence

Evidence is stored in `work/R48-T049/`:

- `learner-before.sha256`
- `tool-versions.txt`
- `failing_reference.c`
- `evidence.json`

## Maintenance

When exercise paths change, update the configuration-driven path handling. Keep reference substitutions and test-selection changes inside the temporary copy. Do not overwrite learner files or commit temporary build outputs.

## Interruption validation

The validation checker also interrupts a runner after its temporary
exercise copy has been created. It verifies that the runner exits with
status 130, removes the temporary directory, and leaves learner-file
hashes unchanged.

The complete checker validates four scenarios:
1. Correct reference solution.
2. Incorrect reference solution.
3. Empty test selection.
4. Interrupted execution and temporary-directory cleanup.
