/*
 * Decision-table harness for R48-T030 (scrabble-score hints).
 *
 * Prints `score()` for each command-line argument, one per line, so the
 * checker can confirm the reference implementation produces the exact
 * values claimed in the decision table published in hints.md -- without
 * duplicating score()'s own logic in Python.
 */
#include <stdio.h>
#include "scrabble_score.h"

int main(int argc, char **argv)
{
   for (int i = 1; i < argc; ++i) {
      printf("%s=%u\n", argv[i], score(argv[i]));
   }
   return 0;
}
