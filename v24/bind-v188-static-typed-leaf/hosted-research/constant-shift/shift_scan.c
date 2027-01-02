#include <stdint.h>
#include <stddef.h>
/* Two constant-count unsigned shifts; defined for every byte and verified span. */
static uint64_t shift_scan(const uint8_t *p, size_t n) {
    uint64_t sum=0;
    for(size_t i=0;i<n;i++) {
        uint64_t x=p[i];
        sum += (x << 37) ^ (x >> 2);
    }
    return sum;
}
