#ifndef BIND_CHECKED_WIDTH_H
#define BIND_CHECKED_WIDTH_H
/* GNU C11 LP64 exact, value-only projection. No Bind VM/runtime dependency.
 * One width/sign mathematical rule. Generated wrapper macros are transport
 * spelling, not separate arithmetic implementations. */
#include <stdint.h>
#include <stdbool.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
_Static_assert(CHAR_BIT==8 && sizeof(short)==2 && sizeof(int)==4 && sizeof(long)==8 && sizeof(long long)==8 && sizeof(void*)==8, "Bind LP64 projection");
_Static_assert(SCHAR_MIN==-128 && UCHAR_MAX==255 && SHRT_MIN==-32768 && INT_MIN==-INT_MAX-1 && LONG_MIN==-LONG_MAX-1 && LLONG_MIN==-LLONG_MAX-1 && (-2>>1)==-1 && (signed char)255==-1 && 'A'==65, "Bind exact binary signed target");
_Static_assert((short)UINT16_MAX==-1 && (int)UINT32_MAX==-1 && (long)UINT64_MAX==-1 && (long long)ULLONG_MAX==-1 && (-2L>>1)==-1 && (-2LL>>1)==-1, "Bind verified signed narrowing/right shift policies");
_Static_assert(' '==32 && '0'==48 && '9'==57 && 'Z'==90 && 'a'==97 && 'z'==122, "Bind ASCII execution charset profile");
_Static_assert(_Generic((int8_t)0,signed char:1,default:0) && _Generic((uint8_t)0,unsigned char:1,default:0) && _Generic((int16_t)0,short:1,default:0) && _Generic((uint16_t)0,unsigned short:1,default:0) && _Generic((int32_t)0,int:1,default:0) && _Generic((uint32_t)0,unsigned int:1,default:0) && _Generic((int64_t)0,long:1,default:0) && _Generic((uint64_t)0,unsigned long:1,default:0), "Bind pinned target typedef ranks");
typedef __int128 bw_swide;
typedef unsigned __int128 bw_uwide;
static inline _Noreturn void bw_trap(const char *code){fputs(code,stderr);fputc('\n',stderr);exit(70);}
static inline uint64_t bw_mask(unsigned w){return w==64?UINT64_MAX:(UINT64_C(1)<<w)-1;}
static inline bw_swide bw_math(uint64_t a,unsigned w,bool sign){
    a&=bw_mask(w);
    if(sign && (a&(UINT64_C(1)<<(w-1)))) return (bw_swide)a-((bw_swide)1<<w);
    return (bw_swide)a;
}
static inline uint64_t bw_narrow(bw_swide x,unsigned w,bool sign,bool wrap){
    bw_swide lo=sign?-((bw_swide)1<<(w-1)):0;
    bw_swide hi=sign?((bw_swide)1<<(w-1))-1:((bw_swide)1<<w)-1;
    if(!wrap && (x<lo || x>hi)) bw_trap("E_OVERFLOW");
    return (uint64_t)x&bw_mask(w);
}
static inline uint64_t bw_arith(uint64_t a,uint64_t b,unsigned w,bool sign,unsigned op,bool wrap){
    a&=bw_mask(w); b&=bw_mask(w);
    if(!sign){
        bw_uwide x=a,y=b,z=0;
        switch(op){
        case 0:z=x+y;break;
        case 1:if(!wrap && x<y)bw_trap("E_OVERFLOW");z=x-y;break;
        case 2:z=x*y;break;
        case 3:if(!y)bw_trap("E_DIV_ZERO");z=x/y;break;
        case 4:if(!y)bw_trap("E_DIV_ZERO");z=x%y;break;
        default:bw_trap("E_RUNTIME");
        }
        if(!wrap && z>bw_mask(w))bw_trap("E_OVERFLOW");
        return (uint64_t)z&bw_mask(w);
    }
    bw_swide x=bw_math(a,w,true),y=bw_math(b,w,true),z=0;
    switch(op){
    case 0:z=x+y;break;case 1:z=x-y;break;case 2:z=x*y;break;
    case 3:if(!y)bw_trap("E_DIV_ZERO");z=x/y;break;
    case 4:if(!y)bw_trap("E_DIV_ZERO");z=x%y;break;
    default:bw_trap("E_RUNTIME");
    }
    return bw_narrow(z,w,true,wrap);
}
static inline bool bw_cmp(uint64_t a,uint64_t b,unsigned w,bool sign,unsigned op){
    bw_swide x=bw_math(a,w,sign),y=bw_math(b,w,sign);
    switch(op){case 0:return x==y;case 1:return x!=y;case 2:return x<y;case 3:return x<=y;case 4:return x>y;case 5:return x>=y;default:bw_trap("E_RUNTIME");}
}
static inline uint64_t bw_shift(uint64_t a,uint32_t c,unsigned w,bool sign,unsigned op){
    a&=bw_mask(w);if(c>=w)bw_trap("E_BOUNDS");
    if(op==0)return (a<<c)&bw_mask(w);
    uint64_t out=a>>c;
    if(op==1)return out;
    if(op!=2||!sign)bw_trap("E_RUNTIME");
    if(c && (a&(UINT64_C(1)<<(w-1))))out|=bw_mask(w)^bw_mask(w-c);
    return out;
}
#define BW_A(T,K,W,S,N,O) \
static inline T bindw_##K##_##N##_checked(T a,T b){return (T)bw_math(bw_arith((uint64_t)a,(uint64_t)b,W,S,O,false),W,S);} \
static inline T bindw_##K##_##N##_wrap(T a,T b){return (T)bw_math(bw_arith((uint64_t)a,(uint64_t)b,W,S,O,true),W,S);}
#define BW_CMP(T,K,W,S,N,O) static inline bool bindw_##K##_##N(T a,T b){return bw_cmp((uint64_t)a,(uint64_t)b,W,S,O);}
#define BW_BITS(T,K,W,S,N,O) static inline T bindw_##K##_##N(T a,T b){return (T)bw_math(((uint64_t)a O (uint64_t)b)&bw_mask(W),W,S);}
#define BW_ONE(T,K,W,S) \
static inline T bindw_##K##_const(uint64_t a){if(a&~bw_mask(W))bw_trap("E_TYPE");return (T)bw_math(a,W,S);} \
BW_A(T,K,W,S,add,0) BW_A(T,K,W,S,sub,1) BW_A(T,K,W,S,mul,2) BW_A(T,K,W,S,div,3) BW_A(T,K,W,S,mod,4) \
BW_CMP(T,K,W,S,eq,0) BW_CMP(T,K,W,S,ne,1) BW_CMP(T,K,W,S,lt,2) BW_CMP(T,K,W,S,le,3) BW_CMP(T,K,W,S,gt,4) BW_CMP(T,K,W,S,ge,5) \
BW_BITS(T,K,W,S,and,&) BW_BITS(T,K,W,S,or,|) BW_BITS(T,K,W,S,xor,^) \
static inline T bindw_##K##_not(T a){return (T)bw_math(~(uint64_t)a,W,S);} \
static inline T bindw_##K##_shl(T a,uint32_t b){return (T)bw_math(bw_shift((uint64_t)a,b,W,S,0),W,S);} \
static inline T bindw_##K##_lshr(T a,uint32_t b){return (T)bw_math(bw_shift((uint64_t)a,b,W,S,1),W,S);} \
static inline T bindw_##K##_ashr(T a,uint32_t b){return (T)bw_math(bw_shift((uint64_t)a,b,W,S,2),W,S);} \
static inline T bindw_##K##_select(bool c,T a,T b){return c?a:b;}
BW_ONE(int8_t,i8,8,true) BW_ONE(uint8_t,u8,8,false)
BW_ONE(int16_t,i16,16,true) BW_ONE(uint16_t,u16,16,false)
BW_ONE(int32_t,i32,32,true) BW_ONE(uint32_t,u32,32,false)
BW_ONE(int64_t,i64,64,true) BW_ONE(uint64_t,u64,64,false)
#define BW_CAST(A,AK,AW,AS,B,BK,BW,BS) \
static inline B bindw_##AK##_to_##BK##_checked(A a){return (B)bw_math(bw_narrow(bw_math((uint64_t)a,AW,AS),BW,BS,false),BW,BS);} \
static inline B bindw_##AK##_to_##BK##_wrap(A a){return (B)bw_math(bw_narrow(bw_math((uint64_t)a,AW,AS),BW,BS,true),BW,BS);}
#define BW_ROW(A,AK,AW,AS) \
BW_CAST(A,AK,AW,AS,int8_t,i8,8,true) BW_CAST(A,AK,AW,AS,uint8_t,u8,8,false) \
BW_CAST(A,AK,AW,AS,int16_t,i16,16,true) BW_CAST(A,AK,AW,AS,uint16_t,u16,16,false) \
BW_CAST(A,AK,AW,AS,int32_t,i32,32,true) BW_CAST(A,AK,AW,AS,uint32_t,u32,32,false) \
BW_CAST(A,AK,AW,AS,int64_t,i64,64,true) BW_CAST(A,AK,AW,AS,uint64_t,u64,64,false)
BW_ROW(int8_t,i8,8,true) BW_ROW(uint8_t,u8,8,false)
BW_ROW(int16_t,i16,16,true) BW_ROW(uint16_t,u16,16,false)
BW_ROW(int32_t,i32,32,true) BW_ROW(uint32_t,u32,32,false)
BW_ROW(int64_t,i64,64,true) BW_ROW(uint64_t,u64,64,false)
static inline bool bindw_bool_and(bool a,bool b){return a&&b;}
static inline bool bindw_bool_or(bool a,bool b){return a||b;}
static inline bool bindw_bool_not(bool a){return !a;}
static inline bool bindw_bool_eq(bool a,bool b){return a==b;}
static inline bool bindw_bool_ne(bool a,bool b){return a!=b;}
static inline bool bindw_bool_select(bool c,bool a,bool b){return c?a:b;}
#undef BW_A
#undef BW_CMP
#undef BW_BITS
#undef BW_ONE
#undef BW_CAST
#undef BW_ROW
#endif
