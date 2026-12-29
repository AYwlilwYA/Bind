#pragma once
#include "ffi.hpp"
#include "loopback_signature.hpp"
#include "loopback_transport.h"
#include <functional>
namespace bind {
inline std::shared_ptr<HostRegistry> make_loopback_hosts(unsigned port,unsigned timeout,unsigned cap,const std::function<void(const HostRegistry*)>& preflight){
 auto registry=std::make_unique<HostRegistry>();registry->grant(bind_loopback_transport_v1,{"exchange"});if(preflight)preflight(registry.get());
 if(bind_loopback_configure(port,timeout,cap)!=BC_OK)throw Error("E_FFI_DENIED","explicit loopback endpoint policy rejected");
 return std::shared_ptr<HostRegistry>(registry.release(),[](HostRegistry*r){delete r;bind_loopback_shutdown();});
}
}
