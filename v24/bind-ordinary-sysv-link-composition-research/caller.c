#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
extern uint64_t bind_link_composed8(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
static uint64_t bstep(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f,uint64_t g,uint64_t h) {
    return (((3*a+5*b-c)^(d+7*e))+f*g)-h;
}
static uint64_t cstep(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f,uint64_t g,uint64_t h) {
    uint64_t x=a^(11*b); x+=13*c; x-=d; x^=e+17*f; return x^(g-h);
}
int main(void) {
    uint64_t a,b,c,d,e,f,g,h; unsigned n=0;
    for (;;) {
        int got=scanf("%" SCNx64 " %" SCNx64 " %" SCNx64 " %" SCNx64 " %" SCNx64 " %" SCNx64 " %" SCNx64 " %" SCNx64,&a,&b,&c,&d,&e,&f,&g,&h);
        if(got==EOF)break;
        if(got!=8)return 2;
        uint64_t want=bstep(cstep(bstep(a,b,c,d,e,f,g,h),b,c,d,e,f,g,h),b,c,d,e,f,g,h);
        uint64_t got_value=bind_link_composed8(a,b,c,d,e,f,g,h);
        if(got_value!=want){fprintf(stderr,"case %u mismatch\n",n);return 3;}
        if(printf("%016" PRIx64 "\n",got_value)<0)return 4;
        ++n;
    }
    return n==164 && fflush(stdout)==0 && !ferror(stdout) ? 0:5;
}
