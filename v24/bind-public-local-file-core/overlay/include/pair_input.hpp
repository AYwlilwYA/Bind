#pragma once
#include "atomic_output.hpp"
#include "digest.hpp"
#include <sys/mman.h>
#include <sys/syscall.h>
#include <linux/memfd.h>
#include <array>
namespace bind {
class PairFd {
 int fd_=-1;
public:
 PairFd()=default;PairFd(const PairFd&)=delete;PairFd& operator=(const PairFd&)=delete;
 ~PairFd(){if(fd_>=0)::close(fd_);}
 int get()const{return fd_;}
 void reset(int n){if(fd_>=0)::close(fd_);fd_=n;if(n<0)throw Error("E_IO","explicit input open or immutable snapshot failed");}
};
inline void pair_open(PairFd& result,const std::string& path){
 if(path.empty()||path.find('\0')!=std::string::npos)throw Error("E_INPUT","invalid explicit input path");
 PairFd d;d.reset(::open(path.front()=='/'?"/":".",O_RDONLY|O_DIRECTORY|O_CLOEXEC));
 size_t pos=path.front()=='/'?1:0;
 for(;;){
  auto slash=path.find('/',pos);auto part=path.substr(pos,slash==std::string::npos?std::string::npos:slash-pos);
  if(part.empty()||part=="."||part=="..")throw Error("E_INPUT","input path must have explicit non-traversing components");
  if(slash==std::string::npos){result.reset(::openat(d.get(),part.c_str(),O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC));return;}
  int fd=::openat(d.get(),part.c_str(),O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);d.reset(fd);pos=slash+1;
 }
}
inline bool pair_same_stat(const struct stat&a,const struct stat&b){
 return a.st_dev==b.st_dev&&a.st_ino==b.st_ino&&a.st_size==b.st_size&&a.st_mtim.tv_sec==b.st_mtim.tv_sec&&a.st_mtim.tv_nsec==b.st_mtim.tv_nsec&&a.st_ctim.tv_sec==b.st_ctim.tv_sec&&a.st_ctim.tv_nsec==b.st_ctim.tv_nsec;
}
inline std::shared_ptr<HostRegistry> make_pair_stream_hosts(AtomicOutput& output,const std::string& first,const std::string& second,const std::string& first_sha,const std::string& second_sha,const std::string& path,const std::function<void(const HostRegistry*)>& preflight,Json& capture){
 auto registry=std::make_unique<HostRegistry>();registry->grant(bind_std_input_pair_v1,{"read_first","read_second"});registry->grant(bind_std_output_v1,{"write_next"});if(preflight)preflight(registry.get());
 std::array<PairFd,2> original,snapshots;std::array<struct stat,2> before{};std::array<std::string,2> paths{first,second},digests{first_sha,second_sha};std::array<std::string,2> data;
 for(size_t i=0;i<2;++i){pair_open(original[i],paths[i]);if(::fstat(original[i].get(),&before[i])||!S_ISREG(before[i].st_mode)||before[i].st_size<0||before[i].st_size>65536)throw Error("E_RESOURCE","bounded regular pair input required");}
 if(before[0].st_dev==before[1].st_dev&&before[0].st_ino==before[1].st_ino)throw Error("E_INPUT","pair input endpoint identities must differ");
 for(size_t i=0;i<2;++i){
  char buf[4096];for(;;){ssize_t n;do{n=::read(original[i].get(),buf,sizeof buf);}while(n<0&&errno==EINTR);if(n<0)throw Error("E_IO","pair input read failed");if(!n)break;if(size_t(n)>65536-data[i].size())throw Error("E_RESOURCE","pair input grew beyond bounded snapshot");data[i].append(buf,size_t(n));}
  struct stat after{};if(::fstat(original[i].get(),&after)||!pair_same_stat(before[i],after)||data[i].size()!=size_t(before[i].st_size))throw Error("E_STALE","pair input changed during snapshot");
  if(sha256_bytes(data[i])!=digests[i])throw Error("E_FFI_DENIED","explicit pair input digest differs");
 }
 for(size_t i=0;i<2;++i){struct stat after{};if(::fstat(original[i].get(),&after)||!pair_same_stat(before[i],after))throw Error("E_STALE","pair input set changed during capture");}
 Json::Array rows;
 for(size_t i=0;i<2;++i){
  snapshots[i].reset(int(::syscall(SYS_memfd_create,"bind-pair-input",MFD_CLOEXEC|MFD_ALLOW_SEALING)));size_t used=0;
  while(used<data[i].size()){ssize_t n=::write(snapshots[i].get(),data[i].data()+used,data[i].size()-used);if(n<0&&errno==EINTR)continue;if(n<=0)throw Error("E_IO","pair snapshot write failed");used+=size_t(n);}
  if(::lseek(snapshots[i].get(),0,SEEK_SET)<0||::fcntl(snapshots[i].get(),F_ADD_SEALS,F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL)<0)throw Error("E_IO","immutable pair input snapshot unavailable");
  rows.emplace_back(Json::Object{{"slot",i==0?"first":"second"},{"sha256",digests[i]},{"bytes",int64_t(data[i].size())}});
 }
 output.open(path);
 if(bind_std_pair_stream_configure(snapshots[0].get(),snapshots[1].get(),output.fd())!=BC_OK)throw Error("E_IO","pair stream endpoint setup failed");
 capture=Json(std::move(rows));
 return std::shared_ptr<HostRegistry>(registry.release(),[](HostRegistry* r){delete r;bind_std_host_shutdown();});
}
}
