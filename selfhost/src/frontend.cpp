#include "ir.hpp"
#include <algorithm>
#include <charconv>
#include <deque>
#include <limits>
#include <set>
#include <sstream>
#include <utility>
#include <tuple>

#include "frontend_detail.hpp"
namespace bind {
namespace {
using S=std::set<std::string,std::less<>>;
using Env=std::map<std::string,Json,std::less<>>;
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
Json record_t(O j){return O{{"record",std::move(j)}};}
bool kind(const Json& j,std::string_view k){return j.is_object()&&j.as_object().size()==1&&j.contains(k);}
bool same_keys(const O& a,const O& b){if(a.size()!=b.size())return false;auto i=a.begin(),j=b.begin();for(;i!=a.end();++i,++j)if(i->first!=j->first)return false;return true;}
S variables(const Json& x,const std::string& p){
    S v;for(auto& t:arr(x,p)){auto k=strid(t,p,"E_TYPE");need(!base_types.contains(k)&&v.insert(k).second,"E_TYPE","invalid/repeated type parameter",p);}return v;
}
bool valid_type(const Json& t,const S& vars,const std::string& p){
    if(t.is_text())return base_types.contains(t.as_text())||vars.contains(t.as_text());
    if(kind(t,"list"))return valid_type(t.at("list"),vars,p);
    if(kind(t,"cell"))return valid_type(t.at("cell"),vars,p);
    if(kind(t,"resource"))return resource_id(t.at("resource"));
    if(kind(t,"record")){
        if(!t.at("record").is_object())return false;
        for(auto&[k,v]:t.at("record").as_object())if(k.empty()||!valid_type(v,vars,p))return false;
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
    if(kind(a,"record")&&kind(e,"record")){auto& x=a.at("record").as_object();auto& y=e.at("record").as_object();if(!same_keys(x,y))return false;for(auto&[k,t]:x)if(!compatible(t,y.at(k)))return false;return true;}
    if(kind(a,"closure")&&kind(e,"closure")){
        auto& actual=a.at("closure");auto& expected=e.at("closure");
        if(actual.contains("target")&&expected.contains("target")&&actual.at("target")!=expected.at("target"))return false;
        return actual.at("params")==expected.at("params")&&compatible(actual.at("returns"),expected.at("returns"));
    }
    return false;
}
void same(const Json& a,const Json& e,const std::string& p){if(!compatible(a,e))fail("E_TYPE","expected "+dump(e)+", got "+dump(a),p);}
Json merge(const Json& a,const Json& b){
    if(a==b)return a;
    if(kind(a,"list")&&kind(b,"list"))return list_t(merge(a.at("list"),b.at("list")));
    if(kind(a,"record")&&kind(b,"record")&&same_keys(a.at("record").as_object(),b.at("record").as_object())){O out;for(auto& [k,t]:a.at("record").as_object())out.emplace(k,merge(t,b.at("record").at(k)));return record_t(std::move(out));}
    return Any;
}
constexpr size_t TYPE_NODES=16384,TYPE_BYTES=1048576;
Json literal_type(const Json& v,const std::string& p){
    if(v.is_null())return Unit;
    if(v.is_bool())return Bool;
    if(v.is_int())return I64;
    if(v.is_text())return Text;
    if(v.is_array()){Json result;for(auto& x:v.as_array()){auto y=literal_type(x,p);result=result.is_null()?std::move(y):merge(result,y);}return list_t(result.is_null()?Any:result);}
    O m;Size size;for(auto&[k,x]:v.as_object()){need(!k.empty(),"E_TYPE","empty record field",p);auto t=literal_type(x,p);bump(size,1,8+k.size(),p,TYPE_NODES,TYPE_BYTES);measure(t,size,p,0,TYPE_NODES,TYPE_BYTES);m.emplace(k,std::move(t));}return record_t(std::move(m));
}
void project(const Json& t,const Env& m,Size& z,const std::string& p,size_t depth=0){
    need(depth<=MAX_DEPTH,"E_RESOURCE","generic type expansion depth limit",p);
    if(t.is_text()&&m.contains(t.as_text())){measure(m.at(t.as_text()),z,p,depth,TYPE_NODES,TYPE_BYTES);return;}
    if(kind(t,"list")||kind(t,"cell")){
        auto&[k,v]=*t.as_object().begin();bump(z,2,16+k.size(),p,TYPE_NODES,TYPE_BYTES);project(v,m,z,p,depth+1);return;
    }
    if(kind(t,"record")){bump(z,3,30,p,TYPE_NODES,TYPE_BYTES);for(auto&[k,v]:t.at("record").as_object()){bump(z,1,8+k.size(),p,TYPE_NODES,TYPE_BYTES);project(v,m,z,p,depth+2);}return;}
    measure(t,z,p,depth,TYPE_NODES,TYPE_BYTES);
}
Json sub_impl(const Json& t,const Env& m) {
    if(t.is_text()){auto i=m.find(t.as_text());return i==m.end()?t:i->second;}
    if(kind(t,"list"))return list_t(sub_impl(t.at("list"),m));
    if(kind(t,"cell"))return cell_t(sub_impl(t.at("cell"),m));
    if(kind(t,"record")){O x;for(auto&[k,v]:t.at("record").as_object())x.emplace(k,sub_impl(v,m));return record_t(std::move(x));}
    return t; // rank-1 closure type syntax: nested binders not substituted
}
Json substitute(const Json& t,const Env& m,const std::string& p){Size z;project(t,m,z,p);return sub_impl(t,m);}
void unify(const Json& f,const Json& a,const S& vars,Env& m,const std::string& p){
    if(f.is_text()&&vars.contains(f.as_text())){auto i=m.find(f.as_text());if(i==m.end())m.emplace(f.as_text(),a);else {same(a,i->second,p);if(i->second==Any)i->second=a;}return;}
    if((kind(f,"list")&&kind(a,"list"))||(kind(f,"cell")&&kind(a,"cell"))){auto& k=f.as_object().begin()->first;unify(f.at(k),a.at(k),vars,m,p);return;}
    if(kind(f,"record")&&kind(a,"record")&&same_keys(f.at("record").as_object(),a.at("record").as_object())){for(auto&[k,t]:f.at("record").as_object())unify(t,a.at("record").at(k),vars,m,p);return;}
    same(a,substitute(f,m,p),p);
}
void env_bind(Env& e,const std::string& k,Json t,const std::string& p){auto i=e.find(k);if(i!=e.end()){same(t,i->second,p);if(t==Any)return;}e[k]=std::move(t);}
Env join_env(const Env& a,const Env& b){Env e;for(auto&[k,v]:a){auto i=b.find(k);if(i!=b.end())e.emplace(k,merge(v,i->second));}return e;}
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
    bool emit=true, atomic=false;
    struct Connection {uint32_t target; bool atomic; std::string path;};
    struct Effects {
        bool unsafe=false, needs_atomic=false, has_atomic=false;
        uint32_t mask=0;
        std::vector<Connection> calls;
        std::vector<std::pair<uint32_t,std::string>> spawns;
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
        if(emit)info[current].calls.push_back({t,atomic,p});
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
        fn().code.push_back({op,a,b,std::move(edges),std::move(text),std::move(recorded_path),std::move(literal),std::move(refs)});return pc()-1;
    }
    void patch(size_t pos,size_t target){if(emit)fn().code.at(pos).a=int32_t(target);}
    uint32_t slot(const std::string& k){
        auto i=slots.find(k);if(i!=slots.end())return i->second;
        auto n=uint32_t(fn().locals.size());slots.emplace(k,n);fn().locals.push_back(k);return n;
    }
    void header(){
        fields(graph,{"schema","entry","defs"},{"imports"},"$");need(graph.at("schema")==Json(1),"E_SCHEMA","unknown graph schema");
        const auto& defs_json=graph.at("defs");need(defs_json.is_object(),"E_SCHEMA","expected definitions map","$/defs");const auto& defs=defs_json.as_object();need(!defs.empty(),"E_SCHEMA","empty definitions");
        for(auto&[fid,def]:defs){
            std::string p=short_path("$/defs/"+segment(fid));need(!fid.empty(),"E_SCHEMA","empty def ID",p);
            fields(def,{"params","returns","body"},{"exits","type_params"},p);
            Function f;f.id=fid;S vars;
            if(def.contains("type_params")) {vars=variables(def.at("type_params"),p);for(auto& x:def.at("type_params").as_array())f.type_params.push_back(x.as_text());}
            const auto& params_json=def.at("params");need(params_json.is_object(),"E_SCHEMA","expected parameter map",p+"/params");
            for(auto&[k,t]:params_json.as_object()){need(!k.empty()&&valid_type(t,vars,p),"E_TYPE","invalid parameter type/ID",p);Size z;measure(t,z,p,0,TYPE_NODES,TYPE_BYTES);f.ports.push_back(k);f.param_types.push_back(t);}
            need(valid_type(def.at("returns"),vars,p),"E_TYPE","invalid return type",p);Size z;measure(def.at("returns"),z,p,0,TYPE_NODES,TYPE_BYTES);f.returns=def.at("returns");
            S reasons;if(def.contains("exits")){for(auto& x:arr(def.at("exits"),p)){auto reason=strid(x,p);need(reasons.insert(reason).second,"E_SCHEMA","duplicate end reason",p);f.exits.push_back(reason);}need(!f.exits.empty(),"E_SCHEMA","empty exits",p);}
            else f.exits={"value"};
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
                    need(!k.empty()&&foreign_type(t),"E_TYPE","foreign parameter must use concrete supported ABI type",p);
                    Size z;measure(t,z,p,0,TYPE_NODES,TYPE_BYTES);f.ports.push_back(k);f.param_types.push_back(t);
                }
                need(foreign_type(decl.at("returns")),"E_TYPE","foreign return must use concrete supported ABI type",p);
                Size z;measure(decl.at("returns"),z,p,0,TYPE_NODES,TYPE_BYTES);f.returns=decl.at("returns");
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
    uint32_t target(const Json& d,const std::string& p){auto k=strid(d,p,"E_REF");need(!out.by_import.contains(k),"E_UNSUPPORTED","foreign import may only be invoked by direct call",p);need(out.by_id.contains(k),"E_REF","unknown definition "+k,p);return out.by_id.at(k);}
    template<class Fn> O params(const Fn& f){O m;for(size_t i=0;i<f.ports.size();++i)m.emplace(f.ports[i],f.param_types[i]);return m;}
    S typevars(const Function& f){return S(f.type_params.begin(),f.type_params.end());}
    struct Edges{S seen;Env inferred;std::vector<uint32_t> ids;std::vector<int32_t> refs;A names;};
    Edges edges(const Json& list,const O* ps,const S& vars,Env& e,const std::string& p,bool partial=false,bool capture=false){
        Edges ret;size_t n=0;
        std::map<std::string,uint32_t,std::less<>> dense;
        if(ps){uint32_t i=0;for(auto&[k,_]:*ps)dense.emplace(k,i++);}
        for(auto& edge:arr(list,p)){
            std::string q=p+"/"+std::to_string(n++);fields(edge,{"port","value"},{},q);
            auto k=strid(edge.at("port"),q,"E_PORT");
            need(ret.seen.insert(k).second,"E_PORT","duplicate input port "+k,q);
            if(ps){auto it=ps->find(k);need(it!=ps->end(),"E_PORT","unknown input port "+k,q);ret.ids.push_back(dense.at(k));}
            Json t=expr(edge.at("value"),e,q+"/value");
            if(ps)unify(ps->at(k),t,vars,ret.inferred,q);
            ret.names.emplace_back(k);
            if(capture){auto& x=edge.at("value");ret.refs.push_back(x.at("op")==Json("ref")?int32_t(slot(x.at("id").as_text())):-1);}
        }
        if(ps&&!partial)need(ret.seen.size()==ps->size(),"E_PORT","missing required stable input port(s)",p);
        return ret;
    }
    Json result_type(const Function& f,const Env& m,const std::string& p,bool partial=false){
        if(!partial)for(auto& t:f.type_params)need(m.contains(t),"E_TYPE","cannot infer generic parameter "+t,p);
        Json r=substitute(f.returns,m,p);
        if(f.exits!=std::vector<std::string>{"value"})r=record_t(O{{"reason",Text},{"value",std::move(r)}});
        return r;
    }
    Json primitive(const Json& x,Env& e,const std::string& p){
        fields(x,{"op","name","args"},{},p);auto name=strid(x.at("name"),p);auto it=signatures().find(name);
        if(it==signatures().end()){
            fail("E_REF","unknown/unregistered native primitive: "+name,p);
        }
        auto& sig=it->second;auto& args=arr(x.at("args"),p);
        if(sig.op==Prim::Alloc||sig.op==Prim::Read||sig.op==Prim::Write)note_unsafe(p,EffectHeap);
        if(sig.op==Prim::GroupNew||sig.op==Prim::GroupClose||sig.op==Prim::GroupCancel)note_unsafe(p,EffectActivation);
        if(sig.op==Prim::Now)note_unsafe(p,EffectClock);
        if(sig.op==Prim::ContextId)note_effect(EffectContext);
        if(sig.op==Prim::CellRead)note_effect(EffectStateRead);
        if(sig.op==Prim::CellWrite){note_effect(EffectStateWrite);if(!atomic)info[current].needs_atomic=true;}
        need(args.size()==sig.params.size(),"E_PORT","primitive arity mismatch",p);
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
        for(size_t i=0;i<args.size();++i){Json t=expr(args[i],e,p+"/args/"+std::to_string(i));same(t,sig.params[i],p);types.push_back(std::move(t));}
        Json result=sig.result;
        switch(sig.op){
            case Prim::Eq:case Prim::Ne:same(types[0],types[1],p);break;
            case Prim::Select:result=merge(types[1],types[2]);break;
            case Prim::Len:need(types[0]==Any||types[0]==Text||kind(types[0],"list")||kind(types[0],"record"),"E_TYPE","len expects sequence or record",p);break;
            case Prim::Get:
                if(kind(types[0],"list")){same(types[1],I64,p);result=types[0].at("list");}
                else if(kind(types[0],"record")){
                    same(types[1],Text,p);if(args[1].at("op")==Json("const")){auto& key=args[1].at("value");need(key.is_text()&&types[0].at("record").contains(key.as_text()),"E_REF","unknown record field",p);result=types[0].at("record").at(key.as_text());}
                }else need(types[0]==Any,"E_TYPE","get expects list/record",p);
                break;
            case Prim::Append:if(kind(types[0],"list")){same(types[1],types[0].at("list"),p);result=list_t(merge(types[0].at("list"),types[1]));}break;
            case Prim::Remove:result=types[0];break;
            case Prim::Alloc:result=cell_t(types[0]);break;
            case Prim::Read:if(kind(types[0],"cell"))result=types[0].at("cell");break;
            case Prim::Write:if(kind(types[0],"cell"))same(types[1],types[0].at("cell"),p);break;
            case Prim::Keys:case Prim::Has:case Prim::DropKey:
                need(types[0]==Any||kind(types[0],"record"),"E_TYPE","record primitive requires record",p);break;
            case Prim::Put:
                need(types[0]==Any||kind(types[0],"record")||kind(types[0],"list"),"E_TYPE","put requires record/list",p);
                if(kind(types[0],"record"))same(types[1],Text,p);
                if(kind(types[0],"list")){same(types[1],I64,p);same(types[2],types[0].at("list"),p);result=types[0];}
                break;
            case Prim::Slice:
                need(types[0]==Any||types[0]==Text||kind(types[0],"list"),"E_TYPE","slice requires text/list",p);
                result=types[0];break;
            default:break;
        }
        push(Op::Prim,p,int32_t(sig.op),int32_t(args.size()));return result;
    }
    Json expr(const Json& x,Env& e,const std::string& p){
        auto t=expr_impl(x,e,p);
        Size z;measure(t,z,p,0,TYPE_NODES,TYPE_BYTES);bump(type_work,z.n,z.b,p);
        return t;
    }
    Json expr_impl(const Json& x,Env& e,const std::string& p){
        need(x.is_object()&&x.contains("op")&&id(x.at("op")),"E_SCHEMA","expected expression",p);auto op=x.at("op").as_text();
        if(op=="const"){fields(x,{"op","value"},{},p);Json t=literal_type(x.at("value"),p);push(Op::Const,p,0,0,x.at("value"));return t;}
        if(op=="ref"){fields(x,{"op","id"},{},p);auto k=strid(x.at("id"),p,"E_REF");need(e.contains(k),"E_REF","unbound reference "+k,p);push(Op::Load,p,int32_t(slot(k)));return e.at(k);}
        if(op=="list"){fields(x,{"op","items"},{},p);Json result;auto& a=arr(x.at("items"),p);size_t i=0;for(auto& y:a){Json t=expr(y,e,p+"/items/"+std::to_string(i++));result=result.is_null()?std::move(t):merge(result,t);}push(Op::List,p,int32_t(a.size()));return list_t(result.is_null()?Any:result);}
        if(op=="record"){fields(x,{"op","fields"},{},p);A keys;O types;Size size;for(auto&[k,y]:obj(x.at("fields"),p)){need(!k.empty(),"E_SCHEMA","empty field identity",p);keys.emplace_back(k);auto t=expr(y,e,short_path(p+"/fields/"+segment(k)));bump(size,1,8+k.size(),p,TYPE_NODES,TYPE_BYTES);measure(t,size,p,0,TYPE_NODES,TYPE_BYTES);types.emplace(k,std::move(t));}auto count=int32_t(keys.size());push(Op::Record,p,count,0,std::move(keys));return record_t(std::move(types));}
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
            auto fid=target(x.at("target"),p);const auto& f=out.functions[fid];auto ps=params(f);auto vars=typevars(f);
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
    std::pair<Env,bool> block(const Json& blocks,const Env& incoming,const std::string& p){
        charge_env(incoming,p);Env e=incoming;
        bool ended=false;size_t i=0;
        for(auto& s:arr(blocks,p)){
            auto q=p+"/"+std::to_string(i++);need(s.is_object()&&s.contains("op")&&id(s.at("op")),"E_SCHEMA","expected activation",q);
            auto op=s.at("op").as_text();
            if(op=="bind"){
                fields(s,{"op","target","value"},{},q);auto k=strid(s.at("target"),q);
                int32_t n=int32_t(slot(k));
                if(s.at("value").is_null()){e.erase(k);push(Op::Unbind,q,n);}
                else{env_bind(e,k,expr(s.at("value"),e,q+"/value"),q);push(Op::Bind,q,n);}
            }else if(op=="activate"){
                fields(s,{"op","mode","cond","body"},{"else"},q);auto mode=strid(s.at("mode"),q);
                need(mode=="once"||mode=="keep","E_SCHEMA","unknown activation mode",q);
                auto start=pc();same(expr(s.at("cond"),e,q+"/cond"),Bool,q);auto other=push(Op::JumpFalse,q);
                auto [yes,yend]=block(s.at("body"),e,q+"/body");
                Json empty(A{});const auto& falseblock=optional(s,"else",empty);
                if(mode=="once"){
                    auto end=push(Op::Jump,q);patch(other,pc());
                    auto[no,nend]=block(falseblock,e,q+"/else");patch(end,pc());
                    e=yend&&!nend?std::move(no):nend&&!yend?std::move(yes):join_env(yes,no);ended=ended||(yend&&nend);
                }else{
                    push(Op::Jump,q,int32_t(start));patch(other,pc());auto loop=yend?e:join_env(e,yes);
                    if(!yend){bool old=emit;emit=false;same(expr(s.at("cond"),loop,q+"/cond(reentry)"),Bool,q);block(s.at("body"),loop,q+"/body(reentry)");emit=old;}
                    auto [no,nend]=block(falseblock,std::move(loop),q+"/else");e=std::move(no);ended=ended||nend;
                }
            }else if(op=="end"){
                fields(s,{"op","value"},{"reason","target"},q);
                Json default_target("current"),default_reason("value");
                need(optional(s,"target",default_target)==default_target,"E_END","end must target current instance",q);
                auto reason=strid(optional(s,"reason",default_reason),q,"E_END");auto j=std::find(fn().exits.begin(),fn().exits.end(),reason);need(j!=fn().exits.end(),"E_END","undeclared reason",q);
                need(!atomic,"E_ATOMIC","end cannot directly exit atomic retry region",q);
                same(expr(s.at("value"),e,q+"/value"),fn().returns,q);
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
                auto fid=target(s.at("target"),q);auto ps=params(out.functions[fid]);auto vars=typevars(out.functions[fid]);
                auto r=edges(s.at("args"),&ps,vars,e,q+"/args");result_type(out.functions[fid],r.inferred,q);int32_t dst=-1;
                if(s.contains("bind")){auto k=strid(s.at("bind"),q);env_bind(e,k,Json("task"),q);dst=int32_t(slot(k));}
                if(emit)info[current].spawns.emplace_back(fid,q);
                push(Op::Spawn,q,int32_t(fid),dst,{},std::move(r.ids));
            }else if(op=="join"){
                fields(s,{"op","group","target"},{},q);note_unsafe(q,EffectActivation);
                same(expr(s.at("group"),e,q+"/group"),Json("group"),q);auto k=strid(s.at("target"),q);
                env_bind(e,k,list_t(Any),q);push(Op::Join,q,int32_t(slot(k)));
            }else if(op=="atomic"){
                fields(s,{"op","body"},{},q);need(!atomic,"E_ATOMIC","nested atomic region unsupported",q);
                info[current].has_atomic=true;note_effect(EffectAtomic);auto begin=push(Op::AtomicBegin,q);atomic=true;
                auto [inside,inner_end]=block(s.at("body"),e,q+"/body");atomic=false;
                need(!inner_end,"E_ATOMIC","atomic region cannot end frame",q);e=std::move(inside);
                auto end=push(Op::AtomicEnd,q,int32_t(begin));patch(begin,end);
            }else fail("E_OP","unknown activation "+op,q);
        }
        return {std::move(e),ended};
    }
    Program run(){
        header();
        for(current=0;current<out.functions.size();++current){
            slots.clear();auto& f=fn();Env e;
            for(uint32_t i=0;i<f.ports.size();++i){slots.emplace(f.ports[i],i);e.emplace(f.ports[i],f.param_types[i]);}
            auto p=short_path("$/defs/"+segment(f.id)+"/body");auto[unused,end]=block(graph.at("defs").at(f.id).at("body"),std::move(e),p);need(end,"E_END","not all finite paths end",p);
            // No instruction can jump outside the translated code. Unreachable
            // artificial joins at final End may equal code.size(), so retain a
            // safe dead trap target only if actually reached (VM falls off as error).
        }
        verify_effects();return std::move(out);
    }
};
} // namespace
Program lower(const Json& g){Size z;measure(g,z,"$");return Lower{g}.run();}
std::string_view op_name(Op op){
    static constexpr std::string_view names[]={"const","load","bind","unbind","list","record","prim","call","closure","invoke","jump","jump_false","end","dup","pop","emit","wait","spawn","join","atomic_begin","atomic_end","foreign_call"};
    auto n=size_t(op);return n<std::size(names)?names[n]:"unknown";
}
std::string_view prim_name(Prim p){
    static constexpr std::string_view names[]={"add","sub","mul","div","mod","eq","ne","lt","le","gt","ge","and","or","not","select","len","get","append","remove","concat","is_list","is_record","alloc","read","write","context_id","group_new","group_close","group_cancel","now","cell_read","cell_write","keys","has","put","drop_key","is_i64","is_bool","is_text","is_unit","is_ref","slice","i64_text","text_i64","text_bytes","bytes_text","json_text","text_json","join_text"};
    auto n=size_t(p);return n<std::size(names)?names[n]:"unknown";
}
Json describe(const Program& p){
    A funcs;for(size_t i=0;i<p.functions.size();++i){const auto& f=p.functions[i];A ports,locals,exits,types,code;
        for(size_t j=0;j<f.ports.size();++j)ports.emplace_back(O{{"id",f.ports[j]},{"slot",int64_t(j)},{"type",f.param_types[j]}});
        for(auto& s:f.locals)locals.emplace_back(s);
        for(auto& s:f.exits)exits.emplace_back(s);
        for(auto& s:f.type_params)types.emplace_back(s);
        for(size_t j=0;j<f.code.size();++j){auto& x=f.code[j];A edges,refs;for(auto n:x.edges)edges.emplace_back(int64_t(n));for(auto n:x.refs)refs.emplace_back(int64_t(n));
            O row{{"pc",int64_t(j)},{"op",std::string(op_name(x.op))},{"a",x.a},{"b",x.b},{"path",x.path}};
            if(x.op==Op::Prim)row.emplace("primitive",std::string(prim_name(Prim(x.a))));
            if(x.op==Op::Const||x.op==Op::Record||x.op==Op::Invoke)row.emplace("literal",x.literal);
            if(!edges.empty()||x.op==Op::Call||x.op==Op::Closure||x.op==Op::Spawn||x.op==Op::ForeignCall)row.emplace("edges",std::move(edges));
            if(!refs.empty())row.emplace("refs",std::move(refs));
            if(!x.text.empty())row.emplace("text",x.text);
            code.emplace_back(std::move(row));
        }
        funcs.emplace_back(O{{"id",f.id},{"index",int64_t(i)},{"ports",std::move(ports)},{"locals",std::move(locals)},{"returns",f.returns},{"exits",std::move(exits)},{"type_params",std::move(types)},{"effect_mask",int64_t(f.effect_mask)},{"requires_atomic",f.requires_atomic},{"may_pause",bool(f.effect_mask&EFFECT_MAY_PAUSE)},{"code",std::move(code)}});
    }
    A imports;for(size_t i=0;i<p.imports.size();++i){
        auto& f=p.imports[i];A ports;
        for(size_t j=0;j<f.ports.size();++j)ports.emplace_back(O{{"id",f.ports[j]},{"slot",int64_t(j)},{"type",f.param_types[j]}});
        imports.emplace_back(O{{"id",f.id},{"index",int64_t(i)},{"package",f.package},{"version",f.version},{"operation",f.operation},{"abi",f.abi},{"ports",std::move(ports)},{"returns",f.returns},{"effect","external"}});
    }
    return O{{"schema",1},{"entry",int64_t(p.entry)},{"functions",std::move(funcs)},{"imports",std::move(imports)}};
}
} // namespace bind
