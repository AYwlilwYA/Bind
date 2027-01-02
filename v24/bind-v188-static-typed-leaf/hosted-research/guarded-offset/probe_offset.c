#include "offset_scan.c"
#include <stdio.h>
#include <inttypes.h>
int main(void){
 size_t n;unsigned x;uint8_t p[64];
 while(scanf("%zu",&n)==1){
  if(n>64)return 2;
  for(size_t i=0;i<n;i++){if(scanf("%u",&x)!=1||x>255)return 2;p[i]=(uint8_t)x;}
  printf("%" PRIu64 "\n",offset_scan(p,n));
 }
 return 0;
}
