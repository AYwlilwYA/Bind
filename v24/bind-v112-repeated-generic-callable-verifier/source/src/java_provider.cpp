/* Generic restricted generated JVM process provider; NOT JNI. Reuses fixed
   Java provider subprocess resource kernel, typed bounded packet and dispatch. */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include "bind_c_abi.h"
#include "java_class_bytes.hpp"
#include <array>
#include <bit>
#include <mutex>
#include <string_view>
#include <sys/mman.h>
#include <atomic>
#include <cerrno>
#include <chrono>
#include <csignal>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <fcntl.h>
#include <poll.h>
#include <spawn.h>
#include <stdexcept>
#include <string>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#include <vector>

extern "C" bool bind_java_match_sha256(const void*,size_t,const char*) noexcept;
namespace {
using Clock=std::chrono::steady_clock;

constexpr size_t max_bytes=65536;
std::atomic<uint32_t> timeout_ms{5000};
std::atomic<size_t> live_children{0},timeouts{0},spawned{0},killed{0};
struct Deadline {};
struct Fd {
    int value=-1;
    explicit Fd(int f=-1):value(f){}
    Fd(const Fd&)=delete;Fd& operator=(const Fd&)=delete;
    ~Fd(){reset();}
    void reset(int next=-1)noexcept{if(value>=0)::close(value);value=next;}
};
void require(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
void before(Clock::time_point deadline){if(Clock::now()>=deadline)throw Deadline{};}
int remaining(Clock::time_point deadline){
    before(deadline);
    auto ms=std::chrono::duration_cast<std::chrono::milliseconds>(deadline-Clock::now()).count()+1;
    if(ms<=0)throw Deadline{};
    return int(ms); // bounded by trusted timeout_ms<=5000
}
void ready(int fd,short events,Clock::time_point deadline){
    while(true){
        pollfd p{fd,events,0};const int n=::poll(&p,1,remaining(deadline));
        if(n<0&&errno==EINTR)continue;
        if(n==0)throw Deadline{};
        require(n>0&&!(p.revents&POLLNVAL),"IPC poll failure");
        return; // send/recv will diagnose HUP / socket error
    }
}
class TempClass {
    char dir_[64]{},file_[128]{};
    bool owns_=false;
public:
    void create(){
        // No allocation between creating a directory and recording its
        // ownership; cleanup also works if later host allocation throws.
        std::strcpy(dir_,"/tmp/bind-jvm-bridge-XXXXXX");
        require(::mkdtemp(dir_),"private class dir");owns_=true;
        int n=std::snprintf(file_,sizeof(file_),"%s/BindJvmBridge.class",dir_);
        require(n>0&&size_t(n)<sizeof(file_),"private class path");
        Fd fd(::open(file_,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600));
        require(fd.value>=0,"create class");
        size_t used=0;
        while(used<sizeof(java_class_bytes)){
            auto n=::write(fd.value,java_class_bytes+used,sizeof(java_class_bytes)-used);
            if(n<0&&errno==EINTR)continue;
            require(n>0,"write class");used+=size_t(n);
        }
    }
    ~TempClass(){if(owns_){if(file_[0])::unlink(file_);::rmdir(dir_);}}
    const char* dir()const{return dir_;}
};
class Child {
    pid_t pid_=-1;
    void done() noexcept{pid_=-1;live_children.fetch_sub(1);}
public:
    explicit Child(pid_t p):pid_(p){live_children.fetch_add(1);spawned.fetch_add(1);}
    Child(const Child&)=delete;Child& operator=(const Child&)=delete;
    int finish(Clock::time_point deadline){
        for(;;){
            before(deadline);
            int status=0;auto got=::waitpid(pid_,&status,WNOHANG);
            if(got==pid_){done();before(deadline);return status;}
            if(got<0&&errno==EINTR)continue;
            if(got<0&&errno==ECHILD){done();throw std::runtime_error("child reaped by external host");}
            require(got==0,"waitpid failed");
            auto ms=remaining(deadline);::poll(nullptr,0,ms>5?5:ms);
        }
    }
    ~Child(){
        if(pid_<0)return;
        // Only this process's owned child is targeted; first confirm it
        // has not already exited/reaped. Embedding host must not reap our
        // PID in unrelated threads or replace the default SIGCHLD handler.
        int status=0;pid_t got;
        do{got=::waitpid(pid_,&status,WNOHANG);}while(got<0&&errno==EINTR);
        if(got==0){
            if(::kill(pid_,SIGKILL)==0)killed.fetch_add(1);
            do{got=::waitpid(pid_,&status,0);}while(got<0&&errno==EINTR);
        }
        done();
    }
};
struct Actions {
    posix_spawn_file_actions_t value{};
    Actions(){require(posix_spawn_file_actions_init(&value)==0,"spawn init");}
    ~Actions(){posix_spawn_file_actions_destroy(&value);}
};
void move_fd_above_stdio(Fd& fd){
    if(fd.value>=3)return;
    int replacement=::fcntl(fd.value,F_DUPFD_CLOEXEC,3);
    require(replacement>=3,"dup IPC fd");fd.reset(replacement);
}
void send_all(int fd,const uint8_t* bytes,size_t n,Clock::time_point deadline){
    size_t used=0;
    while(used<n){
        before(deadline);
        ssize_t count=::send(fd,bytes+used,n-used,MSG_NOSIGNAL);
        if(count<0&&errno==EINTR)continue;
        if(count<0&&(errno==EAGAIN||errno==EWOULDBLOCK)){ready(fd,POLLOUT,deadline);continue;}
        require(count>0,"IPC write");used+=size_t(count);
    }
}

struct FileIdentity { dev_t dev; ino_t ino; off_t size; timespec mtime,ctime; };
FileIdentity identity(int fd,size_t expect){
    struct stat st{};require(::fstat(fd,&st)==0&&S_ISREG(st.st_mode)&&st.st_size>=0&&size_t(st.st_size)==expect,"JDK file identity");
    return {st.st_dev,st.st_ino,st.st_size,st.st_mtim,st.st_ctim};
}
bool same(const FileIdentity& a,const FileIdentity& b){
    return a.dev==b.dev&&a.ino==b.ino&&a.size==b.size&&a.mtime.tv_sec==b.mtime.tv_sec&&a.mtime.tv_nsec==b.mtime.tv_nsec&&
           a.ctime.tv_sec==b.ctime.tv_sec&&a.ctime.tv_nsec==b.ctime.tv_nsec;
}
struct Mapped {
    void* addr=MAP_FAILED;size_t size=0;
    ~Mapped(){if(addr!=MAP_FAILED)::munmap(addr,size);}
};
const std::array<const char*,3> jpaths{jdk_java_file,jdk_modules_file,jdk_release_file};
const std::array<const char*,3> jhashes{jdk_java_sha,jdk_modules_sha,jdk_release_sha};
const std::array<size_t,3> jsizes{jdk_java_size,jdk_modules_size,jdk_release_size};
std::array<FileIdentity,3> pinned_files{};
std::once_flag jdk_once;
void verify_jdk(){
    // Verify actual file bytes before first granted call per process. Map
    // read-only, no duplicate 135MiB heap. Trust host installation to not
    // be replaced by an OS administrator between this check and launch.
    std::call_once(jdk_once,[]{
        for(size_t i=0;i<jpaths.size();++i){
            Fd fd(::open(jpaths[i],O_RDONLY|O_CLOEXEC|O_NOFOLLOW));require(fd.value>=0,"open verified JDK file");
            auto first=identity(fd.value,jsizes[i]);Mapped view;
            view.size=jsizes[i];view.addr=::mmap(nullptr,view.size,PROT_READ,MAP_PRIVATE,fd.value,0);
            require(view.addr!=MAP_FAILED,"map verified JDK file");
            require(bind_java_match_sha256(view.addr,view.size,jhashes[i]),"JDK byte identity mismatch");
            auto last=identity(fd.value,jsizes[i]);require(same(first,last),"JDK changed during hashing");pinned_files[i]=last;
        }
    });
    for(size_t i=0;i<jpaths.size();++i){
        Fd fd(::open(jpaths[i],O_RDONLY|O_CLOEXEC|O_NOFOLLOW));require(fd.value>=0&&same(identity(fd.value,jsizes[i]),pinned_files[i]),"verified JDK changed");
    }
}
std::vector<uint8_t> run_worker(const std::vector<uint8_t>& request,size_t response_max){
    require(request.size()<=8*(max_bytes+8)+16&&response_max<=max_bytes+16,"bounded Java wire transfer");
    struct sigaction signal_info{};
    require(::sigaction(SIGCHLD,nullptr,&signal_info)==0&&signal_info.sa_handler==SIG_DFL&&!(signal_info.sa_flags&SA_NOCLDWAIT),"unsupported embedding child lifecycle");
    const auto deadline=Clock::now()+std::chrono::milliseconds(timeout_ms.load());
    TempClass classes;classes.create();before(deadline);
    int sockets[2];require(::socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0,sockets)==0,"socketpair");
    Fd client(sockets[0]),worker(sockets[1]);move_fd_above_stdio(client);move_fd_above_stdio(worker);
    int flags=::fcntl(client.value,F_GETFL);
    require(flags>=0&&::fcntl(client.value,F_SETFL,flags|O_NONBLOCK)==0,"IPC nonblocking");
    Actions actions;
    require(posix_spawn_file_actions_adddup2(&actions.value,worker.value,STDIN_FILENO)==0&&
            posix_spawn_file_actions_adddup2(&actions.value,worker.value,STDOUT_FILENO)==0&&
            posix_spawn_file_actions_addopen(&actions.value,STDERR_FILENO,"/dev/null",O_WRONLY,0)==0&&
            posix_spawn_file_actions_addclosefrom_np(&actions.value,3)==0,"spawn file actions");
    std::string temp=std::string("-Djava.io.tmpdir=")+classes.dir();
    std::vector<std::string> args{java_path,"-XX:ActiveProcessorCount=1","-XX:+UseSerialGC","-XX:-UsePerfData","-Xms8m","-Xmx48m","-Xss256k",temp,"-cp",classes.dir(),"BindJvmBridge"};
    std::vector<char*> argv;for(auto& arg:args)argv.push_back(arg.data());argv.push_back(nullptr);
    char path[]="PATH=/usr/bin:/bin",lang[]="LANG=C.UTF-8";char* env[]={path,lang,nullptr};
    pid_t pid=-1;
    require(posix_spawn(&pid,java_path,&actions.value,nullptr,argv.data(),env)==0&&pid>0,"spawn Java");
    Child child(pid);worker.reset();
    send_all(client.value,request.data(),request.size(),deadline);
    require(::shutdown(client.value,SHUT_WR)==0,"IPC end request");
    std::vector<uint8_t> response(response_max+1);size_t used=0;
    for(;;){
        before(deadline);
        auto n=::recv(client.value,response.data()+used,response.size()-used,0);
        if(n<0&&errno==EINTR)continue;
        if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK)){ready(client.value,POLLIN,deadline);continue;}
        require(n>=0,"IPC read");if(n==0)break;
        used+=size_t(n);require(used<response.size(),"oversized IPC response");
    }
    int status=child.finish(deadline);
    require(WIFEXITED(status)&&WEXITSTATUS(status)==0,"Java worker failed");
    before(deadline);response.resize(used);return response;
}
struct JSpec { uint32_t kind;int64_t min,max;size_t bound; };
struct JOperation { const JSpec* ports;size_t argc;JSpec result; };
}
#include "adapter.inc"
namespace {
void u32(std::vector<uint8_t>& v,uint32_t n){for(int i=24;i>=0;i-=8)v.push_back(uint8_t(n>>i));}
void u64(std::vector<uint8_t>& v,uint64_t n){for(int i=56;i>=0;i-=8)v.push_back(uint8_t(n>>i));}
uint32_t read32(const std::vector<uint8_t>& v,size_t& at){
    require(at<=v.size()&&v.size()-at>=4,"truncated Java wire number");uint32_t x=0;
    for(int i=0;i<4;++i)x=(x<<8)|v[at++];
    return x;
}
uint64_t read64(const std::vector<uint8_t>& v,size_t& at){
    require(at<=v.size()&&v.size()-at>=8,"truncated Java wire number");uint64_t x=0;
    for(int i=0;i<8;++i)x=(x<<8)|v[at++];
    return x;
}
uint8_t readbyte(const std::vector<uint8_t>& v,size_t& at){require(at<v.size(),"truncated Java wire tag");return v[at++];}
bool number_ok(int64_t n,const JSpec& s){return n>=s.min&&n<=s.max;}
}
static int invoke_java(size_t op,const BindCArg* a,size_t n,BindCResult* r) noexcept {
    try{
        if(op>=std::size(jops)||!r)return BC_BAD_ARGUMENT;
        const auto& spec=jops[op];if(n!=spec.argc||(!a&&n)||r->kind!=spec.result.kind)return BC_BAD_ARGUMENT;
        std::vector<uint8_t> req;u32(req,UINT32_C(0x424a5632));u32(req,uint32_t(op));u32(req,uint32_t(n));
        for(size_t i=0;i<n;++i){
            const auto& s=spec.ports[i];if(a[i].kind!=s.kind)return BC_BAD_ARGUMENT;
            if(s.kind==BC_I64){if(!number_ok(a[i].number,s))return BC_BAD_ARGUMENT;req.push_back(1);u64(req,std::bit_cast<uint64_t>(a[i].number));}
            else if(s.kind==BC_BOOL){if(a[i].number<0||a[i].number>1)return BC_BAD_ARGUMENT;req.push_back(2);req.push_back(uint8_t(a[i].number));}
            else if(s.kind==BC_BYTES){
                if(a[i].size>s.bound||a[i].size>max_bytes||(!a[i].data&&a[i].size))return BC_BAD_ARGUMENT;
                req.push_back(3);u32(req,uint32_t(a[i].size));
                if(a[i].size)req.insert(req.end(),a[i].data,a[i].data+a[i].size);
            }else return BC_BAD_ARGUMENT;
        }
        verify_jdk();const auto out=run_worker(req,spec.result.kind==BC_BYTES?10+spec.result.bound:14);
        size_t at=0;require(read32(out,at)==UINT32_C(0x424a5632),"worker response magic");
        auto status=readbyte(out,at);
        if(status!=BC_OK){require(at==out.size()&&(status==BC_OVERFLOW||status==BC_FAILED),"invalid worker failure reply");return status;}
        const auto tag=readbyte(out,at);const auto& s=spec.result;
        if(s.kind==BC_I64){require(tag==1,"wrong number response tag");auto x=std::bit_cast<int64_t>(read64(out,at));
            require(at==out.size()&&number_ok(x,s),"number response domain");r->number=x;r->size=0;}
        else if(s.kind==BC_BOOL){require(tag==2,"wrong Bool response tag");auto x=readbyte(out,at);require(at==out.size()&&x<=1,"invalid Bool response");r->number=x;r->size=0;}
        else if(s.kind==BC_BYTES){require(tag==3,"wrong bytes response tag");auto len=read32(out,at);
            require(size_t(len)==out.size()-at&&len<=s.bound&&len<=r->capacity&&(!len||r->data),"invalid byte result bounds");
            if(len)std::memcpy(r->data,out.data()+at,len);
            r->size=len;}
        else return BC_FAILED;
        return BC_OK;
    }catch(const Deadline&){timeouts.fetch_add(1);return BC_FAILED;}
     catch(const std::bad_alloc&){return BC_RESOURCE;}catch(...){return BC_FAILED;}
}
extern "C" size_t bind_java_spawn_count(){return spawned.load();}
extern "C" size_t bind_java_live_count(){return live_children.load();}
extern "C" size_t bind_java_timeout_count(){return timeouts.load();}
extern "C" size_t bind_java_kill_count(){return killed.load();}
extern "C" const char* bind_java_worker_sha256(){return java_worker_sha;}
extern "C" const char* bind_java_modules_sha256(){return java_modules_sha;}
extern "C" int bind_java_set_test_deadline_ms(uint32_t n){if(n<1||n>5000)return BC_BAD_ARGUMENT;timeout_ms.store(n);return BC_OK;}
