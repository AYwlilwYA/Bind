#pragma once
#include "ffi.hpp"
#include "loopback_sequence_signature.hpp"
#include "loopback_sequence.h"
#include <functional>
namespace bind {
inline std::shared_ptr<HostRegistry> make_sequence_hosts(unsigned port,unsigned timeout,unsigned req,unsigned reply,unsigned max_requests,const std::function<void(const HostRegistry*)>& preflight){
 auto registry=std::make_unique<HostRegistry>();registry->grant(bind_loopback_sequence_v1,{"receive","reply"});if(preflight)preflight(registry.get());
 if(bind_sequence_configure(port,timeout,req,reply,max_requests)!=BC_OK)throw Error("E_FFI_DENIED","explicit bounded sequential listener policy rejected");
 return std::shared_ptr<HostRegistry>(registry.release(),[](HostRegistry*r){delete r;bind_sequence_shutdown();});
}
}
