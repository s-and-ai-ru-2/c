## Summary

- Add an approach-selection hint comparing the maintained two-pass, exact-size reference implementation with a single-pass growable-buffer alternative.
- Include an independent experimental implementation and a temporary-directory checker under `work/R48-T046/`.
- Record Unity output, tool versions, and sample expected-versus-actual results.

## Validation

Ran:

```sh
python3 work/R48-T046/check.py
```

Result: both the configured reference implementation and the independent alternative passed all 13 supplied Unity tests, with 0 failures and 0 ignored tests. The checker enables tests and swaps implementations only in temporary copies; learner solution files, exercise tests, and reference files remain unchanged.

## Review request

Please review the alternative approach and the explanation in `.docs/hints.md`, especially whether the comparison clearly explains the memory-management trade-off.
