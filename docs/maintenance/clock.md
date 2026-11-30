# Clock Reference Complexity Study (`normalize_clock`)

## Cost Analysis

- **Target function:** `normalize_clock` in `exercises/practice/clock/.meta/example.c`
- **Non-negative inputs (`hour >= 0`, `minute >= 0`):** Both `while` loops execute `0` times, so normalization performs a constant number of arithmetic/modulo operations (`O(1)` time, `O(1)` space).
- **Negative inputs (`hour < 0` or `minute < 0`):**
  - `while (*minute < 0)` executes `ceil(|*minute| / 60)` iterations, adding `60` to `*minute` and subtracting `1` from `*hour`.
  - `while (*hour < 0)` executes `ceil(|*hour'| / 24)` iterations, adding `24` to `*hour`.
  - Therefore, worst-case time complexity is `O(|*minute| / 60 + |*hour| / 24)` with `O(1)` auxiliary space.

## Supported Input Sizes & Measurements

To isolate algorithm work from compilation and process-startup overhead, `work/R48-T045/check.py` compiles a C harness with the exercise's flags (`-std=c99 -Wall -Wextra -pedantic -Werror`), asserts `strcmp(clock_create(0, -N).text, "00:00") == 0` before timing, and measures only the in-process `clock_create(0, -N)` call via `clock_gettime(CLOCK_MONOTONIC, ...)` across 5 repetitions per size:

| Negative Minute Offset (`N`) | `while (*minute < 0)` Iterations | `while (*hour < 0)` Iterations | Repetitions (ns) | Median (ns) |
| --- | --- | --- | --- | --- |
| `144,000` | `2,400` | `100` | `8000, 8000, 9000, 9000, 8000` | `8,000` |
| `1,440,000` | `24,000` | `1,000` | `83000, 84000, 83000, 84000, 84000` | `84,000` |
| `14,400,000` | `240,000` | `10,000` | `832000, 828000, 828000, 830000, 833000` | `830,000` |

Scaling is linear (`~10x` input offset yields `~10x` median execution time).

## Limit of the Conclusion

- Measurements were collected with unoptimized `-std=c99` (`-O0` default, matching `exercises/practice/clock/makefile`) using Apple clang `21.0.0`; optimizing compilers (`-O2`) may fold constant-step loops into division/remainder instructions, and `int` inputs are bounded by `INT_MIN` (`-2^31` on 32-bit `int`).
- No speedup is claimed or implemented; this study documents the existing reference behavior.

## Verification

Run `python3 work/R48-T045/check.py` to execute all 52 Unity tests against `.meta/example.c` and reproduce the 5-repetition scaling measurements in `work/R48-T045/evidence.json`.
