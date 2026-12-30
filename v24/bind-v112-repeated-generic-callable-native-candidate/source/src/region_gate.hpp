#pragma once
// Trusted fixed bridge for direct machine continuations, not a decoder.
// Exceptions never unwind through an emitted machine frame (no DWARF CFI).
#include "vm.hpp"
#include "semantic_float.hpp"
#include "checked_ir_v5.hpp"
#include <algorithm>
#include <exception>
#include <utility>

namespace bind::host_direct {
struct Region {
    NativeFrame& frame;
    const Function& fn;
    std::exception_ptr error;
    // One native continuation may NOT execute another region or continue
    // after a frame-changing gate. It must return to shared run_slice,
    // which launches pending guards before any later machine dispatch.
    bool boundary=false;
    bool scheduler=false;
    bool stateful=false;
    bool strict=false;
    bool width_plan=false;
    bool pending_site=false;
    bool pending_false_jump=false;
    uint32_t site_pc=UINT32_MAX;
    uint32_t false_target=UINT32_MAX;
    bool resource_plan=false;
    bool float_plan=false;
    bool closed_float_plan=false;
};
template<class F> inline uint32_t guarded(Region* state,F&& body) noexcept {
    if(state->error)return 1; // preserve the first caught failure
    try {
        if(state->boundary)throw Error("E_RUNTIME","machine gate after activation boundary");
        std::forward<F>(body)(); return 0;
    }
    catch(...) { state->error=std::current_exception(); return 1; }
}
inline constexpr size_t max_functions=64;
inline std::shared_ptr<const Program> program;
inline bool scheduler_mode=false;
inline bool guarded_state_mode=false;
inline bool strict_v5_mode=false;
inline bool verified_width_mode=false;
inline bool verified_float_mode=false;
inline bool verified_closed_float_mode=false;
inline bool verified_resource_mode=false;
inline const Instruction* consume_site(Region* s,Op op,uint32_t pc=UINT32_MAX){
    if(!s->strict)return nullptr;
    if(!s->pending_site||s->pending_false_jump||s->site_pc>=s->fn.code.size()||
       (pc!=UINT32_MAX&&pc!=s->site_pc)||s->frame.pc()!=size_t(s->site_pc)+1||
       s->fn.code[s->site_pc].op!=op)
        throw Error("E_RUNTIME","native scheduler instruction lacks exact unconsumed checked tick/site");
    s->pending_site=false;
    return &s->fn.code[s->site_pc];
}
inline void consume_operand(Region* s,Op op,int32_t operand){
    auto row=consume_site(s,op);
    if(row&&row->a!=operand)throw Error("E_RUNTIME","native scheduler checked operand mismatch");
}
inline void legacy_gate_only(Region* s){
    if(s->strict)throw Error("E_RUNTIME","legacy native gate cannot consume v5 scheduler authority");
}
inline bool resource_type(const Json& t){
    return t.is_object()&&t.as_object().size()==1&&t.contains("resource")&&t.at("resource").is_text()&&!t.at("resource").as_text().empty();
}
inline bool resource_plan_required(const Program& checked){
    for(const auto& imp:checked.imports){
        if(resource_type(imp.returns))return true;
        for(const auto& t:imp.param_types)if(resource_type(t))return true;
    }
    return false;
}
inline bool supported_resource_provider(const Import& imp){
    return imp.version=="1"&&(imp.package=="BindC"||imp.package=="Bind.DB")&&imp.abi=="bind-c-v1";
}
inline bool v5_scheduler_effects(const Program& checked){
    for(const auto& f:checked.functions)
        if(f.effect_mask&(EffectActivation|EffectClock|EffectContext))return true;
    return false;
}
// The trusted driver loaded the actual complete descriptor; these checks
// compare a preselected static native label to its checked metadata, not a
// general opcode dispatch loop.
inline const Instruction& pause_row(Region* s,uint32_t pc,Op op){
    if(!s->scheduler||s->frame.pc()!=size_t(pc)+1||pc>=s->fn.code.size()||
       s->fn.code[pc].op!=op)throw Error("E_RUNTIME","native scheduler gate lacks exact prepared site");
    return s->fn.code[pc];
}
extern "C" {
extern const char bind_host_ir[];
extern const char bind_host_ir_sha256[];
// Undefined weak data symbol for all historical objects; only genuinely
// emitted v5 scheduler objects carry the independent native-plan digest.
extern const char bind_host_async_plan_ir_sha256[] __attribute__((weak));
// Absent from historical machine objects, even signature-only old
// continuations. New trusted width artifacts bind exact IR + gate family.
extern const char bind_host_float_plan_ir_sha256[] __attribute__((weak));
extern const char bind_host_closed_float_plan_ir_sha256[] __attribute__((weak));
extern const char bind_host_width_plan_ir_sha256[] __attribute__((weak));
// Only the trusted new independently checked resource-bearing schema1 plan
// has this explicit marker. It is not authority to invoke an import.
extern const char bind_host_resource_plan_ir_sha256[] __attribute__((weak));
extern void bind_host_dispatch(Region*,size_t) noexcept;
uint64_t bind_host_pc(Region* s) noexcept {
    uint64_t pc=UINT64_MAX;
    (void)guarded(s,[&]{pc=s->frame.pc();});
    return pc;
}
uint32_t bind_host_invalid(Region* s) noexcept {
    return guarded(s,[]{throw Error("E_END","definition finished without explicit end");});
}
uint32_t bind_host_tick(Region* s,uint32_t pc) noexcept {
    uint32_t go=0;
    (void)guarded(s,[&]{
        if(s->frame.pc()!=pc || pc>=s->fn.code.size()||
           (s->strict&&(s->pending_site||s->pending_false_jump)))
            throw Error("E_RUNTIME","native continuation PC or pending semantic gate differs from exact activation");
        // Actual shared budget/path; strict mode requires one matching
        // gate consumption of every charged instruction before next tick.
        go=s->frame.tick(size_t(pc)+1,s->fn.code.at(pc).path);
        if(go&&s->strict){s->site_pc=pc;s->pending_site=true;}
    });
    return go;
}
uint32_t bind_host_load(Region* s,uint32_t slot) noexcept {
    return guarded(s,[&]{consume_operand(s,Op::Load,int32_t(slot));s->frame.push(s->frame.load(int32_t(slot)));});
}
uint32_t bind_host_bind(Region* s,uint32_t slot) noexcept {
    return guarded(s,[&]{consume_operand(s,Op::Bind,int32_t(slot));s->frame.bind(int32_t(slot),s->frame.pop());});
}
uint32_t bind_host_unbind(Region* s,uint32_t slot) noexcept {
    return guarded(s,[&]{consume_operand(s,Op::Unbind,int32_t(slot));s->frame.unbind(int32_t(slot));});
}
uint32_t bind_host_const_i64(Region* s,int64_t value) noexcept {
    return guarded(s,[&]{legacy_gate_only(s);s->frame.push(Value::i64(value));});
}
uint32_t bind_host_const_bool(Region* s,uint32_t value) noexcept {
    return guarded(s,[&]{legacy_gate_only(s);s->frame.push(Value::boolean(value!=0));});
}
// New shared prepared/managed operation-family methods are also called by
// actual interpreter dispatch. These are not Value/heap reimplementations.
uint32_t bind_host_constant(Region* s,uint32_t pc) noexcept {
    return guarded(s,[&]{
        if(pc>=s->fn.code.size())throw Error("E_RUNTIME","native constant site out of range");
        const auto actual=s->fn.code[pc].op;
        if(actual==Op::ConstInt){
            if(!s->width_plan||!s->strict)
                throw Error("E_TARGET_UNSUPPORTED","ConstInt needs exact native width plan");
            (void)consume_site(s,Op::ConstInt,pc);
        }else if(actual==Op::ConstFloat){
            if(!s->float_plan||!s->strict)throw Error("E_TARGET_UNSUPPORTED","ConstFloat needs exact Float plan");
            (void)consume_site(s,Op::ConstFloat,pc);
        }else (void)consume_site(s,Op::Const,pc);
        s->frame.constant_site(pc);
    });
}
uint32_t bind_host_integer_site(Region* s,uint32_t pc) noexcept {
    return guarded(s,[&]{
        if(!s->width_plan||!s->strict)
            throw Error("E_TARGET_UNSUPPORTED","native integer gate lacks exact width plan");
        if(pc>=s->fn.code.size())throw Error("E_RUNTIME","native integer site out of range");
        const auto op=s->fn.code[pc].op;
        if(!checked_integer_operand_op(op))throw Error("E_RUNTIME","not an integer operand site");
        (void)consume_site(s,op,pc);
        s->frame.integer_site(pc);
    });
}
uint32_t bind_host_float_site(Region* s,uint32_t pc) noexcept {
    return guarded(s,[&]{
        if(!s->float_plan||!s->strict||pc>=s->fn.code.size())throw Error("E_TARGET_UNSUPPORTED","Float gate requires exact plan/site");
        auto op=s->fn.code[pc].op;
        if(!float_operand_op(op))throw Error("E_RUNTIME","not a checked Float site");
        (void)consume_site(s,op,pc);s->frame.float_site(pc);
    });
}
uint32_t bind_host_list(Region* s,uint32_t pc) noexcept {
    return guarded(s,[&]{(void)consume_site(s,Op::List,pc);s->frame.list_site(pc);});
}
uint32_t bind_host_record(Region* s,uint32_t pc) noexcept {
    return guarded(s,[&]{(void)consume_site(s,Op::Record,pc);s->frame.record_site(pc);});
}
uint32_t bind_host_variant_site(Region* s,uint32_t pc) noexcept {
    return guarded(s,[&]{(void)consume_site(s,Op::Variant,pc);s->frame.variant_site(pc);});
}
uint32_t bind_host_match_site(Region* s,uint32_t pc) noexcept {
    uint32_t target=UINT32_MAX;
    (void)guarded(s,[&]{(void)consume_site(s,Op::Match,pc);target=s->frame.match_site(pc);});
    return target;
}
uint32_t bind_host_primitive_site(Region* s,uint32_t pc) noexcept {
    const auto status=guarded(s,[&]{
        (void)consume_site(s,Op::Prim,pc);
        const auto& row=s->fn.code.at(pc);
        if(row.op!=Op::Prim)throw Error("E_RUNTIME","native primitive site opcode mismatch");
        const bool cell=row.a==int32_t(Prim::CellRead)||row.a==int32_t(Prim::CellWrite);
        const bool activation=row.a==int32_t(Prim::GroupNew)||row.a==int32_t(Prim::GroupClose)||
           row.a==int32_t(Prim::GroupCancel)||row.a==int32_t(Prim::Now);
        if((cell&&!s->stateful)||(activation&&s->stateful&&!s->strict))
            throw Error("E_TARGET_UNSUPPORTED","native cell/ordinary activation profile mismatch");
        const bool expected_pause=cell||activation;
        if(expected_pause)(void)pause_row(s,pc,Op::Prim);
        const bool paused=s->frame.primitive_site(pc);
        if(paused!=expected_pause)throw Error("E_RUNTIME","native primitive pause boundary mismatch");
        if(paused){
            if(!s->scheduler)throw Error("E_TARGET_UNSUPPORTED","native pause requires actual scheduler");
            s->boundary=true;
        }
    });
    // Pause is not failure: machine returns to actual Scheduler, which
    // performs the one-shot action and restores the saved continuation.
    return status?status:(s->boundary?2u:0u);
}
uint32_t bind_host_emit_site(Region* s,uint32_t pc) noexcept {
    const auto status=guarded(s,[&]{
        (void)consume_site(s,Op::Emit,pc);
        const auto& row=pause_row(s,pc,Op::Emit);
        s->frame.emit(row.a!=0,row.text);s->boundary=true;
    });return status?status:2;
}
uint32_t bind_host_wait_site(Region* s,uint32_t pc) noexcept {
    const auto status=guarded(s,[&]{
        (void)consume_site(s,Op::Wait,pc);
        const auto& row=pause_row(s,pc,Op::Wait);
        s->frame.wait(row.a,row.b!=0,row.text);s->boundary=true;
    });return status?status:2;
}
uint32_t bind_host_spawn_site(Region* s,uint32_t pc) noexcept {
    const auto status=guarded(s,[&]{
        (void)consume_site(s,Op::Spawn,pc);
        const auto& row=pause_row(s,pc,Op::Spawn);
        s->frame.spawn(uint32_t(row.a),row.b,row.edges);s->boundary=true;
    });return status?status:2;
}
uint32_t bind_host_join_site(Region* s,uint32_t pc) noexcept {
    const auto status=guarded(s,[&]{
        (void)consume_site(s,Op::Join,pc);
        const auto& row=pause_row(s,pc,Op::Join);
        s->frame.join(row.a);s->boundary=true;
    });return status?status:2;
}
uint32_t bind_host_atomic_begin_site(Region* s,uint32_t pc) noexcept {
    const auto status=guarded(s,[&]{
        if(!s->stateful)throw Error("E_TARGET_UNSUPPORTED","native AtomicBegin requires guarded state-only Program");
        (void)consume_site(s,Op::AtomicBegin,pc);
        (void)pause_row(s,pc,Op::AtomicBegin);
        s->frame.atomic_begin();s->boundary=true;
    });return status?status:2;
}
uint32_t bind_host_atomic_end_site(Region* s,uint32_t pc) noexcept {
    const auto status=guarded(s,[&]{
        if(!s->stateful)throw Error("E_TARGET_UNSUPPORTED","native AtomicEnd requires guarded state-only Program");
        (void)consume_site(s,Op::AtomicEnd,pc);
        (void)pause_row(s,pc,Op::AtomicEnd);
        s->frame.atomic_end();s->boundary=true;
    });return status?status:2;
}
uint32_t bind_host_invalid_match(Region* s) noexcept {
    return guarded(s,[]{throw Error("E_RUNTIME","match selected a continuation outside its verified static arm table");});
}
uint32_t bind_host_dup(Region* s) noexcept {
    return guarded(s,[&]{(void)consume_site(s,Op::Dup);s->frame.dup();});
}
uint32_t bind_host_pop(Region* s) noexcept {
    return guarded(s,[&]{(void)consume_site(s,Op::Pop);(void)s->frame.pop();});
}
uint32_t bind_host_primitive(Region* s,uint32_t op,uint32_t argc) noexcept {
    return guarded(s,[&]{
        legacy_gate_only(s);
        if(s->frame.primitive(Prim(op),argc))
            throw Error("E_TARGET_UNSUPPORTED","unexpected scheduler primitive in synchronous managed region");
    });
}
uint32_t bind_host_jump(Region* s,uint32_t pc) noexcept {
    return guarded(s,[&]{
        if(s->strict&&s->pending_false_jump){
            if(pc!=s->false_target||s->pending_site||s->frame.pc()!=pc)
                throw Error("E_RUNTIME","native scheduler false branch target mismatch");
            s->pending_false_jump=false;
        }else consume_operand(s,Op::Jump,int32_t(pc));
        s->frame.jump(pc);
    });
}
uint32_t bind_host_condition(Region* s) noexcept {
    uint32_t v=0;
    return guarded(s,[&]{
        const auto* row=consume_site(s,Op::JumpFalse);
        // With an exact charged site, the actual shared operation
        // selects and records the branch; machine then verifies the
        // false target before its existing static branch label.
        v=row?s->frame.condition_site(s->site_pc):truth(s->frame.pop());
        if(row&&!v){s->pending_false_jump=true;s->false_target=uint32_t(row->a);}
    }) ? 2 : v;
}
uint32_t bind_host_call(Region* s,uint32_t target,uint32_t pc) noexcept {
    return guarded(s,[&]{
        // The machine callsite fixes target+PC. Stable port edges are
        // the immutable checked metadata, not a reconstructed arg order.
        auto row=consume_site(s,Op::Call,pc);
        if(row&&(row->a<0||uint32_t(row->a)!=target))throw Error("E_RUNTIME","native scheduler Call target mismatch");
        s->frame.call(target,s->fn.code.at(pc).edges);
        s->boundary=true;
    });
}
uint32_t bind_host_closure(Region* s,uint32_t target,uint32_t pc) noexcept {
    return guarded(s,[&]{
        legacy_gate_only(s);
        const auto& row=s->fn.code.at(pc);
        s->frame.closure(target,row.edges,row.refs);
    });
}
uint32_t bind_host_invoke(Region* s,uint32_t pc) noexcept {
    return guarded(s,[&]{legacy_gate_only(s);s->frame.invoke_site(pc);s->boundary=true;});
}
uint32_t bind_host_closed_closure(Region* s,uint32_t pc) noexcept {
    return guarded(s,[&]{
        if(!s->strict||!s->closed_float_plan)throw Error("E_TARGET_UNSUPPORTED","strict sealed closed Float closure gate only");
        (void)consume_site(s,Op::Closure,pc);
        s->frame.closure_site(pc);
    });
}
uint32_t bind_host_closed_invoke(Region* s,uint32_t pc) noexcept {
    return guarded(s,[&]{
        if(!s->strict||!s->closed_float_plan)throw Error("E_TARGET_UNSUPPORTED","strict sealed closed Float invoke gate only");
        (void)consume_site(s,Op::Invoke,pc);
        s->frame.invoke_site(pc);s->boundary=true;
    });
}
uint32_t bind_host_foreign(Region* s,uint32_t target,uint32_t pc) noexcept {
    return guarded(s,[&]{
        // This actual shared transition suspends. It neither resolves
        // external symbols nor invokes C. VM executes the registered host
        // gate after the native region returns, with the same one-shot pause.
        legacy_gate_only(s);s->frame.foreign_call(target,s->fn.code.at(pc).edges);
        s->boundary=true;
    });
}
// Distinct symbol for resource-bearing plans. A newly emitted resource
// callsite cannot accidentally link to an older fixed driver which has
// only the legacy ForeignCall gate. No new language opcode.
uint32_t bind_host_resource_foreign_site(Region* s,uint32_t target,uint32_t pc) noexcept {
    return guarded(s,[&]{
        if(!s->resource_plan||!s->strict)
            throw Error("E_TARGET_UNSUPPORTED","resource foreign gate lacks exact checked resource plan");
        auto row=consume_site(s,Op::ForeignCall,pc);
        if(!row||row->a<0||uint32_t(row->a)!=target)
            throw Error("E_RUNTIME","native resource ForeignCall target/site mismatch");
        // NativeFrame itself rechecks exact PreparedInstruction target
        // and stable edges; the actual pause+HostRegistry own all effects.
        s->frame.foreign_call(target,row->edges);s->boundary=true;
    });
}
uint32_t bind_host_end(Region* s,uint32_t reason) noexcept {
    return guarded(s,[&]{consume_operand(s,Op::End,int32_t(reason));s->frame.end(int32_t(reason));s->boundary=true;});
}
}
template<size_t I> void adapter(NativeFrame& frame) {
    Region state{frame,program->functions.at(I),{},false,scheduler_mode,guarded_state_mode,strict_v5_mode,verified_width_mode};
    state.float_plan=verified_float_mode;state.closed_float_plan=verified_closed_float_mode;
    state.resource_plan=verified_resource_mode;
    bind_host_dispatch(&state,I);
    if(state.error)std::rethrow_exception(state.error);
    if(state.strict&&(state.pending_site||state.pending_false_jump))
        throw Error("E_RUNTIME","native scheduler region returned before charged gate/branch completed");
}
template<size_t... I> constexpr auto adapters(std::index_sequence<I...>) {
    return std::array<NativeEntry,sizeof...(I)>{&adapter<I>...};
}
inline NativeResolver resolver(std::shared_ptr<const Program> checked,
                               std::shared_ptr<const NativeV5Admission> verified={},bool scheduler=false,bool schema5_wire=false,bool tracing=false,std::string_view checked_digest={}) {
    if(program || schema5_wire!=bool(verified) || checked->functions.empty() || checked->functions.size()>max_functions ||
       checked->source_schema!=1 || (checked->extended_scalar&&!verified) ||
       ((checked->extended_sum||checked->extended_collections)&&!verified) ||
       (verified&&verified->program().get()!=checked.get()) ||
       ((!checked->constraints.empty()||!checked->atomic_regions.empty())&&!verified))
        throw Error("E_TARGET_UNSUPPORTED","not one exact managed host Program");
    if(tracing&&(!verified||!checked->imports.empty()))
        throw Error("E_TARGET_UNSUPPORTED","native trace requires exact verified schema5 shared gates, no external imports");
    // Exact token comes from actual independent v5 loading in the fixed
    // executable. Old schema1 objects retain their existing ABI and scope.
    const bool stateful=!checked->atomic_regions.empty();
    const bool v5_async=bool(verified)&&v5_scheduler_effects(*checked);
    const bool v5_width=bool(verified)&&verified->managed_width_plan();
    const bool resources=resource_plan_required(*checked);
    const char* resource_marker=bind_host_resource_plan_ir_sha256;
    if(resources){
        if(schema5_wire||verified||scheduler||tracing||stateful||checked->imports.empty()||
           !resource_marker||checked_digest.size()!=64||resource_marker[64]!='\0'||
           std::string_view(resource_marker,64)!=checked_digest||
           std::string_view(bind_host_ir_sha256)!=checked_digest||
           !supported_resource_provider(checked->imports.front()))
            throw Error("E_TARGET_UNSUPPORTED","native resource requires exact independent schema1 strict machine plan and one synchronous registered provider");
        const auto& first=checked->imports.front();
        for(const auto& imp:checked->imports)
            if(!supported_resource_provider(imp)||imp.package!=first.package||imp.version!=first.version)
                throw Error("E_TARGET_UNSUPPORTED","mixed or unavailable native resource provider");
        constexpr uint32_t allowed=EffectHeap|EffectForeign;
        for(const auto& f:checked->functions){
            if(f.requires_atomic||(f.effect_mask&~allowed))
                throw Error("E_TARGET_UNSUPPORTED","native resource Program effect partition mismatch");
            for(const auto& i:f.code){
                switch(i.op){
                case Op::Const:case Op::Load:case Op::Bind:case Op::Unbind:case Op::List:case Op::Record:
                case Op::Dup:case Op::Pop:case Op::Jump:case Op::JumpFalse:case Op::Call:case Op::ForeignCall:case Op::End:break;
                case Op::Prim:
                    switch(Prim(i.a)){
                    case Prim::Alloc:case Prim::Read:case Prim::Write:case Prim::ContextId:
                    case Prim::GroupNew:case Prim::GroupClose:case Prim::GroupCancel:case Prim::Now:
                    case Prim::CellRead:case Prim::CellWrite:
                        throw Error("E_TARGET_UNSUPPORTED","native resource excludes mutable cell/state and scheduler primitives");
                    default:break;
                    }
                    break;
                default:throw Error("E_TARGET_UNSUPPORTED","unsupported operation in native resource plan");
                }
            }
        }
    }else if(resource_marker)
        throw Error("E_TARGET_UNSUPPORTED","resource marker on Program without resource imports");
    const char* width_plan=bind_host_width_plan_ir_sha256;
    if(v5_width){
        if(!width_plan||width_plan[64]!='\0'||
           std::string_view(width_plan,64)!=verified->checked_ir_sha256())
            throw Error("E_TARGET_UNSUPPORTED","native width plan identity missing or differs from exact checked Program");
    }else if(width_plan)
        throw Error("E_TARGET_UNSUPPORTED","width marker on non-width native Program");
    if(stateful&&(!verified||!scheduler||!checked->imports.empty()))
        throw Error("E_TARGET_UNSUPPORTED","native guarded atomic requires verified v5 and explicit actual scheduler");
    const char* plan=bind_host_async_plan_ir_sha256;
    if(v5_async){
        if(!plan||plan[64]!='\0'||std::string_view(plan,64)!=verified->checked_ir_sha256())
            throw Error("E_TARGET_UNSUPPORTED","native v5 scheduler plan identity missing or differs from exact checked Program");
        if(!scheduler||!checked->imports.empty())
            throw Error("E_TARGET_UNSUPPORTED","native v5 authority scheduler needs explicit scheduler and no foreign imports");
    }else if(plan)
        throw Error("E_TARGET_UNSUPPORTED","scheduler marker on non-scheduler native Program");
    bool required=stateful||v5_async;
    constexpr uint32_t state_effects=EffectStateRead|EffectStateWrite|EffectAtomic;
    constexpr uint32_t activation_effects=EffectActivation|EffectClock|EffectContext;
    for(const auto& imp:checked->imports)
        if(imp.package=="BindEvent")throw Error("E_TARGET_UNSUPPORTED","native callback capability not admitted");
    for(const auto& fn:checked->functions){
        if((!stateful&&(fn.requires_atomic||(fn.effect_mask&state_effects)))||
           (verified&&(fn.effect_mask&~((stateful?state_effects:0u)|(v5_async?activation_effects:0u)))))
            throw Error("E_TARGET_UNSUPPORTED","native exact checked state/scheduler effect partition mismatch");
        required|=bool(fn.effect_mask&(EffectActivation|EffectClock));
        for(const auto& i:fn.code){
            const bool is_state=i.op==Op::AtomicBegin||i.op==Op::AtomicEnd||
                (i.op==Op::Prim&&(i.a==int32_t(Prim::CellRead)||i.a==int32_t(Prim::CellWrite)));
            const bool activation=i.op==Op::Emit||i.op==Op::Wait||i.op==Op::Spawn||i.op==Op::Join||
                (i.op==Op::Prim&&(i.a==int32_t(Prim::GroupNew)||i.a==int32_t(Prim::GroupClose)||
                                 i.a==int32_t(Prim::GroupCancel)||i.a==int32_t(Prim::Now)));
            if((is_state&&!stateful)||(verified&&((activation&&!v5_async)||
               i.op==Op::ForeignCall||i.op==Op::Closure||i.op==Op::Invoke)))
                throw Error("E_TARGET_UNSUPPORTED","native verified state/scheduler partition mismatch");
            if((i.op==Op::Wait||i.op==Op::Emit)&&i.text.starts_with("@callback/"))
                throw Error("E_TARGET_UNSUPPORTED","native callback capability not admitted");
            required|=activation||is_state;
        }
    }
    if(!stateful&&!v5_async&&(scheduler||required)&&(verified||checked->extended_sum||checked->extended_collections||!checked->constraints.empty()))
        throw Error("E_TARGET_UNSUPPORTED","pure schema5 remains synchronous; ordinary legacy scheduler unchanged");
    if(required&&!scheduler)throw Error("E_TARGET_UNSUPPORTED","native graph requires explicit --scheduler or scheduler invocation options");
    scheduler_mode=scheduler;guarded_state_mode=stateful;
    strict_v5_mode=v5_async||v5_width||tracing||resources;verified_width_mode=v5_width;verified_resource_mode=resources;
    program=std::move(checked);
    constexpr auto table=adapters(std::make_index_sequence<max_functions>{});
    auto code=std::make_shared<NativeCode>();
    code->program=program;code->verified_v5=std::move(verified);code->entries.assign(table.begin(),table.begin()+program->functions.size());
    for(auto entry:code->entries)
        if(!entry||entry==&NativeFrame::interpreted_entry)
            throw Error("E_TARGET_UNSUPPORTED","fixed native executable requires every generated definition");
    return [code](const std::shared_ptr<const Program>& p)->std::shared_ptr<const NativeCode>{
        return p.get()==code->program.get() ? code : nullptr;
    };
}
// V36 explicitly separate bounded typed module plan. The historical resolver
// and its 64-entry limit above remain unchanged and are not used here.
extern "C" const char bind_host_large_typed_plan_ir_sha256[];
inline constexpr size_t large_bank_size=64;
inline constexpr size_t large_bank_count=2;
inline constexpr size_t large_function_limit=large_bank_size*large_bank_count;
inline constexpr size_t large_total_ops=32768;
inline constexpr size_t large_region_ops=4096;
inline constexpr size_t large_ir_bytes=4*1024*1024;
template<size_t Base,size_t... I> constexpr auto large_bank(std::index_sequence<I...>) {
    return std::array<NativeEntry,sizeof...(I)>{&adapter<Base+I>...};
}
inline bool large_pure_prim(Prim p) {
    switch(p) {
    case Prim::Add:case Prim::Sub:case Prim::Mul:case Prim::Div:case Prim::Mod:
    case Prim::Eq:case Prim::Ne:case Prim::Lt:case Prim::Le:case Prim::Gt:case Prim::Ge:
    case Prim::And:case Prim::Or:case Prim::Not:case Prim::Select:case Prim::Len:
    case Prim::Get:case Prim::Append:case Prim::Remove:case Prim::Concat:case Prim::IsList:
    case Prim::IsRecord:case Prim::Keys:case Prim::Has:case Prim::Put:case Prim::DropKey:
    case Prim::IsI64:case Prim::IsBool:case Prim::IsText:case Prim::IsUnit:case Prim::IsRef:
    case Prim::Slice:case Prim::I64Text:case Prim::TextI64:case Prim::TextBytes:
    case Prim::BytesText:case Prim::JsonText:case Prim::TextJson:case Prim::JoinText: return true;
    default:return false;
    }
}

inline NativeResolver large_typed_resolver(std::shared_ptr<const Program> checked,
                                       std::shared_ptr<const NativeV5Admission> verified,
                                       bool scheduler,bool schema5_wire,bool tracing,
                                       std::string_view checked_digest) {
    const char* marker=bind_host_large_typed_plan_ir_sha256;
    if(program||!verified||verified->managed_closed_float_plan()||bind_host_closed_float_plan_ir_sha256||!schema5_wire||scheduler||tracing||
       !marker||marker[64]!='\0'||checked_digest.size()!=64||
       std::string_view(marker,64)!=checked_digest||std::string_view(bind_host_ir_sha256)!=checked_digest||
       verified->program().get()!=checked.get()||verified->checked_ir_sha256()!=checked_digest||
       checked->functions.empty()||checked->functions.size()>large_function_limit||
       checked->source_schema!=1||!checked->imports.empty()||
       !checked->constraints.empty()||!checked->atomic_regions.empty()||
       bind_host_async_plan_ir_sha256||bind_host_resource_plan_ir_sha256)
        throw Error("E_TARGET_UNSUPPORTED","not an exact bounded pure typed module Program");
    const bool width=verified->managed_width_plan(), floating=verified->managed_float_plan();
    const char* fp=bind_host_float_plan_ir_sha256;
    if(floating!=bool(fp)||(fp&&(fp[64]!='\0'||std::string_view(fp,64)!=checked_digest)))
        throw Error("E_TARGET_UNSUPPORTED","Float marker must bind exact checked Program");
    if(floating&&(checked->functions.size()>64||checked_digest.size()!=64))
        throw Error("E_TARGET_UNSUPPORTED","Float native implementation bound");
    const char* width_marker=bind_host_width_plan_ir_sha256;
    if(width){
        if(!width_marker||width_marker[64]!='\0'||std::string_view(width_marker,64)!=checked_digest)
            throw Error("E_TARGET_UNSUPPORTED","typed large exact width marker required");
    } else if(width_marker)
        throw Error("E_TARGET_UNSUPPORTED","width marker on non-width typed large Program");
    size_t total=0;
    for(const auto& f:checked->functions) {
        const bool ordinary=!f.typed_exits&&f.exits==std::vector<std::string>{"value"};
        bool typed=f.typed_exits&&f.exits.size()>=2&&f.returns.is_object()&&f.returns.as_object().size()==1&&f.returns.contains("sum")&&f.returns.at("sum").is_object();
        if(typed){
            std::vector<std::string> names;
            for(const auto& [key,_]:f.returns.at("sum").as_object())names.push_back(key);
            std::sort(names.begin(),names.end());
            typed=names==f.exits;
        }
        if(f.effect_mask||f.requires_atomic||(!ordinary&&!typed)||
           f.code.empty()||f.code.size()>large_region_ops||f.code.size()>large_total_ops-total)
            throw Error("E_TARGET_UNSUPPORTED","typed large checked region/exit/resource bound");
        total+=f.code.size();
        for(const auto& i:f.code) {
            switch(i.op) {
            case Op::Const:case Op::Load:case Op::Bind:case Op::Unbind:
            case Op::List:case Op::Record:case Op::Dup:case Op::Pop:
            case Op::Jump:case Op::JumpFalse:case Op::End:
            case Op::Variant:case Op::Match:break;
            case Op::ConstFloat:case Op::FloatUnary:case Op::FloatBinary:case Op::FloatCompare:case Op::CastNumeric:
                if(!floating)throw Error("E_TARGET_UNSUPPORTED","Float opcode needs exact plan");
                break;
            case Op::ConstInt:case Op::IntBinary:case Op::BitBinary:case Op::BitUnary:
            case Op::Shift:case Op::IntCompare:case Op::CastInt:
                if(!width)throw Error("E_TARGET_UNSUPPORTED","large typed integer op lacks verified width plan");
                break;
            case Op::Prim:
                if(!large_pure_prim(Prim(i.a)))throw Error("E_TARGET_UNSUPPORTED","large typed pure primitive denied");
                break;
            case Op::Call:
                if(i.a<0||size_t(i.a)>=checked->functions.size())
                    throw Error("E_TARGET_UNSUPPORTED","large typed checked call target outside Program");
                break;
            default:throw Error("E_TARGET_UNSUPPORTED","large typed pure operation denied");
            }
        }
    }
    constexpr auto bank0=large_bank<0>(std::make_index_sequence<large_bank_size>{});
    constexpr auto bank1=large_bank<large_bank_size>(std::make_index_sequence<large_bank_size>{});
    program=std::move(checked);
    scheduler_mode=guarded_state_mode=verified_resource_mode=false;
    verified_width_mode=width;verified_float_mode=floating;strict_v5_mode=width||floating;
    auto code=std::make_shared<NativeCode>();code->program=program;code->verified_v5=std::move(verified);
    for(size_t i=0;i<program->functions.size();++i) {
        const auto entry=i<large_bank_size?bank0[i]:bank1[i-large_bank_size];
        if(!entry||entry==&NativeFrame::interpreted_entry)
            throw Error("E_TARGET_UNSUPPORTED","large typed native bank lacks generated entry");
        code->entries.push_back(entry);
    }
    return [code](const std::shared_ptr<const Program>& p)->std::shared_ptr<const NativeCode>{
        return p.get()==code->program.get()?code:nullptr;
    };
}
// Independent loader proof owns the immutable checked Program. This extra
// target admission never obtains seeds from source, raw IR or the emitter.
// Count complete instantiated data shapes without constructing a second
// type table, preserving the existing scalar and collection identities.
inline bool native_closed_generic_data_shape(const Json& t,
        const std::set<std::string>& lexical,const Json::Object* bindings,
        size_t& work,unsigned depth=0){
    if(depth>64||work>=1000000)return false;
    ++work;
    if(t.is_text()){
        const auto& n=t.as_text();
        if(lexical.contains(n)){
            if(!bindings)return true;
            auto k=bindings->find(n);
            return k!=bindings->end()&&native_closed_generic_data_shape(k->second,{},nullptr,work,depth+1);
        }
        return n=="i64"||n=="bool"||n=="text"||n=="unit";
    }
    if(float_type(t)||integer_type(t))return true;
    if(!t.is_object()||t.as_object().size()!=1)return false;
    if(t.contains("list"))return native_closed_generic_data_shape(t.at("list"),lexical,bindings,work,depth+1);
    if(t.contains("record")&&t.at("record").is_object()){
        for(const auto& [key,v]:t.at("record").as_object())
            if(key.empty()||!native_closed_generic_data_shape(v,lexical,bindings,work,depth+1))return false;
        return true;
    }
    return false;
}
// Narrow rank-1 generic callable target admission. The actual independent
// V110 loader proves per-instance lexical constraints and direct creation;
// here independently reconstruct only supported straight-line argument
// provenance from its immutable checked Program, never from emitter data.
inline bool native_closed_callable_pattern(const Json& t,const std::set<std::string>& vars,size_t& work){
    if(!t.is_object()||t.as_object().size()!=1||!t.contains("closure"))return false;
    const auto& c=t.at("closure");
    if(!c.is_object()||c.as_object().size()!=2||!c.contains("params")||!c.contains("returns")||!c.at("params").is_object())return false;
    if(!native_closed_generic_data_shape(c.at("returns"),vars,nullptr,work))return false;
    for(const auto& [key,v]:c.at("params").as_object())
        if(key.empty()||!native_closed_generic_data_shape(v,vars,nullptr,work))return false;
    return true;
}
inline bool native_closed_exact_instance_data(const Json& pattern,const Json& actual,
        const Json::Object& seeds,size_t& work,unsigned depth=0){
    if(depth>64||work>=1000000)return false;
    ++work;
    if(pattern.is_text()){
        auto it=seeds.find(pattern.as_text());
        if(it!=seeds.end())return it->second==actual;
        return pattern==actual;
    }
    if(!pattern.is_object()||!actual.is_object())return false;
    if(pattern.contains("list"))
        return pattern.as_object().size()==1&&actual.as_object().size()==1&&actual.contains("list")&&
               native_closed_exact_instance_data(pattern.at("list"),actual.at("list"),seeds,work,depth+1);
    if(pattern.contains("record")){
        if(pattern.as_object().size()!=1||actual.as_object().size()!=1||!actual.contains("record")||
           !pattern.at("record").is_object()||!actual.at("record").is_object())return false;
        const auto& a=pattern.at("record").as_object();const auto& b=actual.at("record").as_object();
        if(a.size()!=b.size())return false;
        for(const auto& [k,t]:a){
            auto q=b.find(k);if(q==b.end()||!native_closed_exact_instance_data(t,q->second,seeds,work,depth+1))return false;
        }
        return true;
    }
    return pattern==actual;
}
inline std::optional<uint32_t> native_closed_direct_creation(const Program& p,const ClosedFloatAdmission& proof,
        size_t caller,size_t call_pc,size_t operand,size_t& work){
    const auto& f=p.functions.at(caller);
    std::vector<int32_t> stack;
    auto pop=[&](size_t n){if(n>stack.size())return false;stack.resize(stack.size()-n);return true;};
    for(size_t pc=0;pc<call_pc;++pc){
        if(work>=1000000)return {};
        ++work;
        const auto& i=f.code[pc];
        switch(i.op){
        case Op::Load:case Op::Const:case Op::ConstInt:case Op::ConstFloat:
            stack.push_back(-1);break;
        case Op::Closure:
            if(i.a<0||size_t(i.a)>=p.functions.size()||
               !proof.construct_permitted(uint32_t(caller),uint32_t(pc),uint32_t(i.a))||!pop(i.edges.size()))return {};
            stack.push_back(int32_t(pc));break;
        case Op::Call:
            if(!pop(i.edges.size()))return {};
            stack.push_back(-1);break;
        case Op::Record:case Op::List:
            if(i.a<0||!pop(size_t(i.a)))return {};
            stack.push_back(-1);break;
        default:return {}; // no guessed branch/forwarded origin
        }
    }
    const auto& call=f.code.at(call_pc);
    if(call.edges.size()>stack.size()||operand>=call.edges.size())return {};
    const auto pc=stack[stack.size()-call.edges.size()+operand];
    if(pc<0||size_t(pc)>=call_pc)return {};
    return uint32_t(pc);
}
inline bool native_closed_exact_callable_instance(const Program& p,const ClosedFloatAdmission& proof,
        size_t caller,size_t pc,size_t slot,const Json::Object& seeds,size_t& work){
    const auto& fn=p.functions.at(caller);const auto& call=fn.code.at(pc);
    const auto& g=p.functions.at(size_t(call.a));
    auto edge=std::find(call.edges.begin(),call.edges.end(),uint32_t(slot));
    if(edge==call.edges.end())return false;
    auto creation=native_closed_direct_creation(p,proof,caller,pc,size_t(edge-call.edges.begin()),work);
    if(!creation)return false;
    const auto& c=fn.code.at(*creation);
    if(c.op!=Op::Closure||c.a<0||size_t(c.a)>=p.functions.size()||
       !proof.construct_permitted(uint32_t(caller),*creation,uint32_t(c.a))||c.refs.size()!=c.edges.size())return false;
    const auto& f=p.functions.at(size_t(c.a));
    if(!f.type_params.empty()||f.effect_mask!=0||f.param_types.size()!=f.ports.size())return false;
    std::set<uint32_t> captured;
    for(size_t k=0;k<c.edges.size();++k){
        const auto e=c.edges[k];const auto ref=c.refs[k];
        if(e>=f.ports.size()||!captured.insert(e).second||ref<-1||(ref>=0&&size_t(ref)>=fn.ports.size()))return false;
    }
    // Captured aliases are only the already-proved immutable input aliases
    // in the known exact creation token. Never infer ownership from raw wire.
    const auto& signature=g.param_types.at(slot).at("closure");
    const auto& params=signature.at("params").as_object();
    if(params.size()!=f.ports.size()-captured.size()||
       !native_closed_generic_data_shape(f.returns,{},nullptr,work)||
       !native_closed_exact_instance_data(signature.at("returns"),f.returns,seeds,work))return false;
    for(uint32_t j=0;j<f.ports.size();++j)if(!captured.contains(j)){
        auto it=params.find(f.ports[j]);
        if(it==params.end()||!native_closed_generic_data_shape(f.param_types[j],{},nullptr,work)||
           !native_closed_exact_instance_data(it->second,f.param_types[j],seeds,work))return false;
    }
    size_t invoked=0;
    for(size_t j=0;j<g.code.size();++j)if(g.code[j].op==Op::Invoke){
        const auto& row=g.code[j];
        if(!proof.invoke_permitted(uint32_t(call.a),uint32_t(j),uint32_t(c.a))||
           !row.literal.is_array()||row.literal.as_array().size()!=params.size())return false;
        std::set<std::string> names;
        for(const auto& k:row.literal.as_array())if(!k.is_text()||!params.contains(k.as_text())||!names.insert(k.as_text()).second)return false;
        ++invoked;
    }
    return invoked>=1&&invoked<=16;
}
inline bool verified_native_closed_generic_helpers(const NativeV5Admission& verified){
    const auto& p=verified.program();
    const auto& proof=verified.closed_float_proof();
    if(!p||!proof||proof->program().get()!=p.get()||
       proof->checked_ir_sha256()!=verified.checked_ir_sha256())return false;
    const auto& fs=p->functions;
    if(fs.empty()||fs.size()>64||p->entry>=fs.size())return false;
    size_t work=0,total=0;
    std::set<size_t> generics,instantiated;
    std::map<size_t,size_t> higher_formals;
    for(size_t fid=0;fid<fs.size();++fid){
        const auto& f=fs[fid];
        if(f.code.empty()||f.code.size()>4096-total)return false;
        total+=f.code.size();
        if(f.type_params.empty())continue;
        if(fid==p->entry||f.typed_exits||f.exits!=std::vector<std::string>{"value"}||
           f.requires_atomic||(f.effect_mask!=0&&f.effect_mask!=EffectDynamic)||f.ports.size()!=f.param_types.size())return false;
        std::set<std::string> vars(f.type_params.begin(),f.type_params.end());
        if(vars.size()!=f.type_params.size()||vars.size()>1024||
           !native_closed_generic_data_shape(f.returns,vars,nullptr,work))return false;
        if(f.effect_mask==EffectDynamic){
            size_t slot=f.param_types.size();
            for(size_t k=0;k<f.param_types.size();++k){
                const auto& t=f.param_types[k];
                if(t.is_object()&&t.contains("closure")){
                    if(slot!=f.param_types.size()||!native_closed_callable_pattern(t,vars,work))return false;
                    slot=k;
                }else if(!native_closed_generic_data_shape(t,vars,nullptr,work))return false;
            }
            if(slot==f.param_types.size())return false;
            size_t invocations=0;
            for(const auto& i:f.code){
                if(i.op==Op::Invoke)++invocations;
                else if(i.op!=Op::Load&&i.op!=Op::End)return false;
            }
            if(!invocations||invocations>16)return false;
            higher_formals.emplace(fid,slot);generics.insert(fid);
            continue;
        }
        for(const auto& t:f.param_types)
            if(!native_closed_generic_data_shape(t,vars,nullptr,work))return false;
        // Original V109 pure data shape composition unchanged.
        for(const auto& i:f.code)switch(i.op){
        case Op::Const:case Op::Load:case Op::Bind:case Op::Unbind:
        case Op::List:case Op::Record:case Op::Jump:case Op::JumpFalse:
        case Op::End:case Op::Dup:case Op::Pop:break;
        default:return false;
        }
        generics.insert(fid);
    }
    for(size_t caller=0;caller<fs.size();++caller){
        const auto& f=fs[caller];
        for(size_t pc=0;pc<f.code.size();++pc){
            const auto& i=f.code[pc];
            if(i.op!=Op::Call&&i.op!=Op::Closure)continue;
            if(i.a<0||size_t(i.a)>=fs.size())return false;
            const size_t target=size_t(i.a);
            if(!generics.contains(target))continue;
            if(i.op!=Op::Call||!f.type_params.empty()||i.path.empty()||
               i.b<0||size_t(i.b)!=i.edges.size())return false;
            const auto& g=fs[target];
            std::set<uint32_t> ports(i.edges.begin(),i.edges.end());
            if(ports.size()!=i.edges.size()||ports.size()!=g.ports.size()||
               (!ports.empty()&&*ports.rbegin()>=g.ports.size()))return false;
            // These complete seeds exist only on final checked reachable
            // Call instructions; loader rejects the equivalent wire field.
            if(!i.literal.is_object()||i.literal.as_object().size()!=1||
               !i.literal.contains("type_bindings")||!i.literal.at("type_bindings").is_object())return false;
            const auto& seeds=i.literal.at("type_bindings").as_object();
            if(seeds.size()!=g.type_params.size())return false;
            std::set<std::string> vars(g.type_params.begin(),g.type_params.end());
            for(const auto& n:vars){
                auto found=seeds.find(n);
                if(found==seeds.end()||!native_closed_generic_data_shape(found->second,{},nullptr,work))return false;
            }
            // The independent loader already proved exact resolved actuals
            // and return on the CFG. Recheck bounded fully concrete shape
            // substitution here before admitting the native activation.
            for(auto edge:i.edges){
                const auto higher=higher_formals.find(target);
                if(higher!=higher_formals.end()&&edge==higher->second){
                    if(!native_closed_exact_callable_instance(*p,*proof,caller,pc,edge,seeds,work))return false;
                }else if(!native_closed_generic_data_shape(g.param_types.at(edge),vars,&seeds,work))return false;
            }
            if(!native_closed_generic_data_shape(g.returns,vars,&seeds,work))return false;
            instantiated.insert(target);
        }
    }
    return generics==instantiated;
}
// Fixed trusted generated bank construction, separate from the old
// pure/scheduler/raw resolver families. No caller-supplied NativeCode,
// entry pointers, metadata or arbitrary NativeResolver accepted.
inline std::shared_ptr<const ClosedFloatNativePlan> closed_float_native_plan(std::shared_ptr<const NativeV5Admission> verified){
    if(program||!verified||!verified->managed_closed_float_plan())
        throw Error("E_TARGET_UNSUPPORTED","exact independently proved closed Float native token required");
    auto checked=verified->program();
    const auto& digest=verified->checked_ir_sha256();
    auto matches=[&](const char* p){return p&&p[64]=='\0'&&std::string_view(p,64)==digest;};
    const bool width=verified->managed_width_plan();
    if(digest.size()!=64||!matches(bind_host_large_typed_plan_ir_sha256)||!matches(bind_host_float_plan_ir_sha256)||
       !matches(bind_host_closed_float_plan_ir_sha256)||!matches(bind_host_ir_sha256)||
       bind_host_async_plan_ir_sha256||bind_host_resource_plan_ir_sha256||
       width!=bool(bind_host_width_plan_ir_sha256)||(width&&!matches(bind_host_width_plan_ir_sha256))||
       !checked->extended_float||checked->functions.empty()||checked->functions.size()>64||checked->source_schema!=1||
       !checked->imports.empty()||!checked->constraints.empty()||!checked->atomic_regions.empty()||
       checked->functions.at(checked->entry).effect_mask!=(EffectHeap|EffectDynamic))
        throw Error("E_TARGET_UNSUPPORTED","exact concrete sealed closed Float native markers/bounded scope");
    const bool has_generic=std::any_of(checked->functions.begin(),checked->functions.end(),
        [](const Function& f){return !f.type_params.empty();});
    // Original concrete branch is unchanged; only opaque checked generic
    // data calls can satisfy this distinct narrow native admission.
    const bool proved_generic=has_generic&&verified_native_closed_generic_helpers(*verified);
    size_t total=0;
    for(const auto& f:checked->functions){
        if(f.typed_exits||f.exits!=std::vector<std::string>{"value"}||(!f.type_params.empty()&&!proved_generic)||
           f.requires_atomic||(f.effect_mask&~uint32_t(EffectHeap|EffectDynamic))||
           f.code.empty()||f.code.size()>4096-total)
            throw Error("E_TARGET_UNSUPPORTED","closed Float native concrete function/operation bounds");
        total+=f.code.size();
        for(const auto& i:f.code){
            switch(i.op){
            case Op::Const:case Op::Load:case Op::Bind:case Op::Unbind:case Op::List:case Op::Record:
            case Op::Call:case Op::Closure:case Op::Invoke:case Op::Jump:case Op::JumpFalse:
            case Op::End:case Op::Dup:case Op::Pop:case Op::ConstFloat:case Op::FloatUnary:
            case Op::FloatBinary:case Op::FloatCompare:case Op::CastNumeric:break;
            case Op::ConstInt:case Op::IntBinary:case Op::BitBinary:case Op::BitUnary:
            case Op::Shift:case Op::IntCompare:case Op::CastInt:
                if(!width)throw Error("E_TARGET_UNSUPPORTED","closed Float exact managed integer width gate missing");
                break;
            case Op::Prim:
                if(!(i.a>=0&&i.a<=int32_t(Prim::JoinText)&&large_pure_prim(Prim(i.a))))
                    throw Error("E_TARGET_UNSUPPORTED","closed Float native primitive denied");
                break;
            default:throw Error("E_TARGET_UNSUPPORTED","closed Float native operation denied");
            }
        }
    }
    constexpr auto bank=large_bank<0>(std::make_index_sequence<large_bank_size>{});
    program=std::move(checked);
    scheduler_mode=guarded_state_mode=verified_resource_mode=false;
    verified_width_mode=width;verified_float_mode=verified_closed_float_mode=strict_v5_mode=true;
    NativeCode code;code.program=program;code.verified_v5=std::move(verified);
    for(size_t i=0;i<program->functions.size();++i){
        auto e=bank[i];if(!e||e==&NativeFrame::interpreted_entry)
            throw Error("E_TARGET_UNSUPPORTED","closed Float generated native bank entry absent");
        code.entries.push_back(e);
    }
    return std::shared_ptr<const ClosedFloatNativePlan>(new ClosedFloatNativePlan(std::make_shared<const NativeCode>(std::move(code))));
}
} // namespace bind::host_direct
