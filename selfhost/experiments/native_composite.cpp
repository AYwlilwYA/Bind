#include "ir.hpp"
#include "scheduler.hpp"
#include "versions.hpp"
#include <algorithm>
#include <chrono>
#include <fstream>
#include <future>
#include <iostream>
#include <latch>
#include <map>
#include <mutex>
#include <numeric>
#include <random>
#include <set>
#include <sstream>
#include <thread>
using namespace bind;
using namespace bind::sched;
using O=Json::Object;using A=Json::Array;
using Clock=std::chrono::steady_clock;
static const A DELTA{"defs","Delta","body",0,"value","args",1,"value"};
static int64_t num(size_t n){return static_cast<int64_t>(n);}
static void expect(bool ok,const std::string& message){if(!ok)throw std::runtime_error(message);}
static int64_t ms(Clock::time_point t){return std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now()-t).count();}
static Value ints(const std::vector<int64_t>& xs){A a;for(auto x:xs)a.emplace_back(x);return from_json(a);}
static std::vector<int64_t> span(int64_t a,int64_t b){std::vector<int64_t>x(b-a);std::iota(x.begin(),x.end(),a);return x;}
static Arguments wave_args(const std::vector<int64_t>& ids,int64_t base,int64_t capacity,int64_t workers){
 return {{"ids",ints(ids)},{"initial",Value::i64(base)},{"counter",Value::text("count")},
 {"workers",Value::i64(workers)},{"pending",Value::i64(capacity)},{"cancel_mod",Value::i64(137)},{"append_event",Value::boolean(true)}};
}
static Json expected(int64_t id,int64_t base,int64_t delta,bool retried){
 int64_t n=id%5;
 return O{{"id",id},{"value",base+n*(n+1)/2+delta},{"retried",retried}};
}
static Json sweep_json(const Sweep& s){return O{{"live",num(s.live)},{"marked",num(s.marked)},{"reclaimed",num(s.reclaimed)},{"finalizer_failures",num(s.finalizer_failures.size())}};}
static Json versions_json(const VersionSweep& s){A removed;for(auto v:s.removed)removed.emplace_back(int64_t(v));return O{{"live",num(s.live)},{"reclaimed",num(s.reclaimed)},{"head",int64_t(s.head)},{"removed",removed}};}
static Json waves(const Json& source,int64_t n,int64_t workers){
 auto begin=Clock::now();
 VersionStore store(source);auto oldpin=store.pin();
 auto old_ids=span(0,n/2),new_ids=span(n/2,n);
 auto extra_old=span(n,n+17),extra_new=span(n+17,n+31);
 std::mt19937 rng(41);std::shuffle(extra_old.begin(),extra_old.end(),rng);std::shuffle(extra_new.begin(),extra_new.end(),rng);
 Scheduler s(oldpin.program,Limits{20'000'000,65'536},nullptr,oldpin.revision);
 s.cells().create("count",Value::i64(0));
 auto old=s.submit("Wave",wave_args(old_ids,10,n/2+64,workers));
 s.post(old,"append",ints(extra_old),1);
 auto partial=s.run({},65);
 auto oldstatus=s.result(old).at("status").as_text();
 expect(oldstatus!="returned"&&oldstatus!="error"&&oldstatus!="cancelled","old activation must remain live before edit");
 auto rev2=store.bind(DELTA,Json(2),oldpin.revision);auto newpin=store.pin(rev2);
 s.set_head(newpin.program,rev2);
 auto fresh=s.submit("Wave",wave_args(new_ids,100,n-n/2+64,workers));
 s.post(fresh,"append",ints(extra_new),1);
 oldpin={};expect(store.collect().live==2,"active old version must remain pinned");
 auto execution=s.run();
 size_t returned=0,cancelled=0,retries=0,commits=0;
 std::set<int64_t> seen;
 A allrows;
 auto inspect=[&](uint64_t ctx,std::vector<int64_t> ids,const std::vector<int64_t>& extra,int64_t base,int64_t delta,uint64_t rev){
  ids.insert(ids.end(),extra.begin(),extra.end());
  auto row=s.result(ctx);
  expect(row.at("status")==Json("returned"),"Wave did not return: "+dump(row).substr(0,500));
  expect(row.at("version")==Json(int64_t(rev)),"Wave wrong version");
  auto rows=row.at("value").as_array();expect(rows.size()==ids.size(),"group join missing/duplicated registrations");
  for(size_t i=0;i<rows.size();++i){
   auto item=rows[i];auto id=ids[i];expect(seen.insert(id).second,"duplicate task ID");
   expect(item.at("version")==Json(int64_t(rev)),"child wrong version");
   auto receipts=item.at("commits").as_array();expect(receipts.size()<=1,"duplicate transaction");
   for(auto& receipt:receipts)expect(receipt.at("committed").as_bool(),"noncommitted receipt");
   commits+=receipts.size();
   auto status=item.at("status").as_text();
   if(status=="returned"){
    expect(item.at("value")==expected(id,base,delta,id%97==0),"graph result differs from independent arithmetic oracle at "+std::to_string(id)+": "+dump(item));
    expect(receipts.size()==1,"successful work missing commit");++returned;retries+=id%97==0;
   }else {expect(status=="cancelled"&&id%137==0,"unexpected worker result "+dump(item));++cancelled;}
   allrows.emplace_back(O{{"task_id",id},{"outcome",std::move(item)}});
  }
  s.release_result(ctx);
 };
 inspect(old,old_ids,extra_old,10,1,1);inspect(fresh,new_ids,extra_new,100,2,rev2);
 expect(returned+cancelled==size_t(n+31),"total group coverage wrong");
 auto [cellrev,value]=s.cells().read_version("count");
 expect(value.as_i64()==num(commits)&&cellrev==commits&&s.commit_receipts().as_array().size()==commits,"cell and receipt count mismatch");
 expect(execution.at("active")==Json(0)&&execution.at("scheduled")==Json(0),"unfinished scheduled work");
 expect(execution.at("spawns")==Json(n+31),"spawn count mismatch");
 auto before=s.heap().live();auto sweep=s.collect();
 expect(sweep.live==0&&sweep.finalizer_failures.empty(),"wave leaked heap roots");
 auto reclaimed=store.collect();expect(reclaimed.live==1,"wave leak old version");
 return O{{"registered",n+31},{"returned",num(returned)},{"cancelled",num(cancelled)},{"retry_waits",num(retries)},
 {"commits",num(commits)},{"cell_revision",int64_t(cellrev)},{"versions",A{1,int64_t(rev2)}},
 {"old_before_edit",oldstatus},{"partial_execution",partial},{"execution",execution},{"heap_before",num(before)},
 {"heap_after",sweep_json(sweep)},{"version_sweep",versions_json(reclaimed)},{"rows",std::move(allrows)},{"elapsed_ms",ms(begin)}};
}
static Json threaded(const Json& source,int64_t n,int64_t workers){
 auto begin=Clock::now();
 VersionStore store(source);auto p1=store.pin();
 auto heap=std::make_shared<Heap>();
 CellStore cells;cells.create("count",Value::i64(0));
 auto old_ids=span(0,n/2),new_ids=span(n/2,n);
 auto extra_old=span(n,n+18),extra_new=span(n+18,n+37);
 std::latch go(1),extras(1);std::atomic<bool> signalled{false};
 std::promise<void> started;auto ready=started.get_future();
 std::mutex lock;std::map<uint64_t,std::pair<int64_t,uint64_t>> wanted;
 std::set<int64_t> all_cancelled;
 std::vector<int64_t> selected=span(0,n+37);
 std::mt19937 rng(20261228);std::shuffle(selected.begin(),selected.end(),rng);
 for(size_t i=0;i<std::max<size_t>(1,selected.size()/67);++i)all_cancelled.insert(selected[i]);
 Value old_closure;
 {VM maker(p1.program,{},heap,p1.revision);old_closure=maker.call("MakeWork",{{"initial",Value::i64(10)}});}
 expect(heap->alive(old_closure.as_ref()),"old shared closure missing");
 auto group=std::make_unique<ThreadGroup>(workers,n+128);
 struct OpenGates {std::latch& go;std::latch& extra;bool active=true;void open(){if(active){active=false;extra.count_down();go.count_down();}}~OpenGates(){open();}} gates{go,extras};
 using Fn=TaskContext::Function;
 auto callback=[&](int64_t id,VersionPin pin,Value closure)->Fn{
  return [&,id,pin=std::move(pin),closure=std::move(closure)](TaskContext& task){
   // An actual old-program activation has already invoked the shared closure
   // when the migration gate opens. The Wave separately proves a suspended
   // activation and children keep their source revision.
   if(!signalled.exchange(true)){
    try {VM probe(pin.program,{},heap,pin.revision);
    expect(probe.call("CallWork",{{"f",closure},{"n",Value::i64(0)}}).as_i64()==11,"first old closure incorrect");
    started.set_value();}catch(...){started.set_exception(std::current_exception());throw;}
   }
   go.wait();task.token.check();
   if(id%19==0)std::this_thread::yield();
   return run_thread_vm(pin.program,"ThreadWorker",{{"f",closure},{"id",Value::i64(id)},{"counter",Value::text("count")}},
      cells,task.shared_token,Limits{20'000'000,65'536},pin.revision,heap);
  };
 };
 auto record=[&](uint64_t ticket,int64_t id,uint64_t revision){
  {std::lock_guard l(lock);expect(wanted.emplace(ticket,std::make_pair(id,revision)).second,"duplicate registration");}
  if(all_cancelled.count(id))group->cancel(ticket);
 };
 // Ensure the first admitted old worker is not pre-cancelled before it gives
 // evidence of a real invocation. No expected cancellation is silently lost.
 if(!old_ids.empty()&&all_cancelled.count(old_ids.front())){
   auto it=std::find_if(old_ids.begin(),old_ids.end(),[&](auto i){return !all_cancelled.count(i);});
   if(it!=old_ids.end())std::iter_swap(old_ids.begin(),it);
 }
 expect(!old_ids.empty()&&!all_cancelled.count(old_ids.front()),"need one first uncancelled old task");
 for(auto id:old_ids)record(group->submit(callback(id,p1,old_closure)),id,1);
 expect(ready.wait_for(std::chrono::seconds(30))==std::future_status::ready,"no actual old worker reached gate");ready.get();
 auto rev2=store.bind(DELTA,Json(2),1);auto p2=store.pin(rev2);Value new_closure;
 {VM maker(p2.program,{},heap,p2.revision);new_closure=maker.call("MakeWork",{{"initial",Value::i64(100)}});
  expect(maker.call("CallWork",{{"f",old_closure},{"n",Value::i64(0)}}).as_i64()==11,"old captured version changed through new root");
  expect(maker.call("CallWork",{{"f",new_closure},{"n",Value::i64(0)}}).as_i64()==102,"new captured version missing edit");}
 expect(store.collect().live==2,"old closure should pin old version");
 for(auto id:new_ids)record(group->submit(callback(id,p2,new_closure)),id,rev2);
 auto producer=[&](std::vector<int64_t> ids,VersionPin pin,Value closure){
  return group->submit([&,ids=std::move(ids),pin=std::move(pin),closure=std::move(closure)](TaskContext& task){
   extras.wait();for(auto id:ids)record(task.spawn(callback(id,pin,closure)),id,pin.revision);return Json("producer");
  });
 };
 auto prod1=producer(extra_old,p1,old_closure),prod2=producer(extra_new,p2,new_closure);
 group->seal();gates.open();
 auto rows=group->join();const auto peak=group->peak_active();group.reset();
 std::set<std::thread::id> threads;std::set<int64_t> ids;
 size_t returned=0,cancelled=0,commits=0,cancelled_commits=0,retries=0;
 int64_t sum=0;
 A values,allrows;
 for(const auto& row:rows){
  if(row.id==prod1||row.id==prod2){expect(row.status=="returned"&&row.value==Json("producer")&&row.commits==0,"dynamic producer failed");continue;}
  expect(wanted.count(row.id)>0,"unregistered result");
  auto [id,version]=wanted.at(row.id);expect(ids.insert(id).second,"duplicate id in joined rows");
  threads.insert(row.thread);commits+=row.commits;expect(row.commits<=1,"duplicate commit");
  if(row.status=="returned"){
   expect(row.value.at("version")==Json(int64_t(version)),"worker revision mismatch");
   auto value=row.value.at("value");
   expect(value==expected(id,version==1?10:100,version==1?1:2,false),"thread result wrong: "+dump(value));
   auto receipts=row.value.at("commits").as_array();expect(row.commits==1&&receipts.size()==1&&receipts[0].at("committed").as_bool(),"thread result missing actual commit");
   retries+=receipts[0].at("attempts").as_int()-1;
   ++returned;auto x=value.at("value").as_int();values.emplace_back(x);sum+=x;
  }else{
   expect(row.status=="cancelled"&&all_cancelled.count(id)>0,"unexpected native worker failure "+row.error+" "+row.message);
   ++cancelled;cancelled_commits+=row.commits;
  }
  allrows.emplace_back(O{{"task_id",id},{"revision",int64_t(version)},{"outcome",row.json()}});
 }
 expect(wanted.size()==size_t(n+37)&&ids.size()==wanted.size(),"dynamic admission coverage");
 expect(returned+cancelled==wanted.size()&&commits==returned+cancelled_commits,"terminal and commit total mismatch");
 auto [cellrev,count]=cells.read_version("count");
 expect(cellrev==commits&&count.as_i64()==num(commits),"thread transaction exact count");
 expect(threads.size()>=static_cast<size_t>(std::min<int64_t>(2,workers)),"native OS worker overlap not exercised");
 expect(peak>=static_cast<size_t>(std::min<int64_t>(2,workers)),"native group had no concurrency");
 auto before=heap->live();
 // join() must have discarded callback captures. Heap collection is at a
 // true quiescent point after joined native workers, not a racing sweep.
 old_closure=Value{};new_closure=Value{};p1={};p2={};
 auto sweep=heap->collect(cells.roots());
 expect(sweep.live==0&&sweep.finalizer_failures.empty(),"threaded heap roots leak");
 auto reclaimed=store.collect();expect(reclaimed.live==1,"threaded old revision pinned after all workers joined");
 return O{{"registered",n+37},{"returned",num(returned)},{"cancelled",num(cancelled)},{"commits",num(commits)},
 {"cancelled_after_commit",num(cancelled_commits)},{"conflict_retries",num(retries)},{"cell_revision",int64_t(cellrev)},
 {"actual_os_threads",num(threads.size())},{"peak_active",num(peak)},{"producer_count",2},
 {"versions",A{1,int64_t(rev2)}},{"sum_returned",sum},{"random_cancel_requests",num(all_cancelled.size())},
 {"heap_before",num(before)},{"heap_after",sweep_json(sweep)},{"version_sweep",versions_json(reclaimed)},
 {"snapshot",store.export_snapshot()},{"values",std::move(values)},{"rows",std::move(allrows)},{"elapsed_ms",ms(begin)}};
}
static Json scales(const Json& graph){
 auto program=std::make_shared<const Program>(lower(graph));
 A trials;
 for(int64_t n:{0,1,100,10000,100000}){
  auto begin=Clock::now();Scheduler s(program,Limits{20'000'000,65'536});
  auto ctx=s.submit("Scale.main",{{"n",Value::i64(n)}});auto execution=s.run();
  auto row=s.result(ctx);
  if(row.at("status")!=Json("returned"))throw std::runtime_error("scale "+std::to_string(n)+": "+dump(row));
  const auto& values=row.at("value").as_array();
  expect(values.size()==size_t(n),"scale registered count");
  int64_t total=0;
  for(int64_t i=0;i<n;++i){
   const auto& item=values[size_t(i)];
   expect(item.at("status")==Json("returned")&&item.at("version")==Json(1)&&item.at("value")==Json(i),"scale ordered result at "+std::to_string(i));
   total+=item.at("value").as_int();
  }
  expect(total==n*(n-1)/2&&execution.at("spawns")==Json(n),"scale independent sum/registration");
  expect(execution.at("active")==Json(0)&&execution.at("scheduled")==Json(0),"scale active/scheduled leak");
  s.release_result(ctx);auto gc=s.collect();expect(gc.live==0,"scale heap leak");
  trials.emplace_back(O{{"tasks",n},{"sum",total},{"execution",execution},{"heap_after",sweep_json(gc)},{"elapsed_ms",ms(begin)}});
 }
 auto begin=Clock::now();VersionStore store(graph);auto v1=store.pin();
 Scheduler s(v1.program,Limits{20'000'000,65'536},nullptr,1);
 std::vector<uint64_t> old,fresh;for(int i=0;i<5000;++i)old.push_back(s.submit("Hot.root",{{"x",Value::i64(0)}}));
 s.run({},5000);expect(s.result(old[0]).at("status")!=Json("returned"),"old root unexpectedly finished before hot edit");
 auto v=store.bind(A{"defs","Hot.add","body",0,"value","args",1,"value"},Json(2),1);auto v2=store.pin(v);s.set_head(v2.program,v);
 for(int i=0;i<5000;++i)fresh.push_back(s.submit("Hot.root",{{"x",Value::i64(0)}}));
 v1={};expect(store.collect().live==2,"active old roots lost pin");
 auto execution=s.run();int64_t total=0;
 for(auto cid:old){auto row=s.result(cid);expect(row.at("status")==Json("returned")&&row.at("version")==Json(1)&&row.at("value")==Json(1),"old nested result wrong");total+=row.at("value").as_int();s.release_result(cid);}
 for(auto cid:fresh){auto row=s.result(cid);expect(row.at("status")==Json("returned")&&row.at("version")==Json(int64_t(v))&&row.at("value")==Json(2),"fresh nested result wrong");total+=row.at("value").as_int();s.release_result(cid);}
 expect(total==15000,"hot sum wrong");auto gc=s.collect();auto reclaimed=store.collect();expect(gc.live==0&&reclaimed.live==1,"hot resources not released");
 return O{{"ok",true},{"dynamic",trials},{"hot",O{{"old",5000},{"new",5000},{"sum",total},{"execution",execution},
 {"heap_after",sweep_json(gc)},{"version_sweep",versions_json(reclaimed)},{"elapsed_ms",ms(begin)}}}};
}
int main(int argc,char** argv){
 try{
  bool scale=argc==3&&std::string(argv[1])=="--scales";
  if(!scale&&argc!=4)throw std::runtime_error("native-composite GRAPH TASKS THREADS | --scales GRAPH");
  std::ifstream f(argv[scale?2:1]);std::stringstream buf;buf<<f.rdbuf();expect(bool(f),"cannot read graph");
  auto graph=parse(buf.str());
  if(scale){std::cout<<dump(scales(graph))<<"\n";return 0;}
  int64_t n=std::stoll(argv[2]),workers=std::stoll(argv[3]);expect(n>=20&&n<=100000&&workers>=2&&workers<=64,"invalid composite scale");
  auto wave=waves(graph,n,workers);
  auto thread=threaded(graph,n,workers);
  std::cout<<dump(O{{"ok",true},{"tasks",n},{"wave",std::move(wave)},{"threaded",std::move(thread)}})<<"\n";
 }catch(const std::exception& e){std::cerr<<"COMPOSITE_FAIL "<<e.what()<<"\n";return 1;}
}
