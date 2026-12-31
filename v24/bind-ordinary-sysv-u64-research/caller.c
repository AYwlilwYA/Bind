#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
/* Ordinary external C prototype. No status, out-cell, fuel, or carrier. */
extern uint64_t bind_sysv_mix8(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
static uint64_t reference(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f,uint64_t g,uint64_t h) {
    return (((a*UINT64_C(3)+b*UINT64_C(5)-c) ^ (d+e*UINT64_C(7))) + f*g)-h;
}
int main(void) {
    uint64_t a,b,c,d,e,f,g,h; unsigned n=0;
    for (;;) {
        int got=scanf("%" SCNx64 " %" SCNx64 " %" SCNx64 " %" SCNx64 " %" SCNx64 " %" SCNx64 " %" SCNx64 " %" SCNx64,&a,&b,&c,&d,&e,&f,&g,&h);
        if(got==EOF) break;
        if(got!=8) return 2;
        uint64_t want=reference(a,b,c,d,e,f,g,h);
        uint64_t value=bind_sysv_mix8(a,b,c,d,e,f,g,h);
        if(value!=want){fprintf(stderr,"case %u mismatch\n",n);return 3;}
        if(printf("%016" PRIx64 "\n",value)<0) return 4;
        ++n;
    }
    return fflush(stdout)==0 && !ferror(stdout) ? 0 : 5;
}
