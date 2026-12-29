#ifndef BIND_CHECKED32_H
#define BIND_CHECKED32_H
/* Actual C11 checked projection support. No VM/runtime dependencies.
 * Raw C equivalence requires the fixed32 ABI and defined C behavior.
 * Generated projection explicitly implements the total checked/wrap rules;
 * never use C signed overflow or implementation-defined narrowing to do so.
 */
#include <stdint.h>
#include <stdbool.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
_Static_assert(CHAR_BIT == 8 && sizeof(int)==4 && INT_MAX==INT32_MAX && UINT_MAX==UINT32_MAX,
               "Bind fixed32 C ABI requires 32-bit int/unsigned int");
_Static_assert(_Generic((int32_t)0,int:1,default:0) &&
               _Generic((uint32_t)0,unsigned int:1,default:0),
               "Bind fixed32 aliases must be int/unsigned int");
_Static_assert(INT32_MIN == -INT32_MAX-1 && (~(int32_t)0)==-1 &&
               ((int32_t)-2 >> 1)==-1 && (int32_t)UINT32_MAX==-1,
               "Bind fixed32 ABI requires two's-complement narrowing/arithmetic shift");
static inline _Noreturn void bind32_trap(const char *code){
    fputs(code,stderr); fputc('\n',stderr); exit(70);
}
static inline int32_t bind32_from_bits(uint32_t bits){
    return bits<=INT32_MAX?(int32_t)bits:(int32_t)((int64_t)bits-INT64_C(4294967296));
}
static inline int32_t bind32_narrow_i(int64_t x){
    if(x<INT32_MIN||x>INT32_MAX)bind32_trap("E_OVERFLOW");
    return (int32_t)x;
}
static inline uint32_t bind32_narrow_u(uint64_t x){
    if(x>UINT32_MAX)bind32_trap("E_OVERFLOW");
    return (uint32_t)x;
}
/* i32 product exactly fits int64. The wrap narrowing is mathematical modulo
 * 2^32 (conversion to uint32_t is defined by C), not signed overflow. */
#define BIND32_I_ARITH(name,op) \
static inline int32_t bind32_i_##name##_checked(int32_t a,int32_t b){return bind32_narrow_i((int64_t)a op (int64_t)b);}\
static inline int32_t bind32_i_##name##_wrap(int32_t a,int32_t b){return bind32_from_bits((uint32_t)((int64_t)a op (int64_t)b));}
BIND32_I_ARITH(add,+)
BIND32_I_ARITH(sub,-)
BIND32_I_ARITH(mul,*)
#undef BIND32_I_ARITH
#define BIND32_U_ARITH(name,op) \
static inline uint32_t bind32_u_##name##_checked(uint32_t a,uint32_t b){return bind32_narrow_u((uint64_t)a op (uint64_t)b);}\
static inline uint32_t bind32_u_##name##_wrap(uint32_t a,uint32_t b){return a op b;}
BIND32_U_ARITH(add,+)
BIND32_U_ARITH(mul,*)
#undef BIND32_U_ARITH
static inline uint32_t bind32_u_sub_checked(uint32_t a,uint32_t b){
    if(a<b)bind32_trap("E_OVERFLOW");
    return a-b;
}
static inline uint32_t bind32_u_sub_wrap(uint32_t a,uint32_t b){return a-b;}
/* Mathematical signed division/remainder in the wider domain, then existing
 * Bind overflow policy on the result. INT32_MIN % -1 is representable 0. */
#define BIND32_I_DIV(name,op) \
static inline int32_t bind32_i_##name##_checked(int32_t a,int32_t b){if(!b)bind32_trap("E_DIV_ZERO");return bind32_narrow_i((int64_t)a op (int64_t)b);}\
static inline int32_t bind32_i_##name##_wrap(int32_t a,int32_t b){if(!b)bind32_trap("E_DIV_ZERO");return bind32_from_bits((uint32_t)((int64_t)a op (int64_t)b));}
BIND32_I_DIV(div,/)
BIND32_I_DIV(mod,%)
#undef BIND32_I_DIV
#define BIND32_U_DIV(name,op) \
static inline uint32_t bind32_u_##name##_checked(uint32_t a,uint32_t b){if(!b)bind32_trap("E_DIV_ZERO");return a op b;}\
static inline uint32_t bind32_u_##name##_wrap(uint32_t a,uint32_t b){return bind32_u_##name##_checked(a,b);}
BIND32_U_DIV(div,/)
BIND32_U_DIV(mod,%)
#undef BIND32_U_DIV
static inline uint32_t bind32_count(uint32_t n){if(n>=32)bind32_trap("E_BOUNDS");return n;}
static inline uint32_t bind32_u_shl(uint32_t a,uint32_t n){return a<<bind32_count(n);}
static inline uint32_t bind32_u_lshr(uint32_t a,uint32_t n){return a>>bind32_count(n);}
static inline int32_t bind32_i_shl(int32_t a,uint32_t n){return bind32_from_bits((uint32_t)a<<bind32_count(n));}
static inline int32_t bind32_i_lshr(int32_t a,uint32_t n){return bind32_from_bits((uint32_t)a>>bind32_count(n));}
static inline int32_t bind32_i_ashr(int32_t a,uint32_t n){
    n=bind32_count(n);
    uint32_t bits=(uint32_t)a>>n;
    if(n&&a<0)bits|=UINT32_MAX<<(32-n);
    return bind32_from_bits(bits);
}
static inline int32_t bind32_i_from_i_checked(int32_t a){return a;}
static inline int32_t bind32_i_from_i_wrap(int32_t a){return a;}
static inline uint32_t bind32_u_from_u_checked(uint32_t a){return a;}
static inline uint32_t bind32_u_from_u_wrap(uint32_t a){return a;}
static inline int32_t bind32_i_from_u_checked(uint32_t a){return bind32_narrow_i(a);}
static inline int32_t bind32_i_from_u_wrap(uint32_t a){return bind32_from_bits(a);}
static inline uint32_t bind32_u_from_i_checked(int32_t a){if(a<0)bind32_trap("E_OVERFLOW");return (uint32_t)a;}
static inline uint32_t bind32_u_from_i_wrap(int32_t a){return (uint32_t)a;}
#endif
