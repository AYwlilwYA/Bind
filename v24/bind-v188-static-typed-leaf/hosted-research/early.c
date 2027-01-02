#include <stdint.h>
#include <stddef.h>
/* Independent example: stop at marker 255; bytes below 100 contribute one,
   others contribute their value. Marker not counted, suffix ignored. */
static uint64_t prefix_score(const uint8_t *p, size_t n) {
    uint64_t total=0;
    for(size_t i=0;i<n;++i) {
        unsigned x=p[i];
        if(x==255) return total;
        if(x<100) total+=1;
        else total+=x;
    }
    return total;
}
