#include "scheduler.hpp"
#include "versions.hpp"
#include <chrono>
#include <iostream>
#include <latch>
#include <set>
using namespace bind; using namespace bind::sched;
using J=Json;using O=Json::Object;using A=Json::Array;
static size_t checks=0;
void expect(bool condition,std::string what){++checks;if(!condition)throw std::runtime_error(what);}
template<class F> void trap(F f,std::string code){try{f();throw std::runtime_error("expected "+code);}catch(const Error& e){expect(e.code==code,"expected "+code+", got "+e.code+": "+e.what());}}
J c(J x){return O{{"op","const"},{"value",std::move(x)}};}
J r(std::string x){return O{{"op","ref"},{"id",std::move(x)}};}
J p(std::string n,A args={}){return O{{"op","prim"},{"name",std::move(n)},{"args",std::move(args)}};}
J b(std::string n,J x){return O{{"op","bind"},{"target",std::move(n)},{"value",std::move(x)}};}
J e(J v){return O{{"op","end"},{"value",std::move(v)}};}
J fn(O params,J returns,A body){return O{{"params",std::move(params)},{"returns",std::move(returns)},{"body",std::move(body)}};}
J edge(std::string n,J v){return O{{"port",std::move(n)},{"value",std::move(v)}};}
J call(std::string n,A args={}){return O{{"op","call"},{"target",std::move(n)},{"args",std::move(args)}};}
J spawn(std::string n,A args={}){return O{{"op","spawn"},{"group",r("g")},{"target",std::move(n)},{"args",std::move(args)}};}
J wait(std::string event,std::string dest,J ttl){return O{{"op","wait"},{"event",std::move(event)},{"target",std::move(dest)},{"timeout",c(std::move(ttl))}};}
J emit(std::string event,J v){return O{{"op","emit"},{"event",std::move(event)},{"value",std::move(v)}};}
J atom(A body){return O{{"op","atomic"},{"body",std::move(body)}};}
J graph(O defs,std::string entry="main"){return O{{"schema",1},{"entry",std::move(entry)},{"defs",std::move(defs)}};}
std::shared_ptr<const Program> checked(J source){return std::make_shared<const Program>(lower(source));}
J result(Scheduler& s,uint64_t id){auto row=s.result(id);expect(row.at("status")==J("returned"),"not returned: "+dump(row));return row.at("value");}
J status(Scheduler& s,uint64_t id){return s.result(id).at("status");}

J wait_graph(){
 return graph({
 {"main",fn({},"any",{wait("go","r",3),e(r("r"))})},
 {"nested",fn({},"any",{e(call("inner"))})},
 {"inner",fn({},"any",{emit("self",c(7)),wait("self","r",3),e(r("r"))})},
 {"emit_after",fn({},"any",{wait("go","r",3),emit("forbidden",c(9)),e(r("r"))})}
 });
}
void event_tests(){
 auto program=checked(wait_graph());
 {Scheduler s(program);auto id=s.submit();s.post(id,"go",Value::i64(21),2);s.run();expect(result(s,id)==J(O{{"status","event"},{"value",21}}),"event delivery");expect(s.result(id).at("time")==J(2),"virtual event time");}
 {Scheduler s(program);auto id=s.submit();s.run();expect(result(s,id)==J(O{{"status","timeout"},{"value",nullptr}}),"timeout");}
 {Scheduler s(program);auto id=s.submit();s.post(id,"go",Value::i64(21),3,5);s.run();expect(result(s,id).at("status")==J("event"),"same deadline event must win");}
 {Scheduler s(program);auto id=s.submit();s.post(id,"go",Value::i64(21),3,5);s.cancel_at(id,3,0);s.run();expect(status(s,id)==J("cancelled"),"cancel priority");expect(s.late_events().as_array().size()==1,"late receipt recorded");}
 {Scheduler s(program);auto id=s.submit("nested");s.run();expect(result(s,id)==J(O{{"status","event"},{"value",7}}),"nested call frame event routing");expect(s.events().as_array().size()==1,"exactly one emitted event");}
 {Scheduler s(program);auto id=s.submit();s.run(0);expect(s.expire(id,5),"expire known");s.post(id,"go",Value::i64(9),1,5,false);s.post(id,"go",Value::i64(11),2,5,true);s.run();expect(result(s,id).at("value")==J(11),"only authorized late event wakes");expect(s.late_events().as_array().size()==1,"unauthorized late event recorded");}
 {Scheduler s(program);auto id=s.submit("emit_after");s.run(0);s.expire(id);s.post(id,"go",Value::i64(9),1,5,true);s.run();expect(status(s,id)==J("error"),"expired host continuation cannot emit");expect(s.result(id).at("error").at("code")==J("E_EXPIRED"),"expired action code");expect(s.events().as_array().empty(),"no expired effect");}
 {Scheduler s(program);auto id=s.submit();s.run(0);s.expire(id,1);s.run();expect(status(s,id)==J("timed_out"),"TTL final teardown");}
}
void expiry_resource_regressions(){
 // An authorized late event permits reconciliation, never a heap write
 // through a newly opened helper under an expired ancestor.
 auto source=graph({
    {"main",fn({{"cell",O{{"cell","i64"}}}},"any",{wait("go","r",10),e(call("writer",{edge("cell",r("cell"))}))})},
    {"writer",fn({{"cell",O{{"cell","i64"}}}},"bool",{e(p("write",{r("cell"),c(99)}))})}
 });
 Scheduler s(checked(source));auto cell=s.heap().allocate("cell",Value::i64(5));
 auto root=s.submit("",{{"cell",Value::ref(cell)}});s.run(0);s.expire(root);
 s.post(root,"go",Value{},1,5,true);s.run();
 expect(s.result(root).at("error").at("code")==J("E_EXPIRED")&&s.heap().get(cell).as_i64()==5,
        "expired ancestor cannot mutate heap through native helper");
 // Malicious host Ref in posted event must not enter scheduler roots.
 Heap foreign;auto bad=foreign.allocate("cell",Value::i64(0));
 trap([&]{s.post(root,"x",Value::ref(bad));},"E_HEAP");
 // Inner TTL fails its ordinary caller as cancellation (as frozen VR),
 // rather than incorrectly labelling the outer root as a timed-out task.
 auto nested=checked(graph({
    {"main",fn({}, "any",{e(call("inner"))})},
    {"inner",fn({}, "any",{O{{"op","wait"},{"event","go"},{"target","r"}},e(r("r"))})}
 }));
 Scheduler ns(nested);auto nroot=ns.submit();ns.run(0);
 expect(ns.expire(nroot+1,1),"nested context registered");ns.run();
 expect(status(ns,nroot)==J("cancelled"),"nested TTL propagates cancellation to root");
 // Expiration between tentative write and commit must abort the transaction.
 auto tx=checked(graph({{"main",fn({}, "bool",{atom({b("w",p("cell_write",{c("key"),c(9)}))}),e(c(true))})}}));
 Scheduler ts(tx);ts.cells().create("key",Value::i64(1));auto tid=ts.submit();
 // AtomicBegin, two Const operands, Prim CellWrite, Bind: five turns.
 ts.run({},5);expect(ts.cells().read("key").as_i64()==1,"write still tentative");
 expect(ts.expire(tid),"expire transaction owner");ts.run();
 expect(ts.cells().read("key").as_i64()==1&&ts.result(tid).at("error").at("code")==J("E_EXPIRED"),
        "expired atomic owner cannot publish tentative write");
 expect(ts.commit_receipts().as_array().empty(),"expired owner published a commit");
 // A root and all dynamically admitted children draw from one bounded
 // execution tree. A child cannot bypass the root budget.
 auto budget_graph=checked(graph({
    {"main",fn({}, "any",{b("g",p("group_new",{c(1),c(1)})),spawn("child"),
                       b("closed",p("group_close",{r("g")})),
                       O{{"op","join"},{"group",r("g")},{"target","rows"}},e(r("rows"))})},
    {"child",fn({}, "i64",{b("i",c(0)),O{{"op","activate"},{"mode","keep"},
                    {"cond",p("lt",{r("i"),c(100)})},{"body",A{b("i",p("add",{r("i"),c(1)}))}}},e(r("i"))})}
 }));
 Scheduler limited(budget_graph,Limits{30,100});auto lid=limited.submit();auto metrics=limited.run();
 expect(metrics.at("steps")==J(30)&&metrics.at("active")==J(0),"tree budget not globally bounded");
 expect(limited.result(lid).at("error").at("code")==J("E_BUDGET"),"tree budget lacks root trap");
}
void version_tests(){
 auto source=graph({{"main",fn({},"i64",{wait("go","r",10),e(c(1))})}});
 VersionStore store(source);auto pin=store.pin();Scheduler s(pin.program,{},nullptr,pin.revision);
 auto a=s.submit();s.run(0);
 auto v2=store.bind(A{"defs","main","body",1,"value","value"},J(2),pin.revision);
 auto head=store.pin(v2);s.set_head(head.program,head.revision);
 auto z=s.submit();s.run(0);pin={};expect(store.collect().live==2,"active old VM pins version");
 s.post(a,"go",Value{},1);s.post(z,"go",Value{},1);s.run();
 expect(result(s,a)==J(1)&&result(s,z)==J(2),"old suspended activation must run old body");
 expect(s.result(a).at("version")==J(1)&&s.result(z).at("version")==J(int64_t(v2)),"version evidence");
 expect(store.collect().live==1,"closed old VM releases version");
}
// Kernel-only compiled version-table test. Actual generated ELF code
// (without bytecode) is tested independently by the AOT generator suite.
template<int64_t Result> void native_wait_version(NativeFrame& f){
    switch(f.pc()){
    case 0:goto L0;case 1:goto L1;case 2:goto L2;case 3:goto L3;
    default:throw Error("E_RUNTIME","bad compiled continuation PC");
    }
L0: if(!f.tick(1,"$/defs/main/body/0/timeout"))return;f.push(Value::i64(10));
L1: if(!f.tick(2,"$/defs/main/body/0"))return;f.wait(0,true,"go");return;
L2: if(!f.tick(3,"$/defs/main/body/1/value"))return;f.push(Value::i64(Result));
L3: if(!f.tick(4,"$/defs/main/body/1"))return;f.end(0);
}
void compiled_version_kernel_tests(){
    auto source=[](int result){return graph({{"main",fn({}, "i64",{wait("go","r",10),e(c(result))})}});};
    auto p1=checked(source(1)),p2=checked(source(2)),missing=checked(source(3));
    auto a=std::make_shared<const NativeCode>(NativeCode{p1,{native_wait_version<1>},{}});
    auto b=std::make_shared<const NativeCode>(NativeCode{p2,{native_wait_version<2>},{}});
    NativeResolver resolver=[a,b](const auto& program)->std::shared_ptr<const NativeCode>{
        if(program.get()==a->program.get())return a;
        if(program.get()==b->program.get())return b;
        return {};
    };
    Scheduler scheduler(p1,{},nullptr,1,resolver,128);
    auto old=scheduler.submit();scheduler.run(0);
    trap([&]{scheduler.set_head(missing,3);},"E_UNSUPPORTED");
    auto previous=scheduler.submit();scheduler.run(0); // rejected head was not installed
    scheduler.set_head(p2,2);
    auto current=scheduler.submit();scheduler.run(0);
    for(auto id:{old,previous,current})scheduler.post(id,"go",Value{},1);
    auto result_metrics=scheduler.run();
    expect(result(scheduler,old)==J(1)&&result(scheduler,previous)==J(1)&&result(scheduler,current)==J(2),
           "resumed native code did not keep its exact version table");
    expect(scheduler.result(old).at("version")==J(1)&&scheduler.result(current).at("version")==J(2),
           "native version receipts");
    expect(result_metrics.at("native_regions").as_int()>0&&result_metrics.at("max_native_region_ticks").as_int()==2,
           "compiled scheduling did not traverse static region");
}
J counter_graph(int n){
 A inc{b("old",p("cell_read",{c("counter")})),b("updated",p("add",{r("old"),c(1)})),b("ok",p("cell_write",{c("counter"),r("updated")}))};
 A slow=inc;slow.insert(slow.begin()+1,b("j",c(0)));slow.insert(slow.begin()+2,O{{"op","activate"},{"mode","keep"},{"cond",p("lt",{r("j"),c(20)})},{"body",A{b("j",p("add",{r("j"),c(1)}))}}});
 A main{b("g",p("group_new",{c(8),c(n)})),b("i",c(0)),
 O{{"op","activate"},{"mode","keep"},{"cond",p("lt",{r("i"),c(n)})},{"body",A{spawn("slow"),b("i",p("add",{r("i"),c(1)}))}}},
 b("seal",p("group_close",{r("g")})),O{{"op","join"},{"group",r("g")},{"target","rows"}},e(r("rows"))};
 return graph({{"main",fn({},"any",main)},{"inc",fn({},"bool",{atom(inc),e(c(true))})},{"slow",fn({},"bool",{atom(slow),e(c(true))})},
 {"broken",fn({},"bool",{atom({b("w",p("cell_write",{c("counter"),c(99)})),b("bad",p("div",{c(1),c(0)}))}),e(c(true))})},
 {"transfer",fn({},"bool",{atom({b("a",p("cell_read",{c("counter")})),b("b",p("cell_read",{c("other")})),b("x",p("cell_write",{c("counter"),p("sub",{r("a"),c(1)})})),b("y",p("cell_write",{c("other"),p("add",{r("b"),c(1)})}))}),e(c(true))})}
 });
}
void group_tests(){
 constexpr int n=1000;Scheduler s(checked(counter_graph(n)));s.cells().create("counter",Value::i64(0));auto id=s.submit();auto metrics=s.run();
 auto rows=result(s,id).as_array();expect(rows.size()==n,"group joined all registered rows");
 size_t retries=0;for(auto& row:rows){expect(row.at("status")==J("returned"),"group child trap: "+dump(row));auto& commits=row.at("commits").as_array();expect(commits.size()==1,"one actual commit per row");retries+=commits.front().at("attempts").as_int()-1;}
 expect(s.cells().read("counter").as_i64()==n,"lost updates in native scheduler");expect(s.commit_receipts().as_array().size()==n,"actual commit ledger");expect(retries>0,"conflict/retry actually exercised");
 expect(metrics.at("peak_group_active").as_int()<=8,"group active limit");std::cout<<"virtual_group="<<n<<" retries="<<retries<<" turns="<<metrics.at("turns").as_int()<<"\n";
 auto bad=s.submit("broken");s.run();expect(status(s,bad)==J("error"),"trap transaction failed");expect(s.cells().read("counter").as_i64()==n,"rollback partial cell write");
}
void dynamic_group(){
 // Worker registered before seal may spawn another worker afterwards.
 A main{b("g",p("group_new",{c(1),c(10)})),spawn("producer",{edge("g",r("g"))}),b("seal",p("group_close",{r("g")})),O{{"op","join"},{"group",r("g")},{"target","rows"}},e(r("rows"))};
 auto source=graph({{"main",fn({},"any",main)},
 {"producer",fn({{"g","group"}},"i64",{wait("never","r",1),spawn("child"),e(c(7))})},{"child",fn({},"i64",{e(c(8))})}});
 Scheduler s(checked(source));auto id=s.submit();s.run();auto rows=result(s,id).as_array();expect(rows.size()==2,"registered producer late child lost");
 expect(rows[0].at("value")==J(7)&&rows[1].at("value")==J(8),"registration order/child outcomes");
}
void thread_tests(){
 const int n=10000;auto program=checked(counter_graph(1));CellStore cells;cells.create("counter",Value::i64(0));cells.create("other",Value::i64(0));
 auto t0=std::chrono::steady_clock::now();ThreadGroup group(8,n);auto heap=std::make_shared<Heap>();
 for(int i=0;i<n;++i)group.submit([&](TaskContext& c){return run_thread_vm(program,"inc",{},cells,c.shared_token,{},1,heap);});
 group.seal();auto rows=group.join();size_t commits=0,retries=0;std::set<std::thread::id> threads;
 for(auto& row:rows){expect(row.status=="returned","native thread failed: "+row.error+" "+row.message);commits+=row.commits;threads.insert(row.thread);auto& rs=row.value.at("commits").as_array();expect(rs.size()==1,"actual VM receipt missing");retries+=rs.front().at("attempts").as_int()-1;}
 expect(rows.size()==n&&commits==n&&cells.read("counter").as_i64()==n&&threads.size()>1,"OS worker exact final counter");
 expect(retries>0&&group.peak_active()>1,"real OS thread overlap/conflicts");
 std::cout<<"os_threads="<<threads.size()<<" tasks="<<rows.size()<<" committed="<<commits<<" retries="<<retries<<" peak="<<group.peak_active()<<" seconds="<<std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count()<<"\n";
 // Independent cancel-before-run cases; no partial two-cell transfer and sum
 // must equal the count of committed native VM attempts when racing cancel.
 constexpr int count=300;ThreadGroup race(4,count);std::latch go(1);std::vector<uint64_t> ids;
 for(int i=0;i<count;++i)ids.push_back(race.submit([&](TaskContext& c){go.wait();return run_thread_vm(program,"transfer",{},cells,c.shared_token,{},2,heap);}));
 for(size_t i=0;i<ids.size();i+=3)race.cancel(ids[i]);
 go.count_down();for(size_t i=1;i<ids.size();i+=3)race.cancel(ids[i]);
 race.seal();auto out=race.join();size_t total=0,cancelled=0;for(auto& x:out){total+=x.commits;if(x.status=="cancelled")++cancelled;else expect(x.status=="returned","race unexpected "+x.error);}
 expect(cancelled>=100,"cancelled workload not exercised");expect(cells.read("counter").as_i64()==n-int64_t(total)&&cells.read("other").as_i64()==int64_t(total),"two-cell conservation across cancellation");
 std::cout<<"cancel_race="<<out.size()<<" cancelled="<<cancelled<<" committed="<<total<<" conservation="<<n<<"\n";
 auto token=std::make_shared<CancelToken>();trap([&]{run_thread_vm(program,"broken",{},cells,token,{},1,heap);},"E_DIV_ZERO");
 expect(token->commits()==0&&cells.read("counter").as_i64()==n-int64_t(total),"native trap atomic rollback");
 // Standalone thread group nested admission/seal/join: actual VM invoked inside child.
 ThreadGroup nested(2,8);std::latch parent(1);nested.submit([&](TaskContext& c){parent.wait();c.spawn([&](TaskContext& child){return run_thread_vm(program,"inc",{},cells,child.shared_token);});return J(7);});nested.seal();trap([&]{nested.submit([](TaskContext&){return J(0);});},"E_GROUP_CLOSED");parent.count_down();expect(nested.join().size()==2,"thread producer post-seal child lost");
}
void receipt_tests(){
 ReceiptLedger l;ReceiptLedger::Intent intent{"op","local/test",O{{"amount",7}},12,true};
 trap([&]{l.register_intent("bad",intent,false);},"E_EXPIRED");l.register_intent("intent",intent,true);
 auto wrong=intent;wrong.payload=O{{"amount",8}};trap([&]{l.register_intent("bad",wrong,true);},"E_EVENT");
 auto denied=l.observe("intent",{"r1","op","local/test",O{{"amount",8}},true,true},true,false);expect(!denied.accepted&&l.status("op")=="unknown","payload mismatch");
 auto late_fail=l.observe("intent",{"r2","op","local/test",intent.payload,true,false},false,true);expect(!late_fail.accepted&&l.status("op")=="unknown","expired failure not terminal proof");
 ReceiptLedger::Receipt late{"r3","op","local/test",intent.payload,true,true};auto good=l.observe("intent",late,false,true);expect(good.accepted&&l.status("op")=="confirmed","authorized late success");
 expect(l.observe("intent",late,false,true).duplicate,"duplicate receipt");trap([&]{l.register_intent("retry",intent,true);},"E_EVENT");
}
int main(){try{event_tests();expiry_resource_regressions();version_tests();compiled_version_kernel_tests();group_tests();dynamic_group();thread_tests();receipt_tests();std::cout<<"SCHEDULER_NATIVE_PASS checks="<<checks<<"\n";}catch(const std::exception& e){std::cerr<<"FAIL: "<<e.what()<<"\n";return 1;}}
