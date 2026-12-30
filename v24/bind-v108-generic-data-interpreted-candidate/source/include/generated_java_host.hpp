#pragma once
#include "bind_c_abi.h"
#include <set>
#include <string>
extern "C" const BindCManifest bind_generated_java_v1;
extern "C" size_t bind_java_spawn_count();
extern "C" size_t bind_java_live_count();
extern "C" size_t bind_java_timeout_count();
extern "C" size_t bind_java_kill_count();
extern "C" const char* bind_java_worker_sha256();
extern "C" const char* bind_java_modules_sha256();
namespace bind {
inline bool java_generated_profile(const std::string& s){return s=="jvm-add-exact"||s=="jvm-mismatch"||s=="jvm-copy-bytes"||s=="jvm-bigint-long";}
inline std::set<std::string> java_generated_grants(const std::set<std::string>& profiles){std::set<std::string> ops;
if(profiles.contains("jvm-add-exact"))ops.emplace("add_exact");
if(profiles.contains("jvm-mismatch"))ops.emplace("mismatch");
if(profiles.contains("jvm-copy-bytes"))ops.emplace("copy_bytes");
if(profiles.contains("jvm-bigint-long"))ops.emplace("bigint_long");
return ops;}
}
