#pragma once
#include "bind_c_abi.h"
#include <set>
#include <string>
extern "C" const BindCManifest bind_generated_c_v1;
namespace bind {
inline bool generated_profile(const std::string& s){return s=="zlib-crc32"||s=="zlib-adler32"||s=="zlib-combine";}
inline std::set<std::string> generated_operation_grants(const std::set<std::string>& profiles){std::set<std::string> ops;
if(profiles.contains("zlib-crc32"))ops.emplace("crc32");
if(profiles.contains("zlib-adler32"))ops.emplace("adler32");
if(profiles.contains("zlib-combine"))ops.emplace("crc32_combine");
return ops;}
}
