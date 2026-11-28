# Inclusion/exclusion counts for armstrong-numbers (task R48-T022)
#
# This task documents and verifies the generation route; it does NOT change any
# include value. Counts are identical before and after.
#
# Source: exercises/practice/armstrong-numbers/.meta/tests.toml (11 canonical
# cases from problem-specifications canonical-data.json).
#
# Included (9): c1ed103c, 579e8f03, 2d6db9dc, 509c087f, 7154547d, 6bac5b7b,
#               eed4b331, f971ced7, 7ee45d52
# Excluded (2): 5ee2fdf8 (108-bit input), 12ffbf10 (127-bit input)
#               reason: "C99 does not have a naive integer data type large enough"
#
# Every enabled case has a corresponding passing generated test:
#   work/R48-T022/expected_vs_actual.json -> build.tests=9, failures=0, ignored=0
#   generated test functions = 9 = enabled cases (no case silently dropped)
before:
  total: 11
  included: 9
  excluded: 2
after:
  total: 11
  included: 9
  excluded: 2
changed_inclusions: 0