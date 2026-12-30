#pragma once
// Linux CLI host authority. Never infer grants from source imports and never
// open a path supplied as a Bind graph argument.
#include "ffi.hpp"
#include "stdlib_host.h"
#include "file_lifecycle.h"
#include "stdlib_cpp_provider.hpp"
#include "generated_host.hpp"
#include "generated_java_host.hpp"
#include <cerrno>
#include <cstring>
#include <fcntl.h>
#include <functional>
#include <optional>
#include <sys/stat.h>
#include <unistd.h>

namespace bind {
namespace detail {
class CliFile {
    int fd_=-1;uint32_t lifecycle_id_=0;
public:
    CliFile()=default;
    CliFile(const CliFile&)=delete;
    CliFile& operator=(const CliFile&)=delete;
    ~CliFile(){if(fd_>=0){if(lifecycle_id_)bind_bfl_close(fd_,BFL_INPUT,lifecycle_id_);else ::close(fd_);}}
    uint32_t lifecycle_id()const{return lifecycle_id_;}
    int get()const{return fd_;}
    void open_regular(const std::string& path,bool output){
        if(path.empty()||path.find('\0')!=std::string::npos)
            throw Error("E_INPUT","empty or invalid CLI endpoint path");
        // O_NONBLOCK prevents opening an attacker-supplied FIFO from blocking
        // before fstat. O_EXCL ensures output never overwrites an existing file.
        const int flags=output?O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW:
                               O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW;
        fd_=::open(path.c_str(),flags,0600);
        if(bind_bfl_enabled()&&!output)lifecycle_id_=bind_bfl_acquire(BFL_OPEN,BFL_INPUT,0,fd_>=0);
        if(fd_<0){const int code=errno;throw Error("E_IO",std::string(output?"cannot exclusively create output endpoint: ":"cannot open input endpoint: ")+std::strerror(code));}
        struct stat info{};
        if(::fstat(fd_,&info)!=0||!S_ISREG(info.st_mode))
            throw Error("E_IO","CLI standard-library endpoint must be a regular file");
    }
};
}
// Explicit authority comes only from caller-supplied CLI flags. An output
// endpoint is a newly-created file; a later execution/IO failure can leave
// it empty or partially written (external IO is not transactional).
inline std::shared_ptr<HostRegistry> make_cli_hosts(bool builtin_c,bool stdlib_local,bool stdlib_cpp,
        std::optional<std::string> input={},std::optional<std::string> output={},
        const std::function<void(const HostRegistry*)>& preflight={},
        const std::set<std::string>& extra_operations={},
        const std::set<std::string>& java_operations={}){
    if((input||output)&&!stdlib_local)
        throw Error("E_INPUT","standard-library endpoint paths require --allow-host stdlib-local");
    if(!builtin_c&&!stdlib_local&&!stdlib_cpp&&extra_operations.empty()&&java_operations.empty()){if(preflight)preflight(nullptr);return {};}
    auto registry=std::make_unique<HostRegistry>();
    if(builtin_c)registry->grant(bind_builtin_c_v1,{"i64_add","pair_adjust","bytes_reverse","counter_new","counter_add","counter_close"});
    if(stdlib_cpp)registry->grant(bind_std_cpp_v1,{"format_i64","join_bytes"});
    if(stdlib_local)registry->grant(bind_std_host_v1,{"input","output","read","write","close","monotonic_ms","wall_ms","os_bytes"});
    if(!extra_operations.empty())registry->grant(bind_generated_c_v1,extra_operations);
    if(!java_operations.empty())registry->grant(bind_generated_java_v1,java_operations);
    // Validate exact checked imports before creating any external endpoint.
    if(preflight)preflight(registry.get());
    // Validate registry manifests and input before creating an output.
    detail::CliFile in,out;
    if(input)in.open_regular(*input,false);
    if(output)out.open_regular(*output,true);
    if(stdlib_local&&bind_std_host_configure(in.get(),out.get())!=BC_OK)
        throw Error("E_IO","standard-library host endpoint setup failed");
    // Provider owns duplicated descriptors. Original caller FDs close on
    // return. Registry lifetime is shared by the VM/scheduler/CLI; final
    // release shuts down the one process's CLI host endpoints.
    return std::shared_ptr<HostRegistry>(registry.release(),[stdlib_local](HostRegistry* r){
        delete r;
        if(stdlib_local)bind_std_host_shutdown();
    });
}
// Separate explicit profile for independently checked typed file input.
// Use the very same preopened regular input and process lifetime, but
// register exactly one byte-reading operation. No graph resource or path.
inline std::shared_ptr<HostRegistry> make_readonly_input_hosts(const std::string& input,
        const std::function<void(const HostRegistry*)>& preflight={}){
    auto registry=std::make_unique<HostRegistry>();
    registry->grant(bind_std_input_v1,{"read_next"});
    if(preflight)preflight(registry.get());
    detail::CliFile in;in.open_regular(input,false);
    if(bind_std_host_configure(in.get(),-1)!=BC_OK)
        throw Error("E_IO","read-only input cursor endpoint setup failed");
    return std::shared_ptr<HostRegistry>(registry.release(),[](HostRegistry* r){delete r;bind_std_host_shutdown();});
}
} // namespace bind
