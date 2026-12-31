/* Own independently written conventional C equivalent with the original checked fuel events. */
#include "entry.h"
typedef unsigned int U32;typedef unsigned long long U64;
#define T() do {if(!*fuel)return 2;--*fuel;}while(0)
U32 ENTRY(U64*out,volatile U32*fuel,U64 n,U64 seed){
 if(!out||!fuel||((U64)out&7)||((U64)fuel&3)||(U64)out==(U64)fuel||(U64)out+4==(U64)fuel)return 3;
 T();T();U64 i=0;T();T();U64 acc=seed;
 while(1){
  T();T();T();T();if(!(i<n))break;
  T();T();T();T();acc*=33;
  T();T();T();T();T();T();
  if((i&1)==0){T();T();T();T();acc+=i;T();}
  else{T();T();T();T();acc-=i;}
  T();T();T();if(i==~0ULL)return 1;T();++i;T();
 }
 T();T();T();if(acc==~0ULL)return 1;T();*out=acc+1;return 0;
}
