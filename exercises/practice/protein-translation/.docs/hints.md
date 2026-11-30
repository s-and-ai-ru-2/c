# Hints

## General

- A codon is always exactly three nucleotides long, so most implementations
  walk the RNA string three characters at a time.
- Decide early how you will represent "this codon has no translation" versus
  "this codon is a STOP codon" — the exercise's tests check both outcomes
  separately (`valid == false` vs. a short `amino_acids` list).

## Choosing an implementation approach

There is more than one reasonable way to map a codon to an amino acid, and
the choice affects both how readable the code is and how much work it does
at runtime.

**Table-scan approach.** Keep a small array of `{ codon string, amino acid,
is-stop }` entries (one entry per known codon) and, for each codon in the
input, scan the array comparing it against each entry with something like
`strncmp`. This mirrors the specification table almost line for line, so it
is easy to read and easy to check against the instructions. The cost is that
every codon lookup is a linear scan of the table (at most 17 comparisons for
the codons used in this exercise), and the table itself is stored as a list
of short string literals.

**Direct-index lookup approach.** Map each nucleotide character (`A`, `U`,
`C`, `G`) to a small integer `0..3`, combine three such integers into a
single index `0..63`, and use that index into a fixed-size lookup array
built once ahead of time. Each codon lookup becomes one array access instead
of a scan, independent of how many codons are known. This trades a short
amount of one-time setup code (building the 64-entry table and the
character-to-index mapping) for amino-acid lookups that no longer depend on
how many codons are defined, and it avoids repeated string comparisons.

**Trade-off.** The table-scan version reads closer to the specification and
needs no separate indexing scheme, which makes it the more approachable
choice while learning the exercise. The direct-index version does more
work upfront (building the lookup table and validating each nucleotide
character) and is less self-explanatory at a glance, but every lookup after
that is a constant-time array access rather than a comparison against each
known codon in turn — a difference that matters once the codon table is much
larger than the 17 entries used here.

**Worked example.** Both approaches must produce the same result for the
same input. For `"AUGUUUUAA"`:

1. `"AUG"` → Methionine
2. `"UUU"` → Phenylalanine
3. `"UAA"` → STOP — translation ends here, and anything after this codon
   (there is nothing left in this example) is ignored.

Result: a protein containing `[Methionine, Phenylalanine]`.
