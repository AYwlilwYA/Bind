#include <stdint.h>
#include <stddef.h>
/* Independent finite statistic of the input bytes; creates compiler local booleans. */
static uint64_t tally(const uint8_t *p, size_t n) {
    uint64_t sum=0;
    for(size_t i=0;i<n;i++) {
        unsigned x=p[i];
        if ((x>=11 && x<=31) || (x>=201 && x<=219)) sum+=x;
    }
    return sum;
}
