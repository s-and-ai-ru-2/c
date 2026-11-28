# Inclusion/exclusion counts for pascals-triangle (task R48-T023)
#
# This task adds a mutation hint + a comment key; it changes no include value.
# 8 canonical cases, all included, 0 excluded (before and after).
#
# Named rejecting case for the documented mutant: test_two_rows
#   (a6e5a2a2-fc9a-4b47-9f4f-ed9ad9fbe4bd, "two rows").
# Evidence: work/R48-T023/expected_vs_actual.json
#   original: tests=8, failures=0, ignored=0, rc=0
#   mutant:   rc!=0, test_two_rows=FAIL
before:
  total: 8
  included: 8
  excluded: 0
after:
  total: 8
  included: 8
  excluded: 0
changed_inclusions: 0