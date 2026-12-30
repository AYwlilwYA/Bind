#pragma once
#include "stdlib_cli_host.hpp"
#include "readonly_input.hpp"
#include <string_view>
namespace bind {
// Atomic publication is an authority boundary, not a general transaction.
// No named temporary and no final path exists until a successful entry Ok.
class AtomicOutput {
 int dir_=-1,fd_=-1;std::string leaf_;bool published_=false;uint32_t dir_id_=0,fd_id_=0;
public:
 AtomicOutput()=default;
 AtomicOutput(const AtomicOutput&)=delete;AtomicOutput& operator=(const AtomicOutput&)=delete;
 ~AtomicOutput(){close_endpoints();}
 void close_endpoints() noexcept{
  if(fd_>=0){if(fd_id_)bind_bfl_close(fd_,BFL_STAGE,fd_id_);else ::close(fd_);fd_=-1;}
  if(dir_>=0){if(dir_id_)bind_bfl_close(dir_,BFL_DIRECTORY,dir_id_);else ::close(dir_);dir_=-1;}
 }
 uint32_t lifecycle_id()const{return fd_id_;}
 void open(const std::string& path){
  if(path.empty()||path.find('\0')!=std::string::npos)throw Error("E_INPUT","invalid output endpoint");
  auto slash=path.find_last_of('/');auto parent=slash==std::string::npos?std::string("."):slash==0?std::string("/"):path.substr(0,slash);leaf_=slash==std::string::npos?path:path.substr(slash+1);
  if(leaf_.empty()||leaf_=="."||leaf_=="..")throw Error("E_INPUT","invalid output leaf");
  dir_=::open(parent.c_str(),O_RDONLY|O_DIRECTORY|O_CLOEXEC);if(bind_bfl_enabled())dir_id_=bind_bfl_acquire(BFL_OPEN,BFL_DIRECTORY,0,dir_>=0);if(dir_<0)throw Error("E_IO","cannot open authorized output directory");
  struct stat st{};if(::fstatat(dir_,leaf_.c_str(),&st,AT_SYMLINK_NOFOLLOW)==0||errno!=ENOENT)throw Error("E_IO","output target already exists or unavailable");
  fd_=::openat(dir_,".",O_TMPFILE|O_RDWR|O_CLOEXEC,0600);if(bind_bfl_enabled())fd_id_=bind_bfl_acquire(BFL_OPEN,BFL_STAGE,dir_id_,fd_>=0);if(fd_<0)throw Error("E_IO","anonymous atomic output staging unavailable");
 }
 int fd()const{return fd_;}bool published()const{return published_;}
 void finish(const Json& value){
  if(!value.is_object()||!value.contains("case")||value.at("case")!=Json("Ok"))return;
  if(::fsync(fd_)!=0)throw Error("E_IO","cannot sync staged output");
  // Kernel publishes this owned inode exclusively; concurrent destinations
  // never overwritten. The proc fd fallback is Linux O_TMPFILE's documented
  // unprivileged route, not a fallback to a named staging file.
  if(::linkat(fd_,"",dir_,leaf_.c_str(),AT_EMPTY_PATH)!=0){
   if(errno!=EPERM&&errno!=ENOENT&&errno!=EINVAL)throw Error("E_IO","exclusive output publication failed");
   const std::string proc="/proc/self/fd/"+std::to_string(fd_);
   if(::linkat(AT_FDCWD,proc.c_str(),dir_,leaf_.c_str(),AT_SYMLINK_FOLLOW)!=0)throw Error("E_IO","exclusive output publication failed");
  }
  published_=true; // Last filesystem operation: no error is raised post-link.
  if(bind_bfl_enabled())bind_bfl_event(BFL_PUBLISH,BFL_STAGE,fd_id_,1,0);
 }
};
inline std::shared_ptr<HostRegistry> make_atomic_output_hosts(AtomicOutput& output,const std::optional<std::string>& input,const std::string& path,const std::function<void(const HostRegistry*)>& preflight){
 auto registry=std::make_unique<HostRegistry>();registry->grant(bind_std_output_v1,{"write_next"});if(input)registry->grant(bind_std_input_v1,{"read_next"});
 if(preflight){preflight(registry.get());}
 detail::CliFile in;if(input){in.open_regular(*input,false);}
 output.open(path);
 if(bind_bfl_enabled())bind_bfl_parents(in.lifecycle_id(),output.lifecycle_id());
 if(bind_std_stream_configure(in.get(),output.fd())!=BC_OK)throw Error("E_IO","atomic output endpoint setup failed");
 return std::shared_ptr<HostRegistry>(registry.release(),[](HostRegistry* r){delete r;bind_std_host_shutdown();});
}
}
