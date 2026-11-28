# Hints

## Choosing an implementation approach

The reference implementation uses a two-pass strategy. It first walks the input to calculate the exact output length, allocates one correctly sized buffer, and then walks the input again to write the result. This avoids resizing the output buffer, but it requires separate read and write modes in the helper functions.

Another approach is to build the result in a **growable output buffer**. Keep a pointer to the allocated characters, the number of characters currently used, and the buffer capacity. Whenever the next character will not fit, use `realloc` to increase the capacity (for example, double it). The encoder can scan one run at a time and append its count, when greater than one, followed by the run's character. The decoder can read any count digits, then append the following character that many times. Both operations can therefore process the input in one pass without first calculating the final output length.

For example, encoding `"AABBBCCCC"` finds runs `AA`, `BBB`, and `CCCC`, and appends `"2A"`, `"3B"`, and `"4C"` to the buffer to produce `"2A3B4C"`. Decoding `"2A3B4C"` reads each count and character pair and appends `AA`, `BBB`, and `CCCC` to produce the original string.

The growable-buffer approach is convenient when the output size is not known in advance and keeps the traversal logic straightforward. Its trade-off is that it needs capacity management and may perform additional allocations/copies when the buffer grows. The two-pass reference approach can allocate the exact size up front, at the cost of traversing the input twice.
