#ifndef BIND_CHECKED_I64_H
#define BIND_CHECKED_I64_H
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
static inline void bind_trap(const char *code) { fputs(code,stderr); fputc('\n',stderr); exit(70); }
static inline int64_t bind_add(int64_t a,int64_t b) { int64_t r; if(__builtin_add_overflow(a,b,&r))bind_trap("E_OVERFLOW");return r; }
static inline int64_t bind_sub(int64_t a,int64_t b) { int64_t r; if(__builtin_sub_overflow(a,b,&r))bind_trap("E_OVERFLOW");return r; }
static inline int64_t bind_mul(int64_t a,int64_t b) { int64_t r; if(__builtin_mul_overflow(a,b,&r))bind_trap("E_OVERFLOW");return r; }
static inline int64_t bind_div(int64_t a,int64_t b) { if(!b)bind_trap("E_DIV_ZERO"); if(a==INT64_MIN&&b==-1)bind_trap("E_OVERFLOW");return a/b; }
static inline int64_t bind_mod(int64_t a,int64_t b) { if(!b)bind_trap("E_DIV_ZERO"); if(a==INT64_MIN&&b==-1)return 0;return a%b; }
#endif
