#pragma once
#include "ir.hpp"
#include <chrono>
#include <functional>
#include <memory>
#include <stop_token>

namespace bind {
// Trusted host registration, not a grant expressed in the Bind graph. A
// callback may inspect only immutable candidate data and run isolated checks.
struct ValidationCandidate {
    std::string store_id;
    uint64_t parent=0,revision=0;
    std::string content_hash,snapshot_hash;
    std::shared_ptr<const Json> graph;
    std::shared_ptr<const Program> program;
};
struct ValidationControl {
    std::chrono::steady_clock::time_point deadline;
    std::stop_token stop;
    // Cooperative cancellation/deadline: may throw; no forced thread kill.
    void checkpoint() const;
};
struct ValidatorPolicy {
    std::string id;
    std::function<bool(const ValidationCandidate&,const ValidationControl&)> callback;
    std::chrono::milliseconds timeout{5000};
};
// Only host-selected, built-in identities are available to CLI. No source
// path, executable, arbitrary symbol or C/C++ code is loaded by this API.
ValidatorPolicy registered_validator(std::string_view id,
    std::chrono::milliseconds timeout=std::chrono::milliseconds(5000));
} // namespace bind
