// Exact original frozen VR graph, native checked execution. No generated
// wrapper definitions, mocks, precomputed results, or Python runtime calls.
#include "scheduler.hpp"
#include "versions.hpp"
#include "digest.hpp"
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <set>
#include <vector>
using namespace bind;
using namespace bind::sched;
using O=Json::Object;using A=Json::Array;
static const char* GRAPH_SHA="69b440474fd490693139b414f96bbe6d703b366e47d115a09087f71c7fc8ec94";
static void check(bool b,const std::string& m){if(!b)throw std::runtime_error(m);}
static Json source(){
 const auto* root=std::getenv("BIND_VR_REFERENCE");
 auto path=std::filesystem::path(root?root:"../bind-vr-frozen-1241")/"examples/legacy_combined.json";
 std::ifstream f(path,std::ios::binary);check(bool(f),"frozen VR source is missing: "+path.string());
 std::stringstream buffer;buffer<<f.rdbuf();auto bytes=buffer.str();
 check(sha256_bytes(bytes)==GRAPH_SHA,"original VR source digest changed");
 return parse(bytes);
}
static Value v(int64_t n){return Value::i64(n);}
static Json gc_json(const Sweep& s){
 return O{{"marked",int64_t(s.marked)},{"reclaimed",int64_t(s.reclaimed)},{"live",int64_t(s.live)},{"finalizer_failures",int64_t(s.finalizer_failures.size())}};
}
static void quiescent(const Json& metrics){
 check(metrics.at("active")==Json(0)&&metrics.at("ready")==Json(0)&&metrics.at("scheduled")==Json(0)&&metrics.at("quiescent")==Json(true),"scheduler retained active tasks/events");
}
static void released(Scheduler& s,uint64_t id){
 s.release_result(id);check(s.result(id).at("status")==Json("unknown"),"released result still retained");
}
static void closure_chain(std::shared_ptr<const Program> program){
 Scheduler s(program,Limits{5'000'000,65'536},nullptr,1,{},1);
 std::vector<uint64_t> outcomes;
 auto run=[&](std::string_view target,const Arguments& args=Arguments{}){
  auto id=s.submit(target,args);outcomes.push_back(id);quiescent(s.run());
  check(s.result(id).at("status")==Json("returned"),"native function failed: "+dump(s.result(id)));
  return s.value(id);
 };
 auto invoke=[&](Ref f,const Arguments& args){
  auto id=s.submit_closure(f,args);outcomes.push_back(id);quiescent(s.run());
  check(s.result(id).at("status")==Json("returned"),"native closure failed: "+dump(s.result(id)));
  return s.value(id);
 };
 check(to_json(run("Demo"))==Json(O{{"before",16},{"after",26}}),"exact Demo wrong");
 auto a=s.submit("Make",{{"initial",v(10)}}),b=s.submit("Make",{{"initial",v(100)}});
 outcomes.push_back(a);outcomes.push_back(b);quiescent(s.run());
 check(s.result(a).at("status")==Json("returned")&&s.result(b).at("status")==Json("returned"),"two concurrent Make roots did not finish");
 auto av=s.value(a),bv=s.value(b);
 auto af=av.as_record().at("f").as_ref(),aset=av.as_record().at("set").as_ref();
 auto bf=bv.as_record().at("f").as_ref(),bset=bv.as_record().at("set").as_ref();
 auto ca=s.heap().closure(af),cas=s.heap().closure(aset),cb=s.heap().closure(bf),cbs=s.heap().closure(bset);
 check(ca.captures.size()==1&&cas.captures.size()==1&&cb.captures.size()==1&&cbs.captures.size()==1,"wrong closure capture arity");
 auto acell=ca.captures.begin()->second,bcell=cb.captures.begin()->second;
 check(acell==cas.captures.begin()->second&&bcell==cbs.captures.begin()->second&&acell!=bcell,"Make sibling capture must share within one context and differ between instances");
 check(ca.program==program&&cb.program==program&&ca.revision==1&&cb.revision==1,"closures lost exact checked Program pin");
 check(invoke(af,{{"n",v(3)}}).as_i64()==16,"a.f(3) initial wrong");
 invoke(aset,{{"value",v(20)}});
 check(invoke(af,{{"n",v(3)}}).as_i64()==26,"a.f(3) after shared cell change wrong");
 check(invoke(bf,{{"n",v(3)}}).as_i64()==106,"independent b.f changed");
 auto before_cancel=s.run({},0).at("steps").as_int();
 auto x=s.submit_closure(af,{{"n",v(500)}}),y=s.submit_closure(bf,{{"n",v(20)}});
 outcomes.push_back(x);outcomes.push_back(y);
 auto partial=s.run({},40);
 check(partial.at("steps").as_int()-before_cancel==40,"native closure cancel cutoff not exact 40 dispatches");
 check(s.result(x).at("status")==Json("ready")&&s.result(y).at("status")==Json("ready"),"closure roots not both live at cancellation");
 auto x_position=s.debug_position(x),y_position=s.debug_position(y);
 check(s.cancel(x),"cancel original long closure activation failed");
 auto cancelled=s.result(x);
 check(cancelled.at("status")==Json("cancelled")&&cancelled.at("error").at("code")==Json("E_CANCELLED")&&cancelled.at("value").is_null(),"cancelled closure returned a value");
 quiescent(s.run());check(s.result(x)==cancelled,"cancelled closure resumed/changed");
 check(s.result(y).at("status")==Json("returned")&&s.value(y).as_i64()==310,"independent closure did not survive cancellation");
 check(invoke(af,{{"n",v(0)}}).as_i64()==20,"cancellation destroyed retained closure/capture");
 // Only the final uncontended deep call uses a wide native VM quantum:
 // no second interpreter or changed graph and no change to the earlier exact
 // 40-tick concurrent cancellation experiment.
 s.set_quantum(1000);
 auto deep=s.submit_closure(af,{{"n",v(10'000)}});outcomes.push_back(deep);
 auto finished=s.run();quiescent(finished);
 check(s.result(deep).at("status")==Json("returned")&&s.value(deep).as_i64()==50'005'020,"original 10001-frame recursion result incorrect");
 check(finished.at("peak_contexts").as_int()>=10'001,"did not actually enter original 10001 frame chain");
 auto before=s.collect();
 check(before.live>0&&s.heap().alive(af)&&s.heap().alive(bf)&&s.heap().alive(acell)&&s.heap().alive(bcell),"explicit retained roots did not survive GC");
 for(auto id:outcomes)released(s,id);
 auto after=s.collect();
 check(after.live==0&&s.heap().live()==0&&after.finalizer_failures.empty()&&!s.heap().alive(af)&&!s.heap().alive(bf)&&!s.heap().alive(acell)&&!s.heap().alive(bcell),"all original closure/cell roots not reclaimed");
 std::cout<<dump(O{{"case","frozen_exact_closures_recursion_cancellation_gc"},{"graph_sha256",GRAPH_SHA},
 {"demo",O{{"before",16},{"after",26}}},{"a_initial",16},{"a_modified",26},{"b_independent",106},
 {"cancel_cutoff_native_dispatches",40},{"cancel_x_position",x_position},{"other_position",y_position},{"cancelled",cancelled},
 {"other_returned",310},{"retained_after_cancel",20},{"deep",50'005'020},{"peak_contexts",finished.at("peak_contexts")},
 {"retained_gc",gc_json(before)},{"released_result_count",int64_t(outcomes.size())},{"final_gc",gc_json(after)}})<<"\n";
}
static Arguments scan_args(Json input){return {{"input",from_json(input)}};}
static void scan_result(Scheduler& s,uint64_t ctx,const std::string& reason,const Json& value){
 auto result=s.result(ctx);
 check(result.at("status")==Json("returned")&&result.at("reason")==Json(reason)&&result.at("value")==value,"Scan result mismatch: "+dump(result));
}
// Compare the actual VM's active frame/roots with the original Python step20
// trace. The source AST tick enters inner len(row) before its argument; the
// lowered VM has already loaded cell_index and its next instruction loads row.
static Json equivalent_scan_checkpoint(std::shared_ptr<const Program> program,const Arguments& args,int ticks){
 VM scan(program);scan.start("Scan",args);
 check(scan.run_slice(ticks)==VMState::Ready&&scan.steps()==uint64_t(ticks),"VM did not stop exact native instruction cutoff");
 const auto& code=program->functions.at(program->by_id.at("Scan")).code;
 auto pos=scan.debug_position();
 check(pos.at("definition")==Json("Scan"),"debug position not original Scan");
 auto pc=pos.at("pc").as_int();
 auto roots=scan.roots();auto row=args.at("input").as_list().at(0);
 check(roots.size()==(ticks==18?5:6)&&roots[0]==args.at("input")&&roots[1].as_i64()==0&&roots[2]==row&&roots[3].as_i64()==0&&roots[4].as_i64()==0,"Scan local/operand checkpoint not actual first inner loop");
 if(ticks==18){
  check(pc==20&&code[pc].op==Op::Load&&code[pc].path=="$/defs/Scan/body/1/body/3/cond/args/1/args/0","native 18-tick checkpoint is not inner len(row) before argument");
 }else{
  check(pc==22&&roots[5].as_i64()==1000&&code[pc].op==Op::Prim&&code[pc].path=="$/defs/Scan/body/1/body/3/cond","native20 did not land immediately after len(row)");
 }
 scan.cancel("cancelled");
 check(scan.state()==VMState::Cancelled&&scan.trap()&&scan.trap()->code=="E_CANCELLED"&&scan.active_contexts().empty(),"direct Scan cancellation did not clear frames");
 check(scan.run_slice()==VMState::Cancelled&&scan.steps()==uint64_t(ticks),"cancelled direct Scan resumed work");
 check(scan.collect().live==0,"direct Scan heap retained");
 return O{{"native_ticks",ticks},{"position",std::move(pos)},{"next_source_path",code[pc].path},{"row_index",0},{"row_len",1000},{"cell_index",0},{"item_bound",false},{"cancelled",true}};
}
static void scan_chain(const Json& graph,std::shared_ptr<const Program> program){
 Scheduler s(program,{},nullptr,1,{},1);std::vector<uint64_t> outcomes;
 const std::vector<std::tuple<Json,std::string,Json>> cases={
 {A{A{"more","skip",O{{"fault","bad"}}},A{},A{"more","found"},O{{"fault","bad"}}},"ok","found"},
 {A{A{"more",O{{"fault","read failed"}}}},"error",O{{"fault","read failed"}}},
 {A{A{},A{"more"}},"ok","not-found"},
 {A{O{{"fault","row read"}}},"error",O{{"fault","row read"}}}};
 for(const auto& [rows,reason,value]:cases){
  auto ctx=s.submit("Scan",scan_args(rows));outcomes.push_back(ctx);quiescent(s.run());scan_result(s,ctx,reason,value);
 }
 A items(1000,Json("more"));auto args=scan_args(A{items});
 const auto equivalent=equivalent_scan_checkpoint(program,args,18);
 const auto native20=equivalent_scan_checkpoint(program,args,20);
 // Exact 20 turns, not an arbitrary long scan or replacement recursion.
 auto pending=s.submit("Scan",args);outcomes.push_back(pending);
 auto initial_steps=s.run({},0).at("steps").as_int();
 auto partial=s.run({},20);
 check(partial.at("steps").as_int()-initial_steps==20&&s.result(pending).at("status")==Json("ready"),"actual scheduler did not stop Scan after20 dispatches");
 auto checkpoint=s.debug_position(pending);check(checkpoint.at("pc")==Json(22),"scheduler Scan point differs from measured direct native 20");
 // Register independent Scan after the exact cutoff, before cancelling the
 // original context. It must still be live at the cancel transition.
 auto independent=s.submit("Scan",scan_args(A{A{"found"}}));outcomes.push_back(independent);
 check(s.result(independent).at("status")==Json("ready"),"independent root not live before cancel");
 check(s.cancel(pending),"actual pending Scan cancellation failed");
 auto cancelled=s.result(pending);check(cancelled.at("status")==Json("cancelled")&&cancelled.at("error").at("code")==Json("E_CANCELLED"),"Scan cancel not terminal");
 quiescent(s.run());scan_result(s,independent,"ok","found");
 check(s.result(pending)==cancelled&&!s.cancel(pending),"cancelled original Scan resumed or cancelled again");
 for(auto id:outcomes)released(s,id);
 auto gc=s.collect();check(gc.live==0&&gc.finalizer_failures.empty(),"Scan results/heap not released");
 // Original frozen exact source edit: only the inner error exit, unchanged
 // found case, actual VersionStore lower and pin.
 VersionStore store(graph);auto pin=store.pin();
 Json::Array where{"defs","Scan","body",1,"body",3,"body",2,"else",0,"else",0};
 const Json* target=pin.graph.get();for(const auto& segment:where)target=segment.is_int()?&target->as_array().at(segment.as_int()):&target->at(segment.as_text());
 check(target->at("op")==Json("end")&&target->at("reason")==Json("error"),"exact original scan edit target differs");
 auto changed=store.bind(where,O{{"op","end"},{"reason","ok"},{"value",O{{"op","const"},{"value","from-handler"}}}},pin.revision);
 auto newest=store.pin(changed);
 Scheduler fresh(newest.program,{},nullptr,newest.revision);
 auto f=fresh.submit("Scan",scan_args(A{A{O{{"fault","bad cell"}}}})),g=fresh.submit("Scan",scan_args(A{A{"found"}}));
 quiescent(fresh.run());scan_result(fresh,f,"ok","from-handler");scan_result(fresh,g,"ok","found");
 released(fresh,f);released(fresh,g);check(fresh.collect().live==0,"edited Scan leaked");
 // Old pinned original graph unchanged: same fault still reason error.
 Scheduler old(pin.program,{},nullptr,pin.revision);
 auto h=old.submit("Scan",scan_args(A{A{O{{"fault","bad cell"}}}}));quiescent(old.run());
 scan_result(old,h,"error",O{{"fault","bad cell"}});released(old,h);check(old.collect().live==0&&*pin.graph==graph,"old Scan changed");
 std::cout<<dump(O{{"case","frozen_exact_scan_early_exit_errors_cancel_change"},{"graph_sha256",GRAPH_SHA},
 {"original_cases",4},{"python_ast_ticks",20},{"equivalent_native_checkpoint",equivalent},{"native20_checkpoint",native20},
 {"scheduler20_position",checkpoint},{"cancelled",cancelled},{"independent_root","found"},{"changed_fault","from-handler"},
 {"unchanged_found","found"},{"old_fault_reason","error"},{"final_gc",gc_json(gc)}})<<"\n";
}
int main(){
 try{
  auto graph=source();auto program=std::make_shared<const Program>(lower(graph));
  closure_chain(program);scan_chain(graph,program);
  std::cout<<"V11_EXACT_LEGACY_PASS\n";return 0;
 }catch(const std::exception& e){std::cerr<<"V11_EXACT_LEGACY_FAIL "<<e.what()<<"\n";return 1;}
}
