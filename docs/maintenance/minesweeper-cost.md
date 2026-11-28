# R48-T025 — Cost of `set_single_field` (minesweeper reference)

## Where the function lives

`exercises/practice/minesweeper/.meta/example.c`

```c
static void set_single_field(char **minefield, const size_t row,
                             const size_t col)
{
   if (minefield[row][col] == '*')
      return;

   const char c = minefield[row][col];
   minefield[row][col] = (c == ' ') ? '1' : c + 1;
}
```

It is a `static` helper. The only caller is `increment_neighbors`, which loops
over the up-to-3×3 block around a mine and calls `set_single_field` for every
cell in that block. `annotate` calls `increment_neighbors` once for every `'*'`
cell in the board.

## Input size in the exercise domain

The exercise input is a rectangular board of `rows` × `cols` characters
(`annotate(const char **minefield, const size_t rows)`). The natural size
parameter is therefore the board area `n = rows * cols`, with `M` = number of
mines (`0 ≤ M ≤ n`). This is a **fixed-shape rectangle**, not an unbounded
large-input domain, so per the task instructions we document the fixed bound
with an operation/branch table instead of inventing a large-input benchmark.

## Per-call cost of `set_single_field` (O(1))

| operation | count |
|---|---|
| load `minefield[row][col]` (guard) | 1 |
| compare `== '*'` | 1 |
| conditional branch (return if mine) | 1 |
| load `c = minefield[row][col]` | 1 |
| compare `c == ' '` | 1 |
| store `minefield[row][col]` | 1 |
| **total** | **6 primitive ops** |

Each call is constant work: a bounded number of loads, compares, one branch and
one store. No allocation, no loop, no recursion.

## Scaling of the whole `annotate` (algorithm work)

- `set_single_field` is invoked `Σ_{mines} |N(mine)|` times, where `|N(mine)|`
  is the size of the mine's neighbourhood (1–9 cells). So at most `9·M` calls.
- Each call is O(1) ⇒ total work `O(n + 9·M) = O(n) = O(rows·cols)`.
- The outer `annotate` also does one O(1) copy per cell (`strcpy` of each row),
  which is `O(n)` as well.

**Fixed bound:** for an `R×C` board the algorithm performs at most `9·M ≤ 9·R·C`
constant-time `set_single_field` calls plus `O(R·C)` copy work. There is no
super-linear behaviour to measure; the cost is linear in the board area.

## Algorithm work vs process-startup / compilation time

The check (`work/R48-T025/check.py`) reports both, kept separate:

- **Compilation** (`make tests.out`): ~95 ms — excluded from the algorithm
  statement; it is a one-off build cost, not part of `annotate`.
- **Test-binary wall time** (5 reps, median ~7.5 ms): dominated by process
  startup plus the fixed 12-case Unity suite. This is **not** a scaling
  measurement and no speedup is claimed from it.
- **Algorithm work**: the O(R·C) operation table above is the actual cost
  statement. Correctness is asserted (all 12 cases pass against the reference)
  before any timing is reported.

## Correctness gate

`check.py` copies the exercise (including dotfiles) to a temporary directory,
substitutes the reference for the learner solution **only in that copy**,
enables all intended cases, runs `make test`, and asserts:

- child return code == 0,
- executed cases == intended cases (12) and > 0 (no zero-test run),
- no `:FAIL` lines.

A broken reference yields a non-zero child exit (verified: rc=2), so the check
fails non-zero on a broken build. The learner stub (`minesweeper.c` containing
only `#include "minesweeper.h"`) remains unsolved and untouched.

## Evidence

- `work/R48-T025/check.py` — the check.
- `work/R48-T025/check-output.txt` — full run output (12/12 PASS).
- `work/R48-T025/tool-versions.txt` — gcc / make / python versions.