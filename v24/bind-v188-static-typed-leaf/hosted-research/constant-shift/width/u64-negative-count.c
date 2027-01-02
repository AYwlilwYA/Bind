#include <stdint.h>
#include <stddef.h>
/* Both unsigned widths, their highest legal shift counts, and zero-count identities. */
static uint64_t shift_scan(const uint8_t *p, size_t n) {
    uint64_t sum=0;
    for(size_t i=0;i<n;i++) {
        uint32_t x=p[i];
        uint32_t left=x<<31;
        uint32_t same=x<<0;
        uint64_t w=x;
        uint64_t high=w<<(-1);
        uint64_t keep=w>>0;
        sum+=(uint64_t)left+(left>>31)+high+(high>>63)+same+keep;
    }
    return sum;
}
