#pragma once
// Independent opt-in standard-library runtime for Bind-generated resumable native blocks. Contains no operation
// decoder or evaluator; the checked graph is represented only by metadata.
#include "scheduler.hpp"
#include "ffi.hpp"
#include "stdlib_cli_host.hpp"
#include "console_provider.h"
#include <csignal>
#include "event_bridge.hpp"
#include <atomic>
#include <charconv>
#include <chrono>
#include <iostream>
#include <filesystem>
#include <fstream>
#include <set>

#ifndef BIND_CONSOLE_PROVIDER_SHA256
#define BIND_CONSOLE_PROVIDER_SHA256 "unbound"
#endif
#ifndef BIND_C_PROVIDER_SHA256
#define BIND_C_PROVIDER_SHA256 "unbound"
#endif
#ifndef BIND_EVENT_PROVIDER_SHA256
#define BIND_EVENT_PROVIDER_SHA256 "unbound"
#endif
#ifndef BIND_STDLIB_HOST_PROVIDER_SHA256
#define BIND_STDLIB_HOST_PROVIDER_SHA256 "unbound"
#endif
#ifndef BIND_STDLIB_CPP_PROVIDER_SHA256
#define BIND_STDLIB_CPP_PROVIDER_SHA256 "unbound"
#endif

namespace bind::async_aot {
inline void require(bool ok,const char* code,const std::string& message){if(!ok)throw Error(code,message);}
using MetadataFactory=std::shared_ptr<const Program>(*)();
using ConstantFactory=const std::vector<Value>&(*)();
inline std::atomic<uint64_t> entries=0,ticks=0,max_region_steps=0;
struct Region {
    uint64_t count=0;
    Region(){entries.fetch_add(1,std::memory_order_relaxed);}
    void tick() noexcept {++count;}
    ~Region(){
        ticks.fetch_add(count,std::memory_order_relaxed);
        auto previous=max_region_steps.load(std::memory_order_relaxed);
        while(previous<count&&!max_region_steps.compare_exchange_weak(previous,count,std::memory_order_relaxed)){}
    }
};
inline Value list(std::vector<Value> items){auto v=Value::list(std::move(items));validate_value(v);return v;}
inline Value record(const std::vector<std::string>& ids,std::vector<Value> items){
    require(ids.size()==items.size(),"E_IR","incorrect native record layout");
    Value::Record out;
    for(size_t i=0;i<ids.size();++i)require(out.emplace(ids[i],std::move(items[i])).second,"E_IR","duplicate native record key");
    auto v=Value::record(std::move(out));validate_value(v);return v;
}
inline std::string read_args(const std::string& path){
    constexpr size_t max_bytes=64*1024*1024;
    std::error_code ec;require(std::filesystem::is_regular_file(path,ec),"E_IO","argument file must be regular");
    std::ifstream file(path,std::ios::binary);require(bool(file),"E_IO","cannot open argument file");
    std::string out;char buffer[65536];
    while(file){file.read(buffer,sizeof buffer);auto got=size_t(file.gcount());require(got<=max_bytes-out.size(),"E_RESOURCE","argument file exceeds 64 MiB");out.append(buffer,got);}
    require(!file.bad(),"E_IO","cannot read argument file");return out;
}
inline uint64_t number(std::string_view input,bool positive=true){
    uint64_t n=0;auto [end,err]=std::from_chars(input.data(),input.data()+input.size(),n);
    require(err==std::errc{}&&end==input.data()+input.size()&&n<=uint64_t(INT64_MAX)&&(!positive||n>0),"E_INPUT","invalid exact integer option");
    return n;
}
inline int64_t integer_field(const Json& env,std::string_view name,int64_t fallback){
    if(!env.contains(name))return fallback;
    require(env.at(name).is_int(),"E_INPUT","expected integer field "+std::string(name));return env.at(name).as_int();
}
inline void check_fields(const Json& env,const std::set<std::string,std::less<>>& allowed){
    require(env.is_object(),"E_INPUT","event/cancel envelope must be an object");
    for(const auto& [key,_]:env.as_object())require(allowed.contains(key),"E_INPUT","unknown event/cancel field "+key);
}
inline int priority(const Json& env,int64_t fallback){
    auto n=integer_field(env,"priority",fallback);
    require(n>=std::numeric_limits<int>::min()&&n<=std::numeric_limits<int>::max(),"E_INPUT","priority out of range");return static_cast<int>(n);
}
inline int64_t delay(const Json& env){auto n=integer_field(env,"delay",0);require(n>=0,"E_INPUT","negative virtual time");return n;}
inline int entry(int argc,char** argv,MetadataFactory meta,ConstantFactory constants,std::vector<NativeEntry> compiled,uint32_t max_frames){
    using Clock=std::chrono::steady_clock;
    auto started=Clock::now();
    bool console_requested=false;
    for(int i=1;i+1<argc;i+=2)if(std::string_view(argv[i])=="--allow-host"&&std::string_view(argv[i+1])=="console")console_requested=true;
    auto& receipt_stream=console_requested?std::cerr:std::cout;
    auto fail=[&](const std::string& c,const std::string& m,const std::string& path){
        receipt_stream<<dump(Json::Object{{"ok",false},{"mode","native_async_aot"},{"code",c},{"message",m},{"path",path},
            {"steps",int64_t(ticks.load())}})<<'\n';return 1;
    };
    try{
        std::string inputs="{}",cells="{}",posts="[]",cancels="[]",target;
        uint64_t budget=10'000'000,max_turns=10'000'000,quantum=1,revision=1;
        std::optional<int64_t> until;
        bool grant_c=false,grant_callback=false,grant_stdlib_local=false,grant_stdlib_cpp=false,grant_console=false;
        std::optional<std::string> stdlib_input,stdlib_output;
        std::set<std::string> seen;
        for(int i=1;i<argc;++i){
            std::string opt=argv[i];require(i+1<argc&&(opt=="--allow-host"||seen.insert(opt).second),"E_INPUT","missing or duplicate option "+opt);
            std::string value=argv[++i];
            if(opt=="--args"){require(!seen.contains("--args-file"),"E_INPUT","choose one argument source");inputs=value;}
            else if(opt=="--args-file"){require(!seen.contains("--args"),"E_INPUT","choose one argument source");inputs=read_args(value);}
            else if(opt=="--cells")cells=value;
            else if(opt=="--post")posts=value;
            else if(opt=="--cancel")cancels=value;
            else if(opt=="--entry")target=value;
            else if(opt=="--until")until=int64_t(number(value,false));
            else if(opt=="--budget")budget=number(value);
            else if(opt=="--max-turns")max_turns=number(value);
            else if(opt=="--quantum"){quantum=number(value);require(quantum<=65'536,"E_INPUT","quantum exceeds 65536");}
            else if(opt=="--revision")revision=number(value);
            else if(opt=="--allow-host"){
                if(value=="builtin-c"&&!grant_c)grant_c=true;
                else if(value=="stdlib-local"&&!grant_stdlib_local)grant_stdlib_local=true;
                else if(value=="stdlib-cpp"&&!grant_stdlib_cpp)grant_stdlib_cpp=true;
                else if(value=="console"&&!grant_console)grant_console=true;
                else throw Error("E_CAPABILITY","unknown or duplicate host adapter "+value);
            }
            else if(opt=="--stdlib-input")stdlib_input=value;
            else if(opt=="--stdlib-output")stdlib_output=value;
            else if(opt=="--allow-callback"){require(value=="builtin-c.i64","E_INPUT","unknown callback adapter");grant_callback=true;}
            else throw Error("E_INPUT","unknown native artifact option "+opt);
        }
        auto args_json=parse(inputs),cells_json=parse(cells),events=parse(posts),cancel_json=parse(cancels);
        require(args_json.is_object()&&cells_json.is_object()&&events.is_array()&&cancel_json.is_array(),"E_INPUT","invalid args/cells/post/cancel JSON shapes");
        // All host input/cap validation happens before the first activation.
        Arguments args;for(const auto& [id,j]:args_json.as_object())args.emplace(id,from_json(j));
        auto p=meta();
        require(p&&p->entry<p->functions.size()&&compiled.size()==p->functions.size(),"E_IR","missing native continuation metadata");
        for(size_t index=0;index<p->functions.size();++index){
            require(p->functions[index].code.empty()&&compiled[index],"E_IR","native artifact contains bytecode or missing code");
        }
        (void)constants(); // immutable pool load is outside execution timing
        auto code=std::make_shared<const NativeCode>(NativeCode{p,std::move(compiled),{}});
        NativeResolver resolve=[code](const std::shared_ptr<const Program>& requested){
            // Program identity is immutable and exact. A foreign/new revision
            // never silently executes a bytecode fallback.
            if(requested!=code->program)throw Error("E_VERSION","no native continuation for requested immutable program");
            return code;
        };
        require(std::string_view(BIND_C_PROVIDER_SHA256).size()==64&&std::string_view(BIND_EVENT_PROVIDER_SHA256).size()==64&&
                std::string_view(BIND_STDLIB_HOST_PROVIDER_SHA256).size()==64&&std::string_view(BIND_STDLIB_CPP_PROVIDER_SHA256).size()==64&&std::string_view(BIND_CONSOLE_PROVIDER_SHA256).size()==64,
                "E_BUILD","native artifact lacks verified trusted provider object identities");
        auto hosts=make_cli_hosts(grant_c,grant_stdlib_local,grant_stdlib_cpp,stdlib_input,stdlib_output);
        if(grant_console){
            require(console_requested,"E_CAPABILITY","console receipt stream mismatch");
            if(!hosts)hosts=std::make_shared<HostRegistry>();
            hosts->grant(bind_console_v1,{"println_utf8"});
            // Closed stdout pipe returns E_FFI_CALL; do not let SIGPIPE kill
            // the process before a structured stderr diagnostic.
            std::signal(SIGPIPE,SIG_IGN);
        }
        sched::Scheduler scheduler(p,Limits{budget,max_frames},{},revision,resolve,quantum,hosts);
        if(grant_callback)grant_builtin_callback(scheduler);
        for(const auto& [key,j]:cells_json.as_object())scheduler.cells().create(key,from_json(j));
        auto context=scheduler.submit(target,args);
        for(const auto& env:events.as_array()){
            check_fields(env,{"event","value","delay","priority","allow_expired"});
            require(env.contains("event")&&env.at("event").is_text()&&env.contains("value"),"E_INPUT","missing event name/value");
            bool allow=false;if(env.contains("allow_expired")){
                require(env.at("allow_expired").is_bool(),"E_INPUT","allow_expired must be bool");allow=env.at("allow_expired").as_bool();
            }
            scheduler.post(context,env.at("event").as_text(),from_json(env.at("value")),delay(env),priority(env,5),allow);
        }
        for(const auto& env:cancel_json.as_array()){
            check_fields(env,{"delay","priority"});scheduler.cancel_at(context,delay(env),priority(env,0));
        }
        auto prepared=Clock::now();auto execution=scheduler.run(until,max_turns);auto executed=Clock::now();
        auto outcome=scheduler.result(context);auto returned=outcome.contains("status")&&outcome.at("status").as_text()=="returned";
        std::string error_code="E_INCOMPLETE";
        if(!returned&&outcome.contains("error")&&outcome.at("error").is_object()&&outcome.at("error").contains("code"))error_code=outcome.at("error").at("code").as_text();
        // The outcome's raw value and the outer value are both public API
        // fields (they can differ for multi-exit functions). Retain neither
        // duplicate tree in memory: serialize one field, release that tree,
        // then serialize the next. Do not write stdout until the entire valid
        // receipt is constructed, including portable-value validation.
        // This prevents a large initializer-list map copy multiplying each
        // 100k-worker result while preserving the exact previous envelope.
        std::string receipt="{";
        auto field=[&](std::string_view key,const Json& value){
            if(receipt.size()>1)receipt.push_back(',');
            receipt+=dump(Json(std::string(key)));receipt.push_back(':');receipt+=dump(value);
        };
        field("ok",returned);field("mode","native_async_aot");field("context",int64_t(context));
        field("outcome",outcome);outcome=Json{};
        field("execution",execution);
        field("events",scheduler.events());field("late_events",scheduler.late_events());field("commits",scheduler.commit_receipts());
        Json::Object final_cells;for(const auto& [key,_]:cells_json.as_object())final_cells.emplace(key,inspect_value(scheduler.cells().read(key)));
        field("cells",Json(std::move(final_cells)));field("quantum",int64_t(quantum));field("revision",int64_t(revision));
        field("provider",Json::Object{{"package","BindC"},{"version","1"},{"abi","bind-c-v1"},{"object_sha256",BIND_C_PROVIDER_SHA256},{"granted",grant_c}});
        field("callback_provider",Json::Object{{"package","BindEvent"},{"version","1"},{"abi","bind-c-v1"},{"object_sha256",BIND_EVENT_PROVIDER_SHA256},{"granted",grant_callback}});
        field("stdlib_host_provider",Json::Object{{"package","Bind.StdHost"},{"version","1"},{"abi","bind-c-v1"},{"object_sha256",BIND_STDLIB_HOST_PROVIDER_SHA256},{"granted",grant_stdlib_local}});
        field("stdlib_cpp_provider",Json::Object{{"package","BindCpp"},{"version","1"},{"abi","bind-c-v1"},{"object_sha256",BIND_STDLIB_CPP_PROVIDER_SHA256},{"granted",grant_stdlib_cpp}});
        field("console_provider",Json::Object{{"package","Bind.Console"},{"version","1"},{"abi","bind-c-v1"},{"object_sha256",BIND_CONSOLE_PROVIDER_SHA256},{"granted",grant_console}});
        auto callback=scheduler.callback_stats();if(grant_callback||callback.contains("last_failure"))field("callback",callback);
        field("compiled_evidence",Json::Object{{"entries",int64_t(entries.load())},{"ticks",int64_t(ticks.load())},{"max_region_steps",int64_t(max_region_steps.load())}});
        field("timing_ns",Json::Object{{"load_args",int64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(prepared-started).count())},
                                     {"execute",int64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(executed-prepared).count())}});
        if(returned)field("value",to_json(scheduler.value(context)));else field("code",error_code);
        receipt.push_back('}');receipt.push_back('\n');
        receipt_stream.write(receipt.data(),static_cast<std::streamsize>(receipt.size()));receipt_stream.flush();
        return returned&&bool(receipt_stream)?0:1;
    }catch(const Error& e){return fail(e.code,e.what(),e.path);}
    catch(const std::bad_alloc&){return fail("E_RESOURCE","host allocation failed","$");}
    catch(const std::exception& e){return fail("E_RUNTIME",e.what(),"$");}
}
} // namespace bind::async_aot
