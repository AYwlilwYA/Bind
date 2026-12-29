#define _GNU_SOURCE
#include "bind_c_abi.h"
#include "sqlite3_opaque_api_cut.h"
#include <dlfcn.h>
#include <pthread.h>
#include <stdint.h>
#include <stddef.h>
#include <limits.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <stdbool.h>

_Static_assert(sizeof(void*)==8&&sizeof(size_t)==8&&sizeof(sqlite3_int64)==8&&sizeof(sqlite3_uint64)==8,"Linux AMD64 LP64 only");
_Static_assert(LLONG_MIN == -LLONG_MAX-1,"two's complement required");

#define LIB_PATH "/usr/lib/x86_64-linux-gnu/libsqlite3.so.0.8.6"
#define LIB_SHA "317d80bf5d592f98a71e14d2330591d6a339f631f37c5977835af748a1f26715"
#define LIB_SOURCE "2024-08-13 09:16:08 c9c2ab54ba1f5f46360f1b4f35d849cd3f080e6fc2b6c60e91b16c63f69aalt1"
#define SQL_MAX 8192u
#define PARAM_MAX 16384u
#define RESULT_MAX 65536u
#define CELL_MAX 65536u
#define COL_MAX 32u
#define ROW_MAX 32u
#define ARGS_MAX 32u
#define HANDLE_MAX 16u
#define PROGRESS_INTERVAL 100
#define PROGRESS_MAX 1000u

struct Api {
#define SLOT(ret,name,args) ret (*name) args;
    BIND_SQLITE_API(SLOT)
#undef SLOT
};
static struct Api api;
static void *library;
static int sealed_fd=-1;
static uint64_t opened_total,released_total; /* Process-lifetime trusted provider library. Never unload while a resource may exist. */
static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
typedef struct Db { sqlite3 *sql; struct Db *next; int internal_tx; int poisoned; unsigned progress; } Db;
static Db *live;
static size_t live_count,close_failures;
typedef struct ExecResult { int64_t sqlite_code,changes; } ExecResult;
typedef struct Cell { uint8_t tag; uint64_t bits; const uint8_t *bytes; size_t size; } Cell;
typedef struct Params { size_t n; Cell values[ARGS_MAX]; } Params;
typedef struct Writer { uint8_t *p; size_t n,cap; } Writer;

/* Existing shared SHA-256 digest bridge (historical Java export name;
 * implementation is the ordinary bind::sha256_bytes, no JVM involved).
 * Use exact existing compiled object, not a new crypto algorithm. */
extern bool bind_java_match_sha256(const void*,size_t,const char*);

/* Open only the immutable trusted platform path, copy bytes to a private
 * sealed memory FD, hash the actual immutable image before dlopen, and pin
 * its inode for every resolved symbol. No graph path or symbols. */
static int verified_image(void){
    int fd=-1,out=-1;void*map=MAP_FAILED;struct stat st;
    fd=open(LIB_PATH,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0||fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size<=0||st.st_size>16*1024*1024)goto fail;
    off_t expected=st.st_size;
    out=memfd_create("bind-db-verified-sqlite",MFD_CLOEXEC|MFD_ALLOW_SEALING);
    if(out<0)goto fail;
    uint8_t b[65536];off_t copied=0;
    while(copied<expected){
        size_t count=(size_t)(expected-copied);if(count>sizeof b)count=sizeof b;
        ssize_t n=read(fd,b,count);if(n<0&&errno==EINTR)continue;if(n<=0)goto fail;
        size_t pos=0;while(pos<(size_t)n){
            ssize_t w=write(out,b+pos,(size_t)n-pos);if(w<0&&errno==EINTR)continue;if(w<=0)goto fail;pos+=(size_t)w;
        }
        copied+=n;
    }
    ssize_t last;do{last=read(fd,b,1);}while(last<0&&errno==EINTR);
    if(last!=0)goto fail;
    close(fd);fd=-1;
    if(fstat(out,&st)||st.st_size!=expected)goto fail;
    const int seals=F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL;
    if(fcntl(out,F_ADD_SEALS,seals)<0)goto fail;
    int got=fcntl(out,F_GET_SEALS);if(got<0||(got&seals)!=seals)goto fail;
    map=mmap(NULL,(size_t)expected,PROT_READ,MAP_SHARED,out,0);if(map==MAP_FAILED)goto fail;
    bool matches=bind_java_match_sha256(map,(size_t)expected,LIB_SHA);
    munmap(map,(size_t)expected);map=MAP_FAILED;
    if(!matches)goto fail;
    return out;
fail:
    if(map!=MAP_FAILED)munmap(map,(size_t)st.st_size);
    if(fd>=0)close(fd);
    if(out>=0)close(out);
    return -1;
}
static int symbol_in_image(void*v,int fd){
    Dl_info info;struct stat expected,actual;
    return v&&dladdr(v,&info)&&info.dli_fname&&!fstat(fd,&expected)&&!stat(info.dli_fname,&actual)&&
           expected.st_dev==actual.st_dev&&expected.st_ino==actual.st_ino;
}
static int load_api(void) {
    if(library)return 1;
    int fd=verified_image();if(fd<0)return 0;
    char path[64];int n=snprintf(path,sizeof path,"/proc/self/fd/%d",fd);
    if(n<0||(size_t)n>=sizeof path){close(fd);return 0;}
    void *h=dlopen(path,RTLD_NOW|RTLD_LOCAL);
    if(!h){close(fd);return 0;}
#define GET(ret,name,args) do { \
        void* v=dlsym(h,"sqlite3_" #name); \
        _Static_assert(sizeof(api.name)==sizeof(v),"POSIX dlsym representation"); \
        if(!symbol_in_image(v,fd)) goto fail; \
        memcpy(&api.name,&v,sizeof(v)); \
    } while(0);
    BIND_SQLITE_API(GET)
#undef GET
    if(api.libversion_number()!=3046001||strcmp(api.libversion(),"3.46.1")||
       strcmp(api.sourceid(),LIB_SOURCE)||api.threadsafe()==0)goto fail;
    library=h;sealed_fd=fd;return 1;
fail:
    memset(&api,0,sizeof(api));dlclose(h);close(fd);return 0;
}
/* Only called by trusted CLI after explicit profile + actual import preflight.
 * Not a Bind operation and no caller-supplied paths or library bytes. */
int bind_db_prepare_verified(void){
    pthread_mutex_lock(&lock);int result=load_api()?BC_OK:BC_FAILED;pthread_mutex_unlock(&lock);return result;
}
static Db* known(void* handle) { for(Db* d=live;d;d=d->next)if(d==handle)return d;return NULL; }
static int utf8(const uint8_t *b,size_t n) {
    size_t i=0;
    while(i<n){
        unsigned x=b[i++],v;size_t more;
        if(x<128)continue;
        if(x>=0xc2&&x<=0xdf){more=1;v=x&31;}
        else if(x>=0xe0&&x<=0xef){more=2;v=x&15;}
        else if(x>=0xf0&&x<=0xf4){more=3;v=x&7;}
        else return 0;
        if(more>n-i)return 0;
        for(size_t j=0;j<more;++j){unsigned y=b[i++];if((y&0xc0)!=0x80)return 0;v=(v<<6)|(y&63);}
        if((more==2&&v<0x800)||(more==3&&v<0x10000)||v>0x10ffff||(v>=0xd800&&v<=0xdfff))return 0;
    }
    return 1;
}
static uint64_t le(const uint8_t*p,size_t n){uint64_t v=0;for(size_t k=0;k<n;++k)v|=(uint64_t)p[k]<<(8*k);return v;}
static int write_bytes(Writer*w,const void*p,size_t n){
    if(n>w->cap-w->n||(!p&&n))return 0;
    if(n)memcpy(w->p+w->n,p,n);
    w->n+=n;return 1;
}
static int write_le(Writer*w,uint64_t x,size_t n){uint8_t b[8];for(size_t i=0;i<n;++i)b[i]=(uint8_t)(x>>(8*i));return write_bytes(w,b,n);}
static int params_decode(const BindCArg*a,Params*x){
    if(a->kind!=BC_BYTES||!a->data||a->size<6||a->size>PARAM_MAX||memcmp(a->data,"BDB1",4))return 0;
    size_t n=(size_t)le(a->data+4,2),p=6;if(n>ARGS_MAX)return 0;x->n=n;
    for(size_t i=0;i<n;++i){
        if(p>=a->size)return 0;
        Cell* v=&x->values[i];v->tag=a->data[p++];
        if(v->tag==0)continue;
        if(v->tag==1){if(a->size-p<8)return 0;v->bits=le(a->data+p,8);p+=8;continue;}
        if((v->tag!=2&&v->tag!=3)||a->size-p<4)return 0;
        size_t len=(size_t)le(a->data+p,4);p+=4;
        if(len>a->size-p)return 0;
        v->bytes=a->data+p;v->size=len;p+=len;
        if(v->tag==2&&!utf8(v->bytes,len))return 0;
    }
    return p==a->size;
}
static int bind_params(sqlite3_stmt*s,const Params*x){
    if(api.bind_parameter_count(s)!=(int)x->n)return -1;
    for(size_t k=0;k<x->n;++k){
        int idx=(int)k+1;
        if(api.bind_parameter_name(s,idx)!=NULL)return -1;
        const Cell*v=&x->values[k];int rc;
        static const char empty[]="";
        if(v->tag==0)rc=api.bind_null(s,idx);
        else if(v->tag==1){
            sqlite3_int64 value=(v->bits<=INT64_MAX)?(sqlite3_int64)v->bits:(-(sqlite3_int64)(~v->bits)-1);
            rc=api.bind_int64(s,idx,value);
        }else{
            const void* p=v->size?v->bytes:(const void*)empty;
            /* SQLITE_STATIC = NULL: registry argument buffers are valid for
             * entire synchronous invocation, every statement finalized before
             * return. No SQLite-owned pointer escapes. */
            rc=v->tag==2?api.bind_text64(s,idx,p,(sqlite3_uint64)v->size,NULL,BS_UTF8):
                         api.bind_blob64(s,idx,p,(sqlite3_uint64)v->size,NULL);
        }
        if(rc!=BS_OK)return rc;
    }
    return BS_OK;
}
static int valid_sql(const BindCArg*a){
    return a->kind==BC_BYTES&&a->data&&a->size>0&&a->size<=SQL_MAX&&
        !memchr(a->data,0,a->size)&&utf8(a->data,a->size);
}
static int allow_function(const char *name){
    static const char *const names[]={"count","sum","min","max","coalesce","length","typeof","abs","hex","like"};
    if(!name)return 0;
    for(size_t i=0;i<sizeof(names)/sizeof(names[0]);++i)if(!strcasecmp(name,names[i]))return 1;
    return 0;
}
static int authorizer(void *p,int k,const char*a,const char*b,const char*db,const char*origin){
    Db*d=p;(void)origin;
    if(k==BS_TRANSACTION)return d->internal_tx&&a&&(!strcmp(a,"BEGIN")||!strcmp(a,"COMMIT")||!strcmp(a,"ROLLBACK"))?BS_OK:BS_DENY;
    if(db&&strcmp(db,"main"))return BS_DENY;
    if(k==BS_FUNCTION)return allow_function(b)?BS_OK:BS_DENY;
    if(k==BS_SELECT||k==BS_READ||k==BS_CREATE_TABLE||k==BS_CREATE_INDEX||
       k==BS_INSERT||k==BS_UPDATE||k==BS_DELETE||k==BS_RECURSIVE)return BS_OK;
    return BS_DENY; /* foreign schemas, other DDL, attach, temp, pragma, vtab, transaction text, unknown */
}
static int on_progress(void*p){Db*d=p;return ++d->progress>PROGRESS_MAX;}
static int fixed(Db*d,const char*sql){return api.exec(d->sql,sql,NULL,NULL,NULL);}
static int transaction(Db*d,const char*cmd){
    d->internal_tx=1;int z=fixed(d,cmd);d->internal_tx=0;return z;
}
static int setting_i64(Db*d,const char*cmd,int64_t expected){
    sqlite3_stmt*s=NULL;const char*tail=NULL;
    int rc=api.prepare_v3(d->sql,cmd,-1,0,&s,&tail);
    if(rc==BS_OK&&s){
        rc=api.step(s);
        int good=rc==BS_ROW&&api.column_int64(s,0)==expected&&api.step(s)==BS_DONE;
        int f=api.finalize(s);return good&&f==BS_OK;
    }
    if(s)api.finalize(s);
    return 0;
}
static int configure(Db*d){
    int enabled=-1;
    if(api.extended_result_codes(d->sql,1)!=BS_OK||
       api.enable_load_extension(d->sql,0)!=BS_OK||
       api.db_config(d->sql,BS_DBCONFIG_DEFENSIVE,1,&enabled)!=BS_OK||enabled!=1||
       api.db_config(d->sql,BS_DBCONFIG_TRUSTED_SCHEMA,0,&enabled)!=BS_OK||enabled!=0)return 0;
    if(fixed(d,"PRAGMA temp_store=MEMORY")||!setting_i64(d,"PRAGMA temp_store",2)||
       fixed(d,"PRAGMA max_page_count=256")||!setting_i64(d,"PRAGMA max_page_count",256))return 0;
    const int limits[][2]={{BS_LIMIT_LENGTH,CELL_MAX},{BS_LIMIT_SQL_LENGTH,SQL_MAX},{BS_LIMIT_COLUMN,COL_MAX},
       {BS_LIMIT_EXPR_DEPTH,64},{BS_LIMIT_COMPOUND_SELECT,16},{BS_LIMIT_VDBE_OP,20000},
       {BS_LIMIT_FUNCTION_ARG,32},{BS_LIMIT_ATTACHED,0},{BS_LIMIT_VARIABLE_NUMBER,ARGS_MAX},
       {BS_LIMIT_TRIGGER_DEPTH,16},{BS_LIMIT_WORKER_THREADS,0}};
    for(size_t i=0;i<sizeof(limits)/sizeof(limits[0]);++i){
        api.limit(d->sql,limits[i][0],limits[i][1]);
        int actual=api.limit(d->sql,limits[i][0],-1);
        if(actual<0||actual>limits[i][1])return 0;
    }
    return api.set_authorizer(d->sql,authorizer,d)==BS_OK;
}
static void release_locked(Db*d){
    if(!d)return;
    api.progress_handler(d->sql,0,NULL,NULL);
    if(!api.get_autocommit(d->sql)&&transaction(d,"ROLLBACK")!=BS_OK)++close_failures;
    sqlite3_stmt*pending=api.next_stmt(d->sql,NULL);
    if(pending)++close_failures; /* invariant violation, never silently claim cleanup */
    while(pending){api.finalize(pending);pending=api.next_stmt(d->sql,NULL);}
    if(api.close_v2(d->sql)!=BS_OK)++close_failures;
    free(d);
}
int bind_db_open_memory(const BindCArg*a,size_t n,BindCResult*r){
    (void)a;if(!r||n||r->kind!=BC_HANDLE||r->handle||r->size)return BC_BAD_ARGUMENT;
    pthread_mutex_lock(&lock);int out=BC_FAILED;
    if(!library||sealed_fd<0)goto done;
    if(live_count>=HANDLE_MAX){out=BC_RESOURCE;goto done;}
    Db*d=calloc(1,sizeof(*d));if(!d){out=BC_RESOURCE;goto done;}
    if(api.open_v2(":memory:",&d->sql,BS_OPEN_READWRITE|BS_OPEN_CREATE|BS_OPEN_MEMORY|BS_OPEN_FULLMUTEX,NULL)!=BS_OK||
       !d->sql||!configure(d)){
        if(d->sql&&api.close_v2(d->sql)!=BS_OK)++close_failures;
        free(d);goto done;
    }
    d->next=live;live=d;++live_count;++opened_total;r->handle=d;out=BC_OK;
done:pthread_mutex_unlock(&lock);return out;
}
void bind_db_release(void*p){
    pthread_mutex_lock(&lock);
    Db** link=&live;while(*link&&*link!=p)link=&(*link)->next;
    if(*link){Db*d=*link;*link=d->next;--live_count;++released_total;release_locked(d);}
    pthread_mutex_unlock(&lock);
}
/* Private host diagnostics for actual standalone tests; not graph imports. */
size_t bind_db_live_connections(void){pthread_mutex_lock(&lock);size_t n=live_count;pthread_mutex_unlock(&lock);return n;}
uint64_t bind_db_open_total(void){pthread_mutex_lock(&lock);uint64_t n=opened_total;pthread_mutex_unlock(&lock);return n;}
uint64_t bind_db_release_total(void){pthread_mutex_lock(&lock);uint64_t n=released_total;pthread_mutex_unlock(&lock);return n;}
int bind_db_image_verified(void){pthread_mutex_lock(&lock);int n=library!=NULL&&sealed_fd>=0;pthread_mutex_unlock(&lock);return n;}
size_t bind_db_close_failures(void){pthread_mutex_lock(&lock);size_t n=close_failures;pthread_mutex_unlock(&lock);return n;}
static int statement_args(const BindCArg*a,size_t n,BindCResult*r,uint32_t kind,Params*p){
    if(!a||n!=3||!r||r->kind!=kind||!r->data||r->size||r->handle||
       a[0].kind!=BC_HANDLE||!a[0].handle||!valid_sql(a+1)||!params_decode(a+2,p))return 0;
    return 1;
}
/* op-specific SQLite status (>0), malformed framing/SQL shape (-1), or OK.
 * Caller always finalizes *stmt on any returned status. */
static int prepare_bound(Db*d,const BindCArg*a,const Params*p,sqlite3_stmt**stmt){
    char sql[SQL_MAX+1];memcpy(sql,a->data,a->size);sql[a->size]=0;
    const char*tail=NULL;int rc=api.prepare_v3(d->sql,sql,(int)a->size+1,0,stmt,&tail);
    if(rc!=BS_OK)return rc;
    if(!*stmt||!tail||(uintptr_t)tail<(uintptr_t)sql||(uintptr_t)tail>(uintptr_t)(sql+a->size))return -1;
    for(const char*t=tail;t<sql+a->size;++t)if(*t!=' '&&*t!='\r'&&*t!='\n'&&*t!='\t')return -1;
    return bind_params(*stmt,p);
}
static void reset_progress(Db*d){api.progress_handler(d->sql,0,NULL,NULL);}
static void start_progress(Db*d){d->progress=0;api.progress_handler(d->sql,PROGRESS_INTERVAL,on_progress,d);}
static int exec_result(BindCResult*r,int rc,int64_t changes){
    ExecResult v={(int64_t)rc,changes};memcpy(r->data,&v,sizeof(v));r->size=sizeof(v);return BC_OK;
}
/* Per-call explicit SQLite transaction and actual commit; a later Bind
 * cancellation/trap still cannot undo it. No graph transaction text allowed. */
int bind_db_exec(const BindCArg*a,size_t n,BindCResult*r){
    Params p={0};if(!statement_args(a,n,r,BC_STRUCT,&p)||r->capacity!=sizeof(ExecResult))return BC_BAD_ARGUMENT;
    pthread_mutex_lock(&lock);
    Db*d=known(a[0].handle);int out=BC_BAD_ARGUMENT;
    if(!d||d->poisoned||!api.get_autocommit(d->sql))goto done;
    int rc=transaction(d,"BEGIN IMMEDIATE");if(rc!=BS_OK){out=exec_result(r,rc,0);goto done;}
    sqlite3_int64 before=api.total_changes64(d->sql);
    sqlite3_stmt*s=NULL;
    start_progress(d);rc=prepare_bound(d,a+1,&p,&s);
    if(rc==BS_OK){
        if(api.column_count(s)!=0||api.stmt_readonly(s))rc=-1;
        else{rc=api.step(s);if(rc==BS_DONE)rc=BS_OK;}
    }
    if(s){int fin=api.finalize(s);if(rc==BS_OK&&fin!=BS_OK)rc=fin;}
    reset_progress(d);
    sqlite3_int64 after=api.total_changes64(d->sql);
    if(rc==BS_OK){
        if(before<0||after<before)rc=BS_ERROR;
        else {
            rc=transaction(d,"COMMIT");
            if(rc==BS_OK&&!api.get_autocommit(d->sql))rc=BS_ERROR;
        }
    }
    if(rc!=BS_OK){
        if(!api.get_autocommit(d->sql)&&transaction(d,"ROLLBACK")!=BS_OK){d->poisoned=1;out=BC_FAILED;goto done;}
        out=rc<0?BC_BAD_ARGUMENT:exec_result(r,rc,0);
    }else out=exec_result(r,BS_OK,(int64_t)(after-before));
done:
    pthread_mutex_unlock(&lock);return out;
}
static int query_header(Writer*w,uint32_t rc,uint16_t cols,uint16_t rows){
    return write_bytes(w,"BQR1",4)&&write_le(w,rc,4)&&write_le(w,cols,2)&&write_le(w,rows,2);
}
static int column_cell(Db*d,sqlite3_stmt*s,int k,Writer*w){
    int type=api.column_type(s,k);
    if(type==BS_NULL)return write_le(w,0,1)?BS_OK:BS_TOOBIG;
    if(type==BS_INTEGER)return write_le(w,1,1)&&write_le(w,(uint64_t)api.column_int64(s,k),8)?BS_OK:BS_TOOBIG;
    if(type==BS_TEXT||type==BS_BLOB){
        const void*data=type==BS_TEXT?(const void*)api.column_text(s,k):api.column_blob(s,k);
        int count=api.column_bytes(s,k);
        if(count<0||api.errcode(d->sql)==BS_NOMEM)return BS_NOMEM;
        size_t size=(size_t)count;
        if((!data&&size)||size>CELL_MAX)return BS_TOOBIG;
        if(type==BS_TEXT&&!utf8(data,size))return BS_MISMATCH;
        return write_le(w,type==BS_TEXT?2:3,1)&&write_le(w,size,4)&&write_bytes(w,data,size)?BS_OK:BS_TOOBIG;
    }
    return BS_MISMATCH;
}
int bind_db_query(const BindCArg*a,size_t n,BindCResult*r){
    Params p={0};if(!statement_args(a,n,r,BC_BYTES,&p)||r->capacity<12||r->capacity>RESULT_MAX)return BC_BAD_ARGUMENT;
    pthread_mutex_lock(&lock);Db*d=known(a[0].handle);int out=BC_BAD_ARGUMENT;
    if(!d||d->poisoned||!api.get_autocommit(d->sql))goto done;
    sqlite3_stmt*s=NULL;int rc;uint16_t rows=0,cols=0;Writer w={r->data,0,r->capacity};
    start_progress(d);rc=prepare_bound(d,a+1,&p,&s);
    if(rc==BS_OK){
        int count=api.column_count(s);
        if(!api.stmt_readonly(s)||count<1||count>(int)COL_MAX)rc=-1;
        else {cols=(uint16_t)count;if(!query_header(&w,BS_OK,cols,0))rc=BS_TOOBIG;}
    }
    for(uint16_t k=0;rc==BS_OK&&k<cols;++k){
        const char*name=api.column_name(s,k);
        if(!name){rc=BS_NOMEM;break;}
        size_t len=strnlen(name,256);
        if(len>=256||!utf8((const uint8_t*)name,len)){rc=BS_MISMATCH;break;}
        if(!write_le(&w,len,2)||!write_bytes(&w,name,len)){rc=BS_TOOBIG;break;}
    }
    while(rc==BS_OK){
        int next=api.step(s);
        if(next==BS_DONE)break;
        if(next!=BS_ROW){rc=next;break;}
        if(rows>=ROW_MAX){rc=BS_TOOBIG;break;}
        for(uint16_t k=0;k<cols;++k){rc=column_cell(d,s,k,&w);if(rc!=BS_OK)break;}
        if(rc==BS_OK)++rows;
    }
    if(s){int fin=api.finalize(s);if(rc==BS_OK&&fin!=BS_OK)rc=fin;}
    reset_progress(d);
    if(rc<0){memset(r->data,0,r->capacity);out=BC_BAD_ARGUMENT;goto done;}
    if(rc!=BS_OK){
        memset(r->data,0,r->capacity);w.n=0;
        if(!query_header(&w,(uint32_t)rc,0,0)){out=BC_RESOURCE;goto done;}
    }else{r->data[10]=(uint8_t)rows;r->data[11]=(uint8_t)(rows>>8);}
    r->size=w.n;out=BC_OK;
done:pthread_mutex_unlock(&lock);return out;
}
