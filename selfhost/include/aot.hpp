#pragma once
#include "ir.hpp"
#include <cstdint>
#include <string>

namespace bind {
// AOT uses the native C++ call stack, so its configured depth is deliberately
// bounded more conservatively than the explicit-stack interpreter.
inline constexpr uint32_t AOT_DEFAULT_FRAMES = 256;

// Compile checked IR into C++ basic blocks and direct native calls. This is a
// derived projection, not a serialized program or an interpreter wrapper.
std::string emit_aot(const Program&, uint32_t max_frames=AOT_DEFAULT_FRAMES);

// Compile a fresh executable using the local C++ compiler, never overwrite an
// existing output. Generated executables have no Python or VM dispatch link.
void build_aot(const Program&, const std::string& output,
               const std::string& include_dir, const std::string& source_dir,
               const std::string& compiler="g++", uint32_t max_frames=AOT_DEFAULT_FRAMES);
// Resumable native continuations using the shared activation/scheduler kernel.
// Explicit opt-in: synchronous AOT remains available and unchanged.
// SHA-256 of the exact provider object linked into this compiler executable.
// Empty in a custom/unpinned compiler; async artifact build fails closed.
std::string trusted_c_provider_sha256();
// Independent compiled C event provider object linked by the trusted CLI.
std::string trusted_event_provider_sha256();
std::string emit_async_aot(const Program&, uint32_t max_frames=AOT_DEFAULT_FRAMES);
void build_async_aot(const Program&, const std::string& output,
                     const std::string& include_dir, const std::string& source_dir,
                     const std::string& compiler="g++", uint32_t max_frames=AOT_DEFAULT_FRAMES);
}
