// Standalone integration of checked source -> native VM bytecode, plus
// actual old VR graph fixtures (argument: path to their examples directory).
#include "vm.hpp"
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

using namespace bind;
using J=Json;
using O=Json::Object;
using A=Json::Array;
namespace {
unsigned checks=0;
void expect(bool b,const char* what){++checks;if(!b)throw std::runtime_error(what);}
J c(J x){return O{{"op","const"},{"value",std::move(x)}};}
J r(std::string x){return O{{"op","ref"},{"id",std::move(x)}};}
J prim(std::string name,A args){return O{{"op","prim"},{"name",std::move(name)},{"args",std::move(args)}};}
J b(std::string name,J x){return O{{"op","bind"},{"target",std::move(name)},{"value",std::move(x)}};}
J finish(J x){return O{{"op","end"},{"value",std::move(x)}};}
J edge(std::string name,J x){return O{{"port",std::move(name)},{"value",std::move(x)}};}
J call(std::string target,A edges){return O{{"op","call"},{"target",std::move(target)},{"args",std::move(edges)}};}
J invoke(J x,A edges){return O{{"op","invoke"},{"value",std::move(x)},{"args",std::move(edges)}};}
J closure(std::string target,A edges){return O{{"op","closure"},{"target",std::move(target)},{"captures",std::move(edges)}};}
J fn(O params,J returns,A body){return O{{"params",std::move(params)},{"returns",std::move(returns)},{"body",std::move(body)}};}
J graph(O defs,std::string entry="main"){return O{{"schema",1},{"entry",std::move(entry)},{"defs",std::move(defs)}};}
std::shared_ptr<const Program> checked(J j){return std::make_shared<const Program>(lower(j));}
std::shared_ptr<const Program> file(std::string path){
    std::ifstream f(path);std::stringstream s;s<<f.rdbuf();if(!f)throw std::runtime_error(path);
    return checked(parse(s.str()));
}
template<class F> void trap(F test,std::string code){
    try{test();throw std::runtime_error("expected trap "+code);}
    catch(const Trap& e){expect(e.code==code,("expected "+code+", got "+e.code+": "+e.what()).c_str());}
}
void primitive_tests(){
    auto g=graph({
        {"main",fn({}, "i64",{finish(call("difference",{edge("right",c(2)),edge("left",c(7))}))})},
        {"difference",fn({{"left","i64"},{"right","i64"}},"i64",{finish(prim("sub",{r("left"),r("right")}))})},
        {"short",fn({}, "bool",{finish(prim("or",{c(true),prim("eq",{prim("div",{c(1),c(0)}),c(0)})}))})},
        {"negative",fn({}, "any",{finish(O{{"op","list"},{"items",A{prim("div",{c(-7),c(3)}),prim("mod",{c(-7),c(3)})}}})})},
        {"overflow",fn({}, "i64",{finish(prim("mul",{c(INT64_MAX),c(2)}))})},
        {"mod",fn({}, "i64",{finish(prim("mod",{c(INT64_MIN),c(-1)}))})},
        {"division",fn({}, "i64",{finish(prim("div",{c(INT64_MIN),c(-1)}))})},
        {"divzero",fn({}, "i64",{finish(prim("div",{c(3),c(0)}))})},
        {"bounds",fn({}, "i64",{finish(prim("get",{c(A{1}),c(-1)}))})},
        {"unicode",fn({}, "i64",{finish(prim("len",{c("a😃中") }))})},
        {"badbool",fn({{"x","any"}}, "bool",{finish(prim("not",{r("x")}))})}
    });
    VM vm(checked(g));
    expect(vm.call().as_i64()==5,"stable slot mapping failed");
    expect(vm.call("short").as_bool(),"short-circuit must not run division trap");
    expect(to_json(vm.call("negative"))==J(A{-2,-1}),"truncating signed div/mod");
    expect(vm.call("mod").as_i64()==0,"MIN mod -1 is zero");
    expect(vm.call("unicode").as_i64()==3,"text length is Unicode codepoints");
    trap([&]{vm.call("overflow");},"E_OVERFLOW");
    expect(vm.trap()->steps==vm.steps()&&vm.trap()->path.find("/value")!=std::string::npos,"trap location/count");
    trap([&]{vm.call("division");},"E_OVERFLOW");
    trap([&]{vm.call("divzero");},"E_DIV_ZERO");
    trap([&]{vm.call("bounds");},"E_BOUNDS");
    trap([&]{vm.call("badbool",{{"x",Value::i64(1)}});},"E_TYPE");
    trap([&]{vm.call("difference",{{"left",Value::i64(1)}});},"E_BIND");
    trap([&]{vm.call("difference",{{"left",Value::boolean(true)},{"right",Value::i64(1)}});},"E_TYPE");
    auto bad=graph({
        {"main",fn({}, "i64",{finish(call("difference",{edge("right",prim("get",{c(A{1}),c(5)})),
                                                     edge("left",prim("div",{c(1),c(0)}))}))})},
        {"difference",fn({{"left","i64"},{"right","i64"}},"i64",{finish(prim("sub",{r("left"),r("right")}))})}
    });
    VM other(checked(bad));trap([&]{other.call();},"E_BOUNDS");
    auto& args=bad.at("defs").at("main").at("body").as_array()[0].at("value").at("args").as_array();
    std::swap(args[0],args[1]);
    VM reversed(checked(bad));trap([&]{reversed.call();},"E_DIV_ZERO");
}
void closure_and_resource_tests(){
    auto source=graph({
        {"main",fn({}, "any",{
            b("x",c(1)),
            b("f",closure("inc",{edge("x",r("x"))})),
            b("a",invoke(r("f"),{})),
            b("x",c(10)),
            b("b",invoke(r("f"),{})),
            b("x",J(nullptr)),b("x",c(50)),
            b("z",invoke(r("f"),{})),
            finish(O{{"op","list"},{"items",A{r("a"),r("b"),r("z"),r("x")}}})
        })},
        {"inc",fn({{"x","i64"}}, "i64",{b("x",prim("add",{r("x"),c(1)})),finish(r("x"))})},
        {"identity",fn({{"a","any"}}, "any",{finish(r("a"))})}
    });
    VM vm(checked(source));
    expect(to_json(vm.call())==J(A{2,11,12,50}),"binding alias/rebind/unbind independence failed");
    vm.release_result();expect(vm.collect().live==0,"closure/capture not collected");
    Value dag=Value::i64(0);
    for(int i=0;i<30;++i)dag=Value::list({dag,dag});
    trap([&]{vm.call("identity",{{"a",dag}});},"E_RESOURCE");
    trap([&]{vm.call("identity",{{"a",Value::text(std::string("\xED\xA0\x80",3))}});},"E_TYPE");
    VM limited(checked(source),Limits{1,100});trap([&]{limited.call();},"E_BUDGET");
}
// This small hand-written native continuation is an ABI unit test, not
// evidence of generated-AOT functionality (covered by the emitter suite).
void native_add(NativeFrame& f){
    switch(f.pc()){case 0:goto L0;case 1:goto L1;case 2:goto L2;case 3:goto L3;
                   default:throw Error("E_RUNTIME","invalid native resume PC");}
L0: if(!f.tick(1,"$/defs/main/body/0/value/args/0"))return;
    f.push(Value::i64(20));
L1: if(!f.tick(2,"$/defs/main/body/0/value/args/1"))return;
    f.push(Value::i64(22));
L2: if(!f.tick(3,"$/defs/main/body/0/value"))return;
    {auto right=f.pop(),left=f.pop();f.push(checked_binary(Prim::Add,left,right));}
L3: if(!f.tick(4,"$/defs/main/body/0"))return;
    f.end(0);
}
void native_kernel_tests(){
    const auto program=checked(graph({{"main",fn({}, "i64",{finish(prim("add",{c(20),c(22)}))})}}));
    VM vm(program);expect(vm.call().as_i64()==42,"bytecode control");
    auto code=std::make_shared<const NativeCode>(NativeCode{program,{native_add},{}});
    NativeResolver resolve=[code](const auto& p){return p.get()==code->program.get()?code:nullptr;};
    VM compiled(program,{},nullptr,1,{},resolve);
    expect(compiled.call().as_i64()==42&&compiled.steps()==vm.steps(),"native continuation result/steps");
    expect(compiled.native_regions()==1&&compiled.max_native_region_ticks()==4,"static region ran four instructions");
    compiled.start();expect(compiled.run_slice(1)==VMState::Ready,"native quantum pause");
    expect(compiled.run_slice(1)==VMState::Ready&&compiled.run_slice()==VMState::Returned,
           "resume translated region");
    expect(compiled.result().as_i64()==42&&compiled.native_regions()==3,"native resume exact result");
    VM limited(program,Limits{3,10},nullptr,1,{},resolve);
    trap([&]{limited.call();},"E_BUDGET");
    auto wrong=checked(graph({{"main",fn({}, "i64",{finish(c(9))})}}));
    VM denied(wrong,{},nullptr,2,{},resolve);trap([&]{denied.call();},"E_UNSUPPORTED");
}
void generic_tests(){
    auto poly=fn({{"a","T"},{"z","T"}},"T",{finish(r("a"))});
    poly.as_object().emplace("type_params",A{"T"});
    VM vm(checked(graph({{"main",fn({}, "i64",{finish(call("poly",{edge("z",c(2)),edge("a",c(1))}))})},{"poly",poly}})));
    expect(vm.call().as_i64()==1,"internal generic failed");
    expect(vm.call("poly",{{"a",Value::text("a")},{"z",Value::text("b")}}).as_text()=="a","generic text failed");
    trap([&]{vm.call("poly",{{"a",Value::text("a")},{"z",Value::i64(1)}});},"E_TYPE");
}
void dynamic_signature_tests(){
    auto required=O{{"closure",O{{"params",O{{"x","i64"}}},{"returns","i64"}}}};
    auto generic=fn({{"x","T"}}, "T",{finish(r("x"))});
    generic.as_object()["type_params"]=A{"T"};
    auto partial=fn({{"captured","T"},{"x","T"}}, "T",{finish(r("captured"))});
    partial.as_object()["type_params"]=A{"T"};
    auto consume=fn({{"f",required}}, "bool",{finish(c(true))});
    auto source=graph({
        {"main",fn({}, "any",{finish(c(true))})},
        {"consume",consume},
        {"text",fn({{"x","text"}},"text",{finish(r("x"))})},
        {"bad_return",fn({{"x","i64"}},"text",{finish(c("x"))})},
        {"integer",fn({{"x","i64"}},"i64",{finish(r("x"))})},
        {"generic",generic},{"partial",partial},
        {"make_text",fn({}, "any",{finish(closure("text",{}))})},
        {"make_bad_return",fn({}, "any",{finish(closure("bad_return",{}))})},
        {"make_integer",fn({}, "any",{finish(closure("integer",{}))})},
        {"make_generic",fn({}, "any",{finish(closure("generic",{}))})},
        {"make_partial_i",fn({}, "any",{finish(closure("partial",{edge("captured",c(4))}))})},
        {"make_partial_t",fn({}, "any",{finish(closure("partial",{edge("captured",c("bad"))}))})},
        {"identity",fn({{"a","any"}},"any",{finish(r("a"))})}
    });
    VM vm(checked(source));
    for(auto id:{"make_integer","make_generic","make_partial_i"}){
        auto value=vm.call(id);expect(vm.call("consume",{{"f",value}}).as_bool(),"valid dynamic closure rejected");
    }
    for(auto id:{"make_text","make_bad_return","make_partial_t"}){
        auto value=vm.call(id);trap([&]{vm.call("consume",{{"f",value}});},"E_TYPE");
    }
    // A reference is not any when a generic is inferred at a dynamic boundary.
    auto poly=fn({{"a","T"},{"b","T"}},"T",{finish(r("a"))});
    poly.as_object()["type_params"]=A{"T"};
    VM other(checked(graph({{"main",poly}})));
    auto cell=Value::ref(other.heap().allocate("cell",Value::i64(5)));
    trap([&]{other.call("",{{"a",cell},{"b",Value::text("bad")}});},"E_TYPE");
    auto c2=Value::ref(other.heap().allocate("cell",Value::i64(7)));
    expect(other.call("",{{"a",cell},{"b",c2}})==cell,"same generic cell type rejected");
    auto c3=Value::ref(other.heap().allocate("cell",Value::text("bad")));
    trap([&]{other.call("",{{"a",cell},{"b",c3}});},"E_TYPE");
    trap([&]{vm.call("identity",{{"a",cell}});},"E_HEAP");
}
void signature_resource_test(){
    // A small declared signature repeats T. Its dynamic witness is a
    // moderate record, but substituting every occurrence would exceed the
    // logical type budget. This is checked before each expanded copy.
    O repeated;
    for(int i=0;i<64;++i)repeated.emplace("member"+std::to_string(i),"T");
    auto signature=O{{"closure",O{{"params",O{{"x",O{{"record",std::move(repeated)}}}}},
                                  {"returns","bool"}}}};
    auto guarded=fn({{"a","T"},{"f",signature}},"bool",{finish(c(true))});
    guarded.as_object()["type_params"]=A{"T"};
    VM vm(checked(graph({
        {"main",fn({}, "any",{finish(closure("worker",{}))})},
        {"worker",fn({{"x","any"}},"bool",{finish(c(true))})},
        {"guarded",guarded}
    })));
    auto callable=vm.call();
    Value::Record value;
    for(int i=0;i<512;++i)value.emplace("key"+std::to_string(i),Value::i64(i));
    trap([&]{vm.call("guarded",{{"a",Value::record(value)},{"f",callable}});},"E_RESOURCE");
}
void atomic_checkpoint_tests(){
    auto g=checked(graph({{"main",fn({}, "i64",{
        O{{"op","atomic"},{"body",A{
            b("old",prim("cell_read",{c("counter")})),
            b("next",prim("add",{r("old"),c(1)})),
            b("written",prim("cell_write",{c("counter"),r("next")}))
        }}},finish(r("next"))})}}));
    VM vm(g);vm.start();vm.run_slice();
    expect(vm.pause().kind==PauseKind::AtomicBegin,"no begin pause");
    auto snapshot=vm.snapshot();vm.resume();vm.run_slice();
    expect(vm.pause().kind==PauseKind::CellRead,"no read pause");
    vm.resume(Value::i64(5));vm.run_slice();
    expect(vm.pause().kind==PauseKind::CellWrite&&vm.pause().args.at(1).as_i64()==6,"first tentative write");
    vm.resume(Value::boolean(true));vm.run_slice();
    expect(vm.pause().kind==PauseKind::AtomicEnd,"no commit pause");
    auto used=vm.steps();vm.restore(snapshot);vm.resume();vm.run_slice();
    expect(vm.pause().kind==PauseKind::CellRead&&vm.steps()>used,"retry did not resume or budget rewound");
    vm.resume(Value::i64(6));vm.run_slice();
    expect(vm.pause().args.at(1).as_i64()==7,"retry retained stale read");
    vm.resume(Value::boolean(true));vm.run_slice();vm.resume();
    expect(vm.run_slice()==VMState::Returned&&vm.result().as_i64()==7,"retry result");
}
void wait_tests(){
    auto p=checked(graph({{"main",fn({}, "any",{
        O{{"op","wait"},{"event","answer"},{"target","reply"},{"timeout",c(10)}},
        finish(r("reply"))})}}));
    VM vm(p);vm.start();
    while(vm.state()==VMState::Ready)vm.run_slice(1);
    expect(vm.state()==VMState::Paused&&vm.pause().kind==PauseKind::Wait&&vm.pause().text=="answer","wait boundary");
    expect(vm.pause().context==vm.root_context()&&vm.pause().args.at(0).as_i64()==10,"wait routing metadata");
    vm.resume(Value::record({{"status",Value::text("event")},{"value",Value::i64(42)}}));
    expect(vm.run_slice()==VMState::Returned,"resumed VM did not return");
    expect(vm.result().as_record().at("value").as_i64()==42,"resume value not installed");
    vm.start();vm.run_slice();vm.cancel();
    expect(vm.state()==VMState::Cancelled&&vm.active_contexts().empty(),"cancelled continuation still live");
}
void legacy_tests(const std::string& path){
    auto p=file(path+"/legacy_closures.json");
    VM vm(p);
    expect(to_json(vm.call("Demo"))==J(O{{"before",16},{"after",26}}),"legacy Demo differs");
    auto a=vm.call("Make",{{"initial",Value::i64(10)}}), b=vm.call("Make",{{"initial",Value::i64(100)}});
    auto f=a.as_record().at("f").as_ref(),g=b.as_record().at("f").as_ref();
    expect(vm.call_closure(f,{{"n",Value::i64(3)}}).as_i64()==16,"first closure");
    vm.call_closure(a.as_record().at("set").as_ref(),{{"value",Value::i64(20)}});
    expect(vm.call_closure(f,{{"n",Value::i64(3)}}).as_i64()==26,"closure capture updated");
    expect(vm.call_closure(g,{{"n",Value::i64(3)}}).as_i64()==106,"separate closure contaminated");
    vm.start_closure(f,{{"n",Value::i64(500)}});vm.run_slice(40);
    expect(vm.state()==VMState::Ready&&vm.active_contexts().size()>1,"not suspended inside call stack");
    vm.cancel();expect(vm.active_contexts().empty(),"cancel did not release stack");
    expect(vm.call_closure(g,{{"n",Value::i64(20)}}).as_i64()==310,"unrelated closure after cancellation");
    expect(vm.call_closure(f,{{"n",Value::i64(10000)}}).as_i64()==50005020,"deep recursive closure");
    expect(vm.peak_frames()>=10001,"depth did not exercise native explicit frames");
    auto retained=vm.collect({a,b});expect(retained.live>0,"explicit closure roots lost");
    vm.release_result();auto collected=vm.collect();
    expect(collected.live==0,"closure graph leaked");
    auto cell=vm.call("Box.make",{{"value",Value::text("abc")}});
    expect(vm.call("Box.get",{{"cell",cell}}).as_text()=="abc","generic cell type failed");
    auto ordinary=vm.call("List.map_plus",{{"n",Value::i64(2)},{"xs",from_json(A{1,2,3})}});
    expect(to_json(ordinary)==J(A{3,4,5}),"legacy list map");
    VM scan(file(path+"/legacy_scan.json"));
    auto result=scan.call("Scan",{{"input",from_json(A{A{"more","skip",O{{"fault","bad"}}},A{},A{"more","found"},O{{"fault","bad"}}})}});
    expect(to_json(result)==J(O{{"reason","ok"},{"value","found"}}),"scan early terminal success");
    result=scan.call("Scan",{{"input",from_json(A{A{"more",O{{"fault","read failed"}}}})}});
    expect(to_json(result)==J(O{{"reason","error"},{"value",O{{"fault","read failed"}}}}),"scan error payload");
    result=scan.call("Scan",{{"input",from_json(A{A{},A{"more"}})}});
    expect(to_json(result)==J(O{{"reason","ok"},{"value","not-found"}}),"scan not found");
    result=scan.call("Scan",{{"input",from_json(A{O{{"fault","row read"}}})}});
    expect(to_json(result)==J(O{{"reason","error"},{"value",O{{"fault","row read"}}}}),"scan malformed row");
    std::cout<<"legacy deep recursion: 10001+ frames; GC "<<collected.reclaimed<<" -> "<<collected.live<<" live\n";
}
}
int main(int argc,char** argv){
    try{
        primitive_tests();closure_and_resource_tests();native_kernel_tests();generic_tests();dynamic_signature_tests();signature_resource_test();atomic_checkpoint_tests();wait_tests();
        if(argc>1)legacy_tests(argv[1]);
        std::cout<<"native VM "<<checks<<" assertions passed\n";
        return 0;
    }catch(const Error& e){std::cerr<<e.code<<" "<<e.path<<" "<<e.what()<<"\n";}
    catch(const std::exception& e){std::cerr<<e.what()<<"\n";}
    return 1;
}
