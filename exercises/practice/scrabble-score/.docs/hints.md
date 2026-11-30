# Hints

## General

- Scoring is a sum: look up each letter's value and add it to a running
  total.
- The exercise's own letter-value table (A, E, I, O, U, L, N, R, S, T = 1;
  D, G = 2; B, C, M, P = 3; F, H, V, W, Y = 4; K = 5; J, X = 8; Q, Z = 10)
  is the only thing that determines a letter's value — nothing else about
  the word (its length, position, or case) changes what a single letter is
  worth.

## Decision table

Every row below is one of this exercise's own enabled test cases
(`exercises/practice/scrabble-score/test_scrabble_score.c`), so each
expected score follows directly from the letter-value table above, not
from any extra rule invented for this hint.

| Input | Condition | Required score | Why |
|---|---|---|---|
| `"a"` | single lowercase letter, 1-point tier | 1 | A is worth 1 |
| `"A"` | single **uppercase** letter, same letter as above | 1 | case does not change a letter's value — A and a are worth the same |
| `"f"` | single letter, 4-point tier | 4 | F is worth 4 |
| `"at"` | two 1-point letters | 2 | 1 (A) + 1 (T) |
| `"zoo"` | one 10-point letter, two 1-point letters | 12 | 10 (Z) + 1 (O) + 1 (O) |
| `"street"` | six letters, all 1-point | 6 | S+T+R+E+E+T = 1+1+1+1+1+1 |
| `"quirky"` | mix of tiers including the 5- and 4-point letters | 22 | Q(10)+U(1)+I(1)+R(1)+K(5)+Y(4) |
| `"OxyphenButazone"` | 15 letters, **mixed case** | 41 | case is ignored throughout; summing every letter's value (case-insensitively) gives 41 |
| `"pinata"` | 6 letters, no letter above the 3-point tier | 8 | P(3)+I(1)+N(1)+A(1)+T(1)+A(1) |
| `""` | empty word | 0 | no letters to sum — the sum of nothing is 0 |
| `"abcdefghijklmnopqrstuvwxyz"` | every letter of the alphabet exactly once | 87 | the sum of all 26 letter values in the table above |

## What the exercise leaves unspecified

The instructions and every enabled test case only ever pass letters
(optionally mixed-case) or the empty string. **Scoring a word that contains
anything else — digits, punctuation, or whitespace — is outside this
exercise's contract.** The specification gives no value for a non-letter
character, so no particular return value (zero, an error, or anything
else) is required or guaranteed for such input; don't add a special rule
for it that the instructions don't ask for.
