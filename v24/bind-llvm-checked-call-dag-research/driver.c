/* Finite raw C caller. No expected output or business formula; exact case rows and
   genuine original checked ticks only choose fuel boundaries. Test-only syscall glue. */
#include <stdint.h>
#include "entry.h"
typedef uint64_t U64;typedef uint32_t U32;
extern U32 ENTRY(U64*,U32*,U64,U64,U64,U64);
extern long emit_record(const void*,unsigned long);
struct Case {U64 count,first,rebate,unit;U32 ticks;};
#include "cases.h"
struct Record {U32 index,fuel,status,left;U64 output;};
_Static_assert(sizeof(struct Record)==24,"exact binary receipt");
static int run(U32 i,struct Case c,U32 fuel){
    U64 out=UINT64_C(0x1122334455667788);
    U32 left=fuel,s=ENTRY(&out,&left,c.count,c.first,c.rebate,c.unit);
    struct Record r={i,fuel,s,left,out};
    return emit_record(&r,sizeof(r))!=(long)sizeof(r);
}
int verify(void){
#ifdef BENCH
    for(U32 i=0;i<16;i++)if(run(151,rows[151],15000000))return 1;
#else
    for(U32 i=0;i<153;i++){
        struct Case c=rows[i];U32 t=c.ticks;
        if(i<149){for(U32 f=0;f<=t+1;f++)if(run(i,c,f))return 1;}
        else {U32 f[]={0,1,2,3,4,5,6,7,8,t/2,t-1,t,t+1};for(U32 j=0;j<13;j++)if(run(i,c,f[j]))return 1;}
        if(run(i,c,15000000))return 1;
    }
    for(U32 j=0;j<3;j++){
        struct Case c=rows[0];
        if(j==0)c.first|=UINT64_C(1)<<32;
        if(j==1)c.rebate|=UINT64_C(1)<<32;
        if(j==2)c.unit|=UINT64_C(1)<<32;
        if(run(153+j,c,15000000))return 1;
    }
#endif
    return 0;
}
