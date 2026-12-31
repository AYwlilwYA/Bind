/* Independently authored equivalent checked settlement C. Each tick is an actual
   original opcode charge; only root success publishes output. Test-only ABI. */
#include <stdint.h>
#include <stddef.h>
#include "entry.h"
typedef uint64_t U64;
typedef uint32_t U32;
typedef int32_t I32;
static int tick(volatile U32 *f,unsigned n) {
    while(n--) { U32 v=*f; if(!v)return 0; *f=v-1; }
    return 1;
}
#define T(n) do {if(!tick(f,n))return 2;}while(0)
static U32 extended_price(I32 *out,volatile U32*f,I32 q,I32 unit){
    I32 v;T(3);if(__builtin_mul_overflow(q,unit,&v))return 1;T(1);*out=v;return 0;
}
static U32 net_amount(I32 *out,volatile U32*f,I32 gross,I32 rebate){
    I32 v;T(3);if(__builtin_sub_overflow(gross,rebate,&v))return 1;T(1);*out=v;return 0;
}
static U32 nonnegative(I32 *out,volatile U32*f,I32 amount){
    T(6);if(amount<0){T(3);amount=0;}T(2);*out=amount;return 0;
}
static U32 item_charge(I32 *out,volatile U32*f,I32 q,I32 rebate,I32 unit){
    I32 gross,net,v;U32 s;
    T(3);s=extended_price(&gross,f,q,unit);if(s)return s;
    T(4);s=net_amount(&net,f,gross,rebate);if(s)return s;
    T(3);s=nonnegative(&v,f,net);if(s)return s;
    T(1);*out=v;return 0;
}
static I32 signed32(U64 x){
    int64_t v=(int64_t)x;
    if(x>=UINT64_C(2147483648))v-=INT64_C(4294967296);
    return (I32)v;
}
U32 ENTRY(U64 *out,U32 *fuel,U64 count,U64 first,U64 rebate,U64 unit){
    uintptr_t a=(uintptr_t)out,b=(uintptr_t)fuel;
    if(!a||!b||(a&7)||(b&3)||a==b||a+4==b||first>UINT32_MAX||rebate>UINT32_MAX||unit>UINT32_MAX)return 3;
    volatile U32*f=fuel;U64 i=0,next;I32 q=signed32(first),r=signed32(rebate),u=signed32(unit),total=0,v,t;U32 s;
    T(6);
    for(;;){
        T(4);if(i>=count)break;
        T(4);s=item_charge(&v,f,q,r,u);if(s)return s;
        T(4);if(__builtin_add_overflow(total,v,&t))return 1;total=t;
        T(4);if(__builtin_add_overflow(i,UINT64_C(1),&next))return 1;i=next;
        T(5);
        if(i<count){T(3);if(__builtin_add_overflow(q,(I32)1,&t))return 1;q=t;T(3);}
        else{T(1);}
    }
    T(2);*out=(U64)(U32)total;return 0;
}
