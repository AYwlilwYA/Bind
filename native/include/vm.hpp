#pragma once
#include "value_ops.hpp"
#include <functional>
#include <memory>
#include <optional>
#include <string_view>

namespace bind {
using Arguments=std::map<std::string,Value,std::less<>>;
struct Limits {
    uint64_t max_steps=10'000'000;
    size_t max_frames=65'536;
};

enum class VMState { Ready, Paused, Returned, Failed, Cancelled };
enum class PauseKind { Emit, Wait, Spawn, Join, GroupNew, GroupClose, GroupCancel,
                       Now, CellRead, CellWrite, AtomicBegin, AtomicEnd, ForeignCall };
struct Pause {
    PauseKind kind;
    uint64_t context=0,version=1;
    std::shared_ptr<const Program> program;
    std::string text; // event or target definition ID
    Arguments bindings;
    std::vector<Value> args;
    int32_t slot=-1;
};

class VM;
class NativeFrame;
class HostRegistry;
namespace sched { class Scheduler; }
using NativeEntry=void(*)(NativeFrame&);
struct NativeCode {
    std::shared_ptr<const Program> program;
    std::vector<NativeEntry> entries; // dense DefID -> generated continuation
    std::shared_ptr<const void> lifetime; // optional native module pin
};
using NativeResolver=std::function<std::shared_ptr<const NativeCode>(const std::shared_ptr<const Program>&)>;

// A statically generated continuation receives only this activation kernel,
// not a VM instruction or AST. Enter at saved pc(), follow native labels and
// tick static source locations/budget. Return after a call, end, pause or
// exhausted quantum; primitive/closure/slot primitives share VM semantics.
class NativeFrame {
    friend class VM;
    VM* vm_;
    uint64_t* remaining_;
    explicit NativeFrame(VM& vm,uint64_t& remaining):vm_(&vm),remaining_(&remaining){}
public:
    size_t pc() const;
    bool tick(size_t next_pc,std::string_view path);
    void jump(size_t pc);
    uint64_t context() const;
    Heap& heap();
    Value pop();
    std::vector<Value> pop_values(size_t);
    void push(Value);
    Value load(int32_t slot);
    void bind(int32_t slot,Value);
    void unbind(int32_t slot);
    void dup();
    void call(uint32_t target,const std::vector<uint32_t>& edges);
    void closure(uint32_t target,const std::vector<uint32_t>& edges,const std::vector<int32_t>& refs);
    void invoke(const std::vector<std::string>& ports);
    bool primitive(Prim,size_t argc); // true iff scheduler pause requested
    void end(int32_t reason);
    void emit(bool has_target,std::string_view event);
    void wait(int32_t slot,bool has_timeout,std::string_view event);
    void spawn(uint32_t target,int32_t bind_slot,const std::vector<uint32_t>& edges);
    void join(int32_t slot);
    void atomic_begin();
    void atomic_end();
    void foreign_call(uint32_t import_index,const std::vector<uint32_t>& edges);
};

// Native stack-machine. The constructor prepares constants, type descriptors
// and metadata, then dispatch reads only lowered native instructions. No
// runtime JSON AST interpretation or host recursion for Bind calls.
class VM {
public:
    class Checkpoint {
        friend class VM;
        std::shared_ptr<const void> data_;
        explicit Checkpoint(std::shared_ptr<const void> d):data_(std::move(d)){}
    public:
        Checkpoint()=default;
    };
    explicit VM(std::shared_ptr<const Program>,Limits={},std::shared_ptr<Heap> heap={},
                uint64_t revision=1,std::function<uint64_t()> id_allocator={},
                NativeResolver native={},std::shared_ptr<HostRegistry> hosts={});
    ~VM();
    VM(const VM&)=delete;
    VM& operator=(const VM&)=delete;
    VM(VM&&) noexcept;
    VM& operator=(VM&&) noexcept;

    void start(std::string_view target={},const Arguments& args={});
    void start_closure(Ref,const Arguments& args={});
    VMState run_slice(uint64_t max_instructions=std::numeric_limits<uint64_t>::max());
    VMState state() const noexcept;
    const Pause& pause() const;
    void resume(Value={});
    void execute_foreign(); // only the registered host can resolve ForeignCall
    void set_action_guard(std::function<void(uint64_t)> guard);
    void cancel(std::string message="cancelled");
    void fail(std::string code,std::string message);

    // Replay safe region only: checkpoint the AtomicBegin pause; restore
    // locals/continuations but not consumed dispatch budget or global IDs.
    Checkpoint snapshot() const;
    void restore(const Checkpoint&);

    Value call(std::string_view target={},const Arguments& args={});
    Value call_closure(Ref,const Arguments& args={});
    const Value& result() const;
    const Value& raw_value() const;
    const std::string& exit_reason() const;
    const std::vector<std::string>& exits() const;
    const std::optional<Trap>& trap() const noexcept;
    uint64_t steps() const noexcept;
    uint64_t native_regions() const noexcept;
    uint64_t max_native_region_ticks() const noexcept;
    size_t peak_frames() const noexcept;
    uint64_t root_context() const noexcept;
    uint64_t root_revision() const noexcept;
    uint64_t current_context() const noexcept;
    std::vector<uint64_t> active_contexts() const;
    std::optional<uint64_t> context_revision(uint64_t context) const;
    Json debug_position() const;
    std::vector<Value> roots() const;
    std::vector<Value> roots(const Checkpoint&) const;
    void release_result();
    Heap& heap() noexcept;
    const Heap& heap() const noexcept;
    // A shared heap may only collect at a global scheduling safe point with
    // every suspended VM/checkpoint/event root supplied by its embedding host.
    Sweep collect(const std::vector<Value>& extra_roots={});

private:
    friend class NativeFrame;
    friend class sched::Scheduler;
    using ForeignDispatch=std::function<Value(const Import&,const Arguments&,Heap&,uint64_t,uint64_t)>;
    void execute_foreign_with(const ForeignDispatch&);
    struct Impl;
    std::unique_ptr<Impl> p_;
};
} // namespace bind
