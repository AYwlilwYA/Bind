/* Actual C capability code compiled as C11, not interpreted by Bind and
   not a business workflow. Adapters have one verified signature. */
#include "bind_c_abi.h"
#include <stdlib.h>
#include <string.h>
#include <stdatomic.h>

/* Exact signed arithmetic at this boundary; no signed overflow UB. */
static int native_add(int64_t a,int64_t b,int64_t* out) {
    return __builtin_add_overflow(a,b,out)?BC_OVERFLOW:BC_OK;
}
typedef struct Pair { int64_t x; uint8_t enabled; int64_t y; } Pair;
static int native_pair(Pair p, Pair* out) {
    memset(out,0,sizeof *out);
    out->enabled=p.enabled;
    out->y=p.y;
    return native_add(p.x,p.enabled?p.y:0,&out->x);
}
static int native_reverse(const uint8_t* bytes,size_t n,uint8_t* out,size_t capacity,size_t* used) {
    if(n>capacity||(!bytes&&n)||(!out&&n))return BC_BAD_ARGUMENT;
    for(size_t i=0;i<n;++i)out[i]=bytes[n-i-1];
    *used=n;return BC_OK;
}
typedef struct Counter { int64_t n; } Counter;
static _Atomic size_t live_counters;
size_t bind_builtin_c_live_counters(void) { return atomic_load(&live_counters); }
static Counter* native_counter_new(int64_t n) {
    Counter* ptr=malloc(sizeof *ptr);if(ptr){ptr->n=n;atomic_fetch_add(&live_counters,1);}return ptr;
}
static int native_counter_add(Counter* ptr,int64_t delta,int64_t* out) {
    int rc=native_add(ptr->n,delta,out);if(rc==BC_OK)ptr->n=*out;return rc;
}
static void native_counter_destroy(void* ptr) { if(ptr){free(ptr);atomic_fetch_sub(&live_counters,1);} }

static int add_adapter(const BindCArg* a,size_t n,BindCResult* r) {
    if(n!=2||a[0].kind!=BC_I64||a[1].kind!=BC_I64||r->kind!=BC_I64)return BC_BAD_ARGUMENT;
    return native_add(a[0].number,a[1].number,&r->number);
}
static int pair_adapter(const BindCArg* a,size_t n,BindCResult* r) {
    if(n!=1||a[0].kind!=BC_STRUCT||a[0].size!=sizeof(Pair)||!a[0].data||
       r->kind!=BC_STRUCT||r->capacity<sizeof(Pair)||!r->data)return BC_BAD_ARGUMENT;
    Pair input,output;memcpy(&input,a[0].data,sizeof input);
    if(input.enabled>1)return BC_BAD_ARGUMENT;
    int rc=native_pair(input,&output);
    if(rc==BC_OK){memcpy(r->data,&output,sizeof output);r->size=sizeof output;}
    return rc;
}
static int reverse_adapter(const BindCArg* a,size_t n,BindCResult* r) {
    if(n!=1||a[0].kind!=BC_BYTES||r->kind!=BC_BYTES)return BC_BAD_ARGUMENT;
    return native_reverse(a[0].data,a[0].size,r->data,r->capacity,&r->size);
}
static int new_adapter(const BindCArg* a,size_t n,BindCResult* r) {
    if(n!=1||a[0].kind!=BC_I64||r->kind!=BC_HANDLE)return BC_BAD_ARGUMENT;
    r->handle=native_counter_new(a[0].number);
    return r->handle?BC_OK:BC_RESOURCE;
}
static int counter_add_adapter(const BindCArg* a,size_t n,BindCResult* r) {
    if(n!=2||a[0].kind!=BC_HANDLE||!a[0].handle||a[1].kind!=BC_I64||r->kind!=BC_I64)return BC_BAD_ARGUMENT;
    /* The registry owns/validates the opaque handle, never source JSON. */
    return native_counter_add((Counter*)a[0].handle,a[1].number,&r->number);
}
#define I64_T {BC_I64,NULL,0}
#define UNIT_T {BC_UNIT,NULL,0}
#define PAIR_T {BC_STRUCT,"BindC.Pair",0}
#define BYTES_T {BC_BYTES,NULL,65536}
#define COUNTER_T {BC_HANDLE,"BindC.Counter",0}
static const BindCPort add_ports[]={{"a",I64_T},{"b",I64_T}};
static const BindCPort pair_ports[]={{"value",PAIR_T}};
static const BindCPort reverse_ports[]={{"bytes",BYTES_T}};
static const BindCPort new_ports[]={{"initial",I64_T}};
static const BindCPort counter_add_ports[]={{"handle",COUNTER_T},{"delta",I64_T}};
static const BindCPort close_ports[]={{"handle",COUNTER_T}};
static const BindCField pair_fields[]={
    {"x",BC_I64,offsetof(Pair,x)},{"enabled",BC_BOOL,offsetof(Pair,enabled)},{"y",BC_I64,offsetof(Pair,y)}
};
static const BindCLayout layouts[]={{"BindC.Pair",sizeof(Pair),_Alignof(Pair),3,pair_fields}};
static const BindCResource resources[]={{"BindC.Counter",native_counter_destroy}};
static const BindCOperation operations[]={
    {"i64_add",2,add_ports,I64_T,0,add_adapter},
    {"pair_adjust",1,pair_ports,PAIR_T,0,pair_adapter},
    {"bytes_reverse",1,reverse_ports,BYTES_T,0,reverse_adapter},
    {"counter_new",1,new_ports,COUNTER_T,0,new_adapter},
    {"counter_add",2,counter_add_ports,I64_T,0,counter_add_adapter},
    {"counter_close",1,close_ports,UNIT_T,BC_RELEASE_HANDLE,NULL}
};
const BindCManifest bind_builtin_c_v1={
    BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),
    sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),
    sizeof(void*),sizeof(size_t),sizeof(int64_t),
    "BindC","1",1,layouts,1,resources,6,operations
};
