#include <stdint.h>
#include <stddef.h>
static uint64_t step(uint64_t x) { if(x==0)return 0; return step(x-1)+1; }
static uint64_t scale(uint64_t x) { return step(x)*3; }
static uint64_t combo(const uint8_t *p,size_t n) {
    if(n<=2)return 0;
    return scale((uint64_t)p[2]);
}
