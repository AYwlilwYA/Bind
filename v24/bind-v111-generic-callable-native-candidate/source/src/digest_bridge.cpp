// Keep C++ namespace bind out of the POSIX socket TU (POSIX bind symbol).
// Reuse the exact existing runtime SHA implementation; no new hash algorithm.
#include "digest.hpp"
#include <cstddef>
#include <string_view>
extern "C" bool bind_java_match_sha256(const void* data,size_t size,const char* hex) noexcept {
    try{return bind::sha256_bytes(std::string_view(static_cast<const char*>(data),size))==hex;}
    catch(...){return false;}
}
