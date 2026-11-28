# Hints
## How to decide whether a phrase is an isogram
The function receives a C string (`phrase`), which ends with the null
character `'\0'`, and returns a `bool`: `true` if no letter is repeated,
or `false` if a letter appears more than once.
Compare letters without treating uppercase and lowercase as different:
| Input | Result | Why |
|---|---|---|
| `"isogram"` | `true` | Every letter appears once. |
| `"eleven"` | `false` | The letter `e` appears more than once. |
| `"Alphabet"` | `false` | The `A` and `a` represent the same letter. |
| `"thumbscrew-japingly"` | `true` | No letter is repeated; the hyphen is allowed. |
| `"six-year-old"` | `true` | The letters do not repeat, and multiple hyphens are allowed. |
For a C implementation, you can process the string one character at a time
until `'\0'`. Track which letters have already appeared. When you encounter
a letter, compare it without regard to case; if it has already appeared,
the phrase is not an isogram. Otherwise, record it and continue.
The exercise explicitly allows spaces and hyphens to appear multiple times.
The examples and tests also demonstrate that letter comparisons are
case-insensitive.
The exercise specification does not define behavior for every possible
input to the C function. For example, the separate `NULL` test checks a
C-specific defensive case; it is not a general rule about isograms.
Do not assume that behavior for other unspecified inputs is part of the
exercise requirements.
