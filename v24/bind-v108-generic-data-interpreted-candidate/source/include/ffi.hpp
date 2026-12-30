#pragma once
#include "ir.hpp"
#include "heap.hpp"
#include "bind_c_abi.h"
#include <memory>
#include <map>
#include <set>

namespace bind {
using ForeignArguments=std::map<std::string,Value,std::less<>>;

// A registry is explicitly created/granted by the trusted host, never by
// graph source. Registered native providers must have static lifetime; no
// untrusted DSO loading or arbitrary symbol→function-pointer casts.
class HostRegistry {
public:
    HostRegistry();
    ~HostRegistry();
    HostRegistry(const HostRegistry&)=delete;
    HostRegistry& operator=(const HostRegistry&)=delete;
    static std::shared_ptr<HostRegistry> with_builtin_c();
    void grant(const BindCManifest& provider,const std::set<std::string>& operations);
    void require_import(const Import&) const;
    Value invoke(const Import&,const ForeignArguments&,Heap&,std::uint64_t context=0,
                 std::uint64_t revision=0);
private:
    struct Impl;
    std::unique_ptr<Impl> p_;
};
} // namespace bind
