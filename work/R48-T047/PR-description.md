# R48-T047: Explain C string length and ownership in nucleotide-count

## Summary

- Add a C-specific `nucleotide-count` hint grounded in `.meta/example.c`.
- Explain that the reference uses `strlen(dna_strand)` to iterate over a null-terminated input string.
- Contrast `strlen` with `sizeof`, demonstrate the terminating `\\0`, and warn against calling `strlen` on an unterminated character array.
- Explain that `count` returns `calloc`-allocated memory and the caller releases it with `free`.
- Add a scratch-copy checker and reproducible evidence under `work/R48-T047/`.

## Validation

Run:

```sh
python3 work/R48-T047/check.py
```

Expected result: all 5 Unity cases pass against the maintained reference (0 failures, 0 ignored), and the compiled micro-example prints:

```text
strlen: 4
sizeof: 5
```

The checker uses `.meta/config.json` to locate the solution, test, and reference files. It copies the exercise including dotfiles, substitutes the reference and enables ignored tests only in the temporary copy, then runs the exercise's supplied `make test`. The learner stub remains unchanged.

Evidence: `work/R48-T047/evidence.json`, `work/R48-T047/test-output.txt`, `work/R48-T047/micro-example.c`, and `work/R48-T047/micro-example-output.txt`.

## Review destination

Open the PR against the S-AI-Projects organisation fork (`s-and-ai-ru-2/c`), not the upstream Exercism repository, and request instructor review. Keep the `work/R48-T047/` evidence out of any later upstream contribution.
