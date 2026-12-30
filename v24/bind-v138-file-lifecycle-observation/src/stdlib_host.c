/* Linux trusted static provider. Business algorithms remain in Bind.Std.
   No graph path, raw descriptor, raw pointer, arbitrary symbol, network, or
   implicit capability grant. Host preopens regular file endpoints. */
#define _GNU_SOURCE
#include "stdlib_host.h"
#include "file_lifecycle.h"
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <sys/random.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

static pthread_mutex_t configuration_lock=PTHREAD_MUTEX_INITIALIZER;
static int lifecycle=0; /* 0 unconfigured, 1 configured, 2 permanently closed */
static int input=-1,output=-1;
/* Only the exact synchronous one-input/one-output CLI path can enable this.
   Fixed storage, no allocation, no raw fd or path in the record. All provider
   record calls remain under existing configuration lock. */
#define BFL_LIMIT 2048u
static BindFileLifecycleEvent bfl_rows[BFL_LIMIT];
static unsigned bfl_on,bfl_n,bfl_bad,bfl_next;
static uint32_t bfl_in_parent,bfl_out_parent,bfl_input,bfl_output;
void bind_bfl_begin(void){bfl_on=1;bfl_n=bfl_bad=bfl_next=0;bfl_in_parent=bfl_out_parent=bfl_input=bfl_output=0;}
int bind_bfl_enabled(void){return bfl_on!=0;}
void bind_bfl_incomplete(void){if(bfl_on)bfl_bad=1;}
static void bfl_add(unsigned kind,unsigned role,uint32_t id,uint32_t parent,int ok,uint64_t bytes){
 if(!bfl_on)return;
 if(bfl_n>=BFL_LIMIT){bfl_bad=1;return;}
 bfl_rows[bfl_n]=(BindFileLifecycleEvent){bfl_n+1,id,parent,kind,role,ok!=0,bytes};++bfl_n;
}
uint32_t bind_bfl_acquire(unsigned kind,unsigned role,uint32_t parent,int success){
 if(!bfl_on)return 0;
 if(kind==BFL_DUP&&!parent)bfl_bad=1;
 uint32_t id=0;if(success){if(bfl_next>=BFL_LIMIT){bfl_bad=1;return 0;}id=++bfl_next;}
 bfl_add(kind,role,id,parent,success,0);return id;
}
void bind_bfl_parents(uint32_t in,uint32_t out){if(bfl_on){bfl_in_parent=in;bfl_out_parent=out;if(!in||!out)bfl_bad=1;}}
void bind_bfl_event(unsigned kind,unsigned role,uint32_t id,int success,uint64_t bytes){
 if(bfl_on&&!id&&kind!=BFL_RETURN)bfl_bad=1;
 bfl_add(kind,role,id,0,success,bytes);
}
int bind_bfl_close(int fd,unsigned role,uint32_t id){
 int rc=close(fd);int saved=errno;
 bind_bfl_event(BFL_CLOSE,role,id,rc==0,0);errno=saved;return rc;
}
unsigned bind_bfl_count(void){return bfl_n;}
int bind_bfl_complete(void){return bfl_on&&!bfl_bad;}
int bind_bfl_get(unsigned i,BindFileLifecycleEvent*out){if(!out||i>=bfl_n)return 0;*out=bfl_rows[i];return 1;}
static int pair_inputs[2]={-1,-1};
static int pair_transaction;
static uint64_t pair_calls[2],pair_bytes[2];
static _Atomic size_t live_streams;
size_t bind_std_host_live_streams(void){return atomic_load(&live_streams);}
static int dup_regular(int fd,int writing){
    struct stat info;
    int mode;
    if(fd<0)return -1;
    if(fstat(fd,&info)!=0||!S_ISREG(info.st_mode))return -1;
    mode=fcntl(fd,F_GETFL);
    if(mode<0||(mode&O_PATH)||((mode&O_ACCMODE)==(writing?O_RDONLY:O_WRONLY)))return -1;
    return fcntl(fd,F_DUPFD_CLOEXEC,0);
}
int bind_std_host_configure(int in,int out){
    if(in< -1||out< -1)return BC_BAD_ARGUMENT;
    pthread_mutex_lock(&configuration_lock);
    if(lifecycle!=0){pthread_mutex_unlock(&configuration_lock);return BC_BAD_ARGUMENT;}
    int rd=in<0?-1:dup_regular(in,0);
    if(in>=0&&bind_bfl_enabled())bfl_input=bind_bfl_acquire(BFL_DUP,BFL_PROVIDER_INPUT,bfl_in_parent,rd>=0);
    int wr=out<0?-1:dup_regular(out,1);
    if(out>=0&&bind_bfl_enabled())bfl_output=bind_bfl_acquire(BFL_DUP,BFL_PROVIDER_OUTPUT,bfl_out_parent,wr>=0);
    if((in>=0&&rd<0)||(out>=0&&wr<0)){
        if(rd>=0){if(bind_bfl_enabled())bind_bfl_close(rd,BFL_PROVIDER_INPUT,bfl_input);else close(rd);}
        if(wr>=0){if(bind_bfl_enabled())bind_bfl_close(wr,BFL_PROVIDER_OUTPUT,bfl_output);else close(wr);}
        pthread_mutex_unlock(&configuration_lock);
        return BC_BAD_ARGUMENT;
    }
    input=rd;output=wr;lifecycle=1;
    pthread_mutex_unlock(&configuration_lock);
    return BC_OK;
}
void bind_std_host_shutdown(void){
    pthread_mutex_lock(&configuration_lock);
    if(input>=0){if(bind_bfl_enabled())bind_bfl_close(input,BFL_PROVIDER_INPUT,bfl_input);else close(input);}
    for(unsigned i=0;i<2;++i){if(pair_inputs[i]>=0)close(pair_inputs[i]);pair_inputs[i]=-1;}
    if(output>=0){if(bind_bfl_enabled())bind_bfl_close(output,BFL_PROVIDER_OUTPUT,bfl_output);else close(output);}
    input=output=-1;lifecycle=2;
    pthread_mutex_unlock(&configuration_lock);
}
static int configured(void){
    pthread_mutex_lock(&configuration_lock);int yes=lifecycle==1;pthread_mutex_unlock(&configuration_lock);return yes;
}
typedef struct Stream {int fd; int writing;} Stream;
static void destroy_stream(void* ptr){
    if(ptr){Stream* s=ptr;close(s->fd);free(s);atomic_fetch_sub(&live_streams,1);}
}
static int acquire(int writing,size_t n,BindCResult* r){
    if(n!=0||r->kind!=BC_HANDLE)return BC_BAD_ARGUMENT;
    pthread_mutex_lock(&configuration_lock);
    int endpoint=writing?output:input;
    int fd=(lifecycle==1&&endpoint>=0)?fcntl(endpoint,F_DUPFD_CLOEXEC,0):-1;
    pthread_mutex_unlock(&configuration_lock);
    if(fd<0)return BC_FAILED;
    Stream* s=malloc(sizeof *s);
    if(!s){close(fd);return BC_RESOURCE;}
    s->fd=fd;s->writing=writing;r->handle=s;atomic_fetch_add(&live_streams,1);return BC_OK;
}
static int acquire_input(const BindCArg* a,size_t n,BindCResult* r){(void)a;return acquire(0,n,r);}
static int acquire_output(const BindCArg* a,size_t n,BindCResult* r){(void)a;return acquire(1,n,r);}
static int read_stream(const BindCArg* a,size_t n,BindCResult* r){
    if(n!=2||a[0].kind!=BC_HANDLE||!a[0].handle||a[1].kind!=BC_I64||r->kind!=BC_BYTES||!r->data||
       a[1].number<=0||a[1].number>65536||(uint64_t)a[1].number>r->capacity||!configured())return BC_BAD_ARGUMENT;
    Stream* s=a[0].handle;if(s->writing)return BC_BAD_ARGUMENT;
    ssize_t got;do{got=read(s->fd,r->data,(size_t)a[1].number);}while(got<0&&errno==EINTR);
    if(got<0)return BC_FAILED;
    r->size=(size_t)got;return BC_OK;
}
static int write_stream(const BindCArg* a,size_t n,BindCResult* r){
    if(n!=2||a[0].kind!=BC_HANDLE||!a[0].handle||a[1].kind!=BC_BYTES||r->kind!=BC_I64||
       a[1].size>65536||(!a[1].data&&a[1].size)||!configured())return BC_BAD_ARGUMENT;
    Stream* s=a[0].handle;if(!s->writing)return BC_BAD_ARGUMENT;
    size_t used=0;
    while(used<a[1].size){
        ssize_t done=write(s->fd,a[1].data+used,a[1].size-used);
        if(done<0&&errno==EINTR)continue;
        if(done<=0)return BC_FAILED; /* partial external output may exist */
        used+=(size_t)done;
    }
    r->number=(int64_t)used;return BC_OK;
}
static int clock_ms(clockid_t id,size_t n,BindCResult* r){
    if(n!=0||r->kind!=BC_I64||!configured())return BC_BAD_ARGUMENT;
    struct timespec t;if(clock_gettime(id,&t)!=0)return BC_FAILED;
    if(t.tv_sec<0||(uint64_t)t.tv_sec>(uint64_t)INT64_MAX/1000)return BC_OVERFLOW;
    int64_t m=(int64_t)t.tv_sec*1000;
    int64_t millis=t.tv_nsec/1000000;
    if(m>INT64_MAX-millis)return BC_OVERFLOW;
    r->number=m+millis;return BC_OK;
}
static int mono(const BindCArg* a,size_t n,BindCResult* r){(void)a;return clock_ms(CLOCK_MONOTONIC,n,r);}
static int wall(const BindCArg* a,size_t n,BindCResult* r){(void)a;return clock_ms(CLOCK_REALTIME,n,r);}
static int os_bytes(const BindCArg* a,size_t n,BindCResult* r){
    if(n!=1||a[0].kind!=BC_I64||a[0].number<0||a[0].number>65536||r->kind!=BC_BYTES||
       (uint64_t)a[0].number>r->capacity||(!r->data&&a[0].number)||!configured())return BC_BAD_ARGUMENT;
    size_t need=(size_t)a[0].number,used=0;
    while(used<need){
        ssize_t got=getrandom(r->data+used,need-used,0);
        if(got<0&&errno==EINTR)continue;
        if(got<=0)return BC_FAILED;
        used+=(size_t)got;
    }
    r->size=used;return BC_OK;
}
#define UNIT_T {BC_UNIT,NULL,0}
#define I64_T {BC_I64,NULL,0}
#define BYTES_T {BC_BYTES,NULL,65536}
#define STREAM_T {BC_HANDLE,"Bind.StdHost.Stream",0}
static const BindCPort read_ports[]={{"handle",STREAM_T},{"max",I64_T}};
static const BindCPort write_ports[]={{"handle",STREAM_T},{"bytes",BYTES_T}};
static const BindCPort close_ports[]={{"handle",STREAM_T}};
static const BindCPort random_ports[]={{"count",I64_T}};
static const BindCResource resources[]={{"Bind.StdHost.Stream",destroy_stream}};
static const BindCOperation operations[]={
    {"input",0,NULL,STREAM_T,0,acquire_input},{"output",0,NULL,STREAM_T,0,acquire_output},
    {"read",2,read_ports,BYTES_T,0,read_stream},{"write",2,write_ports,I64_T,0,write_stream},
    {"close",1,close_ports,UNIT_T,BC_RELEASE_HANDLE,NULL},
    {"monotonic_ms",0,NULL,I64_T,0,mono},{"wall_ms",0,NULL,I64_T,0,wall},
    {"os_bytes",1,random_ports,BYTES_T,0,os_bytes}
};
const BindCManifest bind_std_host_v1={
    BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),
    sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),
    "Bind.StdHost","1",0,NULL,1,resources,8,operations
};
/* New narrower provider: one host-owned cursor, no graph handle or path.
 * Existing stdlib-local API and capabilities are unchanged. The new
 * manifest only exposes read_next, never output, time, entropy or close. */
static uint64_t readonly_calls,readonly_bytes;
static int stream_transaction;
static int readonly_next(const BindCArg*a,size_t n,BindCResult*r){
    if(!a||n!=1||a[0].kind!=BC_I64||a[0].number<1||a[0].number>4096||
       !r||r->kind!=BC_BYTES||!r->data||r->size||(uint64_t)a[0].number>r->capacity)return BC_BAD_ARGUMENT;
    pthread_mutex_lock(&configuration_lock);
    int out=BC_FAILED;
    if(lifecycle==1&&input>=0&&(output<0||stream_transaction)){
        ssize_t got;do{got=read(input,r->data,(size_t)a[0].number);}while(got<0&&errno==EINTR);
        if(bind_bfl_enabled())bind_bfl_event(BFL_READ,BFL_PROVIDER_INPUT,bfl_input,got>=0,got>=0?(uint64_t)got:0);
        if(got>=0){r->size=(size_t)got;++readonly_calls;readonly_bytes+=(uint64_t)got;out=BC_OK;}
    }
    pthread_mutex_unlock(&configuration_lock);return out;
}
uint64_t bind_std_input_stats(unsigned which){
    pthread_mutex_lock(&configuration_lock);uint64_t n=which?readonly_bytes:readonly_calls;
    pthread_mutex_unlock(&configuration_lock);return n;
}
static const BindCPort readonly_ports[]={{"max",I64_T}};
static const BindCOperation readonly_ops[]={{"read_next",1,readonly_ports,{BC_BYTES,NULL,4096},0,readonly_next}};
const BindCManifest bind_std_input_v1={
    BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),
    sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),
    sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.StdInput","1",0,NULL,0,NULL,1,readonly_ops
};
/* The launcher owns an anonymous regular staging inode, not a graph path. */
static uint64_t staged_calls,staged_bytes;
int bind_std_stream_configure(int in,int out){
 if(out<0)return BC_BAD_ARGUMENT;
 int status=bind_std_host_configure(in,out);
 if(status==BC_OK){pthread_mutex_lock(&configuration_lock);stream_transaction=1;pthread_mutex_unlock(&configuration_lock);}
 return status;
}
static int write_next(const BindCArg*a,size_t n,BindCResult*r){
 if(!a||n!=1||a[0].kind!=BC_BYTES||a[0].size>4096||(!a[0].data&&a[0].size)||!r||r->kind!=BC_I64)return BC_BAD_ARGUMENT;
 pthread_mutex_lock(&configuration_lock);
 int status=BC_FAILED;size_t used=0;
 if(lifecycle==1&&stream_transaction&&output>=0){
  while(used<a[0].size){ssize_t done=write(output,a[0].data+used,a[0].size-used);if(done<0&&errno==EINTR)continue;if(bind_bfl_enabled())bind_bfl_event(BFL_WRITE,BFL_PROVIDER_OUTPUT,bfl_output,done>0,done>0?(uint64_t)done:0);if(done<=0)break;used+=(size_t)done;staged_bytes+=(uint64_t)done;}
  if(used==a[0].size){r->number=(int64_t)used;++staged_calls;status=BC_OK;}
 }
 pthread_mutex_unlock(&configuration_lock);return status;
}
uint64_t bind_std_output_stats(unsigned which){pthread_mutex_lock(&configuration_lock);uint64_t n=which?staged_bytes:staged_calls;pthread_mutex_unlock(&configuration_lock);return n;}
static const BindCPort output_ports[]={{"bytes",{BC_BYTES,NULL,4096}}};
static const BindCOperation output_ops[]={{"write_next",1,output_ports,I64_T,0,write_next}};
const BindCManifest bind_std_output_v1={BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.StdOutput","1",0,NULL,0,NULL,1,output_ops};

/* New exact pair provider: two sealed, separately captured readable fds.
 * Original one-input and output capability ABI/manifests unchanged. */
int bind_std_pair_stream_configure(int first,int second,int out){
 if(first<0||second<0||out<0)return BC_BAD_ARGUMENT;
 pthread_mutex_lock(&configuration_lock);
 if(lifecycle!=0){pthread_mutex_unlock(&configuration_lock);return BC_BAD_ARGUMENT;}
 int a=dup_regular(first,0),b=dup_regular(second,0),w=dup_regular(out,1);
 if(a<0||b<0||w<0){if(a>=0)close(a);if(b>=0)close(b);if(w>=0)close(w);pthread_mutex_unlock(&configuration_lock);return BC_BAD_ARGUMENT;}
 struct stat sa,sb;
 const int seals=F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL;
 const int as=fcntl(a,F_GET_SEALS),bs=fcntl(b,F_GET_SEALS);
 if(fstat(a,&sa)||fstat(b,&sb)||(sa.st_dev==sb.st_dev&&sa.st_ino==sb.st_ino)||as<0||bs<0||(as&seals)!=seals||(bs&seals)!=seals){close(a);close(b);close(w);pthread_mutex_unlock(&configuration_lock);return BC_BAD_ARGUMENT;}
 pair_inputs[0]=a;pair_inputs[1]=b;output=w;pair_transaction=stream_transaction=1;lifecycle=1;
 pthread_mutex_unlock(&configuration_lock);return BC_OK;
}
static int pair_next(unsigned slot,const BindCArg*a,size_t n,BindCResult*r){
 if(slot>=2||!a||n!=1||a[0].kind!=BC_I64||a[0].number<1||a[0].number>4096||!r||r->kind!=BC_BYTES||!r->data||r->size||(uint64_t)a[0].number>r->capacity)return BC_BAD_ARGUMENT;
 pthread_mutex_lock(&configuration_lock);
 int status=BC_FAILED;
 if(lifecycle==1&&pair_transaction&&pair_inputs[slot]>=0){
  ssize_t got;do{got=read(pair_inputs[slot],r->data,(size_t)a[0].number);}while(got<0&&errno==EINTR);
  if(got>=0){r->size=(size_t)got;++pair_calls[slot];pair_bytes[slot]+=(uint64_t)got;status=BC_OK;}
 }
 pthread_mutex_unlock(&configuration_lock);return status;
}
static int pair_first(const BindCArg*a,size_t n,BindCResult*r){return pair_next(0,a,n,r);}
static int pair_second(const BindCArg*a,size_t n,BindCResult*r){return pair_next(1,a,n,r);}
uint64_t bind_std_pair_input_stats(unsigned slot,unsigned which){
 if(slot>=2)return 0;
 pthread_mutex_lock(&configuration_lock);uint64_t n=which?pair_bytes[slot]:pair_calls[slot];pthread_mutex_unlock(&configuration_lock);return n;
}
static const BindCOperation pair_ops[]={{"read_first",1,readonly_ports,{BC_BYTES,NULL,4096},0,pair_first},{"read_second",1,readonly_ports,{BC_BYTES,NULL,4096},0,pair_second}};
const BindCManifest bind_std_input_pair_v1={BIND_C_MAGIC,BIND_C_ABI_VERSION,UINT32_C(0x01020304),sizeof(BindCManifest),sizeof(BindCArg),sizeof(BindCResult),sizeof(void*),sizeof(size_t),sizeof(int64_t),"Bind.StdInputPair","1",0,NULL,0,NULL,2,pair_ops};
