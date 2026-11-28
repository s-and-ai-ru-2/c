# Isogram decision table
The expected results below are taken from the canonical exercise tests.
The specification defines an isogram as a phrase without repeated
letters and explicitly permits spaces and hyphens to appear multiple times.
The examples and tests establish case-insensitive letter comparison.
| Test case | Exact input | Expected result | Reason |
|---|---|---:|---|
| Empty string | `""` | `true` | No letters repeat; there are no letters. |
| Lowercase isogram | `"isogram"` | `true` | Each letter occurs once. |
| Duplicate character | `"eleven"` | `false` | `e` occurs more than once. |
| Duplicate near end of alphabet | `"zzyzx"` | `false` | `z` occurs more than once. |
| Long reported English isogram | `"subdermatoglyphic"` | `true` | Each letter occurs once. |
| Duplicate in mixed case | `"Alphabet"` | `false` | `A` and `a` are the same letter for this test. |
| Duplicate in mixed case, lowercase first | `"alphAbet"` | `false` | `a` and `A` are the same letter for this test. |
| Hyphenated isogram | `"thumbscrew-japingly"` | `true` | No letter repeats; the hyphen is permitted. |
| Duplicate after hyphen | `"thumbscrew-jappingly"` | `false` | A letter repeats across the hyphen. |
| Repeated hyphen | `"six-year-old"` | `true` | Repeated hyphens are permitted and no letter repeats. |
| Made-up name | `"Emily Jung Schwartzkopf"` | `true` | No letter repeats; spaces are permitted. |
| Duplicate in the middle | `"accentor"` | `false` | `c` occurs more than once. |
| Same first and last letter | `"angola"` | `false` | `a` occurs at both ends. |
| Two hyphens and duplicate letters | `"up-to-date"` | `false` | `t` occurs more than once; hyphens do not cancel letter repetition. |
## Specified behavior versus out-of-contract inputs
- The specification permits spaces and hyphens to appear multiple times.
- The examples and tests establish that letter matching is case-insensitive.
- The expected result is a Boolean value returned by the C function.
- The separate `test_null` case calls `is_isogram(NULL)` and expects `false`.
  This is a C API defensive test, not a rule stated by the isogram exercise.
- The specification does not establish general behavior for `NULL`, arbitrary
  punctuation, digits, non-ASCII text, or other inputs not covered by its
  stated rules and examples. Do not present reference implementation behavior
  for such inputs as a general exercise requirement.
