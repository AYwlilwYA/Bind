#include "loopback_cli_host.hpp"
#include "loopback_server_cli.hpp"
#include "loopback_sequence_cli.hpp"
#include "sqlite_session_cli.hpp"
#include "sqlite_snapshot_session_cli.hpp"
#include "atomic_output.hpp"
// Public unified core driver. Deliberately uses the existing checked Lower,
// independent transport loader, Value/VM and Scheduler. No evaluator here.
#include "ir.hpp"
#include "selfhost_ir.hpp"
#include "semantic_int.hpp"
#include "vm.hpp"
#include "managed_gc.hpp"
#include "scheduler.hpp"
#include "stdlib_cli_host.hpp"
#include "sqlite_cli_host.hpp"
#include "digest.hpp"
#include "canonical_identity.hpp"
#include "runtime_trace.hpp"
#include "region_gate.hpp"
#include <algorithm>
#include <charconv>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <memory>
#include <optional>
#include <set>
#include <string>
#include <vector>

using bind::Json;using Obj=Json::Object;using Arr=Json::Array;
namespace fs=std::filesystem;
namespace {
[[noreturn]] void fail(const std::string& code,const std::string& message,const std::string& path="$"){throw bind::Error(code,message,path);}
void need(bool ok,const std::string& code,const std::string& message,const std::string& path="$"){if(!ok)fail(code,message,path);}
std::string read_text(const fs::path& path){
    constexpr size_t max=64*1024*1024;
    std::error_code ec;need(fs::is_regular_file(path,ec),"E_IO","input must be a regular file: "+path.string());
    std::ifstream f(path,std::ios::binary);need(bool(f),"E_IO","cannot open input: "+path.string());
    std::string data;char buf[65536];while(f){f.read(buf,sizeof(buf));auto n=size_t(f.gcount());need(n<=max-data.size(),"E_RESOURCE","input exceeds 64 MiB");data.append(buf,n);}
    need(!f.bad(),"E_IO","cannot read input: "+path.string());return data;
}
uint64_t number(const std::string& s,bool zero,const std::string& opt){
    uint64_t n=0;const auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),n);
    need(ec==std::errc{}&&end==s.data()+s.size()&&(zero||n>0)&&n<=uint64_t(INT64_MAX),"E_INPUT",opt+" requires "+(zero?"nonnegative":"positive")+" exact i64 integer");return n;
}
int64_t count(uint64_t v){need(v<=uint64_t(INT64_MAX),"E_RESOURCE","execution count outside transport range");return int64_t(v);}
bool sha(const std::string& s){return s.size()==64&&std::all_of(s.begin(),s.end(),[](char c){return (c>='0'&&c<='9')||(c>='a'&&c<='f');});}
bool report_java=false;
bool report_output=false,published_output=false;
bool report_sqlite_resource=false;
bool report_readonly_input=false;
bool report_counter_resource=false;
bool report_loopback=false;
unsigned loop_port=0,loop_timeout=0,loop_cap=0;
bool report_server=false;
unsigned server_port=0,server_timeout=0,server_req=0,server_res=0;
bool report_sequence=false;
unsigned sequence_port=0,sequence_timeout=0,sequence_req=0,sequence_res=0,sequence_max=0;
bool report_session=false;
bool report_snapshot_session=false;
void emit(Obj j){
    if(report_snapshot_session){
        bind_snapshot_session_shutdown();
        j["sqlite_snapshot_session"]=Obj{{"scope","one host-owned original sealed SQLite snapshot working connection"},{"verified_sealed_image",bool(bind_db_image_verified())},{"opened",count(bind_db_open_total())},{"released",count(bind_db_release_total())},{"live",count(bind_db_live_connections())},{"close_failures",count(bind_db_close_failures())},{"exec_calls",count(bind_snapshot_session_stats(0))},{"query_calls",count(bind_snapshot_session_stats(1))},{"exec_success",count(bind_snapshot_session_stats(2))},{"exec_sql_error",count(bind_snapshot_session_stats(3))},{"query_success",count(bind_snapshot_session_stats(4))},{"query_sql_error",count(bind_snapshot_session_stats(5))},{"publish_calls",count(bind_snapshot_session_stats(7))},{"publish_status",count(bind_snapshot_session_stats(8))},{"published_size",count(bind_snapshot_session_stats(9))},{"input_bytes",count(bind_db_snapshot_stats(0))},{"linked",bool(bind_db_snapshot_stats(1))},{"durable",bool(bind_db_snapshot_stats(2))},{"published_bytes",count(bind_db_snapshot_stats(3))},{"graph_connection",false},{"graph_path",false},{"per_statement_transaction",true},{"external_effects_transactional",false}};
    }
    if(report_session){
        bind_sqlite_session_shutdown(); // host-owned connection cleanup before actual receipt
        j["sqlite_memory_session"]=Obj{{"scope","one host-owned existing sealed SQLite memory connection"},{"verified_sealed_image",bool(bind_db_image_verified())},{"opened",count(bind_db_open_total())},{"released",count(bind_db_release_total())},{"live",count(bind_db_live_connections())},{"close_failures",count(bind_db_close_failures())},{"exec_calls",count(bind_sqlite_session_stats(0))},{"query_calls",count(bind_sqlite_session_stats(1))},{"exec_success",count(bind_sqlite_session_stats(2))},{"exec_sql_error",count(bind_sqlite_session_stats(3))},{"query_success",count(bind_sqlite_session_stats(4))},{"query_sql_error",count(bind_sqlite_session_stats(5))},{"last_sqlite_code",count(bind_sqlite_session_stats(6))},{"graph_connection",false},{"graph_path",false},{"per_statement_transaction",true},{"cross_request_transaction",false},{"external_effects_transactional",false}};
    }
    if(report_sequence){
        bind_sequence_shutdown(); // close the host-owned listener and all pending connections
        Arr events;
        for(unsigned ordinal=1;ordinal<=bind_sequence_stats(4);++ordinal)
            events.emplace_back(Obj{{"request_ordinal",int64_t(ordinal)},{"request_bytes_received",count(bind_sequence_event(ordinal,0))},{"response_bytes_sent",count(bind_sequence_event(ordinal,1))},{"framed",bool(bind_sequence_event(ordinal,2))},{"replied",bool(bind_sequence_event(ordinal,3))},{"closed",bool(bind_sequence_event(ordinal,4))},{"outcome",bind_sequence_event_status(ordinal)}});
        j["loopback_sequential"]=Obj{{"address","127.0.0.1"},{"authorized_port",int64_t(sequence_port)},{"total_timeout_ms",int64_t(sequence_timeout)},{"max_request_bytes",int64_t(sequence_req)},{"max_response_bytes",int64_t(sequence_res)},{"max_requests",int64_t(sequence_max)},{"receives",count(bind_sequence_stats(0))},{"replies",count(bind_sequence_stats(1))},{"listeners_opened",count(bind_sequence_stats(2))},{"listeners_closed",count(bind_sequence_stats(3))},{"connections_opened",count(bind_sequence_stats(4))},{"connections_closed",count(bind_sequence_stats(5))},{"request_bytes_received",count(bind_sequence_stats(6))},{"response_bytes_sent",count(bind_sequence_stats(7))},{"live_sockets",count(bind_sequence_stats(8))},{"completed",count(bind_sequence_stats(9))},{"receive_attempts",count(bind_sequence_stats(10))},{"reply_attempts",count(bind_sequence_stats(11))},{"events",std::move(events)},{"transport_status",bind_sequence_status()},{"graph_endpoint",false},{"external_effects_transactional",false},{"concurrent_handlers",false}};
    }
    if(report_server){
        bind_server_shutdown(); // final close even if graph returned or trapped before reply
        j["loopback_server"]=Obj{{"address","127.0.0.1"},{"authorized_port",int64_t(server_port)},{"total_timeout_ms",int64_t(server_timeout)},{"max_request_bytes",int64_t(server_req)},{"max_response_bytes",int64_t(server_res)},{"receives",count(bind_server_stats(0))},{"replies",count(bind_server_stats(1))},{"listeners_opened",count(bind_server_stats(2))},{"listeners_closed",count(bind_server_stats(3))},{"connections_opened",count(bind_server_stats(4))},{"connections_closed",count(bind_server_stats(5))},{"request_bytes_received",count(bind_server_stats(6))},{"response_bytes_sent",count(bind_server_stats(7))},{"live_sockets",count(bind_server_stats(8))},{"transport_status",bind_server_status()},{"graph_endpoint",false},{"external_effects_transactional",false}};
    }
    if(report_loopback)j["loopback_transport"]=Obj{{"address","127.0.0.1"},{"authorized_port",int64_t(loop_port)},{"total_timeout_ms",int64_t(loop_timeout)},{"max_response_bytes",int64_t(loop_cap)},{"calls",count(bind_loopback_stats(0))},{"sockets_opened",count(bind_loopback_stats(1))},{"sockets_closed",count(bind_loopback_stats(2))},{"live_sockets",count(bind_loopback_stats(3))},{"request_bytes_sent",count(bind_loopback_stats(4))},{"response_bytes_received",count(bind_loopback_stats(5))},{"transport_status",bind_loopback_status()},{"graph_endpoint",false},{"external_effects_transactional",false}};
    if(report_output)j["atomic_output"]=Obj{{"write_calls",count(bind_std_output_stats(0))},{"staged_bytes",count(bind_std_output_stats(1))},{"read_calls",count(bind_std_input_stats(0))},{"read_bytes",count(bind_std_input_stats(1))},{"published",published_output},{"graph_path",false}};
    if(report_readonly_input)j["readonly_input"]=Obj{{"read_calls",count(bind_std_input_stats(0))},{"read_bytes",count(bind_std_input_stats(1))},{"graph_path",false},{"output_capability",false}};

    const bool resource_regions_executed=j.contains("native_regions")&&j.at("native_regions").is_int()&&j.at("native_regions").as_int()>0;
    if(report_sqlite_resource)j["sqlite_bridge"]=Obj{
        {"scope","trusted sealed SQLite 3.46.1 memory-only C provider; separate external effect"},
        {"library_sha256","317d80bf5d592f98a71e14d2330591d6a339f631f37c5977835af748a1f26715"},
        {"verified_sealed_image",bool(bind_db_image_verified())},{"opened",count(bind_db_open_total())},
        {"released",count(bind_db_release_total())},{"live",count(bind_db_live_connections())},
        {"close_failures",count(bind_db_close_failures())},{"native_execution",resource_regions_executed}};
    if(report_counter_resource)j["native_resource_bridge"]=Obj{
        {"package","BindC"},{"version","1"},{"live_counters",count(bind_builtin_c_live_counters())},{"native_execution",resource_regions_executed}};
    if(report_java)j["java_bridge"]=Obj{{"transport","fixed_compiled_JVM_subprocess_not_JNI"},{"worker_sha256",bind_java_worker_sha256()},
        {"jdk_modules_sha256",bind_java_modules_sha256()},{"spawned",int64_t(bind_java_spawn_count())},{"live",int64_t(bind_java_live_count())},
        {"timeouts",int64_t(bind_java_timeout_count())},{"killed",int64_t(bind_java_kill_count())}};
    std::cout<<bind::dump(Json(std::move(j)))<<'\n';
}
[[maybe_unused]] void usage(){
    std::cout<<"Bind core: checked source/IR and shared interpreted execution\n"
             <<"  bind-core check SOURCE.json [--entry DefID] [--expect-source-sha SHA]\n"
             <<"  bind-core run SOURCE.json [--entry DefID] [--args JSON | --args-file FILE]\n"
             <<"      [--budget N] [--heap-objects N] [--max-frames N] [--revision N] [--scheduler] [--quantum N]\n"
             <<"      [--cells JSON] [--post JSON] [--cancel JSON] [--until MS] [--max-turns N]\n"
             <<"      [--trace-limit N] (verified schema5 actual flow, no host grants, bounded 1..16384 events)\n"
             <<"  bind-core check-ir CHECKED-IR.json [--entry DefID] [--expect-ir-sha SHA]\n"
             <<"  bind-core run-ir CHECKED-IR.json [same run options]\n"
             <<"  bind-core translate SOURCE.json [--expect-source-sha SHA]\n"
             <<"  [--mode interpreted] (direct or mixed requires a separately verified native plan;\n"
             <<"      this public driver has no generic native plan admission and rejects it)\n"
             <<"  Narrow typed parameter: {\"type\":{\"kind\":\"int\",\"bits\":32,\"signed\":true},\"bits_hex\":\"00000001\"}\n"
             <<"  Host effects default denied; explicit --allow-host builtin-c|stdlib-cpp|stdlib-local or compiled trusted generated profile (repeatable).\n"
             <<"  [--stdlib-input FILE] [--stdlib-output NEWFILE] require stdlib-local. No host grants during trace.\n"
             <<"  [--identity-profile bind-canonical-json-v1|bind-legacy-cpp-json-v0] (default public v1; explicit legacy direct pins only).\n"
             <<"  Source/IR paths are read-only.\n";
}
struct Options{
    bind::IdentityProfile identity_profile=bind::IdentityProfile::PublicV1;
    std::string cmd,path,entry,mode="interpreted",args="{}",cells="{}",posts="[]",cancels="[]",expected_source,expected_ir;
    uint64_t budget=10'000'000,max_frames=65'536,revision=1,quantum=1,max_turns=10'000'000,trace_limit=0;
    std::optional<int64_t> until;
    std::optional<size_t> heap_objects; // trusted runner resource policy, not source
    std::set<std::string> grants;
    std::optional<std::string> stdlib_input,stdlib_output,sqlite_input,sqlite_output;
    std::optional<uint64_t> loopback_port,loopback_timeout,loopback_max;
    std::optional<uint64_t> listen_port,listen_timeout,listen_req,listen_res;
    std::optional<uint64_t> listen_count;
    bool scheduler=false;
    bool ir=false,run=false,translate=false;
};
Options options(int argc,char** argv){
    need(argc>=3,"E_INPUT","command and input file required");
    Options o;o.cmd=argv[1];o.path=argv[2];o.ir=o.cmd=="check-ir"||o.cmd=="run-ir";
    o.run=o.cmd=="run"||o.cmd=="run-ir";o.translate=o.cmd=="translate";
    need(o.run||o.translate||o.cmd=="check"||o.cmd=="check-ir","E_INPUT","unknown command");
    std::set<std::string> seen;bool have_args=false;
    for(int k=3;k<argc;++k){
        std::string opt=argv[k];need(opt=="--allow-host"||seen.insert(opt).second,"E_INPUT","duplicate option: "+opt);
        if(opt=="--scheduler"){need(o.run,"E_INPUT","--scheduler requires run");o.scheduler=true;continue;}
        need(k+1<argc,"E_INPUT","missing option value: "+opt);std::string v=argv[++k];
        if(opt=="--entry"){need(!o.translate&&!v.empty(),"E_INPUT","invalid entry option");o.entry=v;}
        else if(opt=="--mode"){o.mode=v;}
        else if(opt=="--expect-source-sha"){need(!o.ir&&sha(v),"E_INPUT","source SHA requires source input and lowercase SHA256");o.expected_source=v;}
        else if(opt=="--expect-ir-sha"){need(sha(v),"E_INPUT","invalid checked IR SHA256");o.expected_ir=v;}
        else if(opt=="--identity-profile"){
            if(v==bind::identity_profile_name(bind::IdentityProfile::PublicV1))
                o.identity_profile=bind::IdentityProfile::PublicV1;
            else if(v==bind::identity_profile_name(bind::IdentityProfile::LegacyCppV0))
                o.identity_profile=bind::IdentityProfile::LegacyCppV0;
            else fail("E_INPUT","unknown identity profile: "+v);
        }
        else if(opt=="--revision"){o.revision=number(v,false,opt);}
        else{
            need(o.run,"E_INPUT","run-only or unknown option: "+opt);
            if(opt=="--args"||opt=="--args-file"){need(!have_args,"E_INPUT","use only one argument input");have_args=true;o.args=opt=="--args"?v:read_text(v);}
            else if(opt=="--budget")o.budget=number(v,false,opt);
            else if(opt=="--heap-objects"){auto n=number(v,false,opt);need(n<=bind::managed_heap_default_objects,"E_INPUT","managed heap object limit exceeds bound");o.heap_objects=size_t(n);}
            else if(opt=="--max-frames"){o.max_frames=number(v,false,opt);need(o.max_frames<=65536,"E_INPUT","max-frames exceeds 65536");}
            else if(opt=="--quantum"){o.quantum=number(v,false,opt);need(o.quantum<=65536,"E_INPUT","quantum exceeds 65536");o.scheduler=true;}
            else if(opt=="--cells"){o.cells=v;o.scheduler=true;}
            else if(opt=="--post"){o.posts=v;o.scheduler=true;}
            else if(opt=="--cancel"){o.cancels=v;o.scheduler=true;}
            else if(opt=="--until"){o.until=count(number(v,true,opt));o.scheduler=true;}
            else if(opt=="--max-turns"){o.max_turns=number(v,false,opt);o.scheduler=true;}
            else if(opt=="--trace-limit"){o.trace_limit=number(v,false,opt);need(o.trace_limit<=16384,"E_INPUT","trace-limit exceeds 16384");}
            else if(opt=="--allow-host"){
                need(v=="sqlite-snapshot-session"||v=="sqlite-memory-session"||v=="stdlib-http-loopback-sequential"||v=="stdlib-http-loopback-server"||v=="stdlib-http-loopback"||v=="builtin-c"||v=="stdlib-local"||v=="stdlib-readonly"||v=="stdlib-writeonly"||v=="stdlib-stream"||v=="stdlib-cpp"||v=="sqlite-memory"||bind::generated_profile(v)||bind::java_generated_profile(v),"E_FFI_DENIED","unknown host capability profile: "+v);
                need(o.grants.insert(v).second,"E_INPUT","duplicate host capability profile: "+v);
            }else if(opt=="--loopback-port")o.loopback_port=number(v,false,opt);
            else if(opt=="--loopback-timeout-ms")o.loopback_timeout=number(v,false,opt);
            else if(opt=="--loopback-max-response")o.loopback_max=number(v,false,opt);
            else if(opt=="--listen-port")o.listen_port=number(v,false,opt);
            else if(opt=="--listen-timeout-ms")o.listen_timeout=number(v,false,opt);
            else if(opt=="--listen-max-request")o.listen_req=number(v,false,opt);
            else if(opt=="--listen-max-requests")o.listen_count=number(v,false,opt);
            else if(opt=="--listen-max-response")o.listen_res=number(v,false,opt);
            else if(opt=="--sqlite-input")o.sqlite_input=v;
            else if(opt=="--sqlite-output")o.sqlite_output=v;
            else if(opt=="--stdlib-input")o.stdlib_input=v;
            else if(opt=="--stdlib-output")o.stdlib_output=v;
            else if(opt=="--allow-callback")fail("E_TARGET_UNSUPPORTED","public driver has no trusted callback grant admission");
            else fail("E_INPUT","unknown run option: "+opt);
        }
    }
    need(o.mode=="interpreted"||o.mode=="direct"||o.mode=="mixed"||o.mode=="native-required","E_INPUT","unknown execution mode");
    return o;
}
void attach_trace(Obj& info,const std::shared_ptr<bind::RuntimeTrace>& trace){
    if(!trace)return;
    // Diagnostics don't retroactively convert successful business execution
    // into a failed run if a bounded report cannot be projected.
    try{
        auto value=trace->report();Obj identity;
        for(auto key:{"identity_profile","source_kind","source_schema","source_sha256","resolved_graph_sha256","checked_ir_sha256","checked_ir_raw_sha256","revision","revision_scope","entry"})
            if(info.contains(key))identity.emplace(key,info.at(key));
        value.as_object().emplace("program",std::move(identity));info["trace"]=std::move(value);
    }catch(...){info["trace"]=Obj{{"schema","bind.actual-flow-trace-v1"},{"status","report_unavailable"},{"coverage_complete",false},{"event_stream_complete",false}};}
}
Json canonical_scalar(const Json& t){
    if(auto k=bind::integer_type(t))return bind::canonical_integer_json(*k);
    if(t==Json("bool")||bind::canonical_bool(t))return Obj{{"kind","bool"}};
    return nullptr;
}
// Decode against the declared parameter structure. Only an exact typed
// literal at an explicitly integer-typed endpoint can create a FixedInt.
// Legacy Any/generic JSON, including record-shaped tags, never auto-casts.
bool literal_shape(const Json& j){return j.is_object()&&j.as_object().size()==2&&j.contains("type")&&j.contains("bits_hex");}
// Each typed endpoint sum value carries its *complete* type table, even
// inactive cases. Count the repeated logical expansion before materializing
// any witness; cache the immutable descriptor per stable declared type to
// avoid repeated large TypeSpec allocations.
struct ArgWitnessBudget {
    struct Entry {size_t nodes=0,bytes=0;std::shared_ptr<const bind::TypeSpec> type;};
    size_t nodes=0,bytes=0; // initialized with bounded complete raw transport
    std::map<const Json*,Entry> cache;
    std::unique_ptr<bind::Heap> portable_map_validation_heap; // lazily used only by new typed Map JSON input
    static void debit(size_t& n,size_t& b,size_t dn,size_t db,const std::string& p){
        need(dn<=bind::MAX_VALUE_NODES-n&&db<=bind::MAX_VALUE_BYTES-b,"E_RESOURCE",
             "typed sum argument witness expansion exceeds logical bound",p);
        n+=dn;b+=db;
    }
    static void measure(const Json& t,Entry& e,const std::string& p,size_t depth=0){
        need(depth<=160,"E_RESOURCE","typed sum witness nesting exceeds bound",p);
        // Descriptor JSON nodes over-approximate TypeSpec nodes. Include
        // struct/storage overhead conservatively rather than only raw text.
        debit(e.nodes,e.bytes,1,sizeof(bind::TypeSpec)+32,p);
        if(t.is_text())debit(e.nodes,e.bytes,0,t.as_text().size(),p);
        else if(t.is_array())for(const auto& v:t.as_array())measure(v,e,p,depth+1);
        else if(t.is_object())for(const auto& [k,v]:t.as_object()){
            debit(e.nodes,e.bytes,0,k.size()+16,p);measure(v,e,p,depth+1);
        }
    }
    std::shared_ptr<const bind::TypeSpec> witness(const Json& t,const std::string& p){
        if(auto i=cache.find(&t);i!=cache.end()){
            debit(nodes,bytes,i->second.nodes,i->second.bytes,p);
            return i->second.type;
        }
        Entry e;measure(t,e,p);debit(nodes,bytes,e.nodes,e.bytes,p);
        e.type=std::make_shared<const bind::TypeSpec>(bind::decode_type(t));
        return cache.emplace(&t,std::move(e)).first->second.type;
    }
};
bind::Value arg_value(const Json& v,const Json& t,const std::string& p,ArgWitnessBudget& budget,size_t depth=0){
    need(depth<=128,"E_RESOURCE","typed argument nesting exceeds bound",p);
    if(auto k=bind::integer_type(t)){
        need(bind::executable_int(*k),"E_UNSUPPORTED","integer parameter type not executable",p);
        if(*k==bind::Int64S&&v.is_int())return bind::Value::i64(v.as_int());
        need(literal_shape(v),"E_TYPE","integer parameter requires exact typed {type,bits_hex} literal (plain int64 only for i64)",p);
        auto actual=bind::integer_type(v.at("type"));
        need(actual&&*actual==*k&&bind::valid_hex_bits(v.at("bits_hex"),*k),"E_TYPE","integer argument width/signedness/bits do not match parameter",p);
        return bind::fixed_int_literal(v);
    }
    if(t==Json("bool")||bind::canonical_bool(t)){
        need(v.is_bool(),"E_TYPE","expected exact Bool argument",p);return bind::Value::boolean(v.as_bool());
    }
    if(t.is_object()&&t.contains("sum")){
        // A JSON record is NOT a sum by shape. Only this explicitly declared
        // concrete typed endpoint may construct a witnessed variant; the VM
        // still admits the exact case and payload type before activation.
        need(v.is_object()&&v.as_object().size()==2&&v.contains("case")&&v.contains("value")&&v.at("case").is_text(),
             "E_TYPE","sum argument requires exact {case,value} at a declared typed endpoint",p);
        const auto& c=v.at("case").as_text();
        need(t.at("sum").is_object()&&t.at("sum").contains(c),"E_MATCH","unknown sum argument case "+c,p+"/case");
        auto witness=budget.witness(t,p);
        auto out=bind::Value::sum(std::move(witness),c,arg_value(v.at("value"),t.at("sum").at(c),p+"/value",budget,depth+1));
        bind::validate_value(out);return out;
    }
    if(t.is_object()&&t.contains("map")){
        // A declared, completely typed Map endpoint constructs a distinct
        // Map from plain JSON entries. No untyped JSON object/tag is turned
        // into Map by shape, and no existing Value is implicitly converted.
        need(t.as_object().size()==1&&v.is_object(),"E_TYPE","expected homogeneous map argument object",p);
        auto witness=budget.witness(t,p);
        bind::Value::Record entries;
        for(const auto& [key,item]:v.as_object()){
            std::string segment;
            for(char ch:key){if(ch=='~')segment+="~0";else if(ch=='/')segment+="~1";else segment+=ch;}
            entries.emplace(key,arg_value(item,t.at("map"),p+"/"+segment,budget,depth+1));
        }
        if(!budget.portable_map_validation_heap)budget.portable_map_validation_heap=std::make_unique<bind::Heap>();
        // Portable JSON cannot supply Ref values. Validation heap has no
        // resources and is unrelated to the later executing VM heap.
        return bind::make_map_value(*witness,std::move(entries),*budget.portable_map_validation_heap);
    }
    if(t.is_object()&&t.contains("list")){
        need(v.is_array(),"E_TYPE","expected list argument",p);
        need(v.as_array().size()<=bind::MAX_VALUE_NODES,"E_RESOURCE","list argument too large",p);
        bind::Value::List values;values.reserve(v.as_array().size());
        for(size_t k=0;k<v.as_array().size();++k)values.push_back(arg_value(v.as_array()[k],t.at("list"),p+"/"+std::to_string(k),budget,depth+1));
        auto out=bind::Value::list(std::move(values));bind::validate_value(out);return out;
    }
    if(t.is_object()&&t.contains("record")){
        need(v.is_object()&&t.at("record").is_object()&&v.as_object().size()==t.at("record").as_object().size(),"E_TYPE","record argument fields do not match checked parameter",p);
        bind::Value::Record fields;
        for(const auto& [name,ft]:t.at("record").as_object()){
            need(v.contains(name),"E_TYPE","missing record argument field "+name,p);
            fields.emplace(name,arg_value(v.at(name),ft,p+"/"+name,budget,depth+1));
        }
        auto out=bind::Value::record(std::move(fields));bind::validate_value(out);return out;
    }
    // Includes Any and generic variables: existing exact runtime type
    // admission still runs. Do not infer a typed value from arbitrary JSON.
    return bind::from_json(v);
}
// Bound the whole argument transport before recursively materializing
// typed values. Preserve existing runtime logical value limits.
void bound_transport(const Json& j,size_t depth,size_t& nodes,size_t& bytes){
    auto add=[&](size_t n){need(n<=bind::MAX_VALUE_BYTES-bytes,"E_RESOURCE","argument transport exceeds logical byte bound","$/args");bytes+=n;};
    need(depth<=bind::MAX_VALUE_DEPTH&&nodes<bind::MAX_VALUE_NODES,"E_RESOURCE","argument transport exceeds nesting/node bound","$/args");++nodes;add(8);
    if(j.is_text())add(j.as_text().size());
    else if(j.is_array())for(const auto& x:j.as_array())bound_transport(x,depth+1,nodes,bytes);
    else if(j.is_object())for(const auto& [k,x]:j.as_object()){add(k.size());add(8);bound_transport(x,depth+1,nodes,bytes);}
}
bind::Arguments arguments(const Json& transport,const bind::Function& f){
    need(transport.is_object(),"E_INPUT","--args must be object of stable parameter IDs","$/args");
    size_t nodes=0,bytes=0;bound_transport(transport,0,nodes,bytes);
    ArgWitnessBudget budget;budget.nodes=nodes;budget.bytes=bytes;
    need(transport.as_object().size()==f.ports.size(),"E_BIND","argument count does not match checked entry ports","$/args");
    bind::Arguments out;
    for(size_t k=0;k<f.ports.size();++k){
        const auto& name=f.ports[k];need(transport.contains(name),"E_BIND","missing argument "+name,"$/args/"+name);
        out.emplace(name,arg_value(transport.at(name),f.param_types.at(k),"$/args/"+name,budget));
    }
    return out;
}
Obj metadata(const bind::Program& p,const bind::Function& f){
    Arr ports;for(size_t n=0;n<f.ports.size();++n){Obj port{{"id",f.ports[n]},{"type",f.param_types.at(n)}};
        auto canonical=canonical_scalar(f.param_types.at(n));if(!canonical.is_null())port.emplace("canonical_scalar_type",canonical);
        ports.emplace_back(std::move(port));}
    Arr exits;for(auto& e:f.exits)exits.emplace_back(e);
    Arr typevars;for(auto& t:f.type_params)typevars.emplace_back(t);
    Obj out{{"entry",f.id},{"functions",count(p.functions.size())},{"ports",ports},{"returns",f.returns},
            {"returns_canonical_scalar_type",canonical_scalar(f.returns)},{"exits",exits},{"type_params",typevars},
            {"effect_mask",int64_t(f.effect_mask)},{"requires_atomic",f.requires_atomic},{"may_pause",bool(f.effect_mask&bind::EFFECT_MAY_PAUSE)}};
    if(!p.constraints.empty()){
        Arr relations;
        for(const auto& c:p.constraints){
            const auto& target=p.functions.at(c.target);const auto& predicate=p.functions.at(c.predicate);
            Arr bindings,dependencies,subject_dependencies;
            for(const auto& b:c.bindings){
                Obj item{{"predicate_port",predicate.ports.at(b.predicate_port)},
                    {"observation",b.observation==bind::ConstraintObservation::Input?"input":b.observation==bind::ConstraintObservation::Result?"result":
                        b.observation==bind::ConstraintObservation::BeforeCell?"before":"tentative"},
                    {"dynamic_type_check",b.dynamic_type_check}};
                if(b.observation==bind::ConstraintObservation::Input)item.emplace("input_port",target.ports.at(b.input_port));
                if(b.observation==bind::ConstraintObservation::BeforeCell||b.observation==bind::ConstraintObservation::TentativeCell)
                    item.emplace("cell",b.cell);
                bindings.emplace_back(std::move(item));
            }
            for(auto d:c.predicate_dependencies)dependencies.emplace_back(p.functions.at(d).id);
            for(auto d:c.target_dependencies)subject_dependencies.emplace_back(p.functions.at(d).id);
            Obj relation{{"id",c.id},{"revision",c.revision},{"target",target.id},{"predicate",predicate.id},
                {"boundary",c.boundary==bind::ConstraintBoundary::Enter?"enter":c.boundary==bind::ConstraintBoundary::Return?"return":"commit"},
                {"bindings",std::move(bindings)},{"predicate_dependencies",std::move(dependencies)},
                {"target_dependencies",std::move(subject_dependencies)},
                {"admission","checked_runtime_obligation_not_static_proof"}};
            if(c.boundary==bind::ConstraintBoundary::Commit)relation.emplace("atomic",p.atomic_regions.at(c.atomic_region).id);
            relations.emplace_back(std::move(relation));
        }
        out.emplace("constraints",std::move(relations));
    }
    if(!p.atomic_regions.empty()){
        Arr sites;
        for(const auto& site:p.atomic_regions){Arr reads,writes;for(const auto& key:site.reads)reads.emplace_back(key);for(const auto& key:site.writes)writes.emplace_back(key);
            sites.emplace_back(Obj{{"target",p.functions.at(site.owner).id},{"id",site.id},{"begin_pc",int64_t(site.begin_pc)},
                {"end_pc",int64_t(site.end_pc)},{"reads",std::move(reads)},{"writes",std::move(writes)},
                {"footprint_complete",site.footprint_complete}});}
        out.emplace("atomic_regions",std::move(sites));
    }
    return out;
}
void merge(Obj& a,Obj b){for(auto&[k,v]:b)a.insert_or_assign(std::move(k),std::move(v));}
int64_t virtual_time(const Json& x,const std::string& path){
    need(x.is_int()&&x.as_int()>=0,"E_INPUT","invalid virtual time",path);return x.as_int();
}
int priority(const Json& x,const std::string& path){
    need(x.is_int()&&x.as_int()>=std::numeric_limits<int>::min()&&x.as_int()<=std::numeric_limits<int>::max(),"E_INPUT","invalid priority",path);return int(x.as_int());
}
void check_fields(const Json& x,std::initializer_list<std::string_view> allowed,const std::string& p){
    need(x.is_object(),"E_INPUT","event must be object",p);
    for(const auto& [key,_]:x.as_object())need(std::find(allowed.begin(),allowed.end(),key)!=allowed.end(),"E_INPUT","unknown event field "+key,p);
}
void schedule(bind::sched::Scheduler& s,uint64_t ctx,const Json& events,const Json& cancels){
    need(events.is_array()&&cancels.is_array(),"E_INPUT","--post and --cancel must be arrays");
    size_t k=0;for(const auto& e:events.as_array()){
        auto p="$/post/"+std::to_string(k++);
        check_fields(e,{"event","value","delay","priority","allow_expired"},p);
        need(e.contains("event")&&e.at("event").is_text()&&!e.at("event").as_text().empty()&&e.contains("value"),"E_INPUT","root event and value required",p);
        auto delay=e.contains("delay")?virtual_time(e.at("delay"),p):0;auto pri=e.contains("priority")?priority(e.at("priority"),p):5;
        bool expired=false;if(e.contains("allow_expired")){need(e.at("allow_expired").is_bool(),"E_INPUT","allow_expired must be Bool",p);expired=e.at("allow_expired").as_bool();}
        s.post(ctx,e.at("event").as_text(),bind::from_json(e.at("value")),delay,pri,expired);
    }
    k=0;for(const auto& e:cancels.as_array()){
        auto p="$/cancel/"+std::to_string(k++);check_fields(e,{"delay","priority"},p);need(e.contains("delay"),"E_INPUT","cancel delay required",p);
        s.cancel_at(ctx,virtual_time(e.at("delay"),p),e.contains("priority")?priority(e.at("priority"),p):0);
    }
}
}
int main(int argc,char** argv){
    if(argc==2&&(std::string(argv[1])=="--help"||std::string(argv[1])=="help")){
        std::cout<<"Compiled Bind program. Options: --args JSON | --args-file FILE, --entry DefID, --budget N, --max-frames N, --revision N, --allow-host builtin-c | zlib-* | sqlite-memory (explicit; resources one synchronous provider). Managed checked schema1 and explicit --scheduler (or scheduler invocation options --post JSON --cancel JSON --quantum N --until N --max-turns N); Verified v5 pure values, ordinary local-authority scheduler, and explicit guarded state/ordinary async composition with --scheduler; guarded state uses local --cells JSON. Verified schema5 trace only without grants/callbacks; host access denied by default.\n";
        return 0;
    }
    // Program transport is linked readonly bytes, never caller-supplied IR.
    std::vector<char*> supplied{argv[0],const_cast<char*>("run-ir"),const_cast<char*>("<embedded-checked-ir>"),
        const_cast<char*>("--mode"),const_cast<char*>("native-required")};
    for(int i=1;i<argc;++i)supplied.push_back(argv[i]);
    argc=int(supplied.size());argv=supplied.data();
    Obj info{{"steps",0},{"mode","interpreted"}};
    uint64_t steps=0;std::optional<Options> opts;
    std::shared_ptr<bind::RuntimeTrace> trace;
    try{
        opts=options(argc,argv);const auto& o=*opts;
        need(!o.heap_objects||o.grants.empty(),"E_TARGET_UNSUPPORTED","managed heap limit excludes foreign host grants");
        info["identity_profile"]=std::string(bind::identity_profile_name(o.identity_profile));
        info["requested_mode"]=o.mode;
        info["mode"]=o.scheduler?"native_direct_shared_scheduler":"native_direct_shared_activation";
        info["native_regions"]=0;info["max_native_region_ticks"]=0;
        const bool readonly_marker=bind::host_direct::bind_host_readonly_plan_ir_sha256!=nullptr;
        const bool snapshot_session_marker=bind::host_direct::bind_host_snapshot_session_plan_ir_sha256!=nullptr;
        const bool session_marker=bind::host_direct::bind_host_session_plan_ir_sha256!=nullptr;
        const bool sequence_marker=bind::host_direct::bind_host_sequence_plan_ir_sha256!=nullptr;
        const bool server_marker=bind::host_direct::bind_host_server_plan_ir_sha256!=nullptr;
        const bool loopback_marker=bind::host_direct::bind_host_loopback_plan_ir_sha256!=nullptr;
        const bool stream_marker=bind::host_direct::bind_host_stream_plan_ir_sha256!=nullptr;
        const bool stream_endpoint_request=stream_marker&&o.grants.size()==1&&o.stdlib_output&&((o.grants.contains("stdlib-writeonly")&&!o.stdlib_input)||(o.grants.contains("stdlib-stream")&&o.stdlib_input));
        const bool readonly_endpoint_request=readonly_marker&&o.grants.size()==1&&o.grants.contains("stdlib-readonly")&&o.stdlib_input&&!o.stdlib_output;
        need(o.mode=="native-required" && o.run && o.ir &&
             ((!o.stdlib_input&&!o.stdlib_output)||readonly_endpoint_request||stream_endpoint_request) &&
             o.identity_profile==bind::IdentityProfile::PublicV1,
             "E_TARGET_UNSUPPORTED","compiled host boundary requires native-required public identity; endpoints only exact read-only plan");
        need(!o.trace_limit||o.grants.empty(),"E_FFI_DENIED","native trace cannot be combined with live host grants");
        for(const auto& grant:o.grants)
            need((snapshot_session_marker&&(grant=="sqlite-snapshot-session"||grant=="stdlib-http-loopback-sequential"))||(session_marker&&(grant=="sqlite-memory-session"||grant=="stdlib-http-loopback-sequential"))||(sequence_marker&&grant=="stdlib-http-loopback-sequential")||(server_marker&&grant=="stdlib-http-loopback-server")||(loopback_marker&&grant=="stdlib-http-loopback")||grant=="builtin-c"||grant=="sqlite-memory"||(readonly_marker&&grant=="stdlib-readonly")||(stream_marker&&(grant=="stdlib-writeonly"||grant=="stdlib-stream"))||bind::generated_profile(grant),"E_TARGET_UNSUPPORTED",
                 "only existing trusted C capability profiles admitted by this target");
        info["revision"]=count(o.revision);info["revision_scope"]="caller_runtime_label_not_store_authority";
        auto raw=std::string(bind::host_direct::bind_host_ir);
        if(snapshot_session_marker||session_marker)need(raw.size()<=1024*1024,"E_TARGET_UNSUPPORTED","native session embedded IR exceeds 1MiB");
        need(bind::sha256_bytes(raw)==bind::host_direct::bind_host_ir_sha256,
             "E_VERSION","embedded checked IR identity mismatch");
        Json input=bind::parse(raw);
        need(input.is_object()&&input.contains("schema")&&(input.at("schema")==Json(1)||input.at("schema")==Json(5)),
             "E_TARGET_UNSUPPORTED","expected lossless checked schema1 or verified pure v5 with ordinary guards");
        need(input.is_object()&&input.contains("schema"),"E_SCHEMA","input requires declared schema");
        info["input_raw_sha256"]=bind::sha256_bytes(raw);
        std::shared_ptr<const bind::Program> program;Json checked_descriptor=nullptr;
        std::shared_ptr<const bind::NativeV5Admission> verified_v5;
        info["source_schema"]=nullptr;info["source_sha256"]=nullptr;info["resolved_graph_sha256"]=nullptr;
        info["checked_ir_sha256"]=nullptr;info["checked_ir_raw_sha256"]=nullptr;
        if(o.ir){
            info["source_kind"]="checked_ir_only";info["input_schema"]=input.at("schema");
            if(input.at("schema")==Json(3))fail("E_UNSUPPORTED","schema3 readonly layout not merged into the public unified Value/VM profile");
            auto canonical=bind::sha256_bytes(bind::identity_dump(input,o.identity_profile));info["checked_ir_sha256"]=canonical;
            info["checked_ir_raw_sha256"]=bind::sha256_bytes(raw);
            if(!o.expected_ir.empty())need(canonical==o.expected_ir,"E_VERSION","checked IR digest mismatch");
            if(input.at("schema")==Json(5)){
                // Only genuinely emitted new width plans have this weak
                // symbol. The old factory keeps rejecting width even when
                // old machine metadata/checked digest are replaced.
                const char* width=bind::host_direct::bind_host_width_plan_ir_sha256;
                const char* scheduler=bind::host_direct::bind_host_async_plan_ir_sha256;
                auto marker=[&](const char* p){
                    if(!p)return std::string_view{};
                    need(p[64]=='\0'&&std::string_view(p,64)==canonical,
                         "E_TARGET_UNSUPPORTED","native plan marker differs from exact checked IR");
                    return std::string_view(p,64);
                };
                // The plan verifier reconstructs required capabilities
                // from independently checked metadata. Missing markers
                // fail even when the other marker is valid.
                const char* readonly=bind::host_direct::bind_host_readonly_plan_ir_sha256;
                const char* stream=bind::host_direct::bind_host_stream_plan_ir_sha256;
                const char* loopback=bind::host_direct::bind_host_loopback_plan_ir_sha256;
                const char* server=bind::host_direct::bind_host_server_plan_ir_sha256;
                const char* sequence=bind::host_direct::bind_host_sequence_plan_ir_sha256;
                const char* session=bind::host_direct::bind_host_session_plan_ir_sha256;
                const char* snapshot_session=bind::host_direct::bind_host_snapshot_session_plan_ir_sha256;
                if(snapshot_session){need(!session&&!sequence&&!server&&!loopback&&!stream&&!readonly&&!width&&!scheduler,"E_TARGET_UNSUPPORTED","snapshot session marker cannot combine");verified_v5=bind::verify_native_v5_snapshot_session_plan(input,bind::host_direct::bind_host_ir_sha256,marker(snapshot_session));}
                else if(session){need(!sequence&&!server&&!loopback&&!stream&&!readonly&&!width&&!scheduler,"E_TARGET_UNSUPPORTED","session marker cannot combine");verified_v5=bind::verify_native_v5_session_plan(input,bind::host_direct::bind_host_ir_sha256,marker(session));}
                else if(sequence){need(!server&&!loopback&&!stream&&!readonly&&!width&&!scheduler,"E_TARGET_UNSUPPORTED","sequence marker cannot combine");verified_v5=bind::verify_native_v5_sequence_plan(input,bind::host_direct::bind_host_ir_sha256,marker(sequence));}
                else if(server){need(!loopback&&!stream&&!readonly&&!width&&!scheduler,"E_TARGET_UNSUPPORTED","server marker cannot combine");verified_v5=bind::verify_native_v5_server_plan(input,bind::host_direct::bind_host_ir_sha256,marker(server));}
                else if(loopback){need(!stream&&!readonly&&!width&&!scheduler,"E_TARGET_UNSUPPORTED","loopback marker cannot combine");verified_v5=bind::verify_native_v5_loopback_plan(input,bind::host_direct::bind_host_ir_sha256,marker(loopback));}
                else if(stream){need(!readonly&&!width&&!scheduler,"E_TARGET_UNSUPPORTED","output plan cannot combine markers");verified_v5=bind::verify_native_v5_stream_plan(input,bind::host_direct::bind_host_ir_sha256,marker(stream));}
                else if(readonly){
                    need(!width&&!scheduler,"E_TARGET_UNSUPPORTED","read-only plan cannot combine width/scheduler");
                    verified_v5=bind::verify_native_v5_readonly_plan(input,bind::host_direct::bind_host_ir_sha256,marker(readonly));
                }else verified_v5=bind::verify_native_v5_plan(
                    input,bind::host_direct::bind_host_ir_sha256,marker(width),marker(scheduler));
                if(width)info["native_width_plan"]="same_shared_checked_integer_kernel_v1";
                program=verified_v5->program();
            }else program=std::make_shared<const bind::Program>(bind::load_selfhost_ir(input));
            need(!o.trace_limit||(verified_v5&&program->imports.empty()),
                 "E_TARGET_UNSUPPORTED","native trace requires exact verified schema5 shared gates without external imports");
            info["checked_ir_serializable"]=true;info["independent_transport_verified"]=true;
            checked_descriptor=input;
        }else{
            need(!input.contains("transport_hash")&&!input.contains("overlays")&&!input.contains("store_id"),
                 "E_UNSUPPORTED","protected snapshots require the authoritative store/validator tool, not source execution");
            info["source_schema"]=input.at("schema");info["input_schema"]=input.at("schema");
            auto src_hash=bind::sha256_bytes(bind::identity_dump(input,o.identity_profile));info["source_sha256"]=src_hash;
            if(!o.expected_source.empty())need(src_hash==o.expected_source,"E_VERSION","source digest mismatch");
            Json graph=input;
            if(input.at("schema")==Json("bind-bundle-v1")){
                info["source_kind"]="bundle_source";graph=bind::link_bundle(input);
            }else{
                info["source_kind"]="source_graph";
                if(input.at("schema")==Json(3))fail("E_UNSUPPORTED","schema3 readonly layout not merged into the public unified Value/VM profile");
                need(input.at("schema")==Json(1)||input.at("schema")==Json(2),"E_SCHEMA","source schema must be 1, 2, or bind-bundle-v1");
            }
            info["resolved_graph_sha256"]=bind::sha256_bytes(bind::identity_dump(graph,o.identity_profile));
            auto lowered=bind::lower(graph);
            if(lowered.extended_sum||lowered.extended_collections||!lowered.constraints.empty()||!lowered.atomic_regions.empty()){
                if(lowered.extended_sum)need(!o.trace_limit,"E_TARGET_UNSUPPORTED","match/attempt case trace requires multiway trace evidence profile");
                if(lowered.extended_collections)need(!o.trace_limit,"E_TARGET_UNSUPPORTED","typed Map trace evidence profile not yet verified");
                // Serializer support is explicit. An independent verification
                // failure on emitted schema5 is a real discrepancy, not a
                // silent fallback or partially authorized descriptor.
                try{
                    checked_descriptor=bind::describe(lowered);
                }catch(const bind::Error& e){
                    if(e.code!="E_UNSUPPORTED")throw;
                    // Preserve the existing source-only diagnostics for
                    // legacy unsupported constraint/atomic activations.
                    // Sum's original source-only branch already reported
                    // the exact serializer reason.
                    if(!lowered.extended_sum&&!lowered.extended_collections&&(!lowered.constraints.empty()||!lowered.atomic_regions.empty()))
                        info["checked_ir_limit"]=lowered.atomic_regions.empty()?
                            "constraint relations cannot be omitted from legacy checked IR; use checked source":
                            "constraint relations/stable atomic identity cannot be omitted from legacy checked IR; use checked source";
                    else info["checked_ir_limit"]=e.what();
                }
                if(!checked_descriptor.is_null()){
                    auto canonical=bind::sha256_bytes(bind::identity_dump(checked_descriptor,o.identity_profile));
                    if(!o.expected_ir.empty())need(o.expected_ir==canonical,"E_VERSION","derived checked IR digest mismatch");
                    auto independently_checked=bind::load_selfhost_ir(checked_descriptor);
                    program=std::make_shared<const bind::Program>(std::move(independently_checked));
                    info["checked_ir_sha256"]=canonical;
                    info["checked_ir_serializable"]=true;info["independent_transport_verified"]=true;
                    info["admission_profile"]="source_checked_then_independently_verified_v5";
                }else{
                    info["checked_ir_serializable"]=false;info["independent_transport_verified"]=false;
                    info["admission_profile"]=lowered.extended_sum?"checked_sum_in_memory":
                        lowered.extended_collections?"checked_typed_collections_in_memory":
                        lowered.constraints.empty()?"checked_stable_atomic_in_memory":"checked_constrained_in_memory";
                    need(o.expected_ir.empty(),"E_TARGET_UNSUPPORTED","checked IR pin unsupported for this source Program");
                    program=std::make_shared<const bind::Program>(std::move(lowered));
                }
            }else if(lowered.source_schema==1&&lowered.extended_scalar){
                try{
                    auto candidate=bind::describe(lowered);
                    auto canonical=bind::sha256_bytes(bind::identity_dump(candidate,o.identity_profile));
                    auto independently_checked=bind::load_selfhost_ir(candidate);
                    if(!o.expected_ir.empty())need(o.expected_ir==canonical,"E_VERSION","derived checked IR digest mismatch");
                    program=std::make_shared<const bind::Program>(std::move(independently_checked));
                    checked_descriptor=std::move(candidate);info["checked_ir_sha256"]=canonical;
                    info["checked_ir_serializable"]=true;info["independent_transport_verified"]=true;
                    info["admission_profile"]="source_checked_then_independently_verified_mixed_scalar_ir";
                }catch(const bind::Error& e){
                    if(e.code!="E_UNSUPPORTED"&&e.code!="E_IR")throw;
                    // Only the already source-checked in-memory Program may
                    // still execute. Never emit a partial/unverified IR.
                    info["checked_ir_serializable"]=false;info["independent_transport_verified"]=false;
                    info["admission_profile"]="checked_mixed_in_memory";
                    info["checked_ir_limit"]=std::string(e.code)+": "+e.what();
                    need(o.expected_ir.empty(),"E_TARGET_UNSUPPORTED","checked IR pin unsupported for this in-memory mixed program");
                    program=std::make_shared<const bind::Program>(std::move(lowered));
                }
            }else{
                checked_descriptor=bind::describe(lowered);
                auto canonical=bind::sha256_bytes(bind::identity_dump(checked_descriptor,o.identity_profile));info["checked_ir_sha256"]=canonical;
                if(!o.expected_ir.empty())need(o.expected_ir==canonical,"E_VERSION","derived checked IR digest mismatch");
                // Real independent verifier, same Program into shared VM.
                program=std::make_shared<const bind::Program>(bind::load_selfhost_ir(checked_descriptor));
                info["checked_ir_serializable"]=true;info["independent_transport_verified"]=true;
                info["admission_profile"]="source_checked_then_independently_verified_ir";
            }
        }
        if(o.translate){
            need(!checked_descriptor.is_null(),"E_UNSUPPORTED","checked source has no lossless admitted IR serialization");
            info["ok"]=true;info["status"]="translated";info["ir"]=checked_descriptor;info["entry"]=program->functions.at(program->entry).id;emit(std::move(info));return 0;
        }
        std::string target=o.entry.empty()?program->functions.at(program->entry).id:o.entry;
        auto it=program->by_id.find(target);need(it!=program->by_id.end(),"E_REF","unknown entry definition "+target);
        report_java=std::any_of(program->imports.begin(),program->imports.end(),[](const auto& imp){return imp.package==bind_generated_java_v1.package;});
        auto& fn=program->functions.at(it->second);merge(info,metadata(*program,fn));
        if(!o.run){info["ok"]=true;info["status"]="checked";emit(std::move(info));return 0;}
        const bool resources=bind::host_direct::resource_plan_required(*program);
        const bool readonly_input=bool(verified_v5)&&bind::readonly_input_program(*program);
        report_readonly_input=readonly_input;
        if(resources){
            for(const auto& imp:program->imports){
                report_sqlite_resource|=imp.package=="Bind.DB";
                report_counter_resource|=imp.package=="BindC";
            }
        }
        auto native=bind::host_direct::resolver(program,verified_v5,o.scheduler,input.at("schema")==Json(5),bool(o.trace_limit),
                                               info.at("checked_ir_sha256").as_text());
        if(resources)info["native_resource_plan"]="same_shared_hostregistry_opaque_resource_v1";
        if(readonly_input)info["native_readonly_plan"]="exact_schema5_host_owned_readonly_cursor_v1";
        // Only independently verified guarded state-only v5 may use a
        // local virtual CellStore. Do not guess missing/wrong cells here;
        // actual CellStore/commit observations own those checks and ticks.
        const bool stateful=!program->atomic_regions.empty();
        const bool v5_async=bool(verified_v5)&&bind::host_direct::v5_scheduler_effects(*program);
        if(stateful||v5_async){
            need(o.scheduler&&o.grants.empty(),"E_TARGET_UNSUPPORTED",
                 "native verified v5 scheduler requires explicit scheduler and no external grants");
            if(!v5_async)need(bind::parse(o.posts)==Json(Arr{}),"E_TARGET_UNSUPPORTED","state-only v5 excludes posted events");
        }
        if(!stateful&&o.scheduler)
            need(bind::parse(o.cells)==Json(Obj{}),"E_TARGET_UNSUPPORTED","native scheduler without guarded state excludes shared cells");
        auto args=arguments(bind::parse(o.args),fn);
        // RuntimeTrace is virtual/read-only; no live effects in trace mode.
        need(!o.trace_limit||o.grants.empty(),"E_FFI_DENIED","live host grants cannot be combined with trace");
        auto preflight=[&](const bind::HostRegistry* registry){
            for(const auto& import:program->imports){
                need(registry!=nullptr,"E_FFI_DENIED","checked foreign import requires an explicit host grant: "+import.id);
                registry->require_import(import);
                if(import.package=="Bind.StdHost"&&import.version=="1"){
                    if(import.operation=="input")need(o.stdlib_input.has_value(),"E_FFI_DENIED","file input requires an explicit host endpoint");
                    if(import.operation=="output")need(o.stdlib_output.has_value(),"E_FFI_DENIED","file output requires an explicit host endpoint");
                }
            }
        };
        bind::AtomicOutput output;
        std::shared_ptr<bind::HostRegistry> hosts;
        const bool loop_fields=bool(o.loopback_port)||bool(o.loopback_timeout)||bool(o.loopback_max);
        const bool server_fields=o.listen_port||o.listen_timeout||o.listen_req||o.listen_res;
        if(o.grants.contains("sqlite-snapshot-session")){
            report_snapshot_session=true;
            need(bind::snapshot_session_program(*program),"E_FFI_DENIED","exact checked readonly snapshot query or complete execute/query/publish role required");
            const bool http=bind::snapshot_session_http(*program),readonly=bind::snapshot_session_readonly(*program);
            need(o.grants.size()==(http?2u:1u)&&o.grants.contains("stdlib-http-loopback-sequential")==http&&!loop_fields,"E_FFI_DENIED","explicit separate snapshot session and optional exact sequential listener grants required");
            need(readonly?(bool(o.sqlite_input)&&!o.sqlite_output):bool(o.sqlite_output),"E_FFI_DENIED","readonly snapshot requires explicit input only; publication role requires exclusive new output");
            need(!o.scheduler&&!o.trace_limit&&!o.heap_objects&&!o.stdlib_input&&!o.stdlib_output&&o.mode=="native-required"&&snapshot_session_marker&&bool(verified_v5),"E_TARGET_UNSUPPORTED","bounded synchronous snapshot session composition only");
            need(!checked_descriptor.is_null()&&checked_descriptor.at("schema")==Json(5)&&!program->extended_scalar&&program->constraints.empty()&&program->atomic_regions.empty()&&it->second==program->entry,"E_TARGET_UNSUPPORTED","snapshot session requires independent exact schema5 root transport");
            need(std::all_of(program->functions.begin(),program->functions.end(),[](const auto& f){return !f.requires_atomic&&!(f.effect_mask&~uint32_t(bind::EffectForeign));}),"E_TARGET_UNSUPPORTED","snapshot session excludes unrelated checked effects");
            if(http){
                report_sequence=true;
                need(o.listen_port&&o.listen_timeout&&o.listen_req&&o.listen_res&&o.listen_count,"E_FFI_DENIED","composed listener endpoint/time/bytes/count required separately");
                need(*o.listen_port<=65535&&*o.listen_timeout<=10000&&*o.listen_req<=4096&&*o.listen_res<=4096&&*o.listen_count<=32,"E_INPUT","sequential listener bounds exceeded");
                sequence_port=unsigned(*o.listen_port);sequence_timeout=unsigned(*o.listen_timeout);sequence_req=unsigned(*o.listen_req);sequence_res=unsigned(*o.listen_res);sequence_max=unsigned(*o.listen_count);
            }else need(!server_fields&&!o.listen_count,"E_FFI_DENIED","no listener endpoint on snapshot-only session");
            hosts=bind::make_snapshot_session_hosts(http,readonly,o.sqlite_input,o.sqlite_output,sequence_port,sequence_timeout,sequence_req,sequence_res,sequence_max,preflight);
            info["native_snapshot_session_plan"]="exact_schema5_snapshot_session_and_optional_sequential_v1";
        }else if(bind::snapshot_session_program(*program)||o.sqlite_input||o.sqlite_output){
            fail("E_FFI_DENIED","snapshot endpoints require explicit snapshot session grant");
        }else if(o.grants.contains("sqlite-memory-session")){
            report_session=true;
            const bool http=bind::sqlite_sequence_program(*program);
            const bool db_only=bind::sqlite_session_program(*program);
            need(http||db_only,"E_FFI_DENIED","exact checked SQLite session pair or separately declared session+sequential pair required");
            need(o.grants.size()==(http?2u:1u)&&o.grants.contains("stdlib-http-loopback-sequential")==http&&!loop_fields,"E_FFI_DENIED","explicit separate SQLite session and optional exact sequential listener grants required");
            need(!o.scheduler&&!o.trace_limit&&!o.heap_objects&&!o.stdlib_input&&!o.stdlib_output&&o.mode=="native-required"&&session_marker&&bool(verified_v5),"E_TARGET_UNSUPPORTED","bounded synchronous memory session composition only");
            need(!checked_descriptor.is_null()&&checked_descriptor.at("schema")==Json(5)&&!program->extended_scalar&&program->constraints.empty()&&program->atomic_regions.empty()&&it->second==program->entry,"E_TARGET_UNSUPPORTED","session requires independent exact schema5 root transport");
            need(std::all_of(program->functions.begin(),program->functions.end(),[](const auto& f){return !f.requires_atomic&&!(f.effect_mask&~uint32_t(bind::EffectForeign));}),"E_TARGET_UNSUPPORTED","session excludes unrelated checked effects");
            if(http){
                report_sequence=true;
                need(o.listen_port&&o.listen_timeout&&o.listen_req&&o.listen_res&&o.listen_count,"E_FFI_DENIED","composed listener endpoint/time/bytes/count required separately");
                need(*o.listen_port<=65535&&*o.listen_timeout<=10000&&*o.listen_req<=4096&&*o.listen_res<=4096&&*o.listen_count<=32,"E_INPUT","sequential listener bounds exceeded");
                sequence_port=unsigned(*o.listen_port);sequence_timeout=unsigned(*o.listen_timeout);sequence_req=unsigned(*o.listen_req);sequence_res=unsigned(*o.listen_res);sequence_max=unsigned(*o.listen_count);
            }else need(!server_fields&&!o.listen_count,"E_FFI_DENIED","no listener endpoint on sqlite memory only session");
            hosts=bind::make_session_hosts(http,sequence_port,sequence_timeout,sequence_req,sequence_res,sequence_max,preflight);
            info["native_session_plan"]="exact_schema5_memory_session_and_optional_sequential_v1";
        }else if(bind::session_capability_program(*program)){
            fail("E_FFI_DENIED","memory session requires explicit separate grants");
        }else if(o.grants.contains("stdlib-http-loopback-sequential")||o.listen_count){
            report_sequence=true;
            need(o.grants.size()==1&&o.grants.contains("stdlib-http-loopback-sequential")&&o.listen_port&&o.listen_timeout&&o.listen_req&&o.listen_res&&o.listen_count&&!loop_fields,"E_FFI_DENIED","explicit sole sequential listener grant, endpoint, cumulative deadline, byte bounds and count required");
            need(*o.listen_port<=65535&&*o.listen_timeout<=10000&&*o.listen_req<=4096&&*o.listen_res<=4096&&*o.listen_count<=32,"E_INPUT","sequential listener bounds exceeded");
            sequence_port=unsigned(*o.listen_port);sequence_timeout=unsigned(*o.listen_timeout);sequence_req=unsigned(*o.listen_req);sequence_res=unsigned(*o.listen_res);sequence_max=unsigned(*o.listen_count);
            need(!o.scheduler&&!o.trace_limit&&!o.heap_objects&&!o.stdlib_input&&!o.stdlib_output&&o.mode=="native-required"&&sequence_marker&&bool(verified_v5),"E_TARGET_UNSUPPORTED","bounded synchronous native sequential listener only, no mixed capability");
            need(bind::sequence_program(*program)&&it->second==program->entry,"E_FFI_DENIED","only exact checked sequential receive/reply pair and root permitted");
            need(!checked_descriptor.is_null()&&checked_descriptor.at("schema")==Json(5)&&!program->extended_scalar&&program->constraints.empty()&&program->atomic_regions.empty(),"E_TARGET_UNSUPPORTED","sequential listener requires independently checked typed schema5 transport");
            need(std::all_of(program->functions.begin(),program->functions.end(),[](const auto& f){return !f.requires_atomic&&!(f.effect_mask&~uint32_t(bind::EffectForeign));}),"E_TARGET_UNSUPPORTED","sequential listener excludes unrelated checked effects");
            hosts=bind::make_sequence_hosts(sequence_port,sequence_timeout,sequence_req,sequence_res,sequence_max,preflight);
            info["native_sequence_plan"]="exact_schema5_bounded_sequential_loopback_v1";
        }else if(bind::sequence_program(*program)){
            fail("E_FFI_DENIED","sequential listener requires explicit endpoint, grant and count");
        }else if(o.grants.contains("stdlib-http-loopback-server")||server_fields){
            report_server=true;
            need(o.grants.size()==1&&o.grants.contains("stdlib-http-loopback-server")&&o.listen_port&&o.listen_timeout&&o.listen_req&&o.listen_res&&!loop_fields,"E_FFI_DENIED","explicit sole listener grant, endpoint, total timeout and both byte bounds required");
            need(*o.listen_port<=65535&&*o.listen_timeout<=10000&&*o.listen_req<=4096&&*o.listen_res<=4096,"E_INPUT","listener endpoint bounds exceeded");
            server_port=unsigned(*o.listen_port);server_timeout=unsigned(*o.listen_timeout);server_req=unsigned(*o.listen_req);server_res=unsigned(*o.listen_res);
            need(!o.scheduler&&!o.trace_limit&&!o.heap_objects&&!o.stdlib_input&&!o.stdlib_output&&o.mode=="native-required"&&server_marker&&bool(verified_v5),"E_TARGET_UNSUPPORTED","one synchronous native loopback listener only, no mixed capability");
            need(bind::server_program(*program)&&it->second==program->entry,"E_FFI_DENIED","only exact checked receive/reply pair and root permitted");
            need(!checked_descriptor.is_null()&&checked_descriptor.at("schema")==Json(5)&&!program->extended_scalar&&program->constraints.empty()&&program->atomic_regions.empty(),"E_TARGET_UNSUPPORTED","listener requires independently checked typed schema5 transport");
            need(std::all_of(program->functions.begin(),program->functions.end(),[](const auto& f){return !f.requires_atomic&&!(f.effect_mask&~uint32_t(bind::EffectForeign));}),"E_TARGET_UNSUPPORTED","listener excludes unrelated checked effects");
            hosts=bind::make_server_hosts(server_port,server_timeout,server_req,server_res,preflight);
            info["native_server_plan"]="exact_schema5_one_shot_loopback_server_v1";
        }else if(bind::server_program(*program)){
            fail("E_FFI_DENIED","server requires explicit endpoint and grant");
        }else if(o.grants.contains("stdlib-http-loopback")||loop_fields){
            report_loopback=true;
            need(o.grants.size()==1&&o.grants.contains("stdlib-http-loopback")&&o.loopback_port&&o.loopback_timeout&&o.loopback_max,"E_FFI_DENIED","explicit exact loopback grant, port, total timeout and response bound required");
            need(*o.loopback_port<=65535&&*o.loopback_timeout<=10000&&*o.loopback_max<=4096,"E_INPUT","loopback endpoint bounds exceeded");
            loop_port=unsigned(*o.loopback_port);loop_timeout=unsigned(*o.loopback_timeout);loop_cap=unsigned(*o.loopback_max);
            need(!o.scheduler&&!o.trace_limit&&!o.heap_objects&&!o.stdlib_input&&!o.stdlib_output&&o.mode=="native-required"&&loopback_marker&&bool(verified_v5),"E_TARGET_UNSUPPORTED","one synchronous native loopback exchange only, no mixed capability");
            need(bind::loopback_program(*program)&&it->second==program->entry,"E_FFI_DENIED","only exact checked loopback exchange import and root permitted");
            need(!checked_descriptor.is_null()&&checked_descriptor.at("schema")==Json(5)&&!program->extended_scalar&&program->constraints.empty()&&program->atomic_regions.empty(),"E_TARGET_UNSUPPORTED","loopback requires independently checked typed schema5 transport");
            need(std::all_of(program->functions.begin(),program->functions.end(),[](const auto& f){return !f.requires_atomic&&!(f.effect_mask&~uint32_t(bind::EffectForeign));}),"E_TARGET_UNSUPPORTED","loopback excludes unrelated checked effects");
            hosts=bind::make_loopback_hosts(loop_port,loop_timeout,loop_cap,preflight);
            info["native_loopback_plan"]="exact_schema5_one_shot_loopback_v1";
        }else if(bind::loopback_program(*program)){
            fail("E_FFI_DENIED","loopback requires explicit endpoint and grant");
        }else if(bind::output_cursor_program(*program)){
            report_output=true;
            need(bool(verified_v5)&&it->second==program->entry&&bind::output_result_type(fn)&&!o.scheduler&&!o.trace_limit&&!o.heap_objects,"E_TARGET_UNSUPPORTED","output requires verified concrete entry and synchronous profile");
            const bool both=program->imports.size()==2;
            need(o.grants.size()==1&&o.grants.contains(both?"stdlib-stream":"stdlib-writeonly")&&bool(o.stdlib_input)==both&&o.stdlib_output,"E_FFI_DENIED","explicit exact output profile and endpoint required");
            hosts=bind::make_atomic_output_hosts(output,o.stdlib_input,*o.stdlib_output,preflight);
        }else if(readonly_input){
            need(o.grants.size()==1&&o.grants.contains("stdlib-readonly")&&o.stdlib_input&&!o.stdlib_output&&!o.scheduler&&!o.trace_limit&&!o.heap_objects,
                 "E_FFI_DENIED","native read-only cursor requires explicit input-only grant and endpoint");
            hosts=bind::make_readonly_input_hosts(*o.stdlib_input,preflight);
        }else if(resources&&!o.grants.empty()){
            need(o.grants.size()==1,"E_TARGET_UNSUPPORTED","native resource target requires exactly one explicit fixed provider profile");
            const auto& imp=program->imports.front();
            if(imp.package=="Bind.DB"){
                need(o.grants.contains("sqlite-memory"),"E_FFI_DENIED","native DB requires explicit sqlite-memory capability");
                hosts=bind::make_sqlite_memory_hosts(preflight);
            }else{
                need(imp.package=="BindC"&&o.grants.contains("builtin-c"),"E_FFI_DENIED","native C resource requires explicit builtin-c capability");
                hosts=bind::make_cli_hosts(true,false,false,{},{},preflight,{},{});
            }
        }else{
            need(!o.grants.contains("sqlite-memory"),"E_FFI_DENIED","sqlite-memory resource grant requires exact checked resource import");
            need(!o.grants.contains("stdlib-writeonly")&&!o.grants.contains("stdlib-stream"),"E_FFI_DENIED","output grant requires exact checked stream program");
            need(!o.grants.contains("stdlib-readonly"),"E_FFI_DENIED","stdlib-readonly grant requires exact verified typed cursor import");
            hosts=bind::make_cli_hosts(o.grants.contains("builtin-c"),o.grants.contains("stdlib-local"),o.grants.contains("stdlib-cpp"),o.stdlib_input,o.stdlib_output,preflight,bind::generated_operation_grants(o.grants),bind::java_generated_grants(o.grants));
        }
        Arr grant_rows;for(const auto& grant:o.grants)grant_rows.emplace_back(grant);
        info["host_admission"]=Obj{{"profiles",std::move(grant_rows)},{"scope","all_checked_imports_exact_registry_signature"},{"default_deny",true},
           {"input_endpoint_configured",bool(o.stdlib_input)},{"output_endpoint_configured",bool(o.stdlib_output)},{"external_effects_transactional",false}};
        if(o.trace_limit)trace=std::make_shared<bind::RuntimeTrace>(program,o.revision,size_t(o.trace_limit));
        info["value_encoding"]=program->extended_collections?
            "typed_inspection_v1 (Map explicit type/entries; fixed integer explicit bits; heap refs are inspection only)":
            "typed_inspection_v1 (fixed integer explicit bits; heap refs are inspection only)";
        if(o.scheduler){
            auto cells=bind::parse(o.cells),events=bind::parse(o.posts),cancels=bind::parse(o.cancels);
            need(cells.is_object()&&events.is_array()&&cancels.is_array(),"E_INPUT","--cells object, --post/--cancel arrays required");
            bind::sched::Scheduler scheduler(program,bind::Limits{o.budget,size_t(o.max_frames)},nullptr,o.revision,native,o.quantum,hosts);
            if(!hosts&&bind::managed_gc_eligible(*program))scheduler.enable_owned_managed_gc(o.heap_objects.value_or(bind::managed_heap_default_objects));
            else need(!o.heap_objects,"E_TARGET_UNSUPPORTED","managed heap limit requires no foreign capabilities");
            if(trace)scheduler.set_verified_native_trace(trace,verified_v5);
            for(const auto& [key,v]:cells.as_object())scheduler.cells().create(key,bind::from_json(v));
            auto ctx=scheduler.submit(target,args);schedule(scheduler,ctx,events,cancels);
            auto execution=scheduler.run(o.until,o.max_turns);steps=uint64_t(execution.at("steps").as_int());
            auto row=scheduler.result(ctx);bool returned=row.contains("status")&&row.at("status")==Json("returned");
            info["ok"]=returned;info["status"]=row.contains("status")?row.at("status"):Json("unknown");info["context"]=count(ctx);
            info["execution"]=execution;info["steps"]=count(steps);info["outcome"]=row;info["quantum"]=count(o.quantum);
            info["native_regions"]=execution.at("native_regions");
            info["max_native_region_ticks"]=execution.at("max_native_region_ticks");
            if(!program->constraints.empty()){
                info["constraint_receipts"]=scheduler.constraint_receipts(ctx);
                info["constraint_receipt_scope"]="root_vm_frames_not_spawned_task_tree";
            }
            info["events"]=scheduler.events();info["late_events"]=scheduler.late_events();info["commits"]=scheduler.commit_receipts();
            Obj cellout;for(const auto& [key,_]:cells.as_object())cellout.emplace(key,bind::inspect_value(scheduler.cells().read(key)));
            info["cells"]=std::move(cellout);
            if(returned)info["value"]=bind::inspect_value(scheduler.value(ctx));
            else if(row.contains("error")&&row.at("error").is_object()&&row.at("error").contains("code")){
                info["code"]=row.at("error").at("code");
                if(row.at("error").contains("message"))info["message"]=row.at("error").at("message");
                info["path"]=row.at("error").contains("path")?row.at("error").at("path"):Json(nullptr);
                // Do not change historical business group/outcome rows.
                // For this profile report the actual guard failure location
                // via the separately retained root VM diagnostic row.
                if(info["path"].is_null()&&info.contains("constraint_receipts")){
                    const auto& r=info["constraint_receipts"];
                    const auto& rows=r.at("rows").as_array();
                    if(r.at("omitted")==Json(0)&&!rows.empty()){
                        const auto& last=rows.back();
                        // A false predicate on a stale MVCC attempt is not
                        // the cause of a later unrelated terminal failure.
                        auto terminal_attempt=!last.contains("commit_disposition")||
                            last.at("commit_disposition")==Json("rejected")||last.at("commit_disposition")==Json("aborted");
                        if(terminal_attempt&&last.at("status")!=Json("passed")&&last.at("code")==info.at("code"))
                            info["path"]=last.at("path");
                    }
                }
            }else{
                info["code"]="E_INCOMPLETE";info["message"]="activation has not returned; no successful result";info["path"]=nullptr;
            }
            auto mc=scheduler.managed_gc_report();
            if(!mc.is_null()&&(o.heap_objects||mc.at("sweeps").as_int()>0||mc.at("deferred_pressure_sites").as_int()>0))info["managed_gc"]=std::move(mc);
            attach_trace(info,trace);emit(std::move(info));return returned?0:1;
        }
        {
        bind::VM vm(program,bind::Limits{o.budget,size_t(o.max_frames)},nullptr,o.revision,{},native,hosts);
        if(!hosts&&bind::managed_gc_eligible(*program))vm.enable_owned_managed_gc(o.heap_objects.value_or(bind::managed_heap_default_objects));
        else need(!o.heap_objects,"E_TARGET_UNSUPPORTED","managed heap limit requires no foreign capabilities");
        if(trace)vm.set_verified_native_trace(trace,verified_v5);
        auto record_gc=[&]{auto mc=vm.managed_gc_report();
            if(!mc.is_null()&&(o.heap_objects||mc.at("sweeps").as_int()>0||mc.at("deferred_pressure_sites").as_int()>0))info["managed_gc"]=std::move(mc);};
        try{
            auto value=vm.call(target,args);steps=vm.steps();record_gc();
            info["native_regions"]=count(vm.native_regions());
            info["max_native_region_ticks"]=count(vm.max_native_region_ticks());
            info["ok"]=true;info["status"]="returned";info["value"]=bind::inspect_value(value);info["steps"]=count(steps);
            if(!program->constraints.empty())info["constraint_receipts"]=vm.constraint_receipts();
            info["peak_frames"]=count(vm.peak_frames());info["reason"]=vm.exit_reason();attach_trace(info,trace);
        }catch(...){steps=vm.steps();record_gc();info["native_regions"]=count(vm.native_regions());
            info["max_native_region_ticks"]=count(vm.max_native_region_ticks());
            if(!program->constraints.empty()){info["constraint_receipts"]=vm.constraint_receipts();}
            throw;}
        } // actual VM/Heap teardown releases any remaining opaque tickets before emit
        if(report_sequence)need(bind_sequence_completed(),"E_INCOMPLETE","sequential listener returned without a completed response or with a pending request");
        if(report_server)need(std::string_view(bind_server_status())=="response_sent","E_INCOMPLETE","server returned without a completed one-shot response");
        if(report_output&&output.fd()>=0){output.finish(info.at("value"));published_output=output.published();}
        emit(std::move(info));return 0;
    }catch(const bind::Trap& e){info["ok"]=false;info["status"]="failed";info["code"]=e.code;info["message"]=e.what();info["path"]=e.path;info["steps"]=count(e.steps);}
    catch(const bind::Error& e){info["ok"]=false;info["status"]="failed";info["code"]=e.code;info["message"]=e.what();info["path"]=e.path;info["steps"]=count(steps);}
    catch(const std::bad_alloc&){info["ok"]=false;info["status"]="failed";info["code"]="E_RESOURCE";info["message"]="host allocation failed";info["path"]=nullptr;info["steps"]=count(steps);}
    catch(const std::exception& e){info["ok"]=false;info["status"]="failed";info["code"]="E_RUNTIME";info["message"]=e.what();info["path"]=nullptr;info["steps"]=count(steps);}
    attach_trace(info,trace);emit(std::move(info));return 1;
}
