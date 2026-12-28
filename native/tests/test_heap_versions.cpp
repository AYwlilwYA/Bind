#include "heap.hpp"
#include "versions.hpp"
#include "vm.hpp"
#include <chrono>
#include <iostream>
#include <stdexcept>

using namespace bind;
namespace {
void test(bool ok,const char* message){if(!ok)throw std::runtime_error(message);}
template<class F> void expect_code(F&& f,const char* code){
    try{f();}catch(const Error& error){test(error.code==code,"unexpected error code");return;}
    throw std::runtime_error("expected error was not raised");
}
Json add_graph(){
    return parse(R"({"schema":1,"entry":"root","defs":{
      "root":{"params":{"x":"i64"},"returns":"i64","body":[{"op":"end","value":{"op":"call","target":"add","args":[{"port":"x","value":{"op":"ref","id":"x"}}]}}]},
      "add":{"params":{"x":"i64"},"returns":"i64","body":[{"op":"end","value":{"op":"prim","name":"add","args":[{"op":"ref","id":"x"},{"op":"const","value":1}]}}]}
    }})");
}
Json::Array delta_path(){return {"defs","add","body",0,"value","args",1,"value"};}

void values(){
    Value::List source{Value::i64(1),Value::text("hello")};
    auto old=Value::list(source);
    auto shared=old;
    source[0]=Value::i64(999);
    test(old.as_list()[0].as_i64()==1,"constructor must detach source vector");
    test(shared.container_identity()==old.container_identity(),"copy must share storage");
    auto changed=old.as_list();changed[0]=Value::i64(2);
    auto next=Value::list(std::move(changed));
    test(old.as_list()[0].as_i64()==1&&next.as_list()[0].as_i64()==2,"COW snapshot mismatch");
    test(next.container_identity()!=old.container_identity(),"replacement must have other storage");
    auto moving=Value::text("hello");
    auto moved=std::move(moving);
    test(moving.kind()==ValueKind::Unit&&moved.as_text()=="hello","moved-from value isn't safe unit");
    moving=std::move(moved);
    test(moved.kind()==ValueKind::Unit&&moving.as_text()=="hello","moved-from assignment isn't safe unit");
    test(!(Value::i64(1)==Value::boolean(true)),"strict scalar identity");
    Heap h;
    auto cell=h.allocate("binding",old);
    auto view=h.get(cell);
    test(view.container_identity()==old.container_identity(),"heap read copied immutable storage");
    h.write(cell,next);
    test(view.as_list()[0].as_i64()==1&&h.get(cell).as_list()[0].as_i64()==2,"old view overwritten");
    test(h.collect().live==0,"unrooted local cell retained");
    // Host-only destruction stress: not a claim 100k-depth language value is
    // accepted. Resource checker rejects much earlier.
    Value deep=Value::unit(),deep2=Value::unit();
    for(int i=0;i<100000;++i){
        deep=Value::list({deep});
        deep2=Value::list({deep2});
    }
    test(deep==deep2,"iterative deep structural equality");
    expect_code([&]{validate_value(deep);},"E_RESOURCE");
    deep=Value::unit();deep2=Value::unit(); // deferred iterative destruction
    std::cout<<"value COW + 100000 nested component destruction passed\n";
}
void heap_gc(){
    Heap h;
    auto a=h.allocate("cell",{});
    auto b=h.allocate("cell",Value::ref(a));
    h.write(a,Value::ref(b));
    auto c=h.allocate("cell",{});
    auto d=h.allocate("cell",Value::ref(c));
    auto e=h.allocate("cell",Value::ref(d));h.write(c,Value::ref(e));
    auto sweep=h.collect({Value::ref(a)});
    test(sweep.reclaimed==3&&sweep.live==2&&h.alive(a)&&h.alive(b)&&!h.alive(c),"rooted/unrooted cycles");
    sweep=h.collect();
    test(sweep.reclaimed==2&&sweep.live==0,"root removal must reclaim 2-cycle");
    expect_code([&]{h.get(a);},"E_HEAP");
    Heap other;
    auto foreign=other.allocate("cell",Value::i64(9));
    auto own=h.allocate("cell",Value::i64(3));
    expect_code([&]{h.write(own,Value::ref(foreign));},"E_HEAP");
    test(h.get(own).as_i64()==3,"failed write changed value");
    expect_code([&]{h.collect({Value::ref(foreign)});},"E_HEAP");
    test(h.alive(own),"invalid root swept heap");
    int cleanup_count=0;
    auto res=h.allocate_resource(Value::text("test-token"),[&](Value token){
        test(token.as_text()=="test-token","resource token changed");
        ++cleanup_count;
    });
    h.collect({Value::ref(res)});
    test(cleanup_count==0,"rooted resource released");
    auto cleaned=h.collect();test(cleaned.finalizer_failures.empty(),"resource cleanup failed");
    h.collect();test(cleanup_count==1,"resource cleanup not exactly once");
    Heap bounded(1);bounded.allocate("cell",{});
    expect_code([&]{bounded.allocate("cell",{});},"E_RESOURCE");
    Heap stress;
    for(int batch=0;batch<10;++batch){
        for(int i=0;i<1000;++i){
            auto x=stress.allocate("cell",{});
            auto y=stress.allocate("cell",Value::ref(x));stress.write(x,Value::ref(y));
        }
        test(stress.collect().reclaimed==2000&&stress.live()==0,"cycles leaked");
    }
    test(stress.allocated()==20000&&stress.reclaimed()==20000,"logical table counters");
    std::cout<<"explicit GC 20000/20000 cycle objects, rooted negative, resource cleanup passed\n";
}
void native_versions(){
    auto begin=std::chrono::steady_clock::now();
    VersionStore s(add_graph());
    auto old=s.pin();auto heap=std::make_shared<Heap>();
    std::vector<VM> old_vms,new_vms;old_vms.reserve(5000);new_vms.reserve(5000);
    for(int i=0;i<5000;++i){
        old_vms.emplace_back(old.program,Limits{},heap,old.revision);
        old_vms.back().start("root",{{"x",Value::i64(0)}});
        old_vms.back().run_slice(1); // actual started root before hot update
    }
    auto v2=s.bind(delta_path(),2,1);
    auto latest=s.pin();
    test(v2==2&&latest.revision==2,"new revision");
    test(s.shares(1,2,Json::Array{"defs","root"}),"unchanged definition not shared");
    expect_code([&]{s.bind(delta_path(),3,1);},"E_VERSION");
    test(s.current()==2,"stale bind changed head");
    expect_code([&]{s.bind(Json::Array{"defs","add","params","x"},Json("any"),2);},"E_VERSION");
    test(s.current()==2,"incompatible bind changed head");
    for(int i=0;i<5000;++i){
        new_vms.emplace_back(latest.program,Limits{},heap,latest.revision);
        new_vms.back().start("root",{{"x",Value::i64(0)}});
    }
    test(s.collect().reclaimed==0,"old root version collected too soon");
    std::int64_t sum=0;
    for(auto& vm:old_vms){
        test(vm.run_slice()==VMState::Returned,"old VM failed");
        test(vm.root_revision()==1&&vm.result().as_i64()==1,"old root/child got new version");
        sum+=vm.result().as_i64();
    }
    for(auto& vm:new_vms){
        test(vm.run_slice()==VMState::Returned,"new VM failed");
        test(vm.root_revision()==2&&vm.result().as_i64()==2,"new root mismatched");
        sum+=vm.result().as_i64();
    }
    test(sum==15000,"per-task version totals");
    old_vms.clear();new_vms.clear();
    old={};latest={};
    test(s.collect().removed==std::vector<std::uint64_t>{1},"released old revision not reclaimed");
    auto v3=s.bind(delta_path(),Json(),2);
    test(v3==3&&*s.pin().graph==add_graph(),"null unbind failed base restore");
    auto p=s.pin();VM reverted(p.program,Limits{},heap,p.revision);
    test(reverted.call("root",{{"x",Value::i64(0)}}).as_i64()==1,"real VM after unbind");
    test(s.collect().removed==std::vector<std::uint64_t>{2},"new old revision retained");
    auto duration=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
    std::cout<<"native 5000 old + 5000 new roots, total="<<sum<<", elapsed="<<duration<<" s, heap live="<<heap->live()<<"\n";
}
Json closure_graph(){
    return parse(R"({"schema":1,"entry":"make","defs":{
      "allocate":{"params":{"initial":"any"},"returns":{"cell":"any"},"body":[{"op":"end","value":{"op":"prim","name":"alloc","args":[{"op":"ref","id":"initial"}]}}]},
      "make":{"params":{},"returns":"any","body":[
        {"op":"bind","target":"box","value":{"op":"call","target":"allocate","args":[{"port":"initial","value":{"op":"const","value":null}}]}},
        {"op":"bind","target":"cb","value":{"op":"closure","target":"callback","captures":[{"port":"box","value":{"op":"ref","id":"box"}}]}},
        {"op":"bind","target":"done","value":{"op":"prim","name":"write","args":[{"op":"ref","id":"box"},{"op":"ref","id":"cb"}]}},
        {"op":"end","value":{"op":"ref","id":"cb"}}
      ]},
      "callback":{"params":{"box":{"cell":"any"}},"returns":"any","body":[{"op":"end","value":{"op":"prim","name":"read","args":[{"op":"ref","id":"box"}]}}]}
    }})");
}
void native_closure(){
    VersionStore s(closure_graph());
    auto heap=std::make_shared<Heap>();
    Value old_closure;
    {
        auto old=s.pin();
        VM maker(old.program,Limits{},heap,old.revision);
        old_closure=maker.call("make",{});
        test(old_closure.kind()==ValueKind::Ref,"callback must return typed closure ref");
        test(heap->kind(old_closure.as_ref())=="closure","closure kind not recorded");
        maker.release_result();
    }
    auto v2=s.bind(Json::Array{"defs","callback","body",0,"value"},
                   parse(R"({"op":"const","value":"new"})"),1);
    // Creator VM and its pin were destroyed. Only closure and its captured
    // cycle still own old Program and cells. Root keeps it during collection.
    auto rooted=heap->collect({old_closure});
    test(rooted.live>0&&s.collect().reclaimed==0,"pinned old closure reclaimed");
    {
        auto fresh=s.pin();
        VM vm(fresh.program,Limits{},heap,fresh.revision);
        auto result=vm.call_closure(old_closure.as_ref(),{});
        test(result==old_closure&&vm.root_revision()==1,"old closure rerouted to fresh program");
        vm.release_result();
        auto new_closure=vm.call("make",{});
        auto next=vm.call_closure(new_closure.as_ref(),{});
        test(next==Value::text("new")&&vm.root_revision()==v2,"new closure didn't use new version");
        vm.release_result();
        auto check=vm.collect({old_closure});
        test(check.live>0,"old closure dropped during new closure collection");
    }
    auto all=heap->collect();
    test(all.live==0&&!heap->alive(old_closure.as_ref()),"unrooted callback cycle leaked");
    test(s.collect().removed==std::vector<std::uint64_t>{1},"swept closure retained old program");
    std::cout<<"native VM self-callback capture, old/new program pin, explicit sweep passed\n";
}
}
int main(){
    try{values();heap_gc();native_versions();native_closure();}
    catch(const Error& e){std::cerr<<e.code<<" "<<e.path<<": "<<e.what()<<'\n';return 1;}
    catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
