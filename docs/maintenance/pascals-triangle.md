# pascals-triangle — mutation hint & maintenance

Task: **R48-T023** (find a test that distinguishes a wrong implementation).

This page states the contract, gives a **small diagnostic input** (without
publishing the whole reference solution), and documents the deliberate mutant
used to prove the suite can catch a wrong implementation.

## The contract (what "correct" means)

`create_triangle(rows)` returns the first `rows` rows of Pascal's triangle as a
`rows × rows` `uint8_t` matrix (unused trailing cells are `0`):

- Row 0 is a single `1` (`triangle[0][0] == 1`).
- Every row starts and ends with `1` (the left/right edges).
- Every **interior** value is the sum of the two values above it:
  `triangle[i][j] == triangle[i-1][j-1] + triangle[i-1][j]`.
- `rows == 0` yields a 1×1 matrix of `0`.
- `free_triangle` releases the matrix.

## Small diagnostic input

A minimal input that exercises the interior rule (the edges alone are not
enough):

```
create_triangle(2)  ->  { {1, 0},
                          {1, 1} }
```

The single interior value is `triangle[1][1]`, which must be
`triangle[0][0] + triangle[0][1] = 1 + 0 = 1`. A wrong implementation that adds
the *same* neighbour twice (`triangle[0][1] + triangle[0][1]`) yields `0` here
and is rejected. (Two rows is the smallest rejecting input; one row has no
interior cell.)

## Documented mutant (deliberate, not a claim of a bug)

In a **temporary copy** of the reference, one output-construction term in
`create_triangle` is changed:

```
- triangle[i][j] = triangle[i - 1][j] + triangle[i - 1][j - 1];
+ triangle[i][j] = triangle[i - 1][j] + triangle[i - 1][j];
```

This is a real behavioural change (not formatting). The maintained reference
itself is **not** modified and is **not** asserted to be buggy.

| Variant  | Result against the suite |
| -------- | ------------------------ |
| original | 8/8 pass (rc 0)          |
| mutant   | fails `test_two_rows` (and larger cases); rc non-zero |

The **named rejecting case** is `test_two_rows`
(`a6e5a2a2-fc9a-4b47-9f4f-ed9ad9fbe4bd`, "two rows") — the smallest input the
specification allows that distinguishes the mutant.

> Note on the task wording: the brief names `free_triangle`, but a
> `free_triangle` change only leaks/double-frees (a crash or leak, not a named
> assertion failure). The deterministic, assertion-catching mutation is the
> `create_triangle` output construction above, which the steps explicitly allow
> ("change one condition, boundary or output construction").

## Reproduce / verify

```bash
python3 work/R48-T023/check.py
```

The check builds the original (asserts 8 pass, 0 fail, 0 ignored) and the
mutant (asserts it is rejected specifically by `test_two_rows`), reporting the
executed-case count and exiting non-zero on any failed expectation. Evidence is
written to `work/R48-T023/` (`original_build.log`, `mutant_build.log`,
`expected_vs_actual.json`, `inputs.json`, `versions.txt`).

## Inclusion counts (unchanged)

| State  | Total | Included | Excluded |
| ------ | ----- | -------- | -------- |
| Before | 8     | 8        | 0        |
| After  | 8     | 8        | 0        |

Only a `comment` key was added; no `include` value changed.