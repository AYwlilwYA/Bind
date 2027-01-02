#include <stdint.h>
#include <stddef.h>
static uint64_t scale(uint64_t x) { return x*3+1; }
static uint64_t combo(const uint8_t *p,size_t n) {
    if(n<=2)return 0;
    return scale((uint64_t)p[2]);
}
