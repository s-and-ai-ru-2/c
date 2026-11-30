/*
 * Standalone micro-example for R48-T027 (hamming hints).
 *
 * This does NOT implement compute() or the hamming exercise. It isolates the
 * one construct that exercises/practice/hamming/.meta/example.c actually
 * relies on: C strings have no stored length field, so strlen() (and
 * therefore compute()) finds the end of the array by scanning for the first
 * '\0' byte, not by knowing how many bytes the array holds.
 *
 * Two arrays of the same declared size, printed with their strlen():
 *   - `terminated`   holds "ATCG" followed by an automatic '\0' from the
 *     string literal initializer; one trailing byte of the 6-byte array is
 *     unused padding that strlen() never looks at.
 *   - `embedded_null` holds a '\0' at index 2, before the array's real data
 *     ends; strlen() stops there and never sees the 'C','G' that follow.
 */
#include <stdio.h>
#include <string.h>

int main(void)
{
   char terminated[6] = "ATCG";
   char embedded_null[6] = { 'A', 'T', '\0', 'C', 'G', '\0' };

   printf("terminated strlen=%zu\n", strlen(terminated));
   printf("embedded_null strlen=%zu\n", strlen(embedded_null));

   return 0;
}
