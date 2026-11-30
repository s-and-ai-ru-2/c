# Clock Reference Complexity Study (`normalize_clock`)

## Cost Analysis

- **Target function:** `normalize_clock` in `exercises/practice/clock/.meta/example.c`
- **Non-negative inputs (`hour >= 0`, `minute >= 0`):** Both `while` loops execute `0` times, so normalization performs a constant number of arithmetic/modulo operations (`O(1)` time, `O(1)` space).
- **Negative inputs (`hour < 0` or `minute < 0`):**
  - `while (*minute < 0)` executes `ceil(|*minute| / 60)` iterations, adding `60` to `*minute` and subtracting `1` from `*hour`.
  - `while (*hour < 0)` executes `ceil(|*hour'| / 24)` iterations, adding `24` to `*hour`.
  - Therefore, worst-case time complexity is `O(|*minute| / 60 + |*hour| / 24)` with `O(1)` auxiliary space.

## Supported Input Sizes & Measurements

To isolate algorithm work from compilation and process-startup overhead, `work/R48-T045/check.py` compiles a C harness with the exercise's flags (`-std=c99 -Wall -Wextra -pedantic -Werror`), validates `clock_create(0, -N)` before timing, warms each code path, and measures batches of 10 in-process calls via `clock_gettime(CLOCK_MONOTONIC, ...)`. It collects 9 samples per size and records the samples, medians, tools, and run status in `work/R48-T045/evidence.json`.

The benchmark uses negative minute offsets of `144,000`, `1,440,000`, and `14,400,000`, which exercise 2,400 / 24,000 / 240,000 minute-loop iterations and 100 / 1,000 / 10,000 hour-loop iterations. Since wall-clock timings vary across runs and machines, the check requires only that each 10x input increase produces at least a 2x median-time increase; it does not treat a small ordering difference caused by timing noise as a failure. The evidence file is refreshed at the start of every run and records `running`, `passed`, or `failed`, so an old pass is never left looking like the result of a failed rerun.

## Limit of the Conclusion

- Measurements use unoptimized `-std=c99` (the compiler default, matching `exercises/practice/clock/makefile`). Optimizing compilers (`-O2`) may fold constant-step loops into division/remainder instructions, and `int` inputs are bounded by the platform's `INT_MIN` and `INT_MAX`.
- No speedup is claimed or implemented; this study documents the existing reference behavior.

## Verification

Run `python3 work/R48-T045/check.py` to execute all Unity tests against `.meta/example.c` and collect a fresh set of scaling measurements in `work/R48-T045/evidence.json`. The recorded timing values are machine- and run-specific; consult that evidence file for the latest result.
