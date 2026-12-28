#include "ffi.hpp"
#include "versions.hpp"
#include "digest.hpp"
#include "vm.hpp"
#include "scheduler.hpp"
#include <fstream>
#include <iostream>
#include <sstream>
#include <thread>

using namespace bind;
namespace{
void check(bool ok,const char* msg){if(!ok)throw std::runtime_error(msg);}
template<class F> void expect(F&& f,const char* code){
    try{f();}catch(const Error& exc){if(exc.code!=code)throw std::runtime_error(std::string("expected ")+code+", got "+exc.code+": "+exc.what());return;}
    throw std::runtime_error(std::string("expected error ")+code);
}
Json read_graph(const char* path="examples/bindc_demo.json"){
    std::ifstream f(path);if(!f)throw std::runtime_error("missing demo source");
    std::ostringstream s;s<<f.rdbuf();return parse(s.str());
}
Value result_expected(){
    return Value::record({{"sum",Value::i64(42)},{"pair",Value::record({{"x",Value::i64(12)},{"y",Value::i64(5)},{"enabled",Value::boolean(true)}})},{"reversed",Value::list({Value::i64(128),Value::i64(17),Value::i64(255),Value::i64(0)})},{"counter",Value::i64(15)}});
}
const Import& imp(const Program& p,const std::string& name){return p.imports.at(p.by_import.at(name));}
extern "C" int oversize_adapter(const BindCArg*,size_t,BindCResult* r){r->size=r->capacity+1;return BC_OK;}
void ffi_test(){
    auto graph=read_graph();auto program=std::make_shared<const Program>(lower(graph));
    auto atomic=graph;
    auto& body=atomic.at("defs").at("demo").at("body").as_array();
    body[0]=Json::Object{{"op","atomic"},{"body",Json::Array{body[0]}}};
    expect([&]{(void)lower(atomic);},"E_ATOMIC");
    // Actual same graph through VM and scheduler using statically linked C object.
    auto host=HostRegistry::with_builtin_c();
    {
        VM vm(program);
        expect([&]{vm.call();},"E_FFI_DENIED");
    }
    {
        VM vm(program);
        vm.start();check(vm.run_slice()==VMState::Paused&&vm.pause().kind==PauseKind::ForeignCall,"expected genuine foreign boundary");
        vm.resume(Value::i64(999));
        check(vm.state()==VMState::Failed&&vm.trap()->code=="E_FFI_DENIED","counterfeit resume accepted");
    }
    {
        VM vm(program,Limits{}, {},1,{}, {},host);
        check(vm.call()==result_expected(),"native VM BindC result mismatch");
        check(bind_builtin_c_live_counters()==0,"explicit handle release failed");
        vm.release_result();check(vm.collect().live==0,"released capability resource row retained");
    }
    {
        sched::Scheduler scheduler(program,Limits{}, {},1,{},1,host);
        auto actual=scheduler.call();check(actual==result_expected(),"native scheduler BindC result mismatch");
        check(bind_builtin_c_live_counters()==0,"scheduler resource leak");
    }
    // Manifest/port mismatch, explicit capability deny. No source symbol/address lookup.
    Heap heap;
    auto wrong=imp(*program,"c.add");wrong.version="2";
    expect([&]{host->require_import(wrong);},"E_FFI_DENIED");
    wrong=imp(*program,"c.add");wrong.abi="wrong";
    expect([&]{host->require_import(wrong);},"E_FFI_ABI");
    wrong=imp(*program,"c.add");wrong.param_types[0]=Json("bool");
    expect([&]{host->require_import(wrong);},"E_FFI_SIGNATURE");
    {auto m=bind_builtin_c_v1;m.arg_size--;HostRegistry registry;
     expect([&]{registry.grant(m,{"i64_add"});},"E_FFI_ABI");}
    {HostRegistry limited;limited.grant(bind_builtin_c_v1,{"i64_add"});
     expect([&]{limited.require_import(imp(*program,"c.new"));},"E_FFI_DENIED");}
    expect([&]{host->invoke(imp(*program,"c.add"),{{"a",Value::i64(INT64_MAX)},{"b",Value::i64(1)}},heap);},"E_OVERFLOW");
    expect([&]{host->invoke(imp(*program,"c.reverse"),{{"bytes",Value::list({Value::i64(256)})}},heap);},"E_FFI_BOUNDS");
    expect([&]{host->invoke(imp(*program,"c.reverse"),{{"bytes",Value::list(Value::List(65537,Value::i64(1)))}},heap);},"E_FFI_BOUNDS");
    expect([&]{host->invoke(imp(*program,"c.pair"),{{"value",Value::record({{"x",Value::i64(7)},{"y",Value::i64(5)},{"enabled",Value::i64(1)}})}},heap);},"E_FFI_TYPE");
    // Native resource lifetime is measured at actual C allocation/free sites.
    auto handle=host->invoke(imp(*program,"c.new"),{{"initial",Value::i64(4)}},heap);
    check(handle.kind()==ValueKind::Ref&&heap.resource_type(handle.as_ref())=="BindC.Counter"&&bind_builtin_c_live_counters()==1,"opaque resource identity/allocation");
    auto other=HostRegistry::with_builtin_c();
    expect([&]{other->invoke(imp(*program,"c.bump"),{{"handle",handle},{"delta",Value::i64(4)}},heap);},"E_FFI_HANDLE");
    expect([&]{host->invoke(imp(*program,"c.bump"),{{"handle",Value::i64(1)},{"delta",Value::i64(4)}},heap);},"E_FFI_HANDLE");
    check(host->invoke(imp(*program,"c.bump"),{{"handle",handle},{"delta",Value::i64(3)}},heap).as_i64()==7,"C handle actual mutation");
    host->invoke(imp(*program,"c.close"),{{"handle",handle}},heap);
    check(bind_builtin_c_live_counters()==0,"actual explicit C free");
    expect([&]{host->invoke(imp(*program,"c.close"),{{"handle",handle}},heap);},"E_FFI_HANDLE");
    expect([&]{host->invoke(imp(*program,"c.bump"),{{"handle",handle},{"delta",Value::i64(4)}},heap);},"E_FFI_HANDLE");
    auto leaked=host->invoke(imp(*program,"c.new"),{{"initial",Value::i64(9)}},heap);
    check(bind_builtin_c_live_counters()==1,"second actual C allocation");
    heap.collect();check(bind_builtin_c_live_counters()==0&&!heap.alive(leaked.as_ref()),"logical GC invokes actual C free");
    // A malicious/buggy but trusted adapter reporting an oversized result
    // without writing it cannot trigger a host out-of-bounds read.
    const BindCOperation op={"bad",0,nullptr,{BC_BYTES,nullptr,4},0,oversize_adapter};
    auto malformed=bind_builtin_c_v1;malformed.package="TestBad";malformed.layout_count=0;malformed.layouts=nullptr;
    malformed.resource_count=0;malformed.resources=nullptr;malformed.operation_count=1;malformed.operations=&op;
    HostRegistry bad;bad.grant(malformed,{"bad"});
    Import badimp;badimp.package="TestBad";badimp.version="1";badimp.operation="bad";badimp.abi="bind-c-v1";badimp.returns=Json::Object{{"list","i64"}};
    expect([&]{bad.invoke(badimp,{},heap);},"E_FFI_ABI");
    std::cout<<"BindC 6-op VM/Scheduler exact result, explicit grant, ABI/signature/range/handle/output bounds, C allocation=free checked\n";
}
void version_test(){
    check(sha256_bytes("")=="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","SHA empty");
    check(sha256_bytes("abc")=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","SHA abc");
    auto source=read_graph();
    VersionStore s(source);
    auto old=s.pin();
    Json::Array delta={"defs","demo","body",0,"value","args",0,"value","value"};
    auto rev=s.bind(delta,41,1);
    check(rev==2,"new version");
    auto snapshot=s.export_snapshot(rev);
    auto revived=VersionStore::restore_snapshot(snapshot);
    check(revived->current()==rev&&*revived->pin().graph==*s.pin().graph,"restored graph/version mismatch");
    auto tamper=snapshot;tamper.at("base").at("entry")=Json("tampered");
    expect([&]{VersionStore::restore_snapshot(tamper);},"E_VERSION");
    auto newer=revived->bind(delta,Json(),rev);
    check(*revived->pin(newer).graph==source,"recovered exact null unbind failed");
    expect([&]{s.bind(Json::Array{"imports","c.add","version"},"2",rev);},"E_VERSION");
    check(s.current()==rev,"incompatible import changed head");
    auto host=HostRegistry::with_builtin_c();
    auto pins=revived->pin();
    VM vm(pins.program,Limits{}, {},pins.revision,{}, {},host);
    check(vm.call()==result_expected(),"restored version actual VM behavior");
    old={};check(s.collect().reclaimed==1,"old version not collectible");
    std::cout<<"SHA-256, immutable snapshot restore, transport tamper rejection, old revision GC, import version change reject\n";
}
}
int main(int argc,char**argv){
    try{
        if(argc==3&&std::string(argv[1])=="--export"){
            VersionStore s(read_graph());s.bind(Json::Array{"defs","demo","body",0,"value","args",0,"value","value"},41,1);
            std::ofstream f(argv[2],std::ios::binary|std::ios::trunc);f<<dump(s.export_snapshot());f.close();check(bool(f),"snapshot write failed");
            std::cout<<"exported revision 2\n";return 0;
        }
        if(argc==3&&std::string(argv[1])=="--restore"){
            auto s=VersionStore::restore_snapshot(read_graph(argv[2]));auto p=s->pin();
            auto h=HostRegistry::with_builtin_c();VM vm(p.program,Limits{}, {},p.revision,{}, {},h);
            auto result=vm.call();check(result.as_record().at("sum").as_i64()==43&&p.revision==2,"restart pinned version mismatch");
            s->bind(Json::Array{"defs","demo","body",0,"value","args",0,"value","value"},Json(),2);
            auto q=s->pin();VM second(q.program,Limits{}, {},q.revision,{}, {},h);
            check(second.call()==result_expected(),"restart unbind did not expose base");
            std::cout<<"restored revision 2 actual sum43, unbind revision3 actual sum42\n";return 0;
        }
        ffi_test();version_test();return 0;
    }catch(const Error& e){std::cerr<<e.code<<": "<<e.what()<<" at "<<e.path<<'\n';return 1;}
    catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
