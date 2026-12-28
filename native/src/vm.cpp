#include "vm.hpp"
#include "ffi.hpp"
#include <algorithm>
#include <limits>
#include <mutex>
#include <unordered_map>
#include <unordered_set>

namespace bind {
namespace {
using K=ValueKind;
void require(bool ok,const char* code,const std::string& message){
    if(!ok)throw Error(code,message);
}
struct PreparedInstruction {
    const Instruction* native=nullptr;
    Value constant;
    std::vector<std::string> keys;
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
    std::vector<PreparedFunction> functions;
    std::vector<PreparedImport> imports;
    explicit Prepared(std::shared_ptr<const Program> p):source(std::move(p)){
        require(bool(source)&&!source->functions.empty(),"E_SCHEMA","missing checked program");
        require(source->entry<source->functions.size(),"E_SCHEMA","entry index out of bounds");
        functions.reserve(source->functions.size());
        for(auto& f:source->functions){
            require(f.param_types.size()==f.ports.size()&&f.locals.size()>=f.ports.size(),
                    "E_SCHEMA","invalid parameter slots");
            PreparedFunction out;out.native=&f;
            for(auto& t:f.param_types)out.params.push_back(decode_type(t,f.type_params));
            out.returns=decode_type(f.returns,f.type_params);
            out.code.reserve(f.code.size());
            for(auto& i:f.code){
                PreparedInstruction x;x.native=&i;
                if(i.op==Op::Const)x.constant=from_json(i.literal);
                else if(i.op==Op::Record||i.op==Op::Invoke)
                    for(auto& k:i.literal.as_array())x.keys.push_back(k.as_text());
                out.code.push_back(std::move(x));
            }
            functions.push_back(std::move(out));
        }
        imports.reserve(source->imports.size());
        for(auto& imp:source->imports){
            require(imp.ports.size()==imp.param_types.size(),"E_SCHEMA","invalid imported parameter slots");
            PreparedImport i;i.native=&imp;
            for(auto& t:imp.param_types)i.params.push_back(decode_type(t));
            i.returns=decode_type(imp.returns);imports.push_back(std::move(i));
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
struct Frame {
    std::shared_ptr<const Prepared> program;
    std::shared_ptr<const NativeCode> native;
    uint32_t target=0;
    uint64_t revision=1,context=0;
    size_t pc=0;
    std::vector<Slot> locals;
    std::vector<Value> stack;
    TypeBindings inferred;
    const PreparedFunction& fn()const{return program->functions.at(target);}
};
using DenseArgs=std::map<uint32_t,Value>;
using Captures=std::map<uint32_t,Ref>;
struct CheckpointData {
    const void* owner=nullptr;
    std::vector<Frame> frames;
    Pause pause;
    std::string path;
};
void append_frame_roots(const std::vector<Frame>& frames,std::vector<Value>& out){
    for(auto& f:frames){
        for(auto& s:f.locals){
            if(s.value)out.push_back(*s.value);
            if(s.alias)out.push_back(Value::ref(*s.alias));
        }
        out.insert(out.end(),f.stack.begin(),f.stack.end());
    }
}
void append_pause_roots(const Pause& p,std::vector<Value>& out){
    out.insert(out.end(),p.args.begin(),p.args.end());
    for(auto& [_,v]:p.bindings)out.push_back(v);
}
}

struct VM::Impl {
    Limits limits;
    ExecutionBudget budget;
    std::shared_ptr<Heap> heap;
    std::shared_ptr<const Prepared> primary;
    uint64_t primary_revision=1,next_id=1,root_id=0,root_version=1;
    size_t peak=0;
    std::function<uint64_t()> ids;
    NativeResolver native;
    std::shared_ptr<HostRegistry> hosts;
    std::function<void(uint64_t)> guard;
    uint64_t native_regions=0,max_native_region_ticks=0;
    std::vector<Frame> frames;
    VMState state=VMState::Ready;
    std::optional<Pause> pending;
    std::optional<Trap> error;
    Value returned,raw;
    std::string reason,path="$";
    std::vector<std::string> exit_ports;
    bool atomic=false,started=false;

    Impl(std::shared_ptr<const Program> p,Limits l,std::shared_ptr<Heap> h,
         uint64_t revision,std::function<uint64_t()> id,NativeResolver resolver,
         std::shared_ptr<HostRegistry> registry)
        :limits(l),budget(l.max_steps),heap(h?std::move(h):std::make_shared<Heap>()),
         primary_revision(revision),ids(std::move(id)),native(std::move(resolver)),hosts(std::move(registry)){
        require(l.max_frames>0,"E_DEPTH","frame limit must be positive");
        primary=prepare(std::move(p));
    }
    std::shared_ptr<const Prepared> prepare(std::shared_ptr<const Program> p){
        if(primary&&primary->source.get()==p.get())return primary;
        return prepare_shared(std::move(p));
    }
    uint64_t allocate_context(){
        uint64_t id=ids?ids():next_id++;
        require(id>0&&id<=uint64_t(INT64_MAX),"E_RESOURCE","context identity exhausted");
        return id;
    }
    void reset(){
        require(!started||state==VMState::Returned||state==VMState::Failed||state==VMState::Cancelled,
                "E_RUNTIME","cannot replace active VM execution");
        frames.clear();pending.reset();error.reset();returned={};raw={};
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
    void push(std::shared_ptr<const Prepared> p,uint32_t target,
              DenseArgs args,Captures captures,uint64_t revision){
        require(frames.size()<limits.max_frames,"E_DEPTH","activation frame limit exceeded");
        auto& f=p->functions.at(target);
        auto& fn=*f.native;
        require(!fn.requires_atomic||atomic,"E_ATOMIC","definition requires an enclosing transaction");
        require(!atomic||!(fn.effect_mask&(EffectHeap|EffectActivation|EffectClock|EffectAtomic|
                                           EffectForeign|EffectDynamic)),
                "E_ATOMIC","definition is not replay safe inside transaction");
        require(args.size()+captures.size()==fn.ports.size(),"E_BIND",
                "call must bind all stable parameters exactly once");
        Frame frame;frame.program=std::move(p);frame.target=target;
        if(native){
            // Never run an uncompiled revision through the interpreter in a
            // compiled execution. Pin the exact generated module per frame.
            frame.native=native(frame.program->source);
            require(frame.native&&frame.native->program.get()==frame.program->source.get()&&
                    target<frame.native->entries.size()&&frame.native->entries[target],
                    "E_UNSUPPORTED","no compiled continuation for exact pinned definition/revision");
        }
#ifdef BIND_NATIVE_ONLY
        else throw Error("E_UNSUPPORTED","native-only runtime requires compiled continuation");
#endif
        frame.revision=revision;frame.context=allocate_context();
        frame.locals.resize(fn.locals.size());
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
            require(matches_type(v,f.params[i],frame.inferred,*heap),"E_TYPE",
                    "argument "+fn.ports[i]+" does not match parameter type");
        }
        if(frames.empty()){root_id=frame.context;root_version=revision;exit_ports=fn.exits;}
        frames.push_back(std::move(frame));peak=std::max(peak,frames.size());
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
    void set_error(std::string code,std::string message,std::string where,
                   VMState terminal=VMState::Failed){
        error.emplace(std::move(code),std::move(message),std::move(where),budget.steps);
        state=terminal;frames.clear();pending.reset();atomic=false;
    }
    void finish(Frame& f,int32_t index,Value v){
        require(matches_type(v,f.fn().returns,f.inferred,*heap),"E_TYPE",
                "end payload does not match return type");
        const auto& fn=*f.fn().native;
        auto wrapped=wrap_exit(fn,index,v);
        if(frames.size()==1){raw=v;returned=std::move(wrapped);reason=fn.exits.at(size_t(index));
                            frames.pop_back();state=VMState::Returned;return;}
        frames.pop_back();frames.back().stack.push_back(std::move(wrapped));
    }
    void suspend(Frame& f,PauseKind kind,std::vector<Value> args={},
                 int32_t slot=-1,std::string text={},Arguments bindings={}){
        pending=Pause{kind,f.context,f.revision,f.program->source,std::move(text),
                      std::move(bindings),std::move(args),slot};
        state=VMState::Paused;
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
    void action(Frame& f){if(guard)guard(f.context);}
    bool primitive(Frame& f,Prim op,size_t argc){
        auto args=pop_values(f,argc);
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
            f.stack.push_back(apply_primitive(op,args,*heap,f.context));break;
        }
        return state==VMState::Paused;
    }
    void local_call(Frame& f,uint32_t target,const std::vector<uint32_t>& ports){
        auto args=edges(ports,pop_values(f,ports.size()));
        auto p=f.program;auto version=f.revision;
        require(target<p->functions.size(),"E_RUNTIME","invalid call target");
        push(std::move(p),target,std::move(args),{},version);
    }
    void make_closure(Frame& f,uint32_t target,const std::vector<uint32_t>& ports,
                      const std::vector<int32_t>& refs){
        require(!atomic,"E_ATOMIC","closure allocation in transaction");
        auto values=pop_values(f,ports.size());
        require(refs.size()==ports.size(),"E_RUNTIME","invalid capture metadata");
        require(target<f.program->functions.size(),"E_RUNTIME","invalid closure target");
        ClosureData closure;closure.program=f.program->source;closure.target=target;
        closure.revision=f.revision;
        for(size_t j=0;j<values.size();++j){
            auto ref=refs[j]>=0?capture(f,refs[j]):heap->allocate("binding",std::move(values[j]));
            require(closure.captures.emplace(ports[j],ref).second,"E_BIND","duplicate capture port");
        }
        f.stack.push_back(Value::ref(heap->allocate_closure(std::move(closure))));
    }
    void invoke(Frame& f,const std::vector<std::string>& keys){
        require(!atomic,"E_ATOMIC","closure call in transaction");
        auto values=pop_values(f,keys.size());auto v=pop(f);
        require(v.kind()==K::Ref&&heap->kind(v.as_ref())=="closure","E_TYPE","expected closure");
        auto cl=heap->closure(v.as_ref());auto p=prepare(cl.program);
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
        atomic=true;suspend(f,PauseKind::AtomicBegin);
    }
    void atomic_end(Frame& f){
        require(atomic,"E_ATOMIC","unmatched atomic end");
        suspend(f,PauseKind::AtomicEnd);
    }
    void foreign_call(Frame& f,uint32_t index,const std::vector<uint32_t>& ports){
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
        case Op::Const:f.stack.push_back(x.constant);break;
        case Op::Load:f.stack.push_back(load(f,i.a));break;
        case Op::Bind:bind(f,i.a,pop(f));break;
        case Op::Unbind:unbind(f,i.a);break;
        case Op::List:{
            require(i.a>=0,"E_RUNTIME","invalid list arity");
            auto v=Value::list(pop_values(f,size_t(i.a)));validate_value(v);
            f.stack.push_back(std::move(v));break;
        }
        case Op::Record:{
            auto v=pop_values(f,x.keys.size());std::map<std::string,Value> result;
            for(size_t j=0;j<v.size();++j)
                require(result.emplace(x.keys[j],std::move(v[j])).second,"E_RUNTIME","duplicate record key");
            auto value=Value::record(std::move(result));validate_value(value);
            f.stack.push_back(std::move(value));break;
        }
        case Op::Prim:
            require(i.b>=0,"E_RUNTIME","invalid primitive arity");primitive(f,Prim(i.a),size_t(i.b));break;
        case Op::Call:require(i.a>=0,"E_RUNTIME","invalid call target");local_call(f,uint32_t(i.a),i.edges);break;
        case Op::Closure:require(i.a>=0,"E_RUNTIME","invalid closure target");make_closure(f,uint32_t(i.a),i.edges,i.refs);break;
        case Op::Invoke:invoke(f,x.keys);break;
        case Op::Jump:
            require(i.a>=0&&size_t(i.a)<=def.code.size(),"E_RUNTIME","invalid jump");
            f.pc=size_t(i.a);break;
        case Op::JumpFalse:
            if(!truth(pop(f))){
                require(i.a>=0&&size_t(i.a)<=def.code.size(),"E_RUNTIME","invalid jump");
                f.pc=size_t(i.a);
            }break;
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
void VM::resume(Value value){
    require(p_->state==VMState::Paused&&p_->pending.has_value(),"E_RUNTIME","VM is not paused");
    try{
        require(p_->pending->kind!=PauseKind::ForeignCall,"E_FFI_DENIED",
                "foreign result requires approved registered host execution");
        validate_boundary_value(value,*p_->heap);
        auto request=std::move(*p_->pending);p_->pending.reset();
        auto& f=p_->frames.back();
        switch(request.kind){
        case PauseKind::Emit:case PauseKind::AtomicBegin:break;
        case PauseKind::AtomicEnd:
            for(auto& slot:f.locals)if(slot.alias)slot.value.reset();
            p_->atomic=false;break;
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
    p_->frames=data->frames;p_->pending=data->pause;p_->path=data->path;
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
    return Json::Object{{"active",true},{"context",int64_t(f.context)},{"revision",int64_t(f.revision)},
        {"definition",f.fn().native->id},{"pc",int64_t(f.pc)},{"steps",int64_t(p_->budget.steps)},
        {"locals",std::move(locals)},{"operand_depth",int64_t(f.stack.size())}};
}
std::vector<Value> VM::roots()const{
    std::vector<Value> out;append_frame_roots(p_->frames,out);
    if(p_->pending)append_pause_roots(*p_->pending,out);
    if(p_->state==VMState::Returned){out.push_back(p_->raw);out.push_back(p_->returned);}
    return out;
}
std::vector<Value> VM::roots(const Checkpoint& token)const{
    auto data=std::static_pointer_cast<const CheckpointData>(token.data_);
    require(data&&data->owner==p_.get(),"E_ATOMIC","foreign transaction checkpoint");
    std::vector<Value> out;append_frame_roots(data->frames,out);append_pause_roots(data->pause,out);return out;
}
void VM::release_result(){p_->raw={};p_->returned={};}
Heap& VM::heap()noexcept{return *p_->heap;}
const Heap& VM::heap()const noexcept{return *p_->heap;}
Sweep VM::collect(const std::vector<Value>& extra_roots){
    auto live=roots();live.insert(live.end(),extra_roots.begin(),extra_roots.end());
    return p_->heap->collect(live);
}
size_t NativeFrame::pc()const{return vm_->p_->frames.back().pc;}
bool NativeFrame::tick(size_t next_pc,std::string_view path){
    if(*remaining_==0)return false;
    auto& p=*vm_->p_;p.path=std::string(path);p.budget.tick(path);
    p.frames.back().pc=next_pc;--*remaining_;return true;
}
void NativeFrame::jump(size_t pc){vm_->p_->frames.back().pc=pc;}
uint64_t NativeFrame::context()const{return vm_->p_->frames.back().context;}
Heap& NativeFrame::heap(){return *vm_->p_->heap;}
Value NativeFrame::pop(){auto& p=*vm_->p_;return p.pop(p.frames.back());}
std::vector<Value> NativeFrame::pop_values(size_t n){auto& p=*vm_->p_;return p.pop_values(p.frames.back(),n);}
void NativeFrame::push(Value v){vm_->p_->frames.back().stack.push_back(std::move(v));}
Value NativeFrame::load(int32_t slot){auto& p=*vm_->p_;return p.load(p.frames.back(),slot);}
void NativeFrame::bind(int32_t slot,Value v){auto& p=*vm_->p_;p.bind(p.frames.back(),slot,std::move(v));}
void NativeFrame::unbind(int32_t slot){auto& p=*vm_->p_;p.unbind(p.frames.back(),slot);}
void NativeFrame::dup(){auto& p=*vm_->p_;p.dup(p.frames.back());}
void NativeFrame::call(uint32_t target,const std::vector<uint32_t>& edges){auto& p=*vm_->p_;p.local_call(p.frames.back(),target,edges);}
void NativeFrame::closure(uint32_t target,const std::vector<uint32_t>& edges,const std::vector<int32_t>& refs){auto& p=*vm_->p_;p.make_closure(p.frames.back(),target,edges,refs);}
void NativeFrame::invoke(const std::vector<std::string>& ports){auto& p=*vm_->p_;p.invoke(p.frames.back(),ports);}
bool NativeFrame::primitive(Prim op,size_t argc){auto& p=*vm_->p_;return p.primitive(p.frames.back(),op,argc);}
void NativeFrame::end(int32_t index){auto& p=*vm_->p_;auto& f=p.frames.back();p.finish(f,index,p.pop(f));}
void NativeFrame::emit(bool target,std::string_view event){auto& p=*vm_->p_;p.emit(p.frames.back(),target,event);}
void NativeFrame::wait(int32_t slot,bool timeout,std::string_view event){auto& p=*vm_->p_;p.wait(p.frames.back(),slot,timeout,event);}
void NativeFrame::spawn(uint32_t target,int32_t slot,const std::vector<uint32_t>& edges){auto& p=*vm_->p_;p.spawn(p.frames.back(),target,slot,edges);}
void NativeFrame::join(int32_t slot){auto& p=*vm_->p_;p.join(p.frames.back(),slot);}
void NativeFrame::atomic_begin(){auto& p=*vm_->p_;p.atomic_begin(p.frames.back());}
void NativeFrame::atomic_end(){auto& p=*vm_->p_;p.atomic_end(p.frames.back());}
void NativeFrame::foreign_call(uint32_t index,const std::vector<uint32_t>& edges){auto& p=*vm_->p_;p.foreign_call(p.frames.back(),index,edges);}
} // namespace bind
