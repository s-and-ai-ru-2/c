# Hints

## C: use `strlen` for the length of a DNA string

The reference implementation walks the input with a condition equivalent to:

```c
index < strlen(dna_strand)
```

Here, `strlen` returns the number of characters before the first null character (`'\0'`). It does not return the size of the array that stores the string. For example, the string literal `"GATTACA"` occupies 8 bytes: its 7 visible characters plus the terminating null character. Therefore, `strlen("GATTACA")` is 7, while `sizeof("GATTACA")` is 8.

Try this standalone example:

```c
#include <stdio.h>
#include <string.h>

int main(void)
{
    char dna[] = "GATT";

    printf("strlen: %zu\n", strlen(dna));
    printf("sizeof: %zu\n", sizeof dna);
    return 0;
}
```

Expected output:

```text
strlen: 4
sizeof: 5
```

The extra byte counted by `sizeof` is the `\0` terminator. A character array initialized as `char dna[] = {'G', 'A', 'T', 'T'};` has only four elements and is **not** automatically a C string. Calling `strlen(dna)` on that array is not safe: without a terminating null character, `strlen` can read beyond the array looking for one. This matters here because the reference implementation expects `dna_strand` to point to a null-terminated string.

There is also an ownership detail in the reference: `count` allocates its result with `calloc` and returns the pointer. The caller owns that allocated result and must release it with `free` when finished; the exercise tests do this after comparing the result.

For the language rules, see the C library reference for [`strlen`](https://en.cppreference.com/w/c/string/byte/strlen) and [`sizeof`](https://en.cppreference.com/w/c/language/sizeof).
