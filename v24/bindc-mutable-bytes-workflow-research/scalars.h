#ifndef OWN_BYTES_LIBRARY_H
#define OWN_BYTES_LIBRARY_H
#include <stdint.h>
#include <stddef.h>
/* Caller owns a stable writable region of exactly n bytes. No escape.
   Return length of compacted prefix, 0 <= result <= n. */
size_t own_compact_ascii_line(uint8_t *data, size_t n);
#endif
