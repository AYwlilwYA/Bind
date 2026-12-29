#pragma once
#include "ffi.hpp"
#include "directory_signature.hpp"
#include "directory_transport.h"
#include <functional>
namespace bind {
inline std::shared_ptr<HostRegistry> make_directory_hosts(const std::string& path,unsigned cap,const std::function<void(const HostRegistry*)>& preflight){
 auto registry=std::make_unique<HostRegistry>();registry->grant(bind_directory_transport_v1,{"list"});if(preflight)preflight(registry.get());
 if(bind_directory_configure(path.c_str(),cap)!=BC_OK)throw Error("E_FFI_DENIED","explicit directory path policy rejected");
 return std::shared_ptr<HostRegistry>(registry.release(),[](HostRegistry*r){delete r;bind_directory_shutdown();});
}
}
