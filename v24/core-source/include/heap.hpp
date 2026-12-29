#pragma once
#include "ir.hpp"
#include "value.hpp"
#include <cstddef>
#include <functional>
#include <mutex>
#include <optional>
#include <stdexcept>
#include <unordered_map>

namespace bind {

struct Program;

struct ClosureData {
    std::shared_ptr<const Program> program;
    std::uint32_t target = 0;
    std::map<std::uint32_t,Ref> captures;
    std::uint64_t revision = 1;
};
using Closure = ClosureData;

struct HeapError : Error {
    HeapError(std::string code_, std::string message):
        Error(std::move(code_),std::move(message)) {}
};

struct Sweep {
    std::size_t marked = 0, reclaimed = 0, live = 0;
    std::vector<std::string> finalizer_failures;
};

struct HeapPressure {
    std::size_t limit,live;
    std::uint64_t allocated,reclaimed;
};
struct ManagedSweep {Sweep sweep;std::uint64_t work;};

class Heap {
public:
    explicit Heap(std::size_t max_objects=2000000);
    Heap(const Heap&) = delete;
    Heap& operator=(const Heap&) = delete;
    ~Heap() noexcept;
    Ref allocate(std::string kind,Value value);
    Ref allocate_closure(ClosureData closure);
    Ref allocate_resource(Value token,std::function<void(Value)> cleanup);
    Ref allocate_typed_resource(std::string resource_id,Value token,std::function<void(Value)> cleanup);
    std::string resource_type(Ref ref) const;

    Value get(Ref ref) const; // shared immutable value copy, never deep copy
    Value read(Ref ref) const { return get(ref); }
    void write(Ref ref,Value value);
    std::string kind(Ref ref) const;
    ClosureData closure(Ref ref) const;
    bool alive(Ref ref) const;
    std::size_t live() const;
    std::uint64_t allocated() const;
    std::uint64_t reclaimed() const;

    // Safe-point operation: the embedding VM supplies all active frame,
    // pending event/activation and retained-result roots. Merely storing a
    // Ref in a C++ variable is not a root.
    Sweep collect(const std::vector<Value>& roots={});
    HeapPressure pressure() const;
    // Bounded managed-only collection. Owner supplies every root including
    // operation temporaries. Never executes a resource cleanup callback.
    ManagedSweep collect_managed(const std::vector<Value>& roots,std::uint64_t max_work);

private:
    struct Cell {
        std::string kind;
        Value value;
        std::optional<ClosureData> closure;
        std::vector<Ref> data_refs; // cached immutable value edges
        std::function<void(Value)> cleanup;
    };
    Cell& require(Ref);
    const Cell& require(Ref) const;
    Ref insert(Cell);
    void validate_refs(const std::vector<Ref>&) const;
    struct WorkBudget;
    static std::vector<Ref> references(const Value&,WorkBudget* work=nullptr);
    Sweep collect_impl(const std::vector<Value>&,WorkBudget*,bool managed_only);
    static void cleanup_cell(Cell&,std::vector<std::string>* failures) noexcept;

    const std::uint64_t identity_;
    const std::size_t max_objects_;
    mutable std::mutex lock_;
    std::unordered_map<std::uint64_t,Cell> cells_;
    std::uint64_t next_id_ = 1;
    std::uint64_t allocated_ = 0;
    std::uint64_t reclaimed_ = 0;
};

} // namespace bind
