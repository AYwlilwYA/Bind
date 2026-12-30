// Bind detached concrete Float closed generic-data helper read-only projection.
// The exact new sealed independent checked loader alone derives seeds; no VM/host/emit.
#include "checked_ir_v5.hpp"
#include "canonical_identity.hpp"
#include "digest.hpp"
#include "semantic_float.hpp"
#include "semantic_int.hpp"
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <set>
#include <string>
using bind::Json; using O=Json::Object; using A=Json::Array;
namespace {
constexpr size_t kMaxInput=2*1024*1024, kMaxOutput=1024*1024, kMaxRows=4096;
void need(bool x,const char* c,const char* m){if(!x)throw bind::Error(c,m);}
std::string read(const std::filesystem::path& p){
 std::error_code ec;need(std::filesystem::is_regular_file(p,ec),"E_IO","regular checked IR required");
 std::ifstream f(p,std::ios::binary); need(bool(f),"E_IO","cannot open IR");
 std::string s;char b[16384]; while(f){f.read(b,sizeof b);auto n=size_t(f.gcount());need(n<=kMaxInput-s.size(),"E_RESOURCE","bounded IR bytes");s.append(b,n);}
 need(!f.bad(),"E_IO","IR read failure");return s;
}
bool positive(const Json& t,size_t depth,size_t& nodes){
 if(depth>32||++nodes>4096)return false;
 if(t.is_text()){const auto& s=t.as_text();if(s=="any")return false;return s=="unit"||s=="bool"||s=="i64"||s=="text";}
 if(auto f=bind::float_type(t))return t==bind::canonical_float_json(*f);
 if(auto i=bind::integer_type(t))return bind::executable_int(*i)&&t==bind::canonical_integer_json(*i);
 if(!t.is_object()||t.as_object().size()!=1)return false;
 const auto& [kind,term]=*t.as_object().begin();
 if(kind=="list")return positive(term,depth+1,nodes);
 if(kind!="record")return false;
 if(!term.is_object())return false;
 for(const auto& [_,v]:term.as_object())if(!positive(v,depth+1,nodes))return false;
 return true;
}
// Read-only precise projection for the independently admitted straight-line
// caller slice. Do not invent stack provenance at joins: refuse unsupported
// preceding instructions. The sealed loader has already proved all sites.
int64_t creation_at(const bind::Program& p,const bind::ClosedFloatAdmission& token,
                    size_t caller,size_t call_pc,size_t actual_position){
 const auto& fn=p.functions.at(caller);std::vector<int64_t> stack;
 auto pop=[&](size_t n){need(n<=stack.size(),"E_EVIDENCE","checked straight-line stack");stack.resize(stack.size()-n);};
 for(size_t pc=0;pc<call_pc;++pc){
  const auto& i=fn.code[pc];
  switch(i.op){
  case bind::Op::Load:case bind::Op::Const:case bind::Op::ConstInt:case bind::Op::ConstFloat:
   stack.push_back(-1);break;
  case bind::Op::Closure:
   need(i.a>=0&&size_t(i.a)<p.functions.size()&&token.construct_permitted(uint32_t(caller),uint32_t(pc),uint32_t(i.a)),"E_EVIDENCE","checked direct creation site token");
   pop(i.edges.size());stack.push_back(int64_t(pc));break;
  case bind::Op::Call:pop(i.edges.size());stack.push_back(-1);break;
  case bind::Op::Record:case bind::Op::List:
   need(i.a>=0,"E_EVIDENCE","checked data arity");pop(size_t(i.a));stack.push_back(-1);break;
  default:throw bind::Error("E_EVIDENCE","precise generic creation projection requires supported straight-line caller");
  }
 }
 const auto& call=fn.code.at(call_pc);
 need(call.edges.size()<=stack.size()&&actual_position<call.edges.size(),"E_EVIDENCE","checked generic operand position");
 auto pc=stack[stack.size()-call.edges.size()+actual_position];
 need(pc>=0&&size_t(pc)<call_pc,"E_EVIDENCE","generic callable argument lacks precise direct creation PC");
 return pc;
}
Json resolved_data(const Json& t,const Json& seeds,size_t depth,size_t& nodes){
 need(depth<=32&&++nodes<=4096,"E_RESOURCE","bounded resolved data projection");
 if(t.is_text()&&seeds.contains(t.as_text()))return seeds.at(t.as_text());
 size_t n=0;if(positive(t,0,n))return t;
 need(t.is_object()&&t.as_object().size()==1,"E_EVIDENCE","ordinary data pattern");
 if(t.contains("list"))return O{{"list",resolved_data(t.at("list"),seeds,depth+1,nodes)}};
 need(t.contains("record")&&t.at("record").is_object(),"E_EVIDENCE","ordinary record pattern only");
 O fields;for(const auto& [k,v]:t.at("record").as_object())fields.emplace(k,resolved_data(v,seeds,depth+1,nodes));
 return O{{"record",std::move(fields)}};
}
Json precise_instance(const bind::Program& p,const bind::ClosedFloatAdmission& token,
                      size_t caller,size_t pc,const bind::Instruction& call,const Json& seeds){
 const auto& g=p.functions.at(size_t(call.a));size_t slot=g.ports.size();
 for(size_t k=0;k<g.param_types.size();++k)if(g.param_types[k].is_object()&&g.param_types[k].contains("closure")){
  need(slot==g.ports.size(),"E_EVIDENCE","single callable formal");slot=k;
 }
 need(slot<g.ports.size(),"E_EVIDENCE","generic callable formal missing");
 auto e=std::find(call.edges.begin(),call.edges.end(),uint32_t(slot));
 need(e!=call.edges.end(),"E_EVIDENCE","exact callable stable edge");
 const auto origin=creation_at(p,token,caller,pc,size_t(e-call.edges.begin()));
 const auto& create=p.functions[caller].code.at(size_t(origin));
 need(create.op==bind::Op::Closure&&create.a>=0&&size_t(create.a)<p.functions.size()&&token.construct_permitted(uint32_t(caller),uint32_t(origin),uint32_t(create.a)),
      "E_EVIDENCE","actual checked creation target");
 const auto& f=p.functions[size_t(create.a)];
 need(f.type_params.empty()&&f.effect_mask==0&&create.refs.size()==create.edges.size(),"E_EVIDENCE","actual concrete pure target/capture metadata");
 std::set<uint32_t> captured;A caps;
 for(size_t j=0;j<create.edges.size();++j){
  auto index=create.edges[j];need(index<f.ports.size()&&captured.insert(index).second,"E_EVIDENCE","unique checked captured stable port");
  const auto ref=create.refs[j];
  need(ref>=-1&&(ref<0||size_t(ref)<p.functions[caller].ports.size()),"E_EVIDENCE","checked capture origin");
  caps.emplace_back(O{{"port_id",f.ports[index]},{"mode",ref<0?"by_value":"independently_verified_immutable_input_alias"},{"source_input_slot",int64_t(ref)}});
 }
 O actual_params;for(uint32_t k=0;k<f.ports.size();++k)if(!captured.contains(k))actual_params.emplace(f.ports[k],f.param_types[k]);
 const Json actual=O{{"params",actual_params},{"returns",f.returns}};
 const auto& pattern=g.param_types[slot].at("closure");O resolved_params;size_t nodes=0;
 for(const auto& [name,t]:pattern.at("params").as_object())resolved_params.emplace(name,resolved_data(t,seeds,0,nodes));
 const Json resolved=O{{"params",std::move(resolved_params)},{"returns",resolved_data(pattern.at("returns"),seeds,0,nodes)}};
 need(actual==resolved,"E_EVIDENCE","exact actual creation remaining signature differs from instantiated formal");
 size_t invoke_sites=0;A invoke_pcs;
 for(size_t j=0;j<g.code.size();++j)if(g.code[j].op==bind::Op::Invoke){
  need(token.invoke_permitted(uint32_t(call.a),uint32_t(j),uint32_t(create.a)),"E_EVIDENCE","precise actual creation target absent from sealed invoke proof");
  ++invoke_sites;invoke_pcs.emplace_back(int64_t(j));
 }
 need(invoke_sites>=1&&invoke_sites<=16,"E_EVIDENCE","bounded independently checked ordered invokes");
 return O{{"formal_port_id",g.ports[slot]},{"creation_caller_definition_id",p.functions[caller].id},
          {"creation_pc",origin},{"creation_source_path",create.path},{"creation_target_definition_id",f.id},
          {"creation_target_index",create.a},{"resolved_callable_signature",resolved},{"actual_creation_remaining_signature",actual},
          {"captures",std::move(caps)},{"invoke_pcs",std::move(invoke_pcs)},{"source_of_proof","sealed_checked_program_precise_straight_line_origin"},
          {"runtime_activation_observed",false}};
}
Json project(const Json& wire,const bind::ClosedFloatAdmission& token,const std::string& hash){
 const auto& p=*token.program();
 need(wire.at("schema")==Json(5)&&p.extended_float&&p.imports.empty()&&p.constraints.empty()&&p.atomic_regions.empty()&&p.functions.at(p.entry).effect_mask==(bind::EffectHeap|bind::EffectDynamic),"E_SCOPE","sealed closed Float generic-data scope only");
 A rows; size_t unknown=0,count=0;
 const auto& wf=wire.at("functions").as_array();need(wf.size()==p.functions.size(),"E_EVIDENCE","checked function count");
 for(size_t j=0;j<p.functions.size();++j){
  const auto& f=p.functions[j];need(!(f.effect_mask&~(bind::EffectHeap|bind::EffectDynamic))&&!f.requires_atomic,"E_SCOPE","sealed effect scope");
  const auto& w=wf[j];need(w.at("id")==Json(f.id)&&w.at("index")==Json(int64_t(j)),"E_EVIDENCE","checked caller index");
  const auto& code=w.at("code").as_array();need(code.size()==f.code.size(),"E_EVIDENCE","checked code count");
  for(size_t pc=0;pc<f.code.size();++pc){
   const auto& i=f.code[pc];if(i.op!=bind::Op::Call)continue;
   const auto& target=p.functions.at(size_t(i.a));if(target.type_params.empty())continue;
   need(f.type_params.empty()&&(target.effect_mask==0||target.effect_mask==bind::EffectDynamic),"E_EVIDENCE","exact direct concrete generic-data/callable activation only");
   A invokes;
   if(target.effect_mask==bind::EffectDynamic){
    size_t callable_ports=0;
    for(const auto& t:target.param_types)if(t.is_object()&&t.contains("closure"))++callable_ports;
    need(callable_ports==1,"E_EVIDENCE","single independently proved callable formal");
    for(size_t site=0;site<target.code.size();++site)if(target.code[site].op==bind::Op::Invoke){
     A permitted;
     for(size_t fid=0;fid<p.functions.size();++fid)if(token.invoke_permitted(uint32_t(i.a),uint32_t(site),uint32_t(fid))){
      const auto& fn=p.functions[fid];
      need(fn.type_params.empty()&&fn.effect_mask==0,"E_EVIDENCE","independent concrete pure invoke target");
      permitted.emplace_back(fn.id);
     }
     need(!permitted.empty(),"E_EVIDENCE","independent sealed invoke target set missing");
     invokes.emplace_back(O{{"pc",int64_t(site)},{"source_path",target.code[site].path},{"admitted_target_definition_ids",std::move(permitted)}});
    }
    need(!invokes.empty()&&invokes.size()<=16,"E_EVIDENCE","bounded sealed generic local invoke sites");
   }
   need(++count<=kMaxRows,"E_RESOURCE","bounded generic calls");
   const auto& row=code[pc];need(row.at("op")==Json("call")&&row.at("pc")==Json(int64_t(pc))&&row.at("a")==Json(i.a)&&row.at("path")==Json(i.path)&&row.at("b")==Json(i.b),"E_EVIDENCE","checked call identity differs");
   const auto& edges=row.at("edges").as_array();need(edges.size()==i.edges.size()&&edges.size()==target.ports.size(),"E_EVIDENCE","checked edge count");
   A ordered;std::set<uint32_t> seen;
   for(size_t n=0;n<edges.size();++n){const auto e=i.edges[n];need(edges[n]==Json(int64_t(e))&&e<target.ports.size()&&seen.insert(e).second,"E_EVIDENCE","checked order/edge differs");ordered.emplace_back(O{{"dense_index",int64_t(e)},{"port_id",target.ports[e]}});}
   // Without a complete internally-derived positive seed, no positive row.
   // A dead site and reachable incomplete evidence are intentionally not distinguished.
   if(!i.literal.is_object()||i.literal.as_object().size()!=1||!i.literal.contains("type_bindings")||!i.literal.at("type_bindings").is_object()){++unknown;continue;}
   const auto& seeds=i.literal.at("type_bindings");
   bool complete=seeds.as_object().size()==target.type_params.size();size_t nodes=0;
   for(const auto& n:target.type_params)complete=complete&&seeds.contains(n)&&positive(seeds.at(n),0,nodes);
   if(!complete){++unknown;continue;}
   Json instance;
   if(target.effect_mask==bind::EffectDynamic)instance=precise_instance(p,token,j,pc,i,seeds);
   // Preserve lexical terms exactly; they are not a concrete activation witness.
   A lexical;for(const auto& n:f.type_params)lexical.emplace_back(n);
   rows.emplace_back(O{{"caller_definition_id",f.id},{"caller_index",int64_t(j)},{"pc",int64_t(pc)},{"source_path",i.path},{"target_definition_id",target.id},{"target_index",i.a},{"ordered_ports",std::move(ordered)},{"caller_type_params",std::move(lexical)},{"checker_positive_lexical_seeds",seeds},{"independently_admitted_invoke_sites",std::move(invokes)},{"precise_callable_instance",std::move(instance)}});
  }
 }
 const auto proven=rows.size();
 need(unknown==0&&count>0,"E_EVIDENCE","each admitted reachable generic Call needs complete concrete checker-owned seed");
 return O{{"schema","bind.checked-closed-float-repeated-generic-callable-seed-proof-v1"},{"checked_ir_sha256",hash},{"checked_ir_raw_sha256",hash},{"status",unknown?"PARTIAL_UNKNOWN":"COMPLETE_STATIC_SEEDS"},{"generic_call_sites",int64_t(count)},{"complete_positive_sites",int64_t(proven)},{"unknown_sites",int64_t(unknown)},{"proof_rows",std::move(rows)},{"source_of_proof","independent_sealed_closed_float_schema5_final_program"},{"precise_direct_creation_projection","supported_straight_line_only"},{"activation_types_observed",false},{"approval_granted",false}};
}
}
int main(int argc,char** argv){
 try{
  need(argc==3,"E_INPUT","usage: checked-generic-proof CHECKED-IR.json EXPECTED_RAW_AND_CANONICAL_SHA256");
  const auto raw=read(argv[1]); const std::string expect=argv[2];
  need(expect.size()==64&&bind::sha256_bytes(raw)==expect,"E_PIN","raw IR digest differs");
  const auto wire=bind::parse(raw);need(bind::sha256_bytes(bind::identity_dump(wire))==expect,"E_PIN","canonical IR digest differs");
  const auto token=bind::verify_closed_float_wire(wire,expect); // Exact sealed independent verifier, not alternate inference.
  const auto result=bind::identity_dump(project(wire,*token,expect));need(result.size()<=kMaxOutput,"E_RESOURCE","bounded output");
  std::cout<<result<<'\n';return 0;
 }catch(const bind::Error& e){std::cerr<<e.code<<": "<<e.what()<<'\n';return 1;}
 catch(const std::exception&){std::cerr<<"E_EVIDENCE: invalid checked proof projection\n";return 1;}
}
