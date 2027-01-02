#include <stdint.h>
#include <stddef.h>
static uint64_t scale(const uint8_t *q) { return q[0]; }
static uint64_t combo(const uint8_t *p,size_t n) {
    if(n<=2)return 0;
    return scale(p+2);
}
