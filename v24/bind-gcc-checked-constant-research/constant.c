/* Independent C implementation of the small, checked i64 graph.
 * All executed IR ticks are charged individually, including calls, loads,
 * branch selection, stores and return. GCC may optimize pure arithmetic;
 * it may not remove the volatile fuel load/check/decrement at each tick. */
#include <stdint.h>
#include <string.h>
#define TICK() do { uint32_t left=*fuel; if(!left)return 2; *fuel=left-1; } while(0)
static uint32_t calc(int64_t x,int64_t y,volatile uint32_t *fuel,int64_t *result_out){
    int64_t k,first,repeat,result,tmp,l,r;
    TICK(); l=2;                       /* pc0 */
    TICK(); r=3;
    TICK(); if(__builtin_add_overflow(l,r,&tmp))return 1;
    TICK(); k=tmp;
    TICK(); l=x;
    TICK(); r=y;
    TICK(); if(__builtin_add_overflow(l,r,&tmp))return 1;
    TICK(); first=tmp;
    TICK(); l=x;
    TICK(); r=y;
    TICK(); if(__builtin_add_overflow(l,r,&tmp))return 1;
    TICK(); repeat=tmp;
    TICK(); tmp=0;
    TICK(); result=tmp;
    TICK(); l=1;
    TICK(); r=2;
    TICK(); int cond=(l<r);
    TICK(); if(cond){
        TICK(); l=first;
        TICK(); r=repeat;
        TICK(); if(__builtin_add_overflow(l,r,&tmp))return 1;
        TICK(); result=tmp;
        TICK();                        /* pc22 jump */
    }else{
        TICK(); l=first;
        TICK(); r=repeat;
        TICK(); if(__builtin_sub_overflow(l,r,&tmp))return 1;
        TICK(); result=tmp;
    }
    TICK(); l=result;
    TICK(); r=k;
    TICK(); if(__builtin_add_overflow(l,r,&tmp))return 1;
    TICK(); *result_out=tmp;return 0;  /* pc30 */
}
uint32_t c_entry(uint64_t *out,volatile uint32_t *fuel,uint64_t a,uint64_t b){
    uintptr_t o=(uintptr_t)out,f=(uintptr_t)fuel;
    if(!o||!f||(o&7)||(f&3)||o==f||o+4==f)return 3;
    int64_t x,y,result;uint32_t status;
    /* exact bit-carrier conversion; target Linux AMD64 two's complement */
    TICK(); memcpy(&y,&b,sizeof y);   /* main pc0 load b */
    TICK(); memcpy(&x,&a,sizeof x);
    TICK(); status=calc(x,y,fuel,&result);
    if(status)return status;
    TICK(); *out=(uint64_t)result;return 0;
}
