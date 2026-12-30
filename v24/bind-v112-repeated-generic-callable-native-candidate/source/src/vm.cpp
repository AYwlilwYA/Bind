#include <bit>
#include <cstddef>
#include "vm.hpp"
#include "managed_gc.hpp"
#include "checked_ir_v5.hpp"
#include "semantic_int.hpp"
#include "semantic_float.hpp"
#include "canonical_identity.hpp"
#include "digest.hpp"
#include "failure_domain.hpp"
#include "ffi.hpp"
#include "runtime_trace.hpp"
#include <algorithm>
#include <limits>
#include <mutex>
#include <set>
#include <unordered_map>
#include <unordered_set>
#include <utility>

namespace bind {
namespace {
using VerifiedV5Program=std::pair<std::shared_ptr<const Program>,std::string>;
VerifiedV5Program verify_native_v5_program(const Json& descriptor,std::string_view expected_sha256,bool width_profile,bool permit_width_scheduler=false,bool float_plan=false){
    // The independent loader validates the complete wire shape and proof,
    // including every nonempty semantic table, before any native admission.
    auto program=std::make_shared<const Program>(load_checked_ir_v5(descriptor));
    // This is an execution-capability gate, not a second proof system.
    // The actual independent schema5 loader proves local scheduler
    // authority provenance, replay-safe ordinary calls and guarded atomic
    // regions. Only the explicitly implemented shared gates are admitted;
    // no future foreign, callback or dynamic call by implication. Width and
    // scheduler gates compose only through the explicit exact plan factory.
    const bool stateful=!program->atomic_regions.empty();
    constexpr uint32_t state_effects=EffectStateRead|EffectStateWrite|EffectAtomic;
    constexpr uint32_t scheduler_effects=EffectActivation|EffectClock|EffectContext;
    auto deny=[](){throw Error("E_TARGET_UNSUPPORTED","native schema5 requires independently verified ordinary scheduler, pure or explicitly guarded state Program");};
    // The old factory remains narrow. Even a signature-only width Program
    // needs the explicitly selected width-plan factory, and conversely a
    // marker cannot install a width profile on an unrelated Program.
    if(program->extended_float!=float_plan)throw Error("E_TARGET_UNSUPPORTED","Float native gate needs exact independently admitted plan");
    if(float_plan&&(!program->constraints.empty()||stateful))deny();
    if(program->source_schema!=1||program->extended_scalar!=width_profile||!program->imports.empty())deny();
    std::vector<bool> guarded_regions(program->atomic_regions.size(),false);
    for(const auto& c:program->constraints){
        if(c.boundary==ConstraintBoundary::Commit){
            if(!stateful||c.atomic_region>=guarded_regions.size())deny();
            guarded_regions[c.atomic_region]=true;
        }else if(c.boundary!=ConstraintBoundary::Enter&&c.boundary!=ConstraintBoundary::Return)deny();
    }
    // Capability partition only: even a future loader supporting
    // unguarded transactions cannot mint our guarded-only native token.
    for(size_t k=0;k<program->atomic_regions.size();++k)
        if(!guarded_regions[k]||!program->atomic_regions[k].footprint_complete)deny();
    for(const auto& f:program->functions){
        // Legacy width-only factory retains its original refusal; a
        // composed plan requires the separate scheduler marker too.
        if((width_profile&&!permit_width_scheduler&&(f.effect_mask&scheduler_effects))||
           (f.effect_mask&~(scheduler_effects|(stateful?state_effects:0u)))||(!stateful&&f.requires_atomic)||
           (f.exits!=std::vector<std::string>{"value"}&&!f.typed_exits))deny();
        if(f.typed_exits&&(f.effect_mask||f.requires_atomic||stateful))deny();
        if(float_plan&&(f.effect_mask||f.requires_atomic||f.typed_exits))deny();
        for(const auto& i:f.code){
            switch(i.op){
                case Op::Const:case Op::Load:case Op::Bind:case Op::Unbind:
                case Op::List:case Op::Record:case Op::Call:case Op::Jump:case Op::JumpFalse:
                case Op::End:case Op::Dup:case Op::Pop:case Op::Variant:case Op::Match:break;
                case Op::ConstFloat:
                    if(!float_plan||!float_type(i.literal.at("type")))deny();
                    break;
                case Op::FloatUnary:case Op::FloatBinary:case Op::FloatCompare:case Op::CastNumeric:
                    if(!float_plan||i.checked_operand_type.is_null())deny();
                    break;
                case Op::ConstInt:
                    if(!width_profile)deny();
                    break;
                case Op::IntBinary:case Op::BitBinary:case Op::BitUnary:
                case Op::Shift:case Op::IntCompare:case Op::CastInt:{
                    // Independent loader derived this from the converged CFG,
                    // including all reachable operand proofs. Nothing is
                    // accepted from caller-asserted wire operand metadata.
                    const auto type=integer_type(i.checked_operand_type);
                    if(!width_profile||!type||!executable_int(*type))deny();
                    break;}
                case Op::AtomicBegin:case Op::AtomicEnd:if(!stateful)deny();break;
                case Op::Emit:case Op::Wait:
                    if(float_plan)deny();
                    if(i.text.starts_with("@callback/"))deny();
                    break;
                case Op::Spawn:
                    if(float_plan)deny();
                    if(i.a<0||size_t(i.a)>=program->functions.size()||
                       !program->functions[size_t(i.a)].type_params.empty())deny();
                    break;
                case Op::Join:if(float_plan)deny();break;
                case Op::Prim:
                    if(i.a<0||i.a>int32_t(Prim::JoinText))deny();
                    if(i.a==int32_t(Prim::Alloc)||i.a==int32_t(Prim::Read)||i.a==int32_t(Prim::Write)||
                       (!stateful&&(i.a==int32_t(Prim::CellRead)||i.a==int32_t(Prim::CellWrite))))deny();
                    break;
                default:deny();
            }
        }
    }
    // Complete Map/sum/guard/region proof belongs to this exact immutable
    // independently loaded Program, not an emitter reconstructed table.
    auto digest=sha256_bytes(identity_dump(descriptor));
    if(expected_sha256!=digest)throw Error("E_VERSION","native schema5 canonical checked IR digest mismatch");
    return {std::move(program),std::move(digest)};
}
}
std::shared_ptr<const NativeV5Admission> verify_native_v5(const Json& descriptor,std::string_view expected_sha256){
    auto [program,digest]=verify_native_v5_program(descriptor,expected_sha256,false);
    return std::shared_ptr<const NativeV5Admission>(new NativeV5Admission(std::move(program),std::move(digest)));
}
std::shared_ptr<const NativeV5Admission> verify_native_v5_width_plan(
        const Json& descriptor,std::string_view expected_sha256,std::string_view width_plan_sha256){
    // The caller is the trusted fixed driver/SDK linking an exact native
    // plan. The witness is the new compiled plan's digest, not a flag on
    // source/checked IR. Old factory/signature and old artifacts stay narrow.
    if(width_plan_sha256!=expected_sha256)
        throw Error("E_TARGET_UNSUPPORTED","native width plan identity missing or differs from exact checked Program");
    auto [program,digest]=verify_native_v5_program(descriptor,expected_sha256,true);
    return std::shared_ptr<const NativeV5Admission>(new NativeV5Admission(std::move(program),std::move(digest)));
}
std::shared_ptr<const NativeV5Admission> verify_native_v5_plan(
        const Json& descriptor,std::string_view expected_sha256,std::string_view width_plan_sha256,
        std::string_view scheduler_plan_sha256){
    // This function is a capability coverage check for an exact native
    // plan, not another language type/effect proof or an authority grant.
    const bool width=!width_plan_sha256.empty(),scheduler=!scheduler_plan_sha256.empty();
    if((width&&width_plan_sha256!=expected_sha256)||(scheduler&&scheduler_plan_sha256!=expected_sha256))
        throw Error("E_TARGET_UNSUPPORTED","native plan marker differs from exact checked Program");
    auto [program,digest]=verify_native_v5_program(descriptor,expected_sha256,width,scheduler);
    const bool actual_scheduler=std::any_of(program->functions.begin(),program->functions.end(),
        [](const Function& f){return bool(f.effect_mask&(EffectActivation|EffectClock|EffectContext));});
    if(actual_scheduler!=scheduler)
        throw Error("E_TARGET_UNSUPPORTED","native scheduler marker must match exact checked Program requirements");
    return std::shared_ptr<const NativeV5Admission>(new NativeV5Admission(std::move(program),std::move(digest)));
}
std::shared_ptr<const NativeV5Admission> verify_native_v5_float_plan(const Json& descriptor,std::string_view expected,std::string_view floating,std::string_view width){
    if(floating.empty()||floating!=expected||(!width.empty()&&width!=expected))
        throw Error("E_TARGET_UNSUPPORTED","native Float marker must match exact checked Program");
    auto [program,digest]=verify_native_v5_program(descriptor,expected,!width.empty(),false,true);
    return std::shared_ptr<const NativeV5Admission>(new NativeV5Admission(std::move(program),std::move(digest)));
}
std::shared_ptr<const NativeV5Admission> verify_native_v5_closed_float_plan(const Json& descriptor,std::string_view expected,std::string_view floating,std::string_view width,std::string_view closed){
    if(floating.empty()||floating!=expected||closed.empty()||closed!=expected||(!width.empty()&&width!=expected))
        throw Error("E_TARGET_UNSUPPORTED","closed Float native markers must match exact checked Program");
    auto proof=verify_closed_float_wire(descriptor,expected);
    auto p=proof->program();
    if(!p->extended_float||p->extended_scalar!=!width.empty())
        throw Error("E_TARGET_UNSUPPORTED","closed Float independently checked width requirements differ");
    return std::shared_ptr<const NativeV5Admission>(new NativeV5Admission(p,std::string(expected),std::move(proof)));
}
namespace {
using K=ValueKind;
void require(bool ok,const char* code,const std::string& message){
    if(!ok)throw Error(code,message);
}
struct PreparedInstruction {
    const Instruction* native=nullptr;
    Value constant;
    std::vector<std::string> keys;
    std::optional<TypeSpec> sum;
    std::optional<TypeSpec> map_type;
    std::vector<TypeSpec> attempt_operands;
    TypeBindings call_type_seeds; // derived only by exact independent verifier
};
struct PreparedFunction {
    const Function* native=nullptr;
    std::vector<TypeSpec> params;
    TypeSpec returns;
    std::vector<PreparedInstruction> code;
};
struct PreparedImport {
    const Import* native=nullptr;
    std::vector<TypeSpec> params;
    TypeSpec returns;
};
struct Prepared {
    std::shared_ptr<const Program> source;
    bool managed_gc_allowed=false; // derived once from this immutable checked Program
    std::vector<PreparedFunction> functions;
    std::vector<PreparedImport> imports;
    std::vector<std::vector<size_t>> enter_constraints,return_constraints;
    std::vector<std::vector<size_t>> commit_constraints;
    std::map<std::pair<uint32_t,uint32_t>,uint32_t> atomic_begin_sites,atomic_end_sites;
    explicit Prepared(std::shared_ptr<const Program> p,const std::shared_ptr<const ClosedFloatAdmission>& closed={}):source(std::move(p)){
        if(closed)require(closed->program().get()==source.get(),"E_TARGET_UNSUPPORTED","closed Float proof binds exact Program identity");
        require(bool(source)&&!source->functions.empty(),"E_SCHEMA","missing checked program");
        require(source->entry<source->functions.size(),"E_SCHEMA","entry index out of bounds");
        managed_gc_allowed=managed_gc_eligible(*source);
        // The caller must supply a checked Program. Defend the old SDK
        // resolver boundary against absent derived numeric feature metadata.
        if(source->extended_float){
            require(source->source_schema==1&&source->imports.empty()&&source->atomic_regions.empty(),
                    "E_UNSUPPORTED","Float external/atomic combination not admitted");
            if(closed)require(source->constraints.empty()&&source->functions.at(source->entry).effect_mask==(EffectHeap|EffectDynamic),
                             "E_UNSUPPORTED","closed Float requires exact independently proved scope");
            for(const auto& f:source->functions)require(!(f.effect_mask&~(closed?uint32_t(EffectHeap|EffectDynamic):0u))&&!f.requires_atomic,
                    "E_UNSUPPORTED","Float first cut pure synchronous or sealed checked closed data");
        }
        functions.reserve(source->functions.size());
        for(auto& f:source->functions){
            require(f.param_types.size()==f.ports.size()&&f.locals.size()>=f.ports.size(),
                    "E_SCHEMA","invalid parameter slots");
            if(!source->extended_float){
                require(!contains_float_type(f.returns),"E_SCHEMA","missing checked Float Program feature");
                for(const auto& t:f.param_types)require(!contains_float_type(t),"E_SCHEMA","missing checked Float Program feature");
            }
            PreparedFunction out;out.native=&f;
            for(auto& t:f.param_types)out.params.push_back(decode_type(t,f.type_params));
            out.returns=decode_type(f.returns,f.type_params);
            out.code.reserve(f.code.size());
            for(auto& i:f.code){
                if(!source->extended_float){
                    require(!float_numeric_op(i.op)&&!contains_float_type(i.checked_operand_type),
                            "E_SCHEMA","missing checked Float Program feature");
                    // Only semantic type positions, never arbitrary Const JSON.
                    if(i.op==Op::Variant||i.op==Op::Match)
                        require(!contains_float_type(i.literal),"E_SCHEMA","missing checked Float witness");
                    if(i.op==Op::Record&&i.literal.is_object()&&i.literal.contains("map_type"))
                        require(!contains_float_type(i.literal.at("map_type")),"E_SCHEMA","missing checked Float Map witness");
                    if(i.op==Op::Prim&&i.literal.is_object()){
                        if(i.literal.contains("attempt"))require(!contains_float_type(i.literal.at("attempt")),"E_SCHEMA","missing checked Float attempt witness");
                        if(i.literal.contains("operands")&&i.literal.at("operands").is_array())
                            for(const auto& t:i.literal.at("operands").as_array())require(!contains_float_type(t),"E_SCHEMA","missing checked Float operand witness");
                    }
                    if(i.op==Op::Call&&i.literal.is_object()&&i.literal.contains("type_bindings")&&i.literal.at("type_bindings").is_object())
                        for(const auto& [_,t]:i.literal.at("type_bindings").as_object())require(!contains_float_type(t),"E_SCHEMA","missing checked Float generic witness");
                }
                PreparedInstruction x;x.native=&i;
                if(i.op==Op::Const)x.constant=from_json(i.literal);
                else if(i.op==Op::ConstInt)x.constant=fixed_int_literal(i.literal);
                else if(i.op==Op::ConstFloat)x.constant=fixed_float_literal(i.literal);
                else if(i.op==Op::Record||i.op==Op::Invoke){
                    const Json* keys=&i.literal;
                    if(i.op==Op::Record&&i.literal.is_object()){
                        require(source->extended_collections&&i.literal.as_object().size()==2&&
                                i.literal.contains("keys")&&i.literal.contains("map_type"),
                                "E_SCHEMA","invalid prepared typed Map construction");
                        keys=&i.literal.at("keys");
                        x.map_type=decode_type(i.literal.at("map_type"),f.type_params);
                        require(x.map_type->kind==TypeSpec::Kind::Map,"E_SCHEMA","expected complete Map descriptor");
                    }
                    require(keys->is_array(),"E_SCHEMA","missing prepared keys");
                    for(auto& k:keys->as_array())x.keys.push_back(k.as_text());
                    if(x.map_type)require(i.a>=0&&size_t(i.a)==x.keys.size()&&std::is_sorted(x.keys.begin(),x.keys.end())&&
                        std::adjacent_find(x.keys.begin(),x.keys.end())==x.keys.end(),"E_SCHEMA","typed Map key order/arity");
                }
                if(i.op==Op::Call&&!i.literal.is_null()){
                    require(i.a>=0&&size_t(i.a)<source->functions.size()&&i.literal.is_object()&&
                            i.literal.as_object().size()==1&&i.literal.contains("type_bindings")&&
                            i.literal.at("type_bindings").is_object(),"E_SCHEMA","invalid derived generic Call evidence");
                    const auto& target=source->functions[size_t(i.a)];
                    for(const auto& [name,term]:i.literal.at("type_bindings").as_object()){
                        require(std::find(target.type_params.begin(),target.type_params.end(),name)!=target.type_params.end(),
                                "E_SCHEMA","derived generic seed for unknown callee TypeParamID");
                        // Decode in caller lexical scope, not callee scope.
                        x.call_type_seeds.emplace(name,decode_type(term,f.type_params));
                    }
                }
                if(i.op==Op::Prim&&!i.literal.is_null()){
                    require(source->extended_sum&&i.a>=0&&i.a<=int32_t(Prim::JoinText)&&
                            attempt_arity(Prim(i.a))>=0&&attempt_arity(Prim(i.a))==i.b,
                            "E_SCHEMA","invalid checked attempt primitive/arity or missing Sum profile");
                    require(i.literal.is_object()&&i.literal.as_object().size()==2&&i.literal.contains("attempt")&&i.literal.contains("operands"),
                            "E_SCHEMA","invalid checked operation attempt descriptor");
                    const auto& t=i.literal.at("attempt");
                    require(t.is_object()&&t.as_object().size()==1&&t.contains("sum")&&t.at("sum").is_object()&&
                            t.at("sum").as_object().size()==2&&t.at("sum").contains("Ok")&&t.at("sum").contains("Error")&&
                            t.at("sum").at("Error")==failure_type(),"E_SCHEMA","operation attempt must have ordinary Result witness");
                    const auto& a=i.literal.at("operands");
                    require(a.is_array()&&a.as_array().size()==size_t(i.b),"E_SCHEMA","operation attempt missing checked operands");
                    const auto& ok=t.at("sum").at("Ok");
                    const Json i64("i64"),text("text"),any("any");
                    switch(Prim(i.a)){
                    case Prim::Add:case Prim::Sub:case Prim::Mul:case Prim::Div:case Prim::Mod:
                        require(ok==i64&&a.as_array()[0]==i64&&a.as_array()[1]==i64,"E_SCHEMA","invalid arithmetic attempt contract");break;
                    case Prim::TextI64:
                        require(ok==i64&&a.as_array()[0]==text,"E_SCHEMA","invalid decimal attempt contract");break;
                    case Prim::TextJson:
                        require(ok==any&&a.as_array()[0]==text,"E_SCHEMA","invalid JSON attempt contract");break;
                    case Prim::BytesText:
                        require(ok==text&&a.as_array()[0]==Json(Json::Object{{"list",i64}}),"E_SCHEMA","invalid UTF8 attempt contract");break;
                    case Prim::Slice:
                        require(a.as_array()[1]==i64&&a.as_array()[2]==i64,"E_SCHEMA","invalid slice attempt indices");break;
                    case Prim::Remove:
                        require(a.as_array()[1]==i64,"E_SCHEMA","invalid remove attempt index");break;
                    default:break;
                    }
                    for(const auto& arg:a.as_array())x.attempt_operands.push_back(decode_type(arg,f.type_params));
                    x.sum=decode_type(t,f.type_params);
                    require(x.sum->kind==TypeSpec::Kind::Sum,"E_SCHEMA","invalid checked attempt result type");
                }
                if(i.op==Op::Variant||i.op==Op::Match){
                    require(source->extended_sum,"E_SCHEMA","sum instruction missing Program extension witness");
                    x.sum=decode_type(i.literal,f.type_params);
                    require(x.sum->kind==TypeSpec::Kind::Sum,"E_SCHEMA","sum instruction requires finite type");
                    if(i.op==Op::Match){
                        require(i.edges.size()==x.sum->keys.size()&&i.refs.size()==i.edges.size(),
                                "E_SCHEMA","non-exhaustive match instruction table");
                        for(size_t j=0;j<i.edges.size();++j)
                            require(i.edges[j]<f.code.size()&&i.refs[j]>=-1&&
                                  (i.refs[j]<0||size_t(i.refs[j])<f.locals.size()),"E_SCHEMA","invalid match target/binder");
                    }
                }
                out.code.push_back(std::move(x));
            }
            functions.push_back(std::move(out));
        }
        imports.reserve(source->imports.size());
        for(const auto& imp:source->imports){
            require(!contains_float_type(imp.returns),"E_UNSUPPORTED","Float foreign ABI is not admitted");
            for(const auto& t:imp.param_types)require(!contains_float_type(t),"E_UNSUPPORTED","Float foreign ABI is not admitted");
        }
        for(auto& imp:source->imports){
            require(imp.ports.size()==imp.param_types.size(),"E_SCHEMA","invalid imported parameter slots");
            PreparedImport i;i.native=&imp;
            for(auto& t:imp.param_types)i.params.push_back(decode_type(t));
            i.returns=decode_type(imp.returns);imports.push_back(std::move(i));
        }
        // Constraints are checked metadata of this exact immutable Program.
        // A raw host Program must not accidentally supply invalid indices or
        // turn a declared guard into an effectful/generic/multi-exit call.
        enter_constraints.resize(functions.size());return_constraints.resize(functions.size());
        commit_constraints.resize(source->atomic_regions.size());
        std::set<std::pair<uint32_t,std::string>> atomic_ids;
        for(uint32_t k=0;k<source->atomic_regions.size();++k){
            const auto& a=source->atomic_regions[k];
            require(a.owner<functions.size()&&!a.id.empty()&&atomic_ids.emplace(a.owner,a.id).second,"E_SCHEMA","invalid stable atomic identity");
            const auto& code=functions[a.owner].native->code;
            require(a.begin_pc<a.end_pc&&a.end_pc<code.size()&&code[a.begin_pc].op==Op::AtomicBegin&&
                    code[a.end_pc].op==Op::AtomicEnd&&code[a.begin_pc].a==int32_t(a.end_pc)&&code[a.end_pc].a==int32_t(a.begin_pc),
                    "E_SCHEMA","checked atomic region instruction pair mismatch");
            require(atomic_begin_sites.emplace(std::make_pair(a.owner,a.begin_pc),k).second&&
                    atomic_end_sites.emplace(std::make_pair(a.owner,a.end_pc),k).second,"E_SCHEMA","duplicate atomic region instruction pair");
            auto canonical=[](const std::vector<std::string>& v){return std::is_sorted(v.begin(),v.end())&&
                std::adjacent_find(v.begin(),v.end())==v.end();};
            require(canonical(a.reads)&&canonical(a.writes),"E_SCHEMA","noncanonical checked atomic cell footprint");
        }
        std::set<std::string> constraint_ids;
        for(size_t k=0;k<source->constraints.size();++k){
            const auto& c=source->constraints[k];
            require(!c.id.empty()&&c.revision>0&&constraint_ids.insert(c.id).second,
                    "E_SCHEMA","invalid/duplicate checked constraint identity");
            require(c.target<functions.size()&&c.predicate<functions.size(),"E_SCHEMA","constraint definition index out of bounds");
            const auto& target=*functions[c.target].native;const auto& predicate=*functions[c.predicate].native;
            auto pure=[](const Function& f){return f.effect_mask==0&&!f.requires_atomic&&f.type_params.empty()&&
                f.exits.size()==1&&f.exits.front()=="value";};
            const bool commit=c.boundary==ConstraintBoundary::Commit;
            require((commit||pure(target))&&pure(predicate)&&functions[c.predicate].returns.kind==TypeSpec::Kind::Bool,
                    "E_SCHEMA","constraint definitions must be pure synchronous concrete single-value functions, predicate Bool");
            require(c.boundary==ConstraintBoundary::Enter||c.boundary==ConstraintBoundary::Return||commit,
                    "E_SCHEMA","invalid checked constraint boundary");
            if(commit)require(c.atomic_region<source->atomic_regions.size()&&source->atomic_regions[c.atomic_region].owner==c.target&&
                source->atomic_regions[c.atomic_region].footprint_complete,"E_SCHEMA","guarded commit requires exact complete atomic site");
            require(c.bindings.size()==predicate.ports.size(),"E_SCHEMA","incomplete checked constraint binding");
            std::vector<bool> seen(predicate.ports.size(),false);
            for(const auto& b:c.bindings){
                require(b.predicate_port<seen.size()&&!seen[b.predicate_port],"E_SCHEMA","invalid/duplicate predicate port");
                seen[b.predicate_port]=true;
                require(commit?((b.observation==ConstraintObservation::BeforeCell||b.observation==ConstraintObservation::TentativeCell)&&
                    !b.cell.empty()&&std::binary_search(source->atomic_regions[c.atomic_region].reads.begin(),source->atomic_regions[c.atomic_region].reads.end(),b.cell)):
                        ((b.observation==ConstraintObservation::Input&&b.input_port<target.ports.size())||
                        (b.observation==ConstraintObservation::Result&&c.boundary==ConstraintBoundary::Return)),
                        "E_SCHEMA","invalid observation for checked constraint boundary");
            }
            if(commit)commit_constraints[c.atomic_region].push_back(k);
            else (c.boundary==ConstraintBoundary::Enter?enter_constraints:return_constraints)[c.target].push_back(k);
        }
    }
};
// All activations of the same immutable Program share translated constants
// and descriptor tables. Weak entries deliberately do not pin old revisions
// after the final VM/frame/closure owner releases them.
std::shared_ptr<const Prepared> prepare_shared(std::shared_ptr<const Program> program){
    static std::mutex lock;
    static std::unordered_map<const Program*,std::weak_ptr<const Prepared>> cache;
    {
        std::lock_guard guard(lock);
        if(auto it=cache.find(program.get());it!=cache.end())
            if(auto live=it->second.lock())return live;
    }
    auto candidate=std::make_shared<const Prepared>(std::move(program));
    std::lock_guard guard(lock);
    auto key=candidate->source.get();
    if(auto it=cache.find(key);it!=cache.end())
        if(auto live=it->second.lock())return live;
    for(auto it=cache.begin();it!=cache.end();)
        if(it->second.expired())it=cache.erase(it);else ++it;
    cache[key]=candidate;return candidate;
}
struct Slot {
    std::optional<Value> value;
    std::optional<Ref> alias;
};
enum class GuardPhase { Body, Enter, Return };
struct Frame {
    std::shared_ptr<const Prepared> program;
    std::shared_ptr<const NativeCode> native;
    uint32_t target=0;
    uint64_t revision=1,context=0;
    size_t pc=0;
    uint64_t managed_gate_step=UINT64_MAX; // once per actual native tick in this activation
    std::vector<Slot> locals;
    std::vector<Value> stack;
    TypeBindings inferred;
    // Only constrained activations retain original input values. Current
    // local/aliased slots may be rebound by ordinary function execution.
    std::vector<Value> original_inputs;
    GuardPhase guard_phase=GuardPhase::Body;
    size_t next_constraint=0;
    std::optional<Value> pending_return;
    int32_t pending_exit=0;
    const PreparedFunction& fn()const{return program->functions.at(target);}
};
struct ActiveConstraint {
    std::shared_ptr<const Program> program;
    size_t relation_index=0,target_depth=0;
    uint64_t program_revision=0,target_context=0,predicate_context=0,started_steps=0;
    const ConstraintRelation& relation()const{return program->constraints.at(relation_index);}
};
const char* boundary_name(ConstraintBoundary boundary){
    return boundary==ConstraintBoundary::Enter?"enter":boundary==ConstraintBoundary::Return?"return":"commit";
}
const char* pause_name(PauseKind kind){
    switch(kind){case PauseKind::Emit:return "emit";case PauseKind::Wait:return "wait";case PauseKind::Spawn:return "spawn";
    case PauseKind::Join:return "join";case PauseKind::GroupNew:return "group_new";case PauseKind::GroupClose:return "group_close";
    case PauseKind::GroupCancel:return "group_cancel";case PauseKind::Now:return "now";case PauseKind::CellRead:return "cell_read";
    case PauseKind::CellWrite:return "cell_write";case PauseKind::AtomicBegin:return "atomic_begin";case PauseKind::AtomicEnd:return "atomic_end";
    case PauseKind::ForeignCall:return "foreign_call";}return "unknown";
}
// A sealed attempt remains attached to the original AtomicEnd activation.
// It owns the exact detached MVCC values, never another transaction or VM.
enum class CommitDisposition : int64_t { Pending, Conflict, Committed, Rejected, Aborted };
const char* disposition_name(CommitDisposition d){
    switch(d){case CommitDisposition::Pending:return "pending";case CommitDisposition::Conflict:return "conflict";
    case CommitDisposition::Committed:return "committed";case CommitDisposition::Rejected:return "rejected";default:return "aborted";}
}
struct CommitGuardAttempt {
    Pause boundary;
    CommitObservations observations;
    CommitGuardStage stage=CommitGuardStage::Observe;
    uint64_t attempt=0;
    size_t target_depth=0,next=0,first_log=0;
    std::optional<size_t> rejected_relation;
    std::set<std::string,std::less<>> validated_cells;
    // Untruncated small per-attempt verdict identities for exact commit
    // evidence. Ordinary debugger history remains separately bounded.
    struct Verdict {size_t relation;uint64_t predicate_context,start,end;bool passed;};
    std::vector<Verdict> verdicts;
};
std::string constraint_path(std::string_view id){
    std::string out="$/constraints/";
    for(char c:id){if(c=='~')out+="~0";else if(c=='/')out+="~1";else out+=c;}
    return out;
}
void require_immutable_observation(const Value& v){
    // Any can legally receive managed references. Type equality alone is
    // not proof of an immutable observation; reject nested references too.
    // Shared immutable container storage can be traversed once per identity.
    std::vector<const Value*> todo{&v};std::unordered_set<const void*> visited;
    size_t nodes=0;
    while(!todo.empty()){
        auto current=todo.back();todo.pop_back();
        require(++nodes<=MAX_VALUE_NODES,"E_RESOURCE","constraint observation exceeds traversal bound");
        require(current->kind()!=K::Ref,"E_TYPE","constraint observation is not an immutable value (contains a reference)");
        if(auto identity=current->container_identity();identity&&!visited.insert(identity).second)continue;
        if(current->kind()==K::List){for(const auto& item:current->as_list())todo.push_back(&item);}
        else if(current->kind()==K::Record){for(const auto& [_,item]:current->as_record())todo.push_back(&item);}
        else if(current->kind()==K::Map){for(const auto& [_,item]:current->as_map())todo.push_back(&item);}
        else if(current->kind()==K::Sum)todo.push_back(&current->sum_payload());
        require(todo.size()<=MAX_VALUE_NODES,"E_RESOURCE","constraint observation exceeds traversal bound");
    }
}
using DenseArgs=std::map<uint32_t,Value>;
using Captures=std::map<uint32_t,Ref>;
struct CheckpointData {
    const void* owner=nullptr;
    std::vector<Frame> frames;
    Pause pause;
    std::string path;
};
void append_frame_roots(const std::vector<Frame>& frames,GcRoots& out){
    for(auto& f:frames){out.visit();
        for(auto& s:f.locals){out.visit();
            if(s.value)out.push_back(*s.value);
            if(s.alias)out.push_back(Value::ref(*s.alias));
        }
        out.append(f.stack);
        out.append(f.original_inputs);
        if(f.pending_return)out.push_back(*f.pending_return);
    }
}
void append_pause_roots(const Pause& p,GcRoots& out){
    out.visit();out.append(p.args);
    for(auto& [_,v]:p.bindings)out.push_back(v);
}
}

struct VM::Impl {
    Limits limits;
    ExecutionBudget budget;
    bool owns_heap,heap_exposed=false;
    std::shared_ptr<Heap> heap;
    std::unique_ptr<ManagedGc> managed_gc;
    std::function<void(size_t,const std::vector<Value>&)> owner_managed_gc;
    std::function<void()> owner_heap_exposure;
    std::shared_ptr<const Prepared> primary;
    std::shared_ptr<const ClosedFloatAdmission> closed_float;
    std::shared_ptr<const NativeCode> closed_native_code;
    uint64_t primary_revision=1,next_id=1,root_id=0,root_version=1;
    size_t peak=0;
    std::function<uint64_t()> ids;
    NativeResolver native;
    std::shared_ptr<HostRegistry> hosts;
    std::function<void(uint64_t)> guard;
    std::shared_ptr<RuntimeTrace> trace;
    std::shared_ptr<const NativeV5Admission> native_float_plan;
    std::shared_ptr<const NativeV5Admission> native_trace_plan;
    uint64_t native_regions=0,max_native_region_ticks=0;
    std::vector<Frame> frames;
    VMState state=VMState::Ready;
    std::optional<Pause> pending;
    std::optional<Trap> error;
    std::optional<ActiveConstraint> active_constraint;
    std::optional<CommitGuardAttempt> commit_guard;
    uint32_t atomic_region=UINT32_MAX;
    uint64_t atomic_begin_step=0,atomic_context=0;
    Json::Array constraint_log;
    uint64_t constraint_completed=0,constraint_omitted=0;
    Value returned,raw;
    std::string reason,path="$";
    std::vector<std::string> exit_ports;
    bool atomic=false,started=false;

    Impl(std::shared_ptr<const Program> p,Limits l,std::shared_ptr<Heap> h,
         uint64_t revision,std::function<uint64_t()> id,NativeResolver resolver,
         std::shared_ptr<HostRegistry> registry,std::shared_ptr<const ClosedFloatAdmission> proof={},std::shared_ptr<const ClosedFloatNativePlan> plan={})
        :limits(l),budget(l.max_steps),owns_heap(!h),heap(h?std::move(h):std::make_shared<Heap>()),
         closed_float(std::move(proof)),primary_revision(revision),ids(std::move(id)),native(std::move(resolver)),hosts(std::move(registry)){
        require(l.max_frames>0,"E_DEPTH","frame limit must be positive");
        if(plan){
            closed_native_code=plan->code();
            require(closed_float&&closed_native_code&&closed_native_code->program.get()==p.get()&&
                    closed_native_code->verified_v5&&closed_native_code->verified_v5->closed_float_proof().get()==closed_float.get()&&
                    closed_native_code->verified_v5->program().get()==p.get()&&closed_native_code->entries.size()==p->functions.size()&&
                    std::all_of(closed_native_code->entries.begin(),closed_native_code->entries.end(),[](NativeEntry e){return e&&e!=&NativeFrame::interpreted_entry;}),
                    "E_TARGET_UNSUPPORTED","sealed closed Float exact independently proved fixed native bank");
            native_float_plan=closed_native_code->verified_v5;
        }
        if(closed_float){
            require(owns_heap&&!ids&&!native&&!hosts&&closed_float->program().get()==p.get(),"E_TARGET_UNSUPPORTED","sealed closed Float has no external execution authority");
            // Bypass global Prepared cache only for independently sealed
            // proof, never write a permissive Prepared into raw VM cache.
            primary=std::make_shared<const Prepared>(std::move(p),closed_float);
        }else primary=prepare(std::move(p));
    }
    std::shared_ptr<const Prepared> prepare(std::shared_ptr<const Program> p){
        if(primary&&primary->source.get()==p.get())return primary;
        require(!closed_float,"E_TARGET_UNSUPPORTED","sealed closed Float cannot load another Program");
        return prepare_shared(std::move(p));
    }
    uint64_t allocate_context(){
        uint64_t id=ids?ids():next_id++;
        require(id>0&&id<=uint64_t(INT64_MAX),"E_RESOURCE","context identity exhausted");
        return id;
    }
    template<class Fill>void trace_frame(std::string_view kind,const Frame& f,uint32_t pc,
                                          std::string_view where,Fill&& fill)noexcept{
        if(!trace)return;
        trace->program_event(f.program->source.get(),f.revision,kind,[&](Json::Object& row){
            row.emplace("definition",f.fn().native->id);row.emplace("root_context",int64_t(root_id));
            row.emplace("context",int64_t(f.context));row.emplace("step",int64_t(budget.steps));
            row.emplace("pc",pc!=UINT32_MAX?Json(int64_t(pc)):Json(nullptr));row.emplace("path",std::string(where));fill(row);
        });
    }
    void trace_activation()noexcept{
        if(!trace)return;
        const auto& f=frames.back();const Frame* parent=frames.size()>1?&frames[frames.size()-2]:nullptr;
        bool predicate_root=active_constraint&&active_constraint->predicate_context==0;
        trace_frame("activation",f,UINT32_MAX,"$",[&](Json::Object& row){
            row.emplace("parent_context",parent?Json(int64_t(parent->context)):Json(nullptr));
            row.emplace("origin",predicate_root?"constraint":parent?"call_or_invoke":"root");
            if(predicate_root)row.emplace("constraint",active_constraint->relation().id);
            else if(parent&&parent->pc>0&&parent->pc-1<parent->fn().native->code.size()){
                size_t pc=parent->pc-1;const auto& ins=parent->fn().native->code[pc];
                if(ins.op==Op::Call||ins.op==Op::Invoke)row.emplace("callsite",Json::Object{{"definition",parent->fn().native->id},
                    {"pc",int64_t(pc)},{"path",ins.path},{"kind",ins.op==Op::Call?"call":"invoke"}});
            }
            TraceOutlineBudget observation;Json::Object inputs;const auto& ports=f.fn().native->ports;
            bool complete=ports.size()<=16;
            for(size_t i=0;i<std::min<size_t>(ports.size(),16);++i){
                const auto& slot=f.locals[i];if(!observation.nodes){complete=false;break;}
                if(ports[i].size()>128||ports[i].size()>observation.bytes){complete=false;continue;}
                observation.bytes-=ports[i].size();
                if(slot.value){auto [v,c]=trace_outline(*slot.value,observation);inputs.emplace(ports[i],std::move(v));complete=complete&&c;}
                else{inputs.emplace(ports[i],Json::Object{{"alias_not_read_for_trace",true}});complete=false;}
            }
            row.emplace("inputs",std::move(inputs));row.emplace("input_port_count",int64_t(ports.size()));row.emplace("inputs_complete",complete);
            // An observed activation may have solved generic bindings;
            // do not guess missing types or transport a partial type witness.
            if((f.program->source->extended_sum||f.program->source->extended_collections)&&!f.fn().native->type_params.empty()){
                Json::Object names;
                const auto& declared=f.fn().native->type_params;
                for(size_t j=0;j<std::min<size_t>(declared.size(),16);++j){
                    const auto& name=declared[j];
                    if(name.size()>128||name.size()>observation.bytes)break;
                    observation.bytes-=name.size();
                    names.emplace(name,Json(f.inferred.find(name)!=f.inferred.end()));
                }
                row.emplace("type_bindings_observed",std::move(names));
                row.emplace("type_witness_omitted",true);
                row.emplace("type_param_count",int64_t(declared.size()));
            }
        });
    }
    void reset(){
        require(!started||state==VMState::Returned||state==VMState::Failed||state==VMState::Cancelled,
                "E_RUNTIME","cannot replace active VM execution");
        frames.clear();pending.reset();error.reset();returned={};raw={};
        active_constraint.reset();constraint_log.clear();constraint_completed=0;constraint_omitted=0;
        commit_guard.reset();atomic_region=UINT32_MAX;atomic_begin_step=0;atomic_context=0;
        reason.clear();exit_ports.clear();root_id=0;root_version=primary_revision;
        budget.steps=0;peak=0;native_regions=0;max_native_region_ticks=0;path="$";atomic=false;state=VMState::Ready;started=true;
    }
    uint32_t target(const Prepared& p,std::string_view name){
        if(name.empty())return p.source->entry;
        auto it=p.source->by_id.find(name);
        require(it!=p.source->by_id.end(),"E_REF","unknown definition "+std::string(name));
        return it->second;
    }
    DenseArgs dense(const Prepared& p,uint32_t target,const Arguments& args){
        DenseArgs result;
        auto& fn=*p.functions.at(target).native;
        for(auto& [k,v]:args){
            auto it=std::lower_bound(fn.ports.begin(),fn.ports.end(),k);
            require(it!=fn.ports.end()&&*it==k,"E_BIND","unknown stable parameter "+k);
            validate_boundary_value(v,*heap);
            result.emplace(uint32_t(it-fn.ports.begin()),v);
        }
        return result;
    }
    static bool needs_container_witness(const TypeSpec& term,const TypeBindings& bindings,size_t depth=0){
        require(depth<=160,"E_RESOURCE","typed container obligation depth limit");
        using T=TypeSpec::Kind;
        if(term.kind==T::Variable){
            auto it=bindings.find(term.name);
            return it!=bindings.end()&&needs_container_witness(it->second,bindings,depth+1);
        }
        if(term.kind==T::List||term.kind==T::Map)return true;
        if(term.kind==T::Record||term.kind==T::Sum)
            for(const auto& child:term.items)if(needs_container_witness(child,bindings,depth+1))return true;
        return false;
    }
    Value attach_checked(Value value,const TypeSpec& term,const TypeBindings& bindings){
        if(needs_container_witness(term,bindings))
            if(auto resolved=resolve_type_witness(term,bindings))
                return attach_type_witness(value,*resolved,*heap);
        // No invented element type for a truly parametric empty container.
        return value;
    }
    void push(std::shared_ptr<const Prepared> p,uint32_t target,
              DenseArgs args,Captures captures,uint64_t revision,TypeBindings type_seeds={}){
        require(frames.size()<limits.max_frames,"E_DEPTH","activation frame limit exceeded");
        auto& f=p->functions.at(target);
        auto& fn=*f.native;
        require(!fn.requires_atomic||atomic,"E_ATOMIC","definition requires an enclosing transaction");
        require(!atomic||!(fn.effect_mask&(EffectHeap|EffectActivation|EffectClock|EffectAtomic|
                                           EffectForeign|EffectDynamic)),
                "E_ATOMIC","definition is not replay safe inside transaction");
        require(args.size()+captures.size()==fn.ports.size(),"E_BIND",
                "call must bind all stable parameters exactly once");
        bool constrained=!p->enter_constraints.at(target).empty()||!p->return_constraints.at(target).empty();
        if(constrained){
            require(!atomic,"E_ATOMIC","constraint activation inside an atomic transaction is not supported");
            require(captures.empty(),"E_CONSTRAINT_UNSUPPORTED","constrained target cannot use captured mutable aliases");
            require(!active_constraint,"E_CONSTRAINT","constraint predicate cannot activate a constrained subject");
        }
        if(active_constraint){
            // Defense in depth at the common activation boundary. No
            // external effect/captured alias may enter a checking frame.
            require(fn.effect_mask==0&&!fn.requires_atomic&&captures.empty(),"E_CONSTRAINT_UNSUPPORTED",
                    "constraint predicate dependency is not pure synchronous execution");
        }
        if(managed_gc||owner_managed_gc)
            require(p->managed_gc_allowed,"E_TARGET_UNSUPPORTED","managed GC excludes foreign-effect activations");
        Frame frame;frame.program=std::move(p);frame.target=target;
        if(native||closed_native_code){
            // Never run an uncompiled revision through the interpreter in a
            // compiled execution. Pin the exact generated module per frame.
            const auto& source=frame.program->source;
            require(!source->extended_float||(native_float_plan&&native_float_plan->program().get()==source.get()),
                    "E_TARGET_UNSUPPORTED","Float native activation needs exact preinstalled plan");
            if(closed_native_code){
                require(source.get()==closed_float->program().get()&&revision==primary_revision&&
                        closed_native_code->verified_v5->closed_float_proof().get()==closed_float.get(),
                        "E_TARGET_UNSUPPORTED","sealed closed Float exact fixed bank Program/revision/proof");
                frame.native=closed_native_code;
            }else frame.native=native(source);
            if(source->extended_float)require(frame.native&&frame.native->verified_v5.get()==native_float_plan.get()&&
                    frame.native->program.get()==source.get()&&frame.native->entries.size()==source->functions.size()&&
                    std::all_of(frame.native->entries.begin(),frame.native->entries.end(),
                        [](NativeEntry e){return e&&e!=&NativeFrame::interpreted_entry;}),
                    "E_TARGET_UNSUPPORTED","Float native requires matching verified noninterpreted continuation plan");
            if(native_trace_plan)
                require(trace&&trace->belongs_to(source.get(),revision)&&frame.native&&
                        frame.native->verified_v5.get()==native_trace_plan.get(),
                        "E_TARGET_UNSUPPORTED","native trace requires the same exact verified plan at every activation");
            // No extended_sum flag or source compiler receipt self-authorizes
            // native execution. Only a token minted by the independent v5
            // loader for this exact Program can enable this plan.
            const bool source1_fixed_width=source->source_schema==1&&source->extended_scalar;
            if(source1_fixed_width||source->extended_sum||source->extended_collections||!source->constraints.empty()||
               !source->atomic_regions.empty()||(frame.native&&frame.native->verified_v5)){
                require(frame.native&&frame.native->verified_v5&&
                        frame.native->verified_v5->program().get()==source.get()&&
                        frame.native->program.get()==source.get()&&
                        frame.native->entries.size()==source->functions.size()&&
                        std::all_of(frame.native->entries.begin(),frame.native->entries.end(),
                            [](NativeEntry e){return e&&e!=&NativeFrame::interpreted_entry;}),
                        "E_TARGET_UNSUPPORTED","native finite sum, typed Map or constrained Program requires exact independently verified schema5 native plan");
                if(source1_fixed_width)
                    require(frame.native->verified_v5->managed_width_plan(),
                            "E_TARGET_UNSUPPORTED","schema5 fixed-width requires exact managed width plan");
            }
            require(frame.native&&frame.native->program.get()==frame.program->source.get()&&
                    target<frame.native->entries.size()&&frame.native->entries[target],
                    "E_UNSUPPORTED","no compiled continuation for exact pinned definition/revision");
            if(frame.native->entries[target]==&NativeFrame::interpreted_entry){
#ifdef BIND_NATIVE_ONLY
                throw Error("E_UNSUPPORTED","explicit interpreted region forbidden in native-only runtime");
#else
                // Host supplied this exact per-definition mode, not a
                // missing native artifact fallback. Frame uses old checked
                // VM dispatch under the same activation kernel.
                frame.native.reset();
#endif
            }
        }
#ifdef BIND_NATIVE_ONLY
        else throw Error("E_UNSUPPORTED","native-only runtime requires compiled continuation");
#endif
        frame.revision=revision;frame.context=allocate_context();
        frame.locals.resize(fn.locals.size());
        if(constrained)frame.original_inputs.reserve(fn.ports.size());
        if(constrained&&!frame.program->enter_constraints[target].empty())frame.guard_phase=GuardPhase::Enter;
        std::vector<Value> activation_evidence;
        if(!fn.type_params.empty())activation_evidence.reserve(fn.ports.size());
        for(uint32_t i=0;i<fn.ports.size();++i){
            auto a=args.find(i);auto c=captures.find(i);
            require((a!=args.end())!=(c!=captures.end()),"E_BIND","missing or duplicate port "+fn.ports[i]);
            Value v;
            if(c!=captures.end()){
                require(heap->kind(c->second)=="binding","E_HEAP","invalid captured binding");
                frame.locals[i].alias=c->second;v=heap->get(c->second);
            }else{
                v=a->second;frame.locals[i].value=std::move(a->second);
            }
            if(fn.type_params.empty()){
                require(matches_type(v,f.params[i],frame.inferred,*heap),"E_TYPE",
                        "argument "+fn.ports[i]+" does not match parameter type");
            }else activation_evidence.push_back(v);
            if(constrained)frame.original_inputs.push_back(v);
        }
        if(!fn.type_params.empty()){
            // Values and capture snapshots are collected first. The solver
            // jointly resolves every constraint and then validates all ports;
            // port order cannot become a type-selection rule.
            std::vector<std::pair<const Value*,const TypeSpec*>> evidence;
            evidence.reserve(fn.ports.size());
            for(size_t i=0;i<activation_evidence.size();++i)
                evidence.emplace_back(&activation_evidence[i],&f.params[i]);
            frame.inferred=solve_type_bindings(evidence,*heap,std::move(type_seeds));
        }else require(type_seeds.empty(),"E_SCHEMA","unexpected generic seed on monomorphic activation");
        // Attach complete admitted type witnesses to immutable by-value
        // slots only. Never mutate a captured heap binding or any alias.
        for(size_t i=0;i<frame.locals.size()&&i<f.params.size();++i){
            auto& slot=frame.locals[i];
            if(slot.value&&!slot.alias){
                slot.value=attach_checked(std::move(*slot.value),f.params[i],frame.inferred);
                if(constrained)frame.original_inputs[i]=*slot.value;
            }
        }
        if(frames.empty()){root_id=frame.context;root_version=revision;exit_ports=fn.exits;}
        frames.push_back(std::move(frame));peak=std::max(peak,frames.size());
        trace_activation();
    }
    Value load(Frame& f,int32_t slot){
        require(slot>=0&&size_t(slot)<f.locals.size(),"E_RUNTIME","invalid local slot");
        auto& s=f.locals[size_t(slot)];
        if(s.alias){if(atomic&&s.value)return *s.value;return heap->get(*s.alias);}
        require(bool(s.value),"E_REF","unbound local "+f.fn().native->locals[size_t(slot)]);
        return *s.value;
    }
    Ref capture(Frame& f,int32_t slot){
        require(slot>=0&&size_t(slot)<f.locals.size(),"E_RUNTIME","invalid capture slot");
        auto& s=f.locals[size_t(slot)];
        if(!s.alias){
            require(bool(s.value),"E_REF","unbound captured local");
            s.alias=heap->allocate("binding",*s.value);s.value.reset();
        }
        return *s.alias;
    }
    void bind(Frame& f,int32_t slot,Value value){
        require(slot>=0&&size_t(slot)<f.locals.size(),"E_RUNTIME","invalid bind slot");
        auto& s=f.locals[size_t(slot)];
        if(s.alias){
            if(atomic) {
                // Read-only lexical captures are snapshotted once, before
                // the retry loop. Mutating an aliased heap slot is not a
                // CellStore transaction and must not leak on abort.
                require(s.value&&*s.value==value,"E_ATOMIC",
                        "aliased binding mutation in replayable transaction");
            }else {action(f);heap->write(*s.alias,std::move(value));}
        }
        else s.value=std::move(value);
    }
    Value pop(Frame& f){
        require(!f.stack.empty(),"E_RUNTIME","operand stack underflow");
        auto v=std::move(f.stack.back());f.stack.pop_back();return v;
    }
    std::vector<Value> pop_values(Frame& f,size_t n){
        require(n<=f.stack.size(),"E_RUNTIME","operand stack underflow");
        std::vector<Value> values(n);
        for(size_t i=n;i>0;--i)values[i-1]=pop(f);
        return values;
    }
    DenseArgs edges(const std::vector<uint32_t>& ids,std::vector<Value> values){
        require(ids.size()==values.size(),"E_RUNTIME","invalid lowered call edges");
        DenseArgs args;
        for(size_t j=0;j<values.size();++j)
            require(args.emplace(ids[j],std::move(values[j])).second,"E_BIND","duplicate call edge");
        return args;
    }
    void log_constraint(std::string_view status,std::string_view code,std::string_view where){
        if(!active_constraint)return;
        const auto& a=*active_constraint;const auto& c=a.relation();
        if(trace)trace->program_event(a.program.get(),a.program_revision,"constraint_verdict",[&](Json::Object& row){
            row.emplace("constraint",c.id);row.emplace("constraint_revision",c.revision);row.emplace("boundary",boundary_name(c.boundary));
            row.emplace("definition",a.program->functions.at(c.predicate).id);row.emplace("target_context",int64_t(a.target_context));
            row.emplace("context",a.predicate_context?Json(int64_t(a.predicate_context)):Json(nullptr));row.emplace("root_context",int64_t(root_id));
            row.emplace("step",int64_t(budget.steps));row.emplace("path",std::string(where));row.emplace("pc",nullptr);
            row.emplace("status",std::string(status));row.emplace("code",code.empty()?Json(nullptr):Json(std::string(code)));
            if(commit_guard&&c.boundary==ConstraintBoundary::Commit){row.emplace("attempt",int64_t(commit_guard->attempt));
                row.emplace("atomic_begin_step",int64_t(commit_guard->boundary.atomic_begin_step));row.emplace("publication","pending");}
        });
        ++constraint_completed;
        // Diagnostics must not grow without limit in a constrained loop.
        // Every guard still executes; omission affects evidence, not semantics.
        if(constraint_log.size()>=1024){++constraint_omitted;return;}
        Json::Object row{{"id",c.id},{"revision",c.revision},
            {"boundary",boundary_name(c.boundary)},
            {"target",a.program->functions[c.target].id},{"predicate",a.program->functions[c.predicate].id},
            {"program_revision",int64_t(a.program_revision)},{"target_context",int64_t(a.target_context)},
            {"predicate_context",a.predicate_context?Json(int64_t(a.predicate_context)):Json(nullptr)},
            {"status",std::string(status)},{"code",code.empty()?Json(nullptr):Json(std::string(code))},
            {"path",std::string(where)},{"start_steps",int64_t(a.started_steps)},
            {"end_steps",int64_t(budget.steps)},{"steps",int64_t(budget.steps-a.started_steps)}};
        if(c.boundary==ConstraintBoundary::Commit){
            const auto& g=*commit_guard;row.emplace("atomic",a.program->atomic_regions.at(c.atomic_region).id);
            row.emplace("atomic_begin_step",int64_t(g.boundary.atomic_begin_step));row.emplace("attempt",int64_t(g.attempt));
            row.emplace("commit_disposition",int64_t(CommitDisposition::Pending));
        }
        constraint_log.emplace_back(std::move(row));
    }
    void mark_commit_disposition(CommitDisposition disposition){
        if(!commit_guard)return;
        if(trace){const auto& g=*commit_guard;trace->program_event(g.boundary.program.get(),g.boundary.version,"constraint_attempt_disposition",[&](Json::Object& row){
            const auto& site=g.boundary.program->atomic_regions.at(g.boundary.atomic_region);
            row.emplace("definition",g.boundary.program->functions.at(site.owner).id);row.emplace("pc",int64_t(site.end_pc));
            row.emplace("path",g.boundary.program->functions.at(site.owner).code.at(site.end_pc).path);
            row.emplace("atomic",site.id);row.emplace("context",int64_t(g.boundary.context));row.emplace("root_context",int64_t(root_id));
            row.emplace("step",int64_t(budget.steps));row.emplace("attempt",int64_t(g.attempt));row.emplace("atomic_begin_step",int64_t(g.boundary.atomic_begin_step));
            row.emplace("disposition",disposition_name(disposition));
        });}
        // In-place integer status updates require no dynamic string/log
        // allocation after the actual commit linearization point.
        for(size_t i=commit_guard->first_log;i<constraint_log.size();++i)
            if(constraint_log[i].contains("commit_disposition"))constraint_log[i].at("commit_disposition")=Json(int64_t(disposition));
    }
    void set_error(std::string code,std::string message,std::string where,
                   VMState terminal=VMState::Failed){
        if(active_constraint){
            const auto& c=active_constraint->relation();
            log_constraint(terminal==VMState::Cancelled?"cancelled":code=="E_CONSTRAINT"?"rejected":"incomplete",code,where);
            message="constraint "+c.id+"@"+std::to_string(c.revision)+": "+message;
            active_constraint.reset();
        }
        mark_commit_disposition(CommitDisposition::Aborted);commit_guard.reset();
        if(trace&&!frames.empty())trace_frame("terminal_error",frames.back(),UINT32_MAX,where,[&](Json::Object& row){
            row.emplace("code",code);row.emplace("status",terminal==VMState::Cancelled?"cancelled":"failed");
        });
        error.emplace(std::move(code),std::move(message),std::move(where),budget.steps);
        state=terminal;frames.clear();pending.reset();atomic=false;atomic_region=UINT32_MAX;atomic_begin_step=0;atomic_context=0;
    }
    void publish(Frame& f,int32_t index,Value v){
        const auto& fn=*f.fn().native;
        // The selected reason and raw payload remain the actual exit
        // observation. Calls and root Value receive the derived exact Sum.
        auto wrapped=fn.typed_exits?make_sum_value(resolve_sum_type(f.fn().returns,f.inferred),
                         fn.exits.at(size_t(index)),v,*heap):wrap_exit(fn,index,v);
        const bool root=frames.size()==1;
        if(root){raw=v;returned=std::move(wrapped);reason=fn.exits.at(size_t(index));state=VMState::Returned;}
        else frames[frames.size()-2].stack.push_back(std::move(wrapped));
        // Record only the actual published value, not a pending subject End
        // whose return constraint has yet to run.
        if(trace){uint32_t pc=UINT32_MAX;
            if(f.pc>0&&f.pc-1<fn.code.size()&&fn.code[f.pc-1].op==Op::End)pc=uint32_t(f.pc-1);
            trace_frame("return",f,pc,pc!=UINT32_MAX?fn.code[pc].path:path,[&](Json::Object& row){
                row.emplace("parent_context",root?Json(nullptr):Json(int64_t(frames[frames.size()-2].context)));
                row.emplace("exit",fn.exits.at(size_t(index)));row.emplace("value",trace_value(v));
            });
        }
        frames.pop_back();
    }
    const std::vector<size_t>& phase_constraints(const Frame& f)const{
        return f.guard_phase==GuardPhase::Enter?f.program->enter_constraints.at(f.target):
               f.program->return_constraints.at(f.target);
    }
    void launch_constraint(){
        auto& target_frame=frames.back();
        if(commit_guard&&commit_guard->stage==CommitGuardStage::Checking&&!active_constraint){
            auto& g=*commit_guard;
            require(frames.size()==g.target_depth&&target_frame.context==g.boundary.context,"E_RUNTIME","commit guard target activation changed");
            auto prepared=target_frame.program;const auto version=target_frame.revision;
            const auto& indices=prepared->commit_constraints.at(g.boundary.atomic_region);
            require(g.next<indices.size(),"E_RUNTIME","invalid commit guard cursor");
            const size_t i=indices[g.next++];const auto& c=prepared->source->constraints[i];
            active_constraint=ActiveConstraint{prepared->source,i,frames.size(),version,target_frame.context,0,budget.steps};
            path=constraint_path(c.id);DenseArgs args;
            for(const auto& b:c.bindings){
                const auto& observation=g.observations.at(b.cell);
                // Both values belong to one immutable observed cell view.
                // Ref-bearing views have no admitted constraint transport.
                if(g.validated_cells.insert(b.cell).second){
                    validate_value(observation.before);validate_value(observation.tentative);
                    require_immutable_observation(observation.before);require_immutable_observation(observation.tentative);
                }
                const auto& v=b.observation==ConstraintObservation::BeforeCell?observation.before:observation.tentative;
                require(args.emplace(b.predicate_port,v).second,"E_RUNTIME","duplicate checked commit predicate parameter");
            }
            push(std::move(prepared),c.predicate,std::move(args),{},version);
            active_constraint->predicate_context=frames.back().context;return;
        }
        if(target_frame.guard_phase==GuardPhase::Body)return;
        require(!active_constraint,"E_RUNTIME","overlapping constraint activation");
        const auto& indices=phase_constraints(target_frame);
        require(target_frame.next_constraint<indices.size(),"E_RUNTIME","invalid pending constraint cursor");
        const size_t index=indices[target_frame.next_constraint++];
        auto prepared=target_frame.program;const auto version=target_frame.revision;
        const auto& c=prepared->source->constraints[index];
        active_constraint=ActiveConstraint{prepared->source,index,frames.size(),version,target_frame.context,0,budget.steps};
        path=constraint_path(c.id);
        DenseArgs args;
        for(const auto& b:c.bindings){
            const Value* v=nullptr;
            if(b.observation==ConstraintObservation::Input)v=&target_frame.original_inputs.at(b.input_port);
            else{
                require(target_frame.pending_return.has_value(),"E_RUNTIME","constraint result observation before return");
                v=&*target_frame.pending_return;
            }
            require_immutable_observation(*v);
            require(args.emplace(b.predicate_port,*v).second,"E_RUNTIME","duplicate checked predicate parameter");
        }
        // This is an ordinary, independently checked Bind activation using
        // the existing resolver, heap, exact revision, frame limit and fuel.
        // No source re-evaluation, separate interpreter or skipped checks.
        push(std::move(prepared),c.predicate,std::move(args),{},version);
        active_constraint->predicate_context=frames.back().context;
    }
    void finish(Frame& f,int32_t index,Value v){
        const auto& fn=*f.fn().native;
        require(index>=0&&size_t(index)<fn.exits.size(),"E_END","invalid stable end port");
        const auto& complete=f.fn().returns;
        if(fn.typed_exits)require(complete.kind==TypeSpec::Kind::Sum&&complete.keys==fn.exits,
                                  "E_TYPE","typed exit witness differs from stable cases");
        const auto& expected=fn.typed_exits?complete.items.at(size_t(index)):complete;
        require(fn.type_params.empty()?matches_type(v,expected,f.inferred,*heap):
                matches_bound_type(v,expected,f.inferred,*heap),"E_TYPE",
                "end payload does not match declared return/exit case type");
        v=attach_checked(std::move(v),expected,f.inferred);
        if(active_constraint&&f.context==active_constraint->predicate_context){
            const auto& a=*active_constraint;const auto& c=a.relation();
            require(index==0&&v.kind()==K::Bool,"E_TYPE","constraint must return exact Bool");
            if(c.boundary==ConstraintBoundary::Commit){
                auto& g=*commit_guard;
                require(g.stage==CommitGuardStage::Checking&&frames.size()==g.target_depth+1,
                        "E_RUNTIME","invalid transaction predicate continuation depth");
                bool passed=v.as_bool();
                if(!passed)path=constraint_path(c.id);
                // False is tentative until the same tx validates all base
                // versions. A stale false observation must retry, not be
                // mistaken for a verified current-state violation.
                log_constraint(passed?"passed":"rejected",passed?"":"E_CONSTRAINT",path);
                g.verdicts.push_back({a.relation_index,a.predicate_context,a.started_steps,budget.steps,passed});
                if(!passed)g.rejected_relation=a.relation_index;
                active_constraint.reset();frames.pop_back();
                auto& parent=frames.back();
                const auto& indices=parent.program->commit_constraints.at(g.boundary.atomic_region);
                if(!passed||g.next==indices.size()){
                    g.stage=passed?CommitGuardStage::Passed:CommitGuardStage::Rejected;
                    // Predicate returned, but target is still at the exact
                    // AtomicEnd. Only trusted tx/CAS may advance it.
                    pending=g.boundary;state=VMState::Paused;
                }
                return;
            }
            if(!v.as_bool()){
                path=constraint_path(c.id);
                throw Error("E_CONSTRAINT","predicate returned false",path);
            }
            require(frames.size()==a.target_depth+1,"E_RUNTIME","invalid constraint continuation depth");
            log_constraint("passed","",path);
            active_constraint.reset();frames.pop_back();
            auto& parent=frames.back();
            require(parent.guard_phase!=GuardPhase::Body,"E_RUNTIME","constraint target boundary disappeared");
            if(parent.next_constraint==phase_constraints(parent).size()){
                if(parent.guard_phase==GuardPhase::Enter){
                    parent.guard_phase=GuardPhase::Body;parent.next_constraint=0;
                }else{
                    require(parent.pending_return.has_value(),"E_RUNTIME","constraint return payload disappeared");
                    // Publish immediately on the final predicate instruction,
                    // even if this instruction consumed the last total/quantum
                    // tick. Boundary bookkeeping does not charge extra fuel.
                    auto payload=std::move(*parent.pending_return);
                    publish(parent,parent.pending_exit,std::move(payload));
                }
            }
            return;
        }
        require(f.guard_phase==GuardPhase::Body,"E_RUNTIME","function ended during pending constraint");
        if(!f.program->return_constraints.at(f.target).empty()){
            require(index==0,"E_RUNTIME","constraint return requires single value exit");
            // The subject's End instruction has executed; its result is
            // not pushed into the caller (or exposed as a root result) yet.
            f.pending_return=std::move(v);f.pending_exit=index;
            f.guard_phase=GuardPhase::Return;f.next_constraint=0;return;
        }
        publish(f,index,std::move(v));
    }
    void suspend(Frame& f,PauseKind kind,std::vector<Value> args={},
                 int32_t slot=-1,std::string text={},Arguments bindings={}){
        require(!active_constraint,"E_CONSTRAINT_UNSUPPORTED","constraint predicate cannot suspend or perform host effects");
        pending=Pause{kind,f.context,f.revision,f.program->source,std::move(text),
                      std::move(bindings),std::move(args),slot};
        state=VMState::Paused;
        trace_frame("pause_request",f,f.pc?uint32_t(f.pc-1):UINT32_MAX,path,[&](Json::Object& row){
            row.emplace("pause_kind",pause_name(kind));row.emplace("name",pending->text);row.emplace("args",trace_values(pending->args));
        });
    }

    void unbind(Frame& f,int32_t slot){
        require(slot>=0&&size_t(slot)<f.locals.size(),"E_RUNTIME","invalid local slot");
        require(!atomic||!f.locals[size_t(slot)].alias,"E_ATOMIC",
                "aliased binding unbind in replayable transaction");
        f.locals[size_t(slot)]={};
    }
    void dup(Frame& f){
        require(!f.stack.empty(),"E_RUNTIME","operand stack underflow");
        f.stack.push_back(f.stack.back());
    }
    // These are the shared checked operation bodies, used by both VM
    // dispatch and direct NativeFrame sites. Never perform a second tick.
    void construct_constant(Frame& f,const PreparedInstruction& x){
        require(x.native&&(x.native->op==Op::Const||x.native->op==Op::ConstInt||x.native->op==Op::ConstFloat),
                "E_RUNTIME","invalid prepared constant site");
        f.stack.push_back(x.constant);
    }
    void construct_list(Frame& f,const PreparedInstruction& x){
        require(x.native&&x.native->op==Op::List&&x.native->a>=0,"E_RUNTIME","invalid list arity");
        auto v=Value::list(pop_values(f,size_t(x.native->a)));validate_value(v);
        f.stack.push_back(std::move(v));
    }
    void construct_record(Frame& f,const PreparedInstruction& x){
        require(x.native&&x.native->op==Op::Record&&x.native->a>=0&&size_t(x.native->a)==x.keys.size(),
                "E_RUNTIME","invalid prepared record field layout");
        auto values=pop_values(f,x.keys.size());std::map<std::string,Value> result;
        for(size_t j=0;j<values.size();++j)
            require(result.emplace(x.keys[j],std::move(values[j])).second,"E_RUNTIME","duplicate record key");
        if(x.map_type){
            auto witness=resolve_type_witness(*x.map_type,f.inferred);
            require(witness.has_value(),"E_TYPE","map construction needs complete resolved element witness");
            f.stack.push_back(make_map_value(*witness,std::move(result),*heap));
        }else{
            auto value=Value::record(std::move(result));validate_value(value);
            f.stack.push_back(std::move(value));
        }
    }
    void construct_variant(Frame& f,const PreparedInstruction& x){
        const auto& i=*x.native;
        require(x.sum.has_value(),"E_SCHEMA","missing prepared finite sum type");
        auto witness=resolve_sum_type(*x.sum,f.inferred);
        auto payload=pop(f);
        f.stack.push_back(make_sum_value(witness,i.text,std::move(payload),*heap));
    }
    uint32_t dispatch_match(Frame& f,const PreparedInstruction& x){
        const auto& i=*x.native;
        require(x.sum.has_value(),"E_SCHEMA","missing prepared finite match type");
        auto subject=pop(f);
        require(subject.kind()==K::Sum&&(f.fn().native->type_params.empty()?
                matches_type(subject,*x.sum,f.inferred,*heap):matches_bound_type(subject,*x.sum,f.inferred,*heap)),
                "E_TYPE","match subject does not match complete checked sum witness");
        auto it=std::lower_bound(x.sum->keys.begin(),x.sum->keys.end(),subject.sum_case());
        require(it!=x.sum->keys.end()&&*it==subject.sum_case(),"E_MATCH","unrecognized stable case");
        size_t j=size_t(it-x.sum->keys.begin());
        const auto at=uint32_t(f.pc-1);
        if(i.refs[j]>=0){unbind(f,i.refs[j]);bind(f,i.refs[j],subject.sum_payload());}
        f.pc=i.edges[j];
        // A multiway match is not a binary branch statistic.
        trace_frame("match",f,at,i.path,[&](Json::Object& row){
            row.emplace("case",subject.sum_case());row.emplace("successor_pc",int64_t(f.pc));});
        return uint32_t(f.pc);
    }
    bool checked_primitive(Frame& f,const PreparedInstruction& x){
        const auto& i=*x.native;
        require(i.b>=0,"E_RUNTIME","invalid primitive arity");
        if(x.sum){
            require(!atomic,"E_ATOMIC","operation attempt is not admitted in atomic retry profile");
            require(attempt_arity(Prim(i.a))==i.b,"E_SCHEMA","invalid checked attempt primitive");
            // Operand evaluation, call/constraint execution, witness
            // resolution and result construction are NOT in catch scope.
            auto witness=resolve_sum_type(*x.sum,f.inferred);
            auto args=pop_values(f,size_t(i.b));
            require(args.size()==x.attempt_operands.size(),"E_SCHEMA","attempt checked operands absent");
            auto bindings=f.inferred;
            for(size_t j=0;j<args.size();++j){
                validate_boundary_value(args[j],*heap);
                require(f.fn().native->type_params.empty()?matches_type(args[j],x.attempt_operands[j],bindings,*heap):
                        matches_bound_type(args[j],x.attempt_operands[j],bindings,*heap),
                        "E_TYPE","operation attempt argument does not match checked type");
            }
            Value value;std::string tag="Ok";
            try{value=apply_primitive(Prim(i.a),args,*heap,f.context);}
            catch(const RecoverableDomainError& e){
                tag="Error";
                value=Value::record({{"code",Value::text(e.code)},{"kind",Value::text(failure_domain_name(e.domain))},
                    {"message",Value::text(e.what())},{"path",Value::text(i.path)},{"detail_path",Value::text(e.path)}});
            }
            f.stack.push_back(make_sum_value(witness,std::move(tag),std::move(value),*heap));
            // Record only an actually constructed attempt result. This is
            // a tagged outcome (normal continuation), not a branch jump.
            trace_frame("attempt",f,uint32_t(f.pc-1),i.path,[&](Json::Object& row){
                row.emplace("case",f.stack.back().sum_case());
                row.emplace("successor_pc",int64_t(f.pc));
            });
        }else return primitive(f,Prim(i.a),size_t(i.b));
        return false; // attempted pure operation never pauses
    }
    void typed_integer(Frame& f,const PreparedInstruction& site){
        const auto& i=*site.native;
        require(checked_integer_operand_op(i.op),"E_RUNTIME","not a checked integer operation site");
        const size_t arity=(i.op==Op::BitUnary||i.op==Op::CastInt)?1u:2u;
        // The actual prepared row supplies type/width/operator/flags.
        // Interpreter and native gate share pop order, errors and result.
        auto args=pop_values(f,arity);
        f.stack.push_back(apply_integer_instruction(i,args));
    }
    void typed_float(Frame& f,const PreparedInstruction& site){
        const auto& i=*site.native;
        require(float_operand_op(i.op)&&f.program->source->extended_float,
                "E_RUNTIME","not a checked floating operation site");
        const size_t arity=(i.op==Op::FloatUnary||i.op==Op::CastNumeric)?1u:2u;
        auto args=pop_values(f,arity);
        f.stack.push_back(apply_float_instruction(i,args));
    }
    const PreparedInstruction& managed_site(Frame& f,uint32_t at,Op op,bool allow_const_int=false){
        const auto& code=f.fn().code;
        require(f.native&&at<code.size()&&f.pc==size_t(at)+1&&budget.steps>0&&
                f.managed_gate_step!=budget.steps,"E_RUNTIME","managed operation without exact native site tick");
        const auto& x=code[at];
        require(x.native&&x.native->path==path&&
                (x.native->op==op||(allow_const_int&&x.native->op==Op::ConstInt)),
                "E_RUNTIME","managed operation site/path/opcode mismatch");
        f.managed_gate_step=budget.steps;
        return x;
    }
    // Isolated operation semantics: both actual modes arrive after charging
    // the same instruction, and both select the exact checked successor.
    bool condition_after_tick(Frame& f,const PreparedInstruction& x){
        const auto& i=*x.native;const auto& def=f.fn();
        require(i.op==Op::JumpFalse&&f.pc>0&&f.pc<=def.code.size(),"E_RUNTIME","not a checked branch site");
        const uint32_t executed=uint32_t(f.pc-1);const bool condition=truth(pop(f));
        if(!condition){
            require(i.a>=0&&size_t(i.a)<=def.code.size(),"E_RUNTIME","invalid jump");
            f.pc=size_t(i.a);
        }
        if(trace)trace->branch(f.program->source.get(),f.revision,f.target,executed,root_id,f.context,budget.steps,condition,uint32_t(f.pc));
        return condition;
    }
    void action(Frame& f){if(guard)guard(f.context);}
    void append_roots(GcRoots& out)const{
        append_frame_roots(frames,out);
        if(pending)append_pause_roots(*pending,out);
        if(commit_guard)for(const auto& [_,v]:commit_guard->observations){out.push_back(v.before);out.push_back(v.tentative);}
        if(state==VMState::Returned){out.push_back(raw);out.push_back(returned);}
    }
    void mark_heap_exposed()noexcept{
        heap_exposed=true;
        // The only installed owner callback marks the Scheduler non-collecting.
        // Exposure of a raw native Heap borrow may escape this instruction.
        if(owner_heap_exposure)owner_heap_exposure();
    }
    void before_allocation(size_t upper_bound,const std::vector<Value>& temporaries){
        // Crucial: pop_values has detached these actual argument/capture
        // Values from the frame; supply them explicitly before allocation.
        if(owner_managed_gc){owner_managed_gc(upper_bound,temporaries);return;}
        if(managed_gc)managed_gc->before_allocation(upper_bound,[&](size_t){return heap_exposed||atomic;},[&](size_t cap){
            GcRoots roots(cap);append_roots(roots);roots.append(temporaries);return roots.take();
        });
    }
    bool primitive(Frame& f,Prim op,size_t argc){
        auto args=pop_values(f,argc);
        if(active_constraint)require(op!=Prim::Alloc&&op!=Prim::Read&&op!=Prim::Write&&op!=Prim::ContextId,
                                    "E_CONSTRAINT_UNSUPPORTED","constraint predicate cannot access mutable resources or context identity");
        if(atomic)require(op!=Prim::Alloc&&op!=Prim::Read&&op!=Prim::Write,
                          "E_ATOMIC","heap operations are not replay safe");
        if(atomic)require(op!=Prim::GroupNew&&op!=Prim::GroupClose&&
                          op!=Prim::GroupCancel&&op!=Prim::Now,
                          "E_ATOMIC","scheduler activation in transaction");
        switch(op){
        case Prim::GroupNew:suspend(f,PauseKind::GroupNew,std::move(args));break;
        case Prim::GroupClose:suspend(f,PauseKind::GroupClose,std::move(args));break;
        case Prim::GroupCancel:suspend(f,PauseKind::GroupCancel,std::move(args));break;
        case Prim::Now:suspend(f,PauseKind::Now,std::move(args));break;
        case Prim::CellRead:suspend(f,PauseKind::CellRead,std::move(args));break;
        case Prim::CellWrite:
            require(atomic,"E_ATOMIC","shared write requires transaction");
            suspend(f,PauseKind::CellWrite,std::move(args));break;
        default:
            if(op==Prim::Write)action(f);
            if(op==Prim::Alloc&&args.size()==1)before_allocation(1,args);
            f.stack.push_back(apply_primitive(op,args,*heap,f.context));break;
        }
        return state==VMState::Paused;
    }
    void local_call(Frame& f,uint32_t target,const std::vector<uint32_t>& ports){
        auto args=edges(ports,pop_values(f,ports.size()));
        auto p=f.program;auto version=f.revision;
        require(target<p->functions.size(),"E_RUNTIME","invalid call target");
        TypeBindings seeds;
        // Direct checked call proof belongs to the actual executed caller
        // site, never to a guessed name or emitter-supplied type dictionary.
        if(f.pc>0&&f.pc<=f.fn().code.size()){
            const auto& site=f.fn().code[f.pc-1];
            if(!site.call_type_seeds.empty()){
                require(site.native&&site.native->op==Op::Call&&site.native->a==int32_t(target)&&
                        site.native->edges==ports&&site.native->path==path,
                        "E_RUNTIME","derived generic call proof site/edge mismatch");
                for(const auto& [name,term]:site.call_type_seeds){
                    if(auto resolved=resolve_type_witness(term,f.inferred))
                        seeds.emplace(name,std::move(*resolved));
                }
            }
        }
        push(std::move(p),target,std::move(args),{},version,std::move(seeds));
    }
    void make_closure(Frame& f,uint32_t target,const std::vector<uint32_t>& ports,
                      const std::vector<int32_t>& refs){
        require(!active_constraint,"E_CONSTRAINT_UNSUPPORTED","constraint predicate cannot allocate a closure");
        require(!atomic,"E_ATOMIC","closure allocation in transaction");
        auto values=pop_values(f,ports.size());
        require(refs.size()==ports.size(),"E_RUNTIME","invalid capture metadata");
        require(target<f.program->functions.size(),"E_RUNTIME","invalid closure target");
        if(closed_float){
            require(f.pc>0&&f.pc<=f.fn().code.size()&&f.program->source.get()==closed_float->program().get()&&f.revision==primary_revision,
                    "E_TARGET_UNSUPPORTED","sealed closure exact checked activation");
            const auto& row=*f.fn().code[f.pc-1].native;
            require(row.op==Op::Closure&&row.a>=0&&uint32_t(row.a)==target&&row.edges==ports&&row.refs==refs&&
                    closed_float->construct_permitted(f.target,uint32_t(f.pc-1),target),
                    "E_TARGET_UNSUPPORTED","closure lacks independently proved site");
        }
        if(managed_gc||owner_managed_gc){
            // Reserve the exact new object count, including unique aliases
            // not yet materialized. No partially allocated closure on cap.
            size_t need_objects=1;std::set<int32_t> aliases;std::set<uint32_t> bound_ports;
            for(size_t j=0;j<refs.size();++j){
                require(bound_ports.insert(ports[j]).second,"E_BIND","duplicate capture port");
                if(refs[j]<0){++need_objects;continue;}
                require(size_t(refs[j])<f.locals.size(),"E_RUNTIME","invalid capture slot");
                const auto& local=f.locals[size_t(refs[j])];
                if(!local.alias){require(bool(local.value),"E_REF","unbound captured local");
                    if(aliases.insert(refs[j]).second)++need_objects;}
            }
            before_allocation(need_objects,values);
        }
        ClosureData closure;closure.program=f.program->source;closure.target=target;
        closure.revision=f.revision;
        for(size_t j=0;j<values.size();++j){
            auto ref=refs[j]>=0?capture(f,refs[j]):heap->allocate("binding",std::move(values[j]));
            require(closure.captures.emplace(ports[j],ref).second,"E_BIND","duplicate capture port");
        }
        f.stack.push_back(Value::ref(heap->allocate_closure(std::move(closure))));
    }
    void invoke(Frame& f,const std::vector<std::string>& keys){
        require(!active_constraint,"E_CONSTRAINT_UNSUPPORTED","constraint predicate cannot dynamically invoke a closure");
        require(!atomic,"E_ATOMIC","closure call in transaction");
        auto values=pop_values(f,keys.size());auto v=pop(f);
        require(v.kind()==K::Ref&&heap->kind(v.as_ref())=="closure","E_TYPE","expected closure");
        auto cl=heap->closure(v.as_ref());
        if(closed_float){
            require(f.pc>0&&f.pc<=f.fn().code.size()&&f.program->source.get()==closed_float->program().get()&&
                    cl.program.get()==closed_float->program().get()&&cl.revision==primary_revision&&f.revision==primary_revision&&
                    f.fn().code[f.pc-1].native->op==Op::Invoke&&f.fn().code[f.pc-1].keys==keys&&
                    closed_float->invoke_permitted(f.target,uint32_t(f.pc-1),cl.target),
                    "E_TARGET_UNSUPPORTED","invocation lacks independently proved closed target/site/program/revision");
        }
        auto p=prepare(cl.program);
        Arguments named;
        for(size_t j=0;j<values.size();++j)
            require(named.emplace(keys[j],std::move(values[j])).second,"E_BIND","duplicate invoke edge");
        DenseArgs args;
        auto& ports=p->functions.at(cl.target).native->ports;
        for(auto& [key,value]:named){
            auto it=std::lower_bound(ports.begin(),ports.end(),key);
            require(it!=ports.end()&&*it==key,"E_BIND","unknown invoke parameter "+key);
            args.emplace(uint32_t(it-ports.begin()),std::move(value));
        }
        push(std::move(p),cl.target,std::move(args),std::move(cl.captures),cl.revision);
    }
    void emit(Frame& f,bool has_target,std::string_view event){
        require(!event.starts_with("@callback/"),"E_CAPABILITY","reserved callback event requires host authority");
        require(!atomic,"E_ATOMIC","emit in transaction");
        auto target=has_target?pop(f):Value::i64(int64_t(f.context));auto value=pop(f);
        suspend(f,PauseKind::Emit,{std::move(value),std::move(target)},-1,std::string(event));
    }
    void wait(Frame& f,int32_t slot,bool has_timeout,std::string_view event){
        require(!atomic,"E_ATOMIC","wait in transaction");
        std::vector<Value> timeout;
        if(has_timeout)timeout.push_back(pop(f));
        suspend(f,PauseKind::Wait,std::move(timeout),slot,std::string(event));
    }
    void spawn(Frame& f,uint32_t target_index,int32_t slot,const std::vector<uint32_t>& ports){
        require(!atomic,"E_ATOMIC","spawn in transaction");
        auto values=pop_values(f,ports.size());auto group=pop(f);
        require(target_index<f.program->functions.size(),"E_RUNTIME","invalid spawn target");
        auto& target=*f.program->functions[target_index].native;
        Arguments named;
        for(size_t j=0;j<values.size();++j)
            require(ports[j]<target.ports.size()&&named.emplace(target.ports[ports[j]],std::move(values[j])).second,
                    "E_BIND","invalid spawned parameter binding");
        suspend(f,PauseKind::Spawn,{std::move(group)},slot,target.id,std::move(named));
    }
    void join(Frame& f,int32_t slot){
        require(!atomic,"E_ATOMIC","join in transaction");
        suspend(f,PauseKind::Join,{pop(f)},slot);
    }
    void atomic_begin(Frame& f){
        require(!atomic,"E_ATOMIC","nested atomic region");
        for(auto& slot:f.locals)if(slot.alias)slot.value=heap->get(*slot.alias);
        auto site=f.program->atomic_begin_sites.find({f.target,uint32_t(f.pc-1)});
        atomic_region=site==f.program->atomic_begin_sites.end()?UINT32_MAX:site->second;
        atomic_begin_step=budget.steps;atomic_context=f.context;
        atomic=true;suspend(f,PauseKind::AtomicBegin);
        pending->atomic_region=atomic_region;pending->atomic_begin_step=atomic_begin_step;
    }
    void atomic_end(Frame& f){
        require(atomic,"E_ATOMIC","unmatched atomic end");
        if(atomic_region!=UINT32_MAX){
            auto site=f.program->atomic_end_sites.find({f.target,uint32_t(f.pc-1)});
            require(f.context==atomic_context&&site!=f.program->atomic_end_sites.end()&&site->second==atomic_region,
                    "E_ATOMIC","atomic end does not match exact stable region activation");
        }
        suspend(f,PauseKind::AtomicEnd);
        pending->atomic_region=atomic_region;pending->atomic_begin_step=atomic_begin_step;
    }
    void foreign_call(Frame& f,uint32_t index,const std::vector<uint32_t>& ports){
        require(!managed_gc&&!owner_managed_gc,"E_TARGET_UNSUPPORTED","managed GC excludes foreign invocation");
        require(!atomic,"E_ATOMIC","external foreign call inside replayable transaction");
        action(f);
        require(index<f.program->imports.size(),"E_RUNTIME","invalid foreign import index");
        const auto& descriptor=f.program->imports[index];const auto& imp=*descriptor.native;
        auto values=pop_values(f,ports.size());
        require(ports.size()==imp.ports.size(),"E_BIND","foreign call must bind all ports");
        Arguments named;TypeBindings types;
        for(size_t j=0;j<values.size();++j){
            require(ports[j]<imp.ports.size(),"E_BIND","invalid foreign parameter index");
            require(matches_type(values[j],descriptor.params[ports[j]],types,*heap),
                    "E_TYPE","foreign argument "+imp.ports[ports[j]]+" type mismatch");
            require(named.emplace(imp.ports[ports[j]],std::move(values[j])).second,
                    "E_BIND","duplicate foreign port");
        }
        suspend(f,PauseKind::ForeignCall,{},-1,imp.id,std::move(named));
    }
#ifndef BIND_NATIVE_ONLY
    void step(){
        require(!frames.empty(),"E_RUNTIME","no active frames");
        auto& f=frames.back();const auto& def=f.fn();
        require(f.pc<def.code.size(),"E_END","definition finished without explicit end");
        auto& x=def.code[f.pc++];const auto& i=*x.native;
        path=i.path;budget.tick(path);
        switch(i.op){
        case Op::Const:case Op::ConstInt:case Op::ConstFloat:construct_constant(f,x);break;
        case Op::FloatUnary:case Op::FloatBinary:case Op::FloatCompare:case Op::CastNumeric:typed_float(f,x);break;
        case Op::IntBinary:case Op::BitBinary:case Op::Shift:case Op::IntCompare:
        case Op::BitUnary:case Op::CastInt:typed_integer(f,x);break;
        case Op::Variant:construct_variant(f,x);break;
        case Op::Match:(void)dispatch_match(f,x);break;
        case Op::Load:f.stack.push_back(load(f,i.a));break;
        case Op::Bind:bind(f,i.a,pop(f));break;
        case Op::Unbind:unbind(f,i.a);break;
        case Op::List:construct_list(f,x);break;
        case Op::Record:construct_record(f,x);break;
        case Op::Prim:(void)checked_primitive(f,x);break;
        case Op::Call:require(i.a>=0,"E_RUNTIME","invalid call target");local_call(f,uint32_t(i.a),i.edges);break;
        case Op::Closure:require(i.a>=0,"E_RUNTIME","invalid closure target");make_closure(f,uint32_t(i.a),i.edges,i.refs);break;
        case Op::Invoke:invoke(f,x.keys);break;
        case Op::Jump:
            require(i.a>=0&&size_t(i.a)<=def.code.size(),"E_RUNTIME","invalid jump");
            f.pc=size_t(i.a);break;
        case Op::JumpFalse:(void)condition_after_tick(f,x);break;
        case Op::End:finish(f,i.a,pop(f));break;
        case Op::Dup:dup(f);break;
        case Op::Pop:(void)pop(f);break;
        case Op::Emit:emit(f,bool(i.a),i.text);break;
        case Op::Wait:wait(f,i.a,bool(i.b),i.text);break;
        case Op::Spawn:require(i.a>=0,"E_RUNTIME","invalid spawn target");spawn(f,uint32_t(i.a),i.b,i.edges);break;
        case Op::Join:join(f,i.a);break;
        case Op::AtomicBegin:atomic_begin(f);break;
        case Op::AtomicEnd:atomic_end(f);break;
        case Op::ForeignCall:require(i.a>=0,"E_RUNTIME","invalid foreign target");foreign_call(f,uint32_t(i.a),i.edges);break;
        default:throw Error("E_UNSUPPORTED","unsupported native instruction");
        }
    }
#endif

};

VM::VM(std::shared_ptr<const Program> program,Limits limits,std::shared_ptr<Heap> heap,
       uint64_t revision,std::function<uint64_t()> ids,NativeResolver native,std::shared_ptr<HostRegistry> hosts)
    :p_(std::make_unique<Impl>(std::move(program),limits,std::move(heap),revision,std::move(ids),
                              std::move(native),std::move(hosts))){}
VM::VM(std::shared_ptr<const ClosedFloatAdmission> proof,Limits limits,uint64_t revision,std::shared_ptr<const ClosedFloatNativePlan> plan)
    :p_(std::make_unique<Impl>(proof->program(),limits,nullptr,revision,std::function<uint64_t()>{},
                              NativeResolver{},nullptr,proof,std::move(plan))){}
VM::~VM()=default;
VM::VM(VM&&) noexcept=default;
VM& VM::operator=(VM&&) noexcept=default;

void VM::start(std::string_view target,const Arguments& args){
    p_->reset();
    try{
        auto i=p_->target(*p_->primary,target);
        p_->push(p_->primary,i,p_->dense(*p_->primary,i,args),{},p_->primary_revision);
    }catch(const Error& e){p_->set_error(e.code,e.what(),e.path);throw *p_->error;}
}
void VM::start_closure(Ref ref,const Arguments& args){
    p_->reset();
    try{
        require(p_->heap->kind(ref)=="closure","E_TYPE","expected closure");
        auto cl=p_->heap->closure(ref);auto prepared=p_->prepare(cl.program);
        p_->push(prepared,cl.target,p_->dense(*prepared,cl.target,args),cl.captures,cl.revision);
    }catch(const Error& e){p_->set_error(e.code,e.what(),e.path);throw *p_->error;}
}
VMState VM::run_slice(uint64_t max_instructions){
    if(p_->state!=VMState::Ready)return p_->state;
    if(!p_->started){p_->set_error("E_RUNTIME","no root activation","$");return p_->state;}
    const uint64_t begin=p_->budget.steps;
    try{
        while(p_->state==VMState::Ready&&p_->budget.steps-begin<max_instructions){
            p_->launch_constraint();
            auto& current=p_->frames.back();
            if(current.native){
                auto keep=current.native;auto entry=keep->entries.at(current.target);
                auto before=p_->budget.steps;
                uint64_t remaining=max_instructions-(before-begin);
                NativeFrame view(*this,remaining);++p_->native_regions;
                try{entry(view);}
                catch(...){
                    p_->max_native_region_ticks=std::max(p_->max_native_region_ticks,p_->budget.steps-before);
                    throw;
                }
                p_->max_native_region_ticks=std::max(p_->max_native_region_ticks,p_->budget.steps-before);
                require(p_->budget.steps>before||p_->state!=VMState::Ready,
                        "E_RUNTIME","compiled region returned without progress");
            }else{
#ifndef BIND_NATIVE_ONLY
                p_->step();
#else
                throw Error("E_UNSUPPORTED","bytecode dispatch absent from native-only runtime");
#endif
            }
        }
    }catch(const Trap& e){p_->set_error(e.code,e.what(),e.path);}
    catch(const Error& e){p_->set_error(e.code,e.what(),p_->path);}
    catch(const std::bad_alloc&){p_->set_error("E_RESOURCE","host allocation failed",p_->path);}
    catch(const std::exception& e){p_->set_error("E_RUNTIME",e.what(),p_->path);}
    return p_->state;
}
VMState VM::state()const noexcept{return p_->state;}
const Pause& VM::pause()const{
    require(p_->state==VMState::Paused&&p_->pending.has_value(),"E_RUNTIME","VM is not paused");
    return *p_->pending;
}
CommitGuardStage VM::commit_guard_stage()const{
    if(p_->commit_guard)return p_->commit_guard->stage;
    if(p_->state!=VMState::Paused||!p_->pending||p_->pending->kind!=PauseKind::AtomicEnd||p_->pending->atomic_region==UINT32_MAX)
        return CommitGuardStage::None;
    const auto& f=p_->frames.back();
    return f.program->commit_constraints.at(p_->pending->atomic_region).empty()?CommitGuardStage::None:CommitGuardStage::Observe;
}
void VM::begin_commit_guard(CommitObservations observations,uint64_t attempt){
    require(commit_guard_stage()==CommitGuardStage::Observe&&attempt>0&&attempt<=uint64_t(INT64_MAX),
            "E_ATOMIC","no pending guarded commit observation request");
    auto& f=p_->frames.back();const auto& indices=f.program->commit_constraints.at(p_->pending->atomic_region);
    std::set<std::string,std::less<>> expected;
    for(size_t index:indices)for(const auto& binding:f.program->source->constraints.at(index).bindings)expected.insert(binding.cell);
    require(expected.size()==observations.size(),"E_ATOMIC","guarded commit observation set mismatch");
    for(const auto& key:expected)require(observations.contains(key)&&observations.at(key).version<=uint64_t(INT64_MAX),
                                        "E_ATOMIC","invalid guarded commit CellID/version");
    CommitGuardAttempt g;g.boundary=*p_->pending;g.observations=std::move(observations);g.stage=CommitGuardStage::Checking;
    g.attempt=attempt;g.target_depth=p_->frames.size();g.first_log=p_->constraint_log.size();g.verdicts.reserve(indices.size());
    p_->commit_guard=std::move(g);p_->pending.reset();p_->state=VMState::Ready;
}
Json VM::commit_guard_evidence()const{
    require(commit_guard_stage()==CommitGuardStage::Passed,"E_ATOMIC","publication evidence requires every current-attempt guard true");
    const auto& g=*p_->commit_guard;const auto& program=*g.boundary.program;
    const auto& site=program.atomic_regions.at(g.boundary.atomic_region);
    Json::Array verdicts,observations;
    for(const auto& verdict:g.verdicts){
        const auto& c=program.constraints.at(verdict.relation);
        require(verdict.passed,"E_RUNTIME","false predicate in successful proposed publication");
        verdicts.emplace_back(Json::Object{{"id",c.id},{"revision",c.revision},{"predicate",program.functions.at(c.predicate).id},
            {"predicate_context",int64_t(verdict.predicate_context)},{"start_steps",int64_t(verdict.start)},
            {"end_steps",int64_t(verdict.end)},{"status","passed"}});
    }
    // Typed Value snapshots are exact internally; the public receipt is a
    // bounded inspection projection, not reimportable authority/storage.
    size_t remaining=64*1024;
    for(const auto& [key,value]:g.observations){
        Json::Object row{{"cell",key},{"base_version",int64_t(value.version)},{"written",value.written}};
        auto before=measure_value(value.before),after=measure_value(value.tentative);
        // The extra per-node bound covers JSON projection overhead.
        bool fits=before.bytes<=remaining&&after.bytes<=remaining-before.bytes&&
            before.nodes+after.nodes<=(remaining-before.bytes-after.bytes)/16;
        if(fits){remaining-=before.bytes+after.bytes+16*(before.nodes+after.nodes);
            row.emplace("before",inspect_value(value.before));row.emplace("tentative",inspect_value(value.tentative));
            row.emplace("values_omitted",false);
        }else row.emplace("values_omitted",true);
        observations.emplace_back(std::move(row));
    }
    return Json::Object{{"atomic",site.id},{"target",program.functions.at(site.owner).id},
        {"context",int64_t(g.boundary.context)},{"program_revision",int64_t(g.boundary.version)},
        {"atomic_begin_step",int64_t(g.boundary.atomic_begin_step)},{"attempt",int64_t(g.attempt)},
        {"predicates",std::move(verdicts)},{"observations",std::move(observations)},
        {"scope","this_atomic_transition_not_global_invariant"},{"value_encoding","bounded_typed_inspection"}};
}
void VM::accept_guarded_commit(){
    require(commit_guard_stage()==CommitGuardStage::Passed,"E_ATOMIC","guarded commit has not passed");
    p_->mark_commit_disposition(CommitDisposition::Committed);p_->commit_guard.reset();p_->pending.reset();
    for(auto& slot:p_->frames.back().locals)if(slot.alias)slot.value.reset();
    p_->atomic=false;p_->atomic_region=UINT32_MAX;p_->atomic_begin_step=0;p_->atomic_context=0;p_->state=VMState::Ready;
}
void VM::reject_guarded_commit(){
    require(commit_guard_stage()==CommitGuardStage::Rejected&&p_->commit_guard->rejected_relation.has_value(),
            "E_ATOMIC","missing rejected commit predicate");
    const auto& c=p_->commit_guard->boundary.program->constraints.at(*p_->commit_guard->rejected_relation);
    auto where=constraint_path(c.id);auto message="constraint "+c.id+"@"+std::to_string(c.revision)+": commit predicate returned false on validated transaction snapshot";
    p_->mark_commit_disposition(CommitDisposition::Rejected);p_->commit_guard.reset();
    p_->set_error("E_CONSTRAINT",std::move(message),std::move(where));
}
void VM::retry_guarded_commit(const Checkpoint& checkpoint){
    auto stage=commit_guard_stage();require(stage==CommitGuardStage::Passed||stage==CommitGuardStage::Rejected,
                                            "E_ATOMIC","retry requires current guarded attempt verdict");
    p_->mark_commit_disposition(CommitDisposition::Conflict);p_->commit_guard.reset();restore(checkpoint);
}
void VM::resume(Value value){
    require(p_->state==VMState::Paused&&p_->pending.has_value(),"E_RUNTIME","VM is not paused");
    try{
        require(p_->pending->kind!=PauseKind::ForeignCall,"E_FFI_DENIED",
                "foreign result requires approved registered host execution");
        require(p_->pending->kind!=PauseKind::AtomicEnd||commit_guard_stage()==CommitGuardStage::None,
                "E_ATOMIC","guarded AtomicEnd requires real transaction publication by scheduler");
        validate_boundary_value(value,*p_->heap);
        auto request=std::move(*p_->pending);p_->pending.reset();
        auto& f=p_->frames.back();
        p_->trace_frame("pause_response",f,UINT32_MAX,p_->path,[&](Json::Object& row){
            row.emplace("pause_kind",pause_name(request.kind));row.emplace("name",request.text);row.emplace("value",trace_value(value));
        });
        switch(request.kind){
        case PauseKind::Emit:case PauseKind::AtomicBegin:break;
        case PauseKind::AtomicEnd:
            for(auto& slot:f.locals)if(slot.alias)slot.value.reset();
            p_->atomic=false;p_->atomic_region=UINT32_MAX;p_->atomic_begin_step=0;p_->atomic_context=0;break;
        case PauseKind::Wait:case PauseKind::Join:case PauseKind::Spawn:
            if(request.slot>=0)p_->bind(f,request.slot,std::move(value));
            break;
        default:f.stack.push_back(std::move(value));break;
        }
        p_->state=VMState::Ready;
    }catch(const Error& e){p_->set_error(e.code,e.what(),p_->path);}
    catch(const std::bad_alloc&){p_->set_error("E_RESOURCE","host allocation failed",p_->path);}
}
void VM::set_action_guard(std::function<void(uint64_t)> guard){p_->guard=std::move(guard);}
void VM::set_trace(std::shared_ptr<RuntimeTrace> trace){

    require(!p_->started,"E_RUNTIME","trace must be attached before root activation");
    require(!trace||(!p_->native&&!p_->hosts),"E_TARGET_UNSUPPORTED","trace profile requires interpreted VM without external host grants");
    if(trace)trace->bind_execution(false);
    p_->trace=std::move(trace);p_->native_trace_plan.reset();
}
void VM::set_verified_native_float(std::shared_ptr<const NativeV5Admission> token){
    require(!p_->started&&p_->native&&!p_->hosts&&!p_->trace&&token&&token->managed_float_plan()&&!token->managed_closed_float_plan()&&
            token->program().get()==p_->primary->source.get(),
            "E_TARGET_UNSUPPORTED","Float native requires one exact verified pure Program before start");
    p_->native_float_plan=std::move(token);
}
void VM::set_verified_native_trace(std::shared_ptr<RuntimeTrace> trace,std::shared_ptr<const NativeV5Admission> token){
    require(!p_->started,"E_RUNTIME","trace must be attached before root activation");
    require(trace&&p_->native&&!p_->hosts&&!p_->native_float_plan&&token&&!token->managed_float_plan()&&token->program().get()==p_->primary->source.get()&&
            token->program()->imports.empty()&&trace->belongs_to(p_->primary->source.get(),p_->primary_revision),
            "E_TARGET_UNSUPPORTED","native trace requires one exact independently verified Program/revision, no host grant");
    trace->bind_execution(true);
    p_->trace=std::move(trace);p_->native_trace_plan=std::move(token);
}
void VM::execute_foreign(){execute_foreign_with({});}
void VM::execute_foreign_with(const ForeignDispatch& dispatch){
    require(p_->state==VMState::Paused&&p_->pending&&p_->pending->kind==PauseKind::ForeignCall,
            "E_FFI_DENIED","no pending foreign capability invocation");
    try{
        require(bool(dispatch)||bool(p_->hosts),"E_FFI_DENIED","foreign capability is not authorized");
        auto& frame=p_->frames.back();
        require(!p_->atomic,"E_ATOMIC","foreign invocation inside transaction");
        p_->action(frame);
        auto request=std::move(*p_->pending);
        // Remove the one-shot pause before entry to C. An error after the C
        // call is terminal; a later resume may not repeat or counterfeit it.
        p_->pending.reset();
        auto it=frame.program->source->by_import.find(request.text);
        require(it!=frame.program->source->by_import.end(),"E_RUNTIME","unknown imported capability");
        const auto& descriptor=frame.program->imports.at(it->second);
        Value value;
        if(dispatch)value=dispatch(*descriptor.native,request.bindings,*p_->heap,request.context,request.version);
        else{
            p_->hosts->require_import(*descriptor.native);
            value=p_->hosts->invoke(*descriptor.native,request.bindings,*p_->heap,request.context,request.version);
        }
        validate_boundary_value(value,*p_->heap);
        TypeBindings types;
        require(matches_type(value,descriptor.returns,types,*p_->heap),"E_TYPE",
                "foreign result does not match imported return type");
        frame.stack.push_back(std::move(value));p_->state=VMState::Ready;
    }catch(const Error& e){p_->set_error(e.code,e.what(),p_->path);}
    catch(const std::bad_alloc&){p_->set_error("E_RESOURCE","host allocation failed",p_->path);}
    catch(const std::exception& e){p_->set_error("E_HOST",e.what(),p_->path);}
}
void VM::cancel(std::string message){
    if(p_->state==VMState::Returned||p_->state==VMState::Failed||p_->state==VMState::Cancelled)return;
    p_->set_error("E_CANCELLED",std::move(message),p_->path,VMState::Cancelled);
}
void VM::fail(std::string code,std::string message){
    if(p_->state==VMState::Returned||p_->state==VMState::Failed||p_->state==VMState::Cancelled)return;
    p_->set_error(std::move(code),std::move(message),p_->path);
}
VM::Checkpoint VM::snapshot()const{
    require(p_->state==VMState::Paused&&p_->pending&&p_->pending->kind==PauseKind::AtomicBegin,
            "E_ATOMIC","checkpoint requires AtomicBegin pause");
    return Checkpoint(std::make_shared<const CheckpointData>(
        CheckpointData{p_.get(),p_->frames,*p_->pending,p_->path}));
}
void VM::restore(const Checkpoint& token){
    auto data=std::static_pointer_cast<const CheckpointData>(token.data_);
    require(data&&data->owner==p_.get(),"E_ATOMIC","foreign transaction checkpoint");
    require(p_->state==VMState::Paused&&p_->pending&&p_->pending->kind==PauseKind::AtomicEnd,
            "E_ATOMIC","retry requires AtomicEnd pause");
    require(!p_->commit_guard,"E_ATOMIC","guarded retry requires scheduler conflict disposition");
    p_->frames=data->frames;p_->pending=data->pause;p_->path=data->path;
    p_->atomic_region=data->pause.atomic_region;p_->atomic_begin_step=data->pause.atomic_begin_step;p_->atomic_context=data->pause.context;
    p_->atomic=true;p_->state=VMState::Paused;
}

namespace{
Value complete(VM& vm){
    auto state=vm.run_slice();
    while(state==VMState::Paused&&vm.pause().kind==PauseKind::ForeignCall){
        vm.execute_foreign();state=vm.run_slice();
    }
    if(state==VMState::Returned)return vm.result();
    if(state==VMState::Paused){vm.fail("E_UNSUPPORTED","activation requires native scheduler");throw *vm.trap();}
    if(vm.trap())throw *vm.trap();
    throw Trap("E_RUNTIME","root activation incomplete","$",vm.steps());
}
}
Value VM::call(std::string_view target,const Arguments& args){start(target,args);return complete(*this);}
namespace {
struct ClosedDataBounds {
    size_t nodes=0,bytes=0;
    void debit(size_t n){require(n<=1048576-bytes,"E_RESOURCE","sealed closed Float value byte bound");bytes+=n;}
    void inspect(const Value& v,size_t depth=0){
        require(depth<=32&&nodes<131072,"E_RESOURCE","sealed closed Float data depth/node bound");
        ++nodes;debit(8);
        switch(v.kind()){
        case ValueKind::Unit:case ValueKind::Bool:case ValueKind::I64:case ValueKind::FixedInt:case ValueKind::Float:
            return;
        case ValueKind::Text:
            require(v.as_text().size()<=65536,"E_RESOURCE","sealed closed Float text bound");debit(v.as_text().size());return;
        case ValueKind::List:{
            const auto& xs=v.as_list();require(xs.size()<=16384,"E_RESOURCE","sealed closed Float list bound");
            for(const auto& x:xs)inspect(x,depth+1);
            return;}
        case ValueKind::Record:{
            const auto& xs=v.as_record();require(xs.size()<=256,"E_RESOURCE","sealed closed Float record field bound");
            for(const auto& [k,x]:xs){require(!k.empty()&&k.size()<=4096,"E_RESOURCE","sealed record key bound");debit(k.size());inspect(x,depth+1);}
            return;}
        default:throw Error("E_TYPE","sealed closed Float external data excludes references/opaque authority");
        }
    }
};
}
Json VM::execute_closed_data(const std::shared_ptr<const ClosedFloatAdmission>& token,const Arguments& args,Limits limits,uint64_t revision,std::shared_ptr<const ClosedFloatNativePlan> native_plan){
    require(token&&revision>0&&revision<=uint64_t(INT64_MAX)&&limits.max_steps>0&&limits.max_steps<=15000000&&limits.max_frames==65536,
            "E_TARGET_UNSUPPORTED","sealed closed Float exact bounded execution only");
    const auto& p=*token->program();const auto& fn=p.functions.at(p.entry);
    require(args.size()==fn.ports.size(),"E_BIND","sealed closed Float exact root data arguments");
    ClosedDataBounds bounds;Json::Object encoded;Heap type_heap(1);TypeBindings types;
    for(size_t k=0;k<fn.ports.size();++k){
        auto it=args.find(fn.ports[k]);require(it!=args.end(),"E_BIND","sealed closed Float missing data port");
        bounds.debit(it->first.size());bounds.inspect(it->second);validate_value(it->second);
        require(matches_type(it->second,decode_type(fn.param_types[k]),types,type_heap),
                "E_TYPE","sealed closed Float exact checked concrete data port type");
        encoded.emplace(it->first,inspect_value(it->second));
    }
    require(identity_dump(Json(std::move(encoded))).size()<=1048576,"E_RESOURCE","sealed closed Float canonical arguments bound");
    VM vm(token,limits,revision,native_plan);
    vm.enable_owned_managed_gc(65536);
    Json::Object result{{"closed_float_plan","sealed_independent_concrete_local_v1"},
                        {"checked_ir_sha256",token->checked_ir_sha256()}};
    try{
        auto value=vm.call(fn.id,args);
        ClosedDataBounds out_bounds;out_bounds.inspect(value);
        auto inspected=inspect_value(value);
        require(identity_dump(inspected).size()<=1048576,"E_RESOURCE","sealed closed Float output canonical byte bound");
        require(matches_type(value,decode_type(fn.returns),types,type_heap),"E_TYPE","sealed closed Float exact checked concrete result");
        result.emplace("ok",true);result.emplace("status","returned");result.emplace("reason",vm.exit_reason());result.emplace("value",std::move(inspected));
    }catch(const Error& e){
        result.emplace("ok",false);result.emplace("status","failed");result.emplace("code",e.code);result.emplace("message",std::string(e.what()));result.emplace("path",e.path);
    }
    result.emplace("steps",int64_t(vm.steps()));result.emplace("peak_frames",int64_t(vm.peak_frames()));
    result.emplace("native_regions",int64_t(vm.native_regions()));result.emplace("managed_gc",vm.managed_gc_report());
    if(native_plan){
        result.emplace("max_native_region_ticks",int64_t(vm.max_native_region_ticks()));
        result.emplace("closed_float_native_plan","sealed_same_independent_concrete_local_native_v1");
        if(result.at("ok").as_bool())require(vm.native_regions()>0,"E_TARGET_UNSUPPORTED","sealed closed Float native result must execute actual regions");
    }
    return result;
}
Json execute_closed_float(const std::shared_ptr<const ClosedFloatAdmission>& token,const Arguments& args,Limits limits,uint64_t revision){
    return VM::execute_closed_data(token,args,limits,revision,{});
}
Json execute_closed_float_native(const std::shared_ptr<const ClosedFloatNativePlan>& plan,const Arguments& args,Limits limits,uint64_t revision){
    require(plan&&plan->code()&&plan->code()->verified_v5&&plan->code()->verified_v5->managed_closed_float_plan()&&revision==1,
            "E_TARGET_UNSUPPORTED","exact detached closed Float native fixed plan/revision required");
    return VM::execute_closed_data(plan->code()->verified_v5->closed_float_proof(),args,limits,revision,plan);
}
Value VM::call_closure(Ref ref,const Arguments& args){start_closure(ref,args);return complete(*this);}
const Value& VM::result()const{require(p_->state==VMState::Returned,"E_RUNTIME","root has no successful result");return p_->returned;}
const Value& VM::raw_value()const{require(p_->state==VMState::Returned,"E_RUNTIME","root has no successful result");return p_->raw;}
const std::string& VM::exit_reason()const{return p_->reason;}
const std::vector<std::string>& VM::exits()const{return p_->exit_ports;}
const std::optional<Trap>& VM::trap()const noexcept{return p_->error;}
uint64_t VM::steps()const noexcept{return p_->budget.steps;}
uint64_t VM::native_regions()const noexcept{return p_->native_regions;}
uint64_t VM::max_native_region_ticks()const noexcept{return p_->max_native_region_ticks;}
size_t VM::peak_frames()const noexcept{return p_->peak;}
Json VM::constraint_receipts()const{
    auto rows=p_->constraint_log;
    for(auto& row:rows)if(row.contains("commit_disposition"))row.at("commit_disposition")=
        Json(disposition_name(CommitDisposition(row.at("commit_disposition").as_int())));
    return Json::Object{{"completed",int64_t(p_->constraint_completed)},
        {"omitted",int64_t(p_->constraint_omitted)},{"rows",std::move(rows)},
        {"active",p_->active_constraint.has_value()||p_->commit_guard.has_value()}};
}
uint64_t VM::root_context()const noexcept{return p_->root_id;}
uint64_t VM::root_revision()const noexcept{return p_->root_version;}
uint64_t VM::current_context()const noexcept{return p_->frames.empty()?p_->root_id:p_->frames.back().context;}
std::vector<uint64_t> VM::active_contexts()const{
    std::vector<uint64_t> out;out.reserve(p_->frames.size());
    for(auto& f:p_->frames)out.push_back(f.context);
    return out;
}
std::optional<uint64_t> VM::context_revision(uint64_t context)const{
    for(auto& f:p_->frames)if(f.context==context)return f.revision;
    return {};
}
Json VM::debug_position()const{
    if(p_->frames.empty())return Json::Object{{"steps",int64_t(p_->budget.steps)},{"active",false}};
    const auto& f=p_->frames.back();Json::Array locals;
    for(size_t i=0;i<f.locals.size();++i)if(f.locals[i].value||f.locals[i].alias)
        locals.emplace_back(f.fn().native->locals[i]);
    Json::Object out{{"active",true},{"context",int64_t(f.context)},{"revision",int64_t(f.revision)},
        {"definition",f.fn().native->id},{"pc",int64_t(f.pc)},{"steps",int64_t(p_->budget.steps)},
        {"locals",std::move(locals)},{"operand_depth",int64_t(f.stack.size())}};
    if(p_->active_constraint){
        const auto& a=*p_->active_constraint;
        out.emplace("constraint",Json::Object{{"id",a.relation().id},{"revision",a.relation().revision},
            {"target_context",int64_t(a.target_context)},{"boundary",boundary_name(a.relation().boundary)}});
    }else if(f.guard_phase!=GuardPhase::Body){
        const auto& c=f.program->source->constraints.at(p_->phase_constraints(f).at(f.next_constraint));
        out.emplace("constraint",Json::Object{{"id",c.id},{"revision",c.revision},
            {"target_context",int64_t(f.context)},{"boundary",f.guard_phase==GuardPhase::Enter?"enter":"return"},{"pending",true}});
    }
    if(p_->commit_guard){const auto& g=*p_->commit_guard;
        out.emplace("guarded_atomic",Json::Object{{"id",g.boundary.program->atomic_regions.at(g.boundary.atomic_region).id},
            {"attempt",int64_t(g.attempt)},{"begin_step",int64_t(g.boundary.atomic_begin_step)},
            {"stage",g.stage==CommitGuardStage::Checking?"checking":g.stage==CommitGuardStage::Passed?"passed-awaiting-CAS":"false-awaiting-validation"}});
    }
    return out;
}
std::vector<Value> VM::roots()const{return roots_limited(std::numeric_limits<size_t>::max());}
void VM::append_managed_roots(GcRoots& out)const{p_->append_roots(out);}
void VM::append_managed_roots(const Checkpoint& token,GcRoots& out)const{
    auto data=std::static_pointer_cast<const CheckpointData>(token.data_);
    require(data&&data->owner==p_.get(),"E_ATOMIC","foreign transaction checkpoint");
    append_frame_roots(data->frames,out);append_pause_roots(data->pause,out);
}
std::vector<Value> VM::roots_limited(size_t cap)const{GcRoots roots(cap);append_managed_roots(roots);return roots.take();}
std::vector<Value> VM::roots(const Checkpoint& token)const{return roots_limited(token,std::numeric_limits<size_t>::max());}
std::vector<Value> VM::roots_limited(const Checkpoint& token,size_t cap)const{GcRoots roots(cap);append_managed_roots(token,roots);return roots.take();}
void VM::enable_owned_managed_gc(size_t max_objects){
    require(!p_->started&&p_->owns_heap&&!p_->heap_exposed&&!p_->managed_gc&&!p_->owner_managed_gc&&
            !p_->hosts&&p_->primary->managed_gc_allowed&&p_->heap->pressure().allocated==0,
            "E_TARGET_UNSUPPORTED","managed GC requires an unexposed exclusively owned empty heap and no foreign capabilities");
    require(max_objects>0&&max_objects<=managed_heap_default_objects,"E_INPUT","invalid managed heap object limit");
    if(p_->heap->pressure().limit!=max_objects)p_->heap=std::make_shared<Heap>(max_objects);
    p_->managed_gc=std::make_unique<ManagedGc>(*p_->heap);
}
void VM::set_owner_managed_gc(std::function<void(size_t,const std::vector<Value>&)> owner,std::function<void()> revoke){
    require(!p_->started&&!p_->owns_heap&&!p_->managed_gc&&!p_->hosts&&owner&&revoke,
            "E_TARGET_UNSUPPORTED","shared managed GC requires actual Scheduler owner");
    p_->owner_managed_gc=std::move(owner);p_->owner_heap_exposure=std::move(revoke);
}
Json VM::managed_gc_report()const{return p_->managed_gc?p_->managed_gc->report(p_->heap_exposed):Json(nullptr);}
void VM::release_result(){p_->raw={};p_->returned={};}
Heap& VM::heap()noexcept{p_->mark_heap_exposed();return *p_->heap;}
const Heap& VM::heap()const noexcept{p_->mark_heap_exposed();return *p_->heap;}
Sweep VM::collect(const std::vector<Value>& extra_roots){
    auto live=roots();live.insert(live.end(),extra_roots.begin(),extra_roots.end());
    return p_->heap->collect(live);
}

static_assert(offsetof(DirectScalarSlice,total)==0);
static_assert(offsetof(DirectScalarSlice,quantum)==8);
static_assert(offsetof(DirectScalarSlice,pc)==16);
static_assert(offsetof(DirectScalarSlice,last_pc)==24);
static_assert(offsetof(DirectScalarSlice,result)==32);
static_assert(offsetof(DirectScalarSlice,locals)==40);
static_assert(offsetof(DirectScalarSlice,stack)==552);
void NativeFrame::interpreted_entry(NativeFrame&){
    throw Error("E_RUNTIME","interpreted marker cannot execute as native code");
}
void NativeFrame::direct_scalar(const DirectScalarSpec& spec){
    auto& p=*vm_->p_;auto& f=p.frames.back();const auto& fn=*f.fn().native;
    require(!p.trace&&f.native&&!f.native->verified_v5,"E_RUNTIME","trace/schema5 requires prepared managed native gates");
    // Exact program pointer is already checked by NativeResolver at
    // activation admission. Require the selected scalar contract and
    // exclude aliases/heap/effects and mutable local types in first scope.
    require(spec.entry&&spec.definition==fn.id&&spec.ports==fn.ports&&fn.effect_mask==0
            &&fn.type_params.empty()&&fn.locals.size()==fn.ports.size()&&fn.exits.size()==1
            &&spec.locals.size()==f.locals.size()&&spec.locals.size()<=64
            &&spec.pc_stacks.size()==fn.code.size()&&spec.reachable.size()==fn.code.size()
            &&f.pc<fn.code.size()&&spec.reachable[f.pc],
            "E_UNSUPPORTED","direct scalar region not compatible with exact checked definition");
    auto pack=[](const Value& v,ValueKind kind)->uint64_t{
        require(v.kind()==kind&&(kind==ValueKind::I64||kind==ValueKind::Bool),
                "E_TYPE","direct scalar packet type mismatch");
        return kind==ValueKind::I64?std::bit_cast<uint64_t>(v.as_i64()):uint64_t(v.as_bool());
    };
    auto unpack=[](uint64_t v,ValueKind kind)->Value{
        require(kind==ValueKind::I64||(kind==ValueKind::Bool&&v<=1),
                "E_RUNTIME","invalid direct scalar result type");
        return kind==ValueKind::I64?Value::i64(std::bit_cast<int64_t>(v)):Value::boolean(v!=0);
    };
    DirectScalarSlice packet;
    packet.total=p.budget.limit-p.budget.steps;packet.quantum=*remaining_;packet.pc=f.pc;
    for(size_t i=0;i<f.locals.size();++i){
        require(!f.locals[i].alias&&f.locals[i].value.has_value(),
                "E_UNSUPPORTED","direct scalar first profile prohibits aliased/unbound local");
        packet.locals[i]=pack(*f.locals[i].value,spec.locals[i]);
    }
    auto begin=f.pc;auto& current=spec.pc_stacks[begin];
    require(current.size()==f.stack.size()&&current.size()<=64,"E_RUNTIME","direct scalar initial stack shape");
    for(size_t i=0;i<current.size();++i)packet.stack[i]=pack(f.stack[i],current[i]);
    auto start_total=packet.total,start_quantum=packet.quantum;
    auto status=spec.entry(&packet);
    require(packet.total<=start_total&&packet.quantum<=start_quantum
            &&start_total-packet.total==start_quantum-packet.quantum
            &&packet.last_pc<fn.code.size(),
            "E_RUNTIME","invalid direct scalar budget/position receipt");
    auto charged=start_total-packet.total;
    p.budget.steps+=charged;*remaining_-=charged;
    p.path=fn.code[packet.last_pc].path;
    if(status==0){
        require(packet.quantum==0&&charged>0&&packet.pc<fn.code.size()&&spec.reachable[packet.pc],
                "E_RUNTIME","invalid direct scalar yield");
        auto& expected=spec.pc_stacks[packet.pc];
        require(expected.size()<=64,"E_RUNTIME","direct scalar resumed stack bound");
        std::vector<Value> stack;stack.reserve(expected.size());
        for(size_t i=0;i<expected.size();++i)stack.push_back(unpack(packet.stack[i],expected[i]));
        f.pc=packet.pc;f.stack=std::move(stack);return;
    }
    if(status==1){
        require(charged>0&&fn.code[packet.last_pc].op==Op::End&&fn.code[packet.last_pc].a==0,
                "E_RUNTIME","invalid direct scalar return receipt");
        p.finish(f,0,unpack(packet.result,spec.returns));return;
    }
    if(status==2){
        require(packet.total==0,"E_RUNTIME","spurious direct scalar budget trap");
        throw Trap("E_BUDGET","bytecode dispatch budget exhausted",p.path,p.budget.steps);
    }
    if(status==3)throw Trap("E_OVERFLOW","signed i64 overflow",p.path,p.budget.steps);
    throw Error("E_RUNTIME","invalid direct scalar native status");
}

size_t NativeFrame::pc()const{return vm_->p_->frames.back().pc;}
bool NativeFrame::tick(size_t next_pc,std::string_view path){
    auto& p=*vm_->p_;
    require(p.state==VMState::Ready&&!p.frames.empty()&&p.frames.back().guard_phase==GuardPhase::Body,
            "E_RUNTIME","native tick outside activation body");
    if(*remaining_==0)return false;
    p.path=std::string(path);p.budget.tick(path);
    p.frames.back().pc=next_pc;--*remaining_;return true;
}
void NativeFrame::jump(size_t pc){vm_->p_->frames.back().pc=pc;}
uint64_t NativeFrame::context()const{return vm_->p_->frames.back().context;}
Heap& NativeFrame::heap(){require(!vm_->p_->closed_float,"E_TARGET_UNSUPPORTED","sealed closed Float cannot expose raw native heap");vm_->p_->mark_heap_exposed();return *vm_->p_->heap;}
Value NativeFrame::pop(){auto& p=*vm_->p_;return p.pop(p.frames.back());}
std::vector<Value> NativeFrame::pop_values(size_t n){auto& p=*vm_->p_;return p.pop_values(p.frames.back(),n);}
void NativeFrame::push(Value v){vm_->p_->frames.back().stack.push_back(std::move(v));}
Value NativeFrame::load(int32_t slot){auto& p=*vm_->p_;return p.load(p.frames.back(),slot);}
void NativeFrame::bind(int32_t slot,Value v){auto& p=*vm_->p_;p.bind(p.frames.back(),slot,std::move(v));}
void NativeFrame::unbind(int32_t slot){auto& p=*vm_->p_;p.unbind(p.frames.back(),slot);}
void NativeFrame::dup(){auto& p=*vm_->p_;p.dup(p.frames.back());}
void NativeFrame::call(uint32_t target,const std::vector<uint32_t>& edges){
    auto& p=*vm_->p_;auto& f=p.frames.back();
    if(f.native&&f.native->verified_v5){
        require(f.pc>0&&f.pc-1<=UINT32_MAX,"E_RUNTIME","native schema5 Call requires exact prepared site");
        const auto& i=*p.managed_site(f,uint32_t(f.pc-1),Op::Call).native;
        require(i.a>=0&&uint32_t(i.a)==target&&i.edges==edges,"E_RUNTIME","native schema5 Call target/binding mismatch");
    }
    p.local_call(f,target,edges);
}
void NativeFrame::closure(uint32_t target,const std::vector<uint32_t>& edges,const std::vector<int32_t>& refs){auto& p=*vm_->p_;require(!p.closed_float,"E_TARGET_UNSUPPORTED","sealed closed Float raw native closure gate denied");p.make_closure(p.frames.back(),target,edges,refs);}
void NativeFrame::invoke(const std::vector<std::string>& ports){auto& p=*vm_->p_;require(!p.closed_float,"E_TARGET_UNSUPPORTED","sealed closed Float raw native invoke gate denied");p.invoke(p.frames.back(),ports);}
void NativeFrame::constant_site(uint32_t pc){
    auto& p=*vm_->p_;auto& f=p.frames.back();
    require(pc<f.fn().code.size(),"E_RUNTIME","constant site out of range");
    const auto op=f.fn().code[pc].native->op;
    if(op==Op::ConstFloat){
        require(f.native&&f.native->verified_v5&&f.native->verified_v5.get()==p.native_float_plan.get(),
                "E_TARGET_UNSUPPORTED","ConstFloat requires exact verified Float plan");
        p.construct_constant(f,p.managed_site(f,pc,Op::ConstFloat));return;
    }
    const auto& site=p.managed_site(f,pc,Op::Const,true);
    if(site.native->op==Op::ConstInt&&f.program->source->source_schema==1)
        require(f.native->verified_v5&&f.native->verified_v5->managed_width_plan(),
                "E_TARGET_UNSUPPORTED","ConstInt requires exact managed width plan");
    p.construct_constant(f,site);
}
void NativeFrame::float_site(uint32_t pc){
    auto& p=*vm_->p_;
    require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native Float requires ready activation");
    auto& f=p.frames.back();
    require(f.guard_phase==GuardPhase::Body&&f.native&&p.native_float_plan&&
            f.native->verified_v5.get()==p.native_float_plan.get()&&
            f.native->program.get()==f.program->source.get(),
            "E_TARGET_UNSUPPORTED","Float gate requires exact verified body");
    require(pc<f.fn().code.size(),"E_RUNTIME","Float site out of range");
    const auto& site=f.fn().code[pc];
    require(site.native&&float_operand_op(site.native->op),"E_RUNTIME","not a checked Float operand site");
    p.typed_float(f,p.managed_site(f,pc,site.native->op));
}
void NativeFrame::integer_site(uint32_t pc){
    auto& p=*vm_->p_;
    require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native integer requires ready activation");
    auto& f=p.frames.back();const auto& source=f.program->source;
    require(f.guard_phase==GuardPhase::Body,"E_RUNTIME","native integer gate outside activation body");
    require(f.native&&f.native->verified_v5&&f.native->verified_v5->managed_width_plan()&&
            f.native->verified_v5->program().get()==source.get()&&f.native->program.get()==source.get(),
            "E_TARGET_UNSUPPORTED","integer gate requires exact managed width plan");
    require(pc<f.fn().code.size(),"E_RUNTIME","integer site out of range");
    const auto& site=f.fn().code[pc];
    require(site.native&&checked_integer_operand_op(site.native->op),"E_RUNTIME","not a checked integer operation site");
    p.typed_integer(f,p.managed_site(f,pc,site.native->op));
}
void NativeFrame::list_site(uint32_t pc){
    auto& p=*vm_->p_;auto& f=p.frames.back();
    p.construct_list(f,p.managed_site(f,pc,Op::List));
}
void NativeFrame::record_site(uint32_t pc){
    auto& p=*vm_->p_;auto& f=p.frames.back();
    p.construct_record(f,p.managed_site(f,pc,Op::Record));
}
void NativeFrame::closure_site(uint32_t pc){
    auto& p=*vm_->p_;auto& f=p.frames.back();
    require(p.closed_float&&p.closed_native_code&&f.native.get()==p.closed_native_code.get(),
            "E_TARGET_UNSUPPORTED","checked native closure site requires exact sealed bank");
    const auto& i=*p.managed_site(f,pc,Op::Closure).native;
    require(i.a>=0,"E_RUNTIME","checked closure target");
    p.make_closure(f,uint32_t(i.a),i.edges,i.refs);
}
void NativeFrame::invoke_site(uint32_t pc){
    auto& p=*vm_->p_;auto& f=p.frames.back();
    const auto& x=p.managed_site(f,pc,Op::Invoke);
    p.invoke(f,x.keys); // May push a frame; do not touch f after this.
}
void NativeFrame::variant_site(uint32_t pc){
    auto& p=*vm_->p_;auto& f=p.frames.back();
    p.construct_variant(f,p.managed_site(f,pc,Op::Variant));
}
uint32_t NativeFrame::match_site(uint32_t pc){
    auto& p=*vm_->p_;auto& f=p.frames.back();
    return p.dispatch_match(f,p.managed_site(f,pc,Op::Match));
}
bool NativeFrame::condition_site(uint32_t pc){
    auto& p=*vm_->p_;require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native branch requires ready activation");
    auto& f=p.frames.back();
    return p.condition_after_tick(f,p.managed_site(f,pc,Op::JumpFalse));
}
bool NativeFrame::primitive_site(uint32_t pc){
    auto& p=*vm_->p_;require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native primitive requires ready activation");
    auto& f=p.frames.back();
    const auto& site=p.managed_site(f,pc,Op::Prim);
    if(f.native->verified_v5&&(site.native->a==int32_t(Prim::CellRead)||site.native->a==int32_t(Prim::CellWrite)))
        require(!f.program->source->atomic_regions.empty(),"E_TARGET_UNSUPPORTED","schema5 state primitive requires verified guarded state Program");
    return p.checked_primitive(f,site);
}
bool NativeFrame::primitive(Prim op,size_t argc){
    auto& p=*vm_->p_;require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native primitive requires ready activation");
    auto& f=p.frames.back();
    // A schema5 emitter cannot forget the actual Attempt mode and call the
    // legacy caller-supplied ordinary primitive gate instead.
    require(f.native&&!f.native->verified_v5,"E_RUNTIME","schema5 requires exact prepared primitive site");
    // Existing legacy SDK route may still call this method; pausing
    // primitives must match the actual site just as the new prepared gate.
    switch(op){
    case Prim::GroupNew:case Prim::GroupClose:case Prim::GroupCancel:
    case Prim::Now:case Prim::CellRead:case Prim::CellWrite:{
        require(p.state==VMState::Ready&&f.pc>0&&f.pc-1<=UINT32_MAX,
                "E_RUNTIME","native pause primitive lacks ready prepared site");
        const auto& i=*p.managed_site(f,uint32_t(f.pc-1),Op::Prim).native;
        require(i.a==int32_t(op)&&i.b>=0&&size_t(i.b)==argc&&i.literal.is_null(),
                "E_RUNTIME","native pause primitive metadata mismatch");
        break;}
    default:break;
    }
    return p.primitive(f,op,argc);
}
void NativeFrame::end(int32_t index){
    auto& p=*vm_->p_;auto& f=p.frames.back();
    if(f.native&&f.native->verified_v5){
        require(f.pc>0&&f.pc-1<=UINT32_MAX,"E_RUNTIME","native schema5 End requires exact prepared site");
        const auto& i=*p.managed_site(f,uint32_t(f.pc-1),Op::End).native;
        require(i.a==index,"E_RUNTIME","native schema5 End exit mismatch");
    }
    // Actual shared return guard publishes only after successful predicate.
    p.finish(f,index,p.pop(f));
}
void NativeFrame::emit(bool target,std::string_view event){
    auto& p=*vm_->p_;require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native Emit requires ready activation");
    auto& f=p.frames.back();require(f.pc>0&&f.pc-1<=UINT32_MAX,"E_RUNTIME","native Emit lacks exact prepared site");
    const auto& i=*p.managed_site(f,uint32_t(f.pc-1),Op::Emit).native;
    require(i.a==int32_t(target)&&i.text==event,"E_RUNTIME","native Emit metadata mismatch");
    p.emit(f,target,event);
}
void NativeFrame::wait(int32_t slot,bool timeout,std::string_view event){
    auto& p=*vm_->p_;require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native Wait requires ready activation");
    auto& f=p.frames.back();require(f.pc>0&&f.pc-1<=UINT32_MAX,"E_RUNTIME","native Wait lacks exact prepared site");
    const auto& i=*p.managed_site(f,uint32_t(f.pc-1),Op::Wait).native;
    require(i.a==slot&&i.b==int32_t(timeout)&&i.text==event,"E_RUNTIME","native Wait metadata mismatch");
    p.wait(f,slot,timeout,event);
}
void NativeFrame::spawn(uint32_t target,int32_t slot,const std::vector<uint32_t>& edges){
    auto& p=*vm_->p_;require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native Spawn requires ready activation");
    auto& f=p.frames.back();require(f.pc>0&&f.pc-1<=UINT32_MAX,"E_RUNTIME","native Spawn lacks exact prepared site");
    const auto& i=*p.managed_site(f,uint32_t(f.pc-1),Op::Spawn).native;
    require(i.a>=0&&uint32_t(i.a)==target&&i.b==slot&&i.edges==edges,"E_RUNTIME","native Spawn metadata mismatch");
    p.spawn(f,target,slot,edges);
}
void NativeFrame::join(int32_t slot){
    auto& p=*vm_->p_;require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native Join requires ready activation");
    auto& f=p.frames.back();require(f.pc>0&&f.pc-1<=UINT32_MAX,"E_RUNTIME","native Join lacks exact prepared site");
    const auto& i=*p.managed_site(f,uint32_t(f.pc-1),Op::Join).native;
    require(i.a==slot,"E_RUNTIME","native Join metadata mismatch");
    p.join(f,slot);
}
void NativeFrame::atomic_begin(){
    auto& p=*vm_->p_;
    require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native AtomicBegin requires ready activation");
    auto& f=p.frames.back();
    require(f.pc>0&&f.pc-1<=UINT32_MAX,"E_RUNTIME","native AtomicBegin lacks exact prepared site");
    const uint32_t pc=uint32_t(f.pc-1);
    const auto& i=*p.managed_site(f,pc,Op::AtomicBegin).native;
    if(f.native->verified_v5){
        auto at=f.program->atomic_begin_sites.find({f.target,pc});
        require(at!=f.program->atomic_begin_sites.end(),"E_ATOMIC","native AtomicBegin has no independently checked stable region");
        const auto& a=f.program->source->atomic_regions.at(at->second);
        require(a.footprint_complete&&!f.program->commit_constraints.at(at->second).empty()&&
                i.a==int32_t(a.end_pc),"E_ATOMIC","native AtomicBegin reciprocal site/guard mismatch");
    }
    p.atomic_begin(f); // real shared VM pause, no transaction object here
}
void NativeFrame::atomic_end(){
    auto& p=*vm_->p_;
    require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native AtomicEnd requires ready activation");
    auto& f=p.frames.back();
    require(f.pc>0&&f.pc-1<=UINT32_MAX,"E_RUNTIME","native AtomicEnd lacks exact prepared site");
    const uint32_t pc=uint32_t(f.pc-1);
    const auto& i=*p.managed_site(f,pc,Op::AtomicEnd).native;
    if(f.native->verified_v5){
        auto at=f.program->atomic_end_sites.find({f.target,pc});
        require(at!=f.program->atomic_end_sites.end(),"E_ATOMIC","native AtomicEnd has no independently checked stable region");
        const auto& a=f.program->source->atomic_regions.at(at->second);
        require(a.footprint_complete&&!f.program->commit_constraints.at(at->second).empty()&&
                i.a==int32_t(a.begin_pc),"E_ATOMIC","native AtomicEnd reciprocal site/guard mismatch");
    }
    // The existing shared VM validates active region/context and pauses.
    // Only friend Scheduler can collect observations and attempt real commit.
    p.atomic_end(f);
}
void NativeFrame::foreign_call(uint32_t index,const std::vector<uint32_t>& edges){
    auto& p=*vm_->p_;require(p.state==VMState::Ready&&!p.frames.empty(),"E_RUNTIME","native ForeignCall requires ready activation");
    auto& f=p.frames.back();require(f.pc>0&&f.pc-1<=UINT32_MAX,"E_RUNTIME","native ForeignCall lacks exact prepared site");
    const auto& i=*p.managed_site(f,uint32_t(f.pc-1),Op::ForeignCall).native;
    require(i.a>=0&&uint32_t(i.a)==index&&i.edges==edges,"E_RUNTIME","native ForeignCall metadata mismatch");
    p.foreign_call(f,index,edges);
}
} // namespace bind
