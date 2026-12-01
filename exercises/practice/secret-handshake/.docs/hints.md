# Hints

## C-specific: who owns the returned array?

`commands()` returns `const char **`, a pointer to an array of string
pointers. In the reference solution the **callee allocates** that array on
the heap (`malloc`/`calloc`) and the **caller frees it** once, with a single
`free()`. The strings inside are string literals: they live for the whole
program and must **not** be freed.

Why not return a local or `static` array? A local array dies when the
function returns. A `static` array survives, but every call reuses the same
storage, so a second call silently overwrites the first result.

### Micro-example

```c
#include <stdio.h>
#include <stdlib.h>

static const char *NAMES[] = { "wink", "double blink" };

/* callee allocates; caller owns and frees the array (not the strings) */
static const char **pick_heap(int i)
{
   const char **out = malloc(sizeof *out);
   if (out)
      out[0] = NAMES[i];
   return out;
}

/* pitfall: one shared static buffer for every call */
static const char **pick_static(int i)
{
   static const char *out[1];
   out[0] = NAMES[i];
   return out;
}

int main(void)
{
   const char **a = pick_heap(0), **b = pick_heap(1);
   if (!a || !b)
      return 1;
   printf("heap:   a=%s b=%s\n", a[0], b[0]);
   free(a);
   free(b);

   const char **c = pick_static(0), **d = pick_static(1);
   printf("static: c=%s d=%s\n", c[0], d[0]);
   return 0;
}
```

Expected output:

```text
heap:   a=wink b=double blink
static: c=double blink d=double blink
```

The heap version gives each call its own array, so `a` still says `wink`.
The static version hands back the *same* array twice, so `c` was overwritten
by the second call. In this exercise the tests call `commands()` many times
and `free()` each result, so you need a fresh heap array per call. Freeing a
`static` array, or freeing the string literals, is undefined behaviour.

Reference: [malloc](https://en.cppreference.com/w/c/memory/malloc),
[free](https://en.cppreference.com/w/c/memory/free),
[storage duration](https://en.cppreference.com/w/c/language/storage_duration).
