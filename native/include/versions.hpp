#pragma once
#include "ir.hpp"
#include "value.hpp"
#include "validators.hpp"
#include <map>
#include <mutex>
#include <optional>

namespace bind {

struct VersionPin {
    std::uint64_t revision = 0;
    std::shared_ptr<const Program> program;
    std::shared_ptr<const Json> graph;
};

struct VersionSweep {
    std::size_t reclaimed=0,live=0;
    std::uint64_t head=0;
    std::vector<std::uint64_t> removed;
};

// In-process authoritative immutable graph snapshots and checked/lowered
// programs. Head + explicit Program/graph pins keep snapshots available.
// Closures retain their exact shared Program independently of creator roots.
// This is not a disk/distributed transaction service.
class VersionStore {
public:
    explicit VersionStore(const Json& graph,ValidatorPolicy validator={},std::stop_token stop={});
    VersionStore(const VersionStore&) = delete;
    VersionStore& operator=(const VersionStore&) = delete;
    std::uint64_t current() const;
    VersionPin pin(std::optional<std::uint64_t> revision={}) const;
    std::uint64_t bind(const Json::Array& path,const Json& value,
                       std::optional<std::uint64_t> expected={},
                       bool allow_incompatible=false,std::stop_token stop={});
    std::uint64_t rollback(std::uint64_t target,
                           std::optional<std::uint64_t> expected={},
                           bool allow_incompatible=false,std::stop_token stop={});
    VersionSweep collect();
    std::size_t live() const;
    Json export_snapshot(std::optional<std::uint64_t> revision={}) const;
    static std::unique_ptr<VersionStore> restore_snapshot(const Json&,ValidatorPolicy validator={},
        std::stop_token stop={},std::optional<std::string> expected_store_id={});
    Json validation_receipt(std::optional<std::uint64_t> revision={}) const;
    // Diagnostic witness: unchanged immutable subtree identity.
    bool shares(std::uint64_t first,std::uint64_t second,const Json::Array& path) const;

private:
    using Segment = std::variant<std::string,std::size_t>;
    using Path = std::vector<Segment>;
    using Overlays=std::map<Path,Value>;
    struct Snapshot {
        std::uint64_t parent=0;
        Value value;
        Overlays overlays;
        std::shared_ptr<const Json> graph;
        std::shared_ptr<const Program> program;
        Json receipt;
    };

    const Snapshot& require(std::uint64_t) const;
    void expect(std::optional<std::uint64_t>) const;
    static Path path_of(const Json::Array&);
    static bool within(const Path& parent,const Path& child);
    static Value set_at(std::optional<Value> node,const Path&,std::size_t,const Value&);
    static Value get_at(Value,const Path&);
    Value resolved(const Overlays&) const;
    std::uint64_t publish(Value,Overlays,std::uint64_t parent,std::uint64_t rev,
                          std::shared_ptr<const Program> old,bool,std::stop_token);
    Json make_envelope(std::uint64_t,const Snapshot&) const;
    Json validate(std::uint64_t,const Snapshot&,const ValidationControl&) const;
    void reject_reentry() const;
    static std::vector<std::string> incompatibilities(const Program&,const Program&);

    mutable std::mutex lock_;
    Value base_;
    std::string store_id_;
    ValidatorPolicy validator_;
    std::map<std::uint64_t,Snapshot> versions_;
    std::uint64_t head_=1,next_=2;
};
} // namespace bind
