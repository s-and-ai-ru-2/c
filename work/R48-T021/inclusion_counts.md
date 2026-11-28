# Inclusion/exclusion counts for resistor-color (task R48-T021)
#
# This file records the canonical-case inclusion state before and after adding
# the rationale comments. Comments live in a regeneration-safe "comment" key and
# never change which cases are included or excluded.
#
# Before (upstream main @ clone):
#   included = 4   excluded = 0
#   cases: 49eb31c5 (Black), 0a4df94b (White), 5f81608d (Orange), 581d68fa (Colors)
#
# After (this task):
#   included = 4   excluded = 0
#   cases: unchanged (same four UUIDs); only "comment" keys were added.
#
# Every changed inclusion has a corresponding passing generated test:
#   no inclusion changed, and all 4 enabled cases pass against the reference
#   (see work/R48-T021/expected_vs_actual.json: tests=4, failures=0, ignored=0).
before:
  included: 4
  excluded: 0
after:
  included: 4
  excluded: 0
changed_inclusions: 0