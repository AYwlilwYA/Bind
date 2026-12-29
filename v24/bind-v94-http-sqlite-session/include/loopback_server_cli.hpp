#pragma once
#include "ffi.hpp"
#include "loopback_server_signature.hpp"
#include "loopback_server.h"
#include <functional>
namespace bind {
inline std::shared_ptr<HostRegistry> make_server_hosts(unsigned port,unsigned timeout,unsigned req,unsigned reply,const std::function<void(const HostRegistry*)>& preflight){
 auto registry=std::make_unique<HostRegistry>();registry->grant(bind_loopback_server_v1,{"receive","reply"});if(preflight)preflight(registry.get());
 if(bind_server_configure(port,timeout,req,reply)!=BC_OK)throw Error("E_FFI_DENIED","explicit loopback listener policy rejected");
 return std::shared_ptr<HostRegistry>(registry.release(),[](HostRegistry*r){delete r;bind_server_shutdown();});
}
}
