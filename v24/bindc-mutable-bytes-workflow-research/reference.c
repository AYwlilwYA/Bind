/* Own independent C caller of the ordinary mutable span, valid backing only. */
#include "scalars.h"
#include <stdio.h>
#include <stdint.h>
#include <string.h>
static int read4(uint32_t* x){
    uint8_t b[4];size_t n=fread(b,1,4,stdin);
    if(!n && feof(stdin))return 0;
    if(n!=4)return -1;
    *x=(uint32_t)b[0]|((uint32_t)b[1]<<8)|((uint32_t)b[2]<<16)|((uint32_t)b[3]<<24);
    return 1;
}
static int write4(uint32_t x){
    uint8_t b[4]={(uint8_t)x,(uint8_t)(x>>8),(uint8_t)(x>>16),(uint8_t)(x>>24)};
    return fwrite(b,1,4,stdout)==4;
}
int main(void){
    uint8_t data[4096+16];unsigned cases=0;
    for(;;){
        uint32_t n=0;int state=read4(&n);
        if(state==0)break;
        if(state<0||n>4096)return 2;
        memset(data,0xa5,sizeof data);
        if(fread(data,1,n,stdin)!=n)return 3;
        size_t used=own_compact_ascii_line(data,n);
        if(used>n)return 4;
        for(size_t i=n;i<sizeof data;++i)if(data[i]!=0xa5)return 5;
        if(!write4(n)||!write4((uint32_t)used)||fwrite(data,1,used,stdout)!=used)return 6;
        ++cases;
    }
    return cases==18&&fflush(stdout)==0&&!ferror(stdout)?0:7;
}
