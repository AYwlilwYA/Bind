#include "ir.hpp"
#include "semantic_int.hpp"
#include "semantic_float.hpp"
#include <algorithm>
#include <charconv>
#include <deque>
#include <limits>
#include <optional>
#include <set>
#include <sstream>
#include <utility>
#include <tuple>

#include "frontend_detail.hpp"
#include "failure_domain.hpp"
#include "checked_ir_v5.hpp"
namespace bind {
namespace {
using S=std::set<std::string,std::less<>>;
using Env=std::map<std::string,Json,std::less<>>;
// Definite-empty is a flow fact only, not a source type or Any witness.
// It is carried with ordinary lexical locals and intersected at joins.
struct FlowEnv : Env { S empty_lists; };
const Json Any("any"), I64("i64"), Bool("bool"), Text("text"), Unit("unit");
// URI-like path segments retain stable IDs without ambiguity. Extremely long
// user-supplied IDs remain in Program metadata, not duplicated into every PC.
std::string short_path(std::string s){
    if(s.size()>1024){size_t n=1008;while(n&&((static_cast<unsigned char>(s[n])&0xc0)==0x80))--n;s.resize(n);s+="...[truncated]";}
    return s;
}
std::string segment(std::string_view s){
    std::string r;for(char c:s){if(c=='~')r+="~0";else if(c=='/')r+="~1";else r+=c;if(r.size()>1024)break;}return short_path(std::move(r));
}
const S base_types={"any","i64","bool","text","unit","group","task","context"};
bool id(const Json& j){return j.is_text()&&!j.as_text().empty();}
bool coordinate(const Json& j){
    if(!id(j)||j.as_text().size()>128)return false;
    for(unsigned char c:j.as_text())if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='_'||c=='-'))return false;
    return true;
}
bool resource_id(const Json& j){return coordinate(j);}
// Callback-origin events belong to the trusted native registration bridge.
// A graph may wait on that namespace but can never manufacture its delivery.
constexpr std::string_view callback_prefix="@callback/";
bool callback_event(std::string_view event){return event.starts_with(callback_prefix);}
bool exact_version(const Json& j){return coordinate(j)&&j.as_text()!="latest"&&j.as_text()!="head"&&j.as_text()!="stable";}
void fields(const Json& j,std::initializer_list<std::string_view> req,std::initializer_list<std::string_view> opt,const std::string& p){
    need(j.is_object(),"E_SCHEMA","expected object",p);
    for(auto k:req)need(j.contains(k),"E_SCHEMA","missing field: "+std::string(k),p);
    for(auto&[k,v]:j.as_object())need(std::find(req.begin(),req.end(),k)!=req.end()||std::find(opt.begin(),opt.end(),k)!=opt.end(),"E_SCHEMA","extra field: "+k,p);
}
std::string strid(const Json& j,const std::string& p,std::string code="E_SCHEMA"){need(id(j),code,"invalid identity",p);return j.as_text();}
const A& arr(const Json& j,const std::string& p){need(j.is_array(),"E_SCHEMA","expected ordered array",p);return j.as_array();}
const O& obj(const Json& j,const std::string& p){need(j.is_object(),"E_SCHEMA","expected object",p);return j.as_object();}
const Json& optional(const Json& j,std::string_view k,const Json& d){return j.contains(k)?j.at(k):d;}
const A empty_a;
Json list_t(Json j){return O{{"list",std::move(j)}};}
Json cell_t(Json j){return O{{"cell",std::move(j)}};}
Json map_t(Json j){return O{{"map",std::move(j)}};}
Json record_t(O j){return O{{"record",std::move(j)}};}
bool kind(const Json& j,std::string_view k){return j.is_object()&&j.as_object().size()==1&&j.contains(k);}
bool same_keys(const O& a,const O& b){if(a.size()!=b.size())return false;auto i=a.begin(),j=b.begin();for(;i!=a.end();++i,++j)if(i->first!=j->first)return false;return true;}
S variables(const Json& x,const std::string& p){
    S v;for(auto& t:arr(x,p)){auto k=strid(t,p,"E_TYPE");need(!base_types.contains(k)&&v.insert(k).second,"E_TYPE","invalid/repeated type parameter",p);}return v;
}
bool valid_type(const Json& t,const S& vars,const std::string& p){
    if(t.is_text())return base_types.contains(t.as_text())||vars.contains(t.as_text());
    if(auto n=integer_type(t);n)return executable_int(*n);
    if(float_type(t))return true;
    if(canonical_bool(t))return true;
    if(kind(t,"list"))return valid_type(t.at("list"),vars,p);
    if(kind(t,"map"))return valid_type(t.at("map"),vars,p);
    if(kind(t,"cell"))return valid_type(t.at("cell"),vars,p);
    if(kind(t,"resource"))return resource_id(t.at("resource"));
    if(kind(t,"record")||kind(t,"sum")){
        const auto& [form,fields]=*t.as_object().begin();
        if(!fields.is_object()||(form=="sum"&&fields.as_object().empty()))return false;
        for(auto&[k,v]:fields.as_object())if(k.empty()||!valid_type(v,vars,p))return false;
        return true;
    }
    if(kind(t,"closure")){
        auto& c=t.at("closure");fields(c,{"params","returns"},{"target","type_params"},p);
        S all=vars;if(c.contains("type_params")){auto sub=variables(c.at("type_params"),p);all.insert(sub.begin(),sub.end());}
        if(c.contains("target")&&!id(c.at("target")))return false;
        if(!c.at("params").is_object())return false;
        for(auto&[k,v]:c.at("params").as_object())if(k.empty()||!valid_type(v,all,p))return false;
        return valid_type(c.at("returns"),all,p);
    }
    return false;
}
// Source type forms normalize once before lexical checking and lowering.
// Internal i64/Bool representations remain identical to legacy VM metadata.
// Narrow integer types remain exact; no implicit cast or structural coercion.
Json normalize_source_type(const Json& t,bool& extended){
    if(auto n=integer_type(t);n){if(*n!=Int64S)extended=true;return integer_json(*n);}
    if(canonical_bool(t))return Bool;
    if(kind(t,"list"))return list_t(normalize_source_type(t.at("list"),extended));
    if(kind(t,"map"))return map_t(normalize_source_type(t.at("map"),extended));
    if(kind(t,"cell"))return cell_t(normalize_source_type(t.at("cell"),extended));
    if(kind(t,"record")||kind(t,"sum")){
        const auto& [form,fields]=*t.as_object().begin();
        O out;for(auto& [k,v]:fields.as_object())out.emplace(k,normalize_source_type(v,extended));
        return O{{form,std::move(out)}};
    }
    if(kind(t,"closure")){
        O out=t.at("closure").as_object();O ports;
        for(auto&[k,v]:out.at("params").as_object())ports.emplace(k,normalize_source_type(v,extended));
        out["params"]=std::move(ports);
        out["returns"]=normalize_source_type(out.at("returns"),extended);
        return O{{"closure",std::move(out)}};
    }
    return t;
}
bool contains_sum_type(const Json& t){
    if(kind(t,"sum"))return true;
    if(kind(t,"list")||kind(t,"cell")||kind(t,"map"))return contains_sum_type(t.as_object().begin()->second);
    if(kind(t,"record"))for(const auto& [_,v]:t.at("record").as_object()){if(contains_sum_type(v))return true;}
    if(kind(t,"closure")){
        const auto& c=t.at("closure");
        if(contains_sum_type(c.at("returns")))return true;
        for(const auto& [_,v]:c.at("params").as_object())if(contains_sum_type(v))return true;
    }
    return false;
}
bool contains_map_type(const Json& t){
    if(kind(t,"map"))return true;
    if(kind(t,"list")||kind(t,"cell"))return contains_map_type(t.as_object().begin()->second);
    if(kind(t,"record")||kind(t,"sum"))
        for(const auto& [_,v]:t.as_object().begin()->second.as_object())if(contains_map_type(v))return true;
    if(kind(t,"closure")){
        const auto& c=t.at("closure");
        if(contains_map_type(c.at("returns")))return true;
        for(const auto& [_,v]:c.at("params").as_object())if(contains_map_type(v))return true;
    }
    return false;
}
// This first executable witness profile does not instantiate independently
// quantified nested closures inside finite sums. Refuse rather than permit
// an outer same-spelled type variable to capture the nested binder.
bool supported_sum_witness(const Json& t,bool inside=false){
    if(kind(t,"sum")||kind(t,"record")){
        const auto& [form,fields]=*t.as_object().begin();
        for(const auto& [_,v]:fields.as_object())if(!supported_sum_witness(v,inside||form=="sum"))return false;
    }else if(kind(t,"list")||kind(t,"cell")||kind(t,"map")){
        return supported_sum_witness(t.as_object().begin()->second,inside||kind(t,"map"));
    }else if(kind(t,"closure")){
        const auto& c=t.at("closure");
        if(inside&&c.contains("type_params")&&!c.at("type_params").as_array().empty())return false;
        if(!supported_sum_witness(c.at("returns"),inside))return false;
        for(const auto& [_,v]:c.at("params").as_object())if(!supported_sum_witness(v,inside))return false;
    }
    return true;
}
bool fixed32_source_type(const Json& t){
    return canonical_bool(t)||t==canonical_integer_json(Int32S)||t==canonical_integer_json(Int32U);
}
bool fixed32_internal_type(const Json& t){
    return t==Bool||t==integer_json(Int32S)||t==integer_json(Int32U);
}
Json fixed32_descriptor(const Json& t){return t==Bool?Json(O{{"kind","bool"}}):t;}
Json scalar_descriptor(const Json& t){
    if(auto n=integer_type(t);n&&legacy_scalar_wire_int(*n))return canonical_integer_json(*n);
    if(t==Bool||canonical_bool(t))return O{{"kind","bool"}};
    fail("E_UNSUPPORTED","mixed IR requires closed scalar signature","$");
}
bool mixed_scalar_candidate(const Program& p){
    if(p.extended_sum||p.extended_collections||p.extended_float||!p.imports.empty()||!p.constraints.empty()||!p.atomic_regions.empty())return false;
    auto scalar=[](const Json& t){auto n=integer_type(t);return (n&&legacy_scalar_wire_int(*n))||t==Bool||canonical_bool(t);};
    auto legacy_int=[](const Json& t){auto n=integer_type(t);return n&&legacy_scalar_wire_int(*n);};
    for(auto& f:p.functions){
        if(f.effect_mask||f.requires_atomic||!f.type_params.empty()||f.exits!=std::vector<std::string>{"value"}||
           !scalar(f.returns))return false;
        for(auto& t:f.param_types)if(!scalar(t))return false;
        for(auto& i:f.code){
            switch(i.op){
            case Op::Const:if(!i.literal.is_int()&&!i.literal.is_bool())return false;break;
            case Op::Prim:if(i.a<0||i.a>int(Prim::Select))return false;break;
            case Op::ConstInt:
                if(!i.literal.is_object()||!i.literal.contains("type")||!legacy_int(i.literal.at("type")))return false;
                break;
            case Op::CastInt:
                if(!legacy_int(i.literal)||!legacy_int(i.checked_operand_type))return false;
                break;
            case Op::IntBinary:case Op::BitBinary:case Op::BitUnary:case Op::Shift:case Op::IntCompare:
                if(!legacy_int(i.checked_operand_type))return false;
                break;
            case Op::Load:case Op::Bind:case Op::Unbind:case Op::Dup:
            case Op::Pop:case Op::Call:case Op::Jump:case Op::JumpFalse:case Op::End:break;
            default:return false;
            }
        }
    }
    return true;
}
// Concrete adapter transport, not arbitrary native pointer signatures.
// Actual C layout/range/ownership are established by the trusted adapter.
bool foreign_type(const Json& t){
    if(t==I64||t==Bool||t==Unit)return true;
    if(kind(t,"resource"))return resource_id(t.at("resource"));
    if(kind(t,"list"))return t.at("list")==I64; // bytes: adapter checks 0..255
    if(kind(t,"record")&&t.at("record").is_object()&&!t.at("record").as_object().empty()){
        for(auto&[k,v]:t.at("record").as_object())if(k.empty()||(v!=I64&&v!=Bool))return false;
        return true;
    }
    return false;
}
bool compatible(const Json& a,const Json& e){
    if(a==e||a==Any||e==Any)return true;
    if(kind(a,"list")&&kind(e,"list"))return compatible(a.at("list"),e.at("list"));
    if(kind(a,"cell")&&kind(e,"cell"))return a.at("cell")==e.at("cell")||a.at("cell")==Any||e.at("cell")==Any;
    // A finite sum is one full structural case table. Only exact equality
    // (handled above) admits a known sum witness; outer Any is still a dynamic
    // boundary. Do not widen a case payload or erase unselected cases.
    if(kind(a,"sum")||kind(e,"sum")||kind(a,"map")||kind(e,"map"))return false;
    if(kind(a,"record")&&kind(e,"record")){
        auto& x=a.at("record").as_object();auto& y=e.at("record").as_object();
        if(!same_keys(x,y))return false;
        for(auto&[k,t]:x)if(!compatible(t,y.at(k)))return false;
        return true;
    }
    if(kind(a,"closure")&&kind(e,"closure")){
        auto& actual=a.at("closure");auto& expected=e.at("closure");
        if(actual.contains("target")&&expected.contains("target")&&actual.at("target")!=expected.at("target"))return false;
        return actual.at("params")==expected.at("params")&&compatible(actual.at("returns"),expected.at("returns"));
    }
    return false;
}
void same(const Json& a,const Json& e,const std::string& p){if(!compatible(a,e))fail("E_TYPE","expected "+dump(e)+", got "+dump(a),p);}
// A typed exit publishes a checked case, not a dynamic text-tagged record.
// Any is allowed as a declared payload, never as evidence for a concrete
// typed payload. Products/lists recurse; protected Sum/Map remain exact.
bool exact_exit_payload(const Json& actual,const Json& expected,bool empty=false){
    if(actual==expected||expected==Any)return true;
    if(kind(actual,"list")&&kind(expected,"list")){
        if(empty&&actual.at("list")==Any)return true;
        return exact_exit_payload(actual.at("list"),expected.at("list"));
    }
    if(kind(actual,"record")&&kind(expected,"record")){
        const auto& a=actual.at("record").as_object();const auto& e=expected.at("record").as_object();
        if(!same_keys(a,e))return false;
        for(const auto& [k,v]:a)if(!exact_exit_payload(v,e.at(k)))return false;
        return true;
    }
    return false;
}
// Constraints consume detached immutable observations, not live authority.
// Any is allowed only as a pending dynamic type/liveness check. A nominal
// descriptor, managed cell or region handle is never equivalent to its layout.
bool observable_type(const Json& t){
    if(t==Any||t==Bool||t==Text||t==Unit)return true;
    if(auto n=integer_type(t);n)return executable_int(*n);
    if(float_type(t))return true;
    if(kind(t,"list")||kind(t,"map"))return observable_type(t.as_object().begin()->second);
    if(kind(t,"record")||kind(t,"sum")){
        for(auto& [_,v]:t.as_object().begin()->second.as_object())if(!observable_type(v))return false;
        return true;
    }
    return false;
}
bool observation_has_unknown(const Json& t){
    if(t==Any)return true;
    if(kind(t,"list")||kind(t,"map"))return observation_has_unknown(t.as_object().begin()->second);
    if(kind(t,"record")||kind(t,"sum")){
        for(auto& [_,v]:t.as_object().begin()->second.as_object())if(observation_has_unknown(v))return true;
    }
    return false;
}
// Invariant value witnesses cannot disappear at a data join. Recurse
// through structural products/lists only. Legacy dynamic scalar data and
// closure/resource semantics retain their separately defined rules.
bool has_join_witness(const Json& t){
    // Distinct lexical variables might be instantiated with distinct
    // invariant witnesses. A generic body cannot erase that uncertainty.
    if(t.is_text()&&!base_types.contains(t.as_text()))return true;
    if(kind(t,"sum")||kind(t,"map"))return true;
    if(kind(t,"list"))return has_join_witness(t.at("list"));
    if(kind(t,"record"))for(const auto& [_,v]:t.at("record").as_object())if(has_join_witness(v))return true;
    return false;
}
Json merge(const Json& a,const Json& b,const std::string& p="$"){
    if(a==b)return a;
    if(kind(a,"list")&&kind(b,"list"))return list_t(merge(a.at("list"),b.at("list"),p));
    if(kind(a,"record")&&kind(b,"record")&&same_keys(a.at("record").as_object(),b.at("record").as_object())){O out;for(auto& [k,t]:a.at("record").as_object())out.emplace(k,merge(t,b.at("record").at(k),p));return record_t(std::move(out));}
    // A complete Sum/Map (even nested in a product or list) is not a
    // dynamic layout. Unknown Any is not an alternative positive witness.
    need(!has_join_witness(a)&&!has_join_witness(b),"E_TYPE","incompatible or unknown complete Sum/Map or generic witness at value join; use a common type or explicit union",p);
    return Any;
}
constexpr size_t TYPE_NODES=16384,TYPE_BYTES=1048576;
Json literal_type(const Json& v,const std::string& p){
    if(v.is_null())return Unit;
    if(v.is_bool())return Bool;
    if(v.is_int())return I64;
    if(v.is_text())return Text;
    if(v.is_array()){Json result;for(auto& x:v.as_array()){auto y=literal_type(x,p);result=result.is_null()?std::move(y):merge(result,y,p);}return list_t(result.is_null()?Any:result);}
    O m;Size size;for(auto&[k,x]:v.as_object()){need(!k.empty(),"E_TYPE","empty record field",p);auto t=literal_type(x,p);bump(size,1,8+k.size(),p,TYPE_NODES,TYPE_BYTES);measure(t,size,p,0,TYPE_NODES,TYPE_BYTES);m.emplace(k,std::move(t));}return record_t(std::move(m));
}
// A generic argument term belongs to the caller's scope, and is inserted
// only once. A nested closure's type_params are lexical binders, not free
// parameters of the enclosing definition. Track those scopes explicitly;
// never recursively substitute inside an inserted caller witness.
using Shadow=std::map<std::string,std::string,std::less<>>;
void type_names(const Json& t,S& out,const S& bound,bool free_only,size_t depth=0){
    need(depth<=MAX_DEPTH,"E_RESOURCE","generic type name traversal limit");
    if(t.is_text()){
        const auto& k=t.as_text();
        if(!base_types.contains(k)&&(!free_only||!bound.contains(k)))out.insert(k);
        return;
    }
    if(kind(t,"list")||kind(t,"cell")||kind(t,"map")){type_names(t.as_object().begin()->second,out,bound,free_only,depth+1);return;}
    if(kind(t,"record")||kind(t,"sum")){
        for(auto&[_,v]:t.as_object().begin()->second.as_object())type_names(v,out,bound,free_only,depth+1);
        return;
    }
    if(kind(t,"closure")){
        const auto& c=t.at("closure");S inside=bound;
        if(c.contains("type_params"))for(const auto& b:c.at("type_params").as_array()){
            inside.insert(b.as_text());if(!free_only)out.insert(b.as_text());
        }
        for(const auto& [_,v]:c.at("params").as_object())type_names(v,out,inside,free_only,depth+1);
        type_names(c.at("returns"),out,inside,free_only,depth+1);
    }
}
struct ScopedSubstitution {
    const Env& values;
    const std::string& path;
    Size projected;
    S reserved;
    std::map<std::string,S,std::less<>> free_in_replacement;
    uint64_t serial=0;
    ScopedSubstitution(const Json& root,const Env& m,const std::string& p):values(m),path(p){
        Size original;measure(root,original,p,0,TYPE_NODES,TYPE_BYTES);
        type_names(root,reserved,{},false);
        S used;type_names(root,used,{},true);
        Size terms;
        for(const auto& key:used)if(auto i=values.find(key);i!=values.end()){
            // Bound aggregate inspected unique terms; full repeated inserted
            // expansion is separately accounted by build's output meter.
            measure(i->second,terms,p,0,TYPE_NODES,TYPE_BYTES);
            S free;type_names(i->second,free,{},true);
            type_names(i->second,reserved,{},false);free_in_replacement.emplace(key,std::move(free));
        }
    }
    std::string fresh(){
        for(;;){
            auto candidate="$bind.bound."+std::to_string(serial++);
            if(reserved.insert(candidate).second)return candidate;
        }
    }
    void node(size_t depth){
        need(depth<=MAX_DEPTH,"E_RESOURCE","generic type expansion depth limit",path);
        bump(projected,1,8,path,TYPE_NODES,TYPE_BYTES);
    }
    void key(const std::string& k){bump(projected,1,8+k.size(),path,TYPE_NODES,TYPE_BYTES);}
    Json copy(const Json& x,size_t depth){
        // Measure BEFORE allocation/copy of any repeated generic witness.
        measure(x,projected,path,depth,TYPE_NODES,TYPE_BYTES);return x;
    }
    Json renamed(const std::string& k,size_t depth){
        node(depth);bump(projected,0,k.size(),path,TYPE_NODES,TYPE_BYTES);return Json(k);
    }
    Json build(const Json& t,const Shadow& shadow,size_t depth=0){
        if(t.is_text()){
            if(auto i=shadow.find(t.as_text());i!=shadow.end())return renamed(i->second,depth);
            if(auto i=values.find(t.as_text());i!=values.end())return copy(i->second,depth);
            return copy(t,depth);
        }
        if(kind(t,"list")||kind(t,"cell")||kind(t,"map")){
            const auto& [k,v]=*t.as_object().begin();node(depth);key(k);
            return O{{k,build(v,shadow,depth+1)}};
        }
        if(kind(t,"record")||kind(t,"sum")){
            const auto& [form,fields]=*t.as_object().begin();
            node(depth);key(form);node(depth+1);O result;
            for(const auto& [k,v]:fields.as_object()){key(k);result.emplace(k,build(v,shadow,depth+2));}
            return O{{form,std::move(result)}};
        }
        if(kind(t,"closure")){
            const auto& c=t.at("closure");Shadow inside=shadow;A binders;
            // Alpha-rename just when a free caller witness inserted below
            // this binder would otherwise be captured. The generated identity
            // is fresh relative to BOTH source scopes; not a user-visible
            // guess from names/PortID. Bound references continue to use it.
            if(c.contains("type_params")){
                S blocked;for(const auto& [name,_]:shadow)blocked.insert(name);
                S used;type_names(t,used,blocked,true);
                S incoming;
                for(const auto& name:used)if(auto f=free_in_replacement.find(name);f!=free_in_replacement.end())
                    incoming.insert(f->second.begin(),f->second.end());
                for(const auto& b:c.at("type_params").as_array()){
                    auto name=b.as_text();auto id=incoming.contains(name)?fresh():name;
                    inside[name]=id;binders.emplace_back(std::move(id));
                }
            }
            node(depth);key("closure");node(depth+1);O result;
            for(const auto& [k,v]:c.as_object()){
                key(k);
                if(k=="params"){
                    node(depth+2);O params;
                    for(const auto& [port,type]:v.as_object()){key(port);params.emplace(port,build(type,inside,depth+3));}
                    result.emplace(k,std::move(params));
                }else if(k=="returns")result.emplace(k,build(v,inside,depth+2));
                else if(k=="type_params"){
                    node(depth+2);A checked;
                    for(const auto& b:binders)checked.push_back(copy(b,depth+3));
                    result.emplace(k,std::move(checked));
                }else result.emplace(k,copy(v,depth+2)); // exact optional stable target
            }
            return O{{"closure",std::move(result)}};
        }
        return copy(t,depth);
    }
};
Json substitute(const Json& t,const Env& m,const std::string& p){return ScopedSubstitution(t,m,p).build(t,{});}
bool closure_has_binders(const Json& c){return c.contains("type_params")&&!c.at("type_params").as_array().empty();}
// Static evidence collection mirrors the runtime distinction: weak
// structural Any does not override another complete witnessed type.
// Only full Sum/Map terms (and variables under their complete witness)
// contribute invariant evidence. All final edge checks happen after the
// collection, never in source evaluation or stable PortID order.
Json refine_type_evidence(const Json& a,const Json& b,const std::string& p,size_t depth=0){
    need(depth<=MAX_DEPTH,"E_RESOURCE","generic evidence nesting",p);
    if(a==b||b==Any)return a;
    if(a==Any)return b;
    if(kind(a,"list")&&kind(b,"list"))return list_t(refine_type_evidence(a.at("list"),b.at("list"),p,depth+1));
    if(kind(a,"record")&&kind(b,"record")&&same_keys(a.at("record").as_object(),b.at("record").as_object())){
        O fields;Size budget;
        for(const auto&[k,v]:a.at("record").as_object()){
            auto t=refine_type_evidence(v,b.at("record").at(k),p,depth+1);
            bump(budget,1,8+k.size(),p,TYPE_NODES,TYPE_BYTES);measure(t,budget,p,0,TYPE_NODES,TYPE_BYTES);
            fields.emplace(k,std::move(t));
        }
        return record_t(std::move(fields));
    }
    if(kind(a,"cell")&&kind(b,"cell")){
        same(a,b,p);return a.at("cell")==Any?b:a;
    }
    // For monomorphic closure contracts, preserve exact parameter shape
    // and refine the compatible return/optional stable target, not binder
    // names or variance. Separately quantified signatures remain exact.
    if(kind(a,"closure")&&kind(b,"closure")){
        const auto& x=a.at("closure");const auto& y=b.at("closure");
        if(!closure_has_binders(x)&&!closure_has_binders(y)&&x.at("params")==y.at("params")){
            same(a,b,p);O out{{"params",x.at("params")},
                {"returns",refine_type_evidence(x.at("returns"),y.at("returns"),p,depth+1)}};
            if(x.contains("target"))out.emplace("target",x.at("target"));
            else if(y.contains("target"))out.emplace("target",y.at("target"));
            if(x.contains("type_params")||y.contains("type_params"))out.emplace("type_params",A{});
            return O{{"closure",std::move(out)}};
        }
    }
    same(a,b,p);fail("E_TYPE","generic type evidence is ambiguous without a complete witness",p);
}
void unify(const Json& f,const Json& a,const S& vars,Env& m,S& exact,const std::string& p,bool collect_exact,bool invariant=false){
    if(f.is_text()&&vars.contains(f.as_text())){
        const auto& name=f.as_text();const bool full=invariant||kind(a,"sum")||kind(a,"map");
        if(full!=collect_exact)return; // all complete witness terms before all weak evidence
        auto i=m.find(name);
        if(i==m.end()){m.emplace(name,a);if(full)exact.insert(name);return;}
        if(exact.contains(name)){
            if(full)need(i->second==a,"E_TYPE","contradictory complete generic type witnesses",p);
            else same(a,i->second,p);
        }else if(full){same(i->second,a,p);i->second=a;exact.insert(name);}
        else{
            auto refined=refine_type_evidence(i->second,a,p);
            Size budget;measure(refined,budget,p,0,TYPE_NODES,TYPE_BYTES);i->second=std::move(refined);
        }
        return;
    }
    if((kind(f,"list")&&kind(a,"list"))||(kind(f,"cell")&&kind(a,"cell"))){
        auto& k=f.as_object().begin()->first;unify(f.at(k),a.at(k),vars,m,exact,p,collect_exact,invariant);return;
    }
    if(kind(f,"map")&&kind(a,"map")){unify(f.at("map"),a.at("map"),vars,m,exact,p,collect_exact,true);return;}
    if((kind(f,"record")&&kind(a,"record"))||(kind(f,"sum")&&kind(a,"sum"))){
        const auto& fp=f.as_object().begin()->second.as_object();const auto& ap=a.as_object().begin()->second.as_object();
        if(same_keys(fp,ap)){
            for(auto&[k,t]:fp)unify(t,ap.at(k),vars,m,exact,p,collect_exact,invariant||kind(f,"sum"));
            return;
        }
    }
    if(kind(f,"closure")&&kind(a,"closure")){
        const auto& formal=f.at("closure");const auto& actual=a.at("closure");
        if(!closure_has_binders(formal)&&!closure_has_binders(actual)){
            if(formal.contains("target")&&actual.contains("target"))
                need(formal.at("target")==actual.at("target"),"E_TYPE","closure target identity mismatch",p);
            const auto& fp=formal.at("params").as_object();const auto& ap=actual.at("params").as_object();
            need(same_keys(fp,ap),"E_TYPE","closure stable remaining ports mismatch",p);
            for(const auto& [k,t]:fp)unify(t,ap.at(k),vars,m,exact,p,collect_exact,invariant);
            unify(formal.at("returns"),actual.at("returns"),vars,m,exact,p,collect_exact,invariant);
        }
    }
    // Mismatched ordinary shapes or quantified closure signatures may
    // contain unresolved formals; check them only under the final solution.
}
bool known_empty_list(const Json& x,const FlowEnv& e){
    const auto& op=x.at("op");
    return (op==Json("list")&&x.at("items").as_array().empty())||
           (op==Json("const")&&x.at("value").is_array()&&x.at("value").as_array().empty())||
           (op==Json("ref")&&e.empty_lists.contains(x.at("id").as_text()));
}
Json flow_merge(const Json& a,const Json& b,bool a_empty,bool b_empty,const std::string& p){
    if(kind(a,"list")&&kind(b,"list")){
        if(a_empty&&(has_join_witness(b)||kind(b.at("list"),"record")))return b;
        if(b_empty&&(has_join_witness(a)||kind(a.at("list"),"record")))return a;
    }
    return merge(a,b,p);
}
void env_bind(FlowEnv& e,const std::string& k,Json t,const std::string& p,bool empty=false,bool keep_legacy_unknown=true){
    e.empty_lists.erase(k);if(empty&&kind(t,"list"))e.empty_lists.insert(k);
    auto i=e.find(k);if(i!=e.end()){same(t,i->second,p);if(t==Any&&keep_legacy_unknown)return;}e[k]=std::move(t);
}
FlowEnv join_env(const FlowEnv& a,const FlowEnv& b,const std::string& p){
    FlowEnv e;
    for(auto&[k,v]:a){auto i=b.find(k);if(i!=b.end()){
        bool x=a.empty_lists.contains(k),y=b.empty_lists.contains(k);
        e.emplace(k,flow_merge(v,i->second,x,y,p));
        if(x&&y)e.empty_lists.insert(k);
    }}
    return e;
}
struct Sig { Prim op; A params; Json result; };
const auto& signatures(){
    static const std::map<std::string,Sig,std::less<>> sig={
        {"add",{Prim::Add,{I64,I64},I64}},{"int_add",{Prim::Add,{I64,I64},I64}},
        {"sub",{Prim::Sub,{I64,I64},I64}},{"mul",{Prim::Mul,{I64,I64},I64}},
        {"div",{Prim::Div,{I64,I64},I64}},{"mod",{Prim::Mod,{I64,I64},I64}},
        {"lt",{Prim::Lt,{I64,I64},Bool}},{"less",{Prim::Lt,{I64,I64},Bool}},
        {"le",{Prim::Le,{I64,I64},Bool}},{"gt",{Prim::Gt,{I64,I64},Bool}},{"ge",{Prim::Ge,{I64,I64},Bool}},
        {"eq",{Prim::Eq,{Any,Any},Bool}},{"ne",{Prim::Ne,{Any,Any},Bool}},
        {"and",{Prim::And,{Bool,Bool},Bool}},{"or",{Prim::Or,{Bool,Bool},Bool}},{"not",{Prim::Not,{Bool},Bool}},
        {"select",{Prim::Select,{Bool,Any,Any},Any}},{"len",{Prim::Len,{Any},I64}},
        {"get",{Prim::Get,{Any,Any},Any}},{"append",{Prim::Append,{list_t(Any),Any},list_t(Any)}},
        {"remove",{Prim::Remove,{list_t(Any),I64},list_t(Any)}},{"concat",{Prim::Concat,{Text,Text},Text}},
        {"is_list",{Prim::IsList,{Any},Bool}},{"is_record",{Prim::IsRecord,{Any},Bool}},
        {"alloc",{Prim::Alloc,{Any},cell_t(Any)}},{"read",{Prim::Read,{cell_t(Any)},Any}},
        {"write",{Prim::Write,{cell_t(Any),Any},Bool}},{"context_id",{Prim::ContextId,{},Json("context")}},
        {"group_new",{Prim::GroupNew,{I64,I64},Json("group")}},
        {"group_close",{Prim::GroupClose,{Json("group")},Bool}},
        {"group_cancel",{Prim::GroupCancel,{Json("group"),Json("task")},Bool}},
        {"now",{Prim::Now,{},I64}},{"cell_read",{Prim::CellRead,{Text},Any}},
        {"cell_write",{Prim::CellWrite,{Text,Any},Bool}},
        {"keys",{Prim::Keys,{Any},list_t(Text)}},
        {"has",{Prim::Has,{Any,Text},Bool}},
        {"put",{Prim::Put,{Any,Any,Any},Any}},
        {"drop_key",{Prim::DropKey,{Any,Text},Any}},
        {"is_i64",{Prim::IsI64,{Any},Bool}},{"is_bool",{Prim::IsBool,{Any},Bool}},
        {"is_text",{Prim::IsText,{Any},Bool}},{"is_unit",{Prim::IsUnit,{Any},Bool}},
        {"is_ref",{Prim::IsRef,{Any},Bool}},
        {"slice",{Prim::Slice,{Any,I64,I64},Any}},
        {"i64_text",{Prim::I64Text,{I64},Text}},{"text_i64",{Prim::TextI64,{Text},I64}},
        {"text_bytes",{Prim::TextBytes,{Text},list_t(I64)}},{"bytes_text",{Prim::BytesText,{list_t(I64)},Text}},
        {"json_text",{Prim::JsonText,{Any},Text}},{"text_json",{Prim::TextJson,{Text},Any}},
        {"join_text",{Prim::JoinText,{list_t(Text),Text},Text}}
    };
    return sig;
}
struct Lower {
    const Json& graph;
    explicit Lower(const Json& g):graph(g) {}
    Program out;
    uint32_t current=0;
    std::map<std::string,uint32_t,std::less<>> slots;
    bool emit=true, atomic=false, fixed32_profile=false;
    Env fixed_slots;
    // Loop control has no new runtime instruction. Its target is the nearest
    // lexically active keep body; a break skips natural-exhaustion else.
    struct LoopControl {
        size_t start, payload_depth;
        bool inside_atomic;
        std::vector<size_t> breaks;
        std::optional<FlowEnv> break_env, continue_env;
        bool used=false;
    };
    std::vector<LoopControl*> active_loops;
    std::vector<std::pair<std::string,int32_t>> active_payloads;
    void merge_edge(std::optional<FlowEnv>& into,const FlowEnv& from,const std::string& p){
        charge_env(from,p);
        if(into){auto merged=join_env(*into,from,p);charge_env(merged,p);into=std::move(merged);}
        else into=from;
    }
    static bool same_flow(const FlowEnv& a,const FlowEnv& b){
        return static_cast<const Env&>(a)==static_cast<const Env&>(b)&&a.empty_lists==b.empty_lists;
    }
    std::set<uint32_t> constrained_targets,pure_boundary_targets;
    size_t constraint_dependency_work=0;
    bool track_atomic_footprint=false;
    uint32_t active_region=UINT32_MAX;
    struct Footprint {S reads,writes;bool unknown=false;};
    struct RegionWork {Footprint direct;std::vector<uint32_t> calls;std::vector<uint32_t> dependencies;S guard_reads;};
    std::vector<RegionWork> region_work;
    std::map<std::pair<uint32_t,std::string>,uint32_t> region_by_id;
    std::map<std::string,std::string,std::less<>> pending_atomic_id;
    struct Connection {uint32_t target; bool atomic; std::string path;};
    struct Effects {
        bool unsafe=false, needs_atomic=false, has_atomic=false;
        uint32_t mask=0;
        std::vector<Connection> calls;
        std::vector<std::pair<uint32_t,std::string>> spawns;
        Footprint cells;
    };
    std::vector<Effects> info;
    Size type_work;
    size_t instruction_count=0, metadata_bytes=0;
    void charge_env(const Env& env,const std::string& p){
        Size z;
        for(auto&[k,t]:env){bump(z,1,8+k.size(),p);measure(t,z,p);}
        bump(type_work,z.n,z.b,p);
    }
    void note_effect(uint32_t mask){info[current].mask|=mask;}
    void note_unsafe(const std::string& p,uint32_t mask) {
        need(!atomic,"E_ATOMIC","operation not replay-safe inside atomic region",p);
        info[current].unsafe=true;note_effect(mask);
    }
    void note_call(uint32_t t,const std::string& p) {
        // Reentry type checking is not a second source of authority.
        if(emit){
            info[current].calls.push_back({t,atomic,p});
            if(track_atomic_footprint&&active_region!=UINT32_MAX)region_work.at(active_region).calls.push_back(t);
        }
    }
    void charge_scope_key(const std::string& k,const std::string& p){
        size_t added=k.size()+32;
        need(added<=MAX_BYTES*2-metadata_bytes,"E_RESOURCE","constraint footprint metadata bound",p);
        metadata_bytes+=added;
    }
    void insert_scope(S& scope,const std::string& k,const std::string& p){
        if(scope.contains(k))return;
        charge_scope_key(k,p);scope.insert(k);
    }
    void note_cell_access(Prim op,const Json& source_key,const std::string& p){
        if(!emit||!track_atomic_footprint)return;
        const bool literal=source_key.is_object()&&source_key.contains("op")&&source_key.at("op")==Json("const")&&
            source_key.contains("value")&&id(source_key.at("value"));
        auto record=[&](Footprint& fp){
            if(!literal){fp.unknown=true;return;}
            insert_scope(op==Prim::CellRead?fp.reads:fp.writes,source_key.at("value").as_text(),p);
        };
        record(info[current].cells);
        if(active_region!=UINT32_MAX)record(region_work.at(active_region).direct);
    }
    void verify_effects(){
        // Monotone flags propagated through reverse call edges. Each flag
        // changes at most once per definition, avoiding quadratic scans of
        // large call chains.
        std::vector<std::vector<std::pair<uint32_t,bool>>> incoming(info.size());
        std::deque<uint32_t> pending;
        std::vector<bool> queued(info.size(),false);
        for(uint32_t i=0;i<info.size();++i){
            auto& f=info[i];
            for(auto& c:f.calls)incoming[c.target].emplace_back(i,c.atomic);
            if(f.unsafe||f.has_atomic||f.needs_atomic||f.mask){pending.push_back(i);queued[i]=true;}
        }
        while(!pending.empty()){
            auto t=pending.front();pending.pop_front();queued[t]=false;
            auto& callee=info[t];
            for(auto&[i,inside]:incoming[t]){
                auto& f=info[i];bool changed=false;
                if(callee.unsafe&&!f.unsafe){f.unsafe=true;changed=true;}
                if(callee.has_atomic&&!f.has_atomic){f.has_atomic=true;changed=true;}
                if(callee.needs_atomic&&!inside&&!f.needs_atomic){f.needs_atomic=true;changed=true;}
                uint32_t combined=f.mask|callee.mask;if(combined!=f.mask){f.mask=combined;changed=true;}
                if(changed&&!queued[i]){pending.push_back(i);queued[i]=true;}
            }
        }
        for(uint32_t i=0;i<info.size();++i){
            auto& f=info[i];out.functions[i].effect_mask=f.mask;out.functions[i].requires_atomic=f.needs_atomic;
            for(auto& c:f.calls)if(c.atomic)need(!info[c.target].unsafe&&!info[c.target].has_atomic,"E_ATOMIC","transitive call cannot run within atomic retry region",c.path);
            for(auto& [t,p]:f.spawns)need(!info[t].needs_atomic,"E_ATOMIC","spawned target requires atomic caller",p);
        }
        need(!info[out.entry].needs_atomic,"E_ATOMIC","entry requires atomic caller","$/entry");
    }
    Function& fn(){return out.functions.at(current);}
    size_t pc(){return fn().code.size();}
    size_t push(Op op,const std::string& p,int32_t a=0,int32_t b=0,Json literal={},std::vector<uint32_t> edges={},std::vector<int32_t> refs={},std::string text={}){
        if(!emit)return 0;
        need(++instruction_count<=MAX_NODES,"E_RESOURCE","lowered instruction limit",p);
        auto recorded_path=short_path(p);
        size_t added=recorded_path.size()+text.size()+edges.size()*sizeof(uint32_t)+refs.size()*sizeof(int32_t);
        need(added<=MAX_BYTES*2-metadata_bytes,"E_RESOURCE","lowered metadata byte limit",p);
        metadata_bytes+=added;
        fn().code.push_back({op,a,b,std::move(edges),std::move(text),std::move(recorded_path),std::move(literal),std::move(refs),Json{}});return pc()-1;
    }
    void patch(size_t pos,size_t target){if(emit)fn().code.at(pos).a=int32_t(target);}
    uint32_t slot(const std::string& k){
        auto i=slots.find(k);if(i!=slots.end())return i->second;
        auto n=uint32_t(fn().locals.size());slots.emplace(k,n);fn().locals.push_back(k);return n;
    }
    Json source_type(const Json& t,const S& vars,const std::string& p){
        if(fixed32_profile)need(fixed32_source_type(t),"E_TYPE","typed32 profile requires canonical i32/u32/bool",p);
        else {
            if(auto it=integer_type(t);it)need(executable_int(*it),"E_UNSUPPORTED","integer width/signedness not implemented in this executable profile",p);
            if(t.is_object()&&t.contains("kind")&&t.at("kind")==Json("ptr"))fail("E_UNSUPPORTED","read-only region layout profile not yet in shared Value executor",p);
            if(t.is_object()&&t.contains("kind")&&t.at("kind")==Json("nominal"))fail("E_UNSUPPORTED","nominal role identity needs nominal Value support; cannot erase it to layout",p);
            need(valid_type(t,vars,p),"E_TYPE","invalid declared type",p);
        }
        Size z;measure(t,z,p,0,TYPE_NODES,TYPE_BYTES);
        need(supported_sum_witness(t),"E_UNSUPPORTED","separately quantified closure inside finite sum witness not yet admitted",p);
        if(contains_sum_type(t))out.extended_sum=true;
        if(contains_map_type(t))out.extended_collections=true;
        if(contains_float_type(t))out.extended_float=true;
        return normalize_source_type(t,out.extended_scalar);
    }
    void typed_slot(const std::string& k,const Json& t,const std::string& p){
        if(!fixed32_profile)return;
        auto [i,new_slot]=fixed_slots.emplace(k,t);
        need(new_slot||i->second==t,"E_TYPE","stable slot type cannot change across activations",p);
    }
    void verify_fixed32_dag(){
        if(!fixed32_profile)return;
        std::vector<size_t> remaining(info.size());
        std::vector<std::vector<uint32_t>> incoming(info.size());
        for(uint32_t i=0;i<info.size();++i)for(auto& call:info[i].calls){
            ++remaining[i];incoming[call.target].push_back(i);
        }
        std::deque<uint32_t> ready;
        for(uint32_t i=0;i<remaining.size();++i)if(!remaining[i])ready.push_back(i);
        size_t passed=0;
        while(!ready.empty()){auto i=ready.front();ready.pop_front();++passed;
            for(auto caller:incoming[i])if(--remaining[caller]==0)ready.push_back(caller);}
        need(passed==info.size(),"E_UNSUPPORTED","recursive calls outside typed32 direct profile","$/defs");
    }
    void header(){
        need(graph.is_object()&&graph.contains("schema"),"E_SCHEMA","source schema required");
        if(graph.at("schema")==Json(3))fail("E_UNSUPPORTED","schema3 readonly layouts require existing readonly compiler/target adapter; not merged into shared Value executor");
        need(graph.at("schema")==Json(1)||graph.at("schema")==Json(2),"E_SCHEMA","unknown graph schema");
        fixed32_profile=graph.at("schema")==Json(2);out.source_schema=fixed32_profile?2:1;
        if(fixed32_profile)fields(graph,{"schema","entry","defs"},{},"$");else fields(graph,{"schema","entry","defs"},{"imports","constraints"},"$");
        const auto& defs_json=graph.at("defs");need(defs_json.is_object(),"E_SCHEMA","expected definitions map","$/defs");const auto& defs=defs_json.as_object();need(!defs.empty(),"E_SCHEMA","empty definitions");
        for(auto&[fid,def]:defs){
            std::string p=short_path("$/defs/"+segment(fid));need(!fid.empty(),"E_SCHEMA","empty def ID",p);
            const bool typed_exits=def.is_object()&&def.contains("exits")&&def.at("exits").is_object();
            // Typed exits define the single case table. No duplicated returns:
            // the complete call result is derived from the same declaration.
            if(typed_exits)fields(def,{"params","exits","body"},{"type_params"},p);
            else fields(def,{"params","returns","body"},{"exits","type_params"},p);
            if(fixed32_profile)need(!def.contains("exits")&&!def.contains("type_params"),"E_UNSUPPORTED","typed32 profile has one value exit and no generics",p);
            Function f;f.id=fid;f.typed_exits=typed_exits;S vars;
            if(def.contains("type_params")) {vars=variables(def.at("type_params"),p);for(auto& x:def.at("type_params").as_array())f.type_params.push_back(x.as_text());}
            const auto& params_json=def.at("params");need(params_json.is_object(),"E_SCHEMA","expected parameter map",p+"/params");
            for(auto&[k,t]:params_json.as_object()){need(!k.empty(),"E_TYPE","invalid parameter ID",p);f.ports.push_back(k);f.param_types.push_back(source_type(t,vars,p+"/params/"+segment(k)));}
            if(typed_exits){
                const auto& cases=def.at("exits").as_object();
                need(cases.size()>=2,"E_SCHEMA","typed exit table requires at least two stable cases; ordinary returns handles one value",p+"/exits");
                f.returns=source_type(O{{"sum",def.at("exits")}},vars,p+"/exits");
                for(const auto& [name,_]:cases)f.exits.push_back(name);
            }else{
                f.returns=source_type(def.at("returns"),vars,p+"/returns");
                S reasons;if(def.contains("exits")){for(auto& x:arr(def.at("exits"),p)){auto reason=strid(x,p);need(reasons.insert(reason).second,"E_SCHEMA","duplicate end reason",p);f.exits.push_back(reason);}need(!f.exits.empty(),"E_SCHEMA","empty exits",p);}
                else f.exits={"value"};
            }
            arr(def.at("body"),p+"/body");f.locals=f.ports;
            out.by_id.emplace(fid,uint32_t(out.functions.size()));out.functions.push_back(std::move(f));
        }
        if(graph.contains("imports")){
            const auto& imports=graph.at("imports");
            need(imports.is_object(),"E_SCHEMA","imports must be stable ID map","$/imports");
            std::map<std::tuple<std::string,std::string,std::string,std::string>,uint32_t> provider_identity;
            for(auto&[fid,decl]:imports.as_object()){
                auto p=short_path("$/imports/"+segment(fid));
                need(!fid.empty()&&!out.by_id.contains(fid),"E_REF","empty or colliding imported definition ID",p);
                fields(decl,{"package","version","operation","abi","params","returns"},{},p);
                need(coordinate(decl.at("package"))&&exact_version(decl.at("version"))&&coordinate(decl.at("operation")),
                     "E_SCHEMA","invalid pinned capability coordinate",p);
                need(decl.at("abi")==Json("bind-c-v1"),"E_ABI","unsupported capability ABI",p);
                Import f;f.id=fid;f.package=decl.at("package").as_text();f.version=decl.at("version").as_text();f.operation=decl.at("operation").as_text();f.abi="bind-c-v1";
                const auto& ps=decl.at("params");need(ps.is_object(),"E_SCHEMA","foreign parameter map required",p);
                for(auto&[k,t]:ps.as_object()){
                    need(!k.empty(),"E_TYPE","invalid foreign port ID",p);
                    auto normalized=source_type(t,{},p+"/params/"+segment(k));
                    need(foreign_type(normalized),"E_TYPE","foreign parameter must use concrete supported ABI type",p);
                    f.ports.push_back(k);f.param_types.push_back(std::move(normalized));
                }
                f.returns=source_type(decl.at("returns"),{},p+"/returns");
                need(foreign_type(f.returns),"E_TYPE","foreign return must use concrete supported ABI type",p);
                auto key=std::tuple{f.package,f.version,f.operation,f.abi};
                auto [prior,first]=provider_identity.emplace(std::move(key),uint32_t(out.imports.size()));
                if(!first){
                    auto& canonical=out.imports.at(prior->second);
                    need(canonical.ports==f.ports&&canonical.param_types==f.param_types&&canonical.returns==f.returns,
                         "E_ABI","conflicting declarations of the same pinned provider capability",p);
                }
                out.by_import.emplace(fid,uint32_t(out.imports.size()));out.imports.push_back(std::move(f));
            }
        }
        auto entry=strid(graph.at("entry"),"$/entry","E_REF");
        need(out.by_id.contains(entry),"E_REF","entry must be local checked definition","$/entry");
        out.entry=out.by_id.at(entry);info.resize(out.functions.size());
    }
    uint32_t constraint_port(const Function& f,const Json& value,const std::string& p){
        auto k=strid(value,p,"E_PORT");auto i=std::lower_bound(f.ports.begin(),f.ports.end(),k);
        need(i!=f.ports.end()&&*i==k,"E_PORT","unknown stable observation/predicate port "+k,p);
        return uint32_t(i-f.ports.begin());
    }
    uint32_t constraint_def(const Json& value,const std::string& p){
        auto k=strid(value,p,"E_REF");auto i=out.by_id.find(k);
        need(i!=out.by_id.end(),"E_REF","constraint requires checked local definition "+k,p);
        return i->second;
    }
    void check_observation_signature(const Function& f,const std::string& p){
        need(f.type_params.empty()&&f.exits==std::vector<std::string>{"value"},"E_CONSTRAINT_UNSUPPORTED","constraint boundaries need concrete single-value definition",p);
        for(const auto& t:f.param_types)need(observable_type(t),"E_CONSTRAINT_UNSUPPORTED","constraint endpoints require immutable observation types; live authority not admitted",p);
        need(observable_type(f.returns),"E_CONSTRAINT_UNSUPPORTED","constraint boundary result requires immutable observation type",p);
    }
    void constraint_headers(){
        if(!graph.contains("constraints"))return;
        const auto& raw=graph.at("constraints");need(raw.is_object(),"E_SCHEMA","constraints must be a stable ID map","$/constraints");
        const auto& cs=raw.as_object();
        need(cs.size()<=4096,"E_RESOURCE","constraint count bound","$/constraints");
        for(const auto& [idv,c]:cs){
            auto p=short_path("$/constraints/"+segment(idv));
            need(!idv.empty(),"E_SCHEMA","invalid constraint ID",p);
            fields(c,{"revision","target","boundary","predicate","bindings"},{"atomic"},p);
            const auto& rev=c.at("revision");need(rev.is_int()&&rev.as_int()>0,"E_SCHEMA","constraint revision must be positive exact i64",p);
            ConstraintRelation r;r.id=idv;r.revision=rev.as_int();
            r.target=constraint_def(c.at("target"),p+"/target");r.predicate=constraint_def(c.at("predicate"),p+"/predicate");
            const auto& target_f=out.functions.at(r.target);const auto& pred_f=out.functions.at(r.predicate);
            auto boundary=strid(c.at("boundary"),p+"/boundary");
            need(boundary=="enter"||boundary=="return"||boundary=="commit","E_SCHEMA","constraint boundary must be enter, return or commit",p);
            if(boundary=="commit"){
                need(c.contains("atomic"),"E_SCHEMA","commit relation must identify an explicit stable atomic id",p);
                pending_atomic_id.emplace(idv,strid(c.at("atomic"),p+"/atomic","E_REF"));
                r.boundary=ConstraintBoundary::Commit;track_atomic_footprint=true;
            }else {
                need(!c.contains("atomic"),"E_SCHEMA","atomic id belongs only to commit relation",p);
                r.boundary=boundary=="enter"?ConstraintBoundary::Enter:ConstraintBoundary::Return;
                check_observation_signature(target_f,p+"/target");
                pure_boundary_targets.insert(r.target);
            }
            check_observation_signature(pred_f,p+"/predicate");
            need(pred_f.returns==Bool,"E_TYPE","constraint predicate must declare exact Bool return",p+"/predicate");
            std::set<uint32_t> seen;size_t pos=0;
            const auto& bindings=arr(c.at("bindings"),p);
            need(bindings.size()==pred_f.ports.size(),"E_PORT","constraint must bind every stable predicate input exactly once",p);
            for(const auto& b:bindings){
                auto q=short_path(p+"/bindings/"+std::to_string(pos++));fields(b,{"port","observe"},{},q);
                ConstraintBinding edge;edge.predicate_port=constraint_port(pred_f,b.at("port"),q+"/port");
                need(seen.insert(edge.predicate_port).second,"E_PORT","duplicate predicate input port",q);
                const auto& obs=b.at("observe");
                need(obs.is_object()&&obs.contains("kind"),"E_SCHEMA","observation kind required",q+"/observe");
                auto k=strid(obs.at("kind"),q+"/observe/kind");
                Json actual;
                if(k=="input"){
                    need(r.boundary!=ConstraintBoundary::Commit,"E_CONSTRAINT_UNSUPPORTED","commit observes actual transaction cells, not future function return/input",q);
                    fields(obs,{"kind","port"},{},q+"/observe");
                    edge.observation=ConstraintObservation::Input;edge.input_port=constraint_port(target_f,obs.at("port"),q+"/observe/port");
                    actual=target_f.param_types.at(edge.input_port);
                }else if(k=="result"){
                    fields(obs,{"kind","exit"},{},q+"/observe");
                    need(r.boundary==ConstraintBoundary::Return&&obs.at("exit")==Json("value"),"E_CONSTRAINT_UNSUPPORTED","result observation requires normal return boundary",q);
                    edge.observation=ConstraintObservation::Result;actual=target_f.returns;
                }else if(k=="before"||k=="tentative"){
                    need(r.boundary==ConstraintBoundary::Commit,"E_CONSTRAINT_UNSUPPORTED","transaction cell observation requires commit boundary",q);
                    fields(obs,{"kind","cell"},{},q+"/observe");
                    edge.cell=strid(obs.at("cell"),q+"/observe/cell","E_CELL");
                    edge.observation=k=="before"?ConstraintObservation::BeforeCell:ConstraintObservation::TentativeCell;
                    // Existing CellStore has no declared type schema; its real
                    // immutable snapshot is dynamically checked against the
                    // ordinary predicate's port. A literal key is not a grant.
                    actual=Any;
                }else fail("E_CONSTRAINT_UNSUPPORTED","unsupported observation kind (no live capability or invented future result)",q);
                const auto& expected=pred_f.param_types.at(edge.predicate_port);
                same(actual,expected,q);
                edge.dynamic_type_check=actual!=expected||observation_has_unknown(actual)||observation_has_unknown(expected);
                r.bindings.push_back(std::move(edge));
            }
            if(r.boundary==ConstraintBoundary::Commit&&!r.bindings.empty())
                // Guard observations are real transaction reads; propagate
                // this effect through the existing call graph even when the
                // subject body itself never read those registered cells.
                info.at(r.target).mask|=EffectStateRead;
            constrained_targets.insert(r.target);
            out.constraints.push_back(std::move(r));
        }
    }
    std::vector<uint32_t> dependent_defs(uint32_t root,const std::string& p){
        std::set<uint32_t> seen;std::deque<uint32_t> todo;seen.insert(root);todo.push_back(root);
        while(!todo.empty()){
            auto n=todo.front();todo.pop_front();
            need(++constraint_dependency_work<=MAX_NODES,"E_RESOURCE","constraint dependency work bound",p);
            for(const auto& e:info.at(n).calls){
                need(++constraint_dependency_work<=MAX_NODES,"E_RESOURCE","constraint dependency work bound",p);
                if(seen.insert(e.target).second)todo.push_back(e.target);
            }
        }
        return {seen.begin(),seen.end()};
    }
    void derive_region_scope(uint32_t ri,const std::string& p){
        auto& region=out.atomic_regions.at(ri);auto& work=region_work.at(ri);
        S reads,writes;
        auto merge=[&](const Footprint& fp){
            for(auto& k:fp.reads){need(++constraint_dependency_work<=MAX_NODES,"E_RESOURCE","constraint scope work bound",p);insert_scope(reads,k,p);}
            for(auto& k:fp.writes){need(++constraint_dependency_work<=MAX_NODES,"E_RESOURCE","constraint scope work bound",p);insert_scope(writes,k,p);}
        };
        merge(work.direct);bool unknown=work.direct.unknown;
        std::set<uint32_t> seen;std::deque<uint32_t> queue;
        for(auto f:work.calls)if(seen.insert(f).second)queue.push_back(f);
        while(!queue.empty()){
            auto f=queue.front();queue.pop_front();
            need(++constraint_dependency_work<=MAX_NODES,"E_RESOURCE","constraint region scope work bound",p);
            const auto& access=info.at(f).cells;unknown|=access.unknown;merge(access);
            for(auto& e:info.at(f).calls){
                need(++constraint_dependency_work<=MAX_NODES,"E_RESOURCE","constraint region scope work bound",p);
                if(seen.insert(e.target).second)queue.push_back(e.target);
            }
        }
        seen.insert(region.owner);
        region.reads.assign(reads.begin(),reads.end());region.writes.assign(writes.begin(),writes.end());
        region.footprint_complete=!unknown;
        work.dependencies.assign(seen.begin(),seen.end());
    }
    void verify_constraints(){
        if(out.constraints.empty())return;
        std::set<uint32_t> derived;
        for(auto& r:out.constraints){
            auto p=short_path("$/constraints/"+segment(r.id));
            const auto& s=out.functions.at(r.target);const auto& pred=out.functions.at(r.predicate);
            need(pred.effect_mask==0&&!pred.requires_atomic,"E_EFFECT","constraint predicate must be transitively pure and synchronous",p+"/predicate");
            r.predicate_dependencies=dependent_defs(r.predicate,p);
            for(auto f:r.predicate_dependencies)need(!constrained_targets.contains(f),"E_CONSTRAINT_CYCLE","predicate may not activate any constrained definition (including itself)",p+"/predicate");
            if(r.boundary==ConstraintBoundary::Commit){
                // Commit predicate runs inside the same replayable attempt.
                // A recoverable attempt has zero effect bits but is still
                // forbidden by the shared VM atomic rule.
                need(!info.at(r.predicate).unsafe&&!info.at(r.predicate).has_atomic,"E_ATOMIC","commit predicate has transitive replay-unsafe operation",p+"/predicate");
                auto it=region_by_id.find({r.target,pending_atomic_id.at(r.id)});
                need(it!=region_by_id.end(),"E_REF","commit relation requires actual explicit stable atomic id in target definition",p+"/atomic");
                r.atomic_region=it->second;
                if(derived.insert(r.atomic_region).second)derive_region_scope(r.atomic_region,p);
                auto& region=out.atomic_regions.at(r.atomic_region);
                need(region.footprint_complete,"E_CONSTRAINT_UNSUPPORTED","guarded atomic region or transitive helper has unknown/dynamic cell key; complete scope not proved",p+"/atomic");
                // Guard observations are actual additional transaction reads.
                // They do not imply a write or confer permission to read.
                auto& work=region_work.at(r.atomic_region);
                for(const auto& b:r.bindings){
                    need(++constraint_dependency_work<=MAX_NODES,"E_RESOURCE","constraint scope work bound",p);
                    insert_scope(work.guard_reads,b.cell,p);
                }
                need(work.dependencies.size()<=MAX_NODES-constraint_dependency_work,"E_RESOURCE","constraint dependency work bound",p);
                constraint_dependency_work+=work.dependencies.size();
                r.target_dependencies=work.dependencies;
            }else{
                need(s.effect_mask==0&&!s.requires_atomic,"E_CONSTRAINT_UNSUPPORTED","first enter/return constraint requires pure synchronous subject; cannot undo effects",p+"/target");
                r.target_dependencies=dependent_defs(r.target,p);
            }
        }
        // Merge all observed keys once per guarded region, not a quadratic
        // copy of a large footprint for each rule at the same boundary.
        for(auto ri:derived){
            auto& region=out.atomic_regions.at(ri);auto& work=region_work.at(ri);
            S reads(region.reads.begin(),region.reads.end());
            for(auto& k:work.guard_reads){
                need(++constraint_dependency_work<=MAX_NODES,"E_RESOURCE","constraint scope work bound","$/constraints");
                insert_scope(reads,k,"$/constraints");
            }
            region.reads.assign(reads.begin(),reads.end());
        }
        // Pure enter/return guards cannot run within a retry region. An
        // actual Commit guard is the explicitly designed retry boundary.
        // Calls to a commit-owning definition from within an atomic region
        // are already rejected by the existing nested/unsafe effect check.
        std::vector<std::vector<uint32_t>> incoming(info.size());
        for(uint32_t i=0;i<info.size();++i)for(const auto& c:info[i].calls)incoming[c.target].push_back(i);
        std::set<uint32_t> reaches=pure_boundary_targets;std::deque<uint32_t> todo(reaches.begin(),reaches.end());
        while(!todo.empty()){auto n=todo.front();todo.pop_front();for(auto caller:incoming[n])if(reaches.insert(caller).second)todo.push_back(caller);}
        for(const auto& f:info)for(const auto& c:f.calls)if(c.atomic&&reaches.contains(c.target))fail("E_ATOMIC","enter/return constrained activation not admitted in atomic retry region",c.path);
    }
    uint32_t target(const Json& d,const std::string& p){auto k=strid(d,p,"E_REF");need(!out.by_import.contains(k),"E_UNSUPPORTED","foreign import may only be invoked by direct call",p);need(out.by_id.contains(k),"E_REF","unknown definition "+k,p);return out.by_id.at(k);}
    template<class Fn> O params(const Fn& f){O m;for(size_t i=0;i<f.ports.size();++i)m.emplace(f.ports[i],f.param_types[i]);return m;}
    S typevars(const Function& f){return S(f.type_params.begin(),f.type_params.end());}
    struct Edges{S seen;Env inferred;std::vector<uint32_t> ids;std::vector<int32_t> refs;A names;};
    Edges edges(const Json& list,const O* ps,const S& vars,FlowEnv& e,const std::string& p,bool partial=false,bool capture=false){
        Edges ret;size_t n=0;S exact;
        struct CheckEdge {std::string port,path;Json actual;};
        std::vector<CheckEdge> obligations;Size collected;
        std::map<std::string,uint32_t,std::less<>> dense;
        if(ps){uint32_t i=0;for(auto&[k,_]:*ps)dense.emplace(k,i++);}
        for(auto& edge:arr(list,p)){
            std::string q=p+"/"+std::to_string(n++);fields(edge,{"port","value"},{},q);
            auto k=strid(edge.at("port"),q,"E_PORT");
            need(ret.seen.insert(k).second,"E_PORT","duplicate input port "+k,q);
            if(ps){auto it=ps->find(k);need(it!=ps->end(),"E_PORT","unknown input port "+k,q);ret.ids.push_back(dense.at(k));}
            const Json* expected=ps&&vars.empty()?&ps->at(k):nullptr;
            Json t=expr(edge.at("value"),e,q+"/value",expected);
            if(ps){
                if(vars.empty())same(t,ps->at(k),q);
                else{measure(t,collected,q,0,MAX_NODES,MAX_BYTES);
                    obligations.push_back({k,q,std::move(t)});}
            }
            ret.names.emplace_back(k);
            if(capture){auto& x=edge.at("value");ret.refs.push_back(x.at("op")==Json("ref")?int32_t(slot(x.at("id").as_text())):-1);}
        }
        if(ps&&!partial)need(ret.seen.size()==ps->size(),"E_PORT","missing required stable input port(s)",p);
        for(bool complete:{true,false})
            for(const auto& edge:obligations)unify(ps->at(edge.port),edge.actual,vars,ret.inferred,exact,edge.path,complete);
        for(const auto& edge:obligations)same(edge.actual,substitute(ps->at(edge.port),ret.inferred,edge.path),edge.path);
        return ret;
    }
    Json result_type(const Function& f,const Env& m,const std::string& p,bool partial=false){
        if(!partial)for(auto& t:f.type_params)need(m.contains(t),"E_TYPE","cannot infer generic parameter "+t,p);
        Json r=substitute(f.returns,m,p);
        if(!f.typed_exits&&f.exits!=std::vector<std::string>{"value"})r=record_t(O{{"reason",Text},{"value",std::move(r)}});
        return r;
    }
    Json primitive(const Json& x,FlowEnv& e,const std::string& p,bool attempt=false){
        fields(x,{"op","name","args"},{},p);auto name=strid(x.at("name"),p);auto it=signatures().find(name);
        if(fixed32_profile)need(name=="and"||name=="or"||name=="not","E_UNSUPPORTED","only boolean primitives in typed32 profile",p);
        if(it==signatures().end()){
            fail("E_REF","unknown/unregistered native primitive: "+name,p);
        }
        auto& sig=it->second;auto& args=arr(x.at("args"),p);
        if(attempt){
            need(attempt_arity(sig.op)>=0,"E_UNSUPPORTED","operation attempt requires a supported pure domain-failure primitive",p);
            // Initial implementation excludes transactional retry regions.
            // This is a local operation boundary, not arbitrary call unwind.
            note_unsafe(p,0);
        }
        if(sig.op==Prim::Alloc||sig.op==Prim::Read||sig.op==Prim::Write)note_unsafe(p,EffectHeap);
        if(sig.op==Prim::GroupNew||sig.op==Prim::GroupClose||sig.op==Prim::GroupCancel)note_unsafe(p,EffectActivation);
        if(sig.op==Prim::Now)note_unsafe(p,EffectClock);
        if(sig.op==Prim::ContextId)note_effect(EffectContext);
        if(sig.op==Prim::CellRead)note_effect(EffectStateRead);
        if(sig.op==Prim::CellWrite){note_effect(EffectStateWrite);if(!atomic)info[current].needs_atomic=true;}
        need(args.size()==sig.params.size(),"E_PORT","primitive arity mismatch",p);
        if(sig.op==Prim::CellRead||sig.op==Prim::CellWrite)note_cell_access(sig.op,args[0],p);
        A types;
        // Short circuit lowers into ordinary control jumps, not an eager primitive.
        if(sig.op==Prim::And||sig.op==Prim::Or){
            same(expr(args[0],e,p+"/args/0"),Bool,p);
            if(sig.op==Prim::Or)push(Op::Prim,p,int32_t(Prim::Not),1);
            auto skip=push(Op::JumpFalse,p);
            same(expr(args[1],e,p+"/args/1"),Bool,p);
            // Strict bool check even for dynamically typed second operand.
            push(Op::Prim,p,int32_t(Prim::Not),1);push(Op::Prim,p,int32_t(Prim::Not),1);
            auto end=push(Op::Jump,p);patch(skip,pc());push(Op::Const,p,0,0,Json(sig.op==Prim::Or));patch(end,pc());
            return Bool;
        }
        for(size_t i=0;i<args.size();++i){
            const Json* expected=sig.op==Prim::Put&&i==2&&kind(types[0],"map")?&types[0].at("map"):nullptr;
            Json t=expr(args[i],e,p+"/args/"+std::to_string(i),expected);same(t,sig.params[i],p);types.push_back(std::move(t));
        }
        Json result=sig.result;
        switch(sig.op){
            case Prim::Eq:case Prim::Ne:same(types[0],types[1],p);break;
            case Prim::Select:result=flow_merge(types[1],types[2],known_empty_list(args[1],e),known_empty_list(args[2],e),p);break;
            case Prim::Len:need(types[0]==Any||types[0]==Text||kind(types[0],"list")||kind(types[0],"record")||kind(types[0],"map"),"E_TYPE","len expects sequence or record",p);break;
            case Prim::Get:
                if(kind(types[0],"list")){same(types[1],I64,p);result=types[0].at("list");}
                else if(kind(types[0],"map")){same(types[1],Text,p);result=types[0].at("map");}
                else if(kind(types[0],"record")){
                    same(types[1],Text,p);if(args[1].at("op")==Json("const")){auto& key=args[1].at("value");need(key.is_text()&&types[0].at("record").contains(key.as_text()),"E_TYPE","unknown record field",p);result=types[0].at("record").at(key.as_text());}
                }else need(types[0]==Any,"E_TYPE","get expects list/record/map",p);
                break;
            case Prim::Append:if(kind(types[0],"list")){
                same(types[1],types[0].at("list"),p);
                // A syntactically empty literal contains no conflicting
                // value. It is not the same as an unknown list parameter.
                const bool empty=known_empty_list(args[0],e);
                const bool exact_product=empty&&kind(types[1],"record");
                if(exact_product)out.extended_collections=true;
                result=list_t(empty&&(has_join_witness(types[1])||exact_product)?types[1]:merge(types[0].at("list"),types[1],p));
            }break;
            case Prim::Remove:result=types[0];break;
            case Prim::Alloc:result=cell_t(types[0]);break;
            case Prim::Read:if(kind(types[0],"cell"))result=types[0].at("cell");break;
            case Prim::Write:if(kind(types[0],"cell"))same(types[1],types[0].at("cell"),p);break;
            case Prim::Keys:case Prim::Has:case Prim::DropKey:
                need(types[0]==Any||kind(types[0],"record")||kind(types[0],"map"),"E_TYPE","keyed primitive requires record/map",p);
                if(sig.op==Prim::DropKey&&kind(types[0],"map"))result=types[0];
                if(sig.op==Prim::DropKey&&kind(types[0],"record")&&args[1].at("op")==Json("const")){
                    const auto& key=args[1].at("value");
                    if(key.is_text()){
                        // Removing a known field returns a new product; missing
                        // keys are a no-op, exactly as at runtime.
                        auto fields=types[0].at("record").as_object();
                        fields.erase(key.as_text());result=record_t(std::move(fields));
                        out.extended_collections=true;
                    }
                }
                break;
            case Prim::Put:
                need(types[0]==Any||kind(types[0],"record")||kind(types[0],"list")||kind(types[0],"map"),"E_TYPE","put requires record/list/map",p);
                if(kind(types[0],"map")){same(types[1],Text,p);same(types[2],types[0].at("map"),p);result=types[0];}
                if(kind(types[0],"record")){
                    same(types[1],Text,p);
                    // A direct known field update produces a new product value,
                    // not an in-place mutation. Derive the exact resulting shape.
                    // Dynamic keys retain the old unknown result.
                    if(args[1].at("op")==Json("const")){
                        const auto& key=args[1].at("value");
                        if(key.is_text()&&!key.as_text().empty()&&key.as_text().size()<=4096){
                            auto fields=types[0].at("record").as_object();
                            fields.insert_or_assign(key.as_text(),types[2]);
                            if(fields.size()<=4096){
                                result=record_t(std::move(fields));
                                // Exact collection witnesses require the typed
                                // checked-IR transport, never legacy schema1.
                                out.extended_collections=true;
                            }
                        }
                    }
                }
                if(kind(types[0],"list")){same(types[1],I64,p);same(types[2],types[0].at("list"),p);result=types[0];}
                break;
            case Prim::Slice:
                need(types[0]==Any||types[0]==Text||kind(types[0],"list"),"E_TYPE","slice requires text/list",p);
                result=types[0];break;
            default:break;
        }
        if(attempt){
            auto witness=attempt_result_type(result);
            // Preserve all declared primitive obligations even if expression
            // types are erased Any. Complete runtime argument checks happen
            // BEFORE any operation-domain failure can be caught.
            A expected=sig.params;
            for(size_t j=0;j<types.size();++j)if(expected[j]==Any)expected[j]=types[j];
            if(sig.op==Prim::Get||sig.op==Prim::Put||sig.op==Prim::Remove||sig.op==Prim::Slice){
                if(kind(types[0],"list")){
                    expected[0]=types[0];expected[1]=I64;
                    if(sig.op==Prim::Put)expected[2]=types[0].at("list");
                }else if(kind(types[0],"map")&&(sig.op==Prim::Get||sig.op==Prim::Put)){
                    expected[0]=types[0];expected[1]=Text;if(sig.op==Prim::Put)expected[2]=types[0].at("map");
                }else if(kind(types[0],"record")&&(sig.op==Prim::Get||sig.op==Prim::Put)){
                    expected[0]=types[0];expected[1]=Text;
                }
            }
            out.extended_sum=true;
            push(Op::Prim,p,int32_t(sig.op),int32_t(args.size()),O{{"attempt",witness},{"operands",std::move(expected)}});
            return witness;
        }
        push(Op::Prim,p,int32_t(sig.op),int32_t(args.size()));return result;
    }
    Json typed_integer_expr(const Json& x,FlowEnv& e,const std::string& p,const std::string& op){
        out.extended_scalar=true;
        auto exact_int=[&](const Json& t)->IntType{
            auto i=integer_type(t);need(i&&executable_int(*i)&&(!fixed32_profile||i->bits==32),"E_TYPE","exact supported integer type required",p);return *i;
        };
        auto declared_int=[&](const Json& t)->IntType{
            auto i=exact_int(t);
            need(t==canonical_integer_json(i)||(!fixed32_profile&&t==I64),"E_TYPE","typed integer descriptor required",p);
            return i;
        };
        auto policy=[&](const Json& v){need(v==Json("checked")||v==Json("wrap"),"E_SCHEMA","explicit checked/wrap policy required",p);return v==Json("wrap")?1:0;};
        auto checked_push=[&](Op opcode,IntType actual,int flag=0,Json target={},std::string oper={}){
            auto pos=push(opcode,p,flag,0,std::move(target),{},{},std::move(oper));
            if(emit)fn().code.at(pos).checked_operand_type=integer_json(actual);
        };
        if(op=="const_int"){
            fields(x,{"op","type","bits_hex"},{},p);auto t=declared_int(x.at("type"));
            need(valid_hex_bits(x.at("bits_hex"),t),"E_TYPE","exact lowercase fixed-width bit literal required",p);
            push(Op::ConstInt,p,0,0,O{{"type",canonical_integer_json(t)},{"bits_hex",x.at("bits_hex")}});return integer_json(t);
        }
        if(op=="cast_int"){
            fields(x,{"op","to","mode","value"},{},p);auto t=declared_int(x.at("to"));int flag=policy(x.at("mode"));
            auto actual=exact_int(expr(x.at("value"),e,p+"/value"));checked_push(Op::CastInt,actual,flag,canonical_integer_json(t));return integer_json(t);
        }
        if(op=="int_binary")fields(x,{"op","operator","overflow","args"},{},p);
        else if(op=="shift")fields(x,{"op","operator","count_policy","args"},{},p);
        else fields(x,{"op","operator","args"},{},p);
        const auto oper=strid(x.at("operator"),p,"E_OP");
        size_t arity=op=="bit_unary"?1:2;
        const auto& args_json=x.at("args");need(args_json.is_array(),"E_SCHEMA","expected ordered array",p+"/args");const auto& args=args_json.as_array();need(args.size()==arity,"E_PORT","typed expression operand count",p);
        // Order of expr checks/lowering is exactly source argument order.
        auto first=exact_int(expr(args[0],e,p+"/args/0"));IntType second{};
        if(arity==2)second=exact_int(expr(args[1],e,p+"/args/1"));
        if(op=="shift"){
            need(oper=="shl"||oper=="lshr"||oper=="ashr","E_OP","unknown shift operator",p);
            need(x.at("count_policy")==Json("checked"),"E_SCHEMA","checked shift count required",p);
            need(second==Int32U,"E_TYPE","shift count must be u32",p);
            need(oper!="ashr"||first.is_signed,"E_TYPE","arithmetic right shift requires signed integer",p);
            checked_push(Op::Shift,first,0,{},oper);return integer_json(first);
        }
        if(arity==2)need(first==second,"E_TYPE","fixed integer operand width/signedness mismatch",p);
        if(op=="int_binary"){
            need(oper=="add"||oper=="sub"||oper=="mul"||oper=="div"||oper=="mod","E_OP","unknown integer binary operator",p);
            checked_push(Op::IntBinary,first,policy(x.at("overflow")),{},oper);return integer_json(first);
        }
        if(op=="bit_binary"){
            need(oper=="and"||oper=="or"||oper=="xor","E_OP","unknown bit operator",p);
            checked_push(Op::BitBinary,first,0,{},oper);return integer_json(first);
        }
        if(op=="bit_unary"){
            need(oper=="not","E_OP","unknown unary bit operation",p);
            checked_push(Op::BitUnary,first,0,{},oper);return integer_json(first);
        }
        need(op=="int_compare","E_INTERNAL","unknown typed operator",p);
        need(oper=="eq"||oper=="ne"||oper=="lt"||oper=="le"||oper=="gt"||oper=="ge","E_OP","unknown integer comparison",p);
        checked_push(Op::IntCompare,first,0,{},oper);return Bool;
    }
    Json typed_float_expr(const Json& x,FlowEnv& e,const std::string& p,const std::string& op){
        need(!fixed32_profile,"E_UNSUPPORTED","floating arithmetic uses ordinary source schema1",p);
        out.extended_float=true;
        auto checked_push=[&](Op opcode,const Json& actual,Json target={},std::string oper={}){
            auto pos=push(opcode,p,0,0,std::move(target),{},{},std::move(oper));
            if(emit)fn().code.at(pos).checked_operand_type=actual;
        };
        if(op=="const_float"){
            fields(x,{"op","type","bits_hex"},{},p);
            const auto f=float_type(x.at("type"));
            need(f&&valid_hex_bits(x.at("bits_hex"),*f),"E_TYPE","exact lowercase float bit literal required",p);
            auto t=canonical_float_json(*f);
            push(Op::ConstFloat,p,0,0,O{{"type",t},{"bits_hex",x.at("bits_hex")}});
            return t;
        }
        if(op=="cast_numeric"){
            fields(x,{"op","to","mode","value"},{},p);
            const auto to=normalize_numeric_type(x.at("to"));
            auto actual=normalize_numeric_type(expr(x.at("value"),e,p+"/value"));
            auto mode=strid(x.at("mode"),p,"E_OP");
            need(!to.is_null()&&!actual.is_null()&&numeric_cast_valid(actual,to,mode),
                 "E_TYPE","invalid exact numeric cast domain or policy",p);
            if(auto n=integer_type(to);n&&*n!=Int64S)out.extended_scalar=true;
            checked_push(Op::CastNumeric,actual,to,mode);return to;
        }
        fields(x,{"op","operator","args"},{},p);
        const auto oper=strid(x.at("operator"),p,"E_OP");
        const auto& args=arr(x.at("args"),p);
        const size_t arity=op=="float_unary"?1u:2u;
        need(args.size()==arity,"E_PORT","floating operand arity",p);
        const auto first=expr(args[0],e,p+"/args/0");
        need(float_type(first).has_value(),"E_TYPE","exact floating operand required",p);
        if(arity==2){
            const auto second=expr(args[1],e,p+"/args/1");
            need(first==second,"E_TYPE","floating operands must have exact same width",p);
        }
        if(op=="float_unary"){
            need(oper=="neg","E_OP","unknown floating unary operator",p);
            checked_push(Op::FloatUnary,first,{},oper);return first;
        }
        if(op=="float_binary"){
            need(float_binary_operator(oper),"E_OP","unknown floating binary operator",p);
            checked_push(Op::FloatBinary,first,{},oper);return first;
        }
        need(op=="float_compare"&&float_compare_operator(oper),"E_OP","unknown floating comparison",p);
        checked_push(Op::FloatCompare,first,{},oper);return Bool;
    }
    Json expr(const Json& x,FlowEnv& e,const std::string& p,const Json* expected=nullptr){
        auto t=expr_impl(x,e,p,expected);
        need(supported_sum_witness(t),"E_UNSUPPORTED","instantiated finite sum contains separately quantified closure witness",p);
        if(fixed32_profile)need(fixed32_internal_type(t),"E_TYPE","typed32 expression cannot become Any or a non-scalar",p);
        Size z;measure(t,z,p,0,TYPE_NODES,TYPE_BYTES);bump(type_work,z.n,z.b,p);
        return t;
    }
    Json expr_impl(const Json& x,FlowEnv& e,const std::string& p,const Json* expected){
        need(x.is_object()&&x.contains("op")&&id(x.at("op")),"E_SCHEMA","expected expression",p);auto op=x.at("op").as_text();
        if(op=="const_float"||op=="float_binary"||op=="float_unary"||op=="float_compare"||op=="cast_numeric")return typed_float_expr(x,e,p,op);
        if(op=="const_int"||op=="int_binary"||op=="bit_binary"||op=="bit_unary"||op=="shift"||op=="int_compare"||op=="cast_int")return typed_integer_expr(x,e,p,op);
        if(fixed32_profile)need(op=="const"||op=="ref"||op=="prim"||op=="call","E_UNSUPPORTED","expression outside typed32 profile",p);
        if(op=="const"){fields(x,{"op","value"},{},p);if(fixed32_profile)need(x.at("value").is_bool(),"E_TYPE","typed32 integers use const_int",p);Json t=literal_type(x.at("value"),p);push(Op::Const,p,0,0,x.at("value"));return t;}
        if(op=="ref"){fields(x,{"op","id"},{},p);auto k=strid(x.at("id"),p,"E_REF");need(e.contains(k),"E_REF","unbound reference "+k,p);push(Op::Load,p,int32_t(slot(k)));return e.at(k);}
        if(op=="list"){
            fields(x,{"op","items"},{},p);Json result;auto& a=arr(x.at("items"),p);size_t i=0;
            const Json* item=expected&&kind(*expected,"list")?&expected->at("list"):nullptr;
            for(auto& y:a){Json t=expr(y,e,p+"/items/"+std::to_string(i++),item);result=result.is_null()?std::move(t):merge(result,t,p);}
            push(Op::List,p,int32_t(a.size()));return list_t(result.is_null()?Any:result);
        }
        if(op=="record"){
            fields(x,{"op","fields"},{"type"},p);Json map_type;
            if(x.contains("type")){
                map_type=source_type(x.at("type"),typevars(fn()),p+"/type");
                need(kind(map_type,"map"),"E_TYPE","record literal explicit type must be homogeneous map",p);
            }else if(expected&&kind(*expected,"map"))map_type=*expected;
            A keys;O types;Size size;
            for(auto&[k,y]:obj(x.at("fields"),p)){
                need(!map_type.is_null()||!k.empty(),"E_SCHEMA","empty record field identity",p);
                if(!map_type.is_null())need(k.size()<=4096,"E_RESOURCE","map literal key byte bound",p);
                keys.emplace_back(k);const Json* hint=nullptr;
                if(!map_type.is_null())hint=&map_type.at("map");
                else if(expected&&kind(*expected,"record")&&expected->at("record").contains(k))hint=&expected->at("record").at(k);
                auto t=expr(y,e,short_path(p+"/fields/"+segment(k)),hint);
                if(!map_type.is_null())same(t,map_type.at("map"),p+"/fields/"+segment(k));
                else{bump(size,1,8+k.size(),p,TYPE_NODES,TYPE_BYTES);measure(t,size,p,0,TYPE_NODES,TYPE_BYTES);types.emplace(k,std::move(t));}
            }
            const auto count=int32_t(keys.size());
            if(!map_type.is_null()){
                out.extended_collections=true;
                push(Op::Record,p,count,0,O{{"keys",std::move(keys)},{"map_type",map_type}});return map_type;
            }
            push(Op::Record,p,count,0,std::move(keys));return record_t(std::move(types));
        }
        if(op=="attempt"){
            fields(x,{"op","value"},{},p);
            const auto& operation=x.at("value");
            need(operation.is_object()&&operation.contains("op")&&operation.at("op")==Json("prim"),
                 "E_UNSUPPORTED","attempt currently encloses one primitive operation, not an arbitrary expression/call",p);
            return primitive(operation,e,p+"/value",true);
        }
        if(op=="variant"){
            fields(x,{"op","type","case","value"},{},p);
            auto t=source_type(x.at("type"),typevars(fn()),p+"/type");
            need(kind(t,"sum"),"E_TYPE","variant requires a finite sum descriptor",p+"/type");
            auto c=strid(x.at("case"),p+"/case","E_MATCH");
            need(t.at("sum").contains(c),"E_MATCH","unknown stable sum case "+c,p+"/case");
            same(expr(x.at("value"),e,p+"/value",&t.at("sum").at(c)),t.at("sum").at(c),p+"/value");
            out.extended_sum=true;
            push(Op::Variant,p,0,0,t,{},{},std::move(c));return t;
        }
        if(op=="prim")return primitive(x,e,p);
        if(op=="call"||op=="closure"){
            bool cap=op=="closure";auto edgekey=cap?"captures":"args";
            fields(x,{"op","target",edgekey},{},p);
            auto target_id=strid(x.at("target"),p,"E_REF");
            if(auto i=out.by_import.find(target_id);i!=out.by_import.end()){
                need(!cap,"E_UNSUPPORTED","foreign import cannot be captured directly; use a local checked wrapper",p);
                note_unsafe(p,EffectForeign);
                const auto& f=out.imports.at(i->second);auto ps=params(f);
                auto r=edges(x.at(edgekey),&ps,{},e,p+"/"+edgekey);auto argc=int32_t(r.ids.size());
                push(Op::ForeignCall,p,int32_t(i->second),argc,{},std::move(r.ids));
                return f.returns;
            }
            auto fid=target(x.at("target"),p);
            need(!cap||!constrained_targets.contains(fid),"E_CONSTRAINT_UNSUPPORTED","constrained subject cannot be captured as closure in first profile",p);
            const auto& f=out.functions[fid];auto ps=params(f);auto vars=typevars(f);
            auto r=edges(x.at(edgekey),&ps,vars,e,p+"/"+edgekey,cap,cap);auto t=result_type(f,r.inferred,p,cap);
            auto argc=int32_t(r.ids.size());push(cap?Op::Closure:Op::Call,p,int32_t(fid),argc,{},std::move(r.ids),std::move(r.refs));
            if(!cap){note_call(fid,p);return t;}
            note_unsafe(p,EffectHeap);
            O remaining;Size size;for(auto&[k,v]:ps)if(!r.seen.contains(k)){auto t=substitute(v,r.inferred,p);bump(size,1,8+k.size(),p,TYPE_NODES,TYPE_BYTES);measure(t,size,p,0,TYPE_NODES,TYPE_BYTES);remaining.emplace(k,std::move(t));}
            A tv;for(auto& k:f.type_params)if(!r.inferred.contains(k))tv.emplace_back(k);
            return O{{"closure",O{{"target",f.id},{"params",std::move(remaining)},{"returns",std::move(t)},{"type_params",std::move(tv)}}}};
        }
        if(op=="invoke"){
            fields(x,{"op","value","args"},{},p);note_unsafe(p,EffectDynamic);Json t=expr(x.at("value"),e,p+"/value");Edges r;Json result=Any;
            if(t==Any)r=edges(x.at("args"),nullptr,{},e,p+"/args");
            else{need(kind(t,"closure"),"E_TYPE","invoke requires callable value",p);auto& sig=t.at("closure");S vars;if(sig.contains("type_params"))vars=variables(sig.at("type_params"),p);r=edges(x.at("args"),&sig.at("params").as_object(),vars,e,p+"/args");for(auto& k:vars)need(r.inferred.contains(k),"E_TYPE","cannot infer closure parameter "+k,p);result=substitute(sig.at("returns"),r.inferred,p);if(sig.contains("target"))note_call(target(sig.at("target"),p),p);}
            int32_t n=int32_t(r.names.size());push(Op::Invoke,p,n,0,std::move(r.names));return result;
        }
        fail("E_OP","unknown expression operation "+op,p);
    }
    std::pair<FlowEnv,bool> block(const Json& blocks,const FlowEnv& incoming,const std::string& p,bool reachable=true){
        charge_env(incoming,p);FlowEnv e=incoming;
        bool ended=false;size_t i=0;
        for(auto& s:arr(blocks,p)){
            auto q=p+"/"+std::to_string(i++);need(s.is_object()&&s.contains("op")&&id(s.at("op")),"E_SCHEMA","expected activation",q);
            auto op=s.at("op").as_text();
            bool live=reachable&&!ended;
            if(fixed32_profile)need(op=="bind"||op=="activate"||op=="end"||op=="break"||op=="continue","E_UNSUPPORTED","activation outside typed32 profile",q);
            if(op=="bind"){
                fields(s,{"op","target","value"},{},q);auto k=strid(s.at("target"),q);
                int32_t n=int32_t(slot(k));
                if(s.at("value").is_null()){e.erase(k);e.empty_lists.erase(k);push(Op::Unbind,q,n);}
                else{const auto prev=e.find(k);auto t=expr(s.at("value"),e,q+"/value",prev==e.end()?nullptr:&prev->second);typed_slot(k,t,q);bool empty=known_empty_list(s.at("value"),e);env_bind(e,k,std::move(t),q,empty,!fn().typed_exits);push(Op::Bind,q,n);}
            }else if(op=="activate"){
                fields(s,{"op","mode","cond","body"},{"else"},q);auto mode=strid(s.at("mode"),q);
                need(mode=="once"||mode=="keep","E_SCHEMA","unknown activation mode",q);
                auto start=pc();same(expr(s.at("cond"),e,q+"/cond"),Bool,q);auto other=push(Op::JumpFalse,q);
                Json empty(A{});const auto& falseblock=optional(s,"else",empty);
                if(mode=="once"){
                    auto [yes,yend]=block(s.at("body"),e,q+"/body",live);
                    auto end=push(Op::Jump,q);patch(other,pc());
                    auto[no,nend]=block(falseblock,e,q+"/else",live);patch(end,pc());
                    e=yend&&!nend?std::move(no):nend&&!yend?std::move(yes):join_env(yes,no,q);ended=ended||(yend&&nend);
                }else{
                    LoopControl control{start,active_payloads.size(),atomic,{},{},{},false};
                    active_loops.push_back(&control);
                    auto [yes,yend]=block(s.at("body"),e,q+"/body",live);
                    active_loops.pop_back();
                    push(Op::Jump,q,int32_t(start));patch(other,pc());
                    auto loop=yend?e:join_env(e,yes,q);
                    if(control.continue_env)loop=join_env(loop,*control.continue_env,q);
                    if(!yend||control.continue_env){
                        bool old=emit;emit=false;
                        same(expr(s.at("cond"),loop,q+"/cond(reentry)"),Bool,q);
                        control.continue_env.reset();
                        active_loops.push_back(&control);
                        auto [back,terminal]=block(s.at("body"),loop,q+"/body(reentry)",live);
                        active_loops.pop_back();
                        // For new explicit control edges, prove a stable loop
                        // header before admitting any exits. The independent
                        // checked CFG separately proves real back-edge facts.
                        if(control.used){
                            auto invariant=loop;
                            if(!terminal)invariant=join_env(invariant,back,q);
                            if(control.continue_env)invariant=join_env(invariant,*control.continue_env,q);
                            need(same_flow(invariant,loop),"E_TYPE","loop control changes the inferred header type; bind a stable type before keep",q);
                        }
                        emit=old;
                    }
                    // Natural exhaustion executes else; an explicit break
                    // jumps after it. The exited loop is no longer active in else.
                    auto [no,nend]=block(falseblock,std::move(loop),q+"/else",live);
                    for(auto jump:control.breaks)patch(jump,pc());
                    if(control.break_env){
                        e=nend?std::move(*control.break_env):join_env(no,*control.break_env,q);
                    }else{e=std::move(no);ended=ended||nend;}
                }
            }else if(op=="break"||op=="continue"){
                fields(s,{"op"},{},q);
                need(!active_loops.empty(),"E_LOOP","loop control requires an active keep body",q);
                auto& loop=*active_loops.back();
                need(atomic==loop.inside_atomic,"E_ATOMIC","loop control cannot leave an atomic retry region",q);
                loop.used=true;
                FlowEnv outgoing=e;
                // Abrupt exit crosses only payload scopes entered after the
                // loop header. Drop them before the edge, not after an
                // unreachable branch epilogue. Other Bind locals retain
                // their ordinary function-scoped lifetime.
                for(size_t j=active_payloads.size();j>loop.payload_depth;--j){
                    const auto& [name,index]=active_payloads[j-1];
                    outgoing.erase(name);outgoing.empty_lists.erase(name);push(Op::Unbind,q,index);
                }
                if(op=="break"){
                    auto jump=push(Op::Jump,q);
                    if(emit)loop.breaks.push_back(jump);
                    if(live)merge_edge(loop.break_env,outgoing,q);
                }else{
                    push(Op::Jump,q,int32_t(loop.start));
                    if(live)merge_edge(loop.continue_env,outgoing,q);
                }
                ended=true;
            }else if(op=="match"){
                fields(s,{"op","value","cases"},{},q);
                const auto t=expr(s.at("value"),e,q+"/value");
                need(kind(t,"sum"),"E_TYPE","match requires a statically known finite sum; dynamic Any is not a proof",q+"/value");
                const auto& expected=t.at("sum").as_object();
                const auto& arms_value=s.at("cases");
                need(arms_value.is_object(),"E_SCHEMA","expected case map",q+"/cases");
                const auto& arms=arms_value.as_object();
                need(same_keys(expected,arms),"E_MATCH","match must specify every declared case exactly once, no unknown case",q+"/cases");
                out.extended_sum=true;
                // Case order is canonical stable ID order; runtime chooses exactly
                // one target and passes its typed payload to an optional fresh local.
                std::vector<int32_t> binders;binders.reserve(arms.size());S names;
                for(const auto& [id,arm]:arms){
                    auto ap=short_path(q+"/cases/"+segment(id));fields(arm,{"body"},{"bind"},ap);
                    int32_t dst=-1;
                    if(arm.contains("bind")){
                        auto k=strid(arm.at("bind"),ap+"/bind","E_REF");
                        need(!e.contains(k)&&names.insert(k).second,"E_REF","match payload binding must be fresh in its lexical branch",ap+"/bind");
                        dst=int32_t(slot(k));
                    }
                    binders.push_back(dst);
                }
                auto dispatch=push(Op::Match,q,0,0,t,std::vector<uint32_t>(arms.size()),binders);
                std::vector<size_t> exits;FlowEnv joined;bool have_continuation=false,all_end=true;size_t j=0;
                for(const auto& [id,arm]:arms){
                    auto ap=short_path(q+"/cases/"+segment(id));FlowEnv branch=e;
                    if(emit)fn().code.at(dispatch).edges.at(j)=uint32_t(pc());
                    if(binders[j]>=0){
                        branch.emplace(arm.at("bind").as_text(),expected.at(id));
                        active_payloads.emplace_back(arm.at("bind").as_text(),binders[j]);
                    }
                    auto [after,terminal]=block(arm.at("body"),std::move(branch),ap+"/body",live);
                    if(binders[j]>=0){
                        active_payloads.pop_back();
                        after.erase(arm.at("bind").as_text());after.empty_lists.erase(arm.at("bind").as_text());
                        push(Op::Unbind,ap,binders[j]);
                    }
                    if(!terminal){
                        all_end=false;
                        if(!have_continuation){joined=std::move(after);have_continuation=true;}
                        else joined=join_env(joined,after,q);
                    }
                    exits.push_back(push(Op::Jump,ap));++j;
                }
                patch(dispatch,pc()); // exact exclusive match lexical region end, no execution change
                for(auto jump:exits)patch(jump,pc());
                if(have_continuation)e=std::move(joined);
                ended=ended||all_end;
            }else if(op=="end"){
                fields(s,{"op","value"},{"reason","target"},q);
                Json default_target("current"),default_reason("value");
                need(optional(s,"target",default_target)==default_target,"E_END","end must target current instance",q);
                auto reason=strid(optional(s,"reason",default_reason),q,"E_END");auto j=std::find(fn().exits.begin(),fn().exits.end(),reason);need(j!=fn().exits.end(),"E_END","undeclared reason",q);
                need(!atomic,"E_ATOMIC","end cannot directly exit atomic retry region",q);
                const auto& expected=fn().typed_exits?fn().returns.at("sum").at(reason):fn().returns;
                auto actual=expr(s.at("value"),e,q+"/value",&expected);
                if(fn().typed_exits)need(exact_exit_payload(actual,expected,known_empty_list(s.at("value"),e)),
                    "E_TYPE","typed exit payload does not prove declared case "+reason,q+"/value");
                else same(actual,expected,q);
                push(Op::End,q,int32_t(j-fn().exits.begin()));ended=true;
            }else if(op=="emit"){
                fields(s,{"op","event","value"},{"target"},q);note_unsafe(q,EffectActivation);
                auto event=strid(s.at("event"),q);
                need(!callback_event(event),"E_CAPABILITY","callback-origin event cannot be emitted by a Bind graph",q);
                expr(s.at("value"),e,q+"/value");bool target=s.contains("target");
                if(target)same(expr(s.at("target"),e,q+"/target"),Json("context"),q);
                push(Op::Emit,q,int32_t(target),0,{}, {}, {},std::move(event));
            }else if(op=="wait"){
                fields(s,{"op","event","target"},{"timeout"},q);note_unsafe(q,EffectActivation);
                auto event=strid(s.at("event"),q),k=strid(s.at("target"),q);
                if(callback_event(event))need(coordinate(Json(event.substr(callback_prefix.size()))),"E_CAPABILITY",
                    "callback event requires valid registered stable identity",q);
                bool has=s.contains("timeout");
                if(has)same(expr(s.at("timeout"),e,q+"/timeout"),I64,q);
                env_bind(e,k,record_t(O{{"status",Text},{"value",Any}}),q);
                push(Op::Wait,q,int32_t(slot(k)),int32_t(has),{}, {}, {},std::move(event));
            }else if(op=="spawn"){
                fields(s,{"op","group","target","args"},{"bind"},q);note_unsafe(q,EffectActivation);
                same(expr(s.at("group"),e,q+"/group"),Json("group"),q);
                auto fid=target(s.at("target"),q);need(!pure_boundary_targets.contains(fid),"E_CONSTRAINT_UNSUPPORTED","enter/return constrained subject cannot be spawned in first synchronous profile",q);auto ps=params(out.functions[fid]);auto vars=typevars(out.functions[fid]);
                auto r=edges(s.at("args"),&ps,vars,e,q+"/args");result_type(out.functions[fid],r.inferred,q);int32_t dst=-1;
                if(s.contains("bind")){auto k=strid(s.at("bind"),q);env_bind(e,k,Json("task"),q);dst=int32_t(slot(k));}
                if(emit)info[current].spawns.emplace_back(fid,q);
                push(Op::Spawn,q,int32_t(fid),dst,{},std::move(r.ids));
            }else if(op=="join"){
                fields(s,{"op","group","target"},{},q);note_unsafe(q,EffectActivation);
                same(expr(s.at("group"),e,q+"/group"),Json("group"),q);auto k=strid(s.at("target"),q);
                env_bind(e,k,list_t(Any),q);push(Op::Join,q,int32_t(slot(k)));
            }else if(op=="atomic"){
                fields(s,{"op","body"},{"id"},q);need(!atomic,"E_ATOMIC","nested atomic region unsupported",q);
                std::string atomic_id;if(s.contains("id"))atomic_id=strid(s.at("id"),q+"/id","E_REF");
                info[current].has_atomic=true;note_effect(EffectAtomic);auto begin=push(Op::AtomicBegin,q);atomic=true;
                uint32_t ri=UINT32_MAX;
                if(emit&&!atomic_id.empty()){
                    need(out.atomic_regions.size()<MAX_NODES,"E_RESOURCE","atomic region count bound",q);
                    ri=uint32_t(out.atomic_regions.size());
                    need(region_by_id.emplace(std::pair{current,atomic_id},ri).second,"E_REF","duplicate stable atomic id within definition",q);
                    charge_scope_key(atomic_id,q);
                    out.atomic_regions.push_back({current,uint32_t(begin),0,std::move(atomic_id),{},{},false});
                    region_work.emplace_back();
                }
                active_region=ri;
                auto [inside,inner_end]=block(s.at("body"),e,q+"/body",live);atomic=false;active_region=UINT32_MAX;
                need(!inner_end,"E_ATOMIC","atomic region cannot end frame",q);e=std::move(inside);
                auto end=push(Op::AtomicEnd,q,int32_t(begin));patch(begin,end);
                if(ri!=UINT32_MAX)out.atomic_regions.at(ri).end_pc=uint32_t(end);
            }else fail("E_OP","unknown activation "+op,q);
        }
        return {std::move(e),ended};
    }
    Program run(){
        header();constraint_headers();
        for(current=0;current<out.functions.size();++current){
            slots.clear();fixed_slots.clear();active_loops.clear();active_payloads.clear();auto& f=fn();FlowEnv e;
            for(uint32_t i=0;i<f.ports.size();++i){slots.emplace(f.ports[i],i);e.emplace(f.ports[i],f.param_types[i]);typed_slot(f.ports[i],f.param_types[i],"$/defs/"+segment(f.id));}
            auto p=short_path("$/defs/"+segment(f.id)+"/body");auto[unused,end]=block(graph.at("defs").at(f.id).at("body"),std::move(e),p);need(end,"E_END","not all finite paths end",p);
            // No instruction can jump outside the translated code. Unreachable
            // artificial joins at final End may equal code.size(), so retain a
            // safe dead trap target only if actually reached (VM falls off as error).
        }
        verify_fixed32_dag();verify_effects();verify_constraints();
        // Same historic first Float cut, independent of current typed exits
        // or existing non-Float closure/host capabilities.
        if(out.extended_float){
            need(out.imports.empty()&&out.atomic_regions.empty(),"E_UNSUPPORTED","Float external/atomic combinations not yet admitted");
            const auto closed=out.functions.at(out.entry).effect_mask==(EffectHeap|EffectDynamic);
            // Candidate lowering only. It never authorizes execution: only
            // the independently checked v5 closed-data proof can admit.
            for(const auto& f:out.functions)need(!(f.effect_mask&~(closed?uint32_t(EffectHeap|EffectDynamic):0u))&&!f.requires_atomic,
                  "E_UNSUPPORTED","Float first cut is pure synchronous or independently proved local closed data");
            if(closed)need(out.constraints.empty(),"E_UNSUPPORTED","closed Float constraints not admitted");
        }
        if(std::any_of(out.functions.begin(),out.functions.end(),[](const Function& f){return f.typed_exits;})){
            need(out.imports.empty(),"E_UNSUPPORTED","typed exits initial profile is ordinary synchronous code without host imports");
            for(const auto& f:out.functions)need(!f.effect_mask&&!f.requires_atomic&&
                (f.typed_exits||f.exits==std::vector<std::string>{"value"}),
                "E_UNSUPPORTED","typed exits initial profile is pure synchronous; legacy reason-record exits remain separate",f.id);
        }
        return std::move(out);
    }
};
} // namespace
Program lower(const Json& g){Size z;measure(g,z,"$");return Lower{g}.run();}
std::string_view op_name(Op op){
    static constexpr std::string_view names[]={"const","load","bind","unbind","list","record","prim","call","closure","invoke","jump","jump_false","end","dup","pop","emit","wait","spawn","join","atomic_begin","atomic_end","foreign_call","const_int","int_binary","bit_binary","bit_unary","shift","int_compare","cast_int","variant","match","const_float","float_binary","float_unary","float_compare","cast_numeric"};
    auto n=size_t(op);return n<std::size(names)?names[n]:"unknown";
}
std::string_view prim_name(Prim p){
    static constexpr std::string_view names[]={"add","sub","mul","div","mod","eq","ne","lt","le","gt","ge","and","or","not","select","len","get","append","remove","concat","is_list","is_record","alloc","read","write","context_id","group_new","group_close","group_cancel","now","cell_read","cell_write","keys","has","put","drop_key","is_i64","is_bool","is_text","is_unit","is_ref","slice","i64_text","text_i64","text_bytes","bytes_text","json_text","text_json","join_text"};
    auto n=size_t(p);return n<std::size(names)?names[n]:"unknown";
}
Json describe(const Program& p){
    // Existing serialized IR formats cannot represent an arbitrary mixed
    // Program. Execute the real in-memory candidate until its format and
    // independent verifier are unified; never mislabel it legacy schema1.
    if(p.extended_sum||p.extended_collections||p.extended_float||!p.constraints.empty())return describe_checked_ir_v5(p); // explicit version; never erase witnesses
    need(p.constraints.empty()&&p.atomic_regions.empty(),"E_UNSUPPORTED","constraint/atomic identity serialization requires versioned checked IR; cannot discard checked guards");
    const bool mixed=(p.source_schema==1&&p.extended_scalar)||p.source_schema==4;
    // Preserve the exact existing schema4 bytes for old closed scalar
    // Programs. Other mixed source schema1 uses the single lossless
    // schema5 transport if its semantic subset is supported, never
    // projecting a new-width Program into a legacy scalar wire.
    if(mixed&&!mixed_scalar_candidate(p)){
        if(p.source_schema==1)return describe_checked_ir_v5(p);
        fail("E_UNSUPPORTED","mixed Program outside closed scalar IR profile","$");
    }
    const bool fixed32=p.source_schema==2;
    auto wire_type=[&](const Json& t){return mixed?scalar_descriptor(t):fixed32?fixed32_descriptor(t):t;};
    A funcs;for(size_t i=0;i<p.functions.size();++i){const auto& f=p.functions[i];A ports,locals,exits,types,code;
        for(size_t j=0;j<f.ports.size();++j)ports.emplace_back(O{{"id",f.ports[j]},{"slot",int64_t(j)},{"type",wire_type(f.param_types[j])}});
        for(auto& s:f.locals)locals.emplace_back(s);
        for(auto& s:f.exits)exits.emplace_back(s);
        for(auto& s:f.type_params)types.emplace_back(s);
        for(size_t j=0;j<f.code.size();++j){auto& x=f.code[j];A edges,refs;for(auto n:x.edges)edges.emplace_back(int64_t(n));for(auto n:x.refs)refs.emplace_back(int64_t(n));
            O row{{"pc",int64_t(j)},{"op",std::string(op_name(x.op))},{"a",x.a},{"b",x.b},{"path",x.path}};
            if(x.op==Op::Prim)row.emplace("primitive",std::string(prim_name(Prim(x.a))));
            if(x.op==Op::Const||x.op==Op::Record||x.op==Op::Invoke||x.op==Op::ConstInt)row.emplace("literal",x.literal);
            if(x.op==Op::IntBinary||x.op==Op::BitBinary||x.op==Op::BitUnary||x.op==Op::Shift||x.op==Op::IntCompare){row["a"]=0;row.emplace("operator",x.text);}
            if(x.op==Op::IntBinary)row.emplace("overflow",x.a?"wrap":"checked");
            if(x.op==Op::Shift)row.emplace("count_policy","checked");
            if(x.op==Op::CastInt){row["a"]=0;row.emplace("to",x.literal);row.emplace("mode",x.a?"wrap":"checked");}
            if(!edges.empty()||x.op==Op::Call||x.op==Op::Closure||x.op==Op::Spawn||x.op==Op::ForeignCall)row.emplace("edges",std::move(edges));
            if(!refs.empty())row.emplace("refs",std::move(refs));
            if(!x.text.empty()&&x.op!=Op::IntBinary&&x.op!=Op::BitBinary&&x.op!=Op::BitUnary&&x.op!=Op::Shift&&x.op!=Op::IntCompare)row.emplace("text",x.text);
            code.emplace_back(std::move(row));
        }
        funcs.emplace_back(O{{"id",f.id},{"index",int64_t(i)},{"ports",std::move(ports)},{"locals",std::move(locals)},{"returns",wire_type(f.returns)},{"exits",std::move(exits)},{"type_params",std::move(types)},{"effect_mask",int64_t(f.effect_mask)},{"requires_atomic",f.requires_atomic},{"may_pause",bool(f.effect_mask&EFFECT_MAY_PAUSE)},{"code",std::move(code)}});
    }
    A imports;for(size_t i=0;i<p.imports.size();++i){
        auto& f=p.imports[i];A ports;
        for(size_t j=0;j<f.ports.size();++j)ports.emplace_back(O{{"id",f.ports[j]},{"slot",int64_t(j)},{"type",f.param_types[j]}});
        imports.emplace_back(O{{"id",f.id},{"index",int64_t(i)},{"package",f.package},{"version",f.version},{"operation",f.operation},{"abi",f.abi},{"ports",std::move(ports)},{"returns",f.returns},{"effect","external"}});
    }
    return O{{"schema",mixed?4:int(p.source_schema)},{"entry",int64_t(p.entry)},{"functions",std::move(funcs)},{"imports",std::move(imports)}};
}
} // namespace bind
