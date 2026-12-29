#pragma once
#include "ffi.hpp"
#include "sqlite_snapshot_session_signature.hpp"
#include "sqlite_snapshot_session.h"
#include "sqlite_cli_host.hpp"
#include "loopback_sequence.h"
#include <functional>
namespace bind {
inline std::shared_ptr<HostRegistry> make_snapshot_session_hosts(bool http,bool readonly,const std::optional<std::string>&input,const std::optional<std::string>&output,unsigned port,unsigned timeout,unsigned req,unsigned reply,unsigned max_requests,const std::function<void(const HostRegistry*)>& preflight){
 auto registry=std::make_unique<HostRegistry>();registry->grant(bind_snapshot_session_v1,readonly?std::set<std::string>{"query"}:std::set<std::string>{"execute","query","publish"});
 if(http)registry->grant(bind_loopback_sequence_v1,{"receive","reply"});
 if(preflight)preflight(registry.get());
 HostRegistry private_validation;private_validation.grant(bind_sqlite_snapshot_v1,{"open_snapshot","exec","query","publish","close"});
 int rc=bind_snapshot_session_configure(input?input->c_str():nullptr,output?output->c_str():nullptr);
 if(rc==2)throw Error("E_RESOURCE","SQLite snapshot input exceeds exact bounded image size");
 if(rc==3)throw Error("E_SCHEMA","SQLite snapshot is not the supported standalone rollback-format 4096-byte-page image");
 if(rc==4)throw Error("E_IO","SQLite snapshot output exists or has sidecar; no overwrite");
 if(rc==5)throw Error("E_FFI_ABI","SQLite snapshot provider exact preparation failed");
 if(rc)throw Error("E_IO","SQLite snapshot input/output endpoint refused");
 if(http&&bind_sequence_configure(port,timeout,req,reply,max_requests)!=BC_OK){bind_snapshot_session_shutdown();throw Error("E_FFI_DENIED","explicit sequential listener policy rejected");}
 return std::shared_ptr<HostRegistry>(registry.release(),[http](HostRegistry*r){delete r;if(http)bind_sequence_shutdown();bind_snapshot_session_shutdown();});
}
}
