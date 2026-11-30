# Darts canonical case rationale

All 13 canonical cases are included in `exercises/practice/darts/.meta/tests.toml`; none is excluded. The three selected entries exercise the distance calculation and inclusive circle boundaries in `.meta/example.c`:

| UUID | Generated test | Input `(x, y)` | Expected | C behavior covered |
| --- | --- | --- | ---: | --- |
| `9033f731-0a3a-4d9c-b1c0-34a1c8362afb` | `test_missed_target` | `(-9, 9)` | 0 | `sqrt(x*x + y*y)` is greater than `OUTER_CIRCLE_RADIUS`, so no `<= 10` branch matches. |
| `4c9f6ff4-c489-45fd-be8a-1fcb08b4d0ba` | `test_on_the_outer_circle` | `(0, 10)` | 1 | Distance equals `OUTER_CIRCLE_RADIUS`; `<= 10` includes the edge and selects `OUTER_CIRCLE_SCORE`. |
| `14378687-ee58-4c9b-a323-b089d5274be8` | `test_on_the_middle_circle` | `(-5, 0)` | 5 | Distance equals `MIDDLE_CIRCLE_RADIUS`; after the inner check fails, `<= 5` includes the edge and selects `MIDDLE_CIRCLE_SCORE`. |

| Count | Before | After |
| --- | ---: | ---: |
| Included cases | 13 | 13 |
| Excluded cases | 0 | 0 |

The executable check is `python3 work/R48-T041/check.py`. It enables the generated tests only in a temporary copy, substitutes the maintained example there, and records the run details in `work/R48-T041/results.json`.
