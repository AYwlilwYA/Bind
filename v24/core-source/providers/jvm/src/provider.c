/* Linux AMD64 local, trusted C ABI receiver resource. No JNI, no arbitrary
 * reflective call or JVM selection. Standalone proof uses system OpenSSL
 * SHA256, integrated host can supply the existing shared digest bridge. */
#define _GNU_SOURCE
#include "bind_c_abi.h"
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <spawn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <stdbool.h>
#ifndef BIND_SHARED_SHA
#include <openssl/sha.h>
#else
extern bool bind_java_match_sha256(const void*,size_t,const char*);
#endif
_Static_assert(sizeof(void*)==8 && sizeof(size_t)==8 && sizeof(int64_t)==8, "Linux LP64");
#define MAX_LIVE 8u
#define MAX_TOTAL 128u
#define MAX_CALLS 1024u
#define MAX_REQUEST 33000u
#define MAX_REPLY 4101u
typedef struct{const char*path;size_t size;const char*sha;} FilePin;
typedef struct{uint32_t kind;int64_t lo,hi;size_t bound;} Spec;
typedef struct{int cls,ctor,close;size_t argc;const Spec*args;Spec result;} OpSpec;
typedef struct{int allocated,live,cls,fd;pid_t pid;size_t calls;char dir[64],file[128];} Session;
static Session sessions[MAX_TOTAL]; /* unique address for each process-lifetime handle: no ABA reuse */
static pthread_mutex_t mu=PTHREAD_MUTEX_INITIALIZER;
static size_t used,live,opened,released,spawned,reaped,killed,timeouts,protocol_failures,jdk_checks;
static unsigned deadline_ms=5000;
static struct stat actual_files[3];static int verified;
static int invoke(size_t op,const BindCArg*a,size_t n,BindCResult*r);
static void release_handle(int cls,void* h);
#include "worker_bytes.h"
#include "adapter.inc"
static int64_t now_ms(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;return t.tv_sec*INT64_C(1000)+t.tv_nsec/1000000;}
static int same_file(const struct stat*a,const struct stat*b){return S_ISREG(b->st_mode)&&a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;}
static int matches(const void*p,size_t size,const char*sha){
#ifdef BIND_SHARED_SHA
    return bind_java_match_sha256(p,size,sha);
#else
    unsigned char digest[SHA256_DIGEST_LENGTH];char hex[65];
    if(!SHA256(p,size,digest))return 0;
    for(size_t i=0;i<sizeof digest;i++)snprintf(hex+2*i,3,"%02x",digest[i]);
    return strcmp(hex,sha)==0;
#endif
}
static int verify_jdk(void){
    /* Pin actual content once per trusted process, stable file metadata before
     * each launch. As existing bridge: privileged replacement is out of scope. */
    for(size_t i=0;i<3;i++){
        const FilePin* p=pins[i];int fd=open(p->path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);struct stat a,b;int ok=0;
        if(fd<0)return 0;
        if(!fstat(fd,&a)&&S_ISREG(a.st_mode)&&a.st_size>=0&&(size_t)a.st_size==p->size){
            if(verified)ok=same_file(&actual_files[i],&a);
            else{
                void*m=mmap(NULL,p->size,PROT_READ,MAP_PRIVATE,fd,0);
                if(m!=MAP_FAILED){ok=matches(m,p->size,p->sha)&&!fstat(fd,&b)&&same_file(&a,&b);munmap(m,p->size);}
                if(ok)actual_files[i]=a;
            }
        }
        close(fd);if(!ok)return 0;
    }
    if(!verified)jdk_checks++;
    verified=1;return 1;
}
static void close_fd(int*f){if(*f>=0){close(*f);*f=-1;}}
static int above_stdio(int*f){if(*f>=3)return 1;int q=fcntl(*f,F_DUPFD_CLOEXEC,3);if(q<3)return 0;close(*f);*f=q;return 1;}
static void rm_files(Session*s){if(s->file[0])unlink(s->file);if(s->dir[0])rmdir(s->dir);s->file[0]=s->dir[0]=0;}
static void stop_worker(Session*s,int force){
    close_fd(&s->fd);
    if(s->pid>0){
        int status;pid_t r;int64_t end=now_ms()+1000;
        for(;;){
            do{r=waitpid(s->pid,&status,WNOHANG);}while(r<0&&errno==EINTR);
            if(r!=0||force||now_ms()>=end)break;
            poll(NULL,0,5);
        }
        if(r==0){
            if(kill(s->pid,SIGKILL)==0)killed++;
            do{r=waitpid(s->pid,&status,0);}while(r<0&&errno==EINTR);
        }
        if(r==s->pid)reaped++;
        s->pid=0;
    }
    rm_files(s);
}
static int start_worker(Session*s){
    int fd=-1,sv[2]={-1,-1};posix_spawn_file_actions_t acts;int actions=0;struct sigaction sig;
    if(sigaction(SIGCHLD,NULL,&sig)||sig.sa_handler!=SIG_DFL||(sig.sa_flags&SA_NOCLDWAIT))return 0;
    if(!verify_jdk())return 0;
    strcpy(s->dir,"/tmp/bind-jvm-object-XXXXXX");if(!mkdtemp(s->dir)){s->dir[0]=0;return 0;}
    char local_dir[64];memcpy(local_dir,s->dir,sizeof local_dir);
    int len=snprintf(s->file,sizeof s->file,"%s/BindJvmObjectWorker.class",local_dir);
    if(len<=0||(size_t)len>=sizeof s->file)goto fail;
    fd=open(s->file,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);if(fd<0)goto fail;
    for(size_t at=0;at<sizeof worker_class;){
        ssize_t n=write(fd,worker_class+at,sizeof worker_class-at);
        if(n<0&&errno==EINTR)continue;
        if(n<=0)goto fail;
        at+=(size_t)n;
    }
    close_fd(&fd);
    if(socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0,sv)||!above_stdio(&sv[0])||!above_stdio(&sv[1]))goto fail;
    int fl=fcntl(sv[0],F_GETFL);if(fl<0||fcntl(sv[0],F_SETFL,fl|O_NONBLOCK))goto fail;
    if(posix_spawn_file_actions_init(&acts))goto fail;
    actions=1;
    if(posix_spawn_file_actions_adddup2(&acts,sv[1],STDIN_FILENO)||posix_spawn_file_actions_adddup2(&acts,sv[1],STDOUT_FILENO)||
       posix_spawn_file_actions_addopen(&acts,STDERR_FILENO,"/dev/null",O_WRONLY,0)||posix_spawn_file_actions_addclosefrom_np(&acts,3))goto fail;
    char tmp_arg[128];len=snprintf(tmp_arg,sizeof tmp_arg,"-Djava.io.tmpdir=%s",s->dir);if(len<=0||(size_t)len>=sizeof tmp_arg)goto fail;
    char*argv[]={(char*)java_exec,"-XX:ActiveProcessorCount=1","-XX:+UseSerialGC","-XX:-UsePerfData","-Xms8m","-Xmx48m","-Xss256k",tmp_arg,"-cp",s->dir,"BindJvmObjectWorker",NULL};
    char*env[]={"PATH=/usr/bin:/bin","LANG=C.UTF-8",NULL};
    pid_t pid=0;
    if(posix_spawn(&pid,java_exec,&acts,NULL,argv,env)||pid<=0)goto fail;
    posix_spawn_file_actions_destroy(&acts);close_fd(&sv[1]);s->fd=sv[0];s->pid=pid;spawned++;return 1;
fail:
    if(actions)posix_spawn_file_actions_destroy(&acts);
    close_fd(&fd);close_fd(&sv[0]);close_fd(&sv[1]);rm_files(s);return 0;
}
/* returns 1 completed, 0 transport failure, -1 deadline. */
static int transfer(int fd,unsigned char*p,size_t n,int writing,int64_t end){
    for(size_t at=0;at<n;){
        int64_t now=now_ms();if(now<0)return 0;if(now>=end)return -1;
        ssize_t x=writing?send(fd,p+at,n-at,MSG_NOSIGNAL):recv(fd,p+at,n-at,0);
        if(x<0&&errno==EINTR)continue;
        if(x<0&&(errno==EAGAIN||errno==EWOULDBLOCK)){
            struct pollfd q={fd,writing?POLLOUT:POLLIN,0};
            int r=poll(&q,1,(int)(end-now));if(r<0&&errno==EINTR)continue;if(r==0)return -1;if(r<0||(q.revents&POLLNVAL))return 0;
            continue;
        }
        if(x<=0)return 0;
        at+=(size_t)x;
    }
    int64_t now=now_ms();return now<0?0:now>=end?-1:1;
}
static void put32(unsigned char*p,uint32_t v){for(int k=3;k>=0;k--){p[k]=(unsigned char)v;v>>=8;}}
static uint32_t get32(const unsigned char*p){uint32_t v=0;for(int i=0;i<4;i++)v=(v<<8)|p[i];return v;}
static void put64(unsigned char*p,uint64_t v){for(int k=7;k>=0;k--){p[k]=(unsigned char)v;v>>=8;}}
static int64_t get64(const unsigned char*p){uint64_t v=0;int64_t r;for(int i=0;i<8;i++)v=(v<<8)|p[i];memcpy(&r,&v,8);return r;}
static Session*lookup(void*h){for(size_t i=0;i<used;i++)if(h==&sessions[i]&&sessions[i].allocated)return &sessions[i];return NULL;}
static int write_args(unsigned char*p,size_t*size,const OpSpec*o,const BindCArg*a,size_t op){
    size_t at=4;put32(p,(uint32_t)op);
    for(size_t i=0;i<o->argc;i++){
        const Spec*x=&o->args[i];const BindCArg*v=&a[i];
        if(v->kind!=x->kind)return 0;
        if(x->kind==BC_I64){if(v->number<x->lo||v->number>x->hi)return 0;put64(p+at,(uint64_t)v->number);at+=8;}
        else if(x->kind==BC_BOOL){if(v->number<0||v->number>1)return 0;p[at++]=(unsigned char)v->number;}
        else if(x->kind==BC_BYTES){
            if(v->size>x->bound||v->size>MAX_REQUEST-at-4||(v->size&&!v->data))return 0;
            put32(p+at,(uint32_t)v->size);at+=4;if(v->size)memcpy(p+at,v->data,v->size);at+=v->size;
        }else return 0;
    }
    *size=at;return 1;
}
static int exchange(Session*s,const OpSpec*o,unsigned char*request,size_t n,BindCResult*r){
    unsigned char hdr[4],response[MAX_REPLY];int64_t end=now_ms()+deadline_ms;int k;
    put32(hdr,(uint32_t)n);
    if((k=transfer(s->fd,hdr,4,1,end))!=1||(k=transfer(s->fd,request,n,1,end))!=1||
       (k=transfer(s->fd,hdr,4,0,end))!=1)goto transport;
    uint32_t len=get32(hdr);
    if(!len||len>MAX_REPLY){k=0;goto transport;}
    if((k=transfer(s->fd,response,len,0,end))!=1)goto transport;
    if(response[0]!=BC_OK){
        if(len==1&&(response[0]==BC_BAD_ARGUMENT||response[0]==BC_FAILED))return response[0];
        k=0;goto transport;
    }
    const Spec*x=&o->result;
    if(x->kind==BC_UNIT){if(len!=1){k=0;goto transport;}r->size=0;}
    else if(x->kind==BC_I64){if(len!=9){k=0;goto transport;}int64_t v=get64(response+1);if(v<x->lo||v>x->hi){k=0;goto transport;}r->number=v;r->size=0;}
    else if(x->kind==BC_BOOL){if(len!=2||response[1]>1){k=0;goto transport;}r->number=response[1];r->size=0;}
    else if(x->kind==BC_BYTES){
        if(len<5){k=0;goto transport;}uint32_t count=get32(response+1);
        if(count!=len-5||count>x->bound||count>r->capacity||(count&&!r->data)){k=0;goto transport;}
        if(count)memcpy(r->data,response+5,count);
        r->size=count;
    }else{k=0;goto transport;}
    return BC_OK;
transport:
    if(k<0)timeouts++;else protocol_failures++;
    stop_worker(s,1); /* uncertain external outcome: never transparently restart/retry */
    return BC_FAILED;
}
static int invoke(size_t op,const BindCArg*a,size_t n,BindCResult*r){
    if(op>=sizeof operations/sizeof*operations||!r)return BC_BAD_ARGUMENT;
    const OpSpec*o=&operations[op];
    if(o->close||n!=o->argc+!o->ctor||(!a&&n)||r->kind!=(o->ctor?BC_HANDLE:o->result.kind)||r->handle)return BC_BAD_ARGUMENT;
    if(o->result.kind==BC_BYTES&&(r->capacity<o->result.bound||(o->result.bound&&!r->data)))return BC_BAD_ARGUMENT;
    unsigned char req[MAX_REQUEST];size_t reqn;
    if(!o->ctor&&a[0].kind!=BC_HANDLE)return BC_BAD_ARGUMENT;
    if(!write_args(req,&reqn,o,o->ctor?a:a+1,op))return BC_BAD_ARGUMENT;
    pthread_mutex_lock(&mu);int rc=BC_FAILED;Session*s;
    if(o->ctor){
        if(live>=MAX_LIVE||used>=MAX_TOTAL){rc=BC_RESOURCE;goto done;}
        s=&sessions[used];memset(s,0,sizeof*s);s->fd=-1;s->cls=o->cls;
        if(!start_worker(s))goto done;
        rc=exchange(s,o,req,reqn,r);
        if(rc!=BC_OK){stop_worker(s,1);goto done;}
        s->calls=1;s->allocated=s->live=1;used++;live++;opened++;r->handle=s;r->size=0;
    }else{
        s=lookup(a[0].handle);
        if(!s||!s->live||s->cls!=o->cls){rc=BC_BAD_ARGUMENT;goto done;}
        if(s->pid<=0){rc=BC_FAILED;goto done;}
        if(s->calls>=MAX_CALLS){stop_worker(s,0);rc=BC_RESOURCE;goto done;}
        s->calls++;rc=exchange(s,o,req,reqn,r);
    }
done:
    pthread_mutex_unlock(&mu);return rc;
}
static void release_handle(int cls,void*h){
    pthread_mutex_lock(&mu);Session*s=lookup(h);
    if(s&&s->live&&s->cls==cls){stop_worker(s,0);s->live=0;live--;released++;}
    pthread_mutex_unlock(&mu);
}
/* trusted host diagnostics / standalone harness only, never graph exports */
size_t bind_jvm_objects_stats(unsigned i){
    pthread_mutex_lock(&mu);size_t v=0;
    switch(i){case 0:v=live;break;case 1:v=opened;break;case 2:v=released;break;case 3:v=spawned;break;case 4:v=reaped;break;case 5:v=killed;break;case 6:v=timeouts;break;case 7:v=protocol_failures;break;case 8:v=jdk_checks;break;}
    pthread_mutex_unlock(&mu);return v;
}
int bind_jvm_objects_test_deadline(unsigned ms){pthread_mutex_lock(&mu);int ok=ms>=1&&ms<=5000&&!live;if(ok)deadline_ms=ms;pthread_mutex_unlock(&mu);return ok;}
