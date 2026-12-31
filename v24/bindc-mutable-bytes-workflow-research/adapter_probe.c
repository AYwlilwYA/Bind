/* Actual compiled adapter direct boundary test, valid local backing only. */
#include "bind_c_abi.h"
#include <stdio.h>
#include <stdint.h>
#include <string.h>
extern const BindCManifest own_scalar_manifest;
static int read4(uint32_t* x){
    uint8_t b[4];size_t n=fread(b,1,4,stdin);
    if(!n&&feof(stdin))return 0;
    if(n!=4)return -1;
    *x=(uint32_t)b[0]|((uint32_t)b[1]<<8)|((uint32_t)b[2]<<16)|((uint32_t)b[3]<<24);
    return 1;
}
static int write4(uint32_t x){
    uint8_t b[4]={(uint8_t)x,(uint8_t)(x>>8),(uint8_t)(x>>16),(uint8_t)(x>>24)};
    return fwrite(b,1,4,stdout)==4;
}
static int bad(BindCInvoke fn, BindCArg a,size_t count,BindCResult r){
    uint8_t old[4096+16];memcpy(old,r.data,sizeof old);size_t old_size=r.size;
    int status=fn(&a,count,&r);
    return status==BC_BAD_ARGUMENT&&r.size==old_size&&memcmp(old,r.data,sizeof old)==0;
}
int main(void){
    if(own_scalar_manifest.operation_count!=1)return 1;
    BindCInvoke fn=own_scalar_manifest.operations[0].invoke;
    uint8_t in[4096+16],old[4096+16],out[4096+16];unsigned cases=0;
    for(;;){
        uint32_t n=0;int state=read4(&n);if(state==0)break;if(state<0||n>4096)return 2;
        memset(in,0xa5,sizeof in);memset(out,0x3c,sizeof out);
        if(fread(in,1,n,stdin)!=n)return 3;
        memcpy(old,in,sizeof old);
        BindCArg a={BC_BYTES,0,in,n,NULL};BindCResult r={BC_BYTES,0,out,4096,0,NULL};
        if(fn(&a,1,&r)!=BC_OK||r.size>n||r.data!=out||r.capacity!=4096||memcmp(in,old,sizeof in)!=0)return 4;
        for(size_t i=r.size;i<sizeof out;++i)if(out[i]!=0x3c)return 5;
        if(!write4(n)||!write4((uint32_t)r.size)||fwrite(out,1,r.size,stdout)!=r.size)return 6;
        ++cases;
    }
    memset(in,0xa5,sizeof in);memset(out,0x3c,sizeof out);
    BindCArg a={BC_BYTES,0,in,1,NULL};BindCResult r={BC_BYTES,0,out,4096,99,NULL};
    if(!bad(fn,a,0,r))return 7;
    a.kind=BC_I64;if(!bad(fn,a,1,r))return 8;a.kind=BC_BYTES;
    r.kind=BC_I64;if(!bad(fn,a,1,r))return 9;r.kind=BC_BYTES;
    r.capacity=0;if(!bad(fn,a,1,r))return 10;r.capacity=4096;
    a.size=4097;if(!bad(fn,a,1,r))return 11;
    return cases==18&&fflush(stdout)==0&&!ferror(stdout)?0:12;
}
