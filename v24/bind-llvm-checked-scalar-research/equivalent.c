/* Independent conventional C reference with the same valid disjoint ABI, full byte domain, checked fuel and output semantics. */
#include "entry.h"
typedef unsigned int U32; typedef unsigned long long U64;
#define TICK() do {if(!*fuel)return 2;--*fuel;}while(0)
U32 ENTRY(U64*out,U32*fuel,U64 x){
 if(!out||!fuel||((U64)out&7)||((U64)fuel&3)||(U64)out==(U64)fuel||(U64)out+4==(U64)fuel||x>255)return 3;
 TICK(); unsigned a=(unsigned)x;
 TICK(); unsigned b=250;
 TICK(); unsigned c=10;
 TICK(); unsigned folded=(b+c)&255;
 TICK(); unsigned result=a+folded;
 if(result>255)return 1;
 TICK(); *out=result;return 0;
}
