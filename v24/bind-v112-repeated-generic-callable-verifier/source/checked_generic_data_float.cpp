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
Json project(const Json& wire,const bind::Program& p,const std::string& hash){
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
   need(f.type_params.empty()&&target.effect_mask==0,"E_EVIDENCE","concrete direct generic-data activation only");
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
   // Preserve lexical terms exactly; they are not a concrete activation witness.
   A lexical;for(const auto& n:f.type_params)lexical.emplace_back(n);
   rows.emplace_back(O{{"caller_definition_id",f.id},{"caller_index",int64_t(j)},{"pc",int64_t(pc)},{"source_path",i.path},{"target_definition_id",target.id},{"target_index",i.a},{"ordered_ports",std::move(ordered)},{"caller_type_params",std::move(lexical)},{"checker_positive_lexical_seeds",seeds}});
  }
 }
 const auto proven=rows.size();
 need(unknown==0&&count>0,"E_EVIDENCE","each admitted reachable generic-data Call needs complete concrete checker-owned seed");
 return O{{"schema","bind.checked-closed-float-concrete-generic-data-call-proof-v1"},{"checked_ir_sha256",hash},{"checked_ir_raw_sha256",hash},{"status",unknown?"PARTIAL_UNKNOWN":"COMPLETE_STATIC_SEEDS"},{"generic_call_sites",int64_t(count)},{"complete_positive_sites",int64_t(proven)},{"unknown_sites",int64_t(unknown)},{"proof_rows",std::move(rows)},{"source_of_proof","independent_sealed_closed_float_schema5_final_program"},{"activation_types_observed",false},{"approval_granted",false}};
}
}
int main(int argc,char** argv){
 try{
  need(argc==3,"E_INPUT","usage: checked-generic-proof CHECKED-IR.json EXPECTED_RAW_AND_CANONICAL_SHA256");
  const auto raw=read(argv[1]); const std::string expect=argv[2];
  need(expect.size()==64&&bind::sha256_bytes(raw)==expect,"E_PIN","raw IR digest differs");
  const auto wire=bind::parse(raw);need(bind::sha256_bytes(bind::identity_dump(wire))==expect,"E_PIN","canonical IR digest differs");
  const auto token=bind::verify_closed_float_wire(wire,expect); // Exact sealed independent verifier, not alternate inference.
  const auto result=bind::identity_dump(project(wire,*token->program(),expect));need(result.size()<=kMaxOutput,"E_RESOURCE","bounded output");
  std::cout<<result<<'\n';return 0;
 }catch(const bind::Error& e){std::cerr<<e.code<<": "<<e.what()<<'\n';return 1;}
 catch(const std::exception&){std::cerr<<"E_EVIDENCE: invalid checked proof projection\n";return 1;}
}
