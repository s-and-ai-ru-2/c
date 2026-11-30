# Hints

## General

- The Hamming distance is only defined when both strands have the same
  length, so check the lengths before comparing characters.

## C-specific: strings don't carry their own length

C has no string type that stores its length alongside its characters. A
`char *` is just the address of the first byte; code that needs to know how
many characters follow has to find the terminator itself, using functions
like `strlen()`, which scan forward until they hit a `'\0'` byte.

That matters here because `compute()` never receives an explicit length for
either strand — only two `const char *` arguments. It can only compare their
lengths by calling `strlen()` on each one and comparing the results:

```c
if (strlen(lhs) == strlen(rhs)) { /* ... */ }
```

`strlen()` reports the distance to the first `'\0'` byte, **not** the size
of the array the pointer came from. The array can be bigger than the string
it holds — the extra bytes are simply ignored.

See the C standard library reference for [`strlen`](https://en.cppreference.com/w/c/string/byte/strlen).

### The pitfall

Because `strlen()` stops at the *first* `'\0'`, a buffer that contains a
`'\0'` byte before its intended end reports a shorter length than you might
expect, silently ignoring every character after that point:

```c
char terminated[6]    = "ATCG";                       // strlen == 4
char embedded_null[6]  = { 'A', 'T', '\0', 'C', 'G', '\0' }; // strlen == 2
```

Both arrays are declared with the same size (6 bytes), but `strlen()`
reports `4` for the first and `2` for the second — the `'C'` and `'G'` in
`embedded_null` exist in memory, yet `compute()` (and anything else that
relies on `strlen()`) can never see them, because the scan stops at the
earlier `'\0'`. If a strand were ever built by concatenating fragments and
one fragment ended up with a stray `'\0'` in the middle, `compute()` would
report a shorter length for that strand — and possibly accept it as equal
in length to a strand it should have rejected — without raising any error.
