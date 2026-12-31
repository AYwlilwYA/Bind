typedef unsigned int U32; typedef unsigned long long U64;
#include "entry.h"
extern U32 ENTRY(U64*,U32*,U64);extern long emit_record(const void*,unsigned long);
int verify(void){for(U32 x=0;x<256;x++)for(U32 f=0;f<=8;f++){U64 out=0xd00df00d11223344ULL;U32 fuel=f;U32 status=ENTRY(&out,&fuel,x);U64 row[5]={x,f,status,out,fuel};if(emit_record(row,sizeof row)!=sizeof row)return 100;}return 0;}
