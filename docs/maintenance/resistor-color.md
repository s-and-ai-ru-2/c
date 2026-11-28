# resistor-color — canonical case maintenance

Task: **R48-T021** (canonical-case rationale).

This note maps each canonical case in
`exercises/practice/resistor-color/.meta/tests.toml` to the C test that covers
it and the C operation that gives the case its meaning. It exists so the
rationale added in the `comment` keys can be reviewed without re-deriving the
behaviour from scratch.

## Reference behaviour

The maintained reference is `.meta/example.c` / `.meta/example.h`:

- `resistor_band_t` is an `enum` whose members are declared in band order
  (`BLACK = 0 … WHITE = 9`), so each enumerator's ordinal equals its colour
  value.
- `color_code(resistor_band_t color)` returns `(uint16_t)color` — the identity
  mapping from the enum ordinal to the numeric band value.
- `colors()` returns a pointer to the `static const resistor_band_t
  band_colors[]` array, ordered `BLACK … WHITE`.

The learner stub (`resistor_color.c` / `resistor_color.h`) is intentionally
empty and is **not** modified by this task.

## Case mapping

| UUID                                   | Description | Test (in `test_resistor_color.c`) | C operation exercised                                                        | Rationale |
| -------------------------------------- | ----------- | --------------------------------- | ---------------------------------------------------------------------------- | --------- |
| `49eb31c5-10a8-4180-9f7f-fea632ab87ef` | Black       | `test_black`                      | `color_code(BLACK) == 0`; `BLACK` is ordinal 0, cast to `uint16_t`           | Zero / base of the identity mapping. |
| `0a4df94b-92da-4579-a907-65040ce0b3fc` | White       | `test_white`                      | `color_code(WHITE) == 9`; `WHITE` is ordinal 9, cast to `uint16_t`           | Upper bound of the ten-band range. |
| `5f81608d-f36f-4190-8084-f45116b6f380` | Orange      | `test_orange`                     | `color_code(ORANGE) == 3`; `ORANGE` is ordinal 3, cast to `uint16_t`         | Mid-range value, distinct from base/upper bound. |
| `581d68fa-f968-4be2-9f9d-880f2fb73cf7` | Colors      | `test_colors`                     | `colors()` returns `band_colors[]` ordered `BLACK … WHITE`                     | Full ordered enumeration of the band array. |

## Exclusions

There are **0 exclusions**. No canonical case is excluded, so there is no
"unsupported behaviour" or "replacement case" to distinguish here — every case
is included and every included case has a passing generated test against the
reference (see `work/R48-T021/`).

## Inclusion counts

| State  | Included | Excluded |
| ------ | -------- | -------- |
| Before | 4        | 0        |
| After  | 4        | 0        |

Only `comment` keys were added; inclusion is unchanged.

## How to re-run the check

```
python3 work/R48-T021/check.py
```

The check copies the exercise (dotfiles included) to a temporary directory,
substitutes the reference for the learner stub *in the copy only*, enables every
intended case, runs `make test` with the supplied makefile and Unity, and exits
non-zero on a non-zero child exit, a zero-test run, or any assertion failure.
Evidence (inputs, expected-vs-actual, build log, tool versions) is written to
`work/R48-T021/`.