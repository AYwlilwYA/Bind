#pragma once
// Native AOT helper operations only: no instruction decode, PC, interpreter,
// or program execution loop. Generated C++ functions own direct control flow.
#include "value_ops.hpp"
#include <algorithm>
#include <charconv>
#include <chrono>
#include <iostream>
#include <map>
#include <memory>
#include <optional>
#include <span>
#include <string>
#include <vector>

namespace bind::aot {
using DenseArgs=std::map<uint32_t,Value>;
using Captures=std::map<uint32_t,Ref>;
struct State;
using NativeFunction=Value(*)(State&,DenseArgs,Captures);
using MetadataFactory=std::shared_ptr<const Program>(*)();
using ConstantFactory=std::vector<Value>(*)();

inline void require(bool ok,const char* code,const std::string& message){if(!ok)throw Error(code,message);}

struct Signature {
    std::vector<TypeSpec> params;
    TypeSpec returns;
};
struct State {
    Heap heap;
    ExecutionBudget budget;
    std::shared_ptr<const Program> metadata;
    std::vector<NativeFunction> targets;
    std::vector<Signature> signatures;
    std::vector<Value> constants;
    uint32_t frame_limit,depth=0,peak=0;
    uint64_t next_context=1;
    std::string path="$",reason;
    State(std::shared_ptr<const Program> p,std::vector<NativeFunction> fs,std::vector<Value> pool,uint64_t steps,uint32_t frames)
        :budget(steps),metadata(std::move(p)),targets(std::move(fs)),constants(std::move(pool)),frame_limit(frames){
        require(metadata&&targets.size()==metadata->functions.size()&&metadata->entry<targets.size(),
                "E_IR","invalid native signature table");
        for(auto& f:metadata->functions){
            require(f.code.empty(),"E_IR","native signature metadata unexpectedly contains executable IR");
            Signature sig;for(auto& t:f.param_types)sig.params.push_back(decode_type(t,f.type_params));
            sig.returns=decode_type(f.returns,f.type_params);signatures.push_back(std::move(sig));
        }
    }
    void tick(std::string location){path=std::move(location);budget.tick(path);}
};

struct Slot { std::optional<Value> value;std::optional<Ref> alias; };
struct Frame {
    State& s;
    const Function& def;
    const Signature& signature;
    std::vector<Slot> locals;
    TypeBindings inferred;
    uint64_t context=0;

    Frame(State& s_,size_t fid,DenseArgs args,Captures captures)
        :s(s_),def(s.metadata->functions.at(fid)),signature(s.signatures.at(fid)) {
        require(s.depth<s.frame_limit,"E_DEPTH","activation frame limit exceeded");
        require(args.size()+captures.size()==def.ports.size(),"E_BIND","call must bind all stable parameters exactly once");
        context=s.next_context++;
        require(context>0&&context<=uint64_t(INT64_MAX),"E_RESOURCE","context identity exhausted");
        locals.resize(def.locals.size());
        for(uint32_t i=0;i<def.ports.size();++i){
            auto a=args.find(i);auto c=captures.find(i);
            require((a!=args.end())!=(c!=captures.end()),"E_BIND","missing or duplicate port "+def.ports[i]);
            Value v;
            if(c!=captures.end()){
                require(s.heap.kind(c->second)=="binding","E_HEAP","invalid captured binding");
                locals[i].alias=c->second;v=s.heap.get(c->second);
            }else{v=a->second;locals[i].value=std::move(a->second);}
            require(matches_type(v,signature.params[i],inferred,s.heap),"E_TYPE",
                    "argument "+def.ports[i]+" does not match parameter type");
        }
        ++s.depth;s.peak=std::max(s.peak,s.depth);
    }
    ~Frame(){--s.depth;}
    Frame(const Frame&)=delete;Frame& operator=(const Frame&)=delete;

    Value load(size_t i){
        auto& slot=locals.at(i);if(slot.alias)return s.heap.get(*slot.alias);
        require(bool(slot.value),"E_REF","unbound local "+def.locals.at(i));return *slot.value;
    }
    void bind(size_t i,Value v){auto& slot=locals.at(i);if(slot.alias)s.heap.write(*slot.alias,std::move(v));else slot.value=std::move(v);}
    void unbind(size_t i){locals.at(i)={};}
    Ref capture(size_t i){
        auto& slot=locals.at(i);if(!slot.alias){
            require(bool(slot.value),"E_REF","unbound captured local");
            slot.alias=s.heap.allocate("binding",*slot.value);slot.value.reset();
        }
        return *slot.alias;
    }
    Value finish(int32_t reason,Value v){
        require(matches_type(v,signature.returns,inferred,s.heap),"E_TYPE","end payload does not match return type");
        if(s.depth==1)s.reason=def.exits.at(size_t(reason));
        return wrap_exit(def,reason,std::move(v));
    }
};

inline Value pop(std::vector<Value>& stack,size_t index){
    auto out=std::move(stack.at(index));stack[index]=Value::unit();return out;
}
inline std::vector<Value> take(std::vector<Value>& stack,size_t first,size_t count){
    std::vector<Value> out;out.reserve(count);
    for(size_t i=0;i<count;++i)out.push_back(pop(stack,first+i));
    return out;
}
inline Value list(std::vector<Value> values){auto out=Value::list(std::move(values));validate_value(out);return out;}
inline Value record(const std::vector<std::string>& fields,std::vector<Value> values){
    require(fields.size()==values.size(),"E_RUNTIME","invalid record layout");
    Value::Record result;for(size_t i=0;i<fields.size();++i)
        require(result.emplace(fields[i],std::move(values[i])).second,"E_RUNTIME","duplicate record key");
    auto out=Value::record(std::move(result));validate_value(out);return out;
}
inline DenseArgs permute(std::vector<Value> values,const std::vector<uint32_t>& edges){
    require(values.size()==edges.size(),"E_RUNTIME","invalid lowered call edges");
    DenseArgs out;for(size_t j=0;j<values.size();++j)
        require(out.emplace(edges[j],std::move(values[j])).second,"E_BIND","duplicate call edge");
    return out;
}
inline Value make_closure(Frame& frame,uint32_t target,const std::vector<uint32_t>& edges,
                          const std::vector<int32_t>& refs,std::vector<Value> values){
    require(edges.size()==values.size()&&refs.size()==edges.size(),"E_RUNTIME","invalid native capture metadata");
    ClosureData cl;cl.program=frame.s.metadata;cl.target=target;cl.revision=1;
    for(size_t j=0;j<values.size();++j){
        auto ref=refs[j]>=0?frame.capture(size_t(refs[j])):frame.s.heap.allocate("binding",std::move(values[j]));
        require(cl.captures.emplace(edges[j],ref).second,"E_BIND","duplicate capture port");
    }
    return Value::ref(frame.s.heap.allocate_closure(std::move(cl)));
}
inline Value invoke(State& s,Value closure,const std::vector<std::string>& ports,std::vector<Value> values){
    require(closure.kind()==ValueKind::Ref&&s.heap.kind(closure.as_ref())=="closure","E_TYPE","expected closure");
    auto cl=s.heap.closure(closure.as_ref());
    require(cl.program==s.metadata&&cl.target<s.targets.size(),"E_HEAP","foreign native closure signature table");
    auto& def=cl.program->functions[cl.target];
    require(ports.size()==values.size(),"E_BIND","invoke argument count mismatch");
    DenseArgs args;
    for(size_t j=0;j<values.size();++j){
        auto i=std::lower_bound(def.ports.begin(),def.ports.end(),ports[j]);
        require(i!=def.ports.end()&&*i==ports[j],"E_BIND","unknown invoke parameter "+ports[j]);
        require(args.emplace(uint32_t(i-def.ports.begin()),std::move(values[j])).second,"E_BIND","duplicate invoke edge");
    }
    // A real indirect native function call through a fixed generated table.
    // There is no evaluation of a closure's Program.code (it is always empty).
    return s.targets[cl.target](s,std::move(args),std::move(cl.captures));
}

inline uint64_t parse_budget(std::string_view in){
    uint64_t result=0;auto [ptr,ec]=std::from_chars(in.data(),in.data()+in.size(),result);
    require(ec==std::errc{}&&ptr==in.data()+in.size()&&result>0&&result<=uint64_t(INT64_MAX),"E_BUDGET","invalid positive instruction budget");
    return result;
}

inline int entry(int argc,char** argv,MetadataFactory meta,ConstantFactory constants,std::vector<NativeFunction> targets,uint32_t max_frames){
    using Clock=std::chrono::steady_clock;
    const auto started=Clock::now();
    std::unique_ptr<State> state;
    auto fail=[&](const std::string& code,const std::string& message,const std::string& path){
        auto steps=state?state->budget.steps:0;
        std::cout<<dump(Json::Object{{"ok",false},{"code",code},{"message",message},{"path",path},{"steps",int64_t(steps)}})<<'\n';
        return 1;
    };
    try {
        require(argc<=3,"E_INPUT","usage: artifact '[named parameter JSON]' [budget]");
        auto args=parse(argc>=2?argv[1]:"{}");
        require(args.is_object(),"E_INPUT","arguments must be a JSON object of stable parameter IDs");
        auto budget=argc==3?parse_budget(argv[2]):uint64_t(10'000'000);
        state=std::make_unique<State>(meta(),std::move(targets),constants(),budget,max_frames);
        auto id=state->metadata->entry;auto& fn=state->metadata->functions[id];
        DenseArgs dense;
        for(auto& [port,transport]:args.as_object()){
            auto i=std::lower_bound(fn.ports.begin(),fn.ports.end(),port);
            require(i!=fn.ports.end()&&*i==port,"E_BIND","unknown stable parameter "+port);
            auto value=from_json(transport);validate_value(value);dense.emplace(uint32_t(i-fn.ports.begin()),std::move(value));
        }
        const auto prepared=Clock::now();
        auto result=state->targets[id](*state,std::move(dense),{});
        const auto executed=Clock::now();
        // Separate transport validation from actual program dispatch, as VM CLI.
        state->path="$";
        auto transport=to_json(result);
        auto out=Json::Object{{"ok",true},{"value",std::move(transport)},{"steps",int64_t(state->budget.steps)},
                             {"mode","native_aot"},{"peak_frames",int64_t(state->peak)},
                             {"max_frames",int64_t(max_frames)},{"reason",state->reason},
                             {"timing_ns",Json::Object{{"load_args",int64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(prepared-started).count())},
                                                       {"execute",int64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(executed-prepared).count())}}}};
        std::cout<<dump(out)<<'\n';return 0;
    }catch(const Trap& e){return fail(e.code,e.what(),e.path);}
    catch(const HeapError& e){return fail(e.code,e.what(),state?state->path:"$");}
    catch(const Error& e){return fail(e.code,e.what(),state?state->path:e.path);}
    catch(const std::bad_alloc&){return fail("E_RESOURCE","host allocation failed",state?state->path:"$");}
    catch(const std::exception& e){return fail("E_RUNTIME",e.what(),state?state->path:"$");}
}
} // namespace bind::aot
