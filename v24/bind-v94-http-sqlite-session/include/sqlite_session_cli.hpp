#pragma once
#include "ffi.hpp"
#include "sqlite_session_signature.hpp"
#include "sqlite_session.h"
#include "sqlite_cli_host.hpp"
#include "loopback_sequence.h"
#include <functional>
namespace bind {
// Static capability composition only. Original DB resource manifest gets a
// private validation registry, never granted in the graph-visible registry.
inline std::shared_ptr<HostRegistry> make_session_hosts(bool http,unsigned port,unsigned timeout,unsigned req,unsigned reply,unsigned max_requests,const std::function<void(const HostRegistry*)>& preflight){
 auto registry=std::make_unique<HostRegistry>();registry->grant(bind_sqlite_session_v1,{"execute","query"});
 if(http)registry->grant(bind_loopback_sequence_v1,{"receive","reply"});
 if(preflight)preflight(registry.get());
 HostRegistry private_validation;private_validation.grant(bind_sqlite_memory_v1,{"open_memory","exec","query","close"});
 if(bind_sqlite_session_configure()!=BC_OK)throw Error("E_FFI_ABI","exact sealed SQLite session implementation rejected");
 if(http&&bind_sequence_configure(port,timeout,req,reply,max_requests)!=BC_OK){bind_sqlite_session_shutdown();throw Error("E_FFI_DENIED","explicit sequential listener policy rejected");}
 return std::shared_ptr<HostRegistry>(registry.release(),[http](HostRegistry*r){delete r;if(http)bind_sequence_shutdown();bind_sqlite_session_shutdown();});
}
}
