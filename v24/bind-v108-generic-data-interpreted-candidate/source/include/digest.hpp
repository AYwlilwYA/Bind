#pragma once
#include <string>
#include <string_view>

namespace bind {
// Portable SHA-256 of exact bytes, lowercase 64-character hex.
std::string sha256_bytes(std::string_view bytes);
}
