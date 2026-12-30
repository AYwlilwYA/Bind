#pragma once
// Host-only, statically trusted SQLite registration. No graph-supplied path.
// This narrow initial profile is interpreted synchronous isolated memory DB.
#include "bind_c_abi.h"
#include "ffi.hpp"
#include <functional>
#include <memory>
#include <cstdint>
extern "C" {
extern const BindCManifest bind_sqlite_memory_v1;
int bind_db_prepare_verified(void);
int bind_db_image_verified(void);
uint64_t bind_db_open_total(void);
uint64_t bind_db_release_total(void);
size_t bind_db_live_connections(void);
size_t bind_db_close_failures(void);
}
namespace bind {
inline std::shared_ptr<HostRegistry> make_sqlite_memory_hosts(const std::function<void(const HostRegistry*)>& preflight){
    // Metadata/type validation and all required imports first; no dynamic
    // library is loaded simply because source declares a capability.
    auto registry=std::make_shared<HostRegistry>();
    registry->grant(bind_sqlite_memory_v1,{"open_memory","exec","query","close"});
    if(preflight)preflight(registry.get());
    if(bind_db_prepare_verified()!=BC_OK)
        throw Error("E_FFI_ABI","trusted sqlite-memory sealed C library identity not verified");
    return registry;
}
}
