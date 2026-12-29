#include "readonly_input.hpp"
#include "loopback_signature.hpp"
#include "loopback_server_signature.hpp"
#include "loopback_sequence_signature.hpp"
#include "sqlite_session_signature.hpp"
#include "sqlite_snapshot_session_signature.hpp"
// Staged source only; not built. Actual checked Program emitter, no new runtime.
#include "checked_ir_v5.hpp"
#include "semantic_int.hpp"
#include <limits>
#include <set>

namespace bind {
namespace {
using O=Json::Object;using A=Json::Array;
void support(bool b,const char* message){if(!b)throw Error("E_UNSUPPORTED",message);}
bool supported_type(const Json& t){
 if(t.is_text())return t.as_text()!="context"&&t.as_text()!="group"&&t.as_text()!="task";
 if(auto n=integer_type(t);n)return executable_int(*n)&&t==integer_json(*n);
 if(!t.is_object()||t.as_object().size()!=1)return false;
 if(t.contains("list"))return supported_type(t.at("list"));
 if(t.contains("map"))return supported_type(t.at("map"));
 for(auto k:{"record","sum"})if(t.contains(k)){
  auto& m=t.at(k);if(!m.is_object()||(std::string_view(k)=="sum"&&m.as_object().empty()))return false;
  for(auto&[_,v]:m.as_object())if(!supported_type(v))return false;
  return true;
 }
 return false;
}
bool pure_primitive(Prim p){
 return (p>=Prim::Add&&p<=Prim::IsRecord)||(p>=Prim::Keys&&p<=Prim::JoinText);
}
bool scheduler_primitive(Prim p){
 return p==Prim::GroupNew||p==Prim::GroupClose||p==Prim::GroupCancel||p==Prim::Now||p==Prim::ContextId;
}
A edges(const std::vector<uint32_t>& v){A a;for(auto n:v)a.emplace_back(int64_t(n));return a;}
A names(const std::vector<std::string>& v){A a;for(auto& n:v)a.emplace_back(n);return a;}
}
Json describe_checked_ir_v5(const Program& p){
 support(p.source_schema==1,"schema5 requires ordinary source schema1");
 const bool readonly_input=cursor_program(p)||loopback_program(p)||server_program(p)||sequence_program(p)||session_capability_program(p)||snapshot_session_program(p);
 if(output_cursor_program(p))support(output_result_type(p.functions.at(p.entry)),"output cursor entry requires concrete Ok/Error Sum");
 support(p.imports.empty()||readonly_input,"schema5 foreign imports not independently verified outside exact bounded cursor/loopback signatures");
 if(readonly_input)support(p.atomic_regions.empty()&&p.constraints.empty()&&!p.extended_scalar,
          "read-only cursor profile excludes guarded state and managed integer width");
 A imports;
 if(readonly_input)for(size_t k=0;k<p.imports.size();++k){const auto& i=p.imports[k];A ports{O{{"id",i.ports.front()},{"slot",0},{"type",i.param_types.front()}}};
  imports.emplace_back(O{{"id",i.id},{"index",int64_t(k)},{"package",i.package},{"version",i.version},{"operation",i.operation},{"abi",i.abi},{"ports",std::move(ports)},{"returns",i.returns},{"effect","external"}});
 }
 // Scope of the first stateful cut: only explicit guarded atomic sites;
 // anonymous/unguarded named sites remain in their old source/IR profile.
 // No business approval or host CellID permission is conferred.
 const bool stateful=!p.atomic_regions.empty();
 constexpr uint32_t state_effects=EffectStateRead|EffectStateWrite|EffectAtomic;
 constexpr uint32_t scheduler_effects=EffectActivation|EffectClock|EffectContext;
 std::set<std::pair<uint32_t,uint32_t>> atomic_begins,atomic_ends;
 std::set<uint32_t> guarded;
 A atomic_regions;
 for(const auto& c:p.constraints)if(c.boundary==ConstraintBoundary::Commit){
  support(c.atomic_region<p.atomic_regions.size(),"commit constraint lacks explicit atomic site");
  guarded.insert(c.atomic_region);
 }
 for(uint32_t ri=0;ri<p.atomic_regions.size();++ri){
  const auto& a=p.atomic_regions[ri];
  support(a.footprint_complete&&guarded.contains(ri)&&a.owner<p.functions.size()&&!a.id.empty(),
          "schema5 requires every stable atomic site guarded with complete literal footprint");
  const auto& f=p.functions[a.owner];
  support(a.begin_pc<a.end_pc&&a.end_pc<f.code.size()&&
          f.code[a.begin_pc].op==Op::AtomicBegin&&f.code[a.end_pc].op==Op::AtomicEnd&&
          f.code[a.begin_pc].a==int32_t(a.end_pc)&&f.code[a.end_pc].a==int32_t(a.begin_pc)&&
          atomic_begins.emplace(a.owner,a.begin_pc).second&&atomic_ends.emplace(a.owner,a.end_pc).second,
          "invalid stable atomic activation pair");
  atomic_regions.emplace_back(O{{"target",f.id},{"id",a.id},{"begin_pc",int64_t(a.begin_pc)},
          {"end_pc",int64_t(a.end_pc)},{"reads",names(a.reads)},{"writes",names(a.writes)},{"footprint_complete",true}});
 }
 A functions;
 for(size_t fid=0;fid<p.functions.size();++fid){
  const auto& f=p.functions[fid];support(!(f.effect_mask&~(readonly_input?EffectForeign:(scheduler_effects|(stateful?state_effects:0u))))&&(stateful||!f.requires_atomic),"schema5 outside guarded state / ordinary scheduler / read-only cursor profile");
  support(f.exits==std::vector<std::string>{"value"}||f.typed_exits,"schema5 legacy reason-record exits not admitted");
  if(f.typed_exits){
   support(f.exits.size()>=2&&f.returns.is_object()&&f.returns.contains("sum")&&f.returns.at("sum").is_object(),
           "typed exit signature must derive complete Sum");
   std::vector<std::string> names;for(const auto& [name,_]:f.returns.at("sum").as_object())names.push_back(name);
   support(names==f.exits&&!f.effect_mask&&!f.requires_atomic,"typed exit case order/proof differs");
  }
  support(supported_type(f.returns),"schema5 unsupported exact return type");
  A ports,code;
  for(size_t i=0;i<f.ports.size();++i){
   support(supported_type(f.param_types.at(i)),"schema5 unsupported exact parameter type");
   ports.emplace_back(O{{"id",f.ports[i]},{"slot",int64_t(i)},{"type",f.param_types[i]}});
  }
  for(size_t pc=0;pc<f.code.size();++pc){
   const auto& x=f.code[pc];O row{{"pc",int64_t(pc)},{"op",std::string(op_name(x.op))},{"a",x.a},{"b",x.b},{"path",x.path}};
   switch(x.op){
   case Op::Const:row.emplace("literal",x.literal);break;
   case Op::ConstInt:{
    support(x.a==0&&x.b==0&&x.literal.is_object()&&x.literal.as_object().size()==2&&
            x.literal.contains("type")&&x.literal.contains("bits_hex"),"invalid exact integer literal");
    auto n=integer_type(x.literal.at("type"));
    support(n&&executable_int(*n)&&x.literal.at("type")==canonical_integer_json(*n)&&
            valid_hex_bits(x.literal.at("bits_hex"),*n),"invalid exact integer literal type/bits");
    row.emplace("literal",x.literal);break;}
   case Op::IntBinary:case Op::BitBinary:case Op::BitUnary:case Op::Shift:case Op::IntCompare:case Op::CastInt:{
    // Same row vocabulary as historical closed scalar IR, but no legacy
    // width restriction. checked_operand_type is NEVER emitted; the
    // independent verifier recomputes it from the converged typed stack.
    auto operand=integer_type(x.checked_operand_type);
    support(operand&&executable_int(*operand)&&x.b==0,"missing checked integer operand type");
    const bool policy=x.op==Op::IntBinary||x.op==Op::CastInt;
    support(policy?(x.a==0||x.a==1):x.a==0,"invalid integer operation mode");
    row["a"]=0;
    if(x.op==Op::CastInt){
     auto to=integer_type(x.literal);
     support(to&&executable_int(*to)&&x.literal==canonical_integer_json(*to),"invalid cast target");
     row.emplace("to",x.literal);row.emplace("mode",x.a?"wrap":"checked");
    }else{
     row.emplace("operator",x.text);
     if(x.op==Op::IntBinary)row.emplace("overflow",x.a?"wrap":"checked");
     if(x.op==Op::Shift)row.emplace("count_policy","checked");
    }
    break;}
   case Op::Record:
    if(x.literal.is_array())row.emplace("literal",x.literal);
    else{
     support(x.literal.is_object()&&x.literal.as_object().size()==2&&x.literal.contains("keys")&&
             x.literal.contains("map_type")&&x.literal.at("keys").is_array()&&
             x.literal.at("map_type").is_object()&&x.literal.at("map_type").contains("map")&&
             supported_type(x.literal.at("map_type")),"invalid supported typed map literal");
     row.emplace("literal",x.literal.at("keys"));row.emplace("type",x.literal.at("map_type"));
    }
    break;
   case Op::Load:case Op::Bind:case Op::Unbind:case Op::List:case Op::Jump:case Op::JumpFalse:
   case Op::End:case Op::Dup:case Op::Pop:break;
   case Op::Call:row.emplace("edges",edges(x.edges));break;
   case Op::ForeignCall:
    support(readonly_input&&x.a>=0&&size_t(x.a)<p.imports.size()&&x.b==1&&x.edges==std::vector<uint32_t>{0},
            "schema5 unsupported foreign operation or stable input edge");
    row.emplace("edges",edges(x.edges));break;
   case Op::Spawn:
    support(x.a>=0&&size_t(x.a)<p.functions.size()&&p.functions[size_t(x.a)].type_params.empty(),
            "schema5 first async cut requires concrete spawned target (generic direct calls still supported)");
    row.emplace("edges",edges(x.edges));break;
   case Op::Emit:case Op::Wait:
    support(!x.text.starts_with("@callback/"),"schema5 callback event capability not yet verified");
    row.emplace("text",x.text);break;
   case Op::Join:break;
   case Op::AtomicBegin:case Op::AtomicEnd:
    support(stateful&&(x.op==Op::AtomicBegin?atomic_begins:atomic_ends).contains(
           {uint32_t(fid),uint32_t(pc)}),"schema5 unnamed or unguarded atomic site not yet admitted");break;
   case Op::Prim:
    support(x.a>=0&&x.a<=int32_t(Prim::JoinText)&&(pure_primitive(Prim(x.a))||scheduler_primitive(Prim(x.a))||(stateful&&(Prim(x.a)==Prim::CellRead||Prim(x.a)==Prim::CellWrite))),"schema5 primitive not yet independently admitted");
    row.emplace("primitive",std::string(prim_name(Prim(x.a))));
    if(!x.literal.is_null()){
     support(x.literal.is_object()&&x.literal.as_object().size()==2&&x.literal.contains("attempt")&&x.literal.contains("operands"),
             "unsupported checked primitive mode");
     row.emplace("attempt",O{{"result",x.literal.at("attempt")},{"operands",x.literal.at("operands")}});
    }
    break;
   case Op::Variant:
    support(supported_type(x.literal),"schema5 unsupported finite sum witness");
    row.emplace("type",x.literal);row.emplace("case",x.text);break;
   case Op::Match:{
    support(supported_type(x.literal)&&x.literal.contains("sum")&&x.edges.size()==x.refs.size()&&x.edges.size()==x.literal.at("sum").as_object().size()&&
            x.a>int32_t(pc)&&size_t(x.a)<=f.code.size(),"schema5 missing exact lexical match region witness");
    A arms;size_t i=0;
    for(const auto&[id,_]:x.literal.at("sum").as_object()){
     Json slot=x.refs[i]<0?Json{}:Json(x.refs[i]);
     arms.emplace_back(O{{"case",id},{"target_pc",int64_t(x.edges[i])},{"bind_slot",std::move(slot)}});++i;
    }
    row.emplace("type",x.literal);row.emplace("arms",std::move(arms));break;}
   default:throw Error("E_UNSUPPORTED","schema5 operation not yet independently verified",x.path);
   }
   code.emplace_back(std::move(row));
  }
  functions.emplace_back(O{{"id",f.id},{"index",int64_t(fid)},{"ports",std::move(ports)},
    {"locals",names(f.locals)},{"returns",f.returns},{"exits",names(f.exits)},{"type_params",names(f.type_params)},
    {"effect_mask",int64_t(f.effect_mask)},{"requires_atomic",f.requires_atomic},{"may_pause",bool(f.effect_mask&EFFECT_MAY_PAUSE)},{"code",std::move(code)}});
 }
 A constraints;
 for(const auto& c:p.constraints){
  const bool commit=c.boundary==ConstraintBoundary::Commit;
  support(commit?(c.atomic_region<p.atomic_regions.size()&&p.atomic_regions[c.atomic_region].owner==c.target):
          ((c.boundary==ConstraintBoundary::Enter||c.boundary==ConstraintBoundary::Return)&&c.atomic_region==UINT32_MAX),
          "schema5 invalid constraint activation boundary");
  const auto& target=p.functions.at(c.target);const auto& predicate=p.functions.at(c.predicate);
  A bindings,dependencies,subject;
  for(const auto& b:c.bindings){
   O observe;
   if(commit){
    support((b.observation==ConstraintObservation::BeforeCell||b.observation==ConstraintObservation::TentativeCell)&&
            !b.cell.empty()&&b.dynamic_type_check,"schema5 invalid commit observation");
    observe=O{{"kind",b.observation==ConstraintObservation::BeforeCell?"before":"tentative"},{"cell",b.cell}};
   }else if(b.observation==ConstraintObservation::Input)
    observe=O{{"kind","input"},{"port",target.ports.at(b.input_port)}};
   else{
    support(b.observation==ConstraintObservation::Result&&c.boundary==ConstraintBoundary::Return,
            "schema5 unsupported constraint observation");
    observe=O{{"kind","result"},{"exit","value"}};
   }
   support(commit||b.cell.empty(),"schema5 non-commit constraint must not carry a cell");
   bindings.emplace_back(O{{"port",predicate.ports.at(b.predicate_port)},{"observe",std::move(observe)},
                            {"dynamic_type_check",b.dynamic_type_check}});
  }
  for(auto d:c.predicate_dependencies)dependencies.emplace_back(p.functions.at(d).id);
  for(auto d:c.target_dependencies)subject.emplace_back(p.functions.at(d).id);
  O relation{{"id",c.id},{"revision",c.revision},{"target",target.id},{"predicate",predicate.id},
      {"boundary",commit?"commit":c.boundary==ConstraintBoundary::Enter?"enter":"return"},{"bindings",std::move(bindings)},
      {"predicate_dependencies",std::move(dependencies)},{"target_dependencies",std::move(subject)}};
  if(commit)relation.emplace("atomic",p.atomic_regions.at(c.atomic_region).id);
  constraints.emplace_back(std::move(relation));
 }
 return O{{"schema",5},{"source_schema",int64_t(p.source_schema)},{"entry",int64_t(p.entry)},{"functions",std::move(functions)},
          {"imports",std::move(imports)},{"constraints",std::move(constraints)},{"atomic_regions",std::move(atomic_regions)}};
}
}
