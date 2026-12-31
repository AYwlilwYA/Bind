/* Test-only no-libc caller, NOT generated Bind program logic. */
typedef unsigned int U32;
typedef unsigned long long U64;
_Static_assert(sizeof(U32)==4 && sizeof(U64)==8,"carrier sizes");
#include "entry.h"
extern U32 ENTRY(U64 *, U32 *, U64,U64,U64,U64,U64,U64,U64);
extern long emit_record(const void *, unsigned long);
#define S 0xd00df00d11223344ULL
struct Row { U64 a[7]; U32 fuel,status; U64 out; U32 exact_fuel; };
#define F 15000000u
#define UNCHECKED_FUEL 0xffffffffu
static const struct Row rows[]={
 {{3,4294967292ULL,17,18446744073709551614ULL,29,1,11},F,0,29,UNCHECKED_FUEL},
 {{3,4294967292ULL,17,18446744073709551614ULL,29,0,11},F,0,26,UNCHECKED_FUEL},
 {{3,8589934588ULL,17,18446744073709551614ULL,29,1,11},F,3,S,F},
 {{259,4294967292ULL,17,18446744073709551614ULL,29,1,11},F,3,S,F},
 {{3,4294967292ULL,17,18446744073709551614ULL,29,2,11},F,3,S,F},
 {{3,4294967292ULL,17,18446744073709551614ULL,29,1,11},0,2,S,0},
 {{3,4294967292ULL,17,18446744073709551614ULL,29,1,11},1,2,S,0},
 {{3,4294967292ULL,17,18446744073709551614ULL,29,1,11},8,2,S,0}
};
int verify(void) {
 for (unsigned i=0;i<sizeof(rows)/sizeof(rows[0]);++i) {
  const struct Row *r=&rows[i]; U64 out=S; U32 fuel=r->fuel;
  U32 status=ENTRY(&out,&fuel,r->a[0],r->a[1],r->a[2],r->a[3],r->a[4],r->a[5],r->a[6]);
  U64 actual[4]={i,status,out,fuel};
  if(emit_record(actual,sizeof actual)!=sizeof actual) return 100;
  if(status!=r->status || out!=r->out || (r->exact_fuel!=UNCHECKED_FUEL && fuel!=r->exact_fuel) || fuel>r->fuel) return i+1;
 }
 return 0;
}
