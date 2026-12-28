/* Fixed stdout capability. No pointer, file descriptor, format string or
 * executable text is selected by the Bind graph. C ABI carries UTF-8 bytes. */
#include "console_provider.h"
#include <unistd.h>
#include <errno.h>
#include <stdint.h>

static int valid_utf8(const uint8_t* p,size_t n){
    size_t i=0;
    while(i<n){
        const uint8_t c=p[i++];
        if(c<=0x7f)continue;
        unsigned more;uint32_t cp,min;
        if(c>=0xc2&&c<=0xdf){more=1;cp=c&31;min=0x80;}
        else if(c>=0xe0&&c<=0xef){more=2;cp=c&15;min=0x800;}
        else if(c>=0xf0&&c<=0xf4){more=3;cp=c&7;min=0x10000;}
        else return 0;
        if(more>n-i)return 0;
        while(more--){const uint8_t d=p[i++];if((d&0xc0)!=0x80)return 0;cp=(cp<<6)|(d&63);}
        if(cp<min||cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff))return 0;
    }
    return 1;
}
static int write_stdout(const uint8_t* p,size_t n){
    while(n){
        ssize_t w=write(STDOUT_FILENO,p,n);
        if(w<0&&errno==EINTR)continue;
        if(w<=0)return BC_FAILED;
        p+=(size_t)w;n-=(size_t)w;
    }
    return BC_OK;
}
int bind_console_println_adapter(const BindCArg* a,size_t n,BindCResult* r){
    if(n!=1||a[0].kind!=BC_BYTES||r->kind!=BC_UNIT||a[0].size>65536||(!a[0].data&&a[0].size))return BC_BAD_ARGUMENT;
    const uint8_t newline='\n';
    if(!valid_utf8(a[0].data,a[0].size))return BC_BAD_ARGUMENT;
    int rc=write_stdout(a[0].data,a[0].size);if(rc!=BC_OK)return rc;
    return write_stdout(&newline,1);
}
#define BYTES_T {BC_BYTES,NULL,65536}
#define UNIT_T {BC_UNIT,NULL,0}
static const BindCPort ports[]={{"bytes",BYTES_T}};
static const BindCOperation operations[]={{"println_utf8",1,ports,UNIT_T,0,bind_console_println_adapter}};
const BindCManifest bind_console_v1={
    BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),
    sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),
    sizeof(void*),sizeof(size_t),sizeof(int64_t),
    "Bind.Console","1",0,NULL,0,NULL,1,operations
};
