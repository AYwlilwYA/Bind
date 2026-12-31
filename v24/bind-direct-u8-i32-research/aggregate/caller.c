/* Own independent test caller only; program body is direct Bind object. */
typedef unsigned int U32;
typedef unsigned long long U64;
_Static_assert(sizeof(U32)==4 && sizeof(U64)==8,"carriers");
#include "entry.h"
extern U32 ENTRY(U64*,U32*,U64,U64,U64,U64,U64,U64);
extern long emit_record(const void*,unsigned long);
#define SENT 0xd00df00d11223344ULL
struct Row { U64 a[6]; U32 status; U64 out; };
static const struct Row rows[]={
 {{0ULL,0ULL,254ULL,0ULL,1ULL,0ULL},0,255ULL},
 {{0ULL,0ULL,255ULL,0ULL,1ULL,0ULL},1,14991902673498944324ULL},
 {{2147483648ULL,4294967295ULL,0ULL,0ULL,0ULL,1ULL},1,14991902673498944324ULL},
 {{1ULL,0ULL,0ULL,0ULL,0ULL,1ULL},4,14991902673498944324ULL},
 {{4294967289ULL,2ULL,0ULL,0ULL,0ULL,1ULL},0,18446744073709551613ULL},
 {{2147483648ULL,4294967295ULL,0ULL,0ULL,0ULL,2ULL},0,0ULL},
 {{0ULL,0ULL,129ULL,1ULL,0ULL,3ULL},0,2ULL},
 {{0ULL,0ULL,255ULL,8ULL,0ULL,3ULL},5,14991902673498944324ULL},
 {{0ULL,0ULL,1ULL,4294967295ULL,0ULL,3ULL},5,14991902673498944324ULL},
 {{4294967295ULL,0ULL,0ULL,0ULL,0ULL,4ULL},1,14991902673498944324ULL},
 {{255ULL,0ULL,0ULL,0ULL,0ULL,4ULL},0,255ULL},
 {{4294967295ULL,0ULL,0ULL,0ULL,0ULL,5ULL},0,255ULL},
 {{2147483647ULL,1ULL,0ULL,0ULL,0ULL,6ULL},1,14991902673498944324ULL},
 {{4294967295ULL,1ULL,0ULL,0ULL,0ULL,6ULL},0,0ULL},
};
int verify(void) {
 for(unsigned i=0;i<sizeof(rows)/sizeof(rows[0]);++i) {
  const struct Row *r=&rows[i]; U64 out=SENT; U32 fuel=15000000u;
  U32 status=ENTRY(&out,&fuel,r->a[0],r->a[1],r->a[2],r->a[3],r->a[4],r->a[5]);
  U64 observed[4]={i,status,out,fuel};
  if(emit_record(observed,sizeof observed)!=sizeof observed)return 100;
  if(status!=r->status||out!=r->out||fuel>=15000000u)return i+1;
 }
 return 0;
}
