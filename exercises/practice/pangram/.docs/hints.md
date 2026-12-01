# Hints

## Contract walkthrough

### What the function receives and returns

`is_pangram` takes a `const char *`: a pointer to a read-only,
NUL-terminated string. You walk it until the `'\0'` byte and must not modify
it. It returns `bool` (from `<stdbool.h>`): `true` for a pangram, otherwise
`false`. There is no error code and nothing to free.

### The rule

A sentence is a pangram when **each of the 26 letters `a`–`z` appears at
least once, ignoring case**. Everything else follows from that one rule:

- **Case does not matter.** `A` and `a` count as the same letter, so an
  input whose only `a` is uppercase still counts it.
- **Order does not matter, and repeats do not matter.** You are building a
  set of letters seen, not checking a sequence.
- **Non-letters are ignored.** Digits, spaces, punctuation and underscores
  neither help nor hurt. A sentence can be full of them and still be a
  pangram, or contain lots of them and still miss a letter.
- **No letters means not a pangram.** The empty string has none of the 26.

### Decision table (generated from the actual tests)

Each row is one test case: the exact C input, the condition that decides it,
and the result the test asserts.

<!-- R48-T040 table start -->
| Test | C input | Deciding condition | Expected |
|------|---------|--------------------|----------|
| `test_null` | `NULL` | NULL pointer: there is no string to read | `false` |
| `test_empty_sentence` | `""` | empty string: no letters at all | `false` |
| `test_perfect_lower_case` | `"abcdefghijklmnopqrstuvwxyz"` | all 26 letters a–z present (ignoring case) | `true` |
| `test_only_lower_case` | `"the quick brown fox jumps over the lazy dog"` | all 26 letters a–z present (ignoring case) | `true` |
| `test_missing_the_letter_x` | `"a quick movement of the enemy will jeopardize five gunboats"` | missing: x | `false` |
| `test_missing_the_letter_h` | `"five boxing wizards jump quickly at it"` | missing: h | `false` |
| `test_with_underscores` | `"the_quick_brown_fox_jumps_over_the_lazy_dog"` | all 26 letters a–z present (ignoring case) | `true` |
| `test_with_numbers` | `"the 1 quick brown fox jumps over the 2 lazy dogs"` | all 26 letters a–z present (ignoring case) | `true` |
| `test_missing_letters_replaced_by_numbers` | `"7h3 qu1ck brown fox jumps ov3r 7h3 lazy dog"` | missing: e, i, t | `false` |
| `test_mixed_case_and_punctuation` | `"\"Five quacking Zephyrs jolt my wax bed.\""` | all 26 letters a–z present (ignoring case) | `true` |
| `test_a_m_and_a_m_are_26_different_characters_but_not_a_pangram` | `"abcdefghijklm ABCDEFGHIJKLM"` | missing: n, o, p, q, r, s, t, u, v, w, x, y, z | `false` |
<!-- R48-T040 table end -->

### What the exercise leaves unspecified

The tests only use plain ASCII text. Accented or other non-ASCII letters
(`é`, `ß`, …) are **not** part of the contract: no test says whether they
count, so do not add a rule for them. If you use `<ctype.h>` functions such
as `isalpha` or `tolower`, cast each character to `unsigned char` first, since
passing a negative `char` to them is undefined behaviour. Do not add any
ordering, error-reporting or input-normalising requirement that the tests
don't ask for.
