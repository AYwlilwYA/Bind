#include <stdint.h>
#include <stddef.h>
/* Fixed reads only when the explicit byte-span length proves both accesses. */
static uint64_t offset_scan(const uint8_t *p, size_t n) {
    if(n<=2) return 0;
    return (uint64_t)p[2]+(uint64_t)p[0];
}
