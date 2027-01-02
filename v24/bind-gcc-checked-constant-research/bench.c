/* Timing harness common to all four dynamically resolved function pointers.
 * Fixed mixed ordinary, overflow and fuel-exhaustion batch; no inlining the
 * tested function into the harness, same data and consumed checksum. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <dlfcn.h>
#include <time.h>
#include <inttypes.h>
#include <string.h>
typedef uint32_t (*entry)(uint64_t*,volatile uint32_t*,uint64_t,uint64_t);
typedef struct {uint64_t a,b;uint32_t budget;} Case;
static Case cases[4096];
static volatile uint64_t sink;
static uint64_t ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))abort();return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static uint64_t batch(entry f,unsigned rounds){
 uint64_t hash=0;
 for(unsigned j=0;j<rounds;j++)for(unsigned i=0;i<4096;i++){
  uint64_t out=UINT64_C(0x1122334455667788);uint32_t fuel=cases[i].budget;
  uint32_t status=f(&out,&fuel,cases[i].a,cases[i].b);
  hash=(hash*UINT64_C(0x9e3779b185ebca87))^out^((uint64_t)status<<37)^fuel;
 }
 sink=hash;return hash;
}
int main(int argc,char**argv){
 if(argc!=5)return 1;
 entry f[4];void *handles[4];const char* names[]={"Bind-O0","Bind-O2","GCC-O0","GCC-O2"};
 for(unsigned i=0;i<4;i++){
  handles[i]=dlopen(argv[i+1],RTLD_NOW|RTLD_LOCAL);if(!handles[i])return 2;
  void *symbol=dlsym(handles[i],i<2?"bind_0d6e4079e36703ebd37c0072":"c_entry");if(!symbol||sizeof(symbol)!=sizeof(f[i]))return 3;memcpy(&f[i],&symbol,sizeof(symbol));
 }
 uint64_t s=UINT64_C(0x8fc19da972345678);
 for(unsigned i=0;i<4096;i++){
  s=s*UINT64_C(6364136223846793005)+1;
  uint64_t a=(s>>16)%1000000,b=(s>>32)%1000000;
  if(i&1)a=0-a;
  if(i&2)b=0-b;
  if(i%8==0){a=INT64_MAX;b=1;}
  if(i%8==1){a=INT64_MAX/2;b=0;}
  if(i%8==2){a=(uint64_t)INT64_MIN/2+1;b=0;}
  cases[i]=(Case){a,b,i%8==3?(uint32_t)(s%31):40};
 }
 /* Validate every actual case against both implementations before timing. */
 for(unsigned i=0;i<4096;i++){
  uint64_t want=0x1122334455667788;uint32_t fuel=cases[i].budget;
  uint32_t status=f[0](&want,&fuel,cases[i].a,cases[i].b);
  for(unsigned j=1;j<4;j++){
   uint64_t out=0x1122334455667788;uint32_t left=cases[i].budget;
   uint32_t z=f[j](&out,&left,cases[i].a,cases[i].b);
   if(want!=out||fuel!=left||status!=z)return 4;
  }
 }
 uint64_t expected=batch(f[0],128);for(unsigned i=1;i<4;i++)if(batch(f[i],128)!=expected)return 5;
 /* Cyclic and reversed order, eight paired samples, 4096*128 calls each. */
 for(unsigned r=0;r<8;r++)for(unsigned k=0;k<4;k++){
  unsigned j=(r&1)?(r+3-k)%4:(r+k)%4;
  uint64_t lo=ns(),z=batch(f[j],128),hi=ns();
  /* Expected checksum is independently checked at same batch count once
     outside the timing section, using each actual variant. */
  if(z!=expected)return 6;
  printf("%u,%s,%" PRIu64 ",%" PRIx64 "\n",r,names[j],hi-lo,z);
 }
 for(unsigned i=0;i<4;i++)dlclose(handles[i]);
 return 0;
}
