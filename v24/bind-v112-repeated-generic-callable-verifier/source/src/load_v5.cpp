// Staged independent verifier. No lower(), frontend symbols, or emitter.
// Build and actual acceptance pending. First pure, non-effectful v5 subset.
#include "checked_ir_v5.hpp"
#include "digest.hpp"
#include "canonical_identity.hpp"
#include "semantic_int.hpp"
#include "semantic_float.hpp"
#include "failure_domain.hpp" // same declared recoverable primitive catalog/Error type
#include "frontend_detail.hpp" // generic JSON transport meter only
#include <algorithm>
#include <array>
#include <deque>
#include <functional>
#include <map>
#include <optional>
#include <set>
#include <tuple>

namespace bind {
namespace {
using O=Json::Object;using A=Json::Array;
constexpr size_t FN=4096,LOC=4096,CODE=20000,TOTAL_CODE=200000,STACK=16384,
 STATE_CELLS=4'000'000,WORK=200'000'000,TYPE_NODES=16384,TYPE_BYTES=1024*1024;
void check(bool b,const std::string& m,const std::string& p){if(!b)throw Error("E_IR",m,p);}
void limit(bool b,const char* m,const std::string& p){if(!b)throw Error("E_RESOURCE",m,p);}
void support(bool b,const char* m,const std::string& p){if(!b)throw Error("E_UNSUPPORTED",m,p);}
using Fields=std::set<std::string,std::less<>>;
void fields(const Json& j,const Fields& f,const std::string& p){
 check(j.is_object()&&j.as_object().size()==f.size(),"unexpected/missing field",p);
 for(auto& k:f)check(j.contains(k),"missing field "+k,p);
}
auto& arr(const Json& j,const std::string& p){check(j.is_array(),"expected array",p);return j.as_array();}
auto& obj(const Json& j,const std::string& p){check(j.is_object(),"expected map",p);return j.as_object();}
auto& str(const Json& j,const std::string& p){check(j.is_text(),"expected text",p);return j.as_text();}
std::string id(const Json& j,const std::string& p){const auto& s=str(j,p);check(!s.empty(),"empty stable identity",p);limit(s.size()<=4096,"identity length",p);return s;}
int64_t num(const Json& j,const std::string& p){check(j.is_int(),"expected exact integer",p);return j.as_int();}
int32_t i32(const Json& j,const std::string& p){auto n=num(j,p);check(n>=INT32_MIN&&n<=INT32_MAX,"operand range",p);return int32_t(n);}
uint32_t idx(const Json& j,size_t n,const std::string& p){auto v=num(j,p);check(v>=0&&uint64_t(v)<n,"index range",p);return uint32_t(v);}
std::vector<std::string> ids(const Json& j,size_t cap,const std::string& p){
 auto& a=arr(j,p);limit(a.size()<=cap,"identity count",p);std::vector<std::string> v;Fields seen;
 for(auto& x:a){auto k=id(x,p);check(seen.insert(k).second,"duplicate identity",p);v.push_back(std::move(k));}return v;
}
using Ty=uint32_t; // zero reserved for undefined local
// Group/Task/Context are LOCAL abstract provenance, not admissible wire
// type declarations. The existing Value carrier is i64, so a positive
// integer or Any is not proof of a scheduler authority.
enum class Tag:uint8_t{Any,Unit,I64,Bool,Text,Var,List,Record,Sum,Map,Group,Task,Context,AuthorityMixed,FixedInt,Float,Closure};
struct Key{
 Tag tag;uint32_t scope=0;std::string var;std::vector<std::pair<std::string,Ty>> children;
 uint8_t integer_bits=0;bool integer_signed=false;
 bool operator<(const Key& b)const{
  return std::tie(tag,scope,var,children,integer_bits,integer_signed)<
         std::tie(b.tag,b.scope,b.var,b.children,b.integer_bits,b.integer_signed);
 }
};
struct Node{Key key;size_t logical_nodes=1,logical_bytes=8,depth=1;};
using VarMap=std::map<std::string,Ty,std::less<>>;
using BindingMap=std::map<Ty,Ty>;
struct Pool{
 std::vector<Node> nodes{{Key{Tag::Any,0,{},{}},1,8,1}};
 std::map<Key,Ty> index;size_t stored_bytes=0;mutable size_t type_work=0;bool sum=false,collections=false,extended_scalar=false,extended_float=false,closed=false;
 void touch(size_t n=1)const{limit(n<=WORK-type_work,"cumulative exact type proof work","$/type-proof");type_work+=n;}
 Ty any,unit,i64,boolean,text;
 Pool(){any=make({Tag::Any,0,{},{}}, "$");unit=make({Tag::Unit,0,{},{}}, "$");
  i64=make({Tag::I64,0,{},{}}, "$");boolean=make({Tag::Bool,0,{},{}}, "$");text=make({Tag::Text,0,{},{}}, "$");}
 const Node& at(Ty t)const{return nodes.at(t);}
 Tag tag(Ty t)const{return at(t).key.tag;}
 bool authority(Ty t)const{auto k=tag(t);return k==Tag::Group||k==Tag::Task||k==Tag::Context||k==Tag::AuthorityMixed;}
 Ty scheduler_token(Tag tag,const std::string& p){
  check(tag==Tag::Group||tag==Tag::Task||tag==Tag::Context||tag==Tag::AuthorityMixed,"invalid scheduler provenance tag",p);
  return make({tag,0,{},{}},p);
 }
 Ty make(Key k,const std::string& p){
  touch(k.children.size()+1);auto it=index.find(k);if(it!=index.end())return it->second;
  Node n{k,1,8+k.var.size(),1};size_t stored=64+k.var.size();
  if(k.tag==Tag::FixedInt||k.tag==Tag::Float){
   // Generic seed JSON includes a real descriptor object, not an
   // eight-byte atom. Include all keys/values in expansion budgeting.
   Size exact;measure(k.tag==Tag::Float?canonical_float_json(FloatType{k.integer_bits}):canonical_integer_json(IntType{k.integer_bits,k.integer_signed}),exact,p,0,TYPE_NODES,TYPE_BYTES);
   n.logical_nodes=exact.n;n.logical_bytes=exact.b;n.depth=2;
  }
  for(auto& [name,child]:k.children){
   check(child>0&&child<nodes.size(),"invalid type child",p);
   auto& c=at(child);limit(c.logical_nodes+1<=TYPE_NODES-n.logical_nodes,"type logical node bound",p);
   limit(c.logical_bytes+name.size()+8<=TYPE_BYTES-n.logical_bytes,"type logical byte bound",p);
   n.logical_nodes+=c.logical_nodes+1;n.logical_bytes+=c.logical_bytes+name.size()+8;
   n.depth=std::max(n.depth,c.depth+1);stored+=name.size()+24;
  }
  limit(n.depth<=128&&n.logical_nodes<=TYPE_NODES&&n.logical_bytes<=TYPE_BYTES,"type literal bound",p);
  limit(nodes.size()<100000&&stored<=32*1024*1024-stored_bytes,"interned type proof storage bound",p);
  stored_bytes+=stored;Ty t=uint32_t(nodes.size());nodes.push_back(std::move(n));index.emplace(std::move(k),t);
  if(tag(t)==Tag::Sum)sum=true;
  if(tag(t)==Tag::Map)collections=true;
  return t;
 }
 Ty scalar(const std::string& name,const std::string& p){
  if(name=="any")return any;
  if(name=="unit")return unit;
  if(name=="i64")return i64;
  if(name=="bool")return boolean;
  if(name=="text")return text;
  if(name=="context"||name=="group"||name=="task")support(false,"schema5 first cut unsupported authority type",p);
  check(false,"unknown or unbound type variable: "+name,p);return any;
 }
 Ty integer(IntType n,const std::string& p){
  check(executable_int(n),"invalid integer width",p);
  if(n==Int64S)return i64;
  extended_scalar=true;
  return make({Tag::FixedInt,0,{},{},n.bits,n.is_signed},p);
 }
 Ty floating(FloatType n,const std::string& p){
  check(n.bits==32||n.bits==64,"invalid exact floating width",p);
  extended_float=true;return make({Tag::Float,0,{},{},n.bits,false},p);
 }
 std::optional<FloatType> exact_float(Ty t)const{
  const auto& k=at(t).key;
  if(k.tag==Tag::Float)return FloatType{k.integer_bits};
  return {};
 }
 std::optional<IntType> exact_integer(Ty t)const{
  const auto& k=at(t).key;
  if(k.tag==Tag::I64)return Int64S;
  if(k.tag==Tag::FixedInt)return IntType{k.integer_bits,k.integer_signed};
  return std::nullopt;
 }
 // The wire uses the existing canonical exact descriptor. Signed64 is
 // spelled i64 in signature/composite terms, but all typed literal/cast
 // operands use canonical_integer_json (including signed64).
 IntType descriptor_integer(const Json& v,const std::string& p)const{
  const auto n=integer_type(v);
  check(n&&executable_int(*n)&&v==canonical_integer_json(*n),
        "invalid canonical exact integer descriptor",p);
  return *n;
 }
 bool has_callable(Ty t)const{
  touch();const auto& k=at(t).key;
  if(k.tag==Tag::Closure)return true;
  for(const auto& [_,c]:k.children)if(has_callable(c))return true;
  return false;
 }
 bool concrete_data(Ty t)const{
  touch();const auto& k=at(t).key;
  if(k.tag==Tag::Any||k.tag==Tag::Var||authority(t)||k.tag==Tag::Closure||k.tag==Tag::Map||k.tag==Tag::Sum)return false;
  for(const auto& [_,c]:k.children)if(!concrete_data(c))return false;
  return true;
 }
 // Declared ordinary generic data patterns may contain only this function
 // owner's lexical variables. This is NOT a concrete value witness.
 bool lexical_data(Ty t,uint32_t owner)const{
  touch();const auto& k=at(t).key;
  if(k.tag==Tag::Var)return k.scope==owner;
  if(k.tag==Tag::Any||authority(t)||k.tag==Tag::Closure||k.tag==Tag::Map||k.tag==Tag::Sum)return false;
  for(const auto& [_,c]:k.children)if(!lexical_data(c,owner))return false;
  return true;
 }
 // Empty child key reserved for result; real nonempty parameter keys
 // are sorted canonical IDs. No wire-dependent target metadata.
 Ty closure(Ty result,std::vector<std::pair<std::string,Ty>> ports,const std::string& p){
  check(concrete_data(result),"closed callable data result must be concrete",p);
  for(const auto& [n,c]:ports)check(!n.empty()&&concrete_data(c),"closed callable concrete data port",p);
  ports.insert(ports.begin(),{"",result});
  return make({Tag::Closure,0,{},std::move(ports)},p);
 }
 // Lexical callable pattern is admitted ONLY by the dedicated generic
 // header formal parser below; concrete closures retain the old constructor.
 Ty lexical_callable_pattern(const Json& v,const VarMap& vars,uint32_t owner,const std::string& p){
  check(v.is_object()&&v.as_object().size()==1&&v.contains("closure"),"generic callable formal descriptor",p);
  const auto& c=v.at("closure");fields(c,{"params","returns"},p);
  auto& ps=obj(c.at("params"),p);limit(ps.size()<=256,"closed signature port count",p);
  auto result=type(c.at("returns"),vars,p);
  check(lexical_data(result,owner),"generic callable result lexical ordinary data only",p);
  std::vector<std::pair<std::string,Ty>> children{{"",result}};
  for(const auto& [name,z]:ps){
   check(!name.empty(),"empty callable port",p);limit(name.size()<=4096,"callable port name bound",p);
   auto ty=type(z,vars,p);
   check(lexical_data(ty,owner),"generic callable parameter lexical ordinary data only",p);
   children.emplace_back(name,ty);
  }
  return make({Tag::Closure,0,{},std::move(children)},p);
 }
 bool concrete_callable(Ty t)const{
  if(tag(t)!=Tag::Closure)return false;
  for(const auto& [_,c]:at(t).key.children)if(!concrete_data(c))return false;
  return true;
 }
 Ty list(Ty child,const std::string& p){return make({Tag::List,0,{},{{"",child}}},p);}
 Ty map(Ty child,const std::string& p){return make({Tag::Map,0,{},{{"",child}}},p);}
 Ty field(Ty t,const std::string& key)const{
  auto& c=at(t).key.children;auto i=std::lower_bound(c.begin(),c.end(),key,[](auto& a,auto& b){return a.first<b;});
  return i!=c.end()&&i->first==key?i->second:0;
 }
 bool keys(Ty a,Ty b)const{
  auto& x=at(a).key.children;auto& y=at(b).key.children;
  touch(std::max(x.size(),y.size())+1);
  if(x.size()!=y.size())return false;
  for(size_t i=0;i<x.size();++i)if(x[i].first!=y[i].first)return false;
  return true;
 }
 Ty type(const Json& v,const VarMap& vars,const std::string& p,size_t depth=0){
  touch();limit(depth<=128,"type nesting",p);
  if(depth==0){Size z;measure(v,z,p,0,TYPE_NODES,TYPE_BYTES);}
  if(v.is_text()){auto it=vars.find(v.as_text());return it==vars.end()?scalar(v.as_text(),p):it->second;}
  if(v.is_object()&&v.contains("kind")){
   if(v.at("kind")==Json("float")){
    auto f=float_type(v);check(f.has_value(),"invalid canonical exact float descriptor",p);return floating(*f,p);
   }
   support(v.at("kind")==Json("int"),"schema5 unsupported canonical type kind",p);
   auto n=descriptor_integer(v,p);
   check(n!=Int64S,"schema5 signature must use canonical i64 alias",p);
   return integer(n,p);
  }
  check(v.is_object()&&v.as_object().size()==1,"invalid type descriptor",p);
  if(v.contains("closure")){
   support(closed,"schema5 first cut unsupported composite/opaque type",p);
   auto& c=v.at("closure");fields(c,{"params","returns"},p);
   auto& ps=obj(c.at("params"),p);limit(ps.size()<=256,"closed signature port count",p);
   std::vector<std::pair<std::string,Ty>> ports;
   for(const auto& [n,z]:ps){check(!n.empty(),"empty callable port",p);limit(n.size()<=4096,"callable port name bound",p);ports.emplace_back(n,type(z,vars,p,depth+1));}
   return closure(type(c.at("returns"),vars,p,depth+1),std::move(ports),p);
  }
  if(v.contains("list"))return list(type(v.at("list"),vars,p,depth+1),p);
  if(v.contains("map"))return map(type(v.at("map"),vars,p,depth+1),p);
  Tag k=v.contains("record")?Tag::Record:Tag::Sum;
  if(v.contains("cell")||v.contains("closure")||v.contains("resource"))support(false,"schema5 first cut unsupported composite/opaque type",p);
  check(v.contains("record")||v.contains("sum"),"unknown type constructor",p);
  auto& m=obj(v.at(k==Tag::Record?"record":"sum"),p);
  check(k!=Tag::Sum||!m.empty(),"empty finite sum",p);limit(m.size()<=4096,"type field count",p);
  Key out{k,0,{},{}};
  for(auto&[name,item]:m){check(!name.empty(),"empty stable field/case",p);limit(name.size()<=4096,"field ID length",p);
   out.children.emplace_back(name,type(item,vars,p,depth+1));}
  return make(std::move(out),p);
 }
 bool compatible(Ty a,Ty b)const{
  touch();if(a==b)return true;if(closed&&(has_callable(a)||has_callable(b)))return false;if(a==any||b==any)return true;
  auto ta=tag(a),tb=tag(b);if(ta!=tb||(ta!=Tag::List&&ta!=Tag::Record)||!keys(a,b))return false;
  auto& x=at(a).key.children;auto& y=at(b).key.children;
  for(size_t i=0;i<x.size();++i)if(!compatible(x[i].second,y[i].second))return false;
  return true;
 }
 // Independently prove the selected exit payload, not merely the wire's
 // asserted complete function return shape. Only declared Any is open.
 bool exact_exit_payload(Ty a,Ty e,bool empty=false)const{
  touch();if(a==e||e==any)return true;
  auto ta=tag(a),te=tag(e);
  if(ta==Tag::List&&te==Tag::List){
   auto left=at(a).key.children[0].second,right=at(e).key.children[0].second;
   if(empty&&left==any)return true;
   return exact_exit_payload(left,right);
  }
  if(ta==Tag::Record&&te==Tag::Record&&keys(a,e)){
   const auto& x=at(a).key.children;const auto& y=at(e).key.children;
   for(size_t i=0;i<x.size();++i)if(!exact_exit_payload(x[i].second,y[i].second))return false;
   return true;
  }
  return false;
 }
 bool has_join_witness(Ty t)const{
  touch();const auto& k=at(t).key;
  if(k.tag==Tag::Sum||k.tag==Tag::Map||k.tag==Tag::Var||k.tag==Tag::Closure)return true;
  if(k.tag==Tag::List||k.tag==Tag::Record)for(const auto& x:k.children)if(has_join_witness(x.second))return true;
  return false;
 }
 Ty join(Ty a,Ty b,const std::string& p){
  touch();if(a==b)return a;
  // Do not turn a scheduler-token branch into ordinary Any at a join.
  if(authority(a)||authority(b))return scheduler_token(Tag::AuthorityMixed,p);
  auto ta=tag(a),tb=tag(b);
  if(ta!=tb||(ta!=Tag::List&&ta!=Tag::Record)||!keys(a,b)){
   // Independent CFG facts: never erase a direct or nested complete
   // invariant witness to Any just to admit a subsequent checked use.
   check(!has_join_witness(a)&&!has_join_witness(b),"incompatible or unknown complete Sum/Map or generic witness at value join",p);
   return any;
  }
  auto x=at(a).key.children,y=at(b).key.children;Key out{ta,0,{},{}};
  for(size_t i=0;i<x.size();++i)out.children.emplace_back(x[i].first,join(x[i].second,y[i].second,p));
  return make(std::move(out),p);
 }
 Ty flow_join(Ty a,Ty b,bool a_empty,bool b_empty,const std::string& p){
  touch();
  if(tag(a)==Tag::List&&tag(b)==Tag::List){
   if(a_empty&&(has_join_witness(b)||tag(at(b).key.children[0].second)==Tag::Record))return b;
   if(b_empty&&(has_join_witness(a)||tag(at(a).key.children[0].second)==Tag::Record))return a;
  }
  return join(a,b,p);
 }
 Ty literal(const Json& v,const std::string& p,size_t depth=0){
  touch();limit(depth<=128,"literal nesting",p);
  if(v.is_null())return unit;
  if(v.is_text())return text;
  if(v.is_int())return i64;
  if(v.is_bool())return boolean;
  if(v.is_array()){Ty t=0;for(auto& x:v.as_array()){auto q=literal(x,p,depth+1);t=t?join(t,q,p):q;}return list(t?t:any,p);}
  Key k{Tag::Record,0,{},{}};size_t nodes=1,bytes=8;
  for(auto&[n,x]:obj(v,p)){
   check(!n.empty(),"empty record field",p);limit(n.size()<=4096,"record field ID length",p);
   auto child=literal(x,p,depth+1);
   const auto& q=at(child);
   limit(q.logical_nodes+1<=TYPE_NODES-nodes&&q.logical_bytes+n.size()+8<=TYPE_BYTES-bytes,"literal type logical budget",p);
   nodes+=q.logical_nodes+1;bytes+=q.logical_bytes+n.size()+8;
   k.children.emplace_back(n,child);
  }
  return make(std::move(k),p);
 }
 Ty substitute(Ty t,const BindingMap& bind,const std::string& p,bool final){
  touch();auto k=at(t).key;
  if(k.tag==Tag::Var){auto i=bind.find(t);if(i!=bind.end())return i->second;
   if(final)check(false,"unbound generic type parameter in direct call",p);
   return any;}
  if(k.children.empty())return t;
  for(auto& c:k.children)c.second=substitute(c.second,bind,p,final);
  return make(std::move(k),p);
 }
 Ty refine_evidence(Ty a,Ty b,const std::string& p,bool final){
  touch();if(a==b||b==any)return a;if(a==any)return b;
  auto ta=tag(a),tb=tag(b);
  if(ta==tb&&(ta==Tag::List||ta==Tag::Record)&&keys(a,b)){
   auto x=at(a).key.children,y=at(b).key.children;Key result{ta,0,{},{}};
   for(size_t i=0;i<x.size();++i)result.children.emplace_back(x[i].first,refine_evidence(x[i].second,y[i].second,p,final));
   return make(std::move(result),p);
  }
  if(final)check(false,"generic type evidence contradiction",p);
  return any; // provisional CFG facts may still widen at a join
 }
 void unify(Ty formal,Ty actual,BindingMap& bind,std::set<Ty>& exact,const std::string& p,bool final,bool collect_exact,bool invariant=false){
  touch();auto f=at(formal).key;auto a=at(actual).key;
  auto same=[&](Ty x,Ty y){if(final)check(compatible(x,y),"generic parameter type mismatch",p);};
  if(f.tag==Tag::Var){
   const bool full=invariant||a.tag==Tag::Sum||a.tag==Tag::Map;
   if(full!=collect_exact)return;
   auto[it,inserted]=bind.emplace(formal,actual);
   if(inserted){if(full)exact.insert(formal);return;}
   if(exact.contains(formal)){
    if(full){if(final)check(it->second==actual,"contradictory complete generic witnesses",p);else if(it->second!=actual)it->second=any;}
    else same(actual,it->second);
   }else if(full){same(it->second,actual);it->second=actual;exact.insert(formal);}
   else it->second=refine_evidence(it->second,actual,p,final);
   return;
  }
  if(f.tag==a.tag&&(f.tag==Tag::List||f.tag==Tag::Record||f.tag==Tag::Sum||f.tag==Tag::Map)&&keys(formal,actual)){
   const bool full=invariant||f.tag==Tag::Sum||f.tag==Tag::Map;
   for(size_t i=0;i<f.children.size();++i)unify(f.children[i].second,a.children[i].second,bind,exact,p,final,collect_exact,full);
  }
  // Complete resolved formal checks happen after collecting all edges.
 }
 // Only a complete positive type term is a seed. Unknown/Any is not a
 // witness, and only this caller's lexical type variables may remain.
 bool positive_seed(Ty t,uint32_t caller,const std::string& p)const{
  touch();const auto& k=at(t).key;
  if(k.tag==Tag::Any||authority(t))return false;
  if(k.tag==Tag::Var){check(k.scope==caller,"generic seed escapes caller type scope",p);return true;}
  for(const auto& [_,c]:k.children)if(!positive_seed(c,caller,p))return false;
  return true;
 }
 Json seed_json(Ty t,uint32_t caller,const std::string& p)const{
  touch();const auto& k=at(t).key;
  switch(k.tag){
   case Tag::Unit:return Json("unit");
   case Tag::I64:return Json("i64");
   case Tag::FixedInt:return canonical_integer_json(IntType{k.integer_bits,k.integer_signed});
   case Tag::Float:return canonical_float_json(FloatType{k.integer_bits});
   case Tag::Bool:return Json("bool");
   case Tag::Text:return Json("text");
   case Tag::Var:check(k.scope==caller,"generic seed variable scope",p);return Json(k.var);
   case Tag::List:return O{{"list",seed_json(k.children[0].second,caller,p)}};
   case Tag::Map:return O{{"map",seed_json(k.children[0].second,caller,p)}};
   case Tag::Record:case Tag::Sum:{
    O fields;for(const auto&[n,c]:k.children)fields.emplace(n,seed_json(c,caller,p));
    return O{{k.tag==Tag::Record?"record":"sum",std::move(fields)}};
   }
   case Tag::Any:case Tag::Group:case Tag::Task:case Tag::Context:case Tag::AuthorityMixed:case Tag::Closure:
    throw Error("E_IR","unknown or scheduler authority is not a generic value seed",p);
  }
  throw Error("E_IR","unsupported generic seed type",p);
 }
 Ty failure(const std::string& p){return type(failure_type(),{},p);}
 Ty result(Ty ok,const std::string& p){return make({Tag::Sum,0,{},{{"Error",failure(p)},{"Ok",ok}}},p);}
};
struct Signature{std::vector<Ty> params;Ty result=0;VarMap variables;};
struct Extra{Ty witness=0;std::vector<Ty> operands;};
struct Loaded{
 Program p;Pool types;std::vector<Signature> sigs;std::vector<std::vector<Extra>> extras;
 size_t code=0,work=0,seed_nodes=0,seed_bytes=0;
 // Derived from validated opcode pairs/CFG, not from wire-supplied flags.
 bool stateful=false,scheduler_seen=false;
 // Stage A/B concrete closure proof. The claimed root effect selects the
 // parser branch, NEVER grants it. Final independent graph proves scope.
 bool closed=false;
 using Origin=std::pair<uint32_t,uint32_t>; // parameter slot or pc+4096
 std::map<Origin,uint32_t> constructs; // closure creation -> target
 std::set<uint32_t> nested_targets; // all callable ports captured by value at every such construction
 std::map<Origin,std::set<Origin>> feeds; // destination port -> incoming origin
 std::map<Origin,Origin> invokes; // invoke site -> value origin
 std::map<Origin,std::set<uint32_t>> admitted_invokes; // actual independent fixed-point result
 std::set<Origin> immutable;
 std::set<Origin> checked_calls;
 std::set<uint32_t> concrete_generic_calls; // independently proved complete concrete instances
 // Generic higher-order activation evidence keys the actual Call site,
 // not a guessed generic name or a union of possible targets.
 struct GenericCallableInstance {uint32_t target,slot;Origin creation;Ty resolved_signature;};
 std::map<uint32_t,uint32_t> generic_callable_formals;
 std::map<Origin,GenericCallableInstance> generic_callable_instances;
 std::map<Origin,Ty> creation_signatures;

 std::vector<std::set<uint32_t>> dependencies;

 std::vector<std::vector<int32_t>> atomic_site,cell_literal_pc;
 std::vector<std::vector<bool>> scheduler_proved;
 std::map<std::pair<uint32_t,std::string>,uint32_t> atomic_by_id;
 size_t footprint_work=0,footprint_bytes=0;
};
constexpr uint32_t state_effects=EffectStateRead|EffectStateWrite|EffectAtomic;
constexpr uint32_t scheduler_effects=EffectActivation|EffectClock|EffectContext;
constexpr uint32_t closed_effects=EffectHeap|EffectDynamic;
void charge(Loaded& t,size_t n,const std::string& p){limit(t.types.type_work<=WORK-t.work&&n<=WORK-t.work-t.types.type_work,"exact CFG/type proof work bound",p);t.work+=n;}
void headers(Loaded& t,const Json& j){
 fields(j,{"schema","source_schema","entry","functions","imports","constraints","atomic_regions"},"$");
 check(j.at("schema")==Json(5),"expected schema5","$/schema");
 support(j.at("source_schema")==Json(1),"schema5 initial source edition","$/source_schema");
 support(arr(j.at("imports"),"$/imports").empty(),"foreign semantic table not yet independently verified","$/imports");
 check(j.at("atomic_regions").is_array(),"expected array","$/atomic_regions");const auto& atomics=j.at("atomic_regions").as_array();
 limit(atomics.size()<=4096,"stable atomic region count","$/atomic_regions");t.stateful=!atomics.empty();
 limit(arr(j.at("constraints"),"$/constraints").size()<=4096,"constraint count","$/constraints");
 check(j.at("functions").is_array(),"expected array","$/functions");
 auto& fs=j.at("functions").as_array();limit(!fs.empty()&&fs.size()<=FN,"function count","$");
 t.p.source_schema=1;t.p.entry=idx(j.at("entry"),fs.size(),"$/entry");
 auto& root=fs[t.p.entry];
 t.closed=root.is_object()&&root.contains("effect_mask")&&root.at("effect_mask")==Json(int64_t(closed_effects));
 if(t.closed){
  support(!t.stateful&&j.at("constraints").as_array().empty(),"closed Float excludes state and constraints","$");
  limit(fs.size()<=64,"closed function bound","$");t.types.closed=true;t.dependencies.resize(fs.size());
 }

 std::string previous;
 for(size_t i=0;i<fs.size();++i){
  auto path="$/functions/"+std::to_string(i);auto& d=fs[i];
  fields(d,{"id","index","ports","locals","returns","exits","type_params","effect_mask","requires_atomic","may_pause","code"},path);
  check(num(d.at("index"),path)==int64_t(i),"definition index order",path);
  Function f;f.id=id(d.at("id"),path);check(i==0||previous<f.id,"definition stable order",path);previous=f.id;
  const auto effects=num(d.at("effect_mask"),path);
  support(effects>=0&&effects<=INT32_MAX&&
          !(uint32_t(effects)&~(t.closed?closed_effects:(scheduler_effects|(t.stateful?state_effects:0u)))),
          "schema5 unsupported shared state or external effect",path);
  check(d.at("requires_atomic").is_bool()&&d.at("may_pause").is_bool(),"effect obligations require Bool",path);
  f.effect_mask=uint32_t(effects);f.requires_atomic=d.at("requires_atomic").as_bool();
  t.scheduler_seen|=bool(f.effect_mask&scheduler_effects);
  check(d.at("may_pause").as_bool()==bool(f.effect_mask&EFFECT_MAY_PAUSE),
        "pause declaration inconsistent with stated effects",path);
  if(!t.stateful)check(!f.requires_atomic,"no guarded state profile can require atomic caller",path);
  f.exits=ids(d.at("exits"),LOC,path);
  f.typed_exits=f.exits!=std::vector<std::string>{"value"};
  if(f.typed_exits)check(f.exits.size()>=2,"typed multi-exit requires at least two cases",path);
  f.locals=ids(d.at("locals"),LOC,path);f.type_params=ids(d.at("type_params"),1024,path);
  Signature sig;
  for(auto& var:f.type_params){
   check(var!="any"&&var!="bool"&&var!="text"&&var!="unit"&&var!="i64"&&var!="group"&&var!="task"&&var!="context","generic shadows scalar/authority type",path);
   sig.variables.emplace(var,t.types.make({Tag::Var,uint32_t(i),var,{}},path));
  }
  f.returns=d.at("returns");sig.result=t.types.type(f.returns,sig.variables,path);
  if(f.typed_exits){
   check(t.types.tag(sig.result)==Tag::Sum,"typed exits require exact complete Sum result",path);
   std::vector<std::string> cases;for(const auto& [name,_]:t.types.at(sig.result).key.children)cases.push_back(name);
   check(cases==f.exits,"typed exit reasons differ from canonical Sum cases",path);
  }
  auto& ps=arr(d.at("ports"),path);check(ps.size()<=f.locals.size(),"parameter slots exceed locals",path);
  for(size_t k=0;k<ps.size();++k){
   auto& port=ps[k];fields(port,{"id","slot","type"},path);auto name=id(port.at("id"),path);
   check(num(port.at("slot"),path)==int64_t(k)&&f.locals[k]==name&&(k==0||f.ports.back()<name),"invalid stable parameter order/slot",path);
   f.ports.push_back(name);f.param_types.push_back(port.at("type"));
   const auto& desc=port.at("type");
   if(t.closed&&!f.type_params.empty()&&desc.is_object()&&desc.contains("closure")){
    check(!t.generic_callable_formals.contains(uint32_t(i)),"one generic callable formal in first bounded slice",path);
    sig.params.push_back(t.types.lexical_callable_pattern(desc,sig.variables,uint32_t(i),path));
    t.generic_callable_formals.emplace(uint32_t(i),uint32_t(k));
    auto o=Loaded::Origin{uint32_t(i),uint32_t(k)};t.immutable.insert(o);t.feeds[o];
   }else sig.params.push_back(t.types.type(desc,sig.variables,path));
  }
  if(t.closed){
   if(!f.type_params.empty()){
    // Ordinary pure data helpers only. No generic callable signature or
    // external/generic root; independently instantiate at concrete Call sites.
    const bool higher=t.generic_callable_formals.contains(uint32_t(i));
    support(i!=t.p.entry&&!f.typed_exits&&f.effect_mask==(higher?EffectDynamic:0u)&&t.types.lexical_data(sig.result,uint32_t(i)),
            "closed generic helper needs lexical data result and exact nonroot effect",path);
    for(size_t k=0;k<sig.params.size();++k){
     if(higher&&k==t.generic_callable_formals.at(uint32_t(i)))continue;
     support(t.types.lexical_data(sig.params[k],uint32_t(i)),"closed generic helper data parameters only",path);
    }
   }else{
    support(!f.typed_exits&&t.types.concrete_data(sig.result),"concrete closed Float data result only",path);
    for(size_t k=0;k<sig.params.size();++k){
     auto ty=sig.params[k];bool callable=t.types.tag(ty)==Tag::Closure;
     support(t.types.concrete_data(ty)||(i!=t.p.entry&&callable),"closed Float external concrete data only",path);
     if(callable){auto o=Loaded::Origin{uint32_t(i),uint32_t(k)};t.immutable.insert(o);t.feeds[o];}
    }
   }
  }
  t.p.by_id.emplace(f.id,uint32_t(i));t.p.functions.push_back(std::move(f));t.sigs.push_back(std::move(sig));
 }
 if(std::any_of(t.p.functions.begin(),t.p.functions.end(),[](const Function& f){return f.typed_exits;})){
  support(!t.stateful&&!t.scheduler_seen,"typed exit schema5 initial profile only ordinary synchronous pure code","$");
  for(const auto& f:t.p.functions)support(!f.effect_mask&&!f.requires_atomic,"typed exit profile cannot include effects",f.id);
 }
 t.extras.resize(fs.size());
}
constexpr std::string_view prim_names[]={"add","sub","mul","div","mod","eq","ne","lt","le","gt","ge","and","or","not","select","len","get","append","remove","concat","is_list","is_record","alloc","read","write","context_id","group_new","group_close","group_cancel","now","cell_read","cell_write","keys","has","put","drop_key","is_i64","is_bool","is_text","is_unit","is_ref","slice","i64_text","text_i64","text_bytes","bytes_text","json_text","text_json","join_text"};
static_assert(std::size(prim_names)==size_t(Prim::JoinText)+1);
int pure_arity(Prim p){
 switch(p){
 case Prim::Add:case Prim::Sub:case Prim::Mul:case Prim::Div:case Prim::Mod:case Prim::Eq:case Prim::Ne:
 case Prim::Lt:case Prim::Le:case Prim::Gt:case Prim::Ge:case Prim::And:case Prim::Or:case Prim::Get:
 case Prim::Append:case Prim::Remove:case Prim::Concat:case Prim::Has:case Prim::DropKey:case Prim::JoinText:return 2;
 case Prim::Select:case Prim::Put:case Prim::Slice:return 3;
 case Prim::Not:case Prim::Len:case Prim::IsList:case Prim::IsRecord:case Prim::Keys:
 case Prim::IsI64:case Prim::IsBool:case Prim::IsText:case Prim::IsUnit:case Prim::IsRef:
 case Prim::I64Text:case Prim::TextI64:case Prim::TextBytes:case Prim::BytesText:case Prim::JsonText:case Prim::TextJson:return 1;
 default:return -1;
 }
}
const std::map<std::string,Op,std::less<>> operations={
 {"const",Op::Const},{"load",Op::Load},{"bind",Op::Bind},{"unbind",Op::Unbind},{"list",Op::List},{"record",Op::Record},
 {"prim",Op::Prim},{"call",Op::Call},{"closure",Op::Closure},{"invoke",Op::Invoke},{"jump",Op::Jump},{"jump_false",Op::JumpFalse},{"end",Op::End},
 {"dup",Op::Dup},{"pop",Op::Pop},{"variant",Op::Variant},{"match",Op::Match},
 {"atomic_begin",Op::AtomicBegin},{"atomic_end",Op::AtomicEnd},
 {"emit",Op::Emit},{"wait",Op::Wait},{"spawn",Op::Spawn},{"join",Op::Join},
 {"const_int",Op::ConstInt},{"int_binary",Op::IntBinary},{"bit_binary",Op::BitBinary},
 {"bit_unary",Op::BitUnary},{"shift",Op::Shift},{"int_compare",Op::IntCompare},{"cast_int",Op::CastInt},{"const_float",Op::ConstFloat},{"float_binary",Op::FloatBinary},{"float_unary",Op::FloatUnary},{"float_compare",Op::FloatCompare},{"cast_numeric",Op::CastNumeric}};
bool integer_operand_instruction(Op op){
 return op==Op::IntBinary||op==Op::BitBinary||op==Op::BitUnary||op==Op::Shift||op==Op::IntCompare||op==Op::CastInt;
}
bool integer_operator_instruction(Op op){return integer_operand_instruction(op)&&op!=Op::CastInt;}
bool scheduler_instruction(Op op){return op==Op::Emit||op==Op::Wait||op==Op::Spawn||op==Op::Join;}
bool scheduler_primitive(Prim p){return p==Prim::GroupNew||p==Prim::GroupClose||p==Prim::GroupCancel||p==Prim::Now||p==Prim::ContextId;}
bool scheduler_site(const Instruction& i){return scheduler_instruction(i.op)||(i.op==Op::Prim&&scheduler_primitive(Prim(i.a)));}
void code(Loaded& t,const Json& j){
 for(size_t fid=0;fid<t.p.functions.size();++fid){
  auto& f=t.p.functions[fid];auto& sig=t.sigs[fid];auto& rows=arr(j.at("functions").as_array()[fid].at("code"),f.id);
  limit(!rows.empty()&&rows.size()<=CODE&&rows.size()<=TOTAL_CODE-t.code,"instruction count",f.id);t.code+=rows.size();
  if(t.closed)limit(t.code<=4096,"closed total instruction bound",f.id);
  for(size_t pc=0;pc<rows.size();++pc){
   auto path=f.id+"/code/"+std::to_string(pc);auto& row=rows[pc];
   check(row.is_object()&&row.contains("op"),"missing opcode",path);
   auto opname=str(row.at("op"),path);auto op=operations.find(opname);
   if(op==operations.end()){
    static const Fields known_pending{"closure","invoke","foreign_call"};
    check(known_pending.contains(opname),"unknown opcode",path);support(false,"schema5 operation not yet verified",path);
   }
   Instruction ins;ins.op=op->second;Extra ex;
   if(t.closed&&!f.type_params.empty()){
    if(t.generic_callable_formals.contains(uint32_t(fid)))
     support(ins.op==Op::Load||ins.op==Op::Invoke||ins.op==Op::End,
             "generic higher-order helper only direct local invoke and data return",path);
    else support(ins.op!=Op::Call&&ins.op!=Op::Closure&&ins.op!=Op::Invoke,
                 "closed generic helper may only compute data, no callable or forwarded generic activation",path);
   }
   Fields required{"pc","op","a","b","path"};
   if(ins.op==Op::Const||ins.op==Op::ConstInt||ins.op==Op::ConstFloat||ins.op==Op::Record)required.insert("literal");
   if(integer_operator_instruction(ins.op)||ins.op==Op::FloatBinary||ins.op==Op::FloatUnary||ins.op==Op::FloatCompare)required.insert("operator");
   if(ins.op==Op::IntBinary)required.insert("overflow");
   if(ins.op==Op::Shift)required.insert("count_policy");
   if(ins.op==Op::CastInt||ins.op==Op::CastNumeric){required.insert("to");required.insert("mode");}
   if(ins.op==Op::Record&&row.contains("type"))required.insert("type");
   if(ins.op==Op::Prim){required.insert("primitive");if(row.contains("attempt"))required.insert("attempt");}
   if(ins.op==Op::Call||ins.op==Op::Spawn)required.insert("edges");
   if(ins.op==Op::Closure){support(t.closed,"schema5 closure not admitted",path);required.insert("edges");required.insert("refs");}
   if(ins.op==Op::Invoke){support(t.closed,"schema5 invocation not admitted",path);required.insert("literal");}
   if(ins.op==Op::Emit||ins.op==Op::Wait)required.insert("text");
   if(ins.op==Op::Variant){required.insert("type");required.insert("case");}
   if(ins.op==Op::Match){required.insert("type");required.insert("arms");}
   fields(row,required,path);check(num(row.at("pc"),path)==int64_t(pc),"PC order",path);
   ins.a=i32(row.at("a"),path);ins.b=i32(row.at("b"),path);ins.path=str(row.at("path"),path);
   check(ins.path.starts_with("$"),"invalid source path",path);limit(ins.path.size()<=16384,"source path bound",path);
   auto zero=[&](bool a,bool b){check((!a||ins.a==0)&&(!b||ins.b==0),"unexpected unused operand",path);};
   if(t.closed){
    switch(ins.op){
     case Op::Const:case Op::ConstInt:case Op::ConstFloat:case Op::Load:case Op::Bind:case Op::Unbind:
     case Op::List:case Op::Record:case Op::Prim:case Op::Call:case Op::Closure:case Op::Invoke:
     case Op::Jump:case Op::JumpFalse:case Op::End:case Op::Dup:case Op::Pop:
     case Op::FloatBinary:case Op::FloatUnary:case Op::FloatCompare:case Op::CastNumeric:
     case Op::IntBinary:case Op::BitBinary:case Op::BitUnary:case Op::Shift:case Op::IntCompare:case Op::CastInt:break;
     default:support(false,"operation outside concrete local closed Float",path);
    }
    if(ins.op==Op::Prim){
     support(!row.contains("attempt"),"closed Float attempt not admitted",path);
     auto op=str(row.at("primitive"),path);
     static const Fields pure{"add","sub","mul","div","mod","eq","ne","lt","le","gt","ge","and","or","not","get","len","append","slice"};
     support(pure.contains(op),"primitive outside concrete local closed Float",path);
    }
   }
   switch(ins.op){
   case Op::Const:zero(true,true);ins.literal=row.at("literal");ex.witness=t.types.literal(ins.literal,path);break;
   case Op::ConstFloat:{
    zero(true,true);const auto& literal=row.at("literal");fields(literal,{"type","bits_hex"},path);
    auto n=float_type(literal.at("type"));
    check(n&&valid_hex_bits(literal.at("bits_hex"),*n),"invalid exact float literal bits/type",path);
    ex.witness=t.types.floating(*n,path);ins.literal=literal;break;}
   case Op::FloatBinary:case Op::FloatUnary:case Op::FloatCompare:case Op::CastNumeric:{
    zero(true,true);t.types.extended_float=true;
    if(ins.op==Op::CastNumeric){
     ins.literal=row.at("to");ins.text=str(row.at("mode"),path);
     auto n=normalize_numeric_type(ins.literal);
     check(!n.is_null()&&n==ins.literal,"noncanonical numeric cast target",path);
     ex.witness=t.types.type(n,sig.variables,path);
     check(ins.text=="rne"||ins.text=="trunc_checked"||ins.text=="bitcast","unknown numeric cast mode",path);
    }else{
     ins.text=str(row.at("operator"),path);
     check(ins.op==Op::FloatUnary?ins.text=="neg":ins.op==Op::FloatBinary?float_binary_operator(ins.text):float_compare_operator(ins.text),"invalid floating operator",path);
    }
    break;}
   case Op::ConstInt:{
    zero(true,true);const auto& literal=row.at("literal");fields(literal,{"type","bits_hex"},path);
    const auto n=t.types.descriptor_integer(literal.at("type"),path);
    check(valid_hex_bits(literal.at("bits_hex"),n),"invalid lowercase fixed-width bit literal",path);
    ex.witness=t.types.integer(n,path);ins.literal=literal;t.types.extended_scalar=true;break;}
   case Op::IntBinary:case Op::BitBinary:case Op::BitUnary:case Op::Shift:case Op::IntCompare:case Op::CastInt:{
    // Validate every row including dead code; infer actual operand identity
    // only from the independent fixed point, never from untrusted fields.
    zero(true,true);t.types.extended_scalar=true;
    auto mode=[&](const Json& j){check(j==Json("checked")||j==Json("wrap"),"invalid explicit integer policy",path);return j==Json("wrap")?1:0;};
    if(ins.op==Op::CastInt){
     const auto to=t.types.descriptor_integer(row.at("to"),path);
     ins.literal=row.at("to");ex.witness=t.types.integer(to,path);ins.a=mode(row.at("mode"));
     break;
    }
    ins.text=str(row.at("operator"),path);
    const auto& op=ins.text;
    if(ins.op==Op::IntBinary){
     check(op=="add"||op=="sub"||op=="mul"||op=="div"||op=="mod","invalid arithmetic operator",path);
     ins.a=mode(row.at("overflow"));
    }else if(ins.op==Op::BitBinary)
     check(op=="and"||op=="or"||op=="xor","invalid bit operator",path);
    else if(ins.op==Op::BitUnary)check(op=="not","invalid unary bit operator",path);
    else if(ins.op==Op::Shift){
     check(op=="shl"||op=="lshr"||op=="ashr","invalid shift operator",path);
     check(row.at("count_policy")==Json("checked"),"shift count must be checked",path);
    }else check(op=="eq"||op=="ne"||op=="lt"||op=="le"||op=="gt"||op=="ge","invalid integer comparison",path);
    break;}
   case Op::Load:case Op::Bind:case Op::Unbind:
    zero(false,true);check(ins.a>=0&&size_t(ins.a)<f.locals.size(),"local slot range",path);break;
   case Op::List:zero(false,true);check(ins.a>=0&&size_t(ins.a)<=STACK,"list arity",path);break;
   case Op::Record:{
    zero(false,true);std::vector<std::string> keys;
    if(row.contains("type")){
     ex.witness=t.types.type(row.at("type"),sig.variables,path);
     check(t.types.tag(ex.witness)==Tag::Map,"typed record construction needs complete Map witness",path);
     const auto& raw=arr(row.at("literal"),path);limit(raw.size()<=STACK,"map literal key count",path);
     Fields seen;for(const auto& j:raw){const auto& key=str(j,path);limit(key.size()<=4096,"map literal key byte bound",path);
      check(seen.insert(key).second,"duplicate map literal key",path);keys.push_back(key);}
     ins.literal=O{{"keys",row.at("literal")},{"map_type",row.at("type")}};
    }else{keys=ids(row.at("literal"),STACK,path);ins.literal=row.at("literal");}
    check(std::is_sorted(keys.begin(),keys.end())&&ins.a>=0&&size_t(ins.a)==keys.size(),"record/map field order/arity",path);
    break;}
   case Op::Prim:{
    check(ins.a>=0&&size_t(ins.a)<std::size(prim_names),"primitive ordinal range",path);
    auto pr=Prim(ins.a);int arity=pure_arity(pr);
    if(t.stateful&&pr==Prim::CellRead)arity=1;
    if(t.stateful&&pr==Prim::CellWrite)arity=2;
    if(pr==Prim::GroupNew||pr==Prim::GroupCancel)arity=2;
    if(pr==Prim::GroupClose)arity=1;
    if(pr==Prim::Now||pr==Prim::ContextId)arity=0;
    support(arity>=0,"effectful primitive not yet verified",path);
    check(ins.b==arity&&str(row.at("primitive"),path)==prim_names[ins.a],"primitive number/name/arity",path);
    if(row.contains("attempt")){
     check(attempt_arity(pr)>=0&&ins.b==attempt_arity(pr),"unsupported attempt primitive",path);
     auto& a=row.at("attempt");fields(a,{"result","operands"},path);
     ex.witness=t.types.type(a.at("result"),sig.variables,path);
     auto& operands=arr(a.at("operands"),path);check(operands.size()==size_t(ins.b),"attempt operand descriptor count",path);
     for(auto& x:operands)ex.operands.push_back(t.types.type(x,sig.variables,path));
     check(t.types.tag(ex.witness)==Tag::Sum&&t.types.field(ex.witness,"Error")==t.types.failure(path)&&
           t.types.field(ex.witness,"Ok")&&t.types.at(ex.witness).key.children.size()==2,"ordinary Result witness required",path);
     ins.literal=O{{"attempt",a.at("result")},{"operands",a.at("operands")}};
    }break;}
   case Op::Call:case Op::Spawn:{
    check(ins.a>=0&&size_t(ins.a)<t.p.functions.size(),"call/spawn target range",path);
    const auto& target=t.p.functions[size_t(ins.a)];auto n=target.ports.size();
    if(ins.op==Op::Spawn){
     support(target.type_params.empty(),"schema5 generic spawn proof not yet admitted",path);
     check(ins.b==-1||(ins.b>=0&&size_t(ins.b)<f.locals.size()),"spawn Task destination slot",path);
    }else check(ins.b>=0&&size_t(ins.b)==n,"call slot count",path);
    auto& es=arr(row.at("edges"),path);check(es.size()==n,"call edge count",path);std::vector<bool> seen(n);
    for(auto& x:es){auto e=idx(x,n,path);check(!seen[e],"duplicate stable input port",path);seen[e]=true;ins.edges.push_back(e);}break;}
   case Op::Closure:{
    auto target=idx(row.at("a"),t.p.functions.size(),path);const auto& callee=t.p.functions[target];
    check(callee.type_params.empty(),"generic helper is not a closure target",path);
    check(callee.effect_mask==0||callee.effect_mask==EffectDynamic,"closed callable target may only be pure or bounded dynamic",path);
    auto n=callee.ports.size();check(ins.b>=0&&size_t(ins.b)<=n,"capture count",path);
    auto& es=arr(row.at("edges"),path);auto& rs=arr(row.at("refs"),path);
    check(es.size()==size_t(ins.b)&&rs.size()==es.size(),"capture metadata count",path);
    std::vector<bool> seen(n);
    bool captured_callable=false;
    for(size_t k=0;k<es.size();++k){
     auto e=idx(es[k],n,path);check(!seen[e],"duplicate captured port",path);seen[e]=true;ins.edges.push_back(e);
     auto ref=i32(rs[k],path);check(ref==-1||(ref>=0&&size_t(ref)<f.ports.size()),"only immutable input alias or by-value capture",path);
     const auto ty=t.sigs[target].params[e];
     if(t.types.tag(ty)==Tag::Closure){
      check(ref==-1,"nested callable capture must be by value, not alias",path);captured_callable=true;
     }
     ins.refs.push_back(ref);t.immutable.insert({target,e});
     if(ref>=0)t.immutable.insert({uint32_t(fid),uint32_t(ref)});
    }
    // Callable ports may be captured, but must never survive in the dynamic
    // invocation signature. The concrete data result rule remains unchanged.
    for(size_t k=0;k<t.sigs[target].params.size();++k){
     auto ty=t.sigs[target].params[k];
     check(t.types.concrete_data(ty)||(seen[k]&&t.types.tag(ty)==Tag::Closure),
           "closed target callable ports must all be captured by value",path);
    }
    check(callee.effect_mask==0||captured_callable,"dynamic closure target needs proved callable capture",path);
    if(captured_callable)t.nested_targets.insert(target);
    t.constructs.emplace(Loaded::Origin{uint32_t(fid),uint32_t(pc+4096)},target);
    break;}
   case Op::Invoke:{
    zero(false,true);auto ns=ids(row.at("literal"),256,path);
    check(ins.a>=0&&size_t(ins.a)==ns.size(),"invocation stable port count",path);ins.literal=row.at("literal");break;}
   case Op::Jump:case Op::JumpFalse:zero(false,true);check(ins.a>=0&&size_t(ins.a)<=rows.size(),"jump target range",path);break;
   case Op::End:zero(false,true);check(ins.a>=0&&size_t(ins.a)<f.exits.size(),"invalid stable exit index",path);break;
   case Op::Dup:case Op::Pop:zero(true,true);break;
   case Op::Emit:case Op::Wait:
    ins.text=id(row.at("text"),path);
    support(!ins.text.starts_with("@callback/"),"schema5 callback capability not yet verified",path);
    if(ins.op==Op::Emit)check((ins.a==0||ins.a==1)&&ins.b==0,"invalid emit metadata",path);
    else check(ins.a>=0&&size_t(ins.a)<f.locals.size()&&(ins.b==0||ins.b==1),"invalid wait metadata",path);
    break;
   case Op::Join:zero(false,true);check(ins.a>=0&&size_t(ins.a)<f.locals.size(),"invalid join local slot",path);break;
   case Op::AtomicBegin:case Op::AtomicEnd:
    support(t.stateful,"schema5 atomic opcode needs explicit guarded region table",path);
    zero(false,true);check(ins.a>=0&&size_t(ins.a)<rows.size(),"atomic pair PC range",path);break;
   case Op::Variant:{
    zero(true,true);ins.literal=row.at("type");ex.witness=t.types.type(ins.literal,sig.variables,path);
    check(t.types.tag(ex.witness)==Tag::Sum,"variant requires finite sum",path);ins.text=id(row.at("case"),path);
    check(t.types.field(ex.witness,ins.text)!=0,"unknown variant case",path);break;}
   case Op::Match:{
    zero(false,true);ins.literal=row.at("type");ex.witness=t.types.type(ins.literal,sig.variables,path);
    check(t.types.tag(ex.witness)==Tag::Sum,"match requires finite sum",path);
    check(ins.a>int32_t(pc)&&size_t(ins.a)<=rows.size(),"invalid exclusive match region end",path);
    auto& ts=t.types.at(ex.witness).key.children;auto& arms=arr(row.at("arms"),path);
    check(arms.size()==ts.size(),"nonexhaustive match case table",path);std::set<int32_t> binders;
    uint32_t previous=uint32_t(pc);
    for(size_t k=0;k<arms.size();++k){
     auto& a=arms[k];fields(a,{"case","target_pc","bind_slot"},path);
     check(id(a.at("case"),path)==ts[k].first,"unknown/duplicate/noncanonical match case",path);
     auto dst=idx(a.at("target_pc"),rows.size(),path);check(dst>previous&&dst<uint32_t(ins.a),"match arm target/region order",path);previous=dst;
     int32_t slot=-1;if(!a.at("bind_slot").is_null()){
      slot=int32_t(idx(a.at("bind_slot"),f.locals.size(),path));
      check(size_t(slot)>=f.ports.size()&&binders.insert(slot).second,"nonfresh/duplicate match payload binder slot",path);}
     ins.edges.push_back(dst);ins.refs.push_back(slot);
    }break;}
   default:support(false,"unverified schema5 instruction",path);
   }
   t.scheduler_seen|=scheduler_site(ins);
   f.code.push_back(std::move(ins));t.extras[fid].push_back(std::move(ex));
  }
 }
}
// Exact lexically paired atomic sites, each named by one table row.  At
// AtomicBegin the prestate is outside; (begin,end] is inside.  This table
// proves structural control even at dead bytecode PCs, independently of type
// dataflow.  No path string is a semantic identity or permission.
void atomic_layout(Loaded& t,const Json& j){
 if(!t.stateful)return;
 check(j.at("atomic_regions").is_array(),"expected array","$/atomic_regions");const auto& rows=j.at("atomic_regions").as_array();
 t.atomic_site.resize(t.p.functions.size());t.cell_literal_pc.resize(t.p.functions.size());
 std::map<std::pair<uint32_t,uint32_t>,uint32_t> begins;
 std::pair<uint32_t,uint32_t> previous{};
 for(size_t k=0;k<rows.size();++k){
  auto p="$/atomic_regions/"+std::to_string(k);const auto& row=rows[k];
  fields(row,{"target","id","begin_pc","end_pc","reads","writes","footprint_complete"},p);
  check(row.at("footprint_complete")==Json(true),"complete guarded footprint required",p);
  auto owner=t.p.by_id.find(id(row.at("target"),p));check(owner!=t.p.by_id.end(),"unknown atomic owner",p);
  AtomicRegion a;a.owner=owner->second;a.id=id(row.at("id"),p);
  const auto& code=t.p.functions[a.owner].code;
  a.begin_pc=idx(row.at("begin_pc"),code.size(),p);a.end_pc=idx(row.at("end_pc"),code.size(),p);
  check(a.begin_pc<a.end_pc&&code[a.begin_pc].op==Op::AtomicBegin&&code[a.end_pc].op==Op::AtomicEnd&&
        code[a.begin_pc].a==int32_t(a.end_pc)&&code[a.end_pc].a==int32_t(a.begin_pc),"atomic pair not reciprocal",p);
  const auto identity=std::pair{a.owner,a.begin_pc};
  check(k==0||previous<identity,"noncanonical or duplicate atomic pair order",p);previous=identity;
  check(t.atomic_by_id.emplace(std::pair{a.owner,a.id},uint32_t(k)).second,"duplicate stable AtomicID within owner",p);
  check(begins.emplace(identity,uint32_t(k)).second,"duplicate atomic begin",p);
  a.reads=ids(row.at("reads"),MAX_NODES,p);a.writes=ids(row.at("writes"),MAX_NODES,p);
  check(std::is_sorted(a.reads.begin(),a.reads.end())&&std::is_sorted(a.writes.begin(),a.writes.end()),
        "noncanonical literal CellID footprint order",p);
  a.footprint_complete=true;t.p.atomic_regions.push_back(std::move(a));
 }
 for(uint32_t fid=0;fid<t.p.functions.size();++fid){
  const auto& f=t.p.functions[fid];const auto n=f.code.size();auto& site=t.atomic_site[fid];
  site.assign(n,-1);t.cell_literal_pc[fid].assign(n,-1);int32_t active=-1;
  for(size_t pc=0;pc<n;++pc){
   charge(t,1,f.id);const auto& i=f.code[pc];site[pc]=active;
   if(i.op==Op::AtomicBegin){
    auto it=begins.find({fid,uint32_t(pc)});
    check(active<0&&it!=begins.end(),"nested or unnamed atomic activation",i.path);active=int32_t(it->second);
   }else if(i.op==Op::AtomicEnd){
    check(active>=0&&t.p.atomic_regions[size_t(active)].end_pc==pc,"unmatched atomic end",i.path);active=-1;
   }
  }
  check(active<0,"unclosed atomic region",f.id);
  auto where=[&](size_t pc){return pc<n?site[pc]:-1;};
  for(size_t pc=0;pc<n;++pc){
   charge(t,1,f.id);const auto& i=f.code[pc];
   auto same_scope=[&](size_t target){check(where(target)==site[pc],"control edge bypasses atomic enter/commit",i.path);};
   if(i.op==Op::AtomicBegin)check(pc+1<n&&where(pc+1)>=0&&t.p.atomic_regions[size_t(where(pc+1))].begin_pc==pc,"atomic entry must enter exact body",i.path);
   else if(i.op==Op::AtomicEnd)check(where(pc+1)<0,"atomic commit must leave exact body",i.path);
   else if(i.op==Op::End)check(site[pc]<0,"return exits atomic body before commit",i.path);
   else if(i.op==Op::Jump)same_scope(size_t(i.a));
   else if(i.op==Op::JumpFalse){same_scope(size_t(i.a));same_scope(pc+1);}
   else if(i.op==Op::Match){for(auto target:i.edges){charge(t,1,i.path);same_scope(target);}}
   else same_scope(pc+1);
  }
 }
}
// A direct empty literal fact is distinct from unknown list content.
// It is a checker-only stack fact; no new instruction or wire descriptor.
constexpr int32_t DirectEmptyList=-2;
struct Fact{
 Ty type=0;int32_t literal=-1;int32_t loaded=-1,callable=-1;
 bool operator==(const Fact&)const=default;
};
struct Local{Ty def=0;bool live=false;bool empty_list=false;bool operator==(const Local&)const=default;};
struct State{std::vector<Fact> stack;std::vector<Local> locals;};
struct Zone{size_t match,arm,begin,end;int32_t binder;bool operator==(const Zone&)const=default;};
using Zones=std::vector<std::vector<Zone>>;
Zones regions(Loaded& t,const Function& f){
 Zones z(f.code.size());size_t cells=0;
 for(size_t pc=0;pc<f.code.size();++pc){auto& i=f.code[pc];if(i.op!=Op::Match)continue;
  for(size_t a=0;a<i.edges.size();++a){size_t begin=i.edges[a],end=a+1<i.edges.size()?i.edges[a+1]:size_t(i.a);
   limit(end-begin<=500000-cells,"lexical region proof storage",i.path);cells+=end-begin;
   for(size_t k=begin;k<end;++k){charge(t,1,i.path);
    Zone q{pc,a,begin,end,i.refs[a]};
    if(!z[k].empty()){auto& outer=z[k].back();
     check(pc>=outer.begin&&pc<outer.end&&begin>=outer.begin&&end<=outer.end,"crossing match regions",i.path);}
    z[k].push_back(q);
   }
  }
 }
 return z;
}
void edge(const Zones& z,const Function& f,size_t from,size_t to,const State& state){
 const auto& p=f.code[from].path;check(to<z.size(),"reachable fallthrough beyond program",p);
 auto& a=z[from];auto& b=z[to];size_t common=0;
 while(common<a.size()&&common<b.size()&&a[common]==b[common])++common;
 if(common<b.size())check(common==a.size()&&b.size()==common+1&&f.code[from].op==Op::Match&&
    b[common].match==from&&b[common].begin==to,"illegal entry into lexical match arm",p);
 for(size_t i=common;i<a.size();++i)if(a[i].binder>=0)
  check(!state.locals[size_t(a[i].binder)].live,"match payload binder escapes lexical arm",p);
}
struct PrimResult{Ty type;std::vector<Ty> expected;};
PrimResult primitive(Pool& pool,Prim op,const std::vector<Fact>& args,const Function& f,bool final,const std::string& p){
 using T=Tag;auto any=pool.any,I=pool.i64,B=pool.boolean,S=pool.text;
 auto listAny=pool.list(any,p);
 PrimResult out{any,std::vector<Ty>(args.size(),any)};
 auto expect=[&](size_t k,Ty t){out.expected[k]=t;if(final)check(pool.compatible(args[k].type,t),"known primitive type mismatch",p);};
 auto token=[&](size_t k,T tag){
  auto t=pool.scheduler_token(tag,p);out.expected[k]=t;
  if(final)check(args[k].type==t,"scheduler authority requires exact local provenance (Any/integer is not proof)",p);
 };
 auto tag=[&](size_t k){return pool.tag(args[k].type);};
 auto is=[&](size_t k,T t){return tag(k)==t;};
 auto allow=[&](bool yes,const char* m){if(final)check(yes,m,p);};
 auto collection=[&](bool text_ok){allow(is(0,T::Any)||is(0,T::List)||is(0,T::Record)||is(0,T::Map)||(text_ok&&is(0,T::Text)),"invalid collection operand");};
 // Only the dedicated scheduler gates may consume their matching token.
 // Ordinary value ops (including equality, select, JSON, CellWrite, etc.)
 // must not erase authority into the existing runtime i64 carrier.
 if(final)for(size_t k=0;k<args.size();++k)if(pool.authority(args[k].type)){
  const bool allowed=(op==Prim::GroupClose&&k==0)||(op==Prim::GroupCancel&&(k==0||k==1));
  check(allowed,"scheduler authority cannot enter ordinary value primitive",p);
 }
 switch(op){
 case Prim::Add:case Prim::Sub:case Prim::Mul:case Prim::Div:case Prim::Mod:expect(0,I);expect(1,I);out.type=I;break;
 case Prim::Lt:case Prim::Le:case Prim::Gt:case Prim::Ge:expect(0,I);expect(1,I);out.type=B;break;
 case Prim::Eq:case Prim::Ne:allow(pool.compatible(args[0].type,args[1].type),"incompatible equality types");out.type=B;break;
 case Prim::And:case Prim::Or:expect(0,B);expect(1,B);out.type=B;break;
 case Prim::Not:expect(0,B);out.type=B;break;
 case Prim::Select:expect(0,B);out.type=pool.flow_join(args[1].type,args[2].type,args[1].literal==DirectEmptyList,args[2].literal==DirectEmptyList,p);break;
 case Prim::Len:collection(true);out.type=I;break;
 case Prim::Get:
  collection(false);
  if(is(0,T::List)){expect(1,I);out.type=pool.at(args[0].type).key.children[0].second;}
  else if(is(0,T::Map)){expect(1,S);out.type=pool.at(args[0].type).key.children[0].second;}
  else if(is(0,T::Record)){
   expect(1,S);
   if(args[1].literal>=0){auto& literal=f.code[size_t(args[1].literal)].literal;
    auto found=literal.is_text()?pool.field(args[0].type,literal.as_text()):0;
    allow(found!=0,"unknown direct literal record key");out.type=found?found:any;
   }
  }break;
 case Prim::Append:
  expect(0,listAny);out.type=listAny;
  if(is(0,T::List)){auto element=pool.at(args[0].type).key.children[0].second;
   allow(pool.compatible(args[1].type,element),"list append element mismatch");
   const bool exact_product=args[0].literal==DirectEmptyList&&is(1,T::Record);
   if(exact_product)pool.collections=true;
   auto elem=args[0].literal==DirectEmptyList&&(pool.has_join_witness(args[1].type)||exact_product)?args[1].type:pool.join(element,args[1].type,p);
   out.type=pool.list(elem,p);}break;
 case Prim::Remove:expect(0,listAny);expect(1,I);out.type=args[0].type;break;
 case Prim::Concat:expect(0,S);expect(1,S);out.type=S;break;
 case Prim::IsList:case Prim::IsRecord:case Prim::IsI64:case Prim::IsBool:case Prim::IsText:case Prim::IsUnit:case Prim::IsRef:out.type=B;break;
 case Prim::Keys:allow(is(0,T::Any)||is(0,T::Record)||is(0,T::Map),"record/map required");out.type=pool.list(S,p);break;
 case Prim::Has:case Prim::DropKey:allow(is(0,T::Any)||is(0,T::Record)||is(0,T::Map),"record/map required");expect(1,S);out.type=op==Prim::Has?B:is(0,T::Map)?args[0].type:any;
  if(op==Prim::DropKey&&is(0,T::Record)&&args[1].literal>=0){
   const auto& key=f.code[size_t(args[1].literal)].literal;
   if(key.is_text()){
    auto replacement=pool.at(args[0].type).key;
    auto it=std::lower_bound(replacement.children.begin(),replacement.children.end(),key.as_text(),[](const auto& v,const auto& k){return v.first<k;});
    if(it!=replacement.children.end()&&it->first==key.as_text())replacement.children.erase(it);
    out.type=pool.make(std::move(replacement),p);
    pool.collections=true;
   }
  }break;
 case Prim::Put:
  collection(false);
  if(is(0,T::Record)){
   expect(1,S);
   // Match source semantics from actual direct literal stack provenance.
   // A Load/branch-derived key is deliberately not an exact witness.
   if(args[1].literal>=0){
    const auto& key=f.code[size_t(args[1].literal)].literal;
    if(key.is_text()&&!key.as_text().empty()&&key.as_text().size()<=4096){
     auto replacement=pool.at(args[0].type).key;
     auto it=std::lower_bound(replacement.children.begin(),replacement.children.end(),key.as_text(),[](const auto& v,const auto& k){return v.first<k;});
     if(it!=replacement.children.end()&&it->first==key.as_text())it->second=args[2].type;
     else replacement.children.insert(it,{key.as_text(),args[2].type});
     if(replacement.children.size()<=4096){
      out.type=pool.make(std::move(replacement),p);
      pool.collections=true; // exact typed product witness
     }
    }
   }
  }
  else if(is(0,T::Map)){expect(1,S);expect(2,pool.at(args[0].type).key.children[0].second);out.type=args[0].type;}
  else if(is(0,T::List)){expect(1,I);expect(2,pool.at(args[0].type).key.children[0].second);out.type=args[0].type;}
  break;
 case Prim::Slice:allow(is(0,T::Any)||is(0,T::Text)||is(0,T::List),"slice collection required");expect(1,I);expect(2,I);out.type=args[0].type;break;
 case Prim::I64Text:expect(0,I);out.type=S;break;
 case Prim::TextI64:expect(0,S);out.type=I;break;
 case Prim::TextBytes:expect(0,S);out.type=pool.list(I,p);break;
 case Prim::BytesText:expect(0,pool.list(I,p));out.type=S;break;
 case Prim::JsonText:out.type=S;break;
 case Prim::TextJson:expect(0,S);out.type=any;break;
 case Prim::JoinText:expect(0,pool.list(S,p));expect(1,S);out.type=S;break;
 // The host CellStore declares no static value schema. Cell key must be
 // Text; value is dynamically admitted. Never infer a value type by key.
 case Prim::CellRead:expect(0,S);out.type=any;break;
 case Prim::CellWrite:expect(0,S);out.type=B;break;
 case Prim::GroupNew:expect(0,I);expect(1,I);out.type=pool.scheduler_token(T::Group,p);break;
 case Prim::GroupClose:token(0,T::Group);out.type=B;break;
 case Prim::GroupCancel:token(0,T::Group);token(1,T::Task);out.type=B;break;
 case Prim::Now:out.type=I;break;
 case Prim::ContextId:out.type=pool.scheduler_token(T::Context,p);break;
 default:support(false,"unverified primitive",p);
 }
 // Exact attempt-only expected argument proof, same checked contract.
 for(size_t j=0;j<args.size();++j)if(out.expected[j]==any)out.expected[j]=args[j].type;
 if(op==Prim::Get||op==Prim::Put||op==Prim::Remove||op==Prim::Slice){
  if(is(0,T::List)){out.expected[0]=args[0].type;out.expected[1]=I;if(op==Prim::Put)out.expected[2]=pool.at(args[0].type).key.children[0].second;}
  else if(is(0,T::Map)&&(op==Prim::Get||op==Prim::Put)){out.expected[0]=args[0].type;out.expected[1]=S;
   if(op==Prim::Put)out.expected[2]=pool.at(args[0].type).key.children[0].second;}
  else if(is(0,T::Record)&&(op==Prim::Get||op==Prim::Put)){out.expected[0]=args[0].type;out.expected[1]=S;}
 }
 return out;
}
using Next=std::vector<std::pair<size_t,State>>;
Next transfer(Loaded& t,size_t fid,size_t pc,State s,bool final){
 auto& f=t.p.functions[fid];auto& sig=t.sigs[fid];auto& i=f.code[pc];auto& ex=t.extras[fid][pc];auto& p=i.path;auto& pool=t.types;
 auto need=[&](Ty a,Ty b){if(final)check(pool.compatible(a,b),"exact type mismatch in CFG",p);};
 auto pop=[&](){check(!s.stack.empty(),"stack underflow",p);auto a=s.stack.back();s.stack.pop_back();return a;};
 auto take=[&](size_t n){check(s.stack.size()>=n,"stack underflow",p);auto at=s.stack.end()-n;std::vector<Fact> a(at,s.stack.end());s.stack.erase(at,s.stack.end());return a;};
 auto push=[&](Ty a,int32_t lit=-1){limit(s.stack.size()<STACK,"operand stack bound",p);s.stack.push_back({a,lit});};
 auto value_only=[&](Ty ty){if(final)check(!pool.authority(ty)&&(!t.closed||!pool.has_callable(ty)),"authority/callable cannot escape into ordinary value",p);};
 auto require_token=[&](Ty ty,Tag tag){auto expected=pool.scheduler_token(tag,p);if(final)check(ty==expected,"scheduler authority requires exact local provenance",p);};
 auto bind_local=[&](size_t slot,Ty ty,bool empty=false){
  auto& l=s.locals[slot];
  if(l.def){
   need(ty,l.def);
   if(final&&pool.authority(l.def))check(ty==l.def,"scheduler authority cannot be rebound from unknown value",p);
  }
  // Keep old known ordinary dynamic-boundary behavior, NEVER preserve
  // claimed scheduler provenance from an unknown replacement.
  l={!f.typed_exits&&l.def&&!pool.authority(l.def)&&ty==pool.any?l.def:ty,true,empty&&pool.tag(ty)==Tag::List};
 };
 if(final&&scheduler_site(i))t.scheduler_proved[fid][pc]=true;
 switch(i.op){
 case Op::Const:push(ex.witness,i.literal.is_text()?int32_t(pc):i.literal.is_array()&&i.literal.as_array().empty()?DirectEmptyList:-1);break;
 case Op::ConstInt:case Op::ConstFloat:push(ex.witness);break;
 case Op::FloatBinary:case Op::FloatUnary:case Op::FloatCompare:case Op::CastNumeric:{
  const auto arity=(i.op==Op::FloatUnary||i.op==Op::CastNumeric)?1u:2u;
  auto args=take(arity);const auto ty=args[0].type;
  const auto floating=pool.exact_float(ty);const auto integer=pool.exact_integer(ty);
  if(final){
   for(const auto& a:args)value_only(a.type);
   check(floating||integer,"typed numeric instruction requires exact proven operand, not Any or Var",p);
   auto from=floating?canonical_float_json(*floating):integer_json(*integer);
   if(i.op==Op::CastNumeric)
    check(numeric_cast_valid(from,i.literal,i.text),"invalid checked numeric cast domain/mode",p);
   else{
    check(floating.has_value(),"floating operation requires exact float",p);
    if(arity==2)check(ty==args[1].type,"floating operand width mismatch",p);
   }
   i.checked_operand_type=std::move(from);
  }
  push(i.op==Op::CastNumeric?ex.witness:i.op==Op::FloatCompare?pool.boolean:floating?ty:pool.any);
  break;}


 case Op::IntBinary:case Op::BitBinary:case Op::BitUnary:case Op::Shift:case Op::IntCompare:case Op::CastInt:{
  const auto arity=(i.op==Op::BitUnary||i.op==Op::CastInt)?1u:2u;
  auto args=take(arity);const auto type=args[0].type;const auto n=pool.exact_integer(type);
  if(final){
   for(const auto& a:args)value_only(a.type);
   check(n.has_value(),"typed integer instruction requires exact proven operand (not Any or Var)",p);
   if(i.op==Op::Shift){
    const auto count=pool.exact_integer(args[1].type);
    check(count&&*count==Int32U,"shift count must be exact u32",p);
    check(i.text!="ashr"||n->is_signed,"arithmetic right shift requires a signed integer",p);
   }else if(arity==2)check(type==args[1].type,"integer operands differ in exact width/signedness",p);
   i.checked_operand_type=integer_json(*n);
  }
  // Unknown provisional operands cannot create a positive integer fact.
  // Cast/comparison have known result shape, checked at final transfer.
  push(i.op==Op::CastInt?ex.witness:i.op==Op::IntCompare?pool.boolean:n?type:pool.any);
  break;}
 case Op::Load:{auto l=s.locals[size_t(i.a)];check(l.def!=0,"load not definitely initialized",p);push(l.def,l.empty_list?DirectEmptyList:-1);
  if(t.closed){s.stack.back().loaded=i.a;if(pool.tag(l.def)==Tag::Closure){
    check(size_t(i.a)<f.ports.size()&&t.feeds.contains({uint32_t(fid),uint32_t(i.a)}),"callable load must be declared local port",p);s.stack.back().callable=i.a;}}
  break;}
 case Op::Bind:{auto value=pop();if(t.closed)value_only(value.type);bind_local(size_t(i.a),value.type,value.literal==DirectEmptyList);break;}
 case Op::Unbind:s.locals[size_t(i.a)]={};break;
 case Op::Dup:check(!s.stack.empty(),"dup empty stack",p);if(t.closed)value_only(s.stack.back().type);push(s.stack.back().type);break;
 case Op::Pop:{auto x=pop();if(t.closed)value_only(x.type);break;}
 case Op::List:{auto a=take(size_t(i.a));Ty ty=0;for(auto x:a){value_only(x.type);ty=ty?pool.join(ty,x.type,p):x.type;}push(pool.list(ty?ty:pool.any,p),a.empty()?DirectEmptyList:-1);break;}
 case Op::Record:{auto a=take(size_t(i.a));
  for(auto x:a)value_only(x.type);
  if(ex.witness){
   auto elem=pool.at(ex.witness).key.children[0].second;
   for(auto x:a)need(x.type,elem);
   push(ex.witness);
  }else{
   Key ty{Tag::Record,0,{},{}};
   for(size_t k=0;k<a.size();++k)ty.children.emplace_back(i.literal.as_array()[k].as_text(),a[k].type);
   push(pool.make(std::move(ty),p));
  }break;}
 case Op::Prim:{auto a=take(size_t(i.b));if(t.closed)for(auto x:a)value_only(x.type);auto fact=primitive(pool,Prim(i.a),a,f,final,p);
  if(final&&t.stateful&&(Prim(i.a)==Prim::CellRead||Prim(i.a)==Prim::CellWrite)){
   const auto key=a[0].literal;
   // Only provenance from the actual fixed-point stack is evidence. Loads,
   // derived strings, nonliteral values and conflicting joins are unknown.
   if(key>=0&&a[0].type==pool.text&&f.code[size_t(key)].op==Op::Const&&
      f.code[size_t(key)].literal.is_text()&&!f.code[size_t(key)].literal.as_text().empty())
    t.cell_literal_pc[fid][pc]=key;
  }
  if(!i.literal.is_null()){
   auto result=pool.result(fact.type,p);
   if(final)check(ex.witness==result&&ex.operands==fact.expected,"attempt certificate differs from independently derived Result/operand types",p);
   push(result);
  }else{
   // A proven empty list has no successful element projection. Do not
   // propagate a fictitious Any result before a later loop back edge
   // establishes the exact product element type. The real primitive
   // traps E_BOUNDS; attempt above remains a recoverable Result.
   if(Prim(i.a)==Prim::Get&&a[0].literal==DirectEmptyList&&pool.tag(a[0].type)==Tag::List)return {};
   push(fact.type);
  }break;}
 case Op::Call:{
  auto a=take(size_t(i.b));auto& target=t.sigs[size_t(i.a)];
  if(t.closed&&!target.variables.empty()){
   // Generic helpers are instantiated only at actual concrete direct Call
   // sites. Reuse the ordinary full-evidence solver, but never infer from
   // Any, callable/authority, or an incomplete collection witness.
   check(f.type_params.empty(),"concrete caller required for closed generic helper",p);
   BindingMap m;std::set<Ty> exact;
   const bool higher=t.generic_callable_formals.contains(uint32_t(i.a));
   const uint32_t callable_slot=higher?t.generic_callable_formals.at(uint32_t(i.a)):UINT32_MAX;
   for(size_t k=0;k<a.size();++k){
    if(i.edges[k]==callable_slot){
     check(pool.concrete_callable(a[k].type),"closed generic callable actual concrete signature only",p);
     if(final){
      check(a[k].callable>=4096,"generic callable must originate at caller direct closure construction",p);
      const Loaded::Origin creation{uint32_t(fid),uint32_t(a[k].callable)};
      check(t.constructs.contains(creation),"generic callable unproved direct creation origin",p);
      const uint32_t actual=t.constructs.at(creation);
      check(t.p.functions[actual].type_params.empty()&&t.p.functions[actual].effect_mask==0,
            "generic callable target must be concrete pure non-generic",p);
     }
    }else {
     value_only(a[k].type);
     if(final)check(pool.concrete_data(a[k].type),"closed generic call requires complete concrete data evidence",p);
    }
   }
   for(bool complete:{true,false})
    for(size_t k=0;k<a.size();++k){
     const auto formal=target.params[i.edges[k]];
     if(i.edges[k]==callable_slot){
      check(pool.tag(formal)==Tag::Closure&&pool.keys(formal,a[k].type),"generic callable exact stable remaining ports",p);
      const auto fo=pool.at(formal).key.children,ac=pool.at(a[k].type).key.children;
      for(size_t j=0;j<fo.size();++j)
       pool.unify(fo[j].second,ac[j].second,m,exact,p,final,complete,true);
     }else pool.unify(formal,a[k].type,m,exact,p,final,complete);
    }
   if(final){
    O bindings;
    for(const auto& [n,v]:target.variables){
     check(m.contains(v),"closed generic parameter not inferable",p);Ty actual=m.at(v);
     check(pool.concrete_data(actual)&&pool.positive_seed(actual,uint32_t(fid),p),"closed generic seed must be complete concrete data",p);
     const auto& shape=pool.at(actual);
     limit(shape.logical_nodes+1<=1'000'000-t.seed_nodes&&
           shape.logical_bytes+n.size()+8<=16*1024*1024-t.seed_bytes,"derived generic substitution budget",p);
     t.seed_nodes+=shape.logical_nodes+1;t.seed_bytes+=shape.logical_bytes+n.size()+8;
     bindings.emplace(n,pool.seed_json(actual,uint32_t(fid),p));
    }
    for(size_t k=0;k<a.size();++k){auto resolved=pool.substitute(target.params[i.edges[k]],m,p,true);
     if(i.edges[k]==callable_slot){
      check(pool.concrete_callable(resolved)&&resolved==a[k].type,"exact instantiated generic callable signature",p);
      const Loaded::Origin call{uint32_t(fid),uint32_t(pc)},creation{uint32_t(fid),uint32_t(a[k].callable)};
      check(t.generic_callable_instances.emplace(call,Loaded::GenericCallableInstance{uint32_t(i.a),callable_slot,creation,resolved}).second,
            "duplicate generic higher-order Call proof",p);
      t.feeds.at({uint32_t(i.a),callable_slot}).insert(creation);
     }else check(pool.concrete_data(resolved)&&pool.exact_exit_payload(a[k].type,resolved),"exact instantiated closed generic argument",p);
    }
    auto result=pool.substitute(target.result,m,p,true);check(pool.concrete_data(result),"exact instantiated closed generic result",p);
    // Existing nonwire checker-owned witness consumed by actual VM/native Call.
    i.literal=O{{"type_bindings",std::move(bindings)}};
    t.concrete_generic_calls.insert(uint32_t(i.a));t.checked_calls.insert({uint32_t(fid),uint32_t(pc)});
    t.dependencies[fid].insert(uint32_t(i.a));
   }
   push(pool.substitute(target.result,m,p,final));break;
  }
  if(t.closed){
   if(final){
    t.checked_calls.insert({uint32_t(fid),uint32_t(pc)});
    t.dependencies[fid].insert(uint32_t(i.a));
    for(size_t k=0;k<a.size();++k){
     auto formal=target.params[i.edges[k]];
     if(pool.tag(formal)==Tag::Closure){
      check(a[k].type==formal&&a[k].callable>=0,"exact closed callable argument origin/type",p);
      t.feeds.at({uint32_t(i.a),i.edges[k]}).insert({uint32_t(fid),uint32_t(a[k].callable)});
     }else{value_only(a[k].type);check(pool.exact_exit_payload(a[k].type,formal,a[k].literal==DirectEmptyList),"exact closed call data argument",p);}
    }
   }
   push(target.result);break;
  }
  for(auto x:a)value_only(x.type);
  BindingMap m;std::set<Ty> exact;
  for(bool complete:{true,false})
   for(size_t k=0;k<a.size();++k)pool.unify(target.params[i.edges[k]],a[k].type,m,exact,p,final,complete);
  if(final){
   for(size_t k=0;k<a.size();++k)need(a[k].type,pool.substitute(target.params[i.edges[k]],m,p,true));
   O bindings;
   for(auto&[n,v]:target.variables){
    check(m.contains(v),"generic parameter not inferable",p);
    Ty actual=m.at(v);
    if(!pool.positive_seed(actual,uint32_t(fid),p))continue;
    const auto& shape=pool.at(actual);
    // Preflight logical expansion plus whole-Program metadata before copy.
    limit(shape.logical_nodes+1<=1'000'000-t.seed_nodes&&
          shape.logical_bytes+n.size()+8<=16*1024*1024-t.seed_bytes,
          "derived generic substitution budget",p);
    t.seed_nodes+=shape.logical_nodes+1;t.seed_bytes+=shape.logical_bytes+n.size()+8;
    bindings.emplace(n,pool.seed_json(actual,uint32_t(fid),p));
   }
   // Call.literal was unused in the sealed wire shape. This is an internal
   // independently recomputed proof, never a transmitted/self-asserted field.
   if(!bindings.empty())i.literal=O{{"type_bindings",std::move(bindings)}};
  }
  push(pool.substitute(target.result,m,p,final));break;}
 case Op::Closure:{
  auto a=take(i.edges.size());auto& target=t.sigs[size_t(i.a)];
  std::vector<bool> captured(target.params.size());
  for(size_t k=0;k<a.size();++k){
   auto slot=i.edges[k];captured[slot]=true;
   if(final){
    auto formal=target.params[slot];
    check(a[k].type==formal,"exact captured value type",p);
    if(pool.tag(formal)==Tag::Closure){
     check(i.refs[k]==-1&&a[k].callable>=0,"exact by-value nested capture origin/type",p);
     t.feeds.at({uint32_t(i.a),slot}).insert({uint32_t(fid),uint32_t(a[k].callable)});
    }else{
     value_only(a[k].type);
     if(i.refs[k]>=0)check(a[k].loaded==i.refs[k]&&s.locals[size_t(i.refs[k])].def==a[k].type,
                           "capture alias must be actual exact live input load",p);
    }
   }
  }
  std::vector<std::pair<std::string,Ty>> remaining;
  for(size_t k=0;k<captured.size();++k)if(!captured[k])remaining.emplace_back(t.p.functions[size_t(i.a)].ports[k],target.params[k]);
  push(pool.closure(target.result,std::move(remaining),p));s.stack.back().callable=int32_t(pc+4096);
  if(final){
   t.checked_calls.insert({uint32_t(fid),uint32_t(pc)});
   check(t.creation_signatures.emplace(Loaded::Origin{uint32_t(fid),uint32_t(pc+4096)},s.stack.back().type).second,
         "duplicate checked concrete closure creation signature",p);
  }
  break;}
 case Op::Invoke:{
  auto a=take(size_t(i.a));auto carrier=pop();
  check(pool.tag(carrier.type)==Tag::Closure,"invoke needs callable signature",p);
  auto sig=pool.at(carrier.type).key.children;
  auto& names=i.literal.as_array();
  check(names.size()+1==sig.size(),"invoke exact remaining port count",p);
  for(size_t k=0;k<a.size();++k){
   auto formal=pool.field(carrier.type,names[k].as_text());check(formal!=0,"invoke unknown remaining port",p);
   if(final){value_only(a[k].type);check(pool.exact_exit_payload(a[k].type,formal,a[k].literal==DirectEmptyList),"exact invoke argument type",p);}
  }
  if(final){check(carrier.callable>=0,"invoke unknown callable origin",p);
   if(t.generic_callable_formals.contains(uint32_t(fid)))
    check(uint32_t(carrier.callable)==t.generic_callable_formals.at(uint32_t(fid)),"generic invoke must use exact immutable formal carrier",p);
   t.invokes.emplace(Loaded::Origin{uint32_t(fid),uint32_t(pc)},Loaded::Origin{uint32_t(fid),uint32_t(carrier.callable)});t.checked_calls.insert({uint32_t(fid),uint32_t(pc)});}
  push(sig[0].second);break;}
 case Op::Spawn:{
  auto a=take(i.edges.size());const auto& target=t.sigs[size_t(i.a)];
  for(size_t k=0;k<a.size();++k){value_only(a[k].type);need(a[k].type,target.params[i.edges[k]]);}
  require_token(pop().type,Tag::Group);
  check(s.stack.empty(),"spawn statement leaves operands",p);
  if(i.b>=0)bind_local(size_t(i.b),pool.scheduler_token(Tag::Task,p));
  break;}
 case Op::Emit:
  if(i.a)require_token(pop().type,Tag::Context);
  value_only(pop().type);check(s.stack.empty(),"emit statement leaves operands",p);break;
 case Op::Wait:{
  if(i.b){auto timeout=pop();value_only(timeout.type);need(timeout.type,pool.i64);}
  check(s.stack.empty(),"wait statement leaves operands",p);
  auto type=pool.make({Tag::Record,0,{},{{"status",pool.text},{"value",pool.any}}},p);
  bind_local(size_t(i.a),type);break;}
 case Op::Join:
  require_token(pop().type,Tag::Group);check(s.stack.empty(),"join statement leaves operands",p);
  bind_local(size_t(i.a),pool.list(pool.any,p));break;
 case Op::Variant:{auto a=pop();value_only(a.type);need(a.type,pool.field(ex.witness,i.text));push(ex.witness);break;}
 case Op::Match:{
  auto a=pop();value_only(a.type);if(final)check(a.type==ex.witness,"match subject lacks exact complete Sum witness",p);
  Next next;auto cases=pool.at(ex.witness).key.children;
  const auto state_size=s.locals.size()+s.stack.size()+1;
  limit(cases.size()<=STATE_CELLS/state_size,"match successor transient proof storage",p);
  next.reserve(cases.size());
  for(size_t k=0;k<cases.size();++k){charge(t,s.locals.size()+s.stack.size()+1,p);auto b=s;
   if(i.refs[k]>=0){auto slot=size_t(i.refs[k]);check(!s.locals[slot].live,"match payload slot already live",p);b.locals[slot]={cases[k].second,true};}
   next.emplace_back(i.edges[k],std::move(b));}
  return next;}
 case Op::Jump:return {{size_t(i.a),std::move(s)}};
 case Op::JumpFalse:{auto cond=pop();value_only(cond.type);need(cond.type,pool.boolean);charge(t,s.locals.size()+s.stack.size()+1,p);return {{size_t(i.a),s},{pc+1,std::move(s)}};}
 case Op::AtomicBegin:case Op::AtomicEnd:check(s.stack.empty(),"atomic statement boundary must have empty operand stack",p);break;
 case Op::End:{
  check(s.stack.size()==1,"end requires one value",p);auto result=pop();value_only(result.type);
  if(f.typed_exits){
   auto expected=pool.field(sig.result,f.exits.at(size_t(i.a)));
   if(final)check(expected&&pool.exact_exit_payload(result.type,expected,result.literal==DirectEmptyList),
                 "typed exit payload lacks exact declared case type",p);
  }else if(t.closed){if(final)check(pool.exact_exit_payload(result.type,sig.result,f.type_params.empty()&&result.literal==DirectEmptyList),"exact closed data return",p);}
  else need(result.type,sig.result);
  return {};
 }
 default:throw Error("E_IR","unverified v5 operation",p);
 }
 return {{pc+1,std::move(s)}};
}
void verify(Loaded& t,size_t fid,size_t& cells){
 auto& f=t.p.functions[fid];auto zone=regions(t,f);size_t n=f.code.size();auto& pool=t.types;
 if(t.stateful)for(size_t pc=0;pc<n;++pc)if(f.code[pc].op==Op::AtomicBegin){
  charge(t,zone[pc].size()+zone[size_t(f.code[pc].a)].size()+1,f.id);
  check(zone[pc]==zone[size_t(f.code[pc].a)],"crossing match/atomic lexical regions",f.code[pc].path);
 }
 // A single syntactic predecessor contributes its *current* transfer,
 // not two alternative paths. Keeping stale successive worklist facts at
 // a straight-line node can erase the proof that an empty list widened to
 // an exact protected product (e.g. a record built after a loop).
 // Count all possible edges, including the virtual function-entry edge;
 // multi-predecessor nodes must still use the invariant flow join below.
 std::vector<size_t> predecessors(n,0);predecessors[0]=1;
 auto incoming=[&](size_t to){if(to<n){charge(t,1,f.id);++predecessors[to];}};
 for(size_t pc=0;pc<n;++pc){
  const auto& i=f.code[pc];
  if(i.op==Op::End)continue;
  if(i.op==Op::Jump)incoming(size_t(i.a));
  else if(i.op==Op::JumpFalse){incoming(size_t(i.a));incoming(pc+1);}
  else if(i.op==Op::Match){for(auto to:i.edges)incoming(to);}
  else incoming(pc+1);
 }
 std::vector<std::optional<State>> states(n);std::deque<size_t> todo;std::vector<bool> queued(n,false);
 State first;first.locals.resize(f.locals.size());
 for(size_t k=0;k<f.ports.size();++k)first.locals[k]={t.sigs[fid].params[k],true};
 limit(first.locals.size()<=STATE_CELLS-cells,"proof state storage",f.id);cells+=first.locals.size();
 states[0]=std::move(first);todo.push_back(0);queued[0]=true;
 while(!todo.empty()){
  auto pc=todo.front();todo.pop_front();queued[pc]=false;auto s=*states[pc];
  charge(t,s.stack.size()+s.locals.size()+1,f.id);
  for(auto& [to,out]:transfer(t,fid,pc,std::move(s),false)){
   edge(zone,f,pc,to,out);auto size=out.stack.size()+out.locals.size();charge(t,size+1,f.id);bool changed=false;
   if(!states[to]){limit(size<=STATE_CELLS-cells,"proof state storage",f.id);cells+=size;states[to]=std::move(out);changed=true;}
   else{
    auto& old=*states[to];check(old.stack.size()==out.stack.size(),"stack height at join",f.id);
    if(predecessors[to]==1){
     // Straight-line transfer supersedes its own earlier approximation.
     // No facts from distinct CFG paths can be overwritten here.
     if(old.stack!=out.stack||old.locals!=out.locals){old=std::move(out);changed=true;}
    }else{
    for(size_t k=0;k<old.stack.size();++k){
     Fact x{pool.flow_join(old.stack[k].type,out.stack[k].type,old.stack[k].literal==DirectEmptyList,out.stack[k].literal==DirectEmptyList,f.id),old.stack[k].literal==out.stack[k].literal?old.stack[k].literal:-1};
     if(t.closed){
      x.loaded=old.stack[k].loaded==out.stack[k].loaded?old.stack[k].loaded:-1;
      x.callable=old.stack[k].callable==out.stack[k].callable?old.stack[k].callable:-1;
      check(pool.tag(x.type)!=Tag::Closure||x.callable>=0,"ambiguous callable CFG stack origin",f.id);
     }
     if(x!=old.stack[k]){old.stack[k]=x;changed=true;}}
    for(size_t k=0;k<old.locals.size();++k){
     auto a=old.locals[k],b=out.locals[k];Local x{a.def&&b.def?pool.flow_join(a.def,b.def,a.empty_list,b.empty_list,f.id):0,a.live||b.live,a.def&&b.def&&a.empty_list&&b.empty_list};
     if(x!=a){old.locals[k]=x;changed=true;}}
    }
   }
   if(changed&&!queued[to]){todo.push_back(to);queued[to]=true;}
  }
 }
 bool terminated=false;
 for(size_t pc=0;pc<n;++pc)if(states[pc]){
  auto s=*states[pc];charge(t,s.stack.size()+s.locals.size()+1,f.id);
  auto next=transfer(t,fid,pc,std::move(s),true);
  // End and the independently proved fatal empty projection are valid
  // terminal paths; unlike an arbitrary dead-end wire, both execute a
  // real terminal runtime operation.
  if(f.code[pc].op==Op::End||(f.code[pc].op==Op::Prim&&next.empty()))terminated=true;
  for(auto& [to,out]:next){
   edge(zone,f,pc,to,out);
   // Final independently verified transfer must agree with the recorded
   // straight-line state; no optimistic/stale witness can survive.
   if(predecessors[to]==1)check(states[to]&&states[to]->stack==out.stack&&states[to]->locals==out.locals,
                               "single-predecessor CFG state is not a fixed point",f.id);
  }
 }
 // Reject dead operand-consuming typed instructions: their row shape
 // alone does not establish a checked operand identity. ConstInt is
 // fully proved by its literal descriptor with or without reachability.
 for(size_t pc=0;pc<n;++pc)if(integer_operand_instruction(f.code[pc].op)||float_operand_op(f.code[pc].op))
  check(!f.code[pc].checked_operand_type.is_null(),"typed numeric instruction has no reachable operand proof",f.code[pc].path);
 check(terminated,"no reachable value end or proven terminal trap",f.id);
}
// Independently verify ordinary pure observable relation endpoints from
// complete checked signatures. No business approval is authorized by wire.
bool unknown_observation(Pool& pool,Ty t){
 pool.touch();
 if(pool.tag(t)==Tag::Any)return true;
 for(const auto& [_,child]:pool.at(t).key.children)if(unknown_observation(pool,child))return true;
 return false;
}
bool observable(Pool& pool,Ty t){
 pool.touch();
 if(pool.tag(t)==Tag::Var||pool.authority(t))return false;
 for(const auto& [_,child]:pool.at(t).key.children)if(!observable(pool,child))return false;
 return true;
}
void observation_signature(Loaded& t,uint32_t fid,const std::string& p){
 const auto& f=t.p.functions.at(fid);const auto& sig=t.sigs.at(fid);
 check(f.type_params.empty()&&f.exits==std::vector<std::string>{"value"}&&f.effect_mask==0&&!f.requires_atomic,
       "constraint endpoint must be concrete pure synchronous single-value definition",p);
 for(auto port:sig.params)check(observable(t.types,port),"constraint port must be immutable observation type",p);
 check(observable(t.types,sig.result),"constraint return must be immutable observation type",p);
}
uint32_t relation_definition(const Loaded& t,const Json& j,const std::string& p){
 auto name=id(j,p);auto it=t.p.by_id.find(name);
 check(it!=t.p.by_id.end(),"unknown stable constraint definition",p);return it->second;
}
uint32_t relation_port(const Function& f,const Json& j,const std::string& p){
 auto name=id(j,p);auto it=std::lower_bound(f.ports.begin(),f.ports.end(),name);
 check(it!=f.ports.end()&&*it==name,"unknown stable constraint port",p);
 return uint32_t(it-f.ports.begin());
}
std::vector<uint32_t> dependent_defs(Loaded& t,const std::vector<std::vector<uint32_t>>& calls,uint32_t root,const std::string& p,size_t& work){
 std::set<uint32_t> seen{root};std::deque<uint32_t> pending{root};
 while(!pending.empty()){
  uint32_t n=pending.front();pending.pop_front();
  limit(++work<=MAX_NODES,"constraint dependency proof work",p);charge(t,1,p);
  for(auto target:calls[n]){
   limit(++work<=MAX_NODES,"constraint dependency proof work",p);charge(t,1,p);
   if(seen.insert(target).second)pending.push_back(target);
  }
 }
 return {seen.begin(),seen.end()};
}
void exact_dependency_claim(const Loaded& t,const Json& wire,const std::vector<uint32_t>& derived,const std::string& p){
 const auto& declared=arr(wire,p);
 check(declared.size()==derived.size(),"constraint dependency coverage mismatch",p);
 for(size_t k=0;k<derived.size();++k)
  check(id(declared[k],p)==t.p.functions[derived[k]].id,"constraint dependency identity/order mismatch",p);
}
// Derived per-guarded-region footprint. Key provenance is from final typed
// CFG states. Include every cell access/direct helper in the exact region,
// not all owner code and not only an actually observed path. Recurse over all
// callee code including dead instructions; unknown key/provenance fails closed.
// Bound copied scope bytes and cumulative work before inserting terms.
struct RegionProof {
 Fields reads,writes;
 std::vector<uint32_t> dependencies;
};
void footprint_charge(Loaded& t,size_t n,const std::string& p){
 limit(n<=MAX_NODES-t.footprint_work,"atomic footprint proof work bound",p);
 t.footprint_work+=n;charge(t,n,p);
}
void scope_insert(Loaded& t,Fields& keys,const std::string& key,const std::string& p){
 footprint_charge(t,1,p);
 limit(!key.empty()&&key.size()<=4096,"atomic CellID length bound",p);
 if(keys.contains(key))return;
 limit(key.size()+32<=MAX_BYTES-t.footprint_bytes,"atomic footprint proof storage",p);
 t.footprint_bytes+=key.size()+32;keys.insert(key);
}
RegionProof derive_atomic_scope(Loaded& t,uint32_t ri,const std::string& p){
 const auto& a=t.p.atomic_regions[ri];RegionProof proof;
 std::set<uint32_t> seen;std::deque<uint32_t> todo;
 auto scan=[&](uint32_t fid,size_t begin,size_t end){
  const auto& code=t.p.functions[fid].code;
  for(size_t pc=begin;pc<end;++pc){
   footprint_charge(t,1,p);const auto& i=code[pc];
   if(i.op==Op::Call){const auto target=uint32_t(i.a);if(seen.insert(target).second)todo.push_back(target);}
   if(i.op!=Op::Prim||(Prim(i.a)!=Prim::CellRead&&Prim(i.a)!=Prim::CellWrite))continue;
   const auto key=t.cell_literal_pc[fid][pc];
   check(key>=0,"guarded region/helper cell access has no independently proved literal key",i.path);
   const auto& text=code[size_t(key)].literal.as_text();
   scope_insert(t,Prim(i.a)==Prim::CellRead?proof.reads:proof.writes,text,i.path);
  }
 };
 scan(a.owner,size_t(a.begin_pc)+1,a.end_pc);
 while(!todo.empty()){
  auto fid=todo.front();todo.pop_front();footprint_charge(t,1,p);
  scan(fid,0,t.p.functions[fid].code.size());
 }
 seen.insert(a.owner);proof.dependencies.assign(seen.begin(),seen.end());return proof;
}
// Check all direct effects and transitive obligations from actual admitted
// code, including potentially unreachable instructions.  Attempt has mask
// zero but its separate replay-unsafe bit must propagate through helper and
// guard predicate calls.  Ordinary enter/return boundaries also may not run
// within a transaction (no guard skipping).  CellReader is not a grant.
struct StateEffect {
 uint32_t mask=0;bool requires_atomic=false,unsafe=false;
 struct Edge{uint32_t callee;bool inside;size_t pc;};
 std::vector<Edge> calls,spawns;
};
void verify_effects(Loaded& t){
 if(!t.stateful&&!t.scheduler_seen)return; // preserve valid prior pure v5 exact path/work
 const auto count=t.p.functions.size();std::vector<StateEffect> e(count);
 for(uint32_t fid=0;fid<count;++fid){
  const auto& f=t.p.functions[fid];auto& out=e[fid];
  for(size_t pc=0;pc<f.code.size();++pc){
   charge(t,1,f.id);const auto& i=f.code[pc];const bool inside=t.stateful&&t.atomic_site[fid][pc]>=0;
   if(scheduler_site(i))check(t.scheduler_proved[fid][pc],
       "scheduler operation lacks reachable checked operand-provenance proof",i.path);
   if(i.op==Op::Call){out.calls.push_back({uint32_t(i.a),inside,pc});continue;}
   if(i.op==Op::AtomicBegin){out.mask|=EffectAtomic;out.unsafe=true;}
   if(scheduler_instruction(i.op)){
    check(!inside,"scheduler suspension/activation cannot cross atomic retry boundary",i.path);
    out.mask|=EffectActivation;out.unsafe=true;
    if(i.op==Op::Spawn)out.spawns.push_back({uint32_t(i.a),false,pc});
   }
   if(i.op!=Op::Prim)continue;
   if(!i.literal.is_null()){
    check(!inside,"operation attempt not replay safe in atomic region",i.path);out.unsafe=true;
   }
   if(Prim(i.a)==Prim::CellRead)out.mask|=EffectStateRead;
   if(Prim(i.a)==Prim::CellWrite){out.mask|=EffectStateWrite;if(!inside)out.requires_atomic=true;}
   if(Prim(i.a)==Prim::GroupNew||Prim(i.a)==Prim::GroupClose||Prim(i.a)==Prim::GroupCancel){
    check(!inside,"scheduler group activation cannot run inside atomic retry",i.path);
    out.mask|=EffectActivation;out.unsafe=true;
   }else if(Prim(i.a)==Prim::Now){
    check(!inside,"clock pause cannot run inside atomic retry",i.path);
    out.mask|=EffectClock;out.unsafe=true;
   }else if(Prim(i.a)==Prim::ContextId){
    // Existing non-pausing context identity is fixed for this activation;
    // no scheduler operation may consume it in a retry region. It is
    // still EffectContext (never pure), and guards require effect zero.
    out.mask|=EffectContext;
   }
  }
 }
 std::set<uint32_t> ordinary_guarded;
 for(const auto& r:t.p.constraints){
  if(r.boundary==ConstraintBoundary::Commit){
   if(!r.bindings.empty())e[r.target].mask|=EffectStateRead; // guard-only real tx reads
  }else{e[r.target].unsafe=true;ordinary_guarded.insert(r.target);} // ordinary guarded activation cannot be replayed inside
 }
 std::vector<std::vector<std::pair<uint32_t,bool>>> reverse(count);
 std::deque<uint32_t> todo;std::vector<bool> queued(count,false);
 for(uint32_t fid=0;fid<count;++fid){
  auto& out=e[fid];for(const auto& edge:out.calls){charge(t,1,"$/effects");reverse[edge.callee].emplace_back(fid,edge.inside);}
  if(out.mask||out.requires_atomic||out.unsafe){todo.push_back(fid);queued[fid]=true;}
 }
 while(!todo.empty()){
  auto fid=todo.front();todo.pop_front();queued[fid]=false;const auto& callee=e[fid];
  for(auto[caller,inside]:reverse[fid]){
   charge(t,1,"$/effects");auto& out=e[caller];
   const auto mask=out.mask|callee.mask;
   const auto requires_atomic=out.requires_atomic||(callee.requires_atomic&&!inside);
   const auto unsafe=out.unsafe||callee.unsafe;
   if(mask!=out.mask||requires_atomic!=out.requires_atomic||unsafe!=out.unsafe){
    out.mask=mask;out.requires_atomic=requires_atomic;out.unsafe=unsafe;
    if(!queued[caller]){todo.push_back(caller);queued[caller]=true;}
   }
  }
 }
 for(uint32_t fid=0;fid<count;++fid){
  auto& f=t.p.functions[fid];auto& out=e[fid];auto p="$/functions/"+std::to_string(fid);
  check(f.effect_mask==out.mask&&f.requires_atomic==out.requires_atomic,"wire effect/atomic-caller obligations differ from independent proof",p);
  for(const auto& call:out.calls){
   charge(t,1,p);
   if(call.inside)check(!e[call.callee].unsafe,"transitive helper is not replay safe",f.code[call.pc].path);
  }
  // Spawn is a separate scheduler activation. Its target effects are
  // verified in that definition, while the parent has an explicit
  // Activation effect. Do not import the child's transaction-caller
  // obligation into a parent or pretend that a spawn is a pure call.
  for(const auto& spawn:out.spawns){
   charge(t,1,p);const auto& path=f.code[spawn.pc].path;
   check(!e[spawn.callee].requires_atomic&&!ordinary_guarded.contains(spawn.callee),
         "spawn target requires atomic caller or ordinary synchronous guard",path);
  }
 }
 check(!e[t.p.entry].requires_atomic,"entry requires enclosing atomic activation","$/entry");
 for(const auto& r:t.p.constraints)if(r.boundary==ConstraintBoundary::Commit)
  check(e[r.predicate].mask==0&&!e[r.predicate].requires_atomic&&!e[r.predicate].unsafe,
        "commit predicate transitively replay unsafe or effectful","$/constraints/"+r.id);
}
void verify_relations(Loaded& t,const Json& j){
 check(j.at("constraints").is_array(),"expected constraint array","$/constraints");
 const auto& rows=j.at("constraints").as_array();
 std::set<uint32_t> subjects,guarded;std::string previous;
 std::vector<std::optional<RegionProof>> regions_proof(t.p.atomic_regions.size());
 for(size_t k=0;k<rows.size();++k){
  const auto path="$/constraints/"+std::to_string(k);const auto& row=rows[k];
  const bool commit=row.is_object()&&row.contains("boundary")&&row.at("boundary")==Json("commit");
  Fields shape{"id","revision","target","predicate","boundary","bindings","predicate_dependencies","target_dependencies"};
  if(commit){support(t.stateful,"commit requires exact stable atomic table",path);shape.insert("atomic");}
  fields(row,shape,path);
  ConstraintRelation r;r.id=id(row.at("id"),path);
  check(k==0||previous<r.id,"duplicate or noncanonical stable constraint ID order",path);previous=r.id;
  r.revision=num(row.at("revision"),path);check(r.revision>0,"constraint revision must be positive",path);
  r.target=relation_definition(t,row.at("target"),path+"/target");
  r.predicate=relation_definition(t,row.at("predicate"),path+"/predicate");
  const auto& boundary=str(row.at("boundary"),path);
  check(commit||boundary=="enter"||boundary=="return","unknown constraint boundary",path);
  r.boundary=commit?ConstraintBoundary::Commit:boundary=="enter"?ConstraintBoundary::Enter:ConstraintBoundary::Return;
  if(commit){
   auto it=t.atomic_by_id.find({r.target,id(row.at("atomic"),path)});
   check(it!=t.atomic_by_id.end(),"commit relation targets unknown stable atomic identity",path);
   r.atomic_region=it->second;guarded.insert(r.atomic_region);
   auto& proof=regions_proof[r.atomic_region];if(!proof)proof=derive_atomic_scope(t,r.atomic_region,path);
  }else observation_signature(t,r.target,path+"/target");
  observation_signature(t,r.predicate,path+"/predicate");
  const auto& tf=t.p.functions[r.target];const auto& pf=t.p.functions[r.predicate];
  const auto& ts=t.sigs[r.target];const auto& ps=t.sigs[r.predicate];
  check(ps.result==t.types.boolean,"constraint predicate must return exact Bool",path+"/predicate");
  const auto& edges=arr(row.at("bindings"),path);check(edges.size()==pf.ports.size(),"constraint predicate port coverage",path);
  std::vector<bool> seen(pf.ports.size());
  for(size_t z=0;z<edges.size();++z){
   const auto edgepath=path+"/bindings/"+std::to_string(z);const auto& binding=edges[z];
   fields(binding,{"port","observe","dynamic_type_check"},edgepath);
   ConstraintBinding b;b.predicate_port=relation_port(pf,binding.at("port"),edgepath);
   check(!seen[b.predicate_port],"duplicate predicate stable input port",edgepath);seen[b.predicate_port]=true;
   const auto& obs=binding.at("observe");
   check(obs.is_object()&&obs.contains("kind"),"missing observation kind",edgepath);
   const auto& kind=str(obs.at("kind"),edgepath);Ty actual=0;
   if(kind=="input"){
    check(!commit,"commit observes actual cells, not target input",edgepath);
    fields(obs,{"kind","port"},edgepath);b.observation=ConstraintObservation::Input;
    b.input_port=relation_port(tf,obs.at("port"),edgepath);actual=ts.params[b.input_port];
   }else if(kind=="result"){
    fields(obs,{"kind","exit"},edgepath);
    check(r.boundary==ConstraintBoundary::Return&&obs.at("exit")==Json("value"),"result observation only at exact normal return",edgepath);
    b.observation=ConstraintObservation::Result;actual=ts.result;
   }else if(kind=="before"||kind=="tentative"){
    check(commit,"transaction cell observation requires commit boundary",edgepath);
    fields(obs,{"kind","cell"},edgepath);b.cell=id(obs.at("cell"),edgepath);
    b.observation=kind=="before"?ConstraintObservation::BeforeCell:ConstraintObservation::TentativeCell;
    actual=t.types.any; // no host cell schema; real immutable value check required
    scope_insert(t,regions_proof[r.atomic_region]->reads,b.cell,edgepath);
   }
   else check(false,"unknown constraint observation",edgepath);
   auto expected=ps.params[b.predicate_port];
   check(t.types.compatible(actual,expected),"constraint observation type mismatch",edgepath);
   b.dynamic_type_check=actual!=expected||unknown_observation(t.types,actual)||unknown_observation(t.types,expected);
   check(binding.at("dynamic_type_check").is_bool()&&binding.at("dynamic_type_check").as_bool()==b.dynamic_type_check,
         "constraint dynamic type obligation differs from independent signature proof",edgepath);
   r.bindings.push_back(std::move(b));
  }
  subjects.insert(r.target);t.p.constraints.push_back(std::move(r));
 }
 // This first guarded transport cannot omit guards or orphan stable atomic
 // rows. A different future unguarded profile must not be silently selected.
 check(guarded.size()==t.p.atomic_regions.size(),"every atomic table entry must have an exact commit relation","$/atomic_regions");
 for(size_t k=0;k<regions_proof.size();++k){
  const auto& a=t.p.atomic_regions[k];const auto& proof=*regions_proof[k];
  auto path="$/atomic_regions/"+std::to_string(k);
  footprint_charge(t,proof.reads.size()+proof.writes.size()+1,path);
  check(a.reads.size()==proof.reads.size()&&std::equal(a.reads.begin(),a.reads.end(),proof.reads.begin())&&
        a.writes.size()==proof.writes.size()&&std::equal(a.writes.begin(),a.writes.end(),proof.writes.begin()),
        "wire read/write scope differs from independently derived guarded lexical region + helpers + observations",path);
 }
 if(t.p.constraints.empty())return;
 // Include all checked direct call sites, even unreachable instructions:
 // dependencies are source semantic impact, not sampled execution.
 // Build adjacency once so many relations don't rescan unrelated code.
 std::vector<std::vector<uint32_t>> calls(t.p.functions.size());
 for(size_t fid=0;fid<t.p.functions.size();++fid){
  const auto& f=t.p.functions[fid];charge(t,f.code.size()+1,"$/constraints");
  for(const auto& i:f.code)if(i.op==Op::Call)calls[fid].push_back(uint32_t(i.a));
 }
 size_t work=0;
 for(size_t k=0;k<t.p.constraints.size();++k){
  auto& r=t.p.constraints[k];auto path="$/constraints/"+std::to_string(k);
  r.predicate_dependencies=dependent_defs(t,calls,r.predicate,path,work);
  for(auto d:r.predicate_dependencies)
   check(!subjects.contains(d),"constraint predicate transitively activates a constrained definition",path+"/predicate");
  if(r.boundary==ConstraintBoundary::Commit){
   const auto& deps=regions_proof[r.atomic_region]->dependencies;
   footprint_charge(t,deps.size()+1,path);
   r.target_dependencies=deps;
  }else r.target_dependencies=dependent_defs(t,calls,r.target,path,work);
  exact_dependency_claim(t,rows[k].at("predicate_dependencies"),r.predicate_dependencies,path+"/predicate_dependencies");
  exact_dependency_claim(t,rows[k].at("target_dependencies"),r.target_dependencies,path+"/target_dependencies");
 }
}
// Independent closed local proof over checked CFG origins, not source,
// emitter or sampled execution. First stage concrete signatures only.
void verify_closed(Loaded& t){
 if(!t.closed)return;
 auto& fs=t.p.functions;
 check(t.types.extended_float&&!t.types.sum&&!t.types.collections,
       "closed candidate requires Float and first concrete data domain","$/functions");
 bool closure_seen=false,invoke_seen=false;
 std::vector<uint32_t> effects(fs.size());
 for(uint32_t f=0;f<fs.size();++f){
  if(!fs[f].type_params.empty())check(t.concrete_generic_calls.contains(f),"closed generic helper has no independently proved concrete instantiation",fs[f].id);
  for(uint32_t pc=0;pc<fs[f].code.size();++pc){
   const auto& i=fs[f].code[pc];charge(t,1,i.path);
   if(i.op==Op::Bind||i.op==Op::Unbind)
    check(!t.immutable.contains({f,uint32_t(i.a)}),"captured or callable binding may mutate",i.path);
   if(i.op==Op::Call||i.op==Op::Closure||i.op==Op::Invoke)
    check(t.checked_calls.contains({f,pc}),"dead callable/call site has no independently checked proof",i.path);
   if(i.op==Op::Closure){closure_seen=true;effects[f]|=EffectHeap;}
   if(i.op==Op::Invoke){invoke_seen=true;effects[f]|=EffectDynamic;}
  }
 }
 check(closure_seen&&invoke_seen,"closed root must have actual construction and invoke sites","$/functions");
 // Per-call instance proof precedes the existing target-origin union.
 // Each admitted generic formal is supplied only by exact direct creation
 // origins, with its complete concrete instantiated signature proved.
 std::map<Loaded::Origin,std::set<Loaded::Origin>> instance_feeds;
 for(const auto& [call,instance]:t.generic_callable_instances){
  charge(t,1,"$/functions");
  const auto& ins=fs.at(call.first).code.at(call.second);
  check(ins.op==Op::Call&&ins.a>=0&&uint32_t(ins.a)==instance.target&&
        t.generic_callable_formals.at(instance.target)==instance.slot&&call.first==instance.creation.first&&
        t.creation_signatures.contains(instance.creation)&&
        t.creation_signatures.at(instance.creation)==instance.resolved_signature&&
        t.constructs.contains(instance.creation),
        "generic Call instance exact stable creation/signature proof",ins.path);
  instance_feeds[{instance.target,instance.slot}].insert(instance.creation);
 }
 for(const auto& [f,slot]:t.generic_callable_formals){
  const Loaded::Origin formal{f,slot};
  check(instance_feeds.contains(formal)&&!instance_feeds.at(formal).empty()&&
        t.feeds.at(formal)==instance_feeds.at(formal),
        "generic callable formal exact complete instance origins",fs[f].id);
  size_t count=0;
  for(const auto& [site,origin]:t.invokes)if(site.first==f){
   charge(t,1,fs[f].id);check(origin==formal,"generic local invoke exact formal",fs[f].id);++count;
  }
  check(count>=1&&count<=16,"generic callable helper requires one to sixteen proved ordered local invokes",fs[f].id);
 }
 // Propagate identities of concrete construction sites through explicit
 // callable ports (not arbitrary data). Finite sets, all work charged.
 std::map<Loaded::Origin,std::set<uint32_t>> origins;
 for(auto [site,target]:t.constructs)origins[site].insert(target);
 for(auto& [dst,_]:t.feeds)origins[dst];
 bool changed;
 do{
  changed=false;
  for(auto& [dst,srcs]:t.feeds)for(auto src:srcs){
   check(origins.contains(src),"unproved callable origin","$/functions");
   for(auto target:origins.at(src)){charge(t,1,"$/functions");changed|=origins[dst].insert(target).second;}
  }
 }while(changed);
 for(auto& [dst,_]:t.feeds)check(!origins.at(dst).empty(),"unproved closed callable parameter","$/functions");
 for(auto [site,origin]:t.invokes){
  check(origins.contains(origin)&&!origins.at(origin).empty(),"unproved invoke target","$/functions");
  for(auto target:origins.at(origin)){
   check(fs[target].effect_mask==0||(fs[target].effect_mask==EffectDynamic&&t.nested_targets.contains(target)),
         "dynamic target must be pure or concrete captured-callable Dynamic",fs[site.first].id);
   t.dependencies[site.first].insert(target);
   t.admitted_invokes[site].insert(target);
  }
 }
 // Reject all direct/dynamic recursion; then compute exact effect closure
 // and compare, including syntactically present direct operation effects.
 std::vector<uint8_t> color(fs.size());
 std::function<uint32_t(uint32_t)> visit=[&](uint32_t f){
  check(color[f]!=1,"recursive closed call graph",fs[f].id);if(color[f]==2)return effects[f];
  color[f]=1;for(auto c:t.dependencies[f]){charge(t,1,fs[f].id);effects[f]|=visit(c);}
  check(effects[f]==fs[f].effect_mask&&!fs[f].requires_atomic,"closed wire effect differs from independent proof",fs[f].id);
  color[f]=2;return effects[f];
 };
 for(uint32_t f=0;f<fs.size();++f)visit(f);
 check(effects[t.p.entry]==closed_effects,"exact root closed effects required","$/functions");
}
// Shared independent loader. Optional proof extraction occurs exclusively
// after all A/B type, origin, alias, effect and scope checks succeeded.
Program load_v5_impl(const Json& descriptor,bool want_closed,
    std::map<Loaded::Origin,uint32_t>* constructs=nullptr,
    std::map<Loaded::Origin,std::set<uint32_t>>* invokes=nullptr){
 Size z;measure(descriptor,z,"$");
 Loaded loaded;headers(loaded,descriptor);code(loaded,descriptor);atomic_layout(loaded,descriptor);
 if(loaded.scheduler_seen){
  loaded.scheduler_proved.resize(loaded.p.functions.size());
  for(size_t i=0;i<loaded.p.functions.size();++i)
   loaded.scheduler_proved[i].assign(loaded.p.functions[i].code.size(),false);
 }
 size_t cells=0;for(size_t i=0;i<loaded.p.functions.size();++i)verify(loaded,i,cells);
 verify_relations(loaded,descriptor);verify_effects(loaded);verify_closed(loaded);
 loaded.p.extended_sum=loaded.types.sum;loaded.p.extended_collections=loaded.types.collections;
 loaded.p.extended_scalar=loaded.types.extended_scalar;
 loaded.p.extended_float=loaded.types.extended_float;
 if(loaded.p.extended_float){
  support(loaded.p.imports.empty()&&loaded.p.atomic_regions.empty(),"Float external/atomic combinations not yet admitted","$/functions");
  for(const auto& f:loaded.p.functions)support(!(f.effect_mask&~(loaded.closed?closed_effects:0u))&&!f.requires_atomic,"Float first cut pure synchronous or independently proved closed concrete data","$/functions");
 }
 if(want_closed){
  support(loaded.closed&&loaded.p.extended_float&&constructs&&invokes,"exact independently proved closed Float scope required","$/functions");
  for(auto [site,target]:loaded.constructs)constructs->emplace(Loaded::Origin{site.first,site.second-4096},target);
  *invokes=std::move(loaded.admitted_invokes);
  check(!constructs->empty()&&!invokes->empty(),"missing independently proved closed sites","$/functions");
 }
 return std::move(loaded.p);
}
} // namespace
Program load_checked_ir_v5(const Json& descriptor){return load_v5_impl(descriptor,false);}
bool closed_float_wire_candidate(const Json& j){
 // This untrusted selector cannot admit anything. A miss still goes to
 // the ordinary full loader, which cannot execute combined Float effects.
 if(!j.is_object()||!j.contains("schema")||j.at("schema")!=Json(5)||
    !j.contains("entry")||!j.at("entry").is_int()||!j.contains("functions")||!j.at("functions").is_array())return false;
 const auto n=j.at("entry").as_int();auto& fs=j.at("functions").as_array();
 if(n<0||uint64_t(n)>=fs.size())return false;
 auto& f=fs[size_t(n)];
 return f.is_object()&&f.contains("effect_mask")&&f.at("effect_mask")==Json(int64_t(EffectHeap|EffectDynamic));
}
std::shared_ptr<const ClosedFloatAdmission> verify_closed_float_wire(const Json& descriptor,std::string_view expected){
 // Canonical hash is checked against exact real wire; verify first to
 // bound wire resources before any digest expansion.
 std::map<Loaded::Origin,uint32_t> constructs;
 std::map<Loaded::Origin,std::set<uint32_t>> invokes;
 auto program=std::make_shared<const Program>(load_v5_impl(descriptor,true,&constructs,&invokes));
 auto digest=sha256_bytes(identity_dump(descriptor));
 if(expected!=digest)throw Error("E_VERSION","closed Float checked IR digest mismatch");
 return std::shared_ptr<const ClosedFloatAdmission>(new ClosedFloatAdmission(std::move(program),std::move(digest),std::move(constructs),std::move(invokes)));
}
} // namespace bind
