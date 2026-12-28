#include "ir.hpp"
#include "selfhost_ir.hpp"
#include "stdlib_cli_host.hpp"
#include "vm.hpp"
#include "aot.hpp"
#include "scheduler.hpp"
#include "ffi.hpp"
#include "versions.hpp"
#include "validators.hpp"
#include "event_bridge.hpp"
#include <algorithm>
#include <charconv>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <memory>
#include <sstream>
#include <string>
#include <vector>

namespace fs = std::filesystem;
using bind::Json;
using Obj = Json::Object;

namespace {
using Clock = std::chrono::steady_clock;
int64_t nanos(Clock::time_point a,Clock::time_point b) {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(b-a).count();
}
std::string read_text(const fs::path& path) {
    constexpr std::size_t MAX_GRAPH_INPUT_BYTES=64*1024*1024;
    std::error_code ec;
    if(!fs::is_regular_file(path,ec))throw bind::Error("E_IO","input must be a regular file: "+path.string());
    std::ifstream file(path, std::ios::binary);
    if (!file) throw bind::Error("E_IO", "cannot open input file: " + path.string());
    std::string data;char buffer[65536];
    while(file) {
        file.read(buffer,sizeof(buffer));
        const auto got=static_cast<std::size_t>(file.gcount());
        if(got>MAX_GRAPH_INPUT_BYTES-data.size())throw bind::Error("E_RESOURCE","input file exceeds 64 MiB");
        data.append(buffer,got);
    }
    if (file.bad()) throw bind::Error("E_IO", "cannot read input file: " + path.string());
    return data;
}
std::size_t budget_from(const std::string& text) {
    std::size_t n=0;
    const auto [end,ec] = std::from_chars(text.data(), text.data()+text.size(), n);
    if(ec != std::errc{} || end != text.data()+text.size() || n==0 ||
       n > static_cast<std::size_t>(std::numeric_limits<int64_t>::max()))
        throw bind::Error("E_INPUT", "budget must be a positive exact i64 integer");
    return n;
}
int64_t count64(std::size_t n) {
    if(n>static_cast<std::size_t>(std::numeric_limits<int64_t>::max()))
        throw bind::Error("E_RESOURCE", "execution count exceeds transport range");
    return static_cast<int64_t>(n);
}
void emit(Obj result) {
    std::cout << bind::dump(Json(std::move(result))) << '\n';
}
fs::path executable_root(const char* argv0) {
    std::error_code ec;
    auto executable=fs::read_symlink("/proc/self/exe",ec);
    if(ec) executable=fs::absolute(argv0);
    return executable.parent_path().parent_path();
}
int64_t nonnegative(const std::string& text) {
    int64_t n=0;const auto [end,ec]=std::from_chars(text.data(),text.data()+text.size(),n);
    if(ec!=std::errc{}||end!=text.data()+text.size()||n<0)
        throw bind::Error("E_INPUT","expected nonnegative exact virtual time");
    return n;
}
void usage() {
    std::cerr << "Bind native stage-0\n"
              << "  bind check GRAPH.json\n"
              << "  bind link BUNDLE.json\n"
              << "  bind translate GRAPH.json\n"
              << "  bind run-ir CHECKED-IR.json [--args-file FILE --entry ID --budget N]\n"
              << "  bind compile-ir CHECKED-IR.json OUTPUT (native stage0 AOT baseline)\n"
              << "  bind snapshot GRAPH-or-SNAPSHOT.json [--validator inventory-capacity-v1] [--validator-timeout-ms N]\n"
              << "  bind bind GRAPH-or-SNAPSHOT.json --path JSON --value JSON --expect REV [--validator ID]\n"
              << "  bind run GRAPH.json [--args '{\"port\":value}'] [--entry ID] [--budget N] [--max-frames N]\n"
              << "      [--scheduler] [--cells JSON] [--post JSON] [--cancel JSON] [--until MS] [--max-turns N] [--revision N] [--quantum N] [--allow-host builtin-c|stdlib-local|stdlib-cpp] [--allow-callback builtin-c.i64] [--stdlib-input PATH --stdlib-output NEW_PATH]\n"
              << "  bind compile GRAPH.json OUTPUT [--source-root DIR] [--cc g++] [--max-frames N] [--scheduler]\n"
              << "  Protected snapshots require explicit --validator ID when read or edited; use --expect-store ID to pin identity.\n";
}
}

int main(int argc,char** argv) {
    if(argc<3) {usage();return 2;}
    std::size_t completed_steps=0;
    try {
        const std::string requested_mode=argv[1];
        const bool ir_input=requested_mode=="run-ir"||requested_mode=="compile-ir";
        const std::string mode=requested_mode=="run-ir"?"run":requested_mode=="compile-ir"?"compile":requested_mode;
        if(mode!="check"&&mode!="translate"&&mode!="run"&&mode!="compile"&&mode!="link"&&mode!="snapshot"&&mode!="bind"&&mode!="map")
            throw bind::Error("E_INPUT","unknown command");
        const fs::path graph_path=argv[2];
        // Extract trusted host validator options only from option positions,
        // never from a graph, protected receipt, output path or another flag's
        // literal value. The remaining mode parser retains its exact contract.
        std::optional<std::string> validator_id,expected_store_id;std::optional<std::size_t> validator_timeout;
        std::vector<char*> remaining;
        const int start=mode=="compile"?std::min(argc,4):3;
        for(int i=0;i<start;++i)remaining.push_back(argv[i]);
        for(int i=start;i<argc;){
            const std::string option=argv[i];
            if(option=="--scheduler"){remaining.push_back(argv[i++]);continue;}
            if(option=="--validator"||option=="--validator-timeout-ms"||option=="--expect-store"){
                if(mode=="link"||ir_input||i+1>=argc)throw bind::Error("E_INPUT","invalid validator option");
                const std::string arg=argv[i+1];i+=2;
                if(option=="--validator"){
                    if(validator_id||arg.empty())throw bind::Error("E_INPUT","duplicate or empty validator identity");
                    validator_id=arg;
                }else if(option=="--expect-store"){
                    if(expected_store_id||arg.empty())throw bind::Error("E_INPUT","duplicate or empty expected store identity");
                    expected_store_id=arg;
                }else{
                    if(validator_timeout)throw bind::Error("E_INPUT","duplicate validator timeout");
                    validator_timeout=budget_from(arg);
                    if(*validator_timeout>60000)throw bind::Error("E_INPUT","validator timeout exceeds 60000ms");
                }
            }else{
                remaining.push_back(argv[i++]);
                if(i<argc)remaining.push_back(argv[i++]);
            }
        }
        if(validator_timeout&&!validator_id)throw bind::Error("E_INPUT","validator timeout requires --validator");
        bind::ValidatorPolicy validator;
        if(validator_id)validator=bind::registered_validator(*validator_id,std::chrono::milliseconds(validator_timeout.value_or(5000)));
        argc=static_cast<int>(remaining.size());remaining.push_back(nullptr);argv=remaining.data();
        // All modes use the same frontend and exact lowered Program.
        // No backend receives source JSON to interpret directly.
        const auto load_start=Clock::now();
        auto parsed=bind::parse(read_text(graph_path));
        const auto load_done=Clock::now();
        if(mode=="link") {
            if(argc!=3)throw bind::Error("E_INPUT","link accepts only the local bundle path");
            auto linked=bind::link_bundle(parsed);
            emit({{"ok",true},{"status","linked"},{"graph",std::move(linked)}});
            return 0;
        }
        if(!ir_input&&parsed.is_object()&&parsed.contains("schema")&&parsed.at("schema")==Json("bind-bundle-v1")){
            if(mode=="snapshot"||mode=="bind")
                throw bind::Error("E_INPUT","package bundle is authoritative; edit its source package and relink, not a flattened projection");
            parsed=bind::link_bundle(parsed);
        }
        std::unique_ptr<bind::VersionStore> store;
        const bool snapshot_input=!ir_input&&parsed.is_object()&&
            (parsed.contains("transport_hash")||parsed.contains("overlays")||parsed.contains("store_id"));
        if(expected_store_id&&!snapshot_input)throw bind::Error("E_INPUT","--expect-store requires an existing snapshot envelope");
        if(snapshot_input)store=bind::VersionStore::restore_snapshot(parsed,validator,{},expected_store_id);
        if(!store&&validator_id)store=std::make_unique<bind::VersionStore>(parsed,validator);
        auto emit_checked=[&](Obj result){
            if(store){
                auto receipt=store->validation_receipt();
                if(!receipt.is_null())result.emplace("validation",std::move(receipt));
            }
            emit(std::move(result));
        };
        if(mode=="snapshot"||mode=="bind"){
            if(!store)store=std::make_unique<bind::VersionStore>(parsed,validator);
            if(mode=="snapshot"){
                if(argc!=3)throw bind::Error("E_INPUT","snapshot accepts only graph/snapshot path");
            }else{
                std::optional<Json> path,value;std::optional<uint64_t> expected;
                for(int i=3;i<argc;++i){
                    const std::string option=argv[i];
                    if(i+1>=argc)throw bind::Error("E_INPUT","missing bind option value");
                    const std::string arg=argv[++i];
                    if(option=="--path"&&!path)path=bind::parse(arg);
                    else if(option=="--value"&&!value)value=bind::parse(arg);
                    else if(option=="--expect"&&!expected)expected=budget_from(arg);
                    else throw bind::Error("E_INPUT","unknown or duplicated bind option: "+option);
                }
                if(!path||!path->is_array()||!value||!expected)
                    throw bind::Error("E_INPUT","bind requires --path JSON array, --value JSON, --expect REV");
                store->bind(path->as_array(),*value,*expected);
            }
            emit_checked({{"ok",true},{"status",mode=="bind"?"bound":"snapshot"},{"snapshot",store->export_snapshot()}});
            return 0;
        }
        const uint64_t input_revision=store?store->current():1;
        // A target compiled by Bind enters the independent IR transport
        // verifier directly. Neither stage0 lower nor link_bundle may handle
        // that input, even on failure.
        std::shared_ptr<const bind::Program> program;
        if(ir_input)program=std::make_shared<const bind::Program>(bind::load_selfhost_ir(parsed));
        else if(store)program=store->pin().program;
        else program=std::make_shared<const bind::Program>(bind::lower(parsed));
        const auto lower_done=Clock::now();
        parsed=Json(); // runtime never needs the source AST after verified lowering
        const std::string entry=program->functions.at(program->entry).id;
        if(mode=="check") {
            if(argc!=3)throw bind::Error("E_INPUT","check accepts only the graph path");
            emit_checked({{"ok",true},{"status","checked"},{"functions",count64(program->functions.size())},{"entry",entry}});
            return 0;
        }
        if(mode=="translate"||mode=="map") {
            if(argc!=3)throw bind::Error("E_INPUT","translate accepts only the graph path");
            emit_checked({{"ok",true},{"status","translated"},{"entry",entry},{"ir",bind::describe(*program)}});
            return 0;
        }
        if(mode=="run") {
            std::string arguments="{}",target=entry,initial_cells="{}",posts="[]",cancels="[]";
            std::size_t budget=10'000'000, max_frames=65'536,max_turns=10'000'000;
            bool scheduled=false,builtin_c=false,builtin_callback=false,stdlib_local=false,stdlib_cpp=false;
            std::optional<std::string> stdlib_input,stdlib_output;
            uint64_t revision=input_revision,quantum=1;
            std::optional<int64_t> until;
            for(int i=3;i<argc;i++) {
                const std::string opt=argv[i];
                if(opt=="--scheduler"){scheduled=true;continue;}
                if(i+1>=argc)throw bind::Error("E_INPUT","missing option value: "+opt);
                const std::string value=argv[++i];
                if(opt=="--allow-host"){
                    if(ir_input)throw bind::Error("E_INPUT","pure checked IR cannot grant host effects");
                    if(value=="builtin-c"&&!builtin_c)builtin_c=true;
                    else if(value=="stdlib-local"&&!stdlib_local)stdlib_local=true;
                    else if(value=="stdlib-cpp"&&!stdlib_cpp)stdlib_cpp=true;
                    else throw bind::Error("E_INPUT","unknown or repeated host capability grant");
                }
                else if(opt=="--stdlib-input"&&!stdlib_input)stdlib_input=value;
                else if(opt=="--stdlib-output"&&!stdlib_output)stdlib_output=value;
                else if(opt=="--allow-callback"){if(ir_input||value!="builtin-c.i64"||builtin_callback)throw bind::Error("E_INPUT","unknown or repeated callback grant");builtin_callback=true;scheduled=true;}
                else if(opt=="--args")arguments=value;
                else if(opt=="--args-file")arguments=read_text(value);
                else if(opt=="--entry")target=value;
                else if(opt=="--budget")budget=budget_from(value);
                else if(opt=="--max-frames") {
                    max_frames=budget_from(value);
                    if(max_frames>65'536)throw bind::Error("E_INPUT","max-frames exceeds VM limit 65536");
                }
                else if(opt=="--cells"){initial_cells=value;scheduled=true;}
                else if(opt=="--post"){posts=value;scheduled=true;}
                else if(opt=="--cancel"){cancels=value;scheduled=true;}
                else if(opt=="--revision"){revision=budget_from(value);if(store&&revision!=input_revision)throw bind::Error("E_VERSION","snapshot revision mismatch");}
                else if(opt=="--quantum"){quantum=budget_from(value);if(quantum>65536)throw bind::Error("E_INPUT","quantum exceeds 65536");scheduled=true;}
                else if(opt=="--until"){until=nonnegative(value);scheduled=true;}
                else if(opt=="--max-turns"){max_turns=budget_from(value);scheduled=true;}
                else throw bind::Error("E_INPUT","unknown run option: "+opt);
            }
            const auto args_start=Clock::now();
            const Json transport=bind::parse(arguments);
            if(!transport.is_object())throw bind::Error("E_INPUT","--args must be a JSON object of stable parameter IDs");
            bind::Arguments args;
            for(const auto& [port,value]:transport.as_object())args.emplace(port,bind::from_json(value));
            const auto args_done=Clock::now();
            auto hosts=bind::make_cli_hosts(builtin_c,stdlib_local,stdlib_cpp,stdlib_input,stdlib_output);
            if(scheduled) {
                // Explicit native cooperative scheduler around the same
                // lowered bytecode. This is not a fallback from a failed VM
                // execution, and it is not the real OS-thread worker API.
                const auto input=bind::parse(initial_cells), events=bind::parse(posts), cancel_events=bind::parse(cancels);
                if(!input.is_object()||!events.is_array()||!cancel_events.is_array())throw bind::Error("E_INPUT","--cells object, --post and --cancel arrays required");
                bind::sched::Scheduler scheduler(program,bind::Limits{budget,max_frames},nullptr,revision,{},quantum,hosts);
                if(builtin_callback)bind::sched::grant_builtin_callback(scheduler);
                for(const auto& [key,value]:input.as_object())
                    scheduler.cells().create(key,bind::from_json(value));
                const auto ctx=scheduler.submit(target,args);
                for(const auto& event:events.as_array()) {
                    if(!event.is_object()||!event.contains("event")||!event.at("event").is_text()||!event.contains("value"))
                        throw bind::Error("E_INPUT","invalid root event envelope");
                    for(const auto& [key,_]:event.as_object())
                        if(key!="event"&&key!="value"&&key!="delay"&&key!="priority"&&key!="allow_expired")
                            throw bind::Error("E_INPUT","unknown root event field: "+key);
                    int64_t delay=0,priority=5;bool allow=false;
                    if(event.contains("delay")) {
                        if(!event.at("delay").is_int()||event.at("delay").as_int()<0)throw bind::Error("E_INPUT","invalid event delay");
                        delay=event.at("delay").as_int();
                    }
                    if(event.contains("priority")) {
                        if(!event.at("priority").is_int())throw bind::Error("E_INPUT","invalid event priority");
                        priority=event.at("priority").as_int();
                    }
                    if(priority<std::numeric_limits<int>::min()||priority>std::numeric_limits<int>::max())
                        throw bind::Error("E_INPUT","event priority out of range");
                    if(event.contains("allow_expired")) {
                        if(!event.at("allow_expired").is_bool())throw bind::Error("E_INPUT","allow_expired must be bool");
                        allow=event.at("allow_expired").as_bool();
                    }
                    scheduler.post(ctx,event.at("event").as_text(),bind::from_json(event.at("value")),delay,static_cast<int>(priority),allow);
                }
                for(const auto& event:cancel_events.as_array()) {
                    if(!event.is_object()||!event.contains("delay")||!event.at("delay").is_int()||event.at("delay").as_int()<0)
                        throw bind::Error("E_INPUT","invalid cancel event delay");
                    for(const auto& [key,_]:event.as_object())if(key!="delay"&&key!="priority")
                        throw bind::Error("E_INPUT","unknown cancel event field: "+key);
                    int64_t priority=0;
                    if(event.contains("priority")){
                        if(!event.at("priority").is_int())throw bind::Error("E_INPUT","invalid cancel priority");
                        priority=event.at("priority").as_int();
                        if(priority<std::numeric_limits<int>::min()||priority>std::numeric_limits<int>::max())
                            throw bind::Error("E_INPUT","cancel priority out of range");
                    }
                    scheduler.cancel_at(ctx,event.at("delay").as_int(),static_cast<int>(priority));
                }
                const auto prepare_done=Clock::now();
                const auto execution=scheduler.run(until,max_turns);
                const auto execute_done=Clock::now();
                auto row=scheduler.result(ctx);
                Obj cells;
                for(const auto& [key,_]:input.as_object())cells.emplace(key,bind::inspect_value(scheduler.cells().read(key)));
                const bool returned=row.contains("status")&&row.at("status").as_text()=="returned";
                Obj result{{"ok",returned},{"mode","native_scheduler"},{"context",count64(ctx)},{"outcome",row},
                           {"execution",execution},{"quantum",int64_t(quantum)},{"events",scheduler.events()},{"late_events",scheduler.late_events()},
                           {"commits",scheduler.commit_receipts()},{"cells",std::move(cells)},
                           {"timing_ns",Obj{{"load_source",nanos(load_start,load_done)},{ir_input?"verify_ir":"lower",nanos(load_done,lower_done)},
                                            {"load_args",nanos(args_start,args_done)},{"prepare_scheduler",nanos(args_done,prepare_done)},
                                            {"execute",nanos(prepare_done,execute_done)}}}};
                if(returned)result.emplace("value",bind::to_json(scheduler.value(ctx)));
                else if(row.contains("error")&&row.at("error").is_object()&&row.at("error").contains("code"))
                    result.emplace("code",row.at("error").at("code"));
                else result.emplace("code","E_INCOMPLETE");
                auto callback=scheduler.callback_stats();
                if(builtin_callback||callback.contains("last_failure"))result.emplace("callback",std::move(callback));
                if(builtin_callback){
                    result.emplace("callback_provider",Obj{{"package","BindEvent"},{"version","1"},{"abi","bind-c-v1"},
                        {"object_sha256",bind::trusted_event_provider_sha256()},{"granted",true}});
                }
                emit_checked(std::move(result));return returned?0:1;
            }
            bind::VM vm(program,bind::Limits{budget,max_frames},nullptr,revision,{}, {},hosts);
            const auto prepare_done=Clock::now();
            try {
                auto result=vm.call(target,args);
                const auto execute_done=Clock::now();
                completed_steps=vm.steps();
                emit_checked({{"ok",true},{"value",bind::to_json(result)},{"steps",count64(completed_steps)},
                      {"mode",ir_input?"loaded_ir_vm":"lowered_vm"},{"revision",int64_t(revision)},{"peak_frames",count64(vm.peak_frames())},
                      {"reason",vm.exit_reason()},{"timing_ns",Obj{
                          {"load_source",nanos(load_start,load_done)},{ir_input?"verify_ir":"lower",nanos(load_done,lower_done)},
                          {"load_args",nanos(args_start,args_done)},{"prepare_vm",nanos(args_done,prepare_done)},
                          {"execute",nanos(prepare_done,execute_done)}}}});
                return 0;
            } catch(...) {completed_steps=vm.steps();throw;}
        }
        if(argc<4)throw bind::Error("E_INPUT","compile requires a new output path");
        const fs::path output=argv[3];
        fs::path source_root=executable_root(argv[0]);
        std::string compiler="g++";
        uint32_t max_frames=bind::AOT_DEFAULT_FRAMES;
        bool async_compile=false;
        for(int i=4;i<argc;i++) {
            const std::string opt=argv[i];
            if(opt=="--scheduler"){async_compile=true;continue;}
            if(i+1>=argc)throw bind::Error("E_INPUT","missing option value: "+opt);
            const std::string value=argv[++i];
            if(opt=="--source-root")source_root=value;
            else if(opt=="--cc")compiler=value;
            else if(opt=="--max-frames") {
                auto count=budget_from(value);
                if(count>bind::AOT_DEFAULT_FRAMES)throw bind::Error("E_INPUT","max-frames exceeds AOT safe limit");
                max_frames=static_cast<uint32_t>(count);
            }
            else throw bind::Error("E_INPUT","unknown compile option: "+opt);
        }
        if(fs::exists(output))throw bind::Error("E_IO","output already exists; refusing overwrite");
        const auto build_start=Clock::now();
        if(async_compile)bind::build_async_aot(*program,output.string(),(source_root/"include").string(),(source_root/"src").string(),compiler,max_frames);
        else bind::build_aot(*program,output.string(),(source_root/"include").string(),(source_root/"src").string(),compiler,max_frames);
        const auto build_done=Clock::now();
        std::ifstream compiled(output,std::ios::binary);
        char magic[4]{};
        compiled.read(magic,4);
        if(compiled.gcount()!=4 || magic[0]!=char(0x7f)||magic[1]!='E'||magic[2]!='L'||magic[3]!='F')
            throw bind::Error("E_AOT","compiler did not produce an ELF artifact");
        Obj compiled_result{{"ok",true},{"status","compiled"},{"mode",async_compile?"native_async_aot":"native_aot"},{"format","ELF"},
              {"output",output.string()},{"bytes",count64(fs::file_size(output))},{"entry",entry},
              {"trusted_c_provider_sha256",bind::trusted_c_provider_sha256()},
              {"trusted_event_provider_sha256",bind::trusted_event_provider_sha256()},
              {"source_revision",int64_t(input_revision)},
              {"source_snapshot_hash",store?store->export_snapshot().at("transport_hash"):Json()},
              {"timing_ns",Obj{{"load_source",nanos(load_start,load_done)},{ir_input?"verify_ir":"lower",nanos(load_done,lower_done)},
                              {"build_native",nanos(build_start,build_done)}}}};
        if(ir_input)compiled_result.emplace("source_kind","verified_selfhost_ir");
        emit_checked(std::move(compiled_result));
        return 0;
    } catch(const bind::Trap& e) {
        emit({{"ok",false},{"code",e.code},{"message",std::string(e.what())},{"path",e.path},
              {"steps",count64(e.steps)}});
        return 1;
    } catch(const bind::Error& e) {
        emit({{"ok",false},{"code",e.code},{"message",std::string(e.what())},{"path",e.path},
              {"steps",count64(completed_steps)}});
        return 1;
    } catch(const std::exception& e) {
        emit({{"ok",false},{"code","E_HOST"},{"message",std::string(e.what())},{"path","$"},
              {"steps",count64(completed_steps)}});
        return 1;
    }
}
