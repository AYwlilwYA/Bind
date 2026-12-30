#pragma once
#include "value_ops.hpp"
#include <functional>
#include <array>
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
    uint32_t atomic_region=UINT32_MAX; // derived from actual executing checked instruction
    uint64_t atomic_begin_step=0; // identity of this activation, unchanged across retry
};
// Detached immutable MVCC observations from the exact active transaction.
// Before = first observed base; tentative = staged overlay or that base.
struct CellObservation {uint64_t version=0;Value before,tentative;bool written=false;};
using CommitObservations=std::map<std::string,CellObservation,std::less<>>;
enum class CommitGuardStage { None, Observe, Checking, Passed, Rejected };

class VM;
class NativeFrame;
class HostRegistry;
class RuntimeTrace;
class ClosedFloatAdmission;
class GcRoots;
namespace sched { class Scheduler; }
using NativeEntry=void(*)(NativeFrame&);
// Opaque native admission minted only by the real independent schema5
// verifier with exact public canonical checked-IR digest. The token owns
// that exact immutable Program, not a caller-asserted schema number.
// Existing checked integer operation family; ConstInt is a prepared
// constant, not an operand-consuming integer operation.
inline constexpr bool checked_integer_operand_op(Op op) noexcept {
    switch(op){
    case Op::IntBinary:case Op::BitBinary:case Op::BitUnary:
    case Op::Shift:case Op::IntCompare:case Op::CastInt:return true;
    default:return false;
    }
}
class NativeV5Admission final {
    const std::shared_ptr<const Program> program_;
    const std::string checked_ir_sha256_;
    const std::shared_ptr<const ClosedFloatAdmission> closed_;
    NativeV5Admission(std::shared_ptr<const Program> program,std::string digest,std::shared_ptr<const ClosedFloatAdmission> closed={})
        :program_(std::move(program)),checked_ir_sha256_(std::move(digest)),closed_(std::move(closed)){}
    friend std::shared_ptr<const NativeV5Admission> verify_native_v5(const Json&,std::string_view);
    friend std::shared_ptr<const NativeV5Admission> verify_native_v5_width_plan(const Json&,std::string_view,std::string_view);
    friend std::shared_ptr<const NativeV5Admission> verify_native_v5_plan(const Json&,std::string_view,std::string_view,std::string_view);
    friend std::shared_ptr<const NativeV5Admission> verify_native_v5_float_plan(const Json&,std::string_view,std::string_view,std::string_view);
    friend std::shared_ptr<const NativeV5Admission> verify_native_v5_closed_float_plan(const Json&,std::string_view,std::string_view,std::string_view,std::string_view);
public:
    bool managed_float_plan()const noexcept{return program_->extended_float;}
    bool managed_closed_float_plan()const noexcept{return bool(closed_);}
    const std::shared_ptr<const ClosedFloatAdmission>& closed_float_proof()const noexcept{return closed_;}
    const std::shared_ptr<const Program>& program()const noexcept{return program_;}
    const std::string& checked_ir_sha256()const noexcept{return checked_ir_sha256_;}
    // Only the distinct exact width-plan factory may construct a token
    // owning such a Program. The historical factory still rejects it.
    bool managed_width_plan()const noexcept{return program_->source_schema==1&&program_->extended_scalar;}
};
std::shared_ptr<const NativeV5Admission> verify_native_v5(const Json&,std::string_view expected_sha256);
// Trusted fixed driver passes its compiled width-plan identity, not wire
// metadata. This does not attest arbitrary hostile native code.
std::shared_ptr<const NativeV5Admission> verify_native_v5_width_plan(
    const Json&,std::string_view expected_sha256,std::string_view width_plan_sha256);
// Unified actual plan: independent Program requirements determine which
// markers must be present, none supplied for an unused gate family.
// Empty string means absent, never implicit permission. Both markers
// (when needed) bind the same canonical checked Program, not each other.
std::shared_ptr<const NativeV5Admission> verify_native_v5_plan(
    const Json&,std::string_view expected_sha256,std::string_view width_plan_sha256,
    std::string_view scheduler_plan_sha256);
std::shared_ptr<const NativeV5Admission> verify_native_v5_float_plan(const Json&,std::string_view expected_sha256,std::string_view float_sha256,std::string_view width_sha256);
std::shared_ptr<const NativeV5Admission> verify_native_v5_closed_float_plan(const Json&,std::string_view expected_sha256,
    std::string_view float_sha256,std::string_view width_sha256,std::string_view closed_sha256);
struct NativeCode {
    std::shared_ptr<const Program> program;
    std::vector<NativeEntry> entries; // dense DefID -> generated continuation
    std::shared_ptr<const void> lifetime; // optional native module pin
    std::shared_ptr<const NativeV5Admission> verified_v5{};
};
using NativeResolver=std::function<std::shared_ptr<const NativeCode>(const std::shared_ptr<const Program>&)>;
// The trusted fixed compiled driver alone constructs this exact generated
// bank plan. Public SDK raw resolver/NativeCode cannot construct it.
class ClosedFloatNativePlan;
namespace host_direct {
std::shared_ptr<const ClosedFloatNativePlan> closed_float_native_plan(std::shared_ptr<const NativeV5Admission>);
}
class ClosedFloatNativePlan final {
    const std::shared_ptr<const NativeCode> code_;
    explicit ClosedFloatNativePlan(std::shared_ptr<const NativeCode> code):code_(std::move(code)){}
    friend std::shared_ptr<const ClosedFloatNativePlan> host_direct::closed_float_native_plan(std::shared_ptr<const NativeV5Admission>);
public:
    ClosedFloatNativePlan(const ClosedFloatNativePlan&)=delete;
    ClosedFloatNativePlan& operator=(const ClosedFloatNativePlan&)=delete;
    const std::shared_ptr<const NativeCode>& code()const noexcept{return code_;}
};

// A statically generated continuation receives only this activation kernel,
// not a VM instruction or AST. Enter at saved pc(), follow native labels and
// tick static source locations/budget. Return after a call, end, pause or
// exhausted quantum; primitive/closure/slot primitives share VM semantics.
// First direct scalar slice ABI. The same Activation owns logical values,
// PC, roots, total fuel and quantum. This packet contains only a detached
// bounded scalar projection for an eligible pure leaf, never heap aliases.
struct DirectScalarSlice {
    uint64_t total=0,quantum=0,pc=0,last_pc=UINT64_MAX,result=0;
    std::array<uint64_t,64> locals{},stack{};
};
using DirectScalarEntry=uint32_t(*)(DirectScalarSlice*);
struct DirectScalarSpec {
    std::string definition;
    std::vector<std::string> ports;
    std::vector<ValueKind> locals;
    std::vector<std::vector<ValueKind>> pc_stacks;
    std::vector<bool> reachable;
    ValueKind returns=ValueKind::I64;
    DirectScalarEntry entry=nullptr;
};

class NativeFrame {
    friend class VM;
    VM* vm_;
    uint64_t* remaining_;
    explicit NativeFrame(VM& vm,uint64_t& remaining):vm_(&vm),remaining_(&remaining){}
public:
    // Non-null explicit interpreted entry marker only allowed in an
    // explicitly constructed mixed plan; a missing entry still rejects.
    static void interpreted_entry(NativeFrame&);
    void direct_scalar(const DirectScalarSpec&);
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
    // Managed operation gates read the exact independently admitted
    // PreparedInstruction at the actual ticked site. No duplicated literal,
    // list arity, field/port order or runtime parse in emitted machine code.
    void constant_site(uint32_t pc);
    void float_site(uint32_t pc);
    void integer_site(uint32_t pc); // actual typed operand/proof/mode, same VM helper
    void list_site(uint32_t pc);
    void record_site(uint32_t pc);
    void closure_site(uint32_t pc);
    void invoke_site(uint32_t pc);
    void variant_site(uint32_t pc);
    uint32_t match_site(uint32_t pc); // exact selected checked arm target
    bool condition_site(uint32_t pc); // actual checked Bool choice, same trace as VM
    bool primitive_site(uint32_t pc); // exact prepared ordinary/attempt mode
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
    // Optional bounded observation of real interpreted dispatch, attached
    // before the root starts. Never changes the execution plan.
    void set_trace(std::shared_ptr<RuntimeTrace>);
    // Trusted verified shared-gate native adapter only. Ordinary set_trace
    // still refuses native resolutions; exact token checked every activation.
    void set_verified_native_float(std::shared_ptr<const NativeV5Admission>);
    void set_verified_native_trace(std::shared_ptr<RuntimeTrace>,std::shared_ptr<const NativeV5Admission>);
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
    // Diagnostic evidence only, not a business payload or a permission.
    // Bounded completed guard receipts; incomplete activations cannot pass.
    Json constraint_receipts() const;
    uint64_t root_context() const noexcept;
    uint64_t root_revision() const noexcept;
    uint64_t current_context() const noexcept;
    std::vector<uint64_t> active_contexts() const;
    std::optional<uint64_t> context_revision(uint64_t context) const;
    Json debug_position() const;
    std::vector<Value> roots() const;
    std::vector<Value> roots(const Checkpoint&) const;
    std::vector<Value> roots_limited(size_t max_values) const;
    std::vector<Value> roots_limited(const Checkpoint&,size_t max_values) const;
    // Trusted execution owner opt-in, before start and before heap exposure.
    // An externally supplied/shared Heap never inherits automatic GC.
    void enable_owned_managed_gc(size_t max_objects=2000000);
    Json managed_gc_report() const;
    void release_result();
    Heap& heap() noexcept;
    const Heap& heap() const noexcept;
    // A shared heap may only collect at a global scheduling safe point with
    // every suspended VM/checkpoint/event root supplied by its embedding host.
    Sweep collect(const std::vector<Value>& extra_roots={});

private:
    // No new general VM/Heap escape. Only the sealed runner may create
    // a VM using this private independently proved token constructor.
    explicit VM(std::shared_ptr<const ClosedFloatAdmission>,Limits,uint64_t,std::shared_ptr<const ClosedFloatNativePlan>);
    static Json execute_closed_data(const std::shared_ptr<const ClosedFloatAdmission>&,const Arguments&,Limits,uint64_t,std::shared_ptr<const ClosedFloatNativePlan>);
    friend Json execute_closed_float(const std::shared_ptr<const ClosedFloatAdmission>&,const Arguments&,Limits,uint64_t);
    friend Json execute_closed_float_native(const std::shared_ptr<const ClosedFloatNativePlan>&,const Arguments&,Limits,uint64_t);
    friend class NativeFrame;
    friend class sched::Scheduler;
    void set_owner_managed_gc(std::function<void(size_t,const std::vector<Value>&)>,std::function<void()> revoke);
    void append_managed_roots(GcRoots&) const;
    void append_managed_roots(const Checkpoint&,GcRoots&) const;
    using ForeignDispatch=std::function<Value(const Import&,const Arguments&,Heap&,uint64_t,uint64_t)>;
    void execute_foreign_with(const ForeignDispatch&);
    // Only the trusted scheduler possessing the actual CellTransaction can
    // cross a guarded AtomicEnd. Public resume cannot fabricate publication.
    CommitGuardStage commit_guard_stage() const;
    void begin_commit_guard(CommitObservations,uint64_t attempt);
    Json commit_guard_evidence() const; // prebuild for a proposed actual commit, not a receipt by itself
    void accept_guarded_commit();
    void reject_guarded_commit();
    void retry_guarded_commit(const Checkpoint&);
    struct Impl;
    std::unique_ptr<Impl> p_;
};
// Sealed data-only interpreted execution; returns a bounded JSON receipt,
// never a VM, Heap, Ref or caller-provided native resolver.
Json execute_closed_float(const std::shared_ptr<const ClosedFloatAdmission>&,const Arguments&,Limits,uint64_t);
// Only an exact generated-bank plan from the trusted compiled driver is
// accepted, never a raw SDK supplied resolver or NativeCode.
Json execute_closed_float_native(const std::shared_ptr<const ClosedFloatNativePlan>&,const Arguments&,Limits,uint64_t);
} // namespace bind
