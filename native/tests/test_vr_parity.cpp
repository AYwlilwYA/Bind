// Independent native behavioral gates for VR cases not covered by the
// larger composite. No Python evaluator and no precomputed row injection.
#include "scheduler.hpp"
#include "versions.hpp"
#include "ffi.hpp"
#include <atomic>
#include <barrier>
#include <iostream>
#include <latch>
#include <thread>
#include <set>
using namespace bind;using namespace bind::sched;
using O=Json::Object;using A=Json::Array;
static void ok(bool b,const char* m){if(!b)throw std::runtime_error(m);}
static Json c(Json v){return O{{"op","const"},{"value",std::move(v)}};}
static Json r(std::string id){return O{{"op","ref"},{"id",std::move(id)}};}
static Json p(std::string name,A args){return O{{"op","prim"},{"name",std::move(name)},{"args",std::move(args)}};}
static Json b(std::string id,Json v){return O{{"op","bind"},{"target",std::move(id)},{"value",std::move(v)}};}
static Json e(Json v){return O{{"op","end"},{"value",std::move(v)}};}
static Json f(O ps,Json ret,A body){return O{{"params",std::move(ps)},{"returns",std::move(ret)},{"body",std::move(body)}};}
static Json graph(O defs,std::string entry="main"){return O{{"schema",1},{"entry",std::move(entry)},{"defs",std::move(defs)}};}
static Json atom(A body){return O{{"op","atomic"},{"body",std::move(body)}};}
template<class F>static void reject(F op,std::string code){try{op();throw std::runtime_error("expected rejection");}catch(const Error& e){ok(e.code==code,"wrong rejection code");}}
static void counters(){
 auto program=std::make_shared<const Program>(lower(graph({{"main",f({},"bool",{
  atom({b("old",p("cell_read",{c("n")})),b("written",p("cell_write",{c("n"),p("add",{r("old"),c(1)})}))}),e(c(true))})}})));
 for(int workers:{1,2,4,8}){
  CellStore cells;cells.create("n",Value::i64(0));ThreadGroup group(workers,10000);
  for(int i=0;i<10000;++i)group.submit([&](TaskContext& ctx){return run_thread_vm(program,"main",{},cells,ctx.shared_token);});
  group.seal();auto rows=group.join();uint64_t commits=0,retries=0;std::set<std::thread::id> threads;
  for(auto& x:rows){ok(x.status=="returned"&&x.commits==1,"worker failed native commit");++commits;threads.insert(x.thread);
   auto receipts=x.value.at("commits").as_array();ok(receipts.size()==1&&receipts[0].at("committed").as_bool(),"missing actual receipt");retries+=receipts[0].at("attempts").as_int()-1;}
  auto [version,value]=cells.read_version("n");ok(value.as_i64()==10000&&version==10000&&commits==10000,"transaction count mismatch");
  std::cout<<"workers="<<workers<<" actual_threads="<<threads.size()<<" count="<<value.as_i64()<<" conflict_retries="<<retries<<"\n";
 }
 // Genuine lost update negative: two OS threads deliberately synchronize
 // between independent load and store, with no transaction. Then compare
 // the 10000 exact transactional native-graph cases above.
 std::barrier both(2);std::atomic<int64_t> lost{0};
 auto unprotected=[&](){auto observed=lost.load();both.arrive_and_wait();lost.store(observed+1);};
 std::thread a(unprotected),z(unprotected);a.join();z.join();ok(lost.load()==1,"negative lost-update not observed");
}
static void cell_overlap(){
 CellStore cells;cells.create("a",Value::i64(0));cells.create("b",Value::i64(0));cells.create("shared",Value::i64(7));
 std::barrier both(2);std::atomic<int> shared_reads{0};
 auto disjoint=[&](std::string key){
  auto tx=cells.begin();auto common=tx.read("shared");auto old=tx.read(key);
  if(common.as_i64()==7)++shared_reads;
  tx.write(key,Value::i64(old.as_i64()+1));both.arrive_and_wait();
  // shared read uses nonblocking lock acquisition. Retry conflicts without
  // distorting values; the other transaction can commit independently.
  auto rc=tx.try_commit();
  if(!rc){auto retry=cells.begin();auto value=retry.read(key);retry.read("shared");retry.write(key,Value::i64(value.as_i64()+1));
   for(int attempt=0;!retry.try_commit()&&attempt<1000;++attempt){retry=cells.begin();auto v=retry.read(key);retry.read("shared");retry.write(key,Value::i64(v.as_i64()+1));}}
 };
 std::thread a(disjoint,"a"),b(disjoint,"b");a.join();b.join();
 ok(shared_reads==2&&cells.read("a").as_i64()==1&&cells.read("b").as_i64()==1,"disjoint/overlapping read failed");
 // Detached returned snapshots remain immutable even when a new commit
 // publishes a replacement collection.
 cells.create("xs",from_json(A{O{{"x",1}}}));
 auto detached=cells.read("xs");
 {auto tx=cells.begin();tx.write("xs",from_json(A{O{{"x",2}},O{{"x",3}}}));ok(bool(tx.try_commit()),"collection commit");}
 ok(to_json(detached)==Json(A{O{{"x",1}}})&&to_json(cells.read("xs"))==Json(A{O{{"x",2}},O{{"x",3}}}),"detached collection changed");
}
static void dynamic_access_set(){
 auto select=[](Json cond,Json yes,Json no){return p("select",{std::move(cond),std::move(yes),std::move(no)});};
 auto source=graph({
  {"main",f({{"reverse","bool"}},"i64",{
   b("a",select(r("reverse"),c("right"),c("left"))),
   b("b",select(r("reverse"),c("left"),c("right"))),
   atom({b("x",p("cell_read",{r("a")})),b("y",p("cell_read",{r("b")})),
        b("wa",p("cell_write",{r("a"),p("sub",{r("x"),c(1)})})),
        b("wb",p("cell_write",{r("b"),p("add",{r("y"),c(1)})}))}),
   e(p("add",{r("x"),r("y")}))})},
  {"observe",f({},"i64",{atom({b("x",p("cell_read",{c("left")})),b("y",p("cell_read",{c("right")}))}),e(p("add",{r("x"),r("y")}))})}});
 auto program=std::make_shared<const Program>(lower(source));
 CellStore cells;cells.create("left",Value::i64(1000));cells.create("right",Value::i64(1000));cells.create("untouched",Value::text("still"));
 ThreadGroup group(6,1200);
 for(int i=0;i<600;++i){
  group.submit([&,i](TaskContext& t){return run_thread_vm(program,"main",{{"reverse",Value::boolean(i%2==0)}},cells,t.shared_token);});
  group.submit([&](TaskContext& t){return run_thread_vm(program,"observe",{},cells,t.shared_token);});
 }
 group.seal();auto rows=group.join();
 size_t observations=0,writes=0;
 for(auto& row:rows){
  ok(row.status=="returned"&&row.commits==1&&row.value.at("value")==Json(2000),"cross-cell observation torn");
  const auto& receipt=row.value.at("commits").as_array().at(0);
  auto reads=receipt.at("reads").as_object(),written=receipt.at("writes").as_object();
  ok(reads.size()==2&&reads.contains("left")&&reads.contains("right"),"dynamic read set wrong");
  if(written.empty())++observations;
  else{ok(written.size()==2&&written.contains("left")&&written.contains("right"),"dynamic write set wrong");++writes;}
 }
 ok(rows.size()==1200&&observations==600&&writes==600,"dynamic access coverage");
 ok(cells.read("left").as_i64()==1000&&cells.read("right").as_i64()==1000&&cells.read_version("untouched").first==0,"cross-cell conservation broken");
}
static Json call(std::string target,A args){return O{{"op","call"},{"target",std::move(target)},{"args",std::move(args)}};}
static Json edge(std::string port,Json v){return O{{"port",std::move(port)},{"value",std::move(v)}};}
static void dynamic_group_and_deep_cancel(){
 auto source=graph({
  {"main",f({{"n","i64"},{"capacity","i64"}},"any",{
   b("g",p("group_new",{c(1),r("capacity")})),b("i",c(0)),
   O{{"op","activate"},{"mode","keep"},{"cond",p("lt",{r("i"),r("n")})},{"body",A{
    O{{"op","spawn"},{"group",r("g")},{"target","leaf"},{"args",A{edge("n",r("i"))}},{"bind","ticket"}},
    O{{"op","activate"},{"mode","once"},{"cond",p("eq",{r("i"),c(1)})},{"body",A{b("c",p("group_cancel",{r("g"),r("ticket")}))}}},
    b("i",p("add",{r("i"),c(1)}))}}},
   b("closed",p("group_close",{r("g")})),O{{"op","join"},{"group",r("g")},{"target","rows"}},e(r("rows"))})},
  {"leaf",f({{"n","i64"}},"i64",{O{{"op","wait"},{"event","delay"},{"target","answer"},{"timeout",c(1)}},e(p("div",{c(10),r("n")}))})},
  {"deep",f({{"n","i64"}},"i64",{O{{"op","activate"},{"mode","once"},{"cond",p("lt",{r("n"),c(1)})},{"body",A{e(c(0))}}},
   e(p("add",{c(1),call("deep",{edge("n",p("sub",{r("n"),c(1)}))})}))})}});
 auto program=std::make_shared<const Program>(lower(source));
 {Scheduler s(program);auto zero=s.call("main",{{"n",Value::i64(0)},{"capacity",Value::i64(2)}});ok(zero.as_list().empty(),"zero group wrong");}
 {Scheduler s(program);auto row=to_json(s.call("main",{{"n",Value::i64(3)},{"capacity",Value::i64(5)}})).as_array();
  ok(row.size()==3&&row[0].at("status")==Json("error")&&row[0].at("error").at("code")==Json("E_DIV_ZERO")&&
     row[1].at("status")==Json("cancelled")&&row[2].at("status")==Json("returned")&&row[2].at("value")==Json(5),"mixed group failure/cancel/success wrong");}
 {Scheduler s(program);auto id=s.submit("main",{{"n",Value::i64(3)},{"capacity",Value::i64(0)}});auto m=s.run();
  ok(s.result(id).at("error").at("code")==Json("E_BACKPRESSURE")&&m.at("active")==Json(0),"bounded group did not fail closed");}
 {Scheduler s(program);auto deep=s.submit("deep",{{"n",Value::i64(2000)}});auto other=s.submit("deep",{{"n",Value::i64(7)}});
  auto partial=s.run({},16000);ok(partial.at("peak_contexts").as_int()>1000,"deep chain not yet created");
  // Context IDs are allocated by actual scheduler frames. Deep descendants
  // are active and own the same root activation; independent root has ended.
  ok(s.result(other).at("status")==Json("returned")&&s.result(other).at("value")==Json(7),"other root wrong");
  ok(s.cancel(deep),"cancel deep root failed");auto done=s.run();
  ok(done.at("active")==Json(0)&&s.result(deep).at("status")==Json("cancelled"),"iterative chain cancellation failed");
  s.release_result(other);s.release_result(deep);ok(s.collect().live==0,"cancel heap leak");}
 {Scheduler s(program);auto first=s.submit("deep",{{"n",Value::i64(25)}});auto second=s.submit("deep",{{"n",Value::i64(7)}});
  s.run({},180);uint64_t child=0;
  // The shorter independent activation is complete or remains a separate
  // root. To identify a descendant of the first, finish the shorter one
  // while the deeper chain is still active.
  s.run({},80);
  ok(s.result(second).at("status")==Json("returned"),"short independent root expected done");
  for(uint64_t id=3;id<512;++id){
   auto row=s.result(id);
   if(row.at("status")==Json("ready")||row.at("status")==Json("waiting")){child=id;break;}
  }
  ok(child!=0&&child!=first&&s.cancel(child),"actual live descendant cancellation failed");
  s.run();ok(s.result(first).at("status")==Json("cancelled")&&s.result(second).at("value")==Json(7),"descendant cancellation contaminated independent root");
  s.release_result(first);s.release_result(second);ok(s.collect().live==0,"descendant cancellation leak");}
 // Exact bounded native producer negative: one active plus one queued row.
 {ThreadGroup group(1,1);std::latch ready(1),go(1);
  auto parent=group.submit([&](TaskContext& t){ready.count_down();go.wait();try{t.spawn([](TaskContext&){return Json(0);});}catch(const Error& e){return Json(e.code);}return Json("unexpected");});
  ready.wait();auto queued=group.submit([](TaskContext&){return Json(1);});
  bool full=false;try{group.submit([](TaskContext&){return Json(0);});}catch(const Error& e){full=e.code=="E_BACKPRESSURE";}
  group.seal();go.count_down();auto rows=group.join();ok(full&&rows.size()==2&&rows[0].id==parent&&rows[0].value==Json("E_BACKPRESSURE")&&rows[1].id==queued&&rows[1].value==Json(1),"bounded producer deadlock/incorrect status");}
 // Join is a blocking host API, not the Python timed join; terminal
 // timed_out/cancel/failure still remain distinct and other task finishes.
 {ThreadGroup group(2,8);std::latch ready(1),go(1);
  auto slow=group.submit([&](TaskContext& t){ready.count_down();go.wait();t.token.check();return Json(1);});
  ready.wait();group.submit([](TaskContext&)->Json{throw std::runtime_error("expected native failure");});group.submit([](TaskContext&){return Json(9);});
  group.seal();group.cancel(slow,"timed_out");go.count_down();auto rows=group.join();
  ok(rows.size()==3&&rows[0].status=="timed_out"&&rows[1].status=="error"&&rows[2].status=="returned"&&rows[2].value==Json(9),"native task terminal isolation failed");}
}
static void sibling_closure_gc(){
 auto closure=[](std::string target){return O{{"op","closure"},{"target",std::move(target)},{"captures",A{edge("shared",r("shared"))}}};};
 auto source=graph({
  {"main",f({},"any",{b("shared",c(10)),e(O{{"op","record"},{"fields",O{{"read",closure("get")},{"write",closure("set")}}}})})},
  {"get",f({{"shared","i64"}},"i64",{e(r("shared"))})},
  {"set",f({{"shared","i64"},{"value","i64"}},"i64",{b("shared",r("value")),e(r("shared"))})}});
 auto program=std::make_shared<const Program>(lower(source));VM vm(program);auto value=vm.call();
 auto reader=value.as_record().at("read"),writer=value.as_record().at("write");
 auto cap1=vm.heap().closure(reader.as_ref()).captures,cap2=vm.heap().closure(writer.as_ref()).captures;
 ok(cap1.size()==1&&cap2.size()==1&&cap1.begin()->second==cap2.begin()->second,"sibling closures not sharing same cell");
 auto cell=cap1.begin()->second;
 ok(vm.call_closure(reader.as_ref()).as_i64()==10,"reader initial");
 ok(vm.call_closure(writer.as_ref(),{{"value",Value::i64(20)}}).as_i64()==20,"writer didn't modify cell");
 vm.release_result();auto kept=vm.collect({reader});
 ok(kept.live==2&&vm.heap().alive(reader.as_ref())&&vm.heap().alive(cell)&&!vm.heap().alive(writer.as_ref()),"sibling-only sweep failed");
 ok(vm.call_closure(reader.as_ref()).as_i64()==20,"retained shared capture lost");
 vm.release_result();ok(vm.collect().live==0,"sibling heap leak");
}
extern "C" int deliberate_status_failure(const BindCArg*,size_t,BindCResult*){return BC_FAILED;}
extern "C" int deliberate_bad_bool(const BindCArg*,size_t,BindCResult* r){r->number=2;return BC_OK;}
extern "C" int deliberate_cpp_exception(const BindCArg*,size_t,BindCResult*){throw std::runtime_error("test C++ adapter exception");}
extern "C" int mutate_private_buffer(const BindCArg* a,size_t count,BindCResult* r){
 if(count!=1||a[0].size!=3)return BC_BAD_ARGUMENT;
 // Intentionally violate the input const contract in a trusted local
 // negative fixture; marshaling must still isolate the original Bind value.
 auto bytes=const_cast<uint8_t*>(a[0].data);bytes[0]=99;
 r->number=1;return BC_OK;
}
static void foreign_failure_and_detachment(){
 static const BindCPort byteport={"bytes",{BC_BYTES,nullptr,8}};
 static const BindCOperation ops[]={
 {"fail",0,nullptr,{BC_BOOL,nullptr,0},0,deliberate_status_failure},
 {"wrong",0,nullptr,{BC_BOOL,nullptr,0},0,deliberate_bad_bool},
 {"throw",0,nullptr,{BC_BOOL,nullptr,0},0,deliberate_cpp_exception},
 {"mutate",1,&byteport,{BC_BOOL,nullptr,0},0,mutate_private_buffer}};
 static BindCManifest manifest=[]{auto m=bind_builtin_c_v1;m.package="ParityNative";m.version="1";
   m.layout_count=0;m.layouts=nullptr;m.resource_count=0;m.resources=nullptr;m.operation_count=4;m.operations=ops;return m;}();
 auto host=std::make_shared<HostRegistry>();host->grant(manifest,{"fail","wrong","throw","mutate"});
 O imports,defs;
 for(std::string op:{"fail","wrong","throw","mutate"}){
  O params;if(op=="mutate")params.emplace("bytes",O{{"list","i64"}});
  imports.emplace("ffi."+op,O{{"package","ParityNative"},{"version","1"},{"abi","bind-c-v1"},{"operation",op},{"params",params},{"returns","bool"}});
  if(op=="mutate")defs.emplace(op,f(params,O{{"list","i64"}},{b("done",call("ffi."+op,{edge("bytes",r("bytes"))})),e(r("bytes"))}));
  else defs.emplace(op,f({},"bool",{e(call("ffi."+op,{}))}));
 }
 auto source=graph(std::move(defs),"fail");source.as_object().emplace("imports",std::move(imports));
 auto program=std::make_shared<const Program>(lower(source));
 Scheduler s(program,{},nullptr,1,{},1,host);
 for(auto [name,code]:std::vector<std::pair<std::string,std::string>>{{"fail","E_FFI_CALL"},{"wrong","E_FFI_ABI"},{"throw","E_HOST"}}){
  auto ctx=s.submit(name);auto execution=s.run();auto result=s.result(ctx);
  ok(result.at("status")==Json("error")&&result.at("error").at("code")==Json(code)&&execution.at("active")==Json(0),"foreign error leaked activation or escaped wrong code");
  s.release_result(ctx);
 }
 auto original=from_json(A{1,2,3});
 auto actual=s.call("mutate",{{"bytes",original}});
 ok(actual==original&&to_json(actual)==Json(A{1,2,3}),"trusted adapter mutated authoritative lexical value");
}
static void migration_and_cas(){
 auto oldt=O{{"record",O{{"x","i64"}}}},newt=O{{"record",O{{"x","i64"},{"y","i64"}}}};
 auto source=graph({
  {"main",f({{"state",oldt}},"i64",{e(p("get",{r("state"),c("x")}))})},
  {"upgrade",f({{"old",oldt}},newt,{e(O{{"op","record"},{"fields",O{{"x",p("get",{r("old"),c("x")})},{"y",c(2)}}}})})}});
 VersionStore s(source);
 auto v1=s.pin();auto data=from_json(O{{"x",3}});
 VM old(v1.program,{},nullptr,v1.revision);old.start("main",{{"state",data}});
 VM adapter(v1.program);auto converted=adapter.call("upgrade",{{"old",data}});
 ok(to_json(converted)==Json(O{{"x",3},{"y",2}}),"ordinary checked migration adapter wrong");
 auto replacement=f({{"state",newt}},"i64",{e(p("add",{p("get",{r("state"),c("x")}),p("get",{r("state"),c("y")})}))});
 reject([&]{s.bind(A{"defs","main"},replacement,1);},"E_VERSION");
 ok(s.current()==1,"incompatible edit escaped");
 auto rev=s.bind(A{"defs","main"},replacement,1,true);auto v2=s.pin(rev);
 VM fresh(v2.program,{},nullptr,rev);
 ok(old.run_slice()==VMState::Returned&&old.result().as_i64()==3&&old.root_revision()==1,"old activation migration corruption");
 ok(fresh.call("main",{{"state",converted}}).as_i64()==5&&to_json(data)==Json(O{{"x",3}}),"new explicitly approved layout wrong");
 // CAS authority comes from the real VersionStore lock, not host file names.
 std::barrier both(2);std::atomic<int> accepted{0},stale{0};
 auto try_edit=[&](int n){both.arrive_and_wait();try{s.bind(A{"defs","upgrade","body",0,"value","fields","y","value"},n,rev);++accepted;}catch(const Error& e){if(e.code=="E_VERSION")++stale;}};
 std::thread a(try_edit,7),z(try_edit,9);a.join();z.join();
 ok(accepted==1&&stale==1&&s.current()==rev+1,"CAS two writers did not serialize");
 auto current=s.current();
 auto existing=*s.pin().graph;
 auto add=s.bind(A{"defs","New.helper"},f({},"i64",{e(c(19))}),current);
 auto added=s.pin(add);VM created(added.program);
 ok(created.call("New.helper").as_i64()==19,"new definition not actually executable");
 auto unbound=s.bind(A{"defs","New.helper"},Json(),add);
 ok(*s.pin(unbound).graph==existing,"null unbind removed other keys or left ghost definition");
 // Unknown arbitrary top-level maps are not a valid program graph here.
 // Only a checked, legal semantic object can be newly installed.
 reject([&]{s.bind(A{"unknown_extra","nested","x"},7,unbound);},"E_SCHEMA");
 ok(s.current()==unbound,"rejected graph changed published head");
 auto rolled=s.rollback(1,unbound,true);auto rollback_pin=s.pin(rolled);VM restored(rollback_pin.program);
 ok(restored.call("main",{{"state",data}}).as_i64()==3&&*rollback_pin.graph==source,"rollback did not reproduce original checked graph");
}
int main(){try{counters();cell_overlap();dynamic_access_set();dynamic_group_and_deep_cancel();sibling_closure_gc();foreign_failure_and_detachment();migration_and_cas();std::cout<<"VR_NATIVE_PARITY_PASS\n";}catch(const std::exception& e){std::cerr<<"VR_NATIVE_PARITY_FAIL "<<e.what()<<"\n";return 1;}}
