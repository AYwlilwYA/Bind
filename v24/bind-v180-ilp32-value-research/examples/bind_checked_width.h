#ifndef RESEARCH_BIND_CHECKED_I32_H
#define RESEARCH_BIND_CHECKED_I32_H
#include <stdint.h>
#include <stdbool.h>
#include <limits.h>
_Static_assert(CHAR_BIT==8 && sizeof(short)==2 && sizeof(int)==4 && sizeof(long)==4 && sizeof(long long)==8 && sizeof(void*)==4, "research i386 target facts");
_Static_assert((char)-1<0 && (int32_t)UINT32_MAX==-1 && ((int32_t)-2>>1)==-1, "research signed target rules");
static inline void bad(void) { __builtin_trap(); }
static inline int32_t bindw_i32_const(uint64_t x) { if (x>UINT32_MAX) bad(); return (int32_t)(uint32_t)x; }
static inline uint32_t bindw_u32_const(uint64_t x) { if (x>UINT32_MAX) bad(); return (uint32_t)x; }
static inline int32_t bindw_i32_add_checked(int32_t a,int32_t b) {
    int64_t x=(int64_t)a+b; if (x<INT32_MIN || x>INT32_MAX) bad(); return (int32_t)x;
}
static inline int32_t bindw_i32_div_checked(int32_t a,int32_t b) {
    if (!b || (a==INT32_MIN && b==-1)) bad(); return a/b;
}
static inline int32_t bindw_i32_ashr(int32_t a,uint32_t b) { if (b>=32U) bad(); return a>>b; }
static inline bool bindw_i32_ne(int32_t a,int32_t b) { return a!=b; }
static inline int32_t bindw_i32_select(bool c,int32_t a,int32_t b) { return c?a:b; }
static inline uint32_t bindw_i32_to_u32_wrap(int32_t a) { return (uint32_t)a; }
static inline int32_t bindw_u32_to_i32_wrap(uint32_t a) { return (int32_t)a; }
static inline uint32_t bindw_u32_add_wrap(uint32_t a,uint32_t b) { return a+b; }
static inline uint32_t bindw_u32_sub_wrap(uint32_t a,uint32_t b) { return a-b; }
static inline uint32_t bindw_u32_and(uint32_t a,uint32_t b) { return a&b; }
static inline uint32_t bindw_u32_or(uint32_t a,uint32_t b) { return a|b; }
static inline uint32_t bindw_u32_div_wrap(uint32_t a,uint32_t b) { if (!b) bad(); return a/b; }
static inline uint32_t bindw_u32_mod_wrap(uint32_t a,uint32_t b) { if (!b) bad(); return a%b; }
static inline uint32_t bindw_u32_shl(uint32_t a,uint32_t b) { if (b>=32U) bad(); return a<<b; }
static inline bool bindw_u32_eq(uint32_t a,uint32_t b) { return a==b; }
static inline bool bindw_u32_ne(uint32_t a,uint32_t b) { return a!=b; }
static inline bool bindw_u32_lt(uint32_t a,uint32_t b) { return a<b; }
static inline bool bindw_u32_gt(uint32_t a,uint32_t b) { return a>b; }
#endif
