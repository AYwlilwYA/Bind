#pragma once
#include "ffi.hpp"
#include <functional>
#include <memory>
#include <set>
#include <string>
extern "C" { extern const BindCManifest bind_jvm_objects_v1; size_t bind_jvm_objects_stats(unsigned); }
namespace bind {
inline const std::map<std::string,std::string,std::less<>>& jvm_object_grant_table(){
static const std::map<std::string,std::string,std::less<>> table={
{"jvm-objects-bitset-open","bitset_open"},
{"jvm-objects-bitset-set-range","bitset_set_range"},
{"jvm-objects-bitset-get","bitset_get"},
{"jvm-objects-bitset-flip","bitset_flip"},
{"jvm-objects-bitset-count","bitset_count"},
{"jvm-objects-bitset-bytes","bitset_bytes"},
{"jvm-objects-bitset-close","bitset_close"},
{"jvm-objects-crc-open","crc_open"},
{"jvm-objects-crc-update","crc_update"},
{"jvm-objects-crc-value","crc_value"},
{"jvm-objects-crc-reset","crc_reset"},
{"jvm-objects-crc-close","crc_close"},
}; return table; }
inline bool jvm_object_profile(const std::string&s){return jvm_object_grant_table().contains(s);}
inline std::shared_ptr<HostRegistry> make_jvm_object_hosts(const std::set<std::string>&profiles,const std::function<void(const HostRegistry*)>&preflight){
if(profiles.empty())throw Error("E_FFI_DENIED","no JVM resource capability granted");
std::set<std::string> operations;for(const auto&profile:profiles){auto found=jvm_object_grant_table().find(profile);if(found==jvm_object_grant_table().end())throw Error("E_FFI_DENIED","unknown or mixed JVM resource profile");operations.insert(found->second);}
auto registry=std::make_shared<HostRegistry>();registry->grant(bind_jvm_objects_v1,operations);if(preflight)preflight(registry.get());return registry;
}
}
