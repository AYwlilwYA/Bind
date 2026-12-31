#include "provider.h"
uint64_t own_c_mix8(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f,uint64_t g,uint64_t h) {
    return (((a ^ (b*UINT64_C(11))) + c*UINT64_C(13) - d) ^ (e+f*UINT64_C(17))) ^ (g-h);
}
