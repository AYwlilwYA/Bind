#include "entry.h"
typedef unsigned int U32;typedef unsigned long long U64;
extern U32 ENTRY(U64*,U32*,U64,U64);extern long emit_record(const void*,unsigned long);
int verify(void){U64 out=0,sum=0,steps=0;for(U32 i=0;i<16;i++){U32 fuel=15000000;U32 s=ENTRY(&out,&fuel,100000,987654321ULL+i);if(s)return 1;sum^=out;steps+=15000000-fuel;}U64 row[]={sum,steps};return emit_record(row,sizeof row)==sizeof row?0:2;}
